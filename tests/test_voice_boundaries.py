import importlib
import inspect
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Protocol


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

VOICE_MODULE_PATHS = [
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

EXPECTED_LOCAL_VOICE_ADAPTERS = {
    "WhisperSTTAdapter",
    "PiperTTSAdapter",
}

EXPECTED_VOICE_ADAPTERS = {
    "NullSpeechToTextAdapter",
    "NullTextToSpeechAdapter",
    "NullVoiceActivityDetector",
    "NullWakeDetector",
}

FORBIDDEN_VOICE_REFERENCES = {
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


class VoiceBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_importing_voice_contracts_does_not_import_protected_modules(self):
        self._fresh_voice_contracts_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_voice_ports_does_not_import_protected_modules(self):
        self._fresh_voice_ports_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_voice_contracts_are_importable(self):
        voice = self._fresh_voice_contracts_import()

        for name in EXPECTED_VOICE_CONTRACTS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(voice, name))

    def test_voice_ports_are_importable_protocols(self):
        voice_ports = self._fresh_voice_ports_import()

        for name in EXPECTED_VOICE_PORTS:
            with self.subTest(name=name):
                protocol = getattr(voice_ports, name)
                self.assertTrue(issubclass(protocol, Protocol))

    def test_voice_ports_expose_expected_methods(self):
        voice_ports = self._fresh_voice_ports_import()

        self.assertTrue(hasattr(voice_ports.SpeechToText, "transcribe"))
        self.assertTrue(hasattr(voice_ports.TextToSpeech, "synthesize"))
        self.assertTrue(hasattr(voice_ports.WakeDetector, "poll"))
        self.assertTrue(hasattr(voice_ports.VoiceActivityDetector, "detect"))

    def test_voice_port_signatures_use_voice_contracts(self):
        voice_ports = self._fresh_voice_ports_import()

        stt = inspect.signature(voice_ports.SpeechToText.transcribe)
        tts = inspect.signature(voice_ports.TextToSpeech.synthesize)
        wake = inspect.signature(voice_ports.WakeDetector.poll)
        vad = inspect.signature(voice_ports.VoiceActivityDetector.detect)

        self.assertEqual(list(stt.parameters), ["self", "request"])
        self.assertEqual(stt.return_annotation.__name__, "STTResult")

        self.assertEqual(list(tts.parameters), ["self", "request"])
        self.assertEqual(tts.return_annotation.__name__, "TTSResult")

        self.assertEqual(list(wake.parameters), ["self", "timeout_ms"])
        self.assertEqual(wake.parameters["timeout_ms"].default, 0)
        self.assertEqual(wake.return_annotation.__name__, "WakeDetectionResult")

        self.assertEqual(list(vad.parameters), ["self", "voice_input"])
        self.assertEqual(vad.return_annotation.__name__, "VADResult")

    def test_voice_modules_create_no_runtime_state_files(self):
        before = self._runtime_state_snapshot()

        self._fresh_voice_contracts_import()
        self._fresh_voice_ports_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_voice_modules_have_no_forbidden_references(self):
        found = {}

        for relative_path in VOICE_MODULE_PATHS:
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

    def test_voice_ports_define_no_implementation_classes(self):
        voice_ports = self._fresh_voice_ports_import()

        public_classes = {
            name
            for name, value in vars(voice_ports).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == voice_ports.__name__
        }

        self.assertEqual(public_classes, EXPECTED_VOICE_PORTS)

    def test_importing_voice_session_service_does_not_import_protected_modules(self):
        self._fresh_voice_session_service_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_session_service_creates_no_files(self):
        voice_session = self._fresh_voice_session_service_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            voice_session.VoiceSessionService()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_voice_session_service_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_voice_session_service_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_voice_adapters_does_not_import_protected_modules(self):
        self._fresh_voice_adapters_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_adapters_creates_no_files(self):
        voice_adapters = self._fresh_voice_adapters_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            voice_adapters.NullSpeechToTextAdapter()
            voice_adapters.NullTextToSpeechAdapter()
            voice_adapters.NullWakeDetector()
            voice_adapters.NullVoiceActivityDetector()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_voice_adapters_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_voice_adapters_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_voice_adapters_define_expected_classes(self):
        voice_adapters = self._fresh_voice_adapters_import()

        public_classes = {
            name
            for name, value in vars(voice_adapters).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == voice_adapters.__name__
        }

        self.assertEqual(public_classes, EXPECTED_VOICE_ADAPTERS)

    def test_importing_voice_pipeline_does_not_import_protected_modules(self):
        self._fresh_voice_pipeline_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_pipeline_creates_no_files(self):
        voice_pipeline = self._fresh_voice_pipeline_import()
        voice_session = importlib.import_module("core.services.voice_session")
        voice_adapters = importlib.import_module("core.services.voice_adapters")

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            voice_events = importlib.import_module("core.services.voice_events")

            voice_pipeline.VoicePipeline(
                voice_session.VoiceSessionService(),
                voice_adapters.NullSpeechToTextAdapter(),
                voice_adapters.NullTextToSpeechAdapter(),
                voice_events.VoiceEventPublisher(),
            )

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_voice_pipeline_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_voice_pipeline_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_voice_events_does_not_import_protected_modules(self):
        self._fresh_voice_events_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_event_publisher_creates_no_files(self):
        voice_events = self._fresh_voice_events_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            voice_events.VoiceEventPublisher()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_voice_events_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_voice_events_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_voice_local_adapters_does_not_import_protected_modules(self):
        self._fresh_voice_local_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_local_adapters_creates_no_files(self):
        voice_local = self._fresh_voice_local_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            voice_local.WhisperSTTAdapter()
            voice_local.PiperTTSAdapter()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_voice_local_adapters_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_voice_local_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_voice_local_adapters_define_expected_classes(self):
        voice_local = self._fresh_voice_local_import()

        public_classes = {
            name
            for name, value in vars(voice_local).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == voice_local.__name__
        }

        self.assertEqual(public_classes, EXPECTED_LOCAL_VOICE_ADAPTERS)

    def test_voice_local_adapters_expose_backend_metadata_constants(self):
        voice_local = self._fresh_voice_local_import()

        self.assertEqual(voice_local.BACKEND_NOT_AVAILABLE, "backend_not_available")
        self.assertEqual(voice_local.BACKEND_NOT_WIRED, "backend_not_wired")
        self.assertEqual(voice_local.WhisperSTTAdapter.BACKEND_NAME, "whisper")
        self.assertEqual(voice_local.PiperTTSAdapter.BACKEND_NAME, "piper")

    def test_importing_voice_adapter_factory_does_not_import_protected_modules(self):
        self._fresh_voice_adapter_factory_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_adapter_factory_creates_no_files(self):
        voice_factory = self._fresh_voice_adapter_factory_import()
        voice_contracts = importlib.import_module("core.contracts.voice")

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            voice_factory.VoiceAdapterFactory(
                voice_contracts.VoiceLocalConfig(),
            )

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_voice_adapter_factory_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_voice_adapter_factory_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_voice_adapter_factory_exposes_expected_api(self):
        voice_factory = self._fresh_voice_adapter_factory_import()

        self.assertTrue(hasattr(voice_factory, "VoiceAdapterFactory"))
        self.assertTrue(callable(voice_factory.VoiceAdapterFactory))
        self.assertTrue(hasattr(voice_factory.VoiceAdapterFactory, "__init__"))

        factory = voice_factory.VoiceAdapterFactory(
            importlib.import_module("core.contracts.voice").VoiceLocalConfig(),
        )

        self.assertTrue(callable(factory.create_stt))
        self.assertTrue(callable(factory.create_tts))

    def test_importing_voice_loop_does_not_import_protected_modules(self):
        self._fresh_voice_loop_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_loop_creates_no_files(self):
        voice_loop = self._fresh_voice_loop_import()
        voice_contracts = importlib.import_module("core.contracts.voice")

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            voice_loop.VoiceLoop(voice_contracts.VoiceLocalConfig())

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_voice_loop_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_voice_loop_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_voice_loop_exposes_expected_api(self):
        voice_loop = self._fresh_voice_loop_import()
        voice_contracts = importlib.import_module("core.contracts.voice")

        loop = voice_loop.VoiceLoop(voice_contracts.VoiceLocalConfig())

        self.assertTrue(callable(loop.start))
        self.assertTrue(callable(loop.stop))
        self.assertTrue(callable(loop.run_once))

    def test_importing_voice_smoke_does_not_import_protected_modules(self):
        self._fresh_voice_smoke_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_smoke_harness_creates_no_files(self):
        voice_smoke = self._fresh_voice_smoke_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            voice_smoke.VoiceSmokeHarness()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_voice_smoke_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_voice_smoke_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_voice_smoke_exposes_expected_api(self):
        voice_smoke = self._fresh_voice_smoke_import()

        harness = voice_smoke.VoiceSmokeHarness()

        self.assertTrue(callable(harness.run_text_smoke))

    def test_voice_smoke_derives_ok_from_turn_status(self):
        voice_smoke = self._fresh_voice_smoke_import()
        voice_contracts = importlib.import_module("core.contracts.voice")

        default_result = voice_smoke.VoiceSmokeHarness().run_text_smoke("boundary smoke")
        failed_result = voice_smoke.VoiceSmokeHarness(
            voice_contracts.VoiceLocalConfig(enabled=True),
        ).run_text_smoke("boundary smoke")

        self.assertTrue(default_result["ok"])
        self.assertFalse(failed_result["ok"])
        self.assertEqual(failed_result["error_message"], "backend_not_available")
        self.assertEqual(failed_result["event_count"], 4)
        self.assertEqual(failed_result["session_status"], "ended")

    def test_voice_architecture_audit_module_paths_cover_phase_stack(self):
        required_paths = {
            "core/contracts/voice.py",
            "core/ports/voice.py",
            "core/services/voice_session.py",
            "core/services/voice_adapters.py",
            "core/adapters/voice_local.py",
            "core/services/voice_adapter_factory.py",
            "core/services/voice_pipeline.py",
            "core/services/voice_events.py",
            "core/services/voice_loop.py",
            "core/services/voice_smoke.py",
        }

        self.assertTrue(required_paths.issubset(set(VOICE_MODULE_PATHS)))

    def test_voice_architecture_audit_stack_imports_without_protected_modules(self):
        self._clear_voice_and_protected_modules()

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

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_voice_architecture_audit_has_no_runtime_store_references(self):
        found = self._find_architecture_forbidden_references(
            {
                "RuntimeStore",
                "core.services.runtime_store",
                "core.services.runtime",
            },
        )

        self.assertEqual(found, {})

    def test_voice_architecture_audit_has_no_orchestrator_or_reasoning_references(self):
        found = self._find_architecture_forbidden_references(
            {
                "core.orchestrator",
                "ai.reasoning_engine",
                "ReasoningEngine",
            },
        )

        self.assertEqual(found, {})

    def test_voice_architecture_audit_has_no_subprocess_references(self):
        found = self._find_architecture_forbidden_references({"subprocess"})

        self.assertEqual(found, {})

    def test_voice_architecture_audit_has_no_file_write_references(self):
        found = self._find_architecture_forbidden_references(
            {"open(", "write_bytes", "read_bytes"},
        )

        self.assertEqual(found, {})

    def test_voice_pipeline_propagates_adapter_failures(self):
        source = self._source_without_comments("core/services/voice_pipeline.py")

        self.assertIn('stt_result.status == "failed"', source)
        self.assertIn('tts_result.status == "failed"', source)
        self.assertIn("_finalize_turn", source)

    def _find_architecture_forbidden_references(self, references):
        found = {}

        for relative_path in VOICE_MODULE_PATHS:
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

    def _forbidden_references_for(self, relative_path):
        if relative_path == "core/contracts/voice.py":
            return FORBIDDEN_VOICE_REFERENCES - {"whisper", "piper"}
        return FORBIDDEN_VOICE_REFERENCES

    def _fresh_voice_smoke_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_smoke")

    def _fresh_voice_loop_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_loop")

    def _fresh_voice_adapter_factory_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_adapter_factory")

    def _fresh_voice_local_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.adapters.voice_local")

    def _fresh_voice_events_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_events")

    def _fresh_voice_pipeline_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_pipeline")

    def _fresh_voice_adapters_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_adapters")

    def _fresh_voice_session_service_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_session")

    def _fresh_voice_contracts_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.contracts.voice")

    def _fresh_voice_ports_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.ports.voice")

    def _clear_voice_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name in {
                "core.contracts.voice",
                "core.ports.voice",
                "core.services.voice_session",
                "core.services.voice_adapters",
                "core.services.voice_adapter_factory",
                "core.services.voice_loop",
                "core.services.voice_smoke",
                "core.services.voice_pipeline",
                "core.services.voice_events",
                "core.adapters.voice_local",
            }:
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

    def _runtime_state_snapshot(self):
        patterns = [
            "data/semantic/*.db",
            "data/semantic/*.db-*",
            "data/memory/*.db",
            "data/memory/*.db-*",
            "data/cache/*",
            "*.log",
        ]
        found = set()

        for pattern in patterns:
            for path in self.root.glob(pattern):
                if path.is_file():
                    found.add(path.relative_to(self.root).as_posix())

        return found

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
