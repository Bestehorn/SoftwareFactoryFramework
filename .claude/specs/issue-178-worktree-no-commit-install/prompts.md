# Prompts — issue #178

## 2026-12-31 — the run

User (the /auto-work command): work the open-issue backlog autonomously, end to end, following `.claude/agents/issue-work-orchestrator.md`.

Assistant: selected #178 (unblocked: N1 and N2 closed), claimed it, tier M; spec at `.claude/specs/issue-178-worktree-no-commit-install/`.

The issue's own ask (verbatim, from #178): "In the no-commit mode the framework files are untracked. A linked worktree is a fresh checkout, so the per-issue worktree the framework creates off `origin/<main>` holds no `.claude/hooks`, `.claude/rules`, `scripts/` or local settings file. In that mode a worktree the framework creates must carry a working install, placed by a copy or link step after `git worktree add` and removed with the worktree. Claude Code only (Kiro is undecided on #166)."

> Split 166 into child issues using the issue intake agent
