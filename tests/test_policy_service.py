import unittest

from core.contracts.runtime import ActionRecord
from core.services.policy import PolicyService


class PolicyServiceTests(unittest.TestCase):
    def test_action_record_valid_risk_returns_same_risk(self):
        for risk_level in ["read", "local_write", "external_write", "destructive"]:
            with self.subTest(risk_level=risk_level):
                action = self._action(risk_level)

                result = PolicyService().classify_action(action)

                self.assertEqual(
                    result,
                    {
                        "risk_level": risk_level,
                        "reason": "action_risk_level",
                        "requires_approval": risk_level != "read",
                    },
                )

    def test_action_record_missing_or_invalid_risk_becomes_destructive(self):
        service = PolicyService()

        for action in [object(), self._mutated_action("teleport")]:
            with self.subTest(action=type(action).__name__):
                result = service.classify_action(action)

                self.assertEqual(
                    result,
                    {
                        "risk_level": "destructive",
                        "reason": "invalid_or_missing_risk_level",
                        "requires_approval": True,
                    },
                )

    def test_read_operations_classify_as_read(self):
        self._assert_operations(
            ["exists", "read_file", "list_folder", "describe", "search"],
            {
                "risk_level": "read",
                "reason": "read_operation",
                "requires_approval": False,
            },
        )

    def test_local_write_operations_require_approval(self):
        self._assert_operations(
            ["write_file", "create_folder", "update_file", "append_file"],
            {
                "risk_level": "local_write",
                "reason": "local_write_operation",
                "requires_approval": True,
            },
        )

    def test_external_write_operations_require_approval(self):
        self._assert_operations(
            ["send_email", "post_message", "api_write", "upload"],
            {
                "risk_level": "external_write",
                "reason": "external_write_operation",
                "requires_approval": True,
            },
        )

    def test_destructive_operations_require_approval(self):
        self._assert_operations(
            ["delete_file", "remove_folder", "shell", "run_command", "format_disk"],
            {
                "risk_level": "destructive",
                "reason": "destructive_operation",
                "requires_approval": True,
            },
        )

    def test_unknown_operation_becomes_destructive(self):
        for call in [{"operation": "dance"}, {"operation": ""}, {}, object()]:
            with self.subTest(call=call):
                result = PolicyService().classify_call(call)

                self.assertEqual(
                    result,
                    {
                        "risk_level": "destructive",
                        "reason": "unknown_operation",
                        "requires_approval": True,
                    },
                )

    def test_classifier_does_not_mutate_action_record(self):
        action = self._action("external_write")
        before = action.to_dict()

        PolicyService().classify_action(action)

        self.assertEqual(action.to_dict(), before)

    def test_classifier_does_not_create_approval_or_runtime_state(self):
        action = self._action("local_write")

        result = PolicyService().classify_action(action)

        self.assertEqual(result["risk_level"], "local_write")
        self.assertEqual(action.status, "proposed")

    def _assert_operations(self, operations, expected):
        service = PolicyService()
        for operation in operations:
            with self.subTest(operation=operation):
                self.assertEqual(
                    service.classify_call({"operation": operation}),
                    expected,
                )

    def _action(self, risk_level):
        return ActionRecord(
            task_id="task-1",
            kind="inspect",
            status="proposed",
            risk_level=risk_level,
        )

    def _mutated_action(self, risk_level):
        action = self._action("read")
        action.risk_level = risk_level
        return action


if __name__ == "__main__":
    unittest.main()
