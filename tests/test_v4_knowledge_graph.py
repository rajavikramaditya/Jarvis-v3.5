import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import core.services.v4.knowledge_graph as knowledge_graph_module
import core.services.v4.planning_service as planning_service_module

from core.contracts.v4.knowledge_graph import (
    KNOWLEDGE_GRAPH_SCHEMA_VERSION,
    KnowledgeGraphEdge,
    KnowledgeGraphNode,
    KnowledgeGraphQuery,
)
from core.contracts.v4.reasoning import PlanDraft, VerificationStrategy
from core.services.v4.evidence_index import LocalEvidenceIndex
from core.services.v4.knowledge_graph import (
    GRAPH_AUTHORITY_LIMITATION,
    LocalKnowledgeGraphStore,
    build_default_knowledge_graph,
    build_graph_dependency_bundle,
    enrich_plan_with_graph_context,
    seed_knowledge_graph_from_repo,
)
from core.services.v4.semantic_intake import resolve_evidence_answer_goal_type
from core.services.v4.planning_service import PlanningService
from core.services.v4.semantic_lesson_store import SemanticLessonStore
from core.services.v4.status_aggregator import aggregate_status_facts


class KnowledgeGraphTests(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(__file__).resolve().parents[1]
        self.graph = LocalKnowledgeGraphStore(repo_root=self.repo_root)

    def _sample_node(self, *, node_type: str, label: str, node_id: str | None = None) -> KnowledgeGraphNode:
        return KnowledgeGraphNode(
            schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            record_version=1,
            node_id=node_id or f"{node_type}:{label}",
            node_type=node_type,
            label=label,
            attributes={},
            source_ids=("test_source",),
            confidence=0.8,
            current_or_historical="current",
            provenance={"source": "unit_test"},
        )

    def _write_l9_fixture_repo(self, root: Path) -> None:
        status = root / "PROJECT_STATUS.md"
        status.write_text(
            "\n".join(
                [
                    "# PROJECT_STATUS",
                    "",
                    "| **L8** | `abc` | Complete |",
                    "| **L9** | — | **Next** — Graph Memory |",
                    "",
                    "## 5. Blockers",
                    "",
                    "| Blocker | Detail |",
                    "| Owner release acceptance | Pending |",
                    "",
                    "## 6. Current Active Work Path",
                    "",
                    "```",
                    "L8 → L9 → L10",
                    "```",
                ]
            ),
            encoding="utf-8",
        )
        (root / "docs/master").mkdir(parents=True)
        (root / "docs/master/JARVIS_MASTER_ROADMAP.md").write_text(
            "→ L8\n→ L9\n→ L10\n",
            encoding="utf-8",
        )

    def _build_l9_fixture_graph(self, root: Path) -> LocalKnowledgeGraphStore:
        graph = LocalKnowledgeGraphStore(repo_root=root)
        seed_knowledge_graph_from_repo(
            graph,
            repo_root=root,
            evidence_index=LocalEvidenceIndex(repo_root=root),
        )
        return graph

    def _sample_edge(
        self,
        *,
        edge_type: str,
        source_id: str,
        target_id: str,
        historical: str = "current",
    ) -> KnowledgeGraphEdge:
        return KnowledgeGraphEdge(
            schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            record_version=1,
            edge_id=f"edge:{edge_type}:{source_id}:{target_id}",
            source_node_id=source_id,
            target_node_id=target_id,
            edge_type=edge_type,
            attributes={},
            confidence=0.75,
            current_or_historical=historical,
            provenance={"source": "unit_test"},
        )

    def test_add_core_node_types(self):
        for node_type, label in (
            ("checkpoint", "L9"),
            ("file", "core/services/v4/knowledge_graph.py"),
            ("test", "tests/test_v4_knowledge_graph.py"),
            ("capability", "graph_memory"),
            ("blocker", "owner_manual_acceptance"),
            ("evidence_source", "PROJECT_STATUS.md"),
        ):
            node = self._sample_node(node_type=node_type, label=label)
            self.graph.add_node(node)
            self.assertIsNotNone(self.graph.get_node(node.node_id))

    def test_add_allowed_edge_types(self):
        nodes = {
            "checkpoint:L9": self._sample_node(node_type="checkpoint", label="L9", node_id="checkpoint:L9"),
            "checkpoint:L8": self._sample_node(node_type="checkpoint", label="L8", node_id="checkpoint:L8"),
            "blocker:owner": self._sample_node(node_type="blocker", label="owner", node_id="blocker:owner"),
            "test:unit": self._sample_node(node_type="test", label="unit", node_id="test:unit"),
            "evidence:status": self._sample_node(
                node_type="evidence_source",
                label="status",
                node_id="evidence:status",
            ),
        }
        for node in nodes.values():
            self.graph.add_node(node)

        for edge_type, source_id, target_id in (
            ("depends_on", "checkpoint:L9", "checkpoint:L8"),
            ("implemented_by", "checkpoint:L9", "file:kg"),
            ("tested_by", "checkpoint:L9", "test:unit"),
            ("blocked_by", "checkpoint:L9", "blocker:owner"),
            ("supersedes", "checkpoint:L9", "checkpoint:L8"),
            ("source_of_truth_for", "evidence:status", "checkpoint:L9"),
            ("historical_reference_to", "checkpoint:L8", "checkpoint:L9"),
            ("uses_provider", "checkpoint:L9", "provider:fake"),
            ("uses_embedding", "checkpoint:L9", "service:embed"),
            ("requires_approval", "checkpoint:L9", "blocker:owner"),
            ("verified_by", "evidence:status", "test:unit"),
        ):
            if edge_type in {"implemented_by", "uses_provider", "uses_embedding"}:
                extra = self._sample_node(
                    node_type="file" if edge_type == "implemented_by" else "provider",
                    label=target_id.split(":")[-1],
                    node_id=target_id,
                )
                self.graph.add_node(extra)
            edge = self._sample_edge(
                edge_type=edge_type,
                source_id=source_id,
                target_id=target_id,
            )
            self.graph.add_edge(edge)
            self.assertIsNotNone(self.graph.get_edge(edge.edge_id))

    def test_dependency_chain_query(self):
        l8 = self._sample_node(node_type="checkpoint", label="L8", node_id="checkpoint:L8")
        l9 = self._sample_node(node_type="checkpoint", label="L9", node_id="checkpoint:L9")
        self.graph.add_node(l8)
        self.graph.add_node(l9)
        self.graph.add_edge(
            self._sample_edge(
                edge_type="depends_on",
                source_id="checkpoint:L9",
                target_id="checkpoint:L8",
            )
        )
        result = self.graph.query_dependency_chain(label="L9")
        self.assertEqual(result.schema_version, KNOWLEDGE_GRAPH_SCHEMA_VERSION)
        self.assertTrue(result.provenance)
        self.assertTrue(any(len(path) > 1 for path in result.paths))

    def test_blocker_chain_query(self):
        l9 = self._sample_node(node_type="checkpoint", label="L9", node_id="checkpoint:L9")
        blocker = self._sample_node(node_type="blocker", label="owner acceptance", node_id="blocker:owner")
        self.graph.add_node(l9)
        self.graph.add_node(blocker)
        self.graph.add_edge(
            self._sample_edge(
                edge_type="blocked_by",
                source_id="checkpoint:L9",
                target_id="blocker:owner",
            )
        )
        result = self.graph.query_blocker_chain(label="L9")
        self.assertTrue(result.provenance)
        self.assertTrue(any(node.node_type == "blocker" for node in result.nodes))

    def test_conflict_detection_surfaces(self):
        first = self._sample_node(node_type="checkpoint", label="L9", node_id="checkpoint:L9:a")
        second = self._sample_node(node_type="checkpoint", label="L9", node_id="checkpoint:L9:b")
        self.graph.add_node(first)
        self.graph.add_node(second)
        conflicts = self.graph.detect_conflicts()
        self.assertTrue(conflicts)
        result = self.graph.query_conflict_paths(query_text="conflicts")
        self.assertTrue(result.conflicts)

    def test_result_includes_schema_and_provenance(self):
        node = self._sample_node(node_type="checkpoint", label="L9", node_id="checkpoint:L9")
        self.graph.add_node(node)
        query = KnowledgeGraphQuery(
            schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            query="L9 dependencies",
            max_depth=3,
            provenance={"source": "unit_test"},
        )
        result = self.graph.query(query)
        self.assertEqual(result.schema_version, KNOWLEDGE_GRAPH_SCHEMA_VERSION)
        self.assertIn("source", result.provenance)

    def test_jsonl_persistence_includes_schema_record_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "v4_knowledge_graph.jsonl"
            graph = LocalKnowledgeGraphStore(jsonl_path=path, repo_root=self.repo_root)
            node = self._sample_node(node_type="checkpoint", label="L9", node_id="checkpoint:L9")
            graph.add_node(node)
            self.assertTrue(path.is_file())
            payload = json.loads(path.read_text(encoding="utf-8").strip())
            self.assertEqual(payload["schema_version"], KNOWLEDGE_GRAPH_SCHEMA_VERSION)
            self.assertEqual(payload["record_version"], 1)
            self.assertIn("provenance", payload)

    def test_historical_nodes_marked_lower_priority(self):
        current = self._sample_node(
            node_type="checkpoint",
            label="L8",
            node_id="checkpoint:L8:current",
        )
        historical = KnowledgeGraphNode(
            schema_version=KNOWLEDGE_GRAPH_SCHEMA_VERSION,
            record_version=1,
            node_id="checkpoint:L8:historical",
            node_type="checkpoint",
            label="L8",
            attributes={},
            source_ids=("historical_doc",),
            confidence=0.8,
            current_or_historical="historical",
            provenance={"source": "unit_test"},
        )
        self.graph.add_node(current)
        self.graph.add_node(historical)
        ordered = self.graph.find_nodes_by_label("L8")
        self.assertEqual(ordered[0].current_or_historical, "current")

    def test_graph_does_not_override_project_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_l9_fixture_repo(root)
            graph = self._build_l9_fixture_graph(root)
            l9 = graph.find_nodes_by_label("L9")
            self.assertTrue(l9)
            self.assertFalse(l9[0].attributes.get("completion_claimed_by_graph"))
            result = graph.query_dependency_chain(label="L9")
            self.assertIn(GRAPH_AUTHORITY_LIMITATION, result.limitations)

    def test_planning_service_consumes_graph_without_roadmap_authority(self):
        goal = (
            "Jarvis, mere project ka next best step batao aur "
            "L9 dependencies explain karo."
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_l9_fixture_repo(root)
            fixture_graph = self._build_l9_fixture_graph(root)
            knowledge_graph_module._DEFAULT_GRAPH_CACHE.clear()
            reasoning_context = PlanningService(provider=None).memory_reasoning.evaluate(goal)
            with patch.object(
                planning_service_module,
                "build_default_knowledge_graph",
                return_value=fixture_graph,
            ), patch.object(
                knowledge_graph_module,
                "build_default_knowledge_graph",
                return_value=fixture_graph,
            ), patch.object(
                PlanningService,
                "_provider_plan",
                return_value=None,
            ):
                result = PlanningService(provider=None).plan_from_context(reasoning_context)
            self.assertEqual(result.status, "ready")
            self.assertIsNotNone(result.plan)
            combined = " ".join(result.plan.dependencies + [result.plan.goal_summary])
            self.assertTrue(
                "Graph context" in combined
                or "depends_on" in combined
                or "knowledge_graph_explanation" in result.plan.memory_needs,
                combined,
            )
            self.assertNotIn(
                "next allowed checkpoint is L10 because graph says so",
                combined.lower(),
            )
            knowledge_graph_module._DEFAULT_GRAPH_CACHE.clear()

    def test_status_aggregator_exposes_graph_context(self):
        bundle = aggregate_status_facts(repo_root=self.repo_root)
        combined = " ".join(bundle.limitations)
        self.assertIn("Knowledge graph", combined)
        self.assertTrue(any("knowledge_graph" in path for path in bundle.source_paths))

    def test_no_graph_db_network_or_provider_required(self):
        graph = LocalKnowledgeGraphStore(repo_root=self.repo_root)
        self.assertIsInstance(graph, LocalKnowledgeGraphStore)
        module_path = Path(__file__).resolve().parents[1] / "core/services/v4/knowledge_graph.py"
        text = module_path.read_text(encoding="utf-8").lower()
        self.assertNotIn("neo4j", text)
        self.assertNotIn("networkx", text)
        self.assertNotIn("requests", text)

    def test_seed_from_repo_and_evidence_emit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            status = root / "PROJECT_STATUS.md"
            status.write_text(
                "\n".join(
                    [
                        "# PROJECT_STATUS",
                        "",
                        "| **L8** | `abc` | Complete |",
                        "| **L9** | — | **Next** — Graph Memory |",
                        "",
                        "## 5. Blockers",
                        "",
                        "| Blocker | Detail |",
                        "| Owner manual acceptance | Pending |",
                        "",
                        "## 6. Current Active Work Path",
                        "",
                        "```",
                        "L8 → L9 → L10",
                        "```",
                    ]
                ),
                encoding="utf-8",
            )
            (root / "docs/master").mkdir(parents=True)
            (root / "docs/master/JARVIS_MASTER_ROADMAP.md").write_text(
                "→ L8\n→ L9\n→ L10\n",
                encoding="utf-8",
            )
            graph = LocalKnowledgeGraphStore(repo_root=root)
            seed_knowledge_graph_from_repo(
                graph,
                repo_root=root,
                evidence_index=LocalEvidenceIndex(repo_root=root),
            )
            dep = graph.query_dependency_chain(label="L9")
            self.assertTrue(dep.paths)
            block = graph.query_blocker_chain(label="L9")
            self.assertTrue(any(node.node_type == "blocker" for node in block.nodes))

    def test_lesson_store_links_lessons_to_graph(self):
        store = SemanticLessonStore()
        lesson = store.create_lesson(
            input_examples=["remember this"],
            meaning_summary="test lesson",
            source_type="owner_correction",
            source_id="corr-graph-test",
            owner_confirmed=True,
            provenance={"test": "graph_link"},
        )
        graph = LocalKnowledgeGraphStore(repo_root=self.repo_root)
        created = store.link_lessons_to_graph(graph)
        self.assertIn(f"lesson:{lesson.lesson_id}", created)

    def test_plan_enrichment_keeps_project_status_authority(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_l9_fixture_repo(root)
            graph = self._build_l9_fixture_graph(root)
            plan = PlanDraft.from_dict(
                {
                    "goal_summary": "Explain L9 dependencies",
                    "success_criteria": ["Use repository evidence"],
                    "verification_approach": "Read PROJECT_STATUS.md",
                }
            )
            verification = VerificationStrategy(
                intake_id="intake-1",
                verification_approach="Read PROJECT_STATUS.md",
                evidence_required=["PROJECT_STATUS.md"],
                checks=["status_check"],
            )

            class _Intake:
                raw_input = "Mere project me L9 kis cheez par depend karta hai?"

            enriched_plan, _ = enrich_plan_with_graph_context(plan, verification, _Intake(), graph)
            self.assertIn("PROJECT_STATUS is authority", enriched_plan.goal_summary)

    def test_build_graph_dependency_bundle_from_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_l9_fixture_repo(root)
            bundle = build_graph_dependency_bundle(
                "Mere project me L9 kis cheez par depend karta hai?",
                repo_root=root,
            )
            self.assertEqual(bundle["checkpoint_label"], "L9")
            lines = bundle["explanation_lines"]
            self.assertTrue(lines)
            self.assertIn(GRAPH_AUTHORITY_LIMITATION, bundle["limitations"])
            combined = " ".join(lines)
            self.assertIn("depends_on", combined)

    def test_semantic_intake_routes_dependency_question_to_status(self):
        goal_type = resolve_evidence_answer_goal_type(
            "Mere project me L9 kis cheez par depend karta hai?",
        )
        self.assertEqual(goal_type, "status_request")

    def test_graph_dependency_bundle_has_no_hardcoded_answer_table(self):
        source = Path(__file__).resolve().parents[1] / "core" / "services" / "v4" / "knowledge_graph.py"
        text = source.read_text(encoding="utf-8")
        self.assertNotIn("_HARDCODED_DEPENDENCY", text)
        self.assertNotIn("L9 depends on L8", text)


if __name__ == "__main__":
    unittest.main()
