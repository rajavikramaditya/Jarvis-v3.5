# =========================================================
# FILE: core/services/v4/learning_value_evaluator.py
# JARVIS v4 - LEARNING VALUE EVALUATOR (Phase 13)
# =========================================================

from core.services.v4.learning_correction_classifier import (
    classify_correction,
    is_low_value_message,
)


def evaluate_learning_value(
    text: str,
    *,
    learning_type: str,
    repo_evidence_note: str | None = None,
) -> dict:
    if is_low_value_message(text):
        return {
            "should_learn": False,
            "reason": "Low-value one-off message; learning skipped.",
            "approval_required": False,
            "rejected": False,
        }

    correction_type = classify_correction(text)
    if correction_type == "unsafe_instruction":
        return {
            "should_learn": False,
            "reason": "Unsafe instruction rejected; learning skipped.",
            "approval_required": False,
            "rejected": True,
        }
    if correction_type == "external_instruction":
        return {
            "should_learn": False,
            "reason": "External content treated as data only; not stored as instruction.",
            "approval_required": False,
            "rejected": True,
        }
    if correction_type == "sensitive_memory":
        return {
            "should_learn": True,
            "reason": "Sensitive content requires explicit approval before storage.",
            "approval_required": True,
            "rejected": False,
        }

    if learning_type == "failure_lesson":
        return {
            "should_learn": True,
            "reason": "Failure lesson is useful for future prevention.",
            "approval_required": False,
            "rejected": False,
        }

    if learning_type == "success_lesson":
        return {
            "should_learn": True,
            "reason": "Verified success with evidence may produce a useful lesson candidate.",
            "approval_required": False,
            "rejected": False,
        }

    if learning_type == "skill_candidate":
        return {
            "should_learn": True,
            "reason": "Repeated workflow pattern may justify a skill candidate.",
            "approval_required": True,
            "rejected": False,
        }

    if correction_type == "project_status_process_correction":
        note = repo_evidence_note or "Repository evidence must be checked before changing project facts."
        return {
            "should_learn": True,
            "reason": (
                "User correction recorded as candidate; "
                f"{note} Repository evidence wins over memory."
            ),
            "approval_required": True,
            "rejected": False,
        }

    if learning_type == "user_correction":
        return {
            "should_learn": True,
            "reason": "User correction may influence future planning candidates.",
            "approval_required": True,
            "rejected": False,
        }

    return {
        "should_learn": False,
        "reason": "No useful learning signal detected.",
        "approval_required": False,
        "rejected": False,
    }
