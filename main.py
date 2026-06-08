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
    argv = list(sys.argv[1:] if argv is None else argv)

    if not argv:
        _print_launcher_hint()
        from core.services.runtime_cli import cli_main

        return cli_main(["--help"])

    parser = argparse.ArgumentParser(add_help=False)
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

    if remaining in (["--help"], ["-h"]):
        _print_launcher_summary()
        return cli_main(["--help"])

    return cli_main(remaining)


def _print_launcher_hint() -> None:
    print(
        "JARVIS v3.5 — no subcommand given. Showing runtime_cli help.\n"
        "Example: python main.py run-goal read_file sample.txt --base-dir <dir> --json",
        file=sys.stderr,
    )


def _print_launcher_summary() -> None:
    print(
        "JARVIS v3.5 — launcher for runtime_cli (deterministic read-only runtime, not a chatbot).\n"
        "Quick start: python main.py run-goal read_file sample.txt --base-dir <dir> --json\n"
        "See README.md for operator guide.\n",
        file=sys.stderr,
    )


if __name__ == "__main__":
    raise SystemExit(main())
