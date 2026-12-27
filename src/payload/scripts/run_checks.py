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

EXIT CODES
    0 = every check that ran passed.   1 = at least one failed (see the summary block).

MIGRATION NOTE: CHECKS below is the project's check inventory. Add project-specific checks
(a schema validator, a CDK synth, a docs build) as new entries — never as an extra command
appended to a CI step, or the fail-fast problem comes straight back.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess  # nosec B404 — runs git and this interpreter with fixed argv lists, never a shell
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

PY = sys.executable

Argv = tuple[str, ...]


def tracked_files() -> list[str]:
    """Every git-tracked file, for checks that need an explicit file list."""
    # git ls-files: a fixed argv, no shell.
    out = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=False)  # nosec B603 B607
    return [line for line in out.stdout.splitlines() if line.strip()]


#: What follows the interpreter in every detect-secrets command, before the files it scans.
DETECT_SECRETS_ARGS: tuple[str, ...] = ("-m", "detect_secrets.pre_commit_hook", "--baseline", ".secrets.baseline")


def detect_secrets_argv() -> Argv:
    """The secret scan, as a GATE rather than a baseline refresh.

    `detect-secrets scan --baseline X` UPDATES X in place and exits 0, so using it in CI
    would report success while writing the new secret into the baseline. The pre-commit
    hook entry point (`detect_secrets.pre_commit_hook`) is the one that exits non-zero on a
    finding absent from the baseline, and it wants an explicit file list.
    """
    return (PY, *DETECT_SECRETS_ARGS, *tracked_files())


def tests_argv() -> Argv:
    """One worker per vCPU on a CI runner; bounded local workers everywhere else.

    GitHub Actions and GitLab CI both export CI=true. Any local run — /run-ci or a
    declared CI outage — gets run_tests.py's bounded default, never `pytest -n auto`:
    the unbounded count is what made the host unusable when several worktrees ran
    suites concurrently (ci-owns-the-test-suite).
    """
    return (
        PY,
        "scripts/run_tests.py",
        "--workers",
        "auto" if os.environ.get("CI") else "local",
        "--coverage",
        "--junit",
        "reports/junit.xml",
    )


E2E_DIR = Path("test") / "e2e"
E2E_ABSENT_MESSAGE = (
    "e2e: no end-to-end checks declared (test/e2e/ absent) — declare them there, "
    "or point this entry at the project's end-to-end script"
)


def e2e_argv() -> Argv:
    """The end-to-end check: the tests under test/e2e/, through run_tests.py like every suite.

    `-o addopts=` drops pyproject's pytest addopts (coverage gate, unit-test paths), which do
    not apply to an end-to-end run. When the project declares no test/e2e/ the group must
    still PASS — a project without end-to-end checks is a fact, not a failure, and a SKIP here
    would read as "tool missing" in the summary — so the command is one that prints why
    nothing ran and exits 0.
    """
    if E2E_DIR.is_dir():
        return (PY, "scripts/run_tests.py", "test/e2e", "-o", "addopts=")
    return (PY, "-c", f"print({E2E_ABSENT_MESSAGE!r})")


HOOK_TESTS_DIR = Path(".claude") / "hooks" / "tests"
HOOK_SUITE_ABSENT_MESSAGE = "hook-suite: no vendored hook suite (.claude/hooks/tests absent) — nothing to run"


def hook_suite_argv() -> Argv:
    """The vendored hooks' own test suite: CI must run it with the project's tests.

    `.claude/hooks/` is excluded from the project's ruff hooks and lives outside `test/`,
    so without this entry nothing in the pipeline would exercise it. `-o addopts=` drops
    pyproject's pytest addopts (coverage gate, unit-test paths), which belong to the
    PROJECT suite; `-p no:cacheprovider` keeps pytest from writing a cache under
    .claude/hooks/. A project without vendored hooks PASSES with a note, like e2e without
    test/e2e/.
    """
    if HOOK_TESTS_DIR.is_dir():
        return (
            PY,
            "-m",
            "pytest",
            ".claude/hooks/tests",
            "-q",
            "-o",
            "addopts=",
            "-p",
            "no:cacheprovider",
        )
    return (PY, "-c", f"print({HOOK_SUITE_ABSENT_MESSAGE!r})")


#: The lock the installer engine writes, and the engine's entry script, relative to the project root.
FRAMEWORK_LOCK = Path("config") / "framework-lock.json"
FRAMEWORK_ENGINE = Path("scripts") / "framework_install.py"
FRAMEWORK_VERIFY_ARGS: tuple[str, ...] = ("verify", "--offline")
#: How framework-verify exits when the project has the lock but not the engine that reads it.
FRAMEWORK_ENGINE_ABSENT_EXIT = 1
# Both messages are ASCII: the child prints them on whatever encoding the console has, and a character it could not
# encode would turn the passing note into a failed check.
FRAMEWORK_LOCK_ABSENT_MESSAGE = (
    f"framework-verify: no framework lock ({FRAMEWORK_LOCK.as_posix()} absent) - "
    "no engine-installed framework files to verify"
)
FRAMEWORK_ENGINE_ABSENT_MESSAGE = (
    f"framework-verify: {FRAMEWORK_LOCK.as_posix()} exists but {FRAMEWORK_ENGINE.as_posix()} is absent - "
    "the engine that verifies the locked framework files is missing"
)


def framework_verify_argv() -> Argv:
    """The installer engine's offline verify of the framework files its lock records (design D13).

    A project without the lock PASSES with a note, like e2e without test/e2e/: it has nothing the engine installed,
    and the engine is not started. A project with the lock but without the engine FAILS with the reason, because
    `runnable` would SKIP a missing `.py` and a skipped check would let drift through unseen. Otherwise the engine
    runs, and its exit status is the check's.
    """
    if not FRAMEWORK_LOCK.is_file():
        return (PY, "-c", f"print({FRAMEWORK_LOCK_ABSENT_MESSAGE!r})")
    if not FRAMEWORK_ENGINE.is_file():
        return (
            PY,
            "-c",
            f"import sys; print({FRAMEWORK_ENGINE_ABSENT_MESSAGE!r}); sys.exit({FRAMEWORK_ENGINE_ABSENT_EXIT})",
        )
    return (PY, FRAMEWORK_ENGINE.as_posix(), *FRAMEWORK_VERIFY_ARGS)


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


BANDIT_REPORT = Path("reports") / "bandit.txt"


def bandit_argv() -> Argv:
    """bandit with the project's `[tool.bandit]` config — the `-c pyproject.toml` the pre-commit bandit hook
    passes too, so CI and the commit hook judge alike. Without it bandit ignored the configured skips and
    excluded directories, and flagged every `assert` of a test directory under `src/`. The `txt` report goes to
    BANDIT_REPORT, a file bandit opens as UTF-8, and run_check relays it: written to a cp1252 stdout, a report
    character cp1252 cannot encode crashed bandit's formatter and the check failed with no finding shown."""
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
        BANDIT_REPORT.as_posix(),
    )


# Checks whose tool writes its report to a file rather than to the inherited stdout, by check name. run_check
# prepares the file before the command and relays its text to its own stdout afterwards (see bandit_argv).
RELAYED_REPORTS: dict[str, Path] = {"bandit": BANDIT_REPORT}

# Checks whose argv ends in a file list, by check name: how many leading arguments every command repeats before its
# batch of files. run_check runs such a check as several commands when one would not fit (see batches).
FILE_LIST_FIXED_ARGS: dict[str, int] = {"detect-secrets": 1 + len(DETECT_SECRETS_ARGS)}


# The check inventory. Each entry: (group, name, argv-or-argv-factory).
# `tests` delegates to run_tests.py so the test invocation has ONE definition (bounded
# local workers, no fail-fast) shared with the pre-push hook and the agent fleet.
# `hook-suite` runs the vendored hooks' own suite (hook_suite_argv); CI must run it.
# `framework-verify` runs the installer engine's `verify --offline` (framework_verify_argv); it reads files only.
# `e2e` is the post-merge end-to-end job; see e2e_argv and the module docstring.
CHECKS: tuple[tuple[str, str, Argv | Callable[[], Argv]], ...] = (
    ("lint", "ruff-check", ruff_check_argv),
    ("lint", "ruff-format", ruff_format_argv),
    ("lint", "framework-verify", framework_verify_argv),
    ("types", "mypy", (PY, "-m", "mypy", "src", "--ignore-missing-imports")),
    ("security", "bandit", bandit_argv),
    ("security", "detect-secrets", detect_secrets_argv),
    (
        "tests",
        "pytest",
        (
            PY,
            "scripts/run_tests.py",
            "--workers",
            "auto",
            "--coverage",
            "--junit",
            "reports/junit.xml",
        ),
    ),
    ("tests", "hook-suite", hook_suite_argv),
    ("e2e", "e2e", e2e_argv),
)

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


def runnable(argv: Argv) -> tuple[Argv, str]:
    """Return (argv-to-run, skip-reason). Empty reason means the check will run.

    Prefers `python -m <module>` — that pins the check to THIS interpreter's environment,
    which matters inside a venv. Falls back to the console script before giving up.
    """
    if len(argv) >= 3 and argv[1] == "-m":
        module = argv[2]
        if importable(module):
            return argv, ""
        script = shutil.which(CONSOLE_SCRIPTS.get(module, module))
        if script:
            return (script, *argv[3:]), ""
        return argv, (
            f"neither `python -m {module}` nor a `{CONSOLE_SCRIPTS.get(module, module)}` executable is available"
        )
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


def invoke(check: str, argv: Argv) -> int:
    """Run one command to completion and return its exit code; a command that cannot start is exit 127."""
    try:
        return subprocess.call(args=list(argv))  # nosec B603 — an argv from the fixed CHECKS inventory
    except OSError as exc:  # tool vanished mid-run, exec failed, ...
        print(f"--- ERROR {check}: {exc}", flush=True)
        return 127


def run_check(group: str, name: str, spec: Argv | Callable[[], Argv]) -> Result:
    """Run one check to completion. Never raises — a crashed tool is a failed check.

    A check that runs as several commands (invocations) runs every one, after a failing one too, and its exit code
    is the first non-zero exit code of its commands."""
    resolved = resolve(spec=spec)
    argv, reason = runnable(argv=resolved)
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

    report = RELAYED_REPORTS.get(name)
    if report is not None:
        report.parent.mkdir(parents=True, exist_ok=True)
        if report.exists():
            report.unlink()  # a stale report must never be relayed as this run's
    commands = invocations(name=name, resolved=resolved, argv=argv)
    count = f" (as {len(commands)} commands)" if len(commands) > 1 else ""
    print(f"--- RUN  {group}/{name}: {shown}{count}", flush=True)
    started = time.monotonic()
    code = 0
    for command in commands:
        command_code = invoke(check=f"{group}/{name}", argv=command)
        code = code or command_code
    elapsed = time.monotonic() - started
    if report is not None and report.exists():
        relay_text(text=report.read_text(encoding="utf-8", errors="replace"))
    print(
        f"--- {'PASS' if code == 0 else 'FAIL'} {group}/{name} ({elapsed:.1f}s, exit {code})",
        flush=True,
    )
    return Result(group=group, name=name, command=shown, returncode=code, seconds=elapsed)


def run_groups(groups: list[str]) -> list[Result]:
    """Run every check in every requested group. NO early exit — that is the whole point."""
    results: list[Result] = []
    for group in groups:
        for g, name, spec in CHECKS:
            if g == group:
                results.append(run_check(g, name, spec))
    return results


def emit_summary(results: list[Result]) -> int:
    """Print the consolidated verdict. Returns the process exit code."""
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
        print(
            "Skipped checks did NOT pass - their tool is missing from this environment. "
            "Install it (and record it in the project's dependency manifest) so the "
            "check is actually enforced."
        )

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


def main(argv: list[str] | None = None) -> int:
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
        default=Path("reports"),
        help="where per-group JSON reports are written (default: reports/)",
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

    if args.list:
        for group in ALL_GROUPS:
            print(group if group in GROUP_ORDER else f"{group}   (on request only)")
            for g, name, spec in CHECKS:
                if g == group:
                    print(f"  {name}: {listed(spec)}")
        return 0

    if args.summary_from is not None:
        return summarize_from(args.summary_from)

    groups = args.group or list(GROUP_ORDER)
    results = run_groups(groups)
    write_reports(results, args.reports_dir)
    return emit_summary(results)


if __name__ == "__main__":
    sys.exit(main())
