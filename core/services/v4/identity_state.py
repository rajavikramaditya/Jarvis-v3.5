# =========================================================
# FILE: core/services/v4/identity_state.py
# JARVIS v4 - IDENTITY STATE LOADER (Learning Brain Checkpoint 3)
# =========================================================

from __future__ import annotations

import json
from pathlib import Path

from core.contracts.v4.identity_state import IdentityState

DEFAULT_IDENTITY_STATE_RELATIVE_PATH = "core/storage/default_identity_state.json"

_REQUIRED_IDENTITY_FIELDS = frozenset(
    {
        "assistant_name",
        "owner_defined_purpose",
        "current_version_or_layer",
        "certified_kernel_dependency",
        "current_mode",
        "release_status",
        "owner_acceptance_status",
        "safety_boundary",
        "last_updated",
    }
)


def default_identity_state_path() -> Path:
    return Path(__file__).resolve().parents[3] / DEFAULT_IDENTITY_STATE_RELATIVE_PATH


def load_identity_state(
    state_path: Path | str | None = None,
) -> IdentityState:
    path = Path(state_path) if state_path is not None else default_identity_state_path()
    if not path.is_file():
        raise ValueError("identity_state_file_not_found")

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("identity_state_invalid_json") from exc

    if not isinstance(payload, dict):
        raise ValueError("identity_state_payload_must_be_object")

    missing = _REQUIRED_IDENTITY_FIELDS - set(payload.keys())
    if missing:
        raise ValueError("identity_state_missing_fields")

    return IdentityState(
        assistant_name=str(payload["assistant_name"]),
        owner_defined_purpose=str(payload["owner_defined_purpose"]),
        current_version_or_layer=str(payload["current_version_or_layer"]),
        certified_kernel_dependency=str(payload["certified_kernel_dependency"]),
        current_mode=str(payload["current_mode"]),
        release_status=str(payload["release_status"]),
        owner_acceptance_status=str(payload["owner_acceptance_status"]),
        safety_boundary=str(payload["safety_boundary"]),
        source_path=str(path),
        last_updated=str(payload["last_updated"]),
    )


def try_load_identity_state(
    state_path: Path | str | None = None,
) -> IdentityState | None:
    try:
        return load_identity_state(state_path)
    except ValueError:
        return None
