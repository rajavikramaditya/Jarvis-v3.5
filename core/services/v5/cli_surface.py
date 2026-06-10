# JARVIS v5 - USER-FACING CLI SURFACE (Phase 9)

from __future__ import annotations

import argparse
import sys

from core.contracts.v5.dashboard import DashboardSummary
from core.services.v5.approval_queue_view import ApprovalQueueViewService
from core.services.v5.artifact_browser_view import ArtifactBrowserViewService
from core.services.v5.cli_paths import V5CliPaths
from core.services.v5.cli_render import (
    render_approvals,
    render_artifacts,
    render_dashboard,
    render_history,
    render_json,
    render_lifecycle_proposal,
    render_lifecycle_result,
    render_memory,
    render_preferences,
    render_status,
    render_tasks,
)
from core.services.v5.memory_browser_view import MemoryBrowserViewService
from core.services.v5.preference_manager import OwnerPreferenceManagerService
from core.services.v5.run_history_index import RunHistoryIndexService
from core.services.v5.task_decision_view import TaskDecisionViewService
from core.services.v5.task_lifecycle_controls import TaskLifecycleControlService

V5_COMMAND = "v5"


def v5_cli_main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 2

    paths = V5CliPaths.from_options(
        store_path=args.store_path,
        memory_path=args.memory_path,
        autonomy_store_path=args.autonomy_store_path,
        approval_store_path=args.approval_store_path,
        base_dir=args.base_dir,
    )

    try:
        if args.command == "dashboard":
            payload = _build_dashboard(paths, limit=args.limit)
            _emit(payload, render_dashboard, args)
            return 0
        if args.command == "history":
            payload = _history_service(paths).build_history_summary(limit=args.limit)
            _emit(payload, render_history, args)
            return 0
        if args.command == "approvals":
            payload = _approval_service(paths).build_queue_summary(limit=args.limit)
            _emit(payload, render_approvals, args)
            return 0
        if args.command == "memory":
            payload = _memory_service(paths).build_inspection_summary(limit=args.limit)
            _emit(payload, render_memory, args)
            return 0
        if args.command == "artifacts":
            payload = _artifact_service(paths).build_summary_page(limit=args.limit)
            _emit(payload, render_artifacts, args)
            return 0
        if args.command == "preferences":
            payload = _preference_service(paths).build_preference_page()
            _emit(payload, render_preferences, args)
            return 0
        if args.command == "tasks":
            task_view = _task_view_service(paths)
            tasks = task_view.build_task_summary(limit=args.limit)
            decisions = task_view.build_decision_summary(limit=args.limit)
            if args.json:
                print(
                    render_json(
                        {
                            "tasks": tasks.to_dict(),
                            "pending_decisions": decisions.to_dict(),
                        },
                    ),
                )
            else:
                print(render_tasks(tasks, decisions, limit=args.limit))
            return 0
        if args.command == "status":
            payload = _history_service(paths).build_system_status_summary()
            if args.json:
                print(render_json(payload))
            else:
                print(render_status(payload))
            return 0
        if args.command == "home":
            from core.services.v5.cli_home import run_interactive_home

            return run_interactive_home(
                store_path=args.store_path,
                memory_path=args.memory_path,
                autonomy_store_path=args.autonomy_store_path,
                approval_store_path=args.approval_store_path,
                base_dir=args.base_dir,
                limit=args.limit,
            )
        if args.command == "task":
            return _run_task_command(args, paths)
    except ValueError as error:
        print(f"v5 command error: {error}", file=sys.stderr)
        return 1

    print(f"v5 command error: unsupported command {args.command}", file=sys.stderr)
    return 1


def _build_parser() -> argparse.ArgumentParser:
    shared = argparse.ArgumentParser(add_help=False)
    _add_shared_options(shared)

    parser = argparse.ArgumentParser(
        prog=V5_COMMAND,
        description="JARVIS v5 daily assistant CLI (read-only views by default).",
    )

    sub = parser.add_subparsers(dest="command")

    sub.add_parser("home", parents=[shared], help="Interactive owner home dashboard")

    for name in (
        "dashboard",
        "history",
        "approvals",
        "memory",
        "artifacts",
        "preferences",
        "tasks",
        "status",
    ):
        sub.add_parser(name, parents=[shared], help=f"Show {name} summary")

    task = sub.add_parser(
        "task",
        parents=[shared],
        help="Inspect or execute bounded task lifecycle controls",
    )
    task_sub = task.add_subparsers(dest="task_command")

    for action in ("pause", "resume", "cancel"):
        action_parser = task_sub.add_parser(
            action,
            parents=[shared],
            help=f"{action} a task",
        )
        action_parser.add_argument("task_id")
        action_parser.add_argument("--reason", required=True)
        action_parser.add_argument("--requested-by", default="owner")
        action_parser.add_argument(
            "--execute",
            action="store_true",
            help="Execute through certified runtime after proposal validation.",
        )
        action_parser.add_argument(
            "--approval-id",
            default=None,
            help="Required for cancel when --execute is set.",
        )

    return parser


def _add_shared_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--store-path", default=None, help="Runtime store JSON path.")
    parser.add_argument("--memory-path", default=None, help="Memory store JSON path.")
    parser.add_argument(
        "--autonomy-store-path",
        default=None,
        help="Autonomy proposal store JSON path.",
    )
    parser.add_argument(
        "--approval-store-path",
        default=None,
        help="Approval service JSON path.",
    )
    parser.add_argument(
        "--base-dir",
        default=None,
        help="Base directory for default relative store paths.",
    )
    parser.add_argument("--limit", type=int, default=5, help="Max items to show.")
    parser.add_argument("--json", action="store_true", help="Print structured JSON output.")


def _emit(payload, renderer, args) -> None:
    if args.json:
        print(render_json(payload))
    else:
        print(renderer(payload, limit=args.limit))


def _build_dashboard(paths: V5CliPaths, *, limit: int) -> DashboardSummary:
    history = _history_service(paths)
    run_history = history.build_history_summary(limit=limit)
    system = history.build_system_status_summary()
    approvals = _approval_service(paths).build_queue_summary(limit=limit)
    memory = _memory_service(paths).build_inspection_summary(limit=limit)
    artifacts = _artifact_service(paths).build_summary_page(limit=limit)
    task_view = _task_view_service(paths)
    tasks = task_view.build_task_summary(limit=limit)
    decisions = task_view.build_decision_summary(limit=limit)
    return DashboardSummary.compose(
        run_history=run_history,
        approvals=approvals,
        memory=memory,
        artifacts=artifacts,
        tasks=tasks,
        pending_decisions=decisions,
        system_health=system.health,
        status_label=system.status_label,
    )


def _run_task_command(args, paths: V5CliPaths) -> int:
    if args.task_command is None:
        print("v5 task error: expected pause, resume, or cancel", file=sys.stderr)
        return 2

    controls = TaskLifecycleControlService(
        runtime_store_path=paths.store_path,
        approvals_path=paths.approval_store_path,
    )
    propose = {
        "pause": controls.propose_pause,
        "resume": controls.propose_resume,
        "cancel": controls.propose_cancel,
    }[args.task_command]
    proposal = propose(
        args.task_id,
        reason=args.reason,
        requested_by=args.requested_by,
    )

    if not args.execute:
        if args.json:
            print(render_json(proposal))
        else:
            print(render_lifecycle_proposal(proposal))
        return 0

    result = controls.execute_proposal(
        proposal,
        approval_id=args.approval_id,
    )
    if args.json:
        print(render_json(result))
    else:
        print(render_lifecycle_result(result))

    if result.executed:
        return 0
    if result.status in {"not_found", "failed"}:
        return 1
    if result.status in {"approval_required", "not_allowed", "unsupported", "not_executed"}:
        return 1
    return 0


def _history_service(paths: V5CliPaths) -> RunHistoryIndexService:
    return RunHistoryIndexService(store_path=paths.store_path)


def _approval_service(paths: V5CliPaths) -> ApprovalQueueViewService:
    return ApprovalQueueViewService(
        autonomy_store_path=paths.autonomy_store_path,
        approval_store_path=paths.approval_store_path,
        runtime_store_path=paths.store_path,
    )


def _memory_service(paths: V5CliPaths) -> MemoryBrowserViewService:
    return MemoryBrowserViewService(memory_path=paths.memory_path)


def _artifact_service(paths: V5CliPaths) -> ArtifactBrowserViewService:
    return ArtifactBrowserViewService(runtime_store_path=paths.store_path)


def _preference_service(paths: V5CliPaths) -> OwnerPreferenceManagerService:
    return OwnerPreferenceManagerService(
        memory_path=paths.memory_path,
        approvals_path=paths.approval_store_path,
    )


def _task_view_service(paths: V5CliPaths) -> TaskDecisionViewService:
    return TaskDecisionViewService(
        runtime_store_path=paths.store_path,
        autonomy_store_path=paths.autonomy_store_path,
        approval_store_path=paths.approval_store_path,
    )


def v5_command_help_line() -> str:
    return (
        f"  {V5_COMMAND} home|dashboard|history|approvals|memory|artifacts|preferences|tasks|status "
        "(optional: --limit N --json --store-path <path> --memory-path <path>)"
    )
