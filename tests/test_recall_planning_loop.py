# =========================================================
# FILE: tests/test_recall_planning_loop.py
# JARVIS v3.5 - BEHAVIOR-CHANGING LEARNING LOOP TESTS (CP176-CP177)
# =========================================================

import json
import tempfile
import unittest
from pathlib import Path

from core.services.memory import MemoryService
from core.services.recall_planning_context import RecallPlanningContext
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.services.runtime_lifecycle_orchestrator import run_goal_to_artifact
from core.services.runtime_outcome_harness import RuntimeOutcomeHarness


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

    def harness(self):
        return RuntimeOutcomeHarness(self.runtime(), self.memory_service())

    def write(self, name="sample.txt", body="body"):
        (self.base / name).write_text(body, encoding="utf-8")


class RuntimeOutcomeHarnessTests(unittest.TestCase):
    def test_outcome_flow_returns_all_keys_and_persists(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            out = ctx.harness().run({"goal": "read_file", "path": "sample.txt"}, str(ctx.base))

            for key in (
                "run",
                "plan",
                "task",
                "action",
                "verification",
                "artifact",
                "memory_records",
                "reflection",
            ):
                self.assertIn(key, out)

            self.assertTrue(out["completed"])
            self.assertEqual(len(out["memory_records"]), 1)
            self.assertIsNotNone(out["reflection"])
            self.assertEqual(len(ctx.memory_service().list_by_kind("episodic")), 1)
            self.assertEqual(
                len(ctx.runtime().list_reflections(out["run"]["run_id"])),
                1,
            )

    def test_failed_run_returns_visibly_without_learning(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            out = ctx.harness().run({"goal": "read_file", "path": "missing.txt"}, str(ctx.base))

            self.assertFalse(out["completed"])
            self.assertEqual(out["run"]["status"], "failed")
            self.assertEqual(out["memory_records"], [])
            self.assertIsNone(out["reflection"])
            self.assertEqual(ctx.memory_service().list_by_kind("episodic"), [])

    def test_harness_rejects_invalid_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            with self.assertRaises(ValueError):
                RuntimeOutcomeHarness(object(), ctx.memory_service())
            with self.assertRaises(ValueError):
                RuntimeOutcomeHarness(ctx.runtime(), object())


class RecallPlanningContextTests(unittest.TestCase):
    def test_context_empty_before_any_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            context = RecallPlanningContext(ctx.memory_service(), ctx.runtime()).build(
                {"goal": "read_file", "path": "sample.txt"},
            )
            self.assertEqual(context["recall_count"], 0)
            self.assertEqual(context["prior_runs"], [])
            self.assertEqual(context["prior_reflections"], [])

    def test_context_includes_prior_run_artifact_reflection(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            run_a = ctx.harness().run({"goal": "read_file", "path": "sample.txt"}, str(ctx.base))

            context = RecallPlanningContext(ctx.memory_service(), ctx.runtime()).build(
                {"goal": "read_file", "path": "sample.txt"},
            )

            self.assertGreaterEqual(context["recall_count"], 1)
            self.assertIn(run_a["run"]["run_id"], context["prior_runs"])
            self.assertIn(run_a["artifact"]["artifact_id"], context["prior_artifacts"])
            reflection_run_ids = {r["run_id"] for r in context["prior_reflections"]}
            self.assertIn(run_a["run"]["run_id"], reflection_run_ids)

    def test_context_fails_closed_on_bad_goal(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            service = RecallPlanningContext(ctx.memory_service(), ctx.runtime())
            with self.assertRaises(ValueError):
                service.build({"goal": ""})


class LearningLoopProofTests(unittest.TestCase):
    """Run A produces experience; Run B's plan is influenced by that experience."""

    def test_run_b_plan_metadata_contains_recall_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()

            # --- Run A: goal -> artifact -> memory -> reflection ---
            run_a = ctx.harness().run({"goal": "read_file", "path": "sample.txt"}, str(ctx.base))
            self.assertTrue(run_a["completed"])

            # --- Build recall context from prior experience ---
            context = RecallPlanningContext(ctx.memory_service(), ctx.runtime()).build(
                {"goal": "read_file", "path": "sample.txt"},
            )
            self.assertGreaterEqual(context["recall_count"], 1)

            # --- Run B: receives recall context ---
            run_b = ctx.harness().run(
                {"goal": "read_file", "path": "sample.txt"},
                str(ctx.base),
                planning_context=context,
            )

            # Run B received the context
            self.assertEqual(run_b["planning_context"], context)

            # Run B's PERSISTED plan carries recall references (the success criterion)
            assumptions = run_b["plan"]["assumptions"]
            self.assertIn(f"recall:prior_run:{run_a['run']['run_id']}", assumptions)
            self.assertIn(
                f"recall:prior_artifact:{run_a['artifact']['artifact_id']}",
                assumptions,
            )
            self.assertTrue(
                any(a.startswith("recall:prior_reflection:") for a in assumptions),
            )
            self.assertIn("recall:count:" + str(context["recall_count"]), assumptions)

            # Durability: assumptions persisted in the store, not just in memory
            state = json.loads(ctx.store_path.read_text(encoding="utf-8"))
            plan_b = next(
                p for p in state["plans"] if p["plan_id"] == run_b["plan"]["plan_id"]
            )
            self.assertIn(f"recall:prior_run:{run_a['run']['run_id']}", plan_b["assumptions"])

    def test_run_without_context_has_no_recall_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            result = run_goal_to_artifact(
                {"goal": "read_file", "path": "sample.txt"},
                str(ctx.base),
                store_path=str(ctx.store_path),
            )
            self.assertEqual(result["plan"]["assumptions"], [])
            self.assertIsNone(result["planning_context"])


if __name__ == "__main__":
    unittest.main()
