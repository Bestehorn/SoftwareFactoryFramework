# Refutation report: issue #78, tier S, wave 1

Worktree `.claude/worktrees/issue-78`, HEAD `c1cab137f838862cc8ac48ea433bbaf24908ade3`. Every local run went through
`python scripts/run_tests.py` (2 workers). P = `src/payload/test/test_github_wrapper_compat.py
test/test_github_wrapper_fork_parity.py test/test_wrapper_verb_instructions.py`. The captures are the outputs quoted here.

## Round 1 (c1cab137)

CI run 47416556498: `wait-run` printed `{"status": "completed", "conclusion": "success"}` and exited 0, all 7 jobs
`completed success`, and its `head_sha` c1cab137 equals the worktree HEAD.

| # | Claim | Command / mutation | Result |
|---|---|---|---|
| 1 | Whole suite green on the SHA | `wait-run` / `get-jobs 47416556498` | FAILED-TO-REFUTE |
| 2 | P green before mutation | `run_tests.py --coverage` P | 607 passed |
| 3 | T4 tests need T4 (AC-2, AC-5) | `ci.py actions.py` from `main`; P | 5 failed. FAILED-TO-REFUTE |
| 4 | T5 tests need T5 (AC-3, AC-4) | `claim.py _common.py families/issues.py` from `main`; P | 5 failed. FAILED-TO-REFUTE |
| 5 | T6 tests need T6 (AC-1) | the 6 T6 files from `main` | 28 failed. FAILED-TO-REFUTE |
| 6 | T7 tests need T7 (AC-1) | the 9 T7 files from `main` | 41 failed. FAILED-TO-REFUTE |
| 7 | One site per task | `work-issue.md`, `docs/ci-capacity-ladder.md` from `main` | 8 failed. FAILED-TO-REFUTE |
| 8 | AC-2 refusal and other jobs printed, AC-3 verdict from the `DELETE` | K2, K3, K7 | 4 failed. FAILED-TO-REFUTE |
| 9 | AC-2: exit 1 on `failure`/`cancelled`/`timed_out` with no failed job | S1 `RED_RUN_CONCLUSIONS = (RUN_CONCLUSION_STARTUP_FAILURE,)` | 607 passed. REFUTED AC-2 |
| 10 | AC-3's new lines exercised | `claim.py` 332 (non-list guard) missing; S2 removes the guard | 607 passed. REFUTED AC-3 |
| 11 | AC-1.9: wrapper first, a CLI only where allowed | S3 old housekeeping order, no condition | 607 passed. REFUTED AC-1.9 |
| 12 | No vacuous test | Grep skip/xfail/deselect, read the rows | none. FAILED-TO-REFUTE |
| 13 | Red for the right reason | `evidence/red/wave-1.txt` | 79 failed, only `AssertionError` or the fake host's `pytest.fail`. FAILED-TO-REFUTE |
| 14 | AC-1 names only existing verbs and records | Grep the product wrappers | all exist. FAILED-TO-REFUTE |
| 15 | UB-1..UB-3 | CI `verify (tests)`; `git diff --stat main...HEAD` | no toolchain file. FAILED-TO-REFUTE |

Edge cases without a refutation: a failed job lacking `id`/`name` (`KeyError`, as in `get-jobs`' `_job_line`); a jobs
payload that is not an object (`_json_object`, exit 1); a failing log download (`GitHubAPIError`, caught by
`_print_job_logs`); a 404 from the remove-label `DELETE` when the label goes between the read and the `DELETE`
(`release-issue` exits 1 before unassigning; AC-3 sets no outcome for this race). The round-1 verdict refuted AC-1.9,
AC-2 and AC-3.

## Delta verification (rework 1)

Tree: HEAD c1cab137 plus the uncommitted rework (`github_wrapper_fixtures.py`, `test_wrapper_verb_instructions.py`,
the decision log and the ledger). `git diff --stat HEAD -- src/payload/scripts clients prompts templates` printed
nothing before and after. No CI run exists for the rework. CI 47416556498 on c1cab137 covers the unchanged product
code, and the run on the pushed SHA is the whole-suite verdict for the new tests.

| # | Claim | Command / mutation | Result |
|---|---|---|---|
| D1 | P green on the rework | P; `-v -k` on the new ids | 624 passed (607 + 17 new items, each listed PASSED). FAILED-TO-REFUTE |
| D2 | AC-2 closed | S1 alone in `ci.py`; compat + fork parity | 3 failed, 540 passed: `get-logs/exit-1/{failure,cancelled,timed-out}-run-without-a-failed-job`, each `exit code 0, the golden is 1; stdout ''`. FAILED-TO-REFUTE |
| D3 | AC-3 closed | S2 alone in `claim.py`; compat + fork parity | 2 failed, 541 passed: `release-issue/` and `issue/release/exit-1/label-delete-not-a-list`, `exit code 0, the golden is 1`, stdout a verdict with `"labels": []`. FAILED-TO-REFUTE |
| D4 | AC-1.9 closed, both clients | S3 (old order, no condition) in the Claude `.md` and the Kiro JSON prompt; phrase file | 12 failed (every new row), 69 passed (the older rows still pass, as in round 1). FAILED-TO-REFUTE |
| D5 | The order test catches order alone | S3 with the conditions kept | 8 failed (the 8 order rows), the 4 condition rows passed. FAILED-TO-REFUTE |
| D6 | The condition test catches the condition alone | conditions removed, order kept | 4 failed (the 4 condition rows), the 8 order rows passed. FAILED-TO-REFUTE |
| D7 | No vacuity | Grep skip/skipif/xfail/importorskip/deselect/commented-out `def test_`/`assert` in the 3 test files; read `assert_outcome`, `assert_log` | none. Each new case asserts exit code, stdout, the non-`GET` writes, and one log record matching every refusal pattern (compat calls `assert_log` after `assert_outcome`); `c_only` drops it from fork parity only. FAILED-TO-REFUTE |
| D8 | Coverage of the change | `--coverage --cov-report=term-missing` P | 624 passed; `claim.py` missing 135, 165; `ci.py` 200, 352-353, 420-421. `git blame` gives f3693272 for each, none from c1cab137; 332 is now covered. FAILED-TO-REFUTE |
| D9 | Nothing regressed | the other fixture loaders `test_forge_suite_layout`, `test_github_api_call_properties`, `test_github_wrapper_contract`, `test_github_api_actions`, `test_github_api_issues`, `test_github_wrapper_marker`; `ruff check` and `ruff format --check` on the 2 changed files | 110 passed; `All checks passed!`, `2 files already formatted`. FAILED-TO-REFUTE |

Each `RED_RUN_CONCLUSIONS` member (`FAILED_JOB_CONCLUSIONS = ("failure", "cancelled", "timed_out")` and
`startup_failure`) now has its own case. The rework has no `evidence/red/` capture because its tests were written
after the code. D2 to D6 are its falsification, and every failure there is an `AssertionError` on the behaviour.
The ledger row on the steward docstring now names only `record-landing`, which matches round 1's observation.

Tree: I restored each mutant with `git checkout -- <file>` on the product file only (`ci.py`, `claim.py`, the two
housekeeping files). After each restore `git diff --stat HEAD -- src/payload/scripts clients` printed nothing. I never
touched the rework files. The restored tree gave 624 passed, and nothing of mine remains in `tmp/`. The final porcelain
shows the 4 rework files (`M`), `?? evidence/green/rework-1.txt`, `?? evidence/regress/` and `?? evidence/verify/`,
plus `?? review/spec-review-agent/verify-01.md`, which another writer created during this run; I did not touch it.

VERIFIED
