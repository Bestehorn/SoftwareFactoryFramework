"""Tests for scripts/run_checks.py — the security/bandit check, whatever the encoding of run_checks' stdout.

Installed from ``src/payload/test/test_run_checks.py`` to ``test/test_run_checks.py``.

What is proven: the ``security/bandit`` check lists every bandit finding and keeps bandit's verdict when
run_checks' stdout is cp1252 and bandit's report holds a character cp1252 cannot encode (U+274C), with no
``Traceback`` and no ``UnicodeEncodeError`` (AC-1, AC-2, AC-4); a clean project passes on a cp1252 and on a
UTF-8 stdout (AC-3); a UTF-8 stdout still lists the findings and fails on them (UB-3); ``bandit_argv`` still runs
bandit as ``python -m bandit`` with the console-script fallback of ``runnable`` keeping every other argument
(UB-1), and passes ``-c pyproject.toml`` exactly when that file exists (UB-2); a stale report is deleted before the
check runs and never relayed, and ``--list`` prints the bandit command whole (the change's own behaviour).

Also proven: a file-list check whose command line would exceed ``MAX_COMMAND_LINE_CHARS`` (the Windows command line
cap is 32,767 characters; one detect-secrets invocation over every tracked file crossed it with ``[WinError 206]``)
runs as several invocations, each repeating the fixed leading arguments before a consecutive, non-empty batch of the
files, every file in exactly one batch and in order, each command line within the bound; the check fails with the
first non-zero exit code of its batches and still runs every batch; it prints one ``--- RUN`` and one ``--- PASS`` or
``--- FAIL`` line; and every check whose command fits runs exactly once with its argv unchanged. When ``runnable``
falls back to the ``detect-secrets-hook`` console script, every batch starts with that script and ``--baseline
.secrets.baseline``, with no interpreter and no ``-m``. A command that cannot start (``subprocess.call`` raising
``OSError``) fails its check with exit 127, one ``--- ERROR`` line and a ``--- FAIL ... exit 127`` line, whether the
check runs as one command or in batches. These tests run no process: ``subprocess.call`` is a recorder, ``importable``,
``tracked_files`` and, for the fallback, ``shutil.which`` are faked, and a ``subprocess.run`` fails the test. A command
line is measured as ``subprocess.list2cmdline`` joins it, which is what Windows receives.

Also proven (the installer engine's project check, design D13): ``framework-verify`` is a ``lint`` check of
``CHECKS``, ``lint`` is a default group, and in a project with a lock and the engine the check runs
``scripts/framework_install.py verify --offline`` (AC-8.1). Run through ``run_check`` in a child interpreter inside a
scratch project, with a stub engine that answers ``verify --offline`` only: the drift exit fails the check and its
output names the drifted path; a ``left to merge`` report with exit 0 passes it; a project without a lock passes with
a note naming the lock, whether or not the engine is there; and a lock without the engine fails it, never a SKIP
(AC-8.2).

Also proven (issue #182, a configurable framework root; its design D3, D7 and D8): run in-process through ``isolate``
from a checkout whose root record names a usable framework root, ``main`` names the framework's files by the root's
absolute ``/`` paths, in ``--list`` and in every command it starts: ``scripts/run_tests.py`` (the pytest row and the
e2e check), ``reports/`` (``junit.xml``, the bandit report and the per-group JSON reports), the hook tests, the
installer lock and the engine (AC-2.1); the lint and bandit paths, the e2e tests, ``pyproject.toml``,
``.secrets.baseline``, the tracked files and every command's working directory stay the checkout's (AC-2.2); and
``main`` calls ``framework_settings.framework_roots`` once, a counting stand-in that ``isolate`` installs only after
asserting that run_checks has the accessor and the accessor the function (AC-4.2). A record naming a missing directory
exits 2 before any check starts, its message naming the record and that directory (AC-3.1). A checkout without a
record lists today's relative text, ``-o reports/bandit.txt`` included (UB-1). The checkout is a ``.git`` directory as
that design's D1 reads it, and the record is written in D1's ``json.dumps`` form; no git runs. ``isolate`` restores
every module global when a test ends, so a ``main`` that rebinds one leaks into no other test.

Also proven (issue #180, the no-commit checks; its design D1 and § Error handling): ``main`` reads the install mode
once, through ``install_mode.read_mode``, before it prints, lists, summarizes or starts anything, under ``--list``,
``--summary-from`` and a run, with no record and with a ``no-commit`` one (AC-6.1); a malformed mode record, a directory
at the exclude file's path and a directory named ``pyproject.toml``, both in the no-commit mode, and an ``install_mode``
whose import raises (a ``ModuleNotFoundError`` naming a module other than ``install_mode``) each exit 2 with the reason
on standard error, no command started and no report written (AC-6.2); and a record ``committed``, a marker without a
record, neither, an absent ``install_mode``
(``sys.modules`` mapping the name to None, beside a ``no-commit`` record) and a project git names no clone for each list
the commands of ``CHECKS`` as today, the last with one line on standard error naming why (AC-6.3, UB-1). ``isolate``
pins ``sys.modules["install_mode"]`` to the product script and replaces its ``Clone.at`` by a stand-in whose git common
directory is the project's plain ``.git`` directory, raising ``NotAGitRepositoryError`` without one, so no git runs.

Also proven (issue #180, the no-commit inventory; its design D2 to D8), through ``main`` from a checkout holding a
``no-commit`` mode record and an exclude file whose anchored lines name the hidden paths: ``--list`` names D5's rows in
their groups (AC-2.1, AC-3.1); on a ``pyproject.toml`` that declares no table no command carries ``-c pyproject.toml``,
``--ignore-missing-imports`` or ``-x src/_version.py`` and every target half is a note (AC-1.1); each file of D3
configures its tool, whose target half runs D5's command written out, a near-miss header configuring nothing (AC-2.1);
an unconfigured tool passes with a note naming the files looked for (AC-2.2); the target halves exclude each hidden path
under their paths and the secret scan leaves out the baselines and every framework file (AC-2.3); the framework halves
judge D2's framework files by the profile passed by flag, in batches when the list is long (AC-3.1); the target's ruff
halves never write and the secret scan reads a copy of the baseline under ``reports/``, its exit 3 a pass in the
no-commit mode only (AC-1.2, UB-2); every report lies under ``reports/``, a root record's too (AC-5.1, UB-3); the e2e
row keeps the target's pytest options (AC-4.3); a missing tool's SKIP reason names its ``pip install`` command
(AC-7.1); and a failing check stops no other (UB-2). The recorder writes a note's message to standard output, as the
child's ``print`` does.

Also proven (issue #180, the paths no other row reaches): an ``install_mode`` whose import raises a ``RuntimeError``
refuses the run (AC-6.2); a ``[tool.ruff]`` and a ``[mypy]`` header with a trailing comment configure their tool, and an
unparsable ``.bandit`` file gives ``--ini .bandit`` with the hidden paths alone in the ``-x`` list (AC-2.1); the ruff,
mypy and bandit target halves are notes where none of their paths exists (AC-2.2); a hidden file that is no Python file
is no framework file (AC-3.1); ``bandit-framework``'s report is relayed (AC-3.1); a failed baseline copy fails the
secret scan with one ``--- ERROR`` line and exit 127, no scan started (UB-2); and the no-commit ``e2e`` without
``test/e2e`` prints today's note (AC-4.3).

The child-process tests run ``run_check`` for ``security/bandit`` in a fresh interpreter whose stdio encoding is
set with ``PYTHONIOENCODING`` for that one subprocess, inside a scratch project under ``tmp_path`` that has no
``pyproject.toml`` — so bandit's B101 is not skipped. The in-process tests call the loaded module directly.

Run: ``python scripts/run_tests.py test/test_run_checks.py`` (needs bandit, the ``dev`` extra; no network).
"""

from __future__ import annotations

import ast
import copy
import errno
import hashlib
import importlib.util
import json
import logging
import os
import re
import shlex
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import Any, Protocol

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_checks.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("run_checks", SCRIPT)
    assert spec is not None and spec.loader is not None, f"{SCRIPT} is missing"
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses resolve postponed annotations through sys.modules
    spec.loader.exec_module(module)
    return module


run_checks = _load()
#: The install mode script run_checks imports from its own directory (issue #180, design D1): loading run_checks put
#: that directory on sys.path, as run_checks puts it there when it runs.
INSTALL_MODE_MODULE = "install_mode"
INSTALL_MODE_SCRIPT = ROOT / "scripts" / f"{INSTALL_MODE_MODULE}.py"
install_mode = importlib.import_module(name=INSTALL_MODE_MODULE)

CHILD_TIMEOUT_SECONDS = 120
CP1252 = "cp1252"
UTF8 = "utf-8"
#: U+274C CROSS MARK: cp1252 has no code point for it, so a cp1252 stream cannot encode a report holding it.
#: Built from its code point so this file stays ASCII; the scratch source file holds the character itself.
CROSS_MARK = chr(0x274C)
#: A bandit B101 finding (assert used) on a line that holds CROSS_MARK itself.
BAD_SOURCE = f'def check(flag):\n    assert flag, "{CROSS_MARK} failed"\n'
#: Nothing for bandit to report.
OK_SOURCE = "def check(flag):\n    return bool(flag)\n"
FINDING_ID = "B101"
FAIL_LINE = "--- FAIL security/bandit"
PASS_LINE = "--- PASS security/bandit"
TRACEBACK = "Traceback"
ENCODE_ERROR = "UnicodeEncodeError"
BANDIT_SCRIPT_NAME = "bandit"
#: The one line of a report left by an earlier run; this run must never relay it as its own.
STALE_SENTINEL = "STALE-REPORT-SENTINEL"
#: A project-local `bandit` module that `python -m bandit` runs instead of the installed bandit (`-m` puts the
#: working directory first on sys.path). It exits zero and writes no report.
NO_REPORT_BANDIT_FILE = "bandit.py"
NO_REPORT_BANDIT_SOURCE = "import sys\nsys.exit(0)\n"
LIST_FLAG = "--list"
#: How `main --list` prefixes the bandit check's line, and the tail `listed` adds to a command it cuts short.
BANDIT_LIST_PREFIX = "  bandit: "
REPORT_ARGS = "-o reports/bandit.txt"
LIST_TRUNCATION_MARK = "more)"

#: The child's program: load run_checks from the absolute path in argv[1] the way _load does (registered in
#: sys.modules before exec_module, which the Result dataclass needs), run the bandit check, exit with its code.
DRIVER = "; ".join(
    (
        "import importlib.util, sys",
        "spec = importlib.util.spec_from_file_location('run_checks', sys.argv[1])",
        "module = importlib.util.module_from_spec(spec)",
        "sys.modules[spec.name] = module",
        "spec.loader.exec_module(module)",
        "result = module.run_check(group='security', name='bandit', spec=module.bandit_argv)",
        "sys.exit(result.returncode)",
    )
)


@dataclass(frozen=True)
class ChildRun:
    """What the child interpreter left behind: its exit code (the check's Result.returncode) and its output."""

    returncode: int
    output: str


def make_project(base: Path, source_name: str, source: str) -> Path:
    """A scratch project holding `src/<source_name>` (written as UTF-8) and no pyproject.toml."""
    project = base / "project"
    source_dir = project / "src"
    source_dir.mkdir(parents=True)
    (source_dir / source_name).write_text(source, encoding="utf-8")
    return project


def run_bandit_check(project: Path, encoding: str) -> ChildRun:
    """Run the security/bandit check in a child whose stdio is `encoding`; decode its stdout and stderr alike."""
    completed = subprocess.run(
        args=[sys.executable, "-c", DRIVER, str(SCRIPT)],
        cwd=str(project),
        env=dict(os.environ, PYTHONIOENCODING=encoding),
        capture_output=True,
        timeout=CHILD_TIMEOUT_SECONDS,
        check=False,
    )
    output = completed.stdout.decode(encoding=encoding, errors="replace") + completed.stderr.decode(
        encoding=encoding, errors="replace"
    )
    return ChildRun(returncode=completed.returncode, output=output)


@pytest.fixture(scope="module")
def cp1252_finding_run(tmp_path_factory: pytest.TempPathFactory) -> ChildRun:
    """One bandit run over BAD_SOURCE on a cp1252 stdout, shared by the AC-1 and AC-2 tests."""
    project = make_project(base=tmp_path_factory.mktemp("cp1252-finding"), source_name="bad.py", source=BAD_SOURCE)
    return run_bandit_check(project=project, encoding=CP1252)


def test_ac1_findings_listed_on_a_cp1252_stdout(cp1252_finding_run: ChildRun) -> None:
    """AC-1, and AC-4: this is the test that is red against run_checks.py before the report relay."""
    with pytest.raises(UnicodeEncodeError):
        CROSS_MARK.encode(encoding=CP1252)  # the precondition: the report holds a character cp1252 cannot encode
    output = cp1252_finding_run.output
    assert FINDING_ID in output, f"bandit's finding {FINDING_ID} is missing from the check's output:\n{output}"
    assert TRACEBACK not in output, f"the check printed a traceback on a cp1252 stdout:\n{output}"
    assert ENCODE_ERROR not in output, f"the check raised {ENCODE_ERROR} on a cp1252 stdout:\n{output}"


def test_ac2_finding_fails_the_check(cp1252_finding_run: ChildRun) -> None:
    output = cp1252_finding_run.output
    assert cp1252_finding_run.returncode != 0, f"a bandit finding returned exit code zero:\n{output}"
    assert FAIL_LINE in output, f"{FAIL_LINE!r} is missing from the check's output:\n{output}"


@pytest.mark.parametrize("encoding", [CP1252, UTF8])
def test_ac3_clean_project_passes(tmp_path: Path, encoding: str) -> None:
    project = make_project(base=tmp_path, source_name="ok.py", source=OK_SOURCE)
    run = run_bandit_check(project=project, encoding=encoding)
    assert run.returncode == 0, f"a clean project failed the check on a {encoding} stdout:\n{run.output}"
    assert PASS_LINE in run.output, f"{PASS_LINE!r} is missing on a {encoding} stdout:\n{run.output}"
    assert TRACEBACK not in run.output, f"the check printed a traceback on a {encoding} stdout:\n{run.output}"


def test_ub3_findings_listed_and_failing_on_a_utf8_stdout(tmp_path: Path) -> None:
    project = make_project(base=tmp_path, source_name="bad.py", source=BAD_SOURCE)
    run = run_bandit_check(project=project, encoding=UTF8)
    assert FINDING_ID in run.output, f"bandit's finding {FINDING_ID} is missing on a UTF-8 stdout:\n{run.output}"
    assert run.returncode != 0, f"a bandit finding returned exit code zero on a UTF-8 stdout:\n{run.output}"


def test_ub1_bandit_runs_as_a_module_of_this_interpreter(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    argv = run_checks.bandit_argv()
    assert argv[1:3] == ("-m", "bandit"), f"bandit_argv does not put `-m bandit` after the interpreter: {argv}"
    assert run_checks.runnable(argv=argv) == (argv, ""), "bandit is importable, so runnable must keep the argv"


def test_ub1_console_script_fallback_keeps_the_arguments(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    fake_bandit = str(tmp_path / "bin" / BANDIT_SCRIPT_NAME)
    asked: list[str] = []

    def fake_which(cmd: str, mode: int = os.F_OK | os.X_OK, path: str | None = None) -> str | None:
        asked.append(cmd)
        return fake_bandit if cmd == BANDIT_SCRIPT_NAME else None

    monkeypatch.setattr(target=run_checks, name="importable", value=lambda module: False)
    monkeypatch.setattr(target=run_checks.shutil, name="which", value=fake_which)
    argv = run_checks.bandit_argv()
    expected = ((fake_bandit, *argv[3:]), "")
    assert run_checks.runnable(argv=argv) == expected, f"the console-script fallback dropped arguments of {argv}"
    assert asked == [BANDIT_SCRIPT_NAME], f"runnable looked up {asked}, not the `bandit` console script"


def test_ub2_config_passed_when_pyproject_is_a_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "pyproject.toml").write_text("[tool.bandit]\n", encoding="utf-8")
    argv = run_checks.bandit_argv()
    assert ("-c", "pyproject.toml") in list(zip(argv, argv[1:])), f"`-c pyproject.toml` is missing: {argv}"


def test_ub2_config_omitted_without_pyproject(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    argv = run_checks.bandit_argv()
    assert "-c" not in argv, f"`-c` passed with no pyproject.toml: {argv}"
    assert "pyproject.toml" not in argv, f"pyproject.toml passed when it does not exist: {argv}"


def test_chg_stale_report_deleted_before_the_check_runs(tmp_path: Path) -> None:
    """change.md, Change, the run_check bullet: a report an earlier run left behind is deleted before the command.

    The installed bandit cannot show this. Its `-o` is an `argparse.FileType("w")`, which truncates the old report
    while the arguments are parsed, even when bandit then exits for want of a target. So the project carries
    NO_REPORT_BANDIT_SOURCE, which writes no report: a report that exists after the check can only be the stale one.
    """
    project = make_project(base=tmp_path, source_name="ok.py", source=OK_SOURCE)
    (project / NO_REPORT_BANDIT_FILE).write_text(NO_REPORT_BANDIT_SOURCE, encoding="utf-8")
    stale = project / run_checks.BANDIT_REPORT
    stale.parent.mkdir(parents=True)
    stale.write_text(f"{STALE_SENTINEL}\n", encoding="utf-8")
    run = run_bandit_check(project=project, encoding=UTF8)
    assert run.returncode == 0, f"a run that reports nothing failed the check:\n{run.output}"
    assert PASS_LINE in run.output, f"{PASS_LINE!r} is missing from the check's output:\n{run.output}"
    assert STALE_SENTINEL not in run.output, f"the stale report was relayed as this run's:\n{run.output}"
    assert not stale.exists(), (
        f"{stale} exists after a run that writes no report: the stale one was not deleted before the command "
        f"(or the installed bandit ran instead of {NO_REPORT_BANDIT_FILE}):\n{run.output}"
    )


def test_chg_list_shows_the_bandit_command_whole(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """change.md, Change, the last bullet: `--list` prints the bandit command whole, its `-o` report included.

    The project has a pyproject.toml and every BANDIT_PATHS directory, so bandit_argv is at its longest. It has no
    `.git` directory, so the `Clone.at` stand-in (issue #180) makes it the committed install and no git runs.
    """
    for directory in run_checks.BANDIT_PATHS:
        (tmp_path / directory).mkdir()
    (tmp_path / "pyproject.toml").write_text("[tool.bandit]\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    install_clone_stand_in(monkeypatch=monkeypatch)
    assert run_checks.main(argv=[LIST_FLAG]) == 0, f"`run_checks {LIST_FLAG}` did not exit zero"
    listing = capsys.readouterr().out
    bandit_lines = [line for line in listing.splitlines() if line.startswith(BANDIT_LIST_PREFIX)]
    assert len(bandit_lines) == 1, f"expected one {BANDIT_LIST_PREFIX.strip()!r} line in the listing:\n{listing}"
    bandit_line = bandit_lines[0]
    assert REPORT_ARGS in bandit_line, f"{REPORT_ARGS!r} is missing from the bandit line: {bandit_line}"
    assert LIST_TRUNCATION_MARK not in bandit_line, f"--list cut the bandit command short: {bandit_line}"


#: The command line cap of Windows' CreateProcess, in characters: the limit one detect-secrets invocation over every
#: tracked file crossed (`[WinError 206] The filename or extension is too long`). A fact of the OS, not the bound.
WINDOWS_COMMAND_LINE_LIMIT = 32_767
#: The module constant every invocation's command line must stay within; the module picks its value.
BOUND_NAME = "MAX_COMMAND_LINE_CHARS"
#: The long file list's own command line spans more than this many Windows limits, so it needs several batches.
LONG_LIST_SPAN = 3
SECURITY_GROUP = "security"
DETECT_SECRETS = "detect-secrets"  # pragma: allowlist secret — the check's name, not a secret
#: What follows the interpreter in every detect-secrets invocation, before its batch of files.
DETECT_SECRETS_FIXED_ARGS = ("-m", "detect_secrets.pre_commit_hook", "--baseline", ".secrets.baseline")
SHORT_FILE_LIST = ("README.md", "pyproject.toml", "src/payload/scripts/run_checks.py")
#: The exit codes the fake answers the failing-batch test's first invocations with; every later one exits
#: LATER_FAILING_EXIT, so the check's verdict must be FIRST_FAILING_EXIT, the first non-zero code.
FIRST_FAILING_EXIT = 2
LATER_FAILING_EXIT = 5
FAILING_BATCH_EXITS = (0, FIRST_FAILING_EXIT)
#: The status lines run_check prints per check, as prefixes; `{check}` is `<group>/<name>`.
RUN_PREFIX = "--- RUN  {check}:"
PASS_PREFIX = "--- PASS {check} "
FAIL_PREFIX = "--- FAIL {check} "
RUN_TESTS_SCRIPT = Path("scripts") / "run_tests.py"
PYPROJECT = "pyproject.toml"


@dataclass
class CallRecorder:
    """Stands in for subprocess.call: records every argv and answers each invocation with its scripted exit code."""

    scripted_exits: tuple[int, ...] = ()
    later_exit: int = 0
    calls: list[tuple[str, ...]] = field(default_factory=list)

    def exit_for(self, index: int) -> int:
        return self.scripted_exits[index] if index < len(self.scripted_exits) else self.later_exit

    def __call__(self, args: Sequence[str], **kwargs: object) -> int:
        self.calls.append(tuple(args))
        return self.exit_for(index=len(self.calls) - 1)


def refuse_subprocess(*popenargs: object, **kwargs: object) -> None:
    raise AssertionError(f"run_check started a real process: {popenargs} {kwargs}")


#: Module globals whose names start with this are the interpreter's, never run_checks' own state.
DUNDER_PREFIX = "__"
#: The module globals keep_module_globals copies for the test's duration, so a `main` that fills one in place leaves
#: the original untouched.
MUTABLE_GLOBAL_TYPES = (dict, list, set)
#: The settings accessor run_checks imports from its own directory (issue #182, design D3), and its resolver.
FRAMEWORK_SETTINGS_ATTRIBUTE = "framework_settings"
FRAMEWORK_ROOTS_ATTRIBUTE = "framework_roots"
MISSING_FRAMEWORK_SETTINGS = "run_checks does not import framework_settings (issue #182, design D3)"
MISSING_FRAMEWORK_ROOTS = "run_checks.framework_settings has no framework_roots (issue #182, design D3)"


def keep_module_globals(monkeypatch: pytest.MonkeyPatch) -> None:
    """Restore every global of run_checks when the test ends, each dict, list and set a copy until then: a `main` that
    rebinds or fills a module global from the framework root it resolved (issue #182, design D7) leaks into no other
    test of this module, which loads run_checks once."""
    for name, value in list(vars(run_checks).items()):
        if not name.startswith(DUNDER_PREFIX):
            kept = copy.copy(value) if isinstance(value, MUTABLE_GLOBAL_TYPES) else value
            monkeypatch.setattr(target=run_checks, name=name, value=kept)


def count_framework_roots(monkeypatch: pytest.MonkeyPatch, calls: list[dict[str, object]]) -> None:
    """Wrap `run_checks.framework_settings.framework_roots` for the rest of the test in a counting stand-in that
    appends each call's keyword arguments to `calls` and delegates to the real function (issue #182, AC-4.2). Both
    names are asserted first, so a run_checks without the accessor, or an accessor without the resolver, fails on that
    assertion and nothing is patched."""
    assert hasattr(run_checks, FRAMEWORK_SETTINGS_ATTRIBUTE), MISSING_FRAMEWORK_SETTINGS
    accessor = getattr(run_checks, FRAMEWORK_SETTINGS_ATTRIBUTE)
    assert hasattr(accessor, FRAMEWORK_ROOTS_ATTRIBUTE), MISSING_FRAMEWORK_ROOTS
    original: Callable[..., object] = getattr(accessor, FRAMEWORK_ROOTS_ATTRIBUTE)

    def counting_framework_roots(*args: object, **kwargs: object) -> object:
        calls.append(dict(kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(target=accessor, name=FRAMEWORK_ROOTS_ATTRIBUTE, value=counting_framework_roots)


#: Why the `Clone.at` stand-in finds no clone: the reason each NotAGitRepositoryError it raises carries.
NO_CLONE_REASON = "the Clone.at stand-in found no .git directory in the project"
MISSING_INSTALL_MODE = f"{INSTALL_MODE_SCRIPT} is not the install_mode this module imported (issue #180, design D1)"


def scratch_clone_at(cls: type, *, root: Path) -> object:
    """Stands in for `install_mode.Clone.at` (issue #180, design § Test plan): the clone of `root` whose git common
    directory is `root`'s plain `.git` directory (GIT_DIR_NAME), as make_checkout makes one, so `read_mode` and
    `hidden_paths` read real files and no git runs; a project without one raises `NotAGitRepositoryError` carrying
    NO_CLONE_REASON."""
    common = root / GIT_DIR_NAME
    if not common.is_dir():
        raise install_mode.NotAGitRepositoryError(message=NO_CLONE_REASON)
    return cls(root=root, common=common)


def install_clone_stand_in(monkeypatch: pytest.MonkeyPatch) -> None:
    """For the rest of the test, `import install_mode` gives this module's `install_mode`, the product script, and its
    `Clone.at` is scratch_clone_at (issue #180)."""
    assert Path(str(install_mode.__file__)).resolve() == INSTALL_MODE_SCRIPT.resolve(), MISSING_INSTALL_MODE
    monkeypatch.setitem(dic=sys.modules, name=INSTALL_MODE_MODULE, value=install_mode)
    monkeypatch.setattr(target=install_mode.Clone, name="at", value=classmethod(scratch_clone_at))


def isolate(
    monkeypatch: pytest.MonkeyPatch,
    project: Path,
    files: Sequence[str],
    recorder: CallRecorder,
    roots_calls: list[dict[str, object]] | None = None,
) -> None:
    """Run checks in `project` with no real process: every tool importable, `files` as the tracked files, `recorder`
    as subprocess.call, any subprocess.run a test failure, and `install_mode.Clone.at` the stand-in of
    install_clone_stand_in, so no git runs (issue #180). Every module global is restored when the test ends
    (keep_module_globals); given `roots_calls`, `framework_settings.framework_roots` is wrapped in the counting
    stand-in of count_framework_roots, which appends each call to that list (issue #182)."""
    keep_module_globals(monkeypatch=monkeypatch)
    install_clone_stand_in(monkeypatch=monkeypatch)
    monkeypatch.chdir(project)
    monkeypatch.setattr(target=run_checks, name="importable", value=lambda module: True)
    monkeypatch.setattr(target=run_checks, name="tracked_files", value=lambda: list(files))
    monkeypatch.setattr(target=run_checks.subprocess, name="run", value=refuse_subprocess)
    monkeypatch.setattr(target=run_checks.subprocess, name="call", value=recorder)
    if roots_calls is not None:
        count_framework_roots(monkeypatch=monkeypatch, calls=roots_calls)


def command_line_length(argv: Sequence[str]) -> int:
    """The length of the command line Windows' CreateProcess receives for `argv` (subprocess joins it this way)."""
    return len(subprocess.list2cmdline(seq=argv))


def module_bound() -> int:
    """MAX_COMMAND_LINE_CHARS, asserted to be an int under the Windows cap."""
    bound = getattr(run_checks, BOUND_NAME, None)
    assert isinstance(bound, int) and not isinstance(bound, bool), f"run_checks.{BOUND_NAME} is {bound!r}, not an int"
    assert 0 < bound < WINDOWS_COMMAND_LINE_LIMIT, (
        f"run_checks.{BOUND_NAME} is {bound}, not under the Windows cap of {WINDOWS_COMMAND_LINE_LIMIT}"
    )
    return bound


def long_file_list() -> list[str]:
    """Tracked-file paths of varied lengths whose own command line spans more than LONG_LIST_SPAN Windows caps."""
    files: list[str] = []
    length = 0
    while length <= LONG_LIST_SPAN * WINDOWS_COMMAND_LINE_LIMIT:
        index = len(files)
        module_name = f"module_{index:05d}_{'x' * (index % 53)}.py"
        path = PurePosixPath("src", f"package_{index % 37:02d}", module_name).as_posix()
        files.append(path)
        length += len(path) + 1
    return files


def detect_secrets_spec() -> object:
    """The inventory's detect-secrets entry, as run_groups would hand it to run_check."""
    specs = [spec for group, name, spec in run_checks.CHECKS if group == SECURITY_GROUP and name == DETECT_SECRETS]
    assert len(specs) == 1, f"expected one {SECURITY_GROUP}/{DETECT_SECRETS} entry in CHECKS, found {len(specs)}"
    return specs[0]


def detect_secrets_head() -> tuple[str, ...]:
    return (run_checks.PY, *DETECT_SECRETS_FIXED_ARGS)


def status_line_counts(output: str, check: str) -> tuple[int, ...]:
    """How many `--- RUN`, `--- PASS` and `--- FAIL` lines `output` holds for `check` (`<group>/<name>`)."""
    lines = output.splitlines()
    return tuple(
        sum(1 for line in lines if line.startswith(prefix.format(check=check)))
        for prefix in (RUN_PREFIX, PASS_PREFIX, FAIL_PREFIX)
    )


def joined_batches(recorder: CallRecorder) -> list[str]:
    """Every file the invocations carried after the fixed head, in invocation order."""
    head_length = len(detect_secrets_head())
    return [path for call in recorder.calls for path in call[head_length:]]


def make_full_project(base: Path) -> None:
    """Every path an inventory check looks for, so each check takes its full, runnable form."""
    for directory in (*run_checks.LINT_PATHS, *run_checks.BANDIT_PATHS):
        (base / directory).mkdir(exist_ok=True)
    (base / run_checks.E2E_DIR).mkdir(parents=True, exist_ok=True)
    (base / run_checks.HOOK_TESTS_DIR).mkdir(parents=True, exist_ok=True)
    (base / PYPROJECT).write_text("[tool.bandit]\n", encoding="utf-8")
    (base / RUN_TESTS_SCRIPT).write_text("", encoding="utf-8")


def test_a_long_file_list_check_runs_in_batches_under_the_bound(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A file list too long for one Windows command line runs as consecutive batches, each within the bound.

    Every invocation repeats the fixed head (interpreter, `-m detect_secrets.pre_commit_hook --baseline
    .secrets.baseline`) before a non-empty batch; the batches, joined, are the tracked files, each once, in order.
    """
    files = long_file_list()
    recorder = CallRecorder()
    isolate(monkeypatch=monkeypatch, project=tmp_path, files=files, recorder=recorder)
    result = run_checks.run_check(group=SECURITY_GROUP, name=DETECT_SECRETS, spec=detect_secrets_spec())
    output = capsys.readouterr().out
    assert recorder.calls, f"the check started no invocation ({result}):\n{output}"
    lengths = [command_line_length(argv=call) for call in recorder.calls]
    assert max(lengths) <= WINDOWS_COMMAND_LINE_LIMIT, (
        f"an invocation's command line is {max(lengths)} characters, over the Windows cap of "
        f"{WINDOWS_COMMAND_LINE_LIMIT}: {len(files)} files ran as {len(lengths)} invocation(s) of {lengths} characters"
    )
    bound = module_bound()
    assert max(lengths) <= bound, f"invocations of {lengths} characters, over run_checks.{BOUND_NAME} = {bound}"
    head = detect_secrets_head()
    heads = [call[: len(head)] for call in recorder.calls]
    assert all(call_head == head for call_head in heads), f"not every invocation starts with {head}: {set(heads)}"
    batch_sizes = [len(call) - len(head) for call in recorder.calls]
    assert all(size > 0 for size in batch_sizes), f"an invocation carries no file; files per invocation {batch_sizes}"
    joined = joined_batches(recorder=recorder)
    assert joined == files, (
        f"the batches hold {len(joined)} paths for {len(files)} tracked files: not every file once, in order"
    )
    assert result.returncode == 0, f"every batch exited 0, yet the check returned {result.returncode}"
    check = f"{SECURITY_GROUP}/{DETECT_SECRETS}"
    assert status_line_counts(output=output, check=check) == (1, 1, 0), (
        f"expected one RUN and one PASS line for {check}, no FAIL line:\n{output}"
    )


def test_a_failing_batch_fails_the_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A non-zero batch fails the check with the first non-zero exit code, and every later batch still runs."""
    files = long_file_list()
    recorder = CallRecorder(scripted_exits=FAILING_BATCH_EXITS, later_exit=LATER_FAILING_EXIT)
    isolate(monkeypatch=monkeypatch, project=tmp_path, files=files, recorder=recorder)
    result = run_checks.run_check(group=SECURITY_GROUP, name=DETECT_SECRETS, spec=detect_secrets_spec())
    output = capsys.readouterr().out
    answered = [recorder.exit_for(index=index) for index in range(len(recorder.calls))]
    assert result.returncode == FIRST_FAILING_EXIT, (
        f"the check returned {result.returncode} from {len(answered)} invocation(s) answered {answered}; with the "
        f"second batch exiting {FIRST_FAILING_EXIT} and every later one {LATER_FAILING_EXIT}, the verdict is "
        f"{FIRST_FAILING_EXIT}"
    )
    joined = joined_batches(recorder=recorder)
    assert joined == files, (
        f"after a failing batch the invocations carried {len(joined)} of {len(files)} tracked files, in order: "
        f"every batch must still run"
    )
    check = f"{SECURITY_GROUP}/{DETECT_SECRETS}"
    assert status_line_counts(output=output, check=check) == (1, 0, 1), (
        f"expected one RUN and one FAIL line for {check}, no PASS line:\n{output}"
    )


OTHER_CHECKS = tuple(entry for entry in run_checks.CHECKS if entry[1] != DETECT_SECRETS)


@pytest.mark.parametrize(("group", "name", "spec"), OTHER_CHECKS, ids=[entry[1] for entry in OTHER_CHECKS])
def test_a_short_check_runs_once_unchanged(
    group: str,
    name: str,
    spec: object,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Every other inventory check fits the bound, and runs as exactly one invocation of its own argv."""
    make_full_project(base=tmp_path)
    recorder = CallRecorder()
    isolate(monkeypatch=monkeypatch, project=tmp_path, files=SHORT_FILE_LIST, recorder=recorder)
    argv = tuple(run_checks.resolve(spec=spec))
    bound = module_bound()
    assert command_line_length(argv=argv) <= bound, f"{group}/{name} does not fit run_checks.{BOUND_NAME}: {argv}"
    result = run_checks.run_check(group=group, name=name, spec=spec)
    output = capsys.readouterr().out
    assert recorder.calls == [argv], f"{group}/{name} ran as {recorder.calls}, not once as {argv}"
    assert result.returncode == 0, f"{group}/{name} returned {result.returncode} from one invocation exiting 0"
    check = f"{group}/{name}"
    assert status_line_counts(output=output, check=check) == (1, 1, 0), (
        f"expected one RUN and one PASS line for {check}, no FAIL line:\n{output}"
    )


def test_a_short_file_list_check_runs_once_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """detect-secrets over a file list that fits the bound runs once: the fixed head, then every file in order."""
    recorder = CallRecorder()
    isolate(monkeypatch=monkeypatch, project=tmp_path, files=SHORT_FILE_LIST, recorder=recorder)
    argv = (*detect_secrets_head(), *SHORT_FILE_LIST)
    bound = module_bound()
    assert command_line_length(argv=argv) <= bound, f"the short file list does not fit run_checks.{BOUND_NAME}"
    result = run_checks.run_check(group=SECURITY_GROUP, name=DETECT_SECRETS, spec=detect_secrets_spec())
    output = capsys.readouterr().out
    assert recorder.calls == [argv], f"the short file list ran as {recorder.calls}, not once as {argv}"
    assert result.returncode == 0, f"the check returned {result.returncode} from one invocation exiting 0"
    check = f"{SECURITY_GROUP}/{DETECT_SECRETS}"
    assert status_line_counts(output=output, check=check) == (1, 1, 0), (
        f"expected one RUN and one PASS line for {check}, no FAIL line:\n{output}"
    )


#: The module `python -m` runs for the secret scan, and the console script `runnable` falls back to when that module
#: is not importable (run_checks.CONSOLE_SCRIPTS).
HOOK_MODULE = "detect_secrets.pre_commit_hook"
HOOK_SCRIPT_NAME = "detect-secrets-hook"
MODULE_FLAG = "-m"
#: What follows the console script in every invocation, before its batch of files: no interpreter, no `-m <module>`.
HOOK_SCRIPT_FIXED_ARGS = ("--baseline", ".secrets.baseline")


def test_batches_keep_the_console_script_head(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """With the hook module not importable, `runnable` replaces the interpreter and `-m detect_secrets.pre_commit_hook`
    by the `detect-secrets-hook` console script, and the batches follow: every invocation starts with the script and
    `--baseline .secrets.baseline`, carries no interpreter and no `-m`, then a non-empty batch of the files; the
    batches, joined, are the tracked files, each once, in order; every command line is within the bound."""
    files = long_file_list()
    recorder = CallRecorder()
    isolate(monkeypatch=monkeypatch, project=tmp_path, files=files, recorder=recorder)
    hook_script = str(tmp_path / "bin" / HOOK_SCRIPT_NAME)
    asked: list[str] = []

    def fake_which(cmd: str, mode: int = os.F_OK | os.X_OK, path: str | None = None) -> str | None:
        asked.append(cmd)
        return hook_script if cmd == HOOK_SCRIPT_NAME else None

    monkeypatch.setattr(target=run_checks, name="importable", value=lambda module: module != HOOK_MODULE)
    monkeypatch.setattr(target=run_checks.shutil, name="which", value=fake_which)
    result = run_checks.run_check(group=SECURITY_GROUP, name=DETECT_SECRETS, spec=detect_secrets_spec())
    output = capsys.readouterr().out
    assert asked == [HOOK_SCRIPT_NAME], f"runnable looked up {asked}, not the `{HOOK_SCRIPT_NAME}` console script"
    assert len(recorder.calls) > 1, f"{len(files)} files ran as {len(recorder.calls)} invocation(s), not in batches"
    head = (hook_script, *HOOK_SCRIPT_FIXED_ARGS)
    heads = [call[: len(head)] for call in recorder.calls]
    assert all(call_head == head for call_head in heads), f"not every invocation starts with {head}: {set(heads)}"
    leaked = [call[: len(head) + 2] for call in recorder.calls if {run_checks.PY, MODULE_FLAG, HOOK_MODULE} & set(call)]
    assert not leaked, f"invocations still carry the interpreter, `{MODULE_FLAG}` or {HOOK_MODULE}: {leaked}"
    batch_sizes = [len(call) - len(head) for call in recorder.calls]
    assert all(size > 0 for size in batch_sizes), f"an invocation carries no file; files per invocation {batch_sizes}"
    joined = [path for call in recorder.calls for path in call[len(head) :]]
    assert joined == files, (
        f"after the console-script head the batches hold {len(joined)} paths for {len(files)} tracked files: not "
        f"every file once, in order; invocations begin {[call[: len(head) + 2] for call in recorder.calls]}"
    )
    bound = module_bound()
    lengths = [command_line_length(argv=call) for call in recorder.calls]
    assert max(lengths) <= bound, f"invocations of {lengths} characters, over run_checks.{BOUND_NAME} = {bound}"
    assert result.returncode == 0, f"every batch exited 0, yet the check returned {result.returncode}"
    check = f"{SECURITY_GROUP}/{DETECT_SECRETS}"
    assert status_line_counts(output=output, check=check) == (1, 1, 0), (
        f"expected one RUN and one PASS line for {check}, no FAIL line:\n{output}"
    )


#: The exit code run_check gives a command that cannot start, and the message of the OSError the fake raises for it.
UNSTARTABLE_EXIT = 127
UNSTARTABLE_MESSAGE = "[WinError 2] The system cannot find the file specified"
#: The line `invoke` prints for a command that cannot start, and how run_check's `--- FAIL` line ends for exit 127.
ERROR_LINE = "--- ERROR {check}: {message}"
EXIT_SUFFIX = ", exit {code})"


@dataclass
class UnstartableCallRecorder(CallRecorder):
    """A CallRecorder whose invocations at the `unstartable` indices cannot start: each is recorded, then raises
    OSError, as subprocess.call does when the executable is missing or cannot be executed."""

    unstartable: tuple[int, ...] = ()

    def __call__(self, args: Sequence[str], **kwargs: object) -> int:
        code = super().__call__(args=args, **kwargs)
        if len(self.calls) - 1 in self.unstartable:
            raise OSError(UNSTARTABLE_MESSAGE)
        return code


@pytest.mark.parametrize(
    ("batched", "unstartable"),
    [
        pytest.param(False, (0,), id="a-fitting-check"),
        pytest.param(True, (1,), id="one-batch-of-a-batched-check"),
    ],
)
def test_a_command_that_cannot_start_fails_with_127(
    batched: bool,
    unstartable: tuple[int, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A command that cannot start fails its check with exit 127: `invoke` prints one `--- ERROR` line for it, and
    run_check one `--- FAIL ... exit 127` line, for a check whose command fits and for one batch of a batched check,
    whose other batches still run."""
    files = long_file_list() if batched else list(SHORT_FILE_LIST)
    recorder = UnstartableCallRecorder(unstartable=unstartable)
    isolate(monkeypatch=monkeypatch, project=tmp_path, files=files, recorder=recorder)
    result = run_checks.run_check(group=SECURITY_GROUP, name=DETECT_SECRETS, spec=detect_secrets_spec())
    output = capsys.readouterr().out
    assert (len(recorder.calls) > 1) == batched, (
        f"{len(files)} files ran as {len(recorder.calls)} invocation(s); this case expects batched={batched}"
    )
    assert result.returncode == UNSTARTABLE_EXIT, (
        f"invocation(s) {unstartable} of {len(recorder.calls)} could not start, yet the check returned "
        f"{result.returncode}, not {UNSTARTABLE_EXIT}:\n{output}"
    )
    check = f"{SECURITY_GROUP}/{DETECT_SECRETS}"
    lines = output.splitlines()
    error_line = ERROR_LINE.format(check=check, message=UNSTARTABLE_MESSAGE)
    assert lines.count(error_line) == len(unstartable), (
        f"expected {len(unstartable)} {error_line!r} line(s) for the command(s) that could not start:\n{output}"
    )
    fail_lines = [line for line in lines if line.startswith(FAIL_PREFIX.format(check=check))]
    exit_suffix = EXIT_SUFFIX.format(code=UNSTARTABLE_EXIT)
    assert len(fail_lines) == 1 and fail_lines[0].endswith(exit_suffix), (
        f"expected one --- FAIL line for {check} ending {exit_suffix!r}:\n{output}"
    )
    assert status_line_counts(output=output, check=check) == (1, 0, 1), (
        f"expected one RUN and one FAIL line for {check}, no PASS line:\n{output}"
    )
    joined = joined_batches(recorder=recorder)
    assert joined == files, (
        f"the invocations carried {len(joined)} of {len(files)} tracked files: every command must be attempted"
    )


#: The project check that runs the installer engine's offline verify (design D13), and the group it belongs to.
FRAMEWORK_VERIFY = "framework-verify"
LINT_GROUP = "lint"
#: What the check looks for, relative to the project root: the lock `apply` writes, and the engine's entry script.
LOCK_FILE = Path("config") / "framework-lock.json"
ENGINE_SCRIPT = "scripts/framework_install.py"
VERIFY_OFFLINE_ARGS = ("verify", "--offline")
#: The engine's exit statuses (design D10) the stubs answer with, and the exit D13 gives a lock without the engine.
DRIFT_EXIT = 20
NO_LOCK_EXIT = 21
ENGINE_ABSENT_EXIT = 1
#: The exit of a stub called with anything but `verify --offline`: none of the statuses above.
UNEXPECTED_ARGV_EXIT = 3
#: What the stubs print: a drifted path, a path left to the update run's merge, and a no-lock report that does not
#: name the lock, so the note a lockless check must print cannot be mistaken for it.
DRIFTED_PATH = "scripts/github_wrapper.py"
DRIFT_LINE = f"differs {DRIFTED_PATH}"
LEFT_TO_MERGE_LINE = "left to merge .claude/rules/coding-standards.md"
NO_LOCK_STUB_LINE = "NO-LOCK-STUB: nothing is installed here"
#: Every line run_check prints itself starts with this (`--- RUN`, `--- PASS`, `--- FAIL`, `--- SKIP`, `--- ERROR`).
STATUS_LINE_PREFIX = "--- "

#: The child's program: load run_checks from the absolute path in argv[1] the way _load does, run the CHECKS entry
#: named argv[2] through run_check in the working directory, and exit with the check's exit code.
FRAMEWORK_VERIFY_DRIVER = "; ".join(
    (
        "import importlib.util, sys",
        "spec = importlib.util.spec_from_file_location('run_checks', sys.argv[1])",
        "module = importlib.util.module_from_spec(spec)",
        "sys.modules[spec.name] = module",
        "spec.loader.exec_module(module)",
        "group, name, check = next(entry for entry in module.CHECKS if entry[1] == sys.argv[2])",
        "sys.exit(module.run_check(group=group, name=name, spec=check).returncode)",
    )
)


def engine_stub(line: str, code: int) -> str:
    """The source of a `scripts/framework_install.py` stand-in: called as `verify --offline` it writes `line` to its
    stdout and exits `code`; called with any other arguments it names them and exits UNEXPECTED_ARGV_EXIT."""
    return (
        "import sys\n"
        f"if sys.argv[1:] != {list(VERIFY_OFFLINE_ARGS)!r}:\n"
        "    sys.stdout.write('engine stub called with ' + repr(sys.argv[1:]) + '\\n')\n"
        f"    sys.exit({UNEXPECTED_ARGV_EXIT})\n"
        f"sys.stdout.write({line!r} + '\\n')\n"
        f"sys.exit({code})\n"
    )


def make_verify_project(base: Path, lock: bool, engine_source: str | None) -> Path:
    """A scratch project holding the lock when `lock` is true and the engine stub `engine_source` when it is given."""
    project = base / "project"
    project.mkdir()
    if lock:
        lock_file = project / LOCK_FILE
        lock_file.parent.mkdir(parents=True)
        lock_file.write_text("{}\n", encoding="utf-8")
    if engine_source is not None:
        engine = project / ENGINE_SCRIPT
        engine.parent.mkdir(parents=True)
        engine.write_text(engine_source, encoding="utf-8")
    return project


def framework_verify_entry() -> tuple[str, str, object]:
    """The inventory's framework-verify entry, as run_groups would hand it to run_check."""
    entries = [entry for entry in run_checks.CHECKS if entry[1] == FRAMEWORK_VERIFY]
    assert len(entries) == 1, (
        f"expected one {FRAMEWORK_VERIFY!r} entry in CHECKS, found {len(entries)}: "
        f"{[(group, name) for group, name, _ in run_checks.CHECKS]}"
    )
    group, name, spec = entries[0]
    return group, name, spec


def run_framework_verify_check(project: Path) -> ChildRun:
    """Run the framework-verify check in a child interpreter in `project`; the engine it starts writes to the same
    stdout, so the output is what a pipeline log shows."""
    completed = subprocess.run(
        args=[sys.executable, "-c", FRAMEWORK_VERIFY_DRIVER, str(SCRIPT), FRAMEWORK_VERIFY],
        cwd=str(project),
        env=dict(os.environ, PYTHONIOENCODING=UTF8),
        capture_output=True,
        timeout=CHILD_TIMEOUT_SECONDS,
        check=False,
    )
    output = completed.stdout.decode(encoding=UTF8, errors="replace") + completed.stderr.decode(
        encoding=UTF8, errors="replace"
    )
    return ChildRun(returncode=completed.returncode, output=output)


def test_framework_verify_is_a_lint_check(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-8.1, design D13: framework-verify is a `lint` entry of CHECKS, `lint` is a group of the default pre-merge
    run, and with the lock and the engine present the check's argv is the engine's offline verify."""
    group, name, spec = framework_verify_entry()
    assert group == LINT_GROUP, f"{name} is an entry of the {group!r} group of CHECKS, not of {LINT_GROUP!r}"
    assert LINT_GROUP in run_checks.GROUP_ORDER, f"{LINT_GROUP!r} is not in GROUP_ORDER {run_checks.GROUP_ORDER}"
    project = make_verify_project(base=tmp_path, lock=True, engine_source=engine_stub(line=LEFT_TO_MERGE_LINE, code=0))
    monkeypatch.chdir(project)
    argv = tuple(run_checks.resolve(spec=spec))
    expected = (run_checks.PY, ENGINE_SCRIPT, *VERIFY_OFFLINE_ARGS)
    assert argv == expected, (
        f"with {LOCK_FILE.as_posix()} and {ENGINE_SCRIPT} present, {name} runs {argv}, not {expected}"
    )


@dataclass(frozen=True)
class VerifyCase:
    """A scratch project for test_framework_verify_outcomes, and what the check does in it: its exit code, whether it
    passes, and the text a line of the output that run_check did not print itself must carry."""

    lock: bool
    engine_source: str | None
    returncode: int
    passes: bool
    shown: str


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(
            VerifyCase(
                lock=True,
                engine_source=engine_stub(line=DRIFT_LINE, code=DRIFT_EXIT),
                returncode=DRIFT_EXIT,
                passes=False,
                shown=DRIFTED_PATH,
            ),
            id="drift-fails-naming-the-path",
        ),
        pytest.param(
            VerifyCase(
                lock=True,
                engine_source=engine_stub(line=LEFT_TO_MERGE_LINE, code=0),
                returncode=0,
                passes=True,
                shown=LEFT_TO_MERGE_LINE,
            ),
            id="left-to-merge-passes",
        ),
        pytest.param(
            VerifyCase(lock=False, engine_source=None, returncode=0, passes=True, shown=LOCK_FILE.as_posix()),
            id="no-lock-passes-with-the-note",
        ),
        pytest.param(
            VerifyCase(
                lock=False,
                engine_source=engine_stub(line=NO_LOCK_STUB_LINE, code=NO_LOCK_EXIT),
                returncode=0,
                passes=True,
                shown=LOCK_FILE.as_posix(),
            ),
            id="no-lock-with-the-engine-passes-with-the-note",
        ),
        pytest.param(
            VerifyCase(lock=True, engine_source=None, returncode=ENGINE_ABSENT_EXIT, passes=False, shown=ENGINE_SCRIPT),
            id="lock-without-the-engine-fails",
        ),
    ],
)
def test_framework_verify_outcomes(case: VerifyCase, tmp_path: Path) -> None:
    """AC-8.2, design D13: the engine's drift exit fails the check and the log names the path; a `left to merge`
    report with the success exit passes it; without a lock the check passes with its note and runs no engine; with
    the lock but no engine it fails with the reason, where runnable alone would SKIP it."""
    group, name, _ = framework_verify_entry()
    project = make_verify_project(base=tmp_path, lock=case.lock, engine_source=case.engine_source)
    run = run_framework_verify_check(project=project)
    check = f"{group}/{name}"
    verdict = "PASS" if case.passes else "FAIL"
    expected_counts = (1, 1, 0) if case.passes else (1, 0, 1)
    assert status_line_counts(output=run.output, check=check) == expected_counts, (
        f"expected one RUN and one {verdict} line for {check}, and no other verdict line:\n{run.output}"
    )
    assert run.returncode == case.returncode, f"{check} returned {run.returncode}, not {case.returncode}:\n{run.output}"
    reported = [line for line in run.output.splitlines() if not line.startswith(STATUS_LINE_PREFIX)]
    assert any(case.shown in line for line in reported), (
        f"no output line of {check} beside run_check's own carries {case.shown!r}:\n{run.output}"
    )


# --- Issue #182: the framework root (design D3, D7 and D8) ----------------------------------------------------------

#: The root record of issue #182's design D1 in a checkout's git common directory, and its one member. A checkout's
#: `.git` directory is its git common directory, as `git init` makes one.
GIT_DIR_NAME = ".git"
ROOT_RECORD_FILE_NAME = "framework-root.json"
ROOT_MEMBER = "root"
TARGET_NAME = "target"
FRAMEWORK_ROOT_NAME = "framework-root"
MISSING_ROOT_NAME = "missing-root"
#: How run_checks refuses a root record that names no usable framework root (design D7).
ROOT_REFUSAL_EXIT = 2
#: The framework's files run_checks names (design D7, AC-2.1), relative to the root that holds them.
RUN_TESTS_PATH = RUN_TESTS_SCRIPT.as_posix()
HOOK_TESTS_PATH = ".claude/hooks/tests"
JUNIT_REPORT_PATH = "reports/junit.xml"
BANDIT_REPORT_PATH = "reports/bandit.txt"
REPORTS_DIR_NAME = "reports"
#: The JSON report `main` writes per group into its reports directory.
GROUP_REPORT_NAME = "checks-{group}.json"
#: The checkout's own paths (design D7, AC-2.2): its source directory, its e2e tests, and the lint and bandit paths
#: make_checkout gives it, in the order of run_checks' LINT_PATHS and BANDIT_PATHS.
SOURCE_DIR = "src"
E2E_TESTS_PATH = "test/e2e"
TARGET_LINT_PATHS = ("src", "test", "scripts")
TARGET_BANDIT_PATHS = ("src", "scripts")
#: A lint path only the framework root holds: no check may name it, since the lint paths are the checkout's.
ROOT_ONLY_LINT_DIR = "cdk"
BANDIT_CONFIG_TEXT = "[tool.bandit]\n"
EMPTY_FILE_TEXT = ""
#: The inventory's checks by name, and the groups a full run names, in the order `main` starts their checks.
CHECK_RUFF_CHECK = "ruff-check"
CHECK_RUFF_FORMAT = "ruff-format"
CHECK_MYPY = "mypy"
CHECK_BANDIT = "bandit"
CHECK_PYTEST = "pytest"
CHECK_HOOK_SUITE = "hook-suite"
CHECK_E2E = "e2e"
TYPES_GROUP = "types"
TESTS_GROUP = "tests"
E2E_GROUP = "e2e"
RUN_GROUPS = (LINT_GROUP, TYPES_GROUP, SECURITY_GROUP, TESTS_GROUP, E2E_GROUP)
GROUP_FLAG = "--group"
#: How `main --list` prints a check: this indent, its name, this separator, then its command as `shlex.join` joins it.
LIST_INDENT = "  "
LIST_SEPARATOR = ": "
#: The keyword with which subprocess.call would be given a working directory of its own.
CWD_KEYWORD = "cwd"


@dataclass
class DirectoryRecorder(CallRecorder):
    """A CallRecorder that also records the directory each invocation starts in: its `cwd` argument when it is given
    one, else this process's working directory, which the child inherits."""

    directories: list[Path] = field(default_factory=list)

    def __call__(self, args: Sequence[str], **kwargs: object) -> int:
        given = kwargs.get(CWD_KEYWORD)
        self.directories.append(Path.cwd() if given is None else Path(str(given)))
        return super().__call__(args=args, **kwargs)


def write_text_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data=text, encoding=UTF8)


def make_framework_files(base: Path) -> None:
    """The framework's files run_checks names, under `base`: scripts/run_tests.py, the installer engine and its lock,
    and the hook tests directory."""
    for relative in (RUN_TESTS_PATH, ENGINE_SCRIPT, LOCK_FILE.as_posix()):
        write_text_file(path=base / relative, text=EMPTY_FILE_TEXT)
    (base / HOOK_TESTS_PATH).mkdir(parents=True, exist_ok=True)


def make_checkout(base: Path) -> Path:
    """`base/target`, the top of a checkout as design D1 reads one: a `.git` directory, its git common directory. It
    holds its own paths (src/, test/e2e/, pyproject.toml) and, as a checkout with the framework installed in it does,
    the framework's files, so a configured run that names one of those relative names the checkout's copy."""
    target = base / TARGET_NAME
    (target / GIT_DIR_NAME).mkdir(parents=True)
    (target / SOURCE_DIR).mkdir()
    (target / E2E_TESTS_PATH).mkdir(parents=True)
    write_text_file(path=target / PYPROJECT, text=BANDIT_CONFIG_TEXT)
    make_framework_files(base=target)
    return target


def make_framework_root(base: Path) -> Path:
    """`base/framework-root`: the framework's files, and a lint directory the checkout lacks (ROOT_ONLY_LINT_DIR)."""
    root = base / FRAMEWORK_ROOT_NAME
    make_framework_files(base=root)
    (root / ROOT_ONLY_LINT_DIR).mkdir()
    return root


def write_root_record(target: Path, value: str) -> Path:
    """The root record in `target`'s git directory, holding `value` in the `json.dumps` form of design D1, as its D2
    has the tests write it: the record's path."""
    record = target / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME
    record.write_bytes(data=json.dumps(obj={ROOT_MEMBER: value}).encode(encoding=UTF8))
    return record


def framework_file(framework: str | None, relative: str) -> str:
    """A framework file as run_checks names it: `relative`, today's text, when the checkout is not configured
    (`framework` None), else the file under the root `framework` in its absolute `/` form (design D7)."""
    return relative if framework is None else f"{framework}/{relative}"


def expected_commands(framework: str | None) -> dict[str, tuple[str, ...]]:
    """Every check's argv in the layout of make_checkout and make_framework_root, by check name, in the order a run of
    RUN_GROUPS starts them: the framework's files by framework_file, the checkout's own paths relative to the working
    directory, and SHORT_FILE_LIST as the tracked files."""
    python = run_checks.PY
    run_tests = framework_file(framework=framework, relative=RUN_TESTS_PATH)
    engine = framework_file(framework=framework, relative=ENGINE_SCRIPT)
    bandit_report = framework_file(framework=framework, relative=BANDIT_REPORT_PATH)
    junit_report = framework_file(framework=framework, relative=JUNIT_REPORT_PATH)
    hook_tests = framework_file(framework=framework, relative=HOOK_TESTS_PATH)
    bandit_head = (python, MODULE_FLAG, "bandit", "-c", PYPROJECT, "-r", *TARGET_BANDIT_PATHS)
    return {
        CHECK_RUFF_CHECK: (python, MODULE_FLAG, "ruff", "check", *TARGET_LINT_PATHS),
        CHECK_RUFF_FORMAT: (python, MODULE_FLAG, "ruff", "format", "--check", *TARGET_LINT_PATHS),
        FRAMEWORK_VERIFY: (python, engine, *VERIFY_OFFLINE_ARGS),
        CHECK_MYPY: (python, MODULE_FLAG, "mypy", SOURCE_DIR, "--ignore-missing-imports"),
        CHECK_BANDIT: (*bandit_head, "-x", "src/_version.py", "-f", "txt", "-o", bandit_report),
        DETECT_SECRETS: (*detect_secrets_head(), *SHORT_FILE_LIST),
        CHECK_PYTEST: (python, run_tests, "--workers", "auto", "--coverage", "--junit", junit_report),
        CHECK_HOOK_SUITE: (python, MODULE_FLAG, "pytest", hook_tests, "-q", "-o", "addopts=", "-p", "no:cacheprovider"),
        CHECK_E2E: (python, run_tests, E2E_TESTS_PATH, "-o", "addopts="),
    }


def listing(output: str) -> dict[str, tuple[str, ...]]:
    """`main --list`'s check lines as argv, by check name: each `  <name>: <command>` line, its command split as a
    POSIX shell splits it, which inverts the `shlex.join` that run_checks' `listed` prints."""
    commands: dict[str, tuple[str, ...]] = {}
    for line in output.splitlines():
        if line.startswith(LIST_INDENT):
            name, _, command = line[len(LIST_INDENT) :].partition(LIST_SEPARATOR)
            commands[name] = tuple(shlex.split(s=command))
    return commands


def mismatches(found: dict[str, tuple[str, ...]], expected: dict[str, tuple[str, ...]]) -> dict[str, object]:
    """Every check whose argv in `found` is not the one `expected` holds, by name: (found, expected)."""
    names = sorted(set(found) | set(expected))
    return {name: (found.get(name), expected.get(name)) for name in names if found.get(name) != expected.get(name)}


def run_checks_main(argv: Sequence[str]) -> object:
    """`run_checks.main(argv=argv)` in the working directory: its return value, or the code of a SystemExit it
    raised."""
    try:
        return run_checks.main(argv=list(argv))
    except SystemExit as exit_request:
        return exit_request.code


def path_texts(path: Path) -> set[str]:
    """The texts by which a message may name `path`: as given and resolved, each in the platform's and the `/` form."""
    return {text for form in (path, path.resolve()) for text in (str(form), form.as_posix())}


def names_path(text: str, path: Path) -> bool:
    """Whether `text` names `path` in one of its path_texts."""
    return any(form in text for form in path_texts(path=path))


def test_configured_list_names_the_framework_files_under_the_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #182 AC-2.1, AC-2.2, AC-4.2 (design D3, D7): from a checkout whose root record names a usable framework
    root, `--list` names scripts/run_tests.py, the junit and bandit reports, the hook tests and the engine by the
    root's absolute `/` paths, and the lint and bandit paths, the e2e tests, pyproject.toml, the baseline and the
    tracked files as the checkout's, relative. Isolated again with the counting stand-in, `main` calls
    `framework_settings.framework_roots` once."""
    target = make_checkout(base=tmp_path)
    framework = make_framework_root(base=tmp_path).as_posix()
    write_root_record(target=target, value=framework)
    expected = expected_commands(framework=framework)
    isolate(monkeypatch=monkeypatch, project=target, files=SHORT_FILE_LIST, recorder=CallRecorder())
    capsys.readouterr()
    code = run_checks_main(argv=[LIST_FLAG])
    listed = listing(output=capsys.readouterr().out)
    assert listed == expected, (
        f"--list from a checkout whose root record names {framework} does not name the framework's files under that "
        f"root and the checkout's own paths relative; (listed, expected) by check: "
        f"{mismatches(found=listed, expected=expected)}"
    )
    assert code == 0, f"`run_checks {LIST_FLAG}` from a configured checkout exited {code}"
    roots_calls: list[dict[str, object]] = []
    isolate(
        monkeypatch=monkeypatch, project=target, files=SHORT_FILE_LIST, recorder=CallRecorder(), roots_calls=roots_calls
    )
    code = run_checks_main(argv=[LIST_FLAG])
    assert len(roots_calls) == 1, (
        f"main called framework_settings.framework_roots {len(roots_calls)} times in one run: {roots_calls}"
    )
    assert code == 0, f"`run_checks {LIST_FLAG}` with the counting stand-in exited {code}"
    assert listing(output=capsys.readouterr().out) == expected, "the counting stand-in changed the listing"


def test_configured_run_starts_every_check_on_the_framework_files_under_the_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #182 AC-2.1, AC-2.2 (design D7): a run of every group from a configured checkout starts each check once,
    in inventory order, with the framework's files under the root and the checkout's own paths relative, each command
    in the checkout; the per-group JSON reports land in the root's reports/, and the checkout gets no reports/."""
    target = make_checkout(base=tmp_path)
    root = make_framework_root(base=tmp_path)
    write_root_record(target=target, value=root.as_posix())
    expected = expected_commands(framework=root.as_posix())
    recorder = DirectoryRecorder()
    isolate(monkeypatch=monkeypatch, project=target, files=SHORT_FILE_LIST, recorder=recorder)
    argv = [part for group in RUN_GROUPS for part in (GROUP_FLAG, group)]
    code = run_checks_main(argv=argv)
    output = capsys.readouterr().out
    started = dict(zip(expected, recorder.calls))
    assert recorder.calls == list(expected.values()), (
        f"a run of {' '.join(argv)} from a checkout whose root record names {root.as_posix()} started "
        f"{len(recorder.calls)} command(s), not the framework's files under that root and the checkout's own paths "
        f"relative; (started, expected) by check: {mismatches(found=started, expected=expected)}\n{output}"
    )
    assert code == 0, f"every command exited 0, yet the run exited {code}:\n{output}"
    directories = {directory.resolve() for directory in recorder.directories}
    assert directories == {target.resolve()}, f"the commands started in {directories}, not in the checkout {target}"
    reports = root / REPORTS_DIR_NAME
    names = [GROUP_REPORT_NAME.format(group=group) for group in RUN_GROUPS]
    absent = [name for name in names if not (reports / name).is_file()]
    assert absent == [], f"the run wrote none of {absent} under {reports}:\n{output}"
    assert not (target / REPORTS_DIR_NAME).exists(), f"the run wrote {target / REPORTS_DIR_NAME}:\n{output}"


def test_a_root_record_naming_a_missing_directory_refuses_before_any_check(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-3.1 (design D3, D7): a root record naming a missing directory makes a run exit 2 before any check
    starts or any report is written, with a message that names the record and that directory."""
    caplog.set_level(level=logging.DEBUG)
    target = make_checkout(base=tmp_path)
    missing = tmp_path / MISSING_ROOT_NAME
    record = write_root_record(target=target, value=missing.as_posix())
    recorder = CallRecorder()
    isolate(monkeypatch=monkeypatch, project=target, files=SHORT_FILE_LIST, recorder=recorder)
    capsys.readouterr()
    code = run_checks_main(argv=[])
    streams = capsys.readouterr()
    assert code == ROOT_REFUSAL_EXIT, (
        f"a run from a checkout whose root record names the missing {missing.as_posix()} exited {code}, not "
        f"{ROOT_REFUSAL_EXIT}, after starting {len(recorder.calls)} command(s):\n{streams.out}{streams.err}"
    )
    assert recorder.calls == [], f"the refused run started {recorder.calls}"
    status = [line for line in streams.out.splitlines() if line.startswith(STATUS_LINE_PREFIX)]
    assert status == [], f"the refused run reported checks: {status}"
    message = streams.err + caplog.text
    assert names_path(text=message, path=record), f"the refusal does not name the record {record}: {message!r}"
    assert names_path(text=message, path=missing), f"the refusal does not name the directory {missing}: {message!r}"
    assert not (target / REPORTS_DIR_NAME).exists(), f"the refused run wrote {target / REPORTS_DIR_NAME}"
    assert not missing.exists(), f"the refused run created {missing}"


def test_a_checkout_without_a_root_record_lists_todays_relative_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #182 UB-1 (design D7, D8): from a checkout whose git directory holds no root record, `--list` names every
    path as today, relative to the working directory, `-o reports/bandit.txt` among them."""
    target = make_checkout(base=tmp_path)
    assert not (target / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME).exists(), "the checkout holds a root record"
    expected = expected_commands(framework=None)
    isolate(monkeypatch=monkeypatch, project=target, files=SHORT_FILE_LIST, recorder=CallRecorder())
    capsys.readouterr()
    code = run_checks_main(argv=[LIST_FLAG])
    output = capsys.readouterr().out
    listed = listing(output=output)
    assert listed == expected, (
        f"--list from a checkout without a root record does not name every path as today; (listed, expected) by "
        f"check: {mismatches(found=listed, expected=expected)}"
    )
    bandit_lines = [line for line in output.splitlines() if line.startswith(BANDIT_LIST_PREFIX)]
    assert len(bandit_lines) == 1 and REPORT_ARGS in bandit_lines[0], (
        f"{REPORT_ARGS!r} is not in the one bandit line of the listing: {bandit_lines}"
    )
    assert code == 0, f"`run_checks {LIST_FLAG}` from a checkout without a root record exited {code}"


# --- Issue #180: the install mode (design D1, § Error handling) -----------------------------------------------------

#: The mode record of issue #177 in a checkout's git common directory, its one member, and the modes it holds.
MODE_RECORD_FILE_NAME = "framework-install-mode.json"
MODE_MEMBER = "mode"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
#: A mode record that is not JSON: its text stops after the member's colon.
MALFORMED_RECORD_BYTES = b'{"mode": '
#: The clone's exclude file, relative to its git common directory.
EXCLUDE_FILE_PATH = Path("info") / "exclude"
#: The marker of a committed install, relative to the project root; read_mode reads only whether it exists.
MARKER_PATH = Path(".claude") / "FRAMEWORK_COMMIT"
#: How run_checks refuses an install mode state that cannot be read (design § Error handling).
MODE_REFUSAL_EXIT = 2
#: The one line run_checks writes on standard error when git names no clone for the working directory (design D1).
NOT_READ_TEMPLATE = "run_checks: the install mode was not read ({reason}); running as the committed install"
NOT_READ_PHRASE = "the install mode was not read"
SUMMARY_FROM_FLAG = "--summary-from"
SUMMARY_DIR_NAME = "summary"
#: The command a summarized result names; `--summary-from` only prints it.
SUMMARY_COMMAND = "python -m ruff check src"
#: The three things `main` does: list the checks, summarize reports, run the checks (AC-6.1).
FORM_LIST = "list"
FORM_SUMMARY = "summary-from"
FORM_RUN = "run"
#: An install_mode whose import raises (design § Error handling): it imports a module that exists nowhere, so the import
#: raises a ModuleNotFoundError naming that module, not install_mode, as a copy whose dependency is missing does.
ABSENT_DEPENDENCY = "install_mode_dependency_that_exists_nowhere"
RAISING_INSTALL_MODE_SOURCE = f"import {ABSENT_DEPENDENCY}\n"
RAISING_MODULE_DIR_NAME = "raising-install-mode"
#: An install_mode whose import raises an exception that is no ModuleNotFoundError (issue #180 AC-6.2, mutant M2-03),
#: and the refusal run_checks writes for it, written out.
RUNTIME_ERROR_TEXT = "the install_mode stand-in fails at import"
RUNTIME_ERROR_INSTALL_MODE_SOURCE = f"raise RuntimeError({RUNTIME_ERROR_TEXT!r})\n"
RUNTIME_ERROR_MODULE_DIR_NAME = "runtime-error-install-mode"
RUNTIME_ERROR_REFUSAL = (
    "the install mode cannot be read: importing install_mode raised RuntimeError: "
    "the install_mode stand-in fails at import"
)


def mode_record_bytes(mode: str) -> bytes:
    """A mode record holding `mode`, in the `json.dumps` form; read_mode ignores the layout."""
    return json.dumps(obj={MODE_MEMBER: mode}).encode(encoding=UTF8)


def write_mode_record(target: Path, data: bytes) -> Path:
    """`data` as the mode record in `target`'s git directory, its git common directory: the record's path."""
    record = target / GIT_DIR_NAME / MODE_RECORD_FILE_NAME
    record.write_bytes(data=data)
    return record


def write_summary_report(directory: Path) -> None:
    """One passing check's per-group JSON report in `directory`, in the form write_reports writes, for
    `--summary-from`."""
    result = run_checks.Result(
        group=LINT_GROUP, name=CHECK_RUFF_CHECK, command=SUMMARY_COMMAND, returncode=0, seconds=0.0
    )
    report = directory / GROUP_REPORT_NAME.format(group=LINT_GROUP)
    write_text_file(path=report, text=json.dumps(obj=[asdict(result)]))


def hide_install_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    """For the rest of the test, `import install_mode` raises a ModuleNotFoundError naming install_mode, as it does
    beside a run_checks with no scripts/install_mode.py: the import system raises it for a name sys.modules maps to
    None. `modules` is sys.modules typed so that it may be given None."""
    modules: Mapping[str, object] = sys.modules
    monkeypatch.setitem(dic=modules, name=INSTALL_MODE_MODULE, value=None)


@dataclass(frozen=True)
class ModeRead:
    """One call of the counting read_mode stand-in: the root of the clone it was given, what the run had written to
    standard output and standard error before it, and the commands it had started."""

    root: Path
    out: str
    err: str
    started: tuple[tuple[str, ...], ...]


def count_mode_reads(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    recorder: CallRecorder,
    reads: list[ModeRead],
) -> None:
    """Wrap `install_mode.read_mode` for the rest of the test in a counting stand-in that appends a ModeRead to `reads`
    for each call, taking what was printed before it from `capsys` and what was started from `recorder`, and then
    delegates to the real function (issue #180, AC-6.1)."""
    original: Callable[..., object] = install_mode.read_mode

    def counting_read_mode(*, clone: Any) -> object:
        before = capsys.readouterr()
        reads.append(ModeRead(root=Path(clone.root), out=before.out, err=before.err, started=tuple(recorder.calls)))
        return original(clone=clone)

    monkeypatch.setattr(target=install_mode, name="read_mode", value=counting_read_mode)


@pytest.mark.parametrize("mode", [pytest.param(None, id="no-record"), pytest.param(MODE_NO_COMMIT, id="no-commit")])
@pytest.mark.parametrize("form", [FORM_LIST, FORM_SUMMARY, FORM_RUN])
def test_the_mode_is_read_once_before_any_check(
    form: str,
    mode: str | None,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Issue #180 AC-6.1 (design D1): under `--list`, `--summary-from` and a run, `main` calls `install_mode.read_mode`
    once, on the clone of the working directory, before it has printed anything or started any command; with no
    record (the committed install) and with a `no-commit` one."""
    target = make_checkout(base=tmp_path)
    if mode is not None:
        write_mode_record(target=target, data=mode_record_bytes(mode=mode))
    summary = tmp_path / SUMMARY_DIR_NAME
    write_summary_report(directory=summary)
    argv = {FORM_LIST: [LIST_FLAG], FORM_SUMMARY: [SUMMARY_FROM_FLAG, str(summary)], FORM_RUN: []}[form]
    recorder = CallRecorder()
    isolate(monkeypatch=monkeypatch, project=target, files=SHORT_FILE_LIST, recorder=recorder)
    reads: list[ModeRead] = []
    count_mode_reads(monkeypatch=monkeypatch, capsys=capsys, recorder=recorder, reads=reads)
    capsys.readouterr()
    run_checks_main(argv=argv)
    output = capsys.readouterr().out
    command = shlex.join(["run_checks", *argv])
    assert len(reads) == 1, (
        f"`{command}` called install_mode.read_mode {len(reads)} times, not once, after starting "
        f"{len(recorder.calls)} command(s):\n{output}"
    )
    read = reads[0]
    assert read.root.resolve() == target.resolve(), (
        f"`{command}` read the install mode of {read.root}, not of the working directory {target}"
    )
    assert (read.out, read.err) == ("", ""), (
        f"`{command}` printed before it read the install mode: stdout {read.out!r}, stderr {read.err!r}"
    )
    assert read.started == (), f"`{command}` started {read.started} before it read the install mode"


class RefusalSetup(Protocol):
    """Makes the install mode state of `target` unreadable, `scratch` a directory outside it for files of its own, and
    returns the texts of which the refusal must name one."""

    def __call__(self, *, target: Path, scratch: Path, monkeypatch: pytest.MonkeyPatch) -> set[str]: ...


def malformed_record(*, target: Path, scratch: Path, monkeypatch: pytest.MonkeyPatch) -> set[str]:
    """A mode record that is not JSON: the refusal names the record."""
    record = write_mode_record(target=target, data=MALFORMED_RECORD_BYTES)
    return path_texts(path=record)


def directory_at_the_exclude_file(*, target: Path, scratch: Path, monkeypatch: pytest.MonkeyPatch) -> set[str]:
    """The no-commit mode, with a directory where the clone's exclude file belongs, so the hidden paths cannot be read:
    the refusal names the exclude file."""
    write_mode_record(target=target, data=mode_record_bytes(mode=MODE_NO_COMMIT))
    exclude = target / GIT_DIR_NAME / EXCLUDE_FILE_PATH
    exclude.mkdir(parents=True)
    return path_texts(path=exclude)


def directory_named_pyproject(*, target: Path, scratch: Path, monkeypatch: pytest.MonkeyPatch) -> set[str]:
    """The no-commit mode, with a directory where the target's pyproject.toml belongs: a configuration file of design D3
    that exists and cannot be read (design § Error handling). The refusal names that file."""
    write_mode_record(target=target, data=mode_record_bytes(mode=MODE_NO_COMMIT))
    pyproject = target / PYPROJECT
    pyproject.unlink()
    pyproject.mkdir()
    return {PYPROJECT, *path_texts(path=pyproject)}


def install_mode_whose_import_raises(*, target: Path, scratch: Path, monkeypatch: pytest.MonkeyPatch) -> set[str]:
    """An install_mode whose import raises a ModuleNotFoundError that names another module, first on sys.path and with
    sys.modules holding no install_mode, so `import install_mode` runs it: the refusal names the module it missed."""
    module_dir = scratch / RAISING_MODULE_DIR_NAME
    write_text_file(path=module_dir / INSTALL_MODE_SCRIPT.name, text=RAISING_INSTALL_MODE_SOURCE)
    monkeypatch.delitem(dic=sys.modules, name=INSTALL_MODE_MODULE)
    monkeypatch.syspath_prepend(path=str(module_dir))
    return {ABSENT_DEPENDENCY}


def install_mode_whose_import_raises_a_runtime_error(
    *, target: Path, scratch: Path, monkeypatch: pytest.MonkeyPatch
) -> set[str]:
    """Issue #180 AC-6.2 (design § Error handling, mutant M2-03): an install_mode whose import raises a RuntimeError,
    no ModuleNotFoundError, first on sys.path and with sys.modules holding no install_mode, so `import install_mode`
    runs it: the run is refused, not run as the committed install, and the refusal is RUNTIME_ERROR_REFUSAL."""
    module_dir = scratch / RUNTIME_ERROR_MODULE_DIR_NAME
    write_text_file(path=module_dir / INSTALL_MODE_SCRIPT.name, text=RUNTIME_ERROR_INSTALL_MODE_SOURCE)
    monkeypatch.delitem(dic=sys.modules, name=INSTALL_MODE_MODULE)
    monkeypatch.syspath_prepend(path=str(module_dir))
    return {RUNTIME_ERROR_REFUSAL}


@pytest.mark.parametrize(
    "make_unreadable",
    [
        pytest.param(malformed_record, id="malformed-record"),
        pytest.param(directory_at_the_exclude_file, id="directory-at-the-exclude-file"),
        pytest.param(directory_named_pyproject, id="directory-named-pyproject-toml"),
        pytest.param(install_mode_whose_import_raises, id="install-mode-import-raises"),
        pytest.param(install_mode_whose_import_raises_a_runtime_error, id="install-mode-import-raises-a-runtime-error"),
    ],
)
def test_an_unreadable_state_refuses_before_any_check(
    make_unreadable: RefusalSetup,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #180 AC-6.2 (design D1, § Error handling): an install mode state that cannot be read makes a run exit 2
    with the reason on standard error, before any check starts or any report is written."""
    caplog.set_level(level=logging.DEBUG)
    target = make_checkout(base=tmp_path)
    recorder = CallRecorder()
    isolate(monkeypatch=monkeypatch, project=target, files=SHORT_FILE_LIST, recorder=recorder)
    reasons = make_unreadable(target=target, scratch=tmp_path, monkeypatch=monkeypatch)
    capsys.readouterr()
    code = run_checks_main(argv=[])
    streams = capsys.readouterr()
    assert code == MODE_REFUSAL_EXIT, (
        f"a run whose install mode state cannot be read exited {code}, not {MODE_REFUSAL_EXIT}, after starting "
        f"{len(recorder.calls)} command(s):\n{streams.out}{streams.err}"
    )
    assert recorder.calls == [], f"the refused run started {recorder.calls}"
    status = [line for line in streams.out.splitlines() if line.startswith(STATUS_LINE_PREFIX)]
    assert status == [], f"the refused run reported checks: {status}"
    message = streams.err + caplog.text
    assert any(reason in message for reason in reasons), f"the refusal names none of {sorted(reasons)}: {message!r}"
    assert not (target / REPORTS_DIR_NAME).exists(), f"the refused run wrote {target / REPORTS_DIR_NAME}"


@dataclass(frozen=True)
class CommittedCase:
    """A checkout for test_committed_states_list_todays_commands: the mode its record holds (None: no record), whether
    it holds the marker, whether it has its `.git` directory, and whether install_mode is absent beside run_checks."""

    record: str | None = None
    marker: bool = False
    git: bool = True
    module_absent: bool = False


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(CommittedCase(record=MODE_COMMITTED), id="record-committed"),
        pytest.param(CommittedCase(marker=True), id="marker-and-no-record"),
        pytest.param(CommittedCase(), id="neither"),
        pytest.param(CommittedCase(record=MODE_NO_COMMIT, module_absent=True), id="install-mode-absent"),
        pytest.param(CommittedCase(git=False), id="not-a-git-repository"),
    ],
)
def test_committed_states_list_todays_commands(
    case: CommittedCase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #180 AC-6.3, UB-1 (design D1): a record `committed`, a marker and no record, neither, an absent
    install_mode (beside a `no-commit` record it cannot read) and a project git names no clone for are each the
    committed install: `--list` prints the commands of CHECKS as today. Only the last writes a line on standard error,
    once, naming why the mode was not read."""
    caplog.set_level(level=logging.DEBUG)
    target = make_checkout(base=tmp_path)
    if case.record is not None:
        write_mode_record(target=target, data=mode_record_bytes(mode=case.record))
    if case.marker:
        write_text_file(path=target / MARKER_PATH, text=EMPTY_FILE_TEXT)
    if not case.git:
        (target / GIT_DIR_NAME).rmdir()
    expected = expected_commands(framework=None)
    isolate(monkeypatch=monkeypatch, project=target, files=SHORT_FILE_LIST, recorder=CallRecorder())
    if case.module_absent:
        hide_install_mode(monkeypatch=monkeypatch)
    capsys.readouterr()
    code = run_checks_main(argv=[LIST_FLAG])
    streams = capsys.readouterr()
    listed = listing(output=streams.out)
    assert listed == expected, (
        f"--list in the committed state {case} does not print the commands of CHECKS as today; (listed, expected) by "
        f"check: {mismatches(found=listed, expected=expected)}"
    )
    assert code == 0, f"`run_checks {LIST_FLAG}` in the committed state {case} exited {code}"
    message = streams.err + caplog.text
    if case.git:
        assert NOT_READ_PHRASE not in message, f"the committed state {case} wrote a not-read line: {message!r}"
    else:
        line = NOT_READ_TEMPLATE.format(reason=NO_CLONE_REASON)
        assert message.count(line) == 1, f"a project git names no clone for did not write {line!r} once: {message!r}"


# --- Issue #180: the no-commit inventory (design D2 to D8) ---------------------------------------------------------

#: The checks the no-commit mode adds (design D5): the framework halves of the two ruff checks and of bandit.
CHECK_RUFF_CHECK_FRAMEWORK = "ruff-check-framework"
CHECK_RUFF_FORMAT_FRAMEWORK = "ruff-format-framework"
CHECK_BANDIT_FRAMEWORK = "bandit-framework"
FRAMEWORK_HALVES = (CHECK_RUFF_CHECK_FRAMEWORK, CHECK_RUFF_FORMAT_FRAMEWORK, CHECK_BANDIT_FRAMEWORK)
#: The checks that judge the target's source (design D5); each is a note where the target configures its tool nowhere.
TARGET_HALVES = (CHECK_RUFF_CHECK, CHECK_RUFF_FORMAT, CHECK_MYPY, CHECK_BANDIT, DETECT_SECRETS)
#: D5's rows, by group.
NO_COMMIT_ROWS: dict[str, tuple[str, ...]] = {
    LINT_GROUP: (
        CHECK_RUFF_CHECK,
        CHECK_RUFF_FORMAT,
        CHECK_RUFF_CHECK_FRAMEWORK,
        CHECK_RUFF_FORMAT_FRAMEWORK,
        FRAMEWORK_VERIFY,
    ),
    TYPES_GROUP: (CHECK_MYPY,),
    SECURITY_GROUP: (CHECK_BANDIT, CHECK_BANDIT_FRAMEWORK, DETECT_SECRETS),
    TESTS_GROUP: (CHECK_PYTEST, CHECK_HOOK_SUITE),
    E2E_GROUP: (CHECK_E2E,),
}
#: The modules `python -m` runs for the checks, beside HOOK_MODULE.
RUFF_MODULE = "ruff"
MYPY_MODULE = "mypy"
BANDIT_MODULE = "bandit"
PYTEST_MODULE = "pytest"
#: The options D4 and D5 name.
NO_FIX = "--no-fix"
NO_FIX_ONLY = "--no-fix-only"
FIX = "--fix"
FIX_ONLY = "--fix-only"
FORMAT_CHECK = "--check"
ISOLATED = "--isolated"
CONFIG_OPTION = "--config"
EXTEND_EXCLUDE_PREFIX = "--extend-exclude="
MYPY_EXCLUDE_PREFIX = "--exclude="
IGNORE_MISSING_IMPORTS = "--ignore-missing-imports"
BANDIT_SKIP_OPTION = "-s"
BANDIT_CONFIG_OPTION = "-c"
BANDIT_INI_OPTION = "--ini"
BANDIT_RECURSIVE_OPTION = "-r"
BANDIT_EXCLUDE_OPTION = "-x"
BANDIT_LIST_SEPARATOR = ","
REPORT_OPTION = "-o"
BASELINE_OPTION = "--baseline"
JUNIT_OPTION = "--junit"
#: The exclusion of the framework's profile no target half carries (design D5).
VERSION_FILE = "src/_version.py"
#: The ruff subcommands D5 writes: the target halves' check and format, and the framework half's check.
RUFF_CHECK_TARGET_SUBCOMMAND = ("check", NO_FIX, NO_FIX_ONLY)
RUFF_CHECK_FRAMEWORK_SUBCOMMAND = ("check", NO_FIX)
RUFF_FORMAT_SUBCOMMAND = ("format", FORMAT_CHECK)
#: The files of design D3 and D5 at the project root, and the reports the no-commit mode adds under `reports/` (D7).
BANDIT_INI_FILE = ".bandit"
TARGET_BASELINE = ".secrets.baseline"
NESTED_BASELINE = "config/.secrets.baseline"
BASELINE_COPY_PATH = f"{REPORTS_DIR_NAME}/secrets.baseline"
BANDIT_FRAMEWORK_REPORT_PATH = f"{REPORTS_DIR_NAME}/bandit-framework.txt"
#: The lines of a hidden install's exclude file that name no hidden path under a check's paths (design D2): a comment,
#: unanchored cache lines, the reports directory, a directory outside every check's paths and one that does not exist.
EXCLUDE_NOISE_LINES = (
    "# the hidden install (issue #177)",
    "__pycache__/",
    ".ruff_cache/",
    "/reports/",
    "/.claude",
    "/venv",
)
#: make_no_commit_checkout's hidden paths: two framework files under `scripts`, both made by make_checkout, so H and F
#: of LINT_PATHS and of BANDIT_PATHS are these two, in this order, and H of (`src`,) is empty.
STANDARD_HIDDEN = (ENGINE_SCRIPT, RUN_TESTS_PATH)
STANDARD_ENTRIES = tuple(f"/{path}" for path in STANDARD_HIDDEN)
#: A pyproject.toml declaring no table, and one whose tables configure ruff, mypy and bandit (design D3).
NO_TABLE_PYPROJECT_TEXT = "# the target's own pyproject.toml: it declares no table\n"
RUFF_TABLE_TEXT = "[tool.ruff]\nline-length = 100\n"
MYPY_TABLE_TEXT = "[tool.mypy]\nstrict = true\n"
BANDIT_TABLE_TEXT = '[tool.bandit]\nexclude_dirs = ["build"]\n'
CONFIGURED_PYPROJECT_TEXT = f"{RUFF_TABLE_TEXT}\n{MYPY_TABLE_TEXT}\n{BANDIT_TABLE_TEXT}"
#: The audited entry the target's baseline records: a finding the target judged to be no secret.
BASELINE_FIELD_VERSION = "version"
BASELINE_FIELD_PLUGINS = "plugins_used"
BASELINE_FIELD_FILTERS = "filters_used"
BASELINE_FIELD_RESULTS = "results"
BASELINE_FIELD_GENERATED = "generated_at"
PLUGIN_FIELD_NAME = "name"
RESULT_FIELD_TYPE = "type"
RESULT_FIELD_FILENAME = "filename"
RESULT_FIELD_HASH = "hashed_secret"
RESULT_FIELD_VERIFIED = "is_verified"
RESULT_FIELD_LINE = "line_number"
RESULT_FIELD_AUDIT = "is_secret"
BASELINE_VERSION = "1.5.0"
BASELINE_GENERATED = "2026-12-31T00:00:00Z"
AUDITED_PLUGIN = "KeywordDetector"
AUDITED_TYPE = "Secret Keyword"
AUDITED_FILE = "config/app.ini"
AUDITED_VALUE = "a value the target audited"
HASH_NAME = "sha1"
JSON_INDENT = 2
#: What a recorder writes to the baseline a detect-secrets command names, as the hook saves an updated baseline; and a
#: copy left in `reports/` by an earlier run.
REWRITTEN_BASELINE_BYTES = b'{"rewritten": "by the hook"}\n'
STALE_COPY_BYTES = b'{"stale": "copy of an earlier run"}\n'
#: How detect-secrets exits after rewriting the baseline it was given, having found no new secret (design D5).
BASELINE_UPDATED_EXIT = 3
FINDING_EXIT = 1
#: A note (design D5): `PY -c print(<message>)`, as `e2e_argv` prints one.
NOTE_FLAG = "-c"
PRINT_FUNCTION = "print"
NOTE_ARGV_LENGTH = 3
#: How run_check reports a check it skips, and where emit_summary's summary starts.
SKIP_PREFIX = "--- SKIP {check}: "
FAIL_LINE_PREFIX = "--- FAIL "
SUMMARY_HEADING = "CHECK SUMMARY"
FAILED_BLOCK_ONE = "=== FAILED CHECKS (1) ==="
#: A `--- RUN` line, its check's name captured.
RUN_LINE_NAME = "name"
RUN_LINE = re.compile(pattern=rf"^--- RUN  [^/\s]+/(?P<{RUN_LINE_NAME}>[^:\s]+): ")


def baseline_bytes() -> bytes:
    """A `.secrets.baseline` in today's shape recording one audited entry; its hash is computed here, as
    `PotentialSecret.hash_secret` computes one, so this file holds no hash literal."""
    digest = hashlib.new(name=HASH_NAME, data=AUDITED_VALUE.encode(encoding=UTF8), usedforsecurity=False).hexdigest()
    result: dict[str, object] = {
        RESULT_FIELD_TYPE: AUDITED_TYPE,
        RESULT_FIELD_FILENAME: AUDITED_FILE,
        RESULT_FIELD_HASH: digest,
        RESULT_FIELD_VERIFIED: False,
        RESULT_FIELD_LINE: 1,
        RESULT_FIELD_AUDIT: False,
    }
    document: dict[str, object] = {
        BASELINE_FIELD_VERSION: BASELINE_VERSION,
        BASELINE_FIELD_PLUGINS: [{PLUGIN_FIELD_NAME: AUDITED_PLUGIN}],
        BASELINE_FIELD_FILTERS: [],
        BASELINE_FIELD_RESULTS: {AUDITED_FILE: [result]},
        BASELINE_FIELD_GENERATED: BASELINE_GENERATED,
    }
    return (json.dumps(obj=document, indent=JSON_INDENT) + "\n").encode(encoding=UTF8)


BASELINE_TEXT = baseline_bytes().decode(encoding=UTF8)


def mypy_pattern(path: str) -> str:
    """The pattern mypy's `--exclude=` is given for the hidden path `path` (design D4): `^<path>/?$`, regex-escaped."""
    return f"^{re.escape(pattern=path)}/?$"


def config_pairs() -> tuple[str, ...]:
    """`--config <pair>` for each pair of the framework's ruff profile, in FRAMEWORK_RUFF_SETTINGS' order (D4)."""
    return tuple(part for pair in run_checks.FRAMEWORK_RUFF_SETTINGS for part in (CONFIG_OPTION, pair))


def target_ruff_argv(subcommand: Sequence[str], excluded: Sequence[str]) -> tuple[str, ...]:
    """A ruff target half (design D5): `subcommand`, one `--extend-exclude=` token per path of `excluded`, then the
    existing LINT_PATHS of make_checkout."""
    exclusions = tuple(f"{EXTEND_EXCLUDE_PREFIX}{path}" for path in excluded)
    return (run_checks.PY, MODULE_FLAG, RUFF_MODULE, *subcommand, *exclusions, *TARGET_LINT_PATHS)


def target_mypy_argv(excluded: Sequence[str]) -> tuple[str, ...]:
    """mypy's target half (design D4, D5): `src`, then one `--exclude=` pattern per path of `excluded`."""
    patterns = tuple(f"{MYPY_EXCLUDE_PREFIX}{mypy_pattern(path=path)}" for path in excluded)
    return (run_checks.PY, MODULE_FLAG, MYPY_MODULE, SOURCE_DIR, *patterns)


def target_bandit_argv(
    *, framework: str | None, pyproject: bool, ini: bool, excluded: Sequence[str]
) -> tuple[str, ...]:
    """bandit's target half (design D5): `-c pyproject.toml` when `pyproject`, `--ini .bandit` when `ini`, the existing
    BANDIT_PATHS of make_checkout, `-x` with `excluded` comma-joined when it is not empty, and the report under the
    framework root `framework` (framework_file)."""
    config = (BANDIT_CONFIG_OPTION, PYPROJECT) if pyproject else ()
    ini_file = (BANDIT_INI_OPTION, BANDIT_INI_FILE) if ini else ()
    exclusion = (BANDIT_EXCLUDE_OPTION, BANDIT_LIST_SEPARATOR.join(excluded)) if excluded else ()
    report = framework_file(framework=framework, relative=BANDIT_REPORT_PATH)
    head = (
        run_checks.PY,
        MODULE_FLAG,
        BANDIT_MODULE,
        *config,
        *ini_file,
        BANDIT_RECURSIVE_OPTION,
        *TARGET_BANDIT_PATHS,
    )
    return (*head, *exclusion, "-f", "txt", REPORT_OPTION, report)


def framework_ruff_head(subcommand: Sequence[str]) -> tuple[str, ...]:
    """A ruff framework half's leading arguments (design D4, D5): `subcommand`, `--isolated` and the profile's pairs."""
    return (run_checks.PY, MODULE_FLAG, RUFF_MODULE, *subcommand, ISOLATED, *config_pairs())


def framework_bandit_head(framework: str | None) -> tuple[str, ...]:
    """bandit's framework half's leading arguments (design D4, D5): the skips as one `-s` list, no `-c`, `--ini` or
    `-r`, and its report under the framework root `framework`."""
    skips = BANDIT_LIST_SEPARATOR.join(run_checks.FRAMEWORK_BANDIT_SKIPS)
    report = framework_file(framework=framework, relative=BANDIT_FRAMEWORK_REPORT_PATH)
    return (run_checks.PY, MODULE_FLAG, BANDIT_MODULE, BANDIT_SKIP_OPTION, skips, "-f", "txt", REPORT_OPTION, report)


def framework_heads(framework: str | None) -> dict[str, tuple[str, tuple[str, ...]]]:
    """Each framework half's group and leading arguments, the part every batch of it repeats, by check name."""
    return {
        CHECK_RUFF_CHECK_FRAMEWORK: (LINT_GROUP, framework_ruff_head(subcommand=RUFF_CHECK_FRAMEWORK_SUBCOMMAND)),
        CHECK_RUFF_FORMAT_FRAMEWORK: (LINT_GROUP, framework_ruff_head(subcommand=RUFF_FORMAT_SUBCOMMAND)),
        CHECK_BANDIT_FRAMEWORK: (SECURITY_GROUP, framework_bandit_head(framework=framework)),
    }


def detect_secrets_copy_head(framework: str | None) -> tuple[str, ...]:
    """The secret scan's leading arguments in the no-commit mode (design D5): the copy of the baseline under the
    framework root `framework`'s reports/."""
    copy_path = framework_file(framework=framework, relative=BASELINE_COPY_PATH)
    return (run_checks.PY, MODULE_FLAG, HOOK_MODULE, BASELINE_OPTION, copy_path)


def no_commit_commands(framework: str | None, scanned: Sequence[str]) -> dict[str, tuple[str, ...]]:
    """Every check's argv in the no-commit mode, D5's rows written out, by check name, in a checkout as
    make_no_commit_checkout makes one by default (STANDARD_HIDDEN; ruff, mypy and bandit configured; a baseline): the
    framework's files under the root `framework` by framework_file, the rows D5 leaves unchanged as expected_commands
    writes them, and `scanned` the target's tracked files."""
    today = expected_commands(framework=framework)
    hidden = STANDARD_HIDDEN
    return {
        CHECK_RUFF_CHECK: target_ruff_argv(subcommand=RUFF_CHECK_TARGET_SUBCOMMAND, excluded=hidden),
        CHECK_RUFF_FORMAT: target_ruff_argv(subcommand=RUFF_FORMAT_SUBCOMMAND, excluded=hidden),
        CHECK_RUFF_CHECK_FRAMEWORK: (*framework_ruff_head(subcommand=RUFF_CHECK_FRAMEWORK_SUBCOMMAND), *hidden),
        CHECK_RUFF_FORMAT_FRAMEWORK: (*framework_ruff_head(subcommand=RUFF_FORMAT_SUBCOMMAND), *hidden),
        FRAMEWORK_VERIFY: today[FRAMEWORK_VERIFY],
        CHECK_MYPY: target_mypy_argv(excluded=()),
        CHECK_BANDIT: target_bandit_argv(framework=framework, pyproject=True, ini=False, excluded=hidden),
        CHECK_BANDIT_FRAMEWORK: (*framework_bandit_head(framework=framework), *hidden),
        DETECT_SECRETS: (*detect_secrets_copy_head(framework=framework), *scanned),
        CHECK_PYTEST: today[CHECK_PYTEST],
        CHECK_HOOK_SUITE: today[CHECK_HOOK_SUITE],
        CHECK_E2E: (run_checks.PY, framework_file(framework=framework, relative=RUN_TESTS_PATH), E2E_TESTS_PATH),
    }


def write_exclude_file(target: Path, entries: Sequence[str]) -> None:
    """The clone's exclude file in `target`'s git directory: EXCLUDE_NOISE_LINES, then `entries`, one per line."""
    lines = (*EXCLUDE_NOISE_LINES, *entries)
    write_text_file(path=target / GIT_DIR_NAME / EXCLUDE_FILE_PATH, text="".join(f"{line}\n" for line in lines))


def make_no_commit_checkout(
    *,
    base: Path,
    entries: Sequence[str] = STANDARD_ENTRIES,
    pyproject_text: str = CONFIGURED_PYPROJECT_TEXT,
    baseline: bool = True,
    files: Sequence[str] = (),
) -> Path:
    """make_checkout's checkout in the no-commit mode: `pyproject_text` as its pyproject.toml, baseline_bytes as its
    `.secrets.baseline` when `baseline`, each of `files` written empty, a `no-commit` mode record, and an exclude file
    holding `entries` (write_exclude_file). Everything exists before `main` reads the hidden paths."""
    target = make_checkout(base=base)
    write_text_file(path=target / PYPROJECT, text=pyproject_text)
    if baseline:
        (target / TARGET_BASELINE).write_bytes(data=baseline_bytes())
    for relative in files:
        write_text_file(path=target / relative, text=EMPTY_FILE_TEXT)
    write_mode_record(target=target, data=mode_record_bytes(mode=MODE_NO_COMMIT))
    write_exclude_file(target=target, entries=entries)
    return target


def printed_literal(source: str) -> object:
    """What `source` prints when it is one `print(<literal>)` call: the literal; None for any other source."""
    try:
        call = ast.parse(source=source, mode="eval").body
    except SyntaxError:
        return None
    if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != PRINT_FUNCTION:
        return None
    if len(call.args) != 1 or call.keywords:
        return None
    try:
        return ast.literal_eval(node_or_string=call.args[0])
    except ValueError:
        return None


def note_message(argv: Sequence[str]) -> str | None:
    """The message of a note (design D5), a `PY -c print(<message>)` command; None for any other command."""
    if len(argv) != NOTE_ARGV_LENGTH or argv[0] != run_checks.PY or argv[1] != NOTE_FLAG:
        return None
    message = printed_literal(source=argv[2])
    return message if isinstance(message, str) else None


@dataclass
class NoteEchoingRecorder(CallRecorder):
    """A CallRecorder that writes each note's message to standard output, as the child `PY -c print(<message>)` writes
    it to the stdout it inherits, so the output reads as a pipeline log does."""

    def __call__(self, args: Sequence[str], **kwargs: object) -> int:
        message = note_message(argv=tuple(args))
        if message is not None:
            sys.stdout.write(message + "\n")
        return super().__call__(args=args, **kwargs)


def option_value(argv: Sequence[str], option: str) -> str | None:
    """The token after the first `option` of `argv`; None where `option` is absent or last."""
    for index, token in enumerate(argv[:-1]):
        if token == option:
            return argv[index + 1]
    return None


def prefixed_values(argv: Sequence[str], prefix: str) -> list[str]:
    """The value of each `<prefix><value>` token of `argv`, in order."""
    return [token[len(prefix) :] for token in argv if token.startswith(prefix)]


def exclusion_list(argv: Sequence[str]) -> list[str]:
    """The entries of a bandit command's one `-x` list; empty where it has none."""
    value = option_value(argv=argv, option=BANDIT_EXCLUDE_OPTION)
    return [] if value is None else value.split(BANDIT_LIST_SEPARATOR)


@dataclass
class SecretScanRecorder(CallRecorder):
    """A CallRecorder that answers each detect-secrets command, in order, with `scan_exits`, then `later_exit`, and
    every other command with 0. Before answering a detect-secrets command it keeps the command in `scans` and the bytes
    of the baseline it names in `seen` (None where no file is there), then writes REWRITTEN_BASELINE_BYTES to that
    baseline, as the hook saves an updated baseline to the file it is given."""

    scan_exits: tuple[int, ...] = ()
    scans: list[tuple[str, ...]] = field(default_factory=list)
    seen: list[bytes | None] = field(default_factory=list)

    def __call__(self, args: Sequence[str], **kwargs: object) -> int:
        argv = tuple(args)
        self.calls.append(argv)
        if HOOK_MODULE not in argv:
            return 0
        index = len(self.scans)
        self.scans.append(argv)
        named = option_value(argv=argv, option=BASELINE_OPTION)
        baseline = None if named is None else Path(named)
        self.seen.append(baseline.read_bytes() if baseline is not None and baseline.is_file() else None)
        if baseline is not None and baseline.parent.is_dir():
            baseline.write_bytes(data=REWRITTEN_BASELINE_BYTES)
        return self.scan_exits[index] if index < len(self.scan_exits) else self.later_exit


@dataclass(frozen=True)
class ChecksRun:
    """What one `main` call left: its exit code, its standard output and error, and every command the recorder took."""

    code: object
    out: str
    err: str
    calls: tuple[tuple[str, ...], ...]

    @property
    def started(self) -> tuple[str, ...]:
        """The checks the run started, by name, in the order of their `--- RUN` lines."""
        matches = (RUN_LINE.match(string=line) for line in self.out.splitlines())
        return tuple(match.group(RUN_LINE_NAME) for match in matches if match is not None)

    def commands(self) -> dict[str, tuple[str, ...]]:
        """Each started check's command, by name: the `--- RUN` lines zipped with the recorded commands, asserted to be
        as many, so a check that ran as several commands fails here."""
        started = self.started
        assert len(started) == len(self.calls), (
            f"{len(started)} check(s) started {len(self.calls)} command(s), so the commands are not one per check: "
            f"{started}\n{self.out}"
        )
        return dict(zip(started, self.calls))


def run_main(capsys: pytest.CaptureFixture[str], recorder: CallRecorder, argv: Sequence[str]) -> ChecksRun:
    """`main(argv=argv)` in the working directory, isolated already, its output read from `capsys` alone."""
    capsys.readouterr()
    code = run_checks_main(argv=argv)
    streams = capsys.readouterr()
    return ChecksRun(code=code, out=streams.out, err=streams.err, calls=tuple(recorder.calls))


def group_argv(groups: Sequence[str]) -> list[str]:
    """`main`'s arguments for a run of `groups`."""
    return [part for group in groups for part in (GROUP_FLAG, group)]


def run_groups_in(
    *,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    target: Path,
    groups: Sequence[str],
    files: Sequence[str] = SHORT_FILE_LIST,
    recorder: CallRecorder | None = None,
) -> ChecksRun:
    """A run of `groups` in `target`, isolated with `files` as the tracked files and `recorder` (a NoteEchoingRecorder
    when none is given) as subprocess.call."""
    used = NoteEchoingRecorder() if recorder is None else recorder
    isolate(monkeypatch=monkeypatch, project=target, files=files, recorder=used)
    return run_main(capsys=capsys, recorder=used, argv=group_argv(groups=groups))


def listed_groups(output: str) -> dict[str, list[str]]:
    """`main --list`'s check names by group: each unindented line opens a group, named by its first word."""
    groups: dict[str, list[str]] = {}
    names: list[str] = []
    for line in output.splitlines():
        if line.startswith(LIST_INDENT):
            names.append(line[len(LIST_INDENT) :].partition(LIST_SEPARATOR)[0])
        elif line.strip():
            names = groups.setdefault(line.split()[0], [])
    return groups


def check_lines(output: str, check: str) -> list[str]:
    """The lines the commands of `check` (`<group>/<name>`) wrote: those after its `--- RUN` line, up to its verdict."""
    lines = output.splitlines()
    starts = [index for index, line in enumerate(lines) if line.startswith(RUN_PREFIX.format(check=check))]
    verdicts = (PASS_PREFIX.format(check=check), FAIL_PREFIX.format(check=check))
    shown: list[str] = []
    for line in lines[starts[0] + 1 :] if len(starts) == 1 else []:
        if line.startswith(verdicts):
            break
        shown.append(line)
    return shown


def names_file(text: str, name: str) -> bool:
    """Whether `text` names the file `name` on its own, not as the tail of another (`ruff.toml` of `.ruff.toml`)."""
    return re.search(pattern=rf"(?<![\w.]){re.escape(pattern=name)}(?!\w)", string=text) is not None


def framework_section_options(argv: Sequence[str]) -> list[str]:
    """The options of a section setup writes that `argv` carries: `-c pyproject.toml`, `--ignore-missing-imports`, and
    a `-x` list holding `src/_version.py`."""
    pairs = list(zip(argv, argv[1:]))
    found = [token for token in argv if token == IGNORE_MISSING_IMPORTS]
    found += [f"{option} {value}" for option, value in pairs if (option, value) == (BANDIT_CONFIG_OPTION, PYPROJECT)]
    found += [
        f"{option} {value}"
        for option, value in pairs
        if option == BANDIT_EXCLUDE_OPTION and VERSION_FILE in value.split(BANDIT_LIST_SEPARATOR)
    ]
    return found


def framework_profile_options(argv: Sequence[str]) -> list[str]:
    """The options of the framework's profile `argv` carries (design D5): `--isolated`, `--config`,
    `--ignore-missing-imports`, `-s`, and a `-x` list holding `src/_version.py`."""
    profile = (ISOLATED, CONFIG_OPTION, IGNORE_MISSING_IMPORTS, BANDIT_SKIP_OPTION)
    found = [token for token in argv[1:] if token in profile]
    return found + [entry for entry in exclusion_list(argv=argv) if entry == VERSION_FILE]


def test_no_commit_inventory_names_both_halves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-2.1, AC-3.1 (design D5): in the no-commit mode `--list` names every row of D5 in its group, a
    target half and a framework half for each ruff check and for bandit, and starts no command."""
    target = make_no_commit_checkout(base=tmp_path)
    recorder = CallRecorder()
    isolate(monkeypatch=monkeypatch, project=target, files=SHORT_FILE_LIST, recorder=recorder)
    run = run_main(capsys=capsys, recorder=recorder, argv=[LIST_FLAG])
    listed = {group: sorted(names) for group, names in listed_groups(output=run.out).items()}
    expected = {group: sorted(names) for group, names in NO_COMMIT_ROWS.items()}
    assert listed == expected, (
        f"`run_checks {LIST_FLAG}` in the no-commit mode lists {listed}, not D5's rows {expected}"
    )
    assert run.code == 0, f"`run_checks {LIST_FLAG}` in the no-commit mode exited {run.code}"
    assert run.calls == (), f"`run_checks {LIST_FLAG}` started {run.calls}"


def test_no_commit_commands_name_no_framework_section(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-1.1 (design D3, D5): on a target whose pyproject.toml declares no table and that has no other
    configuration file, a run of every group starts every check of D5, no command carries `-c pyproject.toml`,
    `--ignore-missing-imports` or `-x src/_version.py`, and every target half is a note."""
    target = make_no_commit_checkout(base=tmp_path, pyproject_text=NO_TABLE_PYPROJECT_TEXT, baseline=False)
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=RUN_GROUPS)
    commands = run.commands()
    carrying = {name: framework_section_options(argv=argv) for name, argv in commands.items()}
    assert {name: found for name, found in carrying.items() if found} == {}, (
        f"commands on a pyproject.toml that declares no table carry a section setup writes: {carrying}"
    )
    commanded = {
        name: commands.get(name) for name in TARGET_HALVES if note_message(argv=commands.get(name, ())) is None
    }
    assert commanded == {}, f"target halves on a target that configures no tool are not notes: {commanded}"
    expected = sorted(name for names in NO_COMMIT_ROWS.values() for name in names)
    assert sorted(commands) == expected, f"the run started {sorted(commands)}, not every check of D5 {expected}"


#: The hidden path of test_target_halves_take_the_target_configuration, under both LINT_PATHS and BANDIT_PATHS.
CONFIGURATION_HIDDEN = (RUN_TESTS_PATH,)
CONFIGURATION_ENTRIES = tuple(f"/{path}" for path in CONFIGURATION_HIDDEN)
#: The files of design D3 as a target writes them, near misses among them.
RUFF_SETTINGS_TEXT = "line-length = 100\n"
RUFF_SUBTABLE_WITH_COMMENT_TEXT = '  [tool.ruff.lint]   # the target\'s own rules\nselect = ["E"]\n'
NEAR_MISS_RUFF_TABLE_TEXT = "[tool.ruffx]\nline-length = 100\n"
COMMENTED_RUFF_HEADER_TEXT = "# [tool.ruff]\nname = 'target'\n"
MYPY_INI_TEXT = "[mypy]\nstrict = True\n"
MYPY_OVERRIDES_TEXT = '[[tool.mypy.overrides]]\nmodule = "app.*"\nignore_errors = true\n'
SETUP_CFG_TEXT = "[metadata]\nname = target\n\n[mypy]\nstrict = True\n"
BANDIT_INI_EXCLUDE = "./build,./dist"
BANDIT_INI_TEXT = f"[bandit]\nexclude = {BANDIT_INI_EXCLUDE}\n"
BANDIT_INI_EMPTY_EXCLUDE_TEXT = "[bandit]\nexclude =\n"
#: Headers whose trailing `#` comment D3 removes before it compares the whole line (issue #180 AC-2.1, mutant M3-03):
#: unstripped, neither line is `[tool.ruff]` or `[mypy]`, nor starts with `[tool.ruff.`.
RUFF_HEADER_WITH_COMMENT_TEXT = "[tool.ruff]  # the target's own profile\nline-length = 100\n"
SETUP_CFG_MYPY_HEADER_WITH_COMMENT_TEXT = (
    "[metadata]\nname = target\n\n[mypy]  # the target's own types\nstrict = True\n"
)
#: A `.bandit` file configparser cannot parse, its `exclude` above any section header (issue #180 AC-2.1, design D3,
#: mutant M3-47): bandit ignores it, so it still takes `--ini .bandit` and the `-x` list is the hidden paths alone.
BANDIT_INI_UNPARSABLE_TEXT = f"exclude = {BANDIT_INI_EXCLUDE}\n"
#: The commands and notes the configuration cases expect, by check name; None is a note.
CONFIGURED_RUFF = (
    (CHECK_RUFF_CHECK, target_ruff_argv(subcommand=RUFF_CHECK_TARGET_SUBCOMMAND, excluded=CONFIGURATION_HIDDEN)),
    (CHECK_RUFF_FORMAT, target_ruff_argv(subcommand=RUFF_FORMAT_SUBCOMMAND, excluded=CONFIGURATION_HIDDEN)),
)
UNCONFIGURED_RUFF = ((CHECK_RUFF_CHECK, None), (CHECK_RUFF_FORMAT, None))
CONFIGURED_MYPY = ((CHECK_MYPY, target_mypy_argv(excluded=())),)
CONFIGURED_DETECT_SECRETS = ((DETECT_SECRETS, (*detect_secrets_copy_head(framework=None), *SHORT_FILE_LIST)),)


def configured_bandit(*, pyproject: bool, ini: bool, excluded: Sequence[str]) -> tuple[tuple[str, tuple[str, ...]]]:
    """The bandit target half a configuration case expects."""
    return ((CHECK_BANDIT, target_bandit_argv(framework=None, pyproject=pyproject, ini=ini, excluded=excluded)),)


@dataclass(frozen=True)
class ConfigurationCase:
    """A target for test_target_halves_take_the_target_configuration: the files written at its root over a
    pyproject.toml that declares no table, and each target half it expects, by check name, None for a note."""

    files: tuple[tuple[str, str], ...]
    expected: tuple[tuple[str, tuple[str, ...] | None], ...]


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(
            ConfigurationCase(files=((".ruff.toml", RUFF_SETTINGS_TEXT),), expected=CONFIGURED_RUFF), id="dot-ruff-toml"
        ),
        pytest.param(
            ConfigurationCase(files=(("ruff.toml", RUFF_SETTINGS_TEXT),), expected=CONFIGURED_RUFF), id="ruff-toml"
        ),
        pytest.param(
            ConfigurationCase(files=((PYPROJECT, RUFF_TABLE_TEXT),), expected=CONFIGURED_RUFF), id="pyproject-tool-ruff"
        ),
        pytest.param(
            ConfigurationCase(files=((PYPROJECT, RUFF_SUBTABLE_WITH_COMMENT_TEXT),), expected=CONFIGURED_RUFF),
            id="pyproject-tool-ruff-lint-header-with-a-trailing-comment",
        ),
        pytest.param(
            ConfigurationCase(files=((PYPROJECT, RUFF_HEADER_WITH_COMMENT_TEXT),), expected=CONFIGURED_RUFF),
            id="pyproject-tool-ruff-header-with-a-trailing-comment",
        ),
        pytest.param(
            ConfigurationCase(files=((PYPROJECT, NEAR_MISS_RUFF_TABLE_TEXT),), expected=UNCONFIGURED_RUFF),
            id="pyproject-tool-ruffx-configures-nothing",
        ),
        pytest.param(
            ConfigurationCase(files=((PYPROJECT, COMMENTED_RUFF_HEADER_TEXT),), expected=UNCONFIGURED_RUFF),
            id="commented-tool-ruff-header-configures-nothing",
        ),
        pytest.param(ConfigurationCase(files=(("mypy.ini", MYPY_INI_TEXT),), expected=CONFIGURED_MYPY), id="mypy-ini"),
        pytest.param(
            ConfigurationCase(files=((".mypy.ini", MYPY_INI_TEXT),), expected=CONFIGURED_MYPY), id="dot-mypy-ini"
        ),
        pytest.param(
            ConfigurationCase(files=((PYPROJECT, MYPY_TABLE_TEXT),), expected=CONFIGURED_MYPY), id="pyproject-tool-mypy"
        ),
        pytest.param(
            ConfigurationCase(files=((PYPROJECT, MYPY_OVERRIDES_TEXT),), expected=CONFIGURED_MYPY),
            id="pyproject-tool-mypy-overrides-array-of-tables",
        ),
        pytest.param(
            ConfigurationCase(files=(("setup.cfg", SETUP_CFG_TEXT),), expected=CONFIGURED_MYPY), id="setup-cfg-mypy"
        ),
        pytest.param(
            ConfigurationCase(
                files=(("setup.cfg", SETUP_CFG_MYPY_HEADER_WITH_COMMENT_TEXT),), expected=CONFIGURED_MYPY
            ),
            id="setup-cfg-mypy-header-with-a-trailing-comment",
        ),
        pytest.param(
            ConfigurationCase(
                files=((PYPROJECT, BANDIT_TABLE_TEXT),),
                expected=configured_bandit(pyproject=True, ini=False, excluded=CONFIGURATION_HIDDEN),
            ),
            id="pyproject-tool-bandit",
        ),
        pytest.param(
            ConfigurationCase(
                files=((BANDIT_INI_FILE, BANDIT_INI_TEXT),),
                expected=configured_bandit(
                    pyproject=False, ini=True, excluded=(BANDIT_INI_EXCLUDE, *CONFIGURATION_HIDDEN)
                ),
            ),
            id="dot-bandit-exclude-opens-the-x-list",
        ),
        pytest.param(
            ConfigurationCase(
                files=((BANDIT_INI_FILE, BANDIT_INI_EMPTY_EXCLUDE_TEXT),),
                expected=configured_bandit(pyproject=False, ini=True, excluded=CONFIGURATION_HIDDEN),
            ),
            id="dot-bandit-empty-exclude-gives-the-hidden-paths-alone",
        ),
        pytest.param(
            ConfigurationCase(
                files=((BANDIT_INI_FILE, BANDIT_INI_UNPARSABLE_TEXT),),
                expected=configured_bandit(pyproject=False, ini=True, excluded=CONFIGURATION_HIDDEN),
            ),
            id="dot-bandit-unparsable-gives-the-hidden-paths-alone",
        ),
        pytest.param(
            ConfigurationCase(
                files=((PYPROJECT, BANDIT_TABLE_TEXT), (BANDIT_INI_FILE, BANDIT_INI_TEXT)),
                expected=configured_bandit(
                    pyproject=True, ini=True, excluded=(BANDIT_INI_EXCLUDE, *CONFIGURATION_HIDDEN)
                ),
            ),
            id="pyproject-tool-bandit-and-dot-bandit",
        ),
        pytest.param(
            ConfigurationCase(files=((TARGET_BASELINE, BASELINE_TEXT),), expected=CONFIGURED_DETECT_SECRETS),
            id="secrets-baseline",
        ),
    ],
)
def test_target_halves_take_the_target_configuration(
    case: ConfigurationCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-2.1 (design D3, D5): each file of D3 configures its tool, a table header with surrounding
    whitespace and a trailing comment among them, and the tool's target half is D5's no-commit command written out,
    with no option of the framework's profile; `[tool.ruffx]` and `# [tool.ruff]` configure nothing, so ruff's halves
    are notes. With H(BANDIT_PATHS) not empty, a `.bandit` file's `exclude` opens bandit's `-x` list, and an empty
    `exclude =` gives a `-x` list of the hidden paths alone. A `[tool.ruff]` or `[mypy]` header configures its tool
    only once its trailing comment is removed (mutant M3-03), and an unparsable `.bandit` gives `--ini .bandit` and the
    hidden paths alone, not a crash (design D3, mutant M3-47)."""
    target = make_no_commit_checkout(
        base=tmp_path, entries=CONFIGURATION_ENTRIES, pyproject_text=NO_TABLE_PYPROJECT_TEXT, baseline=False
    )
    for relative, text in case.files:
        write_text_file(path=target / relative, text=text)
    run = run_groups_in(
        monkeypatch=monkeypatch, capsys=capsys, target=target, groups=(LINT_GROUP, TYPES_GROUP, SECURITY_GROUP)
    )
    commands = run.commands()
    for name, expected in case.expected:
        found = commands.get(name)
        if expected is None:
            assert found is not None and note_message(argv=found) is not None, (
                f"{name} on a target that does not configure its tool ran {found}, not a note"
            )
        else:
            assert found == expected, f"{name} on the configured target ran {found}, not D5's command {expected}"
            assert framework_profile_options(argv=found) == [], f"{name} carries the framework's profile: {found}"


@dataclass(frozen=True)
class UnconfiguredTool:
    """A tool for test_an_unconfigured_tool_passes_with_a_note: its group, its target halves, and the files D3 looks
    for at the project root."""

    tool: str
    group: str
    checks: tuple[str, ...]
    looked_for: tuple[str, ...]


UNCONFIGURED_TOOLS = (
    UnconfiguredTool(
        tool=RUFF_MODULE,
        group=LINT_GROUP,
        checks=(CHECK_RUFF_CHECK, CHECK_RUFF_FORMAT),
        looked_for=(".ruff.toml", "ruff.toml", PYPROJECT),
    ),
    UnconfiguredTool(
        tool=MYPY_MODULE,
        group=TYPES_GROUP,
        checks=(CHECK_MYPY,),
        looked_for=("mypy.ini", ".mypy.ini", PYPROJECT, "setup.cfg"),
    ),
    UnconfiguredTool(
        tool=BANDIT_MODULE, group=SECURITY_GROUP, checks=(CHECK_BANDIT,), looked_for=(PYPROJECT, BANDIT_INI_FILE)
    ),
    UnconfiguredTool(
        tool=DETECT_SECRETS, group=SECURITY_GROUP, checks=(DETECT_SECRETS,), looked_for=(TARGET_BASELINE,)
    ),
)


@pytest.mark.parametrize("tool", [pytest.param(tool, id=tool.tool) for tool in UNCONFIGURED_TOOLS])
def test_an_unconfigured_tool_passes_with_a_note(
    tool: UnconfiguredTool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-2.2 (design D3, D5): where the target configures a tool nowhere, each of its target halves runs
    through run_check as a note and passes, and the note it writes names its check and every file D3 looked for, in
    ASCII."""
    target = make_no_commit_checkout(base=tmp_path, pyproject_text=NO_TABLE_PYPROJECT_TEXT, baseline=False)
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=(tool.group,))
    commands = run.commands()
    assert run.code == 0, f"a run of {tool.group} on a target that configures no {tool.tool} exited {run.code}"
    for name in tool.checks:
        check = f"{tool.group}/{name}"
        assert status_line_counts(output=run.out, check=check) == (1, 1, 0), f"{check} did not pass once:\n{run.out}"
        assert note_message(argv=commands.get(name, ())) is not None, f"{check} ran {commands.get(name)}, not a note"
        shown = "\n".join(check_lines(output=run.out, check=check))
        unnamed = [file for file in tool.looked_for if not names_file(text=shown, name=file)]
        assert unnamed == [], f"the note of {check} does not name {unnamed}: {shown!r}"
        assert name in shown and shown.isascii(), f"the note of {check} does not name it in ASCII: {shown!r}"


def make_pathless_no_commit_checkout(base: Path) -> Path:
    """`base/target`, a no-commit checkout that configures ruff, mypy and bandit (CONFIGURED_PYPROJECT_TEXT) and holds
    no name of LINT_PATHS or BANDIT_PATHS: its `.git` directory, the `no-commit` mode record and an exclude file of
    EXCLUDE_NOISE_LINES alone."""
    target = base / TARGET_NAME
    (target / GIT_DIR_NAME).mkdir(parents=True)
    write_text_file(path=target / PYPROJECT, text=CONFIGURED_PYPROJECT_TEXT)
    write_mode_record(target=target, data=mode_record_bytes(mode=MODE_NO_COMMIT))
    write_exclude_file(target=target, entries=())
    return target


@pytest.mark.parametrize(
    ("group", "check", "message"),
    [
        pytest.param(
            LINT_GROUP,
            CHECK_RUFF_CHECK,
            "ruff-check: none of src, test, scripts, cdk exists - nothing of the target's to judge",
            id="ruff-check",
        ),
        pytest.param(
            LINT_GROUP,
            CHECK_RUFF_FORMAT,
            "ruff-format: none of src, test, scripts, cdk exists - nothing of the target's to judge",
            id="ruff-format",
        ),
        pytest.param(TYPES_GROUP, CHECK_MYPY, "mypy: none of src exists - nothing of the target's to judge", id="mypy"),
        pytest.param(
            SECURITY_GROUP,
            CHECK_BANDIT,
            "bandit: none of src, scripts exists - nothing of the target's to judge",
            id="bandit",
        ),
    ],
)
def test_a_target_half_with_none_of_its_paths_passes_with_a_note(
    group: str,
    check: str,
    message: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Issue #180 AC-2.2 (design D5, the notes; mutants M3-44 for ruff, M3-45 for mypy, M3-46 for bandit): on a target
    that configures ruff, mypy and bandit and holds none of their paths, each target half runs as the note
    `<check>: none of <paths> exists - nothing of the target's to judge` (no_target_paths_note), prints it and passes,
    instead of running its tool on no path."""
    target = make_pathless_no_commit_checkout(base=tmp_path)
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=(group,))
    commands = run.commands()
    found = commands.get(check)
    assert found is not None and note_message(argv=found) == message, (
        f"{check} on a target with none of its paths ran {found}, not the note {message!r}"
    )
    shown = f"{group}/{check}"
    assert check_lines(output=run.out, check=shown) == [message], f"{shown} did not print {message!r}:\n{run.out}"
    assert status_line_counts(output=run.out, check=shown) == (1, 1, 0), f"{shown} did not pass once:\n{run.out}"
    assert run.code == 0, f"a run of {group} on a target with none of its paths exited {run.code}:\n{run.out}"


#: The layout of test_target_halves_exclude_every_hidden_path_under_their_paths: hidden paths under each name of the
#: check paths, a hidden directory, and hidden paths outside every name of LINT_PATHS, one of them no Python file.
EXCLUSION_ENTRIES = (
    "/.env",
    "/scripts/run_tests.py",
    "/src/aws_config.py",
    "/src/fw/",
    "/test/test_hidden_framework.py",
    "/tools/fw_tool.py",
)
EXCLUSION_FILES = (
    ".env",
    "src/app.py",
    "src/aws_config.py",
    "src/fw/core.py",
    "src/fwx/mod.py",
    "test/test_hidden_framework.py",
    "tools/fw_tool.py",
)
HIDDEN_UNDER_LINT_PATHS = ("scripts/run_tests.py", "src/aws_config.py", "src/fw", "test/test_hidden_framework.py")
HIDDEN_UNDER_BANDIT_PATHS = ("scripts/run_tests.py", "src/aws_config.py", "src/fw")
HIDDEN_UNDER_SRC = ("src/aws_config.py", "src/fw")
#: Each path of HIDDEN_UNDER_SRC as mypy matches it: relative, `/`-separated, a directory with a trailing `/`.
MYPY_MATCHED_FORMS = (("src/aws_config.py", "src/aws_config.py"), ("src/fw", "src/fw/"))
#: The target's own directory beside the hidden `src/fw`, and its module, as mypy matches them.
TARGET_BESIDE_HIDDEN = ("src/fwx/", "src/fwx/mod.py")
AWS_CONFIG_EXCLUDE_TOKEN = r"--exclude=^src/aws_config\.py/?$"
#: The stubbed tracked files, and those the secret scan must keep: neither a baseline nor a framework file, the hidden
#: `.env` (no Python file) and the target's `src/fwx/mod.py` among them.
EXCLUSION_TRACKED = (
    "README.md",
    TARGET_BASELINE,
    PYPROJECT,
    "scripts/run_tests.py",
    "src/app.py",
    "src/aws_config.py",
    "src/fw/core.py",
    "src/fwx/mod.py",
    "test/test_hidden_framework.py",
    "tools/fw_tool.py",
    ".env",
)
EXCLUSION_SCANNED = ("README.md", PYPROJECT, "src/app.py", "src/fwx/mod.py", ".env")


def test_target_halves_exclude_every_hidden_path_under_their_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-2.3 (design D2, D4, D5): each path of H(P) is in its own `--extend-exclude=` token of both ruff
    target halves, in its own mypy `--exclude=` pattern (`src/aws_config.py` as `--exclude=^src/aws_config\\.py/?$`),
    and in bandit's `-x` list, and no hidden path outside P is; no mypy pattern matches the target's `src/fwx` beside
    the hidden `src/fw` under `re.search`, as mypy applies it; the secret scan's list is the stubbed tracked files
    without `.secrets.baseline` and the framework files, a hidden `.py` outside every name of LINT_PATHS among them."""
    target = make_no_commit_checkout(base=tmp_path, entries=EXCLUSION_ENTRIES, files=EXCLUSION_FILES)
    groups = (LINT_GROUP, TYPES_GROUP, SECURITY_GROUP)
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=groups, files=EXCLUSION_TRACKED)
    commands = run.commands()
    for name in (CHECK_RUFF_CHECK, CHECK_RUFF_FORMAT):
        excluded = prefixed_values(argv=commands.get(name, ()), prefix=EXTEND_EXCLUDE_PREFIX)
        assert sorted(excluded) == sorted(HIDDEN_UNDER_LINT_PATHS), (
            f"{name} excludes {excluded}, not each of {HIDDEN_UNDER_LINT_PATHS} in its own token: {commands.get(name)}"
        )
    mypy = commands.get(CHECK_MYPY, ())
    patterns = prefixed_values(argv=mypy, prefix=MYPY_EXCLUDE_PREFIX)
    assert sorted(patterns) == sorted(mypy_pattern(path=path) for path in HIDDEN_UNDER_SRC), (
        f"mypy excludes {patterns}, not one pattern for each of {HIDDEN_UNDER_SRC}: {mypy}"
    )
    assert AWS_CONFIG_EXCLUDE_TOKEN in mypy, f"mypy does not carry {AWS_CONFIG_EXCLUDE_TOKEN}: {mypy}"
    for hidden, form in MYPY_MATCHED_FORMS:
        matching = [pattern for pattern in patterns if re.search(pattern=pattern, string=form)]
        assert matching == [mypy_pattern(path=hidden)], f"mypy's patterns {patterns} matching {form!r}: {matching}"
    for form in TARGET_BESIDE_HIDDEN:
        matching = [pattern for pattern in patterns if re.search(pattern=pattern, string=form)]
        assert matching == [], f"mypy's patterns {matching} exclude the target's {form!r}"
    bandit = commands.get(CHECK_BANDIT, ())
    assert sorted(exclusion_list(argv=bandit)) == sorted(HIDDEN_UNDER_BANDIT_PATHS), (
        f"bandit's -x list is not {HIDDEN_UNDER_BANDIT_PATHS}: {bandit}"
    )
    scanned = commands.get(DETECT_SECRETS, ())[len(detect_secrets_copy_head(framework=None)) :]
    assert scanned == EXCLUSION_SCANNED, (
        f"the secret scan's list from {EXCLUSION_TRACKED} is {scanned}, not {EXCLUSION_SCANNED}: "
        f"{commands.get(DETECT_SECRETS)}"
    )


#: The layout of test_framework_halves_judge_the_framework_files_by_the_profile: a hidden directory holding Python
#: files, one of them nested and one named again by its own entry, and a data file; a hidden file under each of
#: `scripts` and `test`; the target's configuration of ruff and bandit, which no framework half may read.
FRAMEWORK_ENTRIES = ("/scripts/fw/", "/scripts/fw/a.py", "/scripts/run_tests.py", "/test/test_hidden_framework.py")
FRAMEWORK_LAYOUT_FILES = (
    "scripts/fw/a.py",
    "scripts/fw/b.py",
    "scripts/fw/sub/c.py",
    "scripts/fw/data.json",
    "test/test_hidden_framework.py",
    "src/app.py",
    ".claude/hooks/hook.py",
)
FRAMEWORK_FILES_UNDER_LINT_PATHS = (
    "scripts/fw/a.py",
    "scripts/fw/b.py",
    "scripts/fw/sub/c.py",
    "scripts/run_tests.py",
    "test/test_hidden_framework.py",
)
FRAMEWORK_FILES_UNDER_BANDIT_PATHS = (
    "scripts/fw/a.py",
    "scripts/fw/b.py",
    "scripts/fw/sub/c.py",
    "scripts/run_tests.py",
)


def test_framework_halves_judge_the_framework_files_by_the_profile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-3.1 (design D2, D4, D5): each ruff framework half runs `--isolated`, each pair of the profile after
    a `--config`, then F(LINT_PATHS), a file below a hidden directory among them, each once, in sorted order;
    bandit's runs `-s` with the profile's skips and no `-c`, `--ini` or `-r`, then F(BANDIT_PATHS). The target's
    `.ruff.toml`, `.bandit` and pyproject tables reach none of them."""
    target = make_no_commit_checkout(base=tmp_path, entries=FRAMEWORK_ENTRIES, files=FRAMEWORK_LAYOUT_FILES)
    write_text_file(path=target / ".ruff.toml", text=RUFF_SETTINGS_TEXT)
    write_text_file(path=target / BANDIT_INI_FILE, text=BANDIT_INI_TEXT)
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=(LINT_GROUP, SECURITY_GROUP))
    commands = run.commands()
    expected = {
        CHECK_RUFF_CHECK_FRAMEWORK: (
            *framework_ruff_head(subcommand=RUFF_CHECK_FRAMEWORK_SUBCOMMAND),
            *FRAMEWORK_FILES_UNDER_LINT_PATHS,
        ),
        CHECK_RUFF_FORMAT_FRAMEWORK: (
            *framework_ruff_head(subcommand=RUFF_FORMAT_SUBCOMMAND),
            *FRAMEWORK_FILES_UNDER_LINT_PATHS,
        ),
        CHECK_BANDIT_FRAMEWORK: (*framework_bandit_head(framework=None), *FRAMEWORK_FILES_UNDER_BANDIT_PATHS),
    }
    for name in (CHECK_RUFF_CHECK_FRAMEWORK, CHECK_RUFF_FORMAT_FRAMEWORK):
        argv = commands.get(name, ())
        assert ISOLATED in argv, f"{name} does not run {ISOLATED}: {argv}"
        configured = [value for option, value in zip(argv, argv[1:]) if option == CONFIG_OPTION]
        assert configured == list(run_checks.FRAMEWORK_RUFF_SETTINGS), f"{name} passes the pairs {configured}: {argv}"
    bandit = commands.get(CHECK_BANDIT_FRAMEWORK, ())
    read_target = {BANDIT_CONFIG_OPTION, BANDIT_INI_OPTION, BANDIT_RECURSIVE_OPTION} & set(bandit)
    assert BANDIT_SKIP_OPTION in bandit and not read_target, f"{CHECK_BANDIT_FRAMEWORK} runs {bandit}"
    found = {name: commands.get(name, ()) for name in expected}
    assert found == expected, (
        f"the framework halves are not D5's; (found, expected) by check: {mismatches(found=found, expected=expected)}"
    )


#: The layout of test_a_hidden_file_that_is_no_python_file_is_no_framework_file (issue #180 AC-3.1, mutant M3-43): a
#: hidden data file under `scripts` and one under `test`, each named by its own entry, beside the hidden
#: `scripts/run_tests.py` make_checkout writes, the one framework file under the check paths.
NON_PYTHON_ENTRIES = ("/scripts/framework.json", "/scripts/run_tests.py", "/test/framework.cfg")
NON_PYTHON_FILES = ("scripts/framework.json", "test/framework.cfg")
ONLY_FRAMEWORK_FILE = "scripts/run_tests.py"


def test_a_hidden_file_that_is_no_python_file_is_no_framework_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-3.1 (design D2, F(P) and `python_files`; mutant M3-43): a hidden path that is a file not ending in
    `.py` under a check path is no framework file, so each framework half judges `scripts/run_tests.py` alone."""
    target = make_no_commit_checkout(base=tmp_path, entries=NON_PYTHON_ENTRIES, files=NON_PYTHON_FILES)
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=(LINT_GROUP, SECURITY_GROUP))
    commands = run.commands()
    expected = {
        CHECK_RUFF_CHECK_FRAMEWORK: (
            *framework_ruff_head(subcommand=RUFF_CHECK_FRAMEWORK_SUBCOMMAND),
            ONLY_FRAMEWORK_FILE,
        ),
        CHECK_RUFF_FORMAT_FRAMEWORK: (*framework_ruff_head(subcommand=RUFF_FORMAT_SUBCOMMAND), ONLY_FRAMEWORK_FILE),
        CHECK_BANDIT_FRAMEWORK: (*framework_bandit_head(framework=None), ONLY_FRAMEWORK_FILE),
    }
    found = {name: commands.get(name, ()) for name in expected}
    assert found == expected, (
        f"the framework halves over the hidden {NON_PYTHON_FILES} and {ONLY_FRAMEWORK_FILE} are not D5's; (found, "
        f"expected) by check: {mismatches(found=found, expected=expected)}"
    )


#: The hidden directory of test_a_long_framework_file_list_runs_in_batches, and the stem of the files it holds.
LONG_FRAMEWORK_DIR = "scripts/fw"
LONG_FRAMEWORK_STEM = "y" * 30


def make_long_framework_dir(target: Path) -> list[str]:
    """Empty framework files in LONG_FRAMEWORK_DIR under `target`, named so that sorted order is creation order, until
    their own command line exceeds the Windows cap: their relative paths, in that order."""
    files: list[str] = []
    length = 0
    while length <= WINDOWS_COMMAND_LINE_LIMIT:
        relative = f"{LONG_FRAMEWORK_DIR}/m{len(files):04d}_{LONG_FRAMEWORK_STEM}.py"
        write_text_file(path=target / relative, text=EMPTY_FILE_TEXT)
        files.append(relative)
        length += len(relative) + 1
    return files


def test_a_long_framework_file_list_runs_in_batches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-3.1 (design D5): a framework file list too long for one Windows command line runs each framework
    half as several commands, every one repeating the half's leading arguments before a non-empty batch, the batches
    joined being F(P) in order, each command line within MAX_COMMAND_LINE_CHARS, under one RUN and one PASS line."""
    target = make_no_commit_checkout(base=tmp_path, entries=(f"/{LONG_FRAMEWORK_DIR}/",), baseline=False)
    files = make_long_framework_dir(target=target)
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=(LINT_GROUP, SECURITY_GROUP))
    bound = module_bound()
    for name, (group, head) in framework_heads(framework=None).items():
        batches = [call for call in run.calls if call[: len(head)] == head]
        assert len(batches) > 1, f"{name}: {len(files)} framework files ran as {len(batches)} command(s) of {head}"
        sizes = [len(call) - len(head) for call in batches]
        assert all(size > 0 for size in sizes), f"{name}: a batch carries no file; files per command {sizes}"
        joined = [path for call in batches for path in call[len(head) :]]
        assert joined == files, f"{name}: the batches hold {len(joined)} paths for {len(files)} files, not in order"
        lengths = [command_line_length(argv=call) for call in batches]
        assert max(lengths) <= bound, f"{name}: commands of {lengths} characters, over {BOUND_NAME} = {bound}"
        check = f"{group}/{name}"
        assert status_line_counts(output=run.out, check=check) == (1, 1, 0), f"{check} is not one RUN and one PASS"


#: A target whose ruff configuration turns fixes on (design D5, AC-1.2).
FIXING_RUFF_PYPROJECT_TEXT = '[tool.ruff]\nfix = true\nunsafe-fixes = true\n\n[tool.ruff.lint]\nselect = ["F401"]\n'


def test_target_ruff_halves_never_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-1.2 (design D5): on a target whose ruff configuration turns fixes on, ruff's target check carries
    `--no-fix` and `--no-fix-only` and neither fix option, and its target format carries `--check`."""
    target = make_no_commit_checkout(base=tmp_path, pyproject_text=FIXING_RUFF_PYPROJECT_TEXT, baseline=False)
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=(LINT_GROUP,))
    commands = run.commands()
    check = commands.get(CHECK_RUFF_CHECK, ())
    assert NO_FIX in check and NO_FIX_ONLY in check, f"{CHECK_RUFF_CHECK} lacks {NO_FIX} or {NO_FIX_ONLY}: {check}"
    assert not {FIX, FIX_ONLY} & set(check), f"{CHECK_RUFF_CHECK} carries a fix option: {check}"
    formatting = commands.get(CHECK_RUFF_FORMAT, ())
    assert formatting[1:4] == (MODULE_FLAG, RUFF_MODULE, "format") and FORMAT_CHECK in formatting, (
        f"{CHECK_RUFF_FORMAT} does not run `ruff format {FORMAT_CHECK}`: {formatting}"
    )


def make_baseline_target(base: Path, no_commit: bool) -> Path:
    """For test_detect_secrets_scans_a_copy_of_the_target_baseline: make_no_commit_checkout's default checkout, or
    make_checkout's committed one with baseline_bytes as its `.secrets.baseline`; in both, a second baseline in
    `config/`."""
    target = make_no_commit_checkout(base=base) if no_commit else make_checkout(base=base)
    for relative in (TARGET_BASELINE, NESTED_BASELINE):
        (target / relative).write_bytes(data=baseline_bytes())
    return target


def assert_list_makes_no_copy(capsys: pytest.CaptureFixture[str], recorder: CallRecorder, copy_path: Path) -> None:
    """With a stale copy in `reports/`, `--list` starts nothing and leaves the stale copy as it was."""
    copy_path.parent.mkdir(parents=True, exist_ok=True)
    copy_path.write_bytes(data=STALE_COPY_BYTES)
    listed = run_main(capsys=capsys, recorder=recorder, argv=[LIST_FLAG])
    assert listed.code == 0 and listed.calls == (), f"`run_checks {LIST_FLAG}` exited {listed.code}: {listed.calls}"
    assert copy_path.read_bytes() == STALE_COPY_BYTES, f"`run_checks {LIST_FLAG}` copied the baseline to {copy_path}"


def assert_scans_read_the_copy(
    *, recorder: SecretScanRecorder, original: bytes, scanned: Sequence[str], target: Path
) -> None:
    """Every detect-secrets command names the copy in `reports/`, which held the tracked baseline's bytes when the first
    started; the commands' file lists, joined, are `scanned`, no baseline among them; and the tracked baseline is
    byte-identical."""
    named = {option_value(argv=scan, option=BASELINE_OPTION) for scan in recorder.scans}
    assert named == {BASELINE_COPY_PATH}, f"the detect-secrets commands name {named}, not the copy {BASELINE_COPY_PATH}"
    assert recorder.seen[0] == original, f"{BASELINE_COPY_PATH} held {recorder.seen[0]!r} when the first scan started"
    head = len(detect_secrets_copy_head(framework=None))
    joined = [path for scan in recorder.scans for path in scan[head:]]
    assert TARGET_BASELINE not in joined and NESTED_BASELINE not in joined, "the scanned files hold a baseline"
    assert joined == list(scanned), f"the scans hold {len(joined)} files for the {len(scanned)} expected, not in order"
    assert (target / TARGET_BASELINE).read_bytes() == original, f"the scan rewrote the tracked {TARGET_BASELINE}"


@dataclass(frozen=True)
class BaselineCase:
    """A run for test_detect_secrets_scans_a_copy_of_the_target_baseline: the mode, whether the tracked files are
    long_file_list(), what the detect-secrets commands answer, in order and after, and the check's exit code."""

    no_commit: bool
    long_list: bool
    scan_exits: tuple[int, ...]
    later_exit: int
    returncode: int


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(
            BaselineCase(no_commit=True, long_list=False, scan_exits=(3,), later_exit=0, returncode=0),
            id="no-commit-exit-3-passes",
        ),
        pytest.param(
            BaselineCase(no_commit=True, long_list=False, scan_exits=(1,), later_exit=0, returncode=1),
            id="no-commit-exit-1-fails",
        ),
        pytest.param(
            BaselineCase(no_commit=True, long_list=True, scan_exits=(3, 1), later_exit=3, returncode=1),
            id="no-commit-batches-answering-3-then-1-fail-with-1",
        ),
        pytest.param(
            BaselineCase(no_commit=False, long_list=False, scan_exits=(3,), later_exit=0, returncode=3),
            id="committed-exit-3-fails-with-3",
        ),
    ],
)
def test_detect_secrets_scans_a_copy_of_the_target_baseline(
    case: BaselineCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-1.2, AC-2.1, AC-5.1, UB-2 (design D5, DL-010): on a target whose tracked `.secrets.baseline`
    records an audited entry, with it and `config/.secrets.baseline` among the tracked files, the no-commit scan names
    `reports/secrets.baseline`, a copy made before the command over a stale one; its file list holds neither baseline;
    a recorder that writes the copy leaves `.secrets.baseline` byte-identical; exit 3 passes and exit 1 fails; batches
    answering 3 then 1 fail with exit 1, every batch run; `--list` makes no copy. In the committed install exit 3
    fails with exit 3, as today."""
    target = make_baseline_target(base=tmp_path, no_commit=case.no_commit)
    original = (target / TARGET_BASELINE).read_bytes()
    scanned = long_file_list() if case.long_list else list(SHORT_FILE_LIST)
    recorder = SecretScanRecorder(scan_exits=case.scan_exits, later_exit=case.later_exit)
    files = [TARGET_BASELINE, *scanned, NESTED_BASELINE]
    isolate(monkeypatch=monkeypatch, project=target, files=files, recorder=recorder)
    if case.no_commit:
        assert_list_makes_no_copy(capsys=capsys, recorder=recorder, copy_path=target / BASELINE_COPY_PATH)
    run = run_main(capsys=capsys, recorder=recorder, argv=group_argv(groups=(SECURITY_GROUP,)))
    check = f"{SECURITY_GROUP}/{DETECT_SECRETS}"
    passed = case.returncode == 0
    verdict = (PASS_PREFIX if passed else FAIL_PREFIX).format(check=check)
    assert status_line_counts(output=run.out, check=check) == ((1, 1, 0) if passed else (1, 0, 1)), (
        f"{check} answered {recorder.scan_exits} then {recorder.later_exit} did not end {verdict!r} once:\n{run.out}"
    )
    verdicts = [line for line in run.out.splitlines() if line.startswith(verdict)]
    assert verdicts[0].endswith(EXIT_SUFFIX.format(code=case.returncode)), (
        f"{check} ended {verdicts}, not with exit {case.returncode}"
    )
    assert (len(recorder.scans) > 1) == case.long_list, f"{len(files)} files ran as {len(recorder.scans)} scan(s)"
    if case.no_commit:
        assert_scans_read_the_copy(recorder=recorder, original=original, scanned=scanned, target=target)


#: Why the copyfile stand-in refuses, and what a failed baseline copy prints and exits with (issue #180 UB-2, design
#: § Error handling, the failed copy; mutants M3-23 and M3-24), written out.
COPY_REFUSED_REASON = "the copyfile stand-in refuses every copy"
ERROR_LINE_PREFIX = "--- ERROR "
COPY_FAILED_ERROR_LINE = (
    "--- ERROR security/detect-secrets: cannot copy .secrets.baseline to reports/secrets.baseline: "
    "the copyfile stand-in refuses every copy"
)
COPY_FAILED_EXIT_SUFFIX = ", exit 127)"
#: The checks a run of the security group starts on make_no_commit_checkout's default checkout, in order.
SECURITY_STARTED = (CHECK_BANDIT, CHECK_BANDIT_FRAMEWORK, DETECT_SECRETS)


def refuse_copy(src: object, dst: object, *, follow_symlinks: bool = True) -> object:
    """Stands in for shutil.copyfile: every copy fails with a PermissionError whose strerror is COPY_REFUSED_REASON."""
    raise PermissionError(errno.EACCES, COPY_REFUSED_REASON, str(dst))


def test_a_failed_baseline_copy_fails_the_secret_scan_and_starts_no_scan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 UB-2 (design § Error handling, the failed baseline copy; mutants M3-23 and M3-24): with
    `shutil.copyfile` raising, the no-commit secret scan prints the one `--- ERROR` line naming the baseline, the copy
    and the reason, fails with exit 127 and starts no detect-secrets command; the stale copy an earlier run left is
    gone; bandit and bandit-framework still run, one command each, and the run exits 1."""
    target = make_no_commit_checkout(base=tmp_path)
    stale = target / BASELINE_COPY_PATH
    stale.parent.mkdir(parents=True)
    stale.write_bytes(data=STALE_COPY_BYTES)
    monkeypatch.setattr(target=run_checks.shutil, name="copyfile", value=refuse_copy)
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=(SECURITY_GROUP,))
    check = f"{SECURITY_GROUP}/{DETECT_SECRETS}"
    errors = [line for line in run.out.splitlines() if line.startswith(ERROR_LINE_PREFIX)]
    assert errors == [COPY_FAILED_ERROR_LINE], f"a failed copy printed {errors}, not {COPY_FAILED_ERROR_LINE!r}"
    scans = [call for call in run.calls if HOOK_MODULE in call]
    assert scans == [], f"{check} started {scans} after its baseline copy failed"
    assert status_line_counts(output=run.out, check=check) == (1, 0, 1), f"{check} did not fail once:\n{run.out}"
    verdicts = [line for line in run.out.splitlines() if line.startswith(FAIL_PREFIX.format(check=check))]
    assert verdicts[0].endswith(COPY_FAILED_EXIT_SUFFIX), f"{check} ended {verdicts}, not with exit 127"
    assert run.started == SECURITY_STARTED, f"the run started {run.started}, not {SECURITY_STARTED}"
    assert len(run.calls) == 2, f"bandit and bandit-framework did not run one command each: {run.calls}"
    assert not stale.exists(), f"the stale {BASELINE_COPY_PATH} survived the failed copy"
    assert run.code == 1, f"a run whose baseline copy failed exited {run.code}:\n{run.out}"


def report_paths(commands: Mapping[str, Sequence[str]]) -> dict[str, str]:
    """Every report path a command names, by check: a bandit command's `-o` value, and each `--baseline` and `--junit`
    value. (The hook suite's `-o addopts=` is pytest's ini override, not a path.)"""
    found: dict[str, str] = {}
    for name, argv in commands.items():
        for option, value in zip(argv, argv[1:]):
            bandit_report = option == REPORT_OPTION and tuple(argv[1:3]) == (MODULE_FLAG, BANDIT_MODULE)
            if bandit_report or option in (BASELINE_OPTION, JUNIT_OPTION):
                found[name] = value
    return found


def test_every_no_commit_report_lies_under_reports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-5.1 (design D7): a no-commit run of every group names every report, each bandit `-o`, the
    `--baseline` copy and the `--junit` report, under `reports/`, writes the baseline copy there, and writes every
    per-group JSON there and nowhere else."""
    target = make_no_commit_checkout(base=tmp_path)
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=RUN_GROUPS)
    expected = {
        CHECK_BANDIT: BANDIT_REPORT_PATH,
        CHECK_BANDIT_FRAMEWORK: BANDIT_FRAMEWORK_REPORT_PATH,
        DETECT_SECRETS: BASELINE_COPY_PATH,
        CHECK_PYTEST: JUNIT_REPORT_PATH,
    }
    found = report_paths(commands=run.commands())
    assert found == expected, f"the no-commit commands name the reports {found}, not {expected}"
    outside = {name: path for name, path in found.items() if PurePosixPath(path).parts[0] != REPORTS_DIR_NAME}
    assert outside == {}, f"reports outside {REPORTS_DIR_NAME}/: {outside}"
    assert (target / BASELINE_COPY_PATH).is_file(), f"the run wrote no {BASELINE_COPY_PATH}:\n{run.out}"
    written = sorted(path.relative_to(target).as_posix() for path in target.rglob(GROUP_REPORT_NAME.format(group="*")))
    reports = sorted(f"{REPORTS_DIR_NAME}/{GROUP_REPORT_NAME.format(group=group)}" for group in RUN_GROUPS)
    assert written == reports, f"the run wrote the per-group JSON {written}, not {reports}"


#: What ReportWritingRecorder writes to a bandit command's report, and the lines run_check must relay from each report
#: (issue #180 AC-3.1, design D5: `RELAYED_REPORTS` gains `bandit-framework`; mutant M3-28), written out.
REPORT_TEXT_TEMPLATE = "the bandit stand-in's report at {report}\n"
RELAYED_FRAMEWORK_REPORT_LINE = "the bandit stand-in's report at reports/bandit-framework.txt"
RELAYED_TARGET_REPORT_LINE = "the bandit stand-in's report at reports/bandit.txt"


@dataclass
class ReportWritingRecorder(NoteEchoingRecorder):
    """A NoteEchoingRecorder that writes REPORT_TEXT_TEMPLATE, naming the report, to the `-o` path of each bandit
    command, as bandit writes its `txt` report there instead of to the stdout it inherits."""

    def __call__(self, args: Sequence[str], **kwargs: object) -> int:
        argv = tuple(args)
        report = option_value(argv=argv, option=REPORT_OPTION)
        if argv[1:3] == (MODULE_FLAG, BANDIT_MODULE) and report is not None:
            write_text_file(path=Path(report), text=REPORT_TEXT_TEMPLATE.format(report=report))
        return super().__call__(args=args, **kwargs)


def test_bandit_framework_report_is_relayed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-3.1 (design D5, `RELAYED_REPORTS`; mutant M3-28): the text bandit-framework's command writes to
    `reports/bandit-framework.txt` is shown between its RUN and PASS lines, as bandit's own report is between its."""
    target = make_no_commit_checkout(base=tmp_path)
    recorder = ReportWritingRecorder()
    run = run_groups_in(
        monkeypatch=monkeypatch, capsys=capsys, target=target, groups=(SECURITY_GROUP,), recorder=recorder
    )
    framework_lines = check_lines(output=run.out, check=f"{SECURITY_GROUP}/{CHECK_BANDIT_FRAMEWORK}")
    assert framework_lines == [RELAYED_FRAMEWORK_REPORT_LINE], (
        f"{CHECK_BANDIT_FRAMEWORK} showed {framework_lines}, not {RELAYED_FRAMEWORK_REPORT_LINE!r}:\n{run.out}"
    )
    target_lines = check_lines(output=run.out, check=f"{SECURITY_GROUP}/{CHECK_BANDIT}")
    assert target_lines == [RELAYED_TARGET_REPORT_LINE], (
        f"{CHECK_BANDIT} showed {target_lines}, not {RELAYED_TARGET_REPORT_LINE!r}:\n{run.out}"
    )
    assert run.code == 0, f"a run of {SECURITY_GROUP} whose commands exited 0 exited {run.code}:\n{run.out}"


def test_no_commit_e2e_keeps_the_target_pytest_options(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-4.3 (design D5): the no-commit `e2e` row is exactly `PY <framework>/scripts/run_tests.py
    test/e2e`, with no `-o addopts=`."""
    target = make_no_commit_checkout(base=tmp_path)
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=(E2E_GROUP,))
    expected = ((run_checks.PY, RUN_TESTS_PATH, E2E_TESTS_PATH),)
    assert run.calls == expected, f"the no-commit e2e group ran {run.calls}, not {expected}"
    assert run.code == 0, f"the no-commit e2e group exited {run.code}:\n{run.out}"


#: The note the no-commit `e2e` prints where the target has no `test/e2e` (issue #180 AC-4.3, mutant M3-48): today's,
#: written out.
E2E_ABSENT_NOTE = (
    "e2e: no end-to-end checks declared (test/e2e/ absent) — declare them there, "
    "or point this entry at the project's end-to-end script"
)


def test_no_commit_e2e_without_test_e2e_prints_todays_note(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 AC-4.3 (design D5: the `e2e` row is unchanged where `test/e2e` is absent; mutant M3-48): on a
    no-commit target without `test/e2e`, the e2e group runs one command, today's note, which it prints and passes,
    never run_tests.py on the absent `test/e2e`."""
    target = make_no_commit_checkout(base=tmp_path)
    (target / E2E_TESTS_PATH).rmdir()
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=(E2E_GROUP,))
    assert len(run.calls) == 1 and note_message(argv=run.calls[0]) == E2E_ABSENT_NOTE, (
        f"the no-commit e2e group without test/e2e ran {run.calls}, not the note {E2E_ABSENT_NOTE!r}"
    )
    check = f"{E2E_GROUP}/{CHECK_E2E}"
    assert check_lines(output=run.out, check=check) == [E2E_ABSENT_NOTE], f"{check} did not print the note:\n{run.out}"
    assert run.code == 0, f"the no-commit e2e group without test/e2e exited {run.code}:\n{run.out}"


@dataclass(frozen=True)
class MissingTool:
    """A module of CONSOLE_SCRIPTS for test_a_missing_tool_names_its_pip_command: the package that installs it (design
    D8), written out, and the group and check that run it."""

    module: str
    package: str
    group: str
    check: str


MISSING_TOOLS = (
    MissingTool(module=RUFF_MODULE, package="ruff", group=LINT_GROUP, check=CHECK_RUFF_CHECK),
    MissingTool(module=MYPY_MODULE, package="mypy", group=TYPES_GROUP, check=CHECK_MYPY),
    MissingTool(module=BANDIT_MODULE, package="bandit[toml]", group=SECURITY_GROUP, check=CHECK_BANDIT),
    MissingTool(module=HOOK_MODULE, package="detect-secrets", group=SECURITY_GROUP, check=DETECT_SECRETS),
    MissingTool(module=PYTEST_MODULE, package="pytest", group=TESTS_GROUP, check=CHECK_HOOK_SUITE),
)
#: What the no-commit messages must not name (AC-7.1), and what the no-commit summary says instead (design D8).
DEV_EXTRA = ".[dev]"
DEPENDENCY_MANIFEST = "dependency manifest"
INTERPRETER_ENVIRONMENT = "this interpreter's environment"
#: Today's SKIP reason for a missing tool and today's summary sentence on skipped checks (UB-1).
TODAY_SKIP_REASON = "neither `python -m {module}` nor a `{script}` executable is available"
TODAY_SKIPPED_SENTENCE = (
    "Skipped checks did NOT pass - their tool is missing from this environment. Install it (and record it in the "
    "project's dependency manifest) so the check is actually enforced."
)


def no_executable(cmd: str, mode: int = os.F_OK | os.X_OK, path: str | None = None) -> str | None:
    """Stands in for shutil.which: no console script is on PATH."""
    return None


def skip_reasons(output: str, check: str) -> list[str]:
    """The reason of each `--- SKIP` line of `check` (`<group>/<name>`)."""
    prefix = SKIP_PREFIX.format(check=check)
    return [line[len(prefix) :] for line in output.splitlines() if line.startswith(prefix)]


def summary_text(output: str) -> str:
    """emit_summary's part of `output`: from its CHECK SUMMARY heading on."""
    _, heading, rest = output.partition(SUMMARY_HEADING)
    return heading + rest


@pytest.mark.parametrize("no_commit", [pytest.param(True, id="no-commit"), pytest.param(False, id="committed")])
@pytest.mark.parametrize("tool", [pytest.param(tool, id=tool.module) for tool in MISSING_TOOLS])
def test_a_missing_tool_names_its_pip_command(
    tool: MissingTool,
    no_commit: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Issue #180 AC-7.1, UB-1 (design D8): with a module of CONSOLE_SCRIPTS neither importable nor on PATH, the
    no-commit SKIP reason of its check ends with `<PY> -m pip install "<package>"`, bandit's `"bandit[toml]"` quoted,
    the summary says to install into this interpreter's environment, and neither holds `.[dev]` or `dependency
    manifest`; in the committed install the reason and the summary are today's."""
    assert {row.module for row in MISSING_TOOLS} == set(run_checks.CONSOLE_SCRIPTS), "MISSING_TOOLS is not every module"
    target = make_no_commit_checkout(base=tmp_path) if no_commit else make_checkout(base=tmp_path)
    recorder = NoteEchoingRecorder()
    isolate(monkeypatch=monkeypatch, project=target, files=SHORT_FILE_LIST, recorder=recorder)
    monkeypatch.setattr(target=run_checks, name="importable", value=lambda module: module != tool.module)
    monkeypatch.setattr(target=run_checks.shutil, name="which", value=no_executable)
    run = run_main(capsys=capsys, recorder=recorder, argv=group_argv(groups=(tool.group,)))
    check = f"{tool.group}/{tool.check}"
    reasons = skip_reasons(output=run.out, check=check)
    assert len(reasons) == 1, f"{check} with {tool.module} missing has the SKIP reasons {reasons}:\n{run.out}"
    summary = summary_text(output=run.out)
    if no_commit:
        install = f'{run_checks.PY} -m pip install "{tool.package}"'
        assert reasons[0].endswith(install), f"the no-commit SKIP reason of {check} does not end {install!r}: {reasons}"
        assert INTERPRETER_ENVIRONMENT in summary, f"the no-commit summary says nothing of {INTERPRETER_ENVIRONMENT}"
        named = [text for text in (DEV_EXTRA, DEPENDENCY_MANIFEST) if text in reasons[0] + summary]
        assert named == [], f"the no-commit SKIP reason or summary names {named}:\n{reasons[0]}\n{summary}"
    else:
        today = TODAY_SKIP_REASON.format(module=tool.module, script=run_checks.CONSOLE_SCRIPTS[tool.module])
        assert reasons == [today], f"the committed SKIP reason of {check} is {reasons}, not today's {today!r}"
        assert TODAY_SKIPPED_SENTENCE in summary, f"the committed summary lacks today's sentence:\n{summary}"


def test_a_root_record_keeps_the_framework_files_under_the_root_in_no_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 UB-3, AC-5.1 (design D5, D7): from a no-commit checkout whose root record names a usable framework
    root, a run of every group starts D5's commands with `scripts/run_tests.py`, the engine, the hook tests and every
    report under the root, every checked path relative to the working directory; the baseline copy and the per-group
    JSON land in the root's reports/, and the checkout gets no reports/."""
    target = make_no_commit_checkout(base=tmp_path)
    root = make_framework_root(base=tmp_path)
    write_root_record(target=target, value=root.as_posix())
    expected = no_commit_commands(framework=root.as_posix(), scanned=SHORT_FILE_LIST)
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=RUN_GROUPS)
    commands = run.commands()
    assert commands == expected, (
        f"a no-commit run from a checkout whose root record names {root.as_posix()} does not start D5's commands with "
        f"the framework's files under that root; (started, expected) by check: "
        f"{mismatches(found=commands, expected=expected)}"
    )
    assert run.code == 0, f"every command exited 0, yet the run exited {run.code}:\n{run.out}"
    reports = root / REPORTS_DIR_NAME
    names = [GROUP_REPORT_NAME.format(group=group) for group in RUN_GROUPS] + [PurePosixPath(BASELINE_COPY_PATH).name]
    absent = [name for name in names if not (reports / name).is_file()]
    assert absent == [], f"the run wrote none of {absent} under {reports}:\n{run.out}"
    assert not (target / REPORTS_DIR_NAME).exists(), f"the run wrote {target / REPORTS_DIR_NAME}:\n{run.out}"


def test_a_failing_no_commit_check_stops_no_other(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #180 UB-2 (design D5): with the first command failing, a no-commit run of every group starts every check of
    every requested group, the three framework halves among them, one command each, and exits 1 with one failed
    check."""
    target = make_no_commit_checkout(base=tmp_path)
    recorder = NoteEchoingRecorder(scripted_exits=(FINDING_EXIT,))
    run = run_groups_in(monkeypatch=monkeypatch, capsys=capsys, target=target, groups=RUN_GROUPS, recorder=recorder)
    expected = [name for group in RUN_GROUPS for name in NO_COMMIT_ROWS[group]]
    missing = [name for name in FRAMEWORK_HALVES if name not in run.started]
    assert missing == [], f"the run started no {missing} after the first command failed:\n{run.out}"
    assert sorted(run.started) == sorted(expected), f"the run started {run.started}, not every check of {expected}"
    assert len(run.calls) == len(run.started), f"{len(run.started)} checks started {len(run.calls)} commands"
    assert run.code == 1, f"a run whose first command failed exited {run.code}:\n{run.out}"
    failed = [line for line in run.out.splitlines() if line.startswith(FAIL_LINE_PREFIX)]
    assert len(failed) == 1 and FAILED_BLOCK_ONE in run.out, f"expected one failed check, found {failed}:\n{run.out}"
