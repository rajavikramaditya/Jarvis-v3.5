# JARVIS v5 - OWNER PREFERENCE VIEW CONTRACTS (Phase 1)

from dataclasses import dataclass, field

from core.contracts.v5._validators import (
    new_id,
    now_iso,
    require_bool,
    require_payload,
    require_text,
    validate_bounded_preferences,
    validate_optional_text,
)


@dataclass
class OwnerPreferenceSummary:
    preferences: dict[str, str]
    summary: str
    summary_id: str = field(default_factory=new_id)
    generated_at: str = field(default_factory=now_iso)
    read_only: bool = True
    update_requires_approval: bool = True
    source_reference: str | None = None

    def __post_init__(self):
        self.summary_id = require_text(self.summary_id, "summary_id")
        self.generated_at = require_text(self.generated_at, "generated_at")
        self.preferences = validate_bounded_preferences(self.preferences)
        self.summary = require_text(self.summary, "summary")
        require_bool(self.read_only, "read_only")
        require_bool(self.update_requires_approval, "update_requires_approval")
        self.source_reference = validate_optional_text(self.source_reference, "source_reference")

    @classmethod
    def empty(cls):
        return cls(
            preferences={},
            summary="No owner preferences configured.",
        )

    def to_dict(self):
        return {
            "summary_id": self.summary_id,
            "generated_at": self.generated_at,
            "preferences": dict(self.preferences),
            "summary": self.summary,
            "read_only": self.read_only,
            "update_requires_approval": self.update_requires_approval,
            "source_reference": self.source_reference,
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            summary_id=payload.get("summary_id", new_id()),
            generated_at=payload.get("generated_at", now_iso()),
            preferences=payload.get("preferences", {}),
            summary=payload.get("summary", ""),
            read_only=payload.get("read_only", True),
            update_requires_approval=payload.get("update_requires_approval", True),
            source_reference=payload.get("source_reference"),
        )
