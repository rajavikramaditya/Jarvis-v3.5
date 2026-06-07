# =========================================================
# FILE: core/ports/execution_invoke.py
# JARVIS v3.5 - PROVIDER INVOKE PORT CONTRACTS
# =========================================================
#
# CONTRACT:
# - Protocol definitions only
# - No concrete implementations or adapters
# - No provider invocation, ToolInvoker, or ExecutionBoundary integration
# - No runtime, orchestrator, or main integration
# - No persistence, approval mutation, or config/filesystem writes
# - Review-only discipline: protocol shape does not enable execution
# =========================================================

from typing import Protocol, runtime_checkable

from core.contracts.execution import ProviderInvokeContract


@runtime_checkable
class ProviderInvokePort(Protocol):
    def invoke(self, contract: ProviderInvokeContract) -> dict:
        ...

    def describe(self) -> dict:
        ...
