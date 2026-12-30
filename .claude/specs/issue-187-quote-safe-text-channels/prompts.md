# Prompts — issue #187: free text holding quotes reaches both forge wrappers intact from any shell

This spec is worked by the autonomous backlog run that `/auto-work` started: the issue-work orchestrator claimed
issue #187 and dispatched the spec author with no further conversation. No operator message was exchanged during the
spec, so the prompts below are the whole record of what drove it, in the order they were given.

1. The request that started the review of how the wrapper scripts handle quotes in string parameters, which produced
   `docs/reports/string-parameter-quoting-review-2026-12-27.md` and, through it, this issue (quoted in issue #187's
   `## Ask`):

   > We need to have the ability to pass str parameters to our wrapper scripts and it is a common weakness that quotes in these str items are improperly handled.

2. The operator's routing of that review's findings (report `## Routing`, quoted in issue #187's `## Ask`):

   > File the issues only

3. The command that started the autonomous backlog run working this issue:

   > /auto-work

The orchestrator's answers to the issue's open questions are its decision-log entries DL-001 to DL-004
(`decisions/decision-log.md`); the spec's own open choices are listed under `## Decisions needed` in `design.md`.
