# JARVIS v4 - TEACHING CANDIDATE COMMAND SURFACE TESTS (Stage 2B S2B-M2)

from __future__ import annotations

import ast
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from core.contracts.v4.memory_organization import (
    MemoryType,
    MemoryUsePolicy,
    observation_can_answer,
    teaching_candidate_is_active_memory,
    validate_teaching_candidate,
)
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.text_cli import (
    MEMORY_OS_PATH_FLAG,
    configure_pipeline_observation_store,
    execute_memory_teach_command,
    get_pipeline_observation_store,
    is_memory_teach_command,
    parse_memory_teach_command,
    process_v4_goal_text,
    reset_pipeline_observation_store,
    v4_cli_main,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TEXT_CLI_PATH = REPO_ROOT / "core" / "services" / "v4" / "text_cli.py"

COMMAND_A_NO_PATH = (
    'memory teach --type semantic --summary "memory summary A" '
    '--statement "owner statement A"'
)


class TeachingCandidateSurfaceTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()
        self._temp_dir = tempfile.TemporaryDirectory()
        self.memory_path = Path(self._temp_dir.name) / "memory_os.jsonl"
        self.store = MemoryObservationStore()

    def tearDown(self) -> None:
        reset_pipeline_observation_store()
        self._temp_dir.cleanup()

    def _command_a(self) -> str:
        return (
            f'memory teach {MEMORY_OS_PATH_FLAG} "{self.memory_path}" '
            '--type semantic --summary "memory summary A" '
            '--statement "owner statement A"'
        )

    def _command_b(self) -> str:
        return (
            f'memory teach {MEMORY_OS_PATH_FLAG} "{self.memory_path}" '
            '--type preference --summary "memory summary B" '
            '--statement "owner statement B" --policy may_suggest'
        )

    def _teach_argv(self) -> list[str]:
        return [
            "memory",
            "teach",
            MEMORY_OS_PATH_FLAG,
            str(self.memory_path),
            "--type",
            "semantic",
            "--summary",
            "memory summary A",
            "--statement",
            "owner statement A",
        ]

    def _execute(self, command: str | None = None, *, input_channel: str = "v4_cli_test") -> str:
        if command is None:
            return execute_memory_teach_command(
                " ".join(self._teach_argv()),
                observation_store=self.store,
                input_channel=input_channel,
                teach_argv=self._teach_argv(),
            )
        return execute_memory_teach_command(
            command,
            observation_store=self.store,
            input_channel=input_channel,
        )

    def test_strict_memory_teach_command_creates_teaching_candidate(self):
        self._execute(self._command_a())
        self.assertEqual(len(self.store.list_candidates()), 1)

    def test_candidate_has_status_pending(self):
        self._execute(self._command_a())
        candidate = self.store.list_candidates()[0]
        self.assertEqual(candidate.status, "pending")

    def test_candidate_is_not_active_memory(self):
        self._execute(self._command_a())
        candidate = self.store.list_candidates()[0]
        self.assertFalse(teaching_candidate_is_active_memory(candidate))
        self.assertFalse(self.store.candidate_is_active_memory(candidate.candidate_id))

    def test_candidate_cannot_answer(self):
        self._execute(self._command_a())
        candidate = self.store.list_candidates()[0]
        self.assertNotEqual(candidate.proposed_use_policy, MemoryUsePolicy.may_answer)

    def test_candidate_stores_owner_statement(self):
        self._execute(self._command_a())
        candidate = self.store.list_candidates()[0]
        self.assertEqual(candidate.owner_statement, "owner statement A")

    def test_candidate_stores_proposed_content_summary(self):
        self._execute(self._command_a())
        candidate = self.store.list_candidates()[0]
        self.assertEqual(candidate.proposed_content_summary, "memory summary A")

    def test_candidate_stores_proposed_memory_type(self):
        self._execute(self._command_a())
        candidate = self.store.list_candidates()[0]
        self.assertEqual(candidate.proposed_memory_type, MemoryType.semantic)

    def test_candidate_default_proposed_use_policy_is_needs_confirmation(self):
        self._execute(self._command_a())
        candidate = self.store.list_candidates()[0]
        self.assertEqual(candidate.proposed_use_policy, MemoryUsePolicy.needs_confirmation)

    def test_candidate_links_to_observation_from_same_command_run(self):
        self._execute(self._command_a())
        candidate = self.store.list_candidates()[0]
        self.assertIsNotNone(candidate.source_observation_id)
        observation = self.store.get_observation(candidate.source_observation_id)
        self.assertIsNotNone(observation)
        assert observation is not None
        self.assertIn(candidate.candidate_id, observation.candidate_memory_ids)

    def test_observation_is_created_before_candidate(self):
        observation_count_before = len(self.store.list_observations())
        candidate_count_before = len(self.store.list_candidates())
        self._execute(self._command_a())
        self.assertEqual(observation_count_before + 1, len(self.store.list_observations()))
        self.assertEqual(candidate_count_before + 1, len(self.store.list_candidates()))

    def test_observation_cannot_answer(self):
        self._execute(self._command_a())
        observation = self.store.list_observations()[0]
        self.assertFalse(observation_can_answer(observation))

    def test_command_output_includes_candidate_id(self):
        output = self._execute(self._command_a())
        candidate = self.store.list_candidates()[0]
        self.assertIn("candidate_id:", output)
        self.assertIn(candidate.candidate_id, output)

    def test_command_output_includes_pending_status(self):
        output = self._execute(self._command_a())
        self.assertIn("status: pending", output)

    def test_command_output_says_confirmation_required(self):
        output = self._execute(self._command_a())
        self.assertIn("Confirmation required: yes (S2B-M3)", output)

    def test_command_output_says_not_active_memory(self):
        output = self._execute(self._command_a())
        self.assertIn("Active memory: no", output)

    def test_invalid_memory_type_is_rejected_safely(self):
        output = self._execute(
            'memory teach --type not_a_real_type --summary "x" --statement "y"',
        )
        self.assertIn("Memory teach command error.", output)
        self.assertIn("invalid_memory_type", output)
        self.assertEqual(len(self.store.list_candidates()), 0)

    def test_missing_summary_is_rejected_safely(self):
        output = self._execute('memory teach --type semantic --statement "owner statement A"')
        self.assertIn("Memory teach command error.", output)
        self.assertIn("missing_required_flag:--summary", output)
        self.assertEqual(len(self.store.list_candidates()), 0)

    def test_missing_statement_is_rejected_safely(self):
        output = self._execute('memory teach --type semantic --summary "memory summary A"')
        self.assertIn("Memory teach command error.", output)
        self.assertIn("missing_required_flag:--statement", output)
        self.assertEqual(len(self.store.list_candidates()), 0)

    def test_may_answer_policy_is_rejected(self):
        output = self._execute(
            'memory teach --type semantic --summary "memory summary A" '
            '--statement "owner statement A" --policy may_answer',
        )
        self.assertIn("Memory teach command error.", output)
        self.assertIn("forbidden_use_policy:may_answer", output)
        self.assertEqual(len(self.store.list_candidates()), 0)

    def test_may_suggest_policy_is_accepted_for_pending_candidate(self):
        self._execute(self._command_b())
        candidate = self.store.list_candidates()[0]
        self.assertEqual(candidate.proposed_use_policy, MemoryUsePolicy.may_suggest)
        self.assertEqual(validate_teaching_candidate(candidate), [])

    def test_non_command_remember_does_not_create_teaching_candidate(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        process_v4_goal_text("remember you are a artificial inteligent model")
        self.assertEqual(len(store.list_candidates()), 0)

    def test_non_command_mera_nam_does_not_create_teaching_candidate(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        process_v4_goal_text("mera nam vikram hai")
        self.assertEqual(len(store.list_candidates()), 0)

    def test_non_command_hello_like_input_does_not_create_teaching_candidate(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        process_v4_goal_text("hello jarvis")
        self.assertEqual(len(store.list_candidates()), 0)

    def test_normal_capability_query_still_answers_from_registry(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("tum kya kar sakte ho")
        self.assertIn("Capability summary from registry records", output)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_normal_status_query_still_answers_from_project_status(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("what is your status")
        self.assertIn("Status summary from project and health facts", output)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_normal_identity_query_still_answers_from_identity_state(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("what is your name")
        self.assertIn("identity state facts", output)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_no_hidden_persistence_without_explicit_jsonl_path(self):
        output = self._execute(COMMAND_A_NO_PATH)
        self.assertIn("missing_required_flag:--memory-os-path", output)
        self.assertEqual(len(self.store.list_candidates()), 0)
        self.assertFalse(self.memory_path.exists())

    def test_explicit_jsonl_path_persists_when_configured(self):
        store = MemoryObservationStore(jsonl_path=self.memory_path)
        execute_memory_teach_command(
            " ".join(self._teach_argv()),
            observation_store=store,
            teach_argv=self._teach_argv(),
        )
        self.assertTrue(self.memory_path.is_file())
        self.assertGreater(self.memory_path.stat().st_size, 0)

    def test_no_memory_record_created(self):
        with patch("core.services.v4.memory_confirmation_service.MemoryConfirmationService") as service_cls:
            self._execute(self._command_a())
            service_cls.assert_not_called()
        self.assertEqual(len(self.store.list_candidates()), 1)

    def test_no_pattern_record_created(self):
        self._execute(self._command_a())
        self.assertEqual(len(self.store.list_candidates()), 1)
        self.assertEqual(len(self.store.list_observations()), 1)

    def test_no_confirmation_service_called(self):
        with patch(
            "core.services.v4.memory_confirmation_service.MemoryConfirmationService.confirm_candidate",
        ) as confirm:
            self._execute(self._command_a())
            confirm.assert_not_called()

    def test_no_phrase_tables_or_regex_nl_in_text_cli(self):
        tree = ast.parse(TEXT_CLI_PATH.read_text(encoding="utf-8"))
        joined = TEXT_CLI_PATH.read_text(encoding="utf-8").lower()
        for marker in ("hello", "namaste", "ram ram", "mera nam", "remember my name"):
            self.assertNotIn(marker, joined, msg=f"unexpected marker: {marker}")
        regex_imports = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Import) and any(alias.name == "re" for alias in node.names)
        ]
        self.assertEqual(regex_imports, [])

    def test_no_provider_network_or_api_key_required(self):
        with patch.dict("os.environ", {}, clear=True):
            reset_pipeline_observation_store()
            store = MemoryObservationStore()
            execute_memory_teach_command(self._command_a(), observation_store=store)
        self.assertEqual(len(store.list_candidates()), 1)

    def test_non_command_output_unchanged_with_observation_enabled(self):
        goal = "Jarvis, mere project ka next best step batao."
        store_a = MemoryObservationStore()
        store_b = MemoryObservationStore()
        out_a = process_v4_goal_text(goal, observation_store=store_a, record_observation=True)
        out_b = process_v4_goal_text(goal, observation_store=store_b, record_observation=False)
        self.assertEqual(out_a, out_b)

    def test_interactive_store_path_can_inspect_candidate(self):
        output = process_v4_goal_text(self._command_a())
        self.assertIn("Teaching candidate created.", output)
        store = get_pipeline_observation_store()
        self.assertIsNotNone(store)
        assert store is not None
        self.assertEqual(len(store.list_candidates()), 1)

    def test_one_shot_cli_path_supports_memory_teach_command(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(self._teach_argv())
        self.assertEqual(code, 0)
        self.assertIn("Teaching candidate created.", stdout.getvalue())
        store = get_pipeline_observation_store()
        self.assertIsNotNone(store)
        assert store is not None
        self.assertEqual(len(store.list_candidates()), 1)

    def test_parse_memory_teach_command_requires_exact_prefix(self):
        self.assertIsNone(parse_memory_teach_command("remember something"))
        self.assertTrue(is_memory_teach_command("memory teach --type semantic --summary x --statement y"))


if __name__ == "__main__":
    unittest.main()
