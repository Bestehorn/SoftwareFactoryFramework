# Evidence report — issue 176, the no-commit leak guard

Tier S, PR 223, branch `issue-176-no-commit-leak-guard`, base `1332d53`.

## Red

Captured before the implementation (`evidence/red/`), every failure an `AssertionError` on behaviour:

- `wave-1-git-hooks.txt`: 31 failed, 139 passed.
- `wave-1-setup-hooks.txt`: 10 failed, 96 passed.
- `wave-1-e2e.txt`: 3 failed, 5 passed.

## Green

- `green/wave-1-git-hooks.txt`: 170 passed. `green/wave-1-setup-and-neighbours.txt`: 569 passed.
  `green/wave-1-e2e.txt`: 12 passed. `green/after-rebase-texts.txt`: 287 passed. `green/checks-wave-1.txt`: 5 of 5.
- Proof-gate cycle 1 (answers verify-iteration-01, DL-010): `green/proof-gate-01-git-hooks.txt` 174 passed;
  `green/proof-gate-01-mutants.txt` the 7 new and changed items pass on the shipped hook and each of M03, M07, M09,
  M15, M16 and M20 fails at least one of them; `green/checks-proof-gate-01.txt` 5 of 5.

## Verification

- `review/adversarial-verifier/verify-iteration-01.md`: REFUTED (V1, V2), test gaps with no product defect.
- `review/adversarial-verifier/verify-iteration-02.md`: VERIFIED, all six mutants killed, the new rows not vacuous.

## CI (the whole-suite verdict)

- Run 53046620370 on `2f2ac19`: success, ten jobs.
- Run 53053302387 on `44bddf8`: success, ten jobs: e2e, verify (lint, types, security, tests), forge, forge-gitlab,
  installer-e2e on Ubuntu and on Windows, report. The installer-e2e job runs
  `test/e2e_installer/e2e_no_commit_git_hooks.py`, the change's end-to-end check.

## Residuals

`change.md` Residuals: three cases Rule 8 names as not covered, and four findings-ledger rows.
