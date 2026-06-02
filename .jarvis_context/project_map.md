# JARVIS Project Map

Generated: 2026-06-02T19:31:35
Python files: 44

## agents/code_agent.py
Classes: CodeAgent
Functions: __init__, _fail, _generate_static_website, _register_builtin_generators, _safe_project_name, _slug, _static_website_files, _track, available_generators, generate, register_generator
Imports: datetime

## ai/ai_understanding.py
Classes: AIUnderstanding
Functions: __init__, _action_schema_query_type, _derive_route_flags, _extract_meaning, _extract_target, _extract_value, _infer_task_intent, _needs_action, _needs_memory, _normalize, _resolve_conversation_reference, _should_save_memory, _target_memory_type, _track, build_fast_packet
Imports: ai.reasoning_engine, ai.semantic_schema, re, typing

## ai/embedding_provider.py
Classes: EmbeddingProvider
Functions: __init__, _cache_key, _load_cache, _now, _packet, _save_cache, _track, cosine_similarity, encode, encode_batch, health, load_model, similarity
Imports: datetime, hashlib, json, os, sentence_transformers

## ai/learning_engine.py
Classes: LearningEngine
Functions: __init__, _confidence, _fail, _summarize, _track, learn, recall_learning
Imports: datetime

## ai/local_llm_provider.py
Classes: CloudLLMProvider, LocalLLMProvider
Functions: __init__, available, extract_meaning, generate
Imports: json, os, requests

## ai/planner.py
Classes: Planner
Functions: __init__, _build_generic_steps, _capabilities_for, _estimate_complexity, _fail, _infer_domain, _infer_goal, _missing_info, _questions_for, _requires_verification, _risks_for, _rollback_plan, _step, _track, plan
Imports: datetime

## ai/reasoning_engine.py
Classes: ReasoningEngine
Functions: __init__, _ask_local_llm_provider, _ask_model, _ask_teacher_for_answer, _build_semantic_catalog, _confidence, _context_item_text, _context_overlap, _direct_guard, _fail, _from_fast_intent, _infer_semantic_intent_from_context, _layer_fail, _lightweight_text_guard, _match_from_context
Imports: datetime, json

## ai/response_generator.py
Classes: ResponseGenerator
Functions: __init__, _fail, _fill_slots, _from_learned_policy, _from_local_model, _from_teacher_model, _layer_fail, _learn_response_policy, _offline_fallback, _policy_topic, _result, _safe_key, _teacher_safe_request, _track, generate
Imports: datetime

## ai/self_awareness.py
Classes: SelfAwareness
Functions: __init__, _capability_packet, _failure_packet, _health_packet, _identity_packet, _query_type, _read_runtime, _track, answer_self_query, detect_query, inspect
Imports: datetime, json, os

## ai/semantic_schema.py
Functions: build_packet, certainty_from_confidence, clamp_confidence
Imports: copy, typing

## config.py

## core/background_tasks.py
Classes: BackgroundTasks
Functions: __init__, _add_alert, _track, curiosity_signal, get_alerts, has_alerts, monitor_system, self_desire_signal, tick
Imports: psutil, time

## core/capability_registry.py
Classes: CapabilityRegistry
Functions: __init__, _register_builtin, _track, best_for, exists, find_by_domain, get, health_snapshot, list_all, mark_success, register
Imports: datetime

## core/cognitive_selector.py
Classes: CognitiveSelector
Functions: __init__, _assess, _build_response_request, _confidence_value, _final_safety_pass, _generate, _is_usable_generated_response, _language_hint, _safe_fallback, _track, select

## core/context_assembler.py
Classes: ContextAssembler
Functions: __init__, _knowledge_context, _memory_context, _state_snapshot, _track, assemble

## core/conversation_state.py
Classes: ConversationState
Functions: __init__, _add_turn, _clean, _detect_reference_targets, _detect_topic, _important_entities, _merge_context, _merge_entities, _normalize, _now, _refresh_rolling_summary, _set_entity, _track, _track_unresolved, add_assistant_turn
Imports: collections, copy, datetime, typing

## core/diagnostics.py
Classes: Diagnostics
Functions: __init__, _ensure_schema, _load_or_new, _new_runtime, _save, mark_inactive, observe, register_module, self_test, snapshot, track_function
Imports: datetime, json, os

## core/executor.py
Classes: Executor
Functions: __init__, _automation, _close_app, _fail, _get_volume, _mute, _ok, _open_app, _plugin, _query, _require_controller, _restart, _search, _set_volume, _shutdown

## core/input_normalizer.py
Classes: InputNormalizer
Functions: __init__, _basic_cleanup, _language_hint, _track, clean_text, normalize
Imports: datetime, re

## core/intent_engine.py
Classes: IntentEngine
Functions: __init__, _is_capabilities, _is_close_app, _is_goal_question, _is_greeting, _is_memory_question, _is_memory_statement, _is_mute, _is_open_app, _is_preference_question, _is_restart, _is_search, _is_self_identity, _is_shutdown, _is_sleep
Imports: re

## core/knowledge_base.py
Classes: KnowledgeBase
Functions: __init__, _init_db, _now, _packet, _safe_json, _track, add_knowledge, delete, exists, get, search, stats
Imports: datetime, json, os, sqlite3

## core/memory_retriever.py
Classes: MemoryRetriever
Functions: __init__, _fetch_raw_memories, _item_get, _item_text, _lexical_score, _normalize_items, _packet, _rank, _safe_float, _score, _track, retrieve

## core/memory_validator.py
Classes: MemoryValidator
Functions: __init__, _explicit_memory_request, _is_assistant_profile_fact, _is_command, _is_garbage, _is_goal, _is_identity_fact, _is_preference, _is_project_fact, _is_question, _is_skill, _match, _normalize, _track, detect_memory_type
Imports: re

## core/orchestrator.py
Classes: Orchestrator
Functions: __init__, _build_cognition_packet, _build_route_handlers, _detect_intent, _diagnose_failed_step, _dispatch, _execute_atomic_step, _fast_cognition_packet, _handle_action, _handle_clarification, _handle_direct_response, _handle_memory_query, _handle_memory_save, _handle_planning, _handle_self_awareness
Imports: core

## core/request_router.py
Classes: RequestRouter
Functions: __init__, pre_route, route

## core/semantic_engine.py
Classes: SemanticEngine
Functions: __init__, _candidate_text, _embed, _metadata_score, _track, best_match, clean_text, embedding_similarity, keyword_similarity, keywords, rank_candidates, rank_memories, similarity
Imports: json, math, re

## core/system_tester.py
Classes: SystemTester
Functions: __init__, _fail, _has_methods, _pass, _result, _test_ai_understanding, _test_capability_registry, _test_code_agent, _test_conversation_state, _test_diagnostics, _test_embedding_provider, _test_executor_contract, _test_file_plugin, _test_input_normalizer, _test_intent_engine
Imports: datetime

## core/verifier.py
Classes: Verifier
Functions: __init__, _check_execution_packet, _check_exists, _check_fail, _check_memory_packet, _check_non_empty, _check_pass, _check_python_syntax, _check_task_plan, _default_checks_for, _register_builtin_strategies, _report, _track, available_checks, register_strategy
Imports: datetime, os, py_compile

## main.py
Classes: JarvisSystem
Functions: __init__, _get_user_input, _listen, _register_modules, _should_exit, _speak, run, shutdown
Imports: agents.code_agent, ai.ai_understanding, ai.embedding_provider, ai.learning_engine, ai.local_llm_provider, ai.planner, ai.reasoning_engine, ai.response_generator, ai.self_awareness, core.background_tasks

## modules/memory_system.py
Classes: MemorySystem
Functions: __init__, _cosine_similarity, _create_tables, _embed, _from_json, _hash, _json, _keyword_score, _migrate_schema, _normalize, _now, _rank_locally, _recency_score, _row_to_memory, _track
Imports: datetime, hashlib, json, os, sqlite3, typing

## modules/system_controller.py
Classes: SystemController
Functions: __init__, _get_volume_interface, _known_apps, _normalize, _process_name, _track, click, close, close_app, get_volume, mute, open, open_app, press_key, restart
Imports: os, platform, pyautogui, pycaw.pycaw, subprocess

## modules/vision_system.py
Classes: VisionSystem
Functions: analyze

## modules/voice_input.py
Classes: VoiceInput
Functions: __init__, calibrate, listen
Imports: speech_recognition

## modules/voice_output.py
Classes: VoiceOutput
Functions: __init__, _async_speak, _worker_loop, close, speak
Imports: asyncio, edge_tts, os, pygame, queue, threading, uuid

## plugins/automation_plugin.py
Classes: AutomationPlugin
Functions: execute

## plugins/coding_plugin.py
Classes: CodingPlugin
Functions: execute

## plugins/file_plugin.py
Classes: FilePlugin
Functions: __init__, _packet, _safe_path, _track, create_folder, exists, list_folder, read_file, write_file
Imports: datetime, os

## plugins/gaming_plugin.py
Classes: GamingPlugin
Functions: execute

## scripts/jarvis_context_watcher.py
Functions: detect_changes, ensure_current_issue, load_json, main, parse_python_file, scan_project, sha256, should_skip, write_active_modules, write_changed_files, write_project_map, write_project_summary
Imports: __future__, ast, datetime, hashlib, json, pathlib

## service/google_service.py
Classes: GoogleService
Functions: search
Imports: webbrowser

## service/weather.py
Classes: WeatherService
Functions: get_weather

## service/youtube_service.py
Classes: YouTubeService
Functions: search
Imports: webbrowser

## tools/contract_audit_phase1.py
Functions: assert_keys, fail, main, ok, test_ai_understanding_fast_packets, test_selector_response_contract, test_semantic_schema, test_static_ownership_smells, test_system_tester_contract, warn
Imports: __future__, importlib, inspect, pathlib, sys, typing

## tools/semantic_eval.py
Functions: _as_bool, _get_nested, _load_json, _match_expected, _project_root, build_pipeline, main, run_case
Imports: ai.ai_understanding, argparse, collections, core.input_normalizer, core.intent_engine, core.semantic_engine, json, os, pathlib, sys
