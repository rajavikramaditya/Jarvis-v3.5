import unittest

from core.services.memory_cache import MemoryCache


class MemoryCacheTests(unittest.TestCase):
    def test_put_and_get_work(self):
        cache = MemoryCache()
        value = {"result": "bundle"}

        cache.put(("query",), value)

        self.assertIs(cache.get(("query",)), value)

    def test_missing_key_returns_none(self):
        cache = MemoryCache()

        self.assertIsNone(cache.get(("missing",)))

    def test_clear_removes_entries(self):
        cache = MemoryCache()
        cache.put(("query",), {"result": "bundle"})

        cache.clear()

        self.assertIsNone(cache.get(("query",)))


if __name__ == "__main__":
    unittest.main()
