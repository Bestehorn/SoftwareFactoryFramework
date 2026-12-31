"""Tests for scripts/run_tests.py: the pytest command it builds in the committed install and in the no-commit mode.

What is proven (issue #180, design D1, D6, D8 and its Error handling): in the no-commit mode the argv adds no coverage
option for ``--coverage`` and equals the argv without it (AC-4.2); it carries one ``--ignore=<h>`` per hidden path,
before the caller's arguments (AC-4.1); and it is exactly the interpreter, ``-m pytest``, the reporting options, the
worker form's ``-n``, ``--junitxml=<path>``, the ignores and the caller's arguments (AC-1.1, AC-4.1, UB-2). ``main``
writes the coverage note as one ``WARNING`` record of its logger, so ``--print-command`` prints the argv alone (AC-4.2).
In the committed install, and wherever the mode is the committed install (a ``committed`` record, a marker without a
record, neither, ``install_mode`` absent beside the script, a directory git names no clone for, the last with one
``WARNING`` line naming why), the argv is today's, written out literally (UB-1, AC-6.3). The fail-fast flags are
refused in both modes (UB-2). A missing pytest's message names this interpreter's ``-m pip install pytest`` in the
no-commit mode and ``.[dev]`` in the committed install (AC-7.1). ``main`` reads the mode through
``install_mode.read_mode`` once, before it prints, probes pytest or starts anything (AC-6.1). A malformed record, a
directory at the exclude file's path, or an ``install_mode`` whose import raises ends the run before pytest, with the
reason in ``SystemExit.code`` (AC-6.2).

Seams: ``main(argv=...)`` runs in-process from a scratch project, the working directory. ``subprocess.call`` is a
recorder, so no pytest starts; ``subprocess.run`` fails the test, so no git runs; ``suite_slot`` is a stand-in that
records its label, so no test takes a slot of the per-user lock directory; ``os.cpu_count`` and ``has_xdist`` are
pinned, so every literal argv is the same on every machine. ``install_mode.Clone.at`` is a stand-in returning a clone
whose git common directory is the project's plain ``.git`` directory, so ``read_mode`` and ``hidden_paths`` read real
files; a project without ``.git`` raises ``NotAGitRepositoryError``. An ``install_mode`` absent beside the script, or
one whose import raises, is arranged with a copy of the script in a scratch directory, loaded under a name of its own,
while ``sys.modules`` and ``sys.path`` hold no other ``install_mode`` until the test ends.

Run: ``python scripts/run_tests.py src/payload/test/test_run_tests.py``.
"""

from __future__ import annotations

import contextlib
import importlib
import importlib.util
import itertools
import json
import logging
import shutil
import sys
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
SCRIPT_NAME = "run_tests.py"
SCRIPT = SCRIPTS_DIR / SCRIPT_NAME
MODULE_NAME = "run_tests"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location(name=MODULE_NAME, location=SCRIPT)
    assert spec is not None and spec.loader is not None, f"{SCRIPT} is missing"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[spec.name] = module  # dataclasses resolve postponed annotations through sys.modules
    spec.loader.exec_module(module=module)
    return module


run_tests = _load()

UTF8 = "utf-8"
LINE_END = "\n"
#: The logger run_tests writes its warnings through (design D1), unconfigured, so pytest's handlers capture them.
LOGGER_NAME = "run_tests"

# --- The argv, written out -----------------------------------------------------------------------------------------
PYTHON = sys.executable
PYTEST_MODULE_ARGS = ("-m", "pytest")
REPORTING_ARGS = ("-ra", "--tb=short", "--continue-on-collection-errors")
WORKERS_FLAG = "-n"
COVERAGE_ARGS = ("--cov=src", "--cov-report=term-missing", "--cov-fail-under=80")
COVERAGE_OPTION_PREFIX = "--cov"
JUNIT_PATH = "reports/junit.xml"
JUNIT_ARGS = ("--junit", JUNIT_PATH)
JUNIT_OPTION = f"--junitxml={JUNIT_PATH}"
IGNORE_PREFIX = "--ignore="
COVERAGE_FLAG = "--coverage"
PRINT_COMMAND_FLAG = "--print-command"
#: The caller's arguments of a run: a selector, so the run is wider than named test files.
CALLER_ARGS = ("-k", "app")
#: os.cpu_count while an argv is built: 8 cores give `--workers local` min(4, 8 // 4) = 2 workers.
PINNED_CORES = 8
LOCAL_WORKERS = "2"

# --- The scratch project (design D1, D2; install_mode's FILES) ------------------------------------------------------
PROJECT_NAME = "target"
GIT_DIR_NAME = ".git"
RECORD_FILE_NAME = "framework-install-mode.json"
MODE_MEMBER = "mode"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
RECORD_INDENT = 2
MALFORMED_RECORD_TEXT = '{"mode": '
INFO_DIR_NAME = "info"
EXCLUDE_FILE_NAME = "exclude"
MARKER_PATH = ".claude/FRAMEWORK_COMMIT"
MARKER_TEXT = f"{'0' * 40} 2026-12-31 v2026.12.31\n"
#: The hidden install's files and directories the project holds.
HIDDEN_FILES = ("scripts/run_tests.py", "test/test_reap_agent_temp.py")
HIDDEN_DIRECTORIES = (".claude", "venv")
#: The clone's exclude file, one line each.
EXCLUDE_LINES = (
    "# the hidden install",
    "/scripts/run_tests.py",
    "/.claude/",
    "__pycache__/",
    "/venv",
    "/CLAUDE.local.md",
    "/test/test_reap_agent_temp.py",
)
#: Design D2's rule applied to EXCLUDE_LINES in this layout: the anchored, wildcard-free entries naming an existing
#: path, the leading `/` and one trailing `/` dropped, in the file's order. The comment and `__pycache__/` are not
#: anchored, and `/CLAUDE.local.md` names no path that exists.
HIDDEN_PATHS = ("scripts/run_tests.py", ".claude", "venv", "test/test_reap_agent_temp.py")
IGNORE_OPTIONS = tuple(f"{IGNORE_PREFIX}{path}" for path in HIDDEN_PATHS)

# --- The messages (design D1, D6, D8) -------------------------------------------------------------------------------
#: Why the Clone.at stand-in names no clone, as `git rev-parse` reports a directory outside git.
NOT_A_CLONE_REASON = (
    "git rev-parse --git-common-dir exited 128: fatal: not a git repository (or any of the parent directories): .git"
)
NOT_READ_LINE = f"run_tests: the install mode was not read ({NOT_A_CLONE_REASON}); running as the committed install"
COVERAGE_NOTE = (
    "run_tests: the no-commit mode adds no coverage option; the target's own pytest configuration decides coverage"
)
REFUSED_TEMPLATE = "'{flag}' is refused"
PIP_INSTALL_PYTEST = f"{PYTHON} -m pip install pytest"
DEV_EXTRA = ".[dev]"
DEPENDENCY_MANIFEST = "dependency manifest"
PYTEST_MODULE = "pytest"

# --- A copy of the script beside another install_mode ---------------------------------------------------------------
INSTALL_MODE_MODULE = "install_mode"
INSTALL_MODE_FILE = "install_mode.py"
COPY_SCRIPTS_DIR = Path("framework") / "scripts"
COPY_NAME_PREFIX = "run_tests_copy_"
_COPY_COUNT = itertools.count()
IMPORT_SENTINEL = "INSTALL-MODE-IMPORT-REFUSED-180"
RAISING_INSTALL_MODE_SOURCE = f'raise RuntimeError("{IMPORT_SENTINEL}")\n'
#: A module no environment holds: an install_mode importing it raises a ModuleNotFoundError naming it, not install_mode.
ABSENT_DEPENDENCY = "sff_absent_dependency_180"
MISSING_DEPENDENCY_INSTALL_MODE_SOURCE = f"import {ABSENT_DEPENDENCY}\n"


@dataclass(frozen=True)
class WorkerForm:
    """One `--workers` form: the caller's arguments, and the `-n` part of the argv it gives with xdist importable."""

    args: tuple[str, ...]
    worker_args: tuple[str, ...]


WORKER_FORMS = [
    pytest.param(WorkerForm(args=(), worker_args=(WORKERS_FLAG, LOCAL_WORKERS)), id="workers-local-default"),
    pytest.param(WorkerForm(args=("--workers", "auto"), worker_args=(WORKERS_FLAG, "auto")), id="workers-auto"),
    pytest.param(WorkerForm(args=("--workers", "1"), worker_args=()), id="workers-1"),
    pytest.param(WorkerForm(args=("--workers", "3"), worker_args=(WORKERS_FLAG, "3")), id="workers-3"),
]
JUNIT_FORMS = [pytest.param(False, id="no-junit"), pytest.param(True, id="junit")]
COVERAGE_FORMS = [pytest.param(False, id="no-coverage"), pytest.param(True, id="coverage")]
MODE_FORMS = [pytest.param(MODE_COMMITTED, id="committed"), pytest.param(MODE_NO_COMMIT, id="no-commit")]


@dataclass
class CallRecorder:
    """Stands in for subprocess.call: records every argv and answers 0, so no pytest starts."""

    calls: list[tuple[str, ...]] = field(default_factory=list)

    def __call__(self, args: Sequence[str], **kwargs: object) -> int:
        self.calls.append(tuple(args))
        return 0


@dataclass
class SlotRecorder:
    """Stands in for suite_semaphore.suite_slot: records each label and holds no slot of the per-user lock directory."""

    labels: list[str] = field(default_factory=list)

    @contextlib.contextmanager
    def __call__(self, *, label: str) -> Iterator[None]:
        self.labels.append(label)
        yield


@dataclass
class StandIns:
    """The recorders `prepare` installs: subprocess.call's and suite_slot's."""

    call: CallRecorder = field(default_factory=CallRecorder)
    slot: SlotRecorder = field(default_factory=SlotRecorder)


def refuse_subprocess(*popenargs: object, **kwargs: object) -> None:
    raise AssertionError(f"run_tests started a real process: {popenargs} {kwargs}")


def prepare(*, monkeypatch: pytest.MonkeyPatch, module: ModuleType) -> StandIns:
    """Pin what an argv depends on and run nothing, in `module` (run_tests or a copy): os.cpu_count answers
    PINNED_CORES, has_xdist True, subprocess.call is a CallRecorder, subprocess.run fails the test, and suite_slot is
    a SlotRecorder. Returns the two recorders."""
    stand_ins = StandIns()
    monkeypatch.setattr(target=module.os, name="cpu_count", value=lambda: PINNED_CORES)
    monkeypatch.setattr(target=module, name="has_xdist", value=lambda: True)
    monkeypatch.setattr(target=module.subprocess, name="call", value=stand_ins.call)
    monkeypatch.setattr(target=module.subprocess, name="run", value=refuse_subprocess)
    monkeypatch.setattr(target=module, name="suite_slot", value=stand_ins.slot)
    return stand_ins


def product_install_mode() -> ModuleType:
    """The install_mode run_tests imports from its own directory (design D1), asserted to be the product script."""
    module = importlib.import_module(name=INSTALL_MODE_MODULE)
    location = Path(str(module.__file__)).resolve()
    expected = (SCRIPTS_DIR / INSTALL_MODE_FILE).resolve()
    assert location == expected, f"`import {INSTALL_MODE_MODULE}` loads {location}, not {expected}"
    return module


def install_clone_stand_in(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """Replace `install_mode.Clone.at` for the rest of the test: a root holding a `.git` directory is a clone whose
    git common directory is that directory, and any other root raises `NotAGitRepositoryError` with
    NOT_A_CLONE_REASON. No git runs. Returns the install_mode module."""
    install_mode = product_install_mode()

    def clone_at(cls: Any, *, root: Path) -> Any:
        common = root / GIT_DIR_NAME
        if not common.is_dir():
            raise install_mode.NotAGitRepositoryError(message=NOT_A_CLONE_REASON)
        return cls(root=root, common=common)

    monkeypatch.setattr(target=install_mode.Clone, name="at", value=classmethod(clone_at))
    return install_mode


def record_text(*, mode: str) -> str:
    """The mode record holding `mode`, as `install_mode.record_mode` writes it: indent 2 and a line feed."""
    return json.dumps(obj={MODE_MEMBER: mode}, indent=RECORD_INDENT) + LINE_END


def write_text_file(*, path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data=text, encoding=UTF8)


def make_project(*, base: Path, record: str | None, marker: bool = False, git: bool = True) -> Path:
    """`base/target`: the hidden install's HIDDEN_FILES and HIDDEN_DIRECTORIES; with `marker`, `.claude/
    FRAMEWORK_COMMIT`; with `git`, a `.git` directory, its git common directory, holding the exclude file
    EXCLUDE_LINES and, where `record` is given, the mode record holding exactly that text."""
    project = base / PROJECT_NAME
    for relative in HIDDEN_FILES:
        write_text_file(path=project / relative, text="")
    for relative in HIDDEN_DIRECTORIES:
        (project / relative).mkdir(parents=True, exist_ok=True)
    if marker:
        write_text_file(path=project / MARKER_PATH, text=MARKER_TEXT)
    if git:
        exclude = project / GIT_DIR_NAME / INFO_DIR_NAME / EXCLUDE_FILE_NAME
        write_text_file(path=exclude, text=LINE_END.join(EXCLUDE_LINES) + LINE_END)
        if record is not None:
            write_text_file(path=project / GIT_DIR_NAME / RECORD_FILE_NAME, text=record)
    return project


def arrange_project(
    *, base: Path, monkeypatch: pytest.MonkeyPatch, record: str | None, marker: bool = False, git: bool = True
) -> Path:
    """make_project's project as the working directory, with the Clone.at stand-in installed."""
    project = make_project(base=base, record=record, marker=marker, git=git)
    monkeypatch.chdir(path=project)
    install_clone_stand_in(monkeypatch=monkeypatch)
    return project


def load_copy(*, monkeypatch: pytest.MonkeyPatch, scripts: Path, install_mode_source: str | None) -> ModuleType:
    """A copy of run_tests.py in `scripts`, loaded afresh under a name of its own that sys.modules holds until the test
    ends, beside `scripts/install_mode.py` holding `install_mode_source`, or beside no install_mode.py when it is None.
    Until the test ends sys.modules holds no install_mode and sys.path no entry holding an install_mode.py, so the only
    install_mode the copy can import is the one beside it."""
    scripts.mkdir(parents=True)
    copy = scripts / SCRIPT_NAME
    shutil.copyfile(src=SCRIPT, dst=copy)
    if install_mode_source is not None:
        write_text_file(path=scripts / INSTALL_MODE_FILE, text=install_mode_source)
    monkeypatch.delitem(dic=sys.modules, name=INSTALL_MODE_MODULE, raising=False)
    kept = [entry for entry in sys.path if not (Path(entry) / INSTALL_MODE_FILE).exists()]
    monkeypatch.setattr(target=sys, name="path", value=kept)
    importlib.invalidate_caches()
    name = f"{COPY_NAME_PREFIX}{next(_COPY_COUNT)}"
    spec = importlib.util.spec_from_file_location(name=name, location=copy)
    assert spec is not None and spec.loader is not None, f"{copy} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    spec.loader.exec_module(module=module)
    return module


def run_tests_main(*, module: ModuleType, argv: Sequence[str]) -> object:
    """`module.main(argv=argv)` in the working directory: its return value, or the code of a SystemExit it raised."""
    try:
        return module.main(argv=list(argv))
    except SystemExit as exit_request:
        return exit_request.code


def caller_argv(*, form: WorkerForm, coverage: bool, junit: bool) -> list[str]:
    """The arguments a caller passes: the worker form, `--coverage`, `--junit reports/junit.xml`, then CALLER_ARGS."""
    return [*form.args, *([COVERAGE_FLAG] if coverage else []), *(JUNIT_ARGS if junit else ()), *CALLER_ARGS]


def todays_command(
    *, worker_args: tuple[str, ...], coverage: bool, junit: bool, extra: Sequence[str]
) -> tuple[str, ...]:
    """Today's argv, written out: the interpreter, `-m pytest`, the reporting options, the worker form's `-n`, the
    coverage options, `--junitxml=`, then the caller's arguments."""
    return (
        PYTHON,
        *PYTEST_MODULE_ARGS,
        *REPORTING_ARGS,
        *worker_args,
        *(COVERAGE_ARGS if coverage else ()),
        *((JUNIT_OPTION,) if junit else ()),
        *extra,
    )


def no_commit_command(*, worker_args: tuple[str, ...], junit: bool, extra: Sequence[str]) -> tuple[str, ...]:
    """The no-commit argv of design D6, written out: the interpreter, `-m pytest`, the reporting options, the worker
    form's `-n`, `--junitxml=`, one `--ignore=<h>` per hidden path, then the caller's arguments."""
    return (
        PYTHON,
        *PYTEST_MODULE_ARGS,
        *REPORTING_ARGS,
        *worker_args,
        *((JUNIT_OPTION,) if junit else ()),
        *IGNORE_OPTIONS,
        *extra,
    )


def script_records(*, caplog: pytest.LogCaptureFixture) -> list[tuple[str, int]]:
    """Every record run_tests' logger wrote in the test's call phase: (message, level)."""
    return [(record.getMessage(), record.levelno) for record in caplog.records if record.name == LOGGER_NAME]


def path_texts(*, path: Path) -> frozenset[str]:
    """The texts by which a message may name `path`: as given and resolved, each in the platform's and the `/` form."""
    return frozenset(text for form in (path, path.resolve()) for text in (str(form), form.as_posix()))


# --- The no-commit command (design D6) ------------------------------------------------------------------------------


@pytest.mark.parametrize("junit", JUNIT_FORMS)
@pytest.mark.parametrize("form", WORKER_FORMS)
def test_no_commit_coverage_adds_no_coverage_option(
    form: WorkerForm, junit: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.2, AC-1.1 (design D6): in the no-commit mode the argv of a run with `--coverage` equals exactly the argv of
    the same run without it, and holds no `--cov` option."""
    arrange_project(base=tmp_path, monkeypatch=monkeypatch, record=record_text(mode=MODE_NO_COMMIT))
    stand_ins = prepare(monkeypatch=monkeypatch, module=run_tests)
    with_coverage = caller_argv(form=form, coverage=True, junit=junit)
    without_coverage = caller_argv(form=form, coverage=False, junit=junit)
    codes = [run_tests_main(module=run_tests, argv=argv) for argv in (with_coverage, without_coverage)]
    calls = stand_ins.call.calls
    assert len(calls) == 2, f"two no-commit runs started {len(calls)} command(s): {calls}"
    assert calls[0] == calls[1], (
        f"in the no-commit mode `{' '.join(with_coverage)}` built\n  {calls[0]}\nand `{' '.join(without_coverage)}` "
        f"built\n  {calls[1]}"
    )
    coverage_options = [part for part in calls[0] if part.startswith(COVERAGE_OPTION_PREFIX)]
    assert coverage_options == [], f"the no-commit argv carries coverage options {coverage_options}: {calls[0]}"
    assert codes == [0, 0], f"the recorded runs exited {codes}"


@pytest.mark.parametrize(
    "extra",
    [
        pytest.param(CALLER_ARGS, id="a-selector"),
        pytest.param(("test/test_reap_agent_temp.py",), id="a-hidden-framework-test-by-name"),
    ],
)
def test_no_commit_command_ignores_every_hidden_path(
    extra: tuple[str, ...], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.1 (design D2, D6): in the no-commit mode the argv carries one `--ignore=<h>` per hidden path, in the
    exclude file's order, each before the caller's arguments, which end the argv."""
    arrange_project(base=tmp_path, monkeypatch=monkeypatch, record=record_text(mode=MODE_NO_COMMIT))
    stand_ins = prepare(monkeypatch=monkeypatch, module=run_tests)
    code = run_tests_main(module=run_tests, argv=extra)
    calls = stand_ins.call.calls
    assert len(calls) == 1, f"one no-commit run started {len(calls)} command(s): {calls}"
    argv = calls[0]
    ignores = [part for part in argv if part.startswith(IGNORE_PREFIX)]
    assert ignores == list(IGNORE_OPTIONS), (
        f"the no-commit argv ignores {ignores}, not one {IGNORE_PREFIX}<h> per hidden path {list(HIDDEN_PATHS)}: {argv}"
    )
    caller_start = len(argv) - len(extra)
    assert argv[caller_start:] == extra, f"the no-commit argv does not end with the caller's arguments {extra}: {argv}"
    late = [part for index, part in enumerate(argv) if part.startswith(IGNORE_PREFIX) and index >= caller_start]
    assert late == [], f"{late} come after the caller's first argument: {argv}"
    assert code == 0, f"the recorded run exited {code}"


@pytest.mark.parametrize("junit", JUNIT_FORMS)
@pytest.mark.parametrize("form", WORKER_FORMS)
def test_no_commit_command_keeps_reporting_workers_and_junit(
    form: WorkerForm, junit: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.1, AC-4.1, UB-2 (design D6): the no-commit argv is exactly the interpreter, `-m pytest`, the reporting
    options, the worker form's `-n`, `--junitxml=<path>`, one `--ignore=<h>` per hidden path, then the caller's
    arguments, written out."""
    arrange_project(base=tmp_path, monkeypatch=monkeypatch, record=record_text(mode=MODE_NO_COMMIT))
    stand_ins = prepare(monkeypatch=monkeypatch, module=run_tests)
    argv = caller_argv(form=form, coverage=False, junit=junit)
    code = run_tests_main(module=run_tests, argv=argv)
    expected = no_commit_command(worker_args=form.worker_args, junit=junit, extra=CALLER_ARGS)
    assert stand_ins.call.calls == [expected], (
        f"in the no-commit mode `{' '.join(argv)}` started\n  {stand_ins.call.calls}\nnot\n  {[expected]}"
    )
    assert code == 0, f"the recorded run exited {code}"


def test_no_commit_coverage_note_goes_to_standard_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-4.2 (design D1, D6): in the no-commit mode `--print-command --coverage` prints the argv alone on standard
    output, and the coverage note is one WARNING record of run_tests' logger, which writes to standard error."""
    caplog.set_level(level=logging.DEBUG)
    arrange_project(base=tmp_path, monkeypatch=monkeypatch, record=record_text(mode=MODE_NO_COMMIT))
    stand_ins = prepare(monkeypatch=monkeypatch, module=run_tests)
    capsys.readouterr()
    code = run_tests_main(module=run_tests, argv=[PRINT_COMMAND_FLAG, COVERAGE_FLAG])
    streams = capsys.readouterr()
    expected = no_commit_command(worker_args=(WORKERS_FLAG, LOCAL_WORKERS), junit=False, extra=())
    assert streams.out == " ".join(expected) + LINE_END, (
        f"`{PRINT_COMMAND_FLAG} {COVERAGE_FLAG}` in the no-commit mode printed\n{streams.out!r}\nnot the argv alone\n"
        f"{' '.join(expected)!r}"
    )
    message = streams.err + caplog.text
    assert COVERAGE_NOTE in message, f"the coverage note {COVERAGE_NOTE!r} is not on standard error: {message!r}"
    records = script_records(caplog=caplog)
    assert records == [(COVERAGE_NOTE, logging.WARNING)], (
        f"run_tests' logger wrote {records}, not the one WARNING record {COVERAGE_NOTE!r}"
    )
    assert stand_ins.call.calls == [], f"`{PRINT_COMMAND_FLAG}` started {stand_ins.call.calls}"
    assert code == 0, f"`{PRINT_COMMAND_FLAG} {COVERAGE_FLAG}` exited {code}"


# --- The committed install (UB-1, AC-6.3) ---------------------------------------------------------------------------


@pytest.mark.parametrize("junit", JUNIT_FORMS)
@pytest.mark.parametrize("coverage", COVERAGE_FORMS)
@pytest.mark.parametrize("form", WORKER_FORMS)
def test_committed_command_is_todays(
    form: WorkerForm, coverage: bool, junit: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """UB-1 (design D1, D6): from a clone whose record is `committed`, whose exclude file names hidden paths, a run
    starts today's argv, written out: the coverage options for `--coverage` and no `--ignore=`."""
    arrange_project(base=tmp_path, monkeypatch=monkeypatch, record=record_text(mode=MODE_COMMITTED))
    stand_ins = prepare(monkeypatch=monkeypatch, module=run_tests)
    argv = caller_argv(form=form, coverage=coverage, junit=junit)
    code = run_tests_main(module=run_tests, argv=argv)
    expected = todays_command(worker_args=form.worker_args, coverage=coverage, junit=junit, extra=CALLER_ARGS)
    assert stand_ins.call.calls == [expected], (
        f"in the committed install `{' '.join(argv)}` started\n  {stand_ins.call.calls}\nnot today's\n  {[expected]}"
    )
    assert code == 0, f"the recorded run exited {code}"


def arrange_record_committed(*, base: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    arrange_project(base=base, monkeypatch=monkeypatch, record=record_text(mode=MODE_COMMITTED))
    return run_tests


def arrange_marker_without_record(*, base: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    arrange_project(base=base, monkeypatch=monkeypatch, record=None, marker=True)
    return run_tests


def arrange_neither_record_nor_marker(*, base: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    arrange_project(base=base, monkeypatch=monkeypatch, record=None)
    return run_tests


def arrange_install_mode_absent(*, base: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """A copy of the script with no install_mode.py beside it, run from a clone whose record is `no-commit`: an install
    older than #177 has no mode script (design D1, step 1)."""
    project = make_project(base=base, record=record_text(mode=MODE_NO_COMMIT))
    monkeypatch.chdir(path=project)
    return load_copy(monkeypatch=monkeypatch, scripts=base / COPY_SCRIPTS_DIR, install_mode_source=None)


def arrange_not_a_clone(*, base: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    arrange_project(base=base, monkeypatch=monkeypatch, record=None, git=False)
    return run_tests


@dataclass(frozen=True)
class CommittedState:
    """A state the mode reads as the committed install: how to arrange it, and the one WARNING line it writes."""

    arrange: Callable[..., ModuleType]
    warning: str | None


@pytest.mark.parametrize(
    "state",
    [
        pytest.param(CommittedState(arrange=arrange_record_committed, warning=None), id="record-committed"),
        pytest.param(CommittedState(arrange=arrange_marker_without_record, warning=None), id="marker-and-no-record"),
        pytest.param(CommittedState(arrange=arrange_neither_record_nor_marker, warning=None), id="neither"),
        pytest.param(CommittedState(arrange=arrange_install_mode_absent, warning=None), id="install-mode-absent"),
        pytest.param(CommittedState(arrange=arrange_not_a_clone, warning=NOT_READ_LINE), id="not-a-git-repository"),
    ],
)
def test_committed_states_print_todays_command(
    state: CommittedState,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-6.3, UB-1 (design D1, Error handling): in each state the mode reads as the committed install,
    `--print-command --coverage --junit reports/junit.xml` prints today's argv, written out. A directory git names no
    clone for writes one WARNING record of run_tests' logger naming why the mode was not read; every other state
    writes none."""
    caplog.set_level(level=logging.DEBUG)
    module = state.arrange(base=tmp_path, monkeypatch=monkeypatch)
    stand_ins = prepare(monkeypatch=monkeypatch, module=module)
    capsys.readouterr()
    code = run_tests_main(module=module, argv=[PRINT_COMMAND_FLAG, COVERAGE_FLAG, *JUNIT_ARGS])
    streams = capsys.readouterr()
    expected = todays_command(worker_args=(WORKERS_FLAG, LOCAL_WORKERS), coverage=True, junit=True, extra=())
    assert streams.out == " ".join(expected) + LINE_END, (
        f"`{PRINT_COMMAND_FLAG}` printed\n{streams.out!r}\nnot today's argv\n{' '.join(expected)!r}"
    )
    records = script_records(caplog=caplog)
    if state.warning is None:
        assert records == [], f"run_tests' logger wrote {records} in a state with no message"
        assert streams.err == "", f"standard error holds {streams.err!r} in a state with no message"
    else:
        message = streams.err + caplog.text
        assert state.warning in message, f"the line {state.warning!r} is not on standard error: {message!r}"
        assert records == [(state.warning, logging.WARNING)], (
            f"run_tests' logger wrote {records}, not the one WARNING record {state.warning!r}"
        )
    assert stand_ins.call.calls == [], f"`{PRINT_COMMAND_FLAG}` started {stand_ins.call.calls}"
    assert code == 0, f"`{PRINT_COMMAND_FLAG}` exited {code}"


# --- Both modes (UB-2, AC-7.1, AC-6.1, AC-6.2) ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("flags", "refused"),
    [
        pytest.param(("-x",), "-x", id="x"),
        pytest.param(("--exitfirst",), "--exitfirst", id="exitfirst"),
        pytest.param(("--maxfail=2",), "--maxfail=2", id="maxfail-joined"),
        pytest.param(("--maxfail", "2"), "--maxfail", id="maxfail-separate"),
        pytest.param(("--stepwise",), "--stepwise", id="stepwise"),
        pytest.param(("--sw",), "--sw", id="sw"),
    ],
)
@pytest.mark.parametrize("mode", MODE_FORMS)
def test_fail_fast_is_refused_in_both_modes(
    mode: str,
    flags: tuple[str, ...],
    refused: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """UB-2: in the committed install and in the no-commit mode a fail-fast flag ends the run with a message naming
    it as refused, before anything is printed or started."""
    arrange_project(base=tmp_path, monkeypatch=monkeypatch, record=record_text(mode=mode))
    stand_ins = prepare(monkeypatch=monkeypatch, module=run_tests)
    capsys.readouterr()
    code = run_tests_main(module=run_tests, argv=[*flags, *CALLER_ARGS])
    streams = capsys.readouterr()
    expected = REFUSED_TEMPLATE.format(flag=refused)
    assert isinstance(code, str) and expected in code, (
        f"`{' '.join(flags)}` in the {mode} mode ended with {code!r}, not a message holding {expected!r}"
    )
    assert stand_ins.call.calls == [], f"the refused run started {stand_ins.call.calls}"
    assert stand_ins.slot.labels == [], f"the refused run took a suite slot {stand_ins.slot.labels}"
    assert streams.out == "", f"the refused run printed {streams.out!r}"


def missing_pytest_exit(*, base: Path, mode: str, monkeypatch: pytest.MonkeyPatch) -> tuple[object, StandIns]:
    """A run from a clone whose record holds `mode`, with pytest not importable for the run's duration only: the code of
    the SystemExit it raised (or its return value), and the recorders."""
    arrange_project(base=base, monkeypatch=monkeypatch, record=record_text(mode=mode))
    stand_ins = prepare(monkeypatch=monkeypatch, module=run_tests)
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(dic=sys.modules, name=PYTEST_MODULE, value=None)
        code = run_tests_main(module=run_tests, argv=CALLER_ARGS)
    return code, stand_ins


def test_missing_pytest_names_its_pip_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-7.1 (design D8): with pytest missing, the no-commit message names this interpreter's `-m pip install pytest`
    and holds neither `.[dev]` nor `dependency manifest`; the committed install's message still names `.[dev]`. No
    command starts in either."""
    no_commit, no_commit_stand_ins = missing_pytest_exit(
        base=tmp_path / MODE_NO_COMMIT, mode=MODE_NO_COMMIT, monkeypatch=monkeypatch
    )
    assert isinstance(no_commit, str), f"a no-commit run without pytest ended with {no_commit!r}, not a message"
    assert PIP_INSTALL_PYTEST in no_commit, f"the no-commit message does not name {PIP_INSTALL_PYTEST!r}:\n{no_commit}"
    assert DEV_EXTRA not in no_commit, f"the no-commit message names the target's {DEV_EXTRA}:\n{no_commit}"
    assert DEPENDENCY_MANIFEST not in no_commit, f"the no-commit message names a {DEPENDENCY_MANIFEST}:\n{no_commit}"
    assert no_commit_stand_ins.call.calls == [], f"the no-commit run started {no_commit_stand_ins.call.calls}"
    committed, committed_stand_ins = missing_pytest_exit(
        base=tmp_path / MODE_COMMITTED, mode=MODE_COMMITTED, monkeypatch=monkeypatch
    )
    assert isinstance(committed, str) and DEV_EXTRA in committed, (
        f"the committed install's message does not name {DEV_EXTRA}: {committed!r}"
    )
    assert committed_stand_ins.call.calls == [], f"the committed run started {committed_stand_ins.call.calls}"


@pytest.mark.parametrize("print_command", [pytest.param(True, id="print-command"), pytest.param(False, id="run")])
@pytest.mark.parametrize("mode", MODE_FORMS)
def test_the_mode_is_read_once_before_the_command(
    mode: str,
    print_command: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-6.1 (design D1): `main` calls `install_mode.read_mode` once, and at that call nothing has been printed on
    either stream, no command started and pytest not yet probed (`require_pytest`)."""
    install_mode = arrange_project_and_stand_in(base=tmp_path, monkeypatch=monkeypatch, mode=mode)
    stand_ins = prepare(monkeypatch=monkeypatch, module=run_tests)
    probes: list[dict[str, object]] = []
    original_require_pytest = run_tests.require_pytest

    def counting_require_pytest(**kwargs: object) -> None:
        probes.append(dict(kwargs))
        original_require_pytest(**kwargs)

    monkeypatch.setattr(target=run_tests, name="require_pytest", value=counting_require_pytest)
    seen: list[tuple[str, str, int, int]] = []
    original_read_mode = install_mode.read_mode

    def counting_read_mode(**kwargs: object) -> object:
        streams = capsys.readouterr()
        seen.append((streams.out, streams.err, len(stand_ins.call.calls), len(probes)))
        return original_read_mode(**kwargs)

    monkeypatch.setattr(target=install_mode, name="read_mode", value=counting_read_mode)
    capsys.readouterr()
    argv = [PRINT_COMMAND_FLAG, *CALLER_ARGS] if print_command else list(CALLER_ARGS)
    code = run_tests_main(module=run_tests, argv=argv)
    assert len(seen) == 1, f"`{' '.join(argv)}` in the {mode} mode read the install mode {len(seen)} times: {seen}"
    assert seen == [("", "", 0, 0)], (
        f"before the install mode was read, (standard output, standard error, commands started, pytest probes) were "
        f"{seen[0]}"
    )
    assert code == 0, f"`{' '.join(argv)}` exited {code}"


def arrange_project_and_stand_in(*, base: Path, monkeypatch: pytest.MonkeyPatch, mode: str) -> ModuleType:
    """A clone whose record holds `mode` as the working directory, with the Clone.at stand-in: the install_mode
    module, whose `read_mode` a test may wrap."""
    arrange_project(base=base, monkeypatch=monkeypatch, record=record_text(mode=mode))
    return product_install_mode()


@dataclass(frozen=True)
class Arranged:
    """What a refusal row runs: the loaded run_tests (the product module or a copy), and the names its reason holds,
    each as the set of texts any one of which names it."""

    module: ModuleType
    names: tuple[frozenset[str], ...]


def arrange_malformed_record(*, base: Path, monkeypatch: pytest.MonkeyPatch) -> Arranged:
    project = arrange_project(base=base, monkeypatch=monkeypatch, record=MALFORMED_RECORD_TEXT)
    return Arranged(module=run_tests, names=(path_texts(path=project / GIT_DIR_NAME / RECORD_FILE_NAME),))


def arrange_directory_at_the_exclude_file(*, base: Path, monkeypatch: pytest.MonkeyPatch) -> Arranged:
    """A no-commit clone whose exclude file's path is a directory, so the hidden paths cannot be read (design D2)."""
    project = arrange_project(base=base, monkeypatch=monkeypatch, record=record_text(mode=MODE_NO_COMMIT))
    exclude = project / GIT_DIR_NAME / INFO_DIR_NAME / EXCLUDE_FILE_NAME
    exclude.unlink()
    exclude.mkdir()
    return Arranged(module=run_tests, names=(path_texts(path=exclude),))


def arrange_raising_install_mode(*, base: Path, monkeypatch: pytest.MonkeyPatch) -> Arranged:
    project = make_project(base=base, record=record_text(mode=MODE_NO_COMMIT))
    monkeypatch.chdir(path=project)
    module = load_copy(
        monkeypatch=monkeypatch, scripts=base / COPY_SCRIPTS_DIR, install_mode_source=RAISING_INSTALL_MODE_SOURCE
    )
    return Arranged(module=module, names=(frozenset({IMPORT_SENTINEL}),))


def arrange_install_mode_missing_a_module(*, base: Path, monkeypatch: pytest.MonkeyPatch) -> Arranged:
    """An install_mode whose own import raises a ModuleNotFoundError naming another module: not an absent install_mode
    (design D1, step 1)."""
    project = make_project(base=base, record=record_text(mode=MODE_NO_COMMIT))
    monkeypatch.chdir(path=project)
    module = load_copy(
        monkeypatch=monkeypatch,
        scripts=base / COPY_SCRIPTS_DIR,
        install_mode_source=MISSING_DEPENDENCY_INSTALL_MODE_SOURCE,
    )
    return Arranged(module=module, names=(frozenset({ABSENT_DEPENDENCY}),))


@pytest.mark.parametrize(
    "arrange",
    [
        pytest.param(arrange_malformed_record, id="a-malformed-record"),
        pytest.param(arrange_directory_at_the_exclude_file, id="a-directory-at-the-exclude-file"),
        pytest.param(arrange_raising_install_mode, id="an-install-mode-whose-import-raises"),
        pytest.param(arrange_install_mode_missing_a_module, id="an-install-mode-importing-a-missing-module"),
    ],
)
def test_an_unreadable_state_refuses_before_pytest(
    arrange: Callable[..., Arranged],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-6.2 (design D1, Error handling): an install mode state that cannot be read ends the run through `sys.exit`
    with the reason as `SystemExit.code`, before anything is printed, a suite slot is taken or pytest starts."""
    arranged = arrange(base=tmp_path, monkeypatch=monkeypatch)
    stand_ins = prepare(monkeypatch=monkeypatch, module=arranged.module)
    capsys.readouterr()
    code = run_tests_main(module=arranged.module, argv=CALLER_ARGS)
    streams = capsys.readouterr()
    assert isinstance(code, str), (
        f"the run ended with {code!r}, not a refusal whose reason is SystemExit's code, after starting "
        f"{stand_ins.call.calls}"
    )
    unnamed = [sorted(forms) for forms in arranged.names if not any(form in code for form in forms)]
    assert unnamed == [], f"the refusal names none of {unnamed}: {code!r}"
    assert stand_ins.call.calls == [], f"the refused run started {stand_ins.call.calls}"
    assert stand_ins.slot.labels == [], f"the refused run took a suite slot {stand_ins.slot.labels}"
    assert streams.out == "", f"the refused run printed {streams.out!r}"
