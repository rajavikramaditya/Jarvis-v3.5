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
from core.services.v4.memory_conflict import MemoryContextFixture, MemoryEvidenceSnapshot
from core.services.v4.goal_intake import GoalIntakeService
from core.services.v4.intent_clarification import IntentClarificationService
from core.services.v4.memory_reasoning import MemoryReasoningService, format_memory_reasoning_summary
from core.services.v4.recall_query_builder import is_targeted_recall_query
from core.services.v4.reasoning_provider import ReasoningProviderBase


class StubMemoryReasoningProvider(ReasoningProviderBase):
    provider_name = "stub-memory-reasoning-provider"

    def capability(self) -> ProviderCapability:
        profile = ModelProfile(
            profile_id="stub-default",
            provider_kind="fake",
            model_name="stub-memory-reasoning",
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
            "memory_needed": True,
            "memory_types": ["past_decisions", "project_context"],
            "recall_query": "provider-generated recall query",
            "relevance_summary": "Provider memory reasoning result.",
            "memory_ids": ["mem-provider-1"],
            "conflict_detected": False,
        }
        response = ProviderResponse(
            request_id=request.request_id,
            provider_name=self.provider_name,
            profile_id=request.profile_id,
            output_contract=request.output_contract,
            structured_payload=payload,
            usage=UsageMetadata(latency_ms=1, total_tokens=8),
        )
        return ProviderInvokeResult(
            status="success",
            request_id=request.request_id,
            provider_name=self.provider_name,
            response=response,
        )


class V4MemoryReasoningTests(unittest.TestCase):
    def test_project_planning_request_needs_project_memory(self):
        result = self._evaluate("Jarvis, mere project ka next best step batao.")
        self.assertTrue(result.decision.memory_needed)
        self.assertIn("project_context", result.decision.memory_types)
        self.assertIn("past_decisions", result.decision.memory_types)
        self.assertIn("active_goals", result.decision.memory_types)

    def test_past_decision_question_needs_decision_memory(self):
        result = self._evaluate("Humne v3.5 ko freeze kyun kiya tha?")
        self.assertTrue(result.decision.memory_needed)
        self.assertIn("past_decisions", result.decision.memory_types)
        self.assertIn("v3.5 freeze", result.decision.recall_query)

    def test_coding_request_needs_project_and_preference_memory(self):
        result = self._evaluate("Code fix karte waqt mere rules follow karna.")
        self.assertTrue(result.decision.memory_needed)
        self.assertIn("coding_conventions", result.decision.memory_types)
        self.assertIn("user_profile_preferences", result.decision.memory_types)

    def test_casual_question_does_not_require_memory(self):
        result = self._evaluate("Python list kya hoti hai?")
        self.assertFalse(result.decision.memory_needed)
        self.assertEqual(result.relevance_level, "none")

    def test_research_request_may_require_project_preference_memory(self):
        result = self._evaluate(
            "Research karke batao best model provider strategy kya hogi."
        )
        self.assertTrue(result.decision.memory_needed)
        self.assertIn("project_context", result.decision.memory_types)

    def test_unclear_request_returns_safe_memory_decision(self):
        result = self._evaluate("kuch karo")
        self.assertFalse(result.decision.memory_needed)
        self.assertEqual(result.decision.recall_query, None)

    def test_recall_query_is_targeted_not_full_history_dump(self):
        result = self._evaluate("Jarvis, mere project ka next best step batao.")
        self.assertTrue(is_targeted_recall_query(result.decision.recall_query))
        self.assertNotIn("full history", result.decision.recall_query.lower())

    def test_irrelevant_memory_is_ignored(self):
        context = MemoryContextFixture(
            available_types={
                "project_context": ["mem-project-1"],
                "past_decisions": ["mem-decision-1"],
                "active_goals": ["mem-goal-1"],
            },
            ignored_types={"active_goals"},
        )
        result = self._evaluate(
            "Jarvis, mere project ka next best step batao.",
            memory_context=context,
        )
        self.assertNotIn("active_goals", result.decision.memory_types)
        self.assertIn("project_context", result.decision.memory_types)
        self.assertEqual(
            sorted(result.decision.memory_ids),
            ["mem-decision-1", "mem-project-1"],
        )

    def test_relevant_memory_influence_is_summarized(self):
        result = self._evaluate("Humne v3.5 ko freeze kyun kiya tha?")
        self.assertIn("influence", result.influence_summary.lower())
        self.assertIn("past_decisions", result.influence_summary)

    def test_stale_conflicting_memory_is_detected(self):
        snapshot = MemoryEvidenceSnapshot(
            memory_claim="v3.5 is not certified",
            memory_stale=True,
            repository_evidence="v3.5.0 is certified in PROJECT_STATUS",
            repository_evidence_available=True,
        )
        result = self._evaluate("Humne v3.5 ko freeze kyun kiya tha?", evidence_snapshot=snapshot)
        self.assertTrue(result.decision.conflict_detected)
        self.assertIsNotNone(result.decision.conflict_summary)

    def test_repository_evidence_wins_over_memory_conflict(self):
        snapshot = MemoryEvidenceSnapshot(
            memory_claim="phase 3 not complete",
            memory_stale=True,
            repository_evidence="phase 5 complete in PROJECT_STATUS",
            repository_evidence_available=True,
        )
        result = self._evaluate("Jarvis, mere project ka next best step batao.", evidence_snapshot=snapshot)
        self.assertEqual(result.preferred_source, "repository_evidence")
        self.assertTrue(result.current_evidence_required)

    def test_missing_memory_is_handled_safely(self):
        context = MemoryContextFixture(available_types={})
        result = self._evaluate(
            "Jarvis, mere project ka next best step batao.",
            memory_context=context,
        )
        self.assertFalse(result.decision.memory_needed)

    def test_hindi_input_memory_decision(self):
        result = self._evaluate("Humne v3.5 ko freeze kyun kiya tha?")
        self.assertTrue(result.decision.memory_needed)

    def test_hinglish_input_memory_decision(self):
        result = self._evaluate("Project ka next best step batao.")
        self.assertTrue(result.decision.memory_needed)

    def test_english_input_memory_decision(self):
        result = self._evaluate("Why did we freeze v3.5?")
        self.assertTrue(result.decision.memory_needed)
        self.assertIn("past_decisions", result.decision.memory_types)

    def test_no_tool_execution_or_runtime_imports(self):
        module_path = Path(__file__).resolve().parents[1] / "core" / "services" / "v4"
        forbidden = (
            "run_goal_outcome",
            "runtime_outcome_harness",
            "runtime_cli",
            "ReadAction",
            "ToolExecutor",
            "subprocess",
            "os.system",
        )
        names = (
            "memory_reasoning.py",
            "memory_need_classifier.py",
            "recall_query_builder.py",
            "memory_conflict.py",
            "memory_types.py",
        )
        for name in names:
            source = (module_path / name).read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, source, msg=f"{token} found in {name}")

    def test_no_memory_writes(self):
        module_path = Path(__file__).resolve().parents[1] / "core" / "services" / "v4"
        write_tokens = (".write(", ".save(", "create_memory", "store_memory", "update_memory")
        for name in ("memory_reasoning.py", "memory_need_classifier.py", "memory_conflict.py"):
            source = (module_path / name).read_text(encoding="utf-8").lower()
            for token in write_tokens:
                self.assertNotIn(token, source, msg=f"{token} found in {name}")

    def test_no_v35_runtime_or_memory_service_imports(self):
        module_path = Path(__file__).resolve().parents[1] / "core" / "services" / "v4"
        forbidden_roots = {
            "runtime_outcome_harness",
            "runtime_cli",
            "memory",
            "memory_pipeline",
            "read_action",
        }
        for path in module_path.glob("memory*.py"):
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
                if root_name == "memory" and module_name.startswith("core.services.memory"):
                    self.fail(f"direct memory service import in {path.name}: {module_name}")
                self.assertNotIn(
                    root_name,
                    forbidden_roots - {"memory"},
                    msg=f"{module_name} imported by {path.name}",
                )

    def test_fake_provider_deterministic_behavior(self):
        service = MemoryReasoningService(provider=StubMemoryReasoningProvider())
        result = service.evaluate("Why did we freeze v3.5?")
        self.assertEqual(result.decision.recall_query, "provider-generated recall query")
        self.assertEqual(result.decision.memory_ids, ["mem-provider-1"])

    def test_missing_provider_safe_behavior(self):
        config = ProviderConfig(enabled=False)
        service = MemoryReasoningService(
            intent_clarification=IntentClarificationService(
                goal_intake=GoalIntakeService(config=config),
            )
        )
        result = service.evaluate("Humne v3.5 ko freeze kyun kiya tha?")
        self.assertTrue(result.decision.memory_needed)
        self.assertIn(result.provider_status, {"unavailable", "unconfigured"})
        self.assertTrue(result.used_fallback)

    def test_demo_summary_shape(self):
        result = self._evaluate("Humne v3.5 ko freeze kyun kiya tha?")
        summary = format_memory_reasoning_summary(result)
        self.assertIn("memory_needed: true", summary)
        self.assertIn("recall_query:", summary)
        self.assertIn("influence:", summary)

    def _evaluate(self, raw_input: str, **kwargs):
        return MemoryReasoningService().evaluate(raw_input, **kwargs)


if __name__ == "__main__":
    unittest.main()
