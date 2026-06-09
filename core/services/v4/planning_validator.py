# =========================================================
# FILE: core/services/v4/planning_validator.py
# JARVIS v4 - PLAN QUALITY VALIDATOR (Phase 7)
# =========================================================

from core.contracts.v4.reasoning import PlanDraft, VerificationStrategy


def validate_plan_bundle(plan: PlanDraft, verification: VerificationStrategy) -> None:
    if not isinstance(plan, PlanDraft):
        raise ValueError("plan_must_be_plan_draft")
    if not isinstance(verification, VerificationStrategy):
        raise ValueError("verification_must_be_verification_strategy")
    if not plan.success_criteria:
        raise ValueError("missing_success_criteria")
    if not plan.verification_approach.strip():
        raise ValueError("missing_verification_approach")
    if not verification.evidence_required:
        raise ValueError("missing_evidence_required")
    if plan.risk_level in {"high", "critical"} and not plan.approval_required:
        raise ValueError("high_risk_requires_approval")


def validate_plan_draft(plan: PlanDraft) -> None:
    if not isinstance(plan, PlanDraft):
        raise ValueError("plan_must_be_plan_draft")
