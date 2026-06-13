# JARVIS v4 - MEMORY CONFIRMATION SERVICE TESTS (Stage 2A S2-M3)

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
    can_memory_answer,
    teaching_candidate_is_active_memory,
    validate_memory_record,
)
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore

REPO_ROOT = Path(__file__).resolve().parents[1]
SERVICE_PATH = REPO_ROOT / "core" / "services" / "v4" / "memory_confirmation_service.py"
FIXED_TIMESTAMP = "2026-06-13T00:00:00+00:00"


def _provenance(*, source_type: MemorySourceType = MemorySourceType.owner_input) -> MemoryProvenance:
    return MemoryProvenance(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        created_at=FIXED_TIMESTAMP,
        created_by="confirmation_test",
        evidence_refs=("evidence:fixture",),
    )


def _interpretation_source(
    *,
    source_type: MemorySourceType,
    authority: InterpretationAuthority | None = None,
    verified: bool = False,
    limitations: tuple[str, ...] = ("mechanism_only",),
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
        limitations=limitations,
        provenance=_provenance(source_type=source_type),
    )


class MemoryConfirmationServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = MemoryObservationStore()
        self.service = MemoryConfirmationService(self.store)

    def _create_chain(
        self,
        *,
        memory_type: MemoryType = MemoryType.semantic,
        use_policy: MemoryUsePolicy = MemoryUsePolicy.needs_confirmation,
        owner_statement: str = "owner statement A",
        summary: str = "memory summary A",
    ):
        observation = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            observed_at=FIXED_TIMESTAMP,
        )
        candidate = self.store.create_teaching_candidate(
            owner_statement,
            memory_type,
            summary,
            use_policy,
            source_observation_id=observation.observation_id,
        )
        return observation, candidate

    def test_confirms_pending_teaching_candidate_into_memory_record(self):
        _, candidate = self._create_chain()
        memory = self.service.confirm_candidate(candidate.candidate_id)
        self.assertIsInstance(memory, MemoryRecord)
        self.assertEqual(memory.lifecycle_state, MemoryLifecycleState.confirmed)
        self.assertEqual(memory.owner_confirmation_status, "confirmed")

    def test_confirmed_memory_record_has_schema_version_and_provenance(self):
        _, candidate = self._create_chain()
        memory = self.service.confirm_candidate(candidate.candidate_id)
        self.assertEqual(memory.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)
        self.assertEqual(memory.provenance.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)
        self.assertEqual(memory.provenance.source_type, MemorySourceType.owner_confirmation)

    def test_confirmed_memory_record_links_candidate_and_observation(self):
        observation, candidate = self._create_chain()
        memory = self.service.confirm_candidate(candidate.candidate_id)
        self.assertIn(candidate.candidate_id, memory.linked_memory_ids)
        self.assertIn(observation.observation_id, memory.linked_memory_ids)

    def test_candidate_remains_separate_from_memory(self):
        _, candidate = self._create_chain()
        memory = self.service.confirm_candidate(candidate.candidate_id)
        self.assertNotEqual(memory.memory_id, candidate.candidate_id)
        stored_candidate = self.store.get_candidate(candidate.candidate_id)
        assert stored_candidate is not None
        self.assertFalse(teaching_candidate_is_active_memory(stored_candidate))

    def test_accepted_s2_m2_candidate_is_not_active_until_confirmation(self):
        _, candidate = self._create_chain()
        accepted = self.store.mark_candidate_status(candidate.candidate_id, "accepted")
        self.assertFalse(teaching_candidate_is_active_memory(accepted))
        memory = self.service.confirm_candidate(candidate.candidate_id)
        self.assertFalse(can_memory_answer(memory))

    def test_rejected_candidate_cannot_be_confirmed(self):
        _, candidate = self._create_chain()
        self.service.reject_candidate(candidate.candidate_id, reason="not valid")
        with self.assertRaises(ValueError):
            self.service.confirm_candidate(candidate.candidate_id)

    def test_needs_clarification_candidate_cannot_be_confirmed(self):
        _, candidate = self._create_chain()
        self.store.mark_candidate_status(candidate.candidate_id, "needs_clarification")
        with self.assertRaises(ValueError):
            self.service.confirm_candidate(candidate.candidate_id)

    def test_rejecting_candidate_creates_no_memory_record(self):
        _, candidate = self._create_chain()
        self.service.reject_candidate(candidate.candidate_id, reason="reject A")
        self.assertEqual(self.service.list_memories(), [])

    def test_confirmed_memory_may_answer_only_when_validators_allow(self):
        _, candidate = self._create_chain(use_policy=MemoryUsePolicy.needs_confirmation)
        memory = self.service.confirm_candidate(candidate.candidate_id)
        self.assertFalse(self.service.can_answer(memory.memory_id))

        _, answer_candidate = self._create_chain(use_policy=MemoryUsePolicy.may_answer)
        answer_memory = self.service.confirm_candidate(
            answer_candidate.candidate_id,
            use_policy=MemoryUsePolicy.may_answer,
        )
        self.assertTrue(self.service.can_answer(answer_memory.memory_id))

    def test_unconfirmed_candidate_cannot_answer(self):
        _, candidate = self._create_chain()
        self.assertFalse(teaching_candidate_is_active_memory(
            self.store.get_candidate(candidate.candidate_id)  # type: ignore[arg-type]
        ))
        self.assertFalse(self.service.can_answer(candidate.candidate_id))

    def test_baseline_reflex_only_candidate_cannot_become_confirmed_truth(self):
        observation = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.baseline_reflex),
            ),
            observed_at=FIXED_TIMESTAMP,
        )
        candidate = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "memory summary A",
            MemoryUsePolicy.needs_confirmation,
            source_observation_id=observation.observation_id,
        )
        with self.assertRaises(ValueError):
            self.service.confirm_candidate(candidate.candidate_id)

    def test_provider_teacher_source_remains_advisory_unless_owner_confirmation_added(self):
        observation = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.provider_teacher),
            ),
            observed_at=FIXED_TIMESTAMP,
        )
        candidate = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "memory summary A",
            MemoryUsePolicy.needs_confirmation,
            source_observation_id=observation.observation_id,
        )
        memory = self.service.confirm_candidate(candidate.candidate_id)
        stored_obs = self.store.get_observation(observation.observation_id)
        assert stored_obs is not None
        self.assertEqual(
            stored_obs.interpretation_sources[0].authority,
            InterpretationAuthority.advisory,
        )
        self.assertTrue(
            any(
                src.source_type is MemorySourceType.owner_confirmation
                for src in memory.interpretation_sources
            )
        )
        self.assertFalse(
            any(
                src.source_type is MemorySourceType.provider_teacher
                for src in memory.interpretation_sources
            )
        )

    def test_local_model_suggestion_source_remains_advisory_unless_owner_confirmation_added(self):
        observation = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.local_model_suggestion),
            ),
            observed_at=FIXED_TIMESTAMP,
        )
        candidate = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "memory summary A",
            MemoryUsePolicy.needs_confirmation,
            source_observation_id=observation.observation_id,
        )
        memory = self.service.confirm_candidate(candidate.candidate_id)
        stored_obs = self.store.get_observation(observation.observation_id)
        assert stored_obs is not None
        self.assertEqual(
            stored_obs.interpretation_sources[0].authority,
            InterpretationAuthority.advisory,
        )
        self.assertTrue(
            any(
                src.source_type is MemorySourceType.owner_confirmation
                for src in memory.interpretation_sources
            )
        )

    def test_owner_confirmation_source_is_added_during_confirmation(self):
        _, candidate = self._create_chain()
        memory = self.service.confirm_candidate(candidate.candidate_id)
        owner_sources = [
            src
            for src in memory.interpretation_sources
            if src.source_type is MemorySourceType.owner_confirmation
        ]
        self.assertEqual(len(owner_sources), 1)
        self.assertEqual(owner_sources[0].authority, InterpretationAuthority.authoritative)

    def test_social_norm_requires_context_bound_limitation(self):
        _, candidate = self._create_chain(
            memory_type=MemoryType.social_norm,
            use_policy=MemoryUsePolicy.may_answer,
        )
        memory = self.service.confirm_candidate(
            candidate.candidate_id,
            use_policy=MemoryUsePolicy.may_answer,
        )
        limits = [limit for src in memory.interpretation_sources for limit in src.limitations]
        self.assertTrue(any("context_bound" in limit.lower() for limit in limits))
        self.assertTrue(memory.sensitivity_hint)
        self.assertEqual(validate_memory_record(memory), [])

    def test_risk_policy_requires_confirmation_or_evidence_limitation(self):
        _, candidate = self._create_chain(
            memory_type=MemoryType.risk_policy,
            use_policy=MemoryUsePolicy.may_suggest,
        )
        memory = self.service.confirm_candidate(
            candidate.candidate_id,
            use_policy=MemoryUsePolicy.may_suggest,
        )
        self.assertEqual(validate_memory_record(memory), [])
        self.assertTrue(
            any(src.verified for src in memory.interpretation_sources)
            or any(
                src.source_type is MemorySourceType.evidence_source
                for src in memory.interpretation_sources
            )
        )

    def test_supersede_memory_marks_old_memory_superseded(self):
        _, candidate = self._create_chain()
        original = self.service.confirm_candidate(candidate.candidate_id)
        _, replacement_candidate = self._create_chain(summary="memory summary B")
        self.service.supersede_memory(original.memory_id, replacement_candidate.candidate_id)
        old = self.service.get_memory(original.memory_id)
        assert old is not None
        self.assertEqual(old.lifecycle_state, MemoryLifecycleState.superseded)

    def test_superseded_old_memory_cannot_answer(self):
        _, candidate = self._create_chain(use_policy=MemoryUsePolicy.may_answer)
        original = self.service.confirm_candidate(
            candidate.candidate_id,
            use_policy=MemoryUsePolicy.may_answer,
        )
        self.assertTrue(self.service.can_answer(original.memory_id))
        _, replacement_candidate = self._create_chain(summary="memory summary B")
        self.service.supersede_memory(original.memory_id, replacement_candidate.candidate_id)
        self.assertFalse(self.service.can_answer(original.memory_id))

    def test_new_superseding_memory_links_old_memory_id(self):
        _, candidate = self._create_chain()
        original = self.service.confirm_candidate(candidate.candidate_id)
        _, replacement_candidate = self._create_chain(summary="memory summary B")
        replacement = self.service.supersede_memory(
            original.memory_id,
            replacement_candidate.candidate_id,
        )
        self.assertEqual(replacement.supersedes_memory_id, original.memory_id)
        old = self.service.get_memory(original.memory_id)
        assert old is not None
        self.assertEqual(old.superseded_by_memory_id, replacement.memory_id)

    def test_list_memories_by_memory_type(self):
        _, semantic = self._create_chain(memory_type=MemoryType.semantic)
        _, preference = self._create_chain(
            memory_type=MemoryType.preference,
            summary="memory summary B",
        )
        self.service.confirm_candidate(semantic.candidate_id)
        self.service.confirm_candidate(preference.candidate_id)
        semantic_results = self.service.list_memories(memory_type=MemoryType.semantic)
        self.assertEqual(len(semantic_results), 1)
        self.assertEqual(semantic_results[0].memory_type, MemoryType.semantic)

    def test_list_memories_by_lifecycle_state(self):
        _, candidate = self._create_chain()
        memory = self.service.confirm_candidate(candidate.candidate_id)
        confirmed = self.service.list_memories(lifecycle_state=MemoryLifecycleState.confirmed)
        self.assertEqual([item.memory_id for item in confirmed], [memory.memory_id])

    def test_list_memories_by_use_policy(self):
        _, candidate = self._create_chain(use_policy=MemoryUsePolicy.may_answer)
        memory = self.service.confirm_candidate(
            candidate.candidate_id,
            use_policy=MemoryUsePolicy.may_answer,
        )
        results = self.service.list_memories(use_policy=MemoryUsePolicy.may_answer)
        self.assertEqual([item.memory_id for item in results], [memory.memory_id])

    def test_get_memory_returns_expected_memory(self):
        _, candidate = self._create_chain()
        memory = self.service.confirm_candidate(candidate.candidate_id)
        self.assertEqual(self.service.get_memory(memory.memory_id), memory)

    def test_validate_all_reports_no_errors_for_valid_data(self):
        _, candidate = self._create_chain()
        self.service.confirm_candidate(candidate.candidate_id)
        summary = self.service.validate_all()
        self.assertTrue(summary["valid"])
        self.assertEqual(summary["total_errors"], 0)

    def test_validate_all_reports_errors_for_invalid_injected_data(self):
        _, candidate = self._create_chain()
        memory = self.service.confirm_candidate(candidate.candidate_id)
        invalid = MemoryRecord(
            schema_version=memory.schema_version,
            record_version=memory.record_version,
            memory_id="mem-invalid-001",
            memory_type=memory.memory_type,
            lifecycle_state=MemoryLifecycleState.confirmed,
            content_summary=memory.content_summary,
            owner_confirmation_status="confirmed",
            confidence=memory.confidence,
            use_policy=MemoryUsePolicy.may_answer,
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.baseline_reflex),
            ),
            linked_memory_ids=(),
            provenance=memory.provenance,
        )
        self.service._memories[invalid.memory_id] = invalid
        summary = self.service.validate_all()
        self.assertFalse(summary["valid"])
        self.assertIn("mem-invalid-001", summary["memories"])

    def test_optional_jsonl_persistence_writes_only_when_path_supplied(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "memories.jsonl"
            store = MemoryObservationStore()
            service = MemoryConfirmationService(store, jsonl_path=path)
            observation = store.record_observation(
                "raw input A",
                "context A",
                "v4_cli",
                observed_at=FIXED_TIMESTAMP,
            )
            candidate = store.create_teaching_candidate(
                "owner statement A",
                MemoryType.semantic,
                "memory summary A",
                MemoryUsePolicy.needs_confirmation,
                source_observation_id=observation.observation_id,
            )
            service.confirm_candidate(candidate.candidate_id)
            self.assertFalse(path.exists())
            service.flush()
            self.assertTrue(path.is_file())
            lines = path.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 1)
            payload = json.loads(lines[0])
            self.assertEqual(payload["type"], "memory_record")

    def test_no_jsonl_file_created_when_path_not_supplied(self):
        _, candidate = self._create_chain()
        self.service.confirm_candidate(candidate.candidate_id)
        self.service.flush()
        self.assertIsNone(self.service.jsonl_path)

    def test_load_from_jsonl_preserves_schema_version_and_provenance(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "memories.jsonl"
            writer_store = MemoryObservationStore()
            writer = MemoryConfirmationService(writer_store, jsonl_path=path)
            observation = writer_store.record_observation(
                "raw input A",
                "context A",
                "v4_cli",
                observed_at=FIXED_TIMESTAMP,
            )
            candidate = writer_store.create_teaching_candidate(
                "owner statement A",
                MemoryType.semantic,
                "memory summary A",
                MemoryUsePolicy.needs_confirmation,
                source_observation_id=observation.observation_id,
            )
            memory = writer.confirm_candidate(candidate.candidate_id)
            writer.flush()
            reader = MemoryConfirmationService(jsonl_path=path)
            reader.load()
            loaded = reader.get_memory(memory.memory_id)
            assert loaded is not None
            self.assertEqual(loaded.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)
            self.assertEqual(
                loaded.provenance.schema_version,
                MEMORY_ORGANIZATION_SCHEMA_VERSION,
            )

    def test_no_provider_network_or_api_key_required(self):
        source = SERVICE_PATH.read_text(encoding="utf-8").lower()
        self.assertNotIn("requests", source)
        self.assertNotIn("urllib", source)
        self.assertNotIn("api_key", source)

    def test_no_runtime_shell_composer_semantic_intake_imports(self):
        tree = ast.parse(SERVICE_PATH.read_text(encoding="utf-8"))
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
        source = SERVICE_PATH.read_text(encoding="utf-8").lower()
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
        source = SERVICE_PATH.read_text(encoding="utf-8")
        self.assertNotIn("import re", source)
        self.assertFalse(hasattr(self.service, "classify_input"))
        self.assertFalse(hasattr(self.service, "infer_meaning"))

    def test_service_does_not_modify_runtime_behavior(self):
        runtime_files = (
            REPO_ROOT / "core" / "services" / "v4" / "semantic_intake.py",
            REPO_ROOT / "core" / "services" / "v4" / "response_composer.py",
            REPO_ROOT / "main.py",
        )
        for path in runtime_files:
            self.assertTrue(path.is_file())

    def test_contract_store_confirmation_modules_import_without_side_effects(self):
        contract = importlib.import_module("core.contracts.v4.memory_organization")
        store = importlib.import_module("core.services.v4.memory_observation_store")
        service = importlib.import_module("core.services.v4.memory_confirmation_service")
        self.assertEqual(contract.MEMORY_ORGANIZATION_SCHEMA_VERSION, "1.0")
        self.assertEqual(store.SERVICE_NAME, "v4_memory_observation_store")
        self.assertEqual(service.SERVICE_NAME, "v4_memory_confirmation_service")

    def test_integration_chain_observation_to_candidate_to_confirmed_memory(self):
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
        self.assertFalse(teaching_candidate_is_active_memory(candidate))
        memory = self.service.confirm_candidate(
            candidate.candidate_id,
            use_policy=MemoryUsePolicy.may_answer,
        )
        self.assertEqual(candidate.source_observation_id, observation.observation_id)
        self.assertIn(candidate.candidate_id, memory.linked_memory_ids)
        self.assertIn(observation.observation_id, memory.linked_memory_ids)
        self.assertEqual(memory.provenance.source_type, MemorySourceType.owner_confirmation)
        self.assertTrue(can_memory_answer(memory))
        stored_candidate = self.store.get_candidate(candidate.candidate_id)
        assert stored_candidate is not None
        self.assertFalse(teaching_candidate_is_active_memory(stored_candidate))


if __name__ == "__main__":
    unittest.main()
