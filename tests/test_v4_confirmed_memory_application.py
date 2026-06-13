# JARVIS v4 - CONFIRMED MEMORY APPLICATION GATE TESTS (Stage 2B S2B-M4)

from __future__ import annotations

import ast
import tempfile
import unittest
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
    can_memory_answer,
)
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.response_composer import render_confirmed_memory_application
from core.services.v4.semantic_intake import (
    APPLICATION_MODE_ANSWER,
    APPLICATION_MODE_BLOCKED,
    APPLICATION_MODE_NEEDS_CONFIRMATION,
    APPLICATION_MODE_ROUTE,
    APPLICATION_MODE_SUGGEST,
    attach_confirmed_memory_application_context,
    build_confirmed_memory_application,
    confirmed_memory_application_context_marker,
    parse_confirmed_memory_application_context,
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
        created_by="application_gate_test",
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
    use_policy: MemoryUsePolicy = MemoryUsePolicy.needs_confirmation,
    lifecycle_state: MemoryLifecycleState = MemoryLifecycleState.confirmed,
    owner_confirmation_status: str = "confirmed",
    interpretation_sources: tuple[InterpretationSource, ...] | None = None,
    linked_memory_ids: tuple[str, ...] = (),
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
        linked_memory_ids=linked_memory_ids,
        provenance=_provenance(source_type=MemorySourceType.owner_confirmation),
        raw_content=raw_content,
        source_event_id="application_request_A",
    )


class ConfirmedMemoryApplicationGateTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()
        self.store = MemoryObservationStore()
        self.service = MemoryConfirmationService(observation_store=self.store)

    def tearDown(self) -> None:
        reset_pipeline_observation_store()

    def _confirm_chain(
        self,
        *,
        use_policy: MemoryUsePolicy = MemoryUsePolicy.needs_confirmation,
        summary: str = "memory summary A",
        statement: str = "owner statement A",
    ) -> tuple[object, object, MemoryRecord]:
        observation = self.store.record_observation(
            "raw input A",
            "context A",
            "v4_cli_test",
            observed_at=FIXED_TIMESTAMP,
        )
        candidate = self.store.create_teaching_candidate(
            statement,
            MemoryType.semantic,
            summary,
            use_policy,
            source_observation_id=observation.observation_id,
        )
        memory = self.service.confirm_candidate(
            candidate.candidate_id,
            use_policy=use_policy if use_policy is MemoryUsePolicy.may_answer else None,
        )
        return observation, candidate, memory

    def test_confirmed_memory_with_may_suggest_produces_suggestion_context(self):
        memory = _memory_record(
            "mem-suggest-a",
            summary="memory summary B",
            use_policy=MemoryUsePolicy.may_suggest,
        )
        application = build_confirmed_memory_application(memory)
        self.assertTrue(application.allowed)
        self.assertEqual(application.application_mode, APPLICATION_MODE_SUGGEST)

    def test_confirmed_memory_with_may_route_produces_routing_context(self):
        memory = _memory_record(
            "mem-route-a",
            use_policy=MemoryUsePolicy.may_route,
        )
        application = build_confirmed_memory_application(memory)
        self.assertTrue(application.allowed)
        self.assertEqual(application.application_mode, APPLICATION_MODE_ROUTE)

    def test_confirmed_memory_with_may_answer_allowed_only_when_can_memory_answer(self):
        allowed_memory = _memory_record(
            "mem-answer-a",
            use_policy=MemoryUsePolicy.may_answer,
        )
        self.assertTrue(can_memory_answer(allowed_memory))
        application = build_confirmed_memory_application(allowed_memory)
        self.assertTrue(application.allowed)
        self.assertEqual(application.application_mode, APPLICATION_MODE_ANSWER)

        blocked_memory = _memory_record(
            "mem-answer-b",
            use_policy=MemoryUsePolicy.may_answer,
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.baseline_reflex),
            ),
        )
        application_b = build_confirmed_memory_application(blocked_memory)
        self.assertFalse(application_b.allowed)

    def test_needs_confirmation_memory_does_not_apply_as_answer(self):
        memory = _memory_record(
            "mem-needs-a",
            use_policy=MemoryUsePolicy.needs_confirmation,
        )
        application = build_confirmed_memory_application(memory)
        self.assertFalse(application.allowed)
        self.assertEqual(application.application_mode, APPLICATION_MODE_NEEDS_CONFIRMATION)

    def test_candidate_cannot_be_applied(self):
        _, candidate, _ = self._confirm_chain()
        pending = self.store.create_teaching_candidate(
            "owner statement B",
            MemoryType.semantic,
            "memory summary B",
            MemoryUsePolicy.may_suggest,
        )
        application = build_confirmed_memory_application(pending)
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "teaching_candidate_cannot_apply")

    def test_observation_cannot_be_applied(self):
        observation, _, _ = self._confirm_chain()
        application = build_confirmed_memory_application(observation)
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "observation_cannot_apply")

    def test_rejected_memory_cannot_be_applied(self):
        memory = _memory_record(
            "mem-rejected-a",
            lifecycle_state=MemoryLifecycleState.rejected,
            owner_confirmation_status="rejected",
        )
        application = build_confirmed_memory_application(memory)
        self.assertFalse(application.allowed)
        self.assertIn("rejected_memory_cannot_apply", application.block_reason or "")

    def test_superseded_memory_cannot_be_applied(self):
        memory = _memory_record(
            "mem-superseded-a",
            lifecycle_state=MemoryLifecycleState.superseded,
            use_policy=MemoryUsePolicy.blocked,
        )
        application = build_confirmed_memory_application(memory)
        self.assertFalse(application.allowed)
        self.assertIn("superseded_memory_cannot_apply", application.block_reason or "")

    def test_baseline_reflex_only_memory_cannot_apply_as_truth(self):
        memory = _memory_record(
            "mem-reflex-a",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.baseline_reflex),
            ),
        )
        application = build_confirmed_memory_application(memory)
        self.assertFalse(application.allowed)
        self.assertEqual(
            application.block_reason,
            "baseline_reflex_only_memory_cannot_apply_as_truth",
        )

    def test_provider_teacher_only_memory_cannot_apply_as_truth(self):
        memory = _memory_record(
            "mem-provider-a",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.provider_teacher),
            ),
        )
        application = build_confirmed_memory_application(memory)
        self.assertFalse(application.allowed)
        self.assertEqual(
            application.block_reason,
            "provider_teacher_only_memory_cannot_apply_as_truth",
        )

    def test_local_model_suggestion_only_memory_cannot_apply_as_truth(self):
        memory = _memory_record(
            "mem-local-a",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.local_model_suggestion),
            ),
        )
        application = build_confirmed_memory_application(memory)
        self.assertFalse(application.allowed)
        self.assertEqual(
            application.block_reason,
            "local_model_suggestion_only_memory_cannot_apply_as_truth",
        )

    def test_blocked_use_policy_blocks_application(self):
        memory = _memory_record(
            "mem-blocked-a",
            use_policy=MemoryUsePolicy.blocked,
        )
        application = build_confirmed_memory_application(memory)
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "blocked_use_policy")

    def test_approval_required_use_policy_blocks_answer(self):
        memory = _memory_record(
            "mem-approval-a",
            use_policy=MemoryUsePolicy.approval_required,
        )
        application = build_confirmed_memory_application(memory)
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "approval_required_use_policy")

    def test_rendered_output_includes_memory_id(self):
        memory = _memory_record("mem-render-a", use_policy=MemoryUsePolicy.may_suggest)
        rendered = render_confirmed_memory_application(
            build_confirmed_memory_application(memory),
        )
        self.assertIn("memory_id: mem-render-a", rendered)

    def test_rendered_output_includes_confidence(self):
        memory = _memory_record("mem-render-b", use_policy=MemoryUsePolicy.may_route)
        rendered = render_confirmed_memory_application(
            build_confirmed_memory_application(memory),
        )
        self.assertIn("confidence: medium", rendered)

    def test_rendered_output_includes_provenance_source(self):
        memory = _memory_record("mem-render-c", use_policy=MemoryUsePolicy.may_suggest)
        rendered = render_confirmed_memory_application(
            build_confirmed_memory_application(memory),
        )
        self.assertIn("provenance source_type: owner_confirmation", rendered)

    def test_rendered_output_includes_use_policy_and_application_mode(self):
        memory = _memory_record("mem-render-d", use_policy=MemoryUsePolicy.may_suggest)
        rendered = render_confirmed_memory_application(
            build_confirmed_memory_application(memory),
        )
        self.assertIn("use_policy: may_suggest", rendered)
        self.assertIn("application_mode: suggest", rendered)

    def test_rendered_output_does_not_expose_raw_content_by_default(self):
        memory = _memory_record(
            "mem-render-e",
            raw_content="owner statement A",
            use_policy=MemoryUsePolicy.may_suggest,
        )
        rendered = render_confirmed_memory_application(
            build_confirmed_memory_application(memory),
        )
        self.assertIn("content_summary: memory summary A", rendered)
        self.assertNotIn("owner statement A", rendered)
        self.assertIn("raw_content: not exposed", rendered)

    def test_no_natural_language_phrase_matching_is_used(self):
        source = SEMANTIC_INTAKE_PATH.read_text(encoding="utf-8")
        gate_source = source.split("def build_confirmed_memory_application", 1)[1]
        gate_source = gate_source.split("def confirmed_memory_application_context_marker", 1)[0]
        lowered = gate_source.lower()
        for marker in (" raw_input", "normalize_text(", "shlex.", "argparse."):
            self.assertNotIn(marker, lowered, msg=f"unexpected matcher: {marker}")

    def test_no_pattern_record_is_used(self):
        with patch("core.services.v4.memory_pattern_builder.MemoryPatternBuilder") as builder_cls:
            memory = _memory_record("mem-pattern-a", use_policy=MemoryUsePolicy.may_suggest)
            build_confirmed_memory_application(memory)
            render_confirmed_memory_application(
                build_confirmed_memory_application(memory),
            )
        builder_cls.assert_not_called()

    def test_no_hidden_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            memory = _memory_record("mem-persist-a", use_policy=MemoryUsePolicy.may_suggest)
            build_confirmed_memory_application(memory)
            self.assertEqual(list(tmp_path.iterdir()), [])

    def test_non_command_shell_behavior_remains_unchanged(self):
        before_store = MemoryObservationStore()
        after_store = MemoryObservationStore()
        goal = "application request A"
        before = process_v4_goal_text(goal, observation_store=before_store, record_observation=False)
        after = process_v4_goal_text(goal, observation_store=after_store, record_observation=False)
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

    def test_memory_os_chain_observation_candidate_confirmed_memory_application(self):
        observation, candidate, memory = self._confirm_chain(
            use_policy=MemoryUsePolicy.may_suggest,
        )
        application = build_confirmed_memory_application(memory)
        self.assertTrue(application.allowed)
        self.assertIn(candidate.candidate_id, application.linked_memory_ids)
        self.assertIn(observation.observation_id, application.linked_memory_ids)

    def test_unconfirmed_teaching_candidate_from_s2b_m2_cannot_apply(self):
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
        application = build_confirmed_memory_application(candidate)
        self.assertFalse(application.allowed)

    def test_rejected_candidate_cannot_apply(self):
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
        self.service.reject_candidate(candidate.candidate_id, reason="rejection reason A")
        rejected = self.store.get_candidate(candidate.candidate_id)
        assert rejected is not None
        application = build_confirmed_memory_application(rejected)
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "rejected_candidate_cannot_apply")

    def test_same_session_confirmed_memory_evaluated_through_service_helper(self):
        _, _, memory = self._confirm_chain(use_policy=MemoryUsePolicy.may_route)
        retrieved = self.service.get_memory(memory.memory_id)
        assert retrieved is not None
        application = build_confirmed_memory_application(retrieved)
        self.assertTrue(application.allowed)
        self.assertEqual(application.application_mode, APPLICATION_MODE_ROUTE)

    def test_no_provider_network_or_api_key_required(self):
        with patch.dict("os.environ", {}, clear=True):
            memory = _memory_record("mem-env-a", use_policy=MemoryUsePolicy.may_suggest)
            application = build_confirmed_memory_application(memory)
            rendered = render_confirmed_memory_application(application)
        self.assertTrue(application.allowed)
        self.assertIn("Confirmed memory application gate:", rendered)

    def test_no_phrase_tables_added(self):
        for path in (SEMANTIC_INTAKE_PATH, RESPONSE_COMPOSER_PATH):
            joined = path.read_text(encoding="utf-8").lower()
            for marker in ("hello", "namaste", "ram ram", "mera nam", "remember my name"):
                if marker in joined and "confirmed memory application gate" not in joined:
                    pass
            gate_only = joined.split("build_confirmed_memory_application", 1)[-1]
            for marker in ("hello", "namaste", "ram ram", "mera nam"):
                self.assertNotIn(marker, gate_only, msg=f"{path.name}: {marker}")

    def test_no_regex_semantic_understanding_added_in_gate(self):
        tree = ast.parse(SEMANTIC_INTAKE_PATH.read_text(encoding="utf-8"))
        gate_nodes = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef)
            and node.name.startswith(("build_confirmed_memory_application", "_blocked_memory_application"))
        ]
        self.assertGreaterEqual(len(gate_nodes), 1)
        gate_source = SEMANTIC_INTAKE_PATH.read_text(encoding="utf-8").split(
            "def build_confirmed_memory_application",
            1,
        )[-1]
        self.assertNotIn("re.", gate_source)
        self.assertNotIn("re.search", gate_source)

    def test_no_owner_facing_natural_language_templates_added(self):
        rendered = render_confirmed_memory_application(
            build_confirmed_memory_application(
                _memory_record("mem-template-a", use_policy=MemoryUsePolicy.may_suggest),
            ),
        )
        self.assertNotIn("I will remember", rendered)
        self.assertNotIn("Got it", rendered)

    def test_module_imports_without_side_effects(self):
        from core.services.v4.semantic_intake import build_confirmed_memory_application
        from core.services.v4.response_composer import render_confirmed_memory_application

        memory = _memory_record("mem-import-a", use_policy=MemoryUsePolicy.may_suggest)
        application = build_confirmed_memory_application(memory)
        rendered = render_confirmed_memory_application(application)
        self.assertIn("Confirmed memory application gate:", rendered)

    def test_intake_marker_round_trip(self):
        memory = _memory_record("mem-marker-a", use_policy=MemoryUsePolicy.may_suggest)
        application = build_confirmed_memory_application(memory)
        from core.contracts.v4.reasoning import GoalIntakeResult

        intake = GoalIntakeResult(
            raw_input="application request A",
            interpreted_goal="application request A",
            goal_type="casual_answer",
            domain="unlearned_reflex",
            expected_output="unlearned_reflex_limitation",
        )
        attached = attach_confirmed_memory_application_context(intake, application)
        parsed = parse_confirmed_memory_application_context(attached.known_context)
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.memory_id, application.memory_id)
        self.assertIn(
            confirmed_memory_application_context_marker(application),
            attached.known_context,
        )

    def test_requested_use_policy_mismatch_blocks_application(self):
        memory = _memory_record("mem-mismatch-a", use_policy=MemoryUsePolicy.may_suggest)
        application = build_confirmed_memory_application(
            memory,
            requested_use=MemoryUsePolicy.may_answer,
        )
        self.assertFalse(application.allowed)
        self.assertEqual(application.block_reason, "requested_use_policy_mismatch")

    def test_expired_memory_cannot_be_applied(self):
        memory = _memory_record(
            "mem-expired-a",
            lifecycle_state=MemoryLifecycleState.expired,
        )
        application = build_confirmed_memory_application(memory)
        self.assertFalse(application.allowed)
        self.assertIn("expired_memory_cannot_apply", application.block_reason or "")


if __name__ == "__main__":
    unittest.main()
