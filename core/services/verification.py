# =========================================================
# FILE: core/services/verification.py
# JARVIS v3.5 - VERIFICATION SERVICE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic verification result creation and summaries only
# - No tool execution, runtime writes, artifact writes, status transitions,
#   orchestration, or reasoning integration
# =========================================================

from core.contracts.runtime import VerificationResult


PASS_STATUSES = {"pass", "passed"}
FAIL_STATUSES = {"fail", "failed"}
SKIPPED_STATUSES = {"skip", "skipped"}
INCONCLUSIVE_STATUSES = {"inconclusive", "pending", "warning"}


class VerificationService:
    def create_result(
        self,
        subject_kind: str,
        subject_id: str,
        checks: list[dict],
        evidence: dict | None = None,
    ) -> VerificationResult:
        if not isinstance(checks, list):
            raise ValueError("checks_must_be_list")

        normalized_checks = []
        for check in checks:
            if not isinstance(check, dict):
                raise ValueError("checks_must_contain_dicts")
            normalized_checks.append(dict(check))
        evidence = self._normalize_evidence(evidence)

        return VerificationResult(
            subject_kind=subject_kind,
            subject_id=subject_id,
            overall_status=self._overall_status(normalized_checks),
            checks=normalized_checks,
            evidence_ids=evidence["evidence_ids"],
            artifact_ids=evidence["artifact_ids"],
            source_ids=evidence["source_ids"],
        )

    def summarize(self, result: VerificationResult) -> dict:
        if not isinstance(result, VerificationResult):
            raise ValueError("result_must_be_verification_result")

        counts = self._check_counts(result.checks)
        return {
            "verification_id": result.verification_id,
            "subject_kind": result.subject_kind,
            "subject_id": result.subject_id,
            "overall_status": result.overall_status,
            "check_count": len(result.checks),
            "passed": counts["passed"],
            "failed": counts["failed"],
            "skipped": counts["skipped"],
            "inconclusive": counts["inconclusive"],
            "required_failed": counts["required_failed"],
            "evidence_count": len(result.evidence_ids),
            "artifact_count": len(result.artifact_ids),
            "source_count": len(result.source_ids),
        }

    def _overall_status(self, checks):
        if not checks:
            return "skipped"

        counts = self._check_counts(checks)
        if counts["required_failed"]:
            return "failed"
        if counts["passed"] and not counts["failed"] and not counts["inconclusive"]:
            return "passed"
        return "skipped"

    def _check_counts(self, checks):
        counts = {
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

    def _normalize_evidence(self, evidence):
        if evidence is None:
            evidence = {}
        if not isinstance(evidence, dict):
            raise ValueError("evidence_must_be_dict")

        return {
            "evidence_ids": self._evidence_list(evidence, "evidence_ids"),
            "artifact_ids": self._evidence_list(evidence, "artifact_ids"),
            "source_ids": self._evidence_list(evidence, "source_ids"),
        }

    def _evidence_list(self, evidence, field_name):
        value = evidence.get(field_name, [])
        if not isinstance(value, list):
            raise ValueError(f"{field_name}_must_be_list")
        return list(value)
