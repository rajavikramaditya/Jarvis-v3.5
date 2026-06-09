# =========================================================
# FILE: core/contracts/v4/learning.py
# JARVIS v4 - LEARNING INTEGRATION CONTRACTS (Phase 13)
# =========================================================

from dataclasses import dataclass, field

V4_LEARNING_STATUSES = {
    "learned",
    "pending_approval",
    "skipped",
    "rejected",
    "failed",
    "not_needed",
}

V4_LEARNING_TYPES = {
    "user_correction",
    "failure_lesson",
    "success_lesson",
    "replay_case_candidate",
    "skill_candidate",
    "not_applicable",
}


def _require_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value


def _require_bool(value, field_name):
    if not isinstance(value, bool):
        raise ValueError(f"{field_name}_must_be_bool")
    return value


def _require_list(value, field_name):
    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")
    return list(value)


def _validate_choice(value, allowed, field_name):
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return value


@dataclass
class V4LearningIntegrationResult:
    status: str
    learning_type: str
    source_event: str
    should_learn: bool
    reason: str
    approval_required: bool
    stored: bool
    inspectable_summary: str
    memory_update_candidate: dict | None = None
    correction_record: dict | None = None
    failure_lesson: dict | None = None
    success_lesson: dict | None = None
    replay_case_candidate: dict | None = None
    skill_candidate: dict | None = None
    storage_reference: str | None = None
    skipped_reason: str | None = None

    def __post_init__(self):
        _validate_choice(self.status, V4_LEARNING_STATUSES, "status")
        _validate_choice(self.learning_type, V4_LEARNING_TYPES, "learning_type")
        self.source_event = _require_text(self.source_event, "source_event")
        _require_bool(self.should_learn, "should_learn")
        self.reason = _require_text(self.reason, "reason")
        _require_bool(self.approval_required, "approval_required")
        _require_bool(self.stored, "stored")
        self.inspectable_summary = _require_text(
            self.inspectable_summary,
            "inspectable_summary",
        )
        if self.status == "learned" and not self.stored:
            raise ValueError("learned_status_requires_stored_true")
        if self.status == "skipped" and self.stored:
            raise ValueError("skipped_status_must_not_store")

    def to_dict(self):
        return {
            "status": self.status,
            "learning_type": self.learning_type,
            "source_event": self.source_event,
            "should_learn": self.should_learn,
            "reason": self.reason,
            "approval_required": self.approval_required,
            "stored": self.stored,
            "inspectable_summary": self.inspectable_summary,
            "memory_update_candidate": self.memory_update_candidate,
            "correction_record": self.correction_record,
            "failure_lesson": self.failure_lesson,
            "success_lesson": self.success_lesson,
            "replay_case_candidate": self.replay_case_candidate,
            "skill_candidate": self.skill_candidate,
            "storage_reference": self.storage_reference,
            "skipped_reason": self.skipped_reason,
        }
