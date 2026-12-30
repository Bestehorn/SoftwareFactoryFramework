# Test-architect lane — design iteration 03 (delta 54477be..80a92a8)

## Iteration-02 findings

- **B5 CLOSED.** Correctness Properties AC-1.2: "With and without the flag, each SessionStart entry's `hook_started`
  and `hook_response` come before the first `system/init`, and no other event does; without the flag, no other hook
  event appears". A fake that writes SessionStart's hook events only under `--include-hook-events` fails the run
  without the flag, and an empty prefix fails both runs. requirements.md AC-1.2 now names the same pair per entry, so
  the criterion and the oracle agree.
- **B6 CLOSED.** Correctness Properties AC-1.7: "the steps `finish`, `tool`, `finish`: `CONTINUATION_CAP` + 2 (the
  count resets on the tool call); `finish`, `say`, `finish`: `CONTINUATION_CAP` + 1" and "One `finish` under
  `--max-turns 1` … with a Stop that allows: success, exit 0". Traced through D3: a fake that never resets on a tool
  call gives `CONTINUATION_CAP` + 1 on the first script; a fake that resets on every step gives `CONTINUATION_CAP` + 2
  on the second; a fake that ends as soon as `turns` reaches the limit ends `error_max_turns` on the allowing run.
  Each row fails its wrong fake.
- **C1 CLOSED.** AC-1.7 row: "The expected counts take the cap from the hooks reference ("eight times in a row",
  AC-1.7) as a literal of the test, and the fake's `CONTINUATION_CAP` equals it." The hooks reference, "Stop input",
  reads: "after stop hooks have continued the turn eight times in a row, Claude Code overrides the next block and ends
  the turn. The count of consecutive continuations resets each time Claude calls a tool." That gives the row's
  `CONTINUATION_CAP` + 1 (eight blocks continue, the ninth is overridden) and `CONTINUATION_CAP` + 2 (one block before
  the tool call, then a fresh count).

## Findings

The delta introduces no A or B. Its other oracle change, `-h` and `--help` in the AC-1.1 refusal list, fails a parser
left with argparse's help action, which prints to stdout and exits 0, on both "exit 2" and "no stdout line".

### C1 — The `--max-turns 1` row passes a fake that writes the event beyond the limit
Severity: C
Location: design.md § Correctness Properties AC-1.7
Defect: Under an always-blocking Stop, a fake that tests `turns > max_turns` instead of D3 step 2's "`turns` equals
it" writes a second assistant event, is blocked again, and still ends `error_max_turns` with exit 1, and the allowing
run succeeds for it as well, so no row sees the extra event.
Proposed-edit: replace "One `finish` under `--max-turns 1`: `error_max_turns`, `is_error` true, exit 1" with "One
`finish` under `--max-turns 1`: one assistant event, then `error_max_turns`, `is_error` true, exit 1".

### C2 — The flag clause of the AC-1.2 row leaves out StopFailure
Severity: C
Location: design.md § Correctness Properties AC-1.2
Defect: "with it, each PreToolUse and Stop entry that ran has both too" omits StopFailure, whose hook events D6 item 3
writes under the flag and AC-1.2's "the flag adding the other events' hook events" covers; no other row (AC-2.6
included) checks them, so a fake that never writes them passes.
Proposed-edit: replace "each PreToolUse and Stop entry that ran has both too" with "each PreToolUse, Stop and
StopFailure entry that ran has both too".

Residuals: none.

## Coverage

F = `test/test_fake_claude.py`, E = `test/test_e2e_layout.py`, L = `test/test_forge_suite_layout.py`.

| Criterion | Test | Oracle | Status |
|---|---|---|---|
| AC-1.1 | F | round-trip property incl. leading `-`; refusals incl. `-h`, `--help` exit 2, no stdout; stdlib AST | COVERED |
| AC-1.2 | F | kinds and D6 keys; SessionStart pair before init with and without the flag; flag events; step shape; `result` last; session_id | COVERED |
| AC-1.3 | F | once, stdin, cwd, env, dedupe, matcher, shell form, timeout | COVERED |
| AC-1.4 | F | payload keys; hooklib readers; offset seeded at 0 | COVERED |
| AC-1.5 | F | exit-2 SessionStart before init; success | COVERED |
| AC-1.6 | F | tool_result is stderr, `is_error`; no marker | COVERED |
| AC-1.7 | F | block once; `--max-turns 1` blocking and allowing; cap + 1; tool reset cap + 2; `say` cap + 1; documented literal | COVERED |
| AC-1.8 | F | `offline_guard`; import AST; non-docstring strings | COVERED |
| AC-2.1 | F | missing script, unknown action: exit 2 | COVERED |
| AC-2.2 | F | success, exit 0 | COVERED |
| AC-2.3 | F | two lines, Stop record | COVERED |
| AC-2.4 | F | three lines | COVERED |
| AC-2.5 | F | bounded wait raises `TimeoutExpired`; no result | COVERED |
| AC-2.6 | F | parametrized over the StopFailure values | COVERED |
| AC-2.7 | F | no Stop record, success | COVERED |
| AC-3.1 | E | fixture AST | COVERED |
| AC-3.2 | E; `test/test_installed_clone.py` | yield inside `with`; raising body | COVERED |
| AC-4.1 | E | names; default collection | COVERED |
| AC-4.2 | E | collected = AST set; stub hook | COVERED |
| AC-4.3 | E | ids = entries; doc block | COVERED |
| AC-4.4 | E | `skipping_outcomes`, `collection_hooks`, no `return` | COVERED |
| AC-4.5 | E | set equalities; ini pin | COVERED |
| AC-5.1 | E | L reader; no `needs`/`permissions`; no `continue-on-error` | COVERED |
| AC-5.2 | E | five `needs`, `always()`, guard, exit | COVERED |
| AC-5.3 | E | AC-5.1 and AC-5.2 oracles | COVERED |
| AC-5.4 | L; `test/test_forge_gitlab_layout.py` | file and altered copies | COVERED |
| UB-1 | E | no collection; `offline_guard` + `_no_process_start` load | COVERED |
| UB-2 | existing tests; diff | triggers, permissions, jobs, `if:` comment | COVERED |
| UB-3 | `test/cdk/test_boundaries.py` | runs-on | COVERED |
| UB-4 | `test/test_installed_clone.py`; diff | unchanged | COVERED |
| UB-5 | `test/test_toolchain_integrity.py`; diff | nothing in `src/` | COVERED |
| UB-6 | E | secrets; commands; non-docstring strings | COVERED |
| E2E | `test/e2e/e2e_session_hooks.py`, job `e2e` | D9 problems, timeout caught and decoded | COVERED |

All 33 rows are COVERED and none is a GAP.

A: 0, B: 0, C: 2, D: 0

CLEAN

Verdict: READY
