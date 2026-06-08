# =========================================================
# FILE: core/services/runtime_backup_service.py
# JARVIS v3.5 - RUNTIME BACKUP / EXPORT / RESTORE (Phase 18)
# =========================================================
#
# CONTRACT:
# - Local-file export/import of runtime store, memory, and optional event logs.
# - Dry-run restore validation without writing target files.
# - No cloud services, PostgreSQL, or runtime redesign.
# =========================================================

import hashlib
import json
import shutil
from pathlib import Path

from core.storage.runtime_store_migrations import migrate_state
from core.storage.runtime_store_schema import record_counts


class RuntimeBackupService:
    SERVICE_NAME = "runtime_backup_service"
    BACKUP_VERSION = 1
    MANIFEST_NAME = "backup_manifest.json"

    def export_bundle(
        self,
        export_dir,
        *,
        store_path: str,
        memory_path: str,
        event_log_path: str | None = None,
        extra_paths: dict | None = None,
    ) -> dict:
        export_root = Path(export_dir)
        data_dir = export_root / "data"
        data_dir.mkdir(parents=True, exist_ok=True)

        files = {}
        copied = []

        store_copy = self._copy_required(store_path, data_dir / "runtime_store.json")
        files["runtime_store.json"] = self._file_entry(store_copy)
        copied.append(str(store_copy))

        memory_copy = self._copy_required(memory_path, data_dir / "memory_store.json")
        files["memory_store.json"] = self._file_entry(memory_copy)
        copied.append(str(memory_copy))

        if event_log_path:
            event_source = Path(event_log_path)
            if event_source.exists():
                event_copy = data_dir / "runtime_events.jsonl"
                shutil.copy2(event_source, event_copy)
                files["runtime_events.jsonl"] = self._file_entry(event_copy)
                copied.append(str(event_copy))

        for name, source in (extra_paths or {}).items():
            source_path = Path(source)
            if not source_path.exists():
                continue
            target = data_dir / name
            shutil.copy2(source_path, target)
            files[name] = self._file_entry(target)
            copied.append(str(target))

        store_state, _ = migrate_state(
            json.loads((data_dir / "runtime_store.json").read_text(encoding="utf-8")),
        )
        manifest = {
            "service": self.SERVICE_NAME,
            "backup_version": self.BACKUP_VERSION,
            "files": files,
            "record_counts": record_counts(store_state),
            "export_paths": {
                "data_dir": str(data_dir),
                "manifest": str(export_root / self.MANIFEST_NAME),
            },
        }
        manifest_path = export_root / self.MANIFEST_NAME
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        manifest["copied_files"] = copied
        return manifest

    def validate_restore(self, export_dir) -> dict:
        return self.restore_bundle(
            export_dir,
            store_path="__dry_run__",
            memory_path="__dry_run__",
            dry_run=True,
        )

    def restore_bundle(
        self,
        export_dir,
        *,
        store_path: str,
        memory_path: str,
        event_log_path: str | None = None,
        dry_run: bool = False,
    ) -> dict:
        export_root = Path(export_dir)
        manifest_path = export_root / self.MANIFEST_NAME
        if not manifest_path.exists():
            raise ValueError("backup_manifest_missing")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        files = manifest.get("files")
        if not isinstance(files, dict):
            raise ValueError("backup_manifest_invalid")

        data_dir = export_root / "data"
        validations = []
        for relative_name, entry in files.items():
            source = data_dir / relative_name
            validation = self._validate_file(source, entry)
            validations.append(validation)

        failed = [item for item in validations if not item["valid"]]
        if failed:
            return {
                "service": self.SERVICE_NAME,
                "dry_run": dry_run,
                "restored": False,
                "valid": False,
                "validations": validations,
                "failures": failed,
            }

        if dry_run:
            return {
                "service": self.SERVICE_NAME,
                "dry_run": True,
                "restored": False,
                "valid": True,
                "validations": validations,
                "manifest": {
                    "backup_version": manifest.get("backup_version"),
                    "record_counts": manifest.get("record_counts"),
                },
            }

        restored_paths = {}
        restored_paths["runtime_store"] = str(
            self._restore_file(data_dir / "runtime_store.json", store_path),
        )
        restored_paths["memory_store"] = str(
            self._restore_file(data_dir / "memory_store.json", memory_path),
        )

        if event_log_path and (data_dir / "runtime_events.jsonl").exists():
            restored_paths["runtime_events"] = str(
                self._restore_file(data_dir / "runtime_events.jsonl", event_log_path),
            )

        return {
            "service": self.SERVICE_NAME,
            "dry_run": False,
            "restored": True,
            "valid": True,
            "validations": validations,
            "restored_paths": restored_paths,
            "manifest": {
                "backup_version": manifest.get("backup_version"),
                "record_counts": manifest.get("record_counts"),
            },
        }

    def delete_local_data(
        self,
        *,
        store_path: str,
        memory_path: str,
        marker_path: str | None = None,
        confirm: bool = False,
    ) -> dict:
        if confirm is not True:
            raise ValueError("delete_confirmation_required")

        deleted = []
        for path_value in (store_path, memory_path, marker_path):
            if not path_value:
                continue
            path = Path(path_value)
            if path.exists():
                path.unlink()
                deleted.append(str(path))

        return {
            "service": self.SERVICE_NAME,
            "deleted": deleted,
            "count": len(deleted),
        }

    def _copy_required(self, source_path, target_path: Path) -> Path:
        source = Path(source_path)
        if not source.exists():
            raise ValueError(f"missing_source:{source}")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target_path)
        return target_path

    def _restore_file(self, source: Path, target_path: str) -> Path:
        target = Path(target_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        return target

    def _validate_file(self, source: Path, entry: dict) -> dict:
        result = {
            "path": str(source),
            "valid": False,
            "expected_sha256": entry.get("sha256"),
            "actual_sha256": None,
        }
        if not source.exists():
            result["error"] = "missing_file"
            return result
        actual = self._sha256_file(source)
        result["actual_sha256"] = actual
        if actual != entry.get("sha256"):
            result["error"] = "checksum_mismatch"
            return result
        result["valid"] = True
        return result

    def _file_entry(self, path: Path) -> dict:
        return {
            "path": path.name,
            "sha256": self._sha256_file(path),
            "bytes": path.stat().st_size,
        }

    def _sha256_file(self, path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(8192), b""):
                digest.update(chunk)
        return digest.hexdigest()
