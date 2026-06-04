# =========================================================
# FILE: core/ports/execution.py
# JARVIS v3.5 - EXECUTION PORT CONTRACTS
# =========================================================
#
# CONTRACT:
# - Protocol definitions only
# - No concrete implementations
# - No subprocess or shell calls
# - No runtime integration
# - No config reads or filesystem writes
# =========================================================

from typing import Protocol


class ArtifactStore(Protocol):
    def put_bytes(
        self,
        name: str,
        data: bytes,
        metadata: dict | None = None,
    ) -> dict:
        ...

    def get(self, artifact_id: str) -> bytes:
        ...

    def describe(self, artifact_id: str) -> dict:
        ...


class Sandbox(Protocol):
    def run(self, spec: dict) -> dict:
        ...


class ExecutionEnvironment(Protocol):
    def prepare(self, context: dict | None = None) -> dict:
        ...

    def cleanup(self, environment_id: str) -> dict:
        ...
