import inspect
import unittest
from typing import Protocol

from core.ports.execution import ArtifactStore, ExecutionEnvironment, Sandbox


class ExecutionPortContractsTests(unittest.TestCase):
    def test_ports_are_importable(self):
        self.assertTrue(ArtifactStore)
        self.assertTrue(Sandbox)
        self.assertTrue(ExecutionEnvironment)

    def test_ports_are_protocols(self):
        for protocol in [ArtifactStore, Sandbox, ExecutionEnvironment]:
            with self.subTest(protocol=protocol.__name__):
                self.assertTrue(issubclass(protocol, Protocol))

    def test_artifact_store_exposes_expected_methods(self):
        self.assertTrue(hasattr(ArtifactStore, "put_bytes"))
        self.assertTrue(hasattr(ArtifactStore, "get"))
        self.assertTrue(hasattr(ArtifactStore, "describe"))

    def test_sandbox_exposes_expected_methods(self):
        self.assertTrue(hasattr(Sandbox, "run"))

    def test_execution_environment_exposes_expected_methods(self):
        self.assertTrue(hasattr(ExecutionEnvironment, "prepare"))
        self.assertTrue(hasattr(ExecutionEnvironment, "cleanup"))

    def test_artifact_store_method_signatures(self):
        put_bytes = inspect.signature(ArtifactStore.put_bytes)
        get = inspect.signature(ArtifactStore.get)
        describe = inspect.signature(ArtifactStore.describe)

        self.assertEqual(
            list(put_bytes.parameters),
            ["self", "name", "data", "metadata"],
        )
        self.assertIsNone(put_bytes.parameters["metadata"].default)
        self.assertEqual(put_bytes.return_annotation, dict)

        self.assertEqual(list(get.parameters), ["self", "artifact_id"])
        self.assertEqual(get.return_annotation, bytes)

        self.assertEqual(list(describe.parameters), ["self", "artifact_id"])
        self.assertEqual(describe.return_annotation, dict)

    def test_sandbox_method_signatures(self):
        run = inspect.signature(Sandbox.run)

        self.assertEqual(list(run.parameters), ["self", "spec"])
        self.assertEqual(run.return_annotation, dict)

    def test_execution_environment_method_signatures(self):
        prepare = inspect.signature(ExecutionEnvironment.prepare)
        cleanup = inspect.signature(ExecutionEnvironment.cleanup)

        self.assertEqual(list(prepare.parameters), ["self", "context"])
        self.assertIsNone(prepare.parameters["context"].default)
        self.assertEqual(prepare.return_annotation, dict)

        self.assertEqual(list(cleanup.parameters), ["self", "environment_id"])
        self.assertEqual(cleanup.return_annotation, dict)

    def test_no_implementation_classes_are_added(self):
        import core.ports.execution as execution_ports

        public_classes = {
            name
            for name, value in vars(execution_ports).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == execution_ports.__name__
        }

        self.assertEqual(
            public_classes,
            {"ArtifactStore", "Sandbox", "ExecutionEnvironment"},
        )


if __name__ == "__main__":
    unittest.main()
