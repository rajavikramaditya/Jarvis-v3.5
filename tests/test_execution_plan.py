import unittest

from core.services.execution_plan import ExecutionPlanBuilder


class ExecutionPlanBuilderTests(unittest.TestCase):
    def test_valid_request_builds_plan(self):
        request = self._request(risk_level="read")

        result = ExecutionPlanBuilder().build(request)

        self.assertEqual(
            result,
            {
                "call_id": "call-1",
                "action_id": "action-1",
                "tool": "legacy.file.exists",
                "operation": "exists",
                "risk_level": "read",
                "execution_mode": "read_only",
                "payload": {"path": "notes.txt"},
            },
        )

    def test_execution_mode_mapping_works(self):
        cases = {
            "read": "read_only",
            "local_write": "local_write",
            "external_write": "external_write",
            "destructive": "destructive",
        }

        for risk_level, mode in cases.items():
            with self.subTest(risk_level=risk_level):
                result = ExecutionPlanBuilder().build(
                    self._request(risk_level=risk_level),
                )

                self.assertEqual(result["execution_mode"], mode)

    def test_missing_fields_fail(self):
        for field_name in ["call_id", "action_id", "tool", "operation", "risk_level"]:
            with self.subTest(field_name=field_name):
                request = self._request()
                request.pop(field_name)

                with self.assertRaises(ValueError) as error:
                    ExecutionPlanBuilder().build(request)

                self.assertEqual(str(error.exception), "invalid_request")

    def test_empty_fields_fail(self):
        for field_name in ["call_id", "action_id", "tool", "operation", "risk_level"]:
            with self.subTest(field_name=field_name):
                request = self._request()
                request[field_name] = " "

                with self.assertRaises(ValueError) as error:
                    ExecutionPlanBuilder().build(request)

                self.assertEqual(str(error.exception), "invalid_request")

    def test_invalid_request_type_fails(self):
        with self.assertRaises(ValueError) as error:
            ExecutionPlanBuilder().build(object())

        self.assertEqual(str(error.exception), "invalid_request")

    def test_invalid_risk_fails(self):
        request = self._request(risk_level="network_admin")

        with self.assertRaises(ValueError) as error:
            ExecutionPlanBuilder().build(request)

        self.assertEqual(str(error.exception), "invalid_request")

    def test_payload_preserved_as_copy(self):
        request = self._request(payload={"path": "notes.txt", "nested": {"safe": True}})

        result = ExecutionPlanBuilder().build(request)

        self.assertEqual(
            result["payload"],
            {"path": "notes.txt", "nested": {"safe": True}},
        )
        self.assertIsNot(result["payload"], request["payload"])

    def test_missing_payload_defaults_to_empty_dict(self):
        request = self._request()
        request.pop("payload")

        result = ExecutionPlanBuilder().build(request)

        self.assertEqual(result["payload"], {})

    def test_invalid_payload_fails(self):
        request = self._request(payload="not-a-dict")

        with self.assertRaises(ValueError) as error:
            ExecutionPlanBuilder().build(request)

        self.assertEqual(str(error.exception), "invalid_request")

    def test_input_request_not_mutated(self):
        request = self._request()
        before = dict(request)

        ExecutionPlanBuilder().build(request)

        self.assertEqual(request, before)

    def test_no_external_integrations_called(self):
        request = self._request()
        request["provider"] = _ExternalIntegration()
        request["runtime_store"] = _ExternalIntegration()
        request["approval_service"] = _ExternalIntegration()
        request["sandbox_service"] = _ExternalIntegration()

        ExecutionPlanBuilder().build(request)

        for value in request.values():
            if isinstance(value, _ExternalIntegration):
                self.assertEqual(value.calls, 0)

    def _request(self, risk_level="read", payload=None):
        return {
            "call_id": "call-1",
            "action_id": "action-1",
            "tool": "legacy.file.exists",
            "operation": "exists",
            "risk_level": risk_level,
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
