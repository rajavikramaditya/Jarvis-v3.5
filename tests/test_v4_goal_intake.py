import ast
import unittest
from pathlib import Path

from core.contracts.v4.provider import (
    ModelProfile,
    ProviderCapability,
    ProviderInvokeResult,
    ProviderRequest,
    ProviderResponse,
    UsageMetadata,
)
from core.contracts.v4.provider_config import ProviderConfig
from core.services.v4.goal_intake import (
    GoalIntakeService,
    format_goal_intake_summary,
    intake_from_provider_payload,
)
from core.services.v4.goal_intake_analyzer import analyze_goal_intake
from core.services.v4.reasoning_provider import FakeReasoningProvider, ReasoningProviderBase
from core.services.v4.reasoning_provider_runtime import UnavailableReasoningProvider


class StubGoalIntakeProvider(ReasoningProviderBase):
    provider_name = "stub-goal-intake-provider"

    def capability(self) -> ProviderCapability:
        profile = ModelProfile(
            profile_id="stub-default",
            provider_kind="fake",
            model_name="stub-goal-intake",
        )
        return ProviderCapability(
            provider_name=self.provider_name,
            provider_kind="fake",
            available=True,
            model_profiles=[profile],
            requires_api_key=False,
        )

    def invoke(self, request: ProviderRequest) -> ProviderInvokeResult:
        payload = {
            "interpreted_goal": "Custom provider intake goal.",
            "goal_type": "approval_action_request",
            "domain": "operations",
            "expected_output": "approval_summary",
            "risk_hint": "high",
            "memory_need": False,
            "tool_need": True,
            "clarification_required": True,
            "missing_information": ["approval_scope"],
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


class V4GoalIntakeTests(unittest.TestCase):
    def test_project_planning_request_intake(self):
        result = self._intake("Jarvis, mere project ka next best step batao.")
        self.assertEqual(result.intake.goal_type, "project_planning")
        self.assertTrue(result.intake.tool_need)
        self.assertTrue(result.intake.memory_need)

    def test_research_request_intake(self):
        result = self._intake(
            "Research karke batao best model provider strategy kya hogi."
        )
        self.assertEqual(result.intake.goal_type, "research")
        self.assertEqual(result.intake.expected_output, "research_summary")

    def test_coding_request_intake(self):
        result = self._intake("Code me issue dhundo aur fix proposal do.")
        self.assertEqual(result.intake.goal_type, "coding")
        self.assertIn(result.intake.risk_hint, {"medium", "high"})

    def test_repo_inspection_request_intake(self):
        result = self._intake("Is repo ka status samjho aur safe plan do.")
        self.assertEqual(result.intake.goal_type, "repo_inspection")
        self.assertTrue(result.intake.tool_need)

    def test_memory_question_intake(self):
        result = self._intake("Humne pehle v3.5 ko freeze kyun kiya tha?")
        self.assertEqual(result.intake.goal_type, "memory_recall")
        self.assertTrue(result.intake.memory_need)

    def test_risky_action_request_intake(self):
        result = self._intake("Delete old files from the repo.")
        self.assertEqual(result.intake.goal_type, "file_operation")
        self.assertIn(result.intake.risk_hint, {"critical", "high"})
        self.assertTrue(result.intake.clarification_required)

    def test_unclear_request_intake(self):
        result = self._intake("kuch karo")
        self.assertEqual(result.intake.goal_type, "uncertain")
        self.assertTrue(result.intake.clarification_required)

    def test_casual_question_intake(self):
        result = self._intake("What is Python?")
        self.assertEqual(result.intake.goal_type, "casual_answer")
        self.assertFalse(result.intake.tool_need)

    def test_hindi_input(self):
        result = self._intake("Kal ke kaam ki checklist bana do.")
        self.assertEqual(result.intake.goal_type, "task_planning")

    def test_hinglish_input(self):
        result = self._intake("Is repo ka status samjho aur safe plan do.")
        self.assertEqual(result.intake.goal_type, "repo_inspection")

    def test_english_input(self):
        result = self._intake("Delete old files from the repo.")
        self.assertEqual(result.intake.goal_type, "file_operation")

    def test_fake_provider_deterministic_behavior(self):
        result = GoalIntakeService(provider=StubGoalIntakeProvider()).intake(
            "Approve deployment now."
        )
        self.assertEqual(result.intake.goal_type, "approval_action_request")
        self.assertEqual(result.provider_status, "success")
        self.assertFalse(result.used_fallback)

    def test_fake_reasoning_provider_success_merges_with_analyzer(self):
        provider = FakeReasoningProvider()
        result = GoalIntakeService(provider=provider).intake("What is Python?")
        self.assertEqual(result.provider_status, "success")
        self.assertEqual(result.intake.goal_type, "casual_answer")

    def test_missing_provider_safe_behavior(self):
        service = GoalIntakeService(config=ProviderConfig(enabled=False))
        result = service.intake("Jarvis, mere project ka next best step batao.")
        self.assertEqual(result.provider_status, "unavailable")
        self.assertTrue(result.used_fallback)
        self.assertEqual(result.intake.goal_type, "project_planning")

    def test_unconfigured_provider_uses_deterministic_intake(self):
        result = GoalIntakeService().intake("What is Python?")
        self.assertEqual(result.provider_status, "unconfigured")
        self.assertTrue(result.used_fallback)

    def test_no_tool_execution_or_runtime_imports(self):
        module_path = Path(__file__).resolve().parents[1] / "core" / "services" / "v4"
        forbidden = (
            "run_goal_outcome",
            "runtime_outcome_harness",
            "runtime_cli",
            "MemoryService",
            "ReadAction",
            "ToolExecutor",
            "subprocess",
            "os.system",
            "pathlib.Path(",
            "open(",
        )
        for path in module_path.glob("goal_intake*.py"):
            source = path.read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, source, msg=f"{token} found in {path.name}")

    def test_no_memory_or_runtime_modules_imported(self):
        root = Path(__file__).resolve().parents[1] / "core" / "services" / "v4"
        forbidden_roots = {
            "memory",
            "runtime_outcome_harness",
            "runtime_cli",
            "read_action",
            "tool",
        }
        for path in root.glob("goal_intake*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.add(alias.name)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imports.add(node.module)
            for module_name in imports:
                root_name = module_name.split(".")[-1]
                self.assertNotIn(
                    root_name,
                    forbidden_roots,
                    msg=f"{module_name} imported by {path.name}",
                )

    def test_format_goal_intake_summary_demo_shape(self):
        result = self._intake("Jarvis, mere project ka next best step batao.")
        summary = format_goal_intake_summary(result)
        self.assertIn("goal_type: project_planning", summary)
        self.assertIn("tool_need: likely", summary)
        self.assertIn("memory_need: likely", summary)
        self.assertIn("clarification_required:", summary)

    def test_intake_from_provider_payload_preserves_raw_input(self):
        fallback = analyze_goal_intake("hello there")
        intake = intake_from_provider_payload(
            "hello there",
            {"goal_type": "casual_answer"},
            fallback_intake=fallback,
        )
        self.assertEqual(intake.raw_input, "hello there")
        self.assertEqual(intake.goal_type, "casual_answer")

    def test_unavailable_provider_instance_falls_back(self):
        service = GoalIntakeService(
            provider=UnavailableReasoningProvider(reason="configuration_missing")
        )
        result = service.intake("Delete old files from the repo.")
        self.assertEqual(result.provider_status, "unavailable")
        self.assertTrue(result.used_fallback)

    def _intake(self, raw_input: str):
        return GoalIntakeService().intake(raw_input)


if __name__ == "__main__":
    unittest.main()
