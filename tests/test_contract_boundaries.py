import importlib
import sys
import unittest
from pathlib import Path


PROTECTED_MODULES = {
    "main",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "core.orchestrator",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.diagnostics",
    "modules.memory_system",
    "plugins.file_plugin",
    "agents.code_agent",
}

EXPECTED_CONTRACTS = {
    "ActionRecord",
    "ApprovalDecision",
    "ApprovalRequest",
    "AuditRecord",
    "ArtifactLink",
    "ArtifactManifest",
    "ArtifactRecord",
    "CondenseReport",
    "FeatureFlags",
    "GoalRequest",
    "MemoryBundle",
    "MemoryItem",
    "MemoryQuery",
    "MetricRecord",
    "ModelSettings",
    "PacketEnvelope",
    "PathSettings",
    "PlanRecord",
    "RiskLevel",
    "RunRecord",
    "Settings",
    "TaskRecord",
    "TraceRecord",
    "VerificationResult",
}


class ContractBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_importing_contracts_does_not_import_runtime_modules(self):
        self._fresh_contract_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_all_expected_contract_classes_are_importable(self):
        contracts = self._fresh_contract_import()

        for name in EXPECTED_CONTRACTS:
            with self.subTest(name=name):
                self.assertTrue(hasattr(contracts, name))

        self.assertEqual(set(contracts.__all__), EXPECTED_CONTRACTS)

    def test_contract_import_creates_no_runtime_state_files(self):
        before = self._runtime_state_snapshot()

        self._fresh_contract_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def _fresh_contract_import(self):
        for module_name in list(sys.modules):
            if module_name == "core.contracts" or module_name.startswith(
                "core.contracts."
            ):
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

        return importlib.import_module("core.contracts")

    def _runtime_state_snapshot(self):
        patterns = [
            "data/semantic/*.db",
            "data/semantic/*.db-*",
            "data/memory/*.db",
            "data/memory/*.db-*",
            "data/cache/*",
            "*.log",
        ]
        found = set()

        for pattern in patterns:
            for path in self.root.glob(pattern):
                if path.is_file():
                    found.add(path.relative_to(self.root).as_posix())

        return found


if __name__ == "__main__":
    unittest.main()
