# =========================================================
# FILE: core/services/read_action_planner.py
# JARVIS v3.5 - READ ACTION PLANNER FOUNDATION
# =========================================================
#
# CONTRACT:
# - Execution-aware planning bridge from goal input to executable read actions
# - Deterministic operation resolution; no execution, persistence, or runtime
# - Fail closed on unsupported goals and malformed paths
# =========================================================

READ_OPERATIONS = {
    "exists",
    "read_file",
    "list_folder",
}


class ReadActionPlanner:
    SERVICE_NAME = "read_action_planner"

    def plan(self, goal_input) -> dict:
        payload = self._validate_goal_input(goal_input)
        operation = self._resolve_operation(payload["goal"])
        path = self._validate_path(operation, payload["path"])

        return {
            "service": self.SERVICE_NAME,
            "operation": operation,
            "path": path,
            "action_kind": operation,
            "executable": True,
        }

    def _validate_goal_input(self, goal_input) -> dict:
        if not isinstance(goal_input, dict):
            raise ValueError("goal_input_must_be_dict")

        goal = goal_input.get("goal")
        if goal is None or not str(goal).strip():
            raise ValueError("goal_required")

        path = goal_input.get("path", "")
        if path is None:
            path = ""
        if not isinstance(path, str):
            raise ValueError("path_must_be_text")

        return {
            "goal": str(goal).strip(),
            "path": path.strip(),
        }

    def _resolve_operation(self, goal_text: str) -> str:
        operation = goal_text.strip().lower()
        if operation not in READ_OPERATIONS:
            raise ValueError("unsupported_read_goal")
        return operation

    def _validate_path(self, operation: str, path: str) -> str:
        if operation != "list_folder" and not path:
            raise ValueError("path_required")

        if self._path_has_traversal(path):
            raise ValueError("malformed_path")

        return path

    @staticmethod
    def _path_has_traversal(path: str) -> bool:
        normalized = path.replace("\\", "/").strip()
        if not normalized:
            return False
        return ".." in [part for part in normalized.split("/") if part]
