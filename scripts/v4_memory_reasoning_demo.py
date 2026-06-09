#!/usr/bin/env python3
# Developer-only demo for v4 memory-aware reasoning.

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.services.v4.memory_reasoning import (
    MemoryReasoningService,
    format_memory_reasoning_summary,
)


DEFAULT_INPUT = "Humne v3.5 ko freeze kyun kiya tha?"


def main(argv: list[str] | None = None) -> int:
    raw_input = " ".join((argv or sys.argv[1:])) or DEFAULT_INPUT
    result = MemoryReasoningService().evaluate(raw_input)
    print(format_memory_reasoning_summary(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
