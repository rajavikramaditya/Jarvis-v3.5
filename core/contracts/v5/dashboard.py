# JARVIS v5 - DASHBOARD VIEW CONTRACTS (Phase 1)

from dataclasses import dataclass, field

from core.contracts.v5._validators import (
    V5_SYSTEM_HEALTH,
    new_id,
    now_iso,
    require_int,
    require_payload,
    require_text,
    validate_choice,
    validate_optional_text,
)
from core.contracts.v5.approvals import ApprovalQueueSummary
from core.contracts.v5.artifacts import ArtifactSummaryPage
from core.contracts.v5.history import RunHistorySummary
from core.contracts.v5.memory_view import MemoryInspectionSummary
from core.contracts.v5.tasks import CurrentTaskSummary, PendingDecisionSummary


@dataclass
class DashboardSummary:
    run_count: int
    pending_approval_count: int
    memory_item_count: int
    artifact_count: int
    active_task_count: int
    pending_decision_count: int
    system_health: str
    summary_id: str = field(default_factory=new_id)
    generated_at: str = field(default_factory=now_iso)
    headline: str = "Daily assistant dashboard"
    status_label: str = "Ready"
    run_history: RunHistorySummary | None = None
    approvals: ApprovalQueueSummary | None = None
    memory: MemoryInspectionSummary | None = None
    artifacts: ArtifactSummaryPage | None = None
    tasks: CurrentTaskSummary | None = None
    pending_decisions: PendingDecisionSummary | None = None

    def __post_init__(self):
        self.summary_id = require_text(self.summary_id, "summary_id")
        self.generated_at = require_text(self.generated_at, "generated_at")
        require_int(self.run_count, "run_count")
        require_int(self.pending_approval_count, "pending_approval_count")
        require_int(self.memory_item_count, "memory_item_count")
        require_int(self.artifact_count, "artifact_count")
        require_int(self.active_task_count, "active_task_count")
        require_int(self.pending_decision_count, "pending_decision_count")
        self.system_health = validate_choice(self.system_health, V5_SYSTEM_HEALTH, "system_health")
        self.headline = require_text(self.headline, "headline")
        self.status_label = require_text(self.status_label, "status_label")
        self.run_history = self._coerce_summary(self.run_history, RunHistorySummary)
        self.approvals = self._coerce_summary(self.approvals, ApprovalQueueSummary)
        self.memory = self._coerce_summary(self.memory, MemoryInspectionSummary)
        self.artifacts = self._coerce_summary(self.artifacts, ArtifactSummaryPage)
        self.tasks = self._coerce_summary(self.tasks, CurrentTaskSummary)
        self.pending_decisions = self._coerce_summary(
            self.pending_decisions,
            PendingDecisionSummary,
        )

    @staticmethod
    def _coerce_summary(value, cls):
        if value is None:
            return None
        if isinstance(value, cls):
            return value
        return cls.from_dict(value)

    @classmethod
    def empty(cls):
        return cls(
            run_count=0,
            pending_approval_count=0,
            memory_item_count=0,
            artifact_count=0,
            active_task_count=0,
            pending_decision_count=0,
            system_health="unknown",
            headline="Daily assistant dashboard",
            status_label="Empty",
        )

    @classmethod
    def compose(
        cls,
        *,
        run_history: RunHistorySummary | None = None,
        approvals: ApprovalQueueSummary | None = None,
        memory: MemoryInspectionSummary | None = None,
        artifacts: ArtifactSummaryPage | None = None,
        tasks: CurrentTaskSummary | None = None,
        pending_decisions: PendingDecisionSummary | None = None,
        system_health: str = "healthy",
        headline: str = "Daily assistant dashboard",
        status_label: str = "Ready",
    ):
        run_history = run_history or RunHistorySummary.empty()
        approvals = approvals or ApprovalQueueSummary.empty()
        memory = memory or MemoryInspectionSummary.empty()
        artifacts = artifacts or ArtifactSummaryPage.empty()
        tasks = tasks or CurrentTaskSummary.empty()
        pending_decisions = pending_decisions or PendingDecisionSummary.empty()
        return cls(
            run_count=run_history.total_runs,
            pending_approval_count=approvals.pending_count,
            memory_item_count=memory.total_items,
            artifact_count=artifacts.total_artifacts,
            active_task_count=tasks.active_count,
            pending_decision_count=pending_decisions.total_decisions,
            system_health=system_health,
            headline=headline,
            status_label=status_label,
            run_history=run_history,
            approvals=approvals,
            memory=memory,
            artifacts=artifacts,
            tasks=tasks,
            pending_decisions=pending_decisions,
        )

    def to_dict(self):
        return {
            "summary_id": self.summary_id,
            "generated_at": self.generated_at,
            "run_count": self.run_count,
            "pending_approval_count": self.pending_approval_count,
            "memory_item_count": self.memory_item_count,
            "artifact_count": self.artifact_count,
            "active_task_count": self.active_task_count,
            "pending_decision_count": self.pending_decision_count,
            "system_health": self.system_health,
            "headline": self.headline,
            "status_label": self.status_label,
            "run_history": None if self.run_history is None else self.run_history.to_dict(),
            "approvals": None if self.approvals is None else self.approvals.to_dict(),
            "memory": None if self.memory is None else self.memory.to_dict(),
            "artifacts": None if self.artifacts is None else self.artifacts.to_dict(),
            "tasks": None if self.tasks is None else self.tasks.to_dict(),
            "pending_decisions": None
            if self.pending_decisions is None
            else self.pending_decisions.to_dict(),
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            summary_id=payload.get("summary_id", new_id()),
            generated_at=payload.get("generated_at", now_iso()),
            run_count=payload.get("run_count", 0),
            pending_approval_count=payload.get("pending_approval_count", 0),
            memory_item_count=payload.get("memory_item_count", 0),
            artifact_count=payload.get("artifact_count", 0),
            active_task_count=payload.get("active_task_count", 0),
            pending_decision_count=payload.get("pending_decision_count", 0),
            system_health=payload.get("system_health", "unknown"),
            headline=payload.get("headline", "Daily assistant dashboard"),
            status_label=payload.get("status_label", "Ready"),
            run_history=payload.get("run_history"),
            approvals=payload.get("approvals"),
            memory=payload.get("memory"),
            artifacts=payload.get("artifacts"),
            tasks=payload.get("tasks"),
            pending_decisions=payload.get("pending_decisions"),
        )
