# JARVIS v4 - NORMAL QUERY MEMORY RECALL TESTS (Stage 2C S2C-M4)

from __future__ import annotations

import ast
import importlib
import json
import re
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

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
)
from core.services.v4.memory_confirmation_service import MemoryConfirmationService
from core.services.v4.memory_observation_store import MemoryObservationStore
from core.services.v4.memory_retrieval_index import RETRIEVAL_CANDIDATE_LABEL
from core.services.v4.response_composer import (
    NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL,
    render_normal_query_memory_recall,
)
from core.services.v4.semantic_intake import (
    APPLICATION_MODE_ANSWER,
    APPLICATION_MODE_ROUTE,
    APPLICATION_MODE_SUGGEST,
    build_confirmed_memory_application,
    build_normal_query_memory_recall_context,
)
from core.services.v4.text_cli import (
    MEMORY_OS_PATH_FLAG,
    _flush_memory_os_jsonl,
    execute_memory_confirm_command,
    execute_memory_recall_command,
    execute_memory_teach_command,
    process_v4_goal_text,
    reset_pipeline_observation_store,
    v4_cli_main,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TEXT_CLI_PATH = REPO_ROOT / "core" / "services" / "v4" / "text_cli.py"
SEMANTIC_INTAKE_PATH = REPO_ROOT / "core" / "services" / "v4" / "semantic_intake.py"
RESPONSE_COMPOSER_PATH = REPO_ROOT / "core" / "services" / "v4" / "response_composer.py"
FIXED_TIMESTAMP = "2026-06-13T00:00:00+00:00"


def _provenance(
    *,
    source_type: MemorySourceType = MemorySourceType.owner_confirmation,
) -> MemoryProvenance:
    return MemoryProvenance(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        source_type=source_type,
        created_at=FIXED_TIMESTAMP,
        created_by="normal_query_recall_test",
        evidence_refs=("evidence:fixture",),
    )


def _interpretation_source(*, source_type: MemorySourceType) -> InterpretationSource:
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
        verified=source_type is MemorySourceType.owner_confirmation,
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
    interpretation_sources: tuple[InterpretationSource, ...] | None = None,
) -> MemoryRecord:
    sources = interpretation_sources or (
        _interpretation_source(source_type=MemorySourceType.owner_confirmation),
        _interpretation_source(source_type=MemorySourceType.owner_input),
    )
    return MemoryRecord(
        schema_version=MEMORY_ORGANIZATION_SCHEMA_VERSION,
        record_version="1",
        memory_id=memory_id,
        memory_type=MemoryType.semantic,
        lifecycle_state=lifecycle_state,
        content_summary=summary,
        owner_confirmation_status="confirmed",
        confidence=ConfidenceLabel.medium,
        use_policy=use_policy,
        interpretation_sources=sources,
        linked_memory_ids=(),
        provenance=_provenance(),
        raw_content=raw_content,
        source_event_id="application_request_alpha",
    )


def _teach_argv(path: Path, *, policy: str = "may_suggest", summary: str = "memory summary alpha") -> list[str]:
    return [
        "memory",
        "teach",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--type",
        "semantic",
        "--summary",
        summary,
        "--statement",
        "owner statement alpha",
        "--policy",
        policy,
    ]


def _confirm_argv(path: Path, candidate_id: str) -> list[str]:
    return [
        "memory",
        "confirm",
        MEMORY_OS_PATH_FLAG,
        str(path),
        "--candidate",
        candidate_id,
        "--note",
        "owner confirmed",
    ]


def _setup_confirmed_memory(
    path: Path,
    *,
    policy: str = "may_suggest",
    summary: str = "memory summary alpha",
) -> str:
    teach_argv = _teach_argv(path, policy=policy, summary=summary)
    teach_out = execute_memory_teach_command(
        " ".join(teach_argv),
        teach_argv=teach_argv,
        input_channel="v4_cli_test",
    )
    candidate_id = re.search(r"candidate_id:\s*(\S+)", teach_out).group(1)
    confirm_argv = _confirm_argv(path, candidate_id)
    confirm_out = execute_memory_confirm_command(
        " ".join(confirm_argv),
        confirm_argv=confirm_argv,
        input_channel="v4_cli_test",
    )
    reset_pipeline_observation_store()
    return re.search(r"memory_id:\s*(\S+)", confirm_out).group(1)


def _persist_memory_lifecycle(path: Path, memory_id: str, lifecycle_state: MemoryLifecycleState) -> None:
    store = MemoryObservationStore(jsonl_path=path)
    store.load_lenient()
    service = MemoryConfirmationService(observation_store=store, jsonl_path=path)
    service.load_lenient()
    memory = service.get_memory(memory_id)
    assert memory is not None
    service._memories[memory_id] = replace(memory, lifecycle_state=lifecycle_state)
    _flush_memory_os_jsonl(path, observation_store=store, confirmation_service=service)


class NormalQueryMemoryRecallTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()

    def tearDown(self) -> None:
        reset_pipeline_observation_store()

    def test_normal_query_without_memory_os_path_does_not_recall(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path)
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", record_observation=False)
            self.assertNotIn(NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL, output)
            self.assertNotIn("memory_id:", output)

    def test_normal_query_with_explicit_path_can_recall_confirmed_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path)
            reset_pipeline_observation_store()
            output = process_v4_goal_text(
                "alpha",
                memory_os_path=path,
                record_observation=False,
            )
            self.assertIn("Confirmed memory suggestion", output)
            self.assertIn(NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL, output)

    def test_recalled_output_includes_memory_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id = _setup_confirmed_memory(path)
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertIn(f"memory_id: {memory_id}", output)

    def test_recalled_output_includes_confidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path)
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertIn("confidence: medium", output)

    def test_recalled_output_includes_use_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path, policy="may_suggest")
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertIn("use_policy: may_suggest", output)

    def test_recalled_output_includes_provenance_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path)
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertIn("provenance source_type: owner_confirmation", output)

    def test_recalled_output_includes_content_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path, summary="memory summary alpha")
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertIn("content_summary: memory summary alpha", output)

    def test_recalled_output_includes_retrieval_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path)
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertIn("retrieval_score:", output)
            self.assertIn(RETRIEVAL_CANDIDATE_LABEL, output)

    def test_pending_teaching_candidate_is_not_recalled(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_argv = _teach_argv(path)
            execute_memory_teach_command(" ".join(teach_argv), teach_argv=teach_argv, input_channel="v4_cli_test")
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertNotIn(NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL, output)

    def test_observation_record_is_not_recalled(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_argv = _teach_argv(path)
            execute_memory_teach_command(" ".join(teach_argv), teach_argv=teach_argv, input_channel="v4_cli_test")
            payloads = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertTrue(any(item["type"] == "observation" for item in payloads))
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertNotIn(NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL, output)

    def test_rejected_memory_is_not_recalled(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id = _setup_confirmed_memory(path)
            _persist_memory_lifecycle(path, memory_id, MemoryLifecycleState.rejected)
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertNotIn(f"memory_id: {memory_id}", output)

    def test_superseded_memory_is_not_recalled(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            original_id = _setup_confirmed_memory(path, summary="memory summary alpha")
            teach_argv = _teach_argv(path, summary="memory summary beta")
            execute_memory_teach_command(" ".join(teach_argv), teach_argv=teach_argv, input_channel="v4_cli_test")
            store = MemoryObservationStore(jsonl_path=path)
            store.load_lenient()
            service = MemoryConfirmationService(observation_store=store, jsonl_path=path)
            service.load_lenient()
            replacement = [item for item in store.list_candidates() if item.status == "pending"][0]
            service.supersede_memory(original_id, replacement.candidate_id)
            _flush_memory_os_jsonl(path, observation_store=store, confirmation_service=service)
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertNotIn(original_id, output)

    def test_archived_memory_is_not_recalled(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id = _setup_confirmed_memory(path)
            _persist_memory_lifecycle(path, memory_id, MemoryLifecycleState.archived)
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertNotIn(f"memory_id: {memory_id}", output)

    def test_expired_memory_is_not_recalled(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id = _setup_confirmed_memory(path)
            _persist_memory_lifecycle(path, memory_id, MemoryLifecycleState.expired)
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertNotIn(f"memory_id: {memory_id}", output)

    def test_needs_confirmation_memory_is_not_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path, policy="needs_confirmation")
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertNotIn(NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL, output)
            self.assertNotIn("application_mode: answer", output)

    def test_may_suggest_memory_is_suggestion_only(self):
        memory = _memory_record("mem-suggest-a", use_policy=MemoryUsePolicy.may_suggest)
        context = build_normal_query_memory_recall_context("alpha", confirmed_memories=[memory])
        assert context is not None
        rendered = render_normal_query_memory_recall(context)
        self.assertEqual(context.application_mode, APPLICATION_MODE_SUGGEST)
        self.assertIn("Confirmed memory suggestion", rendered)
        self.assertNotIn("application_mode: answer", rendered)

    def test_may_route_memory_is_route_only(self):
        memory = _memory_record("mem-route-a", use_policy=MemoryUsePolicy.may_route)
        context = build_normal_query_memory_recall_context("alpha", confirmed_memories=[memory])
        assert context is not None
        rendered = render_normal_query_memory_recall(context)
        self.assertEqual(context.application_mode, APPLICATION_MODE_ROUTE)
        self.assertIn("Confirmed memory routing hint", rendered)

    def test_may_answer_memory_answer_only_if_application_gate_allows(self):
        memory = _memory_record("mem-answer-a", use_policy=MemoryUsePolicy.may_answer)
        application = build_confirmed_memory_application(memory)
        self.assertTrue(application.allowed)
        self.assertEqual(application.application_mode, APPLICATION_MODE_ANSWER)
        context = build_normal_query_memory_recall_context("alpha", confirmed_memories=[memory])
        assert context is not None
        self.assertEqual(context.application_mode, APPLICATION_MODE_ANSWER)
        rendered = render_normal_query_memory_recall(context)
        self.assertIn("Confirmed memory-backed answer", rendered)

    def test_no_valid_candidate_preserves_blank_brain_behavior(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            reset_pipeline_observation_store()
            output = process_v4_goal_text("beta", memory_os_path=path, record_observation=False)
            self.assertNotIn(NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL, output)

    def test_verified_capability_route_unchanged(self):
        output = process_v4_goal_text("tum kya kar sakte ho", record_observation=False)
        self.assertIn("Capability summary from registry records", output)
        self.assertNotIn(NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL, output)

    def test_verified_status_route_unchanged(self):
        output = process_v4_goal_text("what is your status", record_observation=False)
        self.assertIn("Status summary from project and health facts", output)
        self.assertNotIn(NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL, output)

    def test_verified_identity_route_unchanged(self):
        output = process_v4_goal_text("what is your name", record_observation=False)
        self.assertIn("identity state facts", output)
        self.assertNotIn(NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL, output)

    def test_remember_input_does_not_create_memory(self):
        store = MemoryObservationStore()
        process_v4_goal_text(
            "remember you are a artificial inteligent model",
            observation_store=store,
            record_observation=True,
        )
        self.assertEqual(len(store.list_candidates()), 0)

    def test_normal_query_recall_does_not_create_teaching_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path)
            before = len([line for line in path.read_text(encoding="utf-8").splitlines() if '"type": "teaching_candidate"' in line])
            reset_pipeline_observation_store()
            process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            after = len([line for line in path.read_text(encoding="utf-8").splitlines() if '"type": "teaching_candidate"' in line])
            self.assertEqual(before, after)

    def test_normal_query_recall_does_not_create_memory_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path)
            before = len([line for line in path.read_text(encoding="utf-8").splitlines() if '"type": "memory_record"' in line])
            reset_pipeline_observation_store()
            process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            after = len([line for line in path.read_text(encoding="utf-8").splitlines() if '"type": "memory_record"' in line])
            self.assertEqual(before, after)

    def test_normal_query_recall_does_not_create_pattern_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path)
            reset_pipeline_observation_store()
            process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            payloads = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertFalse(any(item["type"] == "pattern_record" for item in payloads))

    def test_normal_query_recall_does_not_confirm_or_reject(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            teach_argv = _teach_argv(path)
            teach_out = execute_memory_teach_command(
                " ".join(teach_argv),
                teach_argv=teach_argv,
                input_channel="v4_cli_test",
            )
            candidate_id = re.search(r"candidate_id:\s*(\S+)", teach_out).group(1)
            reset_pipeline_observation_store()
            process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            store = MemoryObservationStore(jsonl_path=path)
            store.load_lenient()
            candidate = store.get_candidate(candidate_id)
            assert candidate is not None
            self.assertEqual(candidate.status, "pending")

    def test_no_default_memory_path(self):
        output = process_v4_goal_text("alpha", record_observation=False)
        self.assertNotIn(NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL, output)

    def test_explicit_path_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path)
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertIn(NORMAL_QUERY_MEMORY_RECALL_SOURCE_LABEL, output)

    def test_no_raw_content_exposure_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path)
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertIn("raw_content: not exposed", output)
            self.assertNotIn("owner statement alpha", output)

    def test_no_provider_network_or_api_key_required(self):
        for file_path in (TEXT_CLI_PATH, SEMANTIC_INTAKE_PATH, RESPONSE_COMPOSER_PATH):
            source = file_path.read_text(encoding="utf-8").lower()
            self.assertNotIn("requests", source)
            self.assertNotIn("api_key", source)

    def test_no_embeddings_rag_vector_graph_usage(self):
        recall_render = RESPONSE_COMPOSER_PATH.read_text(encoding="utf-8").split(
            "def render_normal_query_memory_recall", 1
        )[1].split("\n\n", 1)[0].lower()
        for marker in ("embedding", "vector", "rag", "graph memory", "neo4j"):
            self.assertNotIn(marker, recall_render)
        cli_lines = [
            line
            for line in TEXT_CLI_PATH.read_text(encoding="utf-8").splitlines()
            if not line.strip().startswith("#")
        ]
        cli_joined = "\n".join(cli_lines).lower()
        for marker in ("embedding", "vector", "rag", "graph memory", "neo4j"):
            self.assertNotIn(marker, cli_joined)
        gate_source = SEMANTIC_INTAKE_PATH.read_text(encoding="utf-8").split(
            "def build_normal_query_memory_recall_context", 1
        )[1].split("PATTERN_APPLICATION_CONTEXT_PREFIX", 1)[0].lower()
        for marker in ("embedding", "vector", "rag", "graph memory", "neo4j"):
            self.assertNotIn(marker, gate_source)

    def test_no_phrase_tables_added(self):
        gate_source = SEMANTIC_INTAKE_PATH.read_text(encoding="utf-8").split(
            "def build_normal_query_memory_recall_context", 1
        )[1].split("PATTERN_APPLICATION_CONTEXT_PREFIX", 1)[0].lower()
        for marker in ("hello jarvis", "namaste", "mera nam", "remember my name", "what did"):
            self.assertNotIn(marker, gate_source)

    def test_no_regex_nl_understanding_added(self):
        gate_source = SEMANTIC_INTAKE_PATH.read_text(encoding="utf-8").split(
            "def build_normal_query_memory_recall_context", 1
        )[1].split("PATTERN_APPLICATION_CONTEXT_PREFIX", 1)[0]
        self.assertNotIn("re.compile", gate_source)

    def test_previous_memory_recall_command_still_works(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id = _setup_confirmed_memory(path)
            reset_pipeline_observation_store()
            argv = ["memory", "recall", MEMORY_OS_PATH_FLAG, str(path), "--id", memory_id]
            output = execute_memory_recall_command(" ".join(argv), recall_argv=argv, input_channel="v4_cli_test")
            self.assertIn("Confirmed memory recall.", output)

    def test_previous_teach_confirm_with_memory_os_path_still_works(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id = _setup_confirmed_memory(path)
            self.assertTrue(memory_id.startswith("mem-"))

    def test_memory_os_chain_teach_confirm_restart_load_normal_query_recall(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            _setup_confirmed_memory(path, summary="memory summary alpha")
            reset_pipeline_observation_store()
            output = process_v4_goal_text("alpha", memory_os_path=path, record_observation=False)
            self.assertIn("memory summary alpha", output)

    def test_retrieval_index_result_explicitly_fed_into_application_gate(self):
        memory = _memory_record("mem-gate-a", use_policy=MemoryUsePolicy.may_suggest)
        context = build_normal_query_memory_recall_context("alpha", confirmed_memories=[memory])
        assert context is not None
        application = build_confirmed_memory_application(memory)
        self.assertTrue(application.allowed)
        self.assertEqual(context.memory_id, application.memory_id)

    def test_normal_shell_behavior_unchanged_when_memory_path_not_supplied(self):
        before = process_v4_goal_text("hello jarvis", record_observation=False)
        reset_pipeline_observation_store()
        after = process_v4_goal_text("hello jarvis", record_observation=False)
        self.assertEqual(before, after)
        self.assertIn("Learned: false", after)

    def test_module_import_has_no_side_effects(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            before = list(tmp_path.iterdir())
            importlib.reload(__import__("core.services.v4.text_cli", fromlist=["*"]))
            self.assertEqual(list(tmp_path.iterdir()), before)

    def test_baseline_reflex_only_memory_not_used_as_truth(self):
        memory = _memory_record(
            "mem-reflex-a",
            interpretation_sources=(_interpretation_source(source_type=MemorySourceType.baseline_reflex),),
        )
        context = build_normal_query_memory_recall_context("alpha", confirmed_memories=[memory])
        self.assertIsNone(context)

    def test_provider_teacher_only_memory_not_used_as_truth(self):
        memory = _memory_record(
            "mem-provider-a",
            interpretation_sources=(_interpretation_source(source_type=MemorySourceType.provider_teacher),),
        )
        context = build_normal_query_memory_recall_context("alpha", confirmed_memories=[memory])
        self.assertIsNone(context)

    def test_local_model_suggestion_only_memory_not_used_as_truth(self):
        memory = _memory_record(
            "mem-local-a",
            interpretation_sources=(_interpretation_source(source_type=MemorySourceType.local_model_suggestion),),
        )
        context = build_normal_query_memory_recall_context("alpha", confirmed_memories=[memory])
        self.assertIsNone(context)

    def test_normal_query_with_observation_recording_preserves_memory_record_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory_os.jsonl"
            memory_id = _setup_confirmed_memory(path)
            reset_pipeline_observation_store()
            process_v4_goal_text("alpha", memory_os_path=path, record_observation=True)
            payloads = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            memory_rows = [item for item in payloads if item["type"] == "memory_record"]
            self.assertTrue(any(item["memory_id"] == memory_id for item in memory_rows))


if __name__ == "__main__":
    unittest.main()
