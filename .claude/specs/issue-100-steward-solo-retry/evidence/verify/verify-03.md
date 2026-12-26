# Adversarial verification 03 - issue #100 part 2

Tree: worktree `issue-100`, branch `issue-100-steward-solo-retry-exempt-files`, HEAD
`74b53282eecf62544442aa1a4516d2df750e48ee`. Scope: `test/forge/forge_merge_steward.py`, the
`test/test_forge_suite_layout.py` rows, the `docs/forge-suite.md` token table (AC-5.1 to AC-5.3, UB-11). No
`test/forge` test ran locally. The layout mutants ran in a detached scratch worktree at the same SHA
(`tmp/i100-v3-mut`), since removed; the shared worktree was never edited.

## CI verdict (run 51936960259)

- `get-run`: `head_sha` `74b53282...48ee` (= HEAD), event `pull_request`, PR 157, `completed` / `success`,
  `run_attempt` 1.
- `get-jobs`: forge (160578608210), verify (types), verify (security), forge-gitlab, verify (lint), verify (tests),
  report: all `completed success`.
- The forge job installed `0.1.dev1+g911bb57a9`, the PR merge commit; base `ca6493f` is an ancestor of 74b5328
  (`git merge-base --is-ancestor` exit 0), so that merge's tree is 74b5328's.
- `ci grep ... --job '^forge$'`: `-m pytest -ra --tb=short --continue-on-collection-errors test/forge` (no `-k`, no
  `-m`); `collected 50 items`; log line 573 `test/forge/forge_merge_steward.py::test_a_batch_lands_past_a_failing_pr`,
  its live log, line 596 `PASSED [ 92%]`, teardown `Deleted this run's repository`; `50 passed in 395.69s`. No
  FAILED, ERROR, SKIPPED, XFAIL or deselected outcome in the job log.

## The log's story

- Tick 1: `steward/train-20261226105444e30f198-1`, `-2`, `-3`, all `failure` (runs ...538041, ...540234, ...542343):
  one batch of three.
- Tick 2: `...105515e30f198-1` and `-2` `success` (the batch of #5, #6); `...105519e30f198-1` `failure` (run
  ...600759): a second batch id with one train, the solo train, built after the batch.
- Tick 3, then `PASSED`. This matches the assertions after each tick.

## Assertions pinning AC-5.1 (function: assert text) and the steward change each kills (reasoned)

| Assertion | AC | Mutant of `merge_steward.py` it kills |
|---|---|---|
| `_assert_nothing_landed`: `trunk == queue.workflow_sha`; `not missing` (queue, queue-retried) | 2.1 | R4 `after_red_train` drops at the first failure |
| `_assert_retried_alone`: `[train.solo for train in solos] == [(queue.culprit.pull,)]` | 2.2 | R1 the base `plan` (ca6493f, `break`, no retried branch): tick 2 rebuilds `#4`, `#4 #5`, `#4 #5 #6` with no `Steward-Solo`, `[] == [(4,)]`; R3 `build` drops the `TRAILER_SOLO` line |
| same: `len({train.batch ...}) == 1 and named == expected`; `sorted(last.prs) == expected` | 2.2 | R2 no `continue` after `solo = pr` in `_choose` (culprit in the batch too: `[4, 5, 6] != [5, 6]`); non-cumulative trains |
| `_assert_batch_landed`: `trunk == last.sha`; `_assert_change_landed`: the `landed <sha> (PR #n,` comment, `found[0] == STATE_CLOSED or found[1] is True` | 5.1, 2.6 | R5a `finish` returns early while a solo batch exists (nothing lands); R6 the batch built on the solo train (red); a merge commit or train 1 only; the landing comment or close dropped |
| same: `not remaining` | 5.1 | R5b `_finish_solo` keeps `beside` true after the landing (solo judged a tick late) |
| `_assert_culprit_returned`: `LABEL_FAILED in labels and not kept` | 3.1 | R5b; R7 `_judge_solo` calls `_end_retry` on a red solo train |
| same: `LABEL_REWORK in issue and LABEL_IN_PROGRESS not in issue` | 3.2, 5.1 | `_return_issue` or `issue_release_claim` dropped |
| same: the comment holds `left`, `RED_SOLO_REASON` and `solo_url` | 3.2 | R8 `solo=False` in `_judge_solo` (ordinary text, no "CI failed on its solo retry"); R9 a link other than the solo run's |

AC-5.2: the CI forge job ran and passed the test (above). AC-5.3: `test_the_setup_note_names_the_credential`
(V3-1). UB-11: `test_the_steward_test_owns_its_repository`.

Vacuity: Grep `skip|xfail|deselect|collection_modifyitems|pytest_collect|importorskip|pytest\.mark|def pytest_` finds
no hit in `forge_merge_steward.py` or `test/forge/conftest.py`. Nothing swallows an exception: `_load_steward`
re-raises, the fixture's `try` has only `finally: git.close()`, and `Steward._do` catches nothing. The early
`return []` in `_read_trains` feeds assertions that fail on `[]`. Every wait fails at its deadline (`_await`).

## Layout mutants (local, scratch worktree)

| Id | Mutation | Run | Result |
|---|---|---|---|
| base | none | `run_tests.py test/test_forge_suite_layout.py -k "setup_note_names_the_credential or steward_test_owns_its_repository"` | `2 passed in 20.45s` |
| MB+MC | `steward_queue(worker_id, ephemeral_repository)`; `support.provision(` renamed | same | killed, `1 failed, 1 passed`: the AssertionError lists ``calls no `provision` `` and ``:681: `steward_queue` takes the session fixture `ephemeral_repository` `` |
| MA | token table: Actions `read`, Workflows row deleted | same | SURVIVED: `test_the_setup_note_names_the_credential` passed |
| MA+S | MA plus the 563b40a sentence removed | `-k setup_note_names_the_credential` | `1 failed`: `does not name: ['the permission Actions (write)', 'the permission Workflows (write)']` |

## Findings

- **V3-1 REFUTED (AC-5.3).** `missing_permissions` accepts any line that names a permission together with the word
  "write". The 563b40a sentence "With Workflows write and Actions write the token can run any workflow..." is such a
  line for both grants. So the row passes when the token table lists Actions read and no Workflows (MA), and fails
  only when that sentence goes as well (MA+S). The red capture failed on a note without that sentence. The row no
  longer pins the permission list that AC-5.3 requires.
- **V3-2 (does not refute AC-5.1).** A solo train built on the batch's last train instead of the trunk survives the
  forge test: tick 3 lands the batch, and `_judge_solo` takes the `train.base == trunk` path and drops the culprit
  with the solo text. The unit row `test_a_failed_pr_is_retried_alone_beside_the_next_batch` kills it ("the solo train
  is not on the trunk", `Steward-Base`).
- **V3-3.** Judging the solo train before the batch gives the same end state here, because the red solo train moves
  no trunk. AC-2.6's order is pinned by the unit suite, not end to end.
- **V3-4.** The forge test reads the culprit's labels and its issue's comment, not the PR comments of AC-2.1 and AC-3.2.
  The unit suite pins those (`RETRY_ALONE_PHRASE`).
- **V3-5.** `assert solo_url` always holds once `_await_trains_finished` settles, because `ci_state` answers
  `html_url` for any run it finds. Its role is to guard `solo_url in body` against `"" in body`.
- **V3-6.** Another writer had already modified `evidence/ci-verdict.txt` before this run; I did not touch it.

## Restoration

Mutants applied only in `tmp/i100-v3-mut`, then `git worktree remove --force`; `git worktree list` no longer lists
it and the directory is gone. Shared worktree: HEAD 74b5328; `git status --porcelain` lists V3-6's path and this
report only. Nothing committed. Captures are quoted above; their tmp files were deleted.

Verdict: REFUTED V3-1
