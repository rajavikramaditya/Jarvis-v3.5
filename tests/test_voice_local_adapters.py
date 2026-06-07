import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.adapters.voice_local import (
    BACKEND_NOT_AVAILABLE,
    BACKEND_NOT_WIRED,
    PiperTTSAdapter,
    WhisperSTTAdapter,
)
from core.contracts.voice import STTRequest, TTSRequest, VoiceInput
from core.ports.voice import SpeechToText, TextToSpeech
from core.services.voice_pipeline import VoicePipeline
from core.services.voice_events import VoiceEventPublisher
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


class VoiceLocalAdapterTests(unittest.TestCase):
    def setUp(self):
        self.stt = WhisperSTTAdapter()
        self.tts = PiperTTSAdapter()

    def test_adapter_instantiation(self):
        self.assertEqual(self.stt.ADAPTER_NAME, "WhisperSTTAdapter")
        self.assertEqual(self.tts.ADAPTER_NAME, "PiperTTSAdapter")

    def test_whisper_adapter_satisfies_speech_to_text_port(self):
        self.assertIsInstance(self.stt, SpeechToText)

    def test_piper_adapter_satisfies_text_to_speech_port(self):
        self.assertIsInstance(self.tts, TextToSpeech)

    def test_whisper_returns_not_available_when_backend_missing(self):
        request = self._stt_request(input_id="input-1", duration_ms=1000)
        result = self.stt.transcribe(request)

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_message, "backend_not_available")
        self.assertIsNone(result.transcript)
        self.assertEqual(result.metadata["availability"], "not_available")
        self.assertTrue(result.metadata["blocked"])
        self.assertEqual(result.metadata["blocked_reason"], BACKEND_NOT_AVAILABLE)
        self.assertEqual(result.metadata["backend"], "whisper")
        self.assertEqual(result.metadata["adapter"], "WhisperSTTAdapter")
        self.assertIsNone(result.metadata["model_path"])

    def test_piper_returns_not_available_when_backend_missing(self):
        request = TTSRequest(
            request_id="tts-request-1",
            text="ready",
            mime_type="audio/wav",
            voice_id="en-US",
        )
        result = self.tts.synthesize(request)

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_message, "backend_not_available")
        self.assertIsNone(result.response)
        self.assertEqual(result.metadata["availability"], "not_available")
        self.assertTrue(result.metadata["blocked"])
        self.assertEqual(result.metadata["blocked_reason"], BACKEND_NOT_AVAILABLE)
        self.assertEqual(result.metadata["backend"], "piper")
        self.assertEqual(result.metadata["adapter"], "PiperTTSAdapter")
        self.assertIsNone(result.metadata["model_path"])

    def test_whisper_rejects_invalid_request_type(self):
        with self.assertRaises(ValueError) as error:
            self.stt.transcribe({"request_id": "bad"})

        self.assertEqual(str(error.exception), "request_must_be_stt_request")

    def test_piper_rejects_invalid_request_type(self):
        with self.assertRaises(ValueError) as error:
            self.tts.synthesize({"request_id": "bad"})

        self.assertEqual(str(error.exception), "request_must_be_tts_request")

    def test_whisper_outputs_are_deterministic(self):
        request = self._stt_request(input_id="input-1", duration_ms=750)

        first = self.stt.transcribe(request)
        second = self.stt.transcribe(request)

        self.assertEqual(first.to_dict(), second.to_dict())

    def test_piper_outputs_are_deterministic(self):
        request = TTSRequest(
            request_id="tts-request-1",
            text="ready",
            mime_type="audio/wav",
        )

        first = self.tts.synthesize(request)
        second = self.tts.synthesize(request)

        self.assertEqual(first.to_dict(), second.to_dict())

    def test_whisper_blocks_when_backend_flagged_available(self):
        adapter = WhisperSTTAdapter(backend_available=True)
        request = self._stt_request(input_id="input-1", duration_ms=1000)

        result = adapter.transcribe(request)

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_message, BACKEND_NOT_WIRED)
        self.assertEqual(result.metadata["availability"], "blocked")
        self.assertEqual(result.metadata["blocked_reason"], BACKEND_NOT_WIRED)
        self.assertEqual(result.metadata["backend"], "whisper")

    def test_piper_blocks_when_backend_flagged_available(self):
        adapter = PiperTTSAdapter(backend_available=True)
        request = TTSRequest(
            request_id="tts-request-1",
            text="ready",
            mime_type="audio/wav",
        )

        result = adapter.synthesize(request)

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_message, BACKEND_NOT_WIRED)
        self.assertEqual(result.metadata["availability"], "blocked")
        self.assertEqual(result.metadata["blocked_reason"], BACKEND_NOT_WIRED)
        self.assertEqual(result.metadata["backend"], "piper")

    def test_missing_model_paths_do_not_crash(self):
        stt = WhisperSTTAdapter(
            backend_available=True,
            model_path="/missing/stt-model.bin",
        )
        tts = PiperTTSAdapter(
            backend_available=False,
            model_path=None,
        )

        stt_result = stt.transcribe(self._stt_request(input_id="input-1", duration_ms=1000))
        tts_result = tts.synthesize(
            TTSRequest(
                request_id="tts-request-1",
                text="ready",
                mime_type="audio/wav",
            ),
        )

        self.assertEqual(stt_result.metadata["model_path"], "/missing/stt-model.bin")
        self.assertIsNone(tts_result.metadata["model_path"])
        self.assertEqual(stt_result.status, "failed")
        self.assertEqual(tts_result.status, "failed")

    def test_local_adapters_fail_closed_without_transcript_or_response(self):
        stt_result = self.stt.transcribe(
            self._stt_request(input_id="input-1", duration_ms=1000),
        )
        tts_result = self.tts.synthesize(
            TTSRequest(
                request_id="tts-request-1",
                text="ready",
                mime_type="audio/wav",
            ),
        )

        self.assertIsNone(stt_result.transcript)
        self.assertIsNone(tts_result.response)

    def test_voice_local_module_has_no_subprocess_references(self):
        source = self._fresh_voice_local_import().__file__
        text = Path(source).read_text(encoding="utf-8")
        non_comment_lines = [
            line
            for line in text.splitlines()
            if not line.strip().startswith("#")
        ]

        self.assertNotIn("subprocess", "\n".join(non_comment_lines))

    def test_pipeline_accepts_local_adapters(self):
        pipeline = VoicePipeline(
            VoiceSessionService(),
            WhisperSTTAdapter(),
            PiperTTSAdapter(),
            VoiceEventPublisher(),
        )
        session = pipeline.start_session()
        voice_input = self._voice_input(session.session_id, "input-1", 1000)

        result = pipeline.process_input(session.session_id, voice_input)

        self.assertEqual(result.status, "failed")
        self.assertIsNone(result.transcript)
        self.assertIsNone(result.response)
        self.assertEqual(result.error_message, BACKEND_NOT_AVAILABLE)

    def test_importing_voice_local_does_not_import_protected_modules(self):
        self._fresh_voice_local_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_voice_local_does_not_import_backend_packages(self):
        self._fresh_voice_local_import()

        backend_modules = {
            name
            for name in sys.modules
            if name == "whisper"
            or name.startswith("whisper.")
            or name == "piper"
            or name.startswith("piper.")
        }

        self.assertEqual(backend_modules, set())

    def test_constructing_voice_local_adapters_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            WhisperSTTAdapter()
            PiperTTSAdapter()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def _fresh_voice_local_import(self):
        for module_name in list(sys.modules):
            if module_name == "core.adapters.voice_local":
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.adapters.voice_local")

    def _stt_request(self, input_id, duration_ms):
        return STTRequest(
            request_id="stt-request-1",
            voice_input=self._voice_input("session-1", input_id, duration_ms),
            language_hint="en",
        )

    def _voice_input(self, session_id, input_id, duration_ms):
        return VoiceInput(
            input_id=input_id,
            session_id=session_id,
            source="buffer",
            mime_type="audio/wav",
            duration_ms=duration_ms,
        )


if __name__ == "__main__":
    unittest.main()
