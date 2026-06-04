# =========================================================
# FILE: core/contracts/packet_envelope.py
# JARVIS v3.5 - FOUNDATION PACKET ENVELOPE
# =========================================================
#
# CONTRACT:
# - Durable packet envelope shape only
# - No runtime integration
# - No user I/O
# - No routing, reasoning, execution, or memory behavior
# =========================================================

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4


ALLOWED_RISK_LEVELS = {
    None,
    "read",
    "local_write",
    "external_write",
    "destructive",
}


@dataclass
class PacketEnvelope:
    type: str
    source: str
    data: Dict[str, Any]
    specversion: str = "1.0"
    id: str = field(default_factory=lambda: str(uuid4()))
    time: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    schema_version: str = "1.0.0"
    subject: Optional[str] = None
    correlation_id: Optional[str] = None
    causation_id: Optional[str] = None
    run_id: Optional[str] = None
    task_id: Optional[str] = None
    actor_id: Optional[str] = None
    risk_level: Optional[str] = None

    def __post_init__(self):
        self._validate()

    def to_dict(self):
        return {
            "specversion": self.specversion,
            "id": self.id,
            "type": self.type,
            "source": self.source,
            "time": self.time,
            "schema_version": self.schema_version,
            "data": dict(self.data),
            "subject": self.subject,
            "correlation_id": self.correlation_id,
            "causation_id": self.causation_id,
            "run_id": self.run_id,
            "task_id": self.task_id,
            "actor_id": self.actor_id,
            "risk_level": self.risk_level,
        }

    @classmethod
    def from_dict(cls, payload):
        if not isinstance(payload, dict):
            raise ValueError("packet_payload_must_be_dict")

        return cls(
            specversion=payload.get("specversion", "1.0"),
            id=payload.get("id") or str(uuid4()),
            type=payload.get("type"),
            source=payload.get("source"),
            time=payload.get("time") or datetime.now(timezone.utc).isoformat(),
            schema_version=payload.get("schema_version", "1.0.0"),
            data=payload.get("data"),
            subject=payload.get("subject"),
            correlation_id=payload.get("correlation_id"),
            causation_id=payload.get("causation_id"),
            run_id=payload.get("run_id"),
            task_id=payload.get("task_id"),
            actor_id=payload.get("actor_id"),
            risk_level=payload.get("risk_level"),
        )

    def _validate(self):
        if not self.specversion:
            raise ValueError("missing_specversion")

        if not self.id:
            raise ValueError("missing_id")

        if not self.source:
            raise ValueError("missing_source")

        if not self.time:
            raise ValueError("missing_time")

        if not self.schema_version:
            raise ValueError("missing_schema_version")

        if not self._valid_packet_type(self.type):
            raise ValueError("invalid_packet_type")

        if not isinstance(self.data, dict):
            raise ValueError("data_must_be_dict")

        if self.risk_level not in ALLOWED_RISK_LEVELS:
            raise ValueError("invalid_risk_level")

    def _valid_packet_type(self, value):
        if not isinstance(value, str):
            return False

        parts = value.split(".")

        if len(parts) < 3:
            return False

        if parts[0] != "jarvis":
            return False

        if parts[-1] != "v1":
            return False

        return all(part for part in parts)
