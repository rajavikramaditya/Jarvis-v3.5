import tempfile
import unittest
from pathlib import Path

from core.contracts.approvals import ApprovalDecision
from core.contracts.runtime import ActionRecord
from core.services.approval_gate import ApprovalGate
from core.services.approvals import ApprovalService
from core.services.runtime_store import RuntimeStore


class ApprovalGateTests(unittest.TestCase):
    def test_read_risk_action_allowed_without_approval(self):
        with self._workspace() as context:
            action = self._action("read")

            result = context["gate"].can_proceed(action)

            self.assertEqual(
                result,
                {
                    "allowed": True,
                    "reason": "read_allowed",
                    "risk_level": "read",
                    "approval_id": None,
                },
            )

    def test_write_risk_actions_block_without_approval(self):
        for risk_level in ["local_write", "external_write", "destructive"]:
            with self.subTest(risk_level=risk_level):
                with self._workspace() as context:
                    action = self._action(risk_level)

                    result = context["gate"].can_proceed(action)

                    self.assertEqual(
                        result,
                        {
                            "allowed": False,
                            "reason": "approval_required",
                            "risk_level": risk_level,
                            "approval_id": action.action_id,
                        },
                    )

    def test_approved_decision_allows_matching_action(self):
        with self._workspace() as context:
            action = self._action("local_write")
            context["service"].record_decision(
                self._decision(action.action_id, "approved"),
            )

            result = context["gate"].can_proceed(action)

            self.assertEqual(
                result,
                {
                    "allowed": True,
                    "reason": "approved",
                    "risk_level": "local_write",
                    "approval_id": action.action_id,
                },
            )

    def test_rejected_expired_and_pending_decisions_block(self):
        for decision in ["rejected", "expired", "pending"]:
            with self.subTest(decision=decision):
                with self._workspace() as context:
                    action = self._action("external_write")
                    context["service"].record_decision(
                        self._decision(action.action_id, decision),
                    )

                    result = context["gate"].can_proceed(action)

                    self.assertEqual(
                        result,
                        {
                            "allowed": False,
                            "reason": decision,
                            "risk_level": "external_write",
                            "approval_id": action.action_id,
                        },
                    )

    def test_decision_for_other_action_does_not_allow(self):
        with self._workspace() as context:
            action = self._action("local_write")
            context["service"].record_decision(
                self._decision("other-action", "approved"),
            )

            result = context["gate"].can_proceed(action)

            self.assertEqual(result["allowed"], False)
            self.assertEqual(result["reason"], "approval_required")
            self.assertEqual(result["approval_id"], action.action_id)

    def test_invalid_risk_level_blocks(self):
        with self._workspace() as context:
            action = self._action("read")
            action.risk_level = "network_magic"

            result = context["gate"].can_proceed(action)

            self.assertEqual(
                result,
                {
                    "allowed": False,
                    "reason": "invalid_risk_level",
                    "risk_level": "network_magic",
                    "approval_id": action.action_id,
                },
            )

    def test_missing_risk_level_blocks(self):
        with self._workspace() as context:
            result = context["gate"].can_proceed(object())

            self.assertEqual(
                result,
                {
                    "allowed": False,
                    "reason": "invalid_risk_level",
                    "risk_level": None,
                    "approval_id": None,
                },
            )

    def test_gate_does_not_mutate_action_record(self):
        with self._workspace() as context:
            action = self._action("destructive")
            before = action.to_dict()
            context["service"].record_decision(
                self._decision(action.action_id, "approved"),
            )

            context["gate"].can_proceed(action)

            self.assertEqual(action.to_dict(), before)

    def test_gate_does_not_update_runtime_store_or_action_status(self):
        with self._workspace() as context:
            runtime_path = context["root"] / "runtime_store.json"
            runtime_store = RuntimeStore(runtime_path)
            action = self._action("local_write")
            before = action.to_dict()

            context["gate"].can_proceed(action)

            self.assertFalse(runtime_path.exists())
            self.assertEqual(action.to_dict(), before)
            self.assertEqual(action.status, "proposed")

    def test_gate_rejects_invalid_approval_service(self):
        with self.assertRaises(ValueError) as error:
            ApprovalGate(object())

        self.assertEqual(
            str(error.exception),
            "approval_service_must_be_approval_service",
        )

    def _workspace(self):
        return _ApprovalGateWorkspace()

    def _action(self, risk_level):
        return ActionRecord(
            task_id="task-1",
            kind="inspect",
            status="proposed",
            risk_level=risk_level,
        )

    def _decision(self, approval_id, decision):
        return ApprovalDecision(
            approval_id=approval_id,
            decision=decision,
            rationale="Test decision",
            decided_by="tester",
        )


class _ApprovalGateWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        service = ApprovalService(self.root / "approvals.json")
        gate = ApprovalGate(service)
        return {
            "root": self.root,
            "service": service,
            "gate": gate,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
