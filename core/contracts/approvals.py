# =========================================================
# FILE: core/contracts/approvals.py
# JARVIS v3.5 - FOUNDATION APPROVAL CONTRACTS
# =========================================================
#
# CONTRACT:
# - Durable approval contract shapes only
# - No runtime integration
# - No user I/O
# - No approval gate, policy service, or execution behavior
# =========================================================

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


class RiskLevel(str, Enum):
    READ = "read"
    LOCAL_WRITE = "local_write"
    EXTERNAL_WRITE = "external_write"
    DESTRUCTIVE = "destructive"


APPROVAL_DECISIONS = {
    "pending",
    "approved",
    "rejected",
    "expired",
}


def _new_id():
    return str(uuid4())


def _now():
    return datetime.now(timezone.utc).isoformat()


def _require_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload_must_be_dict")


def _require_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value


def _validate_risk_level(value):
    if isinstance(value, RiskLevel):
        return value.value

    if value not in {risk.value for risk in RiskLevel}:
        raise ValueError("invalid_risk_level")

    return value


def _validate_decision(value):
    if value not in APPROVAL_DECISIONS:
        raise ValueError("invalid_decision")

    return value


@dataclass
class ApprovalRequest:
    action_id: str
    requested_by: str
    risk_level: str
    reason: str
    approval_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.approval_id = _require_text(self.approval_id, "approval_id")
        self.action_id = _require_text(self.action_id, "action_id")
        self.requested_by = _require_text(self.requested_by, "requested_by")
        self.risk_level = _validate_risk_level(self.risk_level)
        self.reason = _require_text(self.reason, "reason")
        self.created_at = _require_text(self.created_at, "created_at")

    def to_dict(self):
        return {
            "approval_id": self.approval_id,
            "action_id": self.action_id,
            "requested_by": self.requested_by,
            "risk_level": self.risk_level,
            "reason": self.reason,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            approval_id=payload.get("approval_id", _new_id()),
            action_id=payload.get("action_id"),
            requested_by=payload.get("requested_by"),
            risk_level=payload.get("risk_level"),
            reason=payload.get("reason"),
            created_at=payload.get("created_at", _now()),
        )


@dataclass
class ApprovalDecision:
    approval_id: str
    decision: str
    rationale: str
    decided_by: str
    decided_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.approval_id = _require_text(self.approval_id, "approval_id")
        self.decision = _validate_decision(self.decision)
        self.rationale = _require_text(self.rationale, "rationale")
        self.decided_by = _require_text(self.decided_by, "decided_by")
        self.decided_at = _require_text(self.decided_at, "decided_at")

    def to_dict(self):
        return {
            "approval_id": self.approval_id,
            "decision": self.decision,
            "rationale": self.rationale,
            "decided_by": self.decided_by,
            "decided_at": self.decided_at,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            approval_id=payload.get("approval_id"),
            decision=payload.get("decision"),
            rationale=payload.get("rationale"),
            decided_by=payload.get("decided_by"),
            decided_at=payload.get("decided_at", _now()),
        )
