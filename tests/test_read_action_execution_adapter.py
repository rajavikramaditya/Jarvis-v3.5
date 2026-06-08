import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import ActionRecord
from core.services.read_action_execution_adapter import ReadActionExecutionAdapter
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
}

FORBIDDEN_COMPLETION_CLAIMS = {
    "ok",
    "success",
    "tool_execution_complete",
    "verification_complete",
    "orchestrator_integration_complete",
    "task_execution_complete",
    "action_execution_complete",
}

READ_ACTION_EXECUTION_ADAPTER_MODULE_PATHS = [
    "core/services/read_action_execution_adapter.py",
]

EXECUTION_CHAIN_MODULES = {
    "core.services.read_action_execution_adapter",
    "core.services.read_only_execution_harness",
    "core.services.read_only_execution_bridge",
    "core.adapters.read_only_fs_provider",
    "core.services.read_execution_verifier",
}


def _action_dict(kind="read_file", **overrides):
    payload = {
        "action_id": "action-adapter-1",
        "task_id": "task-adapter-1",
        "kind": kind,
        "status": "approved",
        "risk_level": "read",
        "created_at": "created-at-action-adapter-1",
        "path": "sample.txt",
    }
    payload.update(overrides)
    return payload


class _AdapterWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.base = self.root / "workspace"
        self.outside = self.root / "outside"
        self.base.mkdir()
        self.outside.mkdir()
        self.adapter = ReadActionExecutionAdapter()
        return {
            "root": self.root,
            "base": self.base,
            "outside": self.outside,
            "adapter": self.adapter,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


def _workspace():
    return _AdapterWorkspace()


class ReadActionExecutionAdapterTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_read_file_returns_verified_execution_evidence(self):
        with _workspace() as context:
            (context["base"] / "sample.txt").write_text("adapter body", encoding="utf-8")

            result = context["adapter"].execute(
                _action_dict(),
                context["base"],
            )

            self.assertEqual(result["service"], "read_action_execution_adapter")
            self.assertFalse(result["review_only"])
            self.assertTrue(result["executed"])
            self.assertTrue(result["verified"])
            self.assertEqual(
                result["execution_result"]["provider_result"]["data"]["content"],
                "adapter body",
            )
            self.assertEqual(result["verification_result"]["status"], "passed")
            self.assertEqual(result["evidence"]["provider_data"]["content"], "adapter body")

    def test_exists_true_and_false(self):
        with _workspace() as context:
            (context["base"] / "sample.txt").write_text("x", encoding="utf-8")

            exists_true = context["adapter"].execute(
                _action_dict(kind="exists", path="sample.txt"),
                context["base"],
            )
            exists_false = context["adapter"].execute(
                _action_dict(
                    action_id="action-adapter-2",
                    kind="exists",
                    path="missing.txt",
                ),
                context["base"],
            )

            self.assertTrue(exists_true["executed"])
            self.assertTrue(exists_true["verified"])
            self.assertTrue(exists_true["evidence"]["provider_data"]["exists"])
            self.assertTrue(exists_false["executed"])
            self.assertTrue(exists_false["verified"])
            self.assertFalse(exists_false["evidence"]["provider_data"]["exists"])

    def test_list_folder_returns_deterministic_listing(self):
        with _workspace() as context:
            (context["base"] / "b.txt").write_text("b", encoding="utf-8")
            (context["base"] / "a.txt").write_text("a", encoding="utf-8")
            (context["base"] / "nested").mkdir()

            result = context["adapter"].execute(
                _action_dict(kind="list_folder", path=""),
                context["base"],
            )

            self.assertTrue(result["executed"])
            self.assertTrue(result["verified"])
            self.assertEqual(
                result["evidence"]["provider_data"]["items"],
                [
                    {"name": "a.txt", "kind": "file"},
                    {"name": "b.txt", "kind": "file"},
                    {"name": "nested", "kind": "directory"},
                ],
            )

    def test_action_record_input_supported(self):
        with _workspace() as context:
            action = ActionRecord(
                action_id="action-record-1",
                task_id="task-record-1",
                kind="list_folder",
                status="proposed",
                risk_level="read",
                created_at="created-at-record-1",
            )

            result = context["adapter"].execute(action, context["base"])

            self.assertTrue(result["executed"])
            self.assertTrue(result["verified"])

    def test_malformed_action_fails_closed(self):
        with _workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["adapter"].execute("invalid", context["base"])

            self.assertEqual(str(error.exception), "action_must_be_action_record_or_dict")

    def test_blocked_operations_fail_closed(self):
        with _workspace() as context:
            blocked_kinds = (
                "write_file",
                "shell_exec",
                "code_run",
                "delete_file",
                "network",
            )

            for kind in blocked_kinds:
                with self.subTest(kind=kind):
                    with self.assertRaises(ValueError) as error:
                        context["adapter"].execute(
                            _action_dict(kind=kind),
                            context["base"],
                        )
                    self.assertEqual(
                        str(error.exception),
                        "unsafe_action_kind_for_read_execution",
                    )

    def test_unauthorized_action_fails_closed(self):
        with _workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["adapter"].execute(
                    _action_dict(status="rejected"),
                    context["base"],
                )

            self.assertEqual(str(error.exception), "action_status_not_executable")

            with self.assertRaises(ValueError) as error:
                context["adapter"].execute(
                    _action_dict(risk_level="local_write"),
                    context["base"],
                )

            self.assertEqual(str(error.exception), "action_must_be_read_risk_level")

    def test_traversal_attempt_verification_fails(self):
        with _workspace() as context:
            (context["outside"] / "secret.txt").write_text("secret", encoding="utf-8")

            result = context["adapter"].execute(
                _action_dict(path="../outside/secret.txt"),
                context["base"],
            )

            self.assertFalse(result["executed"])
            self.assertFalse(result["verified"])
            self.assertEqual(result["verification_result"]["reason"], "provider_blocked")
            self.assertEqual(
                result["evidence"]["provider_status"],
                "blocked",
            )

    def test_read_file_missing_path_fails_closed(self):
        with _workspace() as context:
            action = ActionRecord(
                action_id="action-no-path-1",
                task_id="task-no-path-1",
                kind="read_file",
                status="approved",
                risk_level="read",
                created_at="created-at-no-path-1",
            )

            with self.assertRaises(ValueError) as error:
                context["adapter"].execute(action, context["base"])

            self.assertEqual(str(error.exception), "read_action_requires_path")

    def test_verification_pass_has_structured_evidence(self):
        with _workspace() as context:
            (context["base"] / "sample.txt").write_text("verify me", encoding="utf-8")

            result = context["adapter"].execute(_action_dict(), context["base"])

            self.assertEqual(result["verification_result"]["service"], "read_execution_verifier")
            self.assertEqual(result["evidence"]["verification_status"], "passed")
            self.assertEqual(result["evidence"]["verification_reason"], "read_file_content_present")

    def test_verification_fail_for_blocked_provider(self):
        with _workspace() as context:
            result = context["adapter"].execute(
                _action_dict(path="../outside/missing.txt"),
                context["base"],
            )

            self.assertEqual(result["verification_result"]["status"], "failed")
            self.assertFalse(result["verified"])

    def test_deterministic_output(self):
        with _workspace() as context:
            (context["base"] / "sample.txt").write_text("stable", encoding="utf-8")
            action = _action_dict()

            first = context["adapter"].execute(action, context["base"])
            second = context["adapter"].execute(action, context["base"])

            self.assertEqual(
                json.loads(json.dumps(first)),
                json.loads(json.dumps(second)),
            )

    def test_no_fake_success_claims(self):
        with _workspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")

            result = context["adapter"].execute(_action_dict(), context["base"])

            for claim in FORBIDDEN_COMPLETION_CLAIMS:
                self.assertNotIn(claim, result)

    def test_missing_base_dir_fails_closed(self):
        with _workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["adapter"].execute(_action_dict(), "")

            self.assertEqual(str(error.exception), "base_dir_required")

    def test_no_orchestrator_main_reasoning_imports(self):
        scanner = VoiceBoundaryAstScanner()
        violations = scanner.find_violations_matching(
            self.root,
            READ_ACTION_EXECUTION_ADAPTER_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )
        self.assertEqual(violations, {})

    def test_importing_adapter_does_not_import_forbidden_modules(self):
        for module_name in EXECUTION_CHAIN_MODULES | FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.read_action_execution_adapter")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())


if __name__ == "__main__":
    unittest.main()
