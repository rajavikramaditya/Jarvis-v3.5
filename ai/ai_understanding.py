# =========================================================
# FILE: ai/ai_understanding.py
# JARVIS v3.5 — THIN COGNITION PACKET ADAPTER
# =========================================================
#
# CONTRACT:
# - Meaning decide nahi karega.
# - Semantic catalog/matching yahan nahi rahega.
# - ReasoningEngine se meaning_result lega.
# - Usko stable cognition_packet me convert karega.
# =========================================================

import re
from typing import Any, Dict, Optional

from ai.semantic_schema import build_packet
from ai.reasoning_engine import ReasoningEngine


class AIUnderstanding:
    VERSION = "3.5-thin-understanding-adapter"

    def __init__(
        self,
        diagnostics=None,
        semantic_engine=None,
        reasoning_engine=None,
        context_assembler=None,
        conversation_state=None,
    ):
        self.diagnostics = diagnostics
        self.semantic_engine = semantic_engine
        self.reasoning_engine = reasoning_engine or ReasoningEngine(
            diagnostics=diagnostics,
            semantic_engine=semantic_engine,
        )
        self.context_assembler = context_assembler
        self.conversation_state = conversation_state

    def _resolve_conversation_reference(self, text):
        if not self.conversation_state:
            return None

        try:
            return self.conversation_state.resolve_reference(text)
        except Exception:
            return None

    def understand(
        self,
        raw_text: str,
        intent: str = "unknown",
        input_source: str = "text",
        state: Optional[Dict[str, Any]] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        self._track("understand")

        text = str(raw_text or "").strip()
        normalized = self._normalize(text)
        fast_intent = str(intent or "unknown").lower().strip()

        reasoning_context = context or {}
        if self.context_assembler:
            try:
                reasoning_context = self.context_assembler.assemble(
                    raw_text=text,
                    normalized_text=normalized,
                    fast_intent=fast_intent,
                )
            except Exception as e:
                self._track("context_assembler", success=False, error=str(e))

        reference = self._resolve_conversation_reference(normalized)

        pending_task = (state or {}).get("pending_task")
        continuation_markers = {
            "website",
            "portfolio",
            "landing",
            "dark",
            "light",
            "theme",
            "home",
            "about",
            "contact",
            "pricing",
            "blog",
            "dashboard",
            "admin",
            "react",
            "python",
        }

        looks_like_requirement_answer = any(
            token in normalized.lower().split() for token in continuation_markers
        )

        if (
            pending_task
            and not reference
            and fast_intent == "unknown"
            and looks_like_requirement_answer
        ):
            semantic = {
                "semantic_intent": self._infer_task_intent(
                    pending_task.get("goal") or pending_task.get("query_type")
                ),
                "schema_query_type": "task_continuation",
                "legacy_query_type": "task_continuation",
                "semantic_domain": "conversation_continuity",
                "confidence": 0.88,
                "needs_planning": True,
                "needs_tools": False,
                "needs_clarification": False,
                "entities": {
                    "continued_task": pending_task,
                    "requirement_answer": normalized,
                },
                "missing_info": [],
                "risk_level": "none",
                "evidence": ["pending_task_requirement_answer"],
                "next_recommended_action": "update_active_task_requirements",
            }

        elif reference:
            ref_type = reference.get("type")
            ref_value = reference.get("value")

            if ref_type == "task" and isinstance(ref_value, dict):
                goal = ref_value.get("goal") or ref_value.get("task_id") or ""

                semantic = {
                    "semantic_intent": self._infer_task_intent(goal),
                    "schema_query_type": "task_continuation",
                    "legacy_query_type": "task_continuation",
                    "semantic_domain": "conversation_continuity",
                    "confidence": 0.95,
                    "needs_planning": True,
                    "needs_tools": False,
                    "needs_clarification": False,
                    "entities": {
                        "continued_task": ref_value,
                    },
                    "missing_info": [],
                    "risk_level": "none",
                    "evidence": ["conversation_state_reference"],
                    "next_recommended_action": "continue_active_task",
                }
            else:
                semantic = {
                    "semantic_intent": "reference_resolution",
                    "schema_query_type": "reference_resolution",
                    "legacy_query_type": "reference_resolution",
                    "semantic_domain": "conversation_continuity",
                    "confidence": 0.90,
                    "needs_planning": False,
                    "needs_tools": False,
                    "needs_clarification": False,
                    "entities": {
                        "reference": reference,
                    },
                    "missing_info": [],
                    "risk_level": "none",
                    "evidence": ["conversation_state_reference"],
                    "next_recommended_action": "use_resolved_reference",
                }
        else:
            semantic = self._extract_meaning(
                normalized=normalized,
                fast_intent=fast_intent,
                context=reasoning_context,
            )

        legacy_query_type = semantic.get("legacy_query_type", "open_query")

        route_flags = self._derive_route_flags(
            query_type=legacy_query_type,
            fast_intent=fast_intent,
            semantic=semantic,
            direct_response_types={
                "greeting",
                "farewell",
                "presence_check",
                "assistant_identity_question",
                "social_status_question",
            },
        )

        packet = build_packet(
            raw_text=text,
            processed_text=normalized,
            normalized_text=normalized,
            fast_intent=fast_intent,
            intent=fast_intent,
            semantic_intent=semantic.get("semantic_intent", "unknown"),
            query_type=legacy_query_type,
            schema_query_type=semantic.get("schema_query_type", "unsupported_request"),
            semantic_domain=semantic.get("semantic_domain", "unknown"),
            confidence=semantic.get("confidence", 0.45),
            target=self._extract_target(normalized, fast_intent),
            value=self._extract_value(normalized, fast_intent),
            entities=semantic.get("entities", {}),
            missing_info=semantic.get("missing_info", []),
            risk_level=semantic.get("risk_level", "none"),
            evidence=semantic.get("evidence", []),
            next_recommended_action=semantic.get("next_recommended_action"),
            state=state or {},
            context=reasoning_context,
            target_memory_type=self._target_memory_type(legacy_query_type),
            memory_query=normalized,
            allow_general_memory_search=False,
            **route_flags,
        )

        # Old pipeline compatibility: tests/orchestrator use legacy query_type.
        packet["semantic_intent"] = semantic.get(
            "semantic_intent", packet.get("semantic_intent", "unknown")
        )
        packet["query_type"] = legacy_query_type
        packet["schema_query_type"] = semantic.get(
            "schema_query_type", packet.get("schema_query_type", "unsupported_request")
        )
        packet["semantic_domain"] = semantic.get(
            "semantic_domain", packet.get("semantic_domain", "unknown")
        )
        packet["confidence"] = semantic.get(
            "confidence", packet.get("confidence", 0.45)
        )
        packet["risk_level"] = semantic.get(
            "risk_level", packet.get("risk_level", "none")
        )
        packet["evidence"] = semantic.get("evidence", packet.get("evidence", []))
        packet["reasoning_result"] = semantic.get("reasoning_result", {})
        packet["answer_source"] = semantic.get("answer_source", "none")
        packet["knowledge_used"] = semantic.get("knowledge_used", [])
        packet["learning_result"] = semantic.get("learning_result", {})
        packet["answer"] = semantic.get("answer", "")
        # Contract repair guard: cognition_packet should never say unknown if
        # query_type/schema_query_type is already meaningful.
        if packet.get("semantic_intent") in {None, "", "unknown"}:
            if packet.get("query_type") not in {
                None,
                "",
                "unknown",
                "open_query",
                "incomplete",
            }:
                packet["semantic_intent"] = packet.get("query_type")
            elif packet.get("schema_query_type") not in {
                None,
                "",
                "unknown",
                "unsupported_request",
                "ambiguous_request",
            }:
                packet["semantic_intent"] = packet.get("schema_query_type")

        print(
            f"DEBUG understand RETURN packet: intent={packet.get('semantic_intent')} query_type={packet.get('query_type')} confidence={packet.get('confidence')}"
        )
        return packet

    def build_fast_packet(
        self, raw_text, intent, input_source="text", state=None, context=None
    ):
        """Build a cognition_packet for trusted fast intents.

        Ownership note:
        - Orchestrator may choose the fast path.
        - Meaning/packet construction still belongs to AIUnderstanding.
        """
        text = str(raw_text or "").strip()
        normalized = self._normalize(text)
        fast_intent = str(intent or "unknown").lower().strip()

        mapping = {
            "greeting": ("greeting", "greeting", "social", True),
            "farewell": ("farewell", "farewell", "social", True),
            "ask_social_status": (
                "social_status",
                "social_status_question",
                "social",
                True,
            ),
            "self_identity": (
                "assistant_identity",
                "assistant_identity_question",
                "identity",
                True,
            ),
            "ask_status": (
                "runtime_health",
                "runtime_question",
                "runtime",
                False,
            ),
            "system_test": (
                "system_test",
                "system_test_request",
                "diagnostics",
                False,
            ),
            "shutdown": (
                "action_request",
                "action_request",
                "device_control",
                False,
            ),
            "ask_preferences": (
                "memory_query",
                "preference_question",
                "memory",
                False,
            ),
        }

        semantic_intent, query_type, semantic_domain, direct = mapping.get(
            fast_intent,
            ("unknown", "open_query", "unknown", False),
        )

        route_flags = self._derive_route_flags(
            query_type=query_type,
            fast_intent=fast_intent,
            semantic={
                "needs_planning": False,
                "needs_tools": self._needs_action(fast_intent),
                "needs_clarification": semantic_intent == "unknown",
                "risk_level": "none",
            },
            direct_response_types={query_type} if direct else set(),
        )

        semantic_intent, query_type, semantic_domain, direct = mapping.get(
            fast_intent,
            ("unknown", "open_query", "unknown", False),
        )

        return build_packet(
            raw_text=text,
            processed_text=normalized,
            normalized_text=normalized,
            fast_intent=fast_intent,
            intent=fast_intent,
            semantic_intent=semantic_intent,
            query_type=query_type,
            schema_query_type=query_type,
            semantic_domain=semantic_domain,
            confidence=0.90 if semantic_intent != "unknown" else 0.40,
            **route_flags,
            target=self._extract_target(normalized, fast_intent),
            value=self._extract_value(normalized, fast_intent),
            entities={},
            missing_info=[],
            risk_level="none",
            evidence=["fast_intent_trusted"],
            next_recommended_action=None,
            state=state or {},
            context=context or {},
            target_memory_type=self._target_memory_type(query_type),
            memory_query=normalized,
            allow_general_memory_search=False,
        )

    def make_decision(self, text, intent="unknown", state=None, context=None):
        return self.understand(
            raw_text=text,
            intent=intent,
            state=state or {},
            context=context or {},
        )

    def _extract_meaning(self, normalized, fast_intent, context=None):
        if not normalized:
            return {
                "semantic_intent": "unknown",
                "schema_query_type": "unsupported_request",
                "legacy_query_type": "open_query",
                "semantic_domain": "unknown",
                "confidence": 0.0,
                "needs_clarification": True,
                "evidence": ["empty_input"],
            }

        if not self.reasoning_engine:
            return {
                "semantic_intent": "unknown",
                "schema_query_type": "unsupported_request",
                "legacy_query_type": "open_query",
                "semantic_domain": "unknown",
                "confidence": 0.25,
                "needs_clarification": True,
                "evidence": ["reasoning_engine_missing"],
            }

        try:
            reasoning = self.reasoning_engine.reason(
                {
                    "text": normalized,
                    "fast_intent": fast_intent,
                    "context": context or {},
                }
            )
            print(
                f"DEBUG _extract_meaning reasoning from reason(): type={reasoning.get('type')} success={reasoning.get('success')} intent={reasoning.get('meaning', {}).get('semantic_intent')}"
            )
            result = reasoning.get("meaning") if isinstance(reasoning, dict) else None
        except Exception as e:
            self._track("reasoning_engine.reason", success=False, error=str(e))
            reasoning = None
            result = None

        if isinstance(result, dict) and result.get("success"):
            return {
                "semantic_intent": result.get("semantic_intent", "unknown"),
                "schema_query_type": result.get(
                    "schema_query_type", "unsupported_request"
                ),
                "legacy_query_type": result.get("legacy_query_type", "open_query"),
                "semantic_domain": result.get("semantic_domain", "unknown"),
                "confidence": result.get("confidence", 0.45),
                "needs_planning": result.get("needs_planning", False),
                "needs_tools": result.get("needs_tools", False),
                "needs_clarification": result.get("needs_clarification", False),
                "entities": result.get("entities", {}),
                "missing_info": result.get("missing_info", []),
                "risk_level": result.get("risk_level", "none"),
                "evidence": result.get("evidence", []),
                "next_recommended_action": result.get("next_recommended_action"),
                "reasoning_result": reasoning or {},
                "answer_source": (reasoning or {}).get("answer_source", "none"),
                "knowledge_used": (reasoning or {}).get("knowledge_used", []),
                "learning_result": (reasoning or {}).get("learning_result", {}),
                "answer": (reasoning or {}).get("answer", ""),
            }

        if isinstance(reasoning, dict):
            meaning = reasoning.get("meaning") or {}

            if meaning:
                return {
                    "semantic_intent": meaning.get("semantic_intent", "unknown"),
                    "schema_query_type": meaning.get(
                        "schema_query_type", "unsupported_request"
                    ),
                    "legacy_query_type": meaning.get("legacy_query_type", "open_query"),
                    "semantic_domain": meaning.get("semantic_domain", "unknown"),
                    "confidence": meaning.get("confidence", 0.45),
                    "needs_planning": meaning.get("needs_planning", False),
                    "needs_tools": meaning.get("needs_tools", False),
                    "needs_clarification": False,
                    "entities": meaning.get("entities", {}),
                    "missing_info": meaning.get("missing_info", []),
                    "risk_level": meaning.get("risk_level", "none"),
                    "evidence": meaning.get("evidence", []),
                    "next_recommended_action": meaning.get("next_recommended_action"),
                    "reasoning_result": reasoning,
                    "answer_source": reasoning.get("answer_source", "none"),
                    "knowledge_used": reasoning.get("knowledge_used", []),
                    "learning_result": reasoning.get("learning_result", {}),
                    "answer": reasoning.get("answer", ""),
                }

        return {
            "semantic_intent": "unknown",
            "schema_query_type": "ambiguous_request",
            "legacy_query_type": (
                "incomplete" if len(normalized.split()) <= 2 else "open_query"
            ),
            "semantic_domain": "unknown",
            "confidence": 0.25 if len(normalized.split()) <= 2 else 0.40,
            "needs_clarification": True,
            "evidence": ["meaning_not_resolved"],
        }

    def _derive_route_flags(
        self, query_type, fast_intent, semantic=None, direct_response_types=None
    ):
        semantic = semantic or {}
        direct_response_types = set(direct_response_types or set())

        return {
            "needs_memory": self._needs_memory(query_type, fast_intent),
            "should_save_memory": self._should_save_memory(query_type, fast_intent),
            "needs_action": self._needs_action(fast_intent),
            "needs_self_awareness": query_type == "runtime_question",
            "needs_direct_response": query_type in direct_response_types,
            "needs_planning": bool(semantic.get("needs_planning", False)),
            "needs_tools": bool(
                semantic.get("needs_tools", False) or self._needs_action(fast_intent)
            ),
            "needs_clarification": (
                False
                if semantic.get("risk_level") == "blocked"
                else bool(semantic.get("needs_clarification", False))
            ),
        }

    def _target_memory_type(self, query_type: str):
        if query_type == "preference_question":
            return "preference"
        if query_type == "goal_question":
            return "goal"
        return None

    def _needs_memory(self, query_type: str, intent: str) -> bool:
        return query_type in {
            "preference_question",
            "goal_question",
            "memory_question",
        } or intent in {"ask_memory", "ask_preferences", "ask_goal"}

    def _should_save_memory(self, query_type: str, intent: str) -> bool:
        return query_type == "memory_statement" or intent in {
            "remember_fact",
            "save_memory",
        }

    def _needs_action(self, intent: str) -> bool:
        return intent in {
            "volume_up",
            "volume_down",
            "mute",
            "unmute",
            "set_volume",
            "get_volume",
            "open_app",
            "close_app",
            "shutdown",
            "restart",
            "sleep",
            "play_youtube",
            "weather",
            "google_search",
        }

    def _action_schema_query_type(self, intent: str) -> str:
        if intent == "open_app":
            return "app_open_request"
        if intent == "close_app":
            return "app_close_request"
        if intent in {
            "volume_up",
            "volume_down",
            "mute",
            "unmute",
            "set_volume",
            "get_volume",
        }:
            return "volume_control_request"
        return "device_action_request"

    def _infer_task_intent(self, goal):
        goal = str(goal or "").lower()

        if "website" in goal or "portfolio" in goal:
            return "website_build_request"

        if "python" in goal or "learn" in goal or "seekh" in goal:
            return "learning_request"

        if "code" in goal or "error" in goal or "debug" in goal:
            return "code_debug_request"

        return "task_continuation"

    def _extract_value(self, text: str, intent: str):
        if intent == "set_volume":
            if "full" in text or "max" in text:
                return 100
            if "minimum" in text or "zero" in text:
                return 0

            match = re.search(r"(\d{1,3})", text)
            if match:
                return max(0, min(int(match.group(1)), 100))

        return None

    def _extract_target(self, text: str, intent: str):
        target = str(text or "").strip()

        if intent == "open_app":
            target = re.sub(r"\b(open|start|kholo|khol do|open karo)\b", " ", target)
            return self._normalize(target)

        if intent == "close_app":
            target = re.sub(r"\b(close|band karo|band|close karo)\b", " ", target)
            return self._normalize(target)

        if intent == "play_youtube":
            target = re.sub(
                r"\b(youtube|par|pe|play|chalao|gana|gaana|song)\b", " ", target
            )
            return self._normalize(target)

        return None

    def _normalize(self, text: Any) -> str:
        text = str(text or "").lower().strip()
        text = re.sub(r"[^\w\s]", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    def _track(self, function: str, success: bool = True, error: Optional[str] = None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="ai_understanding",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
