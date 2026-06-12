# =========================================================
# FILE: core/services/v4/v35_learning_adapter.py
# JARVIS v4 - v3.5 LEARNING FOUNDATION ADAPTER (Phase 13)
# =========================================================
#
# CONTRACT:
# - Pass approved v4 learning outputs into existing MemoryService only
# - No redesign of v3.5 learning engine or runtime bypass
# =========================================================

import hashlib
import json
from datetime import datetime, timezone

from core.contracts.memory import MemoryItem
from core.services.memory import MemoryService

SOURCE_CORRECTION = "v4_user_correction"
SOURCE_FAILURE_LESSON = "v4_failure_lesson"
SOURCE_SUCCESS_LESSON = "v4_success_lesson"
SOURCE_REPLAY_CASE = "v4_replay_case_candidate"
SOURCE_SKILL_CANDIDATE = "v4_skill_candidate"
SOURCE_SEMANTIC_LESSON = "v4_semantic_lesson_candidate"


class V35LearningFoundationAdapter:
    SERVICE_NAME = "v4_v35_learning_adapter"

    def __init__(self, memory_service: MemoryService | None):
        self.memory_service = memory_service

    @property
    def available(self) -> bool:
        return self.memory_service is not None

    def store_correction(self, *, text: str, correction_type: str, lesson: str) -> dict:
        record_id = _record_id("correction", text)
        record = {
            "correction_id": record_id,
            "correction_type": correction_type,
            "text": text.strip(),
            "lesson": lesson,
            "source": SOURCE_CORRECTION,
        }
        memory_id = self._save_procedural(
            memory_id=record_id,
            title=f"v4_correction:{correction_type}",
            content_text=correction_type,
            summary_text=json.dumps(record, sort_keys=True),
            source=SOURCE_CORRECTION,
            status="active",
            episode_outcome="correction",
        )
        record["memory_id"] = memory_id
        return record

    def store_failure_lesson(self, *, text: str, lesson: str, prevention: str) -> dict:
        record_id = _record_id("failure", text)
        record = {
            "failure_lesson_id": record_id,
            "failure": text.strip(),
            "lesson": lesson,
            "prevention": prevention,
            "source": SOURCE_FAILURE_LESSON,
        }
        memory_id = self._save_procedural(
            memory_id=record_id,
            title="v4_failure_lesson",
            content_text=text.strip()[:120],
            summary_text=json.dumps(record, sort_keys=True),
            source=SOURCE_FAILURE_LESSON,
            status="active",
            episode_outcome="failure",
        )
        record["memory_id"] = memory_id
        return record

    def store_success_lesson(self, *, text: str, lesson: str, evidence_summary: str) -> dict:
        record_id = _record_id("success", text)
        record = {
            "success_lesson_id": record_id,
            "success_event": text.strip(),
            "lesson": lesson,
            "evidence_summary": evidence_summary,
            "source": SOURCE_SUCCESS_LESSON,
        }
        memory_id = self._save_procedural(
            memory_id=record_id,
            title="v4_success_lesson",
            content_text=text.strip()[:120],
            summary_text=json.dumps(record, sort_keys=True),
            source=SOURCE_SUCCESS_LESSON,
            status="archived",
            episode_outcome="success_candidate",
        )
        record["memory_id"] = memory_id
        return record

    def store_replay_case_candidate(self, *, text: str, reason: str) -> dict:
        record_id = _record_id("replay", text)
        record = {
            "replay_case_id": record_id,
            "trigger": text.strip(),
            "reason": reason,
            "source": SOURCE_REPLAY_CASE,
        }
        memory_id = self._save_procedural(
            memory_id=record_id,
            title="v4_replay_case_candidate",
            content_text=text.strip()[:120],
            summary_text=json.dumps(record, sort_keys=True),
            source=SOURCE_REPLAY_CASE,
            status="archived",
            episode_outcome="replay_candidate",
        )
        record["memory_id"] = memory_id
        return record

    def build_semantic_lesson_candidate(
        self,
        *,
        text: str,
        correction_type: str,
        correction_id: str,
        repo_note: str | None = None,
    ) -> dict:
        meaning = (
            f"Owner correction ({correction_type}): verify against repository evidence. "
            f"{text.strip()}"
        )
        if repo_note:
            meaning = f"{meaning} {repo_note}"
        return {
            "source_type": SOURCE_SEMANTIC_LESSON,
            "source_id": correction_id,
            "input_examples": [text.strip()],
            "meaning_summary": meaning,
            "intent_label": correction_type,
            "goal_type": "project_planning",
            "response_policy_hint": "render_from_evidence_not_fixed_answer",
            "risk_hint": "read",
            "confidence": 0.85,
            "provenance": {
                "adapter": self.SERVICE_NAME,
                "correction_id": correction_id,
                "repo_note": repo_note,
            },
        }

    def store_skill_candidate(self, *, pattern: str, skill_summary: str) -> dict:
        record_id = _record_id("skill", pattern)
        record = {
            "skill_id": record_id,
            "pattern": pattern.strip(),
            "skill_summary": skill_summary,
            "promotion_status": "candidate",
            "source": SOURCE_SKILL_CANDIDATE,
        }
        memory_id = self._save_procedural(
            memory_id=record_id,
            title="v4_skill_candidate",
            content_text=pattern.strip()[:120],
            summary_text=json.dumps(record, sort_keys=True),
            source=SOURCE_SKILL_CANDIDATE,
            status="archived",
            episode_outcome="candidate",
        )
        record["memory_id"] = memory_id
        return record

    def _save_procedural(
        self,
        *,
        memory_id: str,
        title: str,
        content_text: str,
        summary_text: str,
        source: str,
        status: str,
        episode_outcome: str,
    ) -> str:
        if not self.available:
            raise ValueError("learning_backend_unavailable")
        item = MemoryItem(
            memory_id=memory_id,
            memory_kind="procedural",
            scope="project",
            title=title,
            content_text=content_text,
            summary_text=summary_text,
            confidence=0.7,
            source=source,
            status=status,
            episode_outcome=episode_outcome,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self.memory_service.save(item)
        return item.memory_id


def _record_id(prefix: str, text: str) -> str:
    digest = hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:12]
    return f"v4-{prefix}-{digest}"
