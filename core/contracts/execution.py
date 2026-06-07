# =========================================================
# FILE: core/contracts/execution.py
# JARVIS v3.5 - FOUNDATION EXECUTION CONTRACTS
# =========================================================
#
# CONTRACT:
# - Durable provider invoke contract shapes only
# - No runtime integration, tool execution, or provider invocation
# - No user I/O and no import-time filesystem writes
# =========================================================

from dataclasses import dataclass, field

AUTHORIZATION_STATUSES = {
    "authorized",
    "blocked",
}


def _require_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload_must_be_dict")


def _require_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing_{field_name}")
    return value.strip()


def _require_bool(value, field_name):
    if not isinstance(value, bool):
        raise ValueError(f"{field_name}_must_be_bool")
    return value


def _require_metadata(value):
    if not isinstance(value, dict):
        raise ValueError("metadata_must_be_dict")
    return dict(value)


def _validate_authorization_status(value):
    normalized = _require_text(value, "authorization_status")
    if normalized not in AUTHORIZATION_STATUSES:
        raise ValueError("invalid_authorization_status")
    return normalized


@dataclass
class ProviderInvokeContract:
    invoke_id: str
    action_id: str
    derived_operation: str
    derived_tool_name: str
    authorization_status: str
    review_only: bool = True
    executable: bool = False
    executed: bool = False
    execution_complete: bool = False
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        self.invoke_id = _require_text(self.invoke_id, "invoke_id")
        self.action_id = _require_text(self.action_id, "action_id")
        self.derived_operation = _require_text(self.derived_operation, "derived_operation")
        self.derived_tool_name = _require_text(
            self.derived_tool_name,
            "derived_tool_name",
        )
        self.authorization_status = _validate_authorization_status(
            self.authorization_status,
        )
        self.review_only = _require_bool(self.review_only, "review_only")
        self.executable = _require_bool(self.executable, "executable")
        self.executed = _require_bool(self.executed, "executed")
        self.execution_complete = _require_bool(
            self.execution_complete,
            "execution_complete",
        )
        self.metadata = _require_metadata(self.metadata)

        if self.review_only is not True:
            raise ValueError("provider_invoke_contract_must_be_review_only")

        if self.executable is not False:
            raise ValueError("provider_invoke_contract_must_not_be_executable")

        if self.executed is not False:
            raise ValueError("provider_invoke_contract_must_not_claim_executed")

        if self.execution_complete is not False:
            raise ValueError(
                "provider_invoke_contract_must_not_claim_execution_complete",
            )

    def to_dict(self):
        return {
            "invoke_id": self.invoke_id,
            "action_id": self.action_id,
            "derived_operation": self.derived_operation,
            "derived_tool_name": self.derived_tool_name,
            "authorization_status": self.authorization_status,
            "review_only": self.review_only,
            "executable": self.executable,
            "executed": self.executed,
            "execution_complete": self.execution_complete,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, payload):
        _require_payload(payload)
        return cls(
            invoke_id=payload.get("invoke_id"),
            action_id=payload.get("action_id"),
            derived_operation=payload.get("derived_operation"),
            derived_tool_name=payload.get("derived_tool_name"),
            authorization_status=payload.get("authorization_status"),
            review_only=payload.get("review_only", True),
            executable=payload.get("executable", False),
            executed=payload.get("executed", False),
            execution_complete=payload.get("execution_complete", False),
            metadata=payload.get("metadata", {}),
        )
