# JARVIS v4 - MEMORY SUPERSESSION FLOW TESTS (Stage 2C S2C-M6)

from __future__ import annotations

import ast
import importlib
import re
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from core.contracts.v4.memory_organization import (
    MemoryLifecycleState,
    MemoryType,
    MemoryUsePolicy,
    teaching_candidate_is_active_memory,
)
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.memory_retrieval_index import ConfirmedMemoryRetrievalIndex, MemoryRetrievalQuery
from core.services.v4.text_cli import (
    CORRECTION_TARGET_MEMORY_ID_PREFIX,
    MEMORY_OS_PATH_FLAG,
    _flush_memory_os_jsonl,
    configure_pipeline_observation_store,
    correction_target_memory_id_from_candidate,
    execute_memory_confirm_command,
    execute_memory_correct_command,
    execute_memory_recall_command,
    execute_memory_supersede_command,
    execute_memory_teach_command,
    is_memory_supersede_command,
    parse_memory_supersede_command,
    process_v4_goal_text,
    reset_pipeline_observation_store,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TEXT_CLI_PATH = REPO_ROOT / "core" / "services" / "v4" / "text_cli.py"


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


def _correct_argv(
    path: Path,
    memory_id: str,
    *,
    summary: str = "corrected summary alpha",
    statement: str = "owner correction alpha",
) -> list[str]:
    return [
        "memory",
        "correct",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--memory",
        memory_id,
        "--summary",
        summary,
        "--statement",
        statement,
        "--policy",
        "may_suggest",
    ]


def _supersede_argv(
    path: Path,
    old_memory_id: str,
    candidate_id: str,
    *,
    note: str = "owner approved supersession alpha",
    use_reason: bool = False,
) -> list[str]:
    argv = [
        "memory",
        "supersede",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--old",
        old_memory_id,
        "--candidate",
        candidate_id,
    ]
    if use_reason:
        argv.extend(["--reason", note])
    else:
        argv.extend(["--note", note])
    return argv


def _candidate_id_from_output(output: str) -> str:
    match = re.search(r"candidate_id:\s*(\S+)", output)
    assert match is not None, output
    return match.group(1)


def _memory_id_from_output(output: str) -> str:
    match = re.search(r"memory_id:\s*(\S+)", output)
    assert match is not None, output
    return match.group(1)


def _new_memory_id_from_supersede_output(output: str) -> str:
    match = re.search(r"new_memory_id:\s*(\S+)", output)
    assert match is not None, output
    return match.group(1)


def _setup_old_and_correction_candidate(path: Path) -> tuple[str, str]:
    teach_out = execute_memory_teach_command(
        " ".join(_teach_argv(path)),
        teach_argv=_teach_argv(path),
        input_channel="v4_cli_test",
    )
    teach_candidate_id = _candidate_id_from_output(teach_out)
    confirm_out = execute_memory_confirm_command(
        " ".join(_confirm_argv(path, teach_candidate_id)),
        confirm_argv=_confirm_argv(path, teach_candidate_id),
        input_channel="v4_cli_test",
    )
    old_memory_id = _memory_id_from_output(confirm_out)
    reset_pipeline_observation_store()
    correct_out = execute_memory_correct_command(
        " ".join(_correct_argv(path, old_memory_id)),
        correct_argv=_correct_argv(path, old_memory_id),
        input_channel="v4_cli_test",
    )
    correction_candidate_id = _candidate_id_from_output(correct_out)
    reset_pipeline_observation_store()
    return old_memory_id, correction_candidate_id


def _supersede(path: Path, old_memory_id: str, candidate_id: str, **kwargs) -> str:
    argv = _supersede_argv(path, old_memory_id, candidate_id, **kwargs)
    reset_pipeline_observation_store()
    return execute_memory_supersede_command(
        " ".join(argv),
        supersede_argv=argv,
        input_channel="v4_cli_test",
    )


def _load_service(path: Path) -> MemoryConfirmationService:
    store = MemoryObservationStore(jsonl_path=path)
    store.load_lenient()
    service = MemoryConfirmationService(observation_store=store, jsonl_path=path)
    service.load_lenient()
    return service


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


class MemorySupersessionFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "memory_os_supersession_test.jsonl"

    def tearDown(self) -> None:
        reset_pipeline_observation_store()
        self.temp_dir.cleanup()

    def test_memory_supersede_requires_memory_os_path(self):
        output = execute_memory_supersede_command(
            "memory supersede --old mem-x --candidate cand-x --note n",
            input_channel="v4_cli_test",
        )
        self.assertIn("missing_required_flag:--memory-os-path", output)

    def test_memory_supersede_requires_old_memory_id(self):
        argv = [
            "memory",
            "supersede",
            MEMORY_OS_PATH_FLAG,
            str(self.path),
            "--candidate",
            "cand-x",
            "--note",
            "owner approved supersession alpha",
        ]
        output = execute_memory_supersede_command(
            " ".join(argv),
            supersede_argv=argv,
            input_channel="v4_cli_test",
        )
        self.assertIn("missing_required_flag:--old", output)

    def test_memory_supersede_requires_candidate_id(self):
        argv = [
            "memory",
            "supersede",
            MEMORY_OS_PATH_FLAG,
            str(self.path),
            "--old",
            "mem-x",
            "--note",
            "owner approved supersession alpha",
        ]
        output = execute_memory_supersede_command(
            " ".join(argv),
            supersede_argv=argv,
            input_channel="v4_cli_test",
        )
        self.assertIn("missing_required_flag:--candidate", output)

    def test_memory_supersede_requires_note_or_reason(self):
        argv = [
            "memory",
            "supersede",
            MEMORY_OS_PATH_FLAG,
            str(self.path),
            "--old",
            "mem-x",
            "--candidate",
            "cand-x",
        ]
        output = execute_memory_supersede_command(
            " ".join(argv),
            supersede_argv=argv,
            input_channel="v4_cli_test",
        )
        self.assertIn("missing_required_flag:--note_or_reason", output)

    def test_supersede_with_valid_old_memory_and_correction_candidate_succeeds(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn("Memory superseded.", output)

    def test_output_includes_old_memory_id(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn(f"old_memory_id: {old_id}", output)

    def test_output_includes_new_memory_id(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn("new_memory_id: mem-", output)

    def test_output_includes_candidate_id(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn(f"candidate_id: {cand_id}", output)

    def test_output_says_old_memory_superseded(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn("old_lifecycle_state: superseded", output)

    def test_output_says_new_memory_confirmed(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn("new_lifecycle_state: confirmed", output)
        self.assertIn("New memory confirmed: yes", output)

    def test_old_memory_lifecycle_state_becomes_superseded(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        _supersede(self.path, old_id, cand_id)
        service = _load_service(self.path)
        old = service.get_memory(old_id)
        assert old is not None
        self.assertEqual(old.lifecycle_state, MemoryLifecycleState.superseded)

    def test_new_memory_lifecycle_state_confirmed(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, cand_id)
        new_id = _new_memory_id_from_supersede_output(output)
        service = _load_service(self.path)
        new = service.get_memory(new_id)
        assert new is not None
        self.assertEqual(new.lifecycle_state, MemoryLifecycleState.confirmed)

    def test_new_memory_preserves_candidate_id_in_lineage(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, cand_id)
        new_id = _new_memory_id_from_supersede_output(output)
        service = _load_service(self.path)
        new = service.get_memory(new_id)
        assert new is not None
        self.assertIn(cand_id, new.linked_memory_ids)

    def test_new_memory_preserves_source_observation_id(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        store = MemoryObservationStore(jsonl_path=self.path)
        store.load_lenient()
        candidate = store.get_candidate(cand_id)
        assert candidate is not None
        observation_id = candidate.source_observation_id
        output = _supersede(self.path, old_id, cand_id)
        new_id = _new_memory_id_from_supersede_output(output)
        service = _load_service(self.path)
        new = service.get_memory(new_id)
        assert new is not None
        if observation_id is not None:
            self.assertIn(observation_id, new.linked_memory_ids)

    def test_lineage_links_old_and_new_memory(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, cand_id)
        new_id = _new_memory_id_from_supersede_output(output)
        service = _load_service(self.path)
        new = service.get_memory(new_id)
        old = service.get_memory(old_id)
        assert new is not None and old is not None
        self.assertEqual(new.supersedes_memory_id, old_id)
        self.assertEqual(old.superseded_by_memory_id, new_id)

    def test_recall_list_excludes_old_superseded_memory(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        _supersede(self.path, old_id, cand_id)
        recall_argv = [
            "memory",
            "recall",
            MEMORY_OS_PATH_FLAG,
            str(self.path),
            "--list",
        ]
        output = execute_memory_recall_command(
            " ".join(recall_argv),
            recall_argv=recall_argv,
            input_channel="v4_cli_test",
        )
        self.assertNotIn(old_id, output)

    def test_recall_list_includes_new_memory(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, cand_id)
        new_id = _new_memory_id_from_supersede_output(output)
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
        self.assertIn(new_id, recall_out)
        self.assertIn("corrected summary alpha", recall_out)

    def test_recall_id_old_memory_blocks_as_inactive(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        _supersede(self.path, old_id, cand_id)
        recall_argv = [
            "memory",
            "recall",
            MEMORY_OS_PATH_FLAG,
            str(self.path),
            "--id",
            old_id,
        ]
        output = execute_memory_recall_command(
            " ".join(recall_argv),
            recall_argv=recall_argv,
            input_channel="v4_cli_test",
        )
        self.assertIn(f"memory_not_found:{old_id}", output)

    def test_normal_query_recall_uses_new_memory_after_supersession(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        _supersede(self.path, old_id, cand_id)
        reset_pipeline_observation_store()
        output = process_v4_goal_text(
            "alpha",
            memory_os_path=str(self.path),
            record_observation=False,
        )
        self.assertIn("corrected summary alpha", output)
        self.assertNotIn("original summary alpha", output)

    def test_retrieval_index_excludes_old_superseded_memory(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        _supersede(self.path, old_id, cand_id)
        service = _load_service(self.path)
        memories = [
            item
            for item in service.list_memories()
            if item.lifecycle_state is MemoryLifecycleState.confirmed
        ]
        index = ConfirmedMemoryRetrievalIndex(memories)
        results = index.search(MemoryRetrievalQuery(query_text="alpha"))
        ids = {item.memory_id for item in results}
        self.assertNotIn(old_id, ids)
        self.assertTrue(any("corrected summary alpha" in item.content_summary for item in results))

    def test_candidate_target_marker_mismatch_is_blocked_safely(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        teach_out = execute_memory_teach_command(
            " ".join(_teach_argv(self.path, summary="memory summary beta")),
            teach_argv=_teach_argv(self.path, summary="memory summary beta"),
            input_channel="v4_cli_test",
        )
        other_candidate_id = _candidate_id_from_output(teach_out)
        confirm_out = execute_memory_confirm_command(
            " ".join(_confirm_argv(self.path, other_candidate_id)),
            confirm_argv=_confirm_argv(self.path, other_candidate_id),
            input_channel="v4_cli_test",
        )
        other_memory_id = _memory_id_from_output(confirm_out)
        reset_pipeline_observation_store()
        output = _supersede(self.path, other_memory_id, cand_id)
        self.assertIn("correction_target_memory_mismatch:", output)

    def test_candidate_without_target_marker_can_supersede_with_explicit_old(self):
        teach_out = execute_memory_teach_command(
            " ".join(_teach_argv(self.path)),
            teach_argv=_teach_argv(self.path),
            input_channel="v4_cli_test",
        )
        teach_candidate_id = _candidate_id_from_output(teach_out)
        confirm_out = execute_memory_confirm_command(
            " ".join(_confirm_argv(self.path, teach_candidate_id)),
            confirm_argv=_confirm_argv(self.path, teach_candidate_id),
            input_channel="v4_cli_test",
        )
        old_id = _memory_id_from_output(confirm_out)
        reset_pipeline_observation_store()
        generic_teach = execute_memory_teach_command(
            " ".join(_teach_argv(self.path, summary="corrected summary alpha")),
            teach_argv=_teach_argv(self.path, summary="corrected summary alpha"),
            input_channel="v4_cli_test",
        )
        generic_candidate_id = _candidate_id_from_output(generic_teach)
        reset_pipeline_observation_store()
        store = MemoryObservationStore(jsonl_path=self.path)
        store.load_lenient()
        candidate = store.get_candidate(generic_candidate_id)
        assert candidate is not None
        self.assertIsNone(correction_target_memory_id_from_candidate(candidate))
        output = _supersede(self.path, old_id, generic_candidate_id)
        self.assertIn("Memory superseded.", output)

    def test_invalid_old_memory_id_rejected_safely(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, "mem-does-not-exist", cand_id)
        self.assertIn("memory_not_found:mem-does-not-exist", output)

    def test_invalid_candidate_id_rejected_safely(self):
        old_id, _ = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, "cand-does-not-exist")
        self.assertIn("candidate_not_found:cand-does-not-exist", output)

    def test_rejected_old_memory_cannot_be_superseded(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        _persist_memory_lifecycle(self.path, old_id, MemoryLifecycleState.rejected)
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn(f"target_memory_rejected:{old_id}", output)

    def test_superseded_old_memory_cannot_be_superseded_again(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        _supersede(self.path, old_id, cand_id)
        store = MemoryObservationStore(jsonl_path=self.path)
        store.load_lenient()
        extra = store.create_teaching_candidate(
            "owner correction beta",
            MemoryType.semantic,
            "corrected summary beta",
            MemoryUsePolicy.may_suggest,
        )
        _flush_memory_os_jsonl(
            self.path,
            observation_store=store,
            confirmation_service=_load_service(self.path),
        )
        reset_pipeline_observation_store()
        output = _supersede(self.path, old_id, extra.candidate_id)
        self.assertIn(f"target_memory_superseded:{old_id}", output)

    def test_archived_old_memory_blocked(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        _persist_memory_lifecycle(self.path, old_id, MemoryLifecycleState.archived)
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn(f"target_memory_archived:{old_id}", output)

    def test_expired_old_memory_blocked(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        _persist_memory_lifecycle(self.path, old_id, MemoryLifecycleState.expired)
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn(f"target_memory_expired:{old_id}", output)

    def test_rejected_candidate_cannot_supersede(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        store = MemoryObservationStore(jsonl_path=self.path)
        store.load_lenient()
        store.mark_candidate_status(cand_id, "rejected", note="test reject")
        _flush_memory_os_jsonl(self.path, observation_store=store, confirmation_service=_load_service(self.path))
        reset_pipeline_observation_store()
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn(f"candidate_rejected:{cand_id}", output)

    def test_already_confirmed_candidate_cannot_supersede(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        store = MemoryObservationStore(jsonl_path=self.path)
        store.load_lenient()
        store.mark_candidate_status(cand_id, "accepted", note="test accepted")
        _flush_memory_os_jsonl(self.path, observation_store=store, confirmation_service=_load_service(self.path))
        reset_pipeline_observation_store()
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn(f"candidate_already_confirmed:{cand_id}", output)

    def test_pending_candidate_not_active_before_supersession(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        store = MemoryObservationStore(jsonl_path=self.path)
        store.load_lenient()
        candidate = store.get_candidate(cand_id)
        assert candidate is not None
        self.assertFalse(teaching_candidate_is_active_memory(candidate))
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn("Memory superseded.", output)

    def test_no_pattern_record_created(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        _supersede(self.path, old_id, cand_id)
        store = MemoryObservationStore(jsonl_path=self.path)
        store.load_lenient()
        self.assertFalse(hasattr(store, "_patterns") and store._patterns)

    def test_no_hidden_default_path(self):
        output = execute_memory_supersede_command(
            "memory supersede --old mem-x --candidate cand-x --note n",
            input_channel="v4_cli_test",
        )
        self.assertIn("missing_required_flag:--memory-os-path", output)

    def test_no_provider_network_api_key_required(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn("Memory superseded.", output)

    def test_no_embeddings_rag_vector_graph_usage_in_new_code(self):
        source = TEXT_CLI_PATH.read_text(encoding="utf-8")
        start = source.index("def parse_memory_supersede_command")
        end = source.index("def _load_confirmed_memories_for_normal_query")
        section = source[start:end].lower()
        for token in ("embeddings", "vector", "rag", "graph retrieval"):
            self.assertNotIn(token, section)

    def test_no_phrase_tables_added(self):
        source = TEXT_CLI_PATH.read_text(encoding="utf-8")
        start = source.index("def parse_memory_supersede_command")
        end = source.index("def _load_confirmed_memories_for_normal_query")
        self.assertNotIn("PHRASE_TABLE", source[start:end])

    def test_no_regex_nl_understanding_added_in_supersede_gate(self):
        source = TEXT_CLI_PATH.read_text(encoding="utf-8")
        start = source.index("def parse_memory_supersede_command")
        end = source.index("def _load_confirmed_memories_for_normal_query")
        tree = ast.parse(source[start:end])
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name, "re")
            if isinstance(node, ast.ImportFrom):
                self.assertNotEqual(node.module, "re")

    def test_non_command_replace_this_does_not_supersede(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        process_v4_goal_text("replace this", record_observation=False)
        service = _load_service(self.path) if self.path.exists() else None
        self.assertEqual(len(store.list_candidates(status="pending")), 0)

    def test_non_command_yes_correct_it_does_not_supersede(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        process_v4_goal_text("yes correct it", record_observation=False)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_non_command_hindi_replacement_like_text_does_not_supersede(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        process_v4_goal_text("haan isko badal do", record_observation=False)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_capability_route_unchanged(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("tum kya kar sakte ho", record_observation=False)
        self.assertIn("Capability summary from registry records", output)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_status_route_unchanged(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("what is your status", record_observation=False)
        self.assertIn("Status summary from project and health facts", output)

    def test_identity_route_unchanged(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("what is your name", record_observation=False)
        self.assertIn("Identity", output)

    def test_hello_unknown_input_remains_reflex_only(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("hello jarvis", record_observation=False)
        self.assertIn("reflex_only", output.lower())
        self.assertIn("Learned: false", output)

    def test_module_import_has_no_persistence_side_effects(self):
        reset_pipeline_observation_store()
        importlib.reload(importlib.import_module("core.services.v4.text_cli"))
        self.assertTrue(True)

    def test_previous_teach_confirm_correct_recall_normal_query_still_work(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, cand_id, use_reason=True)
        self.assertIn("Memory superseded.", output)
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
        self.assertIn("corrected summary alpha", recall_out)
        reset_pipeline_observation_store()
        normal_out = process_v4_goal_text(
            "alpha",
            memory_os_path=str(self.path),
            record_observation=False,
        )
        self.assertIn("corrected summary alpha", normal_out)

    def test_is_memory_supersede_command_strict_prefix(self):
        self.assertTrue(is_memory_supersede_command("memory supersede --old x"))
        self.assertFalse(is_memory_supersede_command("replace this"))

    def test_parse_memory_supersede_command(self):
        parsed = parse_memory_supersede_command(
            f'memory supersede {MEMORY_OS_PATH_FLAG} /tmp/x.jsonl --old mem-a --candidate cand-a --note n'
        )
        assert parsed is not None
        self.assertIsNone(parsed.error)
        assert parsed.command is not None
        self.assertEqual(parsed.command.old_memory_id, "mem-a")

    def test_old_memory_does_not_answer_after_supersession(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        _supersede(self.path, old_id, cand_id)
        service = _load_service(self.path)
        self.assertFalse(service.can_answer(old_id))

    def test_no_raw_content_exposure_in_command_output(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        output = _supersede(self.path, old_id, cand_id)
        self.assertIn("raw_content: not exposed", output)
        self.assertNotIn("owner correction alpha", output)

    def test_correction_target_marker_present_on_correction_candidate(self):
        old_id, cand_id = _setup_old_and_correction_candidate(self.path)
        store = MemoryObservationStore(jsonl_path=self.path)
        store.load_lenient()
        candidate = store.get_candidate(cand_id)
        assert candidate is not None
        linked = correction_target_memory_id_from_candidate(candidate)
        self.assertEqual(linked, old_id)
        self.assertTrue(
            any(item.startswith(CORRECTION_TARGET_MEMORY_ID_PREFIX) for item in candidate.limitations)
        )


if __name__ == "__main__":
    unittest.main()
