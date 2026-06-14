# JARVIS v4 - MEMORY CONFIRMATION COMMAND SURFACE TESTS (Stage 2B S2B-M3)

from __future__ import annotations

import ast
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from core.contracts.v4.memory_organization import (
    MemoryLifecycleState,
    MemoryUsePolicy,
    can_memory_answer,
    teaching_candidate_is_active_memory,
)
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.text_cli import (
    MEMORY_OS_PATH_FLAG,
    configure_pipeline_observation_store,
    execute_memory_confirm_command,
    execute_memory_reject_command,
    execute_memory_teach_command,
    get_pipeline_memory_confirmation_service,
    get_pipeline_observation_store,
    is_memory_confirm_command,
    is_memory_reject_command,
    parse_memory_confirm_command,
    parse_memory_reject_command,
    process_v4_goal_text,
    reset_pipeline_observation_store,
    v4_cli_main,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TEXT_CLI_PATH = REPO_ROOT / "core" / "services" / "v4" / "text_cli.py"

CONFIRM_NOTE = 'memory confirm --candidate {candidate_id} --note "confirmation note A"'
REJECT_REASON = 'memory reject --candidate {candidate_id} --reason "rejection reason A"'


def _command_a(path: Path) -> str:
    return (
        f"memory teach {MEMORY_OS_PATH_FLAG} {path} --type semantic "
        '--summary "memory summary A" --statement "owner statement A"'
    )


def _command_b(path: Path) -> str:
    return (
        f"memory teach {MEMORY_OS_PATH_FLAG} {path} --type preference "
        '--summary "memory summary B" --statement "owner statement B" --policy may_suggest'
    )


class MemoryConfirmationSurfaceTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()
        self._temp_dir = tempfile.TemporaryDirectory()
        self.memory_path = Path(self._temp_dir.name) / "memory_os_confirmation.jsonl"
        self.store = MemoryObservationStore()
        self.service = MemoryConfirmationService(observation_store=self.store)

    def tearDown(self) -> None:
        reset_pipeline_observation_store()
        self._temp_dir.cleanup()

    def _teach(self, command: str | None = None) -> str:
        teach_command = command or _command_a(self.memory_path)
        execute_memory_teach_command(
            teach_command,
            observation_store=self.store,
            memory_os_path=self.memory_path,
            input_channel="v4_cli_test",
        )
        candidates = self.store.list_candidates()
        self.assertEqual(len(candidates), 1)
        return candidates[0].candidate_id

    def _confirm(self, candidate_id: str, *, note: str = "confirmation note A") -> str:
        command = f'memory confirm --candidate {candidate_id} --note "{note}"'
        return execute_memory_confirm_command(
            command,
            observation_store=self.store,
            confirmation_service=self.service,
            input_channel="v4_cli_test",
        )

    def _reject(self, candidate_id: str, *, reason: str = "rejection reason A") -> str:
        command = f'memory reject --candidate {candidate_id} --reason "{reason}"'
        return execute_memory_reject_command(
            command,
            observation_store=self.store,
            confirmation_service=self.service,
            input_channel="v4_cli_test",
        )

    def test_memory_teach_command_creates_pending_candidate(self):
        candidate_id = self._teach()
        candidate = self.store.get_candidate(candidate_id)
        assert candidate is not None
        self.assertEqual(candidate.status, "pending")

    def test_memory_confirm_command_confirms_candidate_in_same_session_store(self):
        candidate_id = self._teach()
        output = self._confirm(candidate_id)
        self.assertIn("Memory confirmed.", output)
        self.assertEqual(len(self.service.list_memories()), 1)

    def test_confirmed_command_output_includes_memory_id(self):
        candidate_id = self._teach()
        output = self._confirm(candidate_id)
        memory = self.service.list_memories()[0]
        self.assertIn(f"memory_id: {memory.memory_id}", output)

    def test_confirmed_command_output_includes_candidate_id(self):
        candidate_id = self._teach()
        output = self._confirm(candidate_id)
        self.assertIn(f"candidate_id: {candidate_id}", output)

    def test_confirmed_command_output_says_application_deferred_to_s2b_m4(self):
        candidate_id = self._teach()
        output = self._confirm(candidate_id)
        self.assertIn("Shell answer application: not wired until S2B-M4", output)

    def test_confirmed_memory_record_is_retrievable_from_service(self):
        candidate_id = self._teach()
        self._confirm(candidate_id)
        memory = self.service.list_memories()[0]
        retrieved = self.service.get_memory(memory.memory_id)
        self.assertIsNotNone(retrieved)

    def test_confirmed_memory_record_has_lifecycle_state_confirmed(self):
        candidate_id = self._teach()
        self._confirm(candidate_id)
        memory = self.service.list_memories()[0]
        self.assertEqual(memory.lifecycle_state, MemoryLifecycleState.confirmed)

    def test_confirmed_memory_record_has_owner_confirmation_status_confirmed(self):
        candidate_id = self._teach()
        self._confirm(candidate_id)
        memory = self.service.list_memories()[0]
        self.assertEqual(memory.owner_confirmation_status, "confirmed")

    def test_confirmed_memory_record_links_candidate_and_observation(self):
        candidate_id = self._teach()
        candidate = self.store.get_candidate(candidate_id)
        assert candidate is not None
        self._confirm(candidate_id)
        memory = self.service.list_memories()[0]
        self.assertIn(candidate_id, memory.linked_memory_ids)
        if candidate.source_observation_id:
            self.assertIn(candidate.source_observation_id, memory.linked_memory_ids)

    def test_confirmed_memory_does_not_answer_for_needs_confirmation_or_may_suggest(self):
        candidate_id = self._teach(_command_a(self.memory_path))
        self._confirm(candidate_id)
        memory = self.service.list_memories()[0]
        self.assertEqual(memory.use_policy, MemoryUsePolicy.needs_confirmation)
        self.assertFalse(can_memory_answer(memory))
        self.assertFalse(self.service.can_answer(memory.memory_id))

        self.store = MemoryObservationStore()
        self.service = MemoryConfirmationService(observation_store=self.store)
        candidate_id_b = self._teach(_command_b(self.memory_path))
        self._confirm(candidate_id_b)
        memory_b = self.service.list_memories()[0]
        self.assertEqual(memory_b.use_policy, MemoryUsePolicy.may_suggest)
        self.assertFalse(can_memory_answer(memory_b))
        self.assertFalse(self.service.can_answer(memory_b.memory_id))

    def test_memory_reject_command_rejects_candidate(self):
        candidate_id = self._teach()
        output = self._reject(candidate_id)
        self.assertIn("Candidate rejected.", output)
        candidate = self.store.get_candidate(candidate_id)
        assert candidate is not None
        self.assertEqual(candidate.status, "rejected")

    def test_rejected_candidate_creates_no_memory_record(self):
        candidate_id = self._teach()
        self._reject(candidate_id)
        self.assertEqual(len(self.service.list_memories()), 0)

    def test_reject_output_says_memory_created_no(self):
        candidate_id = self._teach()
        output = self._reject(candidate_id)
        self.assertIn("memory created: no", output)

    def test_confirm_missing_candidate_returns_safe_error(self):
        output = execute_memory_confirm_command(
            "memory confirm --candidate missing-candidate-id",
            observation_store=self.store,
            confirmation_service=self.service,
        )
        self.assertIn("Memory confirm command error.", output)
        self.assertIn("candidate_not_found", output)

    def test_reject_missing_candidate_returns_safe_error(self):
        output = execute_memory_reject_command(
            "memory reject --candidate missing-candidate-id",
            observation_store=self.store,
            confirmation_service=self.service,
        )
        self.assertIn("Memory reject command error.", output)
        self.assertIn("candidate_not_found", output)

    def test_confirm_rejected_candidate_is_blocked(self):
        candidate_id = self._teach()
        self._reject(candidate_id)
        output = self._confirm(candidate_id)
        self.assertIn("Memory confirm command error.", output)
        self.assertIn("rejected_candidate_cannot_confirm", output)

    def test_confirm_needs_clarification_candidate_is_blocked(self):
        candidate_id = self._teach()
        self.store.mark_candidate_status(candidate_id, "needs_clarification")
        output = self._confirm(candidate_id)
        self.assertIn("Memory confirm command error.", output)
        self.assertIn("needs_clarification_candidate_cannot_confirm", output)

    def test_non_command_yes_remember_this_does_not_confirm(self):
        from core.services.v4.text_cli import configure_pipeline_memory_confirmation_service

        store = configure_pipeline_observation_store(MemoryObservationStore())
        service = MemoryConfirmationService(observation_store=store)
        configure_pipeline_memory_confirmation_service(service, observation_store=store)
        process_v4_goal_text("yes remember this")
        self.assertEqual(len(service.list_memories()), 0)

    def test_non_command_confirm_this_does_not_confirm(self):
        from core.services.v4.text_cli import configure_pipeline_memory_confirmation_service

        store = configure_pipeline_observation_store(MemoryObservationStore())
        service = MemoryConfirmationService(observation_store=store)
        configure_pipeline_memory_confirmation_service(service, observation_store=store)
        execute_memory_teach_command(
            _command_a(self.memory_path),
            observation_store=store,
            memory_os_path=self.memory_path,
            input_channel="v4_cli_test",
        )
        self.assertEqual(len(store.list_candidates()), 1)
        process_v4_goal_text("confirm this")
        self.assertEqual(len(service.list_memories()), 0)

    def test_non_command_remember_does_not_create_candidate_or_confirm(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        service = MemoryConfirmationService(observation_store=store)
        from core.services.v4.text_cli import configure_pipeline_memory_confirmation_service

        configure_pipeline_memory_confirmation_service(service, observation_store=store)
        process_v4_goal_text("remember you are a artificial inteligent model")
        self.assertEqual(len(store.list_candidates()), 0)
        self.assertEqual(len(service.list_memories()), 0)

    def test_confirmed_memory_does_not_change_unrelated_shell_query(self):
        candidate_id = self._teach()
        self._confirm(candidate_id)
        before = process_v4_goal_text(
            "owner statement A",
            observation_store=self.store,
            record_observation=False,
        )
        after = process_v4_goal_text(
            "owner statement A",
            observation_store=MemoryObservationStore(),
            record_observation=False,
        )
        self.assertEqual(before, after)

    def test_capability_query_still_answers_from_registry(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("tum kya kar sakte ho")
        self.assertIn("Capability summary from registry records", output)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_status_query_still_answers_from_project_status(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("what is your status")
        self.assertIn("Status summary from project and health facts", output)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_identity_query_still_answers_from_identity_state(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("what is your name")
        self.assertIn("identity state facts", output)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_no_hidden_persistence_without_explicit_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            candidate_id = self._teach()
            self._confirm(candidate_id)
            self.assertEqual(list(tmp_path.iterdir()), [])

    def test_no_memory_pattern_builder_usage(self):
        with patch("core.services.v4.memory_pattern_builder.MemoryPatternBuilder") as builder_cls:
            candidate_id = self._teach()
            self._confirm(candidate_id)
            builder_cls.assert_not_called()

    def test_no_pattern_record_created(self):
        candidate_id = self._teach()
        self._confirm(candidate_id)
        self.assertEqual(len(self.store.list_observations()), 1)
        self.assertEqual(len(self.store.list_candidates()), 1)

    def test_no_provider_network_or_api_key_required(self):
        with patch.dict("os.environ", {}, clear=True):
            reset_pipeline_observation_store()
            store = MemoryObservationStore()
            service = MemoryConfirmationService(observation_store=store)
            execute_memory_teach_command(
                _command_a(self.memory_path),
                observation_store=store,
                memory_os_path=self.memory_path,
                input_channel="v4_cli_test",
            )
            candidate_id = store.list_candidates()[0].candidate_id
            output = execute_memory_confirm_command(
                CONFIRM_NOTE.format(candidate_id=candidate_id),
                observation_store=store,
                confirmation_service=service,
            )
        self.assertIn("Memory confirmed.", output)

    def test_no_phrase_tables_added(self):
        joined = TEXT_CLI_PATH.read_text(encoding="utf-8").lower()
        for marker in ("hello", "namaste", "ram ram", "mera nam", "remember my name"):
            self.assertNotIn(marker, joined, msg=f"unexpected marker: {marker}")

    def test_no_regex_nl_understanding_added(self):
        tree = ast.parse(TEXT_CLI_PATH.read_text(encoding="utf-8"))
        regex_imports = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Import) and any(alias.name == "re" for alias in node.names)
        ]
        self.assertEqual(regex_imports, [])

    def test_no_owner_facing_natural_language_templates_added(self):
        output = self._confirm(self._teach())
        self.assertNotIn("I will remember", output)
        self.assertNotIn("Got it", output)

    def test_same_session_injected_store_boundary_is_testable(self):
        session_store = configure_pipeline_observation_store(MemoryObservationStore())
        teach_output = process_v4_goal_text(
            _command_a(self.memory_path),
            observation_store=session_store,
        )
        self.assertIn("Teaching candidate created.", teach_output)
        candidate_id = session_store.list_candidates()[0].candidate_id
        confirm_output = process_v4_goal_text(
            CONFIRM_NOTE.format(candidate_id=candidate_id),
            observation_store=session_store,
        )
        self.assertIn("Memory confirmed.", confirm_output)
        service = get_pipeline_memory_confirmation_service()
        self.assertIsNotNone(service)
        assert service is not None
        self.assertEqual(len(service.list_memories()), 1)

    def test_separate_store_cannot_confirm_without_shared_session(self):
        candidate_id = self._teach()
        other_store = MemoryObservationStore()
        other_service = MemoryConfirmationService(observation_store=other_store)
        output = execute_memory_confirm_command(
            CONFIRM_NOTE.format(candidate_id=candidate_id),
            observation_store=other_store,
            confirmation_service=other_service,
        )
        self.assertIn("candidate_not_found", output)

    def test_observation_candidate_confirmed_memory_chain_preserved(self):
        candidate_id = self._teach()
        candidate = self.store.get_candidate(candidate_id)
        assert candidate is not None
        observation_id = candidate.source_observation_id
        self._confirm(candidate_id)
        memory = self.service.list_memories()[0]
        self.assertIn(candidate_id, memory.linked_memory_ids)
        if observation_id:
            self.assertIn(observation_id, memory.linked_memory_ids)
            self.assertIsNotNone(self.store.get_observation(observation_id))

    def test_command_parser_rejects_malformed_confirm_command(self):
        parsed = parse_memory_confirm_command("memory confirm")
        assert parsed is not None
        self.assertIsNotNone(parsed.error)
        self.assertIn("missing_required_flag:--candidate", parsed.error or "")

    def test_command_parser_rejects_malformed_reject_command(self):
        parsed = parse_memory_reject_command("memory reject")
        assert parsed is not None
        self.assertIsNotNone(parsed.error)
        self.assertIn("missing_required_flag:--candidate", parsed.error or "")

    def test_confirm_command_requires_exact_prefix(self):
        self.assertIsNone(parse_memory_confirm_command("confirm this"))
        self.assertTrue(is_memory_confirm_command("memory confirm --candidate abc"))

    def test_reject_command_requires_exact_prefix(self):
        self.assertIsNone(parse_memory_reject_command("reject this"))
        self.assertTrue(is_memory_reject_command("memory reject --candidate abc"))

    def test_same_session_shell_reject_flow(self):
        session_store = configure_pipeline_observation_store(MemoryObservationStore())
        process_v4_goal_text(
            _command_b(self.memory_path),
            observation_store=session_store,
        )
        candidate_id = session_store.list_candidates()[0].candidate_id
        output = process_v4_goal_text(
            REJECT_REASON.format(candidate_id=candidate_id),
            observation_store=session_store,
        )
        self.assertIn("Candidate rejected.", output)
        candidate = session_store.get_candidate(candidate_id)
        assert candidate is not None
        self.assertEqual(candidate.status, "rejected")
        self.assertFalse(teaching_candidate_is_active_memory(candidate))

    def test_one_shot_cli_supports_memory_confirm_in_same_process(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code_teach = v4_cli_main([_command_a(self.memory_path)])
        store = get_pipeline_observation_store()
        self.assertIsNotNone(store)
        assert store is not None
        candidates = store.list_candidates()
        self.assertEqual(len(candidates), 1)
        candidate_id = candidates[0].candidate_id
        with redirect_stdout(stdout):
            code_confirm = v4_cli_main(
                [
                    "memory",
                    "confirm",
                    "--candidate",
                    candidate_id,
                    "--note",
                    "confirmation note A",
                ],
            )
        self.assertEqual(code_teach, 0)
        self.assertEqual(code_confirm, 0)
        combined = stdout.getvalue()
        self.assertIn("Teaching candidate created.", combined)
        self.assertIn("Memory confirmed.", combined)
        service = get_pipeline_memory_confirmation_service()
        self.assertIsNotNone(service)
        assert service is not None
        self.assertEqual(len(service.list_memories()), 1)


if __name__ == "__main__":
    unittest.main()
