# JARVIS v5 - RUN HISTORY VIEW CONTRACTS (Phase 1)

from dataclasses import dataclass, field

from core.contracts.v5._validators import (
    V5_RUN_STATUSES,
    V5_VERIFICATION_STATES,
    new_id,
    now_iso,
    require_bool,
    require_int,
    require_list,
    require_payload,
    require_string_list,
    require_text,
    validate_choice,
    validate_optional_text,
)


@dataclass
class RunHistoryItem:
    run_id: str
    status: str
    command: str
    summary: str
    history_item_id: str = field(default_factory=new_id)
    created_at: str = field(default_factory=now_iso)
    updated_at: str | None = None
    verification_status: str = "unknown"
    verified: bool = False
    completed: bool = False
    lifecycle_stages: list[str] = field(default_factory=list)
    artifact_refs: list[str] = field(default_factory=list)
    source_reference: str | None = None

    def __post_init__(self):
        self.history_item_id = require_text(self.history_item_id, "history_item_id")
        self.run_id = require_text(self.run_id, "run_id")
        self.status = validate_choice(self.status, V5_RUN_STATUSES, "status")
        self.command = require_text(self.command, "command")
        self.summary = require_text(self.summary, "summary")
        self.created_at = require_text(self.created_at, "created_at")
        self.updated_at = validate_optional_text(self.updated_at, "updated_at")
        self.verification_status = validate_choice(
            self.verification_status,
            V5_VERIFICATION_STATES,
            "verification_status",
        )
        require_bool(self.verified, "verified")
        require_bool(self.completed, "completed")
        self.lifecycle_stages = require_string_list(self.lifecycle_stages, "lifecycle_stages")
        self.artifact_refs = require_string_list(self.artifact_refs, "artifact_refs")
        self.source_reference = validate_optional_text(self.source_reference, "source_reference")

    def to_dict(self):
        return {
            "history_item_id": self.history_item_id,
            "run_id": self.run_id,
            "status": self.status,
            "command": self.command,
            "summary": self.summary,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "verification_status": self.verification_status,
            "verified": self.verified,
            "completed": self.completed,
            "lifecycle_stages": list(self.lifecycle_stages),
            "artifact_refs": list(self.artifact_refs),
            "source_reference": self.source_reference,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            history_item_id=payload.get("history_item_id", new_id()),
            run_id=payload.get("run_id", ""),
            status=payload.get("status", "pending"),
            command=payload.get("command", ""),
            summary=payload.get("summary", ""),
            created_at=payload.get("created_at", now_iso()),
            updated_at=payload.get("updated_at"),
            verification_status=payload.get("verification_status", "unknown"),
            verified=payload.get("verified", False),
            completed=payload.get("completed", False),
            lifecycle_stages=payload.get("lifecycle_stages", []),
            artifact_refs=payload.get("artifact_refs", []),
            source_reference=payload.get("source_reference"),
        )


@dataclass
class RunHistorySummary:
    total_runs: int
    items: list[RunHistoryItem] = field(default_factory=list)
    summary_id: str = field(default_factory=new_id)
    generated_at: str = field(default_factory=now_iso)
    completed_count: int = 0
    failed_count: int = 0
    pending_count: int = 0

    def __post_init__(self):
        self.summary_id = require_text(self.summary_id, "summary_id")
        self.generated_at = require_text(self.generated_at, "generated_at")
        require_int(self.total_runs, "total_runs")
        require_int(self.completed_count, "completed_count")
        require_int(self.failed_count, "failed_count")
        require_int(self.pending_count, "pending_count")
        items = require_list(self.items, "items")
        self.items = [item if isinstance(item, RunHistoryItem) else RunHistoryItem.from_dict(item) for item in items]

    @classmethod
    def empty(cls):
        return cls(total_runs=0)

    def to_dict(self):
        return {
            "summary_id": self.summary_id,
            "generated_at": self.generated_at,
            "total_runs": self.total_runs,
            "completed_count": self.completed_count,
            "failed_count": self.failed_count,
            "pending_count": self.pending_count,
            "items": [item.to_dict() for item in self.items],
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            summary_id=payload.get("summary_id", new_id()),
            generated_at=payload.get("generated_at", now_iso()),
            total_runs=payload.get("total_runs", 0),
            completed_count=payload.get("completed_count", 0),
            failed_count=payload.get("failed_count", 0),
            pending_count=payload.get("pending_count", 0),
            items=payload.get("items", []),
        )


@dataclass
class RunStatusSummary:
    run_id: str
    status: str
    status_label: str
    verification_status: str
    summary_id: str = field(default_factory=new_id)
    generated_at: str = field(default_factory=now_iso)
    lifecycle_stage: str | None = None
    verified: bool = False
    completed: bool = False
    source_reference: str | None = None

    def __post_init__(self):
        self.summary_id = require_text(self.summary_id, "summary_id")
        self.generated_at = require_text(self.generated_at, "generated_at")
        self.run_id = require_text(self.run_id, "run_id")
        self.status = validate_choice(self.status, V5_RUN_STATUSES, "status")
        self.status_label = require_text(self.status_label, "status_label")
        self.verification_status = validate_choice(
            self.verification_status,
            V5_VERIFICATION_STATES,
            "verification_status",
        )
        self.lifecycle_stage = validate_optional_text(self.lifecycle_stage, "lifecycle_stage")
        require_bool(self.verified, "verified")
        require_bool(self.completed, "completed")
        self.source_reference = validate_optional_text(self.source_reference, "source_reference")

    def to_dict(self):
        return {
            "summary_id": self.summary_id,
            "generated_at": self.generated_at,
            "run_id": self.run_id,
            "status": self.status,
            "status_label": self.status_label,
            "verification_status": self.verification_status,
            "lifecycle_stage": self.lifecycle_stage,
            "verified": self.verified,
            "completed": self.completed,
            "source_reference": self.source_reference,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            summary_id=payload.get("summary_id", new_id()),
            generated_at=payload.get("generated_at", now_iso()),
            run_id=payload.get("run_id", ""),
            status=payload.get("status", "pending"),
            status_label=payload.get("status_label", "Pending"),
            verification_status=payload.get("verification_status", "unknown"),
            lifecycle_stage=payload.get("lifecycle_stage"),
            verified=payload.get("verified", False),
            completed=payload.get("completed", False),
            source_reference=payload.get("source_reference"),
        )
