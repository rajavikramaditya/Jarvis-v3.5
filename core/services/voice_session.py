# =========================================================
# FILE: core/services/voice_session.py
# JARVIS v3.5 - VOICE SESSION SERVICE FOUNDATION
# =========================================================
#
# CONTRACT:
# - In-memory VoiceSession and VoiceTurn lifecycle only
# - No microphone access, audio processing, adapters, or runtime integration
# - No filesystem writes, orchestration, or reasoning integration
# =========================================================

from core.contracts.voice import (
    VoiceInput,
    VoiceResponse,
    VoiceSession,
    VoiceTranscript,
    VoiceTurn,
)


class VoiceSessionService:
    def __init__(self):
        self._sessions: dict[str, VoiceSession] = {}
        self._turns: dict[str, VoiceTurn] = {}
        self._active_turn_by_session: dict[str, str] = {}
        self._session_counter = 0
        self._turn_counter = 0
        self._time_counter = 0

    def create_session(self) -> VoiceSession:
        session_id = self._next_session_id()
        session = VoiceSession(
            session_id=session_id,
            status="active",
            started_at=self._next_timestamp(),
        )
        self._sessions[session_id] = session
        return session

    def start_turn(
        self,
        session_id: str,
        voice_input: VoiceInput | None = None,
    ) -> VoiceTurn:
        self._require_active_session(session_id)

        if session_id in self._active_turn_by_session:
            raise ValueError("active_turn_exists")

        if voice_input is not None and not isinstance(voice_input, VoiceInput):
            raise ValueError("voice_input_must_be_voice_input")

        turn = VoiceTurn(
            turn_id=self._next_turn_id(),
            session_id=session_id,
            status="empty",
            input=voice_input,
        )
        self._turns[turn.turn_id] = turn
        self._active_turn_by_session[session_id] = turn.turn_id
        return turn

    def finish_turn(
        self,
        turn_id: str,
        *,
        transcript: VoiceTranscript | None = None,
        response: VoiceResponse | None = None,
        status: str = "completed",
    ) -> VoiceTurn:
        turn = self._require_turn(turn_id)
        active_turn_id = self._active_turn_by_session.get(turn.session_id)

        if active_turn_id != turn_id:
            raise ValueError("turn_not_active")

        if transcript is not None and not isinstance(transcript, VoiceTranscript):
            raise ValueError("transcript_must_be_voice_transcript")

        if response is not None and not isinstance(response, VoiceResponse):
            raise ValueError("response_must_be_voice_response")

        finished = VoiceTurn(
            turn_id=turn.turn_id,
            session_id=turn.session_id,
            status=status,
            input=turn.input,
            transcript=transcript,
            response=response,
        )
        self._turns[turn_id] = finished
        del self._active_turn_by_session[turn.session_id]
        return finished

    def close_session(self, session_id: str) -> VoiceSession:
        session = self._require_session(session_id)

        if session.status in {"ended", "cancelled"}:
            raise ValueError("session_already_closed")

        if session_id in self._active_turn_by_session:
            raise ValueError("active_turn_exists")

        closed = VoiceSession(
            session_id=session.session_id,
            status="ended",
            started_at=session.started_at,
            ended_at=self._next_timestamp(),
        )
        self._sessions[session_id] = closed
        return closed

    def get_session(self, session_id: str) -> VoiceSession | None:
        return self._sessions.get(session_id)

    def get_turn(self, turn_id: str) -> VoiceTurn | None:
        return self._turns.get(turn_id)

    def _require_session(self, session_id: str) -> VoiceSession:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("missing_session_id")

        session = self._sessions.get(session_id)
        if session is None:
            raise ValueError("unknown_session")

        return session

    def _require_active_session(self, session_id: str) -> VoiceSession:
        session = self._require_session(session_id)

        if session.status != "active":
            raise ValueError("session_not_active")

        return session

    def _require_turn(self, turn_id: str) -> VoiceTurn:
        if not isinstance(turn_id, str) or not turn_id.strip():
            raise ValueError("missing_turn_id")

        turn = self._turns.get(turn_id)
        if turn is None:
            raise ValueError("unknown_turn")

        return turn

    def _next_session_id(self) -> str:
        self._session_counter += 1
        return f"voice-session-{self._session_counter}"

    def _next_turn_id(self) -> str:
        self._turn_counter += 1
        return f"voice-turn-{self._turn_counter}"

    def _next_timestamp(self) -> str:
        self._time_counter += 1
        return f"2026-06-06T12:00:{self._time_counter:02d}.000000+00:00"
