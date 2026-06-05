# =========================================================
# FILE: core/services/sandbox_pipeline.py
# JARVIS v3.5 - SANDBOX DRY-RUN PIPELINE
# =========================================================
#
# CONTRACT:
# - Compose sandbox request, validation, plan, and dry-run execution
# - No provider invocation, runtime updates, status transitions, or filesystem writes
# =========================================================

from core.services.execution_plan import ExecutionPlanBuilder
from core.services.execution_plan_executor import ExecutionPlanExecutor
from core.services.execution_request import ExecutionRequestBuilder
from core.services.sandbox import SandboxService
from core.services.tool_audit_log import ToolAuditLog
from core.services.tool_result_artifacts import ToolResultArtifactRegistrar


class SandboxDryRunPipeline:
    def __init__(
        self,
        request_builder: ExecutionRequestBuilder,
        sandbox_service: SandboxService,
        plan_builder: ExecutionPlanBuilder,
        plan_executor: ExecutionPlanExecutor,
        audit_log: ToolAuditLog | None = None,
        artifact_registrar: ToolResultArtifactRegistrar | None = None,
    ):
        if not isinstance(request_builder, ExecutionRequestBuilder):
            raise ValueError("request_builder_must_be_execution_request_builder")
        if not isinstance(sandbox_service, SandboxService):
            raise ValueError("sandbox_service_must_be_sandbox_service")
        if not isinstance(plan_builder, ExecutionPlanBuilder):
            raise ValueError("plan_builder_must_be_execution_plan_builder")
        if not isinstance(plan_executor, ExecutionPlanExecutor):
            raise ValueError("plan_executor_must_be_execution_plan_executor")
        if audit_log is not None and not isinstance(audit_log, ToolAuditLog):
            raise ValueError("audit_log_must_be_tool_audit_log")
        if artifact_registrar is not None and not isinstance(
            artifact_registrar,
            ToolResultArtifactRegistrar,
        ):
            raise ValueError(
                "artifact_registrar_must_be_tool_result_artifact_registrar",
            )

        self.request_builder = request_builder
        self.sandbox_service = sandbox_service
        self.plan_builder = plan_builder
        self.plan_executor = plan_executor
        self.audit_log = audit_log
        self.artifact_registrar = artifact_registrar

    def run(self, action, call) -> dict:
        try:
            request = self.request_builder.build(action, call)
        except ValueError as error:
            result = self._blocked_from_error(action, call, error)
            self._record_result(result)
            return result

        request = self._copy_sandbox_flags(request, call)
        validation = self.sandbox_service.validate_request(request)

        if not validation["valid"]:
            result = self._blocked(validation["reason"], request)
            self._record_result(result)
            return result

        plan = self.plan_builder.build(validation["request"])
        result = self.plan_executor.execute(plan)
        self._record_result(result)
        return result

    def _copy_sandbox_flags(self, request, call):
        if not isinstance(call, dict):
            return request

        payload = dict(request)
        for flag_name in ["shell", "subprocess", "unsafe", "bypass_approval"]:
            if flag_name in call:
                payload[flag_name] = call[flag_name]
        return payload

    def _blocked_from_error(self, action, call, error):
        reason = "invalid_request"
        if str(error).startswith("missing_"):
            reason = "missing_required_field"
        return self._blocked(
            reason,
            {
                "call_id": self._text_from(call, "call_id"),
                "action_id": getattr(action, "action_id", None),
            },
        )

    def _blocked(self, reason, request):
        return {
            "status": "blocked",
            "allowed": False,
            "reason": reason,
            "call_id": request.get("call_id") if isinstance(request, dict) else None,
            "action_id": request.get("action_id") if isinstance(request, dict) else None,
        }

    def _text_from(self, payload, field_name):
        if not isinstance(payload, dict):
            return None
        value = payload.get(field_name)
        if not isinstance(value, str) or not value.strip():
            return None
        return value.strip()

    def _record_result(self, result):
        if self.audit_log is not None:
            self.audit_log.append(self._audit_entry(result))

        if self.artifact_registrar is not None:
            action_id = result.get("action_id")
            if isinstance(action_id, str) and action_id.strip():
                self.artifact_registrar.register_result(action_id, result)

    def _audit_entry(self, result):
        return {
            "action_id": result.get("action_id"),
            "call_id": result.get("call_id"),
            "operation": result.get("operation"),
            "tool": result.get("tool"),
            "status": result.get("status"),
            "allowed": result.get("allowed"),
            "reason": result.get("reason"),
            "execution_mode": result.get("execution_mode"),
        }
