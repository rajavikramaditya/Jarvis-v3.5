import importlib
import sys
import unittest
from pathlib import Path

from core.services.read_execution_verifier import ReadExecutionVerifier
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
    "core.services.tool_invoker",
    "core.services.execution_boundary",
}

READ_EXECUTION_VERIFIER_MODULE_PATHS = [
    "core/services/read_execution_verifier.py",
]


def _executed_result(operation, data):
    return {
        "service": "read_only_execution_bridge",
        "status": "executed",
        "executed": True,
        "execution_complete": False,
        "provider_result": {
            "provider": "read_only_fs",
            "operation": operation,
            "status": "executed",
            "allowed": True,
            "executed": True,
            "reason": "read_allowed",
            "data": data,
        },
    }


def _blocked_provider_result(operation, reason):
    return {
        "service": "read_only_execution_bridge",
        "status": "executed",
        "executed": True,
        "execution_complete": False,
        "provider_result": {
            "provider": "read_only_fs",
            "operation": operation,
            "status": "blocked",
            "allowed": False,
            "executed": False,
            "reason": reason,
            "data": {},
        },
    }


class ReadExecutionVerifierTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.verifier = ReadExecutionVerifier()

    def test_verifier_passes_read_file_with_content(self):
        result = self.verifier.verify(
            _executed_result("read_file", {"content": "hello", "bytes": 5}),
        )

        self.assertTrue(result["verified"])
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["reason"], "read_file_content_present")
        self.assertEqual(result["evidence"]["operation"], "read_file")

    def test_verifier_fails_read_file_without_content(self):
        result = self.verifier.verify(_executed_result("read_file", {}))

        self.assertFalse(result["verified"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "read_file_content_missing")

    def test_verifier_passes_exists_true(self):
        result = self.verifier.verify(_executed_result("exists", {"exists": True}))

        self.assertTrue(result["verified"])
        self.assertEqual(result["evidence"]["exists"], True)

    def test_verifier_passes_exists_false(self):
        result = self.verifier.verify(_executed_result("exists", {"exists": False}))

        self.assertTrue(result["verified"])
        self.assertEqual(result["evidence"]["exists"], False)

    def test_verifier_fails_exists_missing(self):
        result = self.verifier.verify(_executed_result("exists", {}))

        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "exists_result_missing")

    def test_verifier_passes_list_folder_with_items(self):
        result = self.verifier.verify(
            _executed_result(
                "list_folder",
                {"items": [{"name": "a.txt", "kind": "file"}]},
            ),
        )

        self.assertTrue(result["verified"])
        self.assertEqual(result["evidence"]["item_count"], 1)

    def test_verifier_passes_list_folder_empty(self):
        result = self.verifier.verify(_executed_result("list_folder", {"items": []}))

        self.assertTrue(result["verified"])
        self.assertEqual(result["evidence"]["item_count"], 0)

    def test_verifier_fails_list_folder_missing_items(self):
        result = self.verifier.verify(_executed_result("list_folder", {}))

        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "list_folder_items_missing")

    def test_verifier_fails_blocked_provider_result(self):
        result = self.verifier.verify(
            _blocked_provider_result("read_file", "path_traversal_blocked"),
        )

        self.assertFalse(result["verified"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "provider_blocked")
        self.assertEqual(result["evidence"]["provider_reason"], "path_traversal_blocked")

    def test_verifier_fails_missing_provider_result(self):
        result = self.verifier.verify({"status": "blocked", "provider_result": None})

        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "missing_provider_result")

    def test_verifier_fails_non_dict_input(self):
        result = self.verifier.verify("invalid")

        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "execution_result_must_be_dict")

    def test_verifier_fails_unverifiable_operation(self):
        result = self.verifier.verify(_executed_result("describe", {"info": "x"}))

        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "operation_not_verifiable")

    def test_verifier_has_no_fake_success_keys(self):
        result = self.verifier.verify(
            _executed_result("read_file", {"content": "x", "bytes": 1}),
        )

        for claim in ("ok", "success", "tool_execution_complete"):
            self.assertNotIn(claim, result)

    def test_no_orchestrator_main_reasoning_imports(self):
        scanner = VoiceBoundaryAstScanner()
        violations = scanner.find_violations_matching(
            self.root,
            READ_EXECUTION_VERIFIER_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )
        self.assertEqual(violations, {})

    def test_importing_verifier_does_not_import_forbidden_modules(self):
        for module_name in (
            {"core.services.read_execution_verifier"} | FORBIDDEN_MODULES
        ):
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.read_execution_verifier")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())


if __name__ == "__main__":
    unittest.main()
