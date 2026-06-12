# =========================================================
# FILE: core/services/v4/runtime_bridge.py
# JARVIS v4 - V3.5 RUNTIME BRIDGE (Phase 8)
# =========================================================
#
# CONTRACT:
# - natural goal -> v4 pipeline -> v3.5-compatible run request
# - v3.5 run_goal_outcome() remains authoritative; no parallel runtime
# - No direct tool execution or memory writes from v4 bridge
# =========================================================

from core.contracts.v4.runtime_bridge import V4RuntimeBridgePayload, V4RuntimeBridgeResult
from core.services.v4.planning_service import PlanningService, PlanningServiceResult
from core.services.v4.runtime_request_mapper import AUTHORITATIVE_ENTRY, map_planning_to_v35_payload
from core.services.v4.intelligence_policy import (
    build_policy_input_from_bridge_context,
    evaluate_intelligence_policy,
)
from core.services.v4.semantic_intake import provider_teacher_metadata_from_context

DEFAULT_STORE_PATH = "data/runtime/lifecycle_store.json"
DEFAULT_MEMORY_PATH = "data/runtime/memory_store.json"


class V4RuntimeBridgeService:
    SERVICE_NAME = "v4_runtime_bridge"
    AUTHORITATIVE_ENTRY = AUTHORITATIVE_ENTRY

    def __init__(
        self,
        *,
        planning: PlanningService | None = None,
        outcome_runner=None,
        request_mapper=None,
    ):
        self.planning = planning or PlanningService()
        self.outcome_runner = outcome_runner
        self.request_mapper = request_mapper or map_planning_to_v35_payload

    def bridge(
        self,
        raw_goal: str,
        *,
        base_dir: str | None = None,
        store_path: str | None = None,
        memory_path: str | None = None,
        execute_runtime: bool = True,
    ) -> V4RuntimeBridgeResult:
        if not isinstance(raw_goal, str) or not raw_goal.strip():
            raise ValueError("raw_goal_must_be_non_empty")

        planning_result = self.planning.plan(raw_goal.strip())
        summaries = _summaries_from_planning(planning_result, raw_goal.strip())
        policy_output = _evaluate_bridge_policy(
            planning_result,
            raw_goal.strip(),
            execute_runtime=execute_runtime,
        )
        summaries["debug"]["intelligence_policy"] = policy_output.to_dict()

        if planning_result.status == "blocked":
            return V4RuntimeBridgeResult(
                status="blocked",
                raw_user_goal=raw_goal.strip(),
                goal_intake_summary=summaries["intake"],
                intent_decision_summary=summaries["intent"],
                memory_decision_summary=summaries["memory"],
                plan_summary=None,
                v35_payload=None,
                approval_required=_approval_required(planning_result),
                verification_required=True,
                runtime_called=False,
                authoritative_entry=self.AUTHORITATIVE_ENTRY,
                failure_reason=planning_result.blocker or "clarification_required",
                required_clarification=planning_result.required_clarification,
                safe_default=planning_result.safe_default,
                evidence_debug_summary=summaries["debug"],
            )

        try:
            payload = self.request_mapper(
                planning_result,
                raw_user_goal=raw_goal.strip(),
            )
        except ValueError as error:
            return V4RuntimeBridgeResult(
                status="rejected",
                raw_user_goal=raw_goal.strip(),
                goal_intake_summary=summaries["intake"],
                intent_decision_summary=summaries["intent"],
                memory_decision_summary=summaries["memory"],
                plan_summary=summaries["plan"],
                v35_payload=None,
                approval_required=_approval_required(planning_result),
                verification_required=True,
                runtime_called=False,
                authoritative_entry=self.AUTHORITATIVE_ENTRY,
                failure_reason=str(error),
                evidence_debug_summary=summaries["debug"],
            )

        plan = planning_result.plan
        verification = planning_result.verification
        approval_required = bool(plan.approval_required)
        verification_required = bool(
            plan.verification_approach.strip() and verification.evidence_required
        )

        if policy_output.decision == "blocked":
            return V4RuntimeBridgeResult(
                status="rejected",
                raw_user_goal=raw_goal.strip(),
                goal_intake_summary=summaries["intake"],
                intent_decision_summary=summaries["intent"],
                memory_decision_summary=summaries["memory"],
                plan_summary=summaries["plan"],
                v35_payload=payload,
                approval_required=True,
                verification_required=True,
                runtime_called=False,
                authoritative_entry=self.AUTHORITATIVE_ENTRY,
                failure_reason=policy_output.reason,
                evidence_debug_summary=_debug_with_payload(summaries["debug"], payload),
            )

        if (
            not payload.runtime_eligible
            or approval_required
            or policy_output.decision == "needs_approval"
        ):
            failure = payload.runtime_block_reason
            if policy_output.decision == "needs_approval":
                failure = policy_output.reason
                approval_required = True
            return V4RuntimeBridgeResult(
                status="ready",
                raw_user_goal=raw_goal.strip(),
                goal_intake_summary=summaries["intake"],
                intent_decision_summary=summaries["intent"],
                memory_decision_summary=summaries["memory"],
                plan_summary=summaries["plan"],
                v35_payload=payload,
                approval_required=approval_required,
                verification_required=verification_required or policy_output.verification_required,
                runtime_called=False,
                authoritative_entry=self.AUTHORITATIVE_ENTRY,
                failure_reason=failure,
                evidence_debug_summary=_debug_with_payload(summaries["debug"], payload),
            )

        if not execute_runtime or self.outcome_runner is None:
            return V4RuntimeBridgeResult(
                status="ready",
                raw_user_goal=raw_goal.strip(),
                goal_intake_summary=summaries["intake"],
                intent_decision_summary=summaries["intent"],
                memory_decision_summary=summaries["memory"],
                plan_summary=summaries["plan"],
                v35_payload=payload,
                approval_required=approval_required or policy_output.decision == "needs_approval",
                verification_required=verification_required or policy_output.verification_required,
                runtime_called=False,
                authoritative_entry=self.AUTHORITATIVE_ENTRY,
                evidence_debug_summary=_debug_with_payload(summaries["debug"], payload),
            )

        if policy_output.decision in {"needs_approval", "blocked"}:
            return V4RuntimeBridgeResult(
                status="ready",
                raw_user_goal=raw_goal.strip(),
                goal_intake_summary=summaries["intake"],
                intent_decision_summary=summaries["intent"],
                memory_decision_summary=summaries["memory"],
                plan_summary=summaries["plan"],
                v35_payload=payload,
                approval_required=True,
                verification_required=True,
                runtime_called=False,
                authoritative_entry=self.AUTHORITATIVE_ENTRY,
                failure_reason=policy_output.reason,
                evidence_debug_summary=_debug_with_payload(summaries["debug"], payload),
            )

        if base_dir is None or not str(base_dir).strip():
            return V4RuntimeBridgeResult(
                status="ready",
                raw_user_goal=raw_goal.strip(),
                goal_intake_summary=summaries["intake"],
                intent_decision_summary=summaries["intent"],
                memory_decision_summary=summaries["memory"],
                plan_summary=summaries["plan"],
                v35_payload=payload,
                approval_required=False,
                verification_required=verification_required,
                runtime_called=False,
                authoritative_entry=self.AUTHORITATIVE_ENTRY,
                failure_reason="base_dir_required_for_runtime_submission",
                evidence_debug_summary=_debug_with_payload(summaries["debug"], payload),
            )

        try:
            runtime_result = self.outcome_runner(
                payload.goal_input,
                str(base_dir).strip(),
                store_path=str(store_path or DEFAULT_STORE_PATH),
                memory_path=str(memory_path or DEFAULT_MEMORY_PATH),
                planning_context=payload.planning_context,
            )
        except ValueError as error:
            return V4RuntimeBridgeResult(
                status="failed",
                raw_user_goal=raw_goal.strip(),
                goal_intake_summary=summaries["intake"],
                intent_decision_summary=summaries["intent"],
                memory_decision_summary=summaries["memory"],
                plan_summary=summaries["plan"],
                v35_payload=payload,
                approval_required=False,
                verification_required=verification_required,
                runtime_called=True,
                authoritative_entry=self.AUTHORITATIVE_ENTRY,
                failure_reason=str(error),
                evidence_debug_summary=_debug_with_payload(summaries["debug"], payload),
                runtime_result={"error": str(error)},
            )

        if runtime_result.get("completed") is not True:
            return V4RuntimeBridgeResult(
                status="failed",
                raw_user_goal=raw_goal.strip(),
                goal_intake_summary=summaries["intake"],
                intent_decision_summary=summaries["intent"],
                memory_decision_summary=summaries["memory"],
                plan_summary=summaries["plan"],
                v35_payload=payload,
                approval_required=False,
                verification_required=verification_required,
                runtime_called=True,
                authoritative_entry=self.AUTHORITATIVE_ENTRY,
                failure_reason="runtime_outcome_not_completed",
                evidence_debug_summary=_debug_with_payload(summaries["debug"], payload),
                runtime_result=_runtime_summary(runtime_result),
            )

        return V4RuntimeBridgeResult(
            status="submitted",
            raw_user_goal=raw_goal.strip(),
            goal_intake_summary=summaries["intake"],
            intent_decision_summary=summaries["intent"],
            memory_decision_summary=summaries["memory"],
            plan_summary=summaries["plan"],
            v35_payload=payload,
            approval_required=False,
            verification_required=verification_required,
            runtime_called=True,
            authoritative_entry=self.AUTHORITATIVE_ENTRY,
            evidence_debug_summary=_debug_with_payload(summaries["debug"], payload),
            runtime_result=_runtime_summary(runtime_result),
        )


def format_runtime_bridge_summary(result: V4RuntimeBridgeResult) -> str:
    lines = [
        f"bridge_status: {result.status}",
        f"goal_type: {result.goal_intake_summary.get('goal_type', 'unknown')}",
        f"v3_5_payload_created: {str(result.v35_payload is not None).lower()}",
        f"approval_required: {str(result.approval_required).lower()}",
        f"verification_required: {str(result.verification_required).lower()}",
        f"runtime_called: {str(result.runtime_called).lower()}",
        f"authoritative_entry: {result.authoritative_entry}",
    ]
    if result.status == "blocked":
        lines.extend(
            [
                f"failure_reason: {result.failure_reason}",
                f"required_clarification: {result.required_clarification or 'none'}",
                f"safe_default: {result.safe_default or 'none'}",
            ]
        )
        return "\n".join(lines)

    if result.failure_reason:
        lines.append(f"failure_reason: {result.failure_reason}")
    if result.plan_summary:
        lines.append(f"goal_summary: {result.plan_summary.get('goal_summary')}")
    if result.v35_payload is not None:
        lines.append(f"runtime_eligible: {str(result.v35_payload.runtime_eligible).lower()}")
    if result.runtime_result is not None:
        lines.append(f"runtime_executed: {str(result.runtime_called).lower()}")
        lines.append(f"runtime_completed: {result.runtime_result.get('completed')}")
        lines.append(f"runtime_verified: {result.runtime_result.get('verified')}")
    return "\n".join(lines)


def _summaries_from_planning(
    planning_result: PlanningServiceResult,
    raw_goal: str,
) -> dict:
    intake = planning_result.intake
    interpretation = planning_result.interpretation
    clarification = planning_result.clarification
    memory = planning_result.memory_decision

    plan_summary = None
    if planning_result.plan is not None:
        plan = planning_result.plan
        verification = planning_result.verification
        plan_summary = {
            "goal_summary": plan.goal_summary,
            "success_criteria": list(plan.success_criteria),
            "verification_approach": plan.verification_approach,
            "risk_level": plan.risk_level,
            "approval_required": plan.approval_required,
            "task_count": len(plan.tasks),
            "evidence_required": list(verification.evidence_required) if verification else [],
        }

    return {
        "intake": {
            "raw_input": raw_goal,
            "interpreted_goal": intake.interpreted_goal,
            "goal_type": intake.goal_type,
            "risk_hint": intake.risk_hint,
        },
        "intent": {
            "confidence": interpretation.confidence,
            "clarification_status": clarification.status,
            "question": clarification.question,
            "why_needed": clarification.why_needed,
        },
        "memory": {
            "memory_needed": memory.memory_needed,
            "memory_types": list(memory.memory_types),
            "recall_query": memory.recall_query,
        },
        "plan": plan_summary,
        "debug": {
            "planning_status": planning_result.status,
            "provider_status": planning_result.provider_status,
            "used_fallback": planning_result.used_fallback,
        },
    }


def _approval_required(planning_result: PlanningServiceResult) -> bool:
    if planning_result.plan is not None:
        return bool(planning_result.plan.approval_required)
    return planning_result.intake.risk_hint in {"high", "critical"}


def _debug_with_payload(debug: dict, payload: V4RuntimeBridgePayload) -> dict:
    merged = dict(debug)
    merged["runtime_eligible"] = payload.runtime_eligible
    merged["runtime_block_reason"] = payload.runtime_block_reason
    merged["authoritative_entry"] = payload.authoritative_entry
    return merged


def _runtime_summary(runtime_result: dict) -> dict:
    run = runtime_result.get("run") or {}
    return {
        "authoritative_entry": runtime_result.get("authoritative_entry", AUTHORITATIVE_ENTRY),
        "run_id": run.get("run_id"),
        "completed": runtime_result.get("completed"),
        "verified": runtime_result.get("verified"),
        "run_status": run.get("status"),
    }


def _evaluate_bridge_policy(
    planning_result: PlanningServiceResult,
    raw_goal: str,
    *,
    execute_runtime: bool,
):
    from core.services.v4.capability_registry import load_capability_fact_bundle
    from core.services.v4.status_aggregator import build_status_evidence_bundle

    intake = planning_result.intake
    plan = planning_result.plan
    known_context = list(intake.known_context)

    evidence_bundle = None
    try:
        evidence_bundle = build_status_evidence_bundle(query=raw_goal)
    except ValueError:
        evidence_bundle = None

    cap_bundle = load_capability_fact_bundle(load_config_from_env=False)
    available = sum(
        1 for record in cap_bundle.records if record.health_status == "available"
    )
    provider_unavailable = sum(
        1
        for record in cap_bundle.records
        if record.requires_provider and record.health_status != "available"
    )
    capability_state = {
        "available_count": available,
        "required_provider_unavailable": provider_unavailable > 0,
    }

    runtime_eligible = False
    if plan is not None:
        runtime_eligible = not bool(plan.approval_required)

    policy_input = build_policy_input_from_bridge_context(
        raw_goal=raw_goal,
        goal_type=intake.goal_type,
        risk_level=plan.risk_level if plan is not None else intake.risk_hint,
        tool_need=intake.tool_need,
        clarification_required=intake.clarification_required
        or planning_result.status == "blocked",
        known_context=known_context,
        provider_teacher_result=provider_teacher_metadata_from_context(known_context),
        lesson_matches=[
            {"match": entry}
            for entry in known_context
            if entry.startswith("semantic_lesson_match:")
        ],
        evidence_bundle=evidence_bundle,
        capability_state=capability_state,
        identity_status_state=None,
        runtime_eligibility=runtime_eligible,
        approval_state="none",
        owner_confirmation_state="none",
        execute_runtime_requested=execute_runtime,
    )
    return evaluate_intelligence_policy(policy_input)
