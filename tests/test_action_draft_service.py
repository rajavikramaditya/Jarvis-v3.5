import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import GoalRequest
from core.services.action_draft import (
    FORBIDDEN_ACTION_KINDS,
    READ_RISK_LEVEL,
    READ_SUGGEST_KIND,
    ActionDraftService,
)
from core.services.plan_draft import PlanDraftService
from core.services.task_draft import TaskDraftService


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
    "core.services.approvals",
    "core.services.approval_gate",
}

EXECUTION_CLAIM_KEYS = {
    "action_execution_complete",
    "task_execution_complete",
    "executed",
    "completed",
    "planning_complete",
    "tool_execution_complete",
    "verification_complete",
}


def _task_draft_output():
    plan_draft = PlanDraftService().draft_plan(
        GoalRequest(
            goal_id="goal-action-draft-1",
            title="Action draft goal",
            objective="Produce deterministic action drafts",
            constraints=["no execution"],
            acceptance_criteria=["first_criterion", "second_criterion"],
        ),
    )
    return TaskDraftService().draft_tasks(plan_draft)


class ActionDraftServiceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.service = ActionDraftService()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.temp_dir = Path(self._tmpdir.name)

    def test_valid_action_draft_generation(self):
        task_draft = _task_draft_output()
        result = self.service.draft_actions(task_draft)

        self.assertEqual(result["service"], "action_draft")
        self.assertEqual(result["plan_id"], "plan-draft-goal-action-draft-1")
        self.assertEqual(result["run_id"], "goal-action-draft-1")
        self.assertFalse(result["persisted"])
        self.assertFalse(result["action_execution_complete"])
        self.assertFalse(result["task_execution_complete"])
        self.assertEqual(len(result["actions"]), 2)

        first_task_id = "task-draft-plan-draft-goal-action-draft-1-0"
        first = result["actions"][0]
        self.assertEqual(first["action_id"], f"action-draft-{first_task_id}")
        self.assertEqual(first["task_id"], first_task_id)
        self.assertEqual(first["kind"], READ_SUGGEST_KIND)
        self.assertEqual(first["status"], "proposed")
        self.assertEqual(first["risk_level"], READ_RISK_LEVEL)
        self.assertEqual(first["summary"], "Suggest approach for: Draft task 1")
        self.assertFalse(first["executable"])
        self.assertFalse(first["executed"])
        self.assertFalse(first["requires_approval"])
        self.assertEqual(first["created_at"], f"action-draft-at-{first_task_id}")

    def test_invalid_input_fails_closed(self):
        invalid_inputs = [
            None,
            {},
            {"service": "task_draft"},
            {"service": "task_draft", "tasks": []},
            {
                "service": "task_draft",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "tasks": [{}],
                "task_execution_complete": False,
            },
            {
                "service": "task_draft",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "tasks": [
                    {
                        "task_id": "task-1",
                        "run_id": "run-1",
                        "title": "Task",
                        "description": "Desc",
                        "status": "ready",
                        "executable": False,
                        "completed": False,
                    },
                ],
                "task_execution_complete": False,
            },
            {
                "service": "task_draft",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "tasks": [
                    {
                        "task_id": "task-1",
                        "run_id": "run-1",
                        "title": "Task",
                        "description": "Desc",
                        "status": "draft",
                        "executable": True,
                        "completed": False,
                    },
                ],
                "task_execution_complete": False,
            },
            {
                "service": "task_draft",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "tasks": [
                    {
                        "task_id": "task-1",
                        "run_id": "run-1",
                        "title": "Task",
                        "description": "Desc",
                        "status": "draft",
                        "executable": False,
                        "completed": True,
                    },
                ],
                "task_execution_complete": False,
            },
            {
                "service": "task_draft",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "tasks": [
                    {
                        "task_id": "task-1",
                        "run_id": "run-1",
                        "title": "Task",
                        "description": "Desc",
                        "status": "draft",
                        "executable": False,
                        "completed": False,
                    },
                ],
                "task_execution_complete": True,
            },
            object(),
            42,
        ]

        for task_draft_output in invalid_inputs:
            with self.subTest(task_draft_output=task_draft_output):
                with self.assertRaises(ValueError):
                    self.service.draft_actions(task_draft_output)

    def test_action_draft_output_is_deterministic(self):
        task_draft = _task_draft_output()

        first = self.service.draft_actions(task_draft)
        second = self.service.draft_actions(task_draft)

        self.assertEqual(first, second)

    def test_action_draft_has_no_persistence_side_effects(self):
        marker = self.temp_dir / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(self.temp_dir.iterdir())

        self.service.draft_actions(_task_draft_output())

        after = set(self.temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_action_draft_service_has_no_forbidden_imports(self):
        source = (self.root / "core/services/action_draft.py").read_text(encoding="utf-8")
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]

        self.assertEqual(import_lines, [])
        joined_source = source
        self.assertNotIn("core.orchestrator", joined_source)
        self.assertNotIn("core.services.runtime", joined_source)
        self.assertNotIn("core.services.task_draft", joined_source)
        self.assertNotIn("ai.reasoning_engine", joined_source)

    def test_action_drafts_have_no_execution_claims(self):
        result = self.service.draft_actions(_task_draft_output())

        self.assertFalse(result["action_execution_complete"])
        self.assertFalse(result["task_execution_complete"])
        self.assertNotIn("success", result)
        self.assertNotIn("ok", result)

        for action in result["actions"]:
            with self.subTest(action_id=action["action_id"]):
                self.assertFalse(action["executed"])
                self.assertFalse(action["executable"])
                self.assertEqual(action["status"], "proposed")

    def test_action_drafts_do_not_propose_tool_shell_or_file_execution(self):
        result = self.service.draft_actions(_task_draft_output())

        for action in result["actions"]:
            with self.subTest(action_id=action["action_id"]):
                self.assertEqual(action["kind"], READ_SUGGEST_KIND)
                self.assertEqual(action["risk_level"], READ_RISK_LEVEL)
                self.assertNotIn(action["kind"], FORBIDDEN_ACTION_KINDS)
                self.assertNotIn("write", action["kind"])
                self.assertNotIn("shell", action["kind"])
                self.assertNotIn("file", action["kind"])

    def test_one_action_per_draft_task(self):
        task_draft = _task_draft_output()
        result = self.service.draft_actions(task_draft)

        task_ids = [task["task_id"] for task in task_draft["tasks"]]
        action_task_ids = [action["task_id"] for action in result["actions"]]

        self.assertEqual(action_task_ids, task_ids)
        self.assertEqual(len(result["actions"]), len(task_draft["tasks"]))

    def test_importing_action_draft_does_not_import_forbidden_modules(self):
        for module_name in {"core.services.action_draft"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.action_draft")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())


if __name__ == "__main__":
    unittest.main()
