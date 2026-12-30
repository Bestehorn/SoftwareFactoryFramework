# Design — issue #180: run the checks without editing the target's pyproject.toml

Requirements: `requirements.md`. Decisions: `decisions/decision-log.md`, DL-001 to DL-009. Tier M.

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

Both scripts read the install mode #177 records, once, through `install_mode.read_mode` (D1). In the committed install
nothing else changes. In the no-commit mode:

- `install_mode.py` gains `hidden_paths`, the hidden install's path list read from the clone's exclude file (D2);
- `run_checks.py` reads which tools the target configures (D3) and builds a no-commit inventory in which each lint and
  security check becomes a target half, run on the target's configuration with the hidden paths excluded, and a
  framework half, run on the framework files with the framework's profile passed by flag (D4, D5);
- `run_tests.py` adds no coverage option and keeps the hidden paths out of collection (D6);
- every report stays under the framework root's `reports/` (D7), and a missing tool's message names its `pip install`
  command; Rule 8 of `prompts/setup-claude.txt` gets the rows #180 provides (D8).

## D1 — Reading the mode (AC-6.1 to AC-6.3, UB-1; DL-008)

Both scripts import `install_mode` from their own directory, as `run_checks.py` imports `framework_settings`;
`run_tests.py` gains the `sys.path` insertion `run_checks.py` has, so a copy loaded by path imports it too. Each script
has one function, `install_state(*, root: Path)`, that `main` calls once with `Path.cwd()`:

1. Import `install_mode`. A `ModuleNotFoundError` whose `name` is `install_mode` is the committed install, with no
   message: an install older than #177 has no mode script, and every no-commit install has one (Rule 8's Part 5.3
   row copies `scripts/install_mode.py`). Any other exception the import raises refuses the run.
2. `install_mode.Clone.at(root=root)`. A `NotAGitRepositoryError` is the committed install, with one line on standard
   error: `<script>: the install mode was not read (<reason>); running as the committed install`.
3. `install_mode.read_mode(clone=...)`. `committed` and `not-installed` are the committed install. `no-commit` is the
   no-commit mode: the function then reads `install_mode.hidden_paths(clone=...)` (D2) and, in `run_checks.py`, the
   target's configuration (D3). A `ModeRecordError`, or any other `InstallModeError`, refuses the run.

The function returns `None` for the committed install, else a frozen `NoCommitInstall`: the hidden paths, and in
`run_checks.py` the `TargetConfiguration` too. `run_checks.main` calls it after `framework_settings.framework_roots`, so
a refused root record still ends the run first (UB-3), and before `--list`, `--summary-from` or any check.
`run_tests.main` calls it after `reject_failfast` and before `require_pytest` and `--print-command`. With `None`, every
builder takes today's branch (UB-1): `inventory` returns what it returns today and `CHECKS` stays
`inventory(framework=UNCONFIGURED_ROOT)`.

## D2 — The hidden paths (AC-2.3, AC-3.1, AC-4.1; DL-003)

`install_mode.hidden_paths(*, clone: Clone) -> Tuple[str, ...]`, a public reader beside `add_excludes`:

- it reads `clone.exclude_path`; a missing file gives the empty tuple, an unreadable one raises the `InstallModeError`
  `_exclude_bytes` raises;
- it takes each whole line (`whole_lines`) that decodes as UTF-8, starts with `/`, and holds none of `*`, `?`, `[` and
  `\`;
- it drops the leading `/` and one trailing `/`, and keeps the rest where it is not empty and names an existing file or
  directory under `clone.root`;
- it returns them in the file's order, each once, as `/`-separated paths relative to the root.

These are the paths of the hidden install: Rule 8 writes an anchored entry for each file setup creates (`/scripts/
run_tests.py`, `/test/test_reap_agent_temp.py`) and one for each directory it creates whole (`/.claude`, `/venv`),
before the path exists (#177 AC-2.2). Unanchored lines (`__pycache__/`, `.ruff_cache/`) and wildcard lines name no
install path. An anchored entry the operator adds for a file of their own is a hidden path too; it is untracked, so it
is not the target's source either.

For a check whose path list is `P` (`LINT_PATHS`, `BANDIT_PATHS`):

- **H(P)**, the hidden paths under `P`: the hidden paths whose first `/`-separated part is a name of `P` that exists;
- **F(P)**, the framework files under `P`: each path of `H(P)` that is a file ending in `.py`, and each `.py` file below
  a path of `H(P)` that is a directory, in sorted order; each once, in that order.

## D3 — What the target configures (AC-2.1, AC-2.2; DL-001)

`TargetConfiguration` is read once from the project root, in the no-commit mode only.

| Tool | The target configures it where the root holds | What the target half passes |
|---|---|---|
| ruff | `.ruff.toml`, `ruff.toml`, or a `pyproject.toml` that declares `tool.ruff` | nothing: ruff uses the closest configuration file and skips a `pyproject.toml` without `[tool.ruff]` (docs.astral.sh/ruff/configuration/, "Config file discovery") |
| mypy | `mypy.ini`, `.mypy.ini`, a `pyproject.toml` that declares `tool.mypy`, or a `setup.cfg` with a `[mypy]` section | nothing: mypy reads these from the working directory up to the repository root (mypy.readthedocs.io/en/stable/config_file.html) |
| bandit | a `pyproject.toml` that declares `tool.bandit`; a `.bandit` file | `-c pyproject.toml`; `--ini .bandit`. Bandit reads a TOML file only through `-c`, and a `.bandit` file only with `-r` or `--ini` (bandit.readthedocs.io/en/latest/config.html) |
| detect-secrets | `.secrets.baseline` | a copy of it (D5) |

A file declares the table `tool.<name>` when one of its lines, with surrounding whitespace removed, is `[tool.<name>]`
or starts with `[tool.<name>.` or `[[tool.<name>.`; a `setup.cfg` has a `[mypy]` section when a line so trimmed is
`[mypy]`. Files are read as UTF-8 with undecodable bytes replaced. The rule reads table headers only, because the
shipped scripts are Python 3.9 standard library, which has no TOML parser (`tomllib` is Python 3.11 and later). A file
of the table that exists and cannot be read refuses the run (Error handling).

Configuration outside the project, a user-level ruff file (`${config_dir}/ruff/`) or mypy file
(`~/.config/mypy/config`), is not the target's and is not looked for: where the root holds none of a tool's files,
that tool's target half passes with a note instead of running on defaults or on the machine's own profile (DL-001).

## D4 — The framework's profile, passed by flag (AC-3.1, AC-3.2; DL-002)

- **ruff.** `FRAMEWORK_RUFF_SETTINGS` is a tuple of `KEY = VALUE` strings, one per setting of `src/hooks/ruff.toml`,
  linter keys with their `lint.` prefix; each is passed as `--config <pair>` after `--isolated`. `--isolated` ignores
  every configuration file, and an inline override is accepted beside it, where a file path is refused (ruff
  `crates/ruff/src/args.rs`, `ConfigArguments::from_cli_arguments`; docs.astral.sh/ruff/configuration/, `--config`).
  This is the profile the framework's own CI judges `src/payload/` by, through the root `ruff.toml` that extends it;
  `layout.json` keeps the file itself out of the install (the `exclude` of the `src/hooks/` row).
- **bandit.** `FRAMEWORK_BANDIT_SKIPS` is passed as one `-s` list, with no `-c`, no `--ini` and no `-r`, so bandit reads
  no configuration file (bandit configuration page above). It equals the `skips` of the framework repository's
  `[tool.bandit]`, which its CI passes with `-c pyproject.toml`.
- **pytest.** The hook suite's `.claude/hooks/tests/pytest.ini` is already in the hidden install; it makes that
  directory the rootdir, and a `pytest.ini` takes precedence over the other configuration files
  (docs.pytest.org/en/stable/reference/customize.html). `hook_suite_argv` is unchanged.
- **mypy.** None: its path is `src`, where the hidden install writes no file (`layout.json` has no row under `src/`,
  and Rule 8 names `src/` a directory the target may use itself).

`test/test_check_profile_agreement.py` holds both constants equal to their sources (AC-3.2).

## D5 — run_checks.py: the no-commit inventory (AC-1.1 to AC-5.1)

`inventory(*, framework: Path, install: NoCommitInstall | None = None)` returns the rows below for an install. `PY` is
this interpreter, `R` is `framework / REPORTS_DIR`, and `H`, `F` are D2's.

| Group | Check | Command in the no-commit mode | A note instead, when |
|---|---|---|---|
| lint | `ruff-check` | `PY -m ruff check --no-fix --extend-exclude=<h> … <existing LINT_PATHS>` | ruff not configured, or no name of `LINT_PATHS` exists |
| lint | `ruff-format` | `PY -m ruff format --check --extend-exclude=<h> … <existing LINT_PATHS>` | as `ruff-check` |
| lint | `ruff-check-framework` | `PY -m ruff check --no-fix --isolated --config <pair> … <F(LINT_PATHS)>` | `F(LINT_PATHS)` is empty |
| lint | `ruff-format-framework` | `PY -m ruff format --check --isolated --config <pair> … <F(LINT_PATHS)>` | as `ruff-check-framework` |
| lint | `framework-verify` | unchanged | unchanged |
| types | `mypy` | `PY -m mypy src` | mypy not configured, or `src` is no directory |
| security | `bandit` | `PY -m bandit [-c pyproject.toml] [--ini .bandit] -r <existing BANDIT_PATHS> [-x <H(BANDIT_PATHS), comma-joined>] -f txt -o R/bandit.txt` | bandit not configured, or no name of `BANDIT_PATHS` exists |
| security | `bandit-framework` | `PY -m bandit -s <skips> -f txt -o R/bandit-framework.txt <F(BANDIT_PATHS)>` | `F(BANDIT_PATHS)` is empty |
| security | `detect-secrets` | `PY -m detect_secrets.pre_commit_hook --baseline R/secrets.baseline <tracked files>` | no `.secrets.baseline` |
| tests | `pytest` | unchanged; `run_tests.py` decides (D6) | — |
| tests | `hook-suite` | unchanged | unchanged |
| e2e | `e2e` | `PY <framework>/scripts/run_tests.py test/e2e`, without `-o addopts=` | unchanged (`test/e2e` absent) |

- The target halves pass each path of `H` as the value of its own `--extend-exclude=` token, which "adds additional
  files and directories on top of those already excluded" (ruff `--extend-exclude` help, configuration page above), or
  in bandit's one `-x` list, whose paths are "in addition to the excluded paths provided in the config file"
  (bandit.readthedocs.io/en/latest/man/bandit.html). The target's own exclusions stay whole, and no target half carries
  an option of the framework's profile: no `--isolated`, `--config`, `--ignore-missing-imports`, `-s`, or
  `-x src/_version.py` (AC-2.1, AC-2.3).
- `--no-fix` overrides a target configuration that turns fixes on, and `format --check` writes no file (ruff `--fix`
  and `format --check` help, same page) (AC-1.2).
- The framework halves end in their file list. `FILE_LIST_FIXED_ARGS` gains them with the count of their leading
  arguments, so `batches` splits a long list as it splits detect-secrets'. `RELAYED_REPORTS` gains `bandit-framework`.
- **The baseline copy (DL-005).** In the no-commit mode `run_check` copies `.secrets.baseline` to
  `R/secrets.baseline`, replacing a stale copy, before the detect-secrets command, as it deletes a stale bandit report
  today; `--list` copies nothing. The hook saves an updated baseline to the file it is given and exits 3
  (github.com/Yelp/detect-secrets `detect_secrets/pre_commit_hook.py`, `baseline.save_to_file`), so the tracked file is
  never written (AC-1.2). The command keeps today's count of leading arguments; its `FILE_LIST_FIXED_ARGS` entry stands.
- **Notes.** A note is a `PY -c print(<message>)` command, as `e2e_argv` prints one; every message is ASCII, as the
  framework-verify messages are, and names the check: `NOT_CONFIGURED_TEMPLATE` ("the target configures no <tool>
  (looked for <files>) - its source is left to its own checks"), `NO_TARGET_PATHS_TEMPLATE` ("none of <paths> exists -
  nothing of the target's to judge"), `NO_FRAMEWORK_FILES_TEMPLATE` ("no framework file under <paths> - nothing of the
  framework's to judge") (AC-2.2).
- `--list` lists the no-commit inventory. `run_groups`, `write_reports` and `summarize_from` are unchanged, so every
  check of every requested group runs after a failing one (UB-2).

## D6 — run_tests.py (AC-4.1, AC-4.2; DL-006)

`build_command(*, workers, coverage, junit, extra, hidden: tuple[str, ...] | None = None)`. `None` builds today's
command (UB-1). A tuple, the no-commit mode's hidden paths, builds:

- `REPORT_ARGS`, the worker resolution with its `-n`, and `--junitxml` as today (UB-2);
- no coverage option for `--coverage`: neither `--cov=`, `--cov-report` nor `--cov-fail-under`. Coverage options the
  target's own pytest configuration carries apply as they do without this script, so a gate is the target's alone
  (pytest-cov options: pytest-cov.readthedocs.io/en/latest/config.html). `main` writes one line to standard error,
  `run_tests: the no-commit mode adds no coverage option; the target's own pytest configuration decides coverage`, so
  the standard output of `--print-command` stays the argv;
- `--ignore=<h>` for each hidden path, before `extra`. pytest skips an ignored path while it collects, but still
  collects a path given on the command line (`_pytest/main.py`: `pytest_ignore_collect`, and the `isinitpath` test
  before it in `Dir.collect` and `Session.collect`), so Part 11's runs of a framework test by name keep working;
- no `-c`, `-o`, `--rootdir` or `-p`: pytest finds the target's configuration as it does without this script
  (customize page above).

`needs_slot` reads the caller's `extra`, not the added options, so the slot rule is unchanged.

## D7 — Reports and caches (AC-5.1; DL-004)

Every report stays under the framework root's `reports/` (`REPORTS_DIR`): `checks-<group>.json`, `junit.xml`,
`bandit.txt`, and in the no-commit mode `bandit-framework.txt` and `secrets.baseline`. Without a root record that is
the checkout's `reports/`, which Rule 8's entry `/reports/` hides; with one it lies outside the checkout (UB-3). The
tools' caches (`.ruff_cache/`, `.mypy_cache/`, `.pytest_cache/`, `__pycache__/`) are covered by the lines Rule 8 keeps
from Part 3. The scripts write no exclude entry.

## D8 — Where the tools come from (AC-7.1, AC-7.2; DL-007)

- `run_checks.py`: `PIP_PACKAGES` maps each module of `CONSOLE_SCRIPTS` to its package (`detect_secrets.pre_commit_hook`
  to `detect-secrets`, every other to its own name). In the no-commit mode a SKIP reason ends with
  `install it with: <PY> -m pip install <package>`, and `emit_summary`'s sentence on skipped checks says to install the
  tool into this interpreter's environment, the no-commit mode recording no dependency in the target.
- `run_tests.py`: `require_pytest(*, no_commit: bool = False)`; in the no-commit mode its message names
  `<sys.executable> -m pip install pytest` and not `.[dev]`.
- `prompts/setup-claude.txt`, Rule 8's table:
  - the Part 4 row becomes "untracked only: `pyproject.toml` is not written; the check tools go into `venv/` by name,
    `python -m pip install ruff mypy bandit detect-secrets pytest pytest-xdist`, and `scripts/run_checks.py` and
    `scripts/run_tests.py` take the target's own configuration (#180)";
  - a new row for Part 11 checklist items 4, 5: "untracked only: run as written on the target's own configuration
    (#180); item 4 seeds its two failures in two framework files under `scripts/`, a lint error and a bandit finding,
    and reverts both; item 5's `addopts` bullet is left out";
  - the skipped Part 11 row keeps items 3, 5a, 5b and 14, with #179 and #172.

  The packages are the tools the no-commit inventory runs, with `pytest-xdist` for `run_tests.py`'s bounded `-n`, as
  Part 4 names it; `pytest-cov` is not among them, because no command of the mode adds a coverage option.

## Error handling

| Condition | `run_checks.py` | `run_tests.py` |
|---|---|---|
| `scripts/install_mode.py` absent beside the script | the committed install, no message | the same |
| its import raises anything else | the reason on standard error, exit `EXIT_MODE_REFUSED` (2); nothing listed, summarized or run | the reason on standard error, exit 1 through `sys.exit`, as `require_pytest` exits; pytest not started |
| `NotAGitRepositoryError` | the committed install, one line on standard error (D1) | the same |
| `ModeRecordError`, or another `InstallModeError` (an unreadable exclude file) | each of its `details` on standard error, exit 2, nothing run | its `details` on standard error, exit 1 |
| a configuration file of D3 exists and cannot be read | `run_checks: <file>: cannot be read: <reason>`, exit 2, nothing run | not read |
| the baseline copy fails | the detect-secrets check fails with one `--- ERROR` line and exit 127, as a command that cannot start; every other check runs (UB-2) | — |
| a refused root record (#182) | as today, before the mode is read | — |

The module docstrings gain a section on the no-commit mode, and `run_checks.py`'s EXIT CODES names the refused mode
state under exit 2.

## Security considerations

- Every command stays an argv list started without a shell (`invoke`, `subprocess.call(args=list(argv))`).
- A hidden path reaches a command only as the value of an `--opt=value` token (`--extend-exclude=`, `--ignore=`),
  inside bandit's `-x` value, or as a framework file whose path starts with a name of the check's path list, so none is
  read as an option.
- The exclude file and the configuration files are the clone's own; nothing is fetched and no credential is read. The
  baseline copy holds what the tracked baseline holds, under the hidden `reports/`.

## Test plan

Unit tests run in-process with `subprocess.call` replaced by a recorder, as `test_run_checks.py` does today; a stand-in
for `install_mode.Clone.at` returns a scratch clone whose git common directory is a plain `.git` directory, so `read_mode`
and `hidden_paths` read real files and no git runs.

### `src/payload/test/test_run_checks.py`

- `test_no_commit_inventory_names_both_halves` — every row of D5 in its group.
- `test_no_commit_commands_name_no_framework_section` — on a `pyproject.toml` that declares no table: no command
  carries `-c pyproject.toml`, `--ignore-missing-imports` or `-x src/_version.py`, and the target halves are notes.
- `test_target_halves_take_the_target_configuration` — parametrized over D3's files: each configured tool's command,
  with no option of the framework's profile.
- `test_an_unconfigured_tool_passes_with_a_note` — through `run_check`: PASS, the output names the files looked for.
- `test_target_halves_exclude_every_hidden_path_under_their_paths` — each path of `H(P)` in its own `--extend-exclude=`
  token and in bandit's `-x` list; no hidden path outside `P`.
- `test_framework_halves_judge_the_framework_files_by_the_profile` — `--isolated`, each pair after `--config`, then
  `F(P)` with a file below a hidden directory; bandit with `-s` and no `-c`, `--ini` or `-r`.
- `test_a_long_framework_file_list_runs_in_batches` — every batch keeps the framework half's leading arguments.
- `test_target_ruff_halves_never_write` — `--no-fix` on the check, `--check` on the format.
- `test_detect_secrets_scans_a_copy_of_the_target_baseline` — the copy is made before the command and named by it; a
  recorder that writes the copy leaves `.secrets.baseline` byte-identical; `--list` makes no copy.
- `test_every_no_commit_report_lies_under_reports` — every `-o`, `--baseline` and `--junit` path and the per-group JSON.
- `test_no_commit_e2e_keeps_the_target_pytest_options`.
- `test_the_mode_is_read_once_before_any_check` — a counting stand-in for `install_mode.read_mode`, under `--list`,
  `--summary-from` and a run.
- `test_an_unreadable_state_refuses_before_any_check` — parametrized: a malformed record, a directory at the exclude
  file's path, a directory named `pyproject.toml`, an `install_mode` whose import raises; exit 2, the reason on standard
  error, no command recorded.
- `test_committed_states_list_todays_commands` — parametrized: record `committed`, a marker and no record, neither,
  `install_mode` absent, a `NotAGitRepositoryError` with its line on standard error; `--list` prints the listing of
  `CHECKS`.
- `test_a_missing_tool_names_its_pip_command` — the no-commit SKIP reason and summary; the committed text as today.
- `test_a_root_record_keeps_the_framework_files_under_the_root_in_no_commit`.
- `test_a_failing_no_commit_check_stops_no_other`.

### `src/payload/test/test_run_tests.py` (new: no module tests `run_tests.py` today)

It loads `scripts/run_tests.py` beside its own directory by path, as `test_run_checks.py` loads its script.

- `test_no_commit_coverage_adds_no_coverage_option`.
- `test_no_commit_command_ignores_every_hidden_path` — one `--ignore=` per hidden path, before the caller's arguments.
- `test_no_commit_command_keeps_reporting_workers_and_junit`.
- `test_no_commit_coverage_note_goes_to_standard_error` — `--print-command --coverage` prints the argv alone on
  standard output.
- `test_committed_command_is_todays` — parametrized over the worker forms, `--coverage` and `--junit`: the argv from
  `REPORT_ARGS`, `COVERAGE_SOURCE` and `COVERAGE_THRESHOLD` as today.
- `test_fail_fast_is_refused_in_both_modes`.
- `test_missing_pytest_names_its_pip_command` — the committed message still names `.[dev]`.
- `test_the_mode_is_read_once_before_the_command`.
- `test_an_unreadable_state_refuses_before_pytest`.
- `test_install_mode_absent_or_no_clone_is_the_committed_install`.

### `src/payload/test/test_install_mode.py`

- `test_hidden_paths_are_the_anchored_existing_entries` — a property, as the module's `exclude` property is: drawn
  exclude files mixing anchored and unanchored lines, wildcards, backslashes, comments, negations, CRLF endings, a last
  line without a line feed, duplicates and trailing slashes, over existing and absent files and directories; the result
  equals an oracle applying D2's rule, in the file's order, each path once.
- `test_hidden_paths_without_an_exclude_file_is_empty`.
- `test_hidden_paths_from_a_linked_worktree_reads_the_common_exclude_file`.

### `test/test_check_profile_agreement.py` (new)

- `test_the_framework_ruff_settings_are_the_hooks_profile` — the pairs of `FRAMEWORK_RUFF_SETTINGS`, each parsed as
  TOML and merged, equal `src/hooks/ruff.toml` parsed; with `tomllib`, or `tomli` below Python 3.11, where pytest
  depends on it (`tomli>=2; python_version<'3.11'`, github.com/pytest-dev/pytest `pyproject.toml`).
- `test_the_framework_bandit_skips_are_the_framework_skips` — equal to the `skips` of the root `pyproject.toml`'s
  `[tool.bandit]`.

### `test/test_install_mode_texts.py`

`DIVERGING_STEPS`: the Part 4 step takes `UNTRACKED_ONLY` and names `python -m pip install` and `#180`; a new step for
Part 11 items 4, 5 takes `UNTRACKED_ONLY` and names `#180` and `bandit finding`; the skipped Part 11 step names #179 and
#172 only; `SKIP_ISSUES` loses 180; the module docstring follows.

### End-to-end — `src/payload/test/test_run_checks_no_commit_e2e.py`

Collected by the default suite (`testpaths` holds `src/payload/test`), so the `tests` leg of the `verify` job of
`.github/workflows/ci.yml` runs it (DL-009). Every git call passes the identity options of `test_merge_steward.py` and
an empty `core.excludesFile`, as `test/e2e_installer/e2e_installer.py` `FixtureGit` does. Every child runs with this
process's environment minus every `GIT_` variable and with `HOME` and `USERPROFILE` naming a directory under
`tmp_path`: the child suite then takes its host-wide slot in that home's lock directory (`suite_semaphore`
`default_lock_dir`, from `Path.home()`), never waiting on the slot the enclosing suite holds, and no user-level ruff,
mypy or git configuration reaches it.

1. **Target.** A git repository with, committed: a `pyproject.toml` whose `[tool.ruff]` sets a line length below the
   framework's and turns fixes on, whose `[tool.ruff.lint]` selects `E501` and `F401` only, and whose
   `[tool.pytest.ini_options]` sets `testpaths = ["test"]`; `src/app/mod.py`, holding a comment line longer than the
   target's line length and shorter than the framework's, an unused import, and two imports out of isort order;
   `test/test_app.py`, a passing test.
2. **Hidden install.** Copies of `run_checks.py`, `run_tests.py`, `install_mode.py`, `framework_settings.py`,
   `framework_update_check.py` and `suite_semaphore.py` from `src/payload/scripts/` into `scripts/`; a framework file
   `scripts/seeded_framework.py` holding a comment line longer than the framework's line length; a framework test
   `test/test_hidden_framework.py` that fails when it runs. `install_mode.py exclude` writes an anchored entry for each,
   `/reports/`, `__pycache__/`, `.ruff_cache/`, `.mypy_cache/` and `.pytest_cache/`; `install_mode.py set --mode
   no-commit` writes the record. Before any run, `git status --porcelain --untracked-files=all` prints nothing.
3. **Runs**, from the repository root: `python scripts/run_checks.py --group lint --group types --group security
   --group tests`, then `python scripts/run_tests.py --coverage --print-command`.
4. **Assertions.**
   - `run_checks.py` exits 1 and its `=== FAILED CHECKS` block lists `lint/ruff-check` and `lint/ruff-check-framework`
     and nothing else (UB-2).
   - `ruff-check`'s output names `src/app/mod.py` with `E501` and `F401`, no `I001`, and no path under `scripts/` or
     `test/test_hidden_framework.py` (AC-2.1, AC-2.3).
   - `ruff-check-framework`'s output names `scripts/seeded_framework.py` with `E501` and no other framework file
     (AC-3.1); this also proves the framework half reads the hidden files.
   - `types/mypy`, `security/bandit` and `security/detect-secrets` pass with their notes (AC-2.2); `tests/pytest` passes,
     and `reports/junit.xml` names `test_app` and not `test_hidden_framework` (AC-4.1).
   - `pyproject.toml` and `src/app/mod.py` are byte-identical to their committed bytes (AC-1.1, AC-1.2).
   - `reports/` holds the per-group JSON of the four groups, `junit.xml` and `bandit-framework.txt`, and
     `git status --porcelain --untracked-files=all` prints nothing (AC-5.1).
   - `--print-command` prints no `--cov` option and an `--ignore=` for every hidden path (AC-4.1, AC-4.2).

### Traceability

| Id | Tests |
|---|---|
| AC-1.1 | `test_no_commit_commands_name_no_framework_section`, `test_no_commit_coverage_adds_no_coverage_option`, E2E |
| AC-1.2 | `test_target_ruff_halves_never_write`, `test_detect_secrets_scans_a_copy_of_the_target_baseline`, E2E |
| AC-2.1 | `test_no_commit_inventory_names_both_halves`, `test_target_halves_take_the_target_configuration`, E2E |
| AC-2.2 | `test_an_unconfigured_tool_passes_with_a_note`, E2E |
| AC-2.3 | `test_target_halves_exclude_every_hidden_path_under_their_paths`, `test_hidden_paths_are_the_anchored_existing_entries`, E2E |
| AC-3.1 | `test_framework_halves_judge_the_framework_files_by_the_profile`, `test_a_long_framework_file_list_runs_in_batches`, E2E |
| AC-3.2 | `test_the_framework_ruff_settings_are_the_hooks_profile`, `test_the_framework_bandit_skips_are_the_framework_skips` |
| AC-4.1 | `test_no_commit_command_ignores_every_hidden_path`, `test_no_commit_command_keeps_reporting_workers_and_junit`, E2E |
| AC-4.2 | `test_no_commit_coverage_adds_no_coverage_option`, `test_no_commit_coverage_note_goes_to_standard_error`, E2E |
| AC-4.3 | `test_no_commit_e2e_keeps_the_target_pytest_options` |
| AC-5.1 | `test_every_no_commit_report_lies_under_reports`, `test_detect_secrets_scans_a_copy_of_the_target_baseline`, E2E |
| AC-6.1 | `test_the_mode_is_read_once_before_any_check`, `test_the_mode_is_read_once_before_the_command` |
| AC-6.2 | `test_an_unreadable_state_refuses_before_any_check`, `test_an_unreadable_state_refuses_before_pytest` |
| AC-6.3 | `test_committed_states_list_todays_commands`, `test_install_mode_absent_or_no_clone_is_the_committed_install` |
| AC-7.1 | `test_a_missing_tool_names_its_pip_command`, `test_missing_pytest_names_its_pip_command` |
| AC-7.2 | `test_rule_8_has_a_row_for_each_diverging_step`, `test_every_row_of_rule_8_takes_one_branch` |
| UB-1 | `test_committed_states_list_todays_commands`, `test_committed_command_is_todays`, `test_a_checkout_without_a_root_record_lists_todays_relative_text` |
| UB-2 | `test_a_failing_no_commit_check_stops_no_other`, `test_fail_fast_is_refused_in_both_modes`, `test_no_commit_command_keeps_reporting_workers_and_junit`, E2E |
| UB-3 | `test_a_root_record_keeps_the_framework_files_under_the_root_in_no_commit`, `test_configured_run_starts_every_check_on_the_framework_files_under_the_root` |

Every criterion has an example test; the one property is D2's rule, which quantifies over exclude-file contents.

## Files

- `src/payload/scripts/install_mode.py` — `hidden_paths` (D2) and its docstring entry.
- `src/payload/scripts/run_checks.py` — D1, D3, D4, D5, D7, D8 and its docstring.
- `src/payload/scripts/run_tests.py` — D1, D6, D8 and its docstring.
- `prompts/setup-claude.txt` — Rule 8's rows (D8).
- The tests of the test plan; `test/test_install_mode_texts.py` changes, the others are new modules or new tests.
- `docs/forLLMConsumption.md` — the `install_mode.py` bullet names the no-commit checks and the end-to-end module.

No toolchain file changes (`scripts/`, `.claude/`, `.github/workflows/`), and no CI job is added: the end-to-end
module runs in the existing `verify` job.

## Residuals

As listed in `requirements.md` § Residuals.
