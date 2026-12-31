# Evidence report — issue #169, `adopt`: record an existing install into a lock

Every capture named here is complete, untruncated test output under this directory.

## Waves (test first)

| Wave | Red capture | Red result | Green capture | Green result |
|---|---|---|---|---|
| 1 | `wave-1-red.txt` | 19 failed, 523 passed; e2e 24 passed | `wave-1-green.txt` | 542 passed; e2e 24 passed |
| 2 | `wave-2-red.txt` | 12 failed, 103 passed; e2e 24 passed | `wave-2-green.txt` | 115 passed; e2e 24 passed |
| 3 | `wave-3-red.txt` | 9 failed, 198 passed; e2e 5 failed, 24 passed | `wave-3-green.txt` | 207 passed; e2e 29 passed |
| 4 | `wave-4-red.txt` | 17 failed, 1902 passed; e2e 29 passed | `wave-4-green.txt` | 1919 passed; e2e 29 passed |

Each red run fails on assertions of the rows its wave adds; each green run is the same commands after the wave's
implementation.

## Trunk merges

- `merge-32b910c.txt`: the merge of #209's trunk. Its first e2e run failed one row,
  `test_apply_after_adopt_writes_a_lock_without_bases`, on #209's setup step. DL-026 records how the merge was
  resolved. After that fix, 941 passed and 33 passed.
- `merge-e9e7367.txt`: the merge of #107's trunk, 356 passed.
- `green/merge-f4adca0.txt`: the merge of #174's trunk before the push: 524 passed, every `e2e_installer` row passed (40), and `run_checks.py` lint, types and security 5 passed, 0 failed.

## Verification

- `adversarial-verifier`, three proof cycles:

  | Iteration | Verdict | Closed by |
  |---|---|---|
  | 01 | REFUTED R1 R2 R3 (46 of 49 mutants killed) | the rows of `verify/rework-1-*.txt` |
  | 02 | REFUTED R3d R3e | the rows of `green/rework-2.txt`, 25 passed |
  | 03 | VERIFIED | — |

- Iteration 03 audit:
  - 3 re-applied survivors, all killed;
  - 12 further variants, 10 killed;
  - the audit of the rework commit: no assertion removed, no skip or xfail.
- Its observation O2 (a setup step that only sets execute bits) is closed: the setup-step row also compares the modes
  under `.githooks/` (DL-027, `green/mode-check.txt`).
- Review lanes on the implemented diff (`review/*/verify-iteration-01.md`):
  - best-practice, devops, security and test-architect: READY;
  - standards: NOT-READY on B1 (three positional call sites). B1 was closed with named arguments (DL-025).

## Not in this change

- The CI verdict on the head SHA is recorded in `ci-verdict.txt` once the run is terminal. That file names the
  `installer-e2e` job on both runners, with every row of `e2e_adopt.py` passed.
- The residuals of `requirements.md` are posted as a note on #169.

## CI runs

- `53031058558` on d6d3725, the first push: failure. All 32 failures were in `verify (tests)`, and `report` failed because of them. They had one root cause: `FrameworkFixture.set_modes` set the executable mode in the index only. On the Linux runner the work tree then disagreed with the index, so the adoption fixture's `git checkout --detach` of an older tag refused to overwrite `src/hooks/hooks.py`. `set_modes` now sets the work tree's execute bits as well (`green/ci-fix-1.txt`, 167 passed on Windows).
- `53035129536` on c5b662a, the fix: success on every job, `installer-e2e` on both runners among them.
- Merge of origin/main 59ac780 (#179, PR #221) into the branch: clean. `green/merge-59ac780.txt` holds the re-run on
  the merged head: 599 passed, `test/e2e_installer` 46 passed, and `CHECK SUMMARY - 5 passed, 0 failed, 0 skipped`.
- `53040689891` on 06267df, the merged head: success on every job; the verdict is `ci-verdict.txt`.
