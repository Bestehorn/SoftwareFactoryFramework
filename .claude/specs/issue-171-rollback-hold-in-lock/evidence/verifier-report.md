# Verifier report — issue #171

Head `7326c236e33dd3eb4d4a25833af8710844751e69`. Runs: `python scripts/run_tests.py --workers 1 <files> -k <expr>`,
one at a time. Each mutant is one text replacement (`tmp/verify_mutate.py`), restored by `git checkout -- <file>`;
every capture under `evidence/verify/` ends `restored: git status --porcelain --untracked-files=no -> []`.

## 1. Whole suite

`python scripts/github_wrapper.py ci runs --sha 7326c236…` -> `{"runs": [], "cut": null}`, exit 0; no remote branch.
**CI whole-suite verdict: pending (no push possible).** Local full suite not run (dispatch). `verify/full-suite.txt`.

## 2. Mutants (paired tests only)

| id | mutation | result | capture |
|---|---|---|---|
| w1-decide | `if newest in holds:` -> `if False:` | killed, 3 failed | mutant-wave-1 |
| w1-any-hold | `if newest in holds:` -> `if holds:` (AC-5.1) | killed, 16 failed / 25 passed | mutant-wave-1 |
| w1-held-valid | `_held_is_valid`: `UPDATE_STEPS_SHAPE_REASONS` -> `UPDATE_STEPS_REASONS` | killed, 1 failed | mutant-wave-1 |
| w1-lock-holds-guard | `lock_holds`: `is_release_tag` -> `isinstance(entry, str)` | killed, 5 failed / 23 passed | mutant-wave-1 |
| w2-render-holds | `render_lock`: `if holds:` -> `if False:` | killed, 2 failed | mutant-wave-2 |
| w2-held-after | `held_after`: `>` -> `>=` | killed, 1 failed | mutant-wave-2 |
| w2-listed-holds / w2-throttled-holds | no `holds=` passed to `decide` | killed, 20 / 8 failed | mutant-wave-2 |
| w2-file-held | `file_step` held branch -> `if False:` | killed, 1 failed / 3 passed | mutant-wave-2 |
| w2-file-reads-tree | `trunk_holds` reads the working tree | killed, 2 failed / 2 passed | mutant-wave-2 |
| w2-file-held, w2-listed-holds | same, E2E file | killed, 1 failed each | mutant-final |
| w3-history-holds | `check_history` ignores `lock.holds` | killed, 1 failed | mutant-wave-3 |
| w3-new-holds | `new_holds` drops the lock's tag | killed, 1 failed | mutant-wave-3 |
| w3-unfiltered-holds | `new_holds` returns every hold unfiltered | killed, 1 failed | mutant-wave-3 |
| w3-check-order | `wanted >= locked` -> `>` | killed, 1 failed | mutant-wave-3 |
| w3-hold-line | no `hold` line | killed, 1 failed | mutant-wave-3 |
| **w3-rollback-drops-holds** | `new_holds`: `[*self.lock.holds, self.lock.release_tag] if self.rollback` -> `[self.lock.release_tag] if self.rollback` | **SURVIVED `11 passed, 32 deselected in 450.88s`** | mutant-wave-3 |
| w4-held-lock | `held_lock` drops `self.tag` | killed, 2 failed | mutant-wave-4 |
| w4-no-restore | no `self.restore(...)` | killed, 2 failed | mutant-wave-4 |
| w4-mixed-restore | `RESET_HARD` `--hard` -> `--mixed` | killed, 2 failed | mutant-wave-4 |
| w4-merge-hex | `MERGE_ID_RE` accepts `A-F` | killed, 1 failed | mutant-wave-4 |
| w4-other-release | other-release refusal -> `if False:` | killed, 1 failed | mutant-wave-4 |
| w4-contract-word | contract doc `rolled-back` -> `rolled back` | killed, 1 failed | mutant-wave-4 |
| **w4-drop-parent-holds** | `held_lock`: `[*holds, *self.parent_lock.holds, self.tag]` -> `[*holds, self.tag]` | **SURVIVED `4 passed, 39 deselected in 165.34s`** | mutant-wave-4 |
| w5-no-history | `verify` runs no `check_history` | killed, 1 failed | mutant-wave-5 |
| w5-head-not-parent | `PREVIOUS_LOCK_OBJECT` names `HEAD:` | killed, 1 failed | mutant-wave-5 |
| w5-previous-none | no-lock `HEAD^1` -> `"v2999.01.01"` | killed, 1 failed | mutant-wave-5 |
| w5-recorded-guard | `recorded_release` drops `is_release_tag` | killed, 1 failed | mutant-wave-5 |

Green, no mutant: waves 1-2 `124 passed, 348 deselected in 168.72s` (`verify/green-wave-1-2.txt`); waves 3-5
`32 passed, 25 deselected in 656.74s` (`verify/green-wave-3-4-5.txt`); E2E and text suites `380 passed in 125.45s`,
exit 0 (`verify/green-final.txt`). The `exit=1` of the two coverage runs is `FAIL Required test coverage of 80% not
reached` of a selective run, not a test failure.

## 3. Vacuity — FAILED-TO-REFUTE

No skip, xfail, commented-out or deselected test in `git diff origin/main...HEAD`. The `except Exception` of the
lock-test helpers turns a raise into a `RAISED …` value the assertion compares. Removed test lines are docstrings,
imports and the E2E `assert_check` refactor, re-added with its assertions (UB-7).

## 4. Red for the right reason — FAILED-TO-REFUTE

`python .claude/hooks/red_for_right_reason.py evidence/red/wave-N.txt` -> `OK`, exit 0, N = 1..5 (74, 40, 6, 8, 4
failed). Failures are `AssertionError`s; no load error.

## 5. Coverage of the change

`python tmp/verify_new_missed.py` (added lines of `git diff origin/main...HEAD` that the term-missing reports list):
lines run only in an entry-script child (`child=True`) are discounted after reading the tests. Unexercised added
lines that serve a criterion:

- AC-3.3 (`RollbackCommand.update_merge`): the refusals `MESSAGE_MERGE_NO_LOCK`, `MESSAGE_PARENT_NO_LOCK`,
  `MESSAGE_MERGE_NO_RELEASE`; `merge_commits`'s `MESSAGE_NO_HEAD`; `ProjectGit.revert_merge`'s raise for an exit
  other than 0 and 1 (a failure after the revert began). `test_rollback_refusals_leave_the_tree` builds one "not an
  update merge" case, `MESSAGE_NOT_UPDATE_MERGE`.
- AC-4.2 (`recorded_release`): the `except (ValueError, RecursionError)` and not-an-object returns; the cases of
  `test_verify_history_without_parent_or_lock` are a root commit, no lock and `v2026.13.01`.

## Findings

- **R-1 (AC-5.2, REFUTED).** "with `--rollback`, the release tag of the lock it replaces" besides its holds newer
  than the release: no test runs `apply --rollback` over a lock that holds a tag, so w3-rollback-drops-holds survives.
- **R-2 (AC-3.1, REFUTED).** "every hold … of the first parent's lock that is newer than the first parent's release
  tag": no fixture's first-parent lock holds a tag (`test_rollback_after_rollback_keeps_both_holds` gets
  `v2000.01.03.1` from `HEAD`'s lock); w4-drop-parent-holds survives. The E2E reverts by hand.
- **R-3 (AC-3.3, REFUTED).** The five unexercised refusal and failure lines of § 5.
- **R-4 (AC-4.2, REFUTED).** A `HEAD^1` lock that does not parse, or is no JSON object, is never tested.
- O-1: in `RollbackCommand.run`, `required_commit(HEAD)` after the commit is outside `revert_and_commit`'s restore;
  design D4 scopes the restore to steps 7-9, AC-3.3 says "Any failure after the revert began".
- O-2: `red/wave-2.txt` also holds a Hypothesis `FlakyFailure` of the existing
  `test_reconcile_keeps_lowest_and_closes_only_own` ("git fetch of the release notes … did not finish within 60
  seconds"); red waves 1-2 ran with `-n 2` and over fewer modules than `tasks.md` names.
- O-3: unexercised guards no criterion names: `lock._release_key` and `verifying.history_key` raises, the
  `OSError` branch of `working_tree_holds`, `RollbackCommand.parent_lock`'s three errors, `required_commit`'s
  `MESSAGE_NO_COMMIT`, the error raises of `IsolatedGit.resolve_commit` and `is_ancestor`, `read_objects` of no
  names, and the moved `MESSAGE_NOT_TOP_LEVEL` check.

## Claims not refuted

AC-1.1, AC-1.2, AC-1.3, AC-2.1, AC-3.2, AC-3.4, AC-4.1, AC-4.3, AC-5.1, UB-4 (killers above); AC-3.3 restore and the
hex, no-lock, no-commit, not-merge, not-contained, other-release, branch and not-clean refusals; UB-7 (green
runs, no assertion removed).

## Tree

Every mutant restored; `git status --porcelain --untracked-files=no` empty. Untracked: `evidence/verify/` captures
and this report. `tmp/` verifier scripts removed. No commit made; `.kiro/` untouched.

REFUTED R-1 R-2 R-3 R-4
