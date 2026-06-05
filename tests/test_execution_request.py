import unittest

from core.contracts.runtime import ActionRecord
from core.services.execution_request import ExecutionRequestBuilder


class ExecutionRequestBuilderTests(unittest.TestCase):
    def test_builds_canonical_request(self):
        action = self._action(risk_level="read")
        call = self._call()

        result = ExecutionRequestBuilder().build(action, call)

        self.assertEqual(
            result,
            {
                "call_id": "call-1",
                "action_id": action.action_id,
                "tool": "legacy.file.exists",
                "operation": "exists",
                "risk_level": "read",
                "payload": {"path": "notes.txt"},
            },
        )

    def test_preserves_payload_as_copy(self):
        action = self._action()
        call = self._call(payload={"path": "notes.txt", "nested": {"safe": True}})

        result = ExecutionRequestBuilder().build(action, call)

        self.assertEqual(
            result["payload"],
            {"path": "notes.txt", "nested": {"safe": True}},
        )
        self.assertIsNot(result["payload"], call["payload"])

    def test_missing_required_call_fields_fail(self):
        for field_name in ["call_id", "tool", "operation"]:
            with self.subTest(field_name=field_name):
                action = self._action()
                call = self._call()
                call.pop(field_name)

                with self.assertRaises(ValueError) as error:
                    ExecutionRequestBuilder().build(action, call)

                self.assertEqual(str(error.exception), f"missing_{field_name}")

    def test_empty_required_call_fields_fail(self):
        for field_name in ["call_id", "tool", "operation"]:
            with self.subTest(field_name=field_name):
                action = self._action()
                call = self._call()
                call[field_name] = " "

                with self.assertRaises(ValueError) as error:
                    ExecutionRequestBuilder().build(action, call)

                self.assertEqual(str(error.exception), f"missing_{field_name}")

    def test_invalid_call_fails(self):
        with self.assertRaises(ValueError) as error:
            ExecutionRequestBuilder().build(self._action(), object())

        self.assertEqual(str(error.exception), "call_must_be_dict")

    def test_invalid_action_fails(self):
        with self.assertRaises(ValueError) as error:
            ExecutionRequestBuilder().build(object(), self._call())

        self.assertEqual(str(error.exception), "action_must_be_action_record")

    def test_invalid_payload_fails(self):
        call = self._call(payload="not-a-dict")

        with self.assertRaises(ValueError) as error:
            ExecutionRequestBuilder().build(self._action(), call)

        self.assertEqual(str(error.exception), "payload_must_be_dict")

    def test_action_object_not_mutated(self):
        action = self._action()
        before = action.to_dict()

        ExecutionRequestBuilder().build(action, self._call())

        self.assertEqual(action.to_dict(), before)

    def test_no_external_integrations_called(self):
        action = self._action()
        call = self._call()
        call["tool_invoker"] = _ExternalIntegration()
        call["runtime_store"] = _ExternalIntegration()
        call["approval_service"] = _ExternalIntegration()
        call["sandbox_service"] = _ExternalIntegration()

        ExecutionRequestBuilder().build(action, call)

        for value in call.values():
            if isinstance(value, _ExternalIntegration):
                self.assertEqual(value.calls, 0)

    def _action(self, risk_level="read"):
        return ActionRecord(
            task_id="task-1",
            kind="tool_call",
            status="proposed",
            risk_level=risk_level,
        )

    def _call(self, payload=None):
        return {
            "call_id": "call-1",
            "tool": "legacy.file.exists",
            "operation": "exists",
            "payload": {"path": "notes.txt"} if payload is None else payload,
        }


class _ExternalIntegration:
    def __init__(self):
        self.calls = 0

    def __call__(self, *args, **kwargs):
        self.calls += 1

    def invoke(self, call):
        self.calls += 1


if __name__ == "__main__":
    unittest.main()
