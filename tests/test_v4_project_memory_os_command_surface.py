import importlib
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from core.services.v4.project_memory_os_command_surface import (
    MemoryOSStatusState,
    ProjectMemoryOSCandidateReviewCommandOutput,
    ProjectMemoryOSCommandOutput,
    build_project_memory_os_status_snapshot,
    check_s2f_module_availability,
    handle_project_memory_os_candidate_details_command,
    handle_project_memory_os_candidates_command,
    handle_project_memory_os_demo_command,
    handle_project_memory_os_answer_command,
    handle_project_memory_os_retrieve_preview_command,
    handle_project_memory_os_owner_report_command,
    handle_project_memory_os_review_command,
    handle_project_memory_os_status_command,
    owner_visible_project_memory_os_status,
    parse_project_os_kv_args,
    render_project_memory_os_candidate_details_text,
    render_project_memory_os_candidates_text,
    render_project_memory_os_demo_text,
    render_project_memory_os_retrieval_preview_text,
    render_project_memory_os_review_text,
    render_project_memory_os_status_text,
    required_s2f_module_checks,
    stable_memory_os_status_id,
)
from core.services.v4.temporal_awareness import FixedTemporalClock
from core.services.v4.text_cli import v4_cli_main

_REPO_ROOT = Path(__file__).resolve().parents[1]
_REVIEW_TEXT = (
    "Owner review proof memory candidate\n"
    "Explicit owner review is required before truth\n"
)
_PREVIEW_TEXT = "Owner likes Hindi replies"
_PREVIEW_QUERY = "Hindi replies"
_ANSWER_TEXT = "Owner likes Hindi replies"
_ANSWER_QUERY = "What reply language does owner like?"
_FIXED_CLOCK = FixedTemporalClock("2026-06-15T00:00:00Z")
_SAMPLE_STATUS = """\
| **Stage 2F wiring** | **COMPLETE AND ACCEPTED** — S2F-M1..M10 |
| **Owner Memory OS demo acceptance** | **ACCEPTED_WITH_NOTES** — 2026-06-15 |
| **Active stage** | **Stage 2G** — Human-Visible Memory OS Runtime Integration |
| **Next allowed action** | Execute **S2G-M1** — Memory OS Status Command Surface |
| **Next allowed checkpoint** | **S2G-M1** — Memory OS Status Command Surface |
| **Owner release acceptance** | **Pending** — product release not authorized |
| **v5.0.0 tag** | **BLOCKED** — not created, not pushed |

| Full `unittest discover` | **3733 OK, 1 skipped** |
| Learning Brain eval | **19/19 PASS** |
"""


class ProjectMemoryOSCommandSurfaceTests(unittest.TestCase):
    def test_stable_memory_os_status_id_deterministic(self):
        self.assertEqual(
            stable_memory_os_status_id("a", "b"),
            stable_memory_os_status_id("a", "b"),
        )

    def test_required_s2f_module_checks_includes_s2f_m1_through_m10(self):
        checks = required_s2f_module_checks()
        checkpoints = [item["checkpoint"] for item in checks]
        self.assertEqual(len(checkpoints), 10)
        self.assertEqual(checkpoints[0], "S2F-M1")
        self.assertEqual(checkpoints[-1], "S2F-M10")

    def test_check_s2f_module_availability_sees_modules_and_tests(self):
        checks = check_s2f_module_availability(root_path=_REPO_ROOT)
        self.assertEqual(len(checks), 10)
        self.assertTrue(all(check.module_exists for check in checks))
        self.assertTrue(all(check.test_exists for check in checks))

    def test_memory_os_module_check_as_dict_serializes(self):
        checks = check_s2f_module_availability(root_path=_REPO_ROOT)
        payload = checks[0].as_dict()
        self.assertIn("checkpoint", payload)
        self.assertIn("importable", payload)

    def test_project_memory_os_status_snapshot_as_dict_serializes(self):
        with tempfile.TemporaryDirectory() as tmp:
            status_path = Path(tmp) / "PROJECT_STATUS.md"
            status_path.write_text(_SAMPLE_STATUS, encoding="utf-8")
            snapshot = build_project_memory_os_status_snapshot(
                project_status_path=status_path,
                root_path=_REPO_ROOT,
            )
            payload = snapshot.as_dict()
            self.assertEqual(
                payload["owner_acceptance"], MemoryOSStatusState.ACCEPTED_WITH_NOTES
            )
            self.assertEqual(len(payload["module_checks"]), 10)

    def test_all_modules_available_true_when_all_checks_pass(self):
        snapshot = build_project_memory_os_status_snapshot(
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        self.assertTrue(snapshot.all_modules_available())

    def test_build_snapshot_reads_accepted_with_notes(self):
        with tempfile.TemporaryDirectory() as tmp:
            status_path = Path(tmp) / "PROJECT_STATUS.md"
            status_path.write_text(_SAMPLE_STATUS, encoding="utf-8")
            snapshot = build_project_memory_os_status_snapshot(
                project_status_path=status_path,
                root_path=_REPO_ROOT,
            )
            self.assertEqual(
                snapshot.owner_acceptance,
                MemoryOSStatusState.ACCEPTED_WITH_NOTES,
            )

    def test_build_snapshot_reads_stage_2f_complete_and_accepted(self):
        snapshot = build_project_memory_os_status_snapshot(
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        self.assertIn("COMPLETE AND ACCEPTED", snapshot.stage_2f_status)

    def test_build_snapshot_reads_next_allowed_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            status_path = Path(tmp) / "PROJECT_STATUS.md"
            status_path.write_text(_SAMPLE_STATUS, encoding="utf-8")
            snapshot = build_project_memory_os_status_snapshot(
                project_status_path=status_path,
                root_path=_REPO_ROOT,
            )
            self.assertIn("S2G-M1", snapshot.next_allowed_checkpoint)

    def test_build_snapshot_reads_release_tag_blocked(self):
        snapshot = build_project_memory_os_status_snapshot(
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        self.assertIn("BLOCKED", snapshot.release_tag_status.upper())

    def test_build_snapshot_includes_full_discover_green_evidence(self):
        snapshot = build_project_memory_os_status_snapshot(
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        status = snapshot.full_discover_status
        self.assertNotEqual(status.lower(), "unknown")
        self.assertRegex(status, r"\d+\s+OK")
        self.assertIn("skipped", status.lower())

    def test_owner_visible_project_memory_os_status_compact_counts(self):
        snapshot = build_project_memory_os_status_snapshot(
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        summary = owner_visible_project_memory_os_status(snapshot)
        self.assertEqual(summary["module_count"], 10)
        self.assertEqual(summary["available_module_count"], 10)

    def test_render_text_includes_jarvis_project_memory_os(self):
        snapshot = build_project_memory_os_status_snapshot(
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        text = render_project_memory_os_status_text(snapshot)
        self.assertIn("JARVIS Project Memory OS", text)

    def test_render_text_includes_accepted_with_notes(self):
        snapshot = build_project_memory_os_status_snapshot(
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        text = render_project_memory_os_status_text(snapshot)
        self.assertIn("ACCEPTED_WITH_NOTES", text)

    def test_render_text_includes_release_tag_blocked(self):
        snapshot = build_project_memory_os_status_snapshot(
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        text = render_project_memory_os_status_text(snapshot)
        self.assertIn("BLOCKED", text)

    def test_handle_status_command_ok_for_empty_args(self):
        result = handle_project_memory_os_status_command(
            args=None,
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        self.assertTrue(result.ok)
        self.assertIn("JARVIS Project Memory OS", result.text)

    def test_handle_status_command_rejects_unknown_args_with_help(self):
        result = handle_project_memory_os_status_command(args=["--unexpected"])
        self.assertFalse(result.ok)
        self.assertIn("Unknown arguments", result.text)
        self.assertIn("memory project-os status", result.text)

    def test_command_output_as_dict_serializes(self):
        result = handle_project_memory_os_status_command(
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        payload = result.as_dict()
        self.assertTrue(isinstance(payload, dict))
        self.assertIn("summary", payload)

    def test_no_persistence_file_created_by_status_surface(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = set(Path(tmp).rglob("*"))
            handle_project_memory_os_status_command(
                project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
                root_path=_REPO_ROOT,
            )
            after = set(Path(tmp).rglob("*"))
            self.assertEqual(before, after)

    def test_status_surface_does_not_run_demo_automatically(self):
        with mock.patch(
            "core.services.v4.memory_os_implementation_demo.run_memory_os_implementation_demo"
        ) as demo_run:
            handle_project_memory_os_status_command(
                project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
                root_path=_REPO_ROOT,
            )
            demo_run.assert_not_called()

    def test_status_surface_does_not_read_temp_jsonl_as_truth(self):
        with tempfile.TemporaryDirectory() as tmp:
            jsonl = Path(tmp) / "memory_os_confirmation.jsonl"
            jsonl.write_text('{"fake": "truth"}\n', encoding="utf-8")
            result = handle_project_memory_os_status_command(
                project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
                root_path=_REPO_ROOT,
            )
            self.assertNotIn("fake", result.text)

    def test_import_failure_becomes_warning_not_crash(self):
        original_import = importlib.import_module

        def _fail_import(name, package=None):
            if name == "core.services.v4.temporal_awareness":
                raise ImportError("simulated_import_failure")
            return original_import(name)

        with mock.patch("importlib.import_module", side_effect=_fail_import):
            checks = check_s2f_module_availability(root_path=_REPO_ROOT)
        temporal = next(item for item in checks if item.checkpoint == "S2F-M1")
        self.assertFalse(temporal.importable)
        self.assertTrue(
            any("import_failed" in warning for warning in temporal.warnings)
        )

    def test_snapshot_deterministic_with_same_project_status_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            status_path = Path(tmp) / "PROJECT_STATUS.md"
            status_path.write_text(_SAMPLE_STATUS, encoding="utf-8")
            first = build_project_memory_os_status_snapshot(
                project_status_path=status_path,
                root_path=_REPO_ROOT,
            )
            second = build_project_memory_os_status_snapshot(
                project_status_path=status_path,
                root_path=_REPO_ROOT,
            )
            self.assertEqual(first.status_id, second.status_id)

    def test_status_surface_is_read_only_for_project_status_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            status_path = Path(tmp) / "PROJECT_STATUS.md"
            status_path.write_text(_SAMPLE_STATUS, encoding="utf-8")
            before = status_path.read_text(encoding="utf-8")
            handle_project_memory_os_status_command(
                project_status_path=status_path,
                root_path=_REPO_ROOT,
            )
            after = status_path.read_text(encoding="utf-8")
            self.assertEqual(before, after)


class ProjectMemoryOSDemoCommandSurfaceTests(unittest.TestCase):
    _FIXED_CLOCK = FixedTemporalClock("2026-06-15T00:00:00Z")

    def _demo_summary(self) -> dict:
        result = handle_project_memory_os_demo_command(clock=self._FIXED_CLOCK)
        return result.summary

    def test_demo_output_as_dict_serializes(self):
        result = handle_project_memory_os_demo_command(clock=self._FIXED_CLOCK)
        payload = result.as_dict()
        self.assertIsInstance(payload, dict)
        self.assertIn("summary", payload)
        self.assertEqual(payload["command"], "memory project-os demo")

    def test_render_demo_text_includes_jarvis_project_memory_os_demo(self):
        summary = self._demo_summary()
        text = render_project_memory_os_demo_text(summary)
        self.assertIn("JARVIS Project Memory OS Demo", text)

    def test_render_demo_text_includes_verdict_pass(self):
        summary = self._demo_summary()
        text = render_project_memory_os_demo_text(summary, verdict=summary["verdict"])
        self.assertIn("Verdict: pass", text)

    def test_render_demo_text_includes_auto_persist_false(self):
        summary = self._demo_summary()
        text = render_project_memory_os_demo_text(summary)
        self.assertIn("auto_persist: False", text)

    def test_render_demo_text_includes_auto_confirm_false(self):
        summary = self._demo_summary()
        text = render_project_memory_os_demo_text(summary)
        self.assertIn("auto_confirm: False", text)

    def test_render_demo_text_includes_release_tag_created_false(self):
        summary = self._demo_summary()
        text = render_project_memory_os_demo_text(summary)
        self.assertIn("release_tag_created: False", text)

    def test_handle_demo_command_ok_for_empty_args(self):
        result = handle_project_memory_os_demo_command(args=None, clock=self._FIXED_CLOCK)
        self.assertTrue(result.ok)
        self.assertIn("JARVIS Project Memory OS Demo", result.text)

    def test_handle_demo_command_rejects_unknown_args(self):
        result = handle_project_memory_os_demo_command(args=["--unexpected"], clock=self._FIXED_CLOCK)
        self.assertFalse(result.ok)
        self.assertIn("Unknown arguments", result.text)
        self.assertIn("memory project-os demo", result.text)

    def test_handle_demo_command_returns_deterministic_summary_with_fixed_clock(self):
        first = handle_project_memory_os_demo_command(clock=self._FIXED_CLOCK)
        second = handle_project_memory_os_demo_command(clock=self._FIXED_CLOCK)
        self.assertEqual(first.summary["demo_id"], second.summary["demo_id"])
        self.assertEqual(first.summary["verdict"], second.summary["verdict"])
        self.assertEqual(first.summary["step_count"], second.summary["step_count"])

    def test_handle_demo_command_does_not_create_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = set(Path(tmp).rglob("*"))
            handle_project_memory_os_demo_command(clock=self._FIXED_CLOCK)
            after = set(Path(tmp).rglob("*"))
            self.assertEqual(before, after)

    def test_handle_demo_command_does_not_create_tag_or_release(self):
        result = handle_project_memory_os_demo_command(clock=self._FIXED_CLOCK)
        self.assertFalse(result.summary["release_tag_created"])
        self.assertFalse(result.metadata.get("release_tag_created", False))

    def test_status_command_behavior_unchanged_after_demo_surface(self):
        with mock.patch(
            "core.services.v4.memory_os_implementation_demo.run_memory_os_implementation_demo"
        ) as demo_run:
            status = handle_project_memory_os_status_command(
                project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
                root_path=_REPO_ROOT,
            )
            demo_run.assert_not_called()
        self.assertTrue(status.ok)
        self.assertIn("JARVIS Project Memory OS", status.text)
        self.assertIn("Demo harness is not run automatically", status.text)


class ProjectMemoryOSTextCliRouteTests(unittest.TestCase):
    def test_memory_project_os_status_cli_route(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(["memory", "project-os", "status"])
        self.assertEqual(code, 0)
        out = stdout.getvalue()
        self.assertIn("JARVIS Project Memory OS", out)
        self.assertIn("ACCEPTED_WITH_NOTES", out)
        self.assertIn("BLOCKED", out)

    def test_memory_project_os_demo_cli_route(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = v4_cli_main(["memory", "project-os", "demo"])
        self.assertEqual(code, 0)
        out = stdout.getvalue()
        self.assertIn("Project Memory OS Demo", out)
        self.assertIn("Verdict", out)
        self.assertIn("pass", out)
        self.assertIn("auto_persist", out)
        self.assertIn("False", out)
        self.assertIn("release_tag_created", out)


class ProjectMemoryOSCandidateReviewCommandSurfaceTests(unittest.TestCase):
    def test_candidate_review_output_as_dict_serializes(self):
        result = handle_project_memory_os_candidates_command(
            args=["--text", _REVIEW_TEXT],
            clock=_FIXED_CLOCK,
        )
        payload = result.as_dict()
        self.assertIsInstance(payload, dict)
        self.assertIn("summary", payload)

    def test_parse_args_reads_text(self):
        parsed, errors = parse_project_os_kv_args(["--text", "owner note"])
        self.assertEqual(errors, [])
        self.assertEqual(parsed["text"], "owner note")

    def test_parse_args_rejects_unknown_flag(self):
        parsed, errors = parse_project_os_kv_args(["--unexpected", "value"])
        self.assertEqual(parsed, {})
        self.assertTrue(errors)

    def test_candidates_command_requires_text(self):
        result = handle_project_memory_os_candidates_command(args=None, clock=_FIXED_CLOCK)
        self.assertFalse(result.ok)
        self.assertIn("Missing required flag: --text", result.text)

    def test_candidates_command_lists_candidate_cards(self):
        result = handle_project_memory_os_candidates_command(
            args=["--text", _REVIEW_TEXT],
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertGreater(result.summary["candidate_count"], 0)
        self.assertGreater(len(result.summary["candidates"]), 0)

    def test_candidates_command_does_not_confirm_candidate(self):
        result = handle_project_memory_os_candidates_command(
            args=["--text", _REVIEW_TEXT],
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.summary["truth_record_count"], 0)
        for card in result.summary["candidates"]:
            self.assertNotEqual(card.get("review_state"), "confirmed")

    def test_candidate_details_command_shows_citation_provenance(self):
        result = handle_project_memory_os_candidate_details_command(
            args=["--text", _REVIEW_TEXT, "--index", "0"],
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertGreater(result.summary["citation_count"], 0)
        self.assertIn("JARVIS Project Memory OS Candidate Details", result.text)

    def test_candidate_details_command_rejects_bad_index(self):
        result = handle_project_memory_os_candidate_details_command(
            args=["--text", _REVIEW_TEXT, "--index", "999"],
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.ok)
        self.assertIn("out of range", result.text)

    def test_review_command_requires_action(self):
        result = handle_project_memory_os_review_command(
            args=["--text", _REVIEW_TEXT],
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.ok)
        self.assertIn("Missing required flag: --action", result.text)

    def test_review_command_rejects_unknown_action(self):
        result = handle_project_memory_os_review_command(
            args=["--text", _REVIEW_TEXT, "--action", "accept-all"],
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.ok)
        self.assertIn("Unknown --action value", result.text)

    def test_review_confirm_first_uses_explicit_decision(self):
        result = handle_project_memory_os_review_command(
            args=[
                "--text",
                _REVIEW_TEXT,
                "--action",
                "confirm-first",
                "--owner-note",
                "owner confirms demo candidate",
            ],
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.summary["action"], "confirm")
        self.assertEqual(result.summary["cli_action"], "confirm-first")

    def test_review_confirm_first_creates_in_memory_confirmed_record(self):
        result = handle_project_memory_os_review_command(
            args=[
                "--text",
                _REVIEW_TEXT,
                "--action",
                "confirm-first",
                "--owner-note",
                "owner confirms demo candidate",
            ],
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertGreater(result.summary["store_truth_record_count"], 0)
        self.assertGreater(len(result.summary["confirmed_record_ids"]), 0)

    def test_review_reject_first_creates_no_truth_record(self):
        result = handle_project_memory_os_review_command(
            args=["--text", _REVIEW_TEXT, "--action", "reject-first"],
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.summary["store_truth_record_count"], 0)

    def test_review_defer_first_creates_no_truth_record(self):
        result = handle_project_memory_os_review_command(
            args=["--text", _REVIEW_TEXT, "--action", "defer-first"],
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.summary["store_truth_record_count"], 0)

    def test_review_details_only_creates_no_truth_record(self):
        result = handle_project_memory_os_review_command(
            args=["--text", _REVIEW_TEXT, "--action", "details-only"],
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.summary["store_truth_record_count"], 0)

    def test_review_command_has_no_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = set(Path(tmp).rglob("*"))
            handle_project_memory_os_review_command(
                args=[
                    "--text",
                    _REVIEW_TEXT,
                    "--action",
                    "confirm-first",
                    "--owner-note",
                    "owner confirms demo candidate",
                ],
                clock=_FIXED_CLOCK,
            )
            after = set(Path(tmp).rglob("*"))
            self.assertEqual(before, after)

    def test_status_command_unchanged_after_candidate_review_surface(self):
        status = handle_project_memory_os_status_command(
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        self.assertTrue(status.ok)
        self.assertIn("JARVIS Project Memory OS", status.text)
        self.assertIn("Demo harness is not run automatically", status.text)

    def test_demo_command_unchanged_after_candidate_review_surface(self):
        result = handle_project_memory_os_demo_command(clock=_FIXED_CLOCK)
        self.assertTrue(result.ok)
        self.assertIn("JARVIS Project Memory OS Demo", result.text)

    def test_no_route_calls_memory_teach(self):
        with mock.patch(
            "core.services.v4.text_cli.execute_memory_teach_command"
        ) as teach_run:
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = v4_cli_main(
                    ["memory", "project-os", "candidates", "--text", _REVIEW_TEXT]
                )
            teach_run.assert_not_called()
        self.assertEqual(code, 0)
        self.assertIn("Project Memory OS Candidates", stdout.getvalue())


class ProjectMemoryOSRetrievalPreviewCommandSurfaceTests(unittest.TestCase):
    def _preview_args(self, **overrides):
        args = [
            "--text",
            _PREVIEW_TEXT,
            "--query",
            _PREVIEW_QUERY,
            "--owner-note",
            "owner confirms",
        ]
        for key, value in overrides.items():
            flag = f"--{key.replace('_', '-')}"
            if value is None:
                args = [item for index, item in enumerate(args) if args[index - 1] != flag]
            else:
                for index, item in enumerate(args):
                    if item == flag:
                        args[index + 1] = value
                        break
                else:
                    args.extend([flag, value])
        return args

    def test_retrieval_preview_output_as_dict_serializes(self):
        result = handle_project_memory_os_retrieve_preview_command(
            args=self._preview_args(),
            clock=_FIXED_CLOCK,
        )
        payload = result.as_dict()
        self.assertIsInstance(payload, dict)
        self.assertIn("summary", payload)

    def test_retrieve_preview_requires_text(self):
        result = handle_project_memory_os_retrieve_preview_command(
            args=["--query", _PREVIEW_QUERY],
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.ok)
        self.assertIn("Missing required flag: --text", result.text)

    def test_retrieve_preview_requires_query(self):
        result = handle_project_memory_os_retrieve_preview_command(
            args=["--text", _PREVIEW_TEXT],
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.ok)
        self.assertIn("Missing required flag: --query", result.text)

    def test_retrieve_preview_rejects_unknown_args_through_parser(self):
        result = handle_project_memory_os_retrieve_preview_command(
            args=["--text", _PREVIEW_TEXT, "--query", _PREVIEW_QUERY, "--unexpected", "x"],
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.ok)
        self.assertIn("Invalid arguments", result.text)

    def test_retrieve_preview_confirms_first_candidate_in_memory_only(self):
        result = handle_project_memory_os_retrieve_preview_command(
            args=self._preview_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertGreaterEqual(result.summary["confirmed_record_count"], 1)
        self.assertFalse(result.summary["persistence"])

    def test_retrieve_preview_selected_count_at_least_one_for_matching_query(self):
        result = handle_project_memory_os_retrieve_preview_command(
            args=self._preview_args(query="owner likes hindi"),
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertGreaterEqual(result.summary["selected_count"], 1)

    def test_retrieve_preview_includes_evidence_provenance(self):
        result = handle_project_memory_os_retrieve_preview_command(
            args=self._preview_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertGreater(result.summary["evidence_ref_count"], 0)

    def test_retrieve_preview_does_not_generate_final_answer(self):
        result = handle_project_memory_os_retrieve_preview_command(
            args=self._preview_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.summary["answer_generation"])
        self.assertNotIn("final_answer", result.summary)

    def test_retrieve_preview_does_not_persist_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = set(Path(tmp).rglob("*"))
            handle_project_memory_os_retrieve_preview_command(
                args=self._preview_args(),
                clock=_FIXED_CLOCK,
            )
            after = set(Path(tmp).rglob("*"))
            self.assertEqual(before, after)

    def test_retrieve_preview_does_not_create_tag_or_release(self):
        result = handle_project_memory_os_retrieve_preview_command(
            args=self._preview_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.metadata.get("release_tag_created", False))

    def test_retrieve_preview_does_not_call_provider_tool_internet(self):
        with mock.patch(
            "core.services.v4.project_memory_os_command_surface.run_ingestion_dry_run_from_text",
            wraps=__import__(
                "core.services.v4.knowledge_ingestion_dry_run",
                fromlist=["run_ingestion_dry_run_from_text"],
            ).run_ingestion_dry_run_from_text,
        ) as dry_run:
            result = handle_project_memory_os_retrieve_preview_command(
                args=self._preview_args(),
                clock=_FIXED_CLOCK,
            )
            dry_run.assert_called_once()
        self.assertFalse(result.summary["provider_tool_internet"])
        self.assertFalse(result.metadata.get("provider_tool_internet", True))

    def test_retrieve_preview_text_includes_title(self):
        result = handle_project_memory_os_retrieve_preview_command(
            args=self._preview_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertIn("JARVIS Project Memory OS Retrieval Preview", result.text)

    def test_retrieve_preview_text_includes_answer_generation_false(self):
        result = handle_project_memory_os_retrieve_preview_command(
            args=self._preview_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertIn("answer_generation: False", result.text)

    def test_status_command_unchanged_after_retrieval_preview_surface(self):
        status = handle_project_memory_os_status_command(
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        self.assertTrue(status.ok)
        self.assertIn("JARVIS Project Memory OS", status.text)

    def test_demo_command_unchanged_after_retrieval_preview_surface(self):
        result = handle_project_memory_os_demo_command(clock=_FIXED_CLOCK)
        self.assertTrue(result.ok)
        self.assertIn("JARVIS Project Memory OS Demo", result.text)

    def test_candidate_review_command_unchanged_after_retrieval_preview_surface(self):
        result = handle_project_memory_os_candidates_command(
            args=["--text", _REVIEW_TEXT],
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.summary["truth_record_count"], 0)


class ProjectMemoryOSAnswerCommandSurfaceTests(unittest.TestCase):
    def _answer_args(self, **overrides):
        args = [
            "--text",
            overrides.get("text", _ANSWER_TEXT),
            "--query",
            overrides.get("query", _ANSWER_QUERY),
            "--owner-note",
            overrides.get("owner_note", "owner confirms"),
        ]
        return args

    def test_answer_output_as_dict_serializes(self):
        result = handle_project_memory_os_answer_command(
            args=self._answer_args(),
            clock=_FIXED_CLOCK,
        )
        payload = result.as_dict()
        self.assertIsInstance(payload, dict)
        self.assertIn("summary", payload)
        self.assertIn("answer", payload)

    def test_answer_command_requires_text(self):
        result = handle_project_memory_os_answer_command(
            args=["--query", _ANSWER_QUERY],
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.ok)
        self.assertIn("Missing required flag: --text", result.text)

    def test_answer_command_requires_query(self):
        result = handle_project_memory_os_answer_command(
            args=["--text", _ANSWER_TEXT],
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.ok)
        self.assertIn("Missing required flag: --query", result.text)

    def test_answer_command_rejects_unknown_args(self):
        result = handle_project_memory_os_answer_command(
            args=[
                "--text",
                _ANSWER_TEXT,
                "--query",
                _ANSWER_QUERY,
                "--unexpected",
                "x",
            ],
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.ok)
        self.assertIn("Invalid arguments", result.text)

    def test_answer_command_selects_confirmed_matching_memory(self):
        result = handle_project_memory_os_answer_command(
            args=self._answer_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertGreaterEqual(result.summary["selected_count"], 1)
        self.assertGreaterEqual(result.summary["confirmed_record_count"], 1)

    def test_answer_command_returns_restricted_answer_text(self):
        result = handle_project_memory_os_answer_command(
            args=self._answer_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertTrue(result.answer)
        self.assertIn("Confirmed memory record", result.answer)
        self.assertIn("JARVIS Project Memory OS Answer", result.text)

    def test_answer_includes_evidence_provenance(self):
        result = handle_project_memory_os_answer_command(
            args=self._answer_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertGreater(len(result.summary["evidence_refs"]), 0)
        self.assertIn("Evidence/provenance refs", result.text)

    def test_answer_source_is_confirmed_memory_only(self):
        result = handle_project_memory_os_answer_command(
            args=self._answer_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertEqual(result.summary["answer_source"], "confirmed_memory_only")
        self.assertIn("answer_source: confirmed_memory_only", result.text)

    def test_answer_provider_tool_internet_false(self):
        result = handle_project_memory_os_answer_command(
            args=self._answer_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.summary["provider_tool_internet"])
        self.assertIn("provider_tool_internet: False", result.text)

    def test_answer_persistence_false(self):
        result = handle_project_memory_os_answer_command(
            args=self._answer_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.summary["persistence"])
        self.assertIn("persistence: False", result.text)

    def test_answer_no_match_query_returns_not_ok(self):
        result = handle_project_memory_os_answer_command(
            args=self._answer_args(query="unrelated quantum plasma topic xyz"),
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.summary.get("selected_count"), 0)
        self.assertEqual(result.answer, "")

    def test_answer_command_has_no_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = set(Path(tmp).rglob("*"))
            handle_project_memory_os_answer_command(
                args=self._answer_args(),
                clock=_FIXED_CLOCK,
            )
            after = set(Path(tmp).rglob("*"))
            self.assertEqual(before, after)

    def test_status_command_unchanged_after_answer_surface(self):
        status = handle_project_memory_os_status_command(
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        self.assertTrue(status.ok)
        self.assertIn("JARVIS Project Memory OS", status.text)

    def test_demo_command_unchanged_after_answer_surface(self):
        result = handle_project_memory_os_demo_command(clock=_FIXED_CLOCK)
        self.assertTrue(result.ok)
        self.assertIn("JARVIS Project Memory OS Demo", result.text)

    def test_candidate_command_unchanged_after_answer_surface(self):
        result = handle_project_memory_os_candidates_command(
            args=["--text", _REVIEW_TEXT],
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.summary["truth_record_count"], 0)

    def test_retrieve_preview_command_unchanged_after_answer_surface(self):
        result = handle_project_memory_os_retrieve_preview_command(
            args=[
                "--text",
                _PREVIEW_TEXT,
                "--query",
                _PREVIEW_QUERY,
                "--owner-note",
                "owner confirms",
            ],
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertFalse(result.summary["answer_generation"])
        self.assertIn("answer_generation: False", result.text)


class ProjectMemoryOSOwnerReportCommandSurfaceTests(unittest.TestCase):
    _REPORT_TEXT = "Owner likes Hindi replies"
    _REPORT_QUERY = "Hindi replies"

    def _report_args(self, **overrides):
        return [
            "--text",
            overrides.get("text", self._REPORT_TEXT),
            "--query",
            overrides.get("query", self._REPORT_QUERY),
            "--owner-note",
            overrides.get("owner_note", "owner confirms"),
        ]

    def test_owner_report_output_as_dict_serializes(self):
        result = handle_project_memory_os_owner_report_command(
            args=self._report_args(),
            clock=_FIXED_CLOCK,
        )
        payload = result.as_dict()
        self.assertIsInstance(payload, dict)
        self.assertIn("summary", payload)

    def test_owner_report_requires_text(self):
        result = handle_project_memory_os_owner_report_command(
            args=["--query", self._REPORT_QUERY],
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.ok)
        self.assertIn("Missing required flag: --text", result.text)

    def test_owner_report_rejects_unknown_args(self):
        result = handle_project_memory_os_owner_report_command(
            args=self._report_args() + ["--unexpected", "x"],
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.ok)
        self.assertIn("Invalid arguments", result.text)

    def test_owner_report_confirms_first_candidate_in_memory_only(self):
        result = handle_project_memory_os_owner_report_command(
            args=self._report_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertGreaterEqual(result.summary["confirmed_record_count"], 1)
        self.assertTrue(result.summary["confirmed_memory_only"])

    def test_owner_report_includes_health_status_and_findings(self):
        result = handle_project_memory_os_owner_report_command(
            args=self._report_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertIn("health_status", result.summary)
        self.assertIn("finding_count", result.summary)
        self.assertIn("health_status:", result.text)

    def test_owner_report_includes_conflict_dedupe_preview_fields(self):
        result = handle_project_memory_os_owner_report_command(
            args=self._report_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertIn("conflict_count", result.summary)
        self.assertIn("dedupe_group_count", result.summary)
        self.assertIn("conflict_preview_count", result.text)

    def test_owner_report_includes_safety_status(self):
        result = handle_project_memory_os_owner_report_command(
            args=self._report_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertIn("safety_status", result.summary)
        self.assertIn("safety_status:", result.text)

    def test_owner_report_includes_persistence_false(self):
        result = handle_project_memory_os_owner_report_command(
            args=self._report_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.summary["persistence"])
        self.assertIn("persistence: False", result.text)

    def test_owner_report_includes_auto_fix_false(self):
        result = handle_project_memory_os_owner_report_command(
            args=self._report_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.summary["auto_fix"])
        self.assertIn("auto_fix: False", result.text)

    def test_owner_report_includes_provider_tool_internet_false(self):
        result = handle_project_memory_os_owner_report_command(
            args=self._report_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.summary["provider_tool_internet"])
        self.assertIn("provider_tool_internet: False", result.text)

    def test_owner_report_does_not_generate_answer(self):
        result = handle_project_memory_os_owner_report_command(
            args=self._report_args(),
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.summary["answer_generation"])
        self.assertNotIn("Restricted answer:", result.text)
        self.assertIn("answer_generation: False", result.text)

    def test_owner_report_does_not_create_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = set(Path(tmp).rglob("*"))
            handle_project_memory_os_owner_report_command(
                args=self._report_args(),
                clock=_FIXED_CLOCK,
            )
            after = set(Path(tmp).rglob("*"))
            self.assertEqual(before, after)

    def test_status_command_unchanged_after_owner_report_surface(self):
        status = handle_project_memory_os_status_command(
            project_status_path=_REPO_ROOT / "PROJECT_STATUS.md",
            root_path=_REPO_ROOT,
        )
        self.assertTrue(status.ok)

    def test_demo_command_unchanged_after_owner_report_surface(self):
        result = handle_project_memory_os_demo_command(clock=_FIXED_CLOCK)
        self.assertTrue(result.ok)

    def test_candidate_command_unchanged_after_owner_report_surface(self):
        result = handle_project_memory_os_candidates_command(
            args=["--text", _REVIEW_TEXT],
            clock=_FIXED_CLOCK,
        )
        self.assertEqual(result.summary["truth_record_count"], 0)

    def test_retrieve_preview_command_unchanged_after_owner_report_surface(self):
        result = handle_project_memory_os_retrieve_preview_command(
            args=[
                "--text",
                _PREVIEW_TEXT,
                "--query",
                _PREVIEW_QUERY,
                "--owner-note",
                "owner confirms",
            ],
            clock=_FIXED_CLOCK,
        )
        self.assertFalse(result.summary["answer_generation"])

    def test_answer_command_unchanged_after_owner_report_surface(self):
        result = handle_project_memory_os_answer_command(
            args=[
                "--text",
                _ANSWER_TEXT,
                "--query",
                _ANSWER_QUERY,
                "--owner-note",
                "owner confirms",
            ],
            clock=_FIXED_CLOCK,
        )
        self.assertTrue(result.ok)
        self.assertIn("answer_source: confirmed_memory_only", result.text)


if __name__ == "__main__":
    unittest.main()
