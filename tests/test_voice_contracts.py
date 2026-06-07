import unittest

from core.contracts.voice import (
    BRIDGE_NOT_AVAILABLE,
    STTRequest,
    STTResult,
    TTSRequest,
    TTSResult,
    VADResult,
    VoiceInput,
    VoiceLocalConfig,
    VoiceResponse,
    VoiceResponseReady,
    VoiceRuntimeContext,
    VoiceRuntimeInspectionRequest,
    VoiceRuntimeInspectionResponse,
    VoiceRuntimeRequest,
    VoiceRuntimeResponse,
    VoiceSession,
    VoiceSessionClosed,
    VoiceSessionStarted,
    VoiceStageStatus,
    VoiceTranscript,
    VoiceTranscriptReady,
    VoiceTurn,
    VoiceTurnCompleted,
    VoiceTurnResult,
    VoiceTurnStarted,
    WakeDetectionResult,
)


class VoiceContractsTests(unittest.TestCase):
    def test_contract_creation(self):
        voice_input = self._voice_input()
        transcript = self._transcript(input_id=voice_input.input_id)
        response = self._response()
        turn = VoiceTurnResult(
            session_id="session-1",
            status="completed",
            voice_input=voice_input,
            transcript=transcript,
            response=response,
            duration_ms=1500,
        )

        self.assertEqual(voice_input.source, "microphone")
        self.assertEqual(transcript.text, "hello jarvis")
        self.assertEqual(response.mime_type, "audio/wav")
        self.assertEqual(turn.status, "completed")

    def test_serialization_round_trip(self):
        voice_input = self._voice_input(input_id="input-123")
        transcript = self._transcript(
            input_id="input-123",
            transcript_id="transcript-123",
        )
        response = self._response(response_id="response-123")
        turn = VoiceTurnResult(
            turn_id="turn-123",
            session_id="session-1",
            status="completed",
            voice_input=voice_input,
            transcript=transcript,
            response=response,
            duration_ms=1500,
        )

        restored_input = VoiceInput.from_dict(voice_input.to_dict())
        restored_transcript = VoiceTranscript.from_dict(transcript.to_dict())
        restored_response = VoiceResponse.from_dict(response.to_dict())
        restored_turn = VoiceTurnResult.from_dict(turn.to_dict())

        self.assertEqual(restored_input.input_id, "input-123")
        self.assertEqual(restored_transcript.transcript_id, "transcript-123")
        self.assertEqual(restored_response.response_id, "response-123")
        self.assertEqual(restored_turn.turn_id, "turn-123")
        self.assertEqual(restored_turn.voice_input.input_id, "input-123")
        self.assertEqual(restored_turn.transcript.text, "hello jarvis")
        self.assertEqual(restored_turn.response.text, "ready")

    def test_turn_result_accepts_nested_dict_payloads(self):
        turn = VoiceTurnResult(
            session_id="session-1",
            status="completed",
            voice_input=self._voice_input().to_dict(),
            transcript=self._transcript().to_dict(),
            response=self._response().to_dict(),
        )

        self.assertIsInstance(turn.voice_input, VoiceInput)
        self.assertIsInstance(turn.transcript, VoiceTranscript)
        self.assertIsInstance(turn.response, VoiceResponse)

    def test_metadata_is_copied(self):
        voice_input = self._voice_input(metadata={"channel": "front"})
        restored = VoiceInput.from_dict(voice_input.to_dict())

        voice_input.metadata["channel"] = "changed"

        self.assertEqual(restored.metadata["channel"], "front")

    def test_invalid_source_rejected(self):
        with self.assertRaises(ValueError) as error:
            self._voice_input(source="stream")

        self.assertEqual(str(error.exception), "invalid_source")

    def test_missing_session_id_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceInput(
                session_id="",
                source="microphone",
                mime_type="audio/wav",
                duration_ms=1000,
            )

        self.assertEqual(str(error.exception), "missing_session_id")

    def test_invalid_duration_ms_rejected(self):
        with self.assertRaises(ValueError) as error:
            self._voice_input(duration_ms=-1)

        self.assertEqual(str(error.exception), "invalid_duration_ms")

    def test_missing_transcript_text_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceTranscript(
                input_id="input-1",
                text="",
                language="en",
                confidence=0.9,
                is_final=True,
            )

        self.assertEqual(str(error.exception), "missing_text")

    def test_invalid_confidence_rejected(self):
        with self.assertRaises(ValueError) as error:
            self._transcript(confidence=1.5)

        self.assertEqual(str(error.exception), "invalid_confidence")

    def test_invalid_turn_status_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceTurnResult(
                session_id="session-1",
                status="pending",
            )

        self.assertEqual(str(error.exception), "invalid_status")

    def test_invalid_nested_turn_payload_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceTurnResult(
                session_id="session-1",
                status="completed",
                voice_input={"session_id": "session-1"},
            )

        self.assertEqual(str(error.exception), "invalid_source")

    def test_empty_turn_result_serializes_safely(self):
        turn = VoiceTurnResult(
            session_id="session-1",
            status="empty",
        )

        restored = VoiceTurnResult.from_dict(turn.to_dict())

        self.assertIsNone(restored.voice_input)
        self.assertIsNone(restored.transcript)
        self.assertIsNone(restored.response)
        self.assertEqual(restored.status, "empty")

    def test_session_creation_and_round_trip(self):
        session = VoiceSession(
            session_id="session-123",
            status="active",
            started_at="2026-06-06T10:00:00+00:00",
        )

        restored = VoiceSession.from_dict(session.to_dict())

        self.assertEqual(restored.session_id, "session-123")
        self.assertEqual(restored.status, "active")
        self.assertEqual(restored.started_at, "2026-06-06T10:00:00+00:00")
        self.assertIsNone(restored.ended_at)

    def test_session_with_ended_at_round_trip(self):
        session = VoiceSession(
            session_id="session-123",
            status="ended",
            started_at="2026-06-06T10:00:00+00:00",
            ended_at="2026-06-06T10:15:00+00:00",
        )

        restored = VoiceSession.from_dict(session.to_dict())

        self.assertEqual(restored.status, "ended")
        self.assertEqual(restored.ended_at, "2026-06-06T10:15:00+00:00")

    def test_turn_creation_and_round_trip(self):
        voice_input = self._voice_input(input_id="input-123")
        transcript = self._transcript(
            input_id="input-123",
            transcript_id="transcript-123",
        )
        response = self._response(response_id="response-123")
        turn = VoiceTurn(
            turn_id="turn-123",
            session_id="session-1",
            status="completed",
            input=voice_input,
            transcript=transcript,
            response=response,
        )

        restored = VoiceTurn.from_dict(turn.to_dict())

        self.assertEqual(restored.turn_id, "turn-123")
        self.assertEqual(restored.session_id, "session-1")
        self.assertEqual(restored.status, "completed")
        self.assertEqual(restored.input.input_id, "input-123")
        self.assertEqual(restored.transcript.text, "hello jarvis")
        self.assertEqual(restored.response.text, "ready")

    def test_turn_accepts_nested_dict_payloads(self):
        turn = VoiceTurn(
            session_id="session-1",
            status="completed",
            input=self._voice_input().to_dict(),
            transcript=self._transcript().to_dict(),
            response=self._response().to_dict(),
        )

        self.assertIsInstance(turn.input, VoiceInput)
        self.assertIsInstance(turn.transcript, VoiceTranscript)
        self.assertIsInstance(turn.response, VoiceResponse)

    def test_invalid_session_status_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceSession(
                session_id="session-1",
                status="pending",
                started_at="2026-06-06T10:00:00+00:00",
            )

        self.assertEqual(str(error.exception), "invalid_status")

    def test_missing_session_started_at_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceSession(
                session_id="session-1",
                status="active",
                started_at="",
            )

        self.assertEqual(str(error.exception), "missing_started_at")

    def test_missing_turn_session_id_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceTurn(
                session_id="",
                status="completed",
            )

        self.assertEqual(str(error.exception), "missing_session_id")

    def test_invalid_turn_nested_input_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceTurn(
                session_id="session-1",
                status="completed",
                input={"session_id": "session-1"},
            )

        self.assertEqual(str(error.exception), "invalid_source")

    def test_stt_request_creation_and_round_trip(self):
        voice_input = self._voice_input(input_id="input-123")
        request = STTRequest(
            request_id="stt-request-1",
            voice_input=voice_input,
            language_hint="en",
            metadata={"adapter": "test"},
        )

        restored = STTRequest.from_dict(request.to_dict())

        self.assertEqual(restored.request_id, "stt-request-1")
        self.assertEqual(restored.voice_input.input_id, "input-123")
        self.assertEqual(restored.language_hint, "en")
        self.assertEqual(restored.metadata["adapter"], "test")

    def test_stt_result_creation_and_round_trip(self):
        transcript = self._transcript(
            input_id="input-123",
            transcript_id="transcript-123",
        )
        result = STTResult(
            result_id="stt-result-1",
            request_id="stt-request-1",
            status="completed",
            transcript=transcript,
            duration_ms=250,
        )

        restored = STTResult.from_dict(result.to_dict())

        self.assertEqual(restored.result_id, "stt-result-1")
        self.assertEqual(restored.request_id, "stt-request-1")
        self.assertEqual(restored.status, "completed")
        self.assertEqual(restored.transcript.text, "hello jarvis")
        self.assertEqual(restored.duration_ms, 250)

    def test_tts_request_creation_and_round_trip(self):
        request = TTSRequest(
            request_id="tts-request-1",
            text="ready",
            mime_type="audio/wav",
            voice_id="en-GB-RyanNeural",
            locale="en-US",
        )

        restored = TTSRequest.from_dict(request.to_dict())

        self.assertEqual(restored.request_id, "tts-request-1")
        self.assertEqual(restored.text, "ready")
        self.assertEqual(restored.mime_type, "audio/wav")
        self.assertEqual(restored.voice_id, "en-GB-RyanNeural")

    def test_tts_result_creation_and_round_trip(self):
        response = self._response(response_id="response-123")
        result = TTSResult(
            result_id="tts-result-1",
            request_id="tts-request-1",
            status="completed",
            response=response,
            duration_ms=500,
        )

        restored = TTSResult.from_dict(result.to_dict())

        self.assertEqual(restored.result_id, "tts-result-1")
        self.assertEqual(restored.request_id, "tts-request-1")
        self.assertEqual(restored.status, "completed")
        self.assertEqual(restored.response.text, "ready")

    def test_stt_request_accepts_nested_voice_input_dict(self):
        request = STTRequest(
            request_id="stt-request-1",
            voice_input=self._voice_input().to_dict(),
        )

        self.assertIsInstance(request.voice_input, VoiceInput)

    def test_stt_result_accepts_nested_transcript_dict(self):
        result = STTResult(
            request_id="stt-request-1",
            status="completed",
            transcript=self._transcript().to_dict(),
        )

        self.assertIsInstance(result.transcript, VoiceTranscript)

    def test_tts_result_accepts_nested_response_dict(self):
        result = TTSResult(
            request_id="tts-request-1",
            status="completed",
            response=self._response().to_dict(),
        )

        self.assertIsInstance(result.response, VoiceResponse)

    def test_missing_stt_request_voice_input_rejected(self):
        with self.assertRaises(ValueError) as error:
            STTRequest(
                request_id="stt-request-1",
                voice_input={"session_id": "session-1"},
            )

        self.assertEqual(str(error.exception), "invalid_source")

    def test_invalid_stt_result_status_rejected(self):
        with self.assertRaises(ValueError) as error:
            STTResult(
                request_id="stt-request-1",
                status="pending",
            )

        self.assertEqual(str(error.exception), "invalid_status")

    def test_missing_tts_request_text_rejected(self):
        with self.assertRaises(ValueError) as error:
            TTSRequest(
                request_id="tts-request-1",
                text="",
                mime_type="audio/wav",
            )

        self.assertEqual(str(error.exception), "missing_text")

    def test_invalid_tts_result_status_rejected(self):
        with self.assertRaises(ValueError) as error:
            TTSResult(
                request_id="tts-request-1",
                status="pending",
            )

        self.assertEqual(str(error.exception), "invalid_status")

    def test_wake_detection_result_creation_and_round_trip(self):
        result = WakeDetectionResult(
            detection_id="wake-1",
            detected=True,
            status="detected",
            wake_word="jarvis",
            confidence=0.99,
            timeout_ms=500,
            metadata={"source": "test"},
        )

        restored = WakeDetectionResult.from_dict(result.to_dict())

        self.assertEqual(restored.detection_id, "wake-1")
        self.assertTrue(restored.detected)
        self.assertEqual(restored.status, "detected")
        self.assertEqual(restored.wake_word, "jarvis")

    def test_vad_result_creation_and_round_trip(self):
        result = VADResult(
            result_id="vad-1",
            input_id="input-1",
            active=True,
            status="active",
            confidence=0.85,
            duration_ms=1000,
        )

        restored = VADResult.from_dict(result.to_dict())

        self.assertEqual(restored.result_id, "vad-1")
        self.assertEqual(restored.input_id, "input-1")
        self.assertTrue(restored.active)
        self.assertEqual(restored.status, "active")

    def test_invalid_wake_detection_status_rejected(self):
        with self.assertRaises(ValueError) as error:
            WakeDetectionResult(
                detected=False,
                status="pending",
            )

        self.assertEqual(str(error.exception), "invalid_status")

    def test_missing_vad_input_id_rejected(self):
        with self.assertRaises(ValueError) as error:
            VADResult(
                input_id="",
                active=True,
                status="active",
            )

        self.assertEqual(str(error.exception), "missing_input_id")

    def test_invalid_vad_status_rejected(self):
        with self.assertRaises(ValueError) as error:
            VADResult(
                input_id="input-1",
                active=False,
                status="pending",
            )

        self.assertEqual(str(error.exception), "invalid_status")

    def test_voice_session_started_round_trip(self):
        event = VoiceSessionStarted(
            event_id="event-1",
            session_id="session-1",
            created_at="2026-06-06T12:00:00+00:00",
        )

        restored = VoiceSessionStarted.from_dict(event.to_dict())

        self.assertEqual(restored.event_id, "event-1")
        self.assertEqual(restored.session_id, "session-1")
        self.assertIsNone(restored.turn_id)

    def test_voice_turn_started_round_trip(self):
        event = VoiceTurnStarted(
            event_id="event-2",
            session_id="session-1",
            turn_id="turn-1",
            created_at="2026-06-06T12:00:01+00:00",
        )

        restored = VoiceTurnStarted.from_dict(event.to_dict())

        self.assertEqual(restored.turn_id, "turn-1")
        self.assertEqual(restored.session_id, "session-1")

    def test_voice_transcript_ready_round_trip(self):
        event = VoiceTranscriptReady(
            event_id="event-3",
            session_id="session-1",
            turn_id="turn-1",
            transcript_id="transcript-1",
            created_at="2026-06-06T12:00:02+00:00",
        )

        restored = VoiceTranscriptReady.from_dict(event.to_dict())

        self.assertEqual(restored.transcript_id, "transcript-1")

    def test_voice_response_ready_round_trip(self):
        event = VoiceResponseReady(
            event_id="event-4",
            session_id="session-1",
            turn_id="turn-1",
            response_id="response-1",
            created_at="2026-06-06T12:00:03+00:00",
        )

        restored = VoiceResponseReady.from_dict(event.to_dict())

        self.assertEqual(restored.response_id, "response-1")

    def test_voice_turn_completed_round_trip(self):
        event = VoiceTurnCompleted(
            event_id="event-5",
            session_id="session-1",
            turn_id="turn-1",
            status="completed",
            created_at="2026-06-06T12:00:04+00:00",
        )

        restored = VoiceTurnCompleted.from_dict(event.to_dict())

        self.assertEqual(restored.status, "completed")

    def test_voice_session_closed_round_trip(self):
        event = VoiceSessionClosed(
            event_id="event-6",
            session_id="session-1",
            created_at="2026-06-06T12:00:05+00:00",
        )

        restored = VoiceSessionClosed.from_dict(event.to_dict())

        self.assertEqual(restored.session_id, "session-1")
        self.assertIsNone(restored.turn_id)

    def test_missing_voice_event_session_id_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceSessionStarted(
                session_id="",
                event_id="event-1",
                created_at="2026-06-06T12:00:00+00:00",
            )

        self.assertEqual(str(error.exception), "missing_session_id")

    def test_missing_voice_turn_started_turn_id_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceTurnStarted(
                session_id="session-1",
                turn_id="",
                event_id="event-2",
                created_at="2026-06-06T12:00:01+00:00",
            )

        self.assertEqual(str(error.exception), "missing_turn_id")

    def test_invalid_voice_turn_completed_status_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceTurnCompleted(
                session_id="session-1",
                turn_id="turn-1",
                status="pending",
                event_id="event-5",
                created_at="2026-06-06T12:00:04+00:00",
            )

        self.assertEqual(str(error.exception), "invalid_status")

    def test_voice_local_config_defaults_are_safe(self):
        config = VoiceLocalConfig()

        self.assertFalse(config.enabled)
        self.assertEqual(config.stt_backend, "whisper")
        self.assertEqual(config.tts_backend, "piper")
        self.assertIsNone(config.stt_model_path)
        self.assertIsNone(config.tts_model_path)
        self.assertIsNone(config.device)

    def test_voice_local_config_round_trip(self):
        config = VoiceLocalConfig(
            enabled=True,
            stt_backend="whisper",
            tts_backend="piper",
            stt_model_path="/models/stt.bin",
            tts_model_path="/models/tts.bin",
            device="cpu",
        )

        restored = VoiceLocalConfig.from_dict(config.to_dict())

        self.assertEqual(restored.to_dict(), config.to_dict())

    def test_invalid_voice_local_stt_backend_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceLocalConfig(stt_backend="cloud")

        self.assertEqual(str(error.exception), "invalid_stt_backend")

    def test_invalid_voice_local_tts_backend_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceLocalConfig(tts_backend="cloud")

        self.assertEqual(str(error.exception), "invalid_tts_backend")

    def test_invalid_voice_local_enabled_type_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceLocalConfig(enabled="yes")

        self.assertEqual(str(error.exception), "enabled_must_be_bool")

    def test_voice_stage_status_validation_rejects_invalid_values(self):
        with self.assertRaises(ValueError) as error:
            VoiceStageStatus.validate("pending")

        self.assertEqual(str(error.exception), "invalid_status")

    def test_voice_stage_status_predicates_are_deterministic(self):
        self.assertTrue(VoiceStageStatus.is_failed("failed"))
        self.assertTrue(VoiceStageStatus.is_empty("empty"))
        self.assertTrue(VoiceStageStatus.is_completed("completed"))
        self.assertFalse(VoiceStageStatus.is_failed("completed"))
        self.assertFalse(VoiceStageStatus.is_empty("completed"))
        self.assertFalse(VoiceStageStatus.is_completed("failed"))

    def test_voice_stage_status_turn_mapping_is_deterministic(self):
        self.assertEqual(VoiceStageStatus.turn_status_from_stt("empty"), "empty")
        self.assertEqual(VoiceStageStatus.turn_status_from_stt("completed"), "completed")

    def test_voice_stage_status_pipeline_response_text_is_deterministic(self):
        transcript = self._transcript()

        self.assertEqual(
            VoiceStageStatus.pipeline_response_text("empty", transcript),
            "null-pipeline:empty",
        )
        self.assertEqual(
            VoiceStageStatus.pipeline_response_text("completed", None),
            "null-pipeline:empty",
        )
        self.assertEqual(
            VoiceStageStatus.pipeline_response_text("completed", transcript),
            "null-pipeline:hello jarvis",
        )

    def test_voice_stage_status_resolve_failure_error_message_is_deterministic(self):
        self.assertEqual(
            VoiceStageStatus.resolve_failure_error_message("stt_failed", {}),
            "stt_failed",
        )
        self.assertEqual(
            VoiceStageStatus.resolve_failure_error_message(
                None,
                {"blocked_reason": "backend_not_available"},
            ),
            "backend_not_available",
        )
        self.assertEqual(
            VoiceStageStatus.resolve_failure_error_message(None, {}),
            "voice_turn_failed",
        )

    def test_voice_runtime_context_creation(self):
        context = VoiceRuntimeContext(
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="schedule a reminder",
            run_id="run-1",
            task_id="task-1",
            metadata={"source": "voice"},
        )

        self.assertEqual(context.session_id, "session-1")
        self.assertEqual(context.turn_id, "turn-1")
        self.assertEqual(context.transcript_text, "schedule a reminder")
        self.assertEqual(context.run_id, "run-1")
        self.assertEqual(context.task_id, "task-1")

    def test_voice_runtime_context_round_trip(self):
        context = VoiceRuntimeContext(
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="open the project plan",
            run_id="run-1",
            task_id="task-1",
            metadata={"source": "voice"},
        )

        restored = VoiceRuntimeContext.from_dict(context.to_dict())

        self.assertEqual(restored.to_dict(), context.to_dict())

    def test_voice_runtime_context_missing_run_and_task_are_safe(self):
        context = VoiceRuntimeContext(
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="hello jarvis",
        )

        restored = VoiceRuntimeContext.from_dict(context.to_dict())

        self.assertIsNone(context.run_id)
        self.assertIsNone(context.task_id)
        self.assertIsNone(restored.run_id)
        self.assertIsNone(restored.task_id)

    def test_voice_runtime_context_metadata_is_copied(self):
        context = VoiceRuntimeContext(
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="hello jarvis",
            metadata={"channel": "voice"},
        )

        restored = VoiceRuntimeContext.from_dict(context.to_dict())

        context.metadata["channel"] = "changed"

        self.assertEqual(restored.metadata["channel"], "voice")

    def test_invalid_voice_runtime_context_transcript_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceRuntimeContext(
                session_id="session-1",
                turn_id="turn-1",
                transcript_text="",
            )

        self.assertEqual(str(error.exception), "missing_transcript_text")

    def test_voice_runtime_inspection_request_creation(self):
        request = VoiceRuntimeInspectionRequest(
            inspection_id="inspection-request-1",
            run_id="run-1",
            task_id="task-1",
            session_id="session-1",
            metadata={"source": "voice"},
        )

        self.assertEqual(request.inspection_id, "inspection-request-1")
        self.assertEqual(request.run_id, "run-1")
        self.assertEqual(request.task_id, "task-1")
        self.assertEqual(request.session_id, "session-1")

    def test_voice_runtime_inspection_request_round_trip(self):
        request = VoiceRuntimeInspectionRequest(
            inspection_id="inspection-request-1",
            run_id="run-1",
            task_id="task-1",
            session_id="session-1",
            metadata={"source": "voice"},
            created_at="2026-06-07T10:00:00+00:00",
        )

        restored = VoiceRuntimeInspectionRequest.from_dict(request.to_dict())

        self.assertEqual(restored.to_dict(), request.to_dict())

    def test_voice_runtime_inspection_request_missing_identifiers_are_safe(self):
        request = VoiceRuntimeInspectionRequest()

        restored = VoiceRuntimeInspectionRequest.from_dict(request.to_dict())

        self.assertIsNone(request.run_id)
        self.assertIsNone(request.task_id)
        self.assertIsNone(request.session_id)
        self.assertIsNone(restored.run_id)
        self.assertIsNone(restored.task_id)
        self.assertIsNone(restored.session_id)

    def test_voice_runtime_inspection_response_fail_closed_defaults(self):
        response = VoiceRuntimeInspectionResponse(
            inspection_id="inspection-request-1",
        )

        self.assertEqual(response.status, "blocked")
        self.assertEqual(response.availability, "not_available")
        self.assertEqual(response.blocked_reason, BRIDGE_NOT_AVAILABLE)
        self.assertIsNone(response.run_id)
        self.assertIsNone(response.task_id)
        self.assertIsNone(response.session_id)
        self.assertIsNone(response.summary_text)
        self.assertIsNone(response.error_message)

    def test_voice_runtime_inspection_response_round_trip(self):
        response = VoiceRuntimeInspectionResponse(
            inspection_id="inspection-request-1",
            response_id="inspection-response-1",
            status="completed",
            availability="available",
            run_id="run-1",
            task_id="task-1",
            session_id="session-1",
            summary_text="run available",
            metadata={"bridge": "voice-runtime"},
            created_at="2026-06-07T10:00:01+00:00",
        )

        restored = VoiceRuntimeInspectionResponse.from_dict(response.to_dict())

        self.assertEqual(restored.to_dict(), response.to_dict())

    def test_voice_runtime_inspection_response_from_dict_uses_fail_closed_defaults(
        self,
    ):
        restored = VoiceRuntimeInspectionResponse.from_dict(
            {
                "inspection_id": "inspection-request-1",
            },
        )

        self.assertEqual(restored.status, "blocked")
        self.assertEqual(restored.availability, "not_available")
        self.assertEqual(restored.blocked_reason, BRIDGE_NOT_AVAILABLE)

    def test_invalid_voice_runtime_inspection_response_status_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceRuntimeInspectionResponse(
                inspection_id="inspection-request-1",
                status="ready",
            )

        self.assertEqual(str(error.exception), "invalid_status")

    def test_voice_runtime_inspection_metadata_is_copied(self):
        request = VoiceRuntimeInspectionRequest(
            inspection_id="inspection-request-1",
            metadata={"channel": "voice"},
        )

        restored = VoiceRuntimeInspectionRequest.from_dict(request.to_dict())

        request.metadata["channel"] = "changed"

        self.assertEqual(restored.metadata["channel"], "voice")

    def test_voice_runtime_request_creation(self):
        request = VoiceRuntimeRequest(
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="schedule a reminder",
            run_id="run-1",
            task_id="task-1",
            locale="en-US",
        )

        self.assertEqual(request.session_id, "session-1")
        self.assertEqual(request.turn_id, "turn-1")
        self.assertEqual(request.transcript_text, "schedule a reminder")
        self.assertEqual(request.run_id, "run-1")
        self.assertEqual(request.task_id, "task-1")

    def test_voice_runtime_request_round_trip(self):
        request = VoiceRuntimeRequest(
            request_id="bridge-request-1",
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="open the project plan",
            run_id="run-1",
            task_id="task-1",
            locale="en-US",
            metadata={"source": "voice"},
            created_at="2026-06-07T10:00:00+00:00",
        )

        restored = VoiceRuntimeRequest.from_dict(request.to_dict())

        self.assertEqual(restored.to_dict(), request.to_dict())

    def test_voice_runtime_response_fail_closed_defaults(self):
        response = VoiceRuntimeResponse(
            request_id="bridge-request-1",
            session_id="session-1",
            turn_id="turn-1",
        )

        self.assertEqual(response.status, "blocked")
        self.assertEqual(response.availability, "not_available")
        self.assertEqual(response.blocked_reason, BRIDGE_NOT_AVAILABLE)
        self.assertIsNone(response.run_id)
        self.assertIsNone(response.task_id)
        self.assertIsNone(response.summary_text)
        self.assertIsNone(response.error_message)

    def test_voice_runtime_response_round_trip(self):
        response = VoiceRuntimeResponse(
            response_id="bridge-response-1",
            request_id="bridge-request-1",
            session_id="session-1",
            turn_id="turn-1",
            status="completed",
            availability="available",
            run_id="run-1",
            task_id="task-1",
            summary_text="run created",
            metadata={"bridge": "voice-runtime"},
            created_at="2026-06-07T10:00:01+00:00",
        )

        restored = VoiceRuntimeResponse.from_dict(response.to_dict())

        self.assertEqual(restored.to_dict(), response.to_dict())

    def test_voice_runtime_response_from_dict_uses_fail_closed_defaults(self):
        restored = VoiceRuntimeResponse.from_dict(
            {
                "request_id": "bridge-request-1",
                "session_id": "session-1",
                "turn_id": "turn-1",
            },
        )

        self.assertEqual(restored.status, "blocked")
        self.assertEqual(restored.availability, "not_available")
        self.assertEqual(restored.blocked_reason, BRIDGE_NOT_AVAILABLE)

    def test_invalid_voice_runtime_request_transcript_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceRuntimeRequest(
                session_id="session-1",
                turn_id="turn-1",
                transcript_text="",
            )

        self.assertEqual(str(error.exception), "missing_transcript_text")

    def test_invalid_voice_runtime_response_status_rejected(self):
        with self.assertRaises(ValueError) as error:
            VoiceRuntimeResponse(
                request_id="bridge-request-1",
                session_id="session-1",
                turn_id="turn-1",
                status="ready",
            )

        self.assertEqual(str(error.exception), "invalid_status")

    def test_voice_runtime_bridge_metadata_is_copied(self):
        request = VoiceRuntimeRequest(
            session_id="session-1",
            turn_id="turn-1",
            transcript_text="hello",
            metadata={"channel": "voice"},
        )

        restored = VoiceRuntimeRequest.from_dict(request.to_dict())

        request.metadata["channel"] = "changed"

        self.assertEqual(restored.metadata["channel"], "voice")

    def _voice_input(
        self,
        input_id=None,
        source="microphone",
        duration_ms=1000,
        metadata=None,
    ):
        kwargs = {}

        if input_id is not None:
            kwargs["input_id"] = input_id

        return VoiceInput(
            session_id="session-1",
            source=source,
            mime_type="audio/wav",
            duration_ms=duration_ms,
            locale="en-US",
            metadata=metadata or {"suite": "voice_contracts"},
            **kwargs,
        )

    def _transcript(
        self,
        input_id="input-1",
        transcript_id=None,
        confidence=0.95,
    ):
        kwargs = {}

        if transcript_id is not None:
            kwargs["transcript_id"] = transcript_id

        return VoiceTranscript(
            input_id=input_id,
            text="hello jarvis",
            language="en",
            confidence=confidence,
            is_final=True,
            **kwargs,
        )

    def _response(self, response_id=None):
        kwargs = {}

        if response_id is not None:
            kwargs["response_id"] = response_id

        return VoiceResponse(
            text="ready",
            mime_type="audio/wav",
            duration_ms=500,
            voice_id="en-GB-RyanNeural",
            **kwargs,
        )


if __name__ == "__main__":
    unittest.main()
