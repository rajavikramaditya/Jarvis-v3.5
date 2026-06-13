# JARVIS v4 - MEMORY OBSERVATION STORE TESTS (Stage 2A S2-M2)

from __future__ import annotations

import ast
import importlib
import json
import tempfile
import unittest
from pathlib import Path

from core.contracts.v4.memory_organization import (
    MEMORY_ORGANIZATION_SCHEMA_VERSION,
    ConfidenceLabel,
    InterpretationAuthority,
    InterpretationSource,
    MemoryProvenance,
    MemorySourceType,
    MemoryType,
    MemoryUsePolicy,
    observation_can_answer,
    teaching_candidate_is_active_memory,
)
from core.services.v4.memory_observation_store import MemoryObservationStore

REPO_ROOT = Path(__file__).resolve().parents[1]
STORE_PATH = REPO_ROOT / "core" / "services" / "v4" / "memory_observation_store.py"
FIXED_TIMESTAMP = "2026-06-13T00:00:00+00:00"


def _provenance(
    *,
    source_type: MemorySourceType = MemorySourceType.system_observation,
) -> MemoryProvenance:
    return MemoryProvenance(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        created_at=FIXED_TIMESTAMP,
        created_by="store_test",
        evidence_refs=("evidence:fixture",),
    )


def _interpretation_source(
    *,
    source_type: MemorySourceType,
    authority: InterpretationAuthority | None = None,
) -> InterpretationSource:
    resolved = authority
    if resolved is None:
        if source_type is MemorySourceType.baseline_reflex:
            resolved = InterpretationAuthority.reflex_only
        elif source_type in {
            MemorySourceType.provider_teacher,
            MemorySourceType.local_model_suggestion,
        }:
            resolved = InterpretationAuthority.advisory
        else:
            resolved = InterpretationAuthority.unknown
    return InterpretationSource(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        authority=resolved,
        confidence=ConfidenceLabel.medium,
        learned=False,
        verified=False,
        limitations=("mechanism_only",),
        provenance=_provenance(source_type=source_type),
    )


class MemoryObservationStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = MemoryObservationStore()

    def test_store_records_observation_with_schema_version_and_provenance(self):
        record = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        self.assertEqual(record.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)
        self.assertIsNotNone(record.provenance)
        self.assertEqual(record.provenance.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)

    def test_observation_is_not_truth_and_cannot_answer(self):
        record = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        self.assertFalse(observation_can_answer(record))
        self.assertFalse(self.store.observation_can_answer(record.observation_id))

    def test_raw_input_preserved(self):
        record = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        self.assertEqual(record.raw_input, "raw input A")

    def test_normalized_context_input_channel_preserved(self):
        record = self.store.record_observation(
            "raw input A",
            "context A",
            "channel_x",
            normalized_input="normalized A",
            observed_at=FIXED_TIMESTAMP,
        )
        self.assertEqual(record.normalized_input, "normalized A")
        self.assertEqual(record.context, "context A")
        self.assertEqual(record.input_channel, "channel_x")

    def test_interpretation_sources_preserved(self):
        sources = (
            _interpretation_source(source_type=MemorySourceType.owner_input),
            _interpretation_source(source_type=MemorySourceType.system_observation),
        )
        record = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            interpretation_sources=sources,
            observed_at=FIXED_TIMESTAMP,
        )
        self.assertEqual(record.interpretation_sources, sources)

    def test_baseline_reflex_source_remains_reflex_only(self):
        source = _interpretation_source(source_type=MemorySourceType.baseline_reflex)
        record = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            interpretation_sources=(source,),
            observed_at=FIXED_TIMESTAMP,
        )
        self.assertEqual(
            record.interpretation_sources[0].authority,
            InterpretationAuthority.reflex_only,
        )

    def test_provider_teacher_source_remains_advisory(self):
        source = _interpretation_source(source_type=MemorySourceType.provider_teacher)
        record = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            interpretation_sources=(source,),
            observed_at=FIXED_TIMESTAMP,
        )
        self.assertEqual(
            record.interpretation_sources[0].authority,
            InterpretationAuthority.advisory,
        )

    def test_local_model_suggestion_source_remains_advisory(self):
        source = _interpretation_source(
            source_type=MemorySourceType.local_model_suggestion,
        )
        record = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            interpretation_sources=(source,),
            observed_at=FIXED_TIMESTAMP,
        )
        self.assertEqual(
            record.interpretation_sources[0].authority,
            InterpretationAuthority.advisory,
        )

    def test_teaching_candidate_created_as_pending_by_default(self):
        candidate = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "summary A",
            MemoryUsePolicy.needs_confirmation,
        )
        self.assertEqual(candidate.status, "pending")

    def test_teaching_candidate_is_not_active_memory(self):
        candidate = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "summary A",
            MemoryUsePolicy.needs_confirmation,
        )
        self.assertFalse(teaching_candidate_is_active_memory(candidate))
        self.assertFalse(self.store.candidate_is_active_memory(candidate.candidate_id))

    def test_accepted_teaching_candidate_is_still_not_active_memory(self):
        candidate = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "summary A",
            MemoryUsePolicy.may_answer,
        )
        accepted = self.store.mark_candidate_status(candidate.candidate_id, "accepted")
        self.assertFalse(teaching_candidate_is_active_memory(accepted))
        self.assertFalse(self.store.candidate_is_active_memory(accepted.candidate_id))

    def test_rejected_teaching_candidate_remains_inactive(self):
        candidate = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "summary A",
            MemoryUsePolicy.needs_confirmation,
        )
        rejected = self.store.mark_candidate_status(candidate.candidate_id, "rejected")
        self.assertFalse(teaching_candidate_is_active_memory(rejected))

    def test_candidate_source_observation_id_link_preserved(self):
        observation = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        candidate = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "summary A",
            MemoryUsePolicy.needs_confirmation,
            source_observation_id=observation.observation_id,
        )
        self.assertEqual(candidate.source_observation_id, observation.observation_id)
        linked = self.store.get_observation(observation.observation_id)
        assert linked is not None
        self.assertIn(candidate.candidate_id, linked.candidate_memory_ids)

    def test_list_candidates_by_status(self):
        first = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "summary A",
            MemoryUsePolicy.needs_confirmation,
        )
        second = self.store.create_teaching_candidate(
            "owner statement B",
            MemoryType.preference,
            "summary B",
            MemoryUsePolicy.needs_confirmation,
        )
        self.store.mark_candidate_status(second.candidate_id, "rejected")
        pending = self.store.list_candidates(status="pending")
        rejected = self.store.list_candidates(status="rejected")
        self.assertEqual({item.candidate_id for item in pending}, {first.candidate_id})
        self.assertEqual({item.candidate_id for item in rejected}, {second.candidate_id})

    def test_list_candidates_by_proposed_memory_type(self):
        semantic = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "summary A",
            MemoryUsePolicy.needs_confirmation,
        )
        self.store.create_teaching_candidate(
            "owner statement B",
            MemoryType.preference,
            "summary B",
            MemoryUsePolicy.needs_confirmation,
        )
        results = self.store.list_candidates(proposed_memory_type=MemoryType.semantic)
        self.assertEqual([item.candidate_id for item in results], [semantic.candidate_id])

    def test_list_candidates_by_source_observation_id(self):
        observation = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        linked = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "summary A",
            MemoryUsePolicy.needs_confirmation,
            source_observation_id=observation.observation_id,
        )
        self.store.create_teaching_candidate(
            "owner statement B",
            MemoryType.semantic,
            "summary B",
            MemoryUsePolicy.needs_confirmation,
        )
        results = self.store.list_candidates(
            source_observation_id=observation.observation_id,
        )
        self.assertEqual([item.candidate_id for item in results], [linked.candidate_id])

    def test_get_by_id_returns_expected_record(self):
        observation = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        candidate = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "summary A",
            MemoryUsePolicy.needs_confirmation,
        )
        self.assertEqual(
            self.store.get_observation(observation.observation_id),
            observation,
        )
        self.assertEqual(
            self.store.get_candidate(candidate.candidate_id),
            candidate,
        )

    def test_validation_catches_bad_missing_provenance(self):
        with self.assertRaises(ValueError):
            MemoryProvenance(
                schema_version="9.9",
                source_type=MemorySourceType.owner_input,
                created_at=FIXED_TIMESTAMP,
                created_by="store_test",
            )

    def test_validate_all_reports_no_errors_for_valid_records(self):
        self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "summary A",
            MemoryUsePolicy.needs_confirmation,
        )
        summary = self.store.validate_all()
        self.assertTrue(summary["valid"])
        self.assertEqual(summary["total_errors"], 0)

    def test_optional_jsonl_persistence_writes_only_when_path_supplied(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "observations.jsonl"
            store = MemoryObservationStore(jsonl_path=path)
            store.record_observation(
                "raw input A",
                "context A",
                "v4_cli",
                observed_at=FIXED_TIMESTAMP,
            )
            store.create_teaching_candidate(
                "owner statement A",
                MemoryType.semantic,
                "summary A",
                MemoryUsePolicy.needs_confirmation,
            )
            self.assertFalse(path.exists())
            store.flush()
            self.assertTrue(path.is_file())
            lines = path.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 2)
            payloads = [json.loads(line) for line in lines]
            types = {item["type"] for item in payloads}
            self.assertEqual(types, {"observation", "teaching_candidate"})

    def test_no_jsonl_file_created_when_path_not_supplied(self):
        self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        self.store.flush()
        self.assertIsNone(self.store.jsonl_path)

    def test_load_from_jsonl_preserves_schema_version_and_provenance(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "observations.jsonl"
            writer = MemoryObservationStore(jsonl_path=path)
            observation = writer.record_observation(
                "raw input A",
                "context A",
                "v4_cli",
                observed_at=FIXED_TIMESTAMP,
            )
            candidate = writer.create_teaching_candidate(
                "owner statement A",
                MemoryType.semantic,
                "summary A",
                MemoryUsePolicy.needs_confirmation,
                source_observation_id=observation.observation_id,
            )
            writer.flush()
            reader = MemoryObservationStore(jsonl_path=path)
            reader.load()
            loaded_obs = reader.get_observation(observation.observation_id)
            loaded_cand = reader.get_candidate(candidate.candidate_id)
            assert loaded_obs is not None and loaded_cand is not None
            self.assertEqual(loaded_obs.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)
            self.assertEqual(
                loaded_obs.provenance.schema_version,
                MEMORY_ORGANIZATION_SCHEMA_VERSION,
            )
            self.assertEqual(loaded_cand.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)
            self.assertEqual(
                loaded_cand.provenance.schema_version,
                MEMORY_ORGANIZATION_SCHEMA_VERSION,
            )

    def test_bad_jsonl_row_becomes_validation_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "observations.jsonl"
            path.write_text(
                json.dumps(
                    {
                        "type": "observation",
                        "schema_version": "9.9",
                        "record_version": "1",
                        "observation_id": "obs-bad",
                        "raw_input": "raw input A",
                        "context": "context A",
                        "observed_at": FIXED_TIMESTAMP,
                        "input_channel": "v4_cli",
                        "interpretation_sources": [],
                        "candidate_memory_ids": [],
                        "provenance": {
                            "schema_version": "9.9",
                            "source_type": "system_observation",
                            "created_at": FIXED_TIMESTAMP,
                            "created_by": "store_test",
                        },
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            store = MemoryObservationStore(jsonl_path=path)
            with self.assertRaises(ValueError):
                store.load()

    def test_no_provider_network_or_api_key_required(self):
        source = STORE_PATH.read_text(encoding="utf-8").lower()
        self.assertNotIn("requests", source)
        self.assertNotIn("urllib", source)
        self.assertNotIn("api_key", source)

    def test_store_imports_no_runtime_shell_composer_semantic_intake_modules(self):
        tree = ast.parse(STORE_PATH.read_text(encoding="utf-8"))
        imports = {
            node.module
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module
        }
        forbidden_roots = (
            "core.services.v4.semantic_intake",
            "core.services.v4.baseline_intent_resolver",
            "core.services.v4.response_composer",
            "core.services.v4.text_interface",
            "core.services.v4.goal_intake_analyzer",
        )
        for root in forbidden_roots:
            self.assertFalse(
                any(item == root or item.startswith(root + ".") for item in imports),
                msg=f"forbidden import root found: {root}",
            )

    def test_no_greeting_name_casual_phrase_examples_or_keyword_tables_in_store(self):
        source = STORE_PATH.read_text(encoding="utf-8").lower()
        forbidden_samples = (
            "hello",
            "namaste",
            "ramram",
            "good morning",
            "what is your name",
            "remember when",
        )
        for sample in forbidden_samples:
            self.assertNotIn(sample, source, msg=f"forbidden sample found: {sample}")
        self.assertNotIn("re.compile", source)
        self.assertNotIn("import re", source)

    def test_store_does_not_classify_input_meaning_only_records_it(self):
        record = self.store.record_observation(
            "phrase X",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        self.assertEqual(record.raw_input, "phrase X")
        self.assertFalse(hasattr(self.store, "classify_input"))
        self.assertFalse(hasattr(self.store, "infer_meaning"))

    def test_store_does_not_create_memory_record_active_truth(self):
        source = STORE_PATH.read_text(encoding="utf-8")
        self.assertNotIn("MemoryRecord(", source)
        candidate = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "summary A",
            MemoryUsePolicy.may_answer,
        )
        accepted = self.store.mark_candidate_status(candidate.candidate_id, "accepted")
        self.assertFalse(teaching_candidate_is_active_memory(accepted))

    def test_deterministic_observation_and_candidate_ids_stable_for_same_inputs(self):
        first_store = MemoryObservationStore()
        second_store = MemoryObservationStore()
        obs_a = first_store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        obs_b = second_store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        self.assertEqual(obs_a.observation_id, obs_b.observation_id)
        self.assertNotIn("raw input A", obs_a.observation_id)

        cand_a = first_store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "summary A",
            MemoryUsePolicy.needs_confirmation,
        )
        cand_b = second_store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "summary A",
            MemoryUsePolicy.needs_confirmation,
        )
        self.assertEqual(cand_a.candidate_id, cand_b.candidate_id)
        self.assertNotIn("owner statement A", cand_a.candidate_id)

    def test_contract_module_and_store_module_import_without_side_effects(self):
        contract = importlib.import_module("core.contracts.v4.memory_organization")
        store_module = importlib.import_module("core.services.v4.memory_observation_store")
        self.assertEqual(contract.MEMORY_ORGANIZATION_SCHEMA_VERSION, "1.0")
        self.assertEqual(store_module.SERVICE_NAME, "v4_memory_observation_store")


if __name__ == "__main__":
    unittest.main()
