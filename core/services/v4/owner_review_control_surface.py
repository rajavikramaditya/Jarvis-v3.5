# =========================================================
# FILE: core/services/v4/owner_review_control_surface.py
# JARVIS v4 - OWNER REVIEW CONTROL SURFACE (Stage 2F S2F-M7)
# =========================================================
#
# CONTRACT:
# - In-memory owner review over S2F-M6 dry-run candidates; explicit decisions only
# - No persistence, UI/menu, global CLI wiring, auto-confirm, or default accept-all
# - External provider/tool/internet/API/webpage candidates blocked from truth until S2F-M9
# - Uses S2F-M1..M6 foundations; no network or import-time side effects
# =========================================================

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from core.services.v4.evidence_citation_runtime import (
    CandidateValidationState,
    EvidenceCandidate,
    candidate_to_project_memory_load_result,
    validate_evidence_candidate,
)
from core.services.v4.knowledge_ingestion_dry_run import (
    IngestionDryRunReport,
    IngestionQualityState,
    IngestionStage,
    owner_visible_ingestion_summary,
)
from core.services.v4.tool_internet_candidate_safety_gate import (
    evaluate_candidate_safety,
    external_candidate_confirmation_allowed,
)
from core.services.v4.memory_conflict_dedupe_preview import (
    build_conflict_dedupe_preview_report,
    detect_candidate_record_conflicts,
)
from core.services.v4.memory_health_audit import audit_evidence_candidates
from core.services.v4.project_memory_store import (
    ProjectMemoryAuthority,
    ProjectMemoryLifecycle,
    ProjectMemoryRecordEnvelope,
    ProjectMemoryStore,
    stable_project_memory_id,
)
from core.services.v4.temporal_awareness import (
    SystemTemporalClock,
    TemporalClock,
    parse_temporal_value,
)

_VALUE_PREVIEW_MAX = 120

_EXTERNAL_SOURCE_TYPES = frozenset(
    {
        "tool_output",
        "provider_output",
        "internet_source",
        "api_response",
        "webpage_snapshot",
        "inferred_summary",
    }
)

_STRONG_CANDIDATE_AUTHORITIES = frozenset(
    {
        ProjectMemoryAuthority.REPO.value,
        ProjectMemoryAuthority.TEST.value,
        "repo",
        "test",
    }
)


class OwnerReviewAction(str, Enum):
    CONFIRM = "confirm"
    REJECT = "reject"
    DEFER = "defer"
    REQUEST_MORE_EVIDENCE = "request_more_evidence"
    MARK_HISTORICAL = "mark_historical"
    ASSIGN_SCOPE = "assign_scope"
    LOWER_AUTHORITY = "lower_authority"
    CHANGE_SALIENCE = "change_salience"
    ARCHIVE = "archive"
    DETAILS_ONLY = "details_only"


class OwnerReviewState(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    DEFERRED = "deferred"
    NEEDS_MORE_EVIDENCE = "needs_more_evidence"
    HISTORICAL_ONLY = "historical_only"
    ARCHIVED = "archived"
    BLOCKED = "blocked"


class OwnerDecisionStatus(str, Enum):
    APPLIED = "applied"
    SKIPPED = "skipped"
    BLOCKED = "blocked"
    INVALID = "invalid"


@dataclass
class ReviewCandidateCard:
    candidate_id: str
    candidate_type: str
    key: str
    value_preview: str
    citation_count: int
    authority: str
    confidence: float
    scope: str
    validation_state: str
    review_state: str
    warning_count: int
    blocker_count: int
    candidate_only: bool
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ReviewCandidateDetails:
    candidate_id: str
    card: ReviewCandidateCard
    citations: list[dict]
    validation: dict
    health_findings: list[dict]
    conflict_previews: list[dict]
    dedupe_previews: list[dict]
    temporal_status: dict
    can_confirm: bool
    confirm_blockers: list[str]
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["card"] = self.card.as_dict()
        return payload


@dataclass
class OwnerReviewDecision:
    decision_id: str
    action: str
    candidate_ids: list[str]
    owner_note: str | None
    scope: str | None
    authority: str | None
    salience: str | None
    historical: bool
    decided_at: datetime | None
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["decided_at"] = _datetime_to_iso(self.decided_at)
        return payload


@dataclass
class OwnerReviewDecisionResult:
    decision_id: str
    action: str
    status: str
    candidate_id: str | None
    record_id: str | None
    reason: str
    warnings: list[str]
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class OwnerReviewSession:
    session_id: str
    created_at: datetime | None
    source_batch_id: str | None
    candidates: list[EvidenceCandidate]
    candidate_states: dict
    dry_run_summary: dict
    health_summary: dict
    conflict_dedupe_summary: dict
    decisions: list[OwnerReviewDecision] = field(default_factory=list)
    decision_results: list[OwnerReviewDecisionResult] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "created_at": _datetime_to_iso(self.created_at),
            "source_batch_id": self.source_batch_id,
            "candidates": [candidate.as_dict() for candidate in self.candidates],
            "candidate_states": dict(self.candidate_states),
            "dry_run_summary": dict(self.dry_run_summary),
            "health_summary": dict(self.health_summary),
            "conflict_dedupe_summary": dict(self.conflict_dedupe_summary),
            "decisions": [decision.as_dict() for decision in self.decisions],
            "decision_results": [result.as_dict() for result in self.decision_results],
            "metadata": dict(self.metadata),
        }

    def pending_candidate_ids(self) -> list[str]:
        return sorted(
            candidate_id
            for candidate_id, state in self.candidate_states.items()
            if state == OwnerReviewState.PENDING.value
        )


def stable_review_id(*parts: str) -> str:
    normalized = "|".join(str(part).strip() for part in parts if str(part).strip())
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return digest[:16]


def _datetime_to_iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    from core.services.v4.temporal_awareness import _datetime_to_iso as temporal_iso

    return temporal_iso(value)


def _resolve_decided_at(
    decided_at: datetime | str | None,
    clock: TemporalClock | None,
) -> datetime:
    parsed = parse_temporal_value(decided_at)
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


def _initial_review_state(candidate: EvidenceCandidate) -> str:
    validation = validate_evidence_candidate(candidate)
    if validation.state == CandidateValidationState.BLOCKED.value:
        return OwnerReviewState.BLOCKED.value
    if validation.state == CandidateValidationState.INVALID.value:
        return OwnerReviewState.BLOCKED.value
    return OwnerReviewState.PENDING.value


def _candidate_index(session: OwnerReviewSession) -> dict[str, EvidenceCandidate]:
    return {candidate.candidate_id: candidate for candidate in session.candidates}


def _preview_store(session: OwnerReviewSession) -> ProjectMemoryStore | None:
    store = session.metadata.get("preview_store")
    if isinstance(store, ProjectMemoryStore):
        return store
    return None


def _dry_run_blocked(session: OwnerReviewSession) -> bool:
    summary = session.dry_run_summary or {}
    if summary.get("stage") == IngestionStage.BLOCKED.value:
        return True
    if summary.get("quality_state") == IngestionQualityState.BLOCKED.value:
        return True
    return bool(session.metadata.get("dry_run_blocked"))


def _resolve_confirm_authority(
    candidate: EvidenceCandidate,
    decision: OwnerReviewDecision,
) -> str:
    if decision.authority:
        return decision.authority
    if (
        candidate.authority in _STRONG_CANDIDATE_AUTHORITIES
        and decision.owner_note
        and decision.owner_note.strip()
    ):
        return candidate.authority
    return ProjectMemoryAuthority.OWNER.value


def _compute_confirm_blockers(
    candidate: EvidenceCandidate,
    session: OwnerReviewSession,
    store: ProjectMemoryStore | None = None,
    owner_confirmation_present: bool = False,
) -> list[str]:
    blockers: list[str] = []
    validation = validate_evidence_candidate(candidate)

    if validation.state == CandidateValidationState.INVALID.value:
        blockers.append("invalid_candidate")
    if validation.state == CandidateValidationState.BLOCKED.value:
        blockers.append("blocked_candidate")
    if not candidate.has_citation():
        blockers.append("missing_citation")

    preview_store = store or _preview_store(session)
    conflict_store = _preview_store(session) or store
    allowed, safety_blockers = external_candidate_confirmation_allowed(
        candidate,
        store=conflict_store,
        owner_confirmation_present=owner_confirmation_present,
    )
    if not allowed:
        blockers.extend(safety_blockers)

    review_state = session.candidate_states.get(candidate.candidate_id, OwnerReviewState.PENDING.value)
    if review_state == OwnerReviewState.BLOCKED.value:
        blockers.append("candidate_review_state_blocked")

    if _dry_run_blocked(session):
        blockers.append("dry_run_report_blocked")

    if conflict_store is not None:
        for conflict in detect_candidate_record_conflicts(conflict_store, [candidate]):
            if conflict.blocked:
                blocker = f"conflict_blocker:{conflict.conflict_id}"
                if blocker not in blockers:
                    blockers.append(blocker)
    else:
        conflict_report = build_conflict_dedupe_preview_report(
            store=None,
            candidates=session.candidates,
        )
        for conflict in conflict_report.conflicts:
            if candidate.candidate_id in conflict.candidate_ids and conflict.blocked:
                blocker = f"conflict_blocker:{conflict.conflict_id}"
                if blocker not in blockers:
                    blockers.append(blocker)

    return sorted(set(blockers))


def create_review_session_from_dry_run(
    report: IngestionDryRunReport,
    clock: TemporalClock | None = None,
    metadata: dict | None = None,
) -> OwnerReviewSession:
    created = _resolve_decided_at(None, clock)
    candidate_states = {
        candidate.candidate_id: _initial_review_state(candidate)
        for candidate in report.candidates
    }
    session_id = stable_review_id(
        "session",
        report.batch_id,
        _datetime_to_iso(created) or "",
        str(len(report.candidates)),
    )
    session_metadata = dict(metadata or {})
    session_metadata.setdefault("dry_run_blocked", report.is_blocked())
    session_metadata.setdefault("quality_state", report.quality_state)

    return OwnerReviewSession(
        session_id=session_id,
        created_at=created,
        source_batch_id=report.batch_id,
        candidates=list(report.candidates),
        candidate_states=candidate_states,
        dry_run_summary=owner_visible_ingestion_summary(report),
        health_summary=dict(report.health_summary),
        conflict_dedupe_summary=dict(report.conflict_dedupe_summary),
        metadata=session_metadata,
    )


def create_review_session_from_candidates(
    candidates: list[EvidenceCandidate],
    source_batch_id: str | None = None,
    clock: TemporalClock | None = None,
    metadata: dict | None = None,
) -> OwnerReviewSession:
    created = _resolve_decided_at(None, clock)
    candidate_states = {
        candidate.candidate_id: _initial_review_state(candidate)
        for candidate in candidates
    }
    session_id = stable_review_id(
        "session",
        source_batch_id or "direct",
        _datetime_to_iso(created) or "",
        str(len(candidates)),
    )
    return OwnerReviewSession(
        session_id=session_id,
        created_at=created,
        source_batch_id=source_batch_id,
        candidates=list(candidates),
        candidate_states=candidate_states,
        dry_run_summary={},
        health_summary={},
        conflict_dedupe_summary={},
        metadata=dict(metadata or {}),
    )


def list_review_candidate_cards(session: OwnerReviewSession) -> list[ReviewCandidateCard]:
    cards: list[ReviewCandidateCard] = []
    for candidate in sorted(session.candidates, key=lambda item: item.candidate_id):
        validation = validate_evidence_candidate(candidate)
        blockers = _compute_confirm_blockers(candidate, session)
        review_state = session.candidate_states.get(
            candidate.candidate_id,
            OwnerReviewState.PENDING.value,
        )
        cards.append(
            ReviewCandidateCard(
                candidate_id=candidate.candidate_id,
                candidate_type=candidate.candidate_type,
                key=candidate.key,
                value_preview=_bounded_preview(candidate.value),
                citation_count=len(candidate.citations),
                authority=candidate.authority,
                confidence=candidate.confidence,
                scope=candidate.scope,
                validation_state=validation.state,
                review_state=review_state,
                warning_count=len(validation.warnings),
                blocker_count=len(blockers),
                candidate_only=validation.candidate_only,
                metadata={
                    "session_candidate_metadata": dict(
                        session.metadata.get("candidate_overrides", {}).get(candidate.candidate_id, {})
                    ),
                },
            )
        )
    return cards


def get_review_candidate_details(
    session: OwnerReviewSession,
    candidate_id: str,
) -> ReviewCandidateDetails:
    index = _candidate_index(session)
    if candidate_id not in index:
        raise KeyError(f"candidate_not_found:{candidate_id}")

    candidate = index[candidate_id]
    validation = validate_evidence_candidate(candidate)
    health_findings = [
        finding.as_dict()
        for finding in audit_evidence_candidates([candidate])
        if finding.subject_id == candidate_id
    ]

    preview_store = _preview_store(session)
    conflict_report = build_conflict_dedupe_preview_report(
        store=preview_store,
        candidates=session.candidates,
    )
    conflict_previews = [
        conflict.as_dict()
        for conflict in conflict_report.conflicts
        if candidate_id in conflict.candidate_ids
    ]
    dedupe_previews = [
        group.as_dict()
        for group in conflict_report.dedupe_groups
        if candidate_id in group.candidate_ids
    ]

    safety_result = evaluate_candidate_safety(
        candidate,
        store=preview_store,
        owner_confirmation_present=False,
    )
    confirm_blockers = _compute_confirm_blockers(
        candidate,
        session,
        store=preview_store,
        owner_confirmation_present=False,
    )
    can_confirm = not confirm_blockers

    card = next(
        card for card in list_review_candidate_cards(session) if card.candidate_id == candidate_id
    )

    return ReviewCandidateDetails(
        candidate_id=candidate_id,
        card=card,
        citations=[citation.as_dict() for citation in candidate.citations],
        validation=validation.as_dict(),
        health_findings=health_findings,
        conflict_previews=conflict_previews,
        dedupe_previews=dedupe_previews,
        temporal_status=dict(candidate.temporal_status),
        can_confirm=can_confirm,
        confirm_blockers=confirm_blockers,
        metadata={
            "review_state": session.candidate_states.get(candidate_id),
            "candidate_metadata": dict(
                session.metadata.get("candidate_overrides", {}).get(candidate_id, {})
            ),
            "safety_gate_result": safety_result.as_dict(),
        },
    )


def build_owner_review_decision(
    action: str,
    candidate_ids: list[str],
    owner_note: str | None = None,
    scope: str | None = None,
    authority: str | None = None,
    salience: str | None = None,
    historical: bool = False,
    decided_at: datetime | str | None = None,
    clock: TemporalClock | None = None,
    metadata: dict | None = None,
) -> OwnerReviewDecision:
    decided = _resolve_decided_at(decided_at, clock)
    normalized_action = str(action).strip().lower()
    normalized_ids = sorted(str(item).strip() for item in candidate_ids if str(item).strip())
    decision_id = stable_review_id(
        "decision",
        normalized_action,
        "|".join(normalized_ids),
        _datetime_to_iso(decided) or "",
        owner_note or "",
    )
    return OwnerReviewDecision(
        decision_id=decision_id,
        action=normalized_action,
        candidate_ids=normalized_ids,
        owner_note=owner_note,
        scope=scope,
        authority=authority,
        salience=salience,
        historical=historical,
        decided_at=decided,
        metadata=dict(metadata or {}),
    )


def _ensure_candidate_overrides(session: OwnerReviewSession) -> dict[str, dict]:
    overrides = session.metadata.setdefault("candidate_overrides", {})
    if not isinstance(overrides, dict):
        overrides = {}
        session.metadata["candidate_overrides"] = overrides
    return overrides


def _apply_confirm(
    session: OwnerReviewSession,
    store: ProjectMemoryStore,
    candidate: EvidenceCandidate,
    decision: OwnerReviewDecision,
) -> OwnerReviewDecisionResult:
    confirm_blockers = _compute_confirm_blockers(
        candidate,
        session,
        store=store,
        owner_confirmation_present=True,
    )
    if confirm_blockers:
        return OwnerReviewDecisionResult(
            decision_id=decision.decision_id,
            action=decision.action,
            status=OwnerDecisionStatus.BLOCKED.value,
            candidate_id=candidate.candidate_id,
            record_id=None,
            reason="confirm_blocked",
            warnings=list(confirm_blockers),
            metadata={"confirm_blockers": confirm_blockers},
        )

    load_result = candidate_to_project_memory_load_result(
        candidate,
        source_name="owner_review_confirm",
    )
    evidence_ids: list[str] = []
    for evidence in load_result.evidence:
        if store.add_evidence(evidence):
            evidence_ids.append(evidence.evidence_id)
        else:
            existing = store.get_evidence(evidence.evidence_id)
            if existing is not None:
                evidence_ids.append(existing.evidence_id)

    if not load_result.records:
        return OwnerReviewDecisionResult(
            decision_id=decision.decision_id,
            action=decision.action,
            status=OwnerDecisionStatus.INVALID.value,
            candidate_id=candidate.candidate_id,
            record_id=None,
            reason="no_record_from_candidate",
            warnings=list(load_result.warnings),
            metadata={},
        )

    base_record = load_result.records[0]
    record_id = stable_project_memory_id(
        "owner_confirmed",
        decision.decision_id,
        candidate.candidate_id,
    )
    scope = decision.scope or candidate.scope
    authority = _resolve_confirm_authority(candidate, decision)
    confirmed = ProjectMemoryRecordEnvelope(
        record_id=record_id,
        record_type=base_record.record_type,
        key=base_record.key,
        value=base_record.value,
        authority=authority,
        lifecycle=ProjectMemoryLifecycle.CONFIRMED.value,
        confidence=candidate.confidence,
        scope=scope,
        evidence_ids=sorted(set(evidence_ids)),
        created_at=base_record.created_at,
        updated_at=decision.decided_at,
        temporal_status=dict(candidate.temporal_status),
        metadata={
            **dict(base_record.metadata),
            "owner_review_decision_id": decision.decision_id,
            "original_candidate_id": candidate.candidate_id,
            "owner_note": decision.owner_note,
        },
    )
    if not store.add_record(confirmed):
        return OwnerReviewDecisionResult(
            decision_id=decision.decision_id,
            action=decision.action,
            status=OwnerDecisionStatus.INVALID.value,
            candidate_id=candidate.candidate_id,
            record_id=record_id,
            reason="record_already_exists",
            warnings=[],
            metadata={},
        )

    session.candidate_states[candidate.candidate_id] = OwnerReviewState.CONFIRMED.value
    return OwnerReviewDecisionResult(
        decision_id=decision.decision_id,
        action=decision.action,
        status=OwnerDecisionStatus.APPLIED.value,
        candidate_id=candidate.candidate_id,
        record_id=record_id,
        reason="confirmed",
        warnings=list(load_result.warnings),
        metadata={"authority": authority, "scope": scope},
    )


def apply_owner_review_decision(
    session: OwnerReviewSession,
    store: ProjectMemoryStore,
    decision: OwnerReviewDecision,
    clock: TemporalClock | None = None,
) -> list[OwnerReviewDecisionResult]:
    del clock
    results: list[OwnerReviewDecisionResult] = []

    if decision.action == OwnerReviewAction.DETAILS_ONLY.value:
        results.append(
            OwnerReviewDecisionResult(
                decision_id=decision.decision_id,
                action=decision.action,
                status=OwnerDecisionStatus.SKIPPED.value,
                candidate_id=None,
                record_id=None,
                reason="details_only_no_mutation",
                warnings=[],
                metadata={},
            )
        )
        session.decisions.append(decision)
        session.decision_results.extend(results)
        return results

    if not decision.candidate_ids:
        results.append(
            OwnerReviewDecisionResult(
                decision_id=decision.decision_id,
                action=decision.action,
                status=OwnerDecisionStatus.SKIPPED.value,
                candidate_id=None,
                record_id=None,
                reason="empty_selection",
                warnings=[],
                metadata={},
            )
        )
        session.decisions.append(decision)
        session.decision_results.extend(results)
        return results

    index = _candidate_index(session)
    overrides = _ensure_candidate_overrides(session)

    for candidate_id in decision.candidate_ids:
        if candidate_id not in index:
            results.append(
                OwnerReviewDecisionResult(
                    decision_id=decision.decision_id,
                    action=decision.action,
                    status=OwnerDecisionStatus.INVALID.value,
                    candidate_id=candidate_id,
                    record_id=None,
                    reason="candidate_not_found",
                    warnings=[],
                    metadata={},
                )
            )
            continue

        candidate = index[candidate_id]
        action = decision.action

        if action == OwnerReviewAction.CONFIRM.value:
            results.append(_apply_confirm(session, store, candidate, decision))
            continue

        if action == OwnerReviewAction.REJECT.value:
            session.candidate_states[candidate_id] = OwnerReviewState.REJECTED.value
            results.append(
                OwnerReviewDecisionResult(
                    decision_id=decision.decision_id,
                    action=action,
                    status=OwnerDecisionStatus.APPLIED.value,
                    candidate_id=candidate_id,
                    record_id=None,
                    reason="rejected",
                    warnings=[],
                    metadata={},
                )
            )
            continue

        if action == OwnerReviewAction.DEFER.value:
            session.candidate_states[candidate_id] = OwnerReviewState.DEFERRED.value
            results.append(
                OwnerReviewDecisionResult(
                    decision_id=decision.decision_id,
                    action=action,
                    status=OwnerDecisionStatus.APPLIED.value,
                    candidate_id=candidate_id,
                    record_id=None,
                    reason="deferred",
                    warnings=[],
                    metadata={},
                )
            )
            continue

        if action == OwnerReviewAction.REQUEST_MORE_EVIDENCE.value:
            session.candidate_states[candidate_id] = OwnerReviewState.NEEDS_MORE_EVIDENCE.value
            results.append(
                OwnerReviewDecisionResult(
                    decision_id=decision.decision_id,
                    action=action,
                    status=OwnerDecisionStatus.APPLIED.value,
                    candidate_id=candidate_id,
                    record_id=None,
                    reason="needs_more_evidence",
                    warnings=[],
                    metadata={},
                )
            )
            continue

        if action == OwnerReviewAction.MARK_HISTORICAL.value:
            session.candidate_states[candidate_id] = OwnerReviewState.HISTORICAL_ONLY.value
            results.append(
                OwnerReviewDecisionResult(
                    decision_id=decision.decision_id,
                    action=action,
                    status=OwnerDecisionStatus.APPLIED.value,
                    candidate_id=candidate_id,
                    record_id=None,
                    reason="marked_historical",
                    warnings=[],
                    metadata={"historical": True},
                )
            )
            continue

        if action == OwnerReviewAction.ARCHIVE.value:
            session.candidate_states[candidate_id] = OwnerReviewState.ARCHIVED.value
            results.append(
                OwnerReviewDecisionResult(
                    decision_id=decision.decision_id,
                    action=action,
                    status=OwnerDecisionStatus.APPLIED.value,
                    candidate_id=candidate_id,
                    record_id=None,
                    reason="archived",
                    warnings=[],
                    metadata={},
                )
            )
            continue

        if action == OwnerReviewAction.ASSIGN_SCOPE.value:
            entry = overrides.setdefault(candidate_id, {})
            if decision.scope:
                entry["scope"] = decision.scope
            results.append(
                OwnerReviewDecisionResult(
                    decision_id=decision.decision_id,
                    action=action,
                    status=OwnerDecisionStatus.APPLIED.value,
                    candidate_id=candidate_id,
                    record_id=None,
                    reason="scope_assigned",
                    warnings=[],
                    metadata={"scope": decision.scope},
                )
            )
            continue

        if action == OwnerReviewAction.LOWER_AUTHORITY.value:
            entry = overrides.setdefault(candidate_id, {})
            lowered = decision.authority or ProjectMemoryAuthority.UNKNOWN.value
            entry["authority"] = lowered
            results.append(
                OwnerReviewDecisionResult(
                    decision_id=decision.decision_id,
                    action=action,
                    status=OwnerDecisionStatus.APPLIED.value,
                    candidate_id=candidate_id,
                    record_id=None,
                    reason="authority_lowered",
                    warnings=[],
                    metadata={"authority": lowered},
                )
            )
            continue

        if action == OwnerReviewAction.CHANGE_SALIENCE.value:
            entry = overrides.setdefault(candidate_id, {})
            if decision.salience:
                entry["salience"] = decision.salience
            results.append(
                OwnerReviewDecisionResult(
                    decision_id=decision.decision_id,
                    action=action,
                    status=OwnerDecisionStatus.APPLIED.value,
                    candidate_id=candidate_id,
                    record_id=None,
                    reason="salience_changed",
                    warnings=[],
                    metadata={"salience": decision.salience},
                )
            )
            continue

        results.append(
            OwnerReviewDecisionResult(
                decision_id=decision.decision_id,
                action=action,
                status=OwnerDecisionStatus.INVALID.value,
                candidate_id=candidate_id,
                record_id=None,
                reason="unknown_action",
                warnings=[],
                metadata={},
            )
        )

    session.decisions.append(decision)
    session.decision_results.extend(results)
    return results


def apply_owner_review_batch(
    session: OwnerReviewSession,
    store: ProjectMemoryStore,
    decisions: list[OwnerReviewDecision],
    clock: TemporalClock | None = None,
) -> dict[str, Any]:
    all_results: list[OwnerReviewDecisionResult] = []
    warnings: list[str] = []

    for decision in decisions:
        batch_results = apply_owner_review_decision(session, store, decision, clock=clock)
        all_results.extend(batch_results)
        for result in batch_results:
            warnings.extend(result.warnings)

    status_counts = {
        OwnerDecisionStatus.APPLIED.value: 0,
        OwnerDecisionStatus.SKIPPED.value: 0,
        OwnerDecisionStatus.BLOCKED.value: 0,
        OwnerDecisionStatus.INVALID.value: 0,
    }
    for result in all_results:
        status_counts[result.status] = status_counts.get(result.status, 0) + 1

    confirmed_count = sum(
        1
        for result in all_results
        if result.action == OwnerReviewAction.CONFIRM.value
        and result.status == OwnerDecisionStatus.APPLIED.value
    )
    rejected_count = sum(
        1
        for result in all_results
        if result.action == OwnerReviewAction.REJECT.value
        and result.status == OwnerDecisionStatus.APPLIED.value
    )

    return {
        "decision_count": len(decisions),
        "result_count": len(all_results),
        "applied_count": status_counts[OwnerDecisionStatus.APPLIED.value],
        "skipped_count": status_counts[OwnerDecisionStatus.SKIPPED.value],
        "blocked_count": status_counts[OwnerDecisionStatus.BLOCKED.value],
        "invalid_count": status_counts[OwnerDecisionStatus.INVALID.value],
        "confirmed_count": confirmed_count,
        "rejected_count": rejected_count,
        "store_record_count": len(store.list_records()),
        "store_evidence_count": len(store.list_evidence()),
        "warnings": sorted(set(warnings)),
    }


def owner_visible_review_session_summary(session: OwnerReviewSession) -> dict[str, Any]:
    state_counts = {
        OwnerReviewState.PENDING.value: 0,
        OwnerReviewState.CONFIRMED.value: 0,
        OwnerReviewState.REJECTED.value: 0,
        OwnerReviewState.DEFERRED.value: 0,
        OwnerReviewState.BLOCKED.value: 0,
        OwnerReviewState.NEEDS_MORE_EVIDENCE.value: 0,
        OwnerReviewState.HISTORICAL_ONLY.value: 0,
        OwnerReviewState.ARCHIVED.value: 0,
    }
    for state in session.candidate_states.values():
        state_counts[state] = state_counts.get(state, 0) + 1

    cards = list_review_candidate_cards(session)
    top_cards = [card.as_dict() for card in cards[:10]]

    pending_count = state_counts[OwnerReviewState.PENDING.value]
    blocked_count = state_counts[OwnerReviewState.BLOCKED.value]
    confirmed_count = state_counts[OwnerReviewState.CONFIRMED.value]

    if blocked_count:
        recommended_next_action = "resolve_blockers"
    elif pending_count:
        recommended_next_action = "apply_explicit_owner_decisions"
    elif confirmed_count:
        recommended_next_action = "review_confirmed_records"
    else:
        recommended_next_action = "session_complete"

    return {
        "session_id": session.session_id,
        "source_batch_id": session.source_batch_id,
        "candidate_count": len(session.candidates),
        "pending_count": pending_count,
        "confirmed_count": confirmed_count,
        "rejected_count": state_counts[OwnerReviewState.REJECTED.value],
        "deferred_count": state_counts[OwnerReviewState.DEFERRED.value],
        "blocked_count": blocked_count,
        "needs_more_evidence_count": state_counts[OwnerReviewState.NEEDS_MORE_EVIDENCE.value],
        "historical_count": state_counts[OwnerReviewState.HISTORICAL_ONLY.value],
        "archived_count": state_counts[OwnerReviewState.ARCHIVED.value],
        "decision_count": len(session.decisions),
        "top_cards": top_cards,
        "recommended_next_action": recommended_next_action,
    }


def owner_visible_decision_summary(results: list[OwnerReviewDecisionResult]) -> dict[str, Any]:
    status_counts = {
        OwnerDecisionStatus.APPLIED.value: 0,
        OwnerDecisionStatus.SKIPPED.value: 0,
        OwnerDecisionStatus.BLOCKED.value: 0,
        OwnerDecisionStatus.INVALID.value: 0,
    }
    confirmed_records: list[str] = []
    warnings: list[str] = []

    for result in results:
        status_counts[result.status] = status_counts.get(result.status, 0) + 1
        if (
            result.action == OwnerReviewAction.CONFIRM.value
            and result.status == OwnerDecisionStatus.APPLIED.value
            and result.record_id
        ):
            confirmed_records.append(result.record_id)
        warnings.extend(result.warnings)

    return {
        "result_count": len(results),
        "applied_count": status_counts[OwnerDecisionStatus.APPLIED.value],
        "skipped_count": status_counts[OwnerDecisionStatus.SKIPPED.value],
        "blocked_count": status_counts[OwnerDecisionStatus.BLOCKED.value],
        "invalid_count": status_counts[OwnerDecisionStatus.INVALID.value],
        "confirmed_records": confirmed_records,
        "warnings": sorted(set(warnings)),
    }


def assert_review_read_only_until_decision(
    session: OwnerReviewSession,
    store: ProjectMemoryStore,
    callable_fn: Callable[[], Any],
) -> bool:
    session_before = session.as_dict()
    store_before = store.as_dict()
    callable_fn()
    return session_before == session.as_dict() and store_before == store.as_dict()


def assert_no_file_persistence_created(
    callable_fn: Callable[[], Any],
    watch_dir: Path | str | None = None,
) -> bool:
    base = Path(watch_dir) if watch_dir is not None else Path(".")
    before = {path.resolve() for path in base.rglob("*") if path.is_file()}
    callable_fn()
    after = {path.resolve() for path in base.rglob("*") if path.is_file()}
    return before == after
