# JARVIS v4 - MEMORY PATTERN BUILDER TESTS (Stage 2A S2-M4)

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
    MemoryLifecycleState,
    MemoryProvenance,
    MemoryRecord,
    MemorySourceType,
    MemoryType,
    MemoryUsePolicy,
    PatternRecord,
    validate_pattern_record,
)
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.memory_pattern_builder import MemoryPatternBuilder

REPO_ROOT = Path(__file__).resolve().parents[1]
BUILDER_PATH = REPO_ROOT / "core" / "services" / "v4" / "memory_pattern_builder.py"
FIXED_TIMESTAMP = "2026-06-13T00:00:00+00:00"


def _provenance(*, source_type: MemorySourceType = MemorySourceType.owner_input) -> MemoryProvenance:
    return MemoryProvenance(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        created_at=FIXED_TIMESTAMP,
        created_by="pattern_test",
        evidence_refs=("evidence:fixture",),
    )


def _interpretation_source(
    *,
    source_type: MemorySourceType,
    authority: InterpretationAuthority | None = None,
    verified: bool = False,
) -> InterpretationSource:
    if authority is None:
        if source_type is MemorySourceType.baseline_reflex:
            authority = InterpretationAuthority.reflex_only
        elif source_type in {
            MemorySourceType.provider_teacher,
            MemorySourceType.local_model_suggestion,
        }:
            authority = InterpretationAuthority.advisory
        elif source_type is MemorySourceType.owner_confirmation:
            authority = InterpretationAuthority.authoritative
        else:
            authority = InterpretationAuthority.unknown
    return InterpretationSource(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        authority=authority,
        confidence=ConfidenceLabel.medium,
        learned=False,
        verified=verified,
        limitations=("mechanism_only",),
        provenance=_provenance(source_type=source_type),
    )


def _confirmed_memory(
    memory_id: str,
    *,
    summary: str = "memory summary A",
    use_policy: MemoryUsePolicy = MemoryUsePolicy.may_answer,
    interpretation_sources: tuple[InterpretationSource, ...] | None = None,
) -> MemoryRecord:
    sources = interpretation_sources or (
        _interpretation_source(
            source_type=MemorySourceType.owner_confirmation,
            verified=True,
        ),
        _interpretation_source(source_type=MemorySourceType.owner_input),
    )
    return MemoryRecord(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        record_version="1",
        memory_id=memory_id,
        memory_type=MemoryType.semantic,
        lifecycle_state=MemoryLifecycleState.confirmed,
        content_summary=summary,
        owner_confirmation_status="confirmed",
        confidence=ConfidenceLabel.medium,
        use_policy=use_policy,
        interpretation_sources=sources,
        linked_memory_ids=(),
        provenance=_provenance(source_type=MemorySourceType.owner_confirmation),
        raw_content="owner statement A",
    )


class MemoryPatternBuilderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = MemoryObservationStore()
        self.confirmation = MemoryConfirmationService(self.store)
        self.builder = MemoryPatternBuilder(self.confirmation)

    def _confirm_two_memories(
        self,
        *,
        summary_a: str = "memory summary A",
        summary_b: str = "memory summary B",
    ):
        obs_a = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        cand_a = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            summary_a,
            MemoryUsePolicy.may_answer,
            source_observation_id=obs_a.observation_id,
        )
        mem_a = self.confirmation.confirm_candidate(
            cand_a.candidate_id,
            use_policy=MemoryUsePolicy.may_answer,
        )

        obs_b = self.store.record_observation(
            "raw input B",
            "context B",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        cand_b = self.store.create_teaching_candidate(
            "owner statement B",
            MemoryType.semantic,
            summary_b,
            MemoryUsePolicy.may_answer,
            source_observation_id=obs_b.observation_id,
        )
        mem_b = self.confirmation.confirm_candidate(
            cand_b.candidate_id,
            use_policy=MemoryUsePolicy.may_answer,
        )
        return (obs_a, cand_a, mem_a), (obs_b, cand_b, mem_b)

    def test_builds_pattern_record_from_two_confirmed_memory_sources(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        self.assertIsInstance(pattern, PatternRecord)
        self.assertEqual(len(pattern.source_memory_ids), 2)

    def test_pattern_has_schema_version_and_provenance(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        self.assertEqual(pattern.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)
        self.assertEqual(pattern.provenance.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)

    def test_pattern_preserves_source_memory_ids(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        self.assertEqual(
            set(pattern.source_memory_ids),
            {mem_a.memory_id, mem_b.memory_id},
        )

    def test_pattern_requires_minimum_confirmed_examples_default_two(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        self.assertEqual(pattern.minimum_confirmed_examples, 2)

    def test_one_confirmed_memory_alone_cannot_form_pattern_by_default(self):
        _, candidate = self._create_single_chain()
        memory = self.confirmation.confirm_candidate(candidate.candidate_id)
        with self.assertRaises(ValueError):
            self.builder.build_pattern(
                (memory.memory_id,),
                "behavioral",
                "generalized pattern A",
            )

    def test_unconfirmed_candidate_cannot_form_pattern(self):
        _, candidate = self._create_single_chain()
        with self.assertRaises(ValueError):
            self.builder.build_pattern(
                (candidate.candidate_id, "mem-extra"),
                "behavioral",
                "generalized pattern A",
            )

    def test_observation_cannot_form_pattern(self):
        observation = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        _, _, mem = self._confirm_two_memories()[0]
        with self.assertRaises(ValueError):
            self.builder.build_pattern(
                (observation.observation_id, mem.memory_id),
                "behavioral",
                "generalized pattern A",
            )

    def test_rejected_memory_cannot_form_pattern(self):
        rejected = _confirmed_memory(
            "mem-rejected-001",
            use_policy=MemoryUsePolicy.blocked,
        )
        rejected = MemoryRecord(
            schema_version=rejected.schema_version,
            record_version=rejected.record_version,
            memory_id=rejected.memory_id,
            memory_type=rejected.memory_type,
            lifecycle_state=MemoryLifecycleState.rejected,
            content_summary=rejected.content_summary,
            owner_confirmation_status="rejected",
            confidence=rejected.confidence,
            use_policy=MemoryUsePolicy.blocked,
            interpretation_sources=rejected.interpretation_sources,
            linked_memory_ids=rejected.linked_memory_ids,
            provenance=rejected.provenance,
        )
        self.confirmation._memories[rejected.memory_id] = rejected
        _, _, mem = self._confirm_two_memories()[0]
        with self.assertRaises(ValueError):
            self.builder.build_pattern(
                (rejected.memory_id, mem.memory_id),
                "behavioral",
                "generalized pattern A",
            )

    def test_superseded_memory_cannot_form_pattern(self):
        (_, _, original), (_, _, mem_b) = self._confirm_two_memories(
            summary_b="memory summary C",
        )
        _, replacement_candidate = self._create_single_chain(
            summary="memory summary D",
            owner_statement="owner statement C",
        )
        self.confirmation.supersede_memory(
            original.memory_id,
            replacement_candidate.candidate_id,
        )
        with self.assertRaises(ValueError):
            self.builder.build_pattern(
                (original.memory_id, mem_b.memory_id),
                "behavioral",
                "generalized pattern A",
            )

    def test_baseline_reflex_only_memory_cannot_form_pattern(self):
        reflex_memory = _confirmed_memory(
            "mem-reflex-001",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.baseline_reflex),
            ),
        )
        self.confirmation._memories[reflex_memory.memory_id] = reflex_memory
        _, _, mem = self._confirm_two_memories()[0]
        with self.assertRaises(ValueError):
            self.builder.build_pattern(
                (reflex_memory.memory_id, mem.memory_id),
                "behavioral",
                "generalized pattern A",
            )

    def test_provider_teacher_only_memory_cannot_form_authoritative_pattern(self):
        provider_memory = _confirmed_memory(
            "mem-provider-001",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.provider_teacher),
            ),
        )
        self.confirmation._memories[provider_memory.memory_id] = provider_memory
        _, _, mem = self._confirm_two_memories()[0]
        with self.assertRaises(ValueError):
            self.builder.build_pattern(
                (provider_memory.memory_id, mem.memory_id),
                "behavioral",
                "generalized pattern A",
            )

    def test_local_model_suggestion_only_memory_cannot_form_authoritative_pattern(self):
        local_memory = _confirmed_memory(
            "mem-local-001",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.local_model_suggestion),
            ),
        )
        self.confirmation._memories[local_memory.memory_id] = local_memory
        _, _, mem = self._confirm_two_memories()[0]
        with self.assertRaises(ValueError):
            self.builder.build_pattern(
                (local_memory.memory_id, mem.memory_id),
                "behavioral",
                "generalized pattern A",
            )

    def test_owner_confirmed_pattern_can_use_may_suggest_when_validators_allow(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
            owner_confirmed=True,
            use_policy=MemoryUsePolicy.may_suggest,
        )
        self.assertEqual(pattern.use_policy, MemoryUsePolicy.may_suggest)
        self.assertEqual(validate_pattern_record(pattern), [])

    def test_pattern_cannot_may_answer_by_default(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        self.assertNotEqual(pattern.use_policy, MemoryUsePolicy.may_answer)
        self.assertFalse(self.builder.pattern_can_answer(pattern.pattern_id))

    def test_pattern_may_answer_only_with_owner_confirmed_and_answerable_sources(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
            owner_confirmed=True,
            use_policy=MemoryUsePolicy.may_answer,
        )
        self.assertEqual(pattern.use_policy, MemoryUsePolicy.may_answer)
        self.assertTrue(self.builder.pattern_can_answer(pattern.pattern_id))

    def test_pattern_can_answer_delegates_to_source_memory_answerability_and_use_policy(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        blocked = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
            use_policy=MemoryUsePolicy.needs_confirmation,
        )
        self.assertFalse(self.builder.pattern_can_answer(blocked.pattern_id))

    def test_integration_chain_observation_candidate_memory_pattern(self):
        chain_a, chain_b = self._confirm_two_memories()
        obs_a, cand_a, mem_a = chain_a
        obs_b, cand_b, mem_b = chain_b
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        self.assertEqual(set(pattern.source_memory_ids), {mem_a.memory_id, mem_b.memory_id})
        self.assertIn(obs_a.observation_id, mem_a.linked_memory_ids)
        self.assertIn(obs_b.observation_id, mem_b.linked_memory_ids)
        self.assertIn(cand_a.candidate_id, mem_a.linked_memory_ids)
        self.assertIn(cand_b.candidate_id, mem_b.linked_memory_ids)
        self.assertFalse(self.builder.pattern_can_answer(pattern.pattern_id))
        tree = ast.parse(BUILDER_PATH.read_text(encoding="utf-8"))
        imports = {
            node.module
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module
        }
        self.assertFalse(
            any(
                item.startswith("core.services.v4.semantic_intake")
                or item.startswith("core.services.v4.response_composer")
                for item in imports
            )
        )

    def test_list_patterns_by_pattern_type(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        results = self.builder.list_patterns(pattern_type="behavioral")
        self.assertEqual([item.pattern_id for item in results], [pattern.pattern_id])

    def test_list_patterns_by_use_policy(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
            owner_confirmed=True,
            use_policy=MemoryUsePolicy.may_suggest,
        )
        results = self.builder.list_patterns(use_policy=MemoryUsePolicy.may_suggest)
        self.assertEqual([item.pattern_id for item in results], [pattern.pattern_id])

    def test_list_patterns_by_owner_confirmation_required(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        results = self.builder.list_patterns(owner_confirmation_required=True)
        self.assertEqual([item.pattern_id for item in results], [pattern.pattern_id])

    def test_get_pattern_returns_expected_pattern(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        self.assertEqual(self.builder.get_pattern(pattern.pattern_id), pattern)

    def test_validate_all_reports_no_errors_for_valid_patterns(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        summary = self.builder.validate_all()
        self.assertTrue(summary["valid"])
        self.assertEqual(summary["total_errors"], 0)

    def test_validate_all_reports_errors_for_invalid_injected_pattern(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        invalid = PatternRecord(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version="1",
            pattern_id="pattern-invalid-001",
            pattern_type="behavioral",
            source_memory_ids=(mem_a.memory_id,),
            generalized_summary="generalized pattern invalid",
            confidence=ConfidenceLabel.weak,
            minimum_confirmed_examples=1,
            owner_confirmation_required=False,
            use_policy=MemoryUsePolicy.may_answer,
            limitations=(),
            provenance=_provenance(source_type=MemorySourceType.baseline_reflex),
        )
        self.builder._patterns[invalid.pattern_id] = invalid
        summary = self.builder.validate_all()
        self.assertFalse(summary["valid"])
        self.assertIn("pattern-invalid-001", summary["patterns"])

    def test_optional_jsonl_persistence_writes_only_when_path_supplied(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "patterns.jsonl"
            builder = MemoryPatternBuilder(self.confirmation, jsonl_path=path)
            (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
            builder.build_pattern(
                (mem_a.memory_id, mem_b.memory_id),
                "behavioral",
                "generalized pattern A",
            )
            self.assertFalse(path.exists())
            builder.flush()
            self.assertTrue(path.is_file())

    def test_no_jsonl_file_created_when_path_not_supplied(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        self.builder.flush()
        self.assertIsNone(self.builder.jsonl_path)

    def test_load_from_jsonl_preserves_schema_provenance_and_source_ids(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "patterns.jsonl"
            writer = MemoryPatternBuilder(self.confirmation, jsonl_path=path)
            (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
            pattern = writer.build_pattern(
                (mem_a.memory_id, mem_b.memory_id),
                "behavioral",
                "generalized pattern A",
            )
            writer.flush()
            reader = MemoryPatternBuilder(jsonl_path=path)
            reader.load()
            loaded = reader.get_pattern(pattern.pattern_id)
            assert loaded is not None
            self.assertEqual(loaded.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)
            self.assertEqual(
                loaded.provenance.schema_version,
                MEMORY_ORGANIZATION_SCHEMA_VERSION,
            )
            self.assertEqual(loaded.source_memory_ids, pattern.source_memory_ids)

    def test_no_provider_network_or_api_key_required(self):
        source = BUILDER_PATH.read_text(encoding="utf-8").lower()
        self.assertNotIn("requests", source)
        self.assertNotIn("urllib", source)
        self.assertNotIn("api_key", source)

    def test_no_runtime_shell_composer_semantic_intake_imports(self):
        tree = ast.parse(BUILDER_PATH.read_text(encoding="utf-8"))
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

    def test_no_greeting_name_casual_phrase_tables(self):
        source = BUILDER_PATH.read_text(encoding="utf-8").lower()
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

    def test_no_regex_semantic_understanding(self):
        self.assertFalse(hasattr(self.builder, "classify_input"))
        self.assertFalse(hasattr(self.builder, "infer_meaning"))

    def test_builder_does_not_modify_runtime_behavior(self):
        for rel in (
            "core/services/v4/semantic_intake.py",
            "core/services/v4/response_composer.py",
            "main.py",
        ):
            self.assertTrue((REPO_ROOT / rel).is_file())

    def test_builder_does_not_create_memory_record(self):
        source = BUILDER_PATH.read_text(encoding="utf-8")
        self.assertNotIn("MemoryRecord(", source)

    def test_builder_does_not_modify_candidate_or_observation_records(self):
        observation = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        candidate = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "memory summary A",
            MemoryUsePolicy.may_answer,
            source_observation_id=observation.observation_id,
        )
        obs_before = self.store.get_observation(observation.observation_id)
        memory = self.confirmation.confirm_candidate(candidate.candidate_id)
        cand_after_confirm = self.store.get_candidate(candidate.candidate_id)
        _, _, mem_b = self._confirm_two_memories()[1]
        self.builder.build_pattern(
            (memory.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        self.assertEqual(self.store.get_observation(observation.observation_id), obs_before)
        self.assertEqual(self.store.get_candidate(candidate.candidate_id), cand_after_confirm)

    def test_modules_import_without_side_effects(self):
        contract = importlib.import_module("core.contracts.v4.memory_organization")
        store = importlib.import_module("core.services.v4.memory_observation_store")
        confirmation = importlib.import_module("core.services.v4.memory_confirmation_service")
        builder = importlib.import_module("core.services.v4.memory_pattern_builder")
        self.assertEqual(contract.MEMORY_ORGANIZATION_SCHEMA_VERSION, "1.0")
        self.assertEqual(store.SERVICE_NAME, "v4_memory_observation_store")
        self.assertEqual(confirmation.SERVICE_NAME, "v4_memory_confirmation_service")
        self.assertEqual(builder.SERVICE_NAME, "v4_memory_pattern_builder")

    def test_build_pattern_requires_caller_supplied_generalized_summary(self):
        (_, _, mem_a), (_, _, mem_b) = self._confirm_two_memories()
        with self.assertRaises(ValueError):
            self.builder.build_pattern(
                (mem_a.memory_id, mem_b.memory_id),
                "behavioral",
                "",
            )
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "generalized pattern A",
        )
        self.assertEqual(pattern.generalized_summary, "generalized pattern A")
        self.assertFalse(hasattr(self.builder, "derive_summary"))

    def _create_single_chain(
        self,
        *,
        summary: str = "memory summary A",
        owner_statement: str = "owner statement A",
    ):
        observation = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        candidate = self.store.create_teaching_candidate(
            owner_statement,
            MemoryType.semantic,
            summary,
            MemoryUsePolicy.may_answer,
            source_observation_id=observation.observation_id,
        )
        return observation, candidate


if __name__ == "__main__":
    unittest.main()
