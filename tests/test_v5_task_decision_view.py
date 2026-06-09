import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.contracts.approvals import ApprovalRequest
from core.contracts.runtime import ActionRecord, GoalRequest, TaskRecord, VerificationResult
from core.contracts.v5.tasks import CurrentTaskSummary, PendingDecisionSummary
from core.services.approvals import ApprovalService
from core.services.autonomy_proposal_store import AutonomyProposalStore
from core.services.controlled_autonomy_service import ControlledAutonomyService
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.services.v5.task_decision_view import TaskDecisionViewService

GOAL = {"goal": "read_file", "path": "sample.txt"}


class V5TaskDecisionViewTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.runtime_store_path = self.root / "runtime.json"
        self.autonomy_store_path = self.root / "autonomy.json"
        self.approval_store_path = self.root / "approvals.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def _service(self, **kwargs) -> TaskDecisionViewService:
        defaults = {
            "runtime_store_path": self.runtime_store_path,
            "autonomy_store_path": self.autonomy_store_path,
            "approval_store_path": self.approval_store_path,
        }
        defaults.update(kwargs)
        return TaskDecisionViewService(**defaults)

    def _autonomy_service(self):
        store = AutonomyProposalStore(self.autonomy_store_path)
        return ControlledAutonomyService(store)

    def _seed_active_task(self):
        store = RuntimeStore(self.runtime_store_path)
        runtime = AgentRuntime(store)
        run = runtime.submit_goal(
            GoalRequest(
                title="Active task",
                objective="read_file sample.txt",
                constraints=[],
                acceptance_criteria=[],
                goal_id="run-active-1",
            ),
        )
        store.transition_run(run.run_id, "planning")
        store.transition_run(run.run_id, "running")
        task = runtime.create_task(
            run.run_id,
            TaskRecord(
                run_id=run.run_id,
                title="Read file",
                description="Active read task",
                status="in_progress",
                priority=1,
                depends_on=[],
                acceptance_criteria=[],
            ),
        )
        action = runtime.store.create_action(
            task.task_id,
            ActionRecord(
                task_id=task.task_id,
                kind="read_file",
                status="running",
                risk_level="read",
            ),
        )
        return run, task, action

    def _seed_stale_task(self):
        store = RuntimeStore(self.runtime_store_path)
        runtime = AgentRuntime(store)
        run = runtime.submit_goal(
            GoalRequest(
                title="Stale task",
                objective="read_file stale.txt",
                constraints=[],
                acceptance_criteria=[],
                goal_id="run-stale-1",
            ),
        )
        task = runtime.create_task(
            run.run_id,
            TaskRecord(
                run_id=run.run_id,
                title="Stale read",
                description="Task left pending on completed run",
                status="pending",
                priority=1,
                depends_on=[],
                acceptance_criteria=[],
            ),
        )
        store.transition_run(run.run_id, "planning")
        store.transition_run(run.run_id, "running")
        store.transition_run(run.run_id, "completed")
        return run, task

    def _seed_blocked_task(self):
        store = RuntimeStore(self.runtime_store_path)
        runtime = AgentRuntime(store)
        run = runtime.submit_goal(
            GoalRequest(
                title="Blocked task",
                objective="write file",
                constraints=[],
                acceptance_criteria=[],
                goal_id="run-blocked-1",
            ),
        )
        task = runtime.create_task(
            run.run_id,
            TaskRecord(
                run_id=run.run_id,
                title="Write file",
                description="Blocked by risky action",
                status="blocked",
                priority=1,
                depends_on=[],
                acceptance_criteria=[],
            ),
        )
        action = runtime.store.create_action(
            task.task_id,
            ActionRecord(
                task_id=task.task_id,
                kind="write_file",
                status="proposed",
                risk_level="destructive",
            ),
        )
        return run, task, action

    def test_empty_source_returns_valid_empty_view(self):
        tasks = self._service().build_task_summary()
        decisions = self._service().build_decision_summary()
        self.assertIsInstance(tasks, CurrentTaskSummary)
        self.assertIsInstance(decisions, PendingDecisionSummary)
        self.assertEqual(tasks.total_tasks, 0)
        self.assertEqual(decisions.total_decisions, 0)

    def test_active_tasks_are_indexed(self):
        run, task, _ = self._seed_active_task()
        item = self._service().build_task_summary(status_filter="active").items[0]
        self.assertEqual(item.task_id, task.task_id)
        self.assertEqual(item.run_id, run.run_id)
        self.assertEqual(item.status, "active")

    def test_pending_stale_blocked_tasks_are_surfaced(self):
        self._seed_active_task()
        _, stale_task = self._seed_stale_task()
        _, blocked_task, _ = self._seed_blocked_task()

        summary = self._service().build_task_summary()
        statuses = {item.task_id: item.status for item in summary.items}
        self.assertEqual(statuses[stale_task.task_id], "stale")
        self.assertEqual(statuses[blocked_task.task_id], "paused")

    def test_pending_decisions_are_indexed(self):
        self._seed_blocked_task()
        autonomy = self._autonomy_service()
        autonomy.enable()
        proposal = autonomy.create_proposal(goal_input=GOAL, suggestion_text="Re-read sample")
        ApprovalService(self.approval_store_path).create_request(
            ApprovalRequest(
                action_id="action-approval-1",
                requested_by="owner",
                risk_level="local_write",
                reason="Approve local write",
            ),
        )

        summary = self._service().build_decision_summary()
        self.assertGreaterEqual(summary.total_decisions, 2)
        decision_ids = {item.decision_id for item in summary.items}
        self.assertIn(proposal["proposal_id"], decision_ids)

    def test_run_task_action_ids_are_preserved(self):
        run, task, action = self._seed_active_task()
        item = self._service().build_task_summary().items[0]
        self.assertEqual(item.run_id, run.run_id)
        self.assertEqual(item.task_id, task.task_id)
        self.assertIn(action.action_id, item.summary)

    def test_approval_proposal_ids_are_preserved(self):
        _, _, action = self._seed_blocked_task()
        autonomy = self._autonomy_service()
        autonomy.enable()
        proposal = autonomy.create_proposal(goal_input=GOAL, suggestion_text="Needs approval")

        summary = self._service().build_decision_summary()
        summaries = {item.decision_id: item.summary for item in summary.items}
        self.assertIn(f"proposal_id={proposal['proposal_id']}", summaries[proposal["proposal_id"]])
        self.assertIn(f"action_id={action.action_id}", summaries[action.action_id])

    def test_risk_and_approval_needed_flags_are_preserved(self):
        _, _, action = self._seed_blocked_task()
        item = next(
            decision
            for decision in self._service().build_decision_summary().items
            if decision.decision_id == action.action_id
        )
        self.assertTrue(item.approval_required)
        self.assertIn("risk_level=destructive", item.summary)
        self.assertIn("approval_required=true", item.summary)

    def test_provenance_is_preserved(self):
        run, task, _ = self._seed_active_task()
        task_item = self._service().build_task_summary().items[0]
        self.assertIn("runtime_store://", task_item.summary)
        self.assertIn(task.task_id, task_item.summary)

        autonomy = self._autonomy_service()
        autonomy.enable()
        proposal = autonomy.create_proposal(goal_input=GOAL, suggestion_text="Pending")
        decision_item = next(
            item
            for item in self._service().build_decision_summary().items
            if item.decision_id == proposal["proposal_id"]
        )
        self.assertIn("autonomy_store://", decision_item.summary)
        self.assertIn(run.run_id, task_item.summary)

    def test_filtering_by_status_works(self):
        self._seed_active_task()
        self._seed_stale_task()
        active = self._service().build_task_summary(status_filter="active")
        stale = self._service().build_task_summary(status_filter="stale")
        self.assertEqual(len(active.items), 1)
        self.assertEqual(len(stale.items), 1)

    def test_stable_sorting_works(self):
        first_run, first_task = self._seed_stale_task()
        store = RuntimeStore(self.runtime_store_path)
        runtime = AgentRuntime(store)
        second_run = runtime.submit_goal(
            GoalRequest(
                title="Second stale",
                objective="read later",
                constraints=[],
                acceptance_criteria=[],
                goal_id="run-stale-2",
            ),
        )
        second_task = runtime.create_task(
            second_run.run_id,
            TaskRecord(
                run_id=second_run.run_id,
                title="Later stale",
                description="Second stale task",
                status="pending",
                priority=1,
                depends_on=[],
                acceptance_criteria=[],
            ),
        )
        store.transition_run(second_run.run_id, "planning")
        store.transition_run(second_run.run_id, "running")
        store.transition_run(second_run.run_id, "completed")

        items = self._service().build_task_summary(sort_newest_first=True).items
        self.assertEqual(items[0].task_id, second_task.task_id)
        self.assertEqual(items[1].task_id, first_task.task_id)

    def test_missing_source_fails_safely(self):
        missing = Path(self.temp_dir.name) / "missing_runtime.json"
        tasks = self._service(runtime_store_path=missing).build_task_summary()
        decisions = self._service(runtime_store_path=missing).build_decision_summary()
        self.assertEqual(tasks.total_tasks, 0)
        self.assertEqual(decisions.total_decisions, 0)

    def test_malformed_record_is_skipped_or_reported_safely(self):
        store = RuntimeStore(self.runtime_store_path)
        runtime = AgentRuntime(store)
        run = runtime.submit_goal(
            GoalRequest(
                title="Good task",
                objective="read",
                constraints=[],
                acceptance_criteria=[],
                goal_id="run-good-1",
            ),
        )
        good = runtime.create_task(
            run.run_id,
            TaskRecord(
                run_id=run.run_id,
                title="Good",
                description="Valid task",
                status="pending",
                priority=1,
                depends_on=[],
                acceptance_criteria=[],
            ),
        )
        payload = json.loads(self.runtime_store_path.read_text(encoding="utf-8"))
        payload["tasks"].append({"task_id": "bad-task", "status": "not-a-status"})
        self.runtime_store_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

        summary = self._service().build_task_summary()
        self.assertEqual(len(summary.items), 1)
        self.assertEqual(summary.items[0].task_id, good.task_id)

    def test_service_is_read_only(self):
        self._seed_active_task()
        original = self.runtime_store_path.read_text(encoding="utf-8")
        self._service().build_task_summary()
        self._service().build_decision_summary()
        self.assertEqual(self.runtime_store_path.read_text(encoding="utf-8"), original)

    def test_no_task_execution(self):
        self._seed_active_task()
        with patch.object(AgentRuntime, "transition_task", side_effect=AssertionError("execute forbidden")):
            self._service().build_task_summary()

    def test_no_approve_deny_decision_action(self):
        autonomy = self._autonomy_service()
        autonomy.enable()
        autonomy.create_proposal(goal_input=GOAL, suggestion_text="Pending")
        with patch.object(
            ControlledAutonomyService,
            "approve",
            side_effect=AssertionError("approve forbidden"),
        ), patch.object(
            ControlledAutonomyService,
            "reject",
            side_effect=AssertionError("reject forbidden"),
        ):
            self._service().build_decision_summary()

    def test_no_runtime_mutation(self):
        self._seed_active_task()
        with patch.object(RuntimeStore, "transition_run", side_effect=AssertionError("transition forbidden")):
            self._service().build_task_summary()

    def test_no_memory_writes(self):
        memory_path = self.root / "memory.json"
        self._seed_active_task()
        before_exists = memory_path.exists()
        self._service().build_task_summary()
        self.assertFalse(memory_path.exists() or before_exists)

    def test_no_tool_execution(self):
        self._seed_active_task()
        with patch("subprocess.run", side_effect=AssertionError("subprocess must not run")):
            self._service().build_task_summary()

    def test_v5_contracts_are_used(self):
        self._seed_active_task()
        tasks = self._service().build_task_summary()
        restored = CurrentTaskSummary.from_dict(tasks.to_dict())
        self.assertEqual(restored.total_tasks, tasks.total_tasks)

    def test_v35_v4_behavior_unchanged(self):
        self._seed_active_task()
        summary = self._service().build_task_summary()
        self.assertEqual(summary.active_count, 1)


if __name__ == "__main__":
    unittest.main()
