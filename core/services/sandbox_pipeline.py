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


class SandboxDryRunPipeline:
    def __init__(
        self,
        request_builder: ExecutionRequestBuilder,
        sandbox_service: SandboxService,
        plan_builder: ExecutionPlanBuilder,
        plan_executor: ExecutionPlanExecutor,
    ):
        if not isinstance(request_builder, ExecutionRequestBuilder):
            raise ValueError("request_builder_must_be_execution_request_builder")
        if not isinstance(sandbox_service, SandboxService):
            raise ValueError("sandbox_service_must_be_sandbox_service")
        if not isinstance(plan_builder, ExecutionPlanBuilder):
            raise ValueError("plan_builder_must_be_execution_plan_builder")
        if not isinstance(plan_executor, ExecutionPlanExecutor):
            raise ValueError("plan_executor_must_be_execution_plan_executor")

        self.request_builder = request_builder
        self.sandbox_service = sandbox_service
        self.plan_builder = plan_builder
        self.plan_executor = plan_executor

    def run(self, action, call) -> dict:
        try:
            request = self.request_builder.build(action, call)
        except ValueError as error:
            return self._blocked_from_error(action, call, error)

        request = self._copy_sandbox_flags(request, call)
        validation = self.sandbox_service.validate_request(request)

        if not validation["valid"]:
            return self._blocked(validation["reason"], request)

        plan = self.plan_builder.build(validation["request"])
        return self.plan_executor.execute(plan)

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
