# Best-practice review — issue #93, design iteration 1

No documentation MCP server covers git, GitHub or GitLab, so the official pages cited below were fetched on
2026-12-24. The probes ran git 2.53.0.windows.1 against throwaway bare repositories in `tmp/`, which have since been
deleted.

### B1 — The empty lease does not refuse a push of the commit the branch already holds
Severity: B
Location: design.md § D6 step 8, § End-to-end check step 5, § Correctness Properties AC-3.3; requirements.md § AC-10.2
Defect: git checks a lease only on a ref that "is going to be updated" (git-scm.com/docs/git-push,
`--force-with-lease=<refname>:<expect>`). A create push of T onto a branch that already points at T is therefore
accepted: the probe's second `git push --porcelain --force-with-lease=refs/heads/framework-update-v1: origin
<T>:refs/heads/framework-update-v1` exited 0 and printed `=<TAB><T>:refs/heads/framework-update-v1<TAB>[up to date]`.
The same page defines `=` as "a ref that was up to date and did not need pushing". Only a different commit gave
`!` `[rejected] (stale info)` and exit 1.
Material-because: AC-10.2 and AC-3.3. Every `take` pushes the trunk tip. As specified, E2E step 5's "second create
push ... exits non-zero with its porcelain line flagged `!`" fails, and so does the AC-3.3 case "an existing branch
created after step 4 (refused)". D6 step 8 also records `taken` (exit 0) when another taker already created the
branch at the same T. That breaks the Overview's "the branch is the lock" and the ask's one holder.
Proposed-edit: D6 step 8, replace "Accepted (exit 0) →" with "Accepted (exit 0 with the ref's porcelain flag `*` on
the create push, ` ` or `=` on the takeover) →", and after "(AC-3.3)" insert "; a create push answered `=` found the
branch already at T and counts as refused". E2E step 5, replace "a second create push of an existing branch with the
empty lease" with "a create push of a commit other than the branch's tip, onto the existing branch, with the empty
lease". AC-10.2, replace "a create push of an existing branch" with "a create push of another commit onto an existing
branch".

### B2 — The takeover's ancestry test uses a commit the clone never fetched
Severity: B
Location: design.md § D6 steps 1, 4 and 7 (AC-3.4)
Defect: `take` fetches only the trunk (step 1) and reads X with `ls-remote` (step 4), then runs
`git merge-base --is-ancestor X T` (step 7). A dead holder's own commit is not in the taker's clone. In the probe,
that test exited 128 with `fatal: Not a valid commit name <X>`, which git documents as an error: "Errors are signaled
by a non-zero status that is not 1" (git-scm.com/docs/git-merge-base). After
`git fetch --no-auto-gc origin refs/heads/framework-update-v1`, the same test exited 1, its correct answer.
Material-because: AC-3.4, wrong-behaviour. D2's status table maps a failed git command to `EXIT_ERROR`, and step 8
releases the claim only after a refused or failed push. So on every clone except the dead holder's own, the
takeover exits 1 while still holding the claim, and the branch is never taken over.
Proposed-edit: D6 step 4, after "else its tip X", add ", then `git fetch --no-auto-gc <remote>
refs/heads/framework-update-<tag>` so X is in the clone for step 7's ancestry test".

### C1 — The design does not say which colour form each forge gets
Severity: C
Location: design.md § D8; § D2 operation table, row "create a label"
Defect: D8 defines each colour as six hexadecimal digits, and the table sends the same `--color` argv to both
wrappers. The forges document different forms: GitLab wants "6-digit hex notation with leading '#' sign"
(docs.gitlab.com/api/labels), GitHub wants it "without the leading `#`"
(docs.github.com/en/rest/issues/labels#create-a-label). GitLab's `label create` passes `--color` through unchanged
(`gitlab_api/commands/label.py` `create_label`).
Material-because: AC-1.7 and AC-7.3 on GitLab, where bare digits are not GitLab's documented colour form.
Proposed-edit: D8, after "and a one-line description", add "; `GitLabUpdateForge` sends `#<digits>`,
`GitHubUpdateForge` the digits alone".

### C2 — The notes fetch is credential-free only with the listing's `-c` options
Severity: C
Location: design.md § D5 second paragraph; § Security Considerations, "Tokens"
Defect: D5 runs the notes fetch "under `listing_env()`". That function removes only the askpass variables and sets
`GIT_TERMINAL_PROMPT=0` (`framework_update_check._listing_env`, `framework_settings.isolated_git_env`), so the
configured credential helper stays active. On this host that is `credential.helper=manager`, from the system
gitconfig. The check's listing is credential-free because of `LISTING_OPTIONS`' `-c credential.helper= -c
core.askPass=`. The listing runs first, so a source that needs a credential already fails there. The edit makes "No
credential is used" true by construction.
Material-because: Security Considerations' claim "No credential is used" rests on the listing gate, not on the fetch
command.
Proposed-edit: D5, replace "one `git fetch --depth=1 --no-tags <url>" with "one `git -c credential.helper= -c
core.askPass= fetch --depth=1 --no-tags <url>` (the options of `LISTING_OPTIONS`)". The probe ran exactly this form
into a fresh bare repository. It fetched both annotated tags, and `for-each-ref` `%(contents)` returned each tag's
message.

## Residuals

- C3: GitHub's update-an-issue documents `state_reason` `duplicate` together with `duplicate_issue_id`
  (docs/api-reference/github/rest/issues.md). D4 step 8 closes M with no reason, the same way GitLab must (DL-008).
  Sending the reason would need a new `update-issue` option, which is outside the ask.

Verdict: NOT-READY — NOT-CLEAN (0 A, 2 B)
