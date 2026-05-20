# =========================================================
# FILE: modules/system_controller.py
# JARVIS v3.5 — OS CONTROL LAYER
# =========================================================
#
# CONTRACT:
# - Actual system/OS actions yahin honge.
# - Intent detection nahi.
# - Final response nahi.
# - Memory/brain logic nahi.
# - Executor se command milegi, ye action karega.
#
# Future-safe for:
# apps, volume, power, keyboard, mouse, screen, files.
# =========================================================

import os
import subprocess
import platform


class SystemController:
    VERSION = "3.5-os-control-layer"

    def __init__(self, diagnostics=None):
        self.diagnostics = diagnostics
        self.os_name = platform.system().lower()
        print("\nSYSTEM CONTROLLER READY")

    def _get_volume_interface(self):
        from pycaw.pycaw import AudioUtilities

        device = AudioUtilities.GetSpeakers()
        return device.EndpointVolume

    # =====================================================
    # VOLUME
    # =====================================================

    def volume_up(self):
        self._track("volume_up")
        try:
            volume = self._get_volume_interface()
            current = volume.GetMasterVolumeLevelScalar()
            volume.SetMasterVolumeLevelScalar(min(current + 0.10, 1.0), None)
            return "volume_up_done"
        except Exception as e:
            self._track("volume_up", success=False, error=str(e))
            return f"volume_error:{e}"

    def volume_down(self):
        self._track("volume_down")
        try:
            volume = self._get_volume_interface()
            current = volume.GetMasterVolumeLevelScalar()
            volume.SetMasterVolumeLevelScalar(max(current - 0.10, 0.0), None)
            return "volume_down_done"
        except Exception as e:
            self._track("volume_down", success=False, error=str(e))
            return f"volume_error:{e}"

    def mute(self):
        self._track("mute")
        try:
            volume = self._get_volume_interface()
            volume.SetMute(1, None)
            return "mute_done"
        except Exception as e:
            self._track("mute", success=False, error=str(e))
            return f"mute_error:{e}"

    def unmute(self):
        self._track("unmute")
        try:
            volume = self._get_volume_interface()
            volume.SetMute(0, None)
            return "unmute_done"
        except Exception as e:
            self._track("unmute", success=False, error=str(e))
            return f"unmute_error:{e}"

    def set_volume(self, percent):
        self._track("set_volume")
        try:
            value = int(percent)
            value = max(0, min(value, 100))

            volume = self._get_volume_interface()
            volume.SetMasterVolumeLevelScalar(value / 100, None)

            return f"volume_set:{value}"
        except Exception as e:
            self._track("set_volume", success=False, error=str(e))
            return f"volume_set_error:{e}"

    def get_volume(self):
        self._track("get_volume")
        try:
            volume = self._get_volume_interface()
            current = volume.GetMasterVolumeLevelScalar()
            return int(current * 100)
        except Exception as e:
            self._track("get_volume", success=False, error=str(e))
            return f"volume_get_error:{e}"

    # =====================================================
    # APP CONTROL
    # =====================================================

    def open_app(self, app_name):
        self._track("open_app")

        app = self._normalize(app_name)

        if not app:
            return "open_app_error:missing_app"

        commands = self._known_apps()

        try:
            if app in commands:
                subprocess.Popen(commands[app], shell=True)
                return f"app_opened:{app}"

            subprocess.Popen(app, shell=True)
            return f"app_opened:{app}"

        except Exception as e:
            self._track("open_app", success=False, error=str(e))
            return f"open_app_error:{e}"

    def close_app(self, app_name):
        self._track("close_app")

        app = self._normalize(app_name)

        if not app:
            return "close_app_error:missing_app"

        process = self._process_name(app)

        try:
            if self.os_name == "windows":
                subprocess.run(
                    ["taskkill", "/f", "/im", process],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    shell=False,
                )
                return f"app_closed:{app}"

            subprocess.run(
                ["pkill", "-f", process],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return f"app_closed:{app}"

        except Exception as e:
            self._track("close_app", success=False, error=str(e))
            return f"close_app_error:{e}"

    # backward compatibility
    def open(self, app_name):
        return self.open_app(app_name)

    def close(self, app_name):
        return self.close_app(app_name)

    # =====================================================
    # POWER CONTROL
    # =====================================================

    def shutdown(self):
        self._track("shutdown")
        return "shutdown_requested_safe_mode"

    def restart(self):
        self._track("restart")
        return "restart_requested_safe_mode"

    def sleep(self):
        self._track("sleep")
        try:
            if self.os_name == "windows":
                subprocess.run(
                    ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"],
                    shell=True,
                )
                return "sleep_done"

            return "sleep_not_supported_on_this_os_yet"
        except Exception as e:
            self._track("sleep", success=False, error=str(e))
            return f"sleep_error:{e}"

    # =====================================================
    # FUTURE INPUT CONTROL
    # =====================================================

    def press_key(self, key):
        self._track("press_key")
        try:
            import pyautogui

            pyautogui.press(key)
            return f"key_pressed:{key}"
        except Exception as e:
            self._track("press_key", success=False, error=str(e))
            return f"key_error:{e}"

    def type_text(self, text):
        self._track("type_text")
        try:
            import pyautogui

            pyautogui.write(str(text), interval=0.01)
            return "text_typed"
        except Exception as e:
            self._track("type_text", success=False, error=str(e))
            return f"type_error:{e}"

    def click(self, x=None, y=None):
        self._track("click")
        try:
            import pyautogui

            if x is not None and y is not None:
                pyautogui.click(x=int(x), y=int(y))
            else:
                pyautogui.click()
            return "click_done"
        except Exception as e:
            self._track("click", success=False, error=str(e))
            return f"click_error:{e}"

    # =====================================================
    # HELPERS
    # =====================================================

    def _known_apps(self):
        if self.os_name == "windows":
            return {
                "notepad": "notepad",
                "calculator": "calc",
                "cmd": "cmd",
                "paint": "mspaint",
                "edge": "start msedge",
                "chrome": "start chrome",
                "explorer": "explorer",
                "vscode": "code",
                "vs code": "code",
            }

        return {
            "notepad": "gedit",
            "calculator": "gnome-calculator",
            "chrome": "google-chrome",
            "vscode": "code",
            "vs code": "code",
        }

    def _process_name(self, app):
        if self.os_name == "windows":
            mapping = {
                "notepad": "notepad.exe",
                "calculator": "CalculatorApp.exe",
                "paint": "mspaint.exe",
                "edge": "msedge.exe",
                "chrome": "chrome.exe",
                "vscode": "Code.exe",
                "vs code": "Code.exe",
            }
            return mapping.get(app, app if app.endswith(".exe") else app + ".exe")

        return app

    def _normalize(self, value):
        return " ".join(str(value or "").lower().strip().split())

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="system_controller",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
