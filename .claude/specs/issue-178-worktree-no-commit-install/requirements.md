# Requirements — issue #178: give framework-created worktrees a working no-commit install

Tier: M (DL-001). Kind: FEATURE. Client: Claude Code. Inputs: `research/issue-body.md`, `research/worktree-install.md`.

## User Prompts

Verbatim from `prompts.md`, 2026-12-31, the run that picked #178:

> User (the /auto-work command): work the open-issue backlog autonomously, end to end, following
> `.claude/agents/issue-work-orchestrator.md`.

The issue's own ask (verbatim, from #178):

> In the no-commit mode the framework files are untracked. A linked worktree is a fresh checkout, so the per-issue
> worktree the framework creates off `origin/<main>` holds no `.claude/hooks`, `.claude/rules`, `scripts/` or local
> settings file. In that mode a worktree the framework creates must carry a working install, placed by a copy or link
> step after `git worktree add` and removed with the worktree. Claude Code only (Kiro is undecided on #166).

The operator's prompt on parent #166 that created the issue:

> Split 166 into child issues using the issue intake agent

## Introduction

In the no-commit mode the framework's files are hidden, untracked, in the main checkout, so the per-issue worktree that
`/work-issue` and the issue-work orchestrator create with `git worktree add` holds none of them, and its gates are inert
(`hooks.LAUNCHER` exits 0 when no dispatcher exists). This change adds one step after that `git worktree add`, in the
no-commit mode only, that gives the worktree a working install, and makes every teardown remove it with the worktree.
Claude Code only: Kiro stays out of scope until #166 decides it.

## Glossary

- **No-commit mode** — `python scripts/install_mode.py get`, run from the session's directory, prints `no-commit` (the
  record `framework-install-mode.json` in the clone's git common directory).
- **Main checkout** — the clone's main working tree: the session's directory, which holds the hidden install.
- **Hidden install** — the files the no-commit install writes in the main checkout, each matched by a `/`-anchored entry
  of the clone's exclude file `<git common dir>/info/exclude` (`prompts/setup-claude.txt` Rule 8);
  `install_mode.hidden_paths` lists them.
- **Flows** — `/work-issue` (`clients/claude/commands/work-issue.md`), the issue-work orchestrator
  (`clients/claude/agents/issue-work-orchestrator.md`) and `/close-session` Step 6
  (`clients/claude/commands/close-session.md`).
- **Per-issue worktree** — a linked worktree a flow creates with
  `git worktree add .claude/worktrees/issue-<X> -b issue-<X>-<slug> origin/<main>`: `/work-issue` "Step 3: Worktree off
  freshly-fetched `origin/<main>`", `## PREPARE` step 2, and a rework worktree cut the same way.
- **The step** — the command this change adds, which places the carried install in a per-issue worktree.
- **Carried install** — what the step places in the worktree, by copy or by link (the design's choice).
- **Teardown** — a flow's removal of a per-issue worktree: `/work-issue`'s "Close out — every mode" and its
  "Escalation and the ambiguous-issue path", `## MERGE_CLEANUP` step 2 (which `## HAND_OFF` step 4 follows) and
  `/close-session` Step 6.
- **Local settings file** — the file `hooklib.local_settings_file` names: for a linked worktree, the main checkout's
  `.claude/settings.local.json` on macOS and Linux, the worktree's own on Windows (code.claude.com/docs/en/settings,
  "Where Claude Code keeps the local file in a git repository").
- **Full local registration** — the hook entries `python .claude/hooks/hooks.py registration --local --no-commit`
  writes (#181).
- **Companion bound** — `python scripts/install_mode.py companion show` exits 0 (#174).

## Requirements

### Requirement 1 — The step runs right after `git worktree add` (issue AC-1)

**User story:** As a worker in a no-commit install, I want every per-issue worktree to receive the install before
anything runs in it, so that no command there runs without the framework.

- **AC-1.1** WHILE the mode is no-commit, WHEN a flow creates a per-issue worktree, the flow SHALL run the step on that
  worktree directly after its `git worktree add`, before any other command runs in the worktree (the per-worktree
  venv's provisioning included) and before any delegate is dispatched for it.
- **AC-1.2** AC-1.1 SHALL hold whether or not a companion is bound.
- **AC-1.3** The step SHALL be one command the framework ships, named in `/work-issue` Step 3 and in `## PREPARE`
  step 2, so the flows and the end-to-end check (AC-5.1) run the same step.

### Requirement 2 — The worktree holds a working install (issue AC-2)

**User story:** As a worker, I want the worktree to run the gates, rules and scripts of the main checkout and to stay
clean, so that work done there is checked and its status shows only that work.

- **AC-2.1** WHEN the step has exited 0, `python .claude/hooks/hooks.py selftest`, run from the worktree's top without
  `CLAUDE_PROJECT_DIR` (the Bash tool does not set it: code.claude.com/docs/en/plugins/manifest-reference, "Where each
  variable resolves"), SHALL exit 0 with no FAIL line.
- **AC-2.2** WHEN the step has exited 0, `git -C <worktree> status --porcelain --untracked-files=all` SHALL print
  nothing.
- **AC-2.3** WHEN the step has exited 0, each file of the hidden install under `.claude/hooks/` and `.claude/rules/` (a
  file there the main checkout does not track), and each path `install_mode.hidden_paths` lists under `scripts/` for the
  main checkout, SHALL be readable at the same path below the worktree's top with the bytes the main checkout held at
  the step, Python caches (`__pycache__/`) excepted.
- **AC-2.4** WHEN the step has exited 0 and no companion is bound, `hooks.LAUNCHER`, started as the harness starts a
  registered PreToolUse hook with `CLAUDE_PROJECT_DIR` naming the worktree, SHALL start the worktree's dispatcher,
  which blocks `git commit --no-verify`.
- **AC-2.5** WHERE `os.name == "nt"`, WHEN the step has exited 0, the worktree's `.claude/settings.local.json` SHALL
  hold the full local registration and the `permissions` of the main checkout's local settings file, and every `TMPDIR`,
  `TEMP` or `TMP` value of its `env` block SHALL name the worktree's own `tmp/os-temp` (`no-environment-vars.md`
  Clarification 2).

### Requirement 3 — Teardown removes the carried install, never the main one (issue AC-3)

**User story:** As a worker, I want a removed worktree to leave nothing behind and to take nothing from the main
checkout, so that the clone stays clean and its install intact.

- **AC-3.1** WHEN a teardown removes a per-issue worktree the step populated, the worktree's directory SHALL be gone
  with everything the step placed in it, and `git worktree list` SHALL no longer list it.
- **AC-3.2** WHILE such a worktree holds no tracked change and no file `git status` reports, a plain
  `git worktree remove` (no `--force`) SHALL remove it.
- **AC-3.3** After the step, and again after the teardown, every file of the main checkout's hidden install SHALL exist
  with the bytes it held before the step, on Windows as on Linux.

### Requirement 4 — A failed step stops the work in that worktree (issue AC-4)

**User story:** As the operator, I want a worktree whose install failed never to be worked in, and the failure named,
so that no ungated work is done and the cause is fixable.

- **AC-4.1** IF the step cannot place a path, THEN it SHALL exit non-zero, and its standard error SHALL name that path
  and the error.
- **AC-4.2** IF the step exits non-zero, or `install_mode.py get` exits non-zero, THEN the flow SHALL run no other
  command in the per-issue worktree and dispatch no delegate for it, SHALL remove the worktree where it exists as a
  teardown does, and SHALL escalate once as for a hard blocker, quoting that standard error on the issue.

### Requirement 5 — The automated end-to-end check (issue AC-5)

**User story:** As the maintainer, I want CI to prove the step on a real repository on Windows and Linux, so that no
person has to check a worktree by hand.

- **AC-5.1** `test/e2e_installer/e2e_worktree_install.py` SHALL build a temporary git repository holding a no-commit
  hidden install with no companion bound, create a worktree with the flows' `git worktree add` form, run the step's
  command, assert AC-2.1, AC-2.2, AC-2.4, AC-2.5 (on Windows), AC-6.1 and AC-6.2, remove the worktree with a plain
  `git worktree remove`, and assert AC-3.1 and AC-3.3.
- **AC-5.2** The `installer-e2e` job of `.github/workflows/ci.yml` SHALL run it on `ubuntu-latest` and `windows-latest`
  through its existing command `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`, which collects
  it by `test/e2e_installer/pytest.ini` (`python_files = e2e_*.py`), with no change to the job. No step of the check
  SHALL need a person.

### Requirement 6 — The carrying respects Claude Code's and git's rules

**User story:** As the maintainer, I want the step to keep the worktree usable by Claude Code and to touch no tracked
file and no secret, so that the carried install costs nothing outside the worktree.

- **AC-6.1** The step SHALL make neither `<worktree>/.claude` nor `<worktree>/.claude/worktrees` a symbolic link or a
  junction: Claude Code refuses to create a worktree when `.claude`, `.claude/worktrees` or the worktree directory
  itself is a symlink (code.claude.com/docs/en/worktrees, "Worktree creation fails on a symlinked path").
- **AC-6.2** The step SHALL write no path that `git -C <worktree> ls-files` lists and no path outside the worktree,
  Python caches (`__pycache__/`) excepted.
- **AC-6.3** The step SHALL place no file of the main checkout's `credentials/` in the worktree, except one that a
  command the flows run with the worktree as working directory reads; the design names each such command.
- **AC-6.4** The carried install SHALL hold nothing of the main checkout's `.claude/worktrees/`, `.claude/agent-state/`
  or `.claude/specs/`.

The copy-or-link choice is the design's; the facts it weighs are `research/worktree-install.md` §5 (and
`hooks.HERE` resolves links, so a linked dispatcher reports the main checkout from `hooks.installed_project_dir`).

### Requirement 7 — The texts name the step

**User story:** As an agent running the flows or the setup prompt, I want the texts to say when the step runs and what
the teardown does with it, so that I follow it without inferring it.

- **AC-7.1** `/work-issue` Step 3 and `## PREPARE` step 2 SHALL name the step, its no-commit condition and AC-4.2's
  path. Each teardown's text SHALL state that the removal takes the carried install with it.
- **AC-7.2** `prompts/setup-claude.txt` Rule 8 SHALL no longer list the per-issue worktree's install (#178) as not yet
  available, and its per-issue worktree paragraphs (Part 13's "Per issue the orchestrator works in a git worktree" and
  the `/work-issue` mode's item 3, "Per-issue worktree for parallel work") SHALL name the step for the no-commit mode.

## Unchanged behaviour

- **UB-1** WHILE `install_mode.py get` prints `committed`, the flows SHALL CONTINUE TO create and remove per-issue
  worktrees as today: the step does not run, and every teardown runs today's commands.
- **UB-2** `hooks.LAUNCHER` SHALL CONTINUE TO exit 0 and start no gate when the dispatcher it resolves is absent, so a
  worktree without the install stays inert, not blocking.
- **UB-3** The step and the teardown SHALL CONTINUE TO leave the clone's records in the git common directory unchanged:
  `framework-install-mode.json`, `info/exclude`, `framework-root.json`, `framework-hooks/`,
  `framework-hooks-chain.json` and the local `core.hooksPath`.
- **UB-4** The `claim-before-worktree` gate (`gate_claim.WORKTREE_ADD_RE`) SHALL CONTINUE TO see each flow's
  `git worktree add` as a command of its own and block it until the issue's claim is visible.
- **UB-5** Kiro SHALL CONTINUE unaffected: `clients/kiro/` and `prompts/setup-kiro.txt` do not change.

## Out of scope

- The update worktrees — `## UPDATE` item 2, `framework-update.md` item 3 (the red update PR), `prompts/update.txt`
  step 3 "Isolate" and `framework_update_issue.py` `ModeStep._settings_pull_request` — belong to #183 (N8): each exists
  only to update the install, and Rule 8 lists "the update of this install (#183)" as not yet available and its Part 5.3
  `framework_update_issue.py labels` row as "skipped: #183".
- The merge steward's train worktree (`merge_steward.py`, `worktree add --detach`) belongs to #172: Rule 8's Part 7.1
  row ("the steward, its workflows, the labels, the bootstrap pull requests") is "skipped: #172".
- Refreshing a carried install after the main checkout's install changes (#183).
- Worktrees Claude Code creates itself (`--worktree`, subagent `isolation: worktree`, desktop sessions) and worktrees
  made by hand.
- Kiro (#166).

## Open questions resolved

1. **Which paths must a worktree carry?** The requirements fix the minimum the ask names: `.claude/hooks/`,
   `.claude/rules/` and the hidden paths under `scripts/` (AC-2.3), and on Windows the local settings file (AC-2.5).
   Commands run as `cd <worktree> && …` with no `CLAUDE_PROJECT_DIR`, so they start the worktree's own files, and
   `CLAUDE.md` files and `.claude/rules/` load from the worktree (code.claude.com/docs/en/worktrees, "Worktree sessions
   from the desktop app"). Not needed: the git hooks, whose directory, chain record and `core.hooksPath` the git common
   directory shares (research §1), and `.claude/agents`, `.claude/commands` and `.claude/skills`, which a worktree made
   with `git worktree add` reads through from the main checkout (worktrees, "What worktrees share with the main
   checkout"). Whether `CLAUDE.local.md`, `.claude/docs/`, `.mcp.json` and `config/framework.json` are also carried is a
   design choice within Requirement 6.
2. **Is an untracked `.worktreeinclude` honoured for a plain `git worktree add`?** No: it applies to "every worktree
   Claude Code creates with git" (worktrees, "Copy gitignored files into worktrees"), and a plain `git worktree add`
   gets nothing (anthropics/claude-code#83953, closed as not planned). Whether an untracked file or an `info/exclude`
   match counts is not documented. The step does not rely on it.
3. **Do the update worktrees belong here?** No: #183, as `## Out of scope` states.

## Residuals

- At stage 1 a spec directory under the worktree that the exclude file matches is deleted by a plain
  `git worktree remove`, which deletes ignored files (research §2): the no-commit work session is #172's.
- Claude Code also keeps the local file with the worktree when the repository root or its `.git` or `.claude` entry is
  not owned by the user (code.claude.com/docs/en/settings); `hooklib.local_settings_file` encodes Windows only (#96).
  Not this ask: a findings-ledger row.
