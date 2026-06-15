# STAGE 2I CLEAN RESPONSE RENDERER AUDIT

## Purpose

Audit the current normal chat response rendering path and identify where diagnostic/proof-style output is being added. This is S2I-M0 only: no runtime behavior change, no tests changed, no implementation of S2I-M1.

## Current repo state

- Branch from preflight: `checkpoint-01-semantic-memory-foundation`.
- Latest commit from preflight: `9ad14a4 docs: authorize stage 2i clean normal chat response layer`.
- `v5.0.0` tag from preflight: absent.
- `PROJECT_STATUS.md` preflight line count: 93.
- Roadmap section `Stage 2I - Clean Normal Chat Response Layer` authorizes S2I-M0 as a read-only renderer/path mapping audit and one new audit file.
- Stage 2F remains COMPLETE AND ACCEPTED.
- Stage 2G remains ACCEPTED_WITH_NOTES.
- Stage 2H remains ACCEPTED_WITH_NOTES.
- Clean normal chat UX is not accepted yet.
- Release/tag remains blocked.

Repository evidence note: the top comment in `main.py` still says default delegates to `runtime_cli`, but the executable code sends no-argument `python main.py` into `run_chat_shell()`. Code evidence is treated as current behavior.

## Current normal chat output problem

The current default normal chat path renders useful safety/provenance data, but it is presented as diagnostic/proof text in owner-facing replies. Examples include `Reflex signal`, `Goal type`, `Interpreted goal`, `Answer source`, `Learned`, `Authority`, `Runtime called`, and `Next action`.

This is expected historical behavior from Stage 2G/2H safety work, but it is the UX problem Stage 2I is authorized to address. S2I-M0 does not change this behavior.

## Response rendering entrypoints found

- `main.py:20-24`: no-argument `python main.py` imports `run_chat_shell()` from `core.services.v5.chat_shell` and launches the v5 owner chat shell.
- `main.py:38-41`: `python main.py chat` and `python main.py jarvis` also launch `run_chat_shell()`.
- `main.py:44-46`: `python main.py v4 ...` delegates to `core.services.v4.text_cli.v4_cli_main()`.
- `main.py:48-50`: `python main.py v5 ...` delegates to the v5 CLI surface, not the normal chat response composer.
- `main.py:52-69`: other launcher commands delegate to `core.services.runtime_cli.cli_main()`.
- `core/services/v5/chat_shell.py:162`: `run_chat_shell()` renders the shell banner/help/views and loops on owner input.
- `core/services/v5/chat_shell.py:216-229`: non-view natural chat lines call `process_v4_goal_text(...)`.
- `core/services/v4/text_cli.py:2957`: `v4_cli_main()` is the direct v4 text CLI entrypoint.
- `core/services/v4/text_cli.py:2977-3039`: `memory project-os ...` commands route to `project_memory_os_command_surface` and print explicit proof/status surfaces.
- `core/services/v4/text_cli.py:3267-3443`: normal v4 CLI goals parse Stage 2H flags, run the v4 pipeline, then choose recall output, memory answer output, or `render_user_response(...)`.
- `core/services/v4/text_cli.py:4040-4153`: `process_v4_goal_text()` performs the same normal chat rendering path for the v5 shell, but with `execute_runtime=False`.
- `core/services/v4/text_interface.py:59-80`: `render_user_response()` calls `compose_owner_response()` and appends tool/research/coding/learning summaries.
- `core/services/v4/text_interface.py:169-197`: `_render_debug_response()` appends the explicit `Debug:` block when `debug=True`.
- `core/services/v4/response_composer.py:499-526`: `compose_owner_response()` chooses provider unavailable, clarification, error, answer, or plan body.

## Diagnostic/proof fields source map

| Field/output | Current source | Notes |
|---|---|---|
| `Reflex signal` | `core/services/v4/response_composer.py:1071-1102` | `_render_unlearned_reflex_limitation()` renders reflex-only diagnostics in answer mode. |
| `Goal type` | `response_composer.py:714`, `745`, `846`, `970`, `1028`, `1088`, `1171` | Rendered across provider, identity, status, capability, degraded, reflex, and plan responses from `result.goal_intake_summary`. |
| `Interpreted goal` | `response_composer.py:1029`, `1089`; plan uses `Understood goal` at `1170` | Diagnostic representation of intake interpretation. |
| `Answer source` | `response_composer.py:715`, `746`, `847`, `971`, `1030`, `1090`; memory recall at `175`; project memory answer at `project_memory_os_command_surface.py:1397` | Proof/provenance label is mixed into default answer bodies. |
| `Learned` | `response_composer.py:1091` | Reflex-only limitation hardcodes `Learned: false` from blank-brain metadata. |
| `Authority` | `response_composer.py:1092` | Reflex-only limitation renders `authority` metadata. |
| `Runtime called` | `response_composer.py:717`, `750`, `850`, `974`, `1032`, `1094`, `1121`, `1136`, `1160`, `1188` | Rendered from `result.runtime_called`, except clarification hardcodes `no`. |
| `Next action` | `response_composer.py:722`, `752`, `852`, `976`, `1034`, `1102`, `1123`, `1139`, `1149`, `1161`, `1199` | All call `default_next_action()` or provider plan next action. |
| `Debug:` / `response_mode` / provider diagnostics | `core/services/v4/text_interface.py:169-197` | Explicit `--debug` path only. |
| `Memory intent preview` proof fields | `core/services/v4/text_cli.py:3587-3608` | Appended only with `--memory-intent-preview`. |
| `Normal chat retrieval preview` proof fields | `core/services/v4/text_cli.py:3611-3707` | Appended only with `--memory-retrieval-preview`; includes evidence counts and safety flags. |
| `Normal chat restricted memory answer` | `core/services/v4/text_cli.py:3737-3914` | `--memory-answer` path wraps `Project Memory OS Answer` text, including proof fields. |
| `Normal chat memory safety guard` | `core/services/v4/text_cli.py:3796-3813` | Appended only when `--memory-safety-guard` is present on memory answer path. |
| `Normal chat memory correction preview/confirm` | `core/services/v4/text_cli.py:3916-4037` | Stage 2H correction paths are proof-oriented and flag-gated. |
| `Project Memory OS` proof/status surfaces | `core/services/v4/project_memory_os_command_surface.py:505`, `565`, `752`, `790`, `818`, `1141`, `1383`, `1619` | Stage 2G explicit command outputs are proof surfaces and should remain available. |

## Current mode behavior

- Default `python main.py`: launches the v5 chat shell and prints shell banner/help-oriented text. Natural owner input is routed through `process_v4_goal_text()` with no explicit response mode control.
- `python main.py chat` / `python main.py jarvis`: same v5 chat shell path as default.
- `python main.py v4 "<goal>"`: direct v4 path. Without `--json` or `--debug`, it still renders proof-style owner response bodies through `render_user_response()` and `compose_owner_response()`.
- `python main.py v4 "<goal>" --debug`: explicit debug path appends a `Debug:` block from `_render_debug_response()`.
- `python main.py v4 "<goal>" --json`: structured JSON response from `render_json_response()`.
- Stage 2H memory flags are opt-in, but their outputs are proof-oriented:
  - `--memory-intent-preview` appends intent and safety proof fields.
  - `--memory-retrieval-preview` appends retrieval evidence and safety proof fields.
  - `--memory-answer` returns `Normal chat restricted memory answer` and, when supported, nests the Stage 2G `Project Memory OS Answer` proof surface.
  - `--memory-safety-guard` appends guard details to the memory answer path.
  - `--memory-correction-preview` / `--memory-correction-confirm` render correction proof blocks.
- Stage 2G `memory project-os ...` commands are explicit proof/status command surfaces, not clean normal chat.

## Proposed S2I response mode contract

Future S2I modes should be a renderer contract, not a new source of truth:

- `normal`: clean user-facing answer only. It may include a concise limitation or `UNKNOWN` when needed, but should not print raw proof labels, diagnostic flags, routing internals, or provenance blocks by default.
- `proof`: answer plus evidence/provenance required for owner verification. This mode should preserve Stage 2G/2H evidence, memory source labels, safety guard proof, and no-provider/no-persistence boundaries.
- `debug`: full engineering diagnostics, including current `Debug:` block, response mode, provider status, fallback status, runtime eligibility, and low-level routing fields.

Contract constraints:

- No assistant knowledge hardcoded into Python renderers.
- Provider/LLM may supply answer text but must not own memory truth, project truth, policy, approval, or execution.
- Confirmed memory only remains mandatory for memory-backed answers.
- Unsupported memory answers must still return `UNKNOWN` rather than inventing.
- Proof/debug modes must preserve enough evidence to satisfy Stage 2G/2H safety acceptance notes.

## Safe S2I-M1 integration seam

The safest S2I-M1 seam is the existing v4 response rendering boundary:

1. Add a response mode parameter at `core/services/v4/text_interface.render_user_response(...)` and carry it into `core/services/v4.response_composer.compose_owner_response(...)`.
2. Let `core/services/v4/text_cli.v4_cli_main()` map `--debug` to `debug`, future proof selection to `proof`, and default to `normal`.
3. Let `core/services/v4/text_cli.process_v4_goal_text()` default to `normal` for the v5 chat shell.
4. Preserve explicit Stage 2G `memory project-os ...` outputs as proof command surfaces unless a later checkpoint explicitly wraps them.
5. For Stage 2H memory flags, keep flag-gated proof output until S2I-M2..M5 re-home clean/proof/debug behavior under the contract.

This seam avoids changing the v3.5 runtime lifecycle, approvals, verification, memory persistence, or launcher routing.

## Files likely needed for S2I-M1

- `core/services/v4/text_interface.py`
- `core/services/v4/response_composer.py`
- `core/services/v4/text_cli.py`
- `core/services/v5/chat_shell.py`
- `tests/test_v4_text_cli.py`

Possible only if explicitly authorized by S2I-M1 scope:

- `core/services/v4/project_memory_os_command_surface.py`, if proof-mode wrapping requires separating restricted answer text from proof blocks.

## Files forbidden for S2I-M1

- `AGENTS.md`
- `docs/master/JARVIS_MASTER_ROADMAP.md`
- `docs/master/JARVIS_MASTER_BLUEPRINT.md`
- v3.5 runtime lifecycle, event log, approvals, verification, replay gate, and controlled-autonomy kernel files.
- Memory backend/store schema files and persistence paths.
- Stage 2G `project_memory_os_command_surface.py` unless S2I-M1 explicitly authorizes touching the proof command surface.
- Broad test suites or unrelated tests outside targeted response-mode coverage.
- Release/tag artifacts.
- Phantom JSONL paths.

## Risks

- Current tests assert proof-style lines such as `Goal type`, `Runtime called`, `confirmed_memory_only`, and `provider_tool_internet`; S2I-M1 will need targeted test updates when behavior changes are authorized.
- Cleaning normal output could accidentally hide required safety boundaries if proof/debug modes are not preserved.
- The v5 chat shell currently has no response-mode selector, so S2I-M1 must define how owner selects proof/debug from shell usage or keep proof/debug at CLI level first.
- `--memory-answer` currently nests Stage 2G `Project Memory OS Answer` proof text inside the Stage 2H normal chat memory answer path; clean normal memory answers need careful separation from evidence text.
- The `main.py` header comment disagrees with executable default behavior; changing that comment is not authorized in S2I-M0.

## Stop conditions

Stop and request owner decision if S2I-M1 requires:

- Runtime code changes outside the approved renderer seam.
- Test changes outside targeted response-mode coverage.
- Roadmap, blueprint, AGENTS, or contract changes.
- Memory backend redesign, persistence changes, or hidden auto-save/auto-confirm.
- Provider/tool/internet truth expansion.
- Release/tag work.
- Unclear evidence for where a visible field is generated.

For S2I-M0 specifically, any required runtime code change would be `OWNER_DECISION_REQUIRED`.

## Owner-visible proof plan

S2I-M0 proof is documentation and repository evidence only:

- This audit file records entrypoints, diagnostic/proof source map, current mode behavior, proposed contract, seams, risks, and stop conditions.
- `PROJECT_STATUS.md` records S2I-M0 completion, files changed, validation commands, blockers, and S2I-M1 as next allowed checkpoint.
- Validation is limited to the owner-authorized commands: `git diff --stat`, `git diff --numstat`, `PROJECT_STATUS.md` line count, `git status --short`, and `git tag -l v5.0.0`.
- No runtime behavior changed.
- No runtime tests were run.
