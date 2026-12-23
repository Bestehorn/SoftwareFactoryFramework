"""Tests for scripts/suite_semaphore.py, the host-wide cap on concurrent local test suites.

The first rows pin TODAY's behaviour, before issue #94 changes the module (AC-5.1): the CLI's ``run``, ``status``,
``selftest`` and ``--help`` (UB-2, AC-5.2), the public signatures and ``SuiteSlotTimeout`` (UB-1), the cap and the
waiter's poll and announce rhythm (UB-3), the ``.info`` file and its removal at release (UB-4), and the
``suite_slot`` import of ``run_tests.py`` (UB-5).

Isolation: every lock directory lives under ``tmp_path``. An autouse fixture replaces the loaded module's
``default_lock_dir`` with one that fails the test, and every child that runs the CLI gets ``--lock-dir``. A child is
``sys.executable`` run through ``subprocess.run`` within ``CHILD_TIMEOUT_SECONDS``. The waiter's rhythm is asserted
under a fake clock with scripted refusals, so no test sleeps through a poll interval.

Run: ``python scripts/run_tests.py src/payload/test/test_suite_semaphore.py``.
"""

from __future__ import annotations

import contextlib
import importlib.util
import inspect
import io
import json
import os
import subprocess
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from datetime import datetime
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
SCRIPT = SCRIPTS_DIR / "suite_semaphore.py"
MODULE_NAME = "suite_semaphore"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location(name=MODULE_NAME, location=SCRIPT)
    assert spec is not None and spec.loader is not None, f"{SCRIPT} is missing"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module=module)
    return module


semaphore = _load()

#: The bound on every child process; a child that waits gives up within it.
CHILD_TIMEOUT_SECONDS = 60
#: How often `_wait_until` re-checks its condition.
WAIT_POLL_SECONDS = 0.05
LOCK_DIR_NAME = "locks"
ATTRIBUTE_DEFAULT_LOCK_DIR = "default_lock_dir"
ATTRIBUTE_TIME = "time"
ATTRIBUTE_TRY_ACQUIRE = "try_acquire"
PER_USER_LOCK_DIR_REACHED = "the per-user lock directory was reached; every test passes a lock dir under tmp_path"

OPT_LOCK_DIR = "--lock-dir"
OPT_CAP = "--cap"
OPT_LABEL = "--label"
OPT_TIMEOUT = "--timeout"
OPT_HELP = "--help"
END_OF_OPTIONS = "--"
SUB_RUN = "run"
SUB_STATUS = "status"
SUB_SELFTEST = "selftest"
PYTHON_PROGRAM_FLAG = "-c"

HOLDER_LABEL = "pinned holder"
CONTENDER_LABEL = "pinned contender"
WAITER_LABEL = "pinned waiter"
RUN_LABEL = "pinned run"
SLOT_LABEL = "pinned slot"

EXPECTED_EXIT_BUSY = 75
EXPECTED_NO_COMMAND_EXIT = 2
EXPECTED_MAX_CAP = 16
EXPECTED_POLL_SECONDS = 2.0
EXPECTED_ANNOUNCE_EVERY_SECONDS = 60.0
CHOSEN_EXIT_CODE = 7
TIMEOUT_ZERO = "0"
NO_COMMAND_MESSAGE = "suite_semaphore run: no command given after `--`"
TIMEOUT_TEMPLATE = "suite_semaphore: all {cap} slot(s) stayed busy for {timeout}s ({holders}); nothing was run"
ANNOUNCE_TEMPLATE = "suite_semaphore: all {cap} slot(s) busy ({holders}); waiting for one [{label}]\n"
HELD_PART_TEMPLATE = "slot {index}: {label} pid {pid} since {since}"
FREE_PART_TEMPLATE = "slot {index}: free"
STATUS_HEADER_TEMPLATE = "suite_semaphore: {cap} slot(s) in {lock_dir}"
STATUS_HELD_TEMPLATE = "  slot {index}: {label}  pid {pid}  since {since}  cwd {cwd}"
STATUS_FREE_TEMPLATE = "  slot {index}: free"
HELP_SUBCOMMANDS = "{status,run,selftest}"
SELFTEST_PASS_PREFIX = "  PASS  "
SELFTEST_SUMMARY_TEMPLATE = "suite_semaphore selftest: {passed} passed, 0 failed"

LOCK_FILE_TEMPLATE = "slot-{index}.lock"
INFO_FILE_TEMPLATE = "slot-{index}.info"
CAP_FILENAME = "cap"
INFO_PID = "pid"
INFO_LABEL = "label"
INFO_CWD = "cwd"
INFO_STARTED_AT = "started_at"
INFO_KEYS = frozenset({INFO_PID, INFO_LABEL, INFO_CWD, INFO_STARTED_AT})
STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

#: The cap file's text and the cap it yields with `CAP_CPU_COUNT` cores, whose default cap is `CAP_DEFAULT`.
CAP_CPU_COUNT = 8
CAP_DEFAULT = 2
CAP_FILE_CASES: tuple[tuple[str, int], ...] = (
    ("1", 1),
    (str(EXPECTED_MAX_CAP), EXPECTED_MAX_CAP),
    (" 5\n", 5),
    ("0", CAP_DEFAULT),
    (str(EXPECTED_MAX_CAP + 1), CAP_DEFAULT),
    ("-1", CAP_DEFAULT),
    ("1.5", CAP_DEFAULT),
    ("two", CAP_DEFAULT),
    ("", CAP_DEFAULT),
)
#: A core count and the default cap it yields: a quarter of the cores, floor 1.
DEFAULT_CAP_CASES: tuple[tuple[int, int], ...] = ((0, 1), (1, 1), (4, 1), (7, 1), (8, 2), (64, 16))
CAP_FROM_FILE = 3

EXIT_PROGRAM_TEMPLATE = "import sys; sys.exit({code})"
TOUCH_PROGRAM = "import pathlib, sys; pathlib.Path(sys.argv[1]).touch()"
MARKER_NAME = "command-ran.marker"
PROBE_ERROR = "error"
PROBE_SAME = "same"
PROBE_SOURCE = "source"
#: Imports run_tests with the scripts directory (argv[1]) first on sys.path and reports what it bound.
IMPORT_PROBE = (
    "import json, sys; sys.path.insert(0, sys.argv[1]); import run_tests, suite_semaphore; "
    f"print(json.dumps({{{PROBE_ERROR!r}: run_tests.SLOT_IMPORT_ERROR, "
    f"{PROBE_SAME!r}: run_tests.suite_slot is suite_semaphore.suite_slot, "
    f"{PROBE_SOURCE!r}: suite_semaphore.__file__}}))"
)

EMPTY = inspect.Parameter.empty
POSITIONAL_OR_KEYWORD = inspect.Parameter.POSITIONAL_OR_KEYWORD
KEYWORD_ONLY = inspect.Parameter.KEYWORD_ONLY
#: Today's parameters (name, kind, default) of the public callables, by their dotted name in the module.
EXPECTED_SIGNATURES: dict[str, tuple[tuple[str, object, object], ...]] = {
    "SuiteSlot.__init__": (
        ("self", POSITIONAL_OR_KEYWORD, EMPTY),
        ("label", KEYWORD_ONLY, EMPTY),
        ("lock_dir", KEYWORD_ONLY, None),
        ("cap", KEYWORD_ONLY, None),
        ("timeout", KEYWORD_ONLY, None),
        ("announce", KEYWORD_ONLY, None),
    ),
    "SuiteSlot.acquire": (("self", POSITIONAL_OR_KEYWORD, EMPTY),),
    "SuiteSlot.try_acquire": (("self", POSITIONAL_OR_KEYWORD, EMPTY),),
    "SuiteSlot.release": (("self", POSITIONAL_OR_KEYWORD, EMPTY),),
    "suite_slot": (
        ("label", POSITIONAL_OR_KEYWORD, EMPTY),
        ("lock_dir", KEYWORD_ONLY, None),
        ("cap", KEYWORD_ONLY, None),
        ("timeout", KEYWORD_ONLY, None),
    ),
    "holders": (
        ("lock_dir", POSITIONAL_OR_KEYWORD, EMPTY),
        ("cap", POSITIONAL_OR_KEYWORD, EMPTY),
    ),
}

#: The fake clock's start, and the kinds of event it records in order.
CLOCK_START = 1000.0
EVENT_WRITE = "write"
EVENT_FLUSH = "flush"
EVENT_SLEEP = "sleep"


# ---------------------------------------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def refuse_the_per_user_lock_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    """No test may reach ~/.claude/suite-semaphore: `default_lock_dir` fails the test that calls it."""

    def refuse() -> Path:
        pytest.fail(reason=PER_USER_LOCK_DIR_REACHED)

    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_DEFAULT_LOCK_DIR, value=refuse)


@pytest.fixture
def lock_dir(tmp_path: Path) -> Path:
    """This test's lock directory, not yet created: `try_acquire` creates it, as it does in use."""
    return tmp_path / LOCK_DIR_NAME


class FakeClock:
    """Stands in for the module's `time`: `monotonic` reads `now`, and `sleep` records itself and advances `now`.

    Every event (a sleep, and an announce write or flush through `RecordingStream`) is kept in order with the
    clock's time at that event.
    """

    def __init__(self, *, start: float) -> None:
        self.now = start
        self.events: list[tuple[str, float, object]] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.events.append((EVENT_SLEEP, self.now, seconds))
        self.now += seconds


class RecordingStream:
    """An announce stream that records each write and flush on the fake clock."""

    def __init__(self, *, clock: FakeClock) -> None:
        self.clock = clock

    def write(self, text: str) -> int:
        self.clock.events.append((EVENT_WRITE, self.clock.now, text))
        return len(text)

    def flush(self) -> None:
        self.clock.events.append((EVENT_FLUSH, self.clock.now, None))


class ScriptedPasses:
    """Stands in for one slot's `try_acquire`: refuses the first `refusals` passes, then defers to the real method.

    Every scripted pass first creates the lock directory, as the real `try_acquire` does.
    """

    def __init__(self, *, slot: Any, refusals: int) -> None:
        self.slot = slot
        self.real = slot.try_acquire
        self.refusals = refusals
        self.calls = 0

    def __call__(self) -> bool:
        self.calls += 1
        if self.calls > self.refusals:
            return bool(self.real())
        self.slot.lock_dir.mkdir(parents=True, exist_ok=True)
        return False


def _script_try_acquire(*, monkeypatch: pytest.MonkeyPatch, slot: Any, refusals: int) -> ScriptedPasses:
    passes = ScriptedPasses(slot=slot, refusals=refusals)
    monkeypatch.setattr(target=slot, name=ATTRIBUTE_TRY_ACQUIRE, value=passes)
    return passes


def _child(*, args: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """`sys.executable` with `args`, bounded by `CHILD_TIMEOUT_SECONDS`; the caller judges the exit code."""
    return subprocess.run(
        args=[sys.executable, *args],
        capture_output=True,
        text=True,
        timeout=CHILD_TIMEOUT_SECONDS,
        check=False,
        cwd=cwd,
    )


def _cli(*, lock_dir: Path, arguments: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """The suite_semaphore CLI in a child, always on this test's lock directory."""
    return _child(args=[str(SCRIPT), OPT_LOCK_DIR, str(lock_dir), *arguments], cwd=cwd)


def _wait_until(*, condition: Callable[[], bool], what: str, timeout_seconds: float = CHILD_TIMEOUT_SECONDS) -> None:
    """Poll `condition` until it holds; fail the test, naming `what`, once `timeout_seconds` pass first."""
    deadline = time.monotonic() + timeout_seconds
    while not condition():
        if time.monotonic() >= deadline:
            pytest.fail(reason=f"{what} did not happen within {timeout_seconds:g}s")
        time.sleep(WAIT_POLL_SECONDS)


@contextlib.contextmanager
def _holding(*, lock_dir: Path, cap: int) -> Iterator[Any]:
    """An in-process holder of the first free slot, released on exit."""
    holder = semaphore.SuiteSlot(label=HOLDER_LABEL, lock_dir=lock_dir, cap=cap)
    holder.acquire()
    try:
        yield holder
    finally:
        holder.release()


def _info(*, lock_dir: Path, index: int) -> dict[str, Any]:
    info = json.loads(s=(lock_dir / INFO_FILE_TEMPLATE.format(index=index)).read_text(encoding="utf-8"))
    assert isinstance(info, dict), f"slot {index}'s info file holds {info!r}, not a JSON object"
    return info


def _parameters(*, function: Callable[..., Any]) -> tuple[tuple[str, object, object], ...]:
    return tuple(
        (parameter.name, parameter.kind, parameter.default)
        for parameter in inspect.signature(obj=function).parameters.values()
    )


def _resolve(*, dotted: str) -> Any:
    target: Any = semaphore
    for part in dotted.split("."):
        target = getattr(target, part)
    return target


# ---------------------------------------------------------------------------------------------------------
# UB-2: the CLI
# ---------------------------------------------------------------------------------------------------------


def test_run_returns_the_command_exit_code(lock_dir: Path) -> None:
    for label_options in ((), (OPT_LABEL, RUN_LABEL)):
        for code in (0, CHOSEN_EXIT_CODE):
            argv = [
                OPT_LOCK_DIR,
                str(lock_dir),
                OPT_CAP,
                str(1),
                SUB_RUN,
                *label_options,
                END_OF_OPTIONS,
                sys.executable,
                PYTHON_PROGRAM_FLAG,
                EXIT_PROGRAM_TEMPLATE.format(code=code),
            ]
            assert semaphore.main(argv=argv) == code, f"run {label_options} did not pass exit code {code} through"


def test_run_without_a_command_exits_2(lock_dir: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for tail in ((), (END_OF_OPTIONS,)):
        argv = [OPT_LOCK_DIR, str(lock_dir), OPT_CAP, str(1), SUB_RUN, *tail]
        assert semaphore.main(argv=argv) == EXPECTED_NO_COMMAND_EXIT, f"run {tail}"
        captured = capsys.readouterr()
        assert NO_COMMAND_MESSAGE in captured.err, f"run {tail} printed {captured.err!r}"


def test_a_busy_slot_exits_75_and_runs_nothing(lock_dir: Path, tmp_path: Path) -> None:
    marker = tmp_path / MARKER_NAME
    arguments = [
        OPT_CAP,
        str(1),
        SUB_RUN,
        OPT_TIMEOUT,
        TIMEOUT_ZERO,
        END_OF_OPTIONS,
        sys.executable,
        PYTHON_PROGRAM_FLAG,
        TOUCH_PROGRAM,
        str(marker),
    ]
    with _holding(lock_dir=lock_dir, cap=1):
        info = _info(lock_dir=lock_dir, index=0)
        busy = _cli(lock_dir=lock_dir, arguments=arguments, cwd=tmp_path)
    holder_part = HELD_PART_TEMPLATE.format(index=0, label=HOLDER_LABEL, pid=os.getpid(), since=info[INFO_STARTED_AT])
    assert semaphore.EXIT_BUSY == EXPECTED_EXIT_BUSY
    assert busy.returncode == EXPECTED_EXIT_BUSY, busy.stderr
    assert busy.stderr.splitlines() == [TIMEOUT_TEMPLATE.format(cap=1, timeout=TIMEOUT_ZERO, holders=holder_part)]
    assert not marker.exists(), "the command ran although the slot was busy"
    admitted = _cli(lock_dir=lock_dir, arguments=arguments, cwd=tmp_path)
    assert admitted.returncode == 0, admitted.stderr
    assert marker.exists(), "positive control: on a free slot the same command creates the marker"


def test_status_names_each_holder_and_each_free_slot(lock_dir: Path, tmp_path: Path) -> None:
    with _holding(lock_dir=lock_dir, cap=2) as holder:
        assert holder.index == 0
        info = _info(lock_dir=lock_dir, index=0)
        status = _cli(lock_dir=lock_dir, arguments=[OPT_CAP, str(2), SUB_STATUS], cwd=tmp_path)
    assert status.returncode == 0, status.stderr
    assert status.stdout.splitlines() == [
        STATUS_HEADER_TEMPLATE.format(cap=2, lock_dir=lock_dir),
        STATUS_HELD_TEMPLATE.format(
            index=0, label=HOLDER_LABEL, pid=os.getpid(), since=info[INFO_STARTED_AT], cwd=os.getcwd()
        ),
        STATUS_FREE_TEMPLATE.format(index=1),
    ]


def test_help_lists_exactly_status_run_and_selftest(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exited:
        semaphore.main(argv=[OPT_HELP])
    assert exited.value.code == 0
    usage = capsys.readouterr().out
    assert HELP_SUBCOMMANDS in usage, usage
    for option in (OPT_LOCK_DIR, OPT_CAP):
        assert option in usage, f"{option} is missing from {usage!r}"
    with pytest.raises(SystemExit) as exited:
        semaphore.main(argv=[SUB_RUN, OPT_HELP])
    assert exited.value.code == 0
    run_usage = capsys.readouterr().out
    for option in (OPT_LABEL, OPT_TIMEOUT):
        assert option in run_usage, f"{option} is missing from {run_usage!r}"


# ---------------------------------------------------------------------------------------------------------
# UB-3: the waiter's rhythm and the cap
# ---------------------------------------------------------------------------------------------------------


def test_the_waiter_announces_then_polls_and_reannounces(monkeypatch: pytest.MonkeyPatch, lock_dir: Path) -> None:
    assert semaphore.POLL_SECONDS == EXPECTED_POLL_SECONDS
    assert semaphore.ANNOUNCE_EVERY_SECONDS == EXPECTED_ANNOUNCE_EVERY_SECONDS
    clock = FakeClock(start=CLOCK_START)
    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_TIME, value=clock)
    slot = semaphore.SuiteSlot(label=WAITER_LABEL, lock_dir=lock_dir, cap=1, announce=RecordingStream(clock=clock))
    reannounce_pass = int(EXPECTED_ANNOUNCE_EVERY_SECONDS // EXPECTED_POLL_SECONDS)
    refusals = reannounce_pass + 2
    passes = _script_try_acquire(monkeypatch=monkeypatch, slot=slot, refusals=refusals)
    try:
        assert slot.acquire() == 0
    finally:
        slot.release()
    announce = ANNOUNCE_TEMPLATE.format(cap=1, holders=FREE_PART_TEMPLATE.format(index=0), label=WAITER_LABEL)
    expected: list[tuple[str, float, object]] = []
    for refused in range(refusals):
        at = CLOCK_START + refused * EXPECTED_POLL_SECONDS
        if refused in (0, reannounce_pass):
            expected += [(EVENT_WRITE, at, announce), (EVENT_FLUSH, at, None)]
        expected.append((EVENT_SLEEP, at, EXPECTED_POLL_SECONDS))
    assert passes.calls == refusals + 1
    assert clock.events == expected


def test_the_cap_file_overrides_the_default_within_bounds(lock_dir: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert semaphore.MAX_CAP == EXPECTED_MAX_CAP
    for cores, cap in DEFAULT_CAP_CASES:
        assert semaphore.default_cap(cpu_count=cores) == cap, f"{cores} cores"
    assert semaphore.default_cap() == max(1, (os.cpu_count() or 1) // 4)
    assert semaphore.configured_cap(lock_dir=lock_dir, cpu_count=CAP_CPU_COUNT) == CAP_DEFAULT, "no lock dir"
    lock_dir.mkdir(parents=True)
    assert semaphore.configured_cap(lock_dir=lock_dir, cpu_count=CAP_CPU_COUNT) == CAP_DEFAULT, "no cap file"
    cap_file = lock_dir / CAP_FILENAME
    for text, cap in CAP_FILE_CASES:
        cap_file.write_text(data=text, encoding="utf-8")
        assert semaphore.configured_cap(lock_dir=lock_dir, cpu_count=CAP_CPU_COUNT) == cap, f"cap file {text!r}"
    cap_file.write_text(data=str(CAP_FROM_FILE), encoding="utf-8")
    assert semaphore.SuiteSlot(label=SLOT_LABEL, lock_dir=lock_dir).cap == CAP_FROM_FILE
    assert semaphore.main(argv=[OPT_LOCK_DIR, str(lock_dir), SUB_STATUS]) == 0
    assert capsys.readouterr().out.splitlines() == [
        STATUS_HEADER_TEMPLATE.format(cap=CAP_FROM_FILE, lock_dir=lock_dir),
        *(STATUS_FREE_TEMPLATE.format(index=index) for index in range(CAP_FROM_FILE)),
    ]


#: Characters `str.isdigit` accepts that `int` rejects: a cap file holding one crashed `configured_cap` with
#: ValueError (observed while pinning the cap, issue #94); it falls back to the default like any other bad cap.
NON_DECIMAL_DIGITS: tuple[str, ...] = ("\u00b2", "\u2460")


def test_a_cap_file_with_a_non_decimal_digit_falls_back_to_the_default(lock_dir: Path) -> None:
    lock_dir.mkdir(parents=True)
    cap_file = lock_dir / CAP_FILENAME
    for text in NON_DECIMAL_DIGITS:
        assert text.isdigit() and not text.isdecimal(), f"{text!r} is no longer a non-decimal digit"
        cap_file.write_text(data=text, encoding="utf-8")
        assert semaphore.configured_cap(lock_dir=lock_dir, cpu_count=CAP_CPU_COUNT) == CAP_DEFAULT, f"{text!r}"


# ---------------------------------------------------------------------------------------------------------
# UB-1, UB-4: the public surface and the slot files
# ---------------------------------------------------------------------------------------------------------


def test_a_slot_writes_its_info_file_and_release_removes_it(lock_dir: Path) -> None:
    info_path = lock_dir / INFO_FILE_TEMPLATE.format(index=0)
    contender = semaphore.SuiteSlot(label=CONTENDER_LABEL, lock_dir=lock_dir, cap=1)
    with semaphore.suite_slot(label=SLOT_LABEL, lock_dir=lock_dir, cap=1) as slot:
        assert isinstance(slot, semaphore.SuiteSlot)
        assert slot.index == 0
        assert (lock_dir / LOCK_FILE_TEMPLATE.format(index=0)).exists()
        info = _info(lock_dir=lock_dir, index=0)
        assert set(info) == INFO_KEYS
        assert info[INFO_PID] == os.getpid()
        assert info[INFO_LABEL] == SLOT_LABEL
        assert info[INFO_CWD] == os.getcwd()
        started_at = datetime.strptime(info[INFO_STARTED_AT], STAMP_FORMAT)
        assert started_at.strftime(STAMP_FORMAT) == info[INFO_STARTED_AT]
        assert semaphore.holders(lock_dir=lock_dir, cap=1) == [(0, info)]
        assert contender.try_acquire() is False, "a held slot's lock admitted a second holder"
        assert contender.index is None
    assert not info_path.exists(), "release left the info file behind"
    assert semaphore.holders(lock_dir=lock_dir, cap=1) == [(0, None)]
    try:
        assert contender.try_acquire() is True, "release did not free the slot"
        assert contender.index == 0
    finally:
        contender.release()


def test_the_public_surface_keeps_its_signatures(lock_dir: Path) -> None:
    for dotted, parameters in EXPECTED_SIGNATURES.items():
        assert _parameters(function=_resolve(dotted=dotted)) == parameters, dotted
    assert issubclass(semaphore.SuiteSlotTimeout, RuntimeError)
    announce = io.StringIO()
    contender = semaphore.SuiteSlot(label=CONTENDER_LABEL, lock_dir=lock_dir, cap=1, timeout=0, announce=announce)
    with _holding(lock_dir=lock_dir, cap=1):
        info = _info(lock_dir=lock_dir, index=0)
        with pytest.raises(semaphore.SuiteSlotTimeout) as raised:
            contender.acquire()
    holder_part = HELD_PART_TEMPLATE.format(index=0, label=HOLDER_LABEL, pid=os.getpid(), since=info[INFO_STARTED_AT])
    assert str(raised.value) == TIMEOUT_TEMPLATE.format(cap=1, timeout=TIMEOUT_ZERO, holders=holder_part)
    assert contender.index is None
    assert announce.getvalue() == "", "a zero timeout announced before it gave up"


# ---------------------------------------------------------------------------------------------------------
# AC-5.2, UB-4, UB-5: selftest and run_tests.py
# ---------------------------------------------------------------------------------------------------------


def test_selftest_passes(lock_dir: Path, tmp_path: Path) -> None:
    result = _cli(lock_dir=lock_dir, arguments=[SUB_SELFTEST], cwd=tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    lines = result.stdout.splitlines()
    assert len(lines) > 1, result.stdout
    checks, summary = lines[:-1], lines[-1]
    for line in checks:
        assert line.startswith(SELFTEST_PASS_PREFIX), f"not a PASS check line: {line!r}"
    assert summary == SELFTEST_SUMMARY_TEMPLATE.format(passed=len(checks))


def test_run_tests_imports_suite_slot(tmp_path: Path) -> None:
    result = _child(args=[PYTHON_PROGRAM_FLAG, IMPORT_PROBE, str(SCRIPTS_DIR)], cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    probe = json.loads(s=result.stdout)
    assert probe[PROBE_ERROR] == "", probe[PROBE_ERROR]
    assert probe[PROBE_SAME] is True, "run_tests.suite_slot is not suite_semaphore.suite_slot"
    assert Path(probe[PROBE_SOURCE]).resolve() == SCRIPT
