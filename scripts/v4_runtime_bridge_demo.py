#!/usr/bin/env python3
# Developer-only demo for v4 -> v3.5 runtime bridge.

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.services.v4.runtime_bridge import V4RuntimeBridgeService, format_runtime_bridge_summary


DEFAULT_INPUT = "Jarvis, mere project ka next best step batao."


def main(argv: list[str] | None = None) -> int:
    raw_input = " ".join((argv or sys.argv[1:])) or DEFAULT_INPUT
    result = V4RuntimeBridgeService().bridge(raw_input, execute_runtime=False)
    print(format_runtime_bridge_summary(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
