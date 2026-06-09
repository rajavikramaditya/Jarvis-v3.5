import ast
import unittest
from pathlib import Path

from core.contracts.v4.provider import (
    ModelProfile,
    ProviderCapability,
    ProviderError,
    ProviderInvokeResult,
    ProviderRequest,
    ProviderResponse,
    UsageMetadata,
)
from core.services.v4.reasoning_provider import (
    FakeReasoningProvider,
    invoke_reasoning_provider,
)


class V4ReasoningProviderTests(unittest.TestCase):
    def test_fake_provider_success(self):
        provider = FakeReasoningProvider()
        request = self._request(prompt_context={"goal": "Plan repo work"})
        result = invoke_reasoning_provider(provider, request)

        self.assertEqual(result.status, "success")
        self.assertIsNotNone(result.response)
        self.assertEqual(result.response.output_contract, "PlanDraft")
        self.assertTrue(result.response.structured_payload["deterministic"])
        self.assertIsNotNone(result.response.usage)
        self.assertGreater(result.response.usage.total_tokens, 0)

    def test_fake_provider_failure(self):
        provider = FakeReasoningProvider()
        request = self._request(prompt_context={"simulate": "failure"})
        result = provider.invoke(request)

        self.assertEqual(result.status, "failure")
        self.assertEqual(result.error.error_code, "simulated_failure")
        self.assertIsNone(result.response)

    def test_fake_provider_timeout_result(self):
        provider = FakeReasoningProvider()
        request = self._request(prompt_context={"simulate": "timeout"})
        result = provider.invoke(request)

        self.assertEqual(result.status, "timeout")
        self.assertEqual(result.timeout.error.error_code, "timeout")
        self.assertEqual(result.timeout.timeout_ms, request.timeout_ms)

    def test_fake_provider_fallback_result(self):
        provider = FakeReasoningProvider()
        request = self._request(prompt_context={"simulate": "fallback"})
        result = provider.invoke(request)

        self.assertEqual(result.status, "fallback")
        self.assertIn("fallback", result.fallback.fallback_profile_id)
        self.assertEqual(result.fallback.error.error_code, "provider_unavailable")

    def test_provider_request_response_serialization_round_trip(self):
        request = self._request(request_id="req-1")
        restored_request = ProviderRequest.from_dict(request.to_dict())
        self.assertEqual(restored_request.request_id, "req-1")

        response = ProviderResponse(
            request_id=request.request_id,
            provider_name="fake-reasoning-provider",
            profile_id="fake-default",
            output_contract="PlanDraft",
            structured_payload={"goal_summary": "Inspect repo"},
            usage=UsageMetadata(latency_ms=2, prompt_tokens=10, completion_tokens=5, total_tokens=15),
        )
        restored_response = ProviderResponse.from_dict(response.to_dict())
        self.assertEqual(restored_response.structured_payload["goal_summary"], "Inspect repo")
        self.assertEqual(restored_response.usage.total_tokens, 15)

    def test_provider_capability_metadata(self):
        profile = ModelProfile(
            profile_id="fake-default",
            provider_kind="fake",
            model_name="fake-reasoning-v1",
        )
        capability = ProviderCapability(
            provider_name="fake-reasoning-provider",
            provider_kind="fake",
            available=True,
            model_profiles=[profile],
            requires_api_key=False,
        )
        restored = ProviderCapability.from_dict(capability.to_dict())
        self.assertFalse(restored.requires_api_key)
        self.assertEqual(restored.model_profiles[0].profile_id, "fake-default")

    def test_provider_unavailable_when_not_available(self):
        provider = FakeReasoningProvider(available=False)
        result = provider.invoke(self._request())
        self.assertEqual(result.status, "failure")
        self.assertEqual(result.error.error_code, "provider_unavailable")
        self.assertTrue(result.error.retryable)

    def test_provider_invoke_result_requires_matching_payload(self):
        with self.assertRaises(ValueError) as error:
            ProviderInvokeResult(
                status="success",
                request_id="req-1",
                provider_name="fake-reasoning-provider",
            )
        self.assertEqual(str(error.exception), "missing_provider_response")

    def test_deterministic_override_response(self):
        provider = FakeReasoningProvider(
            responses={
                "plan_case": {"goal_summary": "Safe repo plan", "success_criteria": ["tests pass"]},
            }
        )
        request = self._request(
            prompt_context={"response_key": "plan_case", "goal": "ignored"},
        )
        result = provider.invoke(request)
        self.assertEqual(result.response.structured_payload["goal_summary"], "Safe repo plan")

    def test_provider_module_has_no_external_provider_imports(self):
        root = Path(__file__).resolve().parents[1]
        module_paths = [
            root / "core" / "services" / "v4" / "reasoning_provider.py",
            root / "core" / "contracts" / "v4" / "provider.py",
            root / "core" / "ports" / "v4" / "reasoning_provider.py",
        ]
        forbidden = {
            "openai",
            "anthropic",
            "groq",
            "ollama",
            "langchain",
            "litellm",
            "httpx",
            "requests",
        }
        for path in module_paths:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = {
                alias.name.split(".")[0]
                for node in ast.walk(tree)
                if isinstance(node, ast.Import)
                for alias in node.names
            }
            imports.update(
                node.module.split(".")[0]
                for node in ast.walk(tree)
                if isinstance(node, ast.ImportFrom) and node.module
            )
            self.assertFalse(forbidden & imports, msg=f"forbidden import in {path.name}")

    def test_invoke_helper_rejects_invalid_provider(self):
        with self.assertRaises(ValueError) as error:
            invoke_reasoning_provider(object(), self._request())
        self.assertEqual(str(error.exception), "provider_must_be_reasoning_provider_base")

    def _request(self, **overrides):
        payload = {
            "profile_id": "fake-default",
            "output_contract": "PlanDraft",
            "prompt_context": {"goal": "default"},
            "timeout_ms": 30000,
        }
        payload.update(overrides)
        return ProviderRequest(**payload)


if __name__ == "__main__":
    unittest.main()
