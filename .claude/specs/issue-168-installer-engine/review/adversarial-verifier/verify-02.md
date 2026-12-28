# Adversarial verification, issue 168 (installer engine), iteration 02 (delta)

Subject: the fix batch `268a4dc..0cec7e9`, head `0cec7e9beeaa5cb7017cd5a5566eaaef98918c3c`, PR 190. 2026-12-28.
Scope: the CI verdict on the head, mutants of DL-013 and of the sha256sum parser, and a vacuity scan of the changed
tests. Every result below was regenerated in this run.

## Claims

| Id | Claim | Command | Result |
|---|---|---|---|
| C1 | Whole suite green on the pushed SHA | `github_wrapper.py ci runs --sha 0cec7e9…`, `wait-run 52373660063 --timeout-seconds 540`, `get-run`, `get-logs` | FAILED-TO-REFUTE |
| C2 | DL-013's tests kill a mutant of the per-source cache | `run_tests.py <copy>/test_framework_installer_cache.py [-k each_source]` | FAILED-TO-REFUTE (3 of 3 killed) |
| C3 | The sha256sum parser's unquoting is load-bearing on Linux | `run_tests.py <copy>/test_framework_installer_commands.py -k sha256sum_check_reports_ok`, CI logs | FAILED-TO-REFUTE |
| C4 | DL-012's exemption did not hollow out the ubuntu guard | `run_tests.py <copy>/test/cdk/test_boundaries.py -k runs_on_ubuntu` | FAILED-TO-REFUTE (2 of 2 killed) |
| C5 | No vacuous, skipped, xfailed or deselected test in the delta | `git diff -G` scan, Read of the changed tests | FAILED-TO-REFUTE |
| C6 | The delta's new lines are exercised | CI coverage table of run 52373660063 | FAILED-TO-REFUTE |

## 1. Whole-suite verdict (C1)

- `ci runs --sha`: one run, 52373660063, `pull_request`, head_sha `0cec7e9beeaa5cb7017cd5a5566eaaef98918c3c`, the
  worktree's `git rev-parse HEAD`.
- `wait-run`: `{"run_id": 52373660063, "status": "completed", "conclusion": "success"}`, exit 0. `get-run`: run_number
  244, run_attempt 1.
- Per job (from `get-logs`):
  - verify (tests), Linux: `8083 passed in 270.40s`, hook suite `1273 passed`, `CHECK SUMMARY - 2 passed, 0 failed`.
    Run 52364002957 had 25 failed and 8057 passed (8082), and the delta adds exactly one test function, so the count
    matches with nothing deselected.
  - verify (types): `Success: no issues found in 317 source files`.
  - installer-e2e (ubuntu-latest): `8 passed in 4.88s`. installer-e2e (windows-latest): `8 passed in 38.37s`.
  - forge: `52 passed`. forge-gitlab: `49 passed`.
  - report: `CHECK SUMMARY - 7 passed, 0 failed, 0 skipped`, then forge, forge-gitlab and installer-e2e each
    `success`.
- R1, R2 and R3 of verify-01 are green on Linux.

## 2. Mutants

Each mutant was made in its own `git archive 0cec7e9` copy under the main checkout's `tmp/verify02-mutants/`. The
fixtures resolve the engine from the test file's own `src/payload/scripts`, so each copy tested its own engine. The
worktree was never mutated. The unmutated copy `base` was green on every paired selection: cache suite
`5 passed`, `sha256sum_check_reports_ok` `1 passed`, boundaries runner tests `2 passed`.

| Id | File (copy) | Mutation | Tests | Result |
|---|---|---|---|---|
| D1 | `git.py` | `cache_key` returns `"0" * CACHE_KEY_DIGITS` | cache suite | 4 failed. `test_each_source_has_its_own_cache` fails on behaviour: `the second source's cache answered ['accepted', 'accepted']` |
| D2 | `git.py` | bound-source guard in `ensure_release` deleted | `-k each_source` | 1 failed: `DID NOT RAISE InstallerError` |
| D4 | `git.py` | `ensure` binds no source (`source=None`) | `-k each_source` | 1 failed: `DID NOT RAISE InstallerError` |
| P1 | `framework_installer_fixtures.py` | `sha256sum_results` keeps the quoted name (the `shlex` branch deleted) | `-k sha256sum_check_reports_ok` (Windows) | 1 passed. See C3 |
| G1 | `ci.yml` | `forge` runs on `windows-latest` | `-k runs_on_ubuntu` | 1 failed: `{'forge': ['windows-latest']} != {'forge': ['ubuntu-latest']}` |
| G2 | `ci.yml` | `installer-e2e` runs on `windows-latest`, the matrix dropped | `-k runs_on_ubuntu` | 1 failed: `{'installer-e2e': ['windows-latest']} != {'installer-e2e': ['${{ matrix.os }}']}` |

### C3: the parser's unquoting

- P1 survives on Windows. `shutil.which('sha256sum')` is `C:\Program Files\Git\usr\bin\sha256sum.EXE`, which prints
  bare names, so the quoting branch has nothing to do there.
- On Linux, run 52364002957's log (regenerated through `get-logs 52364002957 --failed-only`) shows GNU printing
  `"'.claude/rules/house rules.md': OK"` at index 3 of `test_sha256sum_check_reports_ok`'s output.
  - P1 produces the pair `("'.claude/rules/house rules.md'", "OK")` against the expected
    `(".claude/rules/house rules.md", "OK")`. That is the same index-3 mismatch, so the Linux run kills P1.
  - In run 52373660063 the same test is green on Linux. The CI coverage row for `framework_installer_fixtures.py`
    does not list the `shlex` branch among its missed lines, so the branch ran there.
- The e2e's `sha256sum_failures` reaches the parser only on Linux, and installer-e2e (ubuntu-latest) passed 8 of 8.
  A missing `sha256sum` step is still a failure, through `exit_failures` → `missing`.

## 3. Vacuity scan (C5)

- `git diff -G "skip|xfail|importorskip|no cover|deselect|collect_ignore|# *def test_|# *assert" 268a4dc 0cec7e9 --
  src test` names no file. The only added test function is `test_each_source_has_its_own_cache`, and no test function
  was removed.
- `test_each_source_has_its_own_cache` has 8 assertions plus a `pytest.raises`:
  - Two preconditions guard against vacuity: the two sources tag `NEWER_TAG` on different commits, and the two caches
    are at different directories.
  - The outcomes are compared exactly. `release_outcome` maps a non-`RefusedError`, a message naming the source and a
    message not naming the tag to distinct failure strings.
  - It asserts one fetch with `fetch_failures == []`, each cache's commit, and no git process on the refused call.
- `sha256sum_results` asserts every line has the shape `<name>: <result>` and that a quoted name reads as one word.
  The assertion that uses it still requires `returncode == 0` and compares the full ordered list.
- `test_verify_statuses_distinct` gained one assertion (`reason_lines`). `test_redirecting_variables_ignored` and the
  release and verifying suites only changed the cache path they assert, to `fx.cache_dir_for`, which computes the key
  itself rather than calling the engine.
- `test_boundaries.py` exempts one job by exact name and exact value (`MATRIX_RUNNER_JOBS`). G1 and G2 prove that
  every other job, and that job's matrix form, are still enforced.

## 4. Red for the right reason

The delta adds no red capture: `evidence/` changed only by `green/verify-fixes.txt`. The new test's ability to fail on
its behaviour is shown by D1, D2 and D4, which fail on assertions, not on a load error.

## 5. Coverage of the delta (C6)

The figures come from the CI coverage table in run 52373660063, verify (tests), Linux.

- `git.py`: the only missed lines in the delta are 398-399. They are the `OSError` branch of the new
  `framework-cache/` parent `mkdir`, a defensive error branch that no AC clause states. Verify-01 graded the same class
  this way, and the pre-existing `hooks-off` twin at 405-406 is also missed. The key function and the bound-source
  guard are covered, and the guard is also proven by D2 and D4.
- `commands.py`: the changed `release_cache` call is covered. The missed 393-402 are `recorded_source`, which is
  unchanged in this delta and was proven in verify-01 by mutant F.2.
- `framework_installer_fixtures.py`: line 524, the Windows-only `st_reparse_tag` read, is missed on Linux as
  intended. Line 525, the Linux `return False`, and the parser are covered.

## Tree restoration

- The worktree's HEAD is `0cec7e9beeaa5cb7017cd5a5566eaaef98918c3c`, and `git diff --stat` is empty.
- `git status --porcelain` lists only untracked files: this report, `evidence/REPORT.md` and
  `review/security-reviewer/verify-02.md`. The last two belong to other lanes.
- `tmp/verify02-mutants/` (the copies and two CI log files) was deleted. `.kiro/` was not touched.

VERIFIED
