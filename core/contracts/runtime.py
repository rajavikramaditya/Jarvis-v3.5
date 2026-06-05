# =========================================================
# FILE: core/contracts/runtime.py
# JARVIS v3.5 - FOUNDATION RUNTIME CONTRACTS
# =========================================================
#
# CONTRACT:
# - Durable runtime record shapes only
# - No runtime integration
# - No user I/O
# - No planning, routing, execution, verification, or memory behavior
# =========================================================

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List
from uuid import uuid4


RUN_STATUSES = {
    "pending",
    "planning",
    "running",
    "blocked",
    "completed",
    "failed",
    "cancelled",
}

PLAN_STATUSES = {
    "draft",
    "ready",
    "active",
    "blocked",
    "completed",
    "failed",
    "cancelled",
}

TASK_STATUSES = {
    "pending",
    "ready",
    "in_progress",
    "blocked",
    "completed",
    "failed",
    "cancelled",
}

ACTION_STATUSES = {
    "proposed",
    "approved",
    "running",
    "completed",
    "failed",
    "rejected",
    "cancelled",
}

VERIFICATION_STATUSES = {
    "pending",
    "passed",
    "failed",
    "warning",
    "skipped",
}

RISK_LEVELS = {
    "read",
    "local_write",
    "external_write",
    "destructive",
}


def _new_id():
    return str(uuid4())


def _now():
    return datetime.now(timezone.utc).isoformat()


def _require_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value


def _require_list(value, field_name):
    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")
    return list(value)


def _require_checks(value):
    if not isinstance(value, list):
        raise ValueError("checks_must_be_list")

    for check in value:
        if not isinstance(check, dict):
            raise ValueError("checks_must_contain_dicts")

    return [dict(check) for check in value]


def _require_dict(value, field_name):
    if not isinstance(value, dict):
        raise ValueError(f"{field_name}_must_be_dict")
    return dict(value)


def _validate_choice(value, allowed, field_name):
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return value


@dataclass
class GoalRequest:
    title: str
    objective: str
    constraints: List[str]
    acceptance_criteria: List[str]
    goal_id: str = field(default_factory=_new_id)

    def __post_init__(self):
        self.goal_id = _require_text(self.goal_id, "goal_id")
        self.title = _require_text(self.title, "title")
        self.objective = _require_text(self.objective, "objective")
        self.constraints = _require_list(self.constraints, "constraints")
        self.acceptance_criteria = _require_list(
            self.acceptance_criteria,
            "acceptance_criteria",
        )

    def to_dict(self):
        return {
            "goal_id": self.goal_id,
            "title": self.title,
            "objective": self.objective,
            "constraints": list(self.constraints),
            "acceptance_criteria": list(self.acceptance_criteria),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            goal_id=payload.get("goal_id", _new_id()),
            title=payload.get("title"),
            objective=payload.get("objective"),
            constraints=payload.get("constraints"),
            acceptance_criteria=payload.get("acceptance_criteria"),
        )


@dataclass
class RunRecord:
    title: str
    objective: str
    status: str
    run_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.run_id = _require_text(self.run_id, "run_id")
        self.title = _require_text(self.title, "title")
        self.objective = _require_text(self.objective, "objective")
        self.status = _validate_choice(self.status, RUN_STATUSES, "status")
        self.created_at = _require_text(self.created_at, "created_at")
        self.updated_at = _require_text(self.updated_at, "updated_at")

    def to_dict(self):
        return {
            "run_id": self.run_id,
            "title": self.title,
            "objective": self.objective,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            run_id=payload.get("run_id", _new_id()),
            title=payload.get("title"),
            objective=payload.get("objective"),
            status=payload.get("status"),
            created_at=payload.get("created_at", _now()),
            updated_at=payload.get("updated_at", _now()),
        )


@dataclass
class PlanRecord:
    run_id: str
    status: str
    assumptions: List[str]
    open_questions: List[str]
    completion_tests: List[str]
    plan_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.plan_id = _require_text(self.plan_id, "plan_id")
        self.run_id = _require_text(self.run_id, "run_id")
        self.status = _validate_choice(self.status, PLAN_STATUSES, "status")
        self.assumptions = _require_list(self.assumptions, "assumptions")
        self.open_questions = _require_list(self.open_questions, "open_questions")
        self.completion_tests = _require_list(
            self.completion_tests,
            "completion_tests",
        )
        self.created_at = _require_text(self.created_at, "created_at")

    def to_dict(self):
        return {
            "plan_id": self.plan_id,
            "run_id": self.run_id,
            "status": self.status,
            "assumptions": list(self.assumptions),
            "open_questions": list(self.open_questions),
            "completion_tests": list(self.completion_tests),
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            plan_id=payload.get("plan_id", _new_id()),
            run_id=payload.get("run_id"),
            status=payload.get("status"),
            assumptions=payload.get("assumptions"),
            open_questions=payload.get("open_questions"),
            completion_tests=payload.get("completion_tests"),
            created_at=payload.get("created_at", _now()),
        )


@dataclass
class TaskRecord:
    run_id: str
    title: str
    description: str
    status: str
    priority: int
    depends_on: List[str]
    acceptance_criteria: List[str]
    task_id: str = field(default_factory=_new_id)

    def __post_init__(self):
        self.task_id = _require_text(self.task_id, "task_id")
        self.run_id = _require_text(self.run_id, "run_id")
        self.title = _require_text(self.title, "title")
        self.description = _require_text(self.description, "description")
        self.status = _validate_choice(self.status, TASK_STATUSES, "status")

        if not isinstance(self.priority, int):
            raise ValueError("priority_must_be_int")

        self.depends_on = _require_list(self.depends_on, "depends_on")
        self.acceptance_criteria = _require_list(
            self.acceptance_criteria,
            "acceptance_criteria",
        )

    def to_dict(self):
        return {
            "task_id": self.task_id,
            "run_id": self.run_id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "depends_on": list(self.depends_on),
            "acceptance_criteria": list(self.acceptance_criteria),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            task_id=payload.get("task_id", _new_id()),
            run_id=payload.get("run_id"),
            title=payload.get("title"),
            description=payload.get("description"),
            status=payload.get("status"),
            priority=payload.get("priority"),
            depends_on=payload.get("depends_on"),
            acceptance_criteria=payload.get("acceptance_criteria"),
        )


@dataclass
class ActionRecord:
    task_id: str
    kind: str
    status: str
    risk_level: str
    action_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.action_id = _require_text(self.action_id, "action_id")
        self.task_id = _require_text(self.task_id, "task_id")
        self.kind = _require_text(self.kind, "kind")
        self.status = _validate_choice(self.status, ACTION_STATUSES, "status")
        self.risk_level = _validate_choice(
            self.risk_level,
            RISK_LEVELS,
            "risk_level",
        )
        self.created_at = _require_text(self.created_at, "created_at")

    def to_dict(self):
        return {
            "action_id": self.action_id,
            "task_id": self.task_id,
            "kind": self.kind,
            "status": self.status,
            "risk_level": self.risk_level,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            action_id=payload.get("action_id", _new_id()),
            task_id=payload.get("task_id"),
            kind=payload.get("kind"),
            status=payload.get("status"),
            risk_level=payload.get("risk_level"),
            created_at=payload.get("created_at", _now()),
        )


@dataclass
class VerificationResult:
    subject_kind: str
    subject_id: str
    overall_status: str
    checks: List[Dict[str, Any]]
    verification_id: str = field(default_factory=_new_id)
    evidence_ids: List[str] = field(default_factory=list)
    artifact_ids: List[str] = field(default_factory=list)
    source_ids: List[str] = field(default_factory=list)

    def __post_init__(self):
        self.verification_id = _require_text(
            self.verification_id,
            "verification_id",
        )
        self.subject_kind = _require_text(self.subject_kind, "subject_kind")
        self.subject_id = _require_text(self.subject_id, "subject_id")
        self.overall_status = _validate_choice(
            self.overall_status,
            VERIFICATION_STATUSES,
            "overall_status",
        )
        self.checks = _require_checks(self.checks)
        self.evidence_ids = _require_list(self.evidence_ids, "evidence_ids")
        self.artifact_ids = _require_list(self.artifact_ids, "artifact_ids")
        self.source_ids = _require_list(self.source_ids, "source_ids")

    def to_dict(self):
        return {
            "verification_id": self.verification_id,
            "subject_kind": self.subject_kind,
            "subject_id": self.subject_id,
            "overall_status": self.overall_status,
            "checks": [dict(check) for check in self.checks],
            "evidence_ids": list(self.evidence_ids),
            "artifact_ids": list(self.artifact_ids),
            "source_ids": list(self.source_ids),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            verification_id=payload.get("verification_id", _new_id()),
            subject_kind=payload.get("subject_kind"),
            subject_id=payload.get("subject_id"),
            overall_status=payload.get("overall_status"),
            checks=payload.get("checks"),
            evidence_ids=payload.get("evidence_ids", []),
            artifact_ids=payload.get("artifact_ids", []),
            source_ids=payload.get("source_ids", []),
        )


@dataclass
class ReflectionRecord:
    run_id: str
    summary: str
    lessons: List[str]
    follow_up_actions: List[str]
    metadata: Dict[str, Any]
    reflection_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.reflection_id = _require_text(
            self.reflection_id,
            "reflection_id",
        )
        self.run_id = _require_text(self.run_id, "run_id")
        self.summary = _require_text(self.summary, "summary")
        self.lessons = _require_list(self.lessons, "lessons")
        self.follow_up_actions = _require_list(
            self.follow_up_actions,
            "follow_up_actions",
        )
        self.metadata = _require_dict(self.metadata, "metadata")
        self.created_at = _require_text(self.created_at, "created_at")

    def to_dict(self):
        return {
            "reflection_id": self.reflection_id,
            "run_id": self.run_id,
            "summary": self.summary,
            "lessons": list(self.lessons),
            "follow_up_actions": list(self.follow_up_actions),
            "created_at": self.created_at,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            reflection_id=payload.get("reflection_id", _new_id()),
            run_id=payload.get("run_id"),
            summary=payload.get("summary"),
            lessons=payload.get("lessons"),
            follow_up_actions=payload.get("follow_up_actions"),
            created_at=payload.get("created_at", _now()),
            metadata=payload.get("metadata"),
        )


def _require_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload_must_be_dict")
