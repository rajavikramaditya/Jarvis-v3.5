# =========================================================
# FILE: core/services/v4/runtime_request_mapper.py
# JARVIS v4 - V3.5 RUNTIME REQUEST MAPPER (Phase 8)
# =========================================================
#
# CONTRACT:
# - Map validated v4 planning output to v3.5-compatible run input
# - Preserve success criteria, verification, risk, and approval metadata
# - No runtime execution
# =========================================================

from core.contracts.v4.runtime_bridge import V4RuntimeBridgePayload
from core.services.v4.planning_service import PlanningServiceResult
from core.services.v4.planning_validator import validate_plan_bundle

AUTHORITATIVE_ENTRY = "run_goal_outcome"

_READ_ONLY_RUNTIME_GOALS = {
    "project_planning": ("read_file", "PROJECT_STATUS.md"),
    "task_planning": ("read_file", "PROJECT_STATUS.md"),
    "repo_inspection": ("read_file", "README.md"),
    "memory_recall": ("read_file", "PROJECT_STATUS.md"),
}


def map_planning_to_v35_payload(
    planning_result: PlanningServiceResult,
    *,
    raw_user_goal: str,
) -> V4RuntimeBridgePayload:
    if not isinstance(planning_result, PlanningServiceResult):
        raise ValueError("planning_result_must_be_planning_service_result")
    if planning_result.status != "ready":
        raise ValueError("planning_result_not_ready")
    if planning_result.plan is None or planning_result.verification is None:
        raise ValueError("missing_plan_artifacts")

    validate_plan_bundle(planning_result.plan, planning_result.verification)

    plan = planning_result.plan
    verification = planning_result.verification
    intake = planning_result.intake

    goal_input, runtime_eligible, block_reason = _goal_input_for_plan(
        intake.goal_type,
        plan,
        approval_required=plan.approval_required,
        risk_level=plan.risk_level,
    )

    goal_request = {
        "title": plan.goal_summary,
        "objective": plan.goal_summary,
        "constraints": _constraints(plan),
        "acceptance_criteria": list(plan.success_criteria),
        "goal_id": intake.intake_id,
    }

    planning_context = {
        "v4_bridge": {
            "raw_user_goal": raw_user_goal,
            "intake_id": intake.intake_id,
            "goal_type": intake.goal_type,
            "interpreted_goal": intake.interpreted_goal,
            "plan_id": plan.plan_id,
            "goal_summary": plan.goal_summary,
            "success_criteria": list(plan.success_criteria),
            "verification_approach": plan.verification_approach,
            "verification_strategy": verification.to_dict(),
            "risk_level": plan.risk_level,
            "approval_required": plan.approval_required,
            "plan_tasks": [task.to_dict() for task in plan.tasks],
            "memory_needs": list(plan.memory_needs),
            "tool_needs": list(plan.tool_needs),
        }
    }

    return V4RuntimeBridgePayload(
        goal_input=goal_input,
        goal_request=goal_request,
        planning_context=planning_context,
        runtime_eligible=runtime_eligible,
        runtime_block_reason=block_reason,
        authoritative_entry=AUTHORITATIVE_ENTRY,
    )


def _goal_input_for_plan(
    goal_type: str,
    plan,
    *,
    approval_required: bool,
    risk_level: str,
) -> tuple[dict, bool, str | None]:
    if approval_required:
        return (
            _minimal_goal_input(plan, goal_type),
            False,
            "approval_required_before_runtime",
        )
    if risk_level not in {"read"}:
        return (
            _minimal_goal_input(plan, goal_type),
            False,
            "risk_level_requires_approval",
        )

    mapping = _READ_ONLY_RUNTIME_GOALS.get(goal_type)
    if mapping is None:
        return (
            _minimal_goal_input(plan, goal_type),
            False,
            "goal_type_not_runtime_eligible",
        )

    operation, path = mapping
    return (
        {
            "goal": operation,
            "path": path,
            "title": plan.goal_summary,
            "goal_id": plan.intake_id,
        },
        True,
        None,
    )


def _minimal_goal_input(plan, goal_type: str) -> dict:
    return {
        "goal": "read_file",
        "path": "PROJECT_STATUS.md" if goal_type in {"project_planning", "task_planning"} else "",
        "title": plan.goal_summary,
        "goal_id": plan.intake_id,
    }


def _constraints(plan) -> list[str]:
    constraints = ["read_only", "v4_bridge"]
    constraints.extend(plan.dependencies)
    return sorted(set(item for item in constraints if isinstance(item, str) and item.strip()))
