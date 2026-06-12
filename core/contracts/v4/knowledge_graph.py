# =========================================================
# FILE: core/contracts/v4/knowledge_graph.py
# JARVIS v4 - KNOWLEDGE GRAPH CONTRACTS (Learning Brain L9)
# =========================================================
#
# CONTRACT:
# - Graph records support explanation; they are not truth by themselves
# - PROJECT_STATUS.md remains current truth authority
# =========================================================

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

KNOWLEDGE_GRAPH_SCHEMA_VERSION = "1.0"

GRAPH_NODE_TYPES = frozenset(
    {
        "document",
        "checkpoint",
        "file",
        "service",
        "contract",
        "test",
        "capability",
        "blocker",
        "lesson",
        "evidence_source",
        "provider",
        "owner_decision",
    }
)

GRAPH_EDGE_TYPES = frozenset(
    {
        "depends_on",
        "implemented_by",
        "tested_by",
        "blocked_by",
        "supersedes",
        "source_of_truth_for",
        "historical_reference_to",
        "uses_provider",
        "uses_embedding",
        "requires_approval",
        "verified_by",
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


def _require_float(value: object, field_name: str) -> float:
    if not isinstance(value, (int, float)):
        raise ValueError(f"{field_name}_must_be_number")
    number = float(value)
    if number < 0.0 or number > 1.0:
        raise ValueError(f"invalid_{field_name}")
    return number


def _require_int(value: object, field_name: str) -> int:
    if not isinstance(value, int):
        raise ValueError(f"{field_name}_must_be_int")
    return value


def _validate_choice(value: object, allowed: frozenset[str], field_name: str) -> str:
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return str(value)


@dataclass(frozen=True)
class KnowledgeGraphNode:
    schema_version: str
    record_version: int
    node_id: str
    node_type: str
    label: str
    attributes: dict
    source_ids: tuple[str, ...]
    confidence: float
    current_or_historical: str
    provenance: dict
    created_at_or_observed_at: str | None = None

    def __post_init__(self):
        if self.schema_version != KNOWLEDGE_GRAPH_SCHEMA_VERSION:
            raise ValueError("unsupported_knowledge_graph_schema_version")
        if self.record_version < 1:
            raise ValueError("invalid_record_version")
        object.__setattr__(self, "node_id", _require_text(self.node_id, "node_id"))
        object.__setattr__(
            self,
            "node_type",
            _validate_choice(self.node_type, GRAPH_NODE_TYPES, "node_type"),
        )
        object.__setattr__(self, "label", _require_text(self.label, "label"))
        object.__setattr__(self, "attributes", _require_dict(self.attributes, "attributes"))
        if not isinstance(self.source_ids, tuple):
            raise ValueError("source_ids_must_be_tuple")
        object.__setattr__(self, "confidence", _require_float(self.confidence, "confidence"))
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
        payload = {
            "schema_version": self.schema_version,
            "record_version": self.record_version,
            "node_id": self.node_id,
            "node_type": self.node_type,
            "label": self.label,
            "attributes": dict(self.attributes),
            "source_ids": list(self.source_ids),
            "confidence": self.confidence,
            "current_or_historical": self.current_or_historical,
            "provenance": dict(self.provenance),
        }
        if self.created_at_or_observed_at is not None:
            payload["created_at_or_observed_at"] = self.created_at_or_observed_at
        return payload

    @classmethod
    def from_dict(cls, payload: dict) -> KnowledgeGraphNode:
        if not isinstance(payload, dict):
            raise ValueError("payload_must_be_dict")
        return cls(
            schema_version=payload.get("schema_version", KNOWLEDGE_GRAPH_SCHEMA_VERSION),
            record_version=int(payload.get("record_version", 1)),
            node_id=payload.get("node_id", _new_id()),
            node_type=payload.get("node_type", "document"),
            label=payload.get("label", "unknown"),
            attributes=payload.get("attributes") or {},
            source_ids=tuple(payload.get("source_ids") or []),
            confidence=float(payload.get("confidence", 0.7)),
            current_or_historical=payload.get("current_or_historical", "current"),
            provenance=payload.get("provenance") or {},
            created_at_or_observed_at=payload.get("created_at_or_observed_at"),
        )


@dataclass(frozen=True)
class KnowledgeGraphEdge:
    schema_version: str
    record_version: int
    edge_id: str
    source_node_id: str
    target_node_id: str
    edge_type: str
    attributes: dict
    confidence: float
    current_or_historical: str
    provenance: dict
    created_at_or_observed_at: str | None = None

    def __post_init__(self):
        if self.schema_version != KNOWLEDGE_GRAPH_SCHEMA_VERSION:
            raise ValueError("unsupported_knowledge_graph_schema_version")
        if self.record_version < 1:
            raise ValueError("invalid_record_version")
        object.__setattr__(self, "edge_id", _require_text(self.edge_id, "edge_id"))
        object.__setattr__(
            self,
            "source_node_id",
            _require_text(self.source_node_id, "source_node_id"),
        )
        object.__setattr__(
            self,
            "target_node_id",
            _require_text(self.target_node_id, "target_node_id"),
        )
        object.__setattr__(
            self,
            "edge_type",
            _validate_choice(self.edge_type, GRAPH_EDGE_TYPES, "edge_type"),
        )
        object.__setattr__(self, "attributes", _require_dict(self.attributes, "attributes"))
        object.__setattr__(self, "confidence", _require_float(self.confidence, "confidence"))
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
        payload = {
            "schema_version": self.schema_version,
            "record_version": self.record_version,
            "edge_id": self.edge_id,
            "source_node_id": self.source_node_id,
            "target_node_id": self.target_node_id,
            "edge_type": self.edge_type,
            "attributes": dict(self.attributes),
            "confidence": self.confidence,
            "current_or_historical": self.current_or_historical,
            "provenance": dict(self.provenance),
        }
        if self.created_at_or_observed_at is not None:
            payload["created_at_or_observed_at"] = self.created_at_or_observed_at
        return payload

    @classmethod
    def from_dict(cls, payload: dict) -> KnowledgeGraphEdge:
        if not isinstance(payload, dict):
            raise ValueError("payload_must_be_dict")
        return cls(
            schema_version=payload.get("schema_version", KNOWLEDGE_GRAPH_SCHEMA_VERSION),
            record_version=int(payload.get("record_version", 1)),
            edge_id=payload.get("edge_id", _new_id()),
            source_node_id=payload.get("source_node_id", ""),
            target_node_id=payload.get("target_node_id", ""),
            edge_type=payload.get("edge_type", "depends_on"),
            attributes=payload.get("attributes") or {},
            confidence=float(payload.get("confidence", 0.7)),
            current_or_historical=payload.get("current_or_historical", "current"),
            provenance=payload.get("provenance") or {},
            created_at_or_observed_at=payload.get("created_at_or_observed_at"),
        )


@dataclass(frozen=True)
class KnowledgeGraphQuery:
    schema_version: str
    query: str
    max_depth: int
    provenance: dict
    start_node_id: str | None = None
    node_types: tuple[str, ...] = ()
    edge_types: tuple[str, ...] = ()

    def __post_init__(self):
        if self.schema_version != KNOWLEDGE_GRAPH_SCHEMA_VERSION:
            raise ValueError("unsupported_knowledge_graph_query_schema_version")
        object.__setattr__(self, "query", _require_text(self.query, "query"))
        object.__setattr__(self, "max_depth", _require_int(self.max_depth, "max_depth"))
        if self.max_depth < 1:
            raise ValueError("invalid_max_depth")
        object.__setattr__(self, "provenance", _require_dict(self.provenance, "provenance"))
        if self.start_node_id is not None:
            object.__setattr__(
                self,
                "start_node_id",
                _require_text(self.start_node_id, "start_node_id"),
            )
        if not isinstance(self.node_types, tuple):
            raise ValueError("node_types_must_be_tuple")
        if not isinstance(self.edge_types, tuple):
            raise ValueError("edge_types_must_be_tuple")

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "query": self.query,
            "start_node_id": self.start_node_id,
            "node_types": list(self.node_types),
            "edge_types": list(self.edge_types),
            "max_depth": self.max_depth,
            "provenance": dict(self.provenance),
        }


@dataclass(frozen=True)
class KnowledgeGraphResult:
    schema_version: str
    query: str
    nodes: tuple[KnowledgeGraphNode, ...]
    edges: tuple[KnowledgeGraphEdge, ...]
    paths: tuple[tuple[str, ...], ...]
    conflicts: tuple[str, ...]
    limitations: tuple[str, ...]
    provenance: dict

    def __post_init__(self):
        if self.schema_version != KNOWLEDGE_GRAPH_SCHEMA_VERSION:
            raise ValueError("unsupported_knowledge_graph_result_schema_version")
        object.__setattr__(self, "query", _require_text(self.query, "query"))
        object.__setattr__(self, "provenance", _require_dict(self.provenance, "provenance"))
        if not isinstance(self.nodes, tuple):
            raise ValueError("nodes_must_be_tuple")
        if not isinstance(self.edges, tuple):
            raise ValueError("edges_must_be_tuple")
        if not isinstance(self.paths, tuple):
            raise ValueError("paths_must_be_tuple")
        if not isinstance(self.conflicts, tuple):
            raise ValueError("conflicts_must_be_tuple")
        if not isinstance(self.limitations, tuple):
            raise ValueError("limitations_must_be_tuple")

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "query": self.query,
            "nodes": [node.to_dict() for node in self.nodes],
            "edges": [edge.to_dict() for edge in self.edges],
            "paths": [list(path) for path in self.paths],
            "conflicts": list(self.conflicts),
            "limitations": list(self.limitations),
            "provenance": dict(self.provenance),
        }
