# =========================================================
# FILE: core/services/v4/coding_edit_applier.py
# JARVIS v4 - MINIMAL APPROVED EDIT APPLIER (Phase 12)
# =========================================================
#
# CONTRACT:
# - Applies only whitelisted minimal fixes after explicit approval
# - No broad rewrites or architecture changes
# =========================================================

from pathlib import Path

PHASE12_FIX_MARKER = "CODING_PHASE12_FIXME = True"
PHASE12_FIXED_MARKER = "CODING_PHASE12_FIXME = False"


class MinimalCodingEditApplier:
    SERVICE_NAME = "v4_minimal_coding_edit_applier"

    def can_apply(self, target_path: Path) -> bool:
        if not target_path.is_file():
            return False
        try:
            content = target_path.read_text(encoding="utf-8")
        except OSError:
            return False
        return PHASE12_FIX_MARKER in content

    def apply_minimal_fix(self, target_path: Path) -> dict:
        if not target_path.is_file():
            return {
                "applied": False,
                "reason": "target_file_missing",
                "files_changed": [],
            }

        try:
            original = target_path.read_text(encoding="utf-8")
        except OSError as error:
            return {
                "applied": False,
                "reason": f"read_failed:{error}",
                "files_changed": [],
            }

        if PHASE12_FIX_MARKER not in original:
            return {
                "applied": False,
                "reason": "no_whitelisted_fix_marker",
                "files_changed": [],
            }

        updated = original.replace(PHASE12_FIX_MARKER, PHASE12_FIXED_MARKER, 1)
        if updated == original:
            return {
                "applied": False,
                "reason": "no_change_made",
                "files_changed": [],
            }

        try:
            target_path.write_text(updated, encoding="utf-8")
        except OSError as error:
            return {
                "applied": False,
                "reason": f"write_failed:{error}",
                "files_changed": [],
            }

        return {
            "applied": True,
            "reason": "minimal_whitelisted_fix_applied",
            "files_changed": [str(target_path)],
        }
