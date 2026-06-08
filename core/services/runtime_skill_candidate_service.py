# =========================================================
# FILE: core/services/runtime_skill_candidate_service.py
# JARVIS v3.5 - RUNTIME SKILL CANDIDATE SERVICE (Phase 12)
# =========================================================
#
# CONTRACT:
# - Promote repeated verified success into structured skill candidate records.
# - Requires MIN_VERIFIED_SUCCESSES before candidate creation (no one-shot promotion).
# - Persist as procedural MemoryItem via MemoryService only; inactive (archived) by default.
# - Store provenance: supporting run IDs, verification refs, artifact refs.
# - Recall and reject candidates; never auto-promote to active skill.
# - No LLM skills, autonomous self-modification, or profile memory merge.
# =========================================================

import json

from core.contracts.memory import MemoryItem
from core.services.artifact_recall_service import ArtifactRecallService
from core.services.memory import MemoryService


class RuntimeSkillCandidateService:
    SERVICE_NAME = "runtime_skill_candidate_service"
    MEMORY_SOURCE = "runtime_skill_candidate"
    MIN_VERIFIED_SUCCESSES = 2
    CANDIDATE_STATUS = "archived"
    PROMOTION_STATUS = "candidate"

    def __init__(
        self,
        memory_service: MemoryService,
        recall_service: ArtifactRecallService | None = None,
    ):
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        if recall_service is not None and not isinstance(
            recall_service,
            ArtifactRecallService,
        ):
            raise ValueError("recall_service_must_be_artifact_recall_service")
        self.memory_service = memory_service
        self.recall_service = recall_service or ArtifactRecallService(memory_service)

    def evaluate_after_success(self, orchestrator_result) -> dict:
        result = self._validate_success(orchestrator_result)
        goal_input = self._goal_input(result)
        goal_key = self._goal_key_from_input(goal_input)
        recall = self.recall_service.recall(goal_input)
        success_count = recall["count"]

        if success_count < self.MIN_VERIFIED_SUCCESSES:
            return {
                "service": self.SERVICE_NAME,
                "created": False,
                "updated": False,
                "reason": "insufficient_verified_successes",
                "success_count": success_count,
                "required_count": self.MIN_VERIFIED_SUCCESSES,
                "skill_candidate": None,
            }

        provenance = self._provenance_from_recall(recall)
        skill_id = self._skill_id(goal_key)
        existing = self.memory_service.get(skill_id)
        metadata = self._metadata(
            goal_key=goal_key,
            goal_input=goal_input,
            provenance=provenance,
            success_count=success_count,
        )

        item = MemoryItem(
            memory_id=skill_id,
            memory_kind="procedural",
            scope="project",
            title=f"skill_candidate:{goal_key}",
            content_text=goal_key,
            summary_text=json.dumps(metadata, sort_keys=True),
            confidence=min(1.0, 0.5 + (0.1 * success_count)),
            run_id=provenance["supporting_run_ids"][-1] if provenance["supporting_run_ids"] else None,
            artifact_id=provenance["artifact_ids"][-1] if provenance["artifact_ids"] else None,
            verification_id=provenance["verification_ids"][-1]
            if provenance["verification_ids"]
            else None,
            source=self.MEMORY_SOURCE,
            status=self.CANDIDATE_STATUS,
            episode_outcome=self.PROMOTION_STATUS,
            episode_title=goal_key,
            episode_summary=f"candidate:{goal_key}:{success_count}_verified",
        )
        self.memory_service.save(item)

        skill_candidate = self._skill_record(item, metadata)
        return {
            "service": self.SERVICE_NAME,
            "created": existing is None,
            "updated": existing is not None,
            "reason": "repeated_verified_success",
            "success_count": success_count,
            "required_count": self.MIN_VERIFIED_SUCCESSES,
            "skill_candidate": skill_candidate,
        }

    def recall_for_goal(self, goal_input) -> list:
        goal_key = self._goal_key_from_input(goal_input)
        candidates = []
        for item in self.memory_service.list_by_kind(
            "procedural",
            include_non_active=True,
        ):
            if item.source != self.MEMORY_SOURCE:
                continue
            if item.status == "rejected":
                continue
            if item.content_text != goal_key:
                continue
            metadata = self._parse_metadata(item.summary_text)
            candidates.append(self._skill_record(item, metadata))
        return candidates

    def reject(self, skill_id: str, reason: str | None = None) -> dict:
        skill_id = self._require_text(skill_id, "skill_id")
        item = self.memory_service.get(skill_id)
        if item is None or item.source != self.MEMORY_SOURCE:
            raise ValueError("skill_candidate_not_found")

        metadata = self._parse_metadata(item.summary_text)
        metadata["rejection_reason"] = reason or "rejected_without_reason"
        metadata["promotion_status"] = "rejected"

        rejected = MemoryItem(
            memory_id=item.memory_id,
            memory_kind=item.memory_kind,
            scope=item.scope,
            title=item.title,
            content_text=item.content_text,
            summary_text=json.dumps(metadata, sort_keys=True),
            confidence=item.confidence,
            created_at=item.created_at,
            run_id=item.run_id,
            artifact_id=item.artifact_id,
            verification_id=item.verification_id,
            source=item.source,
            status="rejected",
            episode_outcome="rejected",
            episode_title=item.episode_title,
            episode_summary=item.episode_summary,
        )
        self.memory_service.save(rejected)
        return {
            "service": self.SERVICE_NAME,
            "skill_id": skill_id,
            "status": "rejected",
            "reason": metadata["rejection_reason"],
            "skill_candidate": self._skill_record(rejected, metadata),
        }

    def _skill_record(self, item: MemoryItem, metadata: dict) -> dict:
        return {
            "skill_id": item.memory_id,
            "memory_id": item.memory_id,
            "goal_key": item.content_text,
            "status": item.status,
            "promotion_status": metadata.get("promotion_status", self.PROMOTION_STATUS),
            "metadata": metadata,
            "provenance": metadata.get("provenance", {}),
            "success_count": metadata.get("success_count", 0),
        }

    def _metadata(self, *, goal_key, goal_input, provenance, success_count) -> dict:
        return {
            "goal_key": goal_key,
            "workflow": goal_input.get("goal"),
            "path": goal_input.get("path", ""),
            "success_count": success_count,
            "promotion_status": self.PROMOTION_STATUS,
            "provenance": provenance,
        }

    def _provenance_from_recall(self, recall: dict) -> dict:
        run_ids = []
        verification_ids = []
        artifact_ids = []
        memory_ids = []
        for episode in recall.get("episodes") or []:
            run_id = episode.get("run_id")
            if isinstance(run_id, str) and run_id.strip():
                run_ids.append(run_id.strip())
            verification_id = episode.get("verification_id")
            if isinstance(verification_id, str) and verification_id.strip():
                verification_ids.append(verification_id.strip())
            artifact_id = episode.get("artifact_id")
            if isinstance(artifact_id, str) and artifact_id.strip():
                artifact_ids.append(artifact_id.strip())
            memory_id = episode.get("memory_id")
            if isinstance(memory_id, str) and memory_id.strip():
                memory_ids.append(memory_id.strip())
        return {
            "supporting_run_ids": self._dedupe(run_ids),
            "verification_ids": self._dedupe(verification_ids),
            "artifact_ids": self._dedupe(artifact_ids),
            "memory_ids": self._dedupe(memory_ids),
        }

    def _validate_success(self, orchestrator_result) -> dict:
        if not isinstance(orchestrator_result, dict):
            raise ValueError("orchestrator_result_must_be_dict")
        if orchestrator_result.get("completed") is not True:
            raise ValueError("run_not_completed")
        if orchestrator_result.get("verified") is not True:
            raise ValueError("run_not_verified")
        run = orchestrator_result.get("run")
        if not isinstance(run, dict):
            raise ValueError("orchestrator_result_missing_run")
        return orchestrator_result

    def _goal_input(self, result: dict) -> dict:
        run = result.get("run") or {}
        objective = self._text(run.get("objective"))
        if objective:
            parts = objective.split(None, 1)
            goal = parts[0]
            path = parts[1] if len(parts) == 2 else ""
            return {"goal": goal, "path": path}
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

    def _skill_id(self, goal_key: str) -> str:
        slug = goal_key.replace(" ", "--")
        return f"skill-candidate-{slug}"

    def _parse_metadata(self, summary_text: str) -> dict:
        if not isinstance(summary_text, str) or not summary_text.strip():
            return {}
        try:
            parsed = json.loads(summary_text)
        except json.JSONDecodeError:
            return {}
        if isinstance(parsed, dict):
            return parsed
        return {}

    def _dedupe(self, values: list) -> list:
        seen = set()
        ordered = []
        for value in values:
            if value in seen:
                continue
            seen.add(value)
            ordered.append(value)
        return ordered

    def _text(self, value):
        if isinstance(value, str) and value.strip():
            return value.strip()
        return None

    def _require_text(self, value, field_name):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"missing_{field_name}")
        return value.strip()
