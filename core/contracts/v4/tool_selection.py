# =========================================================
# FILE: core/contracts/v4/tool_selection.py
# JARVIS v4 - TOOL SELECTION RESULT (Phase 10)
# =========================================================

from dataclasses import dataclass, field

from core.contracts.v4.reasoning import ToolUseDecision, V4_RISK_LEVELS

V4_TOOL_SELECTION_STATUSES = {
    "selected",
    "no_tool_needed",
    "blocked",
    "invalid_arguments",
    "tool_not_found",
}

V4_SIDE_EFFECT_TYPES = {
    "none",
    "read_only",
    "draft",
    "write",
    "delete",
    "external",
    "proposal_only",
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


def _require_list(value, field_name):
    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")
    return list(value)


def _validate_choice(value, allowed, field_name):
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return value


@dataclass
class ToolSelectionResult:
    status: str
    reason: str
    risk_level: str
    approval_required: bool
    side_effect_type: str
    selected_tool: str | None = None
    candidate_tools: list[str] = field(default_factory=list)
    required_inputs: dict = field(default_factory=dict)
    missing_inputs: list[str] = field(default_factory=list)
    approval_reason: str | None = None
    verification_hint: str | None = None
    blocked_reason: str | None = None
    safety_notes: list[str] = field(default_factory=list)
    tool_decision: ToolUseDecision | None = None

    def __post_init__(self):
        _validate_choice(self.status, V4_TOOL_SELECTION_STATUSES, "status")
        self.reason = _require_text(self.reason, "reason")
        self.risk_level = _validate_choice(self.risk_level, V4_RISK_LEVELS, "risk_level")
        _require_bool(self.approval_required, "approval_required")
        _validate_choice(self.side_effect_type, V4_SIDE_EFFECT_TYPES, "side_effect_type")
        self.candidate_tools = _require_list(self.candidate_tools, "candidate_tools")
        if not isinstance(self.required_inputs, dict):
            raise ValueError("required_inputs_must_be_dict")
        self.missing_inputs = _require_list(self.missing_inputs, "missing_inputs")
        self.safety_notes = _require_list(self.safety_notes, "safety_notes")
        if self.status == "selected" and not self.selected_tool:
            raise ValueError("selected_status_requires_tool")
        if self.status == "blocked" and not self.blocked_reason:
            raise ValueError("blocked_status_requires_blocked_reason")

    def to_dict(self):
        return {
            "status": self.status,
            "selected_tool": self.selected_tool,
            "candidate_tools": list(self.candidate_tools),
            "reason": self.reason,
            "required_inputs": dict(self.required_inputs),
            "missing_inputs": list(self.missing_inputs),
            "risk_level": self.risk_level,
            "approval_required": self.approval_required,
            "approval_reason": self.approval_reason,
            "side_effect_type": self.side_effect_type,
            "verification_hint": self.verification_hint,
            "blocked_reason": self.blocked_reason,
            "safety_notes": list(self.safety_notes),
            "tool_decision": self.tool_decision.to_dict() if self.tool_decision else None,
        }
