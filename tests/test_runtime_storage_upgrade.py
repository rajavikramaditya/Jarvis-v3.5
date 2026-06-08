# =========================================================
# FILE: tests/test_runtime_storage_upgrade.py
# JARVIS v3.5 - STORAGE UPGRADE PATH (Phase 14)
# =========================================================

import json
import tempfile
import unittest
from pathlib import Path

from core.contracts.artifacts import ArtifactLink, ArtifactRecord
from core.services.runtime import AgentRuntime
from core.services.runtime_outcome_harness import run_goal_outcome
from core.services.runtime_store import RuntimeStore
from core.storage.runtime_event_log import RuntimeEventLog
from core.storage.runtime_storage_adapter import RuntimeStorageAdapter
from core.storage.runtime_store_migrations import migrate_state
from core.storage.runtime_store_schema import CURRENT_SCHEMA_VERSION


class RuntimeStoreMigrationTests(unittest.TestCase):
    def test_legacy_store_migrates_on_read_and_persists_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "runtime_store.json"
            path.write_text(
                json.dumps(
                    {
                        "runs": [
                            {
                                "run_id": "run-1",
                                "title": "Legacy run",
                                "objective": "Persist migration",
                                "status": "pending",
                                "created_at": "2026-01-01T00:00:00+00:00",
                                "updated_at": "2026-01-01T00:00:00+00:00",
                            },
                        ],
                        "plans": [],
                        "tasks": [],
                        "actions": [],
                        "verifications": [],
                        "artifacts": [],
                        "artifact_links": [],
                        "artifact_manifests": [],
                        "reflections": [],
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )

            store = RuntimeStore(path)
            run = store.get_run("run-1")

            self.assertIsNotNone(run)
            state = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(state["schema_version"], CURRENT_SCHEMA_VERSION)
            self.assertEqual(state["storage_backend"], "json")

    def test_migrate_state_preserves_artifact_links(self):
        legacy = {
            "artifacts": [{"artifact_id": "artifact-1", "kind": "report"}],
            "artifact_links": [
                {
                    "parent_id": "verification-1",
                    "child_id": "artifact-1",
                    "relation": "produced",
                },
            ],
            "runs": [],
            "plans": [],
            "tasks": [],
            "actions": [],
            "verifications": [],
            "artifact_manifests": [],
            "reflections": [],
        }

        migrated, changed = migrate_state(legacy)

        self.assertTrue(changed)
        self.assertEqual(len(migrated["artifact_links"]), 1)
        self.assertEqual(
            migrated["artifact_links"][0]["child_id"],
            "artifact-1",
        )


class RuntimeEventLogTests(unittest.TestCase):
    def test_append_only_events_persist_across_instances(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "events.jsonl"
            first = RuntimeEventLog(path)
            first.append({"event_type": "state_persisted", "record_counts": {"runs": 1}})
            first.append({"event_type": "state_persisted", "record_counts": {"runs": 2}})

            second = RuntimeEventLog(path)
            events = second.list_events()

            self.assertEqual(len(events), 2)
            self.assertEqual(events[0]["record_counts"]["runs"], 1)
            self.assertEqual(events[1]["record_counts"]["runs"], 2)

    def test_store_with_event_log_appends_on_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            store_path = Path(tmp) / "runtime_store.json"
            event_path = Path(tmp) / "runtime_store.events.jsonl"
            event_log = RuntimeEventLog(event_path)
            store = RuntimeStore(store_path, event_log=event_log)

            artifact = ArtifactRecord(
                kind="report",
                uri="artifact://report-1",
                mime_type="text/plain",
                sha256="0" * 64,
                bytes=0,
                producer_kind="verification",
                producer_id="verification-1",
                metadata={"source": "test"},
                retention_class="standard",
            )
            store.create_artifact(artifact)
            store.link_artifact(
                ArtifactLink(
                    parent_id="verification-1",
                    child_id=artifact.artifact_id,
                    relation="produced",
                ),
            )

            events = event_log.list_events()
            self.assertGreaterEqual(len(events), 2)
            self.assertTrue(all(event["event_type"] == "state_persisted" for event in events))


class RuntimeStorageAdapterTests(unittest.TestCase):
    def test_adapter_restart_preserves_artifact_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            adapter = RuntimeStorageAdapter(
                Path(tmp) / "runtime_store.json",
                event_log_path=Path(tmp) / "runtime_store.events.jsonl",
            )
            artifact = adapter.store.create_artifact(
                ArtifactRecord(
                    kind="report",
                    uri="artifact://report-1",
                    mime_type="text/plain",
                    sha256="0" * 64,
                    bytes=0,
                    producer_kind="verification",
                    producer_id="verification-1",
                    metadata={"source": "test"},
                    retention_class="standard",
                ),
            )
            link = adapter.store.link_artifact(
                ArtifactLink(
                    parent_id="verification-1",
                    child_id=artifact.artifact_id,
                    relation="produced",
                ),
            )

            status = adapter.ensure_migrated()
            self.assertFalse(status["needs_migration"])

            restarted = RuntimeStorageAdapter(
                Path(tmp) / "runtime_store.json",
                event_log_path=Path(tmp) / "runtime_store.events.jsonl",
            )
            restored_links = restarted.store.list_artifact_links(
                parent_id="verification-1",
            )

            self.assertEqual(len(restored_links), 1)
            self.assertEqual(restored_links[0].to_dict(), link.to_dict())

    def test_export_upgrade_bundle_preserves_artifact_link_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adapter = RuntimeStorageAdapter(
                root / "runtime_store.json",
                event_log_path=root / "runtime_store.events.jsonl",
            )
            artifact = adapter.store.create_artifact(
                ArtifactRecord(
                    kind="report",
                    uri="artifact://report-1",
                    mime_type="text/plain",
                    sha256="0" * 64,
                    bytes=0,
                    producer_kind="verification",
                    producer_id="verification-1",
                    metadata={"source": "test"},
                    retention_class="standard",
                ),
            )
            adapter.store.link_artifact(
                ArtifactLink(
                    parent_id="verification-1",
                    child_id=artifact.artifact_id,
                    relation="produced",
                ),
            )
            adapter.ensure_migrated()

            export_dir = root / "export"
            manifest = adapter.export_upgrade_bundle(export_dir)

            self.assertEqual(manifest["artifact_link_count"], 1)
            self.assertGreaterEqual(manifest["event_count"], 1)
            self.assertTrue((export_dir / "runtime_store.json").exists())
            self.assertTrue((export_dir / "runtime_events.jsonl").exists())
            self.assertTrue((export_dir / "upgrade_manifest.json").exists())

            exported_state = json.loads(
                (export_dir / "runtime_store.json").read_text(encoding="utf-8"),
            )
            self.assertEqual(len(exported_state["artifact_links"]), 1)


class RuntimeStorageCompatibilityTests(unittest.TestCase):
    def test_outcome_harness_remains_compatible_with_versioned_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base"
            base.mkdir()
            (base / "sample.txt").write_text("hello", encoding="utf-8")
            store_path = Path(tmp) / "store.json"
            memory_path = Path(tmp) / "memory.json"

            out = run_goal_outcome(
                {"goal": "read_file", "path": "sample.txt"},
                str(base),
                store_path=str(store_path),
                memory_path=str(memory_path),
            )

            self.assertTrue(out["completed"])
            self.assertTrue(out["verified"])
            state = json.loads(store_path.read_text(encoding="utf-8"))
            self.assertEqual(state["schema_version"], CURRENT_SCHEMA_VERSION)
            self.assertEqual(len(state["artifacts"]), 1)

            restarted = AgentRuntime(RuntimeStore(store_path))
            artifact_id = out["artifact"]["artifact_id"]
            self.assertIsNotNone(restarted.get_artifact(artifact_id))

    def test_run_goal_outcome_uses_default_storage_adapter_event_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base"
            base.mkdir()
            (base / "sample.txt").write_text("hello", encoding="utf-8")
            store_path = Path(tmp) / "store.json"
            memory_path = Path(tmp) / "memory.json"
            event_path = store_path.with_suffix(".events.jsonl")

            out = run_goal_outcome(
                {"goal": "read_file", "path": "sample.txt"},
                str(base),
                store_path=str(store_path),
                memory_path=str(memory_path),
            )

            self.assertTrue(out["completed"])
            self.assertTrue(event_path.exists())
            events = RuntimeEventLog(event_path).list_events()
            self.assertGreaterEqual(len(events), 1)
            self.assertTrue(
                any(event.get("event_type") == "storage_initialized" for event in events)
                or any(event.get("event_type") == "state_persisted" for event in events),
            )


if __name__ == "__main__":
    unittest.main()
