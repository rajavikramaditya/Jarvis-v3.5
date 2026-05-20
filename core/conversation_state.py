# =========================================================
# FILE: core/conversation_state.py
# JARVIS v3.5 — CONVERSATION STATE MANAGER
# =========================================================
#
# CONTRACT:
# - Temporary conversational context only
# - No intent detection
# - No memory reasoning
# - No final response generation
# - No execution
#
# PURPOSE:
# Track short-term active context for routing and future upgrades.
#
# Future-safe for:
# - voice
# - text
# - vision
# - screen observation
# - API tasks
# - app control
# - multi-step workflows
#
# Examples:
# "close it" -> last active app
# "use that" -> last referenced object
# "continue" -> unresolved task
# "screen par jo error hai" -> last visual object
# =========================================================

from copy import deepcopy
from typing import Any, Dict, Optional


class ConversationState:
    VERSION = "3.5-temporary-context-manager"

    def __init__(self, diagnostics=None):
        self.diagnostics = diagnostics
        self.reset()

    # =====================================================
    # MAIN UPDATE API
    # =====================================================

    def update(
        self,
        user_input: str,
        intent: Optional[str] = None,
        response: Optional[str] = None,
        target: Optional[str] = None,
        mode: Optional[str] = None,
        input_source: str = "text",
        context: Optional[Dict[str, Any]] = None,
    ):
        self._track("update")

        text = str(user_input or "").strip()

        self.turn_count += 1
        self.last_user_input = text
        self.last_intent = intent
        self.last_response = response
        self.last_mode = mode
        self.last_input_source = input_source

        if target:
            self.active_target = target

        if context:
            self._merge_context(context)

        self._detect_reference_targets(text)
        self._track_unresolved(text)

    # =====================================================
    # SNAPSHOT API
    # =====================================================

    def snapshot(self) -> Dict[str, Any]:
        self._track("snapshot")

        return {
            "turn_count": self.turn_count,
            "last_user_input": self.last_user_input,
            "last_response": self.last_response,
            "last_intent": self.last_intent,
            "last_mode": self.last_mode,
            "last_input_source": self.last_input_source,
            "active_target": self.active_target,
            "active_app": self.active_app,
            "active_object": self.active_object,
            "active_service": self.active_service,
            "last_visual_object": self.last_visual_object,
            "last_screen_context": deepcopy(self.last_screen_context),
            "pending_task": deepcopy(self.pending_task),
            "pending_question": self.pending_question,
            "context_flags": deepcopy(self.context_flags),
            "shared_context": deepcopy(self.shared_context),
        }

    # backward compatibility
    def get_state(self):
        return self.snapshot()

    # =====================================================
    # TARGET HELPERS
    # =====================================================

    def set_active_app(self, app_name: str):
        self._track("set_active_app")

        if app_name:
            self.active_app = str(app_name).strip()
            self.active_target = self.active_app

    def set_active_object(self, object_name: str):
        self._track("set_active_object")

        if object_name:
            self.active_object = str(object_name).strip()
            self.active_target = self.active_object

    def set_active_service(self, service_name: str):
        self._track("set_active_service")

        if service_name:
            self.active_service = str(service_name).strip()
            self.active_target = self.active_service

    def set_visual_context(
        self,
        object_name: Optional[str] = None,
        screen_context: Optional[Dict[str, Any]] = None,
    ):
        self._track("set_visual_context")

        if object_name:
            self.last_visual_object = str(object_name).strip()

        if screen_context:
            self.last_screen_context = deepcopy(screen_context)

    def set_pending_task(self, task_packet: Dict[str, Any]):
        self._track("set_pending_task")
        self.pending_task = deepcopy(task_packet)

    def clear_pending_task(self):
        self._track("clear_pending_task")
        self.pending_task = None

    def clear_pending_question(self):
        self._track("clear_pending_question")
        self.pending_question = None

    # =====================================================
    # REFERENCE RESOLUTION
    # =====================================================

    def resolve_reference(self, ref_word: str):
        """
        Future use:
        "it", "that", "use this", "close it"
        """

        self._track("resolve_reference")

        ref = str(ref_word or "").lower().strip()

        if ref in {"it", "this", "that", "use", "close"}:
            if self.active_app:
                return {
                    "type": "app",
                    "value": self.active_app,
                }

            if self.active_object:
                return {
                    "type": "object",
                    "value": self.active_object,
                }

            if self.last_visual_object:
                return {
                    "type": "visual_object",
                    "value": self.last_visual_object,
                }

            if self.active_target:
                return {
                    "type": "target",
                    "value": self.active_target,
                }

        return None

    # =====================================================
    # INTERNAL
    # =====================================================

    def _detect_reference_targets(self, text: str):
        normalized = self._normalize(text)

        app_keywords = {
            "notepad",
            "chrome",
            "edge",
            "youtube",
            "spotify",
            "calculator",
            "vs code",
            "vscode",
            "paint",
        }

        for app in app_keywords:
            if app in normalized:
                self.set_active_app(app)
                return

    def _track_unresolved(self, text: str):
        normalized = self._normalize(text)

        incomplete_words = {
            "it",
            "this",
            "that",
            "use it",
            "close it",
            "continue",
            "phir",
            "isko",
            "usse",
        }

        if normalized in incomplete_words:
            self.pending_question = normalized

    def _merge_context(self, context: Dict[str, Any]):
        self._track("_merge_context")

        if not isinstance(context, dict):
            return

        for key, value in context.items():
            self.shared_context[key] = value

    # =====================================================
    # RESET
    # =====================================================

    def reset(self):
        self._track("reset")

        self.turn_count = 0

        self.last_user_input = None
        self.last_response = None
        self.last_intent = None
        self.last_mode = None
        self.last_input_source = None

        self.active_target = None
        self.active_app = None
        self.active_object = None
        self.active_service = None

        self.last_visual_object = None
        self.last_screen_context = {}

        self.pending_task = None
        self.pending_question = None

        self.context_flags = {}
        self.shared_context = {}

    # =====================================================
    # UTILITIES
    # =====================================================

    def _normalize(self, text: Any) -> str:
        return " ".join(str(text or "").lower().strip().split())

    def _track(
        self,
        function: str,
        success: bool = True,
        error: Optional[str] = None,
    ):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="conversation_state",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
