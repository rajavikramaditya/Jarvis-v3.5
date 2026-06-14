# JARVIS v5 - MEMORY OS PATH SURFACE TESTS (Stage 2D S2D-M4)

from __future__ import annotations

import importlib
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.services.v4.text_cli import (
    MEMORY_OS_PATH_FLAG,
    execute_memory_confirm_command,
    execute_memory_teach_command,
    reset_pipeline_observation_store,
)
from core.services.v5.chat_shell import (
    V5ShellSessionState,
    handle_memory_os_path_command,
    render_memory_os_path_show,
)
from core.services.v5.cli_paths import V5CliPaths
from core.services.v5.cli_render import render_memory
from core.contracts.v5.memory_view import MemoryInspectionSummary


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
        "owner shell alpha memory",
        "--statement",
        "Owner says shell alpha memory should be remembered.",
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
        "owner confirmed shell alpha",
    ]


def _chat_shell_module():
    module_name = "core.services.v5.chat_shell"
    if module_name not in sys.modules:
        return importlib.import_module(module_name)
    return sys.modules[module_name]


class V5MemoryOsPathSurfaceTests(unittest.TestCase):
    _SHELL_GOAL = "f6 owner shell goal for path wiring"

    def setUp(self) -> None:
        reset_pipeline_observation_store()
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self._temp_dir.name)
        self.memory_os_path = self.root / "memory_os.jsonl"
        self.paths = V5CliPaths(
            store_path=self.root / "runtime.json",
            memory_path=self.root / "memory.json",
            autonomy_store_path=self.root / "autonomy.json",
            approval_store_path=self.root / "approvals.json",
        )

    def tearDown(self) -> None:
        reset_pipeline_observation_store()
        self._temp_dir.cleanup()

    def _run_shell(self, inputs: list[str]) -> tuple[int, str]:
        stdout = io.StringIO()
        responses = list(inputs)

        def fake_input(_prompt: str = "") -> str:
            if not responses:
                raise EOFError
            return responses.pop(0)

        shell = _chat_shell_module()
        code = shell.run_chat_shell(
            store_path=str(self.paths.store_path),
            memory_path=str(self.paths.memory_path),
            autonomy_store_path=str(self.paths.autonomy_store_path),
            approval_store_path=str(self.paths.approval_store_path),
            input_fn=fake_input,
            output_fn=stdout.write,
        )
        return code, stdout.getvalue()

    def test_shell_starts_with_no_memory_os_path(self):
        session = V5ShellSessionState()
        self.assertIsNone(session.memory_os_path)
        output = render_memory_os_path_show(session.memory_os_path)
        self.assertIn("not configured", output)

    def test_memory_os_path_show_when_unset(self):
        session = V5ShellSessionState()
        output = handle_memory_os_path_command("memory os path show", session)
        assert output is not None
        self.assertIn("not configured", output)

    def test_memory_os_path_set_stores_path(self):
        session = V5ShellSessionState()
        path = str(self.memory_os_path)
        output = handle_memory_os_path_command(f'memory os path set "{path}"', session)
        assert output is not None
        self.assertEqual(session.memory_os_path, path)
        self.assertIn("Memory OS path configured", output)

    def test_memory_os_path_show_displays_configured_path(self):
        session = V5ShellSessionState()
        path = str(self.memory_os_path)
        handle_memory_os_path_command(f"memory os path set {path}", session)
        output = handle_memory_os_path_command("memory os path show", session)
        assert output is not None
        self.assertIn(path, output)

    def test_memory_os_path_clear_removes_path(self):
        session = V5ShellSessionState()
        handle_memory_os_path_command(f"memory os path set {self.memory_os_path}", session)
        output = handle_memory_os_path_command("memory os path clear", session)
        assert output is not None
        self.assertIsNone(session.memory_os_path)
        self.assertIn("cleared", output.lower())

    def test_process_v4_goal_text_receives_path_only_when_configured(self):
        shell = _chat_shell_module()
        with patch.object(
            shell,
            "process_v4_goal_text",
            return_value="ok",
        ) as process_goal:
            code, _ = self._run_shell(
                [
                    f"memory os path set {self.memory_os_path}",
                    self._SHELL_GOAL,
                    "exit",
                ]
            )
        self.assertEqual(code, 0)
        goal_calls = [
            call
            for call in process_goal.call_args_list
            if call.args and call.args[0] == self._SHELL_GOAL
        ]
        self.assertEqual(len(goal_calls), 1, process_goal.call_args_list)
        self.assertEqual(
            goal_calls[0].kwargs.get("memory_os_path"),
            str(self.memory_os_path),
        )

    def test_process_v4_goal_text_does_not_receive_path_when_unset(self):
        shell = _chat_shell_module()
        with patch.object(
            shell,
            "process_v4_goal_text",
            return_value="ok",
        ) as process_goal:
            code, _ = self._run_shell([self._SHELL_GOAL, "exit"])
        self.assertEqual(code, 0)
        goal_calls = [
            call
            for call in process_goal.call_args_list
            if call.args and call.args[0] == self._SHELL_GOAL
        ]
        self.assertEqual(len(goal_calls), 1, process_goal.call_args_list)
        self.assertIsNone(goal_calls[0].kwargs.get("memory_os_path"))

    def test_set_path_does_not_create_memory_os_file(self):
        self.assertFalse(self.memory_os_path.exists())
        self._run_shell([f"memory os path set {self.memory_os_path}", "exit"])
        self.assertFalse(self.memory_os_path.exists())

    def _seed_confirmed_memory(self) -> None:
        teach_out = execute_memory_teach_command(
            " ".join(_teach_argv(self.memory_os_path)),
            teach_argv=_teach_argv(self.memory_os_path),
            input_channel="v4_cli_test",
        )
        candidate_id = _candidate_id_from_output(teach_out)
        execute_memory_confirm_command(
            " ".join(_confirm_argv(self.memory_os_path, candidate_id)),
            confirm_argv=_confirm_argv(self.memory_os_path, candidate_id),
            input_channel="v4_cli_test",
        )
        reset_pipeline_observation_store()
        self.assertTrue(self.memory_os_path.is_file())

    def test_v5_normal_query_recalls_memory_when_path_configured(self):
        self._seed_confirmed_memory()
        _, output = self._run_shell(
            [
                f"memory os path set {self.memory_os_path}",
                "alpha",
                "exit",
            ]
        )
        self.assertIn("Confirmed memory suggestion", output)
        self.assertIn("memory_id:", output)

    def test_v5_normal_query_does_not_recall_memory_when_path_unset(self):
        self._seed_confirmed_memory()
        _, output = self._run_shell(["alpha", "exit"])
        self.assertNotIn("Confirmed memory suggestion", output)
        self.assertNotIn("Confirmed memory recall.", output)

    def test_v5_normal_query_stops_recall_after_path_cleared(self):
        self._seed_confirmed_memory()
        _, output = self._run_shell(
            [
                f"memory os path set {self.memory_os_path}",
                "memory os path clear",
                "alpha",
                "exit",
            ]
        )
        self.assertNotIn("Confirmed memory suggestion", output)

    def test_show_memory_labels_v3_runtime_store(self):
        _, output = self._run_shell(["show memory", "exit"])
        self.assertIn("Memory view: v3.5 runtime memory store.", output)
        self.assertIn("not the v4 Memory OS JSONL", output)

    def test_show_memory_does_not_claim_v4_truth(self):
        _, output = self._run_shell(["show memory", "exit"])
        self.assertNotIn("owner-confirmed Memory OS truth", output.lower())

    def test_show_memory_shows_configured_memory_os_path_hint(self):
        path = str(self.memory_os_path)
        _, output = self._run_shell(
            [
                f"memory os path set {path}",
                "show memory",
                "exit",
            ]
        )
        self.assertIn(f"Memory OS path configured: {path}", output)

    def test_render_memory_label_helper(self):
        rendered = render_memory(MemoryInspectionSummary(total_items=0, items=[]), limit=5)
        self.assertIn("v3.5 runtime memory store", rendered)
        self.assertIn("not the v4 Memory OS JSONL", rendered)

    def test_identity_capability_status_unchanged(self):
        for goal, marker in (
            ("what is your name", "identity state facts"),
            ("tum kya kar sakte ho", "Capability summary from registry records"),
        ):
            with self.subTest(goal=goal):
                _, output = self._run_shell([goal, "exit"])
                self.assertIn(marker, output)


if __name__ == "__main__":
    unittest.main()
