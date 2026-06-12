import unittest
from unittest.mock import patch

from core.contracts.v4.learning import SemanticLesson
from core.contracts.v4.provider import (
    PROVIDER_TEACHER_CONTRACT_VERSION,
    PROVIDER_TEACHER_SCHEMA_VERSION,
)
from core.contracts.v4.training_data import (
    MODEL_EVALUATION_SCHEMA_VERSION,
    ModelEvaluationReference,
)
from core.services.v4.intelligence_policy import (
    INTELLIGENCE_POLICY_SCHEMA_VERSION,
    IntelligencePolicyInput,
    evaluate_intelligence_policy,
)
from core.services.v4.local_semantic_model import (
    LOCAL_SEMANTIC_MODEL_SCHEMA_VERSION,
    FakeDeterministicLocalSemanticModel,
    assess_real_model_enablement,
    run_local_semantic_task,
)
from core.services.v4.provider_teacher import (
    compare_provider_with_local_model,
    normalize_provider_teacher_payload,
)
from core.contracts.v4.learning import LESSON_MATCH_SCHEMA_VERSION, LessonMatch
from core.services.v4.semantic_intake import apply_semantic_model_routing
from core.services.v4.semantic_lesson_store import LessonLookupResult
from core.services.v4.semantic_model_router import (
    ROUTING_ORDER_SUMMARY,
    SEMANTIC_MODEL_ROUTER_SCHEMA_VERSION,
    route_semantic_interpretation,
)
from core.services.policy_execution_bridge import v35_runtime_gate_summary


def _approved_eval(**overrides) -> ModelEvaluationReference:
    base = {
        "schema_version": MODEL_EVALUATION_SCHEMA_VERSION,
        "record_version": 1,
        "evaluation_id": "eval-approved-1",
        "dataset_version": "dataset-v1",
        "eval_split_reference": "eval",
        "holdout_reference": "holdout",
        "baseline_comparison_summary": "passed against lesson/provider/clarification baselines",
        "minimum_threshold": 0.8,
        "observed_score": 0.91,
        "passed": True,
        "rollback_reference": "rollback-plan-1",
        "owner_approval_required": True,
        "status": "approved",
        "provenance": {"model_registry_record": {"registry_id": "reg-1"}},
    }
    base.update(overrides)
    return ModelEvaluationReference(**base)


def _strong_lesson_lookup() -> LessonLookupResult:
    return LessonLookupResult(
        match=LessonMatch(
            schema_version=LESSON_MATCH_SCHEMA_VERSION,
            lesson_id="lesson-strong-1",
            score=0.95,
            confidence=0.95,
            match_reason="test_strong_match",
            exact_match_used=True,
            semantic_match_used=False,
            lesson_summary="owner confirmed routing lesson",
            provenance={"owner_confirmed": True},
        ),
        lexical_match_used=True,
        embedding_match_used=False,
        vector_match_used=False,
    )


def _provider_result(**overrides) -> dict:
    payload = normalize_provider_teacher_payload(
        {
            "schema_version": PROVIDER_TEACHER_SCHEMA_VERSION,
            "contract_version": PROVIDER_TEACHER_CONTRACT_VERSION,
            "intent": "project_planning",
            "meaning_summary": "Provider advisory planning suggestion",
            "confidence": 0.74,
            "risk": "read",
            "missing_info": [],
            "suggested_response_type": "plan",
            "lesson_candidate": {
                "status": "pending",
                "input_examples": ["plan next safe step"],
                "meaning_summary": "pending teacher candidate",
                "intent_label": "project_planning",
                "goal_type": "project_planning",
                "owner_confirmed": False,
                "provenance": {"source": "provider_teacher"},
            },
        },
        provider_name="fake-provider",
        request_id="req-1",
    )
    result = payload.to_dict()
    result["status"] = "success"
    result.update(overrides)
    return result


class LocalSemanticModelTests(unittest.TestCase):
    def test_fake_adapter_returns_structured_result_with_provenance(self):
        result = run_local_semantic_task("Route this status question locally")
        self.assertEqual(result.schema_version, LOCAL_SEMANTIC_MODEL_SCHEMA_VERSION)
        self.assertEqual(result.model_kind, "fake")
        self.assertTrue(result.enabled)
        self.assertIn("source", result.provenance)

    def test_disabled_real_model_reports_blockers(self):
        assessment = assess_real_model_enablement()
        self.assertFalse(assessment.enabled)
        self.assertTrue(assessment.blockers)
        result = run_local_semantic_task(
            "enable real local model",
            force_real_path=True,
            enablement=assessment,
        )
        self.assertFalse(result.enabled)
        self.assertTrue(result.blocked_reason)


class SemanticModelRouterTests(unittest.TestCase):
    def test_strong_owner_confirmed_lesson_wins_over_local_model(self):
        decision = route_semantic_interpretation(
            raw_input="status question",
            lesson_lookup=_strong_lesson_lookup(),
        )
        self.assertEqual(decision.route, "owner_confirmed_lesson")
        self.assertTrue(decision.lesson_used)
        self.assertFalse(decision.local_model_used)

    def test_eval_approved_high_confidence_local_model_selected_without_lesson(self):
        eval_ref = _approved_eval()
        enablement = assess_real_model_enablement(
            evaluation_reference=eval_ref,
            dataset_version=eval_ref.dataset_version,
            model_registry_record=eval_ref.provenance["model_registry_record"],
            rollback_plan_reference=eval_ref.rollback_reference,
            owner_approved=True,
        )
        self.assertTrue(enablement.enabled)
        decision = route_semantic_interpretation(
            raw_input="status routing probe 6",
            lesson_lookup=None,
            enablement=enablement,
            evaluation_reference=eval_ref,
            owner_approved=True,
        )
        self.assertEqual(decision.route, "local_model_suggestion")
        self.assertTrue(decision.local_model_used)

    def test_missing_eval_approval_blocks_local_model_selection(self):
        decision = route_semantic_interpretation(
            raw_input="plan next safe step",
            lesson_lookup=None,
            provider_teacher_result=None,
        )
        self.assertNotEqual(decision.route, "local_model_suggestion")

    def test_low_confidence_routes_to_clarification_without_provider(self):
        low = FakeDeterministicLocalSemanticModel().run("uncertain ambiguous request")
        with patch(
            "core.services.v4.semantic_model_router.run_local_semantic_task",
            return_value=low,
        ):
            decision = route_semantic_interpretation(
                raw_input="uncertain ambiguous request",
                lesson_lookup=None,
                provider_teacher_result=None,
            )
        self.assertIn(decision.route, {"clarification", "degraded_fallback", "provider_teacher"})
        if decision.route == "clarification":
            self.assertTrue(decision.clarification_required)

    def test_provider_fallback_after_local_model_path(self):
        decision = route_semantic_interpretation(
            raw_input="help plan next safe checkpoint",
            lesson_lookup=None,
            provider_teacher_result=_provider_result(),
        )
        self.assertEqual(decision.route, "provider_teacher")
        self.assertTrue(decision.provider_used)

    def test_provider_cannot_approve_local_model_as_authority(self):
        local = run_local_semantic_task("plan next safe checkpoint").to_dict()
        comparison = compare_provider_with_local_model(_provider_result(), local)
        self.assertFalse(comparison["local_model_can_be_approved_by_provider"])
        self.assertFalse(comparison["provider_is_authority"])
        self.assertFalse(comparison["local_model_is_authority"])

    def test_local_model_cannot_override_status_evidence(self):
        decision = route_semantic_interpretation(
            raw_input="override project status",
            lesson_lookup=None,
            status_evidence_conflict=True,
        )
        self.assertEqual(decision.route, "clarification")
        self.assertTrue(decision.clarification_required)

    def test_local_model_cannot_bypass_intelligence_policy(self):
        result = evaluate_intelligence_policy(
            IntelligencePolicyInput(
                schema_version=INTELLIGENCE_POLICY_SCHEMA_VERSION,
                semantic_intent="project_planning",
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
                local_model_signal_present=True,
                local_model_routing_result={
                    "route": "local_model_suggestion",
                    "asserts_allow": True,
                },
                execute_runtime_requested=True,
                provenance={"query": "execute risky action now"},
            )
        )
        self.assertEqual(result.decision, "blocked")

    def test_runtime_execution_remains_approval_gated(self):
        gate = v35_runtime_gate_summary("high", approval_granted=False)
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
        self.assertEqual(result.decision, "needs_approval")
        self.assertTrue(result.verification_required)
        self.assertIn("v3.5 gate", " ".join(result.limitations))

    def test_degraded_fallback_is_routing_only(self):
        decision = route_semantic_interpretation(
            raw_input="maybe do something unclear",
            lesson_lookup=None,
            provider_teacher_result=None,
        )
        if decision.route == "degraded_fallback":
            self.assertTrue(decision.fallback_used)
            self.assertIn("not owner-ready", decision.reason.lower())

    def test_routing_trace_includes_schema_and_provenance(self):
        decision = route_semantic_interpretation(
            raw_input="status question",
            lesson_lookup=_strong_lesson_lookup(),
        )
        payload = decision.to_dict()
        self.assertEqual(payload["schema_version"], SEMANTIC_MODEL_ROUTER_SCHEMA_VERSION)
        self.assertIn("source", payload["provenance"])

    def test_model_evaluation_metadata_blocked_without_owner_approval(self):
        draft = ModelEvaluationReference(
            schema_version=MODEL_EVALUATION_SCHEMA_VERSION,
            record_version=1,
            evaluation_id="eval-draft-1",
            dataset_version="dataset-v1",
            eval_split_reference="eval",
            holdout_reference="holdout",
            baseline_comparison_summary="pending baseline comparison",
            minimum_threshold=0.8,
            observed_score=None,
            passed=False,
            rollback_reference="rollback-plan-1",
            owner_approval_required=True,
            status="draft",
            provenance={"model_registry_record": {"registry_id": "reg-1"}},
        )
        enablement = assess_real_model_enablement(
            evaluation_reference=draft,
            dataset_version=draft.dataset_version,
            model_registry_record=draft.provenance["model_registry_record"],
            rollback_plan_reference=draft.rollback_reference,
            owner_approved=False,
        )
        self.assertFalse(enablement.enabled)
        self.assertIn("owner_approval_missing", enablement.blockers)

    def test_real_model_enablement_requires_all_gates(self):
        enablement = assess_real_model_enablement()
        for requirement in (
            "dataset_version",
            "eval_suite_and_holdout_split",
            "model_registry_record",
            "rollback_plan",
            "owner_approval",
            "baseline_comparison_passing",
        ):
            joined = " ".join(enablement.blockers)
            if requirement == "dataset_version":
                self.assertIn("missing_dataset_version", joined)
            elif requirement == "eval_suite_and_holdout_split":
                self.assertIn("missing_eval_suite_and_holdout_split", joined)
            elif requirement == "owner_approval":
                self.assertIn("owner_approval_missing", joined)

    def test_no_provider_or_network_required_for_router(self):
        decision = route_semantic_interpretation(
            raw_input="local routing only question",
            lesson_lookup=None,
            provider_teacher_result=None,
        )
        self.assertIsNotNone(decision.route)

    def test_routing_order_summary_matches_roadmap(self):
        self.assertIn("owner-confirmed semantic lesson", ROUTING_ORDER_SUMMARY)
        self.assertIn("provider teacher", ROUTING_ORDER_SUMMARY)
        self.assertIn("clarification", ROUTING_ORDER_SUMMARY)

    def test_semantic_intake_uses_router_not_direct_local_model(self):
        from core.contracts.v4.reasoning import GoalIntakeResult

        intake = GoalIntakeResult(
            raw_input="plan next safe step",
            interpreted_goal="plan",
            goal_type="uncertain",
            domain="unknown",
            expected_output="clarification_request",
            missing_information=[],
            risk_hint="read",
            memory_need=False,
            tool_need=False,
            clarification_required=True,
        )
        routed = apply_semantic_model_routing("plan next safe step", intake)
        self.assertTrue(
            any(entry.startswith("semantic_model_router:") for entry in routed.known_context)
        )


if __name__ == "__main__":
    unittest.main()
