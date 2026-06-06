# =========================================================
# FILE: core/services/voice_events.py
# JARVIS v3.5 - VOICE EVENT PUBLISHER FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic in-memory voice event storage only
# - No packet bus, RuntimeStore, orchestration, or reasoning integration
# - No filesystem writes, microphone access, or audio processing
# =========================================================

from core.contracts.voice import (
    VoiceResponseReady,
    VoiceSessionClosed,
    VoiceSessionStarted,
    VoiceTranscriptReady,
    VoiceTurnCompleted,
    VoiceTurnStarted,
)


VOICE_EVENT_TYPES = (
    VoiceSessionStarted,
    VoiceTurnStarted,
    VoiceTranscriptReady,
    VoiceResponseReady,
    VoiceTurnCompleted,
    VoiceSessionClosed,
)


class VoiceEventPublisher:
    def __init__(self):
        self._events: list = []

    def publish(self, event):
        self._validate_event(event)
        self._events.append(event)
        return event

    def list_events(self):
        return list(self._events)

    def clear(self):
        self._events = []

    def _validate_event(self, event):
        if not isinstance(event, VOICE_EVENT_TYPES):
            raise ValueError("event_must_be_voice_event")
