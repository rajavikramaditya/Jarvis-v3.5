# =========================================================
# FILE: core/services/v4/learning_integration_service.py
# JARVIS v4 - LEARNING AND CORRECTION INTEGRATION (Phase 13)
# =========================================================
#
# CONTRACT:
# - Bounded, inspectable learning integration with v3.5 memory foundation
# - No uncontrolled memory writes, runtime bypass, or repo evidence overwrite
# =========================================================

import re
from pathlib import Path

from core.contracts.v4.coding import CodingWorkflowResult
from core.contracts.v4.learning import V4LearningIntegrationResult
from core.contracts.v4.research import ResearchWorkflowResult
from core.contracts.v4.runtime_bridge import V4RuntimeBridgeResult
from core.services.memory import MemoryService
from core.services.v4.learning_correction_classifier import (
    classify_correction,
    is_user_correction,
)
from core.services.v4.learning_value_evaluator import evaluate_learning_value
from core.services.v4.feedback_learner import FeedbackLearner
from core.services.v4.semantic_intake import configure_semantic_lesson_store
from core.services.v4.semantic_lesson_store import SemanticLessonStore, default_semantic_lesson_store
from core.services.v4.v35_learning_adapter import V35LearningFoundationAdapter

FAILURE_MARKERS = (
    "provider returned invalid",
    "verification failed",
    "invalid structured output",
    "runtime failure",
    "failed run",
)

SUCCESS_MARKERS = (
    "completed after full suite",
    "replay gate passed",
    "verified run",
    "phase complete",
)

REPEATED_PATTERN_MARKERS = (
    "repeatedly asks",
    "repeated task pattern",
    "after each phase",
    "checkpoint prompt bundle",
)

SKILL_PATTERN_FIXTURE = (
    "Generate checkpoint implementation prompt bundle using PROJECT_STATUS.md "
    "+ AGENTS.md + docs/master/JARVIS_MASTER_ROADMAP.md + evidence rules; "
    "use docs/master/JARVIS_MASTER_BLUEPRINT.md as architecture reference only."
)


class LearningIntegrationService:
    SERVICE_NAME = "v4_learning_integration"

    def __init__(
        self,
        *,
        memory_path: str | None = None,
        adapter=None,
        semantic_lesson_store: SemanticLessonStore | None = None,
        feedback_learner: FeedbackLearner | None = None,
    ):
        memory_service = None
        if memory_path:
            memory_service = MemoryService(memory_path)
        self.adapter = adapter or V35LearningFoundationAdapter(memory_service)
        self.semantic_lesson_store = semantic_lesson_store or default_semantic_lesson_store()
        self.feedback_learner = feedback_learner or FeedbackLearner(
            lesson_store=self.semantic_lesson_store,
        )
        configure_semantic_lesson_store(self.semantic_lesson_store)

    def run(
        self,
        text: str,
        *,
        approve: bool = False,
        bridge_result: V4RuntimeBridgeResult | None = None,
        research_result: ResearchWorkflowResult | None = None,
        coding_result: CodingWorkflowResult | None = None,
        repo_root: str | Path | None = None,
    ) -> V4LearningIntegrationResult:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text_must_be_non_empty")

        cleaned = text.strip()
        correction_type = classify_correction(cleaned)
        if correction_type == "unsafe_instruction":
            return _rejected(
                cleaned,
                "user_correction",
                "Unsafe instruction rejected; learning skipped.",
            )
        if correction_type == "external_instruction":
            return _rejected(
                cleaned,
                "user_correction",
                "External content treated as data only; not stored as instruction.",
            )

        learning_type = detect_learning_type(
            cleaned,
            bridge_result=bridge_result,
            research_result=research_result,
            coding_result=coding_result,
        )
        if learning_type == "not_applicable":
            return _not_needed(cleaned)

        repo_note = _repo_evidence_note(repo_root, cleaned)
        evaluation = evaluate_learning_value(
            cleaned,
            learning_type=learning_type,
            repo_evidence_note=repo_note,
        )

        if evaluation.get("rejected"):
            return _rejected(cleaned, learning_type, evaluation["reason"])
        if not evaluation.get("should_learn"):
            return _skipped(cleaned, learning_type, evaluation["reason"])

        needs_approval = bool(evaluation.get("approval_required"))
        if needs_approval and not approve:
            return _pending_approval(
                cleaned,
                learning_type,
                evaluation["reason"],
                repo_note=repo_note,
            )

        if not self.adapter.available:
            return _failed(cleaned, learning_type, "learning_backend_unavailable")

        if learning_type == "user_correction":
            return self._learn_correction(cleaned, evaluation["reason"], repo_note)
        if learning_type == "failure_lesson":
            return self._learn_failure(cleaned, evaluation["reason"])
        if learning_type == "success_lesson":
            return self._learn_success(cleaned, evaluation["reason"])
        if learning_type == "skill_candidate":
            return self._learn_skill_candidate(cleaned, evaluation["reason"], approve=approve)
        if learning_type == "replay_case_candidate":
            return self._learn_replay_candidate(cleaned, evaluation["reason"], approve=approve)

        return _skipped(cleaned, learning_type, "Unsupported learning type.")

    def _learn_correction(self, text: str, reason: str, repo_note: str | None) -> V4LearningIntegrationResult:
        correction_type = classify_correction(text)
        lesson = (
            f"Owner correction ({correction_type}): {text.strip()}. "
            "Use as planning candidate only; verify against repository evidence before acting."
        )
        record = self.adapter.store_correction(
            text=text,
            correction_type=correction_type,
            lesson=lesson,
        )
        feedback_result = self.feedback_learner.ingest_owner_correction(
            original_input=text,
            previous_interpretation_summary=f"Prior routing/classification: {correction_type}",
            previous_output_summary="Prior assistant output required owner correction.",
            corrected_interpretation=text.strip(),
            corrected_output_summary=lesson,
            owner_confirmed=True,
            source_event_id=record["correction_id"],
            repo_note=repo_note,
        )
        semantic_lesson_dict = feedback_result.semantic_lesson
        semantic_lesson_id = None
        if semantic_lesson_dict is not None:
            semantic_lesson_id = semantic_lesson_dict.get("lesson_id")
        summary = (
            f"Stored correction candidate {record['correction_id']} as procedural memory. "
            f"Feedback {feedback_result.feedback.feedback_id} status={feedback_result.feedback.status}. "
        )
        if semantic_lesson_id:
            summary += f"Stored semantic lesson {semantic_lesson_id}. "
        summary += (
            f"Regression candidate {feedback_result.regression_candidate.candidate_id}. "
            f"Training candidate {feedback_result.training_candidate.candidate_id}. "
            f"{lesson} "
            f"{repo_note or 'Repository evidence wins over memory.'}"
        )
        return V4LearningIntegrationResult(
            status="learned",
            learning_type="user_correction",
            source_event=text,
            should_learn=True,
            reason=reason,
            approval_required=False,
            stored=True,
            inspectable_summary=summary,
            memory_update_candidate={"kind": "procedural", "source": record["source"]},
            correction_record=record,
            storage_reference=record["memory_id"],
            semantic_lesson_id=semantic_lesson_id,
            semantic_lesson_record=semantic_lesson_dict,
            feedback_record=feedback_result.to_dict(),
            regression_candidate=feedback_result.regression_candidate.to_dict(),
            training_candidate=feedback_result.training_candidate.to_dict(),
        )

    def _learn_failure(self, text: str, reason: str) -> V4LearningIntegrationResult:
        lesson = f"Failure observed: {text.strip()}"
        prevention = "Validate structured outputs and verification before claiming success."
        failure = self.adapter.store_failure_lesson(
            text=text,
            lesson=lesson,
            prevention=prevention,
        )
        replay = self.adapter.store_replay_case_candidate(
            text=text,
            reason="Replay behavior after failure to prevent regression.",
        )
        feedback_result = self.feedback_learner.ingest_verified_failure(
            original_input=text,
            previous_interpretation_summary="Verified failure observed in workflow/runtime.",
            previous_output_summary=text.strip(),
            failure_type="bad_plan",
            corrected_output_summary=prevention,
            owner_confirmed=False,
            source_event_id=failure["failure_lesson_id"],
        )
        summary = (
            f"Stored failure lesson {failure['failure_lesson_id']} and replay candidate "
            f"{replay['replay_case_id']}. "
            f"Feedback {feedback_result.feedback.feedback_id} status={feedback_result.feedback.status}."
        )
        return V4LearningIntegrationResult(
            status="learned",
            learning_type="failure_lesson",
            source_event=text,
            should_learn=True,
            reason=reason,
            approval_required=False,
            stored=True,
            inspectable_summary=summary,
            failure_lesson=failure,
            replay_case_candidate=replay,
            storage_reference=failure["memory_id"],
            feedback_record=feedback_result.to_dict(),
            regression_candidate=feedback_result.regression_candidate.to_dict(),
            training_candidate=feedback_result.training_candidate.to_dict(),
        )

    def _learn_success(self, text: str, reason: str) -> V4LearningIntegrationResult:
        if "failed" in text.lower() or "not verified" in text.lower():
            return _skipped(
                text,
                "success_lesson",
                "Failed verification must not be stored as success.",
            )
        lesson = f"Verified success candidate: {text.strip()}"
        success = self.adapter.store_success_lesson(
            text=text,
            lesson=lesson,
            evidence_summary=text.strip(),
        )
        summary = f"Stored success lesson candidate {success['success_lesson_id']} with evidence summary."
        return V4LearningIntegrationResult(
            status="learned",
            learning_type="success_lesson",
            source_event=text,
            should_learn=True,
            reason=reason,
            approval_required=False,
            stored=True,
            inspectable_summary=summary,
            success_lesson=success,
            storage_reference=success["memory_id"],
        )

    def _learn_skill_candidate(
        self,
        text: str,
        reason: str,
        *,
        approve: bool,
    ) -> V4LearningIntegrationResult:
        skill_summary = SKILL_PATTERN_FIXTURE
        if not approve:
            return _pending_approval(
                text,
                "skill_candidate",
                reason,
                skill_candidate={
                    "skill_summary": skill_summary,
                    "promotion_status": "candidate",
                },
            )
        candidate = self.adapter.store_skill_candidate(
            pattern=text,
            skill_summary=skill_summary,
        )
        summary = (
            f"Stored skill candidate {candidate['skill_id']} pending eval/approval; "
            "not auto-certified as an active skill."
        )
        return V4LearningIntegrationResult(
            status="learned",
            learning_type="skill_candidate",
            source_event=text,
            should_learn=True,
            reason=reason,
            approval_required=True,
            stored=True,
            inspectable_summary=summary,
            skill_candidate=candidate,
            storage_reference=candidate["memory_id"],
        )

    def _learn_replay_candidate(
        self,
        text: str,
        reason: str,
        *,
        approve: bool,
    ) -> V4LearningIntegrationResult:
        if not approve:
            return _pending_approval(text, "replay_case_candidate", reason)
        replay = self.adapter.store_replay_case_candidate(
            text=text,
            reason="Approved replay case candidate for later regression coverage.",
        )
        return V4LearningIntegrationResult(
            status="learned",
            learning_type="replay_case_candidate",
            source_event=text,
            should_learn=True,
            reason=reason,
            approval_required=True,
            stored=True,
            inspectable_summary=f"Stored replay case candidate {replay['replay_case_id']}.",
            replay_case_candidate=replay,
            storage_reference=replay["memory_id"],
        )


def detect_learning_type(
    text: str,
    *,
    bridge_result: V4RuntimeBridgeResult | None = None,
    research_result: ResearchWorkflowResult | None = None,
    coding_result: CodingWorkflowResult | None = None,
) -> str:
    lowered = text.lower()
    if is_user_correction(text) or lowered.startswith("correction:"):
        return "user_correction"
    if any(marker in lowered for marker in REPEATED_PATTERN_MARKERS):
        return "skill_candidate"
    if any(marker in lowered for marker in FAILURE_MARKERS):
        return "failure_lesson"
    if any(marker in lowered for marker in SUCCESS_MARKERS):
        return "success_lesson"
    if coding_result is not None and coding_result.status == "verification_failed":
        return "failure_lesson"
    if coding_result is not None and coding_result.status == "applied":
        return "success_lesson"
    if bridge_result is not None and bridge_result.status == "failed":
        return "failure_lesson"
    if research_result is not None and research_result.status == "insufficient_evidence":
        return "failure_lesson"
    return "not_applicable"


def should_run_learning(text: str, **kwargs) -> bool:
    return detect_learning_type(text, **kwargs) != "not_applicable"


def format_learning_summary(result: V4LearningIntegrationResult) -> str:
    if result.status == "not_needed":
        return "learning_integration: not_needed"

    lines = [
        f"Learning status: {result.status}",
        f"Learning type: {result.learning_type}",
        f"Should learn: {'yes' if result.should_learn else 'no'}",
        f"Reason: {result.reason}",
        f"Approval required: {'yes' if result.approval_required else 'no'}",
        f"Stored: {'yes' if result.stored else 'no'}",
    ]
    if result.storage_reference:
        lines.append(f"Storage reference: {result.storage_reference}")
    if result.skipped_reason:
        lines.append(f"Skipped reason: {result.skipped_reason}")
    lines.append(f"Summary: {result.inspectable_summary}")
    lines.append(f"Future effect: {_future_effect(result)}")
    return "\n".join(lines)


def learning_exit_code(result: V4LearningIntegrationResult | None) -> int:
    if result is None:
        return 0
    if result.status in {"failed", "rejected"}:
        return 1
    return 0


def _future_effect(result: V4LearningIntegrationResult) -> str:
    if result.status == "pending_approval":
        return "Candidate recorded for review; rerun with --learn-approve to store when appropriate."
    if result.status == "learned" and result.learning_type == "user_correction":
        if result.semantic_lesson_id:
            return (
                "Semantic lesson stored; may influence future intake after repository "
                "evidence check."
            )
        return "May influence future planning candidates after repository evidence check."
    if result.status == "learned" and result.learning_type == "skill_candidate":
        return "Skill candidate stored for eval; not auto-promoted."
    if result.status == "skipped":
        return "No memory update applied."
    return "Inspect stored procedural memory through existing v3.5 memory tools."


def _repo_evidence_note(repo_root: str | Path | None, text: str) -> str | None:
    root = Path(repo_root or ".").resolve()
    status_path = root / "PROJECT_STATUS.md"
    if not status_path.is_file():
        return "PROJECT_STATUS.md unavailable; repository evidence check required."
    try:
        content = status_path.read_text(encoding="utf-8")
    except OSError:
        return "PROJECT_STATUS.md unreadable; repository evidence check required."

    claimed_phase = _extract_phase_claim(text)
    if not claimed_phase:
        return None

    documented = _extract_documented_next_checkpoint(content)
    if documented and claimed_phase != documented:
        return (
            f"Correction claims Phase {claimed_phase}, but PROJECT_STATUS documents "
            f"next checkpoint Phase {documented}; do not overwrite repository evidence."
        )
    return "Correction aligns with or does not conflict with documented PROJECT_STATUS evidence."


def _extract_phase_claim(text: str) -> str | None:
    match = re.search(r"phase\s*(\d+)", text.lower())
    if match:
        return match.group(1)
    return None


def _extract_documented_next_checkpoint(content: str) -> str | None:
    for line in content.splitlines():
        if "Next checkpoint" in line and "Phase" in line:
            match = re.search(r"Phase\s*(\d+)", line)
            if match:
                return match.group(1)

    in_last_verified = False
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("## Last Verified Checkpoint"):
            in_last_verified = True
            continue
        if in_last_verified:
            if stripped.startswith("## ") and "Last Verified Checkpoint" not in stripped:
                break
            match = re.search(r"Phase\s*(\d+)", line)
            if match:
                return match.group(1)
    return None


def _not_needed(text: str) -> V4LearningIntegrationResult:
    return V4LearningIntegrationResult(
        status="not_needed",
        learning_type="not_applicable",
        source_event=text,
        should_learn=False,
        reason="Learning integration not required for this input.",
        approval_required=False,
        stored=False,
        inspectable_summary="No learning action taken.",
    )


def _skipped(text: str, learning_type: str, reason: str) -> V4LearningIntegrationResult:
    return V4LearningIntegrationResult(
        status="skipped",
        learning_type=learning_type,
        source_event=text,
        should_learn=False,
        reason=reason,
        approval_required=False,
        stored=False,
        skipped_reason=reason,
        inspectable_summary=reason,
    )


def _rejected(text: str, learning_type: str, reason: str) -> V4LearningIntegrationResult:
    return V4LearningIntegrationResult(
        status="rejected",
        learning_type=learning_type,
        source_event=text,
        should_learn=False,
        reason=reason,
        approval_required=False,
        stored=False,
        skipped_reason=reason,
        inspectable_summary=reason,
    )


def _failed(text: str, learning_type: str, reason: str) -> V4LearningIntegrationResult:
    return V4LearningIntegrationResult(
        status="failed",
        learning_type=learning_type,
        source_event=text,
        should_learn=True,
        reason=reason,
        approval_required=False,
        stored=False,
        skipped_reason=reason,
        inspectable_summary=f"Learning failed safely: {reason}",
    )


def _pending_approval(
    text: str,
    learning_type: str,
    reason: str,
    *,
    repo_note: str | None = None,
    skill_candidate: dict | None = None,
) -> V4LearningIntegrationResult:
    summary = reason
    if repo_note:
        summary = f"{reason} {repo_note}"
    return V4LearningIntegrationResult(
        status="pending_approval",
        learning_type=learning_type,
        source_event=text,
        should_learn=True,
        reason=reason,
        approval_required=True,
        stored=False,
        memory_update_candidate={"kind": "procedural", "pending": True},
        skill_candidate=skill_candidate,
        inspectable_summary=summary,
    )
