import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.services.action_evidence_harness import ActionEvidenceHarness
from tests.test_voice_boundaries import (
    ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
    VoiceBoundaryAstScanner,
)


FORBIDDEN_MODULES = {
    "main",
    "core.orchestrator",
    "core.conversation_state",
    "ai.reasoning_engine",
    "ai.ai_understanding",
    "ai.planner",
    "core.cognitive_selector",
    "core.executor",
    "core.verifier",
    "core.services.runtime",
    "core.services.runtime_store",
    "core.services.runtime_link",
    "core.services.runtime_cli",
    "core.adapters.runtime",
    "core.services.voice_runtime_bridge",
    "core.adapters.voice_runtime",
    "core.services.tool_invoker",
    "core.services.execution_boundary",
}

FORBIDDEN_COMPLETION_CLAIMS = {
    "ok",
    "success",
    "tool_execution_complete",
    "verification_complete",
    "orchestrator_integration_complete",
    "task_execution_complete",
    "action_execution_complete",
}

ACTION_EVIDENCE_HARNESS_MODULE_PATHS = [
    "core/services/action_evidence_harness.py",
]


def _action_dict(kind="read_file", **overrides):
    payload = {
        "action_id": "action-harness-1",
        "task_id": "task-harness-1",
        "kind": kind,
        "status": "approved",
        "risk_level": "read",
        "created_at": "created-at-harness-1",
        "path": "sample.txt",
    }
    payload.update(overrides)
    return payload


class _HarnessWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.base = self.root / "workspace"
        self.outside = self.root / "outside"
        self.base.mkdir()
        self.outside.mkdir()
        self.harness = ActionEvidenceHarness()
        return {
            "root": self.root,
            "base": self.base,
            "outside": self.outside,
            "harness": self.harness,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class ActionEvidenceHarnessTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_read_file_returns_execution_and_artifact(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("harness body", encoding="utf-8")

            result = context["harness"].run(_action_dict(), context["base"])

            self.assertEqual(result["service"], "action_evidence_harness")
            self.assertTrue(result["executed"])
            self.assertTrue(result["verified"])
            self.assertEqual(
                result["execution_result"]["provider_result"]["data"]["content"],
                "harness body",
            )
            self.assertEqual(result["artifact"]["artifact_id"], "artifact-action-harness-1")
            self.assertTrue(result["artifact"]["verified"])

    def test_exists_returns_verified_artifact(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("x", encoding="utf-8")

            result = context["harness"].run(
                _action_dict(kind="exists", path="sample.txt"),
                context["base"],
            )

            self.assertTrue(result["verified"])
            self.assertTrue(result["artifact"]["evidence"]["provider_data"]["exists"])

    def test_list_folder_returns_verified_artifact(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "a.txt").write_text("a", encoding="utf-8")
            (context["base"] / "b.txt").write_text("b", encoding="utf-8")

            result = context["harness"].run(
                _action_dict(kind="list_folder", path=""),
                context["base"],
            )

            self.assertTrue(result["verified"])
            self.assertEqual(len(result["artifact"]["evidence"]["provider_data"]["items"]), 2)

    def test_failed_verification_returns_unverified_artifact(self):
        with _HarnessWorkspace() as context:
            result = context["harness"].run(
                _action_dict(path="../outside/secret.txt"),
                context["base"],
            )

            self.assertFalse(result["executed"])
            self.assertFalse(result["verified"])
            self.assertFalse(result["artifact"]["verified"])
            self.assertEqual(result["artifact"]["verification_result"]["status"], "failed")

    def test_malformed_action_fails_closed(self):
        with _HarnessWorkspace() as context:
            with self.assertRaises(ValueError) as error:
                context["harness"].run("invalid", context["base"])

            self.assertEqual(str(error.exception), "action_must_be_action_record_or_dict")

    def test_unsafe_action_kind_fails_closed(self):
        with _HarnessWorkspace() as context:
            with self.assertRaises(ValueError) as error:
                context["harness"].run(
                    _action_dict(kind="write_file"),
                    context["base"],
                )

            self.assertEqual(
                str(error.exception),
                "unsafe_action_kind_for_read_execution",
            )

    def test_missing_base_dir_fails_closed(self):
        with _HarnessWorkspace() as context:
            with self.assertRaises(ValueError) as error:
                context["harness"].run(_action_dict(), "")

            self.assertEqual(str(error.exception), "base_dir_required")

    def test_deterministic_artifact_ids(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")

            first = context["harness"].run(_action_dict(), context["base"])
            second = context["harness"].run(_action_dict(), context["base"])

            self.assertEqual(
                first["artifact"]["artifact_id"],
                "artifact-action-harness-1",
            )
            self.assertEqual(second["artifact"]["artifact_id"], first["artifact"]["artifact_id"])

    def test_evidence_preserved_exactly_in_artifact(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("preserve me", encoding="utf-8")

            result = context["harness"].run(_action_dict(), context["base"])

            self.assertEqual(
                result["artifact"]["evidence"]["provider_data"]["content"],
                "preserve me",
            )
            self.assertEqual(
                result["artifact"]["execution_result"],
                result["execution_result"],
            )

    def test_no_persistence_side_effects(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")
            before = sorted(path.name for path in context["root"].iterdir())

            context["harness"].run(_action_dict(), context["base"])

            after = sorted(path.name for path in context["root"].iterdir())
            self.assertEqual(before, after)

    def test_no_fake_success_claims(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")

            result = context["harness"].run(_action_dict(), context["base"])

            for claim in FORBIDDEN_COMPLETION_CLAIMS:
                self.assertNotIn(claim, result)

    def test_deterministic_output_shape(self):
        with _HarnessWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")

            result = context["harness"].run(_action_dict(), context["base"])
            round_trip = json.loads(json.dumps(result))

            self.assertEqual(
                sorted(round_trip.keys()),
                ["artifact", "executed", "execution_result", "service", "verified"],
            )

    def test_no_orchestrator_main_reasoning_imports(self):
        scanner = VoiceBoundaryAstScanner()
        violations = scanner.find_violations_matching(
            self.root,
            ACTION_EVIDENCE_HARNESS_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )
        self.assertEqual(violations, {})

    def test_importing_harness_does_not_import_forbidden_modules(self):
        for module_name in (
            {"core.services.action_evidence_harness"} | FORBIDDEN_MODULES
        ):
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.action_evidence_harness")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def test_harness_rejects_invalid_adapter(self):
        with self.assertRaises(ValueError) as error:
            ActionEvidenceHarness(adapter=object())

        self.assertEqual(
            str(error.exception),
            "adapter_must_be_read_action_execution_adapter",
        )


if __name__ == "__main__":
    unittest.main()
