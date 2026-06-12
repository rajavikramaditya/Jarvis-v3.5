import ast
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from core.services.v4.coding_edit_applier import PHASE12_FIX_MARKER
from core.services.v4.coding_repo_inspector import CodingRepoInspector
from core.services.v4.coding_test_runner import FakeCodingTestRunner
from core.services.v4.coding_workflow import (
    CodingWorkflowService,
    coding_exit_code,
    format_coding_summary,
    is_coding_goal,
    requests_broad_rewrite,
    should_run_coding,
)
from core.services.v4.runtime_bridge import V4RuntimeBridgeService
from core.services.v4.text_cli import v4_cli_main


class V4CodingWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.bridge = V4RuntimeBridgeService(outcome_runner=None)
        self.service = CodingWorkflowService(repo_root=_repo_root())

    def test_coding_goal_invokes_workflow(self):
        result = self._run("Code me issue dhundo aur fix proposal do.")
        self.assertEqual(result.status, "inspect_only")

    def test_project_rules_status_in_inspection_plan(self):
        result = self._run("Code me issue dhundo aur fix proposal do.")
        inspected = result.files_rules_status_inspected
        self.assertIn("PROJECT_STATUS.md", inspected)
        self.assertIn("AGENTS.md", inspected)
        self.assertIn("docs/master/JARVIS_MASTER_ROADMAP.md", inspected)
        self.assertIn("docs/master/JARVIS_MASTER_BLUEPRINT.md", inspected)
        self.assertIn("PROJECT_STATUS.md", result.repo_evidence_summary)

    def test_inspect_only_plan_does_not_write_files(self):
        result = self._run("Code me issue dhundo aur fix proposal do.")
        self.assertFalse(result.approved_change_applied)
        self.assertEqual(result.files_changed, [])

    def test_safe_modification_proposal_requires_approval(self):
        result = self._run("Fix this small bug, but ask before changing files.")
        self.assertEqual(result.status, "approval_required")
        self.assertTrue(result.approval_required)
        self.assertFalse(result.approved_change_applied)

    def test_unauthorized_write_blocked(self):
        result = self._run("Fix small issue in target.py")
        self.assertEqual(result.status, "approval_required")
        self.assertFalse(result.approved_change_applied)
        self.assertIn("approve", result.approval_reason.lower())

    def test_approved_edit_path_applies_minimal_fix(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample.py"
            target.write_text(f"{PHASE12_FIX_MARKER}\n", encoding="utf-8")
            service = CodingWorkflowService(
                repo_root=tmp,
                test_runner=FakeCodingTestRunner(passed=True),
            )
            result = service.run(
                f"Fix small issue in sample.py",
                bridge_result=self._bridge("Fix small issue in sample.py"),
                approve=True,
                base_dir=tmp,
            )
            self.assertEqual(result.status, "applied")
            self.assertTrue(result.approved_change_applied)
            self.assertEqual(len(result.files_changed), 1)
            self.assertIn("passed", result.verification_status)

    def test_failed_test_handling_reports_honestly(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample.py"
            target.write_text(f"{PHASE12_FIX_MARKER}\n", encoding="utf-8")
            service = CodingWorkflowService(
                repo_root=tmp,
                test_runner=FakeCodingTestRunner(passed=False, summary="assertion error"),
            )
            result = service.run(
                "Fix small issue in sample.py",
                bridge_result=self._bridge("Fix small issue in sample.py"),
                approve=True,
                base_dir=tmp,
            )
            self.assertEqual(result.status, "verification_failed")
            self.assertEqual(result.verification_status, "failed")
            self.assertTrue(result.failure_reason)
            self.assertIn("PROJECT_STATUS", " ".join(result.remaining_risks))

    def test_status_update_only_after_verification_message(self):
        result = self._run("Code me issue dhundo aur fix proposal do.")
        joined = " ".join(result.proposed_change_plan).lower()
        self.assertIn("project_status", joined)
        self.assertIn("verified", joined)

    def test_broad_rewrite_blocked(self):
        result = self._run("Rewrite architecture for the whole codebase.")
        self.assertEqual(result.status, "blocked")

    def test_no_fake_tests_passing_in_inspect_mode(self):
        result = self._run("Code me issue dhundo aur fix proposal do.")
        self.assertNotEqual(result.verification_status, "passed")
        self.assertEqual(result.tests_run, [])

    def test_files_inspected_reported(self):
        result = self._run("Code me issue dhundo aur fix proposal do.")
        self.assertGreaterEqual(len(result.files_rules_status_inspected), 3)

    def test_files_changed_reported_when_applied(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "bug.py"
            target.write_text(f"{PHASE12_FIX_MARKER}\n", encoding="utf-8")
            service = CodingWorkflowService(
                repo_root=tmp,
                test_runner=FakeCodingTestRunner(passed=True),
            )
            result = service.run(
                "Fix bug.py",
                approve=True,
                base_dir=tmp,
            )
            self.assertTrue(result.files_changed)

    def test_tests_to_run_included(self):
        result = self._run("Code me issue dhundo aur fix proposal do.")
        self.assertGreaterEqual(len(result.tests_to_run), 2)
        joined = " ".join(result.tests_to_run)
        self.assertIn("unittest", joined)
        self.assertIn("ci_replay_gate", joined)

    def test_verification_status_included(self):
        result = self._run("Code me issue dhundo aur fix proposal do.")
        self.assertEqual(result.verification_status, "pending")

    def test_remaining_risks_included(self):
        result = self._run("Code me issue dhundo aur fix proposal do.")
        self.assertTrue(result.remaining_risks)

    def test_hindi_coding_request(self):
        result = self._run("Code me issue dhundo aur fix proposal do.")
        self.assertEqual(result.status, "inspect_only")

    def test_hinglish_coding_request(self):
        result = self._run("Code issue dhundo aur safe fix proposal do.")
        self.assertIn(result.status, {"inspect_only", "approval_required"})

    def test_english_coding_request(self):
        result = self._run("Find code issue and propose a safe fix.")
        self.assertIn(result.status, {"inspect_only", "approval_required", "blocked"})

    def test_cli_shows_coding_summary(self):
        out = self._run_cli("Code me issue dhundo aur fix proposal do.")
        self.assertIn("Coding status: inspect_only", out)
        self.assertIn("Inspected rules/status:", out)
        self.assertIn("Approval required: yes", out)

    def test_cli_casual_not_needed(self):
        out = self._run_cli("Python list kya hoti hai?")
        self.assertIn("coding_workflow: not_needed", out)

    def test_v35_cli_compatibility(self):
        main = __import__("importlib").import_module("main")
        with patch("core.services.runtime_cli.cli_main", return_value=0) as cli_main:
            code = main.main(["run-goal", "read_file", "sample.txt", "--base-dir", "."])
        cli_main.assert_called_once()
        self.assertEqual(code, 0)

    def test_no_memory_writes(self):
        module_path = _repo_root() / "core" / "services" / "v4"
        for path in module_path.glob("coding*.py"):
            source = path.read_text(encoding="utf-8").lower()
            self.assertNotIn("store_memory", source)

    def test_no_external_side_effects(self):
        module_path = _repo_root() / "core" / "services" / "v4"
        forbidden = ("urllib.request", "requests.", "subprocess")
        for path in module_path.glob("coding*.py"):
            source = path.read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, source)

    def test_no_v35_runtime_bypass(self):
        module_path = _repo_root() / "core" / "services" / "v4"
        for path in module_path.glob("coding*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    imports.add(node.module.split(".")[-1].lower())
            self.assertNotIn("runtime_cli", imports)
            self.assertNotIn("runtime_lifecycle_orchestrator", imports)

    def test_repo_inspector_reads_rules(self):
        inspection = CodingRepoInspector(_repo_root()).inspect_rules_and_status()
        self.assertIn("PROJECT_STATUS.md", inspection["files_inspected"])
        self.assertIn("present", inspection["repo_evidence_summary"])

    def test_coding_exit_codes(self):
        inspect = self._run("Code me issue dhundo aur fix proposal do.")
        self.assertEqual(coding_exit_code(inspect), 0)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sample.py"
            target.write_text(f"{PHASE12_FIX_MARKER}\n", encoding="utf-8")
            service = CodingWorkflowService(
                repo_root=tmp,
                test_runner=FakeCodingTestRunner(passed=False),
            )
            failed = service.run("Fix small issue in sample.py", approve=True, base_dir=tmp)
            self.assertEqual(coding_exit_code(failed), 1)

    def test_should_run_coding_markers(self):
        self.assertTrue(should_run_coding("Code me issue dhundo"))
        self.assertFalse(should_run_coding("Python list kya hoti hai?", goal_type="casual_answer"))

    def test_format_summary_not_needed(self):
        result = self.service.run(
            "Python list kya hoti hai?",
            bridge_result=self._bridge("Python list kya hoti hai?"),
        )
        self.assertEqual(format_coding_summary(result), "coding_workflow: not_needed")

    def _run(self, goal: str):
        return self.service.run(goal, bridge_result=self._bridge(goal))

    def _bridge(self, goal: str):
        return self.bridge.bridge(goal, execute_runtime=False)

    def _run_cli(self, goal: str) -> str:
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main([goal])
        self.assertEqual(code, 0)
        return stdout.getvalue()


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


if __name__ == "__main__":
    unittest.main()
