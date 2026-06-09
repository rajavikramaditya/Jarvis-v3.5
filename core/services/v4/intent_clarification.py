# =========================================================
# FILE: core/services/v4/intent_clarification.py
# JARVIS v4 - INTENT + CLARIFICATION SERVICE (Phase 5)
# =========================================================
#
# CONTRACT:
# - Phase 4 intake -> intent interpretation -> clarification decision
# - Optional provider path remains behind existing abstraction
# - No tools, memory, planning, or v3.5 runtime integration
# =========================================================

from dataclasses import dataclass

from core.contracts.v4.provider_config import ProviderConfig
from core.contracts.v4.reasoning import (
    ClarificationDecision,
    GoalIntakeResult,
    IntentInterpretation,
    V4_PROVIDER_STATUSES,
)
from core.services.v4.clarification_decision import (
    approval_hint_for_intake,
    clarification_required,
    decide_clarification,
)
from core.services.v4.goal_intake import GoalIntakeService, GoalIntakeServiceResult
from core.services.v4.intent_interpreter import interpret_intent, recommendation_for_intake
from core.services.v4.reasoning_provider import ReasoningProviderBase


@dataclass
class IntentClarificationServiceResult:
    intake: GoalIntakeResult
    interpretation: IntentInterpretation
    clarification: ClarificationDecision
    recommendation: str
    reason: str
    risk_level: str
    approval_hint: str
    provider_status: str
    used_fallback: bool
    message: str | None = None

    def __post_init__(self):
        if self.recommendation not in {"proceed", "clarify", "blocked"}:
            raise ValueError("invalid_recommendation")
        if self.risk_level not in {"read", "medium", "high", "critical"}:
            raise ValueError("invalid_risk_level")
        if self.approval_hint not in {
            "not_required",
            "required",
            "explicit_confirmation",
        }:
            raise ValueError("invalid_approval_hint")
        if self.provider_status not in V4_PROVIDER_STATUSES:
            raise ValueError("invalid_provider_status")

    def to_dict(self):
        return {
            "intake": self.intake.to_dict(),
            "interpretation": self.interpretation.to_dict(),
            "clarification": self.clarification.to_dict(),
            "recommendation": self.recommendation,
            "reason": self.reason,
            "risk_level": self.risk_level,
            "approval_hint": self.approval_hint,
            "provider_status": self.provider_status,
            "used_fallback": self.used_fallback,
            "message": self.message,
        }


class IntentClarificationService:
    def __init__(
        self,
        *,
        goal_intake: GoalIntakeService | None = None,
        provider: ReasoningProviderBase | None = None,
        config: ProviderConfig | None = None,
        http_post=None,
    ):
        self.goal_intake = goal_intake or GoalIntakeService(
            provider=provider,
            config=config,
            http_post=http_post,
        )

    def evaluate(self, raw_input: str) -> IntentClarificationServiceResult:
        if not isinstance(raw_input, str) or not raw_input.strip():
            raise ValueError("raw_input_must_be_non_empty")

        intake_result = self.goal_intake.intake(raw_input)
        return self.evaluate_from_intake(intake_result)

    def evaluate_from_intake(
        self,
        intake_result: GoalIntakeServiceResult,
    ) -> IntentClarificationServiceResult:
        if not isinstance(intake_result, GoalIntakeServiceResult):
            raise ValueError("intake_result_must_be_goal_intake_service_result")

        intake = intake_result.intake
        interpretation = interpret_intent(intake)
        clarification = decide_clarification(intake, interpretation)
        needs_clarification = clarification_required(clarification)
        recommendation, reason = recommendation_for_intake(
            intake,
            interpretation,
            clarification_required=needs_clarification,
        )
        if clarification.status == "blocked":
            recommendation = "blocked"

        return IntentClarificationServiceResult(
            intake=intake,
            interpretation=interpretation,
            clarification=clarification,
            recommendation=recommendation,
            reason=reason,
            risk_level=intake.risk_hint,
            approval_hint=approval_hint_for_intake(intake),
            provider_status=intake_result.provider_status,
            used_fallback=intake_result.used_fallback,
            message=intake_result.message,
        )


def format_intent_clarification_summary(result: IntentClarificationServiceResult) -> str:
    lines = [
        f"goal_type: {result.intake.goal_type}",
        f"risk_level: {result.risk_level}",
        f"recommendation: {result.recommendation}",
        f"clarification_required: {str(clarification_required(result.clarification)).lower()}",
        f"approval_hint: {result.approval_hint}",
        f"confidence: {result.interpretation.confidence}",
        f"provider_status: {result.provider_status}",
    ]
    if result.clarification.question:
        lines.append(f"question: {result.clarification.question}")
    if result.clarification.why_needed:
        lines.append(f"why_needed: {result.clarification.why_needed}")
    if result.clarification.suggested_options:
        lines.append(
            "suggested_options: "
            + ", ".join(result.clarification.suggested_options)
        )
    if result.clarification.safe_default_if_any:
        lines.append(f"safe_default_if_any: {result.clarification.safe_default_if_any}")
    lines.append(f"reason: {result.reason}")
    return "\n".join(lines)
