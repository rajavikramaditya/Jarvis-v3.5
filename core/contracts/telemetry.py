# =========================================================
# FILE: core/contracts/telemetry.py
# JARVIS v3.5 - FOUNDATION TELEMETRY CONTRACTS
# =========================================================
#
# CONTRACT:
# - Observability record shapes only
# - No logging implementation
# - No telemetry service
# - No filesystem or database writes
# - No runtime integration
# =========================================================

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict
from uuid import uuid4


SEVERITIES = {
    "debug",
    "info",
    "warning",
    "error",
    "critical",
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


def _validate_severity(value):
    if value not in SEVERITIES:
        raise ValueError("invalid_severity")
    return value


def _validate_metric_value(value):
    if not isinstance(value, (int, float)):
        raise ValueError("metric_value_must_be_numeric")
    return float(value)


@dataclass
class TraceRecord:
    run_id: str
    component: str
    event_type: str
    severity: str
    metadata: Dict[str, Any]
    trace_id: str = field(default_factory=_new_id)
    timestamp: str = field(default_factory=_now)

    def __post_init__(self):
        self.trace_id = _require_text(self.trace_id, "trace_id")
        self.run_id = _require_text(self.run_id, "run_id")
        self.component = _require_text(self.component, "component")
        self.event_type = _require_text(self.event_type, "event_type")
        self.timestamp = _require_text(self.timestamp, "timestamp")
        self.severity = _validate_severity(self.severity)
        self.metadata = _require_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "trace_id": self.trace_id,
            "run_id": self.run_id,
            "component": self.component,
            "event_type": self.event_type,
            "timestamp": self.timestamp,
            "severity": self.severity,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            trace_id=payload.get("trace_id", _new_id()),
            run_id=payload.get("run_id"),
            component=payload.get("component"),
            event_type=payload.get("event_type"),
            timestamp=payload.get("timestamp", _now()),
            severity=payload.get("severity"),
            metadata=payload.get("metadata"),
        )


@dataclass
class MetricRecord:
    name: str
    value: float
    unit: str
    tags: Dict[str, Any]
    metric_id: str = field(default_factory=_new_id)
    timestamp: str = field(default_factory=_now)

    def __post_init__(self):
        self.metric_id = _require_text(self.metric_id, "metric_id")
        self.name = _require_text(self.name, "name")
        self.value = _validate_metric_value(self.value)
        self.unit = _require_text(self.unit, "unit")
        self.timestamp = _require_text(self.timestamp, "timestamp")
        self.tags = _require_dict(self.tags, "tags")

    def to_dict(self):
        return {
            "metric_id": self.metric_id,
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "timestamp": self.timestamp,
            "tags": dict(self.tags),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            metric_id=payload.get("metric_id", _new_id()),
            name=payload.get("name"),
            value=payload.get("value"),
            unit=payload.get("unit"),
            timestamp=payload.get("timestamp", _now()),
            tags=payload.get("tags"),
        )


@dataclass
class AuditRecord:
    actor_id: str
    action: str
    target: str
    outcome: str
    audit_id: str = field(default_factory=_new_id)
    timestamp: str = field(default_factory=_now)

    def __post_init__(self):
        self.audit_id = _require_text(self.audit_id, "audit_id")
        self.actor_id = _require_text(self.actor_id, "actor_id")
        self.action = _require_text(self.action, "action")
        self.target = _require_text(self.target, "target")
        self.outcome = _require_text(self.outcome, "outcome")
        self.timestamp = _require_text(self.timestamp, "timestamp")

    def to_dict(self):
        return {
            "audit_id": self.audit_id,
            "actor_id": self.actor_id,
            "action": self.action,
            "target": self.target,
            "outcome": self.outcome,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            audit_id=payload.get("audit_id", _new_id()),
            actor_id=payload.get("actor_id"),
            action=payload.get("action"),
            target=payload.get("target"),
            outcome=payload.get("outcome"),
            timestamp=payload.get("timestamp", _now()),
        )
