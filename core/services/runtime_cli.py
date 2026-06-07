# =========================================================
# FILE: core/services/runtime_cli.py
# JARVIS v3.5 - RUNTIME DEV CLI INTERFACE
# =========================================================
#
# CONTRACT:
# - Additive dev interface over RuntimeSubmissionHarness only
# - Callable functions; no import-time execution or printing
# - Fail closed on invalid input/config
# - No main.py, orchestrator, conversation_state, or reasoning integration
# - No modifications to RuntimeStore, AgentRuntime, contracts, or ports
# =========================================================

from pathlib import Path
from uuid import uuid4

from core.contracts.runtime import GoalRequest
from core.services.runtime_link import (
    RuntimeLinkConfig,
    RuntimeSubmissionHarness,
)


def submit_runtime_goal(
    *,
    title: str,
    objective: str,
    store_path: str | Path,
    actor_id: str = "user",
    goal_id: str | None = None,
    constraints: list | None = None,
    acceptance_criteria: list | None = None,
    harness: RuntimeSubmissionHarness | None = None,
) -> dict:
    normalized_title = _require_text(title, "title")
    normalized_objective = _require_text(objective, "objective")
    normalized_actor_id = _require_text(actor_id, "actor_id")
    normalized_goal_id = _normalize_goal_id(goal_id)

    config = RuntimeLinkConfig(
        store_path=store_path,
        actor_id=normalized_actor_id,
    )
    goal = GoalRequest(
        goal_id=normalized_goal_id,
        title=normalized_title,
        objective=normalized_objective,
        constraints=_normalize_string_list(constraints, "constraints"),
        acceptance_criteria=_normalize_string_list(
            acceptance_criteria,
            "acceptance_criteria",
            default=["dev_cli_submitted"],
        ),
    )

    submission = (harness or RuntimeSubmissionHarness()).submit_goal(config, goal)

    return {
        "interface": "runtime_dev_cli",
        "ok": submission["ok"],
        "run_id": submission["run_id"],
        "run_status": submission["run_status"],
        "run_title": submission["run_title"],
        "run_objective": submission["run_objective"],
        "inspect_run_id": submission["inspect_run_id"],
        "persisted_run_id": submission["persisted_run_id"],
        "persisted_matches_submitted": submission["persisted_matches_submitted"],
        "error_message": submission["error_message"],
        "summary": dict(submission["summary"]),
    }


def run_runtime_dev_cli(
    *,
    title: str,
    objective: str,
    store_path: str | Path,
    actor_id: str = "user",
    goal_id: str | None = None,
    constraints: list | None = None,
    acceptance_criteria: list | None = None,
    harness: RuntimeSubmissionHarness | None = None,
) -> dict:
    result = submit_runtime_goal(
        title=title,
        objective=objective,
        store_path=store_path,
        actor_id=actor_id,
        goal_id=goal_id,
        constraints=constraints,
        acceptance_criteria=acceptance_criteria,
        harness=harness,
    )
    _print_runtime_dev_cli_result(result)
    return result


def main() -> int:
    raise ValueError("runtime_dev_cli_requires_explicit_arguments")


def _print_runtime_dev_cli_result(result: dict) -> None:
    summary = result.get("summary") or {}
    print(
        "runtime_dev_cli:",
        f"ok={result.get('ok')}",
        f"run_id={result.get('run_id')}",
        f"status={result.get('run_status')}",
        f"goal={summary.get('goal_title')}",
    )


def _require_text(value, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value.strip()


def _normalize_goal_id(goal_id: str | None) -> str:
    if goal_id is None:
        return str(uuid4())

    return _require_text(goal_id, "goal_id")


def _normalize_string_list(value, field_name: str, default=None) -> list:
    if value is None:
        return list(default or [])

    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")

    normalized = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"{field_name}_must_contain_text")
        normalized.append(item.strip())

    return normalized
