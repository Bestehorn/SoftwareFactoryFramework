# DevOps / IaC review — design iteration 01, issue #172 (worktree 4090b8c)

No AWS or CDK resource is touched; no IaC check applies.

Checked, no finding: both end-to-end modules match `python_files = forge_*.py` of `test/forge/pytest.ini` and
`test/forge_gitlab/pytest.ini`, so the `forge` and `forge-gitlab` jobs of `.github/workflows/ci.yml` run them as they
stand; no workflow, `scripts/` or other toolchain file needs an edit. They reuse the session fixture, whose `provision`
deletes the repository or project in its `finally`; the mode record goes into a second clone, so the fixture clone
every later module uses stays committed. No human step; every wrapper process is bounded by `SUBPROCESS_TIMEOUT_SECONDS`;
the seeds hold no workflow or `.gitlab-ci.yml` (`fetch_seed`), so the pushes start no CI. The claim gate's allow reaches
`decision_log` (`.hook-decisions/<date>.log`); the wrapper refusals reach standard error through `logger.error`.

### B1 — The kept local lock does not keep issue X out of a later selection
Severity: B
Location: design.md § C5 — `work-issue.md` block (Step 2 bullet, close-out bullet), `issue-work-orchestrator.md` SELECT bullet
Defect: The close-out keeps `.locks/issue-<X>.lock` "so no later selection takes X again", but SELECT step 1 discards
  only a LIVE lock (active status, fresh heartbeat) and a lock is reclaimable only once its worktree pointer no longer
  resolves (`run-identity.md` §1, orchestrator "Run registry & locks"); a kept no-commit lock is neither, the target
  carries no in-progress label, so a later `/auto-work` ranks X (open until the maintainers act) again and reaches a
  step-3 `mkdir` failure that no branch of SELECT or of `work-issue.md` Step 2 covers.
Material-because: wrong-behaviour — a later session can read the dead owner as stale, work X again and open a second
  pull request on the maintainers' repository.
Proposed-edit: orchestrator bullet → "SELECT takes no `framework-update` issue; its step 1 also discards an issue whose
  `.locks/issue-<N>.lock` names a run whose `resume_state.md` records `Phase: DONE` (a kept no-commit lock: its pull
  request is open), whatever that run's heartbeat; its step 4 is the local lock only." `work-issue.md` Step 2 bullet →
  append "A lock whose owner's `resume_state.md` records `Phase: DONE` is a kept no-commit lock: the session stops with X
  as `not started: pull request open (<worktree>)`."

### B2 — One read of the head's runs, right after the pull request opens, can miss the target's pull-request runs
Severity: B
Location: design.md § C5 — `work-issue.md` block, the "Then the CI of the head" bullet; orchestrator "PR step 5 is
  replaced by the CI wait of the head"
Defect: `ci runs --sha` is read once, straight after `create-pr` / `mr create`, and never again after the waits. A
  `pull_request` run exists only once the pull request opens (this repository's `ci.yml` runs a feature-branch head only
  on `pull_request`), and a run is listed some time after its trigger: the product's steward holds a just-triggered SHA
  as `missing`, "no CI run yet", for `dispatch_grace_minutes` (`merge_steward.py` `_train_states`). An empty read gives
  `blocked: no CI run on the head` while CI is starting; a read that lists only a `push` run ends at `Phase: DONE`
  without ever awaiting the pull-request run.
Material-because: wrong-behaviour — the end state `pull request open — target CI green` (AC-5.2; Overview "every CI run
  of the head has passed") is asserted over a run that was never awaited, or a false `AWAITING_USER` is raised (AC-5.3).
Proposed-edit: replace "Each listed run is awaited with ... No run listed: the row `blocked: no CI run on the head`, with
  an `AWAITING_USER` line naming the pull request." with "The first read comes after the pull request is open and
  `evidence/REPORT.md` is written (this block's DOCUMENT follows `create-pr` / `mr create`), and a second read follows
  the last wait. Each run a read lists is awaited with `wait-run <id> --timeout-seconds 540` (GitLab `pipeline wait <id>
  --timeout-seconds 540`), re-issued while it exits 11, and the step ends when a read lists no run not yet awaited. A run
  that ends otherwise is fixed as Step 7 fixes a red run, pushed once, and the new head's runs are read the same way.
  Both reads empty: the row `blocked: no CI run on the head`, with an `AWAITING_USER` line naming the pull request."
  Orchestrator: "PR step 5 is replaced by the two reads and the CI waits of the head, as the work-issue block says".

### C1 — Operability says every refusal names its remedy; two do not
Severity: C
Location: design.md § Operability; § C3 step 3, step 2 (AC-1.2)
Defect: The `REFUSED` line and the unreadable-record line name the verb, the mode and the record, and no remedy.
Proposed-edit: Operability → "Each wrapper refusal is one line on standard error naming the verb and the mode record;
  the disclosure refusals also name their remedy (the hand disclosure, the `set` command), and the filing gate's block
  names the two routes left."

### C2 — The second clone's location is not stated; it holds a copy of the test token
Severity: C
Location: design.md § Testing Strategy, "The end-to-end check" step 2
Defect: `prepare_clone` writes the token into the clone (GitHub `credentials/github-pat.txt`; GitLab `config/gitlab.json`
  and `.git/sff-forge-token`). Under pytest's `tmp_path`, whose directories outlive the session (both `conftest.py`
  docstrings), the copy stays on disk; under the session workspace, `provision`'s `remove_tree(workspace)` removes it.
Proposed-edit: step 2 → "Clones the repository into a directory of its own under the session workspace (the fixture
  clone's parent, as `forge_framework_update.py` `_machine` places its machines), ..."

### C3 — The forge layout tests constrain how the modules start `install_mode.py` and send the refused creations
Severity: C
Location: design.md § Testing Strategy, "The end-to-end check" steps 2, 4, 7
Defect: `test/test_forge_suite_layout.py` refuses a `subprocess` import in a forge module (`module_problems`;
  `test_forge_gitlab_layout.py` `gitlab_module_problems` likewise) and a `create-pr` or `create-issue` string literal
  (`test_no_forge_module_spells_a_creation_command`); steps 2, 4 and 7 need both, and the design names neither route, so
  a direct spelling turns the `verify` job's `tests` leg red.
Proposed-edit: add after step 8: "The modules start `install_mode.py` through the support module's `_invoke_together`,
  as `forge_framework_update.py` `_run_steps` does, and send the refused creations with the support module's
  `CREATE_ISSUE_SUBCOMMAND` and `CREATE_PR_SUBCOMMAND`."

### C4 — Residual: a GitLab target with merged results pipelines
Severity: C
Location: design.md § Residuals
Defect: A merged results pipeline "test[s] a temporary merged commit ... [that] doesn't exist in either branch"
  (docs.gitlab.com/ci/pipelines/merged_results_pipelines), so `ci runs --sha <head>` (fixed by AC-5.1) does not list it:
  such a target ends blocked, or green without its merge request pipeline.
Proposed-edit: add to Residuals: "A GitLab target whose merge request pipelines are merged results pipelines: they run
  on a temporary merged commit, which `ci runs --sha <head>` does not list."

Verdict: NOT-READY — NOT-CLEAN (0 A, 2 B)
