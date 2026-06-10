# =========================================================
# FILE: core/contracts/v4/reasoning.py
# JARVIS v4 - STRUCTURED REASONING CONTRACTS (Phase 1)
# =========================================================
#
# CONTRACT:
# - v4 structured decision shapes only
# - No provider integration
# - No runtime integration
# - No user I/O
# - No LLM calls
# =========================================================

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


V4_GOAL_TYPES = {
    "greeting",
    "identity",
    "capabilities",
    "status_request",
    "casual_answer",
    "design_planning",
    "project_planning",
    "research",
    "coding",
    "repo_inspection",
    "file_operation",
    "memory_recall",
    "task_planning",
    "approval_action_request",
    "uncertain",
}

V4_RISK_LEVELS = {
    "read",
    "medium",
    "high",
    "critical",
}

V4_CLARIFICATION_STATUSES = {
    "not_required",
    "required",
    "blocked",
}

V4_PROVIDER_STATUSES = {
    "unconfigured",
    "available",
    "success",
    "failure",
    "timeout",
    "unavailable",
}

V4_VERIFICATION_STATUSES = {
    "pending",
    "passed",
    "failed",
    "inconclusive",
}

V4_TOOL_APPROVAL_REQUIREMENTS = {
    "not_required",
    "required",
    "explicit_confirmation",
}

V4_REASONING_REQUEST_TYPES = {
    "intent_interpretation",
    "clarification_decision",
    "plan_draft",
    "tool_selection",
    "verification_strategy",
    "final_response",
    "general",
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


def _require_bool(value, field_name):
    if not isinstance(value, bool):
        raise ValueError(f"{field_name}_must_be_bool")
    return value


def _require_list(value, field_name):
    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")
    return list(value)


def _require_string_list(value, field_name):
    items = _require_list(value, field_name)
    for index, item in enumerate(items):
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"invalid_{field_name}_item_{index}")
    return items


def _require_dict(value, field_name):
    if not isinstance(value, dict):
        raise ValueError(f"{field_name}_must_be_dict")
    return dict(value)


def _validate_optional_dict(value, field_name):
    if value is None:
        return None
    return _require_dict(value, field_name)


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


@dataclass
class GoalIntakeResult:
    raw_input: str
    interpreted_goal: str
    goal_type: str
    domain: str
    expected_output: str
    intake_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    constraints: list[str] = field(default_factory=list)
    known_context: list[str] = field(default_factory=list)
    missing_information: list[str] = field(default_factory=list)
    risk_hint: str = "read"
    memory_need: bool = False
    tool_need: bool = False
    clarification_required: bool = False

    def __post_init__(self):
        self.intake_id = _require_text(self.intake_id, "intake_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.raw_input = _require_text(self.raw_input, "raw_input")
        self.interpreted_goal = _require_text(self.interpreted_goal, "interpreted_goal")
        self.goal_type = _validate_choice(self.goal_type, V4_GOAL_TYPES, "goal_type")
        self.domain = _require_text(self.domain, "domain")
        self.expected_output = _require_text(self.expected_output, "expected_output")
        self.constraints = _require_string_list(self.constraints, "constraints")
        self.known_context = _require_string_list(self.known_context, "known_context")
        self.missing_information = _require_string_list(
            self.missing_information,
            "missing_information",
        )
        self.risk_hint = _validate_choice(self.risk_hint, V4_RISK_LEVELS, "risk_hint")
        self.memory_need = _require_bool(self.memory_need, "memory_need")
        self.tool_need = _require_bool(self.tool_need, "tool_need")
        self.clarification_required = _require_bool(
            self.clarification_required,
            "clarification_required",
        )

    def to_dict(self):
        return {
            "intake_id": self.intake_id,
            "created_at": self.created_at,
            "raw_input": self.raw_input,
            "interpreted_goal": self.interpreted_goal,
            "goal_type": self.goal_type,
            "domain": self.domain,
            "expected_output": self.expected_output,
            "constraints": list(self.constraints),
            "known_context": list(self.known_context),
            "missing_information": list(self.missing_information),
            "risk_hint": self.risk_hint,
            "memory_need": self.memory_need,
            "tool_need": self.tool_need,
            "clarification_required": self.clarification_required,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            intake_id=payload.get("intake_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            raw_input=payload.get("raw_input"),
            interpreted_goal=payload.get("interpreted_goal"),
            goal_type=payload.get("goal_type"),
            domain=payload.get("domain"),
            expected_output=payload.get("expected_output"),
            constraints=payload.get("constraints", []),
            known_context=payload.get("known_context", []),
            missing_information=payload.get("missing_information", []),
            risk_hint=payload.get("risk_hint", "read"),
            memory_need=payload.get("memory_need", False),
            tool_need=payload.get("tool_need", False),
            clarification_required=payload.get("clarification_required", False),
        )


@dataclass
class IntentInterpretation:
    intake_id: str
    interpreted_goal: str
    goal_type: str
    domain: str
    expected_output: str
    workflow_type: str
    interpretation_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    constraints: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    missing_information: list[str] = field(default_factory=list)
    confidence: float = 0.5

    def __post_init__(self):
        self.interpretation_id = _require_text(
            self.interpretation_id,
            "interpretation_id",
        )
        self.created_at = _require_text(self.created_at, "created_at")
        self.intake_id = _require_text(self.intake_id, "intake_id")
        self.interpreted_goal = _require_text(self.interpreted_goal, "interpreted_goal")
        self.goal_type = _validate_choice(self.goal_type, V4_GOAL_TYPES, "goal_type")
        self.domain = _require_text(self.domain, "domain")
        self.expected_output = _require_text(self.expected_output, "expected_output")
        self.workflow_type = _require_text(self.workflow_type, "workflow_type")
        self.constraints = _require_string_list(self.constraints, "constraints")
        self.assumptions = _require_string_list(self.assumptions, "assumptions")
        self.missing_information = _require_string_list(
            self.missing_information,
            "missing_information",
        )
        self.confidence = _validate_confidence(self.confidence)

    def to_dict(self):
        return {
            "interpretation_id": self.interpretation_id,
            "created_at": self.created_at,
            "intake_id": self.intake_id,
            "interpreted_goal": self.interpreted_goal,
            "goal_type": self.goal_type,
            "domain": self.domain,
            "expected_output": self.expected_output,
            "workflow_type": self.workflow_type,
            "constraints": list(self.constraints),
            "assumptions": list(self.assumptions),
            "missing_information": list(self.missing_information),
            "confidence": self.confidence,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            interpretation_id=payload.get("interpretation_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            intake_id=payload.get("intake_id"),
            interpreted_goal=payload.get("interpreted_goal"),
            goal_type=payload.get("goal_type"),
            domain=payload.get("domain"),
            expected_output=payload.get("expected_output"),
            workflow_type=payload.get("workflow_type"),
            constraints=payload.get("constraints", []),
            assumptions=payload.get("assumptions", []),
            missing_information=payload.get("missing_information", []),
            confidence=payload.get("confidence", 0.5),
        )


@dataclass
class ClarificationDecision:
    status: str
    decision_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    intake_id: str | None = None
    question: str | None = None
    why_needed: str | None = None
    blocked_decision: str | None = None
    suggested_options: list[str] = field(default_factory=list)
    safe_default_if_any: str | None = None

    def __post_init__(self):
        self.decision_id = _require_text(self.decision_id, "decision_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.status = _validate_choice(
            self.status,
            V4_CLARIFICATION_STATUSES,
            "clarification_status",
        )
        self.intake_id = _validate_optional_text(self.intake_id, "intake_id")
        self.question = _validate_optional_text(self.question, "question")
        self.why_needed = _validate_optional_text(self.why_needed, "why_needed")
        self.blocked_decision = _validate_optional_text(
            self.blocked_decision,
            "blocked_decision",
        )
        self.suggested_options = _require_string_list(
            self.suggested_options,
            "suggested_options",
        )
        self.safe_default_if_any = _validate_optional_text(
            self.safe_default_if_any,
            "safe_default_if_any",
        )
        if self.status == "required":
            self.question = _require_text(self.question, "question")
            self.why_needed = _require_text(self.why_needed, "why_needed")

    def to_dict(self):
        return {
            "decision_id": self.decision_id,
            "created_at": self.created_at,
            "intake_id": self.intake_id,
            "status": self.status,
            "question": self.question,
            "why_needed": self.why_needed,
            "blocked_decision": self.blocked_decision,
            "suggested_options": list(self.suggested_options),
            "safe_default_if_any": self.safe_default_if_any,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            decision_id=payload.get("decision_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            intake_id=payload.get("intake_id"),
            status=payload.get("status"),
            question=payload.get("question"),
            why_needed=payload.get("why_needed"),
            blocked_decision=payload.get("blocked_decision"),
            suggested_options=payload.get("suggested_options", []),
            safe_default_if_any=payload.get("safe_default_if_any"),
        )


@dataclass
class ReasoningRequest:
    request_type: str
    output_contract: str
    input_context: dict
    request_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    intake_id: str | None = None
    provider_profile: str | None = None
    metadata: dict | None = None

    def __post_init__(self):
        self.request_id = _require_text(self.request_id, "request_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.request_type = _validate_choice(
            self.request_type,
            V4_REASONING_REQUEST_TYPES,
            "request_type",
        )
        self.output_contract = _require_text(self.output_contract, "output_contract")
        self.input_context = _require_dict(self.input_context, "input_context")
        self.intake_id = _validate_optional_text(self.intake_id, "intake_id")
        self.provider_profile = _validate_optional_text(
            self.provider_profile,
            "provider_profile",
        )
        self.metadata = _validate_optional_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "request_id": self.request_id,
            "created_at": self.created_at,
            "request_type": self.request_type,
            "output_contract": self.output_contract,
            "input_context": dict(self.input_context),
            "intake_id": self.intake_id,
            "provider_profile": self.provider_profile,
            "metadata": None if self.metadata is None else dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            request_id=payload.get("request_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            request_type=payload.get("request_type"),
            output_contract=payload.get("output_contract"),
            input_context=payload.get("input_context", {}),
            intake_id=payload.get("intake_id"),
            provider_profile=payload.get("provider_profile"),
            metadata=payload.get("metadata"),
        )


@dataclass
class ReasoningResponse:
    request_id: str
    provider_status: str
    output_contract: str
    structured_payload: dict
    response_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    parse_valid: bool = True
    error_message: str | None = None
    usage_metadata: dict | None = None

    def __post_init__(self):
        self.response_id = _require_text(self.response_id, "response_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.request_id = _require_text(self.request_id, "request_id")
        self.provider_status = _validate_choice(
            self.provider_status,
            V4_PROVIDER_STATUSES,
            "provider_status",
        )
        self.output_contract = _require_text(self.output_contract, "output_contract")
        self.structured_payload = _require_dict(
            self.structured_payload,
            "structured_payload",
        )
        self.parse_valid = _require_bool(self.parse_valid, "parse_valid")
        self.error_message = _validate_optional_text(self.error_message, "error_message")
        self.usage_metadata = _validate_optional_dict(
            self.usage_metadata,
            "usage_metadata",
        )
        if not self.parse_valid and self.error_message is None:
            raise ValueError("missing_error_message")

    def to_dict(self):
        return {
            "response_id": self.response_id,
            "created_at": self.created_at,
            "request_id": self.request_id,
            "provider_status": self.provider_status,
            "output_contract": self.output_contract,
            "structured_payload": dict(self.structured_payload),
            "parse_valid": self.parse_valid,
            "error_message": self.error_message,
            "usage_metadata": None
            if self.usage_metadata is None
            else dict(self.usage_metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            response_id=payload.get("response_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            request_id=payload.get("request_id"),
            provider_status=payload.get("provider_status"),
            output_contract=payload.get("output_contract"),
            structured_payload=payload.get("structured_payload", {}),
            parse_valid=payload.get("parse_valid", True),
            error_message=payload.get("error_message"),
            usage_metadata=payload.get("usage_metadata"),
        )


@dataclass
class PlanTaskItem:
    task_id: str
    title: str
    description: str
    depends_on: list[str] = field(default_factory=list)

    def __post_init__(self):
        self.task_id = _require_text(self.task_id, "task_id")
        self.title = _require_text(self.title, "title")
        self.description = _require_text(self.description, "description")
        self.depends_on = _require_string_list(self.depends_on, "depends_on")

    def to_dict(self):
        return {
            "task_id": self.task_id,
            "title": self.title,
            "description": self.description,
            "depends_on": list(self.depends_on),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            task_id=payload.get("task_id"),
            title=payload.get("title"),
            description=payload.get("description"),
            depends_on=payload.get("depends_on", []),
        )


@dataclass
class PlanDraft:
    goal_summary: str
    success_criteria: list[str]
    verification_approach: str
    plan_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    intake_id: str | None = None
    assumptions: list[str] = field(default_factory=list)
    tasks: list[PlanTaskItem] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    tool_needs: list[str] = field(default_factory=list)
    memory_needs: list[str] = field(default_factory=list)
    risk_level: str = "read"
    approval_required: bool = False
    expected_output: str | None = None

    def __post_init__(self):
        self.plan_id = _require_text(self.plan_id, "plan_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.goal_summary = _require_text(self.goal_summary, "goal_summary")
        self.success_criteria = _require_string_list(
            self.success_criteria,
            "success_criteria",
        )
        if not self.success_criteria:
            raise ValueError("missing_success_criteria")
        self.verification_approach = _require_text(
            self.verification_approach,
            "verification_approach",
        )
        self.intake_id = _validate_optional_text(self.intake_id, "intake_id")
        self.assumptions = _require_string_list(self.assumptions, "assumptions")
        self.tasks = _validate_plan_tasks(self.tasks)
        self.dependencies = _require_string_list(self.dependencies, "dependencies")
        self.tool_needs = _require_string_list(self.tool_needs, "tool_needs")
        self.memory_needs = _require_string_list(self.memory_needs, "memory_needs")
        self.risk_level = _validate_choice(self.risk_level, V4_RISK_LEVELS, "risk_level")
        self.approval_required = _require_bool(
            self.approval_required,
            "approval_required",
        )
        self.expected_output = _validate_optional_text(
            self.expected_output,
            "expected_output",
        )
        if self.risk_level in {"high", "critical"} and not self.approval_required:
            raise ValueError("high_risk_requires_approval")

    def to_dict(self):
        return {
            "plan_id": self.plan_id,
            "created_at": self.created_at,
            "intake_id": self.intake_id,
            "goal_summary": self.goal_summary,
            "assumptions": list(self.assumptions),
            "success_criteria": list(self.success_criteria),
            "tasks": [task.to_dict() for task in self.tasks],
            "dependencies": list(self.dependencies),
            "tool_needs": list(self.tool_needs),
            "memory_needs": list(self.memory_needs),
            "risk_level": self.risk_level,
            "approval_required": self.approval_required,
            "verification_approach": self.verification_approach,
            "expected_output": self.expected_output,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        raw_tasks = payload.get("tasks", [])
        tasks = [
            item if isinstance(item, PlanTaskItem) else PlanTaskItem.from_dict(item)
            for item in raw_tasks
        ]
        return cls(
            plan_id=payload.get("plan_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            intake_id=payload.get("intake_id"),
            goal_summary=payload.get("goal_summary"),
            assumptions=payload.get("assumptions", []),
            success_criteria=payload.get("success_criteria", []),
            tasks=tasks,
            dependencies=payload.get("dependencies", []),
            tool_needs=payload.get("tool_needs", []),
            memory_needs=payload.get("memory_needs", []),
            risk_level=payload.get("risk_level", "read"),
            approval_required=payload.get("approval_required", False),
            verification_approach=payload.get("verification_approach"),
            expected_output=payload.get("expected_output"),
        )


def _validate_plan_tasks(value):
    if not isinstance(value, list):
        raise ValueError("tasks_must_be_list")
    tasks = []
    for index, item in enumerate(value):
        if isinstance(item, PlanTaskItem):
            tasks.append(item)
        elif isinstance(item, dict):
            tasks.append(PlanTaskItem.from_dict(item))
        else:
            raise ValueError(f"invalid_task_item_{index}")
    return tasks


@dataclass
class MemoryUseDecision:
    memory_needed: bool
    decision_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    intake_id: str | None = None
    memory_types: list[str] = field(default_factory=list)
    recall_query: str | None = None
    relevance_summary: str | None = None
    memory_ids: list[str] = field(default_factory=list)
    conflict_detected: bool = False
    conflict_summary: str | None = None

    def __post_init__(self):
        self.decision_id = _require_text(self.decision_id, "decision_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.memory_needed = _require_bool(self.memory_needed, "memory_needed")
        self.intake_id = _validate_optional_text(self.intake_id, "intake_id")
        self.memory_types = _require_string_list(self.memory_types, "memory_types")
        self.recall_query = _validate_optional_text(self.recall_query, "recall_query")
        self.relevance_summary = _validate_optional_text(
            self.relevance_summary,
            "relevance_summary",
        )
        self.memory_ids = _require_string_list(self.memory_ids, "memory_ids")
        self.conflict_detected = _require_bool(
            self.conflict_detected,
            "conflict_detected",
        )
        self.conflict_summary = _validate_optional_text(
            self.conflict_summary,
            "conflict_summary",
        )
        if self.memory_needed and not self.recall_query:
            raise ValueError("missing_recall_query")
        if self.conflict_detected and self.conflict_summary is None:
            raise ValueError("missing_conflict_summary")

    def to_dict(self):
        return {
            "decision_id": self.decision_id,
            "created_at": self.created_at,
            "intake_id": self.intake_id,
            "memory_needed": self.memory_needed,
            "memory_types": list(self.memory_types),
            "recall_query": self.recall_query,
            "relevance_summary": self.relevance_summary,
            "memory_ids": list(self.memory_ids),
            "conflict_detected": self.conflict_detected,
            "conflict_summary": self.conflict_summary,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            decision_id=payload.get("decision_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            intake_id=payload.get("intake_id"),
            memory_needed=payload.get("memory_needed", False),
            memory_types=payload.get("memory_types", []),
            recall_query=payload.get("recall_query"),
            relevance_summary=payload.get("relevance_summary"),
            memory_ids=payload.get("memory_ids", []),
            conflict_detected=payload.get("conflict_detected", False),
            conflict_summary=payload.get("conflict_summary"),
        )


@dataclass
class ToolUseDecision:
    tool_selected: bool
    tool_name: str | None
    reason: str
    input_arguments: dict
    risk_level: str
    approval_requirement: str
    decision_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    intake_id: str | None = None
    verification_hint: str | None = None

    def __post_init__(self):
        self.decision_id = _require_text(self.decision_id, "decision_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.tool_selected = _require_bool(self.tool_selected, "tool_selected")
        self.tool_name = _validate_optional_text(self.tool_name, "tool_name")
        self.reason = _require_text(self.reason, "reason")
        self.input_arguments = _require_dict(self.input_arguments, "input_arguments")
        self.risk_level = _validate_choice(self.risk_level, V4_RISK_LEVELS, "risk_level")
        self.approval_requirement = _validate_choice(
            self.approval_requirement,
            V4_TOOL_APPROVAL_REQUIREMENTS,
            "approval_requirement",
        )
        self.intake_id = _validate_optional_text(self.intake_id, "intake_id")
        self.verification_hint = _validate_optional_text(
            self.verification_hint,
            "verification_hint",
        )
        if self.tool_selected and self.tool_name is None:
            raise ValueError("missing_tool_name")
        if self.risk_level in {"high", "critical"}:
            if self.approval_requirement == "not_required":
                raise ValueError("high_risk_tool_requires_approval")

    def to_dict(self):
        return {
            "decision_id": self.decision_id,
            "created_at": self.created_at,
            "intake_id": self.intake_id,
            "tool_selected": self.tool_selected,
            "tool_name": self.tool_name,
            "reason": self.reason,
            "input_arguments": dict(self.input_arguments),
            "risk_level": self.risk_level,
            "approval_requirement": self.approval_requirement,
            "verification_hint": self.verification_hint,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            decision_id=payload.get("decision_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            intake_id=payload.get("intake_id"),
            tool_selected=payload.get("tool_selected", False),
            tool_name=payload.get("tool_name"),
            reason=payload.get("reason"),
            input_arguments=payload.get("input_arguments", {}),
            risk_level=payload.get("risk_level", "read"),
            approval_requirement=payload.get(
                "approval_requirement",
                "not_required",
            ),
            verification_hint=payload.get("verification_hint"),
        )


@dataclass
class VerificationStrategy:
    verification_approach: str
    evidence_required: list[str]
    strategy_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    intake_id: str | None = None
    checks: list[str] = field(default_factory=list)
    human_review_needed: bool = False
    verification_status: str = "pending"

    def __post_init__(self):
        self.strategy_id = _require_text(self.strategy_id, "strategy_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.verification_approach = _require_text(
            self.verification_approach,
            "verification_approach",
        )
        self.evidence_required = _require_string_list(
            self.evidence_required,
            "evidence_required",
        )
        if not self.evidence_required:
            raise ValueError("missing_evidence_required")
        self.intake_id = _validate_optional_text(self.intake_id, "intake_id")
        self.checks = _require_string_list(self.checks, "checks")
        self.human_review_needed = _require_bool(
            self.human_review_needed,
            "human_review_needed",
        )
        self.verification_status = _validate_choice(
            self.verification_status,
            V4_VERIFICATION_STATUSES,
            "verification_status",
        )

    def to_dict(self):
        return {
            "strategy_id": self.strategy_id,
            "created_at": self.created_at,
            "intake_id": self.intake_id,
            "verification_approach": self.verification_approach,
            "checks": list(self.checks),
            "evidence_required": list(self.evidence_required),
            "human_review_needed": self.human_review_needed,
            "verification_status": self.verification_status,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            strategy_id=payload.get("strategy_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            intake_id=payload.get("intake_id"),
            verification_approach=payload.get("verification_approach"),
            checks=payload.get("checks", []),
            evidence_required=payload.get("evidence_required", []),
            human_review_needed=payload.get("human_review_needed", False),
            verification_status=payload.get("verification_status", "pending"),
        )


@dataclass
class FinalResponsePlan:
    user_message: str
    plan_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    intake_id: str | None = None
    evidence_summary: str | None = None
    next_action: str | None = None
    limitations: list[str] = field(default_factory=list)
    include_verification_summary: bool = False

    def __post_init__(self):
        self.plan_id = _require_text(self.plan_id, "plan_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.user_message = _require_text(self.user_message, "user_message")
        self.intake_id = _validate_optional_text(self.intake_id, "intake_id")
        self.evidence_summary = _validate_optional_text(
            self.evidence_summary,
            "evidence_summary",
        )
        self.next_action = _validate_optional_text(self.next_action, "next_action")
        self.limitations = _require_string_list(self.limitations, "limitations")
        self.include_verification_summary = _require_bool(
            self.include_verification_summary,
            "include_verification_summary",
        )

    def to_dict(self):
        return {
            "plan_id": self.plan_id,
            "created_at": self.created_at,
            "intake_id": self.intake_id,
            "user_message": self.user_message,
            "evidence_summary": self.evidence_summary,
            "next_action": self.next_action,
            "limitations": list(self.limitations),
            "include_verification_summary": self.include_verification_summary,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            plan_id=payload.get("plan_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            intake_id=payload.get("intake_id"),
            user_message=payload.get("user_message"),
            evidence_summary=payload.get("evidence_summary"),
            next_action=payload.get("next_action"),
            limitations=payload.get("limitations", []),
            include_verification_summary=payload.get(
                "include_verification_summary",
                False,
            ),
        )


@dataclass
class ProviderFailureResult:
    provider_name: str
    failure_code: str
    failure_message: str
    safe_user_message: str
    failure_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    request_id: str | None = None
    provider_status: str = "failure"
    retry_allowed: bool = False
    fallback_available: bool = False

    def __post_init__(self):
        self.failure_id = _require_text(self.failure_id, "failure_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.provider_name = _require_text(self.provider_name, "provider_name")
        self.failure_code = _require_text(self.failure_code, "failure_code")
        self.failure_message = _require_text(self.failure_message, "failure_message")
        self.safe_user_message = _require_text(
            self.safe_user_message,
            "safe_user_message",
        )
        self.request_id = _validate_optional_text(self.request_id, "request_id")
        self.provider_status = _validate_choice(
            self.provider_status,
            {"failure", "timeout", "unavailable"},
            "provider_status",
        )
        self.retry_allowed = _require_bool(self.retry_allowed, "retry_allowed")
        self.fallback_available = _require_bool(
            self.fallback_available,
            "fallback_available",
        )

    def to_dict(self):
        return {
            "failure_id": self.failure_id,
            "created_at": self.created_at,
            "request_id": self.request_id,
            "provider_name": self.provider_name,
            "provider_status": self.provider_status,
            "failure_code": self.failure_code,
            "failure_message": self.failure_message,
            "retry_allowed": self.retry_allowed,
            "fallback_available": self.fallback_available,
            "safe_user_message": self.safe_user_message,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            failure_id=payload.get("failure_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            request_id=payload.get("request_id"),
            provider_name=payload.get("provider_name"),
            provider_status=payload.get("provider_status", "failure"),
            failure_code=payload.get("failure_code"),
            failure_message=payload.get("failure_message"),
            retry_allowed=payload.get("retry_allowed", False),
            fallback_available=payload.get("fallback_available", False),
            safe_user_message=payload.get("safe_user_message"),
        )
