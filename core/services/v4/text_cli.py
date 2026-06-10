# =========================================================
# FILE: core/services/v4/text_cli.py
# JARVIS v4 - TEXT CLI COMMAND (Phase 9)
# =========================================================
#
# CONTRACT:
# - User-facing natural language entry via `python main.py v4 "<goal>"`
# - Uses Phase 8 runtime bridge only; no competing runtime path
# =========================================================

import argparse
import sys

from core.services.v4.runtime_bridge import V4RuntimeBridgeService
from core.services.v4.text_interface import (
    exit_code_for_result,
    render_json_response,
    render_user_response,
)
from core.services.v4.tool_selection_service import ToolSelectionService

V4_COMMAND = "v4"


def v4_cli_main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(
        prog=V4_COMMAND,
        description="Natural-language v4 goal intake, planning, and runtime bridge.",
    )
    parser.add_argument(
        "goal",
        nargs="?",
        help='Natural language goal, e.g. "Jarvis, mere project ka next best step batao."',
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Submit eligible read-only plans through the v3.5 run_goal_outcome path.",
    )
    parser.add_argument(
        "--base-dir",
        default=None,
        help="Base directory for runtime execution when --execute is set.",
    )
    parser.add_argument(
        "--store-path",
        default=None,
        help="Optional runtime store path for --execute.",
    )
    parser.add_argument(
        "--memory-path",
        default=None,
        help="Optional memory store path for --execute.",
    )
    parser.add_argument("--json", action="store_true", help="Print structured JSON summary.")
    parser.add_argument("--debug", action="store_true", help="Include debug details in output.")
    parser.add_argument(
        "--approve",
        action="store_true",
        help="Explicit approval for minimal coding edits in the coding workflow (Phase 12).",
    )
    parser.add_argument(
        "--learn-approve",
        action="store_true",
        help="Approve storing v4 learning outputs through the v3.5 memory foundation (Phase 13).",
    )

    args = parser.parse_args(argv)

    if not args.goal or not str(args.goal).strip():
        parser.print_help()
        return 2

    try:
        (
            result,
            tool_result,
            research_result,
            coding_result,
            learning_result,
        ) = _run_v4_pipeline(
            args.goal.strip(),
            execute_runtime=args.execute,
            base_dir=args.base_dir,
            store_path=args.store_path,
            memory_path=args.memory_path,
            approve=args.approve,
            learn_approve=args.learn_approve,
        )
    except ValueError as error:
        print(f"v4 command error: {error}", file=sys.stderr)
        print("No action was executed.", file=sys.stderr)
        return 1

    if args.json:
        print(
            render_json_response(
                result,
                tool_result=tool_result,
                research_result=research_result,
                coding_result=coding_result,
                learning_result=learning_result,
            )
        )
    else:
        print(
            render_user_response(
                result,
                tool_result=tool_result,
                research_result=research_result,
                coding_result=coding_result,
                learning_result=learning_result,
                debug=args.debug,
            )
        )

    code = exit_code_for_result(result)
    if research_result is not None:
        from core.services.v4.research_workflow import research_exit_code

        code = max(code, research_exit_code(research_result))
    if coding_result is not None:
        from core.services.v4.coding_workflow import coding_exit_code

        code = max(code, coding_exit_code(coding_result))
    if learning_result is not None:
        from core.services.v4.learning_integration_service import learning_exit_code

        code = max(code, learning_exit_code(learning_result))
    return code


def v4_command_help_line() -> str:
    return (
        f"  {V4_COMMAND} \"<natural goal>\"   Natural-language v4 intake/plan/bridge "
        "(optional: --execute --base-dir <dir> --approve --learn-approve --json --debug)"
    )


def process_v4_goal_text(
    goal: str,
    *,
    base_dir: str | None = None,
    store_path: str | None = None,
    memory_path: str | None = None,
    debug: bool = False,
) -> str:
    """Plan-only v4 processing for owner chat shell; no runtime execution."""
    (
        result,
        tool_result,
        research_result,
        coding_result,
        learning_result,
    ) = _run_v4_pipeline(
        goal.strip(),
        execute_runtime=False,
        base_dir=base_dir,
        store_path=store_path,
        memory_path=memory_path,
        approve=False,
        learn_approve=False,
    )
    return render_user_response(
        result,
        tool_result=tool_result,
        research_result=research_result,
        coding_result=coding_result,
        learning_result=learning_result,
        debug=debug,
    )


def _run_v4_pipeline(
    goal: str,
    *,
    execute_runtime: bool,
    base_dir: str | None = None,
    store_path: str | None = None,
    memory_path: str | None = None,
    approve: bool = False,
    learn_approve: bool = False,
):
    bridge = V4RuntimeBridgeService(
        outcome_runner=_load_outcome_runner() if execute_runtime else None,
    )
    result = bridge.bridge(
        goal,
        base_dir=base_dir,
        store_path=store_path,
        memory_path=memory_path,
        execute_runtime=execute_runtime,
    )
    tool_result = ToolSelectionService().decide(result)
    research_result = _run_research(goal, result)
    coding_result = _run_coding(
        goal,
        result,
        approve=approve,
        base_dir=base_dir,
    )
    learning_result = _run_learning(
        goal,
        result,
        research_result=research_result,
        coding_result=coding_result,
        approve=learn_approve,
        memory_path=memory_path,
    )
    return result, tool_result, research_result, coding_result, learning_result


def _load_outcome_runner():
    from core.services.runtime_outcome_harness import run_goal_outcome

    return run_goal_outcome


def _run_research(raw_goal: str, bridge_result):
    from core.services.v4.research_workflow import ResearchWorkflowService

    return ResearchWorkflowService().run(raw_goal, bridge_result=bridge_result)


def _run_coding(raw_goal: str, bridge_result, *, approve: bool, base_dir: str | None):
    from core.services.v4.coding_workflow import CodingWorkflowService

    return CodingWorkflowService().run(
        raw_goal,
        bridge_result=bridge_result,
        approve=approve,
        base_dir=base_dir,
    )


def _run_learning(
    raw_goal: str,
    bridge_result,
    *,
    research_result,
    coding_result,
    approve: bool,
    memory_path: str | None,
):
    from pathlib import Path

    from core.services.v4.learning_integration_service import LearningIntegrationService

    repo_root = Path(__file__).resolve().parents[3]
    return LearningIntegrationService(memory_path=memory_path).run(
        raw_goal,
        approve=approve,
        bridge_result=bridge_result,
        research_result=research_result,
        coding_result=coding_result,
        repo_root=repo_root,
    )
