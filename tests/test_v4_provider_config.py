import ast
import json
import unittest
from pathlib import Path

from core.contracts.v4.provider import ProviderRequest
from core.contracts.v4.provider_config import ProviderConfig
from core.services.v4.openai_compatible_provider import (
    HttpResponse,
    OpenAICompatibleReasoningProvider,
    sanitize_message,
)
from core.services.v4.provider_config import (
    ENV_API_KEY,
    ENV_BASE_URL,
    ENV_ENABLED,
    ENV_MODEL,
    check_provider_availability,
    load_provider_config,
)
from core.services.v4.reasoning_provider import FakeReasoningProvider
from core.services.v4.reasoning_provider_runtime import (
    create_reasoning_provider,
    invoke_configured_reasoning_provider,
)


class V4ProviderConfigTests(unittest.TestCase):
    def test_missing_provider_config_returns_safe_unavailable_result(self):
        config = ProviderConfig(enabled=False)
        provider = create_reasoning_provider(config)
        result = provider.invoke(self._request())

        self.assertEqual(result.status, "failure")
        self.assertEqual(result.error.error_code, "provider_unavailable")
        self.assertIsNone(result.response)

    def test_missing_required_fields_returns_configuration_missing(self):
        config = ProviderConfig(enabled=True, base_url="https://example.test")
        provider = create_reasoning_provider(config)
        result = provider.invoke(self._request())

        self.assertEqual(result.status, "failure")
        self.assertEqual(result.error.error_code, "configuration_missing")
        self.assertIn("api_key", result.error.message)

    def test_provider_config_loads_from_environment_safely(self):
        env = {
            ENV_ENABLED: "true",
            ENV_BASE_URL: "https://example.test/v1",
            ENV_API_KEY: "test-secret-key",
            ENV_MODEL: "test-model",
        }
        config = load_provider_config(env)

        self.assertTrue(config.enabled)
        self.assertEqual(config.base_url, "https://example.test/v1")
        self.assertEqual(config.api_key, "test-secret-key")
        self.assertEqual(config.model_name, "test-model")
        self.assertTrue(config.is_ready())

        exported = config.to_dict(include_secrets=False)
        self.assertIsNone(exported["api_key"])
        self.assertTrue(exported["api_key_configured"])

    def test_secrets_are_not_exposed_in_error_messages(self):
        secret = "super-secret-key-12345"
        message = sanitize_message(
            f"Authorization failed for Bearer {secret}",
            secret,
        )
        self.assertNotIn(secret, message)
        self.assertIn("***", message)

        config = self._ready_config(api_key=secret)

        def failing_http_post(url, headers, body, timeout_sec):
            return HttpResponse(status_code=401, body=json.dumps({"error": {"message": secret}}))

        provider = OpenAICompatibleReasoningProvider(config, http_post=failing_http_post)
        result = provider.invoke(self._request())

        self.assertEqual(result.status, "failure")
        self.assertNotIn(secret, result.error.message)

    def test_fake_provider_fallback_works(self):
        config = self._ready_config(fallback_mode="fake")

        def failing_http_post(url, headers, body, timeout_sec):
            return HttpResponse(status_code=503, body='{"error":{"message":"upstream unavailable"}}')

        result = invoke_configured_reasoning_provider(
            config,
            self._request(prompt_context={"goal": "fallback case"}),
            http_post=failing_http_post,
        )

        self.assertEqual(result.status, "fallback")
        self.assertIsNotNone(result.fallback)
        self.assertIsNotNone(result.fallback.fallback_response)
        self.assertTrue(result.fallback.fallback_response.structured_payload["deterministic"])

    def test_provider_failure_returns_structured_error(self):
        config = self._ready_config(fallback_mode="none")

        def failing_http_post(url, headers, body, timeout_sec):
            return HttpResponse(status_code=500, body='{"error":{"message":"server error"}}')

        result = invoke_configured_reasoning_provider(
            config,
            self._request(),
            http_post=failing_http_post,
        )

        self.assertEqual(result.status, "failure")
        self.assertEqual(result.error.error_code, "http_error")
        self.assertTrue(result.error.retryable)

    def test_timeout_style_failure_returns_structured_error(self):
        config = self._ready_config(fallback_mode="none")

        def timeout_http_post(url, headers, body, timeout_sec):
            raise TimeoutError("request timed out")

        result = invoke_configured_reasoning_provider(
            config,
            self._request(timeout_ms=1000),
            http_post=timeout_http_post,
        )

        self.assertEqual(result.status, "timeout")
        self.assertEqual(result.timeout.error.error_code, "timeout")

    def test_valid_mocked_http_response_parses_into_provider_response(self):
        config = self._ready_config()
        payload = {
            "goal_summary": "Inspect repository",
            "success_criteria": ["tests pass"],
        }

        def success_http_post(url, headers, body, timeout_sec):
            self.assertEqual(body["model"], config.model_name)
            return HttpResponse(
                status_code=200,
                body=json.dumps(
                    {
                        "choices": [
                            {
                                "message": {
                                    "content": json.dumps(payload),
                                }
                            }
                        ],
                        "usage": {
                            "prompt_tokens": 12,
                            "completion_tokens": 8,
                            "total_tokens": 20,
                        },
                    }
                ),
            )

        result = invoke_configured_reasoning_provider(
            config,
            self._request(),
            http_post=success_http_post,
        )

        self.assertEqual(result.status, "success")
        self.assertEqual(
            result.response.structured_payload["goal_summary"],
            "Inspect repository",
        )
        self.assertEqual(result.response.usage.total_tokens, 20)

    def test_invalid_mocked_http_response_fails_safely(self):
        config = self._ready_config(fallback_mode="none")

        def invalid_http_post(url, headers, body, timeout_sec):
            return HttpResponse(status_code=200, body="not-json")

        result = invoke_configured_reasoning_provider(
            config,
            self._request(),
            http_post=invalid_http_post,
        )

        self.assertEqual(result.status, "failure")
        self.assertEqual(result.error.error_code, "parse_failure")

    def test_no_real_api_key_required_for_tests(self):
        config = ProviderConfig(enabled=False)
        availability = check_provider_availability(config)
        self.assertFalse(availability.available)
        self.assertFalse(availability.configured)

    def test_no_real_network_call_required(self):
        called = {"count": 0}

        def counting_http_post(url, headers, body, timeout_sec):
            called["count"] += 1
            return HttpResponse(status_code=200, body='{"choices":[{"message":{"content":"{}"}}]}')

        config = self._ready_config()
        invoke_configured_reasoning_provider(
            config,
            self._request(),
            http_post=counting_http_post,
        )
        self.assertEqual(called["count"], 1)

        unavailable = create_reasoning_provider(ProviderConfig(enabled=False))
        unavailable.invoke(self._request())
        self.assertEqual(called["count"], 1)

    def test_provider_specific_code_does_not_leak_into_higher_layers(self):
        root = Path(__file__).resolve().parents[1]
        forbidden_paths = [
            root / "core" / "contracts" / "v4" / "reasoning.py",
        ]
        forbidden_tokens = {
            "openai_compatible_provider",
            "OpenAICompatibleReasoningProvider",
            "urllib.request",
        }
        for path in forbidden_paths:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            source = ast.unparse(tree)
            for token in forbidden_tokens:
                self.assertNotIn(token, source, msg=f"{token} leaked into {path.name}")

    def test_availability_check_reports_missing_fields(self):
        config = ProviderConfig(enabled=True, model_name="test-model")
        availability = check_provider_availability(config)

        self.assertFalse(availability.available)
        self.assertEqual(availability.reason, "configuration_missing")
        self.assertIn("base_url", availability.missing_fields)
        self.assertIn("api_key", availability.missing_fields)

    def _ready_config(self, **overrides):
        payload = {
            "enabled": True,
            "base_url": "https://example.test",
            "api_key": "test-key",
            "model_name": "test-model",
            "profile_id": "default",
            "fallback_mode": "fake",
        }
        payload.update(overrides)
        return ProviderConfig(**payload)

    def _request(self, **overrides):
        payload = {
            "profile_id": "default",
            "output_contract": "PlanDraft",
            "prompt_context": {"goal": "Plan repo work"},
            "timeout_ms": 30000,
        }
        payload.update(overrides)
        return ProviderRequest(**payload)


if __name__ == "__main__":
    unittest.main()
