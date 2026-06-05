# =========================================================
# FILE: core/services/semantic_recall.py
# JARVIS v3.5 - SEMANTIC RECALL FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic semantic memory recall over memory retrieval boundary only
# - No embeddings, vector search, LLM calls, extraction, inference, or runtime integration
# =========================================================

from core.contracts.memory import MemoryBundle, MemoryQuery
from core.services.memory_pipeline import MemoryRetrievalPipeline


class SemanticRecallService:
    def __init__(self, pipeline: MemoryRetrievalPipeline):
        if not isinstance(pipeline, MemoryRetrievalPipeline):
            raise ValueError("pipeline_must_be_memory_retrieval_pipeline")
        self.pipeline = pipeline

    def recall_facts(self, domain: str | None = None) -> dict:
        if domain is not None and (not isinstance(domain, str) or not domain.strip()):
            raise ValueError("invalid_domain")

        normalized_domain = domain.strip() if domain is not None else None
        items = [
            item
            for item in self.pipeline.memory_service.list_by_kind("semantic")
            if self._matches_domain(item, normalized_domain)
        ]
        bundle = MemoryBundle(
            query=MemoryQuery(
                query_text="fact",
                memory_kinds=["semantic"],
                scopes=[],
                limit=1000,
            ),
            items=items,
            total_found=len(items),
        )
        facts = [self._fact_from_item(item) for item in bundle.items]

        return {
            "facts": facts,
            "count": len(facts),
            "domain": normalized_domain,
            "memory_ids": [fact["memory_id"] for fact in facts],
            "provenance_summary": dict(bundle.provenance_summary),
        }

    def _matches_domain(self, item, domain):
        if domain is None:
            return True

        return self._domain_for_item(item) == domain

    def _domain_for_item(self, item):
        value = getattr(item, "domain", None)
        if value is not None:
            return value

        metadata = getattr(item, "metadata", None)
        if isinstance(metadata, dict):
            return metadata.get("domain")

        return None

    def _fact_from_item(self, item):
        return {
            "memory_id": item.memory_id,
            "title": item.title,
            "content_text": item.content_text,
            "summary_text": item.summary_text,
            "confidence": item.confidence,
            "domain": self._domain_for_item(item),
        }
