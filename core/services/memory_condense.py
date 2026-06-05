# =========================================================
# FILE: core/services/memory_condense.py
# JARVIS v3.5 - MEMORY CONDENSE FOUNDATION
# =========================================================
#
# CONTRACT:
# - Deterministic MemoryBundle analysis only
# - No LLM calls, semantic search, memory writes, runtime integration, or legacy imports
# =========================================================

from core.contracts.memory import CondenseReport, MemoryBundle


class MemoryCondenseService:
    def condense(self, bundle: MemoryBundle) -> CondenseReport:
        if not isinstance(bundle, MemoryBundle):
            raise ValueError("bundle_must_be_memory_bundle")

        seen = set()
        duplicate_ids = []
        keep_ids = []
        archive_ids = []
        memory_kinds = []
        scopes = []

        for item in bundle.items:
            if item.memory_kind not in memory_kinds:
                memory_kinds.append(item.memory_kind)

            if item.scope not in scopes:
                scopes.append(item.scope)

            if item.memory_id in seen:
                if item.memory_id not in duplicate_ids:
                    duplicate_ids.append(item.memory_id)
                archive_ids.append(item.memory_id)
                continue

            seen.add(item.memory_id)
            keep_ids.append(item.memory_id)

        report = CondenseReport(
            source_count=len(bundle.items),
            memories_created=0,
            memories_updated=0,
            duration_ms=0,
        )
        report.duplicate_memory_ids = duplicate_ids
        report.memory_kinds_present = memory_kinds
        report.scopes_present = scopes
        report.recommended_keep_ids = keep_ids
        report.recommended_archive_ids = archive_ids
        return report
