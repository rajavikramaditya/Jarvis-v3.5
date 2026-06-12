# =========================================================
# FILE: core/contracts/v4/learning.py
# JARVIS v4 - LEARNING INTEGRATION CONTRACTS (Phase 13 + L5)
# =========================================================

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

V4_LEARNING_STATUSES = {
    "learned",
    "pending_approval",
    "skipped",
    "rejected",
    "failed",
    "not_needed",
}

V4_LEARNING_TYPES = {
    "user_correction",
    "failure_lesson",
    "success_lesson",
    "replay_case_candidate",
    "skill_candidate",
    "not_applicable",
}

SEMANTIC_LESSON_SCHEMA_VERSION = "1.0"
LESSON_MATCH_SCHEMA_VERSION = "1.0"
FEEDBACK_SCHEMA_VERSION = "1.0"
REGRESSION_CANDIDATE_SCHEMA_VERSION = "1.0"
TRAINING_CANDIDATE_SCHEMA_VERSION = "1.0"

SEMANTIC_LESSON_STATUSES = {
    "active",
    "superseded",
    "rejected",
    "pending",
}

FEEDBACK_TYPES = {
    "owner_correction",
    "wrong_intent",
    "wrong_status_claim",
    "wrong_capability_claim",
    "bad_plan",
    "unsafe_tool_suggestion",
    "missing_clarification",
    "unsupported_factual_answer",
    "provider_output_rejected",
    "memory_conflict",
}

FEEDBACK_STATUSES = {
    "pending",
    "accepted",
    "rejected",
    "superseded",
}

REGRESSION_CANDIDATE_STATUSES = {
    "pending",
    "accepted",
    "rejected",
}

TRAINING_CANDIDATE_STATUSES = {
    "pending",
    "accepted",
    "rejected",
}


def _new_id() -> str:
    return str(uuid4())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_dict(value, field_name):
    if not isinstance(value, dict):
        raise ValueError(f"{field_name}_must_be_dict")
    return dict(value)


def _require_float(value, field_name):
    if not isinstance(value, (int, float)):
        raise ValueError(f"{field_name}_must_be_number")
    number = float(value)
    if number < 0.0 or number > 1.0:
        raise ValueError(f"invalid_{field_name}")
    return number


def _optional_text(value):
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError("optional_text_invalid")
    return value.strip()


def _optional_embedding(value):
    if value is None:
        return None
    if not isinstance(value, list):
        raise ValueError("embedding_vector_must_be_list")
    return [float(item) for item in value]


def _require_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value


def _require_bool(value, field_name):
    if not isinstance(value, bool):
        raise ValueError(f"{field_name}_must_be_bool")
    return value


def _require_list(value, field_name):
    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")
    return list(value)


def _validate_choice(value, allowed, field_name):
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return value


@dataclass
class V4LearningIntegrationResult:
    status: str
    learning_type: str
    source_event: str
    should_learn: bool
    reason: str
    approval_required: bool
    stored: bool
    inspectable_summary: str
    memory_update_candidate: dict | None = None
    correction_record: dict | None = None
    failure_lesson: dict | None = None
    success_lesson: dict | None = None
    replay_case_candidate: dict | None = None
    skill_candidate: dict | None = None
    storage_reference: str | None = None
    skipped_reason: str | None = None
    semantic_lesson_id: str | None = None
    semantic_lesson_record: dict | None = None
    feedback_record: dict | None = None
    regression_candidate: dict | None = None
    training_candidate: dict | None = None

    def __post_init__(self):
        _validate_choice(self.status, V4_LEARNING_STATUSES, "status")
        _validate_choice(self.learning_type, V4_LEARNING_TYPES, "learning_type")
        self.source_event = _require_text(self.source_event, "source_event")
        _require_bool(self.should_learn, "should_learn")
        self.reason = _require_text(self.reason, "reason")
        _require_bool(self.approval_required, "approval_required")
        _require_bool(self.stored, "stored")
        self.inspectable_summary = _require_text(
            self.inspectable_summary,
            "inspectable_summary",
        )
        if self.status == "learned" and not self.stored:
            raise ValueError("learned_status_requires_stored_true")
        if self.status == "skipped" and self.stored:
            raise ValueError("skipped_status_must_not_store")

    def to_dict(self):
        return {
            "status": self.status,
            "learning_type": self.learning_type,
            "source_event": self.source_event,
            "should_learn": self.should_learn,
            "reason": self.reason,
            "approval_required": self.approval_required,
            "stored": self.stored,
            "inspectable_summary": self.inspectable_summary,
            "memory_update_candidate": self.memory_update_candidate,
            "correction_record": self.correction_record,
            "failure_lesson": self.failure_lesson,
            "success_lesson": self.success_lesson,
            "replay_case_candidate": self.replay_case_candidate,
            "skill_candidate": self.skill_candidate,
            "storage_reference": self.storage_reference,
            "skipped_reason": self.skipped_reason,
            "semantic_lesson_id": self.semantic_lesson_id,
            "semantic_lesson_record": self.semantic_lesson_record,
            "feedback_record": self.feedback_record,
            "regression_candidate": self.regression_candidate,
            "training_candidate": self.training_candidate,
        }


@dataclass
class SemanticLesson:
    schema_version: str
    record_version: int
    lesson_id: str
    created_at: str
    updated_at: str
    source_type: str
    source_id: str
    owner_confirmed: bool
    input_examples: list[str]
    meaning_summary: str
    intent_label: str
    goal_type: str
    response_policy_hint: str
    risk_hint: str
    confidence: float
    status: str
    provenance: dict
    embedding_vector: list[float] | None = None
    supersedes_lesson_id: str | None = None
    superseded_by_lesson_id: str | None = None

    def __post_init__(self):
        self.schema_version = _require_text(self.schema_version, "schema_version")
        if self.schema_version != SEMANTIC_LESSON_SCHEMA_VERSION:
            raise ValueError("unsupported_semantic_lesson_schema_version")
        if not isinstance(self.record_version, int) or self.record_version < 1:
            raise ValueError("invalid_record_version")
        self.lesson_id = _require_text(self.lesson_id, "lesson_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.updated_at = _require_text(self.updated_at, "updated_at")
        self.source_type = _require_text(self.source_type, "source_type")
        self.source_id = _require_text(self.source_id, "source_id")
        _require_bool(self.owner_confirmed, "owner_confirmed")
        examples = _require_list(self.input_examples, "input_examples")
        if not examples:
            raise ValueError("input_examples_must_not_be_empty")
        self.input_examples = [str(item).strip() for item in examples if str(item).strip()]
        if not self.input_examples:
            raise ValueError("input_examples_must_not_be_empty")
        self.meaning_summary = _require_text(self.meaning_summary, "meaning_summary")
        self.intent_label = _require_text(self.intent_label, "intent_label")
        self.goal_type = _require_text(self.goal_type, "goal_type")
        self.response_policy_hint = _require_text(
            self.response_policy_hint,
            "response_policy_hint",
        )
        self.risk_hint = _require_text(self.risk_hint, "risk_hint")
        self.confidence = _require_float(self.confidence, "confidence")
        _validate_choice(self.status, SEMANTIC_LESSON_STATUSES, "status")
        self.provenance = _require_dict(self.provenance, "provenance")
        self.embedding_vector = _optional_embedding(self.embedding_vector)
        self.supersedes_lesson_id = _optional_text(self.supersedes_lesson_id)
        self.superseded_by_lesson_id = _optional_text(self.superseded_by_lesson_id)

    def to_dict(self) -> dict:
        payload = {
            "schema_version": self.schema_version,
            "record_version": self.record_version,
            "lesson_id": self.lesson_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "source_type": self.source_type,
            "source_id": self.source_id,
            "owner_confirmed": self.owner_confirmed,
            "input_examples": list(self.input_examples),
            "meaning_summary": self.meaning_summary,
            "intent_label": self.intent_label,
            "goal_type": self.goal_type,
            "response_policy_hint": self.response_policy_hint,
            "risk_hint": self.risk_hint,
            "confidence": self.confidence,
            "status": self.status,
            "provenance": dict(self.provenance),
            "supersedes_lesson_id": self.supersedes_lesson_id,
            "superseded_by_lesson_id": self.superseded_by_lesson_id,
        }
        if self.embedding_vector is not None:
            payload["embedding_vector"] = list(self.embedding_vector)
        return payload

    @classmethod
    def from_dict(cls, payload: dict) -> SemanticLesson:
        if not isinstance(payload, dict):
            raise ValueError("semantic_lesson_payload_must_be_dict")
        return cls(
            schema_version=payload.get("schema_version", SEMANTIC_LESSON_SCHEMA_VERSION),
            record_version=int(payload.get("record_version", 1)),
            lesson_id=payload.get("lesson_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            updated_at=payload.get("updated_at", _now()),
            source_type=payload.get("source_type", "unknown"),
            source_id=payload.get("source_id", "unknown"),
            owner_confirmed=bool(payload.get("owner_confirmed", False)),
            input_examples=list(payload.get("input_examples", [])),
            meaning_summary=payload.get("meaning_summary", ""),
            intent_label=payload.get("intent_label", "owner_correction"),
            goal_type=payload.get("goal_type", "project_planning"),
            response_policy_hint=payload.get(
                "response_policy_hint",
                "render_from_evidence_not_fixed_answer",
            ),
            risk_hint=payload.get("risk_hint", "read"),
            confidence=float(payload.get("confidence", 0.7)),
            status=payload.get("status", "active"),
            provenance=payload.get("provenance", {}),
            embedding_vector=payload.get("embedding_vector"),
            supersedes_lesson_id=payload.get("supersedes_lesson_id"),
            superseded_by_lesson_id=payload.get("superseded_by_lesson_id"),
        )


@dataclass
class FeedbackRecord:
    schema_version: str
    record_version: int
    feedback_id: str
    created_at: str
    feedback_type: str
    original_input: str
    previous_interpretation_summary: str
    previous_output_summary: str
    owner_confirmed: bool
    status: str
    risk_hint: str
    provenance: dict
    updated_at: str | None = None
    corrected_interpretation: str | None = None
    corrected_output_summary: str | None = None
    source_event_id: str | None = None
    linked_lesson_id: str | None = None
    supersedes_lesson_id: str | None = None
    regression_candidate_id: str | None = None
    training_candidate_id: str | None = None

    def __post_init__(self):
        self.schema_version = _require_text(self.schema_version, "schema_version")
        if self.schema_version != FEEDBACK_SCHEMA_VERSION:
            raise ValueError("unsupported_feedback_schema_version")
        if not isinstance(self.record_version, int) or self.record_version < 1:
            raise ValueError("invalid_record_version")
        self.feedback_id = _require_text(self.feedback_id, "feedback_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.updated_at = _optional_text(self.updated_at)
        _validate_choice(self.feedback_type, FEEDBACK_TYPES, "feedback_type")
        self.original_input = _require_text(self.original_input, "original_input")
        self.previous_interpretation_summary = _require_text(
            self.previous_interpretation_summary,
            "previous_interpretation_summary",
        )
        self.previous_output_summary = _require_text(
            self.previous_output_summary,
            "previous_output_summary",
        )
        self.corrected_interpretation = _optional_text(self.corrected_interpretation)
        self.corrected_output_summary = _optional_text(self.corrected_output_summary)
        _require_bool(self.owner_confirmed, "owner_confirmed")
        self.source_event_id = _optional_text(self.source_event_id)
        self.linked_lesson_id = _optional_text(self.linked_lesson_id)
        self.supersedes_lesson_id = _optional_text(self.supersedes_lesson_id)
        self.regression_candidate_id = _optional_text(self.regression_candidate_id)
        self.training_candidate_id = _optional_text(self.training_candidate_id)
        _validate_choice(self.status, FEEDBACK_STATUSES, "status")
        self.risk_hint = _require_text(self.risk_hint, "risk_hint")
        self.provenance = _require_dict(self.provenance, "provenance")

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "record_version": self.record_version,
            "feedback_id": self.feedback_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "feedback_type": self.feedback_type,
            "original_input": self.original_input,
            "previous_interpretation_summary": self.previous_interpretation_summary,
            "previous_output_summary": self.previous_output_summary,
            "corrected_interpretation": self.corrected_interpretation,
            "corrected_output_summary": self.corrected_output_summary,
            "owner_confirmed": self.owner_confirmed,
            "source_event_id": self.source_event_id,
            "linked_lesson_id": self.linked_lesson_id,
            "supersedes_lesson_id": self.supersedes_lesson_id,
            "regression_candidate_id": self.regression_candidate_id,
            "training_candidate_id": self.training_candidate_id,
            "status": self.status,
            "risk_hint": self.risk_hint,
            "provenance": dict(self.provenance),
        }

    @classmethod
    def from_dict(cls, payload: dict) -> FeedbackRecord:
        if not isinstance(payload, dict):
            raise ValueError("feedback_record_payload_must_be_dict")
        return cls(
            schema_version=payload.get("schema_version", FEEDBACK_SCHEMA_VERSION),
            record_version=int(payload.get("record_version", 1)),
            feedback_id=payload.get("feedback_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            updated_at=payload.get("updated_at"),
            feedback_type=payload.get("feedback_type", "owner_correction"),
            original_input=payload.get("original_input", ""),
            previous_interpretation_summary=payload.get(
                "previous_interpretation_summary",
                "",
            ),
            previous_output_summary=payload.get("previous_output_summary", ""),
            corrected_interpretation=payload.get("corrected_interpretation"),
            corrected_output_summary=payload.get("corrected_output_summary"),
            owner_confirmed=bool(payload.get("owner_confirmed", False)),
            source_event_id=payload.get("source_event_id"),
            linked_lesson_id=payload.get("linked_lesson_id"),
            supersedes_lesson_id=payload.get("supersedes_lesson_id"),
            regression_candidate_id=payload.get("regression_candidate_id"),
            training_candidate_id=payload.get("training_candidate_id"),
            status=payload.get("status", "pending"),
            risk_hint=payload.get("risk_hint", "read"),
            provenance=payload.get("provenance", {}),
        )


@dataclass
class RegressionCandidate:
    schema_version: str
    record_version: int
    candidate_id: str
    source_feedback_id: str
    input_text: str
    expected_behavior_summary: str
    failure_type: str
    should_become_test: bool
    owner_confirmed: bool
    status: str
    provenance: dict
    test_file_suggestion: str | None = None

    def __post_init__(self):
        self.schema_version = _require_text(self.schema_version, "schema_version")
        if self.schema_version != REGRESSION_CANDIDATE_SCHEMA_VERSION:
            raise ValueError("unsupported_regression_candidate_schema_version")
        if not isinstance(self.record_version, int) or self.record_version < 1:
            raise ValueError("invalid_record_version")
        self.candidate_id = _require_text(self.candidate_id, "candidate_id")
        self.source_feedback_id = _require_text(self.source_feedback_id, "source_feedback_id")
        self.input_text = _require_text(self.input_text, "input_text")
        self.expected_behavior_summary = _require_text(
            self.expected_behavior_summary,
            "expected_behavior_summary",
        )
        self.failure_type = _require_text(self.failure_type, "failure_type")
        _require_bool(self.should_become_test, "should_become_test")
        self.test_file_suggestion = _optional_text(self.test_file_suggestion)
        _require_bool(self.owner_confirmed, "owner_confirmed")
        _validate_choice(self.status, REGRESSION_CANDIDATE_STATUSES, "status")
        self.provenance = _require_dict(self.provenance, "provenance")

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "record_version": self.record_version,
            "candidate_id": self.candidate_id,
            "source_feedback_id": self.source_feedback_id,
            "input_text": self.input_text,
            "expected_behavior_summary": self.expected_behavior_summary,
            "failure_type": self.failure_type,
            "should_become_test": self.should_become_test,
            "test_file_suggestion": self.test_file_suggestion,
            "owner_confirmed": self.owner_confirmed,
            "status": self.status,
            "provenance": dict(self.provenance),
        }


@dataclass
class TrainingCandidate:
    schema_version: str
    record_version: int
    candidate_id: str
    source_feedback_id: str
    input_text: str
    target_interpretation: str
    target_response_policy: str
    source_quality: str
    owner_confirmed: bool
    status: str
    provenance: dict

    def __post_init__(self):
        self.schema_version = _require_text(self.schema_version, "schema_version")
        if self.schema_version != TRAINING_CANDIDATE_SCHEMA_VERSION:
            raise ValueError("unsupported_training_candidate_schema_version")
        if not isinstance(self.record_version, int) or self.record_version < 1:
            raise ValueError("invalid_record_version")
        self.candidate_id = _require_text(self.candidate_id, "candidate_id")
        self.source_feedback_id = _require_text(self.source_feedback_id, "source_feedback_id")
        self.input_text = _require_text(self.input_text, "input_text")
        self.target_interpretation = _require_text(
            self.target_interpretation,
            "target_interpretation",
        )
        self.target_response_policy = _require_text(
            self.target_response_policy,
            "target_response_policy",
        )
        self.source_quality = _require_text(self.source_quality, "source_quality")
        _require_bool(self.owner_confirmed, "owner_confirmed")
        _validate_choice(self.status, TRAINING_CANDIDATE_STATUSES, "status")
        self.provenance = _require_dict(self.provenance, "provenance")

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "record_version": self.record_version,
            "candidate_id": self.candidate_id,
            "source_feedback_id": self.source_feedback_id,
            "input_text": self.input_text,
            "target_interpretation": self.target_interpretation,
            "target_response_policy": self.target_response_policy,
            "source_quality": self.source_quality,
            "owner_confirmed": self.owner_confirmed,
            "status": self.status,
            "provenance": dict(self.provenance),
        }


@dataclass
class FeedbackLearnerResult:
    feedback: FeedbackRecord
    semantic_lesson: dict | None = None
    superseded_lesson_id: str | None = None
    regression_candidate: RegressionCandidate | None = None
    training_candidate: TrainingCandidate | None = None
    auto_test_file_created: bool = False

    def to_dict(self) -> dict:
        return {
            "feedback": self.feedback.to_dict(),
            "semantic_lesson": self.semantic_lesson,
            "superseded_lesson_id": self.superseded_lesson_id,
            "regression_candidate": (
                self.regression_candidate.to_dict()
                if self.regression_candidate is not None
                else None
            ),
            "training_candidate": (
                self.training_candidate.to_dict()
                if self.training_candidate is not None
                else None
            ),
            "auto_test_file_created": self.auto_test_file_created,
        }


@dataclass
class LessonMatch:
    schema_version: str
    lesson_id: str
    score: float
    confidence: float
    match_reason: str
    exact_match_used: bool
    semantic_match_used: bool
    lesson_summary: str
    provenance: dict

    def __post_init__(self):
        self.schema_version = _require_text(self.schema_version, "schema_version")
        if self.schema_version != LESSON_MATCH_SCHEMA_VERSION:
            raise ValueError("unsupported_lesson_match_schema_version")
        self.lesson_id = _require_text(self.lesson_id, "lesson_id")
        self.score = _require_float(self.score, "score")
        self.confidence = _require_float(self.confidence, "confidence")
        self.match_reason = _require_text(self.match_reason, "match_reason")
        _require_bool(self.exact_match_used, "exact_match_used")
        _require_bool(self.semantic_match_used, "semantic_match_used")
        self.lesson_summary = _require_text(self.lesson_summary, "lesson_summary")
        self.provenance = _require_dict(self.provenance, "provenance")

    @property
    def match_strength(self) -> str:
        if self.score >= 0.78:
            return "strong"
        if self.score >= 0.55:
            return "weak"
        return "none"

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "lesson_id": self.lesson_id,
            "score": self.score,
            "confidence": self.confidence,
            "match_reason": self.match_reason,
            "exact_match_used": self.exact_match_used,
            "semantic_match_used": self.semantic_match_used,
            "lesson_summary": self.lesson_summary,
            "provenance": dict(self.provenance),
            "match_strength": self.match_strength,
        }
