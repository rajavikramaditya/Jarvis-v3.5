# =========================================================
# FILE: core/ports/voice_runtime.py
# JARVIS v3.5 - VOICE RUNTIME BRIDGE PORT CONTRACTS
# =========================================================
#
# CONTRACT:
# - Protocol definitions only
# - No concrete implementations
# - No RuntimeStore, AgentRuntime, orchestration, or reasoning integration
# =========================================================

from typing import Protocol, runtime_checkable

from core.contracts.voice import (
    VoiceRuntimeContext,
    VoiceRuntimeInspectionRequest,
    VoiceRuntimeInspectionResponse,
    VoiceRuntimeRequest,
    VoiceRuntimeResponse,
)


@runtime_checkable
class VoiceRuntimeBridgePort(Protocol):
    def submit(self, request: VoiceRuntimeRequest) -> VoiceRuntimeResponse:
        ...

    def submit_context(self, context: VoiceRuntimeContext) -> VoiceRuntimeResponse:
        ...

    def inspect(self, run_id: str) -> VoiceRuntimeResponse:
        ...

    def inspect_request(
        self,
        request: VoiceRuntimeInspectionRequest,
    ) -> VoiceRuntimeInspectionResponse:
        ...

    def describe(self) -> dict:
        ...
