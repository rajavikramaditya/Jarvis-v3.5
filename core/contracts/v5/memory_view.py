# JARVIS v5 - MEMORY INSPECTION VIEW CONTRACTS (Phase 1)

from dataclasses import dataclass, field

from core.contracts.v5._validators import (
    V5_MEMORY_KINDS,
    new_id,
    now_iso,
    require_int,
    require_list,
    require_payload,
    require_string_list,
    require_text,
    validate_choice,
    validate_optional_text,
)


@dataclass
class MemoryInspectionItem:
    memory_id: str
    memory_kind: str
    summary: str
    provenance_source: str
    inspection_item_id: str = field(default_factory=new_id)
    created_at: str = field(default_factory=now_iso)
    provenance_reference: str | None = None
    recall_bundle_ref: str | None = None
    tags: list[str] = field(default_factory=list)

    def __post_init__(self):
        self.inspection_item_id = require_text(self.inspection_item_id, "inspection_item_id")
        self.memory_id = require_text(self.memory_id, "memory_id")
        self.memory_kind = validate_choice(self.memory_kind, V5_MEMORY_KINDS, "memory_kind")
        self.summary = require_text(self.summary, "summary")
        self.provenance_source = require_text(self.provenance_source, "provenance_source")
        self.created_at = require_text(self.created_at, "created_at")
        self.provenance_reference = validate_optional_text(
            self.provenance_reference,
            "provenance_reference",
        )
        self.recall_bundle_ref = validate_optional_text(self.recall_bundle_ref, "recall_bundle_ref")
        self.tags = require_string_list(self.tags, "tags")

    def to_dict(self):
        return {
            "inspection_item_id": self.inspection_item_id,
            "memory_id": self.memory_id,
            "memory_kind": self.memory_kind,
            "summary": self.summary,
            "provenance_source": self.provenance_source,
            "provenance_reference": self.provenance_reference,
            "recall_bundle_ref": self.recall_bundle_ref,
            "created_at": self.created_at,
            "tags": list(self.tags),
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            inspection_item_id=payload.get("inspection_item_id", new_id()),
            memory_id=payload.get("memory_id", ""),
            memory_kind=payload.get("memory_kind", "unknown"),
            summary=payload.get("summary", ""),
            provenance_source=payload.get("provenance_source", ""),
            created_at=payload.get("created_at", now_iso()),
            provenance_reference=payload.get("provenance_reference"),
            recall_bundle_ref=payload.get("recall_bundle_ref"),
            tags=payload.get("tags", []),
        )


@dataclass
class MemoryInspectionSummary:
    total_items: int
    items: list[MemoryInspectionItem] = field(default_factory=list)
    summary_id: str = field(default_factory=new_id)
    generated_at: str = field(default_factory=now_iso)

    def __post_init__(self):
        self.summary_id = require_text(self.summary_id, "summary_id")
        self.generated_at = require_text(self.generated_at, "generated_at")
        require_int(self.total_items, "total_items")
        items = require_list(self.items, "items")
        self.items = [
            item if isinstance(item, MemoryInspectionItem) else MemoryInspectionItem.from_dict(item)
            for item in items
        ]

    @classmethod
    def empty(cls):
        return cls(total_items=0)

    def to_dict(self):
        return {
            "summary_id": self.summary_id,
            "generated_at": self.generated_at,
            "total_items": self.total_items,
            "items": [item.to_dict() for item in self.items],
        }

    @classmethod
    def from_dict(cls, payload):
        require_payload(payload)
        return cls(
            summary_id=payload.get("summary_id", new_id()),
            generated_at=payload.get("generated_at", now_iso()),
            total_items=payload.get("total_items", 0),
            items=payload.get("items", []),
        )
