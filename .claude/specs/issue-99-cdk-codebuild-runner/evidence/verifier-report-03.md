# Verifier report 03: delta re-verification of d015335..5581374

Subject: commits 5a6dc71 and 5581374. Worktree HEAD is `55813741b18f96507fb9bfc7db0a4917dd472835`. <!-- pragma: allowlist secret -->
Every local run used `scripts/run_tests.py` with node ids and the worktree interpreter. No suite and no forge suite ran
locally. No AWS call, no `credentials/` access, no environment variable, no `gh`. Each mutant was applied alone, run,
and reverted with `git checkout -- <file>`; `git hash-object` matched the HEAD blob after each one.

## Claims

| Id | Claim | Command | Result | Capture |
|---|---|---|---|---|
| V1 | Suite green on the pushed SHA | wrapper `get-run`, `get-jobs`, `ci grep` on run 52167670660 (main checkout) | FAILED-TO-REFUTE | run `ci`, `pull_request`, head_sha = HEAD, `completed`/`success`. All 7 jobs `success`. verify (tests): `7971 passed in 190.12s`, `1273 passed in 17.83s`. forge: `52 passed in 516.29s`, `test_two_stacked_batches_land` followed by `PASSED [ 92%]`. forge-gitlab: `49 passed in 280.08s`. report: `CHECK SUMMARY - 7 passed, 0 failed, 0 skipped` |
| R1-N1 | `main` reads every entry's context key | N1: `cdk/app.py` `main` calls `read_token_versions(app=app, accounts=accounts[:1])`; the 2 `main` tests (6 nodes) | FAILED-TO-REFUTE (killed) | `4 failed, 2 passed in 46.96s`. `[second-entry-version-id]`: `AssertionError: main synthesized the stacks ['SffRunnerToken-dev', 'SffRunnerToken-staging'], not ['SffRunner-staging', 'SffRunnerToken-dev', 'SffRunnerToken-staging']`. `[both-version-ids]` lacks `SffRunner-staging`. Both cases fail in-process and through `runpy`. `[first-entry-version-id]` passes, as it should: N1 is equivalent there |
| S1 | `_choose` passes over a queued PR the trunk already holds | M2: `if False and self._head_landed(pr=pr):`; `test_a_landed_pr_the_queued_listing_still_lists_is_passed_over` (2 nodes) | FAILED-TO-REFUTE (killed) | `2 failed in 73.05s`. Both params fail with `AssertionError: after the landing tick the train branches {'…-1': <trunk>, '…-2': <trunk>} remain`, and the stdout shows `push trains` after `PR #2: -label queue`. That is the symptom of CI run 52159116377 |
| S2 | The pass-over is reported | M3: `_head_landed` `if False and said not in self.report.lines:`; same 2 nodes | FAILED-TO-REFUTE (killed) | `2 failed in 190.64s`. `AssertionError: the report does not say 'PR #1: passed over — its head f1c939a62cb7 is on the trunk already'` |
| S3 | A PR whose head is not on the trunk is not passed over (dispatch item 3) | M4: `_on_the_trunk` returns `True` once `has_commit` holds. Run (a): the paired 2 nodes plus the 4 `Depends-on` tests (5 nodes). Run (b): `test_a_moved_trunk_lands_nothing_and_rebuilds` and `test_a_failed_pr_is_retried_alone_beside_the_next_batch` | FAILED-TO-REFUTE (killed by (b)) | (a) survived, `7 passed in 87.67s`. (b) `2 failed in 22.21s`: `AssertionError: the batch is rebuilt on the new trunk in the same tick` after `PR #1: passed over — its head b6ead46568b5 is on the trunk already`, a head that is in the clone but not on the trunk. Also `AssertionError: no single train in flight carries a Steward-Solo: trailer`, with PRs 1-3 passed over. Both tests are green at HEAD (CI above; the moved-trunk test is in G) |
| S4 | The ancestry runs from the head to the trunk | M5: `is_ancestor(ancestor=self.trunk_ref, descendant=sha)`; the 7 nodes of S3 (a) | FAILED-TO-REFUTE (killed) | `2 failed, 5 passed in 61.88s`. Both paired params fail with `AssertionError: after the landing tick the train branches … remain`. The 5 `Depends-on` nodes pass |
| Q3 | `dependency_state` is unchanged | Read `Git.has_commit`, `Git.is_ancestor`, `_on_the_trunk`, `dependency_state`; Grep the tests for doubles | FAILED-TO-REFUTE | Before the delta: `head and has_commit(head) and is_ancestor(head, trunk_ref)`. After: `_on_the_trunk(sha=head)`, which makes the same 3 checks in the same order and short-circuits the same way. `has_commit` is `git cat-file -e <sha>^{commit}` exit 0. `is_ancestor` is `git merge-base --is-ancestor` exit 0 (1 means not an ancestor, 128 an error; both give False). The keywords match `has_commit(self, sha)` and `is_ancestor(self, ancestor, descendant)`. No test overrides either method (Grep: no hit outside `merge_steward.py`) |
| X | The delta's tests are not vacuous | Read the diff of `test/cdk/test_app.py` and `src/payload/test/test_merge_steward.py`; Grep both for skip/xfail/importorskip/deselect | FAILED-TO-REFUTE | 0 hits. No assertion is weakened: the earlier single case is kept as `first-entry-version-id`, with the same exact stack-set check and version-id check. The new steward test fails under M2, M3 and M5. Its `others` check in `test_app.py` can only fail in the both-ids case; the exact-set check carries the other two |
| RED | The red capture fails for the right reason | Read `evidence/steward-replan-red.txt` | FAILED-TO-REFUTE | `2 failed in 28.31s`. Both params fail on `AssertionError` at the train-branches assertion. There is no collection or import error |
| C | The new lines run | the restored tree: the paired 2 nodes, moved-trunk and depends-on, with `-oaddopts=… --cov=src/payload/scripts --cov-branch --cov-report=term-missing` | FAILED-TO-REFUTE | `4 passed in 52.96s`. Every line runs: the `_choose` guard, `_on_the_trunk`, `_head_landed` and `dependency_state`'s new condition, and both arcs of the guard and of `_on_the_trunk`'s first check run too. One arc never runs: `_head_landed` skipping a line already reported in the same tick (`2053->2055`). That is report de-duplication, it serves no criterion, and it is noted, not graded |
| G | The restored tree is green | the 6 `main` nodes; the 4 steward nodes of C | FAILED-TO-REFUTE | `6 passed in 34.45s`; `4 passed in 52.96s` |

## Notes (not graded)

- S3 and S4: the 4 `Depends-on` tests pass under both M4 and M5. So no dependency test checks `dependency_state`'s
  ancestry. The inline check before the delta had the same gap, so the delta neither opens it nor closes it. The pass-over
  guard's ancestry is checked: S4 by the paired test, S3 by the two existing rebuild tests.
- Run history: the first M2 run exited 4 with no pytest output. Its retry ended with exit 107 when the app restarted.
  The coordinator then reverted both mutants, and M2 was re-run from a restored file. N1's result above is the complete
  run (`exit=1`) from before the restart, at the same HEAD.
- I did not touch these paths, which belong to the coordinator: `tasks.md` (modified), `prompts.md` (modified after the
  coordinator's message) and `evidence/ci-run-3.txt` (untracked).

## Tree

`cdk/app.py` is `afb8f9d…` and `src/payload/scripts/merge_steward.py` is `06fe2a7…`, both equal to the HEAD blobs.
`git status --porcelain` lists only the three coordinator paths above and this report. My `tmp/verify3-*.log` files and
`.coverage` are deleted. Nothing under `.kiro/` or `credentials/` was touched. No commit was made.

VERIFIED
