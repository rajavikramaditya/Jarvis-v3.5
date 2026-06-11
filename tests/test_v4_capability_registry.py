# JARVIS v4 - CAPABILITY REGISTRY TESTS (Learning Brain Checkpoint 2 / 2.1)

import json
import tempfile
import unittest
from pathlib import Path

from core.contracts.v4.capability_registry import (
    CapabilityFactBundle,
    CapabilityRecord,
)
from core.contracts.v4.runtime_bridge import V4RuntimeBridgePayload, V4RuntimeBridgeResult
from core.services.v4.capability_registry import (
    CapabilityRegistryService,
    default_capability_registry_path,
    load_capability_fact_bundle,
    load_capability_record_specs,
)
import core.services.v4.capability_registry as capability_registry_module
import core.services.v4.response_composer as response_composer_module
from core.services.v4.response_composer import (
    CAPABILITY_ANSWER_SOURCE_LABEL,
    compose_owner_response,
)
from tests.v4_eval_helpers import run_v4_cli


def _capabilities_result() -> V4RuntimeBridgeResult:
    return V4RuntimeBridgeResult(
        status="ready",
        raw_user_goal="what can you do",
        goal_intake_summary={
            "interpreted_goal": "Handle capabilities inquiry pending verified capability registry.",
            "goal_type": "capabilities",
        },
        intent_decision_summary={},
        memory_decision_summary={},
        plan_summary={
            "goal_summary": "capabilities",
            "task_count": 1,
            "evidence_required": [],
        },
        v35_payload=V4RuntimeBridgePayload(
            goal_input={"goal": "inspect", "path": "PROJECT_STATUS.md"},
            goal_request={"goal": "inspect", "path": "PROJECT_STATUS.md"},
            planning_context={"goal_type": "capabilities"},
            runtime_eligible=False,
            authoritative_entry="run_goal_outcome",
        ),
        approval_required=False,
        verification_required=False,
        runtime_called=False,
        evidence_debug_summary={
            "provider_status": "unconfigured",
            "used_fallback": True,
        },
    )


def _sample_record(
    *,
    capability_id: str = "sample_capability",
    display_label: str = "sample capability",
    health_status: str = "available",
    enabled: bool = True,
    owner_visible: bool = True,
    requires_provider: bool = False,
    requires_approval: bool = False,
) -> CapabilityRecord:
    return CapabilityRecord(
        capability_id=capability_id,
        display_label=display_label,
        source_subsystem="tests.sample",
        enabled=enabled,
        mode="inspect_read_only",
        requires_provider=requires_provider,
        requires_tool=False,
        requires_approval=requires_approval,
        health_status=health_status,
        last_verification_result="passed",
        last_verified_commit="abc1234",
        limitations=("sample limitation",),
        owner_visible=owner_visible,
    )


def _minimal_registry_payload(
    *,
    capability_id: str = "fixture_capability",
    display_label: str = "fixture capability",
    enabled: bool = True,
) -> dict:
    return {
        "registry_version": "1",
        "records": [
            {
                "capability_id": capability_id,
                "display_label": display_label,
                "source_subsystem": "tests.fixture",
                "enabled": enabled,
                "mode": "inspect_read_only",
                "requires_provider": False,
                "requires_tool": False,
                "requires_approval": False,
                "owner_visible": True,
                "limitations": ["fixture limitation"],
                "verification_refs": {
                    "last_verification_result": "unverified",
                    "last_verified_commit": None,
                    "test_ref": None,
                },
                "health_probe": {
                    "module_paths": ["core.services.v4.planning_service"],
                    "tool_name": None,
                },
            }
        ],
    }


class CapabilityRegistryContractTests(unittest.TestCase):
    def test_capability_record_schema_validates_required_fields(self):
        with self.assertRaises(ValueError):
            CapabilityRecord(
                capability_id="",
                display_label="x",
                source_subsystem="x",
                enabled=True,
                mode="inspect_read_only",
                requires_provider=False,
                requires_tool=False,
                requires_approval=False,
                health_status="available",
                last_verification_result="passed",
                last_verified_commit=None,
                limitations=(),
                owner_visible=True,
            )

    def test_capability_record_rejects_invalid_health_status(self):
        with self.assertRaises(ValueError):
            _sample_record(health_status="fake_health")


class CapabilityRegistryLoaderTests(unittest.TestCase):
    def test_registry_loads_records_from_external_file(self):
        path = default_capability_registry_path()
        self.assertTrue(path.is_file())
        specs = load_capability_record_specs(path)
        self.assertGreaterEqual(len(specs), 8)

        bundle = load_capability_fact_bundle(load_config_from_env=False)
        self.assertIn("default_capabilities.json", bundle.registry_source)

    def test_python_registry_service_does_not_contain_capability_record_definitions(self):
        self.assertFalse(hasattr(capability_registry_module, "CAPABILITY_RECORD_DEFINITIONS"))

    def test_registry_includes_expected_capability_ids(self):
        bundle = load_capability_fact_bundle(load_config_from_env=False)
        capability_ids = {record.capability_id for record in bundle.records}
        self.assertIn("v5_status_inspection", capability_ids)
        self.assertIn("v5_dashboard_inspection", capability_ids)
        self.assertIn("v4_planning", capability_ids)
        self.assertIn("memory_recall", capability_ids)
        self.assertIn("research_workflow", capability_ids)
        self.assertIn("coding_workflow", capability_ids)
        self.assertIn("controlled_runtime_execution", capability_ids)
        self.assertIn("provider_direct_answer", capability_ids)

    def test_provider_dependent_capability_reports_provider_unavailable_when_unconfigured(self):
        bundle = load_capability_fact_bundle(load_config_from_env=False)
        provider_record = next(
            record
            for record in bundle.records
            if record.capability_id == "provider_direct_answer"
        )
        self.assertEqual(provider_record.health_status, "provider_unavailable")
        self.assertFalse(bundle.provider_available)

    def test_invalid_registry_file_fails_safely(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_path = Path(tmp_dir) / "bad_capabilities.json"
            bad_path.write_text("{not-json", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_capability_record_specs(bad_path)

            invalid_path = Path(tmp_dir) / "invalid_capabilities.json"
            invalid_path.write_text(
                json.dumps({"records": [{"capability_id": "only_id"}]}),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_capability_record_specs(invalid_path)

    def test_disabled_capability_is_not_active(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            fixture_path = Path(tmp_dir) / "disabled_capabilities.json"
            fixture_path.write_text(
                json.dumps(
                    _minimal_registry_payload(
                        capability_id="disabled_capability",
                        display_label="disabled capability",
                        enabled=False,
                    )
                ),
                encoding="utf-8",
            )
            registry = CapabilityRegistryService(registry_path=fixture_path)
            bundle = registry.load_fact_bundle(load_config_from_env=False)
            record = bundle.records[0]
            self.assertEqual(record.health_status, "unavailable")
            composed = compose_owner_response(
                _capabilities_result(),
                load_config_from_env=False,
                capability_fact_bundle=bundle,
            )
            self.assertIn("not active", composed.body)


class CapabilityComposerTests(unittest.TestCase):
    def test_composer_contains_no_fixed_capability_answer_table(self):
        self.assertFalse(hasattr(response_composer_module, "_SYSTEM_BASELINE_MESSAGES"))
        self.assertFalse(hasattr(response_composer_module, "_CAPABILITY_ANSWER_MESSAGES"))

    def test_capability_answer_comes_from_registry_facts(self):
        composed = compose_owner_response(
            _capabilities_result(),
            load_config_from_env=False,
        )
        self.assertIn(CAPABILITY_ANSWER_SOURCE_LABEL, composed.body)
        self.assertIn("v5 system status inspection", composed.body)
        self.assertIn("v4 planning and plan preparation", composed.body)
        self.assertNotIn("I can help with project planning", composed.body)

    def test_changing_registry_fixture_changes_answer_without_changing_composer_code(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            alpha_path = Path(tmp_dir) / "alpha_capabilities.json"
            beta_path = Path(tmp_dir) / "beta_capabilities.json"
            alpha_path.write_text(
                json.dumps(
                    _minimal_registry_payload(
                        capability_id="alpha_capability",
                        display_label="alpha capability",
                    )
                ),
                encoding="utf-8",
            )
            beta_path.write_text(
                json.dumps(
                    _minimal_registry_payload(
                        capability_id="beta_capability",
                        display_label="beta capability",
                    )
                ),
                encoding="utf-8",
            )

            bundle_a = CapabilityRegistryService(registry_path=alpha_path).load_fact_bundle(
                load_config_from_env=False,
            )
            bundle_b = CapabilityRegistryService(registry_path=beta_path).load_fact_bundle(
                load_config_from_env=False,
            )
            result = _capabilities_result()
            out_a = compose_owner_response(
                result,
                load_config_from_env=False,
                capability_fact_bundle=bundle_a,
            ).body
            out_b = compose_owner_response(
                result,
                load_config_from_env=False,
                capability_fact_bundle=bundle_b,
            ).body
            self.assertIn("alpha capability", out_a)
            self.assertNotIn("beta capability", out_a)
            self.assertIn("beta capability", out_b)
            self.assertNotIn("alpha capability", out_b)

    def test_empty_registry_returns_honest_limitation(self):
        bundle = CapabilityFactBundle(
            records=(),
            provider_status="unconfigured",
            provider_available=False,
            approval_boundary_note="approval boundary",
            registry_source="tests.empty",
        )
        composed = compose_owner_response(
            _capabilities_result(),
            load_config_from_env=False,
            capability_fact_bundle=bundle,
        )
        self.assertIn("Verified assistant facts are not available", composed.body)


class CapabilityCliTests(unittest.TestCase):
    def test_capabilities_cli_uses_registry_facts(self):
        _, out = run_v4_cli("what can you do")
        self.assertIn("Goal type: capabilities", out)
        self.assertIn(CAPABILITY_ANSWER_SOURCE_LABEL, out)
        self.assertIn("Capability summary from registry records", out)
        self.assertIn("default_capabilities.json", out)
        self.assertNotIn("I can help with project planning", out)
        self.assertIn("Runtime called: no", out)

    def test_hindi_capabilities_cli_uses_registry_facts(self):
        _, out = run_v4_cli("tum kya kar sakte ho")
        self.assertIn("Goal type: capabilities", out)
        self.assertIn(CAPABILITY_ANSWER_SOURCE_LABEL, out)
        self.assertIn("Runtime called: no", out)

    def test_identity_still_uses_degraded_limitation_not_registry(self):
        _, out = run_v4_cli("who are you")
        self.assertIn("degraded fallback (routing only", out)
        self.assertNotIn(CAPABILITY_ANSWER_SOURCE_LABEL, out)


class CapabilityRegistryDataTests(unittest.TestCase):
    def test_external_registry_records_are_structured_facts_not_answer_paragraphs(self):
        payload = json.loads(default_capability_registry_path().read_text(encoding="utf-8"))
        for record in payload["records"]:
            self.assertLessEqual(len(record["display_label"].split()), 8)
            joined = " ".join(record.get("limitations", [])).lower()
            self.assertNotIn("i can help with", joined)
            self.assertNotIn("i am jarvis", joined)


if __name__ == "__main__":
    unittest.main()
