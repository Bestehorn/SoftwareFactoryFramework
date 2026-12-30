# Requirements — issue #177: the install-mode question and a no-commit path in the Claude setup prompt

Tier: M (DL-001). Kind: FEATURE. Scope: `prompts/setup-claude.txt` (Rules 1, 6 and 7, and every diverging step), the
mode script it calls, their text and script tests, and the end-to-end check. Stage 1 of #166 (hidden in the tree);
Claude Code only.

## User Prompts

Copied from `prompts.md`.

> ## 2026-12-27 — the operator (the ask of parent #166)
>
> File the companion repository, hidden-in-tree first; When applied to a repo where this is not installed, the user
> gets a question. Use the issue intake agent.

> ## 2026-12-27 — the operator (the split that filed #177)
>
> Split 166 into child issues using the issue intake agent

> ## 2026-12-27 — the Ask of issue #177, as intake wrote it
>
> `prompts/setup-claude.txt` installs only by committing. It gains the install-mode question, asked when the
> framework is not installed in the target, and a no-commit path (stage 1 of #166): the same files in the tree, no
> tracked file edited, every installed path in `.git/info/exclude`, `CLAUDE.local.md` as the root instructions, the
> target's `AGENTS.md` still loaded, the marker local, and a record of the chosen mode. That record is the interface
> the siblings read; where it lives is for the spec, as is the question's wording. Claude Code only: Kiro is
> undecided on #166.

> ## 2026-12-27 — the operator (starting this run)
>
> /auto-work

> ## 2026-12-28 — the operator's answers on #166, quoted on #177
>
> "All of these repo types are in scope" · "No, the operator discloses by hand" · "Team from stage 1"

## Overview

`prompts/setup-claude.txt` installs only by committing: Rule 6 detects a prior install by `.claude/` existing, Rule 7
asks one start-of-setup question (`update.mode`), Rule 1's merge edits files the target tracks, several Parts commit,
and Part 11 writes the marker as a file to be committed. This change adds the install-mode question, asked before any
write where the framework is not installed, and a no-commit path: the same files in the tree, no tracked file
changed, every created path in the clone's exclude file, `CLAUDE.local.md` as the root instructions importing the
target's `AGENTS.md` (DL-002), the marker untracked, and a mode record that the prompt and a script read (DL-003). A
step the no-commit path needs from a sibling issue is run where that sibling has shipped its command (hook
registration: `hooks.py registration --local --no-commit`, #181) and is otherwise skipped and named as not yet
available.

## Glossary

- **Target** — the repository setup is applied to.
- **Marker** — `.claude/FRAMEWORK_COMMIT`, the line Part 11 writes for the release Rule 7 pinned.
- **Git common directory** — the directory `git rev-parse --git-common-dir` names; one per clone, shared by its
  linked worktrees (git-scm.com/docs/gitrepository-layout).
- **Clone's exclude file** — `info/exclude` in the git common directory (`.git/info/exclude` in a main checkout); it
  applies to untracked files only and to every worktree of the clone (git-scm.com/docs/gitignore).
- **Mode record** — the file in the git common directory that holds the chosen install mode (DL-003).
- **Mode script** — the standard-library script, shipped from `src/payload/scripts/`, that the prompt calls to read
  and write the mode record and to apply the no-commit path's local writes (DL-003, DL-004).
- **Install mode** — the committed install (today's) or the no-commit mode.
- **Installed** — the target has the marker or a mode record; **not installed** — it has neither (DL-003).
- **Diverging step** — a Rule, Part or checklist item of `prompts/setup-claude.txt` that, in the committed install,
  edits a file the target tracks, creates a commit, checks that a file is committed, or writes to the target's forge.

## Requirements

### Requirement 1 — ask the install mode first (issue AC-1)

As an operator applying setup to a repository without the framework, I want to choose the install mode before
anything is written, so that a repository that accepts none of the framework's files is never edited.

- **AC-1.1** WHEN setup is applied to a target where the framework is not installed, THE prompt SHALL ask the
  operator for the install mode, offering exactly the committed install and the no-commit mode, before it writes any
  file in the target's working tree or git directory.
- **AC-1.2** WHEN the install-mode question and Rule 7's `update.mode` question are both asked, THE prompt SHALL ask
  them in one message, each in the five-line shape of `continuous-work.md`.

### Requirement 2 — the no-commit install leaves the tree clean (issue AC-2)

As an operator of a repository that accepts none of the framework's files, I want the install to leave the tracked
files and the status as they were, so that no framework file reaches a commit by accident.

- **AC-2.1** WHEN the no-commit mode is chosen for a target whose `git status --porcelain --untracked-files=all`
  prints nothing, THE install SHALL change no tracked file and create no commit, and
  `git status --porcelain --untracked-files=all` SHALL print nothing afterwards.
- **AC-2.2** WHEN the no-commit install creates a path in the working tree, THE install SHALL write an entry matching
  that path to the clone's exclude file, keeping every line the file held.
- **AC-2.3** WHILE in the no-commit mode, at each diverging step setup SHALL do exactly one of: write only untracked
  files, each excluded per AC-2.2; run a shipped command that performs the step without a commit; or skip the step
  and name it, with the issue that will provide it, in the final report.
- **AC-2.4** WHILE in the no-commit mode, the final report's "Situation" SHALL name the install mode, and Part 11's
  checklist SHALL verify that `git status --porcelain --untracked-files=all` prints nothing.

### Requirement 3 — the root instructions in `CLAUDE.local.md` (issue AC-3, restated: DL-002)

As an operator, I want the framework's root instructions to load with no `CLAUDE.md` change, and the target's own
`AGENTS.md` to keep loading, so that a session follows both. Claude Code loads `CLAUDE.local.md` beside `CLAUDE.md`,
a `CLAUDE.local.md` stops it reading `AGENTS.md`, and an `@AGENTS.md` import loads it again
(code.claude.com/docs/en/memory, "When Claude Code reads AGENTS.md").

- **AC-3.1** WHILE in the no-commit mode, setup SHALL write the root instructions of Part 8.1 to `CLAUDE.local.md` at
  the target root, and SHALL leave the target's `CLAUDE.md`, or its absence, as it was.
- **AC-3.2** WHEN the no-commit mode is chosen for a target with a root `AGENTS.md`, `CLAUDE.local.md` SHALL hold a
  line that is exactly `@AGENTS.md`.

### Requirement 4 — the marker stays local (issue AC-4)

As an operator, I want the installed release recorded without a tracked file, so that a later session and an update
know the release.

- **AC-4.1** WHILE in the no-commit mode, setup SHALL write the marker with Part 11's line, and the marker SHALL be
  untracked and matched by the clone's exclude file.

### Requirement 5 — the mode record (issue AC-5, DL-003)

As the author of a sibling change (N2 to N8), I want one record of the chosen mode that a prompt and a script read,
so that each sibling branches on it without asking the operator again.

- **AC-5.1** WHEN the operator answers the install-mode question, setup SHALL write the answer to the mode record
  through the mode script before it writes any file in the working tree.
- **AC-5.2** Rule 6's discovery SHALL take the install state from the mode script; WHILE the script reports a mode,
  setup SHALL NOT ask the install-mode question and SHALL apply that mode.
- **AC-5.3** WHEN the mode script is asked for the mode, it SHALL print the recorded mode, from the main checkout and
  from a linked worktree of the clone alike; with no mode record it SHALL print the committed install where the
  marker exists, and not installed where it does not.

## Unchanged behaviour

- **UB-1** WHEN the committed install is chosen, setup SHALL CONTINUE TO write, edit and commit what it does today;
  it differs only by the question of AC-1.1, the record of AC-5.1, and `scripts/install_mode.py`, which is installed
  with the other payload scripts.
- **UB-2** WHILE the target has the marker or a mode record, setup SHALL CONTINUE TO run without the install-mode
  question, and to ask Rule 7's `update.mode` question only where `config/framework.json` does not set `update.mode`.

## End-to-end check

E2E: an automated check builds a temporary git repository with a tracked `.gitignore`, `pyproject.toml` and
`AGENTS.md`, runs the mode script's no-commit steps as child processes (the mode record, the exclude entries, the
marker, `CLAUDE.local.md`) and asserts AC-2.1, AC-2.2, AC-3.1, AC-3.2, AC-4.1 and AC-5.3, the last also from a linked
worktree; no session and no human step (DL-004). The design fixes its directory and the CI job that runs it.

## Out of scope

- Hook registration in the local settings file (#181, N2): shipped; the no-commit path runs its command.
- Tool configuration without `pyproject.toml` (#180, N3); git hooks outside the tree (#179, N4); the leak guard
  (#176, N5); the copy step for linked worktrees (#178, N6); tracker writes (#172, N7); update by re-install and
  `prompts/update.txt` (#183, N8).
- `prompts/setup-kiro.txt` and Kiro (their own children of #166); stage 2, the companion repository.

## Residuals

- An `AGENTS.md` below the root, and `.claude/AGENTS.md`, stay hidden in the no-commit mode: the root
  `CLAUDE.local.md` counts, and the "Project instructions" setting that lifts it is ignored in project and local
  settings (code.claude.com/docs/en/memory). Findings-ledger row.
- The #166 decision that the install records whether a target requires a disclosure, so that work stops before the
  pull request (comment on #177), is not in this ask; for #172.
