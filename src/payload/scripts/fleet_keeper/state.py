"""A project's rebuildable fleet state: its issue cache, its event log and its fleet runs (issue #107, AC-4.1 to AC-4.3,
design D10).

The files lie in the project's fleet state directory, ``paths.project_state_dir`` (D10 step 1): ``issues.json``
(``CACHE_FILENAME``) and ``events.jsonl`` (``EVENTS_FILENAME``). Both are caches the project-state stage rebuilds from
the tracker and the run files, so deleting either loses nothing but history (design D10, AC-4.1).

The issue cache (``IssueCache``): the forge that answered, when it was read (``read_at``, a ``hooklib.utc_stamp``),
the open issues as ``forge.IssueRecord`` (number, label names, assignee logins, ``updated_at``) and the project's fleet
runs as ``FleetRun`` (session, issue, phase, parked-on value). Nothing else of an issue is kept: no title, body or
comment (AC-4.3). Both are frozen and compare by value.

* ``write_cache(path=..., cache=...)`` writes the one JSON object of D10, ``format`` (``CACHE_FORMAT``), ``forge``,
  ``read_at``, ``issues`` and ``runs``, with ``hooklib.write_json_atomic`` (a temporary file beside it, then
  ``os.replace``), which sorts every object's keys. The issues are written sorted by number with their label names
  and logins sorted, whatever order ``cache`` holds them in; the runs in the order given (``fleet_runs`` answers them
  sorted by session). A failed write raises ``StateWriteError`` naming the file (D10 step 5).
* ``load_cache(path=...)`` answers the ``IssueCache`` of such a file. An absent file raises ``CacheMissingError``;
  every other file that is not such a cache raises ``CacheUnreadableError``: one that cannot be read, is not UTF-8
  text, holds no JSON or no JSON object, holds a member other than the five or lacks one, a ``format`` that is not
  the integer ``CACHE_FORMAT``, a ``forge`` or ``read_at`` that is no string, ``issues`` or ``runs`` that is no list,
  and an entry that is no object, lacks a field, holds another or holds a field of another type (an integer field
  takes no ``bool``, as design D11 reads an answer's ``number``). Neither error is the other. A refusal names the
  file, the member and the entry's index, and the JSON kind found, never a value: the cache holds tracker data
  (design § Security Considerations).
* ``append_event(path=..., event=...)`` appends one event as one JSON line to the event log, opened with ``Path.open``
  in binary append mode and created when absent (precedent ``suite_semaphore._append_wait_record``). With
  ``replace=True`` it writes a new log holding that one line through a temporary file beside it and ``os.replace``
  instead, never opening the old log, which is how a rebuild replaces a log it could not open for reading (D10 step
  6). ``rebuilt_event`` builds the one record K1 writes, ``{"at", "kind": "rebuilt", "keeper_id", "cause"}``, its
  ``cause`` one of ``REBUILD_CAUSES`` (D10 step 3). A failure raises ``StateWriteError`` naming the log.
* ``fleet_runs(base=...)``: ``base`` is a project's agent-state directory (``hooklib.agent_state_dir``); it reads each
  ``base / hooklib.ORCHESTRATOR_DIRNAME / hooklib.RUNS_DIRNAME / * / hooklib.RESUME_FILENAME`` through a
  ``hooklib.StateCache`` (the one given, so a tick shares one, else a new one), keeps the runs whose
  ``hooklib.STATE_MODE`` passes ``hooklib.mode_is_fleet``, and answers their ``FleetRun`` sorted by session, from
  ``hooklib.STATE_SESSION_ID``, the keeper's ``STATE_CURRENT_ISSUE`` (``CURRENT_ISSUE``, which ``hooklib`` does not
  define), ``hooklib.STATE_PHASE`` and ``hooklib.STATE_PARKED_ON``; a field a file lacks is the empty string the
  cache answers. It opens no file for writing (D10 step 2, AC-4.2).

``hooklib`` is imported by name: the keeper's entry script places the hooks directory of its own copy on ``sys.path``
before it imports this package (design D3). Standard library only.
"""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, NoReturn, Optional, Sequence, Tuple

import hooklib
from fleet_keeper.errors import CacheMissingError, CacheUnreadableError, StateWriteError
from fleet_keeper.forge import IssueRecord
from fleet_keeper.registry import json_kind

# --- The files (design D10) -----------------------------------------------------------------------------------------
CACHE_FILENAME = "issues.json"
EVENTS_FILENAME = "events.jsonl"
#: The ``format`` of the issue cache this module writes and the only one it loads.
CACHE_FORMAT = 1
#: The run field holding the issue a run works on: the keeper's own name, ``hooklib`` defines none (design D10 step 2).
STATE_CURRENT_ISSUE = "CURRENT_ISSUE"
TEXT_ENCODING = "utf-8"

# --- The issue cache's members (design D10) -------------------------------------------------------------------------
FIELD_FORMAT = "format"
FIELD_FORGE = "forge"
FIELD_READ_AT = "read_at"
FIELD_ISSUES = "issues"
FIELD_RUNS = "runs"
CACHE_MEMBERS: Tuple[str, ...] = (FIELD_FORMAT, FIELD_FORGE, FIELD_READ_AT, FIELD_ISSUES, FIELD_RUNS)
ISSUE_NUMBER = "number"
ISSUE_LABELS = "labels"
ISSUE_ASSIGNEES = "assignees"
ISSUE_UPDATED_AT = "updated_at"
ISSUE_FIELDS: Tuple[str, ...] = (ISSUE_NUMBER, ISSUE_LABELS, ISSUE_ASSIGNEES, ISSUE_UPDATED_AT)
RUN_SESSION = "session"
RUN_ISSUE = "issue"
RUN_PHASE = "phase"
RUN_PARKED_ON = "parked_on"
RUN_FIELDS: Tuple[str, ...] = (RUN_SESSION, RUN_ISSUE, RUN_PHASE, RUN_PARKED_ON)

# --- The event log (design D10 steps 3 and 6) -----------------------------------------------------------------------
EVENT_AT = "at"
EVENT_KIND = "kind"
EVENT_KEEPER_ID = "keeper_id"
EVENT_CAUSE = "cause"
KIND_REBUILT = "rebuilt"
CAUSE_MISSING = "missing"
CAUSE_UNREADABLE = "unreadable"
CAUSE_EVENTS_MISSING = "events-missing"
CAUSE_EVENTS_UNREADABLE = "events-unreadable"
#: The causes of a rebuild, in the order D10 step 3 decides them: the first that applies is the cause.
REBUILD_CAUSES: Tuple[str, ...] = (CAUSE_MISSING, CAUSE_UNREADABLE, CAUSE_EVENTS_MISSING, CAUSE_EVENTS_UNREADABLE)
LINE_END = "\n"
APPEND_MODE = "ab"
TEMPORARY_MODE = "wb"
TEMPORARY_SUFFIX = ".tmp"

# --- Messages -------------------------------------------------------------------------------------------------------
NO_CACHE = "{path}: no issue cache"
CACHE_NOT_READ = "{path}: the issue cache cannot be read: {kind}"
CACHE_NOT_TEXT = f"{{path}}: the issue cache is not {TEXT_ENCODING} text"
CACHE_NOT_JSON = "{path}: the issue cache is not JSON"
CACHE_PROBLEM = "{path}: {where} {problem}"
WHERE_TOP = "the issue cache"
WHERE_MEMBER = "the member {member}"
WHERE_ENTRY = "entry {index} of {member}"
WHERE_FIELD = "the field {field} of entry {index} of {member}"
WHERE_ITEM = "item {item} of the field {field} of entry {index} of {member}"
PROBLEM_NOT_OBJECT = "is a JSON {kind}, not an object"
PROBLEM_MEMBERS = "holds the members {found}, not exactly {expected}"
PROBLEM_NOT_LIST = "is a JSON {kind}, not an array"
PROBLEM_NOT_STRING = "is a JSON {kind}, not a string"
PROBLEM_NOT_INTEGER = "is a JSON {kind}, not an integer"
PROBLEM_FORMAT = f"is not the format {CACHE_FORMAT}"
LIST_SEPARATOR = ", "
CACHE_NOT_WRITTEN = "{path}: the issue cache could not be written"
EVENT_NOT_WRITTEN = "{path}: the event could not be written to the event log: {kind}"


@dataclass(frozen=True)
class FleetRun:
    """What the issue cache keeps of one fleet run of the project (AC-4.3): its session, the issue it works on, its
    phase and what it is parked on, each as its run file holds it, empty where the file sets none."""

    session: str
    issue: str
    phase: str
    parked_on: str


@dataclass(frozen=True)
class IssueCache:
    """A project's issue cache (design D10): the forge that answered, when it was read, its open issues and its fleet
    runs."""

    forge: str
    read_at: str
    issues: Tuple[IssueRecord, ...]
    runs: Tuple[FleetRun, ...]


# --- Writing the cache ----------------------------------------------------------------------------------------------


def issue_document(*, issue: IssueRecord) -> Dict[str, Any]:
    """`issue` as the cache holds it: its number, its sorted label names and logins, its update time."""
    return {
        ISSUE_NUMBER: issue.number,
        ISSUE_LABELS: sorted(issue.labels),
        ISSUE_ASSIGNEES: sorted(issue.assignees),
        ISSUE_UPDATED_AT: issue.updated_at,
    }


def run_document(*, run: FleetRun) -> Dict[str, str]:
    """`run` as the cache holds it: its four fields."""
    return {RUN_SESSION: run.session, RUN_ISSUE: run.issue, RUN_PHASE: run.phase, RUN_PARKED_ON: run.parked_on}


def cache_document(*, cache: IssueCache) -> Dict[str, Any]:
    """The JSON object of `cache` (design D10): its five members, the issues sorted by number."""
    issues = sorted(cache.issues, key=lambda issue: issue.number)
    return {
        FIELD_FORMAT: CACHE_FORMAT,
        FIELD_FORGE: cache.forge,
        FIELD_READ_AT: cache.read_at,
        FIELD_ISSUES: [issue_document(issue=issue) for issue in issues],
        FIELD_RUNS: [run_document(run=run) for run in cache.runs],
    }


def write_cache(*, path: Path, cache: IssueCache) -> None:
    """`cache` written to `path` with ``hooklib.write_json_atomic``, every object's keys sorted; raises
    ``StateWriteError`` naming `path` when the write fails (design D10 step 5)."""
    written: bool = hooklib.write_json_atomic(path=path, data=cache_document(cache=cache))
    if not written:
        raise StateWriteError(message=CACHE_NOT_WRITTEN.format(path=path))


# --- Loading the cache ----------------------------------------------------------------------------------------------


class CacheReader:
    """The checks ``load_cache`` makes of the parsed cache file `path`, each refusal a ``CacheUnreadableError`` naming
    the file and where the problem lies, never a value."""

    def __init__(self, *, path: Path) -> None:
        self.path = path

    def refuse(self, *, where: str, problem: str) -> NoReturn:
        """Raise the ``CacheUnreadableError`` of `problem` at `where`."""
        raise CacheUnreadableError(message=CACHE_PROBLEM.format(path=self.path, where=where, problem=problem))

    def exact_object(self, *, where: str, value: Any, members: Sequence[str]) -> Dict[str, Any]:
        """`value`, a JSON object holding exactly `members`."""
        if not isinstance(value, dict):
            self.refuse(where=where, problem=PROBLEM_NOT_OBJECT.format(kind=json_kind(value=value)))
        if set(value) != set(members):
            found = LIST_SEPARATOR.join(sorted(str(key) for key in value))
            problem = PROBLEM_MEMBERS.format(found=found, expected=LIST_SEPARATOR.join(members))
            self.refuse(where=where, problem=problem)
        return value

    def text(self, *, where: str, value: Any) -> str:
        """`value`, a JSON string."""
        if not isinstance(value, str):
            self.refuse(where=where, problem=PROBLEM_NOT_STRING.format(kind=json_kind(value=value)))
        return value

    def integer(self, *, where: str, value: Any) -> int:
        """`value`, a JSON integer and not a ``bool``."""
        if not isinstance(value, int) or isinstance(value, bool):
            self.refuse(where=where, problem=PROBLEM_NOT_INTEGER.format(kind=json_kind(value=value)))
        return value

    def array(self, *, where: str, value: Any) -> List[Any]:
        """`value`, a JSON array."""
        if not isinstance(value, list):
            self.refuse(where=where, problem=PROBLEM_NOT_LIST.format(kind=json_kind(value=value)))
        return value

    def texts(self, *, field: str, index: int, member: str, value: Any) -> Tuple[str, ...]:
        """`value`, the field `field` of the entry `index` of `member`, a JSON array of strings."""
        items = self.array(where=WHERE_FIELD.format(field=field, index=index, member=member), value=value)
        for item, element in enumerate(items):
            self.text(where=WHERE_ITEM.format(item=item, field=field, index=index, member=member), value=element)
        return tuple(items)

    def issue(self, *, index: int, value: Any) -> IssueRecord:
        """The ``IssueRecord`` of the entry `index` of ``issues``."""
        entry = self.exact_object(
            where=WHERE_ENTRY.format(index=index, member=FIELD_ISSUES), value=value, members=ISSUE_FIELDS
        )
        number = self.integer(
            where=WHERE_FIELD.format(field=ISSUE_NUMBER, index=index, member=FIELD_ISSUES), value=entry[ISSUE_NUMBER]
        )
        updated_at = self.text(
            where=WHERE_FIELD.format(field=ISSUE_UPDATED_AT, index=index, member=FIELD_ISSUES),
            value=entry[ISSUE_UPDATED_AT],
        )
        return IssueRecord(
            number=number,
            labels=self.texts(field=ISSUE_LABELS, index=index, member=FIELD_ISSUES, value=entry[ISSUE_LABELS]),
            assignees=self.texts(field=ISSUE_ASSIGNEES, index=index, member=FIELD_ISSUES, value=entry[ISSUE_ASSIGNEES]),
            updated_at=updated_at,
        )

    def run(self, *, index: int, value: Any) -> FleetRun:
        """The ``FleetRun`` of the entry `index` of ``runs``."""
        entry = self.exact_object(
            where=WHERE_ENTRY.format(index=index, member=FIELD_RUNS), value=value, members=RUN_FIELDS
        )
        fields = {
            field: self.text(where=WHERE_FIELD.format(field=field, index=index, member=FIELD_RUNS), value=entry[field])
            for field in RUN_FIELDS
        }
        return FleetRun(
            session=fields[RUN_SESSION],
            issue=fields[RUN_ISSUE],
            phase=fields[RUN_PHASE],
            parked_on=fields[RUN_PARKED_ON],
        )

    def cache(self, *, document: Any) -> IssueCache:
        """The ``IssueCache`` of the parsed file `document`."""
        top = self.exact_object(where=WHERE_TOP, value=document, members=CACHE_MEMBERS)
        cache_format = self.integer(where=WHERE_MEMBER.format(member=FIELD_FORMAT), value=top[FIELD_FORMAT])
        if cache_format != CACHE_FORMAT:
            self.refuse(where=WHERE_MEMBER.format(member=FIELD_FORMAT), problem=PROBLEM_FORMAT)
        forge = self.text(where=WHERE_MEMBER.format(member=FIELD_FORGE), value=top[FIELD_FORGE])
        read_at = self.text(where=WHERE_MEMBER.format(member=FIELD_READ_AT), value=top[FIELD_READ_AT])
        issues = self.array(where=WHERE_MEMBER.format(member=FIELD_ISSUES), value=top[FIELD_ISSUES])
        runs = self.array(where=WHERE_MEMBER.format(member=FIELD_RUNS), value=top[FIELD_RUNS])
        return IssueCache(
            forge=forge,
            read_at=read_at,
            issues=tuple(self.issue(index=index, value=entry) for index, entry in enumerate(issues)),
            runs=tuple(self.run(index=index, value=entry) for index, entry in enumerate(runs)),
        )


def parsed_cache_file(*, path: Path) -> Any:
    """The JSON value the cache file `path` holds; ``CacheMissingError`` when there is no file, and
    ``CacheUnreadableError`` when it cannot be read, is not UTF-8 text or holds no JSON."""
    try:
        content = path.read_bytes()
    except (FileNotFoundError, NotADirectoryError) as error:
        raise CacheMissingError(message=NO_CACHE.format(path=path)) from error
    except OSError as error:
        raise CacheUnreadableError(message=CACHE_NOT_READ.format(path=path, kind=type(error).__name__)) from error
    try:
        text = content.decode(encoding=TEXT_ENCODING)
    except UnicodeDecodeError:
        raise CacheUnreadableError(message=CACHE_NOT_TEXT.format(path=path)) from None
    try:
        return json.loads(s=text)
    except (ValueError, RecursionError):
        # The error quotes the file's text, which holds tracker data, so it is not chained.
        raise CacheUnreadableError(message=CACHE_NOT_JSON.format(path=path)) from None


def load_cache(*, path: Path) -> IssueCache:
    """The ``IssueCache`` the file `path` holds, as ``write_cache`` writes it; ``CacheMissingError`` when there is no
    file and ``CacheUnreadableError`` for every other file that is not such a cache (design D10 step 3)."""
    document = parsed_cache_file(path=path)
    return CacheReader(path=path).cache(document=document)


# --- The event log --------------------------------------------------------------------------------------------------


def rebuilt_event(*, at: str, keeper_id: str, cause: str) -> Dict[str, str]:
    """The ``rebuilt`` record of a rebuild at `at` by the keeper `keeper_id` for `cause`, one of ``REBUILD_CAUSES``
    (design D10 step 6)."""
    return {EVENT_AT: at, EVENT_KIND: KIND_REBUILT, EVENT_KEEPER_ID: keeper_id, EVENT_CAUSE: cause}


def event_line(*, event: Mapping[str, object]) -> bytes:
    """`event` as one line of the event log: JSON with sorted keys, every non-ASCII character escaped, and a line
    end, as UTF-8 bytes."""
    return f"{json.dumps(obj=dict(event), sort_keys=True)}{LINE_END}".encode(encoding=TEXT_ENCODING)


def replace_log(*, path: Path, line: bytes) -> None:
    """`path` replaced by a log holding `line` alone, written to a temporary file beside it and moved over it with
    ``os.replace`` (the technique of ``hooklib.write_json_atomic``); the old log is never opened. A failure removes the
    temporary file and raises the ``OSError``."""
    handle = tempfile.NamedTemporaryFile(
        mode=TEMPORARY_MODE, dir=str(path.parent), prefix=f".{path.name}.", suffix=TEMPORARY_SUFFIX, delete=False
    )
    try:
        try:
            handle.write(line)
        finally:
            handle.close()
        os.replace(src=handle.name, dst=str(path))
    except BaseException:
        with contextlib.suppress(OSError):
            Path(handle.name).unlink()
        raise


def append_event(*, path: Path, event: Mapping[str, object], replace: bool = False) -> None:
    """`event` appended to the event log `path` as one line, the log opened with ``Path.open`` in binary append mode
    and created when absent; with `replace`, `path` replaced by a log holding that line alone, the old log never
    opened (design D10 step 6). Raises ``StateWriteError`` naming `path` when the write fails."""
    line = event_line(event=event)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if replace:
            replace_log(path=path, line=line)
            return
        with path.open(mode=APPEND_MODE) as stream:
            stream.write(line)
    except OSError as error:
        raise StateWriteError(message=EVENT_NOT_WRITTEN.format(path=path, kind=type(error).__name__)) from error


# --- The fleet runs -------------------------------------------------------------------------------------------------


def run_files(*, base: Path) -> List[Path]:
    """Each ``<base>/<orchestrator>/runs/<run>/resume_state.md`` that may hold a run, in run-directory order; none
    when the runs directory does not exist."""
    runs_dir = base / hooklib.ORCHESTRATOR_DIRNAME / hooklib.RUNS_DIRNAME
    if not runs_dir.is_dir():
        return []
    return [run_dir / hooklib.RESUME_FILENAME for run_dir in sorted(runs_dir.iterdir())]


def fleet_runs(*, base: Path, state_cache: Optional[hooklib.StateCache] = None) -> Tuple[FleetRun, ...]:
    """The ``FleetRun`` of every run under the agent-state directory `base` whose ``MODE`` passes
    ``hooklib.mode_is_fleet``, sorted by session, each field read through `state_cache` (a new
    ``hooklib.StateCache`` when None) and empty where the run file sets none (design D10 step 2). Reads only."""
    cache = hooklib.StateCache() if state_cache is None else state_cache
    found: List[FleetRun] = []
    for path in run_files(base=base):
        if not hooklib.mode_is_fleet(mode=cache.field(path=path, name=hooklib.STATE_MODE)):
            continue
        found.append(
            FleetRun(
                session=cache.field(path=path, name=hooklib.STATE_SESSION_ID),
                issue=cache.field(path=path, name=STATE_CURRENT_ISSUE),
                phase=cache.field(path=path, name=hooklib.STATE_PHASE),
                parked_on=cache.field(path=path, name=hooklib.STATE_PARKED_ON),
            )
        )
    found.sort(key=lambda run: run.session)
    return tuple(found)
