# =========================================================
# FILE: tests/test_ci_replay_gate.py
# JARVIS v3.5 - CI REPLAY GATE SCRIPT
# =========================================================

import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GATE_SCRIPT = ROOT / "scripts" / "ci_replay_gate.py"


class CiReplayGateTests(unittest.TestCase):
    def test_ci_replay_gate_script_exits_zero(self):
        result = subprocess.run(
            [sys.executable, str(GATE_SCRIPT)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=(result.stdout or "") + (result.stderr or ""),
        )
        self.assertIn("replay_gate:", result.stdout)
        self.assertIn("exit_code=0", result.stdout)


if __name__ == "__main__":
    unittest.main()
