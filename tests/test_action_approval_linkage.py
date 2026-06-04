import tempfile
import unittest
from pathlib import Path

from core.contracts.approvals import ApprovalDecision
from core.contracts.runtime import ActionRecord
from core.services.action_approvals import ActionApprovalLinker
from core.services.approvals import ApprovalService


class ActionApprovalLinkageTests(unittest.TestCase):
    def test_read_action_creates_no_request(self):
        with self._workspace() as context:
            action = self._action("read")

            request = context["linker"].ensure_request_for_action(action)

            self.assertIsNone(request)
            self.assertIsNone(context["service"].get_request(action.action_id))

    def test_write_risk_actions_create_approval_request(self):
        for risk_level in ["local_write", "external_write", "destructive"]:
            with self.subTest(risk_level=risk_level):
                with self._workspace() as context:
                    action = self._action(risk_level)

                    request = context["linker"].ensure_request_for_action(
                        action,
                        requested_by="tester",
                    )

                    self.assertEqual(request.approval_id, action.action_id)
                    self.assertEqual(request.action_id, action.action_id)
                    self.assertEqual(request.risk_level, action.risk_level)
                    self.assertEqual(request.requested_by, "tester")
                    self.assertEqual(
                        request.reason,
                        f"Approval required for action {action.action_id}",
                    )

    def test_repeated_ensure_is_idempotent(self):
        with self._workspace() as context:
            action = self._action("local_write")

            first = context["linker"].ensure_request_for_action(action)
            second = context["linker"].ensure_request_for_action(action)

            self.assertEqual(second.to_dict(), first.to_dict())
            self.assertEqual(
                [item.to_dict() for item in context["service"].list_pending()],
                [first.to_dict()],
            )

    def test_get_request_for_action_returns_persisted_request(self):
        with self._workspace() as context:
            action = self._action("external_write")
            created = context["linker"].ensure_request_for_action(action)

            restored = context["linker"].get_request_for_action(action)

            self.assertEqual(restored.to_dict(), created.to_dict())

    def test_request_survives_new_service_and_linker_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "approvals.json"
            action = self._action("destructive")
            first_linker = ActionApprovalLinker(ApprovalService(path))
            created = first_linker.ensure_request_for_action(action)

            second_linker = ActionApprovalLinker(ApprovalService(path))
            restored = second_linker.get_request_for_action(action)

            self.assertEqual(restored.to_dict(), created.to_dict())

    def test_invalid_action_is_rejected(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["linker"].ensure_request_for_action(object())

            self.assertEqual(str(error.exception), "action_must_be_action_record")

    def test_invalid_approval_service_is_rejected(self):
        with self.assertRaises(ValueError) as error:
            ActionApprovalLinker(object())

        self.assertEqual(
            str(error.exception),
            "approval_service_must_be_approval_service",
        )

    def test_no_approval_decision_is_created(self):
        with self._workspace() as context:
            action = self._action("local_write")

            context["linker"].ensure_request_for_action(action)

            self.assertIsNone(context["service"].get_decision(action.action_id))

    def test_existing_decision_is_not_modified(self):
        with self._workspace() as context:
            action = self._action("local_write")
            decision = ApprovalDecision(
                approval_id=action.action_id,
                decision="pending",
                rationale="Waiting for review",
                decided_by="tester",
            )
            context["service"].record_decision(decision)

            context["linker"].ensure_request_for_action(action)

            self.assertEqual(
                context["service"].get_decision(action.action_id).to_dict(),
                decision.to_dict(),
            )

    def test_action_record_is_not_mutated(self):
        with self._workspace() as context:
            action = self._action("external_write")
            before = action.to_dict()

            context["linker"].ensure_request_for_action(action)
            context["linker"].get_request_for_action(action)

            self.assertEqual(action.to_dict(), before)

    def test_linker_does_not_create_runtime_store_file(self):
        with self._workspace() as context:
            runtime_path = context["root"] / "runtime_store.json"
            action = self._action("local_write")

            context["linker"].ensure_request_for_action(action)

            self.assertFalse(runtime_path.exists())

    def _workspace(self):
        return _ActionApprovalWorkspace()

    def _action(self, risk_level):
        return ActionRecord(
            task_id="task-1",
            kind="inspect",
            status="proposed",
            risk_level=risk_level,
        )


class _ActionApprovalWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        service = ApprovalService(self.root / "approvals.json")
        linker = ActionApprovalLinker(service)
        return {
            "root": self.root,
            "service": service,
            "linker": linker,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
