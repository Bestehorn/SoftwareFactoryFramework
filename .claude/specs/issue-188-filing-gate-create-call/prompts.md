# Prompts — issue-188-filing-gate-create-call

## 2026-12-27 — operator

> /auto-work

Work the open backlog autonomously. This run works issue #188, "Make the filing gate judge the create call's body,
not the command text"; its body is the ask:

> The issue-filing gate judges the raw command text, not the issue-create call and its body: it refuses commands
> that create nothing and passes create calls whose body lacks the provenance lines.

## 2026-12-28 — issue-work-orchestrator

Classified the issue tier S, answered its three open questions in `decisions/decision-log.md` (DL-001 to DL-003: a
`-c` string is parsed as a command; `executePwsh` stays a residual; #130's table is not taken here) and wrote
`change.md` from the ask.
