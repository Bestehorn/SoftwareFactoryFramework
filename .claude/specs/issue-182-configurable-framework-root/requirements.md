# Requirements — issue #182: a configurable framework root for the hooks and the scripts

Tier: M (DL-001). Kind: FEATURE. Scope: the hook runtime (`src/hooks/hooklib.py`, `src/hooks/hooks.py` and the gates
that read through them), the listed scripts of `src/payload/scripts/`, `templates/githooks/pre-commit` and
`templates/githooks/pre-push`, their tests and the end-to-end check. Stage 2 prerequisite of #166; Claude Code only
(DL-004).

## User Prompts

Copied from `prompts.md`.

> ## 2026-12-29 — the run that picked the issue
>
> User message (the command that started the autonomous run):
>
> > /auto-work
>
> The command text: "Work this project's open-issue backlog AUTONOMOUSLY, end to end, following
> `.claude/agents/issue-work-orchestrator.md` exactly."

> ## The issue's ask, verbatim (body of #182)
>
> > Stage 2 prerequisite. Every root the framework reads is fixed. For a companion repository it
> > must tell apart the target clone (the code being changed) from the framework root (state, work
> > products, configuration, credentials) and read the second from one configured location. Scoped
> > to Claude Code.
>
> > Split 166 into child issues using the issue intake agent

> ## Operator decisions on the parent that bind this child (#166, 2026-12-28)
>
> > In scope, as its own child issues (Recommended)
>
> (Kiro: its own children; #193 carries the Kiro side of the framework root.)
>
> > Team from stage 1
>
> > Companion CI, local runs in stage 1

## Overview

Every root the framework reads is fixed today: the hook runtime takes agent state, the settings accessor, the wrapper
and the release marker from the project directory; the launcher starts `<project>/.claude/hooks/hooks.py`;
`memory_compile.py` and `merge_steward.py` take the parent of their own directory; the other listed scripts take the
working directory; the git hooks take the venv and `scripts/run_tests.py` from the main checkout. This change adds one
configured location, a record in the target clone's git common directory that names the framework root (DL-002), and
makes each of those readers take the framework's own files from that root, while git state and the files Claude Code
itself reads stay in the target clone (DL-003). With no record, nothing changes.

## Glossary

- **Target clone** — the repository whose code is changed. A session's project directory (`CLAUDE_PROJECT_DIR`) is
  its main checkout or one of its linked worktrees.
- **Git common directory** — the directory `git rev-parse --git-common-dir` names: one per clone, shared by its linked
  worktrees (git-scm.com/docs/gitrepository-layout).
- **Root record** — `framework-root.json` in the git common directory; its grammar is design D1.
- **Configured** — a directory is configured when it is the top of a checkout (main or linked worktree) whose git
  common directory holds a root record; any other directory is not configured.
- **Framework root** — the directory the root record names. It is **usable** when the record matches design D1's
  grammar and names an existing directory by an absolute path in D1's form.
- **Launcher** — `hooks.LAUNCHER`, the one-line program every hook registration runs.
- **Listed scripts** — `github_wrapper.py`, `gitlab_wrapper.py`, `framework_settings.py`, `framework_update_check.py`,
  `framework_update_issue.py`, `run_checks.py`, `memory_compile.py` and `merge_steward.py` of `src/payload/scripts/`.
- **Git hooks** — `templates/githooks/pre-commit` and `templates/githooks/pre-push`.
- **Harness files** — the files Claude Code reads from the project directory: `.claude/settings.json`,
  `.claude/settings.local.json`, `CLAUDE.md` and `.claude/rules/`.

## Requirements

### Requirement 1 — the hook runtime reads the framework from the root (issue AC-1)

As a person whose framework lives beside the target clone, I want the hooks to start from the framework root and keep
their state there, so that the target clone receives no framework file.

- **AC-1.1** WHEN a hook registration runs the launcher for a configured project directory whose framework root is
  usable, THE launcher SHALL start `<framework root>/.claude/hooks/hooks.py`, and SHALL exit 0 without starting a
  dispatcher when that file is absent.
- **AC-1.2** WHILE the project directory is configured with a usable root, THE hook runtime SHALL read and write agent
  state — the run registry and run directories, the hook decision log, the gate counters and the freshness cache —
  under `<framework root>/.claude/agent-state`, and SHALL look for the clone's live runs there.
- **AC-1.3** WHILE the project directory is configured with a usable root, THE hook runtime SHALL load the settings
  accessor from `<framework root>/scripts/framework_settings.py` with the framework root as its root, and SHALL take
  the wrapper from `<framework root>/scripts/` and the interpreter that runs it from the framework root's venv, else
  the running interpreter.
- **AC-1.4** WHILE the project directory is configured with a usable root, THE hook runtime SHALL read the release
  marker `.claude/FRAMEWORK_COMMIT` and the contract version `.claude/hooks/CONTRACT_VERSION` under the framework root.
- **AC-1.5** WHILE the project directory is configured with a usable root, THE hook runtime SHALL run every git command
  it issues in the project directory, SHALL run the wrapper with the project directory as its working directory, and
  SHALL read and write the harness files in the project directory.

### Requirement 2 — the scripts read the framework from the root (issue AC-2)

As a person who runs the framework's scripts from the target clone, I want them to keep the framework's files under the
framework root, so that the target clone receives none of them.

- **AC-2.1** WHEN a listed script is started with a configured directory as its working directory and the framework
  root is usable, THE script SHALL read and write settings, credentials, the findings ledger, the lessons, the map and
  reports under the framework root.
- **AC-2.2** WHEN a listed script is started that way, THE script SHALL read the target clone's own state in the working
  directory: the wrappers' `origin` remote, `run_checks.py`'s tracked files and the paths it checks, the repository
  `merge_steward.py` runs git in, and the `CLAUDE.md` and `.claude/rules/` that `memory_compile.py` measures.
- **AC-2.3** WHEN `framework_update_check.py` or `framework_update_issue.py` is started that way, THE script SHALL read
  the installed release and the trunk, and keep its result record, in the framework root's own clone.
- **AC-2.4** WHEN a git hook runs in a checkout whose git common directory holds a root record naming a usable root,
  THE git hook SHALL take the venv and `scripts/run_tests.py` from the framework root, and `.pre-commit-config.yaml`
  from the work tree, else from the framework root.

### Requirement 3 — a root that is not usable (issue AC-3)

As a person who mistyped or moved the framework root, I want the scripts to stop and say where they looked, and the
hooks never to wedge a session.

- **AC-3.1** IF a listed script is started with a configured directory as its working directory and the framework root
  is not usable, THEN the script SHALL exit non-zero before it reads or writes a framework file, with a message that
  names the root record and the path the record holds, where it holds one.
- **AC-3.2** IF a git hook finds a root record whose framework root is not usable, THEN the git hook SHALL exit
  non-zero with a message that names the root record, and SHALL run nothing else.
- **AC-3.3** IF the project directory is configured and the framework root is not usable, THEN the launcher SHALL exit
  1 without starting a dispatcher, with a message on standard error that names the root record; the hook runtime SHALL
  resolve every path as for a directory that is not configured; and no gate SHALL block for that reason.

### Requirement 4 — one resolution per half (issue AC-4)

As a maintainer, I want the root resolved in one place per half, so that no reader can drift from the others.

- **AC-4.1** THE hook runtime SHALL resolve the framework root through one function of `src/hooks/hooklib.py`, and
  every reader of AC-1.2 to AC-1.4 that runs with the library loaded SHALL take its root from that function; the
  library-free degraded Stop counter SHALL take the directory above the `.claude/hooks` it runs from.
- **AC-4.2** THE listed scripts SHALL resolve the framework root through one function of
  `src/payload/scripts/framework_settings.py`, called once per run.
- **AC-4.3** WHEN the launcher, the hook runtime's function, the scripts' function and the git hooks are given the same
  directory and the same root record, THEY SHALL resolve the same framework root, or all find it not usable.

### Requirement 5 — the end-to-end check (issue AC-5)

As a maintainer, I want the pipeline to prove that a target clone stays clean, so that no framework file leaks into it.

- **AC-5.1** THE end-to-end check SHALL build a target clone and a framework root in a second directory, write the root
  record, and from the target clone's checkout run, as child processes, one gate through the real launcher, a ledger
  write (`memory_compile.py ledger add`) and a settings read (`framework_settings.py get`), asserting that each acted
  on the framework root.
- **AC-5.2** WHEN those runs are done, `git status --porcelain --untracked-files=all` in the target clone SHALL print
  nothing.

## Unchanged behaviour

- **UB-1** WHERE a directory is not configured, every path SHALL CONTINUE TO resolve as today, and every message and
  argument SHALL CONTINUE TO name a path as today.
- **UB-2** A gate SHALL CONTINUE TO fail open when the settings accessor or the wrapper is absent from the directory it
  is read from.
- **UB-3** A hook registration written with today's launcher SHALL CONTINUE TO start
  `<project>/.claude/hooks/hooks.py`, and SHALL CONTINUE TO count as the framework's entry for `hooks.py registration
  --local`, `--no-commit` and `--check`.
- **UB-4** WHILE the host is Kiro, the hook runtime SHALL CONTINUE TO resolve every path under the project directory.
- **UB-5** `ci_outage_mode.py` SHALL CONTINUE TO keep its marker in the working directory's git common directory, and
  the pre-push hook SHALL CONTINUE TO read it there.

## End-to-end check

E2E: `test/e2e_installer/e2e_framework_root.py`, collected by `test/e2e_installer/pytest.ini`, run by the CI job
`installer-e2e` of `.github/workflows/ci.yml` on `ubuntu-latest` and `windows-latest`
(`python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`). It asserts AC-5.1 and AC-5.2 with child
processes only; no session and no human step. Design "End-to-end check" fixes its steps.

## Out of scope

- Writing the root record, and everything a companion repository adds on top of the root (#174).
- `prompts/setup-kiro.txt`, `.kiro/` and the Kiro launcher (#193).

## Residuals

- The companion repository holding the work products — spec and evidence directories (`gate_tdd`, `gate_spec_stop`),
  the scoped temporary directory (`gate_scoped_temp`), registering a target's hooks from the root
  (`hooks.installed_project_dir`), `framework_installer` run from the target, the budget test's `LEDGER` and `CLAUDE_MD`
  (`test_instruction_corpus_budget.py`), and a record writer refusing a root path outside printable ASCII (D1): #174.
- CI of the companion repository against the target's upstream ref: #175.
- The harness files a new linked worktree of the target needs: #178.
- Chaining the target's own git hooks and pre-commit configuration with the framework's; until then a target with its
  own `.pre-commit-config.yaml` commits without the framework's secret scan: #179.
- The freshness and update flow against the root's own trunk: #185. The Kiro side of the framework root: #193.
- On Windows a git hook whose environment lacks `OS` refuses a drive-letter record the Python readers accept (D10).
