# =========================================================
# FILE: core/services/v4/feedback_learner.py
# JARVIS v4 - FEEDBACK LEARNER (Learning Brain L12)
# =========================================================
#
# CONTRACT:
# - Convert owner corrections and verified failures into feedback records,
#   semantic lessons, regression candidates, and training candidates
# - Does not auto-modify source code or create test files
# - Does not treat feedback as truth without owner confirmation
# - No provider/network; does not bypass L11 policy gate
# =========================================================

from __future__ import annotations

import json
from pathlib import Path

from core.contracts.v4.learning import (
    FEEDBACK_SCHEMA_VERSION,
    FEEDBACK_STATUSES,
    FEEDBACK_TYPES,
    REGRESSION_CANDIDATE_SCHEMA_VERSION,
    REGRESSION_CANDIDATE_STATUSES,
    TRAINING_CANDIDATE_SCHEMA_VERSION,
    TRAINING_CANDIDATE_STATUSES,
    FeedbackLearnerResult,
    FeedbackRecord,
    RegressionCandidate,
    TrainingCandidate,
    _new_id,
    _now,
)
from core.services.v4.semantic_lesson_store import SemanticLessonStore

SERVICE_NAME = "v4_feedback_learner"

UNSAFE_FEEDBACK_TYPES = frozenset({"unsafe_tool_suggestion"})

HIGH_RISK_FEEDBACK_TYPES = frozenset(
    {
        "unsafe_tool_suggestion",
        "unsupported_factual_answer",
        "wrong_status_claim",
        "wrong_capability_claim",
    }
)

CARRY_FORWARD_PRIORITY_FOOTER_INPUT = (
    "Agar PROJECT_STATUS aur purana doc disagree kare to kisko priority milegi?"
)


class FeedbackLearner:
    SERVICE_NAME = SERVICE_NAME

    def __init__(
        self,
        *,
        jsonl_path: str | Path | None = None,
        lesson_store: SemanticLessonStore | None = None,
    ):
        self.jsonl_path = Path(jsonl_path) if jsonl_path is not None else None
        self.lesson_store = lesson_store or SemanticLessonStore()
        self._feedback: dict[str, FeedbackRecord] = {}
        self._regression: dict[str, RegressionCandidate] = {}
        self._training: dict[str, TrainingCandidate] = {}
        if self.jsonl_path is not None and self.jsonl_path.is_file():
            self._load_jsonl(self.jsonl_path)

    def ingest(
        self,
        *,
        feedback_type: str,
        original_input: str,
        previous_interpretation_summary: str,
        previous_output_summary: str,
        corrected_interpretation: str | None = None,
        corrected_output_summary: str | None = None,
        owner_confirmed: bool = False,
        source_event_id: str | None = None,
        linked_lesson_id: str | None = None,
        supersedes_lesson_id: str | None = None,
        risk_hint: str = "read",
        provenance: dict | None = None,
    ) -> FeedbackLearnerResult:
        if feedback_type not in FEEDBACK_TYPES:
            raise ValueError("invalid_feedback_type")
        if not isinstance(original_input, str) or not original_input.strip():
            raise ValueError("original_input_must_be_non_empty")

        feedback_id = _new_id()
        timestamp = _now()
        status = _initial_feedback_status(
            feedback_type=feedback_type,
            owner_confirmed=owner_confirmed,
        )
        if feedback_type in HIGH_RISK_FEEDBACK_TYPES and not owner_confirmed:
            status = "pending"

        feedback = FeedbackRecord(
            schema_version=FEEDBACK_SCHEMA_VERSION,
            record_version=1,
            feedback_id=feedback_id,
            created_at=timestamp,
            updated_at=timestamp,
            feedback_type=feedback_type,
            original_input=original_input.strip(),
            previous_interpretation_summary=previous_interpretation_summary.strip(),
            previous_output_summary=previous_output_summary.strip(),
            corrected_interpretation=corrected_interpretation,
            corrected_output_summary=corrected_output_summary,
            owner_confirmed=owner_confirmed,
            source_event_id=source_event_id,
            linked_lesson_id=linked_lesson_id,
            supersedes_lesson_id=supersedes_lesson_id,
            status=status,
            risk_hint=risk_hint,
            provenance={
                "source": SERVICE_NAME,
                **(provenance or {}),
            },
        )

        regression = self._create_regression_candidate(feedback)
        training = self._create_training_candidate(feedback)
        feedback = FeedbackRecord.from_dict(
            {
                **feedback.to_dict(),
                "regression_candidate_id": regression.candidate_id,
                "training_candidate_id": training.candidate_id,
            }
        )

        semantic_lesson_dict = None
        superseded_id = None
        if status == "accepted" and owner_confirmed:
            lesson, superseded_id = self._maybe_create_lesson(feedback, supersedes_lesson_id)
            if lesson is not None:
                semantic_lesson_dict = lesson.to_dict()
                feedback = FeedbackRecord.from_dict(
                    {
                        **feedback.to_dict(),
                        "linked_lesson_id": lesson.lesson_id,
                        "updated_at": _now(),
                    }
                )
        elif status == "rejected":
            if linked_lesson_id:
                self.lesson_store.reject_lesson(
                    linked_lesson_id,
                    reason=f"feedback_rejected:{feedback_id}",
                )

        self._feedback[feedback.feedback_id] = feedback
        self._regression[regression.candidate_id] = regression
        self._training[training.candidate_id] = training
        self._persist_record("feedback", feedback.to_dict())
        self._persist_record("regression_candidate", regression.to_dict())
        self._persist_record("training_candidate", training.to_dict())

        return FeedbackLearnerResult(
            feedback=feedback,
            semantic_lesson=semantic_lesson_dict,
            superseded_lesson_id=superseded_id,
            regression_candidate=regression,
            training_candidate=training,
            auto_test_file_created=False,
        )

    def ingest_owner_correction(
        self,
        *,
        original_input: str,
        previous_interpretation_summary: str,
        previous_output_summary: str,
        corrected_interpretation: str | None = None,
        corrected_output_summary: str | None = None,
        owner_confirmed: bool = False,
        source_event_id: str | None = None,
        supersedes_lesson_id: str | None = None,
        repo_note: str | None = None,
    ) -> FeedbackLearnerResult:
        return self.ingest(
            feedback_type="owner_correction",
            original_input=original_input,
            previous_interpretation_summary=previous_interpretation_summary,
            previous_output_summary=previous_output_summary,
            corrected_interpretation=corrected_interpretation,
            corrected_output_summary=corrected_output_summary,
            owner_confirmed=owner_confirmed,
            source_event_id=source_event_id,
            supersedes_lesson_id=supersedes_lesson_id,
            risk_hint="read",
            provenance={"repo_note": repo_note, "route": "owner_correction"},
        )

    def ingest_verified_failure(
        self,
        *,
        original_input: str,
        previous_interpretation_summary: str,
        previous_output_summary: str,
        failure_type: str,
        corrected_output_summary: str | None = None,
        owner_confirmed: bool = False,
        source_event_id: str | None = None,
    ) -> FeedbackLearnerResult:
        feedback_type = failure_type if failure_type in FEEDBACK_TYPES else "bad_plan"
        return self.ingest(
            feedback_type=feedback_type,
            original_input=original_input,
            previous_interpretation_summary=previous_interpretation_summary,
            previous_output_summary=previous_output_summary,
            corrected_output_summary=corrected_output_summary,
            owner_confirmed=owner_confirmed,
            source_event_id=source_event_id,
            risk_hint="medium",
            provenance={"route": "verified_failure"},
        )

    def ingest_provider_output_rejected(
        self,
        *,
        original_input: str,
        previous_interpretation_summary: str,
        previous_output_summary: str,
        rejection_reason: str,
        owner_confirmed: bool = False,
    ) -> FeedbackLearnerResult:
        return self.ingest(
            feedback_type="provider_output_rejected",
            original_input=original_input,
            previous_interpretation_summary=previous_interpretation_summary,
            previous_output_summary=previous_output_summary,
            corrected_output_summary=rejection_reason,
            owner_confirmed=owner_confirmed,
            risk_hint="read",
            provenance={"route": "provider_output_rejected"},
        )

    @classmethod
    def carry_forward_priority_footer_weak_smoke(cls, **kwargs) -> FeedbackLearnerResult:
        learner = cls(**kwargs)
        return learner.ingest(
            feedback_type="missing_clarification",
            original_input=CARRY_FORWARD_PRIORITY_FOOTER_INPUT,
            previous_interpretation_summary=(
                "goal_type uncertain; footer reported intent_unclear / blocked tool routing"
            ),
            previous_output_summary=(
                "Status/evidence body was correct with PROJECT_STATUS ranking, "
                "but footer contradicted with clarification/block markers"
            ),
            corrected_interpretation="status_request with evidence priority answer",
            corrected_output_summary=(
                "Render local evidence/status answer without contradictory "
                "intent_unclear / blocked footer"
            ),
            owner_confirmed=True,
            provenance={
                "route": "carry_forward_weak_smoke",
                "audit_source": "pre-L11 owner-visible smoke",
                "deferred_fix": "semantic_intake.py/text_interface.py not in L12 scope",
            },
        )

    def get_feedback(self, feedback_id: str) -> FeedbackRecord | None:
        return self._feedback.get(feedback_id)

    def list_feedback(self) -> list[FeedbackRecord]:
        return list(self._feedback.values())

    def list_training_candidates(self) -> list[TrainingCandidate]:
        return list(self._training.values())

    def get_training_candidate(self, candidate_id: str) -> TrainingCandidate | None:
        return self._training.get(candidate_id)

    def exportable_training_candidates(self) -> list[TrainingCandidate]:
        """Return training candidates eligible for L13 dataset export review."""
        exportable: list[TrainingCandidate] = []
        for candidate in self._training.values():
            feedback = self._feedback.get(candidate.source_feedback_id)
            if feedback is None:
                continue
            if feedback.feedback_type in UNSAFE_FEEDBACK_TYPES:
                continue
            exportable.append(candidate)
        return exportable

    def _maybe_create_lesson(
        self,
        feedback: FeedbackRecord,
        explicit_supersedes: str | None,
    ):
        if feedback.feedback_type in UNSAFE_FEEDBACK_TYPES:
            return None, None

        supersedes_id = explicit_supersedes or feedback.supersedes_lesson_id
        if supersedes_id is None and feedback.feedback_type == "owner_correction":
            supersedes_id = self.lesson_store._detect_supersession_target(feedback.original_input)

        meaning = feedback.corrected_output_summary or feedback.corrected_interpretation
        if not meaning:
            meaning = (
                f"Feedback ({feedback.feedback_type}): verify against repository evidence; "
                f"do not treat as truth without owner confirmation."
            )

        lesson = self.lesson_store.create_from_feedback_record(
            feedback=feedback,
            meaning_summary=meaning.strip(),
            supersedes_lesson_id=supersedes_id,
        )
        return lesson, supersedes_id

    def _create_regression_candidate(self, feedback: FeedbackRecord) -> RegressionCandidate:
        candidate_id = _new_id()
        status = "accepted" if feedback.owner_confirmed else "pending"
        if feedback.feedback_type in UNSAFE_FEEDBACK_TYPES and not feedback.owner_confirmed:
            status = "pending"

        suggestion = None
        if feedback.feedback_type in {"wrong_intent", "missing_clarification"}:
            suggestion = "tests/test_v4_text_cli.py"

        return RegressionCandidate(
            schema_version=REGRESSION_CANDIDATE_SCHEMA_VERSION,
            record_version=1,
            candidate_id=candidate_id,
            source_feedback_id=feedback.feedback_id,
            input_text=feedback.original_input,
            expected_behavior_summary=(
                feedback.corrected_output_summary
                or feedback.corrected_interpretation
                or "Correct behavior must be verified against repository evidence."
            ),
            failure_type=feedback.feedback_type,
            should_become_test=True,
            test_file_suggestion=suggestion,
            owner_confirmed=feedback.owner_confirmed,
            status=status,
            provenance={
                "source": SERVICE_NAME,
                "auto_test_file_created": False,
            },
        )

    def _create_training_candidate(self, feedback: FeedbackRecord) -> TrainingCandidate:
        candidate_id = _new_id()
        status = "accepted" if feedback.owner_confirmed else "pending"
        quality = "owner_confirmed" if feedback.owner_confirmed else "pending_review"

        return TrainingCandidate(
            schema_version=TRAINING_CANDIDATE_SCHEMA_VERSION,
            record_version=1,
            candidate_id=candidate_id,
            source_feedback_id=feedback.feedback_id,
            input_text=feedback.original_input,
            target_interpretation=(
                feedback.corrected_interpretation
                or feedback.previous_interpretation_summary
            ),
            target_response_policy=(
                feedback.corrected_output_summary
                or "render_from_evidence_not_fixed_answer"
            ),
            source_quality=quality,
            owner_confirmed=feedback.owner_confirmed,
            status=status,
            provenance={
                "source": SERVICE_NAME,
                "feedback_type": feedback.feedback_type,
                "not_exported": True,
            },
        )

    def _persist_record(self, record_type: str, payload: dict) -> None:
        if self.jsonl_path is None:
            return
        self.jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(
            {"record_type": record_type, **payload},
            ensure_ascii=True,
            sort_keys=True,
        )
        with self.jsonl_path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    def _load_jsonl(self, path: Path) -> None:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            payload = json.loads(line)
            record_type = payload.pop("record_type", None)
            if record_type == "feedback":
                record = FeedbackRecord.from_dict(payload)
                self._feedback[record.feedback_id] = record
            elif record_type == "regression_candidate":
                candidate = RegressionCandidate(
                    schema_version=payload["schema_version"],
                    record_version=int(payload["record_version"]),
                    candidate_id=payload["candidate_id"],
                    source_feedback_id=payload["source_feedback_id"],
                    input_text=payload["input_text"],
                    expected_behavior_summary=payload["expected_behavior_summary"],
                    failure_type=payload["failure_type"],
                    should_become_test=bool(payload["should_become_test"]),
                    test_file_suggestion=payload.get("test_file_suggestion"),
                    owner_confirmed=bool(payload["owner_confirmed"]),
                    status=payload["status"],
                    provenance=payload.get("provenance", {}),
                )
                self._regression[candidate.candidate_id] = candidate
            elif record_type == "training_candidate":
                candidate = TrainingCandidate(
                    schema_version=payload["schema_version"],
                    record_version=int(payload["record_version"]),
                    candidate_id=payload["candidate_id"],
                    source_feedback_id=payload["source_feedback_id"],
                    input_text=payload["input_text"],
                    target_interpretation=payload["target_interpretation"],
                    target_response_policy=payload["target_response_policy"],
                    source_quality=payload["source_quality"],
                    owner_confirmed=bool(payload["owner_confirmed"]),
                    status=payload["status"],
                    provenance=payload.get("provenance", {}),
                )
                self._training[candidate.candidate_id] = candidate


def build_feedback_explanation_payload(raw_goal: str) -> dict:
    """Build informational feedback learner preview from query + PROJECT_STATUS."""
    from core.services.v4.status_aggregator import (
        default_project_status_path,
        load_project_status_snapshot,
    )

    text = " ".join((raw_goal or "").strip().lower().split())
    snapshot = load_project_status_snapshot()
    status_path = snapshot.get("source_path") or str(default_project_status_path())
    next_checkpoint = snapshot.get("next_allowed_checkpoint", "unknown")
    current_id = snapshot.get("current_checkpoint_id", "unknown")

    if (
        "weak result" in text
        and "feedback candidate" in text
    ) or (
        "project_status" in text
        and "purana" in text
        and "feedback candidate" in text
    ):
        return FeedbackLearner.carry_forward_priority_footer_weak_smoke().to_dict()

    learner = FeedbackLearner()

    if "automatic code" in text or "test file" in text:
        result = learner.ingest(
            feedback_type="owner_correction",
            original_input=raw_goal.strip(),
            previous_interpretation_summary="informational query about feedback safety",
            previous_output_summary="N/A",
            corrected_output_summary=(
                "Feedback learner records regression candidates with should_become_test only; "
                "auto_test_file_created remains false; no source or test file mutation."
            ),
            owner_confirmed=False,
            provenance={
                "route": "feedback_explanation_query",
                "status_source": status_path,
                "next_allowed_checkpoint": next_checkpoint,
                "export_status": "not_started",
            },
        )
        return result.to_dict()

    if "wrong intent" in text or (
        "regression candidate" in text and "lesson" in text
    ):
        result = learner.ingest(
            feedback_type="wrong_intent",
            original_input=raw_goal.strip(),
            previous_interpretation_summary="wrong intent or routing",
            previous_output_summary="prior blocked or unclear routing",
            corrected_interpretation="status_request with feedback/regression/training candidates",
            corrected_output_summary=(
                "Owner-confirmed wrong-intent correction can create feedback record, "
                "semantic lesson, regression candidate, and training candidate."
            ),
            owner_confirmed=False,
            provenance={
                "route": "feedback_explanation_query",
                "status_source": status_path,
                "next_allowed_checkpoint": next_checkpoint,
            },
        )
        return result.to_dict()

    result = learner.ingest(
        feedback_type="owner_correction",
        original_input=raw_goal.strip(),
        previous_interpretation_summary="prior assistant output",
        previous_output_summary="incorrect or incomplete answer",
        corrected_output_summary=(
            f"Feedback learner can record owner correction as pending/accepted feedback, "
            f"optional semantic lesson when owner-confirmed, regression candidate, and "
            f"training candidate. Current checkpoint from PROJECT_STATUS: {current_id}. "
            f"Next allowed checkpoint: {next_checkpoint}. Dataset export not started."
        ),
        owner_confirmed=False,
        provenance={
            "route": "feedback_explanation_query",
            "status_source": status_path,
            "next_allowed_checkpoint": next_checkpoint,
            "export_status": "not_started",
        },
    )
    return result.to_dict()


def _initial_feedback_status(*, feedback_type: str, owner_confirmed: bool) -> str:
    if feedback_type == "provider_output_rejected":
        return "rejected" if not owner_confirmed else "accepted"
    if feedback_type in UNSAFE_FEEDBACK_TYPES:
        return "pending" if not owner_confirmed else "accepted"
    if owner_confirmed:
        return "accepted"
    return "pending"
