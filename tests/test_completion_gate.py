import unittest

from core.contracts.runtime import VerificationResult
from core.services.completion_gate import CompletionGate


class CompletionGateTests(unittest.TestCase):
    def setUp(self):
        self.gate = CompletionGate()

    def test_passed_verification_allows_completion(self):
        result = self._verification_result("passed")

        decision = self.gate.can_complete(result)

        self.assertEqual(
            decision,
            {
                "allowed": True,
                "reason": "verification_passed",
                "verification_id": "verification-passed",
                "overall_status": "passed",
            },
        )

    def test_failed_verification_blocks_completion(self):
        result = self._verification_result("failed")

        decision = self.gate.can_complete(result)

        self.assertEqual(
            decision,
            {
                "allowed": False,
                "reason": "verification_failed",
                "verification_id": "verification-failed",
                "overall_status": "failed",
            },
        )

    def test_inconclusive_verification_blocks_completion(self):
        for status in ["skipped", "pending", "warning"]:
            with self.subTest(status=status):
                result = self._verification_result(status)

                decision = self.gate.can_complete(result)

                self.assertEqual(decision["allowed"], False)
                self.assertEqual(decision["reason"], "verification_inconclusive")
                self.assertEqual(decision["verification_id"], f"verification-{status}")
                self.assertEqual(decision["overall_status"], status)

    def test_structured_result_shape_is_stable(self):
        result = self._verification_result("passed")

        decision = self.gate.can_complete(result)

        self.assertEqual(
            set(decision),
            {
                "allowed",
                "reason",
                "verification_id",
                "overall_status",
            },
        )

    def test_rejects_non_verification_result(self):
        with self.assertRaises(ValueError):
            self.gate.can_complete({"overall_status": "passed"})

    def _verification_result(self, status):
        return VerificationResult(
            verification_id=f"verification-{status}",
            subject_kind="task",
            subject_id="task-1",
            overall_status=status,
            checks=[],
        )


if __name__ == "__main__":
    unittest.main()
