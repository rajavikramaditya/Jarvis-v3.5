# =========================================================
# FILE: tests/test_artifact_recall_service.py
# JARVIS v3.5 - ARTIFACT RECALL SUPERSESSION TESTS (Phase 06)
# =========================================================

import tempfile
import unittest

from core.contracts.memory import MemoryItem
from core.services.artifact_recall_service import ArtifactRecallService
from core.services.memory import MemoryService


class ArtifactRecallServiceTests(unittest.TestCase):
    def test_recall_excludes_superseded_episodic_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory = MemoryService(f"{tmp}/memory.json")
            memory.save(
                self._episode(
                    memory_id="episodic-run-active",
                    run_id="run-active",
                    artifact_id="artifact-active",
                    content="read_file sample.txt",
                    status="active",
                ),
            )
            memory.save(
                self._episode(
                    memory_id="episodic-run-superseded",
                    run_id="run-superseded",
                    artifact_id="artifact-superseded",
                    content="read_file sample.txt",
                    status="superseded",
                ),
            )

            recall = ArtifactRecallService(memory).recall(
                {"goal": "read_file", "path": "sample.txt"},
            )

            self.assertEqual(recall["count"], 1)
            self.assertEqual(recall["matched_runs"], ["run-active"])
            self.assertEqual(recall["matched_artifacts"], ["artifact-active"])

    def test_recall_filters_unrelated_goal(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory = MemoryService(f"{tmp}/memory.json")
            memory.save(
                self._episode(
                    memory_id="episodic-run-a",
                    run_id="run-a",
                    artifact_id="artifact-a",
                    content="read_file sample.txt",
                    status="active",
                ),
            )

            recall = ArtifactRecallService(memory).recall(
                {"goal": "read_file", "path": "other.txt"},
            )

            self.assertEqual(recall["count"], 0)
            self.assertEqual(recall["recall_bundle"]["count"], 0)

    def test_recall_bundle_includes_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory = MemoryService(f"{tmp}/memory.json")
            memory.save(
                self._episode(
                    memory_id="episodic-run-a",
                    run_id="run-a",
                    artifact_id="artifact-a",
                    content="read_file sample.txt",
                    status="active",
                ),
            )

            recall = ArtifactRecallService(memory).recall(
                {"goal": "read_file", "path": "sample.txt"},
            )
            bundle = recall["recall_bundle"]

            self.assertEqual(bundle["count"], 1)
            item = bundle["items"][0]
            self.assertEqual(item["provenance"]["run_id"], "run-a")
            self.assertEqual(item["provenance"]["artifact_id"], "artifact-a")
            self.assertEqual(item["provenance"]["source"], "runtime_lifecycle_orchestrator")
            self.assertIn("episodic-run-a", bundle["provenance_summary"]["memory_ids"])
            self.assertNotIn("content_text", item)

    def test_recall_ranks_most_recent_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory = MemoryService(f"{tmp}/memory.json")
            older = self._episode(
                memory_id="episodic-run-old",
                run_id="run-old",
                artifact_id="artifact-old",
                content="read_file sample.txt",
                status="active",
            )
            older.created_at = "2020-01-01T00:00:00+00:00"
            newer = self._episode(
                memory_id="episodic-run-new",
                run_id="run-new",
                artifact_id="artifact-new",
                content="read_file sample.txt",
                status="active",
            )
            newer.created_at = "2025-01-01T00:00:00+00:00"
            memory.save(older)
            memory.save(newer)

            recall = ArtifactRecallService(memory).recall(
                {"goal": "read_file", "path": "sample.txt"},
            )

            self.assertEqual(recall["matched_runs"][0], "run-new")
            self.assertEqual(recall["recall_bundle"]["items"][0]["rank"], 1)
            self.assertEqual(
                recall["recall_bundle"]["items"][0]["provenance"]["run_id"],
                "run-new",
            )

    def _episode(
        self,
        *,
        memory_id,
        run_id,
        artifact_id,
        content,
        status,
    ) -> MemoryItem:
        return MemoryItem(
            memory_id=memory_id,
            memory_kind="episodic",
            scope="run",
            title=content,
            content_text=content,
            summary_text=f"success: {content}",
            confidence=1.0,
            run_id=run_id,
            artifact_id=artifact_id,
            verification_id=f"verification-{run_id}",
            source="runtime_lifecycle_orchestrator",
            status=status,
            episode_id=run_id,
            episode_title=content,
            episode_summary=f"success: {content}",
            episode_outcome="success",
        )


if __name__ == "__main__":
    unittest.main()
