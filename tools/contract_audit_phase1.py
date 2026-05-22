"""
JARVIS Phase 1 Contract Audit - read-only.
Run from project root:
    python tools/contract_audit_phase1.py
or:
    python contract_audit_phase1.py
"""

from __future__ import annotations

import importlib
import inspect
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

REQUIRED_PACKET_KEYS = {
    "type",
    "source",
    "success",
    "confidence",
}

REQUIRED_COGNITION_KEYS = {
    "type",
    "raw_text",
    "normalized_text",
    "intent",
    "fast_intent",
    "semantic_intent",
    "query_type",
    "schema_query_type",
    "confidence",
    "needs_memory",
    "should_save_memory",
    "needs_action",
    "needs_self_awareness",
    "needs_direct_response",
    "needs_planning",
    "needs_tools",
    "needs_clarification",
    "entities",
    "missing_info",
}

LEGACY_QUERY_TYPES = {
    "greeting",
    "farewell",
    "presence_check",
    "social_status_question",
    "assistant_identity_question",
    "runtime_question",
    "system_test_request",
    "action_request",
    "preference_question",
    "goal_question",
    "memory_question",
    "memory_statement",
    "task_continuation",
    "reference_resolution",
}

failures: List[str] = []
warnings: List[str] = []
passes: List[str] = []


def ok(name: str) -> None:
    passes.append(name)


def fail(name: str, detail: str) -> None:
    failures.append(f"{name}: {detail}")


def warn(name: str, detail: str) -> None:
    warnings.append(f"{name}: {detail}")


def assert_keys(name: str, packet: Dict[str, Any], keys: set[str]) -> None:
    missing = sorted(k for k in keys if k not in packet)
    if missing:
        fail(name, f"missing keys {missing}")
    else:
        ok(name)


def test_semantic_schema() -> None:
    try:
        schema = importlib.import_module("ai.semantic_schema")
        query_types = getattr(schema, "QUERY_TYPES")
    except Exception as e:
        fail("semantic_schema_import", repr(e))
        return

    missing = sorted(q for q in LEGACY_QUERY_TYPES if q not in query_types)
    if missing:
        fail("semantic_schema_legacy_query_types", f"missing {missing}")
    else:
        ok("semantic_schema_legacy_query_types")


def test_ai_understanding_fast_packets() -> None:
    try:
        AIUnderstanding = importlib.import_module("ai.ai_understanding").AIUnderstanding
        ai = AIUnderstanding()
    except Exception as e:
        fail("ai_understanding_import", repr(e))
        return

    cases: List[Tuple[str, str, str, str, bool]] = [
        ("hello", "greeting", "greeting", "greeting", True),
        ("system test kro", "system_test", "system_test", "system_test_request", False),
        ("exit", "shutdown", "action_request", "action_request", False),
    ]

    for text, intent, semantic_intent, query_type, direct in cases:
        try:
            packet = ai.build_fast_packet(text, intent)
        except Exception as e:
            fail(f"fast_packet_{intent}", repr(e))
            continue

        assert_keys(f"fast_packet_{intent}_keys", packet, REQUIRED_COGNITION_KEYS)
        if packet.get("semantic_intent") != semantic_intent:
            fail(
                f"fast_packet_{intent}_semantic",
                f"got {packet.get('semantic_intent')!r}",
            )
        else:
            ok(f"fast_packet_{intent}_semantic")
        if packet.get("query_type") != query_type:
            fail(
                f"fast_packet_{intent}_query_type", f"got {packet.get('query_type')!r}"
            )
        else:
            ok(f"fast_packet_{intent}_query_type")
        if packet.get("schema_query_type") != query_type:
            fail(
                f"fast_packet_{intent}_schema_query_type",
                f"got {packet.get('schema_query_type')!r}",
            )
        else:
            ok(f"fast_packet_{intent}_schema_query_type")
        if bool(packet.get("needs_direct_response")) != direct:
            fail(
                f"fast_packet_{intent}_direct_flag",
                f"got {packet.get('needs_direct_response')!r}",
            )
        else:
            ok(f"fast_packet_{intent}_direct_flag")


def test_system_tester_contract() -> None:
    try:
        SystemTester = importlib.import_module("core.system_tester").SystemTester
        tester = SystemTester(modules={})
        packet = tester.self_test()
    except Exception as e:
        fail("system_tester_self_test", repr(e))
        return

    required = {"type", "success", "passed", "failed", "failed_systems", "details"}
    assert_keys("system_tester_packet_keys", packet, required)
    if packet.get("type") != "system_test":
        fail("system_tester_packet_type", f"got {packet.get('type')!r}")
    else:
        ok("system_tester_packet_type")
    if not isinstance(packet.get("passed"), int) or not isinstance(
        packet.get("failed"), int
    ):
        fail(
            "system_tester_counts",
            f"passed={packet.get('passed')!r} failed={packet.get('failed')!r}",
        )
    else:
        ok("system_tester_counts")


def test_selector_response_contract() -> None:
    try:
        CognitiveSelector = importlib.import_module(
            "core.cognitive_selector"
        ).CognitiveSelector
        ResponseGenerator = importlib.import_module(
            "ai.response_generator"
        ).ResponseGenerator
        selector = CognitiveSelector(response_generator=ResponseGenerator())
    except Exception as e:
        fail("selector_import", repr(e))
        return

    packet = {
        "type": "system_test",
        "source": "contract_audit",
        "success": True,
        "passed": 23,
        "failed": 0,
        "failed_systems": [],
        "confidence": 1.0,
    }
    try:
        text = selector.select(packet)
    except Exception as e:
        fail("selector_system_test_response", repr(e))
        return

    if (
        not isinstance(text, str)
        or "None" in text
        or "23" not in text
        or "0" not in text
    ):
        fail("selector_system_test_response", f"bad text={text!r}")
    else:
        ok("selector_system_test_response")


def test_static_ownership_smells() -> None:
    ai_path = Path("ai/ai_understanding.py")
    orch_path = Path("core/orchestrator.py")
    if ai_path.exists():
        text = ai_path.read_text(encoding="utf-8", errors="ignore")
        if "def _derive_route_flags" in text:
            ok("ai_understanding_route_flags_centralized")
        else:
            fail(
                "ai_understanding_route_flags_centralized",
                "_derive_route_flags missing",
            )
    else:
        fail("ai_understanding_file", "missing")

    if orch_path.exists():
        text = orch_path.read_text(encoding="utf-8", errors="ignore")
        if (
            "build_fast_packet" in text
            and "mapping = {"
            not in text[
                text.find("def _fast_cognition_packet") : (
                    text.find("def _build_cognition_packet")
                    if "def _build_cognition_packet" in text
                    else len(text)
                )
            ]
        ):
            ok("orchestrator_fast_packet_delegates")
        else:
            warn(
                "orchestrator_fast_packet_delegates",
                "verify _fast_cognition_packet only delegates to AIUnderstanding",
            )
    else:
        fail("orchestrator_file", "missing")


def main() -> int:
    root = Path.cwd()
    if not (root / "main.py").exists():
        print("ERROR: run this from the JARVIS project root containing main.py")
        return 2

    test_semantic_schema()
    test_ai_understanding_fast_packets()
    test_system_tester_contract()
    test_selector_response_contract()
    test_static_ownership_smells()

    print("\n=== JARVIS PHASE 1 CONTRACT AUDIT ===")
    print(f"PASS: {len(passes)}")
    print(f"WARN: {len(warnings)}")
    print(f"FAIL: {len(failures)}")

    if warnings:
        print("\nWARNINGS:")
        for item in warnings:
            print(" -", item)

    if failures:
        print("\nFAILURES:")
        for item in failures:
            print(" -", item)
        return 1

    print("\nRESULT: PASS - Phase 1 contracts look stable enough for Phase 2 wiring.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
