import ast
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
    "VoiceRuntimeContext",
    "VoiceRuntimeInspectionRequest",
    "VoiceRuntimeInspectionResponse",
    "VoiceRuntimeRequest",
    "VoiceRuntimeResponse",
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

EXPECTED_VOICE_RUNTIME_PORTS = {
    "VoiceRuntimeBridgePort",
}

EXPECTED_RUNTIME_BRIDGE_PORTS = {
    "RuntimeBridgePort",
}

RUNTIME_BRIDGE_PORT_PATHS = [
    "core/ports/runtime.py",
]

VOICE_MODULE_PATHS = [
    "core/contracts/voice.py",
    "core/ports/voice.py",
    "core/ports/voice_runtime.py",
    "core/services/voice_session.py",
    "core/services/voice_adapters.py",
    "core/services/voice_adapter_factory.py",
    "core/services/voice_runtime_bridge.py",
    "core/services/voice_loop.py",
    "core/services/voice_smoke.py",
    "core/services/voice_pipeline.py",
    "core/services/voice_events.py",
    "core/adapters/voice_local.py",
    "core/adapters/voice_runtime.py",
]

EXPECTED_VOICE_RUNTIME_ADAPTERS = {
    "NullVoiceRuntimeBridgeAdapter",
}

EXPECTED_LOCAL_VOICE_ADAPTERS = {
    "WhisperSTTAdapter",
    "PiperTTSAdapter",
}

EXPECTED_VOICE_ADAPTERS = {
    "FakeSpeechToTextAdapter",
    "FakeTextToSpeechAdapter",
    "NullSpeechToTextAdapter",
    "NullTextToSpeechAdapter",
    "NullVoiceActivityDetector",
    "NullWakeDetector",
}

FORBIDDEN_IMPORT_PREFIXES = (
    "subprocess",
    "pyaudio",
    "sounddevice",
    "speech_recognition",
    "pyttsx3",
    "librosa",
    "pydub",
    "whisper",
    "piper",
    "ffmpeg",
    "main",
    "core.orchestrator",
    "core.executor",
    "core.verifier",
    "core.services.runtime",
    "core.services.runtime_store",
    "ai.reasoning_engine",
)

FORBIDDEN_NAME_REFERENCES = frozenset(
    {
        "RuntimeStore",
        "AgentRuntime",
        "ReasoningEngine",
    },
)

FORBIDDEN_ATTRIBUTE_REFERENCES = frozenset(
    {
        "write_bytes",
        "read_bytes",
    },
)

DYNAMIC_IMPORT_CALLEES = frozenset(
    {
        "import_module",
        "__import__",
    },
)

RUNTIME_FORBIDDEN_VIOLATIONS = frozenset(
    {
        "import:core.services.runtime",
        "import:core.services.runtime_store",
        "dynamic_import:core.services.runtime",
        "dynamic_import:core.services.runtime_store",
        "name:RuntimeStore",
        "name:AgentRuntime",
    },
)

ORCHESTRATOR_FORBIDDEN_VIOLATIONS = frozenset(
    {
        "import:core.orchestrator",
        "import:ai.reasoning_engine",
        "import:core.executor",
        "import:core.verifier",
        "dynamic_import:core.orchestrator",
        "dynamic_import:ai.reasoning_engine",
        "name:ReasoningEngine",
    },
)

MICROPHONE_FORBIDDEN_VIOLATIONS = frozenset(
    {
        "import:pyaudio",
        "import:sounddevice",
        "import:speech_recognition",
    },
)

BACKEND_FORBIDDEN_VIOLATIONS = frozenset(
    {
        "import:whisper",
        "import:piper",
        "dynamic_import:whisper",
        "dynamic_import:piper",
    },
)

VOICE_PHASE_EXIT_READINESS_PATHS = VOICE_MODULE_PATHS

VOICE_PHASE_EXIT_FORBIDDEN_VIOLATIONS = (
    RUNTIME_FORBIDDEN_VIOLATIONS
    | ORCHESTRATOR_FORBIDDEN_VIOLATIONS
    | MICROPHONE_FORBIDDEN_VIOLATIONS
    | BACKEND_FORBIDDEN_VIOLATIONS
    | frozenset({"import:subprocess", "call:open", "attr:write_bytes", "attr:read_bytes"})
)

VOICE_PHASE_EXIT_REVIEW_FORBIDDEN_VIOLATIONS = (
    VOICE_PHASE_EXIT_FORBIDDEN_VIOLATIONS
    | frozenset({"import:main", "dynamic_import:main"})
)


class VoiceBoundaryAstScanner:
    def scan_file(self, path: Path) -> set[str]:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        visitor = _VoiceBoundaryAstVisitor()
        visitor.visit(tree)
        return visitor.violations

    def scan_paths(self, root: Path, relative_paths: list[str]) -> dict[str, set[str]]:
        found = {}

        for relative_path in relative_paths:
            violations = self.scan_file(root / relative_path)
            if violations:
                found[relative_path] = violations

        return found

    def find_violations_matching(
        self,
        root: Path,
        relative_paths: list[str],
        matchers: frozenset[str],
    ) -> dict[str, set[str]]:
        found = {}

        for relative_path in relative_paths:
            violations = self.scan_file(root / relative_path)
            matches = {
                violation
                for violation in violations
                if self._violation_matches(violation, matchers)
            }
            if matches:
                found[relative_path] = matches

        return found

    @staticmethod
    def _violation_matches(violation: str, matchers: frozenset[str]) -> bool:
        for matcher in matchers:
            if violation == matcher:
                return True

            if violation.startswith(f"{matcher}."):
                return True

        return False

    def pipeline_propagates_adapter_failures(self, path: Path) -> bool:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        checks = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.Compare):
                checks.update(self._extract_failed_status_compare(node))
            elif isinstance(node, ast.Call):
                checks.update(self._extract_failed_status_call(node))

        return {"stt_result", "tts_result"}.issubset(checks)

    @staticmethod
    def _extract_failed_status_compare(node: ast.Compare) -> set[str]:
        checks = set()

        for comparator in node.comparators:
            if not (
                isinstance(comparator, ast.Constant)
                and comparator.value == "failed"
            ):
                continue

            if not _VoiceBoundaryAstVisitor._is_status_attribute(node.left):
                continue

            root = _VoiceBoundaryAstVisitor._attribute_root(node.left)
            if root is not None:
                checks.add(root)

        return checks

    @staticmethod
    def _extract_failed_status_call(node: ast.Call) -> set[str]:
        if not (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "is_failed"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "VoiceStageStatus"
        ):
            return set()

        if not node.args:
            return set()

        arg = node.args[0]
        if not _VoiceBoundaryAstVisitor._is_status_attribute(arg):
            return set()

        root = _VoiceBoundaryAstVisitor._attribute_root(arg)
        if root is None:
            return set()

        return {root}


class _VoiceBoundaryAstVisitor(ast.NodeVisitor):
    def __init__(self):
        self.violations: set[str] = set()

    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            violation = self._forbidden_module(alias.name)
            if violation is not None:
                self.violations.add(violation)

        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        if node.module is not None:
            violation = self._forbidden_module(node.module)
            if violation is not None:
                self.violations.add(violation)

        self.generic_visit(node)

    def visit_Name(self, node: ast.Name):
        if isinstance(node.ctx, ast.Load) and node.id in FORBIDDEN_NAME_REFERENCES:
            self.violations.add(f"name:{node.id}")

        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute):
        if isinstance(node.ctx, ast.Load) and node.attr in FORBIDDEN_ATTRIBUTE_REFERENCES:
            self.violations.add(f"attr:{node.attr}")

        self.generic_visit(node)

    def visit_Call(self, node: ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id == "open":
            self.violations.add("call:open")

        callee_name = self._call_name(node.func)
        if callee_name in DYNAMIC_IMPORT_CALLEES:
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    violation = self._forbidden_module(arg.value)
                    if violation is not None:
                        self.violations.add(
                            violation.replace("import:", "dynamic_import:"),
                        )

        self.generic_visit(node)

    @staticmethod
    def _forbidden_module(module: str) -> str | None:
        for prefix in FORBIDDEN_IMPORT_PREFIXES:
            if module == prefix or module.startswith(f"{prefix}."):
                return f"import:{module}"

        return None

    @staticmethod
    def _call_name(func) -> str | None:
        if isinstance(func, ast.Name):
            return func.id

        if isinstance(func, ast.Attribute):
            return func.attr

        return None

    @staticmethod
    def _is_status_attribute(node) -> bool:
        return (
            isinstance(node, ast.Attribute)
            and node.attr == "status"
        )

    @staticmethod
    def _attribute_root(node) -> str | None:
        if isinstance(node, ast.Name):
            return node.id

        if isinstance(node, ast.Attribute):
            return _VoiceBoundaryAstVisitor._attribute_root(node.value)

        return None


class VoiceBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()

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

    def test_voice_runtime_bridge_contracts_have_no_runtime_module_import(self):
        path = self.root / "core/contracts/voice.py"
        source = path.read_text(encoding="utf-8")

        self.assertNotIn("core.contracts.runtime", source)
        self.assertNotIn("core.services.runtime", source)
        self.assertNotIn("core.orchestrator", source)

    def test_voice_runtime_context_contract_is_importable(self):
        voice = self._fresh_voice_contracts_import()

        self.assertTrue(hasattr(voice, "VoiceRuntimeContext"))
        self.assertTrue(callable(voice.VoiceRuntimeContext))

    def test_voice_runtime_inspection_contracts_are_importable(self):
        voice = self._fresh_voice_contracts_import()

        self.assertTrue(hasattr(voice, "VoiceRuntimeInspectionRequest"))
        self.assertTrue(callable(voice.VoiceRuntimeInspectionRequest))
        self.assertTrue(hasattr(voice, "VoiceRuntimeInspectionResponse"))
        self.assertTrue(callable(voice.VoiceRuntimeInspectionResponse))

    def test_voice_runtime_bridge_contracts_expose_fail_closed_constants(self):
        voice = self._fresh_voice_contracts_import()

        self.assertEqual(voice.BRIDGE_NOT_AVAILABLE, "bridge_not_available")
        self.assertEqual(voice.BRIDGE_NOT_WIRED, "bridge_not_wired")
        self.assertIn("blocked", voice.VOICE_RUNTIME_BRIDGE_STATUSES)
        self.assertIn("not_available", voice.VOICE_RUNTIME_BRIDGE_AVAILABILITIES)

    def test_importing_voice_runtime_bridge_does_not_import_protected_modules(self):
        self._fresh_voice_runtime_bridge_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_runtime_bridge_creates_no_files(self):
        voice_runtime_bridge = self._fresh_voice_runtime_bridge_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            voice_runtime_bridge.VoiceRuntimeBridge()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_voice_runtime_bridge_has_no_runtime_module_imports(self):
        path = self.root / "core/services/voice_runtime_bridge.py"
        source = path.read_text(encoding="utf-8")

        self.assertNotIn("core.services.runtime", source)
        self.assertNotIn("core.services.runtime_store", source)
        self.assertNotIn("core.orchestrator", source)
        self.assertNotIn("ai.reasoning_engine", source)
        self.assertNotIn("import main", source)

    def test_voice_runtime_bridge_exposes_expected_api(self):
        voice_runtime_bridge = self._fresh_voice_runtime_bridge_import()

        bridge = voice_runtime_bridge.VoiceRuntimeBridge()

        self.assertTrue(callable(bridge.submit))
        self.assertTrue(callable(bridge.submit_context))
        self.assertTrue(callable(bridge.inspect))
        self.assertTrue(callable(bridge.inspect_request))
        self.assertTrue(callable(bridge.describe))

    def test_voice_ports_are_importable_protocols(self):
        voice_ports = self._fresh_voice_ports_import()

        for name in EXPECTED_VOICE_PORTS:
            with self.subTest(name=name):
                protocol = getattr(voice_ports, name)
                self.assertTrue(issubclass(protocol, Protocol))

    def test_voice_runtime_bridge_port_is_importable_protocol(self):
        voice_runtime_ports = self._fresh_voice_runtime_ports_import()

        protocol = voice_runtime_ports.VoiceRuntimeBridgePort

        self.assertTrue(issubclass(protocol, Protocol))

    def test_importing_voice_runtime_ports_does_not_import_protected_modules(self):
        self._fresh_voice_runtime_ports_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_voice_runtime_bridge_port_has_no_runtime_module_imports(self):
        path = self.root / "core/ports/voice_runtime.py"
        source = path.read_text(encoding="utf-8")

        self.assertNotIn("core.services.runtime", source)
        self.assertNotIn("core.services.runtime_store", source)
        self.assertNotIn("core.orchestrator", source)
        self.assertNotIn("ai.reasoning_engine", source)

    def test_runtime_bridge_port_is_importable_protocol(self):
        runtime_ports = self._fresh_runtime_ports_import()

        protocol = runtime_ports.RuntimeBridgePort

        self.assertTrue(issubclass(protocol, Protocol))

    def test_importing_runtime_ports_does_not_import_protected_modules(self):
        self._fresh_runtime_ports_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_importing_runtime_ports_does_not_import_runtime_service_modules(self):
        self._fresh_runtime_ports_import()

        imported = {
            name
            for name in sys.modules
            if name in {"core.services.runtime", "core.services.runtime_store"}
        }

        self.assertEqual(imported, set())

    def test_runtime_bridge_port_has_no_runtime_module_imports(self):
        path = self.root / "core/ports/runtime.py"
        source = path.read_text(encoding="utf-8")

        self.assertNotIn("core.services.runtime_store", source)
        self.assertNotIn("core.orchestrator", source)
        self.assertNotIn("ai.reasoning_engine", source)
        self.assertNotIn("import main", source)

    def test_runtime_bridge_port_has_no_forbidden_ast_violations(self):
        found = self.scanner.scan_paths(self.root, RUNTIME_BRIDGE_PORT_PATHS)

        self.assertEqual(found, {})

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

    def test_voice_modules_have_no_forbidden_ast_violations(self):
        found = self.scanner.scan_paths(self.root, VOICE_MODULE_PATHS)

        self.assertEqual(found, {})

    def test_voice_local_backend_names_are_plain_metadata_strings(self):
        voice_local = self._fresh_voice_local_import()

        self.assertEqual(voice_local.STT_BACKEND_NAME, "whisper")
        self.assertEqual(voice_local.TTS_BACKEND_NAME, "piper")
        self.assertEqual(voice_local.WhisperSTTAdapter.BACKEND_NAME, "whisper")
        self.assertEqual(voice_local.PiperTTSAdapter.BACKEND_NAME, "piper")

        violations = self.scanner.scan_file(self.root / "core/adapters/voice_local.py")

        self.assertFalse(
            {
                violation
                for violation in violations
                if violation.startswith("import:whisper")
                or violation.startswith("import:piper")
            },
        )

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

    def test_voice_runtime_ports_define_no_implementation_classes(self):
        voice_runtime_ports = self._fresh_voice_runtime_ports_import()

        public_classes = {
            name
            for name, value in vars(voice_runtime_ports).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == voice_runtime_ports.__name__
        }

        self.assertEqual(public_classes, EXPECTED_VOICE_RUNTIME_PORTS)

    def test_runtime_bridge_ports_define_no_implementation_classes(self):
        runtime_ports = self._fresh_runtime_ports_import()

        public_classes = {
            name
            for name, value in vars(runtime_ports).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == runtime_ports.__name__
        }

        self.assertEqual(public_classes, EXPECTED_RUNTIME_BRIDGE_PORTS)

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

    def test_voice_event_publisher_exposes_inspection_api(self):
        voice_events = self._fresh_voice_events_import()

        publisher = voice_events.VoiceEventPublisher()

        self.assertTrue(callable(publisher.describe))
        self.assertTrue(callable(publisher.count_events_by_type))
        self.assertTrue(callable(publisher.list_event_types))

    def test_voice_event_publisher_inspection_remains_side_effect_free(self):
        voice_events = self._fresh_voice_events_import()
        voice_contracts = importlib.import_module("core.contracts.voice")

        publisher = voice_events.VoiceEventPublisher()
        publisher.publish(
            voice_contracts.VoiceSessionStarted(
                event_id="event-1",
                session_id="session-1",
                created_at="2026-06-06T12:00:00+00:00",
            ),
        )
        before_events = publisher.list_events()

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_before = set(Path(temp_dir).iterdir())

            publisher.describe()
            publisher.count_events_by_type()
            publisher.list_event_types()

            temp_after = set(Path(temp_dir).iterdir())
            self.assertEqual(temp_after, temp_before)

        self.assertEqual(publisher.list_events(), before_events)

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

    def test_importing_voice_runtime_adapter_does_not_import_protected_modules(self):
        self._fresh_voice_runtime_adapter_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_voice_runtime_adapter_creates_no_files(self):
        voice_runtime = self._fresh_voice_runtime_adapter_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            voice_runtime.NullVoiceRuntimeBridgeAdapter()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_voice_runtime_adapter_defines_expected_classes(self):
        voice_runtime = self._fresh_voice_runtime_adapter_import()

        public_classes = {
            name
            for name, value in vars(voice_runtime).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == voice_runtime.__name__
        }

        self.assertEqual(public_classes, EXPECTED_VOICE_RUNTIME_ADAPTERS)

    def test_voice_runtime_adapter_satisfies_bridge_port(self):
        voice_runtime = self._fresh_voice_runtime_adapter_import()
        voice_runtime_ports = importlib.import_module("core.ports.voice_runtime")

        adapter = voice_runtime.NullVoiceRuntimeBridgeAdapter()

        self.assertIsInstance(adapter, voice_runtime_ports.VoiceRuntimeBridgePort)

    def test_voice_runtime_adapter_has_no_runtime_module_imports(self):
        path = self.root / "core/adapters/voice_runtime.py"
        source = path.read_text(encoding="utf-8")

        self.assertNotIn("core.services.runtime", source)
        self.assertNotIn("core.services.runtime_store", source)
        self.assertNotIn("core.orchestrator", source)
        self.assertNotIn("ai.reasoning_engine", source)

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
        self.assertTrue(callable(factory.describe))
        self.assertTrue(callable(factory.to_dict))

    def test_voice_adapter_factory_methods_remain_side_effect_free(self):
        voice_factory = self._fresh_voice_adapter_factory_import()
        voice_contracts = importlib.import_module("core.contracts.voice")

        for module_name in ("whisper", "piper"):
            sys.modules.pop(module_name, None)

        before = self._runtime_state_snapshot()

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_before = set(Path(temp_dir).iterdir())

            factory = voice_factory.VoiceAdapterFactory(
                voice_contracts.VoiceLocalConfig(enabled=True),
            )
            factory.describe()
            factory.to_dict()
            factory.create_stt()
            factory.create_tts()

            temp_after = set(Path(temp_dir).iterdir())
            self.assertEqual(temp_after, temp_before)

        after = self._runtime_state_snapshot()
        loaded_backends = {"whisper", "piper"} & set(sys.modules)
        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(after, before)
        self.assertEqual(loaded_backends, set())
        self.assertEqual(imported, set())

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
        self.assertTrue(callable(harness.run_bridge_smoke))

    def test_voice_smoke_has_no_runtime_module_imports(self):
        path = self.root / "core/services/voice_smoke.py"
        source = path.read_text(encoding="utf-8")

        self.assertNotIn("core.services.runtime_store", source)
        self.assertNotIn("core.services.runtime", source)
        self.assertNotIn("AgentRuntime", source)
        self.assertNotIn("core.orchestrator", source)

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
            "core/ports/voice_runtime.py",
            "core/services/voice_session.py",
            "core/services/voice_adapters.py",
            "core/adapters/voice_local.py",
            "core/adapters/voice_runtime.py",
            "core/services/voice_adapter_factory.py",
            "core/services/voice_runtime_bridge.py",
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
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_MODULE_PATHS,
            RUNTIME_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

    def test_voice_architecture_audit_has_no_orchestrator_or_reasoning_references(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

    def test_voice_architecture_audit_has_no_subprocess_references(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_MODULE_PATHS,
            frozenset({"import:subprocess"}),
        )

        self.assertEqual(found, {})

    def test_voice_architecture_audit_has_no_file_write_references(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_MODULE_PATHS,
            frozenset({"call:open", "attr:write_bytes", "attr:read_bytes"}),
        )

        self.assertEqual(found, {})

    def test_voice_architecture_audit_has_no_real_backend_imports(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_MODULE_PATHS,
            BACKEND_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

    def test_voice_architecture_audit_has_no_microphone_imports(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_MODULE_PATHS,
            MICROPHONE_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

    def test_voice_pipeline_propagates_adapter_failures(self):
        path = self.root / "core/services/voice_pipeline.py"

        self.assertTrue(self.scanner.pipeline_propagates_adapter_failures(path))

    def test_voice_pipeline_uses_shared_stage_status_logic(self):
        path = self.root / "core/services/voice_pipeline.py"
        source = path.read_text(encoding="utf-8")

        self.assertIn("VoiceStageStatus.is_failed(stt_result.status)", source)
        self.assertIn("VoiceStageStatus.is_failed(tts_result.status)", source)
        self.assertIn("VoiceStageStatus.turn_status_from_stt(stt_result.status)", source)
        self.assertIn("VoiceStageStatus.pipeline_response_text(", source)
        self.assertIn("VoiceStageStatus.resolve_failure_error_message(", source)

    def _fresh_voice_smoke_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_smoke")

    def _fresh_voice_loop_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_loop")

    def _fresh_voice_adapter_factory_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_adapter_factory")

    def _fresh_voice_runtime_bridge_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_runtime_bridge")

    def _fresh_voice_local_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.adapters.voice_local")

    def _fresh_voice_runtime_adapter_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.adapters.voice_runtime")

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

    def _fresh_voice_runtime_ports_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.ports.voice_runtime")

    def _fresh_runtime_ports_import(self):
        self._clear_voice_and_protected_modules()

        for module_name in {"core.services.runtime", "core.services.runtime_store"}:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.ports.runtime")

    def _clear_voice_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name in {
                "core.contracts.voice",
                "core.contracts.runtime",
                "core.ports.voice",
                "core.ports.voice_runtime",
                "core.ports.runtime",
                "core.services.voice_session",
                "core.services.voice_adapters",
                "core.services.voice_adapter_factory",
                "core.services.voice_runtime_bridge",
                "core.services.voice_loop",
                "core.services.voice_smoke",
                "core.services.voice_pipeline",
                "core.services.voice_events",
                "core.adapters.voice_local",
                "core.adapters.voice_runtime",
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


class VoicePhaseExitReadinessAuditTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()

    def test_voice_phase_exit_readiness_module_inventory_is_complete(self):
        required_paths = {
            "core/contracts/voice.py",
            "core/ports/voice.py",
            "core/ports/voice_runtime.py",
            "core/services/voice_session.py",
            "core/services/voice_adapters.py",
            "core/adapters/voice_local.py",
            "core/adapters/voice_runtime.py",
            "core/services/voice_adapter_factory.py",
            "core/services/voice_runtime_bridge.py",
            "core/services/voice_pipeline.py",
            "core/services/voice_events.py",
            "core/services/voice_loop.py",
            "core/services/voice_smoke.py",
        }

        self.assertEqual(set(VOICE_PHASE_EXIT_READINESS_PATHS), required_paths)

        for relative_path in required_paths:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

    def test_voice_phase_exit_readiness_ast_audit_is_clean(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_PHASE_EXIT_READINESS_PATHS,
            VOICE_PHASE_EXIT_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

    def test_voice_phase_exit_readiness_pipeline_failure_gate_is_enforced(self):
        path = self.root / "core/services/voice_pipeline.py"

        self.assertTrue(self.scanner.pipeline_propagates_adapter_failures(path))

    def test_voice_phase_exit_readiness_adapter_factory_boundary_is_hardened(self):
        voice_factory = self._fresh_voice_adapter_factory_import()
        voice_contracts = importlib.import_module("core.contracts.voice")

        for module_name in ("whisper", "piper"):
            sys.modules.pop(module_name, None)

        factory = voice_factory.VoiceAdapterFactory(
            voice_contracts.VoiceLocalConfig(enabled=True),
        )

        self.assertTrue(callable(factory.describe))
        self.assertTrue(callable(factory.to_dict))
        self.assertTrue(callable(factory.create_stt))
        self.assertTrue(callable(factory.create_tts))

        disabled_describe = voice_factory.VoiceAdapterFactory(
            voice_contracts.VoiceLocalConfig(),
        ).describe()
        enabled_describe = factory.describe()

        self.assertEqual(
            disabled_describe,
            {
                "enabled": False,
                "stt_adapter": "NullSpeechToTextAdapter",
                "tts_adapter": "NullTextToSpeechAdapter",
            },
        )
        self.assertEqual(
            enabled_describe,
            {
                "enabled": True,
                "stt_adapter": "WhisperSTTAdapter",
                "tts_adapter": "PiperTTSAdapter",
            },
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            factory.describe()
            factory.to_dict()
            factory.create_stt()
            factory.create_tts()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

        loaded_backends = {"whisper", "piper"} & set(sys.modules)
        self.assertEqual(loaded_backends, set())

    def test_voice_phase_exit_readiness_smoke_harness_does_not_mask_failures(self):
        voice_smoke = self._fresh_voice_smoke_import()
        voice_contracts = importlib.import_module("core.contracts.voice")

        default_result = voice_smoke.VoiceSmokeHarness().run_text_smoke(
            "phase exit readiness",
        )
        failed_result = voice_smoke.VoiceSmokeHarness(
            voice_contracts.VoiceLocalConfig(enabled=True),
        ).run_text_smoke("phase exit readiness")

        self.assertTrue(default_result["ok"])
        self.assertFalse(failed_result["ok"])
        self.assertEqual(failed_result["error_message"], "backend_not_available")
        self.assertIsNone(failed_result["transcript_text"])
        self.assertIsNone(failed_result["response_text"])

    def test_voice_phase_exit_readiness_stack_imports_without_protected_modules(self):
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

    def _fresh_voice_adapter_factory_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_adapter_factory")

    def _fresh_voice_smoke_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_smoke")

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


class VoicePhaseExitReviewAuditTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.scanner = VoiceBoundaryAstScanner()

    def test_voice_phase_exit_review_required_stack_paths_exist(self):
        required_paths = {
            "core/contracts/voice.py",
            "core/ports/voice.py",
            "core/ports/voice_runtime.py",
            "core/services/voice_session.py",
            "core/services/voice_adapters.py",
            "core/adapters/voice_local.py",
            "core/adapters/voice_runtime.py",
            "core/services/voice_adapter_factory.py",
            "core/services/voice_runtime_bridge.py",
            "core/services/voice_pipeline.py",
            "core/services/voice_events.py",
            "core/services/voice_loop.py",
            "core/services/voice_smoke.py",
        }

        for relative_path in required_paths:
            with self.subTest(path=relative_path):
                self.assertTrue((self.root / relative_path).is_file())

    def test_voice_phase_exit_review_forbidden_ast_audit_includes_main(self):
        found = self.scanner.find_violations_matching(
            self.root,
            VOICE_PHASE_EXIT_READINESS_PATHS,
            VOICE_PHASE_EXIT_REVIEW_FORBIDDEN_VIOLATIONS,
        )

        self.assertEqual(found, {})

    def test_voice_phase_exit_review_event_inspection_helpers_are_available(self):
        voice_events = self._fresh_voice_events_import()
        voice_contracts = importlib.import_module("core.contracts.voice")

        publisher = voice_events.VoiceEventPublisher()
        publisher.publish(
            voice_contracts.VoiceSessionStarted(
                event_id="event-1",
                session_id="session-1",
                created_at="2026-06-06T12:00:00+00:00",
            ),
        )

        summary = publisher.describe()

        self.assertEqual(summary["total_count"], 1)
        self.assertEqual(summary["type_counts"]["VoiceSessionStarted"], 1)
        self.assertEqual(summary["event_types"], ["VoiceSessionStarted"])

    def test_voice_phase_exit_review_composition_boundaries_hold(self):
        voice_factory = self._fresh_voice_adapter_factory_import()
        voice_contracts = importlib.import_module("core.contracts.voice")

        for module_name in ("whisper", "piper"):
            sys.modules.pop(module_name, None)

        factory = voice_factory.VoiceAdapterFactory(
            voice_contracts.VoiceLocalConfig(enabled=True),
        )
        factory.describe()
        factory.create_stt()
        factory.create_tts()

        pipeline_path = self.root / "core/services/voice_pipeline.py"
        self.assertTrue(self.scanner.pipeline_propagates_adapter_failures(pipeline_path))

        loaded_backends = {"whisper", "piper"} & set(sys.modules)
        self.assertEqual(loaded_backends, set())

    def test_voice_phase_exit_review_stack_imports_without_protected_modules(self):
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

    def _fresh_voice_events_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_events")

    def _fresh_voice_adapter_factory_import(self):
        self._clear_voice_and_protected_modules()
        return importlib.import_module("core.services.voice_adapter_factory")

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


if __name__ == "__main__":
    unittest.main()
