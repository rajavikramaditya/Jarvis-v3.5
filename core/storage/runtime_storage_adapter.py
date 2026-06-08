# =========================================================
# FILE: core/storage/runtime_storage_adapter.py
# JARVIS v3.5 - RUNTIME STORAGE ADAPTER (Phase 14)
# =========================================================
#
# CONTRACT:
# - Adapter seam between JSON RuntimeStore and future durable backends.
# - Wraps migration-ready RuntimeStore with append-only event export path.
# - Preserves existing RuntimeStore behavior; no PostgreSQL requirement.
# =========================================================

import json
import shutil
from pathlib import Path

from core.services.runtime_store import RuntimeStore
from core.storage.runtime_event_log import RuntimeEventLog
from core.storage.runtime_store_migrations import migrate_state, migration_status
from core.storage.runtime_store_schema import (
    BACKEND_JSON,
    CURRENT_SCHEMA_VERSION,
    record_counts,
)


class RuntimeStorageAdapter:
    BACKEND_JSON = BACKEND_JSON
    BACKEND_POSTGRES = "postgres"

    def __init__(
        self,
        store_path,
        *,
        event_log_path=None,
        backend=BACKEND_JSON,
    ):
        if backend != self.BACKEND_JSON:
            raise ValueError("unsupported_storage_backend")

        self.store_path = Path(store_path)
        self.event_log_path = (
            Path(event_log_path)
            if event_log_path is not None
            else self.store_path.with_suffix(".events.jsonl")
        )
        self.backend = backend
        self.event_log = RuntimeEventLog(self.event_log_path)
        self.store = RuntimeStore(self.store_path, event_log=self.event_log)

    def ensure_migrated(self) -> dict:
        if not self.store_path.exists():
            status = {
                "schema_version": CURRENT_SCHEMA_VERSION,
                "current_schema_version": CURRENT_SCHEMA_VERSION,
                "needs_migration": False,
                "storage_backend": self.backend,
                "migrated": False,
            }
            self.event_log.append(
                {
                    "event_type": "storage_initialized",
                    "schema_version": CURRENT_SCHEMA_VERSION,
                    "storage_backend": self.backend,
                },
            )
            return status

        with self.store_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)

        migrated_state, migrated = migrate_state(payload)
        status = migration_status(migrated_state)
        status["migrated"] = migrated

        if migrated:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            with self.store_path.open("w", encoding="utf-8") as handle:
                json.dump(
                    migrated_state,
                    handle,
                    ensure_ascii=False,
                    indent=2,
                    sort_keys=True,
                )
                handle.write("\n")
            self.event_log.append(
                {
                    "event_type": "schema_migrated",
                    "schema_version": status["schema_version"],
                    "previous_schema_version": payload.get("schema_version", 1),
                    "record_counts": record_counts(migrated_state),
                },
            )

        return status

    def export_upgrade_bundle(self, export_dir) -> dict:
        export_root = Path(export_dir)
        export_root.mkdir(parents=True, exist_ok=True)

        state_copy = export_root / "runtime_store.json"
        events_copy = export_root / "runtime_events.jsonl"
        manifest_path = export_root / "upgrade_manifest.json"

        if self.store_path.exists():
            shutil.copy2(self.store_path, state_copy)
            state = json.loads(state_copy.read_text(encoding="utf-8"))
        else:
            state = {}
            state_copy.write_text("{}\n", encoding="utf-8")

        if self.event_log_path.exists():
            shutil.copy2(self.event_log_path, events_copy)
        else:
            events_copy.write_text("", encoding="utf-8")

        artifact_links = state.get("artifact_links", [])
        manifest = {
            "schema_version": state.get("schema_version", CURRENT_SCHEMA_VERSION),
            "storage_backend": state.get("storage_backend", self.backend),
            "record_counts": record_counts(state),
            "artifact_link_count": len(artifact_links)
            if isinstance(artifact_links, list)
            else 0,
            "event_count": self.event_log.event_count(),
            "export_paths": {
                "runtime_store": str(state_copy),
                "runtime_events": str(events_copy),
            },
        }
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

        return manifest


def default_event_log_path(store_path) -> Path:
    return Path(store_path).with_suffix(".events.jsonl")


def open_authoritative_runtime_store(
    store_path,
    *,
    event_log_path=None,
) -> RuntimeStore:
    """Default authoritative storage path: adapter + migrated store + event log."""
    adapter = RuntimeStorageAdapter(
        store_path,
        event_log_path=event_log_path,
    )
    adapter.ensure_migrated()
    return adapter.store
