# =========================================================
# FILE: core/services/execution_evidence_artifact.py
# JARVIS v3.5 - EXECUTION EVIDENCE ARTIFACT FOUNDATION
# =========================================================
#
# CONTRACT:
# - Convert verified read-action execution results into durable evidence packages
# - In-memory artifact shape only; no persistence, filesystem, or runtime integration
# - No execution, verification, or approval mutation
# =========================================================

ADAPTER_SERVICE_NAME = "read_action_execution_adapter"


class ExecutionEvidenceArtifact:
    SERVICE_NAME = "execution_evidence_artifact"

    @classmethod
    def create(cls, result) -> dict:
        payload = cls._validate_adapter_result(result)
        action_id = cls._resolve_action_id(payload)
        verified = payload.get("verified") is True

        return {
            "service": cls.SERVICE_NAME,
            "artifact_id": f"artifact-{action_id}",
            "action_id": action_id,
            "created": True,
            "verified": verified,
            "execution_result": dict(payload["execution_result"]),
            "verification_result": dict(payload["verification_result"]),
            "evidence": dict(payload["evidence"]),
        }

    @classmethod
    def _validate_adapter_result(cls, result) -> dict:
        if not isinstance(result, dict):
            raise ValueError("adapter_result_must_be_dict")

        if result.get("service") != ADAPTER_SERVICE_NAME:
            raise ValueError("adapter_result_must_be_from_read_action_execution_adapter")

        if result.get("review_only") is not False:
            raise ValueError("adapter_result_must_not_be_review_only")

        for field_name in ("execution_result", "verification_result", "evidence"):
            value = result.get(field_name)
            if not isinstance(value, dict):
                raise ValueError(f"adapter_result_missing_{field_name}")

        if "executed" not in result or not isinstance(result["executed"], bool):
            raise ValueError("adapter_result_missing_executed")

        if "verified" not in result or not isinstance(result["verified"], bool):
            raise ValueError("adapter_result_missing_verified")

        return result

    @classmethod
    def _resolve_action_id(cls, payload: dict) -> str:
        evidence = payload["evidence"]
        action_id = evidence.get("action_id")
        if isinstance(action_id, str) and action_id.strip():
            return action_id.strip()

        execution_result = payload["execution_result"]
        action_id = execution_result.get("action_id")
        if isinstance(action_id, str) and action_id.strip():
            return action_id.strip()

        raise ValueError("adapter_result_missing_action_id")
