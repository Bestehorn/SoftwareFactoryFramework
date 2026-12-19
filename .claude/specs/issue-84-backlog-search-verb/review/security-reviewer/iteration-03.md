# Security review — issue #84 design, iteration 3 (delta b74ea62..affd6c6)

Lane: security-reviewer. Subject: the changed regions of `requirements.md` and `design.md`. This lane raised no
iteration-2 finding, so there is no fix site to verify.

## Changed regions

- D2 `SearchForge.searches`, each search now an iterator over its pages, with one list of hits per page that can be
  empty. A page whose answers all drop no longer makes the iterator read further pages by itself. D6 decides each
  further page ("only while the driver holds fewer than `limit + 1` hits"). When a GitHub filter value is read as
  extra terms, every page comes back empty, but the read is still bounded: D4 "never asks for a page after the one
  holding the item at the per-search result cap" (`SEARCH_RESULT_CAP`). Every page still goes through
  `Transport.page_responses` with `allowed_origin=API_ROOT` (D2, § Security Considerations "Credential"). `complete`
  still reads only for printed hits, so a dropped item gets no `issues/get-comment` read. Nothing in the restatement
  widens a read or moves the credential.
- D4 `is:pull-request` replacing `is:pr`, in two places, and the AC-1.1/AC-1.2 entries and AC-1.2's parenthesis. This
  is a constant the adapter writes after `repo:<owner>/<repo>`, so no caller value reaches it. `github_item_hits`
  step 1 takes a hit's kind from the item (`pull_request` present), not from the search that answered it. So a
  qualifier misread by GitHub cannot label an item with the wrong kind. The `QUERY` widening residual is unchanged,
  and this change does not contradict it.
- D5 `Filters.admits(fold_labels=)`: true on GitHub, false on GitLab. On GitHub the qualifier is case-insensitive, so
  the casefolded comparison is the filter's own meaning. On GitLab the comparison is exact (stricter), and every
  GitLab filter runs locally. Either way the check only removes items from a forge's answer, so neither setting can
  widen a search. Iteration 1 B6 relied on this guarantee: an injected `--label` (holding `"`) or `--author`
  (holding a space) admits only an item whose label or login equals the whole value. The AC-1.4 GitHub entry now
  forces that drop: the fake answers an item whose `labels[].name` or `user.login` is not the value, and no hit is
  printed. § Security Considerations "The query" stays true under the per-forge label rule.
- D3 `--author` row (`user.login` spelling, `<slug>[bot]` for an app): this is help and meaning text. The value
  still reaches `q` only as `author:<LOGIN>`, and the local re-check still applies.
- D10 GitHub `push_branch`, which now names its file and commit message from the branch as GitLab's
  `_branch_file` (`forge/<branch>.txt`) and `BRANCH_COMMIT_MESSAGE` do. The branch is a test constant
  (`forge-pull-request`, `forge-search-pull-request`), so the path is not under `credentials/` or
  `.github/workflows/`. The push stays `authenticated=True` (`test/forge_gitlab/ephemeral.py` `push_branch`;
  `test/forge/forge_subcommands.py` `_push_branch`), so no token appears on a command line or in a message.
- The requirements edits (the change history, AC-1.2's qualifier, AC-2.5's created-time form) and the Testing
  Strategy forge row touch no trust boundary. Created ends still reach `q` only as normalised instants (D4).

No A or B finding.

CLEAN
