# Refutation report: issue-77-gitlab-seed-fetch-wait (tier S, wave 1)

Subject: commit `0dcd77d` (PR #82), branch `fix-issue-77-gitlab-seed-fetch-wait`. As dispatched, this report is the
only file written; each run's verdict is quoted here in place of separate captures. Local runs used
`python scripts/run_tests.py` from the worktree, venv active. Mutants edited `test/forge_gitlab/ephemeral.py`.

## Step 1: whole-suite verdict (CI, not run locally)

- `get-run 47451472166`: `head_sha` `0dcd77d35e7b27f7c6a7b7b79dbeecfea1f66898`, the same as the worktree HEAD.
- `wait-run 47451472166 --timeout-seconds 540`: `"status": "completed", "conclusion": "success"`, exit 0.
- `get-jobs`: all 7 jobs `completed success`: forge, forge-gitlab, verify (lint/types/security/tests), report.
- verify (tests): `4226 passed in 77.91s`, `CHECK SUMMARY - 2 passed, 0 failed, 0 skipped`.
- forge-gitlab (the end-to-end check, against gitlab.com): `collected 12 items`, `Created this run's project
  bestehorn-sff-test/sff-test-20261205000324-...`, `12 passed in 29.56s`; the project was deleted at teardown.

## Step 2: kill the mutant (wave 1)

M1 to M6 ran `python scripts/run_tests.py test/test_forge_gitlab_support.py -k seed_fetch` (3 items). After each one:
`git -C <worktree> checkout -- test/forge_gitlab/ephemeral.py`.

| id | claim | mutation | result | verdict |
|---|---|---|---|---|
| M1 | AC-1, AC-2 | `_fetch_origin` reverted to one `_run_git` fetch | 2 failed, 1 passed: AC-1 raised `ForgeCommandError` at the first 404; AC-2 `does not name the deadline of 60 seconds`; AC-3 passes (its behaviour predates the change) | FAILED-TO-REFUTE |
| M2 | AC-3 | 404 condition dropped (`if False and ...`) | 1 failed: AC-3 recorded 31 fetches, `not the one authenticated fetch` | FAILED-TO-REFUTE |
| M3 | AC-2 | gives up one pause early (`>= deadline - SEED_FETCH_PAUSE_SECONDS`) | 1 failed: `gave up 58 seconds ... before its deadline of 60 seconds` | FAILED-TO-REFUTE |
| M5 | AC-1, AC-2 | `time.sleep(...)` removed | 2 failed: AC-1 `paused [], not [2.0, 2.0]`; AC-2 `fetched more than 32 times` | FAILED-TO-REFUTE |
| M6 | AC-2 | `deadline = SEED_FETCH_DEADLINE_SECONDS` (no `monotonic` baseline) | 2 failed: AC-2 `gave up 0 seconds`; AC-1 raised at the first 404 | FAILED-TO-REFUTE |
| M4 | AC-2 "naming ... git's standard error" | `{invocation.stderr.strip()}` removed from the deadline error | **3 passed** | **REFUTED** |
| M7 | UB-1 (changed line in `_run_git`) | `raise _git_failure(...)` replaced by `pass` | `test/test_forge_gitlab_support.py test/test_forge_gitlab_layout.py`: **43 passed** | **REFUTED** |

Restored green (after M6): `python scripts/run_tests.py test/test_forge_gitlab_support.py` gave `32 passed in 36.78s`.
The tree has been byte-identical to HEAD since M7 was restored (`git diff --quiet HEAD`).

Why M4 survives: the AC-2 test checks only `HTTP_NOT_FOUND in message`. The deadline message's own template already
contains `{REPOSITORY_NOT_CREATED_ANSWER}` (`HTTP 404`), so the check passes even without git's standard error. No
assertion pins a substring that only stderr carries, such as `expected flush after ref listing`.

Why M7 survives: no test in the default collection scripts a non-zero exit for `init`, `remote`, `checkout`,
`rev-parse` or `ls-tree`. `_ProvisionScript.git` answers `fetch` and `checkout` with `SUCCESS`, and no
`test/forge_gitlab/forge_*.py` file mentions `ForgeCommandError` or `_run_git` (Grep: no matches). The diff rewrites
this line (the inline raise became `_git_failure`), and UB-1 claims that path still behaves as before, but no test
reaches it.

## Step 3: vacuity scan

| claim | evidence | verdict |
|---|---|---|
| no disabled tests | `git diff origin/main...HEAD -U0` added lines checked for skip, xfail, deselect, `pytest.mark`, commented-out `def test_`, `assert True`: grep exit 1, no match | FAILED-TO-REFUTE |
| the fake clock reaches the deadline | AC-2 asserts `waited >= SEED_FETCH_DEADLINE_SECONDS`; M3 (58 s) killed; M2's 31 fetches = 60 / 2 + 1 | FAILED-TO-REFUTE |
| the deadline is absolute | `CLOCK_START = 5000.0`; M6 killed | FAILED-TO-REFUTE |
| AC-3's stderr is not a 404 | under the real code AC-3 passes with exactly one fetch and `pauses == []`; a stderr holding `HTTP 404` would be retried and fail that assertion | FAILED-TO-REFUTE |
| no unbounded loop in tests | `_SeedScript.fetch_limit = 60 // 2 + 2 = 32` turns a non-terminating wait into an AssertionError (M5: stopped at 32, run time 7.04 s) | FAILED-TO-REFUTE |
| no real sleep in the default collection | all three tests monkeypatch `time.sleep` and `time.monotonic`; `_ProvisionScript` answers every fetch `SUCCESS`, so `provision` tests never pause; `test/forge_gitlab/pytest.ini` uses `python_files = forge_*.py`, which the default collection does not use; the 3 seed tests ran in 5.61 to 7.56 s, xdist start-up included | FAILED-TO-REFUTE |
| bounded in production | the loop ends at `time.monotonic() >= deadline` (60 s, 2 s pauses, at most 31 fetches); a non-404 failure raises at once (M2 killed) | FAILED-TO-REFUTE |

## Step 4: red for the right reason

`evidence/red/wave-1.txt`: the three new tests fail in `_require` with
`AssertionError: ... defines no SEED_FETCH_PAUSE_SECONDS, SEED_FETCH_DEADLINE_SECONDS`. That is an assertion: the
module loaded and there was no ImportError or collection error. M1 shows separately that the old single-fetch code
fails AC-1 and AC-2 on behaviour. The capture also holds two failures of unchanged tests
(`subprocess.TimeoutExpired`: a local `git commit` exceeded 60 s). They are not tests of this change, and they pass in
the restored run (32 passed) and in CI. Verdict: FAILED-TO-REFUTE.

## Step 5: coverage of the change

Every branch of `_fetch_origin` runs and is asserted: return on exit 0 (AC-1), raise on a non-404 failure (M2), raise
at the deadline (M3, M6), debug log and pause (M5), and the call from `fetch_seed` (M1). `_git_failure` runs through
AC-3. Gaps:
- The `_run_git` failure line runs in no test (M7): REFUTED UB-1.
- The stderr part of the deadline message runs but is not asserted (M4): REFUTED AC-2.

## Restoration

`git -C <worktree> checkout -- test/forge_gitlab/ephemeral.py` ran after every mutant. Final state:
`git diff --quiet HEAD` reports the tree at HEAD, `git stash list` is empty, and `git status --porcelain` lists only
this report. The temporary CI log in the main checkout's `tmp/` was deleted.

REFUTED AC-2 UB-1
