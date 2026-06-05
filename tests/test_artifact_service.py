import tempfile
import unittest
from pathlib import Path

from core.contracts.artifacts import ArtifactRecord
from core.services.artifact_service import ArtifactService
from core.services.runtime_store import RuntimeStore


class ArtifactServiceTests(unittest.TestCase):
    def test_create_artifact_delegates_to_runtime_store(self):
        with self._workspace() as context:
            artifact = self._artifact("verification", "verification-1")

            created = context["service"].create_artifact(artifact)

            self.assertEqual(created.to_dict(), artifact.to_dict())
            self.assertEqual(
                context["store"].get_artifact(artifact.artifact_id).to_dict(),
                artifact.to_dict(),
            )

    def test_get_artifact_returns_persisted_artifact(self):
        with self._workspace() as context:
            artifact = context["service"].create_artifact(
                self._artifact("verification", "verification-1"),
            )

            restored = context["service"].get_artifact(artifact.artifact_id)

            self.assertEqual(restored.to_dict(), artifact.to_dict())

    def test_list_artifacts_returns_all_artifacts(self):
        with self._workspace() as context:
            first = context["service"].create_artifact(
                self._artifact("verification", "verification-1"),
            )
            second = context["service"].create_artifact(
                self._artifact("action", "action-1"),
            )

            artifacts = context["service"].list_artifacts()

            self.assertEqual(
                [artifact.to_dict() for artifact in artifacts],
                [first.to_dict(), second.to_dict()],
            )

    def test_list_artifacts_filters_by_subject_kind(self):
        with self._workspace() as context:
            first = context["service"].create_artifact(
                self._artifact("verification", "verification-1"),
            )
            context["service"].create_artifact(self._artifact("action", "action-1"))

            artifacts = context["service"].list_artifacts(
                subject_kind="verification",
            )

            self.assertEqual([artifact.to_dict() for artifact in artifacts], [first.to_dict()])

    def test_list_artifacts_filters_by_subject_id(self):
        with self._workspace() as context:
            first = context["service"].create_artifact(
                self._artifact("verification", "verification-1"),
            )
            context["service"].create_artifact(
                self._artifact("verification", "verification-2"),
            )

            artifacts = context["service"].list_artifacts(
                subject_id="verification-1",
            )

            self.assertEqual([artifact.to_dict() for artifact in artifacts], [first.to_dict()])

    def test_list_artifacts_filters_by_subject_kind_and_id(self):
        with self._workspace() as context:
            first = context["service"].create_artifact(
                self._artifact("verification", "shared-id"),
            )
            context["service"].create_artifact(self._artifact("action", "shared-id"))

            artifacts = context["service"].list_artifacts(
                subject_kind="verification",
                subject_id="shared-id",
            )

            self.assertEqual([artifact.to_dict() for artifact in artifacts], [first.to_dict()])

    def test_artifact_survives_runtime_store_reload(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_service = ArtifactService(RuntimeStore(path))
            artifact = first_service.create_artifact(
                self._artifact("verification", "verification-1"),
            )

            second_service = ArtifactService(RuntimeStore(path))

            self.assertEqual(
                second_service.get_artifact(artifact.artifact_id).to_dict(),
                artifact.to_dict(),
            )
            self.assertEqual(
                [
                    item.to_dict()
                    for item in second_service.list_artifacts(
                        subject_kind="verification",
                        subject_id="verification-1",
                    )
                ],
                [artifact.to_dict()],
            )

    def test_create_artifact_rejects_invalid_artifact(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["service"].create_artifact(object())

            self.assertEqual(str(error.exception), "artifact_must_be_artifact_record")

    def test_rejects_invalid_runtime_store(self):
        with self.assertRaises(ValueError) as error:
            ArtifactService(object())

        self.assertEqual(str(error.exception), "runtime_store_must_be_runtime_store")

    def _workspace(self):
        return _ArtifactServiceWorkspace()

    def _artifact(self, producer_kind, producer_id):
        return ArtifactRecord(
            kind="report",
            uri=f"artifact://{producer_kind}/{producer_id}",
            mime_type="application/json",
            sha256="0" * 64,
            bytes=0,
            producer_kind=producer_kind,
            producer_id=producer_id,
            metadata={"source": "test"},
            retention_class="runtime",
        )


class _ArtifactServiceWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "runtime_store.json"
        self.store = RuntimeStore(self.path)
        self.service = ArtifactService(self.store)
        return {
            "path": self.path,
            "store": self.store,
            "service": self.service,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
