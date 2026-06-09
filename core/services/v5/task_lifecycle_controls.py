# JARVIS v5 - TASK LIFECYCLE CONTROLS (Phase 8)

from __future__ import annotations

import json
from pathlib import Path

from core.contracts.approvals import ApprovalDecision
from core.contracts.runtime import ActionRecord, TaskRecord
from core.contracts.v5.task_controls import (
    TaskLifecycleInspection,
    TaskLifecycleProposal,
    TaskLifecycleResult,
)
from core.services.approvals import ApprovalService
from core.services.runtime import AgentRuntime
from core.services.runtime_store import TASK_TRANSITIONS, RuntimeStore
from core.storage.runtime_store_migrations import migrate_state

TERMINAL_TASK_STATUSES = {"completed", "failed", "cancelled"}

ACTION_TARGETS = {
    "pause": "blocked",
    "resume": "in_progress",
    "cancel": "cancelled",
}


class TaskLifecycleControlService:
    SERVICE_NAME = "v5_task_lifecycle_controls"

    def __init__(
        self,
        *,
        runtime_store_path: str | Path,
        approvals_path: str | Path | None = None,
        runtime: AgentRuntime | None = None,
        runtime_controls_enabled: bool = True,
    ):
        self.runtime_store_path = Path(runtime_store_path)
        self.approvals_path = Path(approvals_path) if approvals_path is not None else None
        self._runtime = runtime
        self.runtime_controls_enabled = runtime_controls_enabled

    def inspect_pause(self, task_id: str) -> TaskLifecycleInspection:
        return self.inspect_control(task_id=task_id, action="pause")

    def inspect_resume(self, task_id: str) -> TaskLifecycleInspection:
        return self.inspect_control(task_id=task_id, action="resume")

    def inspect_cancel(self, task_id: str) -> TaskLifecycleInspection:
        return self.inspect_control(task_id=task_id, action="cancel")

    def inspect_control(self, *, task_id: str, action: str) -> TaskLifecycleInspection:
        context = self._load_task_context(task_id)
        if context is None:
            return TaskLifecycleInspection(
                task_id=task_id,
                action=action,
                eligibility="not_found",
                summary=f"Task {task_id} was not found.",
            )

        eligibility, summary = self._evaluate_eligibility(
            action=action,
            task=context["task"],
            action_record=context.get("primary_action"),
        )
        task = context["task"]
        target_status = ACTION_TARGETS[action]
        return TaskLifecycleInspection(
            task_id=task.task_id,
            run_id=task.run_id,
            action=action,
            eligibility=eligibility,
            current_status=task.status,
            target_status=target_status if eligibility == "eligible" else None,
            approval_required=action == "cancel" and eligibility == "eligible",
            action_id=context.get("primary_action_id"),
            summary=summary,
        )

    def propose_pause(
        self,
        task_id: str,
        *,
        reason: str,
        requested_by: str,
    ) -> TaskLifecycleProposal:
        return self.propose_control(
            task_id=task_id,
            action="pause",
            reason=reason,
            requested_by=requested_by,
        )

    def propose_resume(
        self,
        task_id: str,
        *,
        reason: str,
        requested_by: str,
    ) -> TaskLifecycleProposal:
        return self.propose_control(
            task_id=task_id,
            action="resume",
            reason=reason,
            requested_by=requested_by,
        )

    def propose_cancel(
        self,
        task_id: str,
        *,
        reason: str,
        requested_by: str,
    ) -> TaskLifecycleProposal:
        return self.propose_control(
            task_id=task_id,
            action="cancel",
            reason=reason,
            requested_by=requested_by,
        )

    def propose_control(
        self,
        *,
        task_id: str,
        action: str,
        reason: str,
        requested_by: str,
    ) -> TaskLifecycleProposal:
        inspection = self.inspect_control(task_id=task_id, action=action)
        if inspection.eligibility == "not_found":
            return TaskLifecycleProposal(
                task_id=task_id,
                run_id=None,
                action=action,
                status="not_found",
                summary=inspection.summary,
                reason=reason,
                requested_by=requested_by,
                audit_reference=f"task_control_proposal://{action}/{task_id}",
            )

        if inspection.eligibility != "eligible":
            return TaskLifecycleProposal(
                task_id=inspection.task_id,
                run_id=inspection.run_id,
                action=action,
                status="not_allowed",
                summary=inspection.summary,
                reason=reason,
                requested_by=requested_by,
                current_status=inspection.current_status,
                action_id=inspection.action_id,
                audit_reference=f"task_control_proposal://{action}/{inspection.task_id}",
            )

        if action == "cancel":
            return TaskLifecycleProposal(
                task_id=inspection.task_id,
                run_id=inspection.run_id,
                action=action,
                status="approval_required",
                summary=(
                    f"Cancel proposal for task {inspection.task_id}; "
                    "approval required before execution."
                ),
                reason=reason,
                requested_by=requested_by,
                current_status=inspection.current_status,
                target_status=inspection.target_status,
                approval_required=True,
                action_id=inspection.action_id,
                audit_reference=f"task_control_proposal://cancel/{inspection.task_id}",
            )

        return TaskLifecycleProposal(
            task_id=inspection.task_id,
            run_id=inspection.run_id,
            action=action,
            status="eligible",
            summary=f"{action.title()} proposal ready for execution via certified runtime.",
            reason=reason,
            requested_by=requested_by,
            current_status=inspection.current_status,
            target_status=inspection.target_status,
            approval_required=False,
            action_id=inspection.action_id,
            audit_reference=f"task_control_proposal://{action}/{inspection.task_id}",
        )

    def execute_proposal(
        self,
        proposal: TaskLifecycleProposal,
        *,
        approval_id: str | None = None,
    ) -> TaskLifecycleResult:
        if not isinstance(proposal, TaskLifecycleProposal):
            raise ValueError("proposal_must_be_task_lifecycle_proposal")

        base_kwargs = {
            "proposal_id": proposal.proposal_id,
            "task_id": proposal.task_id,
            "run_id": proposal.run_id,
            "action": proposal.action,
            "reason": proposal.reason,
            "requested_by": proposal.requested_by,
            "approval_id": approval_id,
            "action_id": proposal.action_id,
            "previous_status": proposal.current_status,
        }

        if proposal.status == "not_found":
            return TaskLifecycleResult(
                **base_kwargs,
                status="not_found",
                summary=proposal.summary,
                executed=False,
                audit_reference=proposal.audit_reference,
            )

        if proposal.status == "not_allowed":
            return TaskLifecycleResult(
                **base_kwargs,
                status="not_allowed",
                summary=proposal.summary,
                executed=False,
                audit_reference=proposal.audit_reference,
            )

        if proposal.status == "approval_required":
            if approval_id is None or self.approvals_path is None:
                return TaskLifecycleResult(
                    **base_kwargs,
                    status="approval_required",
                    summary="Approved decision required before cancel execution.",
                    executed=False,
                    audit_reference=proposal.audit_reference,
                )
            decision = ApprovalService(self.approvals_path).get_decision(approval_id)
            if decision is None or decision.decision != "approved":
                return TaskLifecycleResult(
                    **base_kwargs,
                    status="approval_required",
                    summary="Approved decision required before cancel execution.",
                    executed=False,
                    audit_reference=proposal.audit_reference,
                )

        if not self.runtime_controls_enabled:
            return TaskLifecycleResult(
                **base_kwargs,
                status="unsupported",
                summary=(
                    f"Runtime task {proposal.action} control is not enabled on this service."
                ),
                executed=False,
                audit_reference=proposal.audit_reference,
            )

        runtime = self._runtime_for_execution()
        if runtime is None:
            return TaskLifecycleResult(
                **base_kwargs,
                status="unsupported",
                summary="Certified runtime control boundary is not configured.",
                executed=False,
                audit_reference=proposal.audit_reference,
            )

        handler = {
            "pause": runtime.pause_task,
            "resume": runtime.resume_task,
            "cancel": runtime.cancel_task,
        }.get(proposal.action)
        if handler is None:
            return TaskLifecycleResult(
                **base_kwargs,
                status="unsupported",
                summary=f"Unsupported task control action: {proposal.action}.",
                executed=False,
                audit_reference=proposal.audit_reference,
            )

        try:
            updated = handler(proposal.task_id)
        except ValueError as error:
            message = str(error)
            if message == "unknown_task_id":
                return TaskLifecycleResult(
                    **base_kwargs,
                    status="not_found",
                    summary=f"Task {proposal.task_id} was not found at execution time.",
                    executed=False,
                    audit_reference=proposal.audit_reference,
                )
            if message == "invalid_status_transition":
                return TaskLifecycleResult(
                    **base_kwargs,
                    status="not_allowed",
                    summary="Task lifecycle transition rejected by certified runtime.",
                    executed=False,
                    audit_reference=proposal.audit_reference,
                )
            return TaskLifecycleResult(
                **base_kwargs,
                status="failed",
                summary=f"Task lifecycle control failed: {message}",
                executed=False,
                audit_reference=proposal.audit_reference,
            )
        except AttributeError:
            return TaskLifecycleResult(
                **base_kwargs,
                status="unsupported",
                summary="Certified runtime does not expose this task control action.",
                executed=False,
                audit_reference=proposal.audit_reference,
            )

        return TaskLifecycleResult(
            **base_kwargs,
            status="executed",
            summary=(
                f"Task {proposal.task_id} {proposal.action} executed via certified runtime; "
                f"status={updated.status}."
            ),
            new_status=updated.status,
            executed=True,
            audit_reference=(
                f"task_control_apply://{proposal.action}/{proposal.task_id}/"
                f"status/{updated.status}"
            ),
        )

    def _runtime_for_execution(self) -> AgentRuntime | None:
        if self._runtime is not None:
            return self._runtime
        if not self.runtime_store_path.exists():
            return None
        return AgentRuntime(RuntimeStore(self.runtime_store_path))

    def _load_task_context(self, task_id: str) -> dict | None:
        if not isinstance(task_id, str) or not task_id.strip():
            return None

        state, _ = self._load_runtime_state()
        task_record = None
        for record in state.get("tasks", []):
            if isinstance(record, dict) and record.get("task_id") == task_id:
                task_record = record
                break
        if task_record is None:
            return None

        try:
            task = TaskRecord.from_dict(task_record)
        except ValueError:
            return None

        actions = [
            record
            for record in state.get("actions", [])
            if isinstance(record, dict) and record.get("task_id") == task.task_id
        ]
        primary_action = None
        primary_action_id = None
        if actions:
            try:
                primary_action = ActionRecord.from_dict(actions[-1])
                primary_action_id = primary_action.action_id
            except ValueError:
                primary_action = None
                primary_action_id = None

        return {
            "task": task,
            "primary_action": primary_action,
            "primary_action_id": primary_action_id,
        }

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
            return _empty_runtime_state(), notes

        try:
            state, _ = migrate_state(payload)
        except ValueError:
            notes["source_unreadable"] = True
            return _empty_runtime_state(), notes

        return state, notes

    def _evaluate_eligibility(
        self,
        *,
        action: str,
        task: TaskRecord,
        action_record: ActionRecord | None,
    ) -> tuple[str, str]:
        if task.status in TERMINAL_TASK_STATUSES:
            return (
                "not_allowed",
                f"Task {task.task_id} is terminal ({task.status}); {action} is not allowed.",
            )

        target_status = ACTION_TARGETS[action]
        if not _can_transition(task.status, target_status):
            return (
                "not_allowed",
                (
                    f"Task {task.task_id} cannot {action} from runtime status "
                    f"{task.status}."
                ),
            )

        action_suffix = ""
        if action_record is not None:
            action_suffix = f"; action_id={action_record.action_id}"

        if action == "cancel":
            return (
                "eligible",
                (
                    f"Task {task.task_id} may be cancelled with approval; "
                    f"run_id={task.run_id}{action_suffix}"
                ),
            )

        return (
            "eligible",
            (
                f"Task {task.task_id} may be {action}d via certified runtime; "
                f"run_id={task.run_id}{action_suffix}"
            ),
        )


def _can_transition(current_status: str, target_status: str) -> bool:
    allowed = TASK_TRANSITIONS.get(current_status, set())
    return target_status in allowed


def _empty_runtime_state() -> dict:
    return {
        "runs": [],
        "tasks": [],
        "actions": [],
    }
