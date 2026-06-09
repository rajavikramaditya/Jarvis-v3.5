# =========================================================
# FILE: core/services/v4/memory_need_classifier.py
# JARVIS v4 - MEMORY NEED CLASSIFIER (Phase 6)
# =========================================================

from core.contracts.v4.reasoning import GoalIntakeResult, IntentInterpretation
from core.services.v4.goal_intake_analyzer import normalize_text
from core.services.v4.memory_types import (
    GOAL_TYPE_MEMORY_TYPES,
    PAST_DECISION_SIGNALS,
    PREFERENCE_SIGNALS,
    PROJECT_SIGNALS,
    V4_MEMORY_REASONING_TYPES,
)


def classify_memory_need(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation | None = None,
) -> tuple[bool, set[str], str]:
    if not isinstance(intake, GoalIntakeResult):
        raise ValueError("intake_must_be_goal_intake_result")

    text = normalize_text(intake.raw_input)
    memory_types = set(GOAL_TYPE_MEMORY_TYPES.get(intake.goal_type, set()))

    if _contains_any(text, PREFERENCE_SIGNALS):
        memory_types.update(
            {"coding_conventions", "user_profile_preferences", "project_context"}
        )

    if _contains_any(text, PAST_DECISION_SIGNALS):
        memory_types.update({"past_decisions", "project_context", "episodic_runs"})

    if _contains_any(text, PROJECT_SIGNALS) and intake.goal_type != "casual_answer":
        memory_types.update({"project_context", "active_goals"})

    if intake.memory_need:
        memory_types.add("project_context")

    if interpretation is not None and "memory_may_be_needed_later" in interpretation.assumptions:
        memory_types.add("project_context")

    memory_types = {item for item in memory_types if item in V4_MEMORY_REASONING_TYPES}

    if intake.goal_type == "casual_answer" and not _contains_any(
        text,
        PROJECT_SIGNALS + PAST_DECISION_SIGNALS,
    ):
        return False, set(), "General explanation does not require personal or project memory."

    if intake.goal_type == "uncertain" and not _contains_any(text, PREFERENCE_SIGNALS):
        return False, set(), "Unclear request; memory recall should wait until intent is clarified."

    if not memory_types and not intake.memory_need:
        return False, set(), "Current request can proceed without durable memory recall."

    reason = _reason_for_memory(intake, memory_types)
    return True, memory_types, reason


def filter_relevant_memory_types(
    memory_types: set[str],
    *,
    available_types: set[str] | None = None,
    ignored_types: set[str] | None = None,
) -> list[str]:
    selected = set(memory_types)
    if available_types is not None:
        selected &= set(available_types)
    if ignored_types:
        selected -= set(ignored_types)
    return sorted(selected)


def _reason_for_memory(intake: GoalIntakeResult, memory_types: set[str]) -> str:
    if intake.goal_type == "memory_recall":
        return "Answer depends on prior project decisions or recorded history."
    if intake.goal_type == "project_planning":
        return "Previous project decisions and active goals affect the next step."
    if intake.goal_type == "coding" and "coding_conventions" in memory_types:
        return "Coding work should follow stored user/project conventions."
    if intake.goal_type == "research":
        return "Research scope should align with project context and user preferences."
    if "past_decisions" in memory_types:
        return "Past decisions are required to answer this request safely."
    if memory_types:
        return "Targeted project or user memory should inform the next reasoning step."
    return "Memory is not required for this request."


def _contains_any(text: str, phrases: tuple[str, ...]) -> bool:
    return any(phrase in text for phrase in phrases)
