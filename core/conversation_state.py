# =========================================================
# FILE: core/conversation_state.py
# JARVIS v3.5 — ADVANCED CONVERSATION STATE MANAGER
# =========================================================
#
# ROLE:
# - Long + short conversation working memory
# - No intent detection
# - No final response generation
# - No execution
# - No permanent user memory save
#
# PURPOSE:
# - recent turns
# - active topic/task
# - rolling summary
# - entity tracking
# - pending questions
# - reference resolution: it/that/usko/isko/continue
# - compact context packet for ContextAssembler / ReasoningEngine
# =========================================================

from collections import deque
from copy import deepcopy
from datetime import datetime
from typing import Any, Dict, List, Optional


class ConversationState:
    VERSION = "3.5-advanced-working-memory"

    def __init__(self, diagnostics=None, max_recent_turns: int = 30):
        self.diagnostics = diagnostics
        self.max_recent_turns = max_recent_turns
        self.reset()
        print("\nCONVERSATION STATE READY")

    # =====================================================
    # MAIN UPDATE API
    # =====================================================

    def update(
        self,
        user_input: str = "",
        intent: Optional[str] = None,
        response: Optional[str] = None,
        target: Optional[str] = None,
        mode: Optional[str] = None,
        input_source: str = "text",
        context: Optional[Dict[str, Any]] = None,
        semantic_intent: Optional[str] = None,
        query_type: Optional[str] = None,
        entities: Optional[Dict[str, Any]] = None,
        task_packet: Optional[Dict[str, Any]] = None,
    ):
        self._track("update")

        text = self._clean(user_input)

        self.turn_count += 1
        now = self._now()

        self.last_user_input = text
        self.last_intent = intent
        self.last_semantic_intent = semantic_intent
        self.last_query_type = query_type or mode
        self.last_response = response
        self.last_mode = mode
        self.last_input_source = input_source
        self.updated_at = now

        if target:
            self.active_target = str(target).strip()

        if context:
            self._merge_context(context)

        if entities:
            self._merge_entities(entities, source="update")

        if task_packet:
            self.set_pending_task(task_packet)

        if text:
            self._add_turn(
                speaker="user",
                text=text,
                intent=intent,
                semantic_intent=semantic_intent,
                query_type=query_type or mode,
                entities=entities or {},
                input_source=input_source,
            )

        if response:
            self._add_turn(
                speaker="assistant",
                text=response,
                intent="assistant_response",
                semantic_intent=None,
                query_type=None,
                entities={},
                input_source="system",
            )

        self._detect_reference_targets(text)
        self._detect_topic(text, semantic_intent=semantic_intent, query_type=query_type)
        self._track_unresolved(text)
        self._refresh_rolling_summary()

    def add_user_turn(self, text: str, metadata: Optional[Dict[str, Any]] = None):
        self._track("add_user_turn")
        metadata = metadata or {}
        self.update(
            user_input=text,
            intent=metadata.get("intent"),
            semantic_intent=metadata.get("semantic_intent"),
            query_type=metadata.get("query_type"),
            entities=metadata.get("entities"),
            input_source=metadata.get("input_source", "text"),
        )

    def add_assistant_turn(self, text: str, metadata: Optional[Dict[str, Any]] = None):
        self._track("add_assistant_turn")
        self._add_turn(
            speaker="assistant",
            text=text,
            intent="assistant_response",
            semantic_intent=None,
            query_type=None,
            entities=(metadata or {}).get("entities", {}),
            input_source="system",
        )
        self.last_response = text
        self._refresh_rolling_summary()

    # =====================================================
    # SNAPSHOT / CONTEXT API
    # =====================================================

    def snapshot(self) -> Dict[str, Any]:
        self._track("snapshot")

        return {
            "version": self.VERSION,
            "turn_count": self.turn_count,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "last_user_input": self.last_user_input,
            "last_response": self.last_response,
            "last_intent": self.last_intent,
            "last_semantic_intent": self.last_semantic_intent,
            "last_query_type": self.last_query_type,
            "last_mode": self.last_mode,
            "last_input_source": self.last_input_source,
            "active_topic": self.active_topic,
            "active_target": self.active_target,
            "active_app": self.active_app,
            "active_object": self.active_object,
            "active_service": self.active_service,
            "active_task": deepcopy(self.active_task),
            "last_visual_object": self.last_visual_object,
            "last_screen_context": deepcopy(self.last_screen_context),
            "pending_task": deepcopy(self.pending_task),
            "pending_question": self.pending_question,
            "pending_questions": deepcopy(self.pending_questions),
            "commitments": deepcopy(self.commitments),
            "entities": deepcopy(self.entities),
            "context_flags": deepcopy(self.context_flags),
            "shared_context": deepcopy(self.shared_context),
            "rolling_summary": self.rolling_summary,
            "recent_turns": list(self.recent_turns),
        }

    def get_state(self):
        return self.snapshot()

    def build_prompt_context(self, max_turns: int = 8) -> Dict[str, Any]:
        self._track("build_prompt_context")

        return {
            "type": "conversation_prompt_context",
            "source": "conversation_state",
            "rolling_summary": self.rolling_summary,
            "active_topic": self.active_topic,
            "active_task": deepcopy(self.active_task or self.pending_task),
            "active_target": self.active_target,
            "recent_turns": list(self.recent_turns)[-max_turns:],
            "important_entities": self._important_entities(),
            "pending_questions": deepcopy(self.pending_questions[-5:]),
            "commitments": deepcopy(self.commitments[-5:]),
        }

    # =====================================================
    # TARGET / ENTITY HELPERS
    # =====================================================

    def set_active_app(self, app_name: str):
        self._track("set_active_app")
        if app_name:
            self.active_app = str(app_name).strip()
            self.active_target = self.active_app
            self._set_entity("app", self.active_app, {"role": "active_app"})

    def set_active_object(self, object_name: str):
        self._track("set_active_object")
        if object_name:
            self.active_object = str(object_name).strip()
            self.active_target = self.active_object
            self._set_entity("object", self.active_object, {"role": "active_object"})

    def set_active_service(self, service_name: str):
        self._track("set_active_service")
        if service_name:
            self.active_service = str(service_name).strip()
            self.active_target = self.active_service
            self._set_entity("service", self.active_service, {"role": "active_service"})

    def set_visual_context(
        self,
        object_name: Optional[str] = None,
        screen_context: Optional[Dict[str, Any]] = None,
    ):
        self._track("set_visual_context")

        if object_name:
            self.last_visual_object = str(object_name).strip()
            self._set_entity(
                "visual_object", self.last_visual_object, {"role": "screen_reference"}
            )

        if screen_context:
            self.last_screen_context = deepcopy(screen_context)

    def set_pending_task(self, task_packet: Dict[str, Any]):
        self._track("set_pending_task")

        if not isinstance(task_packet, dict):
            return

        task_id = task_packet.get("task_id") or f"task_{self.turn_count}"
        task = deepcopy(task_packet)
        task["task_id"] = task_id
        task.setdefault("status", "pending")
        task.setdefault("created_at", self._now())

        self.pending_task = task
        self.active_task = task
        self._set_entity("task", task_id, task)

    def update_active_task(self, updates: Dict[str, Any]):
        self._track("update_active_task")

        if not self.active_task:
            self.active_task = {
                "task_id": f"task_{self.turn_count}",
                "status": "active",
            }

        if isinstance(updates, dict):
            self.active_task.update(deepcopy(updates))
            self.active_task["updated_at"] = self._now()
            self.pending_task = deepcopy(self.active_task)

    def clear_pending_task(self):
        self._track("clear_pending_task")
        self.pending_task = None

    def clear_active_task(self):
        self._track("clear_active_task")
        self.active_task = None
        self.pending_task = None

    def clear_pending_question(self):
        self._track("clear_pending_question")
        self.pending_question = None

    def add_commitment(self, text: str, metadata: Optional[Dict[str, Any]] = None):
        self._track("add_commitment")

        clean = self._clean(text)
        if not clean:
            return

        self.commitments.append(
            {
                "text": clean,
                "metadata": metadata or {},
                "created_at": self._now(),
                "status": "open",
            }
        )

    # =====================================================
    # REFERENCE RESOLUTION
    # =====================================================

    def resolve_reference(self, ref_word: str):
        self._track("resolve_reference")

        ref = self._normalize(ref_word)

        reference_words = {
            "it",
            "this",
            "that",
            "use",
            "close",
            "isko",
            "isse",
            "usko",
            "usse",
            "vo",
            "ye",
            "continue",
            "same",
            "phir",
            "again",
        }

        if ref not in reference_words:
            return None

        if ref in {"continue", "same", "phir", "again"}:
            if self.active_task:
                return {"type": "task", "value": deepcopy(self.active_task)}
            if self.pending_task:
                return {"type": "task", "value": deepcopy(self.pending_task)}

        for kind, value in [
            ("app", self.active_app),
            ("object", self.active_object),
            ("visual_object", self.last_visual_object),
            ("service", self.active_service),
            ("target", self.active_target),
        ]:
            if value:
                return {"type": kind, "value": value}

        if self.entities:
            last_key = list(self.entities.keys())[-1]
            return {"type": "entity", "value": deepcopy(self.entities[last_key])}

        return None

    # =====================================================
    # INTERNAL STATE LOGIC
    # =====================================================

    def _add_turn(
        self,
        speaker: str,
        text: str,
        intent: Optional[str],
        semantic_intent: Optional[str],
        query_type: Optional[str],
        entities: Dict[str, Any],
        input_source: str,
    ):
        turn = {
            "turn_id": self.turn_count,
            "speaker": speaker,
            "text": self._clean(text),
            "intent": intent,
            "semantic_intent": semantic_intent,
            "query_type": query_type,
            "entities": deepcopy(entities or {}),
            "input_source": input_source,
            "created_at": self._now(),
        }

        self.recent_turns.append(turn)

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
            "browser",
            "word",
            "excel",
            "terminal",
            "cmd",
            "powershell",
        }

        for app in app_keywords:
            if app in normalized:
                self.set_active_app(app)
                return

        object_keywords = {
            "file",
            "folder",
            "project",
            "website",
            "code",
            "error",
            "image",
            "photo",
            "document",
            "pdf",
            "zip",
        }

        for obj in object_keywords:
            if obj in normalized:
                self.set_active_object(obj)
                return

    def _detect_topic(
        self,
        text: str,
        semantic_intent: Optional[str] = None,
        query_type: Optional[str] = None,
    ):
        normalized = self._normalize(text)

        if semantic_intent and semantic_intent != "unknown":
            self.active_topic = semantic_intent
            return

        if query_type and query_type not in {"open_query", "unknown", "incomplete"}:
            self.active_topic = query_type
            return

        topic_keywords = {
            "python": "python_learning",
            "portfolio": "portfolio_website",
            "website": "website_project",
            "code": "coding",
            "error": "debugging",
            "jarvis": "jarvis_system",
            "memory": "memory",
        }

        for key, topic in topic_keywords.items():
            if key in normalized:
                self.active_topic = topic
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
            "same",
            "again",
            "isko",
            "isse",
            "usko",
            "usse",
            "vo",
            "ye",
        }

        if normalized in incomplete_words:
            self.pending_question = normalized
            self.pending_questions.append(
                {
                    "text": normalized,
                    "created_at": self._now(),
                    "reason": "reference_needs_resolution",
                }
            )

    def _merge_context(self, context: Dict[str, Any]):
        self._track("_merge_context")

        if not isinstance(context, dict):
            return

        for key, value in context.items():
            self.shared_context[key] = deepcopy(value)

            if key in {"entities", "entity"} and isinstance(value, dict):
                self._merge_entities(value, source="context")

    def _merge_entities(self, entities: Dict[str, Any], source: str = "unknown"):
        if not isinstance(entities, dict):
            return

        for key, value in entities.items():
            if value in {None, "", []}:
                continue

            self._set_entity(str(key), value, {"source": source})

    def _set_entity(
        self, key: str, value: Any, metadata: Optional[Dict[str, Any]] = None
    ):
        entity_key = self._normalize(key) or str(key)

        self.entities[entity_key] = {
            "key": entity_key,
            "value": deepcopy(value),
            "metadata": metadata or {},
            "updated_at": self._now(),
        }

    def _important_entities(self) -> List[Dict[str, Any]]:
        items = list(self.entities.values())
        return deepcopy(items[-10:])

    def _refresh_rolling_summary(self):
        """
        Lightweight local rolling summary.
        Future upgrade: response_generator/local LLM can compress this better.
        """
        turns = list(self.recent_turns)

        if not turns:
            self.rolling_summary = ""
            return

        user_turns = [t for t in turns if t.get("speaker") == "user"]
        last_user = user_turns[-1]["text"] if user_turns else ""

        parts = []

        if self.active_topic:
            parts.append(f"Active topic: {self.active_topic}")

        if self.active_task:
            goal = self.active_task.get("goal") or self.active_task.get("task_id")
            parts.append(f"Active task: {goal}")

        if self.active_target:
            parts.append(f"Active target: {self.active_target}")

        if last_user:
            parts.append(f"Last user input: {last_user}")

        if self.pending_question:
            parts.append(f"Pending reference: {self.pending_question}")

        self.rolling_summary = " | ".join(parts)

    # =====================================================
    # RESET
    # =====================================================

    def reset(self):
        self._track("reset")

        now = self._now()

        self.created_at = now
        self.updated_at = now
        self.turn_count = 0

        self.last_user_input = None
        self.last_response = None
        self.last_intent = None
        self.last_semantic_intent = None
        self.last_query_type = None
        self.last_mode = None
        self.last_input_source = None

        self.active_topic = None
        self.active_target = None
        self.active_app = None
        self.active_object = None
        self.active_service = None

        self.active_task = None
        self.pending_task = None
        self.pending_question = None
        self.pending_questions = []
        self.commitments = []

        self.last_visual_object = None
        self.last_screen_context = {}

        self.context_flags = {}
        self.shared_context = {}
        self.entities = {}

        self.recent_turns = deque(maxlen=self.max_recent_turns)
        self.rolling_summary = ""

    # =====================================================
    # UTILITIES
    # =====================================================

    def _clean(self, text: Any) -> str:
        return " ".join(str(text or "").strip().split())

    def _normalize(self, text: Any) -> str:
        return self._clean(text).lower()

    def _now(self) -> str:
        return datetime.now().isoformat()

    def _track(self, function: str, success: bool = True, error: Optional[str] = None):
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
