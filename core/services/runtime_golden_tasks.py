# =========================================================
# FILE: core/services/runtime_golden_tasks.py
# JARVIS v3.5 - GOLDEN TASK SET (Phase 13)
# =========================================================
#
# CONTRACT:
# - Deterministic protected regression tasks with explicit expected baselines.
# - No LLM evaluation; compare runtime outcome metrics only.
# =========================================================

GOLDEN_TASKS = (
    {
        "task_id": "golden-read-success",
        "goal_input": {"goal": "read_file", "path": "golden_sample.txt"},
        "setup": {"files": {"golden_sample.txt": "golden-body"}},
        "expected": {
            "completed": True,
            "verified": True,
            "outcome": "success",
            "learning_processed": True,
        },
        "protected": True,
    },
    {
        "task_id": "golden-read-missing",
        "goal_input": {"goal": "read_file", "path": "golden_missing.txt"},
        "setup": {"files": {}},
        "expected": {
            "completed": False,
            "verified": False,
            "outcome": "failure",
            "run_status": "failed",
            "learning_processed": True,
        },
        "protected": True,
    },
)


def list_golden_tasks(*, protected_only=False) -> list:
    tasks = [dict(task) for task in GOLDEN_TASKS]
    if protected_only:
        return [task for task in tasks if task.get("protected") is True]
    return tasks
