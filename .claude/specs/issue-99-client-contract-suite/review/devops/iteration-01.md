# DevOps / IaC review — iteration 01 (design.md, requirements.md)

Checked and found sound, no finding: the label equals `label_prefix(env="dev")` plus the documented suffix
(CodeBuild action-runner.html); `timeout-minutes: 105` < `BUILD_TIMEOUT_MINUTES`; one job per run under one
job-level group stays inside `CONCURRENT_BUILD_LIMIT`, and `QUEUED_TIMEOUT_MINUTES` never comes into play. The
`queue: single` replacement is the documented default (docs.github.com "Control the concurrency of workflows and jobs").
The worst-case session bounds (`SESSION_TIMEOUT_SECONDS`, the held session's extension) fit under the job timeout.
`--workers 1` passes no `-n` (`scripts/run_tests.py` `build_command`), so `refuse_distributed_run` sees `master`. The
suite ini inherits `log_cli_level = INFO`, so verdict lines reach the job log for `ci grep`. A cancelled or timed-out
run's repositories are deleted by the next run's `sweep_leftovers` (`test/forge/ephemeral.py` `provision`). Rollback
is reverting the PR: there is no infrastructure change (UB-5). The end-to-end check runs in CI on the PR
(`pull_request` runs the PR's own new workflow file). Probe run 52507659211 registered a JIT runner on this project and
showed the role in `aws sts get-caller-identity`.

### C1 — Operability gives no diagnosis path for a job that never gets a build
Severity: C
Location: design.md § Operability, "Expected red causes"
Defect: every cause listed assumes the job started. A filter miss, a refusal at the concurrent-build limit or an
expired token leaves the job queued with no log for `ci grep`. A build that fails in `DOWNLOAD_SOURCE` (JIT
registration) logs only to CodeBuild. The PR's evidence run can hit any of these.
Proposed-edit: add one bullet: "the job stays queued, or its build fails before the runner registers: read the
webhook's delivery log through the wrapper (`call repos/list-webhooks`, then `call repos/list-webhook-deliveries --path
hook_id=<id>`) and the build log in `/aws/codebuild/sff-github-actions-runner-dev` (`docs/aws-runner.md` 'Verify')."

### C2 — "nothing reports it" understates what GitHub does with a run that never starts
Severity: C
Location: requirements.md § Residuals, second bullet; design.md § Residuals, second bullet
Defect: GitHub fails a job that stays queued more than 24 hours (docs.github.com, self-hosted runners reference: "If
the job remains queued for more than 24 hours, the job will fail"). Scheduled-workflow notifications go to the user who
created the workflow or last changed its cron (docs.github.com "Notifications for workflow runs").
Proposed-edit: restate as "a weekly run that gets no runner fails after 24 hours; the failed run and GitHub's
scheduled-workflow notification to the owner are the only signals, and the webhook's deliveries are kept 3 days."

### C3 — The pending-job residual omits two facts that bound it
Severity: C
Location: design.md § Residuals, first bullet
Defect: CodeBuild "stops the build when the workflow run is canceled" (CodeBuild action-runner.html). So a
pending job that `queue: single` replaces leaves no idle build behind. An actions-runner-controller report (#2788) saw
GitHub send the waiting job's `queued` when the earlier job ended, not when the waiting job was created. That report
is not GitHub documentation.
Proposed-edit: append: "CodeBuild stops a build whose run is cancelled (action-runner.html), so a replaced pending job
leaves no build. actions-runner-controller #2788 observed `queued` sent when the earlier job ended. Only a pending job
that later runs could overrun the build timeout."

### C4 — The probe runs after the dependency install it does not need
Severity: C
Location: design.md § The workflow (step order); § The probe
Defect: the probe needs only setup-python's interpreter, the installed `claude`, the image's `aws` and standard-library
modules ("Helpers use only the standard library"; `cdk/settings.py` loaded by path). Placing it after
`pip install -e ".[dev]"` means a broken runner pays for the package install before it fails.
Proposed-edit: order the steps checkout, setup-python, installer, `claude --version`, probe, `pip install -e ".[dev]"`,
credential, suite. AC-8.5 and AC-8.6 still hold as stated.

### C5 — A failed installer download surfaces one step late
Severity: C
Location: design.md § The workflow, step "Install the current Claude Code release"
Defect: when a `run` step names no shell, GitHub runs it as `bash -e {0}` without `pipefail` (docs.github.com workflow
syntax, `jobs.<job_id>.steps[*].shell`). A failing `curl` then leaves `| bash` at exit 0, so the step passes and the
job fails later at `claude --version` with "command not found".
Proposed-edit: add `shell: bash` to that step, which runs it as `bash --noprofile --norc -eo pipefail {0}`.

### C6 — A pending PR run can be cancelled by another run arriving
Severity: C
Location: design.md § The workflow, the concurrency bullet
Defect: the group is repository-wide. Under `queue: single`, a PR run waiting behind another run is cancelled when a
third run queues, whether that is another PR's run or the weekly run. That PR then has no end-to-end run until its
worker re-runs it.
Proposed-edit: append to the concurrency bullet: "A PR run replaced while pending is re-run by its worker; the re-run is
a new attempt, and so a new label."

### D1 — The probe's description of `cdk/settings.py` imports
Severity: D
Location: design.md § The probe, first check ("it imports only `re` and `pathlib`")
Defect: `cdk/settings.py` also imports `typing` and `__future__`. Its one project import
(`cdk.accounts`) runs only under `TYPE_CHECKING`.
Proposed-edit: "`cdk/settings.py` is loaded by path; at run time it imports only the standard library."

Verdict: CLEAN
