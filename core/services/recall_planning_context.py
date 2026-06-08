# =========================================================
# FILE: core/services/recall_planning_context.py
# JARVIS v3.5 - RECALL PLANNING CONTEXT (CP177 / Phase 07)
# =========================================================
#
# CONTRACT:
# - Given a goal, build a deterministic planner-safe recall context bundle:
#     episodic + optional semantic/profile supplements with provenance.
# - Reuses ArtifactRecallService + AgentRuntime.list_reflections only.
# - Summaries only; no raw transcript/content_text flooding.
# - Deterministic; optional embedding rerank via EmbeddingRecallService seam.
# - Read-only; fail closed (recall input validation delegated to recall service).
# - No frozen-module modifications.
# =========================================================

from core.contracts.memory import MemoryBundle, MemoryQuery
from core.services.artifact_recall_service import ArtifactRecallService
from core.services.embedding_recall_service import EmbeddingRecallService
from core.services.memory import MemoryService
from core.services.runtime import AgentRuntime


class RecallPlanningContext:
    SERVICE_NAME = "recall_planning_context"
    MAX_SEMANTIC_ITEMS = 3
    MAX_PROFILE_ITEMS = 3
    MAX_WORKING_ITEMS = 3
    MAX_REFLECTION_ITEMS = 5

    def __init__(
        self,
        memory_service: MemoryService,
        runtime: AgentRuntime,
        recall_service: ArtifactRecallService | None = None,
        embedding_recall_service: EmbeddingRecallService | None = None,
    ):
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        if not isinstance(runtime, AgentRuntime):
            raise ValueError("runtime_must_be_agent_runtime")
        if recall_service is not None and not isinstance(
            recall_service,
            ArtifactRecallService,
        ):
            raise ValueError("recall_service_must_be_artifact_recall_service")
        if embedding_recall_service is not None and not isinstance(
            embedding_recall_service,
            EmbeddingRecallService,
        ):
            raise ValueError(
                "embedding_recall_service_must_be_embedding_recall_service",
            )

        self.memory_service = memory_service
        self.runtime = runtime
        self.recall_service = recall_service or ArtifactRecallService(memory_service)
        self.embedding_recall_service = embedding_recall_service or EmbeddingRecallService(
            memory_service,
            lexical_service=self.recall_service,
        )

    def build(self, goal_input, *, embedding_enabled: bool = False) -> dict:
        if embedding_enabled:
            recall = self.embedding_recall_service.recall(
                goal_input,
                embedding_enabled=True,
            )
        else:
            recall = self.recall_service.recall(goal_input)
        goal_key = recall["goal_key"]

        prior_runs = list(recall["matched_runs"])
        prior_artifacts = list(recall["matched_artifacts"])
        prior_reflections = self._prior_reflections(prior_runs)

        semantic_bundle = self._supplemental_bundle(
            goal_key,
            memory_kind="semantic",
            limit=self.MAX_SEMANTIC_ITEMS,
        )
        profile_bundle = self._supplemental_bundle(
            goal_key,
            memory_kind="profile",
            limit=self.MAX_PROFILE_ITEMS,
        )
        working_bundle = self._working_bundle(goal_key, goal_input)

        recall_bundle = self._planner_recall_bundle(
            episodic=recall["recall_bundle"],
            semantic=semantic_bundle,
            profile=profile_bundle,
            working=working_bundle,
        )
        memory_influence = self._build_memory_influence(recall_bundle)

        return {
            "service": self.SERVICE_NAME,
            "goal_key": goal_key,
            "prior_runs": prior_runs,
            "prior_artifacts": prior_artifacts,
            "prior_reflections": prior_reflections,
            "recall_count": recall["count"],
            "recall_bundle": recall_bundle,
            "memory_influence": memory_influence,
            "recall_route": recall.get("recall_route"),
        }

    def _build_memory_influence(self, recall_bundle: dict) -> dict:
        influences = []
        for section_name in ("episodic", "semantic", "profile", "working"):
            section = recall_bundle.get(section_name) or {}
            memory_kind = section.get("memory_kind") or section_name
            for item in section.get("items") or []:
                memory_id = item.get("memory_id")
                if not isinstance(memory_id, str) or not memory_id.strip():
                    continue
                provenance = item.get("provenance") or {}
                influences.append(
                    {
                        "memory_id": memory_id.strip(),
                        "memory_kind": item.get("memory_kind") or memory_kind,
                        "influence_type": f"prior_{section_name}",
                        "run_id": provenance.get("run_id"),
                        "artifact_id": provenance.get("artifact_id"),
                        "rank": item.get("rank"),
                    },
                )

        summary = recall_bundle.get("provenance_summary") or {}
        memory_ids_used = list(summary.get("memory_ids") or [])
        if not memory_ids_used:
            memory_ids_used = self._dedupe(
                [entry["memory_id"] for entry in influences],
            )

        return {
            "memory_ids_used": memory_ids_used,
            "influences": influences,
            "improved_from_prior_run": recall_bundle.get("total_count", 0) > 0,
        }

    def _planner_recall_bundle(
        self,
        episodic: dict,
        semantic: dict,
        profile: dict,
        working: dict,
    ) -> dict:
        memory_ids = []
        run_ids = []
        artifact_ids = []
        sources = []

        for section in (episodic, semantic, profile, working):
            summary = section.get("provenance_summary") or {}
            memory_ids.extend(summary.get("memory_ids") or [])
            run_ids.extend(summary.get("run_ids") or [])
            artifact_ids.extend(summary.get("artifact_ids") or [])
            sources.extend(summary.get("sources") or [])

        return {
            "goal_key": episodic.get("goal_key"),
            "episodic": episodic,
            "semantic": semantic,
            "profile": profile,
            "working": working,
            "total_count": (
                episodic.get("count", 0)
                + semantic.get("count", 0)
                + profile.get("count", 0)
                + working.get("count", 0)
            ),
            "provenance_summary": {
                "memory_ids": self._dedupe(memory_ids),
                "run_ids": self._dedupe(run_ids),
                "artifact_ids": self._dedupe(artifact_ids),
                "sources": self._dedupe(sources),
            },
        }

    def _working_bundle(self, goal_key: str, goal_input) -> dict:
        run_id = None
        if isinstance(goal_input, dict):
            candidate = goal_input.get("run_id")
            if isinstance(candidate, str) and candidate.strip():
                run_id = candidate.strip()

        session_bundle = self.memory_service.recall_working(
            query_text=goal_key,
            scope="session",
            limit=self.MAX_WORKING_ITEMS,
        )
        run_bundle = (
            self.memory_service.recall_working(
                query_text=goal_key,
                run_id=run_id,
                scope="run",
                limit=self.MAX_WORKING_ITEMS,
            )
            if run_id
            else MemoryBundle(
                query=MemoryQuery(
                    query_text=goal_key,
                    memory_kinds=["working"],
                    scopes=["run"],
                    limit=self.MAX_WORKING_ITEMS,
                ),
                items=[],
                total_found=0,
            )
        )

        combined = []
        seen = set()
        for item in list(session_bundle.items) + list(run_bundle.items):
            if item.memory_id in seen:
                continue
            seen.add(item.memory_id)
            combined.append(item)
            if len(combined) >= self.MAX_WORKING_ITEMS:
                break

        items = []
        for rank, item in enumerate(combined, start=1):
            provenance = {
                "memory_id": item.memory_id,
                "run_id": item.run_id,
                "task_id": item.task_id,
                "action_id": item.action_id,
                "artifact_id": item.artifact_id,
                "verification_id": item.verification_id,
                "source": item.source,
                "confidence": item.confidence,
            }
            items.append(
                {
                    "memory_kind": "working",
                    "memory_id": item.memory_id,
                    "summary": item.summary_text or item.title,
                    "provenance": provenance,
                    "rank": rank,
                },
            )

        memory_ids = [item["memory_id"] for item in items]
        return {
            "goal_key": goal_key,
            "memory_kind": "working",
            "count": len(items),
            "items": items,
            "provenance_summary": {
                "memory_ids": memory_ids,
                "run_ids": self._dedupe(
                    [p["run_id"] for p in (i["provenance"] for i in items) if p.get("run_id")],
                ),
                "artifact_ids": self._dedupe(
                    [
                        p["artifact_id"]
                        for p in (i["provenance"] for i in items)
                        if p.get("artifact_id")
                    ],
                ),
                "sources": self._dedupe(
                    [p["source"] for p in (i["provenance"] for i in items) if p.get("source")],
                ),
            },
        }

    def _supplemental_bundle(self, goal_key: str, memory_kind: str, limit: int) -> dict:
        query = MemoryQuery(
            query_text=goal_key,
            memory_kinds=[memory_kind],
            scopes=[],
            limit=limit,
        )
        bundle = self.memory_service.search(query)
        items = []
        for rank, item in enumerate(bundle.items[:limit], start=1):
            provenance = {
                "memory_id": item.memory_id,
                "run_id": item.run_id,
                "task_id": item.task_id,
                "action_id": item.action_id,
                "artifact_id": item.artifact_id,
                "verification_id": item.verification_id,
                "source": item.source,
                "confidence": item.confidence,
            }
            summary = item.summary_text or item.title
            if memory_kind == "profile" and item.preference_key:
                summary = f"{item.preference_key}={item.preference_value}"
            items.append(
                {
                    "memory_kind": memory_kind,
                    "memory_id": item.memory_id,
                    "summary": summary,
                    "provenance": provenance,
                    "rank": rank,
                },
            )

        memory_ids = [item["memory_id"] for item in items]
        return {
            "goal_key": goal_key,
            "memory_kind": memory_kind,
            "count": len(items),
            "items": items,
            "provenance_summary": {
                "memory_ids": memory_ids,
                "run_ids": self._dedupe(
                    [p["run_id"] for p in (i["provenance"] for i in items) if p.get("run_id")],
                ),
                "artifact_ids": self._dedupe(
                    [
                        p["artifact_id"]
                        for p in (i["provenance"] for i in items)
                        if p.get("artifact_id")
                    ],
                ),
                "sources": self._dedupe(
                    [p["source"] for p in (i["provenance"] for i in items) if p.get("source")],
                ),
            },
        }

    def _prior_reflections(self, prior_runs) -> list:
        reflections = []
        seen = set()
        for run_id in prior_runs:
            for reflection in self.runtime.list_reflections(run_id):
                if reflection.reflection_id in seen:
                    continue
                seen.add(reflection.reflection_id)
                reflections.append(
                    {
                        "reflection_id": reflection.reflection_id,
                        "run_id": reflection.run_id,
                        "summary": reflection.summary,
                    },
                )
                if len(reflections) >= self.MAX_REFLECTION_ITEMS:
                    return reflections
        return reflections

    def _dedupe(self, values) -> list:
        seen = set()
        ordered = []
        for value in values:
            if value in seen:
                continue
            seen.add(value)
            ordered.append(value)
        return ordered
