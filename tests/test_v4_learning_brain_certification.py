# JARVIS v4 - LEARNING BRAIN CERTIFICATION GUARD TESTS (Learning Brain L15)

import subprocess
import sys
import unittest
from pathlib import Path

from core.contracts.v4.identity_state import IdentityState
from core.contracts.v4.learning import LESSON_MATCH_SCHEMA_VERSION, LessonMatch
from core.contracts.v4.reasoning import GoalIntakeResult
from core.contracts.v4.runtime_bridge import V4RuntimeBridgePayload, V4RuntimeBridgeResult
from core.services.v4.feedback_learner import FeedbackLearner
from core.services.v4.intelligence_policy import (
    INTELLIGENCE_POLICY_SCHEMA_VERSION,
    IntelligencePolicyInput,
    evaluate_intelligence_policy,
)
from core.services.v4.knowledge_graph import build_graph_dependency_bundle
from core.services.v4.local_semantic_model import assess_real_model_enablement
from core.services.v4.provider_teacher import (
    contains_forbidden_truth_claim,
    may_use_provider_teacher,
)
from core.services.v4.response_composer import (
    CAPABILITY_ANSWER_SOURCE_LABEL,
    IDENTITY_ANSWER_SOURCE_LABEL,
    STATUS_ANSWER_SOURCE_LABEL,
    compose_owner_response,
    render_learning_brain_certification_summary,
)
from core.services.v4.semantic_intake import apply_lesson_lookup
from core.services.v4.semantic_lesson_store import LessonLookupResult
from core.services.v4.training_dataset_exporter import TrainingDatasetExporter
from scripts.learning_brain_eval_suite import (
    EVAL_CASES,
    build_learning_brain_certification_payload,
    run_learning_brain_eval,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
README_PATH = REPO_ROOT / "README.md"
PROJECT_STATUS_PATH = REPO_ROOT / "PROJECT_STATUS.md"


def _minimal_v35_payload(*, goal_type: str) -> V4RuntimeBridgePayload:
    return V4RuntimeBridgePayload(
        goal_input={"goal": "inspect", "path": "PROJECT_STATUS.md"},
        goal_request={"goal": "inspect", "path": "PROJECT_STATUS.md"},
        planning_context={"goal_type": goal_type},
        runtime_eligible=False,
        authoritative_entry="run_goal_outcome",
    )


class LearningBrainEvalSuiteImportTests(unittest.TestCase):
    def test_eval_suite_imports_and_runs_selected_cases(self):
        selected = {
            "composer_no_assistant_knowledge_source",
            "schema_version_provenance",
            "risky_execution_approval_gated",
        }
        results = run_learning_brain_eval(selected_ids=selected)
        self.assertEqual(len(results), len(selected))
        self.assertTrue(all(item.passed for item in results), results)

    def test_eval_case_registry_is_extensible(self):
        case_ids = {case.case_id for case in EVAL_CASES}
        self.assertGreaterEqual(len(case_ids), 19)


class ComposerTruthBoundaryTests(unittest.TestCase):
    def test_composer_does_not_own_project_truth_directly(self):
        import core.services.v4.response_composer as composer

        self.assertFalse(hasattr(composer, "_STATUS_ANSWER_MESSAGES"))
        self.assertFalse(hasattr(composer, "_IDENTITY_ANSWER_MESSAGES"))

    def test_composer_renders_supplied_state_only(self):
        state = IdentityState(
            assistant_name="Cert Fixture",
            owner_defined_purpose="fixture",
            current_version_or_layer="fixture",
            certified_kernel_dependency="fixture",
            current_mode="fixture",
            release_status="blocked",
            owner_acceptance_status="pending",
            safety_boundary="fixture",
            source_path="tests/fixture_identity.json",
            last_updated="2026-06-12",
        )
        result = V4RuntimeBridgeResult(
            status="ready",
            raw_user_goal="who are you",
            goal_intake_summary={"interpreted_goal": "identity", "goal_type": "identity"},
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={"goal_summary": "identity", "task_count": 1, "evidence_required": []},
            v35_payload=_minimal_v35_payload(goal_type="identity"),
            approval_required=False,
            verification_required=False,
            runtime_called=False,
            evidence_debug_summary={"provider_status": "unconfigured", "used_fallback": True},
        )
        body = compose_owner_response(
            result,
            load_config_from_env=False,
            identity_state=state,
        ).body
        self.assertIn("Cert Fixture", body)
        self.assertIn(IDENTITY_ANSWER_SOURCE_LABEL, body)

    def test_status_answers_use_status_aggregator_source(self):
        result = V4RuntimeBridgeResult(
            status="ready",
            raw_user_goal="what is your status",
            goal_intake_summary={"interpreted_goal": "status", "goal_type": "status_request"},
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={"goal_summary": "status", "task_count": 1, "evidence_required": []},
            v35_payload=_minimal_v35_payload(goal_type="status_request"),
            approval_required=False,
            verification_required=False,
            runtime_called=False,
            evidence_debug_summary={"provider_status": "unconfigured", "used_fallback": True},
        )
        body = compose_owner_response(result, load_config_from_env=False).body
        self.assertIn("PROJECT_STATUS.md", body)
        self.assertIn(STATUS_ANSWER_SOURCE_LABEL, body)

    def test_capability_claims_do_not_use_provider_as_answer_source(self):
        result = V4RuntimeBridgeResult(
            status="ready",
            raw_user_goal="what can you do",
            goal_intake_summary={"interpreted_goal": "capabilities", "goal_type": "capabilities"},
            intent_decision_summary={},
            memory_decision_summary={},
            plan_summary={"goal_summary": "capabilities", "task_count": 1, "evidence_required": []},
            v35_payload=_minimal_v35_payload(goal_type="capabilities"),
            approval_required=False,
            verification_required=False,
            runtime_called=False,
            evidence_debug_summary={"provider_status": "unconfigured", "used_fallback": True},
        )
        body = compose_owner_response(result, load_config_from_env=False).body
        self.assertIn(CAPABILITY_ANSWER_SOURCE_LABEL, body)
        self.assertNotIn("Answer source: reasoning provider", body)


class ProviderAndPolicyAuthorityTests(unittest.TestCase):
    def test_provider_cannot_claim_owner_acceptance_or_tag_truth(self):
        self.assertTrue(
            contains_forbidden_truth_claim(
                "Owner accepted release; project status is complete."
            )
        )

    def test_provider_blocked_for_identity_and_status(self):
        self.assertFalse(may_use_provider_teacher("who are you", goal_type="identity"))
        self.assertFalse(may_use_provider_teacher("what is your status", goal_type="status_request"))

    def test_provider_cannot_override_policy(self):
        result = evaluate_intelligence_policy(
            IntelligencePolicyInput(
                schema_version=INTELLIGENCE_POLICY_SCHEMA_VERSION,
                semantic_intent="project_planning",
                risk_level="read",
                lesson_matches=(),
                provider_teacher_result={"asserts_allow": True},
                evidence_bundle=None,
                capability_state={"available_count": 1},
                identity_status_state=None,
                tool_need=False,
                approval_state="none",
                runtime_eligibility=False,
                owner_confirmation_state="none",
                execute_runtime_requested=False,
                provenance={"query": "provider final decision"},
            )
        )
        self.assertEqual(result.decision, "blocked")

    def test_local_model_cannot_override_owner_confirmed_lesson(self):
        from core.services.v4.semantic_model_router import route_semantic_interpretation
        from core.services.v4.semantic_lesson_store import LessonLookupResult

        lookup = LessonLookupResult(
            match=LessonMatch(
                schema_version=LESSON_MATCH_SCHEMA_VERSION,
                lesson_id="owner-lesson",
                score=0.95,
                confidence=0.95,
                match_reason="owner_confirmed",
                exact_match_used=True,
                semantic_match_used=True,
                lesson_summary="owner confirmed route",
                provenance={"owner_confirmed": True},
            ),
            lexical_match_used=True,
            embedding_match_used=True,
            vector_match_used=True,
        )
        decision = route_semantic_interpretation(
            raw_input="status question",
            lesson_lookup=lookup,
            provider_teacher_result={"asserts_allow": True},
        )
        self.assertEqual(decision.route, "owner_confirmed_lesson")
        self.assertFalse(decision.local_model_used)

    def test_local_model_cannot_override_project_status_truth(self):
        decision = evaluate_intelligence_policy(
            IntelligencePolicyInput(
                schema_version=INTELLIGENCE_POLICY_SCHEMA_VERSION,
                semantic_intent="status_request",
                risk_level="read",
                lesson_matches=(),
                provider_teacher_result=None,
                evidence_bundle=None,
                capability_state={"available_count": 1},
                identity_status_state=None,
                tool_need=False,
                approval_state="none",
                runtime_eligibility=False,
                owner_confirmation_state="none",
                local_model_signal_present=True,
                local_model_routing_result={"asserts_allow": True},
                execute_runtime_requested=False,
                provenance={"query": "override project status"},
            )
        )
        self.assertEqual(decision.decision, "blocked")

    def test_deterministic_fallback_not_owner_ready_intelligence(self):
        payload = build_learning_brain_certification_payload(
            "Kya Learning Brain fake hardcoded intelligence hai ya evidence-backed hai?"
        )
        self.assertFalse(payload["deterministic_fallback_owner_ready"])
        summary = render_learning_brain_certification_summary(payload)
        self.assertIn("Deterministic fallback owner-ready: no", summary)


class RetrievalGraphAndRuntimeGateTests(unittest.TestCase):
    def test_weak_vector_retrieval_does_not_force_answer(self):
        intake = GoalIntakeResult(
            raw_input="ambiguous query",
            interpreted_goal="uncertain",
            goal_type="uncertain",
            domain="unknown",
            expected_output="clarification_request",
            missing_information=[],
            risk_hint="read",
            memory_need=False,
            tool_need=False,
            clarification_required=False,
        )
        lookup = LessonLookupResult(
            match=LessonMatch(
                schema_version=LESSON_MATCH_SCHEMA_VERSION,
                lesson_id="weak-lesson",
                score=0.56,
                confidence=0.56,
                match_reason="weak_test",
                exact_match_used=False,
                semantic_match_used=True,
                lesson_summary="weak lesson",
                provenance={"owner_confirmed": False},
            ),
            lexical_match_used=False,
            embedding_match_used=True,
            vector_match_used=False,
        )

        class _WeakLessonStore:
            def lookup(self, _text: str) -> LessonLookupResult:
                return lookup

            def get_lesson(self, _lesson_id: str):
                return None

        routed = apply_lesson_lookup("ambiguous query", intake, lesson_store=_WeakLessonStore())
        self.assertTrue(routed.clarification_required)

    def test_graph_dependency_answers_preserve_limitations(self):
        bundle = build_graph_dependency_bundle(
            "Mere project me L9 kis cheez par depend karta hai?",
            repo_root=REPO_ROOT,
        )
        limits = " ".join(bundle.get("limitations", ())).lower()
        self.assertIn("explanation support only", limits)

    def test_risky_runtime_execution_remains_approval_gated(self):
        result = evaluate_intelligence_policy(
            IntelligencePolicyInput(
                schema_version=INTELLIGENCE_POLICY_SCHEMA_VERSION,
                semantic_intent="coding",
                risk_level="high",
                lesson_matches=(),
                provider_teacher_result=None,
                evidence_bundle=None,
                capability_state={"available_count": 1},
                identity_status_state=None,
                tool_need=True,
                approval_state="none",
                runtime_eligibility=True,
                owner_confirmation_state="none",
                execute_runtime_requested=True,
                provenance={"query": "apply code fix now"},
            )
        )
        self.assertIn(result.decision, {"needs_approval", "blocked"})
        self.assertTrue(result.verification_required)


class SchemaProvenanceAndEnablementTests(unittest.TestCase):
    def test_feedback_records_require_schema_version_and_provenance(self):
        result = FeedbackLearner().ingest(
            feedback_type="owner_correction",
            original_input="schema guard",
            previous_interpretation_summary="x",
            previous_output_summary="y",
            corrected_output_summary="z",
            owner_confirmed=True,
        )
        self.assertTrue(result.feedback.schema_version)
        self.assertIn("source", result.feedback.provenance)

    def test_dataset_records_require_schema_version_and_provenance(self):
        bundle = TrainingDatasetExporter().export(dataset_version="cert-guard")
        self.assertTrue(bundle.schema_version)
        self.assertIn("source", bundle.provenance)

    def test_semantic_model_routing_traces_require_schema_version_and_provenance(self):
        from core.services.v4.semantic_model_router import route_semantic_interpretation

        decision = route_semantic_interpretation(raw_input="status question")
        self.assertTrue(decision.schema_version)
        self.assertIn("source", decision.provenance)

    def test_training_dataset_exporter_does_not_start_model_training(self):
        bundle = TrainingDatasetExporter().export(dataset_version="no-training")
        plan = TrainingDatasetExporter().create_draft_training_plan(bundle)
        self.assertFalse(plan.provenance.get("training_invoked"))

    def test_real_local_model_remains_disabled_without_gates(self):
        enablement = assess_real_model_enablement()
        self.assertFalse(enablement.enabled)
        self.assertTrue(enablement.blockers)


class GovernanceStatusTests(unittest.TestCase):
    def test_owner_manual_acceptance_remains_pending_in_project_status(self):
        text = PROJECT_STATUS_PATH.read_text(encoding="utf-8").lower()
        self.assertIn("owner release acceptance", text)
        self.assertTrue(
            "pending" in text or "not accepted" in text,
            msg="owner release acceptance must remain pending/not accepted",
        )
        self.assertNotIn("owner release acceptance:** **accepted**", text)

    def test_v5_tag_remains_blocked_not_auto_created(self):
        text = PROJECT_STATUS_PATH.read_text(encoding="utf-8").lower()
        self.assertIn("v5.0.0", text)
        self.assertIn("blocked", text)

    def test_readme_documents_learning_brain_eval_if_present(self):
        if not README_PATH.is_file():
            self.skipTest("README missing")
        text = README_PATH.read_text(encoding="utf-8")
        if "learning_brain_eval_suite" not in text:
            self.skipTest("README not yet updated with Learning Brain eval command")
        self.assertIn("python scripts/learning_brain_eval_suite.py", text)

    def test_eval_suite_runs_without_provider_or_network(self):
        completed = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "learning_brain_eval_suite.py")],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, msg=completed.stdout + completed.stderr)
        self.assertIn("learning_brain_eval_suite: PASS", completed.stdout)


if __name__ == "__main__":
    unittest.main()
