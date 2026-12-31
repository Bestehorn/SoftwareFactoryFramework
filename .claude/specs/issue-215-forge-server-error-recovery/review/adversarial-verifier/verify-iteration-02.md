# Verify iteration 02 (delta): issue #215 (tier S)

Subject: branch `issue-215-forge-server-error-recovery`, HEAD `f05f555bc49a` (pushed, = origin branch), PR #217. Delta
since iteration 01 (`d7c451b`): merge `e34e0f0` of origin/main `d507b71`, and `f05f555` (six rows of
`test_a_read_back_printing_no_array_of_records_raises`). `git diff --stat d7c451b HEAD -- test/forge` is empty; `change.md`
is unchanged; the `test/test_forge_support.py` diff is 57 insertions, no deletion. Every mutant ran
`python scripts/run_tests.py --workers 1 test/test_forge_support.py test/test_forge_suite_layout.py`; the raw captures
were read in `tmp/verify-215/` and deleted, the result lines are quoted here. Unmutated baseline: "97 passed".

## 1. Whole-suite verdict and E2E (CI run 52895580937)

- `wait-run`: `"status": "completed", "conclusion": "success"`; `get-run`: event `pull_request`, head_sha
  `f05f555bc49af3718ecf7568e14ff8b24db99907` = HEAD, base `d507b71` = origin/main.
- `get-jobs`: forge, forge-gitlab, e2e, installer-e2e (ubuntu, windows), verify (tests, types, security, lint), report:
  all `completed success`.
- `get-logs`: verify (tests) "10671 passed in 206.27s"; report "CHECK SUMMARY - 7 passed, 0 failed, 0 skipped";
  forge-gitlab "50 passed"; forge "57 passed in 593.96s". The forge job created and deleted
  `sff-test-20261231034128-…`, `…034247-…`, `…034714-…` and `…034926-…`, and `_fresh_issue` created issues #1 to #6
  through `create_issue`. No 5xx was answered in this run (no "answered a server error" line); the live 5xx path
  stays the one iteration 01 quoted from run 52886853262.

## Mutants

| Id | Mutation | Result | Failing rows and reason |
|---|---|---|---|
| M33 | delete the non-array guard in `_read_back` | 6 failed, 91 passed | the six new rows: 2 on the message assertion ("listed 7 records", "listed 2 records"), 1 "DID NOT RAISE ForgeCommandError" (a number answered as the record), 3 `AttributeError` in `_titled` |
| M37 | guard `all(` → `any(` | 10 failed, 87 passed | both `records-beside-a-text` rows (message assertion "listed 2 records"; `AttributeError: 'str' object has no attribute 'get'`), plus 8 rows whose read-back lists none (`any([])` raises) |
| M38 | guard raise → `return []` | 6 failed, 91 passed | all six "DID NOT RAISE ForgeCommandError": the scripted successful resend was answered |
| M39 | guard sends `read_back` once more, then raises | 6 failed, 91 passed | all six on `_assert_sent`: "Left contains one more item: _Sent(arguments=('list-prs', …" / "('issue', 'list', …" |
| M40 | message text `printed no array of records` → `printed an unreadable listing` | 6 failed, 91 passed | all six on the message assertion |
| M04 | `_answered` drops the `WRAPPER_API_FAILURE` exit test | 97 passed | survives |
| M36 | `forge_claim_race._fresh_issue` passes `title=ISSUE_BODY` | 97 passed | survives |
| M34 | `forge_collaboration.test_issue_and_reaction_records` sends `"create-issue"` through `wrapper.run` | 2 failed, 95 passed | `test_no_forge_module_spells_a_creation_command` ("forge_collaboration.py:108: holds the literal 'create-issue'"), the site row `…test_issue_and_reaction_records->create_issue` |
| M41 | `RELEASE_PROBE = "create-pr"` added to `forge_framework_release.py` (a module with no AC-7 site) | 1 failed, 96 passed | `test_no_forge_module_spells_a_creation_command` ("forge_framework_release.py:80: holds the literal 'create-pr'") |

## Claims

| Claim | Command | Result |
|---|---|---|
| Suite green on f05f555 | `wait-run`, `get-run`, `get-jobs`, `get-logs` 52895580937 | FAILED-TO-REFUTE |
| E2E (forge job) | forge job log, §1 | FAILED-TO-REFUTE |
| AC-2 (iteration 01's refutation) | M33, M37 killed; coverage below | FAILED-TO-REFUTE |
| New rows not vacuous | M38 (the raise), M39 (nothing sent after the read-back), M40 (the message), `_assert_paused` count 1 | FAILED-TO-REFUTE |
| AC-7 after the merge | layout-test diffs below; M34, M41 killed | FAILED-TO-REFUTE |
| M04, M36 refute no claim | below | FAILED-TO-REFUTE |
| AC-1, AC-3 to AC-6, UB-3, UB-4 | `ephemeral.py`, the sites and the rows iteration 01 killed its mutants with are byte-unchanged since `d7c451b`; CI green | FAILED-TO-REFUTE |
| UB-1, UB-2, UB-5 | `git diff origin/main...HEAD --name-only`: 20 paths, none under `src/` or `test/forge_gitlab`; forge-gitlab "50 passed" | FAILED-TO-REFUTE |
| Vacuity | step 3 | FAILED-TO-REFUTE |
| Red reason | step 4 | FAILED-TO-REFUTE |
| Coverage of the change | step 5 | FAILED-TO-REFUTE |

## AC-7 after the merge

- `git diff origin/main...HEAD -- test/test_forge_suite_layout.py` is additions only: the issue #215 docstring
  paragraph, `CREATION_COMMANDS` and the helper constants, `CreationSite` with the 11 `CREATION_SITES`, the AST
  functions, `test_no_forge_module_spells_a_creation_command` and `test_each_creation_site_calls_its_helper`. HEAD is
  origin/main's file plus exactly the AC-7 rows.
- `git diff d7c451b HEAD` of the same file adds origin/main's #103 content and replaces only the two #103 tests
  (`test_the_secret_reaches_one_step`, `test_the_report_judges_the_forge_job`); no AC-7 line differs.
- The literal row globs `forge_*.py` (`FORGE_MODULES`) over `test/forge/`; the merge added no module there (both diffs
  of `test/forge` empty). M41 shows it fires on a module outside the site list, M34 on a site.

## Surviving mutants that refute no claim

- M04: "97 passed", as in iteration 01. `change.md` is unchanged; no AC or UB states what a non-1 exit naming
  `HTTP 5xx` or `HTTP 404` must do, so the mutant satisfies AC-1 to AC-6 and UB-3 as written.
- M36: "97 passed", as in iteration 01. AC-7's test as change.md § Tests specifies it checks that each site calls its
  helper, which the site row pins (M34). `forge_claim_race.py` is unchanged since `d7c451b`: `_fresh_issue` passes
  `title=title`, the value it sends after `--title`, and that line ran live in the forge job (issues #1 to #6). The
  title only filters a read-back after a 5xx.

## 3. Vacuity

- `f05f555` adds no skip, xfail, `importorskip`, deselect, `collect_ignore` or commented-out test; its only
  `pytest.mark` is `parametrize`.
- Each new row asserts the raise (`pytest.raises(ForgeCommandError)`), the timeline (creation, then read-back after one
  pause), the pause count and the message phrase. M38, M39 and M40 each falsify one of them.
- The resend is scripted to succeed, so a guard that does not raise is observed (M38).

## 4. Red for the right reason

- The rows were added after the implementation, so M33 stands in for their red: 6 failed on 2 `AssertionError`,
  1 "DID NOT RAISE", 3 `AttributeError` raised inside the mutated `_titled`. No ImportError, collection error or
  SyntaxError.

## 5. Coverage of the change

- `run_tests.py --workers 1 <both files> -o "addopts=-ra --import-mode=importlib --cov=test/forge --cov-report=term-missing"`:
  "97 passed"; `ephemeral.py` 568 statements, 52 missed.
- No missed line lies in the hunks `git diff -U0 origin/main...HEAD -- test/forge/ephemeral.py` changes (from 143, 681,
  714, 733, 1161). The guard's raise, iteration 01's only missed new statement, now runs.
- The seven `forge_*.py` sites are 0% locally, as in iteration 01. They run in the forge job, and the AST rows check
  them.

## Tree restored

- Each mutant was written and then restored from its original bytes, with a SHA-256 check: `restored=True` for all 9.
- The coverage run after the last mutant: "97 passed".
- `git diff --stat` is empty; `git status --porcelain` lists only this report (untracked); HEAD is `f05f555`;
  `tmp/verify-215` is deleted.

Verdict: VERIFIED
