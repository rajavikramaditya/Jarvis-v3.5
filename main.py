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
    argv = _normalize_launcher_argv(
        list(sys.argv[1:] if argv is None else argv),
    )

    if not argv:
        return _print_owner_home()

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

    if remaining and remaining[0] == "v4":
        from core.services.v4.text_cli import v4_cli_main

        return v4_cli_main(remaining[1:])

    if remaining and remaining[0] == "v5":
        from core.services.v5.cli_surface import v5_cli_main

        return v5_cli_main(remaining[1:])

    from core.services.runtime_cli import cli_main

    if remaining in (["--help"], ["-h"]):
        _print_launcher_summary()
        code = cli_main(["--help"])
        _print_v4_cli_hint()
        _print_v5_cli_hint()
        return code

    return cli_main(remaining)


def _normalize_launcher_argv(argv: list[str]) -> list[str]:
    return [part for part in argv if part.strip()]


def _print_owner_home() -> int:
    print(
        "\n".join(
            [
                "JARVIS — Practical Daily Assistant",
                "",
                "Status:",
                "  v5.0 daily assistant CLI (certified)",
                "  v4.0 natural-language layer (certified)",
                "  v3.5.0 runtime kernel (certified)",
                "",
                "Daily assistant — yahan se shuru karein:",
                "  python main.py v5 dashboard",
                "  python main.py v5 tasks",
                "  python main.py v5 approvals",
                "  python main.py v5 memory",
                "  python main.py v5 status",
                "",
                "Natural language planning:",
                '  python main.py v4 "Jarvis, mere project ka next best step batao."',
                "",
                "Operator/runtime commands ab bhi available hain:",
                "  python main.py run-goal read_file sample.txt --base-dir <dir> --json",
                "  python main.py health",
                "  python main.py inspect-run <run_id>",
                "  python main.py --help",
                "",
                "Dashboard preview:",
                "",
            ],
        ),
    )

    from core.services.v5.cli_surface import v5_cli_main

    return v5_cli_main(["dashboard", "--limit", "3"])


def _print_launcher_hint() -> None:
    print(
        "JARVIS v3.5 — no subcommand given. Showing runtime_cli help.\n"
        "Example: python main.py run-goal read_file sample.txt --base-dir <dir> --json\n"
        "Natural language: python main.py v4 \"Jarvis, mere project ka next best step batao.\"\n"
        "Daily assistant: python main.py v5 dashboard",
        file=sys.stderr,
    )


def _print_launcher_summary() -> None:
    print(
        "JARVIS v3.5 — launcher for runtime_cli (deterministic read-only runtime, not a chatbot).\n"
        "Quick start: python main.py run-goal read_file sample.txt --base-dir <dir> --json\n"
        "v4 natural goal: python main.py v4 \"Jarvis, mere project ka next best step batao.\"\n"
        "See README.md for operator guide.\n",
        file=sys.stderr,
    )


def _print_v4_cli_hint() -> None:
    from core.services.v4.text_cli import v4_command_help_line

    print("\nv4 natural-language goals:", file=sys.stderr)
    print(v4_command_help_line(), file=sys.stderr)


def _print_v5_cli_hint() -> None:
    from core.services.v5.cli_surface import v5_command_help_line

    print("\nv5 daily assistant views:", file=sys.stderr)
    print(v5_command_help_line(), file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
