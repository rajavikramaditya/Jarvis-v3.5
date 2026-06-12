# =========================================================
# FILE: core/services/v4/evidence_index.py
# JARVIS v4 - LOCAL EVIDENCE INDEX (Learning Brain L8)
# =========================================================
#
# CONTRACT:
# - Index only approved local sources; no whole-repo indexing
# - No network, provider, DB, or vector DB
# - Evidence supports claims; PROJECT_STATUS current truth outranks historical docs
# =========================================================

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from core.contracts.v4.evidence import (
    EVIDENCE_SCHEMA_VERSION,
    EVIDENCE_SEARCH_SCHEMA_VERSION,
    EvidenceBundle,
    EvidenceChunk,
    EvidenceMatch,
    EvidenceSearchResult,
)

from core.services.v4.evidence_reranker import rerank_evidence

MATCH_THRESHOLD = 0.2
MAX_BUNDLE_CHUNKS = 5

APPROVED_RELATIVE_SOURCES: tuple[tuple[str, str, int, str, str], ...] = (
    ("PROJECT_STATUS.md", "project_status", 1, "owner", "current"),
    ("AGENTS.md", "agents_rules", 2, "agent", "current"),
    ("docs/master/JARVIS_MASTER_ROADMAP.md", "master_roadmap", 3, "agent", "current"),
    ("docs/master/JARVIS_MASTER_BLUEPRINT.md", "master_blueprint", 4, "agent", "current"),
    ("core/storage/default_capabilities.json", "capability_registry", 5, "owner", "current"),
    ("core/storage/default_identity_state.json", "identity_state", 5, "owner", "current"),
)

DENIED_PATH_MARKERS = (
    ".git",
    "__pycache__",
    ".env",
    "api_key",
    "secret",
    "credentials",
    "node_modules",
    "data/runtime",
)

HISTORICAL_SECTION_MARKERS = (
    "frozen",
    "historical",
    "older architecture",
    "legacy",
)

CONFLICT_CLAIM_MARKERS = (
    "next allowed checkpoint",
    "checkpoint id",
    "latest verified checkpoint",
    "owner-ready",
)


class LocalEvidenceIndex:
    SERVICE_NAME = "v4_evidence_index"

    def __init__(self, *, repo_root: Path | str | None = None):
        self.repo_root = (
            Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[3]
        )
        self._chunks: dict[str, EvidenceChunk] = {}
        self._build_index()

    def list_chunk_ids(self) -> list[str]:
        return sorted(self._chunks.keys())

    def get_chunk(self, chunk_id: str) -> EvidenceChunk | None:
        return self._chunks.get(chunk_id)

    def indexed_source_paths(self) -> list[str]:
        paths = sorted(
            {
                chunk.source_path
                for chunk in self._chunks.values()
                if chunk.source_path
            }
        )
        return paths

    def emit_graph_nodes(self, graph) -> list[str]:
        from core.contracts.v4.knowledge_graph import (
            KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            KnowledgeGraphEdge,
            KnowledgeGraphNode,
        )

        created: list[str] = []
        for relative_path, source_type, priority, _permission, freshness in APPROVED_RELATIVE_SOURCES:
            path = self.repo_root / relative_path
            if not path.is_file() or self.is_path_denied(str(path)):
                continue
            node_id = f"evidence_source:{relative_path}"
            node = KnowledgeGraphNode(
                schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
                record_version=1,
                node_id=node_id,
                node_type="evidence_source",
                label=relative_path,
                attributes={
                    "source_type": source_type,
                    "source_priority": priority,
                },
                source_ids=(relative_path,),
                confidence=0.85 if freshness == "current" else 0.45,
                current_or_historical=freshness,
                provenance={
                    "indexed_by": self.SERVICE_NAME,
                    "source_path": relative_path,
                },
            )
            graph.add_node(node)
            created.append(node_id)

            if source_type == "project_status":
                document_id = f"document:{relative_path}"
                if graph.get_node(document_id) is not None:
                    edge = KnowledgeGraphEdge(
                        schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
                        record_version=1,
                        edge_id=f"edge:source_of_truth_for:{node_id}:{document_id}",
                        source_node_id=node_id,
                        target_node_id=document_id,
                        edge_type="source_of_truth_for",
                        attributes={"indexed_evidence": True},
                        confidence=0.9,
                        current_or_historical="current",
                        provenance={"indexed_by": self.SERVICE_NAME},
                    )
                    graph.add_edge(edge)
                    created.append(edge.edge_id)

            test_node_id = f"test:evidence_index:{relative_path}"
            if graph.get_node(test_node_id) is None:
                test_node = KnowledgeGraphNode(
                    schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
                    record_version=1,
                    node_id=test_node_id,
                    node_type="test",
                    label=f"evidence_index:{relative_path}",
                    attributes={"indexed_source": relative_path},
                    source_ids=(relative_path,),
                    confidence=0.7,
                    current_or_historical="current",
                    provenance={"indexed_by": self.SERVICE_NAME},
                )
                graph.add_node(test_node)
                created.append(test_node_id)
                verify_edge = KnowledgeGraphEdge(
                    schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
                    record_version=1,
                    edge_id=f"edge:verified_by:{test_node_id}:{node_id}",
                    source_node_id=node_id,
                    target_node_id=test_node_id,
                    edge_type="verified_by",
                    attributes={"verification": "indexed_chunks_present"},
                    confidence=0.65,
                    current_or_historical="current",
                    provenance={"indexed_by": self.SERVICE_NAME},
                )
                graph.add_edge(verify_edge)
                created.append(verify_edge.edge_id)

        return created

    def is_path_denied(self, path: str) -> bool:
        normalized = path.replace("\\", "/").lower()
        return any(marker in normalized for marker in DENIED_PATH_MARKERS)

    def search(self, query: str, *, threshold: float = MATCH_THRESHOLD) -> EvidenceSearchResult:
        normalized_query = _normalize_query(query)
        if not normalized_query:
            return EvidenceSearchResult(
                schema_version=EVIDENCE_SEARCH_SCHEMA_VERSION,
                query=query,
                matches=(),
                threshold_used=threshold,
                provenance={"source": "local_evidence_index", "reason": "empty_query"},
            )

        query_tokens = _token_set(normalized_query)
        ranked: list[EvidenceMatch] = []

        for chunk in self._chunks.values():
            score = _score_chunk(chunk, normalized_query, query_tokens)
            if score < threshold:
                continue
            ranked.append(
                EvidenceMatch(
                    schema_version=EVIDENCE_SEARCH_SCHEMA_VERSION,
                    chunk_id=chunk.chunk_id,
                    score=score,
                    match_reason=_match_reason(chunk, normalized_query, score),
                    source_priority=chunk.source_priority,
                    current_or_historical=chunk.current_or_historical,
                    provenance={
                        "source_path": chunk.source_path,
                        "source_type": chunk.source_type,
                        "indexed_by": self.SERVICE_NAME,
                    },
                )
            )

        ranked.sort(
            key=lambda item: (
                item.source_priority,
                0 if item.current_or_historical == "current" else 1,
                -item.score,
            )
        )
        return EvidenceSearchResult(
            schema_version=EVIDENCE_SEARCH_SCHEMA_VERSION,
            query=normalized_query,
            matches=tuple(ranked),
            threshold_used=threshold,
            provenance={
                "source": "local_evidence_index",
                "match_count": len(ranked),
                "indexed_chunks": len(self._chunks),
            },
        )

    def build_bundle(
        self,
        query: str,
        *,
        threshold: float = MATCH_THRESHOLD,
        graph_hints=None,
    ) -> EvidenceBundle:
        search_result = self.search(query, threshold=threshold)
        if not search_result.matches:
            return EvidenceBundle(
                schema_version=EVIDENCE_SCHEMA_VERSION,
                query=query,
                chunks=(),
                selected_chunk_ids=(),
                source_count=0,
                highest_priority_source="none",
                limitations=(
                    "No approved local evidence matched the query.",
                    "Unsupported claims must not be answered without evidence.",
                ),
                conflicts=(),
                provenance={
                    "source": "local_evidence_index",
                    "indexed_sources": list(APPROVED_RELATIVE_SOURCES),
                },
            )

        vector_candidates = _semantic_vector_candidates(
            self._chunks,
            search_result.matches,
            query,
        )
        hints = graph_hints
        if hints is None:
            hints = _default_graph_hints(query, self._chunks, search_result.matches, self.repo_root)

        rerank_result = rerank_evidence(
            query,
            chunks=self._chunks,
            keyword_matches=search_result.matches,
            vector_candidates=vector_candidates,
            graph_hints=hints,
            max_selected=MAX_BUNDLE_CHUNKS,
        )

        selected_ids = list(rerank_result.selected_chunk_ids)
        chunks = tuple(
            self._chunks[chunk_id]
            for chunk_id in selected_ids
            if chunk_id in self._chunks
        )
        conflicts = list(rerank_result.conflicts) or _detect_conflicts(chunks)
        limitations = list(rerank_result.limitations)
        if not limitations:
            limitations.append("Evidence supports claims only; verify against repository state.")

        highest = chunks[0].source_path or chunks[0].source_id or "unknown" if chunks else "none"
        source_types = {chunk.source_type for chunk in chunks}

        return EvidenceBundle(
            schema_version=EVIDENCE_SCHEMA_VERSION,
            query=query,
            chunks=chunks,
            selected_chunk_ids=tuple(selected_ids),
            source_count=len(source_types),
            highest_priority_source=highest,
            limitations=tuple(limitations),
            conflicts=tuple(conflicts),
            provenance={
                "source": "local_evidence_index",
                "search": search_result.to_dict(),
                "rerank": rerank_result.to_dict(),
                "indexed_sources": [item[0] for item in APPROVED_RELATIVE_SOURCES],
            },
        )

    def _build_index(self) -> None:
        self._chunks.clear()
        for relative_path, source_type, priority, permission, freshness in APPROVED_RELATIVE_SOURCES:
            path = self.repo_root / relative_path
            if not path.is_file():
                continue
            if self.is_path_denied(str(path)):
                continue
            if path.suffix.lower() == ".json":
                self._index_json_file(
                    path,
                    relative_path=relative_path,
                    source_type=source_type,
                    priority=priority,
                    permission=permission,
                    freshness=freshness,
                )
            else:
                self._index_text_file(
                    path,
                    relative_path=relative_path,
                    source_type=source_type,
                    priority=priority,
                    permission=permission,
                    freshness=freshness,
                )

    def _index_text_file(
        self,
        path: Path,
        *,
        relative_path: str,
        source_type: str,
        priority: int,
        permission: str,
        freshness: str,
    ) -> None:
        text = path.read_text(encoding="utf-8")
        sections = _split_markdown_sections(text)
        if not sections:
            sections = [("document", text)]

        for index, (heading, body) in enumerate(sections):
            heading_lower = heading.lower()
            section_freshness = freshness
            section_priority = priority
            if any(marker in heading_lower for marker in HISTORICAL_SECTION_MARKERS):
                section_freshness = "historical"
                section_priority = max(priority, 8)

            chunk_id = _chunk_id_for(relative_path, heading, index)
            summary = _summarize_section(heading, body)
            self._chunks[chunk_id] = EvidenceChunk(
                schema_version=EVIDENCE_SCHEMA_VERSION,
                record_version=1,
                chunk_id=chunk_id,
                source_path=relative_path,
                source_id=f"{relative_path}#{heading}",
                source_type=source_type,
                source_priority=section_priority,
                permission_level=permission,
                current_or_historical=section_freshness,
                content_summary=summary,
                content_text=body.strip()[:4000] if body.strip() else None,
                checksum_or_version=_checksum(body),
                provenance={
                    "indexed_by": self.SERVICE_NAME,
                    "section_heading": heading,
                    "source_path": relative_path,
                },
            )

    def _index_json_file(
        self,
        path: Path,
        *,
        relative_path: str,
        source_type: str,
        priority: int,
        permission: str,
        freshness: str,
    ) -> None:
        payload = json.loads(path.read_text(encoding="utf-8"))
        serialized = json.dumps(payload, sort_keys=True)
        chunk_id = _chunk_id_for(relative_path, "root", 0)
        summary = f"{source_type} registry state from {relative_path}"
        self._chunks[chunk_id] = EvidenceChunk(
            schema_version=EVIDENCE_SCHEMA_VERSION,
            record_version=1,
            chunk_id=chunk_id,
            source_path=relative_path,
            source_id=relative_path,
            source_type=source_type,
            source_priority=priority,
            permission_level=permission,
            current_or_historical=freshness,
            content_summary=summary,
            content_text=serialized[:4000],
            checksum_or_version=_checksum(serialized),
            provenance={
                "indexed_by": self.SERVICE_NAME,
                "source_path": relative_path,
                "format": "json",
            },
        )


def default_evidence_index(*, repo_root: Path | str | None = None) -> LocalEvidenceIndex:
    return LocalEvidenceIndex(repo_root=repo_root)


def evidence_references_from_bundle(bundle: EvidenceBundle) -> tuple[str, ...]:
    refs: list[str] = []
    for chunk_id in bundle.selected_chunk_ids:
        refs.append(f"evidence_index:{chunk_id}")
    return tuple(refs)


def _normalize_query(text: str) -> str:
    return " ".join(text.strip().lower().split())


def _token_set(text: str) -> set[str]:
    return {token for token in re.split(r"[^a-z0-9_]+", text.lower()) if token}


def _score_chunk(chunk: EvidenceChunk, query: str, query_tokens: set[str]) -> float:
    haystack = " ".join(
        part
        for part in (
            chunk.content_summary,
            chunk.content_text or "",
            chunk.source_path or "",
            chunk.source_type.replace("_", " "),
            chunk.source_id or "",
        )
        if part
    ).lower()
    if query in haystack:
        base = 0.95
    else:
        chunk_tokens = _token_set(haystack)
        if not query_tokens or not chunk_tokens:
            base = 0.0
        else:
            intersection = len(query_tokens & chunk_tokens)
            query_recall = intersection / len(query_tokens)
            union = len(query_tokens | chunk_tokens)
            jaccard = intersection / union if union else 0.0
            base = max(query_recall * 0.85, jaccard)

    if chunk.current_or_historical == "historical":
        base *= 0.65
    priority_boost = max(0.0, (10 - chunk.source_priority) / 10.0) * 0.1
    return min(1.0, base + priority_boost)


def _match_reason(chunk: EvidenceChunk, query: str, score: float) -> str:
    if query in (chunk.content_text or "").lower():
        return "section_text_match"
    if score >= 0.75:
        return "strong_token_overlap"
    if score >= MATCH_THRESHOLD:
        return "token_overlap"
    return "below_threshold"


def _split_markdown_sections(text: str) -> list[tuple[str, str]]:
    pattern = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)
    matches = list(pattern.finditer(text))
    if not matches:
        return []
    sections: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        heading = match.group(2).strip()
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        sections.append((heading, text[start:end]))
    return sections


def _summarize_section(heading: str, body: str) -> str:
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    preview = " ".join(lines[:3])
    if len(preview) > 240:
        preview = preview[:237] + "..."
    return f"{heading}: {preview}" if preview else heading


def _chunk_id_for(relative_path: str, heading: str, index: int) -> str:
    digest = hashlib.sha256(f"{relative_path}:{heading}:{index}".encode("utf-8")).hexdigest()
    return digest[:16]


def _checksum(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _detect_conflicts(chunks: tuple[EvidenceChunk, ...]) -> list[str]:
    conflicts: list[str] = []
    current_chunks = [chunk for chunk in chunks if chunk.current_or_historical == "current"]
    historical_chunks = [chunk for chunk in chunks if chunk.current_or_historical == "historical"]

    for marker in CONFLICT_CLAIM_MARKERS:
        current_hits = [
            chunk.chunk_id
            for chunk in current_chunks
            if marker in (chunk.content_text or chunk.content_summary).lower()
        ]
        historical_hits = [
            chunk.chunk_id
            for chunk in historical_chunks
            if marker in (chunk.content_text or chunk.content_summary).lower()
        ]
        if current_hits and historical_hits:
            conflicts.append(
                f"Current and historical evidence disagree on '{marker}': "
                f"current={current_hits[0]} historical={historical_hits[0]}"
            )

    status_chunks = [chunk for chunk in chunks if chunk.source_type == "project_status"]
    roadmap_chunks = [chunk for chunk in chunks if chunk.source_type == "master_roadmap"]
    if status_chunks and roadmap_chunks:
        status_text = (status_chunks[0].content_text or status_chunks[0].content_summary).lower()
        for roadmap_chunk in roadmap_chunks:
            roadmap_text = (roadmap_chunk.content_text or roadmap_chunk.content_summary).lower()
            if "next allowed checkpoint" in status_text and "next allowed checkpoint" in roadmap_text:
                if status_text != roadmap_text:
                    conflicts.append(
                        "PROJECT_STATUS and roadmap evidence may disagree on next checkpoint; "
                        "PROJECT_STATUS current sections outrank roadmap references."
                    )
                    break
    return conflicts


def _semantic_vector_candidates(
    chunks: dict[str, EvidenceChunk],
    keyword_matches: tuple[EvidenceMatch, ...],
    query: str,
) -> tuple[tuple[str, float], ...]:
    """Deterministic semantic-style candidates from token overlap (no external vector DB)."""
    normalized = _normalize_query(query)
    query_tokens = _token_set(normalized)
    if not query_tokens:
        return ()

    keyword_ids = {match.chunk_id for match in keyword_matches}
    candidates: list[tuple[str, float]] = []

    for chunk_id, chunk in chunks.items():
        haystack = " ".join(
            part
            for part in (
                chunk.content_summary,
                chunk.content_text or "",
                chunk.source_path or "",
            )
            if part
        ).lower()
        chunk_tokens = _token_set(haystack)
        if not chunk_tokens:
            continue
        intersection = len(query_tokens & chunk_tokens)
        union = len(query_tokens | chunk_tokens)
        jaccard = intersection / union if union else 0.0
        recall = intersection / len(query_tokens)
        semantic_score = max(jaccard, recall * 0.9)
        if chunk_id in keyword_ids:
            semantic_score = max(semantic_score, 0.55)
        if semantic_score >= 0.35:
            candidates.append((chunk_id, round(semantic_score, 6)))

    candidates.sort(key=lambda item: (-item[1], item[0]))
    return tuple(candidates[:12])


def _default_graph_hints(
    query: str,
    chunks: dict[str, EvidenceChunk],
    keyword_matches: tuple[EvidenceMatch, ...],
    repo_root: Path,
):
    try:
        from core.services.v4.knowledge_graph import graph_evidence_relevance_hints

        match_ids = [match.chunk_id for match in keyword_matches]
        return graph_evidence_relevance_hints(
            query,
            chunks,
            match_ids,
            repo_root=repo_root,
        )
    except (OSError, ValueError, TypeError, ImportError):
        return ()
