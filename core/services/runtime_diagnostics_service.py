# =========================================================
# FILE: core/services/runtime_diagnostics_service.py
# JARVIS v3.5 - RUNTIME DIAGNOSTICS SERVICE (Phase 18)
# =========================================================
#
# CONTRACT:
# - Structured failure diagnostics for runtime outcomes and persisted runs.
# - Composes health and recovery status for inspectable operator reports.
# =========================================================

from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime
from core.services.runtime_health_service import RuntimeHealthService
from core.services.runtime_observability_service import RuntimeObservabilityService
from core.services.runtime_recovery_marker import RuntimeRecoveryMarker
from core.services.runtime_store import RuntimeStore


class RuntimeDiagnosticsService:
    SERVICE_NAME = "runtime_diagnostics_service"

    def __init__(
        self,
        health_service: RuntimeHealthService | None = None,
    ):
        self.health_service = health_service or RuntimeHealthService()

    def diagnose_outcome(self, outcome: dict) -> dict:
        if not isinstance(outcome, dict):
            raise ValueError("outcome_must_be_dict")

        run = outcome.get("run") or {}
        verification = outcome.get("verification") or {}
        action = outcome.get("action") or {}
        findings = []

        if outcome.get("completed") is True and outcome.get("verified") is True:
            findings.append(
                {
                    "severity": "info",
                    "code": "run_completed_verified",
                    "message": "Run completed and verified successfully.",
                },
            )
        else:
            if run.get("status") == "failed":
                findings.append(
                    {
                        "severity": "error",
                        "code": "run_failed",
                        "message": f"Run status is {run.get('status')}.",
                    },
                )
            if outcome.get("verified") is not True:
                findings.append(
                    {
                        "severity": "error",
                        "code": "verification_failed",
                        "message": "Verification did not pass.",
                        "verification_status": verification.get("overall_status"),
                    },
                )
            if outcome.get("artifact") is None:
                findings.append(
                    {
                        "severity": "warning",
                        "code": "artifact_missing",
                        "message": "No artifact was produced.",
                    },
                )

        if action.get("status") in {"proposed", "rejected"}:
            findings.append(
                {
                    "severity": "warning",
                    "code": "approval_pending_or_rejected",
                    "message": f"Action status is {action.get('status')}.",
                    "risk_level": action.get("risk_level"),
                },
            )

        return {
            "service": self.SERVICE_NAME,
            "run_id": run.get("run_id"),
            "diagnosable": True,
            "completed": outcome.get("completed"),
            "verified": outcome.get("verified"),
            "findings": findings,
            "lifecycle_stages": list(outcome.get("lifecycle_stages") or []),
            "learning_processed": outcome.get("learning_processed"),
            "observability": outcome.get("observability"),
        }

    def diagnose_run(
        self,
        run_id: str,
        *,
        store_path: str,
        memory_path: str,
        marker_path: str | None = None,
    ) -> dict:
        runtime = AgentRuntime(RuntimeStore(store_path))
        memory_service = MemoryService(memory_path)
        run = runtime.get_run(run_id)
        if run is None:
            raise ValueError("unknown_run_id")

        tasks = runtime.list_tasks(run_id)
        reflections = runtime.list_reflections(run_id)
        memory_records = [
            item
            for item in memory_service.list_by_kind("episodic")
            if item.run_id == run_id
        ]

        findings = []
        if run.status == "failed":
            findings.append(
                {
                    "severity": "error",
                    "code": "persisted_run_failed",
                    "message": f"Persisted run status is {run.status}.",
                },
            )
        if not reflections:
            findings.append(
                {
                    "severity": "warning",
                    "code": "reflection_missing",
                    "message": "No reflection records found for run.",
                },
            )

        health = self.health_service.check(
            store_path=store_path,
            memory_path=memory_path,
            marker_path=marker_path,
        )

        trace_path, metrics_path = RuntimeObservabilityService.paths_for_store(store_path)
        observability = RuntimeObservabilityService(
            trace_path=trace_path,
            metrics_path=metrics_path,
        ).summarize(run_id=run_id)

        return {
            "service": self.SERVICE_NAME,
            "run_id": run_id,
            "run_status": run.status,
            "objective": run.objective,
            "task_count": len(tasks),
            "memory_record_count": len(memory_records),
            "reflection_count": len(reflections),
            "findings": findings,
            "health": health,
            "observability": observability,
        }

    def startup_recovery_report(
        self,
        *,
        store_path: str,
        memory_path: str,
        marker_path: str,
    ) -> dict:
        marker = RuntimeRecoveryMarker(marker_path)
        crash = marker.detect_crash_on_startup()
        marker.mark_running()
        health = self.health_service.service_status(
            store_path=store_path,
            memory_path=memory_path,
            marker_path=marker_path,
        )
        return {
            "service": self.SERVICE_NAME,
            "crash_detected": crash["crash_detected"],
            "recovery_marker": crash["marker"],
            "health": health,
            "recovered": not crash["crash_detected"],
        }

    def shutdown_report(self, *, marker_path: str) -> dict:
        marker = RuntimeRecoveryMarker(marker_path).mark_shutdown_clean()
        return {
            "service": self.SERVICE_NAME,
            "shutdown": "clean",
            "recovery_marker": marker,
        }
