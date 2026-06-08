import tempfile
import unittest
from pathlib import Path

from core.contracts.memory import (
    MEMORY_KINDS,
    MEMORY_SCOPES,
    MemoryBundle,
    MemoryItem,
    MemoryQuery,
)
from core.services.memory_audit import MemoryAuditLog
from core.services.memory import MemoryService


class MemoryServiceTests(unittest.TestCase):
    def test_save_get_works(self):
        with self._service() as service:
            item = self._item("semantic", "project", "Engine design notes")

            saved = service.save(item)
            restored = service.get(item.memory_id)

            self.assertEqual(saved.to_dict(), item.to_dict())
            self.assertEqual(restored.to_dict(), item.to_dict())

    def test_persistence_survives_new_service_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory.json"
            item = MemoryService(path).save(
                self._item("profile", "user", "Concise answer preference"),
            )

            restored = MemoryService(path).get(item.memory_id)

            self.assertEqual(restored.to_dict(), item.to_dict())

    def test_search_by_kind_works(self):
        with self._service() as service:
            semantic = service.save(self._item("semantic", "project", "Engine notes"))
            service.save(self._item("profile", "project", "Engine preference"))

            result = service.search(
                self._query("engine", memory_kinds=["semantic"]),
            )

            self.assertIsInstance(result, MemoryBundle)
            self.assertEqual([item.memory_id for item in result.items], [semantic.memory_id])
            self.assertEqual(result.total_found, 1)

    def test_search_by_scope_works(self):
        with self._service() as service:
            project = service.save(self._item("semantic", "project", "Engine notes"))
            service.save(self._item("semantic", "user", "Engine preference"))

            result = service.search(self._query("engine", scopes=["project"]))

            self.assertEqual([item.memory_id for item in result.items], [project.memory_id])
            self.assertEqual(result.total_found, 1)

    def test_search_by_text_substring_works(self):
        with self._service() as service:
            target = service.save(
                self._item("episodic", "run", "Cooling system", content="Radiator sizing"),
            )
            service.save(self._item("episodic", "run", "Fuel system", content="Injector"))

            result = service.search(self._query("radiator"))

            self.assertEqual([item.memory_id for item in result.items], [target.memory_id])

    def test_search_limit_applies_but_total_found_preserved(self):
        with self._service() as service:
            first = service.save(self._item("semantic", "project", "Engine one"))
            service.save(self._item("semantic", "project", "Engine two"))

            result = service.search(self._query("engine", limit=1))

            self.assertEqual([item.memory_id for item in result.items], [first.memory_id])
            self.assertEqual(result.total_found, 2)

    def test_list_by_kind_works(self):
        with self._service() as service:
            profile = service.save(self._item("profile", "user", "User preference"))
            service.save(self._item("semantic", "user", "User fact"))

            result = service.list_by_kind("profile")

            self.assertEqual([item.memory_id for item in result], [profile.memory_id])

    def test_unknown_memory_returns_none(self):
        with self._service() as service:
            self.assertIsNone(service.get("missing-memory"))

    def test_save_replaces_same_memory_id(self):
        with self._service() as service:
            first = self._item("semantic", "project", "Original")
            second = MemoryItem(
                memory_id=first.memory_id,
                memory_kind="semantic",
                scope="project",
                title="Updated",
                content_text="Updated content",
                summary_text="Updated summary",
                confidence=0.9,
            )

            service.save(first)
            service.save(second)

            self.assertEqual(service.get(first.memory_id).to_dict(), second.to_dict())
            self.assertEqual(len(service.list_by_kind("semantic")), 1)

    def test_valid_memory_kinds_accepted(self):
        with self._service() as service:
            for memory_kind in sorted(MEMORY_KINDS):
                item = self._item(
                    memory_kind,
                    "project",
                    f"{memory_kind} notes",
                )

                saved = service.save(item)

                self.assertEqual(saved.memory_kind, memory_kind)

    def test_invalid_memory_kind_rejected_by_save_boundary(self):
        with self._service() as service:
            item = self._item("semantic", "project", "Engine design notes")
            item.memory_kind = "invalid-kind"

            with self.assertRaises(ValueError) as error:
                service.save(item)

            self.assertEqual(str(error.exception), "invalid_memory_kind")
            self.assertFalse(service.path.exists())

    def test_valid_scopes_accepted(self):
        with self._service() as service:
            for scope in sorted(MEMORY_SCOPES):
                item = self._item(
                    "semantic",
                    scope,
                    f"{scope} notes",
                )

                saved = service.save(item)

                self.assertEqual(saved.scope, scope)

    def test_invalid_scope_rejected_by_save_boundary(self):
        with self._service() as service:
            item = self._item("semantic", "project", "Engine design notes")
            item.scope = "invalid-scope"

            with self.assertRaises(ValueError) as error:
                service.save(item)

            self.assertEqual(str(error.exception), "invalid_memory_scope")
            self.assertFalse(service.path.exists())

    def test_save_writes_audit_entry_when_enabled(self):
        with self._service(audit=True) as service:
            item = self._item("semantic", "project", "Engine design notes")

            service.save(item)

            entries = service.audit_log.list_entries()
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["memory_id"], item.memory_id)
            self.assertEqual(entries[0]["memory_kind"], item.memory_kind)
            self.assertEqual(entries[0]["scope"], item.scope)
            self.assertTrue(entries[0]["timestamp"])

    def test_save_audit_survives_new_instance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            memory_path = Path(temp_dir) / "memory.json"
            audit_path = Path(temp_dir) / "memory_audit.jsonl"
            item = self._item("semantic", "project", "Engine design notes")
            audit = MemoryAuditLog(audit_path)

            MemoryService(memory_path, audit_log=audit).save(item)

            restored = MemoryAuditLog(audit_path)
            self.assertEqual(restored.list_entries()[0]["memory_id"], item.memory_id)

    def test_no_audit_side_effect_when_disabled(self):
        with self._service() as service:
            audit_path = service.path.parent / "memory_audit.jsonl"

            service.save(self._item("semantic", "project", "Engine design notes"))

            self.assertFalse(audit_path.exists())

    def test_save_working_rejects_run_scope_without_run_id(self):
        with self._service() as service:
            item = MemoryItem(
                memory_kind="working",
                scope="run",
                title="Missing run id",
                content_text="focus",
                summary_text="focus",
                confidence=0.8,
            )
            with self.assertRaises(ValueError) as error:
                service.save_working(item)
            self.assertEqual(str(error.exception), "working_run_scope_requires_run_id")

    def test_recall_working_does_not_return_episodic_items(self):
        with self._service() as service:
            service.save(
                MemoryItem(
                    memory_id="episodic-run-1",
                    memory_kind="episodic",
                    scope="run",
                    title="read_file sample.txt",
                    content_text="read_file sample.txt",
                    summary_text="success",
                    confidence=1.0,
                    run_id="run-1",
                    source="runtime_lifecycle_orchestrator",
                ),
            )
            service.save_working(
                MemoryItem(
                    memory_id="working-session-1",
                    memory_kind="working",
                    scope="session",
                    title="Session focus",
                    content_text="read_file sample.txt",
                    summary_text="read_file sample.txt",
                    confidence=0.8,
                    source="test",
                ),
            )

            bundle = service.recall_working(query_text="read_file")

            self.assertEqual(len(bundle.items), 1)
            self.assertEqual(bundle.items[0].memory_kind, "working")

    def test_saved_item_persists_with_audit_enabled(self):
        with self._service(audit=True) as service:
            item = service.save(self._item("semantic", "project", "Engine design notes"))

            restored = service.get(item.memory_id)

            self.assertEqual(restored.to_dict(), item.to_dict())

    def test_save_get_preserves_provenance(self):
        with self._service() as service:
            item = service.save(
                self._item(
                    "semantic",
                    "project",
                    "Engine design notes",
                    packet_id="packet-1",
                    run_id="run-1",
                    task_id="task-1",
                    action_id="action-1",
                    artifact_id="artifact-1",
                    verification_id="verification-1",
                    source="reflection",
                ),
            )

            restored = service.get(item.memory_id)

            self.assertEqual(restored.packet_id, "packet-1")
            self.assertEqual(restored.run_id, "run-1")
            self.assertEqual(restored.task_id, "task-1")
            self.assertEqual(restored.action_id, "action-1")
            self.assertEqual(restored.artifact_id, "artifact-1")
            self.assertEqual(restored.verification_id, "verification-1")
            self.assertEqual(restored.source, "reflection")

    def test_search_excludes_superseded_by_default(self):
        with self._service() as service:
            active = service.save(
                self._item(
                    "episodic",
                    "run",
                    "read_file sample.txt",
                    content="read_file sample.txt",
                    status="active",
                ),
            )
            service.save(
                self._item(
                    "episodic",
                    "run",
                    "read_file sample.txt old",
                    content="read_file sample.txt",
                    status="superseded",
                ),
            )

            result = service.search(
                self._query("read_file sample.txt", memory_kinds=["episodic"]),
            )

            self.assertEqual([item.memory_id for item in result.items], [active.memory_id])
            self.assertEqual(result.total_found, 1)

    def test_search_include_non_active_returns_superseded(self):
        with self._service() as service:
            active = service.save(
                self._item(
                    "episodic",
                    "run",
                    "read_file sample.txt",
                    content="read_file sample.txt",
                    status="active",
                ),
            )
            superseded = service.save(
                self._item(
                    "episodic",
                    "run",
                    "read_file sample.txt old",
                    content="read_file sample.txt",
                    status="superseded",
                ),
            )

            query = self._query("read_file sample.txt", memory_kinds=["episodic"])
            query.include_non_active = True
            result = service.search(query)

            self.assertEqual(
                {item.memory_id for item in result.items},
                {active.memory_id, superseded.memory_id},
            )
            self.assertEqual(result.total_found, 2)

    def test_list_by_kind_excludes_superseded_by_default(self):
        with self._service() as service:
            active = service.save(
                self._item("episodic", "run", "Active episode", status="active"),
            )
            service.save(
                self._item("episodic", "run", "Superseded episode", status="superseded"),
            )

            result = service.list_by_kind("episodic")

            self.assertEqual([item.memory_id for item in result], [active.memory_id])

    def test_search_preserves_provenance(self):
        with self._service() as service:
            service.save(
                self._item(
                    "semantic",
                    "project",
                    "Engine design notes",
                    run_id="run-1",
                    source="reflection",
                ),
            )

            result = service.search(self._query("engine"))

            self.assertEqual(result.items[0].run_id, "run-1")
            self.assertEqual(result.items[0].source, "reflection")

    def test_list_by_kind_preserves_provenance(self):
        with self._service() as service:
            service.save(
                self._item(
                    "profile",
                    "user",
                    "User preference",
                    artifact_id="artifact-1",
                    source="user_note",
                ),
            )

            result = service.list_by_kind("profile")

            self.assertEqual(result[0].artifact_id, "artifact-1")
            self.assertEqual(result[0].source, "user_note")

    def test_missing_provenance_remains_safe_default(self):
        with self._service() as service:
            item = service.save(self._item("semantic", "project", "Engine design notes"))

            restored = service.get(item.memory_id)

            self.assertIsNone(restored.packet_id)
            self.assertIsNone(restored.run_id)
            self.assertIsNone(restored.task_id)
            self.assertIsNone(restored.action_id)
            self.assertIsNone(restored.artifact_id)
            self.assertIsNone(restored.verification_id)
            self.assertIsNone(restored.source)

    def test_audit_includes_provenance_summary_when_enabled(self):
        with self._service(audit=True) as service:
            service.save(
                self._item(
                    "semantic",
                    "project",
                    "Engine design notes",
                    packet_id="packet-1",
                    run_id="run-1",
                    source="reflection",
                ),
            )

            entries = service.audit_log.list_entries()

            self.assertEqual(
                entries[0]["provenance"],
                {
                    "packet_id": "packet-1",
                    "run_id": "run-1",
                    "source": "reflection",
                },
            )

    def test_invalid_inputs_rejected(self):
        with self._service() as service:
            with self.assertRaises(ValueError):
                service.save(object())
            with self.assertRaises(ValueError):
                service.get("")
            with self.assertRaises(ValueError):
                service.search(object())
            with self.assertRaises(ValueError):
                service.list_by_kind("")

    def test_invalid_audit_log_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "memory.json"

            with self.assertRaises(ValueError) as error:
                MemoryService(path, audit_log=object())

            self.assertEqual(str(error.exception), "audit_log_must_be_memory_audit_log")

    def _service(self, audit=False):
        return _MemoryServiceWorkspace(audit=audit)

    def _item(
        self,
        memory_kind,
        scope,
        title,
        content=None,
        packet_id=None,
        run_id=None,
        task_id=None,
        action_id=None,
        artifact_id=None,
        verification_id=None,
        source=None,
        status="active",
        episode_outcome=None,
    ):
        return MemoryItem(
            memory_kind=memory_kind,
            scope=scope,
            title=title,
            content_text=content or f"{title} content",
            summary_text=f"{title} summary",
            confidence=0.8,
            packet_id=packet_id,
            run_id=run_id,
            task_id=task_id,
            action_id=action_id,
            artifact_id=artifact_id,
            verification_id=verification_id,
            source=source,
            status=status,
            episode_outcome=episode_outcome,
        )

    def _query(self, text, memory_kinds=None, scopes=None, limit=10):
        return MemoryQuery(
            query_text=text,
            memory_kinds=[] if memory_kinds is None else memory_kinds,
            scopes=[] if scopes is None else scopes,
            limit=limit,
        )


class _MemoryServiceWorkspace:
    def __init__(self, audit=False):
        self.audit_enabled = audit

    def __enter__(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "memory.json"
        self.audit_path = Path(self.temp_dir.name) / "memory_audit.jsonl"
        self.audit_log = MemoryAuditLog(self.audit_path) if self.audit_enabled else None
        return MemoryService(self.path, audit_log=self.audit_log)

    def __exit__(self, exc_type, exc, tb):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
