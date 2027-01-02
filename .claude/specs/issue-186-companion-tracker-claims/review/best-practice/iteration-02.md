# Best-practice review — design iteration 02 (delta) — issue #186

No documentation MCP server covers git, GitHub or GitLab; the sources are `docs/api-reference/`, the repository's code
and official pages, read 2027-01-01. No request was sent to this repository's remote.

## Iteration-01 findings

- **BP-B1 — FIXED.** § C8 step 4 "every issue and pull request of the target, keyed by kind and number (GitLab numbers
  issues and merge requests separately)"; step 9 "the kind-and-number keys S1 holds beyond S0 exactly the pull
  request's"; step 4's GitLab comment ids are "of the notes whose `system` is false, as `forge_no_commit_session.py`
  `_issue_read` reads them". Checked: docs.gitlab.com/api/notes/ "The `system` attribute is `true` for system notes",
  its example response carrying `"system": true` and `"system": false`; `activity_filter` defaults to `all_notes`
  (`docs/api-reference/gitlab/rest/plan.md` "List all issue notes"), so without the filter the system notes that X's
  `Target:` line and the second companion issue add to T would make S1 differ from S0, and with it they are left out.
  `_issue_read` keeps `note.get(FIELD_SYSTEM) is not True`, the same set for notes that all carry the field.
- **BP-B2 — FIXED.** § C4 Step 3 "must equal that of `gitlab.hostname` or that of the working directory's own
  `origin` as `remote_location` reads it (the host Rule 9 binds a companion on) … and API requests still go only to
  `gitlab.hostname`"; § Data "host `gitlab.hostname`'s or the target `origin`'s, without its port". Checked:
  - Ports: git-scm.com/docs/git-clone "GIT URLS" puts the port after the host (`ssh://[<user>@]<host>[:<port>]/…`)
    and the scp form has none, so the grammar's host never holds one; `gitlab.hostname` is used as
    `https://<hostname>/api/v4` (`gitlab_api/transport.py` module docstring), so it may, and the strip applies there.
    RFC 3986 §3.2.3: the port follows the host, "delimited from it by a single colon".
  - Case: RFC 3986 §3.2.2 "The host subcomponent of authority is case-insensitive", so folding both sides is the
    standard's comparison.
  - Destination: Rule 9 binds an existing companion only after reading its project path on `gitlab.hostname`
    (`call tenant-scale#retrieve-a-project --path id=<project path>` from the target root) and only when its URL names
    the target `origin`'s host (`prompts/setup-claude.txt` Rule 9 "An existing companion"), so sending that path to
    `gitlab.hostname` resolves the project Rule 9 bound.
- **BP-C1 — FIXED.** § Residuals "A companion issue naming a target item's URL adds a cross-reference to that item
  (GitHub a `cross-referenced` event, GitLab a system note), its details shown only to the companion's readers; AC-9.1
  compares comments that are no system notes → ledger."; step 4 as under BP-B1.
- **BP-C2 — FIXED.** § Data scp form "(no scheme, and not a drive prefix `<letter>:`)" and "Anything else, a local
  path (a drive-letter one included) among them, is None"; the property draws `<letter>:/…` and `<letter>:\…` and
  requires None. Checked: "GIT URLS" states only the slash rule ("only recognized if there are no slashes before the
  first colon. This helps differentiate a local path that contains a colon"); git's own test, `url.c`
  `url_is_local_not_ssh`, is `!colon || (slash && slash < colon) || (has_dos_drive_prefix(url) &&
  is_valid_path(url))`, `has_dos_drive_prefix` being `win32_has_dos_drive_prefix` on Windows
  (`compat/win32/path-utils.h`). The grammar reads a drive-letter remote as git for Windows does; `URL_SCHEME_RE`
  (`install_mode.py`) requires `://`, so `C:/x` never meets the scheme form.
- **BP-C3 — FIXED** (the flagged-deviation option). § Deviations flagged "A renamed or moved companion's writes fail
  until its checkout's `origin` is updated: they go by the `origin`'s name (DL-009)."
- **BP-D1 — FIXED.** § Data scheme form "the host is the text after the authority's last `@`, up to that text's first
  `:`".

## New findings

No A or B defect introduced or left by the revision.

### BP-C4 — No example drives C4 Step 3's second host
Severity: C
Location: design.md § Correctness Properties AC-3.2 (GitLab example)
Defect: the examples refuse "an `origin` on another host", but none binds a companion whose `origin` is on the
working directory's `origin`'s host and not on `gitlab.hostname`'s, so an implementation that compares with
`gitlab.hostname` alone (BP-B2's defect) passes every listed test.
Proposed-edit: AC-3.2's example gains "(GitLab) a companion `origin` on the working directory's `origin`'s host, not
`gitlab.hostname`'s, names the companion, and every request goes to `gitlab.hostname`".

Verdict: READY
