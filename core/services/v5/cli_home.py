# JARVIS v5 - INTERACTIVE OWNER HOME (acceptance fix pack)

from __future__ import annotations

from collections.abc import Callable

from core.services.v5.cli_paths import V5CliPaths
from core.services.v5.cli_render import (
    render_approvals,
    render_artifacts,
    render_dashboard,
    render_fresh_store_guidance,
    render_history,
    render_home_menu,
    render_memory,
    render_owner_home_banner,
    render_preferences,
    render_status,
    render_tasks,
    render_v4_quick_help,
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

ViewBuilder = Callable[[V5CliPaths, int], str]


def run_interactive_home(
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
    views = _view_builders()

    while True:
        output_fn(_render_home_screen(paths, limit))
        try:
            choice = input_fn("Select option (0 exit): ").strip().lower()
        except EOFError:
            output_fn("")
            output_fn("Exiting JARVIS home.")
            return 0

        if choice in {"0", "q", "quit", "exit"}:
            output_fn("Exiting JARVIS home.")
            return 0

        builder = views.get(choice)
        if builder is None:
            output_fn("Invalid choice. Enter a number from 0 to 9.")
            continue

        output_fn("")
        output_fn(builder(paths, limit))
        output_fn("")
        try:
            input_fn("Press Enter to return to menu...")
        except EOFError:
            return 0


def _render_home_screen(paths: V5CliPaths, limit: int) -> str:
    dashboard = _build_dashboard(paths, limit=limit)
    parts = [
        render_owner_home_banner(),
        "",
        render_dashboard(dashboard, limit=limit),
        "",
        render_home_menu(),
    ]
    return "\n".join(parts)


def _view_builders() -> dict[str, ViewBuilder]:
    return {
        "1": lambda paths, limit: render_dashboard(
            _build_dashboard(paths, limit=limit),
            limit=limit,
        ),
        "2": lambda paths, limit: render_tasks(
            _task_view_service(paths).build_task_summary(limit=limit),
            _task_view_service(paths).build_decision_summary(limit=limit),
            limit=limit,
        ),
        "3": lambda paths, limit: render_approvals(
            _approval_service(paths).build_queue_summary(limit=limit),
            limit=limit,
        ),
        "4": lambda paths, limit: render_memory(
            _memory_service(paths).build_inspection_summary(limit=limit),
            limit=limit,
        ),
        "5": lambda paths, limit: render_artifacts(
            _artifact_service(paths).build_summary_page(limit=limit),
            limit=limit,
        ),
        "6": lambda paths, limit: render_preferences(
            _preference_service(paths).build_preference_page(),
            limit=limit,
        ),
        "7": lambda paths, limit: render_status(
            _history_service(paths).build_system_status_summary(),
        ),
        "8": lambda paths, limit: render_history(
            _history_service(paths).build_history_summary(limit=limit),
            limit=limit,
        ),
        "9": lambda paths, limit: render_v4_quick_help(),
    }
