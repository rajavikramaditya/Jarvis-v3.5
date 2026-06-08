import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.services.goal_artifact_harness import GoalArtifactHarness
from core.services.read_action_planner import ReadActionPlanner
from tests._deprecated_runtime_test_support import (
    enable_deprecated_runtime_for_tests,
    restore_deprecated_runtime_for_tests,
)
from tests.test_voice_boundaries import (
    ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
    VoiceBoundaryAstScanner,
)


FORBIDDEN_MODULES = {
    "main",
    "core.orchestrator",
    "core.conversation_state",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.services.runtime",
    "core.services.runtime_store",
    "core.services.runtime_link",
    "core.services.runtime_cli",
    "core.adapters.runtime",
    "core.services.voice_runtime_bridge",
    "core.adapters.voice_runtime",
    "core.services.tool_invoker",
    "core.services.execution_boundary",
}

FORBIDDEN_COMPLETION_CLAIMS = {
    "ok",
    "success",
    "tool_execution_complete",
    "verification_complete",
    "orchestrator_integration_complete",
    "task_execution_complete",
    "action_execution_complete",
    "planning_complete",
    "execution_complete",
}

GOAL_ARTIFACT_HARNESS_MODULE_PATHS = [
    "core/services/goal_artifact_harness.py",
]

MANUAL_OVERRIDE_MARKERS = (
    "READ_GOAL_OPERATIONS",
    "_resolve_read_operation",
    "_to_executable_read_action",
)


def setUpModule():
    enable_deprecated_runtime_for_tests()


def tearDownModule():
    restore_deprecated_runtime_for_tests()


def _goal_input(goal, path="sample.txt"):
    return {"goal": goal, "path": path}


class _TrackingPlanner(ReadActionPlanner):
    def __init__(self):
        super().__init__()
        self.plan_calls = 0
        self.last_goal_input = None

    def plan(self, goal_input):
        self.plan_calls += 1
        self.last_goal_input = dict(goal_input)
        return super().plan(goal_input)


class _HarnessWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.base = self.root / "workspace"
        self.outside = self.root / "outside"
        self.base.mkdir()
        self.outside.mkdir()
        self.planner = _TrackingPlanner()
        self.harness = GoalArtifactHarness(read_action_planner=self.planner)
        return {
            "root": self.root,
            "base": self.base,
            "outside": self.outside,
            "harness": self.harness,
            "planner": self.planner,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class GoalArtifactHarnessTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_planner_integration(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("planner body", encoding="utf-8")

            result = context["harness"].run(
                _goal_input("read_file", "sample.txt"),
                context["base"],
            )

            self.assertEqual(context["planner"].plan_calls, 1)
            self.assertEqual(
                context["planner"].last_goal_input,
                _goal_input("read_file", "sample.txt"),
            )
            self.assertTrue(result["verified"])
            self.assertEqual(
                result["artifact"]["evidence"]["action_kind"],
                "read_file",
            )

    def test_no_manual_override_path_remains(self):
        harness_source = (
            self.root / "core" / "services" / "goal_artifact_harness.py"
        ).read_text(encoding="utf-8")

        for marker in MANUAL_OVERRIDE_MARKERS:
            self.assertNotIn(marker, harness_source)

    def test_exists_end_to_end(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("exists body", encoding="utf-8")

            result = context["harness"].run(
                _goal_input("exists", "sample.txt"),
                context["base"],
            )

            self.assertEqual(result["service"], "goal_artifact_harness")
            self.assertEqual(result["goal"], "exists")
            self.assertTrue(result["executed"])
            self.assertTrue(result["verified"])
            self.assertEqual(result["plan"]["service"], "plan_draft")
            self.assertEqual(result["task"]["service"], "task_draft")
            self.assertEqual(result["action"]["service"], "action_materializer")
            self.assertTrue(result["artifact"]["verified"])
            self.assertTrue(result["artifact"]["evidence"]["provider_data"]["exists"])

    def test_read_file_end_to_end(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("read body", encoding="utf-8")

            result = context["harness"].run(
                _goal_input("read_file", "sample.txt"),
                context["base"],
            )

            self.assertTrue(result["verified"])
            self.assertEqual(
                result["artifact"]["evidence"]["provider_data"]["content"],
                "read body",
            )

    def test_list_folder_end_to_end(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "a.txt").write_text("a", encoding="utf-8")
            (context["base"] / "b.txt").write_text("b", encoding="utf-8")

            result = context["harness"].run(
                _goal_input("list_folder", ""),
                context["base"],
            )

            self.assertTrue(result["verified"])
            self.assertEqual(len(result["artifact"]["evidence"]["provider_data"]["items"]), 2)

    def test_unsupported_goal_fails_closed(self):
        with _HarnessWorkspace() as context:
            invalid_inputs = [
                None,
                "",
                [],
                {"path": "sample.txt"},
                {"goal": ""},
                {"goal": "write_file", "path": "sample.txt"},
                {"goal": "delete everything", "path": "sample.txt"},
            ]

            for goal_input in invalid_inputs:
                with self.subTest(goal_input=goal_input):
                    with self.assertRaises(ValueError):
                        context["harness"].run(goal_input, context["base"])

    def test_blocked_path_traversal_fails_closed_at_planner(self):
        with _HarnessWorkspace() as context:
            (context["outside"] / "secret.txt").write_text("secret", encoding="utf-8")

            with self.assertRaises(ValueError) as error:
                context["harness"].run(
                    _goal_input("read_file", "../outside/secret.txt"),
                    context["base"],
                )

            self.assertEqual(str(error.exception), "malformed_path")

    def test_failed_verification_preserves_evidence(self):
        with _HarnessWorkspace() as context:
            result = context["harness"].run(
                _goal_input("read_file", "missing.txt"),
                context["base"],
            )

            self.assertFalse(result["verified"])
            self.assertIn("verification_result", result["artifact"])
            self.assertIn("execution_result", result["artifact"])
            self.assertIn("evidence", result["artifact"])

    def test_evidence_preserved_through_vertical_slice(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("preserve slice", encoding="utf-8")

            result = context["harness"].run(
                _goal_input("read_file", "sample.txt"),
                context["base"],
            )

            self.assertEqual(
                result["artifact"]["evidence"]["provider_data"]["content"],
                "preserve slice",
            )
            self.assertEqual(
                result["artifact"]["evidence"]["action_kind"],
                "read_file",
            )

    def test_deterministic_outputs(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")
            goal_input = _goal_input("exists", "sample.txt")

            first = context["harness"].run(goal_input, context["base"])
            second = context["harness"].run(goal_input, context["base"])

            self.assertEqual(first["plan"]["draft"]["plan_id"], second["plan"]["draft"]["plan_id"])
            self.assertEqual(first["task"]["plan_id"], second["task"]["plan_id"])
            self.assertEqual(
                first["action"]["materialized_action_id"],
                second["action"]["materialized_action_id"],
            )
            self.assertEqual(first["artifact"]["artifact_id"], second["artifact"]["artifact_id"])

    def test_forbidden_imports(self):
        scanner = VoiceBoundaryAstScanner()
        violations = scanner.find_violations_matching(
            self.root,
            GOAL_ARTIFACT_HARNESS_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )
        self.assertEqual(violations, {})

    def test_importing_harness_does_not_import_forbidden_modules(self):
        for module_name in (
            {"core.services.goal_artifact_harness"} | FORBIDDEN_MODULES
        ):
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.goal_artifact_harness")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def test_no_persistence_side_effects(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")
            before = sorted(path.name for path in context["root"].iterdir())

            result = context["harness"].run(
                _goal_input("exists", "sample.txt"),
                context["base"],
            )

            after = sorted(path.name for path in context["root"].iterdir())
            self.assertEqual(before, after)
            self.assertFalse(result["plan"]["persisted"])
            self.assertFalse(result["task"]["persisted"])
            self.assertFalse(result["action"]["persisted"])

    def test_no_fake_success_claims(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")

            result = context["harness"].run(
                _goal_input("read_file", "sample.txt"),
                context["base"],
            )

            for claim in FORBIDDEN_COMPLETION_CLAIMS:
                self.assertNotIn(claim, result)

            self.assertFalse(result["plan"]["planning_complete"])
            self.assertFalse(result["task"]["task_execution_complete"])
            self.assertFalse(result["action"]["action_execution_complete"])

    def test_output_shape(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")

            result = context["harness"].run(
                _goal_input("read_file", "sample.txt"),
                context["base"],
            )
            round_trip = json.loads(json.dumps(result))

            self.assertEqual(
                sorted(round_trip.keys()),
                [
                    "action",
                    "artifact",
                    "executed",
                    "goal",
                    "plan",
                    "service",
                    "task",
                    "verified",
                ],
            )

    def test_missing_base_dir_fails_closed(self):
        with _HarnessWorkspace() as context:
            with self.assertRaises(ValueError) as error:
                context["harness"].run(_goal_input("exists", "sample.txt"), "")

            self.assertEqual(str(error.exception), "base_dir_required")


if __name__ == "__main__":
    unittest.main()
