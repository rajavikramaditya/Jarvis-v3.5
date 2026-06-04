# =========================================================
# FILE: core/ports/tools.py
# JARVIS v3.5 - TOOL PORT CONTRACTS
# =========================================================
#
# CONTRACT:
# - Protocol definitions only
# - No concrete implementations
# - No runtime integration
# - No tool/plugin calls
# - No config reads or filesystem writes
# =========================================================

from typing import Protocol


class Tool(Protocol):
    def invoke(self, call: dict) -> dict:
        ...


class ToolRegistry(Protocol):
    def get_tools(self, scope: dict | None = None) -> list[dict]:
        ...


class ToolSpecProvider(Protocol):
    def describe_tools(self, scope: dict | None = None) -> list[dict]:
        ...
