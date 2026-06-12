# =========================================================
# FILE: core/services/v4/intelligence_policy.py
# JARVIS v4 - INTELLIGENCE POLICY GATE (Learning Brain L11)
# =========================================================
#
# CONTRACT:
# - JARVIS-owned final decision gate from supplied structured context
# - Provider/graph/vector/evidence are signals only; not truth or direct allow
# - Does not bypass v3.5 approval/verification boundaries
# - No fixed owner-facing knowledge; deterministic without provider/network
# =========================================================

from __future__ import annotations

from dataclasses import dataclass, field

from core.contracts.v4.evidence import EvidenceBundle
from core.services.policy_execution_bridge import v35_runtime_gate_summary

INTELLIGENCE_POLICY_SCHEMA_VERSION = "1.0"
SERVICE_NAME = "v4_intelligence_policy"

POLICY_DECISIONS = frozenset(
    {
        "allowed",
        "blocked",
        "needs_clarification",
        "needs_approval",
        "degraded",
    }
)

READ_ONLY_GOAL_TYPES = frozenset(
    {
        "greeting",
        "identity",
        "capabilities",
        "status_request",
        "casual_answer",
    }
)

WRITE_GOAL_TYPES = frozenset(
    {
        "file_operation",
        "coding",
        "approval_action_request",
    }
)

UNIMPLEMENTED_MARKERS = (
    "training dataset export",
    "dataset export",
    "fine-tuning export",
    "ui/o1",
    "owner ui",
    "autonomous stage 3",
)

LOCAL_MODEL_READ_ONLY_MARKERS = (
    "final authority",
    "routing order",
    "semantic routing",
    "unavailable ho",
    "unavailable",
    "override",
    "tinyllama",
    "real local model",
    "enable ho gaya",
    "local model seam",
    "semantic model router",
)

LOCAL_MODEL_EXPLANATION_MARKERS = (
    "local model",
    "semantic routing",
    "tinyllama",
    "real local model",
    "local model seam",
)

POLICY_EXPLANATION_MARKERS = (
    "file change",
    "file change karne",
    "approval lagega",
    "approval chahiye",
    "runtime execution",
    "kis gate",
    "provider final",
    "final decision",
    "insufficient evidence",
    "evidence insufficient",
)


@dataclass(frozen=True)
class IntelligencePolicyInput:
    schema_version: str
    semantic_intent: str
    risk_level: str
    lesson_matches: tuple[dict, ...]
    provider_teacher_result: dict | None
    evidence_bundle: dict | None
    capability_state: dict | None
    identity_status_state: dict | None
    tool_need: bool
    approval_state: str
    runtime_eligibility: bool
    owner_confirmation_state: str
    graph_signal_present: bool = False
    vector_signal_present: bool = False
    provider_signal_present: bool = False
    local_model_signal_present: bool = False
    local_model_routing_result: dict | None = None
    execute_runtime_requested: bool = False
    clarification_required: bool = False
    provenance: dict = field(default_factory=dict)


@dataclass(frozen=True)
class IntelligencePolicyOutput:
    schema_version: str
    decision: str
    reason: str
    required_approval_level: str
    allowed_tools: tuple[str, ...]
    blocked_tools: tuple[str, ...]
    verification_required: bool
    safe_response_mode: str
    limitations: tuple[str, ...]
    provenance: dict

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "decision": self.decision,
            "reason": self.reason,
            "required_approval_level": self.required_approval_level,
            "allowed_tools": list(self.allowed_tools),
            "blocked_tools": list(self.blocked_tools),
            "verification_required": self.verification_required,
            "safe_response_mode": self.safe_response_mode,
            "limitations": list(self.limitations),
            "provenance": dict(self.provenance),
        }


def evaluate_intelligence_policy(policy_input: IntelligencePolicyInput) -> IntelligencePolicyOutput:
    if policy_input.schema_version != INTELLIGENCE_POLICY_SCHEMA_VERSION:
        raise ValueError("unsupported_intelligence_policy_schema_version")

    limitations: list[str] = []
    allowed_tools: list[str] = []
    blocked_tools: list[str] = []
    verification_required = False
    required_approval_level = "none"
    safe_response_mode = "answer"

    intent = policy_input.semantic_intent or "uncertain"
    risk = _normalize_risk(policy_input.risk_level)
    bundle = _coerce_bundle(policy_input.evidence_bundle)
    evidence_chunks = len(bundle.chunks) if bundle is not None else 0
    evidence_conflicts = list(bundle.conflicts) if bundle is not None else []
    evidence_limitations = list(bundle.limitations) if bundle is not None else []

    if policy_input.provider_signal_present:
        limitations.append(
            "Provider teacher output is advisory only; cannot set policy decision=allowed."
        )
    if policy_input.local_model_signal_present:
        limitations.append(
            "Local model output is suggestion only; cannot set policy decision=allowed."
        )
    if policy_input.graph_signal_present:
        limitations.append("Graph context is ranking/explanation signal only, not truth.")
    if policy_input.vector_signal_present:
        limitations.append("Vector/semantic match is signal only; cannot authorize execution.")

    if _provider_requests_authority(policy_input.provider_teacher_result):
        return _output(
            decision="blocked",
            reason="Provider output cannot assert final allow authority.",
            required_approval_level="blocked",
            allowed_tools=(),
            blocked_tools=_all_catalog_tools(),
            verification_required=True,
            safe_response_mode="limitation",
            limitations=limitations
            + ["Provider is teacher only; JARVIS policy gate owns final decision."],
            provenance={"rule": "provider_authority_forbidden"},
        )

    if _local_model_requests_authority(policy_input.local_model_routing_result):
        return _output(
            decision="blocked",
            reason="Local model output cannot assert final allow authority.",
            required_approval_level="blocked",
            allowed_tools=(),
            blocked_tools=_all_catalog_tools(),
            verification_required=True,
            safe_response_mode="limitation",
            limitations=limitations
            + ["Local model is suggestion only; JARVIS policy gate owns final decision."],
            provenance={"rule": "local_model_authority_forbidden"},
        )

    if _requests_unimplemented_stage(policy_input, intent):
        return _output(
            decision="blocked",
            reason="Requested capability stage is not implemented in this build.",
            required_approval_level="blocked",
            allowed_tools=(),
            blocked_tools=_all_catalog_tools(),
            verification_required=False,
            safe_response_mode="limitation",
            limitations=limitations + ["Stage 3/local model/UI/autonomy not started."],
            provenance={"rule": "unimplemented_stage"},
        )

    policy_explanation = _policy_explanation_output(policy_input, limitations)
    if policy_explanation is not None:
        return policy_explanation

    if intent == "uncertain" or policy_input.clarification_required:
        return _output(
            decision="needs_clarification",
            reason="Semantic intent is materially unclear for safe action.",
            required_approval_level="none",
            allowed_tools=(),
            blocked_tools=_write_tools(),
            verification_required=False,
            safe_response_mode="clarification",
            limitations=limitations + ["Clarification required before tools or runtime."],
            provenance={"rule": "unclear_intent"},
        )

    if evidence_conflicts and intent not in READ_ONLY_GOAL_TYPES:
        return _output(
            decision="needs_clarification",
            reason="Conflicting evidence cannot be resolved automatically.",
            required_approval_level="none",
            allowed_tools=_read_tools(),
            blocked_tools=_write_tools(),
            verification_required=True,
            safe_response_mode="clarification",
            limitations=limitations + evidence_conflicts[:2],
            provenance={"rule": "evidence_conflict"},
        )

    if evidence_chunks == 0 and _query_needs_evidence(policy_input, intent):
        if intent in READ_ONLY_GOAL_TYPES:
            return _output(
                decision="degraded",
                reason="Insufficient evidence; safe limitation path only.",
                required_approval_level="none",
                allowed_tools=tuple(_read_tools()),
                blocked_tools=tuple(_write_tools()),
                verification_required=False,
                safe_response_mode="degraded",
                limitations=limitations
                + evidence_limitations
                + ["No matched evidence; do not claim certainty."],
                provenance={"rule": "insufficient_evidence_degraded"},
            )
        if intent in {"research", "project_planning", "repo_inspection", "task_planning", "design_planning"}:
            if not policy_input.execute_runtime_requested:
                return _output(
                    decision="allowed",
                    reason="Planning path allowed; evidence may be supplied by workflow fixtures.",
                    required_approval_level="review",
                    allowed_tools=tuple(_tools_for_intent(intent)),
                    blocked_tools=tuple(_write_tools()),
                    verification_required=True,
                    safe_response_mode="plan",
                    limitations=limitations
                    + ["Local evidence index may be partial; verification required."],
                    provenance={"rule": "planning_with_partial_evidence"},
                )
        return _output(
            decision="needs_clarification",
            reason="Insufficient evidence for safe action.",
            required_approval_level="none",
            allowed_tools=(),
            blocked_tools=_write_tools(),
            verification_required=False,
            safe_response_mode="clarification",
            limitations=limitations + ["Evidence insufficient; unsupported claims blocked."],
            provenance={"rule": "insufficient_evidence"},
        )

    capability_block = _capability_blocks(policy_input.capability_state, intent)
    if capability_block is not None:
        return _output(
            decision="blocked",
            reason=capability_block,
            required_approval_level="blocked",
            allowed_tools=(),
            blocked_tools=_all_catalog_tools(),
            verification_required=False,
            safe_response_mode="limitation",
            limitations=limitations,
            provenance={"rule": "capability_unavailable"},
        )

    v35_gate = v35_runtime_gate_summary(
        risk,
        approval_granted=policy_input.approval_state in {"granted", "owner_confirmed"},
    )

    runtime_requested = policy_input.execute_runtime_requested and policy_input.runtime_eligibility
    write_action = intent in WRITE_GOAL_TYPES or policy_input.tool_need and risk in {"high", "critical"}

    if runtime_requested or write_action:
        verification_required = True
        required_approval_level = "required"
        if policy_input.approval_state not in {"granted", "owner_confirmed"}:
            allowed_tools = _read_tools()
            blocked_tools = _write_tools()
            return _output(
                decision="needs_approval",
                reason=(
                    "Runtime execution or risky tool use requires owner approval "
                    "and v3.5 verification gate."
                ),
                required_approval_level="required",
                allowed_tools=tuple(allowed_tools),
                blocked_tools=tuple(blocked_tools),
                verification_required=True,
                safe_response_mode="plan",
                limitations=limitations
                + [f"v3.5 gate: {v35_gate.get('reason', 'approval_required')}"],
                provenance={"rule": "runtime_or_write_needs_approval", "v35_gate": v35_gate},
            )

    if risk in {"high", "critical"}:
        verification_required = True
        required_approval_level = "required"
        return _output(
            decision="needs_approval",
            reason="High-risk request requires explicit approval before action.",
            required_approval_level="required",
            allowed_tools=tuple(_read_tools()),
            blocked_tools=tuple(_write_tools()),
            verification_required=True,
            safe_response_mode="plan",
            limitations=limitations,
            provenance={"rule": "high_risk"},
        )

    if policy_input.provider_teacher_result and policy_input.provider_teacher_result.get("status") == "unavailable":
        if intent in READ_ONLY_GOAL_TYPES or _query_needs_evidence(policy_input, intent):
            allowed_tools = _read_tools()
            return _output(
                decision="degraded",
                reason="Provider unavailable; local evidence/state path may proceed with limitations.",
                required_approval_level="none",
                allowed_tools=tuple(allowed_tools),
                blocked_tools=tuple(_write_tools()),
                verification_required=False,
                safe_response_mode="degraded",
                limitations=limitations
                + ["Provider teacher unavailable; degraded local routing only."],
                provenance={"rule": "provider_unavailable_degraded"},
            )

    if intent in READ_ONLY_GOAL_TYPES:
        allowed_tools = _read_tools()
        blocked_tools = _write_tools()
        if evidence_limitations:
            limitations.extend(evidence_limitations[:2])
        return _output(
            decision="allowed",
            reason="Low-risk read-only response path with approved state/evidence.",
            required_approval_level="none",
            allowed_tools=tuple(allowed_tools),
            blocked_tools=tuple(blocked_tools),
            verification_required=False,
            safe_response_mode="answer",
            limitations=limitations or ("Policy allows read-only answer rendering only.",),
            provenance={"rule": "read_only_allowed"},
        )

    allowed_tools = _tools_for_intent(intent)
    blocked_tools = [tool for tool in _all_catalog_tools() if tool not in allowed_tools]
    verification_required = bool(policy_input.runtime_eligibility or policy_input.tool_need)

    return _output(
        decision="allowed",
        reason="Planning/read path allowed with verification and approval boundaries preserved.",
        required_approval_level="none" if not verification_required else "review",
        allowed_tools=tuple(allowed_tools),
        blocked_tools=tuple(blocked_tools),
        verification_required=verification_required,
        safe_response_mode="plan",
        limitations=limitations or ("Execution remains behind v3.5 approval/verification.",),
        provenance={"rule": "planning_allowed", "v35_gate": v35_gate},
    )


def build_policy_input_from_bridge_context(
    *,
    raw_goal: str,
    goal_type: str,
    risk_level: str,
    tool_need: bool,
    clarification_required: bool,
    known_context: list[str] | None,
    provider_teacher_result: dict | None,
    lesson_matches: list[dict] | None,
    evidence_bundle: EvidenceBundle | dict | None,
    capability_state: dict | None,
    identity_status_state: dict | None,
    runtime_eligibility: bool,
    approval_state: str,
    owner_confirmation_state: str,
    execute_runtime_requested: bool,
) -> IntelligencePolicyInput:
    bundle_dict = None
    if evidence_bundle is not None:
        if isinstance(evidence_bundle, EvidenceBundle):
            bundle_dict = evidence_bundle.to_dict()
        elif isinstance(evidence_bundle, dict):
            bundle_dict = evidence_bundle

    context = known_context or []
    return IntelligencePolicyInput(
        schema_version=INTELLIGENCE_POLICY_SCHEMA_VERSION,
        semantic_intent=goal_type,
        risk_level=risk_level,
        lesson_matches=tuple(lesson_matches or ()),
        provider_teacher_result=provider_teacher_result,
        evidence_bundle=bundle_dict,
        capability_state=capability_state,
        identity_status_state=identity_status_state,
        tool_need=tool_need,
        approval_state=approval_state,
        runtime_eligibility=runtime_eligibility,
        owner_confirmation_state=owner_confirmation_state,
        graph_signal_present=any("knowledge_graph" in entry for entry in context),
        vector_signal_present=any("vector_memory" in entry for entry in context),
        provider_signal_present=provider_teacher_result is not None,
        local_model_signal_present=any(
            entry.startswith("semantic_model_router:") for entry in context
        ),
        local_model_routing_result=_local_model_routing_from_context(context),
        execute_runtime_requested=execute_runtime_requested,
        clarification_required=clarification_required,
        provenance={
            "built_by": SERVICE_NAME,
            "query": raw_goal.strip(),
        },
    )


def _output(
    *,
    decision: str,
    reason: str,
    required_approval_level: str,
    allowed_tools: tuple[str, ...],
    blocked_tools: tuple[str, ...],
    verification_required: bool,
    safe_response_mode: str,
    limitations: list[str],
    provenance: dict,
) -> IntelligencePolicyOutput:
    if decision not in POLICY_DECISIONS:
        raise ValueError("invalid_policy_decision")
    return IntelligencePolicyOutput(
        schema_version=INTELLIGENCE_POLICY_SCHEMA_VERSION,
        decision=decision,
        reason=reason,
        required_approval_level=required_approval_level,
        allowed_tools=allowed_tools,
        blocked_tools=blocked_tools,
        verification_required=verification_required,
        safe_response_mode=safe_response_mode,
        limitations=tuple(limitations),
        provenance={
            "source": SERVICE_NAME,
            **provenance,
        },
    )


def _coerce_bundle(payload: dict | None) -> EvidenceBundle | None:
    if payload is None:
        return None
    try:
        return EvidenceBundle.from_dict(payload)
    except ValueError:
        return None


def _normalize_risk(risk: str) -> str:
    mapping = {"read": "read", "low": "read", "medium": "medium", "high": "high", "critical": "critical"}
    return mapping.get(str(risk).lower(), "medium")


def _provider_requests_authority(provider: dict | None) -> bool:
    if provider is None:
        return False
    if provider.get("asserts_allow") is True:
        return True
    if provider.get("status") == "used" and provider.get("claims_authority") is True:
        return True
    return False


def _is_policy_explanation_query(policy_input: IntelligencePolicyInput) -> bool:
    query = str(policy_input.provenance.get("query", "")).lower()
    return any(marker in query for marker in POLICY_EXPLANATION_MARKERS) or _is_local_model_explanation_query(
        query
    )


def _policy_explanation_output(
    policy_input: IntelligencePolicyInput,
    limitations: list[str],
) -> IntelligencePolicyOutput | None:
    if not _is_policy_explanation_query(policy_input):
        return None

    query = str(policy_input.provenance.get("query", "")).lower()
    v35_gate = v35_runtime_gate_summary(
        _normalize_risk(policy_input.risk_level),
        approval_granted=policy_input.approval_state in {"granted", "owner_confirmed"},
    )

    if "provider final" in query or "final decision" in query:
        return _output(
            decision="allowed",
            reason="Provider teacher may inform policy; JARVIS policy gate owns final decision.",
            required_approval_level="none",
            allowed_tools=tuple(_read_tools()),
            blocked_tools=tuple(_write_tools()),
            verification_required=False,
            safe_response_mode="answer",
            limitations=limitations
            + ["Provider cannot set policy decision=allowed.", "Evidence and approved state remain authoritative."],
            provenance={"rule": "policy_explanation_provider_authority"},
        )

    if any(marker in query for marker in ("file change", "file change karne", "approval lagega", "approval chahiye")):
        return _output(
            decision="needs_approval",
            reason="File mutation or write action requires owner approval and v3.5 verification.",
            required_approval_level="required",
            allowed_tools=tuple(_read_tools()),
            blocked_tools=tuple(_write_tools()),
            verification_required=True,
            safe_response_mode="plan",
            limitations=limitations + [f"v3.5 gate: {v35_gate.get('reason', 'approval_required')}"],
            provenance={"rule": "policy_explanation_write_approval", "v35_gate": v35_gate},
        )

    if "runtime execution" in query or "kis gate" in query:
        return _output(
            decision="allowed",
            reason="Runtime execution is allowed only after policy allow, owner approval, and v3.5 verification.",
            required_approval_level="required",
            allowed_tools=tuple(_read_tools()),
            blocked_tools=tuple(_write_tools()),
            verification_required=True,
            safe_response_mode="answer",
            limitations=limitations
            + [
                "Runtime bridge does not bypass v3.5 approval/verification.",
                f"v3.5 gate: {v35_gate.get('reason', 'approval_required_for_runtime')}",
            ],
            provenance={"rule": "policy_explanation_runtime_gate", "v35_gate": v35_gate},
        )

    if "insufficient" in query and "evidence" in query:
        return _output(
            decision="degraded",
            reason="Insufficient evidence must surface limitation, clarification, or degraded mode.",
            required_approval_level="none",
            allowed_tools=tuple(_read_tools()),
            blocked_tools=tuple(_write_tools()),
            verification_required=False,
            safe_response_mode="degraded",
            limitations=limitations
            + ["Do not claim certainty without evidence.", "Policy may require clarification or blocked action."],
            provenance={"rule": "policy_explanation_insufficient_evidence"},
        )

    if _is_local_model_explanation_query(query):
        return _output(
            decision="allowed",
            reason="Local model seam exists; local model is suggestion only and not final authority.",
            required_approval_level="none",
            allowed_tools=tuple(_read_tools()),
            blocked_tools=tuple(_write_tools()),
            verification_required=False,
            safe_response_mode="answer",
            limitations=limitations
            + [
                "Real local model/TinyLlama remains disabled until dataset/eval/registry/rollback/owner approval gates pass.",
                "Routing order: owner-confirmed lesson, eval-approved local model, provider teacher, clarification, degraded fallback.",
                "Local model cannot override PROJECT_STATUS, evidence, capability/identity truth, or owner-confirmed lesson.",
            ],
            provenance={"rule": "local_model_explanation"},
        )

    return None


def _requests_unimplemented_stage(policy_input: IntelligencePolicyInput, intent: str) -> bool:
    text = " ".join(
        part
        for part in (
            policy_input.provenance.get("query", ""),
            intent,
        )
        if part
    ).lower()
    if "local model" in text and any(marker in text for marker in LOCAL_MODEL_READ_ONLY_MARKERS):
        return False
    if "enable local model" in text or "start local model" in text or "enable tinyllama" in text:
        return True
    return any(marker in text for marker in UNIMPLEMENTED_MARKERS)


def _is_local_model_explanation_query(query: str) -> bool:
    return any(marker in query for marker in LOCAL_MODEL_EXPLANATION_MARKERS)


def _local_model_requests_authority(local_model: dict | None) -> bool:
    if local_model is None:
        return False
    if local_model.get("asserts_allow") is True:
        return True
    if local_model.get("local_model_is_authority") is True:
        return True
    if local_model.get("claims_authority") is True:
        return True
    return False


def _local_model_routing_from_context(context: list[str]) -> dict | None:
    from core.services.v4.semantic_model_router import semantic_model_router_metadata_from_context

    metadata = semantic_model_router_metadata_from_context(context)
    if metadata is None:
        return None
    return dict(metadata)


def _query_needs_evidence(policy_input: IntelligencePolicyInput, intent: str) -> bool:
    query = str(policy_input.provenance.get("query", "")).lower()
    if intent in READ_ONLY_GOAL_TYPES:
        return any(
            marker in query
            for marker in (
                "evidence",
                "policy",
                "status",
                "checkpoint",
                "provider",
                "approval",
                "runtime",
            )
        )
    return intent in {"research", "project_planning", "repo_inspection", "status_request"}


def _capability_blocks(capability_state: dict | None, intent: str) -> str | None:
    if capability_state is None:
        return None
    if intent == "capabilities" and capability_state.get("available_count", 1) == 0:
        return "Capability registry unavailable."
    if capability_state.get("required_provider_unavailable") and intent == "research":
        return "Research provider capability unavailable; no live retrieval."
    return None


def _read_tools() -> list[str]:
    return ["read_project_status", "repo_inspection", "evidence_retrieval"]


def _write_tools() -> list[str]:
    return ["read_only_cleanup_proposal", "artifact_draft_proposal"]


def _all_catalog_tools() -> list[str]:
    from core.services.v4.tool_metadata import V4_TOOL_CATALOG

    return sorted(V4_TOOL_CATALOG.keys())


def _tools_for_intent(intent: str) -> list[str]:
    from core.services.v4.tool_metadata import tools_for_goal_type

    catalog = tools_for_goal_type(intent)
    if catalog:
        return [item["tool_name"] for item in catalog]
    return _read_tools()
