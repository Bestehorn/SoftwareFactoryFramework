# Prompt — issue #179: run git hooks from outside the tree and chain to the target's own

Type: FEATURE
Tier: M. The ask is one hook set for the no-commit mode, a branch of the setup step and of the session-start repair, and
the setup prompt's no-commit rows, with one design choice: how a framework hook finds and runs the hook git would have
run without it. It is not a new subsystem.

## Goal

In the no-commit mode (issue #177) the framework writes nothing the target tracks. Today that mode has no git hooks at
all: `scripts/setup_hooks.py` leaves `core.hooksPath` untouched and says "this is a no-commit install (#179)", and
`prompts/setup-claude.txt` Rule 8 skips Part 2.2 items 1, 2, 4 and Part 2.3 with "skipped: #179". The committed hooks
(`templates/githooks/pre-commit`, `pre-push`, since #209 one Python program) assume a tracked `.githooks/`, a root
`.pre-commit-config.yaml` and a committed `.secrets.baseline`, and apply the framework's lint profile.

In the no-commit mode the framework's hooks live outside the target's tree, reached through an absolute
`core.hooksPath` in the clone's local config. They run the target's own hooks, never rewrite or block the target's
source on the framework's lint profile, and need no committed secrets baseline.

## Scope (the ask)

- AC-1: the no-commit setup step sets the clone's local `core.hooksPath` to an absolute directory outside the working
  tree and creates or modifies no `.githooks/`, `.pre-commit-config.yaml` or `.secrets.baseline` in the target's tree.
- AC-2: a framework hook runs the same-named hook git would have run without the framework, with the same arguments and
  standard input, and exits non-zero when that hook does.
- AC-3: in the no-commit mode the framework hooks modify no file of the target and refuse no commit or push on a
  finding of the framework's lint, format, security or type profile in the target's files.
- AC-4: no framework hook fails because `.secrets.baseline` is absent from the target's tree.
- AC-5: a commit or push from a linked worktree runs the same hooks as one from the main checkout.
- Decision 2 of #166 (2026-12-28, "Companion CI, local runs in stage 1"): until the companion's CI (#175) exists, the
  `pre-push` hook of a no-commit install runs the full checks locally and reports them as a local run.
- Unchanged: the committed install keeps the tracked `.githooks/`, the relative `core.hooksPath` and the committed
  `.secrets.baseline`.

## Out of scope

- The leak guard that refuses a push carrying a framework path (#176, N5), which builds on this hook set.
- The per-issue worktree's install (#178, N6) and the work session's tracker writes and end state (#172, N7).
- The companion's CI (#175) and the Kiro setup prompt (#194).
- The installed toolchain copies in this repository; they change only by promotion.

## Integration points (from the issue, refreshed against the code after #209)

- `templates/githooks/pre-commit`, `templates/githooks/pre-push`: one Python program, its stage from its file name.
- `src/payload/scripts/setup_hooks.py`: `enable` returns `skipped` and `session_start` exits 3 on a no-commit install.
- `src/hooks/gate_git_hooks.py`: allows silently on the setup step's exit 3.
- `src/payload/scripts/install_mode.py`: the record `framework-install-mode.json` in the git common directory.
- `src/payload/scripts/run_checks.py`: the no-commit inventory of #180, which judges the target by its own
  configuration.
- `prompts/setup-claude.txt`: Rule 8's rows for Part 2.2 items 1, 2, 4, Part 2.3 and Part 11 items 3 and 5a.
- `src/hooks/gate_tdd.py` `run`: refuses `git config core.hooksPath`.

## Tests

The spec names a test for every acceptance criterion and unchanged-behaviour clause. Runtime behaviour changes, so it
includes an automated end-to-end check run by CI on Linux and Windows (`always-test-e2e.md`): on a scratch repository
with its own hooks, run the no-commit setup step, commit a file the framework's ruff profile would rewrite, push to a
scratch bare remote; assert the target's hooks ran, a failing one refuses the commit, the file is unchanged and
`git status --porcelain` prints nothing.
