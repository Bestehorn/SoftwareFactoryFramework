# Verify iteration 02 — issue #106, PR #214, head 8e03fe7

Tree: worktree `issue-106` at `8e03fe74597f83b0c9b5eb481ea29773305cba8f`. That is the `head_sha` of CI run 52879081738
(`event: pull_request`, `run_attempt: 2`). A disposable harness in `tmp/` applied one mutant at a time. For each, it
checked that the target text occurs exactly once, replaced it, ran `python scripts/run_tests.py --workers 1 <files> -k
<expr>`, then wrote the original bytes back in a `finally` block and compared them; every run reports `restored=True`.
TF = `src/hooks/tests/test_fleet_gates.py`, TP = `test/test_gate_fleet_stop_properties.py`, TS = `test_stop_gates.py`,
TR = `test_reinject.py`.

## Claims

| Claim | Command | Result |
|---|---|---|
| F.1: the whole suite is green on the head | `wait-run 52879081738` (attempt 1 exit 10, attempt 2 exit 0), `get-jobs --all-attempts`, `call actions/download-job-logs-for-workflow-run` | FAILED-TO-REFUTE |
| Every iteration-01 survivor is killed | 23 mutants (below) | FAILED-TO-REFUTE: all 23 killed |
| The code 8e03fe7 changed has no criterion survivor | 17 probes (below) | FAILED-TO-REFUTE; 1 survivor with no criterion (P11) |
| No new row is vacuous | skip/xfail scan, audit of removed assertions, each new row matched to a mutant that fails it | FAILED-TO-REFUTE |
| Every new or changed line is exercised | CI coverage table, job `verify (tests)` | FAILED-TO-REFUTE |

**F.1, attempt 1 (`conclusion: failure`).** `forge`: `1 failed, 46 passed, 10 errors in 556.75s`. All 11 come from a
`create-issue` fixture: `ERROR: GitHub API POST "https://api.github.com/repos/bestehorn-sff-test/sff-test-20261231013121-…/issues"
failed: HTTP 500`. That is 10 setup errors in `test/forge/forge_issue_search.py` and the failure
`test/forge/forge_claim_race.py::test_concurrent_claimers_leave_one_holder`, the forge-side HTTP 500 of issue #215. The
diff touches no file under `test/forge/` or `src/payload/`. `report` failed only on `forge job: failure`, after
`CHECK SUMMARY - 7 passed, 0 failed`.

**F.1, attempt 2.** All nine jobs are `success`. `forge`: `57 passed in 625.79s`. `report`: `CHECK SUMMARY - 7 passed,
0 failed, 0 skipped` and `forge job: success`. `verify (tests)` (attempt 1, same SHA): `10320 passed`, hook suite
`1273 passed`.

## Iteration-01 survivors, re-applied

| Id | Mutation | Killed by (the rows that fail) |
|---|---|---|
| N1 | `STATE_WRITE_TOOLS = WRITE_TOOLS` | `refused_with_park_now[NotebookEdit-file-path-state]` |
| N2, N3, N4 | drop `{`, `(`, `)` from FORBIDDEN_UNQUOTED | `not_a_drain_command[lone-open-brace]`, `[lone-open-paren]`, `[lone-paren]` |
| N5 | `while` -> `if` for `-C` | `may_commit_and_push_its_branch[two-dir-options]` |
| N6 | no placeholder test in `_is_branch_push` | `not_a_drain_command[push-of-the-placeholder]` |
| N7 | no `SHELL_TOOLS` test | `refused_with_park_now[fs_write-drain-command]` |
| N8 | step 1 deleted | `test_the_stop_gate_allows_a_call_that_names_no_tool` |
| N9, N10, N11 | `state is None`, non-object input, no target -> `True` | `[Write-source-unregistered]`, `[Write-input-list]`, `[Write-no-target]` |
| N12 | the `except` -> `True` | `cannot_be_resolved_is_refused[OSError]`, `[ValueError]`, `[RuntimeError]` |
| N13, N14 | `-C` with no dir -> `True`; no subcommand -> `True` | `[git-dir-option-without-a-dir]`, `[git-alone]` |
| N15 | `elif at_cap() and follow is not None:` | `test_loop_live_leg_stale_framework_at_the_cap_falls_through_to_the_brake` |
| S20 | drop `bool(commands) and` | `not_a_drain_command[empty]` |
| S23 | keep an empty field as a target | `…_named_in_both_fields[fs_write-file-path-empty-path-state]` |
| S28a, b, c | delete the BLOCK, the ALLOW_DRAIN `state file` and the ALLOW_DRAIN `drain command` log lines | 22 refusal rows; 17 state-write rows; 7 drain rows |
| S29 | always STOP_GIT_LINES | `[Bash-ls-unregistered]`, `[Write-source-unregistered]`, `[push-without-a-branch]`, `[push-of-the-placeholder]` |
| S30 | always STOP_TAIL | the two `-unregistered` refusal rows |
| L04 | log `framework=FOLLOW` for a leg | `test_loop_live_leg_stale_framework_logs_the_fleet_verdict` |
| F02 | keeper test before the dismissals | `…dismisses_logs_today_s_reason[not-resumable]`, `[no-claimed-work]`, `[run-released]` |

## Probes of the code 8e03fe7 changed

| Id | Mutation | Result |
|---|---|---|
| P01 | `all(` -> `any(` | killed: `[Edit-file-path-src-path-state]`, `[fs_write-file-path-state-path-src]`, `[write-file-path-state-path-src]` |
| P02, P03 | first target only; last target only | killed: both Kiro `…-state-path-src` rows; `[Edit-file-path-src-path-state]` |
| P04 | `~` check deleted | killed: `[fs_write-home-detour-state]` |
| P05 | `_is_branch_push`: `is_placeholder` -> `not branch` | killed: `[push-of-the-placeholder]` |
| P06 | `stop_message`: the same | killed: `[push-without-a-branch]`, `[push-of-the-placeholder]` |
| P16 | no open-quote raise | killed: `[commit-open-quote]`, `[commit-open-single-quote]` |
| P07 | reinject: `framework.log` before `fleet_log` | killed: 4 `keeper_moves_it[*-OWNED]` rows |
| P08 | reinject: the leg's log gains ` framework=FLEET` | killed: 12 `keeper_moves_it` rows |
| P09, P10 | drop `fleet_log` from the BROKEN line; from the UNREGISTERED line | killed: 4 `[*-BROKEN]` rows; 4 `[*-UNREGISTERED]` rows |
| P11 | drop `fleet_log` from the UNREGISTERED_SINGLETON line | SURVIVES: `202 passed` over all of TR and TF plus `test_framework_follow.py::test_a_recorded_single_run_spec_logs_the_verdict_and_the_key`, the one test that reaches the line; its session is no fleet leg |
| P12, P13 | issue-loop: `_first_number(value=pr)` -> `"<PR>"` in the hand-off text; in the QUEUED fleet text | killed: `test_loop_live_leg_is_told_to_park[handoff-refused]`; `[queued]` |
| P14 | reinject: revision notice given to the leg | killed: 12 `a_live_leg_is_given_no_desktop_instruction` rows |
| P15 | `FIELD_SESSION_CRONS` value changed | killed: 8 `loop_without_a_live_leg_is_today_s[*-no-watchdog]` rows |

P11 has no criterion behind it. Design D2's table says that every one of a leg's log lines carries `LOG_FLEET` before
`framework.log`, but no AC states a log line. It is reported as a design-text survivor, as iteration 01 reported S28 and
L04; it is not a refutation.

## Vacuity

The five test files contain no `skip`, `xfail`, `skipif`, `importorskip` or deselect. Every assertion 8e03fe7 removes
reappears in the helpers `refused`, `drain_allowed` and `_stale_live_leg`. Every new row fails under at least one mutant
above. Two observations, neither of them a refutation:

- O1: under N2, N3 and N4 the two P-AC3 properties passed at their configured 100 examples (`test_gate_fleet_stop_properties.py ..`).
  The added poisons ` )` and ` {` did not kill those mutants; the deterministic rows did.
- O2: `refused_with_park_now[Edit-nul-state]` passed under N12 on this Windows host (Python 3.14), because resolving the
  path did not raise. N12 is killed by the RESOLVE_ERRORS rows.

## Red for the right reason

8e03fe7 adds no red capture, so iteration 01's audit of `wave-1-red.txt` and `wave-2-red.txt` stands.

## Coverage

From `verify (tests)`: `src/hooks/gate_fleet_stop.py 179 0 100%` and `src/hooks/gate_reinject.py 153 0 100%`. The lines
missed in `gate_issue_loop.py` (488, 491, 525-528, 548, 580, 653-657, 759, 768-769), in `gate_stop_failure.py` (38-39,
49-50, 53-54), and in `hooklib.py` and `hooks.py` all lie outside the change's hunks (`git diff -U0 283b33a 8e03fe7`).

## Restore

Every harness run reported `restored=True`. After the last run, `git diff --exit-code` exited 0, and the change's five
test files gave `500 passed in 84.62s`. The harness and its logs under `tmp/` are deleted. Nothing under `.kiro/` was
touched.

Verdict: VERIFIED
