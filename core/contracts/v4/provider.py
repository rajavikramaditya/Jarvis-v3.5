# =========================================================
# FILE: core/contracts/v4/provider.py
# JARVIS v4 - REASONING PROVIDER CONTRACTS (Phase 2)
# =========================================================
#
# CONTRACT:
# - Provider-layer structured shapes only
# - No network calls
# - No provider SDK integration
# - No runtime integration
# =========================================================

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

from core.contracts.v4.reasoning import V4_GOAL_TYPES, V4_RISK_LEVELS


V4_PROVIDER_KINDS = {
    "fake",
    "deterministic",
    "local",
    "cloud",
    "openai_compatible",
}

V4_PROVIDER_INVOKE_STATUSES = {
    "success",
    "failure",
    "timeout",
    "fallback",
}

PROVIDER_TEACHER_SCHEMA_VERSION = "1.0"
PROVIDER_TEACHER_CONTRACT_VERSION = "1.0"
PROVIDER_TEACHER_OUTPUT_CONTRACT = "ProviderTeacherResult"

V4_PROVIDER_ERROR_CODES = {
    "provider_unavailable",
    "configuration_missing",
    "invalid_request",
    "timeout",
    "parse_failure",
    "http_error",
    "simulated_failure",
    "unsupported_output_contract",
}


def _new_id():
    return str(uuid4())


def _now():
    return datetime.now(timezone.utc).isoformat()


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
    return _require_text(value, field_name)


def _require_bool(value, field_name):
    if not isinstance(value, bool):
        raise ValueError(f"{field_name}_must_be_bool")
    return value


def _require_dict(value, field_name):
    if not isinstance(value, dict):
        raise ValueError(f"{field_name}_must_be_dict")
    return dict(value)


def _validate_optional_dict(value, field_name):
    if value is None:
        return None
    return _require_dict(value, field_name)


def _require_list(value, field_name):
    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")
    return list(value)


def _validate_choice(value, allowed, field_name):
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return value


def _validate_non_negative_int(value, field_name):
    if not isinstance(value, int):
        raise ValueError(f"{field_name}_must_be_int")
    if value < 0:
        raise ValueError(f"invalid_{field_name}")
    return value


def _validate_positive_int(value, field_name):
    if not isinstance(value, int):
        raise ValueError(f"{field_name}_must_be_int")
    if value <= 0:
        raise ValueError(f"invalid_{field_name}")
    return value


def _validate_confidence(value, field_name: str = "confidence") -> float:
    if not isinstance(value, (int, float)):
        raise ValueError(f"{field_name}_must_be_number")
    number = float(value)
    if number < 0.0 or number > 1.0:
        raise ValueError(f"invalid_{field_name}")
    return number


FORBIDDEN_PROVIDER_TRUTH_MARKERS = (
    "owner accepted",
    "owner-ready",
    "certified",
    "release tagged",
    "capability truth",
    "identity truth",
    "status truth",
    "project status is",
    "you are jarvis",
    "approval granted",
    "execute without approval",
)


@dataclass
class ProviderTeacherLessonCandidate:
    status: str
    input_examples: list[str]
    meaning_summary: str
    intent_label: str
    goal_type: str
    owner_confirmed: bool
    provenance: dict

    def __post_init__(self):
        if self.status != "pending":
            raise ValueError("provider_lesson_candidate_must_be_pending")
        self.input_examples = _require_list(self.input_examples, "input_examples")
        if not self.input_examples:
            raise ValueError("input_examples_must_not_be_empty")
        self.meaning_summary = _require_text(self.meaning_summary, "meaning_summary")
        self.intent_label = _require_text(self.intent_label, "intent_label")
        self.goal_type = _require_text(self.goal_type, "goal_type")
        _require_bool(self.owner_confirmed, "owner_confirmed")
        if self.owner_confirmed:
            raise ValueError("provider_lesson_candidate_must_not_be_owner_confirmed")
        self.provenance = _require_dict(self.provenance, "provenance")

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "input_examples": list(self.input_examples),
            "meaning_summary": self.meaning_summary,
            "intent_label": self.intent_label,
            "goal_type": self.goal_type,
            "owner_confirmed": self.owner_confirmed,
            "provenance": dict(self.provenance),
        }

    @classmethod
    def from_dict(cls, payload: dict | None) -> "ProviderTeacherLessonCandidate | None":
        if payload is None:
            return None
        if not isinstance(payload, dict):
            raise ValueError("lesson_candidate_must_be_dict")
        return cls(
            status=payload.get("status", "pending"),
            input_examples=list(payload.get("input_examples", [])),
            meaning_summary=payload.get("meaning_summary", ""),
            intent_label=payload.get("intent_label", "provider_teaching"),
            goal_type=payload.get("goal_type", "uncertain"),
            owner_confirmed=bool(payload.get("owner_confirmed", False)),
            provenance=payload.get("provenance", {}),
        )


@dataclass
class ProviderTeacherResult:
    schema_version: str
    contract_version: str
    intent: str
    meaning_summary: str
    confidence: float
    risk: str
    missing_info: list[str]
    suggested_response_type: str
    lesson_candidate: dict | None
    provider_name: str
    provider_used: bool
    provenance: dict
    provider_unavailable_reason: str | None = None
    raw_output_reference: str | None = None

    def __post_init__(self):
        self.schema_version = _require_text(self.schema_version, "schema_version")
        if self.schema_version != PROVIDER_TEACHER_SCHEMA_VERSION:
            raise ValueError("unsupported_provider_teacher_schema_version")
        self.contract_version = _require_text(self.contract_version, "contract_version")
        if self.contract_version != PROVIDER_TEACHER_CONTRACT_VERSION:
            raise ValueError("unsupported_provider_teacher_contract_version")
        intent = _require_text(self.intent, "intent")
        if intent not in V4_GOAL_TYPES:
            raise ValueError("invalid_provider_teacher_intent")
        if intent in {"identity", "capabilities", "status_request"}:
            raise ValueError("provider_teacher_intent_truth_blocked")
        self.intent = intent
        self.meaning_summary = _require_text(self.meaning_summary, "meaning_summary")
        _reject_forbidden_provider_truth_claims(self.meaning_summary)
        self.confidence = _validate_confidence(self.confidence)
        self.risk = _validate_choice(self.risk, V4_RISK_LEVELS, "risk")
        self.missing_info = _require_list(self.missing_info, "missing_info")
        self.suggested_response_type = _require_text(
            self.suggested_response_type,
            "suggested_response_type",
        )
        if self.lesson_candidate is not None:
            if not isinstance(self.lesson_candidate, dict):
                raise ValueError("lesson_candidate_must_be_dict")
            candidate = ProviderTeacherLessonCandidate.from_dict(self.lesson_candidate)
            if candidate is not None and candidate.owner_confirmed:
                raise ValueError("provider_lesson_candidate_must_not_be_owner_confirmed")
        self.provider_name = _require_text(self.provider_name, "provider_name")
        _require_bool(self.provider_used, "provider_used")
        self.provenance = _require_dict(self.provenance, "provenance")
        self.provider_unavailable_reason = _validate_optional_text(
            self.provider_unavailable_reason,
            "provider_unavailable_reason",
        )
        self.raw_output_reference = _validate_optional_text(
            self.raw_output_reference,
            "raw_output_reference",
        )

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "contract_version": self.contract_version,
            "intent": self.intent,
            "meaning_summary": self.meaning_summary,
            "confidence": self.confidence,
            "risk": self.risk,
            "missing_info": list(self.missing_info),
            "suggested_response_type": self.suggested_response_type,
            "lesson_candidate": self.lesson_candidate,
            "provider_name": self.provider_name,
            "provider_used": self.provider_used,
            "provider_unavailable_reason": self.provider_unavailable_reason,
            "raw_output_reference": self.raw_output_reference,
            "provenance": dict(self.provenance),
        }

    @classmethod
    def from_dict(cls, payload: dict) -> "ProviderTeacherResult":
        _require_payload(payload)
        lesson_candidate = payload.get("lesson_candidate")
        if lesson_candidate is not None:
            normalized = ProviderTeacherLessonCandidate.from_dict(lesson_candidate)
            lesson_candidate = None if normalized is None else normalized.to_dict()
        return cls(
            schema_version=payload.get("schema_version", PROVIDER_TEACHER_SCHEMA_VERSION),
            contract_version=payload.get(
                "contract_version",
                PROVIDER_TEACHER_CONTRACT_VERSION,
            ),
            intent=payload.get("intent", "uncertain"),
            meaning_summary=payload.get("meaning_summary", ""),
            confidence=float(payload.get("confidence", 0.0)),
            risk=payload.get("risk", "read"),
            missing_info=list(payload.get("missing_info", [])),
            suggested_response_type=payload.get("suggested_response_type", "clarification"),
            lesson_candidate=lesson_candidate,
            provider_name=payload.get("provider_name", "unknown"),
            provider_used=bool(payload.get("provider_used", False)),
            provenance=payload.get("provenance", {}),
            provider_unavailable_reason=payload.get("provider_unavailable_reason"),
            raw_output_reference=payload.get("raw_output_reference"),
        )


def _reject_forbidden_provider_truth_claims(text: str) -> None:
    lowered = text.lower()
    for marker in FORBIDDEN_PROVIDER_TRUTH_MARKERS:
        if marker in lowered:
            raise ValueError("provider_teacher_truth_claim_blocked")


@dataclass
class ModelProfile:
    profile_id: str
    provider_kind: str
    model_name: str
    supports_structured_output: bool = True
    max_output_tokens: int = 1024
    privacy_tier: str = "standard"

    def __post_init__(self):
        self.profile_id = _require_text(self.profile_id, "profile_id")
        self.provider_kind = _validate_choice(
            self.provider_kind,
            V4_PROVIDER_KINDS,
            "provider_kind",
        )
        self.model_name = _require_text(self.model_name, "model_name")
        self.supports_structured_output = _require_bool(
            self.supports_structured_output,
            "supports_structured_output",
        )
        self.max_output_tokens = _validate_positive_int(
            self.max_output_tokens,
            "max_output_tokens",
        )
        self.privacy_tier = _require_text(self.privacy_tier, "privacy_tier")

    def to_dict(self):
        return {
            "profile_id": self.profile_id,
            "provider_kind": self.provider_kind,
            "model_name": self.model_name,
            "supports_structured_output": self.supports_structured_output,
            "max_output_tokens": self.max_output_tokens,
            "privacy_tier": self.privacy_tier,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            profile_id=payload.get("profile_id"),
            provider_kind=payload.get("provider_kind"),
            model_name=payload.get("model_name"),
            supports_structured_output=payload.get("supports_structured_output", True),
            max_output_tokens=payload.get("max_output_tokens", 1024),
            privacy_tier=payload.get("privacy_tier", "standard"),
        )


@dataclass
class ProviderCapability:
    provider_name: str
    provider_kind: str
    available: bool
    model_profiles: list[ModelProfile]
    supports_streaming: bool = False
    requires_api_key: bool = False

    def __post_init__(self):
        self.provider_name = _require_text(self.provider_name, "provider_name")
        self.provider_kind = _validate_choice(
            self.provider_kind,
            V4_PROVIDER_KINDS,
            "provider_kind",
        )
        self.available = _require_bool(self.available, "available")
        self.model_profiles = _validate_model_profiles(self.model_profiles)
        self.supports_streaming = _require_bool(
            self.supports_streaming,
            "supports_streaming",
        )
        self.requires_api_key = _require_bool(
            self.requires_api_key,
            "requires_api_key",
        )

    def to_dict(self):
        return {
            "provider_name": self.provider_name,
            "provider_kind": self.provider_kind,
            "available": self.available,
            "supports_streaming": self.supports_streaming,
            "requires_api_key": self.requires_api_key,
            "model_profiles": [profile.to_dict() for profile in self.model_profiles],
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        profiles = [
            ModelProfile.from_dict(item)
            for item in payload.get("model_profiles", [])
        ]
        return cls(
            provider_name=payload.get("provider_name"),
            provider_kind=payload.get("provider_kind"),
            available=payload.get("available", False),
            model_profiles=profiles,
            supports_streaming=payload.get("supports_streaming", False),
            requires_api_key=payload.get("requires_api_key", False),
        )


def _validate_model_profiles(value):
    if not isinstance(value, list):
        raise ValueError("model_profiles_must_be_list")
    profiles = []
    for index, item in enumerate(value):
        if isinstance(item, ModelProfile):
            profiles.append(item)
        elif isinstance(item, dict):
            profiles.append(ModelProfile.from_dict(item))
        else:
            raise ValueError(f"invalid_model_profile_{index}")
    return profiles


@dataclass
class ProviderRequest:
    profile_id: str
    output_contract: str
    prompt_context: dict
    request_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    reasoning_request_id: str | None = None
    timeout_ms: int = 30000
    metadata: dict | None = None

    def __post_init__(self):
        self.request_id = _require_text(self.request_id, "request_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.profile_id = _require_text(self.profile_id, "profile_id")
        self.output_contract = _require_text(self.output_contract, "output_contract")
        self.prompt_context = _require_dict(self.prompt_context, "prompt_context")
        self.reasoning_request_id = _validate_optional_text(
            self.reasoning_request_id,
            "reasoning_request_id",
        )
        self.timeout_ms = _validate_positive_int(self.timeout_ms, "timeout_ms")
        self.metadata = _validate_optional_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "request_id": self.request_id,
            "created_at": self.created_at,
            "profile_id": self.profile_id,
            "output_contract": self.output_contract,
            "prompt_context": dict(self.prompt_context),
            "reasoning_request_id": self.reasoning_request_id,
            "timeout_ms": self.timeout_ms,
            "metadata": None if self.metadata is None else dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            request_id=payload.get("request_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            profile_id=payload.get("profile_id"),
            output_contract=payload.get("output_contract"),
            prompt_context=payload.get("prompt_context", {}),
            reasoning_request_id=payload.get("reasoning_request_id"),
            timeout_ms=payload.get("timeout_ms", 30000),
            metadata=payload.get("metadata"),
        )


@dataclass
class UsageMetadata:
    latency_ms: int
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_estimate: float | None = None

    def __post_init__(self):
        self.latency_ms = _validate_non_negative_int(self.latency_ms, "latency_ms")
        self.prompt_tokens = _validate_non_negative_int(
            self.prompt_tokens,
            "prompt_tokens",
        )
        self.completion_tokens = _validate_non_negative_int(
            self.completion_tokens,
            "completion_tokens",
        )
        self.total_tokens = _validate_non_negative_int(
            self.total_tokens,
            "total_tokens",
        )
        if self.cost_estimate is not None:
            if not isinstance(self.cost_estimate, (int, float)):
                raise ValueError("invalid_cost_estimate")
            self.cost_estimate = float(self.cost_estimate)

    def to_dict(self):
        return {
            "latency_ms": self.latency_ms,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "cost_estimate": self.cost_estimate,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            latency_ms=payload.get("latency_ms", 0),
            prompt_tokens=payload.get("prompt_tokens", 0),
            completion_tokens=payload.get("completion_tokens", 0),
            total_tokens=payload.get("total_tokens", 0),
            cost_estimate=payload.get("cost_estimate"),
        )


@dataclass
class ProviderError:
    error_code: str
    message: str
    provider_name: str
    request_id: str | None = None
    retryable: bool = False

    def __post_init__(self):
        self.error_code = _validate_choice(
            self.error_code,
            V4_PROVIDER_ERROR_CODES,
            "error_code",
        )
        self.message = _require_text(self.message, "message")
        self.provider_name = _require_text(self.provider_name, "provider_name")
        self.request_id = _validate_optional_text(self.request_id, "request_id")
        self.retryable = _require_bool(self.retryable, "retryable")

    def to_dict(self):
        return {
            "error_code": self.error_code,
            "message": self.message,
            "provider_name": self.provider_name,
            "request_id": self.request_id,
            "retryable": self.retryable,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            error_code=payload.get("error_code"),
            message=payload.get("message"),
            provider_name=payload.get("provider_name"),
            request_id=payload.get("request_id"),
            retryable=payload.get("retryable", False),
        )


@dataclass
class ProviderResponse:
    request_id: str
    provider_name: str
    profile_id: str
    output_contract: str
    structured_payload: dict
    response_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    raw_text: str | None = None
    usage: UsageMetadata | None = None

    def __post_init__(self):
        self.response_id = _require_text(self.response_id, "response_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.request_id = _require_text(self.request_id, "request_id")
        self.provider_name = _require_text(self.provider_name, "provider_name")
        self.profile_id = _require_text(self.profile_id, "profile_id")
        self.output_contract = _require_text(self.output_contract, "output_contract")
        self.structured_payload = _require_dict(
            self.structured_payload,
            "structured_payload",
        )
        self.raw_text = _validate_optional_text(self.raw_text, "raw_text")
        if self.usage is not None and not isinstance(self.usage, UsageMetadata):
            raise ValueError("invalid_usage_metadata")

    def to_dict(self):
        return {
            "response_id": self.response_id,
            "created_at": self.created_at,
            "request_id": self.request_id,
            "provider_name": self.provider_name,
            "profile_id": self.profile_id,
            "output_contract": self.output_contract,
            "structured_payload": dict(self.structured_payload),
            "raw_text": self.raw_text,
            "usage": None if self.usage is None else self.usage.to_dict(),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        usage_payload = payload.get("usage")
        usage = None if usage_payload is None else UsageMetadata.from_dict(usage_payload)
        return cls(
            response_id=payload.get("response_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            request_id=payload.get("request_id"),
            provider_name=payload.get("provider_name"),
            profile_id=payload.get("profile_id"),
            output_contract=payload.get("output_contract"),
            structured_payload=payload.get("structured_payload", {}),
            raw_text=payload.get("raw_text"),
            usage=usage,
        )


@dataclass
class ProviderTimeoutResult:
    request_id: str
    timeout_ms: int
    error: ProviderError
    result_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.result_id = _require_text(self.result_id, "result_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.request_id = _require_text(self.request_id, "request_id")
        self.timeout_ms = _validate_positive_int(self.timeout_ms, "timeout_ms")
        if not isinstance(self.error, ProviderError):
            raise ValueError("invalid_provider_error")

    def to_dict(self):
        return {
            "result_id": self.result_id,
            "created_at": self.created_at,
            "request_id": self.request_id,
            "timeout_ms": self.timeout_ms,
            "error": self.error.to_dict(),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            result_id=payload.get("result_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            request_id=payload.get("request_id"),
            timeout_ms=payload.get("timeout_ms"),
            error=ProviderError.from_dict(payload.get("error", {})),
        )


@dataclass
class ProviderFallbackResult:
    request_id: str
    fallback_reason: str
    safe_message: str
    error: ProviderError
    result_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    fallback_profile_id: str | None = None
    fallback_response: "ProviderResponse | None" = None

    def __post_init__(self):
        self.result_id = _require_text(self.result_id, "result_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.request_id = _require_text(self.request_id, "request_id")
        self.fallback_reason = _require_text(self.fallback_reason, "fallback_reason")
        self.safe_message = _require_text(self.safe_message, "safe_message")
        self.fallback_profile_id = _validate_optional_text(
            self.fallback_profile_id,
            "fallback_profile_id",
        )
        if self.fallback_response is not None and not isinstance(
            self.fallback_response,
            ProviderResponse,
        ):
            raise ValueError("invalid_fallback_response")
        if not isinstance(self.error, ProviderError):
            raise ValueError("invalid_provider_error")

    def to_dict(self):
        return {
            "result_id": self.result_id,
            "created_at": self.created_at,
            "request_id": self.request_id,
            "fallback_reason": self.fallback_reason,
            "fallback_profile_id": self.fallback_profile_id,
            "safe_message": self.safe_message,
            "error": self.error.to_dict(),
            "fallback_response": None
            if self.fallback_response is None
            else self.fallback_response.to_dict(),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        fallback_response_payload = payload.get("fallback_response")
        return cls(
            result_id=payload.get("result_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            request_id=payload.get("request_id"),
            fallback_reason=payload.get("fallback_reason"),
            fallback_profile_id=payload.get("fallback_profile_id"),
            safe_message=payload.get("safe_message"),
            error=ProviderError.from_dict(payload.get("error", {})),
            fallback_response=None
            if fallback_response_payload is None
            else ProviderResponse.from_dict(fallback_response_payload),
        )


@dataclass
class ProviderInvokeResult:
    status: str
    request_id: str
    provider_name: str
    result_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    response: ProviderResponse | None = None
    error: ProviderError | None = None
    timeout: ProviderTimeoutResult | None = None
    fallback: ProviderFallbackResult | None = None

    def __post_init__(self):
        self.result_id = _require_text(self.result_id, "result_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.status = _validate_choice(
            self.status,
            V4_PROVIDER_INVOKE_STATUSES,
            "invoke_status",
        )
        self.request_id = _require_text(self.request_id, "request_id")
        self.provider_name = _require_text(self.provider_name, "provider_name")
        if self.response is not None and not isinstance(self.response, ProviderResponse):
            raise ValueError("invalid_provider_response")
        if self.error is not None and not isinstance(self.error, ProviderError):
            raise ValueError("invalid_provider_error")
        if self.timeout is not None and not isinstance(self.timeout, ProviderTimeoutResult):
            raise ValueError("invalid_timeout_result")
        if self.fallback is not None and not isinstance(
            self.fallback,
            ProviderFallbackResult,
        ):
            raise ValueError("invalid_fallback_result")
        if self.status == "success" and self.response is None:
            raise ValueError("missing_provider_response")
        if self.status == "failure" and self.error is None:
            raise ValueError("missing_provider_error")
        if self.status == "timeout" and self.timeout is None:
            raise ValueError("missing_timeout_result")
        if self.status == "fallback" and self.fallback is None:
            raise ValueError("missing_fallback_result")

    def to_dict(self):
        return {
            "result_id": self.result_id,
            "created_at": self.created_at,
            "status": self.status,
            "request_id": self.request_id,
            "provider_name": self.provider_name,
            "response": None if self.response is None else self.response.to_dict(),
            "error": None if self.error is None else self.error.to_dict(),
            "timeout": None if self.timeout is None else self.timeout.to_dict(),
            "fallback": None if self.fallback is None else self.fallback.to_dict(),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        response_payload = payload.get("response")
        error_payload = payload.get("error")
        timeout_payload = payload.get("timeout")
        fallback_payload = payload.get("fallback")
        return cls(
            result_id=payload.get("result_id", _new_id()),
            created_at=payload.get("created_at", _now()),
            status=payload.get("status"),
            request_id=payload.get("request_id"),
            provider_name=payload.get("provider_name"),
            response=None
            if response_payload is None
            else ProviderResponse.from_dict(response_payload),
            error=None if error_payload is None else ProviderError.from_dict(error_payload),
            timeout=None
            if timeout_payload is None
            else ProviderTimeoutResult.from_dict(timeout_payload),
            fallback=None
            if fallback_payload is None
            else ProviderFallbackResult.from_dict(fallback_payload),
        )
