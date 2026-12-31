"""E2E: the fleet keeper starts in an installed clone, ticks over the clone's empty backlog, reports itself live and
idle, and stops (issue #107, design.md § Testing Strategy "End-to-end check"; AC-5.7, UB-4).

The clone is the ``installed_clone`` fixture's: its own ephemeral ``sff-test-*`` repository, cloned into the
scenario's workspace with the hook runtime installed, and deleted with the workspace however the test ends. The
scenario calls neither ``provision`` nor ``installed_clone`` and names no secret file (``test/test_e2e_layout.py``).

1. What a GitHub project's install holds of the keeper is copied into ``<clone>/scripts/``: every file ``git
   ls-files`` lists in this checkout for ``KEEPER_SOURCES`` (``fleet.py``, ``fleet_keeper/``, ``suite_semaphore.py``,
   ``framework_settings.py``, ``github_wrapper.py`` and ``github_api/``), tracked files only, its bytes written by the
   install rule ``src/payload/<path>`` to ``<clone>/<path>``. No ``gitlab_wrapper.py`` is copied, which
   ``hooklib.project_wrapper`` would prefer when no ``delivery.host`` is set; a clone holding one is a problem.
2. ``<clone>/scripts/fleet.py --host-root <workspace>/host-root keep`` starts under this interpreter with the test
   marker ``-X <TEST_MARKER_OPTION>``, the name the product wrapper defines (read through the forge suite's
   ``product_wrapper``), in the clone, with no standard input, in a process group of its own (``start_new_session`` on
   POSIX, ``CREATE_NEW_PROCESS_GROUP`` on Windows), both of its streams written to ``<workspace>/keeper.log``. The
   keeper hands the marker to the clone's wrapper (design D11), so the wrapper serves only the ``sff-test-*`` origin.
3. ``<host root>/fleet/host/status.json`` is read every ``POLL_SECONDS`` until it holds a ``last_forge_pass_at`` and a
   ``last_tick`` whose ``outcome`` is ``healthy``, for at most ``FORGE_PASS_TIMEOUT_SECONDS``; a keeper that ends
   first ends the wait.
4. ``fleet.py --host-root <host root> status --json`` runs in the clone, bounded: it exits 0 and shows the keeper
   ``running`` and a snapshot whose ``idle`` is true and whose ``projects`` is exactly one entry, the clone's resolved
   directory, with ``open_issues`` 0 and the state ``rebuilt`` or ``ok``. The clone's fleet state directory,
   ``<clone>/.claude/agent-state/fleet``, holds ``issues.json`` and an ``events.jsonl`` with exactly one record of the
   kind ``rebuilt``.
5. The keeper, still running (so it ran through step 4), is stopped, SIGTERM on POSIX and ``CTRL_BREAK_EVENT`` on
   Windows, and waited for, at most ``STOP_TIMEOUT_SECONDS``: it exits 0, ``status.json`` is in ``mode: stopped`` and
   no heartbeat ``fleet/host/heartbeat.json`` is left.

Before step 1 neither the host root nor the clone's fleet state directory exists, so what the scenario finds there the
keeper wrote. Every problem is collected and the test ends with one ``assert not problems``, whose message carries the
keeper's log, the last ``status.json`` and the ``status --json`` output. A ``finally`` kills a keeper still running
(its process group on POSIX), so the fixture's teardown removes a workspace no process holds. Every wait is bounded:
each command by a timeout, the reading of step 3 by a deadline, each pause between two readings by
``Popen.wait(timeout=POLL_SECONDS)``, which an exit of the keeper ends at once.

``test/e2e/pytest.ini`` (``python_files = e2e_*.py``) collects this module; the default configuration never does
(``test/test_e2e_layout.py``). Only CI's ``e2e`` job (``.github/workflows/ci.yml``) runs it, on ``ubuntu-latest``; the
Windows branch of steps 2 and 5 runs only in a local run on Windows.

Run: ``python scripts/run_checks.py --group e2e``.
"""

from __future__ import annotations

import importlib.util
import json
import logging
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import IO, Any, Dict, List, Optional, Sequence

logger = logging.getLogger(name=__name__)

ROOT = Path(__file__).resolve().parents[2]
ATTRIBUTE_FILE = "__file__"

# --- Step 1: the keeper's install (``framework_installer/layout.json``: ``src/payload/<path>`` to ``<path>``) --------
GIT = "git"
GIT_LS_FILES_ARGUMENTS = ("ls-files", "-z", "--")
NUL = "\0"
#: The release directory the install rule strips: ``src/payload/<path>`` is installed at ``<path>``.
INSTALL_SOURCE_ROOT = Path("src") / "payload"
#: What a GitHub project's install holds of the keeper, as the release paths ``git ls-files`` is given.
KEEPER_SOURCES = (
    "src/payload/scripts/fleet.py",
    "src/payload/scripts/fleet_keeper/",
    "src/payload/scripts/suite_semaphore.py",
    "src/payload/scripts/framework_settings.py",
    "src/payload/scripts/github_wrapper.py",
    "src/payload/scripts/github_api/",
)
#: The wrapper the clone must not hold: ``hooklib.project_wrapper`` prefers it when no ``delivery.host`` is set.
GITLAB_WRAPPER = Path("scripts") / "gitlab_wrapper.py"
FLEET_SCRIPT = Path("scripts") / "fleet.py"

# --- Step 2: the keeper's start (design D1, D11, D14) -----------------------------------------------------------------
#: The forge suite's support module, reused under the key the suite's conftest loads it under (else loaded by path
#: under that key, as the conftest loads it); its ``product_wrapper()`` is the product wrapper.
EPHEMERAL_PATH = ROOT / "test" / "forge" / "ephemeral.py"
EPHEMERAL_MODULE = "forge_ephemeral"
INTERPRETER_OPTION = "-X"
HOST_ROOT_OPTION = "--host-root"
KEEP_ARGUMENTS = ("keep",)
STATUS_ARGUMENTS = ("status", "--json")
HOST_ROOT_DIRECTORY = "host-root"
KEEPER_LOG = "keeper.log"

# --- The host root (design D4) and the project's fleet state (design D10) ---------------------------------------------
FLEET_HOST_DIRECTORY = Path("fleet") / "host"
STATUS_FILE = FLEET_HOST_DIRECTORY / "status.json"
HEARTBEAT_FILE = FLEET_HOST_DIRECTORY / "heartbeat.json"
#: The fleet state directory under the project's agent-state directory, and the two files the keeper keeps there.
PROJECT_STATE_DIRECTORY = "fleet"
ISSUES_FILE = "issues.json"
EVENTS_FILE = "events.jsonl"

# --- The status snapshot (design D15), the ``status --json`` object (design D14) and the event log (design D10) -------
FIELD_LAST_FORGE_PASS_AT = "last_forge_pass_at"
FIELD_LAST_TICK = "last_tick"
FIELD_OUTCOME = "outcome"
OUTCOME_HEALTHY = "healthy"
FIELD_MODE = "mode"
MODE_STOPPED = "stopped"
FIELD_IDLE = "idle"
FIELD_PROJECTS = "projects"
FIELD_DIRECTORY = "directory"
FIELD_OPEN_ISSUES = "open_issues"
FIELD_STATE = "state"
#: The states of a project the keeper served: its cache rebuilt, or read and current.
SERVED_STATES = ("rebuilt", "ok")
NO_OPEN_ISSUES = 0
KEY_KEEPER = "keeper"
KEY_STATUS = "status"
LIVENESS_RUNNING = "running"
FIELD_KIND = "kind"
KIND_REBUILT = "rebuilt"
EXPECTED_REBUILT_RECORDS = 1

# --- The bounds -------------------------------------------------------------------------------------------------------
#: Step 3: the first tick is due at the start and is a forge pass, its stages and so the wrapper's ``issue list``
#: bounded by the tick deadline ``hooklib.FLEET_TICK_DEADLINE_SECONDS`` (300 s, design D8); a failing first tick is
#: followed ``schedule.TICK_INTERVAL_SECONDS`` (60 s) later by a tick that rebuilds the missing cache again; one more
#: minute is the start-up's.
FORGE_PASS_TIMEOUT_SECONDS = 420
#: The pause between two readings of ``status.json``.
POLL_SECONDS = 0.5
#: Step 4: ``status`` reads three files and starts no process (design D14).
STATUS_TIMEOUT_SECONDS = 60
#: Step 5: the stop path joins a running tick for at most the tick's remaining deadline (300 s, design D14 step 9).
STOP_TIMEOUT_SECONDS = 360
#: The ``finally``'s wait for a killed keeper, and the bound of ``git ls-files``.
KILL_TIMEOUT_SECONDS = 60
GIT_TIMEOUT_SECONDS = 60
EXIT_OK = 0

# --- Text and the failure message -------------------------------------------------------------------------------------
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_END = "\n"
PROBLEM_BULLET = "- "
ABSENT_SHOWN = "(absent)"
NOT_RUN_SHOWN = "(not run)"
LOG_KILL_OUTLIVED = "the keeper %s outlived its kill by %s s"


@dataclass(frozen=True)
class CommandRun:
    """One bounded run of a command: whether it outlived its bound and was killed, its exit code (``None`` then), and
    its standard output and standard error, decoded."""

    timed_out: bool
    exit_code: Optional[int]
    stdout: str
    stderr: str

    def describe(self) -> List[str]:
        """The run as the failure message shows it: its end, then each stream."""
        return [
            f"exit code {self.exit_code}, killed at its bound: {self.timed_out}; standard output:",
            self.stdout,
            "standard error:",
            self.stderr,
        ]


def _decoded(*, data: Optional[bytes]) -> str:
    """Captured output as UTF-8 with replacement; ``None``, no output, as empty."""
    if data is None:
        return ""
    return data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)


def _run_command(*, argv: Sequence[str], cwd: Path, timeout: float) -> CommandRun:
    """Runs ``argv`` as a list, no shell, in ``cwd`` with the inherited environment, empty standard input, both outputs
    captured as bytes and ``timeout`` as bound. A run that outlives the bound is killed by ``subprocess.run``; its
    ``TimeoutExpired`` is caught and the output it carries is kept."""
    try:
        completed = subprocess.run(
            args=list(argv),
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as expired:
        return CommandRun(
            timed_out=True, exit_code=None, stdout=_decoded(data=expired.stdout), stderr=_decoded(data=expired.stderr)
        )
    return CommandRun(
        timed_out=False,
        exit_code=completed.returncode,
        stdout=_decoded(data=completed.stdout),
        stderr=_decoded(data=completed.stderr),
    )


def _is_loaded_from(*, module: ModuleType, path: Path) -> bool:
    """``module``'s ``__file__`` resolves to ``path``."""
    location = getattr(module, ATTRIBUTE_FILE, None)
    return location is not None and Path(str(location)).resolve() == path.resolve()


def _ephemeral() -> ModuleType:
    """The forge suite's ``test/forge/ephemeral.py``: the module ``sys.modules`` holds under ``forge_ephemeral`` while
    its ``__file__`` resolves to that file (the suite's conftest loads it there), else the file loaded by path under
    that key, registered before it runs and taken off again when it raises."""
    loaded = sys.modules.get(EPHEMERAL_MODULE)
    if loaded is not None and _is_loaded_from(module=loaded, path=EPHEMERAL_PATH):
        return loaded
    spec = importlib.util.spec_from_file_location(name=EPHEMERAL_MODULE, location=EPHEMERAL_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(
            f"The forge suite's support module {EPHEMERAL_PATH} cannot be loaded",
            name=EPHEMERAL_MODULE,
            path=str(EPHEMERAL_PATH),
        )
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[EPHEMERAL_MODULE] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(EPHEMERAL_MODULE, None)
        raise
    return module


def _test_marker() -> str:
    """Step 2's test marker: the product wrapper's ``TEST_MARKER_OPTION``, the wrapper the forge suite's
    ``product_wrapper`` loads."""
    return str(_ephemeral().product_wrapper().TEST_MARKER_OPTION)


def _precondition_problems(*, host_root: Path, state_dir: Path) -> List[str]:
    """Before the keeper starts, neither the host root nor the clone's fleet state directory exists."""
    return [f"{path} exists before the keeper starts" for path in (host_root, state_dir) if path.exists()]


def _install_keeper(*, checkout: Path, clone: Path) -> List[str]:
    """Step 1: the bytes of every file ``git ls-files`` lists in ``checkout`` for ``KEEPER_SOURCES`` written to its
    install path under ``clone``; a problem for a listing that fails, for a source that lists no file, and for a clone
    holding ``scripts/gitlab_wrapper.py`` afterwards."""
    listing = _run_command(
        argv=[GIT, *GIT_LS_FILES_ARGUMENTS, *KEEPER_SOURCES], cwd=checkout, timeout=GIT_TIMEOUT_SECONDS
    )
    if listing.timed_out or listing.exit_code != EXIT_OK:
        return [f"`{GIT} ls-files` of the keeper's sources in {checkout} failed: {LINE_END.join(listing.describe())}"]
    tracked = [path for path in listing.stdout.split(sep=NUL) if path]
    problems = [
        f"{checkout} tracks no file under {source}"
        for source in KEEPER_SOURCES
        if not any(path.startswith(source) for path in tracked)
    ]
    for path in tracked:
        target = clone / Path(path).relative_to(INSTALL_SOURCE_ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data=(checkout / path).read_bytes())
    if (clone / GITLAB_WRAPPER).exists():
        problems.append(f"the clone holds {GITLAB_WRAPPER}, which hooklib.project_wrapper prefers to the GitHub one")
    return problems


def _fleet_argv(*, marker: str, fleet: Path, host_root: Path, arguments: Sequence[str]) -> List[str]:
    """``fleet`` under this interpreter with the test marker, the host root and ``arguments``."""
    return [sys.executable, INTERPRETER_OPTION, marker, str(fleet), HOST_ROOT_OPTION, str(host_root), *arguments]


def _start_keeper(*, argv: Sequence[str], cwd: Path, log: IO[bytes]) -> subprocess.Popen[bytes]:
    """Step 2: ``argv`` started in ``cwd`` with empty standard input, both streams written to ``log``, in a process
    group of its own: ``CREATE_NEW_PROCESS_GROUP`` on Windows, so ``CTRL_BREAK_EVENT`` can reach it, and a new session
    elsewhere, whose group id is the keeper's pid."""
    if sys.platform == "win32":
        return subprocess.Popen(
            args=list(argv),
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        )
    return subprocess.Popen(
        args=list(argv),
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )


def _json_object(*, text: str) -> Optional[Dict[str, Any]]:
    """The JSON object ``text`` holds; ``None`` when it holds no JSON or another JSON value."""
    try:
        document = json.loads(s=text)
    except ValueError:
        return None
    return document if isinstance(document, dict) else None


def _read_json_object(*, path: Path) -> Optional[Dict[str, Any]]:
    """The JSON object the file ``path`` holds; ``None`` when it is absent, cannot be read at that moment (Windows
    refuses a read while ``os.replace`` puts the keeper's next snapshot in place) or holds no JSON object."""
    try:
        text = path.read_text(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    except OSError:
        return None
    return _json_object(text=text)


def _forge_pass_seen(*, status: Optional[Dict[str, Any]]) -> bool:
    """The snapshot ``status`` holds a ``last_forge_pass_at`` and a ``last_tick`` whose ``outcome`` is ``healthy``."""
    if status is None:
        return False
    forge_pass_at = status.get(FIELD_LAST_FORGE_PASS_AT)
    last_tick = status.get(FIELD_LAST_TICK)
    return (
        isinstance(forge_pass_at, str)
        and bool(forge_pass_at)
        and isinstance(last_tick, dict)
        and last_tick.get(FIELD_OUTCOME) == OUTCOME_HEALTHY
    )


def _pause(*, process: subprocess.Popen[bytes]) -> None:
    """One pause between two readings: the keeper waited for, at most ``POLL_SECONDS``, so its exit ends it at
    once."""
    try:
        process.wait(timeout=POLL_SECONDS)
    except subprocess.TimeoutExpired:
        return


def _forge_pass_problems(*, process: subprocess.Popen[bytes], status_path: Path) -> List[str]:
    """Step 3: ``status_path`` read until ``_forge_pass_seen``; a problem when the keeper ends first or
    ``FORGE_PASS_TIMEOUT_SECONDS`` pass."""
    deadline = time.monotonic() + FORGE_PASS_TIMEOUT_SECONDS
    awaited = f"a `{FIELD_LAST_FORGE_PASS_AT}` and a `{FIELD_LAST_TICK}` whose `{FIELD_OUTCOME}` is `{OUTCOME_HEALTHY}`"
    while not _forge_pass_seen(status=_read_json_object(path=status_path)):
        if process.poll() is not None:
            return [f"the keeper ended with exit code {process.returncode} before {status_path} held {awaited}"]
        if time.monotonic() >= deadline:
            return [f"{status_path} held no {awaited} within {FORGE_PASS_TIMEOUT_SECONDS} s of the keeper's start"]
        _pause(process=process)
    return []


def _project_problems(*, projects: Any, clone: Path) -> List[str]:
    """Step 4: the snapshot's ``projects`` is exactly one entry, the clone's resolved directory, with no open issue and
    a served state."""
    if not isinstance(projects, list) or len(projects) != 1 or not isinstance(projects[0], dict):
        return [f"`status --json` shows the projects {projects!r}, not exactly one entry"]
    entry = projects[0]
    expected = str(clone.resolve())
    problems = []
    if entry.get(FIELD_DIRECTORY) != expected:
        problems.append(f"the one project is {entry.get(FIELD_DIRECTORY)!r}, not the clone {expected!r}")
    if entry.get(FIELD_OPEN_ISSUES) != NO_OPEN_ISSUES:
        problems.append(f"the clone shows `{FIELD_OPEN_ISSUES}` {entry.get(FIELD_OPEN_ISSUES)!r}, not {NO_OPEN_ISSUES}")
    if entry.get(FIELD_STATE) not in SERVED_STATES:
        problems.append(f"the clone is in the state {entry.get(FIELD_STATE)!r}, not one of {SERVED_STATES}")
    return problems


def _report_problems(*, run: CommandRun, clone: Path) -> List[str]:
    """Step 4: ``status --json`` ended within its bound, exited 0 and printed one JSON object showing the keeper
    ``running`` and a snapshot that is ``idle`` and serves the clone alone."""
    if run.timed_out:
        return [f"`status --json` outlived its bound of {STATUS_TIMEOUT_SECONDS} s and was killed"]
    problems = [] if run.exit_code == EXIT_OK else [f"`status --json` exited {run.exit_code}, not {EXIT_OK}"]
    document = _json_object(text=run.stdout)
    if document is None:
        return problems + ["`status --json` printed no JSON object"]
    if document.get(KEY_KEEPER) != LIVENESS_RUNNING:
        problems.append(f"`status --json` shows the keeper {document.get(KEY_KEEPER)!r}, not {LIVENESS_RUNNING!r}")
    status = document.get(KEY_STATUS)
    if not isinstance(status, dict):
        return problems + [f"`status --json` shows the snapshot {status!r}, not an object"]
    if status.get(FIELD_IDLE) is not True:
        problems.append(f"`status --json` shows `{FIELD_IDLE}` {status.get(FIELD_IDLE)!r}, not true")
    return problems + _project_problems(projects=status.get(FIELD_PROJECTS), clone=clone)


def _rebuilt_count(*, text: str) -> int:
    """The records of the kind ``rebuilt`` among the lines of an event log, a line that is no JSON object skipped as
    design D10's reader skips it."""
    records = [_json_object(text=line) for line in text.splitlines() if line.strip()]
    return sum(1 for record in records if record is not None and record.get(FIELD_KIND) == KIND_REBUILT)


def _state_problems(*, state_dir: Path) -> List[str]:
    """Step 4: the clone's fleet state directory holds ``issues.json`` and an ``events.jsonl`` with exactly one record
    of the kind ``rebuilt``."""
    issues = state_dir / ISSUES_FILE
    events = state_dir / EVENTS_FILE
    problems = [] if issues.is_file() else [f"{issues} does not exist"]
    if not events.is_file():
        return problems + [f"{events} does not exist"]
    count = _rebuilt_count(text=events.read_text(encoding=TEXT_ENCODING, errors=DECODE_ERRORS))
    if count != EXPECTED_REBUILT_RECORDS:
        problems.append(f"{events} holds {count} records of the kind `{KIND_REBUILT}`, not {EXPECTED_REBUILT_RECORDS}")
    return problems


def _stop_signal() -> int:
    """Step 5's signal: ``CTRL_BREAK_EVENT`` on Windows, which reaches a ``CREATE_NEW_PROCESS_GROUP`` child, and
    SIGTERM elsewhere."""
    if sys.platform == "win32":
        return signal.CTRL_BREAK_EVENT
    return signal.SIGTERM


def _signalled_problems(*, process: subprocess.Popen[bytes]) -> List[str]:
    """Step 5: the running keeper sent its stop signal and waited for, at most ``STOP_TIMEOUT_SECONDS``."""
    process.send_signal(sig=_stop_signal())
    try:
        process.wait(timeout=STOP_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        return [f"the keeper did not end within {STOP_TIMEOUT_SECONDS} s of its stop signal"]
    return []


def _stop_problems(*, process: subprocess.Popen[bytes], host_root: Path) -> List[str]:
    """Step 5: the keeper still runs (so it ran through step 4), ends on its stop signal with exit code 0, and leaves
    ``status.json`` in ``mode: stopped`` and no heartbeat."""
    if process.poll() is None:
        problems = _signalled_problems(process=process)
    else:
        problems = [f"the keeper had ended with exit code {process.returncode} before it was stopped"]
    if process.returncode is not None and process.returncode != EXIT_OK:
        problems.append(f"the keeper exited {process.returncode}, not {EXIT_OK}")
    status_path = host_root / STATUS_FILE
    status = _read_json_object(path=status_path)
    mode = None if status is None else status.get(FIELD_MODE)
    if mode != MODE_STOPPED:
        problems.append(f"{status_path} shows the mode {mode!r}, not {MODE_STOPPED!r}")
    heartbeat = host_root / HEARTBEAT_FILE
    if heartbeat.exists():
        problems.append(f"the heartbeat {heartbeat} is left after the stop")
    return problems


def _kill(*, process: subprocess.Popen[bytes]) -> None:
    """The keeper killed: ``TerminateProcess`` on Windows, SIGKILL to its process group elsewhere, a group already gone
    left alone."""
    if sys.platform == "win32":
        process.kill()
        return
    try:
        os.killpg(process.pid, signal.SIGKILL)  # os.killpg takes the group id and the signal positionally
    except ProcessLookupError:
        return


def _kill_if_running(*, process: subprocess.Popen[bytes]) -> None:
    """The ``finally``: a keeper still running killed and waited for, at most ``KILL_TIMEOUT_SECONDS``."""
    if process.poll() is not None:
        return
    _kill(process=process)
    try:
        process.wait(timeout=KILL_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        logger.warning(LOG_KILL_OUTLIVED, process.pid, KILL_TIMEOUT_SECONDS)


def _shown_text(*, path: Path) -> str:
    """The text of the file ``path`` for the failure message: UTF-8 with replacement, ``(absent)`` without a file."""
    try:
        return path.read_text(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    except FileNotFoundError:
        return ABSENT_SHOWN
    except OSError as error:
        return f"(unreadable: {error})"


def _failure_message(
    *, problems: Sequence[str], log_path: Path, status_path: Path, status_run: Optional[CommandRun]
) -> str:
    """The one assertion's message: each problem, then the keeper's log, the last ``status.json`` and the
    ``status --json`` run."""
    return LINE_END.join(
        [
            "the keeper's end-to-end check found these problems:",
            *(PROBLEM_BULLET + problem for problem in problems),
            f"--- the keeper's log {log_path} ---",
            _shown_text(path=log_path),
            f"--- the last {status_path} ---",
            _shown_text(path=status_path),
            "--- `fleet.py status --json` ---",
            *([NOT_RUN_SHOWN] if status_run is None else status_run.describe()),
        ]
    )


def test_the_keeper_starts_ticks_reports_and_stops(installed_clone: Any) -> None:
    """AC-5.7 (design § Testing Strategy "End-to-end check", steps 1 to 5): the keeper installed in this scenario's
    clone starts, ticks a healthy forge pass over the clone's empty backlog, reports itself running and idle on the
    clone through ``status --json``, and stops cleanly on its stop signal; one assertion lists every problem."""
    clone = installed_clone.clone
    workspace = clone.parent
    host_root = workspace / HOST_ROOT_DIRECTORY
    status_path = host_root / STATUS_FILE
    state_dir = installed_clone.state_base / PROJECT_STATE_DIRECTORY
    log_path = workspace / KEEPER_LOG
    problems = _precondition_problems(host_root=host_root, state_dir=state_dir)
    problems.extend(_install_keeper(checkout=ROOT, clone=clone))
    marker = _test_marker()
    fleet = clone / FLEET_SCRIPT
    status_run: Optional[CommandRun] = None
    with log_path.open(mode="wb") as log:
        keeper = _start_keeper(
            argv=_fleet_argv(marker=marker, fleet=fleet, host_root=host_root, arguments=KEEP_ARGUMENTS),
            cwd=clone,
            log=log,
        )
        try:
            problems.extend(_forge_pass_problems(process=keeper, status_path=status_path))
            status_run = _run_command(
                argv=_fleet_argv(marker=marker, fleet=fleet, host_root=host_root, arguments=STATUS_ARGUMENTS),
                cwd=clone,
                timeout=STATUS_TIMEOUT_SECONDS,
            )
            problems.extend(_report_problems(run=status_run, clone=clone))
            problems.extend(_state_problems(state_dir=state_dir))
            problems.extend(_stop_problems(process=keeper, host_root=host_root))
        finally:
            _kill_if_running(process=keeper)
    assert not problems, _failure_message(
        problems=problems, log_path=log_path, status_path=status_path, status_run=status_run
    )
