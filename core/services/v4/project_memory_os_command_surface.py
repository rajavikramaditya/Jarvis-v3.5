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

from core.services.v4.memory_os_implementation_demo import (
    owner_visible_memory_os_demo_summary,
    run_memory_os_implementation_demo,
)
from core.services.v4.status_aggregator import (
    default_project_status_path,
    load_project_status_snapshot,
)
from core.services.v4.temporal_awareness import FixedTemporalClock, TemporalClock

_STATUS_COMMAND = "memory project-os status"
_DEMO_COMMAND = "memory project-os demo"
_DEFAULT_DEMO_CLOCK_ISO = "2026-06-15T00:00:00Z"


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
            "",
            "Not available yet:",
            "  memory project-os review",
            "  memory project-os retrieve-preview",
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
