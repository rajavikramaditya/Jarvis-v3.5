# =========================================================
# FILE: core/contracts/v4/identity_state.py
# JARVIS v4 - IDENTITY STATE CONTRACTS (Learning Brain Checkpoint 3)
# =========================================================

from __future__ import annotations

from dataclasses import dataclass


def _require_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value.strip()


@dataclass(frozen=True)
class IdentityState:
    assistant_name: str
    owner_defined_purpose: str
    current_version_or_layer: str
    certified_kernel_dependency: str
    current_mode: str
    release_status: str
    owner_acceptance_status: str
    safety_boundary: str
    source_path: str
    last_updated: str

    def __post_init__(self):
        object.__setattr__(
            self,
            "assistant_name",
            _require_text(self.assistant_name, "assistant_name"),
        )
        object.__setattr__(
            self,
            "owner_defined_purpose",
            _require_text(self.owner_defined_purpose, "owner_defined_purpose"),
        )
        object.__setattr__(
            self,
            "current_version_or_layer",
            _require_text(self.current_version_or_layer, "current_version_or_layer"),
        )
        object.__setattr__(
            self,
            "certified_kernel_dependency",
            _require_text(self.certified_kernel_dependency, "certified_kernel_dependency"),
        )
        object.__setattr__(self, "current_mode", _require_text(self.current_mode, "current_mode"))
        object.__setattr__(
            self,
            "release_status",
            _require_text(self.release_status, "release_status"),
        )
        object.__setattr__(
            self,
            "owner_acceptance_status",
            _require_text(self.owner_acceptance_status, "owner_acceptance_status"),
        )
        object.__setattr__(
            self,
            "safety_boundary",
            _require_text(self.safety_boundary, "safety_boundary"),
        )
        object.__setattr__(self, "source_path", _require_text(self.source_path, "source_path"))
        object.__setattr__(self, "last_updated", _require_text(self.last_updated, "last_updated"))

    def to_dict(self) -> dict:
        return {
            "assistant_name": self.assistant_name,
            "owner_defined_purpose": self.owner_defined_purpose,
            "current_version_or_layer": self.current_version_or_layer,
            "certified_kernel_dependency": self.certified_kernel_dependency,
            "current_mode": self.current_mode,
            "release_status": self.release_status,
            "owner_acceptance_status": self.owner_acceptance_status,
            "safety_boundary": self.safety_boundary,
            "source_path": self.source_path,
            "last_updated": self.last_updated,
        }
