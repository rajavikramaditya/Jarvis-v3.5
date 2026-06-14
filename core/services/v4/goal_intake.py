# =========================================================
# FILE: core/services/v4/goal_intake.py
# JARVIS v4 - NATURAL LANGUAGE GOAL INTAKE SERVICE (Phase 4)
# =========================================================
#
# CONTRACT:
# - Convert natural language into GoalIntakeResult
# - Optional provider-backed path behind abstraction
# - Deterministic analyzer fallback
# - No tools, memory, planning, or v3.5 runtime integration
# =========================================================

from dataclasses import dataclass

from core.contracts.v4.provider import ProviderRequest
from core.contracts.v4.provider_config import ProviderAvailabilityCheck, ProviderConfig
from core.contracts.v4.reasoning import GoalIntakeResult, V4_GOAL_TYPES, V4_PROVIDER_STATUSES
from core.services.v4.goal_intake_analyzer import (
    analyze_goal_intake,
    is_ambiguous_short_imperative,
)
from core.services.v4.semantic_intake import (
    UNLEARNED_REFLEX_EXPECTED_OUTPUT,
    apply_baseline_semantic_intake,
)
from core.services.v4.provider_config import (
    PROVIDER_NAME_UNAVAILABLE,
    check_provider_availability,
)
from core.services.v4.reasoning_provider import (
    FakeReasoningProvider,
    ReasoningProviderBase,
    invoke_reasoning_provider,
)
from core.services.v4.reasoning_provider_runtime import (
    create_reasoning_provider,
    invoke_configured_reasoning_provider,
)

GOAL_INTAKE_OUTPUT_CONTRACT = "GoalIntakeResult"


def _restore_clarification_for_ambiguous_imperative(
    raw_input: str,
    analyzer_intake: GoalIntakeResult,
    intake: GoalIntakeResult,
) -> GoalIntakeResult:
    if analyzer_intake.goal_type != "uncertain":
        return intake
    if not is_ambiguous_short_imperative(raw_input):
        return intake
    if (
        intake.expected_output == UNLEARNED_REFLEX_EXPECTED_OUTPUT
        and not intake.clarification_required
    ):
        return analyzer_intake
    return intake


@dataclass
class GoalIntakeServiceResult:
    intake: GoalIntakeResult
    provider_status: str
    used_fallback: bool
    message: str | None = None

    def __post_init__(self):
        if not isinstance(self.intake, GoalIntakeResult):
            raise ValueError("intake_must_be_goal_intake_result")
        if self.provider_status not in V4_PROVIDER_STATUSES:
            raise ValueError("invalid_provider_status")
        if not isinstance(self.used_fallback, bool):
            raise ValueError("used_fallback_must_be_bool")
        if self.message is not None and (
            not isinstance(self.message, str) or not self.message.strip()
        ):
            raise ValueError("invalid_message")

    def to_dict(self):
        return {
            "intake": self.intake.to_dict(),
            "provider_status": self.provider_status,
            "used_fallback": self.used_fallback,
            "message": self.message,
        }


class GoalIntakeService:
    """Convert natural language goals into structured intake results."""

    def __init__(
        self,
        *,
        provider: ReasoningProviderBase | None = None,
        config: ProviderConfig | None = None,
        http_post=None,
    ):
        self.provider = provider
        self.config = config
        self.http_post = http_post

    def intake(self, raw_input: str) -> GoalIntakeServiceResult:
        if not isinstance(raw_input, str) or not raw_input.strip():
            raise ValueError("raw_input_must_be_non_empty")

        analyzer_intake = analyze_goal_intake(raw_input)
        fallback_intake = apply_baseline_semantic_intake(raw_input, analyzer_intake)
        fallback_intake = _restore_clarification_for_ambiguous_imperative(
            raw_input,
            analyzer_intake,
            fallback_intake,
        )
        provider, availability = self._resolve_provider()

        if provider is None or not availability.available:
            return GoalIntakeServiceResult(
                intake=fallback_intake,
                provider_status="unconfigured"
                if self.provider is None and self.config is None
                else "unavailable",
                used_fallback=True,
                message=(
                    "Reasoning provider is unavailable; semantic baseline intake was used."
                ),
            )

        request = ProviderRequest(
            profile_id=self._profile_id(),
            output_contract=GOAL_INTAKE_OUTPUT_CONTRACT,
            prompt_context={
                "task": "goal_intake",
                "raw_input": raw_input.strip(),
            },
        )

        if self.config is not None:
            invoke_result = invoke_configured_reasoning_provider(
                self.config,
                request,
                http_post=self.http_post,
                fallback=FakeReasoningProvider(),
            )
        else:
            invoke_result = invoke_reasoning_provider(provider, request)

        if invoke_result.status == "success" and invoke_result.response is not None:
            intake = intake_from_provider_payload(
                raw_input.strip(),
                invoke_result.response.structured_payload,
                fallback_intake=fallback_intake,
            )
            if intake.goal_type == "uncertain":
                intake = apply_baseline_semantic_intake(raw_input.strip(), intake)
                intake = _restore_clarification_for_ambiguous_imperative(
                    raw_input.strip(),
                    analyzer_intake,
                    intake,
                )
            return GoalIntakeServiceResult(
                intake=intake,
                provider_status="success",
                used_fallback=False,
                message="Goal intake produced by reasoning provider.",
            )

        if (
            invoke_result.status == "fallback"
            and invoke_result.fallback is not None
            and invoke_result.fallback.fallback_response is not None
        ):
            intake = intake_from_provider_payload(
                raw_input.strip(),
                invoke_result.fallback.fallback_response.structured_payload,
                fallback_intake=fallback_intake,
            )
            if intake.goal_type == "uncertain":
                intake = apply_baseline_semantic_intake(raw_input.strip(), intake)
                intake = _restore_clarification_for_ambiguous_imperative(
                    raw_input.strip(),
                    analyzer_intake,
                    intake,
                )
            return GoalIntakeServiceResult(
                intake=intake,
                provider_status="failure",
                used_fallback=True,
                message=invoke_result.fallback.safe_message,
            )

        return GoalIntakeServiceResult(
            intake=fallback_intake,
            provider_status=self._status_from_invoke(invoke_result.status),
            used_fallback=True,
            message="Reasoning provider failed; deterministic goal intake was used.",
        )

    def _resolve_provider(self) -> tuple[ReasoningProviderBase | None, ProviderAvailabilityCheck]:
        if self.provider is not None:
            capability = self.provider.capability()
            if self.provider.provider_name == PROVIDER_NAME_UNAVAILABLE:
                return self.provider, check_provider_availability(ProviderConfig(enabled=False))
            return self.provider, ProviderAvailabilityCheck(
                available=capability.available,
                configured=True,
                enabled=True,
                provider_name=self.provider.provider_name,
                reason="ready" if capability.available else "provider_unavailable",
                requires_api_key=capability.requires_api_key,
                missing_fields=[],
            )

        if self.config is None:
            return None, check_provider_availability(ProviderConfig(enabled=False))

        availability = check_provider_availability(self.config)
        if not availability.available:
            return None, availability
        return create_reasoning_provider(self.config, http_post=self.http_post), availability

    def _profile_id(self) -> str:
        if self.config is not None:
            return self.config.profile_id
        if self.provider is not None:
            capability = self.provider.capability()
            if capability.model_profiles:
                return capability.model_profiles[0].profile_id
        return "fake-default"

    def _status_from_invoke(self, status: str) -> str:
        if status == "timeout":
            return "timeout"
        if status == "failure":
            return "failure"
        return "unavailable"


def intake_from_provider_payload(
    raw_input: str,
    payload: dict,
    *,
    fallback_intake: GoalIntakeResult,
) -> GoalIntakeResult:
    if not isinstance(payload, dict):
        return fallback_intake

    goal_type = payload.get("goal_type", fallback_intake.goal_type)
    if goal_type not in V4_GOAL_TYPES:
        goal_type = fallback_intake.goal_type

    missing_information = payload.get("missing_information", fallback_intake.missing_information)
    if not isinstance(missing_information, list):
        missing_information = fallback_intake.missing_information

    return GoalIntakeResult(
        raw_input=raw_input,
        interpreted_goal=payload.get("interpreted_goal", fallback_intake.interpreted_goal),
        goal_type=goal_type,
        domain=payload.get("domain", fallback_intake.domain),
        expected_output=payload.get("expected_output", fallback_intake.expected_output),
        missing_information=missing_information,
        risk_hint=payload.get("risk_hint", fallback_intake.risk_hint),
        memory_need=bool(payload.get("memory_need", fallback_intake.memory_need)),
        tool_need=bool(payload.get("tool_need", fallback_intake.tool_need)),
        clarification_required=bool(
            payload.get(
                "clarification_required",
                fallback_intake.clarification_required,
            )
        ),
        constraints=payload.get("constraints", []),
        known_context=payload.get("known_context", []),
    )


def format_goal_intake_summary(result: GoalIntakeServiceResult) -> str:
    intake = result.intake
    lines = [
        f"goal_type: {intake.goal_type}",
        f"interpreted_goal: {intake.interpreted_goal}",
        f"domain: {intake.domain}",
        f"expected_output: {intake.expected_output}",
        f"tool_need: {'likely' if intake.tool_need else 'unlikely'}",
        f"memory_need: {'likely' if intake.memory_need else 'unlikely'}",
        f"risk_hint: {intake.risk_hint}",
        f"clarification_required: {str(intake.clarification_required).lower()}",
        f"provider_status: {result.provider_status}",
        f"used_fallback: {str(result.used_fallback).lower()}",
    ]
    if intake.missing_information:
        lines.append(f"missing_information: {', '.join(intake.missing_information)}")
    return "\n".join(lines)
