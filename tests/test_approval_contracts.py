import unittest

from core.contracts.approvals import (
    ApprovalDecision,
    ApprovalRequest,
    RiskLevel,
)


class ApprovalContractsTests(unittest.TestCase):
    def test_contract_creation_works(self):
        request = ApprovalRequest(
            action_id="action-1",
            requested_by="runtime",
            risk_level=RiskLevel.LOCAL_WRITE,
            reason="Write a generated artifact.",
        )
        decision = ApprovalDecision(
            approval_id=request.approval_id,
            decision="pending",
            rationale="Awaiting user review.",
            decided_by="system",
        )

        self.assertTrue(request.approval_id)
        self.assertEqual(request.risk_level, "local_write")
        self.assertEqual(decision.approval_id, request.approval_id)

    def test_invalid_risk_level_rejected(self):
        with self.assertRaises(ValueError):
            ApprovalRequest(
                action_id="action-1",
                requested_by="runtime",
                risk_level="medium",
                reason="Unknown risk tier.",
            )

    def test_invalid_decision_rejected(self):
        with self.assertRaises(ValueError):
            ApprovalDecision(
                approval_id="approval-1",
                decision="maybe",
                rationale="Ambiguous.",
                decided_by="user",
            )

    def test_serialization_round_trip_works(self):
        request = ApprovalRequest(
            approval_id="approval-123",
            action_id="action-123",
            requested_by="executor",
            risk_level="destructive",
            reason="Delete files.",
        )
        restored_request = ApprovalRequest.from_dict(request.to_dict())

        decision = ApprovalDecision(
            approval_id="approval-123",
            decision="rejected",
            rationale="Too risky.",
            decided_by="user",
        )
        restored_decision = ApprovalDecision.from_dict(decision.to_dict())

        self.assertEqual(restored_request.approval_id, "approval-123")
        self.assertEqual(restored_request.risk_level, "destructive")
        self.assertEqual(restored_decision.decision, "rejected")
        self.assertEqual(restored_decision.decided_by, "user")

    def test_approval_lifecycle_states_validate_correctly(self):
        for decision in ["pending", "approved", "rejected", "expired"]:
            with self.subTest(decision=decision):
                packet = ApprovalDecision(
                    approval_id="approval-1",
                    decision=decision,
                    rationale=f"{decision} rationale",
                    decided_by="system",
                )

                self.assertEqual(packet.decision, decision)

    def test_all_risk_levels_validate_correctly(self):
        for risk_level in [
            "read",
            "local_write",
            "external_write",
            "destructive",
        ]:
            with self.subTest(risk_level=risk_level):
                request = ApprovalRequest(
                    action_id="action-1",
                    requested_by="runtime",
                    risk_level=risk_level,
                    reason="Risk classification test.",
                )

                self.assertEqual(request.risk_level, risk_level)


if __name__ == "__main__":
    unittest.main()
