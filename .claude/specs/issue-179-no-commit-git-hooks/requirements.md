# Requirements — issue #179: run git hooks from outside the tree and chain to the target's own

Type: FEATURE. Tier: M. Binding decisions: DL-001 to DL-018 (`decisions/decision-log.md`). The ask is `prompt.md`.

## Overview

In the no-commit mode (#177) the framework writes nothing the target tracks, and today that mode has no git hooks:
`src/payload/scripts/setup_hooks.py` leaves `core.hooksPath` untouched, and `prompts/setup-claude.txt` Rule 8 marks the
hook steps "skipped: #179". The committed hooks (`templates/githooks/pre-commit` and `pre-push`, one Python program
since #209) assume a tracked `.githooks/`, a root `.pre-commit-config.yaml` and a committed `.secrets.baseline`, and
they apply the framework's lint profile.

This change gives the no-commit mode its hooks. The setup step copies the hook program into the clone's git common
directory and points an absolute local `core.hooksPath` at it. From there the program runs the hook that git would have
run without the framework. It adds no check of its own at the commit, and at the push it runs the full checks locally
until the companion CI (#175) exists. The session-start repair keeps the value in place, and Rule 8 names the shipped
command.

## Glossary

- **Effective `core.hooksPath`** — the last value that `git config --type=path --show-scope --get-all core.hooksPath`
  lists in a work tree, since the last value found takes precedence (git-scm git-config, FILES). `--type=path` expands
  a leading `~` as git does. When no scope sets it, git uses `$GIT_DIR/hooks` (git-scm githooks).
- **Resolves to `D`** — the value, joined to the work tree's top when it is relative, resolves to the same path as the
  directory `D`. Git takes a relative `core.hooksPath` "as relative to the directory where the hooks are run"
  (git-scm git-config), which is the root of the work tree (git-scm githooks, DESCRIPTION).
- **No-commit install** — a clone whose `<git common dir>/framework-install-mode.json` holds `"mode": "no-commit"`
  (`src/payload/scripts/install_mode.py`).
- **Githooks name** — a hook name that git-scm githooks lists under HOOKS.
- **Framework hook directory** — `<git common dir>/framework-hooks/`. It lies outside every work tree, and every
  worktree of the clone shares it, as they share the local config (DL-003).
- **Framework hooks** — the copies of the hook program in the framework hook directory: `pre-commit`, `pre-push`, and a
  **mirror copy** under each other githooks name that the chained directory holds as a file (DL-012).
- **Hook source** — the directory that `--hook-source DIR` names: the `templates/githooks` of a release export
  (DL-009).
- **Chain record** — `<git common dir>/framework-hooks-chain.json`. It holds the scope and value, as the effective
  `core.hooksPath` lists them, that the setup step or the session-start repair replaced, or says that no value was set.
- **Chained directory** — the chain record's value, joined, when it is relative, to the directory git runs the hook in:
  the work tree's top, or `$GIT_DIR` for the hooks of a received push (git-scm githooks, DESCRIPTION). With no record,
  or a record that holds no value, it is `<git common dir>/hooks` (DL-005). An empty value names no chained directory,
  so nothing is chained, where git would look for `/<name>` (DL-017).
- **Chained hook** — `<chained directory>/<hook name>`: the hook that git would have run without the framework.
- **Full checks** — `<framework root>/scripts/run_checks.py --group lint --group types --group security`, then
  `<framework root>/scripts/run_tests.py` with no argument, each run by the framework root's venv `python` (DL-013).
  Both always run, and the full checks pass when both exit 0. In the no-commit mode both take the target's own
  configuration (#180).
- **Framework root** — the root that #182 defines and that the hook program resolves today
  (`templates/githooks/pre-commit` `framework_root`).
- **Session-start repair** — `setup_hooks.py --session-start`, which `src/hooks/gate_git_hooks.py` runs as a child.

## Requirements

### Requirement 1 — The no-commit setup step places the hooks outside the tree (issue AC-1)

**User story:** As an operator who installs in the no-commit mode, I want the setup step to enable git hooks without
writing anything the target tracks, so that the target's tree and history stay as they were.

- **AC-1.1** WHEN `setup_hooks.py --hook-source DIR` runs in a work tree of a no-commit install, the setup step SHALL
  copy `DIR/pre-commit` and `DIR/pre-push` into the framework hook directory, replacing any copies there. WHERE
  `os.name != "nt"`, it SHALL add the execute bits to both copies.
- **AC-1.2** WHEN the effective `core.hooksPath` before the write does not resolve to the framework hook directory and
  its scope is not `worktree`, the setup step SHALL write the chain record before it writes the local value. The record
  SHALL hold that value's scope and value, or say that no value was set.
- **AC-1.3** The setup step SHALL then write the local `core.hooksPath` as the absolute path of the framework hook
  directory and read the effective value back. It SHALL exit 0 and print one line that names the directory and, when it
  replaced a value, that value's scope and value.
- **AC-1.4** IF the effective value read back does not resolve to the framework hook directory, THEN the setup step
  SHALL exit 1, naming that value and its scope.
- **AC-1.5** WHEN the effective value before the write already resolves to the framework hook directory, the setup step
  SHALL leave the chain record as it is, so the chain record never names the framework hook directory.
- **AC-1.6** The no-commit setup step SHALL create, modify or delete no file in the work tree. In particular, it SHALL
  write no `.githooks/`, `.pre-commit-config.yaml` or `.secrets.baseline`.
- **AC-1.7** IF the command line runs in a no-commit install without `--hook-source`, THEN it SHALL exit 1, naming
  `--hook-source`. IF `DIR/pre-commit` or `DIR/pre-push` is not a file, THEN it SHALL exit 1, naming that path. In both
  cases it SHALL write nothing.
- **AC-1.8** IF the effective value before the write has the scope `worktree`, which no local value outranks, THEN the
  setup step SHALL exit 1, naming that value and its scope, and SHALL write nothing.
- **AC-1.9** Before it writes the chain record, the setup step SHALL copy `DIR/pre-commit` into the framework hook
  directory under each githooks name other than `pre-commit` and `pre-push` that the chained directory of this run
  holds as a file, with the execute bits WHERE `os.name != "nt"`. Its line SHALL name these names.

### Requirement 2 — A framework hook runs the hook git would have run (issue AC-2)

**User story:** As the maintainer of a target project, I want my own hooks to keep running in a no-commit install, so
that the framework adds to my project's checks and never silently replaces them.

- **AC-2.1** WHILE the install is no-commit, WHEN git runs a framework hook, the hook SHALL start the chained hook of
  its own name with the arguments git gave it, in the environment and working directory it inherited.
- **AC-2.2** The framework pre-push hook SHALL write to the chained hook's standard input exactly the bytes that git
  wrote to its own. Every other framework hook SHALL pass on the standard input it inherited.
- **AC-2.3** WHEN the chained hook exits non-zero, the framework hook SHALL exit with that status.
- **AC-2.4** IF the chained hook is not a file, or WHERE `os.name != "nt"` it is not executable, or it resolves to the
  running program's own file, THEN the framework hook SHALL chain nothing. It SHALL then go on as it does after a
  chained hook that exited 0. Git, too, ignores a hook without the executable bit (git-scm githooks).
- **AC-2.5** WHERE `os.name == "nt"`, WHEN the chained hook's first line starts with `#!`, the framework hook SHALL
  start the interpreter that line names, giving it the chained hook's path with `/` separators, as git passes it, and
  the arguments. It reads the name as Git for Windows `parse_interpreter` reads it: the text after the line's last `/`
  (else its last `\`), up to the first space; where that text is `env`, the name is the next word of the line. It looks
  the name up as `path_lookup(name, 1)` does: the first `<entry>/<name>.exe` (`<entry>/<name>` where the name ends in
  `.exe`) that is a file, over the absolute entries of `PATH` in order, never in the working directory. IF there is
  none, THEN the framework hook SHALL exit 1, naming the interpreter and the chained hook.
- **AC-2.6** IF the install-mode record or the chain record exists and does not match its grammar, THEN the framework
  hook SHALL exit 1, naming the record, before any hook or check starts.
- **AC-2.7** WHERE `os.name != "nt"`, IF the start of the chained hook fails with `ENOEXEC`, THEN the framework hook
  SHALL start `/bin/sh` with the chained hook's path and the arguments, as git's `start_command` does.
- **AC-2.8** WHILE the install is no-commit, a mirror copy SHALL run the chained hook of its own name and nothing else.

### Requirement 3 — The no-commit hooks judge nothing by the framework's profile (issue AC-3, AC-4)

**User story:** As the maintainer of a target project, I want the framework's hooks to leave my files and my commits to
my own rules, so that a framework I did not adopt for my code never rewrites or blocks it.

- **AC-3.1** WHILE the install is no-commit, the framework pre-commit hook SHALL run the chained hook and nothing else.
  It SHALL run no lint, format, security, type or secret check of its own.
- **AC-3.2** WHILE the install is no-commit, the hook program itself SHALL write no file in the work tree. What a
  chained hook writes is the target's own; the full checks write under the framework root's `reports/`.
- **AC-3.3** WHILE the install is no-commit, the hook program itself SHALL read no `.secrets.baseline`, and no framework
  hook SHALL fail because the work tree holds none.

### Requirement 4 — The no-commit push runs the full checks as a local run (#166 decision 2)

**User story:** As the operator, I want every push of a no-commit install to be checked as CI would check it until the
companion CI exists, so that a red change does not leave the clone unnoticed.

- **AC-4.1** WHILE the install is no-commit, WHEN the chained pre-push hook exits 0 or nothing is chained, the framework
  pre-push hook SHALL run the full checks from the work tree's top.
- **AC-4.2** WHEN the full checks do not pass, the hook SHALL refuse the push with exit 1. Its lines on standard error
  SHALL say that the full checks did not pass, and that the verdict is a local run (stage 1, until the companion CI of
  #175).
- **AC-4.3** WHEN the full checks pass, the hook SHALL print a line saying that they passed as a local run, and exit 0.
- **AC-4.4** IF the framework root's venv holds no `python`, or the framework root holds no `scripts/run_checks.py` or
  no `scripts/run_tests.py`, THEN the hook SHALL exit 1, naming what is missing.
- **AC-4.5** WHILE the install is no-commit, the pre-push hook SHALL NOT read the CI-outage marker, and SHALL NOT run a
  stage of `pre-commit` (DL-008).

### Requirement 5 — Session start keeps the no-commit hooks enabled (DL-007)

**User story:** As a worker in a no-commit install, I want a session that starts with the framework hooks switched off
(husky rewrites `core.hooksPath` in its `prepare` script) to have them switched on again, with the target's hooks
still chained.

- **AC-5.1** WHEN the session-start repair runs at the top of a work tree of a no-commit install, whose framework
  `pre-commit` and `pre-push` are files, whose framework hook directory lacks no mirror copy, and whose effective
  `core.hooksPath` resolves to the framework hook directory, it SHALL exit 0, print nothing and write nothing.
- **AC-5.2** WHEN the framework `pre-commit` and `pre-push` are files and the effective value does not resolve to the
  framework hook directory and its scope is not `worktree`, the repair SHALL write the chain record holding the
  effective value, then write the absolute local value and read it back. It SHALL exit 0 and print one line that names
  the directory and the scope and value it replaced, or says that no value was set.
- **AC-5.3** IF the framework `pre-commit` or `pre-push` is not a file, THEN the repair SHALL exit 1 and write nothing.
  It SHALL print the one failure line, which names the missing path and the setup command with `--hook-source`. IF a
  write fails, or the value read back does not resolve, THEN it SHALL exit 1 and print the one failure line, which
  names the path or git's error, or the value and its scope.
- **AC-5.4** The session-start repair SHALL exit 3 only where its directory is not the top level of a work tree.
  `gate_git_hooks.py` SHALL pass on the repair's line for a no-commit install as it does for a committed one,
  followed by the interpreter line under the same condition.
- **AC-5.5** IF the effective value has the scope `worktree`, THEN the repair SHALL exit 1 and write nothing, and its
  one failure line SHALL name that value and its scope.
- **AC-5.6** WHEN the chained directory holds as a file a githooks name other than `pre-commit` and `pre-push` that the
  framework hook directory does not hold, the repair SHALL copy the framework `pre-commit` under that name, keeping its
  mode. Its one line SHALL name the names it added.

### Requirement 6 — Linked worktrees run the same hooks (issue AC-5)

**User story:** As a worker in a per-issue worktree, I want my commits and pushes to run the same hooks as the main
checkout's, so that a worktree is never an unchecked path.

- **AC-6.1** WHEN a commit or a push runs in a linked worktree of a no-commit install, the framework hooks of the
  clone's one framework hook directory SHALL run. They SHALL chain, and start the full checks of the clone's framework
  root, as they do in the main checkout, with that worktree's top as the working directory.
- **AC-6.2** WHEN the setup step or the session-start repair runs in a linked worktree, it SHALL use the same framework
  hook directory, chain record and local `core.hooksPath` as it does in the main checkout.

### Requirement 7 — The texts name the no-commit hooks

**User story:** As the setup agent, I want Rule 8 to tell me the command that enables the no-commit hooks and how to
check them, so that no hook step is skipped any longer.

- **AC-7.1** In `prompts/setup-claude.txt` Rule 8, the rows for Part 2.2 items 1, 2, 4 and for Part 2.3 SHALL take the
  "shipped command" branch and name `python scripts/setup_hooks.py --hook-source <staging>/templates/githooks`.
- **AC-7.2** The Part 2.3 row SHALL state that the local value is the absolute framework hook directory, that the
  target's own hooks run through the chain, that `pre-commit install` refuses while `core.hooksPath` is set, and that a
  value husky rewrites is replaced and chained at the next session start.
- **AC-7.3** Rule 8 SHALL hold a "shipped command" row for Part 11 checklist items 3 and 5a's pre-push sentence, which
  states the no-commit checks: `git config --get core.hooksPath` prints the absolute framework hook directory, a commit
  runs the target's own pre-commit hook, and a push runs the full checks locally. Rule 8 SHALL hold a row "skipped:
  #172" for items 5b and 14.
- **AC-7.4** No row of Rule 8 SHALL name #179. No text of `prompts/setup-claude.txt` SHALL say that the session-start
  gate skips a no-commit install.
- **AC-7.5** The message with which `src/hooks/gate_tdd.py` `run` refuses a `core.hooksPath` bypass SHALL name no
  directory as the only hooks the project has.

## Unchanged behaviour

- **UB-1** WHILE the install-mode record is absent or holds `committed`, the hook program SHALL CONTINUE TO behave as
  #209 specifies. The commit runs the `pre-commit` stage. The push runs the type check, and runs the suite only under
  the CI-outage marker. Both hooks take `.pre-commit-config.yaml` from the work tree, else from the framework root, and
  keep their venv rules and messages.
- **UB-2** WHILE the install is not no-commit, the setup step SHALL CONTINUE TO write the relative `.githooks` at local
  scope, refuse a work tree without `.githooks`, set the execute bits, print its notes and repair at session start, all
  as today. It SHALL NOT read `--hook-source`.
- **UB-3** `framework_installer/commands.py` `enable_tracked_hooks` SHALL CONTINUE TO call `setup_hooks.enable` without
  a hook source. On a no-commit install that call SHALL CONTINUE TO return `skipped` and write nothing; #183 owns the
  no-commit update.
- **UB-4** Both hooks SHALL CONTINUE TO resolve the framework root by the #182 grammar. A record that names no usable
  root SHALL CONTINUE TO make a hook that needs the root exit 1, naming the record.
- **UB-5** An install-mode record that is not readable SHALL CONTINUE TO make the setup step's command line exit 1, and
  its session-start form print the one failure line. Both SHALL write nothing.
- **UB-6** `src/payload/scripts/run_checks.py` SHALL CONTINUE unchanged. The own text of Part 2.2 and of Part 2.3, and
  every Rule 8 row that Requirement 7 does not name, SHALL CONTINUE TO read as today.
- **UB-7** `gate_tdd.py` `run` SHALL CONTINUE TO refuse an agent's `git config core.hooksPath` writes and a
  `-c core.hooksPath=` option. It SHALL CONTINUE TO allow the command that runs the setup step, with or without
  `--hook-source`.
- **UB-8** In a directory that is not the top level of a work tree, the session-start repair SHALL CONTINUE TO exit 3
  and print nothing. The gate SHALL CONTINUE TO allow silently and never block a session start, and `hooks.py selftest`
  SHALL CONTINUE TO pass with the gate installed.

## Residuals

`design.md` § Residuals lists what this change leaves to other issues and to the findings ledger.

## User Prompts

The operator's prompts that drove this spec, verbatim from `prompts.md`:

2026-12-27, on #166:

> Split 166 into child issues using the issue intake agent

2026-12-28, decision 2 of #166, the option chosen:

> Companion CI, local runs in stage 1

2026-12-31, the backlog run that picked #179:

> /auto-work
