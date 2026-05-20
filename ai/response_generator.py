# =========================================================
# FILE: ai/response_generator.py
# JARVIS v3.5 — HYBRID RESPONSE GENERATOR
# =========================================================
#
# CONTRACT:
# - Direct user input nahi lega
# - Direct voice/text output nahi karega
# - Final safety authority nahi; selector final gate rahega
# - Facts invent nahi karega
# - Learned response policies use karega
# - Future local LLM / API teacher yahin plug hoga
# - Offline fallback maintain karega
# =========================================================

from datetime import datetime


class ResponseGenerator:
    VERSION = "3.5-hybrid-response-generator"

    def __init__(
        self,
        diagnostics=None,
        knowledge_base=None,
        learning_engine=None,
        language_model=None,
        teacher_model=None,
    ):
        self.diagnostics = diagnostics
        self.knowledge_base = knowledge_base
        self.learning_engine = learning_engine
        self.language_model = language_model
        self.teacher_model = teacher_model
        print("\nRESPONSE GENERATOR READY")

    # =====================================================
    # PUBLIC API
    # =====================================================

    def generate(self, response_request):
        self._track("generate")

        if not isinstance(response_request, dict):
            return self._fail("invalid_response_request")

        response_goal = str(response_request.get("response_goal") or "general").strip()
        facts = response_request.get("facts") or {}
        tone = str(response_request.get("tone") or "helpful").strip()
        language_hint = str(response_request.get("language_hint") or "hinglish").strip()

        learned = self._from_learned_policy(response_goal, facts, language_hint)
        if learned.get("success"):
            return learned

        local = self._from_local_model(response_request)
        if local.get("success"):
            return local

        teacher = self._from_teacher_model(response_request)
        if teacher.get("success"):
            self._learn_response_policy(
                response_goal=response_goal,
                language_hint=language_hint,
                generated_text=teacher.get("text"),
                facts=facts,
            )
            return teacher

        fallback = self._offline_fallback(
            response_goal=response_goal,
            facts=facts,
            tone=tone,
            language_hint=language_hint,
        )

        return fallback

    # =====================================================
    # LAYER 1 — LEARNED POLICY
    # =====================================================

    def _from_learned_policy(self, response_goal, facts, language_hint):
        self._track("_from_learned_policy")

        if not self.knowledge_base:
            return self._layer_fail("knowledge_base_not_connected")

        topic = self._policy_topic(response_goal, language_hint)

        try:
            result = self.knowledge_base.get(topic)

            if not result.get("success"):
                return self._layer_fail("policy_not_found")

            data = result.get("data", {})
            text = data.get("content")

            if not text:
                return self._layer_fail("policy_empty")

            return self._result(
                success=True,
                text=self._fill_slots(text, facts),
                source="learned_policy",
                confidence=0.78,
                response_goal=response_goal,
            )

        except Exception as e:
            self._track("_from_learned_policy", success=False, error=str(e))
            return self._layer_fail(str(e))

    # =====================================================
    # LAYER 2 — LOCAL MODEL HOOK
    # =====================================================

    def _from_local_model(self, request):
        self._track("_from_local_model")

        if not self.language_model:
            return self._layer_fail("local_language_model_not_connected")

        try:
            if hasattr(self.language_model, "generate"):
                text = self.language_model.generate(request)
            elif callable(self.language_model):
                text = self.language_model(request)
            else:
                return self._layer_fail("invalid_local_language_model")

            if not text:
                return self._layer_fail("local_model_empty")

            return self._result(
                success=True,
                text=str(text).strip(),
                source="local_language_model",
                confidence=0.82,
                response_goal=request.get("response_goal"),
            )

        except Exception as e:
            self._track("_from_local_model", success=False, error=str(e))
            return self._layer_fail(str(e))

    # =====================================================
    # LAYER 3 — TEACHER MODEL HOOK
    # =====================================================

    def _from_teacher_model(self, request):
        self._track("_from_teacher_model")

        if not self.teacher_model:
            return self._layer_fail("teacher_model_not_connected")

        try:
            safe_request = self._teacher_safe_request(request)

            if hasattr(self.teacher_model, "generate"):
                text = self.teacher_model.generate(safe_request)
            elif callable(self.teacher_model):
                text = self.teacher_model(safe_request)
            else:
                return self._layer_fail("invalid_teacher_model")

            if not text:
                return self._layer_fail("teacher_model_empty")

            return self._result(
                success=True,
                text=str(text).strip(),
                source="teacher_model",
                confidence=0.75,
                response_goal=request.get("response_goal"),
                learnable=True,
            )

        except Exception as e:
            self._track("_from_teacher_model", success=False, error=str(e))
            return self._layer_fail(str(e))

    # =====================================================
    # LAYER 4 — OFFLINE FALLBACK
    # =====================================================

    def _offline_fallback(self, response_goal, facts, tone, language_hint):
        self._track("_offline_fallback")

        if response_goal == "social_response":
            return self._result(
                True, "Hello, main ready hoon.", "offline_fallback", 0.55, response_goal
            )

        if response_goal == "direct_answer":
            query_type = facts.get("query_type")
            if query_type == "assistant_identity_question":
                text = "Main JARVIS v3.5 hoon, aapka AI assistant."
            elif query_type == "social_status_question":
                text = "Main ready hoon."
            else:
                text = "Main ready hoon."
            return self._result(True, text, "offline_fallback", 0.55, response_goal)

        if response_goal == "present_status":
            status = facts.get("status")
            if status == "system_test":
                text = f"System test complete hua. Passed: {facts.get('passed')}; Failed: {facts.get('failed')}."
            elif status == "self_awareness":
                text = "System status report available hai."
            else:
                text = "Status available hai."
            return self._result(True, text, "offline_fallback", 0.55, response_goal)

        if response_goal == "present_plan":
            goal = facts.get("goal") or "task"
            steps = facts.get("steps") or []
            questions = facts.get("questions") or []
            parts = [f"Plan ready hai: {goal}."]

            if questions:
                parts.append(
                    "Pehle ye details chahiye: " + " ".join(map(str, questions[:3]))
                )

            if steps:
                actions = []
                for step in steps[:5]:
                    if isinstance(step, dict):
                        actions.append(str(step.get("action", "step")))
                    else:
                        actions.append(str(step))
                parts.append("Main steps: " + " → ".join(actions) + ".")

            return self._result(
                True, " ".join(parts), "offline_fallback", 0.55, response_goal
            )

        if response_goal == "ask_clarification":
            missing = facts.get("missing_info") or []
            if missing:
                text = (
                    "Mujhe ye details chahiye: "
                    + ", ".join(map(str, missing[:5]))
                    + "."
                )
            else:
                text = "Mujhe thodi aur detail chahiye."
            return self._result(True, text, "offline_fallback", 0.50, response_goal)

        if response_goal == "report_capability_gap":
            route = facts.get("route")
            if route and route != "unknown":
                text = f"Meaning samajh aa gaya ({route}), lekin iska workflow abhi connected nahi hai."
            else:
                text = "Is request ke liye capability abhi connected nahi hai."
            return self._result(True, text, "offline_fallback", 0.50, response_goal)

        if response_goal == "acknowledge_success":
            subject = facts.get("subject") or "kaam"
            return self._result(
                True,
                f"{subject} complete hua.",
                "offline_fallback",
                0.50,
                response_goal,
            )

        if response_goal == "report_failure":
            reason = facts.get("reason") or "unknown"
            return self._result(
                True,
                f"Kaam complete nahi hua. Reason: {reason}.",
                "offline_fallback",
                0.50,
                response_goal,
            )

        return self._result(
            True, "Response ready hai.", "offline_fallback", 0.45, response_goal
        )

    # =====================================================
    # LEARNING
    # =====================================================

    def _learn_response_policy(
        self, response_goal, language_hint, generated_text, facts
    ):
        self._track("_learn_response_policy")

        if not self.learning_engine:
            return False

        if not generated_text:
            return False

        topic = self._policy_topic(response_goal, language_hint)

        try:
            result = self.learning_engine.learn(
                {
                    "topic": topic,
                    "content": str(generated_text).strip(),
                    "domain": "response_policy",
                    "source": "teacher_model",
                    "confidence": 0.72,
                    "tags": [
                        "response_policy",
                        response_goal,
                        language_hint,
                    ],
                    "overwrite": True,
                }
            )
            return bool(result.get("success"))
        except Exception as e:
            self._track("_learn_response_policy", success=False, error=str(e))
            return False

    # =====================================================
    # HELPERS
    # =====================================================

    def _teacher_safe_request(self, request):
        facts = request.get("facts") or {}

        return {
            "response_goal": request.get("response_goal"),
            "tone": request.get("tone", "helpful"),
            "language_hint": request.get("language_hint", "hinglish"),
            "facts": facts,
            "constraints": [
                "Do not invent facts.",
                "Use only provided facts.",
                "Keep response concise.",
                "No direct tool execution.",
            ],
        }

    def _policy_topic(self, response_goal, language_hint):
        goal = self._safe_key(response_goal or "general")
        lang = self._safe_key(language_hint or "default")
        return f"response_policy:{goal}:{lang}"

    def _safe_key(self, value):
        text = str(value or "").lower().strip()
        final = []
        for ch in text:
            if ch.isalnum():
                final.append(ch)
            elif ch in {" ", "-", "_", ":"}:
                final.append("_")
        return "".join(final).strip("_") or "default"

    def _fill_slots(self, template, facts):
        text = str(template or "")

        if not isinstance(facts, dict):
            return text

        for key, value in facts.items():
            safe_key = "{" + str(key) + "}"
            text = text.replace(safe_key, str(value))

        return text

    def _result(
        self,
        success,
        text,
        source,
        confidence,
        response_goal=None,
        learnable=False,
    ):
        return {
            "type": "generated_response",
            "source": "response_generator",
            "success": bool(success),
            "text": str(text or "").strip(),
            "generation_source": source,
            "confidence": float(confidence),
            "response_goal": response_goal,
            "learnable": bool(learnable),
            "created_at": datetime.now().isoformat(),
        }

    def _layer_fail(self, reason):
        return {
            "success": False,
            "reason": reason,
        }

    def _fail(self, reason):
        return {
            "type": "generated_response",
            "source": "response_generator",
            "success": False,
            "text": "",
            "reason": reason,
            "confidence": 0.0,
            "created_at": datetime.now().isoformat(),
        }

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="response_generator",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
