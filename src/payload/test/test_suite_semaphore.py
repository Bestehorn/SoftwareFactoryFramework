"""Tests for scripts/suite_semaphore.py, the host-wide cap on concurrent local test suites.

The first rows pin TODAY's behaviour, before issue #94 changes the module (AC-5.1): the CLI's ``run``, ``status``,
``selftest`` and ``--help`` (UB-2, AC-5.2), the public signatures and ``SuiteSlotTimeout`` (UB-1), the cap and the
waiter's poll and announce rhythm (UB-3), the ``.info`` file and its removal at release (UB-4), and the
``suite_slot`` import of ``run_tests.py`` (UB-5).

Isolation: every lock directory lives under ``tmp_path``. An autouse fixture replaces the loaded module's
``default_lock_dir`` with one that fails the test, and every child that runs the CLI gets ``--lock-dir``. A child is
``sys.executable`` run through ``subprocess.run`` within ``CHILD_TIMEOUT_SECONDS``. The waiter's rhythm is asserted
under a fake clock with scripted refusals, so no test sleeps through a poll interval.

The lock-pair rows (AC-3.1 to AC-3.4, AC-4.1, AC-5.4) read ``try_lock`` and ``unlock`` only after asserting that the
module defines them. Both platform branches are asserted on every platform: a fake ``msvcrt`` and a fake ``fcntl``
sit in ``sys.modules`` while ``sys.platform`` is patched, and only for the calls under test. The AC-4.1 child is
started with ``Popen``, gives up by itself at ``CHILD_TIMEOUT_SECONDS``, and is killed and reaped in a ``finally``.

Run: ``python scripts/run_tests.py src/payload/test/test_suite_semaphore.py``.
"""

from __future__ import annotations

import ast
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
from typing import Any, get_type_hints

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

#: AC-3.1: the public lock pair, the private pair it replaces, and the signature both share.
ATTRIBUTE_TRY_LOCK = "try_lock"
ATTRIBUTE_UNLOCK = "unlock"
LOCK_PAIR: tuple[str, ...] = (ATTRIBUTE_TRY_LOCK, ATTRIBUTE_UNLOCK)
PRIVATE_LOCK_PAIR: tuple[str, ...] = ("_try_lock", "_unlock")
PARAMETER_FD = "fd"
RETURN_HINT = "return"
EXPECTED_LOCK_PAIR_PARAMETERS: tuple[tuple[str, object, object], ...] = ((PARAMETER_FD, KEYWORD_ONLY, EMPTY),)
EXPECTED_LOCK_PAIR_HINTS: dict[str, dict[str, object]] = {
    ATTRIBUTE_TRY_LOCK: {PARAMETER_FD: int, RETURN_HINT: bool},
    ATTRIBUTE_UNLOCK: {PARAMETER_FD: int, RETURN_HINT: type(None)},
}

#: AC-3.2, AC-3.3, AC-5.4: the platform seam, `sys.platform` and the lock module the pair imports at each call.
ATTRIBUTE_PLATFORM = "platform"
PLATFORM_WINDOWS = "win32"
#: `sys.platform` values other than Windows; each one takes the `fcntl` branch.
OTHER_PLATFORMS: tuple[str, ...] = ("linux", "darwin", "cygwin")
MSVCRT_MODULE = "msvcrt"
FCNTL_MODULE = "fcntl"
#: The fakes' flag values. None equals the real module's value, so a literal written in place of the constant fails.
FAKE_LK_UNLCK = 100
FAKE_LK_LOCK = 101
FAKE_LK_NBLCK = 102
FAKE_LK_RLCK = 103
FAKE_LK_NBRLCK = 104
FAKE_LOCK_SH = 0x100
FAKE_LOCK_EX = 0x200
FAKE_LOCK_NB = 0x400
FAKE_LOCK_UN = 0x800
FAKE_REFUSAL = "the fake lock module refuses this call"
LOCKED_BYTES = 1
LOCK_START = 0
PAIR_LOCK_FILENAME = "pair.lock"
#: The probe lock file's content, and the offset past its start that its descriptor is moved to before each call.
PAST_START_CONTENT = b"bytes before and after the locked one"
PAST_START_POSITION = 5
#: `try_lock` and then `unlock`, each with the fake accepting and then refusing: taken, refused, and two unlocks
#: that return None whether or not the fake raises.
EXPECTED_PAIR_OUTCOMES: tuple[object, ...] = (True, False, None, None)

#: AC-3.4: the calls only the pair may make, and the owner of a call made outside every function.
LOCK_CALL_NAMES = frozenset({"locking", "flock"})
MODULE_LEVEL_OWNER = "<module>"
EXPECTED_LOCK_CALL_OWNERS = frozenset((owner, callee) for owner in LOCK_PAIR for callee in LOCK_CALL_NAMES)

#: AC-4.1: another process's refusal returns within this bound. It is below the one-second retry period documented
#: for `msvcrt.LK_LOCK`, so a blocking Windows lock fails the row; a blocking `flock` never prints at all.
NON_BLOCKING_BOUND_SECONDS = 0.5
RELEASE_FILENAME = "parent-unlocked.signal"
PROBE_STDOUT_FILENAME = "probe.stdout"
PROBE_STDERR_FILENAME = "probe.stderr"
PROBE_LOCKED = "locked"
PROBE_SECONDS = "seconds"
PROBE_LINES = 2
#: The AC-4.1 child. argv: the scripts directory, the lock file, the release file, its bound in seconds. It times one
#: `try_lock` on the held file and prints the result, waits (bounded) for the release file, then prints one more.
HELD_LOCK_PROBE = "\n".join(
    (
        "import json, os, sys, time",
        "from pathlib import Path",
        "sys.path.insert(0, sys.argv[1])",
        "import suite_semaphore",
        "fd = os.open(sys.argv[2], os.O_RDWR | os.O_CREAT)",
        "started = time.monotonic()",
        "locked = suite_semaphore.try_lock(fd=fd)",
        "seconds = time.monotonic() - started",
        f"print(json.dumps({{{PROBE_LOCKED!r}: locked, {PROBE_SECONDS!r}: seconds}}), flush=True)",
        "deadline = time.monotonic() + float(sys.argv[4])",
        "while not Path(sys.argv[3]).exists() and time.monotonic() < deadline:",
        f"    time.sleep({WAIT_POLL_SECONDS!r})",
        "locked = suite_semaphore.try_lock(fd=fd)",
        f"print(json.dumps({{{PROBE_LOCKED!r}: locked}}), flush=True)",
        "if locked:",
        "    suite_semaphore.unlock(fd=fd)",
        "os.close(fd)",
    )
)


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


class FakeLockModule(ModuleType):
    """A platform lock module for `sys.modules`: it records every lock call, and raises `OSError` while `refusing`."""

    def __init__(self, *, name: str) -> None:
        super().__init__(name=name)
        self.calls: list[tuple[int, ...]] = []
        self.refusing = False

    def _record(self, *, call: tuple[int, ...]) -> None:
        self.calls.append(call)
        if self.refusing:
            raise OSError(FAKE_REFUSAL)


class FakeMsvcrt(FakeLockModule):
    """`msvcrt` for the Windows branch: `locking` records (fd, mode, nbytes, the descriptor's position at the call)."""

    LK_UNLCK = FAKE_LK_UNLCK
    LK_LOCK = FAKE_LK_LOCK
    LK_NBLCK = FAKE_LK_NBLCK
    LK_RLCK = FAKE_LK_RLCK
    LK_NBRLCK = FAKE_LK_NBRLCK

    def __init__(self) -> None:
        super().__init__(name=MSVCRT_MODULE)

    def locking(self, fd: int, mode: int, nbytes: int, /) -> None:
        self._record(call=(fd, mode, nbytes, os.lseek(fd, 0, os.SEEK_CUR)))


class FakeFcntl(FakeLockModule):
    """`fcntl` for every other platform: `flock` records (fd, operation)."""

    LOCK_SH = FAKE_LOCK_SH
    LOCK_EX = FAKE_LOCK_EX
    LOCK_NB = FAKE_LOCK_NB
    LOCK_UN = FAKE_LOCK_UN

    def __init__(self) -> None:
        super().__init__(name=FCNTL_MODULE)

    def flock(self, fd: int, operation: int, /) -> None:
        self._record(call=(fd, operation))


def _inject_lock_modules(*, patch: pytest.MonkeyPatch, platform: str) -> tuple[FakeMsvcrt, FakeFcntl]:
    """Both fakes in `sys.modules`, and `sys.platform` set to `platform`, until `patch` is undone."""
    msvcrt, fcntl = FakeMsvcrt(), FakeFcntl()
    patch.setitem(dic=sys.modules, name=MSVCRT_MODULE, value=msvcrt)
    patch.setitem(dic=sys.modules, name=FCNTL_MODULE, value=fcntl)
    patch.setattr(target=sys, name=ATTRIBUTE_PLATFORM, value=platform)
    return msvcrt, fcntl


def _past_start_descriptor(*, path: Path) -> int:
    """A real read-write descriptor on a new file at `path`, which holds enough bytes to sit past its start."""
    fd = os.open(path=str(path), flags=os.O_RDWR | os.O_CREAT)
    os.write(fd, PAST_START_CONTENT)
    return fd


def _exercise_the_pair(*, fake: FakeLockModule, fd: int) -> tuple[object, ...]:
    """`try_lock`, then `unlock`, on `fd`: each with `fake` accepting and then refusing, and with `fd` moved past its
    start before every call. Returns each call's result, or the `OSError` that escaped it."""
    outcomes: list[object] = []
    for call in (semaphore.try_lock, semaphore.unlock):
        for refusing in (False, True):
            fake.refusing = refusing
            os.lseek(fd, PAST_START_POSITION, os.SEEK_SET)
            try:
                outcomes.append(call(fd=fd))
            except OSError as error:
                outcomes.append(error)
    fake.refusing = False
    return tuple(outcomes)


class LockPairSpy:
    """Stands in for the module's `try_lock` and `unlock`: each call is recorded as (name, fd, result) and delegated
    to the real function. Both take `fd` by keyword only, as the pair does, so a positional call fails."""

    def __init__(self, *, try_lock: Callable[..., Any], unlock: Callable[..., Any]) -> None:
        self.real_try_lock = try_lock
        self.real_unlock = unlock
        self.calls: list[tuple[str, int, object]] = []

    def try_lock(self, *, fd: int) -> bool:
        locked = self.real_try_lock(fd=fd)
        self.calls.append((ATTRIBUTE_TRY_LOCK, fd, locked))
        return locked

    def unlock(self, *, fd: int) -> None:
        self.calls.append((ATTRIBUTE_UNLOCK, fd, self.real_unlock(fd=fd)))

    def take(self) -> list[tuple[str, int, object]]:
        """The calls recorded since the previous `take`."""
        taken, self.calls = self.calls, []
        return taken


def _spy_on_the_lock_pair(*, monkeypatch: pytest.MonkeyPatch) -> LockPairSpy:
    """Replaces the module's `try_lock` and `unlock` with a spy on the real pair until the test ends."""
    spy = LockPairSpy(try_lock=semaphore.try_lock, unlock=semaphore.unlock)
    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_TRY_LOCK, value=spy.try_lock)
    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_UNLOCK, value=spy.unlock)
    return spy


def _callee_name(*, func: ast.expr) -> str | None:
    """The called name: `x` for `x(...)` and for `m.x(...)`; None for any other callee."""
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return None


def _lock_call_owners(*, source: str) -> set[tuple[str, str]]:
    """(the innermost enclosing function, the callee) for every call of a `LOCK_CALL_NAMES` name in `source`."""
    owners: set[tuple[str, str]] = set()
    pending: list[tuple[ast.AST, str]] = [(ast.parse(source=source, filename=str(SCRIPT)), MODULE_LEVEL_OWNER)]
    while pending:
        node, owner = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            owner = node.name
        if isinstance(node, ast.Call):
            callee = _callee_name(func=node.func)
            if callee is not None and callee in LOCK_CALL_NAMES:
                owners.add((owner, callee))
        pending.extend((child, owner) for child in ast.iter_child_nodes(node))
    return owners


@contextlib.contextmanager
def _spawned(
    *, args: Sequence[str], cwd: Path, stdout_path: Path, stderr_path: Path
) -> Iterator[subprocess.Popen[bytes]]:
    """`sys.executable` with `args`, running, its output going to the two files. On exit a child still running is
    killed, and the child is reaped within `CHILD_TIMEOUT_SECONDS`."""
    with stdout_path.open(mode="wb") as stdout, stderr_path.open(mode="wb") as stderr:
        child = subprocess.Popen(args=[sys.executable, *args], stdout=stdout, stderr=stderr, cwd=cwd)
        try:
            yield child
        finally:
            if child.poll() is None:
                child.kill()
            child.wait(timeout=CHILD_TIMEOUT_SECONDS)


def _text(*, path: Path) -> str:
    """A child's output file, read whatever bytes it holds."""
    return path.read_text(encoding="utf-8", errors="replace")


def _complete_lines(*, path: Path) -> list[str]:
    """The lines of `path` that end in a line break; a line still being written is left out."""
    return _text(path=path).split("\n")[:-1]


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


# ---------------------------------------------------------------------------------------------------------
# AC-3.1 to AC-3.4, AC-4.1, AC-5.4: the public lock pair
# ---------------------------------------------------------------------------------------------------------


def test_the_lock_pair_is_public_and_keyword_only() -> None:
    for name in LOCK_PAIR:
        assert hasattr(semaphore, name), f"suite_semaphore does not define {name}"
        function = getattr(semaphore, name)
        assert _parameters(function=function) == EXPECTED_LOCK_PAIR_PARAMETERS, name
        assert get_type_hints(obj=function) == EXPECTED_LOCK_PAIR_HINTS[name], name
    for name in PRIVATE_LOCK_PAIR:
        assert not hasattr(semaphore, name), f"suite_semaphore still defines {name}"


def test_try_lock_on_windows_uses_msvcrt_locking(tmp_path: Path) -> None:
    for name in LOCK_PAIR:
        assert hasattr(semaphore, name), f"suite_semaphore does not define {name}"
    fd = _past_start_descriptor(path=tmp_path / PAIR_LOCK_FILENAME)
    try:
        with pytest.MonkeyPatch.context() as patch:
            msvcrt, fcntl = _inject_lock_modules(patch=patch, platform=PLATFORM_WINDOWS)
            outcomes = _exercise_the_pair(fake=msvcrt, fd=fd)
    finally:
        os.close(fd=fd)
    lock = (fd, FAKE_LK_NBLCK, LOCKED_BYTES, LOCK_START)
    unlock = (fd, FAKE_LK_UNLCK, LOCKED_BYTES, LOCK_START)
    assert outcomes == EXPECTED_PAIR_OUTCOMES
    assert msvcrt.calls == [lock, lock, unlock, unlock]
    assert fcntl.calls == [], "the Windows branch called fcntl"


def test_try_lock_elsewhere_uses_fcntl_flock(tmp_path: Path) -> None:
    for name in LOCK_PAIR:
        assert hasattr(semaphore, name), f"suite_semaphore does not define {name}"
    observed: dict[str, tuple[tuple[object, ...], list[tuple[int, ...]], list[tuple[int, ...]]]] = {}
    fd = _past_start_descriptor(path=tmp_path / PAIR_LOCK_FILENAME)
    try:
        for platform in OTHER_PLATFORMS:
            with pytest.MonkeyPatch.context() as patch:
                msvcrt, fcntl = _inject_lock_modules(patch=patch, platform=platform)
                outcomes = _exercise_the_pair(fake=fcntl, fd=fd)
            observed[platform] = (outcomes, fcntl.calls, msvcrt.calls)
    finally:
        os.close(fd=fd)
    lock = (fd, FAKE_LOCK_EX | FAKE_LOCK_NB)
    unlock = (fd, FAKE_LOCK_UN)
    for platform in OTHER_PLATFORMS:
        assert observed[platform] == (EXPECTED_PAIR_OUTCOMES, [lock, lock, unlock, unlock], []), platform


def test_the_slots_and_holders_lock_through_the_pair(monkeypatch: pytest.MonkeyPatch, lock_dir: Path) -> None:
    for name in LOCK_PAIR:
        assert hasattr(semaphore, name), f"suite_semaphore does not define {name}"
    owners = _lock_call_owners(source=SCRIPT.read_text(encoding="utf-8"))
    assert owners == EXPECTED_LOCK_CALL_OWNERS, "msvcrt.locking or fcntl.flock is called outside try_lock and unlock"
    spy = _spy_on_the_lock_pair(monkeypatch=monkeypatch)
    slot = semaphore.SuiteSlot(label=SLOT_LABEL, lock_dir=lock_dir, cap=1)
    try:
        acquired = slot.try_acquire()
        acquire_calls = spy.take()
        held = semaphore.holders(lock_dir=lock_dir, cap=1)
        held_probe_calls = spy.take()
    finally:
        slot.release()
    release_calls = spy.take()
    free = semaphore.holders(lock_dir=lock_dir, cap=1)
    free_probe_calls = spy.take()
    assert acquired is True
    assert [(call, result) for call, _, result in acquire_calls] == [(ATTRIBUTE_TRY_LOCK, True)], "try_acquire"
    assert held[0][1] is not None, "holders did not see the held slot"
    assert [(call, result) for call, _, result in held_probe_calls] == [(ATTRIBUTE_TRY_LOCK, False)], "holders, held"
    assert release_calls == [(ATTRIBUTE_UNLOCK, acquire_calls[0][1], None)], "release"
    assert free == [(0, None)]
    assert [(call, result) for call, _, result in free_probe_calls] == [
        (ATTRIBUTE_TRY_LOCK, True),
        (ATTRIBUTE_UNLOCK, None),
    ], "holders, free"
    assert len({fd for _, fd, _ in free_probe_calls}) == 1, "holders unlocked a descriptor other than the one it locked"


def test_a_held_lock_refuses_another_process_at_once(tmp_path: Path) -> None:
    for name in LOCK_PAIR:
        assert hasattr(semaphore, name), f"suite_semaphore does not define {name}"
    lock_path, release = tmp_path / PAIR_LOCK_FILENAME, tmp_path / RELEASE_FILENAME
    stdout_path, stderr_path = tmp_path / PROBE_STDOUT_FILENAME, tmp_path / PROBE_STDERR_FILENAME
    args = [
        PYTHON_PROGRAM_FLAG,
        HELD_LOCK_PROBE,
        str(SCRIPTS_DIR),
        str(lock_path),
        str(release),
        str(CHILD_TIMEOUT_SECONDS),
    ]
    fd = os.open(path=str(lock_path), flags=os.O_RDWR | os.O_CREAT)
    try:
        assert semaphore.try_lock(fd=fd) is True, "the parent could not take a free lock"
        with _spawned(args=args, cwd=tmp_path, stdout_path=stdout_path, stderr_path=stderr_path) as child:
            _wait_until(
                condition=lambda: bool(_complete_lines(path=stdout_path)) or child.poll() is not None,
                what="the child's first try_lock",
            )
            first = _complete_lines(path=stdout_path)
            assert first, f"the child exited {child.poll()} before printing: {_text(path=stderr_path)}"
            refused = json.loads(s=first[0])
            assert refused[PROBE_LOCKED] is False, "another process's try_lock took the held lock"
            assert refused[PROBE_SECONDS] < NON_BLOCKING_BOUND_SECONDS, f"the refusal took {refused[PROBE_SECONDS]}s"
            semaphore.unlock(fd=fd)
            release.touch()
            exit_code = child.wait(timeout=CHILD_TIMEOUT_SECONDS)
    finally:
        os.close(fd=fd)
    assert exit_code == 0, _text(path=stderr_path)
    lines = _complete_lines(path=stdout_path)
    assert len(lines) == PROBE_LINES, lines
    assert json.loads(s=lines[1]) == {PROBE_LOCKED: True}, "after the unlock, another process was still refused"
