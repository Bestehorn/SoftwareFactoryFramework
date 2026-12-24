# Evidence report — issue #90: daily framework update check per machine

Tier M. PR 153, branch `issue-90-daily-update-check`. The spec, reviews and decision log (DL-001 to DL-015) are beside
this file.

## What was built

- `src/payload/scripts/framework_settings.py`: the `update` namespace (`update.mode` auto/ask/off, default `ask`;
  `update.check_interval_hours` 24; `update.minimum_release_age_days` 2; `update.source_url` empty), all
  project-scoped; `write_atomically` made public.
- `src/payload/scripts/framework_update_check.py` (new):
  - The check: at most about once a day per clone, offset by a stable per-host hash under an hour, it lists `v*` tags
    with one credential-free `git ls-remote`.
  - It decides `current`, `available` or `held` `cooldown` against the working tree's installed tag, and writes
    `framework-update.json` and then its stamp atomically, under `framework-update.lock`, in the git common
    directory.
  - It exits 0, 10, 11, 12, 13, 14, 1 or 2.
  - The `record-source --framework <path>` form stores `update.source_url` with any user information removed and
    prints no URL.
- `src/hooks/hooklib.py`, `src/hooks/gate_reinject.py`: the session start shows one `FRAMEWORK UPDATE` line for an
  available release, an approval wait or an update in progress. The line comes from file reads only, and the tag
  must have a calendar date.
- The callers: the Remote Sync of both orchestrators, step 2 of both `continue-work` texts and Step 3 of both
  `close-session` texts run the check once, after their network step, and never re-issue it.
- The setup prompts ask the mode once, install the script, record the mode and the URL, and verify both keys. Step 7
  of `prompts/update.txt` records the URL again.
- `docs/framework-update-check.md` and the module docstring state the call contract; the map names both.

## Test-first captures (`evidence/red`, `evidence/green`)

| Capture | Command | Red | Green |
|---|---|---|---|
| Wave 1 (T1 to T3) | `run_tests.py` the eleven settings modules + the check | 132 failed, 533 passed | 665 passed |
| Wave 2 (T4 to T6) | `run_tests.py src/hooks/tests` + the check + the e2e module | 37 failed, 1357 passed | 1394 passed |
| Wave 3 (T7 to T10) | `run_tests.py test` | 18 failed, 1508 passed | 1526 passed |
| Proof-gate rework 1 | `run_tests.py` the line, check and e2e modules | 4 failed, 181 passed | 185 passed |

- Every red failure is an `AssertionError` in the rows its task declares. The one exception is wave 1, where 3 rows
  fail on `SettingsError: update.mode: unknown key`, the accessor refusing the absent key, which tasks.md names as
  the expected red.
- No collection or import error occurred.
- The rows that pin today's behaviour passed red.

## CI on the PR (whole-suite verdict)

| Run | Head | Result |
|---|---|---|
| 51493689915 | fe66359 (three waves) | success, 7/7 jobs; `6795 passed`, `1055 passed`, forge 34, forge-gitlab 34 |
| 51499451661 | c7d7808 (rework 1) | success, 7/7 jobs; `6818 passed`, `1055 passed`, forge 34, forge-gitlab 34; `gate_reinject.py` 100% |

No run had a skip or an xfail. The end-to-end module `src/payload/test/test_framework_update_check_e2e.py` (AC-8.1)
ran in the `verify (tests)` job at 99% statement coverage. It drives the real check against local bare repositories
through eight scenarios, including the session start of both hosts.

## Verification

- Round 1 (`verify/verifier-report.md`):
  - CI was green and each wave's mutant was killed.
  - The verifier REFUTED three points:
    - F-1: the hook printed a line for `v2026.13.45`;
    - F-2: the `record-source` timeout, OSError, non-UTF-8 and empty-output branches were untested;
    - F-3: the invalid `until` branch was untested.
  - Lanes: security READY (SE-V1 C, outside this change, is a ledger row; SE-V2 D is moot after F-1), standards READY
    (STV-1 C, positional `pytest.raises`, fixed), test-architect READY, best-practice READY.
- Rework 1 (DL-015):
  - The hook requires a calendar date in the record tag.
  - Rows were added for each refuted branch: 4 undated-tag rows (red first), a leap-day row, 12 `get-url` failure
    rows and 6 invalid-`until` rows.
- Round 2 (`verify/verifier-report-2.md`): VERIFIED.
  - CI run 51499451661 was green.
  - The verifier re-applied the round-1 probes P1 to P5 and two F-1 mutants, and each one failed its paired rows.
  - The F-2 and F-3 lines left the coverage missed list, and no line joined it.
  - No assertion was weakened.

## Residuals

- They are listed in design § Residuals and were posted on #90.
- Ledger rows, written by `memory_compile.py ledger add`: the `protocol.allow` pin of the listing, and the
  `get-url origin` of `setup-kiro.txt` Step F.

No toolchain path is touched: the toolchain pathspec diff against `origin/main` prints nothing.
