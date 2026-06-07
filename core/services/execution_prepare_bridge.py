# =========================================================
# FILE: core/services/execution_prepare_bridge.py
# JARVIS v3.5 - EXECUTION PREPARATION BRIDGE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Derive intended execution operation/tool from ActionRecord or bridge reviews
# - Preparation package only; no execution, approval mutation, or persistence
# - Reuses PolicyService read classification only; no parallel execution path
# =========================================================

from core.contracts.runtime import ActionRecord
from core.services.policy import PolicyService


ALLOWED_PREPARE_STATUSES = {
    "proposed",
    "approved",
}

UNSAFE_PREPARE_KINDS = {
    "shell_exec",
    "code_run",
}

TOOL_NAME_PREFIX = "jarvis.action."


class ExecutionPrepareBridge:
    SERVICE_NAME = "execution_prepare_bridge"
    ACTION_APPROVAL_BRIDGE_SERVICE_NAME = "action_approval_bridge"
    POLICY_EXECUTION_BRIDGE_SERVICE_NAME = "policy_execution_bridge"

    def __init__(self, policy_service: PolicyService | None = None):
        if policy_service is not None and not isinstance(policy_service, PolicyService):
            raise ValueError("policy_service_must_be_policy_service")
        self.policy_service = policy_service or PolicyService()

    def prepare(self, subject) -> dict:
        action = self._resolve_action(subject)
        self._validate_prepare_action(action)
        derived = self._derive_from_action(action)
        policy = self.policy_service.classify_action(action)

        return {
            "service": self.SERVICE_NAME,
            "action_id": action.action_id,
            "action_kind": action.kind,
            "risk_level": action.risk_level,
            "derived_operation": derived["derived_operation"],
            "derived_tool_name": derived["derived_tool_name"],
            "requires_approval": policy["requires_approval"],
            "review_only": True,
            "executable": False,
            "executed": False,
            "persisted": False,
            "execution_complete": False,
        }

    def _resolve_action(self, subject) -> ActionRecord:
        if isinstance(subject, ActionRecord):
            return subject

        if isinstance(subject, dict):
            if subject.get("service") == self.ACTION_APPROVAL_BRIDGE_SERVICE_NAME:
                return self._action_from_approval_review(subject)

            if subject.get("service") == self.POLICY_EXECUTION_BRIDGE_SERVICE_NAME:
                return self._action_from_policy_review(subject)

            if (
                "action_id" in subject
                and "task_id" in subject
                and "kind" in subject
                and "status" in subject
                and "risk_level" in subject
            ):
                return ActionRecord.from_dict(subject)

        raise ValueError("subject_must_be_prepareable_action")

    def _action_from_approval_review(self, approval_review: dict) -> ActionRecord:
        self._validate_approval_review(approval_review)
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

    def _action_from_policy_review(self, policy_review: dict) -> ActionRecord:
        self._validate_policy_review(policy_review)
        policy = policy_review["policy"]
        risk_level = policy.get("risk_level")
        if not isinstance(risk_level, str) or not risk_level.strip():
            raise ValueError("policy_review_policy_must_include_risk_level")

        return ActionRecord(
            action_id=policy_review["action_id"],
            task_id=policy_review["task_id"],
            kind=policy_review["kind"],
            status=policy_review["status"],
            risk_level=risk_level.strip(),
            created_at=f"policy-reviewed-{policy_review['action_id']}",
        )

    def _validate_approval_review(self, approval_review: dict) -> None:
        if approval_review.get("review_only") is not True:
            raise ValueError("approval_review_must_be_review_only")

        if approval_review.get("executed") is not False:
            raise ValueError("approval_review_must_not_claim_executed")

        if approval_review.get("action_execution_complete") is not False:
            raise ValueError("approval_review_must_not_claim_execution_complete")

        if approval_review.get("approval_mutated") is not False:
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
            if field_name not in approval_review:
                raise ValueError(f"approval_review_missing_{field_name}")

        if not isinstance(approval_review["policy"], dict):
            raise ValueError("approval_review_policy_must_be_dict")

        if not isinstance(approval_review["gate"], dict):
            raise ValueError("approval_review_gate_must_be_dict")

    def _validate_policy_review(self, policy_review: dict) -> None:
        if policy_review.get("review_only") is not True:
            raise ValueError("policy_review_must_be_review_only")

        if policy_review.get("executed") is not False:
            raise ValueError("policy_review_must_not_claim_executed")

        if policy_review.get("action_execution_complete") is not False:
            raise ValueError("policy_review_must_not_claim_execution_complete")

        if policy_review.get("approval_mutated") is not False:
            raise ValueError("policy_review_must_not_claim_approval_mutation")

        if policy_review.get("executable") is not False:
            raise ValueError("policy_review_must_not_be_executable")

        required_fields = (
            "action_id",
            "task_id",
            "kind",
            "status",
            "policy",
            "gate",
            "readiness",
        )
        for field_name in required_fields:
            if field_name not in policy_review:
                raise ValueError(f"policy_review_missing_{field_name}")

        if not isinstance(policy_review["policy"], dict):
            raise ValueError("policy_review_policy_must_be_dict")

        if not isinstance(policy_review["gate"], dict):
            raise ValueError("policy_review_gate_must_be_dict")

        readiness = policy_review["readiness"]
        if not isinstance(readiness, dict):
            raise ValueError("policy_review_readiness_must_be_dict")

    def _validate_prepare_action(self, action: ActionRecord) -> None:
        if action.kind in UNSAFE_PREPARE_KINDS:
            raise ValueError("unsafe_action_kind_for_preparation")

        if action.status not in ALLOWED_PREPARE_STATUSES:
            raise ValueError("action_status_not_prepareable")

    def _derive_from_action(self, action: ActionRecord) -> dict:
        kind = action.kind
        if not isinstance(kind, str) or not kind.strip():
            raise ValueError("action_kind_must_be_text")

        normalized_kind = kind.strip()
        return {
            "derived_operation": normalized_kind,
            "derived_tool_name": f"{TOOL_NAME_PREFIX}{normalized_kind}",
        }
