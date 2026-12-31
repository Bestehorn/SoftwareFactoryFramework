# Requirements — issue #209: enable the git hooks automatically and rewrite them in Python

Type: FEATURE. Tier: M.

## Overview

A clone runs the tracked hooks only after someone runs `bash scripts/setup-hooks.sh` by hand. Nothing runs or checks
that step, so a worker finds out at the first commit or push that fails. Where a system or global `core.hooksPath` is
set, the clone runs that tool's hooks instead. The hooks (`templates/githooks/pre-commit`, `templates/githooks/pre-push`)
and the setup script (`templates/setup-hooks.sh.template`, installed as `scripts/setup-hooks.sh`) are bash.

This change does two things. First, every setup and update path points git at `.githooks`, and a session-start gate
repairs a clone that does not. Second, the hooks and the setup step become one Python 3.9 standard-library
implementation for every OS. The `installer-e2e` job proves this on Windows and Linux, and the same change removes the
bash files and every instruction that names them.

## Glossary

- **Effective `core.hooksPath`** — in a working tree, the last value that
  `git config --show-origin --show-scope --get-all core.hooksPath` lists there. Git reads the system, global, local and
  worktree scopes in that order, and the last value wins (git-scm git-config, FILES: "last value found taking
  precedence"). When no scope sets it, the value is Git's default `$GIT_DIR/hooks`.
- **Resolves to `.githooks`** — the effective `core.hooksPath`, resolved against the root of the working tree, is that
  working tree's own `.githooks` directory. Git runs a hook from the root of the working tree (git-scm githooks).
- **Foreign value** — a `core.hooksPath` at system or global scope that names a directory other than `.githooks`.
- **Tracked hooks** — `.githooks/pre-commit` and `.githooks/pre-push`, which the installer copies from
  `templates/githooks/` (`src/payload/scripts/framework_installer/layout.json`).
- **Setup step** — the one program that points a clone's local `core.hooksPath` at `.githooks`. It takes the place of
  `scripts/setup-hooks.sh`.
- **Session-start gate** — a `src/hooks/gate_*.py` module with `EVENT = "session-start"`. `hooks.py`
  `discover_gates` finds it, and what it prints reaches the session (precedents: `gate_scoped_temp.py`,
  `gate_reinject.py`).
- **Install mode** — the state that `src/payload/scripts/install_mode.py` `read_mode` reports for a clone: `committed`,
  `no-commit` or `not-installed`.
- **Hook interpreter** — the name that every tracked hook's first line, `#!/usr/bin/env <name>`, gives. Git looks that
  name up on PATH; Git for Windows does it through its own `env.exe` (git-for-windows `compat/mingw.c`
  `parse_interpreter`).
- **Usable interpreter** — the hook interpreter name (`<name>.exe` on Windows) resolves on PATH to an executable that
  `src/hooks/hooklib.py` `is_store_alias` does not judge to be the Microsoft Store alias.

## Requirements

### Requirement 1 — Every setup and update path enables the tracked hooks

**User story:** As an operator, I want every setup and update path to point git at the tracked hooks, so that no
worker finds out at commit or push time that the hooks are missing.

- **AC-1.1** WHEN `framework_install.py install` (`framework_installer/commands.py` `InstallCommand`) writes a release
  into a clone, it SHALL run the setup step in that clone before it exits successfully.
- **AC-1.2** WHEN `framework_install.py apply` (`ApplyCommand`) writes a release into an update worktree, it SHALL run
  the setup step in that worktree before it exits successfully.
- **AC-1.3** WHEN the setup step runs in a working tree whose install mode is not `no-commit` and that holds
  `.githooks`, it SHALL write the local `core.hooksPath` as `.githooks`. Afterwards the effective `core.hooksPath`
  resolves to `.githooks` there, whatever foreign value is set.
- **AC-1.4** IF the effective `core.hooksPath` still does not resolve to `.githooks` after the write in AC-1.3, THEN
  the setup step SHALL exit non-zero, naming the effective value and the scope that holds it.
- **AC-1.5** `prompts/setup-claude.txt` and `prompts/setup-kiro.txt` SHALL have the setup agent run the setup step
  (Part 2.3 and the steps that refer to it). They SHALL name no step that the operator must run by hand to enable the
  hooks.
- **AC-1.6** Step 3 ("Isolate") of `prompts/update.txt` SHALL name the setup step as the command the update run
  executes, in place of `scripts/setup-hooks.sh`.

### Requirement 2 — A session that starts without the tracked hooks has them repaired

**User story:** As a worker, I want a session that starts with the tracked hooks disabled to have them enabled again
before any work starts, so that a commit or push does not fail after hours of work.

- **AC-2.1** WHEN a session starts in a working tree whose install mode is not `no-commit`, that holds `.githooks`,
  and whose effective `core.hooksPath` does not resolve to `.githooks`, the session-start gate SHALL run
  `git config --local core.hooksPath .githooks`. It SHALL then print that it set the local value, naming the effective
  value and scope it replaced, or saying that no value was set.
- **AC-2.2** IF the write in AC-2.1 fails, or the effective `core.hooksPath` still does not resolve to `.githooks`
  after it, THEN the session-start gate SHALL print the setup command together with git's error or the effective value
  and its scope. It SHALL make no other change.
- **AC-2.3** WHEN a session starts in a working tree whose effective `core.hooksPath` already resolves to `.githooks`,
  the session-start gate SHALL write nothing and print nothing about `core.hooksPath`.

### Requirement 3 — One Python implementation of the hooks and the setup step

**User story:** As a maintainer, I want one Python 3.9 standard-library implementation of each hook and of the setup
step for every OS, so that no shell script exists and none has to be maintained per platform.

- **AC-3.1** `templates/githooks/pre-commit` and `templates/githooks/pre-push` SHALL each be one Python program that
  imports only the Python 3.9 standard library. The same file SHALL be installed on every OS.
- **AC-3.2** The setup step SHALL be one Python program that imports only the Python 3.9 standard library, shipped as
  the same file for every OS.
- **AC-3.3** No `layout.json` row that installs a tracked hook or the setup step SHALL install a shell script.
- **AC-3.4** The hook interpreter name SHALL be defined once, as one named constant. The first line of each tracked
  hook SHALL be `#!/usr/bin/env ` followed by that constant's value, and the session-start gate SHALL judge that same
  name (AC-3.5). The value is the operator's answer to Q001 in `qa_log.md`; until that answer comes, it is `python`
  (DL-005).
- **AC-3.5** WHEN a session starts in a working tree whose install mode is not `no-commit`, and the hook interpreter is
  not a usable interpreter, the session-start gate SHALL print a message. The message SHALL name the interpreter and
  what it resolved to (no path, or the Store alias), and SHALL say that every commit and push fails until a Python 3.9
  or later answers to that name.
- **AC-3.6** WHEN the hook interpreter is a usable interpreter, the session-start gate SHALL print nothing about it.

### Requirement 4 — The bash files are retired and installed projects migrate

**User story:** As the operator of an installed project, I want the bash hooks and the bash setup script removed once
the Python ones are proven, and my project migrated by its next update, so that only one implementation remains.

- **AC-4.1** The change SHALL merge only with a head on which the `installer-e2e` job passed on both `ubuntu-latest`
  and `windows-latest` (AC-5.1 to AC-5.3). That same change SHALL ship no file under `templates/githooks/` whose
  first line names `bash` or `sh`, no `templates/setup-hooks.sh.template`, and no `layout.json` row that installs
  `scripts/setup-hooks.sh` (DL-001).
- **AC-4.2** No text under `prompts/`, `clients/` or `templates/`, and no message that a program under `src/` or
  `templates/` prints, SHALL instruct anyone to run `scripts/setup-hooks.sh` or `bash scripts/setup-hooks.sh`.
  `prompts/update.txt` SHALL name `scripts/setup-hooks.sh` only as an obsolete file that the update removes.
- **AC-4.3** WHEN an update run that follows `prompts/update.txt` completes on a project installed with the bash
  hooks, the project SHALL hold the Python tracked hooks in `.githooks/` and no `scripts/setup-hooks.sh`, and its
  effective `core.hooksPath` SHALL resolve to `.githooks`.

### Requirement 5 — The end-to-end check proves it on Windows and Linux

**User story:** As the maintainer, I want CI to prove on Windows and Linux that a clone with a foreign value ends up
running the tracked hooks, so that the removal of the bash files rests on a run and not on a claim.

- **AC-5.1** WHEN the `installer-e2e` job of `.github/workflows/ci.yml` runs on `ubuntu-latest` and on
  `windows-latest`, a module under `test/e2e_installer/` that its `pytest.ini` collects SHALL run this sequence. It
  sets a foreign value at system or global scope, for the test's own git processes only. It sets up a scratch clone
  with `framework_install.py install`, commits, and pushes to a scratch bare remote. It then asserts that the tracked
  pre-commit and pre-push hooks each ran and that the foreign hooks did not.
- **AC-5.2** The same module SHALL run the sequence of AC-5.1 for a second scratch clone. In that clone the
  session-start gate repairs the effective `core.hooksPath` (AC-2.1) instead of `install` setting it up.
- **AC-5.3** In AC-5.1 and AC-5.2, the foreign value SHALL still be set at its scope when the judged commit and push
  run. The commit and the push SHALL carry no `-c core.hooksPath` option and no `--no-verify`, and both SHALL succeed.

## Unchanged behaviour

- **UB-1** The pre-commit hook SHALL CONTINUE TO run `run --hook-stage pre-commit --config <config>` with the framework
  root venv's `pre-commit`, so that the staged files are linted and scanned exactly as `.pre-commit-config.yaml`
  declares. It looks for `venv/Scripts/pre-commit.exe` first and `venv/bin/pre-commit` second.
- **UB-2** The pre-push hook SHALL CONTINUE TO read all of its standard input, to run
  `run --hook-stage pre-push --all-files --config <config>` (mypy), and to fail when that run fails. Without the
  `<git common dir>/ci-outage-mode` marker it SHALL CONTINUE TO run no tests. With the marker, it SHALL CONTINUE TO run
  `<root>/scripts/run_tests.py` with the venv's `python`, and to exit 1 when that run fails or the script is missing.
- **UB-3** Both hooks SHALL CONTINUE TO take `<work tree>/.pre-commit-config.yaml`, and
  `<root>/.pre-commit-config.yaml` when the working tree holds none.
- **UB-4** The pre-commit hook SHALL CONTINUE TO exit 1 when the venv holds no `pre-commit`. The pre-push hook SHALL
  CONTINUE TO exit 1 when the venv holds no `python`, and to warn and skip the type check when the venv holds `python`
  but no `pre-commit`.
- **UB-5** Both hooks SHALL CONTINUE TO take the framework root (issue #182) to be the parent of
  `git rev-parse --git-common-dir`, unless `<git common dir>/framework-root.json` exists. When the record exists, they
  SHALL CONTINUE TO read it by the grammar shared by `hooks.LAUNCHER`, `hooklib.framework_root` and
  `framework_settings.framework_roots`. A `C:/` value SHALL CONTINUE TO be accepted only on Windows and a `/` value only
  elsewhere. A record that is not usable SHALL CONTINUE TO make the hook exit 1 naming the record, before anything
  runs. The hooks SHALL CONTINUE TO agree with those readers on every layout and record in
  `test/test_framework_root_agreement.py`.
- **UB-6** The `core.hooksPath` value that is written SHALL CONTINUE TO be the relative `.githooks` at local scope, so
  that every working tree runs its own `.githooks`. The hooks of a linked worktree SHALL CONTINUE TO use the framework
  root's venv, which is the main checkout's venv unless a record names another root.
- **UB-7** The tracked hooks SHALL CONTINUE TO ship executable: the `layout.json` row `templates/githooks/` →
  `.githooks/` keeps `"executable": true`, and the setup prompts commit them with an executable index mode (Part 2.2).
  The setup step SHALL CONTINUE TO set their executable bit on a POSIX file system, except when the session-start gate
  runs it (AC-2.2).
- **UB-8** The setup step SHALL CONTINUE TO exit non-zero, naming the path, when the working tree holds no
  `.githooks`. When `.secrets.baseline` is missing and `.pre-commit-config.yaml` names `detect-secrets`, its command
  line SHALL CONTINUE TO note that the baseline is missing. When a system `core.hooksPath` is set, its command line
  SHALL CONTINUE TO note the value it overrides.
- **UB-9** `src/hooks/gate_tdd.py` `run` SHALL CONTINUE TO refuse an agent's `git config core.hooksPath` writes (set
  or unset) and a `-c core.hooksPath=` option on commit and push, as `src/hooks/tests/test_bypass_spellings.py` pins.
  It SHALL CONTINUE TO allow the command that runs the setup step.
- **UB-10** WHILE the install mode is `no-commit`, the setup step and the session-start gate SHALL CONTINUE TO leave
  `core.hooksPath` untouched at every scope, and the gate SHALL print nothing about the hooks (DL-003). The Rule 8 row
  "Part 2.3: `core.hooksPath` | skipped: #179" in `prompts/setup-claude.txt` SHALL CONTINUE TO hold, as
  `test/test_install_mode_texts.py` pins.
- **UB-11** In a directory that is not the top level of a git working tree, including one outside git
  (`hooks.py selftest` runs gates in one), the session-start gate SHALL CONTINUE TO write nothing and print nothing
  about the hooks. It SHALL CONTINUE TO never block or fail a
  session start.
- **UB-12** `framework_install.py plan` and `install --plan-only` SHALL CONTINUE TO write nothing, git config
  included.

## Residuals

- Chaining to a system or global hooks tool. The local `.githooks` overrides it, as it does today (DL-004). Routed to a
  findings-ledger row.
- Chaining to the target project's own hooks, and the hooks of the no-commit mode. Routed to #179.
- Git config-based hooks (Git 2.54), which take an absolute interpreter path, as a later replacement for the `#!`
  line. Routed to a findings-ledger row.
- This repository's installed copies, `.githooks/` and `scripts/setup-hooks.sh`, change only when a release that
  contains this change is promoted with `prompts/update.txt`. Routed to that promotion run.

## User Prompts

2026-12-30. The command that started the autonomous run:

> /auto-work

The command text: "Work this project's open-issue backlog AUTONOMOUSLY, end to end, following
`.claude/agents/issue-work-orchestrator.md` exactly."

The ask of issue #209, verbatim:

> This project and also the projects that use the framework sometimes encounter issues with committing or pushing
> to the repo as well as other issues that occur because the hooks have not been properly installed. There is a
> script for this installation. We need to automate this, because it is very annoying to find out that the workers
> have been working for quite some time and then have issues bringing their work to the repo because of the lack of
> hooks.
>
> Another issue with the hooks is that they are bash scripts (I think). As a general method, we should avoid such
> scripts and instead have something platform agnostic (like Python scripts) so that they can be executed
> everywhere. Also we do not want to maintain different hook setup scripts for different platforms. Once this is
> done and proven to work, we need to deprecate the bash (and other platform dependent) scripts.
