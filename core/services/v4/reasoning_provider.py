# =========================================================
# FILE: core/services/v4/reasoning_provider.py
# JARVIS v4 - REASONING PROVIDER ABSTRACTION (Phase 2)
# =========================================================
#
# CONTRACT:
# - Provider-independent reasoning boundary
# - Deterministic fake provider for tests
# - No network calls or external SDKs
# - No v3.5 runtime integration
# =========================================================

import json

from core.contracts.v4.provider import (
    ModelProfile,
    ProviderCapability,
    ProviderError,
    ProviderFallbackResult,
    ProviderInvokeResult,
    ProviderRequest,
    ProviderResponse,
    ProviderTimeoutResult,
    UsageMetadata,
)

PROVIDER_NAME_FAKE = "fake-reasoning-provider"
DEFAULT_FAKE_PROFILE_ID = "fake-default"


class ReasoningProviderBase:
    provider_name = "abstract"

    def capability(self) -> ProviderCapability:
        raise NotImplementedError("capability_must_be_implemented")

    def invoke(self, request: ProviderRequest) -> ProviderInvokeResult:
        raise NotImplementedError("invoke_must_be_implemented")


class FakeReasoningProvider(ReasoningProviderBase):
    provider_name = PROVIDER_NAME_FAKE

    def __init__(
        self,
        *,
        profile: ModelProfile | None = None,
        available: bool = True,
        responses: dict[str, dict] | None = None,
    ):
        self.profile = profile or ModelProfile(
            profile_id=DEFAULT_FAKE_PROFILE_ID,
            provider_kind="fake",
            model_name="fake-reasoning-v1",
            supports_structured_output=True,
            max_output_tokens=1024,
            privacy_tier="local",
        )
        self.available = available
        self.responses = dict(responses or {})

    def capability(self) -> ProviderCapability:
        return ProviderCapability(
            provider_name=self.provider_name,
            provider_kind="fake",
            available=self.available,
            model_profiles=[self.profile],
            supports_streaming=False,
            requires_api_key=False,
        )

    def invoke(self, request: ProviderRequest) -> ProviderInvokeResult:
        if not self.available:
            error = ProviderError(
                error_code="provider_unavailable",
                message="Fake reasoning provider is unavailable",
                provider_name=self.provider_name,
                request_id=request.request_id,
                retryable=True,
            )
            return ProviderInvokeResult(
                status="failure",
                request_id=request.request_id,
                provider_name=self.provider_name,
                error=error,
            )

        simulate = request.prompt_context.get("simulate")
        if simulate == "failure":
            error = ProviderError(
                error_code="simulated_failure",
                message="Simulated provider failure",
                provider_name=self.provider_name,
                request_id=request.request_id,
                retryable=False,
            )
            return ProviderInvokeResult(
                status="failure",
                request_id=request.request_id,
                provider_name=self.provider_name,
                error=error,
            )

        if simulate == "timeout":
            error = ProviderError(
                error_code="timeout",
                message="Simulated provider timeout",
                provider_name=self.provider_name,
                request_id=request.request_id,
                retryable=True,
            )
            timeout = ProviderTimeoutResult(
                request_id=request.request_id,
                timeout_ms=request.timeout_ms,
                error=error,
            )
            return ProviderInvokeResult(
                status="timeout",
                request_id=request.request_id,
                provider_name=self.provider_name,
                timeout=timeout,
            )

        if simulate == "fallback":
            error = ProviderError(
                error_code="provider_unavailable",
                message="Primary profile unavailable; fallback required",
                provider_name=self.provider_name,
                request_id=request.request_id,
                retryable=False,
            )
            fallback = ProviderFallbackResult(
                request_id=request.request_id,
                fallback_reason="primary_profile_unavailable",
                fallback_profile_id=f"{self.profile.profile_id}-fallback",
                safe_message="Reasoning provider fallback path would be used here.",
                error=error,
            )
            return ProviderInvokeResult(
                status="fallback",
                request_id=request.request_id,
                provider_name=self.provider_name,
                fallback=fallback,
            )

        structured_payload = self._resolve_payload(request)
        usage = UsageMetadata(
            latency_ms=1,
            prompt_tokens=_estimate_tokens(request.prompt_context),
            completion_tokens=_estimate_tokens(structured_payload),
            total_tokens=_estimate_tokens(request.prompt_context)
            + _estimate_tokens(structured_payload),
            cost_estimate=0.0,
        )
        response = ProviderResponse(
            request_id=request.request_id,
            provider_name=self.provider_name,
            profile_id=request.profile_id,
            output_contract=request.output_contract,
            structured_payload=structured_payload,
            raw_text=json.dumps(structured_payload, sort_keys=True),
            usage=usage,
        )
        return ProviderInvokeResult(
            status="success",
            request_id=request.request_id,
            provider_name=self.provider_name,
            response=response,
        )

    def _resolve_payload(self, request: ProviderRequest) -> dict:
        override_key = request.prompt_context.get("response_key")
        if isinstance(override_key, str) and override_key in self.responses:
            payload = dict(self.responses[override_key])
            payload.setdefault("output_contract", request.output_contract)
            payload.setdefault("request_id", request.request_id)
            return payload

        if request.output_contract in self.responses:
            payload = dict(self.responses[request.output_contract])
            payload.setdefault("output_contract", request.output_contract)
            payload.setdefault("request_id", request.request_id)
            return payload

        goal = request.prompt_context.get("goal", request.output_contract)
        return {
            "output_contract": request.output_contract,
            "request_id": request.request_id,
            "goal": goal,
            "provider": self.provider_name,
            "deterministic": True,
        }


def _estimate_tokens(value) -> int:
    serialized = json.dumps(value, sort_keys=True, default=str)
    return max(1, len(serialized) // 4)


def invoke_reasoning_provider(
    provider: ReasoningProviderBase,
    request: ProviderRequest,
) -> ProviderInvokeResult:
    if not isinstance(provider, ReasoningProviderBase):
        raise ValueError("provider_must_be_reasoning_provider_base")
    if not isinstance(request, ProviderRequest):
        raise ValueError("request_must_be_provider_request")
    return provider.invoke(request)
