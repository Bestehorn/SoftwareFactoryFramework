# Evidence report — issue #102

Let the merge steward keep several batches in flight, each stacked on the one below it. Tier M.

## Delivery state

- One PR, branch `issue-102-stacked-steward-batches`. The setting is `delivery.steward.batches_in_flight`, default 2;
  at 1 the steward plans one batch at a time as before (UB-12).
- The design is approved after design iteration 03 (DL-012), the tasks after tasks iteration 01 (DL-013).

## Captures

| Wave | Red | Green |
|---|---|---|
| 1, the setting | `red/wave-1.txt`: 17 failed (all AssertionError), 309 passed | `green/wave-1.txt`: 1720 passed (steward, settings, 19 neighbours) |
| 2, the stacked walk | `red/wave-2.txt`: 19 failed (all AssertionError), 213 passed | `green/wave-2.txt`: 1742 passed (same suites) |
| 3, wait-landed, status and the forge test | `red/wave-3.txt`: 4 failed (all AssertionError), 258 passed | `green/wave-3.txt`: 1748 passed (same suites) |
| VERIFY rework 1 | — | `green/rework-1.txt`: 238 passed (the steward module) |
| VERIFY rework 2 | the two new rows fail on mutants M2-c, S-1 and S-2 (`verify/verify-02.md`) | `green/rework-2.txt`: 242 passed (the steward module) |
| VERIFY rework 3 | the new row fails on mutant S-2b (`verify/verify-03.md`) | `green/rework-3.txt`: 244 passed (the steward module) |

Each red capture passed `red_for_right_reason.py` ("failure is a genuine assertion/property falsification").
`green/checks.txt`: `run_checks.py --group lint --group types --group security`, 5 of 5 passed.

## CI (`ci-verdict.txt`)

- At ccecfbf (PR #164): run 52014262169, success, 7 of 7 jobs. `forge` 52 passed, among them
  `test/forge/forge_merge_steward.py::test_two_stacked_batches_land` and `::test_a_batch_lands_past_a_failing_pr`
  (AC-5.3, AC-5.4, UB-12) and `forge_ci_security.py::test_no_workflow_has_run`; `forge-gitlab` 49 passed;
  `verify (tests)` 7592 + 1273 passed.
- The run on the head that records this verdict is the merge verdict.

## Verification

- VERIFY iteration 01: the standards, security, devops and test-architect lanes are READY with no A or B finding
  (`review/*/verify-01.md`). The C findings STD-V-1 and TA-V-2 are fixed in d600429; OPS-V-1, the `status --json`
  literal keys and the forge-deploy residual are findings-ledger rows (DL-014).
- Adversarial verify iteration 01: REFUTED (`verify/verify-01.md`). Twelve mutants, at least one per wave, were
  killed; three survived the whole steward file (V1-1 M2-c, V1-2 S-1, V1-3 S-2), all because the AC-2.5 and AC-2.6
  rows put the failure on the tick's first landing. V1-4: TA-V-1's oracle term admitted what the oracle admitted
  before (mutant O-1), so it is reverted in 32f87bc (DL-015).
- Rework 2 (ff88428): `test_a_failed_deploy_dispatch_deploys_the_newest_landing_next_tick` and
  `test_an_incomplete_upper_landing_holds_the_solo_train_and_every_deploy`, with `FakeHost.trigger_deploy` able to
  fail once. Verify iteration 02: REFUTED on V2-1 only (`verify/verify-02.md`): M2-c and its two variants, S-1 and S-2
  are killed, V1-4's revert is confirmed, but S-2b (the reset before `land`'s `return False`) survives.
- Rework 3 (cbce630): `test_a_completed_landing_under_an_incomplete_one_deploys_nothing`. On the code it passes;
  under S-2b it fails on both hosts in `assert_held` ("a tick that left a landing's records incomplete dispatched a
  deploy"). Verify iteration 03: VERIFIED (`verify/verify-03.md`): S-2b, S-2 and M2-c are killed by the three rows on
  both hosts; V3-4 (the new row's docstring claimed the no-train half of P3, which only the incomplete-upper-landing
  row exercises) is restated in the docstring.
- `git diff origin/main --stat` lists design § Files' nine paths, this spec directory and `docs/findings-ledger.md`
  (the three rows of DL-014, committed in the change they came from).

## Ledger rows added

- `merge_steward finish` (OPS-V-1); `merge_steward status` (standards residual); `forge merge steward` (devops
  residual).
