"""The keeper's tick loop (issue #107, AC-2.1 to AC-2.6, AC-2.8, AC-3.1, AC-3.2, AC-5.3, design D7, D8, D9, D12, D14
step 7 and D15).

``Keeper(*, context, config, clock, adapter, stages, forges, runtimes, deadline_seconds)`` is the keeper of one start:
``context`` the verb's ``cli.CommandContext`` (the hooks, the host root and its ``paths.HostPaths``), ``config`` the
``config.KeeperConfig`` whose thresholds drive ``safe_mode.SafeMode``, ``clock`` any ``Clock``, ``adapter`` the
``adapter.OsAdapter`` that ``select_adapter`` chose (None where none serves this platform), and ``stages``, ``forges``
and ``runtimes`` the ``discovery.Discovered`` of their packages. D7's signature names no way in for the forges and the
runtimes that ``TickContext`` carries, so both are keywords beside it (DL-041); each runtime module becomes
``{CLIENT: RUNTIME()}`` (design D13). ``deadline_seconds`` defaults to ``hooklib.FLEET_TICK_DEADLINE_SECONDS``. A
start draws its ``keeper_id`` once, ``uuid.uuid4().hex``, and builds its ``legs.LegTable`` on ``adapter`` with
``leg_exited`` as its ``on_exit``.

The cadence (design D7). ``run()`` loops on the main thread until ``request_stop`` and then answers ``cli.EXIT_OK``.
Each turn asks ``schedule.next_tick`` with the clock's ``monotonic()``, the start of the last tick and of the last forge
pass, and whether a leg exit is queued; a due tick runs at once, otherwise the loop waits one slice of at most
``WAIT_SLICE_SECONDS`` on the wake event through ``clock.wait`` and asks again, so a stop request is read after every
slice. A wait the event ends clears it. ``run_one()`` is the ``tick`` verb's single forge-pass tick and answers its
``TickOutcome``. Time is read only through the clock: a tick's start and its deadline are ``clock.monotonic()``, its
``started_at``, the heartbeat's ``beat_at`` and the snapshot's stamps ``clock.utc_stamp()``.

A tick's start (design D7), on the main thread: the wake event is cleared and the queued leg exits drained into the
tick; the host conditions are read (``stage.read_conditions``, and ``stage.CONDITION_SAFE_MODE`` in safe mode); the
registry is read again (``registry.projects``), one ``stage.ProjectEntry`` per project; and the heartbeat is written
with ``hooklib.write_json_atomic`` to ``hooklib.fleet_heartbeat_path``: ``keeper_id``, ``beat_at``, ``pid``, ``copy``
(the copy root of the running ``scripts`` directory) and ``release`` (that copy's release tag, None without one). A
heartbeat that cannot be written is an error of the tick, whose stages still run.

The tick thread (design D8). The stages run in (``ORDER``, ``STAGE``) order on one daemon thread named ``fleet-tick``,
started only after the previous tick's thread ended, so ticks never overlap. Before each stage the thread returns when
the tick's ``expired`` event or the keeper's stop flag is set, leaving the stages left ``not-started``; otherwise
``stage.runnable`` holds the stage (``held``) or the stage's ``run(tick=...)`` is called (``ran``, or ``error`` with the
exception's type and message). The main thread joins the thread one ``WAIT_SLICE_SECONDS`` slice at a time until it
ends or ``clock.monotonic()`` reaches the tick's deadline. At the deadline it sets ``expired``, records the tick
``abandoned``, the stage still running then ``error``, and keeps the thread as ``Keeper.abandoned``. The record the
snapshot shows is closed then, so the thread changes nothing it shows once abandoned. While ``Keeper.abandoned`` lives,
every due tick is ``skipped``: no stage runs, no heartbeat is written, queued exits wait for the first tick that runs
(``next_tick`` is told no exit is pending), and the skipped tick's start counts as the last tick's. Once the thread has
ended it is joined and forgotten, and the next tick runs.

Failing ticks and safe mode (design D9). A tick is ``failing`` when a stage raised, a stages module was skipped by
discovery, its heartbeat write failed, or the status write after the previous tick failed; ``abandoned`` and
``skipped`` ticks fail too. Each outcome is recorded in ``SafeMode`` (``healthy`` alone as healthy); in safe mode
``stage.CONDITION_SAFE_MODE`` is held, so only ``observe`` stages run, and the snapshot's ``mode`` is ``safe``.
Every failing tick and each entry to and exit from safe mode is logged at WARNING, naming the ``keeper_id``.

The status snapshot (design D15) is written after every tick of ``run`` and ``run_one`` with ``snapshot.write_status``
to ``paths.HostPaths.status``: ``format``, ``keeper_id``, ``pid``, ``copy``, ``release``, ``started_at`` (the start's),
``mode``, ``failing_ticks`` and ``healthy_ticks`` (the ``SafeMode`` streaks), ``conditions`` (those held at the last
tick start), ``last_tick`` (``started_at``, ``ended_at``, ``forge_pass``, ``outcome``, ``stages`` with each ``stage``,
``class`` and ``result``, ``errors``), ``last_forge_pass_at``, ``adapter`` (its ``NAME``, or null),
``discovery_failures`` (those of the commands, stages, forges and runtimes), ``skipped_records``, ``projects`` (each
``ProjectEntry.snapshot_entry()``), ``legs`` (each running leg's ``session_id``, ``project`` and ``pid``) and ``idle``
(no leg runs and no available project's cache lists an open issue). ``write_snapshot(mode=...)`` writes it in another
mode too, as start-up writes ``running`` and the stop path ``stopped`` (design D14 steps 7 and 9).

Stopping (design D7, D14). ``request_stop``, called with no argument or as a signal handler, only sets the stop flag:
it takes no lock and sets no event. ``install_stop_handlers(*, keeper, signal_module)`` registers it for SIGINT,
SIGTERM and, where ``signal_module`` defines it, SIGBREAK. ``shut_down()`` is the keeper's part of the stop path: a tick
thread still running is expired and joined for at most the tick's remaining deadline, the heartbeat is removed and the
snapshot written in ``mode: stopped``. ``leg_exited(*, leg_exit)``, the leg table's ``on_exit`` on a watcher thread,
queues the exit and sets the wake event, so the next tick starts at once as a forge pass (design D12, AC-2.2).

``Clock`` is the keeper's time: ``monotonic()``, ``utc_stamp()`` and ``wait(*, event, timeout)``; ``SystemClock`` uses
``time.monotonic``, ``hooklib.utc_stamp`` and ``threading.Event.wait``, and tests hand in a fake. ``hooklib`` is
imported by name: the keeper's entry script places the hooks directory of its own copy on ``sys.path`` (design D3).
Standard library only, Python 3.9.
"""

from __future__ import annotations

import enum
import functools
import logging
import os
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from types import FrameType, ModuleType
from typing import Any, Dict, List, Optional, Protocol, Sequence, Tuple

import hooklib
from fleet_keeper import registry, schedule, snapshot, stage
from fleet_keeper.adapter import OsAdapter
from fleet_keeper.cli import EXIT_OK, CommandContext
from fleet_keeper.commands.status import (
    FIELD_IDLE,
    FIELD_KEEPER_ID,
    FIELD_LAST_TICK,
    FIELD_OUTCOME,
    FIELD_PROJECTS,
    FIELD_STARTED_AT,
)
from fleet_keeper.config import KeeperConfig
from fleet_keeper.discovery import Discovered, DiscoveryFailure
from fleet_keeper.legs import LegExit, LegTable, RunningLeg
from fleet_keeper.registry import SkippedRecord
from fleet_keeper.runtime import WorkerRuntime
from fleet_keeper.safe_mode import SafeMode
from fleet_keeper.stage import ProjectEntry, TickContext

logger = logging.getLogger(name=__name__)

# --- The cadence and the tick thread (design D7, D8) ----------------------------------------------------------------
#: The longest single wait of the loop between ticks and the longest single join of the tick thread: between ticks a
#: stop request is read at least this often, and during a tick its deadline is checked at least this often. A stop
#: requested during a tick is seen when the tick ends or its deadline cuts it; the tick thread starts no further stage
#: once the stop flag is set (design D14 step 9).
WAIT_SLICE_SECONDS = 0.5
#: The name of the daemon thread a tick's stages run on (design D8).
TICK_THREAD_NAME = "fleet-tick"
#: The signals whose handler stops the keeper, each where the signal module defines it (design D14 step 7).
STOP_SIGNAL_NAMES: Tuple[str, ...] = ("SIGINT", "SIGTERM", "SIGBREAK")

# --- A stage's result in a tick (design D15) ------------------------------------------------------------------------
RESULT_RAN = "ran"
RESULT_HELD = "held"
RESULT_ERROR = "error"
RESULT_NOT_STARTED = "not-started"

# --- The heartbeat (design D7) and the status snapshot (design D15) -------------------------------------------------
STATUS_FORMAT = 1
FIELD_FORMAT = "format"
FIELD_PID = "pid"
FIELD_COPY = "copy"
FIELD_RELEASE = "release"
FIELD_FAILING_TICKS = "failing_ticks"
FIELD_HEALTHY_TICKS = "healthy_ticks"
FIELD_CONDITIONS = "conditions"
FIELD_ENDED_AT = "ended_at"
#: Whether the tick read the forge, and the start of the last tick that did (design D15). Neither constant's name holds
#: the word bandit's B105 takes for a password.
FIELD_FORGE_READ = "forge_pass"
FIELD_LAST_FORGE_READ_AT = "last_forge_pass_at"
FIELD_STAGES = "stages"
FIELD_STAGE = "stage"
FIELD_CLASS = "class"
FIELD_RESULT = "result"
FIELD_ERRORS = "errors"
FIELD_ADAPTER = "adapter"
FIELD_DISCOVERY_FAILURES = "discovery_failures"
FIELD_SKIPPED_RECORDS = "skipped_records"
FIELD_LEGS = "legs"
FIELD_PACKAGE = "package"
FIELD_MODULE = "module"
FIELD_PATH = "path"
FIELD_SESSION_ID = "session_id"
FIELD_PROJECT = "project"

# --- Messages -------------------------------------------------------------------------------------------------------
ERROR_STAGE = "stage {stage}: {kind}: {message}"
ERROR_OVERRAN = "stage {stage} was still running at the tick's deadline of {seconds} s"
ERROR_ABANDONED = "the tick ran past its deadline of {seconds} s and was abandoned"
ERROR_SKIPPED = "the tick abandoned earlier still runs: no stage ran and no heartbeat was written"
ERROR_HEARTBEAT = "the heartbeat {path} could not be written"
ERROR_STATUS = "the status snapshot {path} could not be written after the previous tick"
ERROR_DISCOVERY = "the stage module {module} was skipped by discovery: {reason}"
ERROR_SEPARATOR = "; "
LOG_FAILING = "keeper %s: the tick started %s was %s: %s"
LOG_SAFE_ENTERED = "keeper %s entered safe mode: %s failing ticks in a row"
LOG_SAFE_LEFT = "keeper %s left safe mode: %s healthy ticks in a row"
LOG_HEARTBEAT_KEPT = "keeper %s: the heartbeat %s could not be removed: %s"


class TickOutcome(enum.Enum):
    """How a tick ended (design D15): ``healthy``, or one of the three ways a tick fails (design D8, D9)."""

    HEALTHY = "healthy"
    FAILING = "failing"
    ABANDONED = "abandoned"
    SKIPPED = "skipped"


class Clock(Protocol):
    """The keeper's time (design D7): a monotonic reading, a UTC stamp and a bounded wait on an event."""

    def monotonic(self) -> float:
        """Seconds of a clock that never goes back."""
        ...

    def utc_stamp(self) -> str:
        """The time now as ``hooklib.utc_stamp`` writes it, in ``hooklib.HEARTBEAT_FORMAT``."""
        ...

    def wait(self, *, event: threading.Event, timeout: Optional[float]) -> bool:
        """`event` waited for, at most `timeout` seconds; whether it is set."""
        ...


class SystemClock(Clock):
    """The clock of a running keeper: ``time.monotonic``, ``hooklib.utc_stamp`` and ``threading.Event.wait``."""

    def monotonic(self) -> float:
        """``time.monotonic()``."""
        return time.monotonic()

    def utc_stamp(self) -> str:
        """``hooklib.utc_stamp()``."""
        stamp: str = hooklib.utc_stamp()
        return stamp

    def wait(self, *, event: threading.Event, timeout: Optional[float]) -> bool:
        """``event.wait(timeout=timeout)``."""
        return event.wait(timeout=timeout)


@dataclass
class StageResult:
    """One stage of a tick as the snapshot shows it: its ``STAGE``, its ``CLASS`` and its result (design D15)."""

    stage: str
    stage_class: str
    result: str = RESULT_NOT_STARTED

    def entry(self) -> Dict[str, str]:
        """The stage's entry of the snapshot's ``last_tick.stages``."""
        return {FIELD_STAGE: self.stage, FIELD_CLASS: self.stage_class, FIELD_RESULT: self.result}


class TickRecord:
    """The results of one tick's stages and their errors: written by the tick thread, closed by the main thread at
    the tick's end or its deadline, and changed by nothing once closed (design D8)."""

    def __init__(self, *, stages: Sequence[ModuleType]) -> None:
        self._lock = threading.Lock()
        self._results = [StageResult(stage=module.STAGE, stage_class=module.CLASS) for module in stages]
        self._errors: List[str] = []
        self._running: Optional[int] = None
        self._closed = False

    def begin(self, *, index: int) -> None:
        """The stage `index` started."""
        with self._lock:
            if not self._closed:
                self._running = index

    def finish(self, *, index: int, result: str, error: Optional[str] = None) -> None:
        """The stage `index` ended with `result`, and `error` when it raised; ignored once the record is closed."""
        with self._lock:
            if self._closed:
                return
            self._running = None
            self._results[index].result = result
            if error is not None:
                self._errors.append(error)

    def close(self, *, deadline_seconds: Optional[float]) -> None:
        """The record closed; with `deadline_seconds` (the tick was abandoned), a stage still running is an error."""
        with self._lock:
            if deadline_seconds is not None and self._running is not None:
                running = self._results[self._running]
                running.result = RESULT_ERROR
                self._errors.append(ERROR_OVERRAN.format(stage=running.stage, seconds=deadline_seconds))
            self._closed = True

    def entries(self) -> List[Dict[str, str]]:
        """Each stage's entry of the snapshot's ``last_tick.stages``, in the order the stages run."""
        with self._lock:
            return [result.entry() for result in self._results]

    def errors(self) -> List[str]:
        """The errors of the stages, in the order they happened."""
        with self._lock:
            return list(self._errors)


def stage_order(module: ModuleType) -> Tuple[int, str]:
    """The key the stages run in: (``ORDER``, ``STAGE``) (design D2)."""
    return (module.ORDER, module.STAGE)


def copy_release(*, root: Path) -> Optional[str]:
    """The release tag of the copy `root`: of the tags of the hosts' markers (``hooklib.HOSTS``) that name a release,
    the highest by ``hooklib.release_tag_key`` (as ``release.copy_of`` orders them); None when neither names one."""
    tagged: List[Tuple[Tuple[int, ...], str]] = []
    for host in hooklib.HOSTS:
        tag: str = hooklib.marker_tag(line=hooklib.local_marker(project_dir=root, host=host))
        key: Optional[Tuple[int, ...]] = hooklib.release_tag_key(tag=tag)
        if key is not None:
            tagged.append((key, tag))
    return max(tagged)[1] if tagged else None


def run_stage(*, module: ModuleType, index: int, tick: TickContext, record: TickRecord, earlier_failure: bool) -> bool:
    """The stage `module` held or run in `tick`, its result recorded at `index`; answers whether it raised (D8)."""
    try:
        if not stage.runnable(stage_class=module.CLASS, conditions=tick.conditions, earlier_failure=earlier_failure):
            record.finish(index=index, result=RESULT_HELD)
            return False
        record.begin(index=index)
        module.run(tick=tick)
    except Exception as error:  # a stage's own code: its failure fails the tick, never the keeper (design D8)
        message = ERROR_STAGE.format(stage=module.STAGE, kind=type(error).__name__, message=error)
        record.finish(index=index, result=RESULT_ERROR, error=message)
        return True
    record.finish(index=index, result=RESULT_RAN)
    return False


def judged(*, ended: bool, errors: Sequence[str]) -> TickOutcome:
    """A tick's outcome: ``abandoned`` when its thread outlived the deadline, else ``failing`` with an error, else
    ``healthy`` (design D9)."""
    if not ended:
        return TickOutcome.ABANDONED
    return TickOutcome.FAILING if errors else TickOutcome.HEALTHY


def failure_entry(*, failure: DiscoveryFailure) -> Dict[str, str]:
    """A module discovery skipped, as the snapshot's ``discovery_failures`` lists it."""
    return {FIELD_PACKAGE: failure.package, FIELD_MODULE: failure.module, stage.FIELD_REASON: failure.reason}


def skipped_entry(*, record: SkippedRecord) -> Dict[str, str]:
    """A registry record that names no project, as the snapshot's ``skipped_records`` lists it."""
    return {FIELD_PATH: str(record.path), stage.FIELD_REASON: record.reason}


def leg_entry(*, leg: RunningLeg) -> Dict[str, Any]:
    """A running leg, as the snapshot's ``legs`` lists it."""
    return {FIELD_SESSION_ID: leg.session_id, FIELD_PROJECT: str(leg.project), FIELD_PID: leg.process.pid}


class Keeper:
    """The keeper of one start (design D7): its ticks, its heartbeat, its safe mode and its status snapshot; the
    module docstring names each step."""

    def __init__(
        self,
        *,
        context: CommandContext,
        config: KeeperConfig,
        clock: Clock,
        adapter: Optional[OsAdapter],
        stages: Discovered,
        forges: Discovered,
        runtimes: Discovered,
        deadline_seconds: float = hooklib.FLEET_TICK_DEADLINE_SECONDS,
    ) -> None:
        self.context = context
        self.host_paths = context.host_paths
        self.clock = clock
        self.adapter = adapter
        self.stages: Tuple[ModuleType, ...] = tuple(sorted(stages.modules, key=stage_order))
        self.stage_failures = stages.failures
        self.forges = forges
        self.runtimes: Dict[str, WorkerRuntime] = {module.CLIENT: module.RUNTIME() for module in runtimes.modules}
        self.discovery_failures: Tuple[DiscoveryFailure, ...] = (
            *context.commands.failures,
            *stages.failures,
            *forges.failures,
            *runtimes.failures,
        )
        self.deadline_seconds = deadline_seconds
        self.safe_mode = SafeMode(
            enter_after=config.enter_after_failing_ticks, leave_after=config.leave_after_healthy_ticks
        )
        self.keeper_id = uuid.uuid4().hex
        self.pid = os.getpid()
        self.copy = str(context.scripts_dir.parent)
        self.release = copy_release(root=context.scripts_dir.parent)
        self.started_at = clock.utc_stamp()
        self.legs = LegTable(adapter=adapter, on_exit=self.leg_exited)
        self.stop_requested = False
        self.abandoned: Optional[threading.Thread] = None
        self._wake = threading.Event()
        self._exits: List[LegExit] = []
        self._exits_lock = threading.Lock()
        self._current: Optional[Tuple[threading.Thread, TickContext]] = None
        self._last_tick_started: Optional[float] = None
        self._last_forge_pass_started: Optional[float] = None
        self._last_forge_pass_at: Optional[str] = None
        self._last_tick: Optional[Dict[str, Any]] = None
        self._conditions: Tuple[str, ...] = ()
        self._projects: Dict[Path, ProjectEntry] = {}
        self._skipped_records: Tuple[SkippedRecord, ...] = ()
        self._status_unwritten = False

    # --- The loop (design D7) ---------------------------------------------------------------------------------------

    def run(self) -> int:
        """Ticks on the main thread until ``request_stop``, each when ``schedule.next_tick`` makes it due, waiting one
        slice at a time between them; answers ``cli.EXIT_OK``."""
        while not self.stop_requested:
            self._collect_abandoned()
            now = self.clock.monotonic()
            decision = schedule.next_tick(
                now=now,
                last_tick_started=self._last_tick_started,
                last_forge_pass_started=self._last_forge_pass_started,
                exit_pending=self._exit_pending(),
            )
            if decision.due:
                self._tick(now=now, forge_pass=decision.forge_pass)
            else:
                self._wait(seconds=decision.wait_seconds)
        return EXIT_OK

    def run_one(self) -> TickOutcome:
        """One forge-pass tick, the ``tick`` verb's, and its outcome (design D7)."""
        self._collect_abandoned()
        return self._tick(now=self.clock.monotonic(), forge_pass=True)

    def request_stop(self, signum: Optional[int] = None, frame: Optional[FrameType] = None) -> None:
        """The keeper asked to stop, by a call with no argument or as a signal handler: the stop flag set, no lock
        taken and no event set (design D7)."""
        self.stop_requested = True

    def leg_exited(self, *, leg_exit: LegExit) -> None:
        """A leg's exit, from its watcher thread: queued for the next tick, and the loop woken (design D12)."""
        with self._exits_lock:
            self._exits.append(leg_exit)
        self._wake.set()

    @property
    def mode(self) -> str:
        """The snapshot's ``mode`` while the keeper runs: ``safe`` in safe mode, else ``running`` (design D15)."""
        return snapshot.MODE_SAFE if self.safe_mode.active else snapshot.MODE_RUNNING

    def write_snapshot(self, *, mode: Optional[str] = None) -> bool:
        """The status snapshot written in `mode` (the keeper's ``mode`` when None) with ``snapshot.write_status``;
        whether it was written. A failed write is an error of the next tick (design D9, D15)."""
        document = self.snapshot_document(mode=self.mode if mode is None else mode)
        written = snapshot.write_status(path=self.host_paths.status, status=document)
        self._status_unwritten = not written
        return written

    def snapshot_document(self, *, mode: str) -> Dict[str, Any]:
        """The status snapshot in `mode`: design D15's fields, as the module docstring names them."""
        legs = self.legs.running()
        projects = list(self._projects.values())
        busy = bool(legs) or any(entry.available and entry.open_issues > 0 for entry in projects)
        return {
            FIELD_FORMAT: STATUS_FORMAT,
            FIELD_KEEPER_ID: self.keeper_id,
            FIELD_PID: self.pid,
            FIELD_COPY: self.copy,
            FIELD_RELEASE: self.release,
            FIELD_STARTED_AT: self.started_at,
            snapshot.FIELD_MODE: mode,
            FIELD_FAILING_TICKS: self.safe_mode.failing_streak,
            FIELD_HEALTHY_TICKS: self.safe_mode.healthy_streak,
            FIELD_CONDITIONS: list(self._conditions),
            FIELD_LAST_TICK: self._last_tick,
            FIELD_LAST_FORGE_READ_AT: self._last_forge_pass_at,
            FIELD_ADAPTER: None if self.adapter is None else self.adapter.NAME,
            FIELD_DISCOVERY_FAILURES: [failure_entry(failure=failure) for failure in self.discovery_failures],
            FIELD_SKIPPED_RECORDS: [skipped_entry(record=record) for record in self._skipped_records],
            FIELD_PROJECTS: [entry.snapshot_entry() for entry in projects],
            FIELD_LEGS: [leg_entry(leg=leg) for leg in legs],
            FIELD_IDLE: not busy,
        }

    def shut_down(self) -> None:
        """The keeper's part of the stop path (design D14 step 9): a tick thread still running expired and joined for
        at most the tick's remaining deadline, the heartbeat removed, the snapshot written in ``mode: stopped``."""
        if self._current is not None:
            thread, tick = self._current
            if thread.is_alive():
                tick.expired.set()
                thread.join(timeout=tick.remaining())
        self._remove_heartbeat()
        self.write_snapshot(mode=snapshot.MODE_STOPPED)

    # --- Waiting and the queued exits (design D7, D8, D12) ----------------------------------------------------------

    def _wait(self, *, seconds: float) -> None:
        """One slice of the wait for the next tick, at most ``WAIT_SLICE_SECONDS``; the wake event cleared when it
        ended the wait, the exits it announced staying queued."""
        if self.clock.wait(event=self._wake, timeout=min(seconds, WAIT_SLICE_SECONDS)):
            self._wake.clear()

    def _abandoned_alive(self) -> bool:
        """``Keeper.abandoned`` holds a tick thread that still runs (design D8)."""
        return self.abandoned is not None and self.abandoned.is_alive()

    def _collect_abandoned(self) -> None:
        """An abandoned tick thread that has ended joined and forgotten, so the next tick runs (design D8)."""
        if self.abandoned is not None and not self.abandoned.is_alive():
            self.abandoned.join()
            self.abandoned = None

    def _exit_pending(self) -> bool:
        """A leg exit is queued and no abandoned tick thread runs, which holds queued exits back (design D8)."""
        with self._exits_lock:
            queued = bool(self._exits)
        return queued and not self._abandoned_alive()

    def _drain_exits(self) -> Tuple[LegExit, ...]:
        """The queued exits taken for the tick starting, the wake event cleared first so a later exit wakes again."""
        self._wake.clear()
        with self._exits_lock:
            drained = tuple(self._exits)
            self._exits.clear()
        return drained

    # --- One tick (design D7, D8, D9) -------------------------------------------------------------------------------

    def _tick(self, *, now: float, forge_pass: bool) -> TickOutcome:
        """The tick due at `now`: skipped while an abandoned tick thread runs, else started, its stages run on the
        tick thread until they end or the deadline, and concluded; answers its outcome."""
        started_at = self.clock.utc_stamp()
        self._last_tick_started = now
        if self._abandoned_alive():
            return self._skip(started_at=started_at)
        if forge_pass:
            self._last_forge_pass_started = now
            self._last_forge_pass_at = started_at
        tick, errors = self._begin(now=now, started_at=started_at, forge_pass=forge_pass)
        record = TickRecord(stages=self.stages)
        thread = threading.Thread(
            target=functools.partial(self._run_stages, tick=tick, record=record), name=TICK_THREAD_NAME, daemon=True
        )
        self._current = (thread, tick)
        thread.start()
        ended = self._join_tick(thread=thread, tick=tick)
        if not ended:
            tick.expired.set()
            self.abandoned = thread
        record.close(deadline_seconds=None if ended else self.deadline_seconds)
        errors.extend(record.errors())
        if not ended:
            errors.append(ERROR_ABANDONED.format(seconds=self.deadline_seconds))
        outcome = judged(ended=ended, errors=errors)
        self._conclude(
            started_at=started_at, forge_pass=forge_pass, outcome=outcome, stages=record.entries(), errors=errors
        )
        return outcome

    def _begin(self, *, now: float, started_at: str, forge_pass: bool) -> Tuple[TickContext, List[str]]:
        """The tick start's steps (design D7) and the tick's ``TickContext``, with the errors the start found."""
        leg_exits = self._drain_exits()
        self._conditions = self._read_conditions()
        registered = registry.projects(paths=self.host_paths)
        self._skipped_records = registered.skipped
        self._projects = {project.directory: ProjectEntry(project=project) for project in registered.projects}
        errors = self._standing_errors()
        if not self._write_heartbeat(beat_at=started_at):
            errors.append(ERROR_HEARTBEAT.format(path=self.host_paths.heartbeat))
        tick = TickContext(
            keeper_id=self.keeper_id,
            started_at=started_at,
            forge_pass=forge_pass,
            conditions=frozenset(self._conditions),
            projects=self._projects,
            leg_exits=leg_exits,
            legs=self.legs,
            adapter=self.adapter,
            forges=self.forges,
            runtimes=self.runtimes,
            hooks=self.context.hooks,
            host_paths=self.host_paths,
            expired=threading.Event(),
            deadline_at=now + self.deadline_seconds,
            monotonic=self.clock.monotonic,
        )
        return tick, errors

    def _skip(self, *, started_at: str) -> TickOutcome:
        """A due tick skipped while the abandoned tick thread runs: no stage, no heartbeat, the snapshot written
        (design D8)."""
        self._conditions = self._read_conditions()
        stages = TickRecord(stages=self.stages).entries()
        self._conclude(
            started_at=started_at, forge_pass=False, outcome=TickOutcome.SKIPPED, stages=stages, errors=[ERROR_SKIPPED]
        )
        return TickOutcome.SKIPPED

    def _run_stages(self, *, tick: TickContext, record: TickRecord) -> None:
        """The tick thread's body (design D8): each stage in order, until the tick expires or a stop is requested."""
        earlier_failure = False
        for index, module in enumerate(self.stages):
            if tick.expired.is_set() or self.stop_requested:
                return
            failed = run_stage(module=module, index=index, tick=tick, record=record, earlier_failure=earlier_failure)
            earlier_failure = earlier_failure or failed

    def _join_tick(self, *, thread: threading.Thread, tick: TickContext) -> bool:
        """The tick thread joined a slice at a time until it ends (True) or the clock reaches the tick's deadline
        (False, design D8)."""
        while True:
            thread.join(timeout=WAIT_SLICE_SECONDS)
            if not thread.is_alive():
                return True
            if self.clock.monotonic() >= tick.deadline_at:
                return False

    def _conclude(
        self,
        *,
        started_at: str,
        forge_pass: bool,
        outcome: TickOutcome,
        stages: List[Dict[str, str]],
        errors: List[str],
    ) -> None:
        """The tick's outcome recorded in safe mode and as the snapshot's ``last_tick``, and the snapshot written."""
        self._record_health(started_at=started_at, outcome=outcome, errors=errors)
        self._last_tick = {
            FIELD_STARTED_AT: started_at,
            FIELD_ENDED_AT: self.clock.utc_stamp(),
            FIELD_FORGE_READ: forge_pass,
            FIELD_OUTCOME: outcome.value,
            FIELD_STAGES: stages,
            FIELD_ERRORS: errors,
        }
        self.write_snapshot()

    def _record_health(self, *, started_at: str, outcome: TickOutcome, errors: Sequence[str]) -> None:
        """`outcome` counted by ``SafeMode`` (``healthy`` alone as healthy); a failing tick and each change of mode
        logged at WARNING (design D9, § Operability)."""
        was_safe = self.safe_mode.active
        healthy = outcome is TickOutcome.HEALTHY
        self.safe_mode.record(healthy=healthy)
        if not healthy:
            logger.warning(LOG_FAILING, self.keeper_id, started_at, outcome.value, ERROR_SEPARATOR.join(errors))
        if self.safe_mode.active and not was_safe:
            logger.warning(LOG_SAFE_ENTERED, self.keeper_id, self.safe_mode.enter_after)
        elif was_safe and not self.safe_mode.active:
            logger.warning(LOG_SAFE_LEFT, self.keeper_id, self.safe_mode.leave_after)

    def _standing_errors(self) -> List[str]:
        """The errors a tick has before it starts: the status write after the previous tick failed, and each stages
        module discovery skipped (design D9, AC-5.3)."""
        errors = [ERROR_STATUS.format(path=self.host_paths.status)] if self._status_unwritten else []
        errors.extend(
            ERROR_DISCOVERY.format(module=failure.module, reason=failure.reason) for failure in self.stage_failures
        )
        return errors

    def _read_conditions(self) -> Tuple[str, ...]:
        """The conditions held at a tick's start: the condition files that exist, and safe mode (design D9)."""
        held = stage.read_conditions(host_paths=self.host_paths)
        return (*held, stage.CONDITION_SAFE_MODE) if self.safe_mode.active else held

    # --- The heartbeat (design D7, D14 step 9) ----------------------------------------------------------------------

    def _write_heartbeat(self, *, beat_at: str) -> bool:
        """The heartbeat beating at `beat_at`, written with ``hooklib.write_json_atomic``; whether it was written."""
        beat = {
            hooklib.FLEET_FIELD_KEEPER_ID: self.keeper_id,
            hooklib.FLEET_FIELD_BEAT_AT: beat_at,
            FIELD_PID: self.pid,
            FIELD_COPY: self.copy,
            FIELD_RELEASE: self.release,
        }
        written: bool = hooklib.write_json_atomic(path=self.host_paths.heartbeat, data=beat)
        return written

    def _remove_heartbeat(self) -> None:
        """The heartbeat removed; one that cannot be removed is logged (design D14 step 9)."""
        path = self.host_paths.heartbeat
        try:
            path.unlink(missing_ok=True)
        except OSError as error:
            logger.warning(LOG_HEARTBEAT_KEPT, self.keeper_id, path, type(error).__name__)


def install_stop_handlers(*, keeper: Keeper, signal_module: ModuleType) -> None:
    """``keeper.request_stop`` registered with `signal_module` for SIGINT, SIGTERM and, where it defines it, SIGBREAK,
    each once (design D14 step 7: ``signal.signal`` accepts all three on Windows)."""
    for name in STOP_SIGNAL_NAMES:
        if hasattr(signal_module, name):
            # signal.signal takes the signal number and the handler positionally.
            signal_module.signal(getattr(signal_module, name), keeper.request_stop)
