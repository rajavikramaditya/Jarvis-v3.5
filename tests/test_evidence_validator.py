import tempfile
import unittest
from pathlib import Path

from core.contracts.artifacts import ArtifactRecord
from core.contracts.runtime import VerificationResult
from core.services.artifact_service import ArtifactService
from core.services.evidence_validator import EvidenceValidator
from core.services.runtime_store import RuntimeStore


class EvidenceValidatorTests(unittest.TestCase):
    def test_valid_evidence_passes(self):
        with self._workspace() as context:
            context["artifact_service"].create_artifact(self._artifact("artifact-1"))

            result = self._result(artifact_ids=["artifact-1"])
            validation = context["validator"].validate(result)

            self.assertEqual(
                validation,
                {
                    "valid": True,
                    "artifact_count": 1,
                    "missing_artifact_ids": [],
                    "issues": [],
                },
            )

    def test_missing_artifacts_are_flagged(self):
        with self._workspace() as context:
            result = self._result(artifact_ids=["missing-artifact"])

            validation = context["validator"].validate(result)

            self.assertEqual(validation["valid"], False)
            self.assertEqual(validation["artifact_count"], 1)
            self.assertEqual(validation["missing_artifact_ids"], ["missing-artifact"])
            self.assertEqual(validation["issues"], ["missing_artifacts"])

    def test_malformed_evidence_is_flagged(self):
        with self._workspace() as context:
            result = self._result()
            result.evidence_ids = "not-a-list"
            result.artifact_ids = ["artifact-1", ""]
            result.source_ids = [object()]

            validation = context["validator"].validate(result)

            self.assertEqual(validation["valid"], False)
            self.assertEqual(validation["artifact_count"], 2)
            self.assertEqual(
                validation["issues"],
                [
                    "evidence_ids_must_be_list",
                    "invalid_artifact_ids",
                    "invalid_source_ids",
                    "missing_artifacts",
                ],
            )

    def test_empty_evidence_is_valid(self):
        with self._workspace() as context:
            result = self._result(
                evidence_ids=[],
                artifact_ids=[],
                source_ids=[],
            )

            validation = context["validator"].validate(result)

            self.assertEqual(
                validation,
                {
                    "valid": True,
                    "artifact_count": 0,
                    "missing_artifact_ids": [],
                    "issues": [],
                },
            )

    def test_validate_does_not_write_runtime_store(self):
        with self._workspace() as context:
            context["validator"].validate(self._result())

            self.assertFalse(context["path"].exists())

    def test_validate_only_reads_artifact_service(self):
        artifact_service = _RecordingArtifactService(RuntimeStore("unused.json"))
        validator = EvidenceValidator(artifact_service)

        validator.validate(self._result(artifact_ids=["artifact-1"]))

        self.assertEqual(artifact_service.calls, [("get_artifact", "artifact-1")])

    def test_rejects_invalid_artifact_service(self):
        with self.assertRaises(ValueError) as error:
            EvidenceValidator(object())

        self.assertEqual(
            str(error.exception),
            "artifact_service_must_be_artifact_service",
        )

    def test_rejects_invalid_result(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["validator"].validate(object())

            self.assertEqual(str(error.exception), "result_must_be_verification_result")

    def _workspace(self):
        return _EvidenceValidatorWorkspace()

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
            checks=[{"name": "unit", "status": "passed"}],
            evidence_ids=evidence_ids if evidence_ids is not None else ["evidence-1"],
            artifact_ids=artifact_ids if artifact_ids is not None else [],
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


class _EvidenceValidatorWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "runtime_store.json"
        self.store = RuntimeStore(self.path)
        self.artifact_service = ArtifactService(self.store)
        self.validator = EvidenceValidator(self.artifact_service)
        return {
            "path": self.path,
            "artifact_service": self.artifact_service,
            "validator": self.validator,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class _RecordingArtifactService(ArtifactService):
    def __init__(self, runtime_store):
        super().__init__(runtime_store)
        self.calls = []

    def create_artifact(self, artifact):
        self.calls.append(("create_artifact", artifact))
        return super().create_artifact(artifact)

    def get_artifact(self, artifact_id):
        self.calls.append(("get_artifact", artifact_id))
        return super().get_artifact(artifact_id)

    def list_artifacts(self, subject_kind=None, subject_id=None):
        self.calls.append(("list_artifacts", subject_kind, subject_id))
        return super().list_artifacts(subject_kind, subject_id)


if __name__ == "__main__":
    unittest.main()
