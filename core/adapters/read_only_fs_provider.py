# =========================================================
# FILE: core/adapters/read_only_fs_provider.py
# JARVIS v3.5 - REAL READ-ONLY FILESYSTEM PROVIDER
# =========================================================
#
# CONTRACT:
# - Concrete read-only filesystem provider adapter only
# - Supports exists, read_file, list_folder within base_dir
# - No writes, deletes, shell, code execution, network, or runtime integration
# =========================================================

from pathlib import Path

READ_OPERATIONS = {
    "exists",
    "read_file",
    "list_folder",
}

BLOCKED_OPERATIONS = {
    "write_file",
    "delete_file",
    "shell_exec",
    "code_run",
    "create_folder",
    "update_file",
    "append_file",
    "remove_folder",
    "shell",
    "run_command",
    "fetch",
    "http_get",
    "http_post",
    "network",
    "download",
    "upload",
}


class ReadOnlyFsProvider:
    PROVIDER_NAME = "read_only_fs"

    def __init__(self, base_dir):
        if not isinstance(base_dir, (str, Path)) or not str(base_dir).strip():
            raise ValueError("base_dir_required")

        resolved = Path(base_dir).expanduser().resolve(strict=False)
        if not resolved.is_dir():
            raise ValueError("base_dir_must_be_directory")

        self.base_dir = resolved

    def invoke(self, call: dict) -> dict:
        if not isinstance(call, dict):
            return self._blocked("invalid_call", operation="unknown")

        operation = call.get("operation")
        if not isinstance(operation, str) or not operation.strip():
            return self._blocked("missing_operation", operation="unknown")

        operation = operation.strip()
        if operation in BLOCKED_OPERATIONS:
            return self._blocked("operation_blocked", operation=operation)

        if operation not in READ_OPERATIONS:
            return self._blocked("unknown_operation", operation=operation)

        path_value = call.get("path", "")
        if path_value is None:
            path_value = ""

        if not isinstance(path_value, str):
            return self._blocked("path_must_be_text", operation=operation)

        path_check = self._resolve_safe_path(path_value)
        if not path_check["allowed"]:
            return self._blocked(
                path_check["reason"],
                operation=operation,
                path=path_value,
            )

        target = path_check["resolved_path"]
        if operation == "exists":
            return self._executed(
                operation=operation,
                path=path_value,
                data={"exists": target.exists()},
            )

        if operation == "read_file":
            if not target.is_file():
                return self._blocked(
                    "file_not_found",
                    operation=operation,
                    path=path_value,
                )

            try:
                content = target.read_text(encoding="utf-8")
            except OSError as exc:
                return self._blocked(
                    "read_failed",
                    operation=operation,
                    path=path_value,
                    detail=str(exc),
                )

            return self._executed(
                operation=operation,
                path=path_value,
                data={
                    "content": content,
                    "bytes": len(content.encode("utf-8")),
                },
            )

        if operation == "list_folder":
            if not target.exists():
                return self._blocked(
                    "folder_not_found",
                    operation=operation,
                    path=path_value,
                )

            if not target.is_dir():
                return self._blocked(
                    "path_not_directory",
                    operation=operation,
                    path=path_value,
                )

            items = []
            for entry in sorted(target.iterdir(), key=lambda item: item.name.lower()):
                items.append(
                    {
                        "name": entry.name,
                        "kind": "directory" if entry.is_dir() else "file",
                    },
                )

            return self._executed(
                operation=operation,
                path=path_value,
                data={"items": items},
            )

        return self._blocked("unknown_operation", operation=operation)

    def describe(self) -> dict:
        return {
            "provider": self.PROVIDER_NAME,
            "adapter": "ReadOnlyFsProvider",
            "base_dir": str(self.base_dir),
            "read_only": True,
            "operations": [
                {
                    "name": "jarvis.fs.exists",
                    "operation": "exists",
                    "risk_level": "read",
                },
                {
                    "name": "jarvis.fs.read_file",
                    "operation": "read_file",
                    "risk_level": "read",
                },
                {
                    "name": "jarvis.fs.list_folder",
                    "operation": "list_folder",
                    "risk_level": "read",
                },
            ],
        }

    def describe_tools(self, scope=None):
        return list(self.describe()["operations"])

    def _resolve_safe_path(self, raw_path: str) -> dict:
        normalized = raw_path.replace("\\", "/").strip()
        if normalized == ".":
            normalized = ""

        if ".." in [part for part in normalized.split("/") if part]:
            return {"allowed": False, "reason": "path_traversal_blocked"}

        candidate = Path(normalized) if normalized else Path(".")

        if candidate.is_absolute():
            resolved = candidate.resolve(strict=False)
        else:
            resolved = (self.base_dir / candidate).resolve(strict=False)

        if not self._is_under_base(resolved):
            return {"allowed": False, "reason": "path_outside_base_dir"}

        return {
            "allowed": True,
            "reason": "path_allowed",
            "resolved_path": resolved,
        }

    def _is_under_base(self, path: Path) -> bool:
        base = self.base_dir.resolve()
        try:
            path.resolve().relative_to(base)
            return True
        except ValueError:
            return False

    def _blocked(self, reason, operation, path=None, detail=None):
        payload = {
            "provider": self.PROVIDER_NAME,
            "operation": operation,
            "status": "blocked",
            "allowed": False,
            "executed": False,
            "reason": reason,
            "path": path,
            "data": {},
        }
        if detail is not None:
            payload["detail"] = detail
        return payload

    def _executed(self, operation, path, data):
        return {
            "provider": self.PROVIDER_NAME,
            "operation": operation,
            "status": "executed",
            "allowed": True,
            "executed": True,
            "reason": "read_allowed",
            "path": path,
            "data": data,
        }
