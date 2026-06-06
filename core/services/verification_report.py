# =========================================================
# FILE: core/services/verification_report.py
# JARVIS v3.5 - VERIFICATION REPORT MANIFEST FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic verification report manifest generation only
# - No artifact writes, file/blob storage, RuntimeStore writes, verifier
#   execution, status transitions, orchestration, or reasoning integration
# =========================================================

from datetime import datetime, timezone

from core.contracts.runtime import VerificationResult
from core.services.artifact_service import ArtifactService


PASS_STATUSES = {"pass", "passed"}
FAIL_STATUSES = {"fail", "failed"}
SKIPPED_STATUSES = {"skip", "skipped"}
INCONCLUSIVE_STATUSES = {"inconclusive", "pending", "warning"}


class VerificationReportService:
    def __init__(self, artifact_service: ArtifactService):
        if not isinstance(artifact_service, ArtifactService):
            raise ValueError("artifact_service_must_be_artifact_service")
        self.artifact_service = artifact_service

    def build_manifest(self, result: VerificationResult) -> dict:
        if not isinstance(result, VerificationResult):
            raise ValueError("result_must_be_verification_result")

        return {
            "verification_id": result.verification_id,
            "overall_status": result.overall_status,
            "evidence_ids": list(result.evidence_ids),
            "artifact_ids": list(result.artifact_ids),
            "source_ids": list(result.source_ids),
            "artifact_references": self._artifact_references(result.artifact_ids),
            "check_counts": self._check_counts(result.checks),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    def _check_counts(self, checks):
        counts = {
            "total": len(checks),
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "inconclusive": 0,
            "required_failed": 0,
        }

        for check in checks:
            status = self._normalized_status(check.get("status"))
            counts[status] += 1
            if status == "failed" and bool(check.get("required", False)):
                counts["required_failed"] += 1

        return counts

    def _normalized_status(self, value):
        if not isinstance(value, str):
            return "inconclusive"

        status = value.strip().lower()
        if status in PASS_STATUSES:
            return "passed"
        if status in FAIL_STATUSES:
            return "failed"
        if status in SKIPPED_STATUSES:
            return "skipped"
        if status in INCONCLUSIVE_STATUSES:
            return "inconclusive"
        return "inconclusive"

    def _artifact_references(self, artifact_ids):
        return [
            {
                "artifact_id": artifact_id,
                "exists": self.artifact_service.get_artifact(artifact_id) is not None,
            }
            for artifact_id in artifact_ids
        ]
