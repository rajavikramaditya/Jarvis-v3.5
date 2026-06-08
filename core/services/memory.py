# =========================================================
# FILE: core/services/memory.py
# JARVIS v3.5 - MEMORY SERVICE FOUNDATION
# =========================================================
#
# CONTRACT:
# - JSON-backed MemoryItem storage and deterministic filtering only
# - No embeddings, semantic search, promotion, runtime integration, or legacy memory imports
# =========================================================

import json
from datetime import datetime, timezone
from pathlib import Path

from core.contracts.memory import (
    MEMORY_KINDS,
    MEMORY_SCOPES,
    MemoryBundle,
    MemoryItem,
    MemoryQuery,
)
from core.services.memory_audit import MemoryAuditLog


class MemoryService:
    def __init__(self, path, audit_log: MemoryAuditLog | None = None):
        if audit_log is not None and not isinstance(audit_log, MemoryAuditLog):
            raise ValueError("audit_log_must_be_memory_audit_log")
        self.path = Path(path)
        self.audit_log = audit_log

    def save(self, item: MemoryItem) -> MemoryItem:
        if not isinstance(item, MemoryItem):
            raise ValueError("item_must_be_memory_item")
        self._validate_item_boundary(item)

        state = self._read_state()
        records = [
            record
            for record in state["items"]
            if record["memory_id"] != item.memory_id
        ]
        records.append(item.to_dict())
        state["items"] = records
        self._write_state(state)
        self._record_save_audit(item)
        return item

    def get(self, memory_id: str) -> MemoryItem | None:
        if not isinstance(memory_id, str) or not memory_id.strip():
            raise ValueError("missing_memory_id")

        for record in self._read_state()["items"]:
            if record["memory_id"] == memory_id:
                return MemoryItem.from_dict(record)

        return None

    def search(self, query: MemoryQuery) -> MemoryBundle:
        if not isinstance(query, MemoryQuery):
            raise ValueError("query_must_be_memory_query")

        matches = [
            item
            for item in self._items()
            if self._matches_kind(item, query)
            and self._matches_scope(item, query)
            and self._matches_text(item, query.query_text)
            and self._matches_active_status(item, query)
        ]

        limited = matches[: query.limit]
        return MemoryBundle(
            query=query,
            items=limited,
            total_found=len(matches),
        )

    def list_by_kind(self, memory_kind: str, *, include_non_active: bool = False) -> list[MemoryItem]:
        if not isinstance(memory_kind, str) or not memory_kind.strip():
            raise ValueError("missing_memory_kind")

        return [
            item
            for item in self._items()
            if item.memory_kind == memory_kind
            and (
                include_non_active
                or getattr(item, "status", "active") == "active"
            )
        ]

    def _items(self):
        return [
            MemoryItem.from_dict(record)
            for record in self._read_state()["items"]
        ]

    def _matches_kind(self, item, query):
        return not query.memory_kinds or item.memory_kind in query.memory_kinds

    def _matches_scope(self, item, query):
        return not query.scopes or item.scope in query.scopes

    def _matches_text(self, item, query_text):
        needle = query_text.strip().lower()
        haystack = " ".join(
            [
                item.title,
                item.content_text,
                item.summary_text,
            ],
        ).lower()
        return needle in haystack

    def _matches_active_status(self, item, query):
        if self._include_non_active(query):
            return True
        return getattr(item, "status", "active") == "active"

    def _include_non_active(self, query):
        return bool(getattr(query, "include_non_active", False))

    def _read_state(self):
        if not self.path.exists():
            return self._empty_state()

        with self.path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)

        if not isinstance(payload, dict):
            raise ValueError("memory_service_state_must_be_dict")

        records = payload.get("items", [])
        if not isinstance(records, list):
            raise ValueError("items_must_be_list")

        return {"items": [dict(record) for record in records]}

    def _write_state(self, state):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(state, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")

    def _empty_state(self):
        return {"items": []}

    def _validate_item_boundary(self, item):
        if item.memory_kind not in MEMORY_KINDS:
            raise ValueError("invalid_memory_kind")
        if item.scope not in MEMORY_SCOPES:
            raise ValueError("invalid_memory_scope")

    def _record_save_audit(self, item):
        if self.audit_log is None:
            return

        entry = {
            "memory_id": item.memory_id,
            "memory_kind": item.memory_kind,
            "scope": item.scope,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        provenance = self._provenance_summary(item)
        if provenance:
            entry["provenance"] = provenance

        self.audit_log.append(entry)

    def _provenance_summary(self, item):
        fields = [
            "packet_id",
            "run_id",
            "task_id",
            "action_id",
            "artifact_id",
            "verification_id",
            "source",
        ]
        return {
            field_name: getattr(item, field_name)
            for field_name in fields
            if getattr(item, field_name) is not None
        }
