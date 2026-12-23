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

The wait-log rows (AC-1.1 to AC-1.9, AC-2.1, AC-2.2) read every name the change adds only after asserting that the
module defines it. A wait is scripted: ``try_acquire`` refuses a set number of passes under the fake clock, and then
the real pass takes the slot. An ``os`` proxy installed as the module's ``os`` records each ``open`` and ``write`` and
can refuse ``replace``; a fake ``datetime`` fixes the UTC instant; warnings are read through ``caplog`` from the
logger ``suite_semaphore``. The end-to-end row (AC-5.3) runs two CLI ``run`` processes on one slot. Both are started
with ``Popen``, end by themselves within ``CHILD_TIMEOUT_SECONDS``, and are killed and reaped in a ``finally``.

Run: ``python scripts/run_tests.py src/payload/test/test_suite_semaphore.py``.
"""

from __future__ import annotations

import ast
import contextlib
import importlib.util
import inspect
import io
import json
import logging
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from datetime import datetime, timedelta, timezone, tzinfo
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

#: AC-1.1 to AC-1.9, AC-2.1, AC-2.2, AC-5.3: the wait log's three files, as the requirements' glossary names them.
WAIT_LOG_NAME = "waits.jsonl"
WAIT_LOG_PREVIOUS_NAME = "waits.jsonl.1"
WAIT_LOG_LOCK_NAME = "waits.lock"
WAIT_LOG_FILE_NAMES: tuple[str, ...] = (WAIT_LOG_NAME, WAIT_LOG_PREVIOUS_NAME, WAIT_LOG_LOCK_NAME)
#: AC-1.4: a record's fields and its outcomes.
RECORD_AT = "at"
RECORD_LABEL = "label"
RECORD_WAITED_SECONDS = "waited_seconds"
RECORD_OUTCOME = "outcome"
RECORD_PID = "pid"
RECORD_FIELDS: tuple[str, ...] = (RECORD_AT, RECORD_LABEL, RECORD_WAITED_SECONDS, RECORD_OUTCOME, RECORD_PID)
ACQUIRED = "acquired"
TIMED_OUT = "timeout"
INTERRUPTED = "interrupted"
OUTCOMES: tuple[str, ...] = (ACQUIRED, TIMED_OUT, INTERRUPTED)
#: AC-1.4: the module constants (name, value) that name each field, each outcome and the UTC stamp format.
EXPECTED_RECORD_CONSTANTS: tuple[tuple[str, str], ...] = (
    ("FIELD_AT", RECORD_AT),
    ("FIELD_LABEL", RECORD_LABEL),
    ("FIELD_WAITED_SECONDS", RECORD_WAITED_SECONDS),
    ("FIELD_OUTCOME", RECORD_OUTCOME),
    ("FIELD_PID", RECORD_PID),
    ("OUTCOME_ACQUIRED", ACQUIRED),
    ("OUTCOME_TIMEOUT", TIMED_OUT),
    ("OUTCOME_INTERRUPTED", INTERRUPTED),
    ("UTC_STAMP_FORMAT", STAMP_FORMAT),
)
#: AC-1.6, AC-1.7: the module constants (name, value) that name the three files.
EXPECTED_WAIT_LOG_FILE_CONSTANTS: tuple[tuple[str, str], ...] = (
    ("WAIT_LOG_FILENAME", WAIT_LOG_NAME),
    ("WAIT_LOG_PREVIOUS_FILENAME", WAIT_LOG_PREVIOUS_NAME),
    ("WAIT_LOG_LOCK_FILENAME", WAIT_LOG_LOCK_NAME),
)
ATTRIBUTE_DATETIME = "datetime"
ATTRIBUTE_OS = "os"
ATTRIBUTE_LOGGER = "logger"
ATTRIBUTE_BINARY_FLAG = "BINARY_FLAG"
ATTRIBUTE_WAIT_LOG_MAX_BYTES = "WAIT_LOG_MAX_BYTES"
ATTRIBUTE_WAIT_LOG_LOCK_ATTEMPTS = "WAIT_LOG_LOCK_ATTEMPTS"
ATTRIBUTE_WAIT_LOG_LOCK_POLL_SECONDS = "WAIT_LOG_LOCK_POLL_SECONDS"
ATTRIBUTE_APPEND_WAIT_RECORD = "_append_wait_record"
ATTRIBUTE_ROTATE_WAIT_LOG = "_rotate_wait_log"

#: AC-1.4: the fake `datetime`'s instants. A UTC `now` answers `UTC_INSTANT` at `CLOCK_START` and follows the fake
#: clock from there; a `now` with no zone answers `NO_ZONE_INSTANT`, so a record stamped in local time fails the row.
UTC_INSTANT = datetime(year=2026, month=12, day=23, hour=4, minute=5, second=6, tzinfo=timezone.utc)
NO_ZONE_INSTANT = datetime(year=2001, month=2, day=3, hour=7, minute=8, second=9)
EXPECTED_AT = "2026-12-23T04:05:06Z"
#: AC-1.4: the acquired row's first refused pass takes this long on the fake clock, and its three poll sleeps follow.
#: `waited_seconds` counts the sleeps only, and `at` is the instant the wait ended, so a wait measured from before the
#: first pass, or an `at` stamped when the wait began, fails the row.
FIRST_PASS_SECONDS = 1.0
EXPECTED_END_AT = "2026-12-23T04:05:13Z"

#: A scripted wait's refused passes, and a refusal count that no wait in these tests reaches.
RECORDED_REFUSALS = 3
SCRIPTED_FOREVER = 1_000_000
#: AC-1.2: a timeout in seconds, and how the timeout message shows it: given up at once, and after two polls.
TIMEOUT_CASES: tuple[tuple[float, str], ...] = ((0.0, TIMEOUT_ZERO), (2 * EXPECTED_POLL_SECONDS, "4"))
#: AC-1.3: what ends a wait after one refused pass and one poll sleep, by test id.
INTERRUPTED_IN_SLEEP = "keyboard-interrupt-in-the-poll-sleep"
FAILED_SECOND_PASS = "oserror-from-the-second-pass"
INTERRUPTIONS: tuple[str, ...] = (INTERRUPTED_IN_SLEEP, FAILED_SECOND_PASS)
INTERRUPT_MESSAGE = "the scripted interrupt"
SECOND_PASS_FAILURE = "the scripted second pass fails"
#: AC-2.2: the exception a scripted first pass raises.
FIRST_PASS_FAILURE = "the scripted first pass fails"

LF = b"\n"
CR = b"\r"
#: AC-1.5: labels a raw write would break: a line break, CR LF, a quote, a backslash, non-ASCII, empty, and a lone
#: surrogate, which UTF-8 cannot encode unescaped.
LABEL_CASES: tuple[str, ...] = (
    "a line\nbreak",
    "a CR LF\r\nbreak",
    'a "quoted" label',
    "a back\\slash",
    "non-ASCII: Gr\u00fc\u00dfe \u2713 \u65e5\u672c",
    "",
    "\udcff",
)
#: AC-1.5: the platform's own binary-mode open flag, which the `os` proxy puts in place of the patched spare bit.
PLATFORM_BINARY_FLAG = getattr(os, "O_BINARY", 0)
OPEN_FLAG_PREFIX = "O_"
OPEN_FLAG_BITS = 31
OS_OPEN_DEFAULT_MODE = 0o777
#: Design D4: `waits.lock` and `waits.jsonl` are opened owner-only.
WAIT_LOG_FILE_MODE = 0o600

#: AC-1.6, AC-1.7, AC-1.8: the patched rotation cap, and log contents below, at and over it.
ROTATION_CAP_BYTES = 64
BELOW_CAP_SEED = b"a" * (ROTATION_CAP_BYTES - 2) + LF
AT_CAP_SEED = b"b" * (ROTATION_CAP_BYTES - 1) + LF
AT_CAP_AGAIN_SEED = b"c" * (ROTATION_CAP_BYTES - 1) + LF
OVER_CAP_SEED = b"d" * ROTATION_CAP_BYTES + LF
ROTATION_LABELS: tuple[str, ...] = ("below the cap", "at the cap", "at the cap again")
#: The waited seconds of a record that a row hands to `_append_wait_record` itself.
DIRECT_WAITED_SECONDS = 1.5
REPLACE_REFUSAL = "the os proxy refuses this replace"
WRITE_REFUSAL = "the os proxy refuses this write"
CLOSE_REFUSAL = "the os proxy closes this descriptor, then reports an error"
#: AC-1.8: the lock directories of the failed-append cases.
LOG_DIRECTORY_CASE = "log-is-a-directory"
LOG_DIRECTORY_TIMEOUT_CASE = "log-is-a-directory-on-timeout"
LOG_LOCK_DIRECTORY_CASE = "log-lock-is-a-directory"
LOG_WRITE_CASE = "log-write-fails"

#: AC-1.9: the docstring's WAIT LOG section runs from its heading to the next unindented line.
SECTION_BODY_GROUP = "body"
WAIT_LOG_SECTION_PATTERN = rf"^WAIT LOG[^\n]*\n(?P<{SECTION_BODY_GROUP}>.*?)(?=^\S|\Z)"
#: `waits.jsonl` where `.1` does not follow it, so the previous generation's name does not count for the log's.
CURRENT_LOG_PATTERN = r"waits\.jsonl(?!\.1)"
LOG_LOCK_PATTERN = r"waits\.lock"
#: Design D3: the name the module is loaded under, with no `sys.modules` entry, as a plain `exec_module` loader does.
UNREGISTERED_MODULE_NAME = "suite_semaphore_unregistered"
WORD_PATTERN_TEMPLATE = r"\b{word}\b"
#: A field counts only where it starts an indented line of the field list: prose ("at or over") must not stand in.
FIELD_LINE_PATTERN_TEMPLATE = r"^[ \t]+{word}[ \t]"
SKIP_PATTERN = r"\bskip"
#: The reading order: the previous generation, then the log.
READER_ORDER_PATTERN = r"waits\.jsonl\.1,?\s+then\s+waits\.jsonl(?!\.1)"

#: AC-5.3: the end-to-end row's two `run` processes, the holder's signal files, and each child's output files.
E2E_HOLDER_LABEL = "end-to-end holder"
E2E_WAITER_LABEL = "end-to-end waiter"
HOLDER_STARTED_FILENAME = "holder-started.signal"
HOLDER_RELEASE_FILENAME = "holder-release.signal"
HOLDER_STDOUT_FILENAME = "holder.stdout"
HOLDER_STDERR_FILENAME = "holder.stderr"
WAITER_STDOUT_FILENAME = "waiter.stdout"
WAITER_STDERR_FILENAME = "waiter.stderr"
PASS_PROGRAM = "pass"
#: The holder's command. argv: the started file, the release file, its bound in seconds. It creates the started file,
#: then waits (bounded) for the release file, and exits non-zero if that never appears.
HOLD_UNTIL_RELEASED = "\n".join(
    (
        "import sys, time",
        "from pathlib import Path",
        "Path(sys.argv[1]).touch()",
        "deadline = time.monotonic() + float(sys.argv[3])",
        "while not Path(sys.argv[2]).exists():",
        "    if time.monotonic() >= deadline:",
        "        raise SystemExit('the release file never appeared')",
        f"    time.sleep({WAIT_POLL_SECONDS!r})",
    )
)


# ---------------------------------------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def refuse_the_per_user_lock_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    """No test may reach ~/.claude/suite-semaphore: `default_lock_dir` fails the test that calls it."""

    def refuse() -> Path:
        # A raise, not pytest.fail: the pre-push mypy runs without pytest installed, where fail() is not NoReturn.
        raise AssertionError(PER_USER_LOCK_DIR_REACHED)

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


class SlowFirstPass(ScriptedPasses):
    """A scripted `try_acquire` whose first pass advances `clock` by `seconds` before it refuses."""

    def __init__(self, *, slot: Any, refusals: int, clock: FakeClock, seconds: float) -> None:
        super().__init__(slot=slot, refusals=refusals)
        self.clock = clock
        self.seconds = seconds

    def __call__(self) -> bool:
        if self.calls == 0:
            self.clock.now += self.seconds
        return super().__call__()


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
    for part in dotted.split(sep="."):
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
        pending.extend((child, owner) for child in ast.iter_child_nodes(node=node))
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
    return _text(path=path).split(sep="\n")[:-1]


class ClockedDatetime:
    """Stands in for the module's `datetime` class on a fake clock. A UTC `now` answers `UTC_INSTANT` plus the seconds
    the clock has advanced past `CLOCK_START`, and a `now` with no zone answers `NO_ZONE_INSTANT`. The zone may be
    passed by keyword or positionally (`_write_info` calls `datetime.now(timezone.utc)`)."""

    def __init__(self, *, clock: FakeClock) -> None:
        self.clock = clock

    def now(self, tz: tzinfo | None = None) -> datetime:
        if tz is None:
            return NO_ZONE_INSTANT
        assert tz == timezone.utc, f"datetime.now was asked for the zone {tz!r}"
        return UTC_INSTANT + timedelta(seconds=self.clock.now - CLOCK_START)


class InterruptingClock(FakeClock):
    """A fake clock whose first `sleep` records itself and advances the clock, as every sleep does, then raises
    `error`."""

    def __init__(self, *, start: float, error: BaseException) -> None:
        super().__init__(start=start)
        self.error: BaseException | None = error

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds=seconds)
        error, self.error = self.error, None
        if error is not None:
            raise error


class RaisingPasses(ScriptedPasses):
    """A scripted `try_acquire` that refuses the first `refusals` passes and raises `error` from the next one. That
    pass, too, first creates the lock directory."""

    def __init__(self, *, slot: Any, refusals: int, error: BaseException) -> None:
        super().__init__(slot=slot, refusals=refusals)
        self.error = error

    def __call__(self) -> bool:
        if self.calls == self.refusals:
            self.calls += 1
            self.slot.lock_dir.mkdir(parents=True, exist_ok=True)
            raise self.error
        return super().__call__()


def _script_raising_pass(
    *, monkeypatch: pytest.MonkeyPatch, slot: Any, refusals: int, error: BaseException
) -> RaisingPasses:
    passes = RaisingPasses(slot=slot, refusals=refusals, error=error)
    monkeypatch.setattr(target=slot, name=ATTRIBUTE_TRY_ACQUIRE, value=passes)
    return passes


def _waiting_slot(
    *,
    monkeypatch: pytest.MonkeyPatch,
    lock_dir: Path,
    label: str = WAITER_LABEL,
    timeout: float | None = None,
    clock: FakeClock | None = None,
) -> tuple[Any, FakeClock]:
    """A cap-1 slot on `lock_dir` that announces into a `RecordingStream`, with `clock` (a new fake clock by
    default) installed as the module's `time`."""
    fake = clock if clock is not None else FakeClock(start=CLOCK_START)
    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_TIME, value=fake)
    slot = semaphore.SuiteSlot(
        label=label, lock_dir=lock_dir, cap=1, timeout=timeout, announce=RecordingStream(clock=fake)
    )
    return slot, fake


def _take_slot_after_refusals(
    *, monkeypatch: pytest.MonkeyPatch, lock_dir: Path, label: str, refusals: int
) -> FakeClock:
    """A wait: `refusals` scripted refusals under a new fake clock, then the real pass takes slot 0, which is
    released. Returns the clock."""
    slot, clock = _waiting_slot(monkeypatch=monkeypatch, lock_dir=lock_dir, label=label)
    _script_try_acquire(monkeypatch=monkeypatch, slot=slot, refusals=refusals)
    try:
        assert slot.acquire() == 0, f"the wait of {label!r} did not take slot 0"
    finally:
        slot.release()
    return clock


def _sleeps(*, clock: FakeClock) -> list[float]:
    """The seconds of every sleep the fake clock recorded, in order."""
    sleeps: list[float] = []
    for kind, _, seconds in clock.events:
        if kind == EVENT_SLEEP:
            assert isinstance(seconds, (int, float)), f"slept {seconds!r}"
            sleeps.append(float(seconds))
    return sleeps


def _decode_records(*, data: bytes) -> list[dict[str, Any]]:
    """Each LF-terminated line of `data` as a JSON object; `data` must end in LF."""
    assert data.endswith(LF), f"the wait log does not end in LF: {data!r}"
    records = [json.loads(s=line.decode(encoding="utf-8")) for line in data.split(sep=LF)[:-1]]
    for record in records:
        assert isinstance(record, dict), f"a wait-log line holds {record!r}, not a JSON object"
    return records


def _log_bytes(*, lock_dir: Path) -> bytes:
    log = lock_dir / WAIT_LOG_NAME
    assert log.is_file(), f"no wait log at {log}"
    return log.read_bytes()


def _wait_log_records(*, lock_dir: Path) -> list[dict[str, Any]]:
    """The records of the wait log in `lock_dir`, which must exist."""
    return _decode_records(data=_log_bytes(lock_dir=lock_dir))


def _record(*, label: str) -> dict[str, object]:
    """A record of the shape `_record_wait` builds, for the rows that hand one to `_append_wait_record`."""
    return {
        RECORD_AT: EXPECTED_AT,
        RECORD_LABEL: label,
        RECORD_WAITED_SECONDS: DIRECT_WAITED_SECONDS,
        RECORD_OUTCOME: ACQUIRED,
        RECORD_PID: os.getpid(),
    }


def _assert_no_wait_log_files(*, lock_dir: Path, what: str) -> None:
    present = [name for name in WAIT_LOG_FILE_NAMES if (lock_dir / name).exists()]
    assert present == [], f"{what} wrote {present}"


def _module_warnings(*, caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    """The records at warning level or above that the module's logger, `suite_semaphore`, logged."""
    return [record for record in caplog.records if record.name == MODULE_NAME and record.levelno >= logging.WARNING]


def _assert_one_warning_naming_the_file(
    *,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
    file_pattern: str = CURRENT_LOG_PATTERN,
    file_name: str = WAIT_LOG_NAME,
) -> None:
    """Exactly one warning from `suite_semaphore`, naming the file `file_pattern` matches (`waits.jsonl` by default),
    and nothing on stdout; then both are cleared for the next case."""
    warnings = _module_warnings(caplog=caplog)
    assert [record.levelno for record in warnings] == [logging.WARNING], [record.getMessage() for record in warnings]
    message = warnings[0].getMessage()
    assert re.search(pattern=file_pattern, string=message), f"the warning does not name {file_name}: {message}"
    assert capsys.readouterr().out == "", "the failure was printed to stdout"
    caplog.clear()


def _spare_open_flag() -> int:
    """The lowest bit that no `os.O_*` constant uses. `BINARY_FLAG` patched to it shows the `os` proxy whether the
    flag was passed, on every platform."""
    used = 0
    for name in dir(os):
        value = getattr(os, name)
        if name.startswith(OPEN_FLAG_PREFIX) and isinstance(value, int):
            used |= value
    for bit in range(OPEN_FLAG_BITS):
        if not used & (1 << bit):
            return 1 << bit
    raise AssertionError("every open flag bit is taken by an os.O_* constant")


class OsProxy:
    """Stands in for the module's `os`, and delegates everything to the real module.

    It records each `open` as (path, flags as passed, mode, fd), and each `write` as (the path its descriptor was
    opened on, data). An `open` whose flags hold `spare_flag` gets the platform's own binary flag in its place before
    the real call. While `refuse_replace` is set, `replace` records the call and raises; a `write` to a descriptor
    opened on `refuse_write_to` records the call and raises, writing nothing; a `close` of a descriptor opened on
    `refuse_close_of` closes it, then raises.
    """

    def __init__(self, *, spare_flag: int) -> None:
        self.spare_flag = spare_flag
        self.refuse_replace = False
        self.refuse_write_to: Path | None = None
        self.refuse_close_of: Path | None = None
        self.opens: list[tuple[Path, int, int, int]] = []
        self.writes: list[tuple[Path | None, bytes]] = []
        self.replaces: list[tuple[Path, Path]] = []
        self._paths: dict[int, Path] = {}

    def __getattr__(self, name: str) -> Any:
        return getattr(os, name)

    def open(
        self, path: str | os.PathLike[str], flags: int, mode: int = OS_OPEN_DEFAULT_MODE, *, dir_fd: int | None = None
    ) -> int:
        real_flags = flags
        if flags & self.spare_flag:
            real_flags = (flags & ~self.spare_flag) | PLATFORM_BINARY_FLAG
        fd = os.open(path=path, flags=real_flags, mode=mode, dir_fd=dir_fd)
        self.opens.append((Path(path), flags, mode, fd))
        self._paths[fd] = Path(path)
        return fd

    def write(self, fd: int, data: bytes, /) -> int:
        path = self._paths.get(fd)
        self.writes.append((path, bytes(data)))
        if path is not None and path == self.refuse_write_to:
            raise OSError(WRITE_REFUSAL)
        return os.write(fd, data)

    def close(self, fd: int) -> None:
        path = self._paths.get(fd)
        os.close(fd=fd)
        if path is not None and path == self.refuse_close_of:
            raise OSError(CLOSE_REFUSAL)

    def replace(
        self,
        src: str | os.PathLike[str],
        dst: str | os.PathLike[str],
        *,
        src_dir_fd: int | None = None,
        dst_dir_fd: int | None = None,
    ) -> None:
        self.replaces.append((Path(src), Path(dst)))
        if self.refuse_replace:
            raise PermissionError(REPLACE_REFUSAL)
        os.replace(src=src, dst=dst, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd)

    def path_of(self, *, fd: int) -> Path | None:
        """The path the descriptor `fd` was last opened on through this proxy."""
        return self._paths.get(fd)


def _install_os_proxy(*, monkeypatch: pytest.MonkeyPatch, spare_flag: int = 0) -> OsProxy:
    proxy = OsProxy(spare_flag=spare_flag)
    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_OS, value=proxy)
    return proxy


class LockPairFileSpy(LockPairSpy):
    """A `LockPairSpy` that also records each call as (name, fd, the path the `os` proxy opened `fd` on at the moment
    of the call, result)."""

    def __init__(self, *, try_lock: Callable[..., Any], unlock: Callable[..., Any], proxy: OsProxy) -> None:
        super().__init__(try_lock=try_lock, unlock=unlock)
        self.proxy = proxy
        self.located: list[tuple[str, int, Path | None, object]] = []

    def try_lock(self, *, fd: int) -> bool:
        locked = super().try_lock(fd=fd)
        self.located.append((ATTRIBUTE_TRY_LOCK, fd, self.proxy.path_of(fd=fd), locked))
        return locked

    def unlock(self, *, fd: int) -> None:
        super().unlock(fd=fd)
        self.located.append((ATTRIBUTE_UNLOCK, fd, self.proxy.path_of(fd=fd), None))


def _spy_on_the_lock_pair_by_file(*, monkeypatch: pytest.MonkeyPatch, proxy: OsProxy) -> LockPairFileSpy:
    """Replaces the module's `try_lock` and `unlock` with a file-locating spy on the real pair until the test ends."""
    spy = LockPairFileSpy(try_lock=semaphore.try_lock, unlock=semaphore.unlock, proxy=proxy)
    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_TRY_LOCK, value=spy.try_lock)
    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_UNLOCK, value=spy.unlock)
    return spy


def _arm_interruption(
    *, monkeypatch: pytest.MonkeyPatch, lock_dir: Path, interruption: str
) -> tuple[Any, FakeClock, BaseException]:
    """A slot whose wait `interruption` ends after one refused pass and one poll sleep: a `KeyboardInterrupt` raised
    from that sleep, or an `OSError` raised from the second pass. Returns the slot, its clock and the exception."""
    if interruption == INTERRUPTED_IN_SLEEP:
        interrupt = KeyboardInterrupt(INTERRUPT_MESSAGE)
        clock: FakeClock = InterruptingClock(start=CLOCK_START, error=interrupt)
        slot, _ = _waiting_slot(monkeypatch=monkeypatch, lock_dir=lock_dir, clock=clock)
        _script_try_acquire(monkeypatch=monkeypatch, slot=slot, refusals=SCRIPTED_FOREVER)
        return slot, clock, interrupt
    failure = OSError(SECOND_PASS_FAILURE)
    slot, clock = _waiting_slot(monkeypatch=monkeypatch, lock_dir=lock_dir)
    _script_raising_pass(monkeypatch=monkeypatch, slot=slot, refusals=1, error=failure)
    return slot, clock, failure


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
    with pytest.raises(expected_exception=SystemExit) as exited:
        semaphore.main(argv=[OPT_HELP])
    assert exited.value.code == 0
    usage = capsys.readouterr().out
    assert HELP_SUBCOMMANDS in usage, usage
    for option in (OPT_LOCK_DIR, OPT_CAP):
        assert option in usage, f"{option} is missing from {usage!r}"
    with pytest.raises(expected_exception=SystemExit) as exited:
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
        with pytest.raises(expected_exception=semaphore.SuiteSlotTimeout) as raised:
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


# ---------------------------------------------------------------------------------------------------------
# AC-1.1 to AC-1.9, AC-2.1, AC-2.2, AC-3.4: the wait log
# ---------------------------------------------------------------------------------------------------------


def test_a_wait_that_takes_the_slot_writes_one_acquired_record(monkeypatch: pytest.MonkeyPatch, lock_dir: Path) -> None:
    for name, value in EXPECTED_RECORD_CONSTANTS:
        assert hasattr(semaphore, name), f"suite_semaphore does not define {name}"
        assert getattr(semaphore, name) == value, name
    clock = FakeClock(start=CLOCK_START)
    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_DATETIME, value=ClockedDatetime(clock=clock))
    slot, _ = _waiting_slot(monkeypatch=monkeypatch, lock_dir=lock_dir, clock=clock)
    passes = SlowFirstPass(slot=slot, refusals=RECORDED_REFUSALS, clock=clock, seconds=FIRST_PASS_SECONDS)
    monkeypatch.setattr(target=slot, name=ATTRIBUTE_TRY_ACQUIRE, value=passes)
    try:
        assert slot.acquire() == 0, "the wait did not take slot 0"
    finally:
        slot.release()
    records = _wait_log_records(lock_dir=lock_dir)
    assert len(records) == 1, records
    record = records[0]
    assert sorted(record) == sorted(RECORD_FIELDS)
    assert record[RECORD_OUTCOME] == ACQUIRED
    waited = record[RECORD_WAITED_SECONDS]
    assert isinstance(waited, float), f"waited_seconds is {waited!r}, not a float"
    assert waited == sum(_sleeps(clock=clock)) == RECORDED_REFUSALS * EXPECTED_POLL_SECONDS
    assert clock.now == CLOCK_START + FIRST_PASS_SECONDS + waited, "the scripted wait did not run as scripted"
    assert record[RECORD_LABEL] == WAITER_LABEL
    assert record[RECORD_PID] == os.getpid()
    assert record[RECORD_AT] == EXPECTED_END_AT, "at is not the UTC time the wait ended"


def test_a_timeout_writes_a_timeout_record_and_still_raises(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    holders = FREE_PART_TEMPLATE.format(index=0)
    for timeout, shown in TIMEOUT_CASES:
        lock_dir = tmp_path / f"{LOCK_DIR_NAME}-{shown}"
        slot, clock = _waiting_slot(monkeypatch=monkeypatch, lock_dir=lock_dir, timeout=timeout)
        _script_try_acquire(monkeypatch=monkeypatch, slot=slot, refusals=SCRIPTED_FOREVER)
        with pytest.raises(expected_exception=semaphore.SuiteSlotTimeout) as raised:
            slot.acquire()
        assert str(raised.value) == TIMEOUT_TEMPLATE.format(cap=1, timeout=shown, holders=holders), shown
        assert slot.index is None
        records = _wait_log_records(lock_dir=lock_dir)
        assert [(record[RECORD_OUTCOME], record[RECORD_LABEL], record[RECORD_PID]) for record in records] == [
            (TIMED_OUT, WAITER_LABEL, os.getpid())
        ], shown
        assert records[0][RECORD_WAITED_SECONDS] == sum(_sleeps(clock=clock)) == timeout, shown


def test_a_cli_timeout_leaves_a_timeout_record(lock_dir: Path, tmp_path: Path) -> None:
    arguments = [
        OPT_CAP,
        str(1),
        SUB_RUN,
        OPT_LABEL,
        WAITER_LABEL,
        OPT_TIMEOUT,
        TIMEOUT_ZERO,
        END_OF_OPTIONS,
        sys.executable,
        PYTHON_PROGRAM_FLAG,
        PASS_PROGRAM,
    ]
    with _holding(lock_dir=lock_dir, cap=1):
        busy = _cli(lock_dir=lock_dir, arguments=arguments, cwd=tmp_path)
    assert busy.returncode == EXPECTED_EXIT_BUSY, busy.stderr
    records = _wait_log_records(lock_dir=lock_dir)
    assert [(record[RECORD_LABEL], record[RECORD_OUTCOME]) for record in records] == [(WAITER_LABEL, TIMED_OUT)]
    pid = records[0][RECORD_PID]
    assert isinstance(pid, int) and pid != os.getpid(), f"the record's pid {pid!r} is not the child's"


@pytest.mark.parametrize(argnames="interruption", argvalues=INTERRUPTIONS)
def test_an_escaping_exception_writes_an_interrupted_record(
    monkeypatch: pytest.MonkeyPatch, lock_dir: Path, interruption: str
) -> None:
    slot, clock, error = _arm_interruption(monkeypatch=monkeypatch, lock_dir=lock_dir, interruption=interruption)
    with pytest.raises(expected_exception=type(error)) as raised:
        slot.acquire()
    assert raised.value is error, "acquire did not propagate the same exception object"
    assert slot.index is None
    records = _wait_log_records(lock_dir=lock_dir)
    assert [(record[RECORD_OUTCOME], record[RECORD_LABEL], record[RECORD_PID]) for record in records] == [
        (INTERRUPTED, WAITER_LABEL, os.getpid())
    ]
    assert records[0][RECORD_WAITED_SECONDS] == sum(_sleeps(clock=clock)) == EXPECTED_POLL_SECONDS


def test_a_record_is_one_lf_terminated_json_line(monkeypatch: pytest.MonkeyPatch, lock_dir: Path) -> None:
    assert hasattr(semaphore, ATTRIBUTE_BINARY_FLAG), f"suite_semaphore does not define {ATTRIBUTE_BINARY_FLAG}"
    spare_flag = _spare_open_flag()
    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_BINARY_FLAG, value=spare_flag)
    proxy = _install_os_proxy(monkeypatch=monkeypatch, spare_flag=spare_flag)
    for appended, label in enumerate(iterable=LABEL_CASES, start=1):
        _take_slot_after_refusals(monkeypatch=monkeypatch, lock_dir=lock_dir, label=label, refusals=1)
        data = _log_bytes(lock_dir=lock_dir)
        assert CR not in data, f"label {label!r}: the log holds a CR byte"
        lines = data.split(sep=LF)
        assert lines[-1] == b"", f"label {label!r}: the log does not end in LF"
        assert len(lines) == appended + 1, f"label {label!r}: {appended} appends made {len(lines) - 1} lines"
        assert json.loads(s=lines[-2].decode(encoding="utf-8"))[RECORD_LABEL] == label, f"label {label!r}"
    log = lock_dir / WAIT_LOG_NAME
    log_writes = [data for path, data in proxy.writes if path == log]
    assert len(log_writes) == len(LABEL_CASES), "a record was not written with exactly one os.write"
    assert b"".join(log_writes) == log.read_bytes()
    log_flags = [flags for path, flags, _, _ in proxy.opens if path == log]
    assert len(log_flags) == len(LABEL_CASES), "the log was not opened once per record"
    for flags in log_flags:
        assert flags & os.O_APPEND, "the log was opened without O_APPEND"
        assert flags & spare_flag, "the log was opened without BINARY_FLAG"


def test_appends_lock_waits_lock_and_never_the_log(monkeypatch: pytest.MonkeyPatch, lock_dir: Path) -> None:
    proxy = _install_os_proxy(monkeypatch=monkeypatch)
    spy = _spy_on_the_lock_pair_by_file(monkeypatch=monkeypatch, proxy=proxy)
    _take_slot_after_refusals(monkeypatch=monkeypatch, lock_dir=lock_dir, label=WAITER_LABEL, refusals=1)
    slot_lock = lock_dir / LOCK_FILE_TEMPLATE.format(index=0)
    log_lock, log = lock_dir / WAIT_LOG_LOCK_NAME, lock_dir / WAIT_LOG_NAME
    assert [(name, path, result) for name, _, path, result in spy.located] == [
        (ATTRIBUTE_TRY_LOCK, slot_lock, True),
        (ATTRIBUTE_TRY_LOCK, log_lock, True),
        (ATTRIBUTE_UNLOCK, log_lock, None),
        (ATTRIBUTE_UNLOCK, slot_lock, None),
    ], "between taking and releasing the slot, the append did not lock and unlock waits.lock, and only it"
    log_lock_fds = {fd for _, fd, path, _ in spy.located if path == log_lock}
    assert len(log_lock_fds) == 1, "unlock was called on a descriptor other than the one that took waits.lock"
    modes = {path: mode for path, _, mode, _ in proxy.opens if path in (log_lock, log)}
    assert modes == {log_lock: WAIT_LOG_FILE_MODE, log: WAIT_LOG_FILE_MODE}, "design D4 opens both owner-only"
    assert len(_wait_log_records(lock_dir=lock_dir)) == 1


def test_a_busy_log_lock_is_retried_then_skipped(monkeypatch: pytest.MonkeyPatch, lock_dir: Path) -> None:
    for name in (
        ATTRIBUTE_APPEND_WAIT_RECORD,
        ATTRIBUTE_WAIT_LOG_LOCK_ATTEMPTS,
        ATTRIBUTE_WAIT_LOG_LOCK_POLL_SECONDS,
        ATTRIBUTE_WAIT_LOG_MAX_BYTES,
    ):
        assert hasattr(semaphore, name), f"suite_semaphore does not define {name}"
    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_WAIT_LOG_MAX_BYTES, value=ROTATION_CAP_BYTES)
    clock = FakeClock(start=CLOCK_START)
    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_TIME, value=clock)
    attempts: list[int] = []

    def refuse(*, fd: int) -> bool:
        attempts.append(fd)
        return False

    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_TRY_LOCK, value=refuse)
    lock_dir.mkdir(parents=True)
    log = lock_dir / WAIT_LOG_NAME
    log.write_bytes(data=OVER_CAP_SEED)
    record = _record(label=WAITER_LABEL)
    semaphore._append_wait_record(lock_dir=lock_dir, record=record)
    lock_attempts = semaphore.WAIT_LOG_LOCK_ATTEMPTS
    assert len(attempts) == lock_attempts, f"try_lock was called {len(attempts)} times"
    assert _sleeps(clock=clock) == [semaphore.WAIT_LOG_LOCK_POLL_SECONDS] * (lock_attempts - 1)
    assert not (lock_dir / WAIT_LOG_PREVIOUS_NAME).exists(), "the log was rotated without the log lock"
    data = log.read_bytes()
    assert data.startswith(OVER_CAP_SEED), "the log lost its earlier content"
    assert _decode_records(data=data[len(OVER_CAP_SEED) :]) == [record], "the record was not appended without the lock"


def test_a_log_at_the_cap_is_rotated_before_the_append(
    monkeypatch: pytest.MonkeyPatch, lock_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    for name in (ATTRIBUTE_APPEND_WAIT_RECORD, ATTRIBUTE_ROTATE_WAIT_LOG, ATTRIBUTE_WAIT_LOG_MAX_BYTES):
        assert hasattr(semaphore, name), f"suite_semaphore does not define {name}"
    for name, value in EXPECTED_WAIT_LOG_FILE_CONSTANTS:
        assert hasattr(semaphore, name), f"suite_semaphore does not define {name}"
        assert getattr(semaphore, name) == value, name
    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_WAIT_LOG_MAX_BYTES, value=ROTATION_CAP_BYTES)
    caplog.set_level(level=logging.WARNING, logger=MODULE_NAME)
    log, previous = lock_dir / WAIT_LOG_NAME, lock_dir / WAIT_LOG_PREVIOUS_NAME
    lock_dir.mkdir(parents=True)
    semaphore._rotate_wait_log(lock_dir=lock_dir)
    assert sorted(path.name for path in lock_dir.iterdir()) == [], "rotating a missing log wrote a file"
    first, second, third = (_record(label=label) for label in ROTATION_LABELS)
    log.write_bytes(data=BELOW_CAP_SEED)
    semaphore._append_wait_record(lock_dir=lock_dir, record=first)
    assert not previous.exists(), "a log below the cap was rotated"
    data = log.read_bytes()
    assert data.startswith(BELOW_CAP_SEED), "a log below the cap lost its content"
    assert _decode_records(data=data[len(BELOW_CAP_SEED) :]) == [first]
    for seed, record in ((AT_CAP_SEED, second), (AT_CAP_AGAIN_SEED, third)):
        log.write_bytes(data=seed)
        semaphore._append_wait_record(lock_dir=lock_dir, record=record)
        assert previous.is_file(), f"{record[RECORD_LABEL]}: the log at the cap was not rotated"
        assert previous.read_bytes() == seed, f"{record[RECORD_LABEL]}: the log did not become the previous generation"
        assert _decode_records(data=log.read_bytes()) == [record], f"{record[RECORD_LABEL]}: not only the new line"
    assert sorted(path.name for path in lock_dir.iterdir()) == sorted(WAIT_LOG_FILE_NAMES), "a second generation"
    assert _module_warnings(caplog=caplog) == []


def test_a_failed_append_is_a_warning_and_the_slot_is_still_taken(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert hasattr(semaphore, ATTRIBUTE_LOGGER), f"suite_semaphore does not define {ATTRIBUTE_LOGGER}"
    assert semaphore.logger.name == MODULE_NAME
    caplog.set_level(level=logging.WARNING, logger=MODULE_NAME)
    taken = tmp_path / LOG_DIRECTORY_CASE
    (taken / WAIT_LOG_NAME).mkdir(parents=True)
    _take_slot_after_refusals(monkeypatch=monkeypatch, lock_dir=taken, label=WAITER_LABEL, refusals=1)
    _assert_one_warning_naming_the_file(caplog=caplog, capsys=capsys)
    timed_out = tmp_path / LOG_DIRECTORY_TIMEOUT_CASE
    (timed_out / WAIT_LOG_NAME).mkdir(parents=True)
    slot, _ = _waiting_slot(monkeypatch=monkeypatch, lock_dir=timed_out, timeout=0.0)
    _script_try_acquire(monkeypatch=monkeypatch, slot=slot, refusals=SCRIPTED_FOREVER)
    with pytest.raises(expected_exception=semaphore.SuiteSlotTimeout) as raised:
        slot.acquire()
    holders = FREE_PART_TEMPLATE.format(index=0)
    assert str(raised.value) == TIMEOUT_TEMPLATE.format(cap=1, timeout=TIMEOUT_ZERO, holders=holders)
    _assert_one_warning_naming_the_file(caplog=caplog, capsys=capsys)
    unlockable = tmp_path / LOG_LOCK_DIRECTORY_CASE
    (unlockable / WAIT_LOG_LOCK_NAME).mkdir(parents=True)
    _take_slot_after_refusals(monkeypatch=monkeypatch, lock_dir=unlockable, label=WAITER_LABEL, refusals=1)
    records = _wait_log_records(lock_dir=unlockable)
    assert [(record[RECORD_LABEL], record[RECORD_OUTCOME]) for record in records] == [(WAITER_LABEL, ACQUIRED)]
    assert capsys.readouterr().out == "", "the unobtainable log lock was printed to stdout"
    unwritable = tmp_path / LOG_WRITE_CASE
    unwritable_log = unwritable / WAIT_LOG_NAME
    proxy = _install_os_proxy(monkeypatch=monkeypatch)
    proxy.refuse_write_to = unwritable_log
    _take_slot_after_refusals(monkeypatch=monkeypatch, lock_dir=unwritable, label=WAITER_LABEL, refusals=1)
    _assert_one_warning_naming_the_file(caplog=caplog, capsys=capsys)
    assert len([path for path, _ in proxy.writes if path == unwritable_log]) == 1, "the record was not written once"
    assert unwritable_log.read_bytes() == b"", "the refused write left bytes in the log"


def test_a_failed_rotation_is_a_warning_and_the_record_is_kept(
    monkeypatch: pytest.MonkeyPatch,
    lock_dir: Path,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert hasattr(semaphore, ATTRIBUTE_WAIT_LOG_MAX_BYTES), (
        f"suite_semaphore does not define {ATTRIBUTE_WAIT_LOG_MAX_BYTES}"
    )
    monkeypatch.setattr(target=semaphore, name=ATTRIBUTE_WAIT_LOG_MAX_BYTES, value=ROTATION_CAP_BYTES)
    proxy = _install_os_proxy(monkeypatch=monkeypatch)
    proxy.refuse_replace = True
    caplog.set_level(level=logging.WARNING, logger=MODULE_NAME)
    log, previous = lock_dir / WAIT_LOG_NAME, lock_dir / WAIT_LOG_PREVIOUS_NAME
    lock_dir.mkdir(parents=True)
    log.write_bytes(data=AT_CAP_SEED)
    _take_slot_after_refusals(monkeypatch=monkeypatch, lock_dir=lock_dir, label=WAITER_LABEL, refusals=1)
    assert proxy.replaces == [(log, previous)], "the log at the cap was not rotated"
    _assert_one_warning_naming_the_file(caplog=caplog, capsys=capsys)
    assert not previous.exists()
    data = _log_bytes(lock_dir=lock_dir)
    assert data.startswith(AT_CAP_SEED), "the log lost its earlier content"
    records = _decode_records(data=data[len(AT_CAP_SEED) :])
    assert [(record[RECORD_LABEL], record[RECORD_OUTCOME]) for record in records] == [(WAITER_LABEL, ACQUIRED)]


def test_a_failed_log_lock_close_is_a_warning_and_the_slot_is_still_taken(
    monkeypatch: pytest.MonkeyPatch,
    lock_dir: Path,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    caplog.set_level(level=logging.WARNING, logger=MODULE_NAME)
    proxy = _install_os_proxy(monkeypatch=monkeypatch)
    proxy.refuse_close_of = lock_dir / WAIT_LOG_LOCK_NAME
    _take_slot_after_refusals(monkeypatch=monkeypatch, lock_dir=lock_dir, label=WAITER_LABEL, refusals=1)
    _assert_one_warning_naming_the_file(
        caplog=caplog, capsys=capsys, file_pattern=LOG_LOCK_PATTERN, file_name=WAIT_LOG_LOCK_NAME
    )
    records = _wait_log_records(lock_dir=lock_dir)
    assert [(record[RECORD_LABEL], record[RECORD_OUTCOME]) for record in records] == [(WAITER_LABEL, ACQUIRED)]


def test_the_module_loads_without_a_sys_modules_entry() -> None:
    spec = importlib.util.spec_from_file_location(name=UNREGISTERED_MODULE_NAME, location=SCRIPT)
    assert spec is not None and spec.loader is not None, f"{SCRIPT} is missing"
    module = importlib.util.module_from_spec(spec=spec)
    spec.loader.exec_module(module=module)
    assert UNREGISTERED_MODULE_NAME not in sys.modules
    assert module._Wait().started is None, "a new wait has a start already"


def test_the_docstring_states_the_wait_log_contract() -> None:
    section = re.search(
        pattern=WAIT_LOG_SECTION_PATTERN, string=semaphore.__doc__ or "", flags=re.MULTILINE | re.DOTALL
    )
    assert section is not None, "the module docstring has no WAIT LOG section"
    body = section.group(SECTION_BODY_GROUP)
    assert re.search(pattern=CURRENT_LOG_PATTERN, string=body), f"the WAIT LOG section does not name {WAIT_LOG_NAME}"
    for name in (WAIT_LOG_PREVIOUS_NAME, WAIT_LOG_LOCK_NAME):
        assert name in body, f"the WAIT LOG section does not name {name}"
    for field in RECORD_FIELDS:
        pattern = FIELD_LINE_PATTERN_TEMPLATE.format(word=re.escape(pattern=field))
        assert re.search(pattern=pattern, string=body, flags=re.MULTILINE), f"the field list has no {field} line"
    for word in OUTCOMES:
        pattern = WORD_PATTERN_TEMPLATE.format(word=re.escape(pattern=word))
        assert re.search(pattern=pattern, string=body), f"the WAIT LOG section does not name {word}"
    assert re.search(pattern=SKIP_PATTERN, string=body), "the WAIT LOG section does not tell a reader to skip a line"
    assert re.search(pattern=READER_ORDER_PATTERN, string=body), (
        f"the WAIT LOG section does not tell a reader to read {WAIT_LOG_PREVIOUS_NAME}, then {WAIT_LOG_NAME}"
    )


def test_a_first_pass_slot_writes_nothing(monkeypatch: pytest.MonkeyPatch, lock_dir: Path, tmp_path: Path) -> None:
    with semaphore.SuiteSlot(label=SLOT_LABEL, lock_dir=lock_dir, cap=1) as slot:
        assert slot.index == 0
    _assert_no_wait_log_files(lock_dir=lock_dir, what="a first-pass acquire")
    arguments = [
        OPT_CAP,
        str(1),
        SUB_RUN,
        OPT_LABEL,
        RUN_LABEL,
        END_OF_OPTIONS,
        sys.executable,
        PYTHON_PROGRAM_FLAG,
        PASS_PROGRAM,
    ]
    ran = _cli(lock_dir=lock_dir, arguments=arguments, cwd=tmp_path)
    assert ran.returncode == 0, ran.stderr
    _assert_no_wait_log_files(lock_dir=lock_dir, what="a CLI run on a free slot")
    _take_slot_after_refusals(monkeypatch=monkeypatch, lock_dir=lock_dir, label=WAITER_LABEL, refusals=1)
    records = _wait_log_records(lock_dir=lock_dir)
    assert [record[RECORD_LABEL] for record in records] == [WAITER_LABEL], "positive control: a wait leaves one record"


def test_an_exception_before_any_refusal_writes_nothing(
    monkeypatch: pytest.MonkeyPatch, lock_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(level=logging.WARNING, logger=MODULE_NAME)
    slot, _ = _waiting_slot(monkeypatch=monkeypatch, lock_dir=lock_dir)
    failure = OSError(FIRST_PASS_FAILURE)
    _script_raising_pass(monkeypatch=monkeypatch, slot=slot, refusals=0, error=failure)
    with pytest.raises(expected_exception=OSError) as raised:
        slot.acquire()
    assert raised.value is failure, "acquire did not propagate the same exception object"
    assert slot.index is None
    assert lock_dir.is_dir(), "the scripted first pass did not create the lock directory"
    assert sorted(path.name for path in lock_dir.iterdir()) == [], "an exception before any refusal wrote a file"
    assert _module_warnings(caplog=caplog) == [], "an exception before any refusal logged a warning"
    _take_slot_after_refusals(monkeypatch=monkeypatch, lock_dir=lock_dir, label=WAITER_LABEL, refusals=1)
    records = _wait_log_records(lock_dir=lock_dir)
    assert [record[RECORD_LABEL] for record in records] == [WAITER_LABEL], "positive control: a wait leaves one record"


# ---------------------------------------------------------------------------------------------------------
# AC-5.3: the end-to-end check
# ---------------------------------------------------------------------------------------------------------


def test_two_run_processes_contending_for_one_slot_leave_one_wait_record(lock_dir: Path, tmp_path: Path) -> None:
    started, release = tmp_path / HOLDER_STARTED_FILENAME, tmp_path / HOLDER_RELEASE_FILENAME
    holder_stderr, waiter_stderr = tmp_path / HOLDER_STDERR_FILENAME, tmp_path / WAITER_STDERR_FILENAME
    cli = [str(SCRIPT), OPT_LOCK_DIR, str(lock_dir), OPT_CAP, str(1), SUB_RUN]
    bound = str(CHILD_TIMEOUT_SECONDS)
    holder_args = [
        *cli,
        OPT_LABEL,
        E2E_HOLDER_LABEL,
        OPT_TIMEOUT,
        bound,
        END_OF_OPTIONS,
        sys.executable,
        PYTHON_PROGRAM_FLAG,
        HOLD_UNTIL_RELEASED,
        str(started),
        str(release),
        bound,
    ]
    waiter_args = [
        *cli,
        OPT_LABEL,
        E2E_WAITER_LABEL,
        OPT_TIMEOUT,
        bound,
        END_OF_OPTIONS,
        sys.executable,
        PYTHON_PROGRAM_FLAG,
        PASS_PROGRAM,
    ]
    try:
        with _spawned(
            args=holder_args, cwd=tmp_path, stdout_path=tmp_path / HOLDER_STDOUT_FILENAME, stderr_path=holder_stderr
        ) as holder:
            _wait_until(condition=lambda: started.exists() or holder.poll() is not None, what="the holder's command")
            assert started.exists(), f"the holder exited {holder.poll()}: {_text(path=holder_stderr)}"
            info = _info(lock_dir=lock_dir, index=0)
            held = HELD_PART_TEMPLATE.format(
                index=0, label=E2E_HOLDER_LABEL, pid=info[INFO_PID], since=info[INFO_STARTED_AT]
            )
            announce = ANNOUNCE_TEMPLATE.format(cap=1, holders=held, label=E2E_WAITER_LABEL)
            with _spawned(
                args=waiter_args,
                cwd=tmp_path,
                stdout_path=tmp_path / WAITER_STDOUT_FILENAME,
                stderr_path=waiter_stderr,
            ) as waiter:
                _wait_until(
                    condition=lambda: announce in _text(path=waiter_stderr) or waiter.poll() is not None,
                    what="the waiter's announce line",
                )
                assert announce in _text(path=waiter_stderr), f"the waiter exited {waiter.poll()} without announcing"
                release.touch()
                waiter_exit = waiter.wait(timeout=CHILD_TIMEOUT_SECONDS)
            holder_exit = holder.wait(timeout=CHILD_TIMEOUT_SECONDS)
    finally:
        # Killing `run` does not reach the command it started: release it, so a failed assertion leaves no process.
        release.touch()
    assert holder_exit == 0, _text(path=holder_stderr)
    assert waiter_exit == 0, _text(path=waiter_stderr)
    records = _wait_log_records(lock_dir=lock_dir)
    assert [(record[RECORD_LABEL], record[RECORD_OUTCOME]) for record in records] == [(E2E_WAITER_LABEL, ACQUIRED)]
    waited, pid = records[0][RECORD_WAITED_SECONDS], records[0][RECORD_PID]
    assert isinstance(waited, float) and waited > 0, f"waited_seconds is {waited!r}"
    assert isinstance(pid, int) and not isinstance(pid, bool), f"pid is {pid!r}"
