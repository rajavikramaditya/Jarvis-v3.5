# =========================================================
# FILE: core/services/v4/knowledge_graph.py
# JARVIS v4 - LOCAL KNOWLEDGE GRAPH (Learning Brain L9)
# =========================================================
#
# CONTRACT:
# - In-memory graph for relationship explanation only
# - PROJECT_STATUS.md remains current truth; graph does not override it
# - Optional JSONL persistence under data/runtime when path injected
# - No graph DB, network, provider, or vector DB
# =========================================================

from __future__ import annotations

import json
import re
from collections import deque
from pathlib import Path

from core.contracts.v4.knowledge_graph import (
    GRAPH_EDGE_TYPES,
    GRAPH_NODE_TYPES,
    KNOWLEDGE_GRAPH_SCHEMA_VERSION,
    KnowledgeGraphEdge,
    KnowledgeGraphNode,
    KnowledgeGraphQuery,
    KnowledgeGraphResult,
    _new_id,
    _now,
)
from core.contracts.v4.reasoning import PlanDraft, VerificationStrategy
from core.services.v4.evidence_index import (
    APPROVED_RELATIVE_SOURCES,
    LocalEvidenceIndex,
    default_evidence_index,
)

SERVICE_NAME = "v4_knowledge_graph"
DEFAULT_JSONL_RELATIVE = "data/runtime/v4_knowledge_graph.jsonl"
_DEFAULT_GRAPH_CACHE: dict[str, LocalKnowledgeGraphStore] = {}
PROJECT_STATUS_RELATIVE = "PROJECT_STATUS.md"
ROADMAP_RELATIVE = "docs/master/JARVIS_MASTER_ROADMAP.md"

CHECKPOINT_ROW_PATTERN = re.compile(
    r"^\|\s*\*\*([^*|]+)\*\*\s*\|\s*([^|]*)\|\s*([^|]+)\|",
    re.MULTILINE,
)
ROADMAP_CHECKPOINT_PATTERN = re.compile(r"→\s*L(\d+)", re.IGNORECASE)
WORK_PATH_PATTERN = re.compile(r"L(\d+)\s*→\s*L(\d+)", re.IGNORECASE)
CHECKPOINT_LABEL_PATTERN = re.compile(r"\bL(\d+)\b", re.IGNORECASE)

GRAPH_AUTHORITY_LIMITATION = (
    "Knowledge graph is explanation support only; PROJECT_STATUS.md and repository "
    "evidence remain authoritative for checkpoint completion and next work order."
)


class LocalKnowledgeGraphStore:
    def __init__(
        self,
        *,
        jsonl_path: str | Path | None = None,
        repo_root: Path | str | None = None,
    ):
        self.repo_root = (
            Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[3]
        )
        self.jsonl_path = Path(jsonl_path) if jsonl_path is not None else None
        self._nodes: dict[str, KnowledgeGraphNode] = {}
        self._edges: dict[str, KnowledgeGraphEdge] = {}
        if self.jsonl_path is not None:
            self._load_jsonl()

    def list_node_ids(self) -> list[str]:
        return sorted(self._nodes.keys())

    def list_edge_ids(self) -> list[str]:
        return sorted(self._edges.keys())

    def get_node(self, node_id: str) -> KnowledgeGraphNode | None:
        return self._nodes.get(node_id)

    def get_edge(self, edge_id: str) -> KnowledgeGraphEdge | None:
        return self._edges.get(edge_id)

    def find_nodes_by_label(self, label: str) -> list[KnowledgeGraphNode]:
        needle = label.strip().lower()
        matches = [
            node
            for node in self._nodes.values()
            if node.label.lower() == needle or needle in node.label.lower()
        ]
        return sorted(matches, key=self._node_sort_key)

    def add_node(self, node: KnowledgeGraphNode) -> KnowledgeGraphNode:
        node = self._coerce_node(node)
        self._nodes[node.node_id] = node
        self._persist_record({"record_kind": "node", **node.to_dict()})
        return node

    def add_edge(self, edge: KnowledgeGraphEdge) -> KnowledgeGraphEdge:
        edge = self._coerce_edge(edge)
        if edge.source_node_id not in self._nodes:
            raise ValueError("missing_source_node")
        if edge.target_node_id not in self._nodes:
            raise ValueError("missing_target_node")
        self._edges[edge.edge_id] = edge
        self._persist_record({"record_kind": "edge", **edge.to_dict()})
        return edge

    def upsert_checkpoint_node(
        self,
        *,
        checkpoint_label: str,
        status_text: str,
        commit: str | None,
        current_or_historical: str = "current",
        provenance: dict | None = None,
    ) -> KnowledgeGraphNode:
        node_id = _checkpoint_node_id(checkpoint_label)
        existing = self._nodes.get(node_id)
        record_version = 1 if existing is None else existing.record_version + 1
        attributes = {
            "status_text": status_text,
            "commit": commit or "unknown",
            "completion_claimed_by_graph": False,
        }
        node = KnowledgeGraphNode(
            schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            record_version=record_version,
            node_id=node_id,
            node_type="checkpoint",
            label=checkpoint_label.strip(),
            attributes=attributes,
            source_ids=(PROJECT_STATUS_RELATIVE,),
            confidence=0.85 if current_or_historical == "current" else 0.45,
            current_or_historical=current_or_historical,
            provenance={
                "seeded_by": SERVICE_NAME,
                "authority": "PROJECT_STATUS.md",
                **(provenance or {}),
            },
            created_at_or_observed_at=_now(),
        )
        self._nodes[node.node_id] = node
        self._persist_record({"record_kind": "node", **node.to_dict()})
        return node

    def query(self, query: KnowledgeGraphQuery) -> KnowledgeGraphResult:
        if not isinstance(query, KnowledgeGraphQuery):
            raise ValueError("query_must_be_knowledge_graph_query")

        normalized = _normalize_query_text(query.query)
        start_nodes = self._resolve_start_nodes(query.start_node_id, normalized)
        allowed_edge_types = set(query.edge_types) if query.edge_types else set(GRAPH_EDGE_TYPES)
        allowed_node_types = set(query.node_types) if query.node_types else set(GRAPH_NODE_TYPES)

        if "depend" in normalized or "dependency" in normalized:
            label = _extract_checkpoint_label(normalized)
            if label:
                return self.query_dependency_chain(label=label, max_depth=query.max_depth)

        if "block" in normalized:
            label = _extract_checkpoint_label(normalized)
            if label:
                return self.query_blocker_chain(label=label, max_depth=query.max_depth)

        if "conflict" in normalized:
            return self.query_conflict_paths(query_text=query.query)

        if "evidence" in normalized or "source" in normalized:
            return self.query_evidence_relationships(
                query_text=query.query,
                max_depth=query.max_depth,
            )

        nodes: dict[str, KnowledgeGraphNode] = {}
        edges: dict[str, KnowledgeGraphEdge] = {}
        paths: list[tuple[str, ...]] = []

        for start in start_nodes:
            path_nodes, path_edges, path = self._walk_graph(
                start.node_id,
                max_depth=query.max_depth,
                allowed_edge_types=allowed_edge_types,
                allowed_node_types=allowed_node_types,
            )
            nodes.update(path_nodes)
            edges.update(path_edges)
            if path:
                paths.append(path)

        conflicts = self.detect_conflicts()
        limitations = [GRAPH_AUTHORITY_LIMITATION]
        if not nodes:
            limitations.append("No graph nodes matched the query; graph evidence is insufficient.")

        return KnowledgeGraphResult(
            schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            query=query.query,
            nodes=tuple(sorted(nodes.values(), key=self._node_sort_key)),
            edges=tuple(sorted(edges.values(), key=lambda item: item.edge_id)),
            paths=tuple(paths),
            conflicts=conflicts,
            limitations=tuple(limitations),
            provenance={
                "source": SERVICE_NAME,
                "query": query.to_dict(),
                "matched_nodes": len(nodes),
            },
        )

    def query_dependency_chain(
        self,
        *,
        start_node_id: str | None = None,
        label: str | None = None,
        max_depth: int = 5,
    ) -> KnowledgeGraphResult:
        start = self._resolve_single_start(start_node_id=start_node_id, label=label)
        if start is None:
            return self._empty_result(
                query=f"dependency_chain:{label or start_node_id or 'unknown'}",
                reason="start_node_not_found",
            )

        nodes: dict[str, KnowledgeGraphNode] = {start.node_id: start}
        edges: dict[str, KnowledgeGraphEdge] = {}
        paths: list[tuple[str, ...]] = []
        queue: deque[tuple[str, tuple[str, ...], int]] = deque([(start.node_id, (start.node_id,), 0)])

        while queue:
            current_id, path, depth = queue.popleft()
            if depth >= max_depth:
                continue
            for edge in self._outgoing_edges(current_id, edge_type="depends_on"):
                target = self._nodes.get(edge.target_node_id)
                if target is None:
                    continue
                edges[edge.edge_id] = edge
                nodes[target.node_id] = target
                new_path = path + (target.node_id,)
                paths.append(new_path)
                queue.append((target.node_id, new_path, depth + 1))

        conflicts = self.detect_conflicts()
        limitations = [GRAPH_AUTHORITY_LIMITATION]
        if len(paths) <= 1 and not any(len(path) > 1 for path in paths):
            limitations.append("No dependency chain beyond the start node was found in graph memory.")

        return KnowledgeGraphResult(
            schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            query=f"dependency_chain:{start.label}",
            nodes=tuple(sorted(nodes.values(), key=self._node_sort_key)),
            edges=tuple(sorted(edges.values(), key=lambda item: item.edge_id)),
            paths=tuple(paths),
            conflicts=conflicts,
            limitations=tuple(limitations),
            provenance={"source": SERVICE_NAME, "start_node_id": start.node_id},
        )

    def query_blocker_chain(
        self,
        *,
        start_node_id: str | None = None,
        label: str | None = None,
        max_depth: int = 5,
    ) -> KnowledgeGraphResult:
        start = self._resolve_single_start(start_node_id=start_node_id, label=label)
        if start is None:
            return self._empty_result(
                query=f"blocker_chain:{label or start_node_id or 'unknown'}",
                reason="start_node_not_found",
            )

        nodes: dict[str, KnowledgeGraphNode] = {start.node_id: start}
        edges: dict[str, KnowledgeGraphEdge] = {}
        paths: list[tuple[str, ...]] = []
        queue: deque[tuple[str, tuple[str, ...], int]] = deque([(start.node_id, (start.node_id,), 0)])

        while queue:
            current_id, path, depth = queue.popleft()
            if depth >= max_depth:
                continue
            for edge in self._outgoing_edges(current_id, edge_type="blocked_by"):
                target = self._nodes.get(edge.target_node_id)
                if target is None:
                    continue
                edges[edge.edge_id] = edge
                nodes[target.node_id] = target
                new_path = path + (target.node_id,)
                paths.append(new_path)
                queue.append((target.node_id, new_path, depth + 1))

        conflicts = self.detect_conflicts()
        limitations = [GRAPH_AUTHORITY_LIMITATION]
        if not any(node.node_type == "blocker" for node in nodes.values()):
            limitations.append("No blocker nodes linked to the requested checkpoint in graph memory.")

        return KnowledgeGraphResult(
            schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            query=f"blocker_chain:{start.label}",
            nodes=tuple(sorted(nodes.values(), key=self._node_sort_key)),
            edges=tuple(sorted(edges.values(), key=lambda item: item.edge_id)),
            paths=tuple(paths),
            conflicts=conflicts,
            limitations=tuple(limitations),
            provenance={"source": SERVICE_NAME, "start_node_id": start.node_id},
        )

    def query_conflict_paths(self, *, query_text: str) -> KnowledgeGraphResult:
        conflicts = self.detect_conflicts()
        nodes = tuple(self._nodes.values())
        edges = tuple(self._edges.values())
        limitations = [GRAPH_AUTHORITY_LIMITATION]
        if not conflicts:
            limitations.append("No graph conflicts detected; this does not certify repository agreement.")
        return KnowledgeGraphResult(
            schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            query=query_text,
            nodes=nodes,
            edges=edges,
            paths=(),
            conflicts=conflicts,
            limitations=tuple(limitations),
            provenance={"source": SERVICE_NAME, "mode": "conflict_scan"},
        )

    def query_evidence_relationships(
        self,
        *,
        query_text: str,
        max_depth: int = 3,
    ) -> KnowledgeGraphResult:
        evidence_nodes = [
            node
            for node in self._nodes.values()
            if node.node_type in {"evidence_source", "document", "test"}
        ]
        nodes: dict[str, KnowledgeGraphNode] = {node.node_id: node for node in evidence_nodes}
        edges: dict[str, KnowledgeGraphEdge] = {}
        paths: list[tuple[str, ...]] = []

        for node in evidence_nodes:
            for edge in self._edges.values():
                if edge.edge_type not in {"source_of_truth_for", "verified_by", "tested_by"}:
                    continue
                if edge.source_node_id != node.node_id and edge.target_node_id != node.node_id:
                    continue
                edges[edge.edge_id] = edge
                other_id = (
                    edge.target_node_id
                    if edge.source_node_id == node.node_id
                    else edge.source_node_id
                )
                other = self._nodes.get(other_id)
                if other is not None:
                    nodes[other.node_id] = other
                    paths.append((node.node_id, other.node_id))

        conflicts = self.detect_conflicts()
        limitations = [GRAPH_AUTHORITY_LIMITATION]
        if not evidence_nodes:
            limitations.append("No evidence-source nodes are present in graph memory.")

        return KnowledgeGraphResult(
            schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            query=query_text,
            nodes=tuple(sorted(nodes.values(), key=self._node_sort_key)),
            edges=tuple(sorted(edges.values(), key=lambda item: item.edge_id)),
            paths=tuple(paths[: max_depth * len(evidence_nodes)]),
            conflicts=conflicts,
            limitations=tuple(limitations),
            provenance={"source": SERVICE_NAME, "mode": "evidence_relationships"},
        )

    def detect_conflicts(self) -> tuple[str, ...]:
        conflicts: list[str] = []

        by_label: dict[str, list[KnowledgeGraphNode]] = {}
        for node in self._nodes.values():
            if node.node_type != "checkpoint":
                continue
            by_label.setdefault(node.label.lower(), []).append(node)
        for label, group in by_label.items():
            current = [node for node in group if node.current_or_historical == "current"]
            if len(current) > 1:
                conflicts.append(
                    f"Multiple current checkpoint nodes share label '{label}'; "
                    "resolve using PROJECT_STATUS.md."
                )

        truth_targets: dict[str, list[str]] = {}
        for edge in self._edges.values():
            if edge.edge_type != "source_of_truth_for":
                continue
            truth_targets.setdefault(edge.target_node_id, []).append(edge.source_node_id)
        for target_id, sources in truth_targets.items():
            if len(sources) > 1:
                target = self._nodes.get(target_id)
                label = target.label if target is not None else target_id
                conflicts.append(
                    f"Multiple evidence sources claim source_of_truth_for '{label}': "
                    f"{', '.join(sources)}"
                )

        depends_graph: dict[str, list[str]] = {}
        for edge in self._edges.values():
            if edge.edge_type == "depends_on":
                depends_graph.setdefault(edge.source_node_id, []).append(edge.target_node_id)
        for node_id in depends_graph:
            if _has_cycle(node_id, depends_graph):
                conflicts.append(
                    f"Dependency cycle detected involving node '{node_id}'; "
                    "graph explanation may be unreliable."
                )
                break

        historical_current: list[str] = []
        for edge in self._edges.values():
            if edge.current_or_historical != "historical":
                continue
            source = self._nodes.get(edge.source_node_id)
            target = self._nodes.get(edge.target_node_id)
            if (
                source is not None
                and target is not None
                and source.current_or_historical == "current"
                and target.current_or_historical == "current"
                and edge.edge_type in {"depends_on", "blocked_by", "source_of_truth_for"}
            ):
                historical_current.append(edge.edge_id)
        if historical_current:
            conflicts.append(
                "Historical edges connect current nodes for authoritative relationships; "
                "treat PROJECT_STATUS.md as higher priority."
            )

        return tuple(conflicts)

    def _resolve_start_nodes(
        self,
        start_node_id: str | None,
        normalized_query: str,
    ) -> list[KnowledgeGraphNode]:
        if start_node_id and start_node_id in self._nodes:
            return [self._nodes[start_node_id]]

        label = _extract_checkpoint_label(normalized_query)
        if label:
            matches = self.find_nodes_by_label(label)
            if matches:
                return matches

        token_matches: list[KnowledgeGraphNode] = []
        tokens = set(normalized_query.split())
        for node in self._nodes.values():
            node_tokens = set(node.label.lower().split())
            if tokens & node_tokens:
                token_matches.append(node)
        return sorted(token_matches, key=self._node_sort_key)[:5]

    def _resolve_single_start(
        self,
        *,
        start_node_id: str | None,
        label: str | None,
    ) -> KnowledgeGraphNode | None:
        if start_node_id and start_node_id in self._nodes:
            return self._nodes[start_node_id]
        if label:
            matches = self.find_nodes_by_label(label)
            if matches:
                return matches[0]
        return None

    def _walk_graph(
        self,
        start_node_id: str,
        *,
        max_depth: int,
        allowed_edge_types: set[str],
        allowed_node_types: set[str],
    ) -> tuple[dict[str, KnowledgeGraphNode], dict[str, KnowledgeGraphEdge], tuple[str, ...]]:
        nodes: dict[str, KnowledgeGraphNode] = {}
        edges: dict[str, KnowledgeGraphEdge] = {}
        path: list[str] = []
        queue: deque[tuple[str, int]] = deque([(start_node_id, 0)])
        visited: set[str] = set()

        while queue:
            current_id, depth = queue.popleft()
            if current_id in visited or depth > max_depth:
                continue
            visited.add(current_id)
            current = self._nodes.get(current_id)
            if current is None or current.node_type not in allowed_node_types:
                continue
            nodes[current.node_id] = current
            path.append(current.node_id)
            for edge in self._edges.values():
                if edge.edge_type not in allowed_edge_types:
                    continue
                next_id = None
                if edge.source_node_id == current_id:
                    next_id = edge.target_node_id
                elif edge.target_node_id == current_id:
                    next_id = edge.source_node_id
                if next_id is None or next_id in visited:
                    continue
                edges[edge.edge_id] = edge
                queue.append((next_id, depth + 1))

        return nodes, edges, tuple(path)

    def _outgoing_edges(self, node_id: str, *, edge_type: str) -> list[KnowledgeGraphEdge]:
        matches = [
            edge
            for edge in self._edges.values()
            if edge.edge_type == edge_type and edge.source_node_id == node_id
        ]
        return sorted(matches, key=lambda item: (0 if item.current_or_historical == "current" else 1, item.edge_id))

    def _node_sort_key(self, node: KnowledgeGraphNode) -> tuple:
        return (
            0 if node.current_or_historical == "current" else 1,
            -node.confidence,
            node.label,
        )

    def _coerce_node(self, node: KnowledgeGraphNode) -> KnowledgeGraphNode:
        if isinstance(node, KnowledgeGraphNode):
            return node
        if hasattr(node, "to_dict"):
            return KnowledgeGraphNode.from_dict(node.to_dict())
        raise ValueError("node_must_be_knowledge_graph_node")

    def _coerce_edge(self, edge: KnowledgeGraphEdge) -> KnowledgeGraphEdge:
        if isinstance(edge, KnowledgeGraphEdge):
            return edge
        if hasattr(edge, "to_dict"):
            return KnowledgeGraphEdge.from_dict(edge.to_dict())
        raise ValueError("edge_must_be_knowledge_graph_edge")

    def _empty_result(self, *, query: str, reason: str) -> KnowledgeGraphResult:
        return KnowledgeGraphResult(
            schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            query=query,
            nodes=(),
            edges=(),
            paths=(),
            conflicts=self.detect_conflicts(),
            limitations=(
                GRAPH_AUTHORITY_LIMITATION,
                f"Graph query could not resolve a start node ({reason}).",
            ),
            provenance={"source": SERVICE_NAME, "reason": reason},
        )

    def _persist_record(self, record: dict) -> None:
        if self.jsonl_path is None:
            return
        self.jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        with self.jsonl_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")

    def _load_jsonl(self) -> None:
        if self.jsonl_path is None or not self.jsonl_path.is_file():
            return
        for line in self.jsonl_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            payload = json.loads(line)
            kind = payload.pop("record_kind", None)
            if kind == "node":
                node = KnowledgeGraphNode.from_dict(payload)
                self._nodes[node.node_id] = node
            elif kind == "edge":
                edge = KnowledgeGraphEdge.from_dict(payload)
                self._edges[edge.edge_id] = edge


def build_default_knowledge_graph(
    *,
    repo_root: Path | str | None = None,
    evidence_index: LocalEvidenceIndex | None = None,
    lesson_store=None,
    jsonl_path: str | Path | None = None,
) -> LocalKnowledgeGraphStore:
    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[3]
    cache_key = f"{root.resolve()}:{jsonl_path or ''}"
    cached = _DEFAULT_GRAPH_CACHE.get(cache_key)
    if cached is not None:
        return cached

    graph = LocalKnowledgeGraphStore(jsonl_path=jsonl_path, repo_root=root)
    if not graph.list_node_ids():
        seed_knowledge_graph_from_repo(
            graph,
            repo_root=root,
            evidence_index=evidence_index,
            lesson_store=lesson_store,
        )
    _DEFAULT_GRAPH_CACHE[cache_key] = graph
    return graph


def seed_knowledge_graph_from_repo(
    graph: LocalKnowledgeGraphStore,
    *,
    repo_root: Path | str | None = None,
    evidence_index: LocalEvidenceIndex | None = None,
    lesson_store=None,
) -> list[str]:
    root = Path(repo_root) if repo_root is not None else graph.repo_root
    created: list[str] = []

    status_path = root / PROJECT_STATUS_RELATIVE
    document_node = _document_node(PROJECT_STATUS_RELATIVE, freshness="current")
    graph.add_node(document_node)
    created.append(document_node.node_id)

    if status_path.is_file():
        status_text = status_path.read_text(encoding="utf-8")
        for checkpoint_label, commit, status_text_cell in _parse_checkpoint_rows(status_text):
            commit = commit.strip().strip("`").strip()
            node = graph.upsert_checkpoint_node(
                checkpoint_label=checkpoint_label,
                status_text=status_text_cell.strip(),
                commit=commit.strip() if commit else None,
                current_or_historical="current",
                provenance={"source_path": str(status_path)},
            )
            created.append(node.node_id)
            truth_edge = KnowledgeGraphEdge(
                schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
                record_version=1,
                edge_id=_edge_id("source_of_truth_for", document_node.node_id, node.node_id),
                source_node_id=document_node.node_id,
                target_node_id=node.node_id,
                edge_type="source_of_truth_for",
                attributes={"authority": "PROJECT_STATUS.md"},
                confidence=0.95,
                current_or_historical="current",
                provenance={"seeded_by": SERVICE_NAME},
            )
            graph.add_edge(truth_edge)
            created.append(truth_edge.edge_id)

        next_checkpoint_label: str | None = None
        for blocker_label, blocker_detail in _parse_blocker_rows(status_text):
            blocker_node = KnowledgeGraphNode(
                schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
                record_version=1,
                node_id=_blocker_node_id(blocker_label),
                node_type="blocker",
                label=blocker_label,
                attributes={"detail": blocker_detail},
                source_ids=(PROJECT_STATUS_RELATIVE,),
                confidence=0.8,
                current_or_historical="current",
                provenance={"seeded_by": SERVICE_NAME, "source_path": str(status_path)},
            )
            graph.add_node(blocker_node)
            created.append(blocker_node.node_id)

        for checkpoint_label, _commit, status_cell in _parse_checkpoint_rows(status_text):
            if "next" in status_cell.lower():
                next_checkpoint_label = checkpoint_label
                break

        if next_checkpoint_label is not None:
            next_node_id = _checkpoint_node_id(next_checkpoint_label)
            if next_node_id in graph._nodes:
                for node in list(graph._nodes.values()):
                    if node.node_type != "blocker":
                        continue
                    blocked_edge = KnowledgeGraphEdge(
                        schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
                        record_version=1,
                        edge_id=_edge_id("blocked_by", next_node_id, node.node_id),
                        source_node_id=next_node_id,
                        target_node_id=node.node_id,
                        edge_type="blocked_by",
                        attributes={"derived_from": "PROJECT_STATUS blockers"},
                        confidence=0.7,
                        current_or_historical="current",
                        provenance={"seeded_by": SERVICE_NAME},
                    )
                    graph.add_edge(blocked_edge)
                    created.append(blocked_edge.edge_id)

    checkpoint_order = _checkpoint_order_from_repo(root)
    for index in range(1, len(checkpoint_order)):
        downstream = checkpoint_order[index]
        upstream = checkpoint_order[index - 1]
        downstream_id = _checkpoint_node_id(downstream)
        upstream_id = _checkpoint_node_id(upstream)
        if downstream_id not in graph._nodes or upstream_id not in graph._nodes:
            continue
        edge = KnowledgeGraphEdge(
            schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            record_version=1,
            edge_id=_edge_id("depends_on", downstream_id, upstream_id),
            source_node_id=downstream_id,
            target_node_id=upstream_id,
            edge_type="depends_on",
            attributes={"derived_from": "roadmap_order"},
            confidence=0.75,
            current_or_historical="current",
            provenance={"seeded_by": SERVICE_NAME, "source_path": ROADMAP_RELATIVE},
        )
        graph.add_edge(edge)
        created.append(edge.edge_id)

    index = evidence_index or default_evidence_index(repo_root=root)
    created.extend(index.emit_graph_nodes(graph))

    if lesson_store is not None:
        created.extend(lesson_store.link_lessons_to_graph(graph))

    service_node = KnowledgeGraphNode(
        schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
        record_version=1,
        node_id="service:v4_knowledge_graph",
        node_type="service",
        label="v4_knowledge_graph",
        attributes={"mode": "in_memory_optional_jsonl"},
        source_ids=("core/services/v4/knowledge_graph.py",),
        confidence=0.9,
        current_or_historical="current",
        provenance={"seeded_by": SERVICE_NAME},
    )
    graph.add_node(service_node)
    created.append(service_node.node_id)

    return created


def graph_status_explanations(
    graph: LocalKnowledgeGraphStore,
    *,
    focus_label: str | None = None,
) -> tuple[list[str], list[str]]:
    limitations: list[str] = []
    source_paths: list[str] = ["core/services/v4/knowledge_graph.py"]

    conflicts = graph.detect_conflicts()
    if conflicts:
        limitations.append(f"Graph conflicts detected: {conflicts[0]}")
        if len(conflicts) > 1:
            limitations.append(f"Additional graph conflicts: {len(conflicts) - 1}")

    label = focus_label or _next_incomplete_checkpoint_label(graph)
    if label:
        blocker_result = graph.query_blocker_chain(label=label)
        blocker_labels = [
            node.label for node in blocker_result.nodes if node.node_type == "blocker"
        ]
        if blocker_labels:
            limitations.append(
                "Graph blocker chain (explanation only): "
                + " -> ".join([label, *blocker_labels])
            )
        source_paths.append(f"knowledge_graph:blocker_chain:{label}")

    limitations.append(GRAPH_AUTHORITY_LIMITATION)
    return limitations, source_paths


def build_graph_dependency_bundle(
    raw_goal: str,
    *,
    repo_root: Path | str | None = None,
) -> dict[str, object]:
    """Structured graph dependency context for status answers (explanation only)."""
    text = _normalize_query_text(raw_goal)
    label = _extract_checkpoint_label(text)
    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[3]
    graph = build_default_knowledge_graph(repo_root=root)

    explanation_lines: list[str] = []
    limitations: list[str] = []
    source_paths = [
        "core/services/v4/knowledge_graph.py",
        PROJECT_STATUS_RELATIVE,
        ROADMAP_RELATIVE,
    ]

    if label is None:
        limitations.append("Checkpoint label not identified; graph dependency chain unavailable.")
    else:
        dep_result = graph.query_dependency_chain(label=label)
        formatted = _format_graph_paths_for_owner(dep_result)
        if formatted:
            for line in formatted:
                explanation_lines.append(f"Graph dependency ({label}): {line}")
        else:
            related = [node.label for node in dep_result.nodes[:6]]
            if related:
                explanation_lines.append(
                    f"Graph related nodes ({label}): {', '.join(related)}"
                )
            else:
                limitations.append(
                    f"No dependency chain found in graph memory for {label}."
                )
        for item in dep_result.limitations:
            if item not in limitations:
                limitations.append(item)

        if _graph_relation_query(text):
            ev_result = graph.query_evidence_relationships(query_text=raw_goal)
            ev_lines = _format_evidence_relationships_for_owner(ev_result, label)
            explanation_lines.extend(ev_lines)
            for item in ev_result.limitations:
                if item not in limitations:
                    limitations.append(item)

    if GRAPH_AUTHORITY_LIMITATION not in limitations:
        limitations.append(GRAPH_AUTHORITY_LIMITATION)

    return {
        "checkpoint_label": label,
        "explanation_lines": tuple(explanation_lines),
        "limitations": tuple(limitations),
        "source_paths": tuple(source_paths),
    }


def _graph_relation_query(text: str) -> bool:
    if "relation" not in text:
        return False
    return any(
        marker in text for marker in ("file", "test", "tests", "evidence", "blocker")
    )


def _format_evidence_relationships_for_owner(
    result: KnowledgeGraphResult,
    label: str,
) -> list[str]:
    lines: list[str] = []
    evidence_labels: list[str] = []
    test_labels: list[str] = []
    file_labels: list[str] = []

    for node in result.nodes:
        if node.node_type == "test":
            test_labels.append(node.label)
        elif node.node_type == "evidence_source":
            evidence_labels.append(node.label)
        elif node.node_type in {"document", "file", "service"}:
            file_labels.append(node.label)

    if file_labels:
        lines.append(f"Graph file/service links ({label}): {', '.join(file_labels[:6])}")
    if test_labels:
        lines.append(f"Graph test links ({label}): {', '.join(test_labels[:6])}")
    if evidence_labels:
        lines.append(
            f"Graph evidence source links ({label}): {', '.join(evidence_labels[:6])}"
        )
    if not lines and result.nodes:
        labels = [node.label for node in result.nodes[:6]]
        lines.append(f"Graph evidence relations ({label}): {', '.join(labels)}")
    return lines


def graph_evidence_relevance_hints(
    query: str,
    chunks: dict[str, object],
    match_chunk_ids: list[str],
    *,
    repo_root: Path | str | None = None,
):
    """Graph relevance signals for reranker (signal only; not truth authority)."""
    from core.services.v4.evidence_reranker import GraphRelevanceHint

    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[3]
    graph = build_default_knowledge_graph(repo_root=root)
    hints: list[GraphRelevanceHint] = []
    normalized = _normalize_query_text(query)

    evidence_nodes = {
        node.label: node.node_id
        for node in graph._nodes.values()
        if node.node_type in {"evidence_source", "document", "test"}
    }

    for chunk_id in match_chunk_ids:
        chunk = chunks.get(chunk_id)
        if chunk is None:
            continue
        source_path = getattr(chunk, "source_path", None) or ""
        if not source_path:
            continue
        bonus = 0.0
        reason = "no_graph_link"
        if source_path in evidence_nodes:
            bonus = 0.85
            reason = f"graph_evidence_source:{source_path}"
        elif source_path == PROJECT_STATUS_RELATIVE:
            bonus = 1.0
            reason = "graph_source_of_truth_for:PROJECT_STATUS.md"
        elif "checkpoint" in normalized or "depend" in normalized:
            bonus = 0.4
            reason = f"graph_context_query_match:{source_path}"

        if bonus > 0:
            hints.append(
                GraphRelevanceHint(
                    chunk_id=chunk_id,
                    bonus=bonus,
                    reason=reason,
                )
            )
    return tuple(hints)


def enrich_plan_with_graph_context(
    plan: PlanDraft,
    verification: VerificationStrategy,
    intake,
    graph: LocalKnowledgeGraphStore,
) -> tuple[PlanDraft, VerificationStrategy]:
    raw = getattr(intake, "raw_input", "") or ""
    if not _graph_context_relevant(raw):
        return plan, verification

    label = _extract_checkpoint_label(raw.lower())
    result = (
        graph.query_dependency_chain(label=label)
        if label
        else graph.query(
            KnowledgeGraphQuery(
                schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
                query=raw,
                max_depth=4,
                provenance={"source": SERVICE_NAME, "mode": "planning_context"},
            )
        )
    )

    graph_notes = _format_graph_paths_for_owner(result)
    if not graph_notes:
        return plan, verification

    new_plan = PlanDraft.from_dict(
        {
            **plan.to_dict(),
            "goal_summary": (
                f"{plan.goal_summary} | Graph context (explanation only; "
                f"PROJECT_STATUS is authority): {graph_notes[0]}"
            ),
            "dependencies": list(plan.dependencies) + graph_notes,
            "memory_needs": list(plan.memory_needs) + ["knowledge_graph_explanation"],
        }
    )
    evidence_required = list(verification.evidence_required)
    if "knowledge_graph" not in evidence_required:
        evidence_required.append("knowledge_graph")
    new_verification = VerificationStrategy(
        intake_id=verification.intake_id,
        verification_approach=verification.verification_approach,
        evidence_required=evidence_required,
        checks=list(verification.checks),
    )
    return new_plan, new_verification


def _format_graph_paths_for_owner(result: KnowledgeGraphResult) -> list[str]:
    lines: list[str] = []
    for path in result.paths:
        if len(path) < 2:
            continue
        labels: list[str] = []
        for node_id in path:
            node = None
            for item in result.nodes:
                if item.node_id == node_id:
                    node = item
                    break
            if node is not None:
                labels.append(node.label)
        if labels:
            lines.append("depends_on: " + " -> ".join(labels))
    if not lines and result.nodes:
        labels = [node.label for node in result.nodes[:4]]
        lines.append("related_nodes: " + ", ".join(labels))
    return lines


def _graph_context_relevant(raw: str) -> bool:
    text = raw.lower()
    return any(
        marker in text
        for marker in (
            "depend",
            "dependency",
            "block",
            "graph",
            "knowledge graph",
            "checkpoint",
            "l9",
            "l8",
            "l10",
        )
    )


def _document_node(relative_path: str, *, freshness: str) -> KnowledgeGraphNode:
    return KnowledgeGraphNode(
        schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
        record_version=1,
        node_id=f"document:{relative_path}",
        node_type="document",
        label=relative_path,
        attributes={"role": "status_and_checkpoint_truth"},
        source_ids=(relative_path,),
        confidence=0.95 if freshness == "current" else 0.4,
        current_or_historical=freshness,
        provenance={"seeded_by": SERVICE_NAME},
    )


def _parse_checkpoint_rows(text: str) -> list[tuple[str, str, str]]:
    rows: list[tuple[str, str, str]] = []
    for match in CHECKPOINT_ROW_PATTERN.finditer(text):
        label = match.group(1).strip()
        commit = (match.group(2) or "").strip().strip("`").strip()
        status = match.group(3).strip()
        if not label.upper().startswith("L"):
            continue
        rows.append((label, commit, status))
    return rows


def _parse_blocker_rows(text: str) -> list[tuple[str, str]]:
    section_match = re.search(r"## 5\. Blockers\s*(.*?)(?:\n## |\Z)", text, re.DOTALL)
    if section_match is None:
        return []
    section = section_match.group(1)
    rows: list[tuple[str, str]] = []
    for line in section.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.split("|") if cell.strip()]
        if len(cells) < 2 or cells[0].lower() == "blocker":
            continue
        label = cells[0].strip("*")
        detail = cells[1]
        rows.append((label, detail))
    return rows


def _checkpoint_order_from_repo(repo_root: Path) -> list[str]:
    order: list[str] = []
    status_path = repo_root / PROJECT_STATUS_RELATIVE
    if status_path.is_file():
        work_path = status_path.read_text(encoding="utf-8")
        for left, right in WORK_PATH_PATTERN.findall(work_path):
            for value in (left, right):
                label = f"L{value}"
                if label not in order:
                    order.append(label)

    roadmap_path = repo_root / ROADMAP_RELATIVE
    if roadmap_path.is_file():
        roadmap_text = roadmap_path.read_text(encoding="utf-8")
        for value in ROADMAP_CHECKPOINT_PATTERN.findall(roadmap_text):
            label = f"L{value}"
            if label not in order:
                order.append(label)

    if "L8" in order and "L9" in order:
        return order
    return ["L6", "L7", "L8", "L9", "L10"]


def _next_incomplete_checkpoint_label(graph: LocalKnowledgeGraphStore) -> str | None:
    for node in sorted(graph._nodes.values(), key=lambda item: item.label):
        if node.node_type != "checkpoint":
            continue
        status_text = str(node.attributes.get("status_text", "")).lower()
        if "next" in status_text or "not started" in status_text:
            return node.label
    return None


def _checkpoint_node_id(label: str) -> str:
    return f"checkpoint:{label.strip().upper()}"


def _blocker_node_id(label: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", label.strip().lower()).strip("_")
    return f"blocker:{slug}"


def _edge_id(edge_type: str, source_id: str, target_id: str) -> str:
    return f"edge:{edge_type}:{source_id}:{target_id}"


def _normalize_query_text(text: str) -> str:
    return " ".join(text.strip().lower().split())


def _extract_checkpoint_label(text: str) -> str | None:
    match = CHECKPOINT_LABEL_PATTERN.search(text)
    if match is None:
        return None
    return f"L{match.group(1)}"


def _has_cycle(start: str, graph: dict[str, list[str]]) -> bool:
    visited: set[str] = set()
    stack: set[str] = set()

    def visit(node_id: str) -> bool:
        if node_id in stack:
            return True
        if node_id in visited:
            return False
        visited.add(node_id)
        stack.add(node_id)
        for neighbor in graph.get(node_id, []):
            if visit(neighbor):
                return True
        stack.remove(node_id)
        return False

    return visit(start)
