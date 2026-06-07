import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.voice import (
    STTRequest,
    STTResult,
    TTSRequest,
    TTSResult,
    VoiceInput,
    VoiceResponse,
    VoiceResponseReady,
    VoiceSessionClosed,
    VoiceSessionStarted,
    VoiceStageStatus,
    VoiceTranscript,
    VoiceTranscriptReady,
    VoiceTurnCompleted,
    VoiceTurnResult,
    VoiceTurnStarted,
)
from core.services.voice_adapters import (
    NullSpeechToTextAdapter,
    NullTextToSpeechAdapter,
)
from core.services.voice_events import VoiceEventPublisher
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


class _FakeSTTAdapter:
    ADAPTER_NAME = "FakeSTTAdapter"

    def transcribe(self, request: STTRequest) -> STTResult:
        if request.voice_input.duration_ms == 0:
            return STTResult(
                result_id=f"fake-stt-result-{request.request_id}",
                request_id=request.request_id,
                status="empty",
                duration_ms=0,
                metadata={"adapter": self.ADAPTER_NAME},
            )

        transcript = VoiceTranscript(
            transcript_id=f"fake-stt-transcript-{request.request_id}",
            input_id=request.voice_input.input_id,
            text=f"fake-stt:{request.voice_input.input_id}",
            language=request.language_hint or "und",
            confidence=1.0,
            is_final=True,
        )
        return STTResult(
            result_id=f"fake-stt-result-{request.request_id}",
            request_id=request.request_id,
            status="completed",
            transcript=transcript,
            duration_ms=request.voice_input.duration_ms,
            metadata={"adapter": self.ADAPTER_NAME},
        )


class _FakeTTSAdapter:
    ADAPTER_NAME = "FakeTTSAdapter"

    def synthesize(self, request: TTSRequest) -> TTSResult:
        response = VoiceResponse(
            response_id=f"fake-tts-response-{request.request_id}",
            text=request.text,
            mime_type=request.mime_type,
            duration_ms=len(request.text) * 10,
            voice_id=request.voice_id or "fake-voice",
        )
        return TTSResult(
            result_id=f"fake-tts-result-{request.request_id}",
            request_id=request.request_id,
            status="completed",
            response=response,
            duration_ms=response.duration_ms,
            metadata={"adapter": self.ADAPTER_NAME},
        )


class _FailingSTTAdapter:
    ADAPTER_NAME = "FailingSTTAdapter"

    def transcribe(self, request: STTRequest) -> STTResult:
        return STTResult(
            result_id=f"failing-stt-result-{request.request_id}",
            request_id=request.request_id,
            status="failed",
            error_message="stt_failed",
            duration_ms=0,
            metadata={
                "adapter": self.ADAPTER_NAME,
                "blocked_reason": "backend_not_available",
            },
        )


class _RecordingFailingSTTAdapter(_FailingSTTAdapter):
    def __init__(self):
        self.calls = []

    def transcribe(self, request: STTRequest) -> STTResult:
        self.calls.append(request)
        return super().transcribe(request)


class _FailingTTSAdapter:
    ADAPTER_NAME = "FailingTTSAdapter"

    def synthesize(self, request: TTSRequest) -> TTSResult:
        return TTSResult(
            result_id=f"failing-tts-result-{request.request_id}",
            request_id=request.request_id,
            status="failed",
            error_message="tts_failed",
            duration_ms=0,
            metadata={
                "adapter": self.ADAPTER_NAME,
                "blocked_reason": "backend_not_wired",
            },
        )


class VoicePipelineTests(unittest.TestCase):
    def setUp(self):
        self.session_service = VoiceSessionService()
        self.stt_adapter = _RecordingSTTAdapter()
        self.tts_adapter = _RecordingTTSAdapter()
        self.event_publisher = VoiceEventPublisher()
        self.pipeline = VoicePipeline(
            self.session_service,
            self.stt_adapter,
            self.tts_adapter,
            self.event_publisher,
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

    def test_failed_stt_blocks_tts(self):
        stt_adapter = _RecordingFailingSTTAdapter()
        tts_adapter = _RecordingTTSAdapter()
        pipeline = VoicePipeline(
            VoiceSessionService(),
            stt_adapter,
            tts_adapter,
            VoiceEventPublisher(),
        )
        session = pipeline.start_session()
        voice_input = self._voice_input(session.session_id)

        pipeline.process_input(session.session_id, voice_input)

        self.assertEqual(len(stt_adapter.calls), 1)
        self.assertEqual(len(tts_adapter.calls), 0)

    def test_failed_stt_returns_failed_turn(self):
        pipeline = VoicePipeline(
            VoiceSessionService(),
            _FailingSTTAdapter(),
            _RecordingTTSAdapter(),
            VoiceEventPublisher(),
        )
        session = pipeline.start_session()
        voice_input = self._voice_input(session.session_id)

        result = pipeline.process_input(session.session_id, voice_input)

        self.assertEqual(result.status, "failed")
        self.assertIsNone(result.transcript)
        self.assertIsNone(result.response)
        self.assertEqual(result.error_message, "stt_failed")

    def test_failed_tts_returns_failed_turn(self):
        pipeline = VoicePipeline(
            VoiceSessionService(),
            _FakeSTTAdapter(),
            _FailingTTSAdapter(),
            VoiceEventPublisher(),
        )
        session = pipeline.start_session()
        voice_input = self._voice_input(session.session_id)

        result = pipeline.process_input(session.session_id, voice_input)

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.transcript.text, "fake-stt:input-1")
        self.assertIsNone(result.response)
        self.assertEqual(result.error_message, "tts_failed")

    def test_failed_stt_prefers_explicit_error_message_over_blocked_reason(self):
        class _MetadataOnlyFailingSTTAdapter:
            ADAPTER_NAME = "MetadataOnlyFailingSTTAdapter"

            def transcribe(self, request: STTRequest) -> STTResult:
                return STTResult(
                    result_id=f"metadata-stt-result-{request.request_id}",
                    request_id=request.request_id,
                    status="failed",
                    duration_ms=0,
                    metadata={"blocked_reason": "backend_not_available"},
                )

        pipeline = VoicePipeline(
            VoiceSessionService(),
            _MetadataOnlyFailingSTTAdapter(),
            _RecordingTTSAdapter(),
            VoiceEventPublisher(),
        )
        session = pipeline.start_session()
        result = pipeline.process_input(
            session.session_id,
            self._voice_input(session.session_id),
        )

        self.assertEqual(result.status, VoiceStageStatus.FAILED)
        self.assertEqual(result.error_message, "backend_not_available")

    def test_failed_stt_events_reflect_failed_turn_completion(self):
        publisher = VoiceEventPublisher()
        pipeline = VoicePipeline(
            VoiceSessionService(),
            _FailingSTTAdapter(),
            _RecordingTTSAdapter(),
            publisher,
        )
        session = pipeline.start_session()
        voice_input = self._voice_input(session.session_id)
        result = pipeline.process_input(session.session_id, voice_input)
        pipeline.close_session(session.session_id)

        events = publisher.list_events()
        event_types = [type(event) for event in events]

        self.assertEqual(
            event_types,
            [
                VoiceSessionStarted,
                VoiceTurnStarted,
                VoiceTurnCompleted,
                VoiceSessionClosed,
            ],
        )
        self.assertNotIn(VoiceTranscriptReady, event_types)
        self.assertNotIn(VoiceResponseReady, event_types)
        self.assertEqual(events[2].status, "failed")
        self.assertEqual(events[2].turn_id, result.turn_id)

    def test_failed_tts_events_reflect_failed_turn_completion(self):
        publisher = VoiceEventPublisher()
        pipeline = VoicePipeline(
            VoiceSessionService(),
            _FakeSTTAdapter(),
            _FailingTTSAdapter(),
            publisher,
        )
        session = pipeline.start_session()
        voice_input = self._voice_input(session.session_id)
        result = pipeline.process_input(session.session_id, voice_input)
        pipeline.close_session(session.session_id)

        events = publisher.list_events()
        event_types = [type(event) for event in events]

        self.assertEqual(
            event_types,
            [
                VoiceSessionStarted,
                VoiceTurnStarted,
                VoiceTranscriptReady,
                VoiceTurnCompleted,
                VoiceSessionClosed,
            ],
        )
        self.assertNotIn(VoiceResponseReady, event_types)
        self.assertEqual(events[3].status, "failed")
        self.assertEqual(events[3].turn_id, result.turn_id)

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
            VoiceEventPublisher(),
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

    def test_session_lifecycle_publishes_event_sequence(self):
        session = self.pipeline.start_session()
        voice_input = self._voice_input(session.session_id)
        self.pipeline.process_input(session.session_id, voice_input)
        self.pipeline.close_session(session.session_id)

        events = self.event_publisher.list_events()
        event_types = [type(event) for event in events]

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

    def test_event_counts_for_single_turn_session(self):
        session = self.pipeline.start_session()
        voice_input = self._voice_input(session.session_id)
        self.pipeline.process_input(session.session_id, voice_input)
        self.pipeline.close_session(session.session_id)

        self.assertEqual(len(self.event_publisher.list_events()), 6)

    def test_event_counts_for_empty_turn_session(self):
        session = self.pipeline.start_session()
        voice_input = self._voice_input(session.session_id, duration_ms=0)
        self.pipeline.process_input(session.session_id, voice_input)
        self.pipeline.close_session(session.session_id)

        events = self.event_publisher.list_events()
        event_types = [type(event) for event in events]

        self.assertEqual(len(events), 5)
        self.assertNotIn(VoiceTranscriptReady, event_types)

    def test_event_payloads_are_correct(self):
        session = self.pipeline.start_session()
        voice_input = self._voice_input(session.session_id)
        result = self.pipeline.process_input(session.session_id, voice_input)
        self.pipeline.close_session(session.session_id)

        events = self.event_publisher.list_events()
        session_started, turn_started, transcript_ready, response_ready, turn_completed, session_closed = events

        self.assertEqual(session_started.event_id, f"event-session-started-{session.session_id}")
        self.assertEqual(session_started.session_id, session.session_id)
        self.assertEqual(session_started.created_at, session.started_at)

        self.assertEqual(turn_started.event_id, f"event-turn-started-{result.turn_id}")
        self.assertEqual(turn_started.session_id, session.session_id)
        self.assertEqual(turn_started.turn_id, result.turn_id)

        self.assertEqual(
            transcript_ready.event_id,
            f"event-transcript-ready-{result.turn_id}",
        )
        self.assertEqual(transcript_ready.session_id, session.session_id)
        self.assertEqual(transcript_ready.turn_id, result.turn_id)
        self.assertEqual(
            transcript_ready.transcript_id,
            result.transcript.transcript_id,
        )

        self.assertEqual(
            response_ready.event_id,
            f"event-response-ready-{result.turn_id}",
        )
        self.assertEqual(response_ready.session_id, session.session_id)
        self.assertEqual(response_ready.turn_id, result.turn_id)
        self.assertEqual(
            response_ready.response_id,
            result.response.response_id,
        )

        self.assertEqual(
            turn_completed.event_id,
            f"event-turn-completed-{result.turn_id}",
        )
        self.assertEqual(turn_completed.session_id, session.session_id)
        self.assertEqual(turn_completed.turn_id, result.turn_id)
        self.assertEqual(turn_completed.status, "completed")

        closed_session = self.session_service.get_session(session.session_id)
        self.assertEqual(
            session_closed.event_id,
            f"event-session-closed-{session.session_id}",
        )
        self.assertEqual(session_closed.session_id, session.session_id)
        self.assertEqual(session_closed.created_at, closed_session.ended_at)

    def test_empty_turn_event_payloads_are_correct(self):
        session = self.pipeline.start_session()
        voice_input = self._voice_input(session.session_id, duration_ms=0)
        result = self.pipeline.process_input(session.session_id, voice_input)
        self.pipeline.close_session(session.session_id)

        turn_completed = self.event_publisher.list_events()[3]

        self.assertIsInstance(turn_completed, VoiceTurnCompleted)
        self.assertEqual(turn_completed.turn_id, result.turn_id)
        self.assertEqual(turn_completed.status, "empty")

    def test_pipeline_accepts_protocol_compatible_fake_adapters(self):
        pipeline = VoicePipeline(
            VoiceSessionService(),
            _FakeSTTAdapter(),
            _FakeTTSAdapter(),
            VoiceEventPublisher(),
        )
        session = pipeline.start_session()
        voice_input = self._voice_input(session.session_id)

        result = pipeline.process_input(session.session_id, voice_input)

        self.assertEqual(result.status, "completed")
        self.assertEqual(result.transcript.text, "fake-stt:input-1")
        self.assertEqual(result.response.text, "null-pipeline:fake-stt:input-1")

    def test_pipeline_rejects_non_protocol_stt_adapter(self):
        with self.assertRaises(ValueError) as error:
            VoicePipeline(
                VoiceSessionService(),
                object(),
                _FakeTTSAdapter(),
                VoiceEventPublisher(),
            )

        self.assertEqual(
            str(error.exception),
            "stt_adapter_must_implement_speech_to_text",
        )

    def test_pipeline_rejects_non_protocol_tts_adapter(self):
        with self.assertRaises(ValueError) as error:
            VoicePipeline(
                VoiceSessionService(),
                _FakeSTTAdapter(),
                object(),
                VoiceEventPublisher(),
            )

        self.assertEqual(
            str(error.exception),
            "tts_adapter_must_implement_text_to_speech",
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
                VoiceEventPublisher(),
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
