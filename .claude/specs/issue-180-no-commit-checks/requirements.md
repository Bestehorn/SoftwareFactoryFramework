# Requirements — issue #180: run the checks without editing the target's pyproject.toml

Tier: M (as filed; the claim comment on #180). Kind: FEATURE. Scope: `src/payload/scripts/run_checks.py`,
`src/payload/scripts/run_tests.py`, one reader added to `src/payload/scripts/install_mode.py`, the rows of Rule 8 of
`prompts/setup-claude.txt` that name #180, their tests and the end-to-end check. Child N3 of #166, stage 1 (hidden in
the tree); Claude Code only.

## User Prompts

Copied from `prompts.md`.

> ## 2026-12-27 — the operator (the split that filed #180)
>
> Split 166 into child issues using the issue intake agent

> ## 2026-12-27 — the Ask of issue #180, as intake wrote it
>
> Setup merges ruff, mypy, pytest and bandit sections and dev extras into the target's `pyproject.toml`
> (`prompts/setup-claude.txt` Part 4). In the no-commit mode that file is not edited, and `run_checks.py` and
> `run_tests.py` must still work: what the framework needs arrives by flag or from a file outside the tracked tree,
> and the target's own lint and test profile, not the framework's, governs the target's source. Scoped to Claude Code.

> ## 2026-12-30 — the operator (starting this run)
>
> /auto-work

## Overview

In the committed install the framework's lint, type, security and test profile reaches the target through the sections
setup merges into the target's `pyproject.toml` (Part 4), and the checks judge every file under `LINT_PATHS`,
`BANDIT_PATHS` and `src` by it. The no-commit mode (#177) edits no tracked file, places the framework's files beside
the target's in `scripts/` and `test/`, and hides them through the clone's exclude file. This change makes both scripts
read the mode #177 records and, in the no-commit mode, judge the target's source by the target's own configuration,
judge the framework's files by the framework's profile passed by flag, keep every report out of `git status`, and name
where a missing tool is installed from. The committed install's command lines do not change.

## Glossary

- **No-commit mode** — the state `install_mode.read_mode` returns as `no-commit` (#177). **Committed install** — every
  other state (`committed`, `not-installed`) and a directory whose mode is not read (AC-6.3).
- **Hidden path** — a path that an anchored, wildcard-free entry of the clone's exclude file names and that exists
  under the project root (DL-003).
- **Framework file** — a Python file that is a hidden path or lies below one.
- **Target's source** — the files under a check's paths (`LINT_PATHS` for ruff, `BANDIT_PATHS` for bandit, `src` for
  mypy) that are neither a hidden path nor below one; for the secret scan, the tracked files not named
  `.secrets.baseline` that are no framework file.
- **Configures a tool** — the project root holds a file the tool reads its configuration from (design D3, DL-001).
- **The framework's profile** — what the framework's own CI judges its shipped files by: the ruff settings of
  `src/hooks/ruff.toml`, the bandit skips of the framework's own `[tool.bandit]`, and the hook suite's `pytest.ini`
  (DL-002).
- **Target half, framework half** — the two checks a no-commit lint or security check becomes: one judges the target's
  source, the other the framework files.

## Requirements

### Requirement 1 — no framework section, no tracked change (issue AC-1)

As an operator of a repository that accepts none of the framework's files, I want the checks to run on the repository
as it is, so that running them never edits it.

- **AC-1.1** WHILE in the no-commit mode, WHEN `run_checks.py` or `run_tests.py` runs on a target whose
  `pyproject.toml` holds none of the sections setup writes, THE script SHALL build every command from the target's own
  configuration files and the framework's flags, and no command SHALL depend on a section setup writes.
- **AC-1.2** WHILE in the no-commit mode, WHEN either script runs, THE commands it starts SHALL write no tracked file,
  also where the target's ruff configuration turns fixes on and where the secret scan would update its baseline.

### Requirement 2 — the target's source by its own configuration (issue AC-2)

As a contributor to the target, I want its source judged as its own maintainers judge it, so that every finding the
scripts report is one the target cares about.

- **AC-2.1** WHILE in the no-commit mode, WHERE the target configures ruff, mypy, bandit or detect-secrets, THE check
  of that tool SHALL judge the target's source with the target's configuration and with no option of the framework's
  profile.
- **AC-2.2** WHILE in the no-commit mode, WHERE the target does not configure one of these tools, THE check of that
  tool SHALL judge none of the target's source and SHALL pass with a note naming the configuration it looked for
  (DL-001).
- **AC-2.3** WHILE in the no-commit mode, no check that judges the target's source SHALL be run on a framework file.

### Requirement 3 — the framework's files by the framework's profile (issue AC-3)

As the framework's maintainer, I want the files the framework placed in the tree judged as its own CI judges them, so
that a local edit to one is caught and the target's profile fails one only in a case Residuals name.

- **AC-3.1** WHILE in the no-commit mode, THE ruff lint, ruff format and bandit checks SHALL each judge every framework
  file under their paths by the framework's profile, passed by flag, and SHALL read no configuration file of the
  target for it.
- **AC-3.2** THE framework's profile passed by flag SHALL equal the ruff settings of `src/hooks/ruff.toml` and the
  bandit skips of the framework's own `[tool.bandit]`.

### Requirement 4 — the target's tests under its own configuration (issue AC-4)

As a contributor, I want the target's tests run as the target configures them, so that a coverage floor or an option
the target never chose cannot fail its suite.

- **AC-4.1** WHILE in the no-commit mode, WHEN `run_tests.py` runs, THE pytest command SHALL carry no option that sets
  or overrides pytest configuration beyond the reporting, worker and junit options of the committed install, and SHALL
  keep every hidden path out of collection.
- **AC-4.2** WHILE in the no-commit mode, WHEN `run_tests.py --coverage` runs, THE script SHALL add no coverage option,
  so that a coverage gate applies only where the target's own pytest configuration declares one.
- **AC-4.3** WHILE in the no-commit mode, THE `e2e` check SHALL run the target's `test/e2e` without overriding the
  target's pytest options.

### Requirement 5 — reports out of `git status` (issue AC-5)

- **AC-5.1** WHILE in the no-commit mode, THE scripts SHALL write every report — the per-group JSON, the junit report,
  the bandit reports and the secret scan's baseline copy — under the framework root's `reports/`, so that with the
  exclude entries Rule 8 writes, `git status --porcelain --untracked-files=all` shows none of them (DL-004).

### Requirement 6 — the mode (work item 1)

- **AC-6.1** WHEN either script starts, THE script SHALL take the install mode from `install_mode.read_mode` once,
  before it lists, summarizes or starts any command.
- **AC-6.2** IF the mode record is malformed, the exclude file or, for `run_checks.py`, a target configuration file
  cannot be read, or `scripts/install_mode.py` exists beside the script and fails to import, THEN THE script SHALL
  start no command and SHALL exit non-zero with the reason on standard error.
- **AC-6.3** WHERE `scripts/install_mode.py` is absent beside the script, or git names no clone for the working
  directory, THE script SHALL run as the committed install, in the second case with one line on standard error naming
  why the mode was not read (DL-008).

### Requirement 7 — where the tools come from (work item 3)

- **AC-7.1** WHILE in the no-commit mode, WHEN a check's tool or pytest is missing, THE message SHALL name the
  running interpreter's `-m pip install` command for the package that provides it, and SHALL name neither the target's
  `.[dev]` extra nor its dependency manifest.
- **AC-7.2** THE rows of Rule 8 of `prompts/setup-claude.txt` for Part 4 and for Part 11 checklist items 4 and 5 SHALL
  take the untracked-only branch: the check tools installed into `venv/` by name with `pyproject.toml` untouched, item
  4 run with its seeded failures in framework files and item 5 without its `addopts` bullet; no row SHALL name #180 as
  a skipped step (DL-007).

## Unchanged behaviour

- **UB-1** WHILE in the committed install, both scripts SHALL CONTINUE TO build the command lines they build today,
  in `CHECKS`, `--list` and `--print-command` too.
- **UB-2** Both scripts SHALL CONTINUE TO report every failure of a run: `run_checks.py` runs every check of every
  requested group after a failing one, and `run_tests.py` refuses the fail-fast flags, adds its reporting options and
  bounds `--workers local`.
- **UB-3** WHILE a root record names a usable framework root (#182), both scripts SHALL CONTINUE TO name the
  framework's own files and `reports/` under that root, in either mode.

## End-to-end check

E2E: `src/payload/test/test_run_checks_no_commit_e2e.py`, collected by the default suite and so run by the `tests` leg
of CI's `verify` job (`python scripts/run_checks.py --group tests`). A temporary git repository whose tracked
`pyproject.toml` carries its own ruff and pytest profile and whose `.secrets.baseline` records one of its secrets
receives the scripts as a hidden install (the copies, Rule 8's exclude entries, the mode record), and both scripts run
as child processes. It asserts AC-1.1, AC-1.2, AC-2.1, AC-2.2, AC-2.3, AC-3.1, AC-4.1, AC-4.2, AC-5.1 and UB-2: the
target's profile decides the target's findings and the framework's profile the framework files', `pyproject.toml` and
`.secrets.baseline` are byte-identical, and `git status --porcelain --untracked-files=all` prints nothing. No session
and no human step (DL-009).

## Out of scope

- `prompts/setup-kiro.txt` and Kiro (#194 to #196); the git hooks outside the tree that will call these scripts
  (#179); the companion repository's CI (#175).
- Linting `.claude/hooks/`, which the committed install leaves out too; the `framework-verify` and `hook-suite`
  checks, which already read only the framework's own files.

## Residuals

Each is a findings-ledger row unless it names an issue.

- Not judged: the target's source outside `LINT_PATHS`, `BANDIT_PATHS`, `src`; a configuration not looked for (a ruff
  file below the root, a bandit file passed with the target's own `-c`, mypy's `files`); the framework's `test/` files.
- Judged otherwise: by ruff's formatter where the target formats with another tool; by the committed lines, a fixing
  `ruff check` among them, where git fails in a no-commit clone; by mypy, a hidden module the target imports (DL-013).
- Secret scan: none without a `.secrets.baseline` (#179); a root record shares one copy; exit 3 asks to `git add` it.
- Hidden paths: D2 keeps `..` and symbolic links that resolve below the root, `,` and trailing spaces; bandit's `-x`
  drops a target file whose path holds a hidden path; target halves lint a hidden name of `LINT_PATHS`; no secret scan
  reads a tracked framework file.
- Reporting: a note reads `[PASS]`; a batched `bandit-framework` relays its last report only; a target with no test of
  its own fails `tests/pytest` (exit 5); the E2E child runs `-n auto` (ledger row "run_checks tests workers").
