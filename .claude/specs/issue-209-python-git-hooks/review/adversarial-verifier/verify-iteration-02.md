# Adversarial verification, issue 209: iteration 02

Subject: R1 of iteration 01 against commit `09ec236625da8c25767035cfa2d4a6a9ba316213` (DL-025), and the whole of
`git diff fee74db 09ec236`. The captures went to `tmp/verify-209-02/` and were deleted after grading (the dispatch
allows no other file). Each result quotes its pytest summary.

## 1. Whole-suite verdict

`git fetch origin` shows the remote branch still at `fee74db…`, and `github_wrapper.py ci runs --sha 09ec236…` lists
`"runs": []`: 09ec236 is not pushed, so no CI run exists for it. `git diff --name-only fee74db 09ec236`, excluding the
spec directory, `docs/findings-ledger.md` and `src/hooks/tests/test_gate_git_hooks.py`, lists nothing. So every
production file is byte-equal to fee74db, whose run 52954935867 concluded `success` on all jobs (iteration 01 §1).

The tests the changed files can reach ran locally: the gate and dispatcher suites, `test_crlf_hygiene.py`, and
`test_layout.py` plus both corpus-budget suites, which read docs/ and the spec texts. Result: `155 passed in 58.07s`,
exit 0, no skips. FAILED-TO-REFUTE for 09ec236's tree. Pushing 09ec236 makes its own run the PR head's verdict, which
task F.1 names as the merge condition.

## 2. Coverage of the gate (R1 re-check)

`python scripts/run_tests.py --coverage src/hooks/tests/test_gate_git_hooks.py`: `30 passed`, exit 1 only on the
repository-wide 80 % gate. The report reads `src\hooks\gate_git_hooks.py 94 1 99% 156`. Iteration 01 had 19 missing
lines: `75, 87-94, 98-99, 117-119, 124, 128-130, 135-136, 156`. The one line left, 156, adds a line feed to a
`--session-start` output that lacks one. R1 did not name it, and no criterion names it.

## 3. Mutants of the paths R1 named

One at a time in `src/hooks/gate_git_hooks.py`, each followed by
`python scripts/run_tests.py src/hooks/tests/test_gate_git_hooks.py`, then `git checkout --` and
`git diff --exit-code` (exit 0 every time).

| id | mutation | result |
|---|---|---|
| M1 | `if not script.is_file():` → `if False:` (missing-script branch) | 3 failed: all 3 `…framework_root_without_the_setup_step[*]` rows. KILLED |
| M2 | the `except subprocess.TimeoutExpired` clause deleted, so a timeout falls to the `SubprocessError` branch | 1 failed: `…does_not_finish_or_does_not_start[timed-out]`. KILLED |
| M3 | `except (OSError, subprocess.SubprocessError)` → `except subprocess.SubprocessError` | 1 failed: `[could-not-start]`. KILLED |
| M4 | `if completed.returncode not in JUDGED_STATUSES:` → `if False:` (other-status branch) | 1 failed: `…exits_with_another_status`. KILLED |
| M5a | `_setup_command`'s `python <path>` form returns `SETUP_COMMAND_IN_TOP` | 2 failed: `[root-beside-the-project]`, `[root-with-a-space-beside-the-project]`. KILLED |
| M5b | `_setup_command` no longer quotes a path that holds whitespace | 1 failed: `[root-with-a-space-beside-the-project]`. KILLED |
| M6 | `_failure` drops the setup command (`command=''`) | 6 failed: all six new rows. KILLED |
| M7a | `_as_text` returns `""` for bytes (the timeout's stderr) | 1 failed: `[timed-out]`. KILLED |
| M7b | `_as_text` returns `""` for text (the child's stderr) | 1 failed: `…exits_with_another_status`. KILLED |
| M8 | `_said` keeps the line breaks (`.strip()` in place of the fold) | 2 failed: `…another_status`, `[timed-out]`. KILLED |
| M9 | the child run without `timeout=SETUP_TIMEOUT_SECONDS` (`timeout=None`), UB-11's bound | 2 failed: `[timed-out]`, `[could-not-start]` (the recorded `timeout` keyword). KILLED |

The four rows of R1's minimal fix are present and each mutant is caught:
- a framework root without the setup step, for the project itself, a root beside it, and a root path with a space;
- a setup copy that exits 2 with two stderr lines;
- a `TimeoutExpired` with stderr as bytes, and an `OSError`, raised through a stand-in for the gate's `subprocess`
  reference only;
- the `python <path>` form.

R1 is withdrawn.

## 4. Vacuity and weakening across fee74db..09ec236

The only test file changed is `src/hooks/tests/test_gate_git_hooks.py`, and its diff is additive:
- a longer module docstring and `NoReturn` in the typing import;
- new constants, the helpers `failure_line`, `command_elsewhere`, `said`, `World.root_beside`, `RaisingSubprocess` and
  `child_error`, and the six rows;
- `SESSION_RUN_IN_TOP` recomposed as `f"{RUN_PREFIX}{SETUP_COMMAND_IN_TOP}"`, which equals the old literal
  `". Run: python scripts/setup_hooks.py"` character for character.

No row was removed and no assertion relaxed. No skip, xfail or deselection.

Each new row asserts:
- the exit code, and the printed lines equal to an expected line built from the test's own literals (not the gate's
  constants);
- unchanged config bytes and listing, in the step-2 and other-status rows;
- the recorded `timeout` keyword, in the child-error rows.

`root_beside` checks that `hooklib.framework_root` finds the root before the row relies on it. The stand-in replaces
only the gate's module reference, so `hooklib`'s and the fixtures' git calls stay real.

The other changed files are not tests:
- the decision log (DL-025, DL-026);
- one design deviation sentence;
- the F.1 tick;
- five findings-ledger rows;
- the review and evidence files.

None of them changes an expectation. FAILED-TO-REFUTE.

## Claims

| claim | command | result |
|---|---|---|
| R1 fixed: the gate's failure paths are executed | `run_tests.py --coverage src/hooks/tests/test_gate_git_hooks.py` | FAILED-TO-REFUTE (99 %, only line 156 left) |
| the new rows catch a broken failure path | M1 to M9 | FAILED-TO-REFUTE (11 of 11 killed) |
| no test weakened in fee74db..09ec236 | `git diff fee74db 09ec236` review | FAILED-TO-REFUTE |
| 09ec236's tree is green where it changed | `run_tests.py` over 6 files | FAILED-TO-REFUTE (155 passed) |

The tree is restored: `git diff --exit-code` exit 0 at `09ec236625da8c25767035cfa2d4a6a9ba316213`, the gate
byte-equal to HEAD after every mutant, nothing committed, and `tmp/verify-209-02/` removed.

VERIFIED
