# Verifier report: issue #101, change 9e52239..9b0d08a (PR #147)

Verdict: REFUTED

Refuted ids: R-1, R-2, C-1, C-2, C-3, C-4, C-5. Whole suite and forge jobs green. Every mutant was restored.

## Claims tested

| Id | Claim | Command (worktree, venv) | Result | Capture |
|---|---|---|---|---|
| S | Whole suite green on 9b0d08a | `wait-run 51222660857`, `get-jobs`, `ci grep` | FAILED-TO-REFUTE: `"conclusion": "success"`, 7/7 jobs success, `6151 passed`, `1055 passed` | full-suite.txt |
| W1a | claimer_of reads only a whole description (AC-1.5, UB-6) | `.search` for `.fullmatch` in both claim_label.py; run_tests claim_label + properties | FAILED-TO-REFUTE: `14 failed, 271 passed`, exit=1 | mutant-wave-1.txt |
| W1b | steward retires the claim label (AC-3.6) | DELETE line removed in both `issue_release_claim`; run_tests test_merge_steward.py | FAILED-TO-REFUTE: `3 failed, 126 passed`, exit=1 | mutant-wave-1b.txt |
| W1c | run_together stops started processes (AC-1.1 harness) | `_stop_processes(processes=[])`; run_tests both forge support suites | FAILED-TO-REFUTE: `4 failed, 63 passed`, exit=1 | mutant-wave-1c.txt |
| W2a | --force never takes over a label (AC-2.1), both condition sites | `and not args.force` at both `label.holder != claimer` sites; GitHub compat + fork parity | FAILED-TO-REFUTE: `8 failed, 605 passed` (start: `force-leaves-a-label-naming-no-claimer`) | mutant-wave-2.txt |
| R-1 | GitHub --force leaves ANOTHER claimer's label and the issue untouched (AC-2.1) | start site only: `and not (args.force and label.holder is not None)` | REFUTED: `613 passed`, exit=0 | mutant-wave-2b.txt |
| W2c | GitLab release keeps the other assignees (AC-3.3) | `_release_issue_step` sends `[UNASSIGN_ID]`; GitLab compat | FAILED-TO-REFUTE: `2 failed, 121 passed`, exit=1 | mutant-wave-2c.txt |
| R-2 | GitLab start exits 0 only when the re-read shows the claim label (AC-1.2, UB-3) | `_verify_claim_label` returns when `label is None`; GitLab compat | REFUTED: `123 passed`, exit=0 | mutant-wave-2d.txt |
| W3 | every release site names `--run-id` (AC-5.2) | `--run-id <run id>` removed from the ambiguous-issue release in work-issue.md | FAILED-TO-REFUTE: `2 failed, 188 passed`, exit=1 | mutant-wave-3.txt |
| W4 | the 4+4 forge race tests ran and passed (AC-1.1, P1) | `ci grep ... --job "^forge"` | FAILED-TO-REFUTE: each test line followed by `PASSED`; both jobs `34 passed` | ci-forge-jobs.txt |
| V | no vacuous or weakened test | diff scan for skip/xfail/importorskip/deselect/commented tests; removed asserts | FAILED-TO-REFUTE: no dodge added. The 2 asserts removed in `test_issue_start_refusals` were replaced by stricter ones (`written(fake=...) == expected` covers every write, not only PUTs). The removed fixture cases and verb-instruction rows are the ones requirements.md "Tests whose expectation changes" names. The 4 tests with no direct assert delegate to `check_form`, which W2c shows can fail | - |
| RR | red for the right reason | `red_for_right_reason.py evidence/red/wave-{1,2,3}.txt` | FAILED-TO-REFUTE: each prints `OK ... genuine assertion/property falsification`, exit=0 | - |
| G | green after restore | paired suites rerun | `1211 passed`, exit=0 | restored-green.txt |
| Cov | new lines run by the paired tests | `run_tests.py --coverage` over claim suites | claim_label.py 100% (both copies); see C-1 to C-5 | coverage-claim-verbs.txt |

## Findings

**R-1 (AC-2.1, GitHub).** The case `start-issue/exit-1/force-leaves-another-claimers-label` (and its nested twin) starts from `yours`: the issue already carries `in-progress` and the login. A start that ignores another claimer's label under `--force` therefore writes nothing there, and `_verify_claim` still exits 1 naming the holder (`HOLDER_NAMED` matches). The mutant survives. Take a different starting issue: `theirs` (another login assigned, `--force` given), or an issue whose label another claimer created but whose label and assignment it has not yet added. There the mutant POSTs the assignment and/or `in-progress` over a live claim, which is exactly what AC-2.1 forbids ("leave ... the issue's labels and its assignees untouched. GitHub's `--force` SHALL NOT change this"). No test catches it: the forge race tests pass no `--force`.

**R-2 (AC-1.2, UB-3, GitLab).** No GitLab case has the label present at the decision and absent on the re-read. GitHub has `exit-1/claim-label-not-on-re-read`; GitLab does not. A start that exits 0 with no claim label survives `test_gitlab_wrapper_compat.py`. Coverage agrees: the `label is None` branch of `_verify_claim_label` never runs.

**Coverage of new lines (coverage-claim-verbs.txt, per symbol):**
- C-1: in claim.py `resolve_claimer`, the `except argparse.ArgumentTypeError` branch for a given `--run-id` never runs (AC-1.5). The CLI cannot reach it, because argparse's `claimer_run` type rejects such a value first.
- C-2: claim.py `_read_claim_label`, the raise for a label payload that is not a JSON object (UB-6).
- C-3: claim.py `_retire_claim_label`, the re-raise of an error other than 404 (AC-3.1, UB-6). With that DELETE failing (403/500), release exiting 1 is untested.
- C-4: the same branch in issue.py `_retire_claim_label`, GitLab (AC-3.1, UB-6).
- C-5: issue.py `_integer_id`, the raise for a label read with no integer `id` (AC-3.1). The retire depends on that id.

Uncovered lines that the change did not add are out of scope (claim.py `_fetch_issue` and `_authenticated_login` raises, issue.py `_json_object`).

## Conduct and restoration

- In the W2a run, sed matched two sites (start and release). Its release failures therefore come from `args.force` being absent on the release namespace. R-1 is the clean start-site mutant.
- W2a was restored with `git checkout --`, which also wiped the conductor's uncommitted `json.dumps(obj=label.description)` line in claim.py `_holder_text`. I put it back with Edit, using the exact text from the diff in mutant-wave-2.txt. claim.py's diff is now that one line only.
- W1b: I restored both DELETE lines by Edit while the run was still going (its kill tests use the module imported at collection). The queued `git checkout` then found the file already equal to HEAD. `git diff -- src/payload/scripts/merge_steward.py` is empty.
- W1a and W1c were restored with `git checkout --`. Neither file had conductor edits.
- R-1, W2c, R-2 and W3 were each mutated and restored by Edit right after their run. The issue.py diff shows only the conductor's `_retire_hint` and `hint` edits. The work-issue.md ambiguous-issue release line matches HEAD again.
- `git status --porcelain` lists the conductor's uncommitted edits (design.md, decision-log.md, the clients/ texts, claim.py, issue.py, github_wrapper_fixtures.py, test_gitlab_wrapper_compat.py, findings-ledger.md), other reviewers' files (`evidence/ci/`, `review/*/verify-iteration-01.md`) and `evidence/verify/`. None of my mutations remains.
- The mutant runs used the worktree as it stood, conductor edits included. R-1 survives with the conductor's added `log=HOLDER_NAMED`. The CI verdict covers 9b0d08a only.

REFUTED R-1 R-2 C-1 C-2 C-3 C-4 C-5
