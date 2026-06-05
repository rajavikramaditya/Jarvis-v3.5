import unittest

from core.contracts.runtime import VerificationResult
from core.services.verification import VerificationService


class VerificationServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = VerificationService()

    def test_all_pass_creates_passed_result(self):
        result = self.service.create_result(
            "task",
            "task-1",
            [
                {"name": "unit", "status": "pass", "required": True},
                {"name": "lint", "status": "passed", "required": True},
            ],
        )

        self.assertIsInstance(result, VerificationResult)
        self.assertEqual(result.subject_kind, "task")
        self.assertEqual(result.subject_id, "task-1")
        self.assertEqual(result.overall_status, "passed")

    def test_required_fail_creates_failed_result(self):
        result = self.service.create_result(
            "action",
            "action-1",
            [
                {"name": "unit", "status": "pass", "required": True},
                {"name": "safety", "status": "fail", "required": True},
            ],
        )

        self.assertEqual(result.overall_status, "failed")

    def test_optional_fail_does_not_force_failure(self):
        result = self.service.create_result(
            "task",
            "task-1",
            [
                {"name": "unit", "status": "pass", "required": True},
                {"name": "optional", "status": "fail", "required": False},
            ],
        )

        self.assertEqual(result.overall_status, "skipped")

    def test_empty_checks_are_inconclusive(self):
        result = self.service.create_result("run", "run-1", [])

        self.assertEqual(result.overall_status, "skipped")

    def test_skipped_only_checks_are_inconclusive(self):
        result = self.service.create_result(
            "plan",
            "plan-1",
            [
                {"name": "manual", "status": "skipped", "required": True},
                {"name": "review", "status": "inconclusive", "required": True},
            ],
        )

        self.assertEqual(result.overall_status, "skipped")

    def test_summarize_returns_structured_counts(self):
        result = self.service.create_result(
            "task",
            "task-1",
            [
                {"name": "unit", "status": "passed", "required": True},
                {"name": "optional", "status": "failed", "required": False},
                {"name": "manual", "status": "skipped"},
                {"name": "review", "status": "pending"},
            ],
        )

        summary = self.service.summarize(result)

        self.assertEqual(summary["overall_status"], "skipped")
        self.assertEqual(summary["check_count"], 4)
        self.assertEqual(summary["passed"], 1)
        self.assertEqual(summary["failed"], 1)
        self.assertEqual(summary["skipped"], 1)
        self.assertEqual(summary["inconclusive"], 1)
        self.assertEqual(summary["required_failed"], 0)
        self.assertEqual(summary["evidence_count"], 0)
        self.assertEqual(summary["artifact_count"], 0)
        self.assertEqual(summary["source_count"], 0)

    def test_evidence_references_are_preserved(self):
        result = self.service.create_result(
            "task",
            "task-1",
            [{"name": "unit", "status": "passed"}],
            evidence={
                "evidence_ids": ["evidence-1"],
                "artifact_ids": ["artifact-1"],
                "source_ids": ["source-1"],
            },
        )

        self.assertEqual(result.evidence_ids, ["evidence-1"])
        self.assertEqual(result.artifact_ids, ["artifact-1"])
        self.assertEqual(result.source_ids, ["source-1"])

    def test_empty_evidence_is_safe(self):
        result = self.service.create_result(
            "task",
            "task-1",
            [{"name": "unit", "status": "passed"}],
        )

        self.assertEqual(result.evidence_ids, [])
        self.assertEqual(result.artifact_ids, [])
        self.assertEqual(result.source_ids, [])

    def test_summarize_includes_evidence_counts(self):
        result = self.service.create_result(
            "task",
            "task-1",
            [{"name": "unit", "status": "passed"}],
            evidence={
                "evidence_ids": ["evidence-1", "evidence-2"],
                "artifact_ids": ["artifact-1"],
                "source_ids": ["source-1", "source-2", "source-3"],
            },
        )

        summary = self.service.summarize(result)

        self.assertEqual(summary["evidence_count"], 2)
        self.assertEqual(summary["artifact_count"], 1)
        self.assertEqual(summary["source_count"], 3)

    def test_verification_result_evidence_round_trip_works(self):
        result = self.service.create_result(
            "task",
            "task-1",
            [{"name": "unit", "status": "passed"}],
            evidence={
                "evidence_ids": ["evidence-1"],
                "artifact_ids": ["artifact-1"],
                "source_ids": ["source-1"],
            },
        )

        restored = VerificationResult.from_dict(result.to_dict())

        self.assertEqual(restored.evidence_ids, ["evidence-1"])
        self.assertEqual(restored.artifact_ids, ["artifact-1"])
        self.assertEqual(restored.source_ids, ["source-1"])

    def test_checks_are_caller_supplied_and_copied(self):
        checks = [{"name": "unit", "status": "passed", "required": True}]

        result = self.service.create_result("task", "task-1", checks)
        checks[0]["status"] = "failed"

        self.assertEqual(result.checks[0]["status"], "passed")

    def test_invalid_checks_rejected(self):
        with self.assertRaises(ValueError):
            self.service.create_result("task", "task-1", "checks")

        with self.assertRaises(ValueError):
            self.service.create_result("task", "task-1", ["not-a-dict"])


if __name__ == "__main__":
    unittest.main()
