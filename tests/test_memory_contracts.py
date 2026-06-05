import unittest

from core.contracts.memory import (
    CondenseReport,
    MemoryBundle,
    MemoryItem,
    MemoryQuery,
)


class MemoryContractsTests(unittest.TestCase):
    def test_contract_creation(self):
        item = self._item()
        query = MemoryQuery(
            query_text="preferred response style",
            memory_kinds=["profile", "semantic"],
            scopes=["user"],
            limit=5,
        )
        bundle = MemoryBundle(
            query=query,
            items=[item],
            total_found=1,
        )
        report = CondenseReport(
            source_count=3,
            memories_created=1,
            memories_updated=2,
            duration_ms=25,
        )

        self.assertEqual(item.memory_kind, "semantic")
        self.assertEqual(query.limit, 5)
        self.assertEqual(bundle.total_found, 1)
        self.assertEqual(report.memories_updated, 2)

    def test_validation_rules(self):
        item = self._item(confidence=0.0)
        query = MemoryQuery(
            query_text="project state",
            memory_kinds=["working", "episodic", "semantic"],
            scopes=["session", "run", "project"],
            limit=1,
        )

        self.assertEqual(item.confidence, 0.0)
        self.assertEqual(query.scopes, ["session", "run", "project"])

    def test_serialization_round_trip(self):
        query = MemoryQuery(
            query_text="coffee preference",
            memory_kinds=["profile"],
            scopes=["user"],
            limit=3,
        )
        item = self._item(memory_id="memory-123")
        bundle = MemoryBundle(query=query, items=[item], total_found=1)

        restored = MemoryBundle.from_dict(bundle.to_dict())

        self.assertEqual(restored.query.query_text, "coffee preference")
        self.assertEqual(restored.items[0].memory_id, "memory-123")
        self.assertEqual(restored.total_found, 1)

    def test_memory_bundle_aggregates_provenance_summary(self):
        query = MemoryQuery(
            query_text="project state",
            memory_kinds=["semantic"],
            scopes=["project"],
            limit=10,
        )
        first = self._item(
            memory_id="memory-1",
            packet_id="packet-1",
            run_id="run-1",
            task_id="task-1",
            action_id="action-1",
            artifact_id="artifact-1",
            verification_id="verification-1",
        )
        second = self._item(
            memory_id="memory-2",
            packet_id="packet-2",
            run_id="run-1",
            task_id="task-2",
            action_id="action-1",
            artifact_id="artifact-2",
            verification_id="verification-1",
        )

        bundle = MemoryBundle(query=query, items=[first, second], total_found=2)

        self.assertEqual(
            bundle.provenance_summary,
            {
                "packet_ids": 2,
                "run_ids": 1,
                "task_ids": 2,
                "action_ids": 1,
                "artifact_ids": 2,
                "verification_ids": 1,
            },
        )

    def test_empty_memory_bundle_provenance_summary(self):
        query = MemoryQuery(
            query_text="project state",
            memory_kinds=[],
            scopes=[],
            limit=10,
        )

        bundle = MemoryBundle(query=query, items=[], total_found=0)

        self.assertEqual(
            bundle.provenance_summary,
            {
                "packet_ids": 0,
                "run_ids": 0,
                "task_ids": 0,
                "action_ids": 0,
                "artifact_ids": 0,
                "verification_ids": 0,
            },
        )

    def test_memory_bundle_serialization_preserves_provenance_summary(self):
        query = MemoryQuery(
            query_text="project state",
            memory_kinds=[],
            scopes=[],
            limit=10,
        )
        item = self._item(memory_id="memory-1", packet_id="packet-1")
        bundle = MemoryBundle(query=query, items=[item], total_found=1)

        restored = MemoryBundle.from_dict(bundle.to_dict())

        self.assertEqual(restored.provenance_summary, bundle.provenance_summary)
        self.assertEqual(
            restored.to_dict()["provenance_summary"],
            {"packet_ids": 1, "run_ids": 0, "task_ids": 0, "action_ids": 0, "artifact_ids": 0, "verification_ids": 0},
        )

    def test_condense_report_serializes_all_fields(self):
        report = CondenseReport(
            source_count=3,
            memories_created=1,
            memories_updated=2,
            duration_ms=25,
            duplicate_memory_ids=["memory-a"],
            memory_kinds=["semantic", "profile"],
            scopes=["project", "user"],
            recommended_keep_ids=["memory-a", "memory-b"],
            recommended_archive_ids=["memory-a"],
        )

        self.assertEqual(
            report.to_dict(),
            {
                "source_count": 3,
                "memories_created": 1,
                "memories_updated": 2,
                "duration_ms": 25,
                "duplicate_memory_ids": ["memory-a"],
                "memory_kinds": ["semantic", "profile"],
                "scopes": ["project", "user"],
                "recommended_keep_ids": ["memory-a", "memory-b"],
                "recommended_archive_ids": ["memory-a"],
            },
        )

    def test_condense_report_round_trip_preserves_values(self):
        report = CondenseReport(
            source_count=3,
            memories_created=1,
            memories_updated=2,
            duration_ms=25,
            duplicate_memory_ids=["memory-a"],
            memory_kinds=["semantic", "profile"],
            scopes=["project", "user"],
            recommended_keep_ids=["memory-a", "memory-b"],
            recommended_archive_ids=["memory-a"],
        )

        restored = CondenseReport.from_dict(report.to_dict())

        self.assertEqual(restored.to_dict(), report.to_dict())
        self.assertEqual(restored.memory_kinds_present, ["semantic", "profile"])
        self.assertEqual(restored.scopes_present, ["project", "user"])

    def test_empty_condense_report_serializes_safely(self):
        report = CondenseReport(
            source_count=0,
            memories_created=0,
            memories_updated=0,
            duration_ms=0,
        )

        self.assertEqual(report.duplicate_memory_ids, [])
        self.assertEqual(report.memory_kinds, [])
        self.assertEqual(report.scopes, [])
        self.assertEqual(report.recommended_keep_ids, [])
        self.assertEqual(report.recommended_archive_ids, [])
        self.assertEqual(
            CondenseReport.from_dict(report.to_dict()).to_dict(),
            report.to_dict(),
        )

    def test_memory_item_accepts_provenance_metadata(self):
        item = self._item(
            packet_id="packet-1",
            run_id="run-1",
            task_id="task-1",
            action_id="action-1",
            artifact_id="artifact-1",
            verification_id="verification-1",
            source="user_note",
        )

        self.assertEqual(item.packet_id, "packet-1")
        self.assertEqual(item.run_id, "run-1")
        self.assertEqual(item.task_id, "task-1")
        self.assertEqual(item.action_id, "action-1")
        self.assertEqual(item.artifact_id, "artifact-1")
        self.assertEqual(item.verification_id, "verification-1")
        self.assertEqual(item.source, "user_note")

    def test_memory_item_provenance_round_trip(self):
        item = self._item(
            memory_id="memory-123",
            packet_id="packet-1",
            run_id="run-1",
            task_id="task-1",
            action_id="action-1",
            artifact_id="artifact-1",
            verification_id="verification-1",
            source="reflection",
        )

        restored = MemoryItem.from_dict(item.to_dict())

        self.assertEqual(restored.to_dict(), item.to_dict())
        self.assertEqual(restored.packet_id, "packet-1")
        self.assertEqual(restored.source, "reflection")

    def test_missing_provenance_defaults_safe(self):
        item = self._item()

        self.assertIsNone(item.packet_id)
        self.assertIsNone(item.run_id)
        self.assertIsNone(item.task_id)
        self.assertIsNone(item.action_id)
        self.assertIsNone(item.artifact_id)
        self.assertIsNone(item.verification_id)
        self.assertIsNone(item.source)

    def test_memory_item_default_status_active(self):
        item = self._item()

        self.assertEqual(item.status, "active")
        self.assertIsNone(item.supersedes_id)
        self.assertIsNone(item.superseded_by_id)
        self.assertIsNone(item.contradiction_group)

    def test_valid_memory_statuses_accepted(self):
        for status in ["active", "superseded", "rejected", "archived"]:
            with self.subTest(status=status):
                item = self._item(status=status)

                self.assertEqual(item.status, status)

    def test_invalid_memory_status_rejected(self):
        with self.assertRaises(ValueError) as error:
            self._item(status="pending")

        self.assertEqual(str(error.exception), "invalid_memory_status")

    def test_supersession_fields_round_trip(self):
        item = self._item(
            memory_id="memory-123",
            supersedes_id="memory-100",
            superseded_by_id="memory-200",
            contradiction_group="group-1",
            status="superseded",
        )

        restored = MemoryItem.from_dict(item.to_dict())

        self.assertEqual(restored.to_dict(), item.to_dict())
        self.assertEqual(restored.supersedes_id, "memory-100")
        self.assertEqual(restored.superseded_by_id, "memory-200")
        self.assertEqual(restored.contradiction_group, "group-1")
        self.assertEqual(restored.status, "superseded")

    def test_memory_item_preference_fields_round_trip(self):
        item = self._item(
            memory_kind="profile",
            preference_key="response_style",
            preference_value="concise",
            preference_category="communication",
        )

        restored = MemoryItem.from_dict(item.to_dict())

        self.assertEqual(restored.to_dict(), item.to_dict())
        self.assertEqual(restored.preference_key, "response_style")
        self.assertEqual(restored.preference_value, "concise")
        self.assertEqual(restored.preference_category, "communication")

    def test_missing_preference_fields_default_safe(self):
        item = self._item()

        self.assertIsNone(item.preference_key)
        self.assertIsNone(item.preference_value)
        self.assertIsNone(item.preference_category)

    def test_memory_item_episodic_fields_round_trip(self):
        item = self._item(
            memory_kind="episodic",
            episode_id="episode-1",
            episode_title="Completed sandbox dry run",
            episode_summary="Validated the sandbox dry-run pipeline.",
            episode_outcome="passed",
        )

        restored = MemoryItem.from_dict(item.to_dict())

        self.assertEqual(restored.to_dict(), item.to_dict())
        self.assertEqual(restored.episode_id, "episode-1")
        self.assertEqual(restored.episode_title, "Completed sandbox dry run")
        self.assertEqual(
            restored.episode_summary,
            "Validated the sandbox dry-run pipeline.",
        )
        self.assertEqual(restored.episode_outcome, "passed")

    def test_missing_episodic_fields_default_safe(self):
        item = self._item()

        self.assertIsNone(item.episode_id)
        self.assertIsNone(item.episode_title)
        self.assertIsNone(item.episode_summary)
        self.assertIsNone(item.episode_outcome)

    def test_invalid_memory_kind_rejected(self):
        with self.assertRaises(ValueError):
            self._item(memory_kind="transcript")

        with self.assertRaises(ValueError):
            MemoryQuery(
                query_text="x",
                memory_kinds=["semantic", "transcript"],
                scopes=["user"],
                limit=5,
            )

    def test_invalid_scope_rejected(self):
        with self.assertRaises(ValueError):
            self._item(scope="tenant")

        with self.assertRaises(ValueError):
            MemoryQuery(
                query_text="x",
                memory_kinds=["semantic"],
                scopes=["tenant"],
                limit=5,
            )

    def test_invalid_confidence_rejected(self):
        for confidence in [-0.1, 1.1, "high"]:
            with self.subTest(confidence=confidence):
                with self.assertRaises(ValueError):
                    self._item(confidence=confidence)

    def test_invalid_limit_rejected(self):
        for limit in [0, -1, 1.5, "5"]:
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    MemoryQuery(
                        query_text="x",
                        memory_kinds=["semantic"],
                        scopes=["user"],
                        limit=limit,
                    )

    def test_no_mutable_default_bugs(self):
        first = MemoryQuery(
            query_text="first",
            memory_kinds=["semantic"],
            scopes=["user"],
            limit=5,
        )
        second = MemoryQuery(
            query_text="second",
            memory_kinds=["semantic"],
            scopes=["user"],
            limit=5,
        )

        first.memory_kinds.append("profile")

        self.assertEqual(second.memory_kinds, ["semantic"])

    def _item(
        self,
        memory_id=None,
        memory_kind="semantic",
        scope="user",
        confidence=0.8,
        packet_id=None,
        run_id=None,
        task_id=None,
        action_id=None,
        artifact_id=None,
        verification_id=None,
        source=None,
        supersedes_id=None,
        superseded_by_id=None,
        contradiction_group=None,
        status="active",
        preference_key=None,
        preference_value=None,
        preference_category=None,
        episode_id=None,
        episode_title=None,
        episode_summary=None,
        episode_outcome=None,
    ):
        kwargs = {}

        if memory_id is not None:
            kwargs["memory_id"] = memory_id

        return MemoryItem(
            memory_kind=memory_kind,
            scope=scope,
            title="Preference",
            content_text="User prefers concise answers.",
            summary_text="Concise answer preference.",
            confidence=confidence,
            packet_id=packet_id,
            run_id=run_id,
            task_id=task_id,
            action_id=action_id,
            artifact_id=artifact_id,
            verification_id=verification_id,
            source=source,
            supersedes_id=supersedes_id,
            superseded_by_id=superseded_by_id,
            contradiction_group=contradiction_group,
            status=status,
            preference_key=preference_key,
            preference_value=preference_value,
            preference_category=preference_category,
            episode_id=episode_id,
            episode_title=episode_title,
            episode_summary=episode_summary,
            episode_outcome=episode_outcome,
            **kwargs,
        )


if __name__ == "__main__":
    unittest.main()
