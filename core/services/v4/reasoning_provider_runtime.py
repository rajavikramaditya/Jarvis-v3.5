# =========================================================
# FILE: core/services/v4/reasoning_provider_runtime.py
# JARVIS v4 - CONFIGURED REASONING PROVIDER RUNTIME (Phase 3)
# =========================================================
#
# CONTRACT:
# - Provider factory and safe fallback wrapper
# - No v3.5 runtime integration
# - No network calls unless primary provider is invoked
# =========================================================

from core.contracts.v4.provider import (
    ProviderCapability,
    ProviderError,
    ProviderFallbackResult,
    ProviderInvokeResult,
    ProviderRequest,
)
from core.contracts.v4.provider_config import ProviderConfig
from core.services.v4.openai_compatible_provider import OpenAICompatibleReasoningProvider
from core.services.v4.provider_config import (
    PROVIDER_NAME_CONFIGURED,
    PROVIDER_NAME_UNAVAILABLE,
    check_provider_availability,
)
from core.services.v4.reasoning_provider import (
    DEFAULT_FAKE_PROFILE_ID,
    FakeReasoningProvider,
    ReasoningProviderBase,
    invoke_reasoning_provider,
)


class UnavailableReasoningProvider(ReasoningProviderBase):
    provider_name = PROVIDER_NAME_UNAVAILABLE

    def __init__(self, *, reason: str, missing_fields: list[str] | None = None):
        self.reason = reason
        self.missing_fields = list(missing_fields or [])

    def capability(self) -> ProviderCapability:
        return ProviderCapability(
            provider_name=self.provider_name,
            provider_kind="deterministic",
            available=False,
            model_profiles=[],
            requires_api_key=True,
        )

    def invoke(self, request: ProviderRequest) -> ProviderInvokeResult:
        if self.reason == "configuration_missing":
            error_code = "configuration_missing"
            message = (
                "Reasoning provider is not configured. "
                f"Missing: {', '.join(self.missing_fields) or 'required settings'}"
            )
        elif self.reason == "provider_disabled":
            error_code = "provider_unavailable"
            message = "Reasoning provider is disabled."
        else:
            error_code = "provider_unavailable"
            message = "Reasoning provider is unavailable."

        error = ProviderError(
            error_code=error_code,
            message=message,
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


class SafeFallbackReasoningProvider(ReasoningProviderBase):
    provider_name = PROVIDER_NAME_CONFIGURED

    def __init__(
        self,
        config: ProviderConfig,
        primary: ReasoningProviderBase,
        fallback: ReasoningProviderBase | None = None,
    ):
        if not isinstance(config, ProviderConfig):
            raise ValueError("config_must_be_provider_config")
        self.config = config
        self.primary = primary
        self.fallback = fallback or FakeReasoningProvider()

    def capability(self) -> ProviderCapability:
        availability = check_provider_availability(self.config)
        primary_capability = self.primary.capability()
        return ProviderCapability(
            provider_name=self.provider_name,
            provider_kind=primary_capability.provider_kind,
            available=availability.available,
            model_profiles=primary_capability.model_profiles,
            supports_streaming=primary_capability.supports_streaming,
            requires_api_key=primary_capability.requires_api_key,
        )

    def invoke(self, request: ProviderRequest) -> ProviderInvokeResult:
        availability = check_provider_availability(self.config)
        if not availability.available:
            return UnavailableReasoningProvider(
                reason=availability.reason,
                missing_fields=availability.missing_fields,
            ).invoke(request)

        primary_result = self.primary.invoke(request)
        if primary_result.status == "success" or not self.config.fallback_enabled():
            return primary_result

        fallback_result = self.fallback.invoke(request)
        return self._wrap_fallback(primary_result, fallback_result, request)

    def _wrap_fallback(
        self,
        primary_result: ProviderInvokeResult,
        fallback_result: ProviderInvokeResult,
        request: ProviderRequest,
    ) -> ProviderInvokeResult:
        primary_error = self._primary_error(primary_result)
        fallback_response = (
            fallback_result.response
            if fallback_result.status == "success"
            else None
        )
        safe_message = (
            "Primary reasoning provider failed; deterministic fallback was used."
            if fallback_response is not None
            else "Primary reasoning provider failed; fallback did not produce a response."
        )
        fallback = ProviderFallbackResult(
            request_id=request.request_id,
            fallback_reason="primary_provider_failed",
            fallback_profile_id=DEFAULT_FAKE_PROFILE_ID,
            safe_message=safe_message,
            error=primary_error,
            fallback_response=fallback_response,
        )
        return ProviderInvokeResult(
            status="fallback",
            request_id=request.request_id,
            provider_name=self.provider_name,
            fallback=fallback,
        )

    def _primary_error(self, primary_result: ProviderInvokeResult) -> ProviderError:
        if primary_result.error is not None:
            return primary_result.error
        if primary_result.timeout is not None:
            return primary_result.timeout.error
        return ProviderError(
            error_code="provider_unavailable",
            message="Primary reasoning provider failed.",
            provider_name=self.primary.provider_name,
            request_id=primary_result.request_id,
            retryable=False,
        )


def create_reasoning_provider(
    config: ProviderConfig,
    *,
    http_post=None,
    fallback: ReasoningProviderBase | None = None,
) -> ReasoningProviderBase:
    if not isinstance(config, ProviderConfig):
        raise ValueError("config_must_be_provider_config")

    availability = check_provider_availability(config)
    if not availability.available:
        return UnavailableReasoningProvider(
            reason=availability.reason,
            missing_fields=availability.missing_fields,
        )

    primary = OpenAICompatibleReasoningProvider(config, http_post=http_post)
    return SafeFallbackReasoningProvider(config, primary, fallback=fallback)


def invoke_configured_reasoning_provider(
    config: ProviderConfig,
    request: ProviderRequest,
    *,
    http_post=None,
    fallback: ReasoningProviderBase | None = None,
) -> ProviderInvokeResult:
    provider = create_reasoning_provider(
        config,
        http_post=http_post,
        fallback=fallback,
    )
    return invoke_reasoning_provider(provider, request)


def unavailable_provider_result(request: ProviderRequest) -> ProviderInvokeResult:
    provider = UnavailableReasoningProvider(reason="configuration_missing")
    return provider.invoke(request)


def invoke_provider_teacher_request(
    config: ProviderConfig,
    request: ProviderRequest,
    *,
    http_post=None,
    fallback: ReasoningProviderBase | None = None,
) -> ProviderInvokeResult:
    """Invoke provider through configured runtime for teacher contracts only."""
    return invoke_configured_reasoning_provider(
        config,
        request,
        http_post=http_post,
        fallback=fallback or FakeReasoningProvider(),
    )
