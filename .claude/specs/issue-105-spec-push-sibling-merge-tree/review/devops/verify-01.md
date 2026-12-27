# DevOps / IaC review — VERIFY 01, implemented diff 48c7035..1815bf6 (issue #105)

Scope: what the implemented texts do to CI, deployment and operation. The diff touches `clients/`, `prompts/`,
`docs/design/`, `test/` and the spec only: no workflow, template, hook, script or IaC file (`git diff --stat
48c7035..HEAD`). No infrastructure is changed.

## Checks (clean, one line each)

- GitHub, branch push without a PR. `.github/workflows/ci.yml` `on:` is `push.branches: [main]`, `pull_request`,
  `workflow_dispatch`, so a spec push here starts no run. Of the shipped templates, `github-merge-steward.yml.template`
  triggers only on `workflow_dispatch` and `schedule` ("Never add a `pull_request`, `pull_request_target` or `push`
  trigger"), the `steward-wake` job runs only when `startsWith(github.ref_name, 'steward/train-')`, and
  `github-deploy.yml.template` takes `push.branches: ["{{TRUNK}}"]`. None fires for `issue-*`. A project's own CI
  workflow is project-owned, and delivery §2's "a workflow whose `on: push` filters admit the branch does the same"
  states exactly that.
- GitLab, branch push without an MR. In `gitlab-delivery.gitlab-ci.yml.template`, `merge-steward` is `when: never` off
  the default branch, `steward-wake` runs only on `steward/train-`, and `delivery-verdict` runs only on the default
  branch. The template sets no `workflow:`. So on an issue branch only the project's own jobs run, in a branch pipeline
  by default, and delivery §2's `workflow:rules` sentence and the Operability cost statement match what ships.
- "No CI wait." Every spec-push section (Claude and Kiro FIX "SPEC PUSH", `/work-issue` Step 5, both auto-work spec
  bullets) says no run is looked up or awaited. The batch push and its wait are unchanged: PR step 3 "**Push ONCE.**"
  and step 6, and `/work-issue` Step 7. setup-kiro 8.25 Core rule and setup-claude Part 8.2 say the batch push is the
  push whose run must pass. That matches `ci-owns-the-test-suite.md` "The spec push is the one exception".
- Local gates on the spec push. `templates/githooks/pre-push` runs `pre-commit run --hook-stage pre-push --all-files`
  and exits 0 when no outage marker exists. `gate_tdd.py` `_judge_push` allows the push when
  `not lib.is_implementation_phase(phase)`. In `gate_merge_steward.py`, `trunk_push` reads quoted tokens back through
  `mask_quotes`, so `push -u origin '<branch>'` resolves to the issue branch, and `CLI_MERGE_RE` matches only
  `gh pr merge` / `glab mr merge`, so `git merge --no-edit origin/<main>` is not refused. `templates/githooks/` holds
  only `pre-commit` and `pre-push`, so no hook judges the merge commit's message.
- Outage probe. `ci_outage_mode.py` `do_status(quiet=True)` returns 1 when no marker exists and 0 when one does, and
  exits with a message outside a repository. The texts push only on exit 1 (DL-011), so a broken probe never starts
  the pre-push full suite.
- Merge, not rebase, after the first push. I searched for `rebase` across `clients/`, `prompts/`, `templates/` and
  `docs/design/`. Every place that describes a Remote Sync rebases only before the first push, and once the branch is
  pushed merges with `merge --no-edit origin/<main>` and never force-pushes. Those places are both Remote Sync step 2
  blocks, both discipline B paragraphs, both PR step 1s, `/work-issue` Steps 6 and 7, both auto-work NN4s, the
  `/issues-work` lifecycle, setup-claude 13.3 and the design doc's PR line and Remote Sync bullet. `templates/` has no
  hit. Two kinds of hit remain and are out of scope: setup-kiro 9.4 Step B and 9.6 (a person's git workflow that
  rebases onto `origin/<current-branch>`, UB-4), and the operation list in `code-merge-reviewer`. One stale doc phrase
  is DO-V1.
- Landing a branch with merge commits. The steward builds each train with `git merge --no-ff <head>` and
  fast-forwards the trunk (`merge_steward.py` module docstring, step 3). `merge-pr --method` defaults to `merge`
  (`github_api/commands/pulls.py` `MERGE_METHOD_MERGE`). Neither assumes linear history, so merge commits from Remote
  Sync land unchanged.
- The hold. Claude PR step 1, `/work-issue` Step 7 and Kiro PR step 1 each say the same three things:
  - No open PR: go on.
  - `merge: steward`: no hold (enqueue order, overlap deferral, `queue-conflict` to `code-merge-reviewer`).
  - `merge: direct`: hold the batch push. One foreground wait, `wait-run <id> --timeout-seconds 540` (GitLab `pipeline
    wait`), re-issued on 11 and ended by 0 or 10, then `get-pr` / `mr get`, merged or go first.

  Remote Sync 3c applies the reaction only at call point (5). This matches DL-012, and no path waits without a bound.
- Observability. `SIBLING_MERGE:` is a plain line appended at the end of `resume_state.md`
  (`agent-state-convention.md` §1b). Each result carries the ISO time and `<branch>@<sha12>` as its correlation. An
  `error` is never read as clean. A new conflict gets one issue note, and a hold gets one DL entry. No `src/hooks`
  file reads the line (UB-9). Together these record the new failure mode where an operator and a later session can
  find it.
- CI runs the new tests. `pyproject.toml` `testpaths` includes `test`, and the `verify` job's `tests` leg runs
  `run_checks.py --group tests`. `evidence/green/wave-1.txt` shows `1055 passed` with `exit=0`, and
  `evidence/green/checks.txt` shows `5 passed, 0 failed`.

## Findings

### DO-V1 — the merge-agent design doc still names "the PR rebase step"
Severity: C
Location: docs/design/agents/code-merge-reviewer.md § How it's used (mandatory delegation)
Defect: It says the orchestrator delegates "in its Remote Sync sub-procedure and in the PR rebase step". Its twin
  sentence in `clients/claude/README.md` § Mandatory merge agent now reads "the PR step's integration" (D5.6, DL-003),
  and the PR step merges a pushed branch.
Proposed-edit: "in its Remote Sync sub-procedure and in the PR step's integration".

### DO-V2 — an issue branch now exists on the remote with no PR (residual)
Severity: C
Location: design.md § Operability; orchestrator § PREPARE step 2 (unchanged)
Defect: From spec approval to the batch push, an `issue-<X>-<slug>` branch is on the remote with no PR. PREPARE step
  2 creates `-b issue-<X>-<slug> origin/<main>` without looking for an existing `origin/issue-<X>-*` ref. If a run
  dies in that window and a new run re-picks the issue with the same slug, Remote Sync step 2's `rev-parse` reads
  "pushed", and both the spec push and the batch push are refused as non-fast-forward. Separately, an issue closed
  administratively in that window leaves its branch behind, because no step deletes it.
Proposed-edit: none in this change, since it needs a PREPARE mechanism. Record it under `## Residuals` as one ledger
  row: "a remote issue branch with no PR outlives a run that ends between the spec push and the batch push".

### DO-V3 — an `error` test-merge records no cause
Severity: C
Location: Remote Sync step 3b.d (both orchestrators)
Defect: `SIBLING_MERGE: ... error` keeps neither the exit status nor git's message. A persistent error, such as git
  older than 2.38 (design.md § Residuals), therefore shows up only as repeated `error` entries.
Proposed-edit: none in this change, since the line format is pinned by D6. Add it to the git-version residual.

A=0 B=0 C=3 D=0
CLEAN

Verdict: READY
