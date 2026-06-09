import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.contracts.approvals import ApprovalDecision, ApprovalRequest
from core.contracts.runtime import ActionRecord, GoalRequest, TaskRecord
from core.contracts.v5.approvals import ApprovalQueueItem, ApprovalQueueSummary
from core.services.approvals import ApprovalService
from core.services.autonomy_proposal_store import AutonomyProposalStore
from core.services.controlled_autonomy_service import ControlledAutonomyService
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.services.v5.approval_queue_view import ApprovalQueueViewService

GOAL = {"goal": "read_file", "path": "sample.txt"}


class V5ApprovalQueueViewTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.autonomy_store_path = self.root / "autonomy.json"
        self.approval_store_path = self.root / "approvals.json"
        self.runtime_store_path = self.root / "runtime.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def _service(self, **kwargs) -> ApprovalQueueViewService:
        defaults = {
            "autonomy_store_path": self.autonomy_store_path,
            "approval_store_path": self.approval_store_path,
            "runtime_store_path": self.runtime_store_path,
        }
        defaults.update(kwargs)
        return ApprovalQueueViewService(**defaults)

    def _autonomy_service(self):
        store = AutonomyProposalStore(self.autonomy_store_path)
        return ControlledAutonomyService(store)

    def test_empty_approval_queue_is_valid(self):
        summary = self._service().build_queue_summary()
        self.assertIsInstance(summary, ApprovalQueueSummary)
        self.assertEqual(summary.total_items, 0)
        self.assertEqual(summary.pending_count, 0)

    def test_pending_approval_records_are_indexed(self):
        service = self._autonomy_service()
        service.enable()
        proposal = service.create_proposal(
            goal_input=GOAL,
            suggestion_text="Re-read sample file",
        )
        summary = self._service().build_queue_summary()
        self.assertEqual(summary.pending_count, 1)
        self.assertEqual(summary.items[0].proposal_id, proposal["proposal_id"])
        self.assertEqual(summary.items[0].approval_state, "pending")

    def test_blocked_risky_action_appears_with_reason(self):
        store = RuntimeStore(self.runtime_store_path)
        runtime = AgentRuntime(store)
        run = runtime.submit_goal(
            GoalRequest(
                title="Risky",
                objective="write file",
                constraints=[],
                acceptance_criteria=[],
                goal_id="run-risky-1",
            ),
        )
        task = runtime.create_task(
            run.run_id,
            TaskRecord(
                run_id=run.run_id,
                title="Write file",
                description="Needs approval",
                status="pending",
                priority=1,
                depends_on=[],
                acceptance_criteria=[],
            ),
        )
        runtime.store.create_action(
            task.task_id,
            ActionRecord(
                task_id=task.task_id,
                kind="write_file",
                status="proposed",
                risk_level="destructive",
            ),
        )

        blocked = self._service().list_blocked_risky()
        self.assertEqual(len(blocked), 1)
        self.assertIn("Blocked risky action requires approval", blocked[0].summary)
        self.assertEqual(blocked[0].risk_level, "destructive")
        self.assertEqual(blocked[0].linked_run_id, run.run_id)

    def test_approved_rejected_expired_states_serialize(self):
        service = self._autonomy_service()
        service.enable()
        proposed = service.create_proposal(goal_input=GOAL, suggestion_text="Pending")
        approved = service.create_proposal(goal_input=GOAL, suggestion_text="Approved")
        rejected = service.create_proposal(goal_input=GOAL, suggestion_text="Rejected")
        expired = service.create_proposal(goal_input=GOAL, suggestion_text="Expired")
        service.approve(approved["proposal_id"], decided_by="user", rationale="ok")
        service.reject(rejected["proposal_id"], decided_by="user", rationale="no")
        service.expire(expired["proposal_id"], rationale="stale")
        executed = service.mark_executed(approved["proposal_id"], run_id="run-1")

        summary = self._service().build_queue_summary()
        states = {item.proposal_id: item.approval_state for item in summary.items}
        self.assertEqual(states[proposed["proposal_id"]], "pending")
        self.assertEqual(states[approved["proposal_id"]], "approved")
        self.assertEqual(states[rejected["proposal_id"]], "rejected")
        self.assertEqual(states[expired["proposal_id"]], "expired")

        restored = ApprovalQueueSummary.from_dict(summary.to_dict())
        executed_item = next(
            item for item in restored.items if item.proposal_id == executed["proposal_id"]
        )
        self.assertIn("Completed after approval", executed_item.summary)

    def test_risk_level_preserved(self):
        service = self._autonomy_service()
        service.enable()
        service.create_proposal(
            goal_input=GOAL,
            suggestion_text="Read only",
            risk_level="read",
        )
        item = self._service().build_queue_summary().items[0]
        self.assertEqual(item.risk_level, "read")

    def test_approval_reason_preserved(self):
        approval_service = ApprovalService(self.approval_store_path)
        approval_service.create_request(
            ApprovalRequest(
                action_id="action-1",
                requested_by="runtime",
                risk_level="local_write",
                reason="Approval required before local write",
            ),
        )
        items = self._service().build_queue_summary().items
        item = next(
            item for item in items if "Approval required before local write" in item.summary
        )
        self.assertIn("Approval required before local write", item.summary)

    def test_related_run_task_action_ids_preserved(self):
        store = RuntimeStore(self.runtime_store_path)
        runtime = AgentRuntime(store)
        run = runtime.submit_goal(
            GoalRequest(
                title="Risky",
                objective="write file",
                constraints=[],
                acceptance_criteria=[],
                goal_id="run-related-1",
            ),
        )
        task = runtime.create_task(
            run.run_id,
            TaskRecord(
                run_id=run.run_id,
                title="Write file",
                description="Needs approval",
                status="pending",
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
                risk_level="external_write",
            ),
        )
        item = self._service().list_blocked_risky()[0]
        self.assertEqual(item.linked_run_id, run.run_id)
        self.assertIn(action.action_id, item.summary)
        self.assertIn(task.task_id, item.summary)

    def test_provenance_preserved(self):
        service = self._autonomy_service()
        service.enable()
        proposal = service.create_proposal(goal_input=GOAL, suggestion_text="Track source")
        item = self._service().build_queue_summary().items[0]
        self.assertIn("autonomy_store://", item.source_reference)
        self.assertIn(proposal["proposal_id"], item.source_reference)

    def test_filtering_by_state_works(self):
        service = self._autonomy_service()
        service.enable()
        pending = service.create_proposal(goal_input=GOAL, suggestion_text="Pending")
        approved = service.create_proposal(goal_input=GOAL, suggestion_text="Approved")
        service.approve(approved["proposal_id"], decided_by="user")

        pending_summary = self._service().build_queue_summary(state_filter="pending")
        approved_summary = self._service().build_queue_summary(state_filter="approved")
        self.assertEqual(len(pending_summary.items), 1)
        self.assertEqual(pending_summary.items[0].proposal_id, pending["proposal_id"])
        self.assertEqual(len(approved_summary.items), 1)
        self.assertEqual(approved_summary.items[0].proposal_id, approved["proposal_id"])

    def test_sorting_is_stable(self):
        service = self._autonomy_service()
        service.enable()
        first = service.create_proposal(goal_input=GOAL, suggestion_text="First")
        second = service.create_proposal(goal_input=GOAL, suggestion_text="Second")
        state = json.loads(self.autonomy_store_path.read_text(encoding="utf-8"))
        for record in state["proposals"]:
            if record["proposal_id"] == first["proposal_id"]:
                record["created_at"] = "2026-01-01T00:00:00+00:00"
            if record["proposal_id"] == second["proposal_id"]:
                record["created_at"] = "2026-06-01T00:00:00+00:00"
        self.autonomy_store_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

        items = self._service().build_queue_summary(sort_newest_first=True).items
        self.assertEqual(items[0].proposal_id, second["proposal_id"])

    def test_missing_source_fails_safely(self):
        missing = self.root / "missing_autonomy.json"
        summary = self._service(autonomy_store_path=missing).build_queue_summary()
        self.assertEqual(summary.total_items, 0)

    def test_malformed_record_is_skipped_safely(self):
        self.autonomy_store_path.write_text(
            json.dumps(
                {
                    "settings": {"enabled": True},
                    "proposals": [
                        {"proposal_id": "bad"},
                        {
                            "proposal_id": "good-proposal",
                            "status": "proposed",
                            "suggestion_text": "Valid proposal",
                            "risk_level": "read",
                            "goal_input": GOAL,
                        },
                    ],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        summary = self._service().build_queue_summary()
        self.assertEqual(summary.total_items, 1)
        self.assertEqual(summary.items[0].proposal_id, "good-proposal")

    def test_service_is_read_only(self):
        service = self._autonomy_service()
        service.enable()
        service.create_proposal(goal_input=GOAL, suggestion_text="Read only view")
        original = self.autonomy_store_path.read_text(encoding="utf-8")
        self._service().build_queue_summary()
        self._service().list_pending()
        self._service().list_blocked_risky()
        self.assertEqual(self.autonomy_store_path.read_text(encoding="utf-8"), original)

    def test_no_approval_execution(self):
        autonomy = self._autonomy_service()
        autonomy.enable()
        proposal = autonomy.create_proposal(goal_input=GOAL, suggestion_text="Do not execute")
        with patch.object(
            ControlledAutonomyService,
            "approve",
            side_effect=AssertionError("approve must not be called"),
        ):
            summary = self._service().build_queue_summary()
        self.assertEqual(summary.items[0].proposal_id, proposal["proposal_id"])
        self.assertEqual(proposal["status"], "proposed")

    def test_no_memory_writes(self):
        memory_path = self.root / "memory.json"
        autonomy = self._autonomy_service()
        autonomy.enable()
        autonomy.create_proposal(goal_input=GOAL, suggestion_text="No memory")
        before_exists = memory_path.exists()
        self._service().build_queue_summary()
        self.assertEqual(memory_path.exists(), before_exists)

    def test_no_tool_execution(self):
        autonomy = self._autonomy_service()
        autonomy.enable()
        autonomy.create_proposal(goal_input=GOAL, suggestion_text="No subprocess")
        with patch("subprocess.run", side_effect=AssertionError("subprocess must not run")):
            summary = self._service().build_queue_summary()
        self.assertEqual(summary.total_items, 1)

    def test_v5_contracts_are_used(self):
        autonomy = self._autonomy_service()
        autonomy.enable()
        autonomy.create_proposal(goal_input=GOAL, suggestion_text="Contract check")
        summary = self._service().build_queue_summary()
        self.assertIsInstance(summary, ApprovalQueueSummary)
        self.assertIsInstance(summary.items[0], ApprovalQueueItem)

    def test_approval_service_denied_state_indexes(self):
        approval_service = ApprovalService(self.approval_store_path)
        request = approval_service.create_request(
            ApprovalRequest(
                action_id="action-deny-1",
                requested_by="runtime",
                risk_level="destructive",
                reason="Delete files",
            ),
        )
        approval_service.record_decision(
            ApprovalDecision(
                approval_id=request.approval_id,
                decision="rejected",
                rationale="Denied by operator",
                decided_by="operator",
            ),
        )
        item = next(
            item
            for item in self._service().build_queue_summary(state_filter="rejected").items
        )
        self.assertEqual(item.approval_state, "rejected")
        self.assertIn("Denied by operator", item.summary)


if __name__ == "__main__":
    unittest.main()
