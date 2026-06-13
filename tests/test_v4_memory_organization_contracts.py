# JARVIS v4 - MEMORY ORGANIZATION CONTRACT TESTS (Stage 2A S2-M1)

from __future__ import annotations

import ast
import unittest
from dataclasses import asdict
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
    ObservationRecord,
    PatternRecord,
    TeachingCandidate,
    can_memory_answer,
    classify_blank_brain_source,
    is_authoritative_source,
    new_memory_id,
    observation_can_answer,
    teaching_candidate_is_active_memory,
    validate_memory_record,
    validate_observation_record,
    validate_pattern_record,
    validate_teaching_candidate,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = REPO_ROOT / "core" / "contracts" / "v4" / "memory_organization.py"


def _provenance(
    *,
    source_type: MemorySourceType = MemorySourceType.system_observation,
    source_event_id: str | None = "event-001",
) -> MemoryProvenance:
    return MemoryProvenance(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        source_event_id=source_event_id,
        created_at="2026-06-12T00:00:00+00:00",
        created_by="contract_test",
        evidence_refs=("evidence:fixture",),
    )


def _interpretation_source(
    *,
    source_type: MemorySourceType,
    authority: InterpretationAuthority | None = None,
    verified: bool = False,
    limitations: tuple[str, ...] = ("mechanism_only",),
) -> InterpretationSource:
    resolved_authority = authority or classify_blank_brain_source(source_type)
    return InterpretationSource(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        authority=resolved_authority,
        confidence=ConfidenceLabel.medium,
        learned=False,
        verified=verified,
        limitations=limitations,
        provenance=_provenance(source_type=source_type),
    )


def _memory_record(**overrides) -> MemoryRecord:
    defaults = {
        "schema_version": MEMORY_ORGANIZATION_SCHEMA_VERSION,
        "record_version": "1",
        "memory_id": "mem-fixture-001",
        "memory_type": MemoryType.semantic,
        "lifecycle_state": MemoryLifecycleState.pending_confirmation,
        "content_summary": "summary A",
        "owner_confirmation_status": "pending",
        "confidence": ConfidenceLabel.weak,
        "use_policy": MemoryUsePolicy.needs_confirmation,
        "interpretation_sources": (
            _interpretation_source(source_type=MemorySourceType.owner_input),
        ),
        "linked_memory_ids": (),
        "provenance": _provenance(source_type=MemorySourceType.owner_input),
    }
    defaults.update(overrides)
    return MemoryRecord(**defaults)


class MemoryOrganizationContractTests(unittest.TestCase):
    def test_every_durable_record_includes_schema_version_and_provenance(self):
        record = _memory_record()
        observation = ObservationRecord(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version="1",
            observation_id="obs-001",
            raw_input="input A",
            context="ctx",
            observed_at="2026-06-12T00:00:00+00:00",
            input_channel="v4_cli",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.system_observation),
            ),
            candidate_memory_ids=(),
            provenance=_provenance(),
        )
        candidate = TeachingCandidate(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version="1",
            candidate_id="cand-001",
            proposed_memory_type=MemoryType.semantic,
            proposed_content_summary="summary B",
            proposed_use_policy=MemoryUsePolicy.needs_confirmation,
            owner_statement="statement A",
            status="pending",
            confidence=ConfidenceLabel.weak,
            limitations=("not_truth",),
            provenance=_provenance(source_type=MemorySourceType.owner_input),
        )
        pattern = PatternRecord(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version="1",
            pattern_id="pat-001",
            pattern_type="behavioral",
            source_memory_ids=("mem-confirmed-001",),
            generalized_summary="pattern summary",
            confidence=ConfidenceLabel.strong,
            minimum_confirmed_examples=2,
            owner_confirmation_required=True,
            use_policy=MemoryUsePolicy.may_suggest,
            limitations=("confirmed_sources_only",),
            provenance=_provenance(source_type=MemorySourceType.owner_confirmation),
        )
        for item in (record, observation, candidate, pattern):
            self.assertEqual(item.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)
            self.assertIsNotNone(item.provenance)
            self.assertEqual(item.provenance.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)

    def test_baseline_reflex_maps_to_reflex_only_not_authoritative(self):
        source = _interpretation_source(source_type=MemorySourceType.baseline_reflex)
        self.assertEqual(classify_blank_brain_source(MemorySourceType.baseline_reflex), InterpretationAuthority.reflex_only)
        self.assertFalse(is_authoritative_source(source))

    def test_provider_teacher_maps_to_advisory_not_authoritative(self):
        source = _interpretation_source(source_type=MemorySourceType.provider_teacher)
        self.assertEqual(classify_blank_brain_source(MemorySourceType.provider_teacher), InterpretationAuthority.advisory)
        self.assertFalse(is_authoritative_source(source))

    def test_local_model_suggestion_maps_to_advisory_not_authoritative(self):
        source = _interpretation_source(source_type=MemorySourceType.local_model_suggestion)
        self.assertEqual(
            classify_blank_brain_source(MemorySourceType.local_model_suggestion),
            InterpretationAuthority.advisory,
        )
        self.assertFalse(is_authoritative_source(source))

    def test_approved_domain_sources_can_be_authoritative(self):
        for source_type in (
            MemorySourceType.approved_state,
            MemorySourceType.capability_registry,
            MemorySourceType.project_status,
            MemorySourceType.evidence_source,
        ):
            source = _interpretation_source(source_type=source_type)
            self.assertEqual(classify_blank_brain_source(source_type), InterpretationAuthority.authoritative)
            self.assertTrue(is_authoritative_source(source))

    def test_unconfirmed_memory_cannot_answer(self):
        record = _memory_record(use_policy=MemoryUsePolicy.may_answer)
        self.assertFalse(can_memory_answer(record))
        self.assertIn("unconfirmed_memory_cannot_may_answer", validate_memory_record(record))

    def test_confirmed_memory_with_may_answer_can_answer(self):
        record = _memory_record(
            lifecycle_state=MemoryLifecycleState.confirmed,
            owner_confirmation_status="confirmed",
            use_policy=MemoryUsePolicy.may_answer,
            interpretation_sources=(
                _interpretation_source(
                    source_type=MemorySourceType.owner_confirmation,
                    verified=True,
                ),
            ),
            provenance=_provenance(source_type=MemorySourceType.owner_confirmation),
        )
        self.assertTrue(can_memory_answer(record))
        self.assertEqual(validate_memory_record(record), [])

    def test_rejected_memory_cannot_answer(self):
        record = _memory_record(
            lifecycle_state=MemoryLifecycleState.rejected,
            owner_confirmation_status="rejected",
            use_policy=MemoryUsePolicy.blocked,
        )
        self.assertFalse(can_memory_answer(record))

    def test_superseded_memory_cannot_answer(self):
        record = _memory_record(
            lifecycle_state=MemoryLifecycleState.superseded,
            owner_confirmation_status="confirmed",
            use_policy=MemoryUsePolicy.blocked,
        )
        self.assertFalse(can_memory_answer(record))

    def test_baseline_reflex_only_memory_cannot_be_confirmed_as_truth(self):
        record = _memory_record(
            lifecycle_state=MemoryLifecycleState.confirmed,
            owner_confirmation_status="confirmed",
            use_policy=MemoryUsePolicy.needs_confirmation,
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.baseline_reflex),
            ),
            provenance=_provenance(source_type=MemorySourceType.baseline_reflex),
        )
        self.assertFalse(can_memory_answer(record))
        errors = validate_memory_record(record)
        self.assertIn("baseline_reflex_only_memory_cannot_be_confirmed", errors)
        self.assertIn("baseline_reflex_only_memory_cannot_be_owner_confirmed", errors)

    def test_observation_record_is_not_truth_and_cannot_answer(self):
        observation = ObservationRecord(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version="1",
            observation_id="obs-002",
            raw_input="input B",
            context="ctx",
            observed_at="2026-06-12T00:00:00+00:00",
            input_channel="v4_cli",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.system_observation),
            ),
            candidate_memory_ids=("cand-001",),
            provenance=_provenance(source_type=MemorySourceType.system_observation),
        )
        self.assertFalse(observation_can_answer(observation))
        self.assertEqual(validate_observation_record(observation), [])

    def test_teaching_candidate_is_pending_and_not_active_memory(self):
        candidate = TeachingCandidate(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version="1",
            candidate_id="cand-002",
            proposed_memory_type=MemoryType.semantic,
            proposed_content_summary="summary C",
            proposed_use_policy=MemoryUsePolicy.needs_confirmation,
            owner_statement="statement B",
            status="pending",
            confidence=ConfidenceLabel.weak,
            limitations=("candidate_not_truth",),
            provenance=_provenance(source_type=MemorySourceType.owner_input),
        )
        self.assertFalse(teaching_candidate_is_active_memory(candidate))
        invalid = TeachingCandidate(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version="1",
            candidate_id="cand-002b",
            proposed_memory_type=MemoryType.semantic,
            proposed_content_summary="summary C",
            proposed_use_policy=MemoryUsePolicy.may_answer,
            owner_statement="statement B",
            status="pending",
            confidence=ConfidenceLabel.weak,
            limitations=("candidate_not_truth",),
            provenance=_provenance(source_type=MemorySourceType.owner_input),
        )
        self.assertIn("pending_candidate_cannot_may_answer", validate_teaching_candidate(invalid))

    def test_accepted_teaching_candidate_still_not_active_until_confirmation_service(self):
        candidate = TeachingCandidate(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version="1",
            candidate_id="cand-003",
            proposed_memory_type=MemoryType.semantic,
            proposed_content_summary="summary D",
            proposed_use_policy=MemoryUsePolicy.may_answer,
            owner_statement="statement C",
            status="accepted",
            confidence=ConfidenceLabel.medium,
            limitations=("await_confirmation_service",),
            provenance=_provenance(source_type=MemorySourceType.owner_input),
        )
        self.assertFalse(teaching_candidate_is_active_memory(candidate))
        self.assertIn(
            "accepted_candidate_is_not_active_memory_until_confirmation_service",
            validate_teaching_candidate(candidate),
        )

    def test_pattern_requires_owner_confirmed_source_memories(self):
        pattern = PatternRecord(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version="1",
            pattern_id="pat-002",
            pattern_type="behavioral",
            source_memory_ids=("mem-confirmed-002", "mem-confirmed-003"),
            generalized_summary="pattern summary B",
            confidence=ConfidenceLabel.strong,
            minimum_confirmed_examples=2,
            owner_confirmation_required=True,
            use_policy=MemoryUsePolicy.may_suggest,
            limitations=("confirmed_sources_only",),
            provenance=_provenance(source_type=MemorySourceType.owner_confirmation),
        )
        self.assertEqual(validate_pattern_record(pattern), [])

    def test_pattern_cannot_form_from_unconfirmed_or_baseline_reflex_examples(self):
        pattern = PatternRecord(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version="1",
            pattern_id="pat-003",
            pattern_type="behavioral",
            source_memory_ids=("mem-reflex-001",),
            generalized_summary="pattern summary C",
            confidence=ConfidenceLabel.weak,
            minimum_confirmed_examples=1,
            owner_confirmation_required=False,
            use_policy=MemoryUsePolicy.may_answer,
            limitations=(),
            provenance=_provenance(source_type=MemorySourceType.baseline_reflex),
        )
        errors = validate_pattern_record(pattern)
        self.assertIn("pattern_cannot_use_baseline_reflex_as_confirmed_evidence", errors)
        self.assertIn("pattern_may_answer_requires_owner_confirmation", errors)

    def test_social_norm_memory_requires_owner_confirmation_and_context_bound_limitation(self):
        record = _memory_record(
            memory_type=MemoryType.social_norm,
            lifecycle_state=MemoryLifecycleState.confirmed,
            owner_confirmation_status="confirmed",
            use_policy=MemoryUsePolicy.may_answer,
            sensitivity_hint="context_bound:owner_taught_norm",
            interpretation_sources=(
                _interpretation_source(
                    source_type=MemorySourceType.owner_confirmation,
                    limitations=("context_bound:owner_taught_only",),
                    verified=True,
                ),
            ),
            provenance=_provenance(source_type=MemorySourceType.owner_confirmation),
        )
        self.assertEqual(validate_memory_record(record), [])
        invalid = _memory_record(
            memory_type=MemoryType.social_norm,
            lifecycle_state=MemoryLifecycleState.pending_confirmation,
            owner_confirmation_status="pending",
            use_policy=MemoryUsePolicy.may_suggest,
            sensitivity_hint=None,
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.owner_input),
            ),
        )
        errors = validate_memory_record(invalid)
        self.assertIn("social_norm_requires_owner_confirmation", errors)
        self.assertIn("social_norm_requires_context_bound_sensitivity_hint", errors)

    def test_risk_policy_memory_requires_confirmation_or_evidence_for_learned_content(self):
        record = _memory_record(
            memory_type=MemoryType.risk_policy,
            lifecycle_state=MemoryLifecycleState.confirmed,
            owner_confirmation_status="confirmed",
            use_policy=MemoryUsePolicy.may_suggest,
            interpretation_sources=(
                _interpretation_source(
                    source_type=MemorySourceType.evidence_source,
                    verified=True,
                ),
            ),
            provenance=_provenance(source_type=MemorySourceType.evidence_source),
        )
        self.assertEqual(validate_memory_record(record), [])
        invalid = _memory_record(
            memory_type=MemoryType.risk_policy,
            lifecycle_state=MemoryLifecycleState.pending_confirmation,
            owner_confirmation_status="pending",
            use_policy=MemoryUsePolicy.may_answer,
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.owner_input),
            ),
        )
        errors = validate_memory_record(invalid)
        self.assertIn("risk_policy_requires_confirmation_for_learned_content", errors)
        self.assertIn("risk_policy_requires_evidence_or_verification", errors)

    def test_new_memory_id_is_deterministic_and_does_not_expose_raw_text(self):
        first = new_memory_id("mem", "input A")
        second = new_memory_id("mem", "input A")
        third = new_memory_id("mem", "input B")
        self.assertEqual(first, second)
        self.assertNotEqual(first, third)
        self.assertNotIn("input A", first)
        self.assertTrue(first.startswith("mem-"))

    def test_validation_catches_missing_provenance_schema_version(self):
        with self.assertRaises(ValueError):
            MemoryProvenance(
                schema_version="9.9",
                source_type=MemorySourceType.owner_input,
                created_at="2026-06-12T00:00:00+00:00",
                created_by="contract_test",
            )

    def test_validation_catches_invalid_use_policy_lifecycle_combinations(self):
        record = _memory_record(
            lifecycle_state=MemoryLifecycleState.rejected,
            owner_confirmation_status="rejected",
            use_policy=MemoryUsePolicy.may_answer,
        )
        self.assertIn("non_active_memory_cannot_may_answer", validate_memory_record(record))

    def test_no_provider_network_or_api_key_required(self):
        source = CONTRACT_PATH.read_text(encoding="utf-8").lower()
        self.assertNotIn("requests", source)
        self.assertNotIn("urllib", source)
        self.assertNotIn("api_key", source)
        record = _memory_record(use_policy=MemoryUsePolicy.may_answer)
        self.assertIn("unconfirmed_memory_cannot_may_answer", validate_memory_record(record))

    def test_no_runtime_behavior_files_imported_or_mutated(self):
        tree = ast.parse(CONTRACT_PATH.read_text(encoding="utf-8"))
        imports = {
            node.module
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module
        }
        forbidden_roots = (
            "core.services.v4.semantic_intake",
            "core.services.v4.baseline_intent_resolver",
            "core.services.v4.response_composer",
        )
        for root in forbidden_roots:
            self.assertFalse(any(item == root or item.startswith(root + ".") for item in imports))

    def test_no_natural_language_greeting_or_name_phrase_table_in_contract_module(self):
        source = CONTRACT_PATH.read_text(encoding="utf-8").lower()
        forbidden_samples = (
            "hello",
            "namaste",
            "good morning",
            "what is your name",
            "remember when",
        )
        for sample in forbidden_samples:
            self.assertNotIn(sample, source, msg=f"forbidden sample found: {sample}")

    def test_contract_module_imports_without_side_effects(self):
        import importlib

        module = importlib.import_module("core.contracts.v4.memory_organization")
        self.assertEqual(module.MEMORY_ORGANIZATION_SCHEMA_VERSION, "1.0")

    def test_dataclass_serialization_and_source_event_id_preserved(self):
        record = _memory_record(source_event_id="event-xyz")
        payload = asdict(record)
        self.assertEqual(payload["source_event_id"], "event-xyz")
        self.assertEqual(payload["schema_version"], MEMORY_ORGANIZATION_SCHEMA_VERSION)


if __name__ == "__main__":
    unittest.main()
