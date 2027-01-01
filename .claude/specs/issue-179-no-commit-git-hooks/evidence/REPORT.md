# Evidence report — issue #179 (PR #221)

## The change

On a no-commit install, the framework's git hooks live outside the target's tree, in `<git common dir>/framework-hooks/`,
and run the target's own hooks first.
- `src/payload/scripts/setup_hooks.py --hook-source <staging>/templates/githooks` copies the hook program there,
  mirrors it under every other hook name the target's hook directory holds, records the `core.hooksPath` it replaces in
  `<git common dir>/framework-hooks-chain.json`, and sets the local value to the absolute framework directory. It
  writes nothing in the work tree.
- The session-start repair re-applies the value after a husky rewrite.
- The hook program (`templates/githooks/pre-commit` and `pre-push`, one blob) chains to the hook git would have run
  with the same arguments, standard input and environment. On a no-commit push it then runs the full checks as a
  disclosed stage-1 local run.
- On Windows the program starts git by its PATH-only absolute path. Every chained hook gets git's own command line:
  `quote_arg_msys2` for the MSYS2 shell, `quote_arg_msvc` otherwise. The full checks run without git's repository
  variables.

## Test-first, per wave and per rework

| Batch | Red (right reason) | Green |
|---|---|---|
| Wave 1 — setup step, gates, stubs | red/wave-1.txt: hooks 9, payload 41 failed | green/wave-1.txt: 103, 167, 73, 4 passed |
| Wave 2 — hook program, prompt, e2e | red/wave-2.txt: 60, 7, 6 failed | green/wave-2.txt: 185, 388, 10 passed |
| Rework 1 — git lookup, check env, MSYS2 quoting, AC-1.5 row | red/rework-1.txt: 23 failed; W1-M25 killed | green/rework-1.txt: 460 passed, e2e 6 passed |
| Rework 2 — MSVC quoting, whitespace rows | red/rework-2.txt: 19 failed; R2-Q3 killed | green/rework-2.txt: 481 passed, e2e 6 passed |

Every red failure is an AssertionError; none is an import or collection error.

## Whole suite and the end-to-end check

- Run 53005669874 on 2bcea0b (first push): success, 10 of 10 jobs (regress/ci-53005669874-2bcea0b.txt).
- Run 53021998196 on 9f54de8 (rework 1): success, 10 of 10 jobs (regress/ci-53021998196-9f54de8.txt).
- `test/e2e_installer/e2e_no_commit_git_hooks.py` runs in `installer-e2e` on `ubuntu-latest` and `windows-latest`. It
  covers setup, a commit from the main checkout and a linked worktree, a failing target hook, a push to a bare remote,
  and the session-start repair of a husky value.

## Verification

- Iteration 01 (`f4adca0..2bcea0b`):
  - adversarial: REFUTED V1, because no row covered a setup re-run over a deleted framework directory (AC-1.5);
  - security: V-A1, a work-tree `git.exe` ran on Windows;
  - devops: B1, the full checks inherited `GIT_DIR` in a linked worktree;
  - best-practice: B1, MSYS2 `sh.exe` quoting;
  - standards: B2 and B3, call-site style; its B1 (two subjects over 72 characters on pushed commits) was downgraded
    to the ledger (DL-025);
  - test-architect and spec-review: clean.

  Rework 1 fixed them all (DL-024, DL-026).
- Iteration 02 (`2bcea0b..9f54de8`):
  - adversarial: V1 holds, REFUTED V2 (no tab, line feed or carriage return quoting rows);
  - best-practice: B1, every non-MSYS2 Windows start also needs git's MSVC quoting;
  - standards: B1, two positional calls;
  - devops and security: clean.

  Rework 2 fixed them all (DL-027).
- Iteration 03 (`9f54de8..cf65a6f`), the last proof cycle:
  - adversarial: VERIFIED. 19 of 20 mutants of the MSVC and MSYS2 quoting and of `chain` are killed, including a
    revert of both templates (19 failed, as the red capture). The survivor, R3-G1, adds vertical tab and form feed to
    the hook's whitespace set. The hook still receives the same arguments, because neither runtime splits on them, so
    it is a residual.
  - best-practice: CLEAN. A port of `quote_arg_msvc` agrees with `msvc_quoted` on every string of length 0 to 5 over
    the special characters, and real git and the program give a `#!/bin/bash` and a Python hook the same arguments.
  - standards: CLEAN, with two D wording notes (a test constant's name and a test name) that are not applied.
- Run 53028034269 on cf65a6f (rework 2): success, 10 of 10 jobs (regress/ci-53028034269-cf65a6f.txt). This is the
  verdict T-14 reads; the head that adds this report gets its own run before the merge.

## Residuals

These are the findings-ledger rows of 2026-12-31 on the no-commit hooks:
- the design's Residuals (a `command`-scope value, an administrator's later change, the husky window, `<name>.exe`
  hooks, shared `reports/`, the push's duration, a target with no test, received-push hooks with a relative value);
- the no-commit hook source passing `gate_tdd`;
- `setup_hooks` starting git by bare name;
- the committed CI-outage suite's `GIT_DIR`;
- the Windows-only real rows in CI;
- the MSYS2 shell match;
- the unreached `child_name`;
- the vertical tab and form feed quoting pin;
- the commit subject cap (DL-025).
