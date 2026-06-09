# Internal validation helpers for v5 read-only dashboard contracts.

from datetime import datetime, timezone
from uuid import uuid4


V5_TASK_STATUSES = {
    "pending",
    "active",
    "paused",
    "completed",
    "cancelled",
    "stale",
}

V5_APPROVAL_STATES = {
    "pending",
    "approved",
    "rejected",
    "expired",
}

V5_VERIFICATION_STATES = {
    "pending",
    "passed",
    "failed",
    "inconclusive",
    "unknown",
}

V5_SYSTEM_HEALTH = {
    "healthy",
    "degraded",
    "unknown",
}

V5_RUN_STATUSES = {
    "pending",
    "running",
    "completed",
    "failed",
    "cancelled",
}

V5_DECISION_TYPES = {
    "approval_required",
    "clarification_required",
    "verification_wait",
    "preference_update",
}

V5_MEMORY_KINDS = {
    "episodic",
    "procedural",
    "working",
    "skill_candidate",
    "unknown",
}

V5_PREFERENCE_KEYS = {
    "display_mode",
    "status_verbosity",
    "default_base_dir_hint",
    "notification_level",
}

V5_PREFERENCE_UPDATE_STATUSES = {
    "pending_approval",
    "rejected",
    "applied",
}

V5_PREFERENCE_SENSITIVITY_LEVELS = {
    "low",
    "medium",
    "high",
}

V5_PREFERENCE_RISK_LEVELS = {
    "low",
    "medium",
    "high",
}

V5_TASK_CONTROL_ACTIONS = {
    "pause",
    "resume",
    "cancel",
}

V5_TASK_CONTROL_ELIGIBILITY = {
    "eligible",
    "not_allowed",
    "not_found",
    "unsupported",
}

V5_TASK_CONTROL_OUTCOMES = {
    "eligible",
    "not_allowed",
    "approval_required",
    "approved",
    "executed",
    "unsupported",
    "not_executed",
    "not_found",
    "failed",
}


def new_id():
    return str(uuid4())


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def require_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload_must_be_dict")


def require_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value


def require_bool(value, field_name):
    if not isinstance(value, bool):
        raise ValueError(f"{field_name}_must_be_bool")
    return value


def require_int(value, field_name, *, minimum=0):
    if not isinstance(value, int):
        raise ValueError(f"{field_name}_must_be_int")
    if value < minimum:
        raise ValueError(f"invalid_{field_name}")
    return value


def require_list(value, field_name):
    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")
    return list(value)


def require_string_list(value, field_name):
    items = require_list(value, field_name)
    for index, item in enumerate(items):
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"invalid_{field_name}_item_{index}")
    return items


def require_dict(value, field_name):
    if not isinstance(value, dict):
        raise ValueError(f"{field_name}_must_be_dict")
    return dict(value)


def validate_optional_text(value, field_name):
    if value is None:
        return None
    return require_text(value, field_name)


def validate_choice(value, allowed, field_name):
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return value


def validate_bounded_preferences(preferences):
    data = require_dict(preferences, "preferences")
    for key, value in data.items():
        if key not in V5_PREFERENCE_KEYS:
            raise ValueError(f"invalid_preference_key_{key}")
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"invalid_preference_value_{key}")
    return data
