# =========================================================
# FILE: core/contracts/memory.py
# JARVIS v3.5 - FOUNDATION MEMORY CONTRACTS
# =========================================================
#
# CONTRACT:
# - Durable memory contract shapes only
# - No runtime integration
# - No user I/O
# - No retrieval, condensation, learning, or memory behavior
# =========================================================

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List
from uuid import uuid4


MEMORY_KINDS = {
    "working",
    "episodic",
    "semantic",
    "profile",
    "procedural",
}

MEMORY_SCOPES = {
    "session",
    "run",
    "user",
    "project",
    "global",
}


def _new_id():
    return str(uuid4())


def _now():
    return datetime.now(timezone.utc).isoformat()


def _require_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload_must_be_dict")


def _require_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value


def _require_list(value, field_name):
    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")
    return list(value)


def _validate_choice(value, allowed, field_name):
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return value


def _validate_confidence(value):
    if not isinstance(value, (int, float)):
        raise ValueError("confidence_must_be_number")

    value = float(value)

    if value < 0.0 or value > 1.0:
        raise ValueError("invalid_confidence")

    return value


def _validate_limit(value):
    if not isinstance(value, int):
        raise ValueError("limit_must_be_int")

    if value <= 0:
        raise ValueError("invalid_limit")

    return value


def _validate_count(value, field_name):
    if not isinstance(value, int):
        raise ValueError(f"{field_name}_must_be_int")

    if value < 0:
        raise ValueError(f"invalid_{field_name}")

    return value


@dataclass
class MemoryItem:
    memory_kind: str
    scope: str
    title: str
    content_text: str
    summary_text: str
    confidence: float
    memory_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.memory_id = _require_text(self.memory_id, "memory_id")
        self.memory_kind = _validate_choice(
            self.memory_kind,
            MEMORY_KINDS,
            "memory_kind",
        )
        self.scope = _validate_choice(self.scope, MEMORY_SCOPES, "scope")
        self.title = _require_text(self.title, "title")
        self.content_text = _require_text(self.content_text, "content_text")
        self.summary_text = _require_text(self.summary_text, "summary_text")
        self.confidence = _validate_confidence(self.confidence)
        self.created_at = _require_text(self.created_at, "created_at")
        self.updated_at = _require_text(self.updated_at, "updated_at")

    def to_dict(self):
        return {
            "memory_id": self.memory_id,
            "memory_kind": self.memory_kind,
            "scope": self.scope,
            "title": self.title,
            "content_text": self.content_text,
            "summary_text": self.summary_text,
            "confidence": self.confidence,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            memory_id=payload.get("memory_id", _new_id()),
            memory_kind=payload.get("memory_kind"),
            scope=payload.get("scope"),
            title=payload.get("title"),
            content_text=payload.get("content_text"),
            summary_text=payload.get("summary_text"),
            confidence=payload.get("confidence"),
            created_at=payload.get("created_at", _now()),
            updated_at=payload.get("updated_at", _now()),
        )


@dataclass
class MemoryQuery:
    query_text: str
    memory_kinds: List[str]
    scopes: List[str]
    limit: int

    def __post_init__(self):
        self.query_text = _require_text(self.query_text, "query_text")
        self.memory_kinds = _require_list(self.memory_kinds, "memory_kinds")
        self.scopes = _require_list(self.scopes, "scopes")

        for memory_kind in self.memory_kinds:
            _validate_choice(memory_kind, MEMORY_KINDS, "memory_kind")

        for scope in self.scopes:
            _validate_choice(scope, MEMORY_SCOPES, "scope")

        self.limit = _validate_limit(self.limit)

    def to_dict(self):
        return {
            "query_text": self.query_text,
            "memory_kinds": list(self.memory_kinds),
            "scopes": list(self.scopes),
            "limit": self.limit,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            query_text=payload.get("query_text"),
            memory_kinds=payload.get("memory_kinds"),
            scopes=payload.get("scopes"),
            limit=payload.get("limit"),
        )


@dataclass
class MemoryBundle:
    query: MemoryQuery
    items: List[MemoryItem]
    total_found: int

    def __post_init__(self):
        if isinstance(self.query, dict):
            self.query = MemoryQuery.from_dict(self.query)

        if not isinstance(self.query, MemoryQuery):
            raise ValueError("query_must_be_memory_query")

        self.items = _require_list(self.items, "items")
        normalized_items = []

        for item in self.items:
            if isinstance(item, dict):
                item = MemoryItem.from_dict(item)

            if not isinstance(item, MemoryItem):
                raise ValueError("items_must_be_memory_items")

            normalized_items.append(item)

        self.items = normalized_items
        self.total_found = _validate_count(self.total_found, "total_found")

    def to_dict(self):
        return {
            "query": self.query.to_dict(),
            "items": [item.to_dict() for item in self.items],
            "total_found": self.total_found,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            query=payload.get("query"),
            items=payload.get("items"),
            total_found=payload.get("total_found"),
        )


@dataclass
class CondenseReport:
    source_count: int
    memories_created: int
    memories_updated: int
    duration_ms: int

    def __post_init__(self):
        self.source_count = _validate_count(self.source_count, "source_count")
        self.memories_created = _validate_count(
            self.memories_created,
            "memories_created",
        )
        self.memories_updated = _validate_count(
            self.memories_updated,
            "memories_updated",
        )
        self.duration_ms = _validate_count(self.duration_ms, "duration_ms")

    def to_dict(self):
        return {
            "source_count": self.source_count,
            "memories_created": self.memories_created,
            "memories_updated": self.memories_updated,
            "duration_ms": self.duration_ms,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            source_count=payload.get("source_count"),
            memories_created=payload.get("memories_created"),
            memories_updated=payload.get("memories_updated"),
            duration_ms=payload.get("duration_ms"),
        )
