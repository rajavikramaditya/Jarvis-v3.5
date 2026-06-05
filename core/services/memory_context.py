# =========================================================
# FILE: core/services/memory_context.py
# JARVIS v3.5 - MEMORY CONTEXT BOUNDARY
# =========================================================
#
# CONTRACT:
# - Runtime-safe projection of retrieved memories into structured context only
# - No memory writes, semantic search, extraction, reasoning, or runtime integration
# =========================================================

from core.contracts.memory import MemoryQuery
from core.services.memory_pipeline import MemoryRetrievalPipeline


class MemoryContextService:
    def __init__(self, pipeline: MemoryRetrievalPipeline):
        if not isinstance(pipeline, MemoryRetrievalPipeline):
            raise ValueError("pipeline_must_be_memory_retrieval_pipeline")
        self.pipeline = pipeline

    def build_context(self, query: MemoryQuery) -> dict:
        if not isinstance(query, MemoryQuery):
            raise ValueError("query_must_be_memory_query")

        bundle = self.pipeline.retrieve(query)
        memory_ids = [item.memory_id for item in bundle.items]

        return {
            "memory_ids": memory_ids,
            "memory_count": len(memory_ids),
            "provenance_summary": dict(bundle.provenance_summary),
            "has_memories": bool(memory_ids),
        }
