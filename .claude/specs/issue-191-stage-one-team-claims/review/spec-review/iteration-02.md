# Spec review, iteration 02 (delta) — issue #191 (tier M, design review, lane spec-review)

## Iteration-01 findings

- **B1 RESOLVED.** C4 start now refuses a `409` create with no label on the re-read, naming `sff-claim-<N>` and
  leaving out the create's answer (DL-014). The evidence:
  - `_acquire` re-raises the create's own error only when the re-read shows no label (`gitlab_api/commands/issue.py`
    `_acquire`). Its holder refusal is a `GitLabClaimError` with the default `status_code` 0 (`errors.py`), so the
    `409` test picks out exactly this case.
  - GitLab answers a taken label name with `409` (`docs/api-reference/gitlab/conventions.md`;
    `test_gitlab_wrapper_compat.py` `CONFLICT`, `LABEL_EXISTS`).
  - `main` maps `GitLabClaimError` to exit 1.
  - The GitLab judge `_refusal_problem` accepts a line that names the label and holds no `answered <status>`, which is
    what the AC-2.2 row now asserts.
- **C1 RESOLVED.** AC-2.5's first clause is now limited to a `no-commit` record.
- **C2 RESOLVED.** The fix is in AC-6.1, the C6 clause and "Fail direction". The AC-6.1 row asserts "the stop on any
  other exit".
- **C3 RESOLVED.** The fix is in C3's and C4's `_retire_hint` paragraphs. The AC-2.2 and AC-2.3 rows assert the hint
  holds no `call`.
- **C4 RESOLVED.** The fix is in C3 step 1 and C4 ("returning None for `CLAIMS_READ` on a failing import"). The UB-1 row
  extends both existing import tests.
- **C5 RESOLVED.** The marker is now step 4 and the form check step 5. The marker judges the last part of the place, as
  `_refuse_unless_ephemeral` judges only the repository name (`github_wrapper.py`).
- **D1, D2 RESOLVED.**

## Changed text checked with no A or B defect

- **The target check by repository ids (C3 step 6).**
  - `repos/get` exists (`github_api/families/repos.py`; `repos.md` "Get a repository").
  - `CredentialStrippingRedirectHandler` follows a redirect through `super().redirect_request` and strips the
    credential only on a cross-origin hop, so a former name that redirects to the target is read with the token.
  - `UNANSWERED_REQUEST_ERRORS` is a `github_wrapper` name.
  - `main` maps a `GitHubAPIError` raised in its pre-handler block to `EXIT_REFUSED`.
  - `_refuse_no_commit` has one caller (`main`), so the new signature breaks no test.
- **GitLab's mixed-form refusal in the handler.** `main` catches `GitLabProjectRefusedError` around the whole of
  `_run`, the handler included, and `GitLabNoCommitRefusedError` is a subclass of it. So the handler-level refusal
  exits 2, as AC-2.5 requires.
- **The failing-import and unreadable-record paths for the read verbs.** These are C3 steps 1 to 3 and C4. They agree
  with AC-2.5's two parts and with UB-1.
- **AC-6.3.** Both token quotes are on the cited page. The roles page gives "Delete issue labels" to Write and above.
  The GitLab labels page requires "the Planner, Reporter, Developer, Maintainer, or Owner role".
- **C9.** The map bullets it names exist (`src/hooks/`, `install_mode.py`, `github_api/`, `gitlab_api/`, the claim
  label), and so do both wrappers' "The no-commit install" docstring paragraphs.

### C1 — Step 6 and the AC-2.5 row disagree on what a failed place read sends
Severity: C
Location: design.md § C3 `_refuse_no_commit` step 6; § Testing Strategy, AC-2.5 row ("a place whose read answers `404`
or no `id` (only the two reads sent)")
Defect: Step 6 reads the place and then the target, and "a read that raises … refuses". Refusing on the place's `404`
sends one request. The row, though, asserts that both reads are sent.
Proposed-edit: in the AC-2.5 row, replace "(only the two reads sent)" with "(no request after the read that fails)".

### D1 — AC-2.5's GitLab parenthetical names only the mixed-form read
Severity: D
Location: requirements.md § AC-2.5, second sentence
Proposed-edit: "(GitHub: one read of each repository; GitLab: the text where both are paths or both numeric ids, else
one read of the claims project)".

### D2 — What the mixed-form read's answer must hold is stated two ways
Severity: D
Location: design.md § Testing Strategy, AC-2.5 row (`test_a_mixed_form_target_is_refused_after_one_read`)
Defect: The row says "an answer without an integer `id` or a string `path_with_namespace`". C4 refuses only when the
member it compares has the wrong type.
Proposed-edit: "an answer whose compared member is not an integer `id` or a string `path_with_namespace`".

## Residual candidates (outside the ask, not findings)

None new.

Verdict: READY
A: 0 B: 0 C: 1 D: 2
