# =========================================================
# FILE: core/services/memory_pipeline.py
# JARVIS v3.5 - MEMORY RETRIEVAL PIPELINE
# =========================================================
#
# CONTRACT:
# - Compose memory retrieval and deterministic condensation only
# - No embeddings, semantic search, LLM calls, memory writes, or runtime integration
# =========================================================

from datetime import datetime, timezone

from core.contracts.memory import MemoryBundle, MemoryQuery
from core.services.memory_audit import MemoryAuditLog
from core.services.memory_cache import MemoryCache
from core.services.memory import MemoryService
from core.services.memory_condense import MemoryCondenseService
from core.services.memory_query import MemoryQueryService


class MemoryRetrievalPipeline:
    def __init__(
        self,
        memory_service: MemoryService,
        query_service: MemoryQueryService,
        condense_service: MemoryCondenseService,
        audit_log: MemoryAuditLog | None = None,
        cache: MemoryCache | None = None,
    ):
        if not isinstance(memory_service, MemoryService):
            raise ValueError("memory_service_must_be_memory_service")
        if not isinstance(query_service, MemoryQueryService):
            raise ValueError("query_service_must_be_memory_query_service")
        if not isinstance(condense_service, MemoryCondenseService):
            raise ValueError("condense_service_must_be_memory_condense_service")
        if audit_log is not None and not isinstance(audit_log, MemoryAuditLog):
            raise ValueError("audit_log_must_be_memory_audit_log")
        if cache is not None and not isinstance(cache, MemoryCache):
            raise ValueError("cache_must_be_memory_cache")

        self.memory_service = memory_service
        self.query_service = query_service
        self.condense_service = condense_service
        self.audit_log = audit_log
        self.cache = cache

    def retrieve(self, query: MemoryQuery) -> MemoryBundle:
        if not isinstance(query, MemoryQuery):
            raise ValueError("query_must_be_memory_query")
        bundle = self._retrieve(query)
        self._record_audit(query, bundle)
        return bundle

    def retrieve_with_report(self, query: MemoryQuery) -> dict:
        if not isinstance(query, MemoryQuery):
            raise ValueError("query_must_be_memory_query")
        bundle = self._retrieve(query)
        report = self.condense_service.condense(bundle)
        self._record_audit(query, bundle)
        return {
            "bundle": bundle,
            "report": report,
        }

    def _retrieve(self, query):
        if self.cache is None:
            return self.query_service.retrieve(query)

        key = self._cache_key(query)
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        bundle = self.query_service.retrieve(query)
        self.cache.put(key, bundle)
        return bundle

    def _cache_key(self, query):
        return (
            query.query_text,
            tuple(query.memory_kinds),
            tuple(query.scopes),
            query.limit,
        )

    def _record_audit(self, query, bundle):
        if self.audit_log is None:
            return

        self.audit_log.append(
            {
                "query": {
                    "query_text": query.query_text,
                    "memory_kinds": list(query.memory_kinds),
                    "scopes": list(query.scopes),
                    "limit": query.limit,
                },
                "result_count": len(bundle.items),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
