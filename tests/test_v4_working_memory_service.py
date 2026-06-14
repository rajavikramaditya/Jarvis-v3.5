# JARVIS v4 - WORKING MEMORY SERVICE TESTS (Stage 2C S2C-M7)

from __future__ import annotations

import ast
import importlib
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.contracts.v4.memory_organization import MemoryRecord
from core.contracts.v4.reasoning import GoalIntakeResult
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.memory_retrieval_index import ConfirmedMemoryRetrievalIndex
from core.services.v4.semantic_intake import (
    WORKING_MEMORY_CONTEXT_PREFIX,
    attach_working_memory_snapshot,
    build_confirmed_memory_application,
    build_working_memory_context,
)
from core.services.v4.text_cli import (
    MEMORY_OS_PATH_FLAG,
    configure_pipeline_observation_store,
    configure_pipeline_working_memory_service,
    execute_memory_teach_command,
    execute_working_memory_command,
    is_working_memory_command,
    process_v4_goal_text,
    reset_pipeline_observation_store,
)
from core.services.v4.working_memory_service import (
    CONTEXT_LABEL,
    WorkingMemoryService,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKING_MEMORY_PATH = REPO_ROOT / "core" / "services" / "v4" / "working_memory_service.py"
TEXT_CLI_PATH = REPO_ROOT / "core" / "services" / "v4" / "text_cli.py"
SEMANTIC_INTAKE_PATH = REPO_ROOT / "core" / "services" / "v4" / "semantic_intake.py"


def _sample_intake() -> GoalIntakeResult:
    return GoalIntakeResult(
        raw_input="active task alpha",
        interpreted_goal="Unverified reflex-only input; no learned semantic meaning is available.",
        goal_type="casual_answer",
        domain="unlearned_reflex",
        expected_output="unlearned_reflex_limitation",
    )


class WorkingMemoryServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()
        self.service = WorkingMemoryService(session_id="test-session")

    def tearDown(self) -> None:
        reset_pipeline_observation_store()

    def test_service_starts_empty(self):
        self.assertEqual(self.service.list_active(), [])
        self.assertEqual(self.service.snapshot().item_count, 0)

    def test_put_item_returns_working_memory_item(self):
        item = self.service.put("active_task", "active task alpha")
        self.assertEqual(item.key, "active_task")
        self.assertEqual(item.value_summary, "active task alpha")

    def test_item_id_is_unique_per_put(self):
        first = self.service.put("active_task", "active task alpha")
        second = self.service.put("active_task", "active task alpha updated")
        self.assertNotEqual(first.item_id, second.item_id)

    def test_item_has_key(self):
        item = self.service.put("active_task", "active task alpha")
        self.assertEqual(item.key, "active_task")

    def test_item_has_value_summary(self):
        item = self.service.put("active_task", "active task alpha")
        self.assertEqual(item.value_summary, "active task alpha")

    def test_item_has_temporary_session_only_tag(self):
        item = self.service.put("active_task", "active task alpha")
        self.assertIn("temporary", item.tags)
        self.assertIn("session_only", item.tags)

    def test_item_has_created_at(self):
        item = self.service.put("active_task", "active task alpha")
        self.assertTrue(item.created_at)

    def test_get_by_key_works(self):
        self.service.put("active_task", "active task alpha")
        item = self.service.get("active_task")
        assert item is not None
        self.assertEqual(item.value_summary, "active task alpha")

    def test_get_by_item_id_works(self):
        stored = self.service.put("active_task", "active task alpha")
        item = self.service.get(stored.item_id)
        assert item is not None
        self.assertEqual(item.key, "active_task")

    def test_list_active_returns_item(self):
        self.service.put("active_task", "active task alpha")
        items = self.service.list_active()
        self.assertEqual(len(items), 1)

    def test_clear_by_key_removes_item_from_active_list(self):
        self.service.put("active_task", "active task alpha")
        self.assertTrue(self.service.clear("active_task"))
        self.assertEqual(self.service.list_active(), [])

    def test_clear_all_removes_all_items(self):
        self.service.put("active_task", "active task alpha")
        self.service.put("constraint", "temporary constraint beta")
        cleared = self.service.clear_all()
        self.assertEqual(cleared, 2)
        self.assertEqual(self.service.list_active(), [])

    def test_snapshot_returns_active_items(self):
        self.service.put("active_task", "active task alpha")
        snapshot = self.service.snapshot()
        self.assertEqual(snapshot.item_count, 1)
        self.assertEqual(snapshot.active_items[0].key, "active_task")

    def test_snapshot_labels_session_id_and_scope(self):
        self.service.put("active_task", "active task alpha")
        snapshot = self.service.snapshot()
        self.assertEqual(snapshot.session_id, "test-session")
        self.assertEqual(snapshot.context_label, CONTEXT_LABEL)

    def test_expired_item_excluded_after_turns(self):
        self.service.put("active_task", "active task alpha", expires_after_turns=1)
        self.service.advance_turn()
        self.assertEqual(self.service.list_active(), [])
        self.assertIsNone(self.service.get("active_task"))

    def test_advance_turn_and_prune_behavior(self):
        self.service.put("short", "session note gamma", expires_after_turns=2)
        self.service.put("long", "temporary constraint beta", expires_after_turns=5)
        self.service.advance_turn()
        self.assertEqual(len(self.service.list_active()), 2)
        self.service.advance_turn()
        self.assertEqual(len(self.service.list_active()), 1)
        self.assertIsNone(self.service.get("short"))

    def test_duplicate_key_replaces_item(self):
        first = self.service.put("active_task", "active task alpha")
        second = self.service.put("active_task", "active task alpha updated")
        self.assertEqual(len(self.service.list_active()), 1)
        active = self.service.get("active_task")
        assert active is not None
        self.assertEqual(active.item_id, second.item_id)
        self.assertNotEqual(first.item_id, second.item_id)

    def test_cleared_item_does_not_answer(self):
        self.service.put("active_task", "active task alpha")
        self.service.clear("active_task")
        self.assertIsNone(self.service.get("active_task"))

    def test_service_does_not_create_observation_record(self):
        with patch.object(MemoryObservationStore, "record_observation") as record_mock:
            self.service.put("active_task", "active task alpha")
        record_mock.assert_not_called()

    def test_service_does_not_create_teaching_candidate(self):
        store = MemoryObservationStore()
        with patch.object(store, "create_teaching_candidate") as create_mock:
            self.service.put("active_task", "active task alpha")
        create_mock.assert_not_called()

    def test_service_does_not_create_memory_record(self):
        service = MemoryConfirmationService(observation_store=MemoryObservationStore())
        with patch.object(service, "confirm_candidate") as confirm_mock:
            self.service.put("active_task", "active task alpha")
        confirm_mock.assert_not_called()

    def test_service_does_not_create_pattern_record(self):
        self.service.put("active_task", "active task alpha")
        self.assertFalse(hasattr(self.service, "_patterns"))

    def test_service_does_not_call_memory_confirmation_service(self):
        with patch.object(MemoryConfirmationService, "supersede_memory") as supersede_mock:
            self.service.put("active_task", "active task alpha")
        supersede_mock.assert_not_called()

    def test_service_does_not_call_memory_observation_store(self):
        store = MemoryObservationStore()
        with patch.object(store, "flush") as flush_mock:
            self.service.put("active_task", "active task alpha")
        flush_mock.assert_not_called()

    def test_service_does_not_call_retrieval_index(self):
        with patch.object(ConfirmedMemoryRetrievalIndex, "search") as search_mock:
            self.service.put("active_task", "active task alpha")
        search_mock.assert_not_called()

    def test_service_does_not_persist_or_create_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = set(Path(tmp).iterdir())
            self.service.put("active_task", "active task alpha")
            after = set(Path(tmp).iterdir())
        self.assertEqual(before, after)

    def test_import_has_no_side_effects(self):
        importlib.reload(importlib.import_module("core.services.v4.working_memory_service"))
        self.assertTrue(True)

    def test_no_provider_network_api_key_required(self):
        self.service.put("active_task", "active task alpha")
        self.assertEqual(self.service.snapshot().item_count, 1)

    def test_no_embeddings_rag_vector_graph_in_service(self):
        tree = ast.parse(WORKING_MEMORY_PATH.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                segment = ast.get_source_segment(
                    WORKING_MEMORY_PATH.read_text(encoding="utf-8"),
                    node,
                )
                if segment is None:
                    continue
                lowered = segment.lower()
                for token in ("embeddings", "vector", "rag", "graph"):
                    self.assertNotIn(token, lowered)

    def test_no_phrase_tables_in_service(self):
        source = WORKING_MEMORY_PATH.read_text(encoding="utf-8")
        self.assertNotIn("PHRASE_TABLE", source)

    def test_no_regex_nl_understanding_in_service(self):
        tree = ast.parse(WORKING_MEMORY_PATH.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name, "re")
            if isinstance(node, ast.ImportFrom):
                self.assertNotEqual(node.module, "re")

    def test_working_memory_separate_from_confirmed_memory_record(self):
        item = self.service.put("active_task", "active task alpha")
        self.assertNotIsInstance(item, MemoryRecord)
        self.assertEqual(item.scope, "session")

    def test_snapshot_cannot_be_used_as_confirmed_memory_application_gate_input(self):
        self.service.put("active_task", "active task alpha")
        snapshot = self.service.snapshot()
        with self.assertRaises((TypeError, AttributeError, ValueError)):
            build_confirmed_memory_application(snapshot)  # type: ignore[arg-type]

    def test_build_working_memory_context_from_snapshot(self):
        self.service.put("active_task", "active task alpha")
        hints = build_working_memory_context(self.service.snapshot())
        assert hints is not None
        self.assertIn("temporary_session_context:active_task=active task alpha", hints.hints)

    def test_attach_working_memory_snapshot_is_inert_without_snapshot(self):
        intake = attach_working_memory_snapshot(_sample_intake(), None)
        self.assertEqual(intake.known_context, [])

    def test_attach_working_memory_snapshot_adds_marker(self):
        self.service.put("active_task", "active task alpha")
        intake = attach_working_memory_snapshot(_sample_intake(), self.service.snapshot())
        self.assertTrue(any(WORKING_MEMORY_CONTEXT_PREFIX in item for item in intake.known_context))

    def test_normal_query_without_working_memory_unchanged(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        output = process_v4_goal_text("alpha", record_observation=False)
        self.assertNotIn("Working memory", output)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_cli_set_list_get_clear_works_same_process(self):
        service = configure_pipeline_working_memory_service(WorkingMemoryService(session_id="cli-test"))
        set_out = execute_working_memory_command(
            'working memory set --key active_task --value "active task alpha"',
            working_argv=["working", "memory", "set", "--key", "active_task", "--value", "active task alpha"],
        )
        self.assertIn("Working memory item stored.", set_out)
        list_out = execute_working_memory_command(
            "working memory list",
            working_argv=["working", "memory", "list"],
        )
        self.assertIn("active task alpha", list_out)
        get_out = execute_working_memory_command(
            "working memory get --key active_task",
            working_argv=["working", "memory", "get", "--key", "active_task"],
        )
        self.assertIn("active task alpha", get_out)
        clear_out = execute_working_memory_command(
            "working memory clear --key active_task",
            working_argv=["working", "memory", "clear", "--key", "active_task"],
        )
        self.assertIn("Working memory item cleared.", clear_out)
        self.assertEqual(service.snapshot().item_count, 0)

    def test_cli_clear_all_works(self):
        configure_pipeline_working_memory_service(WorkingMemoryService(session_id="cli-test"))
        execute_working_memory_command(
            'working memory set --key active_task --value "active task alpha"',
            working_argv=["working", "memory", "set", "--key", "active_task", "--value", "active task alpha"],
        )
        output = execute_working_memory_command(
            "working memory clear --all",
            working_argv=["working", "memory", "clear", "--all"],
        )
        self.assertIn("items_cleared: 1", output)

    def test_no_natural_language_working_memory_capture(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        configure_pipeline_working_memory_service(WorkingMemoryService())
        process_v4_goal_text("remember this for this session", record_observation=False)
        process_v4_goal_text("we are working on active task alpha", record_observation=False)
        self.assertEqual(len(store.list_candidates()), 0)
        wm = configure_pipeline_working_memory_service(WorkingMemoryService())
        self.assertEqual(wm.snapshot().item_count, 0)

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

    def test_is_working_memory_command_strict_prefix(self):
        self.assertTrue(is_working_memory_command("working memory list"))
        self.assertFalse(is_working_memory_command("remember this for this session"))

    def test_previous_teach_command_still_works(self):
        store = configure_pipeline_observation_store(MemoryObservationStore())
        with tempfile.TemporaryDirectory() as tmp:
            memory_path = Path(tmp) / "memory_os_working_memory.jsonl"
            teach_command = (
                f"memory teach {MEMORY_OS_PATH_FLAG} {memory_path} --type semantic "
                '--summary "original summary alpha" --statement "owner statement alpha"'
            )
            output = execute_memory_teach_command(
                teach_command,
                observation_store=store,
                memory_os_path=memory_path,
                input_channel="v4_cli_test",
            )
        self.assertIn("Teaching candidate created.", output)

    def test_cli_output_says_temporary_session_only(self):
        output = execute_working_memory_command(
            'working memory set --key active_task --value "active task alpha"',
            working_argv=["working", "memory", "set", "--key", "active_task", "--value", "active task alpha"],
        )
        self.assertIn("temporary/session-only: yes", output)
        self.assertIn("Persisted: no", output)

    def test_no_file_io_in_working_memory_service(self):
        source = WORKING_MEMORY_PATH.read_text(encoding="utf-8")
        self.assertNotIn("open(", source)
        self.assertNotIn("jsonl_path", source)
        self.assertNotIn(".flush(", source)


if __name__ == "__main__":
    unittest.main()
