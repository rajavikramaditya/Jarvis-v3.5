import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.adapters.voice_local import (
    BACKEND_NOT_AVAILABLE,
    PiperTTSAdapter,
    WhisperSTTAdapter,
)
from core.contracts.voice import (
    VoiceInput,
    VoiceLocalConfig,
    VoiceResponseReady,
    VoiceSessionClosed,
    VoiceSessionStarted,
    VoiceTranscriptReady,
    VoiceTurnCompleted,
    VoiceTurnResult,
    VoiceTurnStarted,
)
from core.services.voice_adapters import (
    NullSpeechToTextAdapter,
    NullTextToSpeechAdapter,
)
from core.services.voice_loop import VoiceLoop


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


class VoiceLoopTests(unittest.TestCase):
    def test_start_and_stop(self):
        loop = VoiceLoop(VoiceLocalConfig())

        session = loop.start()

        self.assertTrue(loop._running)
        self.assertEqual(session.status, "active")
        self.assertEqual(session.session_id, "voice-session-1")

        closed = loop.stop()

        self.assertFalse(loop._running)
        self.assertEqual(closed.status, "ended")
        self.assertIsNotNone(closed.ended_at)

    def test_stop_without_start_is_rejected(self):
        loop = VoiceLoop(VoiceLocalConfig())

        with self.assertRaises(ValueError) as error:
            loop.stop()

        self.assertEqual(str(error.exception), "voice_loop_not_running")

    def test_start_twice_is_rejected(self):
        loop = VoiceLoop(VoiceLocalConfig())
        loop.start()

        with self.assertRaises(ValueError) as error:
            loop.start()

        self.assertEqual(str(error.exception), "voice_loop_already_running")

    def test_run_once_returns_voice_turn_result(self):
        loop = VoiceLoop(VoiceLocalConfig())
        loop.start()

        result = loop.run_once(self._voice_input(source="buffer"))

        self.assertIsInstance(result, VoiceTurnResult)
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.transcript.text, "null-stt:input-1")

        loop.stop()

    def test_run_once_without_start_is_rejected(self):
        loop = VoiceLoop(VoiceLocalConfig())

        with self.assertRaises(ValueError) as error:
            loop.run_once(self._voice_input(source="buffer"))

        self.assertEqual(str(error.exception), "voice_loop_not_running")

    def test_run_once_emits_events(self):
        loop = VoiceLoop(VoiceLocalConfig())
        loop.start()
        loop.run_once(self._voice_input(source="file"))
        loop.stop()

        event_types = [type(event) for event in loop.event_publisher.list_events()]

        self.assertEqual(
            event_types,
            [
                VoiceSessionStarted,
                VoiceTurnStarted,
                VoiceTranscriptReady,
                VoiceResponseReady,
                VoiceTurnCompleted,
                VoiceSessionClosed,
            ],
        )

    def test_disabled_config_uses_null_adapters(self):
        loop = VoiceLoop(VoiceLocalConfig())

        self.assertIsInstance(loop.pipeline.stt_adapter, NullSpeechToTextAdapter)
        self.assertIsInstance(loop.pipeline.tts_adapter, NullTextToSpeechAdapter)

    def test_enabled_config_uses_local_skeleton_adapters(self):
        loop = VoiceLoop(VoiceLocalConfig(enabled=True))

        self.assertIsInstance(loop.pipeline.stt_adapter, WhisperSTTAdapter)
        self.assertIsInstance(loop.pipeline.tts_adapter, PiperTTSAdapter)

    def test_enabled_config_run_once_is_safe(self):
        loop = VoiceLoop(VoiceLocalConfig(enabled=True))
        loop.start()

        result = loop.run_once(self._voice_input(source="buffer"))

        self.assertEqual(result.status, "failed")
        self.assertIsNone(result.transcript)
        self.assertIsNone(result.response)
        self.assertEqual(result.error_message, BACKEND_NOT_AVAILABLE)

        loop.stop()

    def test_microphone_input_is_rejected(self):
        loop = VoiceLoop(VoiceLocalConfig())
        loop.start()

        with self.assertRaises(ValueError) as error:
            loop.run_once(self._voice_input(source="microphone"))

        self.assertEqual(str(error.exception), "invalid_voice_input_source")

        loop.stop()

    def test_run_once_binds_session_id(self):
        loop = VoiceLoop(VoiceLocalConfig())
        session = loop.start()

        result = loop.run_once(
            self._voice_input(source="buffer", session_id="other-session"),
        )

        self.assertEqual(result.session_id, session.session_id)

        loop.stop()

    def test_importing_voice_loop_does_not_import_protected_modules(self):
        self._fresh_voice_loop_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_loop_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            VoiceLoop(VoiceLocalConfig())

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def _fresh_voice_loop_import(self):
        for module_name in list(sys.modules):
            if module_name == "core.services.voice_loop":
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.services.voice_loop")

    def _voice_input(self, source="buffer", session_id="session-placeholder", input_id="input-1"):
        return VoiceInput(
            input_id=input_id,
            session_id=session_id,
            source=source,
            mime_type="audio/wav",
            duration_ms=1000,
            locale="en-US",
        )


if __name__ == "__main__":
    unittest.main()
