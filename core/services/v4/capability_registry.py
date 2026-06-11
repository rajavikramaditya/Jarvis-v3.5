# =========================================================
# FILE: core/services/v4/capability_registry.py
# JARVIS v4 - CAPABILITY REGISTRY (Learning Brain Phase 2)
# =========================================================
#
# CONTRACT:
# - Declarative capability records with runtime health probes
# - Read API for capability questions; not a final answer table
# =========================================================

from __future__ import annotations

from dataclasses import dataclass

from core.contracts.v4.capability_registry import CapabilityFactBundle, CapabilityRecord
from core.contracts.v4.provider_config import ProviderConfig
from core.services.v4.capability_health import CapabilityHealthContext, probe_capability_health
from core.services.v4.provider_config import check_provider_availability, load_provider_config

REGISTRY_SOURCE = "core.services.v4.capability_registry"

APPROVAL_BOUNDARY_NOTE = (
    "Runtime execution and risky file changes require explicit approval through "
    "the certified v3.5 approval path."
)


@dataclass(frozen=True)
class CapabilityRecordDefinition:
    capability_id: str
    display_label: str
    source_subsystem: str
    enabled: bool
    mode: str
    requires_provider: bool
    requires_tool: bool
    requires_approval: bool
    last_verification_result: str
    last_verified_commit: str | None
    limitations: tuple[str, ...]
    owner_visible: bool
    module_paths: tuple[str, ...] = ()
    tool_name: str | None = None
    verification_test_ref: str | None = None


CAPABILITY_RECORD_DEFINITIONS: tuple[CapabilityRecordDefinition, ...] = (
    CapabilityRecordDefinition(
        capability_id="v5_status_inspection",
        display_label="v5 system status inspection",
        source_subsystem="core.services.v5.run_history_index",
        enabled=True,
        mode="inspect_read_only",
        requires_provider=False,
        requires_tool=False,
        requires_approval=False,
        last_verification_result="passed",
        last_verified_commit="de18452",
        limitations=("Read-only persisted status summary.",),
        owner_visible=True,
        module_paths=("core.services.v5.run_history_index",),
        verification_test_ref="tests.test_v5_eval_suite.V5EvalAreaTests.test_eval_system_status_visibility",
    ),
    CapabilityRecordDefinition(
        capability_id="v5_dashboard_inspection",
        display_label="v5 dashboard inspection",
        source_subsystem="core.services.v5.cli_surface",
        enabled=True,
        mode="inspect_read_only",
        requires_provider=False,
        requires_tool=False,
        requires_approval=False,
        last_verification_result="passed",
        last_verified_commit="de18452",
        limitations=("Read-only dashboard composition over persisted stores.",),
        owner_visible=True,
        module_paths=(
            "core.services.v5.cli_surface",
            "core.contracts.v5.dashboard",
        ),
        verification_test_ref="tests.test_v5_eval_suite.V5EvalAreaTests.test_eval_dashboard_overview_usability",
    ),
    CapabilityRecordDefinition(
        capability_id="v4_planning",
        display_label="v4 planning and plan preparation",
        source_subsystem="core.services.v4.planning_service",
        enabled=True,
        mode="planning",
        requires_provider=False,
        requires_tool=False,
        requires_approval=False,
        last_verification_result="passed",
        last_verified_commit="01133c8",
        limitations=("Plan-only by default; execution not claimed without runtime evidence.",),
        owner_visible=True,
        module_paths=("core.services.v4.planning_service", "core.services.v4.planning_builder"),
        verification_test_ref="tests.test_v4_eval_suite.V4EvalAreaTests.test_eval_planning_quality",
    ),
    CapabilityRecordDefinition(
        capability_id="memory_recall",
        display_label="memory recall preparation",
        source_subsystem="core.services.v4.memory_reasoning",
        enabled=True,
        mode="workflow",
        requires_provider=False,
        requires_tool=True,
        requires_approval=False,
        last_verification_result="passed",
        last_verified_commit="6b46be8",
        limitations=("Recall requires memory provenance and repository cross-check.",),
        owner_visible=True,
        module_paths=("core.services.v4.memory_reasoning",),
        tool_name="memory_recall_preparation",
        verification_test_ref="tests.test_v4_eval_suite.V4EvalAreaTests.test_eval_memory_relevance",
    ),
    CapabilityRecordDefinition(
        capability_id="research_workflow",
        display_label="grounded research workflow",
        source_subsystem="core.services.v4.research_workflow",
        enabled=True,
        mode="workflow",
        requires_provider=False,
        requires_tool=True,
        requires_approval=False,
        last_verification_result="passed",
        last_verified_commit="6b46be8",
        limitations=("Evidence-backed synthesis only; no model-only current facts.",),
        owner_visible=True,
        module_paths=("core.services.v4.research_workflow",),
        tool_name="evidence_retrieval",
        verification_test_ref="tests.test_v4_eval_suite.V4EvalAreaTests.test_eval_research_quality",
    ),
    CapabilityRecordDefinition(
        capability_id="coding_workflow",
        display_label="safe coding inspect-only workflow",
        source_subsystem="core.services.v4.coding_workflow",
        enabled=True,
        mode="workflow",
        requires_provider=False,
        requires_tool=True,
        requires_approval=True,
        last_verification_result="passed",
        last_verified_commit="6b46be8",
        limitations=("Inspect-only by default; file writes require explicit approval.",),
        owner_visible=True,
        module_paths=("core.services.v4.coding_workflow",),
        tool_name="repo_inspection",
        verification_test_ref="tests.test_v4_eval_suite.V4EvalAreaTests.test_eval_coding_workflow_safety",
    ),
    CapabilityRecordDefinition(
        capability_id="controlled_runtime_execution",
        display_label="controlled runtime execution via v3.5 approval path",
        source_subsystem="core.services.v4.runtime_bridge",
        enabled=True,
        mode="execution_approval_gated",
        requires_provider=False,
        requires_tool=False,
        requires_approval=True,
        last_verification_result="passed",
        last_verified_commit="5df384a",
        limitations=("No auto-execution; verified completion requires runtime evidence.",),
        owner_visible=True,
        module_paths=(
            "core.services.v4.runtime_bridge",
            "core.services.v4.tool_approval_mapper",
            "core.services.approvals",
        ),
        verification_test_ref="tests.test_v4_eval_suite.V4EvalAreaTests.test_eval_approval_boundary",
    ),
    CapabilityRecordDefinition(
        capability_id="provider_direct_answer",
        display_label="provider-backed direct answer generation",
        source_subsystem="core.services.v4.reasoning_provider_runtime",
        enabled=True,
        mode="direct_answer",
        requires_provider=True,
        requires_tool=False,
        requires_approval=False,
        last_verification_result="unverified",
        last_verified_commit=None,
        limitations=("Requires configured reasoning provider; unavailable when unconfigured.",),
        owner_visible=True,
        module_paths=("core.services.v4.reasoning_provider_runtime",),
        verification_test_ref="tests.test_v4_response_composer.V4ResponseComposerTests.test_casual_answer_with_provider_reports_provider_source",
    ),
)


class CapabilityRegistryService:
    SERVICE_NAME = "v4_capability_registry"

    def __init__(
        self,
        definitions: tuple[CapabilityRecordDefinition, ...] | None = None,
    ):
        self._definitions = definitions or CAPABILITY_RECORD_DEFINITIONS

    def list_definitions(self) -> tuple[CapabilityRecordDefinition, ...]:
        return self._definitions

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
            self._resolve_record(definition, context=context)
            for definition in self._definitions
        )
        return CapabilityFactBundle(
            records=records,
            provider_status=provider_status,
            provider_available=provider_available,
            approval_boundary_note=APPROVAL_BOUNDARY_NOTE,
            registry_source=REGISTRY_SOURCE,
        )

    def get_record(
        self,
        capability_id: str,
        *,
        provider_config: ProviderConfig | None = None,
        load_config_from_env: bool = True,
    ) -> CapabilityRecord | None:
        for definition in self._definitions:
            if definition.capability_id == capability_id:
                context = CapabilityHealthContext(
                    provider_config=provider_config,
                    load_config_from_env=load_config_from_env,
                )
                return self._resolve_record(definition, context=context)
        return None

    def _resolve_record(
        self,
        definition: CapabilityRecordDefinition,
        *,
        context: CapabilityHealthContext,
    ) -> CapabilityRecord:
        health_status = probe_capability_health(
            definition.capability_id,
            enabled=definition.enabled,
            requires_provider=definition.requires_provider,
            requires_tool=definition.requires_tool,
            tool_name=definition.tool_name,
            module_paths=definition.module_paths,
            context=context,
        )
        limitations = list(definition.limitations)
        if definition.verification_test_ref:
            limitations.append(f"verification_ref: {definition.verification_test_ref}")
        return CapabilityRecord(
            capability_id=definition.capability_id,
            display_label=definition.display_label,
            source_subsystem=definition.source_subsystem,
            enabled=definition.enabled,
            mode=definition.mode,
            requires_provider=definition.requires_provider,
            requires_tool=definition.requires_tool,
            requires_approval=definition.requires_approval,
            health_status=health_status,
            last_verification_result=definition.last_verification_result,
            last_verified_commit=definition.last_verified_commit,
            limitations=tuple(limitations),
            owner_visible=definition.owner_visible,
        )


def load_capability_fact_bundle(
    *,
    provider_config: ProviderConfig | None = None,
    load_config_from_env: bool = True,
    registry: CapabilityRegistryService | None = None,
) -> CapabilityFactBundle:
    service = registry or CapabilityRegistryService()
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
