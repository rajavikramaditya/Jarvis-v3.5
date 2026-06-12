# =========================================================
# FILE: core/contracts/v4/training_data.py
# JARVIS v4 - TRAINING DATA CONTRACTS (Learning Brain L13)
# =========================================================
#
# CONTRACT:
# - Dataset records for future training/evaluation only; not runtime truth
# - Training plan metadata is data-only; no executable training
# =========================================================

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

from core.contracts.v4.learning import (
    _now,
    _optional_text,
    _require_bool,
    _require_dict,
    _require_list,
    _require_text,
    _validate_choice,
)

DATASET_RECORD_SCHEMA_VERSION = "1.0"
TRAINING_DATASET_BUNDLE_SCHEMA_VERSION = "1.0"
DATASET_VALIDATION_SCHEMA_VERSION = "1.0"
TRAINING_PLAN_SCHEMA_VERSION = "1.0"

DATASET_SPLITS = frozenset({"train", "dev", "eval", "holdout"})

DATASET_SOURCE_TYPES = frozenset(
    {
        "semantic_lesson",
        "training_candidate",
        "provider_teacher",
        "feedback_record",
    }
)

VERIFICATION_STATUSES = frozenset(
    {
        "owner_confirmed",
        "teacher_labeled",
        "pending_review",
        "excluded",
        "rejected",
    }
)

TRAINING_METHOD_CANDIDATES = frozenset(
    {"none", "lora", "qlora", "classifier", "adapter"}
)

TRAINING_PLAN_STATUSES = frozenset(
    {"draft", "blocked", "approved_for_experiment", "rejected"}
)

MODEL_EVALUATION_SCHEMA_VERSION = "1.0"
MODEL_EVALUATION_STATUSES = frozenset({"draft", "blocked", "approved", "failed"})


def _new_id() -> str:
    return str(uuid4())


@dataclass
class DatasetRecord:
    schema_version: str
    record_version: int
    record_id: str
    created_at: str
    source_type: str
    source_id: str
    input_text: str
    context_summary: str
    expected_intent: str
    expected_meaning_summary: str
    expected_policy_decision: str
    expected_response_mode: str
    risk_label: str
    owner_confirmed: bool
    teacher_labeled: bool
    verification_status: str
    provenance: dict
    split: str
    excluded_reason: str | None = None

    def __post_init__(self):
        self.schema_version = _require_text(self.schema_version, "schema_version")
        if self.schema_version != DATASET_RECORD_SCHEMA_VERSION:
            raise ValueError("unsupported_dataset_record_schema_version")
        if not isinstance(self.record_version, int) or self.record_version < 1:
            raise ValueError("invalid_record_version")
        self.record_id = _require_text(self.record_id, "record_id")
        self.created_at = _require_text(self.created_at, "created_at")
        _validate_choice(self.source_type, DATASET_SOURCE_TYPES, "source_type")
        self.source_id = _require_text(self.source_id, "source_id")
        self.input_text = _require_text(self.input_text, "input_text")
        self.context_summary = _require_text(self.context_summary, "context_summary")
        self.expected_intent = _require_text(self.expected_intent, "expected_intent")
        self.expected_meaning_summary = _require_text(
            self.expected_meaning_summary,
            "expected_meaning_summary",
        )
        self.expected_policy_decision = _require_text(
            self.expected_policy_decision,
            "expected_policy_decision",
        )
        self.expected_response_mode = _require_text(
            self.expected_response_mode,
            "expected_response_mode",
        )
        self.risk_label = _require_text(self.risk_label, "risk_label")
        _require_bool(self.owner_confirmed, "owner_confirmed")
        _require_bool(self.teacher_labeled, "teacher_labeled")
        _validate_choice(self.verification_status, VERIFICATION_STATUSES, "verification_status")
        self.excluded_reason = _optional_text(self.excluded_reason)
        self.provenance = _require_dict(self.provenance, "provenance")
        _validate_choice(self.split, DATASET_SPLITS, "split")
        if self.teacher_labeled and self.owner_confirmed:
            raise ValueError("teacher_labeled_must_not_be_owner_confirmed")
        if self.source_type == "provider_teacher" and self.owner_confirmed:
            raise ValueError("provider_teacher_record_must_not_be_owner_confirmed")

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "record_version": self.record_version,
            "record_id": self.record_id,
            "created_at": self.created_at,
            "source_type": self.source_type,
            "source_id": self.source_id,
            "input_text": self.input_text,
            "context_summary": self.context_summary,
            "expected_intent": self.expected_intent,
            "expected_meaning_summary": self.expected_meaning_summary,
            "expected_policy_decision": self.expected_policy_decision,
            "expected_response_mode": self.expected_response_mode,
            "risk_label": self.risk_label,
            "owner_confirmed": self.owner_confirmed,
            "teacher_labeled": self.teacher_labeled,
            "verification_status": self.verification_status,
            "excluded_reason": self.excluded_reason,
            "provenance": dict(self.provenance),
            "split": self.split,
        }

    @classmethod
    def from_dict(cls, payload: dict) -> DatasetRecord:
        if not isinstance(payload, dict):
            raise ValueError("dataset_record_payload_must_be_dict")
        return cls(
            schema_version=payload.get("schema_version", DATASET_RECORD_SCHEMA_VERSION),
            record_version=int(payload.get("record_version", 1)),
            record_id=payload.get("record_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            source_type=payload.get("source_type", "semantic_lesson"),
            source_id=payload.get("source_id", ""),
            input_text=payload.get("input_text", ""),
            context_summary=payload.get("context_summary", ""),
            expected_intent=payload.get("expected_intent", "uncertain"),
            expected_meaning_summary=payload.get("expected_meaning_summary", ""),
            expected_policy_decision=payload.get("expected_policy_decision", "deferred"),
            expected_response_mode=payload.get("expected_response_mode", "answer"),
            risk_label=payload.get("risk_label", "read"),
            owner_confirmed=bool(payload.get("owner_confirmed", False)),
            teacher_labeled=bool(payload.get("teacher_labeled", False)),
            verification_status=payload.get("verification_status", "pending_review"),
            excluded_reason=payload.get("excluded_reason"),
            provenance=payload.get("provenance", {}),
            split=payload.get("split", "train"),
        )


@dataclass
class TrainingDatasetBundle:
    schema_version: str
    dataset_version: str
    created_at: str
    records: list[DatasetRecord]
    split_counts: dict[str, int]
    excluded_count: int
    limitations: tuple[str, ...]
    provenance: dict
    excluded_records: list[DatasetRecord] = field(default_factory=list)

    def __post_init__(self):
        self.schema_version = _require_text(self.schema_version, "schema_version")
        if self.schema_version != TRAINING_DATASET_BUNDLE_SCHEMA_VERSION:
            raise ValueError("unsupported_training_dataset_bundle_schema_version")
        self.dataset_version = _require_text(self.dataset_version, "dataset_version")
        self.created_at = _require_text(self.created_at, "created_at")
        if not isinstance(self.records, list):
            raise ValueError("records_must_be_list")
        self.records = list(self.records)
        if not isinstance(self.split_counts, dict):
            raise ValueError("split_counts_must_be_dict")
        self.split_counts = dict(self.split_counts)
        if not isinstance(self.excluded_count, int) or self.excluded_count < 0:
            raise ValueError("invalid_excluded_count")
        if not isinstance(self.limitations, tuple):
            raise ValueError("limitations_must_be_tuple")
        self.provenance = _require_dict(self.provenance, "provenance")
        if not isinstance(self.excluded_records, list):
            raise ValueError("excluded_records_must_be_list")
        self.excluded_records = list(self.excluded_records)

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "dataset_version": self.dataset_version,
            "created_at": self.created_at,
            "records": [record.to_dict() for record in self.records],
            "excluded_records": [record.to_dict() for record in self.excluded_records],
            "split_counts": dict(self.split_counts),
            "excluded_count": self.excluded_count,
            "limitations": list(self.limitations),
            "provenance": dict(self.provenance),
        }


@dataclass
class DatasetValidationReport:
    schema_version: str
    dataset_version: str
    valid: bool
    errors: list[str]
    warnings: list[str]
    included_count: int
    excluded_count: int
    split_counts: dict[str, int]
    provenance: dict

    def __post_init__(self):
        self.schema_version = _require_text(self.schema_version, "schema_version")
        if self.schema_version != DATASET_VALIDATION_SCHEMA_VERSION:
            raise ValueError("unsupported_dataset_validation_schema_version")
        self.dataset_version = _require_text(self.dataset_version, "dataset_version")
        _require_bool(self.valid, "valid")
        self.errors = _require_list(self.errors, "errors")
        self.warnings = _require_list(self.warnings, "warnings")
        if not isinstance(self.included_count, int) or self.included_count < 0:
            raise ValueError("invalid_included_count")
        if not isinstance(self.excluded_count, int) or self.excluded_count < 0:
            raise ValueError("invalid_excluded_count")
        if not isinstance(self.split_counts, dict):
            raise ValueError("split_counts_must_be_dict")
        self.split_counts = dict(self.split_counts)
        self.provenance = _require_dict(self.provenance, "provenance")

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "dataset_version": self.dataset_version,
            "valid": self.valid,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
            "included_count": self.included_count,
            "excluded_count": self.excluded_count,
            "split_counts": dict(self.split_counts),
            "provenance": dict(self.provenance),
        }


@dataclass
class TrainingPlanMetadata:
    schema_version: str
    record_version: int
    training_plan_id: str
    training_method_candidate: str
    dataset_version: str
    eval_split_reference: str
    minimum_eval_threshold: float
    owner_approval_required: bool
    status: str
    provenance: dict
    base_model_reference: str | None = None
    model_registry_record: dict | None = None
    rollback_plan_reference: str | None = None

    def __post_init__(self):
        self.schema_version = _require_text(self.schema_version, "schema_version")
        if self.schema_version != TRAINING_PLAN_SCHEMA_VERSION:
            raise ValueError("unsupported_training_plan_schema_version")
        if not isinstance(self.record_version, int) or self.record_version < 1:
            raise ValueError("invalid_record_version")
        self.training_plan_id = _require_text(self.training_plan_id, "training_plan_id")
        _validate_choice(
            self.training_method_candidate,
            TRAINING_METHOD_CANDIDATES,
            "training_method_candidate",
        )
        self.base_model_reference = _optional_text(self.base_model_reference)
        self.dataset_version = _require_text(self.dataset_version, "dataset_version")
        self.eval_split_reference = _require_text(self.eval_split_reference, "eval_split_reference")
        if not isinstance(self.minimum_eval_threshold, (int, float)):
            raise ValueError("minimum_eval_threshold_must_be_number")
        threshold = float(self.minimum_eval_threshold)
        if threshold < 0.0 or threshold > 1.0:
            raise ValueError("invalid_minimum_eval_threshold")
        self.minimum_eval_threshold = threshold
        if self.model_registry_record is not None and not isinstance(
            self.model_registry_record,
            dict,
        ):
            raise ValueError("model_registry_record_must_be_dict")
        self.rollback_plan_reference = _optional_text(self.rollback_plan_reference)
        if self.owner_approval_required is not True:
            raise ValueError("training_plan_owner_approval_required_must_be_true")
        _validate_choice(self.status, TRAINING_PLAN_STATUSES, "status")
        self.provenance = _require_dict(self.provenance, "provenance")

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "record_version": self.record_version,
            "training_plan_id": self.training_plan_id,
            "training_method_candidate": self.training_method_candidate,
            "base_model_reference": self.base_model_reference,
            "dataset_version": self.dataset_version,
            "eval_split_reference": self.eval_split_reference,
            "minimum_eval_threshold": self.minimum_eval_threshold,
            "model_registry_record": self.model_registry_record,
            "rollback_plan_reference": self.rollback_plan_reference,
            "owner_approval_required": self.owner_approval_required,
            "status": self.status,
            "provenance": dict(self.provenance),
        }


@dataclass
class ModelEvaluationReference:
    schema_version: str
    record_version: int
    evaluation_id: str
    dataset_version: str
    eval_split_reference: str
    holdout_reference: str
    baseline_comparison_summary: str
    minimum_threshold: float
    passed: bool
    owner_approval_required: bool
    status: str
    provenance: dict
    observed_score: float | None = None
    rollback_reference: str | None = None

    def __post_init__(self):
        self.schema_version = _require_text(self.schema_version, "schema_version")
        if self.schema_version != MODEL_EVALUATION_SCHEMA_VERSION:
            raise ValueError("unsupported_model_evaluation_schema_version")
        if not isinstance(self.record_version, int) or self.record_version < 1:
            raise ValueError("invalid_record_version")
        self.evaluation_id = _require_text(self.evaluation_id, "evaluation_id")
        self.dataset_version = _require_text(self.dataset_version, "dataset_version")
        self.eval_split_reference = _require_text(
            self.eval_split_reference,
            "eval_split_reference",
        )
        self.holdout_reference = _require_text(self.holdout_reference, "holdout_reference")
        self.baseline_comparison_summary = _require_text(
            self.baseline_comparison_summary,
            "baseline_comparison_summary",
        )
        if not isinstance(self.minimum_threshold, (int, float)):
            raise ValueError("minimum_threshold_must_be_number")
        threshold = float(self.minimum_threshold)
        if threshold < 0.0 or threshold > 1.0:
            raise ValueError("invalid_minimum_threshold")
        self.minimum_threshold = threshold
        if self.observed_score is not None:
            score = float(self.observed_score)
            if score < 0.0 or score > 1.0:
                raise ValueError("invalid_observed_score")
            self.observed_score = score
        _require_bool(self.passed, "passed")
        if self.owner_approval_required is not True:
            raise ValueError("model_evaluation_owner_approval_required_must_be_true")
        _validate_choice(self.status, MODEL_EVALUATION_STATUSES, "status")
        self.rollback_reference = _optional_text(self.rollback_reference)
        self.provenance = _require_dict(self.provenance, "provenance")

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "record_version": self.record_version,
            "evaluation_id": self.evaluation_id,
            "dataset_version": self.dataset_version,
            "eval_split_reference": self.eval_split_reference,
            "holdout_reference": self.holdout_reference,
            "baseline_comparison_summary": self.baseline_comparison_summary,
            "minimum_threshold": self.minimum_threshold,
            "observed_score": self.observed_score,
            "passed": self.passed,
            "rollback_reference": self.rollback_reference,
            "owner_approval_required": self.owner_approval_required,
            "status": self.status,
            "provenance": dict(self.provenance),
        }

    @classmethod
    def from_dict(cls, payload: dict) -> ModelEvaluationReference:
        if not isinstance(payload, dict):
            raise ValueError("model_evaluation_payload_must_be_dict")
        return cls(
            schema_version=payload.get("schema_version", MODEL_EVALUATION_SCHEMA_VERSION),
            record_version=int(payload.get("record_version", 1)),
            evaluation_id=payload.get("evaluation_id", _new_id()),
            dataset_version=payload.get("dataset_version", ""),
            eval_split_reference=payload.get("eval_split_reference", "eval"),
            holdout_reference=payload.get("holdout_reference", "holdout"),
            baseline_comparison_summary=payload.get("baseline_comparison_summary", ""),
            minimum_threshold=float(payload.get("minimum_threshold", 0.0)),
            observed_score=payload.get("observed_score"),
            passed=bool(payload.get("passed", False)),
            rollback_reference=payload.get("rollback_reference"),
            owner_approval_required=bool(payload.get("owner_approval_required", True)),
            status=payload.get("status", "draft"),
            provenance=payload.get("provenance", {}),
        )
