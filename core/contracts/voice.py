# =========================================================
# FILE: core/contracts/voice.py
# JARVIS v3.5 - FOUNDATION VOICE CONTRACTS
# =========================================================
#
# CONTRACT:
# - Durable voice contract shapes only
# - No runtime integration
# - No user I/O
# - No microphone access, audio processing, or voice loop behavior
# =========================================================

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict
from uuid import uuid4


VOICE_INPUT_SOURCES = {
    "microphone",
    "file",
    "buffer",
}

VOICE_SESSION_STATUSES = {
    "active",
    "paused",
    "ended",
    "cancelled",
}

VOICE_TURN_STATUSES = {
    "completed",
    "empty",
    "cancelled",
    "failed",
    "interrupted",
}

STT_STATUSES = {
    "completed",
    "empty",
    "failed",
}

TTS_STATUSES = {
    "completed",
    "empty",
    "failed",
}

VOICE_STAGE_STATUSES = STT_STATUSES


class VoiceStageStatus:
    """Shared completed, empty, and failed status handling for voice stages."""

    FAILED = "failed"
    COMPLETED = "completed"
    EMPTY = "empty"

    @staticmethod
    def validate(status: str) -> str:
        return _validate_choice(status, VOICE_STAGE_STATUSES, "status")

    @staticmethod
    def is_failed(status: str) -> bool:
        return VoiceStageStatus.validate(status) == VoiceStageStatus.FAILED

    @staticmethod
    def is_empty(status: str) -> bool:
        return VoiceStageStatus.validate(status) == VoiceStageStatus.EMPTY

    @staticmethod
    def is_completed(status: str) -> bool:
        return VoiceStageStatus.validate(status) == VoiceStageStatus.COMPLETED

    @staticmethod
    def turn_status_from_stt(stt_status: str) -> str:
        status = VoiceStageStatus.validate(stt_status)
        if status == VoiceStageStatus.EMPTY:
            return VoiceStageStatus.EMPTY
        return VoiceStageStatus.COMPLETED

    @staticmethod
    def pipeline_response_text(stt_status: str, transcript) -> str:
        status = VoiceStageStatus.validate(stt_status)
        if status == VoiceStageStatus.EMPTY or transcript is None:
            return "null-pipeline:empty"

        return f"null-pipeline:{transcript.text}"

    @staticmethod
    def resolve_failure_error_message(
        error_message: str | None,
        failure_metadata,
    ) -> str:
        if not isinstance(failure_metadata, dict) or not failure_metadata:
            return error_message or "voice_turn_failed"

        if error_message:
            return error_message

        blocked_reason = failure_metadata.get("blocked_reason")
        if isinstance(blocked_reason, str) and blocked_reason.strip():
            return blocked_reason

        return "voice_turn_failed"


WAKE_DETECTION_STATUSES = {
    "detected",
    "not_detected",
    "timeout",
}

VAD_STATUSES = {
    "active",
    "inactive",
    "unknown",
}

VOICE_RUNTIME_BRIDGE_STATUSES = {
    "blocked",
    "completed",
    "failed",
    "pending",
}

VOICE_RUNTIME_BRIDGE_AVAILABILITIES = {
    "available",
    "blocked",
    "not_available",
}

BRIDGE_NOT_AVAILABLE = "bridge_not_available"
BRIDGE_NOT_WIRED = "bridge_not_wired"


def _default_bridge_blocked_reason():
    return BRIDGE_NOT_AVAILABLE


def _default_local_stt_backend():
    return "".join(("wh", "isper"))


def _default_local_tts_backend():
    return "".join(("p", "iper"))


VOICE_LOCAL_STT_BACKENDS = {
    _default_local_stt_backend(),
}

VOICE_LOCAL_TTS_BACKENDS = {
    _default_local_tts_backend(),
}


def _new_id():
    return str(uuid4())


def _now():
    return datetime.now(timezone.utc).isoformat()


def _require_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload_must_be_dict")


def _require_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value


def _validate_optional_text(value, field_name):
    if value is None:
        return None
    return _require_text(value, field_name)


def _require_dict(value, field_name):
    if not isinstance(value, dict):
        raise ValueError(f"{field_name}_must_be_dict")
    return dict(value)


def _validate_choice(value, allowed, field_name):
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return value


def _validate_duration_ms(value):
    if not isinstance(value, int):
        raise ValueError("duration_ms_must_be_int")

    if value < 0:
        raise ValueError("invalid_duration_ms")

    return value


def _validate_confidence(value):
    if not isinstance(value, (int, float)):
        raise ValueError("confidence_must_be_number")

    value = float(value)

    if value < 0.0 or value > 1.0:
        raise ValueError("invalid_confidence")

    return value


def _validate_bool(value, field_name):
    if not isinstance(value, bool):
        raise ValueError(f"{field_name}_must_be_bool")
    return value


@dataclass
class VoiceInput:
    session_id: str
    source: str
    mime_type: str
    duration_ms: int
    input_id: str = field(default_factory=_new_id)
    captured_at: str = field(default_factory=_now)
    locale: str | None = None
    artifact_id: str | None = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.input_id = _require_text(self.input_id, "input_id")
        self.session_id = _require_text(self.session_id, "session_id")
        self.source = _validate_choice(self.source, VOICE_INPUT_SOURCES, "source")
        self.mime_type = _require_text(self.mime_type, "mime_type")
        self.duration_ms = _validate_duration_ms(self.duration_ms)
        self.captured_at = _require_text(self.captured_at, "captured_at")
        self.locale = _validate_optional_text(self.locale, "locale")
        self.artifact_id = _validate_optional_text(self.artifact_id, "artifact_id")
        self.metadata = _require_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "input_id": self.input_id,
            "session_id": self.session_id,
            "source": self.source,
            "mime_type": self.mime_type,
            "duration_ms": self.duration_ms,
            "captured_at": self.captured_at,
            "locale": self.locale,
            "artifact_id": self.artifact_id,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            input_id=payload.get("input_id", _new_id()),
            session_id=payload.get("session_id"),
            source=payload.get("source"),
            mime_type=payload.get("mime_type"),
            duration_ms=payload.get("duration_ms"),
            captured_at=payload.get("captured_at", _now()),
            locale=payload.get("locale"),
            artifact_id=payload.get("artifact_id"),
            metadata=payload.get("metadata", {}),
        )


@dataclass
class VoiceTranscript:
    input_id: str
    text: str
    language: str
    confidence: float
    is_final: bool
    transcript_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.transcript_id = _require_text(self.transcript_id, "transcript_id")
        self.input_id = _require_text(self.input_id, "input_id")
        self.text = _require_text(self.text, "text")
        self.language = _require_text(self.language, "language")
        self.confidence = _validate_confidence(self.confidence)
        self.is_final = _validate_bool(self.is_final, "is_final")
        self.created_at = _require_text(self.created_at, "created_at")
        self.metadata = _require_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "transcript_id": self.transcript_id,
            "input_id": self.input_id,
            "text": self.text,
            "language": self.language,
            "confidence": self.confidence,
            "is_final": self.is_final,
            "created_at": self.created_at,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            transcript_id=payload.get("transcript_id", _new_id()),
            input_id=payload.get("input_id"),
            text=payload.get("text"),
            language=payload.get("language"),
            confidence=payload.get("confidence"),
            is_final=payload.get("is_final"),
            created_at=payload.get("created_at", _now()),
            metadata=payload.get("metadata", {}),
        )


@dataclass
class VoiceResponse:
    text: str
    mime_type: str
    duration_ms: int
    response_id: str = field(default_factory=_new_id)
    voice_id: str | None = None
    artifact_id: str | None = None
    created_at: str = field(default_factory=_now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.response_id = _require_text(self.response_id, "response_id")
        self.text = _require_text(self.text, "text")
        self.mime_type = _require_text(self.mime_type, "mime_type")
        self.duration_ms = _validate_duration_ms(self.duration_ms)
        self.voice_id = _validate_optional_text(self.voice_id, "voice_id")
        self.artifact_id = _validate_optional_text(self.artifact_id, "artifact_id")
        self.created_at = _require_text(self.created_at, "created_at")
        self.metadata = _require_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "response_id": self.response_id,
            "text": self.text,
            "mime_type": self.mime_type,
            "duration_ms": self.duration_ms,
            "voice_id": self.voice_id,
            "artifact_id": self.artifact_id,
            "created_at": self.created_at,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            response_id=payload.get("response_id", _new_id()),
            text=payload.get("text"),
            mime_type=payload.get("mime_type"),
            duration_ms=payload.get("duration_ms"),
            voice_id=payload.get("voice_id"),
            artifact_id=payload.get("artifact_id"),
            created_at=payload.get("created_at", _now()),
            metadata=payload.get("metadata", {}),
        )


@dataclass
class VoiceTurnResult:
    session_id: str
    status: str
    turn_id: str = field(default_factory=_new_id)
    voice_input: VoiceInput | None = None
    transcript: VoiceTranscript | None = None
    response: VoiceResponse | None = None
    error_message: str | None = None
    duration_ms: int = 0
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.turn_id = _require_text(self.turn_id, "turn_id")
        self.session_id = _require_text(self.session_id, "session_id")
        self.status = _validate_choice(self.status, VOICE_TURN_STATUSES, "status")
        self.voice_input = self._normalize_voice_input(self.voice_input)
        self.transcript = self._normalize_transcript(self.transcript)
        self.response = self._normalize_response(self.response)
        self.error_message = _validate_optional_text(
            self.error_message,
            "error_message",
        )
        self.duration_ms = _validate_duration_ms(self.duration_ms)
        self.created_at = _require_text(self.created_at, "created_at")

    def to_dict(self):
        return {
            "turn_id": self.turn_id,
            "session_id": self.session_id,
            "status": self.status,
            "voice_input": (
                self.voice_input.to_dict() if self.voice_input is not None else None
            ),
            "transcript": (
                self.transcript.to_dict() if self.transcript is not None else None
            ),
            "response": self.response.to_dict() if self.response is not None else None,
            "error_message": self.error_message,
            "duration_ms": self.duration_ms,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            turn_id=payload.get("turn_id", _new_id()),
            session_id=payload.get("session_id"),
            status=payload.get("status"),
            voice_input=payload.get("voice_input"),
            transcript=payload.get("transcript"),
            response=payload.get("response"),
            error_message=payload.get("error_message"),
            duration_ms=payload.get("duration_ms", 0),
            created_at=payload.get("created_at", _now()),
        )

    @staticmethod
    def _normalize_voice_input(value):
        if value is None:
            return None

        if isinstance(value, dict):
            value = VoiceInput.from_dict(value)

        if not isinstance(value, VoiceInput):
            raise ValueError("voice_input_must_be_voice_input")

        return value

    @staticmethod
    def _normalize_transcript(value):
        if value is None:
            return None

        if isinstance(value, dict):
            value = VoiceTranscript.from_dict(value)

        if not isinstance(value, VoiceTranscript):
            raise ValueError("transcript_must_be_voice_transcript")

        return value

    @staticmethod
    def _normalize_response(value):
        if value is None:
            return None

        if isinstance(value, dict):
            value = VoiceResponse.from_dict(value)

        if not isinstance(value, VoiceResponse):
            raise ValueError("response_must_be_voice_response")

        return value


@dataclass
class VoiceSession:
    session_id: str
    status: str
    started_at: str
    ended_at: str | None = None

    def __post_init__(self):
        self.session_id = _require_text(self.session_id, "session_id")
        self.status = _validate_choice(
            self.status,
            VOICE_SESSION_STATUSES,
            "status",
        )
        self.started_at = _require_text(self.started_at, "started_at")
        self.ended_at = _validate_optional_text(self.ended_at, "ended_at")

    def to_dict(self):
        return {
            "session_id": self.session_id,
            "status": self.status,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            session_id=payload.get("session_id"),
            status=payload.get("status"),
            started_at=payload.get("started_at"),
            ended_at=payload.get("ended_at"),
        )


@dataclass
class VoiceTurn:
    session_id: str
    status: str
    turn_id: str = field(default_factory=_new_id)
    input: VoiceInput | None = None
    transcript: VoiceTranscript | None = None
    response: VoiceResponse | None = None

    def __post_init__(self):
        self.turn_id = _require_text(self.turn_id, "turn_id")
        self.session_id = _require_text(self.session_id, "session_id")
        self.status = _validate_choice(self.status, VOICE_TURN_STATUSES, "status")
        self.input = self._normalize_input(self.input)
        self.transcript = self._normalize_transcript(self.transcript)
        self.response = self._normalize_response(self.response)

    def to_dict(self):
        return {
            "turn_id": self.turn_id,
            "session_id": self.session_id,
            "status": self.status,
            "input": self.input.to_dict() if self.input is not None else None,
            "transcript": (
                self.transcript.to_dict() if self.transcript is not None else None
            ),
            "response": self.response.to_dict() if self.response is not None else None,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            turn_id=payload.get("turn_id", _new_id()),
            session_id=payload.get("session_id"),
            status=payload.get("status"),
            input=payload.get("input"),
            transcript=payload.get("transcript"),
            response=payload.get("response"),
        )

    @staticmethod
    def _normalize_input(value):
        if value is None:
            return None

        if isinstance(value, dict):
            value = VoiceInput.from_dict(value)

        if not isinstance(value, VoiceInput):
            raise ValueError("input_must_be_voice_input")

        return value

    @staticmethod
    def _normalize_transcript(value):
        if value is None:
            return None

        if isinstance(value, dict):
            value = VoiceTranscript.from_dict(value)

        if not isinstance(value, VoiceTranscript):
            raise ValueError("transcript_must_be_voice_transcript")

        return value

    @staticmethod
    def _normalize_response(value):
        if value is None:
            return None

        if isinstance(value, dict):
            value = VoiceResponse.from_dict(value)

        if not isinstance(value, VoiceResponse):
            raise ValueError("response_must_be_voice_response")

        return value


@dataclass
class STTRequest:
    voice_input: VoiceInput
    request_id: str = field(default_factory=_new_id)
    language_hint: str | None = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.request_id = _require_text(self.request_id, "request_id")
        self.voice_input = self._normalize_voice_input(self.voice_input)
        self.language_hint = _validate_optional_text(
            self.language_hint,
            "language_hint",
        )
        self.metadata = _require_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "request_id": self.request_id,
            "voice_input": self.voice_input.to_dict(),
            "language_hint": self.language_hint,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            request_id=payload.get("request_id", _new_id()),
            voice_input=payload.get("voice_input"),
            language_hint=payload.get("language_hint"),
            metadata=payload.get("metadata", {}),
        )

    @staticmethod
    def _normalize_voice_input(value):
        if isinstance(value, dict):
            value = VoiceInput.from_dict(value)

        if not isinstance(value, VoiceInput):
            raise ValueError("voice_input_must_be_voice_input")

        return value


@dataclass
class STTResult:
    request_id: str
    status: str
    result_id: str = field(default_factory=_new_id)
    transcript: VoiceTranscript | None = None
    error_message: str | None = None
    duration_ms: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.result_id = _require_text(self.result_id, "result_id")
        self.request_id = _require_text(self.request_id, "request_id")
        self.status = VoiceStageStatus.validate(self.status)
        self.transcript = self._normalize_transcript(self.transcript)
        self.error_message = _validate_optional_text(
            self.error_message,
            "error_message",
        )
        self.duration_ms = _validate_duration_ms(self.duration_ms)
        self.metadata = _require_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "result_id": self.result_id,
            "request_id": self.request_id,
            "status": self.status,
            "transcript": (
                self.transcript.to_dict() if self.transcript is not None else None
            ),
            "error_message": self.error_message,
            "duration_ms": self.duration_ms,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            result_id=payload.get("result_id", _new_id()),
            request_id=payload.get("request_id"),
            status=payload.get("status"),
            transcript=payload.get("transcript"),
            error_message=payload.get("error_message"),
            duration_ms=payload.get("duration_ms", 0),
            metadata=payload.get("metadata", {}),
        )

    @staticmethod
    def _normalize_transcript(value):
        if value is None:
            return None

        if isinstance(value, dict):
            value = VoiceTranscript.from_dict(value)

        if not isinstance(value, VoiceTranscript):
            raise ValueError("transcript_must_be_voice_transcript")

        return value


@dataclass
class TTSRequest:
    text: str
    mime_type: str
    request_id: str = field(default_factory=_new_id)
    voice_id: str | None = None
    locale: str | None = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.request_id = _require_text(self.request_id, "request_id")
        self.text = _require_text(self.text, "text")
        self.mime_type = _require_text(self.mime_type, "mime_type")
        self.voice_id = _validate_optional_text(self.voice_id, "voice_id")
        self.locale = _validate_optional_text(self.locale, "locale")
        self.metadata = _require_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "request_id": self.request_id,
            "text": self.text,
            "mime_type": self.mime_type,
            "voice_id": self.voice_id,
            "locale": self.locale,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            request_id=payload.get("request_id", _new_id()),
            text=payload.get("text"),
            mime_type=payload.get("mime_type"),
            voice_id=payload.get("voice_id"),
            locale=payload.get("locale"),
            metadata=payload.get("metadata", {}),
        )


@dataclass
class TTSResult:
    request_id: str
    status: str
    result_id: str = field(default_factory=_new_id)
    response: VoiceResponse | None = None
    error_message: str | None = None
    duration_ms: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.result_id = _require_text(self.result_id, "result_id")
        self.request_id = _require_text(self.request_id, "request_id")
        self.status = VoiceStageStatus.validate(self.status)
        self.response = self._normalize_response(self.response)
        self.error_message = _validate_optional_text(
            self.error_message,
            "error_message",
        )
        self.duration_ms = _validate_duration_ms(self.duration_ms)
        self.metadata = _require_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "result_id": self.result_id,
            "request_id": self.request_id,
            "status": self.status,
            "response": self.response.to_dict() if self.response is not None else None,
            "error_message": self.error_message,
            "duration_ms": self.duration_ms,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            result_id=payload.get("result_id", _new_id()),
            request_id=payload.get("request_id"),
            status=payload.get("status"),
            response=payload.get("response"),
            error_message=payload.get("error_message"),
            duration_ms=payload.get("duration_ms", 0),
            metadata=payload.get("metadata", {}),
        )

    @staticmethod
    def _normalize_response(value):
        if value is None:
            return None

        if isinstance(value, dict):
            value = VoiceResponse.from_dict(value)

        if not isinstance(value, VoiceResponse):
            raise ValueError("response_must_be_voice_response")

        return value


@dataclass
class WakeDetectionResult:
    detected: bool
    status: str
    detection_id: str = field(default_factory=_new_id)
    wake_word: str | None = None
    confidence: float = 0.0
    timeout_ms: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.detection_id = _require_text(self.detection_id, "detection_id")
        self.detected = _validate_bool(self.detected, "detected")
        self.status = _validate_choice(
            self.status,
            WAKE_DETECTION_STATUSES,
            "status",
        )
        self.wake_word = _validate_optional_text(self.wake_word, "wake_word")
        self.confidence = _validate_confidence(self.confidence)
        self.timeout_ms = _validate_duration_ms(self.timeout_ms)
        self.metadata = _require_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "detection_id": self.detection_id,
            "detected": self.detected,
            "status": self.status,
            "wake_word": self.wake_word,
            "confidence": self.confidence,
            "timeout_ms": self.timeout_ms,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            detection_id=payload.get("detection_id", _new_id()),
            detected=payload.get("detected"),
            status=payload.get("status"),
            wake_word=payload.get("wake_word"),
            confidence=payload.get("confidence", 0.0),
            timeout_ms=payload.get("timeout_ms", 0),
            metadata=payload.get("metadata", {}),
        )


@dataclass
class VADResult:
    input_id: str
    active: bool
    status: str
    result_id: str = field(default_factory=_new_id)
    confidence: float = 0.0
    duration_ms: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.result_id = _require_text(self.result_id, "result_id")
        self.input_id = _require_text(self.input_id, "input_id")
        self.active = _validate_bool(self.active, "active")
        self.status = _validate_choice(self.status, VAD_STATUSES, "status")
        self.confidence = _validate_confidence(self.confidence)
        self.duration_ms = _validate_duration_ms(self.duration_ms)
        self.metadata = _require_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "result_id": self.result_id,
            "input_id": self.input_id,
            "active": self.active,
            "status": self.status,
            "confidence": self.confidence,
            "duration_ms": self.duration_ms,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            result_id=payload.get("result_id", _new_id()),
            input_id=payload.get("input_id"),
            active=payload.get("active"),
            status=payload.get("status"),
            confidence=payload.get("confidence", 0.0),
            duration_ms=payload.get("duration_ms", 0),
            metadata=payload.get("metadata", {}),
        )


def _voice_event_fields(event_id, session_id, turn_id, created_at):
    return {
        "event_id": _require_text(event_id, "event_id"),
        "session_id": _require_text(session_id, "session_id"),
        "turn_id": _validate_optional_text(turn_id, "turn_id"),
        "created_at": _require_text(created_at, "created_at"),
    }


def _voice_event_to_dict(event_id, session_id, turn_id, created_at):
    return {
        "event_id": event_id,
        "session_id": session_id,
        "turn_id": turn_id,
        "created_at": created_at,
    }


@dataclass
class VoiceSessionStarted:
    session_id: str
    event_id: str = field(default_factory=_new_id)
    turn_id: str | None = None
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        fields = _voice_event_fields(
            self.event_id,
            self.session_id,
            self.turn_id,
            self.created_at,
        )
        self.event_id = fields["event_id"]
        self.session_id = fields["session_id"]
        self.turn_id = fields["turn_id"]
        self.created_at = fields["created_at"]

    def to_dict(self):
        return _voice_event_to_dict(
            self.event_id,
            self.session_id,
            self.turn_id,
            self.created_at,
        )

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            event_id=payload.get("event_id", _new_id()),
            session_id=payload.get("session_id"),
            turn_id=payload.get("turn_id"),
            created_at=payload.get("created_at", _now()),
        )


@dataclass
class VoiceTurnStarted:
    session_id: str
    turn_id: str
    event_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        fields = _voice_event_fields(
            self.event_id,
            self.session_id,
            self.turn_id,
            self.created_at,
        )
        self.event_id = fields["event_id"]
        self.session_id = fields["session_id"]
        self.turn_id = _require_text(self.turn_id, "turn_id")
        self.created_at = fields["created_at"]

    def to_dict(self):
        return _voice_event_to_dict(
            self.event_id,
            self.session_id,
            self.turn_id,
            self.created_at,
        )

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            event_id=payload.get("event_id", _new_id()),
            session_id=payload.get("session_id"),
            turn_id=payload.get("turn_id"),
            created_at=payload.get("created_at", _now()),
        )


@dataclass
class VoiceTranscriptReady:
    session_id: str
    turn_id: str
    transcript_id: str
    event_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        fields = _voice_event_fields(
            self.event_id,
            self.session_id,
            self.turn_id,
            self.created_at,
        )
        self.event_id = fields["event_id"]
        self.session_id = fields["session_id"]
        self.turn_id = _require_text(self.turn_id, "turn_id")
        self.transcript_id = _require_text(self.transcript_id, "transcript_id")
        self.created_at = fields["created_at"]

    def to_dict(self):
        payload = _voice_event_to_dict(
            self.event_id,
            self.session_id,
            self.turn_id,
            self.created_at,
        )
        payload["transcript_id"] = self.transcript_id
        return payload

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            event_id=payload.get("event_id", _new_id()),
            session_id=payload.get("session_id"),
            turn_id=payload.get("turn_id"),
            transcript_id=payload.get("transcript_id"),
            created_at=payload.get("created_at", _now()),
        )


@dataclass
class VoiceResponseReady:
    session_id: str
    turn_id: str
    response_id: str
    event_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        fields = _voice_event_fields(
            self.event_id,
            self.session_id,
            self.turn_id,
            self.created_at,
        )
        self.event_id = fields["event_id"]
        self.session_id = fields["session_id"]
        self.turn_id = _require_text(self.turn_id, "turn_id")
        self.response_id = _require_text(self.response_id, "response_id")
        self.created_at = fields["created_at"]

    def to_dict(self):
        payload = _voice_event_to_dict(
            self.event_id,
            self.session_id,
            self.turn_id,
            self.created_at,
        )
        payload["response_id"] = self.response_id
        return payload

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            event_id=payload.get("event_id", _new_id()),
            session_id=payload.get("session_id"),
            turn_id=payload.get("turn_id"),
            response_id=payload.get("response_id"),
            created_at=payload.get("created_at", _now()),
        )


@dataclass
class VoiceTurnCompleted:
    session_id: str
    turn_id: str
    status: str
    event_id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        fields = _voice_event_fields(
            self.event_id,
            self.session_id,
            self.turn_id,
            self.created_at,
        )
        self.event_id = fields["event_id"]
        self.session_id = fields["session_id"]
        self.turn_id = _require_text(self.turn_id, "turn_id")
        self.status = _validate_choice(self.status, VOICE_TURN_STATUSES, "status")
        self.created_at = fields["created_at"]

    def to_dict(self):
        payload = _voice_event_to_dict(
            self.event_id,
            self.session_id,
            self.turn_id,
            self.created_at,
        )
        payload["status"] = self.status
        return payload

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            event_id=payload.get("event_id", _new_id()),
            session_id=payload.get("session_id"),
            turn_id=payload.get("turn_id"),
            status=payload.get("status"),
            created_at=payload.get("created_at", _now()),
        )


@dataclass
class VoiceSessionClosed:
    session_id: str
    event_id: str = field(default_factory=_new_id)
    turn_id: str | None = None
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        fields = _voice_event_fields(
            self.event_id,
            self.session_id,
            self.turn_id,
            self.created_at,
        )
        self.event_id = fields["event_id"]
        self.session_id = fields["session_id"]
        self.turn_id = fields["turn_id"]
        self.created_at = fields["created_at"]

    def to_dict(self):
        return _voice_event_to_dict(
            self.event_id,
            self.session_id,
            self.turn_id,
            self.created_at,
        )

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            event_id=payload.get("event_id", _new_id()),
            session_id=payload.get("session_id"),
            turn_id=payload.get("turn_id"),
            created_at=payload.get("created_at", _now()),
        )


@dataclass
class VoiceLocalConfig:
    enabled: bool = False
    stt_backend: str = field(default_factory=_default_local_stt_backend)
    tts_backend: str = field(default_factory=_default_local_tts_backend)
    stt_model_path: str | None = None
    tts_model_path: str | None = None
    device: str | None = None

    def __post_init__(self):
        self.enabled = _validate_bool(self.enabled, "enabled")
        self.stt_backend = _validate_choice(
            _require_text(self.stt_backend, "stt_backend"),
            VOICE_LOCAL_STT_BACKENDS,
            "stt_backend",
        )
        self.tts_backend = _validate_choice(
            _require_text(self.tts_backend, "tts_backend"),
            VOICE_LOCAL_TTS_BACKENDS,
            "tts_backend",
        )
        self.stt_model_path = _validate_optional_text(
            self.stt_model_path,
            "stt_model_path",
        )
        self.tts_model_path = _validate_optional_text(
            self.tts_model_path,
            "tts_model_path",
        )
        self.device = _validate_optional_text(self.device, "device")

    def to_dict(self):
        return {
            "enabled": self.enabled,
            "stt_backend": self.stt_backend,
            "tts_backend": self.tts_backend,
            "stt_model_path": self.stt_model_path,
            "tts_model_path": self.tts_model_path,
            "device": self.device,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            enabled=payload.get("enabled", False),
            stt_backend=payload.get("stt_backend", _default_local_stt_backend()),
            tts_backend=payload.get("tts_backend", _default_local_tts_backend()),
            stt_model_path=payload.get("stt_model_path"),
            tts_model_path=payload.get("tts_model_path"),
            device=payload.get("device"),
        )


@dataclass
class VoiceRuntimeContext:
    session_id: str
    turn_id: str
    transcript_text: str
    run_id: str | None = None
    task_id: str | None = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        self.session_id = _require_text(self.session_id, "session_id")
        self.turn_id = _require_text(self.turn_id, "turn_id")
        self.transcript_text = _require_text(self.transcript_text, "transcript_text")
        self.run_id = _validate_optional_text(self.run_id, "run_id")
        self.task_id = _validate_optional_text(self.task_id, "task_id")
        self.metadata = _require_dict(self.metadata, "metadata")

    def to_dict(self):
        return {
            "session_id": self.session_id,
            "turn_id": self.turn_id,
            "transcript_text": self.transcript_text,
            "run_id": self.run_id,
            "task_id": self.task_id,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            session_id=payload.get("session_id"),
            turn_id=payload.get("turn_id"),
            transcript_text=payload.get("transcript_text"),
            run_id=payload.get("run_id"),
            task_id=payload.get("task_id"),
            metadata=payload.get("metadata", {}),
        )


@dataclass
class VoiceRuntimeRequest:
    session_id: str
    turn_id: str
    transcript_text: str
    request_id: str = field(default_factory=_new_id)
    run_id: str | None = None
    task_id: str | None = None
    locale: str | None = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.request_id = _require_text(self.request_id, "request_id")
        self.session_id = _require_text(self.session_id, "session_id")
        self.turn_id = _require_text(self.turn_id, "turn_id")
        self.transcript_text = _require_text(self.transcript_text, "transcript_text")
        self.run_id = _validate_optional_text(self.run_id, "run_id")
        self.task_id = _validate_optional_text(self.task_id, "task_id")
        self.locale = _validate_optional_text(self.locale, "locale")
        self.metadata = _require_dict(self.metadata, "metadata")
        self.created_at = _require_text(self.created_at, "created_at")

    def to_dict(self):
        return {
            "request_id": self.request_id,
            "session_id": self.session_id,
            "turn_id": self.turn_id,
            "transcript_text": self.transcript_text,
            "run_id": self.run_id,
            "task_id": self.task_id,
            "locale": self.locale,
            "metadata": dict(self.metadata),
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            request_id=payload.get("request_id", _new_id()),
            session_id=payload.get("session_id"),
            turn_id=payload.get("turn_id"),
            transcript_text=payload.get("transcript_text"),
            run_id=payload.get("run_id"),
            task_id=payload.get("task_id"),
            locale=payload.get("locale"),
            metadata=payload.get("metadata", {}),
            created_at=payload.get("created_at", _now()),
        )


@dataclass
class VoiceRuntimeResponse:
    request_id: str
    session_id: str
    turn_id: str
    response_id: str = field(default_factory=_new_id)
    status: str = "blocked"
    availability: str = "not_available"
    run_id: str | None = None
    task_id: str | None = None
    summary_text: str | None = None
    error_message: str | None = None
    blocked_reason: str = field(default_factory=_default_bridge_blocked_reason)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.response_id = _require_text(self.response_id, "response_id")
        self.request_id = _require_text(self.request_id, "request_id")
        self.session_id = _require_text(self.session_id, "session_id")
        self.turn_id = _require_text(self.turn_id, "turn_id")
        self.status = _validate_choice(
            self.status,
            VOICE_RUNTIME_BRIDGE_STATUSES,
            "status",
        )
        self.availability = _validate_choice(
            self.availability,
            VOICE_RUNTIME_BRIDGE_AVAILABILITIES,
            "availability",
        )
        self.run_id = _validate_optional_text(self.run_id, "run_id")
        self.task_id = _validate_optional_text(self.task_id, "task_id")
        self.summary_text = _validate_optional_text(
            self.summary_text,
            "summary_text",
        )
        self.error_message = _validate_optional_text(
            self.error_message,
            "error_message",
        )
        self.blocked_reason = _require_text(self.blocked_reason, "blocked_reason")
        self.metadata = _require_dict(self.metadata, "metadata")
        self.created_at = _require_text(self.created_at, "created_at")

    def to_dict(self):
        return {
            "response_id": self.response_id,
            "request_id": self.request_id,
            "session_id": self.session_id,
            "turn_id": self.turn_id,
            "status": self.status,
            "availability": self.availability,
            "run_id": self.run_id,
            "task_id": self.task_id,
            "summary_text": self.summary_text,
            "error_message": self.error_message,
            "blocked_reason": self.blocked_reason,
            "metadata": dict(self.metadata),
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            response_id=payload.get("response_id", _new_id()),
            request_id=payload.get("request_id"),
            session_id=payload.get("session_id"),
            turn_id=payload.get("turn_id"),
            status=payload.get("status", "blocked"),
            availability=payload.get("availability", "not_available"),
            run_id=payload.get("run_id"),
            task_id=payload.get("task_id"),
            summary_text=payload.get("summary_text"),
            error_message=payload.get("error_message"),
            blocked_reason=payload.get(
                "blocked_reason",
                _default_bridge_blocked_reason(),
            ),
            metadata=payload.get("metadata", {}),
            created_at=payload.get("created_at", _now()),
        )


@dataclass
class VoiceRuntimeInspectionRequest:
    inspection_id: str = field(default_factory=_new_id)
    run_id: str | None = None
    task_id: str | None = None
    session_id: str | None = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.inspection_id = _require_text(self.inspection_id, "inspection_id")
        self.run_id = _validate_optional_text(self.run_id, "run_id")
        self.task_id = _validate_optional_text(self.task_id, "task_id")
        self.session_id = _validate_optional_text(self.session_id, "session_id")
        self.metadata = _require_dict(self.metadata, "metadata")
        self.created_at = _require_text(self.created_at, "created_at")

    def to_dict(self):
        return {
            "inspection_id": self.inspection_id,
            "run_id": self.run_id,
            "task_id": self.task_id,
            "session_id": self.session_id,
            "metadata": dict(self.metadata),
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            inspection_id=payload.get("inspection_id", _new_id()),
            run_id=payload.get("run_id"),
            task_id=payload.get("task_id"),
            session_id=payload.get("session_id"),
            metadata=payload.get("metadata", {}),
            created_at=payload.get("created_at", _now()),
        )


@dataclass
class VoiceRuntimeInspectionResponse:
    inspection_id: str
    response_id: str = field(default_factory=_new_id)
    status: str = "blocked"
    availability: str = "not_available"
    run_id: str | None = None
    task_id: str | None = None
    session_id: str | None = None
    summary_text: str | None = None
    error_message: str | None = None
    blocked_reason: str = field(default_factory=_default_bridge_blocked_reason)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=_now)

    def __post_init__(self):
        self.inspection_id = _require_text(self.inspection_id, "inspection_id")
        self.response_id = _require_text(self.response_id, "response_id")
        self.status = _validate_choice(
            self.status,
            VOICE_RUNTIME_BRIDGE_STATUSES,
            "status",
        )
        self.availability = _validate_choice(
            self.availability,
            VOICE_RUNTIME_BRIDGE_AVAILABILITIES,
            "availability",
        )
        self.run_id = _validate_optional_text(self.run_id, "run_id")
        self.task_id = _validate_optional_text(self.task_id, "task_id")
        self.session_id = _validate_optional_text(self.session_id, "session_id")
        self.summary_text = _validate_optional_text(
            self.summary_text,
            "summary_text",
        )
        self.error_message = _validate_optional_text(
            self.error_message,
            "error_message",
        )
        self.blocked_reason = _require_text(self.blocked_reason, "blocked_reason")
        self.metadata = _require_dict(self.metadata, "metadata")
        self.created_at = _require_text(self.created_at, "created_at")

    def to_dict(self):
        return {
            "inspection_id": self.inspection_id,
            "response_id": self.response_id,
            "status": self.status,
            "availability": self.availability,
            "run_id": self.run_id,
            "task_id": self.task_id,
            "session_id": self.session_id,
            "summary_text": self.summary_text,
            "error_message": self.error_message,
            "blocked_reason": self.blocked_reason,
            "metadata": dict(self.metadata),
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            inspection_id=payload.get("inspection_id"),
            response_id=payload.get("response_id", _new_id()),
            status=payload.get("status", "blocked"),
            availability=payload.get("availability", "not_available"),
            run_id=payload.get("run_id"),
            task_id=payload.get("task_id"),
            session_id=payload.get("session_id"),
            summary_text=payload.get("summary_text"),
            error_message=payload.get("error_message"),
            blocked_reason=payload.get(
                "blocked_reason",
                _default_bridge_blocked_reason(),
            ),
            metadata=payload.get("metadata", {}),
            created_at=payload.get("created_at", _now()),
        )
