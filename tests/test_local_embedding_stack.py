# =========================================================
# FILE: tests/test_local_embedding_stack.py
# JARVIS v3.5 - LOCAL EMBEDDING + MODEL ROUTING (Phase 15)
# =========================================================

import tempfile
import unittest

from core.contracts.memory import MemoryItem
from core.services.artifact_recall_service import ArtifactRecallService
from core.services.embedding_adapter import (
    DeterministicFallbackEmbeddingAdapter,
    EmbeddingAdapter,
    LocalEmbeddingAdapter,
)
from core.services.embedding_recall_service import EmbeddingRecallService
from core.services.memory import MemoryService
from core.services.model_router import ModelRouter
from core.services.recall_planning_context import RecallPlanningContext
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore


GOAL = {"goal": "read_file", "path": "sample.txt"}


class _FixedAdapter(EmbeddingAdapter):
    backend = "fixed_test"

    def __init__(self, vector):
        self.vector = vector

    def embed(self, text: str) -> list[float]:
        return list(self.vector)

    def backend_name(self) -> str:
        return self.backend


class DeterministicFallbackEmbeddingAdapterTests(unittest.TestCase):
    def test_embed_is_deterministic_and_normalized(self):
        adapter = DeterministicFallbackEmbeddingAdapter(dimensions=16)
        first = adapter.embed("read_file sample.txt")
        second = adapter.embed("read_file sample.txt")

        self.assertEqual(first, second)
        self.assertEqual(len(first), 16)
        self.assertEqual(adapter.backend_name(), "deterministic_fallback")

    def test_identical_texts_have_unit_similarity(self):
        adapter = DeterministicFallbackEmbeddingAdapter()
        query = adapter.embed("read_file sample.txt")
        same = adapter.embed("read_file sample.txt")
        different = adapter.embed("delete_everything elsewhere")

        self.assertAlmostEqual(
            EmbeddingAdapter.cosine_similarity(query, same),
            1.0,
            places=6,
        )
        self.assertLess(
            EmbeddingAdapter.cosine_similarity(query, different),
            1.0,
        )


class ModelRouterTests(unittest.TestCase):
    def test_default_route_is_lexical(self):
        router = ModelRouter()
        route = router.route_recall(embedding_enabled=False)

        self.assertEqual(route["route"], ModelRouter.ROUTE_LEXICAL)
        self.assertEqual(route["backend"], "none")

    def test_fallback_route_uses_deterministic_adapter(self):
        router = ModelRouter(DeterministicFallbackEmbeddingAdapter())
        route = router.route_recall(embedding_enabled=True)

        self.assertEqual(route["route"], ModelRouter.ROUTE_FALLBACK)
        self.assertEqual(route["backend"], "deterministic_fallback")

        embedded = router.embed_text("read_file sample.txt", embedding_enabled=True)
        self.assertEqual(embedded["route"], ModelRouter.ROUTE_FALLBACK)
        self.assertGreater(embedded["dimensions"], 0)

    def test_adapter_route_when_provider_wired(self):
        adapter = LocalEmbeddingAdapter(provider=_FixedAdapter([1.0, 0.0, 0.0]))
        router = ModelRouter(adapter)
        route = router.route_recall(embedding_enabled=True)

        self.assertEqual(route["route"], ModelRouter.ROUTE_EMBEDDING)
        self.assertEqual(route["backend"], "provider")


class EmbeddingRecallServiceTests(unittest.TestCase):
    def _episode(self, *, memory_id, run_id, artifact_id, content, status="active"):
        return MemoryItem(
            memory_id=memory_id,
            memory_kind="episodic",
            scope="run",
            title=f"episode:{run_id}",
            content_text=content,
            summary_text=content,
            confidence=1.0,
            run_id=run_id,
            artifact_id=artifact_id,
            verification_id=f"verification-{run_id}",
            source="runtime_memory_ingest",
            status=status,
            episode_outcome="success",
            episode_title=content,
            episode_summary=content,
        )

    def test_lexical_recall_unchanged_when_embeddings_disabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory = MemoryService(f"{tmp}/memory.json")
            memory.save(
                self._episode(
                    memory_id="episodic-run-a",
                    run_id="run-a",
                    artifact_id="artifact-a",
                    content="read_file sample.txt",
                ),
            )
            service = EmbeddingRecallService(memory)

            recall = service.recall(GOAL, embedding_enabled=False)

            self.assertEqual(recall["count"], 1)
            self.assertEqual(recall["recall_route"]["route"], ModelRouter.ROUTE_LEXICAL)
            self.assertEqual(recall["service"], ArtifactRecallService.SERVICE_NAME)

    def test_fallback_route_reranks_with_embedding_scores(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory = MemoryService(f"{tmp}/memory.json")
            memory.save(
                self._episode(
                    memory_id="episodic-run-a",
                    run_id="run-a",
                    artifact_id="artifact-a",
                    content="read_file sample.txt",
                ),
            )
            service = EmbeddingRecallService(
                memory,
                model_router=ModelRouter(DeterministicFallbackEmbeddingAdapter()),
            )

            recall = service.recall(GOAL, embedding_enabled=True)

            self.assertEqual(recall["recall_route"]["route"], ModelRouter.ROUTE_FALLBACK)
            self.assertEqual(recall["count"], 1)
            self.assertGreater(len(recall["embedding_scores"]), 0)
            self.assertIn("embedding_score", recall["episodes"][0])


class RecallPlanningContextEmbeddingTests(unittest.TestCase):
    def test_build_defaults_to_lexical_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory = MemoryService(f"{tmp}/memory.json")
            runtime = AgentRuntime(RuntimeStore(f"{tmp}/store.json"))
            context = RecallPlanningContext(memory, runtime)

            built = context.build(GOAL)

            self.assertIsNone(built.get("recall_route"))

    def test_build_can_use_embedding_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory = MemoryService(f"{tmp}/memory.json")
            runtime = AgentRuntime(RuntimeStore(f"{tmp}/store.json"))
            memory.save(
                MemoryItem(
                    memory_id="episodic-run-a",
                    memory_kind="episodic",
                    scope="run",
                    title="episode:run-a",
                    content_text="read_file sample.txt",
                    summary_text="read_file sample.txt",
                    confidence=1.0,
                    run_id="run-a",
                    artifact_id="artifact-a",
                    verification_id="verification-run-a",
                    source="runtime_memory_ingest",
                    status="active",
                    episode_outcome="success",
                    episode_title="read_file sample.txt",
                    episode_summary="read_file sample.txt",
                ),
            )
            context = RecallPlanningContext(memory, runtime)

            built = context.build(GOAL, embedding_enabled=True)

            self.assertEqual(
                built["recall_route"]["route"],
                ModelRouter.ROUTE_FALLBACK,
            )
            self.assertEqual(built["recall_count"], 1)


if __name__ == "__main__":
    unittest.main()
