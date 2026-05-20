# =========================================================
# FILE: ai/planner.py
# JARVIS v3.5 — GENERIC TASK PLANNER ENGINE
# =========================================================
#
# CONTRACT:
# - Final user response nahi
# - Execution nahi
# - Memory write nahi
# - Sirf structured task_plan packet banayega
# - Generic goal decomposition karega
# - Capability-aware planning karega
# - Verifier step mandatory karega jab task risky/action/code/file based ho
# =========================================================

from datetime import datetime


class Planner:
    VERSION = "3.5-generic-task-planner"

    def __init__(self, diagnostics=None, capability_registry=None):
        self.diagnostics = diagnostics
        self.capability_registry = capability_registry
        print("\nGENERIC PLANNER ENGINE READY")

    def plan(self, cognition_packet):
        self._track("plan")

        if not isinstance(cognition_packet, dict):
            return self._fail("invalid_cognition_packet")

        goal = self._infer_goal(cognition_packet)
        domain = self._infer_domain(cognition_packet)
        complexity = self._estimate_complexity(cognition_packet)
        missing_info = self._missing_info(cognition_packet, domain)
        capabilities = self._capabilities_for(domain)
        requires_verification = self._requires_verification(cognition_packet, domain)

        steps = self._build_generic_steps(
            goal=goal,
            domain=domain,
            complexity=complexity,
            missing_info=missing_info,
            capabilities=capabilities,
            requires_verification=requires_verification,
        )

        return {
            "type": "task_plan",
            "source": "planner",
            "success": True,
            "goal": goal,
            "domain": domain,
            "semantic_intent": cognition_packet.get("semantic_intent", "unknown"),
            "confidence": cognition_packet.get("confidence", 0.5),
            "complexity": complexity,
            "needs_clarification": bool(missing_info),
            "clarification_questions": self._questions_for(missing_info, domain),
            "required_capabilities": capabilities,
            "steps": steps,
            "requires_verification": requires_verification,
            "risks": self._risks_for(cognition_packet, missing_info, capabilities),
            "rollback_plan": self._rollback_plan(domain, requires_verification),
            "created_at": datetime.now().isoformat(),
        }

    # =====================================================
    # GOAL / DOMAIN
    # =====================================================

    def _infer_goal(self, packet):
        semantic_intent = packet.get("semantic_intent", "unknown")
        text = packet.get("normalized_text") or packet.get("raw_text") or ""

        mapping = {
            "website_build_request": "build_website",
            "app_build_request": "build_app",
            "code_debug_request": "debug_code",
            "learning_request": "learn_topic",
            "action_request": "perform_action",
            "memory_query": "retrieve_memory",
            "memory_save": "save_memory",
        }

        return mapping.get(semantic_intent, f"plan_goal:{text[:80]}")

    def _infer_domain(self, packet):
        domain = packet.get("semantic_domain")
        if domain and domain != "unknown":
            return domain

        semantic_intent = packet.get("semantic_intent", "unknown")

        if "website" in semantic_intent:
            return "web_development"
        if "app" in semantic_intent:
            return "app_development"
        if "code" in semantic_intent:
            return "programming"
        if "learning" in semantic_intent:
            return "learning"

        return "general"

    def _estimate_complexity(self, packet):
        if packet.get("needs_tools") or packet.get("needs_planning"):
            return "multi_step"

        text = packet.get("normalized_text") or packet.get("raw_text") or ""
        if len(text.split()) >= 8:
            return "multi_step"

        return "simple"

    # =====================================================
    # INFO / CAPABILITIES
    # =====================================================

    def _missing_info(self, packet, domain):
        missing = list(packet.get("missing_info") or [])

        if domain in {"web_development", "app_development"}:
            for item in ["requirements", "style_or_platform"]:
                if item not in missing:
                    missing.append(item)

        if domain in {"programming", "programming.debugging"}:
            for item in ["code_or_error_context"]:
                if item not in missing:
                    missing.append(item)

        return missing

    def _capabilities_for(self, domain):
        if not self.capability_registry:
            return []

        caps = []

        try:
            best = self.capability_registry.best_for(domain, offline_only=False)
            if best:
                caps.append(best.get("name"))
        except Exception:
            pass

        return caps

    def _requires_verification(self, packet, domain):
        if domain in {
            "web_development",
            "app_development",
            "programming",
            "programming.debugging",
            "system_action",
        }:
            return True

        if packet.get("needs_tools"):
            return True

        return False

    # =====================================================
    # STEP BUILDER
    # =====================================================

    def _build_generic_steps(
        self,
        goal,
        domain,
        complexity,
        missing_info,
        capabilities,
        requires_verification,
    ):
        steps = []

        step_id = 1

        if missing_info:
            steps.append(
                self._step(step_id, "collect_missing_information", "conversation")
            )
            step_id += 1

        steps.append(self._step(step_id, "define_success_criteria", "planner"))
        step_id += 1

        steps.append(
            self._step(step_id, "select_capability_path", "capability_registry")
        )
        step_id += 1

        if complexity == "multi_step":
            steps.append(self._step(step_id, "decompose_goal", "planner"))
            step_id += 1

        steps.append(self._step(step_id, "prepare_execution_packet", "planner"))
        step_id += 1

        if capabilities:
            steps.append(
                self._step(step_id, "handoff_to_available_tool", capabilities[0])
            )
            step_id += 1
        else:
            steps.append(self._step(step_id, "report_capability_gap", "planner"))
            step_id += 1

        if requires_verification:
            steps.append(self._step(step_id, "verify_result", "verifier"))
            step_id += 1

        steps.append(
            self._step(step_id, "summarize_plan_or_result", "cognitive_selector")
        )

        return steps

    def _step(self, step_id, action, tool, required=True):
        return {
            "id": f"s{step_id}",
            "action": action,
            "tool": tool,
            "required": bool(required),
        }

    # =====================================================
    # QUESTIONS / RISKS / ROLLBACK
    # =====================================================

    def _questions_for(self, missing_info, domain):
        questions = []

        for item in missing_info:
            if item == "project_name":
                questions.append("Project ka naam kya rakhna hai?")
            elif item == "pages":
                questions.append("Kaun kaun se pages/sections chahiye?")
            elif item == "style":
                questions.append("Design style kaisa chahiye?")
            elif item == "requirements":
                questions.append("Exact requirements kya hain?")
            elif item == "style_or_platform":
                questions.append("Style/platform preference kya hai?")
            elif item == "code_or_error_context":
                questions.append("Code ya error message bhejo.")
            else:
                questions.append(f"{item} clear karo.")

        return questions

    def _risks_for(self, packet, missing_info, capabilities):
        risks = []

        if missing_info:
            risks.append("Missing information ke bina plan incomplete ho sakta hai.")

        if not capabilities and packet.get("needs_tools"):
            risks.append(
                "Required capability/tool abhi registry me available nahi hai."
            )

        if packet.get("confidence", 0) < 0.6:
            risks.append(
                "Semantic confidence medium/low hai; clarification useful hogi."
            )

        return risks

    def _rollback_plan(self, domain, requires_verification):
        rollback = []

        if domain in {"web_development", "app_development", "programming"}:
            rollback.append(
                "Existing files overwrite karne se pehle backup/confirmation required."
            )

        if requires_verification:
            rollback.append(
                "Verification fail ho to execution success claim nahi karna."
            )

        return rollback

    def _fail(self, reason):
        return {
            "type": "task_plan",
            "source": "planner",
            "success": False,
            "reason": reason,
            "created_at": datetime.now().isoformat(),
        }

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="planner",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
