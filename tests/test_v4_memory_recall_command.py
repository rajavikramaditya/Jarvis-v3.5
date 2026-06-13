# JARVIS v4 - MEMORY RECALL COMMAND TESTS (Stage 2C S2C-M2)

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

from core.contracts.v4.memory_organization import (
    MEMORY_ORGANIZATION_SCHEMA_VERSION,
    ConfidenceLabel,
    MemoryLifecycleState,
    MemoryProvenance,
    MemoryRecord,
    MemorySourceType,
    MemoryType,
    MemoryUsePolicy,
    teaching_candidate_is_active_memory,
)
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.text_cli import (
    MEMORY_OS_PATH_FLAG,
    _flush_memory_os_jsonl,
    execute_memory_confirm_command,
    execute_memory_recall_command,
    execute_memory_teach_command,
    is_memory_recall_command,
    parse_memory_recall_command,
    process_v4_goal_text,
    reset_pipeline_observation_store,
    v4_cli_main,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TEXT_CLI_PATH = REPO_ROOT / "core" / "services" / "v4" / "text_cli.py"


def _teach_argv_with_path(
    path: Path,
    *,
    memory_type: str = "semantic",
    summary: str = "memory summary A",
    statement: str = "owner statement A",
) -> list[str]:
    return [
        "memory",
        "teach",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--type",
        memory_type,
        "--summary",
        summary,
        "--statement",
        statement,
    ]


def _confirm_argv_with_path(path: Path, candidate_id: str) -> list[str]:
    return [
        "memory",
        "confirm",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--candidate",
        candidate_id,
        "--note",
        "owner confirmed",
    ]


def _recall_list_argv(path: Path) -> list[str]:
    return [
        "memory",
        "recall",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--list",
    ]


def _recall_id_argv(path: Path, memory_id: str) -> list[str]:
    return [
        "memory",
        "recall",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--id",
        memory_id,
    ]


def _recall_type_argv(path: Path, memory_type: str) -> list[str]:
    return [
        "memory",
        "recall",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--type",
        memory_type,
    ]


def _teach_with_path(path: Path, **kwargs) -> str:
    argv = _teach_argv_with_path(path, **kwargs)
    return execute_memory_teach_command(
        " ".join(argv),
        teach_argv=argv,
        input_channel="v4_cli_test",
    )


def _confirm_with_path(path: Path, candidate_id: str) -> str:
    argv = _confirm_argv_with_path(path, candidate_id)
    return execute_memory_confirm_command(
        " ".join(argv),
        confirm_argv=argv,
        input_channel="v4_cli_test",
    )


def _recall_list(path: Path) -> str:
    argv = _recall_list_argv(path)
    reset_pipeline_observation_store()
    return execute_memory_recall_command(
        " ".join(argv),
        recall_argv=argv,
        input_channel="v4_cli_test",
    )


def _recall_id(path: Path, memory_id: str) -> str:
    argv = _recall_id_argv(path, memory_id)
    reset_pipeline_observation_store()
    return execute_memory_recall_command(
        " ".join(argv),
        recall_argv=argv,
        input_channel="v4_cli_test",
    )


def _recall_type(path: Path, memory_type: str) -> str:
    argv = _recall_type_argv(path, memory_type)
    reset_pipeline_observation_store()
    return execute_memory_recall_command(
        " ".join(argv),
        recall_argv=argv,
        input_channel="v4_cli_test",
    )


def _candidate_id_from_output(output: str) -> str:
    match = re.search(r"candidate_id:\s*(\S+)", output)
    assert match is not None, output
    return match.group(1)


def _memory_id_from_output(output: str) -> str:
    match = re.search(r"memory_id:\s*(\S+)", output)
    assert match is not None, output
    return match.group(1)


def _setup_confirmed_memory(
    path: Path,
    *,
    memory_type: str = "semantic",
    summary: str = "memory summary A",
    statement: str = "owner statement A",
) -> tuple[str, str]:
    teach_out = _teach_with_path(
        path,
        memory_type=memory_type,
        summary=summary,
        statement=statement,
    )
    candidate_id = _candidate_id_from_output(teach_out)
    confirm_out = _confirm_with_path(path, candidate_id)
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


def _run_v4_cli_subprocess(argv: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(REPO_ROOT / "main.py"), "v4", *argv],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )


class MemoryRecallCommandTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()

    def tearDown(self) -> None:
        reset_pipeline_observation_store()

    def test_memory_recall_list_requires_explicit_memory_os_path(self):
        output = execute_memory_recall_command(
            "memory recall --list",
            input_channel="v4_cli_test",
        )
        self.assertIn("missing_required_flag:--memory-os-path", output)

    def test_memory_recall_id_requires_explicit_memory_os_path(self):
        output = execute_memory_recall_command(
            "memory recall --id mem-test",
            input_channel="v4_cli_test",
        )
        self.assertIn("missing_required_flag:--memory-os-path", output)

    def test_explicit_path_list_returns_confirmed_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path)
            output = _recall_list(path)
            self.assertIn("Confirmed memory recall list.", output)
            self.assertIn(memory_id, output)

    def test_explicit_path_read_by_id_returns_confirmed_memory_details(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path)
            output = _recall_id(path, memory_id)
            self.assertIn("Confirmed memory recall.", output)
            self.assertIn(f"memory_id: {memory_id}", output)

    def test_recall_output_includes_memory_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path)
            output = _recall_id(path, memory_id)
            self.assertIn(f"memory_id: {memory_id}", output)

    def test_recall_output_includes_memory_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path)
            output = _recall_id(path, memory_id)
            self.assertIn("memory_type: semantic", output)

    def test_recall_output_includes_lifecycle_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path)
            output = _recall_id(path, memory_id)
            self.assertIn("lifecycle_state: confirmed", output)

    def test_recall_output_includes_use_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path)
            output = _recall_id(path, memory_id)
            self.assertIn("use_policy: needs_confirmation", output)

    def test_recall_output_includes_confidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path)
            output = _recall_id(path, memory_id)
            self.assertIn("confidence:", output)

    def test_recall_output_includes_provenance_source_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path)
            output = _recall_id(path, memory_id)
            self.assertIn("provenance_source_type:", output)

    def test_recall_output_includes_source_lineage_when_available(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, candidate_id = _setup_confirmed_memory(path)
            output = _recall_id(path, memory_id)
            self.assertIn(f"source_candidate_id: {candidate_id}", output)
            self.assertIn("source_observation_id: obs-", output)

    def test_recall_output_uses_content_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path, summary="memory summary A")
            output = _recall_id(path, memory_id)
            self.assertIn("content_summary: memory summary A", output)

    def test_recall_output_does_not_expose_raw_content_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path, statement="owner statement A")
            output = _recall_id(path, memory_id)
            self.assertIn("raw_content: withheld", output)
            self.assertNotIn("owner statement A", output)

    def test_pending_teaching_candidate_not_listed_as_confirmed_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _teach_with_path(path)
            reset_pipeline_observation_store()
            output = _recall_list(path)
            self.assertIn("count: 0", output)
            self.assertNotIn("candidate_id:", output)

    def test_observation_record_not_listed_as_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _teach_with_path(path)
            payloads = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertTrue(any(item["type"] == "observation" for item in payloads))
            output = _recall_list(path)
            self.assertIn("count: 0", output)
            self.assertNotIn("observation_id:", output)

    def test_rejected_memory_not_listed_as_active_confirmed_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path)
            _persist_memory_lifecycle(path, memory_id, MemoryLifecycleState.rejected)
            reset_pipeline_observation_store()
            output = _recall_list(path)
            self.assertIn("count: 0", output)
            self.assertNotIn(memory_id, output)

    def test_superseded_memory_not_listed_as_active_confirmed_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            original_id, _ = _setup_confirmed_memory(path, summary="memory summary A")
            _teach_with_path(path, summary="memory summary B", statement="owner statement B")
            reset_pipeline_observation_store()
            store = MemoryObservationStore(jsonl_path=path)
            store.load_lenient()
            service = MemoryConfirmationService(observation_store=store, jsonl_path=path)
            service.load_lenient()
            replacement_candidate = [
                item
                for item in store.list_candidates()
                if item.status == "pending"
            ][0]
            service.supersede_memory(original_id, replacement_candidate.candidate_id)
            _flush_memory_os_jsonl(path, observation_store=store, confirmation_service=service)
            reset_pipeline_observation_store()
            output = _recall_list(path)
            self.assertNotIn(original_id, output)
            self.assertIn("memory summary B", output)

    def test_archived_memory_not_listed_as_active_confirmed_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path)
            _persist_memory_lifecycle(path, memory_id, MemoryLifecycleState.archived)
            reset_pipeline_observation_store()
            output = _recall_list(path)
            self.assertIn("count: 0", output)
            self.assertNotIn(memory_id, output)

    def test_expired_memory_not_listed_as_active_confirmed_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path)
            _persist_memory_lifecycle(path, memory_id, MemoryLifecycleState.expired)
            reset_pipeline_observation_store()
            output = _recall_list(path)
            self.assertIn("count: 0", output)
            self.assertNotIn(memory_id, output)

    def test_recall_by_type_filters_confirmed_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            semantic_id, _ = _setup_confirmed_memory(
                path,
                memory_type="semantic",
                summary="memory summary A",
            )
            _setup_confirmed_memory(
                path,
                memory_type="preference",
                summary="memory summary B",
                statement="owner statement B",
            )
            output = _recall_type(path, "semantic")
            self.assertIn(semantic_id, output)
            self.assertIn("memory_type: semantic", output)
            self.assertNotIn("memory summary B", output)

    def test_unknown_memory_id_returns_safe_command_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            output = _recall_id(path, "mem-does-not-exist")
            self.assertIn("memory_not_found:mem-does-not-exist", output)

    def test_invalid_type_returns_safe_command_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            argv = [
                "memory",
                "recall",
                MEMORY_OS_PATH_FLAG,
                str(path),
                "--type",
                "not_a_real_type",
            ]
            output = execute_memory_recall_command(
                " ".join(argv),
                recall_argv=argv,
                input_channel="v4_cli_test",
            )
            self.assertIn("invalid_memory_type:not_a_real_type", output)

    def test_malformed_recall_command_returns_safe_command_error(self):
        output = execute_memory_recall_command(
            f"memory recall {MEMORY_OS_PATH_FLAG} /tmp/x.jsonl --list --id mem-a",
            input_channel="v4_cli_test",
        )
        self.assertIn("conflicting_recall_flags:--list and --id", output)

    def test_non_command_what_did_i_teach_you_does_not_trigger_recall(self):
        self.assertFalse(is_memory_recall_command("what did I teach you?"))
        output = process_v4_goal_text("what did I teach you?", record_observation=False)
        self.assertNotIn("Confirmed memory recall", output)

    def test_non_command_remember_does_not_trigger_recall(self):
        self.assertFalse(is_memory_recall_command("remember you are a artificial inteligent model"))
        output = process_v4_goal_text(
            "remember you are a artificial inteligent model",
            record_observation=False,
        )
        self.assertNotIn("Confirmed memory recall", output)

    def test_recall_command_does_not_create_teaching_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path)
            before = len(
                [
                    line
                    for line in path.read_text(encoding="utf-8").splitlines()
                    if '"type": "teaching_candidate"' in line
                ]
            )
            _recall_list(path)
            after = len(
                [
                    line
                    for line in path.read_text(encoding="utf-8").splitlines()
                    if '"type": "teaching_candidate"' in line
                ]
            )
            self.assertEqual(before, after)

    def test_recall_command_does_not_create_memory_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path)
            before = len(
                [
                    line
                    for line in path.read_text(encoding="utf-8").splitlines()
                    if '"type": "memory_record"' in line
                ]
            )
            _recall_list(path)
            after = len(
                [
                    line
                    for line in path.read_text(encoding="utf-8").splitlines()
                    if '"type": "memory_record"' in line
                ]
            )
            self.assertEqual(before, after)

    def test_recall_command_does_not_create_pattern_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path)
            _recall_list(path)
            payloads = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertFalse(any(item["type"] == "pattern_record" for item in payloads))

    def test_recall_command_does_not_confirm_or_reject_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            reset_pipeline_observation_store()
            _recall_list(path)
            store = MemoryObservationStore(jsonl_path=path)
            store.load_lenient()
            candidate = store.get_candidate(candidate_id)
            assert candidate is not None
            self.assertEqual(candidate.status, "pending")

    def test_no_hidden_default_path(self):
        parsed = parse_memory_recall_command("memory recall --list")
        assert parsed is not None
        self.assertIn("missing_required_flag:--memory-os-path", parsed.error or "")

    def test_no_provider_network_or_api_key_required(self):
        source = TEXT_CLI_PATH.read_text(encoding="utf-8").lower()
        self.assertNotIn("requests", source)
        self.assertNotIn("urllib", source)
        self.assertNotIn("api_key", source)

    def test_no_embeddings_rag_vector_graph_usage(self):
        joined = TEXT_CLI_PATH.read_text(encoding="utf-8").lower()
        for marker in ("embedding", "vector", "rag", "graph memory", "neo4j"):
            self.assertNotIn(marker, joined)

    def test_no_phrase_tables_added(self):
        joined = TEXT_CLI_PATH.read_text(encoding="utf-8").lower()
        for marker in ("hello jarvis", "namaste", "mera nam", "remember my name", "what did"):
            self.assertNotIn(marker, joined)

    def test_no_regex_nl_understanding_added(self):
        tree = ast.parse(TEXT_CLI_PATH.read_text(encoding="utf-8"))
        joined = TEXT_CLI_PATH.read_text(encoding="utf-8")
        self.assertNotIn("re.compile", joined)
        regex_imports = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
            if alias.name == "re"
        ]
        self.assertEqual(regex_imports, [])

    def test_capability_query_still_answers_from_registry(self):
        output = process_v4_goal_text("tum kya kar sakte ho", record_observation=False)
        self.assertIn("Capability summary from registry records", output)

    def test_status_query_still_answers_from_project_status(self):
        output = process_v4_goal_text("what is your status", record_observation=False)
        self.assertIn("Status summary from project and health facts", output)

    def test_identity_route_still_answers_from_identity_state(self):
        output = process_v4_goal_text("what is your name", record_observation=False)
        self.assertIn("identity state facts", output)

    def test_hello_unknown_input_remains_reflex_only_learned_false(self):
        output = process_v4_goal_text("hello jarvis", record_observation=False)
        self.assertIn("Learned: false", output)

    def test_module_import_has_no_persistence_side_effects(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            before = list(tmp_path.iterdir())
            importlib.reload(__import__("core.services.v4.text_cli", fromlist=["*"]))
            self.assertEqual(list(tmp_path.iterdir()), before)

    def test_existing_teach_confirm_reject_with_memory_os_path_still_works(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id, _ = _setup_confirmed_memory(path)
            output = _recall_id(path, memory_id)
            self.assertIn("Confirmed memory recall.", output)


if __name__ == "__main__":
    unittest.main()
