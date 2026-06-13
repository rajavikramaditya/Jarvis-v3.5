# JARVIS v4 - MEMORY TEACH PATH ENFORCEMENT TESTS (Stage 2D S2D-M2)

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.text_cli import (
    MEMORY_OS_PATH_FLAG,
    execute_memory_confirm_command,
    execute_memory_recall_command,
    execute_memory_teach_command,
    process_v4_goal_text,
    reset_pipeline_observation_store,
    v4_cli_main,
)

REPO_ROOT = Path(__file__).resolve().parents[1]

TEACH_NO_PATH = (
    'memory teach --type semantic --summary "owner rule alpha" '
    '--statement "Owner says alpha rule."'
)

TEACH_NO_PATH_ARGV = [
    "memory",
    "teach",
    "--type",
    "semantic",
    "--summary",
    "owner rule alpha",
    "--statement",
    "Owner says alpha rule.",
]


def _candidate_id_from_output(output: str) -> str:
    match = re.search(r"candidate_id:\s*(\S+)", output)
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
        "owner rule alpha",
        "--statement",
        "Owner says alpha rule.",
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


class MemoryTeachPathEnforcementTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()
        self._temp_dir = tempfile.TemporaryDirectory()
        self.memory_path = Path(self._temp_dir.name) / "memory_os_teach_path.jsonl"

    def tearDown(self) -> None:
        reset_pipeline_observation_store()
        self._temp_dir.cleanup()

    def test_memory_teach_without_path_fails(self):
        output = execute_memory_teach_command(TEACH_NO_PATH, input_channel="v4_cli_test")
        self.assertIn("Memory teach command error.", output)
        self.assertIn("missing_required_flag:--memory-os-path", output)

    def test_no_path_failure_has_no_candidate_id(self):
        output = execute_memory_teach_command(TEACH_NO_PATH, input_channel="v4_cli_test")
        self.assertNotIn("candidate_id:", output)

    def test_no_path_does_not_create_in_memory_candidate(self):
        store = MemoryObservationStore()
        execute_memory_teach_command(
            TEACH_NO_PATH,
            observation_store=store,
            input_channel="v4_cli_test",
        )
        self.assertEqual(len(store.list_candidates()), 0)
        self.assertEqual(len(store.list_observations()), 0)

    def test_no_path_does_not_create_jsonl_file(self):
        execute_memory_teach_command(TEACH_NO_PATH, input_channel="v4_cli_test")
        self.assertFalse(self.memory_path.exists())

    def test_memory_teach_with_path_creates_pending_candidate(self):
        output = execute_memory_teach_command(
            " ".join(_teach_argv(self.memory_path)),
            teach_argv=_teach_argv(self.memory_path),
            input_channel="v4_cli_test",
        )
        self.assertIn("Teaching candidate created.", output)
        self.assertIn("candidate_id:", output)
        self.assertTrue(self.memory_path.is_file())

    def test_confirm_with_path_promotes_candidate(self):
        teach_out = execute_memory_teach_command(
            " ".join(_teach_argv(self.memory_path)),
            teach_argv=_teach_argv(self.memory_path),
            input_channel="v4_cli_test",
        )
        candidate_id = _candidate_id_from_output(teach_out)
        reset_pipeline_observation_store()
        confirm_out = execute_memory_confirm_command(
            " ".join(_confirm_argv(self.memory_path, candidate_id)),
            confirm_argv=_confirm_argv(self.memory_path, candidate_id),
            input_channel="v4_cli_test",
        )
        self.assertIn("Memory confirmed.", confirm_out)
        payloads = [json.loads(line) for line in self.memory_path.read_text(encoding="utf-8").splitlines()]
        memory_rows = [row for row in payloads if row["type"] == "memory_record"]
        self.assertEqual(len(memory_rows), 1)

    def test_cross_process_recall_after_confirm(self):
        teach_out = execute_memory_teach_command(
            " ".join(_teach_argv(self.memory_path)),
            teach_argv=_teach_argv(self.memory_path),
            input_channel="v4_cli_test",
        )
        candidate_id = _candidate_id_from_output(teach_out)
        confirm_argv = _confirm_argv(self.memory_path, candidate_id)
        execute_memory_confirm_command(
            " ".join(confirm_argv),
            confirm_argv=confirm_argv,
            input_channel="v4_cli_test",
        )
        reset_pipeline_observation_store()
        recall_out = execute_memory_recall_command(
            f"memory recall {MEMORY_OS_PATH_FLAG} {self.memory_path} --list",
            recall_argv=[
                "memory",
                "recall",
                MEMORY_OS_PATH_FLAG,
                str(self.memory_path),
                "--list",
            ],
            input_channel="v4_cli_test",
        )
        self.assertIn("Confirmed memory recall list.", recall_out)
        self.assertIn("count: 1", recall_out)

    def test_normal_query_recall_with_path_still_works(self):
        teach_out = execute_memory_teach_command(
            " ".join(_teach_argv(self.memory_path)),
            teach_argv=_teach_argv(self.memory_path),
            input_channel="v4_cli_test",
        )
        candidate_id = _candidate_id_from_output(teach_out)
        confirm_argv = _confirm_argv(self.memory_path, candidate_id)
        execute_memory_confirm_command(
            " ".join(confirm_argv),
            confirm_argv=confirm_argv,
            input_channel="v4_cli_test",
        )
        reset_pipeline_observation_store()
        output = process_v4_goal_text("alpha", memory_os_path=self.memory_path, record_observation=False)
        self.assertIn("Confirmed memory suggestion", output)
        self.assertIn("memory_id:", output)

    def test_natural_language_remember_does_not_mutate_memory(self):
        store = MemoryObservationStore()
        output = process_v4_goal_text(
            "Jarvis remember this rule",
            observation_store=store,
            record_observation=True,
        )
        self.assertEqual(len(store.list_candidates()), 0)
        self.assertNotIn("Teaching candidate created.", output)

    def test_no_path_normal_query_remains_blank_brain(self):
        output = process_v4_goal_text("alpha", record_observation=False)
        self.assertNotIn("Confirmed memory recall.", output)

    def test_v4_cli_main_memory_teach_without_path_returns_error(self):
        code = v4_cli_main(TEACH_NO_PATH_ARGV)
        self.assertEqual(code, 1)

    def test_management_recall_still_require_path(self):
        output = execute_memory_recall_command(
            "memory recall --list",
            recall_argv=["memory", "recall", "--list"],
            input_channel="v4_cli_test",
        )
        self.assertIn("missing_required_flag:--memory-os-path", output)

    def test_identity_capability_status_unchanged(self):
        self.assertIn("identity state facts", process_v4_goal_text("what is your name", record_observation=False))
        self.assertIn(
            "Capability summary from registry records",
            process_v4_goal_text("tum kya kar sakte ho", record_observation=False),
        )
        self.assertIn(
            "Status summary from project and health facts",
            process_v4_goal_text("what is your status", record_observation=False),
        )

    def test_v4_cli_subprocess_no_path_teach_blocked(self):
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "main.py"), "v4", *TEACH_NO_PATH_ARGV],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing_required_flag:--memory-os-path", result.stdout)


if __name__ == "__main__":
    unittest.main()
