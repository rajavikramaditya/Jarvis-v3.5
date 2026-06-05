import tempfile
import unittest
from pathlib import Path

from core.services.runtime_store import RuntimeStore
from core.services.tool_result_artifacts import ToolResultArtifactRegistrar


class ToolResultArtifactRegistrarTests(unittest.TestCase):
    def test_dry_run_result_registers_artifact_metadata(self):
        with self._workspace() as context:
            registered = context["registrar"].register_result(
                "action-1",
                self._result("dry_run", True, "read_allowed"),
            )

            artifact = registered["artifact"]
            self.assertEqual(artifact["kind"], "trace")
            self.assertEqual(artifact["bytes"], 0)
            self.assertEqual(artifact["producer_kind"], "action")
            self.assertEqual(artifact["producer_id"], "action-1")
            self.assertEqual(artifact["metadata"]["action_id"], "action-1")
            self.assertEqual(artifact["metadata"]["status"], "dry_run")
            self.assertEqual(artifact["metadata"]["allowed"], True)
            self.assertEqual(artifact["metadata"]["reason"], "read_allowed")
            self.assertEqual(artifact["metadata"]["operation"], "exists")
            self.assertEqual(artifact["metadata"]["tool"], "legacy.file.exists")

    def test_blocked_result_registers_artifact_metadata(self):
        with self._workspace() as context:
            registered = context["registrar"].register_result(
                "action-1",
                self._result("blocked", False, "approval_required"),
            )

            artifact = registered["artifact"]
            self.assertEqual(artifact["metadata"]["status"], "blocked")
            self.assertEqual(artifact["metadata"]["allowed"], False)
            self.assertEqual(artifact["metadata"]["reason"], "approval_required")

    def test_artifact_is_linked_to_action_id(self):
        with self._workspace() as context:
            registered = context["registrar"].register_result(
                "action-1",
                self._result("dry_run", True, "read_allowed"),
            )

            links = context["store"].list_artifact_links(parent_id="action-1")

            self.assertEqual(len(links), 1)
            self.assertEqual(links[0].parent_id, "action-1")
            self.assertEqual(links[0].child_id, registered["artifact"]["artifact_id"])
            self.assertEqual(links[0].relation, "tool_result")

    def test_artifact_survives_new_runtime_store_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "runtime_store.json"
            first_store = RuntimeStore(path)
            registered = ToolResultArtifactRegistrar(first_store).register_result(
                "action-1",
                self._result("dry_run", True, "read_allowed"),
            )

            second_store = RuntimeStore(path)
            artifact = second_store.get_artifact(registered["artifact"]["artifact_id"])
            links = second_store.list_artifact_links(parent_id="action-1")
            manifest = second_store.get_artifact_manifest(
                registered["manifest"]["manifest_id"],
            )

            self.assertEqual(artifact.to_dict(), registered["artifact"])
            self.assertEqual(links[0].to_dict(), registered["link"])
            self.assertEqual(manifest.to_dict(), registered["manifest"])

    def test_no_artifact_file_or_byte_writing(self):
        with self._workspace() as context:
            context["registrar"].register_result(
                "action-1",
                self._result("dry_run", True, "read_allowed"),
            )

            files = [
                path.name
                for path in context["root"].iterdir()
                if path.is_file()
            ]
            self.assertEqual(files, ["runtime_store.json"])

    def test_register_result_rejects_invalid_result(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["registrar"].register_result("action-1", object())

            self.assertEqual(str(error.exception), "result_must_be_dict")

    def test_register_result_rejects_missing_action_id(self):
        with self._workspace() as context:
            with self.assertRaises(ValueError) as error:
                context["registrar"].register_result("", self._result())

            self.assertEqual(str(error.exception), "missing_action_id")

    def test_rejects_invalid_runtime_store(self):
        with self.assertRaises(ValueError) as error:
            ToolResultArtifactRegistrar(object())

        self.assertEqual(str(error.exception), "runtime_store_must_be_runtime_store")

    def _workspace(self):
        return _ToolResultArtifactWorkspace()

    def _result(self, status="dry_run", allowed=True, reason="read_allowed"):
        return {
            "status": status,
            "allowed": allowed,
            "reason": reason,
            "operation": "exists",
            "tool": "legacy.file.exists",
            "risk_level": "read",
        }


class _ToolResultArtifactWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.store = RuntimeStore(self.root / "runtime_store.json")
        self.registrar = ToolResultArtifactRegistrar(self.store)
        return {
            "root": self.root,
            "store": self.store,
            "registrar": self.registrar,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
