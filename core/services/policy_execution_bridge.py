# =========================================================
# FILE: core/services/policy_execution_bridge.py
# JARVIS v3.5 - POLICY EXECUTION READINESS BRIDGE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Review-only bridge from ActionApprovalBridge output into existing
#   policy and approval gate readiness assessment
# - Uses PolicyService and ApprovalGate read paths only
# - No tool execution, approval mutation, persistence, or runtime integration
# =========================================================

from core.contracts.runtime import ActionRecord
from core.services.approval_gate import ApprovalGate
from core.services.approvals import ApprovalService
from core.services.policy import PolicyService

SAFE_RISK_LEVEL = "read"


class PolicyExecutionBridge:
    SERVICE_NAME = "policy_execution_bridge"
    ACTION_APPROVAL_BRIDGE_SERVICE_NAME = "action_approval_bridge"

    def __init__(
        self,
        policy_service: PolicyService | None = None,
        approval_service: ApprovalService | None = None,
        approval_gate: ApprovalGate | None = None,
    ):
        self.policy_service = policy_service or PolicyService()
        approval_service = approval_service or ApprovalService(
            "policy-execution-bridge-review-only.json",
        )

        if approval_gate is not None and not isinstance(approval_gate, ApprovalGate):
            raise ValueError("approval_gate_must_be_approval_gate")

        self.approval_service = approval_service
        self.approval_gate = approval_gate or ApprovalGate(approval_service)

    def review_readiness(self, subject) -> dict:
        approval_review = self._resolve_approval_review(subject)
        action = self._action_from_approval_review(approval_review)
        policy = self.policy_service.classify_action(action)
        gate = self.approval_gate.can_proceed(action)
        readiness = self._execution_readiness(policy, gate)

        return {
            "service": self.SERVICE_NAME,
            "action_id": action.action_id,
            "task_id": action.task_id,
            "kind": action.kind,
            "status": action.status,
            "policy": policy,
            "gate": gate,
            "readiness": readiness,
            "review_only": True,
            "ready": readiness["ready"],
            "blocked": readiness["blocked"],
            "executable": False,
            "reason": readiness["reason"],
            "approval_mutated": False,
            "persisted": False,
            "executed": False,
            "action_execution_complete": False,
        }

    def _resolve_approval_review(self, subject) -> dict:
        if not isinstance(subject, dict):
            raise ValueError("subject_must_be_action_approval_bridge_review")

        if subject.get("service") != self.ACTION_APPROVAL_BRIDGE_SERVICE_NAME:
            raise ValueError("subject_must_be_action_approval_bridge_review")

        if subject.get("review_only") is not True:
            raise ValueError("approval_review_must_be_review_only")

        if subject.get("executed") is not False:
            raise ValueError("approval_review_must_not_claim_executed")

        if subject.get("action_execution_complete") is not False:
            raise ValueError("approval_review_must_not_claim_execution_complete")

        if subject.get("approval_mutated") is not False:
            raise ValueError("approval_review_must_not_claim_approval_mutation")

        required_fields = (
            "action_id",
            "task_id",
            "kind",
            "status",
            "policy",
            "gate",
        )
        for field_name in required_fields:
            if field_name not in subject:
                raise ValueError(f"approval_review_missing_{field_name}")

        if not isinstance(subject["policy"], dict):
            raise ValueError("approval_review_policy_must_be_dict")

        if not isinstance(subject["gate"], dict):
            raise ValueError("approval_review_gate_must_be_dict")

        return subject

    def _action_from_approval_review(self, approval_review: dict) -> ActionRecord:
        policy = approval_review["policy"]
        risk_level = policy.get("risk_level")
        if not isinstance(risk_level, str) or not risk_level.strip():
            raise ValueError("approval_review_policy_must_include_risk_level")

        return ActionRecord(
            action_id=approval_review["action_id"],
            task_id=approval_review["task_id"],
            kind=approval_review["kind"],
            status=approval_review["status"],
            risk_level=risk_level.strip(),
            created_at=f"approval-reviewed-{approval_review['action_id']}",
        )

    def _execution_readiness(self, policy: dict, gate: dict) -> dict:
        if gate.get("allowed") is not True:
            return {
                "ready": False,
                "blocked": True,
                "executable": False,
                "safe": False,
                "reason": gate.get("reason", "gate_blocked"),
            }

        if policy.get("requires_approval") is not False:
            return {
                "ready": False,
                "blocked": True,
                "executable": False,
                "safe": False,
                "reason": "approval_required",
            }

        if policy.get("risk_level") != SAFE_RISK_LEVEL:
            return {
                "ready": False,
                "blocked": True,
                "executable": False,
                "safe": False,
                "reason": "unsafe_risk_level",
            }

        return {
            "ready": True,
            "blocked": False,
            "executable": False,
            "safe": True,
            "reason": "read_safe",
        }


def v35_runtime_gate_summary(risk_level: str, *, approval_granted: bool = False) -> dict:
    """Read-only v3.5 approval/verification alignment for v4 intelligence policy."""
    normalized = str(risk_level or "medium").strip().lower()
    if normalized in {"read", "low"}:
        if approval_granted:
            return {"allowed": True, "reason": "read_safe_with_approval"}
        return {"allowed": False, "reason": "approval_required_for_runtime"}
    if normalized in {"high", "critical"}:
        return {"allowed": False, "reason": "high_risk_requires_approval_and_verification"}
    if approval_granted:
        return {"allowed": True, "reason": "approval_granted"}
    return {"allowed": False, "reason": "approval_required"}
