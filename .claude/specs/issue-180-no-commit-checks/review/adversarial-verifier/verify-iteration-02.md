# Verify iteration 02 — issue #180, delta, head a5355e8

The dispatch named head 5a87ccb; the coordinator then moved the head to `a5355e84c0ec241818d788e5c326a657d37a8c66`
(a9eeb8f, then a merge of origin/main a6c3869). `git diff --name-only 5a87ccb a5355e8 -- src/payload pyproject.toml
conftest.py ruff.toml scripts/run_tests.py` and `git diff --stat 4b2e174 5a87ccb -- src/payload/scripts` are both
empty: the mutated sources and the three paired test files are the same bytes at a5355e8, and iteration 01's line
numbers name the same lines. Every local run: `python scripts/run_tests.py --workers 1 <paired files>`. Captures were
kept in the main checkout's `tmp/`, quoted here and deleted.

## 1. Whole-suite verdict (F.1)

| Claim | Command | Result |
|---|---|---|
| F.1 on 5a87ccb | `list-runs --limit 5`; `ci runs --sha 5a87ccb…`; `get-pr-checks 216` | No run: `"runs": []`; PR 216 `mergeable: false`, `mergeable_state: "dirty"`, `check_runs: []`. GitHub docs, events-that-trigger-workflows: "Workflows will not run on `pull_request` activity if the pull request has a merge conflict." Superseded by a5355e8 |
| F.1 on a5355e8 | `ci runs --sha a5355e8…`; `get-run 52889716921`; `wait-run 52889716921 --timeout-seconds 540`; `get-jobs`; `get-logs` | head_sha a5355e8, event `pull_request`, run_attempt 1; wait-run exit 0, `"conclusion": "success"`; all 10 jobs `success`, `forge` `57 passed` (no rerun requested). Checkout `HEAD is now at 2effd61 Merge a5355e8… into a6c3869…`; a6c3869 is an ancestor of a5355e8 and `merge-tree a5355e8 a6c3869` gives a5355e8's own tree `4010cc7`, so CI judged a5355e8's tree. `verify (tests)`: `10622 passed in 202.56s`, hook suite `1273 passed`; `report`: `CHECK SUMMARY - 7 passed, 0 failed, 0 skipped`, `forge job: success`. FAILED-TO-REFUTE |

## 2. The 14 survivors, re-applied

Iteration 01's report records each mutant's behaviour, not its replacement text, and its driver was deleted; each
row restates that behaviour as one exact substitution, applied only where the site matched exactly once (no site was
refused). Each ran against its wave's paired file(s): wave 1 `test_install_mode.py` (70 tests), waves 2-3
`test_run_checks.py` (106), M3-28 also `test_run_checks_no_commit_e2e.py` (1).

| Id | Substitution | Run | Failing paired row(s), failure | Result |
|---|---|---|---|---|
| M1-06 | `_is_under`: `return base in …parents` → `return True` | 4 failed, 66 passed | `…strictly_below_the_root[the-parent-of-the-root, out-through-a-directory, the-root-itself]` (`hidden_paths gave ('..', 'inside')`); `…cannot_be_resolved` (`DID NOT RAISE`) | killed |
| M1-07 | `if Path(relative).anchor:` → `if False:` | 2 failed, 68 passed | `…drive_or_root_of_its_own[with-its-drive-and-root, with-its-root-only]` (AssertionError, absolute path kept) | killed |
| M1-14 | `_resolved`: `raise InstallModeError(…)` → `return path` | 1 failed, 69 passed | `…cannot_be_resolved` (`DID NOT RAISE InstallModeError`) | killed |
| M2-03 | `except Exception`: `raise mode_import_refusal(…)` → `return None` | 1 failed, 105 passed | `…refuses_before_any_check[install-mode-import-raises-a-runtime-error]` (`exited 0, not 2, after starting 8 command(s)`) | killed |
| M3-03 | `trimmed_lines`: `line.split(sep=COMMENT_START, maxsplit=1)[0].strip()` → `line.strip()` | 2 failed, 104 passed | `…target_configuration[pyproject-tool-ruff-header-…, setup-cfg-mypy-header-…]` (note instead of D5's command) | killed |
| M3-23 | failed copy: `return UNSTARTABLE_EXIT` → `return 0` | 1 failed, 105 passed | `…failed_baseline_copy…` (`did not fail once`) | killed |
| M3-24 | failed copy's `except OSError` body → `pass` | 1 failed, 105 passed | `…failed_baseline_copy…` (`a failed copy printed []`) | killed |
| M3-28 | `RELAYED_REPORTS` without `CHECK_BANDIT_FRAMEWORK` | 1 failed, 106 passed | `test_bandit_framework_report_is_relayed` (`bandit-framework showed []`) | killed |
| M3-43 | `python_files`: `is_file() and …endswith(PYTHON_SUFFIX)` → `is_file()` | 1 failed, 105 passed | `…no_python_file_is_no_framework_file` (framework halves differ) | killed |
| M3-44 | ruff target half: `if not paths:` → `if False:` | 2 failed, 104 passed | `…none_of_its_paths…[ruff-check, ruff-format]` (ruff ran on no path) | killed |
| M3-45 | mypy: `if not Path(MYPY_PATH).is_dir():` → `if False:` | 1 failed, 105 passed | `…none_of_its_paths…[mypy]` (`ran (…'mypy', 'src')`) | killed |
| M3-46 | bandit target half: `if not paths:` → `if False:` | 1 failed, 105 passed | `…none_of_its_paths…[bandit]` (bandit `-r` with no path) | killed |
| M3-47 | `except configparser.Error:` `return None` → `raise` | 1 failed, 105 passed | `…[dot-bandit-unparsable-gives-the-hidden-paths-alone]` (`configparser.MissingSectionHeaderError` escapes) | killed |
| M3-48 | `e2e`: `if E2E_DIR.is_dir():` → `if True:` | 1 failed, 105 passed | `…e2e_without_test_e2e_prints_todays_note` (ran `run_tests.py test/e2e`) | killed |

Every failure is an AssertionError, a `DID NOT RAISE`, or (M3-47) the crash the row forbids; none is a load error.
Restores: `restored=True` for all 14; SHA-256 before and after identical (`install_mode.py` `7adcf61c…`,
`run_checks.py` `2fe39e08…`). Clean re-confirm after the last restore: `177 passed in 108.80s`, exit 0. The
pre-mutation baseline was a usage error, not a test run: run_tests.py's argparse took `--cov=` as its `--coverage`
(`ignored explicit argument 'src/payload/scripts'`, exit 2); the clean re-confirm on hash-identical sources is the
green reference. The coordinator's merge landed in this worktree while a wave-1 mutant was applied; it changed no
file under `src/payload/`, and no commit holds a mutant (`git diff --exit-code` exit 0 at a5355e8).

## 3. Vacuity scan of the 18 new rows

Added lines: no `skip`, `xfail`, `deselect`, `importorskip`, `collect_ignore`, `marks=`, `filterwarnings`, commented-out
`def`/`assert`; no test or assertion line removed; every `mark.` is `parametrize`. Each of the 18 rows failed under at
least one mutant in § 2: the three containment rows (M1-06), two anchor rows (M1-07), resolution failure (M1-14,
M1-06), RuntimeError refusal (M2-03), two comment headers (M3-03), unparsable `.bandit` (M3-47), four no-path notes
(M3-44, M3-45, M3-46), non-`.py` file (M3-43), failed copy (M3-23, M3-24), relay (M3-28), e2e note (M3-48).
FAILED-TO-REFUTE.

## 4. Coverage of the lines iteration 01 § 5 named (run 52889716921, `2_verify (tests).txt`)

`src/payload/scripts/install_mode.py 331 25 92% 74, 205, 245-246, 262-266, 268-269, 291-292, 303-304, 328, 363-364,
496-497, 500-501, 503, 620-621`: 426-427 (`_resolved` error) and 435 (anchor check) are not missed.

`src/payload/scripts/run_checks.py 554 10 98% 113, 188, 284-285, 962, 1127, 1237-1241, 1323-1324`: 546-547, 605-606,
649, 666, 724, 757, 779, 805 and 1080-1085 are not missed.

Every line § 5 named is executed. FAILED-TO-REFUTE for AC-2.1, AC-2.2, AC-2.3, AC-3.1, AC-4.3, AC-6.2, UB-2.

## Tree

`git -C <worktree> diff --exit-code` exit 0 after the final restore, HEAD a5355e8; `git status --porcelain` lists this
file (my one write) and `evidence/REPORT.md`, which this verifier did not write; no `.kiro/` touched; `tmp/verify-180-02/` and `tmp/verify180-pr.json` deleted.

VERIFIED
