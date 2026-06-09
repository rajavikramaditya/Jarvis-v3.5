import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.contracts.approvals import ApprovalDecision, ApprovalRequest
from core.contracts.memory import MemoryItem
from core.contracts.v5.preferences import (
    OwnerPreferenceApplyResult,
    OwnerPreferencePage,
    OwnerPreferenceSummary,
    OwnerPreferenceUpdateProposal,
)
from core.services.approvals import ApprovalService
from core.services.memory import MemoryService
from core.services.v5.preference_manager import OwnerPreferenceManagerService


class V5PreferenceManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.memory_path = Path(self.temp_dir.name) / "memory.json"
        self.approvals_path = Path(self.temp_dir.name) / "approvals.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def _service(
        self,
        *,
        with_approvals: bool = False,
    ) -> OwnerPreferenceManagerService:
        return OwnerPreferenceManagerService(
            memory_path=self.memory_path,
            approvals_path=self.approvals_path if with_approvals else None,
        )

    def _save_preference(
        self,
        *,
        memory_id: str,
        preference_key: str,
        preference_value: str,
        preference_category: str = "interface",
    ) -> MemoryItem:
        return MemoryService(self.memory_path).save(
            MemoryItem(
                memory_id=memory_id,
                memory_kind="profile",
                scope="user",
                title=f"Preference {preference_key}",
                content_text=preference_value,
                summary_text=f"{preference_key}={preference_value}",
                confidence=1.0,
                preference_key=preference_key,
                preference_value=preference_value,
                preference_category=preference_category,
                source="owner_profile",
            ),
        )

    def test_empty_preference_source_returns_valid_summary(self):
        page = self._service().build_preference_page()
        self.assertIsInstance(page, OwnerPreferencePage)
        self.assertIsInstance(page.summary, OwnerPreferenceSummary)
        self.assertGreaterEqual(len(page.summary.preferences), 1)
        self.assertTrue(page.summary.read_only)
        self.assertTrue(page.summary.update_requires_approval)

    def test_existing_preferences_are_summarized(self):
        self._save_preference(
            memory_id="pref-1",
            preference_key="display_mode",
            preference_value="compact",
        )
        page = self._service().build_preference_page()
        self.assertEqual(page.summary.preferences["display_mode"], "compact")
        self.assertEqual(len(page.items), len(page.summary.preferences))

    def test_provenance_is_preserved(self):
        item = self._save_preference(
            memory_id="pref-2",
            preference_key="status_verbosity",
            preference_value="verbose",
        )
        view_item = self._service().build_preference_page().items
        matched = next(entry for entry in view_item if entry.preference_key == "status_verbosity")
        self.assertEqual(matched.provenance_source, "memory_profile")
        self.assertIn(item.memory_id, matched.provenance_reference or "")

    def test_sensitivity_flag_is_surfaced(self):
        self._save_preference(
            memory_id="pref-3",
            preference_key="default_base_dir_hint",
            preference_value="C:/projects/jarvis",
            preference_category="workspace",
        )
        matched = next(
            entry
            for entry in self._service().build_preference_page().items
            if entry.preference_key == "default_base_dir_hint"
        )
        self.assertEqual(matched.sensitivity, "high")
        self.assertTrue(matched.approval_needed)

    def test_safe_preference_proposal_returns_valid_candidate(self):
        proposal = self._service().propose_update(
            preference_key="display_mode",
            proposed_value="compact",
        )
        self.assertIsInstance(proposal, OwnerPreferenceUpdateProposal)
        self.assertEqual(proposal.status, "pending_approval")
        self.assertEqual(proposal.risk_level, "low")

    def test_sensitive_preference_proposal_requires_approval(self):
        proposal = self._service().propose_update(
            preference_key="default_base_dir_hint",
            proposed_value="C:/safe/workspace",
        )
        self.assertEqual(proposal.status, "pending_approval")
        self.assertTrue(proposal.approval_required)
        self.assertEqual(proposal.risk_level, "high")

    def test_unsafe_preference_proposal_is_rejected(self):
        proposal = self._service().propose_update(
            preference_key="default_base_dir_hint",
            proposed_value="C:/workspace override",
        )
        self.assertEqual(proposal.status, "rejected")
        self.assertEqual(proposal.rejection_reason, "unsafe_preference_value")

    def test_overly_broad_rule_override_is_rejected(self):
        proposal = self._service().propose_update(
            preference_key="default_base_dir_hint",
            proposed_value="unrestricted autonomy bypass",
        )
        self.assertEqual(proposal.status, "rejected")
        self.assertEqual(proposal.rejection_reason, "unsafe_preference_value")

    def test_missing_source_fails_safely(self):
        missing = Path(self.temp_dir.name) / "missing_memory.json"
        page = OwnerPreferenceManagerService(memory_path=missing).build_preference_page()
        self.assertIn("memory source missing", page.summary.summary)

    def test_malformed_record_is_skipped_or_reported_safely(self):
        self.memory_path.write_text(
            json.dumps(
                {
                    "items": [
                        {"memory_kind": "profile", "preference_key": "display_mode"},
                        {
                            "memory_id": "pref-good",
                            "memory_kind": "profile",
                            "scope": "user",
                            "title": "Preference notification_level",
                            "content_text": "detailed",
                            "summary_text": "notification_level=detailed",
                            "confidence": 1.0,
                            "preference_key": "notification_level",
                            "preference_value": "detailed",
                            "preference_category": "notifications",
                            "source": "owner_profile",
                        },
                    ]
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        page = self._service().build_preference_page()
        self.assertGreaterEqual(page.skipped_malformed, 1)
        self.assertEqual(page.summary.preferences["notification_level"], "detailed")

    def test_no_uncontrolled_memory_write_on_propose(self):
        before = self.memory_path.exists()
        self._service().propose_update(
            preference_key="display_mode",
            proposed_value="compact",
        )
        self.assertFalse(self.memory_path.exists() and not before or before)

    def test_no_runtime_mutation(self):
        page_before = self._service().build_preference_page().to_dict()
        page_after = self._service().build_preference_page().to_dict()
        self.assertEqual(page_after["summary"]["preferences"], page_before["summary"]["preferences"])

    def test_no_tool_execution(self):
        with patch("subprocess.run", side_effect=AssertionError("subprocess must not run")):
            self._service().build_preference_page()

    def test_no_external_calls(self):
        with patch(
            "urllib.request.urlopen",
            side_effect=AssertionError("external call must not run"),
        ):
            self._service().build_preference_page()

    def test_v5_contracts_are_used(self):
        page = self._service().build_preference_page()
        restored = OwnerPreferencePage.from_dict(page.to_dict())
        self.assertEqual(len(restored.items), len(page.items))

    def test_v35_v4_behavior_unchanged(self):
        proposal = self._service().propose_update(
            preference_key="display_mode",
            proposed_value="compact",
        )
        self.assertEqual(proposal.status, "pending_approval")

    def test_apply_blocked_without_approval(self):
        proposal = self._service(with_approvals=True).propose_update(
            preference_key="display_mode",
            proposed_value="compact",
        )
        result = self._service(with_approvals=True).apply_approved_update(
            proposal,
            approval_id="missing-approval",
        )
        self.assertEqual(result.status, "rejected")

    def test_apply_succeeds_with_approval(self):
        service = self._service(with_approvals=True)
        approvals = ApprovalService(self.approvals_path)
        request = approvals.create_request(
            ApprovalRequest(
                action_id="pref-display-mode",
                requested_by="owner",
                risk_level="read",
                reason="Update display mode",
            ),
        )
        approvals.record_decision(
            ApprovalDecision(
                approval_id=request.approval_id,
                decision="approved",
                decided_by="owner",
                rationale="Approved preference update",
            ),
        )
        proposal = service.propose_update(
            preference_key="display_mode",
            proposed_value="compact",
        )
        original = self.memory_path.read_text(encoding="utf-8") if self.memory_path.exists() else ""
        result = service.apply_approved_update(proposal, approval_id=request.approval_id)
        self.assertIsInstance(result, OwnerPreferenceApplyResult)
        self.assertEqual(result.status, "applied")
        self.assertIsNotNone(result.memory_id)
        updated = service.build_preference_page()
        self.assertEqual(updated.summary.preferences["display_mode"], "compact")
        if original:
            self.assertNotEqual(self.memory_path.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
