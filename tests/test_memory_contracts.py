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
            **kwargs,
        )


if __name__ == "__main__":
    unittest.main()
