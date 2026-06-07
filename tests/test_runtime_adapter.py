import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from core.adapters.runtime import RuntimeBridgeAdapter
from core.contracts.runtime import GoalRequest, RunRecord
from core.ports.runtime import RuntimeBridgePort
from core.services.runtime import AgentRuntime
from core.services.runtime_store import RuntimeStore


# Modules that the runtime bridge adapter must never pull in.
LEGACY_MODULES = {
    "main",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.orchestrator",
    "core.conversation_state",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.diagnostics",
    "core.semantic_memory",
    "core.services.voice_runtime_bridge",
    "core.adapters.voice_runtime",
    "modules.memory_system",
    "plugins.file_plugin",
    "agents.code_agent",
}


def _goal(title="Build report", objective="Produce a runtime audit report"):
    return GoalRequest(
        title=title,
        objective=objective,
        constraints=[],
        acceptance_criteria=["report exists"],
    )


class RuntimeBridgeAdapterTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        store = RuntimeStore(Path(self._tmpdir.name) / "runtime_state.json")
        self.runtime = AgentRuntime(store)
        self.adapter = RuntimeBridgeAdapter(self.runtime)

    # ----- construction guards -----

    def test_requires_agent_runtime(self):
        with self.assertRaises(ValueError):
            RuntimeBridgeAdapter(object())

    def test_requires_non_empty_actor_id(self):
        with self.assertRaises(ValueError):
            RuntimeBridgeAdapter(self.runtime, actor_id="   ")

    # ----- protocol satisfaction -----

    def test_adapter_satisfies_runtime_bridge_port(self):
        self.assertIsInstance(self.adapter, RuntimeBridgePort)

    # ----- submit_run path -----

    def test_submit_run_creates_persisted_run(self):
        goal = _goal()
        run = self.adapter.submit_run(goal)

        self.assertIsInstance(run, RunRecord)
        self.assertEqual(run.run_id, goal.goal_id)
        self.assertEqual(run.status, "pending")
        self.assertEqual(run.title, goal.title)

        # Persisted through the existing runtime/store direction.
        self.assertIsNotNone(self.runtime.get_run(run.run_id))

    def test_submit_run_rejects_non_goal(self):
        with self.assertRaises(ValueError):
            self.adapter.submit_run({"title": "not-a-goal"})

    # ----- inspect_run path -----

    def test_inspect_run_returns_existing_run(self):
        run = self.adapter.submit_run(_goal())
        fetched = self.adapter.inspect_run(run.run_id)

        self.assertIsInstance(fetched, RunRecord)
        self.assertEqual(fetched.run_id, run.run_id)

    def test_inspect_run_unknown_id_fails_closed(self):
        with self.assertRaises(ValueError):
            self.adapter.inspect_run("does-not-exist")

    def test_inspect_run_empty_id_fails_closed(self):
        with self.assertRaises(ValueError):
            self.adapter.inspect_run("   ")

    def test_inspect_run_non_string_id_fails_closed(self):
        with self.assertRaises(ValueError):
            self.adapter.inspect_run(None)

    # ----- describe() determinism -----

    def test_describe_is_deterministic(self):
        first = self.adapter.describe()
        second = self.adapter.describe()

        self.assertEqual(first, second)
        self.assertEqual(
            first,
            {
                "adapter": "RuntimeBridgeAdapter",
                "port": "RuntimeBridgePort",
                "runtime": "AgentRuntime",
                "store": "RuntimeStore",
                "direction": "port->adapter->runtime->store",
                "fail_closed": True,
                "operations": ["submit_run", "inspect_run", "describe"],
            },
        )

    # ----- import boundaries -----

    def test_adapter_has_no_forbidden_imports(self):
        source = (self.root / "core/adapters/runtime.py").read_text(encoding="utf-8")

        import_lines = [
            line
            for line in source.splitlines()
            if line.startswith("import ") or line.startswith("from ")
        ]
        joined_imports = "\n".join(import_lines)

        self.assertNotIn("core.orchestrator", joined_imports)
        self.assertNotIn("core.conversation_state", joined_imports)
        self.assertNotIn("voice", joined_imports)
        self.assertNotIn("import main", joined_imports)
        self.assertNotIn("ai.reasoning_engine", joined_imports)
        self.assertNotIn("core.services.voice_runtime_bridge", joined_imports)
        self.assertNotIn("core.adapters.voice_runtime", joined_imports)

    def test_adapter_imports_without_legacy_modules(self):
        for module_name in {"core.adapters.runtime"} | LEGACY_MODULES:
            sys.modules.pop(module_name, None)

        importlib.import_module("core.adapters.runtime")

        self.assertEqual(LEGACY_MODULES & set(sys.modules), set())


if __name__ == "__main__":
    unittest.main()
