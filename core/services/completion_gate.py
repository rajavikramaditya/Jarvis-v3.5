# =========================================================
# FILE: core/services/completion_gate.py
# JARVIS v3.5 - COMPLETION GATE SKELETON
# =========================================================
#
# CONTRACT:
# - Deterministic completion decision from VerificationResult only
# - No state writes, artifact creation, tool execution, status mutation,
#   orchestration, or reasoning integration
# =========================================================

from core.contracts.runtime import VerificationResult


class CompletionGate:
    def can_complete(self, result: VerificationResult) -> dict:
        if not isinstance(result, VerificationResult):
            raise ValueError("result_must_be_verification_result")

        if result.overall_status == "passed":
            return self._decision(True, "verification_passed", result)

        if result.overall_status == "failed":
            return self._decision(False, "verification_failed", result)

        return self._decision(False, "verification_inconclusive", result)

    def _decision(self, allowed, reason, result):
        return {
            "allowed": allowed,
            "reason": reason,
            "verification_id": result.verification_id,
            "overall_status": result.overall_status,
        }
