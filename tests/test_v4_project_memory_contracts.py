# JARVIS v4 - PROJECT MEMORY OS CONTRACT TESTS (Stage 2E S2E-M2)

from __future__ import annotations

import ast
import importlib
import json
import unittest
from pathlib import Path

from core.contracts.v4.project_memory import (
    PROJECT_MEMORY_SCHEMA_VERSION,
    CheckpointMemoryRecord,
    ConflictMarker,
    NegativeMemoryMarkers,
    OwnerDecisionRecord,
    ProjectMemoryAuthoritySource,
    ProjectMemoryLifecycle,
    ProjectMemoryProvenance,
    ProjectMemoryRecord,
    ProjectMemorySalience,
    ProjectMemoryScope,
    ProjectMemoryUncertainty,
    RelationshipLinks,
    RepoEvidenceRecord,
    StaleMarker,
    TestEvidenceRecord,
    authority_rank,
    project_memory_json_dumps,
    validate_project_memory_record,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = REPO_ROOT / "core" / "contracts" / "v4" / "project_memory.py"
TIMESTAMP = "2026-06-14T12:00:00+00:00"


def _provenance(
    *,
    authority_source: ProjectMemoryAuthoritySource = ProjectMemoryAuthoritySource.project_status,
) -> ProjectMemoryProvenance:
    return ProjectMemoryProvenance(
        schema_version=PROJECT_MEMORY_SCHEMA_VERSION,
        authority_source=authority_source,
        created_at=TIMESTAMP,
        created_by="project_memory_contract_test",
        observed_at=TIMESTAMP,
        source_timestamp=TIMESTAMP,
        evidence_refs=("evidence:fixture",),
    )


def _relationships(**kwargs) -> RelationshipLinks:
    return RelationshipLinks(**kwargs)


def _negative_markers(**kwargs) -> NegativeMemoryMarkers:
    return NegativeMemoryMarkers(**kwargs)


def _common_fields(
    *,
    authority_source: ProjectMemoryAuthoritySource = ProjectMemoryAuthoritySource.project_status,
    uncertainty: ProjectMemoryUncertainty = ProjectMemoryUncertainty.likely,
    lifecycle: ProjectMemoryLifecycle = ProjectMemoryLifecycle.created,
    current_truth: bool = False,
) -> dict:
    return {
        "schema_version": PROJECT_MEMORY_SCHEMA_VERSION,
        "record_version": "1",
        "record_id": "pm-fixture-001",
        "created_at": TIMESTAMP,
        "updated_at": TIMESTAMP,
        "provenance": _provenance(authority_source=authority_source),
        "scope": ProjectMemoryScope.project,
        "authority_source": authority_source,
        "confidence_score": 0.8,
        "uncertainty": uncertainty,
        "lifecycle": lifecycle,
        "current_truth": current_truth,
        "is_stale": False,
        "salience": ProjectMemorySalience.normal,
        "relationships": _relationships(),
        "negative_markers": _negative_markers(),
    }


class ProjectMemoryContractTests(unittest.TestCase):
    def test_contract_file_has_no_import_time_side_effects(self):
        source = CONTRACT_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                self.fail("contract_must_not_execute_calls_at_import_time")

    def test_schema_version_and_provenance_required(self):
        with self.assertRaises(ValueError):
            ProjectMemoryProvenance(
                schema_version="9.9",
                authority_source=ProjectMemoryAuthoritySource.repo_evidence,
                created_at=TIMESTAMP,
                created_by="test",
                observed_at=TIMESTAMP,
            )
        fields = _common_fields()
        fields["provenance"] = "not-provenance"
        with self.assertRaises(ValueError):
            ProjectMemoryRecord(
                **fields,
                record_type="project_fact",
                content_summary="summary",
            )

    def test_scope_authority_uncertainty_lifecycle_salience_enums_exist(self):
        self.assertEqual(ProjectMemoryScope.project.value, "project")
        self.assertEqual(ProjectMemoryAuthoritySource.test_output.value, "test_output")
        self.assertEqual(ProjectMemoryUncertainty.confirmed.value, "confirmed")
        self.assertEqual(ProjectMemoryLifecycle.superseded.value, "superseded")
        self.assertEqual(ProjectMemorySalience.critical.value, "critical")

    def test_project_memory_record_links_checkpoint_commit_test_decision(self):
        fields = _common_fields(authority_source=ProjectMemoryAuthoritySource.repo_evidence)
        fields["relationships"] = _relationships(
            related_checkpoint="S2E-M2",
            related_commit="9e4e004",
            related_test="tests.test_v4_project_memory_contracts",
            related_decision="owner-decision-001",
        )
        record = ProjectMemoryRecord(
            **fields,
            record_type="project_fact",
            content_summary="Project fact with links",
            repo_path="PROJECT_STATUS.md",
            commit_hash="9e4e004",
            test_run_id="discover-f6",
            test_command="python -m unittest discover -s tests -p test_*.py",
            owner_decision_id="owner-decision-001",
        )
        self.assertEqual(record.relationships.related_checkpoint, "S2E-M2")
        self.assertEqual(record.relationships.related_commit, "9e4e004")
        self.assertEqual(record.test_command, "python -m unittest discover -s tests -p test_*.py")

    def test_checkpoint_memory_record_stores_checkpoint_state_and_timestamps(self):
        record = CheckpointMemoryRecord(
            **_common_fields(),
            checkpoint_id="S2E-M2",
            checkpoint_name="Project Memory OS Minimal Contracts",
            stage_id="Stage-2E",
            checkpoint_status="complete",
            exit_criteria_refs=("contracts validated", "no runtime wiring"),
            checkpoint_completed_at=TIMESTAMP,
            checkpoint_accepted_at=None,
            source_timestamp=TIMESTAMP,
        )
        self.assertEqual(record.checkpoint_id, "S2E-M2")
        self.assertEqual(record.checkpoint_completed_at, TIMESTAMP)

    def test_owner_decision_record_authorizes_or_rejects_checkpoint(self):
        authorize = OwnerDecisionRecord(
            **_common_fields(
                authority_source=ProjectMemoryAuthoritySource.owner_statement,
                uncertainty=ProjectMemoryUncertainty.confirmed,
                lifecycle=ProjectMemoryLifecycle.confirmed,
            ),
            owner_decision_id="decision-authorize-001",
            decision_summary="Owner authorizes S2E-M3 design work",
            authorizes_checkpoint="S2E-M3",
            owner_accepted_at=TIMESTAMP,
        )
        reject = OwnerDecisionRecord(
            **_common_fields(
                authority_source=ProjectMemoryAuthoritySource.owner_statement,
                uncertainty=ProjectMemoryUncertainty.confirmed,
                lifecycle=ProjectMemoryLifecycle.confirmed,
            ),
            owner_decision_id="decision-reject-001",
            decision_summary="Owner rejects release tag",
            rejects_checkpoint="v5.0.0-tag",
            owner_accepted_at=TIMESTAMP,
        )
        self.assertEqual(authorize.authorizes_checkpoint, "S2E-M3")
        self.assertEqual(reject.rejects_checkpoint, "v5.0.0-tag")

    def test_repo_evidence_record_stores_path_and_commit_hash(self):
        record = RepoEvidenceRecord(
            **_common_fields(authority_source=ProjectMemoryAuthoritySource.repo_evidence),
            repo_path="core/contracts/v4/project_memory.py",
            commit_hash="9e4e004",
            file_evidence_ref="git:show",
            branch_name="checkpoint-01-semantic-memory-foundation",
        )
        self.assertEqual(record.repo_path, "core/contracts/v4/project_memory.py")
        self.assertEqual(record.commit_hash, "9e4e004")

    def test_test_evidence_record_stores_command_result_and_output_ref(self):
        record = TestEvidenceRecord(
            **_common_fields(authority_source=ProjectMemoryAuthoritySource.test_output),
            test_run_id="f6-discover",
            test_result="pass",
            test_command="python -m unittest discover -s tests -p test_*.py",
            test_output_ref="discover:3394:0:0:1",
            pass_count=3394,
            fail_count=0,
            error_count=0,
            skip_count=1,
        )
        self.assertEqual(record.test_result, "pass")
        self.assertEqual(record.test_output_ref, "discover:3394:0:0:1")

    def test_conflict_marker_represents_conflict_without_resolution(self):
        marker = ConflictMarker(
            schema_version=PROJECT_MEMORY_SCHEMA_VERSION,
            record_version="1",
            record_id="conflict-001",
            created_at=TIMESTAMP,
            provenance=_provenance(authority_source=ProjectMemoryAuthoritySource.repo_evidence),
            conflict_type="docs_vs_repo",
            status="open",
            side_primary="PROJECT_STATUS HEAD cb57f98",
            side_secondary="git HEAD 9e4e004",
            detected_at=TIMESTAMP,
            related_record_ids=("pm-fixture-001",),
        )
        self.assertEqual(marker.status, "open")
        self.assertIsNone(marker.resolution_notes)

    def test_stale_marker_represents_stale_and_current_truth(self):
        marker = StaleMarker(
            schema_version=PROJECT_MEMORY_SCHEMA_VERSION,
            record_version="1",
            record_id="stale-001",
            created_at=TIMESTAMP,
            provenance=_provenance(),
            stale_reason="status_head_mismatch",
            stale_after=TIMESTAMP,
            last_verified_at=TIMESTAMP,
            current_truth=False,
            related_record_id="pm-fixture-001",
        )
        self.assertFalse(marker.current_truth)
        self.assertEqual(marker.stale_reason, "status_head_mismatch")

    def test_negative_memory_flags_represent_forbidden_actions(self):
        markers = _negative_markers(
            no_tag=True,
            no_release=True,
            no_bulk_import=True,
            no_phrase_table=True,
            no_checkpoint_skip=True,
            no_hidden_persistence=True,
            no_provider_truth=True,
            no_fake_test_claim=True,
        )
        self.assertEqual(
            markers.active_flags(),
            (
                "no_tag",
                "no_release",
                "no_bulk_import",
                "no_phrase_table",
                "no_checkpoint_skip",
                "no_hidden_persistence",
                "no_provider_truth",
                "no_fake_test_claim",
            ),
        )

    def test_low_authority_cannot_be_confirmed_project_truth(self):
        for source in (
            ProjectMemoryAuthoritySource.provider_output,
            ProjectMemoryAuthoritySource.tool_output,
            ProjectMemoryAuthoritySource.internet_source,
        ):
            with self.subTest(source=source.value):
                with self.assertRaises(ValueError):
                    ProjectMemoryRecord(
                        **_common_fields(
                            authority_source=source,
                            uncertainty=ProjectMemoryUncertainty.confirmed,
                            lifecycle=ProjectMemoryLifecycle.confirmed,
                            current_truth=True,
                        ),
                        record_type="project_fact",
                        content_summary="invalid confirmed provider truth",
                    )

    def test_repo_test_authority_ranks_above_docs(self):
        self.assertGreater(
            authority_rank(ProjectMemoryAuthoritySource.repo_evidence),
            authority_rank(ProjectMemoryAuthoritySource.project_status),
        )
        self.assertGreater(
            authority_rank(ProjectMemoryAuthoritySource.test_output),
            authority_rank(ProjectMemoryAuthoritySource.roadmap),
        )

    def test_temporal_fields_serialize(self):
        record = ProjectMemoryRecord(
            **_common_fields(),
            record_type="project_fact",
            content_summary="temporal coverage",
            source_timestamp=TIMESTAMP,
            checkpoint_completed_at=TIMESTAMP,
            checkpoint_accepted_at=TIMESTAMP,
            owner_accepted_at=TIMESTAMP,
            superseded_at=TIMESTAMP,
            archived_at=TIMESTAMP,
            stale_after=TIMESTAMP,
            expires_at=TIMESTAMP,
        )
        payload = record.to_dict()
        self.assertEqual(payload["source_timestamp"], TIMESTAMP)
        self.assertEqual(payload["expires_at"], TIMESTAMP)

    def test_records_are_json_serializable(self):
        record = ProjectMemoryRecord(
            **_common_fields(),
            record_type="project_fact",
            content_summary="json roundtrip",
        )
        encoded = project_memory_json_dumps(record)
        decoded = json.loads(encoded)
        restored = ProjectMemoryRecord.from_dict(decoded)
        self.assertEqual(restored.record_id, record.record_id)
        self.assertEqual(restored.provenance.authority_source, record.provenance.authority_source)

    def test_validate_project_memory_record_flags_session_and_stale_truth(self):
        session_fields = _common_fields(current_truth=True)
        session_fields["scope"] = ProjectMemoryScope.session
        session_record = ProjectMemoryRecord(
            **session_fields,
            record_type="project_fact",
            content_summary="session only",
        )
        stale_fields = _common_fields(current_truth=True)
        stale_fields["is_stale"] = True
        stale_record = ProjectMemoryRecord(
            **stale_fields,
            record_type="project_fact",
            content_summary="stale",
        )
        self.assertIn("session_scope_cannot_be_current_project_truth", validate_project_memory_record(session_record))
        self.assertIn("stale_record_cannot_be_current_truth", validate_project_memory_record(stale_record))

    def test_contract_imports_cleanly(self):
        module = importlib.import_module("core.contracts.v4.project_memory")
        self.assertEqual(module.PROJECT_MEMORY_SCHEMA_VERSION, "1.0")


if __name__ == "__main__":
    unittest.main()
