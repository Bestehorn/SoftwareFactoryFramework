# Test-architect lane — design iteration 01 (spec at d249a04)

### B1 — D1's argparse refuses a `-p` value that begins with `-`
Severity: B
Location: design.md § D1; § Correctness Properties AC-1.1
Defect: argparse reads a one-token prompt such as `-x` or `--verbose` as an option, but `session_builder.arguments` puts any `plan.prompt` after `-p`. The AC-1.1 property over generated prompt text therefore fails, or its author narrows the domain.
Material-because: AC-1.1 ("accept every argument list `session_builder.arguments` builds") is contradicted for those prompts.
Evidence: `test/client_contract/session_builder.py` `arguments`. In the venv (Python 3.14.2), `parse_args(['-p','-x'])` and `parse_args(['-p','--verbose'])` raise `argument -p: expected one argument`.
Proposed-edit: D1, first bullet: "`-p <prompt>` is required. The token after `-p` is the prompt whatever its first character, so `parse_arguments` takes the `-p` pair out before argparse parses the rest." AC-1.1 row: "generated plans (any prompt text, a leading `-` included, …)".

### B2 — AC-1.2's oracle checks order and session id, not kinds and keys
Severity: B
Location: design.md § Correctness Properties AC-1.2
Defect: A fake that writes `{"type":"system","subtype":"init","session_id":S}` and a `result` with no keys passes. No row checks how a `say`, `finish` or `tool` step appears in the stream.
Material-because: AC-1.2's "stream-json events of the documented kinds and keys" is not tested.
Evidence: § D6 lists each kind's keys, and the AC-1.2 row names none of them. The AC-2.2 and AC-1.7 rows check only `is_error` and `subtype`.
Proposed-edit: append to the AC-1.2 row: "Each event's kind is one D6 names, and the event holds every key D6 lists for that kind (`uuid` on every event). Each `say`/`finish` step is one `assistant` text event with its text. Each `tool` step is one `assistant` `tool_use` event followed by one `user` `tool_result` event."

### B3 — AC-2.5's oracle passes on a fake that exits by itself
Severity: B
Location: design.md § Correctness Properties AC-2.5
Defect: "Still running after its stream shows the events" is one look right after a read. A fake that writes no `result` and exits 0 a moment later is still running at that instant. The `terminate` half then finds no `result` either, so the test passes.
Material-because: AC-2.5 ("SHALL not exit until a signal ends it") cannot fail.
Proposed-edit: "`hang`: once its stream shows the events before the step, the process is still running after a bounded wait (`wait(timeout=…)` raises `TimeoutExpired`). After `terminate`, …".

### B4 — "no string naming `credentials`" fails on the verifier's kept docstring
Severity: B
Location: design.md § Correctness Properties UB-6 (and AC-1.8)
Defect: If every string counts, the check fails on `verify_deployed_runner.py`, whose module docstring D10 keeps ("needs no credentials").
Material-because: UB-6. Read one way, the oracle fails on code the design keeps.
Evidence: `test/e2e/e2e_runner_deployed.py` module docstring; L `string_constants` ("every string constant … but its docstrings").
Proposed-edit: UB-6 row: "No module under `test/e2e/` holds a non-docstring string constant naming `credentials` (L's `string_constants`)." Use the same wording in the AC-1.8 row.

### C1 — AC-4.2's one-process oracle is a stub check only
Severity: C
Location: § Correctness Properties AC-4.2
Defect: The hook order matters. `xdist/plugin.py` `pytest_cmdline_main` sets `dist` and `tx` from a non-zero `numprocesses`, so the conftest hook has to run first, and the stub check does not cover that order. A collect-only run cannot show it either, because `pytest_configure` returns under `collectonly`.
Proposed-edit: add "and `E2E_GROUP_ARGUMENTS` with `-n 2 -k <no test name>` starts no xdist worker".

### C2 — AC-5.1's "no `continue-on-error`" should cover the steps
Severity: C
Location: § Correctness Properties AC-5.1
Defect: A step-level `continue-on-error` on the group step would make the job report `success` with a red scenario, and AC-5.2's check would still pass. The precedents check every step: `test_framework_install_ci_job.py` `command_problems` and L `test_the_forge_job_runs_beside_verify`.
Proposed-edit: "no `needs`, and neither the job nor any step has `continue-on-error`".

### C3 — `transcript_tool_calls_since` answers None at its first look
Severity: C
Location: § Correctness Properties AC-1.4
Defect: `hooklib.transcript_tool_calls_since` returns None while its `.offset` marker is unset (`previous < 0`).
Proposed-edit: "After a tool step, `transcript_tool_calls_since` with its `<counter>.offset` seeded at 0 counts it".

### C4 — AC-1.8's "every path it makes is under `tmp_path`" has no mechanism
Severity: C
Location: § Correctness Properties AC-1.8
Defect: AC-1.8 does not ask for it, and the row says nothing about how it is checked.
Proposed-edit: delete ", and every path it makes is under `tmp_path`".

### D1 — The verifier's docstring keeps a false sentence
Severity: D
Location: design.md § D10
Defect: The docstring also says that `test/e2e/pytest.ini` collects this module, which stops being true after the rename.
Proposed-edit: "Its run line, and its sentence naming the configuration that collects it, are restated."

## Coverage

D9 checked against the code. `gate_session_register.run` logs `SEEDED` with `run={run_id} source={source}`. `gate_issue_loop.run` logs `ALLOW` with `run={sid[:8]} Status='NOT_STARTED' is idle` (`IDLE_STATUSES`; `resolve_run_dir` gives OWNED). `gate_no_idle_wait.run` logs the exact ALLOW text. `hooks.dispatch` runs every Stop gate, and `session-verdict` and `spec-stop-gate` allow a seeded run, so the scenario's exit-0 oracle can be met. Nothing skips or deselects. Every default test runs under `offline_guard`.

F = `test/test_fake_claude.py`, E = `test/test_e2e_layout.py`.

| Criterion | Test | Oracle | Falsifiable |
|---|---|---|---|
| AC-1.1 | F | round-trip property; refusals exit 2; stdlib AST | yes (B1) |
| AC-1.2 | F | JSON lines, order, session_id | partly (B2) |
| AC-1.3 | F | recorder: once, stdin, cwd, env, dedupe, matcher, shell, timeout | yes |
| AC-1.4 | F | payload keys; hooklib readers | yes (C3) |
| AC-1.5 | F | exit-2 SessionStart, then init; success | yes |
| AC-1.6 | F | tool_result is stderr; no marker | yes |
| AC-1.7 | F | block once; max turns; cap + 1 | yes |
| AC-1.8 | F | offline_guard; import AST | yes (B4) |
| AC-2.1 | F | missing script, unknown action: exit 2 | yes |
| AC-2.2 | F | success, exit 0 | yes |
| AC-2.3 | F | two lines, Stop record | yes |
| AC-2.4 | F | three lines | yes |
| AC-2.5 | F | still running; no result | no (B3) |
| AC-2.6 | F | over the 11 documented values | yes |
| AC-2.7 | F | no Stop record, success | yes |
| AC-3.1 | E | fixture AST | yes |
| AC-3.2 | E; test_installed_clone.py | yield inside with; raising body | yes |
| AC-4.1 | E | names; default collection | yes |
| AC-4.2 | E | collected = AST set; stub hook | yes (C1) |
| AC-4.3 | E | ids = entries; doc block | yes |
| AC-4.4 | E | skipping_outcomes, hooks, no return | yes |
| AC-4.5 | E | set equalities; ini pin | yes |
| AC-5.1 | E | L reader on `e2e` | yes (C2) |
| AC-5.2 | E | needs, always(), guard, exit | yes |
| AC-5.3 | E | AC-5.1 and AC-5.2 checks | yes |
| AC-5.4 | forge layout tests | file and altered copies | yes |
| UB-1 | E | none collected; guarded load | yes |
| UB-2 | existing tests; diff | triggers, permissions, jobs | yes |
| UB-3 | test/cdk/test_boundaries.py | runs-on | yes |
| UB-4 | test_installed_clone.py; diff | unchanged | yes |
| UB-5 | test_toolchain_integrity.py; diff | nothing in src/ | yes |
| UB-6 | E | secrets; commands; strings | yes (B4) |
| E2E | e2e_session_hooks.py, job `e2e` | D9 problems | yes |

COVERED: 33. GAP: 0. AC-2.5's oracle cannot fail (B3), and AC-1.2's is partial (B2).

Verdict: NOT-READY — NOT-CLEAN (0 A, 4 B)

A: 0, B: 4, C: 4, D: 1
