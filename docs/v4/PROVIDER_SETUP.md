# JARVIS v4 — Reasoning Provider Setup (Phase 3)

Optional configuration for a real reasoning provider. This is **not** required for the certified v3.5 operator path and **does not** enable user-facing assistant behavior yet.

---

## Status

| Topic | Behavior |
|-------|----------|
| v3.5 runtime | Unchanged — no provider calls on `run_goal_outcome` |
| v4 intelligence | Unavailable unless provider is configured and later phases wire it |
| Tests | No API key or network required |
| Provider | Optional OpenAI-compatible HTTP endpoint |

If no provider is configured, JARVIS returns a structured **provider unavailable** result. It does not pretend to reason.

---

## Environment Variables

Set these in your shell or deployment environment. The authoritative v3.5 CLI does **not** load `.env` files automatically.

| Variable | Required | Description |
|----------|----------|-------------|
| `JARVIS_V4_REASONING_ENABLED` | No | `true` / `1` to enable provider layer |
| `JARVIS_V4_REASONING_BASE_URL` | When enabled | Base URL, e.g. `https://api.example.test` |
| `JARVIS_V4_REASONING_API_KEY` | When enabled | Bearer token for the endpoint |
| `JARVIS_V4_REASONING_MODEL` | When enabled | Model name sent to the endpoint |
| `JARVIS_V4_REASONING_PROFILE_ID` | No | Profile id (default: `default`) |
| `JARVIS_V4_REASONING_TIMEOUT_MS` | No | Request timeout in ms (default: `30000`) |
| `JARVIS_V4_REASONING_MAX_TOKENS` | No | Max completion tokens (default: `1024`) |
| `JARVIS_V4_REASONING_FALLBACK_MODE` | No | `fake` (default) or `none` |
| `JARVIS_V4_REASONING_CHAT_PATH` | No | Chat completions path (default: `/v1/chat/completions`) |

---

## Example (PowerShell)

```powershell
$env:JARVIS_V4_REASONING_ENABLED = "true"
$env:JARVIS_V4_REASONING_BASE_URL = "https://your-openai-compatible-host"
$env:JARVIS_V4_REASONING_API_KEY = "your-key-here"
$env:JARVIS_V4_REASONING_MODEL = "your-model-name"
```

Do **not** commit API keys. Use environment injection or a local secret store.

---

## Safe Fallback

When `JARVIS_V4_REASONING_FALLBACK_MODE=fake` (default):

1. Primary HTTP provider is attempted when configuration is complete.
2. On failure or timeout, a deterministic fake provider may supply a fallback payload.
3. Result status is **`fallback`**, not primary success — JARVIS does not claim cloud reasoning succeeded.

When fallback mode is `none`, primary failures return structured errors only.

---

## Architecture Boundary

Higher layers must use:

- `load_provider_config()`
- `check_provider_availability()`
- `create_reasoning_provider()` / `invoke_configured_reasoning_provider()`

They must **not** import HTTP adapter code directly.

Implementation lives under:

- `core/contracts/v4/provider_config.py`
- `core/services/v4/provider_config.py`
- `core/services/v4/openai_compatible_provider.py`
- `core/services/v4/reasoning_provider_runtime.py`

---

## Tests

Provider tests use mocked HTTP only:

```bash
python -m unittest tests.test_v4_provider_config -v
```

No real API key or network access is required.
