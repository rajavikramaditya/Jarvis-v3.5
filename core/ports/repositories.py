# =========================================================
# FILE: core/ports/repositories.py
# JARVIS v3.5 - REPOSITORY PORT CONTRACTS
# =========================================================
#
# CONTRACT:
# - Protocol definitions only
# - No concrete implementations
# - No database code
# - No runtime integration
# - No config reads or filesystem writes
# =========================================================

from typing import Protocol


class UnitOfWork(Protocol):
    def __enter__(self) -> object:
        ...

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        ...

    def commit(self) -> None:
        ...

    def rollback(self) -> None:
        ...


class Repository(Protocol):
    def add(self, record: object) -> object:
        ...

    def get(self, record_id: str) -> object | None:
        ...

    def list(self, filters: dict | None = None) -> list[object]:
        ...
