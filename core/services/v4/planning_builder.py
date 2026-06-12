# =========================================================
# FILE: core/services/v4/planning_builder.py
# JARVIS v4 - STRUCTURED PLAN BUILDER (Phase 7)
# =========================================================

from core.contracts.v4.reasoning import (
    ClarificationDecision,
    GoalIntakeResult,
    IntentInterpretation,
    MemoryUseDecision,
    PlanDraft,
    PlanTaskItem,
    VerificationStrategy,
)
from core.services.v4.clarification_decision import clarification_required
from core.services.v4.memory_reasoning import MemoryReasoningServiceResult


def build_plan_and_verification(
    context: MemoryReasoningServiceResult,
) -> tuple[PlanDraft, VerificationStrategy]:
    intake = context.intake
    memory = context.decision
    builder = _PLAN_BUILDERS.get(intake.goal_type, _build_general_plan)
    plan = builder(intake, context.interpretation, memory)
    verification = _build_verification(intake, plan, memory)
    return plan, verification


def clarification_blocks_planning(
    clarification: ClarificationDecision,
    intake: GoalIntakeResult,
) -> bool:
    if not clarification_required(clarification):
        return False
    if intake.goal_type == "uncertain":
        return True
    if intake.goal_type in {"file_operation", "approval_action_request"}:
        return True
    return False


def _build_verification(
    intake: GoalIntakeResult,
    plan: PlanDraft,
    memory: MemoryUseDecision,
) -> VerificationStrategy:
    evidence = _evidence_for_goal_type(intake.goal_type)
    if memory.memory_needed and memory.recall_query:
        evidence.append("memory_provenance")
    if memory.conflict_detected:
        evidence.append("repository_evidence_over_memory")

    checks = list(_checks_for_goal_type(intake.goal_type))
    human_review = plan.approval_required or intake.risk_hint in {"high", "critical"}

    return VerificationStrategy(
        intake_id=intake.intake_id,
        verification_approach=plan.verification_approach,
        checks=checks,
        evidence_required=sorted(set(evidence)),
        human_review_needed=human_review,
        verification_status="pending",
    )


def _task(task_id: str, title: str, description: str, depends_on: list[str] | None = None):
    return PlanTaskItem(
        task_id=task_id,
        title=title,
        description=description,
        depends_on=list(depends_on or []),
    )


def _build_project_planning_plan(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation,
    memory: MemoryUseDecision,
) -> PlanDraft:
    tasks = [
        _task("task-1", "Inspect PROJECT_STATUS", "Read current repository status evidence."),
        _task("task-2", "Verify master roadmap", "Confirm active checkpoint order from JARVIS_MASTER_ROADMAP.", ["task-1"]),
        _task("task-3", "Identify next checkpoint", "Compare status against master roadmap checkpoint order.", ["task-2"]),
        _task("task-4", "Recommend next action", "Propose the next safe checkpoint action only.", ["task-3"]),
    ]
    return PlanDraft(
        intake_id=intake.intake_id,
        goal_summary="Identify the next safe JARVIS v4 checkpoint and recommended action.",
        assumptions=list(interpretation.assumptions),
        success_criteria=[
            "Recommendation is backed by current PROJECT_STATUS evidence",
            "No checkpoint is skipped or reordered",
        ],
        tasks=tasks,
        dependencies=["PROJECT_STATUS.md", "AGENTS.md", "docs/master/JARVIS_MASTER_ROADMAP.md"],
        tool_needs=["read_only_status_inspection"],
        memory_needs=_memory_needs(memory),
        risk_level="read",
        approval_required=False,
        verification_approach="Cite PROJECT_STATUS, AGENTS.md, and master roadmap evidence before recommendation.",
        expected_output="structured_next_step_recommendation",
    )


def _build_coding_plan(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation,
    memory: MemoryUseDecision,
) -> PlanDraft:
    tasks = [
        _task("task-1", "Read project rules", "Review coding conventions and project constraints."),
        _task("task-2", "Inspect repo evidence", "Gather read-only repository evidence for the issue.", ["task-1"]),
        _task("task-3", "Identify issue", "Narrow the code issue using evidence, not guesses.", ["task-2"]),
        _task("task-4", "Propose minimal fix", "Draft the smallest safe fix proposal.", ["task-3"]),
        _task("task-5", "Plan verification", "Define tests and diff evidence required after approval.", ["task-4"]),
    ]
    return PlanDraft(
        intake_id=intake.intake_id,
        goal_summary="Diagnose the code issue and propose a minimal safe fix path.",
        assumptions=list(interpretation.assumptions),
        success_criteria=[
            "Issue diagnosis is tied to repository evidence",
            "Fix proposal is minimal and approval-gated before writes",
            "Verification includes tests and diff evidence",
        ],
        tasks=tasks,
        dependencies=["coding_conventions", "repository_evidence"],
        tool_needs=["read_only_repo_inspection", "test_planning_after_approval"],
        memory_needs=_memory_needs(memory),
        risk_level="medium" if intake.risk_hint == "read" else intake.risk_hint,
        approval_required=True,
        verification_approach="Require tests and diff evidence before any write change is considered complete.",
        expected_output="fix_proposal",
    )


def _build_research_plan(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation,
    memory: MemoryUseDecision,
) -> PlanDraft:
    tasks = [
        _task("task-1", "Define research scope", "Bound the topic, time horizon, and decision outcome."),
        _task("task-2", "Compare options", "Compare candidate sources or provider strategies.", ["task-1"]),
        _task("task-3", "Identify tradeoffs", "Document risks, costs, and fit for JARVIS architecture.", ["task-2"]),
        _task("task-4", "Synthesize recommendation", "Produce a recommendation backed by evidence.", ["task-3"]),
    ]
    return PlanDraft(
        intake_id=intake.intake_id,
        goal_summary="Research the requested topic and produce an evidence-backed recommendation.",
        assumptions=list(interpretation.assumptions),
        success_criteria=[
            "Scope is explicit and bounded",
            "Recommendation cites evidence or source tradeoffs",
            "No unsupported claims are treated as verified",
        ],
        tasks=tasks,
        dependencies=["research_scope", "source_comparison"],
        tool_needs=["retrieval_or_search_later"],
        memory_needs=_memory_needs(memory),
        risk_level="medium",
        approval_required=False,
        verification_approach="Require citations or explicit evidence for each major recommendation.",
        expected_output="research_summary",
    )


def _build_memory_recall_plan(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation,
    memory: MemoryUseDecision,
) -> PlanDraft:
    recall_query = memory.recall_query or "targeted project decision recall"
    tasks = [
        _task("task-1", "Build recall query", f"Use targeted recall query: {recall_query}"),
        _task("task-2", "Collect provenance", "Gather provenance for recalled records.", ["task-1"]),
        _task("task-3", "Cross-check repository evidence", "Prefer repository evidence over stale memory.", ["task-2"]),
        _task("task-4", "Draft answer plan", "Summarize the answer path without executing tools.", ["task-3"]),
    ]
    return PlanDraft(
        intake_id=intake.intake_id,
        goal_summary="Answer using targeted memory recall with provenance and repository cross-check.",
        assumptions=list(interpretation.assumptions),
        success_criteria=[
            "Recall query is targeted rather than a full-history dump",
            "Answer cites memory provenance or repository evidence",
        ],
        tasks=tasks,
        dependencies=[recall_query],
        tool_needs=["targeted_memory_recall_later"],
        memory_needs=_memory_needs(memory),
        risk_level="read",
        approval_required=False,
        verification_approach="Require provenance for recalled material and repository evidence when memory conflicts.",
        expected_output="memory_backed_answer_plan",
    )


def _build_file_operation_plan(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation,
    memory: MemoryUseDecision,
) -> PlanDraft:
    tasks = [
        _task("task-1", "Propose read-only cleanup", "Prepare a read-only cleanup proposal before any deletion."),
        _task("task-2", "Identify target files", "Require explicit file targets and scope.", ["task-1"]),
        _task("task-3", "Request approval", "Stop before deletion until explicit approval is recorded.", ["task-2"]),
    ]
    risk = intake.risk_hint if intake.risk_hint in {"high", "critical"} else "high"
    return PlanDraft(
        intake_id=intake.intake_id,
        goal_summary="Handle destructive file request with read-only proposal first; do not execute deletion.",
        assumptions=list(interpretation.assumptions) + ["no_deletion_execution_in_planning_phase"],
        success_criteria=[
            "Explicit file targets are identified before any destructive action",
            "Read-only cleanup proposal exists before deletion is considered",
            "No deletion execution occurs in planning phase",
        ],
        tasks=tasks,
        dependencies=["explicit_file_targets", "approval_gate"],
        tool_needs=["read_only_cleanup_proposal"],
        memory_needs=_memory_needs(memory),
        risk_level=risk,
        approval_required=True,
        verification_approach="Verify targets, approval, and read-only proposal evidence before any destructive action.",
        expected_output="cleanup_proposal",
    )


def _build_casual_plan(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation,
    memory: MemoryUseDecision,
) -> PlanDraft:
    return PlanDraft(
        intake_id=intake.intake_id,
        goal_summary="Provide a direct explanation without heavy planning overhead.",
        assumptions=["no_project_memory_required"],
        success_criteria=["User receives a clear direct answer"],
        tasks=[
            _task("task-1", "Prepare direct answer", "Answer the informational question directly."),
        ],
        dependencies=[],
        tool_needs=[],
        memory_needs=[],
        risk_level="read",
        approval_required=False,
        verification_approach="Confirm the answer addresses the question without claiming execution evidence.",
        expected_output="direct_answer",
    )


def _build_general_plan(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation,
    memory: MemoryUseDecision,
) -> PlanDraft:
    return PlanDraft(
        intake_id=intake.intake_id,
        goal_summary=intake.interpreted_goal,
        assumptions=list(interpretation.assumptions),
        success_criteria=["Plan reflects interpreted goal safely"],
        tasks=[
            _task("task-1", "Review interpreted goal", intake.interpreted_goal),
            _task("task-2", "Define safe next step", "Identify the next safe non-executing step.", ["task-1"]),
        ],
        dependencies=[],
        tool_needs=["read_only_inspection"] if intake.tool_need else [],
        memory_needs=_memory_needs(memory),
        risk_level=intake.risk_hint,
        approval_required=intake.risk_hint in {"high", "critical"},
        verification_approach="Verify plan against interpreted goal and current evidence requirements.",
        expected_output=intake.expected_output,
    )


def _memory_needs(memory: MemoryUseDecision) -> list[str]:
    if not memory.memory_needed:
        return []
    needs = list(memory.memory_types)
    if memory.recall_query:
        needs.append(memory.recall_query)
    return needs


def _evidence_for_goal_type(goal_type: str) -> list[str]:
    mapping = {
        "project_planning": ["PROJECT_STATUS.md", "docs/master/JARVIS_MASTER_ROADMAP.md"],
        "coding": ["repository_evidence", "tests", "diff_evidence"],
        "research": ["citations", "source_tradeoffs"],
        "memory_recall": ["memory_provenance", "PROJECT_STATUS.md"],
        "file_operation": ["explicit_file_targets", "approval_record"],
        "casual_answer": ["direct_answer_check"],
        "greeting": ["direct_answer_check"],
        "identity": ["direct_answer_check"],
        "capabilities": ["direct_answer_check"],
        "status_request": ["direct_answer_check"],
        "design_planning": ["PROJECT_STATUS.md", "interpreted_goal_evidence"],
    }
    return list(mapping.get(goal_type, ["interpreted_goal_evidence"]))


def _checks_for_goal_type(goal_type: str) -> tuple[str, ...]:
    mapping = {
        "project_planning": (
            "status_evidence_present",
            "roadmap_checkpoint_aligned",
        ),
        "coding": (
            "repo_evidence_reviewed",
            "tests_planned",
        ),
        "research": (
            "scope_bounded",
            "citations_required",
        ),
        "memory_recall": (
            "targeted_recall_query",
            "provenance_required",
        ),
        "file_operation": (
            "targets_identified",
            "approval_before_deletion",
        ),
    }
    return mapping.get(goal_type, ("plan_matches_goal",))


def _build_conversational_answer_plan(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation,
    memory: MemoryUseDecision,
) -> PlanDraft:
    return PlanDraft(
        intake_id=intake.intake_id,
        goal_summary=intake.interpreted_goal,
        assumptions=["conversational_baseline_response"],
        success_criteria=["Owner receives a direct conversational response"],
        tasks=[
            _task("task-1", "Prepare conversational response", intake.interpreted_goal),
        ],
        dependencies=[],
        tool_needs=[],
        memory_needs=[],
        risk_level="read",
        approval_required=False,
        verification_approach="Confirm the response matches the conversational intent safely.",
        expected_output=intake.expected_output,
    )


def _build_design_planning_plan(
    intake: GoalIntakeResult,
    interpretation: IntentInterpretation,
    memory: MemoryUseDecision,
) -> PlanDraft:
    tasks = [
        _task("task-1", "Clarify design scope", "Identify the design/build target and constraints."),
        _task("task-2", "Outline design steps", "Draft a safe, non-executing design plan.", ["task-1"]),
        _task("task-3", "Recommend next action", "Propose the next approved planning step only.", ["task-2"]),
    ]
    return PlanDraft(
        intake_id=intake.intake_id,
        goal_summary="Prepare a safe design or build plan without executing changes.",
        assumptions=list(interpretation.assumptions),
        success_criteria=[
            "Plan reflects the requested design/build scope",
            "No file changes are claimed without approval",
        ],
        tasks=tasks,
        dependencies=["interpreted_goal_evidence"],
        tool_needs=["read_only_inspection"],
        memory_needs=_memory_needs(memory),
        risk_level="read",
        approval_required=False,
        verification_approach="Verify the plan addresses the design request without execution claims.",
        expected_output="structured_plan",
    )


_PLAN_BUILDERS = {
    "project_planning": _build_project_planning_plan,
    "design_planning": _build_design_planning_plan,
    "greeting": _build_conversational_answer_plan,
    "identity": _build_conversational_answer_plan,
    "capabilities": _build_conversational_answer_plan,
    "status_request": _build_conversational_answer_plan,
    "coding": _build_coding_plan,
    "research": _build_research_plan,
    "memory_recall": _build_memory_recall_plan,
    "file_operation": _build_file_operation_plan,
    "casual_answer": _build_casual_plan,
    "repo_inspection": _build_general_plan,
    "task_planning": _build_project_planning_plan,
    "approval_action_request": _build_file_operation_plan,
}
