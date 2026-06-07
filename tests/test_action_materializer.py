import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import ACTION_STATUSES, GoalRequest, RISK_LEVELS, ActionRecord
from core.services.action_draft import ActionDraftService
from core.services.action_materializer import (
    DRAFT_KIND_MAP,
    MATERIALIZED_STATUS,
    READ_RISK_LEVEL,
    ActionMaterializer,
)
from core.services.action_selection import ActionSelectionService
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
    "core.services.tool_invoker",
    "core.services.execution_boundary",
    "core.services.sandbox",
    "core.services.policy",
}

EXECUTION_CLAIM_KEYS = {
    "ok",
    "success",
    "tool_execution_complete",
    "verification_complete",
    "orchestrator_integration_complete",
    "task_execution_complete",
}

APPROVED_MATERIALIZED_KINDS = frozenset(DRAFT_KIND_MAP.values())
DRAFT_ONLY_ACTION_STATUSES = frozenset({"selected", "draft"})
DRAFT_ONLY_ACTION_KINDS = frozenset({"suggest"})
FORBIDDEN_IN_ACTION_RECORD = DRAFT_ONLY_ACTION_STATUSES | DRAFT_ONLY_ACTION_KINDS


def _action_selection_output():
    plan_draft = PlanDraftService().draft_plan(
        GoalRequest(
            goal_id="goal-action-materializer-1",
            title="Action materializer goal",
            objective="Materialize selected draft action",
            constraints=["no execution"],
            acceptance_criteria=["materialized"],
        ),
    )
    task_draft = TaskDraftService().draft_tasks(plan_draft)
    action_draft = ActionDraftService().draft_actions(task_draft)
    return ActionSelectionService().select_next(action_draft)


def _selection_with(selected_action, **overrides):
    base = {
        "service": "action_selection",
        "plan_id": "plan-1",
        "run_id": "run-1",
        "selection_index": 0,
        "selected_action": selected_action,
        "persisted": False,
        "action_execution_complete": False,
        "executed": False,
    }
    base.update(overrides)
    return base


def _safe_selected_action(**overrides):
    action = {
        "action_id": "action-draft-task-1",
        "task_id": "task-1",
        "plan_id": "plan-1",
        "run_id": "run-1",
        "kind": "suggest",
        "status": "selected",
        "risk_level": "read",
        "summary": "Suggest approach",
        "executable": False,
        "executed": False,
        "requires_approval": False,
        "created_at": "action-draft-at-task-1",
        "selected_at": "action-selected-at-action-draft-task-1",
    }
    action.update(overrides)
    return action


class ActionMaterializerTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.materializer = ActionMaterializer()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.temp_dir = Path(self._tmpdir.name)

    def test_valid_draft_selection_materializes_to_action_record(self):
        selection = _action_selection_output()
        result = self.materializer.materialize(selection)

        self.assertEqual(result["service"], "action_materializer")
        self.assertEqual(result["plan_id"], selection["plan_id"])
        self.assertEqual(result["run_id"], selection["run_id"])
        self.assertEqual(
            result["draft_action_id"],
            selection["selected_action"]["action_id"],
        )
        self.assertEqual(
            result["materialized_action_id"],
            f"materialized-{selection['selected_action']['action_id']}",
        )

        restored = ActionRecord.from_dict(result["action"])
        self.assertIsInstance(restored, ActionRecord)
        self.assertEqual(restored.task_id, selection["selected_action"]["task_id"])

    def test_materialized_status_is_proposed(self):
        result = self.materializer.materialize(_action_selection_output())

        self.assertEqual(result["action"]["status"], MATERIALIZED_STATUS)
        self.assertEqual(result["action"]["status"], "proposed")
        self.assertIn(result["action"]["status"], ACTION_STATUSES)

    def test_materialized_kind_is_contract_safe(self):
        result = self.materializer.materialize(_action_selection_output())

        self.assertEqual(result["action"]["kind"], "ask_user")
        self.assertIn(result["action"]["kind"], set(DRAFT_KIND_MAP.values()))

    def test_materialized_kind_verify_maps_to_verify(self):
        selection = _selection_with(_safe_selected_action(kind="verify"))
        result = self.materializer.materialize(selection)

        self.assertEqual(result["action"]["kind"], "verify")

    def test_materialized_risk_is_read(self):
        result = self.materializer.materialize(_action_selection_output())

        self.assertEqual(result["action"]["risk_level"], READ_RISK_LEVEL)
        self.assertEqual(result["action"]["risk_level"], "read")
        self.assertIn(result["action"]["risk_level"], RISK_LEVELS)

    def test_result_marks_no_persistence_or_execution(self):
        result = self.materializer.materialize(_action_selection_output())

        self.assertFalse(result["persisted"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["action_execution_complete"])

        for key in EXECUTION_CLAIM_KEYS:
            with self.subTest(key=key):
                self.assertNotIn(key, result)

    def test_materialization_is_deterministic(self):
        selection = _action_selection_output()

        first = self.materializer.materialize(selection)
        second = self.materializer.materialize(selection)

        self.assertEqual(first, second)

    def test_materialization_has_no_persistence_side_effects(self):
        marker = self.temp_dir / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(self.temp_dir.iterdir())

        self.materializer.materialize(_action_selection_output())

        after = set(self.temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_invalid_or_unsafe_draft_fails_closed(self):
        invalid_inputs = [
            None,
            {},
            object(),
            42,
            {"service": "action_draft", "selected_action": _safe_selected_action()},
            _selection_with(_safe_selected_action(), action_execution_complete=True),
            _selection_with(_safe_selected_action(), executed=True),
            _selection_with({}),
            _selection_with(_safe_selected_action(status="proposed")),
            _selection_with(_safe_selected_action(executable=True)),
            _selection_with(_safe_selected_action(executed=True)),
            _selection_with(_safe_selected_action(risk_level="local_write")),
            _selection_with(_safe_selected_action(kind="shell")),
            _selection_with(_safe_selected_action(kind="write_file")),
            _selection_with(_safe_selected_action(task_id="   ")),
        ]

        for selection in invalid_inputs:
            with self.subTest(selection=selection):
                with self.assertRaises(ValueError):
                    self.materializer.materialize(selection)

    def test_action_materializer_has_no_forbidden_imports(self):
        source = (self.root / "core/services/action_materializer.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]

        self.assertEqual(
            import_lines,
            ["from core.contracts.runtime import ActionRecord"],
        )
        self.assertNotIn("core.orchestrator", source)
        self.assertNotIn("core.services.runtime", source)
        self.assertNotIn("core.services.action_selection", source)
        self.assertNotIn("core.services.tool_invoker", source)
        self.assertNotIn("core.services.approval", source)
        self.assertNotIn("ai.reasoning_engine", source)

    def test_importing_action_materializer_does_not_import_forbidden_modules(self):
        for module_name in {"core.services.action_materializer"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.action_materializer")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())


class ActionContractValidationReviewTests(unittest.TestCase):
    def setUp(self):
        self.materializer = ActionMaterializer()

    def test_materialized_action_is_valid_action_record_instance(self):
        result = self.materializer.materialize(_action_selection_output())
        action = ActionRecord.from_dict(result["action"])

        self.assertIsInstance(action, ActionRecord)
        self.assertEqual(action.action_id, result["materialized_action_id"])

    def test_materialized_action_round_trips_through_contract(self):
        result = self.materializer.materialize(_action_selection_output())
        restored = ActionRecord.from_dict(result["action"])

        self.assertEqual(restored.to_dict(), result["action"])

    def test_materialized_status_is_contract_valid(self):
        action = ActionRecord.from_dict(
            self.materializer.materialize(_action_selection_output())["action"],
        )

        self.assertEqual(action.status, MATERIALIZED_STATUS)
        self.assertIn(action.status, ACTION_STATUSES)
        self.assertNotIn(action.status, DRAFT_ONLY_ACTION_STATUSES)

    def test_materialized_kinds_map_only_to_approved_contract_safe_kinds(self):
        for draft_kind, materialized_kind in DRAFT_KIND_MAP.items():
            with self.subTest(draft_kind=draft_kind):
                self.assertIn(materialized_kind, APPROVED_MATERIALIZED_KINDS)

        result = self.materializer.materialize(_action_selection_output())
        action = ActionRecord.from_dict(result["action"])

        self.assertIn(action.kind, APPROVED_MATERIALIZED_KINDS)
        self.assertNotIn(action.kind, DRAFT_ONLY_ACTION_KINDS)

    def test_no_draft_only_values_leak_into_action_record(self):
        result = self.materializer.materialize(_action_selection_output())
        action = ActionRecord.from_dict(result["action"])

        self.assertNotIn(action.status, FORBIDDEN_IN_ACTION_RECORD)
        self.assertNotIn(action.kind, FORBIDDEN_IN_ACTION_RECORD)
        self.assertNotIn(action.risk_level, FORBIDDEN_IN_ACTION_RECORD)

    def test_materialization_has_no_fake_execution_state(self):
        result = self.materializer.materialize(_action_selection_output())

        self.assertFalse(result["persisted"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["action_execution_complete"])
        self.assertNotIn("execution_complete", result)
        self.assertNotIn("success", result)

        action = ActionRecord.from_dict(result["action"])
        self.assertEqual(action.status, "proposed")
        self.assertNotEqual(action.status, "completed")
        self.assertNotEqual(action.status, "running")


if __name__ == "__main__":
    unittest.main()
