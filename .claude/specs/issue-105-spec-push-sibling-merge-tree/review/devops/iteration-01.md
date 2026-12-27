# DevOps / IaC review — design iteration 01 (issue #105)

Clean, one line each: this repository's CI (`.github/workflows/ci.yml` `on.push.branches: [main]`, so a spec push
starts no workflow; `test/` is in `pyproject.toml` `testpaths`, so the `verify` `tests` leg runs the new module). The
shipped GitHub templates (`github-deploy` pushes on `{{TRUNK}}` only, `github-merge-steward` has no push trigger,
`steward-wake` runs on `steward/train-` refs only). The spec push through the gates (`gate_merge_steward.py`
`trunk_push` refuses only a trunk destination; `gate_tdd.py` `_judge_push` allows in `Phase: FIX`). The CI-OUTAGE skip
against `templates/githooks/pre-push`. Merge integration against the steward (trains are `git merge --no-ff <head>`,
overlap is `pr_files`, so merge commits of `origin/<main>` on a PR head change neither). `SIBLING_MERGE:` is read by no
gate. No IaC, no deploy job, no infrastructure in the diff.

### DO-1 — Under `merge: steward` the D4 hold cannot see the sibling merged, and its "goes first" is not what lands
Severity: B
Location: design.md § D4 step 3; requirements.md § Requirement 3 AC-3.5, AC-3.6
Defect: A steward PR lands only after its own run is green, it is enqueued, and a train built from it runs CI
(`src/payload/scripts/merge_steward.py` module docstring, step 3: "ELIGIBLE (… PR CI green on its current head …)",
"Push the trains and start their CI"), so after a wait on the sibling's running PR run the `get-pr` read always finds
it not merged; the resolving branch ("merged → run Remote Sync again") is unreachable, and the branch taken, "this
worker goes first", is false: the steward takes "the queued PRs in enqueue order" and a PR "whose files overlap a PR in
flight waits for a later batch" (`clients/common/docs/delivery.md` §3), so the sibling, enqueued at its green, lands
first and this PR returns `queue-conflict` (§4) after the batch push was held for the sibling's remaining run time
(re-issued while 11, no cap).
Material-because: wrong-behaviour — under the steward the worker holds for a whole sibling run and then queues the
known conflict anyway, and the text names the opposite of the order the queue produces.
Proposed-edit: D4 step 3, replace its opening with "3. **One open.** Under `merge: steward` there is no hold: the queue
lands in enqueue order, defers a PR whose files overlap one in flight and returns a train conflict as `queue-conflict`,
which `delivery.md` §3 step 4 sends to `code-merge-reviewer`; go on to step 4. Under `merge: direct` it goes first:
hold the batch push. …"; in AC-3.5 replace "whose PR or MR is open" with "whose PR or MR is open, while `delivery.merge`
is `direct`".

### DO-2 — Under `merge: direct` the `get-pr` read races the sibling worker's own merge
Severity: C
Location: design.md § D4 step 3
Defect: The sibling's worker merges only after its own wait on that same run returns (orchestrator PR step 5 "merge
once approved and CI is green", step 6 the wait), and D4 reads `get-pr` the moment this worker's wait returns, so it
reads before that merge unless the sibling's worker acted first; "not merged → this worker goes first" is then
followed by the sibling merging and this PR conflicting with the trunk.
Proposed-edit: D4 step 3 "not merged" bullet, append "(under `merge: direct` the sibling may merge moments later; this
PR then meets the conflict at its own integration, through `code-merge-reviewer`)".

### DO-3 — The listed sibling name carries `origin/`, which the PR lookups do not take
Severity: C
Location: design.md § D3 step 3b.a; § D4 step 1
Defect: 3b.a lists `%(refname:short)` of `refs/remotes/origin/issue-*`, i.e. `origin/issue-<N>-<slug>`; `list-prs`
sends `head` as `<owner>:<branch>` (`github_api/commands/list_prs.py` `head_filter`, help "The head branch, without
its owner") and `mr list --source-branch` takes the bare branch, so a lookup with the listed name finds no PR and D4
step 2 "None open → … Go on" silently skips the reaction.
Proposed-edit: D4 step 1, add after the commands: "`<sibling branch>` is the listed ref less its `origin/` prefix;
`<ref>` keeps it."

### DO-4 — D0 misstates `_judge_push`
Severity: C
Location: design.md § D0, first bullet
Defect: `_judge_push` returns `lib.allow()` on `not lib.is_implementation_phase(phase)` before its CI-OUTAGE block, so
in `Phase: FIX` the gate never asks for a full-suite capture, and in an implementation phase it can block with no task
ticked (a red newest green capture, the outage check); only `templates/githooks/pre-push` runs the suite.
Proposed-edit: "`_judge_push` allows any push while `Phase` is no implementation phase (`hooklib.is_implementation_phase`:
IMPLEMENT/VERIFY), before its CI-OUTAGE check; at spec approval the run is in `Phase: FIX`, so the spec push passes the
gate. Under CI-OUTAGE MODE `templates/githooks/pre-push` would run the full suite: DL-008's skip avoids it."

### DO-5 — The GitLab default is a pipeline per spec push, and Operability says nothing runs differently
Severity: C
Location: design.md § D5.4 `clients/common/docs/delivery.md` §2 bullet; § Operability
Defect: GitLab branch pipelines "run by default. No configuration is required." (docs.gitlab.com/ci/pipelines/pipeline_types)
and `templates/ci/gitlab-delivery.gitlab-ci.yml.template` sets no `workflow:rules`, so a project as shipped runs one
full, unawaited pipeline per issue at spec approval (the template header names the gitlab.com compute quota); on
GitHub the same holds for a project CI workflow `on: push` with no branch filter (`templates/ci/` ships no project CI
workflow). The bullet says only "a per-project setting"; Operability says "no deployment or runtime component changes".
Proposed-edit: delivery §2 bullet, after "the project's `workflow:rules`": "; with none it does (branch pipelines run
by default), and on GitHub a CI workflow `on: push` without a branch filter does the same. Nobody waits for it."
Operability: "No deployment component changes; each issue adds one push at spec approval, which starts a pipeline only
where the project's CI triggers admit it (`delivery.md` §2)."

### DO-6 — A revert with issues past spec approval leaves branches today's texts cannot push
Severity: C
Location: design.md § Operability
Defect: After a revert, today's Remote Sync step 2 ("Rebase it onto the freshly-fetched origin/<main>") rebases a
branch the spec push already put on the remote, so PR step 3's `git -C <worktree> push -u origin <branch>` is a
non-fast-forward the texts can only resolve with a force push (`continuous-work.md` Exception 1).
Proposed-edit: Operability, append: "A revert is promoted when no issue is past spec approval: today's rebase-only
Remote Sync cannot push such a branch again without a force push."

### DO-7 — Residual: a host with git older than 2.38 records `error` at every sync
Severity: C
Location: design.md § D3 step 3b.c; § Residuals
Defect: `merge-tree --write-tree` needs git 2.38 or later (DL-006 evidence); no framework text names a minimum git
version (the setup prompts name only the 2.51 fetch-flag note), and `error` reaches only `resume_state.md` (3b.d)
while only a conflict reaches the issue (3b.e), so on such a host the test-merge never runs and nothing outside the
run state shows it.
Proposed-edit: § Residuals, add: "On a host with git older than 2.38 every sibling test-merge is `error`; a git
version check is beyond this ask."

### DO-8 — The spec-approved note has no wording for a refused push
Severity: D
Location: design.md § D1 item 5
Defect: Item 3 lets a refused spec push go on with the spec riding the batch push, but item 5 offers only "pushed" or
"the spec rides the batch push (CI-OUTAGE MODE)".
Proposed-edit: "… or "the spec rides the batch push (CI-OUTAGE MODE, or the push was refused: <reason>)"".

Verdict: NOT-READY
A=0 B=1 C=6 D=1
