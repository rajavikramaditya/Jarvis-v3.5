# =========================================================
# FILE: tools/semantic_eval.py
# JARVIS v3.5 — SEMANTIC UNDERSTANDING EVALUATOR
# =========================================================
# Purpose:
# - Run input_normalizer -> intent_engine -> ai_understanding on a dataset.
# - Measure semantic accuracy before changing understanding code.
# - No fake pass. Prints exact failed cases.
# =========================================================
import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
import ai.ai_understanding as au

print("AI FILE:", au.__file__)

import argparse
import json
from collections import defaultdict
from pathlib import Path


def _project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _as_bool(value):
    return bool(value)


def _get_nested(packet, key):
    # supports simple dotted paths later, e.g. entities.language
    current = packet
    for part in str(key).split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current


def _match_expected(actual, expected):
    failures = []
    for key, expected_value in expected.items():
        actual_value = _get_nested(actual, key)
        if isinstance(expected_value, bool):
            actual_value = _as_bool(actual_value)
        if actual_value != expected_value:
            failures.append(
                {
                    "field": key,
                    "expected": expected_value,
                    "actual": actual_value,
                }
            )
    return failures


def build_pipeline():
    root = _project_root()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    from core.input_normalizer import InputNormalizer
    from core.intent_engine import IntentEngine
    from core.semantic_engine import SemanticEngine
    from ai.ai_understanding import AIUnderstanding

    normalizer = InputNormalizer(diagnostics=None)
    intent_engine = IntentEngine(diagnostics=None)
    semantic_engine = SemanticEngine(diagnostics=None)
    ai = AIUnderstanding(diagnostics=None, semantic_engine=semantic_engine)

    return normalizer, intent_engine, ai


def run_case(case, normalizer, intent_engine, ai):
    raw = case["text"]
    normalized_packet = normalizer.normalize(raw_text=raw, input_source="semantic_eval")
    normalized_text = normalized_packet.get("normalized_text") or raw

    intent_result = intent_engine.detect(normalized_text)
    if isinstance(intent_result, dict):
        intent = intent_result.get("intent", "unknown")
    else:
        intent = str(intent_result or "unknown")

    cognition = ai.understand(
        raw_text=normalized_text,
        intent=intent,
        input_source="semantic_eval",
        context={"eval_case_id": case.get("id")},
    )

    failures = _match_expected(cognition, case.get("expected", {}))

    return {
        "id": case.get("id"),
        "text": raw,
        "normalized_text": normalized_text,
        "category": case.get("category", "unknown"),
        "intent": intent,
        "passed": not failures,
        "failures": failures,
        "actual": {
            "semantic_intent": cognition.get("semantic_intent"),
            "query_type": cognition.get("query_type"),
            "schema_query_type": cognition.get("schema_query_type"),
            "semantic_domain": cognition.get("semantic_domain"),
            "confidence": cognition.get("confidence"),
            "needs_memory": cognition.get("needs_memory"),
            "should_save_memory": cognition.get("should_save_memory"),
            "needs_action": cognition.get("needs_action"),
            "needs_self_awareness": cognition.get("needs_self_awareness"),
            "needs_direct_response": cognition.get("needs_direct_response"),
            "needs_planning": cognition.get("needs_planning"),
            "needs_tools": cognition.get("needs_tools"),
            "needs_clarification": cognition.get("needs_clarification"),
            "risk_level": cognition.get("risk_level"),
            "entities": cognition.get("entities", {}),
            "missing_info": cognition.get("missing_info", []),
            "evidence": cognition.get("evidence", []),
        },
    }


def main():
    parser = argparse.ArgumentParser(
        description="Run JARVIS semantic understanding eval."
    )
    parser.add_argument(
        "--dataset",
        default="data/semantic_tests.json",
        help="Dataset path relative to project root.",
    )
    parser.add_argument(
        "--json", action="store_true", help="Print machine-readable JSON."
    )
    parser.add_argument(
        "--failures-only", action="store_true", help="Print only failures in text mode."
    )
    args = parser.parse_args()

    root = _project_root()
    dataset_path = (root / args.dataset).resolve()
    dataset = _load_json(dataset_path)

    normalizer, intent_engine, ai = build_pipeline()

    results = []
    by_category = defaultdict(lambda: {"passed": 0, "total": 0})

    for case in dataset.get("cases", []):
        result = run_case(case, normalizer, intent_engine, ai)
        results.append(result)
        bucket = by_category[result["category"]]
        bucket["total"] += 1
        if result["passed"]:
            bucket["passed"] += 1

    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    failed = total - passed
    accuracy = round((passed / total) * 100, 2) if total else 0.0

    report = {
        "type": "semantic_eval_report",
        "dataset": str(dataset_path),
        "passed": passed,
        "failed": failed,
        "total": total,
        "accuracy_percent": accuracy,
        "by_category": {
            k: {
                "passed": v["passed"],
                "total": v["total"],
                "accuracy_percent": (
                    round((v["passed"] / v["total"]) * 100, 2) if v["total"] else 0.0
                ),
            }
            for k, v in sorted(by_category.items())
        },
        "failures": [r for r in results if not r["passed"]],
        "results": results,
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if failed == 0 else 1

    print("\nSEMANTIC EVAL REPORT")
    print("=" * 60)
    print(f"Dataset : {dataset_path}")
    print(f"Passed  : {passed}/{total}")
    print(f"Failed  : {failed}/{total}")
    print(f"Accuracy: {accuracy}%")
    print("\nBy category:")
    for category, data in report["by_category"].items():
        print(
            f"- {category}: {data['passed']}/{data['total']} ({data['accuracy_percent']}%)"
        )

    shown = 0
    print("\nFailures:")
    for result in report["failures"]:
        shown += 1
        print("-" * 60)
        print(f"{result['id']} | {result['category']} | {result['text']}")
        print(f"normalized: {result['normalized_text']}")
        print(f"intent    : {result['intent']}")
        print(f"actual    : {result['actual']}")
        print(f"mismatch  : {result['failures']}")

    if failed == 0:
        print("No failures.")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
