# JARVIS v5 - SYSTEM STATUS VIEW CONTRACTS (Phase 1)

from dataclasses import dataclass, field

from core.contracts.v5._validators import (
    V5_SYSTEM_HEALTH,
    new_id,
    now_iso,
    require_int,
    require_payload,
    require_string_list,
    require_text,
    validate_choice,
    validate_optional_text,
)


@dataclass
class SystemStatusSummary:
    health: str
    status_label: str
    summary: str
    summary_id: str = field(default_factory=new_id)
    generated_at: str = field(default_factory=now_iso)
    active_warnings: list[str] = field(default_factory=list)
    source_reference: str | None = None

    def __post_init__(self):
        self.summary_id = require_text(self.summary_id, "summary_id")
        self.generated_at = require_text(self.generated_at, "generated_at")
        self.health = validate_choice(self.health, V5_SYSTEM_HEALTH, "health")
        self.status_label = require_text(self.status_label, "status_label")
        self.summary = require_text(self.summary, "summary")
        self.active_warnings = require_string_list(self.active_warnings, "active_warnings")
        self.source_reference = validate_optional_text(self.source_reference, "source_reference")

    @classmethod
    def unknown(cls):
        return cls(
            health="unknown",
            status_label="Unknown",
            summary="System status not yet indexed.",
        )

    def to_dict(self):
        return {
            "summary_id": self.summary_id,
            "generated_at": self.generated_at,
            "health": self.health,
            "status_label": self.status_label,
            "summary": self.summary,
            "active_warnings": list(self.active_warnings),
            "source_reference": self.source_reference,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            summary_id=payload.get("summary_id", new_id()),
            generated_at=payload.get("generated_at", now_iso()),
            health=payload.get("health", "unknown"),
            status_label=payload.get("status_label", "Unknown"),
            summary=payload.get("summary", ""),
            active_warnings=payload.get("active_warnings", []),
            source_reference=payload.get("source_reference"),
        )


@dataclass
class DailyAssistantOverview:
    headline: str
    system_status: SystemStatusSummary
    dashboard: "DashboardSummary"
    overview_id: str = field(default_factory=new_id)
    generated_at: str = field(default_factory=now_iso)
    detail_summary: str | None = None

    def __post_init__(self):
        from core.contracts.v5.dashboard import DashboardSummary

        self.overview_id = require_text(self.overview_id, "overview_id")
        self.generated_at = require_text(self.generated_at, "generated_at")
        self.headline = require_text(self.headline, "headline")
        if isinstance(self.system_status, dict):
            self.system_status = SystemStatusSummary.from_dict(self.system_status)
        elif not isinstance(self.system_status, SystemStatusSummary):
            raise ValueError("invalid_system_status")
        if isinstance(self.dashboard, dict):
            self.dashboard = DashboardSummary.from_dict(self.dashboard)
        elif not hasattr(self.dashboard, "to_dict"):
            raise ValueError("invalid_dashboard")
        self.detail_summary = validate_optional_text(self.detail_summary, "detail_summary")

    @classmethod
    def empty(cls):
        from core.contracts.v5.dashboard import DashboardSummary

        return cls(
            headline="Daily assistant ready.",
            system_status=SystemStatusSummary.unknown(),
            dashboard=DashboardSummary.empty(),
            detail_summary="No indexed daily assistant data yet.",
        )

    def to_dict(self):
        return {
            "overview_id": self.overview_id,
            "generated_at": self.generated_at,
            "headline": self.headline,
            "detail_summary": self.detail_summary,
            "system_status": self.system_status.to_dict(),
            "dashboard": self.dashboard.to_dict(),
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            overview_id=payload.get("overview_id", new_id()),
            generated_at=payload.get("generated_at", now_iso()),
            headline=payload.get("headline", ""),
            detail_summary=payload.get("detail_summary"),
            system_status=payload.get("system_status", SystemStatusSummary.unknown().to_dict()),
            dashboard=payload.get("dashboard", {}),
        )
