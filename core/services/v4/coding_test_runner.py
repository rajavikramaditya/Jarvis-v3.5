# =========================================================
# FILE: core/services/v4/coding_test_runner.py
# JARVIS v4 - CODING TEST RUNNER PORT (Phase 12)
# =========================================================
#
# CONTRACT:
# - Runs or simulates verification commands with honest reporting
# - No fake pass claims
# =========================================================


class FakeCodingTestRunner:
    """Deterministic test runner for offline workflow tests."""

    def __init__(self, *, passed: bool = True, summary: str = "ok"):
        self.passed = passed
        self.summary = summary
        self.commands: list[str] = []

    def run(self, commands: list[str]) -> list[dict]:
        self.commands.extend(commands)
        status = "passed" if self.passed else "failed"
        return [
            {
                "command": command,
                "status": status,
                "summary": self.summary if self.passed else f"failed: {self.summary}",
            }
            for command in commands
        ]


class NoOpCodingTestRunner:
    """Default runner: does not execute tests; reports not_run honestly."""

    def run(self, commands: list[str]) -> list[dict]:
        return [
            {
                "command": command,
                "status": "not_run",
                "summary": "Tests not executed in inspect-only mode.",
            }
            for command in commands
        ]
