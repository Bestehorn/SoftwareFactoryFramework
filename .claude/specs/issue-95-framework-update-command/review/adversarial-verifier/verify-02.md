# Adversarial verification 02: issue #95, rework 1 (uncommitted on daaba35), V-1 delta

Scope: V-1 (AC-3.3) of verify-01 only. The whole-suite verdict stays with CI (run 51597492559 green on daaba35; the
rework head gets its own run). Captures: `evidence/verify/`. Each mutant was applied with Edit to
`src/payload/scripts/framework_update_issue.py`. Its diff was taken with `git diff --no-index` against a byte copy of
the rework-1 script, and only the matching rows were run with
`python scripts/run_tests.py src/payload/test/test_framework_update_issue.py -k <id>`. Each mutant was then reverted
with Edit, not `git checkout`, because a checkout would also drop the rework's docstring hunks.

## 1. The rework rows, unmutated

`-k "mode_failure_leaves_no_worktree or status_line"`: `14 passed in 142.33s`, exit 0. No skip, and git printed no
memory error. Capture: `rework-1-rows.txt`.

## 2. Mutants

| # | Row (-k) | Mutation | Result | Capture |
|---|---|---|---|---|
| M1 | the-pr-create-fails-after-the-push | `_opened` logs `LOG_BRANCH_LEFT`, then `return 0` instead of `raise` | 1 failed, `exit 0, expected 1` (`assert_silent`): KILLED | mutant-rework-1-pr-create-swallowed.txt |
| M2 | the-temporary-directory-cannot-be-made | the `TemporaryDirectory` `OSError` is logged as a warning and `EXIT_DONE` is returned | 1 failed, `exit 0, expected 1`: KILLED | mutant-rework-1-directory-failure-swallowed.txt |
| M3 | the-temporary-directory-cannot-be-made | the `WorktreeError` message drops the `OSError` text | 1 failed, `DIRECTORY_FAILURE in outcome.err` (`assert_no_settings_directory`): KILLED | mutant-rework-1-directory-error-detail-dropped.txt |
| M4 | worktree-remove-fails-after-set-value-refuses | `_remove`'s except body becomes `pass`, so no warning | 1 failed, warnings `[]` (`assert_cleanup_failure_logged`): KILLED | mutant-rework-1-remove-failure-not-logged.txt |
| M5 | worktree-remove-fails-after-set-value-refuses | `_remove` warns, then re-raises | 1 failed, `SET_VALUE_FAILURE in outcome.err` (the remove's error replaced it): KILLED | mutant-rework-1-remove-failure-reraised.txt |
| M6 | worktree-remove-fails-after-set-value-refuses | `run`'s `finally` drops `self._prune()` | 1 failed, `world.worktrees()` still lists `framework-update-mode-*/worktree` (`assert_no_worktree_left`): KILLED | mutant-rework-1-prune-skipped.txt |
| M7 | worktree-remove-fails-after-set-value-refuses | `run`'s `finally` drops `self._discard(directory=directory)` | 1 failed, the same registration is left: KILLED | mutant-rework-1-directory-not-removed.txt |
| M8 | `mode_opens_settings_pr_from_detached_worktree or mode_failure_leaves_no_worktree` (all 10 `mode` rows) | survival probe: `_discard` and `_prune` re-raise instead of logging | 10 passed: SURVIVED (V2-1, V2-2) | mutant-rework-1-cleanup-failures-reraised.txt |
| M9 | waiting-for-approval-and-needs-the-operator | `_issue_text` names only `list(issue.operator_labels)[:1]` | 1 failed, the line read `waiting for approval, unclaimed`: KILLED | mutant-rework-1-status-names-one-label.txt |

This pass did not re-run the implementer's own mutant (`mutant-rework-1-mode-pr-create.txt`, `LOG_BRANCH_LEFT`
removed). M1 kills the same row on its own.

## 3. V-1 paths, re-graded

| V-1 path | Row | Falsified by |
|---|---|---|
| the temporary directory cannot be created | the-temporary-directory-cannot-be-made | M2, M3 |
| the PR create fails after the push (branch named, error re-raised) | the-pr-create-fails-after-the-push | implementer's mutant, M1 |
| `git worktree remove` fails, is logged, and is never raised over the step's error | worktree-remove-fails-after-set-value-refuses | M4, M5 |
| directory removed and worktree pruned after a failure (D9 step 7; Operability "removes and prunes its worktree in all cases") | worktree-remove-fails-after-set-value-refuses | M6, M7 |
| the temporary directory cannot be removed, and the failure is logged | none | M8 survived (V2-1) |
| `git worktree prune` fails, and the failure is logged | none | M8 survived (V2-2) |

V-1 listed failures of three AC-3.1 steps: the temporary directory, the PR create and the worktree removal. Each now
has a row that fails when its behaviour is removed. V-1 is resolved.

## 4. Findings

### V2-1 — no test makes removing the temporary directory fail
Severity: C
Location: design.md § D9 step 7; `ModeStep._discard`
Defect: no row makes `TemporaryDirectory.cleanup` raise. The `OSError` branch that logs the failure and lets the prune
still run is therefore never exercised: M8 survived on all ten `mode` rows.
Why C: D9 step 7 names failure handling ("logged and never raised over the step's own error") only for
`git worktree remove`. For the directory it names the removal itself ("then the temporary directory goes"), which M7
shows is tested, and not a failure of it. AC-3.1 and AC-3.3 do not name the directory removal.
Risk: without this branch, a clean-up `OSError` escapes `main` as a traceback and the prune is skipped. `main` catches
only `UpdateIssueError`, `SettingsError` and `UpdateCheckError`.
Proposed-edit (optional, never gates): add a `test_mode_failure_leaves_no_worktree` row in which the directory's
`cleanup` raises `OSError`. It asserts exit 1 with the step's own error, the warning, and that the prune ran.

### V2-2 — no test makes `git worktree prune` fail
Severity: C
Location: design.md § D9 step 7, § Operability; `ModeStep._prune`
Defect: no row answers `git worktree prune` with a failure, so its warning branch is never exercised: M8 survived.
Why C: D9 and Operability name the prune ("so no registration outlives the step", "prunes its worktree in all
cases"), and M6 shows the prune is tested. Neither names a prune failure, or what one does to the exit status.
Proposed-edit (optional): add a row that answers `worktree prune` with exit 1 through `recording_processes` and asserts
the warning.

A: 0, B: 0.

## 5. Vacuity scan of the rework rows

Searching `git diff -U0 -- src/payload/test/test_framework_update_issue.py` for
`skip|xfail|importorskip|deselect|collect_ignore|except|mock\.ANY|ANY\b|assert_called|assert True|pass$` matched
nothing (grep rc 1). The new helpers assert concrete values:

- call counts and exact error texts, including the exact branch-left line;
- empty lists of pushes, commits, worktree adds and forge writes;
- the worktree list, the local branches and the remote tips;
- the path and cwd of the remove, and which messages are warnings and which are errors.

The status row is checked by `assert_outcome`, which matches the whole line exactly.

Of the moved assertions, the trunk-unchanged check now runs for every row, and `OP_CREATE_PR not in operations` still
runs for the pre-pushed, set-value and remove rows. The directory row asserts `forge.writes() == []`, and the
PR-create row asserts the one create and `open_prs == {}`. No assertion was weakened. Result: FAILED-TO-REFUTE.

## Claims

| Claim | Command | Result |
|---|---|---|
| AC-3.3 and D9 step 7 paths of §3 tested | M1 to M7 | FAILED-TO-REFUTE |
| AC-3.7 both operator labels named | M9 | FAILED-TO-REFUTE |
| Rework rows green | run_tests -k (rework-1-rows.txt) | FAILED-TO-REFUTE |
| No vacuous or dodged test | diff scan (§5) | FAILED-TO-REFUTE |

## Tree

Every mutant was reverted. After M9's revert, `cmp` against the rework-1 copy found no difference, and
`git diff --stat -- src/payload/scripts/framework_update_issue.py` printed `11 +++++++----` in 2 hunks, both in the
module docstring (the status line, and the busy and off lines). The green run of §1 ran on that same content. No
`framework-update-mode-*` directory is left in the user temp directory (`ls`: no such file). This pass wrote only
`evidence/verify/rework-1-rows.txt`, the nine `mutant-rework-1-*.txt` captures named in §2 and this file. It made no
commit.

Verdict: VERIFIED
