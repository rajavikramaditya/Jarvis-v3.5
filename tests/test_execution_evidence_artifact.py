import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from core.services.execution_evidence_artifact import ExecutionEvidenceArtifact
from core.services.read_action_execution_adapter import ReadActionExecutionAdapter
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

EXECUTION_EVIDENCE_ARTIFACT_MODULE_PATHS = [
    "core/services/execution_evidence_artifact.py",
]


def _action_dict(kind="read_file", **overrides):
    payload = {
        "action_id": "action-artifact-1",
        "task_id": "task-artifact-1",
        "kind": kind,
        "status": "approved",
        "risk_level": "read",
        "created_at": "created-at-artifact-1",
        "path": "sample.txt",
    }
    payload.update(overrides)
    return payload


def _adapter_result(**overrides):
    payload = {
        "service": "read_action_execution_adapter",
        "review_only": False,
        "executed": True,
        "verified": True,
        "execution_result": {
            "service": "read_only_execution_harness",
            "action_id": "action-artifact-1",
            "status": "executed",
            "executed": True,
            "provider_result": {
                "provider": "read_only_fs",
                "operation": "read_file",
                "status": "executed",
                "data": {"content": "body", "bytes": 4},
            },
        },
        "verification_result": {
            "service": "read_execution_verifier",
            "verified": True,
            "status": "passed",
            "reason": "read_file_content_present",
            "evidence": {"operation": "read_file", "bytes": 4},
        },
        "evidence": {
            "action_id": "action-artifact-1",
            "task_id": "task-artifact-1",
            "action_kind": "read_file",
            "operation": "read_file",
            "provider_status": "executed",
            "verification_status": "passed",
            "verification_reason": "read_file_content_present",
            "provider_data": {"content": "body", "bytes": 4},
        },
    }
    payload.update(overrides)
    return payload


class _ArtifactWorkspace:
    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.base = self.root / "workspace"
        self.outside = self.root / "outside"
        self.base.mkdir()
        self.outside.mkdir()
        self.adapter = ReadActionExecutionAdapter()
        return {
            "root": self.root,
            "base": self.base,
            "outside": self.outside,
            "adapter": self.adapter,
        }

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


class ExecutionEvidenceArtifactTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_verified_read_file_creates_artifact(self):
        with _ArtifactWorkspace() as context:
            (context["base"] / "sample.txt").write_text("artifact body", encoding="utf-8")
            adapter_result = context["adapter"].execute(
                _action_dict(),
                context["base"],
            )

            artifact = ExecutionEvidenceArtifact.create(adapter_result)

            self.assertEqual(artifact["service"], "execution_evidence_artifact")
            self.assertEqual(artifact["artifact_id"], "artifact-action-artifact-1")
            self.assertEqual(artifact["action_id"], "action-artifact-1")
            self.assertTrue(artifact["created"])
            self.assertTrue(artifact["verified"])
            self.assertEqual(
                artifact["execution_result"]["provider_result"]["data"]["content"],
                "artifact body",
            )

    def test_verified_exists_creates_artifact(self):
        with _ArtifactWorkspace() as context:
            (context["base"] / "sample.txt").write_text("x", encoding="utf-8")
            adapter_result = context["adapter"].execute(
                _action_dict(kind="exists", path="sample.txt"),
                context["base"],
            )

            artifact = ExecutionEvidenceArtifact.create(adapter_result)

            self.assertTrue(artifact["verified"])
            self.assertTrue(artifact["evidence"]["provider_data"]["exists"])

    def test_verified_list_folder_creates_artifact(self):
        with _ArtifactWorkspace() as context:
            (context["base"] / "a.txt").write_text("a", encoding="utf-8")
            adapter_result = context["adapter"].execute(
                _action_dict(kind="list_folder", path=""),
                context["base"],
            )

            artifact = ExecutionEvidenceArtifact.create(adapter_result)

            self.assertTrue(artifact["verified"])
            self.assertEqual(len(artifact["evidence"]["provider_data"]["items"]), 1)

    def test_verification_failed_creates_unverified_artifact(self):
        with _ArtifactWorkspace() as context:
            adapter_result = context["adapter"].execute(
                _action_dict(path="../outside/secret.txt"),
                context["base"],
            )

            artifact = ExecutionEvidenceArtifact.create(adapter_result)

            self.assertTrue(artifact["created"])
            self.assertFalse(artifact["verified"])
            self.assertEqual(artifact["verification_result"]["status"], "failed")

    def test_malformed_payload_fails_closed(self):
        cases = (
            ("invalid", "adapter_result_must_be_dict"),
            ({}, "adapter_result_must_be_from_read_action_execution_adapter"),
            (
                _adapter_result(service="wrong"),
                "adapter_result_must_be_from_read_action_execution_adapter",
            ),
            (
                _adapter_result(review_only=True),
                "adapter_result_must_not_be_review_only",
            ),
            (
                _adapter_result(execution_result="bad"),
                "adapter_result_missing_execution_result",
            ),
            (
                _adapter_result(verification_result=None),
                "adapter_result_missing_verification_result",
            ),
            (
                _adapter_result(evidence=[]),
                "adapter_result_missing_evidence",
            ),
            (
                _adapter_result(executed="yes"),
                "adapter_result_missing_executed",
            ),
            (
                _adapter_result(
                    evidence={"task_id": "task-1"},
                    execution_result={"service": "read_only_execution_harness"},
                ),
                "adapter_result_missing_action_id",
            ),
        )

        for payload, expected in cases:
            with self.subTest(expected=expected):
                with self.assertRaises(ValueError) as error:
                    ExecutionEvidenceArtifact.create(payload)

                self.assertEqual(str(error.exception), expected)

    def test_deterministic_artifact_ids(self):
        first = ExecutionEvidenceArtifact.create(_adapter_result())
        second = ExecutionEvidenceArtifact.create(_adapter_result())

        self.assertEqual(first["artifact_id"], "artifact-action-artifact-1")
        self.assertEqual(second["artifact_id"], first["artifact_id"])

    def test_evidence_preserved_exactly(self):
        adapter_result = _adapter_result()
        artifact = ExecutionEvidenceArtifact.create(adapter_result)

        self.assertEqual(artifact["evidence"], adapter_result["evidence"])
        self.assertEqual(
            artifact["verification_result"],
            adapter_result["verification_result"],
        )
        self.assertEqual(
            artifact["execution_result"],
            adapter_result["execution_result"],
        )

    def test_no_persistence_side_effects(self):
        with _ArtifactWorkspace() as context:
            (context["base"] / "sample.txt").write_text("body", encoding="utf-8")
            before = sorted(path.name for path in context["root"].iterdir())

            adapter_result = context["adapter"].execute(
                _action_dict(),
                context["base"],
            )
            ExecutionEvidenceArtifact.create(adapter_result)

            after = sorted(path.name for path in context["root"].iterdir())
            self.assertEqual(before, after)

    def test_no_fake_success_claims(self):
        artifact = ExecutionEvidenceArtifact.create(_adapter_result())

        for claim in FORBIDDEN_COMPLETION_CLAIMS:
            self.assertNotIn(claim, artifact)

    def test_no_orchestrator_main_reasoning_imports(self):
        scanner = VoiceBoundaryAstScanner()
        violations = scanner.find_violations_matching(
            self.root,
            EXECUTION_EVIDENCE_ARTIFACT_MODULE_PATHS,
            ORCHESTRATOR_FORBIDDEN_VIOLATIONS,
        )
        self.assertEqual(violations, {})

    def test_importing_artifact_service_does_not_import_forbidden_modules(self):
        for module_name in (
            {"core.services.execution_evidence_artifact"} | FORBIDDEN_MODULES
        ):
            sys.modules.pop(module_name, None)

        importlib.import_module("core.services.execution_evidence_artifact")

        self.assertEqual(FORBIDDEN_MODULES & set(sys.modules), set())

    def test_deterministic_output_shape(self):
        artifact = ExecutionEvidenceArtifact.create(_adapter_result())
        round_trip = json.loads(json.dumps(artifact))

        self.assertEqual(
            sorted(round_trip.keys()),
            [
                "action_id",
                "artifact_id",
                "created",
                "evidence",
                "execution_result",
                "service",
                "verification_result",
                "verified",
            ],
        )


if __name__ == "__main__":
    unittest.main()
