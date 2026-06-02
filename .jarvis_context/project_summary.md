# JARVIS Compressed Project Summary

Generated: 2026-06-02T19:31:35
Python files scanned: 44

## Important Modules
- `ai/ai_understanding.py` — classes: AIUnderstanding | functions: __init__, _action_schema_query_type, _derive_route_flags, _extract_meaning, _extract_target
- `ai/planner.py` — classes: Planner | functions: __init__, _build_generic_steps, _capabilities_for, _estimate_complexity, _fail
- `ai/reasoning_engine.py` — classes: ReasoningEngine | functions: __init__, _ask_local_llm_provider, _ask_model, _ask_teacher_for_answer, _build_semantic_catalog
- `core/cognitive_selector.py` — classes: CognitiveSelector | functions: __init__, _assess, _build_response_request, _confidence_value, _final_safety_pass
- `core/conversation_state.py` — classes: ConversationState | functions: __init__, _add_turn, _clean, _detect_reference_targets, _detect_topic
- `core/knowledge_base.py` — classes: KnowledgeBase | functions: __init__, _init_db, _now, _packet, _safe_json
- `core/memory_retriever.py` — classes: MemoryRetriever | functions: __init__, _fetch_raw_memories, _item_get, _item_text, _lexical_score
- `core/memory_validator.py` — classes: MemoryValidator | functions: __init__, _explicit_memory_request, _is_assistant_profile_fact, _is_command, _is_garbage
- `core/orchestrator.py` — classes: Orchestrator | functions: __init__, _build_cognition_packet, _build_route_handlers, _detect_intent, _diagnose_failed_step
- `core/system_tester.py` — classes: SystemTester | functions: __init__, _fail, _has_methods, _pass, _result
- `modules/memory_system.py` — classes: MemorySystem | functions: __init__, _cosine_similarity, _create_tables, _embed, _from_json