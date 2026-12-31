# Design review — iteration 02 (delta 48b6db1..b50df4b), aggregated (issue 179)

Lanes: spec-review READY (0 A, 0 B), test-architect NOT-TEST-READY (0 A, 2 B; 44 COVERED, 2 GAP), standards
NOT-CLEAN (0 A, 1 B), best-practice CLEAN, security CLEAN, devops CLEAN. Combined A+B: 3 findings across 2 lanes,
3 root causes. Every iteration-01 finding is resolved in every lane. Lane files: `review/<lane>/iteration-02.md`.

## Root causes and the fix each takes

- **R1 — the up-front worktree refusal prints "outranks" twice** (standards B1; spec C1). It reuses
  `NotEffectiveError`, whose `stderr_line` appends `, which outranks the local <value>`. Fix (DL-016): a new
  `WorktreeValueError` under `SetupHooksError` that prints its message as is, raised by C4 step 3.2 and C5 step 3.2.
- **R2 — no check catches a backslash hook path** (test-architect B1). On Linux `str(hook) == hook.as_posix()`.
  Fix: the name-found rows of `chained_argv(windows=True)` also run with a `PureWindowsPath` hook and `first_line`
  patched, asserting `C:/t/.git/hooks/pre-commit`.
- **R3 — no row makes one full check red and the other green** (test-architect B2). Fix: the recording stub takes a
  status keyed `python <script file name>`; AC-4.2 gets three rows (`run_checks.py` red, `run_tests.py` red, both).

## C and D applied in the same pass

- test-architect C1 (the read-back rows also assert `is still` and `outranks the local <dir>`), C2 (a row where a
  mirror copy fails leaves no chain record and the config bytes unchanged).
- security C1 (an empty recorded value chains nothing: git would look for `/<name>`; the work tree's top is never
  the chained directory — DL-017).
- devops C1 (the rollback acts only where the local value still names `framework-hooks`), C2 (one sentence: after a
  rollback the unreverted release's session start names `--hook-source`, which would undo it), C3 (Residuals: a
  target with no collectable test has every push refused, pytest exit 5).
- spec-review C2 (AC-1.2, AC-5.2 wording excludes the refused `worktree` value), C3 (the #178 residual restated: the
  reports and framework files of `run_checks.py` from a linked worktree), C4 (= devops C3), D1 (headers cite
  DL-001 to DL-017), D2 (no `run_tests.py` "inventory" in the glossary).
- standards C1 (`samefile(other_path=...)`), C2 (a named agreement row for the two chained-directory rules), C3 (a
  row holding the venv remedy's package list equal to Rule 8's Part 4 install).
- best-practice D1 (C2 step 1: the received-push hooks run in `$GIT_DIR`; `Path.cwd()` stays the base).

## Rejected or downgraded

- security C2 (refuse a `command`-scope value too): widening AC-1.8 and AC-5.5 is new scope under the freeze. Routed
  to Residuals and a findings-ledger row (DL-017).
