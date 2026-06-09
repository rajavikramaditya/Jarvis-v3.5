import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.contracts.artifacts import ArtifactLink, ArtifactRecord
from core.contracts.runtime import GoalRequest, ReflectionRecord, TaskRecord, VerificationResult
from core.contracts.v5.history import RunHistorySummary, RunStatusSummary
from core.contracts.v5.status import SystemStatusSummary
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.services.v5.run_history_index import RunHistoryIndexService


class V5RunHistoryIndexTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store_path = Path(self.temp_dir.name) / "lifecycle_store.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def _service(self, store_path=None) -> RunHistoryIndexService:
        return RunHistoryIndexService(store_path=store_path or self.store_path)

    def _seed_simple_history(self):
        store = RuntimeStore(self.store_path)
        runtime = AgentRuntime(store)
        goal = GoalRequest(
            title="Read sample",
            objective="read_file sample.txt",
            constraints=[],
            acceptance_criteria=["artifact verified"],
            goal_id="run-completed-1",
        )
        run = runtime.submit_goal(goal)
        store.transition_run(run.run_id, "planning")
        store.transition_run(run.run_id, "running")
        task = runtime.create_task(
            run.run_id,
            TaskRecord(
                run_id=run.run_id,
                title="Read file",
                description="Use read_file",
                status="pending",
                priority=1,
                depends_on=[],
                acceptance_criteria=["artifact verified"],
            ),
        )
        runtime.create_verification(
            VerificationResult(
                subject_kind="task",
                subject_id=task.task_id,
                overall_status="passed",
                checks=[{"name": "artifact_present", "status": "passed"}],
                evidence_ids=[],
                artifact_ids=[],
                source_ids=[],
            ),
        )
        artifact = runtime.create_artifact(
            ArtifactRecord(
                kind="report",
                uri="runtime://artifact/artifact-1",
                mime_type="text/plain",
                sha256="a" * 64,
                bytes=0,
                producer_kind="task",
                producer_id=task.task_id,
                metadata={"operation": "read_file", "path": "sample.txt"},
                retention_class="standard",
            ),
        )
        runtime.link_artifact(
            ArtifactLink(
                parent_id=run.run_id,
                child_id=artifact.artifact_id,
                relation="produced",
            ),
        )
        runtime.create_reflection(
            ReflectionRecord(
                run_id=run.run_id,
                summary="Run succeeded: read_file sample.txt",
                lessons=[],
                follow_up_actions=[],
                metadata={},
            ),
        )
        store.transition_run(run.run_id, "completed")
        return run.run_id

    def test_empty_history_returns_valid_empty_summary(self):
        summary = self._service().build_history_summary()
        self.assertIsInstance(summary, RunHistorySummary)
        self.assertEqual(summary.total_runs, 0)
        self.assertEqual(summary.items, [])

    def test_simple_history_fixture_indexes_runs(self):
        run_id = self._seed_simple_history()
        summary = self._service().build_history_summary()
        self.assertEqual(summary.total_runs, 1)
        self.assertEqual(summary.completed_count, 1)
        self.assertEqual(summary.items[0].run_id, run_id)

    def test_run_summaries_serialize_correctly(self):
        self._seed_simple_history()
        summary = self._service().build_history_summary()
        restored = RunHistorySummary.from_dict(summary.to_dict())
        self.assertEqual(restored.total_runs, summary.total_runs)
        self.assertEqual(restored.items[0].summary, summary.items[0].summary)

    def test_status_summary_is_produced(self):
        run_id = self._seed_simple_history()
        status = self._service().build_run_status_summary(run_id)
        self.assertIsInstance(status, RunStatusSummary)
        self.assertEqual(status.run_id, run_id)
        self.assertEqual(status.status, "completed")

    def test_verification_status_is_preserved(self):
        self._seed_simple_history()
        summary = self._service().build_history_summary()
        self.assertEqual(summary.items[0].verification_status, "passed")
        self.assertTrue(summary.items[0].verified)

    def test_provenance_source_reference_is_preserved(self):
        run_id = self._seed_simple_history()
        summary = self._service().build_history_summary()
        self.assertIn("runtime_store://", summary.items[0].source_reference)
        self.assertIn(run_id, summary.items[0].source_reference)

    def test_filtering_by_status_works(self):
        self._seed_simple_history()
        store = RuntimeStore(self.store_path)
        failed_goal = GoalRequest(
            title="Fail case",
            objective="fail goal",
            constraints=[],
            acceptance_criteria=[],
            goal_id="run-failed-1",
        )
        failed_run = store.create_run(failed_goal)
        store.transition_run(failed_run.run_id, "planning")
        store.transition_run(failed_run.run_id, "running")
        store.transition_run(failed_run.run_id, "failed")

        completed = self._service().build_history_summary(status_filter="completed")
        failed = self._service().build_history_summary(status_filter="failed")
        self.assertEqual(completed.total_runs, 1)
        self.assertEqual(failed.total_runs, 1)

    def test_sorting_by_timestamp_works(self):
        store = RuntimeStore(self.store_path)
        older = store.create_run(
            GoalRequest(
                title="Older",
                objective="older run",
                constraints=[],
                acceptance_criteria=[],
                goal_id="run-older",
            ),
        )
        newer = store.create_run(
            GoalRequest(
                title="Newer",
                objective="newer run",
                constraints=[],
                acceptance_criteria=[],
                goal_id="run-newer",
            ),
        )
        state = store._read_state()
        for record in state["runs"]:
            if record["run_id"] == older.run_id:
                record["created_at"] = "2026-01-01T00:00:00+00:00"
                record["updated_at"] = "2026-01-01T00:00:00+00:00"
            if record["run_id"] == newer.run_id:
                record["created_at"] = "2026-06-01T00:00:00+00:00"
                record["updated_at"] = "2026-06-01T00:00:00+00:00"
        store._write_state(state)

        summary = self._service().build_history_summary(sort_newest_first=True)
        self.assertEqual(summary.items[0].run_id, newer.run_id)

    def test_missing_source_fails_safely(self):
        missing_path = Path(self.temp_dir.name) / "missing_store.json"
        summary = self._service(missing_path).build_history_summary()
        status = self._service(missing_path).build_system_status_summary()
        self.assertEqual(summary.total_runs, 0)
        self.assertEqual(status.health, "unknown")

    def test_malformed_record_is_skipped_safely(self):
        self.store_path.write_text(
            json.dumps(
                {
                    "schema_version": 2,
                    "storage_backend": "json",
                    "runs": [
                        {"run_id": "bad-run", "status": "completed"},
                        {
                            "run_id": "good-run",
                            "title": "Good",
                            "objective": "valid objective",
                            "status": "completed",
                            "created_at": "2026-06-09T00:00:00+00:00",
                            "updated_at": "2026-06-09T00:00:00+00:00",
                        },
                    ],
                    "plans": [],
                    "tasks": [],
                    "actions": [],
                    "verifications": [],
                    "artifacts": [],
                    "artifact_links": [],
                    "artifact_manifests": [],
                    "reflections": [],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        summary = self._service().build_history_summary()
        status = self._service().build_system_status_summary()
        self.assertEqual(summary.total_runs, 1)
        self.assertEqual(summary.items[0].run_id, "good-run")
        self.assertTrue(any("skipped_malformed" in warning for warning in status.active_warnings))

    def test_service_is_read_only(self):
        self._seed_simple_history()
        store = RuntimeStore(self.store_path)
        original_state = json.loads(self.store_path.read_text(encoding="utf-8"))
        service = self._service()
        service.build_history_summary()
        service.build_system_status_summary()
        service.build_run_status_summary("run-completed-1")
        self.assertEqual(json.loads(self.store_path.read_text(encoding="utf-8")), original_state)
        self.assertIsNotNone(store.get_run("run-completed-1"))

    def test_no_memory_writes(self):
        memory_path = Path(self.temp_dir.name) / "memory_store.json"
        self._seed_simple_history()
        before_exists = memory_path.exists()
        summary = self._service().build_history_summary()
        self.assertEqual(summary.total_runs, 1)
        self.assertEqual(memory_path.exists(), before_exists)

    def test_no_tool_execution(self):
        self._seed_simple_history()
        with patch("subprocess.run", side_effect=AssertionError("subprocess must not run")):
            summary = self._service().build_history_summary()
            status = self._service().build_system_status_summary()
        self.assertEqual(summary.total_runs, 1)
        self.assertIsInstance(status, SystemStatusSummary)

    def test_existing_v5_contracts_are_used(self):
        self._seed_simple_history()
        summary = self._service().build_history_summary()
        status = self._service().build_system_status_summary()
        run_status = self._service().build_run_status_summary("run-completed-1")
        self.assertIsInstance(summary, RunHistorySummary)
        self.assertIsInstance(status, SystemStatusSummary)
        self.assertIsInstance(run_status, RunStatusSummary)

    def test_unreadable_source_fails_safely(self):
        self.store_path.write_text("{not-json", encoding="utf-8")
        summary = self._service().build_history_summary()
        status = self._service().build_system_status_summary()
        self.assertEqual(summary.total_runs, 0)
        self.assertEqual(status.health, "degraded")


if __name__ == "__main__":
    unittest.main()
