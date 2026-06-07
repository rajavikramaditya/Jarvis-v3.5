import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import GoalRequest, PlanRecord, RunRecord
from core.services.plan_draft import PlanDraftService


FORBIDDEN_MODULES = {
    "main",
    "core.orchestrator",
    "core.conversation_state",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.services.runtime",
    "core.services.runtime_store",
    "core.services.runtime_link",
    "core.services.runtime_cli",
    "core.adapters.runtime",
    "core.services.voice_runtime_bridge",
    "core.adapters.voice_runtime",
}


def _run_record(
    run_id="run-plan-draft-1",
    title="Draft plan run",
    objective="Produce a deterministic draft plan",
):
    return RunRecord(
        run_id=run_id,
        title=title,
        objective=objective,
        status="pending",
        created_at="run-created-at",
        updated_at="run-updated-at",
    )


def _goal(
    goal_id="goal-plan-draft-1",
    title="Draft plan goal",
    objective="Produce a deterministic draft plan",
):
    return GoalRequest(
        goal_id=goal_id,
        title=title,
        objective=objective,
        constraints=["local-only"],
        acceptance_criteria=["draft_plan_created"],
    )


class PlanDraftServiceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.service = PlanDraftService()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.temp_dir = Path(self._tmpdir.name)

    def test_valid_draft_plan_from_run_record(self):
        run = _run_record()
        result = self.service.draft_plan(run)

        self.assertEqual(result["service"], "plan_draft")
        self.assertFalse(result["persisted"])
        self.assertFalse(result["planning_complete"])

        draft = result["draft"]
        self.assertEqual(draft["plan_id"], "plan-draft-run-plan-draft-1")
        self.assertEqual(draft["run_id"], run.run_id)
        self.assertEqual(draft["status"], "draft")
        self.assertEqual(
            draft["assumptions"],
            ["Run scope aligns with: Draft plan run"],
        )
        self.assertEqual(
            draft["open_questions"],
            ["What steps are required to: Produce a deterministic draft plan?"],
        )
        self.assertEqual(
            draft["completion_tests"],
            ["Objective satisfied: Produce a deterministic draft plan"],
        )
        self.assertEqual(draft["created_at"], "plan-draft-at-run-plan-draft-1")

        restored = PlanRecord.from_dict(draft)
        self.assertIsInstance(restored, PlanRecord)

    def test_valid_draft_plan_from_goal_request(self):
        goal = _goal()
        result = self.service.draft_plan(goal)

        draft = result["draft"]
        self.assertEqual(draft["run_id"], goal.goal_id)
        self.assertEqual(draft["assumptions"], ["Constraint: local-only"])
        self.assertEqual(
            draft["open_questions"],
            ["What evidence satisfies: draft_plan_created?"],
        )
        self.assertEqual(draft["completion_tests"], ["draft_plan_created"])

    def test_invalid_input_fails_closed(self):
        invalid_subjects = [None, {}, "", object(), 42, ["run"]]

        for subject in invalid_subjects:
            with self.subTest(subject=subject):
                with self.assertRaises(ValueError):
                    self.service.draft_plan(subject)

    def test_draft_plan_output_is_deterministic(self):
        run = _run_record()

        first = self.service.draft_plan(run)
        second = self.service.draft_plan(run)

        self.assertEqual(first, second)

    def test_draft_plan_has_no_persistence_side_effects(self):
        marker = self.temp_dir / "marker.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = set(self.temp_dir.iterdir())

        self.service.draft_plan(_run_record())
        self.service.draft_plan(_goal())

        after = set(self.temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "unchanged")

    def test_plan_draft_service_has_no_forbidden_imports(self):
        source = (self.root / "core/services/plan_draft.py").read_text(encoding="utf-8")
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined_imports = "\n".join(import_lines)

        self.assertEqual(import_lines, ["from core.contracts.runtime import GoalRequest, PlanRecord, RunRecord"])
        self.assertNotIn("core.orchestrator", joined_imports)
        self.assertNotIn("core.services.runtime", joined_imports)
        self.assertNotIn("core.services.runtime_store", joined_imports)
        self.assertNotIn("ai.reasoning_engine", joined_imports)

    def test_importing_plan_draft_does_not_import_forbidden_modules(self):
        for module_name in {"core.services.plan_draft"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.plan_draft")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())


if __name__ == "__main__":
    unittest.main()
