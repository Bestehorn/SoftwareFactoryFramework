# Evidence report — issue #100

Stop a failing PR and append-only files from stalling the merge steward. Tier M.

## Delivery state

- Part 1 (AC-1 to AC-4) is PR #157, branch `issue-100-steward-solo-retry-exempt-files`. It is verified and its CI is
  green. It is **not merged** before Q-001 is answered (DL-009, design D13).
- Part 2 (AC-5) is the branch `issue-100-steward-forge-test`, which already contains part 1. It is pushed, with no
  PR. Its forge test has not run yet: it needs the test token's Actions write and Workflows write, and GitHub-hosted
  Actions for the test organization's private repositories (Q-001).

## Captures

| Wave | Red | Green |
|---|---|---|
| 1, the exempt set | `red/wave-1.txt`: 37 failed (all AssertionError), 248 passed | `green/wave-1.txt`: 1580 passed (steward, settings, 16 neighbours) |
| 2, the solo retry | `red/wave-2.txt`: 25 failed (all AssertionError), 177 passed | `green/wave-2.txt`: 1612 passed (same suites) |
| 3, the forge test (part 2) | `red/wave-3.txt`: 1 failed (the token table), 22 passed | `green/wave-3.txt`: 32 passed (layout suites, corpus budget) |
| Verify rework 1 | the new rows pass on the code and fail on their mutants (`verify/verify-02.md`) | `green/rework-1.txt`: 851 passed; `green/rework-1-part-2.txt`: 32 passed (part 2) |

`green/checks.txt`: `run_checks.py --group lint --group types --group security`, 5 of 5 passed.

## CI (`ci-verdict.txt`)

- PR #157 at d602260: run 51658060887, success, 7 of 7 jobs. `verify (tests)` 7178 + 1055 passed; `forge` 49
  passed; `forge-gitlab` 49 passed.
- PR #157 at fccc90b (after verify rework 1): run 51671592764, success, 7 of 7 jobs. `verify (tests)` 7180 + 1055
  passed; `forge` 49 passed; `forge-gitlab` 49 passed.
- Neither run contains part 2, so the steward's forge test (AC-5.1) has no CI verdict yet.

## Verification

- Verify iteration 01: test-architect, security and devops READY; standards NOT-READY (STD-V-B1, positional
  arguments). The adversarial verifier was REFUTED (`verify/verify-01.md`): 29 of 31 mutants killed, with two test
  gaps (V1-1, V1-2), one row that hung under a mutant (V1-3), and a refusal row that missed its mutant (V1-4).
- Rework 1 (0be27b4) fixed all of them in one batch. Verify iteration 02: standards READY, 0 findings. The adversarial
  verifier VERIFIED (`verify/verify-02.md`): every iteration-01 finding is closed, and each re-applied mutant fails a row
  on an assertion within bounded time.

## Ledger rows added

- `merge_steward reporting` (DL-008).
- `forge S4 scope`, promoted to #100.
- `merge_steward queue list` (DL-012).
- `merge_steward status` (OPS-V1-C2).

## Open

- AC-5 (part 2) waits for Q-001. If both permissions are added, part 2's branch goes onto PR #157 and the one PR
  merges once its `forge` job runs `test_a_batch_lands_past_a_failing_pr` green. If the token is left as it is,
  part 1 merges alone and AC-5 stays open on the issue.
