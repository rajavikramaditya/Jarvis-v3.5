# =========================================================
# FILE: core/services/v4/capability_registry.py
# JARVIS v4 - CAPABILITY REGISTRY (Learning Brain Phase 2)
# =========================================================
#
# CONTRACT:
# - Load capability records from external registry state/config
# - Attach runtime health probes; read API for capability questions
# - Python code must not own capability fact definitions
# =========================================================

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from core.contracts.v4.capability_registry import (
    CAPABILITY_MODES,
    VERIFICATION_RESULTS,
    CapabilityFactBundle,
    CapabilityRecord,
)
from core.contracts.v4.provider_config import ProviderConfig
from core.services.v4.capability_health import CapabilityHealthContext, probe_capability_health
from core.contracts.v4.evidence import EvidenceBundle
from core.services.v4.evidence_index import (
    default_evidence_index,
    evidence_references_from_bundle,
)
from core.services.v4.provider_config import check_provider_availability, load_provider_config

DEFAULT_CAPABILITY_REGISTRY_RELATIVE_PATH = "core/storage/default_capabilities.json"

APPROVAL_BOUNDARY_NOTE = (
    "Runtime execution and risky file changes require explicit approval through "
    "the certified v3.5 approval path."
)

_REQUIRED_RECORD_FIELDS = frozenset(
    {
        "capability_id",
        "display_label",
        "source_subsystem",
        "enabled",
        "mode",
        "requires_provider",
        "requires_tool",
        "requires_approval",
        "owner_visible",
        "limitations",
        "verification_refs",
    }
)


@dataclass(frozen=True)
class CapabilityRecordSpec:
    capability_id: str
    display_label: str
    source_subsystem: str
    enabled: bool
    mode: str
    requires_provider: bool
    requires_tool: bool
    requires_approval: bool
    owner_visible: bool
    limitations: tuple[str, ...]
    last_verification_result: str
    last_verified_commit: str | None
    verification_test_ref: str | None
    module_paths: tuple[str, ...]
    tool_name: str | None


def default_capability_registry_path() -> Path:
    return Path(__file__).resolve().parents[3] / DEFAULT_CAPABILITY_REGISTRY_RELATIVE_PATH


def load_capability_record_specs(
    registry_path: Path | str | None = None,
) -> tuple[CapabilityRecordSpec, ...]:
    path = Path(registry_path) if registry_path is not None else default_capability_registry_path()
    if not path.is_file():
        raise ValueError("capability_registry_file_not_found")

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("capability_registry_invalid_json") from exc

    if not isinstance(payload, dict):
        raise ValueError("capability_registry_payload_must_be_object")

    records = payload.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("capability_registry_records_missing")

    specs: list[CapabilityRecordSpec] = []
    seen_ids: set[str] = set()
    for index, raw_record in enumerate(records):
        specs.append(_parse_record_spec(raw_record, index=index, seen_ids=seen_ids))
    return tuple(specs)


def _parse_record_spec(
    raw_record: object,
    *,
    index: int,
    seen_ids: set[str],
) -> CapabilityRecordSpec:
    if not isinstance(raw_record, dict):
        raise ValueError(f"capability_registry_record_must_be_object_{index}")

    missing = _REQUIRED_RECORD_FIELDS - set(raw_record.keys())
    if missing:
        raise ValueError(f"capability_registry_missing_fields_{index}")

    capability_id = _require_text(raw_record["capability_id"], f"capability_id_{index}")
    if capability_id in seen_ids:
        raise ValueError(f"capability_registry_duplicate_id_{capability_id}")
    seen_ids.add(capability_id)

    mode = raw_record["mode"]
    if mode not in CAPABILITY_MODES:
        raise ValueError(f"capability_registry_invalid_mode_{index}")

    verification_refs = raw_record["verification_refs"]
    if not isinstance(verification_refs, dict):
        raise ValueError(f"capability_registry_invalid_verification_refs_{index}")

    last_verification_result = verification_refs.get("last_verification_result")
    if last_verification_result not in VERIFICATION_RESULTS:
        raise ValueError(f"capability_registry_invalid_verification_result_{index}")

    last_verified_commit = verification_refs.get("last_verified_commit")
    if last_verified_commit is not None and (
        not isinstance(last_verified_commit, str) or not last_verified_commit.strip()
    ):
        raise ValueError(f"capability_registry_invalid_verified_commit_{index}")

    verification_test_ref = verification_refs.get("test_ref")
    if verification_test_ref is not None and (
        not isinstance(verification_test_ref, str) or not verification_test_ref.strip()
    ):
        raise ValueError(f"capability_registry_invalid_test_ref_{index}")

    limitations = raw_record["limitations"]
    if not isinstance(limitations, list):
        raise ValueError(f"capability_registry_invalid_limitations_{index}")
    limitation_items = [
        _require_text(item, f"limitations_{index}_{item_index}")
        for item_index, item in enumerate(limitations)
    ]

    health_probe = raw_record.get("health_probe") or {}
    if not isinstance(health_probe, dict):
        raise ValueError(f"capability_registry_invalid_health_probe_{index}")

    module_paths_raw = health_probe.get("module_paths") or []
    if not isinstance(module_paths_raw, list):
        raise ValueError(f"capability_registry_invalid_module_paths_{index}")
    module_paths = tuple(
        _require_text(path, f"module_paths_{index}_{path_index}")
        for path_index, path in enumerate(module_paths_raw)
    )

    tool_name = health_probe.get("tool_name")
    if tool_name is not None:
        tool_name = _require_text(tool_name, f"tool_name_{index}")

    return CapabilityRecordSpec(
        capability_id=capability_id,
        display_label=_require_text(raw_record["display_label"], f"display_label_{index}"),
        source_subsystem=_require_text(
            raw_record["source_subsystem"],
            f"source_subsystem_{index}",
        ),
        enabled=_require_bool(raw_record["enabled"], f"enabled_{index}"),
        mode=mode,
        requires_provider=_require_bool(
            raw_record["requires_provider"],
            f"requires_provider_{index}",
        ),
        requires_tool=_require_bool(raw_record["requires_tool"], f"requires_tool_{index}"),
        requires_approval=_require_bool(
            raw_record["requires_approval"],
            f"requires_approval_{index}",
        ),
        owner_visible=_require_bool(raw_record["owner_visible"], f"owner_visible_{index}"),
        limitations=tuple(limitation_items),
        last_verification_result=last_verification_result,
        last_verified_commit=last_verified_commit,
        verification_test_ref=verification_test_ref,
        module_paths=module_paths,
        tool_name=tool_name,
    )


def _require_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value.strip()


def _require_bool(value: object, field_name: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{field_name}_must_be_bool")
    return value


class CapabilityRegistryService:
    SERVICE_NAME = "v4_capability_registry"

    def __init__(
        self,
        *,
        registry_path: Path | str | None = None,
        record_specs: tuple[CapabilityRecordSpec, ...] | None = None,
    ):
        if record_specs is not None:
            self._specs = record_specs
            self._registry_source = (
                str(Path(registry_path)) if registry_path is not None else "injected_record_specs"
            )
        else:
            path = Path(registry_path) if registry_path is not None else default_capability_registry_path()
            self._specs = load_capability_record_specs(path)
            self._registry_source = str(path)

    @property
    def registry_source(self) -> str:
        return self._registry_source

    def list_record_specs(self) -> tuple[CapabilityRecordSpec, ...]:
        return self._specs

    def load_fact_bundle(
        self,
        *,
        provider_config: ProviderConfig | None = None,
        load_config_from_env: bool = True,
    ) -> CapabilityFactBundle:
        context = CapabilityHealthContext(
            provider_config=provider_config,
            load_config_from_env=load_config_from_env,
        )
        provider_status, provider_available = _resolve_provider_status(
            provider_config=provider_config,
            load_config_from_env=load_config_from_env,
        )
        records = tuple(
            self._resolve_record(spec, context=context)
            for spec in self._specs
        )
        return CapabilityFactBundle(
            records=records,
            provider_status=provider_status,
            provider_available=provider_available,
            approval_boundary_note=APPROVAL_BOUNDARY_NOTE,
            registry_source=self._registry_source,
        )

    def get_record(
        self,
        capability_id: str,
        *,
        provider_config: ProviderConfig | None = None,
        load_config_from_env: bool = True,
    ) -> CapabilityRecord | None:
        for spec in self._specs:
            if spec.capability_id == capability_id:
                context = CapabilityHealthContext(
                    provider_config=provider_config,
                    load_config_from_env=load_config_from_env,
                )
                return self._resolve_record(spec, context=context)
        return None

    def _resolve_record(
        self,
        spec: CapabilityRecordSpec,
        *,
        context: CapabilityHealthContext,
    ) -> CapabilityRecord:
        health_status = probe_capability_health(
            spec.capability_id,
            enabled=spec.enabled,
            requires_provider=spec.requires_provider,
            requires_tool=spec.requires_tool,
            tool_name=spec.tool_name,
            module_paths=spec.module_paths,
            context=context,
        )
        limitations = list(spec.limitations)
        if spec.verification_test_ref:
            limitations.append(f"verification_ref: {spec.verification_test_ref}")
        return CapabilityRecord(
            capability_id=spec.capability_id,
            display_label=spec.display_label,
            source_subsystem=spec.source_subsystem,
            enabled=spec.enabled,
            mode=spec.mode,
            requires_provider=spec.requires_provider,
            requires_tool=spec.requires_tool,
            requires_approval=spec.requires_approval,
            health_status=health_status,
            last_verification_result=spec.last_verification_result,
            last_verified_commit=spec.last_verified_commit,
            limitations=tuple(limitations),
            owner_visible=spec.owner_visible,
        )


def build_capability_evidence_bundle(
    query: str = "capability_registry default_capabilities",
    *,
    registry_path: Path | str | None = None,
) -> EvidenceBundle:
    if registry_path is not None:
        root = Path(registry_path).resolve().parents[2]
    else:
        root = Path(__file__).resolve().parents[3]
    index = default_evidence_index(repo_root=root)
    return index.build_bundle(query)


def capability_evidence_references(
    *,
    registry_path: Path | str | None = None,
) -> tuple[str, ...]:
    bundle = build_capability_evidence_bundle(registry_path=registry_path)
    return evidence_references_from_bundle(bundle)


def load_capability_fact_bundle(
    *,
    provider_config: ProviderConfig | None = None,
    load_config_from_env: bool = True,
    registry: CapabilityRegistryService | None = None,
    registry_path: Path | str | None = None,
) -> CapabilityFactBundle:
    service = registry or CapabilityRegistryService(registry_path=registry_path)
    return service.load_fact_bundle(
        provider_config=provider_config,
        load_config_from_env=load_config_from_env,
    )


def _resolve_provider_status(
    *,
    provider_config: ProviderConfig | None,
    load_config_from_env: bool,
) -> tuple[str, bool]:
    config = provider_config
    if config is None and load_config_from_env:
        try:
            config = load_provider_config()
        except ValueError:
            return "unconfigured", False

    if config is None:
        return "unconfigured", False

    availability = check_provider_availability(config)
    if availability.available:
        return "available", True
    if availability.configured:
        return availability.reason or "unavailable", False
    if not availability.enabled:
        return "unconfigured", False
    return availability.reason or "unavailable", False
