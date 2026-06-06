# =========================================================
# FILE: core/services/evidence_validator.py
# JARVIS v3.5 - VERIFICATION EVIDENCE VALIDATION SKELETON
# =========================================================
#
# CONTRACT:
# - Deterministic evidence validation over VerificationResult only
# - No RuntimeStore writes, artifact creation, verifier execution, status
#   transitions, orchestration, or reasoning integration
# =========================================================

from core.contracts.runtime import VerificationResult
from core.services.artifact_service import ArtifactService


class EvidenceValidator:
    def __init__(self, artifact_service: ArtifactService):
        if not isinstance(artifact_service, ArtifactService):
            raise ValueError("artifact_service_must_be_artifact_service")
        self.artifact_service = artifact_service

    def validate(self, result: VerificationResult) -> dict:
        if not isinstance(result, VerificationResult):
            raise ValueError("result_must_be_verification_result")

        issues = []
        missing_artifact_ids = []
        evidence_ids = self._validated_list(result.evidence_ids, "evidence_ids", issues)
        artifact_ids = self._validated_list(result.artifact_ids, "artifact_ids", issues)
        self._validated_list(result.source_ids, "source_ids", issues)

        for artifact_id in artifact_ids:
            if self.artifact_service.get_artifact(artifact_id) is None:
                missing_artifact_ids.append(artifact_id)

        if missing_artifact_ids:
            issues.append("missing_artifacts")

        return {
            "valid": not issues,
            "artifact_count": len(artifact_ids),
            "missing_artifact_ids": missing_artifact_ids,
            "issues": issues,
        }

    def _validated_list(self, value, field_name, issues):
        if not isinstance(value, list):
            issues.append(f"{field_name}_must_be_list")
            return []

        invalid_items = [
            item
            for item in value
            if not isinstance(item, str) or not item.strip()
        ]
        if invalid_items:
            issues.append(f"invalid_{field_name}")

        return list(value)
