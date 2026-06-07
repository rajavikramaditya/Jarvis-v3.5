import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import ActionRecord, GoalRequest
from core.services.action_approval_bridge import ActionApprovalBridge
from core.services.action_draft import ActionDraftService
from core.services.action_materializer import ActionMaterializer
from core.services.action_selection import ActionSelectionService
from core.services.approvals import ApprovalService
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
    "core.services.tool_invoker",
    "core.services.execution_boundary",
    "core.services.sandbox",
}


EXECUTION_CLAIM_KEYS = {
    "ok",
    "success",
    "tool_execution_complete",
    "verification_complete",
    "orchestrator_integration_complete",
    "execution_complete",
}


def _materialization_output():
    plan_draft = PlanDraftService().draft_plan(
        GoalRequest(
            goal_id="goal-action-approval-bridge-1",
            title="Action approval bridge goal",
            objective="Review materialized action approval path",
            constraints=["no execution"],
            acceptance_criteria=["approval_reviewed"],
        ),
    )
    task_draft = TaskDraftService().draft_tasks(plan_draft)
    action_draft = ActionDraftService().draft_actions(task_draft)
    selection = ActionSelectionService().select_next(action_draft)
    return ActionMaterializer().materialize(selection)


def _read_action(action_id="materialized-action-1"):
    return ActionRecord(
        action_id=action_id,
        task_id="task-1",
        kind="ask_user",
        status="proposed",
        risk_level="read",
        created_at="materialized-at-action-1",
    )


class ActionApprovalBridgeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.approval_path = Path(self._tmpdir.name) / "approvals.json"
        self.bridge = ActionApprovalBridge(
            approval_service=ApprovalService(self.approval_path),
        )

    def test_valid_action_record_enters_approval_review_path(self):
        materialized = _materialization_output()
        result = self.bridge.review(materialized)
        action = ActionRecord.from_dict(materialized["action"])

        self.assertEqual(result["service"], "action_approval_bridge")
        self.assertEqual(result["action_id"], action.action_id)
        self.assertEqual(result["task_id"], action.task_id)
        self.assertTrue(result["review_only"])
        self.assertFalse(result["approval_mutated"])
        self.assertEqual(result["policy"]["risk_level"], "read")
        self.assertFalse(result["policy"]["requires_approval"])
        self.assertEqual(result["gate"]["reason"], "read_allowed")
        self.assertTrue(result["gate"]["allowed"])
        self.assertIsNone(result["approval_request"])

    def test_valid_action_record_direct_review(self):
        action = _read_action()
        result = self.bridge.review(action)

        self.assertEqual(result["action_id"], action.action_id)
        self.assertEqual(result["gate"]["risk_level"], "read")
        self.assertFalse(result["executed"])

    def test_approval_review_result_is_deterministic(self):
        materialized = _materialization_output()

        first = self.bridge.review(materialized)
        second = self.bridge.review(materialized)

        self.assertEqual(first, second)

    def test_write_risk_action_review_reports_approval_required_without_mutation(self):
        action = ActionRecord(
            action_id="materialized-write-action-1",
            task_id="task-write-1",
            kind="ask_user",
            status="proposed",
            risk_level="local_write",
            created_at="materialized-at-write-action-1",
        )
        before = self._approval_state()

        result = self.bridge.review(action)
        after = self._approval_state()

        self.assertEqual(before, after)
        self.assertTrue(result["policy"]["requires_approval"])
        self.assertFalse(result["gate"]["allowed"])
        self.assertEqual(result["gate"]["reason"], "approval_required")
        self.assertIsNone(result["approval_request"])

    def test_invalid_action_fails_closed(self):
        invalid_subjects = [
            None,
            {},
            object(),
            42,
            {"service": "action_materializer"},
            {
                "service": "action_materializer",
                "action": {},
                "executed": False,
                "action_execution_complete": False,
            },
            {
                "service": "action_materializer",
                "action": _read_action().to_dict(),
                "executed": True,
                "action_execution_complete": False,
            },
            {
                "action_id": "bad",
                "task_id": "task-1",
                "kind": "ask_user",
            },
        ]

        for subject in invalid_subjects:
            with self.subTest(subject=subject):
                with self.assertRaises(ValueError):
                    self.bridge.review(subject)

    def test_review_does_not_mutate_approval_state(self):
        materialized = _materialization_output()
        before = self._approval_state()

        self.bridge.review(materialized)

        after = self._approval_state()
        self.assertEqual(before, after)
        self.assertFalse(self.approval_path.exists())

    def test_review_has_no_execution_or_fake_approval_success(self):
        result = self.bridge.review(_materialization_output())

        self.assertFalse(result["executed"])
        self.assertFalse(result["action_execution_complete"])
        self.assertFalse(result["approval_mutated"])
        self.assertNotIn("approval_complete", result)
        self.assertNotIn("ok", result)

        for key in EXECUTION_CLAIM_KEYS:
            with self.subTest(key=key):
                self.assertNotIn(key, result)

    def test_review_has_no_persistence_side_effects(self):
        marker = Path(self._tmpdir.name) / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(Path(self._tmpdir.name).iterdir())

        self.bridge.review(_materialization_output())

        after = set(Path(self._tmpdir.name).iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_action_approval_bridge_has_no_forbidden_imports(self):
        source = (self.root / "core/services/action_approval_bridge.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertIn("core.services.policy", joined)
        self.assertIn("core.services.approval_gate", joined)
        self.assertIn("core.services.action_approvals", joined)
        self.assertIn("core.services.approvals", joined)
        self.assertNotIn("core.services.tool_invoker", joined)
        self.assertNotIn("core.services.execution_boundary", joined)
        self.assertNotIn("core.services.runtime", joined)
        self.assertNotIn("core.orchestrator", joined)
        self.assertNotIn("ai.reasoning_engine", joined)

    def test_importing_action_approval_bridge_does_not_import_forbidden_modules(self):
        for module_name in {"core.services.action_approval_bridge"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.action_approval_bridge")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def _approval_state(self):
        if not self.approval_path.exists():
            return {"requests": [], "decisions": []}

        return json.loads(self.approval_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
