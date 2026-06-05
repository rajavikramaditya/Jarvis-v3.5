# =========================================================
# FILE: core/services/memory_pipeline.py
# JARVIS v3.5 - MEMORY RETRIEVAL PIPELINE
# =========================================================
#
# CONTRACT:
# - Compose memory retrieval and deterministic condensation only
# - No embeddings, semantic search, LLM calls, memory writes, or runtime integration
# =========================================================

from core.contracts.memory import MemoryBundle, MemoryQuery
from core.services.memory import MemoryService
from core.services.memory_condense import MemoryCondenseService
from core.services.memory_query import MemoryQueryService


class MemoryRetrievalPipeline:
    def __init__(
        self,
        memory_service: MemoryService,
        query_service: MemoryQueryService,
        condense_service: MemoryCondenseService,
    ):
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        if not isinstance(query_service, MemoryQueryService):
            raise ValueError("query_service_must_be_memory_query_service")
        if not isinstance(condense_service, MemoryCondenseService):
            raise ValueError("condense_service_must_be_memory_condense_service")

        self.memory_service = memory_service
        self.query_service = query_service
        self.condense_service = condense_service

    def retrieve(self, query: MemoryQuery) -> MemoryBundle:
        if not isinstance(query, MemoryQuery):
            raise ValueError("query_must_be_memory_query")
        return self.query_service.retrieve(query)

    def retrieve_with_report(self, query: MemoryQuery) -> dict:
        bundle = self.retrieve(query)
        report = self.condense_service.condense(bundle)
        return {
            "bundle": bundle,
            "report": report,
        }
