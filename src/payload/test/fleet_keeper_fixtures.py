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
"""

from __future__ import annotations

import contextlib
import importlib
import json
import shutil
import subprocess
import sys
import threading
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
