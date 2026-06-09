# JARVIS v5 - CURRENT TASK AND PENDING DECISION VIEW (Phase 7)

from __future__ import annotations

import json
from pathlib import Path

from core.contracts.approvals import ApprovalDecision
from core.contracts.runtime import ActionRecord, TaskRecord, VerificationResult
from core.contracts.v5.tasks import (
    CurrentTaskItem,
    CurrentTaskSummary,
    PendingDecisionItem,
    PendingDecisionSummary,
)
from core.services.action_approvals import APPROVAL_REQUIRED_RISKS
from core.services.controlled_autonomy_service import ControlledAutonomyService
from core.storage.runtime_store_migrations import migrate_state

TERMINAL_RUN_STATUSES = {"completed", "failed", "cancelled"}
NON_TERMINAL_TASK_STATUSES = {"pending", "ready", "in_progress", "blocked"}
ACTIVE_RUN_STATUSES = {"pending", "planning", "running", "blocked"}

V35_TO_V5_TASK_STATUS = {
    "pending": "pending",
    "ready": "active",
    "in_progress": "active",
    "blocked": "paused",
    "completed": "completed",
    "failed": "stale",
    "cancelled": "cancelled",
}

AUTONOMY_STATUS_TO_PENDING = {
    ControlledAutonomyService.STATUS_PROPOSED: True,
    ControlledAutonomyService.STATUS_APPROVED: False,
    ControlledAutonomyService.STATUS_REJECTED: False,
    ControlledAutonomyService.STATUS_EXPIRED: False,
}


class TaskDecisionViewService:
    SERVICE_NAME = "v5_task_decision_view"

    def __init__(
        self,
        *,
        runtime_store_path: str | Path,
        autonomy_store_path: str | Path | None = None,
        approval_store_path: str | Path | None = None,
    ):
        self.runtime_store_path = Path(runtime_store_path)
        self.autonomy_store_path = (
            Path(autonomy_store_path) if autonomy_store_path is not None else None
        )
        self.approval_store_path = (
            Path(approval_store_path) if approval_store_path is not None else None
        )

    def build_task_summary(
        self,
        *,
        status_filter: str | None = None,
        sort_newest_first: bool = True,
        limit: int | None = None,
    ) -> CurrentTaskSummary:
        state, load_notes = self._load_runtime_state()
        runs_by_id = _index_records(state.get("runs", []), "run_id")
        actions_by_task = _index_actions_by_task(state.get("actions", []))
        items: list[CurrentTaskItem] = []
        skipped_malformed = 0

        for record in state.get("tasks", []):
            item, skipped = self._build_task_item(
                record,
                runs_by_id=runs_by_id,
                actions_by_task=actions_by_task,
            )
            if skipped:
                skipped_malformed += 1
                continue
            if status_filter is not None and item.status != status_filter:
                continue
            items.append(item)

        if skipped_malformed:
            load_notes.setdefault("warnings", []).append(
                f"skipped_malformed_task_records={skipped_malformed}",
            )

        items = _sort_task_items(items, runs_by_id=runs_by_id, newest_first=sort_newest_first)
        if limit is not None:
            items = items[: max(limit, 0)]

        return CurrentTaskSummary(
            total_tasks=len(items),
            active_count=sum(1 for item in items if item.status == "active"),
            pending_count=sum(1 for item in items if item.status == "pending"),
            paused_count=sum(1 for item in items if item.status == "paused"),
            completed_count=sum(1 for item in items if item.status == "completed"),
            items=items,
        )

    def build_decision_summary(
        self,
        *,
        decision_type_filter: str | None = None,
        sort_newest_first: bool = True,
        limit: int | None = None,
    ) -> PendingDecisionSummary:
        state, _ = self._load_runtime_state()
        runs_by_id = _index_records(state.get("runs", []), "run_id")
        tasks_by_id = _index_records(state.get("tasks", []), "task_id")
        items: list[PendingDecisionItem] = []
        skipped_malformed = 0

        for item, skipped in self._collect_runtime_decisions(
            state,
            runs_by_id=runs_by_id,
            tasks_by_id=tasks_by_id,
        ):
            if skipped:
                skipped_malformed += 1
                continue
            if item is None:
                continue
            items.append(item)

        for record in self._load_autonomy_proposals():
            item, skipped = self._decision_from_autonomy_proposal(record)
            if skipped:
                skipped_malformed += 1
                continue
            if item is None:
                continue
            items.append(item)

        for record in self._load_approval_records():
            item, skipped = self._decision_from_approval_record(record)
            if skipped:
                skipped_malformed += 1
                continue
            if item is None:
                continue
            items.append(item)

        if decision_type_filter is not None:
            items = [item for item in items if item.decision_type == decision_type_filter]

        items = _sort_decision_items(items, newest_first=sort_newest_first)
        if limit is not None:
            items = items[: max(limit, 0)]

        return PendingDecisionSummary(
            total_decisions=len(items),
            approval_required_count=sum(1 for item in items if item.approval_required),
            items=items,
        )

    def _load_runtime_state(self) -> tuple[dict, dict]:
        notes: dict = {"warnings": []}
        if not self.runtime_store_path.exists():
            notes["source_missing"] = True
            return _empty_runtime_state(), notes

        try:
            payload = json.loads(self.runtime_store_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            notes["source_unreadable"] = True
            return _empty_runtime_state(), notes

        if not isinstance(payload, dict):
            notes["source_unreadable"] = True
            notes["warnings"].append("runtime_store_payload_not_dict")
            return _empty_runtime_state(), notes

        try:
            state, _ = migrate_state(payload)
        except ValueError:
            notes["source_unreadable"] = True
            return _empty_runtime_state(), notes

        return state, notes

    def _build_task_item(
        self,
        record: dict,
        *,
        runs_by_id: dict[str, dict],
        actions_by_task: dict[str, list[dict]],
    ) -> tuple[CurrentTaskItem | None, bool]:
        try:
            task = TaskRecord.from_dict(record)
        except ValueError:
            return None, True

        run = runs_by_id.get(task.run_id, {})
        run_status = run.get("status") if isinstance(run, dict) else None
        v5_status, status_label = _resolve_task_status(task, run_status)
        actions = actions_by_task.get(task.task_id, [])
        action_ids = [
            action.get("action_id")
            for action in actions
            if isinstance(action, dict) and action.get("action_id")
        ]
        blocked_actions = [
            action
            for action in actions
            if isinstance(action, dict)
            and action.get("status") == "proposed"
            and action.get("risk_level") in APPROVAL_REQUIRED_RISKS
        ]
        if blocked_actions and v5_status in {"pending", "active", "paused"}:
            status_label = status_label or "Blocked"
            if v5_status == "active":
                v5_status = "paused"

        summary_parts = [
            task.description,
            f"run_id={task.run_id}",
            f"runtime_status={task.status}",
            f"provenance={_runtime_task_reference(self.runtime_store_path, task.task_id)}",
        ]
        if action_ids:
            summary_parts.append(f"action_ids={','.join(action_ids)}")
        if blocked_actions:
            summary_parts.append("approval_needed=true")
            proposal_ids = [
                action.get("action_id")
                for action in blocked_actions
                if action.get("action_id")
            ]
            if proposal_ids:
                summary_parts.append(f"proposal_ids={','.join(proposal_ids)}")

        created_at = run.get("updated_at") if isinstance(run, dict) else None
        if not isinstance(created_at, str) or not created_at.strip():
            created_at = run.get("created_at") if isinstance(run, dict) else None
        if not isinstance(created_at, str) or not created_at.strip():
            created_at = _fallback_timestamp()

        try:
            item = CurrentTaskItem(
                task_id=task.task_id,
                title=task.title,
                status=v5_status,
                summary="; ".join(part for part in summary_parts if part),
                created_at=created_at,
                run_id=task.run_id,
                status_label=status_label,
            )
        except ValueError:
            return None, True
        return item, False

    def _collect_runtime_decisions(
        self,
        state: dict,
        *,
        runs_by_id: dict[str, dict],
        tasks_by_id: dict[str, dict],
    ) -> list[tuple[PendingDecisionItem | None, bool]]:
        results: list[tuple[PendingDecisionItem | None, bool]] = []

        for action in state.get("actions", []):
            item, skipped = self._decision_from_runtime_action(
                action,
                tasks_by_id=tasks_by_id,
                runs_by_id=runs_by_id,
            )
            results.append((item, skipped))

        for verification in state.get("verifications", []):
            item, skipped = self._decision_from_verification(
                verification,
                tasks_by_id=tasks_by_id,
                runs_by_id=runs_by_id,
            )
            results.append((item, skipped))

        for plan in state.get("plans", []):
            item, skipped = self._decision_from_plan(
                plan,
                runs_by_id=runs_by_id,
            )
            results.append((item, skipped))

        return results

    def _decision_from_runtime_action(
        self,
        record: dict,
        *,
        tasks_by_id: dict[str, dict],
        runs_by_id: dict[str, dict],
    ) -> tuple[PendingDecisionItem | None, bool]:
        if not isinstance(record, dict):
            return None, True
        try:
            action = ActionRecord.from_dict(record)
        except ValueError:
            return None, True

        if action.status != "proposed" or action.risk_level not in APPROVAL_REQUIRED_RISKS:
            return None, False

        task = tasks_by_id.get(action.task_id, {})
        run_id = task.get("run_id") if isinstance(task, dict) else None
        summary_parts = [
            f"Blocked risky action requires approval before execution.",
            f"action_id={action.action_id}",
            f"task_id={action.task_id}",
            f"risk_level={action.risk_level}",
            f"approval_required=true",
            f"provenance={_runtime_action_reference(self.runtime_store_path, action.action_id)}",
        ]
        if isinstance(run_id, str):
            summary_parts.append(f"run_id={run_id}")

        try:
            item = PendingDecisionItem(
                decision_id=action.action_id,
                decision_type="approval_required",
                title=f"Approve action {action.kind}",
                summary="; ".join(summary_parts),
                approval_required=True,
                created_at=action.created_at,
                linked_run_id=run_id if isinstance(run_id, str) else None,
                status_label="Approval required",
            )
        except ValueError:
            return None, True
        return item, False

    def _decision_from_verification(
        self,
        record: dict,
        *,
        tasks_by_id: dict[str, dict],
        runs_by_id: dict[str, dict],
    ) -> tuple[PendingDecisionItem | None, bool]:
        if not isinstance(record, dict):
            return None, True
        try:
            verification = VerificationResult.from_dict(record)
        except ValueError:
            return None, True

        if verification.overall_status != "pending":
            return None, False

        run_id = None
        if verification.subject_kind == "task":
            task = tasks_by_id.get(verification.subject_id, {})
            if isinstance(task, dict):
                run_id = task.get("run_id")
        elif verification.subject_kind == "run":
            run_id = verification.subject_id

        if isinstance(run_id, str):
            run = runs_by_id.get(run_id, {})
            if isinstance(run, dict) and run.get("status") in TERMINAL_RUN_STATUSES:
                return None, False

        summary_parts = [
            f"Verification pending for {verification.subject_kind} {verification.subject_id}.",
            f"verification_id={verification.verification_id}",
            f"provenance={_runtime_verification_reference(self.runtime_store_path, verification.verification_id)}",
        ]
        if isinstance(run_id, str):
            summary_parts.append(f"run_id={run_id}")

        try:
            item = PendingDecisionItem(
                decision_id=verification.verification_id,
                decision_type="verification_wait",
                title="Verification pending",
                summary="; ".join(summary_parts),
                approval_required=False,
                linked_run_id=run_id if isinstance(run_id, str) else None,
                status_label="Verification wait",
            )
        except ValueError:
            return None, True
        return item, False

    def _decision_from_plan(
        self,
        record: dict,
        *,
        runs_by_id: dict[str, dict],
    ) -> tuple[PendingDecisionItem | None, bool]:
        if not isinstance(record, dict):
            return None, True

        run_id = record.get("run_id")
        open_questions = record.get("open_questions")
        if not isinstance(run_id, str) or not run_id.strip():
            return None, True
        if not isinstance(open_questions, list) or not open_questions:
            return None, False

        run = runs_by_id.get(run_id, {})
        run_status = run.get("status") if isinstance(run, dict) else None
        if run_status not in ACTIVE_RUN_STATUSES:
            return None, False

        plan_id = record.get("plan_id") or run_id
        questions = [str(question).strip() for question in open_questions if str(question).strip()]
        if not questions:
            return None, False

        summary_parts = [
            f"Plan has unresolved questions: {' | '.join(questions)}",
            f"plan_id={plan_id}",
            f"run_id={run_id}",
            f"provenance={_runtime_plan_reference(self.runtime_store_path, plan_id)}",
        ]
        try:
            item = PendingDecisionItem(
                decision_id=str(plan_id),
                decision_type="clarification_required",
                title="Clarification required",
                summary="; ".join(summary_parts),
                approval_required=False,
                linked_run_id=run_id,
                status_label="Clarification required",
            )
        except ValueError:
            return None, True
        return item, False

    def _load_autonomy_proposals(self) -> list[dict]:
        if self.autonomy_store_path is None or not self.autonomy_store_path.exists():
            return []

        try:
            payload = json.loads(self.autonomy_store_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []

        if not isinstance(payload, dict):
            return []

        proposals = payload.get("proposals", [])
        if not isinstance(proposals, list):
            return []

        return [dict(record) for record in proposals if isinstance(record, dict)]

    def _decision_from_autonomy_proposal(
        self,
        record: dict,
    ) -> tuple[PendingDecisionItem | None, bool]:
        proposal_id = record.get("proposal_id")
        status = record.get("status")
        if not isinstance(proposal_id, str) or not proposal_id.strip():
            return None, True
        if not isinstance(status, str):
            return None, True
        if not AUTONOMY_STATUS_TO_PENDING.get(status, False):
            return None, False

        suggestion = record.get("suggestion_text") or "Autonomy proposal"
        risk_level = str(record.get("risk_level") or "read")
        summary_parts = [
            str(suggestion).strip() or proposal_id,
            f"proposal_id={proposal_id}",
            f"risk_level={risk_level}",
            f"approval_required=true",
        ]
        if self.autonomy_store_path is not None:
            summary_parts.append(
                f"provenance={_autonomy_source_reference(self.autonomy_store_path, proposal_id)}",
            )

        try:
            item = PendingDecisionItem(
                decision_id=proposal_id,
                decision_type="approval_required",
                title=str(suggestion).strip() or proposal_id,
                summary="; ".join(part for part in summary_parts if part),
                approval_required=True,
                created_at=_coalesce_timestamp(record),
                linked_run_id=_optional_text(record.get("run_id")),
                status_label="Approval required",
            )
        except ValueError:
            return None, True
        return item, False

    def _load_approval_records(self) -> list[dict]:
        if self.approval_store_path is None or not self.approval_store_path.exists():
            return []

        try:
            payload = json.loads(self.approval_store_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []

        if not isinstance(payload, dict):
            return []

        requests = payload.get("requests", [])
        decisions = payload.get("decisions", [])
        if not isinstance(requests, list):
            return []
        if not isinstance(decisions, list):
            decisions = []

        latest_decisions = {}
        for decision in decisions:
            if isinstance(decision, dict) and decision.get("approval_id"):
                latest_decisions[decision["approval_id"]] = decision

        merged = []
        for request in requests:
            if not isinstance(request, dict):
                continue
            record = dict(request)
            decision = latest_decisions.get(record.get("approval_id"))
            if isinstance(decision, dict):
                record["decision"] = decision
            merged.append(record)
        return merged

    def _decision_from_approval_record(
        self,
        record: dict,
    ) -> tuple[PendingDecisionItem | None, bool]:
        approval_id = record.get("approval_id")
        action_id = record.get("action_id")
        if not isinstance(approval_id, str) or not approval_id.strip():
            return None, True

        decision_payload = record.get("decision")
        if isinstance(decision_payload, dict):
            try:
                decision = ApprovalDecision.from_dict(decision_payload)
            except ValueError:
                return None, True
            if decision.decision in {"approved", "rejected", "expired"}:
                return None, False
            rationale = decision.rationale
        else:
            rationale = record.get("reason") or "Approval pending"

        risk_level = str(record.get("risk_level") or "read")
        summary_parts = [
            record.get("reason") or "Approval request",
            f"approval_id={approval_id}",
            f"action_id={action_id}",
            f"proposal_id={approval_id}",
            f"risk_level={risk_level}",
            f"approval_required=true",
            rationale,
        ]
        if self.approval_store_path is not None:
            summary_parts.append(
                f"provenance={_approval_source_reference(self.approval_store_path, approval_id)}",
            )

        try:
            item = PendingDecisionItem(
                decision_id=approval_id,
                decision_type="approval_required",
                title=f"Approval for action {action_id}",
                summary="; ".join(str(part) for part in summary_parts if part),
                approval_required=True,
                created_at=_coalesce_timestamp(record),
                status_label="Approval required",
            )
        except ValueError:
            return None, True
        return item, False


def _resolve_task_status(task: TaskRecord, run_status: str | None) -> tuple[str, str | None]:
    if isinstance(run_status, str) and run_status in TERMINAL_RUN_STATUSES:
        if task.status in NON_TERMINAL_TASK_STATUSES:
            return "stale", "Stale on terminal run"

    if task.status == "blocked":
        return "paused", "Blocked"

    v5_status = V35_TO_V5_TASK_STATUS.get(task.status, "pending")
    status_label = None
    if v5_status == "active":
        status_label = "Active"
    elif v5_status == "pending":
        status_label = "Pending"
    elif v5_status == "paused":
        status_label = "Paused"
    elif v5_status == "stale":
        status_label = "Stale"
    return v5_status, status_label


def _index_records(records: list, key: str) -> dict[str, dict]:
    indexed: dict[str, dict] = {}
    for record in records:
        if isinstance(record, dict) and record.get(key):
            indexed[record[key]] = record
    return indexed


def _index_actions_by_task(records: list) -> dict[str, list[dict]]:
    indexed: dict[str, list[dict]] = {}
    for record in records:
        if not isinstance(record, dict):
            continue
        task_id = record.get("task_id")
        if not isinstance(task_id, str):
            continue
        indexed.setdefault(task_id, []).append(record)
    return indexed


def _sort_task_items(
    items: list[CurrentTaskItem],
    *,
    runs_by_id: dict[str, dict],
    newest_first: bool,
) -> list[CurrentTaskItem]:
    def sort_key(item: CurrentTaskItem):
        run = runs_by_id.get(item.run_id or "", {})
        timestamp = run.get("updated_at") if isinstance(run, dict) else item.created_at
        if not isinstance(timestamp, str):
            timestamp = item.created_at
        return (timestamp, item.task_id)

    return sorted(items, key=sort_key, reverse=newest_first)


def _sort_decision_items(items: list[PendingDecisionItem], *, newest_first: bool) -> list[PendingDecisionItem]:
    return sorted(items, key=lambda item: (item.created_at, item.decision_id), reverse=newest_first)


def _empty_runtime_state() -> dict:
    return {
        "runs": [],
        "tasks": [],
        "actions": [],
        "verifications": [],
        "plans": [],
    }


def _runtime_task_reference(store_path: Path, task_id: str) -> str:
    return f"runtime_store://{store_path.as_posix()}#task/{task_id}"


def _runtime_action_reference(store_path: Path, action_id: str) -> str:
    return f"runtime_store://{store_path.as_posix()}#action/{action_id}"


def _runtime_verification_reference(store_path: Path, verification_id: str) -> str:
    return f"runtime_store://{store_path.as_posix()}#verification/{verification_id}"


def _runtime_plan_reference(store_path: Path, plan_id: str) -> str:
    return f"runtime_store://{store_path.as_posix()}#plan/{plan_id}"


def _autonomy_source_reference(store_path: Path, proposal_id: str) -> str:
    return f"autonomy_store://{store_path.as_posix()}#proposal/{proposal_id}"


def _approval_source_reference(store_path: Path, approval_id: str) -> str:
    return f"approval_store://{store_path.as_posix()}#approval/{approval_id}"


def _coalesce_timestamp(record: dict) -> str:
    for key in ("created_at", "updated_at", "decided_at"):
        value = record.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return _fallback_timestamp()


def _fallback_timestamp() -> str:
    from core.contracts.v5._validators import now_iso

    return now_iso()


def _optional_text(value) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None
