import importlib
import json
import sys
import unittest
from pathlib import Path

from core.services.read_action_planner import ReadActionPlanner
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

READ_ACTION_PLANNER_MODULE_PATHS = [
    "core/services/read_action_planner.py",
]


def _goal_input(goal, path="sample.txt"):
    return {"goal": goal, "path": path}


class ReadActionPlannerTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.planner = ReadActionPlanner()

    def test_exists_planning(self):
        result = self.planner.plan(_goal_input("exists", "sample.txt"))

        self.assertEqual(result["service"], "read_action_planner")
        self.assertEqual(result["operation"], "exists")
        self.assertEqual(result["path"], "sample.txt")
        self.assertEqual(result["action_kind"], "exists")
        self.assertTrue(result["executable"])

    def test_read_file_planning(self):
        result = self.planner.plan(_goal_input("read_file", "notes.txt"))

        self.assertEqual(result["operation"], "read_file")
        self.assertEqual(result["action_kind"], "read_file")
        self.assertEqual(result["path"], "notes.txt")
        self.assertTrue(result["executable"])

    def test_list_folder_planning(self):
        result = self.planner.plan(_goal_input("list_folder", ""))

        self.assertEqual(result["operation"], "list_folder")
        self.assertEqual(result["action_kind"], "list_folder")
        self.assertEqual(result["path"], "")
        self.assertTrue(result["executable"])

    def test_unsupported_goal_fails_closed(self):
        unsupported = [
            {"goal": "write_file", "path": "sample.txt"},
            {"goal": "delete everything", "path": "sample.txt"},
            {"goal": "ask_user", "path": "sample.txt"},
        ]

        for goal_input in unsupported:
            with self.subTest(goal_input=goal_input):
                with self.assertRaises(ValueError) as error:
                    self.planner.plan(goal_input)

                self.assertEqual(str(error.exception), "unsupported_read_goal")

    def test_malformed_input_fails_closed(self):
        invalid_inputs = [
            None,
            "",
            [],
            {"path": "sample.txt"},
            {"goal": ""},
            {"goal": "read_file", "path": None},
            {"goal": "read_file", "path": 42},
            {"goal": "read_file"},
            {"goal": "exists", "path": ""},
            {"goal": "read_file", "path": "../outside/secret.txt"},
        ]

        for goal_input in invalid_inputs:
            with self.subTest(goal_input=goal_input):
                with self.assertRaises(ValueError):
                    self.planner.plan(goal_input)

    def test_deterministic_output(self):
        goal_input = _goal_input("read_file", "sample.txt")

        first = self.planner.plan(goal_input)
        second = self.planner.plan(goal_input)

        self.assertEqual(first, second)
        self.assertEqual(
            sorted(first.keys()),
            ["action_kind", "executable", "operation", "path", "service"],
        )

    def test_output_shape_json_serializable(self):
        result = self.planner.plan(_goal_input("exists", "sample.txt"))
        round_trip = json.loads(json.dumps(result))

        self.assertTrue(round_trip["executable"])

    def test_forbidden_imports(self):
        scanner = VoiceBoundaryAstScanner()
        violations = scanner.find_violations_matching(
            self.root,
            READ_ACTION_PLANNER_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )
        self.assertEqual(violations, {})

    def test_importing_planner_does_not_import_forbidden_modules(self):
        for module_name in (
            {"core.services.read_action_planner"} | FORBIDDEN_MODULES
        ):
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.read_action_planner")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())


if __name__ == "__main__":
    unittest.main()
