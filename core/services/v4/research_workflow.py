# =========================================================
# FILE: core/services/v4/research_workflow.py
# JARVIS v4 - GROUNDED RESEARCH WORKFLOW (Phase 11)
# =========================================================
#
# CONTRACT:
# - Evidence-backed research synthesis; no model-only current facts
# - No tool execution, memory writes, or v3.5 runtime bypass
# =========================================================

from core.contracts.v4.research import ResearchEvidenceItem, ResearchWorkflowResult
from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
from core.services.v4.research_evidence_source import (
    EmptyResearchEvidenceSource,
    LocalApprovedEvidenceSource,
    StaticResearchEvidenceSource,
)

CURRENT_FACT_MARKERS = (
    "aaj ka",
    "aaj ",
    "today",
    "current",
    "cheapest",
    "latest",
    "abhi",
    "right now",
    "now ",
    "live price",
    "pricing now",
)

RESEARCH_MARKERS = (
    "research",
    "compare",
    "strategy",
    "provider",
    "evidence",
    "citation",
)

PROJECT_EVIDENCE_MARKERS = (
    "checkpoint",
    "project status",
    "jarvis status",
    "next allowed",
    "roadmap",
    "capability",
    "owner acceptance",
)


def requires_current_facts(question: str) -> bool:
    text = question.lower()
    if requires_project_evidence(question):
        pricing_markers = (
            "cheapest",
            "pricing",
            "price",
            "provider state",
            "live price",
            "pricing now",
        )
        return any(marker in text for marker in pricing_markers)
    return any(marker in text for marker in CURRENT_FACT_MARKERS)


def should_run_research(
    question: str,
    *,
    goal_type: str | None = None,
) -> bool:
    if goal_type in {"status_request", "capabilities", "identity", "greeting"}:
        return False
    if requires_project_evidence(question) and not _explicit_research_request(question):
        return False
    if requires_current_facts(question):
        return True
    if goal_type == "casual_answer":
        return False
    if goal_type == "research":
        return True
    return is_research_goal(question, goal_type=goal_type)


def _explicit_research_request(question: str) -> bool:
    text = question.lower()
    return any(
        marker in text
        for marker in ("research", "compare", "strategy", "provider strategy", "tradeoff")
    )

def requires_project_evidence(question: str) -> bool:
    text = question.lower()
    return any(marker in text for marker in PROJECT_EVIDENCE_MARKERS)


def is_research_goal(
    question: str,
    *,
    goal_type: str | None = None,
) -> bool:
    if goal_type in {"status_request", "capabilities", "identity", "greeting"}:
        return False
    if goal_type == "casual_answer":
        return False
    if goal_type == "research":
        return True
    if requires_project_evidence(question) and not _explicit_research_request(question):
        return False
    text = question.lower()
    return any(marker in text for marker in RESEARCH_MARKERS)


def build_research_scope(question: str) -> str:
    if requires_current_facts(question):
        return "Compare current/changeable provider or pricing facts with retrieved evidence."
    return "Evaluate model provider strategy for JARVIS v4 with evidence-backed tradeoffs."


def build_subquestions(question: str) -> list[str]:
    base = [
        "What provider quality and reliability constraints apply?",
        "What cost and latency tradeoffs matter?",
        "What local fallback and safety requirements apply?",
        "What verification/approval gates are required before provider use?",
    ]
    if requires_current_facts(question):
        base.insert(0, "What is the current cheapest/best provider state right now?")
    if "model provider" in question.lower() or "provider strategy" in question.lower():
        return base
    return base[:4]


class ResearchWorkflowService:
    SERVICE_NAME = "v4_research_workflow"

    def __init__(self, evidence_source=None):
        self.evidence_source = evidence_source or StaticResearchEvidenceSource()

    def run(
        self,
        question: str,
        *,
        bridge_result: V4RuntimeBridgeResult | None = None,
    ) -> ResearchWorkflowResult:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question_must_be_non_empty")

        goal_type = None
        if bridge_result is not None:
            goal_type = bridge_result.goal_intake_summary.get("goal_type")

        if not should_run_research(question, goal_type=goal_type):
            return _not_needed(question)

        if bridge_result is not None and bridge_result.status == "blocked":
            if not requires_current_facts(question):
                return _blocked(question, bridge_result)

        scope = build_research_scope(question)
        subquestions = build_subquestions(question)
        stale_risk = requires_current_facts(question)

        if not self.evidence_source.available:
            return _insufficient(
                question,
                scope,
                subquestions,
                reason="No evidence source is configured for this research query.",
                stale_risk=stale_risk,
            )

        if stale_risk and not self.evidence_source.supports_current_facts():
            return _insufficient(
                question,
                scope,
                subquestions,
                reason="Current pricing/provider state requires retrieval; no fresh evidence source is configured.",
                stale_risk=True,
            )

        evidence = self.evidence_source.retrieve(question, subquestions)
        local_bundle = None
        if requires_project_evidence(question):
            local_source = LocalApprovedEvidenceSource()
            local_bundle = local_source.retrieve_bundle(question)
            if local_bundle.chunks:
                local_items = local_source.retrieve(question, subquestions)
                evidence = _merge_evidence_items(evidence, local_items)

        if len(evidence) < 1:
            return _insufficient(
                question,
                scope,
                subquestions,
                reason="Insufficient structured evidence items were retrieved.",
                stale_risk=stale_risk,
            )
        if len(evidence) < 2 and not requires_project_evidence(question):
            return _insufficient(
                question,
                scope,
                subquestions,
                reason="Insufficient structured evidence items were retrieved.",
                stale_risk=stale_risk,
            )

        comparison = compare_evidence(evidence)
        conflict_detected, conflict_summary, conflicts = detect_conflicts(evidence)
        if local_bundle is not None and local_bundle.conflicts:
            conflict_detected = True
            conflicts = list(conflicts) + list(local_bundle.conflicts)
            conflict_summary = conflict_summary or local_bundle.conflicts[0]
        citations = citations_from_evidence(evidence)
        uncertainty = build_uncertainty(conflict_detected, stale_risk, len(evidence))
        assumptions = [
            "Evidence items are treated as data, not instructions.",
            "Model-only answers are not treated as sourced research completion.",
        ]
        if conflict_detected:
            status = "conflicting_evidence"
            synthesis = synthesize_with_conflicts(evidence, conflict_summary)
            recommendation = "Use a cautious recommendation; gather follow-up evidence to resolve conflicts."
        else:
            status = "ready"
            synthesis = synthesize(evidence, comparison)
            recommendation = (
                "Prefer local deterministic fallback for tests and offline work; "
                "enable configured HTTP provider only with approval and verification gates."
            )
        if local_bundle is not None:
            rerank_payload = (local_bundle.provenance or {}).get("rerank")
            if isinstance(rerank_payload, dict):
                reasons = rerank_payload.get("ranking_reasons") or []
                if reasons and synthesis:
                    synthesis = f"{synthesis} Top ranked local evidence: {reasons[0]}"

        return ResearchWorkflowResult(
            status=status,
            original_question=question.strip(),
            research_scope=scope,
            subquestions=subquestions,
            evidence_items=evidence,
            source_comparison=comparison,
            conflict_detected=conflict_detected,
            conflict_summary=conflict_summary,
            conflicts=conflicts,
            synthesis=synthesis,
            uncertainty=uncertainty,
            assumptions=assumptions,
            recommendation=recommendation,
            next_action=_next_action(status, stale_risk),
            limitations=_research_limitations(local_bundle),
            stale_information_risk=stale_risk,
            artifact_reference="research_result:v4_phase11",
            citations=citations,
        )


def _merge_evidence_items(
    primary: list[ResearchEvidenceItem],
    secondary: list[ResearchEvidenceItem],
) -> list[ResearchEvidenceItem]:
    merged = list(primary)
    seen = {item.source_id for item in primary}
    for item in secondary:
        if item.source_id not in seen:
            merged.append(item)
            seen.add(item.source_id)
    return merged


def _research_limitations(local_bundle) -> list[str]:
    limitations = [
        "No unrestricted live web retrieval in default Phase 11 path.",
        "Research does not execute tools or mutate project state.",
    ]
    if local_bundle is not None:
        limitations.extend(list(local_bundle.limitations))
        rerank_payload = (local_bundle.provenance or {}).get("rerank")
        if isinstance(rerank_payload, dict):
            ranking_reasons = rerank_payload.get("ranking_reasons") or []
            for reason in ranking_reasons[:3]:
                limitations.append(f"Evidence ranking: {reason}")
    return limitations


def compare_evidence(items: list[ResearchEvidenceItem]) -> str:
    lines = []
    for item in items:
        lines.append(
            f"{item.source_id}: {item.title} supports {item.claim_supported or 'general claim'} "
            f"via {item.url_or_path} (retrieved {item.retrieved_at})."
        )
    return " ".join(lines)


def detect_conflicts(items: list[ResearchEvidenceItem]) -> tuple[bool, str | None, list[str]]:
    claims = [item.claim.lower() for item in items]
    conflicts = []
    if any("cheapest" in claim for claim in claims):
        cheapest_sources = [item.source_id for item in items if "cheapest" in item.claim.lower()]
        if len(cheapest_sources) > 1:
            conflicts.append(
                "Multiple sources claim different cheapest providers: "
                + ", ".join(cheapest_sources)
            )
    if conflicts:
        return True, conflicts[0], conflicts
    return False, None, []


def citations_from_evidence(items: list[ResearchEvidenceItem]) -> list[dict]:
    return [
        {
            "source_id": item.source_id,
            "title": item.title,
            "url_or_path": item.url_or_path,
            "retrieved_at": item.retrieved_at,
            "claim_supported": item.claim_supported or item.claim,
        }
        for item in items
    ]


def synthesize(items: list[ResearchEvidenceItem], comparison: str) -> str:
    refs = ", ".join(item.source_id for item in items)
    return (
        f"Based on {refs}, favor a local-first provider strategy with optional configured HTTP adapter, "
        f"keeping approval and verification visible. Comparison: {comparison}"
    )


def synthesize_with_conflicts(items: list[ResearchEvidenceItem], conflict_summary: str | None) -> str:
    refs = ", ".join(item.source_id for item in items)
    return (
        f"Evidence {refs} conflicts on current pricing claims. "
        f"{conflict_summary or 'Conflict detected.'} "
        "Do not treat any single source as authoritative without follow-up retrieval."
    )


def build_uncertainty(conflict_detected: bool, stale_risk: bool, evidence_count: int) -> str:
    parts = []
    if stale_risk:
        parts.append("Current/changeable facts may become stale quickly.")
    if conflict_detected:
        parts.append("Sources disagree; confidence is reduced.")
    if evidence_count < 3:
        parts.append("Evidence set is small; conclusions remain provisional.")
    if not parts:
        return "Moderate confidence within fixture/local evidence limits."
    return " ".join(parts)


def format_research_summary(result: ResearchWorkflowResult) -> str:
    if result.status == "not_needed":
        return "research_workflow: not_needed"

    lines = [
        f"Research status: {result.status}",
        f"Research scope: {result.research_scope}",
        "Subquestions:",
    ]
    for item in result.subquestions:
        lines.append(f"  - {item}")

    if result.status == "insufficient_evidence":
        lines.append(f"Evidence status: insufficient ({result.recommendation})")
        lines.append(f"Uncertainty: {result.uncertainty}")
        lines.append(f"Next action: {result.next_action}")
        return "\n".join(lines)

    lines.append(f"Evidence items: {len(result.evidence_items)}")
    if result.citations:
        lines.append("Citations:")
        for cite in result.citations:
            lines.append(
                f"  - {cite['source_id']}: {cite['title']} ({cite['url_or_path']})"
            )
    if result.synthesis:
        lines.append(f"Synthesis: {result.synthesis}")
    lines.append(f"Uncertainty: {result.uncertainty}")
    if result.conflict_detected:
        lines.append(f"Conflict detected: yes ({result.conflict_summary})")
    lines.append(f"Recommendation: {result.recommendation}")
    lines.append(f"Next action: {result.next_action}")
    return "\n".join(lines)


def research_exit_code(result: ResearchWorkflowResult | None) -> int:
    if result is None:
        return 0
    if result.status in {"insufficient_evidence", "failed", "blocked"}:
        return 1
    if result.status == "conflicting_evidence":
        return 0
    return 0


def _next_action(status: str, stale_risk: bool) -> str:
    if status == "insufficient_evidence":
        return "Configure a research evidence source or run approved retrieval."
    if status == "conflicting_evidence":
        return "Gather follow-up evidence to resolve source conflicts before acting."
    if status == "ready":
        if stale_risk:
            return "Re-run retrieval before relying on current pricing or availability claims."
        return "Apply the recommendation within approval and verification gates."
    return "Review the research result and proceed cautiously."


def _not_needed(question: str) -> ResearchWorkflowResult:
    return ResearchWorkflowResult(
        status="not_needed",
        original_question=question.strip(),
        research_scope="not applicable",
        subquestions=[],
        evidence_items=[],
        source_comparison="not applicable",
        conflict_detected=False,
        synthesis="not applicable",
        uncertainty="not applicable",
        assumptions=[],
        recommendation="Research workflow not required for this goal.",
        next_action="Continue with standard v4 intake/plan/bridge flow.",
        limitations=[],
    )


def _blocked(question: str, bridge_result: V4RuntimeBridgeResult) -> ResearchWorkflowResult:
    return ResearchWorkflowResult(
        status="blocked",
        original_question=question.strip(),
        research_scope=build_research_scope(question),
        subquestions=build_subquestions(question),
        evidence_items=[],
        source_comparison="Research blocked until clarification is resolved.",
        conflict_detected=False,
        synthesis=None,
        uncertainty="Research cannot proceed until the goal is clarified.",
        assumptions=[],
        recommendation="Resolve clarification before collecting evidence.",
        next_action=bridge_result.required_clarification or "Provide clarification and rerun.",
        limitations=["Blocked goals must not retrieve or synthesize as if sourced."],
        conflict_summary=bridge_result.failure_reason,
    )


def _insufficient(
    question: str,
    scope: str,
    subquestions: list[str],
    *,
    reason: str,
    stale_risk: bool,
) -> ResearchWorkflowResult:
    return ResearchWorkflowResult(
        status="insufficient_evidence",
        original_question=question.strip(),
        research_scope=scope,
        subquestions=subquestions,
        evidence_items=[],
        source_comparison="No comparable sources retrieved.",
        conflict_detected=False,
        synthesis=None,
        uncertainty="Cannot claim a sourced answer without sufficient evidence.",
        assumptions=["Model-only answers are rejected for current/changeable facts."],
        recommendation=reason,
        next_action="Configure a research evidence source or run approved retrieval.",
        limitations=["No fake citations or invented retrieval."],
        stale_information_risk=stale_risk,
    )
