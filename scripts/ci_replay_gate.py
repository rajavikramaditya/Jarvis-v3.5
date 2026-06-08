# =========================================================
# FILE: scripts/ci_replay_gate.py
# JARVIS v3.5 - CI REPLAY REGRESSION GATE
# =========================================================
#
# Runs runtime_cli replay-eval in an isolated temp workspace.
# Exit code 0 = pass, non-zero = CI failure.
#
# Local usage:
#   python scripts/ci_replay_gate.py
# =========================================================

import json
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def run_replay_gate(*, tmp_root: Path | None = None) -> int:
    """Run replay-eval gate. Returns process exit code."""
    from core.services.runtime_cli import cli_main

    if tmp_root is None:
        with tempfile.TemporaryDirectory(prefix="jarvis-replay-gate-") as tmp:
            return run_replay_gate(tmp_root=Path(tmp))

    base_dir = tmp_root / "base"
    base_dir.mkdir(parents=True, exist_ok=True)
    store_path = tmp_root / "runtime_store.json"
    memory_path = tmp_root / "memory_store.json"
    report_path = tmp_root / "replay_report.json"

    exit_code = cli_main(
        [
            "replay-eval",
            "--base-dir",
            str(base_dir),
            "--store-path",
            str(store_path),
            "--memory-path",
            str(memory_path),
            "--report-path",
            str(report_path),
            "--json",
        ],
    )

    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        summary = report.get("summary") or {}
        print(
            "replay_gate:",
            f"exit_code={exit_code}",
            f"total={summary.get('total', 0)}",
            f"pass={summary.get('pass', 0)}",
            f"fail={summary.get('fail', 0)}",
            f"regression={summary.get('regression', 0)}",
            f"report_path={report_path}",
        )

    return exit_code


def main() -> int:
    return run_replay_gate()


if __name__ == "__main__":
    raise SystemExit(main())
