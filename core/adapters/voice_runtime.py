# =========================================================
# FILE: core/adapters/voice_runtime.py
# JARVIS v3.5 - VOICE RUNTIME BRIDGE ADAPTER SKELETON
# =========================================================
#
# CONTRACT:
# - Fail-closed VoiceRuntimeBridgePort adapter only
# - Delegates to deterministic bridge skeleton behavior
# - No RuntimeStore, AgentRuntime, orchestration, or reasoning integration
# - No filesystem access or runtime mutation
# =========================================================

from core.services.voice_runtime_bridge import VoiceRuntimeBridge


class NullVoiceRuntimeBridgeAdapter:
    ADAPTER_NAME = "NullVoiceRuntimeBridgeAdapter"

    def __init__(self, bridge: VoiceRuntimeBridge | None = None):
        self._bridge = bridge or VoiceRuntimeBridge()

    def submit(self, request):
        return self._bridge.submit(request)

    def submit_context(self, context):
        return self._bridge.submit_context(context)

    def inspect(self, run_id: str):
        return self._bridge.inspect(run_id)

    def inspect_request(self, request):
        return self._bridge.inspect_request(request)

    def describe(self) -> dict:
        return self._bridge.describe()
