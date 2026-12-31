"""``fleet.py status [--json]``: what the keeper of this host is doing, read without touching it (issue #107, AC-2.7,
design D14).

``status`` takes no lock, discovers nothing, starts no process and writes nothing. It reads three things under the
host root of its ``cli.CommandContext``, none of which it creates:

* the heartbeat, ``paths.HostPaths.heartbeat``: absent, or a file whose JSON it parses; a file that cannot be read or
  holds no JSON, and one holding JSON ``null``, reach ``snapshot.liveness`` as a heartbeat all the same, so they
  read ``stale`` and never as no heartbeat;
* the status snapshot, ``paths.HostPaths.status``, through ``snapshot.read_status`` (None when absent or no JSON
  object);
* the condition files, through ``stage.read_conditions``: the names of those that exist, never the snapshot's
  ``conditions`` and never safe mode, which has no file.

The keeper's liveness is ``snapshot.liveness`` of the heartbeat and the snapshot at the current time (design D14).
Plain, it writes one ``Name: value`` line each for ``keeper`` (the liveness and, when the heartbeat names one, its
``keeper_id``), ``mode`` (the snapshot's), ``conditions``, ``last tick`` (the outcome and start of the snapshot's
``last_tick``) and ``idle`` (``true`` or ``false``, ``unknown`` without one), then one ``project`` line per entry of the
snapshot's ``projects``, in its order: the directory and the state (and the reason when there is one). Right after the
``project`` line of an entry whose ``update_check`` is an object (the framework-update stage's outcome, issue #167
AC-5), one ``update`` line names the directory, the outcome's ``line``, its ``step``, its ``exit_status`` (``none`` for
null) and its ``at``; an entry whose ``update_check`` is null or absent has none. Without a snapshot the snapshot's
lines say ``none`` and no ``project`` line is written. With ``--json`` it writes one JSON
object of exactly ``keeper`` (the liveness), ``heartbeat`` (the heartbeat's JSON, null without a file or without
JSON), ``conditions`` (the list of names) and ``status`` (the snapshot as written, null without one).

The output goes to standard output with ``sys.stdout.write``, as ``github_api/commands/_common.py`` ``print_line``
writes it; ``run`` answers ``cli.EXIT_OK``. An unavailable host root is ``cli.main``'s to report (``EXIT_FAILED``)
before this verb runs. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from fleet_keeper import snapshot, stage
from fleet_keeper.cli import EXIT_OK, CommandContext

# --- The verb (design D14) ------------------------------------------------------------------------------------------
COMMAND = "status"
OPTION_JSON = "--json"
DEST_JSON = "as_json"
HELP_STATUS = "print whether a keeper is live, its mode, the host conditions, its last tick and its projects"
HELP_JSON = "print one JSON object of the keeper, the heartbeat, the conditions and the status snapshot"

# --- What it reads (design D7, D15) ---------------------------------------------------------------------------------
TEXT_ENCODING = "utf-8"
FIELD_KEEPER_ID = "keeper_id"
FIELD_MODE = "mode"
FIELD_LAST_TICK = "last_tick"
FIELD_OUTCOME = "outcome"
FIELD_STARTED_AT = "started_at"
FIELD_IDLE = "idle"
FIELD_PROJECTS = "projects"
#: What reaches ``snapshot.liveness`` for a heartbeat file that holds no JSON value it can read: not None, so stale.
UNREADABLE_HEARTBEAT = object()

# --- What it writes (design D14) ------------------------------------------------------------------------------------
JSON_KEEPER = "keeper"
JSON_HEARTBEAT = "heartbeat"
JSON_CONDITIONS = "conditions"
JSON_STATUS = "status"
JSON_INDENT = 2
LINE_KEEPER = "keeper"
LINE_MODE = "mode"
LINE_CONDITIONS = "conditions"
LINE_LAST_TICK = "last tick"
LINE_IDLE = "idle"
LINE_PROJECT = "project"
LINE_UPDATE = "update"
LINE_FORMAT = "{name}: {value}\n"
JSON_LINE_FORMAT = "{text}\n"
NONE_SHOWN = "none"
UNKNOWN_SHOWN = "unknown"
IDLE_SHOWN: Mapping[bool, str] = {True: "true", False: "false"}
KEEPER_WITH_ID = "{liveness}, keeper_id {keeper_id}"
LAST_TICK_SHOWN = "{outcome}, started {started_at}"
PROJECT_SHOWN = "{directory} ({state})"
PROJECT_WITH_REASON = "{directory} ({state}; {reason})"
PROJECT_NOT_OBJECT = "an entry that is no object"
UPDATE_SHOWN = "{directory}: {line} ({step}, exit {exit_status}, at {at})"
LIST_SEPARATOR = ", "


@dataclass(frozen=True)
class HeartbeatFile:
    """The heartbeat as ``status`` read it: whether a file is there, and the JSON it holds (None when it holds none
    or cannot be read)."""

    exists: bool
    document: Any

    def liveness_input(self) -> object:
        """What ``snapshot.liveness`` is given: None without a file, else the JSON, or ``UNREADABLE_HEARTBEAT`` when
        the file holds no JSON value but ``null`` or none at all (design D14: any other heartbeat file is stale)."""
        if not self.exists:
            return None
        return UNREADABLE_HEARTBEAT if self.document is None else self.document


@dataclass(frozen=True)
class StatusReport:
    """What ``status`` reports: the liveness, the heartbeat, the condition files that exist and the snapshot."""

    keeper: str
    heartbeat: HeartbeatFile
    conditions: Tuple[str, ...]
    status: Optional[Dict[str, Any]]

    def document(self) -> Dict[str, Any]:
        """The ``--json`` object: exactly ``keeper``, ``heartbeat``, ``conditions`` and ``status``."""
        return {
            JSON_KEEPER: self.keeper,
            JSON_HEARTBEAT: self.heartbeat.document,
            JSON_CONDITIONS: list(self.conditions),
            JSON_STATUS: self.status,
        }

    def lines(self) -> List[Tuple[str, str]]:
        """The plain report, each line's name and value, in order."""
        snapshot_of = self.status or {}
        lines = [
            (LINE_KEEPER, keeper_shown(liveness=self.keeper, heartbeat=self.heartbeat.document)),
            (LINE_MODE, mode_shown(status=self.status)),
            (LINE_CONDITIONS, LIST_SEPARATOR.join(self.conditions) or NONE_SHOWN),
            (LINE_LAST_TICK, last_tick_shown(last_tick=snapshot_of.get(FIELD_LAST_TICK))),
            (LINE_IDLE, idle_shown(status=self.status)),
        ]
        projects = snapshot_of.get(FIELD_PROJECTS)
        entries = projects if isinstance(projects, list) else []
        for entry in entries:
            lines.append((LINE_PROJECT, project_shown(entry=entry)))
            update = update_shown(entry=entry)
            if update is not None:
                lines.append((LINE_UPDATE, update))
        return lines


def read_heartbeat(*, path: Path) -> HeartbeatFile:
    """The heartbeat file `path` as ``HeartbeatFile``: absent when there is no file, else its JSON, None when it
    cannot be read, is not UTF-8 text or holds no JSON. Reads only."""
    try:
        content = path.read_bytes()
    except (FileNotFoundError, NotADirectoryError):
        return HeartbeatFile(exists=False, document=None)
    except OSError:
        return HeartbeatFile(exists=True, document=None)
    try:
        document = json.loads(s=content.decode(encoding=TEXT_ENCODING))
    except (UnicodeDecodeError, ValueError, RecursionError):
        document = None
    return HeartbeatFile(exists=True, document=document)


def read_report(*, context: CommandContext, now: float) -> StatusReport:
    """What the heartbeat, the snapshot and the condition files under the context's host root hold at `now`, seconds
    since the epoch, with the keeper's liveness (design D14). Reads only."""
    host_paths = context.host_paths
    heartbeat = read_heartbeat(path=host_paths.heartbeat)
    status = snapshot.read_status(path=host_paths.status)
    liveness = snapshot.liveness(heartbeat=heartbeat.liveness_input(), status=status, now=now)
    return StatusReport(
        keeper=liveness,
        heartbeat=heartbeat,
        conditions=stage.read_conditions(host_paths=host_paths),
        status=status,
    )


def keeper_shown(*, liveness: str, heartbeat: Any) -> str:
    """The ``keeper`` line's value: `liveness`, and the heartbeat's ``keeper_id`` when it is a non-empty string."""
    keeper_id = heartbeat.get(FIELD_KEEPER_ID) if isinstance(heartbeat, dict) else None
    if isinstance(keeper_id, str) and keeper_id:
        return KEEPER_WITH_ID.format(liveness=liveness, keeper_id=keeper_id)
    return liveness


def mode_shown(*, status: Optional[Mapping[str, Any]]) -> str:
    """The ``mode`` line's value: the snapshot's ``mode``, ``none`` without one."""
    mode = None if status is None else status.get(FIELD_MODE)
    return mode if isinstance(mode, str) and mode else NONE_SHOWN


def last_tick_shown(*, last_tick: Any) -> str:
    """The ``last tick`` line's value: the last tick's outcome and start, ``none`` without a last tick."""
    if not isinstance(last_tick, dict):
        return NONE_SHOWN
    return LAST_TICK_SHOWN.format(
        outcome=last_tick.get(FIELD_OUTCOME, NONE_SHOWN), started_at=last_tick.get(FIELD_STARTED_AT, NONE_SHOWN)
    )


def idle_shown(*, status: Optional[Mapping[str, Any]]) -> str:
    """The ``idle`` line's value: the snapshot's ``idle`` as ``true`` or ``false``, ``unknown`` without one."""
    idle = None if status is None else status.get(FIELD_IDLE)
    return IDLE_SHOWN[idle] if isinstance(idle, bool) else UNKNOWN_SHOWN


def project_shown(*, entry: Any) -> str:
    """A ``project`` line's value: the entry's directory and state, and its reason when it has one (design D15)."""
    if not isinstance(entry, dict):
        return PROJECT_NOT_OBJECT
    directory = entry.get(stage.FIELD_DIRECTORY, NONE_SHOWN)
    state = entry.get(stage.FIELD_STATE) or NONE_SHOWN
    reason = entry.get(stage.FIELD_REASON)
    if reason:
        return PROJECT_WITH_REASON.format(directory=directory, state=state, reason=reason)
    return PROJECT_SHOWN.format(directory=directory, state=state)


def update_shown(*, entry: Any) -> Optional[str]:
    """An ``update`` line's value: the entry's directory and its ``update_check``'s line, step, exit status (``none``
    for null) and ``at``; None when the entry or its ``update_check`` is no object (issue #167, AC-5)."""
    outcome = entry.get(stage.FIELD_UPDATE_CHECK) if isinstance(entry, dict) else None
    if not isinstance(outcome, dict):
        return None
    exit_status = outcome.get(stage.FIELD_EXIT_STATUS)
    return UPDATE_SHOWN.format(
        directory=entry.get(stage.FIELD_DIRECTORY, NONE_SHOWN),
        line=outcome.get(stage.FIELD_LINE, NONE_SHOWN),
        step=outcome.get(stage.FIELD_STEP, NONE_SHOWN),
        exit_status=NONE_SHOWN if exit_status is None else exit_status,
        at=outcome.get(stage.FIELD_AT, NONE_SHOWN),
    )


def write_plain(*, report: StatusReport) -> None:
    """The plain report on standard output, one ``Name: value`` line per item."""
    for name, value in report.lines():
        sys.stdout.write(LINE_FORMAT.format(name=name, value=value))


def write_json(*, report: StatusReport) -> None:
    """The ``--json`` object on standard output, indented, every non-ASCII character escaped."""
    sys.stdout.write(JSON_LINE_FORMAT.format(text=json.dumps(obj=report.document(), indent=JSON_INDENT)))


def register(*, subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """The ``status`` verb, ``--json`` its one option, its handler ``run`` (design D2)."""
    parser = subparsers.add_parser(name=COMMAND, help=HELP_STATUS, description=HELP_STATUS)
    parser.add_argument(OPTION_JSON, dest=DEST_JSON, action="store_true", help=HELP_JSON)
    parser.set_defaults(handler=run)


def run(*, context: CommandContext, args: argparse.Namespace) -> int:
    """The report of the context's host root on standard output, plain or as ``--json``; answers ``EXIT_OK``. Takes no
    lock, starts no process and writes no file (design D14)."""
    report = read_report(context=context, now=time.time())
    if getattr(args, DEST_JSON, False):
        write_json(report=report)
    else:
        write_plain(report=report)
    return EXIT_OK
