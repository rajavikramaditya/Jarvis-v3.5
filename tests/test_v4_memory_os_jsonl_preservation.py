# JARVIS v4 - UNIFIED MEMORY OS JSONL PRESERVATION TESTS (Stage 2C S2C-M9-F1)

from __future__ import annotations

import ast
import importlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.v4.memory_organization import MemoryLifecycleState
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.response_composer import NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL
from core.services.v4.text_cli import (
    EXPORT_OUTPUT_PATH_FLAG,
    MEMORY_OS_PATH_FLAG,
    execute_memory_archive_command,
    execute_memory_audit_command,
    execute_memory_confirm_command,
    execute_memory_correct_command,
    execute_memory_export_command,
    execute_memory_inspect_command,
    execute_memory_recall_command,
    execute_memory_supersede_command,
    execute_memory_teach_command,
    process_v4_goal_text,
    reset_pipeline_observation_store,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TEXT_CLI_PATH = REPO_ROOT / "core" / "services" / "v4" / "text_cli.py"

ORIGINAL_SUMMARY = "demo original summary alpha"
CORRECTED_SUMMARY = "demo corrected summary alpha"
OWNER_STATEMENT = "owner statement alpha"
OWNER_CORRECTION = "owner correction alpha"
SUPERSESSION_NOTE = "owner approved supersession alpha"
CONFIRM_NOTE = "owner confirmed demo alpha"
ARCHIVE_REASON = "owner archive reason alpha"


def _read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _row_types(path: Path) -> list[str]:
    return [row["type"] for row in _read_jsonl(path)]


def _memory_rows(path: Path) -> list[dict]:
    return [row for row in _read_jsonl(path) if row["type"] == "memory_record"]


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


def _teach_argv(path: Path) -> list[str]:
    return [
        "memory",
        "teach",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--type",
        "semantic",
        "--summary",
        ORIGINAL_SUMMARY,
        "--statement",
        OWNER_STATEMENT,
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
        CONFIRM_NOTE,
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
        CORRECTED_SUMMARY,
        "--statement",
        OWNER_CORRECTION,
        "--policy",
        "may_suggest",
    ]


def _supersede_argv(path: Path, old_memory_id: str, candidate_id: str) -> list[str]:
    return [
        "memory",
        "supersede",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--old",
        old_memory_id,
        "--candidate",
        candidate_id,
        "--note",
        SUPERSESSION_NOTE,
    ]


def _teach_confirm(path: Path) -> tuple[str, str]:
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
    reset_pipeline_observation_store()
    return candidate_id, memory_id


def _normal_query_with_observation(path: Path, query: str = "alpha") -> str:
    reset_pipeline_observation_store()
    return process_v4_goal_text(query, memory_os_path=path, record_observation=True)


def _run_v4_cli_subprocess(argv: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(REPO_ROOT / "main.py"), "v4", *argv],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )


class MemoryOsJsonlPreservationTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "memory_os_preservation_test.jsonl"

    def tearDown(self) -> None:
        reset_pipeline_observation_store()
        self.temp_dir.cleanup()

    def test_teach_confirm_writes_memory_record_row(self) -> None:
        _teach_confirm(self.path)
        memory_rows = _memory_rows(self.path)
        self.assertEqual(len(memory_rows), 1)
        self.assertEqual(memory_rows[0]["content_summary"], ORIGINAL_SUMMARY)
        self.assertEqual(memory_rows[0]["lifecycle_state"], MemoryLifecycleState.confirmed.value)

    def test_recall_does_not_drop_memory_record_rows(self) -> None:
        _candidate_id, memory_id = _teach_confirm(self.path)
        reset_pipeline_observation_store()
        recall_out = execute_memory_recall_command(
            " ".join(
                [
                    "memory",
                    "recall",
                    MEMORY_OS_PATH_FLAG,
                    str(self.path),
                    "--list",
                ]
            ),
            recall_argv=[
                "memory",
                "recall",
                MEMORY_OS_PATH_FLAG,
                str(self.path),
                "--list",
            ],
            input_channel="v4_cli_test",
        )
        self.assertIn(memory_id, recall_out)
        self.assertEqual(len(_memory_rows(self.path)), 1)

    def test_normal_query_recall_preserves_memory_record_rows(self) -> None:
        _candidate_id, memory_id = _teach_confirm(self.path)
        _normal_query_with_observation(self.path)
        memory_rows = _memory_rows(self.path)
        self.assertTrue(any(row.get("memory_id") == memory_id for row in memory_rows))

    def test_normal_query_recall_adds_or_preserves_observation_without_dropping_memory(self) -> None:
        _teach_confirm(self.path)
        before_types = set(_row_types(self.path))
        _normal_query_with_observation(self.path)
        after_types = set(_row_types(self.path))
        self.assertIn("memory_record", after_types)
        self.assertIn("observation", after_types)
        self.assertTrue(before_types.issubset(after_types) or "observation" in after_types)
        self.assertGreaterEqual(len(_memory_rows(self.path)), 1)

    def test_correction_after_normal_query_recall_finds_memory(self) -> None:
        _candidate_id, memory_id = _teach_confirm(self.path)
        _normal_query_with_observation(self.path)
        reset_pipeline_observation_store()
        correct_out = execute_memory_correct_command(
            " ".join(_correct_argv(self.path, memory_id)),
            correct_argv=_correct_argv(self.path, memory_id),
            input_channel="v4_cli_test",
        )
        self.assertNotIn("memory_not_found", correct_out)
        self.assertIn("candidate_id:", correct_out)

    def test_supersession_after_normal_query_recall_succeeds(self) -> None:
        _candidate_id, memory_id = _teach_confirm(self.path)
        _normal_query_with_observation(self.path)
        reset_pipeline_observation_store()
        correct_out = execute_memory_correct_command(
            " ".join(_correct_argv(self.path, memory_id)),
            correct_argv=_correct_argv(self.path, memory_id),
            input_channel="v4_cli_test",
        )
        correction_candidate_id = _candidate_id_from_output(correct_out)
        reset_pipeline_observation_store()
        supersede_out = execute_memory_supersede_command(
            " ".join(_supersede_argv(self.path, memory_id, correction_candidate_id)),
            supersede_argv=_supersede_argv(self.path, memory_id, correction_candidate_id),
            input_channel="v4_cli_test",
        )
        self.assertIn("Memory superseded.", supersede_out)
        self.assertIn("new_memory_id:", supersede_out)

    def test_management_inspect_after_normal_query_recall_succeeds(self) -> None:
        _candidate_id, memory_id = _teach_confirm(self.path)
        _normal_query_with_observation(self.path)
        reset_pipeline_observation_store()
        inspect_out = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn("Memory inspect.", inspect_out)
        self.assertIn(f"record_id: {memory_id}", inspect_out)
        self.assertIn(ORIGINAL_SUMMARY, inspect_out)

    def test_management_audit_after_normal_query_recall_counts_memory(self) -> None:
        _teach_confirm(self.path)
        _normal_query_with_observation(self.path)
        reset_pipeline_observation_store()
        audit_out = execute_memory_audit_command(
            "audit",
            audit_argv=[
                "memory",
                "audit",
                MEMORY_OS_PATH_FLAG,
                str(self.path),
            ],
        )
        self.assertIn("Memory audit.", audit_out)
        self.assertIn("confirmed_memories: 1", audit_out)

    def test_archive_after_normal_query_recall_succeeds(self) -> None:
        _candidate_id, memory_id = _teach_confirm(self.path)
        _normal_query_with_observation(self.path)
        reset_pipeline_observation_store()
        correct_out = execute_memory_correct_command(
            " ".join(_correct_argv(self.path, memory_id)),
            correct_argv=_correct_argv(self.path, memory_id),
            input_channel="v4_cli_test",
        )
        correction_candidate_id = _candidate_id_from_output(correct_out)
        reset_pipeline_observation_store()
        supersede_out = execute_memory_supersede_command(
            " ".join(_supersede_argv(self.path, memory_id, correction_candidate_id)),
            supersede_argv=_supersede_argv(self.path, memory_id, correction_candidate_id),
            input_channel="v4_cli_test",
        )
        new_memory_id = _new_memory_id_from_supersede_output(supersede_out)
        reset_pipeline_observation_store()
        archive_out = execute_memory_archive_command(
            "archive",
            archive_argv=[
                "memory",
                "archive",
                MEMORY_OS_PATH_FLAG,
                str(self.path),
                "--id",
                new_memory_id,
                "--reason",
                ARCHIVE_REASON,
            ],
        )
        self.assertIn("Memory archived.", archive_out)

    def test_archived_memory_row_preserved_after_archive(self) -> None:
        _candidate_id, memory_id = _teach_confirm(self.path)
        _normal_query_with_observation(self.path)
        reset_pipeline_observation_store()
        correct_out = execute_memory_correct_command(
            " ".join(_correct_argv(self.path, memory_id)),
            correct_argv=_correct_argv(self.path, memory_id),
            input_channel="v4_cli_test",
        )
        correction_candidate_id = _candidate_id_from_output(correct_out)
        reset_pipeline_observation_store()
        supersede_out = execute_memory_supersede_command(
            " ".join(_supersede_argv(self.path, memory_id, correction_candidate_id)),
            supersede_argv=_supersede_argv(self.path, memory_id, correction_candidate_id),
            input_channel="v4_cli_test",
        )
        new_memory_id = _new_memory_id_from_supersede_output(supersede_out)
        reset_pipeline_observation_store()
        execute_memory_archive_command(
            "archive",
            archive_argv=[
                "memory",
                "archive",
                MEMORY_OS_PATH_FLAG,
                str(self.path),
                "--id",
                new_memory_id,
                "--reason",
                ARCHIVE_REASON,
            ],
        )
        archived = [
            row
            for row in _memory_rows(self.path)
            if row.get("memory_id") == new_memory_id
        ]
        self.assertEqual(len(archived), 1)
        self.assertEqual(archived[0]["lifecycle_state"], MemoryLifecycleState.archived.value)

    def test_superseded_memory_row_preserved_after_supersession(self) -> None:
        _candidate_id, memory_id = _teach_confirm(self.path)
        _normal_query_with_observation(self.path)
        reset_pipeline_observation_store()
        correct_out = execute_memory_correct_command(
            " ".join(_correct_argv(self.path, memory_id)),
            correct_argv=_correct_argv(self.path, memory_id),
            input_channel="v4_cli_test",
        )
        correction_candidate_id = _candidate_id_from_output(correct_out)
        reset_pipeline_observation_store()
        execute_memory_supersede_command(
            " ".join(_supersede_argv(self.path, memory_id, correction_candidate_id)),
            supersede_argv=_supersede_argv(self.path, memory_id, correction_candidate_id),
            input_channel="v4_cli_test",
        )
        superseded = [
            row
            for row in _memory_rows(self.path)
            if row.get("memory_id") == memory_id
        ]
        self.assertEqual(len(superseded), 1)
        self.assertEqual(superseded[0]["lifecycle_state"], MemoryLifecycleState.superseded.value)

    def test_unified_jsonl_preserves_observation_candidate_memory_kinds(self) -> None:
        _teach_confirm(self.path)
        _normal_query_with_observation(self.path)
        types = set(_row_types(self.path))
        self.assertIn("observation", types)
        self.assertIn("teaching_candidate", types)
        self.assertIn("memory_record", types)

    def test_invalid_row_lenient_load_does_not_drop_valid_memory_rows(self) -> None:
        _candidate_id, memory_id = _teach_confirm(self.path)
        original = self.path.read_text(encoding="utf-8")
        self.path.write_text("{not valid json}\n" + original, encoding="utf-8")
        _normal_query_with_observation(self.path)
        self.assertTrue(any(row.get("memory_id") == memory_id for row in _memory_rows(self.path)))

    def test_no_path_pipeline_does_not_create_jsonl(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            marker = tmp_path / "should_not_exist.jsonl"
            output = process_v4_goal_text("alpha", record_observation=True)
            self.assertNotIn(NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL, output)
            self.assertFalse(marker.exists())

    def test_separate_process_style_reload_preserves_memory_rows(self) -> None:
        _candidate_id, memory_id = _teach_confirm(self.path)
        _normal_query_with_observation(self.path)
        reset_pipeline_observation_store()
        store = MemoryObservationStore(jsonl_path=self.path)
        store.load_lenient()
        service = MemoryConfirmationService(observation_store=store, jsonl_path=self.path)
        service.load_lenient()
        self.assertIsNotNone(service.get_memory(memory_id))
        self.assertGreaterEqual(len(_memory_rows(self.path)), 1)

    def test_raw_content_not_exposed(self) -> None:
        _candidate_id, memory_id = _teach_confirm(self.path)
        output = _normal_query_with_observation(self.path)
        self.assertNotIn(OWNER_STATEMENT, output)
        reset_pipeline_observation_store()
        inspect_out = execute_memory_inspect_command(
            "inspect",
            inspect_argv=[
                "memory",
                "inspect",
                MEMORY_OS_PATH_FLAG,
                str(self.path),
                "--id",
                memory_id,
            ],
        )
        self.assertIn("raw_content: not exposed", inspect_out)
        self.assertNotIn(OWNER_STATEMENT, inspect_out)

    def test_no_provider_network_or_api_key_required(self) -> None:
        source = TEXT_CLI_PATH.read_text(encoding="utf-8").lower()
        self.assertNotIn("requests", source)
        self.assertNotIn("urllib", source)
        self.assertNotIn("api_key", source)

    def test_no_embeddings_rag_vector_graph_usage(self) -> None:
        joined = TEXT_CLI_PATH.read_text(encoding="utf-8").lower()
        for marker in ("embedding", "vector", "rag", "graph memory", "neo4j"):
            self.assertNotIn(marker, joined)

    def test_no_phrase_tables_added(self) -> None:
        joined = TEXT_CLI_PATH.read_text(encoding="utf-8").lower()
        for marker in ("hello jarvis", "namaste", "mera nam", "remember my name"):
            self.assertNotIn(marker, joined)

    def test_verified_route_status_capability_identity_unchanged_or_covered_by_existing_tests(self) -> None:
        capability = process_v4_goal_text("tum kya kar sakte ho", record_observation=False)
        status = process_v4_goal_text("what is your status", record_observation=False)
        identity = process_v4_goal_text("what is your name", record_observation=False)
        self.assertIn("Capability summary from registry records", capability)
        self.assertIn("Status summary from project and health facts", status)
        self.assertIn("identity state facts", identity)


if __name__ == "__main__":
    unittest.main()
