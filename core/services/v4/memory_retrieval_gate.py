# =========================================================
# FILE: core/services/v4/memory_retrieval_gate.py
# JARVIS v4 - MEMORY RETRIEVAL DISCIPLINE GATE (Stage 2F S2F-M8)
# =========================================================
#
# CONTRACT:
# - Read-only retrieval filtering/ranking/explainability over ProjectMemoryStore
# - No answer generation, persistence, store mutation, or inject-all-memory
# - Uses S2F-M1..M7 foundations; deterministic lexical scoring only
# - No network, provider calls, or import-time side effects
# =========================================================

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from core.services.v4.evidence_citation_runtime import EvidenceCandidate
from core.services.v4.memory_conflict_dedupe_preview import build_conflict_dedupe_preview_report
from core.services.v4.project_memory_store import (
    ProjectMemoryAuthority,
    ProjectMemoryLifecycle,
    ProjectMemoryRecordEnvelope,
    ProjectMemoryStore,
)
from core.services.v4.temporal_awareness import (
    SystemTemporalClock,
    TemporalClock,
    TemporalState,
    parse_temporal_value,
)

_VALUE_PREVIEW_MAX = 120
_TOKEN_PATTERN = re.compile(r"[a-z0-9_]+", re.IGNORECASE)
_MIN_TOKEN_LEN = 2

_TRUTH_BLOCKED_AUTHORITIES = frozenset(
    {
        ProjectMemoryAuthority.PROVIDER_OUTPUT.value,
        ProjectMemoryAuthority.TOOL_OUTPUT.value,
        ProjectMemoryAuthority.INTERNET.value,
        ProjectMemoryAuthority.INFERRED.value,
        ProjectMemoryAuthority.UNKNOWN.value,
        "provider_output",
        "tool_output",
        "internet",
        "inferred",
        "unknown",
    }
)

_HISTORICAL_LIFECYCLES = frozenset(
    {
        ProjectMemoryLifecycle.SUPERSEDED.value,
        ProjectMemoryLifecycle.ARCHIVED.value,
    }
)

_NON_TRUTH_LIFECYCLES = frozenset(
    {
        ProjectMemoryLifecycle.CANDIDATE.value,
        ProjectMemoryLifecycle.REJECTED.value,
        ProjectMemoryLifecycle.NEEDS_REVIEW.value,
    }
)

_SALIENCE_BOOST = {
    "critical": 0.15,
    "high": 0.10,
    "medium": 0.05,
    "low": 0.0,
}

_AUTHORITY_RANK = {
    ProjectMemoryAuthority.OWNER.value: 100,
    ProjectMemoryAuthority.REPO.value: 90,
    ProjectMemoryAuthority.TEST.value: 85,
    ProjectMemoryAuthority.PROJECT_STATUS.value: 70,
    ProjectMemoryAuthority.ROADMAP.value: 60,
    ProjectMemoryAuthority.BLUEPRINT.value: 55,
    ProjectMemoryAuthority.AUDIT_DOC.value: 50,
    ProjectMemoryAuthority.TOOL_OUTPUT.value: 0,
    ProjectMemoryAuthority.PROVIDER_OUTPUT.value: 0,
    ProjectMemoryAuthority.INTERNET.value: 0,
    ProjectMemoryAuthority.INFERRED.value: 0,
    ProjectMemoryAuthority.UNKNOWN.value: 0,
}

_TEMPORAL_RANK = {
    TemporalState.CURRENT.value: 100,
    TemporalState.STALE.value: 50,
    TemporalState.EXPIRED.value: 0,
    TemporalState.FUTURE.value: 0,
    TemporalState.UNKNOWN.value: 0,
}


class RetrievalMode(str, Enum):
    TRUTH = "truth"
    HISTORICAL = "historical"
    AUDIT = "audit"
    CANDIDATE_REVIEW = "candidate_review"


class RetrievalScope(str, Enum):
    GLOBAL = "global"
    PROJECT = "project"
    SESSION = "session"
    OWNER_PREFERENCE = "owner_preference"
    TEMPORARY_TASK = "temporary_task"
    HISTORICAL_ONLY = "historical_only"
    FUTURE_DEFERRED = "future_deferred"


class RetrievalDecisionState(str, Enum):
    SELECTED = "selected"
    EXCLUDED = "excluded"
    NEEDS_REVIEW = "needs_review"
    BLOCKED = "blocked"


class RetrievalExclusionReason(str, Enum):
    NO_QUERY_MATCH = "no_query_match"
    OUT_OF_SCOPE = "out_of_scope"
    LIFECYCLE_NOT_ELIGIBLE = "lifecycle_not_eligible"
    AUTHORITY_NOT_ELIGIBLE = "authority_not_eligible"
    TEMPORAL_NOT_ELIGIBLE = "temporal_not_eligible"
    LOW_CONFIDENCE = "low_confidence"
    CONFLICT_BLOCKER = "conflict_blocker"
    CONTEXT_BUDGET_EXCEEDED = "context_budget_exceeded"
    CANDIDATE_ONLY = "candidate_only"
    MISSING_EVIDENCE = "missing_evidence"
    SAFETY_BLOCKED = "safety_blocked"


@dataclass
class RetrievalQuery:
    query_text: str
    scope: str = RetrievalScope.PROJECT.value
    mode: str = RetrievalMode.TRUTH.value
    max_records: int = 5
    max_evidence_refs: int = 10
    relevance_threshold: float = 0.1
    include_historical: bool = False
    include_candidates: bool = False
    require_evidence: bool = True
    metadata: dict = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RetrievalCandidateDecision:
    record_id: str
    state: str
    score: float
    reasons: list[str]
    exclusion_reasons: list[str]
    evidence_refs: list[str]
    authority: str
    lifecycle: str
    scope: str
    temporal_state: str
    confidence: float
    key: str
    value_preview: str
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RetrievalResult:
    result_id: str
    query: RetrievalQuery
    selected: list[RetrievalCandidateDecision] = field(default_factory=list)
    excluded: list[RetrievalCandidateDecision] = field(default_factory=list)
    needs_review: list[RetrievalCandidateDecision] = field(default_factory=list)
    blocked: list[RetrievalCandidateDecision] = field(default_factory=list)
    evidence_ref_count: int = 0
    summary: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "result_id": self.result_id,
            "query": self.query.as_dict(),
            "selected": [item.as_dict() for item in self.selected],
            "excluded": [item.as_dict() for item in self.excluded],
            "needs_review": [item.as_dict() for item in self.needs_review],
            "blocked": [item.as_dict() for item in self.blocked],
            "evidence_ref_count": self.evidence_ref_count,
            "summary": dict(self.summary),
            "metadata": dict(self.metadata),
        }

    def selected_record_ids(self) -> list[str]:
        return [item.record_id for item in self.selected]


def stable_retrieval_id(*parts: str) -> str:
    normalized = "|".join(str(part).strip() for part in parts if str(part).strip())
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return digest[:16]


def _datetime_to_iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    from core.services.v4.temporal_awareness import _datetime_to_iso as temporal_iso

    return temporal_iso(value)


def _resolve_generated_at(
    generated_at: datetime | str | None,
    clock: TemporalClock | None,
) -> datetime:
    parsed = parse_temporal_value(generated_at)
    if parsed is not None:
        return parsed
    if clock is not None:
        return clock.now()
    return SystemTemporalClock().now()


def _bounded_preview(value: str) -> str:
    compact = value.replace("\r\n", "\n").strip()
    if len(compact) <= _VALUE_PREVIEW_MAX:
        return compact
    return compact[: _VALUE_PREVIEW_MAX - 3] + "..."


def _record_temporal_state(record: ProjectMemoryRecordEnvelope) -> str:
    if not record.temporal_status:
        return TemporalState.UNKNOWN.value
    state = record.temporal_status.get("state")
    if state:
        return str(state)
    nested = record.temporal_status.get("temporal_status")
    if isinstance(nested, dict) and nested.get("state"):
        return str(nested.get("state"))
    return TemporalState.UNKNOWN.value


def tokenize_query(text: str) -> list[str]:
    tokens = _TOKEN_PATTERN.findall(text.lower())
    return sorted({token for token in tokens if len(token) >= _MIN_TOKEN_LEN})


def _metadata_tokens(metadata: dict) -> set[str]:
    tokens: set[str] = set()
    tags = metadata.get("tags")
    if isinstance(tags, (list, tuple)):
        for tag in tags:
            tokens.update(tokenize_query(str(tag)))
    salience = metadata.get("salience")
    if salience:
        tokens.update(tokenize_query(str(salience)))
    return tokens


def record_relevance_score(
    record: ProjectMemoryRecordEnvelope,
    query_tokens: list[str],
    *,
    mode: str = RetrievalMode.TRUTH.value,
    allow_empty_query: bool = False,
) -> float:
    if not query_tokens:
        if allow_empty_query and mode == RetrievalMode.AUDIT.value:
            return 0.01
        return 0.0

    haystack_tokens = set(tokenize_query(record.key))
    haystack_tokens.update(tokenize_query(record.value))
    haystack_tokens.update(tokenize_query(record.record_type))
    haystack_tokens.update(_metadata_tokens(record.metadata))

    if not haystack_tokens:
        return 0.0

    query_set = set(query_tokens)
    overlap = query_set & haystack_tokens
    if not overlap:
        return 0.0

    return round(len(overlap) / len(query_set), 6)


def authority_rank(authority: str) -> int:
    return _AUTHORITY_RANK.get(authority, 0)


def temporal_rank(temporal_state: str) -> int:
    return _TEMPORAL_RANK.get(temporal_state, 0)


def _safety_blocked(record: ProjectMemoryRecordEnvelope) -> bool:
    metadata = record.metadata or {}
    if str(metadata.get("safety_blocked", "")).lower() in {"true", "1", "yes"}:
        return True
    if str(metadata.get("permission_marker", "")).lower() in {"blocked", "denied", "forbidden"}:
        return True
    if str(metadata.get("safety_marker", "")).lower() in {"blocked", "denied", "forbidden"}:
        return True
    return False


def is_truth_eligible_record(
    record: ProjectMemoryRecordEnvelope,
    mode: str = RetrievalMode.TRUTH.value,
    require_evidence: bool = True,
) -> tuple[bool, list[str]]:
    exclusion_reasons: list[str] = []

    if mode == RetrievalMode.HISTORICAL.value:
        if record.lifecycle in _HISTORICAL_LIFECYCLES or record.metadata.get("historical"):
            return False, ["historical_context_not_truth"]
        return is_truth_eligible_record(record, mode=RetrievalMode.TRUTH.value, require_evidence=require_evidence)

    if mode == RetrievalMode.AUDIT.value:
        return True, []

    if record.lifecycle != ProjectMemoryLifecycle.CONFIRMED.value:
        exclusion_reasons.append(RetrievalExclusionReason.LIFECYCLE_NOT_ELIGIBLE.value)

    if record.authority in _TRUTH_BLOCKED_AUTHORITIES:
        exclusion_reasons.append(RetrievalExclusionReason.AUTHORITY_NOT_ELIGIBLE.value)

    if record.confidence < 0.5:
        exclusion_reasons.append(RetrievalExclusionReason.LOW_CONFIDENCE.value)

    temporal_state = _record_temporal_state(record)
    if temporal_state in {
        TemporalState.EXPIRED.value,
        TemporalState.FUTURE.value,
        TemporalState.UNKNOWN.value,
    }:
        exclusion_reasons.append(RetrievalExclusionReason.TEMPORAL_NOT_ELIGIBLE.value)

    if require_evidence and not record.evidence_ids:
        exclusion_reasons.append(RetrievalExclusionReason.MISSING_EVIDENCE.value)

    if _safety_blocked(record):
        exclusion_reasons.append(RetrievalExclusionReason.SAFETY_BLOCKED.value)

    if not record.can_answer_as_truth():
        if RetrievalExclusionReason.LIFECYCLE_NOT_ELIGIBLE.value not in exclusion_reasons:
            if record.lifecycle != ProjectMemoryLifecycle.CONFIRMED.value:
                pass
            elif record.authority in _TRUTH_BLOCKED_AUTHORITIES:
                pass
            elif record.confidence < 0.5:
                pass
            elif temporal_state in {
                TemporalState.EXPIRED.value,
                TemporalState.FUTURE.value,
                TemporalState.UNKNOWN.value,
            }:
                pass
            else:
                exclusion_reasons.append(RetrievalExclusionReason.LIFECYCLE_NOT_ELIGIBLE.value)

    return (not exclusion_reasons, sorted(set(exclusion_reasons)))


def is_historical_context_eligible(record: ProjectMemoryRecordEnvelope) -> bool:
    if record.lifecycle in _HISTORICAL_LIFECYCLES:
        return True
    if record.metadata.get("historical"):
        return True
    return False


def build_conflict_blocker_index(store: ProjectMemoryStore) -> dict[str, list[str]]:
    report = build_conflict_dedupe_preview_report(store=store)
    index: dict[str, list[str]] = {}
    for conflict in report.conflicts:
        if not conflict.blocked:
            continue
        for record_id in conflict.record_ids:
            index.setdefault(record_id, [])
            if conflict.conflict_id not in index[record_id]:
                index[record_id].append(conflict.conflict_id)
    for record_id in index:
        index[record_id] = sorted(index[record_id])
    return index


def _scope_matches(record: ProjectMemoryRecordEnvelope, query_scope: str) -> bool:
    normalized = query_scope.strip().lower()
    if normalized in {"", RetrievalScope.GLOBAL.value}:
        return True
    if normalized == RetrievalScope.HISTORICAL_ONLY.value:
        return is_historical_context_eligible(record)
    if normalized == RetrievalScope.FUTURE_DEFERRED.value:
        return _record_temporal_state(record) == TemporalState.FUTURE.value
    return record.scope.strip().lower() == normalized


def _salience_score(metadata: dict) -> float:
    salience = str(metadata.get("salience", "")).lower()
    return _SALIENCE_BOOST.get(salience, 0.0)


def _composite_score(
    record: ProjectMemoryRecordEnvelope,
    relevance: float,
) -> float:
    auth = authority_rank(record.authority) / 100.0
    temp = temporal_rank(_record_temporal_state(record)) / 100.0
    conf = max(0.0, min(record.confidence, 1.0))
    salience = _salience_score(record.metadata)
    return round(
        relevance * 0.50 + auth * 0.20 + temp * 0.15 + conf * 0.10 + salience * 0.05,
        6,
    )


def _build_record_decision(
    record: ProjectMemoryRecordEnvelope,
    *,
    state: str,
    score: float,
    reasons: list[str],
    exclusion_reasons: list[str],
    metadata: dict | None = None,
) -> RetrievalCandidateDecision:
    return RetrievalCandidateDecision(
        record_id=record.record_id,
        state=state,
        score=score,
        reasons=sorted(set(reasons)),
        exclusion_reasons=sorted(set(exclusion_reasons)),
        evidence_refs=list(record.evidence_ids),
        authority=record.authority,
        lifecycle=record.lifecycle,
        scope=record.scope,
        temporal_state=_record_temporal_state(record),
        confidence=record.confidence,
        key=record.key,
        value_preview=_bounded_preview(record.value),
        metadata=dict(metadata or {}),
    )


def _build_candidate_decision(candidate: EvidenceCandidate) -> RetrievalCandidateDecision:
    return RetrievalCandidateDecision(
        record_id=candidate.candidate_id,
        state=RetrievalDecisionState.NEEDS_REVIEW.value,
        score=0.0,
        reasons=["candidate_review_only"],
        exclusion_reasons=[RetrievalExclusionReason.CANDIDATE_ONLY.value],
        evidence_refs=[citation.citation_id for citation in candidate.citations],
        authority=candidate.authority,
        lifecycle=candidate.lifecycle,
        scope=candidate.scope,
        temporal_state=str(candidate.temporal_status.get("state", TemporalState.UNKNOWN.value)),
        confidence=candidate.confidence,
        key=candidate.key,
        value_preview=_bounded_preview(candidate.value),
        metadata={"candidate_type": candidate.candidate_type, "candidate_only": True},
    )


def retrieve_project_memory(
    store: ProjectMemoryStore,
    query: RetrievalQuery,
    candidates: list[EvidenceCandidate] | None = None,
    clock: TemporalClock | None = None,
) -> RetrievalResult:
    generated = _resolve_generated_at(None, clock)
    query_tokens = tokenize_query(query.query_text)
    allow_empty_query = query.mode == RetrievalMode.AUDIT.value
    conflict_index = build_conflict_blocker_index(store)

    scored_records: list[tuple[ProjectMemoryRecordEnvelope, float, float, list[str], list[str]]] = []

    for record in sorted(store.list_records(), key=lambda item: item.record_id):
        exclusion_reasons: list[str] = []
        reasons: list[str] = []

        if not _scope_matches(record, query.scope):
            exclusion_reasons.append(RetrievalExclusionReason.OUT_OF_SCOPE.value)

        relevance = record_relevance_score(
            record,
            query_tokens,
            mode=query.mode,
            allow_empty_query=allow_empty_query,
        )

        if query.mode == RetrievalMode.HISTORICAL.value:
            if is_historical_context_eligible(record):
                reasons.append("historical_context")
                score = _composite_score(record, max(relevance, 0.01))
                scored_records.append((record, score, relevance, reasons, exclusion_reasons))
                continue
            truth_eligible, truth_exclusions = is_truth_eligible_record(
                record,
                mode=RetrievalMode.TRUTH.value,
                require_evidence=query.require_evidence,
            )
            if not truth_eligible:
                exclusion_reasons.extend(truth_exclusions)
            else:
                reasons.append("historical_mode_truth_fallback")

        if query.mode == RetrievalMode.AUDIT.value:
            reasons.append("audit_inspection")
            score = _composite_score(record, max(relevance, 0.01))
            if relevance < query.relevance_threshold and query_tokens:
                exclusion_reasons.append(RetrievalExclusionReason.NO_QUERY_MATCH.value)
            scored_records.append((record, score, relevance, reasons, exclusion_reasons))
            continue

        if record.record_id in conflict_index:
            exclusion_reasons.append(RetrievalExclusionReason.CONFLICT_BLOCKER.value)
            reasons.append(f"conflict_ids:{','.join(conflict_index[record.record_id])}")

        truth_eligible, truth_exclusions = is_truth_eligible_record(
            record,
            mode=RetrievalMode.TRUTH.value,
            require_evidence=query.require_evidence,
        )

        if query.mode == RetrievalMode.TRUTH.value:
            if not truth_eligible:
                exclusion_reasons.extend(truth_exclusions)
            if relevance < query.relevance_threshold and query_tokens:
                exclusion_reasons.append(RetrievalExclusionReason.NO_QUERY_MATCH.value)
            if truth_eligible and relevance >= query.relevance_threshold:
                reasons.extend(["truth_eligible", "relevance_match"])
            score = _composite_score(record, relevance)
            scored_records.append((record, score, relevance, reasons, exclusion_reasons))
            continue

        if query.mode == RetrievalMode.CANDIDATE_REVIEW.value:
            if record.lifecycle in _NON_TRUTH_LIFECYCLES:
                reasons.append("candidate_review_record")
            score = _composite_score(record, relevance)
            scored_records.append((record, score, relevance, reasons, exclusion_reasons))
            continue

        score = _composite_score(record, relevance)
        scored_records.append((record, score, relevance, reasons, exclusion_reasons))

    selected: list[RetrievalCandidateDecision] = []
    excluded: list[RetrievalCandidateDecision] = []
    blocked: list[RetrievalCandidateDecision] = []
    needs_review: list[RetrievalCandidateDecision] = []

    sorted_records = sorted(
        scored_records,
        key=lambda item: (-item[1], -authority_rank(item[0].authority), item[0].record_id),
    )

    evidence_refs_used: set[str] = set()

    for record, score, relevance, reasons, exclusion_reasons in sorted_records:
        unique_exclusions = sorted(set(exclusion_reasons))

        if RetrievalExclusionReason.CONFLICT_BLOCKER.value in unique_exclusions:
            blocked.append(
                _build_record_decision(
                    record,
                    state=RetrievalDecisionState.BLOCKED.value,
                    score=score,
                    reasons=reasons or ["conflict_blocked"],
                    exclusion_reasons=unique_exclusions,
                    metadata={"conflict_ids": conflict_index.get(record.record_id, [])},
                )
            )
            continue

        can_select = not unique_exclusions

        if query.mode == RetrievalMode.TRUTH.value:
            can_select = (
                not unique_exclusions
                and "truth_eligible" in reasons
                and relevance >= query.relevance_threshold
            )
        elif query.mode == RetrievalMode.HISTORICAL.value:
            can_select = "historical_context" in reasons or (
                not unique_exclusions and relevance >= query.relevance_threshold
            )
        elif query.mode == RetrievalMode.AUDIT.value:
            can_select = not unique_exclusions or query.relevance_threshold <= 0.0

        if can_select and len(selected) < query.max_records:
            new_refs = set(record.evidence_ids) - evidence_refs_used
            projected_count = len(evidence_refs_used | set(record.evidence_ids))
            if projected_count > query.max_evidence_refs:
                excluded.append(
                    _build_record_decision(
                        record,
                        state=RetrievalDecisionState.EXCLUDED.value,
                        score=score,
                        reasons=reasons,
                        exclusion_reasons=unique_exclusions
                        + [RetrievalExclusionReason.CONTEXT_BUDGET_EXCEEDED.value],
                        metadata={"projected_evidence_refs": projected_count},
                    )
                )
                continue

            selected_reasons = list(reasons)
            if query.mode == RetrievalMode.HISTORICAL.value and record.lifecycle in _HISTORICAL_LIFECYCLES:
                selected_reasons.append("historical_context_not_truth")
            elif query.mode == RetrievalMode.AUDIT.value:
                selected_reasons.append("audit_selected_not_answer")

            selected.append(
                _build_record_decision(
                    record,
                    state=RetrievalDecisionState.SELECTED.value,
                    score=score,
                    reasons=selected_reasons or ["selected"],
                    exclusion_reasons=[],
                    metadata={"relevance": relevance},
                )
            )
            evidence_refs_used.update(record.evidence_ids)
            continue

        excluded.append(
            _build_record_decision(
                record,
                state=RetrievalDecisionState.EXCLUDED.value,
                score=score,
                reasons=reasons,
                exclusion_reasons=unique_exclusions or [RetrievalExclusionReason.NO_QUERY_MATCH.value],
            )
        )

    if len(selected) >= query.max_records:
        for record, score, relevance, reasons, exclusion_reasons in sorted_records:
            if any(item.record_id == record.record_id for item in selected):
                continue
            if RetrievalExclusionReason.CONTEXT_BUDGET_EXCEEDED.value not in exclusion_reasons:
                if not any(item.record_id == record.record_id for item in excluded):
                    extra_exclusions = list(exclusion_reasons)
                    if len(selected) >= query.max_records:
                        extra_exclusions.append(RetrievalExclusionReason.CONTEXT_BUDGET_EXCEEDED.value)
                    excluded.append(
                        _build_record_decision(
                            record,
                            state=RetrievalDecisionState.EXCLUDED.value,
                            score=score,
                            reasons=reasons,
                            exclusion_reasons=sorted(set(extra_exclusions))
                            or [RetrievalExclusionReason.NO_QUERY_MATCH.value],
                        )
                    )

    if query.include_candidates and candidates:
        for candidate in sorted(candidates, key=lambda item: item.candidate_id):
            needs_review.append(_build_candidate_decision(candidate))

    result_id = stable_retrieval_id(
        "result",
        query.query_text,
        query.mode,
        query.scope,
        _datetime_to_iso(generated) or "",
        str(len(selected)),
    )

    summary = {
        "selected_count": len(selected),
        "excluded_count": len(excluded),
        "needs_review_count": len(needs_review),
        "blocked_count": len(blocked),
        "evidence_ref_count": len(evidence_refs_used),
        "mode": query.mode,
        "scope": query.scope,
    }

    return RetrievalResult(
        result_id=result_id,
        query=query,
        selected=selected,
        excluded=excluded,
        needs_review=needs_review,
        blocked=blocked,
        evidence_ref_count=len(evidence_refs_used),
        summary=summary,
        metadata={"generated_at": _datetime_to_iso(generated)},
    )


def explain_selected_record(decision: RetrievalCandidateDecision) -> dict[str, Any]:
    why_selected = decision.reasons or ["selected"]
    return {
        "record_id": decision.record_id,
        "why_selected": why_selected,
        "authority": decision.authority,
        "confidence": decision.confidence,
        "temporal_state": decision.temporal_state,
        "lifecycle": decision.lifecycle,
        "evidence_refs": list(decision.evidence_refs),
        "score": decision.score,
    }


def owner_visible_retrieval_summary(result: RetrievalResult) -> dict[str, Any]:
    selected_cards = [
        {
            "record_id": decision.record_id,
            "key": decision.key,
            "value_preview": decision.value_preview,
            "score": decision.score,
            "why_selected": decision.reasons,
            "evidence_refs": list(decision.evidence_refs),
        }
        for decision in result.selected
    ]

    top_exclusions = [
        {
            "record_id": decision.record_id,
            "key": decision.key,
            "exclusion_reasons": list(decision.exclusion_reasons),
            "score": decision.score,
        }
        for decision in sorted(
            result.excluded + result.blocked,
            key=lambda item: (-item.score, item.record_id),
        )[:5]
    ]

    warnings: list[str] = []
    if result.blocked:
        warnings.append("conflict_blockers_present")
    if result.needs_review:
        warnings.append("candidate_review_items_present")
    if not result.selected:
        warnings.append("no_records_selected")

    if result.blocked:
        recommended_next_action = "resolve_conflict_blockers"
    elif result.needs_review and not result.selected:
        recommended_next_action = "review_candidates_before_truth_use"
    elif result.selected:
        recommended_next_action = "use_selected_memory_with_provenance"
    else:
        recommended_next_action = "refine_query_or_add_confirmed_memory"

    return {
        "result_id": result.result_id,
        "query_text": result.query.query_text,
        "mode": result.query.mode,
        "selected_count": len(result.selected),
        "excluded_count": len(result.excluded),
        "needs_review_count": len(result.needs_review),
        "blocked_count": len(result.blocked),
        "evidence_ref_count": result.evidence_ref_count,
        "selected_cards": selected_cards,
        "top_exclusions": top_exclusions,
        "warnings": warnings,
        "recommended_next_action": recommended_next_action,
    }


def assert_retrieval_read_only(
    store: ProjectMemoryStore,
    candidates: list[EvidenceCandidate] | None,
    retrieval_callable: Callable[[], Any],
) -> bool:
    store_before = store.as_dict()
    candidates_before = [candidate.as_dict() for candidate in (candidates or [])]
    retrieval_callable()
    candidates_after = [candidate.as_dict() for candidate in (candidates or [])]
    return store_before == store.as_dict() and candidates_before == candidates_after


def assert_no_file_persistence_created(
    callable_fn: Callable[[], Any],
    watch_dir: Path | str | None = None,
) -> bool:
    base = Path(watch_dir) if watch_dir is not None else Path(".")
    before = {path.resolve() for path in base.rglob("*") if path.is_file()}
    callable_fn()
    after = {path.resolve() for path in base.rglob("*") if path.is_file()}
    return before == after
