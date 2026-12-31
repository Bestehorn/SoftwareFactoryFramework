"""The project-state stage: each registered project's issue cache, event log and fleet runs (issue #107, AC-4.1 to
AC-4.4, design D10, D15).

``STAGE`` is ``project-state``, ``CLASS`` ``observe`` and ``ORDER`` the lowest, so the stage runs first in every tick,
safe mode included, and the stages after it read ``tick.projects[directory].cache``. ``run(tick=...)`` serves each
entry of ``tick.projects`` in its order and records what it found in that ``stage.ProjectEntry``: its ``forge``, its
``cache``, its ``state`` (one of ``stage.PROJECT_STATES``, design D15) and the ``reason`` of that state.

* An unavailable project (``ProjectEntry.available`` false: no directory, or no ``.git`` in it) is ``unavailable``; an
  available one for which ``forge.select_forge`` finds no client among ``tick.forges`` is ``unsupported``. Neither
  gets a forge call or a file, and neither fails the tick (AC-4.4).
* Every other project is served, its ``forge`` the client's ``FORGE``, by D10's steps:

  1. its fleet state directory is ``paths.project_state_dir`` of its framework root, holding ``issues.json``
     (``state.CACHE_FILENAME``) and ``events.jsonl`` (``state.EVENTS_FILENAME``);
  2. its fleet runs are ``state.fleet_runs`` of ``hooklib.agent_state_dir`` of its framework root, read through the
     one ``hooklib.StateCache`` of the tick;
  3. the cause of a rebuild is the first of ``state.REBUILD_CAUSES`` that applies: ``issues.json`` absent
     (``CacheMissingError``) or no cache (``CacheUnreadableError``), ``events.jsonl`` absent, or ``events.jsonl`` not
     opened for reading by ``Path.open``. Each is decided on every tick, forge pass or not;
  4. on a rebuild or a forge pass the issues are the client's ``open_issues(project=<directory>,
     timeout=tick.remaining())``, sorted as the cache holds them, and ``read_at`` is the tick's ``started_at``;
     otherwise both are the loaded cache's;
  5. the new ``state.IssueCache`` is written with ``state.write_cache`` only when it differs from the loaded one;
  6. a rebuild appends ``state.rebuilt_event`` (``at`` the tick's ``started_at``, the tick's ``keeper_id``, the cause)
     to ``events.jsonl`` with ``state.append_event``; when ``events.jsonl`` could not be opened for reading, the log is
     replaced by one holding that record alone (``replace=True``), so the cause clears in one tick.

  The project is then ``rebuilt``, its ``reason`` the cause, or ``ok``; its ``cache`` is the new cache.
* A project whose service raises is ``error``, its ``reason`` the exception's type and message, and keeps the cache it
  loaded, None when it loaded none. The other projects are still served; then the stage raises one ``StageError``
  naming each project that failed, its ``details`` one line per project (design D10).

The stage reads time only from the tick, which reads the keeper's clock: ``started_at`` and ``remaining()``. Its one
tracker call is the client's ``open_issues``; it starts no process of its own and writes only ``issues.json`` and
``events.jsonl`` of a served project, never a run file, a leg record or a label (AC-4.2). ``hooklib`` is imported by
name: the keeper's entry script places the hooks directory of its own copy on ``sys.path`` before it imports this
package (design D3). Standard library only.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Collection, List, Optional, Sequence, Tuple

import hooklib
from fleet_keeper import state
from fleet_keeper.discovery import exception_reason
from fleet_keeper.errors import CacheMissingError, CacheUnreadableError, StageError
from fleet_keeper.forge import ForgeClient, IssueRecord, select_forge
from fleet_keeper.paths import project_state_dir
from fleet_keeper.stage import (
    CLASS_OBSERVE,
    PROJECT_STATE_ERROR,
    PROJECT_STATE_OK,
    PROJECT_STATE_REBUILT,
    PROJECT_STATE_UNAVAILABLE,
    PROJECT_STATE_UNSUPPORTED,
    ProjectEntry,
    TickContext,
)
from fleet_keeper.state import IssueCache

# --- D2's stage contract (design D10) -------------------------------------------------------------------------------
STAGE = "project-state"
CLASS = CLASS_OBSERVE
#: The lowest order: the stage runs first in every tick, so the stages after it read what it recorded.
ORDER = 0

#: The mode ``Path.open`` opens the event log in to learn whether it can be read; nothing of it is read.
EVENTS_READ_MODE = "rb"
#: The reason of a state that needs none.
NO_REASON = ""

# --- Messages -------------------------------------------------------------------------------------------------------
REASON_UNAVAILABLE = "not a checkout: the directory or its .git does not exist"
REASON_UNSUPPORTED = "no forge client serves it: its framework root has no wrapper, or no discovered forge runs it"
FAILED_PROJECT = "{directory}: {reason}"
FAILURE_SEPARATOR = "; "
STAGE_FAILED = "the project-state stage failed for {count} project(s): {failures}"
LOG_PROJECT_FAILED = "the project-state stage failed for %s: %s"

logger = logging.getLogger(name=__name__)


def loaded_cache(*, path: Path) -> Tuple[Optional[IssueCache], Optional[str]]:
    """The issue cache the file `path` holds and None; or None and the cause it gives a rebuild, ``missing`` when
    there is no file and ``unreadable`` when the file is no cache (design D10 step 3)."""
    try:
        return state.load_cache(path=path), None
    except CacheMissingError:
        return None, state.CAUSE_MISSING
    except CacheUnreadableError:
        return None, state.CAUSE_UNREADABLE


def events_cause(*, path: Path) -> Optional[str]:
    """The cause the event log `path` gives a rebuild: ``events-missing`` when there is no file, ``events-unreadable``
    when ``Path.open`` cannot open it for reading; None when it opens (design D10 step 3). Nothing of it is read."""
    try:
        with path.open(mode=EVENTS_READ_MODE):
            return None
    except (FileNotFoundError, NotADirectoryError):
        return state.CAUSE_EVENTS_MISSING
    except OSError:
        return state.CAUSE_EVENTS_UNREADABLE


def first_cause(*, found: Collection[Optional[str]]) -> Optional[str]:
    """The first of ``state.REBUILD_CAUSES`` that `found` holds; None when it holds none (design D10 step 3)."""
    return next((cause for cause in state.REBUILD_CAUSES if cause in found), None)


def cached_issues(*, issues: Sequence[IssueRecord]) -> Tuple[IssueRecord, ...]:
    """`issues` as the issue cache holds them: sorted by number, each one's label names and logins sorted, so the
    cache the stage records equals the one ``state.load_cache`` reads back (design D10)."""
    return tuple(
        IssueRecord(
            number=issue.number,
            labels=tuple(sorted(issue.labels)),
            assignees=tuple(sorted(issue.assignees)),
            updated_at=issue.updated_at,
        )
        for issue in sorted(issues, key=lambda record: record.number)
    )


def answered_issues(
    *, tick: TickContext, client: ForgeClient, directory: Path, loaded: Optional[IssueCache], cause: Optional[str]
) -> Tuple[Tuple[IssueRecord, ...], str]:
    """The issues and the ``read_at`` of the new cache (design D10 step 4): on a rebuild (`cause`) or a forge pass,
    `client`'s answer for the project directory `directory` within the tick's remaining deadline, read at the tick's
    start; otherwise the `loaded` cache's."""
    if loaded is not None and cause is None and not tick.forge_pass:
        return loaded.issues, loaded.read_at
    issues = client.open_issues(project=directory, timeout=tick.remaining())
    return cached_issues(issues=issues), tick.started_at


def serve(*, tick: TickContext, entry: ProjectEntry, client: ForgeClient, state_cache: hooklib.StateCache) -> None:
    """D10 steps 1 to 6 for the project of `entry`, served by `client`, its runs read through `state_cache`: the new
    cache written when it differs, a rebuild recorded in the event log, and the entry's ``cache``, ``state`` and
    ``reason`` set. The entry holds the loaded cache from step 3 on, so a later step that raises leaves it there."""
    framework_root = entry.project.framework_root
    state_dir = project_state_dir(framework_root=framework_root)
    cache_path = state_dir / state.CACHE_FILENAME
    events_path = state_dir / state.EVENTS_FILENAME
    runs = state.fleet_runs(base=hooklib.agent_state_dir(directory=framework_root), state_cache=state_cache)
    loaded, cache_cause = loaded_cache(path=cache_path)
    entry.cache = loaded
    log_cause = events_cause(path=events_path)
    cause = first_cause(found=(cache_cause, log_cause))
    issues, read_at = answered_issues(tick=tick, client=client, directory=entry.directory, loaded=loaded, cause=cause)
    cache = IssueCache(forge=client.FORGE, read_at=read_at, issues=issues, runs=runs)
    if cache != loaded:
        state.write_cache(path=cache_path, cache=cache)
    if cause is not None:
        event = state.rebuilt_event(at=tick.started_at, keeper_id=tick.keeper_id, cause=cause)
        state.append_event(path=events_path, event=event, replace=log_cause == state.CAUSE_EVENTS_UNREADABLE)
    entry.cache = cache
    entry.state = PROJECT_STATE_OK if cause is None else PROJECT_STATE_REBUILT
    entry.reason = NO_REASON if cause is None else cause


def serve_entry(*, tick: TickContext, entry: ProjectEntry, state_cache: hooklib.StateCache) -> None:
    """`entry`'s project marked ``unavailable`` or ``unsupported`` with no forge call and no file (AC-4.4), or served
    by D10's steps with the client ``forge.select_forge`` finds for it among ``tick.forges``."""
    entry.forge = None
    entry.cache = None
    if not entry.available:
        entry.state = PROJECT_STATE_UNAVAILABLE
        entry.reason = REASON_UNAVAILABLE
        return
    client = select_forge(discovered=tick.forges, project=entry.project)
    if client is None:
        entry.state = PROJECT_STATE_UNSUPPORTED
        entry.reason = REASON_UNSUPPORTED
        return
    entry.forge = client.FORGE
    serve(tick=tick, entry=entry, client=client, state_cache=state_cache)


def run(*, tick: TickContext) -> None:
    """Every project of ``tick.projects`` served in order and its state recorded in its entry, its fleet runs read
    through one ``hooklib.StateCache`` for the tick; once all of them were served, one ``StageError`` naming each
    project that failed (design D10)."""
    state_cache = hooklib.StateCache()
    failures: List[str] = []
    for entry in tick.projects.values():
        try:
            serve_entry(tick=tick, entry=entry, state_cache=state_cache)
        except Exception as error:  # one project's failure never keeps the others from being served (design D10)
            reason = exception_reason(error=error)
            entry.state = PROJECT_STATE_ERROR
            entry.reason = reason
            logger.warning(LOG_PROJECT_FAILED, entry.directory, reason)
            failures.append(FAILED_PROJECT.format(directory=entry.directory, reason=reason))
    if failures:
        message = STAGE_FAILED.format(count=len(failures), failures=FAILURE_SEPARATOR.join(failures))
        raise StageError(message=message, details=failures)
