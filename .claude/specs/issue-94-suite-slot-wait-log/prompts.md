# Prompts — issue #94

## 2026-12-22 — the operator

`/auto-work` (2026-12-22): work the entire open backlog autonomously, end to end, per
`.claude/agents/issue-work-orchestrator.md`. The run selected issue #94
(https://github.com/Bestehorn/SoftwareFactoryFramework/issues/94) after #96 closed. The issue body is the ask.

## 2026-12-23 — the orchestrator

Selected #94 from a fresh snapshot. It has no open blocked-by edge, it unblocks K1 (#107), and it needs nothing
from the operator, unlike #99 (the CodeBuild runner role) and #100 (a token scope). I claimed it, classified it
tier M as its body states, and derived the spec from the issue body and the current `suite_semaphore.py`.
