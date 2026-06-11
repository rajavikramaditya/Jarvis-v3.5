# JARVIS v4 - IDENTITY AND STATUS STATE TESTS (Learning Brain Checkpoint 3)

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.contracts.v4.identity_state import IdentityState
from core.contracts.v4.runtime_bridge import V4RuntimeBridgePayload, V4RuntimeBridgeResult
from core.contracts.v4.status_state import StatusFactBundle
import core.services.v4.response_composer as response_composer_module
from core.services.v4.identity_state import (
    default_identity_state_path,
    load_identity_state,
    try_load_identity_state,
)
from core.services.v4.response_composer import (
    IDENTITY_ANSWER_SOURCE_LABEL,
    STATUS_ANSWER_SOURCE_LABEL,
    compose_owner_response,
)
from core.services.v4.status_aggregator import aggregate_status_facts, default_project_status_path
from tests.v4_eval_helpers import run_v4_cli


def _identity_result() -> V4RuntimeBridgeResult:
    return V4RuntimeBridgeResult(
        status="ready",
        raw_user_goal="who are you",
        goal_intake_summary={
            "interpreted_goal": "Handle identity inquiry pending verified identity state.",
            "goal_type": "identity",
        },
        intent_decision_summary={},
        memory_decision_summary={},
        plan_summary={"goal_summary": "identity", "task_count": 1, "evidence_required": []},
        v35_payload=V4RuntimeBridgePayload(
            goal_input={"goal": "inspect", "path": "PROJECT_STATUS.md"},
            goal_request={"goal": "inspect", "path": "PROJECT_STATUS.md"},
            planning_context={"goal_type": "identity"},
            runtime_eligible=False,
            authoritative_entry="run_goal_outcome",
        ),
        approval_required=False,
        verification_required=False,
        runtime_called=False,
        evidence_debug_summary={"provider_status": "unconfigured", "used_fallback": True},
    )


def _status_result() -> V4RuntimeBridgeResult:
    return V4RuntimeBridgeResult(
        status="ready",
        raw_user_goal="what is your status",
        goal_intake_summary={
            "interpreted_goal": "Handle status inquiry pending verified status state.",
            "goal_type": "status_request",
        },
        intent_decision_summary={},
        memory_decision_summary={},
        plan_summary={"goal_summary": "status", "task_count": 1, "evidence_required": []},
        v35_payload=V4RuntimeBridgePayload(
            goal_input={"goal": "inspect", "path": "PROJECT_STATUS.md"},
            goal_request={"goal": "inspect", "path": "PROJECT_STATUS.md"},
            planning_context={"goal_type": "status_request"},
            runtime_eligible=False,
            authoritative_entry="run_goal_outcome",
        ),
        approval_required=False,
        verification_required=False,
        runtime_called=False,
        evidence_debug_summary={"provider_status": "unconfigured", "used_fallback": True},
    )


def _sample_identity_state(*, assistant_name: str = "Fixture JARVIS") -> IdentityState:
    return IdentityState(
        assistant_name=assistant_name,
        owner_defined_purpose="fixture purpose",
        current_version_or_layer="fixture layer",
        certified_kernel_dependency="fixture kernel",
        current_mode="fixture mode",
        release_status="blocked",
        owner_acceptance_status="pending",
        safety_boundary="fixture safety boundary",
        source_path="tests/fixture_identity_state.json",
        last_updated="2026-06-11",
    )


class IdentityStateLoaderTests(unittest.TestCase):
    def test_identity_state_loads_from_external_json(self):
        path = default_identity_state_path()
        self.assertTrue(path.is_file())
        state = load_identity_state(path)
        self.assertEqual(state.assistant_name, "JARVIS")
        self.assertIn("default_identity_state.json", state.source_path)

    def test_invalid_identity_state_fails_safely(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_path = Path(tmp_dir) / "bad_identity.json"
            bad_path.write_text("{not-json", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_identity_state(bad_path)
            self.assertIsNone(try_load_identity_state(bad_path))

    def test_missing_identity_state_returns_none_for_safe_loader(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing = Path(tmp_dir) / "missing_identity.json"
            self.assertIsNone(try_load_identity_state(missing))


class IdentityComposerTests(unittest.TestCase):
    def test_identity_answer_comes_from_state_facts_not_python_strings(self):
        composed = compose_owner_response(_identity_result(), load_config_from_env=False)
        self.assertIn(IDENTITY_ANSWER_SOURCE_LABEL, composed.body)
        self.assertIn("Assistant name: JARVIS", composed.body)
        self.assertIn("Owner acceptance status: pending", composed.body)
        self.assertNotIn("I am JARVIS v4", composed.body)
        self.assertNotIn("routing only", composed.body)

    def test_changing_identity_fixture_changes_answer_without_composer_code_changes(self):
        alpha = _sample_identity_state(assistant_name="Alpha Assistant")
        beta = _sample_identity_state(assistant_name="Beta Assistant")
        out_alpha = compose_owner_response(
            _identity_result(),
            load_config_from_env=False,
            identity_state=alpha,
        ).body
        out_beta = compose_owner_response(
            _identity_result(),
            load_config_from_env=False,
            identity_state=beta,
        ).body
        self.assertIn("Alpha Assistant", out_alpha)
        self.assertNotIn("Beta Assistant", out_alpha)
        self.assertIn("Beta Assistant", out_beta)

    def test_missing_identity_state_renders_honest_limitation(self):
        composed = compose_owner_response(
            _identity_result(),
            load_config_from_env=False,
            identity_state=None,
        )
        self.assertIn("Verified assistant facts are not available", composed.body)


class StatusAggregatorTests(unittest.TestCase):
    def test_status_aggregator_reads_project_status(self):
        bundle = aggregate_status_facts(load_config_from_env=False)
        self.assertTrue(default_project_status_path().is_file())
        self.assertIn("PROJECT_STATUS.md", "; ".join(bundle.source_paths))
        self.assertIn("Learning Brain", bundle.active_checkpoint)
        self.assertEqual(bundle.owner_ready_status, "blocked")
        self.assertEqual(bundle.tag_status, "blocked")
        self.assertEqual(bundle.stage3_status, "not started")

    def test_status_answer_does_not_claim_owner_ready_or_tag_ready(self):
        composed = compose_owner_response(_status_result(), load_config_from_env=False)
        self.assertIn(STATUS_ANSWER_SOURCE_LABEL, composed.body)
        self.assertIn("Owner-ready status: blocked", composed.body)
        self.assertIn("Tag status: blocked", composed.body)
        self.assertIn("Owner-ready intelligence remains blocked", composed.body)
        self.assertNotIn("tag ready", composed.body.lower())
        self.assertNotIn("owner accepted", composed.body.lower())

    def test_changing_status_fixture_changes_answer_without_composer_code_changes(self):
        bundle_a = StatusFactBundle(
            active_checkpoint="Checkpoint A",
            owner_ready_status="blocked",
            tag_status="blocked",
            stage3_status="not started",
            provider_status="unconfigured",
            memory_storage_status="present",
            latest_verification_summary="A summary",
            working_tree_status="clean",
            capability_health_summary="available=1",
            source_paths=("tests.a",),
            limitations=(),
        )
        bundle_b = StatusFactBundle(
            active_checkpoint="Checkpoint B",
            owner_ready_status="blocked",
            tag_status="blocked",
            stage3_status="not started",
            provider_status="unconfigured",
            memory_storage_status="present",
            latest_verification_summary="B summary",
            working_tree_status="clean",
            capability_health_summary="available=2",
            source_paths=("tests.b",),
            limitations=(),
        )
        out_a = compose_owner_response(
            _status_result(),
            load_config_from_env=False,
            status_fact_bundle=bundle_a,
        ).body
        out_b = compose_owner_response(
            _status_result(),
            load_config_from_env=False,
            status_fact_bundle=bundle_b,
        ).body
        self.assertIn("Checkpoint A", out_a)
        self.assertNotIn("Checkpoint B", out_a)
        self.assertIn("Checkpoint B", out_b)


class IdentityStatusCliTests(unittest.TestCase):
    def test_identity_cli_uses_state_facts(self):
        _, out = run_v4_cli("who are you")
        self.assertIn("Goal type: identity", out)
        self.assertIn(IDENTITY_ANSWER_SOURCE_LABEL, out)
        self.assertIn("default_identity_state.json", out)
        self.assertNotIn("I am JARVIS v4", out)
        self.assertIn("Runtime called: no", out)

    def test_status_cli_uses_status_facts(self):
        _, out = run_v4_cli("what is your status")
        self.assertIn("Goal type: status_request", out)
        self.assertIn(STATUS_ANSWER_SOURCE_LABEL, out)
        self.assertIn("PROJECT_STATUS.md", out)
        self.assertIn("Runtime called: no", out)

    def test_capabilities_still_use_registry(self):
        _, out = run_v4_cli("what can you do")
        self.assertIn("capability registry facts", out)
        self.assertIn("default_capabilities.json", out)


class ComposerKnowledgeBoundaryTests(unittest.TestCase):
    def test_composer_contains_no_fixed_identity_or_status_answer_tables(self):
        self.assertFalse(hasattr(response_composer_module, "_SYSTEM_BASELINE_MESSAGES"))
        self.assertFalse(hasattr(response_composer_module, "_IDENTITY_ANSWER_MESSAGES"))
        self.assertFalse(hasattr(response_composer_module, "_STATUS_ANSWER_MESSAGES"))


if __name__ == "__main__":
    unittest.main()
