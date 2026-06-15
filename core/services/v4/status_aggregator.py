# =========================================================
# FILE: core/services/v4/status_aggregator.py
# JARVIS v4 - STATUS AGGREGATOR (Learning Brain Checkpoint 4)
# =========================================================

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from core.contracts.v4.provider_config import ProviderConfig
from core.contracts.v4.status_state import StatusFactBundle
from core.contracts.v4.evidence import EvidenceBundle
from core.services.v4.capability_registry import load_capability_fact_bundle
from core.services.v4.evidence_index import (
    LocalEvidenceIndex,
    default_evidence_index,
    evidence_references_from_bundle,
)
from core.services.v4.knowledge_graph import (
    build_default_knowledge_graph,
    graph_status_explanations,
)
from core.services.v4.provider_config import check_provider_availability, load_provider_config

DEFAULT_PROJECT_STATUS_RELATIVE_PATH = "PROJECT_STATUS.md"


def default_project_status_path() -> Path:
    return Path(__file__).resolve().parents[3] / DEFAULT_PROJECT_STATUS_RELATIVE_PATH


def aggregate_status_facts(
    *,
    project_status_path: Path | str | None = None,
    provider_config: ProviderConfig | None = None,
    load_config_from_env: bool = True,
    repo_root: Path | str | None = None,
) -> StatusFactBundle:
    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[3]
    status_path = (
        Path(project_status_path)
        if project_status_path is not None
        else default_project_status_path()
    )

    source_paths: list[str] = []
    limitations: list[str] = []
    parsed: dict[str, str] = {}

    if status_path.is_file():
        text = status_path.read_text(encoding="utf-8")
        parsed = _parse_project_status(text)
        source_paths.append(str(status_path))
    else:
        limitations.append("PROJECT_STATUS.md unavailable")
        parsed = {
            "active_checkpoint": "unknown",
            "checkpoint_status": "unknown",
            "tag_status": "unknown",
            "stage3_status": "unknown",
            "owner_ready_status": "unknown",
            "latest_verification_summary": "unknown",
        }

    provider_status = _resolve_provider_status(
        provider_config=provider_config,
        load_config_from_env=load_config_from_env,
    )
    source_paths.append("core.services.v4.provider_config")

    capability_summary = _capability_health_summary(
        provider_config=provider_config,
        load_config_from_env=load_config_from_env,
    )
    source_paths.append("core/storage/default_capabilities.json")

    memory_storage_status = _memory_storage_status(root)
    source_paths.append(str(root / "data"))

    working_tree_status = _working_tree_status(root)
    source_paths.append("git status --short")

    evidence_refs = _status_evidence_references(
        root,
        query="active checkpoint status owner acceptance",
    )
    if evidence_refs:
        source_paths.extend(evidence_refs)

    try:
        graph = build_default_knowledge_graph(repo_root=root)
        graph_limits, graph_refs = graph_status_explanations(graph)
        limitations.extend(graph_limits)
        source_paths.extend(graph_refs)
    except (OSError, ValueError, TypeError):
        limitations.append("Knowledge graph explanation context unavailable")

    return StatusFactBundle(
        active_checkpoint=parsed.get("active_checkpoint", "unknown"),
        owner_ready_status=parsed.get("owner_ready_status", "unknown"),
        tag_status=parsed.get("tag_status", "unknown"),
        stage3_status=parsed.get("stage3_status", "unknown"),
        provider_status=provider_status,
        memory_storage_status=memory_storage_status,
        latest_verification_summary=parsed.get("latest_verification_summary", "unknown"),
        working_tree_status=working_tree_status,
        capability_health_summary=capability_summary,
        source_paths=tuple(source_paths),
        limitations=tuple(limitations),
    )


def build_status_evidence_bundle(
    query: str = "active checkpoint status",
    *,
    repo_root: Path | str | None = None,
    evidence_index: LocalEvidenceIndex | None = None,
) -> EvidenceBundle:
    index = evidence_index or default_evidence_index(repo_root=repo_root)
    return index.build_bundle(query)


def _status_evidence_references(
    repo_root: Path,
    *,
    query: str,
    evidence_index: LocalEvidenceIndex | None = None,
) -> list[str]:
    index = evidence_index or default_evidence_index(repo_root=repo_root)
    bundle = index.build_bundle(query)
    return list(evidence_references_from_bundle(bundle))


def _parse_project_status(text: str) -> dict[str, str]:
    current_section = _extract_section(text, "## Current Checkpoint")
    last_verified_section = _extract_section(text, "## Last Verified Checkpoint")
    v5_section = _extract_section(text, "## v5 Certification")

    checkpoint_id = _field_value(current_section, "Checkpoint ID") or "unknown"
    checkpoint_status = _field_value(current_section, "Status") or "unknown"
    active_checkpoint = checkpoint_id
    if checkpoint_status != "unknown":
        active_checkpoint = f"{checkpoint_id} — {checkpoint_status}"
    else:
        snapshot_checkpoint = (
            _snapshot_table_field(text, "Latest completed checkpoint")
            or _snapshot_table_field(text, "Latest checkpoint")
            or _snapshot_table_field(text, "Active stage")
        )
        if snapshot_checkpoint:
            active_checkpoint = snapshot_checkpoint

    tag_raw = (
        _field_value(v5_section, "Tag `v5.0.0`")
        or _snapshot_table_field(text, "v5.0.0 tag")
        or "unknown"
    )
    tag_status = tag_raw
    if "BLOCKED" in tag_status.upper():
        tag_status = "blocked"

    owner_ready_status = "unknown"
    if "owner-ready intelligence blocked" in checkpoint_status.lower():
        owner_ready_status = "blocked"
    elif "owner-ready" in checkpoint_status.lower() and "complete" in checkpoint_status.lower():
        owner_ready_status = "not_blocked"
    elif current_section and "owner acceptance" in current_section.lower():
        if "pending" in current_section.lower() or "failed" in current_section.lower():
            owner_ready_status = "blocked"
        elif "accepted" in current_section.lower():
            owner_ready_status = "not_blocked"
    owner_acceptance_field = (
        _snapshot_table_field(text, "Owner release acceptance")
        or _snapshot_table_field(text, "Owner acceptance")
        or _snapshot_table_field(text, "Owner manual acceptance")
    )
    if owner_acceptance_field:
        lowered_acceptance = owner_acceptance_field.lower()
        if any(marker in lowered_acceptance for marker in ("not accepted", "pending", "blocked")):
            owner_ready_status = "blocked"
        elif "accepted" in lowered_acceptance and "not accepted" not in lowered_acceptance:
            owner_ready_status = "not_blocked"

    stage3_status = "unknown"
    if "stage 3 not started" in checkpoint_status.lower():
        stage3_status = "not started"
    elif (
        "stage 3" in checkpoint_status.lower()
        and "started" in checkpoint_status.lower()
        and "not started" not in checkpoint_status.lower()
    ):
        stage3_status = "started"

    verification_result = _field_value(last_verified_section, "Result") or "unknown"
    verification_status = _field_value(last_verified_section, "Status") or "unknown"
    latest_verification_summary = verification_result
    if verification_status != "unknown":
        latest_verification_summary = f"{verification_status}; {verification_result}"

    return {
        "active_checkpoint": active_checkpoint,
        "checkpoint_status": checkpoint_status,
        "tag_status": tag_status,
        "stage3_status": stage3_status,
        "owner_ready_status": owner_ready_status,
        "latest_verification_summary": latest_verification_summary,
    }


def _extract_section(text: str, heading: str) -> str:
    pattern = re.compile(rf"^{re.escape(heading)}\s*$", re.MULTILINE)
    match = pattern.search(text)
    if match is None:
        return ""
    start = match.end()
    next_heading = re.search(r"^## ", text[start:], re.MULTILINE)
    end = start + next_heading.start() if next_heading else len(text)
    return text[start:end]


def _field_value(section: str, label: str) -> str | None:
    pattern = re.compile(rf"\*\*{re.escape(label)}:\*\*\s*(.+)", re.MULTILINE)
    match = pattern.search(section)
    if match is None:
        return None
    value = match.group(1).strip()
    value = re.sub(r"\*+", "", value).strip()
    return value or None


def _resolve_provider_status(
    *,
    provider_config: ProviderConfig | None,
    load_config_from_env: bool,
) -> str:
    config = provider_config
    if config is None and load_config_from_env:
        try:
            config = load_provider_config()
        except ValueError:
            return "unconfigured"

    if config is None:
        return "unconfigured"

    availability = check_provider_availability(config)
    if availability.available:
        return "available"
    if availability.configured:
        return availability.reason or "unavailable"
    if not availability.enabled:
        return "unconfigured"
    return availability.reason or "unavailable"


def _capability_health_summary(
    *,
    provider_config: ProviderConfig | None,
    load_config_from_env: bool,
) -> str:
    try:
        bundle = load_capability_fact_bundle(
            provider_config=provider_config,
            load_config_from_env=load_config_from_env,
        )
    except ValueError:
        return "capability registry unavailable"

    counts: dict[str, int] = {}
    for record in bundle.records:
        counts[record.health_status] = counts.get(record.health_status, 0) + 1
    parts = [f"{status}={count}" for status, count in sorted(counts.items())]
    return "; ".join(parts) if parts else "no capability records"


def _memory_storage_status(repo_root: Path) -> str:
    data_dir = repo_root / "data"
    runtime_dir = data_dir / "runtime"
    if runtime_dir.is_dir():
        return "runtime storage path present"
    if data_dir.is_dir():
        return "data directory present; runtime storage path absent"
    return "unknown"


def _working_tree_status(repo_root: Path) -> str:
    try:
        completed = subprocess.run(
            ["git", "status", "--short"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"

    if completed.returncode != 0:
        return "unknown"

    output = completed.stdout.strip()
    if not output:
        return "clean"
    line_count = len(output.splitlines())
    return f"dirty ({line_count} changed path{'s' if line_count != 1 else ''})"


def load_project_status_snapshot(
    *,
    project_status_path: Path | str | None = None,
) -> dict[str, str]:
    path = (
        Path(project_status_path)
        if project_status_path is not None
        else default_project_status_path()
    )
    if not path.is_file():
        return {}

    text = path.read_text(encoding="utf-8")
    current_section = _extract_section(text, "## Current Checkpoint")
    v5_section = _extract_section(text, "## v5 Certification")
    return {
        "next_allowed_checkpoint": (
            _snapshot_table_field(text, "Next allowed checkpoint")
            or _snapshot_table_field(text, "Next allowed action")
            or "unknown"
        ),
        "current_checkpoint_id": (
            _field_value(current_section, "Checkpoint ID")
            or _snapshot_table_field(text, "Current checkpoint ID")
            or _snapshot_table_field(text, "Latest checkpoint")
            or "unknown"
        ),
        "current_checkpoint_status": (
            _field_value(current_section, "Status")
            or _snapshot_table_field(text, "Stage 2F wiring")
            or "unknown"
        ),
        "tag_status": (
            _field_value(v5_section, "Tag `v5.0.0`")
            or _snapshot_table_field(text, "v5.0.0 tag")
            or "unknown"
        ),
        "owner_manual_acceptance": (
            _snapshot_table_field(text, "Owner release acceptance")
            or _snapshot_table_field(text, "Owner manual acceptance")
            or _snapshot_table_field(text, "Owner acceptance")
            or "unknown"
        ),
        "source_path": str(path),
    }


def classify_status_query_focus(raw_goal: str) -> str:
    text = " ".join(raw_goal.strip().lower().split())
    if _is_graph_dependency_focus(text):
        return "graph_dependency"
    if _is_graph_relation_focus(text):
        return "graph_relation"
    if "graph memory" in text or "knowledge graph" in text:
        return "feature_implementation"
    if "next allowed" in text or ("next" in text and "checkpoint" in text):
        return "next_checkpoint"
    if "dataset prep" in text or ("dataset" in text and "prep" in text):
        return "dataset_prep"
    if "v5.0.0" in text or ("tag" in text and "v5" in text):
        return "tag_status"
    if "owner acceptance" in text or "manual acceptance" in text:
        return "owner_acceptance"
    if "current checkpoint" in text or ("checkpoint" in text and "current" in text):
        return "current_checkpoint"
    if _is_evidence_priority_focus(text):
        return "evidence_priority"
    return "general"


def classify_training_dataset_query_focus(raw_goal: str) -> str:
    text = " ".join(raw_goal.strip().lower().split())
    if any(
        marker in text
        for marker in (
            "provider-labeled",
            "provider labeled",
            "teacher_labeled",
            "teacher labeled",
        )
    ) or (
        "provider" in text
        and any(
            marker in text
            for marker in ("owner-confirmed", "owner confirmed", "owner_confirmed")
        )
    ):
        return "provider_label_rule"
    if "model training" in text or ("l13" in text and "training" in text):
        return "model_training_status"
    if "dataset" in text and any(
        marker in text for marker in ("unsafe", "uncertain", "rejected", "excluded")
    ):
        return "unsafe_sample_handling"
    if "feedback" in text and "dataset" in text:
        return "feedback_to_dataset"
    if "dataset prep" in text or ("dataset" in text and "prep" in text):
        return "dataset_prep_status"
    if "training dataset" in text or "fine-tuning" in text or "fine tuning" in text:
        return "general_dataset_prep"
    return "general_dataset_prep"


def _is_evidence_priority_focus(text: str) -> bool:
    has_priority_signal = any(
        marker in text for marker in ("disagree", "priority", "purana", "purana doc")
    )
    has_status_signal = any(
        marker in text
        for marker in ("project_status", "project status", "doc", "documentation", "purana")
    )
    return has_priority_signal and has_status_signal


def load_evidence_priority_rule(
    *,
    project_status_path: Path | str | None = None,
) -> str | None:
    path = (
        Path(project_status_path)
        if project_status_path is not None
        else default_project_status_path()
    )
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        lowered = line.strip().lower()
        if "repository evidence wins" in lowered or "evidence wins over" in lowered:
            return line.strip().lstrip("#").strip()
    return None


def extract_feature_query(raw_goal: str) -> str | None:
    text = " ".join(raw_goal.strip().lower().split())
    for marker in ("graph memory", "knowledge graph", "vector memory", "rag evidence"):
        if marker in text:
            return marker
    return None


def find_feature_checkpoint_row(
    *,
    feature_query: str,
    project_status_path: Path | str | None = None,
) -> dict[str, str] | None:
    path = (
        Path(project_status_path)
        if project_status_path is not None
        else default_project_status_path()
    )
    if not path.is_file():
        return None

    text = path.read_text(encoding="utf-8")
    needle = feature_query.lower()
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        if needle not in line.lower():
            continue
        cells = [cell.strip() for cell in line.split("|") if cell.strip()]
        if len(cells) < 3:
            continue
        return {
            "checkpoint": cells[0].strip("*"),
            "commit": cells[1].strip("`"),
            "status": cells[2].strip("*"),
            "source_path": str(path),
        }
    return None


def extract_checkpoint_label_from_query(raw_goal: str) -> str | None:
    match = re.search(r"\bL(\d+)\b", raw_goal, re.IGNORECASE)
    if match is None:
        return None
    return f"L{match.group(1)}"


def explain_next_checkpoint_why(
    *,
    project_status_path: Path | str | None = None,
) -> tuple[str | None, list[str]]:
    path = (
        Path(project_status_path)
        if project_status_path is not None
        else default_project_status_path()
    )
    if not path.is_file():
        return None, []

    snapshot = load_project_status_snapshot(project_status_path=path)
    next_checkpoint = snapshot.get("next_allowed_checkpoint", "unknown")
    current_id = snapshot.get("current_checkpoint_id", "unknown")
    current_status = snapshot.get("current_checkpoint_status", "unknown")

    parts: list[str] = []
    if current_id != "unknown" and "complete" in current_status.lower():
        parts.append(
            f"PROJECT_STATUS marks {current_id} complete ({current_status.strip('*')})."
        )
    if next_checkpoint != "unknown":
        parts.append(f"Next allowed checkpoint in PROJECT_STATUS is {next_checkpoint}.")
    parts.append(
        "Work order follows the active path recorded in PROJECT_STATUS and master roadmap."
    )
    source_paths = [str(path), "docs/master/JARVIS_MASTER_ROADMAP.md"]
    return " ".join(parts), source_paths


def query_asks_why(raw_goal: str) -> bool:
    text = " ".join(raw_goal.strip().lower().split())
    return any(
        marker in text
        for marker in (" kyun", " kyu ", " why", "baad kyun", "ke baad kyun", "after l")
    )


def _is_graph_dependency_focus(text: str) -> bool:
    has_checkpoint = bool(re.search(r"\bl\d+\b", text)) or "checkpoint" in text
    has_depend = any(
        marker in text
        for marker in (
            "depend",
            "dependency",
            "depends on",
            "par depend",
            "pe depend",
        )
    )
    return has_depend and (has_checkpoint or "project" in text)


def _is_graph_relation_focus(text: str) -> bool:
    if "relation" not in text:
        return False
    has_target = any(
        marker in text for marker in ("file", "test", "tests", "evidence", "blocker")
    )
    has_scope = bool(re.search(r"\bl\d+\b", text)) or "graph" in text or "checkpoint" in text
    return has_target and has_scope


def _snapshot_table_field(text: str, label: str) -> str | None:
    pattern = re.compile(
        rf"\|\s*\*\*{re.escape(label)}\*\*\s*\|\s*([^|]+)\|",
        re.MULTILINE,
    )
    match = pattern.search(text)
    if match is None:
        return None
    value = match.group(1).strip()
    value = re.sub(r"\*+", "", value).strip()
    return value or None
