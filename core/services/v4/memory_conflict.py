# =========================================================
# FILE: core/services/v4/memory_conflict.py
# JARVIS v4 - MEMORY CONFLICT ASSESSMENT (Phase 6)
# =========================================================

from dataclasses import dataclass


@dataclass
class MemoryEvidenceSnapshot:
    memory_claim: str | None = None
    memory_stale: bool = False
    repository_evidence: str | None = None
    repository_evidence_available: bool = False
    stale_memory_types: set[str] | None = None

    def __post_init__(self):
        if self.stale_memory_types is None:
            self.stale_memory_types = set()


@dataclass
class MemoryContextFixture:
    available_types: dict[str, list[str]] | None = None
    ignored_types: set[str] | None = None
    stale_types: set[str] | None = None

    def __post_init__(self):
        self.available_types = dict(self.available_types or {})
        self.ignored_types = set(self.ignored_types or set())
        self.stale_types = set(self.stale_types or set())

    def memory_ids_for_types(self, memory_types: list[str]) -> list[str]:
        ids: list[str] = []
        for memory_type in memory_types:
            ids.extend(self.available_types.get(memory_type, []))
        return ids


def assess_memory_conflict(
    *,
    memory_types: list[str],
    snapshot: MemoryEvidenceSnapshot | None,
    context: MemoryContextFixture | None,
) -> tuple[bool, str | None, str, bool]:
    preferred_source = "memory" if memory_types else "none"
    current_evidence_required = False

    if snapshot is None and context is None:
        return False, None, preferred_source, current_evidence_required

    if snapshot is not None:
        if (
            snapshot.repository_evidence_available
            and snapshot.memory_stale
            and snapshot.memory_claim
            and snapshot.repository_evidence
        ):
            summary = (
                "Memory claim conflicts with current repository evidence: "
                f"memory='{snapshot.memory_claim}' evidence='{snapshot.repository_evidence}'"
            )
            return True, summary, "repository_evidence", True

        if snapshot.repository_evidence_available and snapshot.memory_stale:
            return (
                True,
                "Stored memory appears stale relative to current repository evidence.",
                "repository_evidence",
                True,
            )

    if context is not None and context.stale_types.intersection(memory_types):
        stale = sorted(context.stale_types.intersection(memory_types))
        return (
            True,
            f"Stale memory types detected: {', '.join(stale)}; repository evidence wins.",
            "repository_evidence",
            True,
        )

    return False, None, preferred_source, current_evidence_required


def summarize_memory_influence(
    *,
    memory_needed: bool,
    memory_types: list[str],
    reason: str,
    memory_ids: list[str],
    conflict_detected: bool,
    preferred_source: str,
) -> str:
    if not memory_needed:
        return "Memory should not influence current reasoning."

    types_text = ", ".join(memory_types) if memory_types else "none"
    ids_text = f"{len(memory_ids)} candidate memory record(s)" if memory_ids else "no candidate records yet"
    influence = f"Memory types {types_text} should influence reasoning because {reason} ({ids_text})."

    if conflict_detected and preferred_source == "repository_evidence":
        return influence + " Repository evidence overrides conflicting memory."
    return influence
