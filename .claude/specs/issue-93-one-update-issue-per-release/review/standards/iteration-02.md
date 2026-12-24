# Standards review — issue #93, design iteration 2 (delta)

## Iteration-01 findings

B1 — resolved. D10 now states which exits of `take` keep `.locks/issue-<N>.lock` (0 and 1) and which release it
(every other exit, as `SELECT` step 4 does when the claim verb exits non-zero). Keeping the lock on exit 1 departs from
the iteration-01 proposed edit. DL-017 records why, and the evidence holds. `close-session.md` Step 6 derives the claim
set from the `.locks/issue-<N>.lock` owner records and removes the claim before the lock. So releasing the lock on an
exit 1 that left a claim held (D6 step 8) would leave that claim for nobody to release. Where exit 1 came before any
claim, the plain release that close-out sends writes no claim: "With no claim label, a plain release clears the
issue", and a claim label naming another claimer is refused (`github_api/commands/claim.py` `cmd_release_issue`).
The release that `issue-tracking.md` "Claiming" requires is for a failed or lost claim. That case is exit 16, which
releases the lock.

C1 — resolved (D1, third bullet). C2 — resolved (Files row of both entry scripts; D9 closing paragraph). C3 — resolved
(D2 `GitRunner`). `framework_settings.isolated_git_env`, `framework_settings.GIT_TIMEOUT_SECONDS` and
`framework_update_check._run_listing` exist as cited. C4 — resolved (D1 last bullet; Testing Strategy
`test_gate_filing.py`). C5 — resolved (D11 fourth bullet; Files row of the check). C6 — resolved (Residuals, first
bullet). D1 — resolved (`test_gitlab_api_mr.py` in Testing Strategy, Files and the Acceptance Criteria Mapping).

## New in this pass

### C1 — Exit 1 of the update step does not say what the run does next
Severity: C
Location: design.md § D10 (`SELECT`, "The framework update first")
Defect: D10 says the run goes on after exit 0 and after "every other exit". For exit 1 it says only that the local
lock is kept, so a reader cannot tell whether the run selects its next issue or stops. This sentence is also the
only prose line of the design wider than 120 columns.
Proposed-edit: replace "Exit 1 keeps the local lock too, since exit 1 includes a failed release with the claim still
held (D6 step 8), and close-out releases the claims its lock records name; every other exit releases" with "Exit 1
keeps the local lock too, since exit 1 includes a failed release with the claim still held (D6 step 8) and close-out
releases the claims its lock records name, and the run goes on to select its next issue; every other exit releases".
Rewrap the result at 120 columns like the rest of the file.

### C2 — The notes fetch is the one fetch without `--no-auto-gc`
Severity: C
Location: design.md § D5 (second paragraph)
Defect: `keep-git-clean.md` "Concurrency-safe maintenance" says "Pass `--no-auto-gc` on every fetch". D4 step 2,
D6 step 4 and every fetch in `merge_steward.py` pass it. The notes fetch, which this pass rewrote, does not. It fetches
into a private temporary bare repository, where the rule's hazard (concurrent maintenance on a shared object store)
does not arise. Conformance is therefore ambiguous, not broken.
Proposed-edit: in D5 replace "`git -c credential.helper= -c core.askPass= fetch --depth=1 --no-tags <url>
refs/tags/<t>:refs/tags/<t> ...`" with "`git -c credential.helper= -c core.askPass= fetch --no-auto-gc --depth=1
--no-tags <url> refs/tags/<t>:refs/tags/<t> ...`".

Checked and conforming in the delta:
- D7's `hold-check` takes no lock, which agrees with D3 and AC-8.2.
- D4 step 5 adds the waiting label through `label-add` before the retitle, so labels still change only additively.
- D6 step 4's branch fetch carries `--no-auto-gc`.
- D6 step 7 maps every `merge-base` exit other than 0 and 1 to `GitStepError`, which is inside the `UpdateIssueError`
  hierarchy.
- Operability's `release-issue <N> --claim-host <host>` and GitLab `issue release <N> --claim-host <host>` are existing
  wrapper options (`OPTION_CLAIM_HOST` in `github_api/commands/claim.py` and in `gitlab_api/commands/issue.py`), and
  `work-issue.md` Step 2 is their precedent.
- The end-to-end check reuses the existing support code rather than copying it: `_invoke_together`,
  `credential_helper_arguments`, `CLONE_GIT_HELPER`, and the session-scoped `ephemeral_repository` and
  `ephemeral_project` fixtures with their `tempfile.mkdtemp` workspace. `_REUSED._invoke_together` in
  `test/forge_gitlab/ephemeral.py` is the precedent for reaching that private name from another module, and the
  ruff `select` of `src/hooks/ruff.toml` holds no private-import rule.
- The changed `_invoke_together` signature updates both `run_together` callers, and Files lists it with its support
  tests.
- `test/forge/` and `test/forge_gitlab/` are not in `config/toolchain.json`.
- `WrapperRunner` reads the marker from `sys._xoptions`, as both packages' `marker_set()` do.
- `recording_processes`, `test_the_call_contract_is_stated`, `test/test_selection_dependencies.py` and
  `src/payload/test/test_gitlab_wrapper_compat.py` exist as cited.
- The fix pass added no acceptance-criterion id and no requirement.

Verdict: READY
