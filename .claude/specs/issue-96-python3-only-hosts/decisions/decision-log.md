# Decision Log

## DL-001 — 2026-12-23T03:02:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M, kind FEATURE: the Claude exec-form registration, the Kiro descriptor strings and both setup
prompts, with one design choice (where the per-host interpreter is recorded).
**Driver:** issue #96 `Tier:` line and Ask; `proportionality.md` (several components, a design choice).
**Alternatives considered:** tier S — rejected, the ask names a design choice the spec must settle.
**Evidence:** issue #96 body; `docs/reports/fleet-implementation-plan-2026-12-20.md` §5 F4.
**Supersedes:** none
**Artifacts touched:** prompt.md, prompts.md, qa_log.md

## DL-002 — 2026-12-23T03:20:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The shared `.claude/settings.json` keeps naming `python`; a host whose resolver answer is another
interpreter records per-host framework entries naming it in `.claude/settings.local.json`, written by
`hooks.py registration --local`, and those entries step aside whenever `python` resolves.
**Driver:** issue AC-1/AC-2; Claude Code hooks "merge across files rather than replacing each other", have no
per-platform field, and a command that fails to start is a non-blocking error (code.claude.com hooks,
settings-reference `hooks`).
**Alternatives considered:** `python3` in the shared file — fails on this Windows host, whose only `python3` is the
Store alias (`where python3` → `WindowsApps\python3.exe`); both names in the shared file — a failing entry and its
notice on every host; framework entries only in the local file — Windows worktree sessions read the worktree's own
local file, absent in a fresh worktree, so they would run ungated; an absolute path or a shebang script —
host-specific, or not runnable in exec form on Windows (`.exe` required).
**Evidence:** code.claude.com/docs/en/hooks (Exec form; Exit code output; Hook handler fields), /settings (local file
in a worktree, v2.1.211), /settings-reference (`hooks`); `where python3` output on this host, 2026-12-23.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-003 — 2026-12-23T03:22:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The Kiro descriptor strings are built by the same builder from the same shared interpreter and keep
`python`; a Kiro host must resolve `python`, which `setup-kiro.txt` checks through the one resolver before installing.
**Driver:** issue AC-3/AC-4; Kiro has no per-host layer for an agent's hooks (workspace agent wins whole-file; hook
files merge across all agents and carry no agent or platform field), commands are shell strings with no argv form,
and a non-zero `preToolUse` exit blocks the tool in V3.
**Alternatives considered:** a global `~/.kiro/hooks/` file — runs for every agent and cannot silence the failing
inline entry, which would block; `python3 … || python …` — loses a block's exit 2 when the second name is missing; a
shim script per OS in `.kiro/hooks-bin/` — a shell script in the hook path and an unverified Windows shell.
**Evidence:** kiro.dev/docs/cli/hooks (action schema, PreToolUse "the tool invocation is blocked"),
/docs/configuration (agents: project wins; hooks: all scopes merged), /docs/custom-agents/configuration-reference (no
`args`).
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md
