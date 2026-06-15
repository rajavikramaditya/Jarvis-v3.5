# =========================================================
# FILE: core/services/v4/project_memory_os_command_surface.py
# JARVIS v4 - PROJECT MEMORY OS COMMAND SURFACE (Stage 2G S2G-M1)
# =========================================================
#
# CONTRACT:
# - Read-only owner-visible Memory OS status and demo command surfaces
# - Demo command runs S2F-M10 in-memory harness only; no persistence or tag/release
# - Renders PROJECT_STATUS facts and module availability for status command
# =========================================================

from __future__ import annotations

import hashlib
import importlib
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from core.services.v4.knowledge_ingestion_dry_run import run_ingestion_dry_run_from_text
from core.services.v4.memory_conflict_dedupe_preview import (
    build_conflict_dedupe_preview_report,
    owner_visible_conflict_dedupe_summary,
)
from core.services.v4.memory_health_audit import (
    build_memory_health_report,
    owner_visible_health_summary,
)
from core.services.v4.memory_os_implementation_demo import (
    owner_visible_memory_os_demo_summary,
    run_memory_os_implementation_demo,
)
from core.services.v4.memory_retrieval_gate import (
    RetrievalMode,
    RetrievalQuery,
    RetrievalScope,
    owner_visible_retrieval_summary,
    retrieve_project_memory,
    tokenize_query,
)
from core.services.v4.owner_review_control_surface import (
    OwnerReviewAction,
    OwnerReviewSession,
    apply_owner_review_decision,
    build_owner_review_decision,
    create_review_session_from_dry_run,
    get_review_candidate_details,
    list_review_candidate_cards,
    owner_visible_decision_summary,
    owner_visible_review_session_summary,
)
from core.services.v4.project_memory_store import ProjectMemoryStore
from core.services.v4.status_aggregator import (
    default_project_status_path,
    load_project_status_snapshot,
)
from core.services.v4.temporal_awareness import FixedTemporalClock, TemporalClock
from core.services.v4.tool_internet_candidate_safety_gate import (
    evaluate_candidate_safety,
    owner_visible_safety_summary,
)

_STATUS_COMMAND = "memory project-os status"
_DEMO_COMMAND = "memory project-os demo"
_CANDIDATES_COMMAND = "memory project-os candidates"
_CANDIDATE_DETAILS_COMMAND = "memory project-os candidate-details"
_REVIEW_COMMAND = "memory project-os review"
_RETRIEVE_PREVIEW_COMMAND = "memory project-os retrieve-preview"
_ANSWER_COMMAND = "memory project-os answer"
_OWNER_REPORT_COMMAND = "memory project-os owner-report"
_DEFAULT_DEMO_CLOCK_ISO = "2026-06-15T00:00:00Z"
_DEFAULT_RETRIEVAL_PREVIEW_OWNER_NOTE = "owner confirms retrieval preview candidate"
_DEFAULT_MEMORY_ANSWER_OWNER_NOTE = "owner confirms memory answer candidate"
_DEFAULT_OWNER_REPORT_OWNER_NOTE = "owner confirms owner report candidate"
_OWNER_REPORT_LIMITATION = (
    "In-memory health/conflict/safety owner report only; no auto-fix, persistence, "
    "provider/tool/internet execution, or answer generation."
)
_MEMORY_ANSWER_LIMITATION = (
    "Restricted Memory OS answer path only; not general autonomous memory answering. "
    "Answers use explicitly confirmed in-memory records selected by the retrieval gate only. "
    "No provider/tool/internet/persistence."
)
_PROJECT_OS_KV_FLAGS = frozenset(
    {"--text", "--index", "--action", "--owner-note", "--query"}
)
_ALLOWED_REVIEW_CLI_ACTIONS = frozenset(
    {"confirm-first", "reject-first", "defer-first", "details-only"}
)
_REVIEW_CLI_ACTION_MAP = {
    "confirm-first": OwnerReviewAction.CONFIRM.value,
    "reject-first": OwnerReviewAction.REJECT.value,
    "defer-first": OwnerReviewAction.DEFER.value,
    "details-only": OwnerReviewAction.DETAILS_ONLY.value,
}


class MemoryOSStatusState:
    ACCEPTED = "accepted"
    ACCEPTED_WITH_NOTES = "accepted_with_notes"
    PENDING = "pending"
    BLOCKED = "blocked"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class MemoryOSModuleCheck:
    checkpoint: str
    module_path: str
    test_path: str
    module_exists: bool
    test_exists: bool
    importable: bool
    status: str
    warnings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ProjectMemoryOSStatusSnapshot:
    status_id: str
    stage_2f_status: str
    owner_acceptance: str
    active_stage: str
    next_allowed_checkpoint: str
    next_allowed_action: str
    full_discover_status: str
    learning_brain_status: str
    release_tag_status: str
    release_acceptance_status: str
    project_status_line_count: int
    module_checks: list[MemoryOSModuleCheck]
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["module_checks"] = [check.as_dict() for check in self.module_checks]
        return payload

    def all_modules_available(self) -> bool:
        if not self.module_checks:
            return False
        return all(
            check.module_exists and check.test_exists and check.importable
            for check in self.module_checks
        )


@dataclass(frozen=True)
class ProjectMemoryOSCommandOutput:
    command: str
    ok: bool
    summary: dict[str, Any]
    text: str
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ProjectMemoryOSDemoCommandOutput:
    command: str
    ok: bool
    summary: dict[str, Any]
    text: str
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ProjectMemoryOSCandidateReviewCommandOutput:
    command: str
    ok: bool
    summary: dict[str, Any]
    text: str
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ProjectMemoryOSRetrievalPreviewCommandOutput:
    command: str
    ok: bool
    summary: dict[str, Any]
    text: str
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ProjectMemoryOSAnswerCommandOutput:
    command: str
    ok: bool
    answer: str
    summary: dict[str, Any]
    text: str
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ProjectMemoryOSOwnerReportCommandOutput:
    command: str
    ok: bool
    summary: dict[str, Any]
    text: str
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def stable_memory_os_status_id(*parts: str) -> str:
    normalized = "|".join(str(part).strip() for part in parts if str(part).strip())
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return digest[:16]


def required_s2f_module_checks() -> list[dict[str, str]]:
    return [
        {
            "checkpoint": "S2F-M1",
            "module_path": "core/services/v4/temporal_awareness.py",
            "test_path": "tests/test_v4_temporal_awareness.py",
            "import_name": "core.services.v4.temporal_awareness",
        },
        {
            "checkpoint": "S2F-M2",
            "module_path": "core/services/v4/project_memory_store.py",
            "test_path": "tests/test_v4_project_memory_store.py",
            "import_name": "core.services.v4.project_memory_store",
        },
        {
            "checkpoint": "S2F-M3",
            "module_path": "core/services/v4/evidence_citation_runtime.py",
            "test_path": "tests/test_v4_evidence_citation_runtime.py",
            "import_name": "core.services.v4.evidence_citation_runtime",
        },
        {
            "checkpoint": "S2F-M4",
            "module_path": "core/services/v4/memory_health_audit.py",
            "test_path": "tests/test_v4_memory_health_audit.py",
            "import_name": "core.services.v4.memory_health_audit",
        },
        {
            "checkpoint": "S2F-M5",
            "module_path": "core/services/v4/memory_conflict_dedupe_preview.py",
            "test_path": "tests/test_v4_memory_conflict_dedupe_preview.py",
            "import_name": "core.services.v4.memory_conflict_dedupe_preview",
        },
        {
            "checkpoint": "S2F-M6",
            "module_path": "core/services/v4/knowledge_ingestion_dry_run.py",
            "test_path": "tests/test_v4_knowledge_ingestion_dry_run.py",
            "import_name": "core.services.v4.knowledge_ingestion_dry_run",
        },
        {
            "checkpoint": "S2F-M7",
            "module_path": "core/services/v4/owner_review_control_surface.py",
            "test_path": "tests/test_v4_owner_review_control_surface.py",
            "import_name": "core.services.v4.owner_review_control_surface",
        },
        {
            "checkpoint": "S2F-M8",
            "module_path": "core/services/v4/memory_retrieval_gate.py",
            "test_path": "tests/test_v4_memory_retrieval_gate.py",
            "import_name": "core.services.v4.memory_retrieval_gate",
        },
        {
            "checkpoint": "S2F-M9",
            "module_path": "core/services/v4/tool_internet_candidate_safety_gate.py",
            "test_path": "tests/test_v4_tool_internet_candidate_safety_gate.py",
            "import_name": "core.services.v4.tool_internet_candidate_safety_gate",
        },
        {
            "checkpoint": "S2F-M10",
            "module_path": "core/services/v4/memory_os_implementation_demo.py",
            "test_path": "tests/test_v4_memory_os_implementation_demo.py",
            "import_name": "core.services.v4.memory_os_implementation_demo",
        },
    ]


def _table_field(text: str, label: str) -> str | None:
    pattern = re.compile(
        rf"\|\s*\*\*{re.escape(label)}\*\*\s*\|\s*([^|]+)\|",
        re.MULTILINE,
    )
    match = pattern.search(text)
    if match is None:
        return None
    value = match.group(1).strip()
    value = re.sub(r"\*+", "", value).strip()
    return value or None


def _test_evidence_field(text: str, label_fragment: str) -> str:
    for line in text.splitlines():
        if label_fragment.lower() not in line.lower():
            continue
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 2:
            value = re.sub(r"\*+", "", cells[1]).strip()
            if value:
                return value
    return "unknown"


def _normalize_acceptance(raw: str | None) -> str:
    if not raw:
        return MemoryOSStatusState.UNKNOWN
    lowered = raw.lower()
    if "accepted_with_notes" in lowered or "accepted with notes" in lowered:
        return MemoryOSStatusState.ACCEPTED_WITH_NOTES
    if "accepted" in lowered and "not accepted" not in lowered:
        return MemoryOSStatusState.ACCEPTED
    if "pending" in lowered:
        return MemoryOSStatusState.PENDING
    if "blocked" in lowered:
        return MemoryOSStatusState.BLOCKED
    return MemoryOSStatusState.UNKNOWN


def _module_status(
    *,
    module_exists: bool,
    test_exists: bool,
    importable: bool,
) -> str:
    if module_exists and test_exists and importable:
        return "available"
    if module_exists or test_exists:
        return "partial"
    return "missing"


def check_s2f_module_availability(
    root_path: str | Path = ".",
) -> list[MemoryOSModuleCheck]:
    root = Path(root_path).resolve()
    checks: list[MemoryOSModuleCheck] = []
    for entry in required_s2f_module_checks():
        module_rel = entry["module_path"]
        test_rel = entry["test_path"]
        module_file = root / module_rel
        test_file = root / test_rel
        module_exists = module_file.is_file()
        test_exists = test_file.is_file()
        warnings: list[str] = []
        importable = False
        if module_exists:
            try:
                importlib.import_module(entry["import_name"])
                importable = True
            except (
                Exception
            ) as exc:  # noqa: BLE001 — surface import failures as warnings
                warnings.append(
                    f"import_failed:{entry['import_name']}:{exc.__class__.__name__}"
                )
        else:
            warnings.append(f"missing_module:{module_rel}")
        if not test_exists:
            warnings.append(f"missing_test:{test_rel}")
        checks.append(
            MemoryOSModuleCheck(
                checkpoint=entry["checkpoint"],
                module_path=module_rel,
                test_path=test_rel,
                module_exists=module_exists,
                test_exists=test_exists,
                importable=importable,
                status=_module_status(
                    module_exists=module_exists,
                    test_exists=test_exists,
                    importable=importable,
                ),
                warnings=warnings,
            )
        )
    return checks


def build_project_memory_os_status_snapshot(
    project_status_path: str | Path = "PROJECT_STATUS.md",
    root_path: str | Path = ".",
) -> ProjectMemoryOSStatusSnapshot:
    path = Path(project_status_path)
    if not path.is_file():
        path = default_project_status_path()
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    snapshot = load_project_status_snapshot(project_status_path=path)
    module_checks = check_s2f_module_availability(root_path=root_path)

    stage_2f_raw = _table_field(text, "Stage 2F wiring") or ""
    owner_raw = (
        _table_field(text, "Owner Memory OS demo acceptance")
        or _table_field(text, "Owner acceptance")
        or ""
    )
    active_stage = _table_field(text, "Active stage") or "unknown"
    next_checkpoint = (
        snapshot.get("next_allowed_checkpoint")
        or _table_field(text, "Next allowed checkpoint")
        or "unknown"
    )
    next_action = _table_field(text, "Next allowed action") or "unknown"
    release_tag = _table_field(text, "v5.0.0 tag") or snapshot.get(
        "tag_status", "unknown"
    )
    release_acceptance = _table_field(text, "Owner release acceptance") or snapshot.get(
        "owner_manual_acceptance", "unknown"
    )

    full_discover = _test_evidence_field(text, "unittest discover")
    learning_brain = _test_evidence_field(text, "learning brain eval")

    warnings: list[str] = []
    if not text:
        warnings.append("project_status_unavailable")
    if next_checkpoint == "unknown":
        warnings.append("next_allowed_checkpoint_unknown")

    status_id = stable_memory_os_status_id(
        stage_2f_raw,
        owner_raw,
        next_checkpoint,
        str(len(module_checks)),
    )

    return ProjectMemoryOSStatusSnapshot(
        status_id=status_id,
        stage_2f_status=stage_2f_raw or "unknown",
        owner_acceptance=_normalize_acceptance(owner_raw),
        active_stage=active_stage,
        next_allowed_checkpoint=next_checkpoint,
        next_allowed_action=next_action,
        full_discover_status=full_discover,
        learning_brain_status=learning_brain,
        release_tag_status=release_tag,
        release_acceptance_status=release_acceptance,
        project_status_line_count=len(text.splitlines()),
        module_checks=module_checks,
        warnings=warnings,
        metadata={"project_status_path": str(path)},
    )


def owner_visible_project_memory_os_status(
    snapshot: ProjectMemoryOSStatusSnapshot,
) -> dict[str, Any]:
    available_modules = sum(
        1
        for check in snapshot.module_checks
        if check.module_exists and check.test_exists and check.importable
    )
    recommended = "run_s2g_m2_demo_command_surface"
    lowered_next = snapshot.next_allowed_checkpoint.lower()
    if "s2g-m1" in lowered_next:
        recommended = "complete_s2g_m1_status_command_verification"
    elif "s2g-m2" in lowered_next:
        recommended = "implement_s2g_m2_demo_command_surface"

    return {
        "status_id": snapshot.status_id,
        "stage_2f_status": snapshot.stage_2f_status,
        "owner_acceptance": snapshot.owner_acceptance,
        "active_stage": snapshot.active_stage,
        "next_allowed_checkpoint": snapshot.next_allowed_checkpoint,
        "next_allowed_action": snapshot.next_allowed_action,
        "module_count": len(snapshot.module_checks),
        "available_module_count": available_modules,
        "test_count": len(snapshot.module_checks),
        "available_test_count": sum(1 for c in snapshot.module_checks if c.test_exists),
        "full_discover_status": snapshot.full_discover_status,
        "learning_brain_status": snapshot.learning_brain_status,
        "release_tag_status": snapshot.release_tag_status,
        "release_acceptance_status": snapshot.release_acceptance_status,
        "warnings": list(snapshot.warnings),
        "recommended_next_action": recommended,
    }


def render_project_memory_os_status_text(
    snapshot: ProjectMemoryOSStatusSnapshot,
) -> str:
    available = sum(
        1 for check in snapshot.module_checks if check.status == "available"
    )
    summary = owner_visible_project_memory_os_status(snapshot)
    lines = [
        "JARVIS Project Memory OS",
        "",
        "Read-only status surface (Stage 2G S2G-M1).",
        "",
        f"Stage 2F wiring: {snapshot.stage_2f_status}",
        f"Owner demo acceptance: {snapshot.owner_acceptance.upper()}",
        f"Active stage: {snapshot.active_stage}",
        f"Next allowed checkpoint: {snapshot.next_allowed_checkpoint}",
        f"Next allowed action: {snapshot.next_allowed_action}",
        "",
        f"S2F module availability: {available}/{len(snapshot.module_checks)} available",
        f"Full unittest discover: {snapshot.full_discover_status}",
        f"Learning Brain eval: {snapshot.learning_brain_status}",
        "",
        f"Release tag (v5.0.0): {snapshot.release_tag_status}",
        f"Product release acceptance: {snapshot.release_acceptance_status}",
        "",
        "Safety:",
        "- No persistence or auto-confirm in this command.",
        "- Demo harness is not run automatically (see S2G-M2).",
        "- Provider/tool/internet truth remains blocked.",
        "",
        f"Recommended next action: {summary['recommended_next_action']}",
    ]
    if snapshot.warnings:
        lines.extend(["", "Warnings:", *[f"- {item}" for item in snapshot.warnings]])
    return "\n".join(lines)


def render_project_memory_os_status_help() -> str:
    return "\n".join(
        [
            "JARVIS Project Memory OS command help",
            "",
            "Available:",
            f"  {_STATUS_COMMAND}",
            f"  {_DEMO_COMMAND}",
            f'  {_CANDIDATES_COMMAND} --text "<text>"',
            f'  {_CANDIDATE_DETAILS_COMMAND} --text "<text>" --index 0',
            f'  {_REVIEW_COMMAND} --text "<text>" --action confirm-first --owner-note "<note>"',
            f'  {_RETRIEVE_PREVIEW_COMMAND} --text "<text>" --query "<query>" --owner-note "<note>"',
            f'  {_ANSWER_COMMAND} --text "<text>" --query "<question>" --owner-note "<note>"',
            f'  {_OWNER_REPORT_COMMAND} --text "<text>" --query "<query>" --owner-note "<note>"',
            "",
            "Not available yet:",
            "  memory project-os acceptance-demo",
            "",
            "Stage 2C JSONL memory commands remain separate (memory teach/confirm/recall with --memory-os-path).",
        ]
    )


def render_project_memory_os_demo_text(
    summary: dict[str, Any],
    verdict: str | None = None,
) -> str:
    demo_verdict = verdict or str(summary.get("verdict", "unknown"))
    lines = [
        "JARVIS Project Memory OS Demo",
        "",
        "Read-only demo surface (Stage 2G S2G-M2) using S2F-M10 harness.",
        "",
        f"Verdict: {demo_verdict}",
        f"Step count: {summary.get('step_count', 0)}",
        f"Pass count: {summary.get('pass_count', 0)}",
        "Stage 2F wiring: COMPLETE AND ACCEPTED",
        "",
        f"Confirmed record count: {summary.get('confirmed_record_count', 0)}",
        f"Selected memory count: {summary.get('selected_memory_count', 0)}",
        "",
        f"auto_persist: {summary.get('auto_persist', False)}",
        f"auto_confirm: {summary.get('auto_confirm', False)}",
        f"release_tag_created: {summary.get('release_tag_created', False)}",
        "",
        "External safety:",
        f"  {summary.get('external_safety', {})}",
        "Retrieval:",
        f"  {summary.get('retrieval', {})}",
        "",
        f"Recommended next action: {summary.get('recommended_next_action', 'unknown')}",
        "",
        "Safety:",
        "- In-memory demo only; no persistence or tag/release.",
        "- Provider/tool/internet truth remains blocked.",
    ]
    return "\n".join(lines)


def handle_project_memory_os_demo_command(
    args: list[str] | None = None,
    clock: TemporalClock | None = None,
) -> ProjectMemoryOSDemoCommandOutput:
    if args:
        help_text = render_project_memory_os_status_help()
        return ProjectMemoryOSDemoCommandOutput(
            command=_DEMO_COMMAND,
            ok=False,
            summary={"error": "unknown_args", "args": list(args)},
            text="\n".join(
                [
                    "Project Memory OS command error.",
                    "",
                    f"Unknown arguments for demo: {' '.join(args)}",
                    "",
                    help_text,
                ]
            ),
            warnings=["unknown_args"],
            metadata={"read_only": True, "in_memory_demo": True},
        )

    demo_clock = clock or FixedTemporalClock(_DEFAULT_DEMO_CLOCK_ISO)
    report = run_memory_os_implementation_demo(clock=demo_clock)
    summary = owner_visible_memory_os_demo_summary(report)
    text = render_project_memory_os_demo_text(summary, verdict=report.verdict)
    return ProjectMemoryOSDemoCommandOutput(
        command=_DEMO_COMMAND,
        ok=True,
        summary=summary,
        text=text,
        warnings=[],
        metadata={
            "read_only": True,
            "in_memory_demo": True,
            "demo_id": summary.get("demo_id"),
            "release_tag_created": report.release_tag_created,
        },
    )


def handle_project_memory_os_status_command(
    args: list[str] | None = None,
    project_status_path: str | Path = "PROJECT_STATUS.md",
    root_path: str | Path = ".",
) -> ProjectMemoryOSCommandOutput:
    if args:
        help_text = render_project_memory_os_status_help()
        return ProjectMemoryOSCommandOutput(
            command=_STATUS_COMMAND,
            ok=False,
            summary={"error": "unknown_args", "args": list(args)},
            text="\n".join(
                [
                    "Project Memory OS command error.",
                    "",
                    f"Unknown arguments for status: {' '.join(args)}",
                    "",
                    help_text,
                ]
            ),
            warnings=["unknown_args"],
            metadata={"read_only": True},
        )

    snapshot = build_project_memory_os_status_snapshot(
        project_status_path=project_status_path,
        root_path=root_path,
    )
    summary = owner_visible_project_memory_os_status(snapshot)
    text = render_project_memory_os_status_text(snapshot)
    return ProjectMemoryOSCommandOutput(
        command=_STATUS_COMMAND,
        ok=True,
        summary=summary,
        text=text,
        warnings=list(snapshot.warnings),
        metadata={"read_only": True, "status_id": snapshot.status_id},
    )


def parse_project_os_kv_args(
    args: list[str] | None,
) -> tuple[dict[str, str], list[str]]:
    if not args:
        return {}, []
    parsed: dict[str, str] = {}
    index = 0
    while index < len(args):
        token = args[index]
        if not token.startswith("--"):
            return {}, [f"unknown_token:{token}"]
        if token not in _PROJECT_OS_KV_FLAGS:
            return {}, [f"unknown_flag:{token}"]
        if index + 1 >= len(args):
            return {}, [f"missing_value:{token}"]
        key = token[2:].replace("-", "_")
        parsed[key] = args[index + 1]
        index += 2
    return parsed, []


def _resolve_review_clock(clock: TemporalClock | None) -> TemporalClock:
    return clock or FixedTemporalClock(_DEFAULT_DEMO_CLOCK_ISO)


def _run_dry_run_review_session(
    text: str,
    clock: TemporalClock,
) -> tuple[Any, OwnerReviewSession]:
    dry_run = run_ingestion_dry_run_from_text(
        text=text,
        source_type="owner_provided_document",
        source_name="project-os-command-surface",
        clock=clock,
    )
    session = create_review_session_from_dry_run(dry_run, clock=clock)
    return dry_run, session


def _candidate_review_error_output(
    *,
    command: str,
    error: str,
    message: str,
    warnings: list[str] | None = None,
) -> ProjectMemoryOSCandidateReviewCommandOutput:
    help_text = render_project_memory_os_status_help()
    return ProjectMemoryOSCandidateReviewCommandOutput(
        command=command,
        ok=False,
        summary={"error": error},
        text="\n".join(
            [
                "Project Memory OS command error.",
                "",
                message,
                "",
                help_text,
            ]
        ),
        warnings=list(warnings or [error]),
        metadata={"in_memory_only": True, "persisted": False},
    )


def _sorted_candidate_ids(session: OwnerReviewSession) -> list[str]:
    return sorted(candidate.candidate_id for candidate in session.candidates)


def render_project_memory_os_candidates_text(summary: dict[str, Any]) -> str:
    lines = [
        "JARVIS Project Memory OS Candidates",
        "",
        "In-memory candidate review surface (Stage 2G S2G-M3).",
        "",
        f"Candidate count: {summary.get('candidate_count', 0)}",
        f"Session ID: {summary.get('session_id', 'unknown')}",
        "",
        "Candidate cards:",
    ]
    cards = summary.get("candidates", [])
    if not cards:
        lines.append("- (none)")
    else:
        for card in cards:
            lines.append(
                "- "
                f"{card.get('candidate_id', 'unknown')}: "
                f"{card.get('key', '')} | "
                f"citations={card.get('citation_count', 0)} | "
                f"review_state={card.get('review_state', 'unknown')} | "
                f"candidate_only={card.get('candidate_only', True)}"
            )
    lines.extend(
        [
            "",
            f"Truth records: {summary.get('truth_record_count', 0)}",
            f"candidate_only signal: {summary.get('candidate_only', True)}",
            "",
            "Safety:",
            "- In-memory only; no persistence or auto-confirm.",
            "- No provider/tool/internet truth bypass.",
        ]
    )
    return "\n".join(lines)


def render_project_memory_os_candidate_details_text(summary: dict[str, Any]) -> str:
    lines = [
        "JARVIS Project Memory OS Candidate Details",
        "",
        f"Candidate ID: {summary.get('candidate_id', 'unknown')}",
        f"Index: {summary.get('candidate_index', 0)}",
        "",
        f"Citation/provenance count: {summary.get('citation_count', 0)}",
        f"Validation state: {summary.get('validation_state', 'unknown')}",
        f"can_confirm: {summary.get('can_confirm', False)}",
        "",
        "Confirm blockers:",
    ]
    blockers = summary.get("confirm_blockers", [])
    if blockers:
        lines.extend(f"- {item}" for item in blockers)
    else:
        lines.append("- (none)")
    lines.extend(
        [
            "",
            "Safety:",
            "- In-memory only; no persistence or confirmation in this command.",
        ]
    )
    return "\n".join(lines)


def render_project_memory_os_review_text(summary: dict[str, Any]) -> str:
    lines = [
        "JARVIS Project Memory OS Review",
        "",
        f"Action: {summary.get('cli_action', summary.get('action', 'unknown'))}",
        f"Decision action: {summary.get('action', 'unknown')}",
        "",
        f"Applied count: {summary.get('applied_count', 0)}",
        f"Confirmed count: {summary.get('confirmed_count', 0)}",
        f"Rejected count: {summary.get('rejected_count', 0)}",
        f"Deferred count: {summary.get('deferred_count', 0)}",
        f"Skipped count: {summary.get('skipped_count', 0)}",
        f"Blocked count: {summary.get('blocked_count', 0)}",
        f"Invalid count: {summary.get('invalid_count', 0)}",
        "",
        f"Store record count: {summary.get('store_record_count', 0)}",
        f"Store truth record count: {summary.get('store_truth_record_count', 0)}",
        f"Confirmed record IDs: {summary.get('confirmed_record_ids', [])}",
        "",
        "Safety:",
        "- In-memory only; no file persistence.",
        "- Explicit owner action only; no default accept-all.",
        "- No provider/tool/internet truth bypass.",
    ]
    return "\n".join(lines)


def handle_project_memory_os_candidates_command(
    args: list[str] | None = None,
    clock: TemporalClock | None = None,
) -> ProjectMemoryOSCandidateReviewCommandOutput:
    parsed, errors = parse_project_os_kv_args(args)
    if errors:
        return _candidate_review_error_output(
            command=_CANDIDATES_COMMAND,
            error=errors[0],
            message=f"Invalid arguments: {', '.join(errors)}",
            warnings=errors,
        )
    text = (parsed.get("text") or "").strip()
    if not text:
        return _candidate_review_error_output(
            command=_CANDIDATES_COMMAND,
            error="missing_required_flag:--text",
            message="Missing required flag: --text",
        )

    review_clock = _resolve_review_clock(clock)
    dry_run, session = _run_dry_run_review_session(text, review_clock)
    cards = list_review_candidate_cards(session)
    card_payloads = [card.as_dict() for card in cards]
    summary = {
        "session_id": session.session_id,
        "dry_run_batch_id": dry_run.batch_id,
        "candidate_count": len(cards),
        "candidates": card_payloads,
        "candidate_only": all(card.candidate_only for card in cards) if cards else True,
        "truth_record_count": 0,
        "persisted": False,
        "in_memory_only": True,
        "auto_confirm": dry_run.auto_confirm,
        "auto_persist": dry_run.auto_persist,
    }
    return ProjectMemoryOSCandidateReviewCommandOutput(
        command=_CANDIDATES_COMMAND,
        ok=True,
        summary=summary,
        text=render_project_memory_os_candidates_text(summary),
        warnings=[],
        metadata={"in_memory_only": True, "persisted": False},
    )


def handle_project_memory_os_candidate_details_command(
    args: list[str] | None = None,
    clock: TemporalClock | None = None,
) -> ProjectMemoryOSCandidateReviewCommandOutput:
    parsed, errors = parse_project_os_kv_args(args)
    if errors:
        return _candidate_review_error_output(
            command=_CANDIDATE_DETAILS_COMMAND,
            error=errors[0],
            message=f"Invalid arguments: {', '.join(errors)}",
            warnings=errors,
        )
    text = (parsed.get("text") or "").strip()
    if not text:
        return _candidate_review_error_output(
            command=_CANDIDATE_DETAILS_COMMAND,
            error="missing_required_flag:--text",
            message="Missing required flag: --text",
        )

    index_raw = (parsed.get("index") or "0").strip()
    try:
        candidate_index = int(index_raw)
    except ValueError:
        return _candidate_review_error_output(
            command=_CANDIDATE_DETAILS_COMMAND,
            error="invalid_index",
            message=f"Invalid --index value: {index_raw}",
        )

    review_clock = _resolve_review_clock(clock)
    _, session = _run_dry_run_review_session(text, review_clock)
    candidate_ids = _sorted_candidate_ids(session)
    if candidate_index < 0 or candidate_index >= len(candidate_ids):
        return _candidate_review_error_output(
            command=_CANDIDATE_DETAILS_COMMAND,
            error="candidate_index_out_of_range",
            message=(
                f"Candidate index out of range: {candidate_index} "
                f"(candidate_count={len(candidate_ids)})"
            ),
        )

    candidate_id = candidate_ids[candidate_index]
    details = get_review_candidate_details(session, candidate_id)
    summary = {
        "session_id": session.session_id,
        "candidate_index": candidate_index,
        "candidate_id": details.candidate_id,
        "citation_count": len(details.citations),
        "citations": details.citations,
        "validation_state": details.validation.get("state"),
        "can_confirm": details.can_confirm,
        "confirm_blockers": list(details.confirm_blockers),
        "candidate_only": details.card.candidate_only,
        "persisted": False,
        "in_memory_only": True,
    }
    return ProjectMemoryOSCandidateReviewCommandOutput(
        command=_CANDIDATE_DETAILS_COMMAND,
        ok=True,
        summary=summary,
        text=render_project_memory_os_candidate_details_text(summary),
        warnings=[],
        metadata={"in_memory_only": True, "persisted": False},
    )


def handle_project_memory_os_review_command(
    args: list[str] | None = None,
    clock: TemporalClock | None = None,
) -> ProjectMemoryOSCandidateReviewCommandOutput:
    parsed, errors = parse_project_os_kv_args(args)
    if errors:
        return _candidate_review_error_output(
            command=_REVIEW_COMMAND,
            error=errors[0],
            message=f"Invalid arguments: {', '.join(errors)}",
            warnings=errors,
        )
    text = (parsed.get("text") or "").strip()
    if not text:
        return _candidate_review_error_output(
            command=_REVIEW_COMMAND,
            error="missing_required_flag:--text",
            message="Missing required flag: --text",
        )

    cli_action = (parsed.get("action") or "").strip().lower()
    if not cli_action:
        return _candidate_review_error_output(
            command=_REVIEW_COMMAND,
            error="missing_required_flag:--action",
            message="Missing required flag: --action",
        )
    if cli_action not in _ALLOWED_REVIEW_CLI_ACTIONS:
        return _candidate_review_error_output(
            command=_REVIEW_COMMAND,
            error="unknown_action",
            message=(
                f"Unknown --action value: {cli_action}. "
                f"Allowed: {', '.join(sorted(_ALLOWED_REVIEW_CLI_ACTIONS))}"
            ),
        )

    owner_note = (parsed.get("owner_note") or "").strip() or None
    if cli_action == "confirm-first" and not owner_note:
        return _candidate_review_error_output(
            command=_REVIEW_COMMAND,
            error="missing_required_flag:--owner-note",
            message="Missing required flag for confirm-first: --owner-note",
        )

    review_clock = _resolve_review_clock(clock)
    _, session = _run_dry_run_review_session(text, review_clock)
    candidate_ids = _sorted_candidate_ids(session)
    if not candidate_ids and cli_action != "details-only":
        return _candidate_review_error_output(
            command=_REVIEW_COMMAND,
            error="no_candidates",
            message="No candidates available for review action.",
        )

    mapped_action = _REVIEW_CLI_ACTION_MAP[cli_action]
    target_ids: list[str] = []
    if cli_action != "details-only":
        target_ids = [candidate_ids[0]]

    decision = build_owner_review_decision(
        action=mapped_action,
        candidate_ids=target_ids,
        owner_note=owner_note,
        clock=review_clock,
    )
    store = ProjectMemoryStore(clock=review_clock)
    results = apply_owner_review_decision(session, store, decision, clock=review_clock)
    decision_summary = owner_visible_decision_summary(results)
    session_summary = owner_visible_review_session_summary(session)

    summary = {
        "cli_action": cli_action,
        "action": mapped_action,
        "decision_id": decision.decision_id,
        "applied_count": decision_summary["applied_count"],
        "skipped_count": decision_summary["skipped_count"],
        "blocked_count": decision_summary["blocked_count"],
        "invalid_count": decision_summary["invalid_count"],
        "confirmed_count": session_summary["confirmed_count"],
        "rejected_count": session_summary["rejected_count"],
        "deferred_count": session_summary["deferred_count"],
        "confirmed_record_ids": decision_summary["confirmed_records"],
        "store_record_count": len(store.list_records()),
        "store_truth_record_count": len(store.list_truth_records()),
        "results": [result.as_dict() for result in results],
        "persisted": False,
        "in_memory_only": True,
        "auto_confirm": False,
        "auto_persist": False,
    }
    ok = cli_action == "details-only" or decision_summary["applied_count"] > 0 or (
        cli_action in {"reject-first", "defer-first"}
        and decision_summary["skipped_count"] == 0
    )
    if cli_action == "confirm-first" and not decision_summary["confirmed_records"]:
        ok = False
        summary["error"] = "confirm_not_applied"

    return ProjectMemoryOSCandidateReviewCommandOutput(
        command=_REVIEW_COMMAND,
        ok=ok,
        summary=summary,
        text=render_project_memory_os_review_text(summary),
        warnings=list(decision_summary.get("warnings", [])),
        metadata={"in_memory_only": True, "persisted": False},
    )


def _preview_source_name_from_text(text: str) -> str:
    tokens = tokenize_query(text)
    return "-".join(tokens) if tokens else "owner-retrieval-preview"


def _run_dry_run_review_session_for_retrieval_preview(
    text: str,
    clock: TemporalClock,
) -> tuple[Any, OwnerReviewSession]:
    dry_run = run_ingestion_dry_run_from_text(
        text=text,
        source_type="owner_provided_document",
        source_name=_preview_source_name_from_text(text),
        clock=clock,
    )
    session = create_review_session_from_dry_run(dry_run, clock=clock)
    return dry_run, session


def _retrieval_preview_error_output(
    *,
    error: str,
    message: str,
    warnings: list[str] | None = None,
) -> ProjectMemoryOSRetrievalPreviewCommandOutput:
    help_text = render_project_memory_os_status_help()
    return ProjectMemoryOSRetrievalPreviewCommandOutput(
        command=_RETRIEVE_PREVIEW_COMMAND,
        ok=False,
        summary={"error": error},
        text="\n".join(
            [
                "Project Memory OS command error.",
                "",
                message,
                "",
                help_text,
            ]
        ),
        warnings=list(warnings or [error]),
        metadata={
            "in_memory_only": True,
            "persisted": False,
            "answer_generation": False,
            "provider_tool_internet": False,
        },
    )


def _confirm_first_candidate_in_memory(
    text: str,
    owner_note: str,
    clock: TemporalClock,
) -> tuple[ProjectMemoryStore, list[str], dict[str, Any]]:
    _, session = _run_dry_run_review_session_for_retrieval_preview(text, clock)
    candidate_ids = _sorted_candidate_ids(session)
    if not candidate_ids:
        raise ValueError("no_candidates_for_retrieval_preview")

    store = ProjectMemoryStore(clock=clock)
    decision = build_owner_review_decision(
        action=OwnerReviewAction.CONFIRM.value,
        candidate_ids=[candidate_ids[0]],
        owner_note=owner_note,
        clock=clock,
    )
    results = apply_owner_review_decision(session, store, decision, clock=clock)
    decision_summary = owner_visible_decision_summary(results)
    if not decision_summary["confirmed_records"]:
        raise ValueError("confirm_not_applied_for_retrieval_preview")
    return store, list(decision_summary["confirmed_records"]), decision_summary


def render_project_memory_os_retrieval_preview_text(summary: dict[str, Any]) -> str:
    selected_ids = summary.get("selected_record_ids", [])
    why_selected = summary.get("why_selected", [])
    lines = [
        "JARVIS Project Memory OS Retrieval Preview",
        "",
        "In-memory retrieval preview surface (Stage 2G S2G-M4).",
        "",
        f"Query: {summary.get('query', '')}",
        f"Confirmed record count: {summary.get('confirmed_record_count', 0)}",
        f"Selected count: {summary.get('selected_count', 0)}",
        f"Excluded count: {summary.get('excluded_count', 0)}",
        "",
        f"Selected memory IDs: {selected_ids}",
        f"Why selected: {why_selected}",
        f"Evidence/provenance ref count: {summary.get('evidence_ref_count', 0)}",
        "",
        f"Gate mode: {summary.get('gate_mode', 'unknown')}",
        f"Gate decision: {summary.get('gate_decision', 'unknown')}",
        f"Gate status: {summary.get('gate_status', 'unknown')}",
        "",
        "Excluded preview:",
    ]
    exclusions = summary.get("top_exclusions", [])
    if exclusions:
        for item in exclusions:
            lines.append(
                "- "
                f"{item.get('record_id', 'unknown')}: "
                f"{item.get('exclusion_reasons', [])}"
            )
    else:
        lines.append("- (none)")

    lines.extend(
        [
            "",
            "answer_generation: False",
            "persistence: False",
            "provider_tool_internet: False",
            "",
            "Safety:",
            "- Preview only; no final answer generation.",
            "- In-memory only; no file persistence.",
            "- No provider/tool/internet calls.",
        ]
    )
    return "\n".join(lines)


def handle_project_memory_os_retrieve_preview_command(
    args: list[str] | None = None,
    clock: TemporalClock | None = None,
) -> ProjectMemoryOSRetrievalPreviewCommandOutput:
    parsed, errors = parse_project_os_kv_args(args)
    if errors:
        return _retrieval_preview_error_output(
            error=errors[0],
            message=f"Invalid arguments: {', '.join(errors)}",
            warnings=errors,
        )

    text = (parsed.get("text") or "").strip()
    if not text:
        return _retrieval_preview_error_output(
            error="missing_required_flag:--text",
            message="Missing required flag: --text",
        )

    query_text = (parsed.get("query") or "").strip()
    if not query_text:
        return _retrieval_preview_error_output(
            error="missing_required_flag:--query",
            message="Missing required flag: --query",
        )

    owner_note = (
        (parsed.get("owner_note") or "").strip() or _DEFAULT_RETRIEVAL_PREVIEW_OWNER_NOTE
    )
    preview_clock = _resolve_review_clock(clock)

    try:
        store, confirmed_record_ids, _confirm_summary = _confirm_first_candidate_in_memory(
            text,
            owner_note,
            preview_clock,
        )
    except ValueError as exc:
        return _retrieval_preview_error_output(
            error=str(exc),
            message=str(exc).replace("_", " "),
        )

    retrieval_query = RetrievalQuery(
        query_text=query_text,
        scope=RetrievalScope.PROJECT.value,
        mode=RetrievalMode.TRUTH.value,
        max_records=3,
        max_evidence_refs=5,
        relevance_threshold=0.1,
        include_historical=False,
        include_candidates=False,
        require_evidence=True,
    )
    retrieval_result = retrieve_project_memory(
        store,
        retrieval_query,
        clock=preview_clock,
    )
    retrieval_summary = owner_visible_retrieval_summary(retrieval_result)
    selected_cards = retrieval_summary.get("selected_cards", [])
    why_selected = selected_cards[0].get("why_selected", []) if selected_cards else []
    gate_status = (
        retrieval_result.selected[0].state
        if retrieval_result.selected
        else "no_selection"
    )

    summary = {
        "query": query_text,
        "owner_note": owner_note,
        "confirmed_record_count": len(confirmed_record_ids),
        "confirmed_record_ids": confirmed_record_ids,
        "selected_count": retrieval_summary.get("selected_count", 0),
        "excluded_count": retrieval_summary.get("excluded_count", 0),
        "blocked_count": retrieval_summary.get("blocked_count", 0),
        "needs_review_count": retrieval_summary.get("needs_review_count", 0),
        "selected_record_ids": retrieval_result.selected_record_ids(),
        "selected_cards": selected_cards,
        "why_selected": why_selected,
        "top_exclusions": retrieval_summary.get("top_exclusions", []),
        "evidence_ref_count": retrieval_summary.get("evidence_ref_count", 0),
        "gate_mode": retrieval_result.query.mode,
        "gate_decision": retrieval_result.summary,
        "gate_status": gate_status,
        "result_id": retrieval_result.result_id,
        "answer_generation": False,
        "persistence": False,
        "provider_tool_internet": False,
        "in_memory_only": True,
        "warnings": list(retrieval_summary.get("warnings", [])),
        "recommended_next_action": retrieval_summary.get("recommended_next_action"),
    }

    return ProjectMemoryOSRetrievalPreviewCommandOutput(
        command=_RETRIEVE_PREVIEW_COMMAND,
        ok=summary["selected_count"] >= 1,
        summary=summary,
        text=render_project_memory_os_retrieval_preview_text(summary),
        warnings=list(summary["warnings"]),
        metadata={
            "in_memory_only": True,
            "persisted": False,
            "answer_generation": False,
            "provider_tool_internet": False,
            "release_tag_created": False,
        },
    )


def _lookup_store_record(
    store: ProjectMemoryStore,
    record_id: str,
) -> Any | None:
    for record in store.list_records():
        if record.record_id == record_id:
            return record
    return None


def _build_restricted_answer_from_selection(
    store: ProjectMemoryStore,
    retrieval_result: Any,
) -> tuple[str, dict[str, Any]]:
    if not retrieval_result.selected:
        return "", {
            "selected_count": 0,
            "selected_record_ids": [],
            "evidence_refs": [],
            "why_selected": [],
        }

    decision = retrieval_result.selected[0]
    record = _lookup_store_record(store, decision.record_id)
    memory_value = record.value if record is not None else decision.value_preview
    evidence_refs = sorted(set(decision.evidence_refs))
    answer_parts = [f"Confirmed memory record {decision.record_id}: {memory_value}"]
    if evidence_refs:
        answer_parts.append(f"Evidence/provenance refs: {', '.join(evidence_refs)}")

    return "\n".join(answer_parts), {
        "selected_count": len(retrieval_result.selected),
        "selected_record_ids": retrieval_result.selected_record_ids(),
        "evidence_refs": evidence_refs,
        "why_selected": list(decision.reasons),
        "record_key": decision.key,
        "value_preview": decision.value_preview,
    }


def _answer_error_output(
    *,
    error: str,
    message: str,
    query: str = "",
    warnings: list[str] | None = None,
) -> ProjectMemoryOSAnswerCommandOutput:
    help_text = render_project_memory_os_status_help()
    summary = {
        "error": error,
        "query": query,
        "restricted_answer": "",
        "selected_count": 0,
        "answer_source": "confirmed_memory_only",
        "provider_tool_internet": False,
        "persistence": False,
        "limitation": _MEMORY_ANSWER_LIMITATION,
    }
    return ProjectMemoryOSAnswerCommandOutput(
        command=_ANSWER_COMMAND,
        ok=False,
        answer="",
        summary=summary,
        text="\n".join(
            [
                "Project Memory OS command error.",
                "",
                message,
                "",
                help_text,
            ]
        ),
        warnings=list(warnings or [error]),
        metadata={
            "in_memory_only": True,
            "persisted": False,
            "provider_tool_internet": False,
            "answer_source": "confirmed_memory_only",
        },
    )


def render_project_memory_os_answer_text(summary: dict[str, Any]) -> str:
    evidence_refs = summary.get("evidence_refs", [])
    lines = [
        "JARVIS Project Memory OS Answer",
        "",
        "Restricted in-memory answer surface (Stage 2G S2G-M5).",
        "",
        f"Question: {summary.get('query', '')}",
        "",
        "Restricted answer:",
        summary.get("restricted_answer", "") or "(none)",
        "",
        f"selected_count: {summary.get('selected_count', 0)}",
        f"Evidence/provenance refs: {evidence_refs}",
        f"answer_source: {summary.get('answer_source', 'confirmed_memory_only')}",
        f"provider_tool_internet: {summary.get('provider_tool_internet', False)}",
        f"persistence: {summary.get('persistence', False)}",
        "",
        f"Limitation: {summary.get('limitation', _MEMORY_ANSWER_LIMITATION)}",
        "",
        "Safety:",
        "- Confirmed memory only; no candidate/unconfirmed truth.",
        "- In-memory only; no file persistence.",
        "- No provider/tool/internet calls.",
    ]
    if summary.get("why_selected"):
        lines.extend(["", f"Why selected: {summary.get('why_selected')}"])
    return "\n".join(lines)


def handle_project_memory_os_answer_command(
    args: list[str] | None = None,
    clock: TemporalClock | None = None,
) -> ProjectMemoryOSAnswerCommandOutput:
    parsed, errors = parse_project_os_kv_args(args)
    if errors:
        return _answer_error_output(
            error=errors[0],
            message=f"Invalid arguments: {', '.join(errors)}",
            warnings=errors,
        )

    text = (parsed.get("text") or "").strip()
    if not text:
        return _answer_error_output(
            error="missing_required_flag:--text",
            message="Missing required flag: --text",
        )

    query_text = (parsed.get("query") or "").strip()
    if not query_text:
        return _answer_error_output(
            error="missing_required_flag:--query",
            message="Missing required flag: --query",
        )

    owner_note = (
        (parsed.get("owner_note") or "").strip() or _DEFAULT_MEMORY_ANSWER_OWNER_NOTE
    )
    answer_clock = _resolve_review_clock(clock)

    try:
        store, confirmed_record_ids, _confirm_summary = _confirm_first_candidate_in_memory(
            text,
            owner_note,
            answer_clock,
        )
    except ValueError as exc:
        return _answer_error_output(
            error=str(exc),
            message=str(exc).replace("_", " "),
            query=query_text,
        )

    retrieval_query = RetrievalQuery(
        query_text=query_text,
        scope=RetrievalScope.PROJECT.value,
        mode=RetrievalMode.TRUTH.value,
        max_records=3,
        max_evidence_refs=5,
        relevance_threshold=0.1,
        include_historical=False,
        include_candidates=False,
        require_evidence=True,
    )
    retrieval_result = retrieve_project_memory(
        store,
        retrieval_query,
        clock=answer_clock,
    )
    retrieval_summary = owner_visible_retrieval_summary(retrieval_result)
    restricted_answer, selection_detail = _build_restricted_answer_from_selection(
        store,
        retrieval_result,
    )

    if not retrieval_result.selected or not restricted_answer:
        summary = {
            "query": query_text,
            "owner_note": owner_note,
            "confirmed_record_count": len(confirmed_record_ids),
            "confirmed_record_ids": confirmed_record_ids,
            "selected_count": 0,
            "restricted_answer": "",
            "evidence_refs": [],
            "answer_source": "confirmed_memory_only",
            "provider_tool_internet": False,
            "persistence": False,
            "limitation": _MEMORY_ANSWER_LIMITATION,
            "error": "no_confirmed_memory_selected",
            "top_exclusions": retrieval_summary.get("top_exclusions", []),
        }
        return ProjectMemoryOSAnswerCommandOutput(
            command=_ANSWER_COMMAND,
            ok=False,
            answer="",
            summary=summary,
            text=render_project_memory_os_answer_text(summary),
            warnings=["no_confirmed_memory_selected"],
            metadata={
                "in_memory_only": True,
                "persisted": False,
                "provider_tool_internet": False,
                "answer_source": "confirmed_memory_only",
            },
        )

    summary = {
        "query": query_text,
        "owner_note": owner_note,
        "confirmed_record_count": len(confirmed_record_ids),
        "confirmed_record_ids": confirmed_record_ids,
        "selected_count": selection_detail["selected_count"],
        "selected_record_ids": selection_detail["selected_record_ids"],
        "why_selected": selection_detail["why_selected"],
        "evidence_refs": selection_detail["evidence_refs"],
        "restricted_answer": restricted_answer,
        "answer_source": "confirmed_memory_only",
        "provider_tool_internet": False,
        "persistence": False,
        "limitation": _MEMORY_ANSWER_LIMITATION,
        "gate_mode": retrieval_result.query.mode,
        "gate_status": retrieval_result.selected[0].state,
        "result_id": retrieval_result.result_id,
        "in_memory_only": True,
        "warnings": list(retrieval_summary.get("warnings", [])),
    }

    return ProjectMemoryOSAnswerCommandOutput(
        command=_ANSWER_COMMAND,
        ok=True,
        answer=restricted_answer,
        summary=summary,
        text=render_project_memory_os_answer_text(summary),
        warnings=list(summary["warnings"]),
        metadata={
            "in_memory_only": True,
            "persisted": False,
            "provider_tool_internet": False,
            "answer_source": "confirmed_memory_only",
            "release_tag_created": False,
        },
    )


def _prepare_owner_report_memory_context(
    text: str,
    owner_note: str,
    clock: TemporalClock,
) -> tuple[ProjectMemoryStore, list[str], list[Any]]:
    _, session = _run_dry_run_review_session_for_retrieval_preview(text, clock)
    candidates = list(session.candidates)
    candidate_ids = _sorted_candidate_ids(session)
    if not candidate_ids:
        raise ValueError("no_candidates_for_owner_report")

    store = ProjectMemoryStore(clock=clock)
    decision = build_owner_review_decision(
        action=OwnerReviewAction.CONFIRM.value,
        candidate_ids=[candidate_ids[0]],
        owner_note=owner_note,
        clock=clock,
    )
    results = apply_owner_review_decision(session, store, decision, clock=clock)
    decision_summary = owner_visible_decision_summary(results)
    if not decision_summary["confirmed_records"]:
        raise ValueError("confirm_not_applied_for_owner_report")
    return store, list(decision_summary["confirmed_records"]), candidates


def _owner_report_error_output(
    *,
    error: str,
    message: str,
    warnings: list[str] | None = None,
) -> ProjectMemoryOSOwnerReportCommandOutput:
    help_text = render_project_memory_os_status_help()
    summary = {
        "error": error,
        "health_status": "unknown",
        "finding_count": 0,
        "conflict_count": 0,
        "dedupe_group_count": 0,
        "safety_status": "unknown",
        "confirmed_record_count": 0,
        "retrieval_selected_count": 0,
        "persistence": False,
        "auto_fix": False,
        "provider_tool_internet": False,
        "answer_generation": False,
        "limitation": _OWNER_REPORT_LIMITATION,
    }
    return ProjectMemoryOSOwnerReportCommandOutput(
        command=_OWNER_REPORT_COMMAND,
        ok=False,
        summary=summary,
        text="\n".join(
            [
                "Project Memory OS command error.",
                "",
                message,
                "",
                help_text,
            ]
        ),
        warnings=list(warnings or [error]),
        metadata={
            "in_memory_only": True,
            "persisted": False,
            "auto_fix": False,
            "provider_tool_internet": False,
            "answer_generation": False,
        },
    )


def render_project_memory_os_owner_report_text(summary: dict[str, Any]) -> str:
    lines = [
        "JARVIS Project Memory OS Owner Report",
        "",
        "In-memory health/conflict/safety owner report (Stage 2G S2G-M6).",
        "",
        f"health_status: {summary.get('health_status', 'unknown')}",
        f"finding_count: {summary.get('finding_count', 0)}",
        f"conflict_count: {summary.get('conflict_count', 0)}",
        f"conflict_preview_count: {summary.get('conflict_preview_count', 0)}",
        f"dedupe_group_count: {summary.get('dedupe_group_count', 0)}",
        f"safety_status: {summary.get('safety_status', 'unknown')}",
        f"confirmed_record_count: {summary.get('confirmed_record_count', 0)}",
        f"retrieval_selected_count: {summary.get('retrieval_selected_count', 0)}",
        "",
        "Health findings preview:",
    ]
    top_health = summary.get("top_health_findings", [])
    if top_health:
        for item in top_health:
            lines.append(
                f"- {item.get('title', 'unknown')} "
                f"({item.get('severity', 'unknown')})"
            )
    else:
        lines.append("- (none)")

    lines.extend(["", "Conflict preview:"])
    top_conflicts = summary.get("top_conflicts", [])
    if top_conflicts:
        for item in top_conflicts:
            lines.append(
                f"- {item.get('kind', 'unknown')}: {item.get('conflict_id', 'unknown')}"
            )
    else:
        lines.append("- (none)")

    lines.extend(["", "Safety findings preview:"])
    top_safety = summary.get("top_safety_findings", [])
    if top_safety:
        for item in top_safety:
            lines.append(
                f"- {item.get('title', 'unknown')} "
                f"({item.get('state', 'unknown')})"
            )
    else:
        lines.append("- (none)")

    lines.extend(
        [
            "",
            f"persistence: {summary.get('persistence', False)}",
            f"auto_fix: {summary.get('auto_fix', False)}",
            f"provider_tool_internet: {summary.get('provider_tool_internet', False)}",
            f"answer_generation: {summary.get('answer_generation', False)}",
            "",
            f"Limitation: {summary.get('limitation', _OWNER_REPORT_LIMITATION)}",
            "",
            "Safety:",
            "- Read-only owner report; no auto-fix or persistence.",
            "- Confirmed-memory-only proof inside this command invocation.",
            "- No provider/tool/internet execution.",
        ]
    )
    return "\n".join(lines)


def handle_project_memory_os_owner_report_command(
    args: list[str] | None = None,
    clock: TemporalClock | None = None,
) -> ProjectMemoryOSOwnerReportCommandOutput:
    parsed, errors = parse_project_os_kv_args(args)
    if errors:
        return _owner_report_error_output(
            error=errors[0],
            message=f"Invalid arguments: {', '.join(errors)}",
            warnings=errors,
        )

    text = (parsed.get("text") or "").strip()
    if not text:
        return _owner_report_error_output(
            error="missing_required_flag:--text",
            message="Missing required flag: --text",
        )

    query_text = (parsed.get("query") or "").strip()
    owner_note = (
        (parsed.get("owner_note") or "").strip() or _DEFAULT_OWNER_REPORT_OWNER_NOTE
    )
    report_clock = _resolve_review_clock(clock)

    try:
        store, confirmed_record_ids, candidates = _prepare_owner_report_memory_context(
            text,
            owner_note,
            report_clock,
        )
    except ValueError as exc:
        return _owner_report_error_output(
            error=str(exc),
            message=str(exc).replace("_", " "),
        )

    health_report = build_memory_health_report(
        store=store,
        candidates=candidates,
        clock=report_clock,
    )
    health_summary = owner_visible_health_summary(health_report)

    conflict_report = build_conflict_dedupe_preview_report(
        store=store,
        candidates=candidates,
        clock=report_clock,
    )
    conflict_summary = owner_visible_conflict_dedupe_summary(conflict_report)

    first_candidate = sorted(candidates, key=lambda item: item.candidate_id)[0]
    safety_result = evaluate_candidate_safety(
        first_candidate,
        store=store,
        clock=report_clock,
        owner_confirmation_present=True,
    )
    safety_summary = owner_visible_safety_summary(safety_result)

    retrieval_selected_count = 0
    retrieval_warnings: list[str] = []
    if query_text:
        retrieval_result = retrieve_project_memory(
            store,
            RetrievalQuery(
                query_text=query_text,
                scope=RetrievalScope.PROJECT.value,
                mode=RetrievalMode.TRUTH.value,
                max_records=3,
                max_evidence_refs=5,
                relevance_threshold=0.1,
                include_historical=False,
                include_candidates=False,
                require_evidence=True,
            ),
            clock=report_clock,
        )
        retrieval_summary = owner_visible_retrieval_summary(retrieval_result)
        retrieval_selected_count = retrieval_summary.get("selected_count", 0)
        retrieval_warnings = list(retrieval_summary.get("warnings", []))

    summary = {
        "query": query_text or None,
        "owner_note": owner_note,
        "health_status": health_summary.get("status", "unknown"),
        "finding_count": health_summary.get("finding_count", 0),
        "health_blocker_count": health_summary.get("blocker_count", 0),
        "top_health_findings": health_summary.get("top_findings", []),
        "conflict_status": conflict_summary.get("status", "unknown"),
        "conflict_count": conflict_summary.get("conflict_count", 0),
        "conflict_preview_count": conflict_summary.get("conflict_count", 0),
        "dedupe_group_count": conflict_summary.get("dedupe_group_count", 0),
        "top_conflicts": conflict_summary.get("top_conflicts", []),
        "top_dedupe_groups": conflict_summary.get("top_dedupe_groups", []),
        "safety_status": safety_result.state,
        "safety_risk_level": safety_result.risk_level,
        "safety_confirmable": safety_result.can_owner_confirm,
        "top_safety_findings": safety_summary.get("top_findings", []),
        "confirmed_record_count": len(confirmed_record_ids),
        "confirmed_record_ids": confirmed_record_ids,
        "confirmed_memory_only": True,
        "retrieval_selected_count": retrieval_selected_count,
        "persistence": False,
        "auto_fix": False,
        "provider_tool_internet": False,
        "answer_generation": False,
        "limitation": _OWNER_REPORT_LIMITATION,
        "in_memory_only": True,
    }

    warnings = retrieval_warnings
    if health_summary.get("blocker_count", 0):
        warnings.append("health_blockers_present")
    if conflict_summary.get("blocker_count", 0):
        warnings.append("conflict_blockers_present")
    if safety_result.state == "blocked":
        warnings.append("safety_blockers_present")

    return ProjectMemoryOSOwnerReportCommandOutput(
        command=_OWNER_REPORT_COMMAND,
        ok=True,
        summary=summary,
        text=render_project_memory_os_owner_report_text(summary),
        warnings=sorted(set(warnings)),
        metadata={
            "in_memory_only": True,
            "persisted": False,
            "auto_fix": False,
            "provider_tool_internet": False,
            "answer_generation": False,
            "release_tag_created": False,
        },
    )
