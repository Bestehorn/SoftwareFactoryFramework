# DevOps review — implemented diff, iteration 01 — issue #186

Scope: `git diff origin/main...HEAD` at 61d7362 (base e6cbfa4). CI run 53242525812 read through the wrapper
(`get-jobs --all-attempts --timing`, `get-logs`, `call actions/download-job-logs-for-workflow-run`).

- Infrastructure, CDK, IAM, account, region: CLEAN. Nothing under `cdk/`, no AWS call added.
- Workflow and toolchain files: CLEAN. `git diff --name-only origin/main...HEAD -- .github scripts .claude/hooks
  .claude/rules .claude/agents .claude/commands .githooks templates CLAUDE.md config cdk` prints nothing. No installed
  path of `config/toolchain.json` is in the diff. The only `.claude/specs/` keys there are `_workflow/phases/*`.
- End-to-end checks in the pipeline: CLEAN. `forge` attempt 2 (164885575104, `run_tests.py --workers 1 test/forge`):
  `forge_companion_session.py::test_a_companion_session_writes_only_the_companion_and_one_pull_request PASSED`,
  `60 passed`. `forge-gitlab` (164880902755, carried to attempt 2 as 164885576590): the GitLab twin `PASSED`,
  `53 passed`. `installer-e2e` ubuntu (164880902746) and windows (164880902784): `e2e_companion.py .......`,
  `60 passed`. That module holds the claim-gate row the change turned
  (`test_a_gate_started_from_the_target_logs_under_the_companion`). Both forge modules are collected by
  `python_files = forge_*.py` with no workflow edit.
- Real interfaces, no human step: CLEAN. Each forge module starts the product wrappers and `install_mode.py` as
  `sys.executable -X sff_test_marker <script>` against ephemeral `sff-test-*` repositories. It reads every write back
  through a separate committed reader clone and asserts the target write exits 2 with exactly the destination
  refusal line (`_assert_target_write_refused`). It also compares the target's snapshots from before and after the
  session (`_assert_target_untouched`).
- Teardown: CLEAN. The same test creates and deletes the companion. GitHub logs `Created this run's repository
  …-companion` and then `Deleted this run's repository …-companion` (attempts 1 and 2). GitLab logs `Created this
  run's project …-companion` and then `Deleted … -companion (marked for deletion)`.
- The attempt-1 red: CLEAN for this change. The only failure was
  `forge_framework_update_ask.py::test_mode_opens_a_settings_pr`, with
  `create-pr exited 1: ERROR: GitHub API POST ".../pulls" failed: HTTP 500` (164880902549, `1 failed, 59 passed`).
  That module is not in the diff. `create-pr` is a pull-request verb and takes C3 step 1, today's route. The companion
  session passed in the same attempt.
- Unit suite: `verify (tests)` 164880902857 `12823 passed`. Its coverage table lists
  `test_github_wrapper_companion.py`, `test_gitlab_wrapper_companion.py` and `test_install_mode_companion.py`.
- Observability: CLEAN. Each new refusal exits 2 with one line. The line names the verb and the checkout or the
  companion, and ends `nothing was sent` or `nothing was written`. The GitHub lines are `COMPANION_UNNAMED_REFUSAL`,
  `COMPANION_MARKER_REFUSAL`, `COMPANION_DESTINATION_REFUSAL`, `COMPANION_TARGET_REFUSAL` and
  `COMPANION_UNCOMPARED_REFUSAL`, and the GitLab lines are the matching `COMPANION_*_LINE` constants. In companion mode
  the claim gate's no-verdict path quotes the wrapper's exit status and output (`gate_claim._no_verdict`) and logs
  `NO_VERDICT`, as the installer-e2e row shows. `hooklib.companion_mode` starts no process and never raises. The
  wrapper's two identity reads run inside `gate_claim`'s 25-second timeout, and a timeout takes the no-verdict allow
  (`subprocess.SubprocessError`).
- Rollout and rollback: CLEAN. No record or setting is added. `install_mode.bound_companion` and `companion_location`
  derive the companion from the bound checkout's `origin`, so the change ships by release and promotion and rolls back
  by promoting the previous release. A failed `install_mode` import or an unreadable mode record falls back to step
  1's route, which refuses a tracker write and reads the target (`gitlab_wrapper._companion_checkout`, C3 step 2).
- Job time: the companion session ran for 35 s of `forge` and 52 s of `forge-gitlab` (the timestamps of its log
  lines), inside each job's existing bounds.

### C1 — After a rollback, a run claimed in companion mode reads its number on the target
Severity: C
Location: design.md § Operability ("Rollback is a revert"); § Residuals (the promotion line)
Defect: Once the previous release is promoted back, a run whose state names companion issue N resumes under trunk's
`continue-work.md` Step 5 ("In a no-commit install this step re-claims and re-enqueues nothing"). Its wrapper sends
tracker reads to the target (UB-2), so the run reads target issue N. That is the promotion line's straddle, in the
other direction.
Evidence: origin/main `clients/claude/commands/continue-work.md` Step 5;
`test_reads_and_pushes_are_unchanged_in_no_commit` (UB-2, passes before).
Proposed-edit: § Operability: "Rollback is a revert: nothing was recorded, so the previous release's no-commit
refusals return, and a run claimed in companion mode and resumed after it reads its N on the target." In § Residuals
the promotion line becomes: "A run claimed before the promotion or resumed after a rollback, or a teammate not yet
promoted, numbers X on the other tracker → ledger."

### C2 — Residual: no forge check runs the claim gate's verdict against a live companion
Severity: C
Location: design.md § Acceptance Criteria Mapping, AC-5.1; AC-9.1
Defect: Neither `forge_companion_session.py` runs `claim-check`. `test_companion_mode_runs_one_claim_check` proves
AC-5.1's block on exit 3 and allow on exit 0 with a recording wrapper (`install_wrapper`). The installer-e2e row
proves only the no-verdict path: the placeholder credential exits 2. AC-9.1 does not ask for this check, so it is a
residual.
Proposed-edit: § Residuals gains "Only unit tests prove the claim gate's exit-0 and exit-3 verdicts against a live
companion. AC-9.1 runs the claim, not the check → ledger."

### D1 — § Operability gives GitLab's refusal lines an `ERROR:` prefix they do not carry
Severity: D
Location: design.md § Operability ("Each refusal is one `ERROR:` line")
Defect: `gitlab_wrapper` logs with `logging.basicConfig(format="%(message)s")`, so its refusal line starts with the
verb. C8 step 8 already says this.
Proposed-edit: "Each refusal is one line (GitHub prefixes it `ERROR:`) naming the verb, …"

A+B: 0
Verdict: READY
