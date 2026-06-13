# =========================================================
# FILE: core/services/v4/semantic_intake.py
# JARVIS v4 - SEMANTIC INTAKE ENHANCEMENT (Phase 9A.2)
# =========================================================
#
# CONTRACT:
# - Upgrade structured intake with conversational baseline intent classes
# - Provider-backed path when configured; structural baseline routing fallback otherwise
# - Baseline classification is degraded routing only, not owner-ready intelligence
# - Does not override strong workflow signals from goal_intake_analyzer
# - Stage 2B S2B-M4: confirmed MemoryRecord application gate (explicit record only; no NL matching)
# - Stage 2B S2B-M5: PatternRecord application gate (explicit pattern + sources only; no NL matching)
# - Stage 2C S2C-M4: normal-query gated memory recall context (explicit records + retrieval index only)
# - Stage 2C S2C-M7: inert working-memory snapshot context helper (explicit snapshot only)
# =========================================================

from dataclasses import dataclass
from typing import Iterable

import json
import re

from core.contracts.v4.memory_organization import (
    ADVISORY_SOURCE_TYPES,
    InterpretationAuthority,
    MemoryLifecycleState,
    MemoryRecord,
    MemorySourceType,
    MemoryUsePolicy,
    ObservationRecord,
    PatternRecord,
    REFLEX_SOURCE_TYPES,
    TeachingCandidate,
    can_memory_answer,
    classify_blank_brain_source,
    validate_memory_record,
    validate_pattern_record,
)
from core.contracts.v4.provider import ProviderRequest
from core.contracts.v4.provider_config import ProviderConfig
from core.contracts.v4.reasoning import GoalIntakeResult, V4_GOAL_TYPES
from core.services.v4.baseline_intent_resolver import (
    REFLEX_ONLY_SIGNAL_GREETING,
    REFLEX_ONLY_SIGNAL_KNOWLEDGE,
    REFLEX_ONLY_SIGNAL_MEMORY_TEACHING,
    REFLEX_ONLY_SIGNAL_UNKNOWN,
    detect_reflex_only_signal,
    resolve_baseline_intent,
)
from core.services.v4.goal_intake_analyzer import normalize_text
from core.services.v4.memory_retrieval_index import (
    ConfirmedMemoryRetrievalIndex,
    MemoryRetrievalQuery,
)
from core.services.v4.reasoning_provider import (
    FakeReasoningProvider,
    ReasoningProviderBase,
    invoke_reasoning_provider,
)
from core.services.v4.reasoning_provider_runtime import invoke_configured_reasoning_provider
from core.services.v4.provider_teacher import (
    ProviderTeacherService,
    has_strong_owner_confirmed_lesson,
    may_use_provider_teacher,
)
from core.services.v4.semantic_lesson_store import LessonLookupResult, SemanticLessonStore

SEMANTIC_INTAKE_OUTPUT_CONTRACT = "GoalIntakeResult"
UNLEARNED_REFLEX_EXPECTED_OUTPUT = "unlearned_reflex_limitation"
UNLEARNED_REFLEX_INTERPRETED_GOAL = (
    "Unverified reflex-only input; no learned semantic meaning is available."
)
BLANK_BRAIN_CONTEXT_PREFIX = "blank_brain:"

_OPTIONAL_LESSON_STORE: SemanticLessonStore | None = None


def configure_semantic_lesson_store(store: SemanticLessonStore | None) -> None:
    global _OPTIONAL_LESSON_STORE
    _OPTIONAL_LESSON_STORE = store


def get_configured_semantic_lesson_store() -> SemanticLessonStore | None:
    return _OPTIONAL_LESSON_STORE

BASELINE_INTAKE_METADATA: dict[str, dict[str, object]] = {
    "identity": {
        "interpreted_goal": "Handle identity inquiry pending verified identity state.",
        "domain": "conversation",
        "expected_output": "identity_response",
        "risk_hint": "read",
        "memory_need": False,
        "tool_need": False,
        "clarification_required": False,
    },
    "capabilities": {
        "interpreted_goal": "Handle capabilities inquiry pending verified capability registry.",
        "domain": "conversation",
        "expected_output": "capabilities_response",
        "risk_hint": "read",
        "memory_need": False,
        "tool_need": False,
        "clarification_required": False,
    },
    "status_request": {
        "interpreted_goal": "Handle status inquiry pending verified status state.",
        "domain": "operations",
        "expected_output": "status_response",
        "risk_hint": "read",
        "memory_need": False,
        "tool_need": False,
        "clarification_required": False,
    },
    "design_planning": {
        "interpreted_goal": "Plan a design or build request without executing changes.",
        "domain": "project_management",
        "expected_output": "structured_plan",
        "risk_hint": "read",
        "memory_need": False,
        "tool_need": True,
        "clarification_required": False,
    },
}

WORKFLOW_GOAL_TYPES = frozenset(
    {
        "project_planning",
        "research",
        "coding",
        "repo_inspection",
        "file_operation",
        "memory_recall",
        "task_planning",
        "approval_action_request",
    }
)

BASELINE_CONVERSATIONAL_INTENT_TYPES = frozenset(
    {
        "identity",
        "capabilities",
        "status_request",
    }
)

BASELINE_PREEMPTED_ANALYZER_GOAL_TYPES = frozenset(
    {
        "uncertain",
    }
)


def blank_brain_context_entry(reflex_signal: str) -> str:
    payload = {
        "reflex_signal": reflex_signal,
        "source_type": MemorySourceType.baseline_reflex.value,
        "authority": classify_blank_brain_source(MemorySourceType.baseline_reflex).value,
        "learned": False,
    }
    return BLANK_BRAIN_CONTEXT_PREFIX + json.dumps(payload, sort_keys=True)


def parse_blank_brain_context(known_context: list[str] | tuple[str, ...]) -> dict[str, object] | None:
    for item in known_context:
        if isinstance(item, str) and item.startswith(BLANK_BRAIN_CONTEXT_PREFIX):
            return json.loads(item[len(BLANK_BRAIN_CONTEXT_PREFIX) :])
    return None


def has_blank_brain_reflex_context(known_context: list[str] | tuple[str, ...]) -> bool:
    return parse_blank_brain_context(known_context) is not None


def _routing_goal_type_for_reflex_signal(reflex_signal: str) -> str:
    if reflex_signal in {
        REFLEX_ONLY_SIGNAL_GREETING,
        REFLEX_ONLY_SIGNAL_UNKNOWN,
    }:
        return "greeting"
    if reflex_signal == REFLEX_ONLY_SIGNAL_MEMORY_TEACHING:
        return "casual_answer"
    return "casual_answer"


def build_unlearned_reflex_intake(
    raw_input: str,
    reflex_signal: str,
    *,
    fallback: GoalIntakeResult | None = None,
    routing_goal_type: str | None = None,
) -> GoalIntakeResult:
    resolved_goal_type = routing_goal_type or _routing_goal_type_for_reflex_signal(reflex_signal)
    if resolved_goal_type not in V4_GOAL_TYPES:
        resolved_goal_type = "uncertain"
    base = fallback
    context_entries = [blank_brain_context_entry(reflex_signal)]
    if base is not None:
        context_entries.extend(
            item for item in base.known_context if not item.startswith(BLANK_BRAIN_CONTEXT_PREFIX)
        )
    return GoalIntakeResult(
        raw_input=raw_input.strip(),
        interpreted_goal=UNLEARNED_REFLEX_INTERPRETED_GOAL,
        goal_type=resolved_goal_type,
        domain="unlearned_reflex",
        expected_output=UNLEARNED_REFLEX_EXPECTED_OUTPUT,
        missing_information=[],
        risk_hint="read",
        memory_need=False,
        tool_need=False,
        clarification_required=False,
        constraints=list(base.constraints) if base is not None else [],
        known_context=context_entries,
    )


def resolve_evidence_answer_goal_type(raw_input: str) -> str | None:
    """Route project/status/capability evidence questions to local answer paths."""
    text = normalize_text(raw_input).lower()
    if _is_capability_evidence_query(text):
        return "capabilities"
    if _is_graph_dependency_evidence_query(text):
        return "status_request"
    if _is_semantic_lesson_evidence_query(text):
        return "status_request"
    if _is_feedback_learner_evidence_query(text):
        return "status_request"
    if _is_learning_brain_certification_evidence_query(text):
        return "status_request"
    if _is_training_dataset_evidence_query(text):
        return "status_request"
    if _is_local_model_seam_evidence_query(text):
        return "status_request"
    if _is_policy_engine_evidence_query(text):
        return "status_request"
    if _is_project_status_evidence_query(text):
        return "status_request"
    return None


def _is_feedback_learner_evidence_query(text: str) -> bool:
    if any(
        marker in text
        for marker in (
            "feedback learner",
            "feedback candidate",
            "regression candidate",
            "training candidate",
            "galat answer",
            "wrong intent correction",
            "automatic code change",
            "test file bana",
        )
    ):
        return True
    if "correction" in text and any(
        marker in text for marker in ("seekhega", "lesson", "feedback", "regression")
    ):
        return True
    if "feedback" in text and any(
        marker in text for marker in ("seekhega", "automatic", "code", "test file")
    ):
        return True
    if "lesson" in text and any(
        marker in text for marker in ("weak", "confidence", "forced answer", "forced")
    ):
        return True
    return False


def _is_semantic_lesson_evidence_query(text: str) -> bool:
    if "lesson" not in text and "semantic lesson" not in text:
        return False
    if any(
        marker in text
        for marker in (
            "weak",
            "confidence",
            "forced answer",
            "forced",
            "superseded",
            "supersede",
            "retrieval",
        )
    ):
        return True
    return False


def _is_learning_brain_certification_evidence_query(text: str) -> bool:
    if "learning brain" in text:
        return True
    if "provider" in text and "local model" in text and "project truth" in text:
        return True
    if "project truth" in text and any(
        marker in text for marker in ("provider", "local model", "decide")
    ):
        return True
    if "next step" in text and any(marker in text for marker in ("o1", "checkpoint", "kya hai")):
        return True
    if "fake" in text and any(marker in text for marker in ("hardcoded", "intelligence", "evidence")):
        return True
    if any(marker in text for marker in ("evidence-backed", "evidence backed")) and any(
        marker in text for marker in ("learning brain", "intelligence", "fake", "hardcoded")
    ):
        return True
    if "approval" in text and any(
        marker in text for marker in ("risky", "runtime", "file", "gate", "lagega")
    ):
        return True
    if "lesson" in text and any(
        marker in text for marker in ("weak", "confidence", "forced answer", "forced")
    ):
        return True
    if ("graph memory" in text or "knowledge graph" in text) and any(
        marker in text
        for marker in ("depend", "dependency", "par depend", "pe depend", "depends on")
    ):
        return True
    return False


def _is_training_dataset_evidence_query(text: str) -> bool:
    if any(
        marker in text
        for marker in (
            "training dataset",
            "dataset prep",
            "fine-tuning prep",
            "fine tuning prep",
            "teacher_labeled",
            "teacher labeled",
            "provider-labeled",
            "provider labeled",
        )
    ):
        return True
    if "dataset" in text and any(
        marker in text for marker in ("training", "fine-tuning", "fine tuning", "l13", "prep")
    ):
        return True
    if "feedback" in text and "dataset" in text:
        return True
    if "provider" in text and any(
        marker in text for marker in ("owner-confirmed", "owner confirmed", "owner_confirmed")
    ):
        return True
    if "model training" in text or ("l13" in text and "training" in text):
        return True
    if "dataset" in text and any(
        marker in text for marker in ("unsafe", "uncertain", "rejected", "excluded")
    ):
        return True
    return False


def _is_local_model_seam_evidence_query(text: str) -> bool:
    if any(
        marker in text
        for marker in (
            "local model",
            "semantic routing",
            "semantic model router",
            "tinyllama",
            "real local model",
            "local model seam",
        )
    ):
        return True
    if "routing order" in text and any(
        marker in text for marker in ("lesson", "provider", "clarification", "local model")
    ):
        return True
    return False


def _is_policy_engine_evidence_query(text: str) -> bool:
    return any(
        marker in text
        for marker in (
            "policy",
            "provider final",
            "final decision",
            "final authority",
            "approval lagega",
            "approval gate",
            "approval chahiye",
            "risky",
            "runtime execution",
            "kis gate",
            "file change",
            "file change karne",
            "insufficient evidence",
            "evidence insufficient",
            "policy engine",
        )
    )


def _is_capability_evidence_query(text: str) -> bool:
    if not any(
        marker in text
        for marker in ("capability", "capabilities", "kar sakte", "kar sakta")
    ):
        return False
    return any(
        marker in text
        for marker in (
            "registry",
            "status evidence",
            "evidence",
            "basis",
            "tumhari",
            "your",
            "jarvis",
            "assistant",
        )
    )


def _is_project_status_evidence_query(text: str) -> bool:
    if any(
        marker in text
        for marker in ("help me plan", "plan the", "next best step", "safe plan", "plan do")
    ):
        return False
    if "next allowed" in text:
        return True
    if "checkpoint" in text and any(
        marker in text
        for marker in (
            "current",
            "latest verified",
            "evidence",
            "source",
            "based",
            "kya hai",
            "kya h",
            "implement",
            "ho chuki",
            "ho chuka",
            "tag",
            "status",
            "sath",
            "ke sath",
        )
    ):
        return True
    if "v5.0.0" in text or ("tag" in text and "v5" in text):
        return True
    if "graph memory" in text or "knowledge graph" in text:
        return True
    if "owner acceptance" in text or "manual acceptance" in text:
        return True
    if "evidence" in text and any(
        marker in text for marker in ("source", "based", "sath", "ke sath")
    ):
        if any(
            marker in text
            for marker in ("checkpoint", "project", "tag", "status", "jarvis", "graph")
        ):
            return True
    if _is_graph_dependency_evidence_query(text):
        return True
    if _is_evidence_priority_query(text):
        return True
    return False


def _is_evidence_priority_query(text: str) -> bool:
    has_priority_signal = any(
        marker in text for marker in ("disagree", "priority", "purana", "purana doc")
    )
    has_status_signal = any(
        marker in text
        for marker in ("project_status", "project status", "doc", "documentation", "purana")
    )
    return has_priority_signal and has_status_signal


def _is_graph_dependency_evidence_query(text: str) -> bool:
    if any(
        marker in text
        for marker in ("help me plan", "plan the", "next best step", "safe plan", "plan do")
    ):
        return False
    has_checkpoint = bool(re.search(r"\bl\d+\b", text)) or "checkpoint" in text
    has_depend = any(
        marker in text
        for marker in (
            "depend",
            "dependency",
            "depends on",
            "par depend",
            "pe depend",
        )
    )
    has_relation = "relation" in text and any(
        marker in text for marker in ("file", "test", "tests", "evidence", "blocker")
    )
    has_graph = "graph memory" in text or "knowledge graph" in text or " graph " in f" {text} "
    if has_depend and (has_checkpoint or "project" in text or has_graph):
        return True
    if has_relation and (has_checkpoint or has_graph):
        return True
    return False


def apply_semantic_intake(
    raw_input: str,
    intake: GoalIntakeResult,
    *,
    provider: ReasoningProviderBase | None = None,
    config: ProviderConfig | None = None,
    http_post=None,
    lesson_store: SemanticLessonStore | None = None,
) -> GoalIntakeResult:
    if not isinstance(intake, GoalIntakeResult):
        raise ValueError("intake_must_be_goal_intake_result")

    provider_intake = _try_provider_semantic_intake(
        raw_input,
        intake,
        provider=provider,
        config=config,
        http_post=http_post,
    )
    if provider_intake is not None:
        return provider_intake

    return apply_baseline_semantic_intake(
        raw_input,
        intake,
        lesson_store=lesson_store,
        provider=provider,
        config=config,
        http_post=http_post,
    )


def apply_baseline_semantic_intake(
    raw_input: str,
    intake: GoalIntakeResult,
    *,
    lesson_store: SemanticLessonStore | None = None,
    provider: ReasoningProviderBase | None = None,
    config: ProviderConfig | None = None,
    http_post=None,
) -> GoalIntakeResult:
    store = lesson_store or _OPTIONAL_LESSON_STORE
    lesson_lookup = store.lookup(raw_input) if store is not None else None

    intake = apply_lesson_lookup(
        raw_input,
        intake,
        lesson_store=store,
    )

    if not has_strong_owner_confirmed_lesson(lesson_lookup):
        intake = apply_semantic_model_routing(
            raw_input,
            intake,
            lesson_lookup=lesson_lookup,
        )
        routing_meta = semantic_model_router_metadata_from_context(intake.known_context)
        route = (routing_meta or {}).get("route")
        if route != "local_model_suggestion":
            intake = apply_provider_teacher_lookup(
                raw_input,
                intake,
                lesson_lookup=lesson_lookup,
                provider=provider,
                config=config,
                http_post=http_post,
            )

    evidence_goal = resolve_evidence_answer_goal_type(raw_input)
    if evidence_goal is not None and not has_strong_owner_confirmed_lesson(lesson_lookup):
        return build_baseline_intake(raw_input, evidence_goal, fallback=intake)

    baseline_type = resolve_baseline_intent(raw_input)
    if (
        baseline_type in {"identity", "capabilities", "status_request"}
        and not has_strong_owner_confirmed_lesson(lesson_lookup)
    ):
        return build_baseline_intake(raw_input, baseline_type, fallback=intake)

    reflex_signal = detect_reflex_only_signal(raw_input)
    if reflex_signal is not None and not has_strong_owner_confirmed_lesson(lesson_lookup):
        return build_unlearned_reflex_intake(raw_input, reflex_signal, fallback=intake)

    if intake.goal_type == "casual_answer" and not has_strong_owner_confirmed_lesson(lesson_lookup):
        return build_unlearned_reflex_intake(
            raw_input,
            REFLEX_ONLY_SIGNAL_KNOWLEDGE,
            fallback=intake,
            routing_goal_type="casual_answer",
        )

    if (
        baseline_type in BASELINE_CONVERSATIONAL_INTENT_TYPES
        and intake.goal_type in BASELINE_PREEMPTED_ANALYZER_GOAL_TYPES
    ):
        return build_baseline_intake(raw_input, baseline_type, fallback=intake)

    if intake.goal_type in WORKFLOW_GOAL_TYPES:
        return intake

    if baseline_type is None:
        text = normalize_text(raw_input)
        tokens = text.split()
        if intake.goal_type == "uncertain" and len(tokens) <= 3:
            return build_unlearned_reflex_intake(
                raw_input,
                REFLEX_ONLY_SIGNAL_UNKNOWN,
                fallback=intake,
                routing_goal_type="greeting",
            )
        return intake

    return build_baseline_intake(raw_input, baseline_type, fallback=intake)


def build_baseline_intake(
    raw_input: str,
    goal_type: str,
    *,
    fallback: GoalIntakeResult | None = None,
) -> GoalIntakeResult:
    if goal_type not in BASELINE_INTAKE_METADATA:
        raise ValueError("unsupported_baseline_goal_type")

    metadata = BASELINE_INTAKE_METADATA[goal_type]
    base = fallback or GoalIntakeResult(
        raw_input=raw_input.strip(),
        interpreted_goal=str(metadata["interpreted_goal"]),
        goal_type="uncertain",
        domain="unknown",
        expected_output="clarification_request",
        missing_information=[],
        risk_hint="read",
        memory_need=False,
        tool_need=False,
        clarification_required=True,
    )

    return GoalIntakeResult(
        raw_input=raw_input.strip(),
        interpreted_goal=str(metadata["interpreted_goal"]),
        goal_type=goal_type,
        domain=str(metadata["domain"]),
        expected_output=str(metadata["expected_output"]),
        missing_information=[],
        risk_hint=str(metadata["risk_hint"]),
        memory_need=bool(metadata["memory_need"]),
        tool_need=bool(metadata["tool_need"]),
        clarification_required=bool(metadata["clarification_required"]),
        constraints=list(base.constraints),
        known_context=list(base.known_context),
    )


def _try_provider_semantic_intake(
    raw_input: str,
    intake: GoalIntakeResult,
    *,
    provider: ReasoningProviderBase | None,
    config: ProviderConfig | None,
    http_post,
) -> GoalIntakeResult | None:
    if provider is None:
        return None
    if not provider.capability().available:
        return None

    request = ProviderRequest(
        profile_id=_profile_id(provider, config),
        output_contract=SEMANTIC_INTAKE_OUTPUT_CONTRACT,
        prompt_context={
            "task": "semantic_intake",
            "raw_input": raw_input.strip(),
            "allowed_goal_types": sorted(V4_GOAL_TYPES),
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
        invoke_result = invoke_reasoning_provider(provider, request)

    if invoke_result.status != "success" or invoke_result.response is None:
        return None

    payload = invoke_result.response.structured_payload
    if not isinstance(payload, dict):
        return None

    from core.services.v4.goal_intake import intake_from_provider_payload

    provider_intake = intake_from_provider_payload(
        raw_input.strip(),
        payload,
        fallback_intake=intake,
    )
    if provider_intake.goal_type == "uncertain":
        return apply_baseline_semantic_intake(raw_input, provider_intake)
    return provider_intake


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


def apply_lesson_lookup(
    raw_input: str,
    intake: GoalIntakeResult,
    *,
    lesson_store: SemanticLessonStore | None = None,
) -> GoalIntakeResult:
    store = lesson_store or _OPTIONAL_LESSON_STORE
    if store is None:
        return intake

    lookup = store.lookup(raw_input)
    if not lookup.has_match or lookup.match is None:
        return intake

    match = lookup.match
    context_entry = (
        f"semantic_lesson_match:lesson_id={match.lesson_id};"
        f"strength={match.match_strength};score={match.score:.3f};"
        f"lexical={lookup.lexical_match_used};embedding={lookup.embedding_match_used};"
        f"vector={lookup.vector_match_used}"
    )
    known_context = list(intake.known_context) + [context_entry]
    if lookup.vector_memory is not None:
        vector_meta = lookup.vector_memory
        known_context.append(
            "vector_memory:"
            f"score={vector_meta.score:.3f};"
            f"backend={vector_meta.embedding_backend};"
            f"fallback={vector_meta.fallback_used};"
            f"threshold={vector_meta.threshold_used:.2f}"
        )

    if (
        match.match_strength == "strong"
        and match.provenance.get("owner_confirmed") is True
    ):
        lesson = store.get_lesson(match.lesson_id)
        if lesson is None:
            return intake
        goal_type = lesson.goal_type if lesson.goal_type in V4_GOAL_TYPES else intake.goal_type
        return GoalIntakeResult(
            raw_input=intake.raw_input,
            interpreted_goal=(
                f"Lesson-informed meaning pending evidence check: {lesson.meaning_summary}"
            ),
            goal_type=goal_type,
            domain=intake.domain,
            expected_output=intake.expected_output,
            intake_id=intake.intake_id,
            created_at=intake.created_at,
            constraints=list(intake.constraints),
            known_context=known_context,
            missing_information=list(intake.missing_information),
            risk_hint=lesson.risk_hint if lesson.risk_hint else intake.risk_hint,
            memory_need=intake.memory_need,
            tool_need=intake.tool_need,
            clarification_required=False,
        )

    if match.match_strength == "weak":
        return GoalIntakeResult(
            raw_input=intake.raw_input,
            interpreted_goal=intake.interpreted_goal,
            goal_type=intake.goal_type,
            domain=intake.domain,
            expected_output=intake.expected_output,
            intake_id=intake.intake_id,
            created_at=intake.created_at,
            constraints=list(intake.constraints),
            known_context=known_context,
            missing_information=list(intake.missing_information) + [
                "weak_semantic_lesson_match_requires_verification",
            ],
            risk_hint=intake.risk_hint,
            memory_need=intake.memory_need,
            tool_need=intake.tool_need,
            clarification_required=True,
        )

    return intake


def apply_semantic_model_routing(
    raw_input: str,
    intake: GoalIntakeResult,
    *,
    lesson_lookup: LessonLookupResult | None = None,
    provider_teacher_result: dict | None = None,
    status_evidence_conflict: bool = False,
) -> GoalIntakeResult:
    from core.services.v4.semantic_model_router import (
        route_semantic_interpretation,
        routing_context_marker,
    )

    decision = route_semantic_interpretation(
        raw_input=raw_input,
        lesson_lookup=lesson_lookup,
        provider_teacher_result=provider_teacher_result,
        status_evidence_conflict=status_evidence_conflict,
        high_risk=intake.risk_hint in {"high", "critical"},
    )
    known_context = list(intake.known_context) + [routing_context_marker(decision)]
    missing_information = list(intake.missing_information)
    clarification_required = intake.clarification_required

    if decision.route == "local_model_suggestion" and decision.local_model_result:
        local_payload = decision.local_model_result
        missing_information.append("local_model_suggestion_requires_policy_review")
        return GoalIntakeResult(
            raw_input=intake.raw_input,
            interpreted_goal=(
                "Local model suggestion pending verification: "
                f"{local_payload.get('meaning_summary', 'routing suggestion only')}"
            ),
            goal_type=local_payload.get("predicted_intent", intake.goal_type),
            domain=intake.domain,
            expected_output=intake.expected_output,
            intake_id=intake.intake_id,
            created_at=intake.created_at,
            constraints=list(intake.constraints),
            known_context=known_context,
            missing_information=missing_information,
            risk_hint=local_payload.get("risk_hint", intake.risk_hint),
            memory_need=intake.memory_need,
            tool_need=intake.tool_need,
            clarification_required=False,
        )

    if decision.route == "clarification" or decision.clarification_required:
        missing_information.append("semantic_model_router_clarification_required")
        clarification_required = True

    if decision.route == "degraded_fallback":
        missing_information.append("semantic_model_router_degraded_fallback_only")

    return GoalIntakeResult(
        raw_input=intake.raw_input,
        interpreted_goal=intake.interpreted_goal,
        goal_type=intake.goal_type,
        domain=intake.domain,
        expected_output=intake.expected_output,
        intake_id=intake.intake_id,
        created_at=intake.created_at,
        constraints=list(intake.constraints),
        known_context=known_context,
        missing_information=missing_information,
        risk_hint=intake.risk_hint,
        memory_need=intake.memory_need,
        tool_need=intake.tool_need,
        clarification_required=clarification_required,
    )


def semantic_model_router_metadata_from_context(known_context: list[str]) -> dict | None:
    from core.services.v4.semantic_model_router import semantic_model_router_metadata_from_context as _parse

    return _parse(known_context)


def apply_provider_teacher_lookup(
    raw_input: str,
    intake: GoalIntakeResult,
    *,
    lesson_lookup: LessonLookupResult | None = None,
    provider: ReasoningProviderBase | None = None,
    config: ProviderConfig | None = None,
    http_post=None,
) -> GoalIntakeResult:
    if not may_use_provider_teacher(
        raw_input,
        goal_type=intake.goal_type,
        lesson_lookup=lesson_lookup,
    ):
        return intake

    outcome = ProviderTeacherService().teach(
        raw_input,
        lesson_lookup=lesson_lookup,
        goal_type=intake.goal_type,
        provider=provider,
        config=config,
        http_post=http_post,
    )

    known_context = list(intake.known_context)
    missing_information = list(intake.missing_information)

    if outcome.status == "success" and outcome.result is not None:
        teacher = outcome.result
        known_context.append(
            f"provider_teacher:used;provider={teacher.provider_name};"
            f"confidence={teacher.confidence:.3f}"
        )
        goal_type = (
            teacher.intent if teacher.intent in V4_GOAL_TYPES else intake.goal_type
        )
        weak_lesson = (
            lesson_lookup is not None
            and lesson_lookup.has_match
            and lesson_lookup.match is not None
            and lesson_lookup.match.match_strength == "weak"
        )
        needs_verification = (
            teacher.confidence < 0.78
            or weak_lesson
            or bool(teacher.missing_info)
        )
        if needs_verification:
            missing_information.extend(list(teacher.missing_info))
            if weak_lesson:
                missing_information.append("weak_semantic_lesson_match_requires_verification")
            missing_information.append("provider_teacher_pending_verification")
        return GoalIntakeResult(
            raw_input=intake.raw_input,
            interpreted_goal=(
                "Provider-taught meaning pending verification: "
                f"{teacher.meaning_summary}"
            ),
            goal_type=goal_type,
            domain=intake.domain,
            expected_output=teacher.suggested_response_type,
            intake_id=intake.intake_id,
            created_at=intake.created_at,
            constraints=list(intake.constraints),
            known_context=known_context,
            missing_information=missing_information,
            risk_hint=teacher.risk,
            memory_need=intake.memory_need,
            tool_need=intake.tool_need,
            clarification_required=needs_verification,
        )

    if outcome.status == "unavailable":
        known_context.append(
            f"provider_teacher:unavailable;reason={outcome.limitation or 'unknown'}"
        )
        missing_information.append("provider_teacher_unavailable")
    elif outcome.status == "rejected":
        known_context.append(
            f"provider_teacher:rejected;reason={outcome.limitation or 'invalid_output'}"
        )
        missing_information.append("provider_teacher_rejected")
    elif outcome.status == "blocked":
        return intake

    return GoalIntakeResult(
        raw_input=intake.raw_input,
        interpreted_goal=intake.interpreted_goal,
        goal_type=intake.goal_type,
        domain=intake.domain,
        expected_output=intake.expected_output,
        intake_id=intake.intake_id,
        created_at=intake.created_at,
        constraints=list(intake.constraints),
        known_context=known_context,
        missing_information=missing_information,
        risk_hint=intake.risk_hint,
        memory_need=intake.memory_need,
        tool_need=intake.tool_need,
        clarification_required=True if outcome.status != "blocked" else intake.clarification_required,
    )


def provider_teacher_metadata_from_context(known_context: list[str]) -> dict | None:
    for entry in known_context:
        if entry.startswith("provider_teacher:used;"):
            parts = {}
            for token in entry.split(";")[1:]:
                if "=" in token:
                    key, value = token.split("=", 1)
                    parts[key] = value
            return {
                "status": "used",
                "provider": parts.get("provider"),
                "confidence": parts.get("confidence"),
            }
        if entry.startswith("provider_teacher:unavailable;"):
            reason = entry.split("reason=", 1)[-1] if "reason=" in entry else "unknown"
            return {"status": "unavailable", "reason": reason}
        if entry.startswith("provider_teacher:rejected;"):
            reason = entry.split("reason=", 1)[-1] if "reason=" in entry else "invalid_output"
            return {"status": "rejected", "reason": reason}
    return None


def lesson_lookup_metadata(lookup: LessonLookupResult | None) -> dict | None:
    if lookup is None or not lookup.has_match or lookup.match is None:
        return None
    metadata = {
        "lesson_id": lookup.match.lesson_id,
        "match_strength": lookup.match.match_strength,
        "score": lookup.match.score,
        "lexical_match_used": lookup.lexical_match_used,
        "embedding_match_used": lookup.embedding_match_used,
        "vector_match_used": lookup.vector_match_used,
    }
    if lookup.vector_memory is not None:
        metadata["vector_memory"] = lookup.vector_memory.to_dict()
    return metadata


def policy_context_from_intake(intake: GoalIntakeResult) -> dict[str, object]:
    """Structured policy context from intake; intake remains interpretation only."""
    return {
        "goal_type": intake.goal_type,
        "risk_hint": intake.risk_hint,
        "tool_need": intake.tool_need,
        "clarification_required": intake.clarification_required,
        "known_context": list(intake.known_context),
    }


def attach_policy_context(intake: GoalIntakeResult) -> GoalIntakeResult:
    """Attach policy context marker without changing semantic goal classification."""
    ctx = policy_context_from_intake(intake)
    marker = (
        f"policy_context:goal_type={ctx['goal_type']};"
        f"risk={ctx['risk_hint']};tool_need={ctx['tool_need']}"
    )
    known_context = list(intake.known_context)
    if marker not in known_context:
        known_context.append(marker)
    return GoalIntakeResult(
        raw_input=intake.raw_input,
        interpreted_goal=intake.interpreted_goal,
        goal_type=intake.goal_type,
        domain=intake.domain,
        expected_output=intake.expected_output,
        intake_id=intake.intake_id,
        created_at=intake.created_at,
        constraints=list(intake.constraints),
        known_context=known_context,
        missing_information=list(intake.missing_information),
        risk_hint=intake.risk_hint,
        memory_need=intake.memory_need,
        tool_need=intake.tool_need,
        clarification_required=intake.clarification_required,
    )


def semantic_intake_source_label(
    *,
    used_fallback: bool,
    provider_status: str,
    known_context: list[str] | None = None,
) -> str:
    if known_context:
        teacher_meta = provider_teacher_metadata_from_context(known_context)
        if teacher_meta and teacher_meta.get("status") == "used":
            return "provider teacher (pending verification)"
        if teacher_meta and teacher_meta.get("status") == "unavailable":
            return "provider teacher unavailable; degraded routing"
    if provider_status == "success" and not used_fallback:
        return "reasoning provider"
    return "structural baseline routing fallback"


CONFIRMED_MEMORY_APPLICATION_CONTEXT_PREFIX = "confirmed_memory_application:"

APPLICATION_MODE_ANSWER = "answer"
APPLICATION_MODE_SUGGEST = "suggest"
APPLICATION_MODE_ROUTE = "route"
APPLICATION_MODE_BLOCKED = "blocked"
APPLICATION_MODE_NEEDS_CONFIRMATION = "needs_confirmation"

INACTIVE_MEMORY_LIFECYCLE_STATES = frozenset(
    {
        MemoryLifecycleState.rejected,
        MemoryLifecycleState.superseded,
        MemoryLifecycleState.expired,
        MemoryLifecycleState.archived,
        MemoryLifecycleState.observed,
        MemoryLifecycleState.candidate,
        MemoryLifecycleState.pending_confirmation,
    }
)


@dataclass(frozen=True)
class ConfirmedMemoryApplicationContext:
    allowed: bool
    application_mode: str
    subject_kind: str
    subject_id: str
    memory_id: str | None = None
    memory_type: str | None = None
    lifecycle_state: str | None = None
    use_policy: str | None = None
    confidence: str | None = None
    content_summary: str | None = None
    provenance_source_type: str | None = None
    source_event_id: str | None = None
    linked_memory_ids: tuple[str, ...] = ()
    block_reason: str | None = None
    requested_use: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "allowed": self.allowed,
            "application_mode": self.application_mode,
            "subject_kind": self.subject_kind,
            "subject_id": self.subject_id,
            "memory_id": self.memory_id,
            "memory_type": self.memory_type,
            "lifecycle_state": self.lifecycle_state,
            "use_policy": self.use_policy,
            "confidence": self.confidence,
            "content_summary": self.content_summary,
            "provenance_source_type": self.provenance_source_type,
            "source_event_id": self.source_event_id,
            "linked_memory_ids": list(self.linked_memory_ids),
            "block_reason": self.block_reason,
            "requested_use": self.requested_use,
        }


def _blocked_memory_application(
    *,
    subject_kind: str,
    subject_id: str,
    block_reason: str,
    application_mode: str = APPLICATION_MODE_BLOCKED,
    requested_use: str | None = None,
    record: MemoryRecord | None = None,
) -> ConfirmedMemoryApplicationContext:
    memory_id = record.memory_id if record is not None else None
    memory_type = record.memory_type.value if record is not None else None
    lifecycle_state = record.lifecycle_state.value if record is not None else None
    use_policy = record.use_policy.value if record is not None else None
    confidence = record.confidence.value if record is not None else None
    content_summary = record.content_summary if record is not None else None
    provenance_source_type = (
        record.provenance.source_type.value if record is not None else None
    )
    source_event_id = record.source_event_id if record is not None else None
    linked_memory_ids = record.linked_memory_ids if record is not None else ()
    return ConfirmedMemoryApplicationContext(
        allowed=False,
        application_mode=application_mode,
        subject_kind=subject_kind,
        subject_id=subject_id,
        memory_id=memory_id,
        memory_type=memory_type,
        lifecycle_state=lifecycle_state,
        use_policy=use_policy,
        confidence=confidence,
        content_summary=content_summary,
        provenance_source_type=provenance_source_type,
        source_event_id=source_event_id,
        linked_memory_ids=linked_memory_ids,
        block_reason=block_reason,
        requested_use=requested_use,
    )


def _memory_is_reflex_only(record: MemoryRecord) -> bool:
    if not record.interpretation_sources:
        return False
    return all(
        item.source_type in REFLEX_SOURCE_TYPES
        and item.authority is InterpretationAuthority.reflex_only
        for item in record.interpretation_sources
    )


def _memory_has_only_source_type(
    record: MemoryRecord,
    source_type: MemorySourceType,
) -> bool:
    if not record.interpretation_sources:
        return False
    return all(item.source_type is source_type for item in record.interpretation_sources)


def _memory_is_advisory_only_without_owner_confirmation(record: MemoryRecord) -> bool:
    if not record.interpretation_sources:
        return True
    if any(
        item.source_type is MemorySourceType.owner_confirmation
        for item in record.interpretation_sources
    ):
        return False
    return all(
        item.source_type in ADVISORY_SOURCE_TYPES or item.source_type in REFLEX_SOURCE_TYPES
        for item in record.interpretation_sources
    )


def _resolve_application_mode_for_policy(
    record: MemoryRecord,
) -> tuple[str, bool, str | None]:
    policy = record.use_policy
    if policy is MemoryUsePolicy.needs_confirmation:
        return APPLICATION_MODE_NEEDS_CONFIRMATION, False, "needs_confirmation_use_policy"
    if policy is MemoryUsePolicy.needs_clarification:
        return APPLICATION_MODE_BLOCKED, False, "needs_clarification_use_policy"
    if policy is MemoryUsePolicy.blocked:
        return APPLICATION_MODE_BLOCKED, False, "blocked_use_policy"
    if policy is MemoryUsePolicy.approval_required:
        return APPLICATION_MODE_BLOCKED, False, "approval_required_use_policy"
    if policy is MemoryUsePolicy.may_suggest:
        return APPLICATION_MODE_SUGGEST, True, None
    if policy is MemoryUsePolicy.may_route:
        return APPLICATION_MODE_ROUTE, True, None
    if policy is MemoryUsePolicy.may_answer:
        if can_memory_answer(record):
            return APPLICATION_MODE_ANSWER, True, None
        return APPLICATION_MODE_BLOCKED, False, "may_answer_not_allowed_by_memory_gate"
    return APPLICATION_MODE_BLOCKED, False, "unsupported_use_policy"


def build_confirmed_memory_application(
    subject: MemoryRecord | ObservationRecord | TeachingCandidate,
    *,
    requested_use: MemoryUsePolicy | None = None,
) -> ConfirmedMemoryApplicationContext:
    """Evaluate explicit Memory OS subject for gated application; no raw-input matching."""
    requested_label = requested_use.value if requested_use is not None else None

    if isinstance(subject, ObservationRecord):
        return _blocked_memory_application(
            subject_kind="observation_record",
            subject_id=subject.observation_id,
            block_reason="observation_cannot_apply",
            requested_use=requested_label,
        )

    if isinstance(subject, TeachingCandidate):
        block_reason = "teaching_candidate_cannot_apply"
        if subject.status == "rejected":
            block_reason = "rejected_candidate_cannot_apply"
        return _blocked_memory_application(
            subject_kind="teaching_candidate",
            subject_id=subject.candidate_id,
            block_reason=block_reason,
            requested_use=requested_label,
        )

    record = subject
    if record.lifecycle_state in INACTIVE_MEMORY_LIFECYCLE_STATES:
        return _blocked_memory_application(
            subject_kind="memory_record",
            subject_id=record.memory_id,
            block_reason=f"{record.lifecycle_state.value}_memory_cannot_apply",
            record=record,
            requested_use=requested_label,
        )

    if record.owner_confirmation_status != "confirmed":
        return _blocked_memory_application(
            subject_kind="memory_record",
            subject_id=record.memory_id,
            block_reason="unconfirmed_memory_cannot_apply",
            application_mode=APPLICATION_MODE_NEEDS_CONFIRMATION,
            record=record,
            requested_use=requested_label,
        )

    if _memory_is_reflex_only(record):
        return _blocked_memory_application(
            subject_kind="memory_record",
            subject_id=record.memory_id,
            block_reason="baseline_reflex_only_memory_cannot_apply_as_truth",
            record=record,
            requested_use=requested_label,
        )

    if _memory_has_only_source_type(record, MemorySourceType.provider_teacher):
        return _blocked_memory_application(
            subject_kind="memory_record",
            subject_id=record.memory_id,
            block_reason="provider_teacher_only_memory_cannot_apply_as_truth",
            record=record,
            requested_use=requested_label,
        )

    if _memory_has_only_source_type(record, MemorySourceType.local_model_suggestion):
        return _blocked_memory_application(
            subject_kind="memory_record",
            subject_id=record.memory_id,
            block_reason="local_model_suggestion_only_memory_cannot_apply_as_truth",
            record=record,
            requested_use=requested_label,
        )

    if _memory_is_advisory_only_without_owner_confirmation(record):
        return _blocked_memory_application(
            subject_kind="memory_record",
            subject_id=record.memory_id,
            block_reason="advisory_only_memory_cannot_apply_as_truth",
            record=record,
            requested_use=requested_label,
        )

    validation_errors = validate_memory_record(record)
    if validation_errors:
        return _blocked_memory_application(
            subject_kind="memory_record",
            subject_id=record.memory_id,
            block_reason=validation_errors[0],
            record=record,
            requested_use=requested_label,
        )

    if requested_use is not None and requested_use is not record.use_policy:
        return _blocked_memory_application(
            subject_kind="memory_record",
            subject_id=record.memory_id,
            block_reason="requested_use_policy_mismatch",
            record=record,
            requested_use=requested_label,
        )

    application_mode, allowed, block_reason = _resolve_application_mode_for_policy(record)
    if not allowed:
        mode = (
            APPLICATION_MODE_NEEDS_CONFIRMATION
            if block_reason == "needs_confirmation_use_policy"
            else APPLICATION_MODE_BLOCKED
        )
        return _blocked_memory_application(
            subject_kind="memory_record",
            subject_id=record.memory_id,
            block_reason=block_reason or "memory_application_blocked",
            application_mode=mode,
            record=record,
            requested_use=requested_label,
        )

    return ConfirmedMemoryApplicationContext(
        allowed=True,
        application_mode=application_mode,
        subject_kind="memory_record",
        subject_id=record.memory_id,
        memory_id=record.memory_id,
        memory_type=record.memory_type.value,
        lifecycle_state=record.lifecycle_state.value,
        use_policy=record.use_policy.value,
        confidence=record.confidence.value,
        content_summary=record.content_summary,
        provenance_source_type=record.provenance.source_type.value,
        source_event_id=record.source_event_id,
        linked_memory_ids=record.linked_memory_ids,
        block_reason=None,
        requested_use=requested_label,
    )


def confirmed_memory_application_context_marker(
    application: ConfirmedMemoryApplicationContext,
) -> str:
    return CONFIRMED_MEMORY_APPLICATION_CONTEXT_PREFIX + json.dumps(
        application.to_dict(),
        sort_keys=True,
    )


def parse_confirmed_memory_application_context(
    known_context: list[str] | tuple[str, ...],
) -> ConfirmedMemoryApplicationContext | None:
    for item in known_context:
        if not isinstance(item, str) or not item.startswith(
            CONFIRMED_MEMORY_APPLICATION_CONTEXT_PREFIX,
        ):
            continue
        payload = json.loads(item[len(CONFIRMED_MEMORY_APPLICATION_CONTEXT_PREFIX) :])
        linked_ids = payload.get("linked_memory_ids") or []
        return ConfirmedMemoryApplicationContext(
            allowed=bool(payload.get("allowed")),
            application_mode=str(payload.get("application_mode") or APPLICATION_MODE_BLOCKED),
            subject_kind=str(payload.get("subject_kind") or "memory_record"),
            subject_id=str(payload.get("subject_id") or "unknown"),
            memory_id=payload.get("memory_id"),
            memory_type=payload.get("memory_type"),
            lifecycle_state=payload.get("lifecycle_state"),
            use_policy=payload.get("use_policy"),
            confidence=payload.get("confidence"),
            content_summary=payload.get("content_summary"),
            provenance_source_type=payload.get("provenance_source_type"),
            source_event_id=payload.get("source_event_id"),
            linked_memory_ids=tuple(str(item) for item in linked_ids),
            block_reason=payload.get("block_reason"),
            requested_use=payload.get("requested_use"),
        )
    return None


def attach_confirmed_memory_application_context(
    intake: GoalIntakeResult,
    application: ConfirmedMemoryApplicationContext,
) -> GoalIntakeResult:
    marker = confirmed_memory_application_context_marker(application)
    known_context = list(intake.known_context)
    if marker not in known_context:
        known_context.append(marker)
    return GoalIntakeResult(
        raw_input=intake.raw_input,
        interpreted_goal=intake.interpreted_goal,
        goal_type=intake.goal_type,
        domain=intake.domain,
        expected_output=intake.expected_output,
        intake_id=intake.intake_id,
        created_at=intake.created_at,
        constraints=list(intake.constraints),
        known_context=known_context,
        missing_information=list(intake.missing_information),
        risk_hint=intake.risk_hint,
        memory_need=intake.memory_need,
        tool_need=intake.tool_need,
        clarification_required=intake.clarification_required,
    )


VERIFIED_ROUTE_GOAL_TYPES_FOR_MEMORY_RECALL = frozenset(
    {
        "identity",
        "capabilities",
        "status_request",
    }
)


@dataclass(frozen=True)
class NormalQueryMemoryRecallContext:
    query_text: str
    memory_id: str
    memory_type: str
    content_summary: str
    confidence: str
    use_policy: str
    provenance_source_type: str
    lifecycle_state: str
    application_mode: str
    allowed: bool
    retrieval_score: float
    retrieval_rank: int
    retrieval_reasons: tuple[str, ...]
    block_reason: str | None = None


def build_normal_query_memory_recall_context(
    query_text: str,
    *,
    confirmed_memories: Iterable[MemoryRecord],
) -> NormalQueryMemoryRecallContext | None:
    """Build gated normal-query recall context from explicit confirmed memories only."""
    memories = tuple(confirmed_memories)
    if not memories:
        return None

    index = ConfirmedMemoryRetrievalIndex(memories)
    record_by_id = {record.memory_id: record for record in memories}
    retrieval_results = index.search(
        MemoryRetrievalQuery(
            query_text=str(query_text or "").strip(),
            max_results=5,
        )
    )
    for retrieval in retrieval_results:
        memory = record_by_id.get(retrieval.memory_id)
        if memory is None:
            continue
        application = build_confirmed_memory_application(memory)
        if application.application_mode == APPLICATION_MODE_NEEDS_CONFIRMATION:
            continue
        if not application.allowed:
            continue
        return NormalQueryMemoryRecallContext(
            query_text=str(query_text or "").strip(),
            memory_id=retrieval.memory_id,
            memory_type=retrieval.memory_type.value,
            content_summary=retrieval.content_summary,
            confidence=retrieval.confidence.value,
            use_policy=retrieval.use_policy.value,
            provenance_source_type=retrieval.provenance_source_type.value,
            lifecycle_state=retrieval.lifecycle_state.value,
            application_mode=application.application_mode,
            allowed=application.allowed,
            retrieval_score=retrieval.score,
            retrieval_rank=retrieval.rank,
            retrieval_reasons=retrieval.reasons,
            block_reason=application.block_reason,
        )
    return None


PATTERN_APPLICATION_CONTEXT_PREFIX = "pattern_application:"

PATTERN_ANSWER_BLOCKED_REASON = "pattern_answer_mode_blocked_by_default"


@dataclass(frozen=True)
class PatternApplicationContext:
    allowed: bool
    application_mode: str
    subject_kind: str
    pattern_id: str
    pattern_type: str | None = None
    generalized_summary: str | None = None
    source_memory_ids: tuple[str, ...] = ()
    use_policy: str | None = None
    confidence: str | None = None
    source_memory_count: int = 0
    source_memory_policies: tuple[str, ...] = ()
    source_memory_confidence_labels: tuple[str, ...] = ()
    provenance_source_type: str | None = None
    block_reason: str | None = None
    requested_use: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "allowed": self.allowed,
            "application_mode": self.application_mode,
            "subject_kind": self.subject_kind,
            "pattern_id": self.pattern_id,
            "pattern_type": self.pattern_type,
            "generalized_summary": self.generalized_summary,
            "source_memory_ids": list(self.source_memory_ids),
            "use_policy": self.use_policy,
            "confidence": self.confidence,
            "source_memory_count": self.source_memory_count,
            "source_memory_policies": list(self.source_memory_policies),
            "source_memory_confidence_labels": list(self.source_memory_confidence_labels),
            "provenance_source_type": self.provenance_source_type,
            "block_reason": self.block_reason,
            "requested_use": self.requested_use,
        }


def _normalize_pattern_source_memories(
    source_memories: dict[str, MemoryRecord] | tuple[MemoryRecord, ...] | list[MemoryRecord],
) -> dict[str, MemoryRecord]:
    if isinstance(source_memories, dict):
        return dict(source_memories)
    return {item.memory_id: item for item in source_memories}


def _blocked_pattern_application(
    *,
    pattern: PatternRecord | None,
    block_reason: str,
    application_mode: str = APPLICATION_MODE_BLOCKED,
    requested_use: str | None = None,
    subject_kind: str = "pattern_record",
    pattern_id: str | None = None,
    source_memory_count: int = 0,
    source_memory_policies: tuple[str, ...] = (),
    source_memory_confidence_labels: tuple[str, ...] = (),
) -> PatternApplicationContext:
    resolved_id = pattern_id or (pattern.pattern_id if pattern is not None else "unknown")
    return PatternApplicationContext(
        allowed=False,
        application_mode=application_mode,
        subject_kind=subject_kind,
        pattern_id=resolved_id,
        pattern_type=pattern.pattern_type if pattern is not None else None,
        generalized_summary=pattern.generalized_summary if pattern is not None else None,
        source_memory_ids=pattern.source_memory_ids if pattern is not None else (),
        use_policy=pattern.use_policy.value if pattern is not None else None,
        confidence=pattern.confidence.value if pattern is not None else None,
        source_memory_count=source_memory_count,
        source_memory_policies=source_memory_policies,
        source_memory_confidence_labels=source_memory_confidence_labels,
        provenance_source_type=(
            pattern.provenance.source_type.value if pattern is not None else None
        ),
        block_reason=block_reason,
        requested_use=requested_use,
    )


def _validate_pattern_source_memory(memory: MemoryRecord) -> str | None:
    if memory.lifecycle_state in INACTIVE_MEMORY_LIFECYCLE_STATES:
        return f"{memory.lifecycle_state.value}_source_memory_cannot_support_pattern"
    if memory.lifecycle_state is not MemoryLifecycleState.confirmed:
        return "unconfirmed_source_memory_cannot_support_pattern"
    if memory.owner_confirmation_status != "confirmed":
        return "unconfirmed_source_memory_cannot_support_pattern"
    if _memory_is_reflex_only(memory):
        return "baseline_reflex_only_source_memory_cannot_support_pattern"
    if _memory_has_only_source_type(memory, MemorySourceType.provider_teacher):
        return "provider_teacher_only_source_memory_cannot_support_pattern"
    if _memory_has_only_source_type(memory, MemorySourceType.local_model_suggestion):
        return "local_model_suggestion_only_source_memory_cannot_support_pattern"
    if _memory_is_advisory_only_without_owner_confirmation(memory):
        return "advisory_only_source_memory_cannot_support_pattern"
    memory_errors = validate_memory_record(memory)
    if memory_errors:
        return memory_errors[0]
    return None


def _resolve_pattern_application_mode(
    pattern: PatternRecord,
) -> tuple[str, bool, str | None]:
    if pattern.use_policy is MemoryUsePolicy.may_answer:
        return APPLICATION_MODE_BLOCKED, False, PATTERN_ANSWER_BLOCKED_REASON
    if pattern.use_policy is MemoryUsePolicy.needs_confirmation:
        return APPLICATION_MODE_BLOCKED, False, "needs_confirmation_use_policy"
    if pattern.use_policy is MemoryUsePolicy.needs_clarification:
        return APPLICATION_MODE_BLOCKED, False, "needs_clarification_use_policy"
    if pattern.use_policy is MemoryUsePolicy.blocked:
        return APPLICATION_MODE_BLOCKED, False, "blocked_use_policy"
    if pattern.use_policy is MemoryUsePolicy.approval_required:
        return APPLICATION_MODE_BLOCKED, False, "approval_required_use_policy"
    if pattern.use_policy is MemoryUsePolicy.may_suggest:
        return APPLICATION_MODE_SUGGEST, True, None
    if pattern.use_policy is MemoryUsePolicy.may_route:
        return APPLICATION_MODE_ROUTE, True, None
    return APPLICATION_MODE_BLOCKED, False, "unsupported_use_policy"


def build_pattern_application(
    pattern: PatternRecord | ObservationRecord | TeachingCandidate,
    source_memories: dict[str, MemoryRecord] | tuple[MemoryRecord, ...] | list[MemoryRecord] | None = None,
    *,
    requested_use: MemoryUsePolicy | None = None,
) -> PatternApplicationContext:
    """Evaluate explicit PatternRecord for gated suggest/route application; no raw-input matching."""
    requested_label = requested_use.value if requested_use is not None else None

    if isinstance(pattern, ObservationRecord):
        return _blocked_pattern_application(
            pattern=None,
            pattern_id=pattern.observation_id,
            subject_kind="observation_record",
            block_reason="observation_cannot_be_pattern_source",
            requested_use=requested_label,
        )

    if isinstance(pattern, TeachingCandidate):
        block_reason = "teaching_candidate_cannot_be_pattern_source"
        if pattern.status == "rejected":
            block_reason = "rejected_candidate_cannot_be_pattern_source"
        return _blocked_pattern_application(
            pattern=None,
            pattern_id=pattern.candidate_id,
            subject_kind="teaching_candidate",
            block_reason=block_reason,
            requested_use=requested_label,
        )

    if source_memories is None:
        source_memories = {}

    memory_map = _normalize_pattern_source_memories(source_memories)

    if not pattern.source_memory_ids:
        return _blocked_pattern_application(
            pattern=pattern,
            block_reason="pattern_requires_source_memory_ids",
            requested_use=requested_label,
        )

    pattern_errors = validate_pattern_record(pattern)
    if pattern_errors:
        return _blocked_pattern_application(
            pattern=pattern,
            block_reason=pattern_errors[0],
            requested_use=requested_label,
        )

    if len(pattern.source_memory_ids) < pattern.minimum_confirmed_examples:
        return _blocked_pattern_application(
            pattern=pattern,
            block_reason="insufficient_confirmed_examples",
            requested_use=requested_label,
        )

    resolved_memories: list[MemoryRecord] = []
    for memory_id in pattern.source_memory_ids:
        memory = memory_map.get(memory_id)
        if memory is None:
            return _blocked_pattern_application(
                pattern=pattern,
                block_reason="unknown_source_memory_id",
                requested_use=requested_label,
            )
        source_error = _validate_pattern_source_memory(memory)
        if source_error is not None:
            return _blocked_pattern_application(
                pattern=pattern,
                block_reason=source_error,
                requested_use=requested_label,
                source_memory_count=len(resolved_memories),
                source_memory_policies=tuple(item.use_policy.value for item in resolved_memories),
                source_memory_confidence_labels=tuple(
                    item.confidence.value for item in resolved_memories
                ),
            )
        resolved_memories.append(memory)

    source_policies = tuple(item.use_policy.value for item in resolved_memories)
    source_confidences = tuple(item.confidence.value for item in resolved_memories)

    if requested_use is not None and requested_use is not pattern.use_policy:
        return _blocked_pattern_application(
            pattern=pattern,
            block_reason="requested_use_policy_mismatch",
            requested_use=requested_label,
            source_memory_count=len(resolved_memories),
            source_memory_policies=source_policies,
            source_memory_confidence_labels=source_confidences,
        )

    application_mode, allowed, block_reason = _resolve_pattern_application_mode(pattern)
    if not allowed:
        return _blocked_pattern_application(
            pattern=pattern,
            block_reason=block_reason or "pattern_application_blocked",
            application_mode=application_mode,
            requested_use=requested_label,
            source_memory_count=len(resolved_memories),
            source_memory_policies=source_policies,
            source_memory_confidence_labels=source_confidences,
        )

    return PatternApplicationContext(
        allowed=True,
        application_mode=application_mode,
        subject_kind="pattern_record",
        pattern_id=pattern.pattern_id,
        pattern_type=pattern.pattern_type,
        generalized_summary=pattern.generalized_summary,
        source_memory_ids=pattern.source_memory_ids,
        use_policy=pattern.use_policy.value,
        confidence=pattern.confidence.value,
        source_memory_count=len(resolved_memories),
        source_memory_policies=source_policies,
        source_memory_confidence_labels=source_confidences,
        provenance_source_type=pattern.provenance.source_type.value,
        block_reason=None,
        requested_use=requested_label,
    )


evaluate_pattern_application = build_pattern_application


def pattern_application_context_marker(application: PatternApplicationContext) -> str:
    return PATTERN_APPLICATION_CONTEXT_PREFIX + json.dumps(
        application.to_dict(),
        sort_keys=True,
    )


def parse_pattern_application_context(
    known_context: list[str] | tuple[str, ...],
) -> PatternApplicationContext | None:
    for item in known_context:
        if not isinstance(item, str) or not item.startswith(PATTERN_APPLICATION_CONTEXT_PREFIX):
            continue
        payload = json.loads(item[len(PATTERN_APPLICATION_CONTEXT_PREFIX) :])
        source_ids = payload.get("source_memory_ids") or []
        policies = payload.get("source_memory_policies") or []
        confidences = payload.get("source_memory_confidence_labels") or []
        return PatternApplicationContext(
            allowed=bool(payload.get("allowed")),
            application_mode=str(payload.get("application_mode") or APPLICATION_MODE_BLOCKED),
            subject_kind=str(payload.get("subject_kind") or "pattern_record"),
            pattern_id=str(payload.get("pattern_id") or "unknown"),
            pattern_type=payload.get("pattern_type"),
            generalized_summary=payload.get("generalized_summary"),
            source_memory_ids=tuple(str(value) for value in source_ids),
            use_policy=payload.get("use_policy"),
            confidence=payload.get("confidence"),
            source_memory_count=int(payload.get("source_memory_count") or 0),
            source_memory_policies=tuple(str(value) for value in policies),
            source_memory_confidence_labels=tuple(str(value) for value in confidences),
            provenance_source_type=payload.get("provenance_source_type"),
            block_reason=payload.get("block_reason"),
            requested_use=payload.get("requested_use"),
        )
    return None


def attach_pattern_application_context(
    intake: GoalIntakeResult,
    application: PatternApplicationContext,
) -> GoalIntakeResult:
    marker = pattern_application_context_marker(application)
    known_context = list(intake.known_context)
    if marker not in known_context:
        known_context.append(marker)
    return GoalIntakeResult(
        raw_input=intake.raw_input,
        interpreted_goal=intake.interpreted_goal,
        goal_type=intake.goal_type,
        domain=intake.domain,
        expected_output=intake.expected_output,
        intake_id=intake.intake_id,
        created_at=intake.created_at,
        constraints=list(intake.constraints),
        known_context=known_context,
        missing_information=list(intake.missing_information),
        risk_hint=intake.risk_hint,
        memory_need=intake.memory_need,
        tool_need=intake.tool_need,
        clarification_required=intake.clarification_required,
    )


WORKING_MEMORY_CONTEXT_PREFIX = "working_memory_snapshot:"


@dataclass(frozen=True)
class WorkingMemoryContextHints:
    session_id: str
    hints: tuple[str, ...]
    context_label: str


def build_working_memory_context(snapshot) -> WorkingMemoryContextHints | None:
    """Build explicit temporary session hints from caller-supplied snapshot only."""
    if snapshot is None or getattr(snapshot, "item_count", 0) == 0:
        return None
    hints = tuple(
        f"temporary_session_context:{item.key}={item.value_summary}"
        for item in snapshot.active_items
    )
    return WorkingMemoryContextHints(
        session_id=snapshot.session_id,
        hints=hints,
        context_label=snapshot.context_label,
    )


def working_memory_context_marker(hints: WorkingMemoryContextHints) -> str:
    return (
        f"{WORKING_MEMORY_CONTEXT_PREFIX}"
        f"session={hints.session_id}:count={len(hints.hints)}:"
        f"label={hints.context_label}"
    )


def attach_working_memory_snapshot(
    intake: GoalIntakeResult,
    snapshot,
) -> GoalIntakeResult:
    """Attach explicit working-memory snapshot marker; inert unless snapshot supplied."""
    hints = build_working_memory_context(snapshot)
    if hints is None:
        return intake
    marker = working_memory_context_marker(hints)
    known_context = list(intake.known_context)
    if marker not in known_context:
        known_context.append(marker)
    for hint in hints.hints:
        if hint not in known_context:
            known_context.append(hint)
    return GoalIntakeResult(
        raw_input=intake.raw_input,
        interpreted_goal=intake.interpreted_goal,
        goal_type=intake.goal_type,
        domain=intake.domain,
        expected_output=intake.expected_output,
        intake_id=intake.intake_id,
        created_at=intake.created_at,
        constraints=list(intake.constraints),
        known_context=known_context,
        missing_information=list(intake.missing_information),
        risk_hint=intake.risk_hint,
        memory_need=intake.memory_need,
        tool_need=intake.tool_need,
        clarification_required=intake.clarification_required,
    )
