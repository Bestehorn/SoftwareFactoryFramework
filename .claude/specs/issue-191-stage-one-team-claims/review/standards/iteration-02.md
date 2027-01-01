# Standards review — iteration 02 (delta) — issue #191 (tier M)

Lane: standards. Subject: the fix sites of `review-latest.md` R1 to R6 and its restatements, DL-014 and DL-015, in
`requirements.md` and `design.md`. Checked against `coding-standards.md`, `post-activity.md`, `design-principles.md`,
`use-git-wrapper-scripts.md`, `agent-state-convention.md` §2, and `github_wrapper.py` `main`, `_run_command`,
`_refuse_no_commit`; `gitlab_wrapper.py` `main`, `_run`, `_refuse_no_commit`; `gitlab_api/errors.py`;
`gitlab_api/commands/issue.py` `_acquire`, `_refuse_unless_named`, `_verify_claim_label`;
`github_api/commands/claim.py` `_acquire_claim_label`, `_refuse_unreadable_taken_label`.

## Iteration-01 findings

- B1 — RESOLVED. Overview row C9 names `docs/forLLMConsumption.md` with its `src/hooks/` bullet (the "`gate_claim.py`
  allows an issue's worktree without a tracker claim" sentence), its `install_mode.py` bullet, its `github_api/` and
  `gitlab_api/` bullets (the #172 refused lists, "an unreadable mode record refuses them all") and its claim-label
  bullet; each wrapper's "The no-commit install" paragraph, whose named change "the claim check and the list verb
  reading the record" covers `github_wrapper.py`'s "Every other subcommand is classified from its parsed arguments
  alone, reading no record"; the module docstrings of `github_api/commands/claim.py` and `gitlab_api/commands/issue.py`
  (the latter's "a refused or unconfirmed claim raises `GitLabClaimError` ... exits 1" sentence included, since the
  whole docstring is named); and the map kept under its cap. A search of `clients/`, `templates/`, `prompts/` and
  `docs/` for `sff-claim-` and "local lock only" finds only the map and the C6 sites. One class docstring is not named:
  C1 below (not gating).
- C1 — RESOLVED. C3 step 1 carries the proposed text verbatim; C4 "returning None for `CLAIMS_READ` on a failing
  import"; the UB-1 row extends `test_a_failing_install_mode_import_refuses_naming_it`
  (`test_github_wrapper_no_commit.py`) and `test_an_import_of_install_mode_that_raises_refuses_naming_it`
  (`test_gitlab_wrapper_no_commit.py`), both of which exist.
- C2 — iteration 01 has no heading C2; its second C is the residual candidate. RESOLVED: design § Residuals "The setup
  prompt's "In-progress claim" capability bullet names no list verb and no team branch → ledger."
- D1 — RESOLVED. C3 "The list verb": `per_page` `_issue_list.GITHUB_MAX_PER_PAGE`.

## The changed text

Conforming, no finding:
- DL-015's `token`: `_refuse_no_commit(*, args, owner, repo, token)` is keyword-only and takes the token `main` already
  loads, as `_run_command(*, args, token, owner, repo)` and `steward_delegate(..., token=token, ...)` do; its
  `Transport(token=token)` is `_run_command`'s construction; `repos/get` is a declared record
  (`github_api/families/repos.py`), so no second request path; step 6 turns `UNANSWERED_REQUEST_ERRORS`, the wrapper's
  own constant, into a `GitHubAPIError`, the one class `main`'s refusal block catches, so exit 2 holds (AC-2.5); no
  message names a token.
- DL-014's class: `GitLabClaimError` (a `GitLabAPIError`, "An `issue start` claim that is refused") is what every GitLab
  claim refusal already raises (`_refuse_unless_named`, `_verify_claim_label`); `main` maps it through `_report` to
  exit 1, as AC-2.2 states. The `409` branch sits in the team start, not in the shared `_acquire`, so the solo start's
  bare re-raise is unchanged (UB-1).
- The mixed-form refusal raised from the handler as `GitLabNoCommitRefusedError`: `gitlab_wrapper.main` catches
  `GitLabProjectRefusedError` around the whole of `_run`, handler included, so it exits 2 (AC-2.5).
- C8's `_delete_owned(*, wrapper, created, own)` and `wait_until_served`'s `project: Optional[str] = None` are
  keyword-only and typed; DL-014 and DL-015 follow the fixed entry schema.

### C1 — `GitLabNoCommitRefusedError`'s docstring, which the mixed-form refusal makes false, is not in C9
Severity: C
Location: design.md § Overview, row C9; § C4 "The team branch" (`_refuse_the_target_as_claims`)
Defect: `gitlab_api/errors.py` documents `GitLabNoCommitRefusedError` as "raised before any request is sent and before
  the merge steward starts" and lists its cases (a tracker write, an approval, a merge or an enqueue, an undisclosed
  merge request, an unreadable record); C4 raises it after the one claims-project read (DL-009, DL-015), and for
  claims-place cases the list does not name.
Material-because: not gating (C); `post-activity.md` item 4, "Flag deviations between docs and implementation".
Proposed-edit: in row C9's File cell append "; the `GitLabNoCommitRefusedError` docstring of `gitlab_api/errors.py`",
  and in its Change cell append "; the claims-place refusals, one of them raised after the handler's claims-project
  read".

### D1 — `requirements.md`'s header names DL-001 to DL-005 as its binding decisions
Severity: D
Location: requirements.md, header line
Defect: DL-013 and DL-015 both record `requirements.md` under "Artifacts touched" (AC-2.5's text).
Proposed-edit: "Binding decisions: DL-001 to DL-005, DL-013 and DL-015 (`decisions/decision-log.md`)."

CLEAN

Verdict: READY
A: 0 B: 0 C: 1 D: 1
