# Best-practice review — issue #97, design iteration 02 (delta e142ca1..e9b61d1)

No documentation MCP server covers GitHub, GitLab or the Python standard library; the sources below are the project's
API reference, the worktree's code and the official web documentation, fetched 2026-12-22.

The delta's other technical claims hold against their sources: `HTMLParser.feed`/`close` and the base `handle_comment`
that "do[es] nothing" (https://docs.python.org/3.9/library/html.parser.html); the GFM §4.5 and GitLab code-block
quotes of the unclosed-fence residual (checked in iteration 01); the GitHub comment-editing claim ("anyone with write
access to a repository can edit comments on ... pull requests", the edit history "showing the user and timestamp for
each edit", https://docs.github.com/en/communities/moderating-comments-and-conversations/managing-disruptive-comments);
`plan#create-a-snippet-note` is a `POST` record with a required `body` body parameter (`gitlab_api/families/plan.py`,
`docs/api-reference/gitlab/rest/plan.md#create-a-snippet-note`), in neither `GATED_OPERATIONS` nor
`DESTRUCTIVE_OPERATIONS`, so UB-1's GitLab negative can send it; `enqueue` posts `QUEUED_LINE` through `pr_comment` and
`wait_landed` prints `said[-1][:600]` after its `returned:` line (`merge_steward.py`). The whitespace-only rule is also
consistent with GitLab's note normalization, which strips trailing white space before saving: a marked whitespace-only
body would have reached it as a body whose only content is the comment marker.

### C1 — The quick-action residual calls documented behaviour undocumented and leaves out the fleet's `/spend`
Severity: C
Location: requirements.md § Residuals (the quick-action line)
Defect: GitLab's Notes API documents that before saving a note on an issue, merge request, epic or commit it "Runs
  and then removes any quick actions" and "Removes trailing whitespace, including trailing newlines" ("Note body
  normalization", https://docs.gitlab.com/api/notes/). So what GitLab keeps of the body of a note made only of quick
  actions followed by the marker is documented: the comment marker is all that is left. Only whether GitLab then saves
  and shows such a note is undocumented. Also, "no wrapper or steward code composes a quick action" is true of the
  code, but the product rule `clients/claude/rules/issue-tracking.md` (Metadata, "Time tracking") tells agents to
  record time "e.g. GitLab `/spend`", so an agent's `issue comment` body can be a quick action.
Material-because: this only makes a residual more precise. No acceptance criterion breaks: the forge suites post no
  quick action, and the wrapper records time through `add_spent_time` (`gitlab_wrapper.py` module comment).
Proposed-edit: replace that residual with "- The comment marker line is not a quick action (GitLab: each quick action
  "starts with a forward slash (`/`) and must be entered on a separate line",
  https://docs.gitlab.com/user/project/quick_actions/). GitLab runs and removes a note's quick actions before saving it
  ("Note body normalization", https://docs.gitlab.com/api/notes/), so a note made only of quick actions keeps the
  comment marker as its only content; whether GitLab then saves and shows that note is undocumented. No wrapper or
  steward code composes a quick action (time spent goes through `add_spent_time`), but `issue-tracking.md` names GitLab
  `/spend`, so an agent's `issue comment` body can be one."

CLEAN
