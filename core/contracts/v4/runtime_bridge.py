# =========================================================
# FILE: core/contracts/v4/runtime_bridge.py
# JARVIS v4 - RUNTIME BRIDGE CONTRACTS (Phase 8)
# =========================================================
#
# CONTRACT:
# - Structured bridge result between v4 reasoning and v3.5 runtime
# - No runtime execution in contract layer
# =========================================================

from dataclasses import dataclass, field

V4_BRIDGE_STATUSES = {
    "blocked",
    "ready",
    "submitted",
    "failed",
    "rejected",
}


def _require_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload_must_be_dict")


def _require_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value


def _require_bool(value, field_name):
    if not isinstance(value, bool):
        raise ValueError(f"{field_name}_must_be_bool")
    return value


def _validate_choice(value, allowed, field_name):
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return value


def _validate_optional_dict(value, field_name):
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError(f"{field_name}_must_be_dict")
    return dict(value)


@dataclass
class V4RuntimeBridgePayload:
    goal_input: dict
    goal_request: dict
    planning_context: dict
    runtime_eligible: bool
    runtime_block_reason: str | None = None
    authoritative_entry: str = "run_goal_outcome"

    def __post_init__(self):
        if not isinstance(self.goal_input, dict):
            raise ValueError("goal_input_must_be_dict")
        if not isinstance(self.goal_request, dict):
            raise ValueError("goal_request_must_be_dict")
        if not isinstance(self.planning_context, dict):
            raise ValueError("planning_context_must_be_dict")
        _require_bool(self.runtime_eligible, "runtime_eligible")
        self.authoritative_entry = _require_text(self.authoritative_entry, "authoritative_entry")
        if self.runtime_block_reason is not None:
            self.runtime_block_reason = _require_text(
                self.runtime_block_reason,
                "runtime_block_reason",
            )

    def to_dict(self):
        return {
            "goal_input": dict(self.goal_input),
            "goal_request": dict(self.goal_request),
            "planning_context": dict(self.planning_context),
            "runtime_eligible": self.runtime_eligible,
            "runtime_block_reason": self.runtime_block_reason,
            "authoritative_entry": self.authoritative_entry,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            goal_input=dict(payload.get("goal_input") or {}),
            goal_request=dict(payload.get("goal_request") or {}),
            planning_context=dict(payload.get("planning_context") or {}),
            runtime_eligible=bool(payload.get("runtime_eligible", False)),
            runtime_block_reason=payload.get("runtime_block_reason"),
            authoritative_entry=payload.get("authoritative_entry", "run_goal_outcome"),
        )


@dataclass
class V4RuntimeBridgeResult:
    status: str
    raw_user_goal: str
    goal_intake_summary: dict
    intent_decision_summary: dict
    memory_decision_summary: dict
    plan_summary: dict | None
    v35_payload: V4RuntimeBridgePayload | None
    approval_required: bool
    verification_required: bool
    runtime_called: bool
    authoritative_entry: str = "run_goal_outcome"
    failure_reason: str | None = None
    required_clarification: str | None = None
    safe_default: str | None = None
    evidence_debug_summary: dict = field(default_factory=dict)
    runtime_result: dict | None = None

    def __post_init__(self):
        _validate_choice(self.status, V4_BRIDGE_STATUSES, "status")
        self.raw_user_goal = _require_text(self.raw_user_goal, "raw_user_goal")
        if not isinstance(self.goal_intake_summary, dict):
            raise ValueError("goal_intake_summary_must_be_dict")
        if not isinstance(self.intent_decision_summary, dict):
            raise ValueError("intent_decision_summary_must_be_dict")
        if not isinstance(self.memory_decision_summary, dict):
            raise ValueError("memory_decision_summary_must_be_dict")
        if self.plan_summary is not None and not isinstance(self.plan_summary, dict):
            raise ValueError("plan_summary_must_be_dict")
        if self.v35_payload is not None and not isinstance(self.v35_payload, V4RuntimeBridgePayload):
            raise ValueError("v35_payload_must_be_v4_runtime_bridge_payload")
        _require_bool(self.approval_required, "approval_required")
        _require_bool(self.verification_required, "verification_required")
        _require_bool(self.runtime_called, "runtime_called")
        self.authoritative_entry = _require_text(self.authoritative_entry, "authoritative_entry")
        if not isinstance(self.evidence_debug_summary, dict):
            raise ValueError("evidence_debug_summary_must_be_dict")
        if self.status == "blocked" and self.failure_reason is None:
            raise ValueError("blocked_status_requires_failure_reason")
        if self.status in {"ready", "submitted"} and self.v35_payload is None:
            raise ValueError("ready_status_requires_v35_payload")
        if self.status == "submitted" and not self.runtime_called:
            raise ValueError("submitted_status_requires_runtime_called")
        if self.status == "blocked" and self.runtime_called:
            raise ValueError("blocked_status_must_not_call_runtime")
        if self.status == "rejected" and self.runtime_called:
            raise ValueError("rejected_status_must_not_call_runtime")

    def to_dict(self):
        return {
            "status": self.status,
            "raw_user_goal": self.raw_user_goal,
            "goal_intake_summary": dict(self.goal_intake_summary),
            "intent_decision_summary": dict(self.intent_decision_summary),
            "memory_decision_summary": dict(self.memory_decision_summary),
            "plan_summary": dict(self.plan_summary) if self.plan_summary else None,
            "v35_payload": self.v35_payload.to_dict() if self.v35_payload else None,
            "approval_required": self.approval_required,
            "verification_required": self.verification_required,
            "runtime_called": self.runtime_called,
            "authoritative_entry": self.authoritative_entry,
            "failure_reason": self.failure_reason,
            "required_clarification": self.required_clarification,
            "safe_default": self.safe_default,
            "evidence_debug_summary": dict(self.evidence_debug_summary),
            "runtime_result": _validate_optional_dict(self.runtime_result, "runtime_result"),
        }
