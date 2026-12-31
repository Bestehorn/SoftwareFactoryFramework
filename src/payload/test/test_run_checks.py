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
at the exclude file's path in the no-commit mode, and an ``install_mode`` whose import raises (a ``ModuleNotFoundError``
naming a module other than ``install_mode``) each exit 2 with the reason on standard error, no command started and no
report written (AC-6.2); and a record ``committed``, a marker without a record, neither, an absent ``install_mode``
(``sys.modules`` mapping the name to None, beside a ``no-commit`` record) and a project git names no clone for each list
the commands of ``CHECKS`` as today, the last with one line on standard error naming why (AC-6.3, UB-1). ``isolate``
pins ``sys.modules["install_mode"]`` to the product script and replaces its ``Clone.at`` by a stand-in whose git common
directory is the project's plain ``.git`` directory, raising ``NotAGitRepositoryError`` without one, so no git runs.

The child-process tests run ``run_check`` for ``security/bandit`` in a fresh interpreter whose stdio encoding is
set with ``PYTHONIOENCODING`` for that one subprocess, inside a scratch project under ``tmp_path`` that has no
``pyproject.toml`` — so bandit's B101 is not skipped. The in-process tests call the loaded module directly.

Run: ``python scripts/run_tests.py test/test_run_checks.py`` (needs bandit, the ``dev`` extra; no network).
"""

from __future__ import annotations

import copy
import importlib.util
import json
import logging
import os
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


def install_mode_whose_import_raises(*, target: Path, scratch: Path, monkeypatch: pytest.MonkeyPatch) -> set[str]:
    """An install_mode whose import raises a ModuleNotFoundError that names another module, first on sys.path and with
    sys.modules holding no install_mode, so `import install_mode` runs it: the refusal names the module it missed."""
    module_dir = scratch / RAISING_MODULE_DIR_NAME
    write_text_file(path=module_dir / INSTALL_MODE_SCRIPT.name, text=RAISING_INSTALL_MODE_SOURCE)
    monkeypatch.delitem(dic=sys.modules, name=INSTALL_MODE_MODULE)
    monkeypatch.syspath_prepend(path=str(module_dir))
    return {ABSENT_DEPENDENCY}


@pytest.mark.parametrize(
    "make_unreadable",
    [
        pytest.param(malformed_record, id="malformed-record"),
        pytest.param(directory_at_the_exclude_file, id="directory-at-the-exclude-file"),
        pytest.param(install_mode_whose_import_raises, id="install-mode-import-raises"),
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
