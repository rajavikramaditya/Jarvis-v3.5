# =========================================================
# FILE: core/capability_registry.py
# JARVIS v3.5 — CAPABILITY REGISTRY
# =========================================================
#
# CONTRACT:
# - Final user response nahi
# - Execution nahi
# - Tool discovery only
# - Planner/orchestrator isse capability truth puchenge
# - Fake availability report nahi
# =========================================================

from datetime import datetime


class CapabilityRegistry:
    VERSION = "3.5-capability-registry"

    def __init__(self, diagnostics=None):
        self.diagnostics = diagnostics
        self._capabilities = {}
        self._register_builtin()
        print("\nCAPABILITY REGISTRY READY")

    # =====================================================
    # PUBLIC API
    # =====================================================

    def list_all(self):
        self._track("list_all")
        return list(self._capabilities.values())

    def get(self, name):
        self._track("get")
        return self._capabilities.get(name)

    def exists(self, name):
        self._track("exists")
        return name in self._capabilities

    def find_by_domain(self, domain):
        self._track("find_by_domain")

        return [
            cap for cap in self._capabilities.values() if cap.get("domain") == domain
        ]

    def best_for(self, domain, offline_only=False):
        self._track("best_for")

        candidates = self.find_by_domain(domain)

        if offline_only:
            candidates = [c for c in candidates if c.get("offline")]

        if not candidates:
            return None

        candidates.sort(
            key=lambda x: (
                x.get("confidence", 0.0),
                x.get("last_success") is not None,
            ),
            reverse=True,
        )

        return candidates[0]

    def register(self, capability):
        self._track("register")

        required = {
            "name",
            "module",
            "domain",
            "offline",
            "requires",
            "inputs",
            "outputs",
            "confidence",
        }

        missing = required - set(capability.keys())

        if missing:
            return {
                "type": "capability_registry",
                "success": False,
                "reason": f"missing_fields:{missing}",
            }

        name = capability["name"]

        self._capabilities[name] = capability

        return {
            "type": "capability_registry",
            "success": True,
            "registered": name,
        }

    def health_snapshot(self):
        self._track("health_snapshot")

        return {
            "type": "capability_registry",
            "success": True,
            "total": len(self._capabilities),
            "offline": len(
                [c for c in self._capabilities.values() if c.get("offline")]
            ),
            "online": len(
                [c for c in self._capabilities.values() if not c.get("offline")]
            ),
        }

    # =====================================================
    # BUILTIN CAPABILITIES
    # =====================================================

    def _register_builtin(self):
        builtins = [
            {
                "name": "system_volume_control",
                "module": "core.executor",
                "domain": "system_action",
                "offline": True,
                "requires": ["os_audio"],
                "inputs": ["intent"],
                "outputs": ["execution_packet"],
                "confidence": 0.90,
                "last_success": None,
            },
            {
                "name": "memory_recall",
                "module": "modules.memory_system",
                "domain": "memory",
                "offline": True,
                "requires": ["sqlite"],
                "inputs": ["query", "memory_type"],
                "outputs": ["memory_candidate"],
                "confidence": 0.85,
                "last_success": None,
            },
            {
                "name": "runtime_diagnostics",
                "module": "core.self_awareness",
                "domain": "runtime",
                "offline": True,
                "requires": ["diagnostics"],
                "inputs": ["inspection_request"],
                "outputs": ["self_awareness_packet"],
                "confidence": 0.90,
                "last_success": None,
            },
            {
                "name": "system_testing",
                "module": "core.system_tester",
                "domain": "diagnostics",
                "offline": True,
                "requires": ["module_registry"],
                "inputs": ["test_request"],
                "outputs": ["system_test_packet"],
                "confidence": 0.95,
                "last_success": None,
            },
        ]

        for cap in builtins:
            self._capabilities[cap["name"]] = cap

    # =====================================================
    # DIAGNOSTICS
    # =====================================================

    def mark_success(self, name):
        self._track("mark_success")

        if name in self._capabilities:
            self._capabilities[name]["last_success"] = datetime.now().isoformat()

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="capability_registry",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
