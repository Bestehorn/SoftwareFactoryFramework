# Verifier report — issue #171

## Iteration 1

Head `7326c236e33dd3eb4d4a25833af8710844751e69`. Runs: `python scripts/run_tests.py --workers 1 <files> -k <expr>`, one
at a time; each mutant one text replacement, restored by `git checkout -- <file>`; captures under `evidence/verify/`.

1. Whole suite: `github_wrapper.py ci runs --sha 7326c236…` -> `{"runs": [], "cut": null}`; CI verdict pending (no
   push possible). `verify/full-suite.txt`.
2. Mutants: 27 killed (`mutant-wave-1..5.txt`, `mutant-final.txt`); two SURVIVED: w3-rollback-drops-holds (`new_holds`
   -> `[self.lock.release_tag] if self.rollback`, `11 passed, 32 deselected`) and w4-drop-parent-holds (`held_lock` ->
   `[*holds, self.tag]`, `4 passed, 39 deselected`). Green without mutants: `green-wave-1-2.txt` (124 passed),
   `green-wave-3-4-5.txt` (32 passed), `green-final.txt` (380 passed).
3. Vacuity: FAILED-TO-REFUTE.
4. Red for the right reason: FAILED-TO-REFUTE (`red_for_right_reason.py` -> `OK`, waves 1-5).
5. Coverage: unexercised added lines serving AC-3.3 (`update_merge`'s `MESSAGE_MERGE_NO_LOCK`, `MESSAGE_PARENT_NO_LOCK`,
   `MESSAGE_MERGE_NO_RELEASE`; `merge_commits`'s `MESSAGE_NO_HEAD`; `ProjectGit.revert_merge`'s raise) and AC-4.2
   (`recorded_release`'s parse-failure and not-an-object returns).

Findings: R-1 (AC-5.2) no test runs `apply --rollback` over a lock that holds a tag; R-2 (AC-3.1) no fixture's
first-parent lock holds a tag; R-3 (AC-3.3) the five lines of 5.; R-4 (AC-4.2) a `HEAD^1` lock that does not parse or is
no JSON object is never tested. Outside the verdict: O-1 `required_commit(HEAD)` after the commit is outside
`revert_and_commit`'s restore; O-2 `red/wave-2.txt` holds a Hypothesis `FlakyFailure` of
`test_reconcile_keeps_lowest_and_closes_only_own` (a 60-second fetch timeout) and ran with `-n 2`; O-3 unexercised guards
no criterion names (`lock._release_key`, `verifying.history_key`, `working_tree_holds`'s `OSError`, `parent_lock`'s
errors, `required_commit`'s `MESSAGE_NO_COMMIT`, `resolve_commit`/`is_ancestor` raises, `read_objects` of no names,
`MESSAGE_NOT_TOP_LEVEL`). Not refuted: AC-1.1-1.3, AC-2.1, AC-3.2, AC-3.4, AC-4.1, AC-4.3, AC-5.1, UB-4, UB-7, the other
AC-3.3 refusals and the restore. Tree restored; no commit made.

REFUTED R-1 R-2 R-3 R-4

## Iteration 2

Head `ace7e192516d68e18eac994fc88cd183ba815c2e` (adds five tests). Scope R-1..R-4. Same run and restore method; captures
`evidence/verify/iteration-2-*.txt`, each ending `restored: git status --porcelain --untracked-files=no -> []`.

- Whole suite: `ci runs --sha ace7e192…` -> `{"runs": [], "cut": null}`, exit 0; `git ls-remote --heads origin
  issue-171-rollback-hold-in-lock` empty. CI whole-suite verdict: PENDING (push blocked). `iteration-2-full-suite.txt`.
- Baseline, no mutant: the five new tests `5 passed, 47 deselected in 133.86s`, exit 0 (`iteration-2-green.txt`).

| id | mutation | paired test | result | capture |
|---|---|---|---|---|
| R-1 | w3-rollback-drops-holds, as iteration 1 | `test_apply_rollback_keeps_newer_holds` | killed `1 failed`: holds `['v2000.01.03']`, not `['v2000.01.03', 'v2000.01.05']` | r1-new-holds |
| R-2 | w4-drop-parent-holds, as iteration 1 | `test_rollback_keeps_first_parent_holds` | killed `1 failed`: lock holds `['v2000.01.03']`, not `['v2000.01.02.1', 'v2000.01.03']` | r2-held-lock |
| R-3 | `if merged is None:` -> `if False:` | `test_rollback_refuses_merges_without_lock_or_release` | killed `1 failed`: two reasons share one wording | r3-merge-no-lock |
| R-3 | `if document is None:` -> `if False:` | same | killed `1 failed`: `exit 1, not 22` | r3-parent-no-lock |
| R-3 | `if tag is None:` -> `if False:` | same | killed `1 failed`: `exit 1, not 22` (`TypeError`) | r3-merge-no-release |
| R-3 | `if head is None:` -> `if False:` | same | killed `1 failed`: `exit 1, not 22`, `HEAD` not named | r3-no-head |
| R-3 | `revert_merge`: `not in REVERT_ACCEPTED` test -> `if False:` | `test_revert_merge_raises_on_other_exits` | killed `1 failed`: `{2: None, 128: None}` | r3-revert-raise |
| R-4 | `except (ValueError, RecursionError)` -> `except (RecursionError,)` | `test_verify_history_with_unreadable_previous_lock` | killed `1 failed`: `JSONDecodeError` out of `verify` | r4-unparsed |
| R-4 | `if not isinstance(parsed, dict):` -> `if False:` | same | killed `1 failed`: array case `(1, [])`, not `(0, [])` | r4-not-object |

R-1, R-2, R-3, R-4: FAILED-TO-REFUTE.

Vacuity of the five new tests: FAILED-TO-REFUTE. `ace7e19`'s test diff adds no skip, xfail, `pytest.mark` or
commented-out test and removes no `assert`; each test passes on the baseline and fails under its mutants above.

Tree: each mutant restored by `git checkout -- <file>` in the command that ran it; after the last restore
`git status --porcelain --untracked-files=no` printed nothing. The one tracked change left is this report, which
`ace7e19` committed and the dispatch asked to append to. No commit made; `tmp/` and `.kiro/` untouched.

Iteration 2 grades R-1..R-4 only; the CI whole-suite verdict for `ace7e19` is pending.

VERIFIED
