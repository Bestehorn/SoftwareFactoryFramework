# Security review — issue #84 design, iteration 4 (delta cdc3c73..a597891)

Lane: security-reviewer. Subject: the changed regions of `design.md`. `git diff --stat cdc3c73 a597891` lists that
file alone, so `requirements.md` did not change. This lane raised no iteration-3 finding, so there is no fix site to
verify.

## Changed regions

- D5, the GitLab unit. `registry.pages` yields items, not pages: `gitlab_api/transport.py` `Transport.pages` runs
  `yield from _page_items(...)` and computes the next URL only after the previous page's items are used up, which
  confirms the citation. So each item scope's lists are one per answered item. Each one passes through
  `Filters.admits` before it becomes a hit, so a GitLab item outside a filter still prints nothing. Every page,
  including a `Link` `rel="next"` target taken as given, goes through `Transport._send`. That method refuses a URL
  off the configured origin before sending (`GitLabAPIError` "refusing … its origin … is not the destination"), so
  the per-item unit sends the token nowhere new.
- D5 Notes, "taken `MAX_PER_PAGE` at a time". The chunk bound equals the old per-page bound, so each parent list's
  `iids` still holds at most `MAX_PER_PAGE` values taken from the forge's answer, and the read is the same project's
  `plan#…` / `ai-coding#…` list. A note whose parent the filters refuse is still dropped.
- The AC-3.1 example and D6. With `--limit 1` the driver holds `limit + 1` hits after round one, so a notes chunk
  of system notes only (all dropped before any parent read) adds no request beyond its first page. This agrees with
  D2's "fetches a page only when the previous one is used up" and with D6 step 2. No request is added past D6's
  bound.
- D3 `--author` row: "`<slug>[bot]` for an app" is deleted, and the Residuals gain a line for GitHub App authors.
  This is help text. The value still reaches `q` only as `author:<LOGIN>`, and `Filters.admits` still compares it
  with `user.login`. An `app/<slug>` value therefore drops every item: the check fails closed and never widens the
  search. § Security Considerations "The query" stays true.
- D5 `issue.py` `_verify_claim` (exact `label in labels`, confirmed in `gitlab_api/commands/issue.py`) is citation
  text only.
- The AC-1.4 property now runs `Filters.admits` for both `fold_labels` values. That covers the GitHub re-check the
  iteration-1 B6 fix depends on, under the setting GitHub uses.
- D2's "D5 gives GitLab's lists" is a cross-reference and touches no trust boundary.

No A or B finding.

CLEAN
