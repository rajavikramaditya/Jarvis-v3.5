# =========================================================
# FILE: ai/self_awareness.py
# JARVIS v3.5 — RUNTIME BODY INSPECTOR
# =========================================================

import os
import json
from datetime import datetime


class SelfAwareness:
    VERSION = "3.5-runtime-body-inspector"

    def __init__(
        self, runtime_map_path="data/cache/runtime_map.json", diagnostics=None
    ):
        self.runtime_map_path = runtime_map_path
        self.diagnostics = diagnostics
        print("\nSELF AWARENESS ENGINE READY")

    def answer_self_query(self, packet=None):
        self._track("answer_self_query")

        runtime = self._read_runtime()
        query_type = self._query_type(packet)

        if query_type == "identity_question":
            return self._identity_packet(runtime)

        if query_type == "capability_question":
            return self._capability_packet(runtime)

        if query_type == "failure_question":
            return self._failure_packet(runtime)

        return self._health_packet(runtime)

    def inspect(self):
        self._track("inspect")
        return self._health_packet(self._read_runtime())

    def _read_runtime(self):
        self._track("_read_runtime")

        if not os.path.exists(self.runtime_map_path):
            return {
                "system": {},
                "modules": {},
                "functions": {},
                "failures": [],
                "observations": [],
            }

        try:
            with open(self.runtime_map_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            self._track("_read_runtime", success=False, error=str(e))
            return {
                "system": {},
                "modules": {},
                "functions": {},
                "failures": [],
                "observations": [],
                "read_error": str(e),
            }

    def _health_packet(self, runtime):
        self._track("_health_packet")

        system = runtime.get("system", {}) if isinstance(runtime, dict) else {}
        modules = runtime.get("modules", {}) if isinstance(runtime, dict) else {}
        functions = runtime.get("functions", {}) if isinstance(runtime, dict) else {}
        failures = runtime.get("failures", []) if isinstance(runtime, dict) else []

        active_modules = []
        inactive_modules = []

        for name, data in modules.items():
            if isinstance(data, dict) and data.get("active"):
                active_modules.append(name)
            else:
                inactive_modules.append(name)

        weak_functions = []
        for name, data in functions.items():
            if not isinstance(data, dict):
                continue

            try:
                confidence = int(data.get("confidence", 100))
            except Exception:
                confidence = 100

            if confidence < 50:
                weak_functions.append(
                    {
                        "function": name,
                        "confidence": confidence,
                        "last_used": data.get("last_used"),
                        "failures": data.get("failures", 0),
                    }
                )

        current_issues = []
        resolved_issues = []

        latest_by_function = {}

        for fail in failures:
            if not isinstance(fail, dict):
                continue

            module = fail.get("module", "unknown")
            function = fail.get("function", "unknown")
            function_key = f"{module}.{function}"

            latest_by_function[function_key] = fail

        for function_key, fail in latest_by_function.items():
            fn_data = functions.get(function_key, {})

            if not isinstance(fn_data, dict):
                continue

            last_success = fn_data.get("last_success")
            last_failure = fn_data.get("last_failure")

            issue = {
                "module": fail.get("module", "unknown"),
                "function": fail.get("function", "unknown"),
                "error": fail.get("error", "unknown_error"),
                "time": fail.get("time"),
                "last_success": last_success,
                "last_failure": last_failure,
            }

            if last_success and last_failure:
                if str(last_success) > str(last_failure):
                    resolved_issues.append(issue)
                else:
                    current_issues.append(issue)

            elif last_failure and not last_success:
                current_issues.append(issue)

        status = "healthy"
        if current_issues:
            status = "current_issue"
        elif weak_functions:
            status = "weak_history"
        elif resolved_issues:
            status = "recovered"

        return {
            "type": "self_awareness",
            "source": "self_awareness",
            "success": True,
            "query": "health",
            "report": {
                "status": status,
                "active_count": len(active_modules),
                "active_systems": active_modules,
                "inactive_systems": inactive_modules,
                "failure_count_total": len(failures),
                "current_issues": current_issues,
                "resolved_issues": resolved_issues[-10:],
                "weak_functions": weak_functions,
                "total_calls": system.get("total_function_calls", 0),
                "startup_time": system.get("startup_time"),
                "last_checked": datetime.now().isoformat(),
            },
            "raw_runtime": runtime,
        }

    def _identity_packet(self, runtime):
        self._track("_identity_packet")

        modules = runtime.get("modules", {})
        active_modules = [
            name
            for name, data in modules.items()
            if isinstance(data, dict) and data.get("active")
        ]

        return {
            "type": "self_awareness",
            "source": "self_awareness",
            "success": True,
            "query": "identity",
            "report": {
                "summary": (
                    "Main Jarvis v3.5 modular desktop AI system hun. "
                    f"Abhi {len(active_modules)} core systems active hain."
                ),
                "name": "Jarvis",
                "version": "3.5",
                "active_systems": active_modules,
            },
            "raw_runtime": runtime,
        }

    def _capability_packet(self, runtime):
        self._track("_capability_packet")

        modules = runtime.get("modules", {})
        active = []
        inactive = []

        for name, data in modules.items():
            if isinstance(data, dict) and data.get("active"):
                active.append(name)
            else:
                inactive.append(name)

        return {
            "type": "self_awareness",
            "source": "self_awareness",
            "success": True,
            "query": "capabilities",
            "report": {
                "summary": f"Active systems: {', '.join(active)}.",
                "active_systems": active,
                "inactive_systems": inactive,
            },
            "raw_runtime": runtime,
        }

    def _failure_packet(self, runtime):
        self._track("_failure_packet")

        failures = runtime.get("failures", [])

        if not failures:
            summary = "No recent failures detected."
        else:
            last = failures[-1]
            summary = (
                f"Recent failure: {last.get('module')}."
                f"{last.get('function')} -> {last.get('error')}"
            )

        return {
            "type": "self_awareness",
            "source": "self_awareness",
            "success": True,
            "query": "failures",
            "report": {
                "summary": summary,
                "failure_count": len(failures),
                "failures": failures[-10:],
            },
            "raw_runtime": runtime,
        }

    def _query_type(self, packet):
        if not isinstance(packet, dict):
            return "health"

        query_type = str(packet.get("query_type", "")).lower()
        intent = str(packet.get("intent", "")).lower()

        if query_type == "identity_question" or intent == "self_identity":
            return "identity_question"

        if intent == "capabilities":
            return "capability_question"

        if query_type == "runtime_question" or intent in {
            "ask_status",
            "health",
            "diagnostics",
        }:
            return "health_question"

        if intent in {"failure_report", "problems"}:
            return "failure_question"

        return "health"

    def detect_query(self, packet=None):
        self._track("detect_query")
        return self._query_type(packet)

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="self_awareness",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
