# =========================================================
# FILE: core/services/v4/text_cli.py
# JARVIS v4 - TEXT CLI COMMAND (Phase 9)
# =========================================================
#
# CONTRACT:
# - User-facing natural language entry via `python main.py v4 "<goal>"`
# - Uses Phase 8 runtime bridge only; no competing runtime path
# - Stage 2B S2B-M1: optional in-memory observation capture via MemoryObservationStore
# =========================================================

import argparse
import sys
from pathlib import Path

from core.contracts.v4.memory_organization import (
    MEMORY_ORGANIZATION_SCHEMA_VERSION,
    ConfidenceLabel,
    InterpretationAuthority,
    InterpretationSource,
    MemoryProvenance,
    MemorySourceType,
    classify_blank_brain_source,
    observation_can_answer,
    validate_observation_record,
)
from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
from core.services.v4.baseline_intent_resolver import detect_reflex_only_signal
from core.services.v4.goal_intake_analyzer import normalize_text
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.runtime_bridge import V4RuntimeBridgeService
from core.services.v4.text_interface import (
    exit_code_for_result,
    render_json_response,
    render_user_response,
)
from core.services.v4.tool_selection_service import ToolSelectionService

V4_COMMAND = "v4"
OBSERVATION_CONTEXT_PREFIX = "s2b:v4_pipeline"
OBSERVATION_SERVICE_NAME = "v4_text_cli"
_PIPELINE_OBSERVATION_STORE: MemoryObservationStore | None = None
_PIPELINE_OBSERVATION_JSONL_PATH: str | Path | None = None


def configure_pipeline_observation_store(
    store: MemoryObservationStore | None = None,
    *,
    jsonl_path: str | Path | None = None,
) -> MemoryObservationStore:
    """Configure the session-scoped pipeline observation store (tests/shell injection)."""
    global _PIPELINE_OBSERVATION_STORE, _PIPELINE_OBSERVATION_JSONL_PATH
    resolved = store or MemoryObservationStore(jsonl_path=jsonl_path)
    _PIPELINE_OBSERVATION_STORE = resolved
    _PIPELINE_OBSERVATION_JSONL_PATH = jsonl_path
    return resolved


def reset_pipeline_observation_store() -> None:
    global _PIPELINE_OBSERVATION_STORE, _PIPELINE_OBSERVATION_JSONL_PATH
    _PIPELINE_OBSERVATION_STORE = None
    _PIPELINE_OBSERVATION_JSONL_PATH = None


def get_pipeline_observation_store() -> MemoryObservationStore | None:
    return _PIPELINE_OBSERVATION_STORE


def _resolve_observation_store(
    observation_store: MemoryObservationStore | None,
    *,
    observation_jsonl_path: str | Path | None,
) -> MemoryObservationStore:
    if observation_store is not None:
        return observation_store
    global _PIPELINE_OBSERVATION_STORE, _PIPELINE_OBSERVATION_JSONL_PATH
    if _PIPELINE_OBSERVATION_STORE is None:
        path = observation_jsonl_path if observation_jsonl_path is not None else _PIPELINE_OBSERVATION_JSONL_PATH
        _PIPELINE_OBSERVATION_STORE = MemoryObservationStore(jsonl_path=path)
    return _PIPELINE_OBSERVATION_STORE


def _observation_provenance(*, source_event_id: str | None = None) -> MemoryProvenance:
    from datetime import datetime, timezone

    return MemoryProvenance(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=MemorySourceType.system_observation,
        created_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        created_by=OBSERVATION_SERVICE_NAME,
        source_event_id=source_event_id,
        notes="runtime_observation_capture_bridge",
    )


def _default_observation_interpretation_source() -> InterpretationSource:
    return InterpretationSource(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=MemorySourceType.system_observation,
        authority=classify_blank_brain_source(MemorySourceType.system_observation),
        confidence=ConfidenceLabel.unknown,
        learned=False,
        verified=False,
        limitations=("observation_not_truth",),
        provenance=_observation_provenance(),
    )


def _reflex_observation_interpretation_source() -> InterpretationSource:
    return InterpretationSource(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=MemorySourceType.baseline_reflex,
        authority=InterpretationAuthority.reflex_only,
        confidence=ConfidenceLabel.unknown,
        learned=False,
        verified=False,
        limitations=("observation_not_truth", "reflex_only_routing_metadata"),
        provenance=_observation_provenance(),
    )


def _build_observation_interpretation_sources(
    raw_input: str,
    bridge_result: V4RuntimeBridgeResult,
) -> tuple[InterpretationSource, ...]:
    sources: list[InterpretationSource] = [_default_observation_interpretation_source()]
    reflex_signal = detect_reflex_only_signal(raw_input)
    if reflex_signal is not None:
        sources.append(_reflex_observation_interpretation_source())
        return tuple(sources)

    goal_type = str(bridge_result.goal_intake_summary.get("goal_type") or "")
    if goal_type in {"greeting", "casual_answer"}:
        sources.append(_reflex_observation_interpretation_source())
    return tuple(sources)


def _build_observation_context(
    *,
    input_channel: str,
    bridge_result: V4RuntimeBridgeResult,
) -> str:
    goal_type = bridge_result.goal_intake_summary.get("goal_type", "unknown")
    return (
        f"{OBSERVATION_CONTEXT_PREFIX}:checkpoint=S2B-M1:"
        f"input_channel={input_channel}:goal_type={goal_type}:"
        f"bridge_status={bridge_result.status}"
    )


def _summarize_response_for_observation(rendered_response: str) -> str:
    text = rendered_response.strip()
    if len(text) <= 2000:
        return text
    return text[:1997] + "..."


def record_pipeline_observation(
    *,
    raw_input: str,
    bridge_result: V4RuntimeBridgeResult,
    rendered_response: str,
    observation_store: MemoryObservationStore,
    input_channel: str = "v4_cli",
    observation_jsonl_path: str | Path | None = None,
) -> None:
    observation = observation_store.record_observation(
        raw_input,
        _build_observation_context(
            input_channel=input_channel,
            bridge_result=bridge_result,
        ),
        input_channel,
        interpretation_sources=_build_observation_interpretation_sources(
            raw_input,
            bridge_result,
        ),
        normalized_input=normalize_text(raw_input),
        system_response_summary=_summarize_response_for_observation(rendered_response),
        source_event_id=f"{input_channel}:{bridge_result.status}",
    )
    errors = validate_observation_record(observation)
    if errors:
        raise ValueError("; ".join(errors))
    if observation_can_answer(observation):
        raise ValueError("observation_cannot_answer")
    if observation_jsonl_path is not None or observation_store.jsonl_path is not None:
        observation_store.flush()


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
            input_channel="v4_cli",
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
    observation_store: MemoryObservationStore | None = None,
    record_observation: bool = True,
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
        observation_store=observation_store,
        record_observation=record_observation,
        input_channel="v4_shell",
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
    observation_store: MemoryObservationStore | None = None,
    observation_jsonl_path: str | Path | None = None,
    record_observation: bool = True,
    input_channel: str = "v4_cli",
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
    if record_observation:
        rendered = render_user_response(
            result,
            tool_result=tool_result,
            research_result=research_result,
            coding_result=coding_result,
            learning_result=learning_result,
        )
        store = _resolve_observation_store(
            observation_store,
            observation_jsonl_path=observation_jsonl_path,
        )
        record_pipeline_observation(
            raw_input=goal,
            bridge_result=result,
            rendered_response=rendered,
            observation_store=store,
            input_channel=input_channel,
            observation_jsonl_path=observation_jsonl_path,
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
