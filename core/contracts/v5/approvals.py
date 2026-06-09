# JARVIS v5 - APPROVAL QUEUE VIEW CONTRACTS (Phase 1)

from dataclasses import dataclass, field

from core.contracts.v5._validators import (
    V5_APPROVAL_STATES,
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
class ApprovalQueueItem:
    proposal_id: str
    title: str
    approval_state: str
    risk_level: str
    summary: str
    queue_item_id: str = field(default_factory=new_id)
    created_at: str = field(default_factory=now_iso)
    approval_required: bool = True
    linked_run_id: str | None = None
    source_reference: str | None = None

    def __post_init__(self):
        self.queue_item_id = require_text(self.queue_item_id, "queue_item_id")
        self.proposal_id = require_text(self.proposal_id, "proposal_id")
        self.title = require_text(self.title, "title")
        self.approval_state = validate_choice(
            self.approval_state,
            V5_APPROVAL_STATES,
            "approval_state",
        )
        self.risk_level = require_text(self.risk_level, "risk_level")
        self.summary = require_text(self.summary, "summary")
        self.created_at = require_text(self.created_at, "created_at")
        require_bool(self.approval_required, "approval_required")
        self.linked_run_id = validate_optional_text(self.linked_run_id, "linked_run_id")
        self.source_reference = validate_optional_text(self.source_reference, "source_reference")

    def to_dict(self):
        return {
            "queue_item_id": self.queue_item_id,
            "proposal_id": self.proposal_id,
            "title": self.title,
            "approval_state": self.approval_state,
            "risk_level": self.risk_level,
            "summary": self.summary,
            "created_at": self.created_at,
            "approval_required": self.approval_required,
            "linked_run_id": self.linked_run_id,
            "source_reference": self.source_reference,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            queue_item_id=payload.get("queue_item_id", new_id()),
            proposal_id=payload.get("proposal_id", ""),
            title=payload.get("title", ""),
            approval_state=payload.get("approval_state", "pending"),
            risk_level=payload.get("risk_level", "read"),
            summary=payload.get("summary", ""),
            created_at=payload.get("created_at", now_iso()),
            approval_required=payload.get("approval_required", True),
            linked_run_id=payload.get("linked_run_id"),
            source_reference=payload.get("source_reference"),
        )


@dataclass
class ApprovalQueueSummary:
    total_items: int
    pending_count: int
    items: list[ApprovalQueueItem] = field(default_factory=list)
    summary_id: str = field(default_factory=new_id)
    generated_at: str = field(default_factory=now_iso)

    def __post_init__(self):
        self.summary_id = require_text(self.summary_id, "summary_id")
        self.generated_at = require_text(self.generated_at, "generated_at")
        require_int(self.total_items, "total_items")
        require_int(self.pending_count, "pending_count")
        items = require_list(self.items, "items")
        self.items = [
            item if isinstance(item, ApprovalQueueItem) else ApprovalQueueItem.from_dict(item)
            for item in items
        ]

    @classmethod
    def empty(cls):
        return cls(total_items=0, pending_count=0)

    def to_dict(self):
        return {
            "summary_id": self.summary_id,
            "generated_at": self.generated_at,
            "total_items": self.total_items,
            "pending_count": self.pending_count,
            "items": [item.to_dict() for item in self.items],
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            summary_id=payload.get("summary_id", new_id()),
            generated_at=payload.get("generated_at", now_iso()),
            total_items=payload.get("total_items", 0),
            pending_count=payload.get("pending_count", 0),
            items=payload.get("items", []),
        )
