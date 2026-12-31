# Adversarial verification — issue #103, iteration 02

Subject: branch `issue-103-fleet-e2e-harness`, head 55696629bc1f661acf9e96772e5fcc114bcc35ad, PR #213.
RT = `python scripts/run_tests.py --workers 1` (worktree, main checkout's venv); "fake" =
`test/test_fake_claude.py`; "layout x3" = `test/test_e2e_layout.py test/test_forge_suite_layout.py
test/test_forge_gitlab_layout.py`. I applied each mutation with Edit and restored it with `git checkout --`.
`git diff --exit-code` was clean after every restore.

## 1. Whole-suite verdict

`wait-run 52860923799` gave `completed`, `success`. `get-run`: event `pull_request`, head_sha 5569662…, equal to
`git rev-parse HEAD`. `get-jobs`: all ten jobs `success`. `ci grep`, job `verify (tests)`: `10193 passed in 252.01s`,
`1273 passed in 18.84s`, `CHECK SUMMARY - 2 passed, 0 failed, 0 skipped`. Job `e2e`: `collected 1 item`,
`test/e2e/e2e_session_hooks.py .`, `1 passed in 6.03s`. I did not run the suite locally.

## 2. Mutants

Iteration 01's probes P1–P3, applied one branch at a time (K19–K22 and K25–K27 were applied together: each of their
rows breaks one input, and the other mutated checks see valid input):

| Id | Branch removed (`test/e2e/fake_claude.py`) | RT fake -k … | Killed by |
|---|---|---|---|
| K1 | `allow_abbrev=True` | abbreviated | `[abbreviated-flag]`: exit 0 |
| K2 | the `-p`-first test | print-not-first | `[print-not-first]`: stderr names `--output-format` |
| K3 | `--max-turns` < 1 refusal | max-turns rows | `[zero-max-turns]`, `[negative-max-turns]` |
| K4 | the non-UUID refusal | id rows | `[word-session-id]`, `[path-resume-id]` |
| K5 | `write_script`'s id check | write_script_refuses | `[upper-case]`, `[path]` |
| K6 | the last step is an ending | tool-last | `[tool-last]` |
| K7 | `hang`/`api_error` only last | not-last rows | `[hang-not-last]`, `[api-error-not-last]` |
| K8 | field JSON type | type rows | `[number-text]`, `[list-input]` |
| K9 | single-line `event`/`question` | two-line | `[two-line-event]`, `[two-line-question]` |
| K10, K11 | missing field; field outside the action | each row | `[missing-field]`; `[field-outside-the-action]` |
| K12, K13 | unknown member; `stop_hooks` type | each row | `[unknown-member]`; `[text-stop-hooks]` |
| K14 | no matcher matches nothing | matcher_matches | `[no-matcher]` only |
| K15 | `*` and `""` match nothing | matcher_matches | `[star]`, `[empty]` |
| K16 | a regex matches nothing | matcher_matches | `[regex]` |
| K17 | names split on `,` only | matcher_matches | `[pipe-list]` |
| K18 | `_check_matcher` no-op | malformed_settings | `[uncompilable-matcher]` |
| K19–K22 | handler `type`, `args`, `timeout`, matcher type | malformed_settings | the six other rows; `[uncompilable-matcher]` passed |
| K23 | an unresolvable program exits 2 | resolves_to_nothing | 1 failed |
| K24 | the append never adds the missing line end | park or ask | both `no_line_end` rows |
| K25–K27 | the turn-limit test in `_say`, `_tool`, `_api_error` | another_turn | `[say]`, `[tool]`, `[api_error]` |
| L1 | AC-1.7: no `continuations` reset at `tool`, `>` for `>=` | cap or turn_limit | `[finish-tool-finish]`; the turn-limit rows (5 failed) |

Per wave: W0, conftest `E2E_COMMAND` without `--workers 1` (RT `test/test_e2e_layout.py`), was killed by
`test_an_e2e_run_is_one_process`. W1 dropped the report's `if [ "${{ needs.e2e.result }}" != "success" ]` line. W2
removed `pytest_cmdline_main`'s `numprocesses` line. W3 made an `api_error` run Stop's entries. One run of layout x3
plus the fake's `api_error` rows gave `17 failed, 40 passed`: W1 was killed by `test_the_report_judges_the_e2e_job`,
W2 by `test_an_e2e_run_is_one_process`, and W3 by the 15 rows that run an `api_error`.

Green after every restore: RT fake + layout x3, `144 passed in 290.69s`. FAILED-TO-REFUTE.

## 3. Vacuity scan

I grepped `test/test_fake_claude.py`, `test/test_e2e_layout.py` and `test/e2e/*.py` for skip, xfail, skipif,
importorskip, deselect, collect_ignore, commented-out tests and marks other than parametrize. The only hits are the
AC-4.4 checker's own docstrings and messages (`test_e2e_layout.py`). Every row the fix added fails under its K mutant
above, so none passes without its behaviour, and CI skipped nothing. FAILED-TO-REFUTE.

## 4. Red for the right reason

`wave-1-red.txt`, `wave-2-red.txt` and `wave-3-red.txt` hold no ImportError, ModuleNotFoundError, AttributeError,
NameError, TypeError or collection error, and their failures are `E   AssertionError` lines. The fix's rows test
behaviour that already exists, so they have no red capture. K1–K27 stand in for it: every run collected 103 items and
failed inside a test body. FAILED-TO-REFUTE.

## 5. Coverage of the change: probe P4

P4 is one bundle of 20 mutations of `test/e2e/fake_claude.py`. RT fake + `test/test_e2e_layout.py` gave
`117 passed in 139.20s`, so it survived. `e2e_session_hooks.py` runs one valid script and reaches none of these
branches. Iteration 01 did not probe them. They are the remaining refusal and matching branches of the same D1–D4 text
that R1–R5 came from.

- **N1 AC-1.1 (D1).** `--max-turns abc` read as no limit (`_turn_limit`'s ValueError branch); `--output-format` neither
  required nor limited to `stream-json`; `--session-id` and `--resume` neither required nor mutually exclusive. No row
  passes a non-integer limit, another output format, no session flag, or both session flags.
- **N2 AC-2.1 (D2, D3).** `_read_script`'s refusals of an unreadable and a non-JSON script are removed, and the checks
  for a script that is not an object, an empty or non-list `steps`, and a step that is not an object are off. D2 says
  "A missing or unreadable file is `FakeScriptError`", and D3 says "The script is a JSON object. Its `steps` member is a
  non-empty list. Each step is an object".
- **N3 AC-1.3 (D4).** The refusals of a non-JSON source (`_parsed_source`) and an unreadable `--settings` file
  (`_file_source`) are removed. The checks for a source that is not an object, a non-object `hooks`, non-list groups, a
  non-object group, a non-list handler list, a non-object handler and an empty `command` are off (D4: "a source that
  is not a JSON object, whose `hooks` member is malformed"). Exact-name lists are neither stripped nor split on `,`
  (D4: "split on `|` or `,`, each stripped"). `_outcome`'s `Popen` OSError and `_killed`'s pipe-wait timeout escape as
  tracebacks.
- **N4 AC-2.3, AC-2.4.** `RunState.append`'s OSError refusal escapes as a traceback: a state file that cannot be
  written gives exit 1, not the `FakeInputError` its docstring names ("one that cannot be read or written").

## Claims tested

| Claim | Command | Result | Capture |
|---|---|---|---|
| Whole suite green on the head SHA | wait-run, get-run, get-jobs, ci grep 52860923799 | FAILED-TO-REFUTE | §1 |
| Each wave's tests fail without its behaviour | W0–W3 | FAILED-TO-REFUTE | §2 |
| R1–R5 closed: each P1–P3 branch now dies | K1–K27 | FAILED-TO-REFUTE | §2 |
| No vacuous or dodged test | Grep, CI log | FAILED-TO-REFUTE | §3 |
| Red captures fail on assertions | Grep evidence/wave-*-red.txt | FAILED-TO-REFUTE | §4 |
| AC-1.7 | K25–K27, L1, P4 (no AC-1.7 branch in it) | FAILED-TO-REFUTE | §2 |
| AC-1.2, AC-1.4–AC-1.6, AC-1.8, AC-2.2, AC-2.5–AC-2.7, AC-3.x, AC-4.x, AC-5.x, UB-1–UB-6, E2E | CI, W0–W3, green run | FAILED-TO-REFUTE | §1, §2 |
| AC-1.1 | P4 | REFUTED N1 | §5 |
| AC-1.3 | P4 | REFUTED N3 | §5 |
| AC-2.1 | P4 | REFUTED N2 | §5 |
| AC-2.3, AC-2.4 | P4 | REFUTED N4 | §5 |

Tree: every mutation of `test/e2e/fake_claude.py`, `test/e2e/conftest.py` and `.github/workflows/ci.yml` is restored,
and `git diff --exit-code` exits 0 at 5569662. `git status --porcelain` lists this file and two that other lanes
wrote, `evidence/ci-verdict-2.txt` and `review/standards/verify-iteration-02.md`, which I did not touch. This file
is the only one I wrote.

Verdict: REFUTED AC-1.1 AC-1.3 AC-2.1 AC-2.3 AC-2.4
