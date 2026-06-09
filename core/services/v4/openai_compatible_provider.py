# =========================================================
# FILE: core/services/v4/openai_compatible_provider.py
# JARVIS v4 - OPENAI-COMPATIBLE HTTP REASONING PROVIDER (Phase 3)
# =========================================================
#
# CONTRACT:
# - Generic OpenAI-compatible HTTP adapter only
# - No vendor SDK
# - Injectable HTTP transport for tests
# - No v3.5 runtime integration
# =========================================================

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from core.contracts.v4.provider import (
    ModelProfile,
    ProviderCapability,
    ProviderError,
    ProviderInvokeResult,
    ProviderRequest,
    ProviderResponse,
    ProviderTimeoutResult,
    UsageMetadata,
)
from core.contracts.v4.provider_config import ProviderConfig
from core.services.v4.reasoning_provider import ReasoningProviderBase

PROVIDER_NAME = "openai-compatible-reasoning-provider"


@dataclass(frozen=True)
class HttpResponse:
    status_code: int
    body: str


def sanitize_message(message: str, secret: str | None) -> str:
    if not secret or not message:
        return message
    return message.replace(secret, "***")


def _join_url(base_url: str, path: str) -> str:
    return f"{base_url.rstrip('/')}/{path.lstrip('/')}"


def default_http_post(url: str, headers: dict, body: dict, timeout_sec: float) -> HttpResponse:
    payload = json.dumps(body).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=payload,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_sec) as response:
            return HttpResponse(
                status_code=response.status,
                body=response.read().decode("utf-8"),
            )
    except urllib.error.HTTPError as error:
        body_text = error.read().decode("utf-8", errors="replace")
        return HttpResponse(status_code=error.code, body=body_text)
    except TimeoutError as error:
        raise TimeoutError(str(error)) from error
    except urllib.error.URLError as error:
        reason = getattr(error, "reason", error)
        if isinstance(reason, TimeoutError):
            raise TimeoutError(str(reason)) from error
        raise ConnectionError(str(reason)) from error


class OpenAICompatibleReasoningProvider(ReasoningProviderBase):
    provider_name = PROVIDER_NAME

    def __init__(
        self,
        config: ProviderConfig,
        *,
        http_post=default_http_post,
    ):
        if not isinstance(config, ProviderConfig):
            raise ValueError("config_must_be_provider_config")
        if not config.is_ready():
            raise ValueError("provider_config_not_ready")
        self.config = config
        self.http_post = http_post
        self.profile = ModelProfile(
            profile_id=config.profile_id,
            provider_kind="openai_compatible",
            model_name=config.model_name,
            max_output_tokens=config.max_output_tokens,
            privacy_tier="cloud",
        )

    def capability(self) -> ProviderCapability:
        return ProviderCapability(
            provider_name=self.provider_name,
            provider_kind="openai_compatible",
            available=True,
            model_profiles=[self.profile],
            requires_api_key=True,
        )

    def invoke(self, request: ProviderRequest) -> ProviderInvokeResult:
        started = time.monotonic()
        try:
            http_response = self._post_chat_completion(request)
        except TimeoutError as error:
            return self._timeout_result(request, str(error))
        except ConnectionError as error:
            return self._failure_result(
                request,
                error_code="http_error",
                message=sanitize_message(str(error), self.config.api_key),
                retryable=True,
            )

        latency_ms = int((time.monotonic() - started) * 1000)
        if http_response.status_code >= 400:
            return self._failure_result(
                request,
                error_code="http_error",
                message=sanitize_message(
                    self._extract_error_message(http_response.body),
                    self.config.api_key,
                ),
                retryable=http_response.status_code >= 500,
            )

        try:
            payload = json.loads(http_response.body)
            content, usage = self._extract_completion(payload)
            structured_payload = self._parse_structured_payload(content, request)
        except (json.JSONDecodeError, ValueError, TypeError) as error:
            return self._failure_result(
                request,
                error_code="parse_failure",
                message=sanitize_message(str(error), self.config.api_key),
                retryable=False,
            )

        response = ProviderResponse(
            request_id=request.request_id,
            provider_name=self.provider_name,
            profile_id=request.profile_id,
            output_contract=request.output_contract,
            structured_payload=structured_payload,
            raw_text=content,
            usage=usage or UsageMetadata(latency_ms=latency_ms),
        )
        if response.usage.latency_ms == 0:
            response.usage.latency_ms = latency_ms
        return ProviderInvokeResult(
            status="success",
            request_id=request.request_id,
            provider_name=self.provider_name,
            response=response,
        )

    def _post_chat_completion(self, request: ProviderRequest) -> HttpResponse:
        url = _join_url(self.config.base_url, self.config.chat_completions_path)
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self.config.model_name,
            "messages": self._build_messages(request),
            "max_tokens": self.config.max_output_tokens,
        }
        timeout_sec = request.timeout_ms / 1000.0
        return self.http_post(url, headers, body, timeout_sec)

    def _build_messages(self, request: ProviderRequest) -> list[dict]:
        system_prompt = (
            "Return valid JSON only for the requested structured output contract "
            f"named {request.output_contract}."
        )
        user_prompt = json.dumps(
            {
                "output_contract": request.output_contract,
                "prompt_context": request.prompt_context,
            },
            sort_keys=True,
        )
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

    def _extract_completion(self, payload: dict) -> tuple[str, UsageMetadata | None]:
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ValueError("missing_choices")
        message = choices[0].get("message", {})
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("missing_message_content")
        usage_payload = payload.get("usage")
        usage = None
        if isinstance(usage_payload, dict):
            usage = UsageMetadata(
                latency_ms=0,
                prompt_tokens=int(usage_payload.get("prompt_tokens", 0)),
                completion_tokens=int(usage_payload.get("completion_tokens", 0)),
                total_tokens=int(usage_payload.get("total_tokens", 0)),
            )
        return content, usage

    def _parse_structured_payload(
        self,
        content: str,
        request: ProviderRequest,
    ) -> dict:
        parsed = json.loads(content)
        if not isinstance(parsed, dict):
            raise ValueError("structured_payload_must_be_dict")
        parsed.setdefault("output_contract", request.output_contract)
        parsed.setdefault("request_id", request.request_id)
        return parsed

    def _extract_error_message(self, body: str) -> str:
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            return body[:500] or "http_error"
        if isinstance(payload, dict):
            error = payload.get("error")
            if isinstance(error, dict) and error.get("message"):
                return str(error["message"])
            if payload.get("message"):
                return str(payload["message"])
        return body[:500] or "http_error"

    def _failure_result(
        self,
        request: ProviderRequest,
        *,
        error_code: str,
        message: str,
        retryable: bool,
    ) -> ProviderInvokeResult:
        error = ProviderError(
            error_code=error_code,
            message=message,
            provider_name=self.provider_name,
            request_id=request.request_id,
            retryable=retryable,
        )
        return ProviderInvokeResult(
            status="failure",
            request_id=request.request_id,
            provider_name=self.provider_name,
            error=error,
        )

    def _timeout_result(
        self,
        request: ProviderRequest,
        message: str,
    ) -> ProviderInvokeResult:
        error = ProviderError(
            error_code="timeout",
            message=sanitize_message(message, self.config.api_key),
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
