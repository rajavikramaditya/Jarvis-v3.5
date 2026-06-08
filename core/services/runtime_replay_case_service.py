# =========================================================
# FILE: core/services/runtime_replay_case_service.py
# JARVIS v3.5 - RUNTIME REPLAY CASE SERVICE (Phase 11)
# =========================================================
#
# CONTRACT:
# - Generate deterministic replay-case records from terminal run outcomes.
# - Persist as procedural MemoryItem via MemoryService only.
# - No model fine-tuning, autonomous self-modification, or skill promotion.
# =========================================================

from core.contracts.memory import MemoryItem
from core.services.memory import MemoryService


class RuntimeReplayCaseService:
    SERVICE_NAME = "runtime_replay_case_service"
    MEMORY_SOURCE = "runtime_replay_case"

    def __init__(self, memory_service: MemoryService):
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        self.memory_service = memory_service

    def generate(self, orchestrator_result) -> dict:
        result = self._validate(orchestrator_result)
        run = result["run"]
        run_id = run["run_id"]
        goal_key = self._goal_key(result)
        outcome = self._outcome(result)

        replay_case = {
            "service": self.SERVICE_NAME,
            "replay_case_id": f"replay-case-{run_id}",
            "run_id": run_id,
            "goal_key": goal_key,
            "outcome": outcome,
            "goal_input": self._goal_input(result),
            "evidence": {
                "run_id": run_id,
                "verification_id": self._text((result.get("verification") or {}).get("verification_id")),
                "artifact_id": self._artifact_id(result.get("artifact")),
            },
        }

        item = MemoryItem(
            memory_id=replay_case["replay_case_id"],
            memory_kind="procedural",
            scope="run",
            title=f"replay:{goal_key}",
            content_text=goal_key,
            summary_text=f"replay:{outcome}:{goal_key}",
            confidence=1.0 if outcome == "success" else 0.5,
            run_id=run_id,
            artifact_id=replay_case["evidence"]["artifact_id"],
            verification_id=replay_case["evidence"]["verification_id"],
            source=self.MEMORY_SOURCE,
            status="active",
            episode_outcome=outcome,
        )
        self.memory_service.save(item)
        replay_case["memory_id"] = item.memory_id
        return replay_case

    def list_for_goal(self, goal_input) -> list:
        goal_key = self._goal_key_from_input(goal_input)
        cases = []
        for item in self.memory_service.list_by_kind("procedural"):
            if item.source != self.MEMORY_SOURCE:
                continue
            if item.content_text != goal_key:
                continue
            cases.append(self._case_from_item(item))
        return cases

    def list_all(self) -> list:
        cases = []
        for item in self.memory_service.list_by_kind("procedural"):
            if item.source != self.MEMORY_SOURCE:
                continue
            cases.append(self._case_from_item(item))
        return cases

    def get(self, replay_case_id: str) -> dict | None:
        replay_case_id = self._text(replay_case_id)
        if not replay_case_id:
            raise ValueError("replay_case_id_required")
        item = self.memory_service.get(replay_case_id)
        if item is None or item.source != self.MEMORY_SOURCE:
            return None
        return self._case_from_item(item)

    def _case_from_item(self, item: MemoryItem) -> dict:
        goal_key = item.content_text
        return {
            "replay_case_id": item.memory_id,
            "run_id": item.run_id,
            "goal_key": goal_key,
            "goal_input": self._goal_input_from_key(goal_key),
            "outcome": item.episode_outcome or "unknown",
            "memory_id": item.memory_id,
            "verification_id": item.verification_id,
            "artifact_id": item.artifact_id,
        }

    def _goal_input_from_key(self, goal_key: str) -> dict:
        if not isinstance(goal_key, str) or not goal_key.strip():
            raise ValueError("goal_key_required")
        parts = goal_key.split(None, 1)
        goal = parts[0]
        path = parts[1] if len(parts) == 2 else ""
        return {"goal": goal, "path": path}

    def _validate(self, orchestrator_result) -> dict:
        if not isinstance(orchestrator_result, dict):
            raise ValueError("orchestrator_result_must_be_dict")
        run = orchestrator_result.get("run")
        if not isinstance(run, dict) or not self._text(run.get("run_id")):
            raise ValueError("orchestrator_result_missing_run")
        return orchestrator_result

    def _outcome(self, result: dict) -> str:
        if result.get("completed") is True and result.get("verified") is True:
            return "success"
        if (result.get("run") or {}).get("status") == "failed":
            return "failure"
        return "unknown"

    def _goal_key(self, result: dict) -> str:
        run = result.get("run") or {}
        objective = self._text(run.get("objective"))
        if objective:
            return objective
        goal_input = self._goal_input(result)
        return self._goal_key_from_input(goal_input)

    def _goal_input(self, result: dict) -> dict:
        action = result.get("action") or {}
        operation = action.get("kind") or ""
        path = ""
        run = result.get("run") or {}
        objective = self._text(run.get("objective"))
        if objective:
            parts = objective.split(None, 1)
            if parts:
                operation = operation or parts[0]
            if len(parts) == 2:
                path = parts[1]
        artifact = result.get("artifact")
        if isinstance(artifact, dict):
            metadata = artifact.get("metadata")
            if isinstance(metadata, dict):
                raw_path = metadata.get("path", "")
                if isinstance(raw_path, str) and raw_path.strip():
                    path = raw_path
        return {"goal": operation, "path": path}

    def _goal_key_from_input(self, goal_input) -> str:
        if not isinstance(goal_input, dict):
            raise ValueError("goal_input_must_be_dict")
        goal = goal_input.get("goal")
        if not isinstance(goal, str) or not goal.strip():
            raise ValueError("goal_required")
        path = goal_input.get("path", "")
        if path is None:
            path = ""
        if not isinstance(path, str):
            raise ValueError("path_must_be_text")
        return f"{goal.strip()} {path.strip()}".strip()

    def _artifact_id(self, artifact):
        if isinstance(artifact, dict):
            return self._text(artifact.get("artifact_id"))
        return None

    def _text(self, value):
        if isinstance(value, str) and value.strip():
            return value.strip()
        return None
