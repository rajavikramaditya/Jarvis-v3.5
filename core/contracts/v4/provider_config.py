# =========================================================
# FILE: core/contracts/v4/provider_config.py
# JARVIS v4 - REASONING PROVIDER CONFIG CONTRACTS (Phase 3)
# =========================================================
#
# CONTRACT:
# - Configuration shape and validation only
# - No environment reads
# - No network calls
# - No runtime integration
# =========================================================

from dataclasses import dataclass, field


V4_REASONING_FALLBACK_MODES = {
    "none",
    "fake",
}


def _require_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload_must_be_dict")


def _require_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value


def _validate_optional_text(value, field_name):
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped else None


def _require_bool(value, field_name):
    if not isinstance(value, bool):
        raise ValueError(f"{field_name}_must_be_bool")
    return value


def _validate_choice(value, allowed, field_name):
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return value


def _validate_positive_int(value, field_name):
    if not isinstance(value, int):
        raise ValueError(f"{field_name}_must_be_int")
    if value <= 0:
        raise ValueError(f"invalid_{field_name}")
    return value


def _validate_non_negative_int(value, field_name):
    if not isinstance(value, int):
        raise ValueError(f"{field_name}_must_be_int")
    if value < 0:
        raise ValueError(f"invalid_{field_name}")
    return value


def _validate_optional_text_list(value, field_name):
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")
    return [item for item in value if isinstance(item, str) and item.strip()]


@dataclass
class ProviderConfig:
    enabled: bool = False
    base_url: str | None = None
    api_key: str | None = None
    model_name: str | None = None
    profile_id: str = "default"
    timeout_ms: int = 30000
    max_output_tokens: int = 1024
    fallback_mode: str = "fake"
    chat_completions_path: str = "/v1/chat/completions"

    def __post_init__(self):
        self.enabled = _require_bool(self.enabled, "enabled")
        self.base_url = _validate_optional_text(self.base_url, "base_url")
        self.api_key = _validate_optional_text(self.api_key, "api_key")
        self.model_name = _validate_optional_text(self.model_name, "model_name")
        self.profile_id = _require_text(self.profile_id, "profile_id")
        self.timeout_ms = _validate_positive_int(self.timeout_ms, "timeout_ms")
        self.max_output_tokens = _validate_positive_int(
            self.max_output_tokens,
            "max_output_tokens",
        )
        self.fallback_mode = _validate_choice(
            self.fallback_mode,
            V4_REASONING_FALLBACK_MODES,
            "fallback_mode",
        )
        self.chat_completions_path = _require_text(
            self.chat_completions_path,
            "chat_completions_path",
        )

    def missing_required_fields(self) -> list[str]:
        if not self.enabled:
            return []
        missing = []
        if not self.base_url:
            missing.append("base_url")
        if not self.api_key:
            missing.append("api_key")
        if not self.model_name:
            missing.append("model_name")
        return missing

    def is_ready(self) -> bool:
        return self.enabled and not self.missing_required_fields()

    def fallback_enabled(self) -> bool:
        return self.fallback_mode == "fake"

    def to_dict(self, *, include_secrets: bool = False):
        return {
            "enabled": self.enabled,
            "base_url": self.base_url,
            "api_key": self.api_key if include_secrets else None,
            "api_key_configured": bool(self.api_key),
            "model_name": self.model_name,
            "profile_id": self.profile_id,
            "timeout_ms": self.timeout_ms,
            "max_output_tokens": self.max_output_tokens,
            "fallback_mode": self.fallback_mode,
            "chat_completions_path": self.chat_completions_path,
            "ready": self.is_ready(),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            enabled=payload.get("enabled", False),
            base_url=payload.get("base_url"),
            api_key=payload.get("api_key"),
            model_name=payload.get("model_name"),
            profile_id=payload.get("profile_id", "default"),
            timeout_ms=payload.get("timeout_ms", 30000),
            max_output_tokens=payload.get("max_output_tokens", 1024),
            fallback_mode=payload.get("fallback_mode", "fake"),
            chat_completions_path=payload.get(
                "chat_completions_path",
                "/v1/chat/completions",
            ),
        )


@dataclass
class ProviderAvailabilityCheck:
    available: bool
    configured: bool
    enabled: bool
    provider_name: str
    reason: str
    requires_api_key: bool
    missing_fields: list[str] = field(default_factory=list)

    def __post_init__(self):
        self.available = _require_bool(self.available, "available")
        self.configured = _require_bool(self.configured, "configured")
        self.enabled = _require_bool(self.enabled, "enabled")
        self.provider_name = _require_text(self.provider_name, "provider_name")
        self.reason = _require_text(self.reason, "reason")
        self.requires_api_key = _require_bool(
            self.requires_api_key,
            "requires_api_key",
        )
        self.missing_fields = _validate_optional_text_list(
            self.missing_fields,
            "missing_fields",
        )

    def to_dict(self):
        return {
            "available": self.available,
            "configured": self.configured,
            "enabled": self.enabled,
            "provider_name": self.provider_name,
            "reason": self.reason,
            "requires_api_key": self.requires_api_key,
            "missing_fields": list(self.missing_fields),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            available=payload.get("available", False),
            configured=payload.get("configured", False),
            enabled=payload.get("enabled", False),
            provider_name=payload.get("provider_name", "unknown"),
            reason=payload.get("reason", "unknown"),
            requires_api_key=payload.get("requires_api_key", False),
            missing_fields=payload.get("missing_fields", []),
        )
