# =========================================================
# FILE: core/contracts/artifacts.py
# JARVIS v3.5 - FOUNDATION ARTIFACT CONTRACTS
# =========================================================
#
# CONTRACT:
# - Durable artifact contract shapes only
# - No runtime integration
# - No user I/O
# - No artifact service, file storage, or linking behavior
# =========================================================

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List
from uuid import uuid4


ARTIFACT_KINDS = {
    "document",
    "code",
    "dataset",
    "image",
    "audio",
    "model",
    "report",
    "trace",
    "memory_snapshot",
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


def _require_dict(value, field_name):
    if not isinstance(value, dict):
        raise ValueError(f"{field_name}_must_be_dict")
    return dict(value)


def _require_list(value, field_name):
    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")
    return list(value)


def _validate_kind(value):
    if value not in ARTIFACT_KINDS:
        raise ValueError("invalid_kind")
    return value


def _validate_bytes(value):
    if not isinstance(value, int):
        raise ValueError("bytes_must_be_int")

    if value < 0:
        raise ValueError("invalid_bytes")

    return value


@dataclass
class ArtifactRecord:
    kind: str
    uri: str
    mime_type: str
    sha256: str
    bytes: int
    producer_kind: str
    producer_id: str
    metadata: Dict[str, Any]
    retention_class: str
    artifact_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.artifact_id = _require_text(self.artifact_id, "artifact_id")
        self.kind = _validate_kind(self.kind)
        self.uri = _require_text(self.uri, "uri")
        self.mime_type = _require_text(self.mime_type, "mime_type")
        self.sha256 = _require_text(self.sha256, "sha256")
        self.bytes = _validate_bytes(self.bytes)
        self.producer_kind = _require_text(self.producer_kind, "producer_kind")
        self.producer_id = _require_text(self.producer_id, "producer_id")
        self.metadata = _require_dict(self.metadata, "metadata")
        self.retention_class = _require_text(
            self.retention_class,
            "retention_class",
        )
        self.created_at = _require_text(self.created_at, "created_at")

    def to_dict(self):
        return {
            "artifact_id": self.artifact_id,
            "kind": self.kind,
            "uri": self.uri,
            "mime_type": self.mime_type,
            "sha256": self.sha256,
            "bytes": self.bytes,
            "producer_kind": self.producer_kind,
            "producer_id": self.producer_id,
            "metadata": dict(self.metadata),
            "retention_class": self.retention_class,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            artifact_id=payload.get("artifact_id", _new_id()),
            kind=payload.get("kind"),
            uri=payload.get("uri"),
            mime_type=payload.get("mime_type"),
            sha256=payload.get("sha256"),
            bytes=payload.get("bytes"),
            producer_kind=payload.get("producer_kind"),
            producer_id=payload.get("producer_id"),
            metadata=payload.get("metadata"),
            retention_class=payload.get("retention_class"),
            created_at=payload.get("created_at", _now()),
        )


@dataclass
class ArtifactLink:
    parent_id: str
    child_id: str
    relation: str

    def __post_init__(self):
        self.parent_id = _require_text(self.parent_id, "parent_id")
        self.child_id = _require_text(self.child_id, "child_id")
        self.relation = _require_text(self.relation, "relation")

    def to_dict(self):
        return {
            "parent_id": self.parent_id,
            "child_id": self.child_id,
            "relation": self.relation,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            parent_id=payload.get("parent_id"),
            child_id=payload.get("child_id"),
            relation=payload.get("relation"),
        )


@dataclass
class ArtifactManifest:
    artifact_ids: List[str]
    metadata: Dict[str, Any]
    manifest_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.manifest_id = _require_text(self.manifest_id, "manifest_id")
        self.artifact_ids = _require_list(self.artifact_ids, "artifact_ids")

        for artifact_id in self.artifact_ids:
            _require_text(artifact_id, "artifact_id")

        self.created_at = _require_text(self.created_at, "created_at")
        self.metadata = _require_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "manifest_id": self.manifest_id,
            "artifact_ids": list(self.artifact_ids),
            "created_at": self.created_at,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            manifest_id=payload.get("manifest_id", _new_id()),
            artifact_ids=payload.get("artifact_ids"),
            created_at=payload.get("created_at", _now()),
            metadata=payload.get("metadata"),
        )
