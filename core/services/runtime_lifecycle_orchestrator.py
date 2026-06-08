# =========================================================
# FILE: core/services/runtime_lifecycle_orchestrator.py
# JARVIS v3.5 - RUNTIME LIFECYCLE ORCHESTRATOR (DURABLE SPINE)
# =========================================================
#
# CONTRACT:
# - Compose EXISTING public Runtime APIs into one durable vertical slice:
#   goal -> run -> plan -> task -> action -> read execution -> verification
#   -> artifact, all persisted via AgentRuntime public methods.
# - No modifications to RuntimeStore, AgentRuntime, contracts, ToolInvoker,
#   ExecutionBoundary, PolicyService, ApprovalGate, ReadOnlyExecutionBridge,
#   or ReadOnlyExecutionHarness.
# - No new execution bridges, review layers, or dry-run layers.
# - Reuses the existing read-only execution path (ActionEvidenceHarness) only.
# - Verifier-owned completion: a run is completed ONLY when verification passes.
# - Failures remain visible (run/plan/task/action marked failed; no artifact).
# - Artifact persistence is runtime-only (no filesystem artifact writes).
# =========================================================

import hashlib
import json

from core.contracts.artifacts import ArtifactLink, ArtifactRecord
from core.contracts.runtime import (
    ActionRecord,
    GoalRequest,
    PlanRecord,
    TaskRecord,
)
from core.services.action_evidence_harness import ActionEvidenceHarness
from core.services.completion_gate import CompletionGate
from core.services.read_action_planner import ReadActionPlanner
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore
from core.services.verification import VerificationService


DEFAULT_STORE_PATH = "data/runtime/lifecycle_store.json"


class RuntimeLifecycleOrchestrator:
    SERVICE_NAME = "runtime_lifecycle_orchestrator"

    def __init__(
        self,
        runtime: AgentRuntime,
        read_action_planner: ReadActionPlanner | None = None,
        evidence_harness: ActionEvidenceHarness | None = None,
        verification_service: VerificationService | None = None,
        completion_gate: CompletionGate | None = None,
    ):
        if not isinstance(runtime, AgentRuntime):
            raise ValueError("runtime_must_be_agent_runtime")
        if read_action_planner is not None and not isinstance(
            read_action_planner,
            ReadActionPlanner,
        ):
            raise ValueError("read_action_planner_must_be_read_action_planner")
        if evidence_harness is not None and not isinstance(
            evidence_harness,
            ActionEvidenceHarness,
        ):
            raise ValueError("evidence_harness_must_be_action_evidence_harness")
        if verification_service is not None and not isinstance(
            verification_service,
            VerificationService,
        ):
            raise ValueError("verification_service_must_be_verification_service")
        if completion_gate is not None and not isinstance(
            completion_gate,
            CompletionGate,
        ):
            raise ValueError("completion_gate_must_be_completion_gate")

        self.runtime = runtime
        self.read_action_planner = read_action_planner or ReadActionPlanner()
        self.evidence_harness = evidence_harness or ActionEvidenceHarness()
        self.verification_service = verification_service or VerificationService()
        self.completion_gate = completion_gate or CompletionGate()

    def run(self, goal_input, base_dir, planning_context=None) -> dict:
        if base_dir is None or not str(base_dir).strip():
            raise ValueError("base_dir_required")
        if planning_context is not None and not isinstance(planning_context, dict):
            raise ValueError("planning_context_must_be_dict")

        # Fail-closed resolution of the executable read operation (reused service).
        planner_output = self.read_action_planner.plan(goal_input)
        operation = planner_output["action_kind"]
        path = planner_output["path"]

        # ---- goal -> run (PERSISTED) ----
        goal_request = self._goal_request(goal_input, operation, path)
        run = self.runtime.submit_goal(goal_request)

        # ---- run -> plan (PERSISTED) ----
        plan = PlanRecord(
            run_id=run.run_id,
            status="draft",
            assumptions=self._assumptions_from_context(planning_context),
            open_questions=[],
            completion_tests=[f"{operation} execution verified"],
        )
        self.runtime.create_draft_plan(run.run_id, plan)
        self.runtime.transition_run(run.run_id, "planning")

        # ---- plan -> task (PERSISTED) ----
        task = TaskRecord(
            run_id=run.run_id,
            title=self._task_title(operation, path),
            description=goal_request.objective,
            status="pending",
            priority=50,
            depends_on=[],
            acceptance_criteria=[f"{operation} verified"],
        )
        self.runtime.create_task(run.run_id, task)

        # ---- task -> action (PERSISTED) ----
        action = ActionRecord(
            task_id=task.task_id,
            kind=operation,
            status="proposed",
            risk_level="read",
        )
        self.runtime.create_action(task.task_id, action)

        # ---- pre-execution lifecycle transitions ----
        self.runtime.transition_run(run.run_id, "running")
        self.runtime.transition_plan(plan.plan_id, "ready")
        self.runtime.transition_plan(plan.plan_id, "active")
        self.runtime.transition_task(task.task_id, "ready")
        self.runtime.transition_task(task.task_id, "in_progress")
        self.runtime.transition_action(action.action_id, "approved")

        # ---- action -> read execution (REUSED existing read-only path) ----
        executable_action = action.to_dict()
        executable_action["status"] = "approved"
        executable_action["path"] = path
        evidence_result = self.evidence_harness.run(executable_action, base_dir)

        executed = evidence_result["executed"] is True
        verified = evidence_result["verified"] is True

        # ---- execution -> verification (PERSISTED) ----
        verification = self._build_verification(
            task.task_id,
            action.action_id,
            evidence_result,
        )
        self.runtime.create_verification(verification)

        # ---- verifier-owned completion ----
        gate_decision = self.completion_gate.can_complete(verification)
        completed = gate_decision["allowed"] is True and verified and executed

        artifact_record = None
        links = []
        if completed:
            self.runtime.transition_action(action.action_id, "running")
            self.runtime.transition_action(action.action_id, "completed")
            self.runtime.transition_task(task.task_id, "completed")
            self.runtime.transition_plan(plan.plan_id, "completed")
            self.runtime.transition_run(run.run_id, "completed")

            # ---- verification -> artifact (PERSISTED, runtime-only) ----
            artifact_record, links = self._persist_artifact(
                run_id=run.run_id,
                plan_id=plan.plan_id,
                task_id=task.task_id,
                action_id=action.action_id,
                verification_id=verification.verification_id,
                operation=operation,
                path=path,
                evidence_result=evidence_result,
            )
        else:
            # Failure must remain visible; never mask a failed action as success.
            self.runtime.transition_action(action.action_id, "running")
            self.runtime.transition_action(action.action_id, "failed")
            self.runtime.transition_task(task.task_id, "failed")
            self.runtime.transition_plan(plan.plan_id, "failed")
            self.runtime.transition_run(run.run_id, "failed")

        final_run = self.runtime.get_run(run.run_id)
        final_plan = self.runtime.get_plan(plan.plan_id)
        final_task = self._get_task(run.run_id, task.task_id)
        final_action = self._get_action(task.task_id, action.action_id)

        return {
            "service": self.SERVICE_NAME,
            "planning_context": planning_context,
            "memory_influence": self._memory_influence_from_context(planning_context),
            "executed": executed,
            "verified": verified,
            "completed": completed,
            "completion_gate": gate_decision,
            "run": final_run.to_dict() if final_run is not None else None,
            "plan": final_plan.to_dict() if final_plan is not None else None,
            "task": final_task.to_dict() if final_task is not None else None,
            "action": final_action.to_dict() if final_action is not None else None,
            "verification": verification.to_dict(),
            "artifact": artifact_record.to_dict() if artifact_record else None,
            "artifact_links": [link.to_dict() for link in links],
            "evidence": evidence_result["artifact"],
        }

    # -----------------------------------------------------
    # Helpers (pure composition; no frozen-module changes)
    # -----------------------------------------------------

    def _goal_request(self, goal_input, operation: str, path: str) -> GoalRequest:
        objective = self._task_title(operation, path)
        title = None
        goal_id = None
        if isinstance(goal_input, dict):
            raw_title = goal_input.get("title")
            if isinstance(raw_title, str) and raw_title.strip():
                title = raw_title.strip()
            raw_goal_id = goal_input.get("goal_id")
            if isinstance(raw_goal_id, str) and raw_goal_id.strip():
                goal_id = raw_goal_id.strip()

        kwargs = {
            "title": title or f"Goal: {objective}",
            "objective": objective,
            "constraints": ["read_only"],
            "acceptance_criteria": [f"{operation} verified"],
        }
        if goal_id is not None:
            kwargs["goal_id"] = goal_id
        return GoalRequest(**kwargs)

    def _task_title(self, operation: str, path: str) -> str:
        title = f"{operation} {path}".strip()
        return title or operation

    def _assumptions_from_context(self, planning_context) -> list:
        # CP177/Phase 08: persist traceable recall + memory_id influence in
        # plan.assumptions (PlanRecord has no metadata field). Deterministic.
        if not isinstance(planning_context, dict):
            return []

        refs = []
        count = planning_context.get("recall_count")
        if isinstance(count, int):
            refs.append(f"recall:count:{count}")

        influence = planning_context.get("memory_influence") or {}
        if influence.get("improved_from_prior_run") is True:
            refs.append("recall:improved_from_prior:true")

        for memory_id in influence.get("memory_ids_used") or []:
            if isinstance(memory_id, str) and memory_id.strip():
                refs.append(f"recall:memory_id:{memory_id.strip()}")

        for entry in influence.get("influences") or []:
            if not isinstance(entry, dict):
                continue
            memory_id = entry.get("memory_id")
            memory_kind = entry.get("memory_kind")
            influence_type = entry.get("influence_type")
            if not isinstance(memory_id, str) or not memory_id.strip():
                continue
            normalized_id = memory_id.strip()
            if isinstance(memory_kind, str) and memory_kind.strip():
                refs.append(f"recall:memory_kind:{memory_kind.strip()}:{normalized_id}")
            if isinstance(influence_type, str) and influence_type.strip():
                refs.append(
                    f"recall:influence_type:{influence_type.strip()}:{normalized_id}",
                )

        for run_id in planning_context.get("prior_runs") or []:
            if isinstance(run_id, str) and run_id.strip():
                refs.append(f"recall:prior_run:{run_id.strip()}")

        for artifact_id in planning_context.get("prior_artifacts") or []:
            if isinstance(artifact_id, str) and artifact_id.strip():
                refs.append(f"recall:prior_artifact:{artifact_id.strip()}")

        for reflection in planning_context.get("prior_reflections") or []:
            reflection_id = None
            if isinstance(reflection, dict):
                reflection_id = reflection.get("reflection_id")
            elif isinstance(reflection, str):
                reflection_id = reflection
            if isinstance(reflection_id, str) and reflection_id.strip():
                refs.append(f"recall:prior_reflection:{reflection_id.strip()}")

        return self._dedupe_assumption_refs(refs)

    def _memory_influence_from_context(self, planning_context):
        if not isinstance(planning_context, dict):
            return None
        influence = planning_context.get("memory_influence")
        if isinstance(influence, dict):
            return influence
        return None

    def _dedupe_assumption_refs(self, refs: list) -> list:
        seen = set()
        ordered = []
        for ref in refs:
            if ref in seen:
                continue
            seen.add(ref)
            ordered.append(ref)
        return ordered

    def _build_verification(self, task_id: str, action_id: str, evidence_result: dict):
        verified = evidence_result["verified"] is True
        artifact_evidence = evidence_result.get("artifact")
        reason = ""
        if isinstance(artifact_evidence, dict):
            vr = artifact_evidence.get("verification_result")
            if isinstance(vr, dict):
                reason = vr.get("reason", "") or ""

        check = {
            "name": "read_execution_verified",
            "status": "pass" if verified else "fail",
            "required": True,
            "reason": reason,
        }
        return self.verification_service.create_result(
            subject_kind="task",
            subject_id=task_id,
            checks=[check],
            evidence={"source_ids": [action_id]},
        )

    def _persist_artifact(
        self,
        *,
        run_id: str,
        plan_id: str,
        task_id: str,
        action_id: str,
        verification_id: str,
        operation: str,
        path: str,
        evidence_result: dict,
    ):
        evidence_payload = evidence_result["artifact"]
        serialized = json.dumps(evidence_payload, sort_keys=True, ensure_ascii=False)
        encoded = serialized.encode("utf-8")
        sha256 = hashlib.sha256(encoded).hexdigest()

        metadata = {
            "run_id": run_id,
            "plan_id": plan_id,
            "task_id": task_id,
            "action_id": action_id,
            "verification_id": verification_id,
            "operation": operation,
            "path": path,
            "evidence": evidence_payload,
        }
        artifact = ArtifactRecord(
            kind="trace",
            uri=f"runtime://run/{run_id}/task/{task_id}/action/{action_id}/evidence",
            mime_type="application/json",
            sha256=sha256,
            bytes=len(encoded),
            producer_kind="action",
            producer_id=action_id,
            metadata=metadata,
            retention_class="standard",
        )
        self.runtime.create_artifact(artifact)

        link_specs = [
            (run_id, "run_artifact"),
            (plan_id, "plan_artifact"),
            (task_id, "task_artifact"),
            (action_id, "action_artifact"),
            (verification_id, "verification_artifact"),
        ]
        links = []
        for parent_id, relation in link_specs:
            link = ArtifactLink(
                parent_id=parent_id,
                child_id=artifact.artifact_id,
                relation=relation,
            )
            self.runtime.link_artifact(link)
            links.append(link)

        return artifact, links

    def _get_task(self, run_id: str, task_id: str):
        for task in self.runtime.list_tasks(run_id):
            if task.task_id == task_id:
                return task
        return None

    def _get_action(self, task_id: str, action_id: str):
        for action in self.runtime.list_actions(task_id):
            if action.action_id == action_id:
                return action
        return None


def run_goal_to_artifact(
    goal_input,
    base_dir,
    store_path=DEFAULT_STORE_PATH,
    planning_context=None,
    *,
    allow_deprecated: bool = False,
) -> dict:
    """Lifecycle-only entry (no memory ingest / reflection).

    RETIRED for operator use (Phase 09). Prefer
    ``runtime_outcome_harness.run_goal_outcome()`` for the authoritative path.

    Composes existing public Runtime APIs only. ``planning_context`` (optional)
    carries recall references that are persisted into the plan.

    Historical tests may pass ``allow_deprecated=True`` or set
    ``JARVIS_ALLOW_DEPRECATED_RUNTIME=1``.
    """
    from core.services.legacy_runtime_retirement import block_deprecated_runtime

    block_deprecated_runtime(
        "run_goal_to_artifact()",
        allow_deprecated=allow_deprecated,
    )

    if store_path is None or not str(store_path).strip():
        raise ValueError("store_path_required")

    runtime = AgentRuntime(RuntimeStore(store_path))
    orchestrator = RuntimeLifecycleOrchestrator(runtime)
    return orchestrator.run(goal_input, base_dir, planning_context=planning_context)
