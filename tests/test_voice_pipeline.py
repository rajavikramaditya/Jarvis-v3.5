import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.voice import VoiceInput, VoiceTurnResult
from core.services.voice_adapters import (
    NullSpeechToTextAdapter,
    NullTextToSpeechAdapter,
)
from core.services.voice_pipeline import VoicePipeline
from core.services.voice_session import VoiceSessionService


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


class _RecordingSTTAdapter(NullSpeechToTextAdapter):
    def __init__(self):
        super().__init__()
        self.calls = []

    def transcribe(self, request):
        self.calls.append(request)
        return super().transcribe(request)


class _RecordingTTSAdapter(NullTextToSpeechAdapter):
    def __init__(self):
        super().__init__()
        self.calls = []

    def synthesize(self, request):
        self.calls.append(request)
        return super().synthesize(request)


class VoicePipelineTests(unittest.TestCase):
    def setUp(self):
        self.session_service = VoiceSessionService()
        self.stt_adapter = _RecordingSTTAdapter()
        self.tts_adapter = _RecordingTTSAdapter()
        self.pipeline = VoicePipeline(
            self.session_service,
            self.stt_adapter,
            self.tts_adapter,
        )

    def test_start_process_close_flow_works(self):
        session = self.pipeline.start_session()
        voice_input = self._voice_input(session.session_id)
        result = self.pipeline.process_input(session.session_id, voice_input)
        closed = self.pipeline.close_session(session.session_id)

        self.assertEqual(session.status, "active")
        self.assertEqual(result.status, "completed")
        self.assertEqual(closed.status, "ended")
        self.assertIsNotNone(closed.ended_at)

    def test_stt_and_tts_adapters_are_called(self):
        session = self.pipeline.start_session()
        voice_input = self._voice_input(session.session_id)

        self.pipeline.process_input(session.session_id, voice_input)

        self.assertEqual(len(self.stt_adapter.calls), 1)
        self.assertEqual(len(self.tts_adapter.calls), 1)
        self.assertEqual(
            self.stt_adapter.calls[0].voice_input.input_id,
            voice_input.input_id,
        )
        self.assertEqual(
            self.tts_adapter.calls[0].text,
            "null-pipeline:null-stt:input-1",
        )

    def test_process_input_returns_voice_turn_result(self):
        session = self.pipeline.start_session()
        voice_input = self._voice_input(session.session_id)

        result = self.pipeline.process_input(session.session_id, voice_input)

        self.assertIsInstance(result, VoiceTurnResult)
        self.assertEqual(result.session_id, session.session_id)
        self.assertEqual(result.turn_id, "voice-turn-1")
        self.assertEqual(result.voice_input.input_id, voice_input.input_id)
        self.assertEqual(result.transcript.text, "null-stt:input-1")
        self.assertEqual(result.response.text, "null-pipeline:null-stt:input-1")

    def test_empty_input_returns_empty_turn_status(self):
        session = self.pipeline.start_session()
        voice_input = self._voice_input(session.session_id, duration_ms=0)

        result = self.pipeline.process_input(session.session_id, voice_input)

        self.assertEqual(result.status, "empty")
        self.assertIsNone(result.transcript)
        self.assertEqual(result.response.text, "null-pipeline:empty")
        self.assertEqual(self.tts_adapter.calls[0].text, "null-pipeline:empty")

    def test_unknown_session_is_rejected(self):
        voice_input = self._voice_input("missing-session")

        with self.assertRaises(ValueError) as error:
            self.pipeline.process_input("missing-session", voice_input)

        self.assertEqual(str(error.exception), "unknown_session")

    def test_session_id_mismatch_is_rejected(self):
        session = self.pipeline.start_session()
        voice_input = self._voice_input("other-session")

        with self.assertRaises(ValueError) as error:
            self.pipeline.process_input(session.session_id, voice_input)

        self.assertEqual(str(error.exception), "session_id_mismatch")

    def test_closed_session_is_rejected(self):
        session = self.pipeline.start_session()
        voice_input = self._voice_input(session.session_id)
        self.pipeline.close_session(session.session_id)

        with self.assertRaises(ValueError) as error:
            self.pipeline.process_input(session.session_id, voice_input)

        self.assertEqual(str(error.exception), "session_not_active")

    def test_process_input_is_deterministic(self):
        first_session = self.pipeline.start_session()
        first_input = self._voice_input(first_session.session_id)
        first_result = self.pipeline.process_input(
            first_session.session_id,
            first_input,
        )

        second_session_service = VoiceSessionService()
        second_stt = _RecordingSTTAdapter()
        second_tts = _RecordingTTSAdapter()
        second_pipeline = VoicePipeline(
            second_session_service,
            second_stt,
            second_tts,
        )
        second_session = second_pipeline.start_session()
        second_input = self._voice_input(second_session.session_id)
        second_result = second_pipeline.process_input(
            second_session.session_id,
            second_input,
        )

        self.assertEqual(
            self._stable_result(first_result),
            self._stable_result(second_result),
        )

    def test_importing_voice_pipeline_does_not_import_protected_modules(self):
        self._fresh_voice_pipeline_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_pipeline_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            VoicePipeline(
                VoiceSessionService(),
                NullSpeechToTextAdapter(),
                NullTextToSpeechAdapter(),
            )

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def _fresh_voice_pipeline_import(self):
        for module_name in list(sys.modules):
            if module_name == "core.services.voice_pipeline":
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.services.voice_pipeline")

    def _voice_input(self, session_id, duration_ms=1000, input_id="input-1"):
        return VoiceInput(
            input_id=input_id,
            session_id=session_id,
            source="buffer",
            mime_type="audio/wav",
            duration_ms=duration_ms,
            locale="en-US",
        )

    def _stable_result(self, result):
        payload = result.to_dict()
        payload.pop("turn_id", None)
        payload.pop("created_at", None)
        if payload["voice_input"] is not None:
            payload["voice_input"].pop("captured_at", None)
        if payload["transcript"] is not None:
            payload["transcript"].pop("created_at", None)
            payload["transcript"].pop("transcript_id", None)
        if payload["response"] is not None:
            payload["response"].pop("created_at", None)
            payload["response"].pop("response_id", None)
        return payload


if __name__ == "__main__":
    unittest.main()
