import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.voice import BRIDGE_NOT_AVAILABLE, VoiceLocalConfig
from core.services.voice_runtime_bridge import VoiceRuntimeBridge
from core.services.voice_smoke import VoiceSmokeHarness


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

class VoiceSmokeHarnessTests(unittest.TestCase):
    def setUp(self):
        self.harness = VoiceSmokeHarness()

    def test_smoke_run_succeeds(self):
        result = self.harness.run_text_smoke("hello jarvis")

        self.assertTrue(result["ok"])

    def test_smoke_output_is_structured(self):
        result = self.harness.run_text_smoke("hello jarvis")

        self.assertEqual(
            set(result.keys()),
            {
                "ok",
                "transcript_text",
                "response_text",
                "event_count",
                "session_status",
                "error_message",
            },
        )
        self.assertIsNone(result["error_message"])
        self.assertEqual(result["transcript_text"], "null-stt:voice-smoke-hello jarvis")
        self.assertEqual(
            result["response_text"],
            "null-pipeline:null-stt:voice-smoke-hello jarvis",
        )
        self.assertEqual(result["session_status"], "ended")

    def test_smoke_event_count_expected(self):
        result = self.harness.run_text_smoke("hello jarvis")

        self.assertEqual(result["event_count"], VoiceSmokeHarness.EXPECTED_EVENT_COUNT)

    def test_smoke_result_is_deterministic(self):
        first = self.harness.run_text_smoke("hello jarvis")
        second = self.harness.run_text_smoke("hello jarvis")

        self.assertEqual(first, second)

    def test_missing_input_text_is_rejected(self):
        with self.assertRaises(ValueError) as error:
            self.harness.run_text_smoke("")

        self.assertEqual(str(error.exception), "missing_input_text")

    def test_importing_voice_smoke_does_not_import_protected_modules(self):
        self._fresh_voice_smoke_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_smoke_harness_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            VoiceSmokeHarness()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_default_smoke_config_returns_ok_true(self):
        result = VoiceSmokeHarness().run_text_smoke("hello jarvis")

        self.assertTrue(result["ok"])

    def test_enabled_local_config_smoke_returns_ok_false(self):
        harness = VoiceSmokeHarness(VoiceLocalConfig(enabled=True))

        result = harness.run_text_smoke("hello jarvis")

        self.assertFalse(result["ok"])

    def test_failed_smoke_preserves_error_message(self):
        harness = VoiceSmokeHarness(VoiceLocalConfig(enabled=True))

        result = harness.run_text_smoke("hello jarvis")

        self.assertEqual(result["error_message"], "backend_not_available")

    def test_failed_smoke_preserves_event_count_and_session_status(self):
        harness = VoiceSmokeHarness(VoiceLocalConfig(enabled=True))

        result = harness.run_text_smoke("hello jarvis")

        self.assertEqual(result["event_count"], 4)
        self.assertEqual(result["session_status"], "ended")

    def test_smoke_harness_run_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            self.harness.run_text_smoke("hello jarvis")

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_bridge_smoke_exposes_blocked_bridge_state(self):
        result = self.harness.run_bridge_smoke("hello jarvis")

        self.assertTrue(result["bridge_checked"])
        self.assertFalse(result["bridge_ok"])
        self.assertEqual(result["bridge_status"], "blocked")
        self.assertEqual(result["bridge_availability"], "not_available")
        self.assertEqual(result["bridge_blocked_reason"], BRIDGE_NOT_AVAILABLE)
        self.assertEqual(result["bridge_inspect_status"], "blocked")
        self.assertEqual(result["bridge_inspect_availability"], "not_available")
        self.assertEqual(result["bridge_inspect_blocked_reason"], BRIDGE_NOT_AVAILABLE)

    def test_bridge_smoke_never_reports_success_from_bridge(self):
        result = self.harness.run_bridge_smoke("hello jarvis")

        self.assertTrue(result["ok"])
        self.assertFalse(result["bridge_ok"])

    def test_bridge_smoke_preserves_existing_voice_smoke_fields(self):
        voice_result = self.harness.run_text_smoke("hello jarvis")
        bridge_result = self.harness.run_bridge_smoke("hello jarvis")

        for key in (
            "ok",
            "transcript_text",
            "response_text",
            "event_count",
            "session_status",
            "error_message",
        ):
            self.assertEqual(bridge_result[key], voice_result[key])

    def test_bridge_smoke_is_deterministic(self):
        first = self.harness.run_bridge_smoke("hello jarvis")
        second = self.harness.run_bridge_smoke("hello jarvis")

        self.assertEqual(first, second)

    def test_bridge_smoke_with_injected_bridge_remains_fail_closed(self):
        harness = VoiceSmokeHarness(runtime_bridge=VoiceRuntimeBridge())

        result = harness.run_bridge_smoke("hello jarvis", run_id="run-1")

        self.assertFalse(result["bridge_ok"])
        self.assertEqual(result["bridge_status"], "blocked")
        self.assertEqual(result["bridge_availability"], "not_available")

    def test_bridge_smoke_rejects_missing_run_id(self):
        with self.assertRaises(ValueError) as error:
            self.harness.run_bridge_smoke("hello jarvis", run_id="")

        self.assertEqual(str(error.exception), "missing_run_id")

    def test_bridge_smoke_run_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            self.harness.run_bridge_smoke("hello jarvis")

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def _fresh_voice_smoke_import(self):
        for module_name in list(sys.modules):
            if module_name == "core.services.voice_smoke":
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.services.voice_smoke")


if __name__ == "__main__":
    unittest.main()
