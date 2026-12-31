# Adversarial verification — issue #103, iteration 01

Subject: branch `issue-103-fleet-e2e-harness`, head d4e0beeeb535e7622f3059af09dd7d9a6399b18a, PR #213.
RT = `python scripts/run_tests.py --workers 1`, run from the worktree with the main checkout's venv.
"fake" = `test/test_fake_claude.py`; "layout x3" = `test/test_e2e_layout.py test/test_forge_suite_layout.py
test/test_forge_gitlab_layout.py`.

## 1. Whole-suite verdict

`github_wrapper.py get-run 52850915001`: `completed`, `success`, head_sha d4e0beeeb535e7622f3059af09dd7d9a6399b18a,
equal to `git rev-parse HEAD`. `get-jobs`: all ten jobs `success` (verify lint/types/security/tests, forge,
forge-gitlab, installer-e2e ubuntu and windows, e2e, report). `ci grep`, job `verify (tests)`:
`10156 passed in 230.10s`, `1273 passed`, no skipped; job `e2e`: `collected 1 item`,
`test/e2e/e2e_session_hooks.py .`, `1 passed in 7.16s`. The suite was not run locally.

## 2. Mutants per wave

I applied each mutation with Edit and restored it with `git checkout -- <file>`. After every restore,
`git diff --exit-code` was clean.

| Id | Wave | Mutation | Command | Result |
|---|---|---|---|---|
| M0a | 0 | conftest `E2E_COMMAND` without `--workers 1` | RT test/test_e2e_layout.py | killed: `test_an_e2e_run_is_one_process` |
| M0b | 0, UB-1 | conftest starts a process at import | RT test/test_e2e_layout.py | killed: 3 failed, "`subprocess.Popen` started a process while test/e2e/conftest.py was imported" |
| M1a | 1 | `_canonical_session_id` accepts a non-canonical id | RT fake -k "refused or parse_arguments" | killed: `[upper-case-session-id]`, `[hex-resume-id]` |
| M1b | 1 | report verdict loses `if [ "${{ needs.e2e.result }}" != "success" ]` | RT layout x3 | killed: `test_the_report_judges_the_e2e_job` |
| M1c | 1 | both secrets also on the e2e group step | RT layout x3 | killed: `test_the_secret_reaches_one_step`, `test_the_gitlab_secret_reaches_one_step`, `test_each_secret_reaches_only_its_credential_steps` |
| M2a | 2 | Stop cap `>=` becomes `>` | RT fake -k "stop or turn_limit or finish" | killed: 3 cap rows, "`Stop`: 10 ... not 9" |
| M2b | 2 | `CLAUDE_PROJECT_DIR` not set for hooks | RT fake + layout, -k | killed: `test_each_entry_runs_once_in_the_project_with_its_payload_on_stdin` |
| M2c | 2 | `pytest_cmdline_main` leaves `numprocesses` | same run | killed: `test_an_e2e_run_is_one_process` |
| M2d | 2 | `installed_clone` gets `scope="session"` | RT test/test_e2e_layout.py | killed: `test_the_fixtures_give_each_scenario_its_own_clone_and_client` |
| M3a-c | 3 | park writes `PARKED_ON` before `Phase`; api_error runs Stop entries; hang returns a success end | RT fake -k "park or ask or hang or api_error" | killed: 22 failed (park x5, ask, hang, api_error x15) |

Green re-confirmed after all restores: RT fake + layout x3 gives `107 passed in 94.42s`.

## 3. Vacuity scan

I grepped the changed tests and `test/e2e/` for skip, xfail, skipif, importorskip, deselect, collect_ignore and
commented-out tests. The only marks are `pytest.mark.parametrize`. Every test ends in an assertion over its problem
list, and `_run_fake`'s timeout path is `pytest.fail`. The old `len(references) == 1` in the two forge secret tests is
now "references equal the carrier steps", and M1c shows that it still fails on an extra reference. CI skipped no
test. FAILED-TO-REFUTE.

## 4. Red for the right reason

`wave-1-red.txt`, `wave-2-red.txt` and `wave-3-red.txt` have 19, 32 and 25 failures, and the same counts of
`E   AssertionError` lines. They hold no ImportError, ModuleNotFoundError, AttributeError or collection error.
FAILED-TO-REFUTE.

## 5. Coverage of the change: probe mutants in `test/e2e/fake_claude.py`

Each probe ran the whole fake file and was then restored.

| Probe | Mutations | Command | Result |
|---|---|---|---|
| P1 | `allow_abbrev=True`; the `-p`-first check dropped; `--max-turns` below 1 accepted; a non-UUID id accepted; the id check in `write_script` dropped; `_check_place` and `_check_field` made no-ops; the field-set, unknown-member and `stop_hooks`-type checks off | RT fake | survived: `66 passed` |
| P2 | `matches`: no matcher, `*` or `""` gives False, a regex gives False; the `_check_matcher`, handler-type, `args` and `timeout` checks off; an unresolvable program gives exit 2 | RT fake | survived: `66 passed` |
| P3 | `NAME_SEPARATORS` splits on `,` only; the state-file append never adds the missing line end; the turn-limit check in `_api_error` removed | RT fake | survived: `66 passed` |

- **R1 AC-1.1.** No test exercises the D1 refusal branches for an abbreviation (`--verb`), a list that does not open
  with `-p`, a non-positive `--max-turns`, or a session id that is not a UUID. Only the nine `REFUSALS` cases run.
- **R2 AC-1.3.** PreToolUse matching is tested for one exact name only. No test registers a matcher-less, `*`, regex
  or `|`-list group. The installed registration writes exactly the `|`-list and matcher-less forms
  (`src/hooks/hooks.py` `tool_matcher`: `|`-joined TOOLS, or no matcher when a gate declares none). D4's
  malformed-settings refusals and the unresolvable-program outcome are not exercised either.
- **R3 AC-2.1.** Task 1.3 says D3's validation "Validates: AC-2.1", but none of it is exercised: the ending rule, the
  `hang`/`api_error`-last rule, field types, single-line `event`/`question`, the field set, unknown members, the
  `stop_hooks` type, and the id refusal in `write_script`. Only an unknown action and a missing script are tested.
- **R4 AC-2.3, AC-2.4.** `RunState.append` on a state file with no final line end is not exercised. The seeded file
  in every test ends with one.
- **R5 AC-1.7.** No test reaches the turn limit at an `api_error` step, and P3 shows its guard can be removed. The
  `TURN_LIMIT` rows hold one `finish` only, so `say` and `tool` at the limit are not reached either.

## Claims tested

| Claim | Command | Result | Capture |
|---|---|---|---|
| Whole suite green on the head SHA | get-run, get-jobs, ci grep 52850915001 | FAILED-TO-REFUTE | §1 |
| Each wave's tests fail without its behaviour | M0a-M3c | FAILED-TO-REFUTE | §2 |
| No vacuous or dodged test | Grep, CI log | FAILED-TO-REFUTE | §3 |
| Red captures fail on assertions | Grep evidence/wave-*-red.txt | FAILED-TO-REFUTE | §4 |
| AC-1.2, AC-1.4, AC-1.5, AC-1.6, AC-1.8, AC-2.2, AC-2.5, AC-2.6, AC-2.7 | fake rows, CI verify (tests) | FAILED-TO-REFUTE | §1, §2 |
| AC-3.1, AC-3.2, AC-4.1 to AC-4.5, AC-5.1 to AC-5.4 | layout x3, CI verify (tests) | FAILED-TO-REFUTE | §1, §2, §4 |
| UB-1 to UB-6 | M0b, M1c; `git diff --name-only origin/main...HEAD -- src config .github/workflows/client-contract.yml test/fleet_support/installed_clone.py test/forge/ephemeral.py` is empty; the ci.yml diff touches only the header, the `e2e` job and report's needs, `if:` comment and verdict lines | FAILED-TO-REFUTE | §1, §2 |
| E2E | CI job e2e, report | FAILED-TO-REFUTE | §1 |
| AC-1.1 | P1 | REFUTED R1 | §5 |
| AC-1.3 | P2, P3 | REFUTED R2 | §5 |
| AC-1.7 | P3 | REFUTED R5 | §5 |
| AC-2.1 | P1 | REFUTED R3 | §5 |
| AC-2.3, AC-2.4 | P3 | REFUTED R4 | §5 |

Tree: every mutation was restored with `git checkout --`, `git diff --exit-code` exits 0 at d4e0bee, and my `tmp/`
captures are removed. This file is the only one I wrote.

Verdict: REFUTED AC-1.1 AC-1.3 AC-1.7 AC-2.1 AC-2.3 AC-2.4
