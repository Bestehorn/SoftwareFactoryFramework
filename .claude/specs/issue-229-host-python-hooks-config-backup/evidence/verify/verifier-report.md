# Verifier report: issue #229, PR #234

Captures are in `evidence/verify/`. Every mutant was applied alone to the product file, run on its paired rows only,
and restored with `git checkout -- <file>`.

## Cycle 1 (head 085e99c), condensed

| Step | Finding | Result |
|---|---|---|
| 1 Whole suite | CI run 53228252448: 10 of 10 jobs success, verify (tests) 12206 passed, `e2e_hook_command.py` passed on both installer-e2e legs, no skip or xfail (`full-suite.txt`) | FAILED-TO-REFUTE |
| 2 Mutants | 14 killed, each on `AssertionError`: 1a to 1c (AC-4.1, AC-4.2, AC-5.2), 2a to 2i (AC-1.1 to AC-1.3, AC-2.1, AC-2.2, AC-3.1 to AC-3.4, AC-5.1), 3a, 3b (AC-2.1, AC-3.2, AC-5.1); restored rows green (`mutant-*.txt`, `restored-*.txt`) | FAILED-TO-REFUTE |
| 3 Vacuity | no skip, xfail, deselect or constant assertion; the five removed tests are restated per design § Pins | FAILED-TO-REFUTE |
| 4 Red reason | `red/wave-1` to `wave-3` fail on assertions only | FAILED-TO-REFUTE |
| 5 Coverage | R1 (AC-4.1) `_copy_aside`'s failure branches; R2 (AC-4.2) `_listed`, `_answer`, `_written_key`, `_take_lock`'s other OSError, `_drop_lock`'s close and chmod, `_restore`'s copy read and BaseException; R3 (AC-3.2) `read_record`'s exit other than 0 or 1: run by no test (`coverage.txt`) | REFUTED |
| 5 Scope | the 20 design paths, no toolchain path, both templates byte-identical | FAILED-TO-REFUTE |

Cycle 1 verdict: REFUTED R1 R2 R3.

## Cycle 2 (head 250cbab)

Commit 250cbab adds six rows (19 cases) to `src/payload/test/test_setup_hooks.py`; `setup_hooks.py` is unchanged.
Mutant command: `python scripts/run_tests.py --workers 1 src/payload/test/test_setup_hooks.py -k "<the six rows>"`.
Each `cycle2-M*.txt` starts with its mutant's `git diff`, then the complete run. After each run `git diff --quiet` held.

### 1. Whole suite

CI run 53238750254 (`get-run`, `get-jobs`, `get-logs`): head_sha 250cbab, the worktree HEAD and the remote branch
head; conclusion success; 10 of 10 jobs success. verify (tests): 12225 passed, coverage 96.12%. `e2e_hook_command.py ..`
on installer-e2e windows-latest and ubuntu-latest, 62 passed each. Every run uses `-ra` and no job prints a short test
summary: no skip, xfail or error. Capture: `cycle2-full-suite.txt`. FAILED-TO-REFUTE.

### 2. Coverage re-check

CI's term-missing line for `setup_hooks.py` lists 68 lines. No line of `_copy_aside`, `_listed`, `_answer`,
`_written_key`, `_take_lock`, `_drop_lock`, `_restore` or `read_record` is among them. `git blame` gives every missing
line to a commit on origin/main. Line 1478 is the one exception in plain blame; `blame -w -M -C -C` gives it to main's
9809f488d8, and main's `command_lines` holds the same statement. The gate's line 90 is outside every hunk. R1, R2, R3:
FAILED-TO-REFUTE.

### 3. Mutants (none is one of the implementer's R1 to R3 mutants)

| Id | Branch | Mutant | Result | Capture |
|---|---|---|---|---|
| M1 | R1 | `MESSAGE_NOT_COPIED` names `config.parent` on the read/mkstemp path | 2 failed (config-unreadable, mkstemp-fails) | cycle2-M1.txt |
| M2 | R1 | `mkstemp` before the config read, so a failed read leaves the copy | 1 failed (config-unreadable: copy left) | cycle2-M2.txt |
| M3 | R1 | the fill's OSError path keeps the copy, its BaseException path removes it | 1 failed (fill-fails) | cycle2-M3.txt |
| M4 | R2 `_answer` | `RUNNER_RAISED = 0` | 3 failed (every runner-raises case: "raised None") | cycle2-M4.txt |
| M5 | R2 `_listed` | the reason is `answer.errors`, with no `exit status <n>` | 1 failed (exit-3-with-no-error) | cycle2-M5.txt |
| M6 | R2 `_written_key` | `_copy_aside` runs before the key check | 2 failed (both keyless writes: copy left) | cycle2-M6.txt |
| M7 | R2 `_take_lock` | every OSError retried as a held lock | 1 failed (lock-refused: "config.lock exists") | cycle2-M7.txt |
| M8 | R2 `_drop_lock` | the lock removed only when its chmod succeeds | 2 failed (both lock-mode cases: lock left) | cycle2-M8.txt |
| M9 | R2 `_drop_lock` | the descriptor is never closed | 2 failed (both lock-mode cases: lock left) | cycle2-M9.txt |
| M10 | R2 `_restore` | BaseException branch raises `SetupHooksError` instead | 1 failed (lock-fill-interrupted) | cycle2-M10.txt |
| M11 | R3 | exit 1 with output read as the key absent | 1 failed (exit-1-with-output: exit 0, selected again) | cycle2-M11.txt |
| M12 | R3 | `MESSAGE_RECORD_READ` never names git's error | 1 failed (exit-128-with-an-error) | cycle2-M12.txt |

Every failure is an `AssertionError`. Before and after the mutants the 19 cases passed (`cycle2-baseline.txt`,
`cycle2-restored.txt`). 12 of 12 killed: FAILED-TO-REFUTE.

### 4. Vacuity scan and red reason

- `git show 250cbab`: no skip, xfail, deselect or commented test; the only marks are `parametrize`.
- The copy-aside and restore-failure rows bring their faults about inside `pytest.MonkeyPatch.context()` and assert
  after it closes. The other four rows patch no fault.
- `assert_raised` requires `type(raised) is kind` and the whole message equal to a template the test holds itself,
  never the module's constant. M1, M5, M7 and M12 each changed one part of one message, and each was caught.
- Each fault shows it fired: each expected message holds the fault's own text or git's status, the interrupt cases
  assert identity with the raised object, and the git calls are asserted (`[]`, `[LIST_LOCAL]`, or with the write).
- O1 (recorded, not graded): M9 is caught here because Windows refuses to remove an open file. Python's `os.remove`
  docs say "on Unix, the directory entry is removed but the storage allocated to the file is not made available until
  the original file is no longer in use". So on the ubuntu `verify (tests)` job no assertion of the lock-mode rows
  observes the close. This was not measured on Linux.
- The test lines CI did not run (3709, 3767, 4982) are helper arms, reached only on a non-lock path or when the product
  does not raise. None of them is a product line.
- The `rework-*-red.txt` captures fail on `AssertionError` only.

FAILED-TO-REFUTE.

## Claims

AC-1.1, AC-1.2, AC-1.3, AC-2.1, AC-2.2, AC-3.1, AC-3.3, AC-3.4, AC-5.1, AC-5.2, UB-1 to UB-6: FAILED-TO-REFUTE (cycle
1; the code is unchanged). AC-3.2, AC-4.1, AC-4.2: the code lines of R1 to R3 run in CI and 12 further mutants were
killed: FAILED-TO-REFUTE.

Tree restored: `git diff --quiet` holds, and there is no stash. `git status --porcelain` lists only the new
`evidence/verify/cycle2-*.txt` and this report. The scratch files in both `tmp/` directories were removed.

VERIFIED
