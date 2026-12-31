# Prompt — issue #209: enable the git hooks automatically and rewrite them in Python

Type: FEATURE
Tier: M. The ask spans the hook scripts, the installer layout, the setup and update prompts and a new session-start gate, and it involves design choices: whether a session gate repairs or only warns, and how a hook starts Python on Windows. It is not a new subsystem.

## Goal

A clone runs the tracked `.githooks/` only after a manual `bash scripts/setup-hooks.sh`. Nothing runs or checks that step, so a worker finds out only when a commit or push fails. Where a system-level `core.hooksPath` is set (a corporate tool), the clone runs that tool's hooks instead. The hooks and their setup are bash.

The change has two parts:

- Every setup and update path leaves the effective `core.hooksPath` resolving to the checkout's `.githooks`, and a session that starts without it is told how to fix it, or has it fixed.
- The hooks and the setup step become one Python 3.9 standard-library implementation for every OS. Once that is proven on Windows and Linux, the bash files and the instructions that name them are removed, and `prompts/update.txt` migrates installed projects.

## Scope (the ask)

- AC-1: setup, update and `framework_install.py install`/`apply` leave the effective `core.hooksPath` resolving to `.githooks`, with no manual step.
- AC-2: a session-start gate detects that the effective `core.hooksPath` does not resolve to `.githooks` and repairs it or prints the repair command.
- AC-3: the hooks and the setup step are each one Python 3.9 stdlib implementation for every OS, with no shell script.
- AC-4: once AC-5 passes on Windows and Linux, no bash hook, no `setup-hooks.sh.template` and no `bash scripts/setup-hooks.sh` instruction ships, and `prompts/update.txt` migrates installed projects.
- AC-5: the `installer-e2e` job on Windows and Linux sets up or repairs a scratch clone whose higher-scope `core.hooksPath` is foreign, commits, pushes to a scratch bare remote and asserts that the tracked hooks ran.
- Unchanged: pre-commit keeps linting and scanning staged files; pre-push keeps running mypy (the suite only in CI-outage mode), with the per-tree `.pre-commit-config.yaml`. `core.hooksPath` stays the relative `.githooks`, and a worktree's hooks keep using the main checkout's venv. The framework root of #182 keeps being read the way the hooks read it today.

## Out of scope

- Chaining to a system hooks tool, or to the target's own hooks. That is #179 for the no-commit mode; here it is at most a residual.
- The installed toolchain copies in this repository (`.githooks/`, `scripts/setup-hooks.sh`). They change only by promotion.
- Kiro-specific hook behaviour beyond the setup prompt's instruction text.

## Integration points (from the issue; refined by research)

- `templates/setup-hooks.sh.template`: bash, sets the local `core.hooksPath .githooks`.
- `templates/githooks/pre-commit` and `templates/githooks/pre-push`: `#!/usr/bin/env bash`.
- `src/payload/scripts/framework_installer/layout.json`: ships both and never sets `core.hooksPath`.
- `prompts/setup-claude.txt`, `prompts/setup-kiro.txt` Parts 2.2/2.3, and `prompts/update.txt`: the manual step.
- `src/hooks/gate_tdd.py`: its `run` refuses `git config core.hooksPath`.
- `src/hooks/hooklib.py` `hook_interpreter`: how the framework already finds a usable Python on Windows.

## Tests

The spec names a test for every acceptance criterion and every unchanged-behaviour clause. Runtime behaviour changes, so it also includes the automated end-to-end check (AC-5) in the `installer-e2e` CI job on `ubuntu-latest` and `windows-latest` (`always-test-e2e.md`).
