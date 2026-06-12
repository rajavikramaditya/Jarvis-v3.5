# =========================================================
# FILE: core/services/v4/provider_teacher.py
# JARVIS v4 - PROVIDER AS TEACHER (Learning Brain L6)
# =========================================================
#
# CONTRACT:
# - Provider teaches semantic interpretation; never owns project truth
# - Uses existing reasoning provider runtime boundaries
# - No network required in tests; fake/mocked providers only
# =========================================================

from __future__ import annotations

from dataclasses import dataclass

from core.contracts.v4.provider import (
    FORBIDDEN_PROVIDER_TRUTH_MARKERS,
    PROVIDER_TEACHER_CONTRACT_VERSION,
    PROVIDER_TEACHER_OUTPUT_CONTRACT,
    PROVIDER_TEACHER_SCHEMA_VERSION,
    ProviderRequest,
    ProviderTeacherLessonCandidate,
    ProviderTeacherResult,
    _reject_forbidden_provider_truth_claims,
)
from core.contracts.v4.provider_config import ProviderConfig
from core.contracts.v4.reasoning import V4_GOAL_TYPES
from core.services.v4.provider_config import check_provider_availability
from core.services.v4.reasoning_provider import (
    FakeReasoningProvider,
    ReasoningProviderBase,
    invoke_reasoning_provider,
)
from core.services.v4.reasoning_provider_runtime import (
    create_reasoning_provider,
    invoke_configured_reasoning_provider,
)
from core.services.v4.semantic_lesson_store import LessonLookupResult

BLOCKED_TEACHER_GOAL_TYPES = frozenset(
    {
        "identity",
        "capabilities",
        "status_request",
    }
)

BLOCKED_TEACHER_INPUT_MARKERS = (
    "owner accepted",
    "certify",
    "release tag",
    "approve execution",
    "who are you",
    "what can you do",
    "your status",
    "your capabilities",
    "project status is",
)


@dataclass(frozen=True)
class ProviderTeacherOutcome:
    status: str
    result: ProviderTeacherResult | None = None
    limitation: str | None = None
    provider_used: bool = False

    def to_metadata(self) -> dict:
        payload = {
            "status": self.status,
            "provider_used": self.provider_used,
            "limitation": self.limitation,
        }
        if self.result is not None:
            payload["teacher_result"] = self.result.to_dict()
        return payload


class ProviderTeacherService:
    SERVICE_NAME = "v4_provider_teacher"

    def teach(
        self,
        raw_input: str,
        *,
        lesson_lookup: LessonLookupResult | None = None,
        goal_type: str | None = None,
        provider: ReasoningProviderBase | None = None,
        config: ProviderConfig | None = None,
        http_post=None,
    ) -> ProviderTeacherOutcome:
        if not isinstance(raw_input, str) or not raw_input.strip():
            raise ValueError("raw_input_must_be_non_empty")

        if not may_use_provider_teacher(
            raw_input,
            goal_type=goal_type,
            lesson_lookup=lesson_lookup,
        ):
            return ProviderTeacherOutcome(
                status="blocked",
                limitation="provider_teacher_not_allowed_for_truth_or_strong_lesson",
            )

        resolved_provider, availability = self._resolve_provider(
            provider,
            config,
            http_post=http_post,
        )
        if resolved_provider is None or not availability.available:
            reason = availability.reason if availability is not None else "unconfigured"
            return ProviderTeacherOutcome(
                status="unavailable",
                limitation=reason,
                provider_used=False,
            )

        request = ProviderRequest(
            profile_id=self._profile_id(resolved_provider, config),
            output_contract=PROVIDER_TEACHER_OUTPUT_CONTRACT,
            prompt_context={
                "task": "provider_teacher",
                "raw_input": raw_input.strip(),
                "lesson_match_strength": _lesson_strength(lesson_lookup),
                "allowed_intents": sorted(V4_GOAL_TYPES - BLOCKED_TEACHER_GOAL_TYPES),
            },
        )

        if config is not None:
            invoke_result = invoke_configured_reasoning_provider(
                config,
                request,
                http_post=http_post,
                fallback=FakeReasoningProvider(),
            )
        else:
            invoke_result = invoke_reasoning_provider(resolved_provider, request)

        if invoke_result.status != "success" or invoke_result.response is None:
            message = _invoke_failure_message(invoke_result)
            return ProviderTeacherOutcome(
                status="unavailable",
                limitation=message,
                provider_used=False,
            )

        payload = invoke_result.response.structured_payload
        if not isinstance(payload, dict):
            return ProviderTeacherOutcome(
                status="rejected",
                limitation="provider_teacher_malformed_output",
            )

        try:
            normalized = normalize_provider_teacher_payload(
                payload,
                provider_name=invoke_result.provider_name,
                request_id=invoke_result.request_id,
            )
        except ValueError as error:
            return ProviderTeacherOutcome(
                status="rejected",
                limitation=str(error),
            )

        return ProviderTeacherOutcome(
            status="success",
            result=normalized,
            provider_used=True,
        )

    def _resolve_provider(
        self,
        provider: ReasoningProviderBase | None,
        config: ProviderConfig | None,
        *,
        http_post,
    ):
        if provider is not None:
            capability = provider.capability()
            check = check_provider_availability(config) if config is not None else None
            if check is not None and not check.available:
                return provider, check
            from core.contracts.v4.provider_config import ProviderAvailabilityCheck

            return provider, ProviderAvailabilityCheck(
                available=capability.available,
                configured=True,
                enabled=True,
                provider_name=capability.provider_name,
                reason="ready" if capability.available else "provider_unavailable",
                requires_api_key=capability.requires_api_key,
                missing_fields=[],
            )

        if config is None:
            from core.contracts.v4.provider_config import ProviderAvailabilityCheck

            return None, ProviderAvailabilityCheck(
                available=False,
                configured=False,
                enabled=False,
                provider_name="unconfigured",
                reason="unconfigured",
                requires_api_key=True,
                missing_fields=[],
            )

        availability = check_provider_availability(config)
        if not availability.available:
            return create_reasoning_provider(config, http_post=http_post), availability
        return create_reasoning_provider(config, http_post=http_post), availability

    def _profile_id(
        self,
        provider: ReasoningProviderBase,
        config: ProviderConfig | None,
    ) -> str:
        if config is not None:
            return config.profile_id
        capability = provider.capability()
        if capability.model_profiles:
            return capability.model_profiles[0].profile_id
        return "fake-default"


def may_use_provider_teacher(
    raw_input: str,
    *,
    goal_type: str | None = None,
    lesson_lookup: LessonLookupResult | None = None,
) -> bool:
    if has_strong_owner_confirmed_lesson(lesson_lookup):
        return False

    if goal_type in BLOCKED_TEACHER_GOAL_TYPES:
        return False

    lowered = raw_input.lower()
    if any(marker in lowered for marker in BLOCKED_TEACHER_INPUT_MARKERS):
        return False

    if lesson_lookup is not None and lesson_lookup.has_match and lesson_lookup.match is not None:
        if lesson_lookup.match.match_strength == "strong":
            return False
        return lesson_lookup.match.match_strength in {"weak", "none"}

    return True


def has_strong_owner_confirmed_lesson(lesson_lookup: LessonLookupResult | None) -> bool:
    if lesson_lookup is None or not lesson_lookup.has_match or lesson_lookup.match is None:
        return False
    return (
        lesson_lookup.match.match_strength == "strong"
        and lesson_lookup.match.provenance.get("owner_confirmed") is True
    )


def normalize_provider_teacher_payload(
    payload: dict,
    *,
    provider_name: str,
    request_id: str,
) -> ProviderTeacherResult:
    normalized = dict(payload)
    normalized.setdefault("schema_version", PROVIDER_TEACHER_SCHEMA_VERSION)
    normalized.setdefault("contract_version", PROVIDER_TEACHER_CONTRACT_VERSION)
    normalized["provider_name"] = provider_name
    normalized["provider_used"] = True
    normalized.setdefault("provenance", {})
    normalized["provenance"] = {
        **dict(normalized["provenance"]),
        "request_id": request_id,
        "source": "provider_teacher",
    }

    lesson_candidate = normalized.get("lesson_candidate")
    if lesson_candidate is not None:
        lesson_candidate = dict(lesson_candidate)
        lesson_candidate["status"] = "pending"
        lesson_candidate["owner_confirmed"] = False
        lesson_candidate.setdefault("provenance", {})
        lesson_candidate["provenance"] = {
            **dict(lesson_candidate["provenance"]),
            "source": "provider_teacher",
            "owner_confirmed": False,
        }
        normalized["lesson_candidate"] = lesson_candidate

    return ProviderTeacherResult.from_dict(normalized)


def build_default_teacher_lesson_candidate(
    *,
    raw_input: str,
    meaning_summary: str,
    intent: str,
    provider_name: str,
    request_id: str,
) -> dict:
    candidate = ProviderTeacherLessonCandidate(
        status="pending",
        input_examples=[raw_input.strip()],
        meaning_summary=meaning_summary,
        intent_label=intent,
        goal_type=intent if intent in V4_GOAL_TYPES else "uncertain",
        owner_confirmed=False,
        provenance={
            "source": "provider_teacher",
            "provider_name": provider_name,
            "request_id": request_id,
        },
    )
    return candidate.to_dict()


def _lesson_strength(lesson_lookup: LessonLookupResult | None) -> str:
    if lesson_lookup is None or not lesson_lookup.has_match or lesson_lookup.match is None:
        return "none"
    return lesson_lookup.match.match_strength


def _invoke_failure_message(invoke_result) -> str:
    if invoke_result.error is not None:
        return invoke_result.error.message
    if invoke_result.timeout is not None:
        return invoke_result.timeout.error.message
    if invoke_result.fallback is not None:
        return invoke_result.fallback.safe_message
    return "provider_teacher_invoke_failed"


def validate_teacher_payload_for_tests(payload: dict) -> bool:
    try:
        normalize_provider_teacher_payload(
            payload,
            provider_name="test-provider",
            request_id="test-request",
        )
        return True
    except ValueError:
        return False


def contains_forbidden_truth_claim(text: str) -> bool:
    try:
        _reject_forbidden_provider_truth_claims(text)
        return False
    except ValueError:
        return True


def provider_teacher_export_metadata(result: ProviderTeacherResult) -> dict:
    """Dataset export metadata: provider labels are teacher_labeled, never owner-confirmed."""
    candidate = result.lesson_candidate or {}
    source_id = str(
        candidate.get("provenance", {}).get("request_id")
        or result.provenance.get("request_id")
        or result.intent
    )
    exclude = contains_forbidden_truth_claim(result.meaning_summary)
    excluded_reason = "forbidden_truth_claim_in_teacher_label" if exclude else None
    return {
        "teacher_labeled": True,
        "owner_confirmed": False,
        "source_id": source_id,
        "provider_name": result.provider_name,
        "exclude_from_training": exclude,
        "excluded_reason": excluded_reason,
        "verification_status": "teacher_labeled",
        "note": "Provider teacher output is advisory only; not owner-confirmed truth.",
    }


def compare_provider_with_local_model(
    provider_result: dict,
    local_model_result: dict | None,
) -> dict:
    """Compare provider teacher output with local model suggestion; advisory only."""
    local = local_model_result or {}
    provider_intent = provider_result.get("intent")
    local_intent = local.get("predicted_intent")
    agreement = (
        provider_intent is not None
        and local_intent is not None
        and str(provider_intent) == str(local_intent)
    )
    return {
        "schema_version": PROVIDER_TEACHER_SCHEMA_VERSION,
        "provider_name": provider_result.get("provider_name", "unknown"),
        "provider_intent": provider_intent,
        "local_model_intent": local_intent,
        "provider_confidence": provider_result.get("confidence"),
        "local_model_confidence": local.get("confidence"),
        "agreement": agreement,
        "provider_is_authority": False,
        "local_model_is_authority": False,
        "local_model_can_be_approved_by_provider": False,
        "limitations": (
            "Comparison is advisory only.",
            "Provider cannot approve local model as authority.",
            "Neither output is PROJECT_STATUS or owner-confirmed truth.",
        ),
        "provenance": {
            "source": "v4_provider_teacher",
            "comparison_only": True,
        },
    }
