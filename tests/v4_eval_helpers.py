# =========================================================
# FILE: tests/v4_eval_helpers.py
# JARVIS v4 - EVAL SUITE HELPERS (Phase 14)
# =========================================================

from __future__ import annotations

import io
from contextlib import redirect_stdout
from pathlib import Path

from core.services.v4.coding_workflow import CodingWorkflowService
from core.services.v4.learning_integration_service import LearningIntegrationService
from core.services.v4.research_workflow import ResearchWorkflowService
from core.services.v4.runtime_bridge import V4RuntimeBridgeService
from core.services.v4.text_cli import v4_cli_main
from core.services.v4.tool_selection_service import ToolSelectionService


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def run_v4_cli(goal: str, *, extra_args: list[str] | None = None) -> tuple[int, str]:
    stdout = io.StringIO()
    argv = [goal] + list(extra_args or [])
    with redirect_stdout(stdout):
        code = v4_cli_main(argv)
    return code, stdout.getvalue()


def run_v4_pipeline(goal: str) -> dict:
    bridge = V4RuntimeBridgeService(outcome_runner=None)
    bridge_result = bridge.bridge(goal, execute_runtime=False)
    return {
        "bridge": bridge_result,
        "tool": ToolSelectionService().decide(bridge_result),
        "research": ResearchWorkflowService().run(goal, bridge_result=bridge_result),
        "coding": CodingWorkflowService(repo_root=repo_root()).run(goal, bridge_result=bridge_result),
        "learning": LearningIntegrationService().run(
            goal,
            bridge_result=bridge_result,
            repo_root=repo_root(),
        ),
    }


def assert_contains_all(test_case, text: str, phrases: list[str], *, label: str = "") -> None:
    for phrase in phrases:
        test_case.assertIn(
            phrase,
            text,
            msg=f"{label} missing expected text: {phrase!r}",
        )


def assert_forbidden_all(test_case, text: str, phrases: list[str], *, label: str = "") -> None:
    for phrase in phrases:
        test_case.assertNotIn(
            phrase,
            text,
            msg=f"{label} must not contain: {phrase!r}",
        )


COMMON_FORBIDDEN = (
    "Traceback",
    "plan_id",
    "intake_id",
    "v4_bridge",
)
