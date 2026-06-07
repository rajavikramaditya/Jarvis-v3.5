# =========================================================
# FILE: core/services/action_evidence_harness.py
# JARVIS v3.5 - ACTION EVIDENCE HARNESS
# =========================================================
#
# CONTRACT:
# - Compose ReadActionExecutionAdapter + ExecutionEvidenceArtifact
# - Single callable pipeline from action to verified execution evidence artifact
# - No persistence, runtime integration, or approval mutation
# =========================================================

from core.services.execution_evidence_artifact import ExecutionEvidenceArtifact
from core.services.read_action_execution_adapter import ReadActionExecutionAdapter


class ActionEvidenceHarness:
    SERVICE_NAME = "action_evidence_harness"

    def __init__(self, adapter: ReadActionExecutionAdapter | None = None):
        if adapter is not None and not isinstance(adapter, ReadActionExecutionAdapter):
            raise ValueError("adapter_must_be_read_action_execution_adapter")
        self.adapter = adapter or ReadActionExecutionAdapter()

    def run(self, action, base_dir) -> dict:
        if base_dir is None or not str(base_dir).strip():
            raise ValueError("base_dir_required")

        adapter_result = self.adapter.execute(action, base_dir)
        artifact = ExecutionEvidenceArtifact.create(adapter_result)

        return {
            "service": self.SERVICE_NAME,
            "executed": adapter_result["executed"],
            "verified": adapter_result["verified"],
            "execution_result": adapter_result["execution_result"],
            "artifact": artifact,
        }
