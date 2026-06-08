# Test-only read-only file tool for LegacyToolAdapter boundary tests.

import os
from datetime import datetime


class ReadOnlyFileTool:
    def __init__(self, workspace_root):
        self.workspace_root = workspace_root
        os.makedirs(self.workspace_root, exist_ok=True)

    def exists(self, path):
        safe_path = self._safe_path(path)
        return self._packet(
            success=True,
            operation="exists",
            path=safe_path,
            data={"exists": os.path.exists(safe_path)},
        )

    def read_file(self, path):
        safe_path = self._safe_path(path)
        if not os.path.exists(safe_path):
            return self._packet(
                success=False,
                operation="read_file",
                path=safe_path,
                reason="file_not_found",
            )
        with open(safe_path, "r", encoding="utf-8") as handle:
            content = handle.read()
        return self._packet(
            success=True,
            operation="read_file",
            path=safe_path,
            data={"content": content},
        )

    def list_folder(self, path=""):
        safe_path = self._safe_path(path)
        if not os.path.isdir(safe_path):
            return self._packet(
                success=False,
                operation="list_folder",
                path=safe_path,
                reason="folder_not_found",
            )
        items = sorted(os.listdir(safe_path))
        return self._packet(
            success=True,
            operation="list_folder",
            path=safe_path,
            data={"items": items},
        )

    def _safe_path(self, path):
        relative = str(path or "").strip() or "."
        return os.path.normpath(os.path.join(self.workspace_root, relative))

    def _packet(self, success, operation, path, reason=None, data=None):
        return {
            "type": "file_operation",
            "source": "read_only_file_tool",
            "success": bool(success),
            "operation": operation,
            "path": path,
            "reason": reason,
            "data": data or {},
            "created_at": datetime.now().isoformat(),
        }
