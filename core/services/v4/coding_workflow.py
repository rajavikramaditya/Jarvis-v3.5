# =========================================================
# FILE: core/services/v4/coding_workflow.py
# JARVIS v4 - SAFE CODING WORKFLOW (Phase 12)
# =========================================================
#
# CONTRACT:
# - Evidence-first coding workflow; inspect-only by default
# - No file writes without explicit approval boundary
# - No fake test success; no v3.5 runtime bypass
# =========================================================

import re
from pathlib import Path

from core.contracts.v4.coding import CodingWorkflowResult
from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
from core.services.v4.coding_edit_applier import MinimalCodingEditApplier
from core.services.v4.coding_repo_inspector import CodingRepoInspector
from core.services.v4.coding_test_runner import NoOpCodingTestRunner

CODING_MARKERS = (
    "code me",
    "code issue",
    "code fix",
    "fix proposal",
    "fix bug",
    "fix this",
    "bug ",
    "debug code",
    "repo inspect",
    "issue dhundo",
    "coding workflow",
)

BROAD_REWRITE_MARKERS = (
    "rewrite architecture",
    "refactor entire",
    "broad rewrite",
    "redesign architecture",
    "rewrite whole",
    "rewrite the codebase",
)

DEFAULT_TESTS = (
    "python -m unittest discover -s tests -p \"test_*.py\"",
    "python scripts/ci_replay_gate.py",
)

ASK_BEFORE_CHANGE_MARKERS = (
    "ask before",
    "before changing files",
    "without approval",
    "do not change files",
)


def is_coding_goal(
    question: str,
    *,
    goal_type: str | None = None,
) -> bool:
    if goal_type == "casual_answer":
        return False
    if goal_type in {"coding", "repo_inspection"}:
        return True
    text = question.lower()
    return any(marker in text for marker in CODING_MARKERS)


def should_run_coding(
    question: str,
    *,
    goal_type: str | None = None,
) -> bool:
    if _requests_direct_file_change(question):
        return True
    if goal_type == "casual_answer":
        return False
    if goal_type in {"coding", "repo_inspection"}:
        return True
    return is_coding_goal(question, goal_type=goal_type)


def requests_broad_rewrite(question: str) -> bool:
    text = question.lower()
    return any(marker in text for marker in BROAD_REWRITE_MARKERS)


def requests_explicit_approval_gate(question: str) -> bool:
    text = question.lower()
    return any(marker in text for marker in ASK_BEFORE_CHANGE_MARKERS)


def extract_target_files(question: str) -> list[str]:
    matches = re.findall(r"([A-Za-z0-9_./\\-]+\.(?:py|md|txt|json|yaml|yml))", question)
    cleaned = []
    for match in matches:
        normalized = match.replace("\\", "/").lstrip("./")
        if normalized and normalized not in cleaned:
            cleaned.append(normalized)
    return cleaned


def build_proposed_change_plan(
    question: str,
    *,
    inspection: dict,
    target_files: list[str],
) -> list[str]:
    steps = [
        "Read PROJECT_STATUS.md, AGENTS.md, and docs/master/JARVIS_MASTER_ROADMAP.md for active checkpoint boundaries.",
        "Use docs/master/JARVIS_MASTER_BLUEPRINT.md only as long-term architecture reference, not routine checkpoint instruction.",
        f"Repo evidence: {inspection.get('repo_evidence_summary', 'UNKNOWN')}",
        "Inspect target code paths read-only before proposing any edit.",
    ]
    if target_files:
        steps.append("Target files identified: " + ", ".join(target_files))
    else:
        steps.append("Identify exact target file(s) and failing evidence before any write.")
    steps.extend(
        [
            "Propose a minimal fix only; no architecture rewrite.",
            "Require explicit --approve before applying file changes.",
            "Run focused tests and replay gate after any approved edit.",
            "Update PROJECT_STATUS.md only after verified test evidence.",
        ]
    )
    if "fix proposal" in question.lower() or "issue dhundo" in question.lower():
        steps.insert(3, "Deliver inspect-only fix proposal; do not modify files yet.")
    return steps


class CodingWorkflowService:
    SERVICE_NAME = "v4_coding_workflow"

    def __init__(
        self,
        *,
        repo_root: str | Path | None = None,
        edit_applier=None,
        test_runner=None,
    ):
        self.repo_root = Path(repo_root or ".").resolve()
        self.inspector = CodingRepoInspector(self.repo_root)
        self.edit_applier = edit_applier or MinimalCodingEditApplier()
        self.test_runner = test_runner or NoOpCodingTestRunner()

    def run(
        self,
        question: str,
        *,
        bridge_result: V4RuntimeBridgeResult | None = None,
        approve: bool = False,
        base_dir: str | Path | None = None,
    ) -> CodingWorkflowResult:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question_must_be_non_empty")

        if requests_broad_rewrite(question):
            return _blocked(
                question,
                reason="Broad rewrite/architecture redesign requires explicit narrow scope and approval.",
            )

        goal_type = None
        if bridge_result is not None:
            goal_type = bridge_result.goal_intake_summary.get("goal_type")

        if not should_run_coding(question, goal_type=goal_type):
            return _not_needed(question)

        if bridge_result is not None and bridge_result.status == "blocked":
            pass

        inspection = self.inspector.inspect_rules_and_status()
        target_files = extract_target_files(question)
        plan = build_proposed_change_plan(
            question,
            inspection=inspection,
            target_files=target_files,
        )
        tests_to_run = list(DEFAULT_TESTS)
        remaining_risks = [
            "Repository state may differ from inspected rule files.",
            "Approved edits remain limited to whitelisted minimal fixes in Phase 12.",
        ]

        if not approve or requests_explicit_approval_gate(question):
            status = _inspect_status(question, approve=approve)
            return CodingWorkflowResult(
                status=status,
                original_request=question.strip(),
                coding_intent=_coding_intent(question),
                files_rules_status_inspected=inspection["files_inspected"],
                repo_evidence_summary=inspection["repo_evidence_summary"],
                proposed_change_plan=plan,
                approval_required=True,
                approval_reason=_approval_reason(question, approve=approve),
                approved_change_applied=False,
                files_changed=[],
                tests_to_run=tests_to_run,
                tests_run=[],
                test_results=[],
                verification_status="pending",
                remaining_risks=remaining_risks,
                next_recommended_action=_next_action(status, approve=approve),
                target_files=target_files,
            )

        if approve and not target_files:
            return CodingWorkflowResult(
                status="ready_to_apply",
                original_request=question.strip(),
                coding_intent=_coding_intent(question),
                files_rules_status_inspected=inspection["files_inspected"],
                repo_evidence_summary=inspection["repo_evidence_summary"],
                proposed_change_plan=plan,
                approval_required=False,
                approval_reason="Approval flag present; waiting for explicit target file evidence.",
                approved_change_applied=False,
                files_changed=[],
                tests_to_run=tests_to_run,
                tests_run=[],
                test_results=[],
                verification_status="pending",
                remaining_risks=remaining_risks,
                next_recommended_action="Provide a concrete target file path and rerun with --approve.",
                target_files=target_files,
            )

        return self._apply_approved_change(
            question,
            inspection=inspection,
            plan=plan,
            target_files=target_files,
            tests_to_run=tests_to_run,
            remaining_risks=remaining_risks,
            base_dir=base_dir or self.repo_root,
        )

    def _apply_approved_change(
        self,
        question: str,
        *,
        inspection: dict,
        plan: list[str],
        target_files: list[str],
        tests_to_run: list[str],
        remaining_risks: list[str],
        base_dir: str | Path,
    ) -> CodingWorkflowResult:
        root = Path(base_dir).resolve()
        target_path = root / target_files[0]
        apply_result = self.edit_applier.apply_minimal_fix(target_path)

        if not apply_result.get("applied"):
            return CodingWorkflowResult(
                status="approval_required",
                original_request=question.strip(),
                coding_intent=_coding_intent(question),
                files_rules_status_inspected=inspection["files_inspected"],
                repo_evidence_summary=inspection["repo_evidence_summary"],
                proposed_change_plan=plan,
                approval_required=True,
                approval_reason=f"Approved edit not applied: {apply_result.get('reason')}",
                approved_change_applied=False,
                files_changed=[],
                tests_to_run=tests_to_run,
                tests_run=[],
                test_results=[],
                verification_status="blocked",
                failure_reason=str(apply_result.get("reason")),
                remaining_risks=remaining_risks,
                next_recommended_action="Inspect target file evidence and rerun with a whitelisted minimal fix marker.",
                target_files=target_files,
            )

        test_results = self.test_runner.run(tests_to_run)
        tests_run = [item["command"] for item in test_results]
        all_passed = all(item.get("status") == "passed" for item in test_results)

        if not all_passed:
            return CodingWorkflowResult(
                status="verification_failed",
                original_request=question.strip(),
                coding_intent=_coding_intent(question),
                files_rules_status_inspected=inspection["files_inspected"],
                repo_evidence_summary=inspection["repo_evidence_summary"],
                proposed_change_plan=plan,
                approval_required=False,
                approval_reason="Approved edit applied but verification failed.",
                approved_change_applied=True,
                files_changed=list(apply_result.get("files_changed") or []),
                tests_to_run=tests_to_run,
                tests_run=tests_run,
                test_results=test_results,
                verification_status="failed",
                failure_reason=_summarize_test_failures(test_results),
                remaining_risks=remaining_risks + ["Do not update PROJECT_STATUS until tests pass."],
                next_recommended_action="Fix failing tests, rerun verification, then update status with evidence.",
                target_files=target_files,
            )

        return CodingWorkflowResult(
            status="applied",
            original_request=question.strip(),
            coding_intent=_coding_intent(question),
            files_rules_status_inspected=inspection["files_inspected"],
            repo_evidence_summary=inspection["repo_evidence_summary"],
            proposed_change_plan=plan,
            approval_required=False,
            approval_reason="Explicit --approve provided and verification passed.",
            approved_change_applied=True,
            files_changed=list(apply_result.get("files_changed") or []),
            tests_to_run=tests_to_run,
            tests_run=tests_run,
            test_results=test_results,
            verification_status="passed",
            remaining_risks=remaining_risks,
            next_recommended_action="Review diff evidence and update PROJECT_STATUS only if checkpoint rules require it.",
            target_files=target_files,
        )


def format_coding_summary(result: CodingWorkflowResult) -> str:
    if result.status == "not_needed":
        return "coding_workflow: not_needed"

    lines = [
        f"Coding status: {result.status}",
        f"Coding intent: {result.coding_intent}",
        "Inspected rules/status:",
    ]
    for item in result.files_rules_status_inspected:
        lines.append(f"  - {item}")
    lines.append(f"Repo evidence: {result.repo_evidence_summary}")
    lines.append("Proposed steps:")
    for step in result.proposed_change_plan[:6]:
        lines.append(f"  - {step}")
    if len(result.proposed_change_plan) > 6:
        lines.append(f"  - ... ({len(result.proposed_change_plan) - 6} more steps)")

    lines.append(f"Approval required: {'yes' if result.approval_required else 'no'}")
    lines.append(f"Approval reason: {result.approval_reason}")
    lines.append(f"Approved change applied: {'yes' if result.approved_change_applied else 'no'}")

    if result.target_files:
        lines.append("Target files: " + ", ".join(result.target_files))
    if result.files_changed:
        lines.append("Files changed: " + ", ".join(result.files_changed))
    if result.tests_to_run:
        lines.append("Tests to run:")
        for command in result.tests_to_run:
            lines.append(f"  - {command}")
    if result.tests_run:
        lines.append("Tests run:")
        for command in result.tests_run:
            lines.append(f"  - {command}")
    if result.test_results:
        lines.append("Test results:")
        for item in result.test_results:
            lines.append(
                f"  - {item.get('command')}: {item.get('status')} ({item.get('summary')})"
            )

    lines.append(f"Verification status: {result.verification_status}")
    if result.failure_reason:
        lines.append(f"Failure reason: {result.failure_reason}")
    if result.remaining_risks:
        lines.append("Remaining risks:")
        for risk in result.remaining_risks[:3]:
            lines.append(f"  - {risk}")
    lines.append(f"Next action: {result.next_recommended_action}")
    return "\n".join(lines)


def coding_exit_code(result: CodingWorkflowResult | None) -> int:
    if result is None:
        return 0
    if result.status in {"verification_failed", "failed"}:
        return 1
    return 0


def _coding_intent(question: str) -> str:
    text = question.lower()
    if "fix proposal" in text or "issue dhundo" in text:
        return "inspect repository evidence and propose a safe minimal fix"
    if "fix" in text or "bug" in text:
        return "identify and fix a minimal coding issue with verification"
    return "inspect codebase evidence and prepare a safe coding plan"


def _inspect_status(question: str, *, approve: bool) -> str:
    if approve:
        return "ready_to_apply"
    if requests_explicit_approval_gate(question):
        return "approval_required"
    if _requests_direct_file_change(question):
        return "approval_required"
    return "inspect_only"


def _requests_direct_file_change(question: str) -> bool:
    text = question.lower()
    if "fix proposal" in text or "proposal do" in text or "issue dhundo" in text:
        return False
    if extract_target_files(question):
        return True
    return any(
        marker in text
        for marker in (
            "fix this",
            "fix small",
            "fix bug",
            "change file",
            "modify file",
            "edit file",
        )
    )


def _approval_reason(question: str, *, approve: bool) -> str:
    if requests_explicit_approval_gate(question):
        return "User requested approval before any file modification."
    if not approve:
        return "File modifications require explicit --approve on the v4 command."
    return "Approval flag present."


def _next_action(status: str, *, approve: bool) -> str:
    if status == "ready_to_apply":
        return "Provide target file evidence and rerun with --approve after review."
    if status == "approval_required" and not approve:
        return "Review the proposed plan, then rerun with --approve if edits are approved."
    return "Continue inspect-only planning through the approved v3.5 path."


def _summarize_test_failures(test_results: list[dict]) -> str:
    failed = [item for item in test_results if item.get("status") != "passed"]
    if not failed:
        return "verification_failed"
    parts = []
    for item in failed:
        parts.append(f"{item.get('command')}: {item.get('summary')}")
    return "; ".join(parts)


def _not_needed(question: str) -> CodingWorkflowResult:
    return CodingWorkflowResult(
        status="not_needed",
        original_request=question.strip(),
        coding_intent="not applicable",
        files_rules_status_inspected=[],
        repo_evidence_summary="not applicable",
        proposed_change_plan=[],
        approval_required=False,
        approval_reason="Coding workflow not required for this goal.",
        approved_change_applied=False,
        files_changed=[],
        tests_to_run=[],
        tests_run=[],
        test_results=[],
        verification_status="not_applicable",
        remaining_risks=[],
        next_recommended_action="Continue with standard v4 intake/plan/bridge flow.",
    )


def _blocked(question: str, *, reason: str) -> CodingWorkflowResult:
    return CodingWorkflowResult(
        status="blocked",
        original_request=question.strip(),
        coding_intent=_coding_intent(question),
        files_rules_status_inspected=[],
        repo_evidence_summary="Inspection blocked.",
        proposed_change_plan=["Resolve blocking condition before proposing code changes."],
        approval_required=True,
        approval_reason=reason,
        approved_change_applied=False,
        files_changed=[],
        tests_to_run=list(DEFAULT_TESTS),
        tests_run=[],
        test_results=[],
        verification_status="blocked",
        failure_reason=reason,
        remaining_risks=["No repository write attempted while blocked."],
        next_recommended_action="Narrow the request or provide explicit approval and target evidence.",
    )
