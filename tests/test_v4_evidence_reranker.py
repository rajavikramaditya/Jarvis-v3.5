import unittest
from pathlib import Path

from core.contracts.v4.evidence import (
    EVIDENCE_RERANK_FORMULA_VERSION,
    EVIDENCE_RERANK_SCHEMA_VERSION,
    EVIDENCE_SCHEMA_VERSION,
    EvidenceChunk,
    EvidenceMatch,
    EVIDENCE_SEARCH_SCHEMA_VERSION,
)
from core.services.v4.evidence_index import LocalEvidenceIndex, default_evidence_index
from core.services.v4.evidence_reranker import (
    GraphRelevanceHint,
    SCORING_FACTORS,
    rerank_evidence,
)
from core.services.v4.response_composer import render_evidence_bundle_summary


def _chunk(
    *,
    chunk_id: str,
    source_type: str = "project_status",
    source_priority: int = 1,
    freshness: str = "current",
    summary: str = "summary",
    body: str | None = None,
    provenance: dict | None = None,
) -> EvidenceChunk:
    return EvidenceChunk(
        schema_version=EVIDENCE_SCHEMA_VERSION,
        record_version=1,
        chunk_id=chunk_id,
        source_path="PROJECT_STATUS.md" if source_type == "project_status" else "docs/historical.md",
        source_id=chunk_id,
        source_type=source_type,
        source_priority=source_priority,
        permission_level="owner",
        current_or_historical=freshness,
        content_summary=summary,
        content_text=body or summary,
        provenance=provenance or {"indexed_by": "test"},
    )


def _match(chunk_id: str, score: float, *, freshness: str = "current", priority: int = 1) -> EvidenceMatch:
    return EvidenceMatch(
        schema_version=EVIDENCE_SEARCH_SCHEMA_VERSION,
        chunk_id=chunk_id,
        score=score,
        match_reason="test_match",
        source_priority=priority,
        current_or_historical=freshness,
        provenance={"test": True},
    )


class EvidenceRerankerTests(unittest.TestCase):
    def test_current_project_status_outranks_stale_historical(self):
        current = _chunk(
            chunk_id="current_status",
            summary="Next allowed checkpoint: L10 Evidence Reranking",
            body="Current checkpoint L9 complete. Next allowed checkpoint: L10.",
        )
        historical = _chunk(
            chunk_id="historical_doc",
            source_type="historical_doc",
            source_priority=9,
            freshness="historical",
            summary="Frozen historical summary next allowed checkpoint L8 only",
            body="Historical frozen summary next allowed checkpoint L8 only",
        )
        chunks = {current.chunk_id: current, historical.chunk_id: historical}
        result = rerank_evidence(
            "next allowed checkpoint",
            chunks=chunks,
            keyword_matches=(
                _match("historical_doc", 0.92, freshness="historical", priority=9),
                _match("current_status", 0.55, priority=1),
            ),
            vector_candidates=(("historical_doc", 0.98),),
        )
        self.assertEqual(result.selected_chunk_ids[0], "current_status")
        self.assertIn("exact_current_status_bonus", result.ranked_items[0].factor_scores)

    def test_exact_current_status_beats_vector_only_similarity(self):
        current = _chunk(
            chunk_id="status_exact",
            summary="v5.0.0 tag status BLOCKED not created",
            body="Tag v5.0.0 BLOCKED. Owner acceptance pending.",
        )
        semantic = _chunk(
            chunk_id="semantic_lookalike",
            source_type="master_blueprint",
            source_priority=4,
            summary="v5 tag certification historical blueprint reference v5.0.0 tag",
            body="Historical blueprint mentions v5.0.0 tag certification patterns.",
        )
        chunks = {current.chunk_id: current, semantic.chunk_id: semantic}
        result = rerank_evidence(
            "v5.0.0 tag status",
            chunks=chunks,
            keyword_matches=(_match("status_exact", 0.4),),
            vector_candidates=(("semantic_lookalike", 0.96),),
        )
        self.assertEqual(result.selected_chunk_ids[0], "status_exact")

    def test_source_priority_contributes(self):
        high = _chunk(chunk_id="high", source_priority=1, summary="checkpoint status evidence")
        low = _chunk(
            chunk_id="low",
            source_type="master_blueprint",
            source_priority=4,
            summary="checkpoint status evidence blueprint",
        )
        chunks = {high.chunk_id: high, low.chunk_id: low}
        result = rerank_evidence(
            "checkpoint status evidence",
            chunks=chunks,
            keyword_matches=(
                _match("high", 0.7, priority=1),
                _match("low", 0.7, priority=4),
            ),
        )
        self.assertEqual(result.selected_chunk_ids[0], "high")
        top = result.ranked_items[0]
        self.assertIn("source_priority", top.factor_scores)

    def test_recency_contributes(self):
        current = _chunk(chunk_id="cur", freshness="current", summary="status now")
        historical = _chunk(
            chunk_id="hist",
            freshness="historical",
            source_priority=8,
            summary="status now historical",
        )
        chunks = {current.chunk_id: current, historical.chunk_id: historical}
        result = rerank_evidence(
            "status now",
            chunks=chunks,
            keyword_matches=(
                _match("cur", 0.6),
                _match("hist", 0.6, freshness="historical", priority=8),
            ),
        )
        self.assertEqual(result.selected_chunk_ids[0], "cur")
        hist_item = next(item for item in result.ranked_items if item.chunk_id == "hist")
        self.assertIn("stale_penalty", hist_item.factor_scores)

    def test_verification_status_contributes(self):
        verified = _chunk(
            chunk_id="verified",
            summary="verified checkpoint",
            provenance={"verified": True},
        )
        unverified = _chunk(chunk_id="unverified", summary="verified checkpoint copy")
        chunks = {verified.chunk_id: verified, unverified.chunk_id: unverified}
        result = rerank_evidence(
            "verified checkpoint",
            chunks=chunks,
            keyword_matches=(
                _match("verified", 0.65),
                _match("unverified", 0.65),
            ),
        )
        top = result.ranked_items[0]
        self.assertIn("verification_status", top.factor_scores)

    def test_owner_confirmed_status_contributes(self):
        confirmed = _chunk(
            chunk_id="confirmed",
            summary="owner confirmed checkpoint",
            provenance={"owner_confirmed": True},
        )
        plain = _chunk(chunk_id="plain", summary="owner confirmed checkpoint plain")
        chunks = {confirmed.chunk_id: confirmed, plain.chunk_id: plain}
        result = rerank_evidence(
            "owner confirmed checkpoint",
            chunks=chunks,
            keyword_matches=(
                _match("confirmed", 0.65),
                _match("plain", 0.65),
            ),
        )
        top = result.ranked_items[0]
        self.assertIn("owner_confirmed_status", top.factor_scores)

    def test_conflict_penalty_or_flag_for_stale_vs_current(self):
        current = _chunk(
            chunk_id="cur",
            summary="next allowed checkpoint L10",
            body="next allowed checkpoint L10",
        )
        historical = _chunk(
            chunk_id="hist",
            freshness="historical",
            source_priority=9,
            summary="next allowed checkpoint L8 historical",
            body="next allowed checkpoint L8 historical frozen",
        )
        chunks = {current.chunk_id: current, historical.chunk_id: historical}
        result = rerank_evidence(
            "next allowed checkpoint",
            chunks=chunks,
            keyword_matches=(
                _match("cur", 0.7),
                _match("hist", 0.75, freshness="historical", priority=9),
            ),
        )
        self.assertTrue(result.conflicts or result.limitations)
        self.assertEqual(result.selected_chunk_ids[0], "cur")

    def test_graph_dependency_bonus_is_signal_only(self):
        chunk = _chunk(chunk_id="graph_linked", summary="graph memory checkpoint")
        chunks = {chunk.chunk_id: chunk}
        result = rerank_evidence(
            "graph memory checkpoint dependency",
            chunks=chunks,
            keyword_matches=(_match("graph_linked", 0.6),),
            graph_hints=(
                GraphRelevanceHint(
                    chunk_id="graph_linked",
                    bonus=0.9,
                    reason="graph_evidence_source:PROJECT_STATUS.md",
                ),
            ),
        )
        top = result.ranked_items[0]
        self.assertIn("graph_dependency_bonus", top.factor_scores)
        self.assertTrue(any("signal only" in reason for reason in top.ranking_reasons))
        self.assertTrue(
            any("graph" in lim.lower() and "not truth" in lim.lower() for lim in result.limitations)
        )

    def test_tie_breaks_are_deterministic(self):
        a = _chunk(chunk_id="aaa", summary="alpha checkpoint tie")
        b = _chunk(chunk_id="bbb", summary="beta checkpoint tie")
        chunks = {a.chunk_id: a, b.chunk_id: b}
        first = rerank_evidence(
            "checkpoint tie",
            chunks=chunks,
            keyword_matches=(
                _match("aaa", 0.6, priority=1),
                _match("bbb", 0.6, priority=1),
            ),
        )
        second = rerank_evidence(
            "checkpoint tie",
            chunks=chunks,
            keyword_matches=(
                _match("aaa", 0.6, priority=1),
                _match("bbb", 0.6, priority=1),
            ),
        )
        self.assertEqual(first.selected_chunk_ids, second.selected_chunk_ids)

    def test_ranking_reasons_visible(self):
        chunk = _chunk(chunk_id="one", summary="ranking reason visibility")
        result = rerank_evidence(
            "ranking reason visibility",
            chunks={chunk.chunk_id: chunk},
            keyword_matches=(_match("one", 0.8),),
        )
        self.assertTrue(result.ranking_reasons)
        self.assertTrue(result.ranked_items[0].ranking_reasons)

    def test_schema_version_and_provenance_preserved(self):
        chunk = _chunk(chunk_id="prov", summary="schema provenance check")
        result = rerank_evidence(
            "schema provenance check",
            chunks={chunk.chunk_id: chunk},
            keyword_matches=(_match("prov", 0.7),),
        )
        self.assertEqual(result.schema_version, EVIDENCE_RERANK_SCHEMA_VERSION)
        self.assertEqual(result.formula_version, EVIDENCE_RERANK_FORMULA_VERSION)
        self.assertIn("source", result.provenance)
        self.assertEqual(result.ranked_items[0].schema_version, EVIDENCE_RERANK_SCHEMA_VERSION)

    def test_insufficient_evidence_keeps_limitations(self):
        result = rerank_evidence("xyzzy_no_match", chunks={}, keyword_matches=())
        self.assertFalse(result.selected_chunk_ids)
        self.assertTrue(result.limitations)

    def test_scoring_factors_cover_required_set(self):
        for factor in (
            "source_priority",
            "relevance",
            "recency",
            "verification_status",
            "owner_confirmed_status",
            "conflict_penalty",
            "stale_penalty",
            "exact_current_status_bonus",
            "graph_dependency_bonus",
        ):
            self.assertIn(factor, SCORING_FACTORS)

    def test_no_provider_or_network_required(self):
        index = default_evidence_index(repo_root=Path(__file__).resolve().parents[1])
        bundle = index.build_bundle("next allowed checkpoint")
        self.assertIn("rerank", bundle.provenance)
        rendered = render_evidence_bundle_summary(bundle)
        self.assertIn("Evidence ranking", rendered)
        self.assertIn("no provider/model reranker", rendered.lower())


class EvidenceIndexRerankIntegrationTests(unittest.TestCase):
    def test_index_bundle_includes_rerank_provenance(self):
        index = LocalEvidenceIndex(repo_root=Path(__file__).resolve().parents[1])
        bundle = index.build_bundle("owner acceptance checkpoint")
        self.assertIn("rerank", bundle.provenance)
        rerank = bundle.provenance["rerank"]
        self.assertEqual(rerank["formula_version"], EVIDENCE_RERANK_FORMULA_VERSION)
        self.assertTrue(rerank.get("ranking_reasons"))


if __name__ == "__main__":
    unittest.main()
