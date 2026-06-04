# =========================================================
# FILE: core/adapters/legacy.py
# JARVIS v3.5 - LEGACY ADAPTER BOUNDARY SKELETONS
# =========================================================
#
# CONTRACT:
# - Boundary classes only
# - No legacy runtime imports
# - No concrete adapter behavior
# - No runtime integration
# - No config reads or filesystem writes
# =========================================================


class LegacyReasoningAdapter:
    def complete(self, request: dict) -> dict:
        raise NotImplementedError("LegacyReasoningAdapter.complete is not wired yet")


class LegacyMemoryAdapter:
    def recall(self, query: dict) -> dict:
        raise NotImplementedError("LegacyMemoryAdapter.recall is not wired yet")

    def store(self, item: dict) -> dict:
        raise NotImplementedError("LegacyMemoryAdapter.store is not wired yet")


class LegacyToolAdapter:
    def invoke(self, call: dict) -> dict:
        raise NotImplementedError("LegacyToolAdapter.invoke is not wired yet")

    def describe_tools(self, scope: dict | None = None) -> list[dict]:
        raise NotImplementedError("LegacyToolAdapter.describe_tools is not wired yet")


class LegacyExecutionAdapter:
    def run(self, spec: dict) -> dict:
        raise NotImplementedError("LegacyExecutionAdapter.run is not wired yet")
