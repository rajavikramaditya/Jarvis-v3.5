# =========================================================
# FILE: core/services/legacy_runtime_retirement.py
# JARVIS v3.5 - LEGACY RUNTIME RETIREMENT GATE
# =========================================================
#
# Blocks obsolete runtime entrypoints unless explicitly allowed for
# historical tests (JARVIS_ALLOW_DEPRECATED_RUNTIME=1).
# Authoritative operator path: runtime_outcome_harness.run_goal_outcome()
# =========================================================

import os

ENV_ALLOW_DEPRECATED = "JARVIS_ALLOW_DEPRECATED_RUNTIME"

RETIRED_ENTRYPOINT_MESSAGE = (
    "{entrypoint} is retired. Use core.services.runtime_outcome_harness."
    "run_goal_outcome() via runtime_cli "
    "(python -m core.services.runtime_cli run-goal ...). "
    "The legacy chatbot stack (main.py --legacy) is removed from "
    "operator entrypoints."
)

LEGACY_MAIN_RETIRED_MESSAGE = (
    "The legacy chatbot stack (main.py --legacy) is retired. "
    "Use the authoritative runtime CLI instead: "
    "python -m core.services.runtime_cli run-goal <goal> <path> --base-dir <dir>"
)


class LegacyRuntimeRetiredError(RuntimeError):
    def __init__(self, entrypoint: str):
        message = RETIRED_ENTRYPOINT_MESSAGE.format(entrypoint=entrypoint)
        super().__init__(message)
        self.entrypoint = entrypoint


def deprecated_runtime_allowed(*, allow_deprecated: bool = False) -> bool:
    if allow_deprecated is True:
        return True
    return os.environ.get(ENV_ALLOW_DEPRECATED) == "1"


def block_deprecated_runtime(entrypoint: str, *, allow_deprecated: bool = False) -> None:
    if deprecated_runtime_allowed(allow_deprecated=allow_deprecated):
        return
    raise LegacyRuntimeRetiredError(entrypoint)
