# JARVIS v5 - TASK AND DECISION VIEW CONTRACTS (Phase 1)

from dataclasses import dataclass, field

from core.contracts.v5._validators import (
    V5_DECISION_TYPES,
    V5_TASK_STATUSES,
    new_id,
    now_iso,
    require_bool,
    require_int,
    require_list,
    require_payload,
    require_text,
    validate_choice,
    validate_optional_text,
)


@dataclass
class CurrentTaskItem:
    task_id: str
    title: str
    status: str
    summary: str
    task_item_id: str = field(default_factory=new_id)
    created_at: str = field(default_factory=now_iso)
    run_id: str | None = None
    status_label: str | None = None

    def __post_init__(self):
        self.task_item_id = require_text(self.task_item_id, "task_item_id")
        self.task_id = require_text(self.task_id, "task_id")
        self.title = require_text(self.title, "title")
        self.status = validate_choice(self.status, V5_TASK_STATUSES, "status")
        self.summary = require_text(self.summary, "summary")
        self.created_at = require_text(self.created_at, "created_at")
        self.run_id = validate_optional_text(self.run_id, "run_id")
        self.status_label = validate_optional_text(self.status_label, "status_label")

    def to_dict(self):
        return {
            "task_item_id": self.task_item_id,
            "task_id": self.task_id,
            "title": self.title,
            "status": self.status,
            "summary": self.summary,
            "created_at": self.created_at,
            "run_id": self.run_id,
            "status_label": self.status_label,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            task_item_id=payload.get("task_item_id", new_id()),
            task_id=payload.get("task_id", ""),
            title=payload.get("title", ""),
            status=payload.get("status", "pending"),
            summary=payload.get("summary", ""),
            created_at=payload.get("created_at", now_iso()),
            run_id=payload.get("run_id"),
            status_label=payload.get("status_label"),
        )


@dataclass
class CurrentTaskSummary:
    total_tasks: int
    active_count: int
    pending_count: int
    paused_count: int
    completed_count: int
    items: list[CurrentTaskItem] = field(default_factory=list)
    summary_id: str = field(default_factory=new_id)
    generated_at: str = field(default_factory=now_iso)

    def __post_init__(self):
        self.summary_id = require_text(self.summary_id, "summary_id")
        self.generated_at = require_text(self.generated_at, "generated_at")
        require_int(self.total_tasks, "total_tasks")
        require_int(self.active_count, "active_count")
        require_int(self.pending_count, "pending_count")
        require_int(self.paused_count, "paused_count")
        require_int(self.completed_count, "completed_count")
        items = require_list(self.items, "items")
        self.items = [
            item if isinstance(item, CurrentTaskItem) else CurrentTaskItem.from_dict(item)
            for item in items
        ]

    @classmethod
    def empty(cls):
        return cls(
            total_tasks=0,
            active_count=0,
            pending_count=0,
            paused_count=0,
            completed_count=0,
        )

    def to_dict(self):
        return {
            "summary_id": self.summary_id,
            "generated_at": self.generated_at,
            "total_tasks": self.total_tasks,
            "active_count": self.active_count,
            "pending_count": self.pending_count,
            "paused_count": self.paused_count,
            "completed_count": self.completed_count,
            "items": [item.to_dict() for item in self.items],
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            summary_id=payload.get("summary_id", new_id()),
            generated_at=payload.get("generated_at", now_iso()),
            total_tasks=payload.get("total_tasks", 0),
            active_count=payload.get("active_count", 0),
            pending_count=payload.get("pending_count", 0),
            paused_count=payload.get("paused_count", 0),
            completed_count=payload.get("completed_count", 0),
            items=payload.get("items", []),
        )


@dataclass
class PendingDecisionItem:
    decision_id: str
    decision_type: str
    title: str
    summary: str
    approval_required: bool
    decision_item_id: str = field(default_factory=new_id)
    created_at: str = field(default_factory=now_iso)
    linked_run_id: str | None = None
    status_label: str | None = None

    def __post_init__(self):
        self.decision_item_id = require_text(self.decision_item_id, "decision_item_id")
        self.decision_id = require_text(self.decision_id, "decision_id")
        self.decision_type = validate_choice(
            self.decision_type,
            V5_DECISION_TYPES,
            "decision_type",
        )
        self.title = require_text(self.title, "title")
        self.summary = require_text(self.summary, "summary")
        require_bool(self.approval_required, "approval_required")
        self.created_at = require_text(self.created_at, "created_at")
        self.linked_run_id = validate_optional_text(self.linked_run_id, "linked_run_id")
        self.status_label = validate_optional_text(self.status_label, "status_label")

    def to_dict(self):
        return {
            "decision_item_id": self.decision_item_id,
            "decision_id": self.decision_id,
            "decision_type": self.decision_type,
            "title": self.title,
            "summary": self.summary,
            "approval_required": self.approval_required,
            "created_at": self.created_at,
            "linked_run_id": self.linked_run_id,
            "status_label": self.status_label,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            decision_item_id=payload.get("decision_item_id", new_id()),
            decision_id=payload.get("decision_id", ""),
            decision_type=payload.get("decision_type", "approval_required"),
            title=payload.get("title", ""),
            summary=payload.get("summary", ""),
            approval_required=payload.get("approval_required", True),
            created_at=payload.get("created_at", now_iso()),
            linked_run_id=payload.get("linked_run_id"),
            status_label=payload.get("status_label"),
        )


@dataclass
class PendingDecisionSummary:
    total_decisions: int
    approval_required_count: int
    items: list[PendingDecisionItem] = field(default_factory=list)
    summary_id: str = field(default_factory=new_id)
    generated_at: str = field(default_factory=now_iso)

    def __post_init__(self):
        self.summary_id = require_text(self.summary_id, "summary_id")
        self.generated_at = require_text(self.generated_at, "generated_at")
        require_int(self.total_decisions, "total_decisions")
        require_int(self.approval_required_count, "approval_required_count")
        items = require_list(self.items, "items")
        self.items = [
            item if isinstance(item, PendingDecisionItem) else PendingDecisionItem.from_dict(item)
            for item in items
        ]

    @classmethod
    def empty(cls):
        return cls(total_decisions=0, approval_required_count=0)

    def to_dict(self):
        return {
            "summary_id": self.summary_id,
            "generated_at": self.generated_at,
            "total_decisions": self.total_decisions,
            "approval_required_count": self.approval_required_count,
            "items": [item.to_dict() for item in self.items],
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            summary_id=payload.get("summary_id", new_id()),
            generated_at=payload.get("generated_at", now_iso()),
            total_decisions=payload.get("total_decisions", 0),
            approval_required_count=payload.get("approval_required_count", 0),
            items=payload.get("items", []),
        )
