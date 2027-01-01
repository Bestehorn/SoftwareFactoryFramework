# Test architect — design review, iteration 01 (issue #178)

## Findings

### A1 — P-7.1 demands a command two teardown passages do not hold and D7 forbids adding
Severity: A
Location: design.md § Correctness Properties P-7.1; § Testing Strategy "Text" T3; § Components D7 "Teardowns"
Defect: P-7.1 requires each teardown passage to hold `git worktree remove`, but `## HAND_OFF` step 4 ("Clean up as
MERGE_CLEANUP step 2 (nothing unpushed — asserted; venv first; worktree; local branch)") and the first bullet of
`work-issue.md` "Escalation and the ambiguous-issue path" ("remove the worktree so nothing stale is left") hold no such
command, and D7 says "no command is added or changed (UB-1)".
Material-because: AC-7.1 — T3 cannot go green against the text D7 specifies, so the change cannot be implemented as
written: either T3 is weakened or commands UB-1 keeps unchanged are added.
Proposed-edit: P-7.1 → "Each teardown passage holds the carried-install clause. `work-issue.md` "Close out — every
mode" and `## MERGE_CLEANUP` step 2 still hold `git worktree remove .claude/worktrees/issue-<X>`, and `close-session.md`
Step 6 `git worktree remove`, each unchanged (UB-1); `## HAND_OFF` step 4 still holds "as MERGE_CLEANUP step 2" and the
escalation bullet "remove the worktree"; no teardown passage names `worktree-install`. Oracle: phrases (T3)." In P-8.1
replace "T1 and T3 hold" with "T1 and T3 (today's removal commands) hold".

### B1 — The rework worktree sites have no test
Severity: B
Location: design.md § Correctness Properties P-1.1; § Testing Strategy "Text"; § Components D7 "Sites" (the rework
worktree bullet); § Deviations flagged 4
Defect: D7 makes the rework worktree of `work-issue.md` Step 8 and `## MERGE_CLEANUP` step 4 run the step ("as Step 3
cuts it" / "as PREPARE step 2 cuts it"), but P-1.1 judges only Step 3 and PREPARE step 2, no T row reads either rework
sentence, and Step 8 is not among the passages the text tests cut.
Material-because: AC-1.1 — the Glossary's per-issue worktree includes "a rework worktree cut the same way"; the two
edits can be left out with every test green, and a no-commit rework worktree is then worked with inert gates.
Proposed-edit: append to P-1.1: "The rework sentence of `work-issue.md` Step 8 ("a FRESH worktree cut from
`origin/<main>`") names "as Step 3 cuts it", and that of `## MERGE_CLEANUP` step 4 "as PREPARE step 2 cuts it"." Add
`work-issue.md` Step 8 to the passages § Testing Strategy "Text" cuts.

### B2 — The failure path's `get` trigger has no oracle
Severity: B
Location: design.md § Correctness Properties P-4.2; § Testing Strategy "Text" T2
Defect: P-4.2's phrases are "no other command, no delegate, the removal, one escalation quoting standard error"; none
pins the trigger, so a passage whose failure path covers only the step's non-zero exit, and not `get`'s, passes T2.
Material-because: AC-4.2 ("IF the step exits non-zero, or `install_mode.py get` exits non-zero") — with an unreadable
mode record `get` exits 1 and prints no `no-commit`, which a text without that branch reads as "no step, as today", so
the worker goes on in an uninstalled worktree whose gates are inert.
Proposed-edit: P-4.2 → "Both creation passages name the failure path for either trigger — `get` exits non-zero, or the
step exits non-zero — with no other command, no delegate, the removal, and one escalation quoting standard error.
Oracle: phrases (T2)."

### C findings (fix in the same pass; none adds scope)
- C1 — P-1.1 "precedes every other command of the passage" is false as written: Step 3's `git fetch` precedes the add
  and the `get` condition precedes the step. Restate: "the `get` condition, then the step's command, lie after the
  `git worktree add` command and before every command the passage names after it; `no-commit` → the step,
  `committed` or `not-installed` → no step (UB-1), whether or not a companion is bound (AC-1.2)".
- C2 — P-5.1/T7: an `fnmatch` of a literal name passes while `e2e_worktree_install.py` is missing. Let T7 also assert
  the file exists and defines the five named rows.
- C3 — E7: AC-3.2 holds "WHILE … no file `git status` reports", and E5/E6 run in the worktree after E3's status read.
  Record `git status --porcelain --untracked-files=all` in the worktree right before the plain removal, so a refused
  removal is attributable.
- C4 — U7/P-3.2: in the E2E fixture `framework-root.json`, `framework-hooks/`, the chain record and `core.hooksPath`
  are absent, so "unchanged" there fails only on creation. Let U7's clone hold each UB-3 record (a root record as U3
  writes it, a `framework-hooks/` file, the chain record, a local `core.hooksPath`).
- C5 — U6: also fail a read-back (D5's second branch), and judge the worktree's listing as files and directories, so
  `_undo`'s removal of the directories the plan recorded is checked.
- C6 — E6 on Windows: state that it launches the PreToolUse args of the worktree's own local settings file (E2 had to
  use the target's, the worktree having none yet).
- C7 — U5's R5 example needs a source that resolves out of the main checkout: name `test_install_mode_companion.py`
  `make_directory_link` (a junction on Windows, no privilege), as R8 is given its no-link note.

## Coverage

| Criterion | Property | Test | State |
|---|---|---|---|
| AC-1.1 | P-1.1 | T1 | GAP (B1: rework sites) |
| AC-1.2 | P-1.2 | U3; T1 placement | COVERED |
| AC-1.3 | P-1.1 | T1, E3 | COVERED |
| AC-2.1 | P-2.1 | E5 | COVERED |
| AC-2.2 | P-2.2 | U2, E3 | COVERED |
| AC-2.3 | P-2.3 | U1 (property) | COVERED |
| AC-2.4 | P-2.4 | E2 then E6 (before/after) | COVERED |
| AC-2.5 | P-2.5 | U4 (property), E4 | COVERED |
| AC-3.1 | P-3.1 | E7 | COVERED |
| AC-3.2 | P-3.1 | E7 | COVERED |
| AC-3.3 | P-3.2 | E1, E7 on both runners | COVERED |
| AC-4.1 | P-4.1 | U5, U6 | COVERED |
| AC-4.2 | P-4.2 | T2 | GAP (B2) |
| AC-5.1 | P-2.1 to P-6.2 | `e2e_worktree_install.py` rows | COVERED |
| AC-5.2 | P-5.1 | T7; `test_framework_install_ci_job.py` `test_e2e_job_and_report` | COVERED |
| AC-6.1 | P-6.1 | U8, E3 | COVERED |
| AC-6.2 | P-6.2 | E3, U5 (R7, R8) | COVERED |
| AC-6.3 | P-2.3 | U1 | COVERED |
| AC-6.4 | P-2.3 | U1 | COVERED |
| AC-7.1 | P-1.1, P-4.2, P-7.1 | T1, T2, T3 | GAP (A1) |
| AC-7.2 | P-7.2 | T4; `test_rule_8_keeps_its_text` | COVERED |
| UB-1 | P-8.1 | U5 (R2), T1, T3 | GAP (A1) |
| UB-2 | P-2.4 | E2 | COVERED |
| UB-3 | P-3.2 | U7, E1, E7 | COVERED |
| UB-4 | P-8.2 | T5 | COVERED |
| UB-5 | P-8.3 | T6 | COVERED |

Verdict: NOT-READY (1 A, 2 B; 22 COVERED, 4 GAP)
