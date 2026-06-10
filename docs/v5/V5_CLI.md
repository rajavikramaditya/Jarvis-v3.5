# JARVIS v5 CLI

Practical command-line views and the owner natural command shell for the Stage 2 daily assistant layer.

This is **not** a web UI.

## Owner entry (recommended)

```bash
python main.py
python main.py chat
python main.py jarvis
```

All three open the **natural command shell** — type goals and inspection commands at the `JARVIS>` prompt. No numeric IVR menu.

Example session:

```text
JARVIS> Jarvis, mere project ka next best step batao.
JARVIS> show dashboard
JARVIS> show status
JARVIS> exit
```

See `docs/v5/certification/V5_OWNER_CHAT_DEMO_TRANSCRIPT.md` for a captured demo.

## Legacy interactive menu (demoted)

The numbered menu remains available for inspection-only workflows:

```bash
python main.py v5 home
```

Choose **0** (or `q`) to exit. This is **not** the primary owner entry.

## One-shot v5 views

```bash
python main.py v5 dashboard
python main.py v5 status
python main.py v5 history
python main.py v5 approvals
python main.py v5 memory
python main.py v5 artifacts
python main.py v5 preferences
python main.py v5 tasks
python main.py v5 --help
```

## Natural command shell routing

| Input | Behavior |
|-------|----------|
| Natural goal text | v4 plan-only response (no auto execution) |
| `show dashboard` / `dashboard` | v5 dashboard summary |
| `show status` / `status` | v5 system status |
| `show tasks` / `tasks` | v5 tasks and decisions |
| `show approvals` / `approvals` | v5 approval queue |
| `show memory` / `memory` | v5 memory inspection |
| `show artifacts` / `artifacts` | v5 artifact browser |
| `show history` / `history` | v5 run history |
| `show preferences` / `preferences` | v5 owner preferences |
| `help` / `?` / `commands` | Shell help |
| `exit` / `quit` / `q` / `bye` | Exit cleanly |

Execution requests in the shell show approved command guidance only. Runtime is **not** auto-triggered.

## Shared v5 options

```bash
--store-path <path>
--memory-path <path>
--autonomy-store-path <path>
--approval-store-path <path>
--base-dir <path>
--limit 10
--json
```

Default paths (relative to `--base-dir` or current directory):

- `data/runtime/lifecycle_store.json`
- `data/runtime/memory_store.json`
- `data/runtime/autonomy_proposals.json`
- `data/runtime/approvals.json`

## Empty store guidance

When no runs exist yet, dashboard and status views show:

- why counts are zero (fresh store is normal)
- the safe starter command:

  ```bash
  python main.py run-goal read_file README.md --base-dir . --json
  ```

- where data appears after the first run (`data/runtime/`)

## Read-only default

View commands are read-only. They compose existing v5 services and hide internal packet/object dumps.

Missing or empty stores fail safely with empty summaries and honest status labels.

## Task lifecycle safety

Task controls are proposal-first:

```bash
python main.py v5 task pause <task_id> --reason "..."
python main.py v5 task resume <task_id> --reason "..."
python main.py v5 task cancel <task_id> --reason "..."
```

By default these commands **propose only** and do not mutate runtime state.

To execute through the certified runtime boundary:

```bash
python main.py v5 task pause <task_id> --reason "..." --execute
python main.py v5 task resume <task_id> --reason "..." --execute
python main.py v5 task cancel <task_id> --reason "..." --execute --approval-id <id>
```

Rules:

- cancel requires approval before execution
- unsupported runtime actions report honestly (`unsupported`, `not_executed`)
- no approval bypass
- no hidden mutation

## Known limitations

- Terminal shell only; no persistent web dashboard in v5.0
- Visual dashboard UX may evolve in a later stage after owner selection
- v4 one-shot command remains: `python main.py v4 "<goal>"`
