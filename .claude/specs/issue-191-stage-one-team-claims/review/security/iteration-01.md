# Security review — iteration 01 — issue #191 (design, tier M)

### B1 — The token prerequisite leads a cross-owner team to a classic token that reaches every repository
Severity: B
Location: design.md § C7 (the token prerequisite bullet), § Security Considerations "Credential"; requirements.md AC-6.3
Defect: The prerequisite says a claims repository of another owner "needs a token that covers both" but does not say
that on GitHub the only personal access token covering two owners is a personal access token (classic), which "can
access every repository that you can access" (same page as AC-6.3's quote, which also says GitHub "recommends that you
use fine-grained personal access tokens instead of personal access tokens (classic) whenever possible"). The Credential
bullet's "No new permission" is also untrue, because the token must now write the claims place.
Material-because: security — an operator who follows Rule 8 for a claims repository of another owner swaps a token
that can be limited to the target for one that writes every repository the contributor can reach, and keeps it in the
clone's `credentials/` file, in the one mode whose promise is that nothing is written to the target.
Proposed-edit: In C7, replace "so a claims repository of another owner than the target needs a token that covers
both." with "so a claims repository with the same owner as the target is covered by the one fine-grained token that
selects both repositories; a claims repository of another owner needs a token that covers both, and only a personal
access token (classic) does, which 'can access every repository that you can access' (same page)." In Security
Considerations "Credential", replace "No message names a token. No new permission or network path beyond the place the
operator names." with "No message names a token. The token gains write on the claims place, and a claims repository
of another owner than the target needs a classic token that reaches every repository the account can access (C7). No
network path is added beyond the place the operator names."

### C1 — "Fail direction" leaves out two cases where the gate allows
Severity: C
Location: design.md § Security Considerations "Fail direction"; § C5; requirements.md AC-4.1, AC-4.2
Defect: The bullet says only that an unreadable record makes the gate block. It leaves out two cases where the gate
allows. First, a readable no-commit record whose `claims` member is not a claims place reads to the hooks as no claims
place (AC-4.2). The gate then allows the worktree without running the wrapper, as in a solo install, while the start
verb refuses with exit 2. Second, a team claim check that exits 2 (the forge cannot name the place, the place is the
target, or the marker refuses it) gets the gate's no-verdict allow (AC-4.1).
Proposed-edit: Add to the bullet: "A readable no-commit record whose claims member is not a claims place reads to the
hooks as no claims place, so the gate allows the worktree without the wrapper, as in a solo install, while the start
verb refuses (exit 2). A claim check refused with exit 2 gets the gate's no-verdict allow."

### C2 — The GitHub target check misses an origin that uses the target's former name
Severity: C
Location: design.md § C3 `_refuse_no_commit` step 6; § Residuals
Defect: Step 6 compares the place with the owner and repository in the `.git/config` origin. GitHub keeps serving git at
a renamed repository's former location: "All `git clone`, `git fetch`, or `git push` operations targeting the previous
location will continue to function as if made on the new location"
(docs.github.com/en/repositories/creating-and-managing-repositories/renaming-a-repository). So in a clone whose origin
still names the former name, the target's current name passes the check as a claims place, and every claim-label
write then reaches the target. That contradicts AC-2.1 whenever an operator makes this mistake, which is the mistake
step 6 exists to catch. The design's residual covers only the mirror case, where the place holds the former name.
Proposed-edit: Reword the Residuals line to "A GitHub claims place and an origin that name the target by two of its
names, a former name on either side, pass the target check → ledger."

### C3 — The GitLab mixed-form target check passes an unexpected answer
Severity: C
Location: design.md § C4 `_refuse_the_target_as_claims`
Defect: "otherwise it sends nothing" covers a claims-project answer that has no integer `id` or no string
`path_with_namespace`, so an answer the check cannot compare counts as "not the target" and the writes go ahead.
Proposed-edit: After "…casefolded equals a path target", add "or when the member it compares is missing or is not an
integer (`id`) or a string (`path_with_namespace`)".

### C4 — The team refusals' retire hint points a delete at the target
Severity: C
Location: design.md § C3 `_team_start` (`_refuse_held_claim_label`), § C4 start (`_refuse_unless_named`)
Defect: The reused refusals end with `_retire_hint`. For a label that names no claimer, that hint prints `call
issues/delete-label --path name=sff-claim-<N>` on GitHub (no `owner`/`repo`, so the origin) or `call
plan#delete-a-project-label --path label_id=<id>` on GitLab (`:id` is the configured project). In the team clone that
`call` is refused (UB-3). Run from a committed clone, it deletes on the target, not on the claims place.
Proposed-edit: Add to `_team_start` and to the GitLab start bullet: "In team mode the hint for a label naming no
claimer names the claims place and the label, to be deleted there by hand, in place of a `call`."

### C5 — The claim check now depends on importing `install_mode` in every install
Severity: C
Location: design.md § C3 step 1, § Deviations flagged; requirements.md UB-1
Defect: With `claim-check` classified `CLAIMS_READ`, a failing import of `install_mode` refuses it with exit 2 in a
committed install too ("A failing import refuses as today"). The gate then gives its no-verdict allow where today it
runs the check. The Deviations bullet names only the `git rev-parse` process.
Proposed-edit: Add to the Deviations bullet: "; a failing import of `install_mode` now refuses them with exit 2 in
every install, which the gate answers with its no-verdict allow."

No finding in these areas: the encoding of the place into REST paths (`_encode_path_value`, `_segment`); AC-2.1,
AC-2.3 and UB-3 (no write reaches the target); the AC-5.1 marker; the DL-013 unreadable record; token logging.

## Residual candidates

- A second credential file for the claims place, so the target's token stays limited to the target (outside AC-6.3's
  one token).
- Deciding "the place is the target" from the forge's canonical name (the target issue's `repository_url`, or the
  claims project's `id`) rather than from text. That would close C2 and the design's former-name residual.

NOT-CLEAN (0 A, 1 B)
Verdict: NOT-READY
A: 0 B: 1 C: 5 D: 0
