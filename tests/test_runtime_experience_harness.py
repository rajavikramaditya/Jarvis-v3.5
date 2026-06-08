# =========================================================
# FILE: tests/test_runtime_experience_harness.py
# JARVIS v3.5 - RUN HISTORY + EXPERIENCE REUSE (CP178-CP181)
# =========================================================

import tempfile
import unittest
from pathlib import Path

from core.services.experience_aware_planning_context import ExperienceAwarePlanningContext
from core.services.experience_reuse_service import ExperienceReuseService
from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime
from core.services.runtime_experience_harness import RuntimeExperienceHarness
from core.services.runtime_experience_index import RuntimeExperienceIndex
from core.services.runtime_outcome_harness import RuntimeOutcomeHarness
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

    def outcome_harness(self):
        return RuntimeOutcomeHarness(self.runtime(), self.memory_service())

    def experience_harness(self):
        return RuntimeExperienceHarness(self.runtime(), self.memory_service())

    def write(self, name="sample.txt", body="body"):
        (self.base / name).write_text(body, encoding="utf-8")


GOAL = {"goal": "read_file", "path": "sample.txt"}


class RuntimeExperienceIndexTests(unittest.TestCase):
    def test_lookup_empty_before_any_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            index = RuntimeExperienceIndex(ctx.memory_service())
            result = index.lookup(GOAL)

            self.assertEqual(result["count"], 0)
            self.assertEqual(result["entries"], [])
            self.assertEqual(result["matched_runs"], [])

    def test_index_all_groups_successful_episodes(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            ctx.outcome_harness().run(GOAL, str(ctx.base))

            index = RuntimeExperienceIndex(ctx.memory_service())
            all_index = index.index_all()

            self.assertEqual(all_index["entry_count"], 1)
            self.assertEqual(all_index["goal_count"], 1)
            self.assertIn("read_file sample.txt", all_index["by_goal"])


class ExperienceReuseServiceTests(unittest.TestCase):
    def test_retrieve_returns_artifacts_reflections_assumptions(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            run_a = ctx.outcome_harness().run(GOAL, str(ctx.base))

            service = ExperienceReuseService(ctx.runtime(), ctx.memory_service())
            reuse = service.retrieve(GOAL)

            self.assertTrue(reuse["has_prior_experience"])
            self.assertEqual(reuse["experience_count"], 1)
            self.assertIn(run_a["run"]["run_id"], reuse["prior_runs"])
            self.assertEqual(len(reuse["prior_artifacts"]), 1)
            self.assertEqual(len(reuse["prior_reflections"]), 1)
            self.assertEqual(len(reuse["prior_assumptions"]), 1)
            self.assertIsInstance(reuse["prior_assumptions"][0]["assumptions"], list)

    def test_retrieve_empty_without_prior_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            reuse = ExperienceReuseService(ctx.runtime(), ctx.memory_service()).retrieve(GOAL)

            self.assertFalse(reuse["has_prior_experience"])
            self.assertEqual(reuse["prior_artifacts"], [])
            self.assertEqual(reuse["prior_reflections"], [])
            self.assertEqual(reuse["prior_assumptions"], [])
            self.assertEqual(reuse["prior_corrections"], [])
            self.assertEqual(reuse["prior_replay_cases"], [])
            self.assertEqual(reuse["prior_skill_candidates"], [])

    def test_retrieve_includes_corrections_after_failed_outcome(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.outcome_harness().run(
                {"goal": "read_file", "path": "missing.txt"},
                str(ctx.base),
            )

            reuse = ExperienceReuseService(ctx.runtime(), ctx.memory_service()).retrieve(
                {"goal": "read_file", "path": "missing.txt"},
            )

            self.assertEqual(len(reuse["prior_corrections"]), 1)
            self.assertEqual(len(reuse["prior_replay_cases"]), 1)
            self.assertTrue(
                any(h.startswith("hint:correction:") for h in reuse["planning_hints"]),
            )
            self.assertTrue(
                any(h.startswith("hint:replay_case:") for h in reuse["planning_hints"]),
            )


class ExperienceAwarePlanningContextTests(unittest.TestCase):
    def test_build_extends_recall_with_hints(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            run_a = ctx.outcome_harness().run(GOAL, str(ctx.base))

            context = ExperienceAwarePlanningContext(
                ctx.memory_service(),
                ctx.runtime(),
            ).build(GOAL)

            self.assertTrue(context["has_prior_experience"])
            self.assertGreaterEqual(context["recall_count"], 1)
            self.assertIn(run_a["run"]["run_id"], context["prior_runs"])
            self.assertEqual(len(context["reusable_artifacts"]), 1)
            self.assertTrue(any(h.startswith("hint:reuse_run:") for h in context["planning_hints"]))
            self.assertTrue(
                any(h.startswith("hint:reuse_artifact:") for h in context["planning_hints"]),
            )
            self.assertTrue(
                any(h.startswith("hint:prior_lesson:") for h in context["planning_hints"]),
            )


class RuntimeExperienceHarnessTests(unittest.TestCase):
    def test_query_similar_before_any_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            result = ctx.experience_harness().query_similar(GOAL)

            self.assertEqual(result["question"], "have_i_solved_similar_before")
            self.assertTrue(result["answered"])
            self.assertFalse(result["has_prior_experience"])
            self.assertEqual(result["experience_count"], 0)

    def test_query_similar_after_prior_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            run_a = ctx.outcome_harness().run(GOAL, str(ctx.base))

            result = ctx.experience_harness().query_similar(GOAL)

            self.assertTrue(result["has_prior_experience"])
            self.assertEqual(result["experience_count"], 1)
            self.assertIn(run_a["run"]["run_id"], result["reuse"]["prior_runs"])
            self.assertEqual(len(result["reuse"]["prior_artifacts"]), 1)
            self.assertEqual(len(result["reuse"]["prior_reflections"]), 1)
            self.assertEqual(len(result["reuse"]["prior_assumptions"]), 1)
            self.assertTrue(result["planning_context"]["has_prior_experience"])
            self.assertTrue(result["planning_context"]["planning_hints"])

    def test_unrelated_goal_has_no_prior_experience(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            ctx.outcome_harness().run(GOAL, str(ctx.base))

            result = ctx.experience_harness().query_similar(
                {"goal": "read_file", "path": "other.txt"},
            )

            self.assertFalse(result["has_prior_experience"])

    def test_harness_rejects_invalid_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            with self.assertRaises(ValueError):
                RuntimeExperienceHarness(object(), ctx.memory_service())
            with self.assertRaises(ValueError):
                RuntimeExperienceHarness(ctx.runtime(), object())


if __name__ == "__main__":
    unittest.main()
