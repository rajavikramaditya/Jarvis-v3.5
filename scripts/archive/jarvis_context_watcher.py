# Archived dev utility (not part of v3.5 operator workflow).
# Scans Python files and writes markdown summaries under .jarvis_context/ (gitignored).
from __future__ import annotations
import ast
import hashlib
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CTX = ROOT / ".jarvis_context"
IGNORE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    "node_modules",
    ".continue",
}
MAX_CHANGED = 20
MAX_SUMMARY_LINES = 100


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def should_skip(path: Path) -> bool:
    return any(part in IGNORE_DIRS for part in path.parts)


def parse_python_file(path: Path) -> dict:
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    info = {
        "path": rel,
        "hash": sha256(path),
        "modified": datetime.fromtimestamp(path.stat().st_mtime).isoformat(
            timespec="seconds"
        ),
        "imports": [],
        "classes": [],
        "functions": [],
    }
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
    except Exception as e:
        info["parse_error"] = str(e)
        return info
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            info["imports"].extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                info["imports"].append(node.module)
        elif isinstance(node, ast.ClassDef):
            info["classes"].append(node.name)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            info["functions"].append(node.name)
    info["imports"] = sorted(set(info["imports"]))[:30]
    info["classes"] = sorted(set(info["classes"]))[:30]
    info["functions"] = sorted(set(info["functions"]))[:50]
    return info


def scan_project() -> dict:
    files = []
    for path in ROOT.rglob("*.py"):
        if should_skip(path):
            continue
        files.append(parse_python_file(path))
    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "root": str(ROOT),
        "file_count": len(files),
        "files": sorted(files, key=lambda x: x["path"]),
    }


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def detect_changes(previous: dict, current: dict) -> list[dict]:
    old = {f["path"]: f for f in previous.get("files", [])}
    new = {f["path"]: f for f in current.get("files", [])}
    changes = []
    for path, info in new.items():
        if path not in old:
            changes.append({"type": "added", "path": path})
        elif old[path].get("hash") != info.get("hash"):
            changes.append({"type": "modified", "path": path})
    for path in old:
        if path not in new:
            changes.append({"type": "deleted", "path": path})
    return changes[-MAX_CHANGED:]


def write_project_map(snapshot: dict) -> None:
    lines = [
        "# JARVIS Project Map",
        "",
        f"Generated: {snapshot['generated_at']}",
        f"Python files: {snapshot['file_count']}",
        "",
    ]
    for f in snapshot["files"]:
        lines.append(f"## {f['path']}")
        if f.get("classes"):
            lines.append("Classes: " + ", ".join(f["classes"][:10]))
        if f.get("functions"):
            lines.append("Functions: " + ", ".join(f["functions"][:15]))
        if f.get("imports"):
            lines.append("Imports: " + ", ".join(f["imports"][:10]))
        if f.get("parse_error"):
            lines.append("Parse error: " + f["parse_error"])
        lines.append("")
    (CTX / "project_map.md").write_text("\n".join(lines), encoding="utf-8")


def write_project_summary(snapshot: dict) -> None:
    files = snapshot["files"]
    priority_keywords = [
        "orchestrator",
        "cognitive",
        "understanding",
        "reasoning",
        "memory",
        "tester",
        "conversation",
        "planner",
        "knowledge",
    ]
    important = [
        f for f in files if any(k in f["path"].lower() for k in priority_keywords)
    ]
    if not important:
        important = files[:25]
    lines = [
        "# JARVIS Compressed Project Summary",
        "",
        f"Generated: {snapshot['generated_at']}",
        f"Python files scanned: {snapshot['file_count']}",
        "",
        "## Important Modules",
    ]
    for f in important[:30]:
        line = f"- `{f['path']}`"
        details = []
        if f.get("classes"):
            details.append("classes: " + ", ".join(f["classes"][:3]))
        if f.get("functions"):
            details.append("functions: " + ", ".join(f["functions"][:5]))
        if details:
            line += " — " + " | ".join(details)
        lines.append(line)
    lines = lines[:MAX_SUMMARY_LINES]
    (CTX / "project_summary.md").write_text("\n".join(lines), encoding="utf-8")


def write_changed_files(changes: list[dict]) -> None:
    lines = [
        "# Recently Changed Files",
        "",
        f"Generated: {datetime.now().isoformat(timespec='seconds')}",
        "",
    ]
    if not changes:
        lines.append("No changed Python files detected since previous snapshot.")
    else:
        for c in changes:
            lines.append(f"- {c['type']}: `{c['path']}`")
    (CTX / "changed_files.md").write_text("\n".join(lines), encoding="utf-8")


def write_active_modules(snapshot: dict, changes: list[dict]) -> None:
    by_path = {f["path"]: f for f in snapshot["files"]}
    lines = [
        "# Active Modules",
        "",
        "These are the modules most likely relevant to the current work.",
        "",
    ]
    active_paths = [c["path"] for c in changes if c["type"] != "deleted"]
    if not active_paths:
        lines.append("No active changed modules. Use project_summary.md first.")
    else:
        for path in active_paths:
            f = by_path.get(path)
            lines.append(f"## `{path}`")
            if not f:
                lines.append("File missing from current snapshot.")
                lines.append("")
                continue
            if f.get("classes"):
                lines.append("Classes: " + ", ".join(f["classes"][:10]))
            if f.get("functions"):
                lines.append("Functions: " + ", ".join(f["functions"][:15]))
            if f.get("imports"):
                lines.append("Imports: " + ", ".join(f["imports"][:10]))
            lines.append("")
    (CTX / "active_modules.md").write_text("\n".join(lines), encoding="utf-8")


def ensure_current_issue() -> None:
    path = CTX / "current_issue.md"
    if not path.exists():
        path.write_text(
            "# Current Issue\n\n"
            "No active issue recorded yet.\n\n"
            "When debugging, write the current target problem here in 3-8 lines.\n",
            encoding="utf-8",
        )


def main() -> None:
    CTX.mkdir(exist_ok=True)
    previous_path = CTX / "current_snapshot.json"
    previous = load_json(previous_path)
    current = scan_project()
    changes = detect_changes(previous, current)
    if previous_path.exists():
        (CTX / "previous_snapshot.json").write_text(
            json.dumps(previous, indent=2),
            encoding="utf-8",
        )
    previous_path.write_text(json.dumps(current, indent=2), encoding="utf-8")
    write_project_map(current)
    write_project_summary(current)
    write_changed_files(changes)
    write_active_modules(current, changes)
    ensure_current_issue()
    print("JARVIS context watcher updated.")
    print(f"Files scanned: {current['file_count']}")
    print(f"Changes detected: {len(changes)}")
    print("Generated:")
    print("- .jarvis_context/project_summary.md")
    print("- .jarvis_context/active_modules.md")
    print("- .jarvis_context/current_issue.md")
    print("- .jarvis_context/changed_files.md")
    print("- .jarvis_context/project_map.md")


if __name__ == "__main__":
    main()
