# =========================================================
# FILE: core/services/v4/intent_interpreter.py
# JARVIS v4 - INTENT INTERPRETER (Phase 5)
# =========================================================
#
# CONTRACT:
# - Structured intent interpretation from goal intake
# - Deterministic behavior for tests
# - No tools, memory, planning, or runtime integration
# =========================================================

from core.contracts.v4.reasoning import GoalIntakeResult, IntentInterpretation
from core.services.v4.missing_information import detect_missing_information

WORKFLOW_BY_GOAL_TYPE = {
    "greeting": "informational_response",
    "identity": "informational_response",
    "capabilities": "informational_response",
    "status_request": "informational_response",
    "casual_answer": "informational_response",
    "design_planning": "planning_intake",
    "project_planning": "planning_intake",
    "research": "research_intake",
    "coding": "coding_intake",
    "repo_inspection": "inspection_intake",
    "file_operation": "operation_intake",
    "memory_recall": "memory_intake",
    "task_planning": "task_intake",
    "approval_action_request": "approval_intake",
    "uncertain": "clarification_intake",
}

PROCEED_READY_GOAL_TYPES = {
    "greeting",
    "identity",
    "capabilities",
    "status_request",
    "casual_answer",
    "memory_recall",
}


def interpret_intent(intake: GoalIntakeResult) -> IntentInterpretation:
    if not isinstance(intake, GoalIntakeResult):
        raise ValueError("intake_must_be_goal_intake_result")

    missing_information = detect_missing_information(intake)
    confidence = _confidence_for_intake(intake, missing_information)
    assumptions = _assumptions_for_intake(intake)

    return IntentInterpretation(
        intake_id=intake.intake_id,
        interpreted_goal=intake.interpreted_goal,
        goal_type=intake.goal_type,
        domain=intake.domain,
        expected_output=intake.expected_output,
        workflow_type=WORKFLOW_BY_GOAL_TYPE[intake.goal_type],
        constraints=list(intake.constraints),
        assumptions=assumptions,
        missing_information=missing_information,
        confidence=confidence,
    )


def recommendation_for_intake(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation,
    *,
    clarification_required: bool,
) -> tuple[str, str]:
    if clarification_required:
        if intake.goal_type == "uncertain":
            return "clarify", "User goal is unclear and must be narrowed before proceeding."
        if intake.risk_hint in {"high", "critical"}:
            return "clarify", "Side-effect risk requires a targeted clarification before proceeding."
        return "clarify", "Required details are missing for a safe next step."

    if intake.goal_type in PROCEED_READY_GOAL_TYPES:
        return "proceed", "Request is low-risk and can proceed to the next reasoning phase."

    if intake.goal_type in {"repo_inspection", "research", "project_planning", "task_planning", "design_planning"}:
        return "proceed", "Scope is sufficient for a later read-only or planning phase."

    return "proceed", "No blocking clarification is required at intake time."


def _confidence_for_intake(
    intake: GoalIntakeResult,
    missing_information: list[str],
) -> float:
    confidence = 0.85
    if intake.goal_type == "uncertain":
        confidence = 0.25
    elif missing_information:
        confidence = max(0.35, 0.85 - (0.1 * len(missing_information)))
    if intake.clarification_required:
        confidence = min(confidence, 0.55)
    return round(confidence, 2)


def _assumptions_for_intake(intake: GoalIntakeResult) -> list[str]:
    assumptions = []
    if intake.tool_need:
        assumptions.append("tools_may_be_needed_later")
    if intake.memory_need:
        assumptions.append("memory_may_be_needed_later")
    if intake.goal_type == "repo_inspection":
        assumptions.append("read_only_inspection_preferred")
    if intake.goal_type == "file_operation" and intake.risk_hint in {"high", "critical"}:
        assumptions.append("destructive_action_requires_approval")
    return assumptions
