# =========================================================
# FILE: core/services/v4/local_semantic_model.py
# JARVIS v4 - LOCAL SEMANTIC MODEL ADAPTER SEAM (Learning Brain L14)
# =========================================================
#
# CONTRACT:
# - Replaceable local semantic model adapter seam; fake deterministic model for tests
# - Real local model disabled unless explicit enablement gates are satisfied
# - No provider/network/API key; no model download; no production trust
# =========================================================

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from core.contracts.v4.training_data import (
    MODEL_EVALUATION_SCHEMA_VERSION,
    ModelEvaluationReference,
)

LOCAL_SEMANTIC_MODEL_SCHEMA_VERSION = "1.0"
SERVICE_NAME = "v4_local_semantic_model"

MODEL_KINDS = frozenset({"fake", "disabled", "external_local_placeholder"})
SEMANTIC_TASKS = frozenset(
    {
        "intent_classification",
        "meaning_summary",
        "risk_hint",
        "confidence",
        "combined",
    }
)

HIGH_CONFIDENCE_THRESHOLD = 0.85
LOW_CONFIDENCE_THRESHOLD = 0.55

REAL_MODEL_ENABLEMENT_REQUIREMENTS = (
    "dataset_version",
    "eval_suite_and_holdout_split",
    "model_registry_record",
    "rollback_plan",
    "owner_approval",
    "baseline_comparison_passing",
)


@dataclass(frozen=True)
class LocalSemanticModelResult:
    schema_version: str
    model_adapter_id: str
    model_kind: str
    task: str
    input_text: str
    confidence: float
    enabled: bool
    limitations: tuple[str, ...]
    provenance: dict
    predicted_intent: str | None = None
    meaning_summary: str | None = None
    risk_hint: str | None = None
    blocked_reason: str | None = None

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "model_adapter_id": self.model_adapter_id,
            "model_kind": self.model_kind,
            "task": self.task,
            "input_text": self.input_text,
            "predicted_intent": self.predicted_intent,
            "meaning_summary": self.meaning_summary,
            "risk_hint": self.risk_hint,
            "confidence": self.confidence,
            "enabled": self.enabled,
            "blocked_reason": self.blocked_reason,
            "limitations": list(self.limitations),
            "provenance": dict(self.provenance),
        }


@dataclass(frozen=True)
class RealModelEnablementAssessment:
    enabled: bool
    blockers: tuple[str, ...]
    evaluation_reference: ModelEvaluationReference | None = None

    def to_dict(self) -> dict:
        payload = {
            "enabled": self.enabled,
            "blockers": list(self.blockers),
            "requirements": list(REAL_MODEL_ENABLEMENT_REQUIREMENTS),
        }
        if self.evaluation_reference is not None:
            payload["evaluation_reference"] = self.evaluation_reference.to_dict()
        return payload


class LocalSemanticModelAdapter:
    """Replaceable adapter seam for local semantic tasks."""

    adapter_id = "local_semantic_model_adapter"
    model_kind = "disabled"

    def run(
        self,
        input_text: str,
        *,
        task: str = "combined",
        enablement: RealModelEnablementAssessment | None = None,
    ) -> LocalSemanticModelResult:
        raise NotImplementedError


class FakeDeterministicLocalSemanticModel(LocalSemanticModelAdapter):
    adapter_id = "fake_deterministic_local_semantic_model"
    model_kind = "fake"

    def run(
        self,
        input_text: str,
        *,
        task: str = "combined",
        enablement: RealModelEnablementAssessment | None = None,
    ) -> LocalSemanticModelResult:
        text = (input_text or "").strip()
        if not text:
            raise ValueError("input_text_must_be_non_empty")
        if task not in SEMANTIC_TASKS:
            raise ValueError("unsupported_semantic_task")

        digest = hashlib.sha256(text.lower().encode("utf-8")).hexdigest()
        bucket = int(digest[:8], 16) % 100
        confidence = 0.55 + (bucket / 100.0) * 0.4
        predicted_intent = _predict_intent(text, bucket)
        meaning_summary = (
            f"Fake local semantic suggestion for task={task}; routing-only, not truth."
        )
        risk_hint = "read" if bucket < 80 else "medium"

        return LocalSemanticModelResult(
            schema_version=LOCAL_SEMANTIC_MODEL_SCHEMA_VERSION,
            model_adapter_id=self.adapter_id,
            model_kind=self.model_kind,
            task=task,
            input_text=text,
            predicted_intent=predicted_intent,
            meaning_summary=meaning_summary,
            risk_hint=risk_hint,
            confidence=round(confidence, 3),
            enabled=True,
            blocked_reason=None,
            limitations=(
                "Fake deterministic local model for tests only.",
                "Not owner-ready intelligence; suggestion/routing only.",
                "Cannot override owner-confirmed lesson or PROJECT_STATUS evidence.",
            ),
            provenance={
                "source": SERVICE_NAME,
                "adapter": self.adapter_id,
                "deterministic_bucket": bucket,
            },
        )


class DisabledExternalLocalSemanticModel(LocalSemanticModelAdapter):
    adapter_id = "external_local_placeholder"
    model_kind = "external_local_placeholder"

    def run(
        self,
        input_text: str,
        *,
        task: str = "combined",
        enablement: RealModelEnablementAssessment | None = None,
    ) -> LocalSemanticModelResult:
        text = (input_text or "").strip()
        assessment = enablement or assess_real_model_enablement()
        blockers = assessment.blockers
        return LocalSemanticModelResult(
            schema_version=LOCAL_SEMANTIC_MODEL_SCHEMA_VERSION,
            model_adapter_id=self.adapter_id,
            model_kind="disabled" if not assessment.enabled else self.model_kind,
            task=task,
            input_text=text,
            predicted_intent=None,
            meaning_summary=None,
            risk_hint=None,
            confidence=0.0,
            enabled=False,
            blocked_reason="; ".join(blockers) if blockers else "real_local_model_disabled",
            limitations=(
                "Real local model path disabled until enablement gates are satisfied.",
                "No model download, runtime, or production routing in L14.",
            ),
            provenance={
                "source": SERVICE_NAME,
                "adapter": self.adapter_id,
                "enablement": assessment.to_dict(),
            },
        )


def assess_real_model_enablement(
    *,
    evaluation_reference: ModelEvaluationReference | dict | None = None,
    dataset_version: str | None = None,
    model_registry_record: dict | None = None,
    rollback_plan_reference: str | None = None,
    owner_approved: bool = False,
) -> RealModelEnablementAssessment:
    blockers: list[str] = []
    eval_ref = _coerce_evaluation_reference(evaluation_reference)

    if not dataset_version and eval_ref is None:
        blockers.append("missing_dataset_version")
    elif eval_ref is not None and not eval_ref.dataset_version.strip():
        blockers.append("missing_dataset_version")

    if eval_ref is None:
        blockers.append("missing_eval_suite_and_holdout_split")
    else:
        if not eval_ref.eval_split_reference.strip():
            blockers.append("missing_eval_split_reference")
        if not eval_ref.holdout_reference.strip():
            blockers.append("missing_holdout_reference")
        if eval_ref.status not in {"approved"}:
            blockers.append(f"evaluation_status={eval_ref.status}")
        if not eval_ref.passed:
            blockers.append("evaluation_not_passing")
        if eval_ref.owner_approval_required and not owner_approved:
            blockers.append("owner_approval_missing")

    if model_registry_record is None and (
        eval_ref is None or eval_ref.provenance.get("model_registry_record") is None
    ):
        blockers.append("missing_model_registry_record")

    rollback = rollback_plan_reference
    if rollback is None and eval_ref is not None:
        rollback = eval_ref.rollback_reference
    if not rollback:
        blockers.append("missing_rollback_plan")

    if not owner_approved:
        blockers.append("owner_approval_missing")

    if eval_ref is not None and not eval_ref.baseline_comparison_summary.strip():
        blockers.append("missing_baseline_comparison_summary")

    enabled = not blockers
    return RealModelEnablementAssessment(
        enabled=enabled,
        blockers=tuple(blockers),
        evaluation_reference=eval_ref,
    )


def select_local_model_adapter(
    *,
    prefer_fake: bool = True,
    enablement: RealModelEnablementAssessment | None = None,
) -> LocalSemanticModelAdapter:
    assessment = enablement or assess_real_model_enablement()
    if not assessment.enabled:
        if prefer_fake:
            return FakeDeterministicLocalSemanticModel()
        return DisabledExternalLocalSemanticModel()
    if prefer_fake:
        return FakeDeterministicLocalSemanticModel()
    return DisabledExternalLocalSemanticModel()


def run_local_semantic_task(
    input_text: str,
    *,
    task: str = "combined",
    adapter: LocalSemanticModelAdapter | None = None,
    enablement: RealModelEnablementAssessment | None = None,
    force_real_path: bool = False,
) -> LocalSemanticModelResult:
    model = adapter or select_local_model_adapter(
        prefer_fake=not force_real_path,
        enablement=enablement,
    )
    return model.run(input_text, task=task, enablement=enablement)


def build_local_model_seam_explanation_payload(raw_goal: str) -> dict:
    """Read-only local model seam explanation from adapter/router gates + PROJECT_STATUS."""
    from core.services.v4.semantic_model_router import (
        ROUTING_ORDER_SUMMARY,
        route_semantic_interpretation,
    )
    from core.services.v4.status_aggregator import (
        default_project_status_path,
        explain_next_checkpoint_why,
        load_project_status_snapshot,
    )

    text = " ".join((raw_goal or "").strip().lower().split())
    snapshot = load_project_status_snapshot()
    status_path = snapshot.get("source_path") or str(default_project_status_path())
    enablement = assess_real_model_enablement()
    fake_result = run_local_semantic_task(raw_goal, task="combined")
    disabled_result = DisabledExternalLocalSemanticModel().run(
        raw_goal,
        task="combined",
        enablement=enablement,
    )
    routing = route_semantic_interpretation(
        raw_input=raw_goal,
        lesson_lookup=None,
        provider_teacher_result=None,
        enablement=enablement,
    )
    why_line, _why_sources = explain_next_checkpoint_why()

    focus = "general"
    if "final authority" in text:
        focus = "final_authority"
    elif "routing order" in text or "semantic routing" in text:
        focus = "routing_order"
    elif "unavailable" in text:
        focus = "unavailable_fallback"
    elif "tinyllama" in text or "real local model" in text or "enable ho gaya" in text:
        focus = "real_model_enablement"
    elif "override" in text:
        focus = "override_limits"
    elif "next checkpoint" in text or "local model seam ke baad" in text:
        focus = "next_checkpoint"

    return {
        "schema_version": LOCAL_SEMANTIC_MODEL_SCHEMA_VERSION,
        "focus": focus,
        "routing_order": ROUTING_ORDER_SUMMARY,
        "current_checkpoint": snapshot.get("current_checkpoint_id", "unknown"),
        "next_allowed_checkpoint": snapshot.get("next_allowed_checkpoint", "unknown"),
        "status_source": status_path,
        "fake_adapter_enabled_for_tests": fake_result.enabled,
        "real_model_enabled": enablement.enabled,
        "real_model_blockers": list(enablement.blockers),
        "local_model_is_final_authority": False,
        "can_override_project_status": False,
        "can_override_owner_confirmed_lesson": False,
        "routing_decision": routing.to_dict(),
        "fake_model_result": fake_result.to_dict(),
        "disabled_real_model_result": disabled_result.to_dict(),
        "next_checkpoint_why": why_line,
        "limitations": list(fake_result.limitations),
        "provenance": {
            "source": SERVICE_NAME,
            "route": "local_model_seam_explanation_query",
            "status_source": status_path,
        },
    }


def _predict_intent(text: str, bucket: int) -> str:
    lowered = text.lower()
    if any(marker in lowered for marker in ("status", "checkpoint", "project_status")):
        return "status_request"
    if any(marker in lowered for marker in ("plan", "next step", "roadmap")):
        return "project_planning"
    if bucket % 3 == 0:
        return "casual_answer"
    if bucket % 3 == 1:
        return "repo_inspection"
    return "uncertain"


def _coerce_evaluation_reference(
    payload: ModelEvaluationReference | dict | None,
) -> ModelEvaluationReference | None:
    if payload is None:
        return None
    if isinstance(payload, ModelEvaluationReference):
        return payload
    if isinstance(payload, dict):
        return ModelEvaluationReference.from_dict(payload)
    return None
