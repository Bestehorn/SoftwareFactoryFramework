# Design — issue #180: run the checks without editing the target's pyproject.toml

Requirements: `requirements.md`. Decisions: `decisions/decision-log.md`, DL-001 to DL-014. Tier M.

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
  framework half, run on the framework files with the framework's profile passed by flag; mypy has a target half only,
  and so does the secret scan, which leaves out only the framework files (D4, D5);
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
   error: `<script>: the install mode was not read (<reason>); running as the committed install`. `run_checks.py`
   writes it through its `logger`; `run_tests.py` through `logger.warning` of a module logger it gains and leaves
   unconfigured, which the `logging` module's last-resort handler writes bare to standard error
   (docs.python.org/3/library/logging.html, `lastResort`).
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
- it drops the leading `/` and one trailing `/`, and keeps the rest where it is not empty, has no drive or root of its
  own, and names an existing file or directory whose resolved path lies strictly below the resolved `clone.root`; a
  path that cannot be resolved raises `InstallModeError` (DL-017);
- it returns them in the file's order, each once, as `/`-separated paths relative to the root.

These are the paths of the hidden install: Rule 8 writes an anchored entry for each file setup creates (`/scripts/
run_tests.py`, `/test/test_reap_agent_temp.py`) and one for each directory it creates whole (`/.claude`, `/venv`),
before the path exists (#177 AC-2.2). Unanchored lines (`__pycache__/`, `.ruff_cache/`) and wildcard lines name no
install path. An anchored entry the operator adds for a file of their own is a hidden path too: a tracked Python file
at or below it is a framework file and is judged as one; the secret scan leaves a hidden tracked file out only where it
is a framework file (AC-2.3) and scans a tracked hidden file of any other kind, as the committed install does.

For a check whose path list is `P` (`LINT_PATHS`, `BANDIT_PATHS`, and (`src`,) for mypy):

- **H(P)**, the hidden paths under `P`: the hidden paths whose first `/`-separated part is a name of `P` that exists;
- **F(P)**, the framework files under `P`: each path of `H(P)` that is a file ending in `.py`, and each `.py` file below
  a path of `H(P)` that is a directory, in sorted order; each once, in that order.

## D3 — What the target configures (AC-2.1, AC-2.2; DL-001)

`TargetConfiguration` is read once from the project root, in the no-commit mode only.

| Tool | The target configures it where the root holds | What the target half passes |
|---|---|---|
| ruff | `.ruff.toml`, `ruff.toml`, or a `pyproject.toml` that declares `tool.ruff` | nothing: ruff uses the closest configuration file and skips a `pyproject.toml` without `[tool.ruff]` (docs.astral.sh/ruff/configuration/, "Config file discovery") |
| mypy | `mypy.ini`, `.mypy.ini`, a `pyproject.toml` that declares `tool.mypy`, or a `setup.cfg` with a `[mypy]` section | nothing: mypy reads these from the working directory up to the repository root (mypy.readthedocs.io/en/stable/config_file.html) |
| bandit | a `pyproject.toml` that declares `tool.bandit`; a `.bandit` file | `-c pyproject.toml`; `--ini .bandit`, with that file's `exclude` first in the `-x` list (D5). Bandit reads a TOML file only through `-c`, and a `.bandit` file only with `-r` or `--ini` (bandit.readthedocs.io/en/latest/config.html) |
| detect-secrets | `.secrets.baseline` | a copy of it (D5) |

A file declares the table `tool.<name>` when one of its lines, with surrounding whitespace and a trailing `#` comment
removed, is `[tool.<name>]` or starts with `[tool.<name>.` or `[[tool.<name>.`; a `setup.cfg` has a `[mypy]` section
when a line so trimmed is `[mypy]`. Files are read as UTF-8 with undecodable bytes replaced. The rule reads table
headers only, because the shipped scripts are Python 3.9 standard library, which has no TOML parser (`tomllib` is
Python 3.11 and later). A `.bandit` file's `exclude` is the value of its `[bandit]` section read with `configparser`,
as bandit reads it (`bandit/core/utils.py` `parse_ini_file`), where that read yields a non-empty value: bandit takes an
empty `exclude` as unset (`bandit/cli/main.py` `_log_option_source`), and an empty `-x` entry excludes every file
(`bandit/core/manager.py` `_is_file_included`). A file of the table that exists and cannot be read refuses the run
(Error handling).

Configuration outside the project, a user-level ruff file (`${config_dir}/ruff/`) or mypy file
(`~/.config/mypy/config`), is not the target's and is not looked for: where the root holds none of a tool's files,
that tool's target half passes with a note instead of running on defaults or on the machine's own profile (DL-001).

## D4 — The framework's profile, passed by flag (AC-3.1, AC-3.2; DL-002)

- **ruff.** `FRAMEWORK_RUFF_SETTINGS` is a tuple of `KEY = VALUE` strings, one per setting of `src/hooks/ruff.toml`,
  linter keys with their `lint.` prefix, the `lint.ignore` pair before the `lint.select` pair: with the pairs in the
  file's order ruff reports the rules the profile ignores (DL-012). Each is passed as `--config <pair>` after
  `--isolated`. `--isolated` ignores every configuration file, and an inline override is accepted beside it, where a
  file path is refused (ruff `crates/ruff/src/args.rs`, `ConfigArguments::from_cli_arguments`;
  docs.astral.sh/ruff/configuration/, `--config`). This is the profile the framework's own CI judges `src/payload/` by,
  through the root `ruff.toml` that extends it; `layout.json` keeps the file itself out of the install (the `exclude`
  of the `src/hooks/` row).
- **bandit.** `FRAMEWORK_BANDIT_SKIPS` is passed as one `-s` list, with no `-c`, no `--ini` and no `-r`, so bandit reads
  no configuration file (bandit configuration page above). It equals the `skips` of the framework repository's
  `[tool.bandit]`, which its CI passes with `-c pyproject.toml`.
- **pytest.** The hook suite's `.claude/hooks/tests/pytest.ini` is already in the hidden install; it makes that
  directory the rootdir, and a `pytest.ini` takes precedence over the other configuration files
  (docs.pytest.org/en/stable/reference/customize.html). `hook_suite_argv` is unchanged.
- **mypy.** No framework half. Its path is `src`, where Part 5.2 of `prompts/setup-claude.txt` writes
  `src/aws_config.py` for an AWS target, so the target half passes `--exclude=^<h>/?$`, `<h>` regex-escaped, for each
  path of H((`src`,)). mypy matches the pattern against each path it discovers, relative to the working directory,
  `/`-separated, a directory with a trailing `/` (`mypy/modulefinder.py` `matches_exclude`), and appends a command-line
  `--exclude` to the `exclude` its configuration file set (`mypy/main.py` `process_options`: `action="append"`, parsed
  into the options `parse_config_file` filled), so the target's own `exclude` stays whole. Where the target's
  `follow_imports` is mypy's default `normal` (mypy configuration page above, `follow_imports`), mypy still follows a
  target module's import into a hidden module and reports its errors there, because `--exclude` "does not affect
  mypy's discovery of files via import following" (mypy.readthedocs.io/en/stable/command_line.html, `--exclude`).

`test/test_check_profile_agreement.py` holds both constants equal to their sources (AC-3.2).

## D5 — run_checks.py: the no-commit inventory (AC-1.1 to AC-5.1)

`inventory(*, framework: Path, install: NoCommitInstall | None = None)` returns the rows below for an install. `PY` is
this interpreter, `R` is `framework / REPORTS_DIR`, and `H`, `F` are D2's.

| Group | Check | Command in the no-commit mode | A note instead, when |
|---|---|---|---|
| lint | `ruff-check` | `PY -m ruff check --no-fix --no-fix-only --extend-exclude=<h> … <existing LINT_PATHS>` | ruff not configured, or no name of `LINT_PATHS` exists |
| lint | `ruff-format` | `PY -m ruff format --check --extend-exclude=<h> … <existing LINT_PATHS>` | as `ruff-check` |
| lint | `ruff-check-framework` | `PY -m ruff check --no-fix --isolated --config <pair> … <F(LINT_PATHS)>` | `F(LINT_PATHS)` is empty |
| lint | `ruff-format-framework` | `PY -m ruff format --check --isolated --config <pair> … <F(LINT_PATHS)>` | as `ruff-check-framework` |
| lint | `framework-verify` | unchanged | unchanged |
| types | `mypy` | `PY -m mypy src [--exclude=^<h>/?$ …]` | mypy not configured, or `src` is no directory |
| security | `bandit` | `PY -m bandit [-c pyproject.toml] [--ini .bandit] -r <existing BANDIT_PATHS> [-x <the .bandit exclude where not empty, then H(BANDIT_PATHS), comma-joined>] -f txt -o R/bandit.txt` | bandit not configured, or no name of `BANDIT_PATHS` exists |
| security | `bandit-framework` | `PY -m bandit -s <skips> -f txt -o R/bandit-framework.txt <F(BANDIT_PATHS)>` | `F(BANDIT_PATHS)` is empty |
| security | `detect-secrets` | `PY -m detect_secrets.pre_commit_hook --baseline R/secrets.baseline <the target's source: tracked files not named .secrets.baseline that are no framework file>` | no `.secrets.baseline` |
| tests | `pytest` | unchanged; `run_tests.py` decides (D6) | — |
| tests | `hook-suite` | unchanged | unchanged |
| e2e | `e2e` | `PY <framework>/scripts/run_tests.py test/e2e`, without `-o addopts=` | unchanged (`test/e2e` absent) |

- The target halves pass each path of `H` as the value of its own `--extend-exclude=` token, which "adds additional
  files and directories on top of those already excluded" (ruff `--extend-exclude` help, configuration page above), as
  one mypy `--exclude=` pattern (D4), or in bandit's one `-x` list, which adds to a `-c` file's `exclude_dirs`
  (`bandit/core/manager.py` `discover_files`) but replaces a `.bandit` file's `exclude` (`bandit/cli/main.py`
  `_log_option_source`), so with `--ini .bandit` the list begins with that file's `exclude` (D3). The target's own
  exclusions stay whole, and no target half carries an option of the framework's profile: no `--isolated`, `--config`,
  `--ignore-missing-imports`, `-s`, or `-x src/_version.py` (AC-2.1, AC-2.3).
- `--no-fix --no-fix-only` overrides a target configuration that sets `fix` or `fix-only` (ruff `check --help`:
  `--fix-only` "Implies `--fix`. Use `--no-fix-only` to disable"), and `format --check` writes no file (`format
  --check` help, same page) (AC-1.2).
- The framework halves end in their file list. `FILE_LIST_FIXED_ARGS` gains them with the count of their leading
  arguments, so `batches` splits a long list as it splits detect-secrets'. `RELAYED_REPORTS` gains `bandit-framework`.
- **The baseline copy (DL-010).** In the no-commit mode `run_check` copies `.secrets.baseline` to
  `R/secrets.baseline`, replacing a stale copy, before the detect-secrets command, as it deletes a stale bandit report
  today; `--list` copies nothing. The file list leaves out every tracked file named `.secrets.baseline`: the hook skips
  a scanned file only when its name equals the `--baseline` value (`detect_secrets/filters/common.py`
  `is_baseline_file`, set by `detect_secrets/settings.py` `configure_settings_from_baseline`), which the copy's path
  never does, so the list leaves out the files that filter skips in the committed install. The hook saves an updated
  baseline to the file it is given (github.com/Yelp/detect-secrets `detect_secrets/pre_commit_hook.py` `main`,
  `baseline.save_to_file`), so the tracked file is never written (AC-1.2). It then exits 3, which it returns only
  after finding no new secret. In the no-commit mode `run_check` takes each detect-secrets command's exit 3 as 0 before
  it keeps the first non-zero exit code, so another batch's exit 1 still fails the check; the committed install keeps
  exit 3 a failure (UB-2). The hook's own lines, which name the copy's path, print as it writes them. The command keeps
  today's count of leading arguments; its `FILE_LIST_FIXED_ARGS` entry stands.
- **Notes.** A note is a `PY -c print(<message>)` command, as `e2e_argv` prints one; every message is ASCII, as the
  framework-verify messages are, and names the check: `NOT_CONFIGURED_TEMPLATE` ("the target configures no <tool>
  (looked for <files>) - its source is left to its own checks"), `NO_TARGET_PATHS_TEMPLATE` ("none of <paths> exists -
  nothing of the target's to judge"), `NO_FRAMEWORK_FILES_TEMPLATE` ("no framework file under <paths> - nothing of the
  framework's to judge") (AC-2.2).
- `--list` lists the no-commit inventory. `run_groups`, `write_reports` and `summarize_from` are unchanged, so every
  check of every requested group runs after a failing one (UB-2).

## D6 — run_tests.py (AC-4.1, AC-4.2; DL-011)

`build_command(*, workers, coverage, junit, extra, hidden: tuple[str, ...] | None = None)`. `None` builds today's
command (UB-1). A tuple, the no-commit mode's hidden paths, builds:

- `REPORT_ARGS`, the worker resolution with its `-n`, and `--junitxml` as today (UB-2);
- no coverage option for `--coverage`: neither `--cov=`, `--cov-report` nor `--cov-fail-under`. Coverage options the
  target's own pytest configuration carries apply as they do without this script, so a gate is the target's alone
  (pytest-cov options: pytest-cov.readthedocs.io/en/latest/config.html). `main` writes one warning through D1's
  logger, `run_tests: the no-commit mode adds no coverage option; the target's own pytest configuration decides
  coverage`, so the standard output of `--print-command` stays the argv;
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

- `run_checks.py`: `PIP_PACKAGES` maps each module of `CONSOLE_SCRIPTS` to its package: `detect_secrets.pre_commit_hook`
  to `detect-secrets`, `bandit` to `bandit[toml]`, without which bandit cannot read `-c pyproject.toml` below Python
  3.11 (`bandit/core/config.py`, "toml parser not available"), every other to its own name. In the no-commit mode a
  SKIP reason ends with `install it with: <PY> -m pip install "<package>"`, the package in double quotes as Part 2.1
  writes `".[dev,cdk]"`, and `emit_summary`'s sentence on skipped checks says to install the tool into this
  interpreter's environment, the no-commit mode recording no dependency in the target.
- `run_tests.py`: `require_pytest(*, no_commit: bool = False)`; in the no-commit mode its message names
  `<sys.executable> -m pip install pytest` and not `.[dev]`.
- `prompts/setup-claude.txt`, Rule 8's table:
  - the Part 4 row becomes "untracked only: `pyproject.toml` is not written; the check tools go into `venv/` by name,
    `python -m pip install ruff mypy "bandit[toml]" detect-secrets pytest pytest-xdist`, with `pytest-cov` where the
    target's pytest `addopts` carries `--cov`, and `scripts/run_checks.py` and `scripts/run_tests.py` take the target's
    own configuration (#180)";
  - a new row for Part 11 checklist items 4, 5: "untracked only: run as written on the target's own configuration
    (#180); item 4 seeds its two failures in two framework files under `scripts/`, a lint error and a bandit finding,
    and reverts both; item 5's `addopts` bullet is left out";
  - the skipped Part 11 row keeps items 3, 5a, 5b and 14, with #179 and #172.

  The packages are the tools the no-commit inventory runs, with `pytest-xdist` for `run_tests.py`'s bounded `-n`, as
  Part 4 names it, and `pytest-cov` for the coverage options a target's own `addopts` carries (DL-011).

## Error handling

| Condition | `run_checks.py` | `run_tests.py` |
|---|---|---|
| `scripts/install_mode.py` absent beside the script | the committed install, no message | the same |
| its import raises anything else | the reason on standard error, exit `EXIT_MODE_REFUSED` (2); nothing listed, summarized or run | the reason on standard error, exit 1 through `sys.exit`, as `require_pytest` exits; pytest not started |
| `NotAGitRepositoryError` | the committed install, one line on standard error (D1) | the same |
| `ModeRecordError`, or another `InstallModeError` (an unreadable exclude file) | each of its `details` on standard error, exit 2, nothing run | its `details` on standard error, exit 1 |
| a configuration file of D3 exists and cannot be read | `run_checks: <file>: cannot be read: <reason>`, exit 2, nothing run | not read |
| a detect-secrets command exited 3, having found no new secret | in the no-commit mode that command counts as exit 0, before `run_check` keeps the first non-zero code, so any other command's non-zero exit still fails the check; the hook's lines name the copy (D5) | — |
| the baseline copy fails | the detect-secrets check fails with one `--- ERROR` line and exit 127, as a command that cannot start; every other check runs (UB-2) | — |
| a refused root record (#182) | as today, before the mode is read | — |

Each script's `install_state` raises its `InstallStateError`, taking a message and `details=None` as
`framework_settings.SettingsError` does, for every refusal row; `run_checks.main` logs each of its `details` through
`logger` and returns `EXIT_MODE_REFUSED`, as it handles `FrameworkRootError`, and `run_tests.main` passes its message
and `details`, joined one per line, to `sys.exit`, as `require_pytest` exits with a string. The module docstrings gain
a section on the no-commit mode, and `run_checks.py`'s EXIT CODES names the refused mode state under exit 2.

## Security considerations

- Every command stays an argv list started without a shell (`invoke`, `subprocess.call(args=list(argv))`).
- Outside the secret scan's list, which holds a tracked hidden file that is no framework file as the committed install's
  list does, a hidden path reaches a command only as the value of an `--opt=value` token (`--extend-exclude=`,
  `--exclude=`, `--ignore=`), inside bandit's `-x` value, or as a framework file whose path starts with a name of the
  check's path list, so none is read as an option.
- The exclude file and the configuration files are the clone's own; nothing is fetched and no credential is read. The
  baseline copy holds what the tracked baseline holds, under the hidden `reports/`.

## Test plan

Unit tests run in-process with `subprocess.call` replaced by a recorder, as `test_run_checks.py` does today; a stand-in
for `install_mode.Clone.at` returns a scratch clone whose git common directory is a plain `.git` directory, so
`read_mode` and `hidden_paths` read real files and no git runs, and raises `NotAGitRepositoryError` for a project with
no `.git`. `isolate` installs that stand-in, so the existing tests read `make_checkout`'s `.git` as the committed
install with their assertions unchanged; the new tests reuse `isolate`, `CallRecorder`, `listing`, `mismatches` and
`names_path`.

### `src/payload/test/test_run_checks.py`

- `test_no_commit_inventory_names_both_halves` — every row of D5 in its group.
- `test_no_commit_commands_name_no_framework_section` — on a `pyproject.toml` that declares no table: no command
  carries `-c pyproject.toml`, `--ignore-missing-imports` or `-x src/_version.py`, and the target halves are notes.
- `test_target_halves_take_the_target_configuration` — parametrized over D3's files, a header with a trailing comment
  among them: each configured tool's command, with no option of the framework's profile; `[tool.ruffx]` and
  `# [tool.ruff]` configure nothing; with `H(BANDIT_PATHS)` not empty, a `.bandit` file's `exclude` opens bandit's `-x`
  list, and an empty `exclude =` gives a `-x` list of the hidden paths alone.
- `test_an_unconfigured_tool_passes_with_a_note` — through `run_check`: PASS, the output names the files looked for.
- `test_target_halves_exclude_every_hidden_path_under_their_paths` — each path of `H(P)` in its own `--extend-exclude=`
  token, in its own mypy `--exclude=` pattern, for `src/aws_config.py` literally `--exclude=^src/aws_config\.py/?$`,
  and in bandit's `-x` list; no hidden path outside `P`; the detect-secrets list equals the stubbed tracked files
  without `.secrets.baseline` and the framework files, over stubbed tracked files holding a hidden `.py` under a name
  of `LINT_PATHS`, a hidden `.py` outside every name of `LINT_PATHS`, a `.py` below a hidden directory, a hidden
  `.env` and a `.py` below the target `src/fwx`; with a hidden `src/fw` beside a target `src/fwx`, no mypy pattern
  matches `src/fwx/` under `re.search`, as mypy applies it.
- `test_framework_halves_judge_the_framework_files_by_the_profile` — `--isolated`, each pair after `--config`, then
  `F(P)` with a file below a hidden directory; bandit with `-s` and no `-c`, `--ini` or `-r`.
- `test_a_long_framework_file_list_runs_in_batches` — every batch keeps the framework half's leading arguments.
- `test_target_ruff_halves_never_write` — `--no-fix` and `--no-fix-only` on the check, `--check` on the format.
- `test_detect_secrets_scans_a_copy_of_the_target_baseline` — on a target whose tracked `.secrets.baseline` records an
  audited entry, `isolate`'s `files` holding `.secrets.baseline` and `config/.secrets.baseline`: the copy is made before
  the command and named by it; the file list holds neither; a recorder that writes the copy leaves `.secrets.baseline`
  byte-identical; a recorder answering exit 3 gives a PASS and exit 1 a FAIL; over `long_file_list()`, a recorder
  answering 3 for the first batch and 1 for the second gives a FAIL with exit 1, every batch run; in the committed
  install (`isolate` alone) a recorder answering 3 gives a FAIL with exit 3; `--list` makes no copy.
- `test_every_no_commit_report_lies_under_reports` — every `-o`, `--baseline` and `--junit` path and the per-group JSON.
- `test_no_commit_e2e_keeps_the_target_pytest_options` — the `e2e` row is exactly `PY <framework>/scripts/run_tests.py
  test/e2e`.
- `test_the_mode_is_read_once_before_any_check` — a counting stand-in for `install_mode.read_mode`, under `--list`,
  `--summary-from` and a run: called once, with nothing printed or recorded before the call.
- `test_an_unreadable_state_refuses_before_any_check` — parametrized: a malformed record, a directory at the exclude
  file's path, a directory named `pyproject.toml`, an `install_mode` whose import raises; exit 2, the reason on standard
  error, no command recorded.
- `test_committed_states_list_todays_commands` — parametrized: record `committed`, a marker and no record, neither,
  `install_mode` absent, a `NotAGitRepositoryError` with its line on standard error; `--list` prints the listing of
  `CHECKS`.
- `test_a_missing_tool_names_its_pip_command` — parametrized over the modules of `CONSOLE_SCRIPTS`, each with its
  package written out (`ruff`, `mypy`, `bandit[toml]`, `detect-secrets`, `pytest`): the no-commit SKIP reason ends with
  `-m pip install "<package>"`, so bandit's holds `"bandit[toml]"` quoted, the summary says to install into this
  interpreter's environment, and neither holds `.[dev]` or `dependency manifest`; the committed text as today.
- `test_a_root_record_keeps_the_framework_files_under_the_root_in_no_commit` — `run_tests.py` and every report named
  under the recorded root, every checked path relative to the working directory.
- `test_a_failing_no_commit_check_stops_no_other` — a recorder failing the first command: every check of every
  requested group recorded, exit 1.

### `src/payload/test/test_run_tests.py` (new: no module tests `run_tests.py` today)

It loads `scripts/run_tests.py` beside its own directory by path, as `test_run_checks.py` loads its script. Every
literal argv is built with `os.cpu_count` and `has_xdist` pinned through `monkeypatch`.

- `test_no_commit_coverage_adds_no_coverage_option` — parametrized over the worker forms and `--junit`: the no-commit
  argv with `--coverage` equals exactly the one without it.
- `test_no_commit_command_ignores_every_hidden_path` — one `--ignore=` per hidden path, before the caller's arguments.
- `test_no_commit_command_keeps_reporting_workers_and_junit` — parametrized over the worker forms and `--junit`: the
  argv equals exactly `sys.executable -m pytest`, the reporting options, the worker form's `-n`, `--junitxml=<path>`,
  one `--ignore=<h>` per hidden path, then the caller's arguments, written out literally.
- `test_no_commit_coverage_note_goes_to_standard_error` — `--print-command --coverage` prints the argv alone on
  standard output; the warning is read from `streams.err + caplog.text`, as `test_run_checks.py`
  `test_a_root_record_naming_a_missing_directory_refuses_before_any_check` reads its refusal, and its record's level is
  `WARNING`.
- `test_committed_command_is_todays` — parametrized over the worker forms, `--coverage` and `--junit`: today's argv
  written out literally, as `expected_commands` writes `run_checks.py`'s.
- `test_committed_states_print_todays_command` — parametrized like `test_committed_states_list_todays_commands`:
  `--print-command --coverage --junit reports/junit.xml` prints today's argv, written out literally; the
  `NotAGitRepositoryError` line is read, and its level asserted, as
  `test_no_commit_coverage_note_goes_to_standard_error` reads the warning.
- `test_fail_fast_is_refused_in_both_modes`.
- `test_missing_pytest_names_its_pip_command` — the no-commit message names `<sys.executable> -m pip install pytest`
  and holds neither `.[dev]` nor `dependency manifest`; the committed message still names `.[dev]`.
- `test_the_mode_is_read_once_before_the_command`.
- `test_an_unreadable_state_refuses_before_pytest` — the reason read from `SystemExit.code`.

### `src/payload/test/test_install_mode.py`

- `test_hidden_paths_are_the_anchored_existing_entries` — a property, as the module's `exclude` property is: drawn
  exclude files mixing anchored and unanchored lines, wildcards, backslashes, comments, negations, CRLF endings, a last
  line without a line feed, duplicates and trailing slashes, over existing and absent files and directories; the result
  equals an oracle applying D2's rule, in the file's order, each path once.
- `test_hidden_paths_without_an_exclude_file_is_empty`.
- `test_hidden_paths_from_a_linked_worktree_reads_the_common_exclude_file`.

### `test/test_check_profile_agreement.py` (new)

- `test_the_framework_ruff_settings_are_the_hooks_profile` — the pairs of `FRAMEWORK_RUFF_SETTINGS` equal, in any
  order, the `KEY = VALUE` lines of `src/hooks/ruff.toml`, read as plain text and split into tables at each header line
  as `test/test_mypy_baseline.py` `split_tables` does, each key prefixed with its table (`lint.`, `lint.mccabe.`,
  `lint.isort.`), comments and blank lines dropped; and the `lint.ignore` pair precedes the `lint.select` pair.
- `test_the_framework_bandit_skips_are_the_framework_skips` — equal to the `skips` line of the root `pyproject.toml`'s
  `[tool.bandit]`, read the same way.

### `test/test_install_mode_texts.py`

`DIVERGING_STEPS`: the Part 4 step takes `UNTRACKED_ONLY` and names `python -m pip install`, `"bandit[toml]"` with its
quotes, and `#180`; a new step for Part 11 items 4, 5 takes `UNTRACKED_ONLY` and names `#180`, `bandit finding` and
`addopts`; the skipped Part 11 step names #179 and #172 only; `SKIP_ISSUES` loses 180; the module docstring follows.

### End-to-end — `src/payload/test/test_run_checks_no_commit_e2e.py`

Collected by the default suite (`testpaths` holds `src/payload/test`), so the `tests` leg of the `verify` job of
`.github/workflows/ci.yml` runs it (DL-009). Every git call passes the identity options of `test_merge_steward.py` and
an empty `core.excludesFile`, as `test/e2e_installer/e2e_installer.py` `FixtureGit` does. Every child runs with
`child_environment()` of `src/payload/test/test_framework_update_check_e2e.py`, loaded by path as
`test/e2e_installer/e2e_installer.py` loads it, with `HOME` and `USERPROFILE` added naming a directory under `tmp_path`,
outside the target repository. The mapping is passed as that child's `env=`, with `stdin=subprocess.DEVNULL` and a
`timeout=`: `framework_settings.GIT_TIMEOUT_SECONDS` for a git call, and for a script child the module's own
`CHILD_TIMEOUT_SECONDS`, set for a run of four check groups and a suite; `os.environ` is never changed. The child suite
then takes its host-wide slot in that home's lock directory (`suite_semaphore` `default_lock_dir`, from `Path.home()`),
never waiting on the slot the enclosing suite holds, and no user-level ruff, mypy or git configuration reaches it.

1. **Target.** A git repository with, committed: a `pyproject.toml` whose `[tool.ruff]` sets a line length below the
   framework's and turns fixes on, whose `[tool.ruff.lint]` selects `E501` and `F401` only, and whose
   `[tool.pytest.ini_options]` sets `testpaths = ["test"]`; `src/app/mod.py`, holding a comment line longer than the
   target's line length and shorter than the framework's, an unused import, and two imports out of isort order;
   `test/test_app.py`, a passing test; `config/app.ini`, holding one `password = <value>` line, a secret only
   `KeywordDetector` finds, which keeps `BasePlugin.verify` and so sends no request (the hook verifies every secret it
   finds unless `--no-verify` is given, `detect_secrets/core/usage/filters.py` `parse_args`); a
   `.secrets.baseline` in today's shape recording that secret as audited and naming a detect-secrets `version` from
   1.1.0 on and below the installed one, so no module of `detect_secrets/core/upgrades/` rewrites it
   (`core/baseline.py` `_is_relevant_upgrade_module`) and the hook rewrites the copy and exits 3. The test computes the
   entry's `hashed_secret` at run time with `hashlib.sha1`, as `PotentialSecret.hash_secret` does; a source line that
   still holds a scanned literal carries `# pragma: allowlist secret` outside the string, as `test_run_checks.py`
   `DETECT_SECRETS` does.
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
   - `types/mypy` and `security/bandit` pass with their notes (AC-2.2); `security/detect-secrets` passes on the hook's
     exit 3, its output holding `The baseline file was updated` and naming `reports/secrets.baseline` (AC-1.2,
     AC-2.1); `tests/pytest` passes, and `reports/junit.xml` names `test_app` and not `test_hidden_framework` (AC-4.1).
   - `pyproject.toml`, `.secrets.baseline` and `src/app/mod.py` are byte-identical to their committed bytes (AC-1.1,
     AC-1.2).
   - `reports/` holds the per-group JSON of the four groups, `junit.xml`, `bandit-framework.txt` and
     `secrets.baseline`, and `git status --porcelain --untracked-files=all` prints nothing (AC-5.1).
   - `--print-command` prints no `--cov` option and an `--ignore=` for every hidden path (AC-4.1, AC-4.2).
   - Every path assertion reads only the tools' own lines, not a `--- RUN` line or the `=== FAILED CHECKS` block, which
     print the command, after each `\` is replaced by `/` and a leading `./` is removed.

### Traceability

| Id | Tests |
|---|---|
| AC-1.1 | `test_no_commit_commands_name_no_framework_section`, `test_no_commit_coverage_adds_no_coverage_option`, E2E |
| AC-1.2 | `test_target_ruff_halves_never_write`, `test_detect_secrets_scans_a_copy_of_the_target_baseline`, E2E |
| AC-2.1 | `test_no_commit_inventory_names_both_halves`, `test_target_halves_take_the_target_configuration`, `test_detect_secrets_scans_a_copy_of_the_target_baseline`, E2E |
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
| AC-6.3 | `test_committed_states_list_todays_commands`, `test_committed_states_print_todays_command` |
| AC-7.1 | `test_a_missing_tool_names_its_pip_command`, `test_missing_pytest_names_its_pip_command` |
| AC-7.2 | `test_rule_8_has_a_row_for_each_diverging_step`, `test_every_row_of_rule_8_takes_one_branch` |
| UB-1 | `test_committed_states_list_todays_commands`, `test_committed_command_is_todays`, `test_committed_states_print_todays_command`, `test_a_checkout_without_a_root_record_lists_todays_relative_text` |
| UB-2 | `test_a_failing_no_commit_check_stops_no_other`, `test_fail_fast_is_refused_in_both_modes`, `test_no_commit_command_keeps_reporting_workers_and_junit`, `test_detect_secrets_scans_a_copy_of_the_target_baseline`, E2E |
| UB-3 | `test_a_root_record_keeps_the_framework_files_under_the_root_in_no_commit`, `test_configured_run_starts_every_check_on_the_framework_files_under_the_root` |

Every criterion has an example test; the one property is D2's rule, which quantifies over exclude-file contents.

## Files

- `src/payload/scripts/install_mode.py` — `hidden_paths` (D2) and its docstring entry.
- `src/payload/scripts/run_checks.py` — D1, D3, D4, D5, D7, D8 and its docstring.
- `src/payload/scripts/run_tests.py` — D1, D6, D8 and its docstring.
- `prompts/setup-claude.txt` — Rule 8's rows (D8).
- The tests of the test plan: `test/test_install_mode_texts.py` changes; `src/payload/test/test_run_checks.py` gains
  its tests and an `isolate` that installs the `Clone.at` stand-in; `src/payload/test/test_install_mode.py` gains its
  tests; the others are new modules.
- `docs/forLLMConsumption.md` — the `install_mode.py` bullet names the no-commit checks and the end-to-end module.

No toolchain file changes (`scripts/`, `.claude/`, `.github/workflows/`), and no CI job is added: the end-to-end
module runs in the existing `verify` job.

## Residuals

As listed in `requirements.md` § Residuals.
