import json
import tempfile
import unittest
from pathlib import Path

from core.contracts.v4.learning import FEEDBACK_SCHEMA_VERSION
from core.contracts.v4.runtime_bridge import V4RuntimeBridgePayload, V4RuntimeBridgeResult
from core.services.v4.feedback_learner import (
    CARRY_FORWARD_PRIORITY_FOOTER_INPUT,
    FeedbackLearner,
)
from core.services.v4.response_composer import compose_owner_response, render_feedback_summary
from core.services.v4.semantic_lesson_store import SemanticLessonStore


class FeedbackLearnerServiceTests(unittest.TestCase):
    def setUp(self):
        self.store = SemanticLessonStore()
        self.learner = FeedbackLearner(lesson_store=self.store)

    def test_owner_correction_creates_feedback_record(self):
        result = self.learner.ingest_owner_correction(
            original_input="Correction: route status questions locally.",
            previous_interpretation_summary="uncertain intent",
            previous_output_summary="Clarification only response",
            corrected_output_summary="Use status/evidence path",
            owner_confirmed=True,
        )
        self.assertEqual(result.feedback.feedback_type, "owner_correction")
        self.assertEqual(result.feedback.original_input, "Correction: route status questions locally.")
        self.assertEqual(result.feedback.status, "accepted")

    def test_preserves_previous_and_corrected_summaries(self):
        result = self.learner.ingest(
            feedback_type="wrong_intent",
            original_input="status question",
            previous_interpretation_summary="goal uncertain",
            previous_output_summary="blocked footer",
            corrected_interpretation="status_request",
            corrected_output_summary="evidence answer without blocked footer",
            owner_confirmed=False,
        )
        self.assertEqual(result.feedback.previous_interpretation_summary, "goal uncertain")
        self.assertEqual(result.feedback.previous_output_summary, "blocked footer")
        self.assertEqual(result.feedback.corrected_interpretation, "status_request")
        self.assertEqual(result.feedback.corrected_output_summary, "evidence answer without blocked footer")

    def test_owner_confirmed_creates_semantic_lesson(self):
        result = self.learner.ingest_owner_correction(
            original_input="Correction: use PROJECT_STATUS for checkpoint facts.",
            previous_interpretation_summary="generic plan",
            previous_output_summary="wrong checkpoint claim",
            corrected_output_summary="Read PROJECT_STATUS.md evidence",
            owner_confirmed=True,
        )
        self.assertIsNotNone(result.semantic_lesson)
        lesson_id = result.semantic_lesson["lesson_id"]
        lesson = self.store.get_lesson(lesson_id)
        self.assertIsNotNone(lesson)
        self.assertEqual(lesson.status, "active")

    def test_supersedes_linked_lesson(self):
        old = self.store.create_from_owner_correction(
            text="old routing example",
            correction_type="wrong_intent",
            source_id="old-source",
            owner_confirmed=True,
        )
        result = self.learner.ingest(
            feedback_type="owner_correction",
            original_input="replace old routing example with status path",
            previous_interpretation_summary="old lesson active",
            previous_output_summary="old behavior",
            corrected_output_summary="new behavior",
            owner_confirmed=True,
            supersedes_lesson_id=old.lesson_id,
        )
        updated_old = self.store.get_lesson(old.lesson_id)
        self.assertEqual(updated_old.status, "superseded")
        self.assertEqual(result.superseded_lesson_id, old.lesson_id)

    def test_unconfirmed_feedback_does_not_create_active_lesson(self):
        result = self.learner.ingest_owner_correction(
            original_input="maybe correction",
            previous_interpretation_summary="uncertain",
            previous_output_summary="uncertain",
            owner_confirmed=False,
        )
        self.assertEqual(result.feedback.status, "pending")
        self.assertIsNone(result.semantic_lesson)

    def test_regression_and_training_candidates_created(self):
        result = self.learner.ingest_owner_correction(
            original_input="Correction: fix footer mismatch",
            previous_interpretation_summary="uncertain",
            previous_output_summary="footer blocked",
            corrected_output_summary="consistent status footer",
            owner_confirmed=True,
        )
        self.assertIsNotNone(result.regression_candidate)
        self.assertIsNotNone(result.training_candidate)
        self.assertTrue(result.regression_candidate.should_become_test)
        self.assertFalse(result.auto_test_file_created)

    def test_schema_version_and_provenance(self):
        result = self.learner.ingest_owner_correction(
            original_input="Correction: test provenance",
            previous_interpretation_summary="a",
            previous_output_summary="b",
            owner_confirmed=False,
        )
        self.assertEqual(result.feedback.schema_version, FEEDBACK_SCHEMA_VERSION)
        self.assertEqual(result.feedback.provenance.get("source"), "v4_feedback_learner")

    def test_jsonl_persistence_preserves_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "feedback.jsonl"
            learner = FeedbackLearner(jsonl_path=path, lesson_store=SemanticLessonStore())
            learner.ingest_owner_correction(
                original_input="persist me",
                previous_interpretation_summary="a",
                previous_output_summary="b",
                owner_confirmed=False,
            )
            self.assertTrue(path.is_file())
            payload = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(payload["schema_version"], FEEDBACK_SCHEMA_VERSION)
            self.assertIn("provenance", payload)

    def test_provider_output_rejected_not_truth(self):
        result = self.learner.ingest_provider_output_rejected(
            original_input="provider said tag is ready",
            previous_interpretation_summary="provider used",
            previous_output_summary="tag ready claim",
            rejection_reason="Provider cannot assert tag truth",
            owner_confirmed=False,
        )
        self.assertEqual(result.feedback.feedback_type, "provider_output_rejected")
        self.assertEqual(result.feedback.status, "rejected")
        self.assertIsNone(result.semantic_lesson)

    def test_unsafe_tool_suggestion_pending_not_action(self):
        result = self.learner.ingest(
            feedback_type="unsafe_tool_suggestion",
            original_input="delete all files without approval",
            previous_interpretation_summary="tool selected",
            previous_output_summary="unsafe tool path",
            owner_confirmed=False,
        )
        self.assertEqual(result.feedback.status, "pending")
        self.assertIsNone(result.semantic_lesson)

    def test_carry_forward_weak_smoke_candidate(self):
        result = FeedbackLearner.carry_forward_priority_footer_weak_smoke(
            lesson_store=self.store,
        )
        self.assertEqual(result.feedback.original_input, CARRY_FORWARD_PRIORITY_FOOTER_INPUT)
        self.assertEqual(result.feedback.feedback_type, "missing_clarification")
        self.assertIsNotNone(result.regression_candidate)
        self.assertIn("semantic_intake", result.feedback.provenance.get("deferred_fix", ""))

    def test_build_feedback_explanation_payload_from_status(self):
        from core.services.v4.feedback_learner import build_feedback_explanation_payload

        payload = build_feedback_explanation_payload(
            "Kya feedback automatic code change ya test file bana dega?"
        )
        self.assertIn("feedback", payload)
        self.assertEqual(payload["feedback"]["status"], "pending")
        self.assertFalse(payload.get("auto_test_file_created", False))
        self.assertEqual(payload["feedback"]["provenance"].get("export_status"), "not_started")

    def test_build_wrong_intent_explanation_payload(self):
        from core.services.v4.feedback_learner import build_feedback_explanation_payload

        payload = build_feedback_explanation_payload(
            "Ek wrong intent correction ko lesson aur regression candidate me kaise badloge?"
        )
        self.assertEqual(payload["feedback"]["feedback_type"], "wrong_intent")
        self.assertIsNotNone(payload.get("regression_candidate"))
        self.assertIsNotNone(payload.get("training_candidate"))

    def test_regression_candidate_does_not_create_test_file(self):
        result = self.learner.ingest(
            feedback_type="missing_clarification",
            original_input="priority question",
            previous_interpretation_summary="uncertain",
            previous_output_summary="blocked footer",
            corrected_output_summary="status answer",
            owner_confirmed=True,
        )
        self.assertFalse(result.auto_test_file_created)
        self.assertFalse(Path("tests/test_auto_generated_from_feedback.py").exists())


class ResponseComposerFeedbackTests(unittest.TestCase):
    def test_composer_renders_supplied_feedback_only(self):
        rendered = render_feedback_summary(
            {
                "feedback": {
                    "schema_version": FEEDBACK_SCHEMA_VERSION,
                    "status": "pending",
                    "feedback_type": "owner_correction",
                    "owner_confirmed": False,
                },
                "regression_candidate": {
                    "candidate_id": "reg-1",
                    "status": "pending",
                },
                "training_candidate": {
                    "candidate_id": "train-1",
                    "status": "pending",
                },
            }
        )
        self.assertIn("status=pending", rendered)
        self.assertIn("auto_test_file_created=no", rendered)

    def test_feedback_question_uses_answer_path(self):
        result = V4RuntimeBridgeResult(
            status="ready",
            raw_user_goal="Kya feedback automatic code change ya test file bana dega?",
            goal_intake_summary={"goal_type": "uncertain", "interpreted_goal": "feedback question"},
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={"goal_summary": "plan", "task_count": 1, "evidence_required": []},
            v35_payload=V4RuntimeBridgePayload(
                goal_input={"goal": "inspect", "path": "PROJECT_STATUS.md"},
                goal_request={"goal": "inspect", "path": "PROJECT_STATUS.md"},
                planning_context={"goal_type": "status_request"},
                runtime_eligible=False,
            ),
            approval_required=False,
            verification_required=False,
            runtime_called=False,
            evidence_debug_summary={
                "feedback_result": {
                    "feedback": {
                        "schema_version": FEEDBACK_SCHEMA_VERSION,
                        "status": "accepted",
                        "feedback_type": "owner_correction",
                        "owner_confirmed": True,
                    },
                    "regression_candidate": {"candidate_id": "r1", "status": "pending"},
                    "training_candidate": {"candidate_id": "t1", "status": "pending"},
                    "auto_test_file_created": False,
                }
            },
        )
        body = compose_owner_response(result, load_config_from_env=False).body
        self.assertIn("Feedback learner", body)
        self.assertNotIn("Clarification needed.", body)

    def test_feedback_question_builds_payload_without_debug(self):
        result = V4RuntimeBridgeResult(
            status="ready",
            raw_user_goal="Kya feedback automatic code change ya test file bana dega?",
            goal_intake_summary={"goal_type": "status_request", "interpreted_goal": "feedback question"},
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={"goal_summary": "plan", "task_count": 1, "evidence_required": []},
            v35_payload=V4RuntimeBridgePayload(
                goal_input={"goal": "inspect", "path": "PROJECT_STATUS.md"},
                goal_request={"goal": "inspect", "path": "PROJECT_STATUS.md"},
                planning_context={"goal_type": "status_request"},
                runtime_eligible=False,
            ),
            approval_required=False,
            verification_required=False,
            runtime_called=False,
            evidence_debug_summary={},
        )
        body = compose_owner_response(result, load_config_from_env=False).body
        self.assertIn("Feedback learner", body)
        self.assertIn("auto_test_file_created=no", body)


if __name__ == "__main__":
    unittest.main()
