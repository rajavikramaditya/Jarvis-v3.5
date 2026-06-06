import importlib
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Protocol

from core.contracts.voice import VoiceInput
from core.services.voice_adapters import (
    NullSpeechToTextAdapter,
    NullTextToSpeechAdapter,
    NullVoiceActivityDetector,
    NullWakeDetector,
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

EXPECTED_VOICE_CONTRACTS = {
    "STTRequest",
    "STTResult",
    "TTSRequest",
    "TTSResult",
    "VADResult",
    "VoiceInput",
    "VoiceResponse",
    "VoiceResponseReady",
    "VoiceSession",
    "VoiceSessionClosed",
    "VoiceSessionStarted",
    "VoiceTranscript",
    "VoiceTranscriptReady",
    "VoiceTurn",
    "VoiceTurnCompleted",
    "VoiceTurnResult",
    "VoiceTurnStarted",
    "WakeDetectionResult",
}

EXPECTED_VOICE_PORTS = {
    "SpeechToText",
    "TextToSpeech",
    "WakeDetector",
    "VoiceActivityDetector",
}

EXPECTED_VOICE_ADAPTERS = {
    "NullSpeechToTextAdapter",
    "NullTextToSpeechAdapter",
    "NullVoiceActivityDetector",
    "NullWakeDetector",
}

WAKE_VAD_CONTRACTS = {
    "WakeDetectionResult",
    "VADResult",
}

WAKE_VAD_ADAPTERS = {
    "NullWakeDetector",
    "NullVoiceActivityDetector",
}

VOICE_STACK_MODULE_PATHS = [
    "core/contracts/voice.py",
    "core/ports/voice.py",
    "core/services/voice_session.py",
    "core/services/voice_adapters.py",
    "core/services/voice_pipeline.py",
    "core/services/voice_events.py",
]

FORBIDDEN_VOICE_STACK_REFERENCES = {
    "core.orchestrator",
    "core.executor",
    "core.verifier",
    "core.services.runtime",
    "core.services.runtime_store",
    "ai.reasoning_engine",
    "ReasoningEngine",
    "AgentRuntime",
    "RuntimeStore",
    "open(",
    "write_bytes",
    "read_bytes",
    "subprocess",
    "whisper",
    "piper",
    "pyaudio",
    "sounddevice",
    "speech_recognition",
    "pyttsx3",
    "librosa",
    "AudioSegment",
    "ffmpeg",
}


class VoicePhaseBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_voice_contracts_exist(self):
        voice = importlib.import_module("core.contracts.voice")

        for name in EXPECTED_VOICE_CONTRACTS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(voice, name))

    def test_voice_ports_exist(self):
        voice_ports = importlib.import_module("core.ports.voice")

        for name in EXPECTED_VOICE_PORTS:
            with self.subTest(name=name):
                protocol = getattr(voice_ports, name)
                self.assertTrue(issubclass(protocol, Protocol))

    def test_voice_session_service_exists(self):
        voice_session = importlib.import_module("core.services.voice_session")

        self.assertTrue(hasattr(voice_session, "VoiceSessionService"))

    def test_null_voice_adapters_exist(self):
        voice_adapters = importlib.import_module("core.services.voice_adapters")

        for name in EXPECTED_VOICE_ADAPTERS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(voice_adapters, name))

    def test_voice_pipeline_exists(self):
        voice_pipeline = importlib.import_module("core.services.voice_pipeline")

        self.assertTrue(hasattr(voice_pipeline, "VoicePipeline"))

    def test_voice_event_publisher_exists(self):
        voice_events = importlib.import_module("core.services.voice_events")

        self.assertTrue(hasattr(voice_events, "VoiceEventPublisher"))

    def test_wake_vad_contracts_exist(self):
        voice = importlib.import_module("core.contracts.voice")

        for name in WAKE_VAD_CONTRACTS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(voice, name))

    def test_wake_vad_adapters_exist(self):
        voice_adapters = importlib.import_module("core.services.voice_adapters")

        for name in WAKE_VAD_ADAPTERS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(voice_adapters, name))

    def test_importing_voice_stack_does_not_import_protected_modules(self):
        self._clear_voice_stack_and_protected_modules()
        self._import_voice_stack()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_voice_stack_has_no_forbidden_references(self):
        found = {}

        for relative_path in VOICE_STACK_MODULE_PATHS:
            source = self._source_without_comments(relative_path)
            matches = {
                reference
                for reference in FORBIDDEN_VOICE_STACK_REFERENCES
                if reference in source
            }
            if matches:
                found[relative_path] = matches

        self.assertEqual(found, {})

    def test_voice_stack_construction_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            pipeline = VoicePipeline(
                VoiceSessionService(),
                NullSpeechToTextAdapter(),
                NullTextToSpeechAdapter(),
                VoiceEventPublisher(),
            )
            session = pipeline.start_session()
            pipeline.process_input(
                session.session_id,
                VoiceInput(
                    input_id="phase-input-1",
                    session_id=session.session_id,
                    source="buffer",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            )
            pipeline.close_session(session.session_id)
            NullWakeDetector().poll()
            NullVoiceActivityDetector().detect(
                VoiceInput(
                    input_id="phase-input-2",
                    session_id=session.session_id,
                    source="buffer",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            )

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_voice_stack_lifecycle_publishes_events_without_runtime_store(self):
        publisher = VoiceEventPublisher()
        pipeline = VoicePipeline(
            VoiceSessionService(),
            NullSpeechToTextAdapter(),
            NullTextToSpeechAdapter(),
            publisher,
        )
        session = pipeline.start_session()
        pipeline.process_input(
            session.session_id,
            VoiceInput(
                input_id="phase-input-3",
                session_id=session.session_id,
                source="buffer",
                mime_type="audio/wav",
                duration_ms=1000,
                locale="en-US",
            ),
        )
        pipeline.close_session(session.session_id)

        self.assertEqual(len(publisher.list_events()), 6)

    def _import_voice_stack(self):
        importlib.import_module("core.contracts.voice")
        importlib.import_module("core.ports.voice")
        importlib.import_module("core.services.voice_session")
        importlib.import_module("core.services.voice_adapters")
        importlib.import_module("core.services.voice_events")
        importlib.import_module("core.services.voice_pipeline")

    def _clear_voice_stack_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name in {
                "core.contracts.voice",
                "core.ports.voice",
                "core.services.voice_session",
                "core.services.voice_adapters",
                "core.services.voice_pipeline",
                "core.services.voice_events",
            }:
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

    def _source_without_comments(self, relative_path):
        return "\n".join(
            line
            for line in (self.root / relative_path).read_text(
                encoding="utf-8",
            ).splitlines()
            if not line.strip().startswith("#")
        )


if __name__ == "__main__":
    unittest.main()
