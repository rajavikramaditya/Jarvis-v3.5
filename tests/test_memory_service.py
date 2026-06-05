import tempfile
import unittest
from pathlib import Path

from core.contracts.memory import MemoryBundle, MemoryItem, MemoryQuery
from core.services.memory import MemoryService


class MemoryServiceTests(unittest.TestCase):
    def test_save_get_works(self):
        with self._service() as service:
            item = self._item("semantic", "project", "Engine design notes")

            saved = service.save(item)
            restored = service.get(item.memory_id)

            self.assertEqual(saved.to_dict(), item.to_dict())
            self.assertEqual(restored.to_dict(), item.to_dict())

    def test_persistence_survives_new_service_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory.json"
            item = MemoryService(path).save(
                self._item("profile", "user", "Concise answer preference"),
            )

            restored = MemoryService(path).get(item.memory_id)

            self.assertEqual(restored.to_dict(), item.to_dict())

    def test_search_by_kind_works(self):
        with self._service() as service:
            semantic = service.save(self._item("semantic", "project", "Engine notes"))
            service.save(self._item("profile", "project", "Engine preference"))

            result = service.search(
                self._query("engine", memory_kinds=["semantic"]),
            )

            self.assertIsInstance(result, MemoryBundle)
            self.assertEqual([item.memory_id for item in result.items], [semantic.memory_id])
            self.assertEqual(result.total_found, 1)

    def test_search_by_scope_works(self):
        with self._service() as service:
            project = service.save(self._item("semantic", "project", "Engine notes"))
            service.save(self._item("semantic", "user", "Engine preference"))

            result = service.search(self._query("engine", scopes=["project"]))

            self.assertEqual([item.memory_id for item in result.items], [project.memory_id])
            self.assertEqual(result.total_found, 1)

    def test_search_by_text_substring_works(self):
        with self._service() as service:
            target = service.save(
                self._item("episodic", "run", "Cooling system", content="Radiator sizing"),
            )
            service.save(self._item("episodic", "run", "Fuel system", content="Injector"))

            result = service.search(self._query("radiator"))

            self.assertEqual([item.memory_id for item in result.items], [target.memory_id])

    def test_search_limit_applies_but_total_found_preserved(self):
        with self._service() as service:
            first = service.save(self._item("semantic", "project", "Engine one"))
            service.save(self._item("semantic", "project", "Engine two"))

            result = service.search(self._query("engine", limit=1))

            self.assertEqual([item.memory_id for item in result.items], [first.memory_id])
            self.assertEqual(result.total_found, 2)

    def test_list_by_kind_works(self):
        with self._service() as service:
            profile = service.save(self._item("profile", "user", "User preference"))
            service.save(self._item("semantic", "user", "User fact"))

            result = service.list_by_kind("profile")

            self.assertEqual([item.memory_id for item in result], [profile.memory_id])

    def test_unknown_memory_returns_none(self):
        with self._service() as service:
            self.assertIsNone(service.get("missing-memory"))

    def test_save_replaces_same_memory_id(self):
        with self._service() as service:
            first = self._item("semantic", "project", "Original")
            second = MemoryItem(
                memory_id=first.memory_id,
                memory_kind="semantic",
                scope="project",
                title="Updated",
                content_text="Updated content",
                summary_text="Updated summary",
                confidence=0.9,
            )

            service.save(first)
            service.save(second)

            self.assertEqual(service.get(first.memory_id).to_dict(), second.to_dict())
            self.assertEqual(len(service.list_by_kind("semantic")), 1)

    def test_invalid_inputs_rejected(self):
        with self._service() as service:
            with self.assertRaises(ValueError):
                service.save(object())
            with self.assertRaises(ValueError):
                service.get("")
            with self.assertRaises(ValueError):
                service.search(object())
            with self.assertRaises(ValueError):
                service.list_by_kind("")

    def _service(self):
        return _MemoryServiceWorkspace()

    def _item(self, memory_kind, scope, title, content=None):
        return MemoryItem(
            memory_kind=memory_kind,
            scope=scope,
            title=title,
            content_text=content or f"{title} content",
            summary_text=f"{title} summary",
            confidence=0.8,
        )

    def _query(self, text, memory_kinds=None, scopes=None, limit=10):
        return MemoryQuery(
            query_text=text,
            memory_kinds=[] if memory_kinds is None else memory_kinds,
            scopes=[] if scopes is None else scopes,
            limit=limit,
        )


class _MemoryServiceWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "memory.json"
        return MemoryService(self.path)

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
