# =========================================================
# FILE: core/services/embedding_recall_service.py
# JARVIS v3.5 - EMBEDDING-AUGMENTED RECALL (Phase 15)
# =========================================================
#
# CONTRACT:
# - Optional embedding rerank over existing lexical ArtifactRecallService results.
# - Preserves lexical recall when embeddings disabled or unavailable.
# - No network calls, vector DB, or changes to frozen runtime modules.
# =========================================================

from core.contracts.memory import MemoryQuery
from core.services.artifact_recall_service import ArtifactRecallService
from core.services.embedding_adapter import EmbeddingAdapter
from core.services.memory import MemoryService
from core.services.model_router import ModelRouter


class EmbeddingRecallService:
    SERVICE_NAME = "embedding_recall_service"
    DEFAULT_LIMIT = 100
    MIN_SIMILARITY = 0.5

    def __init__(
        self,
        memory_service: MemoryService,
        *,
        lexical_service: ArtifactRecallService | None = None,
        embedding_adapter: EmbeddingAdapter | None = None,
        model_router: ModelRouter | None = None,
    ):
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        if lexical_service is not None and not isinstance(
            lexical_service,
            ArtifactRecallService,
        ):
            raise ValueError("lexical_service_must_be_artifact_recall_service")

        self.memory_service = memory_service
        self.lexical_service = lexical_service or ArtifactRecallService(memory_service)
        self.model_router = model_router or ModelRouter(embedding_adapter)

    def recall(self, goal_input, *, embedding_enabled: bool = False) -> dict:
        lexical = self.lexical_service.recall(goal_input)
        route = self.model_router.route_recall(embedding_enabled=embedding_enabled)

        if route["route"] == ModelRouter.ROUTE_LEXICAL:
            return {
                **lexical,
                "recall_route": route,
                "embedding_scores": [],
            }

        goal_key = lexical["goal_key"]
        query = self.model_router.embed_text(goal_key, embedding_enabled=True)
        reranked = self._rerank_episodes(goal_key, lexical, query["vector"])

        recall_bundle = self._recall_bundle(
            goal_key,
            reranked["episodes"],
        )

        return {
            **lexical,
            "service": self.SERVICE_NAME,
            "count": len(reranked["episodes"]),
            "matched_artifacts": reranked["matched_artifacts"],
            "matched_runs": reranked["matched_runs"],
            "episodes": reranked["episodes"],
            "recall_bundle": recall_bundle,
            "recall_route": route,
            "embedding_scores": reranked["embedding_scores"],
        }

    def _rerank_episodes(self, goal_key: str, lexical: dict, query_vector: list[float]):
        query = MemoryQuery(
            query_text=goal_key,
            memory_kinds=["episodic"],
            scopes=["run"],
            limit=self.DEFAULT_LIMIT,
        )
        bundle = self.memory_service.search(query)
        candidates = [
            item
            for item in bundle.items
            if item.episode_outcome == ArtifactRecallService.SUCCESS_OUTCOME
        ]

        scored = []
        embedding_scores = []
        for item in candidates:
            text = " ".join(
                [
                    item.content_text or "",
                    item.summary_text or "",
                    item.episode_summary or "",
                ],
            ).strip()
            vector = self.model_router.embedding_adapter.embed(text)
            score = EmbeddingAdapter.cosine_similarity(query_vector, vector)
            embedding_scores.append(
                {
                    "memory_id": item.memory_id,
                    "score": round(score, 6),
                },
            )
            if score < self.MIN_SIMILARITY and not self._lexical_episode_match(
                item,
                goal_key,
                lexical,
            ):
                continue
            scored.append((score, item))

        scored.sort(
            key=lambda pair: (
                -pair[0],
                self._reverse_text(getattr(pair[1], "created_at", "")),
                getattr(pair[1], "memory_id", ""),
            ),
        )

        episodes = []
        artifact_ids = []
        run_ids = []
        for rank, (score, item) in enumerate(
            scored[: ArtifactRecallService.MAX_BUNDLE_ITEMS],
            start=1,
        ):
            provenance = self._provenance(item)
            episodes.append(
                {
                    "memory_id": item.memory_id,
                    "run_id": item.run_id,
                    "artifact_id": item.artifact_id,
                    "verification_id": item.verification_id,
                    "episode_title": item.episode_title,
                    "episode_summary": item.episode_summary,
                    "episode_outcome": item.episode_outcome,
                    "provenance": provenance,
                    "rank": rank,
                    "embedding_score": round(score, 6),
                },
            )
            if item.run_id is not None:
                run_ids.append(item.run_id)
            if item.artifact_id is not None:
                artifact_ids.append(item.artifact_id)

        return {
            "episodes": episodes,
            "matched_artifacts": self._dedupe(artifact_ids),
            "matched_runs": self._dedupe(run_ids),
            "embedding_scores": embedding_scores,
        }

    def _lexical_episode_match(self, item, goal_key: str, lexical: dict) -> bool:
        for episode in lexical.get("episodes") or []:
            if episode.get("memory_id") == item.memory_id:
                return True
        content = (item.content_text or "").strip().lower()
        return content == goal_key.strip().lower()

    def _recall_bundle(self, goal_key: str, episodes: list) -> dict:
        bundle_items = []
        for episode in episodes:
            bundle_items.append(
                {
                    "memory_kind": "episodic",
                    "memory_id": episode["memory_id"],
                    "summary": episode.get("episode_summary"),
                    "provenance": episode.get("provenance") or {},
                    "run_id": episode.get("run_id"),
                    "artifact_id": episode.get("artifact_id"),
                    "rank": episode.get("rank"),
                    "embedding_score": episode.get("embedding_score"),
                },
            )

        memory_ids = []
        run_ids = []
        artifact_ids = []
        sources = []
        for item in bundle_items:
            provenance = item.get("provenance") or {}
            memory_id = provenance.get("memory_id")
            if memory_id:
                memory_ids.append(memory_id)
            run_id = provenance.get("run_id")
            if run_id:
                run_ids.append(run_id)
            artifact_id = provenance.get("artifact_id")
            if artifact_id:
                artifact_ids.append(artifact_id)
            source = provenance.get("source")
            if source:
                sources.append(source)

        return {
            "goal_key": goal_key,
            "memory_kind": "episodic",
            "count": len(bundle_items),
            "items": bundle_items,
            "provenance_summary": {
                "memory_ids": self._dedupe(memory_ids),
                "run_ids": self._dedupe(run_ids),
                "artifact_ids": self._dedupe(artifact_ids),
                "sources": self._dedupe(sources),
            },
        }

    def _provenance(self, item) -> dict:
        return {
            "memory_id": item.memory_id,
            "run_id": item.run_id,
            "task_id": item.task_id,
            "action_id": item.action_id,
            "artifact_id": item.artifact_id,
            "verification_id": item.verification_id,
            "source": item.source,
            "confidence": item.confidence,
        }

    def _reverse_text(self, value: str) -> tuple:
        if not isinstance(value, str):
            value = ""
        return tuple(-ord(character) for character in value)

    def _dedupe(self, values) -> list:
        seen = set()
        ordered = []
        for value in values:
            if value in seen:
                continue
            seen.add(value)
            ordered.append(value)
        return ordered
