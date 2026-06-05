import unittest

from core.services.execution_plan_executor import ExecutionPlanExecutor


class ExecutionPlanExecutorTests(unittest.TestCase):
    def test_valid_plan_returns_dry_run_result(self):
        result = ExecutionPlanExecutor().execute(self._plan())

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

    def test_missing_required_fields_rejected(self):
        for field_name in [
            "call_id",
            "action_id",
            "tool",
            "operation",
            "execution_mode",
        ]:
            with self.subTest(field_name=field_name):
                plan = self._plan()
                plan.pop(field_name)

                with self.assertRaises(ValueError) as error:
                    ExecutionPlanExecutor().execute(plan)

                self.assertEqual(str(error.exception), "invalid_plan")

    def test_empty_required_fields_rejected(self):
        for field_name in [
            "call_id",
            "action_id",
            "tool",
            "operation",
            "execution_mode",
        ]:
            with self.subTest(field_name=field_name):
                plan = self._plan()
                plan[field_name] = " "

                with self.assertRaises(ValueError) as error:
                    ExecutionPlanExecutor().execute(plan)

                self.assertEqual(str(error.exception), "invalid_plan")

    def test_invalid_plan_type_rejected(self):
        with self.assertRaises(ValueError) as error:
            ExecutionPlanExecutor().execute(object())

        self.assertEqual(str(error.exception), "invalid_plan")

    def test_plan_is_not_mutated(self):
        plan = self._plan()
        before = dict(plan)

        ExecutionPlanExecutor().execute(plan)

        self.assertEqual(plan, before)

    def test_no_provider_invoke_or_external_integration(self):
        plan = self._plan()
        plan["provider"] = _ExternalIntegration()
        plan["tool_invoker"] = _ExternalIntegration()
        plan["runtime_store"] = _ExternalIntegration()

        ExecutionPlanExecutor().execute(plan)

        for value in plan.values():
            if isinstance(value, _ExternalIntegration):
                self.assertEqual(value.calls, 0)

    def _plan(self):
        return {
            "call_id": "call-1",
            "action_id": "action-1",
            "tool": "legacy.file.exists",
            "operation": "exists",
            "risk_level": "read",
            "execution_mode": "read_only",
            "payload": {"path": "notes.txt"},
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
