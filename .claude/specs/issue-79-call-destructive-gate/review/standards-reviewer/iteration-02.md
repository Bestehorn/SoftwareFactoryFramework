# Standards review — issue #79 design, iteration 02 (delta)

Iteration 1's B1, C1, C2, C4, C5 and D1 to D3 are applied as proposed. C3 is applied for GitHub only (C1 below).

### B1 — The sweep's age threshold is written as a duration
Severity: B
Location: requirements.md § Unchanged behaviour, the E2E paragraph; design.md § Testing Strategy, "End to end";
design.md § Correctness Properties, UB-3
Defect: The delta states the sweep's condition as "a leftover older than a day" at all three sites. The threshold is
the symbol `LEFTOVER_AGE` of `test/forge/ephemeral.py` (`timedelta(days=1)`, which `test/forge_gitlab/ephemeral.py`
reuses), so a later commit to that constant would make the spec false.
Material-because: unmaintainable-by-rule `.claude/rules/proportionality.md` § "Specs state behaviour, not
measurements" ("A spec cites symbols … It never carries … durations … or any figure that a later commit invalidates").
Proposed-edit: at all three sites replace "a leftover older than a day" with "a leftover older than
`test/forge/ephemeral.py` `LEFTOVER_AGE`".

### C1 — GitLab's `labels` member would restate `issue.FIELD_LABELS`
Severity: C
Location: design.md § D1, "Each reason is a `REASON_*` constant and each member a `MEMBER_*` constant; GitHub's
`labels` is `_common.FIELD_LABELS`."
Defect: GitLab `commands/issue.py` already defines `FIELD_LABELS = "labels"`, and GitLab `call.py` already imports
`issue` (it reads `issue.OP_CREATE_ISSUE`, and D1 reads `issue.OP_UPDATE_ISSUE`). As written, the sentence gives
GitLab's `labels` a new `MEMBER_*` constant alongside the existing one. My iteration-1 C3 edit named GitHub's only.
Proposed-edit: end the sentence "GitHub's `labels` is `_common.FIELD_LABELS`, GitLab's `issue.FIELD_LABELS`."

### C2 — D6's family-docstring criterion covers `repos.py`, but its list leaves it out
Severity: C
Location: design.md § D6, the GitHub family docstring bullet
Defect: The criterion "or lists the records `call` refuses" also covers `github_api/families/repos.py`. Its docstring
names the records "`call` refuses … by `commands/call.py` `GATED_OPERATIONS`", and the module holds five D1 entries.
Yet the bullet and § Files name six other modules. What the six have in common is a sentence that this change makes
false: "Every record [but …] is sent by `call`" (`actions.py`, `agents.py`, `codespaces.py`, `dependabot.py`,
`git.py`, `issues.py`).
Proposed-edit: make the criterion read "Each GitHub family docstring that says `call` sends every record of the
family, or every record but those it names (`actions.py`, `agents.py`, `codespaces.py`, `dependabot.py`, `git.py`,
`issues.py`), names …", which deletes "or lists the records `call` refuses".

### C3 — `repos/remove-collaborator` was cut from the Residuals and is now named nowhere
Severity: C
Location: requirements.md § Residuals; design.md § D4, the "Not matched, so not decided" paragraph
Defect: Iteration 1's Residuals named `repos/remove-collaborator`, `repos/delete-deploy-key` and
`create#unprotect-repository-branches-1`, and DL-006 cuts all three to hold the 10-line cap. D4's "Not matched"
paragraph still names the second and third. `repos/remove-collaborator` (`/repos/{owner}/{repo}/collaborators/{username}`,
outside AC-4.1 (a)'s segment list) now appears in no section, so neither the ledger nor the design records it
(`issue-filing-discipline.md`: nothing dropped).
Proposed-edit: in D4's "Not matched" paragraph make "deploy keys (`repos/delete-deploy-key`)" read "deploy keys and
collaborators (`repos/delete-deploy-key`, `repos/remove-collaborator`)".

### D1 — Two reflow misses in the delta
Severity: D
Location: design.md § D4, the sentence ending "… any other segment is static. Body members are …"; requirements.md
§ Overview, the line ending "A bare `call repos/delete` names this"
Defect: The rest of both documents wraps at 120 columns. The first line runs well past that, and the second breaks
early.
Proposed-edit: reflow both paragraphs at 120 columns.

NOT-CLEAN (0 A, 1 B)
