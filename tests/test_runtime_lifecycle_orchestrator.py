# =========================================================
# FILE: tests/test_runtime_lifecycle_orchestrator.py
# JARVIS v3.5 - DURABLE LIFECYCLE SPINE TESTS (CP169-CP171)
# =========================================================

import json
import tempfile
import unittest
from pathlib import Path

from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.services.runtime_lifecycle_orchestrator import (
    RuntimeLifecycleOrchestrator,
    run_goal_to_artifact,
)
from tests._deprecated_runtime_test_support import (
    enable_deprecated_runtime_for_tests,
    restore_deprecated_runtime_for_tests,
)


def setUpModule():
    enable_deprecated_runtime_for_tests()


def tearDownModule():
    restore_deprecated_runtime_for_tests()


class RuntimeLifecycleOrchestratorTests(unittest.TestCase):
    def _ctx(self, tmp):
        base = Path(tmp) / "base"
        base.mkdir()
        store_path = Path(tmp) / "store.json"
        return base, store_path

    def _read_state(self, store_path):
        return json.loads(Path(store_path).read_text(encoding="utf-8"))

    # ---- Constructor / fail-closed ----

    def test_constructor_rejects_non_runtime(self):
        with self.assertRaises(ValueError):
            RuntimeLifecycleOrchestrator(object())

    def test_run_requires_base_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, store_path = self._ctx(tmp)
            runtime = AgentRuntime(RuntimeStore(str(store_path)))
            orchestrator = RuntimeLifecycleOrchestrator(runtime)
            with self.assertRaises(ValueError):
                orchestrator.run({"goal": "read_file", "path": "x.txt"}, "")

    def test_run_goal_to_artifact_requires_store_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, _ = self._ctx(tmp)
            with self.assertRaises(ValueError):
                run_goal_to_artifact(
                    {"goal": "read_file", "path": "x.txt"},
                    str(base),
                    store_path="",
                )

    def test_unsupported_goal_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, store_path = self._ctx(tmp)
            with self.assertRaises(ValueError):
                run_goal_to_artifact(
                    {"goal": "delete_everything", "path": "x.txt"},
                    str(base),
                    store_path=str(store_path),
                )

    # ---- PHASE 1+2+3: full success vertical ----

    def test_read_file_success_persists_full_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, store_path = self._ctx(tmp)
            (base / "sample.txt").write_text("hello body", encoding="utf-8")

            result = run_goal_to_artifact(
                {"goal": "read_file", "path": "sample.txt"},
                str(base),
                store_path=str(store_path),
            )

            self.assertTrue(result["executed"])
            self.assertTrue(result["verified"])
            self.assertTrue(result["completed"])
            self.assertTrue(result["completion_gate"]["allowed"])

            # Verifier-owned, completed states
            self.assertEqual(result["run"]["status"], "completed")
            self.assertEqual(result["plan"]["status"], "completed")
            self.assertEqual(result["task"]["status"], "completed")
            self.assertEqual(result["action"]["status"], "completed")
            self.assertEqual(result["verification"]["overall_status"], "passed")

            # Artifact ownership
            artifact = result["artifact"]
            self.assertIsNotNone(artifact)
            self.assertEqual(artifact["kind"], "trace")
            self.assertEqual(len(artifact["sha256"]), 64)
            self.assertEqual(artifact["metadata"]["run_id"], result["run"]["run_id"])
            self.assertEqual(artifact["metadata"]["plan_id"], result["plan"]["plan_id"])
            self.assertEqual(artifact["metadata"]["task_id"], result["task"]["task_id"])
            self.assertEqual(
                artifact["metadata"]["action_id"],
                result["action"]["action_id"],
            )

            # Persistence to RuntimeStore
            state = self._read_state(store_path)
            self.assertEqual(len(state["runs"]), 1)
            self.assertEqual(len(state["plans"]), 1)
            self.assertEqual(len(state["tasks"]), 1)
            self.assertEqual(len(state["actions"]), 1)
            self.assertEqual(len(state["verifications"]), 1)
            self.assertEqual(len(state["artifacts"]), 1)
            self.assertEqual(len(state["artifact_links"]), 5)

    def test_artifact_links_cover_run_plan_task_action_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, store_path = self._ctx(tmp)
            (base / "sample.txt").write_text("body", encoding="utf-8")

            result = run_goal_to_artifact(
                {"goal": "read_file", "path": "sample.txt"},
                str(base),
                store_path=str(store_path),
            )

            relations = {link["relation"] for link in result["artifact_links"]}
            self.assertEqual(
                relations,
                {
                    "run_artifact",
                    "plan_artifact",
                    "task_artifact",
                    "action_artifact",
                    "verification_artifact",
                },
            )
            artifact_id = result["artifact"]["artifact_id"]
            for link in result["artifact_links"]:
                self.assertEqual(link["child_id"], artifact_id)

    def test_exists_and_list_folder_operations_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, store_path = self._ctx(tmp)
            (base / "sample.txt").write_text("x", encoding="utf-8")

            exists_result = run_goal_to_artifact(
                {"goal": "exists", "path": "sample.txt"},
                str(base),
                store_path=str(store_path),
            )
            self.assertTrue(exists_result["completed"])
            self.assertEqual(exists_result["run"]["status"], "completed")

            list_result = run_goal_to_artifact(
                {"goal": "list_folder", "path": ""},
                str(base),
                store_path=str(Path(tmp) / "store2.json"),
            )
            self.assertTrue(list_result["completed"])
            self.assertEqual(list_result["action"]["kind"], "list_folder")

    def test_sha256_stable_across_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, store_path = self._ctx(tmp)
            (base / "sample.txt").write_text("stable", encoding="utf-8")
            result = run_goal_to_artifact(
                {"goal": "read_file", "path": "sample.txt"},
                str(base),
                store_path=str(store_path),
            )
            artifact_id = result["artifact"]["artifact_id"]
            expected = result["artifact"]["sha256"]

            # Re-reading the same persisted artifact must yield the same hash.
            fresh = AgentRuntime(RuntimeStore(str(store_path)))
            reread_a = fresh.get_artifact(artifact_id)
            reread_b = fresh.get_artifact(artifact_id)
            self.assertEqual(reread_a.sha256, expected)
            self.assertEqual(reread_b.sha256, expected)
            self.assertEqual(len(expected), 64)

    # ---- PHASE 2: verifier-owned completion (failure stays visible) ----

    def test_missing_file_fails_visibly_without_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, store_path = self._ctx(tmp)

            result = run_goal_to_artifact(
                {"goal": "read_file", "path": "missing.txt"},
                str(base),
                store_path=str(store_path),
            )

            self.assertFalse(result["executed"])
            self.assertFalse(result["verified"])
            self.assertFalse(result["completed"])
            self.assertFalse(result["completion_gate"]["allowed"])

            self.assertEqual(result["run"]["status"], "failed")
            self.assertEqual(result["plan"]["status"], "failed")
            self.assertEqual(result["task"]["status"], "failed")
            self.assertEqual(result["action"]["status"], "failed")
            self.assertEqual(result["verification"]["overall_status"], "failed")
            self.assertIsNone(result["artifact"])

            state = self._read_state(store_path)
            self.assertEqual(len(state["verifications"]), 1)
            self.assertEqual(state["artifacts"], [])
            self.assertEqual(state["artifact_links"], [])

    # ---- Durability: re-open store and re-read persisted graph ----

    def test_persisted_graph_survives_fresh_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, store_path = self._ctx(tmp)
            (base / "sample.txt").write_text("durable", encoding="utf-8")

            result = run_goal_to_artifact(
                {"goal": "read_file", "path": "sample.txt"},
                str(base),
                store_path=str(store_path),
            )

            fresh = AgentRuntime(RuntimeStore(str(store_path)))
            run = fresh.get_run(result["run"]["run_id"])
            plan = fresh.get_plan(result["plan"]["plan_id"])
            artifact = fresh.get_artifact(result["artifact"]["artifact_id"])

            self.assertIsNotNone(run)
            self.assertEqual(run.status, "completed")
            self.assertIsNotNone(plan)
            self.assertEqual(plan.status, "completed")
            self.assertIsNotNone(artifact)
            self.assertEqual(artifact.producer_id, result["action"]["action_id"])


if __name__ == "__main__":
    unittest.main()
