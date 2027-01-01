# Evidence report — issue #167, the fleet keeper's tick runs the framework update check

Every capture named here is complete, untruncated command output under this directory.

## Spec

Tier S, `change.md`. One combined review pass to READY: `review/spec-review/iteration-01.md` NOT-READY (1 B),
`iteration-02.md` READY (A+B = 0).

## Wave (test first)

| Capture | Result |
|---|---|
| `red/wave-1.txt` | 16 failed, 57 passed (the stage's rows); 79 passed (the texts and layout); e2e 1 failed |
| `green/wave-1.txt` | 73 passed; 148 passed; e2e 1 passed; `CHECK SUMMARY - 5 passed, 0 failed, 0 skipped` |

The red run fails on assertions of the rows the wave adds, the e2e on the missing `update_check` member; the green
run is the same commands after the stage was written.

## Verification

`adversarial-verifier`, three proof cycles (the cap):

| Iteration | Verdict | Closed by |
|---|---|---|
| 01 | REFUTED R1 to R5 (mutants 6, 10, 42, 47 survived; unreachable branches) | `green/rework-1.txt`: 78 passed, e2e 1 passed, checks 5 passed (DL-014) |
| 02 | REFUTED R6 to R8 (mutants l1, t1, w3, w4 survived) | `green/rework-2.txt`: 80 passed, e2e 1 passed, checks 5 passed (DL-015) |
| 03 | VERIFIED | — |

Iteration 03: the four re-applied survivors are killed; of 16 fresh mutants 14 fail the unit rows, n2 fails the e2e,
and a5 (the early `return` in `run`) changes nothing observable, since a spent limit stays spent and no step starts
at 0. `framework_update.py` has 100% line and branch coverage (`verify/iteration-03-coverage.txt`).

## Trunk merge

`green/merge-859c318.txt`: the merge of origin/main 859c318 (#176) on 06ba1bb, clean. 564 passed (the keeper, the
stage, the update check and `file`), 134 passed (layout, corpus budget, the update texts), e2e 1 passed, and
`CHECK SUMMARY - 5 passed, 0 failed, 0 skipped` for the lint, types and security checks.

## Residuals (findings ledger)

- A held tick shows no `update` line; keeping the outcome across it needs a stored outcome.
- A failed listing writes no stamp, so an unlistable source is listed every tick; bounding that is the check's (#90).
- `test_fleet_keeper.py::test_status_snapshot_round_trips` failed once during a verification mutant run and passed
  on 27 reruns; it was not reproduced.
- #183 (unmerged) adds `file` exit 19; the stage records it as any other exit (AC-3).

## CI

The verdict on the pushed head is `ci-verdict.txt`, written once the run is terminal.
