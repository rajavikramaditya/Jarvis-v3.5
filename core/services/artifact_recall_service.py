# =========================================================
# FILE: core/services/artifact_recall_service.py
# JARVIS v3.5 - ARTIFACT RECALL SERVICE (DETERMINISTIC)
# =========================================================
#
# CONTRACT:
# - Given a goal, find related prior successful runs + their artifacts.
# - Simple deterministic matching over existing MemoryService only.
# - No LLM, embeddings, semantic search, or vector work.
# - Read-only; fail closed on malformed input.
# =========================================================

from core.contracts.memory import MemoryQuery
from core.services.memory import MemoryService


class ArtifactRecallService:
    SERVICE_NAME = "artifact_recall_service"
    DEFAULT_LIMIT = 100
    SUCCESS_OUTCOME = "success"

    def __init__(self, memory_service: MemoryService):
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        self.memory_service = memory_service

    def recall(self, goal_input) -> dict:
        goal_key = self._goal_key(goal_input)

        query = MemoryQuery(
            query_text=goal_key,
            memory_kinds=["episodic"],
            scopes=["run"],
            limit=self.DEFAULT_LIMIT,
        )
        bundle = self.memory_service.search(query)

        episodes = []
        artifact_ids = []
        run_ids = []
        for item in bundle.items:
            if item.episode_outcome != self.SUCCESS_OUTCOME:
                continue

            episodes.append(
                {
                    "memory_id": item.memory_id,
                    "run_id": item.run_id,
                    "artifact_id": item.artifact_id,
                    "verification_id": item.verification_id,
                    "episode_title": item.episode_title,
                    "episode_summary": item.episode_summary,
                    "episode_outcome": item.episode_outcome,
                }
            )
            if item.run_id is not None:
                run_ids.append(item.run_id)
            if item.artifact_id is not None:
                artifact_ids.append(item.artifact_id)

        return {
            "service": self.SERVICE_NAME,
            "goal_key": goal_key,
            "count": len(episodes),
            "matched_artifacts": self._dedupe(artifact_ids),
            "matched_runs": self._dedupe(run_ids),
            "episodes": episodes,
        }

    def _goal_key(self, goal_input) -> str:
        if not isinstance(goal_input, dict):
            raise ValueError("goal_input_must_be_dict")

        goal = goal_input.get("goal")
        if goal is None or not str(goal).strip():
            raise ValueError("goal_required")

        path = goal_input.get("path", "")
        if path is None:
            path = ""
        if not isinstance(path, str):
            raise ValueError("path_must_be_text")

        operation = str(goal).strip()
        return f"{operation} {path.strip()}".strip()

    def _dedupe(self, values) -> list:
        seen = set()
        ordered = []
        for value in values:
            if value in seen:
                continue
            seen.add(value)
            ordered.append(value)
        return ordered
