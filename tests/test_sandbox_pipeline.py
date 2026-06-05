import tempfile
import unittest
from pathlib import Path

from core.contracts.runtime import ActionRecord
from core.services.execution_plan import ExecutionPlanBuilder
from core.services.execution_plan_executor import ExecutionPlanExecutor
from core.services.execution_request import ExecutionRequestBuilder
from core.services.runtime_store import RuntimeStore
from core.services.sandbox import SandboxService
from core.services.sandbox_pipeline import SandboxDryRunPipeline
from core.services.tool_audit_log import ToolAuditLog
from core.services.tool_result_artifacts import ToolResultArtifactRegistrar


class SandboxDryRunPipelineTests(unittest.TestCase):
    def test_valid_action_call_returns_sandbox_dry_run_result(self):
        result = self._pipeline().run(self._action(), self._call())

        self.assertEqual(
            result,
            {
                "status": "dry_run",
                "allowed": True,
                "reason": "sandbox_dry_run",
                "call_id": "call-1",
                "action_id": "action-1",
                "tool": "legacy.file.exists",
                "operation": "exists",
                "execution_mode": "read_only",
            },
        )

    def test_invalid_request_returns_blocked(self):
        call = self._call()
        call.pop("call_id")

        result = self._pipeline().run(
            self._action(),
            call,
        )

        self.assertEqual(
            result,
            {
                "status": "blocked",
                "allowed": False,
                "reason": "missing_required_field",
                "call_id": None,
                "action_id": "action-1",
            },
        )

    def test_unsafe_flag_returns_blocked(self):
        call = self._call()
        call["bypass_approval"] = True

        result = self._pipeline().run(self._action(), call)

        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["allowed"], False)
        self.assertEqual(result["reason"], "unsafe_flag_present")
        self.assertEqual(result["call_id"], "call-1")
        self.assertEqual(result["action_id"], "action-1")

    def test_action_not_mutated(self):
        action = self._action()
        before = action.to_dict()

        self._pipeline().run(action, self._call())

        self.assertEqual(action.to_dict(), before)

    def test_components_are_called_in_order(self):
        calls = []
        request_builder = _RecordingRequestBuilder(calls)
        sandbox_service = _RecordingSandboxService(calls)
        plan_builder = _RecordingPlanBuilder(calls)
        plan_executor = _RecordingPlanExecutor(calls)
        pipeline = SandboxDryRunPipeline(
            request_builder,
            sandbox_service,
            plan_builder,
            plan_executor,
        )

        result = pipeline.run(self._action(), self._call())

        self.assertEqual(
            calls,
            ["request_builder", "sandbox_service", "plan_builder", "plan_executor"],
        )
        self.assertEqual(result["reason"], "sandbox_dry_run")

    def test_invalid_request_skips_plan_and_executor(self):
        calls = []
        pipeline = SandboxDryRunPipeline(
            _RecordingRequestBuilder(calls),
            _RecordingSandboxService(calls, valid=False),
            _RecordingPlanBuilder(calls),
            _RecordingPlanExecutor(calls),
        )

        result = pipeline.run(self._action(), self._call())

        self.assertEqual(calls, ["request_builder", "sandbox_service"])
        self.assertEqual(result["status"], "blocked")

    def test_no_provider_invoke_or_external_integration(self):
        call = self._call()
        call["provider"] = _ExternalIntegration()
        call["runtime_store"] = _ExternalIntegration()

        self._pipeline().run(self._action(), call)

        for value in call.values():
            if isinstance(value, _ExternalIntegration):
                self.assertEqual(value.calls, 0)

    def test_dry_run_result_creates_audit_entry(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            audit_log = ToolAuditLog(Path(temp_dir) / "audit.jsonl")
            result = self._pipeline(audit_log=audit_log).run(
                self._action(),
                self._call(),
            )

            entries = audit_log.read_all()
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["status"], "dry_run")
            self.assertEqual(entries[0]["reason"], "sandbox_dry_run")
            self.assertEqual(entries[0]["call_id"], result["call_id"])
            self.assertEqual(entries[0]["action_id"], result["action_id"])

    def test_blocked_result_creates_audit_entry(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            audit_log = ToolAuditLog(Path(temp_dir) / "audit.jsonl")
            call = self._call()
            call["bypass_approval"] = True

            result = self._pipeline(audit_log=audit_log).run(self._action(), call)

            entries = audit_log.read_all()
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["status"], "blocked")
            self.assertEqual(entries[0]["reason"], "unsafe_flag_present")
            self.assertEqual(entries[0]["call_id"], result["call_id"])

    def test_dry_run_result_registers_artifact_metadata(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            store = RuntimeStore(Path(temp_dir) / "runtime_store.json")
            registrar = ToolResultArtifactRegistrar(store)

            result = self._pipeline(artifact_registrar=registrar).run(
                self._action(),
                self._call(),
            )

            links = store.list_artifact_links(parent_id=result["action_id"])
            artifact = store.get_artifact(links[0].child_id)
            self.assertEqual(len(links), 1)
            self.assertEqual(artifact.bytes, 0)
            self.assertEqual(artifact.metadata["status"], "dry_run")
            self.assertEqual(artifact.metadata["reason"], "sandbox_dry_run")
            self.assertEqual(artifact.metadata["operation"], "exists")

    def test_blocked_result_registers_artifact_metadata(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            store = RuntimeStore(Path(temp_dir) / "runtime_store.json")
            registrar = ToolResultArtifactRegistrar(store)
            call = self._call()
            call["bypass_approval"] = True

            result = self._pipeline(artifact_registrar=registrar).run(
                self._action(),
                call,
            )

            links = store.list_artifact_links(parent_id=result["action_id"])
            artifact = store.get_artifact(links[0].child_id)
            self.assertEqual(len(links), 1)
            self.assertEqual(artifact.bytes, 0)
            self.assertEqual(artifact.metadata["status"], "blocked")
            self.assertEqual(artifact.metadata["reason"], "unsafe_flag_present")

    def test_no_audit_or_artifact_side_effects_when_dependencies_not_provided(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            before = set(root.iterdir())

            self._pipeline().run(self._action(), self._call())

            after = set(root.iterdir())
            self.assertEqual(after, before)

    def test_rejects_invalid_audit_log(self):
        with self.assertRaises(ValueError) as error:
            self._pipeline(audit_log=object())

        self.assertEqual(str(error.exception), "audit_log_must_be_tool_audit_log")

    def test_rejects_invalid_artifact_registrar(self):
        with self.assertRaises(ValueError) as error:
            self._pipeline(artifact_registrar=object())

        self.assertEqual(
            str(error.exception),
            "artifact_registrar_must_be_tool_result_artifact_registrar",
        )

    def test_rejects_invalid_components(self):
        with self.assertRaises(ValueError) as error:
            SandboxDryRunPipeline(
                object(),
                SandboxService(),
                ExecutionPlanBuilder(),
                ExecutionPlanExecutor(),
            )

        self.assertEqual(
            str(error.exception),
            "request_builder_must_be_execution_request_builder",
        )

    def _pipeline(self, audit_log=None, artifact_registrar=None):
        return SandboxDryRunPipeline(
            ExecutionRequestBuilder(),
            SandboxService(),
            ExecutionPlanBuilder(),
            ExecutionPlanExecutor(),
            audit_log=audit_log,
            artifact_registrar=artifact_registrar,
        )

    def _action(self):
        return ActionRecord(
            action_id="action-1",
            task_id="task-1",
            kind="tool_call",
            status="proposed",
            risk_level="read",
        )

    def _call(self, risk_level="read"):
        call = {
            "call_id": "call-1",
            "tool": "legacy.file.exists",
            "operation": "exists",
            "payload": {"path": "notes.txt"},
        }
        if risk_level is not None:
            call["risk_level"] = risk_level
        return call


class _RecordingRequestBuilder(ExecutionRequestBuilder):
    def __init__(self, calls):
        self.calls = calls

    def build(self, action, call):
        self.calls.append("request_builder")
        return {
            "call_id": "call-1",
            "action_id": "action-1",
            "tool": "legacy.file.exists",
            "operation": "exists",
            "risk_level": "read",
            "payload": {},
        }


class _RecordingSandboxService(SandboxService):
    def __init__(self, calls, valid=True):
        self.calls = calls
        self.valid = valid

    def validate_request(self, request):
        self.calls.append("sandbox_service")
        return {
            "valid": self.valid,
            "reason": "valid" if self.valid else "invalid_request",
            "request": dict(request) if self.valid else None,
        }


class _RecordingPlanBuilder(ExecutionPlanBuilder):
    def __init__(self, calls):
        self.calls = calls

    def build(self, request):
        self.calls.append("plan_builder")
        return {
            "call_id": "call-1",
            "action_id": "action-1",
            "tool": "legacy.file.exists",
            "operation": "exists",
            "risk_level": "read",
            "execution_mode": "read_only",
            "payload": {},
        }


class _RecordingPlanExecutor(ExecutionPlanExecutor):
    def __init__(self, calls):
        self.calls = calls

    def execute(self, plan):
        self.calls.append("plan_executor")
        return {
            "status": "dry_run",
            "allowed": True,
            "reason": "sandbox_dry_run",
            "call_id": "call-1",
            "action_id": "action-1",
            "tool": "legacy.file.exists",
            "operation": "exists",
            "execution_mode": "read_only",
        }


class _ExternalIntegration:
    def __init__(self):
        self.calls = 0

    def __call__(self, *args, **kwargs):
        self.calls += 1

    def invoke(self, call):
        self.calls += 1


if __name__ == "__main__":
    unittest.main()
