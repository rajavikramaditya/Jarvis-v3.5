# =========================================================
# FILE: core/orchestrator.py
# JARVIS v3.5 — GENERIC CENTRAL ROUTER
# =========================================================
#
# CONTRACT:
# - Final user response nahi banayega
# - Intent detect karne ke baad semantic packet banwayega
# - Route resolve karega
# - Correct module ko structured packet bhejega
# - Result packet ko cognitive_selector ko dega
# - No god-object logic
# - No fake success
# =========================================================


from core import memory_retriever


class Orchestrator:
    VERSION = "3.5-generic-router"

    def __init__(
        self,
        intent_engine,
        executor,
        memory_retriever,
        ai,
        self_awareness,
        selector,
        request_router=None,
        memory=None,
        memory_validator=None,
        conversation_state=None,
        diagnostics=None,
        system_tester=None,
        planner=None,
        verifier=None,
        capability_registry=None,
        code_agent=None,
        file_plugin=None,
        knowledge_base=None,
        learning_engine=None,
        input_normalizer=None,
    ):
        self.intent_engine = intent_engine
        self.executor = executor
        self.ai = ai
        self.self_awareness = self_awareness
        self.selector = selector
        self.request_router = request_router
        self.memory = memory
        self.memory_validator = memory_validator
        self.conversation_state = conversation_state
        self.diagnostics = diagnostics
        self.system_tester = system_tester
        self.memory_retriever = memory_retriever
        self.planner = planner
        self.verifier = verifier
        self.capability_registry = capability_registry
        self.code_agent = code_agent
        self.file_plugin = file_plugin
        self.knowledge_base = knowledge_base
        self.learning_engine = learning_engine
        self.input_normalizer = input_normalizer

        self.route_handlers = self._build_route_handlers()

        print("\nCENTRAL ORCHESTRATOR READY")

    # =====================================================
    # MAIN ENTRY
    # =====================================================

    def process_command(self, user_input, input_source="text", context=None):
        self._track("process_command")

        original_text = str(user_input or "").strip()
        raw_text = original_text

        if self.input_normalizer:
            try:
                input_packet = self.input_normalizer.normalize(
                    raw_text=original_text,
                    input_source=input_source,
                )
                raw_text = input_packet.get("normalized_text") or original_text
                context = dict(context or {})
                context["normalized_input"] = input_packet
            except Exception as e:
                self._track("input_normalizer.normalize", success=False, error=str(e))

        if not raw_text:
            return self._select(
                {
                    "type": "empty_input",
                    "source": "orchestrator",
                    "success": False,
                    "raw_text": "",
                },
                raw_text,
                intent="unknown",
            )

        # 1. Fast intent first
        intent = self._detect_intent(raw_text)

        # 2. Pre-route: fast commands can skip deep semantic work
        pre_route = (
            self.request_router.pre_route(intent)
            if getattr(self, "request_router", None)
            and hasattr(self.request_router, "pre_route")
            else {"route": "deep_reasoning", "reason": "router_missing"}
        )

        # 3. Fast path packet
        if pre_route.get("route") == "fast_execution":
            cognition_packet = self._fast_cognition_packet(
                raw_text=raw_text,
                intent=intent,
                input_source=input_source,
            )
            route_decision = pre_route

        # 4. Deep path packet
        else:
            cognition_packet = self._build_cognition_packet(
                raw_text=raw_text,
                intent=intent,
                input_source=input_source,
                context=context or {},
            )

            route_decision = (
                self.request_router.route(
                    fast_intent=intent,
                    semantic_packet=cognition_packet,
                )
                if getattr(self, "request_router", None)
                and hasattr(self.request_router, "route")
                else {"route": "deep_reasoning", "reason": "router_missing"}
            )

        cognition_packet["route_decision"] = route_decision
        print("DEBUG ANSWER_SOURCE:", cognition_packet.get("answer_source"))
        print("DEBUG KNOWLEDGE_USED:", cognition_packet.get("knowledge_used"))
        self._maybe_learn_from_cognition(cognition_packet)
        print(
            "DEBUG ROUTE:",
            raw_text,
            "=> fast_intent:",
            intent,
            "| semantic:",
            cognition_packet.get("semantic_intent"),
            "| query_type:",
            cognition_packet.get("query_type"),
            "| confidence:",
            cognition_packet.get("confidence"),
            "| route:",
            route_decision.get("route"),
        )

        route = self._resolve_route(cognition_packet)
        packet = self._dispatch(route, cognition_packet)

        if route == "planning" and self.conversation_state:
            self.conversation_state.set_pending_task(
                {
                    "goal": cognition_packet.get("semantic_intent"),
                    "query_type": cognition_packet.get("query_type"),
                    "raw_text": cognition_packet.get("raw_text"),
                    "missing_info": cognition_packet.get("missing_info", []),
                    "entities": cognition_packet.get("entities", {}),
                    "status": "waiting_for_user",
                }
            )

        final = self._select(packet, raw_text, intent=intent)

        self._update_state(
            user_input=raw_text,
            intent=intent,
            response=final,
            target=cognition_packet.get("target_memory_type"),
            mode=cognition_packet.get("query_type"),
            semantic_intent=cognition_packet.get("semantic_intent"),
            query_type=cognition_packet.get("query_type"),
            entities=cognition_packet.get("entities", {}),
            context={"route": route},
        )

        return final

    # =====================================================
    # ROUTE REGISTRY
    # =====================================================

    def _build_route_handlers(self):
        return {
            "system_test": self._handle_system_test,
            "direct_response": self._handle_direct_response,
            "memory_save": self._handle_memory_save,
            "self_awareness": self._handle_self_awareness,
            "action": self._handle_action,
            "memory_query": self._handle_memory_query,
            "planning": self._handle_planning,
            "clarification": self._handle_clarification,
            "unsupported": self._handle_unsupported,
        }

    def _resolve_route(self, packet):
        self._track("_resolve_route")

        intent = packet.get("intent")
        semantic_intent = packet.get("semantic_intent")

        if intent == "system_test" or semantic_intent == "system_test":
            return "system_test"

        if packet.get("should_save_memory"):
            return "memory_save"

        if packet.get("needs_self_awareness"):
            return "self_awareness"

        if packet.get("needs_action"):
            return "action"

        if packet.get("needs_memory"):
            return "memory_query"

        if packet.get("needs_direct_response"):
            return "direct_response"

        if packet.get("answer_source") in {"knowledge_base", "teacher_model"}:
            return "direct_response"

        if packet.get("needs_planning"):
            return "planning"

        if packet.get("needs_clarification"):
            return "clarification"

        return "unsupported"

    def _dispatch(self, route, cognition_packet):
        self._track("_dispatch")

        handler = self.route_handlers.get(route)

        if not handler:
            return {
                "type": "unsupported",
                "source": "orchestrator",
                "success": False,
                "raw_text": cognition_packet.get("raw_text"),
                "intent": cognition_packet.get("intent"),
                "query_type": cognition_packet.get("query_type"),
                "semantic_intent": cognition_packet.get("semantic_intent"),
                "reason": "route_handler_missing",
                "route": route,
            }

        try:
            return handler(cognition_packet)
        except Exception as e:
            self._track("_dispatch", success=False, error=str(e))
            return {
                "type": "error",
                "source": "orchestrator",
                "success": False,
                "raw_text": cognition_packet.get("raw_text"),
                "intent": cognition_packet.get("intent"),
                "query_type": cognition_packet.get("query_type"),
                "semantic_intent": cognition_packet.get("semantic_intent"),
                "reason": "handler_error",
                "route": route,
                "error": str(e),
            }

    def _fast_cognition_packet(self, raw_text, intent, input_source="text"):
        self._track("_fast_cognition_packet")

        if hasattr(self.ai, "build_fast_packet"):
            return self.ai.build_fast_packet(
                raw_text=raw_text,
                intent=intent,
                input_source=input_source,
                state=self._state_snapshot(),
                context={},
            )

        return {
            "type": "cognition_packet",
            "source": "orchestrator_fast_fallback",
            "success": False,
            "raw_text": raw_text,
            "input_source": input_source,
            "intent": intent,
            "fast_intent": intent,
            "semantic_intent": "unknown",
            "query_type": "open_query",
            "schema_query_type": "unsupported_request",
            "confidence": 0.0,
            "needs_clarification": True,
            "reason": "ai_fast_packet_builder_missing",
        }

    # =====================================================
    # COGNITION
    # =====================================================

    def _build_cognition_packet(self, raw_text, intent, input_source, context):
        self._track("_build_cognition_packet")

        state_snapshot = self._state_snapshot()

        try:
            return self.ai.understand(
                raw_text=raw_text,
                intent=intent,
                input_source=input_source,
                state=state_snapshot,
                context=context or {},
            )
        except Exception as e:
            self._track("_build_cognition_packet", success=False, error=str(e))
            return {
                "type": "cognition_packet",
                "source": "orchestrator",
                "success": False,
                "raw_text": raw_text,
                "intent": intent,
                "query_type": "open_query",
                "semantic_intent": "unknown",
                "confidence": 0.0,
                "needs_clarification": True,
                "reason": "ai_understanding_error",
                "error": str(e),
            }

    # =====================================================
    # HANDLERS
    # =====================================================

    def _handle_system_test(self, packet):
        self._track("_handle_system_test")

        if not self.system_tester:
            return {
                "type": "system_test",
                "source": "orchestrator",
                "success": False,
                "reason": "system_tester_not_connected",
                "raw_text": packet.get("raw_text"),
            }

        try:
            result = self.system_tester.self_test()

            if isinstance(result, dict):
                result["type"] = "system_test"
                result["source"] = "system_tester"
                result["raw_text"] = packet.get("raw_text")
                return result

            return {
                "type": "system_test",
                "source": "system_tester",
                "success": True,
                "result": result,
                "raw_text": packet.get("raw_text"),
            }

        except Exception as e:
            self._track("_handle_system_test", success=False, error=str(e))
            return {
                "type": "system_test",
                "source": "system_tester",
                "success": False,
                "reason": "system_test_error",
                "error": str(e),
                "raw_text": packet.get("raw_text"),
            }

    def _handle_direct_response(self, packet):
        self._track("_handle_direct_response")

        if packet.get("answer_source") in {"knowledge_base", "teacher_model"}:
            return packet
        if packet.get("query_type") == "greeting":
            return {
                "type": "greeting",
                "source": "orchestrator",
                "success": True,
                "raw_text": packet.get("raw_text"),
                "intent": packet.get("intent"),
                "query_type": packet.get("query_type"),
                "semantic_intent": packet.get("semantic_intent"),
            }

        return {
            "type": "direct_response",
            "source": "orchestrator",
            "success": True,
            "raw_text": packet.get("raw_text"),
            "intent": packet.get("intent"),
            "query_type": packet.get("query_type"),
            "semantic_intent": packet.get("semantic_intent"),
        }

    def _handle_memory_save(self, packet):
        self._track("_handle_memory_save")

        if not self.memory or not self.memory_validator:
            return {
                "type": "memory_save",
                "source": "orchestrator",
                "success": False,
                "reason": "memory_system_not_connected",
                "raw_text": packet.get("raw_text"),
            }

        raw_text = packet.get("raw_text", "")

        try:
            should_save = self.memory_validator.should_save(raw_text, packet=packet)

            if not should_save:
                return {
                    "type": "memory_save",
                    "source": "orchestrator",
                    "success": False,
                    "reason": "memory_validator_rejected",
                    "raw_text": raw_text,
                    "semantic_intent": packet.get("semantic_intent"),
                    "query_type": packet.get("query_type"),
                }

            memory_type = self.memory_validator.detect_memory_type(raw_text)

            importance = self.memory_validator.importance_for(
                raw_text,
                memory_type=memory_type,
            )

            saved = self.memory.remember(
                content=raw_text,
                memory_type=memory_type,
                importance=importance,
            )

            return {
                "type": "memory_save",
                "source": "orchestrator",
                "success": bool(saved),
                "raw_text": raw_text,
                "memory_type": memory_type,
                "importance": importance,
                "semantic_intent": packet.get("semantic_intent"),
                "query_type": packet.get("query_type"),
            }

        except Exception as e:
            self._track("_handle_memory_save", success=False, error=str(e))
            return {
                "type": "memory_save",
                "source": "orchestrator",
                "success": False,
                "reason": "memory_save_error",
                "error": str(e),
                "raw_text": raw_text,
            }

    def _handle_self_awareness(self, packet):
        self._track("_handle_self_awareness")

        try:
            if hasattr(self.self_awareness, "answer_self_query"):
                return self.self_awareness.answer_self_query(packet)

            if hasattr(self.self_awareness, "inspect"):
                return self.self_awareness.inspect()

            return {
                "type": "self_awareness",
                "source": "orchestrator",
                "success": False,
                "reason": "self_awareness_api_missing",
                "raw_text": packet.get("raw_text"),
            }

        except Exception as e:
            self._track("_handle_self_awareness", success=False, error=str(e))
            return {
                "type": "self_awareness",
                "source": "orchestrator",
                "success": False,
                "reason": "self_awareness_error",
                "error": str(e),
                "raw_text": packet.get("raw_text"),
            }

    def _handle_action(self, packet):
        self._track("_handle_action")

        try:
            if hasattr(self.executor, "execute"):
                result = self.executor.execute(packet)

                if isinstance(result, dict):
                    return result

                return {
                    "type": "execution",
                    "source": "executor",
                    "success": True,
                    "result": result,
                    "intent": packet.get("intent"),
                    "raw_text": packet.get("raw_text"),
                    "semantic_intent": packet.get("semantic_intent"),
                }

            return {
                "type": "execution",
                "source": "orchestrator",
                "success": False,
                "reason": "executor_api_missing",
                "raw_text": packet.get("raw_text"),
            }

        except Exception as e:
            self._track("_handle_action", success=False, error=str(e))
            return {
                "type": "execution",
                "source": "executor",
                "success": False,
                "reason": "execution_error",
                "error": str(e),
                "intent": packet.get("intent"),
                "raw_text": packet.get("raw_text"),
            }

    def _handle_memory_query(self, packet):
        self._track("_handle_memory_query")

        try:
            query = packet.get("raw_text") or ""
            memory_type = packet.get("target_memory_type")

            result = self.memory_retriever.retrieve(
                query=query,
                memory_type=memory_type,
                context=packet,
            )

            if isinstance(result, dict):
                return result

            return {
                "type": "memory_candidate",
                "source": "memory_retriever",
                "success": False,
                "candidate": None,
                "reason": "memory_retriever_returned_no_packet",
                "raw_text": packet.get("raw_text"),
                "query_type": packet.get("query_type"),
                "intent": packet.get("intent"),
            }

        except Exception as e:
            self._track("_handle_memory_query", success=False, error=str(e))
            return {
                "type": "memory_candidate",
                "source": "memory_retriever",
                "success": False,
                "candidate": None,
                "reason": "memory_retriever_error",
                "error": str(e),
                "raw_text": packet.get("raw_text"),
            }

    def _handle_planning(self, packet):
        self._track("_handle_planning")

        if not self.planner:
            return {
                "type": "task_loop_result",
                "source": "orchestrator",
                "success": False,
                "reason": "planner_not_connected",
                "raw_text": packet.get("raw_text"),
            }

        try:
            plan = self.planner.plan(packet)

            if not isinstance(plan, dict):
                return {
                    "type": "task_loop_result",
                    "source": "orchestrator",
                    "success": False,
                    "reason": "planner_returned_non_packet",
                    "raw_text": packet.get("raw_text"),
                }

            if plan.get("needs_clarification"):
                return plan

            return self._run_task_loop(plan, packet)

        except Exception as e:
            self._track("_handle_planning", success=False, error=str(e))
            return {
                "type": "task_loop_result",
                "source": "orchestrator",
                "success": False,
                "reason": "planning_loop_error",
                "error": str(e),
                "raw_text": packet.get("raw_text"),
            }

    def _run_task_loop(self, plan, cognition_packet):
        self._track("_run_task_loop")

        steps = plan.get("steps") or []
        max_steps = min(len(steps), 8)

        loop_id = f"loop:{plan.get('goal', 'task')}:{id(plan)}"
        completed = []
        failed = []
        checkpoints = []

        for index, step in enumerate(steps[:max_steps], start=1):
            step_result = self._execute_atomic_step(step, plan, cognition_packet)
            verification = self._verify_atomic_step(step, step_result, plan)

            snapshot = self._save_task_checkpoint(
                loop_id=loop_id,
                plan=plan,
                step=step,
                step_result=step_result,
                verification=verification,
                index=index,
            )
            checkpoints.append(snapshot)

            if verification.get("success"):
                completed.append(step.get("id") or index)
                continue

            failed.append(
                {
                    "step": step,
                    "step_result": step_result,
                    "verification": verification,
                }
            )

            recovery = self._diagnose_failed_step(
                step=step,
                step_result=step_result,
                verification=verification,
                plan=plan,
                cognition_packet=cognition_packet,
            )

            return {
                "type": "task_loop_result",
                "source": "orchestrator",
                "success": False,
                "reason": "step_failed",
                "goal": plan.get("goal"),
                "completed_steps": completed,
                "failed_steps": failed,
                "recovery": recovery,
                "checkpoints": checkpoints,
                "raw_text": cognition_packet.get("raw_text"),
            }

        return {
            "type": "task_loop_result",
            "source": "orchestrator",
            "success": True,
            "reason": "task_loop_completed",
            "goal": plan.get("goal"),
            "completed_steps": completed,
            "failed_steps": failed,
            "checkpoints": checkpoints,
            "raw_text": cognition_packet.get("raw_text"),
        }

    def _execute_atomic_step(self, step, plan, cognition_packet):
        self._track("_execute_atomic_step")

        action = step.get("action")
        tool = step.get("tool")

        if action in {
            "define_success_criteria",
            "select_capability_path",
            "decompose_goal",
            "prepare_execution_packet",
            "summarize_plan_or_result",
        }:
            return {
                "type": "execution_result",
                "source": "orchestrator",
                "success": True,
                "action": action,
                "tool": tool,
                "data": {
                    "goal": plan.get("goal"),
                    "domain": plan.get("domain"),
                },
            }

        if action == "collect_missing_information":
            return {
                "type": "execution_result",
                "source": "orchestrator",
                "success": False,
                "action": action,
                "tool": tool,
                "reason": "needs_user_clarification",
                "missing_info": plan.get("clarification_questions", []),
            }

        if action == "handoff_to_available_tool":
            return self._handoff_plan_to_tool(step, plan, cognition_packet)

        if action == "report_capability_gap":
            return {
                "type": "execution_result",
                "source": "orchestrator",
                "success": False,
                "action": action,
                "tool": tool,
                "reason": "capability_not_available",
                "required_capabilities": plan.get("required_capabilities", []),
            }

        if action == "verify_result":
            return {
                "type": "execution_result",
                "source": "orchestrator",
                "success": True,
                "action": action,
                "tool": tool,
                "data": {"verification_deferred": True},
            }

        return {
            "type": "execution_result",
            "source": "orchestrator",
            "success": False,
            "action": action,
            "tool": tool,
            "reason": "unknown_atomic_step",
        }

    def _handoff_plan_to_tool(self, step, plan, cognition_packet):
        self._track("_handoff_plan_to_tool")

        domain = plan.get("domain")

        if domain == "web_development" and self.code_agent:
            task = {
                "type": "code_task",
                "task_kind": "generate_project",
                "project_type": "static_website",
                "project_name": plan.get("goal") or "jarvis_project",
                "requirements": cognition_packet.get("missing_info", []),
                "raw_text": cognition_packet.get("raw_text"),
                "must_verify": True,
            }
            return self.code_agent.generate(task)

        return {
            "type": "execution_result",
            "source": "orchestrator",
            "success": False,
            "action": step.get("action"),
            "tool": step.get("tool"),
            "reason": "tool_handoff_not_connected",
            "domain": domain,
        }

    def _verify_atomic_step(self, step, step_result, plan):
        self._track("_verify_atomic_step")

        if not self.verifier:
            return {
                "type": "verification_result",
                "source": "orchestrator",
                "success": False,
                "reason": "verifier_not_connected",
            }

        if step_result.get("type") == "code_result":
            target = (
                step_result.get("project_root")
                or step_result.get("project_path")
                or step_result.get("data", {}).get("project_root")
            )
            return self.verifier.verify(
                {
                    "artifact_type": "file",
                    "target": target,
                    "context": {"step": step, "plan": plan, "step_result": step_result},
                }
            )

        return self.verifier.verify(
            {
                "artifact_type": "execution_packet",
                "target": step_result,
                "context": {"step": step, "plan": plan},
            }
        )

    def _save_task_checkpoint(
        self,
        loop_id,
        plan,
        step,
        step_result,
        verification,
        index,
    ):
        self._track("_save_task_checkpoint")

        snapshot = {
            "type": "task_checkpoint",
            "loop_id": loop_id,
            "goal": plan.get("goal"),
            "step_index": index,
            "step": step,
            "step_success": step_result.get("success"),
            "verification_success": verification.get("success"),
            "step_reason": step_result.get("reason"),
            "verification_failures": verification.get("failures", []),
        }

        if self.memory:
            try:
                self.memory.remember(
                    content=str(snapshot),
                    memory_type="task_checkpoint",
                    importance=60,
                    confidence=80,
                    source="orchestrator_task_loop",
                    metadata=snapshot,
                )
            except Exception as e:
                snapshot["memory_error"] = str(e)

        return snapshot

    def _diagnose_failed_step(
        self,
        step,
        step_result,
        verification,
        plan,
        cognition_packet,
    ):
        self._track("_diagnose_failed_step")

        if not self.ai or not hasattr(self.ai, "reasoning_engine"):
            return {
                "success": False,
                "reason": "reasoning_engine_not_available_for_recovery",
            }

        reasoning_engine = self.ai.reasoning_engine

        if not hasattr(reasoning_engine, "reason"):
            return {
                "success": False,
                "reason": "reasoning_engine_reason_missing",
            }

        return reasoning_engine.reason(
            {
                "text": "Diagnose failed autonomous task step and suggest recovery.",
                "fast_intent": "unknown",
                "context": {
                    "failed_step": step,
                    "step_result": step_result,
                    "verification": verification,
                    "plan": plan,
                    "original_request": cognition_packet,
                },
            }
        )

    def _handle_clarification(self, packet):
        self._track("_handle_clarification")

        return {
            "type": "clarification",
            "source": "orchestrator",
            "success": False,
            "raw_text": packet.get("raw_text"),
            "intent": packet.get("intent"),
            "query_type": packet.get("query_type"),
            "semantic_intent": packet.get("semantic_intent"),
            "semantic_domain": packet.get("semantic_domain"),
            "confidence": packet.get("confidence"),
            "missing_info": packet.get("missing_info", []),
            "reason": "low_understanding",
        }

    def _handle_unsupported(self, packet):
        self._track("_handle_unsupported")

        return {
            "type": "unsupported",
            "source": "orchestrator",
            "success": False,
            "raw_text": packet.get("raw_text"),
            "intent": packet.get("intent"),
            "query_type": packet.get("query_type"),
            "semantic_intent": packet.get("semantic_intent"),
            "semantic_domain": packet.get("semantic_domain"),
            "confidence": packet.get("confidence"),
            "reason": "no_route_available",
        }

    def _maybe_learn_from_cognition(self, cognition_packet):
        self._track("_maybe_learn_from_cognition")

        if not self.learning_engine:
            return None

        if not isinstance(cognition_packet, dict):
            return None

        evidence = cognition_packet.get("evidence") or []
        if isinstance(evidence, str):
            evidence = [evidence]

        learned_sources = {
            "reasoning_engine.local_llm_provider",
            "reasoning_engine.teacher_model",
            "reasoning_engine.cloud_llm_provider",
        }

        should_learn = any(src in evidence for src in learned_sources)

        if not should_learn:
            return None

        semantic_intent = cognition_packet.get("semantic_intent")
        query_type = cognition_packet.get("query_type")
        raw_text = cognition_packet.get("raw_text") or cognition_packet.get(
            "normalized_text"
        )

        if not raw_text or not semantic_intent or semantic_intent == "unknown":
            return None

        learning_packet = {
            "topic": f"phrase meaning: {raw_text}",
            "content": (
                f"When user says '{raw_text}', interpret it as "
                f"semantic_intent={semantic_intent}, query_type={query_type}."
            ),
            "domain": cognition_packet.get("semantic_domain") or "semantic_mapping",
            "source": "teacher_feedback_loop",
            "confidence": cognition_packet.get("confidence", 0.6),
            "tags": [
                "semantic_mapping",
                str(semantic_intent),
                str(query_type),
            ],
            "overwrite": True,
        }

        try:
            result = self.learning_engine.learn(learning_packet)
            cognition_packet["learning_result"] = result
            return result
        except Exception as e:
            self._track("_maybe_learn_from_cognition", success=False, error=str(e))
            cognition_packet["learning_result"] = {
                "type": "learning_result",
                "success": False,
                "reason": str(e),
            }
            return cognition_packet["learning_result"]

    # =====================================================
    # SELECTOR / STATE
    # =====================================================

    def _select(self, packet, raw_text=None, intent=None):
        self._track("_select")

        print("DEBUG SELECT PACKET_TYPE:", packet.get("type"))
        print("DEBUG SELECT ANSWER_SOURCE:", packet.get("answer_source"))
        print("DEBUG SELECT KNOWLEDGE_USED:", packet.get("knowledge_used"))

        try:
            final = self.selector.select(packet)
        except Exception as e:
            self._track("_select", success=False, error=str(e))
            final = f"Internal response selection error: {e}"

        return final

    def _state_snapshot(self):
        if not self.conversation_state:
            return {}

        try:
            if hasattr(self.conversation_state, "snapshot"):
                return self.conversation_state.snapshot()

            if hasattr(self.conversation_state, "get_state"):
                return self.conversation_state.get_state()

            return dict(self.conversation_state.__dict__)

        except Exception:
            return {}

    def _update_state(
        self,
        user_input,
        intent=None,
        response=None,
        target=None,
        mode=None,
        semantic_intent=None,
        query_type=None,
        entities=None,
        context=None,
        task_packet=None,
    ):
        if not self.conversation_state:
            return

        try:
            self.conversation_state.update(
                user_input=user_input,
                intent=intent,
                response=response,
                target=target,
                mode=mode,
                semantic_intent=semantic_intent,
                query_type=query_type,
                entities=entities,
                context=context,
                task_packet=task_packet,
            )
        except TypeError:
            try:
                self.conversation_state.update(user_input, intent, response)
            except Exception:
                pass
        except Exception:
            pass

    def _needs_fast_intent_fallback(self, packet):
        if not isinstance(packet, dict):
            return True

        semantic_intent = packet.get("semantic_intent")
        confidence = packet.get("confidence", 0.0)

        try:
            confidence = float(confidence)
        except Exception:
            confidence = 0.0

        # If semantic layer understood enough, do NOT use intent engine first.
        if semantic_intent and semantic_intent != "unknown" and confidence >= 0.55:
            return False

        # Action/system shortcuts may still need fast intent fallback.
        if packet.get("needs_action"):
            return False

        if packet.get("needs_self_awareness"):
            return False

        if packet.get("needs_planning"):
            return False

        if packet.get("needs_memory"):
            return False

        return True

    # =====================================================
    # INTENT
    # =====================================================

    def _detect_intent(self, text):
        self._track("_detect_intent")

        try:
            result = self.intent_engine.detect(text)

            if isinstance(result, dict):
                return result.get("intent", "unknown")

            if isinstance(result, str):
                return result

            return "unknown"

        except Exception as e:
            self._track("_detect_intent", success=False, error=str(e))
            return "unknown"

    # =====================================================
    # DIAGNOSTICS
    # =====================================================

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="orchestrator",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
