# =========================================================
# FILE: tests/test_runtime_learning_harness.py
# JARVIS v3.5 - ARTIFACT -> MEMORY -> REFLECTION TESTS (CP172-CP174)
# =========================================================

import json
import tempfile
import unittest
from pathlib import Path

from core.services.artifact_recall_service import ArtifactRecallService
from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.services.runtime_lifecycle_orchestrator import run_goal_to_artifact
from core.services.runtime_learning_harness import RuntimeLearningHarness
from core.services.runtime_memory_ingest import RuntimeMemoryIngestService
from core.services.runtime_correction_service import RuntimeCorrectionService
from core.services.runtime_reflection_service import RuntimeReflectionService
from core.services.runtime_replay_case_service import RuntimeReplayCaseService
from tests._deprecated_runtime_test_support import (
    enable_deprecated_runtime_for_tests,
    restore_deprecated_runtime_for_tests,
)


def setUpModule():
    enable_deprecated_runtime_for_tests()


def tearDownModule():
    restore_deprecated_runtime_for_tests()


class _Ctx:
    def __init__(self, tmp):
        self.base = Path(tmp) / "base"
        self.base.mkdir()
        self.store_path = Path(tmp) / "store.json"
        self.memory_path = Path(tmp) / "memory.json"

    def memory_service(self):
        return MemoryService(str(self.memory_path))

    def runtime(self):
        return AgentRuntime(RuntimeStore(str(self.store_path)))

    def success_result(self, name="sample.txt", body="body"):
        (self.base / name).write_text(body, encoding="utf-8")
        return run_goal_to_artifact(
            {"goal": "read_file", "path": name},
            str(self.base),
            store_path=str(self.store_path),
        )

    def failed_result(self, name="missing.txt"):
        return run_goal_to_artifact(
            {"goal": "read_file", "path": name},
            str(self.base),
            store_path=str(self.store_path),
        )


class RuntimeMemoryIngestTests(unittest.TestCase):
    def test_ingest_persists_episodic_with_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            result = ctx.success_result()
            ingest = RuntimeMemoryIngestService(ctx.memory_service())

            out = ingest.ingest(result)

            self.assertTrue(out["ingested"])
            self.assertEqual(out["outcome"], "success")
            record = out["memory_records"][0]
            self.assertEqual(record["memory_kind"], "episodic")
            self.assertEqual(record["scope"], "run")
            self.assertEqual(record["run_id"], result["run"]["run_id"])
            self.assertEqual(record["artifact_id"], result["artifact"]["artifact_id"])
            self.assertEqual(
                record["verification_id"],
                result["verification"]["verification_id"],
            )
            self.assertEqual(record["episode_outcome"], "success")

            # persisted via existing MemoryService JSON store
            state = json.loads(ctx.memory_path.read_text(encoding="utf-8"))
            self.assertEqual(len(state["items"]), 1)

    def test_ingest_is_idempotent_per_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            result = ctx.success_result()
            memory = ctx.memory_service()
            ingest = RuntimeMemoryIngestService(memory)

            ingest.ingest(result)
            ingest.ingest(result)

            episodic = memory.list_by_kind("episodic")
            self.assertEqual(len(episodic), 1)

    def test_ingest_records_failure_outcome_honestly(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            result = ctx.failed_result()
            ingest = RuntimeMemoryIngestService(ctx.memory_service())

            out = ingest.ingest(result)
            self.assertEqual(out["outcome"], "failure")
            self.assertEqual(out["memory_records"][0]["episode_outcome"], "failure")

    def test_ingest_rejects_non_dict(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ingest = RuntimeMemoryIngestService(ctx.memory_service())
            with self.assertRaises(ValueError):
                ingest.ingest("nope")


class ArtifactRecallTests(unittest.TestCase):
    def test_recall_finds_prior_success_run_and_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            result = ctx.success_result()
            memory = ctx.memory_service()
            RuntimeMemoryIngestService(memory).ingest(result)

            recall = ArtifactRecallService(memory).recall(
                {"goal": "read_file", "path": "sample.txt"},
            )

            self.assertEqual(recall["count"], 1)
            self.assertIn(result["artifact"]["artifact_id"], recall["matched_artifacts"])
            self.assertIn(result["run"]["run_id"], recall["matched_runs"])

    def test_recall_excludes_failed_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            failed = ctx.failed_result()
            memory = ctx.memory_service()
            RuntimeMemoryIngestService(memory).ingest(failed)

            recall = ArtifactRecallService(memory).recall(
                {"goal": "read_file", "path": "missing.txt"},
            )
            self.assertEqual(recall["count"], 0)
            self.assertEqual(recall["matched_artifacts"], [])

    def test_recall_unrelated_goal_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            result = ctx.success_result(name="sample.txt")
            memory = ctx.memory_service()
            RuntimeMemoryIngestService(memory).ingest(result)

            recall = ArtifactRecallService(memory).recall(
                {"goal": "read_file", "path": "totally_other.txt"},
            )
            self.assertEqual(recall["count"], 0)

    def test_recall_fails_closed_on_bad_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            service = ArtifactRecallService(ctx.memory_service())
            with self.assertRaises(ValueError):
                service.recall("not-a-dict")
            with self.assertRaises(ValueError):
                service.recall({"goal": ""})


class RuntimeReflectionTests(unittest.TestCase):
    def test_reflect_success_persists_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            result = ctx.success_result()
            runtime = ctx.runtime()

            record = RuntimeReflectionService(runtime).reflect(result)

            self.assertEqual(record.metadata["outcome"], "success")
            self.assertEqual(record.run_id, result["run"]["run_id"])
            self.assertEqual(
                record.metadata["evidence"]["artifact_id"],
                result["artifact"]["artifact_id"],
            )
            persisted = runtime.list_reflections(result["run"]["run_id"])
            self.assertEqual(len(persisted), 1)

    def test_reflect_failure_is_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            result = ctx.failed_result()
            runtime = ctx.runtime()

            record = RuntimeReflectionService(runtime).reflect(result)
            self.assertEqual(record.metadata["outcome"], "failure")
            self.assertTrue(record.follow_up_actions)
            self.assertIn("failed", record.summary.lower())


class RuntimeLearningHarnessTests(unittest.TestCase):
    def test_full_composition_completed_verified_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            result = ctx.success_result()
            runtime = ctx.runtime()
            memory = ctx.memory_service()

            harness = RuntimeLearningHarness(runtime, memory)
            out = harness.run(result)

            self.assertEqual(out["run"]["run_id"], result["run"]["run_id"])
            self.assertEqual(out["artifact"]["artifact_id"], result["artifact"]["artifact_id"])
            self.assertEqual(len(out["memory_records"]), 1)
            self.assertEqual(out["reflection"]["metadata"]["outcome"], "success")
            self.assertGreaterEqual(out["recall"]["count"], 1)

            # persisted side effects
            self.assertEqual(len(memory.list_by_kind("episodic")), 1)
            self.assertEqual(len(runtime.list_reflections(result["run"]["run_id"])), 1)

    def test_process_failure_creates_lesson_replay_and_correction(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            failed = ctx.failed_result()
            runtime = ctx.runtime()
            memory = ctx.memory_service()
            harness = RuntimeLearningHarness(runtime, memory)

            out = harness.process(failed)

            self.assertEqual(out["outcome"], "failure")
            self.assertEqual(len(out["memory_records"]), 1)
            self.assertEqual(out["reflection"]["metadata"]["outcome"], "failure")
            self.assertTrue(out["reflection"]["lessons"])
            self.assertIsNotNone(out["replay_case"]["replay_case_id"])
            self.assertIsNotNone(out["correction"]["correction_id"])
            self.assertEqual(out["learning_records"]["correction_id"], out["correction"]["correction_id"])

            self.assertEqual(len(memory.list_by_kind("episodic")), 1)
            procedural = memory.list_by_kind("procedural")
            self.assertEqual(len(procedural), 2)
            self.assertEqual(len(runtime.list_reflections(failed["run"]["run_id"])), 1)

    def test_process_success_includes_replay_and_correction(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            result = ctx.success_result()
            harness = RuntimeLearningHarness(ctx.runtime(), ctx.memory_service())
            out = harness.process(result)

            self.assertEqual(out["outcome"], "success")
            self.assertIsNotNone(out["replay_case"]["replay_case_id"])
            self.assertIsNotNone(out["correction"]["correction_id"])

    def test_harness_fails_closed_on_non_terminal_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            failed = ctx.failed_result()
            failed["run"]["status"] = "running"
            harness = RuntimeLearningHarness(ctx.runtime(), ctx.memory_service())
            with self.assertRaises(ValueError):
                harness.process(failed)
            with self.assertRaises(ValueError):
                harness.run(failed)

    def test_correction_lists_for_goal_and_affects_reuse_hints(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            failed = ctx.failed_result()
            memory = ctx.memory_service()
            harness = RuntimeLearningHarness(ctx.runtime(), memory)
            harness.process(failed)

            corrections = RuntimeCorrectionService(memory).list_for_goal(
                {"goal": "read_file", "path": "missing.txt"},
            )
            self.assertEqual(len(corrections), 1)
            self.assertEqual(corrections[0]["outcome"], "failure")

            replay_cases = RuntimeReplayCaseService(memory).list_for_goal(
                {"goal": "read_file", "path": "missing.txt"},
            )
            self.assertEqual(len(replay_cases), 1)

    def test_harness_rejects_invalid_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            with self.assertRaises(ValueError):
                RuntimeLearningHarness(object(), ctx.memory_service())
            with self.assertRaises(ValueError):
                RuntimeLearningHarness(ctx.runtime(), object())


if __name__ == "__main__":
    unittest.main()
