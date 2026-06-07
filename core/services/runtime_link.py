# =========================================================
# FILE: core/services/runtime_link.py
# JARVIS v3.5 - RUNTIME LINK COMPOSITION
# =========================================================
#
# CONTRACT:
# - Composition-only wiring for RuntimeStore -> AgentRuntime -> RuntimeBridgeAdapter
# - Deterministic factory/helper functions only
# - Fail closed on invalid configuration/path
# - No automatic execution, import-time side effects, or integration wiring
# - No orchestrator, conversation_state, voice, or main integration
# - No modifications to RuntimeStore, AgentRuntime, contracts, or ports
# - Planning harness composes non-persistent drafts after run submission only
# =========================================================

from dataclasses import dataclass
from pathlib import Path

from core.adapters.runtime import RuntimeBridgeAdapter
from core.contracts.runtime import GoalRequest
from core.services.planning_chain import PlanningChain, create_planning_chain
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore


@dataclass(frozen=True)
class RuntimeLinkConfig:
    store_path: str | Path
    actor_id: str = "user"


def validate_runtime_link_config(config: RuntimeLinkConfig) -> RuntimeLinkConfig:
    if not isinstance(config, RuntimeLinkConfig):
        raise ValueError("config_must_be_runtime_link_config")

    _normalize_store_path(config.store_path)
    _validate_actor_id(config.actor_id)
    return config


def describe_runtime_link(config: RuntimeLinkConfig) -> dict:
    validated = validate_runtime_link_config(config)
    store_path = _normalize_store_path(validated.store_path)
    actor_id = _validate_actor_id(validated.actor_id)

    return {
        "composition": "runtime_link",
        "direction": "store->runtime->adapter->port",
        "store_path": str(store_path),
        "actor_id": actor_id,
        "fail_closed": True,
        "automatic_execution": False,
        "components": [
            "RuntimeStore",
            "AgentRuntime",
            "RuntimeBridgeAdapter",
        ],
    }


def create_runtime_store(config: RuntimeLinkConfig) -> RuntimeStore:
    validated = validate_runtime_link_config(config)
    return RuntimeStore(_normalize_store_path(validated.store_path))


def create_agent_runtime(config: RuntimeLinkConfig) -> AgentRuntime:
    return AgentRuntime(create_runtime_store(config))


def create_runtime_bridge(config: RuntimeLinkConfig) -> RuntimeBridgeAdapter:
    validated = validate_runtime_link_config(config)
    runtime = AgentRuntime(RuntimeStore(_normalize_store_path(validated.store_path)))
    return RuntimeBridgeAdapter(
        runtime,
        actor_id=_validate_actor_id(validated.actor_id),
    )


class RuntimeLinkSmokeHarness:
    """Deterministic smoke checks for runtime link composition."""

    SMOKE_GOAL_ID = "runtime-link-smoke-goal"
    SMOKE_GOAL_TITLE = "runtime-link-smoke"
    SMOKE_GOAL_OBJECTIVE = "Verify runtime link composition"

    def run_smoke(self, config: RuntimeLinkConfig) -> dict:
        validate_runtime_link_config(config)
        composition = describe_runtime_link(config)
        adapter = create_runtime_bridge(config)
        adapter_description = adapter.describe()

        goal = GoalRequest(
            goal_id=self.SMOKE_GOAL_ID,
            title=self.SMOKE_GOAL_TITLE,
            objective=self.SMOKE_GOAL_OBJECTIVE,
            constraints=[],
            acceptance_criteria=["composition_verified"],
        )

        run = adapter.submit_run(goal)
        inspected = adapter.inspect_run(run.run_id)

        return {
            "ok": self._smoke_ok(run, inspected, adapter_description),
            "composition": composition["composition"],
            "adapter": adapter_description["adapter"],
            "adapter_port": adapter_description["port"],
            "run_id": run.run_id,
            "run_status": run.status,
            "inspect_run_id": inspected.run_id,
            "error_message": None,
        }

    def _smoke_ok(self, run, inspected, adapter_description) -> bool:
        return (
            run.run_id == self.SMOKE_GOAL_ID
            and run.status == "pending"
            and inspected.run_id == run.run_id
            and adapter_description.get("fail_closed") is True
        )


class RuntimeSubmissionHarness:
    """Controlled GoalRequest submission through the composed runtime chain."""

    def submit_goal(self, config: RuntimeLinkConfig, goal: GoalRequest) -> dict:
        validate_runtime_link_config(config)

        if not isinstance(goal, GoalRequest):
            raise ValueError("goal_must_be_goal_request")

        adapter = create_runtime_bridge(config)
        submitted = adapter.submit_run(goal)
        inspected = adapter.inspect_run(submitted.run_id)
        persisted = create_runtime_store(config).get_run(submitted.run_id)

        if persisted is None:
            raise ValueError("persisted_run_missing")

        link_description = describe_runtime_link(config)
        adapter_description = adapter.describe()
        inspect_matches_submitted = (
            inspected.run_id == submitted.run_id
            and inspected.to_dict() == submitted.to_dict()
        )
        persisted_matches_submitted = submitted.to_dict() == persisted.to_dict()

        return {
            "ok": self._submission_ok(submitted, inspected, persisted),
            "run_id": submitted.run_id,
            "run_status": submitted.status,
            "run_title": submitted.title,
            "run_objective": submitted.objective,
            "inspect_run_id": inspected.run_id,
            "persisted_run_id": persisted.run_id,
            "persisted_matches_submitted": persisted_matches_submitted,
            "error_message": None,
            "summary": self._build_summary(
                goal=goal,
                submitted=submitted,
                inspect_matches_submitted=inspect_matches_submitted,
                persisted_matches_submitted=persisted_matches_submitted,
                link_description=link_description,
                adapter_description=adapter_description,
            ),
        }

    def _build_summary(
        self,
        *,
        goal: GoalRequest,
        submitted,
        inspect_matches_submitted: bool,
        persisted_matches_submitted: bool,
        link_description: dict,
        adapter_description: dict,
    ) -> dict:
        return {
            "goal_title": goal.title,
            "goal_objective": goal.objective,
            "run_id": submitted.run_id,
            "run_status": submitted.status,
            "inspect_matches_submitted": inspect_matches_submitted,
            "persisted_matches_submitted": persisted_matches_submitted,
            "link_description": {
                "composition": link_description["composition"],
                "direction": link_description["direction"],
                "fail_closed": link_description["fail_closed"],
                "automatic_execution": link_description["automatic_execution"],
                "components": list(link_description["components"]),
            },
            "adapter_description": {
                "adapter": adapter_description["adapter"],
                "port": adapter_description["port"],
                "direction": adapter_description["direction"],
                "fail_closed": adapter_description["fail_closed"],
                "operations": list(adapter_description["operations"]),
            },
        }

    def _submission_ok(self, submitted, inspected, persisted) -> bool:
        return (
            submitted.run_id == inspected.run_id == persisted.run_id
            and submitted.status == "pending"
            and submitted.to_dict() == persisted.to_dict()
        )


class RuntimePlanningHarness:
    """Submit a goal through runtime link, then compose non-persistent planning drafts."""

    def __init__(
        self,
        submission_harness: RuntimeSubmissionHarness | None = None,
        planning_chain: PlanningChain | None = None,
    ):
        self.submission_harness = submission_harness or RuntimeSubmissionHarness()
        self.planning_chain = planning_chain or create_planning_chain()

    def submit_and_plan(self, config: RuntimeLinkConfig, goal: GoalRequest) -> dict:
        validate_runtime_link_config(config)

        if not isinstance(goal, GoalRequest):
            raise ValueError("goal_must_be_goal_request")

        runtime_submission = self.submission_harness.submit_goal(config, goal)
        persisted_run = create_runtime_store(config).get_run(runtime_submission["run_id"])

        if persisted_run is None:
            raise ValueError("persisted_run_missing")

        planning_package = self.planning_chain.compose(persisted_run)

        return {
            "ok": runtime_submission["ok"],
            "run_id": runtime_submission["run_id"],
            "runtime_submission": runtime_submission["summary"],
            "planning_package": planning_package,
            "planning_complete": False,
            "execution_complete": False,
            "persisted_plan": False,
            "error_message": None,
        }


def _normalize_store_path(store_path) -> Path:
    if not isinstance(store_path, (str, Path)):
        raise ValueError("store_path_must_be_text_or_path")

    if isinstance(store_path, str) and not store_path.strip():
        raise ValueError("missing_store_path")

    path = Path(store_path)

    if path.exists() and path.is_dir():
        raise ValueError("store_path_must_be_file")

    return path


def _validate_actor_id(actor_id: str) -> str:
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise ValueError("actor_id_must_be_text")

    return actor_id.strip()
