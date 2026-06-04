import unittest

from core.contracts.artifacts import (
    ArtifactLink,
    ArtifactManifest,
    ArtifactRecord,
)


class ArtifactContractsTests(unittest.TestCase):
    def test_creation_works(self):
        record = self._record()
        link = ArtifactLink(
            parent_id="artifact-parent",
            child_id=record.artifact_id,
            relation="derived_from",
        )
        manifest = ArtifactManifest(
            artifact_ids=[record.artifact_id],
            metadata={"purpose": "test"},
        )

        self.assertEqual(record.kind, "report")
        self.assertEqual(link.child_id, record.artifact_id)
        self.assertEqual(manifest.artifact_ids, [record.artifact_id])

    def test_validation_works(self):
        record = self._record(bytes=0)

        self.assertEqual(record.bytes, 0)

        with self.assertRaises(ValueError):
            self._record(bytes=-1)

        with self.assertRaises(ValueError):
            ArtifactManifest(
                artifact_ids=["artifact-1", ""],
                metadata={},
            )

    def test_invalid_kind_rejected(self):
        with self.assertRaises(ValueError):
            self._record(kind="spreadsheet")

    def test_serialization_round_trip_works(self):
        record = self._record(artifact_id="artifact-123")
        restored_record = ArtifactRecord.from_dict(record.to_dict())

        link = ArtifactLink(
            parent_id="parent-1",
            child_id="child-1",
            relation="contains",
        )
        restored_link = ArtifactLink.from_dict(link.to_dict())

        manifest = ArtifactManifest(
            manifest_id="manifest-123",
            artifact_ids=["artifact-123"],
            metadata={"run_id": "run-1"},
        )
        restored_manifest = ArtifactManifest.from_dict(manifest.to_dict())

        self.assertEqual(restored_record.artifact_id, "artifact-123")
        self.assertEqual(restored_record.kind, "report")
        self.assertEqual(restored_link.relation, "contains")
        self.assertEqual(restored_manifest.manifest_id, "manifest-123")
        self.assertEqual(restored_manifest.artifact_ids, ["artifact-123"])

    def test_metadata_is_copied(self):
        payload = self._record(metadata={"stage": "draft"}).to_dict()
        restored = ArtifactRecord.from_dict(payload)

        payload["metadata"]["stage"] = "changed"

        self.assertEqual(restored.metadata["stage"], "draft")

    def _record(
        self,
        artifact_id=None,
        kind="report",
        bytes=128,
        metadata=None,
    ):
        kwargs = {}

        if artifact_id is not None:
            kwargs["artifact_id"] = artifact_id

        return ArtifactRecord(
            kind=kind,
            uri="artifact://local/report.txt",
            mime_type="text/plain",
            sha256="0" * 64,
            bytes=bytes,
            producer_kind="test",
            producer_id="test-1",
            metadata=metadata or {"suite": "artifact_contracts"},
            retention_class="standard",
            **kwargs,
        )


if __name__ == "__main__":
    unittest.main()
