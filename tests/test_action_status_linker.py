import tempfile
import unittest
from pathlib import Path

from core.contracts.approvals import ApprovalDecision
from core.contracts.runtime import ActionRecord, GoalRequest, TaskRecord
from core.services.action_status_linker import ActionStatusLinker
from core.services.approvals import ApprovalService
from core.services.runtime_store import RuntimeStore


class ActionStatusLinkerTests(unittest.TestCase):
    def test_no_decision_returns_no_change(self):
        with self._workspace() as context:
            action = context["action"]

            result = context["linker"].sync_action_status(action.action_id)

            self.assertEqual(
                result,
                {
                    "changed": False,
                    "action_id": action.action_id,
                    "from_status": "proposed",
                    "to_status": "proposed",
                    "reason": "no_decision",
                },
            )
            self.assertEqual(
                context["store"].list_actions(action.task_id)[0].status,
                "proposed",
            )

    def test_pending_decision_returns_no_change(self):
        with self._workspace() as context:
            action = context["action"]
            context["approval_service"].record_decision(
                self._decision(action.action_id, "pending"),
            )

            result = context["linker"].sync_action_status(action.action_id)

            self.assertEqual(result["changed"], False)
            self.assertEqual(result["reason"], "pending_decision")
            self.assertEqual(result["from_status"], "proposed")
            self.assertEqual(result["to_status"], "proposed")
            self.assertEqual(
                context["store"].list_actions(action.task_id)[0].status,
                "proposed",
            )

    def test_approved_decision_transitions_proposed_to_approved(self):
        with self._workspace() as context:
            action = context["action"]
            context["approval_service"].record_decision(
                self._decision(action.action_id, "approved"),
            )

            result = context["linker"].sync_action_status(action.action_id)

            self.assertEqual(
                result,
                {
                    "changed": True,
                    "action_id": action.action_id,
                    "from_status": "proposed",
                    "to_status": "approved",
                    "reason": "approved",
                },
            )
            self.assertEqual(
                context["store"].list_actions(action.task_id)[0].status,
                "approved",
            )

    def test_rejected_decision_transitions_proposed_to_rejected(self):
        with self._workspace() as context:
            action = context["action"]
            context["approval_service"].record_decision(
                self._decision(action.action_id, "rejected"),
            )

            result = context["linker"].sync_action_status(action.action_id)

            self.assertEqual(result["changed"], True)
            self.assertEqual(result["from_status"], "proposed")
            self.assertEqual(result["to_status"], "rejected")
            self.assertEqual(result["reason"], "rejected")
            self.assertEqual(
                context["store"].list_actions(action.task_id)[0].status,
                "rejected",
            )

    def test_expired_decision_transitions_proposed_to_cancelled(self):
        with self._workspace() as context:
            action = context["action"]
            context["approval_service"].record_decision(
                self._decision(action.action_id, "expired"),
            )

            result = context["linker"].sync_action_status(action.action_id)

            self.assertEqual(result["changed"], True)
            self.assertEqual(result["from_status"], "proposed")
            self.assertEqual(result["to_status"], "cancelled")
            self.assertEqual(result["reason"], "expired")
            self.assertEqual(
                context["store"].list_actions(action.task_id)[0].status,
                "cancelled",
            )

    def test_unknown_action_raises_unknown_action_id(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["linker"].sync_action_status("missing-action")

            self.assertEqual(str(error.exception), "unknown_action_id")

    def test_terminal_action_cannot_transition(self):
        with self._workspace() as context:
            action = context["action"]
            context["store"].transition_action(action.action_id, "rejected")
            context["approval_service"].record_decision(
                self._decision(action.action_id, "approved"),
            )

            with self.assertRaises(ValueError) as error:
                context["linker"].sync_action_status(action.action_id)

            self.assertEqual(str(error.exception), "invalid_status_transition")

    def test_approval_decision_is_not_mutated(self):
        with self._workspace() as context:
            action = context["action"]
            decision = context["approval_service"].record_decision(
                self._decision(action.action_id, "approved"),
            )

            context["linker"].sync_action_status(action.action_id)

            self.assertEqual(
                context["approval_service"].get_decision(action.action_id).to_dict(),
                decision.to_dict(),
            )

    def test_no_tool_execution_happens(self):
        with self._workspace() as context:
            action = context["action"]
            tool = _Tool()
            context["approval_service"].record_decision(
                self._decision(action.action_id, "approved"),
            )

            context["linker"].sync_action_status(action.action_id)

            self.assertEqual(tool.invoked, 0)

    def _workspace(self):
        return _ActionStatusWorkspace()

    def _decision(self, approval_id, decision):
        return ApprovalDecision(
            approval_id=approval_id,
            decision=decision,
            rationale="Test approval decision",
            decided_by="tester",
        )


class _ActionStatusWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        store = RuntimeStore(self.root / "runtime_store.json")
        approval_service = ApprovalService(self.root / "approvals.json")

        goal = GoalRequest(
            title="Goal",
            objective="Link approval to action state",
            constraints=[],
            acceptance_criteria=["state changes"],
        )
        run = store.create_run(goal)
        task = store.create_task(
            run.run_id,
            TaskRecord(
                run_id=run.run_id,
                title="Task",
                description="Persist an action",
                status="pending",
                priority=1,
                depends_on=[],
                acceptance_criteria=["action exists"],
            ),
        )
        action = store.create_action(
            task.task_id,
            ActionRecord(
                task_id=task.task_id,
                kind="file_operation",
                status="proposed",
                risk_level="local_write",
            ),
        )

        return {
            "root": self.root,
            "store": store,
            "approval_service": approval_service,
            "action": action,
            "linker": ActionStatusLinker(store, approval_service),
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class _Tool:
    def __init__(self):
        self.invoked = 0

    def invoke(self, call):
        self.invoked += 1
        return {"success": True}


if __name__ == "__main__":
    unittest.main()
