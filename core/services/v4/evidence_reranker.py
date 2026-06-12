# =========================================================
# FILE: core/services/v4/evidence_reranker.py
# JARVIS v4 - DETERMINISTIC EVIDENCE RERANKER (Learning Brain L10)
# =========================================================
#
# CONTRACT:
# - Deterministic explainable scoring only; no provider/model reranking
# - PROJECT_STATUS current evidence outranks stale historical docs
# - Graph signals are relevance hints only, not truth authority
# =========================================================

from __future__ import annotations

import re
from dataclasses import dataclass

from core.contracts.v4.evidence import (
    EVIDENCE_RERANK_FORMULA_VERSION,
    EVIDENCE_RERANK_SCHEMA_VERSION,
    EvidenceChunk,
    EvidenceMatch,
    EvidenceRankedItem,
    EvidenceRerankResult,
)

SERVICE_NAME = "v4_evidence_reranker"

SCORING_FACTORS = (
    "source_priority",
    "relevance",
    "recency",
    "verification_status",
    "owner_confirmed_status",
    "exact_current_status_bonus",
    "graph_dependency_bonus",
    "conflict_penalty",
    "stale_penalty",
)

FACTOR_WEIGHTS: dict[str, float] = {
    "source_priority": 0.25,
    "relevance": 0.20,
    "recency": 0.10,
    "verification_status": 0.10,
    "owner_confirmed_status": 0.08,
    "exact_current_status_bonus": 0.15,
    "graph_dependency_bonus": 0.07,
    "conflict_penalty": 0.15,
    "stale_penalty": 0.12,
}

CURRENT_STATUS_MARKERS = (
    "next allowed checkpoint",
    "current checkpoint",
    "latest verified checkpoint",
    "checkpoint id",
    "owner acceptance",
    "v5.0.0",
    "tag",
)

CONFLICT_CLAIM_MARKERS = CURRENT_STATUS_MARKERS


@dataclass(frozen=True)
class GraphRelevanceHint:
    chunk_id: str
    bonus: float
    reason: str


def rerank_evidence(
    query: str,
    *,
    chunks: dict[str, EvidenceChunk],
    keyword_matches: tuple[EvidenceMatch, ...] = (),
    vector_candidates: tuple[tuple[str, float], ...] = (),
    graph_hints: tuple[GraphRelevanceHint, ...] = (),
    max_selected: int = 5,
) -> EvidenceRerankResult:
    normalized_query = _normalize_query(query)
    keyword_scores = {match.chunk_id: match.score for match in keyword_matches}
    vector_scores = {chunk_id: score for chunk_id, score in vector_candidates}
    graph_map = {hint.chunk_id: hint for hint in graph_hints}

    candidate_ids = set(keyword_scores) | set(vector_scores) | set(graph_map)
    if not candidate_ids:
        candidate_ids = set(chunks.keys())

    ranked_items: list[EvidenceRankedItem] = []
    for chunk_id in candidate_ids:
        chunk = chunks.get(chunk_id)
        if chunk is None:
            continue
        factors, reasons = _score_chunk(
            chunk,
            normalized_query,
            keyword_score=keyword_scores.get(chunk_id, 0.0),
            vector_score=vector_scores.get(chunk_id, 0.0),
            graph_hint=graph_map.get(chunk_id),
        )
        total = sum(factors.values())
        total = max(0.0, min(1.0, total))
        ranked_items.append(
            EvidenceRankedItem(
                schema_version=EVIDENCE_RERANK_SCHEMA_VERSION,
                chunk_id=chunk_id,
                total_score=round(total, 6),
                ranking_reasons=tuple(reasons),
                factor_scores={key: round(value, 6) for key, value in factors.items()},
                provenance={
                    "ranked_by": SERVICE_NAME,
                    "formula_version": EVIDENCE_RERANK_FORMULA_VERSION,
                    "source_path": chunk.source_path,
                    "source_type": chunk.source_type,
                },
            )
        )

    ranked_items.sort(
        key=lambda item: (
            -item.total_score,
            chunks[item.chunk_id].source_priority,
            item.chunk_id,
        )
    )

    selected = tuple(item.chunk_id for item in ranked_items[:max_selected])
    conflicts = _detect_ranking_conflicts(
        tuple(chunks[cid] for cid in selected if cid in chunks)
    )
    limitations = _build_limitations(ranked_items, chunks, conflicts, normalized_query)
    aggregate_reasons = _aggregate_ranking_reasons(ranked_items[:max_selected])

    return EvidenceRerankResult(
        schema_version=EVIDENCE_RERANK_SCHEMA_VERSION,
        formula_version=EVIDENCE_RERANK_FORMULA_VERSION,
        query=query,
        ranked_items=tuple(ranked_items),
        selected_chunk_ids=selected,
        ranking_reasons=aggregate_reasons,
        conflicts=tuple(conflicts),
        limitations=tuple(limitations),
        provenance={
            "source": SERVICE_NAME,
            "candidate_count": len(candidate_ids),
            "selected_count": len(selected),
            "scoring_factors": list(SCORING_FACTORS),
        },
    )


def _score_chunk(
    chunk: EvidenceChunk,
    query: str,
    *,
    keyword_score: float,
    vector_score: float,
    graph_hint: GraphRelevanceHint | None,
) -> tuple[dict[str, float], list[str]]:
    factors: dict[str, float] = {}
    reasons: list[str] = []

    priority_norm = max(0.0, (10 - chunk.source_priority) / 10.0)
    factors["source_priority"] = priority_norm * FACTOR_WEIGHTS["source_priority"]
    reasons.append(
        f"source_priority={chunk.source_priority} (+{factors['source_priority']:.3f})"
    )

    relevance = max(keyword_score, vector_score * 0.85)
    factors["relevance"] = relevance * FACTOR_WEIGHTS["relevance"]
    if keyword_score >= vector_score and keyword_score > 0:
        reasons.append(f"keyword_relevance={keyword_score:.3f} (+{factors['relevance']:.3f})")
    elif vector_score > 0:
        reasons.append(
            f"vector_relevance={vector_score:.3f} capped below keyword authority "
            f"(+{factors['relevance']:.3f})"
        )

    if chunk.current_or_historical == "current":
        factors["recency"] = 1.0 * FACTOR_WEIGHTS["recency"]
        reasons.append(f"recency=current (+{factors['recency']:.3f})")
    else:
        factors["recency"] = 0.25 * FACTOR_WEIGHTS["recency"]
        factors["stale_penalty"] = -FACTOR_WEIGHTS["stale_penalty"]
        reasons.append(f"stale_penalty=historical ({factors['stale_penalty']:.3f})")

    verified = bool(chunk.last_verified_at) or chunk.provenance.get("verified") is True
    if verified:
        factors["verification_status"] = FACTOR_WEIGHTS["verification_status"]
        reasons.append(f"verification_status=verified (+{factors['verification_status']:.3f})")

    if chunk.provenance.get("owner_confirmed") is True:
        factors["owner_confirmed_status"] = FACTOR_WEIGHTS["owner_confirmed_status"]
        reasons.append(
            f"owner_confirmed_status=true (+{factors['owner_confirmed_status']:.3f})"
        )

    if _exact_current_status_match(chunk, query):
        factors["exact_current_status_bonus"] = FACTOR_WEIGHTS["exact_current_status_bonus"]
        reasons.append(
            f"exact_current_status_bonus=matched (+{factors['exact_current_status_bonus']:.3f})"
        )
    elif (
        chunk.source_type == "project_status"
        and chunk.current_or_historical == "current"
        and vector_score > keyword_score
        and keyword_score < 0.5
    ):
        factors["exact_current_status_bonus"] = FACTOR_WEIGHTS["exact_current_status_bonus"] * 0.5
        reasons.append(
            "exact_current_status_bonus=project_status protected from vector-only lead "
            f"(+{factors['exact_current_status_bonus']:.3f})"
        )

    if graph_hint is not None and graph_hint.bonus > 0:
        bonus = min(graph_hint.bonus, 1.0) * FACTOR_WEIGHTS["graph_dependency_bonus"]
        factors["graph_dependency_bonus"] = bonus
        reasons.append(
            f"graph_dependency_bonus={graph_hint.reason} (+{bonus:.3f}; signal only)"
        )

    if chunk.current_or_historical == "historical" and _query_targets_current_status(query):
        factors["conflict_penalty"] = -FACTOR_WEIGHTS["conflict_penalty"]
        reasons.append(f"conflict_penalty=historical_vs_current_query ({factors['conflict_penalty']:.3f})")

    return factors, reasons


def _query_targets_current_status(query: str) -> bool:
    return any(marker in query for marker in CURRENT_STATUS_MARKERS)


def _exact_current_status_match(chunk: EvidenceChunk, query: str) -> bool:
    if chunk.source_type != "project_status" or chunk.current_or_historical != "current":
        return False
    haystack = " ".join(
        part
        for part in (chunk.content_summary, chunk.content_text or "")
        if part
    ).lower()
    if query and query in haystack:
        return True
    query_tokens = _token_set(query)
    if not query_tokens:
        return False
    overlap = len(query_tokens & _token_set(haystack))
    if overlap / len(query_tokens) >= 0.6:
        return True
    return any(marker in haystack for marker in CURRENT_STATUS_MARKERS if marker in query)


def _detect_ranking_conflicts(chunks: tuple[EvidenceChunk, ...]) -> list[str]:
    conflicts: list[str] = []
    current = [chunk for chunk in chunks if chunk.current_or_historical == "current"]
    historical = [chunk for chunk in chunks if chunk.current_or_historical == "historical"]

    for marker in CONFLICT_CLAIM_MARKERS:
        current_hits = [
            chunk.chunk_id
            for chunk in current
            if marker in (chunk.content_text or chunk.content_summary).lower()
        ]
        historical_hits = [
            chunk.chunk_id
            for chunk in historical
            if marker in (chunk.content_text or chunk.content_summary).lower()
        ]
        if current_hits and historical_hits:
            conflicts.append(
                f"Current PROJECT_STATUS evidence outranks stale historical doc on '{marker}' "
                f"(current={current_hits[0]}, historical={historical_hits[0]})"
            )

    status_chunks = [chunk for chunk in chunks if chunk.source_type == "project_status"]
    if status_chunks and historical:
        conflicts.append(
            "When PROJECT_STATUS and older docs disagree, current PROJECT_STATUS/repo evidence "
            "receives source_priority and exact_current_status_bonus; graph is signal only."
        )
    return conflicts


def _build_limitations(
    ranked_items: list[EvidenceRankedItem],
    chunks: dict[str, EvidenceChunk],
    conflicts: list[str],
    query: str,
) -> list[str]:
    limitations: list[str] = []
    if not ranked_items:
        limitations.append("No evidence candidates available for reranking.")
        limitations.append("Unsupported claims must not be answered without evidence.")
        return limitations

    top = ranked_items[0]
    top_chunk = chunks.get(top.chunk_id)
    if top_chunk and top_chunk.current_or_historical == "historical":
        limitations.append(
            "Top-ranked evidence is historical; current PROJECT_STATUS may outrank when indexed."
        )

    if any("vector_relevance" in reason for reason in top.ranking_reasons):
        limitations.append(
            "Vector/semantic similarity is secondary to source_priority and current status match."
        )

    if conflicts:
        limitations.append("Conflicting evidence penalized; PROJECT_STATUS current truth preferred.")

    if len(ranked_items) < 2:
        limitations.append("Evidence set is small; conclusions remain provisional.")
    elif not limitations:
        limitations.append("Evidence supports claims only; verify against repository state.")

    if not query.strip():
        limitations.append("Empty query; ranking used indexed defaults only.")

    limitations.append("Knowledge graph ranking bonus is explanation support only, not truth.")
    return limitations


def _aggregate_ranking_reasons(ranked_items: tuple[EvidenceRankedItem, ...]) -> tuple[str, ...]:
    lines: list[str] = []
    for index, item in enumerate(ranked_items, start=1):
        top_reason = item.ranking_reasons[0] if item.ranking_reasons else "ranked"
        lines.append(
            f"#{index} {item.chunk_id} score={item.total_score:.3f}: {top_reason}"
        )
    return tuple(lines)


def _normalize_query(text: str) -> str:
    return " ".join(text.strip().lower().split())


def _token_set(text: str) -> set[str]:
    return {token for token in re.split(r"[^a-z0-9_]+", text.lower()) if token}
