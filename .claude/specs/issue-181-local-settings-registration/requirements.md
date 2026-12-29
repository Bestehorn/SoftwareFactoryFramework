# Requirements — issue #181: register and check the hook gates from the local settings file

Tier: M (DL-001). Kind: FEATURE. Scope: the Claude Code hook registration commands and checks of `src/hooks/hooks.py`
(`local_registration`, `registration_check`, `selftest` and their helpers), read against
`hooklib.local_settings_file`, and their tests in `src/hooks/tests/`.

## User Prompts

Copied from `prompts.md`.

> ## 2026-12-27 — the operator (the ask of parent #166, which issue #181 carries)
>
> Split 166 into child issues using the issue intake agent

> ## 2026-12-27 — the operator (starting this run)
>
> /auto-work

## Overview

In a no-commit install the gates are registered in the local settings file, not in the tracked
`.claude/settings.json` (#166 AC-3). Today no command writes a registration that works there on every host:
`registration --local` writes only the per-host record, which exists only where the hook interpreter is `python3` and
steps aside where it is `python`. `registration --check` reads only `.claude/settings.json` (absent: exit 2), and on a
`python` host `selftest` passes where no file registers the hooks, with one WARN. The checks need no mode record: they
judge the file that registers (DL-002). A registration in both files is drift (DL-003).

## Glossary

- **Hook interpreter** — the answer of `hooklib.hook_interpreter`: `python`, else `python3`.
- **Local settings file** — the file `hooklib.local_settings_file` names for the checkout: on macOS and Linux in a
  linked worktree the main checkout's `.claude/settings.local.json`, otherwise the checkout's own.
- **Framework entry** — a settings hook entry holding a hook whose `args` hold `hooks.LAUNCHER`, or whose `command`
  or `args` name the dispatcher path `.claude/hooks/hooks.py` (with `/` or `\`).
- **Launcher hook** — a settings hook whose `args` hold `hooks.LAUNCHER`. A **per-host hook** is one whose `args` end
  with `--per-host`; a **no-commit hook** is one whose `args` end with `--no-commit` (DL-004).
- **Committed install** — a checkout whose `.claude/settings.json` holds a framework entry.
- **Per-host record** — the per-host hooks of the local settings file, as issue #96 defined them.
- **Full local registration** — one entry per event `hooks.py registration` prints, each holding one no-commit hook
  that names the hook interpreter as `command`, in the local settings file.

## Requirements

### Requirement 1 — record the registration in the local settings file (issue AC-1)

As an operator of a repository that accepts none of the framework's files, I want one command to register the gates in
the local settings file, so that every gate runs without a commit to the repository.

- **AC-1.1** WHEN `hooks.py registration --local --no-commit` runs, THE command SHALL leave the full local registration
  for the hook interpreter in the local settings file, whether that interpreter is `python` or `python3`, and exit 0.
- **AC-1.2** WHEN `registration --local --no-commit` runs, THE command SHALL write no settings file other than the
  local settings file, and SHALL change no tracked file.

### Requirement 2 — the checks accept a current local registration (issue AC-2)

As an operator, I want the checks to pass on a no-commit install that is registered, so that a green check means the
gates run.

- **AC-2.1** WHILE `.claude/settings.json` is absent or holds no framework entry and the local settings file holds the
  full local registration for the hook interpreter, `hooks.py registration --check` SHALL exit 0.
- **AC-2.2** WHILE the same holds, `hooks.py selftest` SHALL report no WARN line and no FAIL line on the registration.

### Requirement 3 — each event runs its gates once (issue AC-3)

As an operator, I want each event to start the dispatcher exactly once, so that no gate decides twice.

- **AC-3.1** WHILE the condition of AC-2.1 holds, each event `registration` prints SHALL hold exactly one launcher hook
  across `.claude/settings.json` and the local settings file, and that hook, started as the harness starts an exec-form
  entry, SHALL run the event's gates: the PreToolUse hook blocks `git commit --no-verify`.
- **AC-3.2** IF `.claude/settings.json` holds a framework entry and the local settings file holds a no-commit hook,
  THEN `registration --check` SHALL exit 1 and its report SHALL name both files (DL-003).

### Requirement 4 — an unregistered checkout fails the checks (issue AC-4)

As an operator, I want a checkout whose gates no file registers to fail the checks, so that an ungated session is
caught before it works. In a committed install an event missing from `.claude/settings.json` stays as UB-1 judges it.

- **AC-4.1** IF `.claude/settings.json` holds no framework entry and the local settings file holds no launcher hook for
  an event `registration` prints, THEN `registration --check` SHALL exit non-zero, and its report SHALL name the local
  settings file (on Windows in a linked worktree, the worktree's own) and the command
  `<hook interpreter> .claude/hooks/hooks.py registration --local --no-commit`.
- **AC-4.2** IF the condition of AC-4.1 holds, THEN `selftest` SHALL report a FAIL line naming the same file and
  command and exit 1, on a host whose hook interpreter is `python` as on one whose hook interpreter is `python3`.

## Unchanged behaviour

- **UB-1** WHILE `.claude/settings.json` holds a framework entry, or is a file that does not parse as a JSON object,
  `registration --check` SHALL CONTINUE TO judge `.claude/settings.json` plus the per-host record with today's exit
  codes, and `selftest` SHALL CONTINUE TO report today's lines; the one exception is AC-3.2.
- **UB-2** `registration --local`, with or without `--no-commit`, SHALL CONTINUE TO keep every key and every hook of
  the local settings file it did not write; the hooks it writes are the per-host and the no-commit hooks.

## Out of scope

- The setup and update prompts' no-commit path, the install mode record and the exclusion of the local settings file
  from git (#177, N1).
- Copying the install into a linked worktree (N6).
- Kiro, which has no local settings layer for an agent's hooks (#96 DL-003).
- The user-level `~/.claude/settings.json`.

## Residuals

Listed in `design.md` `## Residuals`.
