# Verify iteration 01 — issue #180, head 4b2e174

Worktree `issue-180-no-commit-checks` at `4b2e1746f4a4691cfd5d9c12b856fe315f69c71a`, clean. Every local run:
`python scripts/run_tests.py --workers 1 <paired files>`. Captures were read in the main checkout's `tmp/`, quoted
here and deleted (the dispatch allows this file only).

## 1. Whole-suite verdict (F.1)

| Claim | Command | Result |
|---|---|---|
| CI run of the head SHA is green | `get-run 52881558889`: head_sha 4b2e174, event `pull_request`; `wait-run` attempt 1 | attempt 1 `failure`: `forge` failed on `test/forge/forge_claim_race.py::test_retire_by_host`, fixture `create-issue` got `GitHub API POST ".../sff-test-20261231015027-.../issues" failed: HTTP 500` (`1 failed, 56 passed`), i.e. #215's forge write failure; `report` failed only on `forge job: failure`, its summary `7 passed, 0 failed`. Every `verify` leg, `installer-e2e` and `forge-gitlab` `success` |
| F.1: `tests` leg and `report` success | failed-only rerun, `wait-run` re-issued to attempt 2; `get-jobs` | `conclusion: success`, `run_attempt: 2`; `verify (tests)` 163717575308 `success`, `report` 163722355066 `success` (`forge job: success`, `[PASS] tests/pytest exit 0`); `forge` `57 passed`. The tests leg on this SHA ran the E2E module (`10203 passed`, module in coverage table) |

F.1: FAILED-TO-REFUTE on attempt 2.

## 2. Kill the mutant (80 mutants, each restored byte-identical, `restored=True` every row)

Baseline `265 passed`. Each mutant: one exact replacement, the wave's paired file(s) only, restore in `finally`.

| Wave | Applied | Killed | Survived |
|---|---|---|---|
| 1 (D2 `hidden_paths`, D4 constants, Rule 8 rows) | 14 | 11 | M1-06, M1-07, M1-14 |
| 2 (D1 mode read, D6 `--ignore`/coverage, D8 pytest message) | 18 | 17 | M2-03 |
| 3 (D3 read, D5 halves, baseline copy, D7 reports, D8 SKIP/sentence) | 48 | 38 | M3-03, M3-23, M3-24, M3-28, M3-43..M3-48 |

Killed, by behaviour named in the dispatch: hidden-path reading (M1-01..05: `hidden_paths` stubbed, wildcards, trailing
`/`, duplicates, absent paths); no-commit halves (M3-08, M3-09, M3-35, M3-38); target configuration (M3-01, 02, 04..07,
15, 16, 40, 41); baseline copy (M3-20, 21, 22, 25); report paths (M3-26, 27); skipped sentence and SKIP reason (M3-29..32,
42); `--ignore` and coverage omission (M2-06, 07, 08, 11, 12); missing-pytest message (M2-09, 10); mode read and refusals
(M2-01, 02, 04, 05, 13..18); profile constants (M1-08..10); Rule 8 (M1-11..13); exclusions and batches (M3-10..14,
17..19, 33, 34, 36, 37, 39).

Survivors — the mutant passes every paired test (`0 failing`):

| Id | Mutation | Run result | Criterion |
|---|---|---|---|
| M1-06 | `_is_under` returns True (`/..`, `/a/../..` kept) | `3 passed, 61 deselected` | AC-2.3 (D2 "under `clone.root`") |
| M1-07 | `Path(relative).anchor` check removed | `3 passed` | AC-2.3 |
| M1-14 | `_resolved` OSError returns the path instead of `InstallModeError` | `3 passed` | AC-2.3 / AC-6.2 |
| M2-03 | run_checks: an import raising other than `ModuleNotFoundError` returns None | `94 passed` | AC-6.2 |
| M3-03 | D3 trailing `#` comment not stripped | `94 passed` | AC-2.1 |
| M3-23 | failed baseline copy returns 0 | `94 passed` | UB-2 (Error handling, failed copy) |
| M3-24 | failed baseline copy ignored, scan runs | `94 passed` | UB-2 |
| M3-28 | `bandit-framework` dropped from `RELAYED_REPORTS` | `95 passed` (unit + E2E) | AC-3.1 |
| M3-43 | F(P): any hidden file, not only `.py` | `94 passed` | AC-3.1 |
| M3-44 | ruff target half runs with no name of `LINT_PATHS` | `94 passed` | AC-2.2 (D5 notes) |
| M3-45 | mypy target half runs with no `src` | `94 passed` | AC-2.2 |
| M3-46 | bandit target half runs with no name of `BANDIT_PATHS` | `94 passed` | AC-2.2 |
| M3-47 | unparsable `.bandit` re-raises `configparser.Error` | `94 passed` | AC-2.1 (D3) |
| M3-48 | no-commit `e2e` runs `test/e2e` where absent | `94 passed` | AC-4.3 |

Why they live: the D2 property draws only `CANDIDATE_PATHS` names (no `..`, no absolute rest) and no unresolvable
path. The run_checks "install-mode-import-raises" row writes `import <absent module>`, so it raises
`ModuleNotFoundError`. The trailing-comment row is `[tool.ruff.lint]  # …`, which the sub-table prefix matches unstripped.
No test fails the copy, relays `bandit-framework.txt`'s text, hides a non-`.py` file under a check path, removes a
check's paths, writes an unparsable `.bandit`, or omits `test/e2e` in the no-commit mode.

Re-confirm green after every restore: `265 passed in 72.87s`, exit 0.

## 3. Vacuity scan

Added test lines: no `skip`, `xfail`, `deselect`, `importorskip`, commented-out test or `collect_ignore`; every `mark.`
is `parametrize`. Each new test function failed under at least one mutant except the UB pins
(`test_committed_command_is_todays`, `test_fail_fast_is_refused_in_both_modes`,
`test_hidden_paths_without_an_exclude_file_is_empty`), which assert literal argv, exit codes and file absence, and were
killed by M2-17 (first two). FAILED-TO-REFUTE.

## 4. Red for the right reason

`evidence/wave-1-red.txt` 7 failed / 7 `E   AssertionError`; `wave-2-red.txt` 39 / 39; `wave-3-red.txt` 40 / 40. No
`ImportError`, `ModuleNotFoundError`, `AttributeError`, `TypeError`, `NameError`, `KeyError`, `SyntaxError` or
collection error in any. FAILED-TO-REFUTE.

## 5. Coverage of the change

CI attempt 1, `verify (tests)` coverage table on 4b2e174, missed lines inside the diff:
`run_checks.py` 546-547 (`bandit_ini_exclude` parse error), 605-606 (`except Exception` import refusal), 649, 724, 757,
779 (`no_target_paths_note` and its three callers), 666 (`python_files` non-`.py`), 805 (no-commit `e2e` fallback),
1080-1085 (failed baseline copy); `install_mode.py` 426-427 (`_resolved` error), 435 (anchor check). Each is confirmed by
the surviving mutant in § 2 (M3-47, M2-03, M3-44..46, M3-43, M3-48, M3-23/24, M1-14, M1-07). `run_tests.py`'s CI
rows (164-170) are not evidence: its tests load a copy under `tmp_path`; M2-15..18 kill those lines' behaviour.
REFUTED for AC-2.1, AC-2.2, AC-2.3, AC-3.1, AC-4.3, AC-6.2, UB-2.

## Tree

`git -C <worktree> diff --exit-code` exit 0 before and after the final run, HEAD 4b2e174; no `.kiro/` touched;
`tmp/verify-180/` deleted.

REFUTED AC-2.1 AC-2.2 AC-2.3 AC-3.1 AC-4.3 AC-6.2 UB-2 (M1-06 M1-07 M1-14 M2-03 M3-03 M3-23 M3-24 M3-28 M3-43 M3-44 M3-45 M3-46 M3-47 M3-48)
