import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import GoalRequest
from core.services.runtime_goal_artifact_harness import RuntimeGoalArtifactHarness
from core.services.runtime_link import RuntimeLinkConfig
from core.services.runtime_store import RuntimeStore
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
    "core.services.voice_runtime_bridge",
    "core.adapters.voice_runtime",
    "core.services.tool_invoker",
    "core.services.execution_boundary",
}

RUNTIME_GOAL_ARTIFACT_HARNESS_MODULE_PATHS = [
    "core/services/runtime_goal_artifact_harness.py",
]


def setUpModule():
    enable_deprecated_runtime_for_tests()


def tearDownModule():
    restore_deprecated_runtime_for_tests()


def _goal_request(objective="read_file", path="sample.txt", **overrides):
    goal = GoalRequest(
        goal_id=overrides.pop("goal_id", "goal-runtime-artifact-1"),
        title=overrides.pop("title", "Runtime goal artifact harness"),
        objective=objective,
        constraints=overrides.pop("constraints", []),
        acceptance_criteria=overrides.pop("acceptance_criteria", ["artifact produced"]),
    )
    object.__setattr__(goal, "metadata", {"path": path})
    return goal


def _goal_dict(objective="read_file", path="sample.txt"):
    return {
        "goal_id": "goal-runtime-artifact-dict-1",
        "title": "Dict runtime goal",
        "objective": objective,
        "constraints": [],
        "acceptance_criteria": ["artifact produced"],
        "metadata": {"path": path},
    }


class _HarnessWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.base = self.root / "workspace"
        self.base.mkdir()
        self.store_path = self.root / "runtime_state.json"
        self.config = RuntimeLinkConfig(store_path=self.store_path)
        self.harness = RuntimeGoalArtifactHarness()
        return {
            "root": self.root,
            "base": self.base,
            "store_path": self.store_path,
            "config": self.config,
            "harness": self.harness,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class RuntimeGoalArtifactHarnessTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_goal_request_with_metadata_path_returns_persisted_run_and_artifact(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("runtime harness body", encoding="utf-8")
            goal = _goal_request()

            result = context["harness"].run(context["config"], goal, context["base"])

            self.assertEqual(result["service"], "runtime_goal_artifact_harness")
            self.assertEqual(result["goal_id"], "goal-runtime-artifact-1")
            self.assertEqual(result["run_id"], "goal-runtime-artifact-1")
            self.assertTrue(result["runtime_submission"]["ok"])
            self.assertTrue(result["executed"])
            self.assertTrue(result["verified"])
            self.assertEqual(
                result["artifact_result"]["artifact"]["evidence"]["provider_data"]["content"],
                "runtime harness body",
            )

            persisted = RuntimeStore(context["store_path"]).get_run(result["run_id"])
            self.assertIsNotNone(persisted)
            self.assertEqual(persisted.status, "pending")

    def test_dict_goal_with_metadata_path_returns_persisted_run_and_artifact(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("dict runtime body", encoding="utf-8")

            result = context["harness"].run(
                context["config"],
                _goal_dict(),
                context["base"],
            )

            self.assertEqual(result["goal_id"], "goal-runtime-artifact-dict-1")
            self.assertTrue(result["verified"])
            self.assertEqual(
                result["artifact_result"]["artifact"]["evidence"]["provider_data"]["content"],
                "dict runtime body",
            )

    def test_missing_path_fails_closed(self):
        with _HarnessWorkspace() as context:
            goal = GoalRequest(
                goal_id="goal-no-path",
                title="No path",
                objective="read_file",
                constraints=[],
                acceptance_criteria=["artifact"],
            )

            with self.assertRaises(ValueError) as error:
                context["harness"].run(context["config"], goal, context["base"])

            self.assertEqual(str(error.exception), "metadata_path_required")
            self.assertFalse(context["store_path"].exists())

    def test_missing_base_dir_fails_closed(self):
        with _HarnessWorkspace() as context:
            with self.assertRaises(ValueError) as error:
                context["harness"].run(context["config"], _goal_request(), "")

            self.assertEqual(str(error.exception), "base_dir_required")
            self.assertFalse(context["store_path"].exists())

    def test_run_persists_without_plan_task_action_persistence(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")

            context["harness"].run(context["config"], _goal_request(), context["base"])

            state = json.loads(context["store_path"].read_text(encoding="utf-8"))
            self.assertEqual(len(state["runs"]), 1)
            self.assertEqual(state["plans"], [])
            self.assertEqual(state["tasks"], [])
            self.assertEqual(state["actions"], [])
            self.assertEqual(state["artifacts"], [])

    def test_run_status_not_marked_complete(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")

            result = context["harness"].run(context["config"], _goal_request(), context["base"])

            self.assertEqual(result["runtime_submission"]["run_status"], "pending")
            persisted = RuntimeStore(context["store_path"]).get_run(result["run_id"])
            self.assertEqual(persisted.status, "pending")

    def test_evidence_preserved(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("preserve runtime", encoding="utf-8")

            result = context["harness"].run(context["config"], _goal_request(), context["base"])

            artifact = result["artifact_result"]["artifact"]
            self.assertEqual(
                artifact["evidence"]["provider_data"]["content"],
                "preserve runtime",
            )
            self.assertIn("execution_result", artifact)
            self.assertIn("verification_result", artifact)

    def test_forbidden_imports(self):
        scanner = VoiceBoundaryAstScanner()
        violations = scanner.find_violations_matching(
            self.root,
            RUNTIME_GOAL_ARTIFACT_HARNESS_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )
        self.assertEqual(violations, {})

    def test_importing_harness_does_not_import_forbidden_modules(self):
        for module_name in (
            {"core.services.runtime_goal_artifact_harness"} | FORBIDDEN_MODULES
        ):
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.runtime_goal_artifact_harness")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def test_deterministic_output(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")
            goal = _goal_request()

            first = context["harness"].run(context["config"], goal, context["base"])
            second = context["harness"].run(
                RuntimeLinkConfig(store_path=context["store_path"]),
                goal,
                context["base"],
            )

            self.assertEqual(first["run_id"], second["run_id"])
            self.assertEqual(
                first["artifact_result"]["artifact"]["artifact_id"],
                second["artifact_result"]["artifact"]["artifact_id"],
            )

            round_trip = json.loads(json.dumps(first))
            self.assertEqual(
                sorted(round_trip.keys()),
                [
                    "artifact_result",
                    "executed",
                    "goal_id",
                    "run_id",
                    "runtime_submission",
                    "service",
                    "verified",
                ],
            )


if __name__ == "__main__":
    unittest.main()
