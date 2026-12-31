# Design review — iteration 01 (3e8301c), aggregated (issue 179)

Lanes: spec-review NOT-READY (1 A, 2 B), test-architect NOT-TEST-READY (1 A, 8 B; 29 COVERED, 11 GAP), standards
1 B, best-practice 1 A, 3 B, security 1 A, 3 B, devops 2 B. Combined A+B: 24 findings across 6 lanes, 11 root causes.
Lane files: `review/<lane>/iteration-01.md`.

## Root causes and the fix each takes

- **R1 — the Windows interpreter lookup** (spec A1, best-practice A1, security A1; best-practice B3). `shutil.which`
  searches the working directory (the target's top) and every PATHEXT, unlike Git for Windows `path_lookup`. Fix:
  look the name up as `<entry>/<name>.exe` in each absolute PATH entry only, never the working directory; pass the
  hook's path with `/` separators, as git does (husky 9.0's stub reads `$0`).
- **R2 — a hook with no `#!` line on POSIX** (spec B2, best-practice B2). Git retries through `sh` on ENOEXEC. Fix:
  the same retry, `/bin/sh <hook> <arguments>`.
- **R3 — `~` in a replaced value** (best-practice B1). Fix: state that the chain record holds the value as
  `--type=path` lists it, which git has already expanded.
- **R4 — the record written before a value that cannot win** (spec B1). Fix (DL-014): a `worktree`-scope effective
  value is refused before any write; the order stays copy, record, value, read-back.
- **R5 — recursion through another copy of the program** (security B1). Fix: chain nothing when the chained hook
  resolves to the running program's own file (which also covers the framework hook directory).
- **R6 — the target's other hooks stop running** (security B2). Fix (DL-012): the framework hook directory also holds
  a copy under each githooks name the chained directory holds; under such a name the program only chains.
- **R7 — what the push-time secret scan covers** (security B3). Fix: restate DL-006's consequence: the tracked files
  of the checked-out tree where the target configures the scan; other commits and refs go to Residuals.
- **R8 — the full checks' test run** (devops B1; spec C2). Fix (DL-013): the full checks are `run_checks.py --group
  lint --group types --group security`, then `run_tests.py` with no argument (bounded workers, one suite slot).
- **R9 — the rollback** (devops B2). Fix: the operator's procedure: delete the framework hook directory, restore a
  `local`-scope recorded value or unset the local value, delete the chain record.
- **R10 — an OS failure while placing the hooks** (standards B1). Fix: mkdir, copy and record-write failures raise
  `SetupHooksError` naming the path, so the session-start line is printed.
- **R11 — tests that cannot fail or are missing** (test-architect A1, B1 to B8). Fix in § Testing Strategy: a
  recording `pre-commit` in the venv asserted never called (AC-3.1); a push with nothing chained (AC-2.4, AC-4.1);
  a read-back row (AC-5.3, via R4); record-before-value order with a failing value write (AC-1.2, AC-5.2); stubs that
  record their working directory and `GIT_INDEX_FILE` (AC-2.1, AC-4.1, AC-6.1); named stdin bytes for pre-commit
  (AC-2.2); a backslash `#!` row (AC-2.5); phrase checks for the absolute directory, the chain, the target's own
  pre-commit hook and the local run (AC-7.2, AC-7.3); the AC-1.6, AC-3.2, AC-3.3 rows assert the placed hooks and the
  chain ran, so they fail today.

## C and D applied in the same pass

Spec C1 (a linked worktree's test run, a Residual under #178), C3, C4 (UB-1 excepts a malformed install-mode record),
C5; standards C1 to C5, D1 to D3; devops C1 (the no-commit venv remedy names Rule 8's install by name), C3 and C4
(Residuals); test-architect C1, C2; security C1 (the `#!` line: one line read, bounded, decoded with replacement).
Not applied: devops C2 (git's ignored-hook hint) and security C2 (the gate's env-prefix spelling predates this change;
a findings-ledger row).

## Rejected or downgraded

None.
