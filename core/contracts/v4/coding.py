# =========================================================
# FILE: core/contracts/v4/coding.py
# JARVIS v4 - CODING WORKFLOW CONTRACTS (Phase 12)
# =========================================================

from dataclasses import dataclass, field

V4_CODING_STATUSES = {
    "inspect_only",
    "approval_required",
    "ready_to_apply",
    "applied",
    "verification_failed",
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


@dataclass
class CodingWorkflowResult:
    status: str
    original_request: str
    coding_intent: str
    files_rules_status_inspected: list[str]
    repo_evidence_summary: str
    proposed_change_plan: list[str]
    approval_required: bool
    approval_reason: str
    approved_change_applied: bool
    files_changed: list[str]
    tests_to_run: list[str]
    tests_run: list[str]
    test_results: list[dict]
    verification_status: str
    remaining_risks: list[str]
    next_recommended_action: str
    failure_reason: str | None = None
    target_files: list[str] = field(default_factory=list)

    def __post_init__(self):
        _validate_choice(self.status, V4_CODING_STATUSES, "status")
        self.original_request = _require_text(self.original_request, "original_request")
        self.coding_intent = _require_text(self.coding_intent, "coding_intent")
        self.files_rules_status_inspected = _require_list(
            self.files_rules_status_inspected,
            "files_rules_status_inspected",
        )
        self.repo_evidence_summary = _require_text(
            self.repo_evidence_summary,
            "repo_evidence_summary",
        )
        self.proposed_change_plan = _require_list(
            self.proposed_change_plan,
            "proposed_change_plan",
        )
        _require_bool(self.approval_required, "approval_required")
        self.approval_reason = _require_text(self.approval_reason, "approval_reason")
        _require_bool(self.approved_change_applied, "approved_change_applied")
        self.files_changed = _require_list(self.files_changed, "files_changed")
        self.tests_to_run = _require_list(self.tests_to_run, "tests_to_run")
        self.tests_run = _require_list(self.tests_run, "tests_run")
        if not isinstance(self.test_results, list):
            raise ValueError("test_results_must_be_list")
        self.verification_status = _require_text(
            self.verification_status,
            "verification_status",
        )
        self.remaining_risks = _require_list(self.remaining_risks, "remaining_risks")
        self.next_recommended_action = _require_text(
            self.next_recommended_action,
            "next_recommended_action",
        )
        self.target_files = _require_list(self.target_files, "target_files")
        if self.status == "applied" and not self.approved_change_applied:
            raise ValueError("applied_status_requires_approved_change")
        if self.status == "verification_failed" and self.verification_status == "passed":
            raise ValueError("verification_failed_must_not_claim_passed")

    def to_dict(self):
        return {
            "status": self.status,
            "original_request": self.original_request,
            "coding_intent": self.coding_intent,
            "files_rules_status_inspected": list(self.files_rules_status_inspected),
            "repo_evidence_summary": self.repo_evidence_summary,
            "proposed_change_plan": list(self.proposed_change_plan),
            "approval_required": self.approval_required,
            "approval_reason": self.approval_reason,
            "approved_change_applied": self.approved_change_applied,
            "files_changed": list(self.files_changed),
            "tests_to_run": list(self.tests_to_run),
            "tests_run": list(self.tests_run),
            "test_results": list(self.test_results),
            "verification_status": self.verification_status,
            "failure_reason": self.failure_reason,
            "remaining_risks": list(self.remaining_risks),
            "next_recommended_action": self.next_recommended_action,
            "target_files": list(self.target_files),
        }
