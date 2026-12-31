"""Shared fixtures of the keeper suite (issue #107, design § Testing Strategy "Unit tests", ``tasks.md`` § Every wave).

Loaded by path (``importlib.util.spec_from_file_location``) and registered in ``sys.modules`` under its own name, as
``test_framework_installer_lock.py`` ``_load_fixtures`` loads ``framework_installer_fixtures.py``; never collected,
since its name matches no ``test_*.py`` pattern. It holds no test and imports only the standard library and pytest at
module level. A module a later issue adds to one of the keeper's discovered packages brings its own test module, which
loads this one the same way (design § Testing Strategy).

Loading the keeper: ``load_package(monkeypatch=...)`` takes the ``pytest.MonkeyPatch`` of the calling row (the
``monkeypatch`` fixture, or for a Hypothesis row the ``pytest.MonkeyPatch.context()`` it opens in its own body). It
asserts that ``fleet_keeper/__init__.py`` under ``src/payload/scripts`` is a file, puts ``src/payload/scripts`` and
``src/hooks`` first on ``sys.path``, sets aside each cached ``fleet_keeper`` (or submodule), ``hooklib`` or
``supervisor`` module imported from another directory, and imports the package. When the monkeypatch is undone, every
``sys.modules`` entry of those names is as it was before the call: an entry set aside is back, and a module first
imported since, absent before, is gone (``watch_modules``). ``Package.module(name=..., names=...)`` imports one keeper
module, and ``Package.hooks_module(name=..., names=...)`` ``hooklib`` or ``supervisor`` from ``src/hooks``, each
asserting the file, the file it was imported from and each name a row reads, as ``framework_installer_fixtures``
``import_checked`` does.

Copies and packages under ``tmp_path``:

* ``hooks_copy(root=..., directories=...)``: a copy root with an empty ``scripts/`` and each hooks directory
  ``directories`` names (``CLAUDE_HOOKS``, ``KIRO_HOOKS``, relative to the root), holding the named files copied from
  ``src/hooks/``, or for ``FOREIGN_HOOKLIB`` a ``hooklib.py`` that is not this checkout's (design D3).
* ``throwaway_package(root=..., name=..., modules=...)``: ``<root>/<name>/``, a package of the given module sources for
  discovery (design D2); ``write_module`` adds one more module to it. ``Package.restore_on_undo(name=...)`` puts the
  package's ``sys.modules`` entries back as they were when the monkeypatch is undone.
* ``set_aside_modules(monkeypatch=..., names=...)``: the named modules and their submodules removed from
  ``sys.modules`` until the monkeypatch is undone, which restores every entry, a name absent before included (P-5.2).

Real processes (wave 2, ``tasks.md`` task 2.1). Each helper is this interpreter, started through the real
``subprocess`` entry points kept at import (``REAL_RUN``, ``REAL_POPEN``, as ``framework_installer_fixtures`` keeps
``REAL_RUN``), so a row that replaces ``subprocess.run`` or ``Popen`` with a double still reaches them; each runs in
the directory of the file it is given, which every row places under ``tmp_path``, and every wait for one is bounded by
``CHILD_TIMEOUT_SECONDS``:

* ``lock_attempt(path=...)``: another process's ``suite_semaphore.try_lock`` answer on `path`, the lock released
  again when it was taken (design P-1.2).
* ``holding_lock(path=...)``: a context in which a helper process holds ``try_lock`` on `path`, released when the
  context exits (design P-1.1, P-3.4).
* ``write_marker(root=..., host=..., tag=...)``: a release marker ``<root>/<host.config_dir>/FRAMEWORK_COMMIT`` whose
  third field is `tag` (no third field for an empty tag), as ``hooklib.local_marker`` reads it (design D6).
* ``stub_copy(root=..., exit_code=...)``: a copy root whose ``scripts/fleet.py`` is a stub that appends one JSON line
  to ``<root>/stub-calls.jsonl`` and exits `exit_code`. The line holds its arguments after the script (``argv``), its
  own path (``script``), the names in its ``sys._xoptions`` (``xoptions``, where an interpreter's ``-X`` options
  land), the ``--host-root`` it was given (``host_root``) and its own ``try_lock`` answer, through this checkout's
  ``suite_semaphore``, on the host lock file ``<host root>/fleet/host/keeper.lock`` (``locked``, None with a
  ``lock_error`` when it could not open one). ``stub_calls(root=...)`` reads those lines (design P-1.4).

Run files, file trees and a copy of the keeper (wave 3, ``tasks.md`` task 3.1):

* ``write_run(base=..., run_id=..., fields=...)``: ``<base>/runs/<run_id>/resume_state.md`` holding one plain
  ``Name: value`` line per field, as a run's state file holds them and ``hooklib.StateCache`` reads them; `base` is an
  orchestrator's state directory, ``hooklib.agent_state_dir(directory=...) / hooklib.ORCHESTRATOR_DIRNAME``, where
  design D10 step 2 reads the runs (``RUNS_DIRNAME`` and ``RESUME_FILENAME`` repeat ``hooklib``'s, which a row pins).
* ``tree_bytes(root=...)``: every file under `root`, by its POSIX path relative to `root`, with its bytes; none when
  `root` is no directory (design P-2.7, P-4.3, P-UB-5).
* ``copy_root(root=...)``: a copy root whose ``scripts`` holds this checkout's ``fleet.py`` (``ENTRY_SCRIPT``) and
  ``fleet_keeper/`` and nothing else, so ``hooks_copy`` can give it the hooks directories a row needs (design P-5.2).

Time, fake stages and forges, projects and the event-log double (wave 4, ``tasks.md`` task 4.1, design § Testing
Strategy, D7 to D12):

* ``FakeClock(start=..., stall_limit=..., limit_seconds=...)``: the keeper's clock in a row. Its time moves only in
  ``wait`` and ``advance(seconds=...)``; ``monotonic()`` answers it and ``utc_stamp()`` the stamp of its whole seconds
  since `start`, counted from ``CLOCK_EPOCH`` in ``STAMP_FORMAT`` (``hooklib.HEARTBEAT_FORMAT``). ``wait(event=...,
  timeout=...)`` first runs every observer (``add_observer(observer=...)``), then answers True at once, the time
  unmoved, when `event` is set; otherwise it moves to the earlier of `timeout` and the next scripted action
  (``at(offset=..., action=...)``, `offset` seconds after `start`), runs every action due by then, and answers whether
  `event` is set. ``stall_limit`` ``monotonic`` reads and ``wait`` calls in a row without the time moving, or a move
  past ``limit_seconds`` after `start`, halt it: that call and every later one raise ``ClockStalledError`` (an
  ``AssertionError``), so a loop that stops waiting, or never stops, fails instead of hanging. ``halted`` names why;
  ``errors`` lists each scripted action that raised. ``now`` and ``offset`` read the time without counting;
  ``stamp_at(offset=...)`` and ``epoch_at(offset=...)`` are the stamp and the epoch seconds at an offset.
* The scripted actions of design § Testing Strategy: ``complete_leg(process=..., exit_code=..., watcher=...)``
  completes a ``NullProcess`` and returns once the leg table's watcher thread of that name has ended, so the exit is
  queued; ``StageGate`` is the test-held ``threading.Event`` a stage blocks on (``block()``), whose
  ``release(keeper=...)`` sets it and joins ``Keeper.abandoned`` and ``open()`` sets it in a row's ``finally``;
  ``keeper.request_stop`` is an action as it is.
* ``fake_stage(name=..., stage_class=..., order=..., run=...)``: a ``FakeStage`` module meeting design D2's stage
  contract (``STAGE`` `name`, ``CLASS``, ``ORDER``, ``run(tick=...)``), recording each ``TickContext`` in ``TICKS`` and
  the thread of each call in ``THREADS`` before it calls `run` (None: nothing).
* ``fake_forge(forge=..., answer=..., failure=..., failing=...)``: a ``FakeForgeModule`` meeting design D2's forges
  contract, ``FORGE`` ``FAKE_FORGE``, ``WRAPPER`` ``github_wrapper.py`` and ``FORGE_CLIENT`` a subclass of the loaded
  ``forge.ForgeClient`` built in the calling row; its ``open_issues`` records each call in ``SCRIPT.calls`` (a
  ``ForgeCall`` of the wrapper, the project and the timeout) and answers ``SCRIPT.answer`` or raises ``SCRIPT.failure``,
  for every project or, with `failing` (project directories), for those alone (design D10's failed project).
* ``project(root=..., checkout=..., wrapper=...)``: the project directory `root`, with ``.git/`` when `checkout` and
  ``scripts/<wrapper>`` when `wrapper` names one, answered resolved as ``registry.register`` records it.
* ``refuse_opening(monkeypatch=..., path=...)``: ``Path.open`` replaced until the monkeypatch is undone (precedent
  ``src/hooks/tests/test_framework_root.py`` ``refuse_reading``); while its ``OpeningRefusal`` is armed (``arm()``,
  ``disarm()``, from scripted actions around one tick) every opening of `path`, for reading or for writing, raises
  ``PermissionError`` as a mode-0 file does on POSIX, each refused mode listed in ``refused`` (design P-4.1).
  ``Path.read_bytes`` and ``Path.read_text`` open through ``Path.open``, so they are refused too.
* ``RecordingSignal(sigbreak=...)``: a ``signal`` module double with ``SIGINT``, ``SIGTERM`` and, with `sigbreak`,
  ``SIGBREAK``; ``signal(signalnum, handler)`` records each registration in ``registered`` (design D14 step 7), and
  ``default_int_handler`` is the module's (it raises ``KeyboardInterrupt``), so a row hands it to ``release`` too
  (design D6).
* ``HostWatch(clock=..., status=..., heartbeat=...)``: an observer of `clock` recording, at each ``wait``, the offset
  and the bytes of the status snapshot and of the heartbeat (``observations``); ``snapshots()`` answers each distinct
  snapshot, parsed, in the order first seen.
* ``bounded_call(call=..., seconds=..., on_overrun=...)``: `call` run on a daemon thread joined for at most `seconds`;
  its answer, its exception re-raised, or an ``AssertionError`` once `on_overrun` (``FakeClock.halt``) has run.

The directories a start-up runs in (wave 5, ``tasks.md`` task 5.1, design D4, P-1.3, P-2.9, P-UB-5). Each git command
is ``git -C <repository>``, run in that repository through the real ``subprocess.run`` without any ``GIT_`` variable
of this process's environment (precedent ``framework_installer_fixtures``), bounded by ``CHILD_TIMEOUT_SECONDS``; a
failure fails the row on an assertion:

* ``main_checkout(root=...)``: ``git init`` in `root`, then ``git config`` of an identity, ``commit.gpgSign false``,
  ``core.autocrlf false``, no automatic maintenance, gc or file-system monitor (so nothing writes into ``.git`` once the
  fixture returned) and ``core.hooksPath`` an empty directory inside its ``.git`` (so no hook runs), then one empty
  commit; its ``.git`` is a directory. Answered resolved, as ``registry.register`` records it.
* ``linked_worktree(main=..., root=...)``: `root` added to the main checkout `main` with ``git worktree add --detach``;
  its ``.git`` is a file. Answered resolved.
* ``plain_directory(root=...)``: `root` created, asserted to hold no ``.git``. Answered resolved.
"""

from __future__ import annotations

import contextlib
import errno
import importlib
import itertools
import json
import math
import os
import shutil
import subprocess
import sys
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType
from typing import IO, Any, Callable, Collection, Dict, Iterator, List, Mapping, Optional, Protocol, Sequence, Tuple

import pytest

# --- Where the keeper and the hooks live ----------------------------------------------------------------------------
PAYLOAD_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PAYLOAD_ROOT / "scripts"
HOOKS_DIR = PAYLOAD_ROOT.parent / "hooks"
PACKAGE = "fleet_keeper"
PACKAGE_DIR = SCRIPTS_DIR / PACKAGE
INIT_MODULE = "__init__"
SCRIPT_SUFFIX = ".py"
INIT_FILENAME = f"{INIT_MODULE}{SCRIPT_SUFFIX}"
PACKAGE_INIT = PACKAGE_DIR / INIT_FILENAME
MODULE_SEPARATOR = "."
ATTRIBUTE_FILE = "__file__"
#: The two hooks modules the keeper imports by name once ``installed_hooks.load`` placed them (design D3).
HOOKLIB = "hooklib"
SUPERVISOR = "supervisor"
HOOKS_MODULES: Tuple[str, ...] = (HOOKLIB, SUPERVISOR)
#: The module names ``load_package`` watches: the package, its submodules, and the hooks modules.
KEEPER_MODULE_ROOTS: Tuple[str, ...] = (PACKAGE, *HOOKS_MODULES)
#: The key of the one entry a ``watch_modules`` hook holds.
UNDO_KEY = "restore"

MISSING_PACKAGE = f"{PACKAGE_INIT} is not a file: the keeper package is not written yet (issue #107, design D1)"
MISSING_MODULE = "{path} is not a file: {module} is not written yet (issue #107, design § Components)"
FOREIGN_MODULE = "{module} was imported from {loaded}, not from {path}"
UNDEFINED_NAME = "{module} defines no {name} (issue #107, design § Components)"
NOT_A_HOOKS_MODULE = "{name} is not one of the hooks modules the keeper imports, {modules} (design D3)"
MISSING_HOOKS_FILE = "{path} is not a file of the hooks to copy"

# --- A copy root (design D3) ----------------------------------------------------------------------------------------
#: The copy-relative hooks directories of the two hosts, `hooklib.CLAUDE` and `hooklib.KIRO` `hooks_dir`.
CLAUDE_HOOKS = ".claude/hooks"
KIRO_HOOKS = ".kiro/hooks-bin"
COPY_SCRIPTS_DIRNAME = "scripts"
HOOKLIB_FILE = f"{HOOKLIB}{SCRIPT_SUFFIX}"
SUPERVISOR_FILE = f"{SUPERVISOR}{SCRIPT_SUFFIX}"
#: Both files a complete hooks directory holds.
COMPLETE_HOOKS: Tuple[str, ...] = (HOOKLIB_FILE, SUPERVISOR_FILE)
#: The name ``hooks_copy`` reads as "a ``hooklib.py`` that is not this checkout's": no file of ``src/hooks`` has it.
FOREIGN_HOOKLIB = "foreign hooklib"
FOREIGN_HOOKLIB_SOURCE = (
    '"""A hooklib of another framework: it defines none of the names the keeper reads."""\n\nFOREIGN = True\n'
)
TEXT_ENCODING = "utf-8"
THROWAWAY_INIT_SOURCE = '"""A throwaway package of the keeper suite."""\n'

# --- Real processes (design § Testing Strategy, tasks.md § Every wave) ----------------------------------------------
#: The real entry points, kept before any row replaces one with a double.
REAL_RUN = subprocess.run
REAL_POPEN = subprocess.Popen
#: The bound on every helper process and on every wait for one.
CHILD_TIMEOUT_SECONDS = 60
PYTHON_PROGRAM_FLAG = "-c"
DECODE_ERRORS = "replace"
#: What a lock helper prints for a lock it took: ``json.dumps(True)``.
LOCK_TAKEN = "true"
#: The host lock file under a host root (design D4: ``fleet/host/keeper.lock``), which a stub copy probes.
HOST_LOCK_PARTS: Tuple[str, ...] = ("fleet", "host", "keeper.lock")
#: `lock_attempt`'s helper. argv: the scripts directory, the lock file. It opens the file (creating it), tries the lock
#: once, releases what it took and prints the answer as JSON.
LOCK_ATTEMPT_PROGRAM = "\n".join(
    (
        "import json, os, sys",
        "sys.path.insert(0, sys.argv[1])",
        "import suite_semaphore",
        "fd = os.open(sys.argv[2], os.O_RDWR | os.O_CREAT, 0o600)",
        "try:",
        "    locked = suite_semaphore.try_lock(fd=fd)",
        "    if locked:",
        "        suite_semaphore.unlock(fd=fd)",
        "finally:",
        "    os.close(fd)",
        "print(json.dumps(locked), flush=True)",
    )
)
#: `holding_lock`'s helper. argv: the scripts directory, the lock file. It takes the lock, prints the answer as JSON and
#: holds the lock until its standard input closes.
HOLDER_PROGRAM = "\n".join(
    (
        "import json, os, sys",
        "sys.path.insert(0, sys.argv[1])",
        "import suite_semaphore",
        "fd = os.open(sys.argv[2], os.O_RDWR | os.O_CREAT, 0o600)",
        "locked = suite_semaphore.try_lock(fd=fd)",
        "print(json.dumps(locked), flush=True)",
        "sys.stdin.read()",
        "if locked:",
        "    suite_semaphore.unlock(fd=fd)",
        "os.close(fd)",
    )
)
HELPER_OVERRAN = "{argv} in {cwd} did not end within {seconds} s"
LOCK_HELPER_FAILED = "the lock helper on {path} exited {code}: {stderr}"
LOCK_HELPER_ANSWER = "the lock helper on {path} printed {answer!r}, not a JSON boolean"
HOLDER_REFUSED = "the holder process did not take the lock on {path} (it printed {line!r}): {stderr}"

# --- Release markers and stub copies (design D6) --------------------------------------------------------------------
#: hooklib.MARKER_FILENAME, in a host's config directory; a marker line is `<sha> <date> <release tag>`.
MARKER_FILENAME = "FRAMEWORK_COMMIT"
MARKER_COMMIT = "0123456789abcdef0123456789abcdef01234567"  # pragma: allowlist secret
MARKER_DATE = "2026-12-31"
MARKER_SEPARATOR = " "
LINE_FEED = "\n"
FLEET_SCRIPT = "fleet.py"
#: The stub's record, beside the copy's ``scripts`` directory, and the fields of each of its lines.
STUB_RECORD_FILENAME = "stub-calls.jsonl"
STUB_FIELD_ARGV = "argv"
STUB_FIELD_SCRIPT = "script"
STUB_FIELD_XOPTIONS = "xoptions"
STUB_FIELD_HOST_ROOT = "host_root"
STUB_FIELD_LOCKED = "locked"
STUB_FIELD_LOCK_ERROR = "lock_error"
#: The stub ``fleet.py``. Format fields: the scripts directory, the record's name, the host lock's parts, the record's
#: field names, the exit code.
STUB_SOURCE = '''"""A stub copy's fleet.py, written by the keeper suite's stub_copy: it records its run, then exits."""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, {scripts_dir!r})

import suite_semaphore

HOST_ROOT_OPTION = "--host-root"
RECORD = Path(__file__).resolve().parent.parent / {record!r}


def host_root(arguments):
    """The value of the --host-root option among the arguments, else None."""
    for index, argument in enumerate(arguments):
        if argument == HOST_ROOT_OPTION and index + 1 < len(arguments):
            return arguments[index + 1]
        if argument.startswith(HOST_ROOT_OPTION + "="):
            return argument[len(HOST_ROOT_OPTION) + 1 :]
    return None


def lock_answer(root):
    """This process's try_lock answer on the host lock file of the host root, and why there is none."""
    if root is None:
        return None, "no --host-root was given"
    try:
        fd = os.open(str(Path(root).joinpath(*{lock_parts!r})), os.O_RDWR | os.O_CREAT, 0o600)
    except OSError as error:
        return None, type(error).__name__ + ": " + str(error)
    try:
        locked = suite_semaphore.try_lock(fd=fd)
        if locked:
            suite_semaphore.unlock(fd=fd)
    finally:
        os.close(fd)
    return locked, None


arguments = sys.argv[1:]
root = host_root(arguments)
locked, lock_error = lock_answer(root)
record = dict(
    [
        ({argv!r}, arguments),
        ({script!r}, str(Path(__file__).resolve())),
        ({xoptions!r}, sorted(getattr(sys, "_xoptions", dict()))),
        ({host_root!r}, root),
        ({locked!r}, locked),
        ({lock_error!r}, lock_error),
    ]
)
with RECORD.open(mode="a", encoding="utf-8") as stream:
    stream.write(json.dumps(record) + "\\n")
sys.exit({exit_code!r})
'''

# --- Run files, file trees and a copy of the keeper (wave 3, design D10, P-2.7, P-5.2) -----------------------------
#: ``hooklib.RUNS_DIRNAME`` and ``hooklib.RESUME_FILENAME``: the runs directory under an orchestrator's state directory
#: and a run's state file in its own directory there.
RUNS_DIRNAME = "runs"
RESUME_FILENAME = "resume_state.md"
#: What separates a field's name from its value on a plain ``Name: value`` line of a run file.
FIELD_SEPARATOR = ": "
#: The keeper's entry script beside its package, which ``copy_root`` copies.
ENTRY_SCRIPT = SCRIPTS_DIR / FLEET_SCRIPT
MISSING_ENTRY = f"{ENTRY_SCRIPT} is not a file: the keeper's entry script is not written yet (issue #107, design D1)"
#: What ``copy_root`` leaves out of the copied package: the interpreter's byte-code caches.
BYTECODE_CACHE_DIRNAME = "__pycache__"
#: Every entry under a directory, for ``Path.rglob``.
EVERY_ENTRY = "*"

# --- Time, fake stages and forges, projects, the event-log double (wave 4, design § Testing Strategy, D7 to D12) ---
#: Where ``FakeClock``'s time starts, in seconds; every scripted offset counts from it.
CLOCK_START = 1000.0
#: The stamp ``FakeClock.utc_stamp`` answers at its start; each whole second of its time adds one.
CLOCK_EPOCH = datetime(year=2026, month=12, day=31, hour=12, tzinfo=timezone.utc)
#: ``hooklib.HEARTBEAT_FORMAT``, repeated because the fixtures import no keeper or hooks module; a row pins them equal.
STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
#: The decimals ``FakeClock`` rounds its time to, so wait slices that sum to an interval land on it exactly.
TIME_DECIMALS = 6
#: The ``monotonic`` reads and ``wait`` calls in a row, the time unmoved, after which ``FakeClock`` halts.
STALL_LIMIT = 1000
#: The seconds after its start past which ``FakeClock`` halts rather than move: no row's timeline is that long.
CLOCK_LIMIT_SECONDS = 3600.0
NO_SECONDS = 0.0
CLOCK_STALLED = (
    "FakeClock: {count} monotonic reads and wait calls passed without its time moving, at +{offset} s: the loop under "
    "test stopped waiting (design § Testing Strategy)"
)
CLOCK_PAST_LIMIT = "FakeClock: the run went past +{limit} s, the end of every row's timeline: nothing stopped the loop"
CLOCK_HALTED = "FakeClock is halted: {reason}"
HALTED_BY_ROW = "the row's bound on the call ran out"
ACTION_FAILED = "the scripted action at +{offset} s raised {kind}: {error}"
WATCHER_OVERRAN = "the leg watcher {name} did not end within {seconds} s of its leg's exit"
CALL_OVERRAN = "{name} did not return within {seconds} s; the clock was halted, so a loop spinning on it ends"
#: The name of the thread ``bounded_call`` runs its call on.
RUNNER_THREAD_NAME = "keeper-row-call"
#: ``Keeper``'s member holding the tick thread kept at the deadline (design D8).
ATTRIBUTE_ABANDONED = "abandoned"
#: The modules ``fake_stage`` and ``fake_forge`` build, and the forge the fake one names (no shipped forge's name).
FAKE_STAGE_PREFIX = "fake_stage_"
FAKE_FORGE_MODULE = "fake_forge"
FAKE_FORGE = "fake-forge"
FAKE_FORGE_WRAPPER = "github_wrapper.py"
FAKE_FORGE_CLIENT = "FakeForgeClient"
FAKE_FORGE_CLIENT_DOC = "A ForgeClient that answers from the row's ForgeScript and runs nothing."
MEMBER_FORGE = "FORGE"
METHOD_OPEN_ISSUES = "open_issues"
ATTRIBUTE_DOC = "__doc__"
ATTRIBUTE_QUALNAME = "__qualname__"
#: What makes a project directory a main checkout (design D4).
GIT_DIRNAME = ".git"
#: The wrapper ``project`` writes: ``hooklib.project_wrapper`` finds it, and no row runs it (a FakeForge answers).
STUB_WRAPPER_SOURCE = '"""A wrapper stub of the keeper suite: a FakeForge answers for it, and nothing runs it."""\n'
#: What ``OpeningRefusal`` raises: the strerror of a refused opening, ``Path.open``'s default mode and its keyword.
REFUSED_OPENING = "Permission denied (a double of the keeper suite, as a mode-0 file refuses it, design P-4.1)"
DEFAULT_OPEN_MODE = "r"
KEYWORD_MODE = "mode"
ATTRIBUTE_OPEN = "open"
#: The ``signal`` double's name and numbers (POSIX's SIGINT and SIGTERM, Windows' SIGBREAK) and dispositions.
SIGNAL_MODULE = "signal"
SIGINT_NUMBER = 2
SIGTERM_NUMBER = 15
SIGBREAK_NUMBER = 21
SIG_DFL_VALUE = 0
SIG_IGN_VALUE = 1

# --- The directories a start-up runs in (wave 5, design D4, P-1.3, P-2.9, P-UB-5) ---------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: main_checkout and linked_worktree need it"
#: What a git process of the fixtures is started without: a ``GIT_DIR`` set by a hook that runs the suite would point
#: it at that hook's repository (precedent ``framework_installer_fixtures`` ``environment_without_git_variables``).
GIT_VARIABLE_PREFIX = "GIT_"
GIT_DIRECTORY_FLAG = "-C"
GIT_SUCCESS = 0
GIT_INIT: Tuple[str, ...] = ("init", "--quiet")
GIT_CONFIG = "config"
#: ``core.hooksPath`` of every fixture repository: an empty directory inside its ``.git``, so no hook runs.
GIT_HOOKS_PATH = "core.hooksPath"
NO_HOOKS_DIRNAME = "no-hooks"
#: What ``git config`` sets in every fixture repository besides the hooks path: an identity, no signing, no line-ending
#: conversion, and no automatic maintenance, gc or file-system monitor, which could write into ``.git`` later.
GIT_SETTINGS: Tuple[Tuple[str, str], ...] = (
    ("user.name", "keeper suite"),
    ("user.email", "keeper-suite@example.invalid"),
    ("commit.gpgSign", "false"),
    ("core.autocrlf", "false"),
    ("core.fsmonitor", "false"),
    ("maintenance.auto", "false"),
    ("gc.auto", "0"),
)
GIT_FIRST_COMMIT: Tuple[str, ...] = (
    "commit",
    "--quiet",
    "--allow-empty",
    "--message",
    "The main checkout of the keeper suite",
)
GIT_WORKTREE_ADD: Tuple[str, ...] = ("worktree", "add", "--quiet", "--detach")
GIT_ARGUMENT_SEPARATOR = " "
GIT_FAILED = "git {arguments} in {directory} exited {code}: {stderr}"
GIT_OVERRAN = "git {arguments} in {directory} did not end within {seconds} s"
NOT_A_WORKTREE = "{root}/.git is not a file: git worktree add made no linked worktree"
NOT_PLAIN = "{root} holds a .git: a plain directory has none"


# --- Restoring sys.modules ------------------------------------------------------------------------------------------


def is_under(*, name: str, roots: Collection[str]) -> bool:
    """`name` is one of `roots` or a submodule of one."""
    return any(name == root or name.startswith(f"{root}{MODULE_SEPARATOR}") for root in roots)


class UndoHook(Dict[str, bool]):
    """A one-entry mapping that ``monkeypatch.setitem`` fills: undoing that setitem deletes the entry, which runs
    `action`. It is how a restore joins the undo of a monkeypatch the caller owns."""

    def __init__(self, *, action: Callable[[], None]) -> None:
        super().__init__()
        self.action = action

    def __delitem__(self, key: str) -> None:
        super().__delitem__(key)
        self.action()


class ModuleSnapshot:
    """The ``sys.modules`` entries of `roots` and their submodules as they are when it is taken."""

    def __init__(self, *, roots: Tuple[str, ...]) -> None:
        self.roots = roots
        self.entries: Dict[str, ModuleType] = {
            name: module for name, module in list(sys.modules.items()) if is_under(name=name, roots=roots)
        }

    def restore(self) -> None:
        """Every entry of `roots` back as it was: each one taken put back, each one absent then removed."""
        for name in [name for name in list(sys.modules) if is_under(name=name, roots=self.roots)]:
            if name not in self.entries:
                del sys.modules[name]
        sys.modules.update(self.entries)


def watch_modules(*, monkeypatch: pytest.MonkeyPatch, roots: Sequence[str]) -> ModuleSnapshot:
    """A snapshot of the entries of `roots`, restored when `monkeypatch` is undone. Undo runs the setitems of a
    monkeypatch in reverse, so a hook registered before the caller's own changes to ``sys.modules`` runs after their
    undo and leaves the snapshot's state."""
    snapshot = ModuleSnapshot(roots=tuple(roots))
    monkeypatch.setitem(dic=UndoHook(action=snapshot.restore), name=UNDO_KEY, value=True)
    return snapshot


def set_aside_modules(*, monkeypatch: pytest.MonkeyPatch, names: Sequence[str]) -> None:
    """Each of `names` and its submodules out of ``sys.modules`` until `monkeypatch` is undone, which puts every entry
    of them back as it was, a name absent before included (design P-5.2)."""
    watch_modules(monkeypatch=monkeypatch, roots=names)
    for name in [name for name in list(sys.modules) if is_under(name=name, roots=names)]:
        monkeypatch.delitem(dic=sys.modules, name=name)


# --- Loading the keeper ---------------------------------------------------------------------------------------------


def home_of(*, name: str) -> Path:
    """The directory the module `name` must come from: the package's for the keeper, ``src/hooks`` for the hooks."""
    return PACKAGE_DIR if is_under(name=name, roots=(PACKAGE,)) else HOOKS_DIR


def loaded_from(*, module: ModuleType, directory: Path) -> bool:
    """`module` was imported from a file under `directory`."""
    location = getattr(module, ATTRIBUTE_FILE, None)
    if not isinstance(location, str):
        return False
    return directory.resolve() in Path(location).resolve().parents


def import_checked(*, module_name: str, path: Path, names: Sequence[str]) -> ModuleType:
    """`module_name`, asserted to be imported from `path`, with each of `names` asserted defined."""
    assert path.is_file(), MISSING_MODULE.format(path=path, module=module_name)
    module = importlib.import_module(name=module_name)
    loaded = Path(str(getattr(module, ATTRIBUTE_FILE, ""))).resolve()
    assert loaded == path.resolve(), FOREIGN_MODULE.format(module=module_name, loaded=loaded, path=path)
    for name in names:
        assert hasattr(module, name), UNDEFINED_NAME.format(module=module_name, name=name)
    return module


def module_path(*, directory: Path, name: str) -> Path:
    """The file of the module `name`, dotted relative to the package in `directory`: ``<a>/<b>.py``, or for a
    subpackage ``<a>/<b>/__init__.py``."""
    base = directory.joinpath(*name.split(sep=MODULE_SEPARATOR))
    package_init = base / INIT_FILENAME
    if package_init.is_file():
        return package_init
    return base.parent / f"{base.name}{SCRIPT_SUFFIX}"


class Package:
    """The keeper package imported from ``src/payload/scripts``, its modules and the hooks modules on demand."""

    def __init__(self, *, package: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
        self.package = package
        self.monkeypatch = monkeypatch

    def module(self, *, name: str, names: Sequence[str] = ()) -> ModuleType:
        """``fleet_keeper.<name>``, from this checkout's package directory, with each of `names` defined."""
        return import_checked(
            module_name=f"{PACKAGE}{MODULE_SEPARATOR}{name}",
            path=module_path(directory=PACKAGE_DIR, name=name),
            names=names,
        )

    def hooks_module(self, *, name: str, names: Sequence[str] = ()) -> ModuleType:
        """``hooklib`` or ``supervisor`` from this checkout's ``src/hooks``, with each of `names` defined."""
        assert name in HOOKS_MODULES, NOT_A_HOOKS_MODULE.format(name=name, modules=HOOKS_MODULES)
        return import_checked(module_name=name, path=HOOKS_DIR / f"{name}{SCRIPT_SUFFIX}", names=names)

    def restore_on_undo(self, *, name: str) -> None:
        """The module `name` and its submodules back in ``sys.modules`` as they are now, once the monkeypatch is
        undone (a throwaway package's)."""
        watch_modules(monkeypatch=self.monkeypatch, roots=(name,))


def load_package(*, monkeypatch: pytest.MonkeyPatch) -> Package:
    """The keeper package, imported from ``src/payload/scripts`` with that directory and ``src/hooks`` first on
    ``sys.path`` until `monkeypatch` is undone; a cached keeper or hooks module from another directory is set aside
    until then, and every ``sys.modules`` entry of them is restored then, a name absent now included."""
    assert PACKAGE_INIT.is_file(), MISSING_PACKAGE
    watch_modules(monkeypatch=monkeypatch, roots=KEEPER_MODULE_ROOTS)
    monkeypatch.syspath_prepend(path=str(HOOKS_DIR))
    monkeypatch.syspath_prepend(path=str(SCRIPTS_DIR))
    for name, module in list(sys.modules.items()):
        if is_under(name=name, roots=KEEPER_MODULE_ROOTS) and not loaded_from(
            module=module, directory=home_of(name=name)
        ):
            monkeypatch.delitem(dic=sys.modules, name=name)
    package = import_checked(module_name=PACKAGE, path=PACKAGE_INIT, names=())
    return Package(package=package, monkeypatch=monkeypatch)


# --- Copies and throwaway packages under tmp_path -------------------------------------------------------------------


def copy_hooks_file(*, directory: Path, name: str) -> None:
    """`name` copied from ``src/hooks`` into `directory`, or for ``FOREIGN_HOOKLIB`` a ``hooklib.py`` of another
    framework written there."""
    if name == FOREIGN_HOOKLIB:
        (directory / HOOKLIB_FILE).write_text(data=FOREIGN_HOOKLIB_SOURCE, encoding=TEXT_ENCODING)
        return
    source = HOOKS_DIR / name
    assert source.is_file(), MISSING_HOOKS_FILE.format(path=source)
    shutil.copyfile(src=source, dst=directory / name)


def hooks_copy(*, root: Path, directories: Mapping[str, Sequence[str]]) -> Path:
    """The copy root `root`: an empty ``scripts/``, and each hooks directory of `directories` (relative to `root`)
    holding its named files (design D3). Answers `root`."""
    (root / COPY_SCRIPTS_DIRNAME).mkdir(parents=True, exist_ok=True)
    for relative, names in directories.items():
        directory = root / relative
        directory.mkdir(parents=True, exist_ok=True)
        for name in names:
            copy_hooks_file(directory=directory, name=name)
    return root


def write_module(*, directory: Path, module: str, source: str) -> Path:
    """``<directory>/<module>.py`` holding `source`."""
    path = directory / f"{module}{SCRIPT_SUFFIX}"
    path.write_text(data=source, encoding=TEXT_ENCODING)
    return path


def throwaway_package(*, root: Path, name: str, modules: Mapping[str, str]) -> Path:
    """``<root>/<name>/``, a package holding one ``<module>.py`` per entry of `modules` (module name to source) and an
    ``__init__.py`` (the ``__init__`` entry, else a docstring alone); `root` is what a row puts on ``sys.path``."""
    directory = root / name
    directory.mkdir(parents=True, exist_ok=True)
    for module, source in {INIT_MODULE: THROWAWAY_INIT_SOURCE, **modules}.items():
        write_module(directory=directory, module=module, source=source)
    return directory


# --- Real processes: the host lock from another process (design P-1.1, P-1.2, P-3.4) ------------------------------


def run_helper(*, arguments: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """This interpreter with `arguments`, run from `cwd` through the real ``subprocess.run``: no input, both streams
    captured as text, bounded; a helper that overruns its bound fails the row on an assertion."""
    argv = [sys.executable, *arguments]
    try:
        return REAL_RUN(
            args=argv,
            cwd=str(cwd),
            capture_output=True,
            encoding=TEXT_ENCODING,
            errors=DECODE_ERRORS,
            stdin=subprocess.DEVNULL,
            timeout=CHILD_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as expired:
        raise AssertionError(HELPER_OVERRAN.format(argv=argv, cwd=cwd, seconds=CHILD_TIMEOUT_SECONDS)) from expired


def lock_attempt(*, path: Path) -> bool:
    """Another process's ``suite_semaphore.try_lock`` answer on `path`: a helper process opens `path` (creating it),
    tries the lock once and releases what it took. It runs in `path`'s directory, bounded."""
    completed = run_helper(
        arguments=(PYTHON_PROGRAM_FLAG, LOCK_ATTEMPT_PROGRAM, str(SCRIPTS_DIR), str(path)), cwd=path.parent
    )
    assert completed.returncode == 0, LOCK_HELPER_FAILED.format(
        path=path, code=completed.returncode, stderr=completed.stderr
    )
    answer = json.loads(s=completed.stdout)
    assert isinstance(answer, bool), LOCK_HELPER_ANSWER.format(path=path, answer=completed.stdout)
    return answer


def first_line(*, stream: Optional[IO[str]], timeout: float) -> Optional[str]:
    """The first line of `stream`, read on a daemon thread joined for at most `timeout`; None when none arrived."""
    if stream is None:
        return None
    readable: IO[str] = stream
    lines: List[str] = []
    reader = threading.Thread(target=lambda: lines.append(readable.readline()), daemon=True)
    reader.start()
    reader.join(timeout=timeout)
    return lines[0] if lines else None


def stop_holder(*, child: subprocess.Popen[str]) -> str:
    """The holder released and reaped: its standard input closed, which ends its wait, reaped within the bound and
    killed past it. Answers what it wrote to standard error."""
    if child.stdin is not None and not child.stdin.closed:
        child.stdin.close()
    try:
        child.wait(timeout=CHILD_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        child.kill()
        child.wait(timeout=CHILD_TIMEOUT_SECONDS)
    error = child.stderr.read() if child.stderr is not None else ""
    for stream in (child.stdout, child.stderr):
        if stream is not None:
            stream.close()
    return error


@contextlib.contextmanager
def holding_lock(*, path: Path) -> Iterator[None]:
    """A helper process holding ``suite_semaphore.try_lock`` on `path` (created when absent) from entry until the
    context exits, which releases it and reaps the helper. The helper runs in `path`'s directory; a helper that does
    not report the lock taken within the bound fails the row on an assertion."""
    child = REAL_POPEN(
        args=[sys.executable, PYTHON_PROGRAM_FLAG, HOLDER_PROGRAM, str(SCRIPTS_DIR), str(path)],
        cwd=str(path.parent),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding=TEXT_ENCODING,
        errors=DECODE_ERRORS,
    )
    stopped = False
    try:
        line = first_line(stream=child.stdout, timeout=CHILD_TIMEOUT_SECONDS)
        if line is None or line.strip() != LOCK_TAKEN:
            error = stop_holder(child=child)
            stopped = True
            raise AssertionError(HOLDER_REFUSED.format(path=path, line=line, stderr=error))
        yield
    finally:
        if not stopped:
            stop_holder(child=child)


# --- Release markers and stub copies (design D6, P-1.4) -------------------------------------------------------------


class MarkerHost(Protocol):
    """What `write_marker` reads of a host: its config directory (``hooklib.CLAUDE`` and ``hooklib.KIRO`` have one)."""

    @property
    def config_dir(self) -> str:
        """The host's config directory relative to a copy root, ``.claude`` or ``.kiro``."""
        ...


def write_marker(*, root: Path, host: MarkerHost, tag: str) -> Path:
    """``<root>/<host.config_dir>/FRAMEWORK_COMMIT`` holding one marker line ``<sha> <date> <tag>`` (``<sha> <date>``
    for an empty `tag`), as ``prompts/update.txt`` writes it and ``hooklib.local_marker`` reads it. Answers the path."""
    directory = root / host.config_dir
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / MARKER_FILENAME
    line = MARKER_SEPARATOR.join(part for part in (MARKER_COMMIT, MARKER_DATE, tag) if part)
    path.write_text(data=f"{line}{LINE_FEED}", encoding=TEXT_ENCODING)
    return path


def stub_copy(*, root: Path, exit_code: int) -> Path:
    """The copy root `root` with a stub ``scripts/fleet.py`` that records each run in ``<root>/stub-calls.jsonl`` and
    exits `exit_code` (the module docstring names what it records). Answers `root`."""
    scripts = root / COPY_SCRIPTS_DIRNAME
    scripts.mkdir(parents=True, exist_ok=True)
    source = STUB_SOURCE.format(
        scripts_dir=str(SCRIPTS_DIR),
        record=STUB_RECORD_FILENAME,
        lock_parts=HOST_LOCK_PARTS,
        argv=STUB_FIELD_ARGV,
        script=STUB_FIELD_SCRIPT,
        xoptions=STUB_FIELD_XOPTIONS,
        host_root=STUB_FIELD_HOST_ROOT,
        locked=STUB_FIELD_LOCKED,
        lock_error=STUB_FIELD_LOCK_ERROR,
        exit_code=exit_code,
    )
    (scripts / FLEET_SCRIPT).write_text(data=source, encoding=TEXT_ENCODING)
    return root


def stub_calls(*, root: Path) -> List[Dict[str, Any]]:
    """Each run of the stub copy `root` recorded, oldest first; none when it never ran."""
    record = root / STUB_RECORD_FILENAME
    if not record.is_file():
        return []
    lines = record.read_text(encoding=TEXT_ENCODING).splitlines()
    return [json.loads(s=line) for line in lines if line.strip()]


# --- Run files, file trees and a copy of the keeper (design D10, P-2.7, P-5.2) --------------------------------------


def write_run(*, base: Path, run_id: str, fields: Mapping[str, str]) -> Path:
    """``<base>/runs/<run_id>/resume_state.md`` holding one plain ``Name: value`` line per entry of `fields`, in their
    order, as a run's state file holds them and ``hooklib.StateCache`` reads them (design D10 step 2). `base` is an
    orchestrator's state directory, ``hooklib.agent_state_dir(directory=...) / hooklib.ORCHESTRATOR_DIRNAME``. Answers
    the file."""
    directory = base / RUNS_DIRNAME / run_id
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / RESUME_FILENAME
    lines = [f"{name}{FIELD_SEPARATOR}{value}{LINE_FEED}" for name, value in fields.items()]
    path.write_text(data="".join(lines), encoding=TEXT_ENCODING)
    return path


def tree_bytes(*, root: Path) -> Dict[str, bytes]:
    """Every file under `root`, by its POSIX path relative to `root`, with its bytes; none when `root` is no
    directory."""
    if not root.is_dir():
        return {}
    files = [path for path in sorted(root.rglob(pattern=EVERY_ENTRY)) if path.is_file()]
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in files}


def copy_root(*, root: Path) -> Path:
    """The copy root `root` whose ``scripts`` holds this checkout's ``fleet.py`` and ``fleet_keeper/`` (without
    byte-code caches) and nothing else, as an installed copy holds the keeper; ``hooks_copy`` adds its hooks
    directories (design D1, D3). Answers `root`."""
    assert ENTRY_SCRIPT.is_file(), MISSING_ENTRY
    assert PACKAGE_INIT.is_file(), MISSING_PACKAGE
    scripts = root / COPY_SCRIPTS_DIRNAME
    scripts.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src=ENTRY_SCRIPT, dst=scripts / FLEET_SCRIPT)
    shutil.copytree(src=PACKAGE_DIR, dst=scripts / PACKAGE, ignore=shutil.ignore_patterns(BYTECODE_CACHE_DIRNAME))
    return root


# --- FakeClock (design § Testing Strategy, D7, D8) ------------------------------------------------------------------


class ClockStalledError(AssertionError):
    """``FakeClock``'s refusal: its time stopped moving, or the run went past its timeline, so the loop under test
    would hang or spin; a row fails on it instead."""


@dataclass(order=True)
class ScriptedAction:
    """An action ``FakeClock.wait`` runs once its time reaches `due`; `sequence` orders two actions due together."""

    due: float
    sequence: int
    action: Callable[[], None] = field(compare=False)


class FakeClock:
    """The keeper's clock in a row (design § Testing Strategy); the module docstring names what each method does."""

    def __init__(
        self,
        *,
        start: float = CLOCK_START,
        stall_limit: int = STALL_LIMIT,
        limit_seconds: float = CLOCK_LIMIT_SECONDS,
    ) -> None:
        self.start = start
        self.stall_limit = stall_limit
        self.limit_seconds = limit_seconds
        self.halted = ""
        self.errors: List[str] = []
        self._now = start
        self._idle = 0
        self._lock = threading.Lock()
        self._actions: List[ScriptedAction] = []
        self._sequence = itertools.count()
        self._observers: List[Callable[[], None]] = []

    @property
    def now(self) -> float:
        """The clock's time, read without counting towards a stall."""
        with self._lock:
            return self._now

    @property
    def offset(self) -> float:
        """The seconds since the clock's start, read without counting towards a stall."""
        return self.now - self.start

    def stamp_at(self, *, offset: float) -> str:
        """The ``utc_stamp`` the clock answers `offset` seconds after its start."""
        # strftime takes its format positionally.
        return (CLOCK_EPOCH + timedelta(seconds=math.floor(offset))).strftime(STAMP_FORMAT)

    def epoch_at(self, *, offset: float) -> float:
        """The seconds since the epoch of the stamp `offset` seconds after the clock's start."""
        return (CLOCK_EPOCH + timedelta(seconds=math.floor(offset))).timestamp()

    def monotonic(self) -> float:
        """The clock's time; a read that leaves the time unmoved counts towards a stall."""
        with self._lock:
            self._refuse_when_halted()
            self._count_idle()
            return self._now

    def utc_stamp(self) -> str:
        """The stamp of the clock's time, in ``STAMP_FORMAT``."""
        return self.stamp_at(offset=self.offset)

    def advance(self, *, seconds: float) -> None:
        """The clock's time moved on by `seconds`, running no action: a stage that must outlive a deadline calls it."""
        with self._lock:
            self._refuse_when_halted()
            self._move(to=self._now + seconds)

    def at(self, *, offset: float, action: Callable[[], None]) -> None:
        """`action` run by the first ``wait`` that finds the time `offset` seconds past the start or later."""
        scripted = ScriptedAction(due=self.start + offset, sequence=next(self._sequence), action=action)
        with self._lock:
            self._actions.append(scripted)
            self._actions.sort()

    def add_observer(self, *, observer: Callable[[], None]) -> None:
        """`observer` called at the start of every ``wait``, before the clock moves."""
        self._observers.append(observer)

    def halt(self, *, reason: str = HALTED_BY_ROW) -> None:
        """Every later ``monotonic``, ``advance`` and ``wait`` raises ``ClockStalledError`` naming the first reason."""
        with self._lock:
            self.halted = self.halted or reason

    def wait(self, *, event: threading.Event, timeout: Optional[float]) -> bool:
        """``threading.Event.wait`` in the clock's time: True at once, the time unmoved, when `event` is set; otherwise
        the time moved to the earlier of `timeout` and the next action, every action due run, and whether `event` is
        set answered. Each observer runs first."""
        for observer in list(self._observers):
            observer()
        with self._lock:
            self._refuse_when_halted()
            if event.is_set():
                self._count_idle()
                return True
            next_due = self._actions[0].due if self._actions else None
            target = next_due if timeout is None else self._now + max(NO_SECONDS, timeout)
            if target is None:
                self._count_idle()
            else:
                self._move(to=target if next_due is None else min(target, next_due))
            due = self._take_due()
        for scripted in due:
            self._run(scripted=scripted)
        return event.is_set()

    def _refuse_when_halted(self) -> None:
        """``ClockStalledError`` once the clock is halted. Called with the lock held."""
        if self.halted:
            raise ClockStalledError(CLOCK_HALTED.format(reason=self.halted))

    def _halt_with(self, *, reason: str) -> None:
        """The clock halted for `reason`, raised as ``ClockStalledError``. Called with the lock held."""
        self.halted = self.halted or reason
        raise ClockStalledError(reason)

    def _count_idle(self) -> None:
        """One more call without the time moving; past ``stall_limit`` the clock halts. Called with the lock held."""
        self._idle += 1
        if self._idle > self.stall_limit:
            self._halt_with(reason=CLOCK_STALLED.format(count=self._idle, offset=self._now - self.start))

    def _move(self, *, to: float) -> None:
        """The time moved to `to`, rounded, when that is later; a move past the limit halts the clock. Called with the
        lock held."""
        moved = round(number=to, ndigits=TIME_DECIMALS)
        if moved - self.start > self.limit_seconds:
            self._halt_with(reason=CLOCK_PAST_LIMIT.format(limit=self.limit_seconds))
        if moved > self._now:
            self._now = moved
            self._idle = 0
        else:
            self._count_idle()

    def _take_due(self) -> List[ScriptedAction]:
        """The actions due by the clock's time, removed from the script. Called with the lock held."""
        due = [scripted for scripted in self._actions if scripted.due <= self._now]
        self._actions = [scripted for scripted in self._actions if scripted.due > self._now]
        return due

    def _run(self, *, scripted: ScriptedAction) -> None:
        """`scripted`'s action run; an exception it raises is listed in ``errors``."""
        try:
            scripted.action()
        except Exception as error:  # an action's failure is the row's to report, not the loop's to see
            self.errors.append(
                ACTION_FAILED.format(offset=scripted.due - self.start, kind=type(error).__name__, error=error)
            )


# --- The scripted actions of design § Testing Strategy --------------------------------------------------------------


def complete_leg(*, process: Any, exit_code: int, watcher: str) -> None:
    """`process`, a ``NullProcess``, completed with `exit_code`; returns once the leg table's watcher thread named
    `watcher` (``legs.WATCHER_NAME`` of the leg's session) has ended, so the exit is queued (design D12)."""
    process.complete(exit_code=exit_code)
    for thread in threading.enumerate():
        if thread.name == watcher:
            thread.join(timeout=CHILD_TIMEOUT_SECONDS)
            assert not thread.is_alive(), WATCHER_OVERRAN.format(name=watcher, seconds=CHILD_TIMEOUT_SECONDS)


@dataclass(frozen=True)
class Release:
    """What ``StageGate.release`` saw: whether ``Keeper.abandoned`` held a thread, whether it was alive when the
    release came, and whether it had ended once the gate was open and it was joined."""

    kept: bool
    alive: bool
    ended: bool


class StageGate:
    """The test-held ``threading.Event`` a fake stage blocks on once it has moved the clock past the deadline
    (design § Testing Strategy, P-2.6), and the scripted release that opens it and joins ``Keeper.abandoned``."""

    def __init__(self) -> None:
        self.event = threading.Event()
        self.releases: List[Release] = []

    def block(self) -> bool:
        """Blocks until the gate opens, at most ``CHILD_TIMEOUT_SECONDS``; whether it opened."""
        return self.event.wait(timeout=CHILD_TIMEOUT_SECONDS)

    def open(self) -> None:
        """The gate opened: a row's ``finally`` calls it, so no stage stays blocked."""
        self.event.set()

    def release(self, *, keeper: Any) -> None:
        """The scripted release: the gate opened and ``keeper.abandoned`` joined, bounded; what it saw recorded."""
        kept = getattr(keeper, ATTRIBUTE_ABANDONED, None)
        thread = kept if isinstance(kept, threading.Thread) else None
        alive = thread is not None and thread.is_alive()
        self.open()
        if thread is not None:
            thread.join(timeout=CHILD_TIMEOUT_SECONDS)
        ended = thread is not None and not thread.is_alive()
        self.releases.append(Release(kept=thread is not None, alive=alive, ended=ended))


# --- Fake stages and forges, projects (design D2, D4, D10, D11) -----------------------------------------------------

StageAction = Callable[..., None]


class FakeStage(ModuleType):
    """A ``fleet_keeper.stages`` module built in a row (design D2's contract): ``STAGE``, ``CLASS``, ``ORDER`` and
    ``run(tick=...)``, which records the ``TickContext`` in ``TICKS`` and its thread in ``THREADS``, then calls the
    row's action with ``tick=``."""

    def __init__(self, *, name: str, stage_class: str, order: int, action: Optional[StageAction]) -> None:
        super().__init__(name=f"{FAKE_STAGE_PREFIX}{name}")
        self.STAGE = name
        self.CLASS = stage_class
        self.ORDER = order
        self.TICKS: List[Any] = []
        self.THREADS: List[threading.Thread] = []
        self.action = action

    def run(self, *, tick: Any) -> None:
        """One tick of the stage: recorded, then the row's action."""
        self.TICKS.append(tick)
        self.THREADS.append(threading.current_thread())
        if self.action is not None:
            self.action(tick=tick)


def fake_stage(*, name: str, stage_class: str, order: int, run: Optional[StageAction] = None) -> FakeStage:
    """A stages module named `name` of `stage_class` and `order`, whose ``run`` records each tick and then calls
    `run(tick=...)` (design D2, § Testing Strategy)."""
    return FakeStage(name=name, stage_class=stage_class, order=order, action=run)


@dataclass(frozen=True)
class ForgeCall:
    """One call of a fake forge client: its wrapper, and the project and timeout ``open_issues`` was given."""

    wrapper: Path
    project: Path
    timeout: float


class ForgeScript:
    """What a fake forge client answers (`answer`, a sequence of ``forge.IssueRecord``) or raises (`failure`), and
    each call it was made (``calls``). With `failing`, `failure` is raised for those project directories alone and
    every other project is answered; without it, for every project."""

    def __init__(
        self, *, answer: Sequence[Any], failure: Optional[Exception], failing: Optional[Collection[Path]] = None
    ) -> None:
        self.answer: Tuple[Any, ...] = tuple(answer)
        self.failure = failure
        self.failing: Optional[Tuple[Path, ...]] = None if failing is None else tuple(Path(path) for path in failing)
        self.calls: List[ForgeCall] = []

    def refuses(self, *, project: Path) -> bool:
        """Whether the call for `project` raises `failure`."""
        return self.failure is not None and (self.failing is None or Path(project) in self.failing)

    def call(self, *, wrapper: Path, project: Path, timeout: float) -> Tuple[Any, ...]:
        """One ``open_issues`` call: recorded, then answered or refused."""
        self.calls.append(ForgeCall(wrapper=Path(wrapper), project=Path(project), timeout=timeout))
        if self.failure is not None and self.refuses(project=project):
            raise self.failure
        return self.answer


class FakeForgeModule(ModuleType):
    """A ``fleet_keeper.forges`` module built in a row (design D2's contract): ``FORGE``, ``WRAPPER``,
    ``FORGE_CLIENT``, and the ``SCRIPT`` its clients answer from."""

    def __init__(self, *, client: type, script: ForgeScript) -> None:
        super().__init__(name=FAKE_FORGE_MODULE)
        self.FORGE = FAKE_FORGE
        self.WRAPPER = FAKE_FORGE_WRAPPER
        self.FORGE_CLIENT = client
        self.SCRIPT = script


def fake_forge(
    *,
    forge: ModuleType,
    answer: Sequence[Any] = (),
    failure: Optional[Exception] = None,
    failing: Optional[Collection[Path]] = None,
) -> FakeForgeModule:
    """A forges module whose ``FORGE_CLIENT`` subclasses `forge`'s ``ForgeClient`` (the loaded ``fleet_keeper.forge``)
    and serves ``github_wrapper.py``: each ``open_issues`` call is recorded and answers `answer`, or raises `failure`,
    for every project or, with `failing`, for those project directories alone (design § Testing Strategy, D11)."""
    script = ForgeScript(answer=answer, failure=failure, failing=failing)

    def open_issues(self: Any, *, project: Path, timeout: float) -> Tuple[Any, ...]:
        """The script's answer for `project`, the call recorded."""
        return script.call(wrapper=self.wrapper, project=project, timeout=timeout)

    namespace = {MEMBER_FORGE: FAKE_FORGE, METHOD_OPEN_ISSUES: open_issues, ATTRIBUTE_DOC: FAKE_FORGE_CLIENT_DOC}
    # type() takes the class name, the bases and the namespace positionally.
    client = type(FAKE_FORGE_CLIENT, (forge.ForgeClient,), namespace)
    return FakeForgeModule(client=client, script=script)


def project(*, root: Path, checkout: bool, wrapper: Optional[str]) -> Path:
    """The project directory `root`, created, with a ``.git`` directory when `checkout` (a main checkout, design D4)
    and ``scripts/<wrapper>`` when `wrapper` names one, which ``hooklib.project_wrapper`` finds (design D11). Answers
    `root` resolved, as ``registry.register`` records it."""
    root.mkdir(parents=True, exist_ok=True)
    if checkout:
        (root / GIT_DIRNAME).mkdir(exist_ok=True)
    if wrapper:
        scripts = root / COPY_SCRIPTS_DIRNAME
        scripts.mkdir(exist_ok=True)
        (scripts / wrapper).write_text(data=STUB_WRAPPER_SOURCE, encoding=TEXT_ENCODING)
    return root.resolve()


# --- The event-log double (design P-4.1) ----------------------------------------------------------------------------


class OpeningRefusal:
    """``Path.open`` as ``refuse_opening`` replaces it: while armed, every opening of `path` raises
    ``PermissionError`` and its mode is listed in ``refused``; every other opening is `original`'s."""

    def __init__(self, *, path: Path, original: Callable[..., Any]) -> None:
        self.path = path.resolve()
        self.original = original
        self.armed = False
        self.refused: List[str] = []

    def arm(self) -> None:
        """Every opening of the path refused from now on."""
        self.armed = True

    def disarm(self) -> None:
        """Every opening of the path the real one again."""
        self.armed = False

    def matches(self, *, candidate: Path) -> bool:
        """`candidate` is the refused path."""
        if candidate.name != self.path.name:
            return False
        try:
            return candidate.resolve() == self.path
        except (OSError, RuntimeError, ValueError):
            return False

    def opened(self, candidate: Path, *arguments: Any, **keywords: Any) -> Any:
        """``Path.open`` of `candidate`: refused while armed and `candidate` is the path, else the real one."""
        if self.armed and self.matches(candidate=candidate):
            mode = keywords.get(KEYWORD_MODE, arguments[0] if arguments else DEFAULT_OPEN_MODE)
            self.refused.append(str(mode))
            # OSError takes errno, strerror and filename positionally.
            raise PermissionError(errno.EACCES, REFUSED_OPENING, str(candidate))
        return self.original(candidate, *arguments, **keywords)


def refuse_opening(*, monkeypatch: pytest.MonkeyPatch, path: Path) -> OpeningRefusal:
    """``Path.open`` replaced until `monkeypatch` is undone by an ``OpeningRefusal`` of `path`, disarmed; a row arms it
    before the one tick it refuses and disarms it after (design P-4.1, precedent ``refuse_reading``)."""
    refusal = OpeningRefusal(path=path, original=Path.open)

    def refusing_open(self: Path, *arguments: Any, **keywords: Any) -> Any:
        return refusal.opened(self, *arguments, **keywords)

    monkeypatch.setattr(target=Path, name=ATTRIBUTE_OPEN, value=refusing_open)
    return refusal


# --- The signal double (design D14 step 7) --------------------------------------------------------------------------


class RecordingSignal(ModuleType):
    """A ``signal`` module double: ``SIGINT``, ``SIGTERM`` and, with `sigbreak`, ``SIGBREAK`` (Windows defines it,
    POSIX does not); ``signal(signalnum, handler)`` records each registration in ``registered`` and answers the
    handler it replaced, ``getsignal(signalnum)`` the one registered; ``default_int_handler`` raises
    ``KeyboardInterrupt``, as the module's does."""

    def __init__(self, *, sigbreak: bool) -> None:
        super().__init__(name=SIGNAL_MODULE)
        self.SIGINT = SIGINT_NUMBER
        self.SIGTERM = SIGTERM_NUMBER
        if sigbreak:
            self.SIGBREAK = SIGBREAK_NUMBER
        self.SIG_DFL = SIG_DFL_VALUE
        self.SIG_IGN = SIG_IGN_VALUE
        self.registered: List[Tuple[int, Any]] = []
        self.handlers: Dict[int, Any] = {}

    def signal(self, signalnum: int, handler: Any) -> Any:
        """`handler` registered for `signalnum` and recorded; the handler it replaced answered."""
        self.registered.append((signalnum, handler))
        previous = self.handlers.get(signalnum, self.SIG_DFL)
        self.handlers[signalnum] = handler
        return previous

    def getsignal(self, signalnum: int) -> Any:
        """The handler registered for `signalnum`, else ``SIG_DFL``."""
        return self.handlers.get(signalnum, self.SIG_DFL)

    def default_int_handler(self, signalnum: int, frame: Any) -> None:
        """``signal.default_int_handler``'s behaviour: ``KeyboardInterrupt`` raised."""
        raise KeyboardInterrupt


# --- Watching the host root and bounding a call ---------------------------------------------------------------------


@dataclass(frozen=True)
class Observation:
    """What the host root held at one ``FakeClock.wait``: the clock's offset and the bytes of the status snapshot and
    of the heartbeat, None for one that is no file."""

    offset: float
    status: Optional[bytes]
    heartbeat: Optional[bytes]


def file_bytes(*, path: Path) -> Optional[bytes]:
    """`path`'s bytes; None when it is no file or cannot be read."""
    try:
        return path.read_bytes() if path.is_file() else None
    except OSError:
        return None


class HostWatch:
    """An observer of `clock` that records the status snapshot `status` and the heartbeat `heartbeat` at each
    ``wait``, before the clock moves: between two ticks of a loop, what the first one wrote."""

    def __init__(self, *, clock: FakeClock, status: Path, heartbeat: Path) -> None:
        self.clock = clock
        self.status = status
        self.heartbeat = heartbeat
        self.observations: List[Observation] = []
        clock.add_observer(observer=self.observe)

    def observe(self) -> None:
        """One observation recorded."""
        self.observations.append(
            Observation(
                offset=self.clock.offset,
                status=file_bytes(path=self.status),
                heartbeat=file_bytes(path=self.heartbeat),
            )
        )

    def snapshots(self) -> List[Tuple[float, Dict[str, Any]]]:
        """Each distinct status snapshot that held a JSON object, parsed, with the offset it was first seen at, in the
        order first seen."""
        seen: List[bytes] = []
        found: List[Tuple[float, Dict[str, Any]]] = []
        for observation in self.observations:
            if observation.status is None or observation.status in seen:
                continue
            seen.append(observation.status)
            try:
                document = json.loads(s=observation.status.decode(encoding=TEXT_ENCODING))
            except ValueError:
                continue
            if isinstance(document, dict):
                found.append((observation.offset, document))
        return found


def bounded_call(
    *, call: Callable[[], Any], seconds: float = CHILD_TIMEOUT_SECONDS, on_overrun: Optional[Callable[[], None]] = None
) -> Any:
    """`call` run on a daemon thread joined for at most `seconds`: its answer, or the exception it raised re-raised.
    One that overruns has `on_overrun` run (``FakeClock.halt``, so a loop spinning on the clock ends) and fails the row
    on an ``AssertionError``."""
    answers: List[Any] = []
    raised: List[BaseException] = []

    def target() -> None:
        try:
            answers.append(call())
        except BaseException as error:  # re-raised on the row's thread below
            raised.append(error)

    runner = threading.Thread(target=target, name=RUNNER_THREAD_NAME, daemon=True)
    runner.start()
    runner.join(timeout=seconds)
    if runner.is_alive():
        if on_overrun is not None:
            on_overrun()
        raise AssertionError(CALL_OVERRAN.format(name=getattr(call, ATTRIBUTE_QUALNAME, call), seconds=seconds))
    if raised:
        raise raised[0]
    return answers[0]


# --- The directories a start-up runs in (design D4, P-1.3, P-2.9, P-UB-5) -------------------------------------------


def git_environment() -> Dict[str, str]:
    """This process's environment without any ``GIT_`` variable, for the fixtures' git processes."""
    return {name: value for name, value in os.environ.items() if not name.upper().startswith(GIT_VARIABLE_PREFIX)}


def run_git(*, directory: Path, arguments: Sequence[str]) -> None:
    """``git -C <directory> <arguments>``, run in `directory` through the real ``subprocess.run`` without the ``GIT_``
    variables, no input and both streams captured, bounded; a failure or an overrun fails the row on an assertion."""
    assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
    shown = GIT_ARGUMENT_SEPARATOR.join(arguments)
    try:
        completed = REAL_RUN(
            args=[GIT_PROGRAM, GIT_DIRECTORY_FLAG, str(directory), *arguments],
            cwd=str(directory),
            capture_output=True,
            encoding=TEXT_ENCODING,
            errors=DECODE_ERRORS,
            stdin=subprocess.DEVNULL,
            timeout=CHILD_TIMEOUT_SECONDS,
            check=False,
            env=git_environment(),
        )
    except subprocess.TimeoutExpired as expired:
        message = GIT_OVERRAN.format(arguments=shown, directory=directory, seconds=CHILD_TIMEOUT_SECONDS)
        raise AssertionError(message) from expired
    assert completed.returncode == GIT_SUCCESS, GIT_FAILED.format(
        arguments=shown, directory=directory, code=completed.returncode, stderr=completed.stderr
    )


def main_checkout(*, root: Path) -> Path:
    """The main checkout `root`: ``git init``, ``git config`` of ``GIT_SETTINGS`` and of ``core.hooksPath``, an empty
    directory inside its ``.git``, and one empty commit, so a linked worktree can be added to it. Its ``.git`` is a
    directory (design D4). Answers `root` resolved, as ``registry.register`` records it."""
    root.mkdir(parents=True, exist_ok=True)
    run_git(directory=root, arguments=GIT_INIT)
    hooks = root / GIT_DIRNAME / NO_HOOKS_DIRNAME
    hooks.mkdir()
    for name, value in ((GIT_HOOKS_PATH, hooks.resolve().as_posix()), *GIT_SETTINGS):
        run_git(directory=root, arguments=(GIT_CONFIG, name, value))
    run_git(directory=root, arguments=GIT_FIRST_COMMIT)
    return root.resolve()


def linked_worktree(*, main: Path, root: Path) -> Path:
    """`root`, which must not exist yet, added to the main checkout `main` as a linked worktree (``git worktree add
    --detach``): its ``.git`` is a file (design D4). Answers `root` resolved."""
    run_git(directory=main, arguments=(*GIT_WORKTREE_ADD, str(root)))
    assert (root / GIT_DIRNAME).is_file(), NOT_A_WORKTREE.format(root=root)
    return root.resolve()


def plain_directory(*, root: Path) -> Path:
    """`root` created, a directory that holds no ``.git`` (design D4). Answers `root` resolved."""
    root.mkdir(parents=True, exist_ok=True)
    assert not (root / GIT_DIRNAME).exists(), NOT_PLAIN.format(root=root)
    return root.resolve()
