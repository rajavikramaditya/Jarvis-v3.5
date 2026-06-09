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
from core.contracts.v5.tasks import CurrentTaskSummary, PendingDecisionSummary


def render_json(payload) -> str:
    if hasattr(payload, "to_dict"):
        payload = payload.to_dict()
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)


def render_dashboard(summary: DashboardSummary, *, limit: int) -> str:
    lines = [
        "JARVIS v5 Dashboard",
        "",
        f"Status: {summary.status_label} ({summary.system_health})",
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
    return "\n".join(lines)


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


def render_memory(summary: MemoryInspectionSummary, *, limit: int) -> str:
    lines = [
        "JARVIS v5 Memory Inspection",
        "",
        f"Total items: {summary.total_items}",
        "",
        "Items:",
    ]
    for item in summary.items[: max(limit, 0)]:
        lines.append(
            f"- [{item.memory_kind}] {item.summary[:120]}"
        )
    if not summary.items:
        lines.append("- none")
    return "\n".join(lines)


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
    return "\n".join(
        [
            "JARVIS v5 System Status",
            "",
            f"Health: {summary.health}",
            f"Status: {summary.status_label}",
            f"Summary: {summary.summary}",
            f"Warnings: {warnings}",
        ],
    )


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
