# Verify iteration 01: issue #215 (tier S)

Subject: branch `issue-215-forge-server-error-recovery`, HEAD `d7c451bbb2b0`, PR #217. Paired files
`test/test_forge_support.py` and `test/test_forge_suite_layout.py`, each run as
`python scripts/run_tests.py --workers 1 <both files>`; unmutated baseline "89 passed". The raw captures were read in
`tmp/` and deleted; the result lines are quoted here. Mutant results give the number of failed tests out of 89.

## 1. Whole-suite verdict and E2E (CI run 52886853262)

- `get-run`: event `pull_request`, `completed`, `success`, head_sha `d7c451bbb2b06f60de8467e574815e5702e1a548` = HEAD.
- `get-jobs`: forge, forge-gitlab, installer-e2e (ubuntu, windows), verify (tests, types, security, lint), report: all
  `completed success`. `get-logs`: verify (tests) "10364 passed"; report "CHECK SUMMARY - 7 passed, 0 failed, 0 skipped".
- forge job: `python scripts/run_tests.py --workers 1 test/forge` → "57 passed in 585.69s". It created and deleted
  `bestehorn-sff-test/sff-test-20261231023156-62475dbe…`, `…023259-98020749…`, `…023747-89f29ae7…` and
  `…024007-1852569a…`. In `test_hold_stops_take` GitHub answered a real `POST …/issues failed: HTTP 500`. `create_issue`
  logged "invocation 1 of at most 3" and then created #10. No "read-back lists … once" line follows, and the run's next
  issue is #11, so the read-back listed none and the resend opened #10: the AC-3 path, live. forge-gitlab: "50 passed".

## Claims

| Claim | Command / mutant (failed of 89) | Result |
|---|---|---|
| Suite green on HEAD | get-run, get-jobs, get-logs 52886853262 | FAILED-TO-REFUTE |
| E2E | forge job log, §1 | FAILED-TO-REFUTE |
| Wave 1 | M00 origin/main `ephemeral.py` + 7 sites: 42 | FAILED-TO-REFUTE |
| AC-1 | M09 no read-back pause 20; M10 pause after read-back 20; M29 first 5xx not read back 20; M30 issue read-back args 9; M31 PR read-back args 11 | FAILED-TO-REFUTE |
| AC-2 | M15 `len<1` 2; M16 two listed resend 2; M28 failed read-back → `[]` 2; M33 non-array guard deleted **0**; coverage | **REFUTED** |
| AC-3 | M01 `50[0-9]` 3 (the 599 rows); M02 `500` 15; M14 pause before resend 14; M17 no 422 read-back 2; M18 422 read-back unchecked 1; M32 creation drops body 12 | FAILED-TO-REFUTE |
| AC-4 | M01 3; M02 15; M07/M08 deletion bound −1/+1 1/1; M11 no pause 7; M12 pause after 7 | FAILED-TO-REFUTE |
| AC-5 | M20 404 rule deleted 2; M21 404 resent 2 | FAILED-TO-REFUTE |
| AC-6 | M05/M06 creation bound −1/+1 2/2; M22 no last line 3; M23 no count 3; M24/M25 first line kept 2/1 | FAILED-TO-REFUTE |
| Title filter | M26 `keep=_every_record` 7 | FAILED-TO-REFUTE |
| AC-7 | M34 `forge_collaboration` direct `"create-issue"` 2 (literal row + site row); M35 `_create_change` direct `"create" + "-pr"` 1 (site row) | FAILED-TO-REFUTE |
| UB-1, UB-2 | `git diff origin/main...HEAD --name-only`: no `src/` path, no label-DELETE code touched; verify (tests) green | FAILED-TO-REFUTE |
| UB-3 | M03 `[45][0-9]{2}` 4; M19 422 branch on first answer 1; M27 every exit 1 resent 4 (both include `test_provisioning_runs_in_order[the-deletion-fails]`) | FAILED-TO-REFUTE |
| UB-4 | `test_forge_support.py` diff: only additions and the `typing` import line; `ephemeral.py` diff leaves `delete_leftover`, `sweep_leftovers`, `create_ephemeral` | FAILED-TO-REFUTE |
| UB-5 | name-only list: no `test/forge_gitlab/`, no `test_forge_gitlab_*`; forge-gitlab "50 passed" | FAILED-TO-REFUTE |
| Vacuity | step 3 | FAILED-TO-REFUTE |
| Red reason | step 4 | FAILED-TO-REFUTE |

## Refutation: AC-2 (step 5, coverage of the change)

No test executes the raise in `_read_back` (`test/forge/ephemeral.py`) that handles a read-back printing anything
but a JSON array of objects (`` `{command}`, reading {subject} back, printed no array of records ``). The function's
docstring assigns that raise to AC-2. Evidence:

- `run_tests.py --workers 1 <both files> -o "addopts=-ra --import-mode=importlib --cov=test/forge --cov-report=term-missing"`:
  the `ephemeral.py` row lists that raise's statement as Missing. It is the only Missing statement in the new code
  (the constants, `_answered`, `_server_error`, `_server_errors_spent`, the `delete_ephemeral` loop and the helper
  section).
- M33 deletes the guard: "89 passed".

The guard is the only check between `invocation.json()` and `keep(record=item)`. The forge job cannot reach it,
because GitHub's listings print arrays. Closing it takes one row in `test_forge_support.py`: a creation answered 5xx
whose read-back prints a JSON object, and one whose read-back prints a list holding a non-object, each raising
`ForgeCommandError` with nothing sent after the read-back.

## Surviving mutants that refute no claim

- M04 drops the `WRAPPER_API_FAILURE` exit test from `_answered`: "89 passed". Every row answers exit 1. No AC or UB
  states what a non-1 exit naming `HTTP 5xx` or `HTTP 404` must do, so the mutant satisfies AC-1 to AC-6 and UB-3 as
  written.
- M36 makes `forge_claim_race._fresh_issue` pass `title=ISSUE_BODY`: "89 passed". The AC-7 row checks the helper
  call, not its `title`. From reading the diff:
  - Each of the seven `create_issue` sites passes the same value it sends after `--title`.
  - `_quote_bearing_issue` passes `QUOTED_TITLE`, the text of its title file.
  - The four `create_pull_request` sites pass their former `--head/--base/--title/--body` values. M32 shows that the
    helper's creation order is pinned.

## 3. Vacuity

- The added lines of the test diff hold no skip, xfail, `importorskip`, deselect, `collect_ignore` or commented-out
  test. The only `pytest.mark` is `parametrize`.
- Three `assert` lines were removed (`forge_collaboration` title and number, `forge_framework_update_ask` state). Each
  returns with a new message.
- The checks of each replaced `_record` call (exit 0, a JSON object) survive in two places: the helper raises on a
  failed exit, and each site has a new `isinstance(..., dict)` assert.
- Every new row asserts the invocation timeline, the pauses, and the answer or the raise.

## 4. Red for the right reason

- `evidence/wave-1-red.txt`: "42 failed, 47 passed", with 42 `E   AssertionError` and no ImportError, collection
  error or SyntaxError. The T-1 rows fail on `_require`'s in-body assertion of the missing symbols, and the T-2 rows
  on the AST findings.
- The UB-3 deletion row passes red, as change.md § Tasks states.
- M00 independently regenerated the same 42 failures, all `AssertionError`.

## 5. Scope

`git diff origin/main...HEAD --name-only` names 18 paths:

- the seven files of the spec directory
- `docs/findings-ledger.md`
- `test/forge/ephemeral.py` and the seven `test/forge/forge_*.py` sites
- `test/test_forge_suite_layout.py` and `test/test_forge_support.py`

None is under `src/` or `test/forge_gitlab`.

## Tree restored

- Each mutant was written and restored from the original bytes, with a SHA-256 check (`restored=True` for all 37).
- The final paired run: "89 passed".
- `git diff --exit-code` exit 0, `git status --porcelain` empty, HEAD `d7c451bbb2b0`.
- `tmp/verify-215` deleted.

REFUTED AC-2
