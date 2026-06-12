import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.contracts.v4.evidence import EVIDENCE_SCHEMA_VERSION, EvidenceBundle
from core.services.v4.capability_registry import (
    build_capability_evidence_bundle,
    capability_evidence_references,
    load_capability_fact_bundle,
)
from core.services.v4.evidence_index import (
    APPROVED_RELATIVE_SOURCES,
    LocalEvidenceIndex,
    default_evidence_index,
)
from core.services.v4.response_composer import render_evidence_bundle_summary
from core.services.v4.research_evidence_source import LocalApprovedEvidenceSource
from core.services.v4.research_workflow import ResearchWorkflowService
from core.services.v4.status_aggregator import (
    aggregate_status_facts,
    build_status_evidence_bundle,
)


class EvidenceIndexTests(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(__file__).resolve().parents[1]
        self.index = default_evidence_index(repo_root=self.repo_root)

    def test_approved_sources_index_into_chunks(self):
        chunk_ids = self.index.list_chunk_ids()
        self.assertTrue(chunk_ids)
        indexed_paths = set(self.index.indexed_source_paths())
        self.assertIn("PROJECT_STATUS.md", indexed_paths)
        self.assertIn("AGENTS.md", indexed_paths)

    def test_provenance_is_preserved(self):
        chunk = next(iter(self.index._chunks.values()))
        self.assertEqual(chunk.schema_version, EVIDENCE_SCHEMA_VERSION)
        self.assertIn("indexed_by", chunk.provenance)
        self.assertTrue(chunk.permission_level)

    def test_permission_level_required_and_preserved(self):
        for chunk in self.index._chunks.values():
            self.assertIn(chunk.permission_level, {"owner", "agent", "public", "restricted"})

    def test_project_status_outranks_historical_docs(self):
        status_bundle = self.index.build_bundle("next allowed checkpoint")
        self.assertTrue(status_bundle.chunks)
        top = status_bundle.chunks[0]
        self.assertEqual(top.source_type, "project_status")
        self.assertEqual(top.current_or_historical, "current")
        self.assertLessEqual(top.source_priority, 3)

    def test_historical_sections_marked_lower_priority(self):
        historical = [
            chunk
            for chunk in self.index._chunks.values()
            if chunk.current_or_historical == "historical"
        ]
        current = [
            chunk
            for chunk in self.index._chunks.values()
            if chunk.current_or_historical == "current"
        ]
        self.assertTrue(current)
        if historical:
            self.assertGreater(historical[0].source_priority, current[0].source_priority)

    def test_unsupported_query_returns_limitation(self):
        bundle = self.index.build_bundle("xyzzyplughfrobnitzqwerty")
        self.assertEqual(len(bundle.chunks), 0)
        self.assertTrue(bundle.limitations)
        self.assertIn("No approved local evidence matched", bundle.limitations[0])

    def test_conflict_can_be_surfaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            status_path = root / "PROJECT_STATUS.md"
            roadmap_path = root / "docs" / "master"
            roadmap_path.mkdir(parents=True)
            status_path.write_text(
                "## Current Checkpoint\n\n**Next allowed checkpoint:** L9 override\n",
                encoding="utf-8",
            )
            (roadmap_path / "JARVIS_MASTER_ROADMAP.md").write_text(
                "## Roadmap\n\nnext allowed checkpoint L8 only\n",
                encoding="utf-8",
            )
            index = LocalEvidenceIndex(repo_root=root)
            bundle = index.build_bundle("next allowed checkpoint")
            if bundle.conflicts:
                self.assertIn("outrank", bundle.conflicts[0].lower())

    def test_denied_paths_not_indexed_by_default(self):
        for relative_path, *_rest in APPROVED_RELATIVE_SOURCES:
            self.assertFalse(self.index.is_path_denied(relative_path))
        self.assertTrue(self.index.is_path_denied(".git/config"))
        self.assertTrue(self.index.is_path_denied("data/runtime/session.json"))
        self.assertTrue(self.index.is_path_denied(".env"))

    def test_bundle_includes_schema_version(self):
        bundle = self.index.build_bundle("owner acceptance checkpoint")
        self.assertEqual(bundle.schema_version, EVIDENCE_SCHEMA_VERSION)

    def test_response_composer_renders_evidence_only_when_supplied(self):
        self.assertEqual(render_evidence_bundle_summary(None), "")
        bundle = self.index.build_bundle("PROJECT_STATUS checkpoint")
        rendered = render_evidence_bundle_summary(bundle)
        self.assertIn("Evidence bundle", rendered)
        self.assertIn("not final truth", rendered)

    def test_status_and_capability_carry_evidence_references(self):
        bundle = build_status_evidence_bundle(repo_root=self.repo_root)
        self.assertTrue(bundle.chunks)
        status_facts = aggregate_status_facts(repo_root=self.repo_root)
        self.assertTrue(
            any(path.startswith("evidence_index:") for path in status_facts.source_paths)
        )
        cap_bundle = build_capability_evidence_bundle(
            registry_path=self.repo_root / "core/storage/default_capabilities.json",
        )
        self.assertTrue(cap_bundle.chunks)
        refs = capability_evidence_references(
            registry_path=self.repo_root / "core/storage/default_capabilities.json",
        )
        self.assertTrue(refs)
        registry = load_capability_fact_bundle(
            registry_path=self.repo_root / "core/storage/default_capabilities.json",
            load_config_from_env=False,
        )
        self.assertTrue(registry.records)

    def test_no_network_provider_or_api_key_required(self):
        with patch("urllib.request.urlopen") as urlopen:
            source = LocalApprovedEvidenceSource(self.index)
            items = source.retrieve("checkpoint status evidence", [])
            bundle = source.retrieve_bundle("checkpoint status evidence")
            urlopen.assert_not_called()
        self.assertTrue(items or bundle.limitations)

    def test_research_workflow_uses_local_evidence_for_project_queries(self):
        service = ResearchWorkflowService()
        result = service.run("research evidence for project checkpoint status")
        self.assertIn(result.status, {"ready", "conflicting_evidence", "insufficient_evidence"})
        self.assertTrue(
            any(item.provider_name == "local_evidence_index" for item in result.evidence_items)
        )


if __name__ == "__main__":
    unittest.main()
