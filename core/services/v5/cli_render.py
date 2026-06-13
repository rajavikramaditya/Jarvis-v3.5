# JARVIS v5 - CLI RENDER HELPERS (Phase 9)

from __future__ import annotations

import json

from core.contracts.v5.approvals import ApprovalQueueSummary
from core.contracts.v5.artifacts import ArtifactSummaryPage
from core.contracts.v5.dashboard import DashboardSummary
from core.contracts.v5.history import RunHistorySummary
from core.contracts.v5.memory_view import MemoryInspectionSummary
from core.contracts.v5.preferences import OwnerPreferencePage
from core.contracts.v5.status import SystemStatusSummary
from core.contracts.v5.task_controls import TaskLifecycleProposal, TaskLifecycleResult
from core.contracts.v5.memory_view import MemoryInspectionItem
from core.contracts.v5.tasks import CurrentTaskSummary, PendingDecisionSummary


def render_json(payload) -> str:
    if hasattr(payload, "to_dict"):
        payload = payload.to_dict()
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)


def render_dashboard(summary: DashboardSummary, *, limit: int) -> str:
    if summary.run_count == 0:
        status_line = "Status: Ready — fresh store (no runs yet)"
    else:
        status_line = f"Status: {summary.status_label} ({summary.system_health})"

    lines = [
        "JARVIS v5 Dashboard",
        "",
        status_line,
        f"Runs: {summary.run_count}",
        f"Approvals pending: {summary.pending_approval_count}",
        f"Memory items: {summary.memory_item_count}",
        f"Artifacts: {summary.artifact_count}",
        f"Active tasks: {summary.active_task_count}",
        f"Pending decisions: {summary.pending_decision_count}",
        "",
        "Recent runs:",
    ]
    lines.extend(_format_run_items(summary.run_history, limit))
    lines.extend(["", "Pending approvals:"])
    lines.extend(_format_approval_items(summary.approvals, limit))
    lines.extend(["", "Top tasks:"])
    lines.extend(_format_task_items(summary.tasks, limit))
    lines.extend(["", "Pending decisions:"])
    lines.extend(_format_decision_items(summary.pending_decisions, limit))
    lines.extend(["", f"Next action: {_next_action(summary)}"])
    if summary.run_count == 0:
        lines.extend(["", render_fresh_store_guidance()])
    return "\n".join(lines)


def render_owner_home_banner() -> str:
    return "\n".join(
        [
            "JARVIS — Interactive Daily Assistant Home",
            "",
            "Certified stack:",
            "  v5.0 daily assistant CLI",
            "  v4.0 natural-language layer",
            "  v3.5.0 runtime kernel",
            "",
            "Type a menu number. Stay here until you choose 0 to exit.",
        ],
    )


def render_home_menu() -> str:
    return "\n".join(
        [
            "Menu:",
            "  1 Dashboard",
            "  2 Tasks",
            "  3 Approvals",
            "  4 Memory",
            "  5 Artifacts",
            "  6 Preferences",
            "  7 Status",
            "  8 Run history",
            "  9 Natural language v4 example/help",
            "  0 Exit",
        ],
    )


def render_fresh_store_guidance() -> str:
    return "\n".join(
        [
            "Getting started:",
            "No run history found yet. This is normal on a fresh store.",
            "",
            "Start with:",
            "  python main.py run-goal read_file README.md --base-dir . --json",
            "",
            "Then reopen:",
            "  python main.py v5 home",
            "  python main.py v5 dashboard",
            "",
            "After your first run, counts and history appear under data/runtime/.",
        ],
    )


def render_v4_quick_help() -> str:
    return "\n".join(
        [
            "JARVIS v4 Natural Language",
            "",
            "Example:",
            '  python main.py v4 "Jarvis, mere project ka next best step batao."',
            "",
            "Optional flags:",
            "  --execute --base-dir <dir>   continue through v3.5 runtime when approved",
            "  --approve                    coding edit approval",
            "  --learn-approve              store approved learning candidate",
            "  --json --debug",
            "",
            "v4 plans and inspects; it does not replace the v5 daily dashboard.",
        ],
    )


def render_history(summary: RunHistorySummary, *, limit: int) -> str:
    lines = [
        "JARVIS v5 Run History",
        "",
        f"Total runs: {summary.total_runs}",
        f"Completed: {summary.completed_count}",
        f"Failed: {summary.failed_count}",
        f"Pending/running/paused: {summary.pending_count}",
        "",
        "Runs:",
    ]
    lines.extend(_format_run_items(summary, limit))
    return "\n".join(lines)


def render_approvals(summary: ApprovalQueueSummary, *, limit: int) -> str:
    lines = [
        "JARVIS v5 Approval Queue",
        "",
        f"Total items: {summary.total_items}",
        f"Pending: {summary.pending_count}",
        "",
        "Items:",
    ]
    lines.extend(_format_approval_items(summary, limit))
    return "\n".join(lines)


def render_memory(
    summary: MemoryInspectionSummary,
    *,
    limit: int,
    memory_os_path: str | None = None,
) -> str:
    lines = [
        "JARVIS v5 Memory Inspection",
        "",
        "Memory view: v3.5 runtime memory store.",
        "This is not the v4 Memory OS JSONL owner-confirmed memory view.",
        "For v4 Memory OS, configure `memory os path set <path>` in the v5 shell, or use:",
        "  python main.py v4 memory recall --memory-os-path <path> --list",
        "",
    ]
    if memory_os_path:
        lines.extend(
            [
                f"Memory OS path configured: {memory_os_path}",
                "Use Memory OS commands or normal queries to access owner-confirmed Memory OS memory.",
                "",
            ]
        )
    lines.extend(
        [
            f"Total items: {summary.total_items}",
            "",
            "Items:",
        ]
    )
    for item in summary.items[: max(limit, 0)]:
        lines.append(f"- [{item.memory_kind}] {_format_memory_owner_line(item)}")
    if not summary.items:
        lines.append("- none")
    return "\n".join(lines)


def _format_memory_owner_line(item: MemoryInspectionItem) -> str:
    text = (item.summary or "").strip()
    if text.startswith("{"):
        return _format_json_memory_summary(text, item.memory_kind)
    if "; " in text and "run_id=" in text:
        return _format_legacy_memory_summary(text)
    return _shorten_run_ids_in_text(text)


def _format_json_memory_summary(text: str, memory_kind: str) -> str:
    import json

    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return _format_json_memory_fragment(text, memory_kind)
    if not isinstance(payload, dict):
        return "Structured memory record"
    goal_key = payload.get("goal_key") or payload.get("workflow") or payload.get("path")
    if goal_key:
        return f"Skill candidate — {goal_key}"
    return "Structured memory record"


def _format_json_memory_fragment(text: str, memory_kind: str) -> str:
    if '"goal_key"' in text:
        marker = '"goal_key":'
        start = text.find(marker)
        fragment = text[start + len(marker) :].strip() if start >= 0 else ""
        if fragment.startswith('"'):
            end = fragment.find('"', 1)
            if end > 0:
                goal_key = fragment[1:end].strip()
                if goal_key:
                    return f"Skill candidate — {goal_key}"
    return f"{memory_kind.replace('_', ' ').title()} record"


def _format_legacy_memory_summary(text: str) -> str:
    parts = [part.strip() for part in text.split(";") if part.strip()]
    primary = parts[0] if parts else text
    title = None
    run_id = None
    for part in parts[1:]:
        if part.startswith("title="):
            title = part.split("=", 1)[1].strip()
        elif part.startswith("run_id="):
            run_id = part.split("=", 1)[1].strip()[:8]
    if title and title not in primary:
        line = f"{primary} — {title}"
    else:
        line = primary
    if run_id:
        line = f"{line} (run {run_id})"
    return _shorten_run_ids_in_text(line)


def _shorten_run_ids_in_text(text: str) -> str:
    marker = "run_id="
    if marker not in text:
        return text
    start = 0
    parts: list[str] = []
    while True:
        idx = text.find(marker, start)
        if idx < 0:
            parts.append(text[start:])
            break
        parts.append(text[start:idx])
        value_start = idx + len(marker)
        value_end = value_start
        while value_end < len(text) and text[value_end] not in {";", " ", ")"}:
            value_end += 1
        run_id = text[value_start:value_end].strip()
        short_id = run_id[:8] if run_id else "unknown"
        parts.append(f"run {short_id}")
        start = value_end
    return "".join(parts).replace("run_id=", "run ")


def render_artifacts(page: ArtifactSummaryPage, *, limit: int) -> str:
    lines = [
        "JARVIS v5 Artifact Browser",
        "",
        f"Total artifacts: {page.total_artifacts}",
        "",
        "Artifacts:",
    ]
    for item in page.items[: max(limit, 0)]:
        lines.append(
            f"- {item.artifact_id} [{item.operation}] {item.summary[:100]}"
        )
    if not page.items:
        lines.append("- none")
    return "\n".join(lines)


def render_preferences(page: OwnerPreferencePage, *, limit: int) -> str:
    lines = [
        "JARVIS v5 Owner Preferences",
        "",
        page.summary.summary,
        "",
        "Preferences:",
    ]
    for item in page.items[: max(limit, 0)]:
        lines.append(
            f"- {item.preference_key}={item.value} "
            f"(category={item.category}, sensitivity={item.sensitivity})"
        )
    if not page.items:
        lines.append("- none")
    return "\n".join(lines)


def render_tasks(
    tasks: CurrentTaskSummary,
    decisions: PendingDecisionSummary,
    *,
    limit: int,
) -> str:
    lines = [
        "JARVIS v5 Tasks and Decisions",
        "",
        f"Tasks: {tasks.total_tasks} (active={tasks.active_count}, pending={tasks.pending_count})",
        f"Pending decisions: {decisions.total_decisions}",
        "",
        "Current tasks:",
    ]
    lines.extend(_format_task_items(tasks, limit))
    lines.extend(["", "Pending decisions:"])
    lines.extend(_format_decision_items(decisions, limit))
    return "\n".join(lines)


def render_status(summary: SystemStatusSummary) -> str:
    warnings = ", ".join(summary.active_warnings) if summary.active_warnings else "none"
    lines = [
        "JARVIS v5 System Status",
        "",
        f"Health: {summary.health}",
        f"Status: {summary.status_label}",
        f"Summary: {summary.summary}",
        f"Warnings: {warnings}",
    ]
    if summary.health == "unknown" or (
        summary.health == "healthy" and "empty" in summary.summary.lower()
    ):
        lines.extend(["", render_fresh_store_guidance()])
    return "\n".join(lines)


def render_lifecycle_proposal(proposal: TaskLifecycleProposal) -> str:
    return "\n".join(
        [
            "JARVIS v5 Task Control Proposal",
            "",
            f"Action: {proposal.action}",
            f"Task: {proposal.task_id}",
            f"Run: {proposal.run_id or 'unknown'}",
            f"Status: {proposal.status}",
            f"Approval required: {'yes' if proposal.approval_required else 'no'}",
            f"Reason: {proposal.reason}",
            f"Requested by: {proposal.requested_by}",
            f"Summary: {proposal.summary}",
            "",
            "No execution performed. Pass --execute to apply through certified runtime.",
        ],
    )


def render_lifecycle_result(result: TaskLifecycleResult) -> str:
    return "\n".join(
        [
            "JARVIS v5 Task Control Result",
            "",
            f"Action: {result.action}",
            f"Task: {result.task_id}",
            f"Run: {result.run_id or 'unknown'}",
            f"Status: {result.status}",
            f"Executed: {'yes' if result.executed else 'no'}",
            f"Previous status: {result.previous_status or 'unknown'}",
            f"New status: {result.new_status or 'unchanged'}",
            f"Summary: {result.summary}",
        ],
    )


def _format_run_items(summary: RunHistorySummary | None, limit: int) -> list[str]:
    if summary is None or not summary.items:
        return ["- none"]
    lines = []
    for item in summary.items[: max(limit, 0)]:
        lines.append(
            f"- {item.run_id} [{item.status}] {item.summary} "
            f"(verified={str(item.verified).lower()})"
        )
    return lines


def _format_approval_items(summary: ApprovalQueueSummary | None, limit: int) -> list[str]:
    if summary is None or not summary.items:
        return ["- none"]
    lines = []
    for item in summary.items[: max(limit, 0)]:
        lines.append(
            f"- {item.proposal_id} [{item.approval_state}] "
            f"risk={item.risk_level} {item.title}"
        )
    return lines


def _format_task_items(summary: CurrentTaskSummary | None, limit: int) -> list[str]:
    if summary is None or not summary.items:
        return ["- none"]
    lines = []
    for item in summary.items[: max(limit, 0)]:
        label = item.status_label or item.status
        lines.append(f"- {item.task_id} [{label}] {item.title}")
    return lines


def _format_decision_items(summary: PendingDecisionSummary | None, limit: int) -> list[str]:
    if summary is None or not summary.items:
        return ["- none"]
    lines = []
    for item in summary.items[: max(limit, 0)]:
        lines.append(
            f"- {item.decision_id} [{item.decision_type}] {item.title}"
        )
    return lines


def _next_action(summary: DashboardSummary) -> str:
    if summary.pending_approval_count > 0:
        return "Review pending approvals."
    if summary.pending_decision_count > 0:
        return "Resolve pending decisions."
    if summary.active_task_count > 0:
        return "Monitor active tasks."
    if summary.run_count == 0:
        return "No runtime data yet; run a goal to populate history."
    return "No immediate action required."
