# JARVIS v5 - NATURAL OWNER COMMAND SHELL (owner interface correction)

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from core.services.v4.text_cli import process_v4_goal_text
from core.services.v5.cli_paths import V5CliPaths
from core.services.v5.cli_render import (
    render_approvals,
    render_artifacts,
    render_dashboard,
    render_history,
    render_memory,
    render_preferences,
    render_status,
    render_tasks,
)
from core.services.v5.cli_surface import (
    _approval_service,
    _artifact_service,
    _build_dashboard,
    _history_service,
    _memory_service,
    _preference_service,
    _task_view_service,
)

EXIT_COMMANDS = frozenset({"exit", "quit", "q", "bye"})
HELP_COMMANDS = frozenset({"help", "?", "commands"})

V5_VIEW_ALIASES: dict[str, str] = {
    "dashboard": "dashboard",
    "show dashboard": "dashboard",
    "status": "status",
    "show status": "status",
    "what is your status": "status",
    "what is the status": "status",
    "your status": "status",
    "tasks": "tasks",
    "show tasks": "tasks",
    "approvals": "approvals",
    "show approvals": "approvals",
    "memory": "memory",
    "show memory": "memory",
    "artifacts": "artifacts",
    "show artifacts": "artifacts",
    "history": "history",
    "show history": "history",
    "preferences": "preferences",
    "show preferences": "preferences",
}

EXECUTION_HINTS = (
    "--execute",
    "execute this",
    "execute it",
    "please execute",
    "run goal",
    "run-goal",
    "run this",
    "run it",
    "please run",
)

MEMORY_OS_PATH_COMMAND_PREFIX = "memory os path"


@dataclass
class V5ShellSessionState:
    """Session-scoped v5 shell state; not persisted across shell invocations."""

    memory_os_path: str | None = None


def handle_memory_os_path_command(line: str, session: V5ShellSessionState) -> str | None:
    """Handle explicit v5 Memory OS path session commands; return output or None."""
    stripped = line.strip()
    if not stripped.lower().startswith(MEMORY_OS_PATH_COMMAND_PREFIX):
        return None

    rest = stripped[len(MEMORY_OS_PATH_COMMAND_PREFIX) :].strip()
    if not rest or rest.lower() == "show":
        return render_memory_os_path_show(session.memory_os_path)

    lowered_rest = rest.lower()
    if lowered_rest == "clear":
        session.memory_os_path = None
        return render_memory_os_path_cleared()

    if lowered_rest.startswith("set "):
        path = rest[4:].strip().strip('"').strip("'")
        if not path:
            return render_memory_os_path_error("missing_path")
        session.memory_os_path = path
        return render_memory_os_path_set(path)

    return render_memory_os_path_error("invalid_subcommand")


def render_memory_os_path_show(memory_os_path: str | None) -> str:
    if memory_os_path is None:
        return "\n".join(
            [
                "Memory OS path status.",
                "",
                "Memory OS path: not configured",
                "Normal queries in this shell will not use v4 Memory OS recall.",
                "Set explicitly: memory os path set <path>",
            ]
        )
    return "\n".join(
        [
            "Memory OS path status.",
            "",
            f"Memory OS path configured: {memory_os_path}",
            "Normal queries in this shell may use owner-confirmed v4 Memory OS recall.",
            "Clear with: memory os path clear",
        ]
    )


def render_memory_os_path_set(path: str) -> str:
    return "\n".join(
        [
            "Memory OS path configured for this shell session.",
            "",
            f"Memory OS path: {path}",
            "Session-only: not persisted globally; not synced with v3 runtime memory.",
            "The file is not created until an explicit Memory OS command writes to it.",
        ]
    )


def render_memory_os_path_cleared() -> str:
    return "\n".join(
        [
            "Memory OS path cleared for this shell session.",
            "",
            "Memory OS path: not configured",
            "Normal queries in this shell will not use v4 Memory OS recall.",
        ]
    )


def render_memory_os_path_error(reason: str) -> str:
    return "\n".join(
        [
            "Memory OS path command error.",
            "",
            f"Error: {reason}",
            "Usage:",
            "  memory os path show",
            "  memory os path set <path>",
            "  memory os path clear",
            "No action was executed.",
        ]
    )


def run_chat_shell(
    *,
    store_path: str | None = None,
    memory_path: str | None = None,
    autonomy_store_path: str | None = None,
    approval_store_path: str | None = None,
    base_dir: str | None = None,
    limit: int = 5,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> int:
    paths = V5CliPaths.from_options(
        store_path=store_path,
        memory_path=memory_path,
        autonomy_store_path=autonomy_store_path,
        approval_store_path=approval_store_path,
        base_dir=base_dir,
    )

    output_fn(render_shell_banner())

    session = V5ShellSessionState()

    while True:
        try:
            line = input_fn("JARVIS> ").strip()
        except EOFError:
            output_fn("Goodbye.")
            return 0

        if not line:
            continue

        normalized = _normalize_command(line)

        if normalized in EXIT_COMMANDS:
            output_fn("Goodbye.")
            return 0

        if normalized in HELP_COMMANDS:
            output_fn(render_shell_help())
            continue

        memory_os_response = handle_memory_os_path_command(line, session)
        if memory_os_response is not None:
            output_fn(memory_os_response)
            continue

        view = V5_VIEW_ALIASES.get(normalized)
        if view is not None:
            output_fn(render_v5_view(view, paths, limit=limit, memory_os_path=session.memory_os_path))
            continue

        if _looks_like_execution_request(normalized):
            output_fn(render_execution_guidance())
            continue

        try:
            output_fn(
                process_v4_goal_text(
                    line,
                    base_dir=base_dir,
                    store_path=store_path,
                    memory_path=memory_path,
                    memory_os_path=session.memory_os_path,
                ),
            )
        except ValueError as error:
            output_fn(f"v4 command error: {error}")
            output_fn("No action was executed.")

    return 0


def render_shell_banner() -> str:
    return "\n".join(
        [
            "JARVIS Natural Command Shell",
            "",
            "Type natural goals or inspection commands.",
            "Type 'help' for commands, 'exit' to leave.",
            "Plans are prepared by default; runtime execution is not automatic.",
            "",
        ],
    )


def render_shell_help() -> str:
    return "\n".join(
        [
            "JARVIS shell commands:",
            "",
            "  Natural goals — ask in plain language (Hindi/Hinglish/English).",
            "    Example: Jarvis, mere project ka next best step batao.",
            "",
            "  Inspection views:",
            "    show dashboard | dashboard",
            "    show status | status",
            "    show tasks | tasks",
            "    show approvals | approvals",
            "    show memory | memory",
            "    show artifacts | artifacts",
            "    show history | history",
            "    show preferences | preferences",
            "",
            "  Memory OS path (session-only, v4 owner-confirmed memory):",
            "    memory os path show",
            "    memory os path set <path>",
            "    memory os path clear",
            "    (Must be configured explicitly; no hidden default path.)",
            "",
            "  show memory / memory — v3.5 runtime memory view only (not v4 Memory OS JSONL).",
            "    For v4 Memory OS commands use: python main.py v4 memory help",
            "",
            "  help | ? | commands — show this help",
            "  exit | quit | q | bye — leave the shell",
            "",
            "Runtime execution is not automatic from this shell.",
            "Use the approved commands shown when you request execution.",
        ],
    )


def render_execution_guidance() -> str:
    return "\n".join(
        [
            "Runtime execution is not automatic from the chat shell.",
            "",
            "For certified runtime execution, use:",
            '  python main.py v4 "<goal>" --execute --base-dir <dir>',
            "or",
            "  python main.py run-goal <operation> <target> --base-dir <dir> --json",
            "",
            "Approval and verification boundaries still apply.",
        ],
    )


def render_v5_view(
    view: str,
    paths: V5CliPaths,
    *,
    limit: int,
    memory_os_path: str | None = None,
) -> str:
    if view == "dashboard":
        return render_dashboard(_build_dashboard(paths, limit=limit), limit=limit)
    if view == "status":
        return render_status(_history_service(paths).build_system_status_summary())
    if view == "tasks":
        task_view = _task_view_service(paths)
        return render_tasks(
            task_view.build_task_summary(limit=limit),
            task_view.build_decision_summary(limit=limit),
            limit=limit,
        )
    if view == "approvals":
        return render_approvals(
            _approval_service(paths).build_queue_summary(limit=limit),
            limit=limit,
        )
    if view == "memory":
        return render_memory(
            _memory_service(paths).build_inspection_summary(limit=limit),
            limit=limit,
            memory_os_path=memory_os_path,
        )
    if view == "artifacts":
        return render_artifacts(
            _artifact_service(paths).build_summary_page(limit=limit),
            limit=limit,
        )
    if view == "history":
        return render_history(
            _history_service(paths).build_history_summary(limit=limit),
            limit=limit,
        )
    if view == "preferences":
        return render_preferences(
            _preference_service(paths).build_preference_page(),
            limit=limit,
        )
    raise ValueError(f"unsupported v5 view: {view}")


def chat_command_help_line() -> str:
    return "  chat|jarvis   Natural command shell (type goals and show dashboard/status views)"


def _normalize_command(line: str) -> str:
    return " ".join(line.strip().lower().split())


def _looks_like_execution_request(normalized: str) -> bool:
    if normalized.startswith("execute "):
        return True
    if normalized.startswith("run "):
        return True
    return any(hint in normalized for hint in EXECUTION_HINTS)
