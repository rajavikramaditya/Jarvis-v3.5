# =========================================================
# FILE: core/cognitive_selector.py
# JARVIS v3.5 — FINAL RESPONSE GOVERNOR
# =========================================================
#
# CONTRACT:
# - Final user-facing response sirf yahin se niklega
# - Routing nahi
# - Action execute nahi
# - Memory lookup nahi
# - Fixed chatbot replies primary source nahi
# - response_generator wording generate karega
# - Selector final safety/fact-boundary gate rahega
# =========================================================


class CognitiveSelector:
    VERSION = "3.5-final-response-governor"

    def __init__(self, response_bank=None, diagnostics=None, response_generator=None):
        self.response_bank = response_bank
        self.diagnostics = diagnostics
        self.response_generator = response_generator
        print("\nCOGNITIVE SELECTOR READY")

    def select(self, packet):
        self._track("select")

        if not isinstance(packet, dict):
            return "Internal issue: response packet valid format me nahi mila."

        assessment = self._assess(packet)
        request = self._build_response_request(packet, assessment)
        if assessment.get("response_goal") in {
            "present_knowledge_answer",
            "present_teacher_answer",
            "report_knowledge_gap",
        }:
            return self._safe_fallback(packet, assessment)

        generated = self._generate(request)

        if self._is_usable_generated_response(generated):
            return self._final_safety_pass(generated.get("text"), packet, assessment)

        return self._safe_fallback(packet, assessment)
        # =====================================================

    # ASSESSMENT
    # =====================================================

    def _assess(self, packet):
        packet_type = str(packet.get("type", "unknown"))
        success = packet.get("success")
        confidence = self._confidence_value(packet.get("confidence"))

        response_goal = "general_response"
        severity = "normal"
        tone = "helpful"
        facts = {
            "packet_type": packet_type,
            "success": success,
            "reason": packet.get("reason"),
            "semantic_intent": packet.get("semantic_intent"),
            "query_type": packet.get("query_type"),
            "reasoning_result": packet.get("reasoning_result", {}),
            "answer_source": packet.get("answer_source", "none"),
            "knowledge_used": packet.get("knowledge_used", []),
            "answer": packet.get("answer", ""),
        }

        reasoning = packet.get("reasoning_result") or {}
        answer_source = packet.get("answer_source")

        if answer_source == "knowledge_base":
            response_goal = "present_knowledge_answer"
            facts["knowledge_used"] = packet.get("knowledge_used", [])

        elif answer_source == "teacher_model":
            response_goal = "present_teacher_answer"
            facts["answer"] = packet.get("answer", "")

        elif reasoning.get("reason") == "knowledge_not_found_and_teacher_unavailable":
            response_goal = "report_knowledge_gap"
            severity = "medium"

        if packet_type == "greeting":
            response_goal = "social_response"
            facts["subject"] = "greeting"

        elif packet_type == "direct_response":
            response_goal = "direct_answer"
            facts["query_type"] = packet.get("query_type")

        elif packet_type == "memory_candidate":
            if packet.get("success") and packet.get("candidate"):
                response_goal = "present_memory"
                facts["memory"] = packet.get("candidate")
                facts["memory_type"] = packet.get("memory_type")
            else:
                response_goal = "report_missing_memory"
                severity = "low"

        elif packet_type == "memory_save":
            response_goal = "acknowledge_success" if success else "report_failure"
            facts["subject"] = "memory_save"
            facts["memory_type"] = packet.get("memory_type")

        elif packet_type == "system_test":
            response_goal = "present_status"
            facts["status"] = "system_test"
            facts["passed"] = packet.get("passed")
            facts["failed"] = packet.get("failed")
            facts["failed_systems"] = packet.get("failed_systems", [])

        elif packet_type == "self_awareness":
            response_goal = "present_status"
            facts["status"] = "self_awareness"
            facts["report"] = packet.get("report")

        elif packet_type == "execution":
            response_goal = "acknowledge_success" if success else "report_failure"
            facts["subject"] = packet.get("intent") or "execution"
            facts["result"] = packet.get("result")

        elif packet_type == "task_plan":
            response_goal = "present_plan" if success is not False else "report_failure"
            facts["goal"] = packet.get("goal")
            facts["domain"] = packet.get("domain")
            facts["steps"] = packet.get("steps", [])
            facts["questions"] = packet.get("clarification_questions", [])
            facts["risks"] = packet.get("risks", [])
            facts["requires_verification"] = packet.get("requires_verification")

        elif packet_type == "code_result":
            response_goal = "present_code_result" if success else "report_failure"
            facts["project_root"] = packet.get("project_root")
            facts["files_created"] = packet.get("files_created", [])
            facts["verification_needed"] = packet.get("verification_needed")

        elif packet_type == "verification_result":
            response_goal = "present_verification"
            facts["checked"] = packet.get("checked", [])
            facts["failures"] = packet.get("failures", [])

        elif packet_type == "task_loop_result":
            response_goal = "present_task_loop_result" if success else "report_failure"
            facts["goal"] = packet.get("goal")
            facts["completed_steps"] = packet.get("completed_steps", [])
            facts["failed_steps"] = packet.get("failed_steps", [])
            facts["reason"] = packet.get("reason")

        elif packet_type == "learning_result":
            response_goal = "present_learning"
            facts["saved"] = packet.get("saved")
            facts["knowledge_item"] = packet.get("knowledge_item")

        elif packet_type == "knowledge_packet":
            response_goal = "present_knowledge"
            facts["data"] = packet.get("data", {})

        elif packet_type == "clarification":
            response_goal = "ask_clarification"
            facts["missing_info"] = packet.get("missing_info", [])
            severity = "low"

        elif packet_type == "unsupported":
            semantic_intent = packet.get("semantic_intent")
            query_type = packet.get("query_type")

            if semantic_intent in {
                "information",
                "definition",
                "general_question",
                "learning_request",
            }:
                response_goal = "report_knowledge_gap"
                facts["route"] = semantic_intent
                facts["query_type"] = query_type
                severity = "medium"
            else:
                response_goal = "report_capability_gap"
                facts["route"] = semantic_intent or packet.get("intent")
                severity = "medium"

        elif packet_type == "error":
            response_goal = "report_failure"
            severity = "high"
            facts["error"] = packet.get("error")

        if confidence < 0.5:
            facts["confidence_note"] = "low_confidence"

        return {
            "response_goal": response_goal,
            "severity": severity,
            "tone": tone,
            "confidence": confidence,
            "facts": facts,
        }

    # =====================================================
    # RESPONSE REQUEST
    # =====================================================

    def _build_response_request(self, packet, assessment):
        return {
            "type": "response_request",
            "source": "cognitive_selector",
            "response_goal": assessment["response_goal"],
            "tone": assessment["tone"],
            "language_hint": self._language_hint(packet),
            "facts": assessment["facts"],
            "constraints": [
                "Do not invent facts.",
                "Use only provided facts.",
                "Do not claim execution success unless packet success is true.",
                "Keep response concise.",
            ],
            "packet_type": packet.get("type"),
            "raw_text": packet.get("raw_text"),
        }

    def _generate(self, request):
        if not self.response_generator:
            return {
                "success": False,
                "reason": "response_generator_not_connected",
                "text": "",
            }

        try:
            return self.response_generator.generate(request)
        except Exception as e:
            self._track("_generate", success=False, error=str(e))
            return {
                "success": False,
                "reason": "response_generator_error",
                "text": "",
            }

    # =====================================================
    # SAFETY
    # =====================================================

    def _is_usable_generated_response(self, generated):
        if not isinstance(generated, dict):
            return False
        if not generated.get("success"):
            return False
        text = str(generated.get("text") or "").strip()
        if not text:
            return False
        if len(text) > 1200:
            return False
        return True

    def _final_safety_pass(self, text, packet, assessment):
        clean = " ".join(str(text or "").split()).strip()

        if not clean:
            return self._safe_fallback(packet, assessment)

        if packet.get("success") is False:
            banned_success_words = [
                "complete ho gaya",
                "successfully complete",
                "ho gaya",
                "done",
            ]
            low = clean.lower()
            if any(x in low for x in banned_success_words):
                return self._safe_fallback(packet, assessment)

        return clean

    # =====================================================
    # SAFE FALLBACK
    # =====================================================

    def _safe_fallback(self, packet, assessment):
        goal = assessment.get("response_goal")
        facts = assessment.get("facts", {})
        success = packet.get("success")

        if goal == "present_knowledge_answer":
            knowledge = facts.get("knowledge_used") or []
            if knowledge:
                item = knowledge[0]
                return str(
                    item.get("content") or item.get("topic") or "Knowledge found."
                )

        if goal == "present_teacher_answer":
            answer = facts.get("answer")
            if answer:
                return str(answer)

        if goal == "report_knowledge_gap":
            return (
                "Ye topic local knowledge me nahi mila, "
                "aur teacher model abhi available nahi hai."
            )

        if goal == "present_memory" and facts.get("memory"):
            return str(facts["memory"])

        if goal == "present_plan":
            steps = facts.get("steps") or []
            goal_name = facts.get("goal") or "task"
            return f"Plan ready hai: {goal_name}. Steps available: {len(steps)}."

        if goal == "present_task_loop_result":
            return (
                f"Task loop complete hua: {facts.get('goal')}. "
                f"Completed steps: {len(facts.get('completed_steps') or [])}."
            )
        if goal == "present_status" and facts.get("status") == "system_test":
            return f"System test complete hua. Passed: {facts.get('passed')}; Failed: {facts.get('failed')}."

        if goal == "ask_clarification":
            missing = facts.get("missing_info") or []
            if missing:
                return (
                    "Mujhe ye details chahiye: "
                    + ", ".join(map(str, missing[:5]))
                    + "."
                )
            return "Mujhe thodi aur detail chahiye."

        if goal == "report_capability_gap":
            route = facts.get("route")
            if route:
                return f"Meaning samajh aa gaya ({route}), lekin route/capability abhi connected nahi hai."
            return "Is request ke liye capability abhi connected nahi hai."

        if success is True:
            return f"{packet.get('type', 'operation')} successful raha."

        if success is False:
            return f"{packet.get('type', 'operation')} complete nahi hua. Reason: {packet.get('reason', 'unknown')}."

        return "Response ready hai, lekin generator se detailed wording nahi mili."

    # =====================================================
    # HELPERS
    # =====================================================

    def _confidence_value(self, value):
        try:
            return max(0.0, min(float(value), 1.0))
        except Exception:
            return 0.6

    def _language_hint(self, packet):
        raw = str(packet.get("raw_text") or "").lower()
        hindi_markers = ["mujhe", "kya", "kaise", "banao", "sikhao", "hai", "mera"]
        if any(x in raw for x in hindi_markers):
            return "hinglish"
        return "english"

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return
        try:
            self.diagnostics.track_function(
                module="cognitive_selector",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
