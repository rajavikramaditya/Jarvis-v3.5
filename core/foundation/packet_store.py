# =========================================================
# FILE: core/foundation/packet_store.py
# JARVIS v3.5 - FOUNDATION PACKET STORE
# =========================================================
#
# CONTRACT:
# - Append-only JSONL packet persistence boundary
# - No runtime integration
# - No database or migration behavior
# - No import-time filesystem writes
# =========================================================

import json
from pathlib import Path

from core.contracts.packet_envelope import PacketEnvelope


class PacketStore:
    def __init__(self, path="data/packets/packet_log.jsonl"):
        self.path = Path(path)

    def append(self, packet) -> dict:
        payload = self._coerce_packet(packet)
        self.path.parent.mkdir(parents=True, exist_ok=True)

        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True))
            handle.write("\n")

        return dict(payload)

    def read_all(self) -> list[dict]:
        if not self.path.exists():
            return []

        packets = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                payload = json.loads(line)
                packets.append(PacketEnvelope.from_dict(payload).to_dict())

        return packets

    def _coerce_packet(self, packet) -> dict:
        if hasattr(packet, "to_dict") and callable(packet.to_dict):
            packet = packet.to_dict()

        if not isinstance(packet, dict):
            raise ValueError("packet_must_be_dict_or_packet_envelope")

        return PacketEnvelope.from_dict(packet).to_dict()
