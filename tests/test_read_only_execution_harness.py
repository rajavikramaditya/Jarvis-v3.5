import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.execution import ProviderInvokeContract
from core.services.read_only_execution_bridge import (
    INVOKE_CONTRACT_BRIDGE_SERVICE_NAME,
)
from core.services.read_only_execution_harness import ReadOnlyExecutionHarness
from core.services.tool_audit_log import ToolAuditLog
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

READ_ONLY_HARNESS_MODULE_PATHS = [
    "core/services/read_only_execution_harness.py",
]


def _contract(**overrides):
    payload = {
        "invoke_id": "invoke-harness-1",
        "action_id": "action-harness-1",
        "derived_operation": "read_file",
        "derived_tool_name": "jarvis.fs.read_file",
        "authorization_status": "authorized",
        "metadata": {
            "task_id": "task-harness-1",
            "action_kind": "read_file",
            "path": "sample.txt",
        },
    }
    payload.update(overrides)
    return ProviderInvokeContract(**payload)


def _invoke_ready_package(contract: ProviderInvokeContract) -> dict:
    return {
        "service": INVOKE_CONTRACT_BRIDGE_SERVICE_NAME,
        "invoke_ready": True,
        "contract": contract.to_dict(),
        "review_only": True,
        "executable": False,
        "executed": False,
        "execution_complete": False,
    }


class _HarnessWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.base = self.root / "workspace"
        self.outside = self.root / "outside"
        self.base.mkdir()
        self.outside.mkdir()
        self.harness = ReadOnlyExecutionHarness(self.base)
        return {
            "root": self.root,
            "base": self.base,
            "outside": self.outside,
            "harness": self.harness,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


def _workspace():
    return _HarnessWorkspace()


class ReadOnlyExecutionHarnessTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_harness_reads_real_file_contents(self):
        with _workspace() as context:
            (context["base"] / "sample.txt").write_text("real file body", encoding="utf-8")

            result = context["harness"].run(_contract())

            self.assertEqual(result["service"], "read_only_execution_harness")
            self.assertEqual(result["status"], "executed")
            self.assertTrue(result["executed"])
            self.assertFalse(result["execution_complete"])
            self.assertEqual(
                result["provider_result"]["data"]["content"],
                "real file body",
            )

    def test_harness_lists_real_folder_deterministically(self):
        with _workspace() as context:
            (context["base"] / "b.txt").write_text("b", encoding="utf-8")
            (context["base"] / "a.txt").write_text("a", encoding="utf-8")
            (context["base"] / "nested").mkdir()

            result = context["harness"].run(
                _contract(
                    derived_operation="list_folder",
                    derived_tool_name="jarvis.fs.list_folder",
                    metadata={
                        "task_id": "task-list-1",
                        "action_kind": "read_file",
                        "path": "",
                    },
                ),
            )

            self.assertEqual(result["status"], "executed")
            self.assertEqual(
                result["provider_result"]["data"]["items"],
                [
                    {"name": "a.txt", "kind": "file"},
                    {"name": "b.txt", "kind": "file"},
                    {"name": "nested", "kind": "directory"},
                ],
            )

    def test_harness_exists_true_and_false(self):
        with _workspace() as context:
            (context["base"] / "sample.txt").write_text("hi", encoding="utf-8")

            exists_true = context["harness"].run(
                _contract(
                    derived_operation="exists",
                    derived_tool_name="jarvis.fs.exists",
                    metadata={
                        "task_id": "task-exists-1",
                        "action_kind": "verify",
                        "path": "sample.txt",
                    },
                ),
            )
            exists_false = context["harness"].run(
                _contract(
                    invoke_id="invoke-harness-2",
                    action_id="action-harness-2",
                    derived_operation="exists",
                    derived_tool_name="jarvis.fs.exists",
                    metadata={
                        "task_id": "task-exists-2",
                        "action_kind": "verify",
                        "path": "missing.txt",
                    },
                ),
            )

            self.assertTrue(exists_true["provider_result"]["data"]["exists"])
            self.assertFalse(exists_false["provider_result"]["data"]["exists"])

    def test_invoke_ready_package_path_works(self):
        with _workspace() as context:
            (context["base"] / "sample.txt").write_text("packaged", encoding="utf-8")
            package = _invoke_ready_package(_contract())

            result = context["harness"].run(package)

            self.assertEqual(result["status"], "executed")
            self.assertEqual(
                result["provider_result"]["data"]["content"],
                "packaged",
            )

    def test_unsafe_operations_fail_closed(self):
        with _workspace() as context:
            unsafe = ("write_file", "delete_file", "shell_exec", "code_run", "network")

            for operation in unsafe:
                with self.subTest(operation=operation):
                    with self.assertRaises(ValueError):
                        context["harness"].run(
                            _contract(
                                derived_operation=operation,
                                derived_tool_name=f"jarvis.fs.{operation}",
                            ),
                        )

    def test_unknown_operation_fails_closed(self):
        with _workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["harness"].run(
                    _contract(
                        derived_operation="frobnicate",
                        derived_tool_name="jarvis.fs.frobnicate",
                    ),
                )

            self.assertEqual(
                str(error.exception),
                "operation_not_permitted_for_read_only_execution",
            )

    def test_missing_base_dir_fails_closed(self):
        with self.assertRaises(ValueError) as error:
            ReadOnlyExecutionHarness("")

        self.assertEqual(str(error.exception), "base_dir_required")

    def test_path_traversal_blocked(self):
        with _workspace() as context:
            (context["outside"] / "secret.txt").write_text("secret", encoding="utf-8")

            result = context["harness"].run(
                _contract(
                    metadata={
                        "task_id": "task-traversal-1",
                        "action_kind": "read_file",
                        "path": "../outside/secret.txt",
                    },
                ),
            )

            self.assertEqual(result["status"], "executed")
            self.assertEqual(result["provider_result"]["status"], "blocked")
            self.assertEqual(
                result["provider_result"]["reason"],
                "path_traversal_blocked",
            )

    def test_outside_base_absolute_path_blocked(self):
        with _workspace() as context:
            secret = context["outside"] / "secret.txt"
            secret.write_text("secret", encoding="utf-8")

            result = context["harness"].run(
                _contract(
                    metadata={
                        "task_id": "task-abs-1",
                        "action_kind": "read_file",
                        "path": str(secret),
                    },
                ),
            )

            self.assertEqual(result["provider_result"]["status"], "blocked")
            self.assertEqual(
                result["provider_result"]["reason"],
                "path_outside_base_dir",
            )

    def test_provider_invoked_only_after_boundary_gate(self):
        with _workspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")

            result = context["harness"].run(_contract())

            self.assertEqual(result["boundary"]["status"], "dry_run")
            self.assertTrue(result["boundary"]["allowed"])
            self.assertEqual(result["boundary"]["risk_level"], "read")
            self.assertEqual(result["status"], "executed")

    def test_blocked_authorization_fails_closed(self):
        with _workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["harness"].run(_contract(authorization_status="blocked"))

            self.assertEqual(
                str(error.exception),
                "contract_must_be_authorized_for_read_execution",
            )

    def test_invalid_subject_fails_closed(self):
        with _workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["harness"].run("invalid")

            self.assertEqual(
                str(error.exception),
                "subject_must_be_provider_invoke_contract_or_invoke_ready_package",
            )

    def test_no_fake_success_claims(self):
        with _workspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")

            result = context["harness"].run(_contract())

            for claim in FORBIDDEN_COMPLETION_CLAIMS:
                self.assertNotIn(claim, result)
            self.assertNotEqual(result.get("status"), "dry_run")

    def test_harness_records_audit_entry_when_audit_log_attached(self):
        with _workspace() as context:
            (context["base"] / "sample.txt").write_text("audited body", encoding="utf-8")
            audit_log = ToolAuditLog(context["root"] / "harness_audit.jsonl")
            context["harness"].bridge.audit_log = audit_log

            context["harness"].run(_contract())

            entries = audit_log.read_all()
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["operation"], "read_file")
            self.assertEqual(entries[0]["bridge_status"], "executed")
            self.assertEqual(entries[0]["provider_status"], "executed")
            self.assertTrue(entries[0]["executed"])

    def test_default_harness_has_no_audit_log(self):
        with _workspace() as context:
            self.assertIsNone(context["harness"].bridge.audit_log)

    def test_no_orchestrator_main_reasoning_imports(self):
        scanner = VoiceBoundaryAstScanner()
        violations = scanner.find_violations_matching(
            self.root,
            READ_ONLY_HARNESS_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )
        self.assertEqual(violations, {})

    def test_importing_harness_does_not_import_forbidden_modules(self):
        for module_name in (
            {"core.services.read_only_execution_harness"} | FORBIDDEN_MODULES
        ):
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.read_only_execution_harness")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())


if __name__ == "__main__":
    unittest.main()
