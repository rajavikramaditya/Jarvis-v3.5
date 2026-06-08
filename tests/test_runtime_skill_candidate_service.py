# =========================================================
# FILE: tests/test_runtime_skill_candidate_service.py
# JARVIS v3.5 - SKILL CANDIDATE SERVICE (Phase 12)
# =========================================================

import json
import tempfile
import unittest
from pathlib import Path

from core.services.experience_reuse_service import ExperienceReuseService
from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime
from core.services.runtime_learning_harness import RuntimeLearningHarness
from core.services.runtime_lifecycle_orchestrator import run_goal_to_artifact
from core.services.runtime_outcome_harness import RuntimeOutcomeHarness
from core.services.runtime_skill_candidate_service import RuntimeSkillCandidateService
from core.services.runtime_store import RuntimeStore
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

    def outcome_harness(self):
        return RuntimeOutcomeHarness(self.runtime(), self.memory_service())

    def write(self, name="sample.txt", body="body"):
        (self.base / name).write_text(body, encoding="utf-8")


GOAL = {"goal": "read_file", "path": "sample.txt"}


class RuntimeSkillCandidateServiceTests(unittest.TestCase):
    def test_single_success_does_not_create_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            run_a = ctx.outcome_harness().run(GOAL, str(ctx.base))

            service = RuntimeSkillCandidateService(ctx.memory_service())
            evaluation = service.evaluate_after_success(run_a)

            self.assertFalse(evaluation["created"])
            self.assertEqual(evaluation["reason"], "insufficient_verified_successes")
            self.assertEqual(evaluation["success_count"], 1)
            self.assertIsNone(evaluation["skill_candidate"])
            self.assertEqual(service.recall_for_goal(GOAL), [])

    def test_repeated_verified_success_creates_inactive_candidate_with_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            run_a = ctx.outcome_harness().run(GOAL, str(ctx.base))
            run_b = ctx.outcome_harness().run(GOAL, str(ctx.base))

            service = RuntimeSkillCandidateService(ctx.memory_service())
            recalled = service.recall_for_goal(GOAL)
            self.assertEqual(len(recalled), 1)

            candidate = recalled[0]
            self.assertGreaterEqual(candidate["success_count"], 2)
            self.assertIsNotNone(candidate)
            self.assertEqual(candidate["promotion_status"], "candidate")
            self.assertEqual(candidate["status"], "archived")

            provenance = candidate["provenance"]
            self.assertIn(run_a["run"]["run_id"], provenance["supporting_run_ids"])
            self.assertIn(run_b["run"]["run_id"], provenance["supporting_run_ids"])
            self.assertGreaterEqual(len(provenance["verification_ids"]), 2)
            self.assertGreaterEqual(len(provenance["artifact_ids"]), 2)

            stored = ctx.memory_service().get(candidate["skill_id"])
            self.assertIsNotNone(stored)
            self.assertEqual(stored.source, "runtime_skill_candidate")
            self.assertEqual(stored.memory_kind, "procedural")
            metadata = json.loads(stored.summary_text)
            self.assertEqual(metadata["promotion_status"], "candidate")
            self.assertGreaterEqual(metadata["success_count"], 2)

    def test_candidate_can_be_recalled_for_goal(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            ctx.outcome_harness().run(GOAL, str(ctx.base))
            run_b = ctx.outcome_harness().run(GOAL, str(ctx.base))

            service = RuntimeSkillCandidateService(ctx.memory_service())
            service.evaluate_after_success(run_b)

            recalled = service.recall_for_goal(GOAL)
            self.assertEqual(len(recalled), 1)
            self.assertEqual(recalled[0]["goal_key"], "read_file sample.txt")

    def test_candidate_can_be_rejected_and_excluded_from_recall(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            ctx.outcome_harness().run(GOAL, str(ctx.base))
            run_b = ctx.outcome_harness().run(GOAL, str(ctx.base))

            service = RuntimeSkillCandidateService(ctx.memory_service())
            evaluation = service.evaluate_after_success(run_b)
            skill_id = evaluation["skill_candidate"]["skill_id"]

            rejected = service.reject(skill_id, reason="bad_workflow")
            self.assertEqual(rejected["status"], "rejected")
            self.assertEqual(rejected["reason"], "bad_workflow")
            self.assertEqual(service.recall_for_goal(GOAL), [])

    def test_learning_harness_creates_candidate_on_second_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            harness = RuntimeLearningHarness(ctx.runtime(), ctx.memory_service())

            first = run_goal_to_artifact(
                GOAL,
                str(ctx.base),
                store_path=str(ctx.store_path),
            )
            out = harness.process(first)
            self.assertIsNone(out["skill_evaluation"]["skill_candidate"])

            second = run_goal_to_artifact(
                GOAL,
                str(ctx.base),
                store_path=str(ctx.store_path),
            )
            out = harness.process(second)
            self.assertIsNotNone(out["skill_evaluation"]["skill_candidate"])
            self.assertTrue(
                out["skill_evaluation"]["created"] or out["skill_evaluation"]["updated"],
            )

    def test_reuse_service_surfaces_skill_candidates_in_planning_hints(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            ctx.outcome_harness().run(GOAL, str(ctx.base))
            run_b = ctx.outcome_harness().run(GOAL, str(ctx.base))

            RuntimeSkillCandidateService(ctx.memory_service()).evaluate_after_success(run_b)

            reuse = ExperienceReuseService(ctx.runtime(), ctx.memory_service()).retrieve(GOAL)
            self.assertEqual(len(reuse["prior_skill_candidates"]), 1)
            self.assertTrue(
                any(h.startswith("hint:skill_candidate:") for h in reuse["planning_hints"]),
            )

    def test_outcome_harness_injects_skill_candidates_into_planning_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _Ctx(tmp)
            ctx.write()
            ctx.outcome_harness().run(GOAL, str(ctx.base))
            run_b = ctx.outcome_harness().run(GOAL, str(ctx.base))
            RuntimeSkillCandidateService(ctx.memory_service()).evaluate_after_success(run_b)

            run_c = ctx.outcome_harness().run(GOAL, str(ctx.base))
            planning = run_c.get("planning_context") or {}
            self.assertEqual(len(planning.get("prior_skill_candidates") or []), 1)
            self.assertTrue(
                any(h.startswith("hint:skill_candidate:") for h in planning.get("planning_hints") or []),
            )


if __name__ == "__main__":
    unittest.main()
