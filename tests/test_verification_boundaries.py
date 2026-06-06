import importlib
import sys
import tempfile
import unittest
from pathlib import Path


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

FORBIDDEN_SERVICE_REFERENCES = {
    "RuntimeStore",
    "ToolInvoker",
    "ExecutionBoundary",
    "ToolResultArtifactRegistrar",
    "core.services.runtime",
    "core.services.runtime_store",
    "core.services.tool_invoker",
    "core.services.execution_boundary",
    "core.services.tool_result_artifacts",
}

FORBIDDEN_VERIFICATION_REFERENCES = FORBIDDEN_SERVICE_REFERENCES | {
    "CompletionGate",
    "core.services.completion_gate",
}

FORBIDDEN_ARTIFACT_SERVICE_REFERENCES = {
    "VerificationService",
    "CompletionGate",
    "ToolInvoker",
    "ExecutionBoundary",
    "ToolResultArtifactRegistrar",
    "core.services.verification",
    "core.services.completion_gate",
    "core.services.tool_invoker",
    "core.services.execution_boundary",
    "core.services.tool_result_artifacts",
}

FORBIDDEN_VERIFICATION_REPORT_REFERENCES = {
    "VerificationService",
    "CompletionGate",
    "ToolInvoker",
    "ExecutionBoundary",
    "ToolResultArtifactRegistrar",
    "RuntimeStore",
    "create_artifact(",
    "list_artifacts(",
    "core.services.verification",
    "core.services.completion_gate",
    "core.services.tool_invoker",
    "core.services.execution_boundary",
    "core.services.tool_result_artifacts",
    "core.services.runtime_store",
}

FORBIDDEN_EVIDENCE_VALIDATOR_REFERENCES = {
    "VerificationService",
    "CompletionGate",
    "ToolInvoker",
    "ExecutionBoundary",
    "ToolResultArtifactRegistrar",
    "RuntimeStore",
    "create_artifact(",
    "list_artifacts(",
    "core.services.verification",
    "core.services.completion_gate",
    "core.services.tool_invoker",
    "core.services.execution_boundary",
    "core.services.tool_result_artifacts",
    "core.services.runtime_store",
}

FORBIDDEN_VERIFICATION_ARTIFACT_PIPELINE_REFERENCES = {
    "CompletionGate",
    "ToolInvoker",
    "ExecutionBoundary",
    "ToolResultArtifactRegistrar",
    "RuntimeStore",
    "create_artifact(",
    "create_verification(",
    "transition_",
    "core.services.completion_gate",
    "core.services.tool_invoker",
    "core.services.execution_boundary",
    "core.services.tool_result_artifacts",
    "core.services.runtime",
    "core.services.runtime_store",
}

FORBIDDEN_COMPLETION_PIPELINE_REFERENCES = {
    "RuntimeStore",
    "ToolInvoker",
    "ExecutionBoundary",
    "ToolResultArtifactRegistrar",
    "create_artifact(",
    "create_verification(",
    "transition_",
    "core.services.tool_invoker",
    "core.services.execution_boundary",
    "core.services.tool_result_artifacts",
    "core.services.runtime",
    "core.services.runtime_store",
}


class VerificationBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_importing_verification_service_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_verification_import()

        after = self._runtime_state_snapshot()
        self.assertEqual(after, before)

    def test_importing_verification_service_does_not_import_protected_modules(self):
        self._fresh_verification_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_verification_service_creates_no_files(self):
        verification = self._fresh_verification_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            verification.VerificationService()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_verification_service_has_no_runtime_artifact_or_tool_integration(self):
        source = (self.root / "core" / "services" / "verification.py").read_text(
            encoding="utf-8",
        )

        found = {
            reference
            for reference in FORBIDDEN_VERIFICATION_REFERENCES
            if reference in source
        }

        self.assertEqual(found, set())

    def test_importing_completion_gate_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_completion_gate_import()

        after = self._runtime_state_snapshot()
        self.assertEqual(after, before)

    def test_importing_completion_gate_does_not_import_protected_modules(self):
        self._fresh_completion_gate_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_completion_gate_creates_no_files(self):
        completion_gate = self._fresh_completion_gate_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            completion_gate.CompletionGate()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_completion_gate_has_no_runtime_artifact_or_tool_integration(self):
        source = (self.root / "core" / "services" / "completion_gate.py").read_text(
            encoding="utf-8",
        )

        found = {
            reference
            for reference in FORBIDDEN_SERVICE_REFERENCES
            if reference in source
        }

        self.assertEqual(found, set())

    def test_importing_artifact_service_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_artifact_service_import()

        after = self._runtime_state_snapshot()
        self.assertEqual(after, before)

    def test_importing_artifact_service_does_not_import_protected_modules(self):
        self._fresh_artifact_service_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_artifact_service_creates_no_files(self):
        artifact_service = self._fresh_artifact_service_import()
        runtime_store = importlib.import_module("core.services.runtime_store")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            before = set(Path(temp_dir).iterdir())

            artifact_service.ArtifactService(runtime_store.RuntimeStore(path))

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_artifact_service_has_no_verifier_tool_or_completion_integration(self):
        source = (self.root / "core" / "services" / "artifact_service.py").read_text(
            encoding="utf-8",
        )

        found = {
            reference
            for reference in FORBIDDEN_ARTIFACT_SERVICE_REFERENCES
            if reference in source
        }

        self.assertEqual(found, set())

    def test_importing_verification_report_service_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_verification_report_import()

        after = self._runtime_state_snapshot()
        self.assertEqual(after, before)

    def test_importing_verification_report_service_does_not_import_protected_modules(self):
        self._fresh_verification_report_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_verification_report_service_creates_no_files(self):
        verification_report = self._fresh_verification_report_import()
        artifact_service = importlib.import_module("core.services.artifact_service")
        runtime_store = importlib.import_module("core.services.runtime_store")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            before = set(Path(temp_dir).iterdir())

            verification_report.VerificationReportService(
                artifact_service.ArtifactService(runtime_store.RuntimeStore(path)),
            )

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_verification_report_has_no_writing_or_execution_integration(self):
        source = "\n".join(
            line
            for line in (
                self.root / "core" / "services" / "verification_report.py"
            ).read_text(encoding="utf-8").splitlines()
            if not line.strip().startswith("#")
        )

        found = {
            reference
            for reference in FORBIDDEN_VERIFICATION_REPORT_REFERENCES
            if reference in source
        }

        self.assertEqual(found, set())

    def test_importing_evidence_validator_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_evidence_validator_import()

        after = self._runtime_state_snapshot()
        self.assertEqual(after, before)

    def test_importing_evidence_validator_does_not_import_protected_modules(self):
        self._fresh_evidence_validator_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_evidence_validator_creates_no_files(self):
        evidence_validator = self._fresh_evidence_validator_import()
        artifact_service = importlib.import_module("core.services.artifact_service")
        runtime_store = importlib.import_module("core.services.runtime_store")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            before = set(Path(temp_dir).iterdir())

            evidence_validator.EvidenceValidator(
                artifact_service.ArtifactService(runtime_store.RuntimeStore(path)),
            )

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_evidence_validator_has_no_writing_or_execution_integration(self):
        source = "\n".join(
            line
            for line in (
                self.root / "core" / "services" / "evidence_validator.py"
            ).read_text(encoding="utf-8").splitlines()
            if not line.strip().startswith("#")
        )

        found = {
            reference
            for reference in FORBIDDEN_EVIDENCE_VALIDATOR_REFERENCES
            if reference in source
        }

        self.assertEqual(found, set())

    def test_importing_verification_artifact_pipeline_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_verification_artifact_pipeline_import()

        after = self._runtime_state_snapshot()
        self.assertEqual(after, before)

    def test_importing_verification_artifact_pipeline_does_not_import_protected_modules(
        self,
    ):
        self._fresh_verification_artifact_pipeline_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_verification_artifact_pipeline_creates_no_files(self):
        verification_artifact_pipeline = (
            self._fresh_verification_artifact_pipeline_import()
        )
        verification = importlib.import_module("core.services.verification")
        evidence_validator = importlib.import_module("core.services.evidence_validator")
        artifact_service = importlib.import_module("core.services.artifact_service")
        verification_report = importlib.import_module(
            "core.services.verification_report",
        )
        runtime_store = importlib.import_module("core.services.runtime_store")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            artifact = artifact_service.ArtifactService(
                runtime_store.RuntimeStore(path),
            )
            before = set(Path(temp_dir).iterdir())

            verification_artifact_pipeline.VerificationArtifactPipeline(
                verification.VerificationService(),
                evidence_validator.EvidenceValidator(artifact),
                artifact,
                verification_report.VerificationReportService(artifact),
            )

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_verification_artifact_pipeline_has_no_writing_or_execution_integration(
        self,
    ):
        source = "\n".join(
            line
            for line in (
                self.root
                / "core"
                / "services"
                / "verification_artifact_pipeline.py"
            ).read_text(encoding="utf-8").splitlines()
            if not line.strip().startswith("#")
        )

        found = {
            reference
            for reference in FORBIDDEN_VERIFICATION_ARTIFACT_PIPELINE_REFERENCES
            if reference in source
        }

        self.assertEqual(found, set())

    def test_importing_completion_pipeline_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_completion_pipeline_import()

        after = self._runtime_state_snapshot()
        self.assertEqual(after, before)

    def test_importing_completion_pipeline_does_not_import_protected_modules(self):
        self._fresh_completion_pipeline_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_completion_pipeline_creates_no_files(self):
        completion_pipeline = self._fresh_completion_pipeline_import()
        verification = importlib.import_module("core.services.verification")
        evidence_validator = importlib.import_module("core.services.evidence_validator")
        artifact_service = importlib.import_module("core.services.artifact_service")
        verification_report = importlib.import_module(
            "core.services.verification_report",
        )
        verification_artifact_pipeline = importlib.import_module(
            "core.services.verification_artifact_pipeline",
        )
        completion_gate = importlib.import_module("core.services.completion_gate")
        runtime_store = importlib.import_module("core.services.runtime_store")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            artifact = artifact_service.ArtifactService(
                runtime_store.RuntimeStore(path),
            )
            verification_pipeline = (
                verification_artifact_pipeline.VerificationArtifactPipeline(
                    verification.VerificationService(),
                    evidence_validator.EvidenceValidator(artifact),
                    artifact,
                    verification_report.VerificationReportService(artifact),
                )
            )
            before = set(Path(temp_dir).iterdir())

            completion_pipeline.CompletionPipeline(
                verification_pipeline,
                completion_gate.CompletionGate(),
            )

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_completion_pipeline_has_no_writing_or_execution_integration(self):
        source = "\n".join(
            line
            for line in (
                self.root / "core" / "services" / "completion_pipeline.py"
            ).read_text(encoding="utf-8").splitlines()
            if not line.strip().startswith("#")
        )

        found = {
            reference
            for reference in FORBIDDEN_COMPLETION_PIPELINE_REFERENCES
            if reference in source
        }

        self.assertEqual(found, set())

    def test_verification_phase_stack_imports_remain_protected_module_safe(self):
        self._clear_services_and_protected_modules()

        for module_name in [
            "core.services.verification",
            "core.services.completion_gate",
            "core.services.artifact_service",
            "core.services.verification_report",
            "core.services.evidence_validator",
            "core.services.verification_artifact_pipeline",
            "core.services.completion_pipeline",
        ]:
            importlib.import_module(module_name)

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def _fresh_verification_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.verification")

    def _fresh_completion_gate_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.completion_gate")

    def _fresh_artifact_service_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.artifact_service")

    def _fresh_verification_report_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.verification_report")

    def _fresh_evidence_validator_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.evidence_validator")

    def _fresh_verification_artifact_pipeline_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.verification_artifact_pipeline")

    def _fresh_completion_pipeline_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.completion_pipeline")

    def _clear_services_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name == "core.services" or module_name.startswith(
                "core.services."
            ):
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
            "data/packets/*",
            "*.log",
        ]
        found = set()

        for pattern in patterns:
            for path in self.root.glob(pattern):
                if path.is_file():
                    found.add(path.relative_to(self.root).as_posix())

        return found


if __name__ == "__main__":
    unittest.main()
