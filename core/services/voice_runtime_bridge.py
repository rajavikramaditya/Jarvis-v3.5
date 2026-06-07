# =========================================================
# FILE: core/services/voice_runtime_bridge.py
# JARVIS v3.5 - VOICE RUNTIME BRIDGE SKELETON
# =========================================================
#
# CONTRACT:
# - Fail-closed voice-runtime bridge skeleton only
# - No RuntimeStore, AgentRuntime, orchestration, or reasoning integration
# - No run/task mutation, filesystem access, or voice execution changes
# =========================================================

from core.contracts.voice import (
    BRIDGE_NOT_AVAILABLE,
    VoiceRuntimeRequest,
    VoiceRuntimeResponse,
)


class VoiceRuntimeBridge:
    """Deterministic fail-closed bridge skeleton for future voice-runtime wiring."""

    def submit(self, request: VoiceRuntimeRequest) -> VoiceRuntimeResponse:
        if not isinstance(request, VoiceRuntimeRequest):
            raise ValueError("request_must_be_voice_runtime_request")

        return self._blocked_response(
            request_id=request.request_id,
            session_id=request.session_id,
            turn_id=request.turn_id,
            run_id=request.run_id,
            task_id=request.task_id,
            created_at=request.created_at,
            operation="submit",
        )

    def inspect(self, run_id: str) -> VoiceRuntimeResponse:
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("missing_run_id")

        normalized_run_id = run_id.strip()

        return self._blocked_response(
            request_id=self._inspect_request_id(normalized_run_id),
            session_id=self._inspect_session_id(normalized_run_id),
            turn_id=self._inspect_turn_id(normalized_run_id),
            run_id=normalized_run_id,
            task_id=None,
            created_at=self._inspect_created_at(normalized_run_id),
            operation="inspect",
        )

    def _blocked_response(
        self,
        *,
        request_id: str,
        session_id: str,
        turn_id: str,
        run_id: str | None,
        task_id: str | None,
        created_at: str,
        operation: str,
    ) -> VoiceRuntimeResponse:
        return VoiceRuntimeResponse(
            response_id=self._response_id(request_id, operation),
            request_id=request_id,
            session_id=session_id,
            turn_id=turn_id,
            status="blocked",
            availability="not_available",
            run_id=run_id,
            task_id=task_id,
            error_message=BRIDGE_NOT_AVAILABLE,
            blocked_reason=BRIDGE_NOT_AVAILABLE,
            created_at=created_at,
            metadata={
                "bridge": "voice_runtime",
                "operation": operation,
            },
        )

    def _response_id(self, request_id: str, operation: str) -> str:
        return f"bridge-{operation}-response-{request_id}"

    def _inspect_request_id(self, run_id: str) -> str:
        return f"bridge-inspect-request-{run_id}"

    def _inspect_session_id(self, run_id: str) -> str:
        return f"bridge-inspect-session-{run_id}"

    def _inspect_turn_id(self, run_id: str) -> str:
        return f"bridge-inspect-turn-{run_id}"

    def _inspect_created_at(self, run_id: str) -> str:
        return f"bridge-inspect-created-at-{run_id}"
