# Adversarial verify, iteration 03 (delta), issue #102

Tree: worktree `issue-102`, HEAD cbce6309d255. `git status --porcelain` before the first mutation listed only the
untracked `evidence/REPORT.md` and `evidence/green/rework-3.txt`. `ci runs --sha` with the full SHA of cbce6309d255
returned `"runs": []`, so no CI verdict exists. The file's green run is the lead's `evidence/green/rework-3.txt`: "244
passed in 871.95s (0:14:31)", then `exit=0`. `git diff d6004297e2cd HEAD --stat -- src/payload/scripts/` is empty, so
cbce6309d255 is test-only. Each mutant was one Edit, then `python scripts/run_tests.py
src/payload/test/test_merge_steward.py -k "<expr>"`, then `git checkout --` in the same shell step. Commit SHAs in
quoted messages are cut to 12 characters and are written outside the quotes.

Rows: A = `test_a_failed_deploy_dispatch_deploys_the_newest_landing_next_tick`, B =
`test_an_incomplete_upper_landing_holds_the_solo_train_and_every_deploy`, N =
`test_a_completed_landing_under_an_incomplete_one_deploys_nothing`. Each runs on FakeHost and MarkingHost. "A+B+N" is
`-k "failed_deploy_dispatch_deploys_the_newest or completed_landing_under_an_incomplete or
incomplete_upper_landing_holds_the_solo"` (6 items).

## Mutants

| Id | Mutation | Run | Result |
|---|---|---|---|
| S-2b | `Steward.land`: the reset before `return False` to `pass` | A+B+N | killed, "2 failed, 4 passed in 76.96s". N fails on both hosts at `assert_held`: "a tick that left a landing's records incomplete dispatched a deploy", the deploy of the lower train 098fd21dec26 (FakeHost). A and B pass |
| S-2 | `Steward.land`: both resets to `pass` | A+B+N | killed, "4 failed, 2 passed in 62.98s". N and B fail on both hosts, each at `assert_held` with the same message. A passes, as in iteration 02 |
| M2-c | `Steward.after_batch_landed`: `if tip is None:` | A+B+N | killed, "2 failed, 4 passed in 91.38s". A fails on both hosts: "not one deploy, of the upper train 1e34487e9ee8…", and the one deploy is of the lower train cb16ffd8fbb8 (FakeHost). N and B pass |
| W-0 | two temporary witness rows, on the original code. W-a is N with `target=1`; W-b is N cut after `assert_held` | `-k verify03` | "4 passed in 41.73s" |
| W-a/S-2b | S-2b against witness W-a | `-k verify03_weaker_target_pr1` | survived, "2 passed in 24.19s" |
| V-c | `Steward.land`: `self.delete_trains(trains=trains)` before `return False` (an incomplete landing loses its trains) | N, W-b | killed, "2 failed, 2 passed in 43.21s". N fails on both hosts: "not one deploy, of the upper train 9264d34829cf…: []". W-b passes |
| M-t | `Steward.tick`: `if not flight.settled: return EXIT_OK` to `pass` | N, B | "2 failed, 2 passed in 52.43s". B fails on both hosts: "a tick that left a landing's records incomplete built trains: ['steward/train-202612262149124af1a47-1']". N passes (V3-4) |
| G | the restored tree | A+B+N | "6 passed in 71.38s (0:01:11)" |

## Findings

### V3-1: the failure-path reset in `Steward.land` is now tested on a completion tick. FAILED-TO-REFUTE
Location: `src/payload/scripts/merge_steward.py` `Steward.land`. The row is N in `src/payload/test/test_merge_steward.py`.
Evidence: S-2b is killed by N on both hosts. N's captured stdout for that tick shows the path V2-1 named. The tick
reads "trunk main at 7209ec5d2722" and then "train 1 is on the trunk already — completing the landing" for both
batches. PR 1's "-label queue" and "-label queue-retried" pass. Then comes "the landing is on the trunk, but its records
are incomplete — the trains stay and the next tick completes them: PR #2: pr_remove_label: 502 (injected for PR #2)",
followed by "start the deploy of 098fd21dec26". That SHA is the lower train: the tick before reads "land 098fd21dec26
on main (train 1 of batch 20261226214059c007a53)". The completion tick makes no push, so the reset S-2b removes is the
only guard.

### V3-2: the refactor of row A kept its mutants killed. FAILED-TO-REFUTE
Evidence: `landed_with_a_failed_dispatch` now holds A's first two ticks, and A still kills M2-c on both hosts. S-2 is
still killed, by B and now also by N. A did not kill S-2 in iteration 02 either. Its completion tick notes both
landings with no failure, so `after_batch_landed` replaces the lower tip with the upper one.

### V3-3: `fail_one_removal` fires where row N needs it, and every half of N carries weight. FAILED-TO-REFUTE
- Timing: the injection is armed after `landed_with_a_failed_dispatch` returns, so it cannot fire in the landing
  tick. `assert fired == [2]` runs after the completion tick, and V3-1's stdout shows it firing there, on PR 2. PR 1's
  removals in the same tick went through the wrapped original (`removal(number=number, label=label)`).
- Reach: the patch is on `world.host`, which is the object `World.tick` passes to `ms.Steward`. It fired on MarkingHost
  as well as on FakeHost.
- Placement: `assert_held` checks the completion tick. Its `before` is the snapshot `checked_tick` took before that
  tick, and the next `checked_tick` runs only after the assertion. The S-2b traceback stops at `assert_held` in N.
- Target: failing PR 2 is load-bearing. W-a fails PR 1's removal instead. It passes on the original code and survives
  S-2b, because the lower landing then fails before `after_batch_landed` notes any tip.
- The tick after is load-bearing: V-c keeps the hold intact, so W-b (V2-1's witness shape, ending at `assert_held`)
  passes it. N kills V-c on its final deploy assertion.

### V3-4: row N does not test the train half of `assert_held`. Observation, not counted
Evidence: N survives M-t because no PR is still queued once PRs 1 and 2 have landed (the tick after under V-c says
"queue empty"). The "builds no train" in N's docstring is therefore true without N testing it. Row B carries that
check and kills M-t on both hosts. V2-1 asked N for the held deploy and the deploy in the tick after, and N asserts
both.

## Vacuity of cbce6309d255
- A Grep for `pytest.skip|mark.skip|xfail|importorskip|assert True|deselect` and for commented-out `def test_` in
  `test_merge_steward.py` finds no match.
- cbce6309d255 changes no line under `src/payload/scripts/`. Rows A and N run `landed_with_a_failed_dispatch`, and N
  runs `fail_one_removal`, both of its branches included (V3-1's stdout; run G).

## Disposition of iteration 02
- V2-1: closed. S-2b is killed by N on FakeHost and MarkingHost.
- V1-3, left open in iteration 02 only because of V2-1: closed with it.
- V2-2, V2-3: not counted, and not re-examined, because the source is unchanged.

## Restored
Every mutation and both witness rows were reverted with `git checkout --`. Afterwards `git diff --stat HEAD` was empty
at cbce6309d255, and G was green. No temp file was created. `git status --porcelain` shows this file,
`evidence/REPORT.md` and `evidence/green/rework-3.txt`.

Verdict: VERIFIED
