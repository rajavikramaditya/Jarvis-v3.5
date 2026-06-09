import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.contracts.approvals import ApprovalDecision, ApprovalRequest
from core.contracts.runtime import ActionRecord, GoalRequest, TaskRecord
from core.contracts.v5.task_controls import (
    TaskLifecycleInspection,
    TaskLifecycleProposal,
    TaskLifecycleResult,
)
from core.services.approvals import ApprovalService
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.services.v5.task_decision_view import TaskDecisionViewService
from core.services.v5.task_lifecycle_controls import TaskLifecycleControlService


class V5TaskLifecycleControlsTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.runtime_store_path = self.root / "runtime.json"
        self.approvals_path = self.root / "approvals.json"
        self.memory_path = self.root / "memory.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def _service(self, **kwargs) -> TaskLifecycleControlService:
        defaults = {
            "runtime_store_path": self.runtime_store_path,
            "approvals_path": self.approvals_path,
        }
        defaults.update(kwargs)
        return TaskLifecycleControlService(**defaults)

    def _runtime(self):
        store = RuntimeStore(self.runtime_store_path)
        return AgentRuntime(store), store

    def _create_run(self, runtime: AgentRuntime, *, goal_id: str = "run-1"):
        return runtime.submit_goal(
            GoalRequest(
                title="Lifecycle task",
                objective="control task lifecycle",
                constraints=[],
                acceptance_criteria=[],
                goal_id=goal_id,
            ),
        )

    def _create_task(
        self,
        runtime: AgentRuntime,
        run_id: str,
        *,
        title: str = "Task",
        status: str = "pending",
        task_id: str | None = None,
    ) -> TaskRecord:
        payload = TaskRecord(
            run_id=run_id,
            title=title,
            description=f"{title} description",
            status=status,
            priority=1,
            depends_on=[],
            acceptance_criteria=[],
        )
        if task_id is not None:
            payload = TaskRecord(
                task_id=task_id,
                run_id=run_id,
                title=title,
                description=f"{title} description",
                status=status,
                priority=1,
                depends_on=[],
                acceptance_criteria=[],
            )
        task = runtime.create_task(run_id, payload)
        if status != "pending":
            runtime.transition_task(task.task_id, status)
        return task

    def _active_task(self):
        runtime, _ = self._runtime()
        run = self._create_run(runtime)
        task = self._create_task(runtime, run.run_id, title="Active")
        runtime.transition_task(task.task_id, "ready")
        runtime.transition_task(task.task_id, "in_progress")
        action = runtime.store.create_action(
            task.task_id,
            ActionRecord(
                task_id=task.task_id,
                kind="read_file",
                status="running",
                risk_level="read",
            ),
        )
        return runtime, run, task, action

    def _paused_task(self):
        runtime, run, task, action = self._active_task()
        runtime.pause_task(task.task_id)
        return runtime, run, task, action

    def _completed_task(self):
        runtime, run, task, action = self._active_task()
        runtime.transition_task(task.task_id, "completed")
        return runtime, run, task, action

    def test_pause_eligibility_for_active_task(self):
        _, run, task, action = self._active_task()
        inspection = self._service().inspect_pause(task.task_id)
        self.assertIsInstance(inspection, TaskLifecycleInspection)
        self.assertEqual(inspection.eligibility, "eligible")
        self.assertEqual(inspection.run_id, run.run_id)
        self.assertEqual(inspection.action_id, action.action_id)

    def test_pause_rejected_for_completed_task(self):
        _, _, task, _ = self._completed_task()
        inspection = self._service().inspect_pause(task.task_id)
        self.assertEqual(inspection.eligibility, "not_allowed")

    def test_resume_eligibility_for_paused_task(self):
        _, run, task, _ = self._paused_task()
        inspection = self._service().inspect_resume(task.task_id)
        self.assertEqual(inspection.eligibility, "eligible")
        self.assertEqual(inspection.current_status, "blocked")
        self.assertEqual(inspection.run_id, run.run_id)

    def test_resume_rejected_for_active_task(self):
        _, _, task, _ = self._active_task()
        inspection = self._service().inspect_resume(task.task_id)
        self.assertEqual(inspection.eligibility, "not_allowed")

    def test_cancel_eligibility_for_active_and_pending_task(self):
        runtime, _ = self._runtime()
        run = self._create_run(runtime, goal_id="run-active-cancel")
        active = self._create_task(runtime, run.run_id, title="Active cancel")
        runtime.transition_task(active.task_id, "ready")
        runtime.transition_task(active.task_id, "in_progress")
        pending = self._create_task(runtime, run.run_id, title="Pending cancel")

        service = self._service()
        self.assertEqual(service.inspect_cancel(active.task_id).eligibility, "eligible")
        self.assertEqual(service.inspect_cancel(pending.task_id).eligibility, "eligible")

    def test_cancel_requires_approval(self):
        _, _, task, _ = self._active_task()
        proposal = self._service().propose_cancel(
            task.task_id,
            reason="Stop work",
            requested_by="owner",
        )
        self.assertEqual(proposal.status, "approval_required")
        self.assertTrue(proposal.approval_required)

    def test_invalid_task_id_returns_not_found(self):
        inspection = self._service().inspect_pause("missing-task")
        self.assertEqual(inspection.eligibility, "not_found")
        proposal = self._service().propose_pause(
            "missing-task",
            reason="Pause",
            requested_by="owner",
        )
        self.assertEqual(proposal.status, "not_found")

    def test_unsupported_runtime_action_is_reported_honestly(self):
        _, _, task, _ = self._active_task()
        proposal = self._service().propose_pause(
            task.task_id,
            reason="Pause",
            requested_by="owner",
        )
        result = self._service(runtime_controls_enabled=False).execute_proposal(proposal)
        self.assertEqual(result.status, "unsupported")
        self.assertFalse(result.executed)

    def test_no_fake_executed_status_when_runtime_lacks_support(self):
        runtime, _, task, _ = self._active_task()
        proposal = self._service(runtime=runtime).propose_pause(
            task.task_id,
            reason="Pause",
            requested_by="owner",
        )
        with patch.object(runtime, "pause_task", side_effect=AttributeError("missing")):
            result = self._service(runtime=runtime).execute_proposal(proposal)
        self.assertEqual(result.status, "unsupported")
        self.assertFalse(result.executed)
        self.assertIsNone(result.new_status)

    def test_run_task_action_ids_preserved(self):
        _, run, task, action = self._active_task()
        proposal = self._service().propose_pause(
            task.task_id,
            reason="Pause for review",
            requested_by="owner",
        )
        self.assertEqual(proposal.run_id, run.run_id)
        self.assertEqual(proposal.action_id, action.action_id)

    def test_reason_requested_by_preserved(self):
        _, _, task, _ = self._active_task()
        proposal = self._service().propose_pause(
            task.task_id,
            reason="Operator requested pause",
            requested_by="operator-1",
        )
        self.assertEqual(proposal.reason, "Operator requested pause")
        self.assertEqual(proposal.requested_by, "operator-1")

    def test_approval_required_result_is_inspectable(self):
        _, _, task, _ = self._active_task()
        result = self._service().execute_proposal(
            self._service().propose_cancel(
                task.task_id,
                reason="Cancel runaway task",
                requested_by="owner",
            ),
        )
        self.assertIsInstance(result, TaskLifecycleResult)
        self.assertEqual(result.status, "approval_required")
        self.assertFalse(result.executed)
        self.assertIn("approved", result.summary.lower())

    def test_pause_executes_through_certified_runtime(self):
        runtime, _, task, _ = self._active_task()
        service = self._service(runtime=runtime)
        proposal = service.propose_pause(
            task.task_id,
            reason="Pause now",
            requested_by="owner",
        )
        result = service.execute_proposal(proposal)
        self.assertEqual(result.status, "executed")
        self.assertTrue(result.executed)
        self.assertEqual(result.previous_status, "in_progress")
        self.assertEqual(result.new_status, "blocked")

    def test_cancel_executes_after_approval(self):
        runtime, _, task, _ = self._active_task()
        approvals = ApprovalService(self.approvals_path)
        request = approvals.create_request(
            ApprovalRequest(
                action_id=f"cancel-{task.task_id}",
                requested_by="owner",
                risk_level="destructive",
                reason="Cancel active task",
            ),
        )
        approvals.record_decision(
            ApprovalDecision(
                approval_id=request.approval_id,
                decision="approved",
                decided_by="owner",
                rationale="Approved cancellation",
            ),
        )
        service = self._service(runtime=runtime)
        proposal = service.propose_cancel(
            task.task_id,
            reason="Cancel active task",
            requested_by="owner",
        )
        result = service.execute_proposal(proposal, approval_id=request.approval_id)
        self.assertEqual(result.status, "executed")
        self.assertTrue(result.executed)
        self.assertEqual(result.new_status, "cancelled")

    def test_task_decision_view_reflects_paused_task(self):
        runtime, _, task, _ = self._active_task()
        service = self._service(runtime=runtime)
        service.execute_proposal(
            service.propose_pause(
                task.task_id,
                reason="Pause",
                requested_by="owner",
            ),
        )
        item = next(
            entry
            for entry in TaskDecisionViewService(
                runtime_store_path=self.runtime_store_path,
            ).build_task_summary().items
            if entry.task_id == task.task_id
        )
        self.assertEqual(item.status, "paused")

    def test_no_memory_writes(self):
        _, _, task, _ = self._active_task()
        before_exists = self.memory_path.exists()
        self._service().inspect_pause(task.task_id)
        self._service().propose_pause(
            task.task_id,
            reason="Pause",
            requested_by="owner",
        )
        self.assertFalse(self.memory_path.exists() or before_exists)

    def test_no_tool_execution(self):
        _, _, task, _ = self._active_task()
        with patch("subprocess.run", side_effect=AssertionError("subprocess must not run")):
            self._service().inspect_pause(task.task_id)

    def test_no_external_calls(self):
        _, _, task, _ = self._active_task()
        with patch(
            "urllib.request.urlopen",
            side_effect=AssertionError("external call must not run"),
        ):
            self._service().inspect_pause(task.task_id)

    def test_no_hidden_runtime_mutation_on_inspect(self):
        _, _, task, _ = self._active_task()
        original = self.runtime_store_path.read_text(encoding="utf-8")
        self._service().inspect_pause(task.task_id)
        self._service().propose_pause(
            task.task_id,
            reason="Pause",
            requested_by="owner",
        )
        self.assertEqual(self.runtime_store_path.read_text(encoding="utf-8"), original)

    def test_v5_contracts_are_used(self):
        _, _, task, _ = self._active_task()
        proposal = self._service().propose_pause(
            task.task_id,
            reason="Pause",
            requested_by="owner",
        )
        restored = TaskLifecycleProposal.from_dict(proposal.to_dict())
        self.assertEqual(restored.task_id, task.task_id)

    def test_terminal_task_transition_rules_enforced(self):
        _, _, task, _ = self._completed_task()
        proposal = self._service().propose_resume(
            task.task_id,
            reason="Resume completed",
            requested_by="owner",
        )
        self.assertEqual(proposal.status, "not_allowed")
        result = self._service().execute_proposal(proposal)
        self.assertFalse(result.executed)
        self.assertEqual(result.status, "not_allowed")


if __name__ == "__main__":
    unittest.main()
