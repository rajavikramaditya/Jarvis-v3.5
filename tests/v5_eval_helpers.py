# JARVIS v5 - EVAL SUITE HELPERS (Phase 10)

from __future__ import annotations

import io
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from core.contracts.runtime import ActionRecord, GoalRequest, TaskRecord
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.services.v5.cli_surface import v5_cli_main

REQUIRED_DAILY_USE_SCENARIOS = (
    "test_scenario_1_empty_dashboard_works",
    "test_scenario_2_history_command_works",
    "test_scenario_3_approval_queue_works",
    "test_scenario_4_memory_browser_works",
    "test_scenario_5_artifact_browser_works",
    "test_scenario_6_preferences_works",
    "test_scenario_7_tasks_and_decisions_work",
    "test_scenario_8_status_works",
    "test_scenario_9_lifecycle_cancel_remains_safe",
    "test_scenario_10_json_output_works",
)

REQUIRED_EVAL_AREAS = (
    "test_eval_dashboard_overview_usability",
    "test_eval_run_history_visibility",
    "test_eval_approval_queue_visibility",
    "test_eval_memory_inspection_visibility",
    "test_eval_artifact_browser_visibility",
    "test_eval_owner_preference_visibility",
    "test_eval_current_tasks_visibility",
    "test_eval_pending_decisions_visibility",
    "test_eval_system_status_visibility",
    "test_eval_lifecycle_proposal_safety",
    "test_eval_json_output_safety",
    "test_eval_empty_missing_store_behavior",
    "test_eval_no_internal_object_dumps",
    "test_eval_v35_v4_cli_compatibility",
    "test_eval_no_uncontrolled_mutation",
)

COMMON_FORBIDDEN = (
    "Traceback",
    "DashboardSummary(",
    "RunHistoryItem(",
    "ApprovalQueueItem(",
    "MemoryInspectionItem(",
    "ArtifactSummaryItem(",
    "CurrentTaskItem(",
    "PendingDecisionItem(",
    "object at 0x",
)


class V5EvalPaths:
    def __init__(self, root: Path):
        self.root = root
        self.store_path = root / "runtime.json"
        self.memory_path = root / "memory.json"
        self.autonomy_path = root / "autonomy.json"
        self.approval_path = root / "approvals.json"

    @classmethod
    def temporary(cls) -> V5EvalPaths:
        temp = tempfile.TemporaryDirectory()
        paths = cls(Path(temp.name))
        paths._temp = temp
        return paths

    def cleanup(self) -> None:
        if hasattr(self, "_temp"):
            self._temp.cleanup()

    def cli_args(self) -> list[str]:
        return [
            "--store-path",
            str(self.store_path),
            "--memory-path",
            str(self.memory_path),
            "--autonomy-store-path",
            str(self.autonomy_path),
            "--approval-store-path",
            str(self.approval_path),
        ]


def seed_active_task(paths: V5EvalPaths):
    store = RuntimeStore(paths.store_path)
    runtime = AgentRuntime(store)
    run = runtime.submit_goal(
        GoalRequest(
            title="Active",
            objective="work",
            constraints=[],
            acceptance_criteria=[],
            goal_id="run-active-eval",
        ),
    )
    task = runtime.create_task(
        run.run_id,
        TaskRecord(
            run_id=run.run_id,
            title="Active task",
            description="Active",
            status="pending",
            priority=1,
            depends_on=[],
            acceptance_criteria=[],
        ),
    )
    runtime.transition_task(task.task_id, "ready")
    runtime.transition_task(task.task_id, "in_progress")
    runtime.store.create_action(
        task.task_id,
        ActionRecord(
            task_id=task.task_id,
            kind="read_file",
            status="running",
            risk_level="read",
        ),
    )
    return runtime, task


def run_v5_cli(*parts: str, paths: V5EvalPaths) -> tuple[int, str, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    try:
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = v5_cli_main([*parts, *paths.cli_args()])
    except SystemExit as error:
        code = int(error.code) if isinstance(error.code, int) else 1
    return code, stdout.getvalue(), stderr.getvalue()


def assert_contains_all(test_case, text: str, phrases: list[str], *, label: str = "") -> None:
    for phrase in phrases:
        test_case.assertIn(
            phrase,
            text,
            msg=f"{label} missing expected text: {phrase!r}",
        )


def assert_forbidden_all(test_case, text: str, phrases: list[str], *, label: str = "") -> None:
    for phrase in phrases:
        test_case.assertNotIn(
            phrase,
            text,
            msg=f"{label} must not contain: {phrase!r}",
        )
