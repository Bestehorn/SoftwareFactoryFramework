# Test architect — design review, iteration 02 (delta 070620f..d045b4b, issue #178)

## Iteration-01 findings

- A1 — CLOSED. P-7.1 and P-8.1 are restated as proposed. Every phrase P-7.1 pins is in today's text:
  `work-issue.md` "Close out — every mode" and `## MERGE_CLEANUP` step 2 each hold
  `git worktree remove .claude/worktrees/issue-<X>`, `close-session.md` Step 6 holds `git worktree remove`,
  `## HAND_OFF` step 4 holds "Clean up as MERGE_CLEANUP step 2", and the escalation bullet holds "remove the worktree".
  D7 adds no command, so T3 can pass.
- B1 — CLOSED. P-1.1 now names both rework sentences. Both sentences exist ("rework in a FRESH worktree cut from
  `origin/<main>`" in `work-issue.md` Step 8 and in `## MERGE_CLEANUP` step 4). The Text cut list now includes Step 8.
- B2 — CLOSED. P-4.2 now pins both triggers (`get` exits non-zero, or the step exits non-zero), and D7's failure path
  matches ("`get` or the step exits non-zero").
- C1 — CLOSED (the P-1.1 ordering is restated, including the `committed`/`not-installed` branch and the companion
  case; DL-019).
- C2 — CLOSED (P-5.1/T7: the file exists and defines its rows).
- C3 — CLOSED (E7 records and quotes the porcelain status before the plain removal).
- C4 — CLOSED (U7's clone holds each UB-3 record).
- C5 — CLOSED (U6 also fails a read-back and judges files and directories).
- C6 — CLOSED (E6 on Windows uses the worktree's own settings file).
- C7 — CLOSED (U5's R5 example uses `make_directory_link`; it exists in `test_install_mode_companion.py`).

Scope: the delta adds no acceptance-criterion id and no requirement. AC-2.3 and AC-6.2 are narrowed (consolidated
B3). R5's and R8's new conditions and the `git check-ignore` call are the restatements recorded in DL-016 and DL-018.

## New findings

### B3 — U5 tests none of the refusal conditions DL-016 added to R5 and R8
Severity: B
Location: design.md § Testing Strategy "Unit" U5; § Error handling R5, R8; § Correctness Properties P-4.1
Defect: R5 now also refuses two kinds of carried path: one holding a `..` part, and one reached through a link that
stays inside the main checkout. R8 now also refuses a destination `git check-ignore` does not report as ignored. U5,
with one example per refusal, tests R5 only with a link that points out of the main checkout, a case
`CheckoutWalk.escaped` already names (`self.base not in resolved.parents`). It tests R8 only with an out-of-worktree
base. So all three added conditions can be left out with every test still green.
Material-because: AC-6.3 and AC-2.2. DL-016 records these conditions as what makes those frozen criteria hold. The
code shows the `..` case is real: `hidden_paths` keeps an exclude line `/scripts/../credentials` (`_is_under` drops
only a path that resolves out of the root); `_runtime_roots` keeps it as a `scripts/` entry; `CheckoutWalk` walks it
and does not name it escaped. Without R5's `..` condition, the main checkout's `credentials/` files are placed in the
worktree. U1's generated layouts include no such exclude line and no such link, so no test fails.
Proposed-edit: in U5 replace "one example per R1 to R9 (R5's source a directory link inside `.claude/hooks/` pointing
out of the main checkout, made with `test_install_mode_companion.py` `make_directory_link`, a junction on Windows,
which needs no privilege; R8's out-of-worktree case judged with a base the destination does not lie under, so no link
is needed)" with "one example per R1 to R9 and per condition of R5 and R8 (R5: an exclude line
`/scripts/../credentials` over a `credentials/` file; a directory link inside `.claude/rules/` to the main checkout's
`credentials/`; a directory link inside `.claude/hooks/` pointing out of the main checkout — each link made with
`test_install_mode_companion.py` `make_directory_link`, a junction on Windows, which needs no privilege; R8: the
out-of-worktree case judged with a base the destination does not lie under, and a destination that a `.gitignore` the
worktree tracks re-includes, so `git check-ignore` does not report it)".

## Coverage

| Criterion | Property | Test | State |
|---|---|---|---|
| AC-1.1 | P-1.1 | T1 (Step 3, PREPARE step 2, both rework sentences) | COVERED |
| AC-1.2 | P-1.1, P-1.2 | U3; T1 | COVERED |
| AC-1.3 | P-1.1 | T1, E3 | COVERED |
| AC-2.1 | P-2.1 | E5 | COVERED |
| AC-2.2 | P-2.2 | U2, E3 | GAP (B3: R8 check-ignore condition) |
| AC-2.3 | P-2.3 | U1 (property, restated AC: untracked files only) | COVERED |
| AC-2.4 | P-2.4 | E2 then E6 (Windows: worktree's own file) | COVERED |
| AC-2.5 | P-2.5 | U4 (property), E4 | COVERED |
| AC-3.1 | P-3.1 | E7 | COVERED |
| AC-3.2 | P-3.1 | E7 (status quoted) | COVERED |
| AC-3.3 | P-3.2 | E1, E7 on both runners | COVERED |
| AC-4.1 | P-4.1 | U5, U6 (write and read-back) | COVERED |
| AC-4.2 | P-4.2 | T2 (both triggers) | COVERED |
| AC-5.1 | P-2.1 to P-6.2 | `e2e_worktree_install.py` rows | COVERED |
| AC-5.2 | P-5.1 | T7; `test_framework_install_ci_job.py` `E2E_COMMAND` | COVERED |
| AC-6.1 | P-6.1 | U8, E3 | COVERED |
| AC-6.2 | P-6.2 | E3 (directly after the step), U5 (R7, R8) | COVERED |
| AC-6.3 | P-2.3 | U1 | GAP (B3: R5 `..` and in-checkout link conditions) |
| AC-6.4 | P-2.3 | U1 | COVERED |
| AC-7.1 | P-1.1, P-4.2, P-7.1 | T1, T2, T3 | COVERED |
| AC-7.2 | P-7.2 | T4; `test_rule_8_keeps_its_text` | COVERED |
| UB-1 | P-1.1, P-7.1, P-8.1 | U5 (R2), T1, T3 | COVERED |
| UB-2 | P-2.4 | E2 | COVERED |
| UB-3 | P-3.2 | U7 (each record), E1, E7 | COVERED |
| UB-4 | P-8.2 | T5 | COVERED |
| UB-5 | P-8.3 | T6 | COVERED |

Verdict: NOT-READY (0 A, 1 B; 24 COVERED, 2 GAP)
