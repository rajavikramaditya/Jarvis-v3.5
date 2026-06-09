# JARVIS v5 - TASK LIFECYCLE CONTROL CONTRACTS (Phase 8)

from dataclasses import dataclass, field

from core.contracts.v5._validators import (
    V5_TASK_CONTROL_ACTIONS,
    V5_TASK_CONTROL_ELIGIBILITY,
    V5_TASK_CONTROL_OUTCOMES,
    new_id,
    now_iso,
    require_bool,
    require_payload,
    require_text,
    validate_choice,
    validate_optional_text,
)


@dataclass
class TaskLifecycleInspection:
    task_id: str
    action: str
    eligibility: str
    summary: str
    inspection_id: str = field(default_factory=new_id)
    run_id: str | None = None
    current_status: str | None = None
    target_status: str | None = None
    approval_required: bool = False
    action_id: str | None = None

    def __post_init__(self):
        self.inspection_id = require_text(self.inspection_id, "inspection_id")
        self.task_id = require_text(self.task_id, "task_id")
        self.action = validate_choice(self.action, V5_TASK_CONTROL_ACTIONS, "action")
        self.eligibility = validate_choice(
            self.eligibility,
            V5_TASK_CONTROL_ELIGIBILITY,
            "eligibility",
        )
        self.summary = require_text(self.summary, "summary")
        self.run_id = validate_optional_text(self.run_id, "run_id")
        self.current_status = validate_optional_text(self.current_status, "current_status")
        self.target_status = validate_optional_text(self.target_status, "target_status")
        require_bool(self.approval_required, "approval_required")
        self.action_id = validate_optional_text(self.action_id, "action_id")

    def to_dict(self):
        return {
            "inspection_id": self.inspection_id,
            "task_id": self.task_id,
            "run_id": self.run_id,
            "action": self.action,
            "eligibility": self.eligibility,
            "current_status": self.current_status,
            "target_status": self.target_status,
            "approval_required": self.approval_required,
            "action_id": self.action_id,
            "summary": self.summary,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            inspection_id=payload.get("inspection_id", new_id()),
            task_id=payload.get("task_id", ""),
            run_id=payload.get("run_id"),
            action=payload.get("action", "pause"),
            eligibility=payload.get("eligibility", "not_allowed"),
            current_status=payload.get("current_status"),
            target_status=payload.get("target_status"),
            approval_required=payload.get("approval_required", False),
            action_id=payload.get("action_id"),
            summary=payload.get("summary", ""),
        )


@dataclass
class TaskLifecycleProposal:
    task_id: str
    action: str
    status: str
    summary: str
    reason: str
    requested_by: str
    proposal_id: str = field(default_factory=new_id)
    run_id: str | None = None
    current_status: str | None = None
    target_status: str | None = None
    approval_required: bool = False
    action_id: str | None = None
    audit_reference: str | None = None

    def __post_init__(self):
        self.proposal_id = require_text(self.proposal_id, "proposal_id")
        self.task_id = require_text(self.task_id, "task_id")
        self.action = validate_choice(self.action, V5_TASK_CONTROL_ACTIONS, "action")
        self.status = validate_choice(self.status, V5_TASK_CONTROL_OUTCOMES, "status")
        self.summary = require_text(self.summary, "summary")
        self.reason = require_text(self.reason, "reason")
        self.requested_by = require_text(self.requested_by, "requested_by")
        self.run_id = validate_optional_text(self.run_id, "run_id")
        self.current_status = validate_optional_text(self.current_status, "current_status")
        self.target_status = validate_optional_text(self.target_status, "target_status")
        require_bool(self.approval_required, "approval_required")
        self.action_id = validate_optional_text(self.action_id, "action_id")
        self.audit_reference = validate_optional_text(self.audit_reference, "audit_reference")

    def to_dict(self):
        return {
            "proposal_id": self.proposal_id,
            "task_id": self.task_id,
            "run_id": self.run_id,
            "action": self.action,
            "status": self.status,
            "summary": self.summary,
            "reason": self.reason,
            "requested_by": self.requested_by,
            "current_status": self.current_status,
            "target_status": self.target_status,
            "approval_required": self.approval_required,
            "action_id": self.action_id,
            "audit_reference": self.audit_reference,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            proposal_id=payload.get("proposal_id", new_id()),
            task_id=payload.get("task_id", ""),
            run_id=payload.get("run_id"),
            action=payload.get("action", "pause"),
            status=payload.get("status", "not_allowed"),
            summary=payload.get("summary", ""),
            reason=payload.get("reason", ""),
            requested_by=payload.get("requested_by", ""),
            current_status=payload.get("current_status"),
            target_status=payload.get("target_status"),
            approval_required=payload.get("approval_required", False),
            action_id=payload.get("action_id"),
            audit_reference=payload.get("audit_reference"),
        )


@dataclass
class TaskLifecycleResult:
    task_id: str
    action: str
    status: str
    summary: str
    reason: str
    requested_by: str
    executed: bool
    result_id: str = field(default_factory=new_id)
    proposal_id: str | None = None
    run_id: str | None = None
    approval_id: str | None = None
    previous_status: str | None = None
    new_status: str | None = None
    action_id: str | None = None
    audit_reference: str | None = None

    def __post_init__(self):
        self.result_id = require_text(self.result_id, "result_id")
        self.task_id = require_text(self.task_id, "task_id")
        self.action = validate_choice(self.action, V5_TASK_CONTROL_ACTIONS, "action")
        self.status = validate_choice(self.status, V5_TASK_CONTROL_OUTCOMES, "status")
        self.summary = require_text(self.summary, "summary")
        self.reason = require_text(self.reason, "reason")
        self.requested_by = require_text(self.requested_by, "requested_by")
        require_bool(self.executed, "executed")
        self.proposal_id = validate_optional_text(self.proposal_id, "proposal_id")
        self.run_id = validate_optional_text(self.run_id, "run_id")
        self.approval_id = validate_optional_text(self.approval_id, "approval_id")
        self.previous_status = validate_optional_text(self.previous_status, "previous_status")
        self.new_status = validate_optional_text(self.new_status, "new_status")
        self.action_id = validate_optional_text(self.action_id, "action_id")
        self.audit_reference = validate_optional_text(self.audit_reference, "audit_reference")

    def to_dict(self):
        return {
            "result_id": self.result_id,
            "proposal_id": self.proposal_id,
            "task_id": self.task_id,
            "run_id": self.run_id,
            "action": self.action,
            "status": self.status,
            "summary": self.summary,
            "reason": self.reason,
            "requested_by": self.requested_by,
            "approval_id": self.approval_id,
            "previous_status": self.previous_status,
            "new_status": self.new_status,
            "executed": self.executed,
            "action_id": self.action_id,
            "audit_reference": self.audit_reference,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            result_id=payload.get("result_id", new_id()),
            proposal_id=payload.get("proposal_id"),
            task_id=payload.get("task_id", ""),
            run_id=payload.get("run_id"),
            action=payload.get("action", "pause"),
            status=payload.get("status", "not_executed"),
            summary=payload.get("summary", ""),
            reason=payload.get("reason", ""),
            requested_by=payload.get("requested_by", ""),
            approval_id=payload.get("approval_id"),
            previous_status=payload.get("previous_status"),
            new_status=payload.get("new_status"),
            executed=payload.get("executed", False),
            action_id=payload.get("action_id"),
            audit_reference=payload.get("audit_reference"),
        )
