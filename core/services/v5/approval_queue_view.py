# JARVIS v5 - APPROVAL QUEUE VIEW (Phase 3)

from __future__ import annotations

import json
from pathlib import Path

from core.contracts.approvals import ApprovalDecision
from core.contracts.runtime import ActionRecord, TaskRecord
from core.contracts.v5.approvals import ApprovalQueueItem, ApprovalQueueSummary
from core.services.action_approvals import APPROVAL_REQUIRED_RISKS
from core.services.autonomy_proposal_store import AutonomyProposalStore
from core.services.controlled_autonomy_service import ControlledAutonomyService
from core.storage.runtime_store_migrations import migrate_state

AUTONOMY_STATUS_TO_V5 = {
    ControlledAutonomyService.STATUS_PROPOSED: "pending",
    ControlledAutonomyService.STATUS_APPROVED: "approved",
    ControlledAutonomyService.STATUS_REJECTED: "rejected",
    ControlledAutonomyService.STATUS_EXPIRED: "expired",
}


class ApprovalQueueViewService:
    SERVICE_NAME = "v5_approval_queue_view"

    def __init__(
        self,
        *,
        autonomy_store_path: str | Path,
        approval_store_path: str | Path | None = None,
        runtime_store_path: str | Path | None = None,
        proposal_store: AutonomyProposalStore | None = None,
    ):
        self.autonomy_store_path = Path(autonomy_store_path)
        self.approval_store_path = (
            Path(approval_store_path) if approval_store_path is not None else None
        )
        self.runtime_store_path = (
            Path(runtime_store_path) if runtime_store_path is not None else None
        )
        self._proposal_store = proposal_store

    def build_queue_summary(
        self,
        *,
        state_filter: str | None = None,
        sort_newest_first: bool = True,
        limit: int | None = None,
    ) -> ApprovalQueueSummary:
        items, _ = self._collect_items()
        if state_filter is not None:
            items = [item for item in items if item.approval_state == state_filter]
        items = self._sort_items(items, newest_first=sort_newest_first)
        if limit is not None:
            items = items[: max(limit, 0)]
        pending_count = sum(1 for item in items if item.approval_state == "pending")
        return ApprovalQueueSummary(
            total_items=len(items),
            pending_count=pending_count,
            items=items,
        )

    def list_pending(self) -> list[ApprovalQueueItem]:
        return self.build_queue_summary(state_filter="pending").items

    def list_blocked_risky(self) -> list[ApprovalQueueItem]:
        items, _ = self._collect_items()
        blocked = [
            item
            for item in items
            if item.approval_state == "pending"
            and item.risk_level in APPROVAL_REQUIRED_RISKS
        ]
        return self._sort_items(blocked, newest_first=True)

    def _collect_items(self) -> tuple[list[ApprovalQueueItem], dict]:
        notes = {"warnings": []}
        items: list[ApprovalQueueItem] = []
        skipped_malformed = 0

        autonomy_records, autonomy_notes = self._load_autonomy_proposals()
        notes["warnings"].extend(autonomy_notes.get("warnings", []))
        if autonomy_notes.get("source_unreadable"):
            notes["source_unreadable"] = True

        for record in autonomy_records:
            item, skipped = self._item_from_autonomy_proposal(record)
            if skipped:
                skipped_malformed += 1
                continue
            items.append(item)

        if self.approval_store_path is not None:
            approval_records, approval_notes = self._load_approval_records()
            notes["warnings"].extend(approval_notes.get("warnings", []))
            for record in approval_records:
                item, skipped = self._item_from_approval_record(record)
                if skipped:
                    skipped_malformed += 1
                    continue
                items.append(item)

        if self.runtime_store_path is not None:
            runtime_records, runtime_notes = self._load_runtime_blocked_actions()
            notes["warnings"].extend(runtime_notes.get("warnings", []))
            for record in runtime_records:
                item, skipped = self._item_from_runtime_action(record)
                if skipped:
                    skipped_malformed += 1
                    continue
                items.append(item)

        if skipped_malformed:
            notes["warnings"].append(f"skipped_malformed_approval_records={skipped_malformed}")

        return items, notes

    def _load_autonomy_proposals(self) -> tuple[list[dict], dict]:
        notes = {"warnings": []}
        if self._proposal_store is not None:
            try:
                return [dict(record) for record in self._proposal_store.list_proposals()], notes
            except ValueError:
                notes["source_unreadable"] = True
                return [], notes

        if not self.autonomy_store_path.exists():
            return [], notes

        try:
            payload = json.loads(self.autonomy_store_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            notes["source_unreadable"] = True
            return [], notes

        if not isinstance(payload, dict):
            notes["source_unreadable"] = True
            notes["warnings"].append("autonomy_store_payload_not_dict")
            return [], notes

        proposals = payload.get("proposals", [])
        if not isinstance(proposals, list):
            notes["warnings"].append("autonomy_store_proposals_not_list")
            return [], notes

        return [dict(record) for record in proposals if isinstance(record, dict)], notes

    def _load_approval_records(self) -> tuple[list[dict], dict]:
        notes = {"warnings": []}
        path = self.approval_store_path
        if path is None or not path.exists():
            return [], notes

        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            notes["source_unreadable"] = True
            return [], notes

        if not isinstance(payload, dict):
            notes["source_unreadable"] = True
            return [], notes

        requests = payload.get("requests", [])
        decisions = payload.get("decisions", [])
        if not isinstance(requests, list):
            notes["warnings"].append("approval_store_requests_not_list")
            requests = []
        if not isinstance(decisions, list):
            notes["warnings"].append("approval_store_decisions_not_list")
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
        return merged, notes

    def _load_runtime_blocked_actions(self) -> tuple[list[dict], dict]:
        notes = {"warnings": []}
        path = self.runtime_store_path
        if path is None or not path.exists():
            return [], notes

        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            notes["source_unreadable"] = True
            return [], notes

        if not isinstance(payload, dict):
            notes["source_unreadable"] = True
            return [], notes

        try:
            state, _ = migrate_state(payload)
        except ValueError:
            notes["source_unreadable"] = True
            return [], notes

        tasks_by_id = {}
        for task in state.get("tasks", []):
            if isinstance(task, dict) and task.get("task_id"):
                tasks_by_id[task["task_id"]] = task

        blocked = []
        for action in state.get("actions", []):
            if not isinstance(action, dict):
                continue
            if action.get("status") != "proposed":
                continue
            risk_level = action.get("risk_level")
            if risk_level not in APPROVAL_REQUIRED_RISKS:
                continue
            task = tasks_by_id.get(action.get("task_id"), {})
            blocked.append(
                {
                    "action": action,
                    "task": task,
                },
            )
        return blocked, notes

    def _item_from_autonomy_proposal(self, record: dict) -> tuple[ApprovalQueueItem | None, bool]:
        proposal_id = record.get("proposal_id")
        status = record.get("status")
        if not isinstance(proposal_id, str) or not proposal_id.strip():
            return None, True
        if not isinstance(status, str):
            return None, True

        approval_state = AUTONOMY_STATUS_TO_V5.get(status)
        if approval_state is None:
            return None, True

        suggestion = record.get("suggestion_text") or "Autonomy proposal"
        rationale = record.get("decision_rationale") or ""
        executed = record.get("executed") is True
        summary_parts = [str(suggestion).strip()]
        if rationale:
            summary_parts.append(f"Reason: {rationale}")
        if executed:
            summary_parts.append("Completed after approval.")
        elif status == ControlledAutonomyService.STATUS_REJECTED:
            summary_parts.append("Denied by owner decision.")

        goal_input = record.get("goal_input") if isinstance(record.get("goal_input"), dict) else {}
        if goal_input.get("goal"):
            summary_parts.append(f"goal={goal_input['goal']}")
        if goal_input.get("path"):
            summary_parts.append(f"path={goal_input['path']}")

        try:
            item = ApprovalQueueItem(
                proposal_id=proposal_id,
                title=str(suggestion).strip() or proposal_id,
                approval_state=approval_state,
                risk_level=str(record.get("risk_level") or "read"),
                summary="; ".join(part for part in summary_parts if part),
                created_at=_coalesce_timestamp(record),
                approval_required=approval_state == "pending",
                linked_run_id=_optional_text(record.get("run_id")),
                source_reference=_autonomy_source_reference(self.autonomy_store_path, proposal_id),
            )
        except ValueError:
            return None, True
        return item, False

    def _item_from_approval_record(self, record: dict) -> tuple[ApprovalQueueItem | None, bool]:
        approval_id = record.get("approval_id")
        action_id = record.get("action_id")
        if not isinstance(approval_id, str) or not approval_id.strip():
            return None, True

        decision_payload = record.get("decision")
        if isinstance(decision_payload, dict):
            try:
                decision = ApprovalDecision.from_dict(decision_payload)
                approval_state = decision.decision
                rationale = decision.rationale
            except ValueError:
                return None, True
        else:
            approval_state = "pending"
            rationale = record.get("reason") or "Approval pending"

        summary = f"{record.get('reason', 'Approval request')}; action_id={action_id}; {rationale}"
        try:
            item = ApprovalQueueItem(
                proposal_id=approval_id,
                title=f"Approval for action {action_id}",
                approval_state=approval_state,
                risk_level=str(record.get("risk_level") or "read"),
                summary=summary,
                created_at=_coalesce_timestamp(record),
                approval_required=approval_state == "pending",
                linked_run_id=None,
                source_reference=_approval_source_reference(self.approval_store_path, approval_id),
            )
        except ValueError:
            return None, True
        return item, False

    def _item_from_runtime_action(self, record: dict) -> tuple[ApprovalQueueItem | None, bool]:
        action_payload = record.get("action")
        task_payload = record.get("task")
        if not isinstance(action_payload, dict):
            return None, True

        try:
            action = ActionRecord.from_dict(action_payload)
        except ValueError:
            return None, True

        task_id = action.task_id
        run_id = None
        if isinstance(task_payload, dict):
            try:
                task = TaskRecord.from_dict(task_payload)
                run_id = task.run_id
            except ValueError:
                run_id = task_payload.get("run_id")

        reason = f"Blocked risky action requires approval; action_id={action.action_id}; task_id={task_id}"
        try:
            item = ApprovalQueueItem(
                proposal_id=action.action_id,
                title=f"Blocked action {action.kind}",
                approval_state="pending",
                risk_level=action.risk_level,
                summary=reason,
                created_at=_coalesce_timestamp(action_payload),
                approval_required=True,
                linked_run_id=_optional_text(run_id),
                source_reference=_runtime_source_reference(
                    self.runtime_store_path,
                    action.action_id,
                ),
            )
        except ValueError:
            return None, True
        return item, False

    @staticmethod
    def _sort_items(items: list[ApprovalQueueItem], *, newest_first: bool) -> list[ApprovalQueueItem]:
        return sorted(
            items,
            key=lambda item: (item.created_at, item.proposal_id),
            reverse=newest_first,
        )


def _coalesce_timestamp(record: dict) -> str:
    for key in ("created_at", "decided_at", "updated_at"):
        value = record.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return "1970-01-01T00:00:00+00:00"


def _optional_text(value) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _autonomy_source_reference(store_path: Path, proposal_id: str) -> str:
    return f"autonomy_store://{store_path.as_posix()}#proposal/{proposal_id}"


def _approval_source_reference(store_path: Path | None, approval_id: str) -> str:
    return f"approval_store://{store_path.as_posix()}#request/{approval_id}"


def _runtime_source_reference(store_path: Path | None, action_id: str) -> str:
    return f"runtime_store://{store_path.as_posix()}#action/{action_id}"
