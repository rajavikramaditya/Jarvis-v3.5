import importlib
import sys
import tempfile
import unittest
from pathlib import Path


PROTECTED_MODULES = {
    "main",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.orchestrator",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.diagnostics",
    "core.semantic_memory",
    "modules.memory_system",
    "plugins.file_plugin",
    "agents.code_agent",
}


class MemoryBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_importing_memory_service_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_memory_service_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_memory_service_does_not_import_protected_modules(self):
        self._fresh_memory_service_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_memory_service_creates_no_files(self):
        memory = self._fresh_memory_service_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory.json"

            memory.MemoryService(path)

            self.assertFalse(path.exists())

    def test_constructing_memory_service_with_audit_creates_no_files(self):
        memory = self._fresh_memory_service_import()
        memory_audit = importlib.import_module("core.services.memory_audit")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory.json"
            audit_path = Path(temp_dir) / "memory_audit.jsonl"
            audit_log = memory_audit.MemoryAuditLog(audit_path)

            memory.MemoryService(path, audit_log=audit_log)

            self.assertFalse(path.exists())
            self.assertFalse(audit_path.exists())

    def test_importing_memory_query_service_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_memory_query_service_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_memory_query_service_does_not_import_protected_modules(self):
        self._fresh_memory_query_service_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_memory_query_service_creates_no_files(self):
        memory = self._fresh_memory_service_import()
        memory_query = importlib.import_module("core.services.memory_query")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory.json"
            service = memory.MemoryService(path)

            memory_query.MemoryQueryService(service)

            self.assertFalse(path.exists())

    def test_importing_memory_condense_service_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_memory_condense_service_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_memory_condense_service_does_not_import_protected_modules(self):
        self._fresh_memory_condense_service_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_memory_condense_service_creates_no_files(self):
        memory_condense = self._fresh_memory_condense_service_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            memory_condense.MemoryCondenseService()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_memory_pipeline_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_memory_pipeline_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_memory_pipeline_does_not_import_protected_modules(self):
        self._fresh_memory_pipeline_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_memory_pipeline_creates_no_files(self):
        memory_pipeline = self._fresh_memory_pipeline_import()
        memory = importlib.import_module("core.services.memory")
        memory_query = importlib.import_module("core.services.memory_query")
        memory_condense = importlib.import_module("core.services.memory_condense")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory.json"
            service = memory.MemoryService(path)
            query_service = memory_query.MemoryQueryService(service)
            condense_service = memory_condense.MemoryCondenseService()

            memory_pipeline.MemoryRetrievalPipeline(
                service,
                query_service,
                condense_service,
            )

            self.assertFalse(path.exists())

    def test_importing_memory_audit_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_memory_audit_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_memory_audit_does_not_import_protected_modules(self):
        self._fresh_memory_audit_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_memory_audit_creates_no_files(self):
        memory_audit = self._fresh_memory_audit_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory_audit.jsonl"

            memory_audit.MemoryAuditLog(path)

            self.assertFalse(path.exists())

    def test_importing_memory_cache_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_memory_cache_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_memory_cache_does_not_import_protected_modules(self):
        self._fresh_memory_cache_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_memory_cache_creates_no_files(self):
        memory_cache = self._fresh_memory_cache_import()

        with tempfile.TemporaryDirectory() as temp_dir:
            before = set(Path(temp_dir).iterdir())

            memory_cache.MemoryCache()

            after = set(Path(temp_dir).iterdir())
            self.assertEqual(after, before)

    def test_importing_memory_context_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_memory_context_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_memory_context_does_not_import_protected_modules(self):
        self._fresh_memory_context_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_memory_context_creates_no_files(self):
        memory_context = self._fresh_memory_context_import()
        memory = importlib.import_module("core.services.memory")
        memory_query = importlib.import_module("core.services.memory_query")
        memory_condense = importlib.import_module("core.services.memory_condense")
        memory_pipeline = importlib.import_module("core.services.memory_pipeline")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory.json"
            service = memory.MemoryService(path)
            query_service = memory_query.MemoryQueryService(service)
            condense_service = memory_condense.MemoryCondenseService()
            pipeline = memory_pipeline.MemoryRetrievalPipeline(
                service,
                query_service,
                condense_service,
            )

            memory_context.MemoryContextService(pipeline)

            self.assertFalse(path.exists())

    def test_importing_profile_recall_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_profile_recall_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_profile_recall_does_not_import_protected_modules(self):
        self._fresh_profile_recall_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_profile_recall_creates_no_files(self):
        profile_recall = self._fresh_profile_recall_import()
        memory = importlib.import_module("core.services.memory")
        memory_query = importlib.import_module("core.services.memory_query")
        memory_condense = importlib.import_module("core.services.memory_condense")
        memory_pipeline = importlib.import_module("core.services.memory_pipeline")
        memory_context = importlib.import_module("core.services.memory_context")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory.json"
            service = memory.MemoryService(path)
            query_service = memory_query.MemoryQueryService(service)
            condense_service = memory_condense.MemoryCondenseService()
            pipeline = memory_pipeline.MemoryRetrievalPipeline(
                service,
                query_service,
                condense_service,
            )
            context = memory_context.MemoryContextService(pipeline)

            profile_recall.ProfileRecallService(context)

            self.assertFalse(path.exists())

    def test_importing_episodic_recall_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_episodic_recall_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_episodic_recall_does_not_import_protected_modules(self):
        self._fresh_episodic_recall_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_episodic_recall_creates_no_files(self):
        episodic_recall = self._fresh_episodic_recall_import()
        memory = importlib.import_module("core.services.memory")
        memory_query = importlib.import_module("core.services.memory_query")
        memory_condense = importlib.import_module("core.services.memory_condense")
        memory_pipeline = importlib.import_module("core.services.memory_pipeline")
        memory_context = importlib.import_module("core.services.memory_context")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory.json"
            service = memory.MemoryService(path)
            query_service = memory_query.MemoryQueryService(service)
            condense_service = memory_condense.MemoryCondenseService()
            pipeline = memory_pipeline.MemoryRetrievalPipeline(
                service,
                query_service,
                condense_service,
            )
            context = memory_context.MemoryContextService(pipeline)

            episodic_recall.EpisodicRecallService(context)

            self.assertFalse(path.exists())

    def test_importing_semantic_recall_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_semantic_recall_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_semantic_recall_does_not_import_protected_modules(self):
        self._fresh_semantic_recall_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_semantic_recall_creates_no_files(self):
        semantic_recall = self._fresh_semantic_recall_import()
        memory = importlib.import_module("core.services.memory")
        memory_query = importlib.import_module("core.services.memory_query")
        memory_condense = importlib.import_module("core.services.memory_condense")
        memory_pipeline = importlib.import_module("core.services.memory_pipeline")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory.json"
            service = memory.MemoryService(path)
            query_service = memory_query.MemoryQueryService(service)
            condense_service = memory_condense.MemoryCondenseService()
            pipeline = memory_pipeline.MemoryRetrievalPipeline(
                service,
                query_service,
                condense_service,
            )

            semantic_recall.SemanticRecallService(pipeline)

            self.assertFalse(path.exists())

    def test_importing_project_state_recall_has_no_side_effects(self):
        before = self._runtime_state_snapshot()

        self._fresh_project_state_recall_import()

        after = self._runtime_state_snapshot()

        self.assertEqual(after, before)

    def test_importing_project_state_recall_does_not_import_protected_modules(self):
        self._fresh_project_state_recall_import()

        imported = PROTECTED_MODULES & set(sys.modules)

        self.assertEqual(imported, set())

    def test_constructing_project_state_recall_creates_no_files(self):
        project_state_recall = self._fresh_project_state_recall_import()
        memory = importlib.import_module("core.services.memory")
        memory_query = importlib.import_module("core.services.memory_query")
        memory_condense = importlib.import_module("core.services.memory_condense")
        memory_pipeline = importlib.import_module("core.services.memory_pipeline")

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory.json"
            service = memory.MemoryService(path)
            query_service = memory_query.MemoryQueryService(service)
            condense_service = memory_condense.MemoryCondenseService()
            pipeline = memory_pipeline.MemoryRetrievalPipeline(
                service,
                query_service,
                condense_service,
            )

            project_state_recall.ProjectStateRecallService(pipeline)

            self.assertFalse(path.exists())

    def _fresh_memory_service_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.memory")

    def _fresh_memory_query_service_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.memory_query")

    def _fresh_memory_condense_service_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.memory_condense")

    def _fresh_memory_pipeline_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.memory_pipeline")

    def _fresh_memory_audit_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.memory_audit")

    def _fresh_memory_cache_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.memory_cache")

    def _fresh_memory_context_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.memory_context")

    def _fresh_profile_recall_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.profile_recall")

    def _fresh_episodic_recall_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.episodic_recall")

    def _fresh_semantic_recall_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.semantic_recall")

    def _fresh_project_state_recall_import(self):
        self._clear_services_and_protected_modules()
        return importlib.import_module("core.services.project_state_recall")

    def _clear_services_and_protected_modules(self):
        for module_name in list(sys.modules):
            if module_name == "core.services" or module_name.startswith(
                "core.services."
            ):
                del sys.modules[module_name]

        for module_name in PROTECTED_MODULES:
            sys.modules.pop(module_name, None)

    def _runtime_state_snapshot(self):
        patterns = [
            "data/semantic/*.db",
            "data/semantic/*.db-*",
            "data/memory/*.db",
            "data/memory/*.db-*",
            "data/cache/*",
            "data/packets/*",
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
