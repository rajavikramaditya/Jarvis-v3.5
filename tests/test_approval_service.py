import tempfile
import unittest
from pathlib import Path

from core.contracts.approvals import ApprovalDecision, ApprovalRequest, RiskLevel
from core.contracts.runtime import ActionRecord
from core.services.approvals import ApprovalService


class ApprovalServiceTests(unittest.TestCase):
    def test_create_get_request_works(self):
        with self._service() as service:
            request = self._request("action-1")

            created = service.create_request(request)
            restored = service.get_request(request.approval_id)

            self.assertEqual(created.to_dict(), request.to_dict())
            self.assertEqual(restored.to_dict(), request.to_dict())

    def test_record_get_decision_works(self):
        with self._service() as service:
            request = service.create_request(self._request("action-1"))
            decision = self._decision(request.approval_id, "approved")

            recorded = service.record_decision(decision)
            restored = service.get_decision(request.approval_id)

            self.assertEqual(recorded.to_dict(), decision.to_dict())
            self.assertEqual(restored.to_dict(), decision.to_dict())

    def test_list_pending_includes_undecided_requests(self):
        with self._service() as service:
            request = service.create_request(self._request("action-1"))

            pending = service.list_pending()

            self.assertEqual([item.to_dict() for item in pending], [request.to_dict()])

    def test_final_decisions_are_not_pending(self):
        for decision_value in ["approved", "rejected", "expired"]:
            with self.subTest(decision=decision_value):
                with self._service() as service:
                    request = service.create_request(self._request("action-1"))
                    service.record_decision(
                        self._decision(request.approval_id, decision_value),
                    )

                    self.assertEqual(service.list_pending(), [])

    def test_pending_decision_remains_pending(self):
        with self._service() as service:
            request = service.create_request(self._request("action-1"))
            service.record_decision(self._decision(request.approval_id, "pending"))

            pending = service.list_pending()

            self.assertEqual([item.to_dict() for item in pending], [request.to_dict()])

    def test_request_survives_new_service_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "approvals.json"
            first_service = ApprovalService(path)
            request = first_service.create_request(self._request("action-1"))

            second_service = ApprovalService(path)

            self.assertEqual(
                second_service.get_request(request.approval_id).to_dict(),
                request.to_dict(),
            )

    def test_decision_survives_new_service_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "approvals.json"
            first_service = ApprovalService(path)
            request = first_service.create_request(self._request("action-1"))
            decision = first_service.record_decision(
                self._decision(request.approval_id, "approved"),
            )

            second_service = ApprovalService(path)

            self.assertEqual(
                second_service.get_decision(request.approval_id).to_dict(),
                decision.to_dict(),
            )

    def test_latest_decision_controls_pending_state(self):
        with self._service() as service:
            request = service.create_request(self._request("action-1"))
            service.record_decision(self._decision(request.approval_id, "pending"))
            service.record_decision(self._decision(request.approval_id, "approved"))

            self.assertEqual(service.list_pending(), [])
            self.assertEqual(
                service.get_decision(request.approval_id).decision,
                "approved",
            )

    def test_record_decision_does_not_change_action_status(self):
        with self._service() as service:
            action = ActionRecord(
                task_id="task-1",
                kind="inspect",
                status="proposed",
                risk_level="read",
            )
            request = service.create_request(self._request(action.action_id))

            service.record_decision(self._decision(request.approval_id, "approved"))

            self.assertEqual(action.status, "proposed")

    def test_constructing_service_creates_no_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "approvals.json"

            ApprovalService(path)

            self.assertFalse(path.exists())

    def _service(self):
        return _ApprovalServiceWorkspace()

    def _request(self, action_id):
        return ApprovalRequest(
            action_id=action_id,
            requested_by="tester",
            risk_level=RiskLevel.READ,
            reason="Read-only test approval",
        )

    def _decision(self, approval_id, decision):
        return ApprovalDecision(
            approval_id=approval_id,
            decision=decision,
            rationale="Test decision",
            decided_by="tester",
        )


class _ApprovalServiceWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        path = Path(self.temp_dir.name) / "approvals.json"
        return ApprovalService(path)

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
