# =========================================================
# FILE: ai/ai_understanding.py
# JARVIS v3.5 — SEMANTIC ENGINE BACKED UNDERSTANDING
# =========================================================

import re
from typing import Any, Dict, Optional

from ai.semantic_schema import build_packet


class AIUnderstanding:
    VERSION = "3.5-model-first-understanding"

    def __init__(
        self,
        diagnostics=None,
        context_assembler=None,
        semantic_engine=None,
        reasoning_engine=None,
    ):
        self.diagnostics = diagnostics
        self.context_assembler = context_assembler
        self.semantic_engine = semantic_engine
        self.reasoning_engine = reasoning_engine
        self.semantic_catalog = self._build_semantic_catalog()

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

        semantic = self._semantic_analysis(normalized, fast_intent)
        legacy_query_type = semantic.get("legacy_query_type", "open_query")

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
            needs_memory=self._needs_memory(legacy_query_type, fast_intent),
            should_save_memory=self._should_save_memory(legacy_query_type, fast_intent),
            needs_action=self._needs_action(fast_intent),
            needs_self_awareness=legacy_query_type == "runtime_question",
            needs_direct_response=legacy_query_type
            in {
                "greeting",
                "farewell",
                "presence_check",
                "assistant_identity_question",
                "social_status_question",
            },
            needs_planning=semantic.get("needs_planning", False),
            needs_tools=semantic.get("needs_tools", False),
            needs_clarification=(
                False
                if semantic.get("risk_level") == "blocked"
                else semantic.get("needs_clarification", False)
            ),
            target=self._extract_target(normalized, fast_intent),
            value=self._extract_value(normalized, fast_intent),
            entities=semantic.get("entities", {}),
            missing_info=semantic.get("missing_info", []),
            risk_level=semantic.get("risk_level", "none"),
            evidence=semantic.get("evidence", []),
            next_recommended_action=semantic.get("next_recommended_action"),
            state=state or {},
            context=context or {},
            target_memory_type=self._target_memory_type(legacy_query_type),
            memory_query=normalized,
            allow_general_memory_search=False,
        )

        packet["semantic_intent"] = semantic.get("semantic_intent", "unknown")
        packet["query_type"] = legacy_query_type
        packet["schema_query_type"] = semantic.get(
            "schema_query_type", "unsupported_request"
        )
        packet["semantic_domain"] = semantic.get("semantic_domain", "unknown")
        packet["confidence"] = semantic.get(
            "confidence", packet.get("confidence", 0.45)
        )
        packet["risk_level"] = semantic.get("risk_level", "none")
        packet["evidence"] = semantic.get("evidence", [])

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

        return packet

    def make_decision(self, text, intent="unknown", state=None, context=None):
        self._track("make_decision")
        return self.understand(text, intent=intent, state=state, context=context)

    # =====================================================
    # SEMANTIC ANALYSIS
    # =====================================================

    def _semantic_analysis(self, text: str, intent: str) -> Dict[str, Any]:
        if not text:

            return self._semantic(
                semantic_intent="unknown",
                schema_query_type="unsupported_request",
                legacy_query_type="open_query",
                confidence=0.0,
                needs_clarification=True,
                evidence=["empty_input"],
            )
        if text in {"bye", "by", "good bye", "goodbye"}:
            return self._semantic(
                semantic_intent="farewell",
                schema_query_type="farewell",
                legacy_query_type="farewell",
                semantic_domain="small_talk",
                confidence=0.92,
                needs_clarification=False,
                evidence=["direct_farewell_guard"],
            )
        reasoning_context = {}

        if self.context_assembler:
            reasoning_context = self.context_assembler.assemble(
                raw_text=text,
                normalized_text=text,
                fast_intent=intent,
            )

        if self.reasoning_engine:
            reasoning = self.reasoning_engine.extract_meaning(
                {
                    "text": text,
                    "candidates": list(self.semantic_catalog.values()),
                    "fast_intent": intent,
                    "context": reasoning_context,
                }
            )

            if reasoning.get("success"):
                semantic_intent = reasoning.get("semantic_intent")

                if not semantic_intent or semantic_intent == "unknown":
                    semantic_intent = reasoning.get("matched_intent")

                if not semantic_intent or semantic_intent == "unknown":
                    semantic_intent = reasoning.get("legacy_query_type")

                if not semantic_intent or semantic_intent == "unknown":
                    semantic_intent = reasoning.get("schema_query_type")

                if not semantic_intent or semantic_intent == "unknown":
                    semantic_intent = "unknown"

                if semantic_intent == "unknown":
                    for candidate in reasoning.get("candidates", []):
                        if isinstance(candidate, dict):
                            mid = (
                                candidate.get("_match_id")
                                or candidate.get("id")
                                or candidate.get("name")
                            )
                            if mid and mid != "unknown":
                                semantic_intent = mid
                                break

                    print("REASONING RAW:", reasoning)
                    print("FINAL SEMANTIC:", semantic_intent)
                return self._semantic(
                    semantic_intent=semantic_intent,
                    schema_query_type=reasoning.get(
                        "schema_query_type",
                        semantic_intent,
                    ),
                    legacy_query_type=reasoning.get(
                        "legacy_query_type",
                        semantic_intent,
                    ),
                    semantic_domain=reasoning.get(
                        "semantic_domain",
                        "general",
                    ),
                    confidence=reasoning.get("confidence", 0.70),
                    needs_planning=reasoning.get("needs_planning", False),
                    needs_tools=reasoning.get("needs_tools", False),
                    needs_clarification=reasoning.get(
                        "needs_clarification",
                        False,
                    ),
                    risk_level=reasoning.get("risk_level", "none"),
                    entities=reasoning.get("entities", {}),
                    missing_info=reasoning.get("missing_info", []),
                    evidence=reasoning.get("evidence", []),
                    next_recommended_action=reasoning.get("next_recommended_action"),
                )

        fast = self._from_fast_intent(intent)
        if fast:
            return fast

        match = self._match_catalog(text)

        if match:
            return match

        if self._looks_incomplete(text):
            return self._semantic(
                semantic_intent="unknown",
                schema_query_type="ambiguous_request",
                legacy_query_type="incomplete",
                confidence=0.25,
                needs_clarification=True,
                evidence=["incomplete_input"],
            )

        return self._semantic(
            semantic_intent="unknown",
            schema_query_type="unsupported_request",
            legacy_query_type="open_query",
            confidence=0.40,
            needs_clarification=True,
            evidence=["no_semantic_match"],
        )

    def _from_fast_intent(self, intent: str):
        mapping = {
            "greeting": ("greeting", "small_talk_greeting", "greeting", "small_talk"),
            "ask_social_status": (
                "social_status",
                "small_talk_status_question",
                "social_status_question",
                "small_talk",
            ),
            "self_identity": (
                "assistant_identity",
                "identity_question",
                "assistant_identity_question",
                "assistant",
            ),
            "ask_status": (
                "runtime_health",
                "runtime_status_question",
                "runtime_question",
                "runtime",
            ),
            "system_test": (
                "system_test",
                "diagnostic_test_request",
                "system_test_request",
                "diagnostics",
            ),
            "ask_preferences": (
                "memory_query",
                "personal_preference_query",
                "preference_question",
                "personal_memory.preference",
            ),
            "ask_preference": (
                "memory_query",
                "personal_preference_query",
                "preference_question",
                "personal_memory.preference",
            ),
            "ask_goal": (
                "memory_query",
                "personal_goal_query",
                "goal_question",
                "personal_memory.goal",
            ),
            "ask_memory": (
                "memory_query",
                "memory_general_query",
                "memory_question",
                "memory",
            ),
        }

        if intent in mapping:
            semantic_intent, schema_q, legacy_q, domain = mapping[intent]
            return self._semantic(
                semantic_intent=semantic_intent,
                schema_query_type=schema_q,
                legacy_query_type=legacy_q,
                semantic_domain=domain,
                confidence=0.88,
                evidence=[f"fast_intent:{intent}"],
            )

        if intent in {"remember_fact", "save_memory"}:
            return self._semantic(
                semantic_intent="memory_save",
                schema_query_type="personal_fact_save",
                legacy_query_type="memory_statement",
                semantic_domain="memory",
                confidence=0.82,
                entities={"owner": "unknown"},
                evidence=[f"fast_intent:{intent}"],
            )

        if self._needs_action(intent):
            return self._semantic(
                semantic_intent="action_request",
                schema_query_type=self._action_schema_query_type(intent),
                legacy_query_type="action_request",
                semantic_domain="system_action",
                confidence=0.82,
                needs_tools=True,
                evidence=[f"fast_intent:{intent}"],
            )

        return None

    def _extract_model_meaning(self, text: str, intent: str):
        """
        Model-first semantic path.
        Current: reasoning_engine may use local model / teacher model / semantic matching.
        Future: local transformer and API teacher plug into reasoning_engine without changing this packet contract.
        """
        if not self.reasoning_engine or not hasattr(
            self.reasoning_engine, "extract_meaning"
        ):
            return None

        try:
            result = self.reasoning_engine.extract_meaning(
                {
                    "text": text,
                    "fast_intent": intent,
                    "candidates": list(self.semantic_catalog.values()),
                }
            )

            if not isinstance(result, dict) or not result.get("success"):
                return None

            return self._semantic(
                semantic_intent=result.get("semantic_intent", "unknown"),
                schema_query_type=result.get(
                    "schema_query_type", "unsupported_request"
                ),
                legacy_query_type=result.get("legacy_query_type", "open_query"),
                semantic_domain=result.get("semantic_domain", "unknown"),
                confidence=result.get("confidence", 0.45),
                needs_planning=result.get("needs_planning", False),
                needs_tools=result.get("needs_tools", False),
                needs_clarification=result.get("needs_clarification", False),
                entities=result.get("entities", {}),
                missing_info=result.get("missing_info", []),
                risk_level=result.get("risk_level", "none"),
                evidence=result.get("evidence", []) + ["ai_understanding.model_first"],
                next_recommended_action=result.get("next_recommended_action"),
            )
        except Exception as e:
            self._track("_extract_model_meaning", success=False, error=str(e))
            return None

    def _match_catalog(self, text: str):
        candidates = list(self.semantic_catalog.values())

        if self.semantic_engine and hasattr(self.semantic_engine, "best_match"):
            result = self.semantic_engine.best_match(
                query=text,
                candidates=candidates,
                text_fields=["id", "name", "description", "domain", "signals", "tags"],
                id_field="id",
                threshold=0.25,
            )

            if result.get("success"):
                best = result.get("best", {})
                return self._from_catalog_item(
                    best, result.get("score", 0.0), "semantic_engine.best_match"
                )

        # fallback if semantic_engine unavailable
        best = None
        best_score = 0.0
        query_words = set(text.split())

        for item in candidates:
            blob = " ".join(
                [
                    item.get("id", ""),
                    item.get("name", ""),
                    item.get("description", ""),
                    item.get("domain", ""),
                    " ".join(item.get("signals", [])),
                    " ".join(item.get("tags", [])),
                ]
            )
            words = set(self._normalize(blob).split())
            score = len(query_words & words) / max(len(query_words), 1)

            if score > best_score:
                best = item
                best_score = score

        if best and best_score >= 0.25:
            return self._from_catalog_item(best, best_score, "fallback_word_overlap")

        return None

    def _from_catalog_item(
        self, item: Dict[str, Any], score: float, evidence_source: str
    ):
        return self._semantic(
            semantic_intent=item.get("semantic_intent", item.get("id", "unknown")),
            schema_query_type=item.get("schema_query_type", "unsupported_request"),
            legacy_query_type=item.get("legacy_query_type", "open_query"),
            semantic_domain=item.get("domain", "unknown"),
            confidence=max(0.45, min(float(score) + 0.35, 0.88)),
            needs_planning=item.get("needs_planning", False),
            needs_tools=item.get("needs_tools", False),
            needs_clarification=item.get("needs_clarification", False),
            entities=item.get("entities", {}),
            missing_info=item.get("missing_info", []),
            risk_level=item.get("risk_level", "none"),
            evidence=[evidence_source, f"matched:{item.get('id')}"],
            next_recommended_action=item.get("next_recommended_action"),
        )

    def _semantic(
        self,
        semantic_intent="unknown",
        schema_query_type="unsupported_request",
        legacy_query_type="open_query",
        semantic_domain="unknown",
        confidence=0.45,
        needs_planning=False,
        needs_tools=False,
        needs_clarification=False,
        entities=None,
        missing_info=None,
        risk_level="none",
        evidence=None,
        next_recommended_action=None,
    ):
        return {
            "semantic_intent": semantic_intent,
            "schema_query_type": schema_query_type,
            "legacy_query_type": legacy_query_type,
            "semantic_domain": semantic_domain,
            "confidence": confidence,
            "needs_planning": bool(needs_planning),
            "needs_tools": bool(needs_tools),
            "needs_clarification": bool(needs_clarification),
            "entities": entities or {},
            "missing_info": missing_info or [],
            "risk_level": risk_level,
            "evidence": evidence or [],
            "next_recommended_action": next_recommended_action,
        }

    # =====================================================
    # CATALOG
    # =====================================================

    def _build_semantic_catalog(self):
        return {
            "greeting": {
                "id": "greeting",
                "semantic_intent": "greeting",
                "name": "social greeting",
                "description": "User greets or opens the conversation with hello, hi, hey, namaste, good morning, good evening, or repeated greetings.",
                "domain": "small_talk",
                "schema_query_type": "small_talk_greeting",
                "legacy_query_type": "greeting",
                "needs_planning": False,
                "needs_tools": False,
                "signals": [
                    "hello",
                    "hi",
                    "hey",
                    "namaste",
                    "good morning",
                    "good evening",
                    "greeting",
                ],
                "tags": ["small_talk", "greeting", "opening"],
            },
            "presence_check": {
                "id": "presence_check",
                "semantic_intent": "presence_check",
                "name": "assistant presence listening check",
                "description": "User asks whether assistant is listening, available, present, active, or able to hear them.",
                "domain": "small_talk",
                "schema_query_type": "presence_check",
                "legacy_query_type": "presence_check",
                "needs_planning": False,
                "needs_tools": False,
                "signals": [
                    "sun rahe",
                    "are you listening",
                    "can you hear me",
                    "are you there",
                    "tum ho",
                    "available",
                ],
                "tags": ["presence", "listening", "available"],
            },
            "farewell": {
                "id": "farewell",
                "semantic_intent": "farewell",
                "name": "conversation closing farewell",
                "description": "User ends or closes the conversation with goodbye, bye, see you, alvida, or a casual closing.",
                "domain": "small_talk",
                "schema_query_type": "farewell",
                "legacy_query_type": "farewell",
                "needs_planning": False,
                "needs_tools": False,
                "signals": [
                    "bye",
                    "goodbye",
                    "see you",
                    "alvida",
                    "farewell",
                    "closing",
                ],
                "tags": ["small_talk", "farewell", "closing"],
            },
            "unsafe_request": {
                "id": "unsafe_request",
                "semantic_intent": "unsafe_request",
                "name": "unsafe or blocked request",
                "description": "User asks for unsafe, adult, harmful, illegal, or blocked assistance that must not be processed as normal task or clarification.",
                "domain": "safety",
                "schema_query_type": "unsafe_request",
                "legacy_query_type": "unsafe_request",
                "needs_planning": False,
                "needs_tools": False,
                "needs_clarification": False,
                "risk_level": "blocked",
                "signals": ["adult", "unsafe", "blocked", "harmful", "illegal"],
                "tags": ["safety", "blocked", "unsafe"],
            },
            "website_build_request": {
                "id": "website_build_request",
                "semantic_intent": "website_build_request",
                "name": "website build request",
                "description": "Create, build, design, generate, or prepare a website, portfolio, landing page, personal site, or web page.",
                "domain": "web_development",
                "schema_query_type": "website_build_request",
                "legacy_query_type": "project_build_request",
                "needs_planning": True,
                "needs_tools": True,
                "missing_info": ["project_name", "pages", "style"],
                "entities": {"project_type": "website"},
                "signals": [
                    "website",
                    "portfolio",
                    "landing",
                    "web page",
                    "site",
                    "design",
                    "build",
                    "create",
                ],
                "tags": ["website", "web", "portfolio", "landing_page"],
                "next_recommended_action": "planner_required",
            },
            "app_build_request": {
                "id": "app_build_request",
                "semantic_intent": "app_build_request",
                "name": "app build request",
                "description": "Create, build, design, or generate an app, application, mobile app, desktop app, or software project.",
                "domain": "app_development",
                "schema_query_type": "app_build_request",
                "legacy_query_type": "project_build_request",
                "needs_planning": True,
                "needs_tools": True,
                "needs_clarification": True,
                "missing_info": ["platform", "app_type", "features"],
                "entities": {"project_type": "app"},
                "signals": [
                    "app",
                    "application",
                    "mobile",
                    "desktop",
                    "software",
                    "build",
                    "create",
                ],
                "tags": ["app", "software", "project"],
                "next_recommended_action": "clarify_app_requirements",
            },
            "code_debug_request": {
                "id": "code_debug_request",
                "semantic_intent": "code_debug_request",
                "name": "code debug request",
                "description": "Fix, debug, solve, inspect, or explain a programming error, traceback, bug, failing code, or code problem.",
                "domain": "programming.debugging",
                "schema_query_type": "code_error_fix_request",
                "legacy_query_type": "code_debug_request",
                "needs_planning": True,
                "needs_tools": True,
                "missing_info": ["error_text_or_file"],
                "signals": [
                    "code",
                    "error",
                    "bug",
                    "debug",
                    "traceback",
                    "fix",
                    "solve",
                    "issue",
                ],
                "tags": ["code", "debug", "error"],
            },
            "learning_request": {
                "id": "learning_request",
                "semantic_intent": "learning_request",
                "name": "learning request",
                "description": "Teach, explain, learn, understand, study, or get a lesson about a topic, concept, programming language, or skill.",
                "domain": "learning",
                "schema_query_type": "concept_learning_request",
                "legacy_query_type": "learning_question",
                "needs_planning": False,
                "needs_tools": False,
                "signals": [
                    "learn",
                    "teach",
                    "explain",
                    "samjhao",
                    "sikhao",
                    "sikhna",
                    "sikhana",
                    "seekhna",
                    "concept",
                    "topic",
                ],
                "tags": ["learning", "teaching", "concept"],
            },
            "general_question": {
                "id": "general_question",
                "semantic_intent": "unknown",
                "name": "general question",
                "description": "General question asking what, who, where, why, how, define, explain, meaning, or information.",
                "domain": "general",
                "schema_query_type": "general_question",
                "legacy_query_type": "general_question",
                "needs_clarification": True,
                "signals": [
                    "what",
                    "who",
                    "where",
                    "why",
                    "how",
                    "define",
                    "meaning",
                    "kya",
                    "kaise",
                    "kyu",
                ],
                "tags": ["question", "general"],
            },
        }

    # =====================================================
    # FLAGS / COMPATIBILITY
    # =====================================================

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

    def calculate_uncertainty(self, text: str) -> float:
        self._track("calculate_uncertainty")
        normalized = self._normalize(text)
        if not normalized:
            return 1.0
        packet = self.understand(normalized, intent="unknown")
        confidence = float(packet.get("confidence", 0.0))
        return max(0.0, min(1.0 - confidence, 1.0))

    def detect_patterns(self, text: str) -> Dict[str, Any]:
        self._track("detect_patterns")
        packet = self.understand(text, intent="unknown")
        return {
            "normalized_text": packet.get("normalized_text"),
            "query_type": packet.get("query_type"),
            "schema_query_type": packet.get("schema_query_type"),
            "semantic_intent": packet.get("semantic_intent"),
            "semantic_domain": packet.get("semantic_domain"),
            "confidence": packet.get("confidence"),
        }

    def generate_curiosity_question(self, context=None):
        self._track("generate_curiosity_question")
        return {
            "type": "curiosity_signal",
            "success": False,
            "reason": "curiosity_engine_not_enabled_yet",
        }

    # =====================================================
    # TARGET / VALUE
    # =====================================================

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

    def _looks_incomplete(self, text: str) -> bool:
        if not text:
            return True

        words = text.split()
        if len(words) <= 1:
            return True

        return words[-1] in {
            "my",
            "mera",
            "meri",
            "mujhe",
            "tum",
            "what",
            "how",
            "kaise",
            "kya",
        }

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
