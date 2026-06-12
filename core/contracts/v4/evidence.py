# =========================================================
# FILE: core/contracts/v4/evidence.py
# JARVIS v4 - EVIDENCE CONTRACTS (Learning Brain L8)
# =========================================================
#
# CONTRACT:
# - Evidence supports claims; it is not truth by itself
# - Permission and provenance metadata are mandatory
# - Provider output is not project truth
# =========================================================

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

EVIDENCE_SCHEMA_VERSION = "1.0"
EVIDENCE_SEARCH_SCHEMA_VERSION = "1.0"

PERMISSION_LEVELS = frozenset({"owner", "agent", "public", "restricted"})
SOURCE_TYPES = frozenset(
    {
        "project_status",
        "agents_rules",
        "master_blueprint",
        "master_roadmap",
        "capability_registry",
        "identity_state",
        "test_summary",
        "historical_doc",
        "static_fixture",
    }
)
CURRENT_OR_HISTORICAL = frozenset({"current", "historical"})


def _new_id() -> str:
    return str(uuid4())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value.strip()


def _require_dict(value: object, field_name: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{field_name}_must_be_dict")
    return dict(value)


def _require_int(value: object, field_name: str) -> int:
    if not isinstance(value, int):
        raise ValueError(f"{field_name}_must_be_int")
    return value


def _require_float(value: object, field_name: str) -> float:
    if not isinstance(value, (int, float)):
        raise ValueError(f"{field_name}_must_be_number")
    return float(value)


def _validate_choice(value: object, allowed: frozenset[str], field_name: str) -> str:
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return str(value)


def _optional_text(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError("optional_text_invalid")
    return value.strip()


@dataclass(frozen=True)
class EvidenceChunk:
    schema_version: str
    record_version: int
    chunk_id: str
    source_type: str
    source_priority: int
    permission_level: str
    current_or_historical: str
    content_summary: str
    provenance: dict
    source_path: str | None = None
    source_id: str | None = None
    content_text: str | None = None
    created_at_or_observed_at: str | None = None
    last_verified_at: str | None = None
    supersedes: str | None = None
    superseded_by: str | None = None
    checksum_or_version: str | None = None

    def __post_init__(self):
        if self.schema_version != EVIDENCE_SCHEMA_VERSION:
            raise ValueError("unsupported_evidence_schema_version")
        if self.record_version < 1:
            raise ValueError("invalid_record_version")
        object.__setattr__(self, "chunk_id", _require_text(self.chunk_id, "chunk_id"))
        object.__setattr__(
            self,
            "source_type",
            _validate_choice(self.source_type, SOURCE_TYPES, "source_type"),
        )
        object.__setattr__(self, "source_priority", _require_int(self.source_priority, "source_priority"))
        object.__setattr__(
            self,
            "permission_level",
            _validate_choice(self.permission_level, PERMISSION_LEVELS, "permission_level"),
        )
        object.__setattr__(
            self,
            "current_or_historical",
            _validate_choice(
                self.current_or_historical,
                CURRENT_OR_HISTORICAL,
                "current_or_historical",
            ),
        )
        object.__setattr__(
            self,
            "content_summary",
            _require_text(self.content_summary, "content_summary"),
        )
        object.__setattr__(self, "provenance", _require_dict(self.provenance, "provenance"))
        if not self.source_path and not self.source_id:
            raise ValueError("source_path_or_source_id_required")
        if self.source_path is not None:
            object.__setattr__(self, "source_path", _require_text(self.source_path, "source_path"))
        if self.source_id is not None:
            object.__setattr__(self, "source_id", _require_text(self.source_id, "source_id"))

    def to_dict(self) -> dict:
        payload = {
            "schema_version": self.schema_version,
            "record_version": self.record_version,
            "chunk_id": self.chunk_id,
            "source_type": self.source_type,
            "source_priority": self.source_priority,
            "permission_level": self.permission_level,
            "current_or_historical": self.current_or_historical,
            "content_summary": self.content_summary,
            "provenance": dict(self.provenance),
            "source_path": self.source_path,
            "source_id": self.source_id,
            "content_text": self.content_text,
            "created_at_or_observed_at": self.created_at_or_observed_at,
            "last_verified_at": self.last_verified_at,
            "supersedes": self.supersedes,
            "superseded_by": self.superseded_by,
            "checksum_or_version": self.checksum_or_version,
        }
        return payload

    @classmethod
    def from_dict(cls, payload: dict) -> EvidenceChunk:
        if not isinstance(payload, dict):
            raise ValueError("payload_must_be_dict")
        return cls(
            schema_version=payload.get("schema_version", EVIDENCE_SCHEMA_VERSION),
            record_version=int(payload.get("record_version", 1)),
            chunk_id=payload.get("chunk_id", _new_id()),
            source_path=payload.get("source_path"),
            source_id=payload.get("source_id"),
            source_type=payload.get("source_type", "static_fixture"),
            source_priority=int(payload.get("source_priority", 99)),
            permission_level=payload.get("permission_level", "agent"),
            current_or_historical=payload.get("current_or_historical", "current"),
            content_summary=payload.get("content_summary", "unspecified"),
            content_text=payload.get("content_text"),
            created_at_or_observed_at=payload.get("created_at_or_observed_at"),
            last_verified_at=payload.get("last_verified_at"),
            supersedes=payload.get("supersedes"),
            superseded_by=payload.get("superseded_by"),
            checksum_or_version=payload.get("checksum_or_version"),
            provenance=payload.get("provenance") or {},
        )


@dataclass(frozen=True)
class EvidenceMatch:
    schema_version: str
    chunk_id: str
    score: float
    match_reason: str
    source_priority: int
    current_or_historical: str
    provenance: dict

    def __post_init__(self):
        if self.schema_version != EVIDENCE_SEARCH_SCHEMA_VERSION:
            raise ValueError("unsupported_evidence_match_schema_version")
        object.__setattr__(self, "chunk_id", _require_text(self.chunk_id, "chunk_id"))
        object.__setattr__(self, "score", _require_float(self.score, "score"))
        object.__setattr__(self, "match_reason", _require_text(self.match_reason, "match_reason"))
        object.__setattr__(self, "source_priority", _require_int(self.source_priority, "source_priority"))
        object.__setattr__(
            self,
            "current_or_historical",
            _validate_choice(
                self.current_or_historical,
                CURRENT_OR_HISTORICAL,
                "current_or_historical",
            ),
        )
        object.__setattr__(self, "provenance", _require_dict(self.provenance, "provenance"))

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "chunk_id": self.chunk_id,
            "score": self.score,
            "match_reason": self.match_reason,
            "source_priority": self.source_priority,
            "current_or_historical": self.current_or_historical,
            "provenance": dict(self.provenance),
        }


@dataclass(frozen=True)
class EvidenceSearchResult:
    schema_version: str
    query: str
    matches: tuple[EvidenceMatch, ...]
    threshold_used: float
    provenance: dict

    def __post_init__(self):
        if self.schema_version != EVIDENCE_SEARCH_SCHEMA_VERSION:
            raise ValueError("unsupported_evidence_search_schema_version")
        object.__setattr__(self, "query", _require_text(self.query, "query"))
        object.__setattr__(self, "threshold_used", _require_float(self.threshold_used, "threshold_used"))
        object.__setattr__(self, "provenance", _require_dict(self.provenance, "provenance"))
        if not isinstance(self.matches, tuple):
            raise ValueError("matches_must_be_tuple")

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "query": self.query,
            "matches": [match.to_dict() for match in self.matches],
            "threshold_used": self.threshold_used,
            "provenance": dict(self.provenance),
        }


@dataclass(frozen=True)
class EvidenceBundle:
    schema_version: str
    query: str
    chunks: tuple[EvidenceChunk, ...]
    selected_chunk_ids: tuple[str, ...]
    source_count: int
    highest_priority_source: str
    limitations: tuple[str, ...]
    conflicts: tuple[str, ...]
    provenance: dict
    bundle_id: str = field(default_factory=_new_id)

    def __post_init__(self):
        if self.schema_version != EVIDENCE_SCHEMA_VERSION:
            raise ValueError("unsupported_evidence_bundle_schema_version")
        object.__setattr__(self, "query", _require_text(self.query, "query"))
        object.__setattr__(self, "source_count", _require_int(self.source_count, "source_count"))
        object.__setattr__(
            self,
            "highest_priority_source",
            _require_text(self.highest_priority_source, "highest_priority_source"),
        )
        object.__setattr__(self, "provenance", _require_dict(self.provenance, "provenance"))
        object.__setattr__(self, "bundle_id", _require_text(self.bundle_id, "bundle_id"))
        if not isinstance(self.chunks, tuple):
            raise ValueError("chunks_must_be_tuple")
        if not isinstance(self.selected_chunk_ids, tuple):
            raise ValueError("selected_chunk_ids_must_be_tuple")
        if not isinstance(self.limitations, tuple):
            raise ValueError("limitations_must_be_tuple")
        if not isinstance(self.conflicts, tuple):
            raise ValueError("conflicts_must_be_tuple")

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "bundle_id": self.bundle_id,
            "query": self.query,
            "chunks": [chunk.to_dict() for chunk in self.chunks],
            "selected_chunk_ids": list(self.selected_chunk_ids),
            "source_count": self.source_count,
            "highest_priority_source": self.highest_priority_source,
            "limitations": list(self.limitations),
            "conflicts": list(self.conflicts),
            "provenance": dict(self.provenance),
        }

    @classmethod
    def from_dict(cls, payload: dict) -> EvidenceBundle:
        if not isinstance(payload, dict):
            raise ValueError("payload_must_be_dict")
        chunks = tuple(
            EvidenceChunk.from_dict(item)
            for item in payload.get("chunks") or []
        )
        return cls(
            schema_version=payload.get("schema_version", EVIDENCE_SCHEMA_VERSION),
            query=payload.get("query", ""),
            chunks=chunks,
            selected_chunk_ids=tuple(payload.get("selected_chunk_ids") or []),
            source_count=int(payload.get("source_count", len(chunks))),
            highest_priority_source=payload.get("highest_priority_source", "unknown"),
            limitations=tuple(payload.get("limitations") or []),
            conflicts=tuple(payload.get("conflicts") or []),
            provenance=payload.get("provenance") or {},
            bundle_id=payload.get("bundle_id", _new_id()),
        )


EVIDENCE_RERANK_SCHEMA_VERSION = "1.0"
EVIDENCE_RERANK_FORMULA_VERSION = "1.0"


@dataclass(frozen=True)
class EvidenceRankingReason:
    schema_version: str
    chunk_id: str
    factor: str
    contribution: float
    detail: str
    provenance: dict

    def __post_init__(self):
        if self.schema_version != EVIDENCE_RERANK_SCHEMA_VERSION:
            raise ValueError("unsupported_evidence_ranking_reason_schema_version")
        object.__setattr__(self, "chunk_id", _require_text(self.chunk_id, "chunk_id"))
        object.__setattr__(self, "factor", _require_text(self.factor, "factor"))
        object.__setattr__(self, "contribution", _require_float(self.contribution, "contribution"))
        object.__setattr__(self, "detail", _require_text(self.detail, "detail"))
        object.__setattr__(self, "provenance", _require_dict(self.provenance, "provenance"))

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "chunk_id": self.chunk_id,
            "factor": self.factor,
            "contribution": self.contribution,
            "detail": self.detail,
            "provenance": dict(self.provenance),
        }


@dataclass(frozen=True)
class EvidenceRankedItem:
    schema_version: str
    chunk_id: str
    total_score: float
    ranking_reasons: tuple[str, ...]
    factor_scores: dict
    provenance: dict

    def __post_init__(self):
        if self.schema_version != EVIDENCE_RERANK_SCHEMA_VERSION:
            raise ValueError("unsupported_evidence_ranked_item_schema_version")
        object.__setattr__(self, "chunk_id", _require_text(self.chunk_id, "chunk_id"))
        object.__setattr__(self, "total_score", _require_float(self.total_score, "total_score"))
        object.__setattr__(self, "provenance", _require_dict(self.provenance, "provenance"))
        if not isinstance(self.ranking_reasons, tuple):
            raise ValueError("ranking_reasons_must_be_tuple")
        if not isinstance(self.factor_scores, dict):
            raise ValueError("factor_scores_must_be_dict")

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "chunk_id": self.chunk_id,
            "total_score": self.total_score,
            "ranking_reasons": list(self.ranking_reasons),
            "factor_scores": dict(self.factor_scores),
            "provenance": dict(self.provenance),
        }


@dataclass(frozen=True)
class EvidenceRerankResult:
    schema_version: str
    formula_version: str
    query: str
    ranked_items: tuple[EvidenceRankedItem, ...]
    selected_chunk_ids: tuple[str, ...]
    ranking_reasons: tuple[str, ...]
    conflicts: tuple[str, ...]
    limitations: tuple[str, ...]
    provenance: dict

    def __post_init__(self):
        if self.schema_version != EVIDENCE_RERANK_SCHEMA_VERSION:
            raise ValueError("unsupported_evidence_rerank_schema_version")
        object.__setattr__(self, "formula_version", _require_text(self.formula_version, "formula_version"))
        object.__setattr__(self, "query", _require_text(self.query, "query"))
        object.__setattr__(self, "provenance", _require_dict(self.provenance, "provenance"))
        for field_name in ("ranked_items", "selected_chunk_ids", "ranking_reasons", "conflicts", "limitations"):
            value = getattr(self, field_name)
            if not isinstance(value, tuple):
                raise ValueError(f"{field_name}_must_be_tuple")

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "formula_version": self.formula_version,
            "query": self.query,
            "ranked_items": [item.to_dict() for item in self.ranked_items],
            "selected_chunk_ids": list(self.selected_chunk_ids),
            "ranking_reasons": list(self.ranking_reasons),
            "conflicts": list(self.conflicts),
            "limitations": list(self.limitations),
            "provenance": dict(self.provenance),
        }
