#!/usr/bin/env python
"""Run every project check and report EVERY failure. Used by CI and, locally, by /run-ci.

WHY THIS EXISTS
    A CI job's step list is inherently fail-fast. In GitLab a `script:` block stops at the
    first non-zero command; in GitHub Actions a `steps:` list stops at the first failing
    step; and a stage/`needs:` chain skips everything downstream of a failed job. The
    practical result is that one pipeline run reports ONE problem. A worker fixes it,
    pushes, and burns another run to discover the next — the trial-and-error loop this
    project forbids.

    There is exactly one reliable fix: hand a whole group of checks to a SINGLE process
    that runs all of them regardless of individual outcomes and aggregates the results.
    That process is this script. Each CI job therefore has one command:

        python scripts/run_checks.py --group lint       (and types / security / tests)

    A final CI job merges the per-group JSON with --summary-from and is the job that fails
    the pipeline, so the pipeline's verdict still comes from every check having run.

    Running the same script locally is what makes the local mirror of the pipeline
    structurally unable to drift from it — which matters most during a CI-capacity outage,
    when the local run IS the pipeline (see the remote-ci-must-pass capacity ladder).

WHAT IS A "CHECK" HERE
    A named command plus the group it belongs to. Groups exist so CI can fan them out
    across parallel jobs; within a group every command runs even after one fails.
    A check whose command ends in a file list (detect-secrets over every tracked file) runs
    as several commands, each within MAX_COMMAND_LINE_CHARS, because Windows' CreateProcess
    refuses a command line of 32,767 characters or more (`[WinError 206] The filename or
    extension is too long`); it is still one check with one verdict.

USAGE
    python scripts/run_checks.py                          # every group, aggregated
    python scripts/run_checks.py --group lint             # one group (one CI job)
    python scripts/run_checks.py --group lint --group types
    python scripts/run_checks.py --group e2e              # the post-merge end-to-end job only
    python scripts/run_checks.py --list                   # show groups and commands
    python scripts/run_checks.py --reports-dir reports    # where the JSON lands
    python scripts/run_checks.py --summary-from reports/   # merge + final verdict (CI)

THE e2e GROUP IS NOT PART OF THE DEFAULT RUN
    A plain `python scripts/run_checks.py` is the PRE-merge pipeline. The end-to-end check is
    the POST-merge job (a deploying project runs it after the deploy; a local-only project
    runs `--group e2e`), so `e2e` is shown by --list and run by `--group e2e` but is never in
    "every group". Without a `test/e2e/` directory the group PASSES with a note saying so: a
    project that declares no end-to-end checks is a fact, not a failure.

THE FRAMEWORK ROOT (issue #182)
    `main` resolves the framework root once, through `framework_settings.framework_roots`, before
    any check is listed or started. From a checkout whose git common directory holds a root record
    naming a usable root, the framework's own files are named by their absolute `/` paths under that
    root: `scripts/run_tests.py`, the hook tests, the installer lock and engine, and `reports/` (the
    junit and bandit reports, and the per-group JSON unless --reports-dir is given). The paths it
    checks, the tracked files, `pyproject.toml`, `.secrets.baseline` and every command's working
    directory stay the checkout's. Without a record every path is today's, relative to the working
    directory. A record naming no usable root ends the run before any check starts, with a message
    on standard error naming the record.

THE NO-COMMIT MODE (issue #180)
    `main` reads the install mode once, through scripts/install_mode.py beside this script, after the framework root
    and before any check is listed, summarized or started. In the no-commit mode it also reads the hidden install's
    paths (`install_mode.hidden_paths`) and which tools the target configures at its root (TargetConfiguration), and
    `inventory` builds the no-commit rows. Each lint and security check becomes a TARGET half, run on the target's own
    configuration with no option of the framework's profile and with every hidden path under its paths excluded; the
    ruff checks and bandit gain a FRAMEWORK half (ruff-check-framework, ruff-format-framework, bandit-framework), run on
    the framework files under their paths with the framework's profile passed by flag (`--isolated --config`, `-s`).
    mypy and the secret scan have a target half only. The scan reads a copy of the target's .secrets.baseline under
    reports/, made before its commands, leaves the framework files out of its list, and passes on the hook's exit 3
    (the copy updated, no new secret). A tool the target configures nowhere, and a half with nothing to judge, pass
    with a note naming what was looked for. The ruff target check never fixes (`--no-fix --no-fix-only`), and `e2e`
    keeps the target's pytest options. Every report lies under the framework root's reports/, and a missing tool's
    SKIP reason names this interpreter's `-m pip install` command. No install_mode.py beside this script, a
    `committed` or `not-installed` state, and a directory git names no clone for (one line on standard error naming
    why) are the committed install, whose inventory is CHECKS.

EXIT CODES
    0 = every check that ran passed.   1 = at least one failed (see the summary block).
    2 = a usage error, a root record that names no usable framework root, or an install mode state that refuses the
        run: an install_mode beside the script that fails to import, a malformed mode record, an exclude file that
        cannot be read, or in the no-commit mode a configuration file of the target that cannot be read (no check
        ran).

MIGRATION NOTE: `inventory` below builds the project's check inventory; CHECKS is that inventory
for a checkout with no root record. Add project-specific checks (a schema validator, a CDK synth,
a docs build) as new entries of `inventory` — never as an extra command appended to a CI step, or
the fail-fast problem comes straight back. A factory that names a framework file takes the root as
its `framework` keyword.
"""

from __future__ import annotations

import argparse
import configparser
import functools
import json
import logging
import os
import re
import shlex
import shutil
import subprocess  # nosec B404 — runs git and this interpreter with fixed argv lists, never a shell
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath

if str(Path(__file__).resolve().parent) not in sys.path:
    # Run as `python scripts/run_checks.py`, the interpreter already put this directory first; loaded by path
    # (`importlib.util.spec_from_file_location`), it did not. Either way the settings accessor beside the script
    # imports, as framework_update_check.py imports it.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import framework_settings

LOGGER_NAME = "run_checks"
logger = logging.getLogger(LOGGER_NAME)

#: How `main` exits when the working directory's root record names no usable framework root (issue #182, design D7).
EXIT_ROOT_REFUSED = 2
#: How `main` exits when the install mode state refuses the run (issue #180, design § Error handling).
EXIT_MODE_REFUSED = 2

PY = sys.executable

Argv = tuple[str, ...]


def tracked_files() -> list[str]:
    """Every git-tracked file, for checks that need an explicit file list."""
    # git ls-files: a fixed argv, no shell.
    out = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=False)  # nosec B603 B607
    return [line for line in out.stdout.splitlines() if line.strip()]


#: The secret scan's hook module, the option naming its baseline, and the target's baseline at the project root.
DETECT_SECRETS_MODULE = "detect_secrets.pre_commit_hook"  # pragma: allowlist secret
BASELINE_OPTION = "--baseline"
SECRETS_BASELINE_NAME = ".secrets.baseline"
#: What follows the interpreter in every detect-secrets command, before the files it scans.
DETECT_SECRETS_ARGS: tuple[str, ...] = ("-m", DETECT_SECRETS_MODULE, BASELINE_OPTION, SECRETS_BASELINE_NAME)


def detect_secrets_argv() -> Argv:
    """The secret scan, as a GATE rather than a baseline refresh.

    `detect-secrets scan --baseline X` UPDATES X in place and exits 0, so using it in CI
    would report success while writing the new secret into the baseline. The pre-commit
    hook entry point (`detect_secrets.pre_commit_hook`) is the one that exits non-zero on a
    finding absent from the baseline, and it wants an explicit file list.
    """
    return (PY, *DETECT_SECRETS_ARGS, *tracked_files())


#: The framework root of a working directory whose clone holds no root record: the working directory itself, named by
#: relative paths, so every argv element and message is today's text (issue #182, design D8). With a usable root
#: record, the framework's files below are that root's, named by their absolute `/` paths (design D7).
UNCONFIGURED_ROOT = Path()
#: The framework's files run_checks names, relative to the framework root.
RUN_TESTS_SCRIPT = Path("scripts") / "run_tests.py"
REPORTS_DIR = Path("reports")
JUNIT_REPORT = REPORTS_DIR / "junit.xml"


def run_tests_argv(*, framework: Path, workers: str) -> Argv:
    """The project suite through the framework root's run_tests.py with `workers`, coverage on, and the junit report in
    the framework root's reports/."""
    return (
        PY,
        (framework / RUN_TESTS_SCRIPT).as_posix(),
        "--workers",
        workers,
        "--coverage",
        "--junit",
        (framework / JUNIT_REPORT).as_posix(),
    )


def tests_argv(*, framework: Path = UNCONFIGURED_ROOT) -> Argv:
    """One worker per vCPU on a CI runner; bounded local workers everywhere else.

    GitHub Actions and GitLab CI both export CI=true. Any local run — /run-ci or a
    declared CI outage — gets run_tests.py's bounded default, never `pytest -n auto`:
    the unbounded count is what made the host unusable when several worktrees ran
    suites concurrently (ci-owns-the-test-suite).
    """
    return run_tests_argv(framework=framework, workers="auto" if os.environ.get("CI") else "local")


def pytest_argv(*, framework: Path = UNCONFIGURED_ROOT) -> Argv:
    """The `tests/pytest` entry of the inventory: the suite with `--workers auto`, under the framework root."""
    return run_tests_argv(framework=framework, workers="auto")


E2E_DIR = Path("test") / "e2e"
E2E_ABSENT_MESSAGE = (
    "e2e: no end-to-end checks declared (test/e2e/ absent) — declare them there, "
    "or point this entry at the project's end-to-end script"
)


def e2e_argv(*, framework: Path = UNCONFIGURED_ROOT) -> Argv:
    """The end-to-end check: the tests under test/e2e/, through run_tests.py like every suite.

    The tests are the working directory's; run_tests.py is the framework root `framework`'s.
    `-o addopts=` drops pyproject's pytest addopts (coverage gate, unit-test paths), which do
    not apply to an end-to-end run. When the project declares no test/e2e/ the group must
    still PASS — a project without end-to-end checks is a fact, not a failure, and a SKIP here
    would read as "tool missing" in the summary — so the command is one that prints why
    nothing ran and exits 0.
    """
    if E2E_DIR.is_dir():
        return (PY, (framework / RUN_TESTS_SCRIPT).as_posix(), "test/e2e", "-o", "addopts=")
    return (PY, "-c", f"print({E2E_ABSENT_MESSAGE!r})")


#: The vendored hooks' test directory, relative to the framework root.
HOOK_TESTS_DIR = Path(".claude") / "hooks" / "tests"
HOOK_SUITE_ABSENT_TEMPLATE = "hook-suite: no vendored hook suite ({hook_tests} absent) — nothing to run"


def hook_suite_argv(*, framework: Path = UNCONFIGURED_ROOT) -> Argv:
    """The vendored hooks' own test suite, the one under the framework root `framework`: CI must run it with the
    project's tests.

    `.claude/hooks/` is excluded from the project's ruff hooks and lives outside `test/`,
    so without this entry nothing in the pipeline would exercise it. `-o addopts=` drops
    pyproject's pytest addopts (coverage gate, unit-test paths), which belong to the
    PROJECT suite; `-p no:cacheprovider` keeps pytest from writing a cache under
    .claude/hooks/. A project without vendored hooks PASSES with a note, like e2e without
    test/e2e/.
    """
    hook_tests = framework / HOOK_TESTS_DIR
    if hook_tests.is_dir():
        return (
            PY,
            "-m",
            "pytest",
            hook_tests.as_posix(),
            "-q",
            "-o",
            "addopts=",
            "-p",
            "no:cacheprovider",
        )
    message = HOOK_SUITE_ABSENT_TEMPLATE.format(hook_tests=hook_tests.as_posix())
    return (PY, "-c", f"print({message!r})")


#: The lock the installer engine writes, and the engine's entry script, relative to the framework root.
FRAMEWORK_LOCK = Path("config") / "framework-lock.json"
FRAMEWORK_ENGINE = Path("scripts") / "framework_install.py"
FRAMEWORK_VERIFY_ARGS: tuple[str, ...] = ("verify", "--offline")
#: How framework-verify exits when the project has the lock but not the engine that reads it.
FRAMEWORK_ENGINE_ABSENT_EXIT = 1
# Both messages are ASCII: the child prints them on whatever encoding the console has, and a character it could not
# encode would turn the passing note into a failed check. The paths they name stay ASCII: relative ones are the
# constants above, and a usable framework root is printable ASCII (issue #182, design D1).
FRAMEWORK_LOCK_ABSENT_TEMPLATE = (
    "framework-verify: no framework lock ({lock} absent) - no engine-installed framework files to verify"
)
FRAMEWORK_ENGINE_ABSENT_TEMPLATE = (
    "framework-verify: {lock} exists but {engine} is absent - the engine that verifies the locked framework files is "
    "missing"
)


def framework_verify_argv(*, framework: Path = UNCONFIGURED_ROOT) -> Argv:
    """The installer engine's offline verify of the framework files its lock records (design D13); the lock and the
    engine are the framework root `framework`'s.

    A project without the lock PASSES with a note, like e2e without test/e2e/: it has nothing the engine installed,
    and the engine is not started. A project with the lock but without the engine FAILS with the reason, because
    `runnable` would SKIP a missing `.py` and a skipped check would let drift through unseen. Otherwise the engine
    runs, and its exit status is the check's.
    """
    lock = framework / FRAMEWORK_LOCK
    engine = framework / FRAMEWORK_ENGINE
    if not lock.is_file():
        message = FRAMEWORK_LOCK_ABSENT_TEMPLATE.format(lock=lock.as_posix())
        return (PY, "-c", f"print({message!r})")
    if not engine.is_file():
        message = FRAMEWORK_ENGINE_ABSENT_TEMPLATE.format(lock=lock.as_posix(), engine=engine.as_posix())
        return (PY, "-c", f"import sys; print({message!r}); sys.exit({FRAMEWORK_ENGINE_ABSENT_EXIT})")
    return (PY, engine.as_posix(), *FRAMEWORK_VERIFY_ARGS)


# The paths the lint and security checks cover, kept to those the project HAS: a missing path (no `cdk/` in a
# project without CDK) is an error to ruff (exit 2) and bandit, which failed the group for a reason that is not
# a finding (measured on the framework's own repository).
LINT_PATHS: tuple[str, ...] = ("src", "test", "scripts", "cdk")
BANDIT_PATHS: tuple[str, ...] = ("src", "scripts")


def existing(paths: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(path for path in paths if Path(path).exists())


def ruff_check_argv() -> Argv:
    return (PY, "-m", "ruff", "check", *existing(LINT_PATHS))


def ruff_format_argv() -> Argv:
    return (PY, "-m", "ruff", "format", "--check", *existing(LINT_PATHS))


#: bandit's report, relative to the framework root.
BANDIT_REPORT = REPORTS_DIR / "bandit.txt"
#: The reports the no-commit mode adds, relative to the framework root (issue #180, design D7): bandit-framework's, and
#: the copy of the target's .secrets.baseline the secret scan reads and rewrites (design D5, DL-010).
BANDIT_FRAMEWORK_REPORT = REPORTS_DIR / "bandit-framework.txt"
BASELINE_COPY = REPORTS_DIR / "secrets.baseline"


def bandit_argv(*, framework: Path = UNCONFIGURED_ROOT) -> Argv:
    """bandit with the project's `[tool.bandit]` config — the `-c pyproject.toml` the pre-commit bandit hook
    passes too, so CI and the commit hook judge alike. Without it bandit ignored the configured skips and
    excluded directories, and flagged every `assert` of a test directory under `src/`. The `txt` report goes to
    BANDIT_REPORT under the framework root `framework`, a file bandit opens as UTF-8, and run_check relays it:
    written to a cp1252 stdout, a report character cp1252 cannot encode crashed bandit's formatter and the check
    failed with no finding shown. The paths it scans and pyproject.toml are the working directory's."""
    config = ("-c", "pyproject.toml") if Path("pyproject.toml").is_file() else ()
    return (
        PY,
        "-m",
        "bandit",
        *config,
        "-r",
        *existing(BANDIT_PATHS),
        "-x",
        "src/_version.py",
        "-f",
        "txt",
        "-o",
        (framework / BANDIT_REPORT).as_posix(),
    )


#: The framework's ruff profile (issue #180, design D4): one `KEY = VALUE` string per setting of `src/hooks/ruff.toml`,
#: each passed as `--config <pair>` after `--isolated` to a framework half of the no-commit mode. The `lint.ignore`
#: pair comes before the `lint.select` pair: in the file's order ruff reports the rules the profile ignores (DL-012).
FRAMEWORK_RUFF_SETTINGS: tuple[str, ...] = (
    "line-length = 120",
    'target-version = "py39"',
    'lint.ignore = ["PLR0912", "PLR0913", "PLR0915"]',
    'lint.select = ["E", "F", "W", "I", "C90", "PLR0912", "PLR0913", "PLR0915"]',
    "lint.mccabe.max-complexity = 10",
    'lint.isort.known-first-party = ["hooklib", "hooks"]',
)
#: The `skips` of the framework repository's `[tool.bandit]`, passed as one `-s` list to the no-commit mode's
#: `bandit-framework` check (issue #180, design D4).
FRAMEWORK_BANDIT_SKIPS: tuple[str, ...] = ("B101",)

#: The checks of the no-commit inventory by name (issue #180, design D5): the target halves, which keep today's names,
#: and the framework halves the mode adds.
CHECK_RUFF_CHECK = "ruff-check"
CHECK_RUFF_FORMAT = "ruff-format"
CHECK_MYPY = "mypy"
CHECK_BANDIT = "bandit"
CHECK_DETECT_SECRETS = "detect-secrets"  # pragma: allowlist secret
CHECK_RUFF_CHECK_FRAMEWORK = "ruff-check-framework"
CHECK_RUFF_FORMAT_FRAMEWORK = "ruff-format-framework"
CHECK_BANDIT_FRAMEWORK = "bandit-framework"
#: The separator of the lists bandit takes as one argument (`-s`, `-x`).
BANDIT_LIST_SEPARATOR = ","
#: `--config <pair>` for each pair of FRAMEWORK_RUFF_SETTINGS, passed after `--isolated` (design D4).
FRAMEWORK_RUFF_CONFIG_ARGS: tuple[str, ...] = tuple(
    part for pair in FRAMEWORK_RUFF_SETTINGS for part in ("--config", pair)
)
#: What follows the interpreter in a ruff framework half, before its files (design D5): `--no-fix` on the check, and
#: the framework's profile by flag, no configuration file read.
RUFF_CHECK_FRAMEWORK_ARGS: tuple[str, ...] = (
    "-m",
    "ruff",
    "check",
    "--no-fix",
    "--isolated",
    *FRAMEWORK_RUFF_CONFIG_ARGS,
)
RUFF_FORMAT_FRAMEWORK_ARGS: tuple[str, ...] = (
    "-m",
    "ruff",
    "format",
    "--check",
    "--isolated",
    *FRAMEWORK_RUFF_CONFIG_ARGS,
)
#: What follows the interpreter in bandit-framework, before its report path and its files (design D4, D5): the skips as
#: one `-s` list, and no `-c`, `--ini` or `-r`, so bandit reads no configuration file.
BANDIT_FRAMEWORK_OPTIONS: tuple[str, ...] = (
    "-m",
    "bandit",
    "-s",
    BANDIT_LIST_SEPARATOR.join(FRAMEWORK_BANDIT_SKIPS),
    "-f",
    "txt",
    "-o",
)


# Checks whose tool writes its report to a file rather than to the inherited stdout, by check name, each relative to
# the framework root. run_check prepares the file before the command and relays its text to its own stdout afterwards
# (see bandit_argv).
RELAYED_REPORTS: dict[str, Path] = {CHECK_BANDIT: BANDIT_REPORT, CHECK_BANDIT_FRAMEWORK: BANDIT_FRAMEWORK_REPORT}

# Checks whose argv ends in a file list, by check name: how many leading arguments every command repeats before its
# batch of files. run_check runs such a check as several commands when one would not fit (see batches). The no-commit
# secret scan names the baseline copy where today's names .secrets.baseline, so its count stands; the framework halves
# repeat the interpreter and their arguments, bandit-framework's report path among them.
FILE_LIST_FIXED_ARGS: dict[str, int] = {
    CHECK_DETECT_SECRETS: 1 + len(DETECT_SECRETS_ARGS),
    CHECK_RUFF_CHECK_FRAMEWORK: 1 + len(RUFF_CHECK_FRAMEWORK_ARGS),
    CHECK_RUFF_FORMAT_FRAMEWORK: 1 + len(RUFF_FORMAT_FRAMEWORK_ARGS),
    CHECK_BANDIT_FRAMEWORK: 1 + len(BANDIT_FRAMEWORK_OPTIONS) + 1,
}

# The notes of the no-commit mode (issue #180, design D5): a check with nothing of its own to judge prints one and
# passes. Each names its check and is ASCII, as the framework-verify messages are.
NOT_CONFIGURED_TEMPLATE = (
    "{check}: the target configures no {tool} (looked for {files}) - its source is left to its own checks"
)
NO_TARGET_PATHS_TEMPLATE = "{check}: none of {paths} exists - nothing of the target's to judge"
NO_FRAMEWORK_FILES_TEMPLATE = "{check}: no framework file under {paths} - nothing of the framework's to judge"
#: How a note joins the files it looked for and the paths it names.
NOTE_LIST_SEPARATOR = ", "

#: The files design D3 reads at the project root, and the tables and the section it looks for in them (issue #180).
PYPROJECT_FILE = "pyproject.toml"
SETUP_CFG_FILE = "setup.cfg"
BANDIT_INI_FILE = ".bandit"
RUFF_FILES: tuple[str, ...] = (".ruff.toml", "ruff.toml")
MYPY_FILES: tuple[str, ...] = ("mypy.ini", ".mypy.ini")
RUFF_TOOL = "ruff"
MYPY_TOOL = "mypy"
BANDIT_TOOL = "bandit"
DETECT_SECRETS_TOOL = "detect-secrets"  # pragma: allowlist secret
TOOL_TABLE_TEMPLATE = "tool.{tool}"
SETUP_CFG_MYPY_HEADER = "[mypy]"
BANDIT_INI_SECTION = "bandit"
BANDIT_INI_EXCLUDE = "exclude"
COMMENT_START = "#"
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
#: Why the run is refused when a configuration file of design D3 exists and cannot be read (design § Error handling).
UNREADABLE_CONFIGURATION_TEMPLATE = "{path}: cannot be read: {reason}"


def pyproject_table(*, tool: str) -> str:
    """How a note names the `tool.<tool>` table of pyproject.toml among the files it looked for."""
    return f"{PYPROJECT_FILE} [{TOOL_TABLE_TEMPLATE.format(tool=tool)}]"


#: What each tool's note says D3 looked for at the project root (design D5).
RUFF_LOOKED_FOR: tuple[str, ...] = (*RUFF_FILES, pyproject_table(tool=RUFF_TOOL))
MYPY_LOOKED_FOR: tuple[str, ...] = (
    *MYPY_FILES,
    pyproject_table(tool=MYPY_TOOL),
    f"{SETUP_CFG_FILE} {SETUP_CFG_MYPY_HEADER}",
)
BANDIT_LOOKED_FOR: tuple[str, ...] = (pyproject_table(tool=BANDIT_TOOL), BANDIT_INI_FILE)
DETECT_SECRETS_LOOKED_FOR: tuple[str, ...] = (SECRETS_BASELINE_NAME,)


class InstallStateError(Exception):
    """An install mode state that refuses the run (issue #180, design § Error handling). The message names the state
    at fault. ``details`` holds one line per problem found (the message itself when there is one problem), which `main`
    logs one per line."""

    def __init__(self, message: str, details: Sequence[str] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: tuple[str, ...] = tuple(details) if details else (message,)


@dataclass(frozen=True)
class TargetConfiguration:
    """Which tools the target configures at its project root (issue #180, design D3), read in the no-commit mode only;
    each field defaults to its tool not configured.

    `ruff`, `mypy`, `detect_secrets`: the root holds a file of that tool. `bandit_pyproject`: its `pyproject.toml`
    declares `tool.bandit`, so bandit takes `-c pyproject.toml`. `bandit_ini`: it holds a `.bandit` file, so bandit
    takes `--ini .bandit`; `bandit_exclude` is that file's `exclude` where it is not empty, else None."""

    ruff: bool = False
    mypy: bool = False
    bandit_pyproject: bool = False
    bandit_ini: bool = False
    bandit_exclude: str | None = None
    detect_secrets: bool = False


@dataclass(frozen=True)
class NoCommitInstall:
    """The no-commit mode's install state (issue #180, design D1): the hidden install's paths, `/`-separated and
    relative to the project root (`install_mode.hidden_paths`, design D2), and what the target configures (design
    D3)."""

    hidden: tuple[str, ...]
    configuration: TargetConfiguration


def os_reason(*, error: OSError) -> str:
    """The short text of an OS failure: its strerror when it has one, else its message, as install_mode names one."""
    return error.strerror or str(error) or type(error).__name__


def configuration_text(*, path: Path) -> str | None:
    """The text of the configuration file `path`, read as UTF-8 with undecodable bytes replaced (design D3); None where
    it does not exist. One that exists and cannot be read, a directory of that name among them, refuses the run with
    InstallStateError naming it (design § Error handling)."""
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as error:
        reason = os_reason(error=error)
        raise InstallStateError(message=UNREADABLE_CONFIGURATION_TEMPLATE.format(path=path, reason=reason)) from None
    return data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)


def trimmed_lines(*, text: str | None) -> frozenset[str]:
    """Each line of `text` with a trailing `#` comment and the surrounding whitespace removed (design D3); none where
    there is no text."""
    if text is None:
        return frozenset()
    return frozenset(line.split(sep=COMMENT_START, maxsplit=1)[0].strip() for line in text.splitlines())


def declares_table(*, lines: frozenset[str], tool: str) -> bool:
    """Whether a file whose trimmed_lines are `lines` declares the table `tool.<tool>` (design D3): a line is
    `[tool.<tool>]`, or starts with `[tool.<tool>.` or `[[tool.<tool>.`."""
    table = TOOL_TABLE_TEMPLATE.format(tool=tool)
    subtables = (f"[{table}.", f"[[{table}.")
    return f"[{table}]" in lines or any(line.startswith(subtables) for line in lines)


def bandit_ini_exclude(*, text: str) -> str | None:
    """The `exclude` of a `.bandit` file's `[bandit]` section, read with configparser as bandit reads it (design D3),
    where that read yields a value that is not empty; None otherwise. bandit takes an empty `exclude` as unset, and a
    file configparser cannot parse is one bandit ignores."""
    parser = configparser.ConfigParser()
    try:
        parser.read_string(string=text)
        value = parser.get(section=BANDIT_INI_SECTION, option=BANDIT_INI_EXCLUDE, fallback="")
    except configparser.Error:
        return None
    return value or None


def holds_file(*, root: Path, names: tuple[str, ...]) -> bool:
    """Whether the project root `root` holds a file of one of `names`."""
    return any((root / name).is_file() for name in names)


def target_configuration(*, root: Path) -> TargetConfiguration:
    """Which tools the target configures at its project root `root` (issue #180, design D3), read in the no-commit mode
    only. pyproject.toml, setup.cfg and .bandit are read (configuration_text), so one of them that exists and cannot be
    read raises InstallStateError; the other files of D3 count where the root holds them."""
    pyproject = trimmed_lines(text=configuration_text(path=root / PYPROJECT_FILE))
    setup_cfg = trimmed_lines(text=configuration_text(path=root / SETUP_CFG_FILE))
    bandit_ini = configuration_text(path=root / BANDIT_INI_FILE)
    mypy = holds_file(root=root, names=MYPY_FILES) or declares_table(lines=pyproject, tool=MYPY_TOOL)
    return TargetConfiguration(
        ruff=holds_file(root=root, names=RUFF_FILES) or declares_table(lines=pyproject, tool=RUFF_TOOL),
        mypy=mypy or SETUP_CFG_MYPY_HEADER in setup_cfg,
        bandit_pyproject=declares_table(lines=pyproject, tool=BANDIT_TOOL),
        bandit_ini=bandit_ini is not None,
        bandit_exclude=None if bandit_ini is None else bandit_ini_exclude(text=bandit_ini),
        detect_secrets=holds_file(root=root, names=(SECRETS_BASELINE_NAME,)),
    )


#: The install mode script run_checks imports from its own directory (issue #177; issue #180, design D1).
INSTALL_MODE_MODULE = "install_mode"
#: The one line `install_state` logs when git names no clone for the project root (issue #180, design D1).
MODE_NOT_READ_TEMPLATE = "run_checks: the install mode was not read (%s); running as the committed install"
#: Why the run is refused when importing INSTALL_MODE_MODULE raises (issue #180, design § Error handling).
MODE_IMPORT_REFUSED_TEMPLATE = "the install mode cannot be read: importing {module} raised {kind}: {reason}"


def mode_import_refusal(*, error: Exception) -> InstallStateError:
    """The refusal of a run whose `import install_mode` raised `error`, naming the error's kind and text."""
    return InstallStateError(
        message=MODE_IMPORT_REFUSED_TEMPLATE.format(module=INSTALL_MODE_MODULE, kind=type(error).__name__, reason=error)
    )


def install_state(*, root: Path) -> NoCommitInstall | None:
    """The install mode of the project at `root` (issue #180, design D1): None for the committed install, else the
    no-commit mode's NoCommitInstall; a state that refuses the run raises InstallStateError.

    No install_mode to import (a `ModuleNotFoundError` naming it) is the committed install, with no message; any other
    exception its import raises refuses the run. A `NotAGitRepositoryError` from `install_mode.Clone.at` is the
    committed install, with one MODE_NOT_READ_TEMPLATE line through `logger`. `committed` and `not-installed` from
    `install_mode.read_mode` are the committed install; `no-commit` reads `install_mode.hidden_paths` and then the
    target's configuration (target_configuration, design D3). An `InstallModeError` of either read refuses the run, its
    details kept, and so does a configuration file that exists and cannot be read."""
    try:
        import install_mode
    except ModuleNotFoundError as error:
        if error.name == INSTALL_MODE_MODULE:
            return None
        raise mode_import_refusal(error=error) from None
    except Exception as error:  # any failure of the import refuses the run (design § Error handling)
        raise mode_import_refusal(error=error) from None
    try:
        clone = install_mode.Clone.at(root=root)
    except install_mode.NotAGitRepositoryError as error:
        logger.warning(MODE_NOT_READ_TEMPLATE, error.message)
        return None
    try:
        if install_mode.read_mode(clone=clone) != install_mode.MODE_NO_COMMIT:
            return None
        hidden = install_mode.hidden_paths(clone=clone)
    except install_mode.InstallModeError as error:
        raise InstallStateError(message=error.message, details=error.details) from None
    return NoCommitInstall(hidden=tuple(hidden), configuration=target_configuration(root=root))


#: The `/` that separates the parts of a hidden path (design D2), and how a Python file's name ends.
PATH_SEPARATOR = "/"
PYTHON_SUFFIX = ".py"
PYTHON_GLOB = "*.py"
#: mypy's path (design D4), and the pattern its target half excludes each hidden path under it with.
MYPY_PATH = "src"
MYPY_EXCLUDE_TEMPLATE = "--exclude=^{path}/?$"
#: The option that adds one hidden path to the excludes of a ruff target half (design D5).
EXTEND_EXCLUDE_PREFIX = "--extend-exclude="
#: What follows `-m ruff` in the ruff target halves, before their exclusions and paths (design D5): the check never
#: fixes, even where the target's configuration sets `fix` or `fix-only`, and the format only checks (AC-1.2).
RUFF_CHECK_TARGET_ARGS: tuple[str, ...] = ("check", "--no-fix", "--no-fix-only")
RUFF_FORMAT_TARGET_ARGS: tuple[str, ...] = ("format", "--check")


def note_argv(*, message: str) -> Argv:
    """A note (design D5): a command that prints `message` and exits 0, as e2e_argv prints one."""
    return (PY, "-c", f"print({message!r})")


def not_configured_note(*, check: str, tool: str, looked_for: tuple[str, ...]) -> Argv:
    """The note of a target half whose tool the target configures nowhere it looked for (AC-2.2, DL-001)."""
    files = NOTE_LIST_SEPARATOR.join(looked_for)
    return note_argv(message=NOT_CONFIGURED_TEMPLATE.format(check=check, tool=tool, files=files))


def no_target_paths_note(*, check: str, paths: tuple[str, ...]) -> Argv:
    """The note of a target half none of whose paths `paths` exists."""
    return note_argv(message=NO_TARGET_PATHS_TEMPLATE.format(check=check, paths=NOTE_LIST_SEPARATOR.join(paths)))


def hidden_under(*, paths: tuple[str, ...], hidden: tuple[str, ...]) -> tuple[str, ...]:
    """D2's H(P) for the path list `paths`: the hidden paths whose first `/`-separated part is a name of `paths` that
    exists, in the order of `hidden`."""
    names = existing(paths=paths)
    return tuple(path for path in hidden if path.split(sep=PATH_SEPARATOR, maxsplit=1)[0] in names)


def python_files(*, path: Path) -> list[str]:
    """The framework files one hidden path `path` stands for (design D2): itself where it is a file ending in `.py`,
    each `.py` file below it where it is a directory, as `/`-separated relative paths."""
    if path.is_dir():
        return [found.as_posix() for found in path.rglob(pattern=PYTHON_GLOB) if found.is_file()]
    if path.is_file() and path.name.endswith(PYTHON_SUFFIX):
        return [path.as_posix()]
    return []


def framework_files(*, paths: tuple[str, ...], hidden: tuple[str, ...]) -> tuple[str, ...]:
    """D2's F(P) for the path list `paths`: the framework files of every path of H(P), in sorted order, each once."""
    found = {file for path in hidden_under(paths=paths, hidden=hidden) for file in python_files(path=Path(path))}
    return tuple(sorted(found))


def is_framework_file(*, tracked: str, hidden: tuple[str, ...]) -> bool:
    """Whether the tracked file `tracked` is a framework file: a Python file that is a hidden path or lies below one."""
    if not tracked.endswith(PYTHON_SUFFIX):
        return False
    return any(tracked == path or tracked.startswith(path + PATH_SEPARATOR) for path in hidden)


def scanned_files(*, hidden: tuple[str, ...]) -> list[str]:
    """The no-commit secret scan's file list (design D5): the tracked files, in git's order, but every one named
    .secrets.baseline, which the hook would scan once it is given the copy, and every framework file."""
    return [
        tracked
        for tracked in tracked_files()
        if PurePosixPath(tracked).name != SECRETS_BASELINE_NAME
        and not is_framework_file(tracked=tracked, hidden=hidden)
    ]


@dataclass(frozen=True)
class NoCommitEntry:
    """An entry of the no-commit inventory (issue #180, design D5, D8): `build` makes the check's argv when it is listed
    or started, as a factory entry of CHECKS does, so run_groups hands it to run_check unchanged. run_check reads the
    mode from the entry: a missing tool's SKIP reason names its `pip install` command. `baseline` is the copy of the
    target's .secrets.baseline a secret scan reads (DL-010): run_check makes it before the commands, and each command's
    exit 3 counts as 0; None for every other check."""

    build: Callable[[], Argv]
    baseline: Path | None = None

    def __call__(self) -> Argv:
        return self.build()


@dataclass(frozen=True)
class NoCommitCommands:
    """The commands of the no-commit rows of design D5 that differ from today's, for the framework root `framework` and
    the no-commit install `install`. Each method builds one row's argv when the check is listed or started, the paths
    checked relative to the working directory, as today's factories build theirs."""

    framework: Path
    install: NoCommitInstall

    def target_ruff(self, *, check: str, subcommand: tuple[str, ...]) -> Argv:
        """A ruff target half: the note where the target configures no ruff or no name of LINT_PATHS exists, else
        `subcommand`, one `--extend-exclude=<h>` per path of H(LINT_PATHS), and the existing LINT_PATHS."""
        if not self.install.configuration.ruff:
            return not_configured_note(check=check, tool=RUFF_TOOL, looked_for=RUFF_LOOKED_FOR)
        paths = existing(paths=LINT_PATHS)
        if not paths:
            return no_target_paths_note(check=check, paths=LINT_PATHS)
        hidden = hidden_under(paths=LINT_PATHS, hidden=self.install.hidden)
        return (PY, "-m", "ruff", *subcommand, *(f"{EXTEND_EXCLUDE_PREFIX}{path}" for path in hidden), *paths)

    def framework_half(self, *, check: str, paths: tuple[str, ...], head: Argv) -> Argv:
        """A framework half: `head`, then F(`paths`); the note where F(`paths`) is empty."""
        files = framework_files(paths=paths, hidden=self.install.hidden)
        if not files:
            message = NO_FRAMEWORK_FILES_TEMPLATE.format(check=check, paths=NOTE_LIST_SEPARATOR.join(paths))
            return note_argv(message=message)
        return (*head, *files)

    def ruff_check(self) -> Argv:
        return self.target_ruff(check=CHECK_RUFF_CHECK, subcommand=RUFF_CHECK_TARGET_ARGS)

    def ruff_format(self) -> Argv:
        return self.target_ruff(check=CHECK_RUFF_FORMAT, subcommand=RUFF_FORMAT_TARGET_ARGS)

    def ruff_check_framework(self) -> Argv:
        head = (PY, *RUFF_CHECK_FRAMEWORK_ARGS)
        return self.framework_half(check=CHECK_RUFF_CHECK_FRAMEWORK, paths=LINT_PATHS, head=head)

    def ruff_format_framework(self) -> Argv:
        head = (PY, *RUFF_FORMAT_FRAMEWORK_ARGS)
        return self.framework_half(check=CHECK_RUFF_FORMAT_FRAMEWORK, paths=LINT_PATHS, head=head)

    def mypy(self) -> Argv:
        """mypy's target half (design D4): `src` and one `--exclude=^<h>/?$` per path of H((`src`,)), `<h>`
        regex-escaped, with no `--ignore-missing-imports`; the note where the target configures no mypy or `src` is no
        directory."""
        if not self.install.configuration.mypy:
            return not_configured_note(check=CHECK_MYPY, tool=MYPY_TOOL, looked_for=MYPY_LOOKED_FOR)
        if not Path(MYPY_PATH).is_dir():
            return no_target_paths_note(check=CHECK_MYPY, paths=(MYPY_PATH,))
        hidden = hidden_under(paths=(MYPY_PATH,), hidden=self.install.hidden)
        patterns = (MYPY_EXCLUDE_TEMPLATE.format(path=re.escape(pattern=path)) for path in hidden)
        return (PY, "-m", "mypy", MYPY_PATH, *patterns)

    def bandit_exclusions(self) -> list[str]:
        """The entries of bandit's target `-x` list (design D3, D5): the .bandit file's `exclude` first where it is not
        empty, since a command-line `-x` replaces it, then each path of H(BANDIT_PATHS)."""
        configuration = self.install.configuration
        ini = [] if configuration.bandit_exclude is None else [configuration.bandit_exclude]
        return ini + list(hidden_under(paths=BANDIT_PATHS, hidden=self.install.hidden))

    def bandit(self) -> Argv:
        """bandit's target half: `-c pyproject.toml` where pyproject.toml declares `tool.bandit`, `--ini .bandit` where
        the root holds one, `-r` and the existing BANDIT_PATHS, the `-x` list where it is not empty, and the report
        under the framework root; no `-x src/_version.py`. The note where the target configures no bandit or no name of
        BANDIT_PATHS exists."""
        configuration = self.install.configuration
        if not (configuration.bandit_pyproject or configuration.bandit_ini):
            return not_configured_note(check=CHECK_BANDIT, tool=BANDIT_TOOL, looked_for=BANDIT_LOOKED_FOR)
        paths = existing(paths=BANDIT_PATHS)
        if not paths:
            return no_target_paths_note(check=CHECK_BANDIT, paths=BANDIT_PATHS)
        config = ("-c", PYPROJECT_FILE) if configuration.bandit_pyproject else ()
        ini = ("--ini", BANDIT_INI_FILE) if configuration.bandit_ini else ()
        excluded = self.bandit_exclusions()
        exclusion = ("-x", BANDIT_LIST_SEPARATOR.join(excluded)) if excluded else ()
        report = (self.framework / BANDIT_REPORT).as_posix()
        return (PY, "-m", "bandit", *config, *ini, "-r", *paths, *exclusion, "-f", "txt", "-o", report)

    def bandit_framework(self) -> Argv:
        head = (PY, *BANDIT_FRAMEWORK_OPTIONS, (self.framework / BANDIT_FRAMEWORK_REPORT).as_posix())
        return self.framework_half(check=CHECK_BANDIT_FRAMEWORK, paths=BANDIT_PATHS, head=head)

    def detect_secrets(self) -> Argv:
        """The secret scan (design D5): the hook given the baseline copy under the framework root's reports/, then
        scanned_files; the note where the root holds no .secrets.baseline."""
        if not self.install.configuration.detect_secrets:
            looked_for = DETECT_SECRETS_LOOKED_FOR
            return not_configured_note(check=CHECK_DETECT_SECRETS, tool=DETECT_SECRETS_TOOL, looked_for=looked_for)
        copy = (self.framework / BASELINE_COPY).as_posix()
        return (PY, "-m", DETECT_SECRETS_MODULE, BASELINE_OPTION, copy, *scanned_files(hidden=self.install.hidden))

    def e2e(self) -> Argv:
        """The end-to-end check without today's `-o addopts=`, so the target's pytest options apply (AC-4.3); without
        test/e2e/ today's note."""
        if E2E_DIR.is_dir():
            return (PY, (self.framework / RUN_TESTS_SCRIPT).as_posix(), E2E_DIR.as_posix())
        return e2e_argv(framework=self.framework)


def no_commit_inventory(
    *, framework: Path, install: NoCommitInstall
) -> tuple[tuple[str, str, Argv | Callable[[], Argv]], ...]:
    """D5's rows for the no-commit install `install`, every framework file under the framework root `framework`, each
    a NoCommitEntry; framework-verify, pytest and hook-suite keep today's commands. The secret scan's entry carries the
    baseline copy where the root holds a .secrets.baseline."""
    commands = NoCommitCommands(framework=framework, install=install)
    copy = framework / BASELINE_COPY if install.configuration.detect_secrets else None
    return (
        ("lint", CHECK_RUFF_CHECK, NoCommitEntry(build=commands.ruff_check)),
        ("lint", CHECK_RUFF_FORMAT, NoCommitEntry(build=commands.ruff_format)),
        ("lint", CHECK_RUFF_CHECK_FRAMEWORK, NoCommitEntry(build=commands.ruff_check_framework)),
        ("lint", CHECK_RUFF_FORMAT_FRAMEWORK, NoCommitEntry(build=commands.ruff_format_framework)),
        (
            "lint",
            "framework-verify",
            NoCommitEntry(build=functools.partial(framework_verify_argv, framework=framework)),
        ),
        ("types", CHECK_MYPY, NoCommitEntry(build=commands.mypy)),
        ("security", CHECK_BANDIT, NoCommitEntry(build=commands.bandit)),
        ("security", CHECK_BANDIT_FRAMEWORK, NoCommitEntry(build=commands.bandit_framework)),
        ("security", CHECK_DETECT_SECRETS, NoCommitEntry(build=commands.detect_secrets, baseline=copy)),
        ("tests", "pytest", NoCommitEntry(build=functools.partial(pytest_argv, framework=framework))),
        ("tests", "hook-suite", NoCommitEntry(build=functools.partial(hook_suite_argv, framework=framework))),
        ("e2e", "e2e", NoCommitEntry(build=commands.e2e)),
    )


# The check inventory. Each entry: (group, name, argv-or-argv-factory).
# `tests` delegates to run_tests.py so the test invocation has ONE definition (bounded
# local workers, no fail-fast) shared with the pre-push hook and the agent fleet.
# `hook-suite` runs the vendored hooks' own suite (hook_suite_argv); CI must run it.
# `framework-verify` runs the installer engine's `verify --offline` (framework_verify_argv); it reads files only.
# `e2e` is the post-merge end-to-end job; see e2e_argv and the module docstring.
def inventory(
    *, framework: Path, install: NoCommitInstall | None = None
) -> tuple[tuple[str, str, Argv | Callable[[], Argv]], ...]:
    """The check inventory with every framework file under the framework root `framework` (issue #182, design D7):
    each factory that names one is bound to that root; the paths checked stay the working directory's. `install`, the
    no-commit mode's state (issue #180, design D5), gives no_commit_inventory's rows; None gives today's."""
    if install is not None:
        return no_commit_inventory(framework=framework, install=install)
    return (
        ("lint", "ruff-check", ruff_check_argv),
        ("lint", "ruff-format", ruff_format_argv),
        ("lint", "framework-verify", functools.partial(framework_verify_argv, framework=framework)),
        ("types", "mypy", (PY, "-m", "mypy", "src", "--ignore-missing-imports")),
        ("security", "bandit", functools.partial(bandit_argv, framework=framework)),
        ("security", "detect-secrets", detect_secrets_argv),
        ("tests", "pytest", functools.partial(pytest_argv, framework=framework)),
        ("tests", "hook-suite", functools.partial(hook_suite_argv, framework=framework)),
        ("e2e", "e2e", functools.partial(e2e_argv, framework=framework)),
    )


#: The inventory of a working directory whose clone holds no root record: every path as today, relative.
CHECKS: tuple[tuple[str, str, Argv | Callable[[], Argv]], ...] = inventory(framework=UNCONFIGURED_ROOT)

# The default run (no --group) is the PRE-merge pipeline: exactly these groups, in this order.
GROUP_ORDER: tuple[str, ...] = ("lint", "types", "security", "tests")
# Groups that exist, are listed, and run on request, but are NOT in the default run. `e2e`
# is the POST-merge job: it may need a deployed environment, and a pre-merge run must not.
ON_REQUEST_GROUPS: tuple[str, ...] = ("e2e",)
ALL_GROUPS: tuple[str, ...] = (*GROUP_ORDER, *ON_REQUEST_GROUPS)


@dataclass
class Result:
    group: str
    name: str
    command: str
    returncode: int
    seconds: float
    skipped_reason: str = ""

    @property
    def ok(self) -> bool:
        return self.returncode == 0 or bool(self.skipped_reason)


def resolve(spec: Argv | Callable[[], Argv]) -> Argv:
    """An inventory entry is either a fixed argv or a factory that computes one."""
    return spec() if callable(spec) else spec


# Console-script fallback per `python -m <module>` form. Some tools are installed such that
# the module is not importable but the entry-point script is on PATH; treating that as
# "missing" would SKIP the check, and a green pipeline that never ran bandit is worse than a
# red one. Extend this map alongside CHECKS.
CONSOLE_SCRIPTS: dict[str, str] = {
    "ruff": "ruff",
    "mypy": "mypy",
    "bandit": "bandit",
    "detect_secrets.pre_commit_hook": "detect-secrets-hook",
    "pytest": "pytest",
}

#: The package that installs each module of CONSOLE_SCRIPTS, named by a no-commit SKIP reason's `pip install` command
#: (issue #180, design D8). bandit's carries the `toml` extra, without which bandit cannot read `-c pyproject.toml`
#: below Python 3.11.
PIP_PACKAGES: dict[str, str] = {
    "ruff": "ruff",
    "mypy": "mypy",
    "bandit": "bandit[toml]",
    "detect_secrets.pre_commit_hook": "detect-secrets",
    "pytest": "pytest",
}


def importable(module: str) -> bool:
    probe = subprocess.run(  # nosec B603 — this interpreter probing a module name
        [
            PY,
            "-c",
            (f"import importlib.util,sys;sys.exit(0 if importlib.util.find_spec({module.split('.')[0]!r}) else 1)"),
        ],
        capture_output=True,
        check=False,
    )
    return probe.returncode == 0


#: Why a check whose module is missing is skipped, and what the no-commit mode adds to the reason (issue #180, design
#: D8): this interpreter's `pip install` of the package, in double quotes as Part 2.1 of the setup prompt writes one.
MISSING_MODULE_TEMPLATE = "neither `python -m {module}` nor a `{script}` executable is available"
PIP_INSTALL_TEMPLATE = '; install it with: {python} -m pip install "{package}"'


def missing_module_reason(*, module: str, no_commit: bool) -> str:
    """The SKIP reason of a check whose `module` is neither importable nor a console script on PATH; in the no-commit
    mode (`no_commit`) it ends with the `pip install` command for the module's package in PIP_PACKAGES (design D8)."""
    reason = MISSING_MODULE_TEMPLATE.format(module=module, script=CONSOLE_SCRIPTS.get(module, module))
    if not no_commit:
        return reason
    return reason + PIP_INSTALL_TEMPLATE.format(python=PY, package=PIP_PACKAGES.get(module, module))


def runnable(argv: Argv, *, no_commit: bool = False) -> tuple[Argv, str]:
    """Return (argv-to-run, skip-reason). Empty reason means the check will run.

    Prefers `python -m <module>` — that pins the check to THIS interpreter's environment,
    which matters inside a venv. Falls back to the console script before giving up.
    In the no-commit mode (`no_commit`) a missing module's reason names its `pip install` command
    (missing_module_reason).
    """
    if len(argv) >= 3 and argv[1] == "-m":
        module = argv[2]
        if importable(module):
            return argv, ""
        script = shutil.which(CONSOLE_SCRIPTS.get(module, module))
        if script:
            return (script, *argv[3:]), ""
        return argv, missing_module_reason(module=module, no_commit=no_commit)
    if len(argv) >= 2 and argv[1].endswith(".py") and not Path(argv[1]).exists():
        return argv, f"{argv[1]} not found"
    return argv, ""


MAX_COMMAND_CHARS = 300


def readable(argv: Argv) -> str:
    """The command as one line, truncated — a file-list check would otherwise be unreadable
    in the log and would bloat the JSON report CI has to download."""
    line = shlex.join(argv)
    return line if len(line) <= MAX_COMMAND_CHARS else line[:MAX_COMMAND_CHARS] + " ...(truncated)"


LIST_MAX_ARGS = 16


def listed(spec: Argv | Callable[[], Argv]) -> str:
    """One line per check for --list. A file-list check shows its head and a count, not
    every tracked file; every fixed command in the inventory fits and prints whole."""
    argv = resolve(spec)
    if len(argv) <= LIST_MAX_ARGS:
        return shlex.join(argv)
    return f"{shlex.join(argv[:LIST_MAX_ARGS])} ... (+{len(argv) - LIST_MAX_ARGS} more)"


def relay_text(text: str) -> None:
    """Write `text` to this process's stdout in a form its encoding can always take.

    A character the stream's encoding cannot represent becomes its backslash escape instead of a
    UnicodeEncodeError, so a relayed report is shown whole on a cp1252 console as on a UTF-8 one.
    """
    encoding = sys.stdout.encoding or "utf-8"
    shown = text if text.endswith("\n") else text + "\n"
    sys.stdout.write(shown.encode(encoding=encoding, errors="backslashreplace").decode(encoding=encoding))
    sys.stdout.flush()


# The longest command line one command may have, measured as Windows receives it (command_line_chars): a margin
# below the 32,767 characters CreateProcess accepts. MAX_COMMAND_CHARS above is only how much of a command is SHOWN.
MAX_COMMAND_LINE_CHARS = 30_000


def command_line_chars(argv: Sequence[str]) -> int:
    """The length of the command line Windows' CreateProcess receives for `argv`: subprocess joins it this way."""
    return len(subprocess.list2cmdline(seq=argv))


def batches(argv: Argv, fixed: int) -> list[Argv]:
    """Split `argv` into commands within MAX_COMMAND_LINE_CHARS, each its first `fixed` arguments followed by a
    consecutive, non-empty batch of the rest: every argument in exactly one batch, in order. An argv that fits is the
    one command, unchanged. list2cmdline quotes each argument on its own and joins them with one space, so a batch's
    length is summed argument by argument instead of re-measuring the growing command."""
    if command_line_chars(argv=argv) <= MAX_COMMAND_LINE_CHARS:
        return [argv]
    head = argv[:fixed]
    head_chars = command_line_chars(argv=head)
    commands: list[Argv] = []
    batch: list[str] = []
    chars = head_chars
    for item in argv[fixed:]:
        item_chars = command_line_chars(argv=(item,))
        if batch and chars + 1 + item_chars > MAX_COMMAND_LINE_CHARS:
            commands.append((*head, *batch))
            batch = []
            chars = head_chars
        chars += item_chars + (1 if head or batch else 0)
        batch.append(item)
    commands.append((*head, *batch))
    return commands


def invocations(name: str, resolved: Argv, argv: Argv) -> list[Argv]:
    """The commands check `name` runs as: `argv` once, unless the check ends in a file list (FILE_LIST_FIXED_ARGS).

    `argv` is `resolved` after `runnable`, which may have replaced the leading `python -m <module>` by a console
    script; the file list at the end is the same length in both, so the fixed head is everything before it."""
    fixed = FILE_LIST_FIXED_ARGS.get(name)
    if fixed is None:
        return [argv]
    return batches(argv=argv, fixed=len(argv) - (len(resolved) - fixed))


#: The exit code of a command that cannot start, and of a secret scan whose baseline copy fails (design § Error
#: handling).
UNSTARTABLE_EXIT = 127
#: How the detect-secrets hook exits after it rewrote the baseline it was given, having found no new secret (DL-010).
BASELINE_UPDATED_EXIT = 3
BASELINE_COPY_FAILED_TEMPLATE = "cannot copy {source} to {copy}: {reason}"


def invoke(check: str, argv: Argv) -> int:
    """Run one command to completion and return its exit code; a command that cannot start is exit 127."""
    try:
        return subprocess.call(args=list(argv))  # nosec B603 — an argv from the fixed CHECKS inventory
    except OSError as exc:  # tool vanished mid-run, exec failed, ...
        print(f"--- ERROR {check}: {exc}", flush=True)
        return UNSTARTABLE_EXIT


def copy_baseline(*, copy: Path) -> None:
    """Copy the target's .secrets.baseline to `copy` (design D5, DL-010), a stale copy removed first, so a copy that
    fails leaves none to be read as this run's; the OSError of any step propagates."""
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.unlink(missing_ok=True)
    shutil.copyfile(src=Path(SECRETS_BASELINE_NAME), dst=copy)


def run_commands(*, check: str, commands: Sequence[Argv], baseline: Path | None) -> int:
    """Run every command of `check` in order, after a failing one too, and return the first non-zero exit code.

    With `baseline`, the no-commit secret scan's copy (DL-010), the target's .secrets.baseline is copied there first: a
    failed copy is one `--- ERROR` line and UNSTARTABLE_EXIT with no command run, as a command that cannot start
    (design § Error handling). Each command's BASELINE_UPDATED_EXIT then counts as 0 before the first non-zero code is
    kept, so another command's finding still fails the check."""
    if baseline is not None:
        try:
            copy_baseline(copy=baseline)
        except OSError as error:
            reason = BASELINE_COPY_FAILED_TEMPLATE.format(
                source=SECRETS_BASELINE_NAME, copy=baseline.as_posix(), reason=os_reason(error=error)
            )
            print(f"--- ERROR {check}: {reason}", flush=True)
            return UNSTARTABLE_EXIT
    code = 0
    for command in commands:
        command_code = invoke(check=check, argv=command)
        if baseline is not None and command_code == BASELINE_UPDATED_EXIT:
            command_code = 0
        code = code or command_code
    return code


def baseline_of(*, spec: Argv | Callable[[], Argv]) -> Path | None:
    """The baseline copy an inventory entry carries: a NoCommitEntry's `baseline`; None for every other entry."""
    return spec.baseline if isinstance(spec, NoCommitEntry) else None


def run_check(group: str, name: str, spec: Argv | Callable[[], Argv], *, framework: Path = UNCONFIGURED_ROOT) -> Result:
    """Run one check to completion. Never raises — a crashed tool is a failed check.

    A check that runs as several commands (invocations) runs every one, after a failing one too, and its exit code
    is the first non-zero exit code of its commands (run_commands). A relayed report (RELAYED_REPORTS) is the one under
    the framework root `framework`, the root the check's factory names it under. An entry of the no-commit inventory
    (NoCommitEntry, issue #180) names its tool's `pip install` command when it is missing, and a secret scan's entry
    has its baseline copied before its commands, its exit 3 counting as 0."""
    resolved = resolve(spec=spec)
    argv, reason = runnable(argv=resolved, no_commit=isinstance(spec, NoCommitEntry))
    shown = readable(argv)
    if reason:
        print(f"--- SKIP {group}/{name}: {reason}", flush=True)
        return Result(
            group=group,
            name=name,
            command=shown,
            returncode=0,
            seconds=0.0,
            skipped_reason=reason,
        )

    relayed = RELAYED_REPORTS.get(name)
    report = None if relayed is None else framework / relayed
    if report is not None:
        report.parent.mkdir(parents=True, exist_ok=True)
        if report.exists():
            report.unlink()  # a stale report must never be relayed as this run's
    commands = invocations(name=name, resolved=resolved, argv=argv)
    count = f" (as {len(commands)} commands)" if len(commands) > 1 else ""
    print(f"--- RUN  {group}/{name}: {shown}{count}", flush=True)
    started = time.monotonic()
    code = run_commands(check=f"{group}/{name}", commands=commands, baseline=baseline_of(spec=spec))
    elapsed = time.monotonic() - started
    if report is not None and report.exists():
        relay_text(text=report.read_text(encoding="utf-8", errors="replace"))
    print(
        f"--- {'PASS' if code == 0 else 'FAIL'} {group}/{name} ({elapsed:.1f}s, exit {code})",
        flush=True,
    )
    return Result(group=group, name=name, command=shown, returncode=code, seconds=elapsed)


def run_groups(
    groups: list[str], *, checks: tuple[tuple[str, str, Argv | Callable[[], Argv]], ...], framework: Path
) -> list[Result]:
    """Run every check of `checks` in every requested group, its framework files under the framework root
    `framework`. NO early exit — that is the whole point."""
    results: list[Result] = []
    for group in groups:
        for g, name, spec in checks:
            if g == group:
                results.append(run_check(group=g, name=name, spec=spec, framework=framework))
    return results


def list_checks(*, checks: tuple[tuple[str, str, Argv | Callable[[], Argv]], ...]) -> None:
    """--list: every group, and under it each check of `checks` with its command."""
    for group in ALL_GROUPS:
        print(group if group in GROUP_ORDER else f"{group}   (on request only)")
        for g, name, spec in checks:
            if g == group:
                print(f"  {name}: {listed(spec=spec)}")


#: emit_summary's sentence on skipped checks: the committed install's, and the no-commit mode's, which records no
#: dependency in the target and so names this interpreter's environment (issue #180, design D8).
SKIPPED_SENTENCE = (
    "Skipped checks did NOT pass - their tool is missing from this environment. "
    "Install it (and record it in the project's dependency manifest) so the "
    "check is actually enforced."
)
NO_COMMIT_SKIPPED_SENTENCE = (
    "Skipped checks did NOT pass - their tool is missing from this interpreter's environment. "
    "Install it into this interpreter's environment with the `-m pip install` command its SKIP reason names, so the "
    "check is actually enforced: the no-commit mode records no dependency in the target."
)


def emit_summary(results: list[Result], *, no_commit: bool = False) -> int:
    """Print the consolidated verdict. Returns the process exit code. In the no-commit mode (`no_commit`, issue #180,
    design D8) the sentence on skipped checks is NO_COMMIT_SKIPPED_SENTENCE."""
    failed = [r for r in results if not r.ok]
    skipped = [r for r in results if r.skipped_reason]
    passed = [r for r in results if r.ok and not r.skipped_reason]

    print()
    print("=" * 72)
    print(f"CHECK SUMMARY - {len(passed)} passed, {len(failed)} failed, {len(skipped)} skipped")
    print("=" * 72)
    for r in results:
        mark = "SKIP" if r.skipped_reason else ("PASS" if r.ok else "FAIL")
        detail = f"  ({r.skipped_reason})" if r.skipped_reason else f"  exit {r.returncode}"
        print(f"  [{mark}] {r.group}/{r.name}{detail}")

    if failed:
        print()
        print(f"=== FAILED CHECKS ({len(failed)}) ===")
        for r in failed:
            print(f"  {r.group}/{r.name}: exit {r.returncode}")
            print(f"    {r.command}")
        print()
        print(
            "Fix ALL of the above in ONE pass before pushing again. Each additional CI "
            "run to discover the next failure is a run that did not need to happen."
        )
    if skipped:
        print()
        print(NO_COMMIT_SKIPPED_SENTENCE if no_commit else SKIPPED_SENTENCE)

    return 1 if failed else 0


def write_reports(results: list[Result], reports_dir: Path) -> None:
    """One JSON per group, so a CI report job can merge results from parallel jobs."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    by_group: dict[str, list[Result]] = {}
    for r in results:
        by_group.setdefault(r.group, []).append(r)
    for group, group_results in by_group.items():
        path = reports_dir / f"checks-{group}.json"
        path.write_text(
            json.dumps([asdict(r) for r in group_results], indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"run_checks: wrote {path}", flush=True)


def summarize_from(reports_dir: Path) -> int:
    """Merge every checks-*.json under reports_dir into one verdict.

    This is the final CI job. It runs with `when: always` / `if: always()` so it sees the
    results of every parallel check job, including the ones that failed, and it is the job
    whose exit code fails the pipeline.
    """
    files = sorted(reports_dir.glob("checks-*.json"))
    if not files:
        print(
            f"run_checks: no checks-*.json under {reports_dir} - no check job produced a "
            f"report, which is itself a failure (did the jobs run?)"
        )
        return 1
    results: list[Result] = []
    for path in files:
        for raw in json.loads(path.read_text(encoding="utf-8")):
            results.append(Result(**raw))
    print(f"run_checks: merged {len(results)} check results from {len(files)} report file(s)")
    return emit_summary(results)


def log_refusal(*, details: Sequence[str]) -> None:
    """Each line of a refusal's `details` on standard error, through `logger`."""
    for detail in details:
        logger.error("run_checks: %s", detail)


def main(argv: list[str] | None = None) -> int:
    """List, run or summarize the checks. The framework root is resolved once, after the arguments parse and before
    any check is listed or started (issue #182, design D3 and D7): a root record that names no usable root is refused
    with its message on standard error and EXIT_ROOT_REFUSED, and nothing runs or is written. The install mode is read
    once next, through `install_state` (issue #180, design D1): a state that refuses the run is refused with each of its
    details on standard error and EXIT_MODE_REFUSED, before anything is listed, summarized or run; a no-commit install
    goes to `inventory`, and its run's summary takes the no-commit sentence on skipped checks; the committed install
    without a root record keeps CHECKS."""
    parser = argparse.ArgumentParser(
        description="Run every project check, report every failure, fail once at the end.",
    )
    parser.add_argument(
        "--group",
        action="append",
        default=[],
        choices=ALL_GROUPS,
        help="run only this group (repeatable). Default: every pre-merge group "
        f"({', '.join(GROUP_ORDER)}); {', '.join(ON_REQUEST_GROUPS)} runs on request only.",
    )
    parser.add_argument(
        "--reports-dir",
        type=Path,
        default=None,
        help="where per-group JSON reports are written (default: reports/ of the framework root, the working "
        "directory unless its root record names another)",
    )
    parser.add_argument(
        "--summary-from",
        type=Path,
        default=None,
        metavar="DIR",
        help="merge existing per-group reports in DIR and emit the final "
        "verdict; runs no checks (this is CI's report job)",
    )
    parser.add_argument("--list", action="store_true", help="list groups and commands, then exit")
    args = parser.parse_args(argv)
    start = Path.cwd()
    try:
        roots = framework_settings.framework_roots(start=start, default=UNCONFIGURED_ROOT)
    except framework_settings.FrameworkRootError as error:
        log_refusal(details=error.details)
        return EXIT_ROOT_REFUSED
    try:
        install = install_state(root=start)
    except InstallStateError as error:
        log_refusal(details=error.details)
        return EXIT_MODE_REFUSED
    if roots.record is None and install is None:
        checks = CHECKS
    else:
        checks = inventory(framework=roots.framework, install=install)

    if args.list:
        list_checks(checks=checks)
        return 0

    if args.summary_from is not None:
        return summarize_from(reports_dir=args.summary_from)

    groups = args.group or list(GROUP_ORDER)
    results = run_groups(groups=groups, checks=checks, framework=roots.framework)
    reports_dir = roots.framework / REPORTS_DIR if args.reports_dir is None else args.reports_dir
    write_reports(results=results, reports_dir=reports_dir)
    return emit_summary(results=results, no_commit=install is not None)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
