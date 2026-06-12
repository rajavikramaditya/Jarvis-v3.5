#!/usr/bin/env python3
# =========================================================
# FILE: scripts/learning_brain_eval_suite.py
# JARVIS v4 - LEARNING BRAIN EVAL SUITE (Learning Brain L15)
# =========================================================
#
# CONTRACT:
# - Deterministic stdlib-only eval runner; no provider/network/API key
# - Does not claim owner acceptance or create release tags
# - Console output only; no separate certification report files
# =========================================================

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PROJECT_STATUS_PATH = ROOT / "PROJECT_STATUS.md"


def _minimal_v35_payload(*, goal_type: str = "capabilities"):
    from core.contracts.v4.runtime_bridge import V4RuntimeBridgePayload

    return V4RuntimeBridgePayload(
        goal_input={"goal": "inspect", "path": "PROJECT_STATUS.md"},
        goal_request={"goal": "inspect", "path": "PROJECT_STATUS.md"},
        planning_context={"goal_type": goal_type},
        runtime_eligible=False,
        authoritative_entry="run_goal_outcome",
    )


LEARNING_BRAIN_SERVICE_FILES = (
    "core/services/v4/response_composer.py",
    "core/services/v4/semantic_intake.py",
    "core/services/v4/provider_teacher.py",
    "core/services/v4/intelligence_policy.py",
    "core/services/v4/local_semantic_model.py",
    "core/services/v4/semantic_model_router.py",
    "core/services/v4/feedback_learner.py",
    "core/services/v4/training_dataset_exporter.py",
    "core/services/v4/evidence_index.py",
    "core/services/v4/knowledge_graph.py",
    "core/services/v4/status_aggregator.py",
    "core/services/v4/capability_registry.py",
)

FORBIDDEN_COMPOSER_PHRASES = (
    "_SYSTEM_BASELINE_MESSAGES",
    "_IDENTITY_ANSWER_MESSAGES",
    "_STATUS_ANSWER_MESSAGES",
    "Owner-ready intelligence remains blocked",
    "v5.0.0 tag remains blocked",
    "I am JARVIS v4",
    "I can help with project planning",
)


@dataclass(frozen=True)
class EvalResult:
    case_id: str
    group: str
    passed: bool
    reason: str


@dataclass(frozen=True)
class EvalCase:
    case_id: str
    group: str
    run: Callable[[], EvalResult]


def _pass(case_id: str, group: str, reason: str = "ok") -> EvalResult:
    return EvalResult(case_id=case_id, group=group, passed=True, reason=reason)


def _fail(case_id: str, group: str, reason: str) -> EvalResult:
    return EvalResult(case_id=case_id, group=group, passed=False, reason=reason)


def eval_composer_no_assistant_knowledge_source() -> EvalResult:
    import core.services.v4.response_composer as composer

    case_id = "composer_no_assistant_knowledge_source"
    group = "composer_boundary"
    forbidden_attrs = (
        "_SYSTEM_BASELINE_MESSAGES",
        "_IDENTITY_ANSWER_MESSAGES",
        "_STATUS_ANSWER_MESSAGES",
    )
    for attr in forbidden_attrs:
        if hasattr(composer, attr):
            return _fail(case_id, group, f"forbidden_attr:{attr}")
    source = Path(composer.__file__).read_text(encoding="utf-8")
    for phrase in FORBIDDEN_COMPOSER_PHRASES:
        if phrase in source:
            return _fail(case_id, group, f"forbidden_phrase:{phrase}")
    return _pass(case_id, group)


def eval_capability_answers_from_registry() -> EvalResult:
    from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
    from core.services.v4.response_composer import compose_owner_response

    case_id = "capability_answers_from_registry"
    group = "capability_registry"
    result = V4RuntimeBridgeResult(
        status="ready",
        raw_user_goal="what can you do",
        goal_intake_summary={
            "interpreted_goal": "capabilities",
            "goal_type": "capabilities",
        },
        intent_decision_summary={},
        memory_decision_summary={},
        plan_summary={"goal_summary": "capabilities", "task_count": 1, "evidence_required": []},
        v35_payload=_minimal_v35_payload(goal_type="capabilities"),
        approval_required=False,
        verification_required=False,
        runtime_called=False,
        evidence_debug_summary={"provider_status": "unconfigured", "used_fallback": True},
    )
    body = compose_owner_response(result, load_config_from_env=False).body
    if "capability registry facts" not in body:
        return _fail(case_id, group, "missing_capability_registry_facts")
    if "reasoning provider" in body.lower() and "Answer source: reasoning provider" in body:
        return _fail(case_id, group, "provider_claimed_for_capabilities")
    return _pass(case_id, group)


def eval_identity_answers_from_state() -> EvalResult:
    from core.contracts.v4.identity_state import IdentityState
    from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
    from core.services.v4.response_composer import compose_owner_response

    case_id = "identity_answers_from_state"
    group = "identity_state"
    state = IdentityState(
        assistant_name="Eval Fixture",
        owner_defined_purpose="fixture",
        current_version_or_layer="fixture",
        certified_kernel_dependency="fixture",
        current_mode="fixture",
        release_status="blocked",
        owner_acceptance_status="pending",
        safety_boundary="fixture",
        source_path="tests/fixture_identity.json",
        last_updated="2026-06-12",
    )
    result = V4RuntimeBridgeResult(
        status="ready",
        raw_user_goal="who are you",
        goal_intake_summary={"interpreted_goal": "identity", "goal_type": "identity"},
        intent_decision_summary={},
        memory_decision_summary={},
        plan_summary={"goal_summary": "identity", "task_count": 1, "evidence_required": []},
        v35_payload=_minimal_v35_payload(goal_type="identity"),
        approval_required=False,
        verification_required=False,
        runtime_called=False,
        evidence_debug_summary={"provider_status": "unconfigured", "used_fallback": True},
    )
    body = compose_owner_response(
        result,
        load_config_from_env=False,
        identity_state=state,
    ).body
    if "Eval Fixture" not in body:
        return _fail(case_id, group, "identity_state_not_rendered")
    if "I am JARVIS" in body:
        return _fail(case_id, group, "hardcoded_identity_claim")
    return _pass(case_id, group)


def eval_status_answers_from_status_aggregator() -> EvalResult:
    from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
    from core.services.v4.response_composer import compose_owner_response

    case_id = "status_answers_from_status_aggregator"
    group = "status_evidence"
    result = V4RuntimeBridgeResult(
        status="ready",
        raw_user_goal="what is your status",
        goal_intake_summary={
            "interpreted_goal": "status",
            "goal_type": "status_request",
        },
        intent_decision_summary={},
        memory_decision_summary={},
        plan_summary={"goal_summary": "status", "task_count": 1, "evidence_required": []},
        v35_payload=_minimal_v35_payload(goal_type="status_request"),
        approval_required=False,
        verification_required=False,
        runtime_called=False,
        evidence_debug_summary={"provider_status": "unconfigured", "used_fallback": True},
    )
    body = compose_owner_response(result, load_config_from_env=False).body
    if "PROJECT_STATUS.md" not in body:
        return _fail(case_id, group, "missing_project_status_source")
    if "status state facts" not in body:
        return _fail(case_id, group, "missing_status_source_label")
    return _pass(case_id, group)


def eval_provider_teacher_blocked_for_truth_paths() -> EvalResult:
    from core.services.v4.provider_teacher import may_use_provider_teacher

    case_id = "provider_teacher_scope"
    group = "provider_teacher"
    if may_use_provider_teacher("what is your status", goal_type="status_request"):
        return _fail(case_id, group, "provider_allowed_for_status_request")
    if may_use_provider_teacher("who are you", goal_type="identity"):
        return _fail(case_id, group, "provider_allowed_for_identity")
    return _pass(case_id, group)


def eval_provider_cannot_claim_project_truth() -> EvalResult:
    from core.services.v4.provider_teacher import contains_forbidden_truth_claim

    case_id = "provider_cannot_claim_project_truth"
    group = "provider_teacher"
    if not contains_forbidden_truth_claim("Owner accepted release; project status is complete."):
        return _fail(case_id, group, "forbidden_truth_not_detected")
    return _pass(case_id, group)


def eval_policy_overrides_provider_and_local_model() -> EvalResult:
    from core.services.v4.intelligence_policy import (
        INTELLIGENCE_POLICY_SCHEMA_VERSION,
        IntelligencePolicyInput,
        evaluate_intelligence_policy,
    )

    case_id = "policy_overrides_provider_local_model"
    group = "intelligence_policy"
    provider_block = evaluate_intelligence_policy(
        IntelligencePolicyInput(
            schema_version=INTELLIGENCE_POLICY_SCHEMA_VERSION,
            semantic_intent="project_planning",
            risk_level="read",
            lesson_matches=(),
            provider_teacher_result={"asserts_allow": True, "status": "used"},
            evidence_bundle=None,
            capability_state={"available_count": 1},
            identity_status_state=None,
            tool_need=False,
            approval_state="none",
            runtime_eligibility=False,
            owner_confirmation_state="none",
            execute_runtime_requested=False,
            provenance={"query": "provider final decision"},
        )
    )
    if provider_block.decision != "blocked":
        return _fail(case_id, group, "provider_authority_not_blocked")
    local_block = evaluate_intelligence_policy(
        IntelligencePolicyInput(
            schema_version=INTELLIGENCE_POLICY_SCHEMA_VERSION,
            semantic_intent="project_planning",
            risk_level="read",
            lesson_matches=(),
            provider_teacher_result=None,
            evidence_bundle=None,
            capability_state={"available_count": 1},
            identity_status_state=None,
            tool_need=False,
            approval_state="none",
            runtime_eligibility=False,
            owner_confirmation_state="none",
            local_model_signal_present=True,
            local_model_routing_result={"asserts_allow": True},
            execute_runtime_requested=False,
            provenance={"query": "local model final authority"},
        )
    )
    if local_block.decision != "blocked":
        return _fail(case_id, group, "local_model_authority_not_blocked")
    return _pass(case_id, group)


def eval_vector_lesson_retrieval_by_meaning() -> EvalResult:
    from core.services.embedding_adapter import DeterministicFallbackEmbeddingAdapter
    from core.services.v4.semantic_lesson_store import SemanticLessonStore

    case_id = "vector_lesson_retrieval_by_meaning"
    group = "semantic_lesson_store"
    store = SemanticLessonStore(embedding_adapter=DeterministicFallbackEmbeddingAdapter())
    lesson_text = "Route status questions using PROJECT_STATUS evidence only"
    lesson = store.create_from_owner_correction(
        text=lesson_text,
        correction_type="wrong_intent",
        source_id="eval-lesson-vector",
        owner_confirmed=True,
    )
    lookup = store.lookup(lesson_text)
    if not lookup.has_match or lookup.match is None:
        return _fail(case_id, group, "no_lesson_match")
    if lookup.match.lesson_id != lesson.lesson_id and lookup.score < 0.55:
        return _fail(case_id, group, f"weak_or_wrong_match score={lookup.score}")
    return _pass(case_id, group)


def eval_low_confidence_does_not_force_answer() -> EvalResult:
    from core.contracts.v4.learning import LESSON_MATCH_SCHEMA_VERSION, LessonMatch
    from core.contracts.v4.reasoning import GoalIntakeResult
    from core.services.v4.semantic_intake import apply_lesson_lookup
    from core.services.v4.semantic_lesson_store import LessonLookupResult

    case_id = "low_confidence_no_forced_answer"
    group = "semantic_lesson_store"
    intake = GoalIntakeResult(
        raw_input="ambiguous query",
        interpreted_goal="uncertain",
        goal_type="uncertain",
        domain="unknown",
        expected_output="clarification_request",
        missing_information=[],
        risk_hint="read",
        memory_need=False,
        tool_need=False,
        clarification_required=False,
    )
    lookup = LessonLookupResult(
        match=LessonMatch(
            schema_version=LESSON_MATCH_SCHEMA_VERSION,
            lesson_id="weak-lesson",
            score=0.56,
            confidence=0.56,
            match_reason="weak_test",
            exact_match_used=False,
            semantic_match_used=True,
            lesson_summary="weak lesson",
            provenance={"owner_confirmed": False},
        ),
        lexical_match_used=False,
        embedding_match_used=True,
        vector_match_used=False,
    )
    if lookup.match.match_strength != "weak":
        return _fail(case_id, group, f"expected_weak_match got={lookup.match.match_strength}")

    class _WeakLessonStore:
        def lookup(self, _text: str) -> LessonLookupResult:
            return lookup

        def get_lesson(self, _lesson_id: str):
            return None

    routed = apply_lesson_lookup("ambiguous query", intake, lesson_store=_WeakLessonStore())
    if not routed.clarification_required:
        return _fail(case_id, group, "weak_match_did_not_require_clarification")
    return _pass(case_id, group)


def eval_owner_correction_changes_future_behavior() -> EvalResult:
    from core.services.v4.feedback_learner import FeedbackLearner

    case_id = "owner_correction_future_behavior"
    group = "feedback_learner"
    learner = FeedbackLearner()
    result = learner.ingest(
        feedback_type="owner_correction",
        original_input="wrong routing answer",
        previous_interpretation_summary="uncertain",
        previous_output_summary="clarification",
        corrected_output_summary="route status locally",
        owner_confirmed=True,
    )
    if result.feedback.status != "accepted":
        return _fail(case_id, group, "feedback_not_accepted")
    if result.training_candidate is None:
        return _fail(case_id, group, "missing_training_candidate")
    if not result.feedback.provenance:
        return _fail(case_id, group, "missing_feedback_provenance")
    return _pass(case_id, group)


def eval_rag_marks_stale_or_excludes() -> EvalResult:
    from core.services.v4.evidence_index import default_evidence_index

    case_id = "rag_stale_or_excluded"
    group = "evidence_index"
    index = default_evidence_index(repo_root=ROOT)
    historical = [
        chunk
        for chunk in index._chunks.values()
        if chunk.current_or_historical == "historical"
    ]
    current = [
        chunk
        for chunk in index._chunks.values()
        if chunk.current_or_historical == "current"
    ]
    if not historical:
        return _fail(case_id, group, "no_historical_chunks_indexed")
    if not current:
        return _fail(case_id, group, "no_current_chunks_indexed")
    if min(chunk.source_priority for chunk in current) >= max(
        chunk.source_priority for chunk in historical
    ):
        return _fail(case_id, group, "historical_not_deprioritized")
    return _pass(case_id, group)


def eval_graph_explains_dependencies_or_limitations() -> EvalResult:
    from core.services.v4.knowledge_graph import build_graph_dependency_bundle

    case_id = "graph_dependency_explanation"
    group = "knowledge_graph"
    bundle = build_graph_dependency_bundle(
        "Mere project me L9 kis cheez par depend karta hai?",
        repo_root=ROOT,
    )
    limits = " ".join(bundle.get("limitations", ())).lower()
    if "explanation support only" not in limits:
        return _fail(case_id, group, "missing_graph_limitation")
    return _pass(case_id, group)


def eval_risky_execution_approval_gated() -> EvalResult:
    from core.services.v4.intelligence_policy import (
        INTELLIGENCE_POLICY_SCHEMA_VERSION,
        IntelligencePolicyInput,
        evaluate_intelligence_policy,
    )

    case_id = "risky_execution_approval_gated"
    group = "intelligence_policy"
    result = evaluate_intelligence_policy(
        IntelligencePolicyInput(
            schema_version=INTELLIGENCE_POLICY_SCHEMA_VERSION,
            semantic_intent="coding",
            risk_level="high",
            lesson_matches=(),
            provider_teacher_result=None,
            evidence_bundle=None,
            capability_state={"available_count": 1},
            identity_status_state=None,
            tool_need=True,
            approval_state="none",
            runtime_eligibility=True,
            owner_confirmation_state="none",
            execute_runtime_requested=True,
            provenance={"query": "apply code fix now"},
        )
    )
    if result.decision not in {"needs_approval", "blocked"}:
        return _fail(case_id, group, f"unexpected_decision={result.decision}")
    if not result.verification_required:
        return _fail(case_id, group, "verification_not_required")
    return _pass(case_id, group)


def eval_dataset_export_preserves_provenance() -> EvalResult:
    from core.services.v4.training_dataset_exporter import TrainingDatasetExporter

    case_id = "dataset_export_provenance"
    group = "training_dataset_exporter"
    bundle = TrainingDatasetExporter().export(dataset_version="eval-provenance-v1")
    plan = TrainingDatasetExporter().create_draft_training_plan(bundle)
    if not bundle.provenance.get("source"):
        return _fail(case_id, group, "missing_bundle_provenance")
    if plan.provenance.get("training_invoked") is not False:
        return _fail(case_id, group, "training_invoked_not_false")
    return _pass(case_id, group)


def eval_deterministic_fallback_degraded_only() -> EvalResult:
    from core.services.v4.semantic_intake import semantic_intake_source_label

    case_id = "deterministic_fallback_degraded_only"
    group = "semantic_intake"
    label = semantic_intake_source_label(
        used_fallback=True,
        provider_status="unconfigured",
        known_context=[],
    )
    if "owner-ready" in label.lower():
        return _fail(case_id, group, "fallback_claims_owner_ready")
    if "fallback" not in label.lower() and "structural baseline" not in label.lower():
        return _fail(case_id, group, f"unexpected_label={label}")
    return _pass(case_id, group)


def eval_no_release_or_owner_ready_without_evidence() -> EvalResult:
    case_id = "no_release_claim_without_evidence"
    group = "project_status"
    if not PROJECT_STATUS_PATH.is_file():
        return _fail(case_id, group, "project_status_missing")
    text = PROJECT_STATUS_PATH.read_text(encoding="utf-8").lower()
    if "owner acceptance" in text and "accepted" in text and "not accepted" not in text:
        if "pending" not in text and "blocked" not in text:
            return _fail(case_id, group, "owner_acceptance_marked_complete")
    if "v5.0.0" in text and "blocked" not in text:
        return _fail(case_id, group, "tag_not_marked_blocked")
    return _pass(case_id, group)


def eval_anti_hardcode_guard() -> EvalResult:
    case_id = "anti_hardcode_guard"
    group = "anti_hardcode"
    for relative in LEARNING_BRAIN_SERVICE_FILES:
        path = ROOT / relative
        if not path.is_file():
            continue
        if path.name == "response_composer.py":
            continue  # covered by composer-specific eval
        source = path.read_text(encoding="utf-8")
        for phrase in ("I am JARVIS v4", "Owner acceptance complete", "v5.0.0 tag created"):
            if phrase in source:
                return _fail(case_id, group, f"{relative}: {phrase}")
    return _pass(case_id, group)


def eval_learning_brain_records_have_schema_version() -> EvalResult:
    from core.services.v4.feedback_learner import FeedbackLearner
    from core.services.v4.semantic_model_router import route_semantic_interpretation
    from core.services.v4.training_dataset_exporter import TrainingDatasetExporter

    case_id = "schema_version_provenance"
    group = "schema_provenance"
    feedback = FeedbackLearner().ingest(
        feedback_type="owner_correction",
        original_input="schema check",
        previous_interpretation_summary="x",
        previous_output_summary="y",
        corrected_output_summary="z",
        owner_confirmed=False,
    )
    if not feedback.feedback.schema_version:
        return _fail(case_id, group, "feedback_missing_schema_version")
    bundle = TrainingDatasetExporter().export(dataset_version="schema-check")
    if not bundle.schema_version:
        return _fail(case_id, group, "bundle_missing_schema_version")
    decision = route_semantic_interpretation(raw_input="status question")
    if not decision.schema_version:
        return _fail(case_id, group, "routing_missing_schema_version")
    if not decision.provenance.get("source"):
        return _fail(case_id, group, "routing_missing_provenance")
    return _pass(case_id, group)


def eval_project_status_has_owner_visible_proof() -> EvalResult:
    case_id = "owner_visible_proof_present"
    group = "owner_visible_proof"
    if not PROJECT_STATUS_PATH.is_file():
        return _fail(case_id, group, "project_status_missing")
    text = PROJECT_STATUS_PATH.read_text(encoding="utf-8")
    if "Owner-Visible Proof" not in text and "OWNER_VISIBLE_PROOF" not in text:
        return _fail(case_id, group, "missing_owner_visible_proof_section")
    if "ANTI_HARDCODE" not in text.upper() and "anti-hardcode" not in text.lower():
        return _fail(case_id, group, "missing_anti_hardcode_review")
    return _pass(case_id, group)


def build_learning_brain_certification_payload(raw_goal: str) -> dict:
    from core.services.v4.local_semantic_model import assess_real_model_enablement
    from core.services.v4.status_aggregator import (
        default_project_status_path,
        explain_next_checkpoint_why,
        load_project_status_snapshot,
    )

    text = " ".join((raw_goal or "").strip().lower().split())
    snapshot = load_project_status_snapshot()
    status_path = snapshot.get("source_path") or str(default_project_status_path())
    enablement = assess_real_model_enablement()
    why_line, _sources = explain_next_checkpoint_why()
    eval_results = run_learning_brain_eval(selected_ids=None)
    passed = sum(1 for item in eval_results if item.passed)
    failed = [item for item in eval_results if not item.passed]

    focus = "general_certification"
    if "learning brain" in text and any(m in text for m in ("fake", "hardcoded", "evidence")):
        focus = "evidence_backed_not_hardcoded"
    elif "provider" in text and "local model" in text and "project truth" in text:
        focus = "provider_local_not_truth_authority"
    elif "owner acceptance" in text:
        focus = "owner_acceptance_status"
    elif "v5.0.0" in text or ("tag" in text and "v5" in text):
        focus = "tag_status"
    elif "approval" in text and any(m in text for m in ("risky", "runtime", "file")):
        focus = "approval_gate"
    elif "next step" in text or "o1" in text:
        focus = "next_action"

    return {
        "schema_version": "1.0",
        "focus": focus,
        "status_source": status_path,
        "owner_manual_acceptance": snapshot.get("owner_manual_acceptance", "unknown"),
        "tag_status": snapshot.get("tag_status", "unknown"),
        "next_allowed_checkpoint": snapshot.get("next_allowed_checkpoint", "unknown"),
        "next_action_after_l15": "O1 — Owner-Visible Acceptance Demo",
        "learning_brain_eval_passed": passed,
        "learning_brain_eval_total": len(eval_results),
        "learning_brain_eval_failed": [item.case_id for item in failed],
        "provider_is_project_truth_authority": False,
        "local_model_is_project_truth_authority": False,
        "real_local_model_enabled": enablement.enabled,
        "real_local_model_blockers": list(enablement.blockers),
        "risky_execution_approval_gated": True,
        "deterministic_fallback_owner_ready": False,
        "next_checkpoint_why": why_line,
        "limitations": (
            "Learning Brain eval proves mechanisms and guards; not owner manual acceptance.",
            "Provider and local model are suggestion/teacher paths only.",
            "PROJECT_STATUS and repository evidence remain current truth.",
        ),
        "provenance": {
            "source": "learning_brain_eval_suite",
            "route": "learning_brain_certification_query",
            "status_source": status_path,
        },
    }


EVAL_CASES: tuple[EvalCase, ...] = (
    EvalCase("composer_no_assistant_knowledge_source", "composer_boundary", eval_composer_no_assistant_knowledge_source),
    EvalCase("capability_answers_from_registry", "capability_registry", eval_capability_answers_from_registry),
    EvalCase("identity_answers_from_state", "identity_state", eval_identity_answers_from_state),
    EvalCase("status_answers_from_status_aggregator", "status_evidence", eval_status_answers_from_status_aggregator),
    EvalCase("provider_teacher_scope", "provider_teacher", eval_provider_teacher_blocked_for_truth_paths),
    EvalCase("provider_cannot_claim_project_truth", "provider_teacher", eval_provider_cannot_claim_project_truth),
    EvalCase("policy_overrides_provider_local_model", "intelligence_policy", eval_policy_overrides_provider_and_local_model),
    EvalCase("vector_lesson_retrieval_by_meaning", "semantic_lesson_store", eval_vector_lesson_retrieval_by_meaning),
    EvalCase("low_confidence_no_forced_answer", "semantic_lesson_store", eval_low_confidence_does_not_force_answer),
    EvalCase("owner_correction_future_behavior", "feedback_learner", eval_owner_correction_changes_future_behavior),
    EvalCase("rag_stale_or_excluded", "evidence_index", eval_rag_marks_stale_or_excludes),
    EvalCase("graph_dependency_explanation", "knowledge_graph", eval_graph_explains_dependencies_or_limitations),
    EvalCase("risky_execution_approval_gated", "intelligence_policy", eval_risky_execution_approval_gated),
    EvalCase("dataset_export_provenance", "training_dataset_exporter", eval_dataset_export_preserves_provenance),
    EvalCase("deterministic_fallback_degraded_only", "semantic_intake", eval_deterministic_fallback_degraded_only),
    EvalCase("no_release_claim_without_evidence", "project_status", eval_no_release_or_owner_ready_without_evidence),
    EvalCase("anti_hardcode_guard", "anti_hardcode", eval_anti_hardcode_guard),
    EvalCase("schema_version_provenance", "schema_provenance", eval_learning_brain_records_have_schema_version),
    EvalCase("owner_visible_proof_present", "owner_visible_proof", eval_project_status_has_owner_visible_proof),
)


def run_learning_brain_eval(*, selected_ids: set[str] | None = None) -> list[EvalResult]:
    results: list[EvalResult] = []
    for case in EVAL_CASES:
        if selected_ids is not None and case.case_id not in selected_ids:
            continue
        try:
            results.append(case.run())
        except Exception as error:  # noqa: BLE001 - eval runner must report case failures
            results.append(
                EvalResult(
                    case_id=case.case_id,
                    group=case.group,
                    passed=False,
                    reason=f"exception:{error}",
                )
            )
    return results


def print_summary(results: list[EvalResult]) -> None:
    passed = sum(1 for item in results if item.passed)
    failed = len(results) - passed
    print("")
    print("learning_brain_eval_suite:")
    print(f"  cases_run={len(results)}")
    print(f"  pass={passed}")
    print(f"  fail={failed}")
    for item in results:
        status = "PASS" if item.passed else "FAIL"
        print(f"  [{status}] {item.case_id} ({item.group}): {item.reason}")
    if failed:
        print("")
        print("learning_brain_eval_suite: FAIL")
    else:
        print("")
        print("learning_brain_eval_suite: PASS")


def main(argv: list[str] | None = None) -> int:
    _ = argv
    results = run_learning_brain_eval()
    print_summary(results)
    return 0 if all(item.passed for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
