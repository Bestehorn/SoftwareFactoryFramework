# Requirements — issue #229: start the git hooks with the host's Python and back up `.git/config`

Type: FEATURE. Tier: M.

## Overview

The operator answered #209's open questions after #209 closed (PR #218). Two answers are not implemented yet. First,
both tracked hooks (`templates/githooks/pre-commit`, `templates/githooks/pre-push`) begin `#!/usr/bin/env python`, the
value of `src/hooks/gate_git_hooks.py` `GIT_HOOK_INTERPRETER`. On a host where `python` does not run Python, every
commit and push fails. The session start only warns about it (`gate_git_hooks._interpreter_line`), and
`hooklib.hook_interpreter` looks the name up without starting it. Second, every `.git/config` write of
`src/payload/scripts/setup_hooks.py` goes through `_write_config` with no copy and no restore, and `_write_and_verify`
reads back only the key it wrote.

This change has three parts. The setup step selects, on each host, the Python command the tracked hooks start with.
The session start checks that command and selects again when it stops working. Every config write of the setup step
copies the config file aside first, and restores the copy when the write damages the file. The `installer-e2e` job
proves both on Linux and on Windows.

## User Prompts

2027-01-01. The command that started the autonomous run:

> /auto-work

The ask of issue #229, verbatim:

> The operator answered #209's open questions after it closed (PR #218); two answers are not implemented. The
> session-start repair writes `.git/config` with no backup or restore. Both tracked hooks hard-code
> `#!/usr/bin/env python`; the session start only warns when `python` fails.

The operator's answers on #209, verbatim:

> A1 (repair at session start): "Repair automatically (Recommended) — Sets the hooks path itself, only when it is
> wrong. Backs up .git/config first and restores it if the write damages it. No worker ever starts without hooks."

> A2 (how a hook starts Python): "We should have a mechanism that checks if python is installed. IN general, we
> should use python and not some versioned command like "python". The agent should try to execute the hook script
> with whatever prefix for "python" that works. We should not hard-code commands like "python3". The agent that
> installs or modified the framework should have the ability to determine which command is correct for installing
> the hooks."

> A3 (a system tool's hooks): "Replace them"

> A4 (#209 and #179): "209 first, 179 reuses (Recommended)"

## Glossary

- **Setup step** — `src/payload/scripts/setup_hooks.py` in each of its forms. These are its command line (run by the
  setup prompts' Part 2.3 and by `prompts/update.txt` step 3), the installer's in-process call
  (`framework_installer/commands.py` `enable_tracked_hooks`, run by `install` and `apply`), and its `--session-start`
  form.
- **Session start** — the session-start gate `src/hooks/gate_git_hooks.py`, together with the setup step's
  `--session-start` form that the gate runs.
- **The git hooks** — what git runs at a commit and a push: in a committed install the tracked `.githooks/pre-commit`
  and `pre-push`; in a no-commit install (#179) the framework hooks, copies of the same program in
  `<git common dir>/framework-hooks/`.
- **Candidate command** — one of the commands the setup step tries. The candidates have one fixed order, which starts
  with `python`, and are defined once.
- **Working candidate** — a candidate command that, when started on this host with this PATH, runs a Python interpreter
  that reports version 3.9 or later. A path that `hooklib.is_store_alias` judges to be the Microsoft Store alias is
  never a working candidate.
- **Selected command** — the working candidate that the setup step or the session start chose for a clone.
- **The record** — where a clone's selected command is kept. It lies outside every tracked file, and every working tree
  of the clone reads the same record.
- **Config file** — `<git common dir>/config`. `git config --local` writes this same file from the main checkout and
  from every linked worktree of the clone.
- **Prior setting** — a key and value that the config file held before a setup-step write, other than the key that
  the write sets.
- **Damaging write** — a config write that exits 0, and after which git cannot read the config file or a prior setting
  is missing or holds another value. A write git refuses (a non-zero exit) changed nothing: it fails with git's error
  and is not restored.

## Requirements

### Requirement 1 — Install and update select the command the tracked hooks start with

**User story:** As the agent that installs or updates the framework, I want the setup step to find the Python command
that works on this host, so that the tracked hooks start with that command and no command is hard-coded into them.

- **AC-1.1** WHEN the setup step enables the git hooks, from its command line in either install mode or from the
  installer's in-process call, it SHALL start each candidate command in order. It SHALL record the first working
  candidate as the clone's selected command, replacing any earlier record.
- **AC-1.2** WHEN a candidate is not a working candidate, the setup step SHALL pass over it and try the next one. This
  covers a candidate that is not found, that resolves to the Store alias, that fails to start, that exits non-zero, or
  that reports a Python older than 3.9.
- **AC-1.3** WHEN the setup step's command line records a selected command, its output SHALL name that command.

### Requirement 2 — The tracked hooks start with the selected command

**User story:** As a worker on a host where only one Python command works, I want every commit and push to run the
tracked hooks, so that the Python command's name on this host neither blocks the hooks nor bypasses them.

- **AC-2.1** WHEN a commit or a push runs in a working tree whose clone has a record, the git hooks SHALL run under the
  selected command, whether or not any other candidate works.
- **AC-2.2** The setup step and the session start SHALL change no tracked file when they select or record a command.

### Requirement 3 — Refusal when nothing works; the session start selects again

**User story:** As the operator, I want setup and session start to name the commands they tried when none works, and
I want the session start to select again when the recorded command stops working, so that no worker starts with hooks
that cannot run.

- **AC-3.1** IF no candidate command is a working candidate, THEN the setup step's command line and its in-process call
  SHALL fail before they write the config file or the record. The command line SHALL exit non-zero, and `install` or
  `apply` SHALL fail. The failure SHALL name each candidate tried and what it did.
- **AC-3.2** WHEN a session starts at the top level of a working tree, its hooks-path part does not fail, and the
  clone has no record or its recorded command is no longer a working candidate, and some candidate is a working
  candidate, the session start SHALL record the first working candidate as the selected command. It SHALL print that
  it did so, naming the command.
- **AC-3.3** IF a session starts at the top level of a working tree, its hooks-path part does not fail, and no
  candidate command is a working candidate, THEN the session start SHALL leave the record unchanged and print a line.
  The line SHALL name each candidate tried and what it did, and SHALL say that every commit and push fails until one
  of them runs Python 3.9 or later.
- **AC-3.4** WHEN a session starts in a clone whose recorded command is a working candidate, the session start SHALL
  change nothing about the selected command and print nothing about it.

### Requirement 4 — A config write that damages the config file is undone

**User story:** As the operator of a clone with many linked worktrees, I want a setup-step config write that damages
the config file to be undone, so that no repair costs the clone its remote or its settings.

- **AC-4.1** WHEN the setup step, in any of its forms, is about to write the config file, it SHALL first copy the
  config file aside.
- **AC-4.2** IF a write is a damaging write, THEN the setup step SHALL restore the config file from the copy and fail.
  The failure SHALL name the write, say whether the restore succeeded, give git's error or the prior setting that was
  lost or changed, and name the copy's path. The command line SHALL exit non-zero, `install` or `apply` SHALL fail,
  and the session start SHALL print the failure as its line.

### Requirement 5 — The end-to-end check proves it on Linux and Windows

**User story:** As the maintainer, I want CI to prove on Linux and on Windows that the hooks start with the host's
working Python command and that a damaging write leaves the config file as it was, so that both answers rest on a run
and not on a claim.

- **AC-5.1** WHEN the `installer-e2e` job of `.github/workflows/ci.yml` runs on `ubuntu-latest` and on
  `windows-latest`, a module under `test/e2e_installer/` that its `pytest.ini` collects SHALL run this sequence. It
  sets up a scratch clone with `framework_install.py install` on a PATH, given to the test's own processes only, on
  which `python` is not a working candidate and exactly one other candidate is. It then commits and pushes to a
  scratch bare remote on that PATH, with no `--no-verify`. It SHALL assert that the setup step recorded that candidate,
  that the commit and the push succeeded, and that the tracked pre-commit and pre-push hooks each ran.
- **AC-5.2** The same module SHALL make a config write of the setup step damaging in a scratch clone. It SHALL assert
  that the config file afterwards holds exactly the content it held before the write, and that the setup step
  reported the restore (AC-4.2).

## Unchanged behaviour

- **UB-1** A committed install SHALL CONTINUE TO use the relative local `core.hooksPath` `.githooks`, and the session
  start SHALL CONTINUE TO repair it only where it does not resolve there (#209 AC-2.1, AC-2.3).
- **UB-2** The tracked hooks SHALL CONTINUE TO replace the hooks that a system or global hooks tool names, not chain
  to them (A3). They SHALL CONTINUE TO split the checks between `pre-commit` (the staged files' lint and scan) and
  `pre-push` (the type check, and the suite only under CI-outage mode).
- **UB-3** A no-commit install's framework hooks (#179) SHALL CONTINUE TO run the same hook program as the tracked
  hooks and to chain as they do today.
- **UB-4** `templates/githooks/pre-commit` and `templates/githooks/pre-push` SHALL CONTINUE TO be one byte-identical
  file whose hook logic is a Python 3.9 standard-library program (`test/test_git_hooks.py`
  `test_both_templates_are_byte_identical`; #209 AC-3.1). No `layout.json` row SHALL install a second file to start
  them, and the setup step SHALL CONTINUE TO be `setup_hooks.py`.
- **UB-5** `framework_install.py plan` and `install --plan-only` SHALL CONTINUE TO write nothing: no config write, no
  copy and no record (`src/payload/test/test_framework_installer_commands.py`
  `test_plan_and_plan_only_write_no_git_config`).
- **UB-6** The session start SHALL CONTINUE TO never block or fail a session. It SHALL CONTINUE TO judge only the top
  level of a working tree (#209 UB-11).

## Out of scope

- Chaining to the hooks of a system or global hooks tool (A3: "Replace them"; UB-2).
- Any requirement on the installed Git version, or on a hook feature that only some Git versions offer.

E2E: `test/e2e_installer/` (AC-5.1, AC-5.2), run by the `installer-e2e` job of `.github/workflows/ci.yml` on
`ubuntu-latest` and `windows-latest`.

## Residuals

- The sibling project ccet's `set_hooks_path_safely` refuses to write while linked worktrees exist. That refusal is not
  adopted, because workers here always run in linked worktrees. Out of scope.
- The interpreter that the agent hooks start with (`src/hooks/hooks.py` `_resolve_hook_interpreter`,
  `hooklib.HOOK_INTERPRETERS`) is not changed. Routed to a findings-ledger row.
- A restore can overwrite a change that another process made to the config file between the copy and the restore.
  Not covered here. Routed to a findings-ledger row.
- `docs/forLLMConsumption.md` still gives `git config core.hooksPath .githooks` (or `bash scripts/setup-hooks.sh`)
  "once per clone". Routed to the promotion run that installs this change.
- This repository's installed `.githooks/` and `scripts/setup_hooks.py` change only when a release that contains this
  change is promoted with `prompts/update.txt`. Routed to that promotion run.
