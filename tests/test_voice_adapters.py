import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.voice import STTRequest, TTSRequest, VoiceInput
from core.ports.voice import SpeechToText, TextToSpeech
from core.services.voice_adapters import (
    NullSpeechToTextAdapter,
    NullTextToSpeechAdapter,
    NullVoiceActivityDetector,
    NullWakeDetector,
)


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


class VoiceAdapterTests(unittest.TestCase):
    def setUp(self):
        self.stt = NullSpeechToTextAdapter()
        self.tts = NullTextToSpeechAdapter()
        self.wake = NullWakeDetector()
        self.vad = NullVoiceActivityDetector()

    def test_adapter_instantiation(self):
        self.assertEqual(self.stt.ADAPTER_NAME, "NullSpeechToTextAdapter")
        self.assertEqual(self.tts.ADAPTER_NAME, "NullTextToSpeechAdapter")
        self.assertEqual(self.wake.ADAPTER_NAME, "NullWakeDetector")
        self.assertEqual(self.vad.ADAPTER_NAME, "NullVoiceActivityDetector")

    def test_null_stt_returns_valid_stt_result(self):
        request = self._stt_request(input_id="input-1", duration_ms=1000)
        result = self.stt.transcribe(request)

        self.assertEqual(result.request_id, "stt-request-1")
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.result_id, "null-stt-result-stt-request-1")
        self.assertEqual(result.transcript.text, "null-stt:input-1")
        self.assertEqual(result.transcript.input_id, "input-1")
        self.assertEqual(result.metadata["adapter"], "NullSpeechToTextAdapter")

    def test_null_stt_empty_input_returns_empty_status(self):
        request = self._stt_request(input_id="input-empty", duration_ms=0)
        result = self.stt.transcribe(request)

        self.assertEqual(result.status, "empty")
        self.assertIsNone(result.transcript)
        self.assertEqual(result.duration_ms, 0)

    def test_null_tts_returns_valid_tts_result(self):
        request = TTSRequest(
            request_id="tts-request-1",
            text="ready",
            mime_type="audio/wav",
            voice_id="en-GB-RyanNeural",
        )
        result = self.tts.synthesize(request)

        self.assertEqual(result.request_id, "tts-request-1")
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.result_id, "null-tts-result-tts-request-1")
        self.assertEqual(result.response.text, "ready")
        self.assertEqual(result.response.mime_type, "audio/wav")
        self.assertEqual(result.response.voice_id, "en-GB-RyanNeural")
        self.assertEqual(result.response.duration_ms, 50)
        self.assertEqual(result.metadata["adapter"], "NullTextToSpeechAdapter")

    def test_null_tts_uses_default_voice_id(self):
        request = TTSRequest(
            request_id="tts-request-2",
            text="ok",
            mime_type="audio/wav",
        )
        result = self.tts.synthesize(request)

        self.assertEqual(result.response.voice_id, "null-voice")

    def test_stt_outputs_are_deterministic(self):
        request = self._stt_request(input_id="input-1", duration_ms=750)

        first = self.stt.transcribe(request)
        second = self.stt.transcribe(request)

        self.assertEqual(
            self._stable_stt_result(first),
            self._stable_stt_result(second),
        )

    def test_tts_outputs_are_deterministic(self):
        request = TTSRequest(
            request_id="tts-request-1",
            text="ready",
            mime_type="audio/wav",
        )

        first = self.tts.synthesize(request)
        second = self.tts.synthesize(request)

        self.assertEqual(first.to_dict(), second.to_dict())

    def test_stt_rejects_invalid_request_type(self):
        with self.assertRaises(ValueError) as error:
            self.stt.transcribe({"request_id": "bad"})

        self.assertEqual(str(error.exception), "request_must_be_stt_request")

    def test_tts_rejects_invalid_request_type(self):
        with self.assertRaises(ValueError) as error:
            self.tts.synthesize({"request_id": "bad"})

        self.assertEqual(str(error.exception), "request_must_be_tts_request")

    def test_stt_adapter_exposes_transcribe_method(self):
        self.assertTrue(callable(self.stt.transcribe))

    def test_tts_adapter_exposes_synthesize_method(self):
        self.assertTrue(callable(self.tts.synthesize))

    def test_null_stt_satisfies_speech_to_text_port(self):
        self.assertIsInstance(self.stt, SpeechToText)

    def test_null_tts_satisfies_text_to_speech_port(self):
        self.assertIsInstance(self.tts, TextToSpeech)

    def test_null_wake_detector_returns_valid_result(self):
        result = self.wake.poll(timeout_ms=500)

        self.assertFalse(self.wake.poll(timeout_ms=0).detected)
        self.assertTrue(result.detected)
        self.assertEqual(result.status, "detected")
        self.assertEqual(result.detection_id, "null-wake-detection-500")
        self.assertEqual(result.wake_word, "null-wake")
        self.assertEqual(result.metadata["adapter"], "NullWakeDetector")

    def test_null_vad_returns_valid_result(self):
        voice_input = self._voice_input(input_id="input-1", duration_ms=1000)
        result = self.vad.detect(voice_input)

        self.assertTrue(result.active)
        self.assertEqual(result.status, "active")
        self.assertEqual(result.result_id, "null-vad-result-input-1")
        self.assertEqual(result.input_id, "input-1")
        self.assertEqual(result.duration_ms, 1000)
        self.assertEqual(result.metadata["adapter"], "NullVoiceActivityDetector")

    def test_null_vad_inactive_for_zero_duration(self):
        voice_input = self._voice_input(input_id="input-empty", duration_ms=0)
        result = self.vad.detect(voice_input)

        self.assertFalse(result.active)
        self.assertEqual(result.status, "inactive")

    def test_wake_outputs_are_deterministic(self):
        first = self.wake.poll(timeout_ms=250)
        second = self.wake.poll(timeout_ms=250)

        self.assertEqual(first.to_dict(), second.to_dict())

    def test_vad_outputs_are_deterministic(self):
        voice_input = self._voice_input(input_id="input-1", duration_ms=750)

        first = self.vad.detect(voice_input)
        second = self.vad.detect(voice_input)

        self.assertEqual(first.to_dict(), second.to_dict())

    def test_wake_rejects_invalid_timeout(self):
        with self.assertRaises(ValueError) as error:
            self.wake.poll(timeout_ms=-1)

        self.assertEqual(str(error.exception), "invalid_timeout_ms")

    def test_vad_rejects_invalid_voice_input(self):
        with self.assertRaises(ValueError) as error:
            self.vad.detect({"input_id": "bad"})

        self.assertEqual(str(error.exception), "voice_input_must_be_voice_input")

    def test_wake_adapter_exposes_poll_method(self):
        self.assertTrue(callable(self.wake.poll))

    def test_vad_adapter_exposes_detect_method(self):
        self.assertTrue(callable(self.vad.detect))

    def test_importing_voice_adapters_does_not_import_protected_modules(self):
        self._fresh_voice_adapters_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_adapters_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            NullSpeechToTextAdapter()
            NullTextToSpeechAdapter()
            NullWakeDetector()
            NullVoiceActivityDetector()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def _fresh_voice_adapters_import(self):
        for module_name in list(sys.modules):
            if module_name == "core.services.voice_adapters":
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.services.voice_adapters")

    def _stt_request(self, input_id, duration_ms):
        return STTRequest(
            request_id="stt-request-1",
            voice_input=self._voice_input(input_id, duration_ms),
            language_hint="en",
        )

    def _voice_input(self, input_id, duration_ms):
        return VoiceInput(
            input_id=input_id,
            session_id="session-1",
            source="buffer",
            mime_type="audio/wav",
            duration_ms=duration_ms,
        )

    def _stable_stt_result(self, result):
        payload = result.to_dict()
        if payload.get("transcript") is not None:
            payload["transcript"].pop("created_at", None)
        return payload


if __name__ == "__main__":
    unittest.main()
