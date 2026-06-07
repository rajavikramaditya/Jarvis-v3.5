# =========================================================
# FILE: core/services/execution_authorize_bridge.py
# JARVIS v3.5 - EXECUTION AUTHORIZE BRIDGE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Review-only authorization skeleton from ExecutionReadinessHarness output
# - Decides whether a future call could be authorized; no provider calls or mutation
# - No ToolInvoker, ExecutionBoundary, policy, or approval subsystem changes
# =========================================================

BLOCKED_KINDS = {
    "shell_exec",
    "code_run",
}

AUTHORIZE_READY_REASON = "authorize_ready_review"


class ExecutionAuthorizeBridge:
    SERVICE_NAME = "execution_authorize_bridge"
    EXECUTION_READINESS_HARNESS_SERVICE_NAME = "execution_readiness_harness"
    EXECUTION_READINESS_BRIDGE_SERVICE_NAME = "execution_readiness_bridge"
    EXECUTION_PREPARE_BRIDGE_SERVICE_NAME = "execution_prepare_bridge"

    def review_authorization(self, subject) -> dict:
        package = self._resolve_harness_package(subject)
        readiness = package["readiness_review"]
        decision = self._assess_authorization(package)

        return {
            "service": self.SERVICE_NAME,
            "action_id": readiness["action_id"],
            "authorized": decision["authorized"],
            "blocked": decision["blocked"],
            "reason": decision["reason"],
            "derived_tool_name": readiness["derived_tool_name"],
            "derived_operation": readiness["derived_operation"],
            "requires_approval": readiness["requires_approval"],
            "review_only": True,
            "executable": False,
            "executed": False,
            "execution_complete": False,
        }

    def _resolve_harness_package(self, subject) -> dict:
        if not isinstance(subject, dict):
            raise ValueError("subject_must_be_execution_readiness_harness_package")

        if subject.get("service") != self.EXECUTION_READINESS_HARNESS_SERVICE_NAME:
            raise ValueError("subject_must_be_execution_readiness_harness_package")

        if subject.get("review_only") is not True:
            raise ValueError("harness_package_must_be_review_only")

        if subject.get("executed") is not False:
            raise ValueError("harness_package_must_not_claim_executed")

        if subject.get("execution_complete") is not False:
            raise ValueError("harness_package_must_not_claim_execution_complete")

        if subject.get("executable") is not False:
            raise ValueError("harness_package_must_not_be_executable")

        if subject.get("persisted") is not False:
            raise ValueError("harness_package_must_not_claim_persisted")

        required_fields = (
            "prepare_package",
            "readiness_review",
            "ready",
        )
        for field_name in required_fields:
            if field_name not in subject:
                raise ValueError(f"harness_package_missing_{field_name}")

        readiness = subject["readiness_review"]
        if not isinstance(readiness, dict):
            raise ValueError("harness_package_readiness_review_must_be_dict")

        if readiness.get("service") != self.EXECUTION_READINESS_BRIDGE_SERVICE_NAME:
            raise ValueError("harness_package_readiness_review_invalid_service")

        if readiness.get("review_only") is not True:
            raise ValueError("readiness_review_must_be_review_only")

        if readiness.get("executed") is not False:
            raise ValueError("readiness_review_must_not_claim_executed")

        if readiness.get("execution_complete") is not False:
            raise ValueError("readiness_review_must_not_claim_execution_complete")

        if readiness.get("executable") is not False:
            raise ValueError("readiness_review_must_not_be_executable")

        readiness_required = (
            "action_id",
            "ready",
            "blocked",
            "reason",
            "derived_tool_name",
            "derived_operation",
            "requires_approval",
        )
        for field_name in readiness_required:
            if field_name not in readiness:
                raise ValueError(f"readiness_review_missing_{field_name}")

        if subject["ready"] != readiness["ready"]:
            raise ValueError("harness_package_ready_must_match_readiness_review")

        prepare_package = subject["prepare_package"]
        if not isinstance(prepare_package, dict):
            raise ValueError("harness_package_prepare_package_must_be_dict")

        if prepare_package.get("service") != self.EXECUTION_PREPARE_BRIDGE_SERVICE_NAME:
            raise ValueError("harness_package_prepare_package_invalid_service")

        action_kind = prepare_package.get("action_kind")
        if not isinstance(action_kind, str) or not action_kind.strip():
            raise ValueError("prepare_package_action_kind_must_be_text")

        if action_kind.strip() in BLOCKED_KINDS:
            raise ValueError("unsafe_action_kind_for_authorization")

        derived_operation = prepare_package.get("derived_operation")
        if derived_operation != action_kind.strip():
            raise ValueError("prepare_package_derived_operation_must_match_action_kind")

        return subject

    def _assess_authorization(self, package: dict) -> dict:
        readiness = package["readiness_review"]

        if readiness.get("ready") is True and readiness.get("blocked") is False:
            return {
                "authorized": True,
                "blocked": False,
                "reason": AUTHORIZE_READY_REASON,
            }

        return {
            "authorized": False,
            "blocked": True,
            "reason": readiness.get("reason", "not_ready"),
        }
