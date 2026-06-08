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


WORKING_MEMORY_KIND = "working"
WORKING_SCOPES = {"run", "session"}
MAX_WORKING_ITEMS_PER_BUCKET = 32
MAX_WORKING_CONTENT_LENGTH = 512
MAX_WORKING_SUMMARY_LENGTH = 256
DEFAULT_WORKING_TTL_SECONDS = 86400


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

    def save_working(self, item: MemoryItem) -> MemoryItem:
        if not isinstance(item, MemoryItem):
            raise ValueError("item_must_be_memory_item")

        self._validate_working_item(item)
        prepared = self._prepare_working_item(item)
        self._enforce_working_bounds(prepared)
        return self.save(prepared)

    def update_working(
        self,
        memory_id: str,
        *,
        title: str | None = None,
        content_text: str | None = None,
        summary_text: str | None = None,
        confidence: float | None = None,
    ) -> MemoryItem:
        if not isinstance(memory_id, str) or not memory_id.strip():
            raise ValueError("missing_memory_id")

        existing = self.get(memory_id.strip())
        if existing is None or existing.memory_kind != WORKING_MEMORY_KIND:
            raise ValueError("working_memory_not_found")

        updated = MemoryItem(
            memory_id=existing.memory_id,
            memory_kind=existing.memory_kind,
            scope=existing.scope,
            title=title if title is not None else existing.title,
            content_text=(
                content_text if content_text is not None else existing.content_text
            ),
            summary_text=(
                summary_text if summary_text is not None else existing.summary_text
            ),
            confidence=confidence if confidence is not None else existing.confidence,
            created_at=existing.created_at,
            updated_at=datetime.now(timezone.utc).isoformat(),
            packet_id=existing.packet_id,
            run_id=existing.run_id,
            task_id=existing.task_id,
            action_id=existing.action_id,
            artifact_id=existing.artifact_id,
            verification_id=existing.verification_id,
            source=existing.source,
            status=existing.status,
        )
        return self.save_working(updated)

    def recall_working(
        self,
        *,
        query_text: str = "",
        run_id: str | None = None,
        scope: str | None = None,
        limit: int = 5,
    ) -> MemoryBundle:
        if not isinstance(limit, int) or limit <= 0:
            raise ValueError("invalid_limit")

        needle = query_text.strip().lower()
        matches = []
        for item in self.list_by_kind(WORKING_MEMORY_KIND):
            if scope is not None and item.scope != scope:
                continue
            if run_id is not None and item.run_id != run_id:
                continue
            if needle and needle not in self._working_search_text(item):
                continue
            matches.append(item)

        matches.sort(key=self._working_sort_key, reverse=True)
        limited = matches[:limit]
        query = MemoryQuery(
            query_text=query_text or "working",
            memory_kinds=[WORKING_MEMORY_KIND],
            scopes=[scope] if scope else [],
            limit=limit,
        )
        return MemoryBundle(
            query=query,
            items=limited,
            total_found=len(matches),
        )

    def clear_working(
        self,
        *,
        run_id: str | None = None,
        scope: str | None = None,
    ) -> dict:
        cleared = []
        for item in self.list_by_kind(WORKING_MEMORY_KIND, include_non_active=False):
            if scope is not None and item.scope != scope:
                continue
            if run_id is not None and item.run_id != run_id:
                continue
            archived = MemoryItem(
                memory_id=item.memory_id,
                memory_kind=item.memory_kind,
                scope=item.scope,
                title=item.title,
                content_text=item.content_text,
                summary_text=item.summary_text,
                confidence=item.confidence,
                created_at=item.created_at,
                updated_at=datetime.now(timezone.utc).isoformat(),
                packet_id=item.packet_id,
                run_id=item.run_id,
                task_id=item.task_id,
                action_id=item.action_id,
                artifact_id=item.artifact_id,
                verification_id=item.verification_id,
                source=item.source,
                status="archived",
            )
            self.save(archived)
            cleared.append(item.memory_id)

        return {
            "cleared_count": len(cleared),
            "memory_ids": cleared,
        }

    def expire_working(
        self,
        *,
        max_age_seconds: int = DEFAULT_WORKING_TTL_SECONDS,
    ) -> dict:
        if not isinstance(max_age_seconds, int) or max_age_seconds <= 0:
            raise ValueError("invalid_max_age_seconds")

        now = datetime.now(timezone.utc)
        expired = []
        for item in self.list_by_kind(WORKING_MEMORY_KIND, include_non_active=False):
            updated_at = self._parse_timestamp(item.updated_at)
            age_seconds = (now - updated_at).total_seconds()
            if age_seconds <= max_age_seconds:
                continue
            archived = MemoryItem(
                memory_id=item.memory_id,
                memory_kind=item.memory_kind,
                scope=item.scope,
                title=item.title,
                content_text=item.content_text,
                summary_text=item.summary_text,
                confidence=item.confidence,
                created_at=item.created_at,
                updated_at=datetime.now(timezone.utc).isoformat(),
                packet_id=item.packet_id,
                run_id=item.run_id,
                task_id=item.task_id,
                action_id=item.action_id,
                artifact_id=item.artifact_id,
                verification_id=item.verification_id,
                source=item.source,
                status="archived",
            )
            self.save(archived)
            expired.append(item.memory_id)

        return {
            "expired_count": len(expired),
            "memory_ids": expired,
        }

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

    def _validate_working_item(self, item: MemoryItem) -> None:
        if item.memory_kind != WORKING_MEMORY_KIND:
            raise ValueError("working_memory_kind_required")
        if item.scope not in WORKING_SCOPES:
            raise ValueError("invalid_working_scope")
        if item.scope == "run" and not item.run_id:
            raise ValueError("working_run_scope_requires_run_id")
        if len(item.content_text) > MAX_WORKING_CONTENT_LENGTH:
            raise ValueError("working_content_too_long")
        if len(item.summary_text) > MAX_WORKING_SUMMARY_LENGTH:
            raise ValueError("working_summary_too_long")

    def _prepare_working_item(self, item: MemoryItem) -> MemoryItem:
        payload = item.to_dict()
        payload["updated_at"] = datetime.now(timezone.utc).isoformat()
        payload["status"] = payload.get("status") or "active"
        return MemoryItem.from_dict(payload)

    def _enforce_working_bounds(self, item: MemoryItem) -> None:
        bucket_items = [
            candidate
            for candidate in self.list_by_kind(WORKING_MEMORY_KIND, include_non_active=False)
            if self._working_bucket_key(candidate) == self._working_bucket_key(item)
            and candidate.memory_id != item.memory_id
        ]
        if len(bucket_items) < MAX_WORKING_ITEMS_PER_BUCKET:
            return

        bucket_items.sort(key=self._working_sort_key)
        overflow = len(bucket_items) - MAX_WORKING_ITEMS_PER_BUCKET + 1
        for candidate in bucket_items[:overflow]:
            archived = MemoryItem(
                memory_id=candidate.memory_id,
                memory_kind=candidate.memory_kind,
                scope=candidate.scope,
                title=candidate.title,
                content_text=candidate.content_text,
                summary_text=candidate.summary_text,
                confidence=candidate.confidence,
                created_at=candidate.created_at,
                updated_at=datetime.now(timezone.utc).isoformat(),
                packet_id=candidate.packet_id,
                run_id=candidate.run_id,
                task_id=candidate.task_id,
                action_id=candidate.action_id,
                artifact_id=candidate.artifact_id,
                verification_id=candidate.verification_id,
                source=candidate.source,
                status="archived",
            )
            self.save(archived)

    def _working_bucket_key(self, item: MemoryItem) -> tuple[str, str]:
        if item.scope == "run":
            return ("run", item.run_id or "")
        return ("session", "__session__")

    def _working_sort_key(self, item: MemoryItem) -> str:
        return item.updated_at or item.created_at or ""

    def _working_search_text(self, item: MemoryItem) -> str:
        return " ".join(
            [item.title, item.content_text, item.summary_text],
        ).lower()

    def _parse_timestamp(self, value: str) -> datetime:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("invalid_timestamp")
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
