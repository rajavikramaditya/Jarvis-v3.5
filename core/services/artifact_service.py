# =========================================================
# FILE: core/services/artifact_service.py
# JARVIS v3.5 - ARTIFACT SERVICE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Thin service over RuntimeStore artifact metadata persistence only
# - No file/blob storage, artifact bytes, verifier execution, status
#   transitions, orchestration, or reasoning integration
# =========================================================

from core.contracts.artifacts import ArtifactRecord
from core.services.runtime_store import RuntimeStore


class ArtifactService:
    def __init__(self, runtime_store: RuntimeStore):
        if not isinstance(runtime_store, RuntimeStore):
            raise ValueError("runtime_store_must_be_runtime_store")
        self.runtime_store = runtime_store

    def create_artifact(self, artifact: ArtifactRecord) -> ArtifactRecord:
        if not isinstance(artifact, ArtifactRecord):
            raise ValueError("artifact_must_be_artifact_record")
        return self.runtime_store.create_artifact(artifact)

    def get_artifact(self, artifact_id: str) -> ArtifactRecord | None:
        return self.runtime_store.get_artifact(artifact_id)

    def list_artifacts(
        self,
        subject_kind: str | None = None,
        subject_id: str | None = None,
    ) -> list[ArtifactRecord]:
        if subject_kind is not None:
            subject_kind = self._require_text(subject_kind, "subject_kind")
        if subject_id is not None:
            subject_id = self._require_text(subject_id, "subject_id")

        return [
            ArtifactRecord.from_dict(record)
            for record in self.runtime_store._read_state()["artifacts"]
            if self._matches_subject(record, subject_kind, subject_id)
        ]

    def _matches_subject(self, record, subject_kind, subject_id):
        if subject_kind is not None and record["producer_kind"] != subject_kind:
            return False
        if subject_id is not None and record["producer_id"] != subject_id:
            return False
        return True

    def _require_text(self, value, field_name):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"missing_{field_name}")
        return value.strip()
