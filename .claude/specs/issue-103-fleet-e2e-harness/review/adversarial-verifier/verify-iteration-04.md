# Adversarial verification — issue #103, iteration 04 (delta)

Subject: branch `issue-103-fleet-e2e-harness`, head afd808ddf303cae120754abebda525ca1d62f059, PR #213. Scope: the
iteration-03 survivors S1, S2 and the `KEY_RESULT` default, the three rows afd808d adds, and the E2E verdict.
RT = `python scripts/run_tests.py --workers 1` from the worktree with the main checkout's venv; "fake" =
`test/test_fake_claude.py`; "layout x3" = `test/test_e2e_layout.py test/test_forge_suite_layout.py
test/test_forge_gitlab_layout.py`. I applied each mutation to `test/e2e/fake_claude.py` with Edit and restored it with
`git checkout --`; `git diff --exit-code` printed RESTORED after each one. F/P = failed/passed of the selected rows.

## 1. Whole-suite verdict

`get-run 52881103744`: event `pull_request`, run_attempt 1, status `completed`, conclusion `success`, head_sha
afd808ddf303cae120754abebda525ca1d62f059, equal to the worktree's `git rev-parse HEAD`. `get-jobs`: all ten jobs are
`completed success`: forge, forge-gitlab, verify (security), verify (types), verify (lint), verify (tests),
installer-e2e (windows-latest), installer-e2e (ubuntu-latest), e2e (163709760663) and report (163714214411).
`ci grep` on `e2e`: `collected 1 item`, `1 passed in 5.83s`, `CHECK SUMMARY - 1 passed, 0 failed, 0 skipped`.
On `report`: `CHECK SUMMARY - 7 passed, 0 failed, 0 skipped`, `e2e job: success`. tasks F.1 takes `success` of `e2e`
and `report` on the head SHA as the end-to-end evidence, and both hold. I did not run the suite locally.
FAILED-TO-REFUTE.

## 2. Iteration-03 survivors, re-applied

Baseline before any mutation: RT of the 7 rows below gave `7 passed in 24.96s`.

| Id | Mutation | Rows run | Result | Attribution (assertion text) |
|---|---|---|---|---|
| S1 | `process.kill()` deleted from `HookRunner._killed` | `test_a_timed_out_entry_is_killed_before_its_sleep_ends`, `test_a_stop_entry_that_outlives_its_timeout_does_not_block`, `test_a_timed_out_entry_whose_child_keeps_its_pipes_open_decides_nothing` | 1 F, 2 P | the new row only: `Stop.count exists: the entry was not killed at its 1.0 s timeout and ended its 2.0 s sleep` |
| S2 | `blocked` to `blocked[:1]` in `SessionLeg._tool` | `test_a_call_two_entries_block_gets_both_reasons_in_entry_order`, `test_a_tool_call_gets_the_blocking_reason_or_its_result` x3 | 1 F, 3 P | the new row: content `"the first blocker's reason"`, expected both reasons joined by `\n` |
| S3a | `fields.get(KEY_RESULT, "")` to default `"MUTANT"` | `test_a_tool_call_gets_the_blocking_reason_or_its_result` x3 | 1 F, 2 P | `[allowed-without-result]`: content `'MUTANT'`, expected `''` |
| S3b | default removed: `fields.get(KEY_RESULT)` | same x3 | 1 F, 2 P | `[allowed-without-result]`: content `None`, expected `''` |

Each survivor is killed by the row afd808d adds for it, and by no other selected row.

## 3. Vacuity of the three new rows

- Grep of fake for skip, xfail, importorskip, deselect, collect_ignore, `pytest.exit` and `@pytest.mark.`: only
  `parametrize` marks and the text `--dangerously-skip-permissions`. The two new functions carry no mark. The third
  row is a new id of the existing `parametrize`.
- S1 row (timing-based). The recorder (`RECORDER_BODY` `main`) writes its record before its sleep and its counter
  file (`runs_before`, `block_first` 1) only after it. The row's `tmp_path / "Stop.count"` is the path
  `_recorder_arguments` passes, which S1's failure confirms. I mutated three paths to a vacuous pass:
  - S1v: the hook never starts (`if argv is None:` to `if True:` in `HookRunner._outcome`). 1 F:
    `the entries ran {'Stop': 0} times by label, not {'Stop': 1}`. Under S1v the `exit_code` and counter checks
    alone pass, so the record count is what makes the row fail.
  - S1: the hook is waited for instead of killed. Killed (§2).
  - S1o: the hook is orphaned (`_killed` returns at once, no kill, no wait). 1 F: `Stop.count exists`. The fake ended
    at `duration_ms` 1360, the hook ended its sleep after that, and the row's
    `KILLED_HOOK_SECONDS + KILLED_CHECK_MARGIN_SECONDS` wait caught it.

  The remaining timing exposure fails the other way. A recorder that takes more than `HOOK_TIMEOUT_SECONDS` to write
  its record fails the count: a false red, not a vacuous green. CI's `verify (tests)` passed the row on afd808d (§1).
- S2 row. Mutant S2b, `reversed(blocked)`: 1 F, content
  `"the second blocker's reason\nthe first blocker's reason"`. The row compares `(id, content, is_error)` triples for
  exact equality, so content that also held the recorder's stderr would fail it too.
- S3 row. S3a and S3b above. `[allowed]` still passes `TOOL_RESULT`, so the new id is the only case with no
  `result`.

FAILED-TO-REFUTE.

## 4. Red for the right reason

afd808d adds tests only, against code that already has the behaviour. No `evidence/red/` capture exists for these
rows. Their red runs are the mutant runs in §2 and §3: each fails with `E   AssertionError` naming the missing
behaviour, with no ImportError, NameError, SyntaxError or collection error. FAILED-TO-REFUTE.

## 5. Coverage of the change

The lines afd808d's rows target are `HookRunner._killed`'s `process.kill()` and, in `SessionLeg._tool`, the join of
every blocking entry's stderr and the `KEY_RESULT` default. Each one is exercised, and a mutant of each fails a row
(§2, §3). FAILED-TO-REFUTE.

## Claims tested

| Claim | Command | Result | Capture |
|---|---|---|---|
| E2E: `e2e` and `report` `success` on afd808d | `get-run 52881103744`, `get-jobs 52881103744`, `ci grep ... --job ^(e2e\|report)$` | FAILED-TO-REFUTE | §1 |
| AC-1.3: a timed-out entry is killed (S1) | RT 3 timeout rows under S1; S1v, S1o | FAILED-TO-REFUTE | §2, §3 |
| AC-1.6: every blocking reason, in entry order (S2) | RT two-blocker row + tool rows x3 under S2, S2b | FAILED-TO-REFUTE | §2, §3 |
| AC-1.6 / D3: empty result when absent (S3) | RT tool rows x3 under S3a, S3b | FAILED-TO-REFUTE | §2 |
| The new rows are not vacuous or dodged | Grep of fake; S1v, S1o, S2b | FAILED-TO-REFUTE | §3 |
| Green after restore | RT fake + layout x3 | `183 passed in 209.15s` | §Tree |

## Tree

I applied and restored seven mutations: S1, S2, S2b, S3a, S3b, S1v and S1o. `git diff --exit-code` exited 0 after
each restore and before and after the final run. That run, RT fake + layout x3 on the restored tree, gave `183
passed in 209.15s`, the count in `evidence/verify-fix3-green.txt`. `git status --porcelain` lists this report, plus
`evidence/ci-verdict-4.txt` and `evidence/REPORT.md`. Both evidence files are untracked and come from another writer,
and I did not touch them. I created no tmp/ file. This file is the only one I wrote.

Iteration-03's refutations AC-1.3, AC-1.6 and E2E do not hold on afd808d. Iterations 01 to 03 cover every other claim
(verify-iteration-03.md §2 to §4).

VERIFIED
