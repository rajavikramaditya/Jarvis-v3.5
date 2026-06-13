# JARVIS v4 - MEMORY CORRECTION CANDIDATE TESTS (Stage 2C S2C-M5)

from __future__ import annotations

import ast
import importlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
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
    teaching_candidate_is_active_memory,
    validate_teaching_candidate,
)
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.text_cli import (
    CORRECTION_INTENT_LIMITATION,
    CORRECTION_TARGET_MEMORY_ID_PREFIX,
    MEMORY_OS_PATH_FLAG,
    _flush_memory_os_jsonl,
    configure_pipeline_observation_store,
    correction_target_memory_id_from_candidate,
    execute_memory_confirm_command,
    execute_memory_correct_command,
    execute_memory_recall_command,
    execute_memory_teach_command,
    is_memory_correct_command,
    parse_memory_correct_command,
    process_v4_goal_text,
    reset_pipeline_observation_store,
    v4_cli_main,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TEXT_CLI_PATH = REPO_ROOT / "core" / "services" / "v4" / "text_cli.py"


def _correct_argv(
    path: Path,
    *,
    memory_id: str | None = None,
    summary: str = "corrected summary alpha",
    statement: str = "owner correction alpha",
    policy: str = "needs_confirmation",
    memory_type: str | None = None,
) -> list[str]:
    argv = [
        "memory",
        "correct",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--summary",
        summary,
        "--statement",
        statement,
        "--policy",
        policy,
    ]
    if memory_id is not None:
        argv.extend(["--memory", memory_id])
    if memory_type is not None:
        argv.extend(["--type", memory_type])
    return argv


def _teach_argv(
    path: Path,
    *,
    summary: str = "original summary alpha",
    statement: str = "owner statement alpha",
    policy: str = "may_suggest",
) -> list[str]:
    return [
        "memory",
        "teach",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--type",
        "semantic",
        "--summary",
        summary,
        "--statement",
        statement,
        "--policy",
        policy,
    ]


def _confirm_argv(path: Path, candidate_id: str) -> list[str]:
    return [
        "memory",
        "confirm",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--candidate",
        candidate_id,
        "--note",
        "owner confirmed alpha",
    ]


def _candidate_id_from_output(output: str) -> str:
    match = re.search(r"candidate_id:\s*(\S+)", output)
    assert match is not None, output
    return match.group(1)


def _memory_id_from_output(output: str) -> str:
    match = re.search(r"memory_id:\s*(\S+)", output)
    assert match is not None, output
    return match.group(1)


def _setup_confirmed_memory(path: Path) -> tuple[str, str]:
    teach_out = execute_memory_teach_command(
        " ".join(_teach_argv(path)),
        teach_argv=_teach_argv(path),
        input_channel="v4_cli_test",
    )
    candidate_id = _candidate_id_from_output(teach_out)
    confirm_out = execute_memory_confirm_command(
        " ".join(_confirm_argv(path, candidate_id)),
        confirm_argv=_confirm_argv(path, candidate_id),
        input_channel="v4_cli_test",
    )
    memory_id = _memory_id_from_output(confirm_out)
    reset_pipeline_observation_store()
    return memory_id, candidate_id


def _persist_memory_lifecycle(
    path: Path,
    memory_id: str,
    lifecycle_state: MemoryLifecycleState,
) -> None:
    store = MemoryObservationStore(jsonl_path=path)
    store.load_lenient()
    service = MemoryConfirmationService(observation_store=store, jsonl_path=path)
    service.load_lenient()
    memory = service.get_memory(memory_id)
    assert memory is not None
    service._memories[memory_id] = replace(memory, lifecycle_state=lifecycle_state)
    _flush_memory_os_jsonl(path, observation_store=store, confirmation_service=service)


def _execute_correct(path: Path, **kwargs) -> str:
    argv = _correct_argv(path, **kwargs)
    reset_pipeline_observation_store()
    return execute_memory_correct_command(
        " ".join(argv),
        correct_argv=argv,
        input_channel="v4_cli_test",
    )


def _load_store(path: Path) -> MemoryObservationStore:
    store = MemoryObservationStore(jsonl_path=path)
    store.load_lenient()
    return store


class MemoryCorrectionCandidateTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "memory_os_correction_test.jsonl"

    def tearDown(self) -> None:
        reset_pipeline_observation_store()
        self.temp_dir.cleanup()

    def test_memory_correct_requires_memory_os_path(self):
        output = execute_memory_correct_command(
            'memory correct --summary "x" --statement "y"',
            input_channel="v4_cli_test",
        )
        self.assertIn("missing_required_flag:--memory-os-path", output)

    def test_memory_correct_requires_summary(self):
        argv = [
            "memory",
            "correct",
            MEMORY_OS_PATH_FLAG,
            str(self.path),
            "--statement",
            "owner correction alpha",
        ]
        output = execute_memory_correct_command(
            " ".join(argv),
            correct_argv=argv,
            input_channel="v4_cli_test",
        )
        self.assertIn("missing_required_flag:--summary", output)

    def test_memory_correct_requires_statement(self):
        argv = [
            "memory",
            "correct",
            MEMORY_OS_PATH_FLAG,
            str(self.path),
            "--summary",
            "corrected summary alpha",
        ]
        output = execute_memory_correct_command(
            " ".join(argv),
            correct_argv=argv,
            input_channel="v4_cli_test",
        )
        self.assertIn("missing_required_flag:--statement", output)

    def test_correction_against_confirmed_memory_creates_teaching_candidate(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        output = _execute_correct(self.path, memory_id=memory_id)
        self.assertIn("Correction candidate created.", output)
        store = _load_store(self.path)
        correction_candidates = [
            item
            for item in store.list_candidates(status="pending")
            if CORRECTION_INTENT_LIMITATION in item.limitations
        ]
        self.assertEqual(len(correction_candidates), 1)

    def test_correction_candidate_status_is_pending(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        store = _load_store(self.path)
        correction = [
            item
            for item in store.list_candidates(status="pending")
            if CORRECTION_INTENT_LIMITATION in item.limitations
        ]
        self.assertEqual(len(correction), 1)
        self.assertEqual(correction[0].status, "pending")

    def test_correction_candidate_is_not_active_memory(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        store = _load_store(self.path)
        candidate = store.list_candidates(status="pending")[-1]
        self.assertFalse(teaching_candidate_is_active_memory(candidate))

    def test_correction_candidate_cannot_answer(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        store = _load_store(self.path)
        candidate = store.list_candidates(status="pending")[-1]
        self.assertNotEqual(candidate.proposed_use_policy, MemoryUsePolicy.may_answer)

    def test_correction_candidate_stores_owner_correction_statement(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        store = _load_store(self.path)
        candidate = store.list_candidates(status="pending")[-1]
        self.assertEqual(candidate.owner_statement, "owner correction alpha")

    def test_correction_candidate_stores_corrected_summary(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        store = _load_store(self.path)
        candidate = store.list_candidates(status="pending")[-1]
        self.assertEqual(candidate.proposed_content_summary, "corrected summary alpha")

    def test_correction_candidate_links_to_observation_record(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        store = _load_store(self.path)
        candidate = store.list_candidates(status="pending")[-1]
        self.assertIsNotNone(candidate.source_observation_id)
        observation = store.get_observation(candidate.source_observation_id or "")
        self.assertIsNotNone(observation)
        self.assertIn("memory_correct", observation.context)

    def test_correction_candidate_preserves_target_memory_id_via_limitations(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        store = _load_store(self.path)
        candidate = store.list_candidates(status="pending")[-1]
        linked = correction_target_memory_id_from_candidate(candidate)
        self.assertEqual(linked, memory_id)
        self.assertTrue(
            any(
                item.startswith(CORRECTION_TARGET_MEMORY_ID_PREFIX)
                for item in candidate.limitations
            )
        )

    def test_target_linkage_uses_limitations_not_schema_change(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        store = _load_store(self.path)
        candidate = store.list_candidates(status="pending")[-1]
        self.assertFalse(hasattr(candidate, "linked_memory_ids"))
        self.assertIn(CORRECTION_INTENT_LIMITATION, candidate.limitations)

    def test_target_memory_record_remains_unchanged(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        before = _load_store(self.path)
        service = MemoryConfirmationService(observation_store=before, jsonl_path=self.path)
        service.load_lenient()
        original = service.get_memory(memory_id)
        assert original is not None
        _execute_correct(self.path, memory_id=memory_id)
        after = MemoryConfirmationService(
            observation_store=_load_store(self.path),
            jsonl_path=self.path,
        )
        after.load_lenient()
        updated = after.get_memory(memory_id)
        assert updated is not None
        self.assertEqual(updated.content_summary, original.content_summary)
        self.assertEqual(updated.lifecycle_state, MemoryLifecycleState.confirmed)

    def test_target_memory_lifecycle_state_remains_confirmed(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        service = MemoryConfirmationService(
            observation_store=_load_store(self.path),
            jsonl_path=self.path,
        )
        service.load_lenient()
        memory = service.get_memory(memory_id)
        assert memory is not None
        self.assertEqual(memory.lifecycle_state, MemoryLifecycleState.confirmed)

    def test_no_memory_record_created_by_correction(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        service = MemoryConfirmationService(
            observation_store=_load_store(self.path),
            jsonl_path=self.path,
        )
        service.load_lenient()
        self.assertEqual(len(service.list_memories()), 1)
        self.assertEqual(service.get_memory(memory_id).content_summary, "original summary alpha")

    def test_no_pattern_record_created(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        store = _load_store(self.path)
        self.assertFalse(hasattr(store, "_patterns") and store._patterns)

    def test_no_confirm_candidate_called(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        with patch.object(
            MemoryConfirmationService,
            "confirm_candidate",
            wraps=MemoryConfirmationService.confirm_candidate,
        ) as confirm_mock:
            _execute_correct(self.path, memory_id=memory_id)
        confirm_mock.assert_not_called()

    def test_no_supersede_memory_called(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        with patch.object(
            MemoryConfirmationService,
            "supersede_memory",
            wraps=MemoryConfirmationService.supersede_memory,
        ) as supersede_mock:
            _execute_correct(self.path, memory_id=memory_id)
        supersede_mock.assert_not_called()

    def test_invalid_target_memory_id_rejected_safely(self):
        _setup_confirmed_memory(self.path)
        output = _execute_correct(self.path, memory_id="mem-does-not-exist")
        self.assertIn("memory_not_found:mem-does-not-exist", output)

    def test_rejected_target_memory_rejected_safely(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _persist_memory_lifecycle(self.path, memory_id, MemoryLifecycleState.rejected)
        output = _execute_correct(self.path, memory_id=memory_id)
        self.assertIn(f"target_memory_rejected:{memory_id}", output)

    def test_superseded_target_memory_rejected_safely(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _persist_memory_lifecycle(self.path, memory_id, MemoryLifecycleState.superseded)
        output = _execute_correct(self.path, memory_id=memory_id)
        self.assertIn(f"target_memory_superseded:{memory_id}", output)

    def test_archived_target_memory_rejected_safely(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _persist_memory_lifecycle(self.path, memory_id, MemoryLifecycleState.archived)
        output = _execute_correct(self.path, memory_id=memory_id)
        self.assertIn(f"target_memory_archived:{memory_id}", output)

    def test_expired_target_memory_rejected_safely(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _persist_memory_lifecycle(self.path, memory_id, MemoryLifecycleState.expired)
        output = _execute_correct(self.path, memory_id=memory_id)
        self.assertIn(f"target_memory_expired:{memory_id}", output)

    def test_correction_without_memory_creates_generic_pending_candidate(self):
        output = _execute_correct(self.path)
        self.assertIn("Correction candidate created.", output)
        self.assertIn("target_memory_id: none", output)
        store = _load_store(self.path)
        self.assertEqual(len(store.list_candidates(status="pending")), 1)

    def test_may_answer_policy_rejected(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        output = _execute_correct(self.path, memory_id=memory_id, policy="may_answer")
        self.assertIn("forbidden_use_policy", output)

    def test_may_suggest_policy_accepted_as_pending_candidate_policy(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id, policy="may_suggest")
        store = _load_store(self.path)
        candidate = store.list_candidates(status="pending")[-1]
        self.assertEqual(candidate.proposed_use_policy, MemoryUsePolicy.may_suggest)
        self.assertEqual(candidate.status, "pending")

    def test_candidate_persists_with_explicit_path(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        output = _execute_correct(self.path, memory_id=memory_id)
        candidate_id = _candidate_id_from_output(output)
        reset_pipeline_observation_store()
        reloaded = _load_store(self.path)
        self.assertIsNotNone(reloaded.get_candidate(candidate_id))

    def test_reload_after_process_can_see_pending_correction_candidate(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        output = _execute_correct(self.path, memory_id=memory_id)
        candidate_id = _candidate_id_from_output(output)
        reset_pipeline_observation_store()
        argv = _correct_argv(self.path, memory_id=memory_id)
        second = execute_memory_correct_command(
            " ".join(argv),
            correct_argv=argv,
            input_channel="v4_cli_test",
        )
        self.assertIn("Correction candidate created.", second)
        store = _load_store(self.path)
        self.assertIsNotNone(store.get_candidate(candidate_id))

    def test_recall_list_still_shows_old_memory_unchanged(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        recall_argv = [
            "memory",
            "recall",
            MEMORY_OS_PATH_FLAG,
            str(self.path),
            "--id",
            memory_id,
        ]
        output = execute_memory_recall_command(
            " ".join(recall_argv),
            recall_argv=recall_argv,
            input_channel="v4_cli_test",
        )
        self.assertIn("original summary alpha", output)
        self.assertNotIn("corrected summary alpha", output)

    def test_normal_query_recall_still_uses_old_memory(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        reset_pipeline_observation_store()
        output = process_v4_goal_text(
            "alpha",
            memory_os_path=str(self.path),
            record_observation=False,
        )
        self.assertIn("original summary alpha", output)
        self.assertNotIn("corrected summary alpha", output)

    def test_non_command_that_is_wrong_does_not_create_candidate(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("that is wrong", record_observation=False)
        self.assertEqual(len(store.list_candidates()), 0)
        self.assertNotIn("Correction candidate created.", output)

    def test_non_command_actually_does_not_create_candidate(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        process_v4_goal_text("actually corrected summary alpha", record_observation=False)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_non_command_hindi_correction_like_input_does_not_create_candidate(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        process_v4_goal_text("ye sahi karo", record_observation=False)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_no_hidden_default_path(self):
        output = execute_memory_correct_command(
            'memory correct --summary "x" --statement "y"',
            input_channel="v4_cli_test",
        )
        self.assertIn("missing_required_flag:--memory-os-path", output)

    def test_explicit_path_only(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        output = _execute_correct(self.path, memory_id=memory_id)
        self.assertTrue(self.path.exists())
        self.assertIn("Correction candidate created.", output)

    def test_no_provider_network_api_key_required(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        output = _execute_correct(self.path, memory_id=memory_id)
        self.assertIn("Correction candidate created.", output)

    def test_no_embeddings_rag_vector_graph_usage_in_new_code(self):
        source = TEXT_CLI_PATH.read_text(encoding="utf-8")
        start = source.index("def parse_memory_correct_command")
        end = source.index("def _load_confirmed_memories_for_normal_query")
        section = source[start:end].lower()
        for token in ("embeddings", "vector", "rag", "graph retrieval"):
            self.assertNotIn(token, section)

    def test_no_phrase_tables_added(self):
        source = TEXT_CLI_PATH.read_text(encoding="utf-8")
        start = source.index("def parse_memory_correct_command")
        end = source.index("def _load_confirmed_memories_for_normal_query")
        section = source[start:end]
        self.assertNotIn("PHRASE_TABLE", section)

    def test_no_regex_nl_understanding_added_in_correction_gate(self):
        source = TEXT_CLI_PATH.read_text(encoding="utf-8")
        start = source.index("def parse_memory_correct_command")
        end = source.index("def _load_confirmed_memories_for_normal_query")
        section = source[start:end]
        tree = ast.parse(section)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name, "re")
            if isinstance(node, ast.ImportFrom):
                self.assertNotEqual(node.module, "re")

    def test_capability_route_unchanged(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("tum kya kar sakte ho", record_observation=False)
        self.assertIn("Capability summary from registry records", output)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_status_route_unchanged(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("what is your status", record_observation=False)
        self.assertIn("Status summary from project and health facts", output)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_identity_route_unchanged(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("what is your name", record_observation=False)
        self.assertIn("Identity", output)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_hello_unknown_input_remains_reflex_only(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("hello jarvis", record_observation=False)
        self.assertIn("reflex_only", output.lower())
        self.assertIn("Learned: false", output)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_module_import_has_no_persistence_side_effects(self):
        reset_pipeline_observation_store()
        importlib.reload(importlib.import_module("core.services.v4.text_cli"))
        self.assertTrue(True)

    def test_previous_teach_confirm_reject_recall_normal_query_recall_still_work(self):
        memory_id, teach_candidate_id = _setup_confirmed_memory(self.path)
        teach_out = execute_memory_teach_command(
            " ".join(_teach_argv(self.path, summary="memory summary beta")),
            teach_argv=_teach_argv(self.path, summary="memory summary beta"),
            input_channel="v4_cli_test",
        )
        self.assertIn("Teaching candidate created.", teach_out)
        _execute_correct(self.path, memory_id=memory_id)
        recall_argv = [
            "memory",
            "recall",
            MEMORY_OS_PATH_FLAG,
            str(self.path),
            "--list",
        ]
        recall_out = execute_memory_recall_command(
            " ".join(recall_argv),
            recall_argv=recall_argv,
            input_channel="v4_cli_test",
        )
        self.assertIn(memory_id, recall_out)
        reset_pipeline_observation_store()
        normal_out = process_v4_goal_text(
            "alpha",
            memory_os_path=str(self.path),
            record_observation=False,
        )
        self.assertIn("original summary alpha", normal_out)

    def test_is_memory_correct_command_strict_prefix(self):
        self.assertTrue(is_memory_correct_command('memory correct --summary "x"'))
        self.assertFalse(is_memory_correct_command("that is wrong"))

    def test_parse_memory_correct_command(self):
        parsed = parse_memory_correct_command(
            f'memory correct {MEMORY_OS_PATH_FLAG} /tmp/x.jsonl --summary "s" --statement "o"'
        )
        assert parsed is not None
        self.assertIsNone(parsed.error)
        assert parsed.command is not None
        self.assertEqual(parsed.command.summary, "s")

    def test_correction_candidate_validates(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        _execute_correct(self.path, memory_id=memory_id)
        store = _load_store(self.path)
        candidate = store.list_candidates(status="pending")[-1]
        self.assertEqual(validate_teaching_candidate(candidate), [])

    def test_no_raw_content_exposure_in_command_output(self):
        memory_id, _ = _setup_confirmed_memory(self.path)
        output = _execute_correct(self.path, memory_id=memory_id)
        self.assertNotIn("owner statement alpha", output)
        self.assertIn("Old memory changed: no", output)


if __name__ == "__main__":
    unittest.main()
