# =========================================================
# FILE: core/services/autonomy_runtime_harness.py
# JARVIS v3.5 - AUTONOMY RUNTIME HARNESS (Phase 17)
# =========================================================
#
# CONTRACT:
# - Execute approved autonomy proposals through run_goal_outcome() only.
# - No automatic execution on approve; explicit execute call required.
# - Preserves verification, artifact, and memory lifecycle via authoritative path.
# =========================================================

from core.services.autonomy_proposal_store import AutonomyProposalStore
from core.services.autonomy_event_log import AutonomyEventLog
from core.services.controlled_autonomy_service import ControlledAutonomyService
from core.services.runtime_outcome_harness import AUTHORITATIVE_ENTRY, run_goal_outcome


class AutonomyRuntimeHarness:
    SERVICE_NAME = "autonomy_runtime_harness"
    AUTHORITATIVE_ENTRY = AUTHORITATIVE_ENTRY

    def __init__(
        self,
        autonomy_service: ControlledAutonomyService | None = None,
        *,
        store_path=None,
        event_log_path=None,
        outcome_runner=None,
    ):
        if autonomy_service is not None and not isinstance(
            autonomy_service,
            ControlledAutonomyService,
        ):
            raise ValueError("autonomy_service_must_be_controlled_autonomy_service")

        if autonomy_service is None:
            if store_path is None:
                raise ValueError("store_path_required")
            store = AutonomyProposalStore(store_path)
            event_log = AutonomyEventLog(event_log_path)
            autonomy_service = ControlledAutonomyService(store, event_log)

        self.autonomy_service = autonomy_service
        self.outcome_runner = outcome_runner or run_goal_outcome

    def execute_approved_proposal(
        self,
        proposal_id: str,
        *,
        base_dir: str,
        store_path: str,
        memory_path: str,
        planning_context=None,
    ) -> dict:
        proposal = self.autonomy_service.get_proposal(proposal_id)
        if proposal.get("status") != ControlledAutonomyService.STATUS_APPROVED:
            raise ValueError("invalid_proposal_status")
        goal_input = self.autonomy_service.to_goal(proposal_id)

        outcome = self.outcome_runner(
            goal_input,
            base_dir,
            store_path=store_path,
            memory_path=memory_path,
            planning_context=planning_context,
        )

        run_id = (outcome.get("run") or {}).get("run_id")
        updated = self.autonomy_service.mark_executed(proposal_id, run_id=run_id)

        return {
            "service": self.SERVICE_NAME,
            "authoritative_entry": self.AUTHORITATIVE_ENTRY,
            "proposal": updated,
            "goal_input": goal_input,
            "outcome": outcome,
            "completed": outcome.get("completed"),
            "verified": outcome.get("verified"),
            "artifact": outcome.get("artifact"),
            "memory_records": outcome.get("memory_records"),
            "reflection": outcome.get("reflection"),
            "lifecycle_stages": list(outcome.get("lifecycle_stages") or []),
        }
