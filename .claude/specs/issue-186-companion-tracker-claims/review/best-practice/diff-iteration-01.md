# Best-practice review — implemented diff, iteration 01 (VERIFY) — issue #186

Scope: `git diff origin/main...HEAD` at 61d7362; `github_wrapper.py` and the other production files read at HEAD
(`git show HEAD:`). No documentation MCP server covers git, GitHub or GitLab; the sources are `docs/api-reference/`,
the code and official pages read 2027-01-02. Nothing was sent to any forge.

## No A or B defect

The choices the diff makes, each against its source:

- GitHub identity (C3 step 6): `repos/get` `id` compared, then `full_name` case folded (`_compare_with_target`,
  `_companion_name_problem`); `docs/api-reference/github/rest/repos.md` "Get a repository". The GET follows a renamed
  repository's redirect through `transport.build_opener` (`CredentialStrippingRedirectHandler` keeps `Authorization`
  on the same origin only), so a renamed companion is refused by its answered name before any write.
- GitHub routing: `TRACKER_PATH_ROOTS` `/repos/{owner}/{repo}/issues` and `/labels` are the paths of
  `docs/api-reference/github/rest/issues.md`'s issue, comment, event and label records. `_call_kind` makes every
  non-`GET` `call` `REFUSED`, so step 5's destination check (`_refuse_another_destination`, `call.path_values`, given
  values over the companion default) covers every tracker write.
- GitLab routing: `/projects/:id/issues` and `/labels`; merge requests are a separate root, so no pull-request verb
  is caught. The companion path goes out as `:id` encoded with `quote(..., safe="")` (`gitlab_api/registry.py`), the
  namespaced-path form `tenant-scale#retrieve-a-project` takes; `path_with_namespace` compared case folded.
- git: `git remote get-url origin`, first line. git-scm.com/docs/git-remote: "Configurations for `insteadOf` and
  `pushInsteadOf` are expanded here. By default, only the first URL is listed." — the effective fetch URL.
  `remote_location` follows git-clone "GIT URLS" (scp slash rule, drive prefix, port after host), as checked at
  design iteration 02; no message holds the URL.
- Python 3.9: `str.removeprefix`/`removesuffix` (new in 3.9, PEP 616), `typing.NamedTuple` with a `@property`,
  keyword `Pattern.match(string=...)`; no third-party import added (`dependencies.md`).
- The one-token constraint of fine-grained tokens ("Each token is limited to access resources owned by a single user
  or organization", docs.github.com managing-your-personal-access-tokens) is already `requirements.md` § Residuals;
  not re-raised.

## Findings

### BP-C1 — GitHub's documented `ssh.github.com:443` origin is refused
Severity: C
Location: src/payload/scripts/github_wrapper.py § `_companion_named`, `GITHUB_HOST`
Defect: docs.github.com "Using SSH over the HTTPS port" documents the clone URL
`ssh://git@ssh.github.com:443/YOUR-USERNAME/YOUR-REPOSITORY.git`; a companion whose `origin` is that URL is refused
by every tracker verb with "its origin names no repository on github.com". The page's other form, a `~/.ssh/config`
`Host github.com` entry with `Hostname ssh.github.com`, keeps `github.com` in the URL and is named.
Material-because: none of the five failure classes: the refusal is fail-closed, exit 2, nothing sent, and
`git remote set-url` to the config-entry form clears it.
Proposed-edit: none in this change; `## Residuals` gains "A GitHub companion `origin` on `ssh.github.com:443`
(docs.github.com using-ssh-over-the-https-port) is refused by `_companion_named` → ledger."

### BP-C2 — GitHub's Issues endpoints also address pull requests and milestones
Severity: C
Location: src/payload/scripts/github_wrapper.py § `TRACKER_HANDLERS`, `TRACKER_PATH_ROOTS`
Defect: docs.github.com/rest/issues/issues: "GitHub's REST API considers every pull request an issue, but not every
issue is a pull request." In companion mode `label-add`, `comment-issue`, `get-issue` or `call issues/*` given a
target pull-request number address the companion's item of that number; and `call issues/list-milestones` or
`issues/list-assignees` (`/repos/{owner}/{repo}/milestones`, `/assignees`, `docs/api-reference/github/rest/issues.md`)
stay on the target though GitHub files them under Issues. No text under `clients/` gives an issue verb a
pull-request number or uses milestones (grep), and the routing table is the frozen design.
Material-because: none today: no flow exercises it; a later text that labels or comments a target pull request
through an issue verb would write the companion instead.
Proposed-edit: none in this change; `## Residuals` gains "In companion mode an issue verb given a target
pull-request number addresses the companion's item of that number, and `/milestones`, `/assignees` records read the
target (GitHub Issues API) → ledger."

A+B: 0
Verdict: READY
