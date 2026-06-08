# =========================================================
# FILE: core/services/voice_runtime_service.py
# JARVIS v3.5 - VOICE RUNTIME SERVICE (Phase 16)
# =========================================================
#
# CONTRACT:
# - Voice -> STT -> goal -> run_goal_outcome -> spoken summary (TTS).
# - Uses authoritative runtime path only; no bypass or alternate execution vertical.
# - Optional voice adapters; deterministic fake adapters for tests.
# - No cloud APIs, microphone hardware, or network calls.
# =========================================================

from core.contracts.voice import (
    STTRequest,
    TTSRequest,
    VoiceInput,
    VoiceRuntimeRequest,
)
from core.ports.voice import SpeechToText, TextToSpeech
from core.services.runtime_outcome_harness import AUTHORITATIVE_ENTRY, run_goal_outcome
from core.services.voice_adapters import (
    FakeSpeechToTextAdapter,
    FakeTextToSpeechAdapter,
)
from core.services.voice_goal_parser import parse_voice_goal
from core.services.voice_session import VoiceSessionService


class VoiceRuntimeService:
    SERVICE_NAME = "voice_runtime_service"
    AUTHORITATIVE_ENTRY = AUTHORITATIVE_ENTRY

    def __init__(
        self,
        *,
        session_service: VoiceSessionService | None = None,
        stt_adapter: SpeechToText | None = None,
        tts_adapter: TextToSpeech | None = None,
        outcome_runner=None,
    ):
        self.session_service = session_service or VoiceSessionService()
        self.stt_adapter = stt_adapter or FakeSpeechToTextAdapter()
        self.tts_adapter = tts_adapter or FakeTextToSpeechAdapter()
        self.outcome_runner = outcome_runner or run_goal_outcome

    def start_session(self):
        return self.session_service.create_session()

    def process_voice_input(
        self,
        *,
        session_id: str,
        voice_input: VoiceInput,
        base_dir: str,
        store_path: str,
        memory_path: str,
        planning_context=None,
    ) -> dict:
        if not isinstance(voice_input, VoiceInput):
            raise ValueError("voice_input_must_be_voice_input")
        self._require_text(base_dir, "base_dir")
        self._require_text(store_path, "store_path")
        self._require_text(memory_path, "memory_path")

        session = self.session_service.get_session(session_id)
        if session is None or session.status != "active":
            raise ValueError("session_not_active")

        turn = self.session_service.start_turn(session_id, voice_input=voice_input)
        stt_result = self.stt_adapter.transcribe(
            STTRequest(
                request_id=f"voice-stt-{turn.turn_id}",
                voice_input=voice_input,
                language_hint=voice_input.locale,
            ),
        )
        if stt_result.status != "completed" or stt_result.transcript is None:
            raise ValueError("stt_not_completed")

        runtime_result = self._run_transcript(
            transcript_text=stt_result.transcript.text,
            session_id=session_id,
            turn_id=turn.turn_id,
            base_dir=base_dir,
            store_path=store_path,
            memory_path=memory_path,
            planning_context=planning_context,
        )
        runtime_result["stt_result"] = stt_result.to_dict()
        runtime_result["voice_input"] = voice_input.to_dict()
        return runtime_result

    def submit_request(
        self,
        request: VoiceRuntimeRequest,
        *,
        base_dir: str | None = None,
        store_path: str | None = None,
        memory_path: str | None = None,
        planning_context=None,
    ) -> dict:
        if not isinstance(request, VoiceRuntimeRequest):
            raise ValueError("request_must_be_voice_runtime_request")

        metadata = dict(request.metadata or {})
        resolved_base = base_dir or metadata.get("base_dir")
        resolved_store = store_path or metadata.get("store_path")
        resolved_memory = memory_path or metadata.get("memory_path")
        self._require_text(resolved_base, "base_dir")
        self._require_text(resolved_store, "store_path")
        self._require_text(resolved_memory, "memory_path")

        session = self.session_service.get_session(request.session_id)
        if session is None or session.status != "active":
            raise ValueError("session_not_active")

        turn = self.session_service.start_turn(request.session_id)
        runtime_result = self._run_transcript(
            transcript_text=request.transcript_text,
            session_id=request.session_id,
            turn_id=turn.turn_id,
            base_dir=resolved_base,
            store_path=resolved_store,
            memory_path=resolved_memory,
            planning_context=planning_context,
        )
        runtime_result["request_id"] = request.request_id
        runtime_result["client_turn_id"] = request.turn_id
        return runtime_result

    def _run_transcript(
        self,
        *,
        transcript_text: str,
        session_id: str,
        turn_id: str,
        base_dir: str,
        store_path: str,
        memory_path: str,
        planning_context,
    ) -> dict:
        goal_input = parse_voice_goal(transcript_text)
        outcome = self.outcome_runner(
            goal_input,
            base_dir,
            store_path=store_path,
            memory_path=memory_path,
            planning_context=planning_context,
        )
        summary_text = self._summary_text(outcome)
        approvals = self._approval_visibility(outcome)
        tts_result = self.tts_adapter.synthesize(
            TTSRequest(
                request_id=f"voice-tts-{turn_id}",
                text=summary_text,
                mime_type="text/plain",
                voice_id="voice-runtime",
            ),
        )

        self.session_service.finish_turn(
            turn_id,
            status="completed" if outcome.get("completed") else "failed",
        )

        return {
            "service": self.SERVICE_NAME,
            "authoritative_entry": self.AUTHORITATIVE_ENTRY,
            "session_id": session_id,
            "turn_id": turn_id,
            "goal_input": goal_input,
            "transcript_text": transcript_text,
            "outcome": outcome,
            "summary_text": summary_text,
            "tts_result": tts_result.to_dict(),
            "approvals": approvals,
            "run_id": (outcome.get("run") or {}).get("run_id"),
            "task_id": (outcome.get("task") or {}).get("task_id"),
            "completed": outcome.get("completed"),
            "verified": outcome.get("verified"),
            "lifecycle_stages": list(outcome.get("lifecycle_stages") or []),
        }

    def _summary_text(self, outcome: dict) -> str:
        if outcome.get("completed") is True and outcome.get("verified") is True:
            artifact = outcome.get("artifact") or {}
            metadata = artifact.get("metadata") if isinstance(artifact.get("metadata"), dict) else {}
            operation = metadata.get("operation") or "goal"
            path = metadata.get("path") or ""
            return f"Completed {operation} {path}".strip()

        run = outcome.get("run") or {}
        status = run.get("status") or "unknown"
        objective = run.get("objective") or "goal"
        return f"Run {status}: {objective}"

    def _approval_visibility(self, outcome: dict) -> dict:
        action = outcome.get("action") or {}
        risk_level = action.get("risk_level")
        return {
            "visible": True,
            "action_id": action.get("action_id"),
            "action_status": action.get("status"),
            "risk_level": risk_level,
            "approval_required": risk_level not in (None, "read"),
            "blocked_by_approval": action.get("status") in {"proposed", "rejected"},
        }

    def _require_text(self, value, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"missing_{field_name}")
        return value.strip()
