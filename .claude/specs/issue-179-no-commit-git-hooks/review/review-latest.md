# Tasks review — iteration 01 (46e3b2a), aggregated (issue 179)

The design was approved at iteration 04 (DL-019). Lanes: test-architect NOT-TEST-READY (0 A, 1 B; 45 COVERED, 1 GAP),
spec-review READY (0 A, 0 B). Combined A+B: 1. Lane files: `review/<lane>/tasks-01.md`.

## Root cause and its fix

- **R1 — UB-1's committed-record run** (test-architect B1). No row of `test/test_git_hooks.py` writes an install-mode
  record, yet every committed install Rule 6 sets up holds a `committed` record. Fix (the lane's edit, verbatim, in
  T-8): the existing hook rows run with no record and, parametrised, under a `committed` record, oracles unchanged.

## C and D applied in the same pass

- test-architect C1 (one-OS oracles under `ON_WINDOWS`, no skip mark), C2 (T-9 keeps the hook-files row's `step` and
  `absent`), C3 (T-4's `-c` spelling is `git -c core.hooksPath=x commit -m x`, exit 2 asserted first), C4 (= spec-review
  C4: wave 1's runs include `test/e2e_installer/e2e_git_hooks.py`).
- spec-review C1 (the stub logs an empty top where `--show-toplevel` fails), C2 (the received-push ledger row says
  "the git directory (GIT_DIR)"), C3 (the merge condition is the `report` job green), C5 (T-13 updates the "Where
  checks run" table of `templates/README.md`), D1 (AC-2.6's cases are `MALFORMED_RECORDS`, loaded by path).

## Next

Tasks iteration 02 by the test-architect lane on the T-8 fix, in parallel with wave 1 (T-8 is wave 2) — DL-020.
