# Prompts — issue #173

## 2026-12-29 — the run that picked the issue

User message (the command that started the autonomous run):

> /auto-work

The command text: "Work this project's open-issue backlog AUTONOMOUSLY, end to end, following
`.claude/agents/issue-work-orchestrator.md` exactly."

The run selected #173 from a fresh snapshot: its `Depends on` line reads "nothing; independent of
#168", and no tracker dependency or sub-issue is open.

## The issue's ask, verbatim (body of #173)

> A release is today an annotated tag `vYYYY.MM.DD[.N]` pushed by hand. Its message is the only
> release note; no procedure is documented, nothing checks the tag, and there are no release objects
> and no workflow that reacts to a tag. Release the framework through a workflow that checks the tag
> and publishes a GitHub release with notes of a fixed shape, and have the update issue show them: an
> operator in `ask` mode decides on them.

> File it

> Operator's precondition, not a work item: tag protection (a ruleset) and immutable releases are
> switched on by hand; both are off today. While they are off the workflow must not assume that a tag
> cannot move or that a release cannot be edited.
