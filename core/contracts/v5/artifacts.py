# JARVIS v5 - ARTIFACT VIEW CONTRACTS (Phase 1)

from dataclasses import dataclass, field

from core.contracts.v5._validators import (
    V5_VERIFICATION_STATES,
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
class ArtifactSummary:
    artifact_id: str
    operation: str
    summary: str
    verification_status: str
    summary_id: str = field(default_factory=new_id)
    generated_at: str = field(default_factory=now_iso)
    verified: bool = False
    run_id: str | None = None
    path: str | None = None
    uri: str | None = None
    provenance_reference: str | None = None

    def __post_init__(self):
        self.summary_id = require_text(self.summary_id, "summary_id")
        self.generated_at = require_text(self.generated_at, "generated_at")
        self.artifact_id = require_text(self.artifact_id, "artifact_id")
        self.operation = require_text(self.operation, "operation")
        self.summary = require_text(self.summary, "summary")
        self.verification_status = validate_choice(
            self.verification_status,
            V5_VERIFICATION_STATES,
            "verification_status",
        )
        require_bool(self.verified, "verified")
        self.run_id = validate_optional_text(self.run_id, "run_id")
        self.path = validate_optional_text(self.path, "path")
        self.uri = validate_optional_text(self.uri, "uri")
        self.provenance_reference = validate_optional_text(
            self.provenance_reference,
            "provenance_reference",
        )

    def to_dict(self):
        return {
            "summary_id": self.summary_id,
            "generated_at": self.generated_at,
            "artifact_id": self.artifact_id,
            "operation": self.operation,
            "summary": self.summary,
            "verification_status": self.verification_status,
            "verified": self.verified,
            "run_id": self.run_id,
            "path": self.path,
            "uri": self.uri,
            "provenance_reference": self.provenance_reference,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            summary_id=payload.get("summary_id", new_id()),
            generated_at=payload.get("generated_at", now_iso()),
            artifact_id=payload.get("artifact_id", ""),
            operation=payload.get("operation", ""),
            summary=payload.get("summary", ""),
            verification_status=payload.get("verification_status", "unknown"),
            verified=payload.get("verified", False),
            run_id=payload.get("run_id"),
            path=payload.get("path"),
            uri=payload.get("uri"),
            provenance_reference=payload.get("provenance_reference"),
        )


@dataclass
class ArtifactSummaryPage:
    total_artifacts: int
    items: list[ArtifactSummary] = field(default_factory=list)
    summary_id: str = field(default_factory=new_id)
    generated_at: str = field(default_factory=now_iso)

    def __post_init__(self):
        self.summary_id = require_text(self.summary_id, "summary_id")
        self.generated_at = require_text(self.generated_at, "generated_at")
        require_int(self.total_artifacts, "total_artifacts")
        items = require_list(self.items, "items")
        self.items = [
            item if isinstance(item, ArtifactSummary) else ArtifactSummary.from_dict(item)
            for item in items
        ]

    @classmethod
    def empty(cls):
        return cls(total_artifacts=0)

    def to_dict(self):
        return {
            "summary_id": self.summary_id,
            "generated_at": self.generated_at,
            "total_artifacts": self.total_artifacts,
            "items": [item.to_dict() for item in self.items],
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            summary_id=payload.get("summary_id", new_id()),
            generated_at=payload.get("generated_at", now_iso()),
            total_artifacts=payload.get("total_artifacts", 0),
            items=payload.get("items", []),
        )
