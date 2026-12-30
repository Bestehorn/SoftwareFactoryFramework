# Test-architect lane — design iteration 02 (delta d249a04..54477be)

## Iteration-01 B findings

- **B1 CLOSED.** D1: "It takes the token after `-p` as the prompt, verbatim whatever its first character, before
  `argparse` parses the rest, so a prompt starting with `-` is accepted." Correctness Properties AC-1.1: "for generated
  plans (any prompt text, a leading `-` included, …)". `session_builder.arguments` puts `-p <prompt>` straight after
  the program, the order D1 accepts.
- **B2 CLOSED.** Correctness Properties AC-1.2: "Every stdout line is a JSON object of a kind D6 names, holding every
  key D6 lists for its kind, hook events included … Each `say` and `finish` step is one `assistant` text event with
  its text; each `tool` step is one `assistant` `tool_use` event, then one `user` `tool_result` event."
- **B3 CLOSED.** Correctness Properties AC-2.5: "once the stream shows the events before the step, a bounded
  `wait(timeout=…)` raises `TimeoutExpired`." A fake that exits by itself makes `wait` return, so the row fails on it.
- **B4 CLOSED.** Correctness Properties UB-6 and AC-1.8: "no non-docstring string constant naming `credentials` (L's
  `string_constants`)". `test/test_forge_suite_layout.py` `string_constants` drops `docstring_constants`; the only
  string under `test/e2e/` naming `credentials` is the verifier's module docstring.

## Findings

### B5 — AC-1.2's oracle passes a fake that writes no SessionStart hook events without the flag
Severity: B
Location: design.md § Correctness Properties AC-1.2
Defect: "With or without the flag, only SessionStart hook events come before the first `system/init`" also holds when
nothing comes before `system/init`. A fake that writes SessionStart's `hook_started`/`hook_response` only under
`--include-hook-events` (D4 as it stood at d249a04) passes. The AC-1.5 row names no flag state, and D9 passes the flag.
Material-because: the restated AC-1.2 (SessionStart's hook events precede `system/init` "with or without
`--include-hook-events`") is not tested, so the R3 fix could regress and no test would fail.
Proposed-edit: in the AC-1.2 row, replace "With or without the flag, only SessionStart hook events come before the
first `system/init`; without it, no other hook event appears." with "With and without the flag, each SessionStart
entry's `hook_started` and `hook_response` come before the first `system/init`, and no other event does; without the
flag, no other hook event appears."

### B6 — AC-1.7's oracle does not test the two clauses R1 restated
Severity: B
Location: design.md § Correctness Properties AC-1.7
Defect: No row script has a `tool` step, so a fake that never resets `continuations` on a tool call (D3 "A `tool`
step resets `continuations`") passes. "A Stop that always blocks, with `--max-turns`" gives `error_max_turns` whether
the end comes when an assistant event is needed beyond the limit (D3 step 2) or as soon as the limit is reached, so an
off-by-one fake also passes. The AC-1.1 plan shapes use `MAX_TURNS_REPLY`, which exceeds a one-step script's
assistant-event count, so they do not test the limit either.
Material-because: AC-1.7's "`CONTINUATION_CAP` times in a row since the last tool call" and "an assistant event
beyond `--max-turns` of them", both added in this delta, have no oracle that fails on the wrong reading.
Proposed-edit: append to the AC-1.7 row: "A Stop that always blocks, with no limit, and the steps `finish`, `tool`,
`finish`: `CONTINUATION_CAP` + 2 Stop records, then success; with `say` in place of `tool`: `CONTINUATION_CAP` + 1. A
one-step `finish` script under a `--max-turns` equal to its assistant-event count, with a Stop that allows: success,
exit 0."

### C1 — No row checks `CONTINUATION_CAP` against the client's cap
Severity: C
Location: design.md § Correctness Properties AC-1.7
Defect: The row counts Stop records against the fake's own constant, so a fake whose cap differs from the client's
cap, which AC-1.7 now names, still passes.
Proposed-edit: append "`CONTINUATION_CAP` is the count in the hooks reference's 'have continued the turn eight times
in a row' (D3)."

## Coverage

F = `test/test_fake_claude.py`, E = `test/test_e2e_layout.py`, L = `test/test_forge_suite_layout.py`.

| Criterion | Test | Oracle | Status |
|---|---|---|---|
| AC-1.1 | F | round-trip property incl. leading `-`; refusals exit 2, no stdout; stdlib AST | COVERED |
| AC-1.2 | F | kinds and D6 keys; step-to-event shape; order; `result` last; session_id | COVERED, partial (B5) |
| AC-1.3 | F | once, stdin, cwd, env, dedupe, matcher, shell form, timeout | COVERED |
| AC-1.4 | F | payload keys; hooklib readers; offset seeded at 0 | COVERED |
| AC-1.5 | F | exit-2 SessionStart before init; success | COVERED |
| AC-1.6 | F | tool_result is stderr, `is_error`; no marker | COVERED |
| AC-1.7 | F | block once; max turns; cap + 1 | COVERED, partial (B6) |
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
| AC-5.1 | E | L reader; no `needs`/`permissions`; no step `continue-on-error` | COVERED |
| AC-5.2 | E | five `needs`, `always()`, guard, exit | COVERED |
| AC-5.3 | E | AC-5.1 and AC-5.2 oracles | COVERED |
| AC-5.4 | L; `test/test_forge_gitlab_layout.py` | file and altered copies | COVERED |
| UB-1 | E | no collection; `offline_guard` + `_no_process_start` load | COVERED |
| UB-2 | existing tests; diff | triggers, permissions, jobs, `if:` comment | COVERED |
| UB-3 | `test/cdk/test_boundaries.py` | runs-on | COVERED |
| UB-4 | `test/test_installed_clone.py`; diff | unchanged | COVERED |
| UB-5 | `test/test_toolchain_integrity.py`; diff | nothing in `src/` | COVERED |
| UB-6 | E | secrets; commands; non-docstring strings | COVERED |
| E2E | `test/e2e/e2e_session_hooks.py`, job `e2e` | D9 problems, timeout caught | COVERED |

All 33 rows are COVERED and none is a GAP. The AC-1.2 and AC-1.7 oracles do not test the clauses this delta restated
(B5, B6).

A: 0, B: 2, C: 1, D: 0

NOT-CLEAN (0 A, 2 B)

Verdict: NOT-READY
