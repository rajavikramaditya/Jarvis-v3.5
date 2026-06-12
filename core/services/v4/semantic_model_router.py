# =========================================================
# FILE: core/services/v4/semantic_model_router.py
# JARVIS v4 - SEMANTIC MODEL ROUTER (Learning Brain L14)
# =========================================================
#
# CONTRACT:
# Routing order:
# 1. strong owner-confirmed semantic lesson
# 2. eval-approved local model when confidence high
# 3. provider teacher when configured
# 4. clarification / honest limitation
# 5. degraded deterministic fallback (routing only)
# =========================================================

from __future__ import annotations

from dataclasses import dataclass, field

from core.contracts.v4.training_data import ModelEvaluationReference
from core.services.v4.local_semantic_model import (
    HIGH_CONFIDENCE_THRESHOLD,
    LOCAL_SEMANTIC_MODEL_SCHEMA_VERSION,
    LOW_CONFIDENCE_THRESHOLD,
    RealModelEnablementAssessment,
    assess_real_model_enablement,
    run_local_semantic_task,
)
from core.services.v4.provider_teacher import has_strong_owner_confirmed_lesson
from core.services.v4.semantic_lesson_store import LessonLookupResult

SEMANTIC_MODEL_ROUTER_SCHEMA_VERSION = "1.0"
SERVICE_NAME = "v4_semantic_model_router"

ROUTING_ORDER_SUMMARY = (
    "1) strong owner-confirmed semantic lesson; "
    "2) eval-approved high-confidence local model suggestion; "
    "3) provider teacher when configured; "
    "4) clarification or honest limitation; "
    "5) degraded deterministic fallback for routing only"
)

ROUTE_VALUES = frozenset(
    {
        "owner_confirmed_lesson",
        "local_model_suggestion",
        "provider_teacher",
        "clarification",
        "degraded_fallback",
    }
)


@dataclass(frozen=True)
class SemanticModelRoutingDecision:
    schema_version: str
    route: str
    selected_source: str
    confidence: float
    reason: str
    local_model_used: bool
    provider_used: bool
    lesson_used: bool
    clarification_required: bool
    policy_limitations: tuple[str, ...]
    fallback_used: bool
    provenance: dict
    evaluation_reference: dict | None = None
    rollback_reference: str | None = None
    local_model_result: dict | None = None
    provider_comparison: dict | None = None

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "route": self.route,
            "selected_source": self.selected_source,
            "confidence": self.confidence,
            "reason": self.reason,
            "local_model_used": self.local_model_used,
            "provider_used": self.provider_used,
            "lesson_used": self.lesson_used,
            "clarification_required": self.clarification_required,
            "policy_limitations": list(self.policy_limitations),
            "fallback_used": self.fallback_used,
            "evaluation_reference": self.evaluation_reference,
            "rollback_reference": self.rollback_reference,
            "local_model_result": self.local_model_result,
            "provider_comparison": self.provider_comparison,
            "provenance": dict(self.provenance),
        }


def route_semantic_interpretation(
    *,
    raw_input: str,
    lesson_lookup: LessonLookupResult | None = None,
    provider_teacher_result: dict | None = None,
    enablement: RealModelEnablementAssessment | None = None,
    evaluation_reference: ModelEvaluationReference | dict | None = None,
    owner_approved: bool = False,
    status_evidence_conflict: bool = False,
    high_risk: bool = False,
    prefer_fake_local_model: bool = True,
) -> SemanticModelRoutingDecision:
    text = (raw_input or "").strip()
    if not text:
        raise ValueError("raw_input_must_be_non_empty")

    limitations = (
        "Local model output is suggestion only; not truth or policy authority.",
        "Provider teacher remains advisory; cannot approve local model as authority.",
        "PROJECT_STATUS and owner-confirmed lesson remain stronger than local model.",
        "Degraded fallback is routing-only; not owner-ready intelligence.",
    )
    assessment = enablement or assess_real_model_enablement(
        evaluation_reference=evaluation_reference,
        owner_approved=owner_approved,
    )

    if has_strong_owner_confirmed_lesson(lesson_lookup):
        match = lesson_lookup.match if lesson_lookup is not None else None
        return SemanticModelRoutingDecision(
            schema_version=SEMANTIC_MODEL_ROUTER_SCHEMA_VERSION,
            route="owner_confirmed_lesson",
            selected_source="semantic_lesson",
            confidence=float(match.score if match is not None else 1.0),
            reason="Strong owner-confirmed semantic lesson overrides local model and provider.",
            local_model_used=False,
            provider_used=False,
            lesson_used=True,
            clarification_required=False,
            policy_limitations=limitations,
            fallback_used=False,
            provenance={
                "source": SERVICE_NAME,
                "lesson_id": match.lesson_id if match is not None else None,
            },
        )

    if status_evidence_conflict:
        return SemanticModelRoutingDecision(
            schema_version=SEMANTIC_MODEL_ROUTER_SCHEMA_VERSION,
            route="clarification",
            selected_source="status_evidence_conflict",
            confidence=0.0,
            reason="Local model cannot override PROJECT_STATUS or evidence truth.",
            local_model_used=False,
            provider_used=False,
            lesson_used=False,
            clarification_required=True,
            policy_limitations=limitations
            + ("Status/evidence conflict blocks local model suggestion.",),
            fallback_used=False,
            provenance={"source": SERVICE_NAME, "rule": "status_evidence_conflict"},
        )

    local_result = run_local_semantic_task(
        text,
        adapter=None,
        enablement=assessment,
        force_real_path=not prefer_fake_local_model,
    )
    eval_dict = (
        assessment.evaluation_reference.to_dict()
        if assessment.evaluation_reference is not None
        else None
    )
    rollback_ref = (
        assessment.evaluation_reference.rollback_reference
        if assessment.evaluation_reference is not None
        else None
    )

    eval_approved = (
        assessment.evaluation_reference is not None
        and assessment.evaluation_reference.status == "approved"
        and assessment.evaluation_reference.passed
    )
    local_high_confidence = (
        local_result.enabled
        and local_result.confidence >= HIGH_CONFIDENCE_THRESHOLD
        and eval_approved
        and not high_risk
    )

    if local_high_confidence:
        return SemanticModelRoutingDecision(
            schema_version=SEMANTIC_MODEL_ROUTER_SCHEMA_VERSION,
            route="local_model_suggestion",
            selected_source=local_result.model_adapter_id,
            confidence=local_result.confidence,
            reason="Eval-approved high-confidence local model suggestion; not final authority.",
            local_model_used=True,
            provider_used=False,
            lesson_used=False,
            clarification_required=False,
            policy_limitations=limitations,
            fallback_used=False,
            evaluation_reference=eval_dict,
            rollback_reference=rollback_ref,
            local_model_result=local_result.to_dict(),
            provenance={"source": SERVICE_NAME, "rule": "eval_approved_local_model"},
        )

    provider_available = _provider_teacher_available(provider_teacher_result)
    if provider_available:
        comparison = None
        if provider_teacher_result is not None:
            from core.services.v4.provider_teacher import compare_provider_with_local_model

            comparison = compare_provider_with_local_model(
                provider_teacher_result,
                local_result.to_dict(),
            )
        return SemanticModelRoutingDecision(
            schema_version=SEMANTIC_MODEL_ROUTER_SCHEMA_VERSION,
            route="provider_teacher",
            selected_source=str(
                provider_teacher_result.get("provider_name", "provider_teacher")
                if provider_teacher_result
                else "provider_teacher"
            ),
            confidence=float(
                provider_teacher_result.get("confidence", 0.0)
                if provider_teacher_result
                else 0.0
            ),
            reason=_provider_route_reason(local_result, assessment),
            local_model_used=local_result.enabled,
            provider_used=True,
            lesson_used=False,
            clarification_required=local_result.confidence < LOW_CONFIDENCE_THRESHOLD,
            policy_limitations=limitations,
            fallback_used=False,
            evaluation_reference=eval_dict,
            rollback_reference=rollback_ref,
            local_model_result=local_result.to_dict(),
            provider_comparison=comparison,
            provenance={"source": SERVICE_NAME, "rule": "provider_teacher_fallback"},
        )

    if (
        not local_result.enabled
        or local_result.confidence < LOW_CONFIDENCE_THRESHOLD
        or not eval_approved
        or high_risk
        or local_result.confidence < HIGH_CONFIDENCE_THRESHOLD
    ):
        return SemanticModelRoutingDecision(
            schema_version=SEMANTIC_MODEL_ROUTER_SCHEMA_VERSION,
            route="clarification",
            selected_source="clarification",
            confidence=local_result.confidence,
            reason=_clarification_reason(local_result, assessment, high_risk=high_risk),
            local_model_used=local_result.enabled,
            provider_used=False,
            lesson_used=False,
            clarification_required=True,
            policy_limitations=limitations,
            fallback_used=False,
            evaluation_reference=eval_dict,
            rollback_reference=rollback_ref,
            local_model_result=local_result.to_dict(),
            provenance={"source": SERVICE_NAME, "rule": "clarification_required"},
        )

    return SemanticModelRoutingDecision(
        schema_version=SEMANTIC_MODEL_ROUTER_SCHEMA_VERSION,
        route="degraded_fallback",
        selected_source="deterministic_baseline_routing",
        confidence=local_result.confidence,
        reason="Degraded deterministic routing fallback only; not owner-ready truth.",
        local_model_used=local_result.enabled,
        provider_used=False,
        lesson_used=False,
        clarification_required=False,
        policy_limitations=limitations,
        fallback_used=True,
        evaluation_reference=eval_dict,
        rollback_reference=rollback_ref,
        local_model_result=local_result.to_dict(),
        provenance={"source": SERVICE_NAME, "rule": "degraded_fallback"},
    )


def routing_context_marker(decision: SemanticModelRoutingDecision) -> str:
    return (
        "semantic_model_router:"
        f"route={decision.route};"
        f"selected_source={decision.selected_source};"
        f"confidence={decision.confidence:.3f};"
        f"local_model_used={'yes' if decision.local_model_used else 'no'};"
        f"provider_used={'yes' if decision.provider_used else 'no'};"
        f"lesson_used={'yes' if decision.lesson_used else 'no'};"
        f"clarification_required={'yes' if decision.clarification_required else 'no'};"
        f"fallback_used={'yes' if decision.fallback_used else 'no'}"
    )


def semantic_model_router_metadata_from_context(known_context: list[str]) -> dict | None:
    for entry in known_context:
        if not entry.startswith("semantic_model_router:"):
            continue
        parts: dict[str, str] = {}
        for token in entry.split(";"):
            if "=" not in token:
                continue
            key, value = token.split("=", 1)
            if key.startswith("semantic_model_router:"):
                key = key.split(":", 1)[1]
            parts[key] = value
        return parts
    return None


def _provider_teacher_available(provider_teacher_result: dict | None) -> bool:
    if provider_teacher_result is None:
        return False
    status = provider_teacher_result.get("status")
    return status in {"success", "used"} or provider_teacher_result.get("intent") is not None


def _provider_route_reason(
    local_result,
    assessment: RealModelEnablementAssessment,
) -> str:
    if not assessment.enabled:
        return (
            "Local model disabled or missing eval approval; provider teacher used as advisory fallback."
        )
    if local_result.confidence < HIGH_CONFIDENCE_THRESHOLD:
        return "Local model confidence below high threshold; provider teacher advisory path selected."
    return "Provider teacher advisory path selected after local model did not qualify."


def _clarification_reason(
    local_result,
    assessment: RealModelEnablementAssessment,
    *,
    high_risk: bool,
) -> str:
    reasons: list[str] = []
    if not assessment.enabled:
        reasons.append("real_local_model_disabled")
    if assessment.evaluation_reference is None or assessment.evaluation_reference.status != "approved":
        reasons.append("missing_eval_approval")
    if local_result.confidence < LOW_CONFIDENCE_THRESHOLD:
        reasons.append("local_model_confidence_low")
    if high_risk:
        reasons.append("high_risk_requires_clarification")
    if not reasons:
        reasons.append("safe_clarification_required")
    return "; ".join(reasons)
