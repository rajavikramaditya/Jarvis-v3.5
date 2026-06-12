# =========================================================
# FILE: core/services/v4/planning_service.py
# JARVIS v4 - PLANNING INTELLIGENCE SERVICE (Phase 7)
# =========================================================
#
# CONTRACT:
# - Structured planning from Phase 4/5/6 outputs
# - No tool execution, memory writes, or v3.5 runtime integration
# =========================================================

from dataclasses import dataclass

from core.contracts.v4.provider import ProviderRequest
from core.contracts.v4.provider_config import ProviderConfig
from core.contracts.v4.reasoning import (
    ClarificationDecision,
    GoalIntakeResult,
    IntentInterpretation,
    MemoryUseDecision,
    PlanDraft,
    VerificationStrategy,
    V4_PROVIDER_STATUSES,
)
from core.services.v4.clarification_decision import decide_clarification
from core.services.v4.intent_clarification import IntentClarificationServiceResult
from core.services.v4.memory_conflict import MemoryContextFixture, MemoryEvidenceSnapshot
from core.services.v4.memory_reasoning import MemoryReasoningService, MemoryReasoningServiceResult
from core.services.v4.knowledge_graph import (
    build_default_knowledge_graph,
    enrich_plan_with_graph_context,
)
from core.services.v4.planning_builder import build_plan_and_verification, clarification_blocks_planning
from core.services.v4.planning_validator import validate_plan_bundle
from core.services.v4.reasoning_provider import ReasoningProviderBase, invoke_reasoning_provider

PLAN_OUTPUT_CONTRACT = "PlanDraft"


@dataclass
class PlanningServiceResult:
    status: str
    intake: GoalIntakeResult
    interpretation: IntentInterpretation
    clarification: ClarificationDecision
    memory_decision: MemoryUseDecision
    plan: PlanDraft | None
    verification: VerificationStrategy | None
    blocker: str | None = None
    required_clarification: str | None = None
    safe_default: str | None = None
    provider_status: str | None = None
    used_fallback: bool = False
    message: str | None = None

    def __post_init__(self):
        if self.status not in {"ready", "blocked"}:
            raise ValueError("invalid_planning_status")
        if self.status == "ready":
            if self.plan is None or self.verification is None:
                raise ValueError("missing_ready_plan_artifacts")
        if self.status == "blocked" and self.blocker is None:
            raise ValueError("missing_blocker")
        if self.provider_status is not None and self.provider_status not in V4_PROVIDER_STATUSES:
            raise ValueError("invalid_provider_status")


class PlanningService:
    def __init__(
        self,
        *,
        memory_reasoning: MemoryReasoningService | None = None,
        provider: ReasoningProviderBase | None = None,
        config: ProviderConfig | None = None,
        http_post=None,
    ):
        self.memory_reasoning = memory_reasoning or MemoryReasoningService(
            provider=provider,
            config=config,
            http_post=http_post,
        )
        self.provider = provider

    def plan(
        self,
        raw_input: str,
        *,
        memory_context: MemoryContextFixture | None = None,
        evidence_snapshot: MemoryEvidenceSnapshot | None = None,
    ) -> PlanningServiceResult:
        if not isinstance(raw_input, str) or not raw_input.strip():
            raise ValueError("raw_input_must_be_non_empty")

        context = self.memory_reasoning.evaluate(
            raw_input,
            memory_context=memory_context,
            evidence_snapshot=evidence_snapshot,
        )
        return self.plan_from_context(context)

    def plan_from_context(self, context: MemoryReasoningServiceResult) -> PlanningServiceResult:
        if not isinstance(context, MemoryReasoningServiceResult):
            raise ValueError("context_must_be_memory_reasoning_service_result")

        clarification = self._clarification_from_context(context)
        if clarification_blocks_planning(clarification, context.intake):
            return PlanningServiceResult(
                status="blocked",
                intake=context.intake,
                interpretation=context.interpretation,
                clarification=clarification,
                memory_decision=context.decision,
                plan=None,
                verification=None,
                blocker=clarification.blocked_decision or "clarification_required",
                required_clarification=clarification.question,
                safe_default=clarification.safe_default_if_any,
                provider_status=context.provider_status,
                used_fallback=context.used_fallback,
                message="Planning blocked until clarification is resolved.",
            )

        provider_plan = self._provider_plan(context)
        if provider_plan is not None:
            plan, verification = provider_plan
        else:
            plan, verification = build_plan_and_verification(context)

        graph = build_default_knowledge_graph()
        plan, verification = enrich_plan_with_graph_context(
            plan,
            verification,
            context.intake,
            graph,
        )

        validate_plan_bundle(plan, verification)
        return PlanningServiceResult(
            status="ready",
            intake=context.intake,
            interpretation=context.interpretation,
            clarification=clarification,
            memory_decision=context.decision,
            plan=plan,
            verification=verification,
            provider_status=context.provider_status,
            used_fallback=context.used_fallback,
            message="Structured planning draft created.",
        )

    def _clarification_from_context(
        self,
        context: MemoryReasoningServiceResult,
    ) -> ClarificationDecision:
        return decide_clarification(context.intake, context.interpretation)

    def _provider_plan(
        self,
        context: MemoryReasoningServiceResult,
    ) -> tuple[PlanDraft, VerificationStrategy] | None:
        if self.provider is None:
            return None
        capability = self.provider.capability()
        if not capability.available:
            return None

        request = ProviderRequest(
            profile_id=capability.model_profiles[0].profile_id
            if capability.model_profiles
            else "fake-default",
            output_contract=PLAN_OUTPUT_CONTRACT,
            prompt_context={
                "task": "planning",
                "goal_type": context.intake.goal_type,
                "intake_id": context.intake.intake_id,
            },
        )
        invoke_result = invoke_reasoning_provider(self.provider, request)
        if invoke_result.status != "success" or invoke_result.response is None:
            return None
        payload = invoke_result.response.structured_payload
        plan = PlanDraft.from_dict({**payload, "intake_id": context.intake.intake_id})
        verification = VerificationStrategy(
            intake_id=context.intake.intake_id,
            verification_approach=plan.verification_approach,
            evidence_required=payload.get("evidence_required", ["provider_evidence"]),
            checks=payload.get("checks", ["provider_plan_check"]),
        )
        return plan, verification


def format_planning_summary(result: PlanningServiceResult) -> str:
    lines = [f"status: {result.status}", f"goal_type: {result.intake.goal_type}"]
    if result.status == "blocked":
        lines.extend(
            [
                f"blocker: {result.blocker}",
                f"required_clarification: {result.required_clarification}",
                f"safe_default: {result.safe_default or 'none'}",
            ]
        )
        return "\n".join(lines)

    plan = result.plan
    verification = result.verification
    lines.extend(
        [
            f"goal_summary: {plan.goal_summary}",
            "tasks:",
        ]
    )
    for task in plan.tasks:
        lines.append(f"  - {task.title}: {task.description}")
    lines.append("success_criteria:")
    for item in plan.success_criteria:
        lines.append(f"  - {item}")
    lines.extend(
        [
            f"verification: {plan.verification_approach}",
            f"evidence_required: {', '.join(verification.evidence_required)}",
            f"risk_level: {plan.risk_level}",
            f"approval_required: {str(plan.approval_required).lower()}",
            f"memory_needs: {', '.join(plan.memory_needs) if plan.memory_needs else 'none'}",
            f"tool_needs: {', '.join(plan.tool_needs) if plan.tool_needs else 'none'}",
        ]
    )
    return "\n".join(lines)
