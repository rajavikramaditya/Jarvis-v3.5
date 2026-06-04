# =========================================================
# FILE: core/contracts/config.py
# JARVIS v3.5 - FOUNDATION CONFIG CONTRACTS
# =========================================================
#
# CONTRACT:
# - Settings shape and validation only
# - No .env reads
# - No YAML loading
# - No filesystem writes
# - No runtime integration
# =========================================================

from dataclasses import dataclass


ENVIRONMENTS = {
    "dev",
    "test",
    "prod",
}


def _require_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload_must_be_dict")


def _require_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value


def _require_bool(value, field_name):
    if not isinstance(value, bool):
        raise ValueError(f"{field_name}_must_be_bool")
    return value


def _validate_environment(value):
    if value not in ENVIRONMENTS:
        raise ValueError("invalid_environment")
    return value


@dataclass
class PathSettings:
    state_dir: str
    cache_dir: str
    artifact_dir: str
    semantic_memory_db: str
    memory_db: str

    def __post_init__(self):
        self.state_dir = _require_text(self.state_dir, "state_dir")
        self.cache_dir = _require_text(self.cache_dir, "cache_dir")
        self.artifact_dir = _require_text(self.artifact_dir, "artifact_dir")
        self.semantic_memory_db = _require_text(
            self.semantic_memory_db,
            "semantic_memory_db",
        )
        self.memory_db = _require_text(self.memory_db, "memory_db")

    def to_dict(self):
        return {
            "state_dir": self.state_dir,
            "cache_dir": self.cache_dir,
            "artifact_dir": self.artifact_dir,
            "semantic_memory_db": self.semantic_memory_db,
            "memory_db": self.memory_db,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            state_dir=payload.get("state_dir"),
            cache_dir=payload.get("cache_dir"),
            artifact_dir=payload.get("artifact_dir"),
            semantic_memory_db=payload.get("semantic_memory_db"),
            memory_db=payload.get("memory_db"),
        )


@dataclass
class ModelSettings:
    local_model_enabled: bool
    cloud_model_enabled: bool
    default_reasoning_provider: str
    default_embedding_provider: str

    def __post_init__(self):
        self.local_model_enabled = _require_bool(
            self.local_model_enabled,
            "local_model_enabled",
        )
        self.cloud_model_enabled = _require_bool(
            self.cloud_model_enabled,
            "cloud_model_enabled",
        )
        self.default_reasoning_provider = _require_text(
            self.default_reasoning_provider,
            "default_reasoning_provider",
        )
        self.default_embedding_provider = _require_text(
            self.default_embedding_provider,
            "default_embedding_provider",
        )

    def to_dict(self):
        return {
            "local_model_enabled": self.local_model_enabled,
            "cloud_model_enabled": self.cloud_model_enabled,
            "default_reasoning_provider": self.default_reasoning_provider,
            "default_embedding_provider": self.default_embedding_provider,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            local_model_enabled=payload.get("local_model_enabled"),
            cloud_model_enabled=payload.get("cloud_model_enabled"),
            default_reasoning_provider=payload.get("default_reasoning_provider"),
            default_embedding_provider=payload.get("default_embedding_provider"),
        )


@dataclass
class FeatureFlags:
    semantic_memory_enabled: bool
    runtime_lifecycle_enabled: bool
    approvals_enabled: bool
    telemetry_enabled: bool
    voice_enabled: bool
    code_agent_enabled: bool

    def __post_init__(self):
        self.semantic_memory_enabled = _require_bool(
            self.semantic_memory_enabled,
            "semantic_memory_enabled",
        )
        self.runtime_lifecycle_enabled = _require_bool(
            self.runtime_lifecycle_enabled,
            "runtime_lifecycle_enabled",
        )
        self.approvals_enabled = _require_bool(
            self.approvals_enabled,
            "approvals_enabled",
        )
        self.telemetry_enabled = _require_bool(
            self.telemetry_enabled,
            "telemetry_enabled",
        )
        self.voice_enabled = _require_bool(self.voice_enabled, "voice_enabled")
        self.code_agent_enabled = _require_bool(
            self.code_agent_enabled,
            "code_agent_enabled",
        )

    def to_dict(self):
        return {
            "semantic_memory_enabled": self.semantic_memory_enabled,
            "runtime_lifecycle_enabled": self.runtime_lifecycle_enabled,
            "approvals_enabled": self.approvals_enabled,
            "telemetry_enabled": self.telemetry_enabled,
            "voice_enabled": self.voice_enabled,
            "code_agent_enabled": self.code_agent_enabled,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            semantic_memory_enabled=payload.get("semantic_memory_enabled"),
            runtime_lifecycle_enabled=payload.get("runtime_lifecycle_enabled"),
            approvals_enabled=payload.get("approvals_enabled"),
            telemetry_enabled=payload.get("telemetry_enabled"),
            voice_enabled=payload.get("voice_enabled"),
            code_agent_enabled=payload.get("code_agent_enabled"),
        )


@dataclass
class Settings:
    environment: str
    paths: PathSettings
    models: ModelSettings
    features: FeatureFlags

    def __post_init__(self):
        self.environment = _validate_environment(self.environment)

        if isinstance(self.paths, dict):
            self.paths = PathSettings.from_dict(self.paths)

        if isinstance(self.models, dict):
            self.models = ModelSettings.from_dict(self.models)

        if isinstance(self.features, dict):
            self.features = FeatureFlags.from_dict(self.features)

        if not isinstance(self.paths, PathSettings):
            raise ValueError("paths_must_be_path_settings")

        if not isinstance(self.models, ModelSettings):
            raise ValueError("models_must_be_model_settings")

        if not isinstance(self.features, FeatureFlags):
            raise ValueError("features_must_be_feature_flags")

    def to_dict(self):
        return {
            "environment": self.environment,
            "paths": self.paths.to_dict(),
            "models": self.models.to_dict(),
            "features": self.features.to_dict(),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            environment=payload.get("environment"),
            paths=payload.get("paths"),
            models=payload.get("models"),
            features=payload.get("features"),
        )
