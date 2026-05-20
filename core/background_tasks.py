# =========================================================
# FILE: core/background_tasks.py
# JARVIS v3.5 — BACKGROUND OBSERVER
# =========================================================
#
# CONTRACT:
# - Observe only
# - Direct user reply nahi
# - Direct voice output nahi
# - Final output cognitive_selector karega
# - Future curiosity/desire signals yahin queue honge
# =========================================================

import time
import psutil


class BackgroundTasks:
    VERSION = "3.5-background-observer"

    def __init__(self, diagnostics=None):
        self.diagnostics = diagnostics
        self.alerts = []
        self.enabled = True

        self.cpu_limit = 90
        self.ram_limit = 90

        print("\nBACKGROUND OBSERVER READY")

    def tick(self):
        if not self.enabled:
            return

        self.monitor_system()

    def monitor_system(self):
        self._track("monitor_system")

        try:
            cpu = psutil.cpu_percent(interval=0.1)
            ram = psutil.virtual_memory().percent

            if cpu >= self.cpu_limit:
                self._add_alert(
                    level="warning",
                    category="cpu",
                    message=f"High CPU usage detected: {cpu}%",
                )

            if ram >= self.ram_limit:
                self._add_alert(
                    level="warning",
                    category="ram",
                    message=f"High RAM usage detected: {ram}%",
                )

        except Exception as e:
            self._track("monitor_system", success=False, error=str(e))

    def get_alerts(self):
        alerts = list(self.alerts)
        self.alerts.clear()
        return alerts

    def has_alerts(self):
        return len(self.alerts) > 0

    def _add_alert(self, level, category, message):
        alert = {
            "type": "background_alert",
            "source": "background_tasks",
            "success": True,
            "level": level,
            "category": category,
            "message": message,
            "time": time.time(),
            "needs_final_selection": True,
        }

        self.alerts.append(alert)
        self.alerts = self.alerts[-20:]

        if self.diagnostics:
            self.diagnostics.observe(
                text=f"Background alert: {message}",
                metadata=alert,
            )

    def curiosity_signal(self):
        return {
            "type": "curiosity_signal",
            "source": "background_tasks",
            "success": False,
            "reason": "curiosity_engine_not_enabled_yet",
        }

    def self_desire_signal(self):
        return {
            "type": "self_desire_signal",
            "source": "background_tasks",
            "success": False,
            "reason": "self_desire_engine_not_enabled_yet",
        }

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="background_tasks",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
