# =========================================================
# FILE: core/verifier.py
# JARVIS v3.5 — GENERIC VERIFIER ENGINE
# =========================================================
#
# CONTRACT:
# - Final user response nahi
# - Execution nahi
# - Planning nahi
# - Sirf result/artifact/action ko verify karega
# - Fake success ko block karega
# - Strategy-based verification karega, if/else jungle nahi
# =========================================================

import os
import py_compile
from datetime import datetime


class Verifier:
    VERSION = "3.5-generic-verifier"

    def __init__(self, diagnostics=None):
        self.diagnostics = diagnostics
        self.strategies = {}
        self._register_builtin_strategies()
        print("\nVERIFIER ENGINE READY")

    # =====================================================
    # PUBLIC API
    # =====================================================

    def verify(self, request):
        self._track("verify")

        if not isinstance(request, dict):
            return self._report(
                success=False,
                checked=[],
                failures=["invalid_request"],
                warnings=[],
                confidence=0.0,
                next_recovery_step="send_valid_verification_request",
            )

        checks = request.get("checks") or []
        target = request.get("target")
        artifact_type = request.get("artifact_type", "unknown")
        context = request.get("context", {})

        if not checks:
            checks = self._default_checks_for(artifact_type)

        checked = []
        failures = []
        warnings = []

        for check in checks:
            strategy = self.strategies.get(check)

            if not strategy:
                warnings.append(f"unknown_check:{check}")
                continue

            result = strategy(target=target, request=request, context=context)
            checked.append(check)

            if not result.get("success"):
                failures.append(
                    {
                        "check": check,
                        "reason": result.get("reason", "failed"),
                    }
                )

            for warning in result.get("warnings", []):
                warnings.append(warning)

        success = len(failures) == 0 and len(checked) > 0

        return self._report(
            success=success,
            checked=checked,
            failures=failures,
            warnings=warnings,
            confidence=0.90 if success else 0.35,
            next_recovery_step=None if success else "inspect_failed_checks",
        )

    def register_strategy(self, name, function):
        self._track("register_strategy")

        if not name or not callable(function):
            return False

        self.strategies[str(name)] = function
        return True

    def available_checks(self):
        self._track("available_checks")
        return list(self.strategies.keys())

    # =====================================================
    # BUILTIN STRATEGIES
    # =====================================================

    def _register_builtin_strategies(self):
        self.register_strategy("exists", self._check_exists)
        self.register_strategy("non_empty", self._check_non_empty)
        self.register_strategy("python_syntax", self._check_python_syntax)
        self.register_strategy("execution_packet", self._check_execution_packet)
        self.register_strategy("memory_packet", self._check_memory_packet)
        self.register_strategy("task_plan", self._check_task_plan)

    def _default_checks_for(self, artifact_type):
        mapping = {
            "file": ["exists", "non_empty"],
            "python_file": ["exists", "non_empty", "python_syntax"],
            "execution_result": ["execution_packet"],
            "memory_result": ["memory_packet"],
            "task_plan": ["task_plan"],
        }

        return mapping.get(str(artifact_type), [])

    # =====================================================
    # CHECKS
    # =====================================================

    def _check_exists(self, target=None, request=None, context=None):
        if not target:
            return self._check_fail("missing_target")

        if os.path.exists(str(target)):
            return self._check_pass()

        return self._check_fail("target_does_not_exist")

    def _check_non_empty(self, target=None, request=None, context=None):
        if not target:
            return self._check_fail("missing_target")

        if not os.path.exists(str(target)):
            return self._check_fail("target_does_not_exist")

        if os.path.isfile(str(target)) and os.path.getsize(str(target)) > 0:
            return self._check_pass()

        if os.path.isdir(str(target)) and os.listdir(str(target)):
            return self._check_pass()

        return self._check_fail("target_empty")

    def _check_python_syntax(self, target=None, request=None, context=None):
        if not target:
            return self._check_fail("missing_target")

        if not os.path.exists(str(target)):
            return self._check_fail("target_does_not_exist")

        try:
            py_compile.compile(str(target), doraise=True)
            return self._check_pass()
        except Exception as e:
            return self._check_fail(str(e))

    def _check_execution_packet(self, target=None, request=None, context=None):
        packet = target if isinstance(target, dict) else request.get("packet")

        if not isinstance(packet, dict):
            return self._check_fail("execution_packet_missing")

        if packet.get("type") != "execution":
            return self._check_fail("wrong_packet_type")

        if packet.get("success") is True:
            return self._check_pass()

        return self._check_fail(packet.get("reason", "execution_failed"))

    def _check_memory_packet(self, target=None, request=None, context=None):
        packet = target if isinstance(target, dict) else request.get("packet")

        if not isinstance(packet, dict):
            return self._check_fail("memory_packet_missing")

        if packet.get("success") is True:
            return self._check_pass()

        return self._check_fail(packet.get("reason", "memory_operation_failed"))

    def _check_task_plan(self, target=None, request=None, context=None):
        packet = target if isinstance(target, dict) else request.get("packet")

        if not isinstance(packet, dict):
            return self._check_fail("task_plan_missing")

        if packet.get("type") != "task_plan":
            return self._check_fail("wrong_packet_type")

        if not packet.get("steps"):
            return self._check_fail("steps_missing")

        return self._check_pass()

    # =====================================================
    # RESULT HELPERS
    # =====================================================

    def _check_pass(self, warnings=None):
        return {
            "success": True,
            "warnings": warnings or [],
        }

    def _check_fail(self, reason, warnings=None):
        return {
            "success": False,
            "reason": str(reason),
            "warnings": warnings or [],
        }

    def _report(
        self,
        success,
        checked,
        failures,
        warnings,
        confidence,
        next_recovery_step,
    ):
        return {
            "type": "verification_result",
            "source": "verifier",
            "success": bool(success),
            "checked": checked,
            "failures": failures,
            "warnings": warnings,
            "confidence": float(confidence),
            "next_recovery_step": next_recovery_step,
            "created_at": datetime.now().isoformat(),
        }

    # =====================================================
    # DIAGNOSTICS
    # =====================================================

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="verifier",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
