# JARVIS v4 — User-Facing Text Interface (Phase 9)

Natural-language goals through the main CLI:

```bash
python main.py v4 "Jarvis, mere project ka next best step batao."
python main.py v4 "Delete old files from the repo."
```

Optional flags:

- `--json` — structured summary (no internal packet dump)
- `--debug` — provider/planning debug lines
- `--execute --base-dir <dir>` — submit eligible read-only plans via v3.5 `run_goal_outcome()`

---

## Limitations

- Not a chatbot; one goal per command
- No tool selection (Phase 10), research workflow (Phase 11), or coding workflow (Phase 12)
- Blocked or approval-gated goals do not auto-execute
- Goal completion is not claimed unless v3.5 runtime executes and verifies

Provider setup: `docs/v4/PROVIDER_SETUP.md`
