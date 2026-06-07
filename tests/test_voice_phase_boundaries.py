import importlib
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Protocol

from core.contracts.voice import STTRequest, TTSRequest, VoiceInput, VoiceLocalConfig
from core.adapters.voice_local import PiperTTSAdapter, WhisperSTTAdapter
from core.ports.voice import SpeechToText, TextToSpeech
from core.services.voice_adapters import (
    NullSpeechToTextAdapter,
    NullTextToSpeechAdapter,
    NullVoiceActivityDetector,
    NullWakeDetector,
)
from core.services.voice_adapter_factory import VoiceAdapterFactory
from core.services.voice_events import VoiceEventPublisher
from core.services.voice_loop import VoiceLoop
from core.services.voice_pipeline import VoicePipeline
from core.services.voice_session import VoiceSessionService
from core.services.voice_smoke import VoiceSmokeHarness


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
    "VoiceLocalConfig",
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

EXPECTED_LOCAL_VOICE_ADAPTERS = {
    "WhisperSTTAdapter",
    "PiperTTSAdapter",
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
    "core/services/voice_adapter_factory.py",
    "core/services/voice_loop.py",
    "core/services/voice_smoke.py",
    "core/services/voice_pipeline.py",
    "core/services/voice_events.py",
    "core/adapters/voice_local.py",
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

VOICE_PHASE_STACK_LAYERS = {
    "contracts": ("core.contracts.voice", EXPECTED_VOICE_CONTRACTS),
    "ports": ("core.ports.voice", EXPECTED_VOICE_PORTS),
    "session_service": ("core.services.voice_session", {"VoiceSessionService"}),
    "null_adapters": ("core.services.voice_adapters", EXPECTED_VOICE_ADAPTERS),
    "local_adapters": ("core.adapters.voice_local", EXPECTED_LOCAL_VOICE_ADAPTERS),
    "adapter_factory": ("core.services.voice_adapter_factory", {"VoiceAdapterFactory"}),
    "pipeline": ("core.services.voice_pipeline", {"VoicePipeline"}),
    "event_publisher": ("core.services.voice_events", {"VoiceEventPublisher"}),
    "voice_loop": ("core.services.voice_loop", {"VoiceLoop"}),
    "smoke_harness": ("core.services.voice_smoke", {"VoiceSmokeHarness"}),
}

RUNTIME_FORBIDDEN_REFERENCES = {
    "RuntimeStore",
    "core.services.runtime_store",
    "core.services.runtime",
    "AgentRuntime",
}

ORCHESTRATOR_FORBIDDEN_REFERENCES = {
    "core.orchestrator",
    "ai.reasoning_engine",
    "ReasoningEngine",
    "core.executor",
    "core.verifier",
}

MICROPHONE_FORBIDDEN_REFERENCES = {
    "pyaudio",
    "sounddevice",
    "speech_recognition",
}


class VoicePhaseBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_voice_contracts_exist(self):
        voice = importlib.import_module("core.contracts.voice")

        for name in EXPECTED_VOICE_CONTRACTS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(voice, name))

    def test_voice_local_config_defaults_are_safe(self):
        voice = importlib.import_module("core.contracts.voice")

        config = voice.VoiceLocalConfig()

        self.assertFalse(config.enabled)
        self.assertEqual(config.stt_backend, "whisper")
        self.assertEqual(config.tts_backend, "piper")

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

    def test_local_voice_adapters_exist(self):
        voice_local = importlib.import_module("core.adapters.voice_local")

        for name in EXPECTED_LOCAL_VOICE_ADAPTERS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(voice_local, name))

    def test_voice_services_exist(self):
        modules = {
            "VoiceSessionService": "core.services.voice_session",
            "VoicePipeline": "core.services.voice_pipeline",
            "VoiceEventPublisher": "core.services.voice_events",
            "VoiceAdapterFactory": "core.services.voice_adapter_factory",
            "VoiceLoop": "core.services.voice_loop",
            "VoiceSmokeHarness": "core.services.voice_smoke",
        }

        for class_name, module_name in modules.items():
            with self.subTest(class_name=class_name):
                module = importlib.import_module(module_name)
                self.assertTrue(hasattr(module, class_name))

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
            forbidden = self._forbidden_references_for(relative_path)
            matches = {
                reference
                for reference in forbidden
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

            loop = VoiceLoop(VoiceLocalConfig())
            loop.start()
            loop.run_once(
                VoiceInput(
                    input_id="phase-input-3",
                    session_id=loop._session.session_id,
                    source="file",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            )
            loop.stop()

            VoiceSmokeHarness().run_text_smoke("phase smoke")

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
                input_id="phase-input-4",
                session_id=session.session_id,
                source="buffer",
                mime_type="audio/wav",
                duration_ms=1000,
                locale="en-US",
            ),
        )
        pipeline.close_session(session.session_id)

        self.assertEqual(len(publisher.list_events()), 6)

    def test_voice_smoke_harness_run_succeeds(self):
        result = VoiceSmokeHarness().run_text_smoke("phase smoke")

        self.assertTrue(result["ok"])
        self.assertEqual(result["event_count"], VoiceSmokeHarness.EXPECTED_EVENT_COUNT)
        self.assertEqual(result["session_status"], "ended")

    def test_voice_phase_audit_contains_required_stack_layers(self):
        for layer_name, (module_name, symbols) in VOICE_PHASE_STACK_LAYERS.items():
            module = importlib.import_module(module_name)
            with self.subTest(layer=layer_name, module=module_name):
                for symbol in symbols:
                    self.assertTrue(hasattr(module, symbol), symbol)

    def test_voice_phase_audit_ports_are_protocol_only(self):
        voice_ports = importlib.import_module("core.ports.voice")

        for name in EXPECTED_VOICE_PORTS:
            with self.subTest(name=name):
                self.assertTrue(issubclass(getattr(voice_ports, name), Protocol))

    def test_voice_phase_audit_uses_protocol_based_adapters(self):
        pipeline = VoicePipeline(
            VoiceSessionService(),
            WhisperSTTAdapter(),
            PiperTTSAdapter(),
            VoiceEventPublisher(),
        )

        self.assertIsInstance(pipeline.stt_adapter, SpeechToText)
        self.assertIsInstance(pipeline.tts_adapter, TextToSpeech)

        factory = VoiceAdapterFactory(VoiceLocalConfig())
        self.assertIsInstance(factory.create_stt(), SpeechToText)
        self.assertIsInstance(factory.create_tts(), TextToSpeech)

    def test_voice_phase_audit_has_no_runtime_store_dependency(self):
        found = self._find_forbidden_references(RUNTIME_FORBIDDEN_REFERENCES)

        self.assertEqual(found, {})

    def test_voice_phase_audit_has_no_orchestrator_or_reasoning_dependency(self):
        found = self._find_forbidden_references(ORCHESTRATOR_FORBIDDEN_REFERENCES)

        self.assertEqual(found, {})

    def test_voice_phase_audit_has_no_microphone_access(self):
        found = self._find_forbidden_references(MICROPHONE_FORBIDDEN_REFERENCES)

        self.assertEqual(found, {})

        loop = VoiceLoop(VoiceLocalConfig())
        loop.start()
        with self.assertRaises(ValueError) as error:
            loop.run_once(
                VoiceInput(
                    input_id="phase-microphone-input",
                    session_id=loop._session.session_id,
                    source="microphone",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            )
        self.assertEqual(str(error.exception), "invalid_voice_input_source")
        loop.stop()

    def test_voice_phase_audit_local_adapters_do_not_execute_real_backends(self):
        self._clear_voice_stack_and_protected_modules()

        stt = WhisperSTTAdapter(backend_available=True)
        tts = PiperTTSAdapter(backend_available=True)

        stt_result = stt.transcribe(
            STTRequest(
                request_id="phase-stt-request",
                voice_input=VoiceInput(
                    input_id="phase-input-5",
                    session_id="phase-session",
                    source="buffer",
                    mime_type="audio/wav",
                    duration_ms=1000,
                    locale="en-US",
                ),
            ),
        )
        tts_result = tts.synthesize(
            TTSRequest(
                request_id="phase-tts-request",
                text="phase smoke",
                mime_type="audio/wav",
            ),
        )

        backend_modules = {
            name
            for name in sys.modules
            if name == "whisper"
            or name.startswith("whisper.")
            or name == "piper"
            or name.startswith("piper.")
        }

        self.assertEqual(backend_modules, set())
        self.assertEqual(stt_result.status, "failed")
        self.assertEqual(tts_result.status, "failed")
        self.assertTrue(stt_result.metadata["blocked"])
        self.assertTrue(tts_result.metadata["blocked"])

    def test_voice_phase_audit_has_no_subprocess_usage(self):
        found = self._find_forbidden_references({"subprocess"})

        self.assertEqual(found, {})

    def test_voice_phase_audit_has_no_file_writes(self):
        found = self._find_forbidden_references({"open(", "write_bytes", "read_bytes"})

        self.assertEqual(found, {})

    def _find_forbidden_references(self, references):
        found = {}

        for relative_path in VOICE_STACK_MODULE_PATHS:
            source = self._source_without_comments(relative_path)
            forbidden = self._forbidden_references_for(relative_path)
            matches = {
                reference
                for reference in references
                if reference in source and reference in forbidden
            }
            if matches:
                found[relative_path] = matches

        return found

    def _import_voice_stack(self):
        for module_name in (
            "core.contracts.voice",
            "core.ports.voice",
            "core.services.voice_session",
            "core.services.voice_adapters",
            "core.adapters.voice_local",
            "core.services.voice_adapter_factory",
            "core.services.voice_events",
            "core.services.voice_pipeline",
            "core.services.voice_loop",
            "core.services.voice_smoke",
        ):
            importlib.import_module(module_name)

    def _clear_voice_stack_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name in {
                "core.contracts.voice",
                "core.ports.voice",
                "core.services.voice_session",
                "core.services.voice_adapters",
                "core.adapters.voice_local",
                "core.services.voice_adapter_factory",
                "core.services.voice_pipeline",
                "core.services.voice_events",
                "core.services.voice_loop",
                "core.services.voice_smoke",
            }:
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

    def _forbidden_references_for(self, relative_path):
        if relative_path == "core/contracts/voice.py":
            return FORBIDDEN_VOICE_STACK_REFERENCES - {"whisper", "piper"}
        return FORBIDDEN_VOICE_STACK_REFERENCES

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
