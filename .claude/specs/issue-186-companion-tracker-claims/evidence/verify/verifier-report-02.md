# Verifier report — issue #186, cycle 2

Head under test: `9d8cb187bdd4ae6dfc4c14469f45b378b5c7d822` (branch `issue-186-companion-tracker-claims`, PR 235).
Rework `4b2aab2`; trunk merge `63b817a` is conflict-free: `git merge-tree --write-tree 4b2aab2 cd3819a` gives tree
`8db5744`, which is `63b817a^{tree}`. `9d8cb18` adds one evidence file. Tests ran through
`python scripts/run_tests.py --workers 1 <files> [-k]` from the worktree. Captures: `reverify-02-*.txt`.

## Claims

| Claim | Command | Result | Capture |
|---|---|---|---|
| S1: the whole suite is green on the head | `github_wrapper.py get-run / get-jobs / get-logs 53262480283` | FAILED-TO-REFUTE: `completed`/`success`, head_sha = HEAD, attempt 1, 10 jobs success; verify tests 12981 passed + hook suite 1273; forge 60; forge-gitlab 53; installer-e2e 62 + 62; e2e 3; 0 lines SKIPPED/XFAIL/XPASS; `testpaths` holds `test/` | ci |
| Baseline on the untouched head | texts; new GitHub rows; new GitLab rows | 89 passed (all 9 place ids of the pin), 4 passed, 2 passed | baseline-texts, -github, -gitlab |
| F1: the owner is pinned (cycle-1 W3-B replayed) | T1: "companion's" -> "target's" at auto-work non-negotiable 3 and close-session Step 2; "companion issue X" -> "target issue X" at work-issue Step 2 claim | FAILED-TO-REFUTE: 3 failed, 86 passed, exactly those 3 places of `test_the_companion_tracker_sites_keep_their_reviewed_text` | mutant-t1 |
| F1: owner dropped or renamed | T2: orchestrator "read the companion's open issues" -> "read the open issues"; continue-work Step 5 "on companion issue N" -> "on issue N"; auto-work live updates -> "the upstream issue N" | FAILED-TO-REFUTE: 3 failed, at those 3 places | mutant-t2 |
| F1: step negated | T3: close-session Step 7 "then closes N" -> "then never closes N"; continue-work done -> "then leaves N open"; auto-work ambiguous drop "are commented" -> "are not commented" | FAILED-TO-REFUTE: 5 failed: the pin at those 3 places, plus `test_the_companion_issue_closes_at_the_end_state` at 2 | mutant-t3 |
| F2: GitHub `NotAGitRepositoryError` branch | G1: clause deleted | FAILED-TO-REFUTE: 2 failed, `main let NotAGitRepositoryError escape` | mutant-g1 |
| F2: GitHub both branches | G2: `NotAGitRepositoryError` refuses (`GitHubAPIError`); G3: `CompanionRecordError` returns None | FAILED-TO-REFUTE: 4 failed; outside a clone exit 2 vs the control's 0; unusable root: the read went to `upstream/project` (exit 0), the write got the no-commit line | mutant-g2-g3 |
| F2: GitHub `CompanionRecordError` message | G4: message replaced | FAILED-TO-REFUTE: 2 failed on the log record | mutant-g4 |
| F2: GitLab `InstallModeError` branch | L1: returns None | FAILED-TO-REFUTE: 2 failed; the read sent `GET .../group%2Ftarget/issues/7`, the write got the no-commit line | mutant-l1 |
| F2: GitLab message | L2: `GitLabAPIError(message="mutant L2")` | FAILED-TO-REFUTE: 2 failed on the log record | mutant-l2 |
| GitLab C4 step 2, no clone (extra) | L3: `NotAGitRepositoryError` dropped from the None tuple; `test_gitlab_wrapper_compat.py` (wave-2 pairing) | FAILED-TO-REFUTE: 81 failed, 77 passed, all 81 `AssertionError`; tracker verbs in the compat scratch project, which has no `git init`, log `not a git repository` | mutant-l3 |
| Restore re-confirmed green | `git checkout --` of the 8 mutated files; `git diff --quiet`; rerun | texts + compat 247 passed; new rows 6 passed; HEAD `9d8cb18` | restored-green |
| Step 3: no vacuous tests | grep of `git diff cd3819a...9d8cb18 -- '*.py'` (whole branch) and `git diff 61d7362 4b2aab2 -- '*.py'` (rework) | FAILED-TO-REFUTE: no skip, xfail, importorskip, skipif, collect_ignore or deselect added; the rework deletes no test; its one changed assert, GitLab `assert_refused(exit_code=EXIT_REFUSED)`, is overridden only by the new row (`EXIT_API_ERROR`, design § Error handling: GitLab exits 1) | — |
| Step 4: red for the right reason | the rework adds tests to implemented code; their red is the mutants above | FAILED-TO-REFUTE: every kill is an `AssertionError`; no import or collection error | mutant-* |
| Step 5: every changed line is tested | CI coverage rows vs the added ranges of `git diff -U0 cd3819a...9d8cb18` | FAILED-TO-REFUTE: no added line of the 9 changed product modules is in CI's missed list. GitHub 249, 1227-1228 and GitLab 273, 432, 1157, 1192-1193 are outside the added hunks. The former F2 lines (GitHub `_companion_checkout` `NotAGitRepositoryError` and `CompanionRecordError` clauses, GitLab `InstallModeError` clause) are hit | ci |

## Findings

**F1 closed.** `test_the_companion_tracker_sites_keep_their_reviewed_text` runs once per place (9 ids) and compares each
place's folded Companion bound texts word for word with `TRACKER_SITE_BOUND_TEXTS`. Nine owner and negation mutants,
one per place, each failed the pin at exactly the mutated place. The cycle-1 mutant W3-B now fails 3 rows; in cycle 1
it passed 80.

**F2 closed.** `test_a_tracker_verb_outside_a_clone_takes_the_target_route` and
`test_an_unusable_root_record_refuses_a_tracker_read_and_write` (GitHub and GitLab) reach each `_companion_checkout`
except branch. Each branch, deleted, inverted or with its message replaced, was killed (G1 to G4, L1, L2). CI run
53262480283 hits all of those lines.

No regression: the trunk merge is conflict-free, and CI is green on the merged head with every changed product line
covered. No new finding.

## Tree restoration

Each mutant was reverted with `git checkout --` before the next round; after the last, `git diff --quiet` succeeded
and the rerun was green. Nothing was committed or pushed; `.kiro/` was not touched; my `tmp/verify-186-c2-*` files are deleted.
`git status --porcelain` lists only untracked evidence files: the `reverify-02-*.txt` captures and this report, plus
`evidence/regress/ci-53262480283-9d8cb18.txt`. That last file appeared during this cycle and is not mine; the
porcelain was empty at start.

Verdict: VERIFIED

VERIFIED
