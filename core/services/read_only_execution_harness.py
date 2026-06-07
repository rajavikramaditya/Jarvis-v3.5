# =========================================================
# FILE: core/services/read_only_execution_harness.py
# JARVIS v3.5 - READ-ONLY EXECUTION HARNESS
# =========================================================
#
# CONTRACT:
# - Runnable composition: invoke-ready contract -> real read-only file execution
# - Builds ReadOnlyFsProvider(base_dir) and ReadOnlyExecutionBridge(fs_provider=...)
# - Read-only only; no writes, shell, code, network, or runtime integration
# =========================================================

from core.adapters.read_only_fs_provider import ReadOnlyFsProvider
from core.contracts.execution import ProviderInvokeContract
from core.services.approvals import ApprovalService
from core.services.read_only_execution_bridge import (
    INVOKE_CONTRACT_BRIDGE_SERVICE_NAME,
    ReadOnlyExecutionBridge,
)


class ReadOnlyExecutionHarness:
    SERVICE_NAME = "read_only_execution_harness"

    def __init__(
        self,
        base_dir,
        approval_service: ApprovalService | None = None,
    ):
        if base_dir is None or not str(base_dir).strip():
            raise ValueError("base_dir_required")

        self.fs_provider = ReadOnlyFsProvider(base_dir)
        self.bridge = ReadOnlyExecutionBridge(
            approval_service=approval_service,
            fs_provider=self.fs_provider,
        )

    def run(self, subject) -> dict:
        contract = self._resolve_contract(subject)
        bridge_result = self.bridge.execute(contract)

        return {
            "service": self.SERVICE_NAME,
            "invoke_id": contract.invoke_id,
            "action_id": contract.action_id,
            "derived_operation": contract.derived_operation,
            "status": bridge_result["status"],
            "allowed": bridge_result["allowed"],
            "executed": bridge_result["executed"],
            "execution_complete": bridge_result["execution_complete"],
            "provider_result": bridge_result["provider_result"],
            "boundary": bridge_result["boundary"],
            "reason": bridge_result.get("reason"),
            "risk_level": bridge_result.get("risk_level"),
        }

    def _resolve_contract(self, subject) -> ProviderInvokeContract:
        if isinstance(subject, ProviderInvokeContract):
            return subject

        if isinstance(subject, dict):
            if subject.get("service") == INVOKE_CONTRACT_BRIDGE_SERVICE_NAME:
                return self._contract_from_invoke_ready_package(subject)

            if "invoke_id" in subject and "action_id" in subject:
                return ProviderInvokeContract.from_dict(subject)

            nested = subject.get("contract")
            if isinstance(nested, dict):
                return ProviderInvokeContract.from_dict(nested)

        raise ValueError(
            "subject_must_be_provider_invoke_contract_or_invoke_ready_package",
        )

    def _contract_from_invoke_ready_package(
        self,
        package: dict,
    ) -> ProviderInvokeContract:
        if package.get("invoke_ready") is not True:
            raise ValueError("invoke_ready_package_must_be_invoke_ready")

        if package.get("review_only") is not True:
            raise ValueError("invoke_ready_package_must_remain_review_only_contract")

        if package.get("executed") is not False:
            raise ValueError("invoke_ready_package_must_not_claim_executed")

        if package.get("execution_complete") is not False:
            raise ValueError("invoke_ready_package_must_not_claim_execution_complete")

        if package.get("executable") is not False:
            raise ValueError("invoke_ready_package_must_not_be_executable")

        contract_payload = package.get("contract")
        if not isinstance(contract_payload, dict):
            raise ValueError("invoke_ready_package_missing_contract")

        return ProviderInvokeContract.from_dict(contract_payload)
