# Best-practice review — issue #97, design iteration 03 (delta e9b61d1..78dba56)

No documentation MCP server covers GitHub, GitLab or the Python standard library; the sources below are the official
web documentation, fetched 2026-12-22, and the worktree's code.

Fix sites confirmed applied:

- BP-C1 (requirements.md § Residuals, the quick-action line): the two quotes match the GitLab Notes API's "Note body
  normalization" list verbatim ("Runs and then removes any quick actions"; "Removes trailing whitespace, including
  trailing newlines" — the spec quotes its leading clause), https://docs.gitlab.com/api/notes/, which applies them to
  "notes sent through any API, including the Discussions API" and saves "Notes on snippets and wiki pages ... as
  sent". So the comment marker as the only content left of a quick-action-only issue or MR note is documented, and
  only whether GitLab then saves and shows it stays undocumented, as the residual now says. The `/spend` claim holds:
  `clients/claude/rules/issue-tracking.md` § Metadata, "Time tracking", reads "e.g. GitLab `/spend`".
- SEC-D1 (design.md § Security): the GitLab citation holds — "Comments and threads", § "Edit a comment": "Anyone with
  the Maintainer or Owner role can also edit a comment made by someone else", https://docs.gitlab.com/user/discussions/.
  The added "unless the edit removes it" is consistent with both forges' edit documentation, which keep the author.

The rest of the delta adds no external-technology claim. The whitespace-only test examples are implementable as
written: `cmd_comment_issue` sends `resolve_body`'s value with only a `None` check (`github_api/commands/_common.py`
`resolve_body`, `github_api/commands/issues.py` `cmd_comment_issue`), and `comment_issue` passes `args.body` unchanged
(`gitlab_api/commands/issue.py`), so `--body " "` reaches the fakes as `" "`. The Overview and Operability restatements
agree with the glossary's "Marked text of T" and AC-2.3. Nothing in the delta contradicts text that earlier iterations
passed.

CLEAN
