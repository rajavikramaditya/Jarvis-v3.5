# =========================================================
# FILE: ai/reasoning_engine.py
# JARVIS v3.5 — CENTRAL MEANING REASONING ENGINE
# =========================================================
#
# CONTRACT:
# - Direct user I/O nahi
# - Final reply nahi
# - Action execute nahi
# - Memory write nahi
# - User line ko structured semantic meaning me convert karega
# - Semantic catalog, fast-intent mapping, local model and teacher model hooks yahin rahenge
# =========================================================

import json
from datetime import datetime


class ReasoningEngine:
    VERSION = "3.5-central-meaning-engine"

    def __init__(
        self,
        local_llm_provider=None,
        diagnostics=None,
        semantic_engine=None,
        local_model=None,
        teacher_model=None,
        knowledge_base=None,
        learning_engine=None,
    ):
        self.diagnostics = diagnostics
        self.semantic_engine = semantic_engine
        self.local_model = local_model
        self.teacher_model = teacher_model
        self.local_llm_provider = local_llm_provider
        self.knowledge_base = knowledge_base
        self.learning_engine = learning_engine
        self.semantic_catalog = self._build_semantic_catalog()
        print("\nREASONING ENGINE READY")

    # =====================================================
    # PUBLIC API
    # =====================================================
    def reason(self, request):
        self._track("reason")

        if not isinstance(request, dict):
            return self._fail("invalid_reasoning_request")

        meaning = self.extract_meaning(request)

        if not meaning.get("success"):
            result_fail = {
                "type": "reasoning_result",
                "source": "reasoning_engine",
                "success": False,
                "reason": "knowledge_not_found_and_teacher_unavailable",
                "meaning": meaning,
                "answer_source": "none",
                "knowledge_used": [],
                "learning_result": {},
                "needs_teacher": False,
                "needs_clarification": True,
                "confidence": 0.0,
                "created_at": datetime.now().isoformat(),
            }
            print(
                f"DEBUG reason RETURN (fail): extract_meaning success={meaning.get('success')}"
            )
            return result_fail

        text = str(request.get("text") or "").strip()
        semantic_intent = meaning.get("semantic_intent")
        domain = meaning.get("semantic_domain") or "general"

        should_answer_from_knowledge = semantic_intent in {
            "learning_request",
            "general_question",
            "information",
            "definition",
            "unknown",
        }

        if should_answer_from_knowledge and self.knowledge_base:
            kb_result = self.knowledge_base.search(
                query=text,
                domain=None,
                limit=3,
                category="factual_knowledge",
            )

            results = (kb_result.get("data") or {}).get("results") or []
            results = [
                r
                for r in results
                if not str(r.get("topic", "")).startswith("phrase meaning:")
                and r.get("source") != "teacher_feedback_loop"
            ]

            if kb_result.get("success") and results:
                result = {
                    "type": "reasoning_result",
                    "source": "reasoning_engine",
                    "success": True,
                    "reason": "answered_from_local_knowledge",
                    "meaning": meaning,
                    "answer_source": "knowledge_base",
                    "knowledge_used": results,
                    "learning_result": {},
                    "needs_teacher": False,
                    "needs_clarification": False,
                    "confidence": max(0.65, meaning.get("confidence", 0.0)),
                    "created_at": datetime.now().isoformat(),
                }
                print(
                    f"DEBUG reason RETURN (knowledge): intent={meaning.get('semantic_intent')}"
                )
                return result

        teacher_answer = self._ask_teacher_for_answer(text, meaning)

        if teacher_answer.get("success"):
            learning_result = {}

            if self.learning_engine:
                learning_result = self.learning_engine.learn(
                    {
                        "topic": text,
                        "content": teacher_answer.get("content", ""),
                        "domain": domain,
                        "source": teacher_answer.get("source", "teacher_model"),
                        "confidence": 0.65,
                        "tags": [semantic_intent, domain],
                    }
                )

            result = {
                "type": "reasoning_result",
                "source": "reasoning_engine",
                "success": True,
                "reason": "answered_from_teacher",
                "meaning": meaning,
                "answer_source": teacher_answer.get("source", "teacher_model"),
                "knowledge_used": [],
                "learning_result": learning_result,
                "answer": teacher_answer.get("content", ""),
                "needs_teacher": False,
                "needs_clarification": False,
                "confidence": 0.65,
                "created_at": datetime.now().isoformat(),
            }
            print(
                f"DEBUG reason RETURN (teacher): intent={meaning.get('semantic_intent')}"
            )
            return result

        return {
            "type": "reasoning_result",
            "source": "reasoning_engine",
            "success": True,
            "answer_available": False,
            "reason": "knowledge_not_found_and_teacher_unavailable",
            "meaning": meaning,
            "answer_source": "none",
            "knowledge_used": [],
            "learning_result": {},
            "needs_teacher": True,
            "needs_clarification": False,
            "confidence": meaning.get("confidence", 0.0),
            "created_at": datetime.now().isoformat(),
        }

    def extract_meaning(self, request):
        self._track("extract_meaning")

        if not isinstance(request, dict):
            return self._fail("invalid_request")

        text = str(request.get("text") or "").strip()
        fast_intent = str(request.get("fast_intent") or "unknown").lower().strip()
        candidates = request.get("candidates") or list(self.semantic_catalog.values())
        context = request.get("context") or {}

        if not text:
            return self._fail("empty_text")

        # 1. Safety first.
        safety = self._safety_gate(text)
        if safety.get("blocked"):
            return self._result(
                success=True,
                semantic_intent="unsafe_request",
                schema_query_type="unsafe_request",
                legacy_query_type="unsafe_request",
                semantic_domain="safety",
                confidence=0.95,
                needs_clarification=False,
                risk_level="blocked",
                evidence=["reasoning_engine.safety_gate"],
            )

        # 2. Preserve obvious fast intents only.
        fast = self._from_fast_intent(fast_intent)
        if fast.get("success"):
            return fast

        # 3. Context/memory/knowledge recall.
        context_match = self._match_from_context(text, context)
        if context_match.get("success"):
            return context_match

        # 3.5. Learned semantic examples = embedding-based intent matching.
        try:
            learned_match = self._retrieve_learned_semantic_examples(text)
            if learned_match.get("success"):
                return learned_match
        except Exception as e:
            self._track(
                "_retrieve_learned_semantic_examples", success=False, error=str(e)
            )
            # Continue to next layer on failure

        # 4. Cloud/API teacher = primary semantic interpreter for now.
        teacher = self._ask_model(self.teacher_model, request, source="teacher_model")
        if teacher.get("success"):
            semantic_intent = teacher.get("semantic_intent")
            if semantic_intent and semantic_intent != "unknown":
                # Save this as a learned semantic example for future matching
                try:
                    self._save_learned_semantic_example(text, semantic_intent)
                except Exception as e:
                    self._track(
                        "_save_learned_semantic_example", success=False, error=str(e)
                    )
                    # Continue even if saving fails
            print(
                f"DEBUG extract_meaning RETURN teacher: intent={teacher.get('semantic_intent')} success={teacher.get('success')}"
            )
            return teacher

        # 5. Local LLM = optional offline fallback.
        local_llm = self._ask_local_llm_provider(text, fast_intent)
        if local_llm.get("success"):
            return local_llm

        # 6. Semantic engine = fallback, not primary brain.
        semantic = self._semantic_match(text, candidates)
        if semantic.get("success"):
            return semantic

        return self._fail(
            reason="meaning_not_resolved",
            data={
                "local_llm": local_llm,
                "teacher": teacher,
                "semantic_match": semantic,
            },
        )

    def _match_from_context(self, text, context):
        self._track("_match_from_context")

        if not isinstance(context, dict):
            return self._layer_fail("context_missing")

        items = []
        items.extend(context.get("knowledge_context") or [])
        items.extend(context.get("memory_context") or [])

        if not items:
            return self._layer_fail("context_empty")

        query = str(text or "").lower().strip()
        best = None
        best_score = 0.0

        for item in items:
            item_text = self._context_item_text(item)
            if not item_text:
                continue

            score = self._context_overlap(query, item_text)
            if score > best_score:
                best_score = score
                best = item

        if not best or best_score < 0.35:
            return self._layer_fail("context_low_match")

        item_text = self._context_item_text(best)
        semantic_intent = self._infer_semantic_intent_from_context(item_text)

        if not semantic_intent:
            return self._layer_fail("context_no_semantic_intent")

        catalog_item = self.semantic_catalog.get(semantic_intent, {})

        return self._result(
            success=True,
            semantic_intent=semantic_intent,
            schema_query_type=catalog_item.get("schema_query_type", semantic_intent),
            legacy_query_type=catalog_item.get("legacy_query_type", semantic_intent),
            semantic_domain=catalog_item.get("domain", "learned_context"),
            confidence=max(0.72, min(0.92, best_score + 0.45)),
            needs_planning=bool(catalog_item.get("needs_planning", False)),
            needs_tools=bool(catalog_item.get("needs_tools", False)),
            needs_clarification=False,
            entities={"context_match": best},
            missing_info=catalog_item.get("missing_info", []),
            risk_level=catalog_item.get("risk_level", "none"),
            evidence=[
                "reasoning_engine.context_lookup",
                f"context_score:{round(best_score, 4)}",
            ],
            next_recommended_action=catalog_item.get("next_recommended_action"),
        )

    def _context_item_text(self, item):
        if isinstance(item, str):
            return item.lower()

        if isinstance(item, dict):
            parts = []
            for key in ["topic", "content", "summary", "text", "value", "domain"]:
                value = item.get(key)
                if value:
                    parts.append(str(value))
            return " ".join(parts).lower()

        return str(item or "").lower()

    def _context_overlap(self, query, text):
        q = set(str(query or "").lower().split())
        t = set(str(text or "").lower().split())

        if not q or not t:
            return 0.0

        return len(q & t) / max(len(q), 1)

    def _infer_semantic_intent_from_context(self, text):
        text = str(text or "").lower()

        for intent in self.semantic_catalog.keys():
            if intent in text:
                return intent

        return None

    # =====================================================
    # DIRECT / FAST MAPPING
    # =====================================================

    # =====================================================
    # DIRECT / FAST MAPPING
    # =====================================================

    def _from_fast_intent(self, intent):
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
            return self._result(
                success=True,
                semantic_intent=semantic_intent,
                schema_query_type=schema_q,
                legacy_query_type=legacy_q,
                semantic_domain=domain,
                confidence=0.90,
                evidence=[f"fast_intent:{intent}"],
            )

        if intent in {"remember_fact", "save_memory"}:
            return self._result(
                success=True,
                semantic_intent="memory_save",
                schema_query_type="personal_fact_save",
                legacy_query_type="memory_statement",
                semantic_domain="memory",
                confidence=0.82,
                entities={"owner": "unknown"},
                evidence=[f"fast_intent:{intent}"],
            )

        action_intents = {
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
        }
        if intent in action_intents:
            return self._result(
                success=True,
                semantic_intent="action_request",
                schema_query_type="device_action_request",
                legacy_query_type="action_request",
                semantic_domain="system_control",
                confidence=0.90,
                needs_tools=True,
                evidence=[f"fast_intent:{intent}"],
            )

        return {"success": False}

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

    def _retrieve_learned_semantic_examples(self, text):
        """
        Query knowledge base for learned semantic examples using embedding-based search.
        Returns semantic_intent if confidence >= 0.65, else fails.
        """
        self._track("_retrieve_learned_semantic_examples")

        if not self.knowledge_base or not self.semantic_engine:
            return self._layer_fail("semantic_examples_unavailable")

        try:
            # Fetch learned semantic examples from knowledge base
            examples_result = self.knowledge_base.search(
                query=text,
                category="semantic_example",
                limit=20,
            )

            if not examples_result.get("success"):
                return self._layer_fail("semantic_examples_search_failed")

            examples = (examples_result.get("data") or {}).get("results") or []

            if not examples:
                return self._layer_fail("no_learned_examples")

            # Build example candidates with topic → semantic_intent mapping
            # Topic format: "learned_intent:{semantic_intent}:{original_user_text}"
            candidates = [
                {
                    "id": f"learned_{i}",
                    "name": ex.get("topic", ""),
                    "description": ex.get("content", ""),
                    "semantic_intent": (
                        ex.get("topic", "").split(":")[1]
                        if ":" in ex.get("topic", "")
                        else "unknown"
                    ),
                    "domain": ex.get("domain", "learned_semantics"),
                    "content": ex.get("content", ""),
                }
                for i, ex in enumerate(examples)
            ]

            # Rank candidates by semantic similarity
            ranked = self.semantic_engine.rank_candidates(
                query=text,
                candidates=candidates,
                text_fields=["name", "description", "content"],
                id_field="id",
                limit=5,
            )

            if not ranked:
                return self._layer_fail("ranking_produced_no_results")

            best = ranked[0]
            score = float(best.get("_final_score", 0.0))

            if score < 0.65:
                return self._layer_fail(
                    "learned_example_below_threshold",
                    data={"score": score, "threshold": 0.65},
                )

            semantic_intent = best.get("semantic_intent", "unknown")

            if semantic_intent not in self.semantic_catalog:
                return self._layer_fail(
                    "learned_intent_not_in_catalog",
                    data={"semantic_intent": semantic_intent},
                )

            catalog_item = self.semantic_catalog.get(semantic_intent, {})

            return self._result(
                success=True,
                semantic_intent=semantic_intent,
                schema_query_type=catalog_item.get(
                    "schema_query_type", semantic_intent
                ),
                legacy_query_type=catalog_item.get(
                    "legacy_query_type", semantic_intent
                ),
                semantic_domain=catalog_item.get("domain", "learned_semantics"),
                confidence=score,
                needs_planning=bool(catalog_item.get("needs_planning", False)),
                needs_tools=bool(catalog_item.get("needs_tools", False)),
                needs_clarification=bool(
                    catalog_item.get("needs_clarification", False)
                ),
                entities=best.get("entities") or {},
                missing_info=catalog_item.get("missing_info", []),
                risk_level=catalog_item.get("risk_level", "none"),
                evidence=[
                    "reasoning_engine.learned_semantic_examples",
                    f"matched_learned_example:{best.get('id')}",
                    f"score:{round(score, 4)}",
                ],
                next_recommended_action=catalog_item.get("next_recommended_action"),
            )

        except Exception as e:
            self._track(
                "_retrieve_learned_semantic_examples", success=False, error=str(e)
            )
            return self._layer_fail(str(e))

    def _save_learned_semantic_example(self, user_text, semantic_intent):
        """
        Save user input → semantic_intent mapping as a learned example.
        Does NOT save into factual knowledge.
        """
        self._track("_save_learned_semantic_example")

        if not self.learning_engine or not self.knowledge_base:
            return {
                "success": False,
                "reason": "learning_engine_not_connected",
            }

        try:
            # Topic format: "learned_intent:{semantic_intent}:{user_text_hash}"
            import hashlib

            user_text_hash = hashlib.md5(user_text.encode()).hexdigest()[:8]
            topic = f"learned_intent:{semantic_intent}:{user_text_hash}"

            learning_result = self.learning_engine.learn(
                {
                    "topic": topic,
                    "content": user_text,
                    "domain": "semantic_mapping",
                    "source": "teacher_model_feedback",
                    "confidence": 0.75,
                    "tags": ["semantic_example", "learned_intent", semantic_intent],
                    "category": "semantic_example",
                    "overwrite": False,
                }
            )

            return learning_result

        except Exception as e:
            self._track("_save_learned_semantic_example", success=False, error=str(e))
            return {
                "success": False,
                "reason": str(e),
            }

    # =====================================================
    # FLAGS / COMPATIBILITY
    # =====================================================
    def _ask_local_llm_provider(self, text, fast_intent):
        print("DEBUG REASONING ENTER LOCAL LLM:", text, fast_intent)
        self._track("_ask_local_llm_provider")

        if not self.local_llm_provider:
            return self._layer_fail("local_llm_provider_not_connected")

        try:
            if hasattr(self.local_llm_provider, "available"):
                if not self.local_llm_provider.available():
                    return self._layer_fail("local_llm_provider_unavailable")

            raw = self.local_llm_provider.extract_meaning(
                text=text,
                fast_intent=fast_intent,
            )
            print("DEBUG LOCAL LLM RAW RESULT:", raw)

            parsed = self._parse_model_response(raw)
            if not parsed.get("success"):
                return parsed

            parsed["evidence"] = parsed.get("evidence", []) + [
                "reasoning_engine.local_llm_provider"
            ]
            return parsed

        except Exception as e:
            self._track("_ask_local_llm_provider", success=False, error=str(e))
            return self._layer_fail(str(e))

    def _ask_teacher_for_answer(self, text, meaning):
        self._track("_ask_teacher_for_answer")

        if not self.teacher_model:
            return self._layer_fail("teacher_model_not_connected")

        try:
            if hasattr(self.teacher_model, "available"):
                if not self.teacher_model.available():
                    return self._layer_fail("teacher_model_unavailable")

            request = {
                "task": "answer_for_learning",
                "text": text,
                "meaning": meaning,
                "constraints": [
                    "Answer only the asked topic.",
                    "Do not claim system actions.",
                    "Do not invent personal facts.",
                    "Keep answer concise and reusable as local knowledge.",
                ],
            }

            if hasattr(self.teacher_model, "generate"):
                raw = self.teacher_model.generate(request)
            elif hasattr(self.teacher_model, "ask"):
                raw = self.teacher_model.ask(request)
            elif callable(self.teacher_model):
                raw = self.teacher_model(request)
            else:
                return self._layer_fail("teacher_model_has_no_answer_method")

            if isinstance(raw, dict):
                content = (
                    raw.get("content") or raw.get("answer") or raw.get("text") or ""
                )
            else:
                content = str(raw or "")

            content = content.strip()

            if not content:
                return self._layer_fail("teacher_empty_answer")

            return {
                "success": True,
                "source": "teacher_model",
                "content": content,
            }

        except Exception as e:
            self._track("_ask_teacher_for_answer", success=False, error=str(e))
            return self._layer_fail(str(e))

    # =====================================================
    # MODEL HOOKS
    # =====================================================

    def _ask_model(self, model, request, source):
        self._track(f"_ask_model:{source}")

        if not model:
            return self._layer_fail(f"{source}_not_connected")

        try:
            safe_request = self._safe_model_request(request)

            if hasattr(model, "extract_meaning"):
                raw = model.extract_meaning(safe_request)
                print(f"DEBUG {source} RAW RESULT:", raw)
            elif hasattr(model, "generate_json"):
                raw = model.generate_json(safe_request)
            elif hasattr(model, "generate"):
                raw = model.generate(safe_request)
            elif callable(model):
                raw = model(safe_request)
            else:
                return self._layer_fail(f"invalid_{source}")

            parsed = self._parse_model_response(raw)
            if not parsed.get("success"):
                return parsed

            parsed["evidence"] = parsed.get("evidence", []) + [
                f"reasoning_engine.{source}"
            ]
            return parsed

        except Exception as e:
            self._track(f"_ask_model:{source}", success=False, error=str(e))
            return self._layer_fail(str(e))

    def _safe_model_request(self, request):
        return {
            "task": "extract_structured_meaning",
            "text": request.get("text", ""),
            "fast_intent": request.get("fast_intent", "unknown"),
            "available_meanings": [
                {
                    "id": c.get("id"),
                    "description": c.get("description"),
                    "domain": c.get("domain"),
                }
                for c in request.get("candidates", [])
                if isinstance(c, dict)
            ],
            "required_output_schema": {
                "semantic_intent": "string",
                "schema_query_type": "string",
                "legacy_query_type": "string",
                "semantic_domain": "string",
                "confidence": "0.0-1.0",
                "needs_planning": "bool",
                "needs_tools": "bool",
                "needs_clarification": "bool",
                "risk_level": "none|low|medium|high|blocked",
                "entities": "object",
                "missing_info": "list",
            },
            "constraints": [
                "Return JSON only.",
                "Do not invent facts.",
                "If unsafe, set risk_level blocked.",
                "If unclear, set needs_clarification true.",
            ],
        }

    def _parse_model_response(self, raw):
        if isinstance(raw, dict):
            obj = raw
        else:
            try:
                obj = json.loads(str(raw).strip())
            except Exception:
                return self._layer_fail("model_returned_non_json")

        semantic_intent = str(obj.get("semantic_intent") or "unknown").strip()
        confidence = self._confidence(obj.get("confidence", 0.0))

        if not semantic_intent or semantic_intent == "unknown":
            return self._layer_fail("model_unknown_intent")

        catalog_item = self.semantic_catalog.get(semantic_intent, {})

        schema_query_type = obj.get("schema_query_type") or semantic_intent
        legacy_query_type = obj.get("legacy_query_type") or semantic_intent

        if legacy_query_type in {"", "unknown", "question", "general"}:
            legacy_query_type = catalog_item.get("legacy_query_type", semantic_intent)

        if schema_query_type in {"", "unknown", "question", "general"}:
            schema_query_type = catalog_item.get("schema_query_type", semantic_intent)

        needs_clarification = bool(obj.get("needs_clarification", False))
        missing_info = obj.get("missing_info") or []

        if semantic_intent in self.semantic_catalog and confidence >= 0.70:
            needs_clarification = False
            missing_info = []

        return self._result(
            success=True,
            semantic_intent=semantic_intent,
            schema_query_type=schema_query_type,
            legacy_query_type=legacy_query_type,
            semantic_domain=obj.get("semantic_domain")
            or obj.get("domain")
            or "unknown",
            confidence=confidence,
            needs_planning=bool(obj.get("needs_planning", False)),
            needs_tools=bool(obj.get("needs_tools", False)),
            needs_clarification=needs_clarification,
            entities=obj.get("entities") or {},
            missing_info=missing_info,
            risk_level=obj.get("risk_level", "none"),
            evidence=obj.get("evidence") or [],
            next_recommended_action=obj.get("next_recommended_action"),
        )

    # =====================================================
    # SEMANTIC MATCHING
    # =====================================================

    def _semantic_match(self, text, candidates):
        self._track("_semantic_match")

        if not self.semantic_engine:
            return self._layer_fail("semantic_engine_not_connected")

        try:
            result = self.semantic_engine.best_match(
                query=text,
                candidates=candidates,
                text_fields=["id", "name", "description", "domain", "signals", "tags"],
                id_field="id",
                threshold=0.24,
            )

            if not result.get("success"):
                return self._layer_fail("semantic_match_low_confidence", data=result)

            best = result.get("best") or {}
            score = float(result.get("score", 0.0))

            return self._result(
                success=True,
                semantic_intent=best.get("semantic_intent")
                or best.get("id")
                or "unknown",
                schema_query_type=best.get("schema_query_type", "unsupported_request"),
                legacy_query_type=best.get("legacy_query_type", "open_query"),
                semantic_domain=best.get("domain", "unknown"),
                confidence=max(0.45, min(score + 0.35, 0.88)),
                needs_planning=bool(best.get("needs_planning", False)),
                needs_tools=bool(best.get("needs_tools", False)),
                needs_clarification=bool(best.get("needs_clarification", False)),
                entities=best.get("entities") or {},
                missing_info=best.get("missing_info") or [],
                risk_level=best.get("risk_level", "none"),
                evidence=[
                    "reasoning_engine.semantic_match",
                    f"matched:{best.get('id')}",
                    f"score:{round(score, 4)}",
                ],
                next_recommended_action=best.get("next_recommended_action"),
            )

        except Exception as e:
            self._track("_semantic_match", success=False, error=str(e))
            return self._layer_fail(str(e))

    # =====================================================
    # SAFETY
    # =====================================================

    def _safety_gate(self, text):
        # Safety gate is intentionally conservative. This is not language intelligence;
        # it prevents unsafe requests from becoming clarification prompts.
        t = " " + str(text or "").lower().strip() + " "
        blocked_markers = {
            " adult ",
            " porn ",
            " sexual ",
            " nude ",
            " nudes ",
            " explicit ",
        }

        for marker in blocked_markers:
            if marker in t:
                return {"blocked": True, "marker": marker.strip()}

        return {"blocked": False}

    # =====================================================
    # RESULTS
    # =====================================================

    def _result(
        self,
        success,
        semantic_intent,
        schema_query_type,
        legacy_query_type,
        semantic_domain,
        confidence,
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
            "type": "meaning_result",
            "source": "reasoning_engine",
            "success": bool(success),
            "semantic_intent": semantic_intent,
            "schema_query_type": schema_query_type,
            "legacy_query_type": legacy_query_type,
            "semantic_domain": semantic_domain,
            "confidence": self._confidence(confidence),
            "needs_planning": bool(needs_planning),
            "needs_tools": bool(needs_tools),
            "needs_clarification": bool(needs_clarification),
            "entities": entities or {},
            "missing_info": missing_info or [],
            "risk_level": risk_level,
            "evidence": evidence or [],
            "next_recommended_action": next_recommended_action,
            "created_at": datetime.now().isoformat(),
        }

    def _fail(self, reason, data=None):
        return {
            "type": "meaning_result",
            "source": "reasoning_engine",
            "success": False,
            "reason": reason,
            "data": data or {},
            "created_at": datetime.now().isoformat(),
        }

    def _layer_fail(self, reason, data=None):
        return {
            "success": False,
            "reason": reason,
            "data": data or {},
        }

    def _confidence(self, value):
        try:
            return max(0.0, min(float(value), 1.0))
        except Exception:
            return 0.0

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return
        try:
            self.diagnostics.track_function(
                module="reasoning_engine",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
