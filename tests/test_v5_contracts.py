import unittest
from unittest.mock import patch

from core.contracts.v5 import (
    ApprovalQueueItem,
    ApprovalQueueSummary,
    ArtifactSummary,
    ArtifactSummaryPage,
    CurrentTaskItem,
    CurrentTaskSummary,
    DailyAssistantOverview,
    DashboardSummary,
    MemoryInspectionItem,
    MemoryInspectionSummary,
    OwnerPreferenceSummary,
    PendingDecisionItem,
    PendingDecisionSummary,
    RunHistoryItem,
    RunHistorySummary,
    SystemStatusSummary,
)


class V5ContractsTests(unittest.TestCase):
    def test_default_dashboard_summary_is_valid(self):
        dashboard = DashboardSummary.empty()
        self.assertEqual(dashboard.run_count, 0)
        self.assertEqual(dashboard.system_health, "unknown")
        self.assertEqual(dashboard.status_label, "Empty")

    def test_dashboard_compose_combines_sub_summaries(self):
        run_history = RunHistorySummary(
            total_runs=2,
            completed_count=1,
            failed_count=1,
            pending_count=0,
            items=[
                RunHistoryItem(
                    run_id="run-1",
                    status="completed",
                    command="run-goal",
                    summary="Completed run",
                    verification_status="passed",
                    verified=True,
                    completed=True,
                )
            ],
        )
        approvals = ApprovalQueueSummary(
            total_items=1,
            pending_count=1,
            items=[
                ApprovalQueueItem(
                    proposal_id="proposal-1",
                    title="Approve read",
                    approval_state="pending",
                    risk_level="read",
                    summary="Pending approval",
                )
            ],
        )
        memory = MemoryInspectionSummary(
            total_items=1,
            items=[
                MemoryInspectionItem(
                    memory_id="mem-1",
                    memory_kind="episodic",
                    summary="Run succeeded",
                    provenance_source="memory_service",
                    provenance_reference="runtime://run/run-1",
                )
            ],
        )
        artifacts = ArtifactSummaryPage(
            total_artifacts=1,
            items=[
                ArtifactSummary(
                    artifact_id="artifact-1",
                    operation="read_file",
                    summary="Read sample.txt",
                    verification_status="passed",
                    verified=True,
                    provenance_reference="runtime://artifact/artifact-1",
                )
            ],
        )
        tasks = CurrentTaskSummary(
            total_tasks=2,
            active_count=1,
            pending_count=1,
            paused_count=0,
            completed_count=0,
            items=[
                CurrentTaskItem(
                    task_id="task-1",
                    title="Inspect repo",
                    status="active",
                    summary="Active task",
                )
            ],
        )
        pending_decisions = PendingDecisionSummary(
            total_decisions=1,
            approval_required_count=1,
            items=[
                PendingDecisionItem(
                    decision_id="decision-1",
                    decision_type="approval_required",
                    title="Approve autonomy proposal",
                    summary="Waiting for owner approval",
                    approval_required=True,
                )
            ],
        )
        dashboard = DashboardSummary.compose(
            run_history=run_history,
            approvals=approvals,
            memory=memory,
            artifacts=artifacts,
            tasks=tasks,
            pending_decisions=pending_decisions,
            system_health="healthy",
        )
        self.assertEqual(dashboard.run_count, 2)
        self.assertEqual(dashboard.pending_approval_count, 1)
        self.assertEqual(dashboard.memory_item_count, 1)
        self.assertEqual(dashboard.artifact_count, 1)
        self.assertEqual(dashboard.active_task_count, 1)
        self.assertEqual(dashboard.pending_decision_count, 1)
        self.assertEqual(dashboard.system_health, "healthy")

    def test_run_history_summary_serializes(self):
        summary = RunHistorySummary(
            total_runs=1,
            completed_count=1,
            items=[
                RunHistoryItem(
                    run_id="run-1",
                    status="completed",
                    command="run-goal",
                    summary="Done",
                )
            ],
        )
        restored = RunHistorySummary.from_dict(summary.to_dict())
        self.assertEqual(restored.total_runs, 1)
        self.assertEqual(restored.items[0].run_id, "run-1")

    def test_approval_summary_serializes(self):
        summary = ApprovalQueueSummary(
            total_items=1,
            pending_count=1,
            items=[
                ApprovalQueueItem(
                    proposal_id="proposal-1",
                    title="Approve",
                    approval_state="pending",
                    risk_level="read",
                    summary="Needs approval",
                )
            ],
        )
        restored = ApprovalQueueSummary.from_dict(summary.to_dict())
        self.assertEqual(restored.pending_count, 1)
        self.assertEqual(restored.items[0].approval_state, "pending")

    def test_memory_inspection_summary_preserves_provenance(self):
        item = MemoryInspectionItem(
            memory_id="mem-1",
            memory_kind="episodic",
            summary="Stored lesson",
            provenance_source="memory_service",
            provenance_reference="runtime://memory/mem-1",
            recall_bundle_ref="bundle-1",
        )
        restored = MemoryInspectionItem.from_dict(item.to_dict())
        self.assertEqual(restored.provenance_source, "memory_service")
        self.assertEqual(restored.provenance_reference, "runtime://memory/mem-1")
        self.assertEqual(restored.recall_bundle_ref, "bundle-1")

    def test_artifact_summary_preserves_verification_status(self):
        artifact = ArtifactSummary(
            artifact_id="artifact-1",
            operation="read_file",
            summary="Verified read",
            verification_status="passed",
            verified=True,
            provenance_reference="runtime://artifact/artifact-1",
        )
        restored = ArtifactSummary.from_dict(artifact.to_dict())
        self.assertEqual(restored.verification_status, "passed")
        self.assertTrue(restored.verified)

    def test_owner_preference_summary_is_read_only_bounded(self):
        summary = OwnerPreferenceSummary(
            preferences={
                "display_mode": "cli",
                "status_verbosity": "normal",
            },
            summary="Owner preferences snapshot",
            read_only=True,
            update_requires_approval=True,
        )
        self.assertTrue(summary.read_only)
        self.assertTrue(summary.update_requires_approval)
        with self.assertRaises(ValueError) as error:
            OwnerPreferenceSummary(
                preferences={"unsupported_key": "value"},
                summary="Invalid",
            )
        self.assertEqual(str(error.exception), "invalid_preference_key_unsupported_key")

    def test_current_task_summary_supports_task_statuses(self):
        for status in ("pending", "active", "paused", "completed"):
            item = CurrentTaskItem(
                task_id=f"task-{status}",
                title=f"Task {status}",
                status=status,
                summary=f"{status} task",
            )
            self.assertEqual(item.status, status)
        with self.assertRaises(ValueError) as error:
            CurrentTaskItem(
                task_id="task-x",
                title="Bad",
                status="running",
                summary="Invalid status",
            )
        self.assertEqual(str(error.exception), "invalid_status")

    def test_pending_decision_summary_supports_approval_required_state(self):
        summary = PendingDecisionSummary(
            total_decisions=1,
            approval_required_count=1,
            items=[
                PendingDecisionItem(
                    decision_id="decision-1",
                    decision_type="approval_required",
                    title="Approve action",
                    summary="Approval required before execution",
                    approval_required=True,
                    status_label="Approval required",
                )
            ],
        )
        restored = PendingDecisionSummary.from_dict(summary.to_dict())
        self.assertEqual(restored.approval_required_count, 1)
        self.assertTrue(restored.items[0].approval_required)

    def test_system_status_summary_supports_health_states(self):
        for health in ("healthy", "degraded", "unknown"):
            summary = SystemStatusSummary(
                health=health,
                status_label=health.title(),
                summary=f"System is {health}",
            )
            self.assertEqual(summary.health, health)
        with self.assertRaises(ValueError) as error:
            SystemStatusSummary(
                health="broken",
                status_label="Broken",
                summary="Invalid health",
            )
        self.assertEqual(str(error.exception), "invalid_health")

    def test_daily_assistant_overview_serializes(self):
        overview = DailyAssistantOverview(
            headline="Daily assistant overview",
            system_status=SystemStatusSummary(
                health="healthy",
                status_label="Healthy",
                summary="All systems nominal",
            ),
            dashboard=DashboardSummary.empty(),
            detail_summary="No pending work",
        )
        restored = DailyAssistantOverview.from_dict(overview.to_dict())
        self.assertEqual(restored.headline, "Daily assistant overview")
        self.assertEqual(restored.system_status.health, "healthy")
        self.assertEqual(restored.dashboard.run_count, 0)

    def test_contracts_have_no_file_database_or_tool_side_effects(self):
        with patch("builtins.open", side_effect=AssertionError("open must not be called")), patch(
            "subprocess.run",
            side_effect=AssertionError("subprocess must not be called"),
        ):
            dashboard = DashboardSummary.compose(
                run_history=RunHistorySummary(total_runs=1, completed_count=1),
                system_health="healthy",
            )
            payload = dashboard.to_dict()
            restored = DashboardSummary.from_dict(payload)
            overview = DailyAssistantOverview.empty()
            overview.to_dict()
            DailyAssistantOverview.from_dict(overview.to_dict())
            OwnerPreferenceSummary.empty().to_dict()
            self.assertEqual(restored.run_count, 1)

    def test_invalid_status_values_are_rejected(self):
        with self.assertRaises(ValueError) as error:
            RunHistoryItem(
                run_id="run-1",
                status="succeeded",
                command="run-goal",
                summary="Bad status",
            )
        self.assertEqual(str(error.exception), "invalid_status")


if __name__ == "__main__":
    unittest.main()
