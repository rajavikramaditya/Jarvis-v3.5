import unittest

from core.services.tool_registry import ToolRegistryService


class ToolRegistryServiceTests(unittest.TestCase):
    def test_provider_registration_works(self):
        registry = ToolRegistryService()
        provider = _Provider([self._spec("legacy.file.exists", "exists")])

        result = registry.register_provider("legacy-file", provider)

        self.assertIs(result, provider)
        self.assertEqual(registry.list_providers(), ["legacy-file"])

    def test_duplicate_registration_rejected(self):
        registry = ToolRegistryService()
        provider = _Provider([self._spec("legacy.file.exists", "exists")])
        registry.register_provider("legacy-file", provider)

        with self.assertRaises(ValueError) as error:
            registry.register_provider("legacy-file", provider)

        self.assertEqual(str(error.exception), "provider_already_registered")

    def test_invalid_provider_name_rejected(self):
        registry = ToolRegistryService()
        provider = _Provider([self._spec("legacy.file.exists", "exists")])

        for name in ["", "   ", None, 123]:
            with self.subTest(name=name):
                with self.assertRaises(ValueError) as error:
                    registry.register_provider(name, provider)

                self.assertEqual(str(error.exception), "invalid_provider_name")

    def test_invalid_provider_rejected(self):
        registry = ToolRegistryService()

        for provider in [None, object(), _InvokeOnlyProvider()]:
            with self.subTest(provider=type(provider).__name__):
                with self.assertRaises(ValueError) as error:
                    registry.register_provider("bad-provider", provider)

                self.assertEqual(str(error.exception), "invalid_tool_provider")

    def test_tool_specs_aggregate_correctly(self):
        registry = ToolRegistryService()
        first = _Provider([self._spec("legacy.file.exists", "exists")])
        second = _Provider([self._spec("legacy.file.read_file", "read_file")])
        registry.register_provider("first", first)
        registry.register_provider("second", second)

        specs = registry.describe_tools()

        self.assertEqual(
            specs,
            [
                {
                    "name": "legacy.file.exists",
                    "operation": "exists",
                    "risk_level": "read",
                    "provider_name": "first",
                },
                {
                    "name": "legacy.file.read_file",
                    "operation": "read_file",
                    "risk_level": "read",
                    "provider_name": "second",
                },
            ],
        )

    def test_provider_identity_preserved_in_returned_specs(self):
        registry = ToolRegistryService()
        provider = _Provider([self._spec("legacy.file.list_folder", "list_folder")])
        registry.register_provider("legacy-file", provider)

        specs = registry.describe_tools()

        self.assertEqual(specs[0]["provider_name"], "legacy-file")

    def test_resolve_by_name_works(self):
        registry = ToolRegistryService()
        provider = _Provider([self._spec("legacy.file.exists", "exists")])
        registry.register_provider("legacy-file", provider)

        resolved = registry.resolve_tool(name="legacy.file.exists")

        self.assertIs(resolved, provider)

    def test_resolve_by_operation_works(self):
        registry = ToolRegistryService()
        provider = _Provider([self._spec("legacy.file.read_file", "read_file")])
        registry.register_provider("legacy-file", provider)

        resolved = registry.resolve_tool(operation="read_file")

        self.assertIs(resolved, provider)

    def test_missing_tool_returns_none(self):
        registry = ToolRegistryService()
        registry.register_provider(
            "legacy-file",
            _Provider([self._spec("legacy.file.exists", "exists")]),
        )

        self.assertIsNone(registry.resolve_tool(name="legacy.file.missing"))
        self.assertIsNone(registry.resolve_tool(operation="write_file"))

    def test_registry_never_invokes_provider(self):
        registry = ToolRegistryService()
        provider = _Provider([self._spec("legacy.file.exists", "exists")])
        registry.register_provider("legacy-file", provider)

        registry.describe_tools()
        registry.resolve_tool(name="legacy.file.exists")
        registry.resolve_tool(operation="exists")

        self.assertEqual(provider.invoked, 0)

    def test_scope_is_passed_to_describe_tools(self):
        registry = ToolRegistryService()
        provider = _Provider([self._spec("legacy.file.exists", "exists")])
        registry.register_provider("legacy-file", provider)
        scope = {"run_id": "run-1"}

        registry.describe_tools(scope=scope)

        self.assertEqual(provider.scopes, [scope])

    def _spec(self, name, operation):
        return {
            "name": name,
            "operation": operation,
            "risk_level": "read",
        }


class _Provider:
    def __init__(self, specs):
        self.specs = specs
        self.invoked = 0
        self.scopes = []

    def describe_tools(self, scope=None):
        self.scopes.append(scope)
        return [dict(spec) for spec in self.specs]

    def invoke(self, call):
        self.invoked += 1
        return {"success": True}


class _InvokeOnlyProvider:
    def invoke(self, call):
        return {"success": True}


if __name__ == "__main__":
    unittest.main()
