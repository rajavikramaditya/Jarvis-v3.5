# =========================================================
# FILE: core/contracts/v4/capability_registry.py
# JARVIS v4 - CAPABILITY REGISTRY CONTRACTS (Learning Brain Phase 2)
# =========================================================
#
# CONTRACT:
# - Typed capability records and fact bundles for evidence-based answers
# - No owner-facing answer text; facts only
# =========================================================

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

CAPABILITY_HEALTH_STATUSES = frozenset(
    {
        "available",
        "degraded",
        "unavailable",
        "unverified",
        "provider_unavailable",
    }
)

CAPABILITY_MODES = frozenset(
    {
        "inspect_read_only",
        "planning",
        "workflow",
        "execution_approval_gated",
        "direct_answer",
    }
)

VERIFICATION_RESULTS = frozenset(
    {
        "passed",
        "failed",
        "unverified",
        "inconclusive",
    }
)


def _new_id() -> str:
    return str(uuid4())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value.strip()


def _require_bool(value: object, field_name: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{field_name}_must_be_bool")
    return value


def _require_string_list(value: object, field_name: str) -> list[str]:
    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")
    items: list[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"invalid_{field_name}_item_{index}")
        items.append(item.strip())
    return items


def _validate_choice(value: object, allowed: frozenset[str], field_name: str) -> str:
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return str(value)


@dataclass(frozen=True)
class CapabilityRecord:
    capability_id: str
    display_label: str
    source_subsystem: str
    enabled: bool
    mode: str
    requires_provider: bool
    requires_tool: bool
    requires_approval: bool
    health_status: str
    last_verification_result: str
    last_verified_commit: str | None
    limitations: tuple[str, ...]
    owner_visible: bool

    def __post_init__(self):
        object.__setattr__(
            self,
            "capability_id",
            _require_text(self.capability_id, "capability_id"),
        )
        object.__setattr__(
            self,
            "display_label",
            _require_text(self.display_label, "display_label"),
        )
        object.__setattr__(
            self,
            "source_subsystem",
            _require_text(self.source_subsystem, "source_subsystem"),
        )
        object.__setattr__(self, "enabled", _require_bool(self.enabled, "enabled"))
        object.__setattr__(self, "mode", _validate_choice(self.mode, CAPABILITY_MODES, "mode"))
        object.__setattr__(
            self,
            "requires_provider",
            _require_bool(self.requires_provider, "requires_provider"),
        )
        object.__setattr__(
            self,
            "requires_tool",
            _require_bool(self.requires_tool, "requires_tool"),
        )
        object.__setattr__(
            self,
            "requires_approval",
            _require_bool(self.requires_approval, "requires_approval"),
        )
        object.__setattr__(
            self,
            "health_status",
            _validate_choice(self.health_status, CAPABILITY_HEALTH_STATUSES, "health_status"),
        )
        object.__setattr__(
            self,
            "last_verification_result",
            _validate_choice(
                self.last_verification_result,
                VERIFICATION_RESULTS,
                "last_verification_result",
            ),
        )
        if self.last_verified_commit is not None:
            object.__setattr__(
                self,
                "last_verified_commit",
                _require_text(self.last_verified_commit, "last_verified_commit"),
            )
        object.__setattr__(
            self,
            "limitations",
            tuple(_require_string_list(list(self.limitations), "limitations")),
        )
        object.__setattr__(
            self,
            "owner_visible",
            _require_bool(self.owner_visible, "owner_visible"),
        )

    def to_dict(self) -> dict:
        return {
            "capability_id": self.capability_id,
            "display_label": self.display_label,
            "source_subsystem": self.source_subsystem,
            "enabled": self.enabled,
            "mode": self.mode,
            "requires_provider": self.requires_provider,
            "requires_tool": self.requires_tool,
            "requires_approval": self.requires_approval,
            "health_status": self.health_status,
            "last_verification_result": self.last_verification_result,
            "last_verified_commit": self.last_verified_commit,
            "limitations": list(self.limitations),
            "owner_visible": self.owner_visible,
        }

    @classmethod
    def from_dict(cls, payload: dict) -> CapabilityRecord:
        if not isinstance(payload, dict):
            raise ValueError("payload_must_be_dict")
        return cls(
            capability_id=payload["capability_id"],
            display_label=payload["display_label"],
            source_subsystem=payload["source_subsystem"],
            enabled=payload["enabled"],
            mode=payload["mode"],
            requires_provider=payload["requires_provider"],
            requires_tool=payload["requires_tool"],
            requires_approval=payload["requires_approval"],
            health_status=payload["health_status"],
            last_verification_result=payload["last_verification_result"],
            last_verified_commit=payload.get("last_verified_commit"),
            limitations=tuple(payload.get("limitations") or []),
            owner_visible=payload["owner_visible"],
        )


@dataclass(frozen=True)
class CapabilityFactBundle:
    records: tuple[CapabilityRecord, ...]
    provider_status: str
    provider_available: bool
    approval_boundary_note: str
    registry_source: str
    bundle_id: str = field(default_factory=_new_id)
    generated_at: str = field(default_factory=_now)

    def __post_init__(self):
        if not isinstance(self.records, tuple):
            object.__setattr__(self, "records", tuple(self.records))
        for index, record in enumerate(self.records):
            if not isinstance(record, CapabilityRecord):
                raise ValueError(f"invalid_capability_record_{index}")
        object.__setattr__(self, "bundle_id", _require_text(self.bundle_id, "bundle_id"))
        object.__setattr__(self, "generated_at", _require_text(self.generated_at, "generated_at"))
        object.__setattr__(
            self,
            "provider_status",
            _require_text(self.provider_status, "provider_status"),
        )
        object.__setattr__(
            self,
            "provider_available",
            _require_bool(self.provider_available, "provider_available"),
        )
        object.__setattr__(
            self,
            "approval_boundary_note",
            _require_text(self.approval_boundary_note, "approval_boundary_note"),
        )
        object.__setattr__(
            self,
            "registry_source",
            _require_text(self.registry_source, "registry_source"),
        )

    @property
    def owner_visible_records(self) -> tuple[CapabilityRecord, ...]:
        return tuple(record for record in self.records if record.owner_visible)

    def to_dict(self) -> dict:
        return {
            "bundle_id": self.bundle_id,
            "generated_at": self.generated_at,
            "records": [record.to_dict() for record in self.records],
            "provider_status": self.provider_status,
            "provider_available": self.provider_available,
            "approval_boundary_note": self.approval_boundary_note,
            "registry_source": self.registry_source,
        }
