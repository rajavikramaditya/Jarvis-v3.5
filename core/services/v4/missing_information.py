# =========================================================
# FILE: core/services/v4/missing_information.py
# JARVIS v4 - MISSING INFORMATION DETECTION (Phase 5)
# =========================================================
#
# CONTRACT:
# - Structured missing-information hints from goal intake
# - Phrase signals only; no regex-heavy parsing
# - No tools, memory, or runtime integration
# =========================================================

from core.contracts.v4.reasoning import GoalIntakeResult
from core.services.v4.goal_intake_analyzer import normalize_text


def detect_missing_information(intake: GoalIntakeResult) -> list[str]:
    if not isinstance(intake, GoalIntakeResult):
        raise ValueError("intake_must_be_goal_intake_result")

    text = normalize_text(intake.raw_input)
    hints = list(intake.missing_information)

    if intake.goal_type in {"repo_inspection", "file_operation", "coding"}:
        if "repo" not in text and "repository" not in text and "codebase" not in text:
            _add_hint(hints, "target_repository")
        if intake.goal_type == "file_operation" and "file" not in text and "files" not in text:
            _add_hint(hints, "target_files")
        if intake.goal_type == "coding" and not _contains_any(
            text,
            ("file", "module", "function", "class", "component", "service"),
        ):
            _add_hint(hints, "target_file")

    if intake.goal_type == "research" and _contains_any(
        text,
        ("best ", "strategy", "compare", "options", "research"),
    ):
        if not _contains_any(
            text,
            ("for ", "about ", "on ", "ke liye", " regarding ", "topic"),
        ):
            _add_hint(hints, "research_scope")

    if intake.goal_type in {"project_planning", "task_planning", "design_planning"}:
        if not _contains_any(
            text,
            ("success", "criteria", "deliverable", "deadline", "by ", "until"),
        ):
            _add_hint(hints, "success_criteria")

    if intake.goal_type in {"approval_action_request", "file_operation"}:
        if intake.risk_hint in {"high", "critical"}:
            _add_hint(hints, "approval_scope")

    if intake.goal_type == "uncertain":
        _add_hint(hints, "user_goal")

    return sorted(set(hints))


def _add_hint(hints: list[str], value: str) -> None:
    if value not in hints:
        hints.append(value)


def _contains_any(text: str, phrases: tuple[str, ...]) -> bool:
    return any(phrase in text for phrase in phrases)
