import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.services.runtime_cli import (
    AUTHORITATIVE_ENTRY,
    autonomy_approve_cli,
    autonomy_disable_cli,
    autonomy_enable_cli,
    autonomy_execute_approved_cli,
    autonomy_list_cli,
    autonomy_propose_cli,
    autonomy_reject_cli,
    cli_main,
    inspect_run_cli,
    replay_eval_cli,
    run_goal_cli,
    run_runtime_dev_cli,
    submit_runtime_goal,
)
from core.services.runtime_store import RuntimeStore

LEGACY_MODULES = {
    "main",
    "core.orchestrator",
    "core.conversation_state",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.diagnostics",
    "core.semantic_memory",
    "modules.memory_system",
    "plugins.file_plugin",
    "agents.code_agent",
}


def _fresh_runtime_cli_import():
    for module_name in list(sys.modules):
        if module_name.startswith("core.services.runtime_cli"):
            del sys.modules[module_name]

    for module_name in LEGACY_MODULES | {"main"}:
        sys.modules.pop(module_name, None)

    return importlib.import_module("core.services.runtime_cli")


class RuntimeCliTests(unittest.TestCase):
    CLI_GOAL_ID = "runtime-dev-cli-goal"

    EXPECTED_RESULT_KEYS = {
        "interface",
        "ok",
        "run_id",
        "run_status",
        "run_title",
        "run_objective",
        "inspect_run_id",
        "persisted_run_id",
        "persisted_matches_submitted",
        "error_message",
        "summary",
    }

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "runtime_cli_state.json"

    def test_submit_runtime_goal_valid_path(self):
        result = submit_runtime_goal(
            title="Dev CLI goal",
            objective="Verify runtime dev CLI submission",
            store_path=self.store_path,
            actor_id="dev",
            goal_id=self.CLI_GOAL_ID,
        )

        self.assertEqual(set(result.keys()), self.EXPECTED_RESULT_KEYS)
        self.assertEqual(result["interface"], "runtime_dev_cli")
        self.assertTrue(result["ok"])
        self.assertIsNone(result["error_message"])
        self.assertEqual(result["run_id"], self.CLI_GOAL_ID)
        self.assertEqual(result["run_status"], "pending")
        self.assertEqual(result["summary"]["goal_title"], "Dev CLI goal")
        self.assertTrue(result["summary"]["persisted_matches_submitted"])
        self.assertTrue(self.store_path.exists())

        store = RuntimeStore(self.store_path)
        persisted = store.get_run(result["run_id"])
        self.assertIsNotNone(persisted)
        self.assertEqual(persisted.run_id, result["run_id"])

    def test_submit_runtime_goal_invalid_title_fail_closed(self):
        with self.assertRaises(ValueError):
            submit_runtime_goal(
                title="   ",
                objective="Verify fail closed",
                store_path=self.store_path,
            )

        self.assertFalse(self.store_path.exists())

    def test_submit_runtime_goal_invalid_objective_fail_closed(self):
        with self.assertRaises(ValueError):
            submit_runtime_goal(
                title="Valid title",
                objective="",
                store_path=self.store_path,
            )

        self.assertFalse(self.store_path.exists())

    def test_submit_runtime_goal_invalid_store_path_fail_closed(self):
        with self.assertRaises(ValueError):
            submit_runtime_goal(
                title="Valid title",
                objective="Valid objective",
                store_path="   ",
            )

        self.assertFalse(self.store_path.exists())

    def test_submit_runtime_goal_invalid_actor_id_fail_closed(self):
        with self.assertRaises(ValueError):
            submit_runtime_goal(
                title="Valid title",
                objective="Valid objective",
                store_path=self.store_path,
                actor_id="   ",
            )

        self.assertFalse(self.store_path.exists())

    def test_submit_runtime_goal_invalid_constraints_fail_closed(self):
        with self.assertRaises(ValueError):
            submit_runtime_goal(
                title="Valid title",
                objective="Valid objective",
                store_path=self.store_path,
                constraints=["", "valid"],
            )

        self.assertFalse(self.store_path.exists())

    def test_runtime_cli_import_has_no_side_effects(self):
        temp_dir = Path(self._tmpdir.name) / "runtime-cli-import"
        temp_dir.mkdir()
        before = set(temp_dir.iterdir())

        _fresh_runtime_cli_import()

        after = set(temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertFalse(self.store_path.exists())

    def test_runtime_cli_has_no_legacy_imports(self):
        source = (self.root / "core/services/runtime_cli.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertNotIn("main", joined)
        self.assertNotIn("core.orchestrator", joined)
        self.assertNotIn("core.conversation_state", joined)
        self.assertNotIn("ai.reasoning_engine", joined)
        self.assertNotIn("ai.ai_understanding", joined)
        self.assertNotIn("voice", joined)
        self.assertIn("runtime_outcome_harness", joined)

    def test_runtime_cli_import_does_not_load_legacy_modules(self):
        before = set(sys.modules)
        _fresh_runtime_cli_import()
        newly_loaded = set(sys.modules) - before

        forbidden = {
            name
            for name in newly_loaded
            if name in LEGACY_MODULES or name == "main"
        }
        self.assertEqual(forbidden, set())

    def test_submit_runtime_goal_result_is_deterministic(self):
        goal_kwargs = {
            "title": "Deterministic CLI goal",
            "objective": "Verify deterministic runtime CLI output",
            "actor_id": "dev",
            "goal_id": self.CLI_GOAL_ID,
            "constraints": ["local-only"],
            "acceptance_criteria": ["deterministic"],
        }
        store_a = Path(self._tmpdir.name) / "cli_a.json"
        store_b = Path(self._tmpdir.name) / "cli_b.json"

        first = submit_runtime_goal(store_path=store_a, **goal_kwargs)
        second = submit_runtime_goal(store_path=store_b, **goal_kwargs)

        self.assertEqual(first, second)
        self.assertTrue(first["ok"])

    def test_run_runtime_dev_cli_returns_structured_result(self):
        result = run_runtime_dev_cli(
            title="Printed CLI goal",
            objective="Verify guarded print helper",
            store_path=self.store_path,
            goal_id=self.CLI_GOAL_ID,
        )

        self.assertTrue(result["ok"])
        self.assertIn("summary", result)
        self.assertEqual(result["run_id"], self.CLI_GOAL_ID)

    def test_runtime_cli_does_not_claim_execution_scope_complete(self):
        result = submit_runtime_goal(
            title="Scope boundary goal",
            objective="Verify CLI does not claim later phases complete",
            store_path=self.store_path,
            goal_id=self.CLI_GOAL_ID,
        )

        forbidden_keys = {
            "planning_complete",
            "task_execution_complete",
            "tool_execution_complete",
            "action_execution_complete",
            "verification_complete",
            "orchestrator_integration_complete",
        }

        self.assertEqual(forbidden_keys & set(result.keys()), set())
        self.assertEqual(forbidden_keys & set(result["summary"].keys()), set())
        self.assertEqual(result["run_status"], "pending")

    def test_run_goal_cli_uses_authoritative_outcome_path(self):
        base_dir = Path(self._tmpdir.name) / "base"
        base_dir.mkdir()
        runtime_cli = importlib.import_module("core.services.runtime_cli")

        with patch.object(runtime_cli, "run_goal_outcome") as run_outcome:
            run_outcome.return_value = {
                "authoritative_entry": AUTHORITATIVE_ENTRY,
                "completed": True,
                "verified": True,
                "learning_processed": True,
                "lifecycle_stages": ["goal", "run", "artifact", "memory_ingest", "reflection"],
                "run": {"run_id": "run-1", "status": "completed"},
                "artifact": {
                    "artifact_id": "artifact-1",
                    "uri": "runtime://x",
                    "sha256": "abc",
                    "metadata": {"operation": "read_file", "path": "sample.txt"},
                },
                "memory_records": [{"memory_id": "episodic-run-run-1"}],
                "reflection": {
                    "reflection_id": "reflection-1",
                    "summary": "Run succeeded",
                    "run_id": "run-1",
                },
                "verification": {"passed": True},
            }

            result = runtime_cli.run_goal_cli(
                goal="read_file",
                path="sample.txt",
                base_dir=str(base_dir),
                store_path=self.store_path,
                memory_path=Path(self._tmpdir.name) / "memory.json",
            )

            run_outcome.assert_called_once()
            self.assertEqual(result["authoritative_entry"], AUTHORITATIVE_ENTRY)
            self.assertEqual(result["command"], "run-goal")
            self.assertEqual(result["run_id"], "run-1")
            self.assertEqual(result["memory_ingest"]["count"], 1)
            self.assertIsNotNone(result["reflection"])

    def test_run_goal_cli_integration_persists_full_outcome(self):
        base = Path(self._tmpdir.name) / "cli_base"
        base.mkdir()
        (base / "sample.txt").write_text("body", encoding="utf-8")
        memory_path = Path(self._tmpdir.name) / "cli_memory.json"

        result = run_goal_cli(
            goal="read_file",
            path="sample.txt",
            base_dir=base,
            store_path=self.store_path,
            memory_path=memory_path,
        )

        self.assertEqual(result["authoritative_entry"], AUTHORITATIVE_ENTRY)
        self.assertTrue(result["completed"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["memory_ingest"]["count"], 1)
        self.assertIsNotNone(result["artifact"]["artifact_id"])
        self.assertIsNotNone(result["reflection"]["reflection_id"])

        payload = json.loads(self.store_path.read_text(encoding="utf-8"))
        self.assertEqual(len(payload["plans"]), 1)
        self.assertEqual(len(payload["artifacts"]), 1)

    def test_run_goal_cli_failure_exposes_failure_details(self):
        base = Path(self._tmpdir.name) / "cli_base_fail"
        base.mkdir()

        result = run_goal_cli(
            goal="read_file",
            path="missing.txt",
            base_dir=base,
            store_path=self.store_path,
            memory_path=Path(self._tmpdir.name) / "cli_memory_fail.json",
        )

        self.assertFalse(result["completed"])
        self.assertEqual(result["status"], "failed")
        self.assertTrue(result["learning_processed"])
        self.assertEqual(result["memory_ingest"]["count"], 1)
        self.assertIsNotNone(result["reflection"])
        self.assertIsNotNone(result["failure_details"])

    def test_inspect_run_cli_returns_run_artifact_memory_reflection(self):
        base = Path(self._tmpdir.name) / "cli_base_inspect"
        base.mkdir()
        (base / "sample.txt").write_text("body", encoding="utf-8")
        memory_path = Path(self._tmpdir.name) / "cli_memory_inspect.json"

        outcome = run_goal_cli(
            goal="read_file",
            path="sample.txt",
            base_dir=base,
            store_path=self.store_path,
            memory_path=memory_path,
        )

        inspection = inspect_run_cli(
            run_id=outcome["run_id"],
            store_path=self.store_path,
            memory_path=memory_path,
        )

        self.assertEqual(inspection["command"], "inspect-run")
        self.assertEqual(inspection["run_id"], outcome["run_id"])
        self.assertEqual(inspection["status"], "completed")
        self.assertEqual(inspection["artifact_count"], 1)
        self.assertEqual(inspection["memory_count"], 1)
        self.assertEqual(inspection["reflection_count"], 1)

    def test_cli_main_run_goal_json_mode(self):
        base = Path(self._tmpdir.name) / "cli_base_main"
        base.mkdir()
        (base / "sample.txt").write_text("body", encoding="utf-8")
        memory_path = Path(self._tmpdir.name) / "cli_memory_main.json"

        exit_code = cli_main(
            [
                "run-goal",
                "read_file",
                "sample.txt",
                "--base-dir",
                str(base),
                "--store-path",
                str(self.store_path),
                "--memory-path",
                str(memory_path),
                "--json",
            ],
        )

        self.assertEqual(exit_code, 0)

    def test_cli_main_inspect_run_json_stdout_utf8_with_bom_content(self):
        import io

        base = Path(self._tmpdir.name) / "cli_base_bom_inspect"
        base.mkdir()
        (base / "sample.txt").write_text("\ufeffhello bom", encoding="utf-8")
        memory_path = Path(self._tmpdir.name) / "cli_memory_bom_inspect.json"

        outcome = run_goal_cli(
            goal="read_file",
            path="sample.txt",
            base_dir=base,
            store_path=self.store_path,
            memory_path=memory_path,
        )

        raw = io.BytesIO()
        cp1252_stdout = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
        with patch.object(sys, "stdout", cp1252_stdout):
            exit_code = cli_main(
                [
                    "inspect-run",
                    outcome["run_id"],
                    "--store-path",
                    str(self.store_path),
                    "--memory-path",
                    str(memory_path),
                    "--json",
                ],
            )

        self.assertEqual(exit_code, 0)
        payload = json.loads(raw.getvalue().decode("utf-8"))
        self.assertEqual(payload["command"], "inspect-run")
        self.assertEqual(payload["artifact_count"], 1)
        artifact_text = json.dumps(payload["artifacts"], ensure_ascii=False)
        self.assertIn("\ufeff", artifact_text)

    def test_replay_eval_cli_returns_required_summary_fields(self):
        base = Path(self._tmpdir.name) / "replay_base"
        base.mkdir()
        store_path = Path(self._tmpdir.name) / "replay_store.json"
        memory_path = Path(self._tmpdir.name) / "replay_memory.json"

        result = replay_eval_cli(
            base_dir=base,
            store_path=store_path,
            memory_path=memory_path,
        )

        self.assertEqual(result["command"], "replay-eval")
        self.assertEqual(result["status"], "passed")
        self.assertTrue(result["passed"])
        self.assertGreaterEqual(result["total"], 2)
        self.assertEqual(result["pass_count"], result["total"])
        self.assertEqual(result["fail_count"], 0)
        self.assertEqual(result["regression_count"], 0)
        self.assertIn("report_summary", result)
        self.assertEqual(result["report_summary"]["failure_count"], 0)

    def test_replay_eval_cli_writes_report_path(self):
        base = Path(self._tmpdir.name) / "replay_base_report"
        base.mkdir()
        store_path = Path(self._tmpdir.name) / "replay_store_report.json"
        memory_path = Path(self._tmpdir.name) / "replay_memory_report.json"
        report_path = Path(self._tmpdir.name) / "reports" / "regression.json"

        result = replay_eval_cli(
            base_dir=base,
            store_path=store_path,
            memory_path=memory_path,
            report_path=report_path,
        )

        self.assertEqual(result["report_path"], str(report_path))
        self.assertTrue(report_path.exists())
        payload = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["suite"], "regression_eval")
        self.assertIn("summary", payload)

    def test_replay_eval_cli_main_exit_code_passes_on_success(self):
        base = Path(self._tmpdir.name) / "replay_base_main_pass"
        base.mkdir()
        store_path = Path(self._tmpdir.name) / "replay_store_main_pass.json"
        memory_path = Path(self._tmpdir.name) / "replay_memory_main_pass.json"

        exit_code = cli_main(
            [
                "replay-eval",
                "--base-dir",
                str(base),
                "--store-path",
                str(store_path),
                "--memory-path",
                str(memory_path),
            ],
        )

        self.assertEqual(exit_code, 0)

    def test_replay_eval_cli_main_exit_code_fails_on_regression(self):
        base = Path(self._tmpdir.name) / "replay_base_main_fail"
        base.mkdir()
        (base / "sample.txt").write_text("body", encoding="utf-8")
        store_path = Path(self._tmpdir.name) / "replay_store_main_fail.json"
        memory_path = Path(self._tmpdir.name) / "replay_memory_main_fail.json"

        seed = run_goal_cli(
            goal="read_file",
            path="sample.txt",
            base_dir=base,
            store_path=store_path,
            memory_path=memory_path,
        )
        self.assertTrue(seed["completed"])
        (base / "sample.txt").unlink()

        exit_code = cli_main(
            [
                "replay-eval",
                "--base-dir",
                str(base),
                "--store-path",
                str(store_path),
                "--memory-path",
                str(memory_path),
            ],
        )

        self.assertEqual(exit_code, 1)

    def test_runtime_cli_does_not_create_plan_task_or_action_records(self):
        submit_runtime_goal(
            title="CLI readiness goal",
            objective="Verify CLI stops at run submission",
            store_path=self.store_path,
            goal_id=self.CLI_GOAL_ID,
        )

        payload = json.loads(self.store_path.read_text(encoding="utf-8"))

        self.assertEqual(len(payload["runs"]), 1)
        self.assertEqual(payload["plans"], [])
        self.assertEqual(payload["tasks"], [])
        self.assertEqual(payload["actions"], [])


class AutonomyCliTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.base_dir = Path(self._tmpdir.name) / "base"
        self.base_dir.mkdir()
        (self.base_dir / "sample.txt").write_text("hello", encoding="utf-8")
        self.store_path = Path(self._tmpdir.name) / "store.json"
        self.memory_path = Path(self._tmpdir.name) / "memory.json"
        self.autonomy_store_path = Path(self._tmpdir.name) / "autonomy.json"
        self.autonomy_event_log_path = Path(self._tmpdir.name) / "autonomy.events.jsonl"
        self.common = {
            "autonomy_store_path": str(self.autonomy_store_path),
            "autonomy_event_log_path": str(self.autonomy_event_log_path),
        }

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_autonomy_disabled_blocks_propose_cli(self):
        with self.assertRaises(ValueError) as error:
            autonomy_propose_cli(
                goal="read_file",
                path="sample.txt",
                suggestion="Re-read sample file",
                **self.common,
            )
        self.assertEqual(str(error.exception), "autonomy_disabled")

    def test_autonomy_enable_disable_cli(self):
        enabled = autonomy_enable_cli(**self.common)
        self.assertEqual(enabled["command"], "autonomy-enable")
        self.assertTrue(enabled["enabled"])

        disabled = autonomy_disable_cli(**self.common)
        self.assertEqual(disabled["command"], "autonomy-disable")
        self.assertFalse(disabled["enabled"])

    def test_autonomy_propose_approve_list_flow(self):
        autonomy_enable_cli(**self.common)

        proposed = autonomy_propose_cli(
            goal="read_file",
            path="sample.txt",
            suggestion="Re-read sample file",
            **self.common,
        )
        self.assertEqual(proposed["command"], "autonomy-propose")
        self.assertEqual(proposed["status"], "proposed")
        self.assertEqual(proposed["risk_level"], "read")
        self.assertEqual(proposed["approval_state"], "pending")
        proposal_id = proposed["proposal_id"]

        approved = autonomy_approve_cli(
            proposal_id=proposal_id,
            **self.common,
        )
        self.assertEqual(approved["status"], "approved")
        self.assertEqual(approved["approval_state"], "approved")

        listing = autonomy_list_cli(**self.common)
        self.assertEqual(listing["count"], 1)
        self.assertTrue(listing["enabled"])
        self.assertEqual(listing["proposals"][0]["proposal_id"], proposal_id)

    def test_autonomy_reject_cli(self):
        autonomy_enable_cli(**self.common)
        proposed = autonomy_propose_cli(
            goal="read_file",
            path="sample.txt",
            suggestion="Reject me",
            **self.common,
        )
        rejected = autonomy_reject_cli(
            proposal_id=proposed["proposal_id"],
            **self.common,
        )
        self.assertEqual(rejected["status"], "rejected")
        self.assertEqual(rejected["approval_state"], "rejected")

    def test_autonomy_propose_rejects_non_read_risk(self):
        autonomy_enable_cli(**self.common)
        with self.assertRaises(ValueError) as error:
            autonomy_propose_cli(
                goal="read_file",
                path="sample.txt",
                suggestion="Dangerous action",
                risk_level="external",
                **self.common,
            )
        self.assertEqual(str(error.exception), "unsupported_autonomy_risk_level")

    def test_autonomy_execute_approved_requires_approval(self):
        autonomy_enable_cli(**self.common)
        proposed = autonomy_propose_cli(
            goal="read_file",
            path="sample.txt",
            suggestion="Re-read sample file",
            **self.common,
        )

        with self.assertRaises(ValueError) as error:
            autonomy_execute_approved_cli(
                proposal_id=proposed["proposal_id"],
                base_dir=self.base_dir,
                store_path=self.store_path,
                memory_path=self.memory_path,
                **self.common,
            )
        self.assertEqual(str(error.exception), "invalid_proposal_status")

    def test_autonomy_execute_approved_cli_runs_authoritative_path(self):
        autonomy_enable_cli(**self.common)
        proposed = autonomy_propose_cli(
            goal="read_file",
            path="sample.txt",
            suggestion="Re-read sample file",
            **self.common,
        )
        autonomy_approve_cli(proposal_id=proposed["proposal_id"], **self.common)

        result = autonomy_execute_approved_cli(
            proposal_id=proposed["proposal_id"],
            base_dir=self.base_dir,
            store_path=self.store_path,
            memory_path=self.memory_path,
            **self.common,
        )

        self.assertEqual(result["command"], "autonomy-execute-approved")
        self.assertTrue(result["completed"])
        self.assertTrue(result["verified"])
        self.assertIsNotNone(result["run_id"])
        self.assertEqual(result["approval_state"], "approved")
        self.assertEqual(result["authoritative_entry"], AUTHORITATIVE_ENTRY)

    def test_autonomy_cli_main_exit_codes(self):
        autonomy_enable_cli(**self.common)
        proposed = autonomy_propose_cli(
            goal="read_file",
            path="sample.txt",
            suggestion="Re-read sample file",
            **self.common,
        )
        autonomy_approve_cli(proposal_id=proposed["proposal_id"], **self.common)

        exit_code = cli_main(
            [
                "autonomy",
                "execute-approved",
                proposed["proposal_id"],
                "--base-dir",
                str(self.base_dir),
                "--store-path",
                str(self.store_path),
                "--memory-path",
                str(self.memory_path),
                "--autonomy-store-path",
                str(self.autonomy_store_path),
                "--autonomy-event-log-path",
                str(self.autonomy_event_log_path),
            ],
        )
        self.assertEqual(exit_code, 0)

        autonomy_enable_cli(**self.common)
        blocked = autonomy_propose_cli(
            goal="read_file",
            path="sample.txt",
            suggestion="Blocked execute",
            **self.common,
        )
        with self.assertRaises(ValueError) as error:
            cli_main(
                [
                    "autonomy",
                    "execute-approved",
                    blocked["proposal_id"],
                    "--base-dir",
                    str(self.base_dir),
                    "--store-path",
                    str(self.store_path),
                    "--memory-path",
                    str(self.memory_path),
                    "--autonomy-store-path",
                    str(self.autonomy_store_path),
                    "--autonomy-event-log-path",
                    str(self.autonomy_event_log_path),
                ],
            )
        self.assertEqual(str(error.exception), "invalid_proposal_status")


if __name__ == "__main__":
    unittest.main()
