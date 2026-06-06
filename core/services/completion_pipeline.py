# =========================================================
# FILE: core/services/completion_pipeline.py
# JARVIS v3.5 - VERIFICATION COMPLETION DECISION PIPELINE
# =========================================================
#
# CONTRACT:
# - Deterministic composition of verification artifact output and completion
#   gate decisions only
# - No RuntimeStore writes, artifact creation, verifier execution, status
#   mutation, orchestration, or reasoning integration
# =========================================================

from core.contracts.runtime import VerificationResult
from core.services.completion_gate import CompletionGate
from core.services.verification_artifact_pipeline import VerificationArtifactPipeline


class CompletionPipeline:
    def __init__(
        self,
        verification_pipeline: VerificationArtifactPipeline,
        completion_gate: CompletionGate,
    ):
        if not isinstance(verification_pipeline, VerificationArtifactPipeline):
            raise ValueError(
                "verification_pipeline_must_be_verification_artifact_pipeline",
            )
        if not isinstance(completion_gate, CompletionGate):
            raise ValueError("completion_gate_must_be_completion_gate")

        self.verification_pipeline = verification_pipeline
        self.completion_gate = completion_gate

    def evaluate(self, result: VerificationResult) -> dict:
        if not isinstance(result, VerificationResult):
            raise ValueError("result_must_be_verification_result")

        verification = self.verification_pipeline.build(result)
        completion = self.completion_gate.can_complete(result)

        return {
            "verification": verification,
            "completion": completion,
            "allowed": bool(verification["valid"] and completion["allowed"]),
        }
