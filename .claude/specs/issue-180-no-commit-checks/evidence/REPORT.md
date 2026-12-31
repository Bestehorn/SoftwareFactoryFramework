# Evidence report — issue #180 (PR #216)

## The change

`run_checks.py` and `run_tests.py` now read the install mode that #177 records (`install_mode.read_mode`).

In the no-commit mode:
- The target's own configuration judges the target's source, and the framework's profile, passed by flag, judges the framework's hidden files.
- `install_mode.hidden_paths` reads the hidden paths from the clone's exclude file. It keeps an entry only where the entry resolves strictly below the root (DL-017).
- Every report stays out of `git status`.
- A missing tool names where it is installed from.

The committed install's command lines do not change (UB-1).

## Test-first, per wave

| Wave | Red (right reason) | Green |
|---|---|---|
| 0 — stubs, guards | none (stubs only) | wave-0-green.txt: 364 passed |
| 1 — hidden paths, profile constants, Rule 8 | wave-1-red.txt: 7 failed | wave-1-green.txt: 1224 passed |
| 2 — mode read, `--ignore`, the pytest message | wave-2-red.txt: 39 failed | wave-2-green.txt: 495 passed |
| 3 — target configuration, no-commit halves, reports, E2E | wave-3-red.txt: 40 failed | wave-3-green.txt: 707 passed |

The verifier's iteration 01 audit found that every red capture fails on assertions only.

## Whole suite and the end-to-end check

- **Head 4b2e174:** run 52881558889, attempt 2, succeeded. Attempt 1 was red only in `forge`: a GitHub HTTP 500 to a fixture's issue creation (#215).
- **Head a5355e8:** this is 5a87ccb with origin/main a6c3869 merged in. Run 52889716921 succeeded. The E2E module `src/payload/test/test_run_checks_no_commit_e2e.py` runs in the `tests` leg of `verify`, which `report` judges (task F.1).
- **The extra merge commit:** GitHub marked the PR `dirty` after #213 merged, because both sides had appended findings-ledger rows and GitHub does not apply the `merge=union` attribute. A local merge resolved the ledger cleanly.

## Verification

- **Iteration 01:**
  - adversarial: REFUTED. Fourteen mutants survived (M1-06, M1-07, M1-14, M2-03, M3-03, M3-23, M3-24, M3-28, M3-43 to M3-48).
  - standards: NOT-READY on B1, a containment rule the spec did not state.
  - security: READY.
  - test-architect: READY.
- **The fix batch, 5a87ccb (DL-017):**
  - 18 rows were added to `test_install_mode.py` and `test_run_checks.py`.
  - Each survivor was re-applied and fails a new row.
  - Design D2 and the Hidden paths residual were restated.
  - `verify-fix-green.txt`: 176 passed.
- **Iteration 02:**
  - standards: READY. Its D1 rewrap is applied in a9eeb8f.
  - adversarial: VERIFIED. All 14 survivors are killed, and each restore is byte-identical. None of the coverage lines iteration 01 named is missed in run 52889716921, which is green on a5355e8 (10 of 10 jobs, `forge` 57 passed).

## Residuals

These are findings-ledger rows of 2026-12-31, from the "no-commit checks" subject:
- hidden-path edge cases;
- the committed skipped sentence of `--summary-from`;
- the batch cut of `--list`;
- the E2E child's `-n auto`.

A secret scan with no baseline is left to #179.
