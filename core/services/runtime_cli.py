# =========================================================
# FILE: core/services/runtime_cli.py
# JARVIS v3.5 - RUNTIME CLI INTERFACE (Phase 10)
# =========================================================
#
# CONTRACT:
# - Phase 10 operator interface over authoritative runtime_outcome_harness.
# - run-goal: full goal-to-outcome via run_goal_outcome().
# - inspect-run: read-only inspection of run, artifact, memory, reflection.
# - replay-eval: regression evaluation via RuntimeReplayHarness (optional gate).
# - Legacy submit_runtime_goal() retained for dev run-submission only.
# - Callable functions; no import-time execution or printing (except CLI helpers).
# - Fail closed on invalid input/config.
# - No main.py, legacy orchestrator, or reasoning integration.
# - No modifications to RuntimeStore, AgentRuntime, contracts, or ports.
# =========================================================

import argparse
import json
import sys
from pathlib import Path
from uuid import uuid4

from core.contracts.runtime import GoalRequest
from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime
from core.services.runtime_link import (
    RuntimeLinkConfig,
    RuntimeSubmissionHarness,
)
from core.services.runtime_outcome_harness import (
    AUTHORITATIVE_ENTRY,
    RuntimeOutcomeHarness,
    run_goal_outcome,
)
from core.services.runtime_replay_harness import RuntimeReplayHarness
from core.services.autonomy_event_log import AutonomyEventLog
from core.services.autonomy_proposal_store import AutonomyProposalStore
from core.services.autonomy_runtime_harness import AutonomyRuntimeHarness
from core.services.controlled_autonomy_service import ControlledAutonomyService
from core.services.runtime_backup_service import RuntimeBackupService
from core.services.runtime_diagnostics_service import RuntimeDiagnosticsService
from core.services.runtime_health_service import RuntimeHealthService
from core.services.runtime_store import RuntimeStore
from core.storage.runtime_storage_adapter import open_authoritative_runtime_store

DEFAULT_STORE_PATH = "data/runtime/lifecycle_store.json"
DEFAULT_MEMORY_PATH = "data/runtime/memory_store.json"
DEFAULT_MARKER_PATH = "data/runtime/recovery_marker.json"
DEFAULT_EVENT_LOG_PATH = "data/runtime/lifecycle_store.events.jsonl"
DEFAULT_AUTONOMY_STORE_PATH = "data/runtime/autonomy_proposals.json"
DEFAULT_AUTONOMY_EVENT_LOG_PATH = "data/runtime/autonomy_proposals.events.jsonl"


def run_goal_cli(
    *,
    goal: str,
    path: str,
    base_dir: str | Path,
    store_path: str | Path = DEFAULT_STORE_PATH,
    memory_path: str | Path = DEFAULT_MEMORY_PATH,
    planning_context=None,
) -> dict:
    """Run authoritative goal-to-outcome path and return operator-facing summary."""
    goal_input = {
        "goal": _require_text(goal, "goal"),
        "path": _normalize_path(path),
    }
    normalized_base = _require_text(str(base_dir), "base_dir")
    normalized_store = _require_text(str(store_path), "store_path")
    normalized_memory = _require_text(str(memory_path), "memory_path")

    outcome = run_goal_outcome(
        goal_input,
        normalized_base,
        store_path=normalized_store,
        memory_path=normalized_memory,
        planning_context=planning_context,
    )

    return summarize_outcome_result(outcome)


def summarize_outcome_result(outcome: dict) -> dict:
    if not isinstance(outcome, dict):
        raise ValueError("outcome_must_be_dict")

    run = outcome.get("run") or {}
    artifact = outcome.get("artifact")
    reflection = outcome.get("reflection")
    verification = outcome.get("verification") or {}
    memory_records = outcome.get("memory_records") or []

    artifact_summary = None
    if isinstance(artifact, dict):
        metadata = artifact.get("metadata") if isinstance(artifact.get("metadata"), dict) else {}
        artifact_summary = {
            "artifact_id": artifact.get("artifact_id"),
            "uri": artifact.get("uri"),
            "sha256": artifact.get("sha256"),
            "operation": metadata.get("operation"),
            "path": metadata.get("path"),
        }

    reflection_summary = None
    if isinstance(reflection, dict):
        reflection_summary = {
            "reflection_id": reflection.get("reflection_id"),
            "summary": reflection.get("summary"),
            "run_id": reflection.get("run_id"),
        }

    failure_details = None
    if outcome.get("completed") is not True:
        failure_details = {
            "run_status": run.get("status"),
            "verified": outcome.get("verified"),
            "verification_passed": verification.get("passed"),
            "artifact_present": artifact is not None,
        }

    return {
        "interface": "runtime_cli",
        "command": "run-goal",
        "authoritative_entry": outcome.get("authoritative_entry", AUTHORITATIVE_ENTRY),
        "run_id": run.get("run_id"),
        "status": run.get("status"),
        "completed": outcome.get("completed"),
        "verified": outcome.get("verified"),
        "learning_processed": outcome.get("learning_processed"),
        "lifecycle_stages": list(outcome.get("lifecycle_stages") or []),
        "artifact": artifact_summary,
        "memory_ingest": {
            "processed": outcome.get("learning_processed"),
            "count": len(memory_records),
            "memory_ids": [
                record.get("memory_id")
                for record in memory_records
                if isinstance(record, dict) and record.get("memory_id")
            ],
        },
        "reflection": reflection_summary,
        "failure_details": failure_details,
    }


def inspect_run_cli(
    *,
    run_id: str,
    store_path: str | Path = DEFAULT_STORE_PATH,
    memory_path: str | Path = DEFAULT_MEMORY_PATH,
) -> dict:
    """Read-only inspection of a persisted run and related records."""
    normalized_run_id = _require_text(run_id, "run_id")
    normalized_store = _require_text(str(store_path), "store_path")
    normalized_memory = _require_text(str(memory_path), "memory_path")

    runtime = AgentRuntime(open_authoritative_runtime_store(normalized_store))
    memory_service = MemoryService(normalized_memory)

    run = runtime.get_run(normalized_run_id)
    if run is None:
        raise ValueError("unknown_run_id")

    tasks = [task.to_dict() for task in runtime.list_tasks(normalized_run_id)]
    reflections = [
        reflection.to_dict()
        for reflection in runtime.list_reflections(normalized_run_id)
    ]

    artifact_links = runtime.list_artifact_links(parent_id=normalized_run_id)
    artifacts = []
    for link in artifact_links:
        artifact = runtime.get_artifact(link.child_id)
        if artifact is not None:
            artifacts.append(artifact.to_dict())

    memory_records = [
        item.to_dict()
        for item in memory_service.list_by_kind("episodic")
        if item.run_id == normalized_run_id
    ]

    return {
        "interface": "runtime_cli",
        "command": "inspect-run",
        "run_id": normalized_run_id,
        "status": run.status,
        "objective": run.objective,
        "tasks": tasks,
        "artifacts": artifacts,
        "artifact_count": len(artifacts),
        "memory_records": memory_records,
        "memory_count": len(memory_records),
        "reflections": reflections,
        "reflection_count": len(reflections),
    }


def health_cli(
    *,
    store_path: str | Path = DEFAULT_STORE_PATH,
    memory_path: str | Path = DEFAULT_MEMORY_PATH,
    marker_path: str | Path = DEFAULT_MARKER_PATH,
) -> dict:
    service = RuntimeHealthService()
    status = service.service_status(
        store_path=str(store_path),
        memory_path=str(memory_path),
        marker_path=str(marker_path),
    )
    return {
        "interface": "runtime_cli",
        "command": "health",
        **status,
    }


def export_cli(
    *,
    export_dir: str | Path,
    store_path: str | Path = DEFAULT_STORE_PATH,
    memory_path: str | Path = DEFAULT_MEMORY_PATH,
    event_log_path: str | Path | None = DEFAULT_EVENT_LOG_PATH,
) -> dict:
    export_dir = _require_text(str(export_dir), "export_dir")
    service = RuntimeBackupService()
    manifest = service.export_bundle(
        export_dir,
        store_path=str(store_path),
        memory_path=str(memory_path),
        event_log_path=str(event_log_path) if event_log_path else None,
    )
    return {
        "interface": "runtime_cli",
        "command": "export",
        "export_dir": export_dir,
        "manifest": manifest,
    }


def restore_cli(
    *,
    export_dir: str | Path,
    store_path: str | Path = DEFAULT_STORE_PATH,
    memory_path: str | Path = DEFAULT_MEMORY_PATH,
    event_log_path: str | Path | None = DEFAULT_EVENT_LOG_PATH,
    dry_run: bool = False,
) -> dict:
    export_dir = _require_text(str(export_dir), "export_dir")
    service = RuntimeBackupService()
    result = service.restore_bundle(
        export_dir,
        store_path=str(store_path),
        memory_path=str(memory_path),
        event_log_path=str(event_log_path) if event_log_path else None,
        dry_run=dry_run,
    )
    return {
        "interface": "runtime_cli",
        "command": "restore",
        "export_dir": export_dir,
        "dry_run": dry_run,
        **result,
    }


def replay_eval_cli(
    *,
    base_dir: str | Path,
    store_path: str | Path = DEFAULT_STORE_PATH,
    memory_path: str | Path = DEFAULT_MEMORY_PATH,
    report_path: str | Path | None = None,
) -> dict:
    """Run golden + stored replay regression evaluation."""
    normalized_base = _require_text(str(base_dir), "base_dir")
    normalized_store = _require_text(str(store_path), "store_path")
    normalized_memory = _require_text(str(memory_path), "memory_path")

    base_path = Path(normalized_base)
    if not base_path.is_dir():
        raise ValueError("base_dir_must_be_directory")

    runtime = AgentRuntime(open_authoritative_runtime_store(normalized_store))
    memory_service = MemoryService(normalized_memory)
    outcome_harness = RuntimeOutcomeHarness(runtime, memory_service)
    replay_harness = RuntimeReplayHarness(outcome_harness)
    report = replay_harness.run_regression_eval(normalized_base)

    summary = report.get("summary") or {}
    passed = report.get("passed") is True
    result = {
        "interface": "runtime_cli",
        "command": "replay-eval",
        "status": "passed" if passed else "failed",
        "passed": passed,
        "total": summary.get("total", 0),
        "pass_count": summary.get("pass", 0),
        "fail_count": summary.get("fail", 0),
        "regression_count": summary.get("regression", 0),
        "measurable_changes": summary.get("measurable_changes", 0),
        "suite": report.get("suite"),
        "suites": report.get("suites"),
        "failures": [
            {
                "case_id": case.get("case_id"),
                "case_kind": case.get("case_kind"),
                "comparison_status": (case.get("comparison") or {}).get("status"),
            }
            for case in report.get("failures") or []
        ],
        "report_summary": {
            "service": report.get("service"),
            "suite": report.get("suite"),
            "summary": summary,
            "failure_count": len(report.get("failures") or []),
        },
    }

    if report_path is not None:
        normalized_report = _require_text(str(report_path), "report_path")
        report_file = Path(normalized_report)
        report_file.parent.mkdir(parents=True, exist_ok=True)
        report_file.write_text(
            json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        result["report_path"] = str(report_file)

    return result


def diagnose_cli(
    *,
    run_id: str,
    store_path: str | Path = DEFAULT_STORE_PATH,
    memory_path: str | Path = DEFAULT_MEMORY_PATH,
    marker_path: str | Path = DEFAULT_MARKER_PATH,
) -> dict:
    service = RuntimeDiagnosticsService()
    report = service.diagnose_run(
        _require_text(run_id, "run_id"),
        store_path=str(store_path),
        memory_path=str(memory_path),
        marker_path=str(marker_path),
    )
    return {
        "interface": "runtime_cli",
        "command": "diagnose",
        **report,
    }


def _build_autonomy_service(
    autonomy_store_path=DEFAULT_AUTONOMY_STORE_PATH,
    autonomy_event_log_path=DEFAULT_AUTONOMY_EVENT_LOG_PATH,
) -> ControlledAutonomyService:
    store = AutonomyProposalStore(
        _require_text(str(autonomy_store_path), "autonomy_store_path"),
    )
    event_log = AutonomyEventLog(
        _require_text(str(autonomy_event_log_path), "autonomy_event_log_path"),
    )
    return ControlledAutonomyService(store, event_log)


def _build_autonomy_harness(
    autonomy_store_path=DEFAULT_AUTONOMY_STORE_PATH,
    autonomy_event_log_path=DEFAULT_AUTONOMY_EVENT_LOG_PATH,
) -> AutonomyRuntimeHarness:
    return AutonomyRuntimeHarness(
        store_path=_require_text(str(autonomy_store_path), "autonomy_store_path"),
        event_log_path=_require_text(
            str(autonomy_event_log_path),
            "autonomy_event_log_path",
        ),
    )


def _summarize_proposal(proposal: dict) -> dict:
    status = proposal.get("status")
    if status == ControlledAutonomyService.STATUS_APPROVED:
        approval_state = "approved"
    elif status == ControlledAutonomyService.STATUS_PROPOSED:
        approval_state = "pending"
    else:
        approval_state = status

    return {
        "proposal_id": proposal.get("proposal_id"),
        "status": status,
        "risk_level": proposal.get("risk_level"),
        "approval_state": approval_state,
        "goal_input": proposal.get("goal_input"),
        "suggestion_text": proposal.get("suggestion_text"),
        "decided_by": proposal.get("decided_by"),
        "decision_rationale": proposal.get("decision_rationale"),
        "run_id": proposal.get("run_id"),
        "executed": proposal.get("executed"),
    }


def autonomy_enable_cli(
    *,
    autonomy_store_path=DEFAULT_AUTONOMY_STORE_PATH,
    autonomy_event_log_path=DEFAULT_AUTONOMY_EVENT_LOG_PATH,
) -> dict:
    service = _build_autonomy_service(autonomy_store_path, autonomy_event_log_path)
    settings = service.enable()
    return {
        "interface": "runtime_cli",
        "command": "autonomy-enable",
        "ok": True,
        "enabled": settings.get("enabled") is True,
        "settings": settings,
    }


def autonomy_disable_cli(
    *,
    autonomy_store_path=DEFAULT_AUTONOMY_STORE_PATH,
    autonomy_event_log_path=DEFAULT_AUTONOMY_EVENT_LOG_PATH,
) -> dict:
    service = _build_autonomy_service(autonomy_store_path, autonomy_event_log_path)
    settings = service.disable()
    return {
        "interface": "runtime_cli",
        "command": "autonomy-disable",
        "ok": True,
        "enabled": settings.get("enabled") is True,
        "settings": settings,
    }


def autonomy_propose_cli(
    *,
    goal: str,
    path: str,
    suggestion: str,
    risk_level: str = "read",
    autonomy_store_path=DEFAULT_AUTONOMY_STORE_PATH,
    autonomy_event_log_path=DEFAULT_AUTONOMY_EVENT_LOG_PATH,
) -> dict:
    service = _build_autonomy_service(autonomy_store_path, autonomy_event_log_path)
    proposal = service.create_proposal(
        goal_input={"goal": _require_text(goal, "goal"), "path": _normalize_path(path)},
        suggestion_text=_require_text(suggestion, "suggestion"),
        risk_level=risk_level,
    )
    summary = _summarize_proposal(proposal)
    return {
        "interface": "runtime_cli",
        "command": "autonomy-propose",
        "ok": True,
        "proposal": summary,
        **summary,
    }


def autonomy_list_cli(
    *,
    status: str | None = None,
    autonomy_store_path=DEFAULT_AUTONOMY_STORE_PATH,
    autonomy_event_log_path=DEFAULT_AUTONOMY_EVENT_LOG_PATH,
) -> dict:
    service = _build_autonomy_service(autonomy_store_path, autonomy_event_log_path)
    proposals = service.list_proposals(status=status)
    summaries = [_summarize_proposal(proposal) for proposal in proposals]
    settings = service.get_settings()
    return {
        "interface": "runtime_cli",
        "command": "autonomy-list",
        "ok": True,
        "enabled": settings.get("enabled") is True,
        "count": len(summaries),
        "proposals": summaries,
    }


def autonomy_approve_cli(
    *,
    proposal_id: str,
    decided_by: str = "operator",
    rationale: str = "",
    autonomy_store_path=DEFAULT_AUTONOMY_STORE_PATH,
    autonomy_event_log_path=DEFAULT_AUTONOMY_EVENT_LOG_PATH,
) -> dict:
    service = _build_autonomy_service(autonomy_store_path, autonomy_event_log_path)
    proposal = service.approve(
        _require_text(proposal_id, "proposal_id"),
        decided_by=decided_by,
        rationale=rationale,
    )
    summary = _summarize_proposal(proposal)
    return {
        "interface": "runtime_cli",
        "command": "autonomy-approve",
        "ok": True,
        "proposal": summary,
        **summary,
    }


def autonomy_reject_cli(
    *,
    proposal_id: str,
    decided_by: str = "operator",
    rationale: str = "",
    autonomy_store_path=DEFAULT_AUTONOMY_STORE_PATH,
    autonomy_event_log_path=DEFAULT_AUTONOMY_EVENT_LOG_PATH,
) -> dict:
    service = _build_autonomy_service(autonomy_store_path, autonomy_event_log_path)
    proposal = service.reject(
        _require_text(proposal_id, "proposal_id"),
        decided_by=decided_by,
        rationale=rationale,
    )
    summary = _summarize_proposal(proposal)
    return {
        "interface": "runtime_cli",
        "command": "autonomy-reject",
        "ok": True,
        "proposal": summary,
        **summary,
    }


def autonomy_expire_cli(
    *,
    proposal_id: str,
    rationale: str = "expired",
    autonomy_store_path=DEFAULT_AUTONOMY_STORE_PATH,
    autonomy_event_log_path=DEFAULT_AUTONOMY_EVENT_LOG_PATH,
) -> dict:
    service = _build_autonomy_service(autonomy_store_path, autonomy_event_log_path)
    proposal = service.expire(
        _require_text(proposal_id, "proposal_id"),
        rationale=rationale,
    )
    summary = _summarize_proposal(proposal)
    return {
        "interface": "runtime_cli",
        "command": "autonomy-expire",
        "ok": True,
        "proposal": summary,
        **summary,
    }


def autonomy_execute_approved_cli(
    *,
    proposal_id: str,
    base_dir: str | Path,
    store_path: str | Path = DEFAULT_STORE_PATH,
    memory_path: str | Path = DEFAULT_MEMORY_PATH,
    autonomy_store_path=DEFAULT_AUTONOMY_STORE_PATH,
    autonomy_event_log_path=DEFAULT_AUTONOMY_EVENT_LOG_PATH,
) -> dict:
    harness = _build_autonomy_harness(autonomy_store_path, autonomy_event_log_path)
    result = harness.execute_approved_proposal(
        _require_text(proposal_id, "proposal_id"),
        base_dir=_require_text(str(base_dir), "base_dir"),
        store_path=_require_text(str(store_path), "store_path"),
        memory_path=_require_text(str(memory_path), "memory_path"),
    )
    proposal = _summarize_proposal(result["proposal"])
    run = result.get("outcome", {}).get("run") or {}
    return {
        "interface": "runtime_cli",
        "command": "autonomy-execute-approved",
        "ok": result.get("completed") is True and result.get("verified") is True,
        "authoritative_entry": result.get("authoritative_entry"),
        "proposal": proposal,
        "proposal_id": proposal.get("proposal_id"),
        "status": proposal.get("status"),
        "risk_level": proposal.get("risk_level"),
        "approval_state": proposal.get("approval_state"),
        "run_id": run.get("run_id"),
        "completed": result.get("completed"),
        "verified": result.get("verified"),
        "lifecycle_stages": list(result.get("lifecycle_stages") or []),
    }


def autonomy_cli(args) -> dict:
    common = {
        "autonomy_store_path": args.autonomy_store_path,
        "autonomy_event_log_path": args.autonomy_event_log_path,
    }
    action = args.autonomy_command

    if action == "enable":
        return autonomy_enable_cli(**common)
    if action == "disable":
        return autonomy_disable_cli(**common)
    if action == "propose":
        return autonomy_propose_cli(
            goal=args.goal,
            path=args.path,
            suggestion=args.suggestion,
            risk_level=args.risk_level,
            **common,
        )
    if action == "list":
        return autonomy_list_cli(status=args.status, **common)
    if action == "approve":
        return autonomy_approve_cli(
            proposal_id=args.proposal_id,
            decided_by=args.decided_by,
            rationale=args.rationale,
            **common,
        )
    if action == "reject":
        return autonomy_reject_cli(
            proposal_id=args.proposal_id,
            decided_by=args.decided_by,
            rationale=args.rationale,
            **common,
        )
    if action == "expire":
        return autonomy_expire_cli(
            proposal_id=args.proposal_id,
            rationale=args.rationale,
            **common,
        )
    if action == "execute-approved":
        return autonomy_execute_approved_cli(
            proposal_id=args.proposal_id,
            base_dir=args.base_dir,
            store_path=args.store_path,
            memory_path=args.memory_path,
            **common,
        )

    raise ValueError("unsupported_autonomy_command")


def _add_autonomy_store_args(parser) -> None:
    parser.add_argument("--autonomy-store-path", default=DEFAULT_AUTONOMY_STORE_PATH)
    parser.add_argument(
        "--autonomy-event-log-path",
        default=DEFAULT_AUTONOMY_EVENT_LOG_PATH,
    )


def cli_main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="runtime_cli")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run-goal", help="Run authoritative goal-to-outcome path")
    run_parser.add_argument("goal", help="Goal operation, e.g. read_file")
    run_parser.add_argument("path", help="Target path for the goal")
    run_parser.add_argument("--base-dir", required=True, help="Filesystem base directory")
    run_parser.add_argument("--store-path", default=DEFAULT_STORE_PATH)
    run_parser.add_argument("--memory-path", default=DEFAULT_MEMORY_PATH)
    run_parser.add_argument("--json", action="store_true", help="Print JSON result")

    inspect_parser = subparsers.add_parser("inspect-run", help="Inspect persisted run state")
    inspect_parser.add_argument("run_id", help="Run identifier")
    inspect_parser.add_argument("--store-path", default=DEFAULT_STORE_PATH)
    inspect_parser.add_argument("--memory-path", default=DEFAULT_MEMORY_PATH)
    inspect_parser.add_argument("--json", action="store_true", help="Print JSON result")

    health_parser = subparsers.add_parser("health", help="Check runtime health")
    health_parser.add_argument("--store-path", default=DEFAULT_STORE_PATH)
    health_parser.add_argument("--memory-path", default=DEFAULT_MEMORY_PATH)
    health_parser.add_argument("--marker-path", default=DEFAULT_MARKER_PATH)
    health_parser.add_argument("--json", action="store_true", help="Print JSON result")

    export_parser = subparsers.add_parser("export", help="Export runtime backup bundle")
    export_parser.add_argument("export_dir", help="Directory for backup export")
    export_parser.add_argument("--store-path", default=DEFAULT_STORE_PATH)
    export_parser.add_argument("--memory-path", default=DEFAULT_MEMORY_PATH)
    export_parser.add_argument("--event-log-path", default=DEFAULT_EVENT_LOG_PATH)
    export_parser.add_argument("--json", action="store_true", help="Print JSON result")

    restore_parser = subparsers.add_parser("restore", help="Restore runtime backup bundle")
    restore_parser.add_argument("export_dir", help="Directory containing backup export")
    restore_parser.add_argument("--store-path", default=DEFAULT_STORE_PATH)
    restore_parser.add_argument("--memory-path", default=DEFAULT_MEMORY_PATH)
    restore_parser.add_argument("--event-log-path", default=DEFAULT_EVENT_LOG_PATH)
    restore_parser.add_argument("--dry-run", action="store_true", help="Validate only")
    restore_parser.add_argument("--json", action="store_true", help="Print JSON result")

    diagnose_parser = subparsers.add_parser("diagnose", help="Diagnose persisted run")
    diagnose_parser.add_argument("run_id", help="Run identifier")
    diagnose_parser.add_argument("--store-path", default=DEFAULT_STORE_PATH)
    diagnose_parser.add_argument("--memory-path", default=DEFAULT_MEMORY_PATH)
    diagnose_parser.add_argument("--marker-path", default=DEFAULT_MARKER_PATH)
    diagnose_parser.add_argument("--json", action="store_true", help="Print JSON result")

    replay_parser = subparsers.add_parser(
        "replay-eval",
        help="Run golden + stored replay regression evaluation",
    )
    replay_parser.add_argument("--base-dir", required=True, help="Filesystem base directory")
    replay_parser.add_argument("--store-path", default=DEFAULT_STORE_PATH)
    replay_parser.add_argument("--memory-path", default=DEFAULT_MEMORY_PATH)
    replay_parser.add_argument(
        "--report-path",
        default=None,
        help="Optional path to write full JSON regression report",
    )
    replay_parser.add_argument("--json", action="store_true", help="Print JSON result")

    autonomy_parser = subparsers.add_parser(
        "autonomy",
        help="Controlled autonomy proposal workflow (approval-first)",
    )
    autonomy_sub = autonomy_parser.add_subparsers(
        dest="autonomy_command",
        required=True,
    )

    autonomy_enable = autonomy_sub.add_parser("enable", help="Enable autonomy proposals")
    _add_autonomy_store_args(autonomy_enable)
    autonomy_enable.add_argument("--json", action="store_true")

    autonomy_disable = autonomy_sub.add_parser("disable", help="Disable autonomy proposals")
    _add_autonomy_store_args(autonomy_disable)
    autonomy_disable.add_argument("--json", action="store_true")

    autonomy_propose = autonomy_sub.add_parser("propose", help="Create autonomy proposal")
    autonomy_propose.add_argument("goal", help="Goal operation, e.g. read_file")
    autonomy_propose.add_argument("path", help="Target path for the goal")
    autonomy_propose.add_argument("--suggestion", required=True, help="Suggestion text")
    autonomy_propose.add_argument("--risk-level", default="read")
    _add_autonomy_store_args(autonomy_propose)
    autonomy_propose.add_argument("--json", action="store_true")

    autonomy_list = autonomy_sub.add_parser("list", help="List autonomy proposals")
    autonomy_list.add_argument("--status", default=None)
    _add_autonomy_store_args(autonomy_list)
    autonomy_list.add_argument("--json", action="store_true")

    autonomy_approve = autonomy_sub.add_parser("approve", help="Approve proposal")
    autonomy_approve.add_argument("proposal_id")
    autonomy_approve.add_argument("--decided-by", default="operator")
    autonomy_approve.add_argument("--rationale", default="")
    _add_autonomy_store_args(autonomy_approve)
    autonomy_approve.add_argument("--json", action="store_true")

    autonomy_reject = autonomy_sub.add_parser("reject", help="Reject proposal")
    autonomy_reject.add_argument("proposal_id")
    autonomy_reject.add_argument("--decided-by", default="operator")
    autonomy_reject.add_argument("--rationale", default="")
    _add_autonomy_store_args(autonomy_reject)
    autonomy_reject.add_argument("--json", action="store_true")

    autonomy_expire = autonomy_sub.add_parser("expire", help="Expire proposal")
    autonomy_expire.add_argument("proposal_id")
    autonomy_expire.add_argument("--rationale", default="expired")
    _add_autonomy_store_args(autonomy_expire)
    autonomy_expire.add_argument("--json", action="store_true")

    autonomy_execute = autonomy_sub.add_parser(
        "execute-approved",
        help="Execute an approved proposal via authoritative runtime",
    )
    autonomy_execute.add_argument("proposal_id")
    autonomy_execute.add_argument("--base-dir", required=True)
    autonomy_execute.add_argument("--store-path", default=DEFAULT_STORE_PATH)
    autonomy_execute.add_argument("--memory-path", default=DEFAULT_MEMORY_PATH)
    _add_autonomy_store_args(autonomy_execute)
    autonomy_execute.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)

    if args.command == "run-goal":
        result = run_goal_cli(
            goal=args.goal,
            path=args.path,
            base_dir=args.base_dir,
            store_path=args.store_path,
            memory_path=args.memory_path,
        )
    elif args.command == "inspect-run":
        result = inspect_run_cli(
            run_id=args.run_id,
            store_path=args.store_path,
            memory_path=args.memory_path,
        )
    elif args.command == "health":
        result = health_cli(
            store_path=args.store_path,
            memory_path=args.memory_path,
            marker_path=args.marker_path,
        )
    elif args.command == "export":
        result = export_cli(
            export_dir=args.export_dir,
            store_path=args.store_path,
            memory_path=args.memory_path,
            event_log_path=args.event_log_path,
        )
    elif args.command == "restore":
        result = restore_cli(
            export_dir=args.export_dir,
            store_path=args.store_path,
            memory_path=args.memory_path,
            event_log_path=args.event_log_path,
            dry_run=args.dry_run,
        )
    elif args.command == "replay-eval":
        result = replay_eval_cli(
            base_dir=args.base_dir,
            store_path=args.store_path,
            memory_path=args.memory_path,
            report_path=args.report_path,
        )
    elif args.command == "autonomy":
        result = autonomy_cli(args)
    elif args.command == "diagnose":
        result = diagnose_cli(
            run_id=args.run_id,
            store_path=args.store_path,
            memory_path=args.memory_path,
            marker_path=args.marker_path,
        )
    else:
        raise ValueError("unsupported_command")

    if args.json:
        _write_json_stdout(result)
    else:
        _print_cli_result(result)

    return 0 if _cli_exit_success(result, args) else 1


def _cli_exit_success(result: dict, args) -> bool:
    command = args.command
    if command == "autonomy":
        if args.autonomy_command == "execute-approved":
            return result.get("completed") is True and result.get("verified") is True
        return result.get("ok") is not False
    if command == "replay-eval":
        return result.get("status") == "passed"
    if command == "run-goal":
        return result.get("status") != "failed"
    if command in {
        "inspect-run",
        "health",
        "export",
        "restore",
        "diagnose",
    }:
        return True
    return result.get("status") != "failed"


def submit_runtime_goal(
    *,
    title: str,
    objective: str,
    store_path: str | Path,
    actor_id: str = "user",
    goal_id: str | None = None,
    constraints: list | None = None,
    acceptance_criteria: list | None = None,
    harness: RuntimeSubmissionHarness | None = None,
) -> dict:
    """Legacy dev CLI: submit goal only (no execution/learning)."""
    normalized_title = _require_text(title, "title")
    normalized_objective = _require_text(objective, "objective")
    normalized_actor_id = _require_text(actor_id, "actor_id")
    normalized_goal_id = _normalize_goal_id(goal_id)

    config = RuntimeLinkConfig(
        store_path=store_path,
        actor_id=normalized_actor_id,
    )
    goal = GoalRequest(
        goal_id=normalized_goal_id,
        title=normalized_title,
        objective=normalized_objective,
        constraints=_normalize_string_list(constraints, "constraints"),
        acceptance_criteria=_normalize_string_list(
            acceptance_criteria,
            "acceptance_criteria",
            default=["dev_cli_submitted"],
        ),
    )

    submission = (harness or RuntimeSubmissionHarness()).submit_goal(config, goal)

    return {
        "interface": "runtime_dev_cli",
        "ok": submission["ok"],
        "run_id": submission["run_id"],
        "run_status": submission["run_status"],
        "run_title": submission["run_title"],
        "run_objective": submission["run_objective"],
        "inspect_run_id": submission["inspect_run_id"],
        "persisted_run_id": submission["persisted_run_id"],
        "persisted_matches_submitted": submission["persisted_matches_submitted"],
        "error_message": submission["error_message"],
        "summary": dict(submission["summary"]),
    }


def run_runtime_dev_cli(
    *,
    title: str,
    objective: str,
    store_path: str | Path,
    actor_id: str = "user",
    goal_id: str | None = None,
    constraints: list | None = None,
    acceptance_criteria: list | None = None,
    harness: RuntimeSubmissionHarness | None = None,
) -> dict:
    result = submit_runtime_goal(
        title=title,
        objective=objective,
        store_path=store_path,
        actor_id=actor_id,
        goal_id=goal_id,
        constraints=constraints,
        acceptance_criteria=acceptance_criteria,
        harness=harness,
    )
    _print_runtime_dev_cli_result(result)
    return result


def _serialize_cli_json(payload) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _write_json_stdout(payload) -> None:
    """Emit CLI JSON as UTF-8 bytes so Windows cp1252 consoles do not crash."""
    text = _serialize_cli_json(payload)
    buffer = getattr(sys.stdout, "buffer", None)
    if buffer is not None:
        buffer.write(text.encode("utf-8"))
        buffer.flush()
        return
    sys.stdout.write(text)
    sys.stdout.flush()


def _print_cli_result(result: dict) -> None:
    command = result.get("command")
    if command == "run-goal":
        print(
            "runtime_cli run-goal:",
            f"run_id={result.get('run_id')}",
            f"status={result.get('status')}",
            f"completed={result.get('completed')}",
            f"verified={result.get('verified')}",
            f"memory_count={result.get('memory_ingest', {}).get('count')}",
            f"reflection={'yes' if result.get('reflection') else 'no'}",
        )
        if result.get("failure_details"):
            print("failure_details:", result["failure_details"])
        return

    if command == "health":
        health = result.get("health") or {}
        print(
            "runtime_cli health:",
            f"status={health.get('status')}",
            f"checks={len(health.get('checks') or [])}",
        )
        return

    if command in {"export", "restore"}:
        print(
            f"runtime_cli {command}:",
            f"valid={result.get('valid', True)}",
            f"restored={result.get('restored', False)}",
            f"dry_run={result.get('dry_run', False)}",
        )
        return

    if command == "diagnose":
        print(
            "runtime_cli diagnose:",
            f"run_id={result.get('run_id')}",
            f"findings={len(result.get('findings') or [])}",
        )
        return

    if command == "replay-eval":
        print(
            "runtime_cli replay-eval:",
            f"status={result.get('status')}",
            f"total={result.get('total')}",
            f"passed={result.get('pass_count')}",
            f"failed={result.get('fail_count')}",
            f"regressions={result.get('regression_count')}",
        )
        if result.get("report_path"):
            print(f"report_path={result.get('report_path')}")
        if result.get("failures"):
            print(f"failure_cases={len(result.get('failures') or [])}")
        return

    if command and command.startswith("autonomy-"):
        proposal = result.get("proposal") or {}
        print(
            f"runtime_cli {command}:",
            f"ok={result.get('ok')}",
            f"proposal_id={proposal.get('proposal_id') or result.get('proposal_id')}",
            f"status={proposal.get('status') or result.get('status')}",
            f"risk_level={proposal.get('risk_level') or result.get('risk_level')}",
            f"approval_state={proposal.get('approval_state') or result.get('approval_state')}",
        )
        if command == "autonomy-list":
            print(f"count={result.get('count')} enabled={result.get('enabled')}")
        if command in {"autonomy-enable", "autonomy-disable"}:
            print(f"enabled={result.get('enabled')}")
        if command == "autonomy-execute-approved":
            print(
                f"run_id={result.get('run_id')}",
                f"completed={result.get('completed')}",
                f"verified={result.get('verified')}",
            )
        return

    print(
        "runtime_cli inspect-run:",
        f"run_id={result.get('run_id')}",
        f"status={result.get('status')}",
        f"artifacts={result.get('artifact_count')}",
        f"memory={result.get('memory_count')}",
        f"reflections={result.get('reflection_count')}",
    )


def _print_runtime_dev_cli_result(result: dict) -> None:
    summary = result.get("summary") or {}
    print(
        "runtime_dev_cli:",
        f"ok={result.get('ok')}",
        f"run_id={result.get('run_id')}",
        f"status={result.get('run_status')}",
        f"goal={summary.get('goal_title')}",
    )


def _require_text(value, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value.strip()


def _normalize_path(path) -> str:
    if path is None:
        return ""
    if not isinstance(path, str):
        raise ValueError("path_must_be_text")
    return path.strip()


def _normalize_goal_id(goal_id: str | None) -> str:
    if goal_id is None:
        return str(uuid4())

    return _require_text(goal_id, "goal_id")


def _normalize_string_list(value, field_name: str, default=None) -> list:
    if value is None:
        return list(default or [])

    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")

    normalized = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"{field_name}_must_contain_text")
        normalized.append(item.strip())

    return normalized


if __name__ == "__main__":
    raise SystemExit(cli_main())
