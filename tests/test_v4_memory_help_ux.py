# JARVIS v4 - MEMORY HELP + UX TESTS (Stage 2D S2D-M6)

from __future__ import annotations

import io
import re
import tempfile
import unittest
from pathlib import Path

from core.services.v4.text_cli import (
    MEMORY_OS_PATH_FLAG,
    execute_memory_confirm_command,
    execute_memory_correct_command,
    execute_memory_help_command,
    execute_memory_supersede_command,
    execute_memory_teach_command,
    execute_working_memory_command,
    render_memory_help,
    reset_pipeline_observation_store,
    v4_cli_main,
)
from core.services.v5.chat_shell import render_shell_help, run_chat_shell

REPO_ROOT = Path(__file__).resolve().parents[1]


def _candidate_id_from_output(output: str) -> str:
    match = re.search(r"COPY_CANDIDATE_ID:\s*\n(\S+)", output) or re.search(
        r"candidate_id:\s*(\S+)", output
    )
    assert match is not None, output
    return match.group(1)


def _memory_id_from_output(output: str) -> str:
    match = re.search(r"COPY_MEMORY_ID:\s*\n(\S+)", output) or re.search(
        r"memory_id:\s*(\S+)", output
    )
    assert match is not None, output
    return match.group(1)


def _new_memory_id_from_supersede(output: str) -> str:
    match = re.search(r"COPY_MEMORY_ID:\s*\n(\S+)", output) or re.search(
        r"new_memory_id:\s*(\S+)", output
    )
    assert match is not None, output
    return match.group(1)


class MemoryHelpUxTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self._temp_dir.name)
        self.memory_os_path = self.root / "memory_os.jsonl"

    def tearDown(self) -> None:
        reset_pipeline_observation_store()
        self._temp_dir.cleanup()

    def test_memory_help_command_works(self):
        output = execute_memory_help_command()
        self.assertIn("JARVIS v4 Memory OS command help", output)

    def test_memory_help_mentions_memory_os_path(self):
        output = render_memory_help()
        self.assertIn("--memory-os-path", output)

    def test_memory_help_working_memory_session_only(self):
        output = render_memory_help()
        self.assertIn("session-only", output.lower())
        self.assertIn("Not saved to Memory OS JSONL", output)

    def test_memory_help_natural_language_remember_warning(self):
        output = render_memory_help()
        self.assertIn("remember this", output.lower())
        self.assertIn("do NOT save", output)

    def test_memory_help_includes_teach_confirm_recall_examples(self):
        output = render_memory_help()
        self.assertIn("memory teach", output)
        self.assertIn("memory confirm", output)
        self.assertIn("memory recall", output)

    def test_v4_cli_memory_help_entrypoint(self):
        code = v4_cli_main(["memory", "help"])
        self.assertEqual(code, 0)

    def test_v4_cli_bare_memory_shows_help(self):
        code = v4_cli_main(["memory"])
        self.assertEqual(code, 0)

    def test_teach_output_copy_candidate_id(self):
        path = str(self.memory_os_path)
        output = execute_memory_teach_command(
            f'memory teach {MEMORY_OS_PATH_FLAG} {path} --type semantic --summary "ux alpha" '
            '--statement "Owner says ux alpha." --policy may_suggest',
            teach_argv=[
                "memory",
                "teach",
                MEMORY_OS_PATH_FLAG,
                path,
                "--type",
                "semantic",
                "--summary",
                "ux alpha",
                "--statement",
                "Owner says ux alpha.",
                "--policy",
                "may_suggest",
            ],
        )
        self.assertIn("COPY_CANDIDATE_ID:", output)
        self.assertIn("NEXT_STEP:", output)
        self.assertIn("candidate_id:", output)

    def test_confirm_output_copy_memory_id(self):
        path = str(self.memory_os_path)
        teach_out = execute_memory_teach_command(
            f"memory teach {MEMORY_OS_PATH_FLAG} {path} --type semantic --summary s --statement st --policy may_suggest",
            teach_argv=[
                "memory",
                "teach",
                MEMORY_OS_PATH_FLAG,
                path,
                "--type",
                "semantic",
                "--summary",
                "s",
                "--statement",
                "st",
                "--policy",
                "may_suggest",
            ],
        )
        candidate_id = _candidate_id_from_output(teach_out)
        confirm_out = execute_memory_confirm_command(
            f"memory confirm {MEMORY_OS_PATH_FLAG} {path} --candidate {candidate_id}",
            confirm_argv=[
                "memory",
                "confirm",
                MEMORY_OS_PATH_FLAG,
                path,
                "--candidate",
                candidate_id,
            ],
        )
        self.assertIn("COPY_MEMORY_ID:", confirm_out)
        self.assertIn("NEXT_STEP:", confirm_out)
        self.assertIn("memory_id:", confirm_out)

    def test_correct_output_copy_candidate_id(self):
        path = str(self.memory_os_path)
        teach_out = execute_memory_teach_command(
            f"memory teach {MEMORY_OS_PATH_FLAG} {path} --type semantic --summary orig --statement orig st --policy may_suggest",
            teach_argv=[
                "memory",
                "teach",
                MEMORY_OS_PATH_FLAG,
                path,
                "--type",
                "semantic",
                "--summary",
                "orig",
                "--statement",
                "orig st",
                "--policy",
                "may_suggest",
            ],
        )
        candidate_id = _candidate_id_from_output(teach_out)
        confirm_out = execute_memory_confirm_command(
            f"memory confirm {MEMORY_OS_PATH_FLAG} {path} --candidate {candidate_id}",
            confirm_argv=[
                "memory",
                "confirm",
                MEMORY_OS_PATH_FLAG,
                path,
                "--candidate",
                candidate_id,
            ],
        )
        memory_id = _memory_id_from_output(confirm_out)
        correct_out = execute_memory_correct_command(
            f"memory correct {MEMORY_OS_PATH_FLAG} {path} --memory {memory_id} --summary fix --statement fix st",
            correct_argv=[
                "memory",
                "correct",
                MEMORY_OS_PATH_FLAG,
                path,
                "--memory",
                memory_id,
                "--summary",
                "fix",
                "--statement",
                "fix st",
            ],
        )
        self.assertIn("COPY_CANDIDATE_ID:", correct_out)
        self.assertIn("NEXT_STEP:", correct_out)

    def test_supersede_output_copy_new_memory_id(self):
        path = str(self.memory_os_path)
        teach_out = execute_memory_teach_command(
            f"memory teach {MEMORY_OS_PATH_FLAG} {path} --type semantic --summary orig --statement orig st --policy may_suggest",
            teach_argv=[
                "memory",
                "teach",
                MEMORY_OS_PATH_FLAG,
                path,
                "--type",
                "semantic",
                "--summary",
                "orig",
                "--statement",
                "orig st",
                "--policy",
                "may_suggest",
            ],
        )
        candidate_id = _candidate_id_from_output(teach_out)
        confirm_out = execute_memory_confirm_command(
            f"memory confirm {MEMORY_OS_PATH_FLAG} {path} --candidate {candidate_id}",
            confirm_argv=[
                "memory",
                "confirm",
                MEMORY_OS_PATH_FLAG,
                path,
                "--candidate",
                candidate_id,
            ],
        )
        old_memory_id = _memory_id_from_output(confirm_out)

        correct_out = execute_memory_correct_command(
            f"memory correct {MEMORY_OS_PATH_FLAG} {path} --memory {old_memory_id} --summary fix --statement fix st",
            correct_argv=[
                "memory",
                "correct",
                MEMORY_OS_PATH_FLAG,
                path,
                "--memory",
                old_memory_id,
                "--summary",
                "fix",
                "--statement",
                "fix st",
            ],
        )
        correction_candidate = _candidate_id_from_output(correct_out)
        supersede_out = execute_memory_supersede_command(
            f"memory supersede {MEMORY_OS_PATH_FLAG} {path} --old {old_memory_id} --candidate {correction_candidate} --note owner",
            supersede_argv=[
                "memory",
                "supersede",
                MEMORY_OS_PATH_FLAG,
                path,
                "--old",
                old_memory_id,
                "--candidate",
                correction_candidate,
                "--note",
                "owner",
            ],
        )
        self.assertIn("COPY_MEMORY_ID:", supersede_out)
        self.assertIn("NEXT_STEP:", supersede_out)
        self.assertIn("new_memory_id:", supersede_out)
        _new_memory_id_from_supersede(supersede_out)

    def test_working_memory_output_session_only_warning(self):
        output = execute_working_memory_command(
            'working memory set --key active_task --value "owner testing ux"',
            working_argv=[
                "working",
                "memory",
                "set",
                "--key",
                "active_task",
                "--value",
                "owner testing ux",
            ],
        )
        self.assertIn("Working memory warning:", output)
        self.assertIn("not saved to memory os jsonl", output.lower())
        self.assertIn("not a MemoryRecord", output)

    def test_v5_help_memory_os_path_and_v3_label(self):
        help_text = render_shell_help()
        self.assertIn("memory os path set", help_text)
        self.assertIn("v3.5 runtime memory view", help_text)
        self.assertIn("not v4 Memory OS JSONL", help_text)

    def test_v5_shell_help_and_memory_labels(self):
        root = Path(self._temp_dir.name) / "v5"
        root.mkdir(exist_ok=True)
        stdout = io.StringIO()
        responses = ["help", "memory os path show", "show memory", "exit"]

        def fake_input(_=""):
            return responses.pop(0)

        run_chat_shell(
            store_path=str(root / "runtime.json"),
            memory_path=str(root / "memory.json"),
            autonomy_store_path=str(root / "autonomy.json"),
            approval_store_path=str(root / "approvals.json"),
            input_fn=fake_input,
            output_fn=stdout.write,
        )
        output = stdout.getvalue()
        self.assertIn("v3.5 runtime memory view", output)
        self.assertIn("Memory OS path: not configured", output)

    def test_no_hardcoded_identity_answers_in_help(self):
        help_text = render_memory_help()
        self.assertNotIn("identity state facts", help_text)
        self.assertNotIn("Capability summary from registry", help_text)


if __name__ == "__main__":
    unittest.main()
