# Evidence report — issue #100

Stop a failing PR and append-only files from stalling the merge steward. Tier M.

## Delivery state

- Parts 1 and 2 (AC-1 to AC-5) are one PR, #157, branch `issue-100-steward-solo-retry-exempt-files`. Part 2's branch
  `issue-100-steward-forge-test` was merged into it after the operator answered Q-001 on 2026-12-26 ("I have added
  these access rights to the token already"), so design D13's condition for one PR is met.
- The answer is proven by CI run 51936960259: its `forge` job ran `test_a_batch_lands_past_a_failing_pr` green, which
  needs the token's Actions write and Workflows write and GitHub-hosted Actions in the test organization's private
  repositories.

## Captures

| Wave | Red | Green |
|---|---|---|
| 1, the exempt set | `red/wave-1.txt`: 37 failed (all AssertionError), 248 passed | `green/wave-1.txt`: 1580 passed (steward, settings, 16 neighbours) |
| 2, the solo retry | `red/wave-2.txt`: 25 failed (all AssertionError), 177 passed | `green/wave-2.txt`: 1612 passed (same suites) |
| 3, the forge test (part 2) | `red/wave-3.txt`: 1 failed (the token table), 22 passed | `green/wave-3.txt`: 32 passed (layout suites, corpus budget) |
| Verify rework 1 | the new rows pass on the code and fail on their mutants (`verify/verify-02.md`) | `green/rework-1.txt`: 851 passed; `green/rework-1-part-2.txt`: 32 passed (part 2) |
| Part 2 merged in | — | `green/merge-part-2.txt`: 616 passed |
| Verify rework 2 (V3-1) | `red/rework-2.txt`: 1 failed (AssertionError on the line-based helper) | `green/rework-2.txt`: 33 passed |

`green/checks.txt`: `run_checks.py --group lint --group types --group security`, 5 of 5 passed.

## CI (`ci-verdict.txt`)

- At d602260: run 51658060887, success, 7 of 7 jobs. At fccc90b (rework 1): run 51671592764, success, 7 of 7 jobs.
- At 74b5328 (part 2 merged in): run 51936960259, success, 7 of 7 jobs; `forge` 50 passed, among them
  `test/forge/forge_merge_steward.py::test_a_batch_lands_past_a_failing_pr` (AC-5.1).
- At f38a1e1 (rework 2): run 51939646843 failed on both attempts in `forge-gitlab` only, on gitlab.com HTTP 502
  answers in `forge_claim_race.py`, which this change does not touch (issue #161). `forge` 50 passed and
  `verify (tests)` 7201 + 1055 passed.
- The run on the head that merges the trunk at 5ec976d is the merge verdict.

## Verification

- Verify iteration 01: standards NOT-READY (STD-V-B1); the adversarial verifier REFUTED (V1-1 to V1-4,
  `verify/verify-01.md`). Rework 1 (0be27b4) fixed all of them; verify iteration 02: standards READY, the adversarial
  verifier VERIFIED (`verify/verify-02.md`).
- Verify iteration 03 (part 2): the adversarial verifier REFUTED AC-5.3 with V3-1 (`verify/verify-03.md`): a sentence
  outside the token table counted as a grant. V3-2 to V3-5 are notes that refute nothing. Rework 2 (f38a1e1) counts
  only a table row whose first cell is the permission.
- Verify iteration 04 (V3-1 only): the adversarial verifier VERIFIED (`verify/verify-04.md`). Each edit that takes
  Actions write or Workflows write out of the token table fails the credential row and names the missing grant. Three
  mutants survive (V4-1) because no confounding row is in the note; each fails beside such an edit.

## Ledger rows added

- `merge_steward reporting` (DL-008); `forge S4 scope`, promoted to #100; `merge_steward queue list` (DL-012);
  `merge_steward status` (OPS-V1-C2); `github wrapper search limit` (trunk run 51937037639, attempt 1).
