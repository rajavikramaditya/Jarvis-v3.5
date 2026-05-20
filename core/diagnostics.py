# =========================================================
# FILE: core/diagnostics.py
# JARVIS v3.5 — RUNTIME DIAGNOSTIC RECORDER
# =========================================================
#
# CONTRACT:
# - Observe + record only
# - Decision nahi
# - Final response nahi
# - Action execute nahi
# - Self-awareness ke liye runtime truth maintain karega
# =========================================================

import os
import json
from datetime import datetime


class Diagnostics:
    VERSION = "3.5-runtime-diagnostic-recorder"

    def __init__(self, runtime_map_path="data/cache/runtime_map.json"):
        self.runtime_map_path = runtime_map_path
        os.makedirs(os.path.dirname(self.runtime_map_path), exist_ok=True)

        self.runtime = self._load_or_new()
        self.runtime["system"]["startup_time"] = self.runtime["system"].get(
            "startup_time", str(datetime.now())
        )

        self._save()
        print("\nDIAGNOSTIC SYSTEM READY")

    # =====================================================
    # FUNCTION TRACKING
    # =====================================================

    def track_function(
        self,
        module,
        function,
        success=True,
        error=None,
        metadata=None,
    ):
        module = str(module or "unknown")
        function = str(function or "unknown")
        full_name = f"{module}.{function}"
        now = str(datetime.now())

        self.runtime["system"]["total_function_calls"] += 1

        # Module record
        mod = self.runtime["modules"].setdefault(
            module,
            {
                "calls": 0,
                "failures": 0,
                "active": True,
                "last_used": None,
            },
        )

        mod["calls"] += 1
        mod["active"] = True
        mod["last_used"] = now

        # Function record
        fn = self.runtime["functions"].setdefault(
            full_name,
            {
                "calls": 0,
                "successes": 0,
                "failures": 0,
                "last_used": None,
                "last_success": None,
                "last_failure": None,
                "last_error": None,
                "confidence": 100,
            },
        )

        fn["calls"] += 1
        fn["last_used"] = now

        if not success:
            self.runtime["system"]["total_failures"] += 1
            mod["failures"] += 1
            fn["failures"] += 1
            fn["confidence"] = max(0, int(fn.get("confidence", 100)) - 10)
            fn["last_failure"] = now
            fn["last_error"] = str(error)
            self.runtime["failures"].append(
                {
                    "module": module,
                    "function": function,
                    "error": str(error),
                    "metadata": metadata,
                    "time": now,
                }
            )

            self.runtime["failures"] = self.runtime["failures"][-100:]

        else:
            fn["confidence"] = min(100, int(fn.get("confidence", 100)) + 1)
            fn["successes"] = int(fn.get("successes", 0)) + 1
            fn["last_success"] = now
            fn["last_error"] = None
        self._save()

    # =====================================================
    # OBSERVATIONS
    # =====================================================

    def observe(self, text, metadata=None):
        now = str(datetime.now())

        self.runtime["observations"].append(
            {
                "text": str(text),
                "metadata": metadata,
                "time": now,
            }
        )

        self.runtime["observations"] = self.runtime["observations"][-200:]
        self._save()

    # =====================================================
    # MODULE REGISTRATION
    # =====================================================

    def register_module(self, module_name, active=True, metadata=None):
        module_name = str(module_name or "unknown")
        now = str(datetime.now())

        mod = self.runtime["modules"].setdefault(
            module_name,
            {
                "calls": 0,
                "failures": 0,
                "active": bool(active),
                "last_used": now,
            },
        )

        mod["active"] = bool(active)
        mod["last_used"] = now

        if metadata:
            mod["metadata"] = metadata

        self._save()

    def mark_inactive(self, module_name):
        module_name = str(module_name or "unknown")

        mod = self.runtime["modules"].setdefault(
            module_name,
            {
                "calls": 0,
                "failures": 0,
                "active": False,
                "last_used": str(datetime.now()),
            },
        )

        mod["active"] = False
        self._save()

    # =====================================================
    # HEALTH / TEST SNAPSHOT
    # =====================================================

    def snapshot(self):
        return self.runtime

    def self_test(self):
        modules = self.runtime.get("modules", {})
        functions = self.runtime.get("functions", {})
        failures = self.runtime.get("failures", [])

        weak_functions = [
            name
            for name, data in functions.items()
            if int(data.get("confidence", 100)) < 50
        ]

        return {
            "type": "diagnostics_test",
            "success": True,
            "passed": max(len(modules) - len(weak_functions), 0),
            "failed": len(weak_functions),
            "failed_systems": weak_functions,
            "failure_count": len(failures),
        }

    # =====================================================
    # INTERNAL STORAGE
    # =====================================================

    def _load_or_new(self):
        if os.path.exists(self.runtime_map_path):
            try:
                with open(self.runtime_map_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                return self._ensure_schema(data)

            except Exception:
                pass

        return self._new_runtime()

    def _new_runtime(self):
        return {
            "system": {
                "startup_time": str(datetime.now()),
                "total_function_calls": 0,
                "total_failures": 0,
            },
            "modules": {},
            "functions": {},
            "failures": [],
            "observations": [],
        }

    def _ensure_schema(self, data):
        runtime = self._new_runtime()

        if isinstance(data, dict):
            for key in runtime:
                if key in data and isinstance(data[key], type(runtime[key])):
                    runtime[key] = data[key]

        runtime["system"].setdefault("startup_time", str(datetime.now()))
        runtime["system"].setdefault("total_function_calls", 0)
        runtime["system"].setdefault("total_failures", 0)

        return runtime

    def _save(self):
        try:
            with open(self.runtime_map_path, "w", encoding="utf-8") as f:
                json.dump(self.runtime, f, indent=4, ensure_ascii=False)
        except Exception:
            pass
