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
# =========================================================

from core.contracts.v4.provider import ProviderRequest
from core.contracts.v4.provider_config import ProviderConfig
from core.contracts.v4.reasoning import GoalIntakeResult, V4_GOAL_TYPES
from core.services.v4.baseline_intent_resolver import resolve_baseline_intent
from core.services.v4.goal_intake_analyzer import normalize_text
from core.services.v4.reasoning_provider import (
    FakeReasoningProvider,
    ReasoningProviderBase,
    invoke_reasoning_provider,
)
from core.services.v4.reasoning_provider_runtime import invoke_configured_reasoning_provider

SEMANTIC_INTAKE_OUTPUT_CONTRACT = "GoalIntakeResult"

BASELINE_INTAKE_METADATA: dict[str, dict[str, object]] = {
    "greeting": {
        "interpreted_goal": "Handle greeting intent pending verified response source.",
        "domain": "conversation",
        "expected_output": "greeting_response",
        "risk_hint": "read",
        "memory_need": False,
        "tool_need": False,
        "clarification_required": False,
    },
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
        "casual_answer",
    }
)

BASELINE_CONVERSATIONAL_INTENT_TYPES = frozenset(
    {
        "greeting",
        "identity",
        "capabilities",
        "status_request",
    }
)

BASELINE_PREEMPTED_ANALYZER_GOAL_TYPES = frozenset(
    {
        "uncertain",
        "casual_answer",
    }
)


def apply_semantic_intake(
    raw_input: str,
    intake: GoalIntakeResult,
    *,
    provider: ReasoningProviderBase | None = None,
    config: ProviderConfig | None = None,
    http_post=None,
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

    return apply_baseline_semantic_intake(raw_input, intake)


def apply_baseline_semantic_intake(
    raw_input: str,
    intake: GoalIntakeResult,
) -> GoalIntakeResult:
    baseline_type = resolve_baseline_intent(raw_input)
    if (
        baseline_type in BASELINE_CONVERSATIONAL_INTENT_TYPES
        and intake.goal_type in BASELINE_PREEMPTED_ANALYZER_GOAL_TYPES
    ):
        return build_baseline_intake(raw_input, baseline_type, fallback=intake)

    if intake.goal_type in WORKFLOW_GOAL_TYPES:
        return intake

    if baseline_type is None:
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


def semantic_intake_source_label(*, used_fallback: bool, provider_status: str) -> str:
    if provider_status == "success" and not used_fallback:
        return "reasoning provider"
    return "structural baseline routing fallback"
