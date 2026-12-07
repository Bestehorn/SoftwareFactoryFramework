# Refutation report — issue #79, `call` refuses the destructive class

Commit `9d184ddd15372ba658e93fdeae99248a1158dac3` on `issue-79-call-destructive-gate`, not pushed. As dispatched, each run's
outcome is quoted in this report and no other capture file was written. Local runs: `python scripts/run_tests.py
<named files>` in the worktree, two workers.

## Claims tested

| # | Claim | Command or mutation | Result | Capture |
|---|---|---|---|---|
| 1 | Whole suite green on the pushed SHA | `github_wrapper.py call actions/list-workflow-runs-for-repo --query head_sha=9d184dd…`; `git ls-remote origin issue-79-call-destructive-gate` | PENDING: no CI run exists; full suite not run locally (dispatch) | `[]`; ls-remote empty |
| 2 | AC-1.1, AC-1.3: the table is complete | drop `repos/delete-webhook` (GitHub) and `create.OP_DELETE_A_TAG` (GitLab) | FAILED-TO-REFUTE | 6 failed: `class_record_is_refused`, `table_is_the_class`, `every_match_is_refused_or_allowed` on each forge |
| 3 | AC-1.2 gated members; UB-2 | drop `archived` from `repos/update`; GitLab `plan#update-an-issue` members emptied | FAILED-TO-REFUTE | 12 failed (destructive suites); 7 failed in `test_gitlab_api_call.py`, `put-json-body` (UB-2) among them |
| 4 | AC-1.4, AC-3.2 refusals | `marker_exception` returns `True` (both) | FAILED-TO-REFUTE | 12 failed |
| 5 | AC-1.4, UB-3 sends (teardown and sweep argv) | `marker_exception` returns `False` (both) | FAILED-TO-REFUTE | 7 failed |
| 6 | AC-1.4: GitHub judges `repo`; GitLab refuses a numeric `id` | judge `owner`; accept a digit `id` | FAILED-TO-REFUTE | 5 failed (4 GitHub sends, GitLab `numeric-id`) |
| 7 | AC-1.4, AC-3.2: a GitLab class record not under the root is refused | delete `takes_project(path=operation.path)` from GitLab `marker_exception` | **REFUTED** | 107 passed (`test_gitlab_api_call_destructive.py`, `test_gitlab_wrapper_marker.py`) |
| 8 | D2 placement, GitLab | `refuse_destructive` after `check_parameters` | FAILED-TO-REFUTE | 3 failed (the `--query` member cases) |
| 9 | AC-2.1 through D2 placement, GitHub | `refuse_destructive` after `check_call` | **REFUTED** | 168 passed (GitHub destructive, call, git, call properties, contract, marker suites) |
| 10 | AC-2.2: the message holds no value | call values appended to the message (both) | FAILED-TO-REFUTE | 3 failed: all three properties, on their first examples |
| 11 | D3, UB-4: one marker definition, read by the entry guard | `marker_set()` returns `False` in both `_common.py` | FAILED-TO-REFUTE | 73 failed, both marker suites included |
| 12 | AC-5.2: the map names each forge's class | both map sentences removed | FAILED-TO-REFUTE | 2 failed: `test_the_map_names_the_class_call_refuses`, `test_the_map_names_the_destructive_class` |
| 13 | Restored tree is green | the nine red-run files, both marker suites, both forge-support suites at HEAD | FAILED-TO-REFUTE | 461 passed, exit 0 |
| 14 | UB-1, UB-5, map cap | both compat suites, `test_gitlab_api_properties.py`, `test_github_wrapper_coverage.py`, `test_instruction_corpus_budget.py` | FAILED-TO-REFUTE | 386 passed, exit 0 |
| 15 | No bypass through `call` (real `main`, fake hosts) | 19 disposable probe cases (below) | FAILED-TO-REFUTE | 19 passed |
| 16 | No vacuous test | diff scan; every new test read | FAILED-TO-REFUTE | no match |
| 17 | Red for the right reason | `evidence/red/wave-1.txt` read whole | FAILED-TO-REFUTE | 74 failed, 254 passed |
| 18 | UB-3: teardown and sweep unchanged | `git diff --stat origin/main...HEAD`; `_deletion_arguments` in `test/forge*/ephemeral.py` | FAILED-TO-REFUTE | neither file in the diff; argv shapes are the tested ones |

## Refuted

**AC-3.2 (with AC-1.4's second sentence), GitLab.** The test case `test_the_marker_refuses_a_class_call_whose_target_is_not_ephemeral[record-not-under-the-root]`
passes `--path id=7`. `is_ephemeral_project` refuses that value on its own, so the case still passes when the
`takes_project` conjunct is deleted (row 7). Under that mutant, with the marker set, `call
tenant-scale#transfer-a-project-to-a-group --path id=bestehorn-sff-test/sff-test-x --path
project_id=bestehorn-sff-test/sff-test-x` sends `POST
…/groups/bestehorn-sff-test%2Fsff-test-x/projects/bestehorn-sff-test%2Fsff-test-x` and exits 0. HEAD refuses the same
call. A case whose `id` is an `sff-test-*` path kills the mutant.

**AC-2.1 (the step design D2 adds, placed before `check_call`), GitHub.** No GitHub test sends a class call with a
second fault, such as an undocumented name. Moving `refuse_destructive` after `check_call` therefore leaves every GitHub
suite green (row 9). D2's claim that a class call "is refused as the class whatever else it gets wrong" has no GitHub
test. GitLab's placement is pinned by the `--query` member cases (row 8).

## Bypass probes at HEAD

The probe lived in the gitignored `tmp/probe/` and is deleted.

GitHub:
- A second `--path repo=` is judged and sent by its last value. With `SoftwareFactoryFramework` last, the call is
  refused. With `sff-test-y` last, the only request is the DELETE of `sff-test-y`.
- `repo=sff-test-x/../SoftwareFactoryFramework` is sent as the one encoded segment
  `sff-test-x%2F..%2FSoftwareFactoryFramework`.
- `graphql/transferIssue` is refused under the marker, by `GATED_OPERATIONS`.
- `-f labels[]=bug` and `-f Labels=bug` are refused by `check_call`. `--input` is refused by `refuse_raw_body`.
- `repos/update -f visibility=public` on the product repository is refused under the marker, by the class.

GitLab:
- `transfer-a-project-to-a-group` with an `sff-test-*` group `id` is refused.
- A second `--path id=` is judged and sent by its last value.
- An `id` with a pre-encoded `%2F` is refused.
- `--endpoint 'DELETE /projects/:id'` is refused by the class. `--route-prefix` is refused by `registry.route`.
- `-f labels[]=bug` and `--query labels[]=bug` are refused as `["labels"]`. `--input` is refused.
- `update-a-project -f visibility=public` on another project is refused under the marker.

GraphQL: neither `graphql_only.py` declares a class record. GitHub declares 25 names, and `transferIssue` among them is
gated. GitLab's `workItemUpdate` changes labels only through `addLabelIds` and `removeLabelIds`
(`docs/api-reference/gitlab/graphql/input-objects.md`).

## Vacuity, red capture, coverage

- **Vacuity.** I grepped the added lines of `git diff origin/main...HEAD -U0` over the tests and config for skip, xfail,
  `importorskip`, deselect, `collect_ignore`, `addopts`, `--ignore` and commented-out `def test_`: no match. Each new
  test ends in an assertion, or in `fx.run_product_case` / `refused_messages`, which assert the exit code, the output
  and the requests.
- **Red capture.** Every failure is an `AssertionError`, or the fake GitHub host's `pytest.fail("… has no route for
  …")`, which fires when a class request was sent. There is no collection, import or attribute error. By design
  (tasks.md), the T3 and T4 rows, AC-1.4's sent cases and AC-4.1's synthetic cases pass on the base.
- **Coverage of the change.** Mutants 2 to 12 killed every changed implementation line except the two refuted ones.
  The T17 and T18 family docstrings have no test by design (F.2).

## Tree

Every mutation was restored with `git -C <worktree> checkout -- <file>`. `git status --porcelain --untracked-files=no`
printed nothing at HEAD 9d184dd before row 13's run. The probe and the logs are removed from `tmp/`. The untracked
`review/*/verify-01.md` files (six review lanes) are other agents' files and were not touched.

REFUTED AC-3.2 AC-2.1
