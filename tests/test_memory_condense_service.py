import unittest

from core.contracts.memory import CondenseReport, MemoryBundle, MemoryItem, MemoryQuery
from core.services.memory_condense import MemoryCondenseService


class MemoryCondenseServiceTests(unittest.TestCase):
    def test_empty_bundle_works(self):
        report = MemoryCondenseService().condense(self._bundle([]))

        self.assertIsInstance(report, CondenseReport)
        self.assertEqual(report.source_count, 0)
        self.assertEqual(report.memories_created, 0)
        self.assertEqual(report.memories_updated, 0)
        self.assertEqual(report.duration_ms, 0)
        self.assertEqual(report.duplicate_memory_ids, [])
        self.assertEqual(report.memory_kinds_present, [])
        self.assertEqual(report.scopes_present, [])
        self.assertEqual(report.recommended_keep_ids, [])
        self.assertEqual(report.recommended_archive_ids, [])

    def test_duplicate_detection_works(self):
        first = self._item("memory-a", "semantic", "project")
        duplicate = self._item("memory-a", "semantic", "project")
        second = self._item("memory-b", "profile", "user")

        report = MemoryCondenseService().condense(
            self._bundle([first, duplicate, second]),
        )

        self.assertEqual(report.source_count, 3)
        self.assertEqual(report.duplicate_memory_ids, ["memory-a"])
        self.assertEqual(report.recommended_keep_ids, ["memory-a", "memory-b"])
        self.assertEqual(report.recommended_archive_ids, ["memory-a"])

    def test_report_structure_valid(self):
        report = MemoryCondenseService().condense(
            self._bundle(
                [
                    self._item("memory-a", "semantic", "project"),
                    self._item("memory-b", "profile", "user"),
                ],
            ),
        )

        self.assertEqual(
            report.to_dict(),
            {
                "source_count": 2,
                "memories_created": 0,
                "memories_updated": 0,
                "duration_ms": 0,
                "duplicate_memory_ids": [],
                "memory_kinds": ["semantic", "profile"],
                "scopes": ["project", "user"],
                "recommended_keep_ids": ["memory-a", "memory-b"],
                "recommended_archive_ids": [],
            },
        )
        self.assertEqual(report.memory_kinds_present, ["semantic", "profile"])
        self.assertEqual(report.scopes_present, ["project", "user"])
        self.assertEqual(report.recommended_keep_ids, ["memory-a", "memory-b"])
        self.assertEqual(report.recommended_archive_ids, [])

    def test_preserves_stable_ordering(self):
        items = [
            self._item("memory-c", "semantic", "project"),
            self._item("memory-a", "semantic", "project"),
            self._item("memory-b", "semantic", "project"),
        ]

        report = MemoryCondenseService().condense(self._bundle(items))

        self.assertEqual(
            report.recommended_keep_ids,
            ["memory-c", "memory-a", "memory-b"],
        )

    def test_no_memory_writes(self):
        bundle = self._bundle([self._item("memory-a", "semantic", "project")])
        before = bundle.to_dict()

        MemoryCondenseService().condense(bundle)

        self.assertEqual(bundle.to_dict(), before)

    def test_invalid_bundle_rejected(self):
        with self.assertRaises(ValueError) as error:
            MemoryCondenseService().condense(object())

        self.assertEqual(str(error.exception), "bundle_must_be_memory_bundle")

    def _bundle(self, items):
        return MemoryBundle(
            query=MemoryQuery(
                query_text="memory",
                memory_kinds=[],
                scopes=[],
                limit=10,
            ),
            items=items,
            total_found=len(items),
        )

    def _item(self, memory_id, memory_kind, scope):
        return MemoryItem(
            memory_id=memory_id,
            memory_kind=memory_kind,
            scope=scope,
            title=f"{memory_id} title",
            content_text=f"{memory_id} content",
            summary_text=f"{memory_id} summary",
            confidence=0.8,
        )


if __name__ == "__main__":
    unittest.main()
