# =========================================================
# FILE: core/services/tool_registry.py
# JARVIS v3.5 - TOOL REGISTRY RUNTIME
# =========================================================
#
# CONTRACT:
# - In-memory tool discovery and selection only
# - No tool invocation, approvals, policy calls, runtime updates, or persistence
# - No user I/O and no import-time filesystem writes
# =========================================================


class ToolRegistryService:
    def __init__(self):
        self._providers = {}

    def register_provider(self, name, provider):
        provider_name = self._validate_provider_name(name)
        self._validate_provider(provider)

        if provider_name in self._providers:
            raise ValueError("provider_already_registered")

        self._providers[provider_name] = provider
        return provider

    def list_providers(self):
        return list(self._providers.keys())

    def describe_tools(self, scope=None):
        tools = []

        for provider_name, provider in self._providers.items():
            for spec in provider.describe_tools(scope):
                if not isinstance(spec, dict):
                    raise ValueError("tool_spec_must_be_dict")

                enriched = dict(spec)
                enriched["provider_name"] = provider_name
                tools.append(enriched)

        return tools

    def resolve_tool(self, name=None, operation=None):
        for provider_name, provider in self._providers.items():
            for spec in provider.describe_tools(None):
                if not isinstance(spec, dict):
                    raise ValueError("tool_spec_must_be_dict")

                if name is not None and spec.get("name") == name:
                    return provider

                if operation is not None and spec.get("operation") == operation:
                    return provider

        return None

    def _validate_provider_name(self, name):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("invalid_provider_name")

        return name.strip()

    def _validate_provider(self, provider):
        if provider is None or not callable(getattr(provider, "describe_tools", None)):
            raise ValueError("invalid_tool_provider")
