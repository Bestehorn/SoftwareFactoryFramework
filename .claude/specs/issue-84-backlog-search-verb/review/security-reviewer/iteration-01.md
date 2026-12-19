# Security review — issue #84 design, iteration 1

Lane: security-reviewer. Subject: `requirements.md`, `design.md` at 873eba2 (D2 to D5, D8 to D10, `## Security
Considerations`).

Checked against the code and found to hold, so not raised as findings:
- Refusals come before the credential and any request. `github_wrapper.main` runs `_parse` before `_load_token`, and
  `gitlab_wrapper._run` runs `parse_args` before `_load_config`. The filter-with-`--kind commit` refusal runs in the
  handler before any send. The ephemeral guard runs before every handler (`main`; `_run`), the new verb included.
- No URL from an answer is fetched. The GitHub comment id is the digits of `object_url`, read through
  `issues/get-comment` with the configured owner and repo. `registry.expand` percent-encodes it and refuses `.`/`..`.
  The GitLab commit is read through `create#retrieve-a-commit`, its `:sha` encoded the same way. `html_url`, `web_url`
  and the constructed `#note_<id>` URL are only printed. Both `_send`s refuse an off-origin URL, `link` targets
  included.
- `QUERY` travels as an encoded query value (`urlencode`; GitLab `join_pairs`), never in a path. Every record is a
  `GET`. `print_json` uses `json.dumps` defaults (ASCII-escaped), and no body or text-match fragment is printed.

### B1 — GitHub filter values are spliced into `q` unescaped, so a value becomes more qualifiers, `repo:` included
Severity: B
Location: design.md § D4 (`q`: `label:"<NAME>"`, `author:<LOGIN>`), § D5 (`Filters.admits`), § Residuals ("A label
name holding `"`…"), § Security Considerations "The query"; requirements.md AC-1.4
Defect: D4 writes `--author` into `q` without quotes, and `--label` inside `label:"…"` with no handling of a `"`. A
value that holds white space or a `"` therefore reaches GitHub as further terms and qualifiers. GitHub reads
unquoted white space as a term boundary (docs.github.com "Searching issues and pull requests": "Use quotations around
multi-word search terms"). Listed `repo:` qualifiers search every repository they name (`is:open is:pr repo:<repo 1>
repo:<repo 2> …`, stackoverflow.com/questions/52045709). So `--author "alice repo:other/x"` prints alice's items from
both repositories on GitHub. GitLab compares the same value exactly (D5) and prints nothing.
Material-because: AC-1.4 — on GitHub the verb prints hits whose item does not carry the label, or was not opened by
the user named. Security: a filter value can widen the search to every repository the token can read, private ones
included.
Proposed-edit: in D5, replace "so all three filters run locally on GitLab." with "so all three filters run locally on
GitLab. On GitHub the qualifiers narrow the forge's answer, and `Filters.admits` then runs on every answered item as
well, against its `labels[].name`, `user.login` and `created_at` (required keys of the search item:
docs.github.com/en/rest/search/search). So a filter value that GitHub reads as more than one term admits no item, as
on GitLab." In § Correctness Properties AC-1.4, add to the GitHub bullet: "an `--author` holding a space and a
`--label` holding `"` print no hit, as on GitLab." Delete the Residuals line "A label name holding `"` cannot be
written inside the `label:"…"` qualifier as D4 sends it." In § Security Considerations "The query", append: "A GitHub
filter value is checked again by `Filters.admits` (D5), so it cannot widen the search."

### C1 — A `QUERY`-widened hit names another repository's number, and no hit key says so (residual)
Severity: C
Location: design.md § D8, § D4 `complete`, § Residuals ("A qualifier in `QUERY`, a `repo:` one included…"); D9 G.4
Defect: The residual names the widening but not what follows from it. D8 has no repository key, so a hit from another
repository prints a `number` that reads as this repository's. G.4's open-match branch ("Post the new evidence as a
comment on THAT issue", `clients/claude/agents/issue-intake-agent.md`) would then act on this repository's issue of
that number. A widened comment hit also makes `complete` read `issues/get-comment` for another repository's comment id
under this repository's path. Keeping hits inside the repository by `repository_url` would be a new mechanism, so it
stays out of this change.
Proposed-edit: extend that Residuals line with: "Such a hit's `number` and `comment_id` belong to the other
repository, which no hit key names, and `complete` reads that comment under this repository's path."

### C2 — `Transport.page_responses` does not state the origin check that protects the token
Severity: C
Location: design.md § D2 (`Transport.page_responses`), § Security Considerations "Credential"
Defect: The new public method "follows each `rel="next"` target as given". The design never says that each page goes
through `_send` with `allowed_origin=API_ROOT`. That check is the one that refuses a `link` target on another origin
before the token is sent (`github_api/transport.py` `_send`, `_page_items`). Only the shared private generator implies
it.
Proposed-edit: in D2, after "follows each `rel="next"` target as given", insert ", and sends every page through `_send`
with `allowed_origin=API_ROOT`, so a target off that origin is refused before the token is sent". In § Security
Considerations "Credential", append: "`Transport.page_responses` holds every page, each `link` target included, to
`API_ROOT`'s origin."

NOT-CLEAN (0 A, 1 B)
