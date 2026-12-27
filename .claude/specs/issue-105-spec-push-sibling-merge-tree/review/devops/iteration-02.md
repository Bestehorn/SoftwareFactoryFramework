# DevOps / IaC review — design iteration 02, delta (issue #105)

## Iteration-01 findings

- DO-1 (B) — RESOLVED. design.md § D4 step 3: "**One open, `merge: steward`** … → no hold: the queue lands in enqueue
  order, defers a PR whose files overlap one in flight and returns a train conflict as `queue-conflict`, which
  `delivery.md` §3 step 4 sends to `code-merge-reviewer` (D0). Go on."; step 4 "**One open, `merge: direct` → it goes
  first.** Hold the batch push."; AC-3.5 opens "WHILE `delivery.merge` is `direct`", AC-3.6 adds "or `delivery.merge`
  is `steward` …".
- DO-2 (C) — RESOLVED. D4 step 4 "not merged" bullet: "the sibling may merge moments later, and this PR then meets the
  conflict at its own integration, through `code-merge-reviewer`."
- DO-3 (C) — RESOLVED. D4 step 1: "`<name>` being the sibling ref less its `origin/` prefix, the branch name the forge
  knows; `<ref>` keeps it."; D0 adds "both take the name without `origin/`".
- DO-4 (C) — RESOLVED. D0 first bullet: "`_judge_push` allows any push while `Phase` is no implementation phase
  (`hooklib.is_implementation_phase`: IMPLEMENT/VERIFY), before its CI-OUTAGE check …".
- DO-5 (C) — RESOLVED. D5.4 delivery §2 bullet: "with none it does (branch pipelines run by default, …), and on GitHub
  a CI workflow `on: push` without a branch filter does the same. Nobody waits for it."; Operability: "each issue adds
  one push at spec approval, which starts a pipeline only where the project's CI triggers admit it".
- DO-6 (C) — RESOLVED. Operability: "A revert is promoted when no issue is past spec approval: today's rebase-only
  Remote Sync cannot push such a branch again without a force push."
- DO-7 (C) — RESOLVED. design.md § Residuals: "On a host with git older than 2.38 every sibling test-merge is `error`;
  a git version check is beyond this ask."
- DO-8 (D) — RESOLVED. D1 item 5: "the spec rides the batch push (CI-OUTAGE MODE, or the push was refused: <reason>)".

## Delta check

Clean, one line each:

- Steward routing. `clients/common/docs/delivery.md` §3 step 4, exit 10 "returned, the reason printed (`queue-failed`,
  `queue-conflict`, …) … fix every cause in ONE pass (a conflict goes to `code-merge-reviewer`)": the D0/D4 claim holds.
  The deferral is strict, not a preference: `merge_steward.py` `_choose` skips a PR whose `_footprint` meets the stack's
  or the batch's ("deferred to the next batch — its files overlap the batch"), and a train merge conflict "drops that
  PR (`queue-conflict`)" (module docstring, step 3). A merge-tree conflict implies a shared non-exempt file (exempt
  files are `merge=union`, delivery §3), so the sibling pair is always deferred, never batched together. The GitLab
  `enqueue-pr`/`wait-landed` map to `merge_steward.py` too (`gitlab_wrapper.py` delivery verbs), so the claim holds on
  both forges.
- Reading `delivery.merge`. Orchestrator Discovery D3 and `/work-issue` Step 7's first bullet run
  `framework_settings.py get delivery.merge` (defaults `direct`, `session`), and Step 7 reads it before its Remote Sync
  bullet, the D4 call point; the Kiro orchestrator's D3 is the same. `framework_settings.py` `SCHEMA`
  `KEY_DELIVERY_MERGE` `default="direct"` and delivery §1 "Unset = `direct` + `session`", so with no
  `config/delivery.json` (this repository) the direct-mode hold applies.
- Direct-mode wait. `ci runs --sha` exists on both forges (`github_api/commands/ci_group.py` `CMD_CI_RUNS`,
  `gitlab_api/commands/_ci_contract.py` `OPTION_SHA`, full SHA, which `rev-parse '<ref>'` gives); `wait-run` exits 0/10/11
  (`github_api/commands/ci.py` `EXIT_WAIT_NOT_SUCCESS`, `EXIT_WAIT_TIMEOUT`), GitLab `pipeline wait <id>
  --timeout-seconds N` the same (`gitlab_api/commands/pipeline.py`); each call is bounded, Bash timeout 600000, and the
  run lookup is the one orchestrator PR step 6 uses today for the worker's own run. `get-pr` prints the whole pull
  request (`pulls.py` `cmd_get_pr`, `merged` included), GitLab `mr get` the merge request with its `state`;
  `list-prs --state` takes `open` (`list_prs.py` `LIST_STATES`), `mr list --state` takes `opened` (`mr.py` `MR_STATES`).
  No deadlock: a worker holds only for a PR already open, whose worker is past its own call point (5).
- GitLab/GitHub default-pipeline sentence. GitLab: branch pipelines "This pipeline runs by default. No configuration is
  required." (docs.gitlab.com/ci/pipelines/pipeline_types), and jobs with no rules run "in all cases except merge
  requests" (docs.gitlab.com/ci/jobs/job_rules); `templates/ci/gitlab-delivery.gitlab-ci.yml.template` sets no
  `workflow:` and is merged into the project's own jobs. GitHub: `push` "Runs your workflow when you push a commit or
  tag", for any branch without a `branches` filter (docs.github.com/en/actions/reference/workflows-and-actions/
  events-that-trigger-workflows). This repository's only workflow, `.github/workflows/ci.yml`, keeps
  `on.push.branches: [main]`, so its spec pushes start no run.
- Revert note. Today's Remote Sync step 2 ("Rebase it onto the freshly-fetched origin/<main>: git -C <target> rebase
  origin/<main>") is unconditional and PR step 3 pushes with `git -C <worktree> push -u origin <branch>`, so a rebased,
  already-pushed branch is a non-fast-forward: the note is accurate. Forward promotion needs no such note: D3 step 2
  decides by `rev-parse --verify --quiet 'refs/remotes/origin/<branch>'`, so a branch an older text left unpushed takes
  the rebase path.
- Infrastructure. No IaC, deploy job, workflow file or template in the diff (design.md § Files: "No code, template,
  hook or toolchain file is edited").

## New findings

None.

Verdict: READY
A=0 B=0 C=0 D=0
