import importlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

from core.adapters.read_only_fs_provider import ReadOnlyFsProvider
from tests.test_voice_boundaries import (
    ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
    VoiceBoundaryAstScanner,
)


FORBIDDEN_MODULES = {
    "main",
    "core.orchestrator",
    "core.conversation_state",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.services.runtime",
    "core.services.runtime_store",
    "core.services.runtime_link",
    "core.services.runtime_cli",
    "core.adapters.runtime",
    "core.services.voice_runtime_bridge",
    "core.adapters.voice_runtime",
    "core.services.tool_invoker",
    "core.services.execution_boundary",
}

READ_ONLY_FS_MODULE_PATHS = [
    "core/adapters/read_only_fs_provider.py",
]


class ReadOnlyFsProviderTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_exists_true_for_allowed_file(self):
        with self._workspace() as context:
            (context["base"] / "sample.txt").write_text("hello", encoding="utf-8")

            result = context["provider"].invoke(
                {"operation": "exists", "path": "sample.txt"},
            )

            self.assertEqual(result["status"], "executed")
            self.assertTrue(result["executed"])
            self.assertTrue(result["data"]["exists"])

    def test_exists_false_for_missing_file(self):
        with self._workspace() as context:
            result = context["provider"].invoke(
                {"operation": "exists", "path": "missing.txt"},
            )

            self.assertEqual(result["status"], "executed")
            self.assertFalse(result["data"]["exists"])

    def test_read_file_returns_contents_for_allowed_file(self):
        with self._workspace() as context:
            (context["base"] / "sample.txt").write_text("hello fs", encoding="utf-8")

            result = context["provider"].invoke(
                {"operation": "read_file", "path": "sample.txt"},
            )

            self.assertEqual(result["status"], "executed")
            self.assertEqual(result["data"]["content"], "hello fs")
            self.assertEqual(result["data"]["bytes"], len("hello fs".encode("utf-8")))

    def test_list_folder_returns_deterministic_listing(self):
        with self._workspace() as context:
            (context["base"] / "b.txt").write_text("b", encoding="utf-8")
            (context["base"] / "a.txt").write_text("a", encoding="utf-8")
            (context["base"] / "nested").mkdir()

            result = context["provider"].invoke(
                {"operation": "list_folder", "path": ""},
            )

            self.assertEqual(result["status"], "executed")
            self.assertEqual(
                result["data"]["items"],
                [
                    {"name": "a.txt", "kind": "file"},
                    {"name": "b.txt", "kind": "file"},
                    {"name": "nested", "kind": "directory"},
                ],
            )

    def test_traversal_blocked(self):
        with self._workspace() as context:
            outside = context["outside"] / "secret.txt"
            outside.write_text("secret", encoding="utf-8")

            result = context["provider"].invoke(
                {"operation": "read_file", "path": "../outside/secret.txt"},
            )

            self.assertEqual(result["status"], "blocked")
            self.assertEqual(result["reason"], "path_traversal_blocked")
            self.assertFalse(result["executed"])

    def test_outside_base_absolute_path_blocked(self):
        with self._workspace() as context:
            outside = context["outside"] / "secret.txt"
            outside.write_text("secret", encoding="utf-8")

            result = context["provider"].invoke(
                {"operation": "read_file", "path": str(outside)},
            )

            self.assertEqual(result["status"], "blocked")
            self.assertEqual(result["reason"], "path_outside_base_dir")
            self.assertFalse(result["executed"])

    def test_symlink_escape_blocked_if_possible(self):
        with self._workspace() as context:
            outside = context["outside"] / "secret.txt"
            outside.write_text("secret", encoding="utf-8")
            link_path = context["base"] / "escape_link"
            try:
                if os.name == "nt":
                    import subprocess

                    subprocess.check_call(
                        ["cmd", "/c", "mklink", str(link_path), str(outside)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                else:
                    link_path.symlink_to(outside)
            except (OSError, subprocess.CalledProcessError):
                self.skipTest("symlink creation not permitted in this environment")

            result = context["provider"].invoke(
                {"operation": "read_file", "path": "escape_link"},
            )

            self.assertEqual(result["status"], "blocked")
            self.assertEqual(result["reason"], "path_outside_base_dir")

    def test_write_delete_shell_code_network_blocked(self):
        with self._workspace() as context:
            blocked_ops = (
                ("write_file", {"path": "blocked.txt", "content": "nope"}),
                ("delete_file", {"path": "sample.txt"}),
                ("shell_exec", {"command": "echo hi"}),
                ("code_run", {"code": "print(1)"}),
                ("network", {"url": "https://example.com"}),
            )

            for operation, payload in blocked_ops:
                with self.subTest(operation=operation):
                    call = {"operation": operation}
                    call.update(payload)
                    result = context["provider"].invoke(call)

                    self.assertEqual(result["status"], "blocked")
                    self.assertEqual(result["reason"], "operation_blocked")
                    self.assertFalse(result["executed"])

    def test_missing_and_invalid_call_fail_closed(self):
        with self._workspace() as context:
            missing_operation = context["provider"].invoke({"path": "sample.txt"})
            invalid_call = context["provider"].invoke("invalid")
            invalid_path = context["provider"].invoke(
                {"operation": "read_file", "path": 123},
            )

            self.assertEqual(missing_operation["reason"], "missing_operation")
            self.assertEqual(invalid_call["reason"], "invalid_call")
            self.assertEqual(invalid_path["reason"], "path_must_be_text")
            self.assertFalse(missing_operation["executed"])
            self.assertFalse(invalid_call["executed"])
            self.assertFalse(invalid_path["executed"])

    def test_unknown_operation_fail_closed(self):
        with self._workspace() as context:
            result = context["provider"].invoke(
                {"operation": "format_disk", "path": ""},
            )

            self.assertEqual(result["status"], "blocked")
            self.assertEqual(result["reason"], "unknown_operation")

    def test_no_side_effects(self):
        with self._workspace() as context:
            sample = context["base"] / "sample.txt"
            sample.write_text("stable", encoding="utf-8")
            before_mtime = sample.stat().st_mtime
            before_entries = sorted(path.name for path in context["base"].iterdir())

            context["provider"].invoke({"operation": "exists", "path": "sample.txt"})
            context["provider"].invoke({"operation": "read_file", "path": "sample.txt"})
            context["provider"].invoke({"operation": "list_folder", "path": ""})
            context["provider"].invoke(
                {"operation": "write_file", "path": "blocked.txt", "content": "nope"},
            )

            after_mtime = sample.stat().st_mtime
            after_entries = sorted(path.name for path in context["base"].iterdir())

            self.assertEqual(before_mtime, after_mtime)
            self.assertEqual(before_entries, after_entries)
            self.assertFalse((context["base"] / "blocked.txt").exists())

    def test_describe_returns_provider_metadata(self):
        with self._workspace() as context:
            description = context["provider"].describe()

            self.assertEqual(description["provider"], "read_only_fs")
            self.assertEqual(description["adapter"], "ReadOnlyFsProvider")
            self.assertTrue(description["read_only"])
            self.assertEqual(
                [item["operation"] for item in description["operations"]],
                ["exists", "read_file", "list_folder"],
            )

    def test_base_dir_required(self):
        with self.assertRaises(ValueError) as error:
            ReadOnlyFsProvider("")

        self.assertEqual(str(error.exception), "base_dir_required")

    def test_no_orchestrator_main_reasoning_imports(self):
        scanner = VoiceBoundaryAstScanner()
        violations = scanner.find_violations_matching(
            self.root,
            READ_ONLY_FS_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )
        self.assertEqual(violations, {})

    def test_importing_provider_does_not_import_forbidden_modules(self):
        for module_name in {"core.adapters.read_only_fs_provider"} | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.adapters.read_only_fs_provider")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def _workspace(self):
        return _ReadOnlyFsWorkspace()


class _ReadOnlyFsWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.base = root / "workspace"
        self.outside = root / "outside"
        self.base.mkdir()
        self.outside.mkdir()
        self.provider = ReadOnlyFsProvider(self.base)
        return {
            "base": self.base,
            "outside": self.outside,
            "provider": self.provider,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
