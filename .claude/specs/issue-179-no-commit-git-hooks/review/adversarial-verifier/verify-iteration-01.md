# Adversarial verification: #179, iteration 01

Change under test: `git diff f4adca0..2bcea0b` (branch `issue-179-external-git-hooks`, PR 221). Each mutant was
applied in the worktree, run against its paired tests through `scripts/run_tests.py`, and restored with
`git checkout -- <file>` before the next. Captures: w1 = `evidence/verify/mutant-wave-1.txt`, w2 =
`evidence/verify/mutant-wave-2.txt`, each with complete test output.

## Step 1: whole-suite verdict

CI run 53005669874 (read through `scripts/github_wrapper.py` `wait-run`, `get-jobs`, `get-run`) is `completed` /
`success`. Its `head_sha` is 2bcea0b028727294ed9b69a7eace3e1bb28fa247, which is the worktree HEAD. All jobs report
`success`: forge, verify (security), verify (tests), verify (lint), verify (types), forge-gitlab,
installer-e2e (ubuntu-latest), e2e, installer-e2e (windows-latest) and report. Capture: `evidence/verify/full-suite.txt`.

## Steps 2 to 5

| Claim | Mutant → paired tests | Result | Capture |
|---|---|---|---|
| AC-1.1 | W1-M11 → `places_both_hooks` | FAILED-TO-REFUTE | w1 |
| AC-1.2 | W1-M1 → `failed_record_write_leaves_the_value` | FAILED-TO-REFUTE | w1 |
| AC-1.3, AC-1.4 | W1-M6, W1-M7 | FAILED-TO-REFUTE | w1 |
| AC-1.5, a value that resolves | W1-M2 → `run_again_keeps_the_chain_record` | FAILED-TO-REFUTE | w1 |
| AC-1.5, a value naming a deleted `framework-hooks` | W1-M25 → `test_setup_hooks.py`, `test_gate_git_hooks.py`, `test_framework_installer_commands.py` (199 passed), the `test_git_hooks.py` rule rows (2 passed), e2e (6 passed) | **REFUTED V1** | w1 |
| AC-1.6, AC-1.7, AC-1.8 | W1-M10; W1-M8, M9; W1-M3 | FAILED-TO-REFUTE | w1 |
| AC-1.9 | W1-M4, W1-M5 | FAILED-TO-REFUTE | w1 |
| AC-5.1 to AC-5.6 | W1-M12, M13, M24, M14, M21, M17, M23, M15, M16 | FAILED-TO-REFUTE | w1 |
| AC-6.2, AC-7.5, UB-2, UB-3 | W1-M20, W1-M22, W1-M18, W1-M19 | FAILED-TO-REFUTE | w1 |
| AC-2.1 | W2-M1 (no arguments), M2 (`GIT_INDEX_FILE` dropped), M3 (relative value joined to common) | FAILED-TO-REFUTE | w2 |
| AC-2.2 | W2-M4 (killed by the stdin row and the e2e push row), W2-M5 | FAILED-TO-REFUTE | w2 |
| AC-2.3 | W2-M6, W2-M24 | FAILED-TO-REFUTE | w2 |
| AC-2.4, not a file | W2-M8 | FAILED-TO-REFUTE | w2 |
| AC-2.5 | W2-M9 (`str(hook)`), M10 (relative `PATH` entry), M11 (no raise) | FAILED-TO-REFUTE | w2 |
| AC-2.6 | W2-M12a (non-UTF-8, non-JSON or non-object read as absent), M12b, M12c | FAILED-TO-REFUTE | w2 |
| AC-2.8, UB-1 | W2-M14 (mirror runs full checks), W2-M15 (mirror under `committed` exits 0) | FAILED-TO-REFUTE | w2 |
| AC-3.1, AC-3.2, AC-3.3 | W2-M16, W2-M27, W2-M26 | FAILED-TO-REFUTE | w2 |
| AC-4.1 to AC-4.5 | W2-M17, M18, M19, M20, M21, M22, M22b, M23, M23b | FAILED-TO-REFUTE | w2 |
| AC-6.1, UB-4 | W2-M28 (`--git-dir`), W2-M17; W2-M25 (`common.parent`) | FAILED-TO-REFUTE | w2 |
| AC-7.1 to AC-7.4 | W2-P1 (base text), P2, P4, P5 → `test_install_mode_texts.py`; W2-P3 ("absolute" dropped from the items 3/5a row) → the 24 modules that read the prompt: killed only by `test_companion_texts.py::test_rule_8_keeps_its_text` | FAILED-TO-REFUTE | w2 |
| UB-6 | `run_checks.py` is absent from `git diff --stat f4adca0..2bcea0b` | FAILED-TO-REFUTE | none |
| Step 3: vacuity | Grep of the added test lines, the changed test modules and the conftests for skip, xfail, importorskip, deselect, `assert True` and commented-out tests; the e2e rows fail on a missing step | FAILED-TO-REFUTE | none |
| Step 4: red for the right reason | Grep of `evidence/red/wave-1.txt` and `wave-2.txt` `E` lines: AssertionError and pytest asserts only, with no ImportError, AttributeError, TypeError or ModuleNotFoundError | FAILED-TO-REFUTE | none |

W1-M22 and W1-M23 ran together, and each was killed by its own module's rows: `test_bypass_spellings.py` for the
`gate_tdd` text (2 failed) and the `test_gate_git_hooks.py` interpreter rows for `INTERPRETER_LINE` (6 failed).

## V1: AC-1.5, the deleted-directory case has no test

`setup_hooks._enable_no_commit` creates `<common>/framework-hooks` before it calls `resolves`. Its docstring gives
the reason: "so a value naming a deleted directory still keeps the chain record (AC-1.5)". W1-M25 swaps the two
lines, and every module that loads `setup_hooks.py` stays green (199, 2 and 6 passed, all of `test_setup_hooks.py`
with its property rows included).

The mutant is not equivalent. The probe was a throwaway clone in the OS temp directory, since deleted; the machine's
system scope sets `core.hooksPath`. It ran setup, deleted `.git/framework-hooks`, and ran setup again:
- At HEAD, the record stays `{"scope": "system", "value": "C:\\Program Files/GitDefender/lib/git-defender/hooks"}`,
  and the second run's line still says "also chains".
- Under the mutant, the second run prints "replacing the local value .../.git/framework-hooks". The record becomes
  `{"scope": "local", "value": ".../mutant/.git/framework-hooks"}`, and no mirror copy is written.

So the chain record names the framework hook directory, which AC-1.5 forbids, and the target's own hooks stop
running without a message. The state is reachable: AC-5.3's remedy for lost framework hooks is to run setup again.
HEAD behaves correctly. The refutation is that no test fails when that behaviour is removed.

## Residuals (not refutations)

- POSIX-only branches have no mutant run on this Windows host. They are the execute bits (AC-1.1, AC-1.9, the AC-2.4
  execute-bit check), the ENOEXEC retry through `/bin/sh` (AC-2.7) and `keep_mode` (AC-5.6). Their rows run in CI
  `verify (tests)` on `ubuntu-latest` (`.github/workflows/ci.yml`, job `verify`), which is green in run 53005669874.
- The own-file guard `same_file` (AC-2.4) is exercised at HEAD by `chains_nothing[a-record-naming-the-framework-hook-
  directory]` and `[a-record-naming-another-copy-of-the-program]`. Its mutant was not run: without the guard, the hook
  starts itself without bound.
- The AC-7.4 Part 12.1 oracle is one phrase ("no-commit install is skipped"), so a reworded claim passes it. Rule 8
  has no such gap, because `RULE_8_TEXT` pins its whole text.
- Design C4 steps 3.3 and 3.4 put the comparison before the directory is created. That is the mutant's order; the
  implementation does the reverse, and V1 shows the reverse is the one AC-1.5 needs.

## Tree restored

Every mutant block ends `restored: []`.
- Wave 1: `git diff --stat HEAD -- src` is empty (`diff-exit=0`); the re-confirm gave 103 passed and 50 passed. The
  W1-M25 re-run also ends `restored: []` with `diff-exit=0`.
- Wave 2: `git diff --stat HEAD -- templates/githooks prompts/setup-claude.txt` is empty (`diff-exit=0`); the
  re-confirm gave 65 passed, 69 passed and 6 passed (e2e).

HEAD is 2bcea0b, with no stash and no commit. This lane wrote only `evidence/verify/full-suite.txt`,
`mutant-wave-1.txt`, `mutant-wave-2.txt` and this report. Paths in the tree that this lane did not write:
`decisions/decision-log.md`, `design.md` and `docs/findings-ledger.md` (modified),
`evidence/regress/ci-53005669874-2bcea0b.txt`, and the other lanes' `review/*/verify-01.md`.

REFUTED V1
