# Adversarial verification — issue #103, iteration 03

Subject: branch `issue-103-fleet-e2e-harness`, head cd0cc2406e8ac21c76c5d7ad706ac2c30d993dc9, PR #213.
RT = `python scripts/run_tests.py --workers 1` (worktree, main checkout's venv); "fake" = `test/test_fake_claude.py`;
"layout x3" = `test/test_e2e_layout.py test/test_forge_suite_layout.py test/test_forge_gitlab_layout.py`. I applied
each mutation with Edit and restored it with `git checkout --`; `git diff --exit-code` printed RESTORED each time.
F/P = failed/passed of the selected rows.

## 1. Whole-suite verdict

`get-run 52873764461`: event `pull_request`, head_sha cd0cc24…, equal to `git rev-parse HEAD`. `wait-run` gave
`completed`, `failure` (exit 10). `get-jobs`: eight jobs `success`, `forge` and `report` `failure`. `ci grep`:
`verify (tests)` `10229 passed in 309.38s`, `1273 passed`, `CHECK SUMMARY - 2 passed, 0 failed, 0 skipped`. `e2e`:
`collected 1 item`, `test/e2e/e2e_session_hooks.py .`, `1 passed in 6.64s`. `forge`: `1 failed, 56 passed`. The failure
is `test/forge/forge_claim_race.py::test_concurrent_claimers_leave_one_holder`, whose `create-issue` got
`GitHub API POST ".../issues" failed: HTTP 500`. `report` prints `forge job: failure` and exits 1.
`git diff --name-only origin/main...HEAD -- test/forge src/payload/scripts scripts` is empty. The run is red, so the
claim is REFUTED: tasks F.1 takes `success` of `e2e` and `report` on the head SHA as the E2E evidence. I did not run
the suite locally.

## 2. Iteration-02 survivors and wave mutants

| Id | Mutation (`test/e2e/fake_claude.py` unless named) | Rows run | Result |
|---|---|---|---|
| B1 = N1 | `_turn_limit`'s ValueError returns None; `--output-format` without `required` and `choices`; `session = parser` (no required, exclusive group) | 5 REFUSALS rows + `[bare]` | 5 F, 1 P: `[word-max-turns]`, `[other-output-format]`, `[missing-output-format]`, `[both-session-flags]` exit 0; `[missing-session-flag]` TypeError, exit 1 |
| B2a = N2 | `_read_script` try/excepts removed; `_script_members`' object and steps checks `if False` | `structure_is_refused_naming_its_path` x5 + missing-script | 5 F, 1 P: UnicodeDecodeError, JSONDecodeError, TypeError, exit 0, `steps` not named |
| B2b = N2, N4, D3 | `_step`'s object check `if False`, `isinstance(action, str)` dropped; `!= 1` to `> 1`; `_encodable` check `and False`; `RunState.append` catches ZeroDivisionError for OSError | `[text-step]`, `[list-action]`, `[empty-event]`, `[surrogate-event]`, `[surrogate-question]`, read-only `[park]` `[ask]`; controls `[two-line-event]`, no-state-file `[park]` | 7 F, 2 P: AttributeError, TypeError, exit 0, UnicodeEncodeError x2, PermissionError x2 |
| B3a = N3 | `_parsed_source`, `_file_source` excepts removed; the 7 structure checks and `_command_of`'s check `if False`; no `strip`; `_outcome`, `_killed` catch ZeroDivisionError; no `lstrip`; `project.exists()` and `settings is None` made constant; `_check_matcher` checks every event | SOURCE_REFUSALS x8, `[number-hooks]` `[empty-command]` `[number-command]`, `[spaced-pipe-list]`, cannot-start, child-keeps-pipes, `[inline-after-white-space]`, one-source x2, another-event; controls `[http-handler]`, `[pipe-list]`, both-sources `[file]` `[inline]`, resolves-to-nothing | 18 F, 5 P, each on its own branch (FileNotFoundError, UnicodeDecodeError, JSONDecodeError, AttributeError, TypeError, OSError WinError 216, TimeoutExpired, exit 0 or 2) |
| B3b = N3 | `NAME_SEPARATORS` `[|]`; probes P5d (no merge dedupe), P5e (`ALWAYS_ANNOUNCED_EVENTS` empty), P5f (no `include_hook_events or`) | `[spaced-comma-list]`, both-sources x3, stream x2; controls `[pipe-list]`, `[spaced-pipe-list]`, shell form | 6 F, 3 P, each with its own message |
| B4 | P5g (`exit_code` always written); P5i (`park`, `ask` append after `_finish`) | resolves-to-nothing, cannot-start, no-state-file x2; controls park `[drain]`, ask | 4 F, 2 P |
| W0, W2a, W2b | `test/e2e/conftest.py`: `E2E_COMMAND` without `--workers 1`; `pytest_cmdline_main` body `_ = config`; `refuse_distributed_run` call removed | RT layout x3 | `test_an_e2e_run_is_one_process` (both messages), `test_the_fixtures_give_each_scenario_its_own_clone_and_client` |
| W1a, W1b | `ci.yml`: report's e2e `status=1` line removed; e2e checkout without `persist-credentials: false` | same run | `test_the_report_judges_the_e2e_job`, `test_the_e2e_job_runs_the_e2e_group`; 4 F, 37 P in all |
| W2c, W3 | `_end_turn` always `_end_success`; `_api_error` runs Stop's entries | `finish_ends_with_a_success`, `api_error_of_each_category` x11 | 12 F |

N1 to N4 are killed. Every wave's paired tests fail without its behaviour. Green after every restore: RT fake + layout
x3, `180 passed in 164.55s`. The live scenario `test/e2e/e2e_session_hooks.py` was not mutated: the worktree has no
forge credential, and only CI's `e2e` job runs it (§1).

## 3. Vacuity scan

Grep of the fake tests, layout x3 and `test/e2e/*.py` for skip, skipif, xfail, importorskip, deselect,
collect_ignore, `pytest.exit` and non-parametrize marks found only the AC-4.4 checkers' docstrings, messages and
constants. Every row the fix batch added failed under a mutant above, and CI reports `0 skipped`. FAILED-TO-REFUTE.

## 4. Red for the right reason

`evidence/wave-1-red.txt`, `wave-2-red.txt` and `wave-3-red.txt` hold no ImportError, ModuleNotFoundError, NameError,
SyntaxError or collection error. Their 19, 32 and 25 failures are `E   AssertionError` lines. FAILED-TO-REFUTE.

## 5. Coverage of the change: probe P5

Bundle S applied three mutations together. RT fake + `test/test_e2e_layout.py` gave `153 passed in 163.05s`. Each
mutation changes a separate path: a timed-out entry, a call two entries block, and an allowed call with no `result`.

- **S1 AC-1.3 (D4 "Running one entry": "A child still running then is killed").** The mutation deletes
  `process.kill()` from `HookRunner._killed`. `test_a_stop_entry_that_outlives_its_timeout_does_not_block` and
  `test_a_timed_out_entry_whose_child_keeps_its_pipes_open_decides_nothing` should kill it. Both pass: the fake still
  waits `KILL_WAIT_SECONDS`, gives no `exit_code` and leaves the entry running past its `timeout`. No row checks that
  a timed-out entry stops, for example a marker it would write after its timeout.
- **S2 AC-1.6 (D4's table: "the reason is the blocking entries' stderr").** In `SessionLeg._tool`,
  `LINE_END.join(outcome.stderr for outcome in blocked)` becomes `... for outcome in blocked[:1]`.
  `test_a_tool_call_gets_the_blocking_reason_or_its_result[blocked]` should kill it but registers one blocking entry.
  No row has two PreToolUse entries that exit 2, so the second hook's reason can be dropped.
- Not counted: another default in `fields.get(KEY_RESULT, "")` survives. No criterion states D3's "empty when absent";
  AC-1.6 names only the blocked result.

## Claims tested

| Claim | Command | Result | Capture |
|---|---|---|---|
| Whole suite green on cd0cc24 | get-run, wait-run, get-jobs, ci grep 52873764461 | REFUTED E2E (forge, report red) | §1 |
| N1 to N4 killed; the encodability check tested | B1, B2a, B2b, B3a, B3b | FAILED-TO-REFUTE | §2 |
| Each wave's tests fail without its behaviour | W0 to W3 | FAILED-TO-REFUTE | §2 |
| No vacuous or dodged test | Grep, CI log | FAILED-TO-REFUTE | §3 |
| Red captures fail on assertions | Grep evidence/wave-*-red.txt | FAILED-TO-REFUTE | §4 |
| AC-1.1, AC-1.2, AC-1.4, AC-1.5, AC-1.7, AC-1.8, AC-2.1 to AC-2.7, AC-3.x, AC-4.x, AC-5.x, UB-1 to UB-6 | B1 to B4, P5d to P5i, W0 to W3, CI jobs `verify`, `e2e` | FAILED-TO-REFUTE | §1, §2 |
| AC-1.3 | S | REFUTED S1 | §5 |
| AC-1.6 | S | REFUTED S2 | §5 |

Tree: every mutation of `test/e2e/fake_claude.py`, `test/e2e/conftest.py` and `.github/workflows/ci.yml` is restored.
`git diff --exit-code` exits 0 at cd0cc24, and `git status --porcelain` lists only this file. `tmp/` is empty. This
file is the only one I wrote.

Verdict: REFUTED AC-1.3 AC-1.6 E2E
