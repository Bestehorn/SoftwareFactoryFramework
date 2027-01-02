# Security review — design iteration 03 (delta) — issue #186

## Iteration-02 findings

- B2 — FIXED. § C3 step 6: "a companion answer whose `full_name` (a required string, docs.github.com "Get a
  repository"), case folded, is not the origin's `<owner>/<repo>` is `COMPANION_UNCOMPARED_REFUSAL`, the problem
  `it answers as <full_name>, a name its origin does not hold`". § C4 step 6: the same with `path_with_namespace`
  against the companion path, `COMPANION_UNCOMPARED_LINE`. § Deviations flagged: "A renamed or moved companion refuses
  every tracker verb until its checkout's `origin` is updated: step 6 compares the name the companion answers with the
  origin's (DL-012)". DL-009's line is gone. § Correctness Properties AC-3.2: "a companion answer naming another
  `full_name` (GitLab `path_with_namespace`): every tracker verb exits 2 with the uncompared line, and no write is
  sent". § Residuals: "A former name another repository or project claims before the companion's next tracker verb
  takes its writes → ledger". § Error handling's uncompared row and § Security Considerations (1) and "Fail
  direction" carry it too.
- C4 — FIXED. § C7 work-issue bullet: "X with no `Target:` line, or whose `Target:` URL names no issue or pull request
  of the target, has no target item: Step 1 reads none and Step 7's body carries no `Refs` line". The orchestrator
  bullet applies that bullet "to every phase". § Data says "where X has a target item".

## Probes of the revision

- The name check covers every tracker write on both forges. § C3 `_route` sends only a pull-request verb down step 1.
  Every other verb is a tracker verb: a handler in `TRACKER_HANDLERS`, which holds the claim verbs `start-issue`,
  `release-issue`, `claim-check` and `list-claims` and their `issue` spellings, or `cmd_call` of a tracker record.
  Each one reaches step 6 before step 7 builds the route. § C4 takes "The steps are C3's" and `_is_tracker` from C3,
  and changes only what step 6 compares. The claim gate's one check is the wrapper's `issue claim-check`, so it goes
  through the same path (§ C5). A tracker handler left out of the table is a pull-request verb. It goes to the target
  with `_refuse_no_commit`, which refuses it as #172 does (step 1), so that case also fails closed.
- The redirect the check relies on exists on both forges. `docs/api-reference/github/rest/repos.md` "Get a
  repository" lists the `301` response. `docs/api-reference/gitlab/conventions.md` "Redirects for moved or renamed
  projects": "a `GET` to the old path is redirected … to the project by ID". So after a rename, the companion read
  answers the new name, and the new name differs from the name in `origin`.
- The problem text prints only the forge's name. The new `{problem}` is `full_name` or `path_with_namespace` from the
  forge's own answer, on the API origin. The rest of the line is the checkout path and the grammar's `{companion}`.
  The property test `test_remote_location_reads_the_url_grammar` holds `{companion}` free of user information. No
  token and no `origin` URL can reach the line.
- The refusal fails closed. It is raised inside `main`'s `try` (GitLab: `GitLabNoCommitRefusedError`) before step 7,
  with exit 2, so no handler request is sent. The claim gate's exit-2 no-verdict allow is #191's and is unchanged.
  The start verb is refused the same way, so the work text stops at its claim (§ Security Considerations, "Fail
  direction"). Tracker reads are refused too (steps 3 to 6).

### C1 — The refusal of a renamed companion lasts only while the former name still redirects
Severity: C
Location: design.md § Deviations flagged (the renamed-companion line); § Residuals (the former-name line);
§ Security Considerations "Fail direction"
Defect: Nothing is recorded, so the refusal does not latch. Suppose another repository or project takes the former
name after the refusals have started, while `origin` has not yet been updated. The next tracker verb then reads the
newcomer, whose `full_name` (or `path_with_namespace`) equals `origin`'s name, and sends the writes to it. GitHub
"Changing your GitHub username": a same-named repository of the new owner "will override the redirect entry".
GitLab: the redirect lasts only while the old path is not claimed. So "refuses every tracker verb until its
checkout's `origin` is updated" overstates what the design does. The residual is also narrower than this gap: it
covers only a claim made "before the companion's next tracker verb".
Proposed-edit: § Deviations flagged: "A renamed or moved companion refuses every tracker verb while its former name
still redirects and its checkout's `origin` names it: step 6 compares the name the companion answers with the
origin's (DL-012)." § Residuals: "A former name that another repository or project claims while the checkout's
`origin` still names it takes its writes → ledger." In "Fail direction", replace "a renamed companion" with "a renamed
companion whose former name still redirects".

### C2 — An answer with no string `full_name` or `path_with_namespace` has no stated outcome
Severity: C
Location: design.md § C3 step 6; § C4 step 6
Defect: The `id` clause says what a bad value does ("no integer `id` is `COMPANION_UNCOMPARED_REFUSAL`"). The new name
clause does not: it covers only an answer whose name differs from `origin`'s. An implementation could therefore skip
the comparison when `full_name` is missing or not a string, and that companion would pass. `_repository_id` today
returns only the `id`, so the name read is new code.
Proposed-edit: § C3 step 6, after "a name its origin does not hold`;", insert "an answer with no string `full_name`
is the same refusal, the problem `the read of the companion answered no string full_name`;". In § C4 step 6, do the
same with `path_with_namespace`.

Verdict: READY
