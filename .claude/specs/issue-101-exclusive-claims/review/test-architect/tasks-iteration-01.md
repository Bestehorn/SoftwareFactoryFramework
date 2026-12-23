# Test architect — tasks review, iteration 01 (tasks.md b5cef28)

## Findings

### B1 — T12 leaves GitLab's legacy-claim refusal and the label naming no claimer untested
Severity: B
Location: tasks.md § Wave 2, T12
Defect: T12's start cases (acquire, re-claim, another holder, the three create errors) and `test_issue_start_refusals` (today: `closed`, `assigned-to-another-user`, `re-read-lacks-the-label`, `re-read-lacks-the-assignee`, with the label's exchanges added) hold no issue that carries the in-progress label or the token's user's assignment without a claim label, and no claim label whose description names no claimer; its release cases are "per each D4 row" without the "none" variants T9 has. A `start_issue` that never applies `carries_legacy_claim`, or that reads an unreadable description as no label, passes every T12 test, and T21's four forge tests reach neither case.
Material-because: AC-2.2 (the start verb, GitLab's `issue start` included, refuses a legacy claim and writes nothing) has no test that fails on GitLab, and the defect is today's code: `gitlab_api/commands/issue.py` `start_issue` refuses only a closed issue and a foreign assignee (`_refuse_foreign_assignee`), so it claims an issue carrying the in-progress label; the "names no claimer" clause of AC-2.1, AC-3.2 and AC-3.5 is likewise untested on GitLab.
Proposed-edit: in T12 replace "(acquire; re-claim; another holder;" with "(acquire; re-claim; another holder; a label naming no claimer; a legacy claim, the in-progress label alone and the token's user's assignment alone, each refused with no write;", and replace "`issue-release` per each D4 row (" with "`issue-release` per each D4 row and its \"none\" variants (".

## C and D

- C1 (T4): T4 pins `_invoke_together` only, and T5 pins GitLab's `run_together` "as `run` starts it", but no task pins that GitHub's `SubprocessWrapperRunner.run_together` starts `[sys.executable, "-X", <TEST_MARKER_OPTION>, PRODUCT_WRAPPER, *arguments]` in the runner's directory. The marker is what `github_wrapper.py` `_refuse_unless_ephemeral` reads to refuse a non-`sff-test-*` origin, and `test_every_wrapper_invocation_carries_the_marker` covers `run` only. Proposed-edit: append to T4 after "then raises `ForgeCommandError`": "; `SubprocessWrapperRunner.run_together` starts each argument list as `run` starts it (the interpreter, `-X` and the marker, `PRODUCT_WRAPPER`, in the runner's directory)".
- C2 (T9): both legacy cases carry the in-progress label: `exit-1/label-without-an-assignee` and the renamed `exit-1/legacy-claim-refused` (today's `yours`, the label and the login). A `carries_legacy_claim` that reads only the label passes, yet a GitHub release leaves exactly the login's assignment between its `issues/remove-label` and its `issues/remove-assignees` (D4), and that is the window D3's refusal closes. Proposed-edit: in T9 after "renamed `exit-1/legacy-claim-refused`," insert "your assignment without the in-progress label refused with no write,".
- C3 (T9): "exits 2 naming it" is not something a golden case can check. `GoldenCase` compares the exit code, standard output and the non-`GET` requests, `assert_outcome` adds "no request" for exit 2, and standard error is read only for `LogExpectation.withheld`. argparse's own message names the option. Proposed-edit: in T9 replace "exits 2 naming it" with "exits 2 and sends no request".
- C4 (T10): a plain release with no claim label resolves no claimer (D4), so "a start and a release given neither option claim and release" passes whatever default the release resolves, and UB-2's "two such callers on one host are one claimer" then rests on `resolve_claimer` alone. Proposed-edit: in T10 replace "a start and a release given neither option claim and release" with "a start given neither option creates the label with the literal description `host=<the fixed name> run=unnamed`, and a release given neither option, reading a claim label of that description, retires it and exits 0".
- D1 (T12): "`claim_check_cases` with the label" → "`claim_check_cases` with the label's read in every case and a case claimed by the claim label alone".

## Coverage

| Criterion | Test tasks | Status |
|---|---|---|
| AC-1.1 | T4, T5, T9, T12, T20, T21 (T22 in CI) | COVERED |
| AC-1.2 | T9, T12, T20, T21 | COVERED |
| AC-1.3 | T9, T12, T20, T21 | COVERED |
| AC-1.4 | T9, T12, T20, T21 | COVERED |
| AC-1.5 | T1, T2, T9, T10, T11, T12 | COVERED |
| AC-2.1 | T9, T12, T20, T21 | COVERED (GitLab label naming no claimer: B1) |
| AC-2.2 | T9 (GitHub only) | GAP (B1) |
| AC-3.1 | T9, T12, T20, T21 | COVERED |
| AC-3.2 | T9, T12, T20, T21 | COVERED (GitLab "none": B1) |
| AC-3.3 | T9, T12 | COVERED |
| AC-3.4 | T9, T12, T20, T21 | COVERED |
| AC-3.5 | T9, T12, T20, T21 | COVERED (GitLab "none": B1) |
| AC-3.6 | T1, T3 | COVERED |
| AC-4.1 | T9, T12, T20, T21 | COVERED |
| AC-5.1 | T15 | COVERED |
| AC-5.2 | T15 | COVERED |
| UB-1 | T9, T12 | COVERED |
| UB-2 | T10, T11, T12 | COVERED (C4) |
| UB-3 | T9, T12 | COVERED |
| UB-4 | T9, T12 | COVERED |
| UB-5 | T1, T3 | COVERED |
| UB-6 | T1, T2, T9, T12 | COVERED |
| P1 | T20, T21 | COVERED |
| P2 | T9, T12, T20, T21 | COVERED |
| P3 | T9, T12 | COVERED |
| P4 | T2 | COVERED |
| P5 | T9, T12 | COVERED |

The red mechanisms hold against their precedents. `_load_by_path` asserts `is_file()` before it loads (`test_github_api_comment_marker.py`, `test_forge_support.py`). `_require` is the `hasattr` precedent in both forge support suites. `exit_code_of` turns today's argparse exit 2 into the golden exit code. GitLab's fake raises `AssertionError` on an unscripted request, and `check_form` compares every request. Every TEST task's file is in its wave's capture: T9 runs through `test_github_wrapper_compat.py` and `test_github_wrapper_fork_parity.py`, the two consumers of `CASES`. Wave 4 is honest. `test_the_forge_path_collects_every_forge_test` compares the collection under `test/forge/pytest.ini` with the `ast`-found `test_` functions. `gitlab_module_problems` matches only the `tenant-scale#` project ids, so `plan#create-a-project-label` passes. The `forge` and `forge-gitlab` jobs of `.github/workflows/ci.yml` run on `pull_request` with no `if:`, and `report` needs both. The Coverage table of tasks.md matches every task's `Validates:`. COVERED 26, GAP 1.

Verdict: NOT-READY
A: 0 B: 1 C: 4 D: 1
