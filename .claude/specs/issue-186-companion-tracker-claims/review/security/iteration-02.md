# Security review — design iteration 02 (delta) — issue #186

## Iteration-01 findings

- B1 — FIXED. requirements.md AC-4.2: "judge every issue-create call of `github_wrapper.py` or `gitlab_wrapper.py` by
  its provenance lines … and SHALL CONTINUE TO refuse a `gh` or `glab` issue-create call, and an unsplittable command
  holding a create word, with `_no_commit_refusal`". design.md § C6 keeps `_no_commit_refusal` for "a command holding a
  `gh` or `glab` create call (`FORGE_CLIS`)" and "a command the lexer cannot split whose raw text holds a create word
  (`_raw_text_creates`)". § Correctness Properties AC-4.2 and § Security Considerations (6) test and state it. Both
  sites exist in `gate_filing.run`.
- C1 — FIXED. § Residuals: "adds a cross-reference to that item (GitHub a `cross-referenced` event, GitLab a system
  note)". § C8 step 4 reads "the notes whose `system` is false".
- C2 — FIXED. § Operability: "`install_mode.py companion show` names the checkout, and each refusal … names its
  `<owner>/<repo>`". No `remote get-url` clause remains.
- C3 — FIXED. § C1 `companion_location`: "`run_git(directory=checkout, args=SHOW_TOPLEVEL)` must name `checkout` …
  else `CompanionOriginError` with the problem `it is not the top of a git checkout`".
- D1 — FIXED. § Residuals names "`plan#create-an-issue-link`'s `target_project_id` and `target_issue_iid`".

## Probes of the revision

- GitLab host rule (§ C4 step 3): no finding. API requests still go only to `gitlab.hostname`, and
  `gitlab_api/transport.py` `_send` refuses a URL on any other origin, so neither the token nor a write reaches the
  origin's host. The added host comes from the operator's own target clone. A companion path is resolved only on
  `gitlab.hostname`, and step 6 still refuses the target and a path that cannot be read.
- `Target:` URL: the reads it drives are `GET`s on the forge's API origin (AC-1.3). Its one write is the pull request
  body (C4 below).
- Renamed companion: yes, a write can land on whatever now holds the old name (B2).

### B2 — Once another repository holds the companion's former name, it receives the companion's tracker writes
Severity: B
Location: design.md § Deviations flagged (the renamed-companion line); § C3 step 6; § C4 step 6; DL-009
Defect: The companion is named by its checkout's `origin` on every run. The design says a renamed or moved companion's
writes "fail until its checkout's `origin` is updated" (DL-009: "never a wrong write"). But nothing compares the name
the companion answers with the origin's name. So after another repository or project takes the old name, step 6 reads
the newcomer's `id`, finds that it is not the target's, and sends it every tracker write: issues, comments, notes,
questions and answers, `Target:` URLs.
Evidence: GitHub docs, "Changing your GitHub username": "your old username becomes available for anyone else to
claim … If the new owner of your old username creates a repository with the same name as your repository, that will
override the redirect entry … we recommend you update all existing remote repository URLs". GitHub docs, "Renaming a
repository": git operations on the previous location "will continue to function", and reusing the original name ends
the redirects. GitLab docs, "Repository path changes": "The redirects are available as long as the original path is
not claimed by another group, user, or project", and "Git clients continue to work after a rename". So nothing prompts
the operator to update `origin`. GitHub docs, "Create an issue": "Any user with pull access to a repository can create
an issue", so a public newcomer accepts `create-issue` and `comment-issue`. During the rename, step 6's companion read
follows the redirect (§ C3 step 6; the GitLab transport keeps a same-origin `GET` `301`). Its answer carries
`full_name` (GitLab `path_with_namespace`), which the design never reads. Catching the rename on that read fills in
AC-3.2's "cannot be named" and adds no requirement.
Material-because: security — the private companion's record is written to a repository the operator does not own,
while the design states that this failure is loud and is never a wrong write.
Proposed-edit: § C3 step 6, after "Equal `id`s are `COMPANION_TARGET_REFUSAL`;", insert "a companion answer whose
`full_name`, case folded, is not the origin's `<owner>/<repo>` is `COMPANION_UNCOMPARED_REFUSAL`, the problem
`it answers as <full_name>, a name its origin does not hold`;". § C4 step 6: the same, with `path_with_namespace`
and the companion path. § Deviations flagged, in place of the renamed line: "A renamed or moved companion refuses
every tracker verb until its checkout's `origin` is updated: step 6 compares the name the companion answers with the
origin's (DL-009)." § Correctness Properties AC-3.2 gains "a companion answer naming another `full_name` (GitLab
`path_with_namespace`): every tracker verb exits 2 with the uncompared line, and no write is sent". § Residuals gains
"A former name that another repository or project claims before the companion's next tracker verb takes its writes →
ledger."

### C4 — The pull request's `Refs` URL need not name the target
Severity: C
Location: design.md § C7, the work-issue bullet (Step 1's "has no target item" sentence, Step 7) and the
orchestrator bullet (PR step 4)
Defect: Step 7 copies X's `Target:` URL into the target's pull request body. No text requires that URL to name a
target issue or pull request. So a `Target:` line that names a companion issue publishes the private companion's path
on the target, against AC-7.2's "names no companion issue".
Proposed-edit: the work-issue bullet: "X with no `Target:` line, or whose `Target:` URL names no issue or pull request
of the target, has no target item: Step 1 reads none and Step 7's body carries no `Refs` line." This restates the
Glossary's "Target item".

Verdict: NOT-READY (0 A, 1 B)
