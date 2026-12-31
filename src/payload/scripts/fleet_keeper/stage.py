"""The stage contract, the host conditions and what one tick hands its stages (issue #107, AC-2.5, AC-3.2, design D2,
D7, D9, D15).

A stage is a module of ``fleet_keeper.stages`` that the loop runs once per tick, in (``ORDER``, ``STAGE``) order.
``check_stage_module(module=...)`` is that package's module contract (design D2): ``STAGE`` a non-empty string, its
discovery key; ``CLASS`` one of ``STAGE_CLASSES``; ``ORDER`` an ``int`` (not a ``bool``); ``run`` callable, called
``run(tick=...)`` with the tick's ``TickContext``. It answers ``(STAGE,)`` and raises a ``KeeperError`` naming the
module and the member it misses, through the member checks of ``adapter`` (``KeeperError`` itself, as the adapter and
runtime checks raise it: ``errors`` names no subclass for a contract miss). ``callable_member`` is the check of a
callable member, which ``cli.check_command_module`` shares.

The stage classes and the conditions (design D9):

* ``observe`` (``CLASS_OBSERVE``) is never held; ``act`` is held in safe mode and after an earlier stage of the tick
  failed; ``admit`` is held then too, and while the host's STOP, DRAIN or PAUSE file exists (AC-2.5, AC-3.2).
* ``CONDITION_STOP``, ``CONDITION_DRAIN`` and ``CONDITION_PAUSE`` are the names of their files in ``fleet/host``
  (``paths.HostPaths.condition_file``, design D4), held while the file exists; ``CONDITION_SAFE_MODE`` is held while
  the keeper is in safe mode and has no file.
* ``runnable(stage_class=..., conditions=..., earlier_failure=...)`` answers that table as a ``bool``, ``conditions``
  any collection of the condition names held, read by membership only; a class outside ``STAGE_CLASSES`` raises
  ``KeeperError``.
* ``read_conditions(host_paths=...)`` answers the names of the condition files that exist, in ``FILE_CONDITIONS``
  order; a file whose existence cannot be told (``Path.exists`` raising ``OSError``) counts as existing, the side that
  holds admission. It reads, and never writes, those files (design D9); ``fleet.py status`` and the loop call it.

``TickContext`` (design D7) is what the loop hands each stage of one tick: ``keeper_id``, ``started_at`` (a
``hooklib.utc_stamp``), ``forge_pass``, ``conditions`` (the conditions held at the tick start), ``projects``,
``leg_exits`` (the exits drained into this tick), ``legs`` (the ``legs.LegTable``), ``adapter`` (the ``OsAdapter``, None
where none serves this platform), ``forges`` (the discovered ``fleet_keeper.forges``), ``runtimes`` (each
``WorkerRuntime`` by its ``CLIENT``), ``hooks`` (the ``installed_hooks.InstalledHooks``), ``host_paths``, ``expired``
(a ``threading.Event`` the loop sets at the deadline, design D8), and ``remaining()``, the seconds left before the
deadline, ``deadline_at`` less ``monotonic()``, never below zero, both readings of the loop's clock.

``projects`` maps each registered project's directory to its ``ProjectEntry``, in registry order (sorted by path): the
D4 ``registry.Project``, and what the project-state stage records of it this tick (design D10, D15): its ``cache``
(the ``state.IssueCache`` it loaded or rebuilt, None when it has none), its ``forge`` (the forge's name, None when
none serves it), its ``state`` (one of ``PROJECT_STATES``, None until the stage sets one) and its ``reason``. Later
stages read ``tick.projects[directory].cache``. Its ``update_check`` is what the framework-update stage records of it
this tick (issue #167, AC-5): None until that stage serves it, then an ``UpdateCheckOutcome`` of the step that ran
last (``check`` or ``file``), its ``exit_status`` (None when the step raised), its ``line`` and ``at``, the tick's
``started_at``. ``ProjectEntry.snapshot_entry()`` is the entry of the status snapshot's ``projects`` (design D15):
``directory``, ``available``, ``forge``, ``state``, ``open_issues`` and ``fleet_runs`` (the counts of the cache's issues
and runs, zero without a cache), ``reason`` and ``update_check`` (null, or the object of exactly ``step``,
``exit_status``, ``line`` and ``at``). Standard library only.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Collection, Dict, FrozenSet, Mapping, Optional, Tuple

from fleet_keeper.adapter import OsAdapter, owner_name, required_member, text_member
from fleet_keeper.discovery import Discovered
from fleet_keeper.errors import KeeperError
from fleet_keeper.installed_hooks import InstalledHooks
from fleet_keeper.legs import LegExit, LegTable
from fleet_keeper.paths import HostPaths
from fleet_keeper.registry import Project
from fleet_keeper.runtime import WorkerRuntime
from fleet_keeper.state import IssueCache

# --- The stage classes (design D9) ----------------------------------------------------------------------------------
CLASS_OBSERVE = "observe"
CLASS_ACT = "act"
CLASS_ADMIT = "admit"
STAGE_CLASSES: Tuple[str, ...] = (CLASS_OBSERVE, CLASS_ACT, CLASS_ADMIT)

# --- The host conditions (design D4, D9) ----------------------------------------------------------------------------
CONDITION_STOP = "STOP"
CONDITION_DRAIN = "DRAIN"
CONDITION_PAUSE = "PAUSE"
#: The conditions held while their file exists in ``fleet/host``, each the file's name.
FILE_CONDITIONS: Tuple[str, ...] = (CONDITION_STOP, CONDITION_DRAIN, CONDITION_PAUSE)
#: Held while the keeper is in safe mode; it has no file.
CONDITION_SAFE_MODE = "SAFE_MODE"
#: The conditions that hold each class beside an earlier failure of the tick.
HOLDING_CONDITIONS: Mapping[str, Tuple[str, ...]] = {
    CLASS_OBSERVE: (),
    CLASS_ACT: (CONDITION_SAFE_MODE,),
    CLASS_ADMIT: (CONDITION_SAFE_MODE, *FILE_CONDITIONS),
}
#: The classes an earlier failure of the tick holds.
FAILURE_HELD_CLASSES: Tuple[str, ...] = (CLASS_ACT, CLASS_ADMIT)

# --- D2's stage contract --------------------------------------------------------------------------------------------
MEMBER_STAGE = "STAGE"
MEMBER_CLASS = "CLASS"
MEMBER_ORDER = "ORDER"
MEMBER_RUN = "run"

# --- A project's entry of the tick and of the status snapshot (design D10, D15) -------------------------------------
PROJECT_STATE_OK = "ok"
PROJECT_STATE_REBUILT = "rebuilt"
PROJECT_STATE_UNAVAILABLE = "unavailable"
PROJECT_STATE_UNSUPPORTED = "unsupported"
PROJECT_STATE_ERROR = "error"
PROJECT_STATES: Tuple[str, ...] = (
    PROJECT_STATE_OK,
    PROJECT_STATE_REBUILT,
    PROJECT_STATE_UNAVAILABLE,
    PROJECT_STATE_UNSUPPORTED,
    PROJECT_STATE_ERROR,
)
FIELD_DIRECTORY = "directory"
FIELD_AVAILABLE = "available"
FIELD_FORGE = "forge"
FIELD_STATE = "state"
FIELD_OPEN_ISSUES = "open_issues"
FIELD_FLEET_RUNS = "fleet_runs"
FIELD_REASON = "reason"
#: A project's framework update outcome of the tick, and its members (issue #167, AC-5).
FIELD_UPDATE_CHECK = "update_check"
FIELD_STEP = "step"
FIELD_EXIT_STATUS = "exit_status"
FIELD_LINE = "line"
FIELD_AT = "at"
#: What ``remaining`` answers once the deadline has passed.
NO_TIME_LEFT = 0.0

# --- Messages -------------------------------------------------------------------------------------------------------
LIST_SEPARATOR = ", "
NOT_CALLABLE = "{owner}.{member} is not callable"
NOT_A_CLASS = f"{{owner}}.{MEMBER_CLASS} is no stage class of {LIST_SEPARATOR.join(STAGE_CLASSES)}"
NOT_AN_ORDER = f"{{owner}}.{MEMBER_ORDER} is no int"
UNKNOWN_CLASS = f"{{stage_class!r}} is no stage class of {LIST_SEPARATOR.join(STAGE_CLASSES)}"


def runnable(*, stage_class: str, conditions: Collection[str], earlier_failure: bool) -> bool:
    """Whether a stage of `stage_class` runs with `conditions` held and, by `earlier_failure`, an earlier stage of
    this tick failed: design D9's table. Raises ``KeeperError`` for a class outside ``STAGE_CLASSES``."""
    holding = HOLDING_CONDITIONS.get(stage_class)
    if holding is None:
        raise KeeperError(message=UNKNOWN_CLASS.format(stage_class=stage_class))
    if earlier_failure and stage_class in FAILURE_HELD_CLASSES:
        return False
    return not any(condition in conditions for condition in holding)


def condition_held(*, path: Path) -> bool:
    """The condition file `path` exists; one whose existence cannot be told counts as existing (design D9)."""
    try:
        return path.exists()
    except OSError:
        return True


def read_conditions(*, host_paths: HostPaths) -> Tuple[str, ...]:
    """The names of the condition files under the host root of `host_paths` that exist, in ``FILE_CONDITIONS`` order
    (design D9). Reads only."""
    return tuple(name for name in FILE_CONDITIONS if condition_held(path=host_paths.condition_file(name=name)))


def callable_member(*, module: ModuleType, member: str) -> Callable[..., Any]:
    """`module`'s `member`, a callable; raises ``KeeperError`` naming both when it is absent or not callable."""
    value = required_member(module=module, member=member)
    if not callable(value):
        raise KeeperError(message=NOT_CALLABLE.format(owner=owner_name(module=module), member=member))
    return value


def check_stage_module(*, module: ModuleType) -> Tuple[str, ...]:
    """D2's stage contract: `module`'s ``STAGE`` is a non-empty string, its ``CLASS`` one of ``STAGE_CLASSES``, its
    ``ORDER`` an ``int`` that is no ``bool`` and its ``run`` callable. Answers ``(STAGE,)``; raises ``KeeperError``
    naming the module and the member it misses."""
    owner = owner_name(module=module)
    stage = text_member(owner=owner, member=MEMBER_STAGE, value=required_member(module=module, member=MEMBER_STAGE))
    if required_member(module=module, member=MEMBER_CLASS) not in STAGE_CLASSES:
        raise KeeperError(message=NOT_A_CLASS.format(owner=owner))
    order = required_member(module=module, member=MEMBER_ORDER)
    if not isinstance(order, int) or isinstance(order, bool):
        raise KeeperError(message=NOT_AN_ORDER.format(owner=owner))
    callable_member(module=module, member=MEMBER_RUN)
    return (stage,)


@dataclass(frozen=True)
class UpdateCheckOutcome:
    """A project's framework update outcome of one tick (issue #167, AC-5): the step that ran last (``check`` or
    ``file``), its exit status (None when the step raised), its line and ``at``, the tick's ``started_at``."""

    step: str
    exit_status: Optional[int]
    line: str
    at: str

    def snapshot_entry(self) -> Dict[str, Any]:
        """The outcome as the snapshot entry's ``update_check``: exactly ``step``, ``exit_status``, ``line`` and
        ``at``."""
        return {FIELD_STEP: self.step, FIELD_EXIT_STATUS: self.exit_status, FIELD_LINE: self.line, FIELD_AT: self.at}


@dataclass(eq=False)
class ProjectEntry:
    """One registered project as a tick serves it (design D10, D15): the registry's ``Project`` and what the
    project-state stage records of it, its cache, its forge, its state and the reason of that state, and the outcome
    the framework-update stage records of it (issue #167)."""

    project: Project
    forge: Optional[str] = None
    cache: Optional[IssueCache] = None
    state: Optional[str] = None
    reason: str = ""
    update_check: Optional[UpdateCheckOutcome] = None

    @property
    def directory(self) -> Path:
        """The project's directory, as the registry records it."""
        return self.project.directory

    @property
    def available(self) -> bool:
        """Whether the project's directory is a checkout the keeper can serve (design D4)."""
        return self.project.available

    @property
    def open_issues(self) -> int:
        """The open issues of the project's cache; zero without one."""
        return 0 if self.cache is None else len(self.cache.issues)

    @property
    def fleet_runs(self) -> int:
        """The fleet runs of the project's cache; zero without one."""
        return 0 if self.cache is None else len(self.cache.runs)

    def snapshot_entry(self) -> Dict[str, Any]:
        """The project's entry of the status snapshot's ``projects`` (design D15)."""
        return {
            FIELD_DIRECTORY: str(self.directory),
            FIELD_AVAILABLE: self.available,
            FIELD_FORGE: self.forge,
            FIELD_STATE: self.state,
            FIELD_OPEN_ISSUES: self.open_issues,
            FIELD_FLEET_RUNS: self.fleet_runs,
            FIELD_REASON: self.reason,
            FIELD_UPDATE_CHECK: None if self.update_check is None else self.update_check.snapshot_entry(),
        }


@dataclass(frozen=True, eq=False)
class TickContext:
    """What the loop hands each stage of one tick (design D7); the module docstring names each field."""

    keeper_id: str
    started_at: str
    forge_pass: bool
    conditions: FrozenSet[str]
    projects: Mapping[Path, ProjectEntry]
    leg_exits: Tuple[LegExit, ...]
    legs: LegTable
    adapter: Optional[OsAdapter]
    forges: Discovered
    runtimes: Mapping[str, WorkerRuntime]
    hooks: InstalledHooks
    host_paths: HostPaths
    expired: threading.Event
    deadline_at: float
    monotonic: Callable[[], float]

    def remaining(self) -> float:
        """The seconds left before the tick's deadline, zero once it has passed (design D8)."""
        return max(NO_TIME_LEFT, self.deadline_at - self.monotonic())
