# JARVIS v5 CLI

Practical command-line views for the Stage 2 daily assistant layer.

This is **not** the final visual dashboard. The owner-facing dashboard UX will be decided later; this CLI proves data and workflows first.

## Purpose

Inspect run history, approvals, memory, artifacts, preferences, tasks, and system status without reading raw JSON stores manually.

**Owner entry:** `python main.py` (no arguments) shows a friendly home screen and a small dashboard preview. Use `python main.py v5 dashboard` for the full daily assistant view.

## Commands

```bash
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

- No web UI or voice in this phase
- Lifecycle CLI does not replace autonomy approval workflows
- Final dashboard look/UX is pending owner discussion
