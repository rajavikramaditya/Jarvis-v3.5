# =========================================================
# FILE: core/services/v4/working_memory_service.py
# JARVIS v4 - WORKING MEMORY SERVICE (Stage 2C S2C-M7)
# =========================================================
#
# CONTRACT:
# - Session-scoped temporary context only; not long-term Memory OS truth
# - In-memory default; no persistence, file I/O, or hidden load
# - Does not create ObservationRecord, TeachingCandidate, MemoryRecord, or PatternRecord
# - Does not confirm, reject, supersede, answer, or call provider/local model
# - No NL inference, phrase tables, or retrieval backends
# =========================================================

from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace
from datetime import datetime, timezone

SERVICE_NAME = "v4_working_memory_service"
DEFAULT_SOURCE = "owner_session"
DEFAULT_SCOPE = "session"
DEFAULT_CONFIDENCE = "owner_provided"
DEFAULT_TAGS = ("temporary", "session_only")
CONTEXT_LABEL = "temporary_session_only_not_confirmed_truth"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _new_item_id(session_id: str, key: str, value_summary: str, turn: int) -> str:
    digest = hashlib.sha256(
        f"{session_id}|{key}|{value_summary}|{turn}".encode("utf-8")
    ).hexdigest()[:16]
    return f"wm-{digest}"


@dataclass(frozen=True)
class WorkingMemoryItem:
    item_id: str
    key: str
    value_summary: str
    source: str = DEFAULT_SOURCE
    scope: str = DEFAULT_SCOPE
    confidence: str = DEFAULT_CONFIDENCE
    created_at: str = ""
    expires_after_turns: int | None = None
    turn_created: int = 0
    is_active: bool = True
    tags: tuple[str, ...] = DEFAULT_TAGS

    def __post_init__(self) -> None:
        if not self.created_at:
            object.__setattr__(self, "created_at", _utc_now_iso())


@dataclass(frozen=True)
class WorkingMemorySnapshot:
    session_id: str
    active_items: tuple[WorkingMemoryItem, ...]
    item_count: int
    summary: tuple[str, ...]
    context_label: str = CONTEXT_LABEL


class WorkingMemoryService:
    SERVICE_NAME = SERVICE_NAME

    def __init__(self, session_id: str = "default") -> None:
        self.session_id = session_id
        self._items_by_key: dict[str, WorkingMemoryItem] = {}
        self._items_by_id: dict[str, WorkingMemoryItem] = {}
        self._turn: int = 0

    @property
    def current_turn(self) -> int:
        return self._turn

    def put(
        self,
        key: str,
        value_summary: str,
        *,
        source: str = DEFAULT_SOURCE,
        expires_after_turns: int | None = None,
    ) -> WorkingMemoryItem:
        normalized_key = str(key).strip()
        normalized_value = str(value_summary).strip()
        if not normalized_key:
            raise ValueError("missing_key")
        if not normalized_value:
            raise ValueError("missing_value_summary")
        if expires_after_turns is not None and expires_after_turns < 1:
            raise ValueError("invalid_expires_after_turns")

        existing = self._items_by_key.get(normalized_key)
        if existing is not None and existing.is_active:
            deactivated = replace(existing, is_active=False)
            self._items_by_id[existing.item_id] = deactivated

        item = WorkingMemoryItem(
            item_id=_new_item_id(self.session_id, normalized_key, normalized_value, self._turn),
            key=normalized_key,
            value_summary=normalized_value,
            source=source,
            scope=DEFAULT_SCOPE,
            confidence=DEFAULT_CONFIDENCE,
            created_at=_utc_now_iso(),
            expires_after_turns=expires_after_turns,
            turn_created=self._turn,
            is_active=True,
            tags=DEFAULT_TAGS,
        )
        self._items_by_key[normalized_key] = item
        self._items_by_id[item.item_id] = item
        return item

    def get(self, key_or_id: str) -> WorkingMemoryItem | None:
        self.prune_expired()
        lookup = str(key_or_id).strip()
        if lookup in self._items_by_id:
            item = self._items_by_id[lookup]
            return item if self._is_item_active(item) else None
        item = self._items_by_key.get(lookup)
        if item is None:
            return None
        return item if self._is_item_active(item) else None

    def list_active(self) -> list[WorkingMemoryItem]:
        self.prune_expired()
        items = [item for item in self._items_by_key.values() if self._is_item_active(item)]
        return sorted(items, key=lambda item: (item.key, item.created_at))

    def clear(self, key_or_id: str) -> bool:
        lookup = str(key_or_id).strip()
        item = self._items_by_key.get(lookup)
        if item is None and lookup in self._items_by_id:
            item = self._items_by_id[lookup]
        if item is None:
            return False
        deactivated = replace(item, is_active=False)
        self._items_by_id[item.item_id] = deactivated
        if self._items_by_key.get(item.key) is item:
            self._items_by_key[item.key] = deactivated
        return True

    def clear_all(self) -> int:
        count = 0
        for key, item in list(self._items_by_key.items()):
            if item.is_active:
                deactivated = replace(item, is_active=False)
                self._items_by_key[key] = deactivated
                self._items_by_id[item.item_id] = deactivated
                count += 1
        return count

    def snapshot(self) -> WorkingMemorySnapshot:
        active = tuple(self.list_active())
        summary = tuple(
            f"{item.key}: {item.value_summary} ({item.confidence}; {item.scope})"
            for item in active
        )
        return WorkingMemorySnapshot(
            session_id=self.session_id,
            active_items=active,
            item_count=len(active),
            summary=summary,
            context_label=CONTEXT_LABEL,
        )

    def advance_turn(self) -> int:
        self._turn += 1
        self.prune_expired()
        return self._turn

    def prune_expired(self) -> list[str]:
        expired_ids: list[str] = []
        for key, item in list(self._items_by_key.items()):
            if not item.is_active:
                continue
            if not self._is_item_active(item):
                deactivated = replace(item, is_active=False)
                self._items_by_key[key] = deactivated
                self._items_by_id[item.item_id] = deactivated
                expired_ids.append(item.item_id)
        return expired_ids

    def _is_item_active(self, item: WorkingMemoryItem) -> bool:
        if not item.is_active:
            return False
        if item.expires_after_turns is None:
            return True
        return (self._turn - item.turn_created) < item.expires_after_turns


__all__ = [
    "CONTEXT_LABEL",
    "DEFAULT_CONFIDENCE",
    "DEFAULT_SCOPE",
    "DEFAULT_SOURCE",
    "DEFAULT_TAGS",
    "SERVICE_NAME",
    "WorkingMemoryItem",
    "WorkingMemoryService",
    "WorkingMemorySnapshot",
]
