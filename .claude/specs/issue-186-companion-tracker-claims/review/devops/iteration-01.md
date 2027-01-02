# DevOps review — design iteration 01 — issue #186

- Infrastructure, CDK, IAM, account, region: CLEAN. The change touches nothing under `cdk/`.
- Collection: CLEAN. `test/forge/pytest.ini` and `test/forge_gitlab/pytest.ini` set `python_files = forge_*.py`, and
  the `forge` and `forge-gitlab` jobs run the whole directory (`run_tests.py --workers 1 test/forge`, `test/forge_gitlab`),
  so `forge_companion_session.py` is collected with no workflow edit. The default configuration still collects no forge
  module (`test_the_default_configuration_collects_no_forge_test`).
- Teardown: CLEAN. The companion is created and deleted inside a context manager whose `finally` runs `_delete_owned`
  with its own name (as `claims_repository` / `claims_project`). The target is deleted in `provision`'s `finally`, and
  the clones and the moved `credentials/` go with `remove_tree(workspace)`. A killed job's companion starts with the
  product prefix, so a later run's `is_leftover` sweep deletes it on both forges.
- Credentials: CLEAN. The companion is created through the fixture's wrapper with the existing test token. The
  fine-grained token covers "All repositories" of the test organization with Administration, Contents, Issues and Pull
  requests write (`TOKEN_PERMISSIONS`), and the GitLab token already creates a second group project (`claims_project`).
  Step 6 pushes from the fixture's clone because the bind moves the no-commit clone's token file. No secret or CI step
  is added.
- Job time: CLEAN. Run 53127943418 (read with `get-jobs` and `call actions/get-job-for-workflow-run`): `forge` took
  11 min 16 s and `forge-gitlab` 6 min 26 s. The module adds one repository or project, one bind, and two identity
  reads per tracker verb. Each process is bounded by `SUBPROCESS_TIMEOUT_SECONDS` (300) and each wait by the existing
  180-second deadlines.
- No human step: both checks are CI jobs on every push and pull request (AC-9.1).
- Rollout: neither mix of versions writes to the target. A new hook with an old wrapper only reads (DO-C2). A run or
  teammate that straddles the promotion writes only to the companion (DO-C1). Rollback is a revert, and nothing is
  recorded.
- Observability: CLEAN. Each new refusal in § Error handling is one `ERROR:` line, exit 2, naming the verb, the checkout
  or companion, and the problem. The claim gate's no-verdict note quotes the wrapper's line (`gate_claim._no_verdict`).

### DO-C1 — A run or teammate straddling the promotion numbers X on the target
Severity: C
Location: design.md § Operability; AC-1.2, AC-6.1
Defect: Operability says a bound clone is in companion mode "from its first run after the promotion". It does not say
that a run claimed before the promotion recorded X as a target issue. After the promotion, `continue-work` re-claims,
notes on and, at the end state, closes companion issue X under that number. Likewise, a teammate not yet promoted
claims target numbers on the claims place while an updated teammate claims companion issues, so during the transition
neither sees the other's claim.
Evidence: `clients/claude/commands/work-issue.md`, No-commit install Steps 1 and 2 (target issue X read, then claimed on
the claims place); `github_wrapper._recorded_place` and `_claims_repository`; design C7, the `continue-work.md` bullet;
AC-1.2 ("no request to a claims place that is not the companion").
Proposed-edit: § Residuals gains "A run claimed before the promotion, or a teammate not yet promoted, numbers X on the
target: after the promotion it claims and closes companion issue X, and the two releases' claims do not exclude each
other → ledger."

### DO-C2 — The claim gate runs the companion checkout's copy of the wrapper
Severity: C
Location: design.md § C5, § Operability; AC-5.1
Defect: C5's claim check runs the companion checkout's `scripts/` copy (`ctx.framework_root`), which `companion bind`
copies only where the checkout holds no `.claude/hooks/hooks.py`. The texts run the target's copy. A companion copy
older than this release gets no claims place for `CLAIMS_READ` and checks target issue N. That is a read: exit 3 blocks
and exit 1 allows with the note. § Operability does not say which copy decides.
Evidence: `src/hooks/gate_claim.py` `run` (`root = ctx.framework_root`, `lib.project_wrapper(project_dir=root)`);
`hooklib.framework_root`; the `install_mode.py` docstring for `companion bind`; `github_wrapper._recorded_place` ("`CLAIMS_READ`
gets None").
Proposed-edit: § Operability, after "an unbound one behaves as today": "The claim gate runs the companion checkout's
copy of the wrapper (`Context.framework_root`). While that copy is older than this release, its claim check reads target
issue N, and the target copy's start verb still claims companion issue N." § Residuals gains "No step refreshes the
companion checkout's runtime copy → ledger."

### DO-C3 — The session's no-commit clone needs its own directory
Severity: C
Location: design.md § C8, steps 2 and 3
Defect: Step 3 prepares the no-commit clone "as `forge_no_commit_session.py` `_no_commit_clone` prepares it", and that
function places it at `<workspace>/no-commit-clone`. The workspace is shared by the whole session and removed only at
teardown, and `prepare_clone` begins with `clone.mkdir()`. Reusing the name therefore makes
`forge_no_commit_session.py`'s test fail with `FileExistsError` on both forges.
Evidence: `test/forge/forge_no_commit_session.py` and `test/forge_gitlab/forge_no_commit_session.py`
(`NO_COMMIT_DIRECTORY`, `_no_commit_clone`); `test/forge/ephemeral.py` and `test/forge_gitlab/ephemeral.py`
`prepare_clone`; the session-scoped fixture in each `conftest.py`.
Proposed-edit: step 3: "The no-commit clone of the target, in a directory of this module's own under the session's
workspace (never `no-commit-clone`), prepared as ..."; step 2 names the companion checkout and the reader clone by this
module's own constants too.

### DO-C4 — On GitLab, a companion issue adds a system note to T
Severity: C
Location: design.md § C8, steps 4 and 9; § Residuals (the cross-reference line)
Defect: GitLab adds a "mentioned in" note to an issue that another issue names by its full URL.
`plan#list-all-issue-notes` returns system notes by default (`activity_filter` `all_notes`). So S1's note ids for T
differ from S0's unless the snapshot reads only notes that are not system notes, as GitLab's no-commit session does.
The Residual calls this cross-reference "not established", but the GitLab docs establish it.
Evidence: docs.gitlab.com/user/project/issues/crosslinking_issues/ ("When you mention issue `#111` in issue `#222`, issue
`#111` shows a note in its activity"; another group's issue is referenced by its full URL);
`docs/api-reference/gitlab/rest/plan.md` "List all issue notes"; `test/forge_gitlab/forge_no_commit_session.py`
`_issue_read` (`FIELD_SYSTEM`).
Proposed-edit: step 4: "... its comment ids (GitLab: the ids of its notes that are not system notes, as
`forge_no_commit_session.py` `_issue_read` reads them) ..."; the Residual: "A companion issue naming a target item's URL
adds a system note to that item on GitLab (docs.gitlab.com crosslinking issues); on GitHub it is not established; AC-9.1
compares labels, assignees, comments and state → ledger."

Verdict: READY
