# =========================================================
# FILE: main.py
# JARVIS v3.5 — DEFAULT AUTHORITATIVE RUNTIME LAUNCHER
# =========================================================
#
# Default: delegates to core.services.runtime_cli (run_goal_outcome path).
# Legacy chatbot stack removed; --legacy remains blocked for compatibility.
# =========================================================

import argparse
import sys

from core.services.legacy_runtime_retirement import LEGACY_MAIN_RETIRED_MESSAGE


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="jarvis",
        description=(
            "JARVIS v3.5 — default path uses the authoritative runtime CLI "
            "(run_goal_outcome)."
        ),
    )
    parser.add_argument(
        "--legacy",
        action="store_true",
        help="Retired. The legacy chatbot stack is no longer available.",
    )
    args, remaining = parser.parse_known_args(argv)

    if args.legacy:
        print(LEGACY_MAIN_RETIRED_MESSAGE, file=sys.stderr)
        return 1

    from core.services.runtime_cli import cli_main

    return cli_main(remaining)


if __name__ == "__main__":
    raise SystemExit(main())
