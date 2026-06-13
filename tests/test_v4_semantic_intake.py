# JARVIS v4 - SEMANTIC INTAKE / CONVERSATIONAL BASELINE TESTS (Phase 9A.2)

import unittest

from core.contracts.v4.provider import (
    ModelProfile,
    ProviderCapability,
    ProviderInvokeResult,
    ProviderRequest,
    ProviderResponse,
    UsageMetadata,
)
from core.services.v4.baseline_intent_resolver import (
    detect_reflex_only_signal,
    resolve_baseline_intent,
)
from core.services.v4.goal_intake import GoalIntakeService
from core.services.v4.goal_intake_analyzer import analyze_goal_intake
from core.services.v4.reasoning_provider import ReasoningProviderBase
from core.services.v4.semantic_intake import (
    UNLEARNED_REFLEX_INTERPRETED_GOAL,
    apply_baseline_semantic_intake,
)
from tests.v4_eval_helpers import run_v4_cli


class SemanticBaselineResolverTests(unittest.TestCase):
    def test_greeting_variations_are_reflex_only_not_baseline_intent(self):
        samples = [
            "hello jarvis",
            "hi there",
            "good morning",
            "hey",
        ]
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertIsNone(resolve_baseline_intent(sample))
                self.assertEqual(detect_reflex_only_signal(sample), "social_reflex")

    def test_identity_variations(self):
        samples = [
            "who are you",
            "tell me about yourself",
            "what is jarvis",
            "tum kaun ho",
        ]
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertEqual(resolve_baseline_intent(sample), "identity")

    def test_capabilities_variations(self):
        samples = [
            "what can you do",
            "how can you help me",
            "what are your capabilities",
            "kya kar sakte ho",
        ]
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertEqual(resolve_baseline_intent(sample), "capabilities")

    def test_design_planning_variations(self):
        samples = [
            "i want to design a portfolio website",
            "help me plan a portfolio site",
            "i want to build a personal website",
            "i want to desine a portfolio website",
        ]
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertEqual(resolve_baseline_intent(sample), "design_planning")


class SemanticIntakeServiceTests(unittest.TestCase):
    def test_greeting_intake_is_unlearned_reflex_not_uncertain(self):
        result = GoalIntakeService().intake("hello jarvis")
        self.assertEqual(result.intake.goal_type, "greeting")
        self.assertEqual(result.intake.interpreted_goal, UNLEARNED_REFLEX_INTERPRETED_GOAL)
        self.assertFalse(result.intake.clarification_required)
        self.assertTrue(result.used_fallback)

    def test_identity_intake_not_uncertain(self):
        result = GoalIntakeService().intake("who are you")
        self.assertEqual(result.intake.goal_type, "identity")
        self.assertFalse(result.intake.clarification_required)

    def test_capabilities_intake_not_uncertain(self):
        result = GoalIntakeService().intake("what can you do")
        self.assertEqual(result.intake.goal_type, "capabilities")
        self.assertFalse(result.intake.clarification_required)

    def test_design_planning_intake_not_uncertain(self):
        result = GoalIntakeService().intake("i want to design a portfolio website")
        self.assertEqual(result.intake.goal_type, "design_planning")
        self.assertFalse(result.intake.clarification_required)

    def test_project_planning_not_overridden(self):
        result = GoalIntakeService().intake("Jarvis, mere project ka next best step batao.")
        self.assertEqual(result.intake.goal_type, "project_planning")

    def test_fallback_does_not_claim_provider(self):
        result = GoalIntakeService().intake("hello jarvis")
        self.assertTrue(result.used_fallback)
        self.assertIn(result.provider_status, {"unconfigured", "unavailable"})


class ProviderSemanticIntakeTests(unittest.TestCase):
    def test_provider_can_classify_conversational_baseline(self):
        provider = ConversationalSemanticProvider()
        service = GoalIntakeService(provider=provider)
        result = service.intake("good evening assistant")
        self.assertEqual(result.intake.goal_type, "greeting")
        self.assertEqual(result.provider_status, "success")
        self.assertFalse(result.used_fallback)


class V4DegradedBaselineRoutingTests(unittest.TestCase):
    def test_greeting_cli_routes_without_intent_unclear(self):
        _, out = run_v4_cli("hello jarvis")
        self.assertNotIn("intent_unclear", out)
        self.assertNotIn("Clarification needed.", out)
        self.assertIn("Goal type: greeting", out)
        self.assertIn("Unlearned reflex-only input.", out)
        self.assertIn("Learned: false", out)
        self.assertNotIn("I am JARVIS", out)
        self.assertNotIn("Verified assistant facts are not available", out)

    def test_identity_cli_routes_without_intent_unclear(self):
        _, out = run_v4_cli("who are you")
        self.assertNotIn("intent_unclear", out)
        self.assertIn("Goal type: identity", out)
        self.assertIn("identity state facts", out)
        self.assertIn("default_identity_state.json", out)
        self.assertNotIn("I am JARVIS v4", out)

    def test_capabilities_cli_routes_without_intent_unclear(self):
        _, out = run_v4_cli("what can you do")
        self.assertNotIn("intent_unclear", out)
        self.assertIn("Goal type: capabilities", out)
        self.assertIn("capability registry facts", out)
        self.assertIn("Capability summary from registry records", out)
        self.assertNotIn("I can help with project planning", out)

    def test_design_planning_cli_returns_plan(self):
        _, out = run_v4_cli("i want to design a portfolio website")
        self.assertNotIn("intent_unclear", out)
        self.assertIn("Goal type: design_planning", out)
        self.assertIn("Plan:", out)

    def test_casual_answer_still_answer_mode_with_unlearned_limitation(self):
        _, out = run_v4_cli("python kya hai")
        self.assertIn("Unlearned reflex-only input.", out)
        self.assertIn("Learned: false", out)
        self.assertNotIn("simple knowledge question", out)
        self.assertNotIn("Plan: Provide a direct explanation", out)

    def test_no_runtime_auto_execution(self):
        for goal in (
            "hello jarvis",
            "who are you",
            "i want to design a portfolio website",
            "python kya hai",
        ):
            with self.subTest(goal=goal):
                _, out = run_v4_cli(goal)
                self.assertIn("Runtime called: no", out)

    def test_identity_does_not_claim_provider_or_owner_ready_intelligence(self):
        _, out = run_v4_cli("who are you")
        self.assertIn("identity state facts", out)
        self.assertIn("Owner acceptance status: pending", out)
        self.assertIn("Release status: blocked", out)
        self.assertNotIn("Owner-ready intelligence remains blocked", out)
        self.assertNotIn("Answer source: reasoning provider", out)
        self.assertNotIn("owner accepted", out.lower())


class ConversationalSemanticProvider(ReasoningProviderBase):
    provider_name = "conversational-semantic-provider"

    def capability(self) -> ProviderCapability:
        profile = ModelProfile(
            profile_id="semantic-default",
            provider_kind="fake",
            model_name="semantic-intake-v1",
        )
        return ProviderCapability(
            provider_name=self.provider_name,
            provider_kind="fake",
            available=True,
            model_profiles=[profile],
            requires_api_key=False,
        )

    def invoke(self, request: ProviderRequest) -> ProviderInvokeResult:
        raw_input = request.prompt_context.get("raw_input", "")
        base = analyze_goal_intake(str(raw_input))
        intake = apply_baseline_semantic_intake(str(raw_input), base)
        goal_type = intake.goal_type
        payload = {
            "interpreted_goal": intake.interpreted_goal,
            "goal_type": goal_type,
            "domain": intake.domain,
            "expected_output": intake.expected_output,
            "risk_hint": intake.risk_hint,
            "memory_need": intake.memory_need,
            "tool_need": intake.tool_need,
            "clarification_required": intake.clarification_required,
            "missing_information": intake.missing_information,
        }
        response = ProviderResponse(
            request_id=request.request_id,
            provider_name=self.provider_name,
            profile_id=request.profile_id,
            output_contract=request.output_contract,
            structured_payload=payload,
            usage=UsageMetadata(latency_ms=1, total_tokens=10),
        )
        return ProviderInvokeResult(
            status="success",
            request_id=request.request_id,
            provider_name=self.provider_name,
            response=response,
        )


if __name__ == "__main__":
    unittest.main()
