import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.contracts.artifacts import ArtifactLink, ArtifactRecord
from core.contracts.runtime import ActionRecord, GoalRequest, TaskRecord, VerificationResult
from core.contracts.v5.artifacts import ArtifactSummary, ArtifactSummaryPage
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.services.v5.artifact_browser_view import ArtifactBrowserViewService


class V5ArtifactBrowserViewTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store_path = Path(self.temp_dir.name) / "runtime_store.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def _service(self) -> ArtifactBrowserViewService:
        return ArtifactBrowserViewService(runtime_store_path=self.store_path)

    def _seed_artifact_fixture(self):
        store = RuntimeStore(self.store_path)
        runtime = AgentRuntime(store)
        run = runtime.submit_goal(
            GoalRequest(
                title="Read sample",
                objective="read_file sample.txt",
                constraints=[],
                acceptance_criteria=[],
                goal_id="run-artifact-1",
            ),
        )
        task = runtime.create_task(
            run.run_id,
            TaskRecord(
                run_id=run.run_id,
                title="Read file",
                description="Use read_file",
                status="pending",
                priority=1,
                depends_on=[],
                acceptance_criteria=[],
            ),
        )
        action = store.create_action(
            task.task_id,
            ActionRecord(
                task_id=task.task_id,
                kind="read_file",
                status="completed",
                risk_level="read",
            ),
        )
        artifact = runtime.create_artifact(
            ArtifactRecord(
                kind="report",
                uri="runtime://artifact/artifact-1",
                mime_type="text/plain",
                sha256="a" * 64,
                bytes=12,
                producer_kind="task",
                producer_id=task.task_id,
                metadata={"operation": "read_file", "path": "sample.txt"},
                retention_class="standard",
                created_at="2026-06-01T00:00:00+00:00",
            ),
        )
        runtime.link_artifact(
            ArtifactLink(
                parent_id=run.run_id,
                child_id=artifact.artifact_id,
                relation="produced",
            ),
        )
        runtime.create_verification(
            VerificationResult(
                subject_kind="task",
                subject_id=task.task_id,
                overall_status="passed",
                checks=[{"name": "artifact_present", "status": "passed"}],
                evidence_ids=[],
                artifact_ids=[artifact.artifact_id],
                source_ids=[],
            ),
        )
        return run, task, action, artifact

    def test_empty_artifact_source_returns_valid_empty_summary(self):
        page = self._service().build_summary_page()
        self.assertIsInstance(page, ArtifactSummaryPage)
        self.assertEqual(page.total_artifacts, 0)

    def test_artifact_records_are_indexed_into_v5_contracts(self):
        self._seed_artifact_fixture()
        page = self._service().build_summary_page()
        self.assertEqual(page.total_artifacts, 1)
        self.assertIsInstance(page.items[0], ArtifactSummary)

    def test_artifact_id_name_type_reference_preserved(self):
        _, _, _, artifact = self._seed_artifact_fixture()
        item = self._service().build_summary_page().items[0]
        self.assertEqual(item.artifact_id, artifact.artifact_id)
        self.assertEqual(item.operation, "read_file")
        self.assertEqual(item.path, "sample.txt")
        self.assertEqual(item.uri, "runtime://artifact/artifact-1")
        self.assertIn("kind=report", item.summary)
        self.assertIn("name=sample.txt", item.summary)
        self.assertIn("type=text/plain", item.summary)

    def test_related_run_task_action_id_preserved(self):
        run, task, action, _ = self._seed_artifact_fixture()
        item = self._service().build_summary_page().items[0]
        self.assertEqual(item.run_id, run.run_id)
        self.assertIn(f"task_id={task.task_id}", item.summary)
        self.assertIn(f"action_id={action.action_id}", item.summary)

    def test_provenance_source_reference_preserved(self):
        _, _, _, artifact = self._seed_artifact_fixture()
        item = self._service().build_summary_page().items[0]
        self.assertIn("runtime_store://", item.provenance_reference)
        self.assertIn(artifact.artifact_id, item.provenance_reference)

    def test_verification_status_preserved(self):
        self._seed_artifact_fixture()
        item = self._service().build_summary_page().items[0]
        self.assertEqual(item.verification_status, "passed")
        self.assertTrue(item.verified)

    def test_timestamps_preserved_if_available(self):
        self._seed_artifact_fixture()
        item = self._service().build_summary_page().items[0]
        self.assertIn("created_at=2026-06-01T00:00:00+00:00", item.summary)

    def test_missing_artifact_target_is_reported_safely(self):
        self.store_path.write_text(
            json.dumps(
                {
                    "schema_version": 2,
                    "storage_backend": "json",
                    "runs": [],
                    "plans": [],
                    "tasks": [],
                    "actions": [],
                    "verifications": [],
                    "artifacts": [],
                    "artifact_links": [
                        {
                            "parent_id": "run-missing-1",
                            "child_id": "missing-artifact-1",
                            "relation": "produced",
                        }
                    ],
                    "artifact_manifests": [],
                    "reflections": [],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        page = self._service().build_summary_page()
        self.assertEqual(page.total_artifacts, 1)
        self.assertEqual(page.items[0].operation, "missing_reference")
        self.assertIn("missing artifact target", page.items[0].summary)

    def test_malformed_artifact_record_is_skipped_safely(self):
        self.store_path.write_text(
            json.dumps(
                {
                    "schema_version": 2,
                    "storage_backend": "json",
                    "runs": [],
                    "plans": [],
                    "tasks": [],
                    "actions": [],
                    "verifications": [],
                    "artifacts": [
                        {"artifact_id": "bad"},
                        {
                            "artifact_id": "good-artifact",
                            "kind": "report",
                            "uri": "runtime://artifact/good",
                            "mime_type": "text/plain",
                            "sha256": "b" * 64,
                            "bytes": 1,
                            "producer_kind": "task",
                            "producer_id": "task-1",
                            "metadata": {"operation": "read_file", "path": "good.txt"},
                            "retention_class": "standard",
                            "created_at": "2026-06-09T00:00:00+00:00",
                        },
                    ],
                    "artifact_links": [],
                    "artifact_manifests": [],
                    "reflections": [],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        page = self._service().build_summary_page()
        self.assertEqual(page.total_artifacts, 1)
        self.assertEqual(page.items[0].artifact_id, "good-artifact")

    def test_filtering_by_type_and_status_works(self):
        self._seed_artifact_fixture()
        store = RuntimeStore(self.store_path)
        runtime = AgentRuntime(store)
        runtime.create_artifact(
            ArtifactRecord(
                kind="trace",
                uri="runtime://artifact/trace-1",
                mime_type="application/json",
                sha256="c" * 64,
                bytes=2,
                producer_kind="task",
                producer_id="task-other",
                metadata={"operation": "diagnose"},
                retention_class="standard",
            ),
        )
        passed = self._service().build_summary_page(verification_filter="passed")
        trace = self._service().build_summary_page(kind_filter="trace")
        self.assertEqual(len(passed.items), 1)
        self.assertEqual(len(trace.items), 1)
        self.assertEqual(trace.items[0].operation, "diagnose")

    def test_stable_sorting_works(self):
        store = RuntimeStore(self.store_path)
        runtime = AgentRuntime(store)
        older = runtime.create_artifact(
            ArtifactRecord(
                kind="report",
                uri="runtime://artifact/old",
                mime_type="text/plain",
                sha256="d" * 64,
                bytes=1,
                producer_kind="task",
                producer_id="task-1",
                metadata={"operation": "read_file", "path": "old.txt"},
                retention_class="standard",
                created_at="2026-01-01T00:00:00+00:00",
            ),
        )
        newer = runtime.create_artifact(
            ArtifactRecord(
                kind="report",
                uri="runtime://artifact/new",
                mime_type="text/plain",
                sha256="e" * 64,
                bytes=1,
                producer_kind="task",
                producer_id="task-2",
                metadata={"operation": "read_file", "path": "new.txt"},
                retention_class="standard",
                created_at="2026-06-01T00:00:00+00:00",
            ),
        )
        items = self._service().build_summary_page(sort_newest_first=True).items
        self.assertEqual(items[0].artifact_id, newer.artifact_id)
        self.assertEqual(items[1].artifact_id, older.artifact_id)

    def test_service_is_read_only(self):
        self._seed_artifact_fixture()
        original = self.store_path.read_text(encoding="utf-8")
        self._service().build_summary_page()
        self.assertEqual(self.store_path.read_text(encoding="utf-8"), original)

    def test_no_artifact_create_edit_delete(self):
        self._seed_artifact_fixture()
        with patch.object(RuntimeStore, "create_artifact", side_effect=AssertionError("create forbidden")), patch.object(
            RuntimeStore,
            "link_artifact",
            side_effect=AssertionError("link forbidden"),
        ):
            page = self._service().build_summary_page()
        self.assertEqual(page.total_artifacts, 1)

    def test_no_runtime_mutation(self):
        self._seed_artifact_fixture()
        with patch.object(RuntimeStore, "transition_run", side_effect=AssertionError("transition forbidden")):
            self._service().build_summary_page()

    def test_no_memory_writes(self):
        memory_path = Path(self.temp_dir.name) / "memory.json"
        self._seed_artifact_fixture()
        before_exists = memory_path.exists()
        self._service().build_summary_page()
        self.assertFalse(memory_path.exists() or before_exists)

    def test_no_tool_execution_or_external_calls(self):
        self._seed_artifact_fixture()
        with patch("subprocess.run", side_effect=AssertionError("subprocess must not run")), patch(
            "urllib.request.urlopen",
            side_effect=AssertionError("external call must not run"),
        ):
            page = self._service().build_summary_page()
        self.assertEqual(page.total_artifacts, 1)

    def test_v5_contracts_are_used(self):
        self._seed_artifact_fixture()
        page = self._service().build_summary_page()
        restored = ArtifactSummaryPage.from_dict(page.to_dict())
        self.assertEqual(restored.total_artifacts, 1)

    def test_missing_source_fails_safely(self):
        missing = Path(self.temp_dir.name) / "missing_store.json"
        page = ArtifactBrowserViewService(runtime_store_path=missing).build_summary_page()
        self.assertEqual(page.total_artifacts, 0)


if __name__ == "__main__":
    unittest.main()
