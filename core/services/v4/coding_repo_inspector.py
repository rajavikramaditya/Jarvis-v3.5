# =========================================================
# FILE: core/services/v4/coding_repo_inspector.py
# JARVIS v4 - READ-ONLY REPO INSPECTION (Phase 12)
# =========================================================
#
# CONTRACT:
# - Read-only inspection of project rules/status evidence
# - No writes, memory updates, or tool execution
# =========================================================

from pathlib import Path

RULE_FILES = (
    "PROJECT_STATUS.md",
    "AGENTS.md",
    "docs/master/JARVIS_MASTER_ROADMAP.md",
    "docs/master/JARVIS_MASTER_BLUEPRINT.md",
)


class CodingRepoInspector:
    SERVICE_NAME = "v4_coding_repo_inspector"

    def __init__(self, repo_root: str | Path | None = None):
        root = Path(repo_root or ".").resolve()
        if not root.is_dir():
            raise ValueError("repo_root_must_be_directory")
        self.repo_root = root

    def inspect_rules_and_status(self) -> dict:
        inspected = []
        evidence_lines = []
        missing = []

        for relative in RULE_FILES:
            path = self.repo_root / relative
            inspected.append(relative)
            if not path.is_file():
                missing.append(relative)
                evidence_lines.append(f"{relative}: MISSING")
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except OSError as error:
                evidence_lines.append(f"{relative}: UNREADABLE ({error})")
                continue
            lines = len(text.splitlines())
            checkpoint_hint = _extract_checkpoint_hint(relative, text)
            evidence_lines.append(
                f"{relative}: present ({lines} lines)"
                + (f"; checkpoint={checkpoint_hint}" if checkpoint_hint else "")
            )

        summary = "; ".join(evidence_lines)
        if missing:
            summary = summary + "; missing=" + ", ".join(missing)

        return {
            "files_inspected": inspected,
            "repo_evidence_summary": summary,
            "missing_files": missing,
        }


def _extract_checkpoint_hint(relative: str, text: str) -> str | None:
    if relative != "PROJECT_STATUS.md":
        return None
    for line in text.splitlines()[:120]:
        if "Checkpoint ID:" in line and "v4 Phase" in line:
            return line.split("Checkpoint ID:", 1)[1].strip()
    return None
