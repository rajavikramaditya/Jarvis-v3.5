# =========================================================
# FILE: core/storage/runtime_store_schema.py
# JARVIS v3.5 - RUNTIME STORE SCHEMA (Phase 14)
# =========================================================
#
# CONTRACT:
# - Versioned runtime store shape for migration-ready JSON persistence.
# - No PostgreSQL requirement; seam only for future backend upgrades.
# =========================================================

LEGACY_SCHEMA_VERSION = 1
CURRENT_SCHEMA_VERSION = 2
BACKEND_JSON = "json"

COLLECTION_KEYS = (
    "runs",
    "plans",
    "tasks",
    "actions",
    "verifications",
    "artifacts",
    "artifact_links",
    "artifact_manifests",
    "reflections",
)


def empty_state(*, schema_version=CURRENT_SCHEMA_VERSION) -> dict:
    state = {key: [] for key in COLLECTION_KEYS}
    state["schema_version"] = schema_version
    state["storage_backend"] = BACKEND_JSON
    return state


def record_counts(state: dict) -> dict:
    counts = {}
    for key in COLLECTION_KEYS:
        records = state.get(key, [])
        if isinstance(records, list):
            counts[key] = len(records)
        else:
            counts[key] = 0
    return counts
