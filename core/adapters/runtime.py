# =========================================================
# FILE: core/adapters/runtime.py
# JARVIS v3.5 - RUNTIME BRIDGE PORT ADAPTER
# =========================================================
#
# CONTRACT:
# - First concrete RuntimeBridgePort adapter
# - Wraps the existing AgentRuntime / RuntimeStore direction only
# - Absorbs port/store shape differences (fail-closed on missing run)
# - No orchestrator, conversation_state, voice, or main integration
# - No behavior changes to RuntimeStore
# =========================================================

from core.contracts.runtime import GoalRequest, RunRecord
from core.services.runtime import AgentRuntime


class RuntimeBridgeAdapter:
    ADAPTER_NAME = "RuntimeBridgeAdapter"

    def __init__(self, runtime: AgentRuntime, actor_id: str = "user"):
        if not isinstance(runtime, AgentRuntime):
            raise ValueError("runtime_must_be_agent_runtime")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise ValueError("actor_id_must_be_text")

        self._runtime = runtime
        self._actor_id = actor_id

    def submit_run(self, goal: GoalRequest) -> RunRecord:
        if not isinstance(goal, GoalRequest):
            raise ValueError("goal_must_be_goal_request")

        return self._runtime.submit_goal(goal, actor_id=self._actor_id)

    def inspect_run(self, run_id: str) -> RunRecord:
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("missing_run_id")

        run = self._runtime.get_run(run_id.strip())

        if run is None:
            raise ValueError("unknown_run_id")

        return run

    def describe(self) -> dict:
        return {
            "adapter": self.ADAPTER_NAME,
            "port": "RuntimeBridgePort",
            "runtime": "AgentRuntime",
            "store": "RuntimeStore",
            "direction": "port->adapter->runtime->store",
            "fail_closed": True,
            "operations": ["submit_run", "inspect_run", "describe"],
        }
