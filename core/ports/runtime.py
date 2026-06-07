# =========================================================
# FILE: core/ports/runtime.py
# JARVIS v3.5 - RUNTIME BRIDGE PORT CONTRACTS
# =========================================================
#
# CONTRACT:
# - Protocol definitions only
# - No concrete implementations
# - No RuntimeStore, AgentRuntime, orchestration, or reasoning integration
# =========================================================

from typing import Protocol, runtime_checkable

from core.contracts.runtime import GoalRequest, RunRecord


@runtime_checkable
class RuntimeBridgePort(Protocol):
    def submit_run(self, goal: GoalRequest) -> RunRecord:
        ...

    def inspect_run(self, run_id: str) -> RunRecord:
        ...

    def describe(self) -> dict:
        ...
