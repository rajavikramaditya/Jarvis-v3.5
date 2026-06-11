# =========================================================
# FILE: core/services/v4/capability_health.py
# JARVIS v4 - CAPABILITY HEALTH PROBES (Learning Brain Phase 2)
# =========================================================
#
# CONTRACT:
# - Lightweight non-destructive health checks for capability records
# - No fake health; no runtime execution during probes
# =========================================================

from __future__ import annotations

import importlib
from dataclasses import dataclass

from core.contracts.v4.provider_config import ProviderConfig
from core.services.v4.provider_config import check_provider_availability, load_provider_config
from core.services.v4.tool_metadata import V4_TOOL_CATALOG


@dataclass(frozen=True)
class CapabilityHealthContext:
    provider_config: ProviderConfig | None = None
    load_config_from_env: bool = True


def probe_capability_health(
    capability_id: str,
    *,
    enabled: bool,
    requires_provider: bool,
    requires_tool: bool,
    tool_name: str | None = None,
    module_paths: tuple[str, ...] = (),
    context: CapabilityHealthContext | None = None,
) -> str:
    if not enabled:
        return "unavailable"

    context = context or CapabilityHealthContext()

    if requires_provider:
        return _probe_provider_health(context)

    if requires_tool:
        if tool_name is None or tool_name not in V4_TOOL_CATALOG:
            return "degraded"
        if not _modules_importable(module_paths):
            return "unavailable"
        return "available"

    if not _modules_importable(module_paths):
        return "unavailable"

    return "available"


def _modules_importable(module_paths: tuple[str, ...]) -> bool:
    if not module_paths:
        return True
    return all(_import_module(path) is not None for path in module_paths)


def _import_module(module_path: str):
    try:
        return importlib.import_module(module_path)
    except ImportError:
        return None


def _probe_provider_health(context: CapabilityHealthContext) -> str:
    config = context.provider_config
    if config is None and context.load_config_from_env:
        try:
            config = load_provider_config()
        except ValueError:
            return "provider_unavailable"

    if config is None:
        return "provider_unavailable"

    availability = check_provider_availability(config)
    if availability.available:
        return "available"
    if availability.configured:
        return "degraded"
    return "provider_unavailable"
