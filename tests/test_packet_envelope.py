import unittest

from core.contracts.packet_envelope import PacketEnvelope


class PacketEnvelopeTests(unittest.TestCase):
    def test_packet_can_be_created(self):
        packet = PacketEnvelope(
            type="jarvis.test.created.v1",
            source="tests",
            data={"ok": True},
        )

        self.assertEqual(packet.specversion, "1.0")
        self.assertEqual(packet.schema_version, "1.0.0")
        self.assertTrue(packet.id)
        self.assertTrue(packet.time)

    def test_required_fields_exist(self):
        packet = PacketEnvelope(
            type="jarvis.contract.checked.v1",
            source="tests",
            data={},
        ).to_dict()

        for field in [
            "specversion",
            "id",
            "type",
            "source",
            "time",
            "schema_version",
            "data",
        ]:
            self.assertIn(field, packet)

    def test_invalid_data_rejected(self):
        with self.assertRaises(ValueError):
            PacketEnvelope(
                type="jarvis.test.invalid.v1",
                source="tests",
                data=[],
            )

    def test_invalid_packet_type_rejected(self):
        invalid_types = [
            "test.created.v1",
            "jarvis.v1",
            "jarvis.test.created.v2",
            "jarvis..created.v1",
            None,
        ]

        for packet_type in invalid_types:
            with self.subTest(packet_type=packet_type):
                with self.assertRaises(ValueError):
                    PacketEnvelope(
                        type=packet_type,
                        source="tests",
                        data={},
                    )

    def test_round_trip_dict_serialization_preserves_ids(self):
        packet = PacketEnvelope(
            type="jarvis.test.roundtrip.v1",
            source="tests",
            data={"value": 42},
            correlation_id="corr-123",
        )

        restored = PacketEnvelope.from_dict(packet.to_dict())

        self.assertEqual(restored.id, packet.id)
        self.assertEqual(restored.type, packet.type)
        self.assertEqual(restored.correlation_id, "corr-123")

    def test_optional_run_id_and_task_id_allowed(self):
        packet = PacketEnvelope(
            type="jarvis.runtime.task.v1",
            source="tests",
            data={},
            run_id="run-1",
            task_id="task-1",
        )

        self.assertEqual(packet.run_id, "run-1")
        self.assertEqual(packet.task_id, "task-1")

    def test_invalid_risk_level_rejected(self):
        with self.assertRaises(ValueError):
            PacketEnvelope(
                type="jarvis.test.risk.v1",
                source="tests",
                data={},
                risk_level="medium",
            )


if __name__ == "__main__":
    unittest.main()
