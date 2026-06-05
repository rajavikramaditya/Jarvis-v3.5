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

MEMORY_STATUSES = {
    "active",
    "superseded",
    "rejected",
    "archived",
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


def _validate_optional_text(value, field_name):
    if value is None:
        return None
    return _require_text(value, field_name)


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
    packet_id: str | None = None
    run_id: str | None = None
    task_id: str | None = None
    action_id: str | None = None
    artifact_id: str | None = None
    verification_id: str | None = None
    source: str | None = None
    supersedes_id: str | None = None
    superseded_by_id: str | None = None
    contradiction_group: str | None = None
    status: str = "active"
    preference_key: str | None = None
    preference_value: str | None = None
    preference_category: str | None = None
    episode_id: str | None = None
    episode_title: str | None = None
    episode_summary: str | None = None
    episode_outcome: str | None = None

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
        self.packet_id = _validate_optional_text(self.packet_id, "packet_id")
        self.run_id = _validate_optional_text(self.run_id, "run_id")
        self.task_id = _validate_optional_text(self.task_id, "task_id")
        self.action_id = _validate_optional_text(self.action_id, "action_id")
        self.artifact_id = _validate_optional_text(self.artifact_id, "artifact_id")
        self.verification_id = _validate_optional_text(
            self.verification_id,
            "verification_id",
        )
        self.source = _validate_optional_text(self.source, "source")
        self.supersedes_id = _validate_optional_text(
            self.supersedes_id,
            "supersedes_id",
        )
        self.superseded_by_id = _validate_optional_text(
            self.superseded_by_id,
            "superseded_by_id",
        )
        self.contradiction_group = _validate_optional_text(
            self.contradiction_group,
            "contradiction_group",
        )
        self.status = _validate_choice(self.status, MEMORY_STATUSES, "memory_status")
        self.preference_key = _validate_optional_text(
            self.preference_key,
            "preference_key",
        )
        self.preference_value = _validate_optional_text(
            self.preference_value,
            "preference_value",
        )
        self.preference_category = _validate_optional_text(
            self.preference_category,
            "preference_category",
        )
        self.episode_id = _validate_optional_text(self.episode_id, "episode_id")
        self.episode_title = _validate_optional_text(
            self.episode_title,
            "episode_title",
        )
        self.episode_summary = _validate_optional_text(
            self.episode_summary,
            "episode_summary",
        )
        self.episode_outcome = _validate_optional_text(
            self.episode_outcome,
            "episode_outcome",
        )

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
            "packet_id": self.packet_id,
            "run_id": self.run_id,
            "task_id": self.task_id,
            "action_id": self.action_id,
            "artifact_id": self.artifact_id,
            "verification_id": self.verification_id,
            "source": self.source,
            "supersedes_id": self.supersedes_id,
            "superseded_by_id": self.superseded_by_id,
            "contradiction_group": self.contradiction_group,
            "status": self.status,
            "preference_key": self.preference_key,
            "preference_value": self.preference_value,
            "preference_category": self.preference_category,
            "episode_id": self.episode_id,
            "episode_title": self.episode_title,
            "episode_summary": self.episode_summary,
            "episode_outcome": self.episode_outcome,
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
            packet_id=payload.get("packet_id"),
            run_id=payload.get("run_id"),
            task_id=payload.get("task_id"),
            action_id=payload.get("action_id"),
            artifact_id=payload.get("artifact_id"),
            verification_id=payload.get("verification_id"),
            source=payload.get("source"),
            supersedes_id=payload.get("supersedes_id"),
            superseded_by_id=payload.get("superseded_by_id"),
            contradiction_group=payload.get("contradiction_group"),
            status=payload.get("status", "active"),
            preference_key=payload.get("preference_key"),
            preference_value=payload.get("preference_value"),
            preference_category=payload.get("preference_category"),
            episode_id=payload.get("episode_id"),
            episode_title=payload.get("episode_title"),
            episode_summary=payload.get("episode_summary"),
            episode_outcome=payload.get("episode_outcome"),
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
    provenance_summary: dict = field(default_factory=dict)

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
        self.provenance_summary = self._derive_provenance_summary()

    def to_dict(self):
        return {
            "query": self.query.to_dict(),
            "items": [item.to_dict() for item in self.items],
            "total_found": self.total_found,
            "provenance_summary": dict(self.provenance_summary),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            query=payload.get("query"),
            items=payload.get("items"),
            total_found=payload.get("total_found"),
        )

    def _derive_provenance_summary(self):
        fields = {
            "packet_id": "packet_ids",
            "run_id": "run_ids",
            "task_id": "task_ids",
            "action_id": "action_ids",
            "artifact_id": "artifact_ids",
            "verification_id": "verification_ids",
        }
        summary = {}

        for item_field, summary_field in fields.items():
            values = {
                getattr(item, item_field)
                for item in self.items
                if getattr(item, item_field) is not None
            }
            summary[summary_field] = len(values)

        return summary


@dataclass
class CondenseReport:
    source_count: int
    memories_created: int
    memories_updated: int
    duration_ms: int
    duplicate_memory_ids: List[str] = field(default_factory=list)
    memory_kinds: List[str] = field(default_factory=list)
    scopes: List[str] = field(default_factory=list)
    recommended_keep_ids: List[str] = field(default_factory=list)
    recommended_archive_ids: List[str] = field(default_factory=list)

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
        self.duplicate_memory_ids = _require_list(
            self.duplicate_memory_ids,
            "duplicate_memory_ids",
        )
        self.memory_kinds = _require_list(self.memory_kinds, "memory_kinds")
        self.scopes = _require_list(self.scopes, "scopes")
        self.recommended_keep_ids = _require_list(
            self.recommended_keep_ids,
            "recommended_keep_ids",
        )
        self.recommended_archive_ids = _require_list(
            self.recommended_archive_ids,
            "recommended_archive_ids",
        )

    @property
    def memory_kinds_present(self):
        return self.memory_kinds

    @property
    def scopes_present(self):
        return self.scopes

    def to_dict(self):
        return {
            "source_count": self.source_count,
            "memories_created": self.memories_created,
            "memories_updated": self.memories_updated,
            "duration_ms": self.duration_ms,
            "duplicate_memory_ids": list(self.duplicate_memory_ids),
            "memory_kinds": list(self.memory_kinds),
            "scopes": list(self.scopes),
            "recommended_keep_ids": list(self.recommended_keep_ids),
            "recommended_archive_ids": list(self.recommended_archive_ids),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            source_count=payload.get("source_count"),
            memories_created=payload.get("memories_created"),
            memories_updated=payload.get("memories_updated"),
            duration_ms=payload.get("duration_ms"),
            duplicate_memory_ids=payload.get("duplicate_memory_ids", []),
            memory_kinds=payload.get("memory_kinds", []),
            scopes=payload.get("scopes", []),
            recommended_keep_ids=payload.get("recommended_keep_ids", []),
            recommended_archive_ids=payload.get("recommended_archive_ids", []),
        )
