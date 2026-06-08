# =========================================================
# FILE: tests/test_runtime_outcome_harness.py
# JARVIS v3.5 - AUTHORITATIVE GOAL-TO-OUTCOME ENTRY (Phase 09)
# =========================================================

import json
import tempfile
import unittest
from pathlib import Path

from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime
from core.services.runtime_outcome_harness import (
    AUTHORITATIVE_ENTRY,
    LIFECYCLE_STAGES,
    RuntimeOutcomeHarness,
    run_goal_outcome,
)
from core.services.runtime_store import RuntimeStore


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

    def write(self, name="sample.txt", body="body"):
        (self.base / name).write_text(body, encoding="utf-8")


class AuthoritativeOutcomeEntryTests(unittest.TestCase):
    def test_run_goal_outcome_full_lifecycle_persists_memory_and_reflection(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()

            out = run_goal_outcome(
                {"goal": "read_file", "path": "sample.txt"},
                str(ctx.base),
                store_path=str(ctx.store_path),
                memory_path=str(ctx.memory_path),
            )

            self.assertEqual(out["authoritative_entry"], AUTHORITATIVE_ENTRY)
            self.assertTrue(out["learning_processed"])
            self.assertEqual(out["learning_reason"], "completed_verified")
            self.assertEqual(out["lifecycle_stages"], list(LIFECYCLE_STAGES))
            self.assertTrue(out["completed"])
            self.assertIsNotNone(out["artifact"])
            self.assertEqual(len(out["memory_records"]), 1)
            self.assertIsNotNone(out["reflection"])

            self.assertIn("observability", out)
            self.assertGreater(out["observability"]["trace_count"], 0)

            self.assertEqual(len(ctx.memory_service().list_by_kind("episodic")), 1)
            self.assertEqual(
                len(ctx.runtime().list_reflections(out["run"]["run_id"])),
                1,
            )

            state = json.loads(ctx.store_path.read_text(encoding="utf-8"))
            self.assertEqual(len(state["runs"]), 1)
            self.assertEqual(len(state["artifacts"]), 1)

    def test_run_goal_outcome_failure_creates_lesson_replay_and_correction(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)

            out = run_goal_outcome(
                {"goal": "read_file", "path": "missing.txt"},
                str(ctx.base),
                store_path=str(ctx.store_path),
                memory_path=str(ctx.memory_path),
            )

            self.assertFalse(out["completed"])
            self.assertTrue(out["learning_processed"])
            self.assertEqual(out["learning_reason"], "failed_run_lesson")
            self.assertEqual(out["learning_outcome"], "failure")
            self.assertEqual(out["run"]["status"], "failed")
            self.assertIsNone(out["artifact"])
            self.assertEqual(len(out["memory_records"]), 1)
            self.assertIsNotNone(out["reflection"])
            self.assertEqual(out["reflection"]["metadata"]["outcome"], "failure")
            self.assertIsNotNone(out["replay_case"])
            self.assertIsNotNone(out["correction"])
            self.assertIn("memory_ingest", out["lifecycle_stages"])
            self.assertIn("reflection", out["lifecycle_stages"])
            self.assertEqual(len(ctx.memory_service().list_by_kind("episodic")), 1)

    def test_prior_failure_correction_appears_in_later_run_planning_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)

            failed = run_goal_outcome(
                {"goal": "read_file", "path": "missing.txt"},
                str(ctx.base),
                store_path=str(ctx.store_path),
                memory_path=str(ctx.memory_path),
            )
            self.assertTrue(failed["learning_processed"])

            ctx.write(name="missing.txt")
            success = run_goal_outcome(
                {"goal": "read_file", "path": "missing.txt"},
                str(ctx.base),
                store_path=str(ctx.store_path),
                memory_path=str(ctx.memory_path),
            )

            planning = success.get("planning_context") or {}
            prior_corrections = planning.get("prior_corrections") or []
            hints = planning.get("planning_hints") or []
            self.assertEqual(len(prior_corrections), 1)
            self.assertEqual(prior_corrections[0]["outcome"], "failure")
            self.assertTrue(any(h.startswith("hint:correction:") for h in hints))

    def test_second_run_auto_applies_recall_planning_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()

            first = run_goal_outcome(
                {"goal": "read_file", "path": "sample.txt"},
                str(ctx.base),
                store_path=str(ctx.store_path),
                memory_path=str(ctx.memory_path),
            )
            self.assertTrue(first["completed"])

            second = run_goal_outcome(
                {"goal": "read_file", "path": "sample.txt"},
                str(ctx.base),
                store_path=str(ctx.store_path),
                memory_path=str(ctx.memory_path),
            )

            planning = second.get("planning_context") or {}
            self.assertGreaterEqual(planning.get("recall_count", 0), 1)
            influence = planning.get("memory_influence") or {}
            self.assertTrue(influence.get("improved_from_prior_run"))

            assumptions = second["plan"]["assumptions"]
            self.assertIn(f"recall:prior_run:{first['run']['run_id']}", assumptions)
            expected_memory_id = f"episodic-run-{first['run']['run_id']}"
            self.assertIn(f"recall:memory_id:{expected_memory_id}", assumptions)

    def test_harness_declares_authoritative_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            harness = RuntimeOutcomeHarness(ctx.runtime(), ctx.memory_service())
            ctx.write()
            out = harness.run({"goal": "read_file", "path": "sample.txt"}, str(ctx.base))

            self.assertEqual(out["service"], "runtime_outcome_harness")
            self.assertEqual(out["authoritative_entry"], AUTHORITATIVE_ENTRY)


if __name__ == "__main__":
    unittest.main()
