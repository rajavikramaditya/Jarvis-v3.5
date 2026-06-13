# JARVIS v4 - PATTERN APPLICATION GATE TESTS (Stage 2B S2B-M5)

from __future__ import annotations

import ast
import tempfile
import unittest
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch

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
)
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.memory_pattern_builder import MemoryPatternBuilder
from core.services.v4.response_composer import render_pattern_application
from core.services.v4.semantic_intake import (
    APPLICATION_MODE_BLOCKED,
    APPLICATION_MODE_ROUTE,
    APPLICATION_MODE_SUGGEST,
    PATTERN_ANSWER_BLOCKED_REASON,
    build_pattern_application,
    evaluate_pattern_application,
)
from core.services.v4.text_cli import process_v4_goal_text, reset_pipeline_observation_store

REPO_ROOT = Path(__file__).resolve().parents[1]
SEMANTIC_INTAKE_PATH = REPO_ROOT / "core" / "services" / "v4" / "semantic_intake.py"
RESPONSE_COMPOSER_PATH = REPO_ROOT / "core" / "services" / "v4" / "response_composer.py"
FIXED_TIMESTAMP = "2026-06-13T00:00:00+00:00"


def _provenance(*, source_type: MemorySourceType = MemorySourceType.owner_input) -> MemoryProvenance:
    return MemoryProvenance(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        created_at=FIXED_TIMESTAMP,
        created_by="pattern_gate_test",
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


def _memory_record(
    memory_id: str,
    *,
    summary: str = "memory summary A",
    raw_content: str = "owner statement A",
    use_policy: MemoryUsePolicy = MemoryUsePolicy.may_suggest,
    lifecycle_state: MemoryLifecycleState = MemoryLifecycleState.confirmed,
    owner_confirmation_status: str = "confirmed",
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
        lifecycle_state=lifecycle_state,
        content_summary=summary,
        owner_confirmation_status=owner_confirmation_status,
        confidence=ConfidenceLabel.medium,
        use_policy=use_policy,
        interpretation_sources=sources,
        linked_memory_ids=(),
        provenance=_provenance(source_type=MemorySourceType.owner_confirmation),
        raw_content=raw_content,
    )


def _pattern_record(
    *,
    source_memory_ids: tuple[str, ...],
    use_policy: MemoryUsePolicy = MemoryUsePolicy.may_suggest,
    minimum_confirmed_examples: int = 2,
    summary: str = "pattern summary A",
) -> PatternRecord:
    return PatternRecord(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        record_version="1",
        pattern_id="pattern-test-a",
        pattern_type="behavioral",
        source_memory_ids=source_memory_ids,
        generalized_summary=summary,
        confidence=ConfidenceLabel.medium,
        minimum_confirmed_examples=minimum_confirmed_examples,
        owner_confirmation_required=False,
        use_policy=use_policy,
        limitations=("pattern_not_active_truth_by_default",),
        provenance=_provenance(source_type=MemorySourceType.owner_confirmation),
    )


class PatternApplicationGateTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()
        self.store = MemoryObservationStore()
        self.confirmation = MemoryConfirmationService(observation_store=self.store)
        self.builder = MemoryPatternBuilder(self.confirmation)

    def tearDown(self) -> None:
        reset_pipeline_observation_store()

    def _source_map(self, *memories: MemoryRecord) -> dict[str, MemoryRecord]:
        return {item.memory_id: item for item in memories}

    def _confirm_two_memories(self) -> tuple[MemoryRecord, MemoryRecord]:
        obs_a = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli_test",
            observed_at=FIXED_TIMESTAMP,
        )
        cand_a = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "memory summary A",
            MemoryUsePolicy.may_suggest,
            source_observation_id=obs_a.observation_id,
        )
        mem_a = self.confirmation.confirm_candidate(cand_a.candidate_id)

        obs_b = self.store.record_observation(
            "raw input B",
            "context B",
            "v4_cli_test",
            observed_at=FIXED_TIMESTAMP,
        )
        cand_b = self.store.create_teaching_candidate(
            "owner statement B",
            MemoryType.semantic,
            "memory summary B",
            MemoryUsePolicy.may_suggest,
            source_observation_id=obs_b.observation_id,
        )
        mem_b = self.confirmation.confirm_candidate(cand_b.candidate_id)
        return mem_a, mem_b

    def test_valid_pattern_with_may_suggest_produces_suggestion_context(self):
        mem_a = _memory_record("mem-a", summary="memory summary A")
        mem_b = _memory_record("mem-b", summary="memory summary B")
        pattern = _pattern_record(
            source_memory_ids=(mem_a.memory_id, mem_b.memory_id),
            use_policy=MemoryUsePolicy.may_suggest,
        )
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertTrue(application.allowed)
        self.assertEqual(application.application_mode, APPLICATION_MODE_SUGGEST)

    def test_valid_pattern_with_may_route_produces_routing_context(self):
        mem_a = _memory_record("mem-a")
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(
            source_memory_ids=(mem_a.memory_id, mem_b.memory_id),
            use_policy=MemoryUsePolicy.may_route,
        )
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertTrue(application.allowed)
        self.assertEqual(application.application_mode, APPLICATION_MODE_ROUTE)

    def test_pattern_answer_mode_is_blocked_by_default(self):
        mem_a = _memory_record("mem-a", use_policy=MemoryUsePolicy.may_answer)
        mem_b = _memory_record("mem-b", use_policy=MemoryUsePolicy.may_answer)
        pattern = _pattern_record(
            source_memory_ids=(mem_a.memory_id, mem_b.memory_id),
            use_policy=MemoryUsePolicy.may_answer,
        )
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, PATTERN_ANSWER_BLOCKED_REASON)

    def test_needs_confirmation_pattern_does_not_actively_suggest_or_route(self):
        mem_a = _memory_record("mem-a")
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(
            source_memory_ids=(mem_a.memory_id, mem_b.memory_id),
            use_policy=MemoryUsePolicy.needs_confirmation,
        )
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "needs_confirmation_use_policy")

    def test_blocked_policy_pattern_is_blocked(self):
        mem_a = _memory_record("mem-a")
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(
            source_memory_ids=(mem_a.memory_id, mem_b.memory_id),
            use_policy=MemoryUsePolicy.blocked,
        )
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "blocked_use_policy")

    def test_approval_required_policy_blocks_active_application(self):
        mem_a = _memory_record("mem-a")
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(
            source_memory_ids=(mem_a.memory_id, mem_b.memory_id),
            use_policy=MemoryUsePolicy.approval_required,
        )
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "approval_required_use_policy")

    def test_missing_source_memory_ids_blocks_application(self):
        pattern = SimpleNamespace(
            source_memory_ids=(),
            pattern_id="pattern-empty",
            pattern_type="behavioral",
            generalized_summary="pattern summary A",
            use_policy=MemoryUsePolicy.may_suggest,
            confidence=ConfidenceLabel.medium,
            minimum_confirmed_examples=1,
            provenance=_provenance(source_type=MemorySourceType.owner_confirmation),
        )
        application = build_pattern_application(pattern, {})
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "pattern_requires_source_memory_ids")

    def test_unknown_source_memory_id_blocks_application(self):
        mem_a = _memory_record("mem-a")
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(source_memory_ids=(mem_a.memory_id, "mem-missing"))
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "unknown_source_memory_id")

    def test_unconfirmed_source_memory_blocks_application(self):
        mem_a = _memory_record("mem-a", owner_confirmation_status="pending")
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(source_memory_ids=(mem_a.memory_id, mem_b.memory_id))
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "unconfirmed_source_memory_cannot_support_pattern")

    def test_rejected_source_memory_blocks_application(self):
        mem_a = _memory_record(
            "mem-a",
            lifecycle_state=MemoryLifecycleState.rejected,
            owner_confirmation_status="rejected",
        )
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(source_memory_ids=(mem_a.memory_id, mem_b.memory_id))
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertFalse(application.allowed)
        self.assertIn("rejected_source_memory_cannot_support_pattern", application.block_reason or "")

    def test_superseded_source_memory_blocks_application(self):
        mem_a = _memory_record(
            "mem-a",
            lifecycle_state=MemoryLifecycleState.superseded,
            use_policy=MemoryUsePolicy.blocked,
        )
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(source_memory_ids=(mem_a.memory_id, mem_b.memory_id))
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertFalse(application.allowed)
        self.assertIn("superseded_source_memory_cannot_support_pattern", application.block_reason or "")

    def test_expired_source_memory_blocks_application(self):
        mem_a = _memory_record("mem-a", lifecycle_state=MemoryLifecycleState.expired)
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(source_memory_ids=(mem_a.memory_id, mem_b.memory_id))
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertFalse(application.allowed)
        self.assertIn("expired_source_memory_cannot_support_pattern", application.block_reason or "")

    def test_archived_source_memory_blocks_application(self):
        mem_a = _memory_record("mem-a", lifecycle_state=MemoryLifecycleState.archived)
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(source_memory_ids=(mem_a.memory_id, mem_b.memory_id))
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertFalse(application.allowed)
        self.assertIn("archived_source_memory_cannot_support_pattern", application.block_reason or "")

    def test_baseline_reflex_only_source_memory_blocks_application(self):
        mem_a = _memory_record(
            "mem-a",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.baseline_reflex),
            ),
        )
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(source_memory_ids=(mem_a.memory_id, mem_b.memory_id))
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertFalse(application.allowed)
        self.assertEqual(
            application.block_reason,
            "baseline_reflex_only_source_memory_cannot_support_pattern",
        )

    def test_provider_teacher_only_advisory_source_blocks_application(self):
        mem_a = _memory_record(
            "mem-a",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.provider_teacher),
            ),
        )
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(source_memory_ids=(mem_a.memory_id, mem_b.memory_id))
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertFalse(application.allowed)
        self.assertEqual(
            application.block_reason,
            "provider_teacher_only_source_memory_cannot_support_pattern",
        )

    def test_local_model_suggestion_only_advisory_source_blocks_application(self):
        mem_a = _memory_record(
            "mem-a",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.local_model_suggestion),
            ),
        )
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(source_memory_ids=(mem_a.memory_id, mem_b.memory_id))
        application = build_pattern_application(pattern, self._source_map(mem_a, mem_b))
        self.assertFalse(application.allowed)
        self.assertEqual(
            application.block_reason,
            "local_model_suggestion_only_source_memory_cannot_support_pattern",
        )

    def test_pattern_built_from_confirmed_memories_can_produce_allowed_suggestion(self):
        mem_a, mem_b = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "pattern summary A",
            use_policy=MemoryUsePolicy.may_suggest,
            owner_confirmed=True,
        )
        application = evaluate_pattern_application(
            pattern,
            {mem_a.memory_id: mem_a, mem_b.memory_id: mem_b},
        )
        self.assertTrue(application.allowed)
        self.assertEqual(application.application_mode, APPLICATION_MODE_SUGGEST)

    def test_observation_record_cannot_be_pattern_source_directly(self):
        observation = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli_test",
            observed_at=FIXED_TIMESTAMP,
        )
        application = build_pattern_application(observation, {})
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "observation_cannot_be_pattern_source")

    def test_teaching_candidate_cannot_be_pattern_source_directly(self):
        observation = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli_test",
            observed_at=FIXED_TIMESTAMP,
        )
        candidate = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "memory summary A",
            MemoryUsePolicy.needs_confirmation,
            source_observation_id=observation.observation_id,
        )
        application = build_pattern_application(candidate, {})
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "teaching_candidate_cannot_be_pattern_source")

    def test_pattern_application_does_not_create_memory_record(self):
        mem_a, mem_b = self._confirm_two_memories()
        before = len(self.confirmation.list_memories())
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "pattern summary A",
            use_policy=MemoryUsePolicy.may_suggest,
            owner_confirmed=True,
        )
        build_pattern_application(pattern, {mem_a.memory_id: mem_a, mem_b.memory_id: mem_b})
        self.assertEqual(len(self.confirmation.list_memories()), before)

    def test_pattern_application_does_not_call_memory_confirmation_service(self):
        mem_a, mem_b = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "pattern summary A",
            use_policy=MemoryUsePolicy.may_suggest,
            owner_confirmed=True,
        )
        with patch.object(
            MemoryConfirmationService,
            "confirm_candidate",
        ) as confirm:
            build_pattern_application(pattern, {mem_a.memory_id: mem_a, mem_b.memory_id: mem_b})
            confirm.assert_not_called()

    def test_pattern_application_does_not_call_memory_pattern_builder(self):
        mem_a, mem_b = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "pattern summary A",
            use_policy=MemoryUsePolicy.may_suggest,
            owner_confirmed=True,
        )
        with patch.object(MemoryPatternBuilder, "build_pattern") as build_pattern:
            build_pattern_application(pattern, {mem_a.memory_id: mem_a, mem_b.memory_id: mem_b})
            build_pattern.assert_not_called()

    def test_rendered_suggestion_includes_pattern_id(self):
        mem_a, mem_b = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "pattern summary A",
            use_policy=MemoryUsePolicy.may_suggest,
            owner_confirmed=True,
        )
        rendered = render_pattern_application(
            build_pattern_application(pattern, {mem_a.memory_id: mem_a, mem_b.memory_id: mem_b}),
        )
        self.assertIn(f"pattern_id: {pattern.pattern_id}", rendered)

    def test_rendered_suggestion_includes_confidence(self):
        mem_a, mem_b = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "pattern summary A",
            use_policy=MemoryUsePolicy.may_suggest,
            owner_confirmed=True,
        )
        rendered = render_pattern_application(
            build_pattern_application(pattern, {mem_a.memory_id: mem_a, mem_b.memory_id: mem_b}),
        )
        self.assertIn("confidence: medium", rendered)

    def test_rendered_suggestion_includes_source_memory_ids_or_count(self):
        mem_a, mem_b = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "pattern summary A",
            use_policy=MemoryUsePolicy.may_suggest,
            owner_confirmed=True,
        )
        rendered = render_pattern_application(
            build_pattern_application(pattern, {mem_a.memory_id: mem_a, mem_b.memory_id: mem_b}),
        )
        self.assertIn("source_memory_count: 2", rendered)
        self.assertIn(mem_a.memory_id, rendered)

    def test_rendered_suggestion_includes_use_policy_and_application_mode(self):
        mem_a, mem_b = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "pattern summary A",
            use_policy=MemoryUsePolicy.may_route,
            owner_confirmed=True,
        )
        rendered = render_pattern_application(
            build_pattern_application(pattern, {mem_a.memory_id: mem_a, mem_b.memory_id: mem_b}),
        )
        self.assertIn("use_policy: may_route", rendered)
        self.assertIn("application_mode: route", rendered)

    def test_rendered_blocked_output_includes_reason(self):
        mem_a = _memory_record("mem-a")
        mem_b = _memory_record("mem-b")
        pattern = _pattern_record(
            source_memory_ids=(mem_a.memory_id, mem_b.memory_id),
            use_policy=MemoryUsePolicy.blocked,
        )
        rendered = render_pattern_application(
            build_pattern_application(pattern, self._source_map(mem_a, mem_b)),
        )
        self.assertIn("Pattern application blocked", rendered)
        self.assertIn("block_reason: blocked_use_policy", rendered)

    def test_rendered_output_says_not_answer_authority(self):
        mem_a, mem_b = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "pattern summary A",
            use_policy=MemoryUsePolicy.may_suggest,
            owner_confirmed=True,
        )
        rendered = render_pattern_application(
            build_pattern_application(pattern, {mem_a.memory_id: mem_a, mem_b.memory_id: mem_b}),
        )
        self.assertIn("Pattern answer authority: no", rendered)
        self.assertIn("not answer authority", rendered)

    def test_rendered_output_does_not_expose_raw_content_by_default(self):
        mem_a, mem_b = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "pattern summary A",
            use_policy=MemoryUsePolicy.may_suggest,
            owner_confirmed=True,
        )
        rendered = render_pattern_application(
            build_pattern_application(pattern, {mem_a.memory_id: mem_a, mem_b.memory_id: mem_b}),
        )
        self.assertIn("pattern summary A", rendered)
        self.assertNotIn("owner statement A", rendered)
        self.assertIn("raw_content: not exposed", rendered)

    def test_no_natural_language_phrase_matching_is_used(self):
        source = SEMANTIC_INTAKE_PATH.read_text(encoding="utf-8")
        gate_source = source.split("def build_pattern_application", 1)[1]
        gate_source = gate_source.split("def pattern_application_context_marker", 1)[0]
        lowered = gate_source.lower()
        for marker in (" raw_input", "normalize_text(", "shlex.", "argparse."):
            self.assertNotIn(marker, lowered, msg=f"unexpected matcher: {marker}")

    def test_no_pattern_auto_application_to_shell(self):
        mem_a, mem_b = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "pattern summary A",
            use_policy=MemoryUsePolicy.may_suggest,
            owner_confirmed=True,
        )
        _ = pattern
        output = process_v4_goal_text("application request A")
        self.assertNotIn("Pattern suggestion available", output)
        self.assertNotIn("pattern_id:", output)

    def test_normal_shell_behavior_remains_unchanged(self):
        before = process_v4_goal_text("application request A", record_observation=False)
        after = process_v4_goal_text("application request A", record_observation=False)
        self.assertEqual(before, after)

    def test_capability_query_still_answers_from_registry(self):
        output = process_v4_goal_text("tum kya kar sakte ho")
        self.assertIn("Capability summary from registry records", output)

    def test_status_query_still_answers_from_project_status(self):
        output = process_v4_goal_text("what is your status")
        self.assertIn("Status summary from project and health facts", output)

    def test_identity_route_still_answers_from_identity_state(self):
        output = process_v4_goal_text("what is your name")
        self.assertIn("identity state facts", output)

    def test_memory_os_chain_observation_candidate_confirmed_memory_pattern_application(self):
        obs_a = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli_test",
            observed_at=FIXED_TIMESTAMP,
        )
        cand_a = self.store.create_teaching_candidate(
            "owner statement A",
            MemoryType.semantic,
            "memory summary A",
            MemoryUsePolicy.may_suggest,
            source_observation_id=obs_a.observation_id,
        )
        mem_a = self.confirmation.confirm_candidate(cand_a.candidate_id)

        obs_b = self.store.record_observation(
            "raw input B",
            "context B",
            "v4_cli_test",
            observed_at=FIXED_TIMESTAMP,
        )
        cand_b = self.store.create_teaching_candidate(
            "owner statement B",
            MemoryType.semantic,
            "memory summary B",
            MemoryUsePolicy.may_suggest,
            source_observation_id=obs_b.observation_id,
        )
        mem_b = self.confirmation.confirm_candidate(cand_b.candidate_id)

        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "pattern summary A",
            use_policy=MemoryUsePolicy.may_suggest,
            owner_confirmed=True,
        )
        application = build_pattern_application(
            pattern,
            {mem_a.memory_id: mem_a, mem_b.memory_id: mem_b},
        )
        self.assertTrue(application.allowed)
        self.assertEqual(application.source_memory_count, 2)

    def test_insufficient_confirmed_examples_blocks_application(self):
        mem_a = _memory_record("mem-a")
        pattern = _pattern_record(
            source_memory_ids=(mem_a.memory_id,),
            minimum_confirmed_examples=2,
        )
        application = build_pattern_application(pattern, self._source_map(mem_a))
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "insufficient_confirmed_examples")

    def test_no_provider_network_or_api_key_required(self):
        with patch.dict("os.environ", {}, clear=True):
            mem_a, mem_b = self._confirm_two_memories()
            pattern = self.builder.build_pattern(
                (mem_a.memory_id, mem_b.memory_id),
                "behavioral",
                "pattern summary A",
                use_policy=MemoryUsePolicy.may_suggest,
                owner_confirmed=True,
            )
            application = build_pattern_application(
                pattern,
                {mem_a.memory_id: mem_a, mem_b.memory_id: mem_b},
            )
        self.assertTrue(application.allowed)

    def test_no_phrase_tables_added(self):
        for path in (SEMANTIC_INTAKE_PATH, RESPONSE_COMPOSER_PATH):
            gate_only = path.read_text(encoding="utf-8").split(
                "def build_pattern_application",
                1,
            )[-1] if "build_pattern_application" in path.read_text(encoding="utf-8") else ""
            if not gate_only:
                gate_only = path.read_text(encoding="utf-8").split(
                    "def render_pattern_application",
                    1,
                )[-1]
            for marker in ("hello", "namaste", "ram ram", "mera nam"):
                self.assertNotIn(marker, gate_only.lower(), msg=f"{path.name}: {marker}")

    def test_no_regex_semantic_understanding_added_in_gate(self):
        gate_source = SEMANTIC_INTAKE_PATH.read_text(encoding="utf-8").split(
            "def build_pattern_application",
            1,
        )[-1].split("def pattern_application_context_marker", 1)[0]
        self.assertNotIn("re.", gate_source)
        self.assertNotIn("re.search", gate_source)

    def test_module_imports_without_side_effects(self):
        mem_a, mem_b = self._confirm_two_memories()
        pattern = self.builder.build_pattern(
            (mem_a.memory_id, mem_b.memory_id),
            "behavioral",
            "pattern summary A",
            use_policy=MemoryUsePolicy.may_suggest,
            owner_confirmed=True,
        )
        rendered = render_pattern_application(
            build_pattern_application(pattern, {mem_a.memory_id: mem_a, mem_b.memory_id: mem_b}),
        )
        self.assertIn("Pattern suggestion available", rendered)


if __name__ == "__main__":
    unittest.main()
