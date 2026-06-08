# =========================================================
# FILE: core/services/runtime_correction_service.py
# JARVIS v3.5 - RUNTIME CORRECTION SERVICE (Phase 11)
# =========================================================
#
# CONTRACT:
# - Record structured correction/lesson history from terminal runs.
# - Persist as procedural MemoryItem via MemoryService only.
# - Corrections are retrievable by goal for future planning influence.
# - No model fine-tuning or autonomous self-modification.
# =========================================================

from core.contracts.memory import MemoryItem
from core.services.memory import MemoryService


class RuntimeCorrectionService:
    SERVICE_NAME = "runtime_correction_service"
    MEMORY_SOURCE = "runtime_correction"

    def __init__(self, memory_service: MemoryService):
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        self.memory_service = memory_service

    def record_from_run(self, orchestrator_result, reflection_record=None) -> dict:
        result = self._validate(orchestrator_result)
        run = result["run"]
        run_id = run["run_id"]
        goal_key = self._goal_key(result)
        lesson = self._lesson(result, reflection_record)
        recommended = self._recommended_action(result, reflection_record)

        correction = {
            "service": self.SERVICE_NAME,
            "correction_id": f"correction-{run_id}",
            "run_id": run_id,
            "goal_key": goal_key,
            "lesson": lesson,
            "recommended_action": recommended,
            "outcome": self._outcome(result),
        }

        item = MemoryItem(
            memory_id=correction["correction_id"],
            memory_kind="procedural",
            scope="run",
            title=f"correction:{goal_key}",
            content_text=goal_key,
            summary_text=lesson,
            confidence=0.8 if correction["outcome"] == "failure" else 1.0,
            run_id=run_id,
            source=self.MEMORY_SOURCE,
            status="active",
            episode_outcome=correction["outcome"],
        )
        self.memory_service.save(item)
        correction["memory_id"] = item.memory_id
        return correction

    def list_for_goal(self, goal_input) -> list:
        goal_key = self._goal_key_from_input(goal_input)
        corrections = []
        for item in self.memory_service.list_by_kind("procedural"):
            if item.source != self.MEMORY_SOURCE:
                continue
            if item.content_text != goal_key:
                continue
            corrections.append(
                {
                    "correction_id": item.memory_id,
                    "memory_id": item.memory_id,
                    "run_id": item.run_id,
                    "goal_key": item.content_text,
                    "lesson": item.summary_text,
                    "outcome": item.episode_outcome,
                },
            )
        return corrections

    def _lesson(self, result: dict, reflection_record) -> str:
        if reflection_record is not None:
            lessons = getattr(reflection_record, "lessons", None)
            if isinstance(lessons, list) and lessons:
                first = lessons[0]
                if isinstance(first, str) and first.strip():
                    return first.strip()
            summary = getattr(reflection_record, "summary", None)
            if isinstance(summary, str) and summary.strip():
                return summary.strip()

        reflection = result.get("reflection")
        if isinstance(reflection, dict):
            lessons = reflection.get("lessons")
            if isinstance(lessons, list) and lessons:
                return str(lessons[0]).strip()
            summary = reflection.get("summary")
            if isinstance(summary, str) and summary.strip():
                return summary.strip()

        objective = self._text((result.get("run") or {}).get("objective")) or "run"
        return f"lesson:{objective}"

    def _recommended_action(self, result: dict, reflection_record) -> str:
        follow_ups = None
        if reflection_record is not None:
            follow_ups = getattr(reflection_record, "follow_up_actions", None)
        if follow_ups is None and isinstance(result.get("reflection"), dict):
            follow_ups = result["reflection"].get("follow_up_actions")
        if isinstance(follow_ups, list) and follow_ups:
            first = follow_ups[0]
            if isinstance(first, str) and first.strip():
                return first.strip()
        if self._outcome(result) == "failure":
            return "retry_with_corrected_inputs"
        return "reuse_prior_success_pattern"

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
        artifact = result.get("artifact")
        if isinstance(artifact, dict):
            metadata = artifact.get("metadata")
            if isinstance(metadata, dict):
                raw_path = metadata.get("path", "")
                if isinstance(raw_path, str):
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

    def _text(self, value):
        if isinstance(value, str) and value.strip():
            return value.strip()
        return None
