# =========================================================
# FILE: core/services/tool_result_artifacts.py
# JARVIS v3.5 - TOOL RESULT ARTIFACT REGISTRATION
# =========================================================
#
# CONTRACT:
# - Register tool-boundary results as artifact metadata only
# - No artifact byte writes, tool execution, runtime status updates, or integrations
# =========================================================

from uuid import uuid4

from core.contracts.artifacts import ArtifactLink, ArtifactManifest, ArtifactRecord
from core.services.runtime_store import RuntimeStore


class ToolResultArtifactRegistrar:
    def __init__(self, runtime_store: RuntimeStore):
        if not isinstance(runtime_store, RuntimeStore):
            raise ValueError("runtime_store_must_be_runtime_store")
        self.runtime_store = runtime_store

    def register_result(self, action_id: str, result: dict) -> dict:
        action_id = self._require_text(action_id, "action_id")
        if not isinstance(result, dict):
            raise ValueError("result_must_be_dict")

        artifact_id = str(uuid4())
        metadata = self._metadata(action_id, result)
        artifact = ArtifactRecord(
            artifact_id=artifact_id,
            kind="trace",
            uri=f"artifact://tool-result/{artifact_id}",
            mime_type="application/json",
            sha256="0" * 64,
            bytes=0,
            producer_kind="action",
            producer_id=action_id,
            metadata=metadata,
            retention_class="runtime",
        )
        link = ArtifactLink(
            parent_id=action_id,
            child_id=artifact.artifact_id,
            relation="tool_result",
        )
        manifest = ArtifactManifest(
            artifact_ids=[artifact.artifact_id],
            metadata={
                "action_id": action_id,
                "artifact_kind": "tool_result",
            },
        )

        self.runtime_store.create_artifact(artifact)
        self.runtime_store.link_artifact(link)
        self.runtime_store.create_artifact_manifest(manifest)

        return {
            "artifact": artifact.to_dict(),
            "link": link.to_dict(),
            "manifest": manifest.to_dict(),
        }

    def _metadata(self, action_id, result):
        return {
            "action_id": action_id,
            "status": result.get("status"),
            "allowed": result.get("allowed"),
            "reason": result.get("reason"),
            "operation": result.get("operation"),
            "tool": result.get("tool"),
            "risk_level": result.get("risk_level"),
        }

    def _require_text(self, value, field_name):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"missing_{field_name}")
        return value.strip()
