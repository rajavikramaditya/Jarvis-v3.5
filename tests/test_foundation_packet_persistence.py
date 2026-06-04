import json
import tempfile
import unittest
from pathlib import Path

from core.contracts.packet_envelope import PacketEnvelope
from core.foundation.packet_store import PacketStore


class FoundationPacketPersistenceTests(unittest.TestCase):
    def test_appending_packet_envelope_writes_one_jsonl_line(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "packets.jsonl"
            store = PacketStore(path)
            packet = self._packet("jarvis.foundation.first.v1")

            stored = store.append(packet)

            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 1)
            self.assertEqual(json.loads(lines[0])["id"], packet.id)
            self.assertEqual(stored["id"], packet.id)

    def test_read_all_preserves_required_packet_fields(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "packets.jsonl"
            store = PacketStore(path)
            packet = self._packet("jarvis.foundation.readback.v1")

            store.append(packet)
            [restored] = store.read_all()

            self.assertEqual(restored["id"], packet.id)
            self.assertEqual(restored["type"], packet.type)
            self.assertEqual(restored["source"], packet.source)
            self.assertEqual(restored["time"], packet.time)
            self.assertEqual(restored["data"], packet.data)

    def test_multiple_packet_writes_preserve_order(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "packets.jsonl"
            store = PacketStore(path)
            first = self._packet("jarvis.foundation.first.v1", {"order": 1})
            second = self._packet("jarvis.foundation.second.v1", {"order": 2})

            store.append(first)
            store.append(second)

            restored = store.read_all()
            self.assertEqual([packet["id"] for packet in restored], [first.id, second.id])
            self.assertEqual([packet["data"]["order"] for packet in restored], [1, 2])

    def test_dict_packet_can_be_persisted(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "packets.jsonl"
            store = PacketStore(path)
            packet = self._packet("jarvis.foundation.dict.v1").to_dict()

            stored = store.append(packet)

            self.assertEqual(stored["type"], "jarvis.foundation.dict.v1")
            self.assertEqual(store.read_all()[0]["id"], packet["id"])

    def test_invalid_packet_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "packets.jsonl"
            store = PacketStore(path)

            with self.assertRaises(ValueError):
                store.append({"type": "bad", "data": []})

            self.assertFalse(path.exists())

    def test_read_all_missing_file_returns_empty_list(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "missing.jsonl"

            self.assertEqual(PacketStore(path).read_all(), [])

    def _packet(self, packet_type, data=None):
        return PacketEnvelope(
            type=packet_type,
            source="tests",
            data=data or {"ok": True},
        )


if __name__ == "__main__":
    unittest.main()
