# JARVIS v4 - RUNTIME OBSERVATION CAPTURE BRIDGE TESTS (Stage 2B S2B-M1)

from __future__ import annotations

import ast
import importlib
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from core.contracts.v4.memory_organization import (
    MEMORY_ORGANIZATION_SCHEMA_VERSION,
    InterpretationAuthority,
    MemorySourceType,
    observation_can_answer,
    teaching_candidate_is_active_memory,
    validate_observation_record,
)
from core.services.v4.memory_observation_store import MemoryObservationStore
import core.services.v4.text_cli as text_cli_module
from core.services.v4.text_cli import (
    _run_v4_pipeline,
    configure_pipeline_observation_store,
    get_pipeline_observation_store,
    process_v4_goal_text,
    record_pipeline_observation,
    reset_pipeline_observation_store,
    v4_cli_main,
)
from core.services.v4.text_interface import render_user_response
from tests.v4_eval_helpers import run_v4_cli

REPO_ROOT = Path(__file__).resolve().parents[1]
TEXT_CLI_PATH = REPO_ROOT / "core" / "services" / "v4" / "text_cli.py"


class RuntimeObservationCaptureBridgeTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_pipeline_observation_store()
        self.store = MemoryObservationStore()

    def tearDown(self) -> None:
        reset_pipeline_observation_store()

    def _run_with_store(self, goal: str, *, input_channel: str = "v4_cli_test") -> tuple:
        return _run_v4_pipeline(
            goal,
            execute_runtime=False,
            observation_store=self.store,
            record_observation=True,
            input_channel=input_channel,
        )

    def _latest_observation(self):
        observations = self.store.list_observations()
        self.assertTrue(observations, "expected at least one observation")
        return observations[-1]

    def test_pipeline_records_observation_with_injected_store(self):
        self._run_with_store("project planning next step")
        self.assertEqual(len(self.store.list_observations()), 1)

    def test_observation_preserves_raw_input(self):
        raw = "record this exact input text"
        self._run_with_store(raw)
        observation = self._latest_observation()
        self.assertEqual(observation.raw_input, raw)

    def test_observation_has_schema_version_and_provenance(self):
        self._run_with_store("schema check input")
        observation = self._latest_observation()
        self.assertEqual(observation.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)
        self.assertEqual(observation.provenance.schema_version, MEMORY_ORGANIZATION_SCHEMA_VERSION)
        self.assertEqual(observation.provenance.created_by, "v4_memory_observation_store")

    def test_observation_input_channel_is_recorded(self):
        self._run_with_store("channel check", input_channel="v4_cli_test")
        observation = self._latest_observation()
        self.assertEqual(observation.input_channel, "v4_cli_test")

    def test_observation_context_contains_pipeline_metadata(self):
        self._run_with_store("context metadata check")
        observation = self._latest_observation()
        self.assertIn("s2b:v4_pipeline", observation.context)
        self.assertIn("checkpoint=S2B-M1", observation.context)
        self.assertIn("input_channel=", observation.context)
        self.assertIn("goal_type=", observation.context)
        self.assertIn("bridge_status=", observation.context)

    def test_observation_system_response_summary_recorded(self):
        result, tool_result, research_result, coding_result, learning_result = self._run_with_store(
            "Jarvis, mere project ka next best step batao.",
        )
        observation = self._latest_observation()
        expected = render_user_response(
            result,
            tool_result=tool_result,
            research_result=research_result,
            coding_result=coding_result,
            learning_result=learning_result,
        ).strip()
        self.assertIsNotNone(observation.system_response_summary)
        self.assertTrue(observation.system_response_summary)
        self.assertEqual(observation.system_response_summary, expected)

    def test_observation_cannot_answer(self):
        self._run_with_store("cannot answer check")
        observation = self._latest_observation()
        self.assertFalse(observation_can_answer(observation))
        self.assertFalse(self.store.observation_can_answer(observation.observation_id))

    def test_observation_does_not_create_teaching_candidate(self):
        self._run_with_store("no candidate check")
        self.assertEqual(len(self.store.list_candidates()), 0)

    def test_observation_does_not_create_memory_record(self):
        self._run_with_store("no memory record check")
        validation = self.store.validate_all()
        self.assertEqual(validation["total_errors"], 0)
        self.assertFalse(
            any(
                teaching_candidate_is_active_memory(candidate.candidate_id)
                for candidate in self.store.list_candidates()
            ),
        )

    def test_store_remains_in_memory_without_jsonl_path(self):
        self.assertIsNone(self.store.jsonl_path)
        self._run_with_store("in memory only")
        self.assertIsNone(self.store.jsonl_path)

    def test_no_file_written_without_explicit_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            marker = tmp_path / "should_not_appear.jsonl"
            self._run_with_store("no persistence")
            self.assertFalse(marker.exists())
            self.assertEqual(list(tmp_path.iterdir()), [])

    def test_explicit_jsonl_path_persists_when_configured(self):
        with tempfile.TemporaryDirectory() as tmp:
            jsonl_path = Path(tmp) / "observations.jsonl"
            store = MemoryObservationStore(jsonl_path=jsonl_path)
            _run_v4_pipeline(
                "persist when configured",
                execute_runtime=False,
                observation_store=store,
                observation_jsonl_path=jsonl_path,
            )
            self.assertTrue(jsonl_path.is_file())
            self.assertGreater(jsonl_path.stat().st_size, 0)

    def test_baseline_reflex_metadata_for_unlearned_input(self):
        self._run_with_store("hello jarvis")
        observation = self._latest_observation()
        reflex_sources = [
            src
            for src in observation.interpretation_sources
            if src.source_type is MemorySourceType.baseline_reflex
        ]
        self.assertTrue(reflex_sources)
        self.assertTrue(all(not src.learned for src in reflex_sources))
        self.assertTrue(
            all(src.authority is InterpretationAuthority.reflex_only for src in reflex_sources),
        )

    def test_hello_like_input_observed_not_learned(self):
        self._run_with_store("hello jarvis")
        observation = self._latest_observation()
        self.assertEqual(observation.raw_input, "hello jarvis")
        self.assertFalse(any(src.learned for src in observation.interpretation_sources))
        self.assertFalse(observation_can_answer(observation))

    def test_casual_knowledge_input_observed_not_learned(self):
        self._run_with_store("what is python")
        observation = self._latest_observation()
        reflex_sources = [
            src
            for src in observation.interpretation_sources
            if src.source_type is MemorySourceType.baseline_reflex
        ]
        self.assertTrue(reflex_sources)
        self.assertFalse(any(src.learned for src in observation.interpretation_sources))

    def test_capability_query_observed_and_registry_answer_unchanged(self):
        self._run_with_store("tum kya kar sakte ho")
        observation = self._latest_observation()
        self.assertEqual(observation.raw_input, "tum kya kar sakte ho")
        summary = observation.system_response_summary or ""
        self.assertIn("Capability summary from registry records", summary)
        self.assertNotIn("Unlearned reflex-only input.", summary)

    def test_status_query_observed_and_status_answer_unchanged(self):
        self._run_with_store("what is your status")
        observation = self._latest_observation()
        summary = observation.system_response_summary or ""
        self.assertIn("Status summary from project and health facts", summary)
        self.assertNotIn("Unlearned reflex-only input.", summary)

    def test_identity_query_observed_and_identity_answer_unchanged(self):
        self._run_with_store("what is your name")
        observation = self._latest_observation()
        summary = observation.system_response_summary or ""
        self.assertIn("identity state facts", summary)
        self.assertNotIn("Unlearned reflex-only input.", summary)

    def test_observation_capture_does_not_change_owner_visible_output(self):
        goal = "Jarvis, mere project ka next best step batao."
        with_store = MemoryObservationStore()
        without_store = MemoryObservationStore()
        result_a, tool_a, research_a, coding_a, learning_a = _run_v4_pipeline(
            goal,
            execute_runtime=False,
            observation_store=with_store,
            record_observation=True,
        )
        result_b, tool_b, research_b, coding_b, learning_b = _run_v4_pipeline(
            goal,
            execute_runtime=False,
            observation_store=without_store,
            record_observation=False,
        )
        out_a = render_user_response(
            result_a,
            tool_result=tool_a,
            research_result=research_a,
            coding_result=coding_a,
            learning_result=learning_a,
        )
        out_b = render_user_response(
            result_b,
            tool_result=tool_b,
            research_result=research_b,
            coding_result=coding_b,
            learning_result=learning_b,
        )
        self.assertEqual(out_a, out_b)
        self.assertEqual(len(with_store.list_observations()), 1)
        self.assertEqual(len(without_store.list_observations()), 0)

    def test_interactive_shell_session_reuses_in_memory_store(self):
        session_store = configure_pipeline_observation_store(MemoryObservationStore())
        process_v4_goal_text("first shell turn", record_observation=True)
        process_v4_goal_text("second shell turn", record_observation=True)
        self.assertIs(get_pipeline_observation_store(), session_store)
        self.assertEqual(len(session_store.list_observations()), 2)
        channels = {item.input_channel for item in session_store.list_observations()}
        self.assertEqual(channels, {"v4_shell"})

    def test_one_shot_cli_path_compatible_with_default_store(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(["one shot compatibility check"])
        self.assertEqual(code, 0)
        store = get_pipeline_observation_store()
        self.assertIsNotNone(store)
        assert store is not None
        self.assertEqual(len(store.list_observations()), 1)
        self.assertEqual(store.list_observations()[0].input_channel, "v4_cli")

    def test_record_observation_validates_with_memory_os_validators(self):
        self._run_with_store("validator check")
        observation = self._latest_observation()
        self.assertEqual(validate_observation_record(observation), [])

    def test_no_provider_network_or_api_key_required(self):
        with patch.dict("os.environ", {}, clear=True):
            reset_pipeline_observation_store()
            store = MemoryObservationStore()
            _run_v4_pipeline(
                "offline observation capture",
                execute_runtime=False,
                observation_store=store,
            )
        self.assertEqual(len(store.list_observations()), 1)

    def test_no_phrase_tables_or_regex_semantics_in_text_cli(self):
        tree = ast.parse(TEXT_CLI_PATH.read_text(encoding="utf-8"))
        joined = TEXT_CLI_PATH.read_text(encoding="utf-8").lower()
        forbidden_markers = (
            "hello",
            "namaste",
            "ram ram",
            "remember my name",
            "what is your name",
        )
        for marker in forbidden_markers:
            self.assertNotIn(
                marker,
                joined,
                msg=f"unexpected phrase-table marker in text_cli: {marker}",
            )
        regex_imports = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            and any(alias.name == "re" for alias in node.names)
        ]
        regex_from_imports = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module == "re"
        ]
        self.assertEqual(regex_imports, [])
        self.assertEqual(regex_from_imports, [])

    def test_no_import_time_side_effects(self):
        reset_pipeline_observation_store()
        module_name = "core.services.v4.text_cli"
        if module_name not in sys.modules:
            importlib.import_module(module_name)
        reloaded = importlib.reload(sys.modules[module_name])
        self.assertIsNone(reloaded.get_pipeline_observation_store())

    def test_run_v4_cli_smoke_output_unchanged_for_reflex_input(self):
        _, out = run_v4_cli("hello jarvis")
        self.assertIn("Unlearned reflex-only input.", out)
        self.assertIn("Learned: false", out)


if __name__ == "__main__":
    unittest.main()
