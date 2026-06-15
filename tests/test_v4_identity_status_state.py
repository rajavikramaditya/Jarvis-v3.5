# JARVIS v4 - IDENTITY AND STATUS STATE TESTS (Learning Brain Checkpoint 4)

import json
import tempfile
import unittest
from pathlib import Path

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
from core.services.v4.semantic_intake import resolve_evidence_answer_goal_type
from core.services.v4.knowledge_graph import build_graph_dependency_bundle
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

    def test_identity_json_contains_structured_fields_not_answer_paragraphs(self):
        payload = json.loads(default_identity_state_path().read_text(encoding="utf-8"))
        allowed_keys = {
            "state_version",
            "assistant_name",
            "owner_defined_purpose",
            "current_version_or_layer",
            "certified_kernel_dependency",
            "current_mode",
            "release_status",
            "owner_acceptance_status",
            "safety_boundary",
            "last_updated",
        }
        self.assertTrue(allowed_keys.issuperset(payload.keys()))
        for key, value in payload.items():
            if key == "state_version":
                continue
            self.assertIsInstance(value, str)
            self.assertLessEqual(len(value.split()), 30, msg=key)
            lowered = value.lower()
            self.assertNotIn("i am jarvis", lowered)
            self.assertNotIn("i can help with", lowered)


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
        self.assertTrue(
            "Stage 2F" in bundle.active_checkpoint or "S2F-M10" in bundle.active_checkpoint,
            bundle.active_checkpoint,
        )
        self.assertIn("Memory OS", bundle.active_checkpoint)
        self.assertEqual(bundle.owner_ready_status, "blocked")
        self.assertEqual(bundle.tag_status, "blocked")
        self.assertIn(bundle.stage3_status, {"unknown", "not started"})

    def test_status_answer_does_not_claim_owner_ready_or_tag_ready(self):
        composed = compose_owner_response(_status_result(), load_config_from_env=False)
        self.assertIn(STATUS_ANSWER_SOURCE_LABEL, composed.body)
        self.assertIn("Owner-ready status: blocked", composed.body)
        self.assertIn("Tag status: blocked", composed.body)
        self.assertNotIn("Owner-ready intelligence remains blocked", composed.body)
        self.assertNotIn("tag ready", composed.body.lower())
        self.assertNotIn("owner accepted", composed.body.lower())

    def test_composer_does_not_claim_owner_ready_unless_bundle_supplies(self):
        bundle = StatusFactBundle(
            active_checkpoint="Fixture checkpoint",
            owner_ready_status="unknown",
            tag_status="unknown",
            stage3_status="unknown",
            provider_status="unconfigured",
            memory_storage_status="unknown",
            latest_verification_summary="unknown",
            working_tree_status="unknown",
            capability_health_summary="unknown",
            source_paths=("tests.fixture",),
            limitations=(),
        )
        composed = compose_owner_response(
            _status_result(),
            load_config_from_env=False,
            status_fact_bundle=bundle,
        )
        self.assertIn("Owner-ready status: unknown", composed.body)
        self.assertNotIn("Owner-ready intelligence remains blocked", composed.body)
        self.assertNotIn("tag remains blocked", composed.body.lower())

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

    def test_missing_project_status_reports_unknown_not_invented_truth(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            bundle = aggregate_status_facts(
                project_status_path=Path(tmp_dir) / "missing_PROJECT_STATUS.md",
                load_config_from_env=False,
                repo_root=Path(__file__).resolve().parents[1],
            )
            self.assertEqual(bundle.active_checkpoint, "unknown")
            self.assertEqual(bundle.owner_ready_status, "unknown")
            self.assertEqual(bundle.tag_status, "unknown")
            self.assertEqual(bundle.stage3_status, "unknown")
            self.assertIn("PROJECT_STATUS.md unavailable", bundle.limitations)

    def test_status_aggregator_changes_when_project_status_fixture_changes(self):
        fixture_a = """## Current Checkpoint

**Checkpoint ID:** Learning Brain Checkpoint A

**Status:** **Checkpoint A complete — owner-ready intelligence blocked. Stage 3 not started.**

## Last Verified Checkpoint

**Result:** A result
**Status:** **Checkpoint A COMPLETE**

## v5 Certification

**Tag `v5.0.0`:** **BLOCKED**
"""
        fixture_b = """## Current Checkpoint

**Checkpoint ID:** Learning Brain Checkpoint B

**Status:** **Checkpoint B complete — owner-ready intelligence blocked. Stage 3 not started.**

## Last Verified Checkpoint

**Result:** B result
**Status:** **Checkpoint B COMPLETE**

## v5 Certification

**Tag `v5.0.0`:** **BLOCKED**
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            path_a = Path(tmp_dir) / "PROJECT_STATUS_a.md"
            path_b = Path(tmp_dir) / "PROJECT_STATUS_b.md"
            path_a.write_text(fixture_a, encoding="utf-8")
            path_b.write_text(fixture_b, encoding="utf-8")
            bundle_a = aggregate_status_facts(
                project_status_path=path_a,
                load_config_from_env=False,
                repo_root=Path(__file__).resolve().parents[1],
            )
            bundle_b = aggregate_status_facts(
                project_status_path=path_b,
                load_config_from_env=False,
                repo_root=Path(__file__).resolve().parents[1],
            )
            self.assertIn("Checkpoint A", bundle_a.active_checkpoint)
            self.assertIn("Checkpoint B", bundle_b.active_checkpoint)
            self.assertIn("A result", bundle_a.latest_verification_summary)
            self.assertIn("B result", bundle_b.latest_verification_summary)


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

    def test_dataset_prep_status_cli_uses_project_status(self):
        _, out = run_v4_cli(
            "Next checkpoint kya hai aur dataset prep ke baad kyun?"
        )
        self.assertIn("Goal type: status_request", out)
        self.assertIn("Next allowed checkpoint:", out)
        self.assertIn("Training dataset prep", out)
        self.assertNotIn("Clarification needed.", out)


class ComposerKnowledgeBoundaryTests(unittest.TestCase):
    def test_composer_contains_no_fixed_identity_or_status_answer_tables(self):
        self.assertFalse(hasattr(response_composer_module, "_SYSTEM_BASELINE_MESSAGES"))
        self.assertFalse(hasattr(response_composer_module, "_IDENTITY_ANSWER_MESSAGES"))
        self.assertFalse(hasattr(response_composer_module, "_STATUS_ANSWER_MESSAGES"))

    def test_composer_source_has_no_hidden_owner_ready_or_tag_ready_claims(self):
        source = Path(response_composer_module.__file__).read_text(encoding="utf-8")
        forbidden = (
            "Owner-ready intelligence remains blocked",
            "v5.0.0 tag remains blocked",
            "I am JARVIS",
            "I am online",
            "I can help with",
            "Tag-ready",
            "Stage 3 ready",
        )
        for phrase in forbidden:
            self.assertNotIn(phrase, source, msg=phrase)

    def test_l9_dependency_composer_includes_graph_limitation(self):
        bundle = build_graph_dependency_bundle(
            "Mere project me L9 kis cheez par depend karta hai?",
            repo_root=Path(__file__).resolve().parents[1],
        )
        self.assertIn("explanation support only", " ".join(bundle["limitations"]).lower())

    def test_dependency_question_routes_to_status_without_provider(self):
        self.assertEqual(
            resolve_evidence_answer_goal_type(
                "Mere project me L9 kis cheez par depend karta hai?",
            ),
            "status_request",
        )
        _, out = run_v4_cli("Mere project me L9 kis cheez par depend karta hai?")
        self.assertNotIn("Clarification needed.", out)
        self.assertIn("Goal type: status_request", out)


if __name__ == "__main__":
    unittest.main()
