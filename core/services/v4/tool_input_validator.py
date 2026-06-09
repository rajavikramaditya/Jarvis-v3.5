# =========================================================
# FILE: core/services/v4/tool_input_validator.py
# JARVIS v4 - TOOL INPUT VALIDATION (Phase 10)
# =========================================================

def validate_required_inputs(
    metadata: dict,
    provided_inputs: dict,
) -> tuple[dict, list[str]]:
    required = list(metadata.get("required_inputs") or [])
    merged = dict(metadata.get("default_inputs") or {})
    merged.update(provided_inputs or {})

    missing = []
    for key in required:
        value = merged.get(key)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(key)

    return merged, missing
