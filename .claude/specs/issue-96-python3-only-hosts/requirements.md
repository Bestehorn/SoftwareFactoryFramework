# Requirements — issue #96: start every gate on hosts that have only python3

Tier: M. Kind: FEATURE. Scope: the Claude Code hook registration and its per-host record (`src/hooks/hooks.py`), one
interpreter resolver (`src/hooks/hooklib.py`), the dispatcher's start, the self-test, the Kiro descriptor strings
(`clients/kiro/agents/*.json`, `src/hooks/kiro_hooks.py`), the hook text of `prompts/setup-claude.txt`,
`prompts/setup-kiro.txt` and `prompts/update.txt`, and their tests.

## User Prompts

Copied from `prompts.md`; no question was put to the operator (`qa_log.md`).

> ## 2026-12-22 — the operator
>
> `/auto-work` (2026-12-22): work the entire open backlog autonomously, end to end, per
> `.claude/agents/issue-work-orchestrator.md`. The run selected issue #96
> (https://github.com/Bestehorn/SoftwareFactoryFramework/issues/96) after #101 closed; the issue body is the ask.
>
> ## 2026-12-23 — the orchestrator
>
> Selected #96 (no open blocked-by edge; it unblocks four fleet issues), claimed it, classified it tier M and derived
> the spec from the issue body with a research burst over the hook launch semantics of both clients and the
> interpreter names each operating system ships.

## Overview

The tracked `.claude/settings.json` is shared by every host and names `python`, so on a macOS or Linux host whose PATH
has only `python3` no registered hook starts, while `selftest` falls back to `python3` and reports a pass. Claude Code
merges hooks across settings files and has no per-platform field (DL-002), so the shared file keeps `python` and a
host whose interpreter differs records its own framework entries in the gitignored local settings file. Kiro has no
per-host layer for an agent's hooks (DL-003): its descriptors keep the shared interpreter, built by the same builder,
and a Kiro host is checked through the same resolver at install.

## Glossary

- **Shared interpreter** — `python`, the interpreter the shared registration and the Kiro descriptors name.
- **Hook interpreter** (of a host) — the resolver's answer: the first of `python`, `python3` that resolves on the
  host's PATH to an executable exec form can start (on Windows a `.exe`) that is not the Microsoft Store alias.
- **Resolver** — the one function that returns the hook interpreter.
- **Local settings file** — the `.claude/settings.local.json` Claude Code reads for the project: on macOS and Linux in
  a linked git worktree the main checkout's, otherwise the project's own.
- **Shared registration** — the framework entries in `.claude/settings.json`, as `hooks.py registration` prints them.
- **Per-host hook** — a settings hook whose `args` hold the launcher and end with the per-host marker; a **per-host
  entry** is a settings hook entry holding one; the **per-host registration** is the per-host entries of the local
  settings file, required exactly when the hook interpreter is not the shared one.
- **python-only / python3-only / both PATH** — a PATH on which only `python`, only `python3`, or both resolve.

## Requirements

### Requirement 1 — a python3-only host starts every gate (issue AC-1)

As an operator of a macOS or Linux fleet host, I want the Claude Code hooks to start with `python3`, so that every gate
enforces there.

- **AC-1.1** WHEN `hooks.py registration --local` runs on a host whose hook interpreter is `python3`, THE command SHALL
  write into the local settings file one per-host entry per event the shared registration holds, equal to the shared
  entry except that `command` is `python3` and its arguments end with the per-host marker, and exit 0.
- **AC-1.2** WHEN an event fires on such a host and its per-host entry is started as the harness starts an exec-form
  entry (the `command` resolved on PATH, spawned with `args`, the payload on stdin), THE dispatcher SHALL run every
  gate of the event and return the decision the shared entry returns on a python host.
- **AC-1.3** WHEN `hooks.py selftest` runs on such a host in an installed project, THE self-test SHALL spawn the
  launcher with `python3` and report FAIL naming `registration --local` while the per-host registration is missing or
  differs, and PASS once it equals what `registration --local` writes.
- **AC-1.4** WHEN `hooks.py registration --check` runs and the per-host registration is missing, differs, or is present
  on a host whose hook interpreter is shared, THE command SHALL report it with the `registration --local` remedy and
  exit 1 where it would otherwise exit 0.
- **AC-1.5** `registration --local` SHALL leave every key and every hook of the local settings file other than the
  per-host hooks as it was, including the `env` block `scoped-temp-init` writes; IF the file, its `hooks` value or
  an event value of it is not of the JSON type settings use (object, object, array), or the file cannot be written,
  THEN it SHALL exit 2 naming the file and leave the file as it was.

### Requirement 2 — a python host starts exactly as today (issue AC-2)

As an operator of a host with `python`, I want nothing to change.

- **AC-2.1** `hooks.py registration` with no option SHALL print the same block it prints today.
- **AC-2.2** WHEN `registration --local` runs on a host whose hook interpreter is `python`, THE command SHALL leave no
  per-host entry in the local settings file, removing any a previous run wrote, and exit 0; it SHALL NOT create the
  file when the file is absent.
- **AC-2.3** IF a per-host entry is started on a host whose hook interpreter is `python` and the hook library imports,
  THEN the dispatcher SHALL exit 0 with no output, running no gate and writing no file, so no gate runs twice beside
  the shared entry.
- **AC-2.4** WHEN `selftest` runs on a host whose hook interpreter is `python`, THE self-test SHALL spawn `python` and
  report today's checks — its two interpreter lines naming the hook interpreter instead of `python` — plus one PASS
  line that the registered hooks start on this host.

### Requirement 3 — one resolver, exec form (issue AC-3)

As a maintainer, I want one rule for which interpreter a hook starts, so the registration, the self-test and the Kiro
strings cannot disagree.

- **AC-3.1** THE resolver SHALL be one function in `src/hooks/hooklib.py`; `registration --local`, `registration
  --check`, the self-test, the dispatcher's step-aside (AC-2.3) and `hooks.py interpreter` SHALL call it, and no other
  shipped module under `src/hooks/` SHALL look an interpreter name up on PATH.
- **AC-3.2** IF neither name resolves to such an executable, THEN the resolver SHALL raise an exception naming both
  names and what each resolved to; `registration --local` and `hooks.py interpreter` SHALL exit 2 and write nothing;
  the self-test SHALL report FAIL with today's Store-alias remedy when a Store alias was found, else with today's "no
  python on PATH" text.
- **AC-3.3** Every framework entry the shared and the per-host registration hold SHALL be exec form: `command` is an
  interpreter name and `args` is the interpreter flags, `-c`, the launcher, the event, and (per-host) the marker; no
  entry names a shell, `bash` or `sh`.
- **AC-3.4** Every hook command in `clients/kiro/agents/*.json` SHALL equal the Kiro builder's string for its event
  and the shared interpreter, the builder taking the interpreter flags and the Kiro launcher from code constants.
- **AC-3.5** WHEN the hook library cannot be imported, `registration --local` and `hooks.py interpreter` SHALL exit 2
  naming the library error, and `registration --check` SHALL report the per-host half as not checked and keep the
  shared file's code.

### Requirement 4 — the setup prompts install the same rule (issue AC-4)

As an operator setting up or updating a project, I want the prompts to install hooks that start on my host.

- **AC-4.1** `prompts/setup-claude.txt`, where it installs the registration, and `prompts/update.txt`, in the step
  that brings the main checkout forward, SHALL tell the operator to run `registration --local` on every machine
  before `selftest`, say why (the shared file names `python`; a host without it records `python3` entries in its
  local settings file), and give the command started with `python3` for a python3-only host.
- **AC-4.2** `prompts/setup-kiro.txt` SHALL, on a macOS or Linux host, before Part 8A installs the descriptors, check
  the host through `hooks.py interpreter`, and IF the answer is not the shared interpreter, THEN stop with the reason
  (Kiro has no per-host layer for an agent's hooks, so no gate would start) and the remedy (make `python` resolve on
  that host).
- **AC-4.3** THE prompts and the `hooklib.py` and `kiro_hooks.py` module docstrings SHALL NOT state that `python`
  resolves on every machine.

### Requirement 5 — the dispatcher suite proves both PATHs (issue AC-5)

As a reviewer, I want the start on both kinds of host proven by a real subprocess, in CI.

- **AC-5.1** `src/hooks/tests/test_dispatcher.py` SHALL, on a python3-only PATH, run `registration --local` with that
  PATH's interpreter, find no executable for the shared entry's `command`, resolve the written per-host entry's
  `command` on that PATH to the scratch interpreter, spawn it as the harness does, and observe a gate's block.
- **AC-5.2** THE suite SHALL, on a python-only PATH, spawn the shared entry resolved to the scratch interpreter and
  observe the same block, and on a both PATH spawn a per-host entry with the same payload and observe exit 0 with no
  output (AC-2.3).
- **AC-5.3** These tests SHALL run in CI's `verify` job and in the local suite on every platform it runs on, with no
  skip.

## Unchanged behaviour

- **UB-1** THE launcher, the interpreter flags, the timeouts and the matchers SHALL CONTINUE TO be what they are today
  in the shared registration.
- **UB-2** `registration_check` SHALL CONTINUE TO compare the shared file only, with today's codes, and to ignore a
  project's own hook entries.
- **UB-3** The Store-alias predicate SHALL CONTINUE TO be the one `_probe_interpreter` applies today.
- **UB-4** `hooklib.python_interpreter` (the interpreter for project scripts) SHALL CONTINUE TO return what it returns.
- **UB-5** A missing dispatcher SHALL CONTINUE TO fail open (exit 0) under the shared and the per-host entry.

## Residuals

- A python3-only Kiro host cannot start the Kiro gates (DL-003); recorded on the issue and in the findings ledger.
- On a python3-only Claude host the shared `python` entry still fails to start beside the per-host entry, a
  non-blocking error with a `hook failed` notice per event; no settings layer removes a project-file hook (DL-002).
- Further residuals of the design are listed in `design.md` § Residuals.
