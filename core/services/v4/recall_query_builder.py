# =========================================================
# FILE: core/services/v4/recall_query_builder.py
# JARVIS v4 - RECALL QUERY BUILDER (Phase 6)
# =========================================================

from core.contracts.v4.reasoning import GoalIntakeResult
from core.services.v4.goal_intake_analyzer import normalize_text


def build_recall_query(intake: GoalIntakeResult, memory_types: list[str]) -> str:
    if not memory_types:
        raise ValueError("memory_types_must_not_be_empty")

    text = normalize_text(intake.raw_input)

    if intake.goal_type == "memory_recall" and "freeze" in text and "v3.5" in text:
        return "v3.5 freeze certification decision"

    if intake.goal_type == "project_planning":
        return "jarvis v4 project status active goals past decisions next checkpoint"

    if intake.goal_type == "coding" and "coding_conventions" in memory_types:
        return "user coding conventions preferences project coding rules"

    if intake.goal_type == "research":
        return "project provider strategy preferences research scope constraints"

    if intake.goal_type == "task_planning":
        return "active goals upcoming tasks project planning context"

    if "past_decisions" in memory_types:
        return " ".join(_focused_terms(memory_types + ["past decision"]))

    return " ".join(_focused_terms(memory_types))


def _focused_terms(memory_types: list[str]) -> list[str]:
    mapping = {
        "user_profile_preferences": "user preferences",
        "project_context": "project context",
        "active_goals": "active goals",
        "past_decisions": "past decisions",
        "episodic_runs": "recent runs",
        "user_corrections": "user corrections",
        "known_failures": "known failures",
        "skills_procedures": "skills procedures",
        "research_artifacts": "research artifacts",
        "coding_conventions": "coding conventions",
    }
    return [mapping[item] for item in memory_types if item in mapping]


def is_targeted_recall_query(query: str) -> bool:
    normalized = normalize_text(query)
    blocked = (
        "full history",
        "all memories",
        "everything stored",
        "complete memory dump",
    )
    return not any(token in normalized for token in blocked)
