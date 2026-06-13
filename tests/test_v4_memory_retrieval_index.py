# JARVIS v4 - MEMORY RETRIEVAL INDEX TESTS (Stage 2C S2C-M3)

from __future__ import annotations

import ast
import importlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.contracts.v4.memory_organization import (
    MEMORY_ORGANIZATION_SCHEMA_VERSION,
    ConfidenceLabel,
    InterpretationAuthority,
    InterpretationSource,
    MemoryLifecycleState,
    MemoryProvenance,
    MemoryRecord,
    MemorySourceType,
    MemoryType,
    MemoryUsePolicy,
    ObservationRecord,
    TeachingCandidate,
)
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.memory_retrieval_index import (
    RETRIEVAL_CANDIDATE_LABEL,
    ConfirmedMemoryRetrievalIndex,
    MemoryRetrievalQuery,
    memory_is_indexable,
)
from core.services.v4.semantic_intake import build_confirmed_memory_application
from core.services.v4.text_cli import process_v4_goal_text, reset_pipeline_observation_store

REPO_ROOT = Path(__file__).resolve().parents[1]
INDEX_PATH = REPO_ROOT / "core" / "services" / "v4" / "memory_retrieval_index.py"
FIXED_TIMESTAMP = "2026-06-13T00:00:00+00:00"
FIXED_TIMESTAMP_BETA = "2026-06-12T00:00:00+00:00"


def _provenance(
    *,
    source_type: MemorySourceType = MemorySourceType.owner_confirmation,
    created_at: str = FIXED_TIMESTAMP,
) -> MemoryProvenance:
    return MemoryProvenance(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        created_at=created_at,
        created_by="retrieval_index_test",
        evidence_refs=("evidence:fixture",),
    )


def _interpretation_source(
    *,
    source_type: MemorySourceType,
    authority: InterpretationAuthority | None = None,
    verified: bool = False,
) -> InterpretationSource:
    if authority is None:
        if source_type is MemorySourceType.baseline_reflex:
            authority = InterpretationAuthority.reflex_only
        elif source_type in {
            MemorySourceType.provider_teacher,
            MemorySourceType.local_model_suggestion,
        }:
            authority = InterpretationAuthority.advisory
        elif source_type is MemorySourceType.owner_confirmation:
            authority = InterpretationAuthority.authoritative
        else:
            authority = InterpretationAuthority.unknown
    return InterpretationSource(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        authority=authority,
        confidence=ConfidenceLabel.medium,
        learned=False,
        verified=verified,
        limitations=("mechanism_only",),
        provenance=_provenance(source_type=source_type),
    )


def _memory_record(
    memory_id: str,
    *,
    summary: str = "memory summary alpha",
    raw_content: str = "owner statement alpha",
    use_policy: MemoryUsePolicy = MemoryUsePolicy.may_suggest,
    lifecycle_state: MemoryLifecycleState = MemoryLifecycleState.confirmed,
    owner_confirmation_status: str = "confirmed",
    memory_type: MemoryType = MemoryType.semantic,
    confidence: ConfidenceLabel = ConfidenceLabel.medium,
    interpretation_sources: tuple[InterpretationSource, ...] | None = None,
    linked_memory_ids: tuple[str, ...] = (),
    provenance: MemoryProvenance | None = None,
) -> MemoryRecord:
    sources = interpretation_sources or (
        _interpretation_source(
            source_type=MemorySourceType.owner_confirmation,
            verified=True,
        ),
        _interpretation_source(source_type=MemorySourceType.owner_input),
    )
    return MemoryRecord(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        record_version="1",
        memory_id=memory_id,
        memory_type=memory_type,
        lifecycle_state=lifecycle_state,
        content_summary=summary,
        owner_confirmation_status=owner_confirmation_status,
        confidence=confidence,
        use_policy=use_policy,
        interpretation_sources=sources,
        linked_memory_ids=linked_memory_ids,
        provenance=provenance or _provenance(),
        raw_content=raw_content,
        source_event_id="application_request_alpha",
    )


class MemoryRetrievalIndexTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()

    def tearDown(self) -> None:
        reset_pipeline_observation_store()

    def test_index_accepts_confirmed_memory_record(self):
        record = _memory_record("mem-alpha-a")
        index = ConfirmedMemoryRetrievalIndex()
        self.assertTrue(index.add_memory(record))
        self.assertEqual(index.all_indexed_ids(), ("mem-alpha-a",))

    def test_result_includes_memory_id(self):
        record = _memory_record("mem-alpha-b")
        index = ConfirmedMemoryRetrievalIndex([record])
        results = index.search("memory summary alpha")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].memory_id, "mem-alpha-b")

    def test_result_includes_confidence(self):
        record = _memory_record("mem-alpha-c", confidence=ConfidenceLabel.strong)
        index = ConfirmedMemoryRetrievalIndex([record])
        self.assertEqual(index.search("alpha")[0].confidence, ConfidenceLabel.strong)

    def test_result_includes_use_policy(self):
        record = _memory_record("mem-alpha-d", use_policy=MemoryUsePolicy.may_route)
        index = ConfirmedMemoryRetrievalIndex([record])
        self.assertEqual(index.search("alpha")[0].use_policy, MemoryUsePolicy.may_route)

    def test_result_includes_provenance_source(self):
        record = _memory_record("mem-alpha-e")
        index = ConfirmedMemoryRetrievalIndex([record])
        self.assertEqual(
            index.search("alpha")[0].provenance_source_type,
            MemorySourceType.owner_confirmation,
        )

    def test_result_includes_content_summary(self):
        record = _memory_record("mem-alpha-f", summary="memory summary alpha")
        index = ConfirmedMemoryRetrievalIndex([record])
        self.assertEqual(index.search("alpha")[0].content_summary, "memory summary alpha")

    def test_result_does_not_expose_raw_content(self):
        record = _memory_record(
            "mem-alpha-g",
            raw_content="owner statement alpha",
        )
        index = ConfirmedMemoryRetrievalIndex([record])
        result = index.search("alpha")[0]
        self.assertNotIn("owner statement alpha", repr(result))
        self.assertEqual(result.content_summary, "memory summary alpha")

    def test_lexical_overlap_ranks_relevant_memory_higher(self):
        alpha = _memory_record("mem-alpha-h", summary="memory summary alpha")
        beta = _memory_record(
            "mem-beta-h",
            summary="memory summary beta",
            provenance=_provenance(created_at=FIXED_TIMESTAMP_BETA),
        )
        index = ConfirmedMemoryRetrievalIndex([alpha, beta])
        results = index.search("alpha summary")
        self.assertEqual(results[0].memory_id, "mem-alpha-h")
        self.assertGreater(results[0].score, results[1].score)

    def test_memory_type_filter_works(self):
        semantic = _memory_record("mem-semantic", memory_type=MemoryType.semantic)
        preference = _memory_record(
            "mem-preference",
            memory_type=MemoryType.preference,
            summary="memory summary beta",
        )
        index = ConfirmedMemoryRetrievalIndex([semantic, preference])
        results = index.search(MemoryRetrievalQuery(query_text="", memory_type=MemoryType.semantic))
        self.assertEqual([item.memory_id for item in results], ["mem-semantic"])

    def test_use_policy_filter_works(self):
        suggest = _memory_record("mem-suggest", use_policy=MemoryUsePolicy.may_suggest)
        route = _memory_record(
            "mem-route",
            use_policy=MemoryUsePolicy.may_route,
            summary="memory summary beta",
        )
        index = ConfirmedMemoryRetrievalIndex([suggest, route])
        results = index.search(
            MemoryRetrievalQuery(query_text="", requested_use=MemoryUsePolicy.may_route)
        )
        self.assertEqual([item.memory_id for item in results], ["mem-route"])

    def test_max_results_works(self):
        records = [
            _memory_record(f"mem-max-{index}", summary=f"memory summary item {index}")
            for index in range(3)
        ]
        index = ConfirmedMemoryRetrievalIndex(records)
        results = index.search(MemoryRetrievalQuery(query_text="", max_results=2))
        self.assertEqual(len(results), 2)

    def test_ranking_deterministic_across_repeated_calls(self):
        records = [
            _memory_record("mem-det-a", summary="memory summary alpha"),
            _memory_record("mem-det-b", summary="memory summary beta"),
        ]
        index = ConfirmedMemoryRetrievalIndex(records)
        first = index.search("alpha")
        second = index.search("alpha")
        self.assertEqual(first, second)

    def test_stable_tie_breaker_by_memory_id(self):
        alpha = _memory_record("mem-z-last", summary="memory summary shared")
        beta = _memory_record("mem-a-first", summary="memory summary shared")
        index = ConfirmedMemoryRetrievalIndex([alpha, beta])
        results = index.search("shared")
        self.assertEqual(results[0].memory_id, "mem-a-first")
        self.assertEqual(results[1].memory_id, "mem-z-last")

    def test_unconfirmed_memory_excluded(self):
        record = _memory_record(
            "mem-unconfirmed",
            owner_confirmation_status="pending",
            lifecycle_state=MemoryLifecycleState.pending_confirmation,
        )
        index = ConfirmedMemoryRetrievalIndex()
        self.assertFalse(index.add_memory(record))
        self.assertEqual(index.search("alpha"), ())

    def test_rejected_memory_excluded(self):
        record = _memory_record(
            "mem-rejected",
            lifecycle_state=MemoryLifecycleState.rejected,
        )
        index = ConfirmedMemoryRetrievalIndex()
        self.assertFalse(index.add_memory(record))

    def test_superseded_memory_excluded(self):
        record = _memory_record(
            "mem-superseded",
            lifecycle_state=MemoryLifecycleState.superseded,
        )
        index = ConfirmedMemoryRetrievalIndex()
        self.assertFalse(index.add_memory(record))

    def test_archived_memory_excluded(self):
        record = _memory_record(
            "mem-archived",
            lifecycle_state=MemoryLifecycleState.archived,
        )
        index = ConfirmedMemoryRetrievalIndex()
        self.assertFalse(index.add_memory(record))

    def test_expired_memory_excluded(self):
        record = _memory_record(
            "mem-expired",
            lifecycle_state=MemoryLifecycleState.expired,
        )
        index = ConfirmedMemoryRetrievalIndex()
        self.assertFalse(index.add_memory(record))

    def test_blocked_use_policy_excluded(self):
        record = _memory_record(
            "mem-blocked",
            use_policy=MemoryUsePolicy.blocked,
        )
        index = ConfirmedMemoryRetrievalIndex()
        self.assertFalse(index.add_memory(record))

    def test_approval_required_policy_not_returned_as_active_normal_candidate(self):
        record = _memory_record(
            "mem-approval",
            use_policy=MemoryUsePolicy.approval_required,
        )
        index = ConfirmedMemoryRetrievalIndex()
        self.assertFalse(index.add_memory(record))
        self.assertEqual(index.search("alpha"), ())

    def test_baseline_reflex_only_memory_excluded(self):
        record = _memory_record(
            "mem-reflex",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.baseline_reflex),
            ),
        )
        indexable, reason = memory_is_indexable(record)
        self.assertFalse(indexable)
        self.assertEqual(reason, "baseline_reflex_only_excluded")

    def test_provider_teacher_only_memory_excluded(self):
        record = _memory_record(
            "mem-provider",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.provider_teacher),
            ),
        )
        indexable, reason = memory_is_indexable(record)
        self.assertFalse(indexable)
        self.assertEqual(reason, "provider_teacher_only_excluded")

    def test_local_model_suggestion_only_memory_excluded(self):
        record = _memory_record(
            "mem-local-model",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.local_model_suggestion),
            ),
        )
        indexable, reason = memory_is_indexable(record)
        self.assertFalse(indexable)
        self.assertEqual(reason, "local_model_suggestion_only_excluded")

    def test_observation_record_cannot_be_indexed(self):
        observation = ObservationRecord(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version="1",
            observation_id="obs-alpha",
            raw_input="application request alpha",
            context="test",
            observed_at=FIXED_TIMESTAMP,
            input_channel="test",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.system_observation),
            ),
            candidate_memory_ids=(),
            provenance=_provenance(source_type=MemorySourceType.system_observation),
        )
        index = ConfirmedMemoryRetrievalIndex()
        with self.assertRaises(TypeError):
            index.add_memory(observation)  # type: ignore[arg-type]

    def test_teaching_candidate_cannot_be_indexed(self):
        candidate = TeachingCandidate(
            schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
            record_version="1",
            candidate_id="cand-alpha",
            proposed_memory_type=MemoryType.semantic,
            proposed_content_summary="memory summary alpha",
            proposed_use_policy=MemoryUsePolicy.needs_confirmation,
            owner_statement="owner statement alpha",
            status="pending",
            confidence=ConfidenceLabel.unknown,
            limitations=("pending_confirmation",),
            provenance=_provenance(source_type=MemorySourceType.owner_input),
        )
        index = ConfirmedMemoryRetrievalIndex()
        with self.assertRaises(TypeError):
            index.add_memory(candidate)  # type: ignore[arg-type]

    def test_invalid_records_rejected_safely(self):
        record = _memory_record(
            "mem-invalid",
            interpretation_sources=(
                _interpretation_source(source_type=MemorySourceType.baseline_reflex),
            ),
        )
        index = ConfirmedMemoryRetrievalIndex()
        self.assertFalse(index.add_memory(record))

    def test_empty_query_returns_safe_deterministic_results(self):
        alpha = _memory_record("mem-empty-a", summary="memory summary alpha")
        beta = _memory_record("mem-empty-b", summary="memory summary beta")
        index = ConfirmedMemoryRetrievalIndex([alpha, beta])
        results = index.search("")
        self.assertEqual(len(results), 2)
        self.assertEqual([item.memory_id for item in results], ["mem-empty-a", "mem-empty-b"])

    def test_empty_index_returns_empty_results(self):
        index = ConfirmedMemoryRetrievalIndex()
        self.assertEqual(index.search("alpha"), ())

    def test_index_does_not_answer_the_query(self):
        record = _memory_record("mem-no-answer")
        index = ConfirmedMemoryRetrievalIndex([record])
        results = index.search("application request alpha")
        self.assertIn(RETRIEVAL_CANDIDATE_LABEL, results[0].reasons)
        self.assertNotIn("answer_text", " ".join(results[0].reasons).lower())

    def _non_comment_source(self) -> str:
        return "\n".join(
            line
            for line in INDEX_PATH.read_text(encoding="utf-8").splitlines()
            if not line.strip().startswith("#")
        ).lower()

    def test_index_does_not_call_response_composer(self):
        source = INDEX_PATH.read_text(encoding="utf-8")
        self.assertNotIn("response_composer", source)

    def test_index_does_not_call_text_cli(self):
        source = INDEX_PATH.read_text(encoding="utf-8")
        self.assertNotIn("text_cli", source)

    def test_index_does_not_persist_or_create_files(self):
        source = INDEX_PATH.read_text(encoding="utf-8").lower()
        for marker in ("open(", "jsonl_path", ".flush(", "write_text", "path("):
            self.assertNotIn(marker, source)

    def test_index_does_not_use_provider_network_or_api_key(self):
        source = INDEX_PATH.read_text(encoding="utf-8").lower()
        for marker in ("requests", "urllib", "api_key", "openai"):
            self.assertNotIn(marker, source)

    def test_index_does_not_use_embeddings_vector_rag_graph(self):
        joined = self._non_comment_source()
        for marker in ("embedding", "vector", "rag", "graph memory", "neo4j"):
            self.assertNotIn(marker, joined)

    def test_no_phrase_tables_added(self):
        source = INDEX_PATH.read_text(encoding="utf-8").lower()
        for marker in ("hello jarvis", "namaste", "mera nam", "remember my name", "what did"):
            self.assertNotIn(marker, source)

    def test_no_regex_nl_understanding_added(self):
        source = INDEX_PATH.read_text(encoding="utf-8")
        self.assertNotIn("re.compile", source)
        tree = ast.parse(source)
        regex_imports = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
            if alias.name == "re"
        ]
        self.assertEqual(regex_imports, [])

    def test_memory_os_chain_integration(self):
        store = MemoryObservationStore()
        service = MemoryConfirmationService(observation_store=store)
        observation = store.record_observation(
            "application request alpha",
            "retrieval_index_test",
            "test",
            source_event_id="test:chain",
        )
        candidate = store.create_teaching_candidate(
            "owner statement alpha",
            MemoryType.semantic,
            "memory summary alpha",
            MemoryUsePolicy.may_suggest,
            source_observation_id=observation.observation_id,
        )
        memory = service.confirm_candidate(candidate.candidate_id)
        index = ConfirmedMemoryRetrievalIndex([memory])
        results = index.search("memory summary alpha")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].memory_id, memory.memory_id)
        self.assertIn(RETRIEVAL_CANDIDATE_LABEL, results[0].reasons)

    def test_application_gate_can_consume_retrieved_memory(self):
        record = _memory_record("mem-gate-a", use_policy=MemoryUsePolicy.may_suggest)
        index = ConfirmedMemoryRetrievalIndex([record])
        retrieved = index.search("memory summary alpha")[0]
        memory = index._records[retrieved.memory_id]
        application = build_confirmed_memory_application(memory)
        self.assertEqual(application.subject_id, "mem-gate-a")
        self.assertEqual(application.application_mode, "suggest")

    def test_module_import_has_no_side_effects(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            before = list(tmp_path.iterdir())
            importlib.reload(__import__("core.services.v4.memory_retrieval_index", fromlist=["*"]))
            self.assertEqual(list(tmp_path.iterdir()), before)

    def test_normal_shell_behavior_unchanged(self):
        output = process_v4_goal_text("hello jarvis", record_observation=False)
        self.assertIn("Learned: false", output)
        self.assertNotIn(RETRIEVAL_CANDIDATE_LABEL, output)


if __name__ == "__main__":
    unittest.main()
