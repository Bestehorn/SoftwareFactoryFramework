"""The project registry: the checkouts the keeper serves (issue #107, AC-1.3, AC-4.4, design D4 "Registry").

A record is ``{"project": "<absolute path>"}`` at ``fleet/projects/<key>.json`` under the host root
(``paths.HostPaths.project_record``, its key the SHA-256 hex of the path string). ``register(paths=..., directory=...)``
records ``directory.resolve()`` with ``hooklib.write_json_atomic`` only when that record is absent, so a second call
leaves an existing record's bytes as they are; the host directories exist before it is called
(``HostPaths.create_directories``, design D14 step 3). A failed write raises ``StateWriteError`` naming the record.

``projects(paths=...)`` reads every ``*.json`` file of ``fleet/projects``, in path order, and answers a ``Registered``:

* ``projects``: one ``Project`` per record that is a JSON object whose ``project`` is a string naming an absolute path,
  sorted by that path string. ``directory`` is the path as recorded; ``framework_root`` is
  ``hooklib.framework_root(project_dir=directory)``, which never raises; ``available`` is true when ``directory`` is
  a directory and ``directory / ".git"`` exists (a directory in a main checkout, a file in a linked worktree).
* ``skipped``: one ``SkippedRecord`` per other record file, with its ``path`` and a non-empty ``reason``: a file that
  cannot be read, is not UTF-8 text or holds no JSON, a JSON value that is no object, an object without ``project``,
  a ``project`` that is no string, and one naming a relative path. The status snapshot lists them (design D15); a
  reason names what is wrong and quotes nothing of the record.

A host root without a ``fleet/projects`` directory has no record, so ``projects`` answers both lists empty. The
registry is re-read at every tick start, so a project registered later joins without a restart (design D4). Reading
records opens no file for writing; ``register`` writes only its one record.

``hooklib`` is imported by name: the keeper's entry script places the hooks directory of its own copy on ``sys.path``
before it imports this package (design D3). Standard library only.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, NamedTuple, Tuple, Union

import hooklib
from fleet_keeper.errors import StateWriteError
from fleet_keeper.paths import RECORD_SUFFIX, HostPaths

#: The record's one member the keeper reads: the project's absolute path (design D4).
RECORD_FIELD_PROJECT = "project"
#: What makes a directory a checkout: a ``.git`` directory (a main checkout) or file (a linked worktree).
GIT_DIRNAME = ".git"
#: The encoding of a record file's text.
TEXT_ENCODING = "utf-8"
#: The record files of the projects directory.
RECORD_PATTERN = f"*{RECORD_SUFFIX}"

# --- Messages -------------------------------------------------------------------------------------------------------
WRITE_FAILED = "{path}: the project record of {directory} could not be written"
REASON_UNREADABLE = "cannot be read: {kind}"
REASON_NOT_TEXT = f"not {TEXT_ENCODING} text"
REASON_NOT_JSON = "not valid JSON"
REASON_NOT_OBJECT = "a JSON {kind}, not an object"
REASON_NO_PROJECT = f"no {RECORD_FIELD_PROJECT} member"
REASON_NOT_STRING = f"its {RECORD_FIELD_PROJECT} is a JSON {{kind}}, not a string"
REASON_RELATIVE = f"its {RECORD_FIELD_PROJECT} names a relative path, not an absolute one"
#: The JSON name of each Python type ``json.loads`` answers, for a reason that quotes no value.
JSON_KINDS = {dict: "object", list: "array", str: "string", int: "number", float: "number", bool: "boolean"}
JSON_NULL = "null"


@dataclass(frozen=True)
class Project:
    """A registered project: its directory as recorded, its framework root and whether it can be served (design D4)."""

    directory: Path
    framework_root: Path
    available: bool


@dataclass(frozen=True)
class SkippedRecord:
    """A record file of the projects directory that names no project: the file and why (design D4, D15)."""

    path: Path
    reason: str


class Registered(NamedTuple):
    """What ``projects`` read: the ``Project`` entries sorted by path and the skipped records in file order."""

    projects: Tuple[Project, ...]
    skipped: Tuple[SkippedRecord, ...]


def json_kind(*, value: Any) -> str:
    """The JSON name of `value`'s type (``object``, ``array``, ``string``, ``number``, ``boolean``, ``null``)."""
    if value is None:
        return JSON_NULL
    return JSON_KINDS.get(type(value), type(value).__name__)


def register(*, paths: HostPaths, directory: Path) -> None:
    """Record `directory`, resolved, as ``{"project": <path>}`` unless its record exists already (design D4). Raises
    ``StateWriteError`` naming the record when ``hooklib.write_json_atomic`` fails."""
    resolved = directory.resolve()
    record = paths.project_record(directory=resolved)
    if record.exists():
        return
    if not hooklib.write_json_atomic(path=record, data={RECORD_FIELD_PROJECT: str(resolved)}):
        raise StateWriteError(message=WRITE_FAILED.format(path=record, directory=resolved))


def project_of(*, document: Any) -> Union[Project, str]:
    """The ``Project`` the parsed record `document` names, or the reason it names none."""
    if not isinstance(document, dict):
        return REASON_NOT_OBJECT.format(kind=json_kind(value=document))
    if RECORD_FIELD_PROJECT not in document:
        return REASON_NO_PROJECT
    value = document[RECORD_FIELD_PROJECT]
    if not isinstance(value, str):
        return REASON_NOT_STRING.format(kind=json_kind(value=value))
    directory = Path(value)
    if not directory.is_absolute():
        return REASON_RELATIVE
    available = directory.is_dir() and (directory / GIT_DIRNAME).exists()
    framework_root = hooklib.framework_root(project_dir=directory)
    return Project(directory=directory, framework_root=framework_root, available=available)


def read_record(*, path: Path) -> Union[Project, SkippedRecord]:
    """The ``Project`` the record file `path` names, or its ``SkippedRecord``."""
    try:
        content = path.read_bytes()
    except OSError as error:
        return SkippedRecord(path=path, reason=REASON_UNREADABLE.format(kind=type(error).__name__))
    try:
        text = content.decode(encoding=TEXT_ENCODING)
    except UnicodeDecodeError:
        return SkippedRecord(path=path, reason=REASON_NOT_TEXT)
    try:
        document = json.loads(s=text)
    except (ValueError, RecursionError):
        return SkippedRecord(path=path, reason=REASON_NOT_JSON)
    answer = project_of(document=document)
    if isinstance(answer, Project):
        return answer
    return SkippedRecord(path=path, reason=answer)


def projects(*, paths: HostPaths) -> Registered:
    """Every record of the projects directory: the ``Project`` entries sorted by path string and the records naming
    no project as skipped records (design D4)."""
    directory = paths.projects_dir
    if not directory.is_dir():
        return Registered(projects=(), skipped=())
    found: List[Project] = []
    skipped: List[SkippedRecord] = []
    for path in sorted(directory.glob(pattern=RECORD_PATTERN)):
        answer = read_record(path=path)
        if isinstance(answer, Project):
            found.append(answer)
        else:
            skipped.append(answer)
    found.sort(key=lambda project: str(project.directory))
    return Registered(projects=tuple(found), skipped=tuple(skipped))
