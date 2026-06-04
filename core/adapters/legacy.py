# =========================================================
# FILE: core/adapters/legacy.py
# JARVIS v3.5 - LEGACY ADAPTER BOUNDARY SKELETONS
# =========================================================
#
# CONTRACT:
# - Boundary classes only
# - No legacy runtime imports
# - No concrete adapter behavior
# - No runtime integration
# - No config reads or filesystem writes
# =========================================================

from core.contracts.packet_envelope import PacketEnvelope


class LegacyReasoningAdapter:
    def complete(self, request: dict) -> dict:
        raise NotImplementedError("LegacyReasoningAdapter.complete is not wired yet")


class LegacyMemoryAdapter:
    def recall(self, query: dict) -> dict:
        raise NotImplementedError("LegacyMemoryAdapter.recall is not wired yet")

    def store(self, item: dict) -> dict:
        raise NotImplementedError("LegacyMemoryAdapter.store is not wired yet")


class LegacyToolAdapter:
    READ_ONLY_OPERATIONS = {
        "exists",
        "read_file",
        "list_folder",
    }

    BLOCKED_OPERATIONS = {
        "write_file",
        "create_folder",
    }

    def __init__(self, tool=None, packet_store=None, trace_recorder=None):
        self.tool = tool
        self.packet_store = packet_store
        self.trace_recorder = trace_recorder

    def invoke(self, call: dict) -> dict:
        if self.tool is None:
            raise NotImplementedError("LegacyToolAdapter.invoke is not wired yet")

        if not isinstance(call, dict):
            return self._failure("invalid_call", operation="unknown")

        operation = str(call.get("operation") or "").strip()
        path = call.get("path", "")

        self._persist_packet(
            "jarvis.foundation.adapter.invoked.v1",
            {
                "adapter": "LegacyToolAdapter",
                "operation": operation,
            },
        )
        self._record_trace(
            "legacy_tool_adapter",
            "invoked",
            {"operation": operation},
        )

        if operation in self.BLOCKED_OPERATIONS:
            result = self._failure(
                "operation_not_supported_by_foundation_adapter",
                operation=operation,
            )
            self._complete(operation, result)
            return result

        if operation not in self.READ_ONLY_OPERATIONS:
            result = self._failure("unknown_operation", operation=operation)
            self._complete(operation, result)
            return result

        if not hasattr(self.tool, operation):
            result = self._failure("missing_legacy_tool_method", operation=operation)
            self._complete(operation, result)
            return result

        try:
            method = getattr(self.tool, operation)
            if operation == "list_folder" and "path" not in call:
                result = method()
            else:
                result = method(path)
        except Exception as exc:
            result = self._failure(str(exc), operation=operation)

        self._complete(operation, result)
        return result

    def describe_tools(self, scope: dict | None = None) -> list[dict]:
        if self.tool is None:
            raise NotImplementedError(
                "LegacyToolAdapter.describe_tools is not wired yet"
            )

        return [
            {
                "name": "legacy.file.exists",
                "operation": "exists",
                "risk_level": "read",
                "adapter": "LegacyToolAdapter",
            },
            {
                "name": "legacy.file.read_file",
                "operation": "read_file",
                "risk_level": "read",
                "adapter": "LegacyToolAdapter",
            },
            {
                "name": "legacy.file.list_folder",
                "operation": "list_folder",
                "risk_level": "read",
                "adapter": "LegacyToolAdapter",
            },
        ]

    def _complete(self, operation, result):
        success = bool(isinstance(result, dict) and result.get("success"))
        self._persist_packet(
            "jarvis.foundation.adapter.completed.v1",
            {
                "adapter": "LegacyToolAdapter",
                "operation": operation,
                "success": success,
                "result": result if isinstance(result, dict) else {},
            },
        )
        self._record_trace(
            "legacy_tool_adapter",
            "completed",
            {
                "operation": operation,
                "success": success,
            },
        )

    def _persist_packet(self, packet_type, data):
        if not self.packet_store:
            return None

        packet = PacketEnvelope(
            type=packet_type,
            source="core.adapters.legacy.LegacyToolAdapter",
            data=data,
            risk_level="read",
        )
        return self.packet_store.append(packet)

    def _record_trace(self, component, event_type, metadata):
        if not self.trace_recorder:
            return None

        return self.trace_recorder.record(
            component=component,
            event_type=event_type,
            severity="info",
            metadata=metadata,
        )

    def _failure(self, reason, operation):
        return {
            "type": "file_operation",
            "source": "legacy_tool_adapter",
            "success": False,
            "operation": operation,
            "path": None,
            "reason": reason,
            "data": {},
        }


class LegacyExecutionAdapter:
    def run(self, spec: dict) -> dict:
        raise NotImplementedError("LegacyExecutionAdapter.run is not wired yet")
