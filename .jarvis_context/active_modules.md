# Active Modules

These are the modules most likely relevant to the current work.

## `core/request_router.py`
Classes: RequestRouter
Functions: __init__, pre_route, route

## `core/semantic_engine.py`
Classes: SemanticEngine
Functions: __init__, _candidate_text, _embed, _metadata_score, _track, best_match, clean_text, embedding_similarity, keyword_similarity, keywords, rank_candidates, rank_memories, similarity
Imports: json, math, re

## `core/system_tester.py`
Classes: SystemTester
Functions: __init__, _fail, _has_methods, _pass, _result, _test_ai_understanding, _test_capability_registry, _test_code_agent, _test_conversation_state, _test_diagnostics, _test_embedding_provider, _test_executor_contract, _test_file_plugin, _test_input_normalizer, _test_intent_engine
Imports: datetime

## `core/verifier.py`
Classes: Verifier
Functions: __init__, _check_execution_packet, _check_exists, _check_fail, _check_memory_packet, _check_non_empty, _check_pass, _check_python_syntax, _check_task_plan, _default_checks_for, _register_builtin_strategies, _report, _track, available_checks, register_strategy
Imports: datetime, os, py_compile

## `main.py`
Classes: JarvisSystem
Functions: __init__, _get_user_input, _listen, _register_modules, _should_exit, _speak, run, shutdown
Imports: agents.code_agent, ai.ai_understanding, ai.embedding_provider, ai.learning_engine, ai.local_llm_provider, ai.planner, ai.reasoning_engine, ai.response_generator, ai.self_awareness, core.background_tasks

## `modules/memory_system.py`
Classes: MemorySystem
Functions: __init__, _cosine_similarity, _create_tables, _embed, _from_json, _hash, _json, _keyword_score, _migrate_schema, _normalize, _now, _rank_locally, _recency_score, _row_to_memory, _track
Imports: datetime, hashlib, json, os, sqlite3, typing

## `modules/system_controller.py`
Classes: SystemController
Functions: __init__, _get_volume_interface, _known_apps, _normalize, _process_name, _track, click, close, close_app, get_volume, mute, open, open_app, press_key, restart
Imports: os, platform, pyautogui, pycaw.pycaw, subprocess

## `modules/vision_system.py`
Classes: VisionSystem
Functions: analyze

## `modules/voice_input.py`
Classes: VoiceInput
Functions: __init__, calibrate, listen
Imports: speech_recognition

## `modules/voice_output.py`
Classes: VoiceOutput
Functions: __init__, _async_speak, _worker_loop, close, speak
Imports: asyncio, edge_tts, os, pygame, queue, threading, uuid

## `plugins/automation_plugin.py`
Classes: AutomationPlugin
Functions: execute

## `plugins/coding_plugin.py`
Classes: CodingPlugin
Functions: execute

## `plugins/file_plugin.py`
Classes: FilePlugin
Functions: __init__, _packet, _safe_path, _track, create_folder, exists, list_folder, read_file, write_file
Imports: datetime, os

## `plugins/gaming_plugin.py`
Classes: GamingPlugin
Functions: execute

## `scripts/jarvis_context_watcher.py`
Functions: detect_changes, ensure_current_issue, load_json, main, parse_python_file, scan_project, sha256, should_skip, write_active_modules, write_changed_files, write_project_map, write_project_summary
Imports: __future__, ast, datetime, hashlib, json, pathlib

## `service/google_service.py`
Classes: GoogleService
Functions: search
Imports: webbrowser

## `service/weather.py`
Classes: WeatherService
Functions: get_weather

## `service/youtube_service.py`
Classes: YouTubeService
Functions: search
Imports: webbrowser

## `tools/contract_audit_phase1.py`
Functions: assert_keys, fail, main, ok, test_ai_understanding_fast_packets, test_selector_response_contract, test_semantic_schema, test_static_ownership_smells, test_system_tester_contract, warn
Imports: __future__, importlib, inspect, pathlib, sys, typing

## `tools/semantic_eval.py`
Functions: _as_bool, _get_nested, _load_json, _match_expected, _project_root, build_pipeline, main, run_case
Imports: ai.ai_understanding, argparse, collections, core.input_normalizer, core.intent_engine, core.semantic_engine, json, os, pathlib, sys
