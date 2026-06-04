# =========================================================
# FILE: core/services/runtime.py
# JARVIS v3.5 - AGENT RUNTIME SKELETON
# =========================================================
#
# CONTRACT:
# - Minimal runtime lifecycle entry point over RuntimeStore
# - No orchestrator, reasoning, planner, tool, verifier, or autonomy integration
# - No user I/O and no import-time filesystem writes
# =========================================================

from core.contracts.runtime import GoalRequest, RunRecord
from core.services.runtime_store import RuntimeStore


class AgentRuntime:
    def __init__(self, store: RuntimeStore):
        if not isinstance(store, RuntimeStore):
            raise ValueError("store_must_be_runtime_store")
        self.store = store

    def submit_goal(self, goal: GoalRequest, actor_id: str = "user") -> RunRecord:
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise ValueError("actor_id_must_be_text")
        return self.store.create_run(goal)

    def get_run(self, run_id: str) -> RunRecord | None:
        return self.store.get_run(run_id)
