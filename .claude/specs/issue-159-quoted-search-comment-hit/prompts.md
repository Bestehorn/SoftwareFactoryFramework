# Prompts — issue-159-quoted-search-comment-hit

## 2026-12-26 — operator

> Is the quoted-phrase comment label in issue search filed as an issue on the backlog? If not, then use the issue intake
> agent to file it.

It was not on the backlog; it was filed as issue #159, "Name the comment when a quoted issue search matches only a
comment", whose ask quotes this request.

## 2026-12-26 — operator

> /auto-work

Work the open backlog autonomously. This run works issue #159; its body is the ask.

## 2026-12-26 — issue-work-orchestrator

Probed GitHub's raw text matches for quoted phrases that only a comment holds (issue #159 comment), classified the
issue tier S and recorded the design in `decisions/decision-log.md` (DL-001 to DL-003): a text match with a null
`object_type` is attributed to the comments of its item whose body holds the fragment's phrase, compared on letters and
digits, read with `issues/list-comments`; the `matched` vocabulary and the GitLab adapter are unchanged.

## 2026-12-26 — spec-author

Wrote `change.md` from the ask and that design.
