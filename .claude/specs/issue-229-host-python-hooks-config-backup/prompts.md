# Prompts — issue #229

The conversation that drives this spec, in order.

## 2027-01-01 — operator

> /auto-work

The backlog run selected #229 (filed from #209's answers) once #191 had merged; it has no open dependency.

## 2027-01-01 — operator, on #209 (answers given after #209 closed as PR #218)

> A1 (repair at session start): "Repair automatically (Recommended) — Sets the hooks path itself, only when it is
> wrong. Backs up .git/config first and restores it if the write damages it. No worker ever starts without hooks."

> A2 (how a hook starts Python): "We should have a mechanism that checks if python is installed. IN general, we
> should use python and not some versioned command like "python". The agent should try to execute the hook script
> with whatever prefix for "python" that works. We should not hard-code commands like "python3". The agent that
> installs or modified the framework should have the ability to determine which command is correct for installing
> the hooks."

> A3 (a system tool's hooks): "Replace them"

> A4 (#209 and #179): "209 first, 179 reuses (Recommended)"

## 2027-01-01 — orchestrator

Claimed #229 on branch `issue-229-host-python-hooks-config-backup`, tier M as the issue states, and dispatched three
research questions: how one tracked hook file can start a per-host-selected Python command (including Git 2.54's
`hook.<name>.command`), the backup-verify-restore procedure of the sibling project's `set_hooks_path_safely`, and a
map of today's hook interpreter, setup script, session-start gate and their tests.
