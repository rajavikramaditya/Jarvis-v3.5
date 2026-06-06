import copy
import json
import tempfile
import unittest
from pathlib import Path

from core.contracts.artifacts import ArtifactRecord
from core.contracts.runtime import VerificationResult
from core.services.artifact_service import ArtifactService
from core.services.evidence_validator import EvidenceValidator
from core.services.runtime_store import RuntimeStore
from core.services.verification import VerificationService
from core.services.verification_artifact_pipeline import VerificationArtifactPipeline
from core.services.verification_report import VerificationReportService


class VerificationArtifactPipelineTests(unittest.TestCase):
    def test_valid_verification_pipeline_works(self):
        with self._workspace() as context:
            context["artifact_service"].create_artifact(self._artifact("artifact-1"))
            result = self._result(artifact_ids=["artifact-1"])

            output = context["pipeline"].build(result)

            self.assertEqual(output["verification_id"], "verification-1")
            self.assertTrue(output["valid"])
            self.assertEqual(output["validation"]["missing_artifact_ids"], [])
            self.assertEqual(
                output["manifest"]["artifact_references"],
                [{"artifact_id": "artifact-1", "exists": True}],
            )

    def test_missing_artifacts_reflected_in_validation(self):
        with self._workspace() as context:
            result = self._result(artifact_ids=["missing-artifact"])

            output = context["pipeline"].build(result)

            self.assertFalse(output["valid"])
            self.assertEqual(
                output["validation"]["missing_artifact_ids"],
                ["missing-artifact"],
            )
            self.assertIn("missing_artifacts", output["validation"]["issues"])
            self.assertEqual(
                output["manifest"]["artifact_references"],
                [{"artifact_id": "missing-artifact", "exists": False}],
            )

    def test_manifest_preserved(self):
        with self._workspace() as context:
            fixed_manifest = {
                "verification_id": "verification-1",
                "overall_status": "passed",
                "artifact_ids": [],
                "created_at": "fixed-time",
            }
            report_service = _StaticReportService(
                context["artifact_service"],
                fixed_manifest,
            )
            pipeline = VerificationArtifactPipeline(
                context["verification_service"],
                context["evidence_validator"],
                context["artifact_service"],
                report_service,
            )

            output = pipeline.build(self._result(artifact_ids=[]))

            self.assertEqual(output["manifest"], fixed_manifest)

    def test_output_is_deterministic_for_deterministic_dependencies(self):
        with self._workspace() as context:
            validation = {
                "valid": True,
                "artifact_count": 0,
                "missing_artifact_ids": [],
                "issues": [],
            }
            manifest = {
                "verification_id": "verification-1",
                "overall_status": "passed",
                "created_at": "fixed-time",
            }
            pipeline = VerificationArtifactPipeline(
                context["verification_service"],
                _StaticEvidenceValidator(context["artifact_service"], validation),
                context["artifact_service"],
                _StaticReportService(context["artifact_service"], manifest),
            )
            result = self._result(artifact_ids=[])

            first = pipeline.build(result)
            second = pipeline.build(result)

            self.assertEqual(first, second)
            self.assertEqual(json.loads(json.dumps(first, sort_keys=True)), first)

    def test_build_does_not_write_runtime_store(self):
        with self._workspace() as context:
            context["pipeline"].build(
                self._result(
                    evidence_ids=[],
                    artifact_ids=[],
                    source_ids=[],
                ),
            )

            self.assertFalse(context["path"].exists())

    def test_pipeline_does_not_execute_verification_or_artifact_mutations(self):
        with self._workspace() as context:
            verification_service = _RecordingVerificationService()
            artifact_service = _RecordingArtifactService(RuntimeStore(context["path"]))
            pipeline = VerificationArtifactPipeline(
                verification_service,
                EvidenceValidator(artifact_service),
                artifact_service,
                VerificationReportService(artifact_service),
            )

            pipeline.build(self._result(artifact_ids=[]))

            self.assertEqual(verification_service.calls, [])
            self.assertEqual(artifact_service.calls, [])

    def test_rejects_invalid_dependencies(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                VerificationArtifactPipeline(
                    object(),
                    context["evidence_validator"],
                    context["artifact_service"],
                    context["report_service"],
                )
            self.assertEqual(
                str(error.exception),
                "verification_service_must_be_verification_service",
            )

            with self.assertRaises(ValueError) as error:
                VerificationArtifactPipeline(
                    context["verification_service"],
                    object(),
                    context["artifact_service"],
                    context["report_service"],
                )
            self.assertEqual(
                str(error.exception),
                "evidence_validator_must_be_evidence_validator",
            )

            with self.assertRaises(ValueError) as error:
                VerificationArtifactPipeline(
                    context["verification_service"],
                    context["evidence_validator"],
                    object(),
                    context["report_service"],
                )
            self.assertEqual(
                str(error.exception),
                "artifact_service_must_be_artifact_service",
            )

            with self.assertRaises(ValueError) as error:
                VerificationArtifactPipeline(
                    context["verification_service"],
                    context["evidence_validator"],
                    context["artifact_service"],
                    object(),
                )
            self.assertEqual(
                str(error.exception),
                "report_service_must_be_verification_report_service",
            )

    def test_rejects_invalid_result(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["pipeline"].build(object())

            self.assertEqual(str(error.exception), "result_must_be_verification_result")

    def _workspace(self):
        return _VerificationArtifactPipelineWorkspace()

    def _result(
        self,
        evidence_ids=None,
        artifact_ids=None,
        source_ids=None,
    ):
        return VerificationResult(
            verification_id="verification-1",
            subject_kind="task",
            subject_id="task-1",
            overall_status="passed",
            checks=[{"name": "unit", "status": "passed", "required": True}],
            evidence_ids=evidence_ids if evidence_ids is not None else ["evidence-1"],
            artifact_ids=artifact_ids if artifact_ids is not None else ["artifact-1"],
            source_ids=source_ids if source_ids is not None else ["source-1"],
        )

    def _artifact(self, artifact_id):
        return ArtifactRecord(
            artifact_id=artifact_id,
            kind="report",
            uri=f"artifact://verification/{artifact_id}",
            mime_type="application/json",
            sha256="0" * 64,
            bytes=0,
            producer_kind="verification",
            producer_id="verification-1",
            metadata={"source": "test"},
            retention_class="runtime",
        )


class _VerificationArtifactPipelineWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "runtime_store.json"
        self.store = RuntimeStore(self.path)
        self.verification_service = VerificationService()
        self.artifact_service = ArtifactService(self.store)
        self.evidence_validator = EvidenceValidator(self.artifact_service)
        self.report_service = VerificationReportService(self.artifact_service)
        self.pipeline = VerificationArtifactPipeline(
            self.verification_service,
            self.evidence_validator,
            self.artifact_service,
            self.report_service,
        )
        return {
            "path": self.path,
            "verification_service": self.verification_service,
            "artifact_service": self.artifact_service,
            "evidence_validator": self.evidence_validator,
            "report_service": self.report_service,
            "pipeline": self.pipeline,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class _StaticEvidenceValidator(EvidenceValidator):
    def __init__(self, artifact_service, validation):
        super().__init__(artifact_service)
        self.validation = validation

    def validate(self, result):
        return copy.deepcopy(self.validation)


class _StaticReportService(VerificationReportService):
    def __init__(self, artifact_service, manifest):
        super().__init__(artifact_service)
        self.manifest = manifest

    def build_manifest(self, result):
        return copy.deepcopy(self.manifest)


class _RecordingVerificationService(VerificationService):
    def __init__(self):
        self.calls = []

    def create_result(self, subject_kind, subject_id, checks, evidence=None):
        self.calls.append(("create_result", subject_kind, subject_id))
        return super().create_result(subject_kind, subject_id, checks, evidence)

    def summarize(self, result):
        self.calls.append(("summarize", result.verification_id))
        return super().summarize(result)


class _RecordingArtifactService(ArtifactService):
    def __init__(self, runtime_store):
        super().__init__(runtime_store)
        self.calls = []

    def create_artifact(self, artifact):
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
