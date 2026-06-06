import json
import tempfile
import unittest
from pathlib import Path

from core.contracts.artifacts import ArtifactRecord
from core.contracts.runtime import VerificationResult
from core.services.artifact_service import ArtifactService
from core.services.runtime_store import RuntimeStore
from core.services.verification_report import VerificationReportService


class VerificationReportServiceTests(unittest.TestCase):
    def test_manifest_generated_correctly(self):
        with self._workspace() as context:
            result = self._result()

            manifest = context["service"].build_manifest(result)

            self.assertEqual(manifest["verification_id"], "verification-1")
            self.assertEqual(manifest["overall_status"], "passed")
            self.assertEqual(manifest["evidence_ids"], ["evidence-1"])
            self.assertEqual(manifest["artifact_ids"], ["artifact-1"])
            self.assertEqual(manifest["source_ids"], ["source-1"])
            self.assertEqual(
                manifest["artifact_references"],
                [{"artifact_id": "artifact-1", "exists": False}],
            )
            self.assertTrue(manifest["created_at"])

    def test_empty_evidence_is_safe(self):
        with self._workspace() as context:
            result = self._result(
                evidence_ids=[],
                artifact_ids=[],
                source_ids=[],
            )

            manifest = context["service"].build_manifest(result)

            self.assertEqual(manifest["evidence_ids"], [])
            self.assertEqual(manifest["artifact_ids"], [])
            self.assertEqual(manifest["source_ids"], [])
            self.assertEqual(manifest["artifact_references"], [])

    def test_linked_artifacts_are_reported(self):
        with self._workspace() as context:
            artifact = context["artifact_service"].create_artifact(
                self._artifact("artifact-1"),
            )
            result = self._result(artifact_ids=[artifact.artifact_id])

            manifest = context["service"].build_manifest(result)

            self.assertEqual(
                manifest["artifact_references"],
                [{"artifact_id": "artifact-1", "exists": True}],
            )

    def test_missing_artifacts_are_flagged(self):
        with self._workspace() as context:
            result = self._result(artifact_ids=["missing-artifact"])

            manifest = context["service"].build_manifest(result)

            self.assertEqual(
                manifest["artifact_references"],
                [{"artifact_id": "missing-artifact", "exists": False}],
            )

    def test_check_counts_are_correct(self):
        with self._workspace() as context:
            result = self._result(
                checks=[
                    {"name": "unit", "status": "passed", "required": True},
                    {"name": "optional", "status": "failed", "required": False},
                    {"name": "required", "status": "failed", "required": True},
                    {"name": "manual", "status": "skipped"},
                    {"name": "review", "status": "pending"},
                ],
            )

            manifest = context["service"].build_manifest(result)

            self.assertEqual(
                manifest["check_counts"],
                {
                    "total": 5,
                    "passed": 1,
                    "failed": 2,
                    "skipped": 1,
                    "inconclusive": 1,
                    "required_failed": 1,
                },
            )

    def test_manifest_serializes_stably(self):
        with self._workspace() as context:
            manifest = context["service"].build_manifest(self._result())

            encoded = json.dumps(manifest, sort_keys=True)
            decoded = json.loads(encoded)

            self.assertEqual(decoded, manifest)

    def test_build_manifest_does_not_write_runtime_store_for_missing_artifacts(self):
        with self._workspace() as context:
            context["service"].build_manifest(self._result())

            self.assertFalse(context["path"].exists())

    def test_build_manifest_only_reads_artifact_service(self):
        artifact_service = _RecordingArtifactService(RuntimeStore("unused.json"))
        service = VerificationReportService(artifact_service)

        service.build_manifest(self._result())

        self.assertEqual(artifact_service.calls, [("get_artifact", "artifact-1")])

    def test_rejects_invalid_artifact_service(self):
        with self.assertRaises(ValueError) as error:
            VerificationReportService(object())

        self.assertEqual(
            str(error.exception),
            "artifact_service_must_be_artifact_service",
        )

    def test_rejects_invalid_verification_result(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["service"].build_manifest(object())

            self.assertEqual(str(error.exception), "result_must_be_verification_result")

    def _workspace(self):
        return _VerificationReportWorkspace()

    def _result(
        self,
        evidence_ids=None,
        artifact_ids=None,
        source_ids=None,
        checks=None,
    ):
        return VerificationResult(
            verification_id="verification-1",
            subject_kind="task",
            subject_id="task-1",
            overall_status="passed",
            checks=checks or [{"name": "unit", "status": "passed", "required": True}],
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


class _VerificationReportWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "runtime_store.json"
        self.store = RuntimeStore(self.path)
        self.artifact_service = ArtifactService(self.store)
        self.service = VerificationReportService(self.artifact_service)
        return {
            "path": self.path,
            "artifact_service": self.artifact_service,
            "service": self.service,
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
