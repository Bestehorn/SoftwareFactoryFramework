# Best-practice review — design iteration 01 — issue #186

No documentation MCP server covers git, GitHub or GitLab; the sources below are `docs/api-reference/` and official web
pages, read 2027-01-01.

### BP-B1 — The GitLab end-to-end snapshot puts issues and merge requests in one number set
Severity: B
Location: design.md § C8 End to end, steps 4 and 9 (AC-9.1)
Defect: S0 and S1 hold "every issue and pull request of the target" and step 9 requires "the numbers S1 holds beyond
S0 exactly the pull request's", but a GitLab project numbers its issues and its merge requests separately, so the new
merge request's `iid` can already be in S0 as an issue's (a false red), and a leaked target issue whose `iid` a merge
request already holds is not seen (a false green).
Evidence: docs.gitlab.com/api/rest/ "id vs iid" (`iid` "unique in the scope of a single project");
`docs/api-reference/gitlab/conventions.md` "`id` versus `iid`"; gitlab.com answers read 2027-01-01:
`GET /api/v4/projects/278964/issues/1` is `iid` 1, `id` 382515, and `GET /api/v4/projects/278964/merge_requests/1` is
`iid` 1, `id` 83382, one project.
Material-because: AC-9.1's "the target's only new issue or pull request is that pull request" is not tested on GitLab
as written.
Proposed-edit: step 4 "every issue and pull request of the target, keyed by kind and number (GitLab numbers issues and
merge requests separately), state all, …"; step 9 "… and the kind-and-number keys S1 holds beyond S0 exactly the pull
request's."

### BP-B2 — GitLab step 3 refuses a companion on the forge's own SSH host
Severity: B
Location: design.md § C4 Step 3; § Data "The companion" (AC-1.1, AC-3.2)
Defect: the companion's host must equal `gitlab.hostname`, but a GitLab instance can serve its SSH clone URLs on
another host than its web host, and Rule 9 clones the companion in the scheme of the target's `origin` and binds it
when its host is that `origin`'s. An SSH-origin target on such an instance therefore gets a bound companion for which
every tracker verb exits 2 "its origin names no project on <hostname>".
Evidence: gitlab.com/gitlab-org/gitlab `config/gitlab.yml.example` `ssh_host`: "Uncomment this line below if your ssh
host is different from HTTP/HTTPS one"; `prompts/setup-claude.txt` Rule 9 "An existing companion" ("One whose URL names
another host than the target's `origin` … is not bound") and "A new companion" (the clone URL "in the scheme of the
target's `origin`").
Material-because: AC-3.2 refuses only an `origin` that names no project "on the target's forge", and AC-1.1 goes unmet
for a companion Rule 9 binds (wrong-behaviour).
Proposed-edit: Step 3: "the host, without a `:<port>` suffix and case folded, must equal that of `gitlab.hostname` or
that of the working directory's own `origin` (the host Rule 9 binds a companion on), and the parts be two or more;
their path is the companion." § Data: "GitLab: host `gitlab.hostname`'s or the target `origin`'s, without its port, two
or more parts, the project path."

### BP-C1 — The cross-reference on the target item is documented, and GitLab returns it as a note
Severity: C
Location: design.md § Residuals (the cross-reference line); § C8 step 4
Defect: the residual calls the cross-reference "not established"; both forges document it, and GitLab's notes list
returns it by default, so a GitLab "comment ids" read of every note would see S1 differ from S0 after step 5.
Evidence: docs.gitlab.com/user/project/issues/crosslinking_issues/ ("When you mention issue `#111` in issue `#222`,
issue `#111` shows a note in its activity"; "Crosslinks work across projects"); docs.gitlab.com/api/notes/
(`system` true for system notes; `activity_filter` default `all_notes`); docs.github.com "Creating an issues-only
repository" (without the rights, "a reference still appears, but the details are omitted"); docs.github.com/en/rest/
issues/timeline (`cross-referenced`); `test/forge_gitlab/forge_no_commit_session.py` `_issue_read` (no system notes).
Proposed-edit: the residual reads "A companion issue naming a target item's URL adds a cross-reference to that item
(GitHub a `cross-referenced` timeline event, GitLab a system note), its details shown only to readers of the companion;
AC-9.1 compares comments → ledger."; step 4 "comment ids (GitLab: of the notes that are no system notes, as
`forge_no_commit_session.py` `_issue_read` reads them)".

### BP-C2 — A drive-letter path meets the scp rule as written
Severity: C
Location: design.md § Data "The origin grammar"; § Correctness Properties `test_remote_location_reads_the_url_grammar`
Defect: `C:/work/companion` has no `/` before its first `:`, so the grammar answers host `c` and parts `work`,
`companion`, against "Anything else, a local path among them, is None" and the property's oracle for local paths; the
wrappers still refuse it, since no forge host is `c`.
Evidence: git-scm.com/docs/git-clone "GIT URLS" ("only recognized if there are no slashes before the first colon");
`install_mode._without_ssh_user` docstring (the drive-letter case named there).
Proposed-edit: "Anything else, a local path without a drive letter among them, is None; a drive-letter path reads as
the scp form with a one-letter host, which no forge host equals." The property draws local paths without one.

### BP-C3 — Route by the identity read's answer, not the origin's former name
Severity: C
Location: design.md § C3 step 7; § C4 Step 7
Defect: step 6 already reads the companion's current identity, yet the writes go by the `origin`'s name; after a rename
or transfer a GitHub `POST` gets a `307` that urllib does not follow for `POST`, and a GitLab write to the old path gets
`405`, so every tracker write exits 1 while the reads succeed.
Evidence: `docs/api-reference/gitlab/conventions.md` "Redirects for moved or renamed projects" ("Only `GET` is
redirected … Resolving the project to its numeric ID once and using the ID afterwards avoids both cases");
`docs/api-reference/github/conventions.md` ("For `301`, use the new URL from then on"; urllib and the `307`);
`github_api/transport.py` `RESENT_METHODS` (`PATCH`, `DELETE` only).
Proposed-edit: C3 step 7 "`Route(<the companion answer's `owner.login`>, <its `name`>, None)`"; C4 Step 7
"`Route(project=<the companion answer's integer `id`>, claims=None)`" — or, where the author keeps the `origin`'s name,
one line in § Deviations flagged that a renamed companion's writes fail until its `origin` is updated.

### BP-D1 — "its first `:`" in the scheme form
Severity: D
Location: design.md § Data "The origin grammar", scheme form
Defect: "the authority after its last `@` and before its first `:`" can be read as the authority's first `:`, which in
`https://user:token@github.com/o/r` lies in the user information.  # pragma: allowlist secret
Proposed-edit: "the host is the text after the authority's last `@`, up to that text's first `:`".

Verdict: NOT-READY (0 A, 2 B)
