# =========================================================
# FILE: core/services/v4/text_cli.py
# JARVIS v4 - TEXT CLI COMMAND (Phase 9)
# =========================================================
#
# CONTRACT:
# - User-facing natural language entry via `python main.py v4 "<goal>"`
# - Uses Phase 8 runtime bridge only; no competing runtime path
# - Stage 2B S2B-M1: optional in-memory observation capture via MemoryObservationStore
# - Stage 2B S2B-M2: strict `memory teach` command creates pending TeachingCandidate only
# - Stage 2B S2B-M3: strict `memory confirm` / `memory reject` via MemoryConfirmationService
# - Stage 2C S2C-M1: explicit `--memory-os-path` owner-approved Memory OS persistence only
# - Stage 2C S2C-M2: strict `memory recall` command lists/reads confirmed MemoryRecord only
# - Stage 2C S2C-M4: gated normal-query memory recall when explicit `--memory-os-path` is supplied
# - Stage 2C S2C-M5: strict `memory correct` command creates pending TeachingCandidate only
# - Stage 2C S2C-M6: strict `memory supersede` command via MemoryConfirmationService.supersede_memory()
# - Stage 2C S2C-M7: strict `working memory` commands for temporary session context only
# - Stage 2C S2C-M8: strict memory inspect/candidates/audit/export/archive management commands
# =========================================================

import argparse
import json
import re
import shlex
import sys
from dataclasses import dataclass
from pathlib import Path

from core.contracts.v4.memory_organization import (
    MEMORY_ORGANIZATION_SCHEMA_VERSION,
    ConfidenceLabel,
    InterpretationAuthority,
    InterpretationSource,
    MemoryLifecycleState,
    MemoryProvenance,
    MemoryRecord,
    MemorySourceType,
    MemoryType,
    MemoryUsePolicy,
    ObservationRecord,
    TeachingCandidate,
    classify_blank_brain_source,
    observation_can_answer,
    teaching_candidate_is_active_memory,
    validate_observation_record,
    validate_teaching_candidate,
)
from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
from core.services.v4.baseline_intent_resolver import detect_reflex_only_signal
from core.services.v4.goal_intake_analyzer import normalize_text
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_management_service import (
    CandidateInspectResult,
    CandidateListItem,
    MemoryAuditSummary,
    MemoryInspectResult,
    MemoryManagementService,
)
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.memory_retrieval_index import memory_is_indexable
from core.services.v4.response_composer import render_normal_query_memory_recall
from core.services.v4.runtime_bridge import V4RuntimeBridgeService
from core.services.v4.semantic_intake import (
    VERIFIED_ROUTE_GOAL_TYPES_FOR_MEMORY_RECALL,
    build_normal_query_memory_recall_context,
)
from core.services.v4.text_interface import (
    exit_code_for_result,
    render_json_response,
    render_user_response,
)
from core.services.v4.tool_selection_service import ToolSelectionService
from core.services.v4.working_memory_service import (
    CONTEXT_LABEL,
    WorkingMemoryItem,
    WorkingMemoryService,
    WorkingMemorySnapshot,
)

V4_COMMAND = "v4"
OBSERVATION_CONTEXT_PREFIX = "s2b:v4_pipeline"
OBSERVATION_SERVICE_NAME = "v4_text_cli"
MEMORY_TEACH_COMMAND_PREFIX = "memory teach"
MEMORY_CONFIRM_COMMAND_PREFIX = "memory confirm"
MEMORY_REJECT_COMMAND_PREFIX = "memory reject"
MEMORY_RECALL_COMMAND_PREFIX = "memory recall"
MEMORY_CORRECT_COMMAND_PREFIX = "memory correct"
MEMORY_SUPERSEDE_COMMAND_PREFIX = "memory supersede"
MEMORY_INSPECT_COMMAND_PREFIX = "memory inspect"
MEMORY_CANDIDATES_COMMAND_PREFIX = "memory candidates"
MEMORY_AUDIT_COMMAND_PREFIX = "memory audit"
MEMORY_EXPORT_COMMAND_PREFIX = "memory export"
MEMORY_ARCHIVE_COMMAND_PREFIX = "memory archive"
MEMORY_HELP_COMMAND_PREFIX = "memory help"
MEMORY_COMMAND_PREFIX = "memory"
MEMORY_OS_PATH_FLAG = "--memory-os-path"
MEMORY_INTENT_PREVIEW_FLAG = "--memory-intent-preview"
MEMORY_RETRIEVAL_PREVIEW_FLAG = "--memory-retrieval-preview"
MEMORY_ANSWER_FLAG = "--memory-answer"
MEMORY_SAFETY_GUARD_FLAG = "--memory-safety-guard"
MEMORY_CORRECTION_PREVIEW_FLAG = "--memory-correction-preview"
MEMORY_CORRECTION_CONFIRM_FLAG = "--memory-correction-confirm"
MEMORY_TEXT_FLAG = "--memory-text"
OWNER_NOTE_FLAG = "--owner-note"
_NORMAL_CHAT_RETRIEVAL_PREVIEW_DEFAULT_OWNER_NOTE = (
    "owner confirms normal chat retrieval preview"
)
_NORMAL_CHAT_MEMORY_GUARD_GENERIC_TOKENS = frozenset(
    {
        "owner",
        "owners",
        "jarvis",
        "what",
        "should",
        "you",
        "use",
        "for",
        "the",
        "is",
        "are",
        "do",
        "does",
        "how",
        "when",
        "where",
        "who",
        "why",
        "can",
        "could",
        "would",
        "will",
        "your",
        "my",
        "me",
        "tell",
        "say",
    }
)
_NORMAL_CHAT_KV_FLAG_PATTERN = re.compile(
    rf"(?P<flag>{re.escape(MEMORY_TEXT_FLAG)}|{re.escape(OWNER_NOTE_FLAG)})\s+"
    r'(?:"([^"]*)"|\'([^\']*)\'|(\S+))',
    re.IGNORECASE,
)
EXPORT_OUTPUT_PATH_FLAG = "--output-path"
CORRECTION_INTENT_LIMITATION = "correction_intent:pending"
CORRECTION_SUPERSESSION_DEFERRED_LIMITATION = "supersession_deferred_to_s2c_m6"
CORRECTION_TARGET_MEMORY_ID_PREFIX = "correction_target_memory_id:"
ACTIVE_RECALL_LIFECYCLE_STATES = frozenset({MemoryLifecycleState.confirmed})
ALLOWED_TEACH_POLICIES = frozenset(
    {
        MemoryUsePolicy.needs_confirmation,
        MemoryUsePolicy.may_suggest,
        MemoryUsePolicy.may_route,
    }
)
FORBIDDEN_TEACH_POLICIES = frozenset({MemoryUsePolicy.may_answer})
MEMORY_SUBCOMMANDS = frozenset(
    {
        "teach",
        "confirm",
        "reject",
        "recall",
        "correct",
        "supersede",
        "inspect",
        "candidates",
        "audit",
        "export",
        "archive",
        "help",
    }
)
_PIPELINE_OBSERVATION_STORE: MemoryObservationStore | None = None
_PIPELINE_OBSERVATION_JSONL_PATH: str | Path | None = None
_PIPELINE_MEMORY_OS_PATH: str | Path | None = None
_PIPELINE_CONFIRMATION_SERVICE: MemoryConfirmationService | None = None
_PIPELINE_WORKING_MEMORY_SERVICE: WorkingMemoryService | None = None
WORKING_MEMORY_COMMAND_PREFIX = "working memory"


class MemoryTeachCommandError(ValueError):
    """Strict memory teach command validation or execution error."""


class MemoryCommandError(ValueError):
    """Strict memory command validation or execution error."""


class WorkingMemoryCommandError(ValueError):
    """Strict working-memory command validation or execution error."""


@dataclass(frozen=True)
class MemoryTeachCommand:
    memory_type: MemoryType
    summary: str
    statement: str
    policy: MemoryUsePolicy = MemoryUsePolicy.needs_confirmation


@dataclass(frozen=True)
class MemoryTeachCommandParseResult:
    command: MemoryTeachCommand | None = None
    error: str | None = None
    memory_os_path: str | None = None


@dataclass(frozen=True)
class MemoryConfirmCommand:
    candidate_id: str
    note: str | None = None


@dataclass(frozen=True)
class MemoryRejectCommand:
    candidate_id: str
    reason: str | None = None


@dataclass(frozen=True)
class MemoryConfirmCommandParseResult:
    command: MemoryConfirmCommand | None = None
    error: str | None = None
    memory_os_path: str | None = None


@dataclass(frozen=True)
class MemoryRejectCommandParseResult:
    command: MemoryRejectCommand | None = None
    error: str | None = None
    memory_os_path: str | None = None


@dataclass(frozen=True)
class MemoryRecallCommand:
    list_all: bool = False
    memory_id: str | None = None
    memory_type: MemoryType | None = None


@dataclass(frozen=True)
class MemoryRecallCommandParseResult:
    command: MemoryRecallCommand | None = None
    error: str | None = None
    memory_os_path: str | None = None


@dataclass(frozen=True)
class MemoryCorrectCommand:
    summary: str
    statement: str
    target_memory_id: str | None = None
    memory_type: MemoryType = MemoryType.semantic
    policy: MemoryUsePolicy = MemoryUsePolicy.needs_confirmation


@dataclass(frozen=True)
class MemoryCorrectCommandParseResult:
    command: MemoryCorrectCommand | None = None
    error: str | None = None
    memory_os_path: str | None = None


@dataclass(frozen=True)
class MemorySupersedeCommand:
    old_memory_id: str
    candidate_id: str
    note: str | None = None


@dataclass(frozen=True)
class MemorySupersedeCommandParseResult:
    command: MemorySupersedeCommand | None = None
    error: str | None = None
    memory_os_path: str | None = None


@dataclass(frozen=True)
class MemoryInspectCommand:
    memory_id: str


@dataclass(frozen=True)
class MemoryInspectCommandParseResult:
    command: MemoryInspectCommand | None = None
    error: str | None = None
    memory_os_path: str | None = None


@dataclass(frozen=True)
class MemoryCandidatesCommand:
    list_all: bool = False
    candidate_id: str | None = None


@dataclass(frozen=True)
class MemoryCandidatesCommandParseResult:
    command: MemoryCandidatesCommand | None = None
    error: str | None = None
    memory_os_path: str | None = None


@dataclass(frozen=True)
class MemoryAuditCommandParseResult:
    error: str | None = None
    memory_os_path: str | None = None


@dataclass(frozen=True)
class MemoryExportCommand:
    output_path: str


@dataclass(frozen=True)
class MemoryExportCommandParseResult:
    command: MemoryExportCommand | None = None
    error: str | None = None
    memory_os_path: str | None = None


@dataclass(frozen=True)
class MemoryArchiveCommand:
    memory_id: str
    reason: str


@dataclass(frozen=True)
class MemoryArchiveCommandParseResult:
    command: MemoryArchiveCommand | None = None
    error: str | None = None
    memory_os_path: str | None = None


def is_memory_teach_command(raw_goal: str) -> bool:
    normalized = " ".join(str(raw_goal or "").strip().lower().split())
    return normalized.startswith(MEMORY_TEACH_COMMAND_PREFIX)


def parse_memory_teach_command(raw_goal: str) -> MemoryTeachCommandParseResult | None:
    if not is_memory_teach_command(raw_goal):
        return None
    try:
        tokens = shlex.split(raw_goal.strip())
    except ValueError as exc:
        return MemoryTeachCommandParseResult(error=f"invalid_memory_teach_command:{exc}")
    return _parse_memory_teach_tokens(tokens)


def parse_memory_teach_argv(argv: list[str]) -> MemoryTeachCommandParseResult | None:
    if len(argv) < 2 or argv[0].lower() != "memory" or argv[1].lower() != "teach":
        return None
    return _parse_memory_teach_tokens(argv)


def _parse_memory_teach_tokens(tokens: list[str]) -> MemoryTeachCommandParseResult:
    if len(tokens) < 2 or tokens[0].lower() != "memory" or tokens[1].lower() != "teach":
        return MemoryTeachCommandParseResult(error="invalid_memory_teach_command")

    parser = argparse.ArgumentParser(prog="memory teach", add_help=False)
    parser.add_argument("--memory-os-path")
    parser.add_argument("--type")
    parser.add_argument("--summary")
    parser.add_argument("--statement")
    parser.add_argument("--policy", default=MemoryUsePolicy.needs_confirmation.value)
    try:
        args = parser.parse_args(tokens[2:])
    except SystemExit:
        return MemoryTeachCommandParseResult(error="invalid_memory_teach_command")

    memory_os_path = str(args.memory_os_path).strip() if args.memory_os_path else None
    if memory_os_path == "":
        memory_os_path = None

    if not args.type or not str(args.type).strip():
        return MemoryTeachCommandParseResult(error="missing_required_flag:--type", memory_os_path=memory_os_path)
    if not args.summary or not str(args.summary).strip():
        return MemoryTeachCommandParseResult(error="missing_required_flag:--summary", memory_os_path=memory_os_path)
    if not args.statement or not str(args.statement).strip():
        return MemoryTeachCommandParseResult(error="missing_required_flag:--statement", memory_os_path=memory_os_path)

    try:
        memory_type = MemoryType(str(args.type).strip())
    except ValueError:
        valid = ", ".join(item.value for item in MemoryType)
        return MemoryTeachCommandParseResult(
            error=f"invalid_memory_type:{args.type}; allowed={valid}",
            memory_os_path=memory_os_path,
        )

    try:
        policy = MemoryUsePolicy(str(args.policy).strip())
    except ValueError:
        allowed = ", ".join(item.value for item in ALLOWED_TEACH_POLICIES)
        return MemoryTeachCommandParseResult(
            error=f"invalid_use_policy:{args.policy}; allowed={allowed}",
            memory_os_path=memory_os_path,
        )

    if policy in FORBIDDEN_TEACH_POLICIES:
        return MemoryTeachCommandParseResult(
            error="forbidden_use_policy:may_answer requires S2B-M3 confirmation and S2B-M4 application gates",
            memory_os_path=memory_os_path,
        )
    if policy not in ALLOWED_TEACH_POLICIES:
        allowed = ", ".join(item.value for item in ALLOWED_TEACH_POLICIES)
        return MemoryTeachCommandParseResult(
            error=f"invalid_use_policy:{args.policy}; allowed={allowed}",
            memory_os_path=memory_os_path,
        )

    return MemoryTeachCommandParseResult(
        command=MemoryTeachCommand(
            memory_type=memory_type,
            summary=str(args.summary).strip(),
            statement=str(args.statement).strip(),
            policy=policy,
        ),
        memory_os_path=memory_os_path,
    )


def _split_memory_teach_cli_argv(argv: list[str]) -> tuple[list[str], list[str]]:
    return _split_memory_command_cli_argv(argv)


def _append_copy_id_next_step(
    lines: list[str],
    *,
    copy_label: str,
    copy_value: str,
    next_step: str,
) -> None:
    lines.extend(
        [
            "",
            "NEXT_STEP:",
            next_step,
            f"COPY_{copy_label}:",
            copy_value,
        ]
    )


def render_memory_help() -> str:
    path_flag = MEMORY_OS_PATH_FLAG
    return "\n".join(
        [
            "JARVIS v4 Memory OS command help",
            "",
            "Authority:",
            f"- Memory OS commands require explicit {path_flag} <path> for persistent owner-confirmed memory.",
            "- v4 Memory OS JSONL is owner-confirmed Memory OS truth.",
            "- v3.5 / v5 `show memory` reads the separate v3.5 runtime memory store unless labeled otherwise.",
            "",
            "Typical flow: teach -> confirm -> recall / normal query",
            "",
            "Examples:",
            f'  python main.py v4 memory teach {path_flag} <path> --type semantic --summary "short label" --statement "Owner says ..." --policy may_suggest',
            f'  python main.py v4 memory confirm {path_flag} <path> --candidate <candidate_id> --note "owner confirmed"',
            f'  python main.py v4 memory recall {path_flag} <path> --list',
            f'  python main.py v4 memory recall {path_flag} <path> --id <memory_id>',
            f'  python main.py v4 memory correct {path_flag} <path> --memory <memory_id> --summary "correction" --statement "Owner correction ..."',
            f'  python main.py v4 memory supersede {path_flag} <path> --old <memory_id> --candidate <candidate_id> --note "owner supersede"',
            f'  python main.py v4 memory inspect {path_flag} <path> --id <memory_id>',
            f'  python main.py v4 memory candidates {path_flag} <path> --list',
            f'  python main.py v4 memory audit {path_flag} <path>',
            f'  python main.py v4 memory export {path_flag} <path> --output-path <export.jsonl>',
            f'  python main.py v4 memory archive {path_flag} <path> --id <memory_id> --reason "owner archive reason"',
            "",
            "Working memory (temporary):",
            '  python main.py v4 working memory set --key <key> --value "<summary>"',
            "  python main.py v4 working memory list",
            "- Working memory is session-only / same-process only.",
            "- Not saved to Memory OS JSONL. Not a MemoryRecord. Not permanent owner memory.",
            "",
            "Safety:",
            '- Natural-language phrases like "remember this" do NOT save Memory OS memory yet.',
            "- Use explicit memory teach + confirm commands with --memory-os-path.",
            "",
            "Not available yet:",
            "- Bulk import",
            "- Project Memory OS",
            "- UI/menu memory browser",
            "",
            "More help: python main.py v4 memory help",
        ]
    )


def is_memory_help_command(raw_goal: str) -> bool:
    normalized = " ".join(str(raw_goal or "").strip().lower().split())
    return normalized == MEMORY_HELP_COMMAND_PREFIX or normalized == MEMORY_COMMAND_PREFIX


def execute_memory_help_command(raw_goal: str = "memory help") -> str:
    _ = raw_goal
    return render_memory_help()


def _render_memory_teach_command_error(error: str) -> str:
    return "\n".join(
        [
            "Memory teach command error.",
            "",
            f"Error: {error}",
            "Required form: memory teach --type <memory_type> --summary \"<summary>\" --statement \"<owner statement>\"",
            f"Required: {MEMORY_OS_PATH_FLAG} <explicit_owner_path>",
            "Optional: --policy needs_confirmation|may_suggest|may_route",
            "No action was executed.",
        ]
    )


def _render_memory_teach_command_success(candidate: TeachingCandidate) -> str:
    observation_id = candidate.source_observation_id or "none"
    lines = [
        "Teaching candidate created.",
        "",
        f"candidate_id: {candidate.candidate_id}",
        "status: pending",
        f"proposed_memory_type: {candidate.proposed_memory_type.value}",
        f"proposed_use_policy: {candidate.proposed_use_policy.value}",
        f"source_observation_id: {observation_id}",
        "Active memory: no",
        "Confirmation required: yes (S2B-M3)",
        "Answer behavior: unchanged",
    ]
    _append_copy_id_next_step(
        lines,
        copy_label="CANDIDATE_ID",
        copy_value=candidate.candidate_id,
        next_step=(
            f"memory confirm {MEMORY_OS_PATH_FLAG} <path> --candidate {candidate.candidate_id} "
            '--note "owner confirmed"'
        ),
    )
    return "\n".join(lines)


def _record_memory_teach_observation(
    raw_input: str,
    *,
    observation_store: MemoryObservationStore,
    input_channel: str,
    system_response_summary: str | None = None,
) -> ObservationRecord:
    observation = observation_store.record_observation(
        raw_input,
        (
            f"{OBSERVATION_CONTEXT_PREFIX}:checkpoint=S2B-M2:"
            f"input_channel={input_channel}:command=memory_teach"
        ),
        input_channel,
        interpretation_sources=(_default_observation_interpretation_source(),),
        normalized_input=normalize_text(raw_input),
        system_response_summary=system_response_summary,
        source_event_id=f"{input_channel}:memory_teach",
    )
    errors = validate_observation_record(observation)
    if errors:
        raise MemoryTeachCommandError("; ".join(errors))
    if observation_can_answer(observation):
        raise MemoryTeachCommandError("observation_cannot_answer")
    return observation


def execute_memory_teach_command(
    raw_goal: str,
    *,
    observation_store: MemoryObservationStore | None = None,
    observation_jsonl_path: str | Path | None = None,
    memory_os_path: str | Path | None = None,
    input_channel: str = "v4_cli",
    teach_argv: list[str] | None = None,
    lenient_load: bool = False,
) -> str:
    parsed = (
        parse_memory_teach_argv(teach_argv)
        if teach_argv is not None
        else parse_memory_teach_command(raw_goal)
    )
    if parsed is None:
        raise MemoryTeachCommandError("not_a_memory_teach_command")
    if parsed.error is not None:
        return _render_memory_teach_command_error(parsed.error)
    assert parsed.command is not None

    if parsed.memory_os_path is None and memory_os_path is None:
        return _render_memory_teach_command_error("missing_required_flag:--memory-os-path")

    resolved_path = _coalesce_memory_os_path(
        memory_os_path=memory_os_path or parsed.memory_os_path,
        observation_jsonl_path=observation_jsonl_path,
    )
    if resolved_path is None:
        return _render_memory_teach_command_error("missing_required_flag:--memory-os-path")

    store = _resolve_observation_store(
        observation_store,
        observation_jsonl_path=resolved_path,
        memory_os_path=memory_os_path or parsed.memory_os_path,
        lenient_load=lenient_load or bool(parsed.memory_os_path or memory_os_path),
    )
    service = _resolve_confirmation_service(
        None,
        observation_store=store,
        memory_os_path=resolved_path,
        lenient_load=lenient_load or bool(parsed.memory_os_path or memory_os_path),
    )
    command_text = raw_goal.strip() if teach_argv is None else " ".join(teach_argv)
    observation = _record_memory_teach_observation(
        command_text,
        observation_store=store,
        input_channel=input_channel,
    )

    candidate = store.create_teaching_candidate(
        parsed.command.statement,
        parsed.command.memory_type,
        parsed.command.summary,
        parsed.command.policy,
        source_observation_id=observation.observation_id,
        source_event_id=f"{input_channel}:memory_teach",
    )
    candidate_errors = validate_teaching_candidate(candidate)
    if candidate_errors:
        raise MemoryTeachCommandError("; ".join(candidate_errors))
    if teaching_candidate_is_active_memory(candidate):
        raise MemoryTeachCommandError("teaching_candidate_is_not_active_memory")

    rendered = _render_memory_teach_command_success(candidate)
    _maybe_persist_memory_os(
        resolved_path,
        observation_store=store,
        confirmation_service=service,
    )

    return rendered


def is_memory_confirm_command(raw_goal: str) -> bool:
    normalized = " ".join(str(raw_goal or "").strip().lower().split())
    return normalized.startswith(MEMORY_CONFIRM_COMMAND_PREFIX)


def is_memory_reject_command(raw_goal: str) -> bool:
    normalized = " ".join(str(raw_goal or "").strip().lower().split())
    return normalized.startswith(MEMORY_REJECT_COMMAND_PREFIX)


def is_memory_recall_command(raw_goal: str) -> bool:
    normalized = " ".join(str(raw_goal or "").strip().lower().split())
    return normalized.startswith(MEMORY_RECALL_COMMAND_PREFIX)


def is_memory_correct_command(raw_goal: str) -> bool:
    normalized = " ".join(str(raw_goal or "").strip().lower().split())
    return normalized.startswith(MEMORY_CORRECT_COMMAND_PREFIX)


def is_memory_supersede_command(raw_goal: str) -> bool:
    normalized = " ".join(str(raw_goal or "").strip().lower().split())
    return normalized.startswith(MEMORY_SUPERSEDE_COMMAND_PREFIX)


def parse_memory_recall_command(raw_goal: str) -> MemoryRecallCommandParseResult | None:
    if not is_memory_recall_command(raw_goal):
        return None
    try:
        tokens = shlex.split(raw_goal.strip())
    except ValueError as exc:
        return MemoryRecallCommandParseResult(error=f"invalid_memory_recall_command:{exc}")
    return _parse_memory_recall_tokens(tokens)


def parse_memory_recall_argv(argv: list[str]) -> MemoryRecallCommandParseResult | None:
    if len(argv) < 2 or argv[0].lower() != "memory" or argv[1].lower() != "recall":
        return None
    return _parse_memory_recall_tokens(argv)


def _parse_memory_recall_tokens(tokens: list[str]) -> MemoryRecallCommandParseResult:
    if len(tokens) < 2 or tokens[0].lower() != "memory" or tokens[1].lower() != "recall":
        return MemoryRecallCommandParseResult(error="invalid_memory_recall_command")

    parser = argparse.ArgumentParser(prog="memory recall", add_help=False)
    parser.add_argument("--memory-os-path")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--id")
    parser.add_argument("--type")
    try:
        args = parser.parse_args(tokens[2:])
    except SystemExit:
        return MemoryRecallCommandParseResult(error="invalid_memory_recall_command")

    memory_os_path = str(args.memory_os_path).strip() if args.memory_os_path else None
    if memory_os_path == "":
        memory_os_path = None

    if memory_os_path is None:
        return MemoryRecallCommandParseResult(
            error="missing_required_flag:--memory-os-path",
            memory_os_path=None,
        )

    memory_id = str(args.id).strip() if args.id else None
    if memory_id == "":
        memory_id = None

    memory_type: MemoryType | None = None
    if args.type is not None and str(args.type).strip():
        try:
            memory_type = MemoryType(str(args.type).strip())
        except ValueError:
            valid = ", ".join(item.value for item in MemoryType)
            return MemoryRecallCommandParseResult(
                error=f"invalid_memory_type:{args.type}; allowed={valid}",
                memory_os_path=memory_os_path,
            )

    if args.list and memory_id is not None:
        return MemoryRecallCommandParseResult(
            error="conflicting_recall_flags:--list and --id",
            memory_os_path=memory_os_path,
        )

    if not args.list and memory_id is None and memory_type is None:
        return MemoryRecallCommandParseResult(
            error="missing_recall_action:specify --list, --id, or --type",
            memory_os_path=memory_os_path,
        )

    return MemoryRecallCommandParseResult(
        command=MemoryRecallCommand(
            list_all=bool(args.list or memory_type is not None),
            memory_id=memory_id,
            memory_type=memory_type,
        ),
        memory_os_path=memory_os_path,
    )


def parse_memory_confirm_command(raw_goal: str) -> MemoryConfirmCommandParseResult | None:
    if not is_memory_confirm_command(raw_goal):
        return None
    try:
        tokens = shlex.split(raw_goal.strip())
    except ValueError as exc:
        return MemoryConfirmCommandParseResult(error=f"invalid_memory_confirm_command:{exc}")
    return _parse_memory_confirm_tokens(tokens)


def parse_memory_confirm_argv(argv: list[str]) -> MemoryConfirmCommandParseResult | None:
    if len(argv) < 2 or argv[0].lower() != "memory" or argv[1].lower() != "confirm":
        return None
    return _parse_memory_confirm_tokens(argv)


def _parse_memory_confirm_tokens(tokens: list[str]) -> MemoryConfirmCommandParseResult:
    if len(tokens) < 2 or tokens[0].lower() != "memory" or tokens[1].lower() != "confirm":
        return MemoryConfirmCommandParseResult(error="invalid_memory_confirm_command")

    parser = argparse.ArgumentParser(prog="memory confirm", add_help=False)
    parser.add_argument("--memory-os-path")
    parser.add_argument("--candidate")
    parser.add_argument("--note")
    try:
        args = parser.parse_args(tokens[2:])
    except SystemExit:
        return MemoryConfirmCommandParseResult(error="invalid_memory_confirm_command")

    memory_os_path = str(args.memory_os_path).strip() if args.memory_os_path else None
    if memory_os_path == "":
        memory_os_path = None

    if not args.candidate or not str(args.candidate).strip():
        return MemoryConfirmCommandParseResult(
            error="missing_required_flag:--candidate",
            memory_os_path=memory_os_path,
        )

    note = str(args.note).strip() if args.note else None
    if note == "":
        note = None

    return MemoryConfirmCommandParseResult(
        command=MemoryConfirmCommand(
            candidate_id=str(args.candidate).strip(),
            note=note,
        ),
        memory_os_path=memory_os_path,
    )


def parse_memory_reject_command(raw_goal: str) -> MemoryRejectCommandParseResult | None:
    if not is_memory_reject_command(raw_goal):
        return None
    try:
        tokens = shlex.split(raw_goal.strip())
    except ValueError as exc:
        return MemoryRejectCommandParseResult(error=f"invalid_memory_reject_command:{exc}")
    return _parse_memory_reject_tokens(tokens)


def parse_memory_reject_argv(argv: list[str]) -> MemoryRejectCommandParseResult | None:
    if len(argv) < 2 or argv[0].lower() != "memory" or argv[1].lower() != "reject":
        return None
    return _parse_memory_reject_tokens(argv)


def _parse_memory_reject_tokens(tokens: list[str]) -> MemoryRejectCommandParseResult:
    if len(tokens) < 2 or tokens[0].lower() != "memory" or tokens[1].lower() != "reject":
        return MemoryRejectCommandParseResult(error="invalid_memory_reject_command")

    parser = argparse.ArgumentParser(prog="memory reject", add_help=False)
    parser.add_argument("--memory-os-path")
    parser.add_argument("--candidate")
    parser.add_argument("--reason")
    try:
        args = parser.parse_args(tokens[2:])
    except SystemExit:
        return MemoryRejectCommandParseResult(error="invalid_memory_reject_command")

    memory_os_path = str(args.memory_os_path).strip() if args.memory_os_path else None
    if memory_os_path == "":
        memory_os_path = None

    if not args.candidate or not str(args.candidate).strip():
        return MemoryRejectCommandParseResult(
            error="missing_required_flag:--candidate",
            memory_os_path=memory_os_path,
        )

    reason = str(args.reason).strip() if args.reason else None
    if reason == "":
        reason = None

    return MemoryRejectCommandParseResult(
        command=MemoryRejectCommand(
            candidate_id=str(args.candidate).strip(),
            reason=reason,
        ),
        memory_os_path=memory_os_path,
    )


def _split_memory_command_cli_argv(argv: list[str]) -> tuple[list[str], list[str]]:
    v4_option_flags = {
        "--execute",
        "--base-dir",
        "--store-path",
        "--memory-path",
        "--json",
        "--debug",
        "--approve",
        "--learn-approve",
        "-h",
        "--help",
    }
    command_tokens: list[str] = []
    rest: list[str] = []
    for index, token in enumerate(argv):
        if token in v4_option_flags:
            rest = argv[index:]
            break
        command_tokens.append(token)
    return command_tokens, rest


def _render_memory_confirm_command_error(error: str) -> str:
    return "\n".join(
        [
            "Memory confirm command error.",
            "",
            f"Error: {error}",
            'Required form: memory confirm --candidate <candidate_id> [--note "<confirmation note>"]',
            f'Optional: {MEMORY_OS_PATH_FLAG} <explicit_owner_path> (required for cross-process persistence)',
            "No action was executed.",
        ]
    )


def _render_memory_confirm_command_success(memory: MemoryRecord, *, candidate_id: str) -> str:
    lines = [
        "Memory confirmed.",
        "",
        f"memory_id: {memory.memory_id}",
        f"candidate_id: {candidate_id}",
        f"lifecycle_state: {memory.lifecycle_state.value}",
        f"use_policy: {memory.use_policy.value}",
        "confirmation_source: owner",
        "Shell answer application: not wired until S2B-M4",
        "Active memory in shell: no",
        "No execution claimed.",
    ]
    _append_copy_id_next_step(
        lines,
        copy_label="MEMORY_ID",
        copy_value=memory.memory_id,
        next_step=f"memory recall {MEMORY_OS_PATH_FLAG} <path> --list",
    )
    return "\n".join(lines)


def _render_memory_reject_command_error(error: str) -> str:
    return "\n".join(
        [
            "Memory reject command error.",
            "",
            f"Error: {error}",
            'Required form: memory reject --candidate <candidate_id> [--reason "<rejection reason>"]',
            f'Optional: {MEMORY_OS_PATH_FLAG} <explicit_owner_path> (required for cross-process persistence)',
            "No action was executed.",
        ]
    )


def _render_memory_reject_command_success(candidate: TeachingCandidate) -> str:
    return "\n".join(
        [
            "Candidate rejected.",
            "",
            f"candidate_id: {candidate.candidate_id}",
            "memory created: no",
            "active memory: no",
        ]
    )


def execute_memory_confirm_command(
    raw_goal: str,
    *,
    observation_store: MemoryObservationStore | None = None,
    observation_jsonl_path: str | Path | None = None,
    memory_os_path: str | Path | None = None,
    confirmation_service: MemoryConfirmationService | None = None,
    input_channel: str = "v4_cli",
    confirm_argv: list[str] | None = None,
    lenient_load: bool = False,
) -> str:
    _ = input_channel
    parsed = (
        parse_memory_confirm_argv(confirm_argv)
        if confirm_argv is not None
        else parse_memory_confirm_command(raw_goal)
    )
    if parsed is None:
        raise MemoryCommandError("not_a_memory_confirm_command")
    if parsed.error is not None:
        return _render_memory_confirm_command_error(parsed.error)
    assert parsed.command is not None

    resolved_path = _coalesce_memory_os_path(
        memory_os_path=memory_os_path or parsed.memory_os_path,
        observation_jsonl_path=observation_jsonl_path,
    )
    store = _resolve_observation_store(
        observation_store,
        observation_jsonl_path=resolved_path,
        memory_os_path=memory_os_path or parsed.memory_os_path,
        lenient_load=lenient_load or bool(parsed.memory_os_path or memory_os_path),
    )
    service = _resolve_confirmation_service(
        confirmation_service,
        observation_store=store,
        memory_os_path=resolved_path,
        lenient_load=lenient_load or bool(parsed.memory_os_path or memory_os_path),
    )

    if store.get_candidate(parsed.command.candidate_id) is None:
        return _render_memory_confirm_command_error("candidate_not_found")

    try:
        memory = service.confirm_candidate(
            parsed.command.candidate_id,
            confirmed_by="owner",
            confirmation_note=parsed.command.note,
        )
    except ValueError as exc:
        return _render_memory_confirm_command_error(str(exc))

    jsonl_path = resolved_path
    _maybe_persist_memory_os(
        jsonl_path,
        observation_store=store,
        confirmation_service=service,
    )

    return _render_memory_confirm_command_success(
        memory,
        candidate_id=parsed.command.candidate_id,
    )


def execute_memory_reject_command(
    raw_goal: str,
    *,
    observation_store: MemoryObservationStore | None = None,
    observation_jsonl_path: str | Path | None = None,
    memory_os_path: str | Path | None = None,
    confirmation_service: MemoryConfirmationService | None = None,
    input_channel: str = "v4_cli",
    reject_argv: list[str] | None = None,
    lenient_load: bool = False,
) -> str:
    _ = input_channel
    parsed = (
        parse_memory_reject_argv(reject_argv)
        if reject_argv is not None
        else parse_memory_reject_command(raw_goal)
    )
    if parsed is None:
        raise MemoryCommandError("not_a_memory_reject_command")
    if parsed.error is not None:
        return _render_memory_reject_command_error(parsed.error)
    assert parsed.command is not None

    resolved_path = _coalesce_memory_os_path(
        memory_os_path=memory_os_path or parsed.memory_os_path,
        observation_jsonl_path=observation_jsonl_path,
    )
    store = _resolve_observation_store(
        observation_store,
        observation_jsonl_path=resolved_path,
        memory_os_path=memory_os_path or parsed.memory_os_path,
        lenient_load=lenient_load or bool(parsed.memory_os_path or memory_os_path),
    )
    service = _resolve_confirmation_service(
        confirmation_service,
        observation_store=store,
        memory_os_path=resolved_path,
        lenient_load=lenient_load or bool(parsed.memory_os_path or memory_os_path),
    )

    if store.get_candidate(parsed.command.candidate_id) is None:
        return _render_memory_reject_command_error("candidate_not_found")

    try:
        candidate = service.reject_candidate(
            parsed.command.candidate_id,
            rejected_by="owner",
            reason=parsed.command.reason,
        )
    except ValueError as exc:
        return _render_memory_reject_command_error(str(exc))

    jsonl_path = resolved_path
    _maybe_persist_memory_os(
        jsonl_path,
        observation_store=store,
        confirmation_service=service,
    )

    return _render_memory_reject_command_success(candidate)


def _render_memory_recall_command_error(error: str) -> str:
    return "\n".join(
        [
            "Memory recall command error.",
            "",
            f"Error: {error}",
            f"Required: {MEMORY_OS_PATH_FLAG} <explicit_owner_path>",
            "Forms:",
            f"  memory recall {MEMORY_OS_PATH_FLAG} <path> --list",
            f"  memory recall {MEMORY_OS_PATH_FLAG} <path> --id <memory_id>",
            f"  memory recall {MEMORY_OS_PATH_FLAG} <path> --type <memory_type>",
            "Read-only confirmed memory recall only. No action was executed.",
        ]
    )


def _recall_lineage_fields(memory: MemoryRecord) -> tuple[str | None, str | None]:
    source_candidate_id: str | None = None
    source_observation_id: str | None = None
    for linked_id in memory.linked_memory_ids:
        if linked_id.startswith("cand-"):
            source_candidate_id = linked_id
        elif linked_id.startswith("obs-"):
            source_observation_id = linked_id
    return source_candidate_id, source_observation_id


def _memory_is_active_for_recall(memory: MemoryRecord) -> bool:
    return memory.lifecycle_state in ACTIVE_RECALL_LIFECYCLE_STATES


def _list_active_confirmed_memories(
    service: MemoryConfirmationService,
    *,
    memory_type: MemoryType | None = None,
) -> list[MemoryRecord]:
    memories = service.list_memories(lifecycle_state=MemoryLifecycleState.confirmed)
    memories = [item for item in memories if _memory_is_active_for_recall(item)]
    if memory_type is not None:
        memories = [item for item in memories if item.memory_type is memory_type]
    return sorted(memories, key=lambda item: item.memory_id)


def render_memory_recall_detail(memory: MemoryRecord) -> str:
    source_candidate_id, source_observation_id = _recall_lineage_fields(memory)
    lines = [
        "Confirmed memory recall.",
        "",
        f"memory_id: {memory.memory_id}",
        f"memory_type: {memory.memory_type.value}",
        f"lifecycle_state: {memory.lifecycle_state.value}",
        f"use_policy: {memory.use_policy.value}",
        f"confidence: {memory.confidence.value}",
        f"content_summary: {memory.content_summary}",
        f"provenance_source_type: {memory.provenance.source_type.value}",
        f"provenance_created_by: {memory.provenance.created_by}",
    ]
    if source_candidate_id is not None:
        lines.append(f"source_candidate_id: {source_candidate_id}")
    if source_observation_id is not None:
        lines.append(f"source_observation_id: {source_observation_id}")
    lines.extend(
        [
            "raw_content: withheld",
            "Recall only. No memory answer behavior.",
        ]
    )
    return "\n".join(lines)


def render_memory_recall_list(memories: list[MemoryRecord]) -> str:
    if not memories:
        return "\n".join(
            [
                "Confirmed memory recall list.",
                "",
                "count: 0",
                "No active confirmed memories found.",
                "Recall only. No memory answer behavior.",
            ]
        )

    lines = [
        "Confirmed memory recall list.",
        "",
        f"count: {len(memories)}",
    ]
    for index, memory in enumerate(memories, start=1):
        source_candidate_id, source_observation_id = _recall_lineage_fields(memory)
        lines.extend(
            [
                "",
                f"[{index}]",
                f"memory_id: {memory.memory_id}",
                f"memory_type: {memory.memory_type.value}",
                f"lifecycle_state: {memory.lifecycle_state.value}",
                f"use_policy: {memory.use_policy.value}",
                f"confidence: {memory.confidence.value}",
                f"content_summary: {memory.content_summary}",
                f"provenance_source_type: {memory.provenance.source_type.value}",
            ]
        )
        if source_candidate_id is not None:
            lines.append(f"source_candidate_id: {source_candidate_id}")
        if source_observation_id is not None:
            lines.append(f"source_observation_id: {source_observation_id}")
    lines.extend(
        [
            "",
            "raw_content: withheld",
            "Recall only. No memory answer behavior.",
        ]
    )
    return "\n".join(lines)


def execute_memory_recall_command(
    raw_goal: str,
    *,
    observation_store: MemoryObservationStore | None = None,
    memory_os_path: str | Path | None = None,
    confirmation_service: MemoryConfirmationService | None = None,
    input_channel: str = "v4_cli",
    recall_argv: list[str] | None = None,
    lenient_load: bool = False,
) -> str:
    _ = input_channel
    parsed = (
        parse_memory_recall_argv(recall_argv)
        if recall_argv is not None
        else parse_memory_recall_command(raw_goal)
    )
    if parsed is None:
        raise MemoryCommandError("not_a_memory_recall_command")
    if parsed.error is not None:
        return _render_memory_recall_command_error(parsed.error)
    assert parsed.command is not None

    if parsed.memory_os_path is None and memory_os_path is None:
        return _render_memory_recall_command_error("missing_required_flag:--memory-os-path")

    resolved_path = _coalesce_memory_os_path(
        memory_os_path=memory_os_path or parsed.memory_os_path,
        observation_jsonl_path=None,
    )
    if resolved_path is None:
        return _render_memory_recall_command_error("missing_required_flag:--memory-os-path")

    store = _resolve_observation_store(
        observation_store,
        observation_jsonl_path=resolved_path,
        memory_os_path=memory_os_path or parsed.memory_os_path,
        lenient_load=True if (lenient_load or parsed.memory_os_path or memory_os_path) else lenient_load,
    )
    service = _resolve_confirmation_service(
        confirmation_service,
        observation_store=store,
        memory_os_path=resolved_path,
        lenient_load=True if (lenient_load or parsed.memory_os_path or memory_os_path) else lenient_load,
    )

    if parsed.command.memory_id is not None:
        memory = service.get_memory(parsed.command.memory_id)
        if memory is None or not _memory_is_active_for_recall(memory):
            return _render_memory_recall_command_error(
                f"memory_not_found:{parsed.command.memory_id}"
            )
        return render_memory_recall_detail(memory)

    memories = _list_active_confirmed_memories(
        service,
        memory_type=parsed.command.memory_type,
    )
    return render_memory_recall_list(memories)


def parse_memory_correct_command(raw_goal: str) -> MemoryCorrectCommandParseResult | None:
    if not is_memory_correct_command(raw_goal):
        return None
    try:
        tokens = shlex.split(raw_goal.strip())
    except ValueError as exc:
        return MemoryCorrectCommandParseResult(error=f"invalid_memory_correct_command:{exc}")
    return _parse_memory_correct_tokens(tokens)


def parse_memory_correct_argv(argv: list[str]) -> MemoryCorrectCommandParseResult | None:
    if len(argv) < 2 or argv[0].lower() != "memory" or argv[1].lower() != "correct":
        return None
    return _parse_memory_correct_tokens(argv)


def _parse_memory_correct_tokens(tokens: list[str]) -> MemoryCorrectCommandParseResult:
    if len(tokens) < 2 or tokens[0].lower() != "memory" or tokens[1].lower() != "correct":
        return MemoryCorrectCommandParseResult(error="invalid_memory_correct_command")

    parser = argparse.ArgumentParser(prog="memory correct", add_help=False)
    parser.add_argument("--memory-os-path")
    parser.add_argument("--memory")
    parser.add_argument("--type")
    parser.add_argument("--summary")
    parser.add_argument("--statement")
    parser.add_argument("--policy", default=MemoryUsePolicy.needs_confirmation.value)
    try:
        args = parser.parse_args(tokens[2:])
    except SystemExit:
        return MemoryCorrectCommandParseResult(error="invalid_memory_correct_command")

    memory_os_path = str(args.memory_os_path).strip() if args.memory_os_path else None
    if memory_os_path == "":
        memory_os_path = None

    if memory_os_path is None:
        return MemoryCorrectCommandParseResult(
            error="missing_required_flag:--memory-os-path",
            memory_os_path=None,
        )

    if not args.summary or not str(args.summary).strip():
        return MemoryCorrectCommandParseResult(
            error="missing_required_flag:--summary",
            memory_os_path=memory_os_path,
        )
    if not args.statement or not str(args.statement).strip():
        return MemoryCorrectCommandParseResult(
            error="missing_required_flag:--statement",
            memory_os_path=memory_os_path,
        )

    target_memory_id = str(args.memory).strip() if args.memory else None
    if target_memory_id == "":
        target_memory_id = None

    memory_type = MemoryType.semantic
    if args.type is not None and str(args.type).strip():
        try:
            memory_type = MemoryType(str(args.type).strip())
        except ValueError:
            valid = ", ".join(item.value for item in MemoryType)
            return MemoryCorrectCommandParseResult(
                error=f"invalid_memory_type:{args.type}; allowed={valid}",
                memory_os_path=memory_os_path,
            )

    try:
        policy = MemoryUsePolicy(str(args.policy).strip())
    except ValueError:
        allowed = ", ".join(item.value for item in ALLOWED_TEACH_POLICIES)
        return MemoryCorrectCommandParseResult(
            error=f"invalid_use_policy:{args.policy}; allowed={allowed}",
            memory_os_path=memory_os_path,
        )

    if policy in FORBIDDEN_TEACH_POLICIES:
        return MemoryCorrectCommandParseResult(
            error="forbidden_use_policy:may_answer requires S2B-M3 confirmation and S2B-M4 application gates",
            memory_os_path=memory_os_path,
        )
    if policy not in ALLOWED_TEACH_POLICIES:
        allowed = ", ".join(item.value for item in ALLOWED_TEACH_POLICIES)
        return MemoryCorrectCommandParseResult(
            error=f"invalid_use_policy:{args.policy}; allowed={allowed}",
            memory_os_path=memory_os_path,
        )

    return MemoryCorrectCommandParseResult(
        command=MemoryCorrectCommand(
            summary=str(args.summary).strip(),
            statement=str(args.statement).strip(),
            target_memory_id=target_memory_id,
            memory_type=memory_type,
            policy=policy,
        ),
        memory_os_path=memory_os_path,
    )


def _render_memory_correct_command_error(error: str) -> str:
    return "\n".join(
        [
            "Memory correct command error.",
            "",
            f"Error: {error}",
            'Required form: memory correct --summary "<corrected summary>" --statement "<owner correction>"',
            'Optional: --memory <memory_id> (target confirmed memory to correct)',
            "Optional: --type <memory_type> (when --memory omitted; default semantic)",
            "Optional: --policy needs_confirmation|may_suggest|may_route",
            f"Required: {MEMORY_OS_PATH_FLAG} <explicit_owner_path>",
            "No action was executed.",
        ]
    )


def _correction_candidate_limitations(target_memory_id: str | None) -> tuple[str, ...]:
    limitations = (
        "teaching_candidate_not_truth",
        CORRECTION_INTENT_LIMITATION,
        CORRECTION_SUPERSESSION_DEFERRED_LIMITATION,
    )
    if target_memory_id is not None:
        return limitations + (f"{CORRECTION_TARGET_MEMORY_ID_PREFIX}{target_memory_id}",)
    return limitations


def correction_target_memory_id_from_candidate(candidate: TeachingCandidate) -> str | None:
    for item in candidate.limitations:
        if item.startswith(CORRECTION_TARGET_MEMORY_ID_PREFIX):
            return item[len(CORRECTION_TARGET_MEMORY_ID_PREFIX) :]
    return None


def _validate_correction_target_memory(
    service: MemoryConfirmationService,
    memory_id: str,
) -> tuple[MemoryRecord | None, str | None]:
    memory = service.get_memory(memory_id)
    if memory is None:
        return None, f"memory_not_found:{memory_id}"
    if memory.lifecycle_state is MemoryLifecycleState.rejected:
        return None, f"target_memory_rejected:{memory_id}"
    if memory.lifecycle_state is MemoryLifecycleState.superseded:
        return None, f"target_memory_superseded:{memory_id}"
    if memory.lifecycle_state is MemoryLifecycleState.archived:
        return None, f"target_memory_archived:{memory_id}"
    if memory.lifecycle_state is MemoryLifecycleState.expired:
        return None, f"target_memory_expired:{memory_id}"
    if not _memory_is_active_for_recall(memory):
        return None, f"target_memory_not_correctable:{memory_id}"
    return memory, None


def _render_memory_correct_command_success(
    candidate: TeachingCandidate,
    *,
    target_memory_id: str | None,
) -> str:
    observation_id = candidate.source_observation_id or "none"
    target = target_memory_id or "none"
    lines = [
        "Correction candidate created.",
        "",
        f"candidate_id: {candidate.candidate_id}",
        "status: pending",
        f"target_memory_id: {target}",
        f"proposed_memory_type: {candidate.proposed_memory_type.value}",
        f"proposed_use_policy: {candidate.proposed_use_policy.value}",
        f"source_observation_id: {observation_id}",
        "Active memory: no",
        "MemoryRecord created: no",
        "Old memory changed: no",
        "Confirmation required: yes",
        "Supersession deferred to S2C-M6",
        "Answer behavior: unchanged",
    ]
    _append_copy_id_next_step(
        lines,
        copy_label="CANDIDATE_ID",
        copy_value=candidate.candidate_id,
        next_step=(
            f"memory supersede {MEMORY_OS_PATH_FLAG} <path> --old {target} "
            f"--candidate {candidate.candidate_id} --note \"owner supersede\""
            if target_memory_id
            else (
                f"memory confirm {MEMORY_OS_PATH_FLAG} <path> --candidate {candidate.candidate_id} "
                '--note "owner confirmed correction"'
            )
        ),
    )
    return "\n".join(lines)


def _record_memory_correct_observation(
    raw_input: str,
    *,
    observation_store: MemoryObservationStore,
    input_channel: str,
    system_response_summary: str | None = None,
) -> ObservationRecord:
    observation = observation_store.record_observation(
        raw_input,
        (
            f"{OBSERVATION_CONTEXT_PREFIX}:checkpoint=S2C-M5:"
            f"input_channel={input_channel}:command=memory_correct"
        ),
        input_channel,
        interpretation_sources=(_default_observation_interpretation_source(),),
        normalized_input=normalize_text(raw_input),
        system_response_summary=system_response_summary,
        source_event_id=f"{input_channel}:memory_correct",
    )
    errors = validate_observation_record(observation)
    if errors:
        raise MemoryCommandError("; ".join(errors))
    if observation_can_answer(observation):
        raise MemoryCommandError("observation_cannot_answer")
    return observation


def execute_memory_correct_command(
    raw_goal: str,
    *,
    observation_store: MemoryObservationStore | None = None,
    observation_jsonl_path: str | Path | None = None,
    memory_os_path: str | Path | None = None,
    confirmation_service: MemoryConfirmationService | None = None,
    input_channel: str = "v4_cli",
    correct_argv: list[str] | None = None,
    lenient_load: bool = False,
) -> str:
    parsed = (
        parse_memory_correct_argv(correct_argv)
        if correct_argv is not None
        else parse_memory_correct_command(raw_goal)
    )
    if parsed is None:
        raise MemoryCommandError("not_a_memory_correct_command")
    if parsed.error is not None:
        return _render_memory_correct_command_error(parsed.error)
    assert parsed.command is not None

    if parsed.memory_os_path is None and memory_os_path is None:
        return _render_memory_correct_command_error("missing_required_flag:--memory-os-path")

    resolved_path = _coalesce_memory_os_path(
        memory_os_path=memory_os_path or parsed.memory_os_path,
        observation_jsonl_path=observation_jsonl_path,
    )
    if resolved_path is None:
        return _render_memory_correct_command_error("missing_required_flag:--memory-os-path")

    store = _resolve_observation_store(
        observation_store,
        observation_jsonl_path=resolved_path,
        memory_os_path=memory_os_path or parsed.memory_os_path,
        lenient_load=True if (lenient_load or parsed.memory_os_path or memory_os_path) else lenient_load,
    )
    service = _resolve_confirmation_service(
        confirmation_service,
        observation_store=store,
        memory_os_path=resolved_path,
        lenient_load=True if (lenient_load or parsed.memory_os_path or memory_os_path) else lenient_load,
    )

    target_memory: MemoryRecord | None = None
    target_memory_id = parsed.command.target_memory_id
    if target_memory_id is not None:
        target_memory, target_error = _validate_correction_target_memory(service, target_memory_id)
        if target_error is not None:
            return _render_memory_correct_command_error(target_error)

    proposed_memory_type = (
        target_memory.memory_type
        if target_memory is not None
        else parsed.command.memory_type
    )

    command_text = raw_goal.strip() if correct_argv is None else " ".join(correct_argv)
    observation = _record_memory_correct_observation(
        command_text,
        observation_store=store,
        input_channel=input_channel,
    )

    candidate = store.create_teaching_candidate(
        parsed.command.statement,
        proposed_memory_type,
        parsed.command.summary,
        parsed.command.policy,
        source_observation_id=observation.observation_id,
        limitations=_correction_candidate_limitations(target_memory_id),
        source_event_id=f"{input_channel}:memory_correct",
    )
    candidate_errors = validate_teaching_candidate(candidate)
    if candidate_errors:
        raise MemoryCommandError("; ".join(candidate_errors))
    if teaching_candidate_is_active_memory(candidate):
        raise MemoryCommandError("teaching_candidate_is_not_active_memory")

    rendered = _render_memory_correct_command_success(
        candidate,
        target_memory_id=target_memory_id,
    )
    _maybe_persist_memory_os(
        resolved_path,
        observation_store=store,
        confirmation_service=service,
    )

    return rendered


def parse_memory_supersede_command(raw_goal: str) -> MemorySupersedeCommandParseResult | None:
    if not is_memory_supersede_command(raw_goal):
        return None
    try:
        tokens = shlex.split(raw_goal.strip())
    except ValueError as exc:
        return MemorySupersedeCommandParseResult(error=f"invalid_memory_supersede_command:{exc}")
    return _parse_memory_supersede_tokens(tokens)


def parse_memory_supersede_argv(argv: list[str]) -> MemorySupersedeCommandParseResult | None:
    if len(argv) < 2 or argv[0].lower() != "memory" or argv[1].lower() != "supersede":
        return None
    return _parse_memory_supersede_tokens(argv)


def _parse_memory_supersede_tokens(tokens: list[str]) -> MemorySupersedeCommandParseResult:
    if len(tokens) < 2 or tokens[0].lower() != "memory" or tokens[1].lower() != "supersede":
        return MemorySupersedeCommandParseResult(error="invalid_memory_supersede_command")

    parser = argparse.ArgumentParser(prog="memory supersede", add_help=False)
    parser.add_argument("--memory-os-path")
    parser.add_argument("--old")
    parser.add_argument("--candidate")
    parser.add_argument("--note")
    parser.add_argument("--reason")
    try:
        args = parser.parse_args(tokens[2:])
    except SystemExit:
        return MemorySupersedeCommandParseResult(error="invalid_memory_supersede_command")

    memory_os_path = str(args.memory_os_path).strip() if args.memory_os_path else None
    if memory_os_path == "":
        memory_os_path = None

    if memory_os_path is None:
        return MemorySupersedeCommandParseResult(
            error="missing_required_flag:--memory-os-path",
            memory_os_path=None,
        )

    if not args.old or not str(args.old).strip():
        return MemorySupersedeCommandParseResult(
            error="missing_required_flag:--old",
            memory_os_path=memory_os_path,
        )
    if not args.candidate or not str(args.candidate).strip():
        return MemorySupersedeCommandParseResult(
            error="missing_required_flag:--candidate",
            memory_os_path=memory_os_path,
        )

    note = str(args.note).strip() if args.note else None
    if note == "":
        note = None
    reason = str(args.reason).strip() if args.reason else None
    if reason == "":
        reason = None
    confirmation_note = note or reason
    if confirmation_note is None:
        return MemorySupersedeCommandParseResult(
            error="missing_required_flag:--note_or_reason",
            memory_os_path=memory_os_path,
        )

    return MemorySupersedeCommandParseResult(
        command=MemorySupersedeCommand(
            old_memory_id=str(args.old).strip(),
            candidate_id=str(args.candidate).strip(),
            note=confirmation_note,
        ),
        memory_os_path=memory_os_path,
    )


def _render_memory_supersede_command_error(error: str) -> str:
    return "\n".join(
        [
            "Memory supersede command error.",
            "",
            f"Error: {error}",
            'Required form: memory supersede --old <memory_id> --candidate <candidate_id> --note "<owner note>"',
            'Alternative: --reason "<owner reason>" instead of --note',
            f"Required: {MEMORY_OS_PATH_FLAG} <explicit_owner_path>",
            "No action was executed.",
        ]
    )


def _validate_supersede_candidate(
    store: MemoryObservationStore,
    candidate_id: str,
) -> tuple[TeachingCandidate | None, str | None]:
    candidate = store.get_candidate(candidate_id)
    if candidate is None:
        return None, f"candidate_not_found:{candidate_id}"
    if candidate.status == "rejected":
        return None, f"candidate_rejected:{candidate_id}"
    if candidate.status == "accepted":
        return None, f"candidate_already_confirmed:{candidate_id}"
    if candidate.status not in {"pending", "needs_clarification"}:
        return None, f"candidate_not_supersede_eligible:{candidate_id}"
    if teaching_candidate_is_active_memory(candidate):
        return None, f"candidate_is_not_active_memory:{candidate_id}"
    return candidate, None


def _validate_supersede_target_marker(
    candidate: TeachingCandidate,
    old_memory_id: str,
) -> str | None:
    linked_target = correction_target_memory_id_from_candidate(candidate)
    if linked_target is None:
        return None
    if linked_target != old_memory_id:
        return f"correction_target_memory_mismatch:{linked_target}!={old_memory_id}"
    return None


def _render_memory_supersede_command_success(
    *,
    old_memory: MemoryRecord,
    new_memory: MemoryRecord,
    candidate_id: str,
) -> str:
    source_candidate_id, source_observation_id = _recall_lineage_fields(new_memory)
    lines = [
        "Memory superseded.",
        "",
        f"old_memory_id: {old_memory.memory_id}",
        f"old_lifecycle_state: {old_memory.lifecycle_state.value}",
        f"old_superseded_by_memory_id: {old_memory.superseded_by_memory_id or 'none'}",
        f"new_memory_id: {new_memory.memory_id}",
        f"new_lifecycle_state: {new_memory.lifecycle_state.value}",
        f"new_supersedes_memory_id: {new_memory.supersedes_memory_id or 'none'}",
        f"candidate_id: {candidate_id}",
        f"new_content_summary: {new_memory.content_summary}",
        f"new_use_policy: {new_memory.use_policy.value}",
        f"provenance_source_type: {new_memory.provenance.source_type.value}",
    ]
    if source_candidate_id is not None:
        lines.append(f"source_candidate_id: {source_candidate_id}")
    if source_observation_id is not None:
        lines.append(f"source_observation_id: {source_observation_id}")
    lines.extend(
        [
            "Old memory deleted: no",
            "Old memory active recall: no",
            "New memory confirmed: yes",
            "Lineage preserved: yes",
            "raw_content: not exposed",
        ]
    )
    _append_copy_id_next_step(
        lines,
        copy_label="MEMORY_ID",
        copy_value=new_memory.memory_id,
        next_step=f"memory recall {MEMORY_OS_PATH_FLAG} <path> --id {new_memory.memory_id}",
    )
    return "\n".join(lines)


def execute_memory_supersede_command(
    raw_goal: str,
    *,
    observation_store: MemoryObservationStore | None = None,
    observation_jsonl_path: str | Path | None = None,
    memory_os_path: str | Path | None = None,
    confirmation_service: MemoryConfirmationService | None = None,
    input_channel: str = "v4_cli",
    supersede_argv: list[str] | None = None,
    lenient_load: bool = False,
) -> str:
    _ = input_channel
    parsed = (
        parse_memory_supersede_argv(supersede_argv)
        if supersede_argv is not None
        else parse_memory_supersede_command(raw_goal)
    )
    if parsed is None:
        raise MemoryCommandError("not_a_memory_supersede_command")
    if parsed.error is not None:
        return _render_memory_supersede_command_error(parsed.error)
    assert parsed.command is not None

    if parsed.memory_os_path is None and memory_os_path is None:
        return _render_memory_supersede_command_error("missing_required_flag:--memory-os-path")

    resolved_path = _coalesce_memory_os_path(
        memory_os_path=memory_os_path or parsed.memory_os_path,
        observation_jsonl_path=observation_jsonl_path,
    )
    if resolved_path is None:
        return _render_memory_supersede_command_error("missing_required_flag:--memory-os-path")

    store = _resolve_observation_store(
        observation_store,
        observation_jsonl_path=resolved_path,
        memory_os_path=memory_os_path or parsed.memory_os_path,
        lenient_load=True if (lenient_load or parsed.memory_os_path or memory_os_path) else lenient_load,
    )
    service = _resolve_confirmation_service(
        confirmation_service,
        observation_store=store,
        memory_os_path=resolved_path,
        lenient_load=True if (lenient_load or parsed.memory_os_path or memory_os_path) else lenient_load,
    )

    old_memory, old_error = _validate_correction_target_memory(
        service,
        parsed.command.old_memory_id,
    )
    if old_error is not None:
        return _render_memory_supersede_command_error(old_error)

    candidate, candidate_error = _validate_supersede_candidate(
        store,
        parsed.command.candidate_id,
    )
    if candidate_error is not None:
        return _render_memory_supersede_command_error(candidate_error)
    assert candidate is not None

    marker_error = _validate_supersede_target_marker(candidate, parsed.command.old_memory_id)
    if marker_error is not None:
        return _render_memory_supersede_command_error(marker_error)

    try:
        new_memory = service.supersede_memory(
            parsed.command.old_memory_id,
            parsed.command.candidate_id,
            confirmed_by="owner",
            confirmation_note=parsed.command.note,
        )
    except ValueError as exc:
        return _render_memory_supersede_command_error(str(exc))

    old_memory_after = service.get_memory(parsed.command.old_memory_id)
    if old_memory_after is None:
        return _render_memory_supersede_command_error(
            f"memory_not_found:{parsed.command.old_memory_id}"
        )

    rendered = _render_memory_supersede_command_success(
        old_memory=old_memory_after,
        new_memory=new_memory,
        candidate_id=parsed.command.candidate_id,
    )
    _maybe_persist_memory_os(
        resolved_path,
        observation_store=store,
        confirmation_service=service,
    )
    return rendered


def is_memory_inspect_command(raw_goal: str) -> bool:
    normalized = " ".join(str(raw_goal or "").strip().lower().split())
    return normalized.startswith(MEMORY_INSPECT_COMMAND_PREFIX)


def is_memory_candidates_command(raw_goal: str) -> bool:
    normalized = " ".join(str(raw_goal or "").strip().lower().split())
    return normalized.startswith(MEMORY_CANDIDATES_COMMAND_PREFIX)


def is_memory_audit_command(raw_goal: str) -> bool:
    normalized = " ".join(str(raw_goal or "").strip().lower().split())
    return normalized.startswith(MEMORY_AUDIT_COMMAND_PREFIX)


def is_memory_export_command(raw_goal: str) -> bool:
    normalized = " ".join(str(raw_goal or "").strip().lower().split())
    return normalized.startswith(MEMORY_EXPORT_COMMAND_PREFIX)


def is_memory_archive_command(raw_goal: str) -> bool:
    normalized = " ".join(str(raw_goal or "").strip().lower().split())
    return normalized.startswith(MEMORY_ARCHIVE_COMMAND_PREFIX)


def _parse_memory_management_path(tokens: list[str], subcommand: str) -> str | None:
    if len(tokens) < 2 or tokens[0].lower() != "memory" or tokens[1].lower() != subcommand:
        return None
    parser = argparse.ArgumentParser(prog=f"memory {subcommand}", add_help=False)
    parser.add_argument("--memory-os-path")
    try:
        args = parser.parse_args(tokens[2:])
    except SystemExit:
        return None
    memory_os_path = str(args.memory_os_path).strip() if args.memory_os_path else None
    if memory_os_path == "":
        return None
    return memory_os_path


def parse_memory_inspect_argv(argv: list[str]) -> MemoryInspectCommandParseResult | None:
    if len(argv) < 2 or argv[0].lower() != "memory" or argv[1].lower() != "inspect":
        return None
    parser = argparse.ArgumentParser(prog="memory inspect", add_help=False)
    parser.add_argument("--memory-os-path")
    parser.add_argument("--id")
    try:
        args = parser.parse_args(argv[2:])
    except SystemExit:
        return MemoryInspectCommandParseResult(error="invalid_memory_inspect_command")
    memory_os_path = str(args.memory_os_path).strip() if args.memory_os_path else None
    if memory_os_path == "":
        memory_os_path = None
    if memory_os_path is None:
        return MemoryInspectCommandParseResult(
            error="missing_required_flag:--memory-os-path",
            memory_os_path=None,
        )
    if not args.id or not str(args.id).strip():
        return MemoryInspectCommandParseResult(
            error="missing_required_flag:--id",
            memory_os_path=memory_os_path,
        )
    return MemoryInspectCommandParseResult(
        command=MemoryInspectCommand(memory_id=str(args.id).strip()),
        memory_os_path=memory_os_path,
    )


def parse_memory_candidates_argv(argv: list[str]) -> MemoryCandidatesCommandParseResult | None:
    if len(argv) < 2 or argv[0].lower() != "memory" or argv[1].lower() != "candidates":
        return None
    parser = argparse.ArgumentParser(prog="memory candidates", add_help=False)
    parser.add_argument("--memory-os-path")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--id")
    try:
        args = parser.parse_args(argv[2:])
    except SystemExit:
        return MemoryCandidatesCommandParseResult(error="invalid_memory_candidates_command")
    memory_os_path = str(args.memory_os_path).strip() if args.memory_os_path else None
    if memory_os_path == "":
        memory_os_path = None
    if memory_os_path is None:
        return MemoryCandidatesCommandParseResult(
            error="missing_required_flag:--memory-os-path",
            memory_os_path=None,
        )
    candidate_id = str(args.id).strip() if args.id else None
    if candidate_id == "":
        candidate_id = None
    if args.list and candidate_id is not None:
        return MemoryCandidatesCommandParseResult(
            error="conflicting_candidates_flags:--list and --id",
            memory_os_path=memory_os_path,
        )
    if not args.list and candidate_id is None:
        return MemoryCandidatesCommandParseResult(
            error="missing_candidates_action:specify --list or --id",
            memory_os_path=memory_os_path,
        )
    return MemoryCandidatesCommandParseResult(
        command=MemoryCandidatesCommand(list_all=bool(args.list), candidate_id=candidate_id),
        memory_os_path=memory_os_path,
    )


def parse_memory_audit_argv(argv: list[str]) -> MemoryAuditCommandParseResult | None:
    if len(argv) < 2 or argv[0].lower() != "memory" or argv[1].lower() != "audit":
        return None
    parser = argparse.ArgumentParser(prog="memory audit", add_help=False)
    parser.add_argument("--memory-os-path")
    try:
        args = parser.parse_args(argv[2:])
    except SystemExit:
        return MemoryAuditCommandParseResult(error="invalid_memory_audit_command")
    memory_os_path = str(args.memory_os_path).strip() if args.memory_os_path else None
    if memory_os_path == "":
        memory_os_path = None
    if memory_os_path is None:
        return MemoryAuditCommandParseResult(
            error="missing_required_flag:--memory-os-path",
            memory_os_path=None,
        )
    return MemoryAuditCommandParseResult(memory_os_path=memory_os_path)


def parse_memory_export_argv(argv: list[str]) -> MemoryExportCommandParseResult | None:
    if len(argv) < 2 or argv[0].lower() != "memory" or argv[1].lower() != "export":
        return None
    parser = argparse.ArgumentParser(prog="memory export", add_help=False)
    parser.add_argument("--memory-os-path")
    parser.add_argument("--output-path")
    try:
        args = parser.parse_args(argv[2:])
    except SystemExit:
        return MemoryExportCommandParseResult(error="invalid_memory_export_command")
    memory_os_path = str(args.memory_os_path).strip() if args.memory_os_path else None
    if memory_os_path == "":
        memory_os_path = None
    if memory_os_path is None:
        return MemoryExportCommandParseResult(
            error="missing_required_flag:--memory-os-path",
            memory_os_path=None,
        )
    output_path = str(args.output_path).strip() if args.output_path else None
    if output_path == "":
        output_path = None
    if output_path is None:
        return MemoryExportCommandParseResult(
            error="missing_required_flag:--output-path",
            memory_os_path=memory_os_path,
        )
    return MemoryExportCommandParseResult(
        command=MemoryExportCommand(output_path=output_path),
        memory_os_path=memory_os_path,
    )


def parse_memory_archive_argv(argv: list[str]) -> MemoryArchiveCommandParseResult | None:
    if len(argv) < 2 or argv[0].lower() != "memory" or argv[1].lower() != "archive":
        return None
    parser = argparse.ArgumentParser(prog="memory archive", add_help=False)
    parser.add_argument("--memory-os-path")
    parser.add_argument("--id")
    parser.add_argument("--reason")
    try:
        args = parser.parse_args(argv[2:])
    except SystemExit:
        return MemoryArchiveCommandParseResult(error="invalid_memory_archive_command")
    memory_os_path = str(args.memory_os_path).strip() if args.memory_os_path else None
    if memory_os_path == "":
        memory_os_path = None
    if memory_os_path is None:
        return MemoryArchiveCommandParseResult(
            error="missing_required_flag:--memory-os-path",
            memory_os_path=None,
        )
    if not args.id or not str(args.id).strip():
        return MemoryArchiveCommandParseResult(
            error="missing_required_flag:--id",
            memory_os_path=memory_os_path,
        )
    reason = str(args.reason).strip() if args.reason else None
    if reason == "":
        reason = None
    if reason is None:
        return MemoryArchiveCommandParseResult(
            error="missing_required_flag:--reason",
            memory_os_path=memory_os_path,
        )
    return MemoryArchiveCommandParseResult(
        command=MemoryArchiveCommand(
            memory_id=str(args.id).strip(),
            reason=reason,
        ),
        memory_os_path=memory_os_path,
    )


def _render_memory_management_error(command_name: str, error: str, *, help_lines: list[str]) -> str:
    lines = [f"Memory {command_name} command error.", "", f"Error: {error}"]
    lines.extend(help_lines)
    lines.append("No action was executed.")
    return "\n".join(lines)


def render_memory_inspect_result(result: MemoryInspectResult) -> str:
    lines = [
        "Memory inspect.",
        "",
        f"record_kind: {result.record_kind}",
        f"record_id: {result.record_id}",
        f"lifecycle_state: {result.lifecycle_state}",
    ]
    if result.memory_type is not None:
        lines.append(f"memory_type: {result.memory_type}")
    if result.use_policy is not None:
        lines.append(f"use_policy: {result.use_policy}")
    if result.confidence is not None:
        lines.append(f"confidence: {result.confidence}")
    lines.extend(
        [
            f"content_summary: {result.content_summary}",
            f"provenance_source_type: {result.provenance_source_type}",
            f"provenance_created_by: {result.provenance_created_by}",
        ]
    )
    if result.source_candidate_id is not None:
        lines.append(f"source_candidate_id: {result.source_candidate_id}")
    if result.source_observation_id is not None:
        lines.append(f"source_observation_id: {result.source_observation_id}")
    if result.supersedes_memory_id is not None:
        lines.append(f"supersedes_memory_id: {result.supersedes_memory_id}")
    if result.superseded_by_memory_id is not None:
        lines.append(f"superseded_by_memory_id: {result.superseded_by_memory_id}")
    lines.extend(
        [
            "raw_content: not exposed",
            "Inspect only. No memory answer behavior.",
        ]
    )
    return "\n".join(lines)


def render_memory_candidates_list(items: list[CandidateListItem]) -> str:
    lines = ["Teaching candidates list.", ""]
    if not items:
        lines.extend(["count: 0", "No teaching candidates found.", "Pending only; not confirmed truth."])
        return "\n".join(lines)
    lines.append(f"count: {len(items)}")
    for index, item in enumerate(items, start=1):
        lines.extend(
            [
                "",
                f"[{index}]",
                f"candidate_id: {item.candidate_id}",
                f"status: {item.status}",
                f"proposed_memory_type: {item.proposed_memory_type}",
                f"proposed_use_policy: {item.proposed_use_policy}",
                f"proposed_content_summary: {item.proposed_content_summary}",
                f"confidence: {item.confidence}",
                f"confirmed_truth: {str(item.is_confirmed_truth).lower()}",
            ]
        )
        if item.correction_target_memory_id is not None:
            lines.append(f"correction_target_memory_id: {item.correction_target_memory_id}")
    lines.extend(["", "Pending only; not confirmed truth.", "owner_statement: not exposed"])
    return "\n".join(lines)


def render_memory_candidate_inspect(result: CandidateInspectResult) -> str:
    lines = [
        "Teaching candidate inspect.",
        "",
        f"record_kind: {result.record_kind}",
        f"record_id: {result.record_id}",
        f"status: {result.status}",
        f"proposed_memory_type: {result.proposed_memory_type}",
        f"proposed_use_policy: {result.proposed_use_policy}",
        f"proposed_content_summary: {result.proposed_content_summary}",
        f"confidence: {result.confidence}",
        f"provenance_source_type: {result.provenance_source_type}",
        f"confirmed_truth: {str(result.is_confirmed_truth).lower()}",
    ]
    if result.source_observation_id is not None:
        lines.append(f"source_observation_id: {result.source_observation_id}")
    if result.correction_target_memory_id is not None:
        lines.append(f"correction_target_memory_id: {result.correction_target_memory_id}")
    lines.extend(["owner_statement: not exposed", "Pending only; not confirmed truth."])
    return "\n".join(lines)


def render_memory_audit_summary(summary: MemoryAuditSummary) -> str:
    lines = [
        "Memory audit.",
        "",
        f"total_observations: {summary.total_observations}",
        f"total_candidates: {summary.total_candidates}",
        f"pending_candidates: {summary.pending_candidates}",
        f"rejected_candidates: {summary.rejected_candidates}",
        f"total_memories: {summary.total_memories}",
        f"confirmed_memories: {summary.confirmed_memories}",
        f"superseded_memories: {summary.superseded_memories}",
        f"archived_memories: {summary.archived_memories}",
        f"rejected_memories: {summary.rejected_memories}",
        f"active_recallable_memories: {summary.active_recallable_memories}",
    ]
    if summary.warnings:
        lines.append(f"warnings: {', '.join(summary.warnings)}")
    lines.append("Audit only. No memory answer behavior.")
    return "\n".join(lines)


def render_memory_export_success(output_path: Path) -> str:
    return "\n".join(
        [
            "Memory export complete.",
            "",
            f"output_path: {output_path}",
            "raw_content: not exposed",
            "Export only. Explicit output path required.",
        ]
    )


def render_memory_archive_success(memory: MemoryRecord, reason: str) -> str:
    return "\n".join(
        [
            "Memory archived.",
            "",
            f"memory_id: {memory.memory_id}",
            f"lifecycle_state: {memory.lifecycle_state.value}",
            f"use_policy: {memory.use_policy.value}",
            f"archive_reason: {reason}",
            "Memory deleted: no",
            "Active recall: no",
            "raw_content: not exposed",
        ]
    )


def _resolve_memory_management_service(
    *,
    observation_store: MemoryObservationStore | None,
    memory_os_path: str | Path | None,
    confirmation_service: MemoryConfirmationService | None,
    lenient_load: bool = True,
) -> tuple[Path, MemoryObservationStore, MemoryConfirmationService, MemoryManagementService]:
    if memory_os_path is None:
        raise MemoryCommandError("missing_required_flag:--memory-os-path")
    resolved_path = Path(memory_os_path)
    store = _resolve_observation_store(
        observation_store,
        observation_jsonl_path=resolved_path,
        memory_os_path=resolved_path,
        lenient_load=lenient_load,
    )
    service = _resolve_confirmation_service(
        confirmation_service,
        observation_store=store,
        memory_os_path=resolved_path,
        lenient_load=lenient_load,
    )
    management = MemoryManagementService(store, service)
    return resolved_path, store, service, management


def execute_memory_inspect_command(
    raw_goal: str,
    *,
    observation_store: MemoryObservationStore | None = None,
    memory_os_path: str | Path | None = None,
    confirmation_service: MemoryConfirmationService | None = None,
    inspect_argv: list[str] | None = None,
) -> str:
    parsed = (
        parse_memory_inspect_argv(inspect_argv)
        if inspect_argv is not None
        else None
    )
    if parsed is None:
        raise MemoryCommandError("not_a_memory_inspect_command")
    if parsed.error is not None:
        return _render_memory_management_error(
            "inspect",
            parsed.error,
            help_lines=[
                f"Required: {MEMORY_OS_PATH_FLAG} <explicit_owner_path> --id <memory_id>",
                "Read-only inspect only.",
            ],
        )
    assert parsed.command is not None
    try:
        _resolved_path, _store, _service, management = _resolve_memory_management_service(
            observation_store=observation_store,
            memory_os_path=memory_os_path or parsed.memory_os_path,
            confirmation_service=confirmation_service,
        )
        result = management.inspect_memory(parsed.command.memory_id)
    except ValueError as exc:
        return _render_memory_management_error(
            "inspect",
            str(exc),
            help_lines=[
                f"Required: {MEMORY_OS_PATH_FLAG} <explicit_owner_path> --id <memory_id>",
                "Read-only inspect only.",
            ],
        )
    return render_memory_inspect_result(result)


def execute_memory_candidates_command(
    raw_goal: str,
    *,
    observation_store: MemoryObservationStore | None = None,
    memory_os_path: str | Path | None = None,
    confirmation_service: MemoryConfirmationService | None = None,
    candidates_argv: list[str] | None = None,
) -> str:
    parsed = (
        parse_memory_candidates_argv(candidates_argv)
        if candidates_argv is not None
        else None
    )
    if parsed is None:
        raise MemoryCommandError("not_a_memory_candidates_command")
    if parsed.error is not None:
        return _render_memory_management_error(
            "candidates",
            parsed.error,
            help_lines=[
                f"Required: {MEMORY_OS_PATH_FLAG} <explicit_owner_path> --list",
                f"Optional: {MEMORY_OS_PATH_FLAG} <path> --id <candidate_id>",
                "Read-only candidate listing only.",
            ],
        )
    assert parsed.command is not None
    try:
        _resolved_path, _store, _service, management = _resolve_memory_management_service(
            observation_store=observation_store,
            memory_os_path=memory_os_path or parsed.memory_os_path,
            confirmation_service=confirmation_service,
        )
        if parsed.command.candidate_id is not None:
            return render_memory_candidate_inspect(
                management.inspect_candidate(parsed.command.candidate_id)
            )
        return render_memory_candidates_list(management.list_candidates())
    except ValueError as exc:
        return _render_memory_management_error(
            "candidates",
            str(exc),
            help_lines=[
                f"Required: {MEMORY_OS_PATH_FLAG} <explicit_owner_path> --list",
                "Read-only candidate listing only.",
            ],
        )


def execute_memory_audit_command(
    raw_goal: str,
    *,
    observation_store: MemoryObservationStore | None = None,
    memory_os_path: str | Path | None = None,
    confirmation_service: MemoryConfirmationService | None = None,
    audit_argv: list[str] | None = None,
) -> str:
    parsed = (
        parse_memory_audit_argv(audit_argv)
        if audit_argv is not None
        else None
    )
    if parsed is None:
        raise MemoryCommandError("not_a_memory_audit_command")
    if parsed.error is not None:
        return _render_memory_management_error(
            "audit",
            parsed.error,
            help_lines=[
                f"Required: {MEMORY_OS_PATH_FLAG} <explicit_owner_path>",
                "Read-only audit only.",
            ],
        )
    _resolved_path, _store, _service, management = _resolve_memory_management_service(
        observation_store=observation_store,
        memory_os_path=memory_os_path or parsed.memory_os_path,
        confirmation_service=confirmation_service,
    )
    return render_memory_audit_summary(management.audit())


def execute_memory_export_command(
    raw_goal: str,
    *,
    observation_store: MemoryObservationStore | None = None,
    memory_os_path: str | Path | None = None,
    confirmation_service: MemoryConfirmationService | None = None,
    export_argv: list[str] | None = None,
) -> str:
    parsed = (
        parse_memory_export_argv(export_argv)
        if export_argv is not None
        else None
    )
    if parsed is None:
        raise MemoryCommandError("not_a_memory_export_command")
    if parsed.error is not None:
        return _render_memory_management_error(
            "export",
            parsed.error,
            help_lines=[
                f"Required: {MEMORY_OS_PATH_FLAG} <explicit_owner_path> {EXPORT_OUTPUT_PATH_FLAG} <explicit_export_path>",
                "Explicit export path required.",
            ],
        )
    assert parsed.command is not None
    _resolved_path, store, service, management = _resolve_memory_management_service(
        observation_store=observation_store,
        memory_os_path=memory_os_path or parsed.memory_os_path,
        confirmation_service=confirmation_service,
    )
    output_path = management.export_snapshot(parsed.command.output_path)
    return render_memory_export_success(output_path)


def execute_memory_archive_command(
    raw_goal: str,
    *,
    observation_store: MemoryObservationStore | None = None,
    memory_os_path: str | Path | None = None,
    confirmation_service: MemoryConfirmationService | None = None,
    archive_argv: list[str] | None = None,
) -> str:
    parsed = (
        parse_memory_archive_argv(archive_argv)
        if archive_argv is not None
        else None
    )
    if parsed is None:
        raise MemoryCommandError("not_a_memory_archive_command")
    if parsed.error is not None:
        return _render_memory_management_error(
            "archive",
            parsed.error,
            help_lines=[
                f"Required: {MEMORY_OS_PATH_FLAG} <explicit_owner_path> --id <memory_id> --reason \"<owner archive reason>\"",
                "Archive marks memory inactive; does not delete.",
            ],
        )
    assert parsed.command is not None
    try:
        resolved_path, store, service, management = _resolve_memory_management_service(
            observation_store=observation_store,
            memory_os_path=memory_os_path or parsed.memory_os_path,
            confirmation_service=confirmation_service,
        )
        archived = management.archive_memory(
            parsed.command.memory_id,
            parsed.command.reason,
        )
    except ValueError as exc:
        return _render_memory_management_error(
            "archive",
            str(exc),
            help_lines=[
                f"Required: {MEMORY_OS_PATH_FLAG} <explicit_owner_path> --id <memory_id> --reason \"<owner archive reason>\"",
                "Archive marks memory inactive; does not delete.",
            ],
        )
    _maybe_persist_memory_os(
        resolved_path,
        observation_store=store,
        confirmation_service=service,
    )
    return render_memory_archive_success(archived, parsed.command.reason)


def is_working_memory_command(raw_goal: str) -> bool:
    normalized = " ".join(str(raw_goal or "").strip().lower().split())
    return normalized.startswith(WORKING_MEMORY_COMMAND_PREFIX)


def _resolve_working_memory_service(
    service: WorkingMemoryService | None = None,
) -> WorkingMemoryService:
    global _PIPELINE_WORKING_MEMORY_SERVICE
    if service is not None:
        return service
    if _PIPELINE_WORKING_MEMORY_SERVICE is None:
        _PIPELINE_WORKING_MEMORY_SERVICE = WorkingMemoryService(session_id="v4_cli_session")
    return _PIPELINE_WORKING_MEMORY_SERVICE


def configure_pipeline_working_memory_service(
    service: WorkingMemoryService | None = None,
) -> WorkingMemoryService:
    global _PIPELINE_WORKING_MEMORY_SERVICE
    _PIPELINE_WORKING_MEMORY_SERVICE = service or WorkingMemoryService(session_id="v4_cli_session")
    return _PIPELINE_WORKING_MEMORY_SERVICE


def get_pipeline_working_memory_service() -> WorkingMemoryService | None:
    return _PIPELINE_WORKING_MEMORY_SERVICE


def reset_pipeline_working_memory_service() -> None:
    global _PIPELINE_WORKING_MEMORY_SERVICE
    _PIPELINE_WORKING_MEMORY_SERVICE = None


def _working_memory_session_warning_lines() -> list[str]:
    return [
        "Working memory warning:",
        "- temporary / same-process session-only",
        "- not saved to Memory OS JSONL",
        "- not a MemoryRecord",
        "- not permanent owner memory",
        "- another CLI process will not see items set here",
    ]


def _render_working_memory_command_error(error: str) -> str:
    return "\n".join(
        [
            "Working memory command error.",
            "",
            f"Error: {error}",
            'Required forms: working memory set --key <key> --value "<summary>"',
            "                 working memory get --key <key>",
            "                 working memory list",
            "                 working memory clear --key <key>",
            "                 working memory clear --all",
            "Optional: --turns <N> on set (session turn TTL)",
            "",
            *_working_memory_session_warning_lines(),
            "No action was executed.",
        ]
    )


def _render_working_memory_item(item: WorkingMemoryItem) -> list[str]:
    return [
        f"item_id: {item.item_id}",
        f"key: {item.key}",
        f"value_summary: {item.value_summary}",
        f"source: {item.source}",
        f"scope: {item.scope}",
        f"confidence: {item.confidence}",
        f"tags: {', '.join(item.tags)}",
        f"context_label: {CONTEXT_LABEL}",
    ]


def execute_working_memory_command(
    raw_goal: str,
    *,
    working_memory_service: WorkingMemoryService | None = None,
    working_argv: list[str] | None = None,
) -> str:
    tokens = (
        working_argv
        if working_argv is not None
        else shlex.split(raw_goal.strip())
    )
    if len(tokens) < 3 or tokens[0].lower() != "working" or tokens[1].lower() != "memory":
        raise WorkingMemoryCommandError("not_a_working_memory_command")

    subcommand = tokens[2].lower()
    service = _resolve_working_memory_service(working_memory_service)

    if subcommand == "set":
        parser = argparse.ArgumentParser(prog="working memory set", add_help=False)
        parser.add_argument("--key")
        parser.add_argument("--value")
        parser.add_argument("--turns", type=int)
        try:
            args = parser.parse_args(tokens[3:])
        except SystemExit:
            return _render_working_memory_command_error("invalid_working_memory_set_command")
        if not args.key or not str(args.key).strip():
            return _render_working_memory_command_error("missing_required_flag:--key")
        if not args.value or not str(args.value).strip():
            return _render_working_memory_command_error("missing_required_flag:--value")
        try:
            item = service.put(
                str(args.key).strip(),
                str(args.value).strip(),
                expires_after_turns=args.turns,
            )
        except ValueError as exc:
            return _render_working_memory_command_error(str(exc))
        lines = ["Working memory item stored.", "", "temporary/session-only: yes"]
        lines.extend(_render_working_memory_item(item))
        lines.extend(
            [
                "Persisted: no",
                "Confirmed long-term memory: no",
                "",
                *_working_memory_session_warning_lines(),
            ]
        )
        return "\n".join(lines)

    if subcommand == "get":
        parser = argparse.ArgumentParser(prog="working memory get", add_help=False)
        parser.add_argument("--key")
        try:
            args = parser.parse_args(tokens[3:])
        except SystemExit:
            return _render_working_memory_command_error("invalid_working_memory_get_command")
        if not args.key or not str(args.key).strip():
            return _render_working_memory_command_error("missing_required_flag:--key")
        item = service.get(str(args.key).strip())
        if item is None:
            return _render_working_memory_command_error(
                f"working_memory_item_not_found:{args.key}"
            )
        lines = ["Working memory item.", "", "temporary/session-only: yes"]
        lines.extend(_render_working_memory_item(item))
        lines.extend(["", *_working_memory_session_warning_lines()])
        return "\n".join(lines)

    if subcommand == "list":
        if len(tokens) > 3:
            return _render_working_memory_command_error("invalid_working_memory_list_command")
        snapshot = service.snapshot()
        lines = [
            "Working memory list.",
            "",
            f"session_id: {snapshot.session_id}",
            f"count: {snapshot.item_count}",
            f"context_label: {snapshot.context_label}",
            "temporary/session-only: yes",
        ]
        for index, item in enumerate(snapshot.active_items, start=1):
            lines.extend(["", f"[{index}]"])
            lines.extend(_render_working_memory_item(item))
        if snapshot.item_count == 0:
            lines.extend(["", "No active working memory items."])
        lines.extend(
            [
                "",
                "Persisted: no",
                "Confirmed long-term memory: no",
                "",
                *_working_memory_session_warning_lines(),
            ]
        )
        return "\n".join(lines)

    if subcommand == "clear":
        parser = argparse.ArgumentParser(prog="working memory clear", add_help=False)
        parser.add_argument("--key")
        parser.add_argument("--all", action="store_true")
        try:
            args = parser.parse_args(tokens[3:])
        except SystemExit:
            return _render_working_memory_command_error("invalid_working_memory_clear_command")
        if args.all and args.key:
            return _render_working_memory_command_error("conflicting_clear_flags:--all and --key")
        if not args.all and (not args.key or not str(args.key).strip()):
            return _render_working_memory_command_error("missing_clear_target:--key or --all")
        if args.all:
            cleared = service.clear_all()
            return "\n".join(
                [
                    "Working memory cleared.",
                    "",
                    f"items_cleared: {cleared}",
                    "temporary/session-only: yes",
                    "Persisted: no",
                ]
            )
        cleared = service.clear(str(args.key).strip())
        if not cleared:
            return _render_working_memory_command_error(
                f"working_memory_item_not_found:{args.key}"
            )
        return "\n".join(
            [
                "Working memory item cleared.",
                "",
                f"key: {args.key}",
                "temporary/session-only: yes",
                "Persisted: no",
            ]
        )

    return _render_working_memory_command_error(f"invalid_working_memory_subcommand:{subcommand}")


def _load_confirmed_memories_for_normal_query(
    memory_os_path: str | Path,
) -> list[MemoryRecord]:
    resolved = Path(memory_os_path)
    store = _resolve_observation_store(
        None,
        observation_jsonl_path=resolved,
        memory_os_path=resolved,
        lenient_load=True,
    )
    service = _resolve_confirmation_service(
        None,
        observation_store=store,
        memory_os_path=resolved,
        lenient_load=True,
    )
    memories: list[MemoryRecord] = []
    for record in service.list_memories(lifecycle_state=MemoryLifecycleState.confirmed):
        indexable, _reason = memory_is_indexable(record)
        if indexable:
            memories.append(record)
    return memories


def _try_render_normal_query_memory_recall(
    goal: str,
    result: V4RuntimeBridgeResult,
    *,
    memory_os_path: str | Path | None,
) -> str | None:
    if memory_os_path is None:
        return None
    goal_type = str(result.goal_intake_summary.get("goal_type") or "")
    if goal_type in VERIFIED_ROUTE_GOAL_TYPES_FOR_MEMORY_RECALL:
        return None
    memories = _load_confirmed_memories_for_normal_query(memory_os_path)
    context = build_normal_query_memory_recall_context(
        goal,
        confirmed_memories=memories,
    )
    if context is None:
        return None
    return render_normal_query_memory_recall(context)


def configure_pipeline_memory_confirmation_service(
    service: MemoryConfirmationService | None = None,
    *,
    observation_store: MemoryObservationStore | None = None,
) -> MemoryConfirmationService:
    """Configure the session-scoped confirmation service (tests/shell injection)."""
    global _PIPELINE_CONFIRMATION_SERVICE
    store = observation_store or _resolve_observation_store(
        None,
        observation_jsonl_path=None,
        memory_os_path=None,
    )
    _PIPELINE_CONFIRMATION_SERVICE = service or MemoryConfirmationService(observation_store=store)
    return _PIPELINE_CONFIRMATION_SERVICE


def get_pipeline_memory_confirmation_service() -> MemoryConfirmationService | None:
    return _PIPELINE_CONFIRMATION_SERVICE


def _resolve_confirmation_service(
    confirmation_service: MemoryConfirmationService | None,
    *,
    observation_store: MemoryObservationStore | None,
    memory_os_path: str | Path | None = None,
    lenient_load: bool = False,
) -> MemoryConfirmationService:
    if confirmation_service is not None:
        return confirmation_service
    global _PIPELINE_CONFIRMATION_SERVICE
    store = _resolve_observation_store(
        observation_store,
        observation_jsonl_path=_PIPELINE_MEMORY_OS_PATH,
        memory_os_path=memory_os_path,
        lenient_load=lenient_load,
    )
    if (
        _PIPELINE_CONFIRMATION_SERVICE is not None
        and _PIPELINE_CONFIRMATION_SERVICE.observation_store is store
    ):
        return _PIPELINE_CONFIRMATION_SERVICE
    resolved_path = _PIPELINE_MEMORY_OS_PATH
    _PIPELINE_CONFIRMATION_SERVICE = MemoryConfirmationService(
        observation_store=store,
        jsonl_path=resolved_path,
    )
    if resolved_path is not None:
        _load_memory_os_jsonl(
            resolved_path,
            observation_store=store,
            confirmation_service=_PIPELINE_CONFIRMATION_SERVICE,
            lenient=lenient_load,
        )
    return _PIPELINE_CONFIRMATION_SERVICE


def configure_pipeline_observation_store(
    store: MemoryObservationStore | None = None,
    *,
    jsonl_path: str | Path | None = None,
) -> MemoryObservationStore:
    """Configure the session-scoped pipeline observation store (tests/shell injection)."""
    global _PIPELINE_OBSERVATION_STORE, _PIPELINE_OBSERVATION_JSONL_PATH, _PIPELINE_MEMORY_OS_PATH, _PIPELINE_CONFIRMATION_SERVICE
    resolved = store or MemoryObservationStore(jsonl_path=jsonl_path)
    _PIPELINE_OBSERVATION_STORE = resolved
    _PIPELINE_OBSERVATION_JSONL_PATH = jsonl_path
    _PIPELINE_MEMORY_OS_PATH = Path(jsonl_path) if jsonl_path is not None else None
    _PIPELINE_CONFIRMATION_SERVICE = None
    return resolved


def reset_pipeline_observation_store() -> None:
    global _PIPELINE_OBSERVATION_STORE, _PIPELINE_OBSERVATION_JSONL_PATH, _PIPELINE_MEMORY_OS_PATH, _PIPELINE_CONFIRMATION_SERVICE
    _PIPELINE_OBSERVATION_STORE = None
    _PIPELINE_OBSERVATION_JSONL_PATH = None
    _PIPELINE_MEMORY_OS_PATH = None
    _PIPELINE_CONFIRMATION_SERVICE = None
    reset_pipeline_working_memory_service()


def get_pipeline_observation_store() -> MemoryObservationStore | None:
    return _PIPELINE_OBSERVATION_STORE


def _coalesce_memory_os_path(
    *,
    memory_os_path: str | Path | None,
    observation_jsonl_path: str | Path | None,
) -> Path | None:
    if memory_os_path is not None:
        return Path(memory_os_path)
    if observation_jsonl_path is not None:
        return Path(observation_jsonl_path)
    return None


def _flush_memory_os_jsonl(
    path: str | Path,
    *,
    observation_store: MemoryObservationStore,
    confirmation_service: MemoryConfirmationService,
) -> None:
    path_obj = Path(path)
    path_obj.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for record in observation_store._observations.values():
        lines.append(observation_store._serialize_record("observation", record))
    for candidate in observation_store._candidates.values():
        lines.append(observation_store._serialize_record("teaching_candidate", candidate))
    for memory in confirmation_service._memories.values():
        lines.append(confirmation_service._serialize_record("memory_record", memory))
    path_obj.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def _maybe_persist_memory_os(
    path: str | Path | None,
    *,
    observation_store: MemoryObservationStore,
    confirmation_service: MemoryConfirmationService,
) -> None:
    if path is None:
        return
    _flush_memory_os_jsonl(
        path,
        observation_store=observation_store,
        confirmation_service=confirmation_service,
    )


def _load_memory_os_jsonl(
    path: str | Path,
    *,
    observation_store: MemoryObservationStore,
    confirmation_service: MemoryConfirmationService,
    lenient: bool = False,
) -> None:
    path_obj = Path(path)
    observation_store.jsonl_path = path_obj
    confirmation_service.jsonl_path = path_obj
    if not path_obj.is_file():
        return
    if lenient:
        observation_store.load_lenient()
        confirmation_service.load_lenient()
        return
    observation_store.load()
    confirmation_service.load()


def _resolve_observation_store(
    observation_store: MemoryObservationStore | None,
    *,
    observation_jsonl_path: str | Path | None,
    memory_os_path: str | Path | None = None,
    lenient_load: bool = False,
) -> MemoryObservationStore:
    if observation_store is not None:
        return observation_store
    global _PIPELINE_OBSERVATION_STORE, _PIPELINE_OBSERVATION_JSONL_PATH, _PIPELINE_MEMORY_OS_PATH, _PIPELINE_CONFIRMATION_SERVICE
    resolved_path = _coalesce_memory_os_path(
        memory_os_path=memory_os_path,
        observation_jsonl_path=observation_jsonl_path,
    )
    if resolved_path is None and _PIPELINE_MEMORY_OS_PATH is not None:
        resolved_path = Path(_PIPELINE_MEMORY_OS_PATH)
    path_changed = (
        _PIPELINE_OBSERVATION_STORE is None
        or _PIPELINE_MEMORY_OS_PATH != resolved_path
    )
    if path_changed:
        _PIPELINE_OBSERVATION_STORE = MemoryObservationStore(jsonl_path=resolved_path)
        _PIPELINE_OBSERVATION_JSONL_PATH = resolved_path
        _PIPELINE_MEMORY_OS_PATH = resolved_path
        _PIPELINE_CONFIRMATION_SERVICE = None
        if resolved_path is not None:
            service = MemoryConfirmationService(
                observation_store=_PIPELINE_OBSERVATION_STORE,
                jsonl_path=resolved_path,
            )
            _load_memory_os_jsonl(
                resolved_path,
                observation_store=_PIPELINE_OBSERVATION_STORE,
                confirmation_service=service,
                lenient=lenient_load,
            )
            _PIPELINE_CONFIRMATION_SERVICE = service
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
    memory_os_path: str | Path | None = None,
    confirmation_service: MemoryConfirmationService | None = None,
) -> ObservationRecord:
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
    persist_path = _coalesce_memory_os_path(
        memory_os_path=memory_os_path,
        observation_jsonl_path=observation_jsonl_path or observation_store.jsonl_path,
    )
    if persist_path is not None:
        service = _resolve_confirmation_service(
            confirmation_service,
            observation_store=observation_store,
            memory_os_path=persist_path,
            lenient_load=True,
        )
        _flush_memory_os_jsonl(
            persist_path,
            observation_store=observation_store,
            confirmation_service=service,
        )
    elif observation_jsonl_path is not None or observation_store.jsonl_path is not None:
        observation_store.flush()
    return observation


def v4_cli_main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    if len(argv) >= 3 and argv[0].lower() == "working" and argv[1].lower() == "memory":
        working_argv, remaining = _split_memory_command_cli_argv(argv)
        output = execute_working_memory_command(
            " ".join(working_argv),
            working_argv=working_argv,
        )
        print(output)
        if output.startswith("Working memory command error."):
            return 1
        if remaining:
            print(
                "v4 command error: options are not supported with working memory commands",
                file=sys.stderr,
            )
            print("No action was executed.", file=sys.stderr)
            return 1
        return 0

    if len(argv) >= 1 and argv[0].lower() == "memory":
        if len(argv) >= 3 and argv[1].lower() == "project-os":
            from core.services.v4.project_memory_os_command_surface import (
                handle_project_memory_os_answer_command,
                handle_project_memory_os_candidate_details_command,
                handle_project_memory_os_candidates_command,
                handle_project_memory_os_demo_command,
                handle_project_memory_os_owner_report_command,
                handle_project_memory_os_retrieve_preview_command,
                handle_project_memory_os_review_command,
                handle_project_memory_os_status_command,
                render_project_memory_os_status_help,
            )

            if argv[2].lower() == "status":
                extra = argv[3:] if len(argv) > 3 else None
                result = handle_project_memory_os_status_command(args=extra)
                print(result.text)
                return 0 if result.ok else 1
            if argv[2].lower() == "demo":
                extra = argv[3:] if len(argv) > 3 else None
                result = handle_project_memory_os_demo_command(args=extra)
                print(result.text)
                return 0 if result.ok else 1
            if argv[2].lower() == "candidates":
                extra = argv[3:] if len(argv) > 3 else None
                result = handle_project_memory_os_candidates_command(args=extra)
                print(result.text)
                return 0 if result.ok else 1
            if argv[2].lower() == "candidate-details":
                extra = argv[3:] if len(argv) > 3 else None
                result = handle_project_memory_os_candidate_details_command(args=extra)
                print(result.text)
                return 0 if result.ok else 1
            if argv[2].lower() == "review":
                extra = argv[3:] if len(argv) > 3 else None
                result = handle_project_memory_os_review_command(args=extra)
                print(result.text)
                return 0 if result.ok else 1
            if argv[2].lower() == "retrieve-preview":
                extra = argv[3:] if len(argv) > 3 else None
                result = handle_project_memory_os_retrieve_preview_command(args=extra)
                print(result.text)
                return 0 if result.ok else 1
            if argv[2].lower() == "answer":
                extra = argv[3:] if len(argv) > 3 else None
                result = handle_project_memory_os_answer_command(args=extra)
                print(result.text)
                return 0 if result.ok else 1
            if argv[2].lower() == "owner-report":
                extra = argv[3:] if len(argv) > 3 else None
                result = handle_project_memory_os_owner_report_command(args=extra)
                print(result.text)
                return 0 if result.ok else 1
            print(
                "\n".join(
                    [
                        "Memory command error.",
                        "",
                        f"Unknown project-os subcommand: {argv[2]}",
                        "",
                        render_project_memory_os_status_help(),
                    ]
                )
            )
            return 1

        if len(argv) == 1 or (len(argv) >= 2 and argv[1].lower() == "help"):
            print(execute_memory_help_command())
            return 0
        if argv[1].lower() not in MEMORY_SUBCOMMANDS:
            print(
                "\n".join(
                    [
                        "Memory command error.",
                        "",
                        f"Unknown memory subcommand: {argv[1]}",
                        "Run: python main.py v4 memory help",
                    ]
                )
            )
            print("")
            print(render_memory_help())
            return 1

    if len(argv) >= 2 and argv[0].lower() == "memory" and argv[1].lower() == "teach":
        teach_argv, remaining = _split_memory_teach_cli_argv(argv)
        output = execute_memory_teach_command(
            " ".join(teach_argv),
            input_channel="v4_cli",
            teach_argv=teach_argv,
        )
        print(output)
        if output.startswith("Memory teach command error."):
            return 1
        if remaining:
            print(
                "v4 command error: options are not supported with memory teach commands",
                file=sys.stderr,
            )
            print("No action was executed.", file=sys.stderr)
            return 1
        return 0

    if len(argv) >= 2 and argv[0].lower() == "memory" and argv[1].lower() == "confirm":
        confirm_argv, remaining = _split_memory_command_cli_argv(argv)
        output = execute_memory_confirm_command(
            " ".join(confirm_argv),
            input_channel="v4_cli",
            confirm_argv=confirm_argv,
        )
        print(output)
        if output.startswith("Memory confirm command error."):
            return 1
        if remaining:
            print(
                "v4 command error: options are not supported with memory confirm commands",
                file=sys.stderr,
            )
            print("No action was executed.", file=sys.stderr)
            return 1
        return 0

    if len(argv) >= 2 and argv[0].lower() == "memory" and argv[1].lower() == "reject":
        reject_argv, remaining = _split_memory_command_cli_argv(argv)
        output = execute_memory_reject_command(
            " ".join(reject_argv),
            input_channel="v4_cli",
            reject_argv=reject_argv,
        )
        print(output)
        if output.startswith("Memory reject command error."):
            return 1
        if remaining:
            print(
                "v4 command error: options are not supported with memory reject commands",
                file=sys.stderr,
            )
            print("No action was executed.", file=sys.stderr)
            return 1
        return 0

    if len(argv) >= 2 and argv[0].lower() == "memory" and argv[1].lower() == "recall":
        recall_argv, remaining = _split_memory_command_cli_argv(argv)
        output = execute_memory_recall_command(
            " ".join(recall_argv),
            input_channel="v4_cli",
            recall_argv=recall_argv,
        )
        print(output)
        if output.startswith("Memory recall command error."):
            return 1
        if remaining:
            print(
                "v4 command error: options are not supported with memory recall commands",
                file=sys.stderr,
            )
            print("No action was executed.", file=sys.stderr)
            return 1
        return 0

    if len(argv) >= 2 and argv[0].lower() == "memory" and argv[1].lower() == "correct":
        correct_argv, remaining = _split_memory_command_cli_argv(argv)
        output = execute_memory_correct_command(
            " ".join(correct_argv),
            input_channel="v4_cli",
            correct_argv=correct_argv,
        )
        print(output)
        if output.startswith("Memory correct command error."):
            return 1
        if remaining:
            print(
                "v4 command error: options are not supported with memory correct commands",
                file=sys.stderr,
            )
            print("No action was executed.", file=sys.stderr)
            return 1
        return 0

    if len(argv) >= 2 and argv[0].lower() == "memory" and argv[1].lower() == "supersede":
        supersede_argv, remaining = _split_memory_command_cli_argv(argv)
        output = execute_memory_supersede_command(
            " ".join(supersede_argv),
            input_channel="v4_cli",
            supersede_argv=supersede_argv,
        )
        print(output)
        if output.startswith("Memory supersede command error."):
            return 1
        if remaining:
            print(
                "v4 command error: options are not supported with memory supersede commands",
                file=sys.stderr,
            )
            print("No action was executed.", file=sys.stderr)
            return 1
        return 0

    if len(argv) >= 2 and argv[0].lower() == "memory" and argv[1].lower() == "inspect":
        inspect_argv, remaining = _split_memory_command_cli_argv(argv)
        output = execute_memory_inspect_command(
            " ".join(inspect_argv),
            inspect_argv=inspect_argv,
        )
        print(output)
        if output.startswith("Memory inspect command error."):
            return 1
        if remaining:
            print(
                "v4 command error: options are not supported with memory inspect commands",
                file=sys.stderr,
            )
            print("No action was executed.", file=sys.stderr)
            return 1
        return 0

    if len(argv) >= 2 and argv[0].lower() == "memory" and argv[1].lower() == "candidates":
        candidates_argv, remaining = _split_memory_command_cli_argv(argv)
        output = execute_memory_candidates_command(
            " ".join(candidates_argv),
            candidates_argv=candidates_argv,
        )
        print(output)
        if output.startswith("Memory candidates command error."):
            return 1
        if remaining:
            print(
                "v4 command error: options are not supported with memory candidates commands",
                file=sys.stderr,
            )
            print("No action was executed.", file=sys.stderr)
            return 1
        return 0

    if len(argv) >= 2 and argv[0].lower() == "memory" and argv[1].lower() == "audit":
        audit_argv, remaining = _split_memory_command_cli_argv(argv)
        output = execute_memory_audit_command(
            " ".join(audit_argv),
            audit_argv=audit_argv,
        )
        print(output)
        if output.startswith("Memory audit command error."):
            return 1
        if remaining:
            print(
                "v4 command error: options are not supported with memory audit commands",
                file=sys.stderr,
            )
            print("No action was executed.", file=sys.stderr)
            return 1
        return 0

    if len(argv) >= 2 and argv[0].lower() == "memory" and argv[1].lower() == "export":
        export_argv, remaining = _split_memory_command_cli_argv(argv)
        output = execute_memory_export_command(
            " ".join(export_argv),
            export_argv=export_argv,
        )
        print(output)
        if output.startswith("Memory export command error."):
            return 1
        if remaining:
            print(
                "v4 command error: options are not supported with memory export commands",
                file=sys.stderr,
            )
            print("No action was executed.", file=sys.stderr)
            return 1
        return 0

    if len(argv) >= 2 and argv[0].lower() == "memory" and argv[1].lower() == "archive":
        archive_argv, remaining = _split_memory_command_cli_argv(argv)
        output = execute_memory_archive_command(
            " ".join(archive_argv),
            archive_argv=archive_argv,
        )
        print(output)
        if output.startswith("Memory archive command error."):
            return 1
        if remaining:
            print(
                "v4 command error: options are not supported with memory archive commands",
                file=sys.stderr,
            )
            print("No action was executed.", file=sys.stderr)
            return 1
        return 0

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
    parser.add_argument(
        MEMORY_OS_PATH_FLAG,
        default=None,
        help="Explicit Memory OS JSONL path for gated normal-query memory recall.",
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

    goal = args.goal.strip()
    (
        goal,
        show_memory_intent_preview,
        show_retrieval_preview,
        show_memory_answer,
        show_correction_preview,
        show_correction_confirm,
        show_memory_safety_guard,
        memory_text,
        owner_note,
    ) = _parse_normal_chat_stage2h_flags(goal)
    fast_path = _render_normal_chat_stage2h_fast_path_if_applicable(
        goal,
        show_memory_intent_preview=show_memory_intent_preview,
        show_retrieval_preview=show_retrieval_preview,
        show_memory_answer=show_memory_answer,
        show_correction_preview=show_correction_preview,
        show_correction_confirm=show_correction_confirm,
        show_memory_safety_guard=show_memory_safety_guard,
        memory_text=memory_text,
        owner_note=owner_note,
    )
    if fast_path is not None:
        print(fast_path)
        return 0
    if is_memory_help_command(goal):
        print(execute_memory_help_command(goal))
        return 0

    if is_memory_teach_command(goal):
        output = execute_memory_teach_command(goal, input_channel="v4_cli")
        print(output)
        if output.startswith("Memory teach command error."):
            return 1
        return 0

    if is_memory_confirm_command(goal):
        output = execute_memory_confirm_command(goal, input_channel="v4_cli")
        print(output)
        if output.startswith("Memory confirm command error."):
            return 1
        return 0

    if is_memory_reject_command(goal):
        output = execute_memory_reject_command(goal, input_channel="v4_cli")
        print(output)
        if output.startswith("Memory reject command error."):
            return 1
        return 0

    if is_memory_recall_command(goal):
        output = execute_memory_recall_command(goal, input_channel="v4_cli")
        print(output)
        if output.startswith("Memory recall command error."):
            return 1
        return 0

    try:
        (
            result,
            tool_result,
            research_result,
            coding_result,
            learning_result,
        ) = _run_v4_pipeline(
            goal,
            execute_runtime=args.execute,
            base_dir=args.base_dir,
            store_path=args.store_path,
            memory_path=args.memory_path,
            memory_os_path=args.memory_os_path,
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
        recall_output = _try_render_normal_query_memory_recall(
            goal,
            result,
            memory_os_path=args.memory_os_path,
        )
        if recall_output is not None:
            response = recall_output
        elif show_memory_answer:
            response = render_normal_chat_memory_answer(
                goal,
                memory_text=memory_text,
                owner_note=owner_note,
            )
        else:
            response = render_user_response(
                result,
                tool_result=tool_result,
                research_result=research_result,
                coding_result=coding_result,
                learning_result=learning_result,
                debug=args.debug,
            )
        if show_memory_intent_preview:
            response = _append_memory_intent_preview(response, result)
        if show_retrieval_preview:
            response = _append_normal_chat_retrieval_preview(
                response,
                query_text=goal,
                memory_text=memory_text,
                owner_note=owner_note,
            )
        print(response)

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
        f"(optional: {MEMORY_OS_PATH_FLAG} <path> {MEMORY_INTENT_PREVIEW_FLAG} "
        "--execute --base-dir <dir> "
        "--approve --learn-approve --json --debug)"
    )


def _parse_normal_chat_stage2h_flags(
    goal: str,
) -> tuple[str, bool, bool, bool, bool, bool, bool, str | None, str | None]:
    text = str(goal or "").strip()
    show_intent_preview = MEMORY_INTENT_PREVIEW_FLAG in text
    show_retrieval_preview = MEMORY_RETRIEVAL_PREVIEW_FLAG in text
    show_memory_answer = MEMORY_ANSWER_FLAG in text
    show_memory_safety_guard = MEMORY_SAFETY_GUARD_FLAG in text
    show_correction_preview = MEMORY_CORRECTION_PREVIEW_FLAG in text
    show_correction_confirm = MEMORY_CORRECTION_CONFIRM_FLAG in text
    memory_text: str | None = None
    owner_note: str | None = None

    for match in _NORMAL_CHAT_KV_FLAG_PATTERN.finditer(text):
        flag = match.group("flag").lower()
        value = match.group(2) or match.group(3) or match.group(4) or ""
        if flag == MEMORY_TEXT_FLAG.lower():
            memory_text = value.strip() or None
        elif flag == OWNER_NOTE_FLAG.lower():
            owner_note = value.strip() or None

    text = _NORMAL_CHAT_KV_FLAG_PATTERN.sub("", text)
    text = text.replace(MEMORY_CORRECTION_CONFIRM_FLAG, "")
    text = text.replace(MEMORY_CORRECTION_PREVIEW_FLAG, "")
    text = text.replace(MEMORY_ANSWER_FLAG, "")
    text = text.replace(MEMORY_SAFETY_GUARD_FLAG, "")
    text = text.replace(MEMORY_RETRIEVAL_PREVIEW_FLAG, "")
    text = text.replace(MEMORY_INTENT_PREVIEW_FLAG, "")
    cleaned_goal = " ".join(text.split())
    return (
        cleaned_goal,
        show_intent_preview,
        show_retrieval_preview,
        show_memory_answer,
        show_correction_preview,
        show_correction_confirm,
        show_memory_safety_guard,
        memory_text,
        owner_note,
    )


def _split_memory_intent_preview_flag(goal: str) -> tuple[str, bool]:
    cleaned_goal, show_intent_preview, _, _, _, _, _, _, _ = _parse_normal_chat_stage2h_flags(goal)
    return cleaned_goal, show_intent_preview


def _render_normal_chat_stage2h_fast_path_if_applicable(
    goal: str,
    *,
    show_memory_intent_preview: bool,
    show_retrieval_preview: bool,
    show_memory_answer: bool,
    show_correction_preview: bool,
    show_correction_confirm: bool,
    show_memory_safety_guard: bool,
    memory_text: str | None,
    owner_note: str | None,
) -> str | None:
    if show_correction_confirm:
        if (
            show_memory_intent_preview
            or show_retrieval_preview
            or show_memory_answer
            or show_correction_preview
        ):
            return None
        return render_normal_chat_memory_correction_confirm(goal, owner_note=owner_note)
    if show_correction_preview:
        if show_memory_intent_preview or show_retrieval_preview or show_memory_answer:
            return None
        return render_normal_chat_memory_correction_preview(goal)
    if (
        show_memory_answer
        and not show_memory_intent_preview
        and not show_retrieval_preview
        and not show_correction_preview
        and not show_correction_confirm
    ):
        return render_normal_chat_memory_answer(
            goal,
            memory_text=memory_text,
            owner_note=owner_note,
            show_memory_safety_guard=show_memory_safety_guard,
        )
    return None


def _memory_intent_preview_needed_label(memory_decision_summary: dict | None) -> str:
    if not isinstance(memory_decision_summary, dict):
        return "unknown"
    if "memory_needed" not in memory_decision_summary:
        return "unknown"
    return str(bool(memory_decision_summary["memory_needed"])).lower()


def _memory_intent_preview_reason(
    goal_intake_summary: dict | None,
    memory_decision_summary: dict | None,
) -> str:
    parts: list[str] = []
    if isinstance(goal_intake_summary, dict):
        goal_type = goal_intake_summary.get("goal_type")
        if goal_type:
            parts.append(f"goal_type={goal_type}")
    if isinstance(memory_decision_summary, dict):
        memory_types = memory_decision_summary.get("memory_types")
        if memory_types:
            parts.append(f"memory_types={', '.join(str(item) for item in memory_types)}")
        recall_query = memory_decision_summary.get("recall_query")
        if recall_query:
            parts.append(f"recall_query={recall_query}")
    if parts:
        return "; ".join(parts)
    return "pipeline memory signals present but no detailed reason field exposed"


def render_memory_intent_preview(result: V4RuntimeBridgeResult) -> str:
    intake = result.goal_intake_summary if isinstance(result.goal_intake_summary, dict) else {}
    memory = result.memory_decision_summary if isinstance(result.memory_decision_summary, dict) else {}
    return "\n".join(
        [
            "Memory intent preview:",
            f"memory_needed: {_memory_intent_preview_needed_label(memory)}",
            f"reason: {_memory_intent_preview_reason(intake, memory)}",
            "answer_changed: False",
            "retrieval_run: False",
            "persistence: False",
            "provider_tool_internet: False",
        ]
    )


def _append_memory_intent_preview(response: str, result: V4RuntimeBridgeResult) -> str:
    preview = render_memory_intent_preview(result)
    base = str(response or "").rstrip()
    if not base:
        return preview
    return f"{base}\n\n{preview}"


def _render_normal_chat_retrieval_preview_error(message: str) -> str:
    return "\n".join(
        [
            "Normal chat retrieval preview:",
            f"error: {message}",
            "selected_count: 0",
            "evidence_ref_count: 0",
            "answer_changed: False",
            "answer_generation: False",
            "persistence: False",
            "provider_tool_internet: False",
        ]
    )


def render_normal_chat_retrieval_preview(
    query_text: str,
    *,
    memory_text: str,
    owner_note: str | None = None,
) -> str:
    from core.services.v4.memory_retrieval_gate import (
        RetrievalMode,
        RetrievalQuery,
        RetrievalScope,
        owner_visible_retrieval_summary,
        retrieve_project_memory,
    )
    from core.services.v4.project_memory_os_command_surface import (
        _confirm_first_candidate_in_memory,
    )
    from core.services.v4.temporal_awareness import FixedTemporalClock

    cleaned_memory_text = str(memory_text or "").strip()
    if not cleaned_memory_text:
        return _render_normal_chat_retrieval_preview_error(
            "missing_required_flag:--memory-text",
        )

    cleaned_query = str(query_text or "").strip()
    if not cleaned_query:
        return _render_normal_chat_retrieval_preview_error("missing_query_text")

    note = str(owner_note or "").strip() or _NORMAL_CHAT_RETRIEVAL_PREVIEW_DEFAULT_OWNER_NOTE
    clock = FixedTemporalClock("2026-06-15T00:00:00Z")

    try:
        store, _, _ = _confirm_first_candidate_in_memory(
            cleaned_memory_text,
            note,
            clock,
        )
    except ValueError as exc:
        return _render_normal_chat_retrieval_preview_error(str(exc))

    retrieval_result = retrieve_project_memory(
        store,
        RetrievalQuery(
            query_text=cleaned_query,
            scope=RetrievalScope.PROJECT.value,
            mode=RetrievalMode.TRUTH.value,
            max_records=3,
            max_evidence_refs=5,
            relevance_threshold=0.1,
            include_historical=False,
            include_candidates=False,
            require_evidence=True,
        ),
        clock=clock,
    )
    retrieval_summary = owner_visible_retrieval_summary(retrieval_result)
    selected_cards = retrieval_summary.get("selected_cards", [])
    why_selected = selected_cards[0].get("why_selected", []) if selected_cards else []

    return "\n".join(
        [
            "Normal chat retrieval preview:",
            f"query: {cleaned_query}",
            f"selected_count: {retrieval_summary.get('selected_count', 0)}",
            f"evidence_ref_count: {retrieval_summary.get('evidence_ref_count', 0)}",
            f"selected_memory_ids: {retrieval_result.selected_record_ids()}",
            f"why_selected: {why_selected}",
            "answer_changed: False",
            "answer_generation: False",
            "persistence: False",
            "provider_tool_internet: False",
        ]
    )


def _append_normal_chat_retrieval_preview(
    response: str,
    *,
    query_text: str,
    memory_text: str | None,
    owner_note: str | None,
) -> str:
    if not memory_text:
        preview = _render_normal_chat_retrieval_preview_error(
            "missing_required_flag:--memory-text",
        )
    else:
        preview = render_normal_chat_retrieval_preview(
            query_text,
            memory_text=memory_text,
            owner_note=owner_note,
        )
    base = str(response or "").rstrip()
    if not base:
        return preview
    return f"{base}\n\n{preview}"


def _build_normal_chat_memory_answer_args(
    *,
    query_text: str,
    memory_text: str,
    owner_note: str | None,
) -> list[str]:
    args = ["--text", memory_text, "--query", query_text]
    if owner_note:
        args.extend(["--owner-note", owner_note])
    return args


def _normal_chat_memory_unknown_lines(reason: str) -> list[str]:
    return [
        "UNKNOWN",
        f"reason: {reason}",
        "answer_source: none",
        "provider_tool_internet: False",
        "persistence: False",
    ]


def _normal_chat_memory_query_topic_supported(
    query_text: str,
    *,
    memory_text: str,
    restricted_answer: str = "",
) -> tuple[bool, str]:
    from core.services.v4.memory_retrieval_gate import tokenize_query

    query_tokens = set(tokenize_query(query_text))
    haystack_tokens = set(tokenize_query(memory_text))
    haystack_tokens.update(tokenize_query(restricted_answer))
    substantive_query = query_tokens - _NORMAL_CHAT_MEMORY_GUARD_GENERIC_TOKENS
    if not substantive_query:
        return False, "query topic not covered by supplied memory text"
    if not substantive_query & haystack_tokens:
        return False, "confirmed memory does not support this query topic"
    return True, "confirmed memory supports this query topic"


def _normal_chat_memory_safety_conflict_label(summary: dict) -> str:
    blocked_count = int(summary.get("blocked_count", 0) or 0)
    needs_review_count = int(summary.get("needs_review_count", 0) or 0)
    if blocked_count > 0 or needs_review_count > 0:
        return "true"
    if int(summary.get("selected_count", 0) or 0) > 0:
        return "false"
    return "unknown"


def _normal_chat_memory_safety_guard_state(
    *,
    summary: dict,
    safe_to_answer: bool,
    reason: str,
) -> dict[str, str | bool]:
    selected_count = int(summary.get("selected_count", 0) or 0)
    memory_selected = selected_count > 0
    confirmed_memory_only = (
        safe_to_answer and summary.get("answer_source") == "confirmed_memory_only"
    )
    return {
        "memory_selected": memory_selected,
        "confirmed_memory_only": confirmed_memory_only,
        "conflict_detected": _normal_chat_memory_safety_conflict_label(summary),
        "safe_to_answer": safe_to_answer,
        "unknown_guard_triggered": not safe_to_answer,
        "reason": reason,
    }


def _render_normal_chat_memory_safety_guard_block(state: dict[str, str | bool]) -> str:
    def _bool_label(value: bool) -> str:
        return str(bool(value)).lower()

    conflict = state["conflict_detected"]
    if isinstance(conflict, bool):
        conflict = _bool_label(conflict)
    return "\n".join(
        [
            "Normal chat memory safety guard:",
            f"memory_selected: {_bool_label(bool(state['memory_selected']))}",
            f"confirmed_memory_only: {_bool_label(bool(state['confirmed_memory_only']))}",
            f"conflict_detected: {conflict}",
            f"safe_to_answer: {_bool_label(bool(state['safe_to_answer']))}",
            f"unknown_guard_triggered: {_bool_label(bool(state['unknown_guard_triggered']))}",
            f"reason: {state['reason']}",
        ]
    )


def _render_normal_chat_memory_answer_error(
    message: str,
    *,
    show_memory_safety_guard: bool = False,
) -> str:
    state = _normal_chat_memory_safety_guard_state(
        summary={"selected_count": 0},
        safe_to_answer=False,
        reason=message,
    )
    lines = [
        "Normal chat restricted memory answer:",
        "",
        *_normal_chat_memory_unknown_lines(message),
    ]
    if show_memory_safety_guard:
        lines.extend(["", _render_normal_chat_memory_safety_guard_block(state)])
    return "\n".join(lines)


def render_normal_chat_memory_answer(
    query_text: str,
    *,
    memory_text: str | None,
    owner_note: str | None = None,
    show_memory_safety_guard: bool = False,
) -> str:
    cleaned_memory_text = str(memory_text or "").strip()
    if not cleaned_memory_text:
        return _render_normal_chat_memory_answer_error(
            "missing_required_flag:--memory-text",
            show_memory_safety_guard=show_memory_safety_guard,
        )

    cleaned_query = str(query_text or "").strip()
    if not cleaned_query:
        return _render_normal_chat_memory_answer_error(
            "missing_query_text",
            show_memory_safety_guard=show_memory_safety_guard,
        )

    from core.services.v4.project_memory_os_command_surface import (
        handle_project_memory_os_answer_command,
    )

    result = handle_project_memory_os_answer_command(
        _build_normal_chat_memory_answer_args(
            query_text=cleaned_query,
            memory_text=cleaned_memory_text,
            owner_note=owner_note,
        )
    )
    summary = result.summary if isinstance(result.summary, dict) else {}
    selected_count = int(summary.get("selected_count", 0) or 0)
    safe_to_answer = bool(result.ok) and selected_count > 0
    guard_reason = "confirmed memory selected for this query"

    if safe_to_answer:
        topic_supported, topic_reason = _normal_chat_memory_query_topic_supported(
            cleaned_query,
            memory_text=cleaned_memory_text,
            restricted_answer=str(summary.get("restricted_answer") or ""),
        )
        if not topic_supported:
            safe_to_answer = False
            guard_reason = topic_reason

    if not safe_to_answer:
        reason = guard_reason
        if not selected_count:
            reason = "no confirmed memory selected for this query"
            error_code = summary.get("error")
            if error_code:
                reason = str(error_code).replace("_", " ")
        state = _normal_chat_memory_safety_guard_state(
            summary=summary,
            safe_to_answer=False,
            reason=reason,
        )
        lines = [
            "Normal chat restricted memory answer:",
            "",
            *_normal_chat_memory_unknown_lines(reason),
        ]
        if show_memory_safety_guard:
            lines.extend(["", _render_normal_chat_memory_safety_guard_block(state)])
        return "\n".join(lines)

    reason = guard_reason
    state = _normal_chat_memory_safety_guard_state(
        summary=summary,
        safe_to_answer=True,
        reason=reason,
    )
    lines = ["Normal chat restricted memory answer:", "", result.text]
    if show_memory_safety_guard:
        lines.extend(["", _render_normal_chat_memory_safety_guard_block(state)])
    return "\n".join(lines)


def _render_normal_chat_memory_correction_error(
    message: str,
    *,
    confirm: bool = False,
) -> str:
    header = (
        "Normal chat memory correction confirm:"
        if confirm
        else "Normal chat memory correction preview:"
    )
    return "\n".join(
        [
            header,
            f"error: {message}",
            "candidate_count: 0",
            "candidate_only: True",
            "confirmed_count: 0",
            "truth_record_count: 0",
            "evidence_ref_count: 0",
            "answer_changed: False",
            "persistence: False",
            "provider_tool_internet: False",
        ]
    )


def render_normal_chat_memory_correction_preview(correction_text: str) -> str:
    cleaned = str(correction_text or "").strip()
    if not cleaned:
        return _render_normal_chat_memory_correction_error("missing_correction_text")

    from core.services.v4.project_memory_os_command_surface import (
        handle_project_memory_os_candidates_command,
    )

    result = handle_project_memory_os_candidates_command(["--text", cleaned])
    summary = result.summary if isinstance(result.summary, dict) else {}
    cards = summary.get("candidates", [])
    evidence_ref_count = sum(int(card.get("citation_count", 0) or 0) for card in cards)

    lines = [
        "Normal chat memory correction preview:",
        f"correction_text: {cleaned}",
        f"candidate_count: {summary.get('candidate_count', 0)}",
        f"candidate_only: {summary.get('candidate_only', True)}",
        f"confirmed_count: {summary.get('truth_record_count', 0)}",
        f"evidence_ref_count: {evidence_ref_count}",
        "Candidate cards:",
    ]
    if cards:
        for card in cards:
            lines.append(
                "- "
                f"{card.get('candidate_id', 'unknown')}: "
                f"citations={card.get('citation_count', 0)} | "
                f"review_state={card.get('review_state', 'unknown')} | "
                f"candidate_only={card.get('candidate_only', True)}"
            )
    else:
        lines.append("- (none)")

    lines.extend(
        [
            "answer_changed: False",
            "persistence: False",
            "provider_tool_internet: False",
        ]
    )
    return "\n".join(lines)


def render_normal_chat_memory_correction_confirm(
    correction_text: str,
    *,
    owner_note: str | None,
) -> str:
    cleaned = str(correction_text or "").strip()
    if not cleaned:
        return _render_normal_chat_memory_correction_error(
            "missing_correction_text",
            confirm=True,
        )
    if not str(owner_note or "").strip():
        return _render_normal_chat_memory_correction_error(
            "missing_required_flag:--owner-note",
            confirm=True,
        )

    from core.services.v4.project_memory_os_command_surface import (
        handle_project_memory_os_candidates_command,
        handle_project_memory_os_review_command,
    )

    preview = handle_project_memory_os_candidates_command(["--text", cleaned])
    preview_summary = preview.summary if isinstance(preview.summary, dict) else {}
    result = handle_project_memory_os_review_command(
        [
            "--text",
            cleaned,
            "--action",
            "confirm-first",
            "--owner-note",
            str(owner_note).strip(),
        ]
    )
    summary = result.summary if isinstance(result.summary, dict) else {}

    return "\n".join(
        [
            "Normal chat memory correction confirm:",
            f"correction_text: {cleaned}",
            f"candidate_count: {preview_summary.get('candidate_count', 0)}",
            f"candidate_only: {preview_summary.get('candidate_only', True)}",
            f"confirmed_count: {summary.get('confirmed_count', 0)}",
            f"truth_record_count: {summary.get('store_truth_record_count', 0)}",
            f"confirmed_record_ids: {summary.get('confirmed_record_ids', [])}",
            "in_memory_only: True",
            "answer_changed: False",
            "persistence: False",
            "provider_tool_internet: False",
        ]
    )


def process_v4_goal_text(
    goal: str,
    *,
    base_dir: str | None = None,
    store_path: str | None = None,
    memory_path: str | None = None,
    memory_os_path: str | Path | None = None,
    debug: bool = False,
    observation_store: MemoryObservationStore | None = None,
    record_observation: bool = True,
) -> str:
    """Plan-only v4 processing for owner chat shell; no runtime execution."""
    goal = goal.strip()
    (
        goal,
        show_memory_intent_preview,
        show_retrieval_preview,
        show_memory_answer,
        show_correction_preview,
        show_correction_confirm,
        show_memory_safety_guard,
        memory_text,
        owner_note,
    ) = _parse_normal_chat_stage2h_flags(goal)
    fast_path = _render_normal_chat_stage2h_fast_path_if_applicable(
        goal,
        show_memory_intent_preview=show_memory_intent_preview,
        show_retrieval_preview=show_retrieval_preview,
        show_memory_answer=show_memory_answer,
        show_correction_preview=show_correction_preview,
        show_correction_confirm=show_correction_confirm,
        show_memory_safety_guard=show_memory_safety_guard,
        memory_text=memory_text,
        owner_note=owner_note,
    )
    if fast_path is not None:
        return fast_path
    if is_memory_help_command(goal):
        return execute_memory_help_command(goal)
    if is_memory_teach_command(goal):
        return execute_memory_teach_command(
            goal,
            observation_store=observation_store,
            input_channel="v4_shell",
        )
    if is_memory_confirm_command(goal):
        return execute_memory_confirm_command(
            goal,
            observation_store=observation_store,
            input_channel="v4_shell",
        )
    if is_memory_reject_command(goal):
        return execute_memory_reject_command(
            goal,
            observation_store=observation_store,
            input_channel="v4_shell",
        )
    if is_memory_recall_command(goal):
        return execute_memory_recall_command(
            goal,
            observation_store=observation_store,
            input_channel="v4_shell",
        )
    (
        result,
        tool_result,
        research_result,
        coding_result,
        learning_result,
    ) = _run_v4_pipeline(
        goal,
        execute_runtime=False,
        base_dir=base_dir,
        store_path=store_path,
        memory_path=memory_path,
        memory_os_path=memory_os_path,
        approve=False,
        learn_approve=False,
        observation_store=observation_store,
        record_observation=record_observation,
        input_channel="v4_shell",
    )
    recall_output = _try_render_normal_query_memory_recall(
        goal,
        result,
        memory_os_path=memory_os_path,
    )
    if recall_output is not None:
        response = recall_output
    elif show_memory_answer:
        response = render_normal_chat_memory_answer(
            goal,
            memory_text=memory_text,
            owner_note=owner_note,
        )
    else:
        response = render_user_response(
            result,
            tool_result=tool_result,
            research_result=research_result,
            coding_result=coding_result,
            learning_result=learning_result,
            debug=debug,
        )
    if show_memory_intent_preview:
        response = _append_memory_intent_preview(response, result)
    if show_retrieval_preview:
        response = _append_normal_chat_retrieval_preview(
            response,
            query_text=goal,
            memory_text=memory_text,
            owner_note=owner_note,
        )
    return response


def _run_v4_pipeline(
    goal: str,
    *,
    execute_runtime: bool,
    base_dir: str | None = None,
    store_path: str | None = None,
    memory_path: str | None = None,
    memory_os_path: str | Path | None = None,
    approve: bool = False,
    learn_approve: bool = False,
    observation_store: MemoryObservationStore | None = None,
    observation_jsonl_path: str | Path | None = None,
    record_observation: bool = True,
    input_channel: str = "v4_cli",
):
    if is_memory_teach_command(goal):
        raise ValueError("memory_teach_command_must_use_execute_memory_teach_command")
    if is_memory_confirm_command(goal):
        raise ValueError("memory_confirm_command_must_use_execute_memory_confirm_command")
    if is_memory_reject_command(goal):
        raise ValueError("memory_reject_command_must_use_execute_memory_reject_command")
    if is_memory_recall_command(goal):
        raise ValueError("memory_recall_command_must_use_execute_memory_recall_command")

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
        recall_output = _try_render_normal_query_memory_recall(
            goal,
            result,
            memory_os_path=memory_os_path,
        )
        rendered = recall_output or render_user_response(
            result,
            tool_result=tool_result,
            research_result=research_result,
            coding_result=coding_result,
            learning_result=learning_result,
        )
        store = _resolve_observation_store(
            observation_store,
            observation_jsonl_path=observation_jsonl_path,
            memory_os_path=memory_os_path,
            lenient_load=bool(memory_os_path),
        )
        record_pipeline_observation(
            raw_input=goal,
            bridge_result=result,
            rendered_response=rendered,
            observation_store=store,
            input_channel=input_channel,
            observation_jsonl_path=observation_jsonl_path,
            memory_os_path=memory_os_path,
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
