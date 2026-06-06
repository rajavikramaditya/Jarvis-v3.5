import copy
import json
import tempfile
import unittest
from pathlib import Path

from core.contracts.artifacts import ArtifactRecord
from core.contracts.runtime import VerificationResult
from core.services.artifact_service import ArtifactService
from core.services.completion_gate import CompletionGate
from core.services.completion_pipeline import CompletionPipeline
from core.services.evidence_validator import EvidenceValidator
from core.services.runtime_store import RuntimeStore
from core.services.verification import VerificationService
from core.services.verification_artifact_pipeline import VerificationArtifactPipeline
from core.services.verification_report import VerificationReportService


class CompletionPipelineTests(unittest.TestCase):
    def test_passing_verification_allows_completion(self):
        with self._workspace() as context:
            result = self._result(overall_status="passed")

            output = context["pipeline"].evaluate(result)

            self.assertTrue(output["allowed"])
            self.assertTrue(output["verification"]["valid"])
            self.assertTrue(output["completion"]["allowed"])
            self.assertEqual(output["completion"]["reason"], "verification_passed")

    def test_failed_verification_blocks_completion(self):
        with self._workspace() as context:
            result = self._result(overall_status="failed")

            output = context["pipeline"].evaluate(result)

            self.assertFalse(output["allowed"])
            self.assertEqual(output["completion"]["reason"], "verification_failed")

    def test_inconclusive_verification_blocks_completion(self):
        with self._workspace() as context:
            result = self._result(overall_status="skipped")

            output = context["pipeline"].evaluate(result)

            self.assertFalse(output["allowed"])
            self.assertEqual(
                output["completion"]["reason"],
                "verification_inconclusive",
            )

    def test_validation_output_preserved(self):
        with self._workspace() as context:
            result = self._result(
                overall_status="passed",
                artifact_ids=["missing-artifact"],
            )

            output = context["pipeline"].evaluate(result)

            self.assertFalse(output["allowed"])
            self.assertEqual(
                output["verification"]["validation"]["missing_artifact_ids"],
                ["missing-artifact"],
            )
            self.assertIn(
                "missing_artifacts",
                output["verification"]["validation"]["issues"],
            )

    def test_deterministic_output_for_deterministic_dependencies(self):
        with self._workspace() as context:
            verification = {
                "verification_id": "verification-1",
                "valid": True,
                "manifest": {"created_at": "fixed-time"},
                "validation": {"valid": True, "issues": []},
            }
            pipeline = CompletionPipeline(
                _StaticVerificationArtifactPipeline(
                    context["verification_service"],
                    context["evidence_validator"],
                    context["artifact_service"],
                    context["report_service"],
                    verification,
                ),
                context["completion_gate"],
            )
            result = self._result(overall_status="passed")

            first = pipeline.evaluate(result)
            second = pipeline.evaluate(result)

            self.assertEqual(first, second)
            self.assertEqual(json.loads(json.dumps(first, sort_keys=True)), first)

    def test_evaluate_does_not_write_runtime_store(self):
        with self._workspace() as context:
            context["pipeline"].evaluate(
                self._result(
                    evidence_ids=[],
                    artifact_ids=[],
                    source_ids=[],
                ),
            )

            self.assertFalse(context["path"].exists())

    def test_evaluate_does_not_create_artifacts_or_mutate_status(self):
        with self._workspace() as context:
            artifact_service = _RecordingArtifactService(RuntimeStore(context["path"]))
            pipeline = CompletionPipeline(
                VerificationArtifactPipeline(
                    context["verification_service"],
                    EvidenceValidator(artifact_service),
                    artifact_service,
                    VerificationReportService(artifact_service),
                ),
                context["completion_gate"],
            )
            result = self._result(overall_status="passed", artifact_ids=[])

            output = pipeline.evaluate(result)

            self.assertTrue(output["allowed"])
            self.assertEqual(result.overall_status, "passed")
            self.assertEqual(artifact_service.calls, [])

    def test_rejects_invalid_dependencies(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                CompletionPipeline(object(), context["completion_gate"])
            self.assertEqual(
                str(error.exception),
                "verification_pipeline_must_be_verification_artifact_pipeline",
            )

            with self.assertRaises(ValueError) as error:
                CompletionPipeline(context["verification_pipeline"], object())
            self.assertEqual(
                str(error.exception),
                "completion_gate_must_be_completion_gate",
            )

    def test_rejects_invalid_result(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["pipeline"].evaluate(object())

            self.assertEqual(str(error.exception), "result_must_be_verification_result")

    def _workspace(self):
        return _CompletionPipelineWorkspace()

    def _result(
        self,
        overall_status="passed",
        evidence_ids=None,
        artifact_ids=None,
        source_ids=None,
    ):
        return VerificationResult(
            verification_id="verification-1",
            subject_kind="task",
            subject_id="task-1",
            overall_status=overall_status,
            checks=[{"name": "unit", "status": overall_status, "required": True}],
            evidence_ids=evidence_ids if evidence_ids is not None else [],
            artifact_ids=artifact_ids if artifact_ids is not None else [],
            source_ids=source_ids if source_ids is not None else [],
        )


class _CompletionPipelineWorkspace:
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
        self.completion_gate = CompletionGate()
        self.pipeline = CompletionPipeline(
            self.verification_pipeline,
            self.completion_gate,
        )
        return {
            "path": self.path,
            "verification_service": self.verification_service,
            "artifact_service": self.artifact_service,
            "evidence_validator": self.evidence_validator,
            "report_service": self.report_service,
            "verification_pipeline": self.verification_pipeline,
            "completion_gate": self.completion_gate,
            "pipeline": self.pipeline,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class _StaticVerificationArtifactPipeline(VerificationArtifactPipeline):
    def __init__(
        self,
        verification_service,
        evidence_validator,
        artifact_service,
        report_service,
        output,
    ):
        super().__init__(
            verification_service,
            evidence_validator,
            artifact_service,
            report_service,
        )
        self.output = output

    def build(self, result):
        return copy.deepcopy(self.output)


class _RecordingArtifactService(ArtifactService):
    def __init__(self, runtime_store):
        super().__init__(runtime_store)
        self.calls = []

    def create_artifact(self, artifact: ArtifactRecord):
        self.calls.append(("create_artifact", artifact.artifact_id))
        return super().create_artifact(artifact)

    def get_artifact(self, artifact_id):
        self.calls.append(("get_artifact", artifact_id))
        return super().get_artifact(artifact_id)

    def list_artifacts(self, subject_kind=None, subject_id=None):
        self.calls.append(("list_artifacts", subject_kind, subject_id))
        return super().list_artifacts(subject_kind, subject_id)


if __name__ == "__main__":
    unittest.main()
