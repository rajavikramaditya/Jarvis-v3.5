# =========================================================
# FILE: core/storage/runtime_store_migrations.py
# JARVIS v3.5 - RUNTIME STORE MIGRATIONS (Phase 14)
# =========================================================
#
# CONTRACT:
# - Deterministic, in-place JSON state upgrades on read.
# - Preserve all lifecycle records and artifact links during migration.
# - No PostgreSQL requirement.
# =========================================================

from core.storage.runtime_store_schema import (
    BACKEND_JSON,
    COLLECTION_KEYS,
    CURRENT_SCHEMA_VERSION,
    LEGACY_SCHEMA_VERSION,
    empty_state,
)


def migrate_state(state: dict) -> tuple[dict, bool]:
    if not isinstance(state, dict):
        raise ValueError("runtime_store_state_must_be_dict")

    version = state.get("schema_version", LEGACY_SCHEMA_VERSION)
    migrated = False
    current = dict(state)

    while version < CURRENT_SCHEMA_VERSION:
        if version == LEGACY_SCHEMA_VERSION:
            current = _migrate_v1_to_v2(current)
            version = CURRENT_SCHEMA_VERSION
            migrated = True
            continue
        raise ValueError(f"unsupported_schema_version:{version}")

    return current, migrated


def migration_status(state: dict) -> dict:
    version = state.get("schema_version", LEGACY_SCHEMA_VERSION)
    return {
        "schema_version": version,
        "current_schema_version": CURRENT_SCHEMA_VERSION,
        "needs_migration": version < CURRENT_SCHEMA_VERSION,
        "storage_backend": state.get("storage_backend", BACKEND_JSON),
    }


def _migrate_v1_to_v2(state: dict) -> dict:
    migrated = empty_state(schema_version=CURRENT_SCHEMA_VERSION)
    for key in COLLECTION_KEYS:
        records = state.get(key, [])
        if records is None:
            records = []
        if not isinstance(records, list):
            raise ValueError(f"{key}_must_be_list")
        migrated[key] = [dict(record) for record in records]
    return migrated
