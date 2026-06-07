import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import GoalRequest, ActionRecord, ACTION_STATUSES, RISK_LEVELS
from core.services.action_draft import ActionDraftService, READ_SUGGEST_KIND
from core.services.action_materializer import ActionMaterializer, DRAFT_KIND_MAP
from core.services.action_selection import ActionSelectionService, SELECTED_STATUS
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
    "ok",
    "success",
    "tool_execution_complete",
    "verification_complete",
    "orchestrator_integration_complete",
    "task_execution_complete",
}


def _action_draft_output():
    plan_draft = PlanDraftService().draft_plan(
        GoalRequest(
            goal_id="goal-action-selection-1",
            title="Action selection goal",
            objective="Produce deterministic action selection",
            constraints=["no execution"],
            acceptance_criteria=["first_criterion", "second_criterion"],
        ),
    )
    task_draft = TaskDraftService().draft_tasks(plan_draft)
    return ActionDraftService().draft_actions(task_draft)


class ActionSelectionServiceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.service = ActionSelectionService()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.temp_dir = Path(self._tmpdir.name)

    def test_valid_action_selection(self):
        action_draft = _action_draft_output()
        result = self.service.select_next(action_draft)

        self.assertEqual(result["service"], "action_selection")
        self.assertEqual(result["plan_id"], "plan-draft-goal-action-selection-1")
        self.assertEqual(result["run_id"], "goal-action-selection-1")
        self.assertEqual(result["selection_index"], 0)
        self.assertFalse(result["persisted"])
        self.assertFalse(result["action_execution_complete"])
        self.assertFalse(result["executed"])

        selected = result["selected_action"]
        first_task_id = "task-draft-plan-draft-goal-action-selection-1-0"
        expected_action_id = f"action-draft-{first_task_id}"

        self.assertEqual(selected["action_id"], expected_action_id)
        self.assertEqual(selected["task_id"], first_task_id)
        self.assertEqual(selected["kind"], READ_SUGGEST_KIND)
        self.assertEqual(selected["status"], SELECTED_STATUS)
        self.assertFalse(selected["executable"])
        self.assertFalse(selected["executed"])
        self.assertEqual(selected["selected_at"], f"action-selected-at-{expected_action_id}")

    def test_action_selection_is_deterministic(self):
        action_draft = _action_draft_output()

        first = self.service.select_next(action_draft)
        second = self.service.select_next(action_draft)

        self.assertEqual(first, second)

    def test_invalid_input_fails_closed(self):
        invalid_inputs = [
            None,
            {},
            {"service": "action_draft"},
            {"service": "action_draft", "actions": []},
            {
                "service": "action_draft",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "actions": [{}],
                "action_execution_complete": False,
            },
            {
                "service": "action_draft",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "actions": [
                    {
                        "action_id": "action-1",
                        "task_id": "task-1",
                        "run_id": "run-1",
                        "kind": "suggest",
                        "status": "selected",
                        "risk_level": "read",
                        "executable": False,
                        "executed": False,
                    },
                ],
                "action_execution_complete": False,
            },
            {
                "service": "action_draft",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "actions": [
                    {
                        "action_id": "action-1",
                        "task_id": "task-1",
                        "run_id": "run-1",
                        "kind": "suggest",
                        "status": "proposed",
                        "risk_level": "read",
                        "executable": True,
                        "executed": False,
                    },
                ],
                "action_execution_complete": False,
            },
            {
                "service": "action_draft",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "actions": [
                    {
                        "action_id": "action-1",
                        "task_id": "task-1",
                        "run_id": "run-1",
                        "kind": "suggest",
                        "status": "proposed",
                        "risk_level": "read",
                        "executable": False,
                        "executed": True,
                    },
                ],
                "action_execution_complete": False,
            },
            {
                "service": "action_draft",
                "plan_id": "plan-1",
                "run_id": "run-1",
                "actions": [
                    {
                        "action_id": "action-1",
                        "task_id": "task-1",
                        "run_id": "run-1",
                        "kind": "suggest",
                        "status": "proposed",
                        "risk_level": "read",
                        "executable": False,
                        "executed": False,
                    },
                ],
                "action_execution_complete": True,
            },
            object(),
            42,
        ]

        for action_draft_output in invalid_inputs:
            with self.subTest(action_draft_output=action_draft_output):
                with self.assertRaises(ValueError):
                    self.service.select_next(action_draft_output)

    def test_selected_action_is_not_executed(self):
        result = self.service.select_next(_action_draft_output())
        selected = result["selected_action"]

        self.assertEqual(selected["status"], SELECTED_STATUS)
        self.assertNotEqual(selected["status"], "completed")
        self.assertFalse(selected["executable"])
        self.assertFalse(selected["executed"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["action_execution_complete"])

    def test_action_selection_has_no_persistence_side_effects(self):
        marker = self.temp_dir / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(self.temp_dir.iterdir())

        self.service.select_next(_action_draft_output())

        after = set(self.temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_action_selection_service_has_no_forbidden_imports(self):
        source = (self.root / "core/services/action_selection.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]

        self.assertEqual(import_lines, [])
        self.assertNotIn("core.orchestrator", source)
        self.assertNotIn("core.services.runtime", source)
        self.assertNotIn("core.services.action_draft", source)
        self.assertNotIn("ai.reasoning_engine", source)

    def test_action_selection_has_no_execution_claims(self):
        result = self.service.select_next(_action_draft_output())

        self.assertFalse(result["action_execution_complete"])
        self.assertFalse(result["executed"])
        self.assertNotIn("ok", result)
        self.assertNotIn("success", result)

        for key in EXECUTION_CLAIM_KEYS:
            with self.subTest(key=key):
                self.assertNotIn(key, result["selected_action"])

    def test_action_selection_picks_lowest_action_id_when_unordered(self):
        action_draft = {
            "service": "action_draft",
            "plan_id": "plan-1",
            "run_id": "run-1",
            "actions": [
                {
                    "action_id": "action-z",
                    "task_id": "task-z",
                    "run_id": "run-1",
                    "kind": "suggest",
                    "status": "proposed",
                    "risk_level": "read",
                    "executable": False,
                    "executed": False,
                },
                {
                    "action_id": "action-a",
                    "task_id": "task-a",
                    "run_id": "run-1",
                    "kind": "suggest",
                    "status": "proposed",
                    "risk_level": "read",
                    "executable": False,
                    "executed": False,
                },
            ],
            "persisted": False,
            "action_execution_complete": False,
            "task_execution_complete": False,
        }

        result = self.service.select_next(action_draft)

        self.assertEqual(result["selected_action"]["action_id"], "action-a")
        self.assertEqual(result["selection_index"], 1)

    def test_importing_action_selection_does_not_import_forbidden_modules(self):
        for module_name in {"core.services.action_selection"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.action_selection")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())


class ExecutionFoundationExitReviewTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.service = ActionSelectionService()

    def test_execution_foundation_exit_selection_layer_produces_selected_candidate(self):
        result = self.service.select_next(_action_draft_output())
        selected = result["selected_action"]

        self.assertEqual(result["service"], "action_selection")
        self.assertEqual(selected["status"], SELECTED_STATUS)
        self.assertFalse(selected["executable"])
        self.assertFalse(selected["executed"])
        self.assertFalse(result["action_execution_complete"])
        self.assertFalse(result["executed"])

    def test_execution_foundation_exit_selection_layer_has_no_executor_imports(self):
        source = (self.root / "core/services/action_selection.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertEqual(import_lines, [])
        self.assertNotIn("core.executor", joined)
        self.assertNotIn("core.orchestrator", joined)
        self.assertNotIn("ai.reasoning_engine", joined)


class ActionContractValidationReviewTests(unittest.TestCase):
    def setUp(self):
        self.selection_service = ActionSelectionService()
        self.materializer = ActionMaterializer()

    def test_selection_layer_remains_draft_only_before_materialization(self):
        result = self.selection_service.select_next(_action_draft_output())
        selected = result["selected_action"]

        self.assertEqual(selected["status"], SELECTED_STATUS)
        self.assertEqual(selected["kind"], READ_SUGGEST_KIND)
        self.assertNotIsInstance(selected, ActionRecord)
        self.assertNotIn(selected["status"], ACTION_STATUSES)

    def test_materialization_converts_selection_without_draft_leakage(self):
        selection = self.selection_service.select_next(_action_draft_output())
        materialized = self.materializer.materialize(selection)
        action = ActionRecord.from_dict(materialized["action"])

        self.assertEqual(selection["selected_action"]["kind"], "suggest")
        self.assertEqual(action.kind, DRAFT_KIND_MAP["suggest"])
        self.assertEqual(action.status, "proposed")
        self.assertEqual(action.risk_level, "read")
        self.assertIn(action.status, ACTION_STATUSES)
        self.assertIn(action.risk_level, RISK_LEVELS)
        self.assertNotEqual(action.kind, "suggest")
        self.assertNotEqual(action.status, "selected")

    def test_selection_output_does_not_claim_execution_complete(self):
        result = self.selection_service.select_next(_action_draft_output())

        self.assertFalse(result["executed"])
        self.assertFalse(result["action_execution_complete"])
        self.assertNotIn("execution_complete", result)


if __name__ == "__main__":
    unittest.main()
