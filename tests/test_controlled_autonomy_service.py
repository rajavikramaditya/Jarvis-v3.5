# =========================================================
# FILE: tests/test_controlled_autonomy_service.py
# JARVIS v3.5 - CONTROLLED AUTONOMY (Phase 17)
# =========================================================

import tempfile
import unittest
from pathlib import Path

from core.services.autonomy_event_log import AutonomyEventLog
from core.services.autonomy_proposal_store import AutonomyProposalStore
from core.services.autonomy_runtime_harness import AutonomyRuntimeHarness
from core.services.controlled_autonomy_service import ControlledAutonomyService
from core.services.runtime_outcome_harness import AUTHORITATIVE_ENTRY


GOAL = {"goal": "read_file", "path": "sample.txt"}


class ControlledAutonomyServiceTests(unittest.TestCase):
    def _service(self, tmp):
        store = AutonomyProposalStore(Path(tmp) / "autonomy.json")
        log = AutonomyEventLog(Path(tmp) / "autonomy.events.jsonl")
        return ControlledAutonomyService(store, log)

    def test_autonomy_disabled_blocks_proposals(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = self._service(tmp)
            with self.assertRaises(ValueError) as error:
                service.create_proposal(
                    goal_input=GOAL,
                    suggestion_text="Re-read sample file",
                )
            self.assertEqual(str(error.exception), "autonomy_disabled")

    def test_proactive_suggestion_can_be_created_when_enabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = self._service(tmp)
            service.enable()
            proposal = service.create_proposal(
                goal_input=GOAL,
                suggestion_text="Re-read sample file",
            )

            self.assertEqual(proposal["status"], "proposed")
            self.assertEqual(proposal["goal_input"], GOAL)
            self.assertEqual(proposal["risk_level"], "read")

    def test_user_approval_is_required_before_goal_conversion(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = self._service(tmp)
            service.enable()
            proposal = service.create_proposal(
                goal_input=GOAL,
                suggestion_text="Re-read sample file",
            )

            with self.assertRaises(ValueError):
                service.to_goal(proposal["proposal_id"])

            service.approve(
                proposal["proposal_id"],
                decided_by="user",
                rationale="looks safe",
            )
            self.assertEqual(service.to_goal(proposal["proposal_id"]), GOAL)

    def test_reject_and_expire_states_are_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = self._service(tmp)
            service.enable()
            first = service.create_proposal(
                goal_input=GOAL,
                suggestion_text="First suggestion",
            )
            second = service.create_proposal(
                goal_input=GOAL,
                suggestion_text="Second suggestion",
            )

            rejected = service.reject(
                first["proposal_id"],
                decided_by="user",
                rationale="not now",
            )
            expired = service.expire(second["proposal_id"])

            self.assertEqual(rejected["status"], "rejected")
            self.assertEqual(expired["status"], "expired")

    def test_autonomy_actions_are_logged(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = self._service(tmp)
            service.enable()
            proposal = service.create_proposal(
                goal_input=GOAL,
                suggestion_text="Re-read sample file",
            )
            service.approve(proposal["proposal_id"], decided_by="user")

            events = service.list_events()
            event_types = [event["event_type"] for event in events]
            self.assertIn("autonomy_enabled", event_types)
            self.assertIn("proposal_created", event_types)
            self.assertIn("proposal_approved", event_types)

    def test_autonomy_can_be_disabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = self._service(tmp)
            service.enable()
            service.disable()

            self.assertFalse(service.get_settings()["enabled"])
            with self.assertRaises(ValueError):
                service.create_proposal(
                    goal_input=GOAL,
                    suggestion_text="Should fail",
                )

    def test_external_risk_levels_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = self._service(tmp)
            service.enable()
            with self.assertRaises(ValueError):
                service.create_proposal(
                    goal_input=GOAL,
                    suggestion_text="Dangerous",
                    risk_level="external_write",
                )


class AutonomyRuntimeHarnessTests(unittest.TestCase):
    def _paths(self, tmp):
        base = Path(tmp) / "base"
        base.mkdir()
        (base / "sample.txt").write_text("hello", encoding="utf-8")
        return {
            "base_dir": str(base),
            "store_path": str(Path(tmp) / "store.json"),
            "memory_path": str(Path(tmp) / "memory.json"),
            "autonomy_store_path": str(Path(tmp) / "autonomy.json"),
            "autonomy_log_path": str(Path(tmp) / "autonomy.events.jsonl"),
        }

    def test_approved_proposal_executes_via_authoritative_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            harness = AutonomyRuntimeHarness(
                store_path=paths["autonomy_store_path"],
                event_log_path=paths["autonomy_log_path"],
            )
            harness.autonomy_service.enable()
            proposal = harness.autonomy_service.create_proposal(
                goal_input=GOAL,
                suggestion_text="Re-read sample file",
            )
            harness.autonomy_service.approve(
                proposal["proposal_id"],
                decided_by="user",
            )

            result = harness.execute_approved_proposal(
                proposal["proposal_id"],
                base_dir=paths["base_dir"],
                store_path=paths["store_path"],
                memory_path=paths["memory_path"],
            )

            self.assertEqual(result["authoritative_entry"], AUTHORITATIVE_ENTRY)
            self.assertTrue(result["completed"])
            self.assertTrue(result["verified"])
            self.assertIsNotNone(result["artifact"])
            self.assertGreaterEqual(len(result["memory_records"]), 1)
            self.assertIsNotNone(result["reflection"])
            self.assertIn("verification", result["lifecycle_stages"])
            self.assertIn("artifact", result["lifecycle_stages"])

    def test_proposed_proposal_cannot_execute(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            harness = AutonomyRuntimeHarness(
                store_path=paths["autonomy_store_path"],
                event_log_path=paths["autonomy_log_path"],
            )
            harness.autonomy_service.enable()
            proposal = harness.autonomy_service.create_proposal(
                goal_input=GOAL,
                suggestion_text="Re-read sample file",
            )

            with self.assertRaises(ValueError):
                harness.execute_approved_proposal(
                    proposal["proposal_id"],
                    base_dir=paths["base_dir"],
                    store_path=paths["store_path"],
                    memory_path=paths["memory_path"],
                )

    def test_rejected_proposal_cannot_execute(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._paths(tmp)
            harness = AutonomyRuntimeHarness(
                store_path=paths["autonomy_store_path"],
                event_log_path=paths["autonomy_log_path"],
            )
            harness.autonomy_service.enable()
            proposal = harness.autonomy_service.create_proposal(
                goal_input=GOAL,
                suggestion_text="Re-read sample file",
            )
            harness.autonomy_service.reject(
                proposal["proposal_id"],
                decided_by="user",
            )

            with self.assertRaises(ValueError):
                harness.execute_approved_proposal(
                    proposal["proposal_id"],
                    base_dir=paths["base_dir"],
                    store_path=paths["store_path"],
                    memory_path=paths["memory_path"],
                )


if __name__ == "__main__":
    unittest.main()
