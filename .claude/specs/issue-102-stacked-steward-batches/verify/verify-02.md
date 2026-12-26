# Adversarial verify, iteration 02 (delta), issue #102

Tree: worktree `issue-102`, HEAD ff88428. `ci runs --sha ff88428707305fd9dcb52d4cade9ef7b2c178ea3` returned
`"runs": []`, so no CI verdict exists. The file's green run is the lead's `evidence/green/rework-2.txt`, "242 passed in
1221.51s (0:20:21)". Each mutant was one Edit, then `python scripts/run_tests.py src/payload/test/test_merge_steward.py
-k "<expr>"`, then `git checkout --` in the same shell step. `merge_steward.py` is unchanged since d600429
(`git diff d600429 HEAD --stat -- src/` lists only the test file).

## Mutants

Row A = `test_a_failed_deploy_dispatch_deploys_the_newest_landing_next_tick`, row B =
`test_an_incomplete_upper_landing_holds_the_solo_train_and_every_deploy`. "Seven rows" = A, B,
`test_an_incomplete_landing_holds_the_stack` and `test_two_stacked_batches_land_in_one_tick`, both hosts where
parametrized.

| Id | Mutation | Run | Result |
|---|---|---|---|
| M2-c | `Steward.after_batch_landed`: `if tip is None:` | A, B | killed, "2 failed, 2 passed in 83.63s", A on FakeHost and MarkingHost: "not one deploy, of the upper train 3c281d6e…: [('deploy', 'd1b4c13b…')]" |
| M2-c-v2 | `after_batch_landed`: `is_ancestor(ancestor=tip, descendant=sha)` (keeps the older landing) | A, B | killed, "2 failed, 2 passed in 92.11s", A on both hosts |
| M2-c-v3 | `Steward.land`: `after_batch_landed` only `if not landed_upto` (a completion tick deploys nothing) | A, B | killed, "4 failed in 106.81s": "not one deploy, of the upper train …: []" |
| S-1 | `Steward._finish_solo`: drop `settled and` | B, `incomplete_landing_holds_the_stack` | killed, "2 failed, 1 passed in 69.08s", B on both hosts: "PR #4 gained comments in a tick that judged none of its trains: ['merge-steward: its solo retry passed …"; the old AC-2.5 row passes |
| S-2 | `Steward.land`: both `self._landed_tip = None` to `pass` | as S-1 | killed, "2 failed, 1 passed in 68.09s", B on both hosts: "a tick that left a landing's records incomplete dispatched a deploy" |
| S-2a | `Steward.land`: only the reset after the push to `pass` | seven rows | survived, "7 passed in 139.27s" (V2-2) |
| S-2b | `Steward.land`: only the reset before `return False` to `pass` | seven rows; whole file | survived, "7 passed in 129.39s"; whole file "242 passed in 1019.12s (0:16:59)" (V2-1) |
| W-1 | temporary witness row (V2-1), original code / under S-2b | `verify02_witness` | "2 passed in 27.91s" / "2 failed in 29.12s" |
| T-1 | `FakeHost.trigger_deploy`: drop `self._maybe_fail(name=FAIL_TRIGGER_DEPLOY)` | A | killed, "2 failed in 28.16s": "Failed: DID NOT RAISE HostError" |
| T-2 | `assert_tested_landing`: `admitted` empty | A | killed, "2 failed in 34.96s", raised from `checked_tick(world=world, interrupted=True)` → `assert_tested_landing`: "P1 admits only []" |

## Findings

### V2-1: the failure-path reset in `Steward.land` is untested on a completion (AC-2.6, P3). REFUTED
Location: `src/payload/scripts/merge_steward.py` `Steward.land` (the `self._landed_tip = None` before `return False`).
`src/payload/test/test_merge_steward.py` row B.
Evidence: S-2b passes the whole file. In row B the incomplete upper landing is pushed in the same tick, so the reset
after the push already clears the noted lower tip. Row B kills S-2 only because S-2 removes both resets. A completion
(`landed_upto`) makes no push and skips that reset, so the failure-path reset is its only guard. The path is
reachable. A tick lands both batches and the dispatch raises, so the trains stay (row A's tick 2). In the next tick
the lower batch completes and is noted, and then one record write of the upper landing fails. Witness W-1 (temporary,
reverted): row A's first two ticks, then PR 2's first `pr_remove_label` raising `HostError`, then `assert_held`. On the
original code: "2 passed in 27.91s". Under S-2b: "2 failed in 29.12s", "AssertionError: a tick that left a landing's
records incomplete dispatched a deploy: [('deploy', '438095e81bdf')]". Both resets are <!-- pragma: allowlist secret -->
`+` lines of the branch (`git diff ca6493f HEAD -- src/payload/scripts/merge_steward.py`). Missing row: row A's set-up,
then a completion tick in which a record write of the upper landing fails. It asserts `assert_held`, and then one
deploy, of the upper SHA, on the tick after.

### V2-2: S-2a is equivalent under every fault the fake host injects. Not counted
Evidence: S-2a passes the seven rows. In `Steward.land`, a `HostError` from `after_landing` is caught and takes the
failure-path reset. On success, `after_batch_landed(sha=target.sha)` replaces any earlier tip, because `target`
descends the trunk that `is_ancestor(ancestor=trunk, descendant=target.sha)` checked, and that trunk contains the
earlier landing. The reset after the push therefore decides only when an exception other than `HostError` escapes
`after_landing`. `FakeHost._maybe_fail` raises only `ms.HostError`.

### V2-3: `DEPLOYING`'s `deploy_workflow` is inert in the rows. Observation, not counted
Evidence: only `GitHubAPI.trigger_deploy` reads `deploy_workflow`, and `FakeHost.trigger_deploy` ignores the settings.
`test_two_stacked_batches_land_in_one_tick` asserts a deploy with `{BATCH_SIZE: 1}` alone. The comment's "so each
landing tick has a deploy to dispatch" does not hold for FakeHost. No assertion depends on it.

## Vacuity of the rework
- Grep for `pytest.skip|mark.skip|xfail|importorskip|assert True|deselect` and commented-out tests in
  `test_merge_steward.py`: no match.
- The injection fires and is required: T-1. Row A also asserts `fail_once[FAIL_TRIGGER_DEPLOY] == 0` and no recorded
  deploy after tick 2. In row B, `fail_once[FAIL_ISSUE_COMMENT] == 0` holds, issue #102 has no landing line, and PR 1
  references no issue, so the failure lands on the upper landing.
- `checked_tick(..., interrupted=True)` fails when no `HostError` is raised (T-1), and it runs P1 after the tick
  (T-2). In row A that tick moves the trunk, so P1 does not return early.

## Disposition of iteration 01
- V1-1: closed. M2-c, M2-c-v2 and M2-c-v3 are killed by row A on FakeHost and MarkingHost.
- V1-2: closed. S-1 is killed by row B on both hosts, and the old AC-2.5 row alone still passes under it.
- V1-3: not closed. S-2 is killed, but S-2b survives the file on a reachable path (V2-1).
- V1-4: closed. `git diff 3763f1d HEAD -- src/payload/test/test_merge_steward.py` has hunks only in the module
  docstring, `FAIL_TRIGGER_DEPLOY`, `FakeHost.trigger_deploy`, `World` (d600429's `RETRY_CULPRIT_ONCE`),
  `checked_tick`, one test docstring and the two new rows. None is in `admitted_landings` or
  `assert_tested_landing`, so the oracle is byte-identical to 3763f1d's.

## Restored
Every mutation and the witness row were reverted with `git checkout --`. After that, `git diff --stat HEAD` was empty,
and rows A and B re-ran green: "4 passed in 104.04s". The temporary `tmp/verify-02/` capture was deleted.
`git status --porcelain` shows this file, `evidence/REPORT.md` and `evidence/green/rework-2.txt`.

Verdict: REFUTED
