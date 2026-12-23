# Prompts — issue #91

## 2026-12-22 — the operator

`/auto-work` (2026-12-22): work the entire open backlog autonomously, end to end, per
`.claude/agents/issue-work-orchestrator.md`. The run selected issue #91
(https://github.com/Bestehorn/SoftwareFactoryFramework/issues/91) after #94 closed. The issue body is the ask.

## 2026-12-23 — the orchestrator

Selected #91 from a fresh snapshot. It has no open blocked-by edge, and the bodies of #90, #93 and #95 name it as
their dependency, so it unblocks the most work. #92 is independent and smaller; #99 needs the operator's CodeBuild
runner role and #100 a token scope. I claimed it, classified it tier L as its body states, and derived the spec from
the issue body, the coordination report §3 and §9, and the current readers.
