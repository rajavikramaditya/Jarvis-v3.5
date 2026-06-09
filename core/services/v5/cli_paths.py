# JARVIS v5 - CLI PATH DEFAULTS (Phase 9)

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

DEFAULT_STORE_PATH = "data/runtime/lifecycle_store.json"
DEFAULT_MEMORY_PATH = "data/runtime/memory_store.json"
DEFAULT_AUTONOMY_STORE_PATH = "data/runtime/autonomy_proposals.json"
DEFAULT_APPROVAL_STORE_PATH = "data/runtime/approvals.json"


@dataclass(frozen=True)
class V5CliPaths:
    store_path: Path
    memory_path: Path
    autonomy_store_path: Path
    approval_store_path: Path

    @classmethod
    def from_options(
        cls,
        *,
        store_path: str | None = None,
        memory_path: str | None = None,
        autonomy_store_path: str | None = None,
        approval_store_path: str | None = None,
        base_dir: str | None = None,
    ) -> "V5CliPaths":
        root = Path(base_dir) if base_dir else Path(".")
        return cls(
            store_path=_resolve_path(store_path, DEFAULT_STORE_PATH, root),
            memory_path=_resolve_path(memory_path, DEFAULT_MEMORY_PATH, root),
            autonomy_store_path=_resolve_path(
                autonomy_store_path,
                DEFAULT_AUTONOMY_STORE_PATH,
                root,
            ),
            approval_store_path=_resolve_path(
                approval_store_path,
                DEFAULT_APPROVAL_STORE_PATH,
                root,
            ),
        )


def _resolve_path(value: str | None, default: str, root: Path) -> Path:
    candidate = Path(value) if value else Path(default)
    if not candidate.is_absolute():
        candidate = root / candidate
    return candidate
