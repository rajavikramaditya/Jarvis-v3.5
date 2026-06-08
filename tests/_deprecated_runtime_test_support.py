# Test-only helper: allow historical deprecated runtime paths during unittest runs.

import os

from core.services.legacy_runtime_retirement import ENV_ALLOW_DEPRECATED

_prev_allow = None


def enable_deprecated_runtime_for_tests() -> None:
    global _prev_allow
    _prev_allow = os.environ.get(ENV_ALLOW_DEPRECATED)
    os.environ[ENV_ALLOW_DEPRECATED] = "1"


def restore_deprecated_runtime_for_tests() -> None:
    global _prev_allow
    if _prev_allow is None:
        os.environ.pop(ENV_ALLOW_DEPRECATED, None)
    else:
        os.environ[ENV_ALLOW_DEPRECATED] = _prev_allow
    _prev_allow = None
