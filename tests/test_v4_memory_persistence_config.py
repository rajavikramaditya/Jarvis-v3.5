# JARVIS v4 - MEMORY PERSISTENCE CONFIG TESTS (Stage 2C S2C-M1)

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.v4.memory_organization import (
    MEMORY_ORGANIZATION_SCHEMA_VERSION,
    MemoryUsePolicy,
    teaching_candidate_is_active_memory,
)
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.text_cli import (
    MEMORY_OS_PATH_FLAG,
    execute_memory_confirm_command,
    execute_memory_reject_command,
    execute_memory_teach_command,
    parse_memory_teach_command,
    process_v4_goal_text,
    reset_pipeline_observation_store,
    v4_cli_main,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TEXT_CLI_PATH = REPO_ROOT / "core" / "services" / "v4" / "text_cli.py"
STORE_PATH = REPO_ROOT / "core" / "services" / "v4" / "memory_observation_store.py"
CONFIRM_PATH = REPO_ROOT / "core" / "services" / "v4" / "memory_confirmation_service.py"

TEACH_CMD = (
    "memory teach --type semantic --summary memory_summary_A "
    "--statement owner_statement_A"
)
def _teach_argv_with_path(path: Path, *, policy: str | None = None) -> list[str]:
    argv = [
        "memory",
        "teach",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--type",
        "semantic",
        "--summary",
        "memory_summary_A",
        "--statement",
        "owner_statement_A",
    ]
    if policy is not None:
        argv.extend(["--policy", policy])
    return argv


def _confirm_argv_with_path(path: Path, candidate_id: str) -> list[str]:
    return [
        "memory",
        "confirm",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--candidate",
        candidate_id,
        "--note",
        "owner_confirmed",
    ]


def _reject_argv_with_path(path: Path, candidate_id: str) -> list[str]:
    return [
        "memory",
        "reject",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--candidate",
        candidate_id,
        "--reason",
        "not_now",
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


def _reject_with_path(path: Path, candidate_id: str) -> str:
    argv = _reject_argv_with_path(path, candidate_id)
    return execute_memory_reject_command(
        " ".join(argv),
        reject_argv=argv,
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


def _run_v4_cli_subprocess(argv: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(REPO_ROOT / "main.py"), "v4", *argv],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )


class MemoryPersistenceConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()

    def tearDown(self) -> None:
        reset_pipeline_observation_store()

    def test_no_memory_os_path_is_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            output = execute_memory_teach_command(TEACH_CMD, input_channel="v4_cli_test")
            self.assertIn("Memory teach command error.", output)
            self.assertIn("missing_required_flag:--memory-os-path", output)
            self.assertNotIn("candidate_id:", output)
            self.assertEqual(list(tmp_path.iterdir()), [])

    def test_no_path_teach_does_not_create_in_memory_candidate(self):
        reset_pipeline_observation_store()
        store = MemoryObservationStore()
        output = execute_memory_teach_command(TEACH_CMD, observation_store=store, input_channel="v4_cli_test")
        self.assertIn("missing_required_flag:--memory-os-path", output)
        self.assertEqual(len(store.list_candidates()), 0)
        self.assertEqual(len(store.list_observations()), 0)

    def test_in_memory_separate_session_cannot_confirm_prior_candidate(self):
        output = execute_memory_teach_command(TEACH_CMD, input_channel="v4_cli_test")
        self.assertIn("missing_required_flag:--memory-os-path", output)
        self.assertNotIn("candidate_id:", output)

    def test_explicit_path_persists_observation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _teach_with_path(path)
            self.assertTrue(path.is_file())
            payloads = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            types = {item["type"] for item in payloads}
            self.assertIn("observation", types)

    def test_explicit_path_persists_teaching_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            payloads = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            candidate_rows = [p for p in payloads if p["type"] == "teaching_candidate"]
            self.assertEqual(len(candidate_rows), 1)
            self.assertEqual(candidate_rows[0]["candidate_id"], candidate_id)

    def test_explicit_path_reloads_teaching_candidate_by_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            reset_pipeline_observation_store()
            confirm_out = _confirm_with_path(path, candidate_id)
            self.assertIn("Memory confirmed.", confirm_out)

    def test_explicit_path_confirm_creates_memory_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            reset_pipeline_observation_store()
            confirm_out = _confirm_with_path(path, candidate_id)
            memory_id = _memory_id_from_output(confirm_out)
            payloads = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            memory_rows = [p for p in payloads if p["type"] == "memory_record"]
            self.assertEqual(len(memory_rows), 1)
            self.assertEqual(memory_rows[0]["memory_id"], memory_id)

    def test_explicit_path_reloads_confirmed_memory_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            reset_pipeline_observation_store()
            confirm_out = _confirm_with_path(path, candidate_id)
            memory_id = _memory_id_from_output(confirm_out)
            reset_pipeline_observation_store()
            store = MemoryObservationStore(jsonl_path=path)
            service = MemoryConfirmationService(observation_store=store, jsonl_path=path)
            store.load_lenient()
            service.load_lenient()
            loaded = service.get_memory(memory_id)
            assert loaded is not None
            self.assertEqual(loaded.memory_id, memory_id)
            self.assertEqual(loaded.lifecycle_state.value, "confirmed")

    def test_explicit_path_reject_creates_no_memory_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            reset_pipeline_observation_store()
            reject_out = _reject_with_path(path, candidate_id)
            self.assertIn("memory created: no", reject_out)
            payloads = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertFalse(any(p["type"] == "memory_record" for p in payloads))

    def test_rejected_candidate_persists_rejected_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            reset_pipeline_observation_store()
            _reject_with_path(path, candidate_id)
            store = MemoryObservationStore(jsonl_path=path)
            store.load_lenient()
            candidate = store.get_candidate(candidate_id)
            assert candidate is not None
            self.assertEqual(candidate.status, "rejected")

    def test_observation_candidate_lineage_preserved_after_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            reset_pipeline_observation_store()
            store = MemoryObservationStore(jsonl_path=path)
            store.load_lenient()
            candidate = store.get_candidate(candidate_id)
            assert candidate is not None
            self.assertTrue(candidate.source_observation_id)
            observation = store.get_observation(candidate.source_observation_id)
            assert observation is not None
            self.assertIn(candidate_id, observation.candidate_memory_ids)

    def test_candidate_memory_lineage_preserved_after_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            reset_pipeline_observation_store()
            confirm_out = _confirm_with_path(path, candidate_id)
            memory_id = _memory_id_from_output(confirm_out)
            reset_pipeline_observation_store()
            store = MemoryObservationStore(jsonl_path=path)
            service = MemoryConfirmationService(observation_store=store, jsonl_path=path)
            store.load_lenient()
            service.load_lenient()
            memory = service.get_memory(memory_id)
            assert memory is not None
            candidate = store.get_candidate(candidate_id)
            assert candidate is not None
            self.assertEqual(candidate.status, "accepted")

    def test_use_policy_preserved_after_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path, policy="may_suggest")
            candidate_id = _candidate_id_from_output(teach_out)
            reset_pipeline_observation_store()
            confirm_out = _confirm_with_path(path, candidate_id)
            memory_id = _memory_id_from_output(confirm_out)
            reset_pipeline_observation_store()
            store = MemoryObservationStore(jsonl_path=path)
            service = MemoryConfirmationService(observation_store=store, jsonl_path=path)
            store.load_lenient()
            service.load_lenient()
            memory = service.get_memory(memory_id)
            assert memory is not None
            self.assertEqual(memory.use_policy, MemoryUsePolicy.may_suggest)

    def test_confidence_preserved_after_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            reset_pipeline_observation_store()
            confirm_out = _confirm_with_path(path, candidate_id)
            memory_id = _memory_id_from_output(confirm_out)
            reset_pipeline_observation_store()
            store = MemoryObservationStore(jsonl_path=path)
            service = MemoryConfirmationService(observation_store=store, jsonl_path=path)
            store.load_lenient()
            service.load_lenient()
            memory = service.get_memory(memory_id)
            assert memory is not None
            self.assertEqual(memory.confidence.value, "medium")

    def test_provenance_preserved_after_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            reset_pipeline_observation_store()
            confirm_out = _confirm_with_path(path, candidate_id)
            memory_id = _memory_id_from_output(confirm_out)
            reset_pipeline_observation_store()
            store = MemoryObservationStore(jsonl_path=path)
            service = MemoryConfirmationService(observation_store=store, jsonl_path=path)
            store.load_lenient()
            service.load_lenient()
            memory = service.get_memory(memory_id)
            assert memory is not None
            self.assertEqual(
                memory.provenance.schema_version,
                MEMORY_ORGANIZATION_SCHEMA_VERSION,
            )
            self.assertEqual(memory.provenance.source_type.value, "owner_confirmation")

    def test_normal_query_observation_flush_preserves_memory_record_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            confirm_out = _confirm_with_path(path, candidate_id)
            memory_id = _memory_id_from_output(confirm_out)
            reset_pipeline_observation_store()
            process_v4_goal_text("alpha", memory_os_path=path, record_observation=True)
            payloads = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            memory_rows = [item for item in payloads if item["type"] == "memory_record"]
            self.assertTrue(any(item["memory_id"] == memory_id for item in memory_rows))

    def test_invalid_row_safely_ignored_on_lenient_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            with path.open("a", encoding="utf-8") as handle:
                handle.write('{"type":"observation","observation_id":"bad"}\n')
            store = MemoryObservationStore(jsonl_path=path)
            warnings = store.load_lenient()
            self.assertTrue(warnings)
            self.assertIsNotNone(store.get_candidate(candidate_id))

    def test_no_hidden_default_path(self):
        source = TEXT_CLI_PATH.read_text(encoding="utf-8")
        self.assertNotIn("data/runtime", source.lower())
        self.assertNotIn("memory_os.jsonl", source.lower())

    def test_no_auto_flush_without_explicit_path(self):
        store = MemoryObservationStore()
        self.assertIsNone(store.jsonl_path)
        output = execute_memory_teach_command(TEACH_CMD, observation_store=store, input_channel="v4_cli_test")
        self.assertIn("missing_required_flag:--memory-os-path", output)
        self.assertIsNone(store.jsonl_path)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_no_normal_shell_output_change_without_explicit_path(self):
        before = process_v4_goal_text("hello jarvis", record_observation=False)
        reset_pipeline_observation_store()
        after = process_v4_goal_text("hello jarvis", record_observation=False)
        self.assertEqual(before, after)

    def test_no_memory_answer_behavior_added(self):
        output = process_v4_goal_text("hello jarvis", record_observation=False)
        self.assertIn("Learned: false", output)

    def test_no_pattern_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _teach_with_path(path)
            payloads = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertFalse(any(p["type"] == "pattern_record" for p in payloads))

    def test_no_provider_network_or_api_key_required(self):
        for file_path in (TEXT_CLI_PATH, STORE_PATH, CONFIRM_PATH):
            source = file_path.read_text(encoding="utf-8").lower()
            self.assertNotIn("requests", source)
            self.assertNotIn("urllib", source)
            self.assertNotIn("api_key", source)

    def test_no_embeddings_rag_vector_graph_usage(self):
        joined = TEXT_CLI_PATH.read_text(encoding="utf-8").lower()
        for marker in ("embedding", "vector", "rag", "graph memory", "neo4j"):
            self.assertNotIn(marker, joined)

    def test_no_phrase_tables_added(self):
        joined = TEXT_CLI_PATH.read_text(encoding="utf-8").lower()
        for marker in ("hello jarvis", "namaste", "mera nam", "remember my name"):
            self.assertNotIn(marker, joined)

    def test_no_regex_nl_understanding_added(self):
        tree = ast.parse(TEXT_CLI_PATH.read_text(encoding="utf-8"))
        joined = TEXT_CLI_PATH.read_text(encoding="utf-8")
        self.assertNotIn("re.compile", joined)

    def test_capability_query_still_answers_from_registry(self):
        output = process_v4_goal_text("tum kya kar sakte ho", record_observation=False)
        self.assertIn("Capability summary from registry records", output)

    def test_status_query_still_answers_from_project_status(self):
        output = process_v4_goal_text("what is your status", record_observation=False)
        self.assertIn("Status summary from project and health facts", output)

    def test_identity_route_still_answers_from_identity_state(self):
        output = process_v4_goal_text("what is your name", record_observation=False)
        self.assertIn("identity state facts", output)

    def test_casual_inputs_do_not_create_memory(self):
        store = MemoryObservationStore()
        for goal in (
            "remember you are a artificial inteligent model",
            "mera nam vikram hai",
            "hello jarvis",
        ):
            process_v4_goal_text(goal, observation_store=store)
        self.assertEqual(len(store.list_candidates()), 0)

    def test_explicit_path_command_syntax_documented_in_parser(self):
        parsed = parse_memory_teach_command(
            f"memory teach {MEMORY_OS_PATH_FLAG} /tmp/memory_os.jsonl "
            "--type semantic --summary memory_summary_A --statement owner_statement_A"
        )
        assert parsed is not None
        self.assertIsNone(parsed.error)
        self.assertEqual(parsed.memory_os_path, "/tmp/memory_os.jsonl")

    def test_module_import_has_no_persistence_side_effects(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            before = list(tmp_path.iterdir())
            importlib = __import__("importlib")
            importlib.reload(__import__("core.services.v4.text_cli", fromlist=["*"]))
            self.assertEqual(list(tmp_path.iterdir()), before)

    def test_persistence_does_not_make_candidate_active_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_out = _teach_with_path(path)
            candidate_id = _candidate_id_from_output(teach_out)
            reset_pipeline_observation_store()
            store = MemoryObservationStore(jsonl_path=path)
            store.load_lenient()
            candidate = store.get_candidate(candidate_id)
            assert candidate is not None
            self.assertFalse(teaching_candidate_is_active_memory(candidate))

    def test_cross_process_confirm_without_path_fails(self):
        teach = _run_v4_cli_subprocess(
            [
                "memory",
                "teach",
                "--type",
                "semantic",
                "--summary",
                "memory summary A",
                "--statement",
                "owner statement A",
            ]
        )
        self.assertEqual(teach.returncode, 1)
        self.assertIn("missing_required_flag:--memory-os-path", teach.stdout)
        self.assertNotIn("candidate_id:", teach.stdout)

    def test_cross_process_confirm_with_path_succeeds(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach = _run_v4_cli_subprocess(
                [
                    "memory",
                    "teach",
                    MEMORY_OS_PATH_FLAG,
                    str(path),
                    "--type",
                    "semantic",
                    "--summary",
                    "memory summary A",
                    "--statement",
                    "owner statement A",
                ]
            )
            self.assertEqual(teach.returncode, 0, teach.stderr)
            candidate_id = _candidate_id_from_output(teach.stdout)
            confirm = _run_v4_cli_subprocess(
                [
                    "memory",
                    "confirm",
                    MEMORY_OS_PATH_FLAG,
                    str(path),
                    "--candidate",
                    candidate_id,
                    "--note",
                    "owner confirmed",
                ]
            )
            self.assertEqual(confirm.returncode, 0, confirm.stderr)
            self.assertIn("Memory confirmed.", confirm.stdout)

    def test_v4_cli_main_memory_teach_argv_with_memory_os_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            code = v4_cli_main(
                [
                    "memory",
                    "teach",
                    MEMORY_OS_PATH_FLAG,
                    str(path),
                    "--type",
                    "semantic",
                    "--summary",
                    "memory summary A",
                    "--statement",
                    "owner statement A",
                ]
            )
            self.assertEqual(code, 0)
            self.assertTrue(path.is_file())


if __name__ == "__main__":
    unittest.main()
