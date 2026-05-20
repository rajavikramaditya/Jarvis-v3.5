# =========================================================
# FILE: plugins/file_plugin.py
# JARVIS v3.5 — SAFE FILE OPERATION PLUGIN
# =========================================================
#
# CONTRACT:
# - Final user response nahi
# - Planning nahi
# - Code generation nahi
# - Sirf safe file/folder operations
# - No overwrite unless explicitly allowed
# - Har result structured packet me return karega
# =========================================================

import os
from datetime import datetime


class FilePlugin:
    VERSION = "3.5-safe-file-plugin"

    def __init__(self, diagnostics=None, workspace_root="projects"):
        self.diagnostics = diagnostics
        self.workspace_root = workspace_root
        os.makedirs(self.workspace_root, exist_ok=True)
        print("\nFILE PLUGIN READY")

    def create_folder(self, path, allow_existing=True):
        self._track("create_folder")

        safe_path = self._safe_path(path)

        if os.path.exists(safe_path) and not allow_existing:
            return self._packet(
                success=False,
                operation="create_folder",
                path=safe_path,
                reason="folder_already_exists",
            )

        try:
            os.makedirs(safe_path, exist_ok=allow_existing)
            return self._packet(
                success=True,
                operation="create_folder",
                path=safe_path,
            )
        except Exception as e:
            self._track("create_folder", success=False, error=str(e))
            return self._packet(
                success=False,
                operation="create_folder",
                path=safe_path,
                reason=str(e),
            )

    def write_file(self, path, content, overwrite=False):
        self._track("write_file")

        safe_path = self._safe_path(path)

        if os.path.exists(safe_path) and not overwrite:
            return self._packet(
                success=False,
                operation="write_file",
                path=safe_path,
                reason="file_exists_overwrite_not_allowed",
            )

        try:
            parent = os.path.dirname(safe_path)
            if parent:
                os.makedirs(parent, exist_ok=True)

            with open(safe_path, "w", encoding="utf-8") as f:
                f.write(str(content or ""))

            return self._packet(
                success=True,
                operation="write_file",
                path=safe_path,
                data={
                    "bytes_written": os.path.getsize(safe_path),
                    "overwrite": bool(overwrite),
                },
            )
        except Exception as e:
            self._track("write_file", success=False, error=str(e))
            return self._packet(
                success=False,
                operation="write_file",
                path=safe_path,
                reason=str(e),
            )

    def read_file(self, path):
        self._track("read_file")

        safe_path = self._safe_path(path)

        if not os.path.exists(safe_path):
            return self._packet(
                success=False,
                operation="read_file",
                path=safe_path,
                reason="file_not_found",
            )

        try:
            with open(safe_path, "r", encoding="utf-8") as f:
                content = f.read()

            return self._packet(
                success=True,
                operation="read_file",
                path=safe_path,
                data={"content": content},
            )
        except Exception as e:
            self._track("read_file", success=False, error=str(e))
            return self._packet(
                success=False,
                operation="read_file",
                path=safe_path,
                reason=str(e),
            )

    def exists(self, path):
        self._track("exists")

        safe_path = self._safe_path(path)

        return self._packet(
            success=True,
            operation="exists",
            path=safe_path,
            data={"exists": os.path.exists(safe_path)},
        )

    def list_folder(self, path=""):
        self._track("list_folder")

        safe_path = self._safe_path(path)

        if not os.path.isdir(safe_path):
            return self._packet(
                success=False,
                operation="list_folder",
                path=safe_path,
                reason="folder_not_found",
            )

        return self._packet(
            success=True,
            operation="list_folder",
            path=safe_path,
            data={"items": os.listdir(safe_path)},
        )

    # =====================================================
    # SAFETY
    # =====================================================

    def _safe_path(self, path):
        raw = str(path or "").strip()

        if not raw:
            raw = self.workspace_root

        joined = os.path.abspath(os.path.join(self.workspace_root, raw))
        root = os.path.abspath(self.workspace_root)

        if not joined.startswith(root):
            raise ValueError("unsafe_path_outside_workspace")

        return joined

    def _packet(self, success, operation, path, reason=None, data=None):
        return {
            "type": "file_operation",
            "source": "file_plugin",
            "success": bool(success),
            "operation": operation,
            "path": path,
            "reason": reason,
            "data": data or {},
            "created_at": datetime.now().isoformat(),
        }

    def _track(self, function, success=True, error=None):
        if not self.diagnostics:
            return

        try:
            self.diagnostics.track_function(
                module="file_plugin",
                function=function,
                success=success,
                error=error,
            )
        except Exception:
            pass
