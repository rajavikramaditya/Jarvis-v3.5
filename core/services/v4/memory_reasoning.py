# =========================================================
# FILE: core/services/v4/memory_reasoning.py
# JARVIS v4 - MEMORY-AWARE REASONING SERVICE (Phase 6)
# =========================================================
#
# CONTRACT:
# - Decide memory need, recall intent, influence, and conflict handling
# - Uses Phase 4/5 intake + intent services
# - Optional mocked memory/evidence fixtures for tests
# - No memory writes, tools, planning, or v3.5 runtime integration
# =========================================================

from dataclasses import dataclass

from core.contracts.v4.provider import ProviderRequest
from core.contracts.v4.provider_config import ProviderConfig
from core.contracts.v4.reasoning import (
    GoalIntakeResult,
    IntentInterpretation,
    MemoryUseDecision,
    V4_PROVIDER_STATUSES,
)
from core.services.v4.intent_clarification import (
    IntentClarificationService,
    IntentClarificationServiceResult,
)
from core.services.v4.memory_conflict import (
    MemoryContextFixture,
    MemoryEvidenceSnapshot,
    assess_memory_conflict,
    summarize_memory_influence,
)
from core.services.v4.memory_need_classifier import (
    classify_memory_need,
    filter_relevant_memory_types,
)
from core.services.v4.recall_query_builder import build_recall_query
from core.services.v4.memory_types import V4_MEMORY_RELEVANCE_LEVELS
from core.services.v4.reasoning_provider import ReasoningProviderBase, invoke_reasoning_provider

MEMORY_USE_OUTPUT_CONTRACT = "MemoryUseDecision"


@dataclass
class MemoryReasoningServiceResult:
    intake: GoalIntakeResult
    interpretation: IntentInterpretation
    decision: MemoryUseDecision
    relevance_level: str
    reason: str
    influence_summary: str
    preferred_source: str
    current_evidence_required: bool
    provider_status: str
    used_fallback: bool
    message: str | None = None

    def __post_init__(self):
        if self.relevance_level not in V4_MEMORY_RELEVANCE_LEVELS:
            raise ValueError("invalid_relevance_level")
        if self.preferred_source not in {"none", "memory", "repository_evidence"}:
            raise ValueError("invalid_preferred_source")
        if self.provider_status not in V4_PROVIDER_STATUSES:
            raise ValueError("invalid_provider_status")


class MemoryReasoningService:
    def __init__(
        self,
        *,
        intent_clarification: IntentClarificationService | None = None,
        provider: ReasoningProviderBase | None = None,
        config: ProviderConfig | None = None,
        http_post=None,
    ):
        self.intent_clarification = intent_clarification or IntentClarificationService(
            provider=provider,
            config=config,
            http_post=http_post,
        )
        self.provider = provider
        self.config = config

    def evaluate(
        self,
        raw_input: str,
        *,
        memory_context: MemoryContextFixture | None = None,
        evidence_snapshot: MemoryEvidenceSnapshot | None = None,
    ) -> MemoryReasoningServiceResult:
        if not isinstance(raw_input, str) or not raw_input.strip():
            raise ValueError("raw_input_must_be_non_empty")

        clarification_result = self.intent_clarification.evaluate(raw_input)
        return self.evaluate_from_clarification(
            clarification_result,
            memory_context=memory_context,
            evidence_snapshot=evidence_snapshot,
        )

    def evaluate_from_clarification(
        self,
        clarification_result: IntentClarificationServiceResult,
        *,
        memory_context: MemoryContextFixture | None = None,
        evidence_snapshot: MemoryEvidenceSnapshot | None = None,
    ) -> MemoryReasoningServiceResult:
        intake = clarification_result.intake
        interpretation = clarification_result.interpretation

        provider_decision = self._provider_decision(intake, interpretation)
        if provider_decision is not None:
            decision = provider_decision
            reason = decision.relevance_summary or "Memory decision produced by reasoning provider."
        else:
            decision, reason = _deterministic_memory_decision(
                intake,
                interpretation,
                memory_context=memory_context,
                evidence_snapshot=evidence_snapshot,
            )

        relevance_level = _relevance_level(decision.memory_needed, decision.memory_types)
        influence_summary = summarize_memory_influence(
            memory_needed=decision.memory_needed,
            memory_types=decision.memory_types,
            reason=reason,
            memory_ids=decision.memory_ids,
            conflict_detected=decision.conflict_detected,
            preferred_source=_preferred_source(decision, evidence_snapshot, memory_context),
        )

        preferred_source = _preferred_source(decision, evidence_snapshot, memory_context)
        current_evidence_required = decision.conflict_detected and preferred_source == "repository_evidence"

        return MemoryReasoningServiceResult(
            intake=intake,
            interpretation=interpretation,
            decision=decision,
            relevance_level=relevance_level,
            reason=reason,
            influence_summary=influence_summary,
            preferred_source=preferred_source,
            current_evidence_required=current_evidence_required,
            provider_status=clarification_result.provider_status,
            used_fallback=clarification_result.used_fallback,
            message=clarification_result.message,
        )

    def _provider_decision(
        self,
        intake: GoalIntakeResult,
        interpretation: IntentInterpretation,
    ) -> MemoryUseDecision | None:
        if self.provider is None:
            return None
        capability = self.provider.capability()
        if not capability.available:
            return None

        request = ProviderRequest(
            profile_id=capability.model_profiles[0].profile_id
            if capability.model_profiles
            else "fake-default",
            output_contract=MEMORY_USE_OUTPUT_CONTRACT,
            prompt_context={
                "task": "memory_reasoning",
                "raw_input": intake.raw_input,
                "goal_type": intake.goal_type,
                "interpretation_id": interpretation.interpretation_id,
            },
        )
        invoke_result = invoke_reasoning_provider(self.provider, request)
        if invoke_result.status != "success" or invoke_result.response is None:
            return None
        return _memory_decision_from_payload(
            invoke_result.response.structured_payload,
            intake_id=intake.intake_id,
        )


def _deterministic_memory_decision(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation,
    *,
    memory_context: MemoryContextFixture | None,
    evidence_snapshot: MemoryEvidenceSnapshot | None,
) -> tuple[MemoryUseDecision, str]:
    memory_needed, memory_types, reason = classify_memory_need(intake, interpretation)
    ignored_types = memory_context.ignored_types if memory_context else set()
    available_types = set(memory_context.available_types.keys()) if memory_context else None
    selected_types = filter_relevant_memory_types(
        memory_types,
        available_types=available_types,
        ignored_types=ignored_types,
    )

    if memory_needed and not selected_types and memory_types:
        memory_needed = False
        reason = "Requested memory types are unavailable or irrelevant for this intake."

    recall_query = None
    memory_ids: list[str] = []
    if memory_needed and selected_types:
        recall_query = build_recall_query(intake, selected_types)
        if memory_context is not None:
            memory_ids = memory_context.memory_ids_for_types(selected_types)

    conflict_detected, conflict_summary, preferred_source, _ = assess_memory_conflict(
        memory_types=selected_types,
        snapshot=evidence_snapshot,
        context=memory_context,
    )

    if conflict_detected and preferred_source == "repository_evidence":
        reason = reason + " Repository evidence wins over conflicting memory."

    decision = MemoryUseDecision(
        intake_id=intake.intake_id,
        memory_needed=memory_needed,
        memory_types=selected_types,
        recall_query=recall_query,
        relevance_summary=reason,
        memory_ids=memory_ids,
        conflict_detected=conflict_detected,
        conflict_summary=conflict_summary,
    )
    return decision, reason


def _memory_decision_from_payload(payload: dict, *, intake_id: str) -> MemoryUseDecision:
    return MemoryUseDecision(
        intake_id=intake_id,
        memory_needed=bool(payload.get("memory_needed", False)),
        memory_types=list(payload.get("memory_types", [])),
        recall_query=payload.get("recall_query"),
        relevance_summary=payload.get("relevance_summary"),
        memory_ids=list(payload.get("memory_ids", [])),
        conflict_detected=bool(payload.get("conflict_detected", False)),
        conflict_summary=payload.get("conflict_summary"),
    )


def _relevance_level(memory_needed: bool, memory_types: list[str]) -> str:
    if not memory_needed:
        return "none"
    if len(memory_types) >= 3:
        return "high"
    if len(memory_types) == 1:
        return "medium"
    return "low" if not memory_types else "medium"


def _preferred_source(
    decision: MemoryUseDecision,
    evidence_snapshot: MemoryEvidenceSnapshot | None,
    memory_context: MemoryContextFixture | None,
) -> str:
    _, _, preferred_source, _ = assess_memory_conflict(
        memory_types=decision.memory_types,
        snapshot=evidence_snapshot,
        context=memory_context,
    )
    if decision.conflict_detected:
        return "repository_evidence"
    if decision.memory_needed:
        return preferred_source if preferred_source != "none" else "memory"
    return "none"


def format_memory_reasoning_summary(result: MemoryReasoningServiceResult) -> str:
    lines = [
        f"memory_needed: {str(result.decision.memory_needed).lower()}",
        f"memory_types: {', '.join(result.decision.memory_types) if result.decision.memory_types else 'none'}",
        f"relevance_level: {result.relevance_level}",
        f"preferred_source: {result.preferred_source}",
        f"current_evidence_required: {str(result.current_evidence_required).lower()}",
        f"conflict_detected: {str(result.decision.conflict_detected).lower()}",
        f"reason: {result.reason}",
        f"influence: {result.influence_summary}",
    ]
    if result.decision.recall_query:
        lines.insert(2, f"recall_query: {result.decision.recall_query}")
    if result.decision.conflict_summary:
        lines.append(f"conflict_summary: {result.decision.conflict_summary}")
    return "\n".join(lines)
