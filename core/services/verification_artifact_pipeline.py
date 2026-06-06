# =========================================================
# FILE: core/services/verification_artifact_pipeline.py
# JARVIS v3.5 - VERIFICATION ARTIFACT COMPOSITION SERVICE
# =========================================================
#
# CONTRACT:
# - Deterministic composition of verification evidence validation and report
#   manifest generation only
# - No RuntimeStore writes, artifact creation, verifier execution, status
#   transitions, orchestration, or reasoning integration
# =========================================================

from core.contracts.runtime import VerificationResult
from core.services.artifact_service import ArtifactService
from core.services.evidence_validator import EvidenceValidator
from core.services.verification import VerificationService
from core.services.verification_report import VerificationReportService


class VerificationArtifactPipeline:
    def __init__(
        self,
        verification_service: VerificationService,
        evidence_validator: EvidenceValidator,
        artifact_service: ArtifactService,
        report_service: VerificationReportService,
    ):
        if not isinstance(verification_service, VerificationService):
            raise ValueError("verification_service_must_be_verification_service")
        if not isinstance(evidence_validator, EvidenceValidator):
            raise ValueError("evidence_validator_must_be_evidence_validator")
        if not isinstance(artifact_service, ArtifactService):
            raise ValueError("artifact_service_must_be_artifact_service")
        if not isinstance(report_service, VerificationReportService):
            raise ValueError("report_service_must_be_verification_report_service")

        self.verification_service = verification_service
        self.evidence_validator = evidence_validator
        self.artifact_service = artifact_service
        self.report_service = report_service

    def build(self, result: VerificationResult) -> dict:
        if not isinstance(result, VerificationResult):
            raise ValueError("result_must_be_verification_result")

        validation = self.evidence_validator.validate(result)
        manifest = self.report_service.build_manifest(result)

        return {
            "verification_id": result.verification_id,
            "valid": validation["valid"],
            "manifest": manifest,
            "validation": validation,
        }
