# =========================================================
# FILE: core/executor.py
# JARVIS v3.5 — THIN ACTION DISPATCHER
# =========================================================
#
# CONTRACT:
# - Executor final response writer nahi hai.
# - Executor intent detect nahi karega.
# - Executor user meaning parse nahi karega.
# - Executor memory/brain ka kaam nahi karega.
# - Executor sirf action packet ko correct system/service/plugin
#   tak dispatch karega.
#
# INPUT  = structured cognition packet
# WORK   = action dispatch
# OUTPUT = execution packet
#
# Future routes:
# volume/search/weather/youtube/apps/system/plugins/automation
# =========================================================


class Executor:
    VERSION = "3.5-thin-action-dispatcher"

    def __init__(
        self,
        system_controller=None,
        weather_service=None,
        youtube_service=None,
        google_service=None,
        search_service=None,
        plugins=None,
        diagnostics=None,
    ):
        self.system_controller = system_controller
        self.weather_service = weather_service
        self.youtube_service = youtube_service
        self.google_service = google_service
        self.search_service = search_service
        self.plugins = plugins or {}
        self.diagnostics = diagnostics

        print("\nTHIN EXECUTOR READY")

    # =====================================================
    # MAIN API
    # =====================================================

    def execute(self, packet):
        self._track("execute")

        if not isinstance(packet, dict):
            return self._fail(
                intent="unknown",
                reason="invalid_packet",
                detail="Executor received non-dict packet.",
            )

        intent = str(packet.get("intent", "unknown") or "unknown").lower().strip()

        routes = {
            "volume_up": self._volume_up,
            "volume_down": self._volume_down,
            "mute": self._mute,
            "unmute": self._unmute,
            "open_app": self._open_app,
            "close_app": self._close_app,
            "shutdown": self._shutdown,
            "restart": self._restart,
            "sleep": self._sleep,
            "weather": self._weather,
            "play_youtube": self._youtube,
            "youtube": self._youtube,
            "google_search": self._search,
            "search": self._search,
            "plugin": self._plugin,
            "automation": self._automation,
        }

        handler = routes.get(intent)

        if not handler:
            return self._fail(
                intent=intent,
                reason="unsupported_action_intent",
                detail=f"No executor route for intent: {intent}",
                raw_text=packet.get("raw_text"),
            )

        try:
            return handler(packet)
        except Exception as e:
            self._track("execute", success=False, error=str(e))
            return self._fail(
                intent=intent,
                reason="execution_error",
                detail=str(e),
                raw_text=packet.get("raw_text"),
            )

    # =====================================================
    # SYSTEM / VOLUME ROUTES
    # =====================================================

    def _volume_up(self, packet):
        controller = self._require_controller("volume_up", packet)
        if isinstance(controller, dict):
            return controller

        if hasattr(controller, "volume_up"):
            result = controller.volume_up()
        elif hasattr(controller, "increase_volume"):
            result = controller.increase_volume()
        else:
            return self._fail("volume_up", "missing_controller_method")

        return self._ok("volume_up", result=result or "volume_up_done", packet=packet)

    def _volume_down(self, packet):
        controller = self._require_controller("volume_down", packet)
        if isinstance(controller, dict):
            return controller

        if hasattr(controller, "volume_down"):
            result = controller.volume_down()
        elif hasattr(controller, "decrease_volume"):
            result = controller.decrease_volume()
        else:
            return self._fail("volume_down", "missing_controller_method")

        return self._ok(
            "volume_down", result=result or "volume_down_done", packet=packet
        )

    def _mute(self, packet):
        controller = self._require_controller("mute", packet)
        if isinstance(controller, dict):
            return controller

        if not hasattr(controller, "mute"):
            return self._fail("mute", "missing_controller_method")

        result = controller.mute()
        return self._ok("mute", result=result or "mute_done", packet=packet)

    def _unmute(self, packet):
        controller = self._require_controller("unmute", packet)
        if isinstance(controller, dict):
            return controller

        if not hasattr(controller, "unmute"):
            return self._fail("unmute", "missing_controller_method")

        result = controller.unmute()
        return self._ok("unmute", result=result or "unmute_done", packet=packet)

    def _set_volume(self, packet):
        controller = self._require_controller("set_volume", packet)
        if isinstance(controller, dict):
            return controller

        value = (
            packet.get("value")
            or packet.get("percent")
            or packet.get("target")
            or packet.get("context", {}).get("value")
        )

        if value is None:
            return self._fail("set_volume", "missing_volume_value")

        if not hasattr(controller, "set_volume"):
            return self._fail("set_volume", "missing_controller_method")

        result = controller.set_volume(value)

        return self._ok(
            "set_volume",
            result=result,
            target=value,
            packet=packet,
        )

    def _get_volume(self, packet):
        controller = self._require_controller("get_volume", packet)
        if isinstance(controller, dict):
            return controller

        if not hasattr(controller, "get_volume"):
            return self._fail("get_volume", "missing_controller_method")

        result = controller.get_volume()

        return self._ok(
            "get_volume",
            result=result,
            packet=packet,
        )

    # =====================================================
    # APP ROUTES
    # =====================================================

    def _open_app(self, packet):
        controller = self._require_controller("open_app", packet)
        if isinstance(controller, dict):
            return controller

        target = self._target(packet)

        if not target:
            return self._fail(
                "open_app", "missing_target", raw_text=packet.get("raw_text")
            )

        if hasattr(controller, "open_app"):
            result = controller.open_app(target)
        elif hasattr(controller, "open"):
            result = controller.open(target)
        else:
            return self._fail("open_app", "missing_controller_method")

        return self._ok(
            "open_app", result=result or "open_app_done", target=target, packet=packet
        )

    def _close_app(self, packet):
        controller = self._require_controller("close_app", packet)
        if isinstance(controller, dict):
            return controller

        target = self._target(packet)

        if not target:
            return self._fail(
                "close_app", "missing_target", raw_text=packet.get("raw_text")
            )

        if hasattr(controller, "close_app"):
            result = controller.close_app(target)
        elif hasattr(controller, "close"):
            result = controller.close(target)
        else:
            return self._fail("close_app", "missing_controller_method")

        return self._ok(
            "close_app", result=result or "close_app_done", target=target, packet=packet
        )

    # =====================================================
    # POWER ROUTES
    # =====================================================

    def _shutdown(self, packet):
        controller = self._require_controller("shutdown", packet)
        if isinstance(controller, dict):
            return controller

        if hasattr(controller, "shutdown"):
            result = controller.shutdown()
            return self._ok(
                "shutdown", result=result or "shutdown_requested", packet=packet
            )

        return self._fail("shutdown", "missing_controller_method")

    def _restart(self, packet):
        controller = self._require_controller("restart", packet)
        if isinstance(controller, dict):
            return controller

        if hasattr(controller, "restart"):
            result = controller.restart()
            return self._ok(
                "restart", result=result or "restart_requested", packet=packet
            )

        return self._fail("restart", "missing_controller_method")

    def _sleep(self, packet):
        controller = self._require_controller("sleep", packet)
        if isinstance(controller, dict):
            return controller

        if hasattr(controller, "sleep"):
            result = controller.sleep()
            return self._ok("sleep", result=result or "sleep_requested", packet=packet)

        return self._fail("sleep", "missing_controller_method")

    # =====================================================
    # SERVICE ROUTES
    # =====================================================

    def _weather(self, packet):
        if not self.weather_service:
            return self._fail(
                "weather",
                "weather_service_not_connected",
                raw_text=packet.get("raw_text"),
            )

        location = (
            packet.get("target")
            or packet.get("location")
            or packet.get("context", {}).get("location")
        )

        if hasattr(self.weather_service, "get_weather"):
            result = self.weather_service.get_weather(location=location)
        elif hasattr(self.weather_service, "fetch"):
            result = self.weather_service.fetch(location=location)
        else:
            return self._fail("weather", "missing_service_method")

        return self._ok("weather", result=result, target=location, packet=packet)

    def _youtube(self, packet):
        if not self.youtube_service:
            return self._fail(
                "play_youtube",
                "youtube_service_not_connected",
                raw_text=packet.get("raw_text"),
            )

        query = self._query(packet)

        if not query:
            return self._fail(
                "play_youtube", "missing_query", raw_text=packet.get("raw_text")
            )

        if hasattr(self.youtube_service, "play"):
            result = self.youtube_service.play(query)
        elif hasattr(self.youtube_service, "search_and_play"):
            result = self.youtube_service.search_and_play(query)
        elif hasattr(self.youtube_service, "search"):
            result = self.youtube_service.search(query)
        else:
            return self._fail("play_youtube", "missing_service_method")

        return self._ok("play_youtube", result=result, target=query, packet=packet)

    def _search(self, packet):
        service = self.search_service or self.google_service

        if not service:
            return self._fail(
                "search",
                "search_service_not_connected",
                raw_text=packet.get("raw_text"),
            )

        query = self._query(packet)

        if not query:
            return self._fail(
                "search", "missing_query", raw_text=packet.get("raw_text")
            )

        if hasattr(service, "search"):
            result = service.search(query)
        elif hasattr(service, "google_search"):
            result = service.google_search(query)
        else:
            return self._fail("search", "missing_service_method")

        return self._ok("search", result=result, target=query, packet=packet)

    # =====================================================
    # PLUGIN / AUTOMATION ROUTES
    # =====================================================

    def _plugin(self, packet):
        plugin_name = packet.get("plugin") or packet.get("target")

        if not plugin_name:
            return self._fail("plugin", "missing_plugin_name")

        plugin = self.plugins.get(plugin_name)

        if not plugin:
            return self._fail("plugin", "plugin_not_connected", target=plugin_name)

        if not hasattr(plugin, "run"):
            return self._fail("plugin", "missing_plugin_run_method", target=plugin_name)

        result = plugin.run(packet)
        return self._ok("plugin", result=result, target=plugin_name, packet=packet)

    def _automation(self, packet):
        automation = self.plugins.get("automation")

        if not automation:
            return self._fail("automation", "automation_plugin_not_connected")

        if not hasattr(automation, "run"):
            return self._fail("automation", "missing_automation_run_method")

        result = automation.run(packet)
        return self._ok("automation", result=result, packet=packet)

    # =====================================================
    # HELPERS
    # =====================================================

    def _require_controller(self, intent, packet):
        if not self.system_controller:
            return self._fail(
                intent=intent,
                reason="system_controller_not_connected",
                raw_text=packet.get("raw_text"),
            )
        return self.system_controller

    def _target(self, packet):
        target = (
            packet.get("target")
            or packet.get("app")
            or packet.get("object")
            or packet.get("context", {}).get("target")
            or packet.get("context", {}).get("app")
        )

        if target:
            return str(target).strip()

        return None

    def _query(self, packet):
        query = (
            packet.get("query")
            or packet.get("target")
            or packet.get("search_query")
            or packet.get("context", {}).get("query")
        )

        if query:
            return str(query).strip()

        return None

    def _ok(self, intent, result=None, target=None, packet=None):
        return {
            "type": "execution",
            "source": "executor",
            "success": True,
            "intent": intent,
            "target": target,
            "result": result,
            "raw_text": packet.get("raw_text") if isinstance(packet, dict) else None,
            "needs_final_selection": True,
        }

    def _fail(self, intent, reason, detail=None, target=None, raw_text=None):
        return {
            "type": "execution",
            "source": "executor",
            "success": False,
            "intent": intent,
            "target": target,
            "reason": reason,
            "detail": detail,
            "raw_text": raw_text,
            "needs_final_selection": True,
        }

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="executor",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
