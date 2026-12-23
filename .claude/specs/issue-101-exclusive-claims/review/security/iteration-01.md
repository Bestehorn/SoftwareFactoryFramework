# Security review — issue #101, design iteration 01

Lane: security. Scope: the claim label's inputs, its deletion paths, the tokens and roles it needs, and the trust
statements in design.md § Security Considerations.

### C1 — The published host id is not stated as a disclosure
Severity: C
Location: design.md § Security Considerations; § D2 `resolve_claimer`; § D10
Defect: `--host` defaults to `socket.gethostname()`, and D2 writes it into the claim label's description and the
claim record comment, both readable by everyone who can read the repository or project. The D10 texts pass no
`--host`, so every claim a run makes publishes the machine's host name. The section lists input handling,
permissions, trust and deletion, but says nothing about this outbound data.
Evidence: design.md D2 (`resolve_claimer`, `CLAIM_DESCRIPTION_FORMAT`, `CLAIM_RECORD_FORMAT`); D10 (each site passes
only `--run-id`); requirements.md Glossary "Host id"; docs.python.org/3/library/socket.html `gethostname`.
Proposed-edit: append to § Security Considerations: "- Disclosure: the host id (by default the machine's host name)
and the run id are published in the claim label's description and the claim record comment, to every reader of the
repository or project. An operator who does not want the host name made public passes `--host`."

### C2 — `CLAIMER_ID_RE` does not require ASCII-only classes or a whole-string match
Severity: C
Location: design.md § D2, the `CLAIMER_ID_RE` bullet; § Security Considerations "Input handling"
Defect: "a letter or digit followed by letters, digits, `.`, `_` or `-`" says neither ASCII nor whole-string. On a
`str` pattern, Python's `\w` and `\d` match Unicode characters. `$` "matches the end of the string or just before the
newline at the end of the string" (docs.python.org/3/library/re.html), so `re.match` with `$` accepts `host\n`. That
contradicts D2's "No space, `=` or line break can enter". An id with a trailing line break gives a description that
`claimer_of` cannot read back. The holder's own start then refuses it (D3 table row 2), a plain release exits 1 (D4
row 2), and retire-by-host writes nothing (D4 row 5, AC-3.5). The label then stays until someone deletes it by hand
or the steward releases the claim.
Proposed-edit: in D2, replace "`CLAIMER_ID_RE`, a letter or digit followed by letters, digits, `.`, `_` or `-`," with
"`CLAIMER_ID_RE`, `[A-Za-z0-9][A-Za-z0-9._-]*` (ASCII only), applied with `re.fullmatch` as `CLAIM_DESCRIPTION_RE`
is,".

### D1 — The trust bullet names one GitHub permission where GitHub accepts two
Severity: D
Location: design.md § Security Considerations "Trust"
Defect: GitHub lists create, get, update and delete a label under both the "Issues" and the "Pull requests"
repository permissions. A token with only Pull requests write can therefore also create or retire a claim label. The
bullet also leaves out the GitLab roles that D1 names.
Evidence: docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens
(`POST /repos/{owner}/{repo}/labels` and `DELETE /repos/{owner}/{repo}/labels/{name}` under Issues write and under
Pull requests write); design.md D1 Permissions (GitLab: Planner, Reporter, Developer, Maintainer or Owner).
Proposed-edit: replace "anyone with Issues write could retire or create a claim label" with "any token that can
manage the repository's or project's labels (GitHub Issues write or Pull requests write; GitLab Planner or above)
can create or retire a claim label".

Verdict: READY
A: 0 B: 0 C: 2 D: 1
