#!/usr/bin/env python3
# Developer-only demo for v4 intent interpretation and clarification.

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.services.v4.intent_clarification import (
    IntentClarificationService,
    format_intent_clarification_summary,
)


DEFAULT_INPUT = "Delete old files from the repo."


def main(argv: list[str] | None = None) -> int:
    raw_input = " ".join((argv or sys.argv[1:])) or DEFAULT_INPUT
    result = IntentClarificationService().evaluate(raw_input)
    print(format_intent_clarification_summary(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
