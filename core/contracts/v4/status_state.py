# =========================================================
# FILE: core/contracts/v4/status_state.py
# JARVIS v4 - STATUS STATE CONTRACTS (Learning Brain Checkpoint 3)
# =========================================================

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


def _new_id() -> str:
    return str(uuid4())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value.strip()


def _require_string_list(value: object, field_name: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")
    items: list[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"invalid_{field_name}_item_{index}")
        items.append(item.strip())
    return tuple(items)


@dataclass(frozen=True)
class StatusFactBundle:
    active_checkpoint: str
    owner_ready_status: str
    tag_status: str
    stage3_status: str
    provider_status: str
    memory_storage_status: str
    latest_verification_summary: str
    working_tree_status: str
    capability_health_summary: str
    source_paths: tuple[str, ...]
    limitations: tuple[str, ...]
    bundle_id: str = field(default_factory=_new_id)
    generated_at: str = field(default_factory=_now)

    def __post_init__(self):
        object.__setattr__(self, "bundle_id", _require_text(self.bundle_id, "bundle_id"))
        object.__setattr__(self, "generated_at", _require_text(self.generated_at, "generated_at"))
        object.__setattr__(
            self,
            "active_checkpoint",
            _require_text(self.active_checkpoint, "active_checkpoint"),
        )
        object.__setattr__(
            self,
            "owner_ready_status",
            _require_text(self.owner_ready_status, "owner_ready_status"),
        )
        object.__setattr__(self, "tag_status", _require_text(self.tag_status, "tag_status"))
        object.__setattr__(
            self,
            "stage3_status",
            _require_text(self.stage3_status, "stage3_status"),
        )
        object.__setattr__(
            self,
            "provider_status",
            _require_text(self.provider_status, "provider_status"),
        )
        object.__setattr__(
            self,
            "memory_storage_status",
            _require_text(self.memory_storage_status, "memory_storage_status"),
        )
        object.__setattr__(
            self,
            "latest_verification_summary",
            _require_text(self.latest_verification_summary, "latest_verification_summary"),
        )
        object.__setattr__(
            self,
            "working_tree_status",
            _require_text(self.working_tree_status, "working_tree_status"),
        )
        object.__setattr__(
            self,
            "capability_health_summary",
            _require_text(self.capability_health_summary, "capability_health_summary"),
        )
        object.__setattr__(self, "source_paths", _require_string_list(list(self.source_paths), "source_paths"))
        object.__setattr__(self, "limitations", _require_string_list(list(self.limitations), "limitations"))

    def to_dict(self) -> dict:
        return {
            "bundle_id": self.bundle_id,
            "generated_at": self.generated_at,
            "active_checkpoint": self.active_checkpoint,
            "owner_ready_status": self.owner_ready_status,
            "tag_status": self.tag_status,
            "stage3_status": self.stage3_status,
            "provider_status": self.provider_status,
            "memory_storage_status": self.memory_storage_status,
            "latest_verification_summary": self.latest_verification_summary,
            "working_tree_status": self.working_tree_status,
            "capability_health_summary": self.capability_health_summary,
            "source_paths": list(self.source_paths),
            "limitations": list(self.limitations),
        }
