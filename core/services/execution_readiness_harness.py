# =========================================================
# FILE: core/services/execution_readiness_harness.py
# JARVIS v3.5 - EXECUTION READINESS HARNESS FOUNDATION
# =========================================================
#
# CONTRACT:
# - Compose ExecutionPrepareBridge output through ExecutionReadinessBridge
# - Reuses existing bridge services; no parallel execution path
# - No tool invocation, approval mutation, persistence, or runtime integration
# =========================================================

from core.contracts.runtime import ActionRecord
from core.services.approvals import ApprovalService
from core.services.execution_prepare_bridge import ExecutionPrepareBridge
from core.services.execution_readiness_bridge import ExecutionReadinessBridge


class ExecutionReadinessHarness:
    SERVICE_NAME = "execution_readiness_harness"
    EXECUTION_PREPARE_BRIDGE_SERVICE_NAME = "execution_prepare_bridge"

    def __init__(
        self,
        prepare_bridge: ExecutionPrepareBridge | None = None,
        readiness_bridge: ExecutionReadinessBridge | None = None,
        approval_service: ApprovalService | None = None,
    ):
        if prepare_bridge is not None and not isinstance(
            prepare_bridge,
            ExecutionPrepareBridge,
        ):
            raise ValueError("prepare_bridge_must_be_execution_prepare_bridge")
        if readiness_bridge is not None and not isinstance(
            readiness_bridge,
            ExecutionReadinessBridge,
        ):
            raise ValueError("readiness_bridge_must_be_execution_readiness_bridge")
        if approval_service is not None and not isinstance(
            approval_service,
            ApprovalService,
        ):
            raise ValueError("approval_service_must_be_approval_service")

        approval_service = approval_service or ApprovalService(
            "execution-readiness-harness-review-only.json",
        )

        self.prepare_bridge = prepare_bridge or ExecutionPrepareBridge()
        self.readiness_bridge = readiness_bridge or ExecutionReadinessBridge(
            approval_service=approval_service,
        )

    def review(self, subject) -> dict:
        prepare_package = self._resolve_prepare_package(subject)
        readiness_review = self.readiness_bridge.review_readiness(prepare_package)

        return {
            "service": self.SERVICE_NAME,
            "prepare_package": prepare_package,
            "readiness_review": readiness_review,
            "ready": readiness_review["ready"],
            "review_only": True,
            "executable": False,
            "executed": False,
            "persisted": False,
            "execution_complete": False,
        }

    def _resolve_prepare_package(self, subject) -> dict:
        if isinstance(subject, ActionRecord):
            return self.prepare_bridge.prepare(subject)

        if isinstance(subject, dict):
            if subject.get("service") == self.EXECUTION_PREPARE_BRIDGE_SERVICE_NAME:
                return subject

        raise ValueError("subject_must_be_action_record_or_prepare_package")
