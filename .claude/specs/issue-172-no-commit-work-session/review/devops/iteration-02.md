# DevOps / IaC review — issue #172 design, iteration 02 (delta)

Lane: devops. Subject: `git diff 4090b8c bb1b689` of `requirements.md` and `design.md`, with DL-013 and DL-016.
There is no CDK, IAM or deploy surface in this change. The runtime surface is the CI wait of the head, the lock
rule and the two forge end-to-end modules. Sources fetched 2027-01-01.

## Iteration-01 B findings

| Id | Status | Evidence |
|---|---|---|
| B1 | FIXED | design.md § C5, work-issue Step 2: "Where `.locks/issue-<X>.lock` exists, whatever its owner's state, the session stops with X as `not started: locked (<lock path>)`". § orchestrator SELECT: "Its steps 1 and 3 skip an issue whose `.locks/issue-<N>.lock` exists, whatever its owner's state". AC-5.5: "no issue whose local lock exists is taken". DL-016 rejects my `Phase: DONE` edit on sound grounds: a loop run is not DONE after its first issue (§ orchestrator PR step 6, "a loop marks X `pull request open` ... and continues at refresh → LOAD_ISSUES"). |
| B2 | FIXED | The material half is closed: no end state is asserted over a run that was never awaited. § C5 CI bullet: "The runs are listed again after the last wait, and a run a new listing adds is awaited the same way". § Step 8: "Every run of the last listing green". AC-5.2: "a listing taken after the last wait". A `pull_request` run that is missing from the first listing is caught by the second. GitLab `mr checks <iid>` covers merged results pipelines (DL-013). One correction to my own iteration-01 edit: its premise that DOCUMENT follows `create-pr` was wrong. `work-issue.md` Step 6 and the orchestrator's DOCUMENT write `evidence/REPORT.md` "before the push". So "and `evidence/REPORT.md` is written" adds no delay (D2). The gap that remains is C6. |

## End-to-end design checks (no finding)

- **The second clone is under the session workspace.** E2E step 2 places it "under the session workspace (the
  fixture clone's parent, as `forge_framework_update.py` `_machine` places its machines)". `_machine` builds
  `workspace / spec.directory`. The workspace is `tempfile.mkdtemp` (`test/forge/conftest.py`,
  `test/forge_gitlab/conftest.py`). Both `provision` fixtures run `remove_tree(workspace)` in their `finally`, so the
  second clone and its `.git/sff-forge-token` go with it. No token is left on the host.
- **`install_mode.py` runs through `_invoke_together`.** `test/forge/ephemeral.py` `_invoke_together` runs Popen with
  `cwd` and `SUBPROCESS_TIMEOUT_SECONDS`. `install_mode.py` `main` passes `root=Path.cwd()`, and `_command_set` →
  `record_mode` is a local file write. GitLab precedent: `forge_framework_update.py` `_run_steps`.
- **The GitHub creations go through the helpers.** `create_issue` and `create_pull_request` use
  `_create_recovering`. A refusal raises `_failure` → `ForgeCommandError` ("the product wrapper exited {rc}:
  {stderr}"), so exit 2 (`EXIT_REFUSED`) can be asserted. `test_no_forge_module_spells_a_creation_command` forbids
  the literals, so the helpers are the only route.
- **The GitLab creations go through `run`**, as in `forge_claim_race`, `forge_request_forms` and `forge_subcommands`.
  `gitlab_module_problems` has no creation-literal rule. `GitLabNoCommitRefusedError` maps to
  `EXIT_PROJECT_REFUSED = 2`. `prepare_clone` needs the token string, which `read_test_token` supplies.
- **The existing jobs collect both modules.** `test/forge*/pytest.ini` has `python_files = forge_*.py`. `ci.yml`
  jobs `forge` and `forge-gitlab` run `run_tests.py --workers 1` on the two directories. The only `test/` entry in
  `config/toolchain.json` is `test/test_instruction_corpus_budget.py`. No step needs a person (`always-test-e2e.md`).

## Cross-lane: GitLab listing after a fix push

I concur with best-practice iteration-02 B3 and do not count it again. Push events create pipelines asynchronously
(runbooks.gitlab.com/ci/pipeline-creation, `CreatePipelineWorker`), and `mr.py` `checks_mr` has no SHA filter. So
after the fix push, the newest pipeline of the `ref` is still the old head's red one. Their edit is the right one. A
"`sha` is the head" filter would drop every merged results pipeline, which runs on "a temporary merged commit"
(docs.gitlab.com/ci/pipelines/merged_results_pipelines).

## New findings

### C5 — The lock-stop row names no way to free the lock
Severity: C
Location: design.md § C5 work-issue Step 2; § orchestrator SELECT; § Residuals, the "After the end state" bullet
Defect: In a no-commit install, any existing lock keeps its issue out of the run for good. This includes a crashed
run's lock and the lock of an issue whose pull request was merged or closed. The stop row `not started: locked (<lock
path>)` names the lock but no remedy. SELECT's skip writes no row, because the SESSION verdict gives `not started` only
for a named issue (`issue-work-orchestrator.md`, "The SESSION verdict"). Nothing frees the lock:
"whatever its owner's state" disables the stale reclaim (`run-identity.md` §1, the three-part conjunction), and "a
lock another run owns is never removed" (orchestrator, "Run registry & locks"). The Residual names "the kept
worktree" but not the lock. A crashed run is still recoverable, because `/continue-work` Step 5 resumes it and
re-acquires the run's own lock. That path is unchanged, which is why this is C.
Proposed-edit: restate the row as `not started: locked (<lock path>): /continue-work resumes an unfinished run; after
its pull request is merged or closed the operator removes the lock`. In the Residual, restate "no step that removes
the kept worktree" as "no step that removes the kept worktree and its local lock".

### C6 — Residual: two back-to-back empty listings give a false `blocked: no CI run on the head`
Severity: C
Location: design.md § C5 CI bullet, the "Only a second empty listing" sub-bullet; requirements.md AC-5.3
Defect: When the first listing is empty, no wait precedes the second. The two listings can therefore run seconds
apart, while the `pull_request` run or the GitLab pipeline is still being created. The product already allows for
that delay: `merge_steward.py` `_train_states` treats a `missing` run as pending within `dispatch_grace_minutes`
(default 10, `framework_settings.py`). The GitLab runbook above describes asynchronous creation. The wrapper has no
wait-for-a-run verb: `ci runs` takes only `--workflow`, `--status` and `--limit`, and `wait-run` needs a run id
(`github_api/commands/ci.py`). DL-013 considered a grace period and did not take it. The result is a false stop,
not a false success: the `AWAITING_USER` line names the pull request, and `/continue-work` lists again. Adding a
bounded wait would be a new mechanism, which the scope freeze bars.
Proposed-edit: add to Residuals: "An empty first listing is followed at once by the second, so a run GitHub or GitLab
has not yet created reads as `blocked: no CI run on the head` → ledger."

### D1 — The close-session row has no pull request after a disclosure stop
Severity: D
Location: design.md § `close-session.md`, Step 6
Defect: the close-out now keeps the worktree "a disclosure stop included", but that stop opens no pull request, so the
row ✅ `kept for open PR #<n>` has no number to fill in.
Proposed-edit: "its row is ✅ `kept for open PR #<n>`, or ✅ `kept: disclosure stop, no pull request` after a
disclosure stop".

### D2 — "and `evidence/REPORT.md` is written" orders nothing
Severity: D
Location: design.md § C5 CI bullet; requirements.md AC-5.1
Defect: DOCUMENT writes `evidence/REPORT.md` before the push (`work-issue.md` Step 6). So the clause adds no
condition to "after the pull request is open". It comes from my own iteration-01 edit.
Proposed-edit: drop "and `evidence/REPORT.md` is written" from both, or leave it.

Verdict: READY
