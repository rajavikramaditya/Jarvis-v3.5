import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import GoalRequest, RunRecord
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
}


def _plan_draft_output():
    plan_service = PlanDraftService()
    return plan_service.draft_plan(
        GoalRequest(
            goal_id="goal-task-draft-1",
            title="Task draft goal",
            objective="Produce deterministic task drafts",
            constraints=["no execution"],
            acceptance_criteria=["first_criterion", "second_criterion"],
        ),
    )


class TaskDraftServiceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.service = TaskDraftService()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.temp_dir = Path(self._tmpdir.name)

    def test_valid_task_draft_generation(self):
        plan_draft = _plan_draft_output()
        result = self.service.draft_tasks(plan_draft)

        self.assertEqual(result["service"], "task_draft")
        self.assertEqual(result["plan_id"], "plan-draft-goal-task-draft-1")
        self.assertEqual(result["run_id"], "goal-task-draft-1")
        self.assertFalse(result["persisted"])
        self.assertFalse(result["task_execution_complete"])
        self.assertEqual(len(result["tasks"]), 2)

        first = result["tasks"][0]
        self.assertEqual(first["task_id"], "task-draft-plan-draft-goal-task-draft-1-0")
        self.assertEqual(first["plan_id"], "plan-draft-goal-task-draft-1")
        self.assertEqual(first["run_id"], "goal-task-draft-1")
        self.assertEqual(first["title"], "Draft task 1")
        self.assertEqual(first["description"], "first_criterion")
        self.assertEqual(first["status"], "draft")
        self.assertEqual(first["priority"], 1)
        self.assertEqual(first["depends_on"], [])
        self.assertEqual(first["acceptance_criteria"], ["first_criterion"])
        self.assertFalse(first["executable"])
        self.assertFalse(first["completed"])

        second = result["tasks"][1]
        self.assertEqual(second["task_id"], "task-draft-plan-draft-goal-task-draft-1-1")
        self.assertEqual(second["depends_on"], [first["task_id"]])
        self.assertEqual(second["acceptance_criteria"], ["second_criterion"])

    def test_invalid_input_fails_closed(self):
        invalid_inputs = [
            None,
            {},
            {"service": "plan_draft"},
            {"service": "plan_draft", "draft": {}},
            {"service": "task_draft", "draft": {"plan_id": "x", "run_id": "y", "status": "draft", "assumptions": [], "open_questions": [], "completion_tests": [], "created_at": "t"}},
            {"service": "plan_draft", "draft": {"plan_id": "x", "run_id": "y", "status": "ready", "assumptions": [], "open_questions": [], "completion_tests": ["t"], "created_at": "t"}},
            object(),
            42,
        ]

        for plan_draft_output in invalid_inputs:
            with self.subTest(plan_draft_output=plan_draft_output):
                with self.assertRaises(ValueError):
                    self.service.draft_tasks(plan_draft_output)

    def test_task_draft_output_is_deterministic(self):
        plan_draft = _plan_draft_output()

        first = self.service.draft_tasks(plan_draft)
        second = self.service.draft_tasks(plan_draft)

        self.assertEqual(first, second)

    def test_task_draft_has_no_persistence_side_effects(self):
        marker = self.temp_dir / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(self.temp_dir.iterdir())

        self.service.draft_tasks(_plan_draft_output())

        after = set(self.temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_task_draft_service_has_no_forbidden_imports(self):
        source = (self.root / "core/services/task_draft.py").read_text(encoding="utf-8")
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined_imports = "\n".join(import_lines)

        self.assertEqual(import_lines, ["from core.contracts.runtime import PlanRecord"])
        self.assertNotIn("core.orchestrator", joined_imports)
        self.assertNotIn("core.services.runtime", joined_imports)
        self.assertNotIn("core.services.plan_draft", joined_imports)
        self.assertNotIn("ai.reasoning_engine", joined_imports)

    def test_tasks_remain_draft_only(self):
        result = self.service.draft_tasks(_plan_draft_output())

        self.assertTrue(result["tasks"])
        for task in result["tasks"]:
            with self.subTest(task_id=task["task_id"]):
                self.assertEqual(task["status"], "draft")
                self.assertFalse(task["executable"])
                self.assertFalse(task["completed"])

    def test_task_draft_from_run_record_plan_output(self):
        plan_draft = PlanDraftService().draft_plan(
            RunRecord(
                run_id="run-task-draft-1",
                title="Run-backed draft",
                objective="Draft tasks from run plan",
                status="pending",
                created_at="run-created-at",
                updated_at="run-updated-at",
            ),
        )

        result = self.service.draft_tasks(plan_draft)

        self.assertEqual(len(result["tasks"]), 1)
        self.assertEqual(result["tasks"][0]["status"], "draft")
        self.assertEqual(
            result["tasks"][0]["description"],
            "Objective satisfied: Draft tasks from run plan",
        )

    def test_importing_task_draft_does_not_import_forbidden_modules(self):
        for module_name in {"core.services.task_draft"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.task_draft")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())


if __name__ == "__main__":
    unittest.main()
