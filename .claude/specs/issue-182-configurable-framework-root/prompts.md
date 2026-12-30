# Prompts — issue #182

## 2026-12-29 — the run that picked the issue

User message (the command that started the autonomous run):

> /auto-work

The command text: "Work this project's open-issue backlog AUTONOMOUSLY, end to end, following
`.claude/agents/issue-work-orchestrator.md` exactly."

The run selected #182 from a fresh snapshot: its own `Depends on` line reads "none", and it
blocks #174, #175, #185 and #186 (stage 2 of #166).

## The issue's ask, verbatim (body of #182)

> Stage 2 prerequisite. Every root the framework reads is fixed. For a companion repository it
> must tell apart the target clone (the code being changed) from the framework root (state, work
> products, configuration, credentials) and read the second from one configured location. Scoped
> to Claude Code.

> Split 166 into child issues using the issue intake agent

## Operator decisions on the parent that bind this child (#166, 2026-12-28)

> In scope, as its own child issues (Recommended)

(Kiro: its own children; #193 carries the Kiro side of the framework root.)

> Team from stage 1

> Companion CI, local runs in stage 1
