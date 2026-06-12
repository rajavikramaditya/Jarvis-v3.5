# =========================================================
# FILE: core/services/v4/training_dataset_exporter.py
# JARVIS v4 - TRAINING DATASET EXPORTER (Learning Brain L13)
# =========================================================
#
# CONTRACT:
# - Export verified lessons, feedback/training candidates, provider labels to dataset records
# - Dataset preparation only; no model training, no production routing
# - No file writing unless output path is constructor-injected or explicitly passed
# - No provider/network calls
# =========================================================

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from core.contracts.v4.learning import SemanticLesson, TrainingCandidate
from core.contracts.v4.provider import ProviderTeacherResult
from core.contracts.v4.training_data import (
    DATASET_RECORD_SCHEMA_VERSION,
    DATASET_SPLITS,
    DATASET_VALIDATION_SCHEMA_VERSION,
    TRAINING_DATASET_BUNDLE_SCHEMA_VERSION,
    TRAINING_PLAN_SCHEMA_VERSION,
    DatasetRecord,
    DatasetValidationReport,
    TrainingDatasetBundle,
    TrainingPlanMetadata,
    _new_id,
    _now,
)
from core.services.v4.feedback_learner import FeedbackLearner, UNSAFE_FEEDBACK_TYPES
from core.services.v4.provider_teacher import provider_teacher_export_metadata
from core.services.v4.semantic_lesson_store import SemanticLessonStore

SERVICE_NAME = "v4_training_dataset_exporter"

UNSAFE_EXCLUDED_FEEDBACK_TYPES = frozenset(UNSAFE_FEEDBACK_TYPES) | frozenset(
    {
        "unsupported_factual_answer",
        "wrong_status_claim",
        "wrong_capability_claim",
    }
)

HIGH_RISK_POLICY_DECISION = "blocked"


class TrainingDatasetExporter:
    SERVICE_NAME = SERVICE_NAME

    def __init__(
        self,
        *,
        lesson_store: SemanticLessonStore | None = None,
        feedback_learner: FeedbackLearner | None = None,
        output_path: str | Path | None = None,
    ):
        self.lesson_store = lesson_store or SemanticLessonStore()
        self.feedback_learner = feedback_learner or FeedbackLearner(
            lesson_store=self.lesson_store,
        )
        self.output_path = Path(output_path) if output_path is not None else None

    def export(
        self,
        *,
        provider_teacher_results: list[ProviderTeacherResult | dict] | None = None,
        dataset_version: str | None = None,
    ) -> TrainingDatasetBundle:
        version = dataset_version or f"dataset-{_now()[:10]}"
        included: list[DatasetRecord] = []
        excluded: list[DatasetRecord] = []

        for lesson in self.lesson_store.list_exportable_owner_confirmed_lessons():
            included.append(record_from_semantic_lesson(lesson))

        for lesson in self.lesson_store.list_non_exportable_lessons():
            excluded.append(excluded_record_from_lesson(lesson))

        for candidate in self.feedback_learner.list_training_candidates():
            feedback = self.feedback_learner.get_feedback(candidate.source_feedback_id)
            if feedback is None:
                continue
            record, is_excluded = record_from_training_candidate(candidate, feedback)
            if is_excluded:
                excluded.append(record)
            else:
                included.append(record)

        if provider_teacher_results:
            for item in provider_teacher_results:
                result = _coerce_teacher_result(item)
                if result is None:
                    continue
                record, is_excluded = record_from_provider_teacher(result)
                if is_excluded:
                    excluded.append(record)
                else:
                    included.append(record)

        split_counts = _count_splits(included)
        limitations = (
            "Dataset records are training/eval candidates only; not runtime truth.",
            "No model training or production routing occurs in L13.",
            "Provider-labeled records are teacher_labeled and not owner-confirmed.",
        )
        return TrainingDatasetBundle(
            schema_version=TRAINING_DATASET_BUNDLE_SCHEMA_VERSION,
            dataset_version=version,
            created_at=_now(),
            records=included,
            excluded_records=excluded,
            split_counts=split_counts,
            excluded_count=len(excluded),
            limitations=limitations,
            provenance={
                "source": SERVICE_NAME,
                "included_sources": _source_type_counts(included),
                "excluded_sources": _source_type_counts(excluded),
            },
        )

    def validate(self, bundle: TrainingDatasetBundle) -> DatasetValidationReport:
        errors: list[str] = []
        warnings: list[str] = []

        for index, record in enumerate(bundle.records):
            prefix = f"record[{index}]"
            if record.schema_version != DATASET_RECORD_SCHEMA_VERSION:
                errors.append(f"{prefix}: unsupported schema_version")
            for field_name in (
                "record_id",
                "source_id",
                "input_text",
                "expected_meaning_summary",
            ):
                if not getattr(record, field_name, "").strip():
                    errors.append(f"{prefix}: missing_{field_name}")
            if record.teacher_labeled and record.owner_confirmed:
                errors.append(f"{prefix}: teacher_labeled_with_owner_confirmed")
            if record.split not in DATASET_SPLITS:
                errors.append(f"{prefix}: invalid_split")

        for index, record in enumerate(bundle.excluded_records):
            if record.verification_status not in {"excluded", "rejected"}:
                warnings.append(
                    f"excluded_record[{index}]: verification_status={record.verification_status}"
                )
            if not record.excluded_reason:
                warnings.append(f"excluded_record[{index}]: missing_excluded_reason")

        split_counts = _count_splits(bundle.records)
        if bundle.records and split_counts.get("eval", 0) == 0:
            warnings.append("eval_split_empty_for_included_records")
        if split_counts != bundle.split_counts:
            errors.append("split_counts_mismatch_with_records")

        if bundle.excluded_count != len(bundle.excluded_records):
            errors.append("excluded_count_mismatch")

        return DatasetValidationReport(
            schema_version=DATASET_VALIDATION_SCHEMA_VERSION,
            dataset_version=bundle.dataset_version,
            valid=not errors,
            errors=errors,
            warnings=warnings,
            included_count=len(bundle.records),
            excluded_count=len(bundle.excluded_records),
            split_counts=split_counts,
            provenance={"source": SERVICE_NAME, "validated_at": _now()},
        )

    def create_draft_training_plan(
        self,
        bundle: TrainingDatasetBundle,
        *,
        training_method_candidate: str = "none",
    ) -> TrainingPlanMetadata:
        return TrainingPlanMetadata(
            schema_version=TRAINING_PLAN_SCHEMA_VERSION,
            record_version=1,
            training_plan_id=_new_id(),
            training_method_candidate=training_method_candidate,
            base_model_reference=None,
            dataset_version=bundle.dataset_version,
            eval_split_reference="eval",
            minimum_eval_threshold=0.0,
            model_registry_record=None,
            rollback_plan_reference=None,
            owner_approval_required=True,
            status="draft",
            provenance={
                "source": SERVICE_NAME,
                "note": "Data-only plan metadata; no executable training in L13.",
                "training_invoked": False,
            },
        )

    def write_bundle(
        self,
        bundle: TrainingDatasetBundle,
        *,
        output_path: str | Path | None = None,
    ) -> Path | None:
        path = Path(output_path) if output_path is not None else self.output_path
        if path is None:
            return None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(bundle.to_dict(), ensure_ascii=True, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        return path


def assign_deterministic_split(record_id: str) -> str:
    digest = hashlib.sha256(record_id.encode("utf-8")).hexdigest()
    bucket = int(digest[:8], 16) % 100
    if bucket < 70:
        return "train"
    if bucket < 85:
        return "dev"
    if bucket < 95:
        return "eval"
    return "holdout"


def record_from_semantic_lesson(lesson: SemanticLesson) -> DatasetRecord:
    input_text = lesson.input_examples[0] if lesson.input_examples else lesson.meaning_summary
    return DatasetRecord(
        schema_version=DATASET_RECORD_SCHEMA_VERSION,
        record_version=1,
        record_id=_new_id(),
        created_at=lesson.created_at,
        source_type="semantic_lesson",
        source_id=lesson.lesson_id,
        input_text=input_text,
        context_summary=f"source_type={lesson.source_type}; goal_type={lesson.goal_type}",
        expected_intent=lesson.intent_label,
        expected_meaning_summary=lesson.meaning_summary,
        expected_policy_decision="allowed" if lesson.risk_hint == "read" else "needs_approval",
        expected_response_mode=lesson.response_policy_hint or "answer",
        risk_label=lesson.risk_hint,
        owner_confirmed=True,
        teacher_labeled=False,
        verification_status="owner_confirmed",
        provenance={
            "source": SERVICE_NAME,
            "lesson_status": lesson.status,
            **dict(lesson.provenance),
        },
        split=assign_deterministic_split(lesson.lesson_id),
    )


def excluded_record_from_lesson(lesson: SemanticLesson) -> DatasetRecord:
    reason = f"lesson_status={lesson.status}"
    if not lesson.owner_confirmed:
        reason = "lesson_not_owner_confirmed"
    elif lesson.status != "active":
        reason = f"lesson_status={lesson.status}"
    input_text = lesson.input_examples[0] if lesson.input_examples else lesson.meaning_summary
    return DatasetRecord(
        schema_version=DATASET_RECORD_SCHEMA_VERSION,
        record_version=1,
        record_id=_new_id(),
        created_at=lesson.created_at,
        source_type="semantic_lesson",
        source_id=lesson.lesson_id,
        input_text=input_text,
        context_summary=f"excluded lesson source_type={lesson.source_type}",
        expected_intent=lesson.intent_label,
        expected_meaning_summary=lesson.meaning_summary,
        expected_policy_decision="deferred",
        expected_response_mode="answer",
        risk_label=lesson.risk_hint,
        owner_confirmed=bool(lesson.owner_confirmed),
        teacher_labeled=False,
        verification_status="excluded",
        excluded_reason=reason,
        provenance={
            "source": SERVICE_NAME,
            "lesson_status": lesson.status,
            **dict(lesson.provenance),
        },
        split="holdout",
    )


def record_from_training_candidate(
    candidate: TrainingCandidate,
    feedback,
) -> tuple[DatasetRecord, bool]:
    feedback_type = feedback.feedback_type
    is_excluded = False
    excluded_reason = None
    if feedback_type in UNSAFE_EXCLUDED_FEEDBACK_TYPES:
        is_excluded = True
        excluded_reason = f"unsafe_feedback_type={feedback_type}"
    elif feedback.status in {"rejected", "superseded"} or candidate.status == "rejected":
        is_excluded = True
        excluded_reason = (
            f"feedback_status={feedback.status}"
            if feedback.status in {"rejected", "superseded"}
            else "training_candidate_rejected"
        )
    elif (
        not candidate.owner_confirmed
        or not feedback.owner_confirmed
        or candidate.status != "accepted"
    ):
        is_excluded = True
        excluded_reason = "unconfirmed_or_pending_feedback"

    verification = "excluded" if is_excluded else "owner_confirmed"

    policy_decision = HIGH_RISK_POLICY_DECISION if feedback_type in UNSAFE_EXCLUDED_FEEDBACK_TYPES else "allowed"

    record = DatasetRecord(
        schema_version=DATASET_RECORD_SCHEMA_VERSION,
        record_version=1,
        record_id=_new_id(),
        created_at=feedback.created_at,
        source_type="training_candidate",
        source_id=candidate.candidate_id,
        input_text=candidate.input_text,
        context_summary=(
            f"feedback_id={candidate.source_feedback_id}; "
            f"feedback_type={feedback_type}; source_quality={candidate.source_quality}"
        ),
        expected_intent=candidate.target_interpretation,
        expected_meaning_summary=candidate.target_response_policy,
        expected_policy_decision=policy_decision,
        expected_response_mode="answer",
        risk_label=feedback.risk_hint,
        owner_confirmed=bool(candidate.owner_confirmed and feedback.owner_confirmed),
        teacher_labeled=False,
        verification_status=verification,
        excluded_reason=excluded_reason,
        provenance={
            "source": SERVICE_NAME,
            "feedback_id": feedback.feedback_id,
            "feedback_type": feedback_type,
            **dict(candidate.provenance),
        },
        split=assign_deterministic_split(candidate.candidate_id),
    )
    return record, is_excluded


def record_from_provider_teacher(
    result: ProviderTeacherResult,
) -> tuple[DatasetRecord, bool]:
    metadata = provider_teacher_export_metadata(result)
    candidate = result.lesson_candidate or {}
    input_examples = candidate.get("input_examples") or [metadata.get("raw_input", "")]
    input_text = input_examples[0] if input_examples else result.meaning_summary
    is_excluded = metadata.get("exclude_from_training", False)
    excluded_reason = metadata.get("excluded_reason")
    record = DatasetRecord(
        schema_version=DATASET_RECORD_SCHEMA_VERSION,
        record_version=1,
        record_id=_new_id(),
        created_at=_now(),
        source_type="provider_teacher",
        source_id=metadata.get("source_id", result.provenance.get("request_id", _new_id())),
        input_text=str(input_text),
        context_summary=f"provider={result.provider_name}; confidence={result.confidence}",
        expected_intent=result.intent,
        expected_meaning_summary=result.meaning_summary,
        expected_policy_decision="degraded",
        expected_response_mode=result.suggested_response_type,
        risk_label=result.risk,
        owner_confirmed=False,
        teacher_labeled=True,
        verification_status="excluded" if is_excluded else "teacher_labeled",
        excluded_reason=excluded_reason,
        provenance={
            "source": SERVICE_NAME,
            **metadata,
            **dict(result.provenance),
        },
        split=assign_deterministic_split(metadata.get("source_id", result.intent)),
    )
    return record, is_excluded


def _coerce_teacher_result(item: ProviderTeacherResult | dict) -> ProviderTeacherResult | None:
    if isinstance(item, ProviderTeacherResult):
        return item
    if isinstance(item, dict):
        try:
            return ProviderTeacherResult.from_dict(item)
        except ValueError:
            return None
    return None


def _count_splits(records: list[DatasetRecord]) -> dict[str, int]:
    counts = {split: 0 for split in sorted(DATASET_SPLITS)}
    for record in records:
        counts[record.split] = counts.get(record.split, 0) + 1
    return counts


def _source_type_counts(records: list[DatasetRecord]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for record in records:
        counts[record.source_type] = counts.get(record.source_type, 0) + 1
    return counts


def build_training_dataset_explanation_payload(raw_goal: str) -> dict:
    """Build read-only L13 dataset-prep explanation from exporter + PROJECT_STATUS."""
    from core.services.v4.status_aggregator import (
        classify_training_dataset_query_focus,
        default_project_status_path,
        explain_next_checkpoint_why,
        load_project_status_snapshot,
    )

    text = " ".join((raw_goal or "").strip().lower().split())
    snapshot = load_project_status_snapshot()
    status_path = snapshot.get("source_path") or str(default_project_status_path())
    focus = classify_training_dataset_query_focus(raw_goal)
    next_checkpoint = snapshot.get("next_allowed_checkpoint", "unknown")
    current_id = snapshot.get("current_checkpoint_id", "unknown")
    current_status = snapshot.get("current_checkpoint_status", "unknown")

    exporter = TrainingDatasetExporter()
    bundle = exporter.export(dataset_version="explanation-preview")
    plan = exporter.create_draft_training_plan(bundle)
    validation = exporter.validate(bundle)

    why_line, why_sources = explain_next_checkpoint_why()
    excluded_examples = [
        {
            "source_type": record.source_type,
            "verification_status": record.verification_status,
            "excluded_reason": record.excluded_reason,
        }
        for record in bundle.excluded_records[:3]
    ]

    return {
        "schema_version": TRAINING_DATASET_BUNDLE_SCHEMA_VERSION,
        "focus": focus,
        "current_checkpoint": current_id,
        "current_checkpoint_status": current_status,
        "next_allowed_checkpoint": next_checkpoint,
        "status_source": status_path,
        "model_training_started": False,
        "training_invoked": False,
        "local_model_adapter_started": False,
        "provider_label_rule": {
            "teacher_labeled": True,
            "owner_confirmed": False,
        },
        "unsafe_sample_handling": "excluded_or_flagged",
        "bundle_summary": {
            "included_count": len(bundle.records),
            "excluded_count": bundle.excluded_count,
            "split_counts": dict(bundle.split_counts),
            "validation_valid": validation.valid,
        },
        "training_plan": plan.to_dict(),
        "limitations": list(bundle.limitations),
        "excluded_examples": excluded_examples,
        "next_checkpoint_why": why_line,
        "next_checkpoint_sources": list(why_sources),
        "query_text": text,
        "provenance": {
            "source": SERVICE_NAME,
            "route": "training_dataset_explanation_query",
            "status_source": status_path,
            "dataset_records_are_runtime_truth": False,
        },
    }
