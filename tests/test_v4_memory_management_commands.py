# JARVIS v4 - MEMORY MANAGEMENT COMMANDS TESTS (Stage 2C S2C-M8)

from __future__ import annotations

import ast
import importlib
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.contracts.v4.memory_organization import MemoryLifecycleState, MemoryType
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_management_service import MemoryManagementService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.memory_retrieval_index import ConfirmedMemoryRetrievalIndex, MemoryRetrievalQuery
from core.services.v4.text_cli import (
    MEMORY_OS_PATH_FLAG,
    EXPORT_OUTPUT_PATH_FLAG,
    configure_pipeline_observation_store,
    execute_memory_archive_command,
    execute_memory_audit_command,
    execute_memory_candidates_command,
    execute_memory_confirm_command,
    execute_memory_correct_command,
    execute_memory_export_command,
    execute_memory_inspect_command,
    execute_memory_recall_command,
    execute_memory_teach_command,
    is_memory_archive_command,
    is_memory_audit_command,
    is_memory_candidates_command,
    is_memory_export_command,
    is_memory_inspect_command,
    parse_memory_archive_argv,
    parse_memory_audit_argv,
    parse_memory_candidates_argv,
    parse_memory_export_argv,
    parse_memory_inspect_argv,
    process_v4_goal_text,
    reset_pipeline_observation_store,
)
from core.services.v4.working_memory_service import WorkingMemoryService

REPO_ROOT = Path(__file__).resolve().parents[1]
TEXT_CLI_PATH = REPO_ROOT / "core" / "services" / "v4" / "text_cli.py"
MANAGEMENT_SERVICE_PATH = REPO_ROOT / "core" / "services" / "v4" / "memory_management_service.py"


def _teach_argv(
    path: Path,
    *,
    summary: str = "management summary alpha",
    statement: str = "owner statement alpha",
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
        "may_suggest",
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


def _correct_argv(path: Path, memory_id: str) -> list[str]:
    return [
        "memory",
        "correct",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--memory",
        memory_id,
        "--summary",
        "management corrected summary alpha",
        "--statement",
        "owner correction alpha",
        "--policy",
        "may_suggest",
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
    reset_pipeline_observation_store()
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
    return candidate_id, memory_id


class MemoryManagementCommandsTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.memory_path = Path(self.temp_dir.name) / "memory_os_management_test.jsonl"
        self.export_path = Path(self.temp_dir.name) / "memory_os_management_export.json"

    def tearDown(self) -> None:
        reset_pipeline_observation_store()
        self.temp_dir.cleanup()

    def test_memory_inspect_requires_memory_os_path(self) -> None:
        parsed = parse_memory_inspect_argv(["memory", "inspect", "--id", "mem-test"])
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.error, "missing_required_flag:--memory-os-path")

    def test_memory_inspect_requires_id(self) -> None:
        parsed = parse_memory_inspect_argv(
            ["memory", "inspect", MEMORY_OS_PATH_FLAG, str(self.memory_path)]
        )
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.error, "missing_required_flag:--id")

    def test_memory_inspect_confirmed_memory_succeeds(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        output = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn("Memory inspect.", output)
        self.assertIn(f"record_id: {memory_id}", output)
        self.assertIn("lifecycle_state: confirmed", output)

    def test_inspect_output_includes_memory_id(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        output = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn(f"record_id: {memory_id}", output)

    def test_inspect_output_includes_lifecycle_state(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        output = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn("lifecycle_state: confirmed", output)

    def test_inspect_output_includes_use_policy(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        output = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn("use_policy:", output)

    def test_inspect_output_includes_confidence(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        output = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn("confidence:", output)

    def test_inspect_output_includes_provenance_source_type(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        output = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn("provenance_source_type:", output)

    def test_inspect_output_includes_lineage_when_available(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        output = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn("source_candidate_id:", output)

    def test_inspect_output_uses_content_summary(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        output = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn("content_summary: management summary alpha", output)

    def test_inspect_output_does_not_expose_raw_content(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        output = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn("raw_content: not exposed", output)
        self.assertNotIn("owner statement alpha", output)

    def test_memory_candidates_list_requires_memory_os_path(self) -> None:
        parsed = parse_memory_candidates_argv(["memory", "candidates", "--list"])
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.error, "missing_required_flag:--memory-os-path")

    def test_candidates_list_includes_pending_teaching_candidate(self) -> None:
        execute_memory_teach_command(
            " ".join(_teach_argv(self.memory_path)),
            teach_argv=_teach_argv(self.memory_path),
            input_channel="v4_cli_test",
        )
        output = execute_memory_candidates_command(
            "candidates",
            candidates_argv=[
                "memory",
                "candidates",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--list",
            ],
        )
        self.assertIn("Teaching candidates list.", output)
        self.assertIn("status: pending", output)
        self.assertIn("management summary alpha", output)

    def test_candidates_list_includes_correction_candidate_marker(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        execute_memory_correct_command(
            " ".join(_correct_argv(self.memory_path, memory_id)),
            correct_argv=_correct_argv(self.memory_path, memory_id),
            input_channel="v4_cli_test",
        )
        output = execute_memory_candidates_command(
            "candidates",
            candidates_argv=[
                "memory",
                "candidates",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--list",
            ],
        )
        self.assertIn(f"correction_target_memory_id: {memory_id}", output)

    def test_candidates_list_does_not_label_candidate_as_confirmed_truth(self) -> None:
        execute_memory_teach_command(
            " ".join(_teach_argv(self.memory_path)),
            teach_argv=_teach_argv(self.memory_path),
            input_channel="v4_cli_test",
        )
        output = execute_memory_candidates_command(
            "candidates",
            candidates_argv=[
                "memory",
                "candidates",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--list",
            ],
        )
        self.assertIn("confirmed_truth: false", output)
        self.assertIn("Pending only; not confirmed truth.", output)

    def test_candidate_detail_by_id_works(self) -> None:
        teach_out = execute_memory_teach_command(
            " ".join(_teach_argv(self.memory_path)),
            teach_argv=_teach_argv(self.memory_path),
            input_channel="v4_cli_test",
        )
        candidate_id = _candidate_id_from_output(teach_out)
        output = execute_memory_candidates_command(
            "candidates",
            candidates_argv=[
                "memory",
                "candidates",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                candidate_id,
            ],
        )
        self.assertIn("Teaching candidate inspect.", output)
        self.assertIn(f"record_id: {candidate_id}", output)

    def test_memory_audit_requires_memory_os_path(self) -> None:
        parsed = parse_memory_audit_argv(["memory", "audit"])
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.error, "missing_required_flag:--memory-os-path")

    def test_audit_output_includes_observation_count(self) -> None:
        _setup_confirmed_memory(self.memory_path)
        output = execute_memory_audit_command(
            "audit",
            audit_argv=["memory", "audit", MEMORY_OS_PATH_FLAG, str(self.memory_path)],
        )
        self.assertIn("total_observations:", output)

    def test_audit_output_includes_candidate_count(self) -> None:
        _setup_confirmed_memory(self.memory_path)
        output = execute_memory_audit_command(
            "audit",
            audit_argv=["memory", "audit", MEMORY_OS_PATH_FLAG, str(self.memory_path)],
        )
        self.assertIn("total_candidates:", output)

    def test_audit_output_includes_memory_count(self) -> None:
        _setup_confirmed_memory(self.memory_path)
        output = execute_memory_audit_command(
            "audit",
            audit_argv=["memory", "audit", MEMORY_OS_PATH_FLAG, str(self.memory_path)],
        )
        self.assertIn("total_memories:", output)

    def test_audit_output_includes_lifecycle_counts(self) -> None:
        _setup_confirmed_memory(self.memory_path)
        output = execute_memory_audit_command(
            "audit",
            audit_argv=["memory", "audit", MEMORY_OS_PATH_FLAG, str(self.memory_path)],
        )
        self.assertIn("confirmed_memories:", output)
        self.assertIn("superseded_memories:", output)
        self.assertIn("archived_memories:", output)

    def test_audit_output_includes_active_recallable_count(self) -> None:
        _setup_confirmed_memory(self.memory_path)
        output = execute_memory_audit_command(
            "audit",
            audit_argv=["memory", "audit", MEMORY_OS_PATH_FLAG, str(self.memory_path)],
        )
        self.assertIn("active_recallable_memories:", output)

    def test_memory_export_requires_memory_os_path(self) -> None:
        parsed = parse_memory_export_argv(
            ["memory", "export", EXPORT_OUTPUT_PATH_FLAG, str(self.export_path)]
        )
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.error, "missing_required_flag:--memory-os-path")

    def test_memory_export_requires_output_path(self) -> None:
        parsed = parse_memory_export_argv(
            ["memory", "export", MEMORY_OS_PATH_FLAG, str(self.memory_path)]
        )
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.error, "missing_required_flag:--output-path")

    def test_export_writes_explicit_output_file_only(self) -> None:
        _setup_confirmed_memory(self.memory_path)
        execute_memory_export_command(
            "export",
            export_argv=[
                "memory",
                "export",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                EXPORT_OUTPUT_PATH_FLAG,
                str(self.export_path),
            ],
        )
        self.assertTrue(self.export_path.is_file())
        repo_export = REPO_ROOT / "memory_os_management_export.json"
        self.assertFalse(repo_export.exists())

    def test_export_output_is_parseable(self) -> None:
        _setup_confirmed_memory(self.memory_path)
        execute_memory_export_command(
            "export",
            export_argv=[
                "memory",
                "export",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                EXPORT_OUTPUT_PATH_FLAG,
                str(self.export_path),
            ],
        )
        payload = json.loads(self.export_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["export_type"], "memory_os_audit_snapshot")

    def test_export_output_includes_audit_summary(self) -> None:
        _setup_confirmed_memory(self.memory_path)
        execute_memory_export_command(
            "export",
            export_argv=[
                "memory",
                "export",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                EXPORT_OUTPUT_PATH_FLAG,
                str(self.export_path),
            ],
        )
        payload = json.loads(self.export_path.read_text(encoding="utf-8"))
        self.assertIn("audit", payload)
        self.assertIn("total_memories", payload["audit"])

    def test_export_output_includes_memory_candidate_metadata(self) -> None:
        _setup_confirmed_memory(self.memory_path)
        execute_memory_export_command(
            "export",
            export_argv=[
                "memory",
                "export",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                EXPORT_OUTPUT_PATH_FLAG,
                str(self.export_path),
            ],
        )
        payload = json.loads(self.export_path.read_text(encoding="utf-8"))
        self.assertTrue(payload["memories"])
        self.assertTrue(payload["candidates"])

    def test_export_output_does_not_expose_raw_content(self) -> None:
        _setup_confirmed_memory(self.memory_path)
        execute_memory_export_command(
            "export",
            export_argv=[
                "memory",
                "export",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                EXPORT_OUTPUT_PATH_FLAG,
                str(self.export_path),
            ],
        )
        payload = json.loads(self.export_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["memories"][0]["raw_content"], "withheld")
        self.assertNotIn("owner statement alpha", self.export_path.read_text(encoding="utf-8"))

    def test_memory_archive_requires_memory_os_path(self) -> None:
        parsed = parse_memory_archive_argv(
            ["memory", "archive", "--id", "mem-x", "--reason", "owner archive reason alpha"]
        )
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.error, "missing_required_flag:--memory-os-path")

    def test_memory_archive_requires_id(self) -> None:
        parsed = parse_memory_archive_argv(
            [
                "memory",
                "archive",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--reason",
                "owner archive reason alpha",
            ]
        )
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.error, "missing_required_flag:--id")

    def test_memory_archive_requires_reason(self) -> None:
        parsed = parse_memory_archive_argv(
            [
                "memory",
                "archive",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                "mem-x",
            ]
        )
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.error, "missing_required_flag:--reason")

    def test_archive_confirmed_memory_succeeds(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        output = execute_memory_archive_command(
            "archive",
            archive_argv=[
                "memory",
                "archive",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
                "--reason",
                "owner archive reason alpha",
            ],
        )
        self.assertIn("Memory archived.", output)
        self.assertIn("lifecycle_state: archived", output)

    def test_archived_memory_not_deleted(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        execute_memory_archive_command(
            "archive",
            archive_argv=[
                "memory",
                "archive",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
                "--reason",
                "owner archive reason alpha",
            ],
        )
        self.assertTrue(self.memory_path.is_file())
        inspect_out = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn("lifecycle_state: archived", inspect_out)

    def test_archived_memory_excluded_from_recall_list(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        execute_memory_archive_command(
            "archive",
            archive_argv=[
                "memory",
                "archive",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
                "--reason",
                "owner archive reason alpha",
            ],
        )
        recall_out = execute_memory_recall_command(
            "recall",
            recall_argv=[
                "memory",
                "recall",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--list",
            ],
        )
        self.assertIn("count: 0", recall_out)

    def test_archived_memory_excluded_from_retrieval_index(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        store = MemoryObservationStore(jsonl_path=self.memory_path)
        store.load_lenient()
        service = MemoryConfirmationService(observation_store=store, jsonl_path=self.memory_path)
        service.load_lenient()
        management = MemoryManagementService(store, service)
        management.archive_memory(memory_id, "owner archive reason alpha")
        index = ConfirmedMemoryRetrievalIndex(service.list_memories())
        results = index.search(MemoryRetrievalQuery(query_text="alpha"))
        self.assertEqual(len(results), 0)

    def test_archived_memory_excluded_from_normal_query_recall(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        execute_memory_archive_command(
            "archive",
            archive_argv=[
                "memory",
                "archive",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
                "--reason",
                "owner archive reason alpha",
            ],
        )
        reset_pipeline_observation_store()
        output = process_v4_goal_text(
            "alpha",
            record_observation=False,
            memory_os_path=str(self.memory_path),
        )
        self.assertNotIn("management summary alpha", output)

    def test_inspect_archived_memory_shows_archived_state(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        execute_memory_archive_command(
            "archive",
            archive_argv=[
                "memory",
                "archive",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
                "--reason",
                "owner archive reason alpha",
            ],
        )
        output = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn("lifecycle_state: archived", output)

    def test_invalid_memory_id_returns_safe_error(self) -> None:
        output = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                "mem-does-not-exist",
            ],
        )
        self.assertIn("Memory inspect command error.", output)
        self.assertIn("memory_not_found", output)

    def test_invalid_candidate_id_returns_safe_error(self) -> None:
        output = execute_memory_candidates_command(
            "candidates",
            candidates_argv=[
                "memory",
                "candidates",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                "cand-does-not-exist",
            ],
        )
        self.assertIn("Memory candidates command error.", output)
        self.assertIn("candidate_not_found", output)

    def test_natural_language_forget_this_does_not_archive(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        output = process_v4_goal_text("forget this", record_observation=False)
        self.assertNotIn("Memory archived.", output)
        recall_out = execute_memory_recall_command(
            "recall",
            recall_argv=[
                "memory",
                "recall",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--list",
            ],
        )
        self.assertIn(memory_id, recall_out)

    def test_natural_language_delete_this_memory_does_not_archive(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        output = process_v4_goal_text("delete this memory", record_observation=False)
        self.assertNotIn("Memory archived.", output)
        recall_out = execute_memory_recall_command(
            "recall",
            recall_argv=[
                "memory",
                "recall",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--list",
            ],
        )
        self.assertIn(memory_id, recall_out)

    def test_management_inspect_after_normal_query_recall_still_finds_memory(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        reset_pipeline_observation_store()
        process_v4_goal_text("alpha", memory_os_path=self.memory_path, record_observation=True)
        reset_pipeline_observation_store()
        output = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn("Memory inspect.", output)
        self.assertIn(f"record_id: {memory_id}", output)

    def test_no_hidden_default_path(self) -> None:
        parsed = parse_memory_audit_argv(["memory", "audit"])
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertIsNone(parsed.memory_os_path)

    def test_management_read_commands_do_not_create_memory_record(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        before = self.memory_path.read_text(encoding="utf-8").count('"type": "memory_record"')
        execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--id",
                memory_id,
            ],
        )
        execute_memory_audit_command(
            "audit",
            audit_argv=["memory", "audit", MEMORY_OS_PATH_FLAG, str(self.memory_path)],
        )
        after = self.memory_path.read_text(encoding="utf-8").count('"type": "memory_record"')
        self.assertEqual(before, after)

    def test_management_read_commands_do_not_create_teaching_candidate(self) -> None:
        _setup_confirmed_memory(self.memory_path)
        before = self.memory_path.read_text(encoding="utf-8").count('"type": "teaching_candidate"')
        execute_memory_candidates_command(
            "candidates",
            candidates_argv=[
                "memory",
                "candidates",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--list",
            ],
        )
        after = self.memory_path.read_text(encoding="utf-8").count('"type": "teaching_candidate"')
        self.assertEqual(before, after)

    def test_no_provider_network_required(self) -> None:
        importlib.import_module("core.services.v4.memory_management_service")

    def test_capability_route_unchanged(self) -> None:
        output = process_v4_goal_text("tum kya kar sakte ho", record_observation=False)
        self.assertIn("capability", output.lower())

    def test_status_route_unchanged(self) -> None:
        output = process_v4_goal_text("what is your status", record_observation=False)
        self.assertIn("status", output.lower())

    def test_identity_route_unchanged(self) -> None:
        output = process_v4_goal_text("who are you", record_observation=False)
        self.assertTrue(output)

    def test_hello_unknown_input_remains_reflex_only(self) -> None:
        output = process_v4_goal_text("hello jarvis", record_observation=False)
        self.assertIn("Learned: false", output)

    def test_previous_teach_confirm_still_work(self) -> None:
        _candidate_id, memory_id = _setup_confirmed_memory(self.memory_path)
        self.assertTrue(memory_id.startswith("mem-"))

    def test_working_memory_remains_temporary_non_persistent(self) -> None:
        from core.services.v4.text_cli import configure_pipeline_working_memory_service

        wm = configure_pipeline_working_memory_service(WorkingMemoryService())
        wm.put("active_task", "session note gamma")
        self.assertEqual(wm.snapshot().item_count, 1)
        self.assertFalse(is_memory_inspect_command("working memory list"))

    def test_management_command_prefix_recognition(self) -> None:
        self.assertTrue(is_memory_inspect_command("memory inspect --id mem-x"))
        self.assertTrue(is_memory_candidates_command("memory candidates --list"))
        self.assertTrue(is_memory_audit_command("memory audit"))
        self.assertTrue(is_memory_export_command("memory export --output-path /tmp/x.json"))
        self.assertTrue(is_memory_archive_command("memory archive --id mem-x --reason test"))

    def test_service_import_has_no_side_effects(self) -> None:
        with patch("builtins.open", side_effect=AssertionError("unexpected_open")):
            importlib.reload(
                importlib.import_module("core.services.v4.memory_management_service")
            )

    def test_anti_hardcode_management_service(self) -> None:
        source = MANAGEMENT_SERVICE_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        forbidden = ("hello", "namaste", "forget this", "delete this", "embeddings", "vector", "rag")
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                segment = ast.get_source_segment(source, node) or ""
                lowered = segment.lower()
                for word in forbidden:
                    self.assertNotIn(word, lowered, msg=f"{word} in {node.name}")

    def test_anti_hardcode_text_cli_management_segment(self) -> None:
        source = TEXT_CLI_PATH.read_text(encoding="utf-8")
        marker = "execute_memory_inspect_command"
        start = source.index(marker)
        segment = source[start : start + 12000].lower()
        for word in ("forget this", "delete this", "hello jarvis", "namaste"):
            self.assertNotIn(word, segment)


if __name__ == "__main__":
    unittest.main()
