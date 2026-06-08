# =========================================================
# FILE: core/services/runtime_cli.py
# JARVIS v3.5 - RUNTIME CLI INTERFACE (Phase 10)
# =========================================================
#
# CONTRACT:
# - Phase 10 operator interface over authoritative runtime_outcome_harness.
# - run-goal: full goal-to-outcome via run_goal_outcome().
# - inspect-run: read-only inspection of run, artifact, memory, reflection.
# - Legacy submit_runtime_goal() retained for dev run-submission only.
# - Callable functions; no import-time execution or printing (except CLI helpers).
# - Fail closed on invalid input/config.
# - No main.py, legacy orchestrator, or reasoning integration.
# - No modifications to RuntimeStore, AgentRuntime, contracts, or ports.
# =========================================================

import argparse
import json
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
    run_goal_outcome,
)
from core.services.runtime_store import RuntimeStore

DEFAULT_STORE_PATH = "data/runtime/lifecycle_store.json"
DEFAULT_MEMORY_PATH = "data/runtime/memory_store.json"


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

    runtime = AgentRuntime(RuntimeStore(normalized_store))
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

    args = parser.parse_args(argv)

    if args.command == "run-goal":
        result = run_goal_cli(
            goal=args.goal,
            path=args.path,
            base_dir=args.base_dir,
            store_path=args.store_path,
            memory_path=args.memory_path,
        )
    else:
        result = inspect_run_cli(
            run_id=args.run_id,
            store_path=args.store_path,
            memory_path=args.memory_path,
        )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        _print_cli_result(result)

    return 0 if result.get("status") != "failed" or args.command == "inspect-run" else 1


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
