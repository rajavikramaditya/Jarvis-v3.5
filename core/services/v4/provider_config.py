# =========================================================
# FILE: core/services/v4/provider_config.py
# JARVIS v4 - REASONING PROVIDER CONFIG LOADER (Phase 3)
# =========================================================
#
# CONTRACT:
# - Environment/config loading only
# - No network calls
# - No v3.5 runtime integration
# =========================================================

import os

from core.contracts.v4.provider_config import ProviderAvailabilityCheck, ProviderConfig

ENV_ENABLED = "JARVIS_V4_REASONING_ENABLED"
ENV_BASE_URL = "JARVIS_V4_REASONING_BASE_URL"
ENV_API_KEY = "JARVIS_V4_REASONING_API_KEY"
ENV_MODEL = "JARVIS_V4_REASONING_MODEL"
ENV_PROFILE_ID = "JARVIS_V4_REASONING_PROFILE_ID"
ENV_TIMEOUT_MS = "JARVIS_V4_REASONING_TIMEOUT_MS"
ENV_MAX_TOKENS = "JARVIS_V4_REASONING_MAX_TOKENS"
ENV_FALLBACK_MODE = "JARVIS_V4_REASONING_FALLBACK_MODE"
ENV_CHAT_PATH = "JARVIS_V4_REASONING_CHAT_PATH"

PROVIDER_NAME_CONFIGURED = "configured-reasoning-provider"
PROVIDER_NAME_UNAVAILABLE = "unavailable-reasoning-provider"


def _parse_bool(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None, default: int) -> int:
    if value is None or not value.strip():
        return default
    return int(value.strip())


def load_provider_config(environ: dict[str, str] | None = None) -> ProviderConfig:
    env = os.environ if environ is None else environ
    fallback_mode = env.get(ENV_FALLBACK_MODE, "fake").strip().lower()
    if fallback_mode not in {"none", "fake"}:
        fallback_mode = "fake"
    return ProviderConfig(
        enabled=_parse_bool(env.get(ENV_ENABLED)),
        base_url=env.get(ENV_BASE_URL),
        api_key=env.get(ENV_API_KEY),
        model_name=env.get(ENV_MODEL),
        profile_id=env.get(ENV_PROFILE_ID, "default") or "default",
        timeout_ms=_parse_int(env.get(ENV_TIMEOUT_MS), 30000),
        max_output_tokens=_parse_int(env.get(ENV_MAX_TOKENS), 1024),
        fallback_mode=fallback_mode,
        chat_completions_path=env.get(ENV_CHAT_PATH, "/v1/chat/completions")
        or "/v1/chat/completions",
    )


def check_provider_availability(
    config: ProviderConfig,
) -> ProviderAvailabilityCheck:
    if not isinstance(config, ProviderConfig):
        raise ValueError("config_must_be_provider_config")

    if not config.enabled:
        return ProviderAvailabilityCheck(
            available=False,
            configured=False,
            enabled=False,
            provider_name=PROVIDER_NAME_UNAVAILABLE,
            reason="provider_disabled",
            requires_api_key=True,
            missing_fields=[],
        )

    missing = config.missing_required_fields()
    if missing:
        return ProviderAvailabilityCheck(
            available=False,
            configured=False,
            enabled=True,
            provider_name=PROVIDER_NAME_UNAVAILABLE,
            reason="configuration_missing",
            requires_api_key=True,
            missing_fields=missing,
        )

    return ProviderAvailabilityCheck(
        available=True,
        configured=True,
        enabled=True,
        provider_name=PROVIDER_NAME_CONFIGURED,
        reason="ready",
        requires_api_key=True,
        missing_fields=[],
    )


def describe_provider_teacher_availability(
    config: ProviderConfig | None = None,
    *,
    load_from_env: bool = True,
) -> ProviderAvailabilityCheck:
    """Expose provider availability for provider-teacher routing without network."""
    if config is None and load_from_env:
        config = load_provider_config()
    if config is None:
        return ProviderAvailabilityCheck(
            available=False,
            configured=False,
            enabled=False,
            provider_name=PROVIDER_NAME_UNAVAILABLE,
            reason="unconfigured",
            requires_api_key=True,
            missing_fields=[],
        )
    return check_provider_availability(config)
