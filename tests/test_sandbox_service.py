import unittest

from core.services.sandbox import SandboxService


class SandboxServiceTests(unittest.TestCase):
    def test_valid_request_passes(self):
        request = self._request()

        result = SandboxService().validate_request(request)

        self.assertEqual(
            result,
            {
                "valid": True,
                "reason": "valid",
                "request": request,
            },
        )

    def test_missing_fields_fail(self):
        for field_name in ["call_id", "action_id", "tool", "operation", "risk_level"]:
            with self.subTest(field_name=field_name):
                request = self._request()
                request.pop(field_name)

                result = SandboxService().validate_request(request)

                self.assertEqual(result["valid"], False)
                self.assertEqual(result["reason"], "missing_required_field")
                self.assertIsNone(result["request"])

    def test_empty_required_fields_fail(self):
        for field_name in ["call_id", "action_id", "tool", "operation"]:
            with self.subTest(field_name=field_name):
                request = self._request()
                request[field_name] = " "

                result = SandboxService().validate_request(request)

                self.assertEqual(result["valid"], False)
                self.assertEqual(result["reason"], "missing_required_field")

    def test_invalid_risk_fails(self):
        request = self._request(risk_level="network_admin")

        result = SandboxService().validate_request(request)

        self.assertEqual(result["valid"], False)
        self.assertEqual(result["reason"], "invalid_risk_level")
        self.assertIsNone(result["request"])

    def test_unsafe_flags_fail(self):
        for flag in ["shell", "subprocess", "unsafe", "bypass_approval"]:
            with self.subTest(flag=flag):
                request = self._request()
                request[flag] = True

                result = SandboxService().validate_request(request)

                self.assertEqual(result["valid"], False)
                self.assertEqual(result["reason"], "unsafe_flag_present")
                self.assertIsNone(result["request"])

    def test_non_dict_request_fails(self):
        result = SandboxService().validate_request(object())

        self.assertEqual(
            result,
            {
                "valid": False,
                "reason": "invalid_request",
                "request": None,
            },
        )

    def test_input_request_is_not_mutated(self):
        request = self._request()
        before = dict(request)

        result = SandboxService().validate_request(request)

        self.assertEqual(request, before)
        self.assertIsNot(result["request"], request)

    def test_no_execution_provider_invoke_or_subprocess(self):
        request = self._request()
        provider = _Provider()
        request["provider"] = provider

        SandboxService().validate_request(request)

        self.assertEqual(provider.invoked, 0)

    def _request(self, risk_level="read"):
        return {
            "call_id": "call-1",
            "action_id": "action-1",
            "tool": "legacy.file.exists",
            "operation": "exists",
            "risk_level": risk_level,
        }


class _Provider:
    def __init__(self):
        self.invoked = 0

    def invoke(self, call):
        self.invoked += 1
        return {"status": "called"}


if __name__ == "__main__":
    unittest.main()
