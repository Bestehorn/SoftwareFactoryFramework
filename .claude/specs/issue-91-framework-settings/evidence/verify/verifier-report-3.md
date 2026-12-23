# Verifier report 3 — issue 91, R12 re-check, head 3a502ce39a841aab52dfed0e1c7d8c8886ec1a44

VERIFIED

Scope: R12 only, the pause between refused replaces in `framework_settings._replace`.

Method:
- The verify tree was detached at 3a502ce. Each mutant was applied with one edit and its `__pycache__` entry dropped.
- Each run was `python scripts/run_tests.py src/payload/test/test_framework_settings.py`, on Python 3.14.2 from the
  venv.
- Each mutant was restored with `git checkout HEAD -- src/payload/scripts/framework_settings.py`, and
  `git status --porcelain` printed nothing after every restore.

| Run | Change in `framework_settings.py` | Result | How the tests fail |
|---|---|---|---|
| baseline | none | `110 passed` | — |
| M1 (the R12 mutant) | `time.sleep(REPLACE_PAUSE_SECONDS * attempt)` replaced by `pass` | `2 failed, 108 passed` | AssertionError `[]`, expected 2 and 4 pauses |
| M2 | `time.sleep(REPLACE_PAUSE_SECONDS)`, a constant pause | `2 failed, 108 passed` | AssertionError `[0.05, 0.05]`, expected `[0.05, 0.1]`; `[0.05, 0.05, 0.05, 0.05]`, expected up to `0.2` |
| M3 (extra) | `REPLACE_PAUSE_SECONDS = 0.0` | `2 failed, 108 passed` | AssertionError `[0.0, 0.0]` and `[0.0, 0.0, 0.0, 0.0]` |
| after the restore | none | `110 passed` | — |

In each mutant run, the two failing tests were `test_set_retries_a_transient_replace_refusal` and
`test_set_reports_a_lasting_replace_refusal`. Both fail on the new assertions:
- `record.pauses == pytest.approx(growing_pauses(count=TRANSIENT_REFUSALS))`;
- the same assertion with `count=REPLACE_ATTEMPTS - 1`.

These failures are assertion failures, not load errors.

Vacuity, over the diff `709e69b..3a502ce` in `test_framework_settings.py`:
- No skip, xfail or mark was added, and no test was removed.
- `assert len(calls)` became `assert len(record.calls)`, the same check.
- Two pause assertions were added.
- The patched `time.sleep` is `record.pauses.append`, so it records every pause it is asked for.

R12 is closed: removing the pause, making it constant or setting it to zero each turns the two replace tests red.

Restoration: the verify tree is at 3a502ce39a841aab52dfed0e1c7d8c8886ec1a44 and `git status --porcelain` is empty.

VERIFIED
