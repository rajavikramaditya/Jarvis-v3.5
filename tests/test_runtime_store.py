import tempfile
import unittest
from pathlib import Path

from core.contracts.artifacts import ArtifactLink, ArtifactManifest, ArtifactRecord
from core.contracts.runtime import (
    ActionRecord,
    GoalRequest,
    PlanRecord,
    ReflectionRecord,
    TaskRecord,
    VerificationResult,
)
from core.services.runtime_store import RuntimeStore


class RuntimeStoreTests(unittest.TestCase):
    def test_create_get_run_works(self):
        with self._store() as store:
            goal = self._goal()

            run = store.create_run(goal)
            restored = store.get_run(run.run_id)

            self.assertEqual(run.run_id, goal.goal_id)
            self.assertEqual(restored.to_dict(), run.to_dict())

    def test_create_get_plan_works(self):
        with self._store() as store:
            run = store.create_run(self._goal())
            plan = self._plan(run.run_id)

            created = store.create_plan(run.run_id, plan)
            restored = store.get_plan(plan.plan_id)

            self.assertEqual(created.to_dict(), plan.to_dict())
            self.assertEqual(restored.to_dict(), plan.to_dict())

    def test_create_list_tasks_by_run_id_works(self):
        with self._store() as store:
            first_run = store.create_run(self._goal("First"))
            second_run = store.create_run(self._goal("Second"))
            first_task = self._task(first_run.run_id, "First task")
            second_task = self._task(second_run.run_id, "Second task")

            store.create_task(first_run.run_id, first_task)
            store.create_task(second_run.run_id, second_task)

            tasks = store.list_tasks(first_run.run_id)

            self.assertEqual([task.to_dict() for task in tasks], [first_task.to_dict()])

    def test_create_list_actions_by_task_id_works(self):
        with self._store() as store:
            run = store.create_run(self._goal())
            task = store.create_task(run.run_id, self._task(run.run_id))
            action = self._action(task.task_id)

            store.create_action(task.task_id, action)

            actions = store.list_actions(task.task_id)

            self.assertEqual([item.to_dict() for item in actions], [action.to_dict()])

    def test_create_get_verification_works(self):
        with self._store() as store:
            result = self._verification("action", "action-1")

            created = store.create_verification(result)
            restored = store.get_verification(result.verification_id)

            self.assertEqual(created.to_dict(), result.to_dict())
            self.assertEqual(restored.to_dict(), result.to_dict())

    def test_list_verifications_filters_by_subject_kind_and_id(self):
        with self._store() as store:
            first = self._verification("action", "action-1")
            second = self._verification("task", "action-1")
            third = self._verification("action", "action-2")

            store.create_verification(first)
            store.create_verification(second)
            store.create_verification(third)

            results = store.list_verifications("action", "action-1")

            self.assertEqual([item.to_dict() for item in results], [first.to_dict()])

    def test_create_get_artifact_works(self):
        with self._store() as store:
            artifact = self._artifact("report-1")

            created = store.create_artifact(artifact)
            restored = store.get_artifact(artifact.artifact_id)

            self.assertEqual(created.to_dict(), artifact.to_dict())
            self.assertEqual(restored.to_dict(), artifact.to_dict())

    def test_list_artifact_links_filters_by_parent_and_child(self):
        with self._store() as store:
            first = ArtifactLink(
                parent_id="verification-1",
                child_id="artifact-1",
                relation="produced",
            )
            second = ArtifactLink(
                parent_id="verification-1",
                child_id="artifact-2",
                relation="produced",
            )
            third = ArtifactLink(
                parent_id="verification-2",
                child_id="artifact-1",
                relation="references",
            )

            store.link_artifact(first)
            store.link_artifact(second)
            store.link_artifact(third)

            by_parent = store.list_artifact_links(parent_id="verification-1")
            by_child = store.list_artifact_links(child_id="artifact-1")
            by_both = store.list_artifact_links(
                parent_id="verification-1",
                child_id="artifact-1",
            )

            self.assertEqual(
                [item.to_dict() for item in by_parent],
                [first.to_dict(), second.to_dict()],
            )
            self.assertEqual(
                [item.to_dict() for item in by_child],
                [first.to_dict(), third.to_dict()],
            )
            self.assertEqual([item.to_dict() for item in by_both], [first.to_dict()])

    def test_create_get_artifact_manifest_works(self):
        with self._store() as store:
            manifest = self._manifest(["artifact-1", "artifact-2"])

            created = store.create_artifact_manifest(manifest)
            restored = store.get_artifact_manifest(manifest.manifest_id)

            self.assertEqual(created.to_dict(), manifest.to_dict())
            self.assertEqual(restored.to_dict(), manifest.to_dict())

    def test_create_get_reflection_works(self):
        with self._store() as store:
            reflection = self._reflection("run-1")

            created = store.create_reflection(reflection)
            restored = store.get_reflection(reflection.reflection_id)

            self.assertEqual(created.to_dict(), reflection.to_dict())
            self.assertEqual(restored.to_dict(), reflection.to_dict())

    def test_list_reflections_filters_by_run_id(self):
        with self._store() as store:
            first = self._reflection("run-1")
            second = self._reflection("run-2")

            store.create_reflection(first)
            store.create_reflection(second)

            results = store.list_reflections("run-1")

            self.assertEqual([item.to_dict() for item in results], [first.to_dict()])

    def test_persisted_records_survive_new_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            run = first_store.create_run(self._goal())
            plan = first_store.create_plan(run.run_id, self._plan(run.run_id))
            task = first_store.create_task(run.run_id, self._task(run.run_id))
            action = first_store.create_action(task.task_id, self._action(task.task_id))

            second_store = RuntimeStore(path)

            self.assertEqual(second_store.get_run(run.run_id).to_dict(), run.to_dict())
            self.assertEqual(
                second_store.get_plan(plan.plan_id).to_dict(),
                plan.to_dict(),
            )
            self.assertEqual(
                [item.to_dict() for item in second_store.list_tasks(run.run_id)],
                [task.to_dict()],
            )
            self.assertEqual(
                [item.to_dict() for item in second_store.list_actions(task.task_id)],
                [action.to_dict()],
            )

    def test_persisted_verification_survives_new_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            result = first_store.create_verification(
                self._verification("action", "action-1"),
            )

            second_store = RuntimeStore(path)

            self.assertEqual(
                second_store.get_verification(result.verification_id).to_dict(),
                result.to_dict(),
            )

    def test_persisted_artifact_survives_new_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            artifact = first_store.create_artifact(self._artifact("report-1"))

            second_store = RuntimeStore(path)

            self.assertEqual(
                second_store.get_artifact(artifact.artifact_id).to_dict(),
                artifact.to_dict(),
            )

    def test_persisted_manifest_survives_new_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            manifest = first_store.create_artifact_manifest(
                self._manifest(["artifact-1"]),
            )

            second_store = RuntimeStore(path)

            self.assertEqual(
                second_store.get_artifact_manifest(manifest.manifest_id).to_dict(),
                manifest.to_dict(),
            )

    def test_persisted_reflection_survives_new_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            reflection = first_store.create_reflection(self._reflection("run-1"))

            second_store = RuntimeStore(path)

            self.assertEqual(
                second_store.get_reflection(reflection.reflection_id).to_dict(),
                reflection.to_dict(),
            )

    def test_unknown_run_returns_none(self):
        with self._store() as store:
            self.assertIsNone(store.get_run("missing-run"))

    def test_unknown_plan_returns_none(self):
        with self._store() as store:
            self.assertIsNone(store.get_plan("missing-plan"))

    def test_mismatched_parent_ids_are_rejected(self):
        with self._store() as store:
            with self.assertRaises(ValueError):
                store.create_plan("other-run", self._plan("run-1"))

            with self.assertRaises(ValueError):
                store.create_task("other-run", self._task("run-1"))

            with self.assertRaises(ValueError):
                store.create_action("other-task", self._action("task-1"))

    def _store(self):
        return _RuntimeStoreWorkspace()

    def _goal(self, title="Goal"):
        return GoalRequest(
            title=title,
            objective="Create runtime lifecycle state",
            constraints=["no integration"],
            acceptance_criteria=["records persist"],
        )

    def _plan(self, run_id):
        return PlanRecord(
            run_id=run_id,
            status="draft",
            assumptions=[],
            open_questions=[],
            completion_tests=["state exists"],
        )

    def _task(self, run_id, title="Task"):
        return TaskRecord(
            run_id=run_id,
            title=title,
            description="Persist a task",
            status="pending",
            priority=1,
            depends_on=[],
            acceptance_criteria=["task listed"],
        )

    def _action(self, task_id):
        return ActionRecord(
            task_id=task_id,
            kind="inspect",
            status="proposed",
            risk_level="read",
        )

    def _verification(self, subject_kind, subject_id):
        return VerificationResult(
            subject_kind=subject_kind,
            subject_id=subject_id,
            overall_status="passed",
            checks=[{"name": "recorded", "status": "passed"}],
        )

    def _artifact(self, producer_id):
        return ArtifactRecord(
            kind="report",
            uri=f"artifact://{producer_id}",
            mime_type="text/plain",
            sha256="0" * 64,
            bytes=0,
            producer_kind="verification",
            producer_id=producer_id,
            metadata={"source": "test"},
            retention_class="standard",
        )

    def _manifest(self, artifact_ids):
        return ArtifactManifest(
            artifact_ids=artifact_ids,
            metadata={"source": "test"},
        )

    def _reflection(self, run_id):
        return ReflectionRecord(
            run_id=run_id,
            summary="The run state was recorded.",
            lessons=["Keep lifecycle state explicit"],
            follow_up_actions=["Review next checkpoint"],
            metadata={"source": "test"},
        )


class _RuntimeStoreWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        path = Path(self.temp_dir.name) / "runtime_store.json"
        return RuntimeStore(path)

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
