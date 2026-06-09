# =========================================================
# FILE: core/ports/v4/reasoning_provider.py
# JARVIS v4 - REASONING PROVIDER PORT
# =========================================================
#
# CONTRACT:
# - Protocol definitions only
# - No concrete implementations
# - No network calls
# =========================================================

from typing import Protocol

from core.contracts.v4.provider import ProviderCapability, ProviderInvokeResult, ProviderRequest


class ReasoningProvider(Protocol):
    @property
    def provider_name(self) -> str:
        ...

    def capability(self) -> ProviderCapability:
        ...

    def invoke(self, request: ProviderRequest) -> ProviderInvokeResult:
        ...
