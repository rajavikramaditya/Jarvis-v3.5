# JARVIS v5 CLI

Practical command-line views for the Stage 2 daily assistant layer.

This is **not** a web UI. The owner-facing entry point is an **interactive terminal home** that stays open until you exit.

## Purpose

Inspect run history, approvals, memory, artifacts, preferences, tasks, and system status without reading raw JSON stores manually.

**Owner entry (interactive):**

```bash
python main.py
python main.py v5 home
```

Both open the same numbered menu. Choose **0** (or `q`) to exit cleanly.

**One-shot views** (print and exit):

```bash
python main.py v5 dashboard
python main.py v5 status
```

## Interactive home menu

When you run `python main.py` or `python main.py v5 home`, you see:

1. Certified stack summary (v5 / v4 / v3.5)
2. Current dashboard summary
3. Numbered menu:

   - 1 Dashboard
   - 2 Tasks
   - 3 Approvals
   - 4 Memory
   - 5 Artifacts
   - 6 Preferences
   - 7 Status
   - 8 Run history
   - 9 Natural language v4 example/help
   - 0 Exit

On a fresh store with no runtime data, the home screen explains why counts are zero and shows the exact command to create your first run.

## Commands

```bash
python main.py v5 home
python main.py v5 dashboard
python main.py v5 history
python main.py v5 approvals
python main.py v5 memory
python main.py v5 artifacts
python main.py v5 preferences
python main.py v5 tasks
python main.py v5 status
python main.py v5 --help
```

Shared options:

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

- Terminal UI only; no persistent web dashboard in v5.0
- Visual dashboard UX may evolve in a later stage after owner selection
