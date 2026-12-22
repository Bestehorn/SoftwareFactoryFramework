# Requirements — issue #97: mark every comment the framework writes with a hidden marker

Tier: M. Kind: FEATURE. Scope: `prompt.md` and DL-001.

## User Prompts

1. Operator, 2026-12-22: "/auto-work"
   The run selected issue #97; the issue body is the ask (`prompt.md`), and no question was put to the operator.

## Overview

Claim records and the fleet board must be able to tell a comment the framework wrote from a person's, even when both
are posted with one login. This change appends one hidden comment marker, exactly once, to every issue, pull-request
and merge-request comment that the GitHub wrapper, the GitLab wrapper or the merge steward posts or edits, that holds
a character other than white space and that does not already carry it, and gives each wrapper package one function
that reports whether a comment body carries it. Answer detection does not use the comment marker, and no consumer of
the reader (claim records, the board, answer acceptance) is part of this change.

## Glossary

- **Comment marker** — one HTML comment whose text names the framework; the same text in `github_api`, `gitlab_api`
  and `merge_steward.py`, on GitHub and on GitLab. Not the forge test marker (`sff_test_marker`).
- **Carries the comment marker** — a text carries it when the comment marker's text occurs in it.
- **Marked text of T** — T itself when T carries the comment marker or holds only white space; otherwise T with the
  comment marker added once, at the place and with the separator `design.md` fixes, and no other change to T. Every
  writer produces the same marked text of a given T.
- **Comment write** — a request that creates or edits a comment's text, its `body` member: on GitHub
  `issues/create-comment` and `issues/update-comment` (issue and PR conversation comments),
  `pulls/create-review-comment`, `pulls/update-review-comment` and `pulls/create-reply-for-review-comment`; on GitLab
  `plan#create-an-issue-note`, `plan#update-an-issue-note`, `plan#create-a-merge-request-note` (which `call` refuses),
  `plan#update-a-merge-request-note`, `create#create-an-issue-thread`, `create#add-a-note-to-an-issue-thread`,
  `create#update-an-issue-thread-note`, `create#create-a-merge-request-thread`,
  `create#add-note-to-a-merge-request-thread` and `create#update-a-merge-request-thread-note`; and the steward's
  `GitHubAPI.pr_comment` (also its `issue_comment`), `GitLabAPI.pr_comment` and `GitLabAPI.issue_comment`. Every other
  write is not a comment write.
- **GitHub wrapper** — `src/payload/scripts/github_wrapper.py` with its package `github_api/`; **GitLab wrapper** —
  `src/payload/scripts/gitlab_wrapper.py` with `gitlab_api/`; **steward** — `src/payload/scripts/merge_steward.py`.

## Requirements

### Requirement 1 — One comment marker, one reader per wrapper package (issue AC-3)

As a later fleet component, I want one function per wrapper package that says whether a comment body carries the
comment marker, so that I can tell a framework comment from a person's without knowing the marker's text.

- AC-1.1 THE packages `github_api` and `gitlab_api` SHALL each define the comment marker once and expose one public
  function that takes a comment body and returns true when the body carries the comment marker and false otherwise.
- AC-1.2 THE comment marker SHALL be one HTML comment on one line: it starts with `<!--`, ends with `-->`, holds
  neither elsewhere, and its text names the framework.
- AC-1.3 THE comment marker text of `github_api`, of `gitlab_api` and of `merge_steward.py` SHALL be identical.

### Requirement 2 — The wrappers mark every comment they post or edit (issue AC-1, AC-2)

As the fleet, I want every comment either wrapper posts or edits to carry the comment marker, whichever verb sent it,
so that no framework comment goes unrecognised.

- AC-2.1 WHEN the GitHub wrapper's `comment-issue` (`cmd_comment_issue`) or the GitLab wrapper's `issue comment`
  (`comment_issue`) posts a body that does not carry the comment marker and holds a character other than white space,
  THE wrapper SHALL send the marked text of that body, in which the comment marker occurs exactly once.
- AC-2.2 WHEN either wrapper's `call` (`github_api/commands/call.py` `cmd_call`, `gitlab_api/commands/call.py`) sends a
  comment write whose text does not carry the comment marker and holds a character other than white space, THE wrapper
  SHALL send the marked text of that text in its place, the comment marker occurring exactly once, and every other
  path, query and body value as given.
- AC-2.3 WHEN the text of a wrapper's comment write already carries the comment marker (a body read back, edited and
  sent through an update record, for one), THE wrapper SHALL send that text unchanged.

### Requirement 3 — The steward marks its comments and still reads them (issue AC-1, AC-2, AC-4)

As the fleet, I want the steward's comments to carry the same comment marker, and as the steward I want my readers to
work on marked comments, whether I or a wrapper marked them, so that landing, queue and claim records survive the
change. (The steward's `enqueue` posts `merge-steward: queued PR #<n>` on the PR; agents post that line and the
`merge-steward: claim-started` line of their hand-off note through the wrappers.)

- AC-3.1 WHEN `GitHubAPI` or `GitLabAPI` `pr_comment` or `issue_comment` posts a text that does not carry the comment
  marker and holds a character other than white space, THE steward SHALL send the marked text of that text, in which
  the comment marker occurs exactly once.
- AC-3.2 WHEN that text already carries the comment marker, THE steward SHALL send it unchanged.
- AC-3.3 WHEN a steward reader of comment texts — `last_landing` (`LANDED_RE`), `claim_started` (`CLAIM_STARTED_RE`),
  `LANDED_PR_RE` in `landing_of` and `check_handoff`, `QUEUED_RE` in `_prs_in_flight` and `check_handoff`, and
  `wait_landed`'s selection of the comments that start with `merge-steward:` — reads the marked texts of a sequence of
  comments, it SHALL return or select what it does for the comments themselves, as
  `src/payload/test/test_merge_steward.py` shows, a hand-off note whose last line is its `claim-started` line included.

### Requirement 4 — The forges keep the comment marker and do not show it (issue AC-5)

As an operator reading an issue, I want the comment marker to stay invisible, and as the fleet I want it to survive
the round trip through the forge, so that marking changes nothing a person sees.

- AC-4.1 WHEN the GitHub forge suite (`test/forge/`) posts a comment with `comment-issue` on its ephemeral `sff-test-*`
  repository, the comment the post returns and the comment `get-issue-comments` reads back SHALL each have the marked
  text of the given body as its body, and the `github_api` reader SHALL return true for it.
- AC-4.2 WHEN the GitLab forge suite (`test/forge_gitlab/`) posts a note with `issue comment` on its ephemeral
  `sff-test-*` project, the note the post returns and the note read back through the GitLab wrapper SHALL each have the
  marked text of the given body as its body, and the `gitlab_api` reader SHALL return true for it.
- AC-4.3 WHEN a forge suite reads the forge's rendering of a comment of AC-4.1 or AC-4.2 through the wrapper, the
  visible text of that rendering (its HTML with every tag and HTML comment removed and its character references
  decoded) SHALL NOT contain the text between the comment marker's `<!--` and `-->`.
- AC-4.4 THE forge suites of AC-4.1 to AC-4.3 SHALL run in the `forge` and `forge-gitlab` jobs of
  `.github/workflows/ci.yml`; they are this change's end-to-end check.

### Tests whose expectation changes

Each pins the posted body to the given body today and SHALL pin it to the marked text instead — updated to the new
behaviour, never weakened: `src/payload/test/github_wrapper_fixtures.py` `_comment_issue_cases` (a deliberate
deviation from the fork, so `GoldenCase.c_only` for `test/test_github_wrapper_fork_parity.py`);
`src/payload/test/test_gitlab_wrapper_compat.py` `issue_create_cases` case `issue-comment`;
`test/forge/forge_subcommands.py` `test_an_issue_round_trip`; `test/forge/forge_issue_search.py` `_commented_issue`;
`test/forge_gitlab/forge_subcommands.py` `test_an_issue_and_label_round_trip`; `test/forge_gitlab/forge_records.py`
`test_the_issue_and_note_records`; `test/forge_gitlab/forge_issue_search.py` `search_backlog`.

## Unchanged behaviour

- UB-1 Every write either wrapper or the steward sends that is not a comment write — a title or description
  (`create-issue`, `update-issue`, `checklist`, `create-pr`, `issue create`, the steward's `issue_create` and
  `issue_set_body`), the review `approve-pr` submits, and every other record `call` sends — SHALL CONTINUE TO carry its
  text exactly as given.
- UB-2 A comment write that sends no `body` member (a GitLab thread-note update that only resolves the thread) SHALL
  CONTINUE TO send no `body` member.
- UB-3 Both wrappers SHALL CONTINUE TO print the forge's response to a comment write as the forge returned it.
- UB-4 `call` SHALL CONTINUE TO refuse, with the same exit and message and before any request, every call it refuses
  today (`GATED_OPERATIONS`, `plan#create-a-merge-request-note` included; `DESTRUCTIVE_OPERATIONS`; `check_call`; and
  their GitLab counterparts).
- UB-5 The steward SHALL CONTINUE TO find its `STREAK_MARK`, `CULPRIT_MARK` and `VERDICT_MARK` marks and its
  `merge-steward: landed <sha>` lines in a marked comment, and so to skip each repeated comment it skips today
  (`after_red_train`, `_note_red_streak`, `verify_issue`, `after_landing`, `record_issue_landings`).
- UB-6 Both wrappers' `issue search` SHALL CONTINUE TO find a posted comment by a word of its given body, as
  `test/forge/forge_issue_search.py` and `test/forge_gitlab/forge_issue_search.py` show.

## Residuals

- Not comment writes here, left unmarked: PR review bodies (`approve-pr`, `pulls/create-review`, `pulls/update-review`,
  `pulls/submit-review`) and the comments a review request carries; GitLab draft notes; comments on commits, gists,
  security advisories, snippets and epics; GitHub Discussion comments (`graphql/addDiscussionComment`); issue, PR and
  MR descriptions. Marking any of them needs its own decision, routed per `issue-filing-discipline.md`.
- The comment marker line is not a quick action (GitLab: each quick action "starts with a forward slash (`/`) and must
  be entered on a separate line", https://docs.gitlab.com/user/project/quick_actions/). GitLab "Runs and then removes
  any quick actions" and "Removes trailing whitespace" before saving a note ("Note body normalization",
  https://docs.gitlab.com/api/notes/), so the comment marker is the only content left of a note made only of quick
  actions; whether GitLab then saves and shows that note is undocumented. No wrapper or steward code composes a quick
  action (time spent goes through `add_spent_time`), but `clients/claude/rules/issue-tracking.md` names GitLab
  `/spend`, so an agent's `issue comment` body can be one.
- A body whose last fenced code block is not closed shows the comment marker inside that block on both forges (GFM
  spec §4.5, https://github.github.com/gfm/; GitLab: "HTML comments inside code blocks are treated as literal text and
  are displayed", https://docs.gitlab.com/user/markdown/); the forge suites post a plain body.
- A non-string `body` member given to `call` with `-F` is not a text and is sent as given.
- Comments posted before a release carrying this change have no comment marker; how a consumer treats them is that
  consumer's spec (claim records, the board, answer acceptance).
- No comment writer outside the two wrappers and the steward was found in `src/` or `templates/`.
