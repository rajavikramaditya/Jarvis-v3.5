# =========================================================
# FILE: core/services/v4/research_evidence_source.py
# JARVIS v4 - RESEARCH EVIDENCE SOURCES (Phase 11)
# =========================================================
#
# CONTRACT:
# - Provider-independent evidence retrieval abstraction
# - Deterministic fixtures for tests; no real network in default path
# =========================================================

from core.contracts.v4.research import ResearchEvidenceItem

PROVIDER_STRATEGY_FIXTURE = [
    ResearchEvidenceItem(
        source_id="evidence_1",
        title="Local-first deterministic fallback",
        url_or_path="fixture://v4/provider_local_fallback.md",
        retrieved_at="2026-06-09T00:00:00+00:00",
        claim="Fake/local provider enables offline deterministic tests without API keys.",
        provider_name="static_fixture",
        claim_supported="provider quality and local fallback safety",
    ),
    ResearchEvidenceItem(
        source_id="evidence_2",
        title="OpenAI-compatible HTTP adapter",
        url_or_path="fixture://v4/openai_compatible_adapter.md",
        retrieved_at="2026-06-09T00:00:00+00:00",
        claim="Configured HTTP adapter supports optional cloud models with safe fallback.",
        provider_name="static_fixture",
        claim_supported="provider flexibility and cost/latency tradeoffs",
    ),
    ResearchEvidenceItem(
        source_id="evidence_3",
        title="Approval and verification gates",
        url_or_path="docs/v4/PROVIDER_SETUP.md",
        retrieved_at="2026-06-09T00:00:00+00:00",
        claim="Provider usage must remain behind approval/verification; model output is not completion evidence.",
        provider_name="static_fixture",
        claim_supported="safety requirements for provider strategy",
    ),
]

CONFLICTING_FIXTURE = [
    ResearchEvidenceItem(
        source_id="evidence_a",
        title="Provider A pricing snapshot",
        url_or_path="fixture://pricing/provider_a.json",
        retrieved_at="2026-06-01T00:00:00+00:00",
        claim="Provider A is the cheapest option today.",
        provider_name="conflicting_fixture",
        claim_supported="current pricing",
    ),
    ResearchEvidenceItem(
        source_id="evidence_b",
        title="Provider B pricing snapshot",
        url_or_path="fixture://pricing/provider_b.json",
        retrieved_at="2026-06-08T00:00:00+00:00",
        claim="Provider B is the cheapest option today.",
        provider_name="conflicting_fixture",
        claim_supported="current pricing",
    ),
]


class StaticResearchEvidenceSource:
    source_name = "static_fixture"

    @property
    def available(self) -> bool:
        return True

    def supports_current_facts(self) -> bool:
        return False

    def retrieve(self, question: str, subquestions: list[str]) -> list[ResearchEvidenceItem]:
        _ = (question, subquestions)
        return list(PROVIDER_STRATEGY_FIXTURE)


class ConflictingResearchEvidenceSource:
    source_name = "conflicting_fixture"

    @property
    def available(self) -> bool:
        return True

    def supports_current_facts(self) -> bool:
        return True

    def retrieve(self, question: str, subquestions: list[str]) -> list[ResearchEvidenceItem]:
        _ = (question, subquestions)
        return list(CONFLICTING_FIXTURE)


class EmptyResearchEvidenceSource:
    source_name = "none"

    @property
    def available(self) -> bool:
        return False

    def supports_current_facts(self) -> bool:
        return False

    def retrieve(self, question: str, subquestions: list[str]) -> list[ResearchEvidenceItem]:
        _ = (question, subquestions)
        return []


class ConfiguredResearchEvidenceSource:
    """Wraps a static fixture set for explicit test/service configuration."""

    def __init__(
        self,
        items: list[ResearchEvidenceItem],
        *,
        supports_current_facts: bool = False,
        source_name: str = "configured_fixture",
    ):
        self._items = list(items)
        self._supports_current = supports_current_facts
        self.source_name = source_name

    @property
    def available(self) -> bool:
        return bool(self._items)

    def supports_current_facts(self) -> bool:
        return self._supports_current

    def retrieve(self, question: str, subquestions: list[str]) -> list[ResearchEvidenceItem]:
        _ = (question, subquestions)
        return list(self._items)
