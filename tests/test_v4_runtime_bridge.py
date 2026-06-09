import ast
import tempfile
import unittest
from pathlib import Path

from core.services.v4.runtime_bridge import V4RuntimeBridgeService, format_runtime_bridge_summary
from core.services.v4.runtime_request_mapper import AUTHORITATIVE_ENTRY


class V4RuntimeBridgeTests(unittest.TestCase):
    def test_natural_goal_creates_v4_pipeline_result(self):
        result = self._bridge("Jarvis, mere project ka next best step batao.")
        self.assertIn(result.status, {"ready", "submitted"})
        self.assertEqual(result.goal_intake_summary["goal_type"], "project_planning")
        self.assertIsNotNone(result.plan_summary)

    def test_valid_plan_maps_to_v35_compatible_request(self):
        result = self._bridge("Jarvis, mere project ka next best step batao.")
        payload = result.v35_payload
        self.assertIsNotNone(payload)
        self.assertEqual(payload.authoritative_entry, AUTHORITATIVE_ENTRY)
        self.assertIn("goal", payload.goal_input)
        self.assertIn("path", payload.goal_input)
        self.assertTrue(payload.goal_request["acceptance_criteria"])

    def test_success_criteria_preserved_in_runtime_payload(self):
        result = self._bridge("Jarvis, mere project ka next best step batao.")
        bridge_meta = result.v35_payload.planning_context["v4_bridge"]
        self.assertGreaterEqual(len(bridge_meta["success_criteria"]), 2)
        self.assertEqual(
            bridge_meta["success_criteria"],
            result.v35_payload.goal_request["acceptance_criteria"],
        )

    def test_verification_strategy_preserved_in_runtime_payload(self):
        result = self._bridge("Jarvis, mere project ka next best step batao.")
        bridge_meta = result.v35_payload.planning_context["v4_bridge"]
        self.assertIn("verification_strategy", bridge_meta)
        self.assertTrue(bridge_meta["verification_strategy"]["evidence_required"])

    def test_risk_level_preserved(self):
        result = self._bridge("Jarvis, mere project ka next best step batao.")
        self.assertEqual(result.plan_summary["risk_level"], "read")
        self.assertEqual(
            result.v35_payload.planning_context["v4_bridge"]["risk_level"],
            "read",
        )

    def test_approval_requirement_preserved(self):
        result = self._bridge("Code me issue dhundo aur fix proposal do.")
        self.assertTrue(result.approval_required)
        self.assertTrue(result.v35_payload.planning_context["v4_bridge"]["approval_required"])

    def test_blocked_clarification_does_not_call_runtime(self):
        runner = _RecordingRunner()
        result = V4RuntimeBridgeService(outcome_runner=runner).bridge(
            "Delete old files from the repo.",
            base_dir=".",
            execute_runtime=True,
        )
        self.assertEqual(result.status, "blocked")
        self.assertFalse(result.runtime_called)
        self.assertEqual(runner.calls, [])

    def test_invalid_plan_rejected_before_runtime(self):
        runner = _RecordingRunner()

        def _reject_mapper(*args, **kwargs):
            raise ValueError("missing_evidence_required")

        service = V4RuntimeBridgeService(
            outcome_runner=runner,
            request_mapper=_reject_mapper,
        )
        result = service.bridge(
            "Jarvis, mere project ka next best step batao.",
            base_dir=".",
            execute_runtime=True,
        )
        self.assertEqual(result.status, "rejected")
        self.assertFalse(result.runtime_called)
        self.assertEqual(runner.calls, [])

    def test_risky_delete_request_blocked(self):
        result = self._bridge("Delete old files from the repo.")
        self.assertEqual(result.status, "blocked")
        self.assertIsNotNone(result.required_clarification)
        self.assertFalse(result.runtime_called)

    def test_runtime_failure_returns_structured_failure(self):
        runner = _RecordingRunner(error=ValueError("unsupported_read_goal"))
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "PROJECT_STATUS.md").write_text("status", encoding="utf-8")
            result = V4RuntimeBridgeService(outcome_runner=runner).bridge(
                "Jarvis, mere project ka next best step batao.",
                base_dir=tmp,
                store_path=str(Path(tmp) / "store.json"),
                memory_path=str(Path(tmp) / "memory.json"),
                execute_runtime=True,
            )
        self.assertEqual(result.status, "failed")
        self.assertTrue(result.runtime_called)
        self.assertEqual(result.failure_reason, "unsupported_read_goal")

    def test_runtime_adapter_called_only_through_bridge_path(self):
        runner = _RecordingRunner(
            outcome={"authoritative_entry": AUTHORITATIVE_ENTRY, "completed": True, "verified": True, "run": {"run_id": "r1", "status": "completed"}},
        )
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "PROJECT_STATUS.md").write_text("status", encoding="utf-8")
            result = V4RuntimeBridgeService(outcome_runner=runner).bridge(
                "Jarvis, mere project ka next best step batao.",
                base_dir=tmp,
                store_path=str(Path(tmp) / "store.json"),
                memory_path=str(Path(tmp) / "memory.json"),
                execute_runtime=True,
            )
        self.assertEqual(result.status, "submitted")
        self.assertEqual(len(runner.calls), 1)
        self.assertEqual(runner.calls[0]["entry"], AUTHORITATIVE_ENTRY)

    def test_no_direct_tool_execution(self):
        module_path = Path(__file__).resolve().parents[1] / "core" / "services" / "v4"
        forbidden = ("ToolExecutor", "ReadAction", "subprocess", "ActionEvidenceHarness")
        for name in ("runtime_bridge.py", "runtime_request_mapper.py"):
            source = (module_path / name).read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, source, msg=f"{token} in {name}")

    def test_no_direct_memory_writes(self):
        module_path = Path(__file__).resolve().parents[1] / "core" / "services" / "v4"
        for name in ("runtime_bridge.py", "runtime_request_mapper.py"):
            source = (module_path / name).read_text(encoding="utf-8").lower()
            self.assertNotIn("store_memory", source)
            self.assertNotIn(".write(", source)

    def test_no_competing_runtime_path(self):
        module_path = Path(__file__).resolve().parents[1] / "core" / "services" / "v4"
        forbidden_roots = {
            "runtime_lifecycle_orchestrator",
            "agentruntime",
            "runtime_cli",
        }
        for path in module_path.glob("runtime*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    imports.add(node.module.split(".")[-1].lower())
            for root in forbidden_roots:
                self.assertNotIn(root, imports, msg=f"{root} imported by {path.name}")

    def test_no_v35_behavior_regression_marker(self):
        self.assertEqual(V4RuntimeBridgeService.AUTHORITATIVE_ENTRY, "run_goal_outcome")

    def test_hindi_natural_goal_bridge_case(self):
        result = self._bridge("Jarvis, mere project ka next best step batao.")
        self.assertIn(result.status, {"ready", "submitted", "blocked"})
        self.assertIsNotNone(result.goal_intake_summary)

    def test_hinglish_natural_goal_bridge_case(self):
        result = self._bridge("Project ka next best step batao.")
        self.assertIn(result.status, {"ready", "submitted"})

    def test_english_natural_goal_bridge_case(self):
        result = self._bridge("What is the next safe checkpoint for JARVIS v4?")
        self.assertIn(result.status, {"ready", "submitted", "blocked"})

    def test_project_planning_bridge_case(self):
        result = self._bridge("Jarvis, mere project ka next best step batao.")
        self.assertEqual(result.goal_intake_summary["goal_type"], "project_planning")
        self.assertTrue(result.verification_required)

    def test_coding_plan_preserves_approval_requirement(self):
        result = self._bridge("Code me issue dhundo aur fix proposal do.")
        self.assertTrue(result.approval_required)
        self.assertFalse(result.runtime_called)

    def test_research_plan_preserves_citation_verification(self):
        result = self._bridge("Research karke batao best model provider strategy kya hogi.")
        self.assertIn("citations", result.plan_summary["evidence_required"])
        self.assertFalse(result.runtime_called)

    def test_casual_answer_creates_minimal_safe_payload(self):
        result = self._bridge("Python list kya hoti hai?")
        self.assertEqual(result.status, "ready")
        self.assertIsNotNone(result.v35_payload)
        self.assertFalse(result.v35_payload.runtime_eligible)
        self.assertFalse(result.runtime_called)

    def test_demo_summary_shape(self):
        result = self._bridge("Jarvis, mere project ka next best step batao.")
        summary = format_runtime_bridge_summary(result)
        self.assertIn("bridge_status:", summary)
        self.assertIn("runtime_called:", summary)

    def _bridge(self, raw_goal: str):
        return V4RuntimeBridgeService(outcome_runner=_RecordingRunner()).bridge(
            raw_goal,
            execute_runtime=False,
        )


class _RecordingRunner:
    def __init__(self, *, outcome=None, error=None):
        self.outcome = outcome
        self.error = error
        self.calls = []

    def __call__(self, goal_input, base_dir, **kwargs):
        self.calls.append(
            {
                "goal_input": goal_input,
                "base_dir": base_dir,
                "kwargs": kwargs,
                "entry": AUTHORITATIVE_ENTRY,
            }
        )
        if self.error is not None:
            raise self.error
        return self.outcome or {
            "authoritative_entry": AUTHORITATIVE_ENTRY,
            "completed": True,
            "verified": True,
            "run": {"run_id": "run-test", "status": "completed"},
        }


if __name__ == "__main__":
    unittest.main()
