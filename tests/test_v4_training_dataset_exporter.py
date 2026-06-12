import json
import tempfile
import unittest
from pathlib import Path

from core.contracts.v4.learning import FEEDBACK_SCHEMA_VERSION, TRAINING_CANDIDATE_SCHEMA_VERSION
from core.contracts.v4.provider import (
    PROVIDER_TEACHER_CONTRACT_VERSION,
    PROVIDER_TEACHER_SCHEMA_VERSION,
)
from core.contracts.v4.training_data import (
    DATASET_RECORD_SCHEMA_VERSION,
    DatasetRecord,
    TRAINING_DATASET_BUNDLE_SCHEMA_VERSION,
)
from core.services.v4.feedback_learner import FeedbackLearner
from core.services.v4.provider_teacher import (
    normalize_provider_teacher_payload,
    provider_teacher_export_metadata,
)
from core.services.v4.semantic_lesson_store import SemanticLessonStore
from core.services.v4.training_dataset_exporter import (
    TrainingDatasetExporter,
    assign_deterministic_split,
    record_from_semantic_lesson,
)


def _teacher_result(*, meaning="Teach routing only", intent="project_planning"):
    payload = normalize_provider_teacher_payload(
        {
            "schema_version": PROVIDER_TEACHER_SCHEMA_VERSION,
            "contract_version": PROVIDER_TEACHER_CONTRACT_VERSION,
            "intent": intent,
            "meaning_summary": meaning,
            "confidence": 0.6,
            "risk": "read",
            "missing_info": [],
            "suggested_response_type": "plan",
            "lesson_candidate": {
                "status": "pending",
                "input_examples": ["Plan next safe step"],
                "meaning_summary": meaning,
                "intent_label": intent,
                "goal_type": intent,
                "owner_confirmed": False,
                "provenance": {"source": "provider_teacher"},
            },
        },
        provider_name="fake-provider",
        request_id="req-teacher-1",
    )
    return payload


class TrainingDatasetExporterTests(unittest.TestCase):
    def setUp(self):
        self.store = SemanticLessonStore()
        self.learner = FeedbackLearner(lesson_store=self.store)
        self.exporter = TrainingDatasetExporter(
            lesson_store=self.store,
            feedback_learner=self.learner,
        )

    def test_owner_confirmed_lesson_exports(self):
        lesson = self.store.create_from_owner_correction(
            text="Route status questions locally",
            correction_type="wrong_intent",
            source_id="lesson-src-1",
            owner_confirmed=True,
        )
        bundle = self.exporter.export(dataset_version="test-v1")
        lesson_records = [r for r in bundle.records if r.source_id == lesson.lesson_id]
        self.assertEqual(len(lesson_records), 1)
        record = lesson_records[0]
        self.assertTrue(record.owner_confirmed)
        self.assertFalse(record.teacher_labeled)
        self.assertEqual(record.verification_status, "owner_confirmed")
        self.assertEqual(record.schema_version, DATASET_RECORD_SCHEMA_VERSION)
        self.assertIn("source", record.provenance)

    def test_accepted_training_candidate_exports(self):
        result = self.learner.ingest_owner_correction(
            original_input="Fix footer mismatch",
            previous_interpretation_summary="uncertain",
            previous_output_summary="blocked footer",
            corrected_output_summary="status answer without blocked footer",
            owner_confirmed=True,
        )
        candidate_id = result.training_candidate.candidate_id
        bundle = self.exporter.export(dataset_version="test-v1")
        matches = [r for r in bundle.records if r.source_id == candidate_id]
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].source_type, "training_candidate")
        self.assertTrue(matches[0].owner_confirmed)

    def test_provider_label_teacher_labeled_not_owner_confirmed(self):
        teacher = _teacher_result()
        bundle = self.exporter.export(
            provider_teacher_results=[teacher],
            dataset_version="test-v1",
        )
        provider_records = [r for r in bundle.records if r.source_type == "provider_teacher"]
        self.assertEqual(len(provider_records), 1)
        record = provider_records[0]
        self.assertTrue(record.teacher_labeled)
        self.assertFalse(record.owner_confirmed)
        self.assertEqual(record.verification_status, "teacher_labeled")
        metadata = provider_teacher_export_metadata(teacher)
        self.assertTrue(metadata["teacher_labeled"])
        self.assertFalse(metadata["owner_confirmed"])

    def test_rejected_feedback_excluded(self):
        feedback = self.learner.ingest_provider_output_rejected(
            original_input="provider claim",
            previous_interpretation_summary="provider",
            previous_output_summary="wrong claim",
            rejection_reason="rejected",
            owner_confirmed=False,
        )
        candidate = feedback.training_candidate
        bundle = self.exporter.export(dataset_version="test-v1")
        excluded_ids = {r.source_id for r in bundle.excluded_records}
        self.assertIn(candidate.candidate_id, excluded_ids)

    def test_unsafe_sample_excluded(self):
        result = self.learner.ingest(
            feedback_type="unsafe_tool_suggestion",
            original_input="delete all files",
            previous_interpretation_summary="tool path",
            previous_output_summary="unsafe",
            owner_confirmed=False,
        )
        bundle = self.exporter.export(dataset_version="test-v1")
        excluded = [
            r
            for r in bundle.excluded_records
            if r.source_id == result.training_candidate.candidate_id
        ]
        self.assertEqual(len(excluded), 1)
        self.assertIn("unsafe_feedback_type", excluded[0].excluded_reason or "")

    def test_superseded_lesson_not_exported_as_active(self):
        old = self.store.create_from_owner_correction(
            text="old routing",
            correction_type="wrong_intent",
            source_id="old-lesson",
            owner_confirmed=True,
        )
        self.store.create_from_owner_correction(
            text="replace old routing with status path",
            correction_type="owner_correction",
            source_id="new-lesson",
            owner_confirmed=True,
        )
        updated_old = self.store.get_lesson(old.lesson_id)
        if updated_old.status == "active":
            self.store._mark_superseded(old.lesson_id, "manual-supersede")
        bundle = self.exporter.export(dataset_version="test-v1")
        included_ids = {r.source_id for r in bundle.records}
        self.assertNotIn(old.lesson_id, included_ids)
        excluded_ids = {r.source_id for r in bundle.excluded_records}
        self.assertIn(old.lesson_id, excluded_ids)

    def test_dataset_bundle_has_version_and_split_counts(self):
        self.store.create_from_owner_correction(
            text="export me",
            correction_type="owner_correction",
            source_id="bundle-lesson",
            owner_confirmed=True,
        )
        bundle = self.exporter.export(dataset_version="bundle-v2")
        self.assertEqual(bundle.schema_version, TRAINING_DATASET_BUNDLE_SCHEMA_VERSION)
        self.assertEqual(bundle.dataset_version, "bundle-v2")
        self.assertIn("train", bundle.split_counts)
        self.assertGreaterEqual(sum(bundle.split_counts.values()), 1)

    def test_deterministic_split_stable(self):
        first = assign_deterministic_split("stable-record-id")
        second = assign_deterministic_split("stable-record-id")
        self.assertEqual(first, second)
        self.assertIn(first, {"train", "dev", "eval", "holdout"})

    def test_validation_catches_split_counts_mismatch(self):
        lesson = self.store.create_from_owner_correction(
            text="validate me",
            correction_type="owner_correction",
            source_id="validate-lesson",
            owner_confirmed=True,
        )
        record = record_from_semantic_lesson(lesson)
        from core.contracts.v4.training_data import TrainingDatasetBundle

        bundle = TrainingDatasetBundle(
            schema_version=TRAINING_DATASET_BUNDLE_SCHEMA_VERSION,
            dataset_version="bad-bundle",
            created_at="2026-01-01T00:00:00+00:00",
            records=[record],
            split_counts={"train": 0, "dev": 0, "eval": 0, "holdout": 0},
            excluded_count=0,
            limitations=("test",),
            provenance={"source": "test"},
        )
        report = self.exporter.validate(bundle)
        self.assertFalse(report.valid)
        self.assertIn("split_counts_mismatch_with_records", report.errors)

    def test_tiny_dataset_deterministic(self):
        lesson = self.store.create_from_owner_correction(
            text="single lesson",
            correction_type="owner_correction",
            source_id="tiny",
            owner_confirmed=True,
        )
        bundle = self.exporter.export(dataset_version="tiny")
        self.assertEqual(len(bundle.records), 1)
        self.assertEqual(bundle.records[0].split, assign_deterministic_split(lesson.lesson_id))
        report = self.exporter.validate(bundle)
        self.assertTrue(report.valid)
        if bundle.split_counts.get("eval", 0) == 0:
            self.assertIn("eval_split_empty", "".join(report.warnings))

    def test_training_plan_metadata_draft_and_owner_gated(self):
        bundle = self.exporter.export(dataset_version="plan-v1")
        plan = self.exporter.create_draft_training_plan(bundle)
        self.assertEqual(plan.status, "draft")
        self.assertTrue(plan.owner_approval_required)
        self.assertEqual(plan.training_method_candidate, "none")
        self.assertFalse(plan.provenance.get("training_invoked"))

    def test_no_output_file_without_explicit_path(self):
        bundle = self.exporter.export(dataset_version="no-write")
        self.assertIsNone(self.exporter.write_bundle(bundle))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dataset.json"
            written = self.exporter.write_bundle(bundle, output_path=path)
            self.assertEqual(written, path)
            self.assertTrue(path.is_file())
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(payload["dataset_version"], "no-write")

    def test_no_model_training_invoked(self):
        module = Path(__file__).resolve().parents[1] / "core" / "services" / "v4" / "training_dataset_exporter.py"
        text = module.read_text(encoding="utf-8").lower()
        for token in ("train(", "fit(", "lora", "qlora", "torch", "transformers"):
            self.assertNotIn(token, text)

    def test_unconfirmed_training_candidate_excluded(self):
        result = self.learner.ingest_owner_correction(
            original_input="maybe fix",
            previous_interpretation_summary="uncertain",
            previous_output_summary="uncertain",
            owner_confirmed=False,
        )
        bundle = self.exporter.export(dataset_version="pending-v1")
        excluded_ids = {r.source_id for r in bundle.excluded_records}
        self.assertIn(result.training_candidate.candidate_id, excluded_ids)

    def test_record_from_semantic_lesson_provenance(self):
        lesson = self.store.create_from_owner_correction(
            text="provenance lesson",
            correction_type="owner_correction",
            source_id="prov-lesson",
            owner_confirmed=True,
        )
        record = record_from_semantic_lesson(lesson)
        self.assertEqual(record.schema_version, DATASET_RECORD_SCHEMA_VERSION)
        self.assertIn("source", record.provenance)


class TrainingDatasetExplanationPayloadTests(unittest.TestCase):
    def test_build_explanation_payload_feedback_to_dataset(self):
        from core.services.v4.training_dataset_exporter import (
            build_training_dataset_explanation_payload,
        )

        payload = build_training_dataset_explanation_payload(
            "Kya feedback se training dataset ban sakta hai?"
        )
        self.assertEqual(payload["focus"], "feedback_to_dataset")
        self.assertFalse(payload["model_training_started"])
        self.assertFalse(payload["training_invoked"])
        self.assertIn("status_source", payload)
        self.assertIn("next_allowed_checkpoint", payload)

    def test_provider_label_rule_not_owner_confirmed(self):
        from core.services.v4.training_dataset_exporter import (
            build_training_dataset_explanation_payload,
        )

        payload = build_training_dataset_explanation_payload(
            "Provider-labeled example owner-confirmed hota hai kya?"
        )
        rule = payload["provider_label_rule"]
        self.assertTrue(rule["teacher_labeled"])
        self.assertFalse(rule["owner_confirmed"])

    def test_model_training_not_started(self):
        from core.services.v4.training_dataset_exporter import (
            build_training_dataset_explanation_payload,
        )

        payload = build_training_dataset_explanation_payload(
            "Kya L13 me model training start ho gayi hai?"
        )
        self.assertFalse(payload["model_training_started"])
        self.assertFalse(payload["local_model_adapter_started"])
        self.assertEqual(payload["focus"], "model_training_status")

    def test_unsafe_samples_excluded_or_flagged(self):
        from core.services.v4.training_dataset_exporter import (
            build_training_dataset_explanation_payload,
        )

        payload = build_training_dataset_explanation_payload(
            "Training dataset me unsafe ya uncertain sample ka kya hota hai?"
        )
        self.assertEqual(payload["unsafe_sample_handling"], "excluded_or_flagged")

    def test_next_checkpoint_from_project_status_not_hardcoded(self):
        from core.services.v4.status_aggregator import load_project_status_snapshot
        from core.services.v4.training_dataset_exporter import (
            build_training_dataset_explanation_payload,
        )

        snapshot = load_project_status_snapshot()
        payload = build_training_dataset_explanation_payload(
            "Next checkpoint kya hai aur dataset prep ke baad kyun?"
        )
        self.assertEqual(payload["next_allowed_checkpoint"], snapshot["next_allowed_checkpoint"])
        self.assertIn("L14", payload["next_allowed_checkpoint"])

    def test_training_plan_is_draft_owner_approval_gated(self):
        from core.services.v4.training_dataset_exporter import (
            build_training_dataset_explanation_payload,
        )

        payload = build_training_dataset_explanation_payload("training dataset status")
        plan = payload["training_plan"]
        self.assertEqual(plan["status"], "draft")
        self.assertTrue(plan["owner_approval_required"])
        self.assertEqual(plan["provenance"]["training_invoked"], False)


if __name__ == "__main__":
    unittest.main()
