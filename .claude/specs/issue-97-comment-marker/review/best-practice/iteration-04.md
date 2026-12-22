# Best-practice review — issue #97, design iteration 04 (delta 78dba56..4fe8de2, requirements.md § Residuals)

No documentation MCP server covers GitHub, GitLab or CommonMark/GFM; the sources below are the official web
documentation, fetched 2026-12-22, and the worktree's `docs/api-reference/`.

The shortened residual claims still match their documentation:

- Quick actions: "GitLab runs and removes a note's quick actions before saving it" restates the Notes API "Note body
  normalization" item "Runs and then removes any quick actions" (https://docs.gitlab.com/api/notes/, confirmed in
  iteration 03 today). "Keeps only the comment marker" still follows, because the marker line opens with `<!--`, not
  `/`, so it is no quick action (the rationale DL-005 now carries). The `/spend` pointer holds:
  `clients/claude/rules/issue-tracking.md` § Metadata, "Time tracking", reads "e.g. GitLab `/spend`".
- Unclosed fence: GFM 0.29-gfm §4.5 is "Fenced code blocks" and reads "If the end of the containing block (or
  document) is reached and no closing code fence has been found, the code block contains all of the lines after the
  opening code fence until the end of the containing block (or document)" (https://github.github.com/gfm/). GitLab
  Markdown § Inline HTML, "Comments in code blocks": "HTML comments inside code blocks are treated as literal text and
  are displayed" (https://docs.gitlab.com/user/markdown/). The marker is appended after the text (requirements.md
  glossary "Marked text of T"), so a body ending in an unclosed fence shows it on both forges, as the line says.
- Unmarked list: no item was dropped. The operation ids match `docs/api-reference/github/rest/pulls.md`, and
  `addDiscussionComment` is unchanged from the iteration that passed it.

### BP-D1 — "review-request comments" names an API that carries no comments
Severity: D
Location: requirements.md § Residuals, first item
Defect: GitHub files `pulls/request-reviewers` and its siblings under "Review requests"
  (https://docs.github.com/rest/pulls/review-requests), which take no comment text; the comments meant are the
  `comments[]` objects (`comments[].body`) in the `pulls/create-review` request body
  (`docs/api-reference/github/rest/pulls.md`, `pulls/create-review`).
Material-because: wording only; the residual adds no scope either way.
Proposed-edit: replace "review-request comments" with "the `comments[]` of a `pulls/create-review` request".

CLEAN
