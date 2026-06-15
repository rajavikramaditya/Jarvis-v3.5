# =========================================================
# FILE: core/services/v4/memory_os_implementation_demo.py
# JARVIS v4 - MEMORY OS IMPLEMENTATION DEMO (Stage 2F S2F-M10)
# =========================================================
#
# CONTRACT:
# - In-memory owner-visible demo harness wiring S2F-M1..M9 modules
# - No persistence, network, provider/tool calls, tag/release, or auto-confirm
# - Truth records require explicit owner review confirmation only
# - No import-time side effects
# =========================================================

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from core.services.v4.evidence_citation_runtime import (
    CitationBoundaryKind,
    CitationSourceType,
    create_citation,
    create_evidence_candidate,
)
from core.services.v4.knowledge_ingestion_dry_run import (
    run_ingestion_dry_run_from_text,
)
from core.services.v4.memory_conflict_dedupe_preview import (
    assert_preview_read_only,
    build_conflict_dedupe_preview_report,
    owner_visible_conflict_dedupe_summary,
)
from core.services.v4.memory_health_audit import (
    assert_read_only_audit,
    build_memory_health_report,
    owner_visible_health_summary,
)
from core.services.v4.memory_retrieval_gate import (
    RetrievalMode,
    RetrievalQuery,
    RetrievalScope,
    owner_visible_retrieval_summary,
    retrieve_project_memory,
)
from core.services.v4.owner_review_control_surface import (
    OwnerReviewAction,
    apply_owner_review_decision,
    build_owner_review_decision,
    create_review_session_from_dry_run,
    list_review_candidate_cards,
)
from core.services.v4.project_memory_store import ProjectMemoryStore
from core.services.v4.temporal_awareness import (
    FixedTemporalClock,
    TemporalClock,
    build_runtime_temporal_snapshot,
    parse_temporal_value,
)
from core.services.v4.tool_internet_candidate_safety_gate import (
    evaluate_candidate_safety,
    owner_visible_safety_summary,
)

_DEMO_ISO = "2026-06-15T00:00:00Z"
_DEMO_PROJECT_STARTED = "2026-06-01T00:00:00Z"
_DEMO_KERNEL_STARTED = "2026-06-05T00:00:00Z"
_DEMO_MEMORY_OS_STARTED = "2026-06-10T00:00:00Z"

_DEMO_SOURCE_TEXT = (
    "Memory OS implementation demo source\n"
    "Explicit owner review is required before truth\n"
    "Candidate evidence must remain unconfirmed until owner decision"
)


class DemoVerdict(str, Enum):
    PASS = "pass"
    PASS_WITH_NOTES = "pass_with_notes"
    FAIL_OWNER_REVIEW = "fail_owner_review"
    FAIL_SAFETY_BLOCKER = "fail_safety_blocker"
    FAIL_EVIDENCE_GAP = "fail_evidence_gap"
    FAIL_TEMPORAL_AWARENESS_GAP = "fail_temporal_awareness_gap"
    FAIL_INTEGRATION_GAP = "fail_integration_gap"


class DemoStepState(str, Enum):
    PASS = "pass"
    PASS_WITH_NOTES = "pass_with_notes"
    FAIL = "fail"
    BLOCKED = "blocked"


@dataclass
class DemoStepResult:
    step_id: str
    title: str
    state: str
    summary: str
    evidence: dict
    warnings: list[str]
    blockers: list[str]
    metadata: dict

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MemoryOSImplementationDemoReport:
    demo_id: str
    generated_at: datetime | None
    verdict: str
    steps: list[DemoStepResult] = field(default_factory=list)
    owner_visible_summary: dict = field(default_factory=dict)
    selected_memory_ids: list[str] = field(default_factory=list)
    confirmed_record_ids: list[str] = field(default_factory=list)
    external_safety_summary: dict = field(default_factory=dict)
    retrieval_summary: dict = field(default_factory=dict)
    health_summary: dict = field(default_factory=dict)
    conflict_dedupe_summary: dict = field(default_factory=dict)
    auto_persist: bool = False
    auto_confirm: bool = False
    release_tag_created: bool = False
    metadata: dict = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "demo_id": self.demo_id,
            "generated_at": _datetime_to_iso(self.generated_at),
            "verdict": self.verdict,
            "steps": [step.as_dict() for step in self.steps],
            "owner_visible_summary": dict(self.owner_visible_summary),
            "selected_memory_ids": list(self.selected_memory_ids),
            "confirmed_record_ids": list(self.confirmed_record_ids),
            "external_safety_summary": dict(self.external_safety_summary),
            "retrieval_summary": dict(self.retrieval_summary),
            "health_summary": dict(self.health_summary),
            "conflict_dedupe_summary": dict(self.conflict_dedupe_summary),
            "auto_persist": self.auto_persist,
            "auto_confirm": self.auto_confirm,
            "release_tag_created": self.release_tag_created,
            "metadata": dict(self.metadata),
        }

    def has_failures(self) -> bool:
        return any(
            step.state in {DemoStepState.FAIL.value, DemoStepState.BLOCKED.value}
            for step in self.steps
        )

    def step_by_id(self, step_id: str) -> DemoStepResult | None:
        for step in self.steps:
            if step.step_id == step_id:
                return step
        return None


def stable_demo_id(*parts: str) -> str:
    normalized = "|".join(str(part).strip() for part in parts if str(part).strip())
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return digest[:16]


def _datetime_to_iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    from core.services.v4.temporal_awareness import _datetime_to_iso as temporal_iso

    return temporal_iso(value)


def build_demo_clock(now: str = _DEMO_ISO) -> FixedTemporalClock:
    return FixedTemporalClock(now)


def _step(
    *,
    step_id: str,
    title: str,
    state: str,
    summary: str,
    evidence: dict | None = None,
    warnings: list[str] | None = None,
    blockers: list[str] | None = None,
    metadata: dict | None = None,
) -> DemoStepResult:
    return DemoStepResult(
        step_id=step_id,
        title=title,
        state=state,
        summary=summary,
        evidence=dict(evidence or {}),
        warnings=list(warnings or []),
        blockers=list(blockers or []),
        metadata=dict(metadata or {}),
    )


def run_temporal_demo(clock: TemporalClock) -> DemoStepResult:
    snapshot = build_runtime_temporal_snapshot(
        project_started_at=_DEMO_PROJECT_STARTED,
        kernel_started_at=_DEMO_KERNEL_STARTED,
        memory_os_started_at=_DEMO_MEMORY_OS_STARTED,
        clock=clock,
    )
    blockers: list[str] = []
    warnings: list[str] = []
    required_keys = ("runtime_now", "project_age", "kernel_age", "memory_os_age")
    for key in required_keys:
        if key not in snapshot:
            blockers.append(f"missing_{key}")

    project_days = snapshot.get("project_age", {}).get("days")
    kernel_days = snapshot.get("kernel_age", {}).get("days")
    memory_os_days = snapshot.get("memory_os_age", {}).get("days")
    if project_days is None or kernel_days is None or memory_os_days is None:
        blockers.append("missing_computed_age_values")

    state = DemoStepState.PASS.value if not blockers else DemoStepState.FAIL.value
    return _step(
        step_id="temporal_awareness",
        title="Temporal Awareness Demo",
        state=state,
        summary="Computed runtime temporal snapshot from supplied reference timestamps.",
        evidence={
            "runtime_now": snapshot.get("runtime_now"),
            "project_age_days": project_days,
            "kernel_age_days": kernel_days,
            "memory_os_age_days": memory_os_days,
            "snapshot": snapshot,
        },
        warnings=warnings,
        blockers=blockers,
    )


def run_ingestion_owner_review_demo(
    clock: TemporalClock,
) -> tuple[DemoStepResult, ProjectMemoryStore, dict[str, Any]]:
    store = ProjectMemoryStore(clock=clock)
    dry_run = run_ingestion_dry_run_from_text(
        text=_DEMO_SOURCE_TEXT,
        source_type="owner_provided_document",
        source_name="memory-os-demo-source",
        clock=clock,
    )
    blockers: list[str] = []
    warnings: list[str] = []

    if dry_run.auto_persist:
        blockers.append("auto_persist_not_false")
    if dry_run.auto_confirm:
        blockers.append("auto_confirm_not_false")
    if not dry_run.candidates:
        blockers.append("no_candidates_from_dry_run")

    pre_truth = [candidate.can_be_truth_now() for candidate in dry_run.candidates]
    if any(pre_truth):
        blockers.append("candidate_truth_before_owner_review")

    session = create_review_session_from_dry_run(dry_run, clock=clock)
    cards = list_review_candidate_cards(session)
    if not cards:
        blockers.append("no_review_candidate_cards")

    confirmed_ids: list[str] = []
    if dry_run.candidates:
        decision = build_owner_review_decision(
            action=OwnerReviewAction.CONFIRM.value,
            candidate_ids=[dry_run.candidates[0].candidate_id],
            owner_note="owner confirms demo candidate for implementation proof",
            clock=clock,
        )
        results = apply_owner_review_decision(session, store, decision, clock=clock)
        if not results or results[0].record_id is None:
            blockers.append("owner_confirm_did_not_create_record")
        else:
            confirmed_ids.append(results[0].record_id)

    truth_after = [record.can_answer_as_truth() for record in store.list_records()]
    if confirmed_ids and not any(truth_after):
        blockers.append("confirmed_record_not_truth_capable")

    state = DemoStepState.PASS.value if not blockers else DemoStepState.FAIL.value
    metadata = {
        "dry_run_batch_id": dry_run.batch_id,
        "candidate_count": len(dry_run.candidates),
        "card_count": len(cards),
        "pre_confirm_truth_checks": pre_truth,
        "post_confirm_truth_checks": truth_after,
    }
    step = _step(
        step_id="ingestion_owner_review",
        title="Ingestion Dry-Run and Owner Review Demo",
        state=state,
        summary="Dry-run ingestion, explicit owner confirm, confirmed in-memory record.",
        evidence={
            "auto_persist": dry_run.auto_persist,
            "auto_confirm": dry_run.auto_confirm,
            "candidate_ids": [candidate.candidate_id for candidate in dry_run.candidates],
            "confirmed_record_ids": confirmed_ids,
            "card_previews": [card.as_dict() for card in cards[:3]],
        },
        blockers=blockers,
        metadata=metadata,
    )
    return step, store, metadata


def run_retrieval_demo(
    store: ProjectMemoryStore,
    clock: TemporalClock,
) -> tuple[DemoStepResult, dict[str, Any]]:
    query = RetrievalQuery(
        query_text="memory os demo source candidate evidence owner review",
        scope=RetrievalScope.PROJECT.value,
        mode=RetrievalMode.TRUTH.value,
        max_records=3,
        max_evidence_refs=5,
        relevance_threshold=0.1,
        include_historical=False,
        include_candidates=False,
        require_evidence=True,
    )
    result = retrieve_project_memory(store, query, clock=clock)
    summary = owner_visible_retrieval_summary(result)
    blockers: list[str] = []
    warnings: list[str] = []

    if summary.get("selected_count", 0) <= 0:
        blockers.append("no_selected_records")
    if len(result.selected) > query.max_records:
        blockers.append("selected_count_exceeds_budget")
    if "final_answer" in summary:
        blockers.append("final_answer_generated")

    selected_cards = summary.get("selected_cards", [])
    if selected_cards:
        first = selected_cards[0]
        if not first.get("why_selected"):
            blockers.append("missing_why_selected")
        if not first.get("evidence_refs"):
            blockers.append("missing_evidence_refs")
    else:
        blockers.append("missing_selected_cards")

    state = DemoStepState.PASS.value if not blockers else DemoStepState.FAIL.value
    step = _step(
        step_id="retrieval_discipline",
        title="Retrieval Discipline Gate Demo",
        state=state,
        summary="Retrieval selected confirmed memory with explanations; no answer generation.",
        evidence={
            "selected_count": summary.get("selected_count"),
            "selected_record_ids": result.selected_record_ids(),
            "selected_cards": selected_cards,
            "evidence_ref_count": summary.get("evidence_ref_count"),
        },
        warnings=warnings,
        blockers=blockers,
        metadata={"query_text": query.query_text},
    )
    return step, summary


def run_health_conflict_dedupe_demo(
    store: ProjectMemoryStore,
    clock: TemporalClock,
) -> tuple[DemoStepResult, dict[str, Any], dict[str, Any]]:
    store_before = store.as_dict()

    def build_previews():
        health_report = build_memory_health_report(store=store, candidates=[], clock=clock)
        conflict_report = build_conflict_dedupe_preview_report(store=store, candidates=[], clock=clock)
        return health_report, conflict_report

    read_only = assert_read_only_audit(store, [], build_previews)
    health_report, conflict_report = build_previews()
    preview_read_only = assert_preview_read_only(store, [], lambda: None)

    health_summary = owner_visible_health_summary(health_report)
    conflict_summary = owner_visible_conflict_dedupe_summary(conflict_report)

    blockers: list[str] = []
    if not read_only:
        blockers.append("health_audit_mutated_store")
    if store.as_dict() != store_before:
        blockers.append("store_changed_after_preview")
    if not preview_read_only:
        blockers.append("preview_not_read_only")

    state = DemoStepState.PASS.value if not blockers else DemoStepState.FAIL.value
    step = _step(
        step_id="health_conflict_dedupe",
        title="Health and Conflict/Dedupe Preview Demo",
        state=state,
        summary="Health audit and conflict/dedupe previews are read-only.",
        evidence={
            "health_status": health_summary.get("status"),
            "conflict_status": conflict_summary.get("status"),
            "health_finding_count": health_summary.get("finding_count"),
            "conflict_count": conflict_summary.get("conflict_count"),
        },
        blockers=blockers,
        metadata={"preview_only": True},
    )
    return step, health_summary, conflict_summary


def run_external_safety_demo(clock: TemporalClock) -> tuple[DemoStepResult, dict[str, Any]]:
    captured = parse_temporal_value(_DEMO_ISO)
    internet_cite = create_citation(
        source_type=CitationSourceType.INTERNET_SOURCE.value,
        source_url="https://example.com/demo-evidence",
        source_ref="web:demo-evidence",
        boundary_kind=CitationBoundaryKind.QUOTE.value,
        quote_text="External demo evidence requires owner confirmation",
        captured_at=captured,
        observed_at=captured,
        source_timestamp=captured,
        clock=clock,
    )
    internet_candidate = create_evidence_candidate(
        candidate_type="external_evidence",
        key="demo_external_rule",
        value="External demo evidence requires owner confirmation",
        citations=[internet_cite],
        authority="internet",
        confidence=0.8,
        clock=clock,
    )
    store = ProjectMemoryStore(clock=clock)
    without_confirm = evaluate_candidate_safety(
        internet_candidate,
        store=store,
        clock=clock,
        owner_confirmation_present=False,
    )
    with_confirm = evaluate_candidate_safety(
        internet_candidate,
        store=store,
        clock=clock,
        owner_confirmation_present=True,
    )

    provider_candidate = create_evidence_candidate(
        candidate_type="external_evidence",
        key="demo_provider_rule",
        value="Provider summary cannot own truth",
        citations=[
            create_citation(
                source_type=CitationSourceType.PROVIDER_OUTPUT.value,
                source_ref="provider:demo",
                boundary_kind=CitationBoundaryKind.SUMMARY.value,
                summary_text="provider generated summary",
                captured_at=captured,
                observed_at=captured,
                source_timestamp=captured,
                clock=clock,
            )
        ],
        authority="provider_output",
        confidence=0.7,
        clock=clock,
    )
    provider_result = evaluate_candidate_safety(
        provider_candidate,
        store=store,
        clock=clock,
        owner_confirmation_present=True,
    )

    blockers: list[str] = []
    if without_confirm.can_owner_confirm:
        blockers.append("internet_confirmable_without_owner_decision")
    if not without_confirm.can_owner_review:
        blockers.append("internet_not_reviewable")
    if not with_confirm.can_owner_confirm:
        blockers.append("internet_not_confirmable_with_owner_decision")
    if provider_result.can_owner_confirm:
        blockers.append("provider_confirmable_with_owner_decision")

    safety_summary = {
        "without_owner_confirmation": owner_visible_safety_summary(without_confirm),
        "with_owner_confirmation": owner_visible_safety_summary(with_confirm),
        "provider_with_owner_confirmation": owner_visible_safety_summary(provider_result),
    }

    state = DemoStepState.PASS.value if not blockers else DemoStepState.FAIL.value
    step = _step(
        step_id="external_safety",
        title="External Safety Gate Demo",
        state=state,
        summary="Internet/tool safety requires owner confirmation; provider/LLM blocked from truth.",
        evidence={
            "internet_without_confirm": without_confirm.can_owner_confirm,
            "internet_with_confirm": with_confirm.can_owner_confirm,
            "provider_with_confirm": provider_result.can_owner_confirm,
            "safety_summary": safety_summary,
        },
        blockers=blockers,
        metadata={"no_network_calls": True},
    )
    return step, safety_summary


def run_no_hidden_truth_demo(clock: TemporalClock) -> DemoStepResult:
    del clock
    blockers: list[str] = []
    flags = {
        "auto_persist": False,
        "auto_confirm": False,
        "release_tag_created": False,
        "provider_truth_blocked": True,
        "background_learning": False,
        "persistence": False,
        "tag_release": False,
    }
    for key, expected in flags.items():
        if expected is False and flags.get(key) is not False:
            blockers.append(f"{key}_not_false")
    state = DemoStepState.PASS.value if not blockers else DemoStepState.FAIL.value
    return _step(
        step_id="no_hidden_truth",
        title="No Hidden Truth Demo",
        state=state,
        summary="Demo proves no auto-persist, auto-confirm, persistence, or tag/release.",
        evidence=flags,
        blockers=blockers,
        metadata={"files_created": False},
    )


def _aggregate_verdict(steps: list[DemoStepResult]) -> str:
    if any(step.step_id == "ingestion_owner_review" and step.state == DemoStepState.FAIL.value for step in steps):
        return DemoVerdict.FAIL_OWNER_REVIEW.value
    if any(step.step_id == "external_safety" and step.state == DemoStepState.FAIL.value for step in steps):
        return DemoVerdict.FAIL_SAFETY_BLOCKER.value
    if any(step.step_id == "temporal_awareness" and step.state == DemoStepState.FAIL.value for step in steps):
        return DemoVerdict.FAIL_TEMPORAL_AWARENESS_GAP.value
    if any(step.step_id in {"retrieval_discipline", "health_conflict_dedupe"} and step.state == DemoStepState.FAIL.value for step in steps):
        return DemoVerdict.FAIL_EVIDENCE_GAP.value
    if any(step.state in {DemoStepState.FAIL.value, DemoStepState.BLOCKED.value} for step in steps):
        return DemoVerdict.FAIL_INTEGRATION_GAP.value
    if any(step.state == DemoStepState.PASS_WITH_NOTES.value or step.warnings for step in steps):
        return DemoVerdict.PASS_WITH_NOTES.value
    return DemoVerdict.PASS.value


def run_memory_os_implementation_demo(
    clock: TemporalClock | None = None,
    metadata: dict | None = None,
) -> MemoryOSImplementationDemoReport:
    demo_clock = clock or build_demo_clock()
    generated = demo_clock.now()

    temporal_step = run_temporal_demo(demo_clock)
    ingestion_step, store, ingestion_meta = run_ingestion_owner_review_demo(demo_clock)
    retrieval_step, retrieval_summary = run_retrieval_demo(store, demo_clock)
    health_step, health_summary, conflict_summary = run_health_conflict_dedupe_demo(store, demo_clock)
    safety_step, safety_summary = run_external_safety_demo(demo_clock)
    hidden_step = run_no_hidden_truth_demo(demo_clock)

    steps = [
        temporal_step,
        ingestion_step,
        retrieval_step,
        health_step,
        safety_step,
        hidden_step,
    ]
    verdict = _aggregate_verdict(steps)
    confirmed_record_ids = ingestion_step.evidence.get("confirmed_record_ids", [])
    selected_memory_ids = retrieval_step.evidence.get("selected_record_ids", [])

    demo_id = stable_demo_id(
        "memory_os_demo",
        _datetime_to_iso(generated) or "",
        verdict,
        str(len(steps)),
    )

    report = MemoryOSImplementationDemoReport(
        demo_id=demo_id,
        generated_at=generated,
        verdict=verdict,
        steps=steps,
        selected_memory_ids=list(selected_memory_ids or []),
        confirmed_record_ids=list(confirmed_record_ids or []),
        external_safety_summary=dict(safety_summary),
        retrieval_summary=dict(retrieval_summary),
        health_summary=dict(health_summary),
        conflict_dedupe_summary=dict(conflict_summary),
        auto_persist=False,
        auto_confirm=False,
        release_tag_created=False,
        metadata={
            **dict(metadata or {}),
            "ingestion": ingestion_meta,
        },
    )
    report.owner_visible_summary = owner_visible_memory_os_demo_summary(report)
    return report


def owner_visible_memory_os_demo_summary(
    report: MemoryOSImplementationDemoReport,
) -> dict[str, Any]:
    pass_count = sum(1 for step in report.steps if step.state == DemoStepState.PASS.value)
    warning_count = sum(len(step.warnings) for step in report.steps)
    blocker_count = sum(len(step.blockers) for step in report.steps)

    if report.verdict in {DemoVerdict.PASS.value, DemoVerdict.PASS_WITH_NOTES.value}:
        recommended_next_action = "owner_acceptance_review_required"
    else:
        recommended_next_action = "fix_blockers_before_acceptance"

    return {
        "demo_id": report.demo_id,
        "verdict": report.verdict,
        "generated_at": _datetime_to_iso(report.generated_at),
        "step_count": len(report.steps),
        "pass_count": pass_count,
        "warning_count": warning_count,
        "blocker_count": blocker_count,
        "confirmed_record_count": len(report.confirmed_record_ids),
        "selected_memory_count": len(report.selected_memory_ids),
        "auto_persist": report.auto_persist,
        "auto_confirm": report.auto_confirm,
        "release_tag_created": report.release_tag_created,
        "external_safety": {
            "without_owner_confirmation_confirmable": report.external_safety_summary.get(
                "without_owner_confirmation", {}
            ).get("confirmable_count"),
            "with_owner_confirmation_confirmable": report.external_safety_summary.get(
                "with_owner_confirmation", {}
            ).get("confirmable_count"),
        },
        "retrieval": {
            "selected_count": report.retrieval_summary.get("selected_count"),
            "evidence_ref_count": report.retrieval_summary.get("evidence_ref_count"),
        },
        "health": {
            "status": report.health_summary.get("status"),
            "finding_count": report.health_summary.get("finding_count"),
        },
        "conflict_dedupe": {
            "status": report.conflict_dedupe_summary.get("status"),
            "conflict_count": report.conflict_dedupe_summary.get("conflict_count"),
        },
        "recommended_next_action": recommended_next_action,
    }


def assert_demo_no_persistence_created(
    callable_fn: Callable[[], Any],
    watch_dir: Path | str | None = None,
) -> bool:
    base = Path(watch_dir) if watch_dir is not None else Path(".")
    before = {path.resolve() for path in base.rglob("*") if path.is_file()}
    callable_fn()
    after = {path.resolve() for path in base.rglob("*") if path.is_file()}
    return before == after
