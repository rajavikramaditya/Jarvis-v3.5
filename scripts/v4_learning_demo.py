#!/usr/bin/env python3
# =========================================================
# FILE: scripts/v4_learning_demo.py
# JARVIS v4 - LEARNING INTEGRATION DEMO (Phase 13)
# =========================================================

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.services.v4.learning_integration_service import (
    LearningIntegrationService,
    format_learning_summary,
    learning_exit_code,
)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="JARVIS v4 learning and correction integration demo.")
    parser.add_argument("text", nargs="?", help="Learning input text or correction.")
    parser.add_argument(
        "--learn-approve",
        action="store_true",
        help="Approve storing learning outputs through the v3.5 memory foundation.",
    )
    parser.add_argument(
        "--memory-path",
        default=None,
        help="Optional memory store path for stored learning outputs.",
    )
    args = parser.parse_args(argv)

    if not args.text or not str(args.text).strip():
        parser.print_help()
        return 2

    memory_path = args.memory_path
    temp_dir = None
    if args.learn_approve and not memory_path:
        temp_dir = tempfile.TemporaryDirectory()
        memory_path = str(Path(temp_dir.name) / "v4_learning_memory.json")

    service = LearningIntegrationService(memory_path=memory_path)
    result = service.run(
        args.text.strip(),
        approve=args.learn_approve,
        repo_root=ROOT,
    )
    print(format_learning_summary(result))
    return learning_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
