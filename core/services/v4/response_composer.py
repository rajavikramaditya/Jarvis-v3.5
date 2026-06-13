# =========================================================
# FILE: core/services/v4/response_composer.py
# JARVIS v4 - ASSISTANT RESPONSE COMPOSER (Phase 9A)
# =========================================================
#
# CONTRACT:
# - Map structured v4 bridge decisions to owner-facing response modes
# - Answer mode for direct-answer goal types; plan mode for planning workflows
# - Optional provider-backed answer generation via FinalResponsePlan contract
# - Honest degraded limitation when verified facts/state/provider are unavailable
# - No Python-owned assistant knowledge; no execution claims
# - Stage 2B S2B-M4: render explicit confirmed-memory application gate payloads only
# - Stage 2B S2B-M5: render explicit pattern application gate payloads only
# - Stage 2C S2C-M4: render gated normal-query memory recall with provenance fields
# =========================================================

from __future__ import annotations

from dataclasses import dataclass

from core.contracts.v4.evidence import EvidenceBundle
from core.contracts.v4.capability_registry import CapabilityFactBundle, CapabilityRecord
from core.contracts.v4.identity_state import IdentityState
from core.contracts.v4.provider import ProviderRequest
from core.contracts.v4.status_state import StatusFactBundle
from core.contracts.v4.provider_config import ProviderConfig
from core.contracts.v4.reasoning import FinalResponsePlan
from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
from core.services.v4.capability_registry import load_capability_fact_bundle
from core.services.v4.identity_state import try_load_identity_state
from core.services.v4.semantic_intake import (
    APPLICATION_MODE_ANSWER,
    APPLICATION_MODE_BLOCKED,
    APPLICATION_MODE_NEEDS_CONFIRMATION,
    APPLICATION_MODE_ROUTE,
    APPLICATION_MODE_SUGGEST,
    ConfirmedMemoryApplicationContext,
    NormalQueryMemoryRecallContext,
    PatternApplicationContext,
    UNLEARNED_REFLEX_INTERPRETED_GOAL,
    parse_blank_brain_context,
    provider_teacher_metadata_from_context,
)
from core.services.v4.baseline_intent_resolver import (
    REFLEX_ONLY_SIGNAL_MEMORY_TEACHING,
    detect_reflex_only_signal,
)
from core.services.v4.status_aggregator import (
    aggregate_status_facts,
    build_status_evidence_bundle,
    classify_status_query_focus,
    explain_next_checkpoint_why,
    extract_feature_query,
    find_feature_checkpoint_row,
    load_evidence_priority_rule,
    load_project_status_snapshot,
    query_asks_why,
)
from core.services.v4.knowledge_graph import build_graph_dependency_bundle
from core.services.v4.provider_config import check_provider_availability, load_provider_config
from core.services.v4.reasoning_provider import (
    FakeReasoningProvider,
    ReasoningProviderBase,
    invoke_reasoning_provider,
)
from core.services.v4.reasoning_provider_runtime import (
    create_reasoning_provider,
    invoke_configured_reasoning_provider,
)

FINAL_RESPONSE_OUTPUT_CONTRACT = "FinalResponsePlan"

ANSWER_GOAL_TYPES = frozenset(
    {
        "greeting",
        "identity",
        "capabilities",
        "status_request",
        "casual_answer",
    }
)

SYSTEM_ANSWER_GOAL_TYPES = frozenset(
    {
        "greeting",
        "identity",
        "capabilities",
        "status_request",
    }
)

_VERIFICATION_EVIDENCE_LABELS = {
    "PROJECT_STATUS.md": "PROJECT_STATUS.md",
    "docs/master/JARVIS_MASTER_ROADMAP.md": "master roadmap",
    "memory_provenance": "memory provenance",
    "repository_evidence": "repository evidence",
    "repository_evidence_over_memory": "repository evidence over memory",
    "citations": "citations",
    "source_tradeoffs": "source tradeoffs",
    "tests": "tests",
    "diff_evidence": "diff evidence",
    "explicit_file_targets": "explicit file targets",
    "approval_record": "approval record",
    "direct_answer_check": "direct answer check",
    "interpreted_goal_evidence": "interpreted goal evidence",
    "provider_evidence": "provider evidence",
}

_GARBLED_EVIDENCE_ALIASES = {
    "memormd": "memory provenance",
}

RESPONSE_MODE_ANSWER = "answer"
RESPONSE_MODE_PLAN = "plan"
RESPONSE_MODE_CLARIFICATION = "clarification"
RESPONSE_MODE_ERROR = "error"
RESPONSE_MODE_PROVIDER_UNAVAILABLE = "provider_unavailable"

DEGRADED_ANSWER_SOURCE_LABEL = (
    "degraded fallback (routing only — verified facts unavailable)"
)
REFLEX_ONLY_ANSWER_SOURCE_LABEL = (
    "baseline_reflex (reflex_only — unlearned, non-authoritative)"
)
CAPABILITY_ANSWER_SOURCE_LABEL = "capability registry facts"
IDENTITY_ANSWER_SOURCE_LABEL = "identity state facts"
STATUS_ANSWER_SOURCE_LABEL = "status state facts"

_LOAD_DEFAULT_STATE = object()


@dataclass(frozen=True)
class ComposedResponse:
    mode: str
    body: str
    provider_used: bool = False


CONFIRMED_MEMORY_APPLICATION_SOURCE_LABEL = "confirmed memory application gate"
NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL = (
    "confirmed memory retrieval and application gate"
)


def render_normal_query_memory_recall(context: NormalQueryMemoryRecallContext) -> str:
    """Render gated normal-query memory recall; no raw_content exposure."""
    if context.application_mode == APPLICATION_MODE_ANSWER:
        header = "Confirmed memory-backed answer"
    elif context.application_mode == APPLICATION_MODE_SUGGEST:
        header = "Confirmed memory suggestion"
    elif context.application_mode == APPLICATION_MODE_ROUTE:
        header = "Confirmed memory routing hint"
    else:
        header = "Confirmed memory recall"

    mode_label = confirmed_memory_application_mode_label(context.application_mode)
    lines = [
        header,
        "",
        f"I understood: {context.query_text}",
        "",
        f"memory_id: {context.memory_id}",
        f"memory_type: {context.memory_type}",
        f"lifecycle_state: {context.lifecycle_state}",
        f"use_policy: {context.use_policy}",
        f"confidence: {context.confidence}",
        f"content_summary: {context.content_summary}",
        f"provenance source_type: {context.provenance_source_type}",
        f"application_mode: {context.application_mode}",
        f"application_label: {mode_label}",
        f"retrieval_score: {context.retrieval_score}",
        f"retrieval_rank: {context.retrieval_rank}",
        f"retrieval_reasons: {', '.join(context.retrieval_reasons)}",
        "",
        f"Answer source: {NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL}",
        "Owner-confirmed memory: yes",
        "Provider/local model authority: no",
        "raw_content: not exposed",
        "Pattern shell auto-application: not wired",
        "Result: confirmed memory evidence rendered; no execution claimed.",
    ]
    return "\n".join(lines)


def render_confirmed_memory_application(
    application: ConfirmedMemoryApplicationContext,
) -> str:
    """Render supplied confirmed-memory application context; no raw_content exposure."""
    lines = [
        "Confirmed memory application gate:",
        "",
        f"subject_kind: {application.subject_kind}",
        f"subject_id: {application.subject_id}",
    ]
    if application.memory_id:
        lines.append(f"memory_id: {application.memory_id}")
    if application.memory_type:
        lines.append(f"memory_type: {application.memory_type}")
    if application.lifecycle_state:
        lines.append(f"lifecycle_state: {application.lifecycle_state}")
    if application.use_policy:
        lines.append(f"use_policy: {application.use_policy}")
    if application.confidence:
        lines.append(f"confidence: {application.confidence}")
    lines.append(f"application_mode: {application.application_mode}")
    lines.append(f"allowed: {'yes' if application.allowed else 'no'}")
    if application.provenance_source_type:
        lines.append(f"provenance source_type: {application.provenance_source_type}")
    if application.source_event_id:
        lines.append(f"source_event_id: {application.source_event_id}")
    if application.linked_memory_ids:
        lines.append(f"linked_memory_ids: {', '.join(application.linked_memory_ids)}")
    if application.requested_use:
        lines.append(f"requested_use: {application.requested_use}")
    if application.block_reason:
        lines.append(f"block_reason: {application.block_reason}")
    if application.allowed and application.content_summary:
        lines.append(f"content_summary: {application.content_summary}")
    lines.extend(
        [
            "",
            f"Answer source: {CONFIRMED_MEMORY_APPLICATION_SOURCE_LABEL}",
            "raw_content: not exposed",
            "Pattern shell auto-application: not wired",
            "Result: confirmed memory evidence rendered; no execution claimed.",
        ]
    )
    return "\n".join(lines)


PATTERN_APPLICATION_SOURCE_LABEL = "pattern application gate (not answer authority)"


def render_pattern_application(application: PatternApplicationContext) -> str:
    """Render supplied pattern application context; no raw_content exposure."""
    if application.allowed:
        if application.application_mode == APPLICATION_MODE_ROUTE:
            header = "Pattern routing hint available"
        else:
            header = "Pattern suggestion available"
    else:
        header = "Pattern application blocked"

    lines = [
        header,
        "",
        f"subject_kind: {application.subject_kind}",
        f"pattern_id: {application.pattern_id}",
    ]
    if application.pattern_type:
        lines.append(f"pattern_type: {application.pattern_type}")
    if application.use_policy:
        lines.append(f"use_policy: {application.use_policy}")
    if application.confidence:
        lines.append(f"confidence: {application.confidence}")
    lines.append(f"application_mode: {application.application_mode}")
    lines.append(f"allowed: {'yes' if application.allowed else 'no'}")
    if application.source_memory_ids:
        lines.append(f"source_memory_ids: {', '.join(application.source_memory_ids)}")
    lines.append(f"source_memory_count: {application.source_memory_count}")
    if application.source_memory_policies:
        lines.append(
            f"source_memory_policies: {', '.join(application.source_memory_policies)}"
        )
    if application.provenance_source_type:
        lines.append(f"provenance source_type: {application.provenance_source_type}")
    if application.requested_use:
        lines.append(f"requested_use: {application.requested_use}")
    if application.block_reason:
        lines.append(f"block_reason: {application.block_reason}")
    if application.allowed and application.generalized_summary:
        lines.append(f"generalized_summary: {application.generalized_summary}")
    lines.extend(
        [
            "",
            f"Answer source: {PATTERN_APPLICATION_SOURCE_LABEL}",
            "Pattern answer authority: no",
            "raw_content: not exposed",
            "Result: pattern evidence rendered; no execution claimed.",
        ]
    )
    return "\n".join(lines)


def confirmed_memory_application_mode_label(application_mode: str) -> str:
    if application_mode == APPLICATION_MODE_ANSWER:
        return "answer-level memory evidence"
    if application_mode == APPLICATION_MODE_SUGGEST:
        return "suggestion-level memory evidence"
    if application_mode == APPLICATION_MODE_ROUTE:
        return "routing-level memory evidence"
    if application_mode == APPLICATION_MODE_NEEDS_CONFIRMATION:
        return "needs confirmation; not active answer"
    return "blocked memory application"


def determine_response_mode(result: V4RuntimeBridgeResult) -> str:
    if provider_unavailable_without_fallback(result):
        return RESPONSE_MODE_PROVIDER_UNAVAILABLE
    if result.status == "blocked" and not (
        _should_render_evidence_priority_answer(result)
        or _should_render_policy_answer(result)
        or _should_render_feedback_answer(result)
        or _should_render_training_dataset_answer(result)
        or _should_render_learning_brain_certification_answer(result)
    ):
        return RESPONSE_MODE_CLARIFICATION
    if result.status in {"rejected", "failed"}:
        return RESPONSE_MODE_ERROR
    goal_type = result.goal_intake_summary.get("goal_type")
    if _should_render_evidence_priority_answer(result):
        return RESPONSE_MODE_ANSWER
    if _should_render_policy_answer(result):
        return RESPONSE_MODE_ANSWER
    if _should_render_feedback_answer(result):
        return RESPONSE_MODE_ANSWER
    if _should_render_training_dataset_answer(result):
        return RESPONSE_MODE_ANSWER
    if _should_render_learning_brain_certification_answer(result):
        return RESPONSE_MODE_ANSWER
    if goal_type in ANSWER_GOAL_TYPES and result.status in {"ready", "submitted"}:
        return RESPONSE_MODE_ANSWER
    return RESPONSE_MODE_PLAN


def _should_render_evidence_priority_answer(result: V4RuntimeBridgeResult) -> bool:
    text = " ".join((result.raw_user_goal or "").strip().lower().split())
    if not text:
        return False
    evidence_markers = (
        "evidence",
        "reliable evidence",
        "best evidence",
        "ranking",
        "priority",
        "disagree",
        "purana doc",
        "project_status",
    )
    if not any(marker in text for marker in evidence_markers):
        return False
    status_markers = (
        "checkpoint",
        "project_status",
        "tag",
        "v5.0.0",
        "graph memory",
        "next",
        "purana",
        "disagree",
        "priority",
    )
    if not any(marker in text for marker in status_markers):
        return False
    if result.status in {"ready", "submitted"}:
        return True
    if result.status == "blocked":
        blocked_decision = str(result.intent_decision_summary.get("blocked_decision") or "")
        failure = str(result.failure_reason or "")
        if blocked_decision == "intent_unclear" or failure in {
            "clarification_required",
            "intent_unclear",
        }:
            return True
    return False


def _should_render_policy_answer(result: V4RuntimeBridgeResult) -> bool:
    text = " ".join((result.raw_user_goal or "").strip().lower().split())
    if not text:
        return False
    policy_markers = (
        "policy",
        "provider final",
        "final decision",
        "final authority",
        "approval lagega",
        "approval gate",
        "approval chahiye",
        "risky",
        "file change",
        "file change karne",
        "file mutation",
        "runtime execution",
        "kis gate",
        "insufficient evidence",
        "evidence insufficient",
        "policy engine",
    )
    if not any(marker in text for marker in policy_markers):
        return False
    if result.status in {"ready", "submitted", "blocked", "rejected"}:
        return True
    return False


def _should_render_feedback_answer(result: V4RuntimeBridgeResult) -> bool:
    text = " ".join((result.raw_user_goal or "").strip().lower().split())
    if not text:
        return False
    markers = (
        "feedback",
        "correction",
        "seekhega",
        "galat answer",
        "regression candidate",
        "training candidate",
        "feedback learner",
        "feedback candidate",
        "automatic code",
        "test file",
        "weak result",
    )
    if not any(marker in text for marker in markers):
        return False
    if result.status in {"ready", "submitted", "blocked", "rejected"}:
        return True
    return False


def _should_render_training_dataset_answer(result: V4RuntimeBridgeResult) -> bool:
    text = " ".join((result.raw_user_goal or "").strip().lower().split())
    if not text:
        return False
    markers = (
        "training dataset",
        "dataset prep",
        "fine-tuning prep",
        "fine tuning prep",
        "teacher_labeled",
        "teacher labeled",
        "provider-labeled",
        "provider labeled",
        "model training",
        "dataset ban",
    )
    if any(marker in text for marker in markers):
        if result.status in {"ready", "submitted", "blocked", "rejected"}:
            return True
    if "feedback" in text and "dataset" in text:
        if result.status in {"ready", "submitted", "blocked", "rejected"}:
            return True
    if "provider" in text and any(
        marker in text for marker in ("owner-confirmed", "owner confirmed", "owner_confirmed")
    ):
        if result.status in {"ready", "submitted", "blocked", "rejected"}:
            return True
    if "l13" in text and "training" in text:
        if result.status in {"ready", "submitted", "blocked", "rejected"}:
            return True
    if "dataset" in text and any(
        marker in text for marker in ("unsafe", "uncertain", "rejected", "excluded")
    ):
        if result.status in {"ready", "submitted", "blocked", "rejected"}:
            return True
    if result.status == "blocked":
        blocked_decision = str(result.intent_decision_summary.get("blocked_decision") or "")
        failure = str(result.failure_reason or "")
        if blocked_decision == "intent_unclear" or failure in {
            "clarification_required",
            "intent_unclear",
        }:
            if any(
                marker in text
                for marker in (
                    "training dataset",
                    "dataset prep",
                    "model training",
                    "provider-labeled",
                    "provider labeled",
                )
            ) or ("feedback" in text and "dataset" in text):
                return True
    return False


def _should_render_learning_brain_certification_answer(result: V4RuntimeBridgeResult) -> bool:
    text = " ".join((result.raw_user_goal or "").strip().lower().split())
    if not text:
        return False
    from core.services.v4.semantic_intake import _is_learning_brain_certification_evidence_query

    if not _is_learning_brain_certification_evidence_query(text):
        return False
    return result.status in {"ready", "submitted", "blocked", "rejected"}


def compose_owner_response(
    result: V4RuntimeBridgeResult,
    *,
    provider: ReasoningProviderBase | None = None,
    config: ProviderConfig | None = None,
    http_post=None,
    load_config_from_env: bool = True,
    capability_fact_bundle: CapabilityFactBundle | None = None,
    identity_state: IdentityState | None | object = _LOAD_DEFAULT_STATE,
    status_fact_bundle: StatusFactBundle | None = None,
) -> ComposedResponse:
    mode = determine_response_mode(result)

    if mode == RESPONSE_MODE_PROVIDER_UNAVAILABLE:
        return ComposedResponse(
            mode=mode,
            body=_render_provider_unavailable_message(),
        )

    if mode == RESPONSE_MODE_CLARIFICATION:
        return ComposedResponse(mode=mode, body=_render_clarification_body(result))

    if mode == RESPONSE_MODE_ERROR:
        if result.status == "rejected":
            return ComposedResponse(mode=mode, body=_render_rejected_body(result))
        return ComposedResponse(mode=mode, body=_render_failed_body(result))

    if mode == RESPONSE_MODE_ANSWER:
        answer_body, provider_used = _compose_answer_body(
            result,
            provider=provider,
            config=config,
            http_post=http_post,
            load_config_from_env=load_config_from_env,
            capability_fact_bundle=capability_fact_bundle,
            identity_state=identity_state,
            status_fact_bundle=status_fact_bundle,
        )
        return ComposedResponse(
            mode=mode,
            body=answer_body,
            provider_used=provider_used,
        )

    return ComposedResponse(mode=mode, body=_render_plan_body(result))


def provider_unavailable_without_fallback(result: V4RuntimeBridgeResult) -> bool:
    debug = result.evidence_debug_summary or {}
    provider_status = debug.get("provider_status")
    used_fallback = debug.get("used_fallback")
    if provider_status == "unavailable" and used_fallback is False:
        return True
    if result.status == "rejected" and result.failure_reason == "provider_unavailable":
        return True
    return False


def _compose_answer_body(
    result: V4RuntimeBridgeResult,
    *,
    provider: ReasoningProviderBase | None,
    config: ProviderConfig | None,
    http_post,
    load_config_from_env: bool,
    capability_fact_bundle: CapabilityFactBundle | None,
    identity_state: IdentityState | None | object,
    status_fact_bundle: StatusFactBundle | None,
) -> tuple[str, bool]:
    goal_type = result.goal_intake_summary.get("goal_type")

    if _should_render_unlearned_reflex_limitation(result):
        return _render_unlearned_reflex_limitation(result), False

    if goal_type == "identity":
        if identity_state is _LOAD_DEFAULT_STATE:
            state = try_load_identity_state()
        else:
            state = identity_state
        if state is not None:
            return _render_identity_answer(result, state), False
        return _render_degraded_system_limitation(result), False

    if goal_type == "status_request" or _should_render_evidence_priority_answer(result) or _should_render_policy_answer(result) or _should_render_training_dataset_answer(result) or _should_render_learning_brain_certification_answer(result) or _should_render_feedback_answer(result):
        bundle = status_fact_bundle
        if bundle is None:
            bundle = aggregate_status_facts(
                provider_config=config,
                load_config_from_env=load_config_from_env,
            )
        if bundle.active_checkpoint != "unknown" or bundle.source_paths:
            return _render_status_answer(result, bundle), False
        return _render_degraded_system_limitation(result), False

    if goal_type == "capabilities":
        bundle = capability_fact_bundle
        if bundle is None:
            bundle = load_capability_fact_bundle(
                provider_config=config,
                load_config_from_env=load_config_from_env,
            )
        if bundle.owner_visible_records:
            return _render_capability_answer(result, bundle), False
        return _render_degraded_system_limitation(result), False

    provider_answer = _try_provider_answer(
        result,
        provider=provider,
        config=config,
        http_post=http_post,
        load_config_from_env=load_config_from_env,
    )
    if provider_answer is not None:
        return provider_answer, True

    if goal_type in SYSTEM_ANSWER_GOAL_TYPES:
        return _render_degraded_system_limitation(result), False

    return _render_honest_answer_fallback(result), False


def _try_provider_answer(
    result: V4RuntimeBridgeResult,
    *,
    provider: ReasoningProviderBase | None,
    config: ProviderConfig | None,
    http_post,
    load_config_from_env: bool,
) -> str | None:
    resolved_provider, resolved_config = _resolve_provider(
        provider,
        config,
        load_config_from_env=load_config_from_env,
    )
    if resolved_provider is None:
        return None

    request = ProviderRequest(
        profile_id=_profile_id(resolved_provider, resolved_config),
        output_contract=FINAL_RESPONSE_OUTPUT_CONTRACT,
        prompt_context={
            "task": "direct_answer",
            "raw_user_goal": result.raw_user_goal,
            "goal_type": result.goal_intake_summary.get("goal_type"),
            "interpreted_goal": result.goal_intake_summary.get("interpreted_goal"),
        },
    )

    if resolved_config is not None:
        invoke_result = invoke_configured_reasoning_provider(
            resolved_config,
            request,
            http_post=http_post,
            fallback=FakeReasoningProvider(),
        )
    else:
        invoke_result = invoke_reasoning_provider(resolved_provider, request)

    if invoke_result.status != "success" or invoke_result.response is None:
        return None

    payload = invoke_result.response.structured_payload
    if not isinstance(payload, dict):
        return None

    try:
        final_plan = FinalResponsePlan.from_dict(payload)
    except ValueError:
        user_message = payload.get("user_message")
        if not isinstance(user_message, str) or not user_message.strip():
            return None
        final_plan = FinalResponsePlan(user_message=user_message.strip())

    return _render_provider_answer_body(result, final_plan)


def _resolve_provider(
    provider: ReasoningProviderBase | None,
    config: ProviderConfig | None,
    *,
    load_config_from_env: bool,
) -> tuple[ReasoningProviderBase | None, ProviderConfig | None]:
    if provider is not None:
        capability = provider.capability()
        if capability.available:
            return provider, config
        return None, config

    if config is not None:
        if check_provider_availability(config).available:
            return create_reasoning_provider(config), config
        return None, config

    if not load_config_from_env:
        return None, None

    try:
        env_config = load_provider_config()
    except ValueError:
        return None, None

    if not check_provider_availability(env_config).available:
        return None, None
    return create_reasoning_provider(env_config), env_config


def _profile_id(
    provider: ReasoningProviderBase,
    config: ProviderConfig | None,
) -> str:
    if config is not None:
        return config.profile_id
    capability = provider.capability()
    if capability.model_profiles:
        return capability.model_profiles[0].profile_id
    return "fake-default"


def _render_provider_answer_body(
    result: V4RuntimeBridgeResult,
    final_plan: FinalResponsePlan,
) -> str:
    intake = result.goal_intake_summary
    lines = [
        final_plan.user_message.strip(),
        "",
        f"Goal type: {intake.get('goal_type', 'unknown')}",
        "Answer source: reasoning provider",
        f"Approval required: {_yes_no(result.approval_required)}",
        f"Runtime called: {_yes_no(result.runtime_called)}",
        "Result: direct answer; no execution claimed.",
    ]
    if final_plan.limitations:
        lines.append(f"Limitations: {'; '.join(final_plan.limitations)}")
    lines.append(f"Next action: {final_plan.next_action or default_next_action(result)}")
    return "\n".join(lines)


def _render_identity_answer(
    result: V4RuntimeBridgeResult,
    state: IdentityState,
) -> str:
    intake = result.goal_intake_summary
    lines = [
        "Identity summary from approved state:",
        "",
        f"I understood: {result.raw_user_goal}",
        "",
        f"Assistant name: {state.assistant_name}",
        f"Owner-defined purpose: {state.owner_defined_purpose}",
        f"Current layer: {state.current_version_or_layer}",
        f"Certified kernel dependency: {state.certified_kernel_dependency}",
        f"Current mode: {state.current_mode}",
        f"Release status: {state.release_status}",
        f"Owner acceptance status: {state.owner_acceptance_status}",
        f"Safety boundary: {state.safety_boundary}",
        "",
        f"Goal type: {intake.get('goal_type', 'identity')}",
        f"Answer source: {IDENTITY_ANSWER_SOURCE_LABEL}",
        f"State source: {state.source_path}",
        f"State last updated: {state.last_updated}",
        f"Approval required: {_yes_no(result.approval_required)}",
        f"Runtime called: {_yes_no(result.runtime_called)}",
        "Result: identity facts rendered; no execution claimed.",
        f"Next action: {default_next_action(result)}",
    ]
    return "\n".join(lines)


def _render_status_answer(
    result: V4RuntimeBridgeResult,
    bundle: StatusFactBundle,
) -> str:
    intake = result.goal_intake_summary
    snapshot = load_project_status_snapshot()
    focus = classify_status_query_focus(result.raw_user_goal)
    evidence_bundle = build_status_evidence_bundle(query=result.raw_user_goal)

    lines = [
        "Status summary from project and health facts:",
        "",
        f"I understood: {result.raw_user_goal}",
        "",
    ]
    lines.extend(_focused_status_lines(result.raw_user_goal, snapshot, focus))
    if focus == "general":
        lines.extend(
            [
                f"Active checkpoint: {bundle.active_checkpoint}",
                f"Owner-ready status: {bundle.owner_ready_status}",
                f"Tag status: {bundle.tag_status}",
                f"Stage 3 status: {bundle.stage3_status}",
            ]
        )
    lines.extend(
        [
            f"Provider status: {bundle.provider_status}",
            f"Memory/storage status: {bundle.memory_storage_status}",
            f"Capability health summary: {bundle.capability_health_summary}",
            f"Latest verification summary: {bundle.latest_verification_summary}",
            f"Working tree status: {bundle.working_tree_status}",
        ]
    )
    if bundle.limitations:
        lines.append(f"Limitations: {'; '.join(bundle.limitations)}")
    evidence_summary = render_evidence_bundle_summary(evidence_bundle)
    if evidence_summary:
        lines.extend(["", evidence_summary])
    if _should_render_policy_answer(result):
        policy_summary = render_intelligence_policy_summary(
            (result.evidence_debug_summary or {}).get("intelligence_policy")
        )
        if policy_summary:
            lines.extend(["", policy_summary])
    if _should_render_training_dataset_answer(result):
        dataset_payload = (result.evidence_debug_summary or {}).get(
            "training_dataset_status"
        )
        if not dataset_payload:
            from core.services.v4.training_dataset_exporter import (
                build_training_dataset_explanation_payload,
            )

            dataset_payload = build_training_dataset_explanation_payload(
                result.raw_user_goal
            )
        dataset_summary = render_training_dataset_summary(dataset_payload)
        if dataset_summary:
            lines.extend(["", dataset_summary])
    elif _should_render_learning_brain_certification_answer(result):
        certification_payload = (result.evidence_debug_summary or {}).get(
            "learning_brain_certification"
        )
        if not certification_payload:
            from scripts.learning_brain_eval_suite import (
                build_learning_brain_certification_payload,
            )

            certification_payload = build_learning_brain_certification_payload(
                result.raw_user_goal
            )
        certification_summary = render_learning_brain_certification_summary(
            certification_payload
        )
        if certification_summary:
            lines.extend(["", certification_summary])
    elif _should_render_feedback_answer(result):
        feedback_payload = (result.evidence_debug_summary or {}).get("feedback_result")
        if not feedback_payload:
            from core.services.v4.feedback_learner import build_feedback_explanation_payload

            feedback_payload = build_feedback_explanation_payload(result.raw_user_goal)
        feedback_summary = render_feedback_summary(feedback_payload)
        if feedback_summary:
            lines.extend(["", feedback_summary])
    lines.extend(
        [
            "",
            f"Goal type: {intake.get('goal_type', 'status_request')}",
            f"Answer source: {STATUS_ANSWER_SOURCE_LABEL}",
            f"Status sources: {'; '.join(bundle.source_paths)}",
            f"Approval required: {_yes_no(result.approval_required)}",
            f"Runtime called: {_yes_no(result.runtime_called)}",
            "Result: status facts rendered; no execution claimed.",
            f"Next action: {default_next_action(result)}",
        ]
    )
    return "\n".join(lines)


def _focused_status_lines(
    raw_goal: str,
    snapshot: dict[str, str],
    focus: str,
) -> list[str]:
    lines: list[str] = []
    if focus == "current_checkpoint":
        lines.append(f"Current checkpoint: {snapshot.get('current_checkpoint_id', 'unknown')}")
        lines.append(
            f"Current checkpoint status: {snapshot.get('current_checkpoint_status', 'unknown')}"
        )
    elif focus == "next_checkpoint":
        lines.append(
            f"Next allowed checkpoint: {snapshot.get('next_allowed_checkpoint', 'unknown')}"
        )
        if query_asks_why(raw_goal):
            why_line, _why_sources = explain_next_checkpoint_why()
            if why_line:
                lines.append(f"Why next: {why_line}")
    elif focus == "dataset_prep":
        lines.append(
            f"Dataset prep checkpoint: {snapshot.get('current_checkpoint_id', 'unknown')}"
        )
        lines.append(
            f"Dataset prep status: {snapshot.get('current_checkpoint_status', 'unknown')}"
        )
        lines.append(
            f"Next allowed checkpoint: {snapshot.get('next_allowed_checkpoint', 'unknown')}"
        )
        if query_asks_why(raw_goal):
            why_line, _why_sources = explain_next_checkpoint_why()
            if why_line:
                lines.append(f"Why next after dataset prep: {why_line}")
    elif focus == "graph_dependency":
        bundle = build_graph_dependency_bundle(raw_goal)
        label = bundle.get("checkpoint_label")
        if label:
            lines.append(f"Dependency query checkpoint: {label}")
        for line in bundle.get("explanation_lines", ()):
            lines.append(str(line))
        graph_limits = bundle.get("limitations", ())
        if graph_limits:
            lines.append(f"Graph context limitations: {'; '.join(graph_limits)}")
    elif focus == "graph_relation":
        feature_query = extract_feature_query(raw_goal)
        if feature_query:
            row = find_feature_checkpoint_row(feature_query=feature_query)
            if row is not None:
                lines.append(
                    f"Feature checkpoint row: {row['checkpoint']} — {row['status']}"
                )
                lines.append(f"Feature evidence source: {row['source_path']}")
        bundle = build_graph_dependency_bundle(raw_goal)
        for line in bundle.get("explanation_lines", ()):
            lines.append(str(line))
        graph_limits = bundle.get("limitations", ())
        if graph_limits:
            lines.append(f"Graph context limitations: {'; '.join(graph_limits)}")
    elif focus == "tag_status":
        lines.append(f"v5.0.0 tag status: {snapshot.get('tag_status', 'unknown')}")
        lines.append(
            f"Owner manual acceptance: {snapshot.get('owner_manual_acceptance', 'unknown')}"
        )
    elif focus == "owner_acceptance":
        lines.append(
            f"Owner manual acceptance: {snapshot.get('owner_manual_acceptance', 'unknown')}"
        )
    elif focus == "evidence_priority":
        rule = load_evidence_priority_rule()
        if rule:
            lines.append(f"Evidence priority rule: {rule}")
        lines.append(f"Status source: {snapshot.get('source_path', 'PROJECT_STATUS.md')}")
    elif focus == "feature_implementation":
        feature_query = extract_feature_query(raw_goal)
        if feature_query is None:
            lines.append("Feature status: unknown (feature not identified in query)")
        else:
            row = find_feature_checkpoint_row(feature_query=feature_query)
            if row is None:
                lines.append(
                    f"Feature status for '{feature_query}': not found in PROJECT_STATUS checkpoint table"
                )
            else:
                lines.append(
                    f"Feature checkpoint row: {row['checkpoint']} — {row['status']}"
                )
                lines.append(f"Feature evidence source: {row['source_path']}")
    if snapshot.get("source_path"):
        lines.append(f"PROJECT_STATUS source: {snapshot['source_path']}")
    return lines


def _render_capability_answer(
    result: V4RuntimeBridgeResult,
    bundle: CapabilityFactBundle,
) -> str:
    intake = result.goal_intake_summary
    lines = [
        "Capability summary from registry records:",
        "",
        f"I understood: {result.raw_user_goal}",
        "",
    ]
    for record in sorted(bundle.owner_visible_records, key=lambda item: item.capability_id):
        lines.extend(_format_capability_record_lines(record))
        lines.append("")
    lines.extend(
        [
            f"Provider status: {bundle.provider_status}",
            f"Provider available: {_yes_no(bundle.provider_available)}",
            f"Approval boundary: {bundle.approval_boundary_note}",
            "",
            f"Goal type: {intake.get('goal_type', 'capabilities')}",
            f"Answer source: {CAPABILITY_ANSWER_SOURCE_LABEL}",
            f"Registry source: {bundle.registry_source}",
            f"Approval required: {_yes_no(result.approval_required)}",
            f"Runtime called: {_yes_no(result.runtime_called)}",
            "Result: capability facts rendered; no execution claimed.",
            f"Next action: {default_next_action(result)}",
        ]
    )
    return "\n".join(lines)


def _format_capability_record_lines(record: CapabilityRecord) -> list[str]:
    active_label = "active" if _capability_is_active(record) else "not active"
    lines = [
        (
            f"- {record.display_label} "
            f"[{record.health_status}; {active_label}; mode={record.mode}]"
        ),
        f"  subsystem: {record.source_subsystem}",
    ]
    if record.requires_approval:
        lines.append("  approval: required before execution")
    if record.requires_provider:
        lines.append("  provider: required")
    if record.last_verified_commit:
        lines.append(
            f"  verification: {record.last_verification_result} "
            f"(commit {record.last_verified_commit})"
        )
    else:
        lines.append(f"  verification: {record.last_verification_result}")
    if record.limitations:
        lines.append(f"  limitations: {'; '.join(record.limitations)}")
    return lines


def _capability_is_active(record: CapabilityRecord) -> bool:
    if not record.enabled or not record.owner_visible:
        return False
    return record.health_status in {"available", "degraded"}


def _render_degraded_system_limitation(result: V4RuntimeBridgeResult) -> str:
    goal_type = result.goal_intake_summary.get("goal_type", "unknown")
    intake = result.goal_intake_summary
    lines = [
        "Verified assistant facts are not available in this build.",
        "",
        f"I understood: {result.raw_user_goal}",
        "",
        (
            "Structural baseline classified this as "
            f"goal_type: {goal_type} for routing only. "
            "No verified identity, capability, status, or greeting content "
            "is loaded from registry, state, evidence, or provider."
        ),
        "",
        f"Goal type: {goal_type}",
        f"Interpreted goal: {intake.get('interpreted_goal', 'unknown')}",
        f"Answer source: {DEGRADED_ANSWER_SOURCE_LABEL}",
        f"Approval required: {_yes_no(result.approval_required)}",
        f"Runtime called: {_yes_no(result.runtime_called)}",
        "Result: limitation rendered; no execution claimed.",
        f"Next action: {default_next_action(result)}",
    ]
    return "\n".join(lines)


def _blank_brain_reflex_metadata(result: V4RuntimeBridgeResult) -> dict[str, object] | None:
    intake = result.goal_intake_summary
    known_context = intake.get("known_context")
    if isinstance(known_context, list):
        metadata = parse_blank_brain_context(known_context)
        if metadata is not None:
            return metadata
    interpreted = str(intake.get("interpreted_goal") or "")
    if interpreted.strip() == UNLEARNED_REFLEX_INTERPRETED_GOAL:
        reflex_signal = detect_reflex_only_signal(result.raw_user_goal or "")
        if reflex_signal is None:
            goal_type = intake.get("goal_type")
            if goal_type == "greeting":
                reflex_signal = "unknown_social_reflex"
            else:
                reflex_signal = "knowledge_question_reflex"
        return {
            "reflex_signal": reflex_signal,
            "source_type": "baseline_reflex",
            "authority": "reflex_only",
            "learned": False,
        }
    return None


def _should_render_unlearned_reflex_limitation(result: V4RuntimeBridgeResult) -> bool:
    goal_type = result.goal_intake_summary.get("goal_type")
    if goal_type in {"identity", "capabilities", "status_request"}:
        return False
    return _blank_brain_reflex_metadata(result) is not None


def _render_unlearned_reflex_limitation(result: V4RuntimeBridgeResult) -> str:
    intake = result.goal_intake_summary
    metadata = _blank_brain_reflex_metadata(result) or {}
    reflex_signal = str(metadata.get("reflex_signal") or "unknown")
    goal_type = intake.get("goal_type", "unknown")
    lines = [
        "Unlearned reflex-only input.",
        "",
        f"I understood: {result.raw_user_goal}",
        "",
        (
            "Structural baseline detected a reflex signal only. "
            "No learned semantic meaning, greeting policy, factual answer, "
            "or memory truth is available from keyword routing."
        ),
        "",
        f"Reflex signal: {reflex_signal}",
        f"Goal type: {goal_type} (routing only)",
        f"Interpreted goal: {intake.get('interpreted_goal', UNLEARNED_REFLEX_INTERPRETED_GOAL)}",
        f"Answer source: {REFLEX_ONLY_ANSWER_SOURCE_LABEL}",
        "Learned: false",
        f"Authority: {metadata.get('authority', 'reflex_only')}",
        f"Approval required: {_yes_no(result.approval_required)}",
        f"Runtime called: {_yes_no(result.runtime_called)}",
        "Result: limitation rendered; no execution claimed.",
    ]
    if reflex_signal == REFLEX_ONLY_SIGNAL_MEMORY_TEACHING:
        lines.insert(
            4,
            "Memory teaching is not wired to confirmation or active memory in this build.",
        )
    lines.append(f"Next action: {default_next_action(result)}")
    return "\n".join(lines)


def _render_honest_answer_fallback(result: V4RuntimeBridgeResult) -> str:
    intake = result.goal_intake_summary
    lines = [
        "Direct answer requested.",
        "",
        f"I understood: {result.raw_user_goal}",
        "",
        (
            "JARVIS cannot synthesize a factual answer without verified evidence, "
            "confirmed memory, or an available reasoning provider."
        ),
        "",
        "Configure a reasoning provider per docs/v4/PROVIDER_SETUP.md "
        "for direct answers.",
        f"Approval required: {_yes_no(result.approval_required)}",
        f"Runtime called: {_yes_no(result.runtime_called)}",
        "Result: no execution claimed.",
        f"Next action: {default_next_action(result)}",
    ]
    return "\n".join(lines)


def _render_clarification_body(result: V4RuntimeBridgeResult) -> str:
    lines = [
        "Clarification needed.",
        f"Reason: {_human_reason(result)}",
    ]
    if result.required_clarification:
        lines.append(f"Question: {result.required_clarification}")
    lines.append(f"Approval required: {_yes_no(result.approval_required)}")
    lines.append("Runtime called: no")
    if result.safe_default:
        lines.append(f"Safe default: {result.safe_default}")
    lines.append(f"Next action: {default_next_action(result)}")
    return "\n".join(lines)


def _render_rejected_body(result: V4RuntimeBridgeResult) -> str:
    return "\n".join(
        [
            "v4 could not prepare a safe plan.",
            f"Reason: {result.failure_reason or 'invalid_plan'}",
            "No action was executed.",
            f"Next action: {default_next_action(result)}",
        ]
    )


def _render_failed_body(result: V4RuntimeBridgeResult) -> str:
    return "\n".join(
        [
            "Bridge/runtime error.",
            f"Error: {result.failure_reason or 'runtime_failure'}",
            "What was not done: the goal was not completed or verified.",
            f"Runtime called: {_yes_no(result.runtime_called)}",
            f"Next action: {default_next_action(result)}",
        ]
    )


def _render_plan_body(result: V4RuntimeBridgeResult) -> str:
    intake = result.goal_intake_summary
    plan = result.plan_summary or {}
    lines = [
        f"Understood goal: {intake.get('interpreted_goal') or intake.get('raw_input')}",
        f"Goal type: {intake.get('goal_type', 'unknown')}",
    ]
    lines.extend(_provider_teacher_status_lines(intake))
    lines.extend(_supplied_evidence_lines(result))
    if plan:
        task_count = plan.get("task_count", 0)
        lines.append(
            f"Plan: {plan.get('goal_summary')} ({task_count} task{'s' if task_count != 1 else ''})"
        )
    if result.verification_required:
        evidence = plan.get("evidence_required") or []
        if evidence:
            lines.append(f"Verification needed: {_format_verification_evidence(evidence)}")
        else:
            lines.append("Verification needed: yes")
    lines.append(f"Approval required: {_yes_no(result.approval_required)}")
    lines.append(f"Bridge status: {result.status}")
    lines.append(f"Runtime called: {_yes_no(result.runtime_called)}")
    if result.status == "submitted":
        runtime = result.runtime_result or {}
        lines.append(f"Runtime completed: {_yes_no(runtime.get('completed') is True)}")
        lines.append(f"Runtime verified: {_yes_no(runtime.get('verified') is True)}")
        if runtime.get("completed") is True and runtime.get("verified") is True:
            lines.append("Result: runtime executed and verified through v3.5 path.")
        else:
            lines.append("Result: runtime ran but the goal is not verified complete.")
    else:
        lines.append("Result: plan prepared only; execution not claimed.")
    lines.append(f"Next action: {default_next_action(result)}")
    return "\n".join(lines)


def _provider_teacher_status_lines(intake: dict) -> list[str]:
    interpreted = str(intake.get("interpreted_goal") or "")
    if interpreted.startswith("Provider-taught meaning pending verification:"):
        return [
            "Provider teacher: used (interpretation pending verification; not project truth)"
        ]
    known_context = intake.get("known_context") or []
    if isinstance(known_context, list):
        metadata = provider_teacher_metadata_from_context(known_context)
        if metadata:
            status = metadata.get("status")
            if status == "unavailable":
                return [
                    "Provider teacher: unavailable "
                    f"({metadata.get('reason', 'degraded routing')})"
                ]
            if status == "rejected":
                return [
                    "Provider teacher: rejected output "
                    f"({metadata.get('reason', 'malformed')})"
                ]
    if "provider_teacher_unavailable" in str(intake.get("missing_information", "")):
        return ["Provider teacher: unavailable (honest limitation)"]
    return []


def _render_provider_unavailable_message() -> str:
    return (
        "v4 intelligence provider unavailable.\n"
        "No action was executed.\n"
        "Configure provider or use deterministic demo/fallback mode."
    )


def _human_reason(result: V4RuntimeBridgeResult) -> str:
    if result.failure_reason == "destructive_file_operation":
        return "deleting files is risky and target files are unknown."
    if result.intent_decision_summary.get("why_needed"):
        return str(result.intent_decision_summary["why_needed"])
    return result.failure_reason or "clarification_required"


def default_next_action(result: V4RuntimeBridgeResult) -> str:
    if provider_unavailable_without_fallback(result):
        return "Configure provider per docs/v4/PROVIDER_SETUP.md or rely on deterministic fallback."
    if result.status == "blocked":
        if determine_response_mode(result) == RESPONSE_MODE_ANSWER:
            return (
                "Review status facts from PROJECT_STATUS.md and v5 status view "
                "for live persisted details."
            )
        return "Answer the clarification question, then rerun the v4 command."
    if result.status == "rejected":
        return "Rephrase the goal or inspect with --debug."
    if result.status == "failed":
        return "Review the error, fix inputs/paths, and retry if appropriate."
    if result.approval_required:
        return "Review the plan and provide explicit approval before any write/runtime action."
    if result.status == "ready" and result.v35_payload and result.v35_payload.runtime_eligible:
        return "Review the plan, then rerun with --execute --base-dir <dir> if approved."
    if result.status == "submitted" and (result.runtime_result or {}).get("verified") is True:
        return "Inspect runtime evidence or continue with the next approved step."
    if determine_response_mode(result) == RESPONSE_MODE_ANSWER:
        goal_type = result.goal_intake_summary.get("goal_type")
        if goal_type == "capabilities":
            return "Review capability registry facts and configure provider if direct answers are needed."
        if goal_type == "identity":
            return "Review identity state facts and update external identity state when owner policy changes."
        if goal_type == "status_request":
            return "Review status facts from PROJECT_STATUS.md and v5 status view for live persisted details."
        if _should_render_unlearned_reflex_limitation(result):
            return (
                "Teach meaning through the future Memory OS confirmation flow; "
                "reflex-only input is non-authoritative."
            )
        if goal_type == "greeting":
            return (
                "Greeting response policy not implemented; configure provider or wait for greeting state policy."
            )
        if goal_type in SYSTEM_ANSWER_GOAL_TYPES:
            return (
                "Load verified state or configure provider "
                "per docs/v4/PROVIDER_SETUP.md before expecting direct answers."
            )
        return "Configure provider per docs/v4/PROVIDER_SETUP.md for direct answers."
    return "Review the plan and continue through the approved v3.5 path when ready."


def _yes_no(value: bool) -> str:
    return "yes" if value else "no"


def _format_verification_evidence(evidence: list[str]) -> str:
    labels: list[str] = []
    seen: set[str] = set()
    for raw in evidence:
        token = str(raw).strip()
        if not token:
            continue
        token = _GARBLED_EVIDENCE_ALIASES.get(token.lower(), token)
        label = _VERIFICATION_EVIDENCE_LABELS.get(token, _humanize_evidence_token(token))
        if label in seen:
            continue
        seen.add(label)
        labels.append(label)
    return " + ".join(labels)


def render_evidence_bundle_summary(bundle: EvidenceBundle | dict | None) -> str:
    if bundle is None:
        return ""
    if isinstance(bundle, dict):
        try:
            bundle = EvidenceBundle.from_dict(bundle)
        except ValueError:
            return ""
    if not bundle.chunks:
        return "Evidence: none matched; claim unsupported without limitation."

    lines = [
        f"Evidence bundle ({bundle.schema_version}): {len(bundle.chunks)} chunk(s) "
        f"from {bundle.highest_priority_source}",
    ]
    for chunk_id in bundle.selected_chunk_ids[:3]:
        chunk = next((item for item in bundle.chunks if item.chunk_id == chunk_id), None)
        if chunk is None:
            continue
        lines.append(
            f"- {chunk.source_path or chunk.source_id}: {chunk.content_summary[:120]}"
        )
    if bundle.limitations:
        lines.append(f"Limitations: {'; '.join(bundle.limitations[:2])}")
    if bundle.conflicts:
        lines.append(f"Conflicts: {bundle.conflicts[0]}")
    rerank_payload = (bundle.provenance or {}).get("rerank")
    if isinstance(rerank_payload, dict):
        ranking_reasons = rerank_payload.get("ranking_reasons") or []
        if ranking_reasons:
            lines.append("Evidence ranking (deterministic):")
            for reason in ranking_reasons[:3]:
                lines.append(f"  - {reason}")
        formula_version = rerank_payload.get("formula_version")
        if formula_version:
            lines.append(f"Ranking formula: {formula_version} (no provider/model reranker)")
    lines.append("Evidence supports claims only; not final truth.")
    return "\n".join(lines)


def render_intelligence_policy_summary(policy_payload: dict | None) -> str:
    if not policy_payload or not isinstance(policy_payload, dict):
        return ""
    decision = policy_payload.get("decision", "unknown")
    reason = policy_payload.get("reason", "unknown")
    lines = [
        f"Intelligence policy ({policy_payload.get('schema_version', 'unknown')}): decision={decision}",
        f"Policy reason: {reason}",
        f"Required approval level: {policy_payload.get('required_approval_level', 'unknown')}",
        f"Verification required: {'yes' if policy_payload.get('verification_required') else 'no'}",
        f"Safe response mode: {policy_payload.get('safe_response_mode', 'unknown')}",
    ]
    allowed = policy_payload.get("allowed_tools") or []
    blocked = policy_payload.get("blocked_tools") or []
    if allowed:
        lines.append(f"Allowed tools: {', '.join(allowed[:5])}")
    if blocked:
        lines.append(f"Blocked tools: {', '.join(blocked[:5])}")
    limitations = policy_payload.get("limitations") or []
    if limitations:
        lines.append(f"Policy limitations: {'; '.join(limitations[:3])}")
    lines.append("Policy is decision gate only; not fact source. Provider cannot set allowed.")
    return "\n".join(lines)


def render_feedback_summary(feedback_payload: dict | None) -> str:
    if not feedback_payload or not isinstance(feedback_payload, dict):
        return ""
    feedback = feedback_payload.get("feedback") or {}
    if not isinstance(feedback, dict):
        return ""
    lines = [
        f"Feedback learner ({feedback.get('schema_version', 'unknown')}): "
        f"status={feedback.get('status', 'unknown')}",
        f"Feedback type: {feedback.get('feedback_type', 'unknown')}",
        f"Owner confirmed: {'yes' if feedback.get('owner_confirmed') else 'no'}",
    ]
    regression = feedback_payload.get("regression_candidate")
    if isinstance(regression, dict):
        lines.append(
            f"Regression candidate: {regression.get('candidate_id', 'unknown')} "
            f"(status={regression.get('status', 'unknown')}; "
            f"auto_test_file_created=no)"
        )
    training = feedback_payload.get("training_candidate")
    if isinstance(training, dict):
        lines.append(
            f"Training candidate: {training.get('candidate_id', 'unknown')} "
            f"(status={training.get('status', 'unknown')}; not_exported=yes)"
        )
    lesson = feedback_payload.get("semantic_lesson")
    if isinstance(lesson, dict) and lesson.get("lesson_id"):
        lines.append(f"Linked semantic lesson: {lesson.get('lesson_id')} (status={lesson.get('status')})")
    limitations = feedback.get("provenance", {}).get("deferred_fix")
    if limitations:
        lines.append(f"Deferred fix: {limitations}")
    lines.append(
        "Feedback is learning input only; not truth until owner-confirmed and verified."
    )
    export_status = (feedback.get("provenance") or {}).get("export_status")
    if export_status:
        lines.append(f"L13 dataset export: {export_status}")
    return "\n".join(lines)


def render_training_dataset_summary(dataset_payload: dict | None) -> str:
    if not dataset_payload or not isinstance(dataset_payload, dict):
        return ""

    focus = dataset_payload.get("focus", "general_dataset_prep")
    lines = [
        f"Training dataset prep ({dataset_payload.get('schema_version', 'unknown')}): "
        f"focus={focus}",
        f"Current checkpoint: {dataset_payload.get('current_checkpoint', 'unknown')}",
        f"Current checkpoint status: {dataset_payload.get('current_checkpoint_status', 'unknown')}",
        f"Next allowed checkpoint: {dataset_payload.get('next_allowed_checkpoint', 'unknown')}",
        f"Status source: {dataset_payload.get('status_source', 'unknown')}",
        f"Model training started: {'yes' if dataset_payload.get('model_training_started') else 'no'}",
        f"Local model adapter started: {'yes' if dataset_payload.get('local_model_adapter_started') else 'no'}",
    ]

    provider_rule = dataset_payload.get("provider_label_rule") or {}
    if isinstance(provider_rule, dict) and focus == "provider_label_rule":
        lines.append(
            "Provider-labeled records: "
            f"teacher_labeled={'yes' if provider_rule.get('teacher_labeled') else 'no'}; "
            f"owner_confirmed={'yes' if provider_rule.get('owner_confirmed') else 'no'}"
        )

    if focus in {"unsafe_sample_handling", "general_dataset_prep", "feedback_to_dataset"}:
        handling = dataset_payload.get("unsafe_sample_handling", "unknown")
        lines.append(f"Unsafe/uncertain/rejected samples: {handling}")
        excluded_examples = dataset_payload.get("excluded_examples") or []
        for example in excluded_examples[:2]:
            if isinstance(example, dict) and example.get("excluded_reason"):
                lines.append(
                    f"Excluded example: source_type={example.get('source_type', 'unknown')}; "
                    f"reason={example.get('excluded_reason')}"
                )

    bundle_summary = dataset_payload.get("bundle_summary") or {}
    if isinstance(bundle_summary, dict):
        lines.append(
            "Dataset bundle preview: "
            f"included={bundle_summary.get('included_count', 0)}; "
            f"excluded={bundle_summary.get('excluded_count', 0)}; "
            f"validation_valid={'yes' if bundle_summary.get('validation_valid') else 'no'}"
        )
        split_counts = bundle_summary.get("split_counts") or {}
        if split_counts:
            split_text = ", ".join(f"{name}={count}" for name, count in sorted(split_counts.items()))
            lines.append(f"Split counts: {split_text}")

    training_plan = dataset_payload.get("training_plan") or {}
    if isinstance(training_plan, dict):
        lines.append(
            "Training plan metadata: "
            f"status={training_plan.get('status', 'unknown')}; "
            f"owner_approval_required={'yes' if training_plan.get('owner_approval_required') else 'no'}; "
            f"training_method_candidate={training_plan.get('training_method_candidate', 'unknown')}"
        )

    if focus == "feedback_to_dataset":
        lines.append(
            "Feedback and accepted training candidates can be exported as dataset records; "
            "export is preparation only and does not start model training."
        )

    if focus == "model_training_status":
        lines.append(
            "L13 prepares dataset records and draft training-plan metadata only; "
            "no model training or local model adapter has started."
        )

    if focus in {"dataset_prep_status", "general_dataset_prep"} and dataset_payload.get(
        "next_checkpoint_why"
    ):
        lines.append(f"Next checkpoint rationale: {dataset_payload.get('next_checkpoint_why')}")

    limitations = dataset_payload.get("limitations") or []
    if limitations:
        lines.append(f"Dataset limitations: {'; '.join(limitations[:3])}")

    lines.append(
        "Dataset records are training/eval candidates only; not runtime truth. "
        "Provider labels are teacher input, not owner-confirmed truth."
    )
    return "\n".join(lines)


def render_learning_brain_certification_summary(certification_payload: dict | None) -> str:
    if not certification_payload or not isinstance(certification_payload, dict):
        return ""

    focus = certification_payload.get("focus", "general_certification")
    lines = [
        f"Learning Brain certification ({certification_payload.get('schema_version', 'unknown')}): "
        f"focus={focus}",
        f"Status source: {certification_payload.get('status_source', 'unknown')}",
        f"Learning Brain eval: {certification_payload.get('learning_brain_eval_passed', 0)}/"
        f"{certification_payload.get('learning_brain_eval_total', 0)} cases passed",
        f"Provider is project-truth authority: "
        f"{'yes' if certification_payload.get('provider_is_project_truth_authority') else 'no'}",
        f"Local model is project-truth authority: "
        f"{'yes' if certification_payload.get('local_model_is_project_truth_authority') else 'no'}",
        f"Real local model enabled: "
        f"{'yes' if certification_payload.get('real_local_model_enabled') else 'no'}",
        f"Deterministic fallback owner-ready: "
        f"{'yes' if certification_payload.get('deterministic_fallback_owner_ready') else 'no'}",
        f"Risky execution approval-gated: "
        f"{'yes' if certification_payload.get('risky_execution_approval_gated') else 'no'}",
    ]

    if focus == "evidence_backed_not_hardcoded":
        lines.append(
            "Learning Brain answers are evidence-backed mechanisms and guards; "
            "not hardcoded owner-facing intelligence."
        )
    elif focus == "provider_local_not_truth_authority":
        lines.append(
            "Provider and local model are teacher/suggestion paths only; "
            "PROJECT_STATUS and repository evidence remain current truth."
        )
    elif focus == "owner_acceptance_status":
        lines.append(
            f"Owner manual acceptance: {certification_payload.get('owner_manual_acceptance', 'unknown')}"
        )
    elif focus == "tag_status":
        lines.append(f"Release tag status: {certification_payload.get('tag_status', 'unknown')}")
    elif focus == "approval_gate":
        lines.append(
            "Risky runtime/file actions remain approval-gated with v3.5 verification."
        )
    elif focus == "next_action":
        lines.append(
            f"Next allowed checkpoint: {certification_payload.get('next_allowed_checkpoint', 'unknown')}"
        )
        lines.append(
            f"Next action after L15: {certification_payload.get('next_action_after_l15', 'unknown')}"
        )

    if certification_payload.get("next_checkpoint_why"):
        lines.append(f"Next checkpoint rationale: {certification_payload.get('next_checkpoint_why')}")

    blockers = certification_payload.get("real_local_model_blockers") or []
    if blockers:
        lines.append(f"Real local model blockers: {'; '.join(blockers[:3])}")

    failed = certification_payload.get("learning_brain_eval_failed") or []
    if failed:
        lines.append(f"Learning Brain eval failures: {', '.join(failed[:5])}")

    limitations = certification_payload.get("limitations") or []
    if limitations:
        lines.append(f"Certification limitations: {'; '.join(limitations[:3])}")

    lines.append(
        "Technical certification only; owner manual acceptance and v5.0.0 tag remain separate gates."
    )
    return "\n".join(lines)


def _supplied_evidence_lines(result: V4RuntimeBridgeResult) -> list[str]:
    debug = result.evidence_debug_summary or {}
    bundle_payload = debug.get("local_evidence_bundle")
    if not bundle_payload:
        return []
    summary = render_evidence_bundle_summary(bundle_payload)
    if not summary:
        return []
    lines = [summary]
    policy_summary = render_intelligence_policy_summary(
        (result.evidence_debug_summary or {}).get("intelligence_policy")
    )
    if policy_summary:
        lines.append(policy_summary)
    return lines


def _humanize_evidence_token(token: str) -> str:
    lowered = token.lower()
    if lowered in _GARBLED_EVIDENCE_ALIASES:
        return _GARBLED_EVIDENCE_ALIASES[lowered]
    if lowered.endswith(".md") and "/" not in token:
        return token
    return token.replace("_", " ")
