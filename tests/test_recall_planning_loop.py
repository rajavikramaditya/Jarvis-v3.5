# =========================================================
# FILE: tests/test_recall_planning_loop.py
# JARVIS v3.5 - BEHAVIOR-CHANGING LEARNING LOOP TESTS (CP176-CP177)
# =========================================================

import json
import tempfile
import unittest
from pathlib import Path

from core.contracts.memory import MemoryItem
from core.services.memory import MemoryService
from core.services.recall_planning_context import RecallPlanningContext
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.services.runtime_lifecycle_orchestrator import run_goal_to_artifact
from core.services.runtime_outcome_harness import RuntimeOutcomeHarness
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

    def test_failed_run_returns_visibly_with_failure_learning(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            out = ctx.harness().run({"goal": "read_file", "path": "missing.txt"}, str(ctx.base))

            self.assertFalse(out["completed"])
            self.assertEqual(out["run"]["status"], "failed")
            self.assertTrue(out["learning_processed"])
            self.assertEqual(out["learning_reason"], "failed_run_lesson")
            self.assertEqual(len(out["memory_records"]), 1)
            self.assertIsNotNone(out["reflection"])
            self.assertEqual(out["reflection"]["metadata"]["outcome"], "failure")
            self.assertIsNotNone(out["correction"])
            self.assertIsNotNone(out["replay_case"])
            self.assertEqual(len(ctx.memory_service().list_by_kind("episodic")), 1)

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
            self.assertEqual(context["recall_bundle"]["working"]["count"], 0)

    def test_context_includes_working_memory_after_prior_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            ctx.harness().run({"goal": "read_file", "path": "sample.txt"}, str(ctx.base))

            context = RecallPlanningContext(ctx.memory_service(), ctx.runtime()).build(
                {"goal": "read_file", "path": "sample.txt"},
            )

            working = context["recall_bundle"]["working"]
            self.assertGreaterEqual(working["count"], 1)
            self.assertEqual(working["items"][0]["memory_kind"], "working")
            self.assertIn(
                "working-session-current-focus",
                context["recall_bundle"]["provenance_summary"]["memory_ids"],
            )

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

    def test_context_includes_planner_safe_recall_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            run_a = ctx.harness().run({"goal": "read_file", "path": "sample.txt"}, str(ctx.base))

            context = RecallPlanningContext(ctx.memory_service(), ctx.runtime()).build(
                {"goal": "read_file", "path": "sample.txt"},
            )

            bundle = context["recall_bundle"]
            self.assertGreaterEqual(bundle["total_count"], 1)
            episodic = bundle["episodic"]
            self.assertEqual(episodic["count"], 1)
            item = episodic["items"][0]
            self.assertIn(run_a["run"]["run_id"], bundle["provenance_summary"]["run_ids"])
            self.assertEqual(item["provenance"]["artifact_id"], run_a["artifact"]["artifact_id"])
            self.assertNotIn("content_text", item)
            self.assertIn("semantic", bundle)
            self.assertIn("profile", bundle)
            self.assertIn("working", bundle)

    def test_context_includes_structured_memory_influence(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            run_a = ctx.harness().run({"goal": "read_file", "path": "sample.txt"}, str(ctx.base))

            context = RecallPlanningContext(ctx.memory_service(), ctx.runtime()).build(
                {"goal": "read_file", "path": "sample.txt"},
            )

            influence = context["memory_influence"]
            expected_memory_id = f"episodic-run-{run_a['run']['run_id']}"
            self.assertTrue(influence["improved_from_prior_run"])
            self.assertIn(expected_memory_id, influence["memory_ids_used"])
            self.assertEqual(influence["influences"][0]["memory_kind"], "episodic")
            self.assertEqual(influence["influences"][0]["influence_type"], "prior_episodic")

    def test_memory_influence_ignores_superseded_episodes(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            memory = ctx.memory_service()
            memory.save(
                MemoryItem(
                    memory_id="episodic-run-active",
                    memory_kind="episodic",
                    scope="run",
                    title="read_file sample.txt",
                    content_text="read_file sample.txt",
                    summary_text="success",
                    confidence=1.0,
                    run_id="run-active",
                    artifact_id="artifact-active",
                    source="runtime_lifecycle_orchestrator",
                    status="active",
                    episode_outcome="success",
                ),
            )
            memory.save(
                MemoryItem(
                    memory_id="episodic-run-superseded",
                    memory_kind="episodic",
                    scope="run",
                    title="read_file sample.txt old",
                    content_text="read_file sample.txt",
                    summary_text="success",
                    confidence=1.0,
                    run_id="run-superseded",
                    artifact_id="artifact-superseded",
                    source="runtime_lifecycle_orchestrator",
                    status="superseded",
                    episode_outcome="success",
                ),
            )

            context = RecallPlanningContext(memory, ctx.runtime()).build(
                {"goal": "read_file", "path": "sample.txt"},
            )

            self.assertEqual(
                context["memory_influence"]["memory_ids_used"],
                ["episodic-run-active"],
            )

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

            # Run B received recall context plus prior learning enrichment
            returned_context = run_b["planning_context"]
            for key, value in context.items():
                self.assertEqual(returned_context.get(key), value)
            self.assertGreaterEqual(len(returned_context.get("prior_corrections") or []), 1)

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

            expected_memory_id = f"episodic-run-{run_a['run']['run_id']}"
            self.assertIn(f"recall:memory_id:{expected_memory_id}", assumptions)
            self.assertIn("recall:improved_from_prior:true", assumptions)
            self.assertIn(
                f"recall:memory_kind:episodic:{expected_memory_id}",
                assumptions,
            )
            self.assertIn(
                f"recall:influence_type:prior_episodic:{expected_memory_id}",
                assumptions,
            )
            self.assertEqual(
                run_b["memory_influence"]["memory_ids_used"],
                context["memory_influence"]["memory_ids_used"],
            )

            # Durability: assumptions persisted in the store, not just in memory
            state = json.loads(ctx.store_path.read_text(encoding="utf-8"))
            plan_b = next(
                p for p in state["plans"] if p["plan_id"] == run_b["plan"]["plan_id"]
            )
            self.assertIn(f"recall:prior_run:{run_a['run']['run_id']}", plan_b["assumptions"])
            self.assertIn(f"recall:memory_id:{expected_memory_id}", plan_b["assumptions"])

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
            self.assertIsNone(result["memory_influence"])


if __name__ == "__main__":
    unittest.main()
