import tempfile
import unittest
from pathlib import Path

from core.adapters.legacy import LegacyToolAdapter
from core.foundation.packet_store import PacketStore
from core.foundation.trace_recorder import TraceRecorder
from tests.support.read_only_file_tool import ReadOnlyFileTool


class LegacyToolAdapterFilePluginTests(unittest.TestCase):
    def test_exists_matches_direct_file_plugin_result(self):
        with self._workspace() as context:
            target = context["workspace"] / "sample.txt"
            target.write_text("hello", encoding="utf-8")

            direct = context["plugin"].exists("sample.txt")
            adapted = context["adapter"].invoke(
                {"operation": "exists", "path": "sample.txt"}
            )

            self.assertEqual(self._stable_packet(adapted), self._stable_packet(direct))

    def test_read_file_matches_direct_file_plugin_result(self):
        with self._workspace() as context:
            target = context["workspace"] / "sample.txt"
            target.write_text("hello adapter", encoding="utf-8")

            direct = context["plugin"].read_file("sample.txt")
            adapted = context["adapter"].invoke(
                {"operation": "read_file", "path": "sample.txt"}
            )

            self.assertEqual(self._stable_packet(adapted), self._stable_packet(direct))

    def test_list_folder_matches_direct_file_plugin_result(self):
        with self._workspace() as context:
            (context["workspace"] / "a.txt").write_text("a", encoding="utf-8")
            (context["workspace"] / "b.txt").write_text("b", encoding="utf-8")

            direct = context["plugin"].list_folder("")
            adapted = context["adapter"].invoke(
                {"operation": "list_folder", "path": ""}
            )

            direct_stable = self._stable_packet(direct)
            adapted_stable = self._stable_packet(adapted)
            direct_stable["data"]["items"] = sorted(direct_stable["data"]["items"])
            adapted_stable["data"]["items"] = sorted(adapted_stable["data"]["items"])

            self.assertEqual(adapted_stable, direct_stable)

    def test_unknown_operation_returns_structured_failure(self):
        with self._workspace() as context:
            result = context["adapter"].invoke(
                {"operation": "delete_file", "path": "sample.txt"}
            )

            self.assertEqual(result["type"], "file_operation")
            self.assertEqual(result["source"], "legacy_tool_adapter")
            self.assertFalse(result["success"])
            self.assertEqual(result["operation"], "delete_file")
            self.assertEqual(result["reason"], "unknown_operation")

    def test_write_file_and_create_folder_are_rejected(self):
        with self._workspace() as context:
            write_result = context["adapter"].invoke(
                {
                    "operation": "write_file",
                    "path": "blocked.txt",
                    "content": "nope",
                }
            )
            folder_result = context["adapter"].invoke(
                {"operation": "create_folder", "path": "blocked_folder"}
            )

            self.assertFalse(write_result["success"])
            self.assertFalse(folder_result["success"])
            self.assertEqual(
                write_result["reason"],
                "operation_not_supported_by_foundation_adapter",
            )
            self.assertEqual(
                folder_result["reason"],
                "operation_not_supported_by_foundation_adapter",
            )
            self.assertFalse((context["workspace"] / "blocked.txt").exists())
            self.assertFalse((context["workspace"] / "blocked_folder").exists())

    def test_adapter_persists_invoked_and_completed_packets(self):
        with self._workspace() as context:
            context["adapter"].invoke({"operation": "exists", "path": "missing.txt"})

            packets = context["packet_store"].read_all()

            self.assertEqual(
                [packet["type"] for packet in packets],
                [
                    "jarvis.foundation.adapter.invoked.v1",
                    "jarvis.foundation.adapter.completed.v1",
                ],
            )
            self.assertEqual(packets[0]["data"]["operation"], "exists")
            self.assertEqual(packets[1]["data"]["operation"], "exists")
            self.assertTrue(packets[1]["data"]["success"])

    def test_adapter_records_visible_traces(self):
        with self._workspace() as context:
            context["adapter"].invoke({"operation": "exists", "path": "missing.txt"})

            traces = context["trace_recorder"].read_all()

            self.assertEqual(
                [trace["event_type"] for trace in traces],
                ["invoked", "completed"],
            )
            self.assertEqual(traces[0]["component"], "legacy_tool_adapter")
            self.assertEqual(traces[0]["metadata"]["operation"], "exists")
            self.assertEqual(traces[1]["metadata"]["success"], True)

    def test_describe_tools_returns_read_only_specs(self):
        with self._workspace() as context:
            specs = context["adapter"].describe_tools()

            self.assertEqual(
                {spec["operation"] for spec in specs},
                {"exists", "read_file", "list_folder"},
            )
            self.assertEqual({spec["risk_level"] for spec in specs}, {"read"})

    def _workspace(self):
        return _AdapterWorkspace()

    def _stable_packet(self, packet):
        packet = dict(packet)
        packet.pop("created_at", None)
        return packet


class _AdapterWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        workspace = root / "workspace"
        packet_path = root / "packets" / "packet_log.jsonl"
        trace_path = root / "traces" / "trace_log.jsonl"
        plugin = ReadOnlyFileTool(workspace_root=str(workspace))
        packet_store = PacketStore(packet_path)
        trace_recorder = TraceRecorder(trace_path)
        adapter = LegacyToolAdapter(
            tool=plugin,
            packet_store=packet_store,
            trace_recorder=trace_recorder,
        )
        return {
            "workspace": workspace,
            "plugin": plugin,
            "packet_store": packet_store,
            "trace_recorder": trace_recorder,
            "adapter": adapter,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
