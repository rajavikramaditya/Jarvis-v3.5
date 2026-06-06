import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import VerificationResult
from core.services.artifact_service import ArtifactService
from core.services.completion_gate import CompletionGate
from core.services.completion_pipeline import CompletionPipeline
from core.services.evidence_validator import EvidenceValidator
from core.services.runtime_store import RuntimeStore
from core.services.verification import VerificationService
from core.services.verification_artifact_pipeline import VerificationArtifactPipeline
from core.services.verification_report import VerificationReportService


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

REQUIRED_SERVICES = {
    "core.services.verification": "VerificationService",
    "core.services.completion_gate": "CompletionGate",
    "core.services.artifact_service": "ArtifactService",
    "core.services.verification_report": "VerificationReportService",
    "core.services.evidence_validator": "EvidenceValidator",
    "core.services.verification_artifact_pipeline": "VerificationArtifactPipeline",
    "core.services.completion_pipeline": "CompletionPipeline",
}

COMPOSED_SERVICE_PATHS = [
    "core/services/verification.py",
    "core/services/completion_gate.py",
    "core/services/artifact_service.py",
    "core/services/verification_report.py",
    "core/services/evidence_validator.py",
    "core/services/verification_artifact_pipeline.py",
    "core/services/completion_pipeline.py",
]

FORBIDDEN_COMPOSED_REFERENCES = {
    "core.orchestrator",
    "core.executor",
    "core.verifier",
    "ai.reasoning_engine",
    "ReasoningEngine",
    "ToolInvoker",
    "ExecutionBoundary",
    "provider.invoke",
    ".invoke(",
    "subprocess",
    "shell",
    "transition_run",
    "transition_task",
    "transition_action",
    "transition_plan",
}

FORBIDDEN_BYTE_STORAGE_REFERENCES = {
    "write_bytes",
    "read_bytes",
    "open(",
    "blob",
    "Blob",
}


class VerificationPhaseExitTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_required_services_exist_and_import(self):
        for module_name, class_name in REQUIRED_SERVICES.items():
            module = importlib.import_module(module_name)

            self.assertTrue(hasattr(module, class_name), module_name)

    def test_importing_required_stack_does_not_import_protected_modules(self):
        self._clear_services_and_protected_modules()

        for module_name in REQUIRED_SERVICES:
            importlib.import_module(module_name)

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_completion_composition_path_allows_passing_verification(self):
        with self._workspace() as context:
            result = self._result(overall_status="passed")

            output = context["completion_pipeline"].evaluate(result)

            self.assertTrue(output["allowed"])
            self.assertEqual(output["verification"]["verification_id"], "verification-1")
            self.assertTrue(output["verification"]["valid"])
            self.assertEqual(output["completion"]["reason"], "verification_passed")

    def test_completion_composition_path_blocks_failed_verification(self):
        with self._workspace() as context:
            result = self._result(overall_status="failed")

            output = context["completion_pipeline"].evaluate(result)

            self.assertFalse(output["allowed"])
            self.assertTrue(output["verification"]["valid"])
            self.assertEqual(output["completion"]["reason"], "verification_failed")

    def test_completion_composition_preserves_validation_output(self):
        with self._workspace() as context:
            result = self._result(
                overall_status="passed",
                artifact_ids=["missing-artifact"],
            )

            output = context["completion_pipeline"].evaluate(result)

            self.assertFalse(output["allowed"])
            self.assertFalse(output["verification"]["valid"])
            self.assertEqual(
                output["verification"]["validation"]["missing_artifact_ids"],
                ["missing-artifact"],
            )
            self.assertIn(
                "missing_artifacts",
                output["verification"]["validation"]["issues"],
            )

    def test_composed_stack_does_not_write_runtime_store_without_artifacts(self):
        with self._workspace() as context:
            context["completion_pipeline"].evaluate(self._result(overall_status="passed"))

            self.assertFalse(context["path"].exists())

    def test_composed_stack_does_not_mutate_verification_result(self):
        with self._workspace() as context:
            result = self._result(
                overall_status="passed",
                artifact_ids=["missing-artifact"],
            )
            before = result.to_dict()

            context["completion_pipeline"].evaluate(result)

            self.assertEqual(result.to_dict(), before)

    def test_composed_services_have_no_execution_or_status_mutation_references(self):
        found = {}

        for relative_path in COMPOSED_SERVICE_PATHS:
            source = self._source_without_comments(relative_path)
            matches = {
                reference
                for reference in FORBIDDEN_COMPOSED_REFERENCES
                if reference in source
            }
            if matches:
                found[relative_path] = matches

        self.assertEqual(found, {})

    def test_composed_services_have_no_artifact_byte_storage_references(self):
        found = {}

        for relative_path in COMPOSED_SERVICE_PATHS:
            source = self._source_without_comments(relative_path)
            matches = {
                reference
                for reference in FORBIDDEN_BYTE_STORAGE_REFERENCES
                if reference in source
            }
            if matches:
                found[relative_path] = matches

        self.assertEqual(found, {})

    def _workspace(self):
        return _VerificationPhaseWorkspace()

    def _result(
        self,
        overall_status="passed",
        artifact_ids=None,
    ):
        return VerificationResult(
            verification_id="verification-1",
            subject_kind="task",
            subject_id="task-1",
            overall_status=overall_status,
            checks=[{"name": "unit", "status": overall_status, "required": True}],
            evidence_ids=[],
            artifact_ids=artifact_ids if artifact_ids is not None else [],
            source_ids=[],
        )

    def _clear_services_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name == "core.services" or module_name.startswith(
                "core.services."
            ):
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


class _VerificationPhaseWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "runtime_store.json"
        self.store = RuntimeStore(self.path)
        self.verification_service = VerificationService()
        self.artifact_service = ArtifactService(self.store)
        self.evidence_validator = EvidenceValidator(self.artifact_service)
        self.report_service = VerificationReportService(self.artifact_service)
        self.verification_pipeline = VerificationArtifactPipeline(
            self.verification_service,
            self.evidence_validator,
            self.artifact_service,
            self.report_service,
        )
        self.completion_pipeline = CompletionPipeline(
            self.verification_pipeline,
            CompletionGate(),
        )
        return {
            "path": self.path,
            "completion_pipeline": self.completion_pipeline,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
