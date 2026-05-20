# =========================================================
# FILE: core/system_tester.py
# JARVIS v3.5 — CONTRACT BASED SYSTEM TESTER
# =========================================================
#
# CONTRACT:
# - Fake pass nahi
# - Final response nahi
# - Action execute nahi karega unless safe test ho
# - Har module ke public contract ko test karega
# - Future features ke liye test registry expandable rahegi
# =========================================================
from datetime import datetime


class SystemTester:
    VERSION = "3.5-contract-test-runner"

    def __init__(
        self,
        diagnostics=None,
        modules=None,
    ):
        self.diagnostics = diagnostics
        self.modules = modules or {}
        print("\nSYSTEM TESTER READY")

    # =====================================================
    # MAIN TEST API
    # =====================================================

    def self_test(self):
        self._track("self_test")

        results = []

        tests = [
            self._test_diagnostics,
            self._test_input_normalizer,
            self._test_intent_engine,
            self._test_ai_understanding,
            self._test_capability_registry,
            self._test_planner,
            self._test_verifier,
            self._test_file_plugin,
            self._test_code_agent,
            self._test_semantic_routes,
            self._test_conversation_state,
            self._test_memory_validator,
            self._test_knowledge_base,
            self._test_learning_engine,
            self._test_response_generator,
            self._test_memory_system,
            self._test_embedding_provider,
            self._test_semantic_engine,
            self._test_reasoning_engine,
            self._test_brain_contract,
            self._test_cognitive_selector,
            self._test_executor_contract,
            self._test_self_awareness,
            self._test_runtime_map,
        ]

        for test in tests:
            try:
                results.append(test())
            except Exception as e:
                results.append(
                    self._result(
                        name=test.__name__,
                        passed=False,
                        detail=str(e),
                    )
                )

        passed = [r for r in results if r["passed"]]
        failed = [r for r in results if not r["passed"]]

        return {
            "type": "system_test",
            "success": True,
            "passed": len(passed),
            "failed": len(failed),
            "failed_systems": [r["name"] for r in failed],
            "details": results,
        }

    # =====================================================
    # TESTS
    # =====================================================

    def _test_diagnostics(self):
        diag = self.modules.get("diagnostics") or self.diagnostics

        if not diag:
            return self._fail("diagnostics", "diagnostics_missing")

        required = ["track_function", "observe", "register_module", "snapshot"]

        return self._has_methods("diagnostics", diag, required)

    def _test_input_normalizer(self):
        normalizer = self.modules.get("input_normalizer")

        if not normalizer:
            return self._fail("input_normalizer", "input_normalizer_missing")

        if not hasattr(normalizer, "normalize"):
            return self._fail("input_normalizer", "normalize_missing")

        tests = {
            "hello jarvis": "hello",
            "hu r u": "how are you",
            "jarvish helth test": "health test",
        }

        for raw, expected in tests.items():
            packet = normalizer.normalize(
                raw_text=raw,
                input_source="test",
            )

            got = packet.get("normalized_text")

            if got != expected:
                return self._fail(
                    "input_normalizer",
                    f"'{raw}' expected '{expected}', got '{got}'",
                )

        return self._pass("input_normalizer")

    def _test_intent_engine(self):
        engine = self.modules.get("intent_engine")

        if not engine:
            return self._fail("intent_engine", "intent_engine_missing")

        if not hasattr(engine, "detect"):
            return self._fail("intent_engine", "detect_missing")

        tests = {
            "hello": "greeting",
            "volume badhao": "volume_up",
            "system test": "system_test",
            "mujhe coffee pasand hai": "remember_fact",
            "batao mujhe kya pasand hai": "ask_preferences",
        }

        for text, expected in tests.items():
            got = engine.detect(text)
            if got != expected:
                return self._fail(
                    "intent_engine",
                    f"'{text}' expected {expected}, got {got}",
                )

        return self._pass("intent_engine")

    def _test_ai_understanding(self):
        ai = self.modules.get("ai_understanding")

        if not ai:
            return self._fail("ai_understanding", "ai_understanding_missing")

        if not hasattr(ai, "understand"):
            return self._fail("ai_understanding", "understand_missing")

        packet = ai.understand(
            raw_text="mujhe coffee pasand hai",
            intent="remember_fact",
        )

        required_keys = {
            "type",
            "raw_text",
            "intent",
            "query_type",
            "needs_memory",
            "should_save_memory",
            "needs_action",
            "needs_self_awareness",
            "confidence",
        }

        missing = required_keys - set(packet.keys())

        if missing:
            return self._fail("ai_understanding", f"missing_keys:{missing}")

        if not packet.get("should_save_memory"):
            return self._fail("ai_understanding", "memory_statement_not_detected")

        return self._pass("ai_understanding")

    def _test_capability_registry(self):
        registry = self.modules.get("capability_registry")

        if not registry:
            return self._fail("capability_registry", "capability_registry_missing")

        required = [
            "list_all",
            "get",
            "exists",
            "find_by_domain",
            "best_for",
            "register",
            "health_snapshot",
            "mark_success",
        ]

        check = self._has_methods("capability_registry", registry, required)

        if not check["passed"]:
            return check

        all_caps = registry.list_all()

        if not isinstance(all_caps, list):
            return self._fail("capability_registry", "list_all_not_list")

        if not registry.exists("memory_recall"):
            return self._fail("capability_registry", "memory_recall_missing")

        best_memory = registry.best_for("memory", offline_only=True)

        if not best_memory:
            return self._fail("capability_registry", "best_memory_capability_missing")

        snapshot = registry.health_snapshot()

        if not isinstance(snapshot, dict):
            return self._fail("capability_registry", "health_snapshot_not_packet")

        if snapshot.get("type") != "capability_registry":
            return self._fail("capability_registry", "wrong_snapshot_type")

        return self._pass("capability_registry")

    def _test_planner(self):
        planner = self.modules.get("planner")
        ai = self.modules.get("ai_understanding")

        if not planner:
            return self._fail("planner", "planner_missing")

        if not ai:
            return self._fail("planner", "ai_understanding_missing")

        required = [
            "plan",
        ]

        check = self._has_methods("planner", planner, required)

        if not check["passed"]:
            return check

        semantic_cases = [
            "portfolio website banao",
            "rust ownership samjhao",
            "mera app banao",
            "code error fix karo",
        ]

        for text in semantic_cases:
            cognition = ai.understand(
                raw_text=text,
                intent="unknown",
            )

            result = planner.plan(cognition)

            if not isinstance(result, dict):
                return self._fail("planner", f"non_packet_result:{text}")

            if result.get("type") != "task_plan":
                return self._fail("planner", f"wrong_packet_type:{text}")

            if not result.get("success"):
                return self._fail("planner", f"planning_failed:{text}")

            if "steps" not in result:
                return self._fail("planner", f"missing_steps:{text}")

        return self._pass("planner")

    def _test_verifier(self):
        verifier = self.modules.get("verifier")

        if not verifier:
            return self._fail("verifier", "verifier_missing")

        required = [
            "verify",
            "register_strategy",
            "available_checks",
        ]

        check = self._has_methods("verifier", verifier, required)

        if not check["passed"]:
            return check

        plan_packet = {
            "type": "task_plan",
            "success": True,
            "steps": [{"id": "s1", "action": "test_step", "tool": "planner"}],
        }

        result = verifier.verify(
            {
                "artifact_type": "task_plan",
                "target": plan_packet,
            }
        )

        if not isinstance(result, dict):
            return self._fail("verifier", "verification_not_packet")

        if result.get("type") != "verification_result":
            return self._fail("verifier", "wrong_packet_type")

        if result.get("success") is not True:
            return self._fail("verifier", f"verification_failed:{result}")

        return self._pass("verifier")

    def _test_file_plugin(self):
        file_plugin = self.modules.get("file_plugin")

        if not file_plugin:
            return self._fail("file_plugin", "file_plugin_missing")

        required = [
            "create_folder",
            "write_file",
            "read_file",
            "exists",
            "list_folder",
        ]

        check = self._has_methods("file_plugin", file_plugin, required)

        if not check["passed"]:
            return check

        folder_result = file_plugin.create_folder("system_test_file_plugin")

        if not folder_result.get("success"):
            return self._fail("file_plugin", "folder_create_failed")

        write_result = file_plugin.write_file(
            "system_test_file_plugin/test.txt",
            "jarvis file plugin test",
            overwrite=True,
        )

        if not write_result.get("success"):
            return self._fail("file_plugin", "write_file_failed")

        read_result = file_plugin.read_file("system_test_file_plugin/test.txt")

        if not read_result.get("success"):
            return self._fail("file_plugin", "read_file_failed")

        if read_result.get("data", {}).get("content") != "jarvis file plugin test":
            return self._fail("file_plugin", "read_content_mismatch")

        exists_result = file_plugin.exists("system_test_file_plugin/test.txt")

        if not exists_result.get("data", {}).get("exists"):
            return self._fail("file_plugin", "exists_check_failed")

        return self._pass("file_plugin")

    def _test_code_agent(self):
        code_agent = self.modules.get("code_agent")

        if not code_agent:
            return self._fail("code_agent", "code_agent_missing")

        required = [
            "generate",
            "register_generator",
            "available_generators",
        ]

        check = self._has_methods("code_agent", code_agent, required)

        if not check["passed"]:
            return check

        result = code_agent.generate(
            {
                "task_kind": "generate_project",
                "project_type": "static_website",
                "project_name": "system_test_site",
                "title": "System Test Site",
                "overwrite": True,
            }
        )

        if not isinstance(result, dict):
            return self._fail("code_agent", "non_packet_result")

        if result.get("type") != "code_result":
            return self._fail("code_agent", "wrong_packet_type")

        if result.get("success") is not True:
            return self._fail("code_agent", f"generation_failed:{result}")

        files = result.get("files_created", [])

        if len(files) < 3:
            return self._fail("code_agent", "expected_files_missing")

        if not result.get("verification_needed"):
            return self._fail("code_agent", "verification_flag_missing")

        return self._pass("code_agent")

    def _test_semantic_routes(self):
        ai = self.modules.get("ai_understanding")

        if not ai:
            return self._fail("semantic_routes", "ai_understanding_missing")

        tests = {
            "portfolio website banao": "website_build_request",
            "landing page create karo": "website_build_request",
            "rust ownership samjhao": "learning_request",
            "mera app banao": "app_build_request",
            "code error fix karo": "code_debug_request",
        }

        for text, expected_semantic in tests.items():
            packet = ai.understand(
                raw_text=text,
                intent="unknown",
            )

            got = packet.get("semantic_intent")

            if got != expected_semantic:
                return self._fail(
                    "semantic_routes",
                    f"'{text}' expected {expected_semantic}, got {got}",
                )

        return self._pass("semantic_routes")

    def _test_conversation_state(self):
        state = self.modules.get("conversation_state")

        if not state:
            return self._fail("conversation_state", "conversation_state_missing")

        required = ["update", "snapshot", "resolve_reference"]

        check = self._has_methods("conversation_state", state, required)

        if not check["passed"]:
            return check

        state.update("notepad kholo", intent="open_app", target="notepad")
        snap = state.snapshot()

        if snap.get("active_app") != "notepad":
            return self._fail("conversation_state", "active_app_not_tracked")

        return self._pass("conversation_state")

    def _test_memory_validator(self):
        validator = self.modules.get("memory_validator")

        if not validator:
            return self._fail("memory_validator", "memory_validator_missing")

        required = [
            "should_save",
            "detect_memory_type",
            "importance_for",
            "filter_memories",
            "is_valid_content",
        ]

        check = self._has_methods("memory_validator", validator, required)

        if not check["passed"]:
            return check

        if not validator.should_save("mujhe coffee pasand hai"):
            return self._fail("memory_validator", "preference_not_saved")

        if validator.should_save("hello"):
            return self._fail("memory_validator", "garbage_saved")

        if validator.detect_memory_type("mujhe coffee pasand hai") != "preference":
            return self._fail("memory_validator", "preference_type_failed")

        return self._pass("memory_validator")

    def _test_knowledge_base(self):
        kb = self.modules.get("knowledge_base")

        if not kb:
            return self._fail("knowledge_base", "knowledge_base_missing")

        required = [
            "add_knowledge",
            "get",
            "search",
            "exists",
            "delete",
            "stats",
        ]

        check = self._has_methods("knowledge_base", kb, required)

        if not check["passed"]:
            return check

        topic = "system_test_knowledge_topic"

        kb.delete(topic)

        added = kb.add_knowledge(
            topic=topic,
            content="System test knowledge content",
            domain="system_test",
            source="test",
        )

        if not added.get("success"):
            return self._fail("knowledge_base", "add_knowledge_failed")

        fetched = kb.get(topic)

        if not fetched.get("success"):
            return self._fail("knowledge_base", "get_failed")

        searched = kb.search(query="system_test_knowledge", domain="system_test")

        if not searched.get("success"):
            return self._fail("knowledge_base", "search_failed")

        results = searched.get("data", {}).get("results", [])

        if not results:
            return self._fail("knowledge_base", "search_empty")

        exists = kb.exists(topic)

        if not exists.get("data", {}).get("exists"):
            return self._fail("knowledge_base", "exists_failed")

        kb.delete(topic)

        return self._pass("knowledge_base")

    def _test_learning_engine(self):
        learning = self.modules.get("learning_engine")
        kb = self.modules.get("knowledge_base")

        if not learning:
            return self._fail("learning_engine", "learning_engine_missing")

        if not kb:
            return self._fail("learning_engine", "knowledge_base_missing")

        required = [
            "learn",
            "recall_learning",
        ]

        check = self._has_methods("learning_engine", learning, required)

        if not check["passed"]:
            return check

        topic = "system_test_learning_topic"

        kb.delete(topic)

        result = learning.learn(
            {
                "topic": topic,
                "content": "Learning engine stores structured reusable knowledge.",
                "domain": "system_test",
                "source": "test",
                "confidence": 0.8,
                "overwrite": True,
            }
        )

        if not isinstance(result, dict):
            return self._fail("learning_engine", "learn_not_packet")

        if result.get("type") != "learning_result":
            return self._fail("learning_engine", "wrong_packet_type")

        if result.get("success") is not True:
            return self._fail("learning_engine", f"learn_failed:{result}")

        recalled = learning.recall_learning(
            query="structured reusable knowledge",
            domain="system_test",
            limit=3,
        )

        if not recalled.get("success"):
            return self._fail("learning_engine", "recall_failed")

        results = recalled.get("data", {}).get("results", [])

        if not results:
            return self._fail("learning_engine", "recall_empty")

        kb.delete(topic)

        return self._pass("learning_engine")

    def _test_response_generator(self):
        generator = self.modules.get("response_generator")

        if not generator:
            return self._fail("response_generator", "response_generator_missing")

        required = ["generate"]

        check = self._has_methods("response_generator", generator, required)

        if not check["passed"]:
            return check

        result = generator.generate(
            {
                "response_goal": "present_status",
                "facts": {"status": "ok"},
                "tone": "helpful",
                "language_hint": "hinglish",
            }
        )

        if not isinstance(result, dict):
            return self._fail("response_generator", "not_packet")

        if result.get("type") != "generated_response":
            return self._fail("response_generator", "wrong_packet_type")

        if not result.get("text"):
            return self._fail("response_generator", "empty_text")

        return self._pass("response_generator")

    def _test_memory_system(self):
        memory = self.modules.get("memory_system")

        if not memory:
            return self._fail("memory_system", "memory_system_missing")

        required = [
            "remember",
            "recall",
            "contextual_recall",
            "weighted_reasoning",
            "forget",
        ]

        check = self._has_methods("memory_system", memory, required)

        if not check["passed"]:
            return check

        test_text = f"system test memory coffee preference {datetime.now().timestamp()}"

        saved = memory.remember(
            content=test_text,
            memory_type="preference",
            importance=50,
            metadata={"test": True},
        )

        if not saved:
            return self._fail("memory_system", "remember_failed")

        recalled = memory.contextual_recall(
            text="coffee preference",
            memory_type="preference",
            limit=5,
        )

        if not recalled:
            return self._fail("memory_system", "contextual_recall_failed")

        memory.forget(content=test_text)

        return self._pass("memory_system")

    def _test_embedding_provider(self):
        provider = self.modules.get("embedding_provider")

        if not provider:
            return self._fail("embedding_provider", "missing")

        if not hasattr(provider, "encode"):
            return self._fail("embedding_provider", "encode_missing")

        result = provider.health()

        if not isinstance(result, dict):
            return self._fail("embedding_provider", "health_invalid")

        return self._pass("embedding_provider")

    def _test_semantic_engine(self):
        semantic = self.modules.get("semantic_engine")

        if not semantic:
            return self._fail("semantic_engine", "semantic_engine_missing")

        required = ["rank_memories", "similarity", "keywords", "clean_text"]

        check = self._has_methods("semantic_engine", semantic, required)

        if not check["passed"]:
            return check

        memories = [
            {"content": "mujhe coffee pasand hai", "memory_type": "preference"},
            {"content": "mera goal jarvis banana hai", "memory_type": "goal"},
        ]

        ranked = semantic.rank_memories("coffee", memories, limit=2)

        if not ranked:
            return self._fail("semantic_engine", "ranking_failed")

        if "coffee" not in ranked[0]["content"]:
            return self._fail("semantic_engine", "ranking_wrong_memory")

        candidates = [
            {
                "id": "web",
                "name": "website_build_request",
                "description": "Build or design a website, landing page, portfolio site, or web page.",
                "domain": "web_development",
                "tags": ["website", "portfolio", "landing_page"],
            },
            {
                "id": "learn",
                "name": "learning_request",
                "description": "Teach, explain, or help learn a programming concept or topic.",
                "domain": "learning",
                "tags": ["learn", "teach", "explain"],
            },
        ]

        match = semantic.best_match(
            query="portfolio website banao",
            candidates=candidates,
            text_fields=["name", "description", "domain", "tags"],
            id_field="id",
            threshold=0.25,
        )

        if not match.get("success"):
            return self._fail("semantic_engine", f"generic_match_failed:{match}")

        best = match.get("best", {})

        if best.get("_match_id") != "web":
            return self._fail("semantic_engine", f"wrong_generic_match:{best}")

        return self._pass("semantic_engine")

    def _test_reasoning_engine(self):
        reasoning = self.modules.get("reasoning_engine")
        ai = self.modules.get("ai_understanding")

        if not reasoning:
            return self._fail("reasoning_engine", "reasoning_engine_missing")

        required = ["extract_meaning"]
        check = self._has_methods("reasoning_engine", reasoning, required)

        if not check["passed"]:
            return check

        if not ai:
            return self._fail("reasoning_engine", "ai_understanding_missing")

        candidates = list(getattr(ai, "semantic_catalog", {}).values())
        result = reasoning.extract_meaning(
            {
                "text": "portfolio website banao",
                "fast_intent": "unknown",
                "candidates": candidates,
            }
        )

        if not isinstance(result, dict):
            return self._fail("reasoning_engine", "result_not_packet")

        if result.get("type") != "meaning_result":
            return self._fail("reasoning_engine", "wrong_packet_type")

        if not result.get("success"):
            return self._fail("reasoning_engine", f"meaning_extract_failed:{result}")

        if result.get("semantic_intent") != "website_build_request":
            return self._fail("reasoning_engine", f"wrong_meaning:{result}")

        return self._pass("reasoning_engine")

    def _test_brain_contract(self):
        brain = self.modules.get("brain")

        if not brain:
            return self._fail("brain", "brain_missing")

        if not hasattr(brain, "think"):
            return self._fail("brain", "think_missing")

        packet = {
            "type": "cognition_packet",
            "raw_text": "batao mujhe kya pasand hai",
            "intent": "ask_preferences",
            "query_type": "preference_question",
            "target_memory_type": "preference",
            "needs_memory": True,
            "confidence": 0.85,
            "input_source": "text",
        }

        result = brain.think(packet)

        if result is None:
            return self._pass("brain")

        if not isinstance(result, dict):
            return self._fail("brain", "brain_return_not_packet")

        if result.get("type") != "memory_candidate":
            return self._fail("brain", "wrong_packet_type")

        return self._pass("brain")

    def _test_cognitive_selector(self):
        selector = self.modules.get("cognitive_selector")

        if not selector:
            return self._fail("cognitive_selector", "selector_missing")

        if not hasattr(selector, "select"):
            return self._fail("cognitive_selector", "select_missing")

        output = selector.select(
            {
                "type": "memory_candidate",
                "success": True,
                "candidate": "mujhe coffee pasand hai",
            }
        )

        if not isinstance(output, str):
            return self._fail("cognitive_selector", "output_not_string")

        if not output:
            return self._fail("cognitive_selector", "empty_output")

        return self._pass("cognitive_selector")

    def _test_executor_contract(self):
        executor = self.modules.get("executor")

        if not executor:
            return self._fail("executor", "executor_missing")

        if not hasattr(executor, "execute"):
            return self._fail("executor", "execute_missing")

        result = executor.execute(
            {
                "type": "cognition_packet",
                "intent": "__test_unknown_action__",
                "raw_text": "test action",
            }
        )

        if not isinstance(result, dict):
            return self._fail("executor", "executor_return_not_packet")

        if result.get("type") != "execution":
            return self._fail("executor", "wrong_packet_type")

        return self._pass("executor")

    def _test_self_awareness(self):
        sa = self.modules.get("self_awareness")

        if not sa:
            return self._fail("self_awareness", "self_awareness_missing")

        required = ["answer_self_query", "inspect"]

        check = self._has_methods("self_awareness", sa, required)

        if not check["passed"]:
            return check

        packet = sa.inspect()

        if not isinstance(packet, dict):
            return self._fail("self_awareness", "inspect_not_packet")

        if packet.get("type") != "self_awareness":
            return self._fail("self_awareness", "wrong_packet_type")

        return self._pass("self_awareness")

    def _test_runtime_map(self):
        diag = self.modules.get("diagnostics") or self.diagnostics

        if not diag:
            return self._fail("runtime_map", "diagnostics_missing")

        if not hasattr(diag, "snapshot"):
            return self._fail("runtime_map", "snapshot_missing")

        snap = diag.snapshot()

        required = {"system", "modules", "functions", "failures", "observations"}

        missing = required - set(snap.keys())

        if missing:
            return self._fail("runtime_map", f"runtime_schema_missing:{missing}")

        return self._pass("runtime_map")

    # =====================================================
    # HELPERS
    # =====================================================

    def _has_methods(self, name, obj, methods):
        missing = [m for m in methods if not hasattr(obj, m)]

        if missing:
            return self._fail(name, f"missing_methods:{missing}")

        return self._pass(name)

    def _pass(self, name, detail="ok"):
        return self._result(name, True, detail)

    def _fail(self, name, detail):
        return self._result(name, False, detail)

    def _result(self, name, passed, detail):
        return {
            "name": name,
            "passed": bool(passed),
            "detail": detail,
        }

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="system_tester",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
