import json
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import GoalRequest, RunRecord
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore


class AgentRuntimeSkeletonTests(unittest.TestCase):
    def test_submit_goal_returns_run_record(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())

            self.assertIsInstance(run, RunRecord)
            self.assertEqual(run.status, "pending")
            self.assertEqual(run.title, "Build lifecycle")

    def test_returned_run_can_be_loaded_from_runtime_store(self):
        with self._workspace() as context:
            run = context["runtime"].submit_goal(self._goal())

            restored = context["store"].get_run(run.run_id)

            self.assertEqual(restored.to_dict(), run.to_dict())

    def test_new_runtime_store_instance_can_read_run(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            runtime = AgentRuntime(RuntimeStore(path))
            run = runtime.submit_goal(self._goal())

            restored = RuntimeStore(path).get_run(run.run_id)

            self.assertEqual(restored.to_dict(), run.to_dict())

    def test_submit_goal_does_not_create_plan_task_or_action_records(self):
        with self._workspace() as context:
            context["runtime"].submit_goal(self._goal())

            payload = json.loads(context["path"].read_text(encoding="utf-8"))

            self.assertEqual(payload["plans"], [])
            self.assertEqual(payload["tasks"], [])
            self.assertEqual(payload["actions"], [])

    def test_get_run_returns_none_for_unknown_run(self):
        with self._workspace() as context:
            self.assertIsNone(context["runtime"].get_run("missing-run"))

    def test_invalid_actor_id_rejected(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError):
                context["runtime"].submit_goal(self._goal(), actor_id="")

    def _workspace(self):
        return _AgentRuntimeWorkspace()

    def _goal(self):
        return GoalRequest(
            title="Build lifecycle",
            objective="Persist a run without planning",
            constraints=["no planner", "no tools"],
            acceptance_criteria=["run can be loaded"],
        )


class _AgentRuntimeWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        path = Path(self.temp_dir.name) / "runtime_store.json"
        store = RuntimeStore(path)
        runtime = AgentRuntime(store)
        return {
            "path": path,
            "runtime": runtime,
            "store": store,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
