# =========================================================
# FILE: core/services/read_execution_verifier.py
# JARVIS v3.5 - READ EXECUTION VERIFIER
# =========================================================
#
# CONTRACT:
# - Deterministic verification of read-only execution results only
# - Produces structured pass/fail evidence; no persistence or execution
# - No provider invocation, runtime, or approval integration
# =========================================================

VERIFIABLE_OPERATIONS = {
    "exists",
    "read_file",
    "list_folder",
}


class ReadExecutionVerifier:
    SERVICE_NAME = "read_execution_verifier"

    def verify(self, execution_result) -> dict:
        if not isinstance(execution_result, dict):
            return self._failed("execution_result_must_be_dict", evidence={})

        provider_result = execution_result.get("provider_result")
        if not isinstance(provider_result, dict):
            return self._failed(
                "missing_provider_result",
                evidence={"bridge_status": execution_result.get("status")},
            )

        provider_status = provider_result.get("status")
        operation = provider_result.get("operation")

        if provider_status == "blocked":
            return self._failed(
                "provider_blocked",
                evidence={
                    "operation": operation,
                    "provider_status": provider_status,
                    "provider_reason": provider_result.get("reason"),
                },
            )

        if provider_status != "executed":
            return self._failed(
                "provider_not_executed",
                evidence={
                    "operation": operation,
                    "provider_status": provider_status,
                },
            )

        if operation not in VERIFIABLE_OPERATIONS:
            return self._failed(
                "operation_not_verifiable",
                evidence={"operation": operation},
            )

        data = provider_result.get("data")
        if not isinstance(data, dict):
            return self._failed(
                "missing_provider_data",
                evidence={"operation": operation},
            )

        if operation == "exists":
            return self._verify_exists(data)

        if operation == "read_file":
            return self._verify_read_file(data)

        return self._verify_list_folder(data)

    def _verify_exists(self, data: dict) -> dict:
        if "exists" not in data or not isinstance(data["exists"], bool):
            return self._failed(
                "exists_result_missing",
                evidence={"operation": "exists"},
            )

        return self._passed(
            "exists_result_present",
            evidence={"operation": "exists", "exists": data["exists"]},
        )

    def _verify_read_file(self, data: dict) -> dict:
        content = data.get("content")
        if not isinstance(content, str):
            return self._failed(
                "read_file_content_missing",
                evidence={"operation": "read_file"},
            )

        return self._passed(
            "read_file_content_present",
            evidence={
                "operation": "read_file",
                "bytes": data.get("bytes", len(content.encode("utf-8"))),
            },
        )

    def _verify_list_folder(self, data: dict) -> dict:
        items = data.get("items")
        if not isinstance(items, list):
            return self._failed(
                "list_folder_items_missing",
                evidence={"operation": "list_folder"},
            )

        return self._passed(
            "list_folder_items_present",
            evidence={"operation": "list_folder", "item_count": len(items)},
        )

    def _passed(self, reason: str, evidence: dict) -> dict:
        return {
            "service": self.SERVICE_NAME,
            "verified": True,
            "status": "passed",
            "reason": reason,
            "evidence": evidence,
        }

    def _failed(self, reason: str, evidence: dict) -> dict:
        return {
            "service": self.SERVICE_NAME,
            "verified": False,
            "status": "failed",
            "reason": reason,
            "evidence": evidence,
        }
