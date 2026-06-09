import ast
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
from core.services.v4.research_evidence_source import (
    ConflictingResearchEvidenceSource,
    EmptyResearchEvidenceSource,
    StaticResearchEvidenceSource,
)
from core.services.v4.research_workflow import (
    ResearchWorkflowService,
    build_research_scope,
    build_subquestions,
    compare_evidence,
    format_research_summary,
    is_research_goal,
    requires_current_facts,
    research_exit_code,
)
from core.services.v4.runtime_bridge import V4RuntimeBridgeService
from core.services.v4.text_cli import v4_cli_main


class V4ResearchWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.service = ResearchWorkflowService()
        self.bridge = V4RuntimeBridgeService(outcome_runner=None)

    def test_research_goal_invokes_workflow(self):
        result = self.service.run(
            "Research karke batao best model provider strategy kya hogi.",
            bridge_result=self._bridge("Research karke batao best model provider strategy kya hogi."),
        )
        self.assertEqual(result.status, "ready")

    def test_scope_is_defined(self):
        question = "Research karke batao best model provider strategy kya hogi."
        scope = build_research_scope(question)
        self.assertIn("provider", scope.lower())
        result = self.service.run(question, bridge_result=self._bridge(question))
        self.assertTrue(result.research_scope)

    def test_subquestions_generated(self):
        question = "Research karke batao best model provider strategy kya hogi."
        subquestions = build_subquestions(question)
        self.assertGreaterEqual(len(subquestions), 4)
        joined = " ".join(subquestions).lower()
        self.assertIn("cost", joined)
        self.assertIn("latency", joined)
        self.assertIn("fallback", joined)

    def test_source_backed_answer_preserves_citations(self):
        result = self.service.run(
            "Research karke batao best model provider strategy kya hogi.",
            bridge_result=self._bridge("Research karke batao best model provider strategy kya hogi."),
        )
        self.assertGreaterEqual(len(result.evidence_items), 2)
        self.assertGreaterEqual(len(result.citations), 2)
        for cite in result.citations:
            self.assertIn("source_id", cite)
            self.assertIn("url_or_path", cite)
            self.assertIn("retrieved_at", cite)

    def test_insufficient_evidence_returns_safe_result(self):
        service = ResearchWorkflowService(evidence_source=EmptyResearchEvidenceSource())
        result = service.run(
            "Research compare provider options.",
            bridge_result=self._bridge("Research compare provider options."),
        )
        self.assertEqual(result.status, "insufficient_evidence")
        self.assertIsNone(result.synthesis)

    def test_conflicting_sources_reported(self):
        service = ResearchWorkflowService(evidence_source=ConflictingResearchEvidenceSource())
        result = service.run(
            "Research aaj ka cheapest AI provider kaun sa hai?",
            bridge_result=self._bridge("Research aaj ka cheapest AI provider kaun sa hai?"),
        )
        self.assertEqual(result.status, "conflicting_evidence")
        self.assertTrue(result.conflict_detected)
        self.assertTrue(result.conflict_summary)

    def test_stale_information_risk_detected(self):
        result = self.service.run(
            "Aaj ka best cheapest AI provider kaun sa hai?",
            bridge_result=self._bridge("Aaj ka best cheapest AI provider kaun sa hai?"),
        )
        self.assertTrue(result.stale_information_risk)
        self.assertEqual(result.status, "insufficient_evidence")

    def test_current_facts_require_retrieval(self):
        self.assertTrue(requires_current_facts("Aaj ka best cheapest AI provider kaun sa hai?"))
        result = self.service.run(
            "Aaj ka best cheapest AI provider kaun sa hai?",
            bridge_result=self._bridge("Aaj ka best cheapest AI provider kaun sa hai?"),
        )
        self.assertEqual(result.status, "insufficient_evidence")
        self.assertIn("retrieval", result.recommendation.lower())

    def test_model_only_answer_rejected_for_current_facts(self):
        result = self.service.run(
            "What is the cheapest AI provider today?",
            bridge_result=self._bridge("What is the cheapest AI provider today?"),
        )
        self.assertEqual(result.status, "insufficient_evidence")
        self.assertIsNone(result.synthesis)

    def test_citation_preservation(self):
        items = StaticResearchEvidenceSource().retrieve("q", [])
        comparison = compare_evidence(items)
        self.assertIn("evidence_1", comparison)
        self.assertIn("evidence_2", comparison)

    def test_uncertainty_stated(self):
        result = self.service.run(
            "Research karke batao best model provider strategy kya hogi.",
            bridge_result=self._bridge("Research karke batao best model provider strategy kya hogi."),
        )
        self.assertTrue(result.uncertainty)

    def test_recommendation_present(self):
        result = self.service.run(
            "Research karke batao best model provider strategy kya hogi.",
            bridge_result=self._bridge("Research karke batao best model provider strategy kya hogi."),
        )
        self.assertIn("fallback", result.recommendation.lower())

    def test_source_comparison_included(self):
        result = self.service.run(
            "Research karke batao best model provider strategy kya hogi.",
            bridge_result=self._bridge("Research karke batao best model provider strategy kya hogi."),
        )
        self.assertIn("evidence_1", result.source_comparison)

    def test_static_evidence_source_offline(self):
        source = StaticResearchEvidenceSource()
        self.assertTrue(source.available)
        items = source.retrieve("offline", [])
        self.assertGreaterEqual(len(items), 2)

    def test_no_real_network_required(self):
        module_path = __import__("pathlib").Path(__file__).resolve().parents[1]
        for name in ("research_workflow.py", "research_evidence_source.py"):
            source = (module_path / "core" / "services" / "v4" / name).read_text(encoding="utf-8")
            self.assertNotIn("urllib.request.urlopen", source)
            self.assertNotIn("requests.", source)

    def test_no_api_key_required(self):
        result = self.service.run(
            "Research karke batao best model provider strategy kya hogi.",
            bridge_result=self._bridge("Research karke batao best model provider strategy kya hogi."),
        )
        self.assertEqual(result.status, "ready")

    def test_non_research_casual_query_not_needed(self):
        result = self.service.run(
            "Python list kya hoti hai?",
            bridge_result=self._bridge("Python list kya hoti hai?"),
        )
        self.assertEqual(result.status, "not_needed")

    def test_hindi_research_case(self):
        result = self.service.run(
            "Research karke batao best model provider strategy kya hogi.",
            bridge_result=self._bridge("Research karke batao best model provider strategy kya hogi."),
        )
        self.assertEqual(result.status, "ready")

    def test_hinglish_research_case(self):
        result = self.service.run(
            "Research karke provider strategy compare karo.",
            bridge_result=self._bridge("Research karke provider strategy compare karo."),
        )
        self.assertIn(result.status, {"ready", "insufficient_evidence"})

    def test_english_research_case(self):
        result = self.service.run(
            "Research the best model provider strategy for JARVIS.",
            bridge_result=self._bridge("Research the best model provider strategy for JARVIS."),
        )
        self.assertEqual(result.status, "ready")

    def test_cli_shows_research_summary(self):
        out = self._run_v4("Research karke batao best model provider strategy kya hogi.")
        self.assertIn("Research status: ready", out)
        self.assertIn("Research scope:", out)
        self.assertIn("Subquestions:", out)
        self.assertIn("Citations:", out)
        self.assertIn("Uncertainty:", out)

    def test_cli_insufficient_evidence_exit_code(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(["Aaj ka best cheapest AI provider kaun sa hai?"])
        self.assertEqual(code, 1)
        self.assertIn("Research status: insufficient_evidence", stdout.getvalue())

    def test_cli_casual_not_needed(self):
        out = self._run_v4("Python list kya hoti hai?")
        self.assertIn("research_workflow: not_needed", out)

    def test_no_memory_writes(self):
        module_path = __import__("pathlib").Path(__file__).resolve().parents[1]
        for name in ("research_workflow.py", "research_evidence_source.py"):
            source = (module_path / "core" / "services" / "v4" / name).read_text(encoding="utf-8").lower()
            self.assertNotIn("store_memory", source)

    def test_no_destructive_tool_execution(self):
        module_path = __import__("pathlib").Path(__file__).resolve().parents[1] / "core" / "services" / "v4"
        forbidden = ("ToolExecutor", "subprocess", "ReadAction")
        for path in module_path.glob("research*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    imports.add(node.module.split(".")[-1])
            for token in forbidden:
                self.assertNotIn(token, path.read_text(encoding="utf-8"))

    def test_v35_cli_compatibility(self):
        main = __import__("importlib").import_module("main")
        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            code = main.main(["run-goal", "read_file", "sample.txt", "--base-dir", "."])
        cli_main.assert_called_once()
        self.assertEqual(code, 0)

    def test_is_research_goal_markers(self):
        self.assertTrue(is_research_goal("Research provider strategy"))
        self.assertFalse(is_research_goal("Python list kya hoti hai?", goal_type="casual_answer"))

    def test_research_exit_codes(self):
        ready = self.service.run(
            "Research provider strategy",
            bridge_result=self._bridge("Research provider strategy"),
        )
        self.assertEqual(research_exit_code(ready), 0)
        insufficient = ResearchWorkflowService(
            evidence_source=EmptyResearchEvidenceSource(),
        ).run(
            "Research provider strategy",
            bridge_result=self._bridge("Research provider strategy"),
        )
        self.assertEqual(research_exit_code(insufficient), 1)

    def test_format_summary_not_needed(self):
        result = self.service.run(
            "Python list kya hoti hai?",
            bridge_result=self._bridge("Python list kya hoti hai?"),
        )
        self.assertEqual(format_research_summary(result), "research_workflow: not_needed")

    def _bridge(self, goal: str) -> V4RuntimeBridgeResult:
        return self.bridge.bridge(goal, execute_runtime=False)

    def _run_v4(self, goal: str) -> str:
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main([goal])
        self.assertEqual(code, 0)
        return stdout.getvalue()


if __name__ == "__main__":
    unittest.main()
