import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import GoalRequest, RunRecord
from core.services.goal_artifact_runtime_adapter import GoalArtifactRuntimeAdapter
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

GOAL_ARTIFACT_RUNTIME_ADAPTER_MODULE_PATHS = [
    "core/services/goal_artifact_runtime_adapter.py",
]


def setUpModule():
    enable_deprecated_runtime_for_tests()


def tearDownModule():
    restore_deprecated_runtime_for_tests()


def _goal_request(objective="read_file", path="sample.txt", **overrides):
    goal = GoalRequest(
        goal_id=overrides.pop("goal_id", "goal-runtime-adapter-1"),
        title=overrides.pop("title", "Runtime adapter goal"),
        objective=objective,
        constraints=overrides.pop("constraints", []),
        acceptance_criteria=overrides.pop("acceptance_criteria", ["artifact produced"]),
    )
    object.__setattr__(goal, "metadata", {"path": path, **overrides.pop("metadata_extra", {})})
    return goal


def _run_record(objective="exists", path="sample.txt", **overrides):
    run = RunRecord(
        run_id=overrides.pop("run_id", "run-runtime-adapter-1"),
        title=overrides.pop("title", "Runtime adapter run"),
        objective=objective,
        status=overrides.pop("status", "pending"),
        created_at=overrides.pop("created_at", "run-created-at"),
        updated_at=overrides.pop("updated_at", "run-updated-at"),
    )
    object.__setattr__(run, "metadata", {"path": path})
    return run


def _goal_dict(objective="read_file", path="sample.txt"):
    return {
        "goal_id": "goal-dict-adapter-1",
        "title": "Dict goal",
        "objective": objective,
        "constraints": [],
        "acceptance_criteria": ["artifact produced"],
        "metadata": {"path": path},
    }


class _AdapterWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.base = self.root / "workspace"
        self.base.mkdir()
        self.adapter = GoalArtifactRuntimeAdapter()
        return {
            "root": self.root,
            "base": self.base,
            "adapter": self.adapter,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class GoalArtifactRuntimeAdapterTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_goal_request_with_metadata_path_returns_artifact(self):
        with _AdapterWorkspace() as context:
            (context["base"] / "sample.txt").write_text("goal request body", encoding="utf-8")
            goal = _goal_request()

            result = context["adapter"].run(goal, context["base"])

            self.assertEqual(result["service"], "goal_artifact_runtime_adapter")
            self.assertEqual(result["goal_id"], "goal-runtime-adapter-1")
            self.assertIsNone(result["run_id"])
            self.assertTrue(result["executed"])
            self.assertTrue(result["verified"])
            self.assertTrue(result["artifact"]["verified"])
            self.assertEqual(
                result["artifact"]["evidence"]["provider_data"]["content"],
                "goal request body",
            )

    def test_run_record_with_metadata_path_returns_artifact(self):
        with _AdapterWorkspace() as context:
            (context["base"] / "sample.txt").write_text("run record body", encoding="utf-8")
            run = _run_record()

            result = context["adapter"].run(run, context["base"])

            self.assertEqual(result["run_id"], "run-runtime-adapter-1")
            self.assertIsNone(result["goal_id"])
            self.assertTrue(result["verified"])
            self.assertTrue(result["artifact"]["evidence"]["provider_data"]["exists"])

    def test_dict_goal_request_with_metadata_path_returns_artifact(self):
        with _AdapterWorkspace() as context:
            (context["base"] / "sample.txt").write_text("dict goal body", encoding="utf-8")

            result = context["adapter"].run(_goal_dict(), context["base"])

            self.assertEqual(result["goal_id"], "goal-dict-adapter-1")
            self.assertTrue(result["verified"])
            self.assertEqual(
                result["artifact"]["evidence"]["provider_data"]["content"],
                "dict goal body",
            )

    def test_missing_path_fails_closed(self):
        with _AdapterWorkspace() as context:
            goal = GoalRequest(
                goal_id="goal-no-path",
                title="No path goal",
                objective="read_file",
                constraints=[],
                acceptance_criteria=["artifact"],
            )

            with self.assertRaises(ValueError) as error:
                context["adapter"].run(goal, context["base"])

            self.assertEqual(str(error.exception), "metadata_path_required")

    def test_unsupported_goal_fails_closed(self):
        with _AdapterWorkspace() as context:
            goal = _goal_request(objective="write_file")

            with self.assertRaises(ValueError) as error:
                context["adapter"].run(goal, context["base"])

            self.assertEqual(str(error.exception), "unsupported_read_goal")

    def test_no_runtime_store_mutation(self):
        with _AdapterWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")
            before = sorted(path.name for path in context["root"].iterdir())

            context["adapter"].run(_goal_request(), context["base"])

            after = sorted(path.name for path in context["root"].iterdir())
            self.assertEqual(before, after)

        self.assertNotIn("core.services.runtime_store", sys.modules)

    def test_forbidden_imports(self):
        scanner = VoiceBoundaryAstScanner()
        violations = scanner.find_violations_matching(
            self.root,
            GOAL_ARTIFACT_RUNTIME_ADAPTER_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )
        self.assertEqual(violations, {})

    def test_importing_adapter_does_not_import_forbidden_modules(self):
        for module_name in (
            {"core.services.goal_artifact_runtime_adapter"} | FORBIDDEN_MODULES
        ):
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.goal_artifact_runtime_adapter")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def test_evidence_preserved(self):
        with _AdapterWorkspace() as context:
            (context["base"] / "sample.txt").write_text("preserve adapter", encoding="utf-8")

            result = context["adapter"].run(_goal_request(), context["base"])

            self.assertEqual(
                result["artifact"]["evidence"]["provider_data"]["content"],
                "preserve adapter",
            )
            self.assertIn("execution_result", result["artifact"])
            self.assertIn("verification_result", result["artifact"])

    def test_deterministic_output(self):
        with _AdapterWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")
            subject = _goal_request()

            first = context["adapter"].run(subject, context["base"])
            second = context["adapter"].run(subject, context["base"])

            self.assertEqual(first["artifact"]["artifact_id"], second["artifact"]["artifact_id"])
            self.assertEqual(first["goal_id"], second["goal_id"])

            round_trip = json.loads(json.dumps(first))
            self.assertEqual(
                sorted(round_trip.keys()),
                ["artifact", "executed", "goal_id", "run_id", "service", "verified"],
            )

    def test_list_folder_with_empty_metadata_path(self):
        with _AdapterWorkspace() as context:
            (context["base"] / "a.txt").write_text("a", encoding="utf-8")
            goal = _goal_request(objective="list_folder", path="")

            result = context["adapter"].run(goal, context["base"])

            self.assertTrue(result["verified"])
            self.assertEqual(len(result["artifact"]["evidence"]["provider_data"]["items"]), 1)

    def test_invalid_subject_fails_closed(self):
        with _AdapterWorkspace() as context:
            for subject in (None, "", [], object()):
                with self.subTest(subject=subject):
                    with self.assertRaises(ValueError):
                        context["adapter"].run(subject, context["base"])


if __name__ == "__main__":
    unittest.main()
