import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.adapters.runtime import RuntimeBridgeAdapter
from core.contracts.runtime import GoalRequest, RunRecord
from core.ports.runtime import RuntimeBridgePort
from core.services.runtime import AgentRuntime
from core.services.runtime_link import (
    RuntimeLinkConfig,
    RuntimeLinkSmokeHarness,
    RuntimePlanningHarness,
    RuntimeSubmissionHarness,
    create_runtime_bridge,
    describe_runtime_link,
    validate_runtime_link_config,
)
from core.services.action_readiness_gate import ActionReadinessGate
from core.services.action_selection import ActionSelectionService
from core.services.planning_chain import create_planning_chain
from core.services.runtime_store import RuntimeStore

FORBIDDEN_MODULES = {
    "main",
    "core.orchestrator",
    "core.conversation_state",
    "core.services.voice_runtime_bridge",
    "core.adapters.voice_runtime",
    "core.ports.voice_runtime",
    "core.services.voice_loop",
    "core.services.voice_smoke",
}

RUNTIME_SUBMISSION_CHAIN_MODULES = (
    "core.contracts.runtime",
    "core.ports.runtime",
    "core.services.runtime_store",
    "core.services.runtime",
    "core.adapters.runtime",
    "core.services.runtime_link",
)


def _config(store_path, actor_id="user"):
    return RuntimeLinkConfig(store_path=store_path, actor_id=actor_id)


class RuntimeLinkTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "runtime_state.json"

    def test_composition_creates_valid_runtime_bridge_adapter(self):
        adapter = create_runtime_bridge(_config(self.store_path))

        self.assertIsInstance(adapter, RuntimeBridgeAdapter)
        self.assertIsInstance(adapter, RuntimeBridgePort)

    def test_create_runtime_bridge_does_not_write_store_file(self):
        create_runtime_bridge(_config(self.store_path))

        self.assertFalse(self.store_path.exists())

    def test_bridge_can_submit_after_composition(self):
        adapter = create_runtime_bridge(_config(self.store_path))
        goal = GoalRequest(
            title="Link smoke",
            objective="Verify composition wiring",
            constraints=[],
            acceptance_criteria=["wired"],
        )

        run = adapter.submit_run(goal)

        self.assertEqual(run.status, "pending")
        self.assertTrue(self.store_path.exists())

    def test_invalid_config_type_rejected(self):
        with self.assertRaises(ValueError):
            validate_runtime_link_config(object())

    def test_missing_store_path_rejected(self):
        with self.assertRaises(ValueError):
            create_runtime_bridge(_config("   "))

    def test_directory_store_path_rejected(self):
        with self.assertRaises(ValueError):
            create_runtime_bridge(_config(self._tmpdir.name))

    def test_invalid_store_path_type_rejected(self):
        with self.assertRaises(ValueError):
            create_runtime_bridge(_config(None))

    def test_invalid_actor_id_rejected(self):
        with self.assertRaises(ValueError):
            create_runtime_bridge(_config(self.store_path, actor_id="   "))

    def test_describe_runtime_link_is_deterministic(self):
        config = _config(self.store_path, actor_id="auditor")

        first = describe_runtime_link(config)
        second = describe_runtime_link(config)

        self.assertEqual(first, second)
        self.assertEqual(
            first,
            {
                "composition": "runtime_link",
                "direction": "store->runtime->adapter->port",
                "store_path": str(self.store_path),
                "actor_id": "auditor",
                "fail_closed": True,
                "automatic_execution": False,
                "components": [
                    "RuntimeStore",
                    "AgentRuntime",
                    "RuntimeBridgeAdapter",
                ],
            },
        )

    def test_importing_runtime_link_has_no_side_effects(self):
        temp_dir = Path(self._tmpdir.name) / "import-side-effects"
        temp_dir.mkdir()
        before = set(temp_dir.iterdir())

        self._fresh_runtime_link_import()

        after = set(temp_dir.iterdir())
        self.assertEqual(after, before)

    def test_runtime_link_has_no_orchestrator_imports(self):
        import_lines = self._runtime_link_import_lines()

        self.assertNotIn("core.orchestrator", "\n".join(import_lines))
        self.assertNotIn("core.conversation_state", "\n".join(import_lines))

    def test_runtime_link_has_no_voice_imports(self):
        import_lines = self._runtime_link_import_lines()
        joined = "\n".join(import_lines)

        self.assertNotIn("voice", joined)

    def test_importing_runtime_link_does_not_import_forbidden_modules(self):
        self._fresh_runtime_link_import()

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def test_smoke_valid_path(self):
        harness = RuntimeLinkSmokeHarness()
        result = harness.run_smoke(_config(self.store_path))

        self.assertTrue(result["ok"])
        self.assertIsNone(result["error_message"])
        self.assertEqual(result["composition"], "runtime_link")
        self.assertEqual(result["adapter"], "RuntimeBridgeAdapter")
        self.assertEqual(result["adapter_port"], "RuntimeBridgePort")
        self.assertEqual(result["run_id"], RuntimeLinkSmokeHarness.SMOKE_GOAL_ID)
        self.assertEqual(result["run_status"], "pending")
        self.assertEqual(result["inspect_run_id"], result["run_id"])
        self.assertTrue(self.store_path.exists())

    def test_smoke_invalid_config_fail_closed(self):
        harness = RuntimeLinkSmokeHarness()

        with self.assertRaises(ValueError):
            harness.run_smoke(_config("   "))

        self.assertFalse(self.store_path.exists())

    def test_smoke_result_is_deterministic(self):
        harness = RuntimeLinkSmokeHarness()
        config = _config(self.store_path)

        first = harness.run_smoke(config)
        second = harness.run_smoke(config)

        self.assertEqual(first, second)

    def test_smoke_import_has_no_side_effects(self):
        temp_dir = Path(self._tmpdir.name) / "smoke-import-side-effects"
        temp_dir.mkdir()
        before = set(temp_dir.iterdir())

        module = self._fresh_runtime_link_import()
        harness = module.RuntimeLinkSmokeHarness()

        after = set(temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertFalse(self.store_path.exists())

    def _runtime_link_import_lines(self):
        source = (self.root / "core/services/runtime_link.py").read_text(
            encoding="utf-8",
        )
        return [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]

    def _fresh_runtime_link_import(self):
        for module_name in list(sys.modules):
            if module_name.startswith("core.services.runtime_link"):
                del sys.modules[module_name]

        for module_name in FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.services.runtime_link")


class RuntimeSubmissionPathReviewTests(unittest.TestCase):
    REVIEW_GOAL_ID = "runtime-submission-review-goal"

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "runtime_state.json"
        self.config = RuntimeLinkConfig(store_path=self.store_path)
        self.adapter = create_runtime_bridge(self.config)

    def _review_goal(self):
        return GoalRequest(
            goal_id=self.REVIEW_GOAL_ID,
            title="runtime-submission-review",
            objective="Verify runtime submission path review",
            constraints=[],
            acceptance_criteria=["submission_verified"],
        )

    def test_submit_inspect_consistency(self):
        submitted = self.adapter.submit_run(self._review_goal())
        inspected = self.adapter.inspect_run(submitted.run_id)

        self.assertEqual(inspected.run_id, submitted.run_id)
        self.assertEqual(inspected.status, submitted.status)
        self.assertEqual(inspected.title, submitted.title)
        self.assertEqual(inspected.objective, submitted.objective)

    def test_persisted_run_identity_preserved(self):
        goal = self._review_goal()
        submitted = self.adapter.submit_run(goal)

        with self.store_path.open(encoding="utf-8") as handle:
            state = json.load(handle)

        self.assertEqual(len(state["runs"]), 1)
        persisted = state["runs"][0]
        self.assertEqual(persisted["run_id"], submitted.run_id)
        self.assertEqual(persisted["run_id"], goal.goal_id)
        self.assertEqual(persisted["status"], "pending")

    def test_composition_boundary_preserved(self):
        self.assertIsInstance(self.adapter, RuntimeBridgeAdapter)
        self.assertIsInstance(self.adapter, RuntimeBridgePort)

        composition = describe_runtime_link(self.config)
        adapter_description = self.adapter.describe()

        self.assertEqual(
            composition["direction"],
            "store->runtime->adapter->port",
        )
        self.assertEqual(
            adapter_description["direction"],
            "port->adapter->runtime->store",
        )
        self.assertTrue(adapter_description["fail_closed"])

    def test_runtime_submission_path_has_no_orchestrator_dependency(self):
        before = set(sys.modules)
        self._fresh_runtime_submission_chain_import()
        newly_loaded = set(sys.modules) - before

        forbidden = {
            name
            for name in newly_loaded
            if name in {"core.orchestrator", "core.conversation_state", "main"}
        }
        self.assertEqual(forbidden, set())

    def test_runtime_submission_path_has_no_voice_dependency(self):
        before = set(sys.modules)
        self._fresh_runtime_submission_chain_import()
        newly_loaded = set(sys.modules) - before

        voice_loaded = {
            name
            for name in newly_loaded
            if "voice" in name and name.startswith("core.")
        }
        self.assertEqual(voice_loaded, set())

    def test_runtime_submission_import_has_no_side_effects(self):
        temp_dir = Path(self._tmpdir.name) / "submission-review-import"
        temp_dir.mkdir()
        before = set(temp_dir.iterdir())

        self._fresh_runtime_submission_chain_import()

        after = set(temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertFalse(self.store_path.exists())

    def test_runtime_submission_path_is_deterministic(self):
        review_store = Path(self._tmpdir.name) / "review_smoke_state.json"
        config = RuntimeLinkConfig(store_path=review_store)
        harness = RuntimeLinkSmokeHarness()

        first = harness.run_smoke(config)
        second = harness.run_smoke(config)

        self.assertEqual(first, second)
        self.assertTrue(first["ok"])

    def test_runtime_submission_produces_real_persisted_run_record(self):
        submitted = self.adapter.submit_run(self._review_goal())

        self.assertIsInstance(submitted, RunRecord)
        self.assertTrue(self.store_path.exists())

        store = RuntimeStore(self.store_path)
        persisted = store.get_run(submitted.run_id)

        self.assertIsNotNone(persisted)
        self.assertEqual(persisted.run_id, submitted.run_id)
        self.assertEqual(persisted.to_dict(), submitted.to_dict())

    def _fresh_runtime_submission_chain_import(self):
        for module_name in list(sys.modules):
            if module_name in RUNTIME_SUBMISSION_CHAIN_MODULES:
                del sys.modules[module_name]

        for module_name in FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        for module_name in RUNTIME_SUBMISSION_CHAIN_MODULES:
            importlib.import_module(module_name)


class RuntimeSubmissionHarnessTests(unittest.TestCase):
    HARNESS_GOAL_ID = "runtime-submission-harness-goal"

    EXPECTED_RESULT_KEYS = {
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

    EXPECTED_SUMMARY_KEYS = {
        "goal_title",
        "goal_objective",
        "run_id",
        "run_status",
        "inspect_matches_submitted",
        "persisted_matches_submitted",
        "link_description",
        "adapter_description",
    }

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "runtime_state.json"
        self.config = RuntimeLinkConfig(store_path=self.store_path)
        self.harness = RuntimeSubmissionHarness()

    def _harness_goal(self):
        return GoalRequest(
            goal_id=self.HARNESS_GOAL_ID,
            title="runtime-submission-harness",
            objective="Verify controlled runtime submission",
            constraints=[],
            acceptance_criteria=["submission_complete"],
        )

    def test_submission_harness_valid_path(self):
        result = self.harness.submit_goal(self.config, self._harness_goal())

        self.assertTrue(result["ok"])
        self.assertIsNone(result["error_message"])
        self.assertEqual(result["run_id"], self.HARNESS_GOAL_ID)
        self.assertEqual(result["run_status"], "pending")
        self.assertEqual(result["inspect_run_id"], result["run_id"])
        self.assertEqual(result["persisted_run_id"], result["run_id"])
        self.assertTrue(result["persisted_matches_submitted"])
        self.assertTrue(self.store_path.exists())

    def test_submission_harness_summary_exists_on_success(self):
        goal = self._harness_goal()
        result = self.harness.submit_goal(self.config, goal)

        self.assertEqual(set(result["summary"].keys()), self.EXPECTED_SUMMARY_KEYS)
        self.assertEqual(result["summary"]["goal_title"], goal.title)
        self.assertEqual(result["summary"]["goal_objective"], goal.objective)
        self.assertIn("link_description", result["summary"])
        self.assertIn("adapter_description", result["summary"])

    def test_submission_harness_summary_preserves_run_identity_and_status(self):
        result = self.harness.submit_goal(self.config, self._harness_goal())
        summary = result["summary"]

        self.assertEqual(summary["run_id"], result["run_id"])
        self.assertEqual(summary["run_status"], result["run_status"])
        self.assertEqual(summary["run_id"], self.HARNESS_GOAL_ID)
        self.assertEqual(summary["run_status"], "pending")
        self.assertTrue(summary["inspect_matches_submitted"])
        self.assertTrue(summary["persisted_matches_submitted"])

    def test_submission_harness_existing_result_fields_unchanged(self):
        result = self.harness.submit_goal(self.config, self._harness_goal())

        self.assertEqual(set(result.keys()), self.EXPECTED_RESULT_KEYS)
        self.assertEqual(result["run_id"], result["summary"]["run_id"])
        self.assertEqual(
            result["persisted_matches_submitted"],
            result["summary"]["persisted_matches_submitted"],
        )

    def test_submission_harness_return_matches_persisted_run(self):
        goal = self._harness_goal()
        result = self.harness.submit_goal(self.config, goal)

        store = RuntimeStore(self.store_path)
        persisted = store.get_run(result["run_id"])

        self.assertIsNotNone(persisted)
        self.assertEqual(persisted.run_id, result["run_id"])
        self.assertEqual(persisted.status, result["run_status"])
        self.assertEqual(persisted.title, result["run_title"])
        self.assertEqual(persisted.objective, result["run_objective"])
        self.assertEqual(persisted.run_id, goal.goal_id)

    def test_submission_harness_invalid_config_fail_closed(self):
        with self.assertRaises(ValueError):
            self.harness.submit_goal(_config("   "), self._harness_goal())

        self.assertFalse(self.store_path.exists())

    def test_submission_harness_invalid_goal_fail_closed(self):
        with self.assertRaises(ValueError):
            self.harness.submit_goal(self.config, object())

        self.assertFalse(self.store_path.exists())

    def test_submission_harness_result_is_deterministic(self):
        goal = self._harness_goal()
        config_a = RuntimeLinkConfig(
            store_path=Path(self._tmpdir.name) / "harness_a.json",
        )
        config_b = RuntimeLinkConfig(
            store_path=Path(self._tmpdir.name) / "harness_b.json",
        )

        first = self.harness.submit_goal(config_a, goal)
        second = self.harness.submit_goal(config_b, goal)

        self.assertEqual(first, second)
        self.assertTrue(first["ok"])
        self.assertEqual(first["summary"], second["summary"])

    def test_submission_harness_summary_is_deterministic(self):
        goal = self._harness_goal()
        config_a = RuntimeLinkConfig(
            store_path=Path(self._tmpdir.name) / "summary_a.json",
        )
        config_b = RuntimeLinkConfig(
            store_path=Path(self._tmpdir.name) / "summary_b.json",
        )

        summary_a = self.harness.submit_goal(config_a, goal)["summary"]
        summary_b = self.harness.submit_goal(config_b, goal)["summary"]

        self.assertEqual(summary_a, summary_b)

    def test_submission_harness_import_has_no_side_effects(self):
        temp_dir = Path(self._tmpdir.name) / "submission-harness-import"
        temp_dir.mkdir()
        before = set(temp_dir.iterdir())

        module = self._fresh_runtime_link_import()
        harness = module.RuntimeSubmissionHarness()

        after = set(temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertFalse(self.store_path.exists())
        self.assertIsInstance(harness, module.RuntimeSubmissionHarness)

    def test_submission_harness_has_no_forbidden_imports(self):
        source = (self.root / "core/services/runtime_link.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertNotIn("core.orchestrator", joined)
        self.assertNotIn("core.conversation_state", joined)
        self.assertNotIn("voice", joined)
        self.assertNotIn("import main", joined)

    def _fresh_runtime_link_import(self):
        for module_name in list(sys.modules):
            if module_name.startswith("core.services.runtime_link"):
                del sys.modules[module_name]

        for module_name in FORBIDDEN_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.services.runtime_link")


RUNTIME_LINK_FOUNDATION_COMPONENTS = (
    ("core.services.runtime_store", "RuntimeStore"),
    ("core.services.runtime", "AgentRuntime"),
    ("core.adapters.runtime", "RuntimeBridgeAdapter"),
    ("core.services.runtime_link", "RuntimeLinkConfig"),
    ("core.services.runtime_link", "RuntimeSubmissionHarness"),
)


class RuntimeLinkPhaseReviewTests(unittest.TestCase):
    PHASE_GOAL_ID = "runtime-link-phase-review-goal"

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "phase_review_state.json"
        self.config = RuntimeLinkConfig(store_path=self.store_path)
        self.harness = RuntimeSubmissionHarness()

    def _phase_goal(self):
        return GoalRequest(
            goal_id=self.PHASE_GOAL_ID,
            title="runtime-link-phase-review",
            objective="Verify runtime linkage foundation",
            constraints=[],
            acceptance_criteria=["foundation_verified"],
        )

    def test_runtime_link_phase_review_composed_path_is_complete(self):
        for module_name, symbol in RUNTIME_LINK_FOUNDATION_COMPONENTS:
            module = importlib.import_module(module_name)
            with self.subTest(module=module_name, symbol=symbol):
                self.assertTrue(hasattr(module, symbol))

        adapter = create_runtime_bridge(self.config)
        composition = describe_runtime_link(self.config)

        self.assertIsInstance(adapter, RuntimeBridgeAdapter)
        self.assertIsInstance(adapter, RuntimeBridgePort)
        self.assertEqual(
            composition["direction"],
            "store->runtime->adapter->port",
        )
        self.assertEqual(
            composition["components"],
            ["RuntimeStore", "AgentRuntime", "RuntimeBridgeAdapter"],
        )

    def test_runtime_link_phase_review_submit_goal_persists_real_run_record(self):
        goal = self._phase_goal()
        result = self.harness.submit_goal(self.config, goal)

        store = RuntimeStore(self.store_path)
        persisted = store.get_run(result["run_id"])

        self.assertIsInstance(persisted, RunRecord)
        self.assertIsNotNone(persisted)
        self.assertEqual(persisted.run_id, goal.goal_id)
        self.assertEqual(persisted.run_id, result["run_id"])
        self.assertEqual(persisted.status, result["run_status"])
        self.assertTrue(self.store_path.exists())

    def test_runtime_link_phase_review_summary_does_not_fake_success(self):
        result = self.harness.submit_goal(self.config, self._phase_goal())
        summary = result["summary"]

        expected_ok = (
            summary["inspect_matches_submitted"]
            and summary["persisted_matches_submitted"]
            and result["persisted_matches_submitted"]
        )

        self.assertEqual(result["ok"], expected_ok)
        self.assertTrue(result["ok"])
        self.assertTrue(summary["inspect_matches_submitted"])
        self.assertTrue(summary["persisted_matches_submitted"])

    def test_runtime_link_phase_review_invalid_config_fail_closed(self):
        with self.assertRaises(ValueError):
            self.harness.submit_goal(_config("   "), self._phase_goal())

        self.assertFalse(self.store_path.exists())

    def test_runtime_link_phase_review_invalid_goal_fail_closed(self):
        with self.assertRaises(ValueError):
            self.harness.submit_goal(self.config, object())

        self.assertFalse(self.store_path.exists())

    def test_runtime_link_phase_review_has_no_forbidden_coupling(self):
        before = set(sys.modules)
        self._fresh_runtime_link_foundation_import()
        newly_loaded = set(sys.modules) - before

        forbidden = {
            name
            for name in newly_loaded
            if name in FORBIDDEN_MODULES or name == "main"
        }
        self.assertEqual(forbidden, set())

    def test_runtime_link_phase_review_import_has_no_side_effects(self):
        temp_dir = Path(self._tmpdir.name) / "phase-review-import"
        temp_dir.mkdir()
        before = set(temp_dir.iterdir())

        self._fresh_runtime_link_foundation_import()

        after = set(temp_dir.iterdir())
        self.assertEqual(after, before)
        self.assertFalse(self.store_path.exists())

    def _fresh_runtime_link_foundation_import(self):
        for module_name in list(sys.modules):
            if module_name in RUNTIME_SUBMISSION_CHAIN_MODULES:
                del sys.modules[module_name]

        for module_name in FORBIDDEN_MODULES | {"main"}:
            sys.modules.pop(module_name, None)

        for module_name in RUNTIME_SUBMISSION_CHAIN_MODULES:
            importlib.import_module(module_name)


class RuntimePlanningHarnessTests(unittest.TestCase):
    HARNESS_GOAL_ID = "runtime-planning-harness-goal"

    EXPECTED_RESULT_KEYS = {
        "ok",
        "run_id",
        "runtime_submission",
        "planning_package",
        "planning_complete",
        "execution_complete",
        "persisted_plan",
        "error_message",
    }

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "runtime_state.json"
        self.config = RuntimeLinkConfig(store_path=self.store_path)
        self.harness = RuntimePlanningHarness()

    def _harness_goal(self):
        return GoalRequest(
            goal_id=self.HARNESS_GOAL_ID,
            title="runtime-planning-harness",
            objective="Submit run and compose planning drafts",
            constraints=["no execution"],
            acceptance_criteria=["planning_package_created"],
        )

    def test_valid_submit_and_planning_path(self):
        goal = self._harness_goal()
        result = self.harness.submit_and_plan(self.config, goal)

        self.assertEqual(set(result.keys()), self.EXPECTED_RESULT_KEYS)
        self.assertTrue(result["ok"])
        self.assertIsNone(result["error_message"])
        self.assertEqual(result["run_id"], self.HARNESS_GOAL_ID)
        self.assertFalse(result["planning_complete"])
        self.assertFalse(result["execution_complete"])
        self.assertFalse(result["persisted_plan"])

        self.assertEqual(result["runtime_submission"]["goal_title"], goal.title)
        self.assertEqual(result["runtime_submission"]["run_id"], goal.goal_id)
        self.assertTrue(result["runtime_submission"]["persisted_matches_submitted"])

        package = result["planning_package"]
        self.assertEqual(package["composition"], "planning_chain")
        self.assertEqual(package["run_id"], goal.goal_id)
        self.assertEqual(package["plan_draft"]["draft"]["status"], "draft")
        self.assertEqual(len(package["task_draft"]["tasks"]), 1)
        self.assertEqual(len(package["action_draft"]["actions"]), 1)
        self.assertTrue(self.store_path.exists())

    def test_run_persisted_but_plan_task_action_not_persisted(self):
        result = self.harness.submit_and_plan(self.config, self._harness_goal())

        store = RuntimeStore(self.store_path)
        persisted_run = store.get_run(result["run_id"])

        self.assertIsNotNone(persisted_run)
        self.assertEqual(persisted_run.run_id, result["run_id"])

        with self.store_path.open(encoding="utf-8") as handle:
            state = json.load(handle)

        self.assertEqual(len(state["runs"]), 1)
        self.assertEqual(state["plans"], [])
        self.assertEqual(state["tasks"], [])
        self.assertEqual(state["actions"], [])

        plan_id = result["planning_package"]["plan_id"]
        self.assertIsNone(store.get_plan(plan_id))
        self.assertEqual(store.list_tasks(result["run_id"]), [])

    def test_planning_harness_statuses_remain_draft_and_proposed(self):
        result = self.harness.submit_and_plan(self.config, self._harness_goal())
        package = result["planning_package"]

        self.assertEqual(package["plan_draft"]["draft"]["status"], "draft")

        for task in package["task_draft"]["tasks"]:
            with self.subTest(task_id=task["task_id"]):
                self.assertEqual(task["status"], "draft")
                self.assertFalse(task["executable"])
                self.assertFalse(task["completed"])

        for action in package["action_draft"]["actions"]:
            with self.subTest(action_id=action["action_id"]):
                self.assertEqual(action["status"], "proposed")
                self.assertFalse(action["executable"])
                self.assertFalse(action["executed"])

    def test_planning_harness_invalid_config_fail_closed(self):
        with self.assertRaises(ValueError):
            self.harness.submit_and_plan(_config("   "), self._harness_goal())

        self.assertFalse(self.store_path.exists())

    def test_planning_harness_invalid_goal_fail_closed(self):
        with self.assertRaises(ValueError):
            self.harness.submit_and_plan(self.config, object())

        self.assertFalse(self.store_path.exists())

    def test_planning_harness_result_is_deterministic(self):
        goal = self._harness_goal()
        config_a = RuntimeLinkConfig(
            store_path=Path(self._tmpdir.name) / "planning_a.json",
        )
        config_b = RuntimeLinkConfig(
            store_path=Path(self._tmpdir.name) / "planning_b.json",
        )

        first = self.harness.submit_and_plan(config_a, goal)
        second = self.harness.submit_and_plan(config_b, goal)

        self.assertEqual(first, second)
        self.assertTrue(first["ok"])

    def test_planning_harness_has_no_forbidden_imports(self):
        source = (self.root / "core/services/runtime_link.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertIn("core.services.planning_chain", joined)
        self.assertNotIn("core.orchestrator", joined)
        self.assertNotIn("core.conversation_state", joined)
        self.assertNotIn("ai.reasoning_engine", joined)
        self.assertNotIn("ai.planner", joined)
        self.assertNotIn("import main", joined)
        self.assertNotIn("voice", joined)

    def test_planning_harness_does_not_claim_execution_complete(self):
        result = self.harness.submit_and_plan(self.config, self._harness_goal())
        package = result["planning_package"]

        self.assertFalse(result["planning_complete"])
        self.assertFalse(result["execution_complete"])
        self.assertFalse(result["persisted_plan"])
        self.assertFalse(package["planning_complete"])
        self.assertFalse(package["execution_complete"])
        self.assertFalse(package["plan_draft"]["planning_complete"])
        self.assertFalse(package["task_draft"]["task_execution_complete"])
        self.assertFalse(package["action_draft"]["action_execution_complete"])


class RuntimePlanningHarnessPhaseExitReviewTests(unittest.TestCase):
    EXIT_GOAL_ID = "runtime-planning-phase-exit-goal"

    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "planning_phase_exit_state.json"
        self.config = RuntimeLinkConfig(store_path=self.store_path)
        self.harness = RuntimePlanningHarness()

    def _exit_goal(self):
        return GoalRequest(
            goal_id=self.EXIT_GOAL_ID,
            title="runtime-planning-phase-exit",
            objective="Verify runtime planning harness exit readiness",
            constraints=["no execution"],
            acceptance_criteria=["planning_harness_verified"],
        )

    def test_runtime_planning_harness_exit_wires_submission_and_chain(self):
        result = self.harness.submit_and_plan(self.config, self._exit_goal())

        self.assertTrue(result["ok"])
        self.assertIn("runtime_submission", result)
        self.assertIn("planning_package", result)
        self.assertEqual(result["planning_package"]["composition"], "planning_chain")
        self.assertEqual(
            result["runtime_submission"]["run_id"],
            result["planning_package"]["run_id"],
        )

    def test_runtime_planning_harness_exit_persists_run_only(self):
        result = self.harness.submit_and_plan(self.config, self._exit_goal())

        store = RuntimeStore(self.store_path)
        payload = json.loads(self.store_path.read_text(encoding="utf-8"))

        self.assertIsNotNone(store.get_run(result["run_id"]))
        self.assertEqual(len(payload["runs"]), 1)
        self.assertEqual(payload["plans"], [])
        self.assertEqual(payload["tasks"], [])
        self.assertEqual(payload["actions"], [])

    def test_runtime_planning_harness_exit_has_no_orchestrator_coupling(self):
        source = (self.root / "core/services/runtime_link.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertNotIn("core.orchestrator", joined)
        self.assertNotIn("ai.reasoning_engine", joined)
        self.assertNotIn("import main", joined)


class ExecutionFoundationExitReviewTests(unittest.TestCase):
    EXIT_GOAL_ID = "execution-foundation-exit-goal"

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.store_path = Path(self._tmpdir.name) / "execution_foundation_exit_state.json"
        self.config = RuntimeLinkConfig(store_path=self.store_path)

    def _exit_goal(self):
        return GoalRequest(
            goal_id=self.EXIT_GOAL_ID,
            title="execution-foundation-exit",
            objective="Verify runtime-linked execution foundation chain",
            constraints=["no execution"],
            acceptance_criteria=["execution_foundation_verified"],
        )

    def test_execution_foundation_exit_runtime_chain_to_readiness_gate(self):
        goal = self._exit_goal()
        submission = RuntimeSubmissionHarness().submit_goal(self.config, goal)
        persisted = RuntimeStore(self.store_path).get_run(submission["run_id"])
        package = create_planning_chain().compose(persisted)
        selection = ActionSelectionService().select_next(package["action_draft"])
        readiness = ActionReadinessGate().assess(selection)

        self.assertTrue(submission["ok"])
        self.assertEqual(submission["run_id"], goal.goal_id)
        self.assertEqual(package["run_id"], goal.goal_id)
        self.assertEqual(selection["run_id"], goal.goal_id)
        self.assertEqual(readiness["run_id"], goal.goal_id)
        self.assertFalse(readiness["ready"])
        self.assertTrue(readiness["blocked"])

    def test_execution_foundation_exit_runtime_store_persists_run_not_actions(self):
        RuntimePlanningHarness().submit_and_plan(self.config, self._exit_goal())
        selection = ActionSelectionService().select_next(
            create_planning_chain().compose(
                RuntimeStore(self.store_path).get_run(self.EXIT_GOAL_ID),
            )["action_draft"],
        )
        payload = json.loads(self.store_path.read_text(encoding="utf-8"))

        self.assertEqual(len(payload["runs"]), 1)
        self.assertEqual(payload["actions"], [])
        self.assertEqual(selection["selected_action"]["status"], "selected")
        self.assertFalse(selection["selected_action"]["executed"])

    def test_execution_foundation_exit_runtime_link_has_no_main_or_reasoning_coupling(self):
        source = (Path(__file__).resolve().parents[1] / "core/services/runtime_link.py").read_text(
            encoding="utf-8",
        )
        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined = "\n".join(import_lines)

        self.assertNotIn("import main", joined)
        self.assertNotIn("ai.reasoning_engine", joined)
        self.assertNotIn("core.orchestrator", joined)


if __name__ == "__main__":
    unittest.main()
