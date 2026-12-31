#!/usr/bin/env python
"""Run this project's tests. The ONE definition of how tests are invoked.

WHY THIS EXISTS
    Two measured failure modes, both caused by the test command being written out by hand
    at every call site:

    1. RESOURCE EXHAUSTION. `pytest -n auto` takes one worker per vCPU. That is correct on
       a CI runner and wrong on a developer machine, and catastrophically wrong when
       several per-issue git worktrees run suites at the same time: the host becomes
       unusable and the agent process is killed mid-run. Local runs therefore get a
       BOUNDED worker count, derived once, here.
    2. FAIL-FAST HIDING FAILURES. `-x` / `--maxfail` stop at the first failure, so one run
       reports one problem. A worker then fixes it, re-runs, finds the next, and burns a
       whole cycle per failure. This script REFUSES those flags (see NO_FAILFAST_FLAGS) so
       the prohibition is mechanical rather than a request, and adds
       `--continue-on-collection-errors` so a broken import in one module cannot suppress
       the rest of the suite.
    3. UNBOUNDED CONCURRENCY ACROSS SESSIONS. The worker bound is per process. Eight suites
       from eight sessions and worktrees, each bounded, jointly saturated an 8-vCPU host
       (measured 2026-10-01). Any run wider than named test FILES therefore holds one of the
       host-wide slots of scripts/suite_semaphore.py (`max(1, cores // 4)` slots per user,
       shared by every project and session) and WAITS for one rather than starting another
       suite; run it as a background task while you do independent work, and collect it with
       ONE bounded foreground wait (`python .claude/hooks/wait_for.py --file <log> --line
       <summary regex> --timeout-seconds 540`), never by ending the turn.

    Because every caller — the pre-push hook, the CI test job, the agent fleet, the
    `.pre-commit-config.yaml` manual-stage hook — goes through this script, the local run
    and the CI run cannot drift apart.

WHERE TESTS RUN (the project's contract; see docs/ and the CI-owns-the-test-suite rule)
    pre-commit hook : lint + security only. NEVER tests.
    pre-push hook   : type-check; the full suite ONLY while a CI-outage marker is declared.
    CI              : the authoritative full run, every check, no fail-fast.
    here, locally   : the AFFECTED tests, while you work.

USAGE
    python scripts/run_tests.py                          # whole suite, bounded workers
    python scripts/run_tests.py test/test_thing.py       # the affected tests only
    python scripts/run_tests.py -k "invoke_grant"        # ditto, by expression (a selector collects the
                                                         #   whole tree, so it takes a suite slot)
    python scripts/run_tests.py test/api/                # a directory: holds a host-wide suite slot
    python scripts/run_tests.py --workers auto           # CI only: one worker per vCPU
    python scripts/run_tests.py --workers 1              # sequential (flaky shared state)
    python scripts/run_tests.py --coverage               # add the coverage gate
    python scripts/run_tests.py --junit reports/junit.xml
    python scripts/run_tests.py --print-command          # show the argv, run nothing

THE NO-COMMIT MODE (issue #180)
    `main` reads the install mode once, through scripts/install_mode.py beside this script, after the fail-fast
    refusal and before pytest is probed or the command printed. In the no-commit mode the command adds one
    `--ignore=<path>` per hidden path (`install_mode.hidden_paths`) before the caller's arguments, so pytest does not
    collect the hidden install, though a path named on the command line is still collected; it adds no coverage
    option, `--coverage` writing one warning to standard error, so the target's own pytest configuration decides
    coverage; and a missing pytest names `<this interpreter> -m pip install pytest`. No install_mode.py beside this
    script, a `committed` record, no record, and a directory git names no clone for (with one warning naming why) are
    the committed install, whose command is the one above. A mode record or an exclude file that cannot be read, or an
    install_mode.py whose import fails, ends the run with exit 1 and the reason on standard error before pytest starts.

MIGRATION NOTE: if this project is not pytest-based, replace build_command() with the
project's runner and keep the contract: bounded local parallelism, no fail-fast, complete
failure list. Everything else in this file is runner-agnostic.
"""

from __future__ import annotations

import argparse
import importlib
import logging
import os
import subprocess  # nosec B404  # pytest with this script's own argv, never a shell
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Optional

if str(Path(__file__).resolve().parent) not in sys.path:
    # Run as `python scripts/run_tests.py`, the interpreter already put this directory first; loaded by path
    # (`importlib.util.spec_from_file_location`), it did not. Either way the scripts beside this one import, as
    # run_checks.py imports framework_settings.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

SLOT_IMPORT_ERROR = ""
suite_slot: Optional[Callable[..., Any]]
try:
    from suite_semaphore import suite_slot  # installed beside this script (src/payload/scripts/suite_semaphore.py)
except ImportError as exc:  # missing, or present but failing to import: run unbounded, and say exactly why
    suite_slot = None
    SLOT_IMPORT_ERROR = f"{type(exc).__name__}: {exc}"

# Left unconfigured: the logging module's last-resort handler writes a warning bare to standard error, so the
# standard output of --print-command stays the argv alone.
LOGGER_NAME = "run_tests"
logger = logging.getLogger(LOGGER_NAME)

# Local parallelism ceiling. A quarter of the cores leaves the machine usable, and capping
# at MAX_LOCAL_WORKERS keeps a 64-core host from spawning 16 pytest processes per worktree.
MAX_LOCAL_WORKERS = 4
CORES_PER_WORKER = 4

# Flags that would stop the run early. Rejected outright — the whole point of a run is the
# COMPLETE failure list, and a partial list costs another full cycle to discover the rest.
NO_FAILFAST_FLAGS: tuple[str, ...] = (
    "-x",
    "--exitfirst",
    "--maxfail",
    "--stepwise",
    "--sw",
)

# Reporting flags applied to every run. `-ra` lists every non-passing outcome in a summary
# block at the end, which is what makes "fix them all in one pass" possible.
REPORT_ARGS: tuple[str, ...] = (
    "-ra",
    "--tb=short",
    "--continue-on-collection-errors",
)

COVERAGE_SOURCE = "src"
COVERAGE_THRESHOLD = 80

# The install mode (issue #180, design D1, D6, D8, Error handling).
INSTALL_MODE_MODULE = "install_mode"
IGNORE_OPTION_PREFIX = "--ignore="
LINE_END = "\n"
MESSAGE_PREFIX = "run_tests: "
NOT_READ_TEMPLATE = MESSAGE_PREFIX + "the install mode was not read (%s); running as the committed install"
COVERAGE_NOTE = (
    f"{MESSAGE_PREFIX}the no-commit mode adds no coverage option; "
    "the target's own pytest configuration decides coverage"
)
IMPORT_FAILED_TEMPLATE = "the install mode cannot be read: importing {module} raised {kind}: {error}"


class InstallStateError(Exception):
    """An install mode state this script refuses to run on (issue #180, design § Error handling).

    ``details`` holds one line per problem found (the message itself when there is one problem), as
    ``framework_settings.SettingsError`` holds them; ``main`` passes them to ``sys.exit`` one per line."""

    def __init__(self, message: str, details: Sequence[str] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: tuple[str, ...] = tuple(details) if details else (message,)


@dataclass(frozen=True)
class NoCommitInstall:
    """The no-commit install of the root a run starts in (issue #180, design D1): ``hidden``, the paths the mode
    hides from the target clone, which the pytest command ignores (design D6)."""

    hidden: tuple[str, ...]


def install_mode_module() -> ModuleType | None:
    """Step 1 of design D1: the ``install_mode`` beside this script, imported when this is called; None where there is
    none (an install older than #177 has no mode script). Any other failure of the import, a ``ModuleNotFoundError``
    naming another module included, raises ``InstallStateError`` carrying the import error's text."""
    try:
        return importlib.import_module(name=INSTALL_MODE_MODULE)
    except ModuleNotFoundError as error:
        if error.name == INSTALL_MODE_MODULE:
            return None
        failure: Exception = error
    except Exception as error:  # the import ran install_mode's own code: whatever it raised refuses the run
        failure = error
    raise InstallStateError(
        message=IMPORT_FAILED_TEMPLATE.format(module=INSTALL_MODE_MODULE, kind=type(failure).__name__, error=failure)
    )


def install_state(*, root: Path) -> NoCommitInstall | None:
    """The install mode of ``root`` (issue #180, design D1): None for the committed install, else the no-commit
    install and its hidden paths.

    No ``install_mode`` beside this script, a ``committed`` or ``not-installed`` state, and a directory git names no
    clone for (one warning through ``logger``, naming why) are the committed install. A failed import of
    ``install_mode`` and its ``InstallModeError`` (a malformed record, an unreadable exclude file) raise
    ``InstallStateError`` (design § Error handling)."""
    install_mode = install_mode_module()
    if install_mode is None:
        return None
    try:
        clone = install_mode.Clone.at(root=root)
    except install_mode.NotAGitRepositoryError as error:
        logger.warning(NOT_READ_TEMPLATE, error.message)
        return None
    try:
        if install_mode.read_mode(clone=clone) != install_mode.MODE_NO_COMMIT:
            return None
        return NoCommitInstall(hidden=tuple(install_mode.hidden_paths(clone=clone)))
    except install_mode.InstallModeError as error:
        raise InstallStateError(message=error.message, details=error.details) from None


def install_state_or_exit(*, root: Path) -> NoCommitInstall | None:
    """``install_state``, its refusal ending the run through ``sys.exit`` with each of its ``details`` on a line of its
    own, as ``require_pytest`` exits with a string (exit 1, the text on standard error)."""
    try:
        return install_state(root=root)
    except InstallStateError as error:
        sys.exit(LINE_END.join(f"{MESSAGE_PREFIX}{detail}" for detail in error.details))


def local_workers(cpu_count: int | None = None) -> int:
    """The bounded local worker count: min(MAX, cores // CORES_PER_WORKER), floor 1."""
    cores = cpu_count if cpu_count is not None else (os.cpu_count() or 1)
    return max(1, min(MAX_LOCAL_WORKERS, cores // CORES_PER_WORKER))


def reject_failfast(extra: list[str]) -> None:
    """Refuse a caller-supplied fail-fast flag, naming the cost of it."""
    for arg in extra:
        head = arg.split("=", 1)[0]
        if head in NO_FAILFAST_FLAGS:
            sys.exit(
                f"run_tests: '{arg}' is refused. A test run must report EVERY failure in "
                f"one pass - stopping at the first one means another full cycle to find "
                f"the next. Remove it and fix all reported failures together."
            )


def require_pytest(*, no_commit: bool = False) -> None:
    """Fail with an actionable message when the runner itself is missing.

    Worth its own check: a bare `No module named pytest` reaching a caller like the
    pre-push hook reads as "the suite is red", which sends someone hunting for a test
    failure that does not exist. The real cause is an unbuilt or wrong venv.
    In the no-commit mode (`no_commit`, issue #180, design D8) the message names this interpreter's
    `-m pip install pytest`, since that mode records no dependency in the target.
    """
    try:
        import pytest  # noqa: F401  (probe only)
    except ImportError:
        sys.exit(missing_pytest_message(no_commit=no_commit))


def missing_pytest_message(*, no_commit: bool) -> str:
    """The text `require_pytest` exits with: the committed install's venv rebuild, or in the no-commit mode the
    `pip install` of pytest into this interpreter's environment (design D8)."""
    if no_commit:
        remedy = (
            f"Install it into this interpreter's environment:\n  {sys.executable} -m pip install pytest\nand re-run."
        )
    else:
        remedy = "Fix the venv:\n  python -m venv venv && pip install -e '.[dev]'\nand re-run from inside it."
    return (
        "run_tests: pytest is not installed in this environment "
        f"({sys.executable}).\n"
        f"This is an environment problem, NOT a failing test. {remedy}"
    )


def has_xdist() -> bool:
    """True when pytest-xdist is importable, so -n is a valid flag."""
    try:
        import xdist  # noqa: F401  (probe only)
    except ImportError:
        return False
    return True


def needs_slot(extra: list[str]) -> bool:
    """True for a run wider than named test FILES: no target, a directory target, or selectors only.

    Paired tests — `run_tests.py test/test_thing.py` — are seconds long and are what TDD runs most, so
    a run whose every target is an existing file skips the host-wide slot. Anything that can collect a
    whole tree takes one.
    """
    targets = [Path(arg.split("::", 1)[0]) for arg in extra if not arg.startswith("-")]
    existing = [path for path in targets if path.exists()]
    if not existing:
        return True
    return any(path.is_dir() for path in existing)


def build_command(
    *,
    workers: str,
    coverage: bool,
    junit: str | None,
    extra: list[str],
    hidden: tuple[str, ...] | None = None,
) -> list[str]:
    """Assemble the pytest argv. Named parameters per the project's coding standards.

    `hidden` None builds the committed install's argv. A tuple, the no-commit mode's hidden paths (issue #180, design
    D6), keeps the reporting options, the workers and `--junitxml`, adds no coverage option for `coverage`, and adds
    one `--ignore=<path>` per hidden path, in order, before `extra`.
    """
    cmd = [sys.executable, "-m", "pytest", *REPORT_ARGS]

    if workers == "auto":
        resolved = "auto"
    else:
        resolved = str(local_workers()) if workers == "local" else workers
    if resolved not in ("1", "0") and has_xdist():
        cmd += ["-n", resolved]

    if coverage and hidden is None:
        cmd += [
            f"--cov={COVERAGE_SOURCE}",
            "--cov-report=term-missing",
            f"--cov-fail-under={COVERAGE_THRESHOLD}",
        ]
    if junit:
        Path(junit).parent.mkdir(parents=True, exist_ok=True)
        cmd += [f"--junitxml={junit}"]
    if hidden is not None:
        cmd += [f"{IGNORE_OPTION_PREFIX}{path}" for path in hidden]

    return cmd + extra


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the project's tests with bounded parallelism and no fail-fast.",
        epilog="Unrecognized arguments are passed to pytest (paths, -k, -m, ...).",
    )
    parser.add_argument(
        "--workers",
        default="local",
        help=f"'local' (default: min({MAX_LOCAL_WORKERS}, cores//{CORES_PER_WORKER}), "
        "floor 1), 'auto' (CI only: one per vCPU), or an integer. 1 disables xdist.",
    )
    parser.add_argument(
        "--coverage",
        action="store_true",
        help=f"add --cov={COVERAGE_SOURCE} and the --cov-fail-under={COVERAGE_THRESHOLD} gate",
    )
    parser.add_argument(
        "--junit",
        default=None,
        metavar="PATH",
        help="also write a JUnit XML report (CI reads this to list every failing test, not just the first)",
    )
    parser.add_argument(
        "--print-command",
        action="store_true",
        help="print the argv that would run, then exit 0",
    )
    args, extra = parser.parse_known_args(argv)

    reject_failfast(extra)
    install = install_state_or_exit(root=Path.cwd())
    if not args.print_command:
        require_pytest(no_commit=install is not None)
    if install is not None and args.coverage:
        logger.warning(COVERAGE_NOTE)

    cmd = build_command(
        workers=args.workers,
        coverage=args.coverage,
        junit=args.junit,
        extra=extra,
        hidden=None if install is None else install.hidden,
    )

    if args.print_command:
        print(" ".join(cmd))
        return 0

    print(f"run_tests: {' '.join(cmd)}", flush=True)
    if not needs_slot(extra):
        return subprocess.call(cmd)  # nosec B603  # pytest with this script's own argv, no shell
    if suite_slot is None:
        print(
            f"run_tests: WARNING - the host-wide suite cap is NOT held for this run: importing "
            f"scripts/suite_semaphore.py failed ({SLOT_IMPORT_ERROR}). Concurrent suites on this machine are "
            "unbounded until it imports; install or repair src/payload/scripts/suite_semaphore.py beside this "
            "script.",
            file=sys.stderr,
            flush=True,
        )
        return subprocess.call(cmd)  # nosec B603  # as above
    with suite_slot(label=f"run_tests {' '.join(extra) or '(whole suite)'}"):
        return subprocess.call(cmd)  # nosec B603  # as above


if __name__ == "__main__":
    sys.exit(main())
