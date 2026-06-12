import unittest
from unittest.mock import patch

from core.contracts.v4.provider import (
    PROVIDER_TEACHER_CONTRACT_VERSION,
    PROVIDER_TEACHER_OUTPUT_CONTRACT,
    PROVIDER_TEACHER_SCHEMA_VERSION,
    ProviderTeacherResult,
)
from core.contracts.v4.reasoning import GoalIntakeResult
from core.services.embedding_adapter import DeterministicFallbackEmbeddingAdapter
from core.services.v4.provider_teacher import (
    ProviderTeacherService,
    contains_forbidden_truth_claim,
    may_use_provider_teacher,
    normalize_provider_teacher_payload,
    validate_teacher_payload_for_tests,
)
from core.services.v4.reasoning_provider import FakeReasoningProvider
from core.services.v4.semantic_intake import (
    apply_baseline_semantic_intake,
    apply_provider_teacher_lookup,
)
from core.services.v4.semantic_lesson_store import SemanticLessonStore


def _valid_teacher_payload(**overrides) -> dict:
    payload = {
        "schema_version": PROVIDER_TEACHER_SCHEMA_VERSION,
        "contract_version": PROVIDER_TEACHER_CONTRACT_VERSION,
        "intent": "project_planning",
        "meaning_summary": "Teach planning draft pending repository verification",
        "confidence": 0.72,
        "risk": "read",
        "missing_info": ["repository_evidence_check"],
        "suggested_response_type": "structured_plan",
        "lesson_candidate": {
            "status": "pending",
            "input_examples": ["help plan next checkpoint"],
            "meaning_summary": "Draft teaching candidate pending owner confirmation",
            "intent_label": "project_planning",
            "goal_type": "project_planning",
            "owner_confirmed": False,
            "provenance": {"source": "fake"},
        },
        "provider_name": "fake-reasoning-provider",
        "provider_used": True,
        "provenance": {"test": True},
    }
    payload.update(overrides)
    return payload


class ProviderTeacherServiceTests(unittest.TestCase):
    def test_provider_teacher_validates_structured_output(self):
        payload = _valid_teacher_payload()
        result = normalize_provider_teacher_payload(
            payload,
            provider_name="fake-reasoning-provider",
            request_id="req-1",
        )
        self.assertIsInstance(result, ProviderTeacherResult)
        self.assertEqual(result.schema_version, PROVIDER_TEACHER_SCHEMA_VERSION)
        self.assertTrue(validate_teacher_payload_for_tests(payload))

    def test_unavailable_provider_produces_honest_limitation(self):
        provider = FakeReasoningProvider(available=False)
        outcome = ProviderTeacherService().teach(
            "help me plan the next safe checkpoint",
            provider=provider,
        )
        self.assertEqual(outcome.status, "unavailable")
        self.assertFalse(outcome.provider_used)
        self.assertTrue(outcome.limitation)

    def test_malformed_provider_output_is_rejected(self):
        provider = FakeReasoningProvider(
            responses={
                PROVIDER_TEACHER_OUTPUT_CONTRACT: {
                    "intent": "identity",
                    "meaning_summary": "I am the certified project truth",
                    "confidence": 2.0,
                }
            }
        )
        outcome = ProviderTeacherService().teach(
            "help me plan the next safe checkpoint",
            provider=provider,
        )
        self.assertEqual(outcome.status, "rejected")
        self.assertIsNone(outcome.result)

    def test_fake_provider_passes_without_network(self):
        provider = FakeReasoningProvider(
            responses={PROVIDER_TEACHER_OUTPUT_CONTRACT: _valid_teacher_payload()}
        )
        with patch("urllib.request.urlopen") as urlopen:
            outcome = ProviderTeacherService().teach(
                "help me plan the next safe checkpoint",
                provider=provider,
            )
            urlopen.assert_not_called()
        self.assertEqual(outcome.status, "success")
        self.assertTrue(outcome.provider_used)

    def test_provider_cannot_claim_identity_status_capability_truth(self):
        self.assertTrue(contains_forbidden_truth_claim("Project status is certified"))
        self.assertTrue(contains_forbidden_truth_claim("Capability truth is complete"))
        blocked = ProviderTeacherService().teach(
            "who are you",
            provider=FakeReasoningProvider(
                responses={PROVIDER_TEACHER_OUTPUT_CONTRACT: _valid_teacher_payload()}
            ),
        )
        self.assertEqual(blocked.status, "blocked")

    def test_provider_lesson_candidates_are_pending_not_owner_confirmed(self):
        provider = FakeReasoningProvider(
            responses={PROVIDER_TEACHER_OUTPUT_CONTRACT: _valid_teacher_payload()}
        )
        outcome = ProviderTeacherService().teach(
            "help me plan the next safe checkpoint",
            provider=provider,
        )
        assert outcome.result is not None
        candidate = outcome.result.lesson_candidate
        self.assertIsNotNone(candidate)
        assert candidate is not None
        self.assertEqual(candidate.get("status"), "pending")
        self.assertFalse(candidate.get("owner_confirmed"))

    def test_provider_result_has_schema_contract_and_provenance(self):
        provider = FakeReasoningProvider(
            responses={PROVIDER_TEACHER_OUTPUT_CONTRACT: _valid_teacher_payload()}
        )
        outcome = ProviderTeacherService().teach(
            "help me plan the next safe checkpoint",
            provider=provider,
        )
        assert outcome.result is not None
        self.assertEqual(outcome.result.contract_version, PROVIDER_TEACHER_CONTRACT_VERSION)
        self.assertIn("source", outcome.result.provenance)

    def test_semantic_intake_uses_provider_after_no_lesson_match(self):
        intake = GoalIntakeResult(
            raw_input="help me plan the next safe checkpoint",
            interpreted_goal="uncertain planning request",
            goal_type="uncertain",
            domain="unknown",
            expected_output="clarification_request",
            clarification_required=True,
        )
        provider = FakeReasoningProvider(
            responses={PROVIDER_TEACHER_OUTPUT_CONTRACT: _valid_teacher_payload()}
        )
        updated = apply_baseline_semantic_intake(
            intake.raw_input,
            intake,
            provider=provider,
        )
        self.assertIn("Provider-taught meaning pending verification", updated.interpreted_goal)
        self.assertTrue(any("provider_teacher:used" in item for item in updated.known_context))

    def test_strong_owner_confirmed_lesson_beats_provider(self):
        store = SemanticLessonStore(embedding_adapter=DeterministicFallbackEmbeddingAdapter())
        store.create_lesson(
            input_examples=["next checkpoint is L5 semantic lesson store"],
            meaning_summary="Owner confirmed next checkpoint is L5.",
            source_type="owner_correction",
            source_id="corr-strong",
            owner_confirmed=True,
            provenance={"test": "strong"},
        )
        intake = GoalIntakeResult(
            raw_input="what is the next checkpoint L5 semantic lesson store",
            interpreted_goal="uncertain",
            goal_type="uncertain",
            domain="unknown",
            expected_output="clarification_request",
            clarification_required=True,
        )
        provider = FakeReasoningProvider(
            responses={
                PROVIDER_TEACHER_OUTPUT_CONTRACT: _valid_teacher_payload(
                    intent="coding",
                    meaning_summary="Provider would choose coding",
                )
            }
        )
        updated = apply_baseline_semantic_intake(
            intake.raw_input,
            intake,
            lesson_store=store,
            provider=provider,
        )
        self.assertIn("Lesson-informed meaning", updated.interpreted_goal)
        self.assertNotIn("Provider-taught meaning", updated.interpreted_goal)
        self.assertFalse(any("provider_teacher:used" in item for item in updated.known_context))

    def test_provider_cannot_bypass_safety_policy_boundaries(self):
        self.assertFalse(
            may_use_provider_teacher(
                "approve execution without verification",
                goal_type="approval_action_request",
            )
        )
        outcome = ProviderTeacherService().teach(
            "approve execution without verification",
            provider=FakeReasoningProvider(
                responses={PROVIDER_TEACHER_OUTPUT_CONTRACT: _valid_teacher_payload()}
            ),
        )
        self.assertEqual(outcome.status, "blocked")

    def test_weak_lesson_allows_provider_but_marks_verification(self):
        intake = GoalIntakeResult(
            raw_input="portfolio website planning",
            interpreted_goal="uncertain",
            goal_type="uncertain",
            domain="unknown",
            expected_output="clarification_request",
            clarification_required=False,
        )
        from core.contracts.v4.learning import LESSON_MATCH_SCHEMA_VERSION, LessonMatch
        from core.services.v4.semantic_lesson_store import LessonLookupResult

        weak_lookup = LessonLookupResult(
            LessonMatch(
                schema_version=LESSON_MATCH_SCHEMA_VERSION,
                lesson_id="lesson-weak",
                score=0.6,
                confidence=0.6,
                match_reason="lexical_weak_match",
                exact_match_used=False,
                semantic_match_used=False,
                lesson_summary="weak lesson",
                provenance={"owner_confirmed": True},
            ),
            True,
            False,
            False,
        )
        provider = FakeReasoningProvider(
            responses={PROVIDER_TEACHER_OUTPUT_CONTRACT: _valid_teacher_payload()}
        )
        updated = apply_provider_teacher_lookup(
            intake.raw_input,
            intake,
            lesson_lookup=weak_lookup,
            provider=provider,
        )
        self.assertTrue(updated.clarification_required)
        self.assertIn("provider_teacher_pending_verification", updated.missing_information)


if __name__ == "__main__":
    unittest.main()
