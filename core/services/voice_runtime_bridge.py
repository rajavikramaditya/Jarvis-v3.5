# =========================================================
# FILE: core/services/voice_runtime_bridge.py
# JARVIS v3.5 - VOICE RUNTIME BRIDGE (Phase 16)
# =========================================================
#
# CONTRACT:
# - Voice runtime bridge into authoritative run_goal_outcome() path.
# - Fail-closed when runtime service is not wired.
# - No RuntimeStore mutation inside bridge; delegates to VoiceRuntimeService.
# =========================================================

from core.contracts.voice import (
    BRIDGE_NOT_AVAILABLE,
    BRIDGE_NOT_WIRED,
    VoiceRuntimeContext,
    VoiceRuntimeInspectionRequest,
    VoiceRuntimeInspectionResponse,
    VoiceRuntimeRequest,
    VoiceRuntimeResponse,
)
from core.services.voice_runtime_service import VoiceRuntimeService

# Must match runtime_outcome_harness.AUTHORITATIVE_ENTRY; kept local to avoid
# importing the outcome harness (and its runtime dependency chain) in this bridge.
AUTHORITATIVE_ENTRY = "run_goal_outcome"

_BRIDGE_OPERATIONS = (
    "submit",
    "submit_context",
    "inspect",
    "inspect_request",
)


class VoiceRuntimeBridge:
    """Voice-to-runtime bridge. Wired mode delegates to VoiceRuntimeService."""

    def __init__(self, runtime_service: VoiceRuntimeService | None = None):
        if runtime_service is not None and not isinstance(
            runtime_service,
            VoiceRuntimeService,
        ):
            raise ValueError("runtime_service_must_be_voice_runtime_service")
        self.runtime_service = runtime_service

    def describe(self) -> dict:
        if self.runtime_service is None:
            return {
                "bridge": "voice_runtime",
                "availability": "not_available",
                "mode": "fail_closed",
                "fail_closed": True,
                "blocked_reason": BRIDGE_NOT_AVAILABLE,
                "operations": list(_BRIDGE_OPERATIONS),
            }

        return {
            "bridge": "voice_runtime",
            "availability": "available",
            "mode": "authoritative_runtime",
            "fail_closed": False,
            "blocked_reason": BRIDGE_NOT_WIRED,
            "authoritative_entry": AUTHORITATIVE_ENTRY,
            "operations": list(_BRIDGE_OPERATIONS),
        }

    def submit(self, request: VoiceRuntimeRequest) -> VoiceRuntimeResponse:
        if not isinstance(request, VoiceRuntimeRequest):
            raise ValueError("request_must_be_voice_runtime_request")
        if self.runtime_service is None:
            return self._blocked_response(
                request_id=request.request_id,
                session_id=request.session_id,
                turn_id=request.turn_id,
                run_id=request.run_id,
                task_id=request.task_id,
                created_at=request.created_at,
                operation="submit",
            )

        try:
            result = self.runtime_service.submit_request(request)
        except ValueError as error:
            return self._failed_response(
                request_id=request.request_id,
                session_id=request.session_id,
                turn_id=request.turn_id,
                created_at=request.created_at,
                operation="submit",
                error_message=str(error),
            )

        return self._completed_response(
            request=request,
            result=result,
            operation="submit",
        )

    def submit_context(self, context: VoiceRuntimeContext) -> VoiceRuntimeResponse:
        if not isinstance(context, VoiceRuntimeContext):
            raise ValueError("context_must_be_voice_runtime_context")
        if self.runtime_service is None:
            return self._blocked_response(
                request_id=self._context_request_id(context.session_id, context.turn_id),
                session_id=context.session_id,
                turn_id=context.turn_id,
                run_id=context.run_id,
                task_id=context.task_id,
                created_at=self._context_created_at(context.session_id, context.turn_id),
                operation="submit_context",
                extra_metadata=self._context_metadata(context),
            )

        request = VoiceRuntimeRequest(
            request_id=self._context_request_id(context.session_id, context.turn_id),
            session_id=context.session_id,
            turn_id=context.turn_id,
            transcript_text=context.transcript_text,
            run_id=context.run_id,
            task_id=context.task_id,
            metadata=dict(context.metadata),
            created_at=self._context_created_at(context.session_id, context.turn_id),
        )
        return self.submit(request)

    def inspect_request(
        self,
        request: VoiceRuntimeInspectionRequest,
    ) -> VoiceRuntimeInspectionResponse:
        if not isinstance(request, VoiceRuntimeInspectionRequest):
            raise ValueError("request_must_be_voice_runtime_inspection_request")

        if self.runtime_service is None or not request.run_id:
            return self._blocked_inspection_response(
                inspection_id=request.inspection_id,
                run_id=request.run_id,
                task_id=request.task_id,
                session_id=request.session_id,
                created_at=request.created_at,
                operation="inspect_request",
                extra_metadata=dict(request.metadata),
            )

        return VoiceRuntimeInspectionResponse(
            inspection_id=request.inspection_id,
            response_id=self._inspection_response_id(request.inspection_id, "inspect_request"),
            status="completed",
            availability="available",
            run_id=request.run_id,
            task_id=request.task_id,
            session_id=request.session_id,
            summary_text=f"Run {request.run_id} available for voice inspection",
            error_message=None,
            blocked_reason=BRIDGE_NOT_WIRED,
            created_at=request.created_at,
            metadata={
                "bridge": "voice_runtime",
                "operation": "inspect_request",
                "authoritative_entry": AUTHORITATIVE_ENTRY,
            },
        )

    def inspect(self, run_id: str) -> VoiceRuntimeResponse:
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("missing_run_id")

        normalized_run_id = run_id.strip()
        if self.runtime_service is None:
            return self._blocked_response(
                request_id=self._inspect_request_id(normalized_run_id),
                session_id=self._inspect_session_id(normalized_run_id),
                turn_id=self._inspect_turn_id(normalized_run_id),
                run_id=normalized_run_id,
                task_id=None,
                created_at=self._inspect_created_at(normalized_run_id),
                operation="inspect",
            )

        return VoiceRuntimeResponse(
            response_id=self._response_id(
                self._inspect_request_id(normalized_run_id),
                "inspect",
            ),
            request_id=self._inspect_request_id(normalized_run_id),
            session_id=self._inspect_session_id(normalized_run_id),
            turn_id=self._inspect_turn_id(normalized_run_id),
            status="completed",
            availability="available",
            run_id=normalized_run_id,
            task_id=None,
            summary_text=f"Run {normalized_run_id} available for voice inspection",
            error_message=None,
            blocked_reason=BRIDGE_NOT_WIRED,
            created_at=self._inspect_created_at(normalized_run_id),
            metadata={
                "bridge": "voice_runtime",
                "operation": "inspect",
                "authoritative_entry": AUTHORITATIVE_ENTRY,
            },
        )

    def _completed_response(self, *, request, result, operation) -> VoiceRuntimeResponse:
        metadata = {
            "bridge": "voice_runtime",
            "operation": operation,
            "authoritative_entry": result.get("authoritative_entry"),
            "approvals": result.get("approvals"),
            "lifecycle_stages": result.get("lifecycle_stages"),
            "goal_input": result.get("goal_input"),
        }
        tts_result = result.get("tts_result") or {}
        if isinstance(tts_result, dict):
            metadata["tts_result"] = tts_result

        return VoiceRuntimeResponse(
            response_id=self._response_id(request.request_id, operation),
            request_id=request.request_id,
            session_id=request.session_id,
            turn_id=request.turn_id,
            status="completed",
            availability="available",
            run_id=result.get("run_id"),
            task_id=result.get("task_id"),
            summary_text=result.get("summary_text"),
            error_message=None,
            blocked_reason=BRIDGE_NOT_WIRED,
            created_at=request.created_at,
            metadata=metadata,
        )

    def _failed_response(
        self,
        *,
        request_id,
        session_id,
        turn_id,
        created_at,
        operation,
        error_message,
    ) -> VoiceRuntimeResponse:
        return VoiceRuntimeResponse(
            response_id=self._response_id(request_id, operation),
            request_id=request_id,
            session_id=session_id,
            turn_id=turn_id,
            status="failed",
            availability="available",
            run_id=None,
            task_id=None,
            summary_text=None,
            error_message=error_message,
            blocked_reason=BRIDGE_NOT_WIRED,
            created_at=created_at,
            metadata={
                "bridge": "voice_runtime",
                "operation": operation,
            },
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
        extra_metadata: dict | None = None,
    ) -> VoiceRuntimeResponse:
        metadata = {
            "bridge": "voice_runtime",
            "operation": operation,
        }
        if extra_metadata:
            metadata.update(dict(extra_metadata))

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
            metadata=metadata,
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

    def _context_request_id(self, session_id: str, turn_id: str) -> str:
        return f"bridge-context-request-{session_id}-{turn_id}"

    def _context_created_at(self, session_id: str, turn_id: str) -> str:
        return f"bridge-context-created-at-{session_id}-{turn_id}"

    def _context_metadata(self, context: VoiceRuntimeContext) -> dict:
        metadata = dict(context.metadata)
        metadata["transcript_text"] = context.transcript_text
        return metadata

    def _blocked_inspection_response(
        self,
        *,
        inspection_id: str,
        run_id: str | None,
        task_id: str | None,
        session_id: str | None,
        created_at: str,
        operation: str,
        extra_metadata: dict | None = None,
    ) -> VoiceRuntimeInspectionResponse:
        metadata = {
            "bridge": "voice_runtime",
            "operation": operation,
        }
        if extra_metadata:
            metadata.update(dict(extra_metadata))

        return VoiceRuntimeInspectionResponse(
            inspection_id=inspection_id,
            response_id=self._inspection_response_id(inspection_id, operation),
            status="blocked",
            availability="not_available",
            run_id=run_id,
            task_id=task_id,
            session_id=session_id,
            error_message=BRIDGE_NOT_AVAILABLE,
            blocked_reason=BRIDGE_NOT_AVAILABLE,
            created_at=created_at,
            metadata=metadata,
        )

    def _inspection_response_id(self, inspection_id: str, operation: str) -> str:
        return f"bridge-{operation}-response-{inspection_id}"
