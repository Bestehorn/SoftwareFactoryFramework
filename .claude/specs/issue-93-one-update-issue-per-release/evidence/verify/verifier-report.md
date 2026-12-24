# Verifier report: issue #93, PR 154

Graded: head 073e2c3e6f97c2116697a2c2c8635a5e18dbc5e8, through CI run 51536975747 and mutations in a detached
worktree at that SHA. Not graded: the uncommitted rework edits (11 files) that appeared in the issue worktree during
this run. The verifier neither wrote nor touched them.

## Claims

| Id | Claim | Command | Result | Capture |
|---|---|---|---|---|
| C-1 | The whole suite is green on the pushed head | `github_wrapper.py get-run`, `get-jobs 51536975747`, `ci grep` | REFUTED (F-1): conclusion `failure`; `forge` failed `5 failed, 34 passed`; verify lint, security, types and tests succeeded (`7005 passed`, `1055 passed`) | `full-suite.txt` |
| C-2 | AC-10.1/10.2 E2E on GitLab: five tests | `ci grep` of job 159276476802 | FAILED-TO-REFUTE: the five tests passed, `39 passed in 209.92s` | `full-suite.txt` |
| C-3 | AC-10.1/10.2 E2E on GitHub: five tests | `ci grep` of job 159276476491 | REFUTED (F-1): all five failed | `full-suite.txt` |
| C-4 | Wave 1 tests kill a mutant of each piece of new behaviour | `run_tests.py <paired module>` per mutant | FAILED-TO-REFUTE: 8 of 8 killed | `mutant-wave-1-*.txt` |
| C-5 | Wave 2 tests kill mutants of the update steps | `suite_semaphore.py run -- tmp/issue-93-mutants.py` → `run_tests.py src/payload/test/test_framework_update_issue.py -k <rows>` | FAILED-TO-REFUTE: 23 of 23 killed | `mutant-wave-2-*.txt` |
| C-6 | Wave 3 text oracles kill mutants of the texts | the same harness → `run_tests.py test/test_framework_update_issue_texts.py` | REFUTED (F-2): 7 of 8 killed; 3f survived the targeted rows (2 passed) and the whole module (20 passed) | `mutant-wave-3-*.txt` |
| C-7 | No vacuous or dodged test in the change | grep for skip, xfail, deselect, commented tests, `assert True`, `or True`; removed asserts; pytest config diff | FAILED-TO-REFUTE: no hit ("skip" hits are the word `skipped`) | (this report) |
| C-8 | Each red capture failed for the right reason | Read `evidence/red/wave-1..3.txt` | FAILED-TO-REFUTE: wave 1 had 31 assertion failures (argparse exit 2 read by the exit-code assertion, as tasks.md allows); wave 2 had 134, each "`framework_update_issue.py` is not a file"; wave 3 had 18 phrase assertions, with the UB-6 rows passing as planned | `evidence/red/wave-N.txt` |
| C-9 | Each AC/UB maps to a real test | grep of each test named in design.md "AC mapping" | FAILED-TO-REFUTE: each named test exists; existing tests are green in CI for UB-1..5 | (this report) |
| C-10 | Every new line is run by a test | `run_tests.py --coverage <paired modules>` on the restored tree | REFUTED (F-3) for AC-3.3 | `coverage-update-steps.txt`, `coverage-check-helpers.txt` |

Mutants, each killed by the rows named in its capture:
- Wave 1:
  - a: `issue list` keeps pull requests.
  - b: the GitHub `label create` read-back is dropped.
  - c: the GitLab `label create` read-back is dropped.
  - d: `directories` is dropped from `_invoke_together`.
  - e: `framework-release` is removed from `ORIGIN_RE`.
  - f: the `list-prs` head is sent without the owner.
  - g: `mr list` is sent without `source_branch`.
  - h: `release_tags` ignores listing order.
- Wave 2:
  - 2a: no lease.
  - 2b: `=` is accepted on the create push.
  - 2c: no hold read.
  - 2d: the claim comes before the claim check.
  - 2e: the waiting outcome records the target tag.
  - 2f: the waiting label is added after the retitle.
  - 2g: hold-check takes the lock.
  - 2h: no reconcile list.
  - 2i: the lowest issue is closed.
  - 2j: no release after a refused push.
  - 2k: no landed check.
  - 2l: the mode is read from the working tree.
  - 2m: only the exact tag is found.
  - 2n: take ignores a lower-numbered issue.
  - 2o: no skip.
  - 2p: the takeover always pushes the trunk tip.
  - 2q: the fence is fixed at three.
  - 2r: file runs without the lock.
  - 2s: the GitLab colour has no `#`.
  - 2t: the runner drops the test marker.
  - 2u: the claim check is inverted.
  - 2v: take ignores `off`.
  - 2w: take ignores the waiting label.
- Wave 3:
  - 3a: Kiro continue-work drops `file`.
  - 3b: the filing rule loses `framework-release`.
  - 3c: the update merge comes before hold-check.
  - 3d: SELECT may claim.
  - 3e: setup drops the labels step.
  - 3f: setup says "do not run" the labels step. **Survived.**
  - 3g: the map misnames the script.
  - 3h: the template drafts `framework-release`.

No capture shows a load error. Green after restore: the coverage runs on the restored tree end `249 passed` and
`186 passed`. Their exit 1 is only the `--cov-fail-under=80` gate on all of `src`.

## Findings

F-1. `src/payload/scripts/framework_update_issue.py` `Filing._create` and `Filing._open_update_issues`; test
`test/forge/forge_framework_update.py::test_two_filers_leave_one_open_issue`. This refutes AC-2.1, AC-10.1 and
AC-10.2 on github.com.
- Failing scenario: two clones run `file` for v2026.01.07 against one ephemeral repository. Each one's reconcile
  read of `issue list --state open --labels framework-update` misses the other's issue. Both exit 0 as
  "(created)" and neither closes its issue. The suite's own read of the same verb then answers `[]`.
- Evidence (CI run 51536975747, job 159276476491):
  - "Machine A: `file` exited 0: in-progress v2026.01.07: issue #8 (created)"
  - "Machine B: `file` exited 0: in-progress v2026.01.07: issue #9 (created)"
  - "AssertionError: the open issues labelled framework-update are [], not exactly one titled 'Framework update to
    v2026.01.07'"
  - "5 failed, 34 passed in 128.00s"
- Dependent failures, chained from the same list answer (DL-018):
  - `test_hold_stops_take`, `test_two_racing_claimers_one_holder` and `test_closed_issue_skips_tag` fail on the
    same assertion.
  - `test_forge_facts` fails with "refs/heads/framework-update-v2026.01.07 does not exist".
- GitHub contradicts the D4 oracle ("the list shows a created issue at once"); the GitLab job passes the same five.
- `test_reconcile_keeps_lowest_and_closes_only_own` cannot catch this: its FakeForge lists a created issue at once.

F-2. `test/test_framework_update_issue_texts.py::test_setup_copies_script_and_runs_labels`, through
`LABELS_SENTENCE = (REAL_TOKEN, LABELS_COMMAND)`. This refutes AC-9.1: the oracle passes without the behaviour.
- Failing scenario: `prompts/setup-claude.txt` Part 5.3 reads "Once a real token is pasted, do not run `python
  scripts/framework_update_issue.py labels`".
- The oracle passes: 2 targeted rows passed and 20 module tests passed. It requires a sentence that holds both
  phrases, but nothing in it says the step is run.
- Capture: `mutant-wave-3-3f-setup-do-not-run-labels.txt`.

F-3. `src/payload/scripts/framework_update_issue.py` `Taking._pushed`, the `except GitStepError` branch (a git push
that cannot start or times out is not accepted, which leads to release and not-taken). This refutes AC-3.3: no test
runs this code (design D6 step 8, "A push that is refused, fails or cannot run is not accepted").
- Paired-test coverage: 860 statements, 48 missed, this branch among them. AC-3.3 rows cover only `!`, `=` and a
  failing remote.
- The other 45 missed statements serve no stated criterion:
  - raise branches for malformed forge or git answers and timeouts;
  - the `__main__` guard;
  - `make_forge`, which runs on the script copy of `test_forge_choice_follows_delivery_host`, a path coverage counts
    under the copy.
- Wrapper and gate lines: `_issue_list.py`, `list_prs.py` and `gate_filing.py` 100%. The two `label.py` files miss
  only a re-raise of a non-404 read-back error. The missed lines of `mr.py` and `framework_update_check.py` predate the
  change.

## Tree restored

Each mutation was made in `tmp/issue-93-mutation` and restored with `git checkout --`; `git status --porcelain`
then printed nothing. The worktree was removed with `git worktree remove --force` (only ignored caches remained). In
the issue worktree, the verifier wrote only `evidence/verify/`.

Verdict: REFUTED F-1 F-2 F-3
