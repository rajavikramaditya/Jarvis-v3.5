# =========================================================
# FILE: core/services/execution_readiness_bridge.py
# JARVIS v3.5 - EXECUTION READINESS BRIDGE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Assess prepared execution packages for future real execution readiness
# - Consumes ExecutionPrepareBridge output only; no invocation or mutation
# - Reuses PolicyService and ApprovalGate read paths only
# =========================================================

from core.contracts.runtime import ActionRecord
from core.services.approval_gate import ApprovalGate
from core.services.approvals import ApprovalService
from core.services.policy import PolicyService


READINESS_READY_KINDS = {
    "ask_user",
    "verify",
}

BLOCKED_KINDS = {
    "shell_exec",
    "code_run",
}

WRITE_KIND = "file_write"
READ_RISK_LEVEL = "read"


class ExecutionReadinessBridge:
    SERVICE_NAME = "execution_readiness_bridge"
    EXECUTION_PREPARE_BRIDGE_SERVICE_NAME = "execution_prepare_bridge"

    def __init__(
        self,
        policy_service: PolicyService | None = None,
        approval_service: ApprovalService | None = None,
        approval_gate: ApprovalGate | None = None,
    ):
        if policy_service is not None and not isinstance(policy_service, PolicyService):
            raise ValueError("policy_service_must_be_policy_service")
        if approval_service is not None and not isinstance(
            approval_service,
            ApprovalService,
        ):
            raise ValueError("approval_service_must_be_approval_service")
        if approval_gate is not None and not isinstance(approval_gate, ApprovalGate):
            raise ValueError("approval_gate_must_be_approval_gate")

        self.policy_service = policy_service or PolicyService()
        approval_service = approval_service or ApprovalService(
            "execution-readiness-bridge-review-only.json",
        )
        self.approval_service = approval_service
        self.approval_gate = approval_gate or ApprovalGate(approval_service)

    def review_readiness(self, subject) -> dict:
        package = self._resolve_prepare_package(subject)
        action = self._action_from_prepare_package(package)
        readiness = self._assess_readiness(package, action)

        return {
            "service": self.SERVICE_NAME,
            "action_id": package["action_id"],
            "ready": readiness["ready"],
            "blocked": readiness["blocked"],
            "reason": readiness["reason"],
            "derived_tool_name": package["derived_tool_name"],
            "derived_operation": package["derived_operation"],
            "requires_approval": package["requires_approval"],
            "review_only": True,
            "executable": False,
            "executed": False,
            "execution_complete": False,
        }

    def _resolve_prepare_package(self, subject) -> dict:
        if not isinstance(subject, dict):
            raise ValueError("subject_must_be_execution_prepare_package")

        if subject.get("service") != self.EXECUTION_PREPARE_BRIDGE_SERVICE_NAME:
            raise ValueError("subject_must_be_execution_prepare_package")

        if subject.get("review_only") is not True:
            raise ValueError("prepare_package_must_be_review_only")

        if subject.get("executed") is not False:
            raise ValueError("prepare_package_must_not_claim_executed")

        if subject.get("execution_complete") is not False:
            raise ValueError("prepare_package_must_not_claim_execution_complete")

        if subject.get("executable") is not False:
            raise ValueError("prepare_package_must_not_be_executable")

        if subject.get("persisted") is not False:
            raise ValueError("prepare_package_must_not_claim_persisted")

        required_fields = (
            "action_id",
            "action_kind",
            "risk_level",
            "derived_operation",
            "derived_tool_name",
            "requires_approval",
        )
        for field_name in required_fields:
            if field_name not in subject:
                raise ValueError(f"prepare_package_missing_{field_name}")

        action_kind = subject["action_kind"]
        if not isinstance(action_kind, str) or not action_kind.strip():
            raise ValueError("prepare_package_action_kind_must_be_text")

        if action_kind.strip() in BLOCKED_KINDS:
            raise ValueError("unsafe_action_kind_for_readiness")

        derived_operation = subject["derived_operation"]
        if derived_operation != action_kind.strip():
            raise ValueError("prepare_package_derived_operation_must_match_action_kind")

        return subject

    def _action_from_prepare_package(self, package: dict) -> ActionRecord:
        action_id = package["action_id"]
        return ActionRecord(
            action_id=action_id,
            task_id=f"readiness-{action_id}",
            kind=package["action_kind"],
            status="proposed",
            risk_level=package["risk_level"],
            created_at=f"readiness-at-{action_id}",
        )

    def _assess_readiness(self, package: dict, action: ActionRecord) -> dict:
        kind = package["action_kind"]
        gate = self.approval_gate.can_proceed(action)
        policy = self.policy_service.classify_action(action)

        if kind in READINESS_READY_KINDS:
            return self._readiness_ready_kind(package, gate, policy)

        if kind == WRITE_KIND:
            return self._write_kind_readiness(gate)

        return {
            "ready": False,
            "blocked": True,
            "reason": "unsupported_action_kind_for_readiness",
        }

    def _readiness_ready_kind(self, package: dict, gate: dict, policy: dict) -> dict:
        if package["requires_approval"] is not False:
            return {
                "ready": False,
                "blocked": True,
                "reason": "approval_required",
            }

        if gate.get("allowed") is not True:
            return {
                "ready": False,
                "blocked": True,
                "reason": gate.get("reason", "gate_blocked"),
            }

        if policy.get("requires_approval") is not False:
            return {
                "ready": False,
                "blocked": True,
                "reason": "approval_required",
            }

        if package["risk_level"] != READ_RISK_LEVEL:
            return {
                "ready": False,
                "blocked": True,
                "reason": "unsafe_risk_level",
            }

        if policy.get("risk_level") != READ_RISK_LEVEL:
            return {
                "ready": False,
                "blocked": True,
                "reason": "unsafe_risk_level",
            }

        return {
            "ready": True,
            "blocked": False,
            "reason": "readiness_read_safe",
        }

    def _write_kind_readiness(self, gate: dict) -> dict:
        if gate.get("allowed") is not True:
            return {
                "ready": False,
                "blocked": True,
                "reason": gate.get("reason", "approval_required"),
            }

        return {
            "ready": True,
            "blocked": False,
            "reason": "readiness_approved",
        }
