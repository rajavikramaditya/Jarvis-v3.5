import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.voice import BRIDGE_NOT_AVAILABLE, VoiceRuntimeRequest
from core.services.voice_runtime_bridge import VoiceRuntimeBridge


PROTECTED_MODULES = {
    "main",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.orchestrator",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.diagnostics",
    "core.semantic_memory",
    "modules.memory_system",
    "plugins.file_plugin",
    "agents.code_agent",
}

RUNTIME_MODULES = {
    "core.services.runtime",
    "core.services.runtime_store",
}


class VoiceRuntimeBridgeTests(unittest.TestCase):
    def setUp(self):
        self.bridge = VoiceRuntimeBridge()

    def test_submit_returns_fail_closed_response(self):
        request = VoiceRuntimeRequest(
            request_id="bridge-request-1",
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="schedule a reminder",
        )

        response = self.bridge.submit(request)

        self.assertEqual(response.status, "blocked")
        self.assertEqual(response.availability, "not_available")
        self.assertEqual(response.blocked_reason, BRIDGE_NOT_AVAILABLE)
        self.assertEqual(response.error_message, BRIDGE_NOT_AVAILABLE)
        self.assertIsNone(response.summary_text)

    def test_inspect_returns_fail_closed_response(self):
        response = self.bridge.inspect("run-1")

        self.assertEqual(response.status, "blocked")
        self.assertEqual(response.availability, "not_available")
        self.assertEqual(response.blocked_reason, BRIDGE_NOT_AVAILABLE)
        self.assertEqual(response.error_message, BRIDGE_NOT_AVAILABLE)
        self.assertIsNone(response.summary_text)

    def test_submit_preserves_request_session_and_turn_references(self):
        request = VoiceRuntimeRequest(
            request_id="bridge-request-1",
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="open the project plan",
            run_id="run-1",
            task_id="task-1",
        )

        response = self.bridge.submit(request)

        self.assertEqual(response.request_id, "bridge-request-1")
        self.assertEqual(response.session_id, "session-1")
        self.assertEqual(response.turn_id, "turn-1")
        self.assertEqual(response.run_id, "run-1")
        self.assertEqual(response.task_id, "task-1")

    def test_inspect_preserves_run_reference(self):
        response = self.bridge.inspect("run-42")

        self.assertEqual(response.run_id, "run-42")
        self.assertEqual(response.request_id, "bridge-inspect-request-run-42")
        self.assertEqual(response.session_id, "bridge-inspect-session-run-42")
        self.assertEqual(response.turn_id, "bridge-inspect-turn-run-42")

    def test_submit_and_inspect_outputs_are_deterministic(self):
        request = VoiceRuntimeRequest(
            request_id="bridge-request-1",
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="hello jarvis",
            created_at="2026-06-07T10:00:00+00:00",
        )

        first_submit = self.bridge.submit(request)
        second_submit = self.bridge.submit(request)
        first_inspect = self.bridge.inspect("run-1")
        second_inspect = self.bridge.inspect("run-1")

        self.assertEqual(first_submit.to_dict(), second_submit.to_dict())
        self.assertEqual(first_inspect.to_dict(), second_inspect.to_dict())

    def test_submit_rejects_invalid_request_type(self):
        with self.assertRaises(ValueError) as error:
            self.bridge.submit({"request_id": "bad"})

        self.assertEqual(str(error.exception), "request_must_be_voice_runtime_request")

    def test_inspect_rejects_missing_run_id(self):
        with self.assertRaises(ValueError) as error:
            self.bridge.inspect("")

        self.assertEqual(str(error.exception), "missing_run_id")

    def test_importing_voice_runtime_bridge_does_not_import_protected_modules(self):
        self._fresh_voice_runtime_bridge_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_voice_runtime_bridge_does_not_import_runtime_modules(self):
        self._fresh_voice_runtime_bridge_import()

        imported = RUNTIME_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_runtime_bridge_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            VoiceRuntimeBridge()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def _fresh_voice_runtime_bridge_import(self):
        for module_name in list(sys.modules):
            if module_name == "core.services.voice_runtime_bridge":
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES | RUNTIME_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.services.voice_runtime_bridge")


if __name__ == "__main__":
    unittest.main()
