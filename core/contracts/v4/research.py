# =========================================================
# FILE: core/contracts/v4/research.py
# JARVIS v4 - RESEARCH WORKFLOW CONTRACTS (Phase 11)
# =========================================================

from dataclasses import dataclass, field
from datetime import datetime, timezone

V4_RESEARCH_STATUSES = {
    "ready",
    "insufficient_evidence",
    "conflicting_evidence",
    "blocked",
    "failed",
    "not_needed",
}


def _require_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value


def _require_bool(value, field_name):
    if not isinstance(value, bool):
        raise ValueError(f"{field_name}_must_be_bool")
    return value


def _require_list(value, field_name):
    if not isinstance(value, list):
        raise ValueError(f"{field_name}_must_be_list")
    return list(value)


def _validate_choice(value, allowed, field_name):
    if value not in allowed:
        raise ValueError(f"invalid_{field_name}")
    return value


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ResearchEvidenceItem:
    source_id: str
    title: str
    url_or_path: str
    retrieved_at: str
    claim: str
    provider_name: str = "static_fixture"
    claim_supported: str | None = None

    def __post_init__(self):
        self.source_id = _require_text(self.source_id, "source_id")
        self.title = _require_text(self.title, "title")
        self.url_or_path = _require_text(self.url_or_path, "url_or_path")
        self.retrieved_at = _require_text(self.retrieved_at, "retrieved_at")
        self.claim = _require_text(self.claim, "claim")
        self.provider_name = _require_text(self.provider_name, "provider_name")
        if self.claim_supported is not None:
            self.claim_supported = _require_text(self.claim_supported, "claim_supported")

    def to_dict(self):
        return {
            "source_id": self.source_id,
            "title": self.title,
            "url_or_path": self.url_or_path,
            "retrieved_at": self.retrieved_at,
            "claim": self.claim,
            "provider_name": self.provider_name,
            "claim_supported": self.claim_supported,
        }

    @classmethod
    def from_dict(cls, payload):
        if not isinstance(payload, dict):
            raise ValueError("payload_must_be_dict")
        return cls(
            source_id=payload.get("source_id", "evidence_unknown"),
            title=payload.get("title", "untitled"),
            url_or_path=payload.get("url_or_path", "fixture://unknown"),
            retrieved_at=payload.get("retrieved_at", _now_iso()),
            claim=payload.get("claim", "unspecified"),
            provider_name=payload.get("provider_name", "static_fixture"),
            claim_supported=payload.get("claim_supported"),
        )


@dataclass
class ResearchWorkflowResult:
    status: str
    original_question: str
    research_scope: str
    subquestions: list[str]
    evidence_items: list[ResearchEvidenceItem]
    source_comparison: str
    conflict_detected: bool
    synthesis: str | None
    uncertainty: str
    assumptions: list[str]
    recommendation: str
    next_action: str
    limitations: list[str]
    conflict_summary: str | None = None
    conflicts: list[str] = field(default_factory=list)
    stale_information_risk: bool = False
    artifact_reference: str | None = None
    citations: list[dict] = field(default_factory=list)

    def __post_init__(self):
        _validate_choice(self.status, V4_RESEARCH_STATUSES, "status")
        self.original_question = _require_text(self.original_question, "original_question")
        self.research_scope = _require_text(self.research_scope, "research_scope")
        self.subquestions = _require_list(self.subquestions, "subquestions")
        if not isinstance(self.evidence_items, list):
            raise ValueError("evidence_items_must_be_list")
        self.source_comparison = _require_text(self.source_comparison, "source_comparison")
        _require_bool(self.conflict_detected, "conflict_detected")
        self.uncertainty = _require_text(self.uncertainty, "uncertainty")
        self.assumptions = _require_list(self.assumptions, "assumptions")
        self.recommendation = _require_text(self.recommendation, "recommendation")
        self.next_action = _require_text(self.next_action, "next_action")
        self.limitations = _require_list(self.limitations, "limitations")
        self.conflicts = _require_list(self.conflicts, "conflicts")
        if not isinstance(self.citations, list):
            raise ValueError("citations_must_be_list")
        if self.status == "ready" and not self.synthesis:
            raise ValueError("ready_status_requires_synthesis")
        if self.status == "insufficient_evidence" and self.synthesis:
            raise ValueError("insufficient_evidence_must_not_synthesize")

    def to_dict(self):
        return {
            "status": self.status,
            "original_question": self.original_question,
            "research_scope": self.research_scope,
            "subquestions": list(self.subquestions),
            "evidence_items": [item.to_dict() for item in self.evidence_items],
            "source_comparison": self.source_comparison,
            "conflict_detected": self.conflict_detected,
            "conflict_summary": self.conflict_summary,
            "conflicts": list(self.conflicts),
            "synthesis": self.synthesis,
            "uncertainty": self.uncertainty,
            "assumptions": list(self.assumptions),
            "recommendation": self.recommendation,
            "next_action": self.next_action,
            "limitations": list(self.limitations),
            "stale_information_risk": self.stale_information_risk,
            "artifact_reference": self.artifact_reference,
            "citations": list(self.citations),
        }
