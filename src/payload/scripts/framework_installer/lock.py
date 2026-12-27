"""The installer engine's lock files (issue #168, design D1, D10, D11 and § Lock and checksum file).

A project's installation is two committed text files at its root (D1): ``config/framework-lock.json``
(``LOCK_PATH``) and ``config/framework-lock.sha256`` (``CHECKSUM_PATH``). ``Lock`` is one installation: the release
tag, the chosen groups, each install path's source path in the release, each install path's digest
(``checksums.digest`` of its installed content) and the install paths left to the update run's merge.

``render_lock`` gives the bytes of both files in write order, the checksum file first and the lock JSON last (§ Data
flow, ``install`` step 4 and ``apply`` step 3). The JSON is ``json.dumps(sort_keys=True, indent=2)`` of its five
members plus LF, as UTF-8, with ``groups`` and ``left_to_merge`` sorted, so the same lock gives the same bytes on every
OS (AC-3.5); it holds the tag and paths only, no URL, no commit and no digest (AC-2.4). The checksum file is
``checksums.render_checksums`` of the digests: one ``<hex>␠␠<path>`` LF line per ``files`` key, sorted by path.

``read_lock`` reads both files back. Without the lock JSON it raises ``NoLockError``, the no-lock status of ``verify``
and ``status`` (D10). Every other refusal raises one plain ``InstallerError`` that lists each problem, never a
``NoLockError`` and never a ``RefusedError``, so ``verify`` exits with the error status on a corrupt lock (AC-10.2):

* the checksum file is missing, or ``checksums.parse_checksums`` refuses it;
* the lock JSON is not a UTF-8 JSON object, or its ``format`` is not the integer ``LOCK_FORMAT``;
* a member has the wrong shape: ``release_tag`` a non-empty string, ``groups`` and ``left_to_merge`` lists of
  non-empty strings, ``files`` an object of install path to source path;
* a ``files`` key has no checksum line, or a checksum line names no ``files`` key (AC-2.2);
* a ``left_to_merge`` path is not a ``files`` key;
* ``paths.checked_path`` refuses a ``files`` key or its source path (a ``left_to_merge`` path is a ``files`` key, so
  that check covers it too).

``render_lock`` refuses a ``Lock`` that breaks the last three rules, so the engine never writes a lock it would refuse
to read. Both files are read with each CR LF as LF (D11), so a CR LF checkout of them reads as the files the engine
wrote. ``read_lock_listing`` reads the lock JSON alone, for ``status`` (AC-7.2): the tag and the sorted install paths,
judged by the same rules for that file.

Standard library only, and pure (design § Components): no process and no git runner; it reads the two files only.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Collection, Dict, List, Mapping, Sequence, Tuple

from framework_installer.checksums import normalised, parse_checksums, render_checksums
from framework_installer.errors import InstallerError, NoLockError, RefusedError
from framework_installer.paths import checked_path

# --- The files (design D1) ------------------------------------------------------------------------------------------
LOCK_PATH = "config/framework-lock.json"
CHECKSUM_PATH = "config/framework-lock.sha256"
#: The one lock `format` this engine reads; it refuses every other (§ Lock and checksum file).
LOCK_FORMAT = 1
TEXT_ENCODING = "utf-8"
LINE_END = "\n"
JSON_INDENT = 2

# --- The lock JSON's members (§ Lock and checksum file) -------------------------------------------------------------
FIELD_FORMAT = "format"
FIELD_RELEASE_TAG = "release_tag"
FIELD_GROUPS = "groups"
FIELD_FILES = "files"
FIELD_LEFT_TO_MERGE = "left_to_merge"

# --- How the messages name what they judge --------------------------------------------------------------------------
INSTALL_PATH_WHAT = f"{FIELD_FILES} install path"
SOURCE_PATH_WHAT = f"{FIELD_FILES} source path"
READ_WHERE = f"the lock {LOCK_PATH}"
RENDER_WHERE = "the lock to write"
MESSAGE_NO_LOCK = f"the project holds no lock: {LOCK_PATH} does not exist"


# --- The lock -------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Lock:
    """One installation, built by keyword: the `release_tag`; the chosen `groups`; `files`, each install path's source
    path in the release; `digests`, each install path's `checksums.digest` of its installed content (64 lower-case
    hexadecimal digits); and `left_to_merge`, the install paths left to the update run's merge."""

    release_tag: str
    groups: Collection[str]
    files: Mapping[str, str]
    digests: Mapping[str, str]
    left_to_merge: Collection[str]


def _raise_if_any(*, problems: Sequence[str], where: str) -> None:
    """One `InstallerError` listing every one of `problems`, when there is one."""
    if problems:
        raise InstallerError(message=f"{where}: {'; '.join(problems)}", details=problems)


def _path_problems(*, text: str, what: str) -> List[str]:
    """The refusal of `paths.checked_path` for `text`, as a problem line, or none when the path rule accepts it."""
    try:
        checked_path(text=text, what=what)
    except RefusedError as error:
        return [error.message]
    return []


def _lock_problems(*, lock: Lock) -> List[str]:
    """Every rule of § Lock and checksum file that `lock` breaks: a `files` key or source path `checked_path` refuses,
    a `files` key with no digest, a digest of no `files` key, and a `left_to_merge` path that is not a `files` key."""
    problems: List[str] = []
    for target, source in lock.files.items():
        problems.extend(_path_problems(text=target, what=INSTALL_PATH_WHAT))
        problems.extend(_path_problems(text=source, what=SOURCE_PATH_WHAT))
    named = set(lock.files)
    problems.extend(
        f"{FIELD_FILES} names {path!r}, which {CHECKSUM_PATH} has no line for"
        for path in sorted(named - set(lock.digests))
    )
    problems.extend(
        f"{CHECKSUM_PATH} has a line for {path!r}, which {FIELD_FILES} does not name"
        for path in sorted(set(lock.digests) - named)
    )
    problems.extend(
        f"{FIELD_LEFT_TO_MERGE} names {path!r}, which {FIELD_FILES} does not name"
        for path in sorted(set(lock.left_to_merge) - named)
    )
    return problems


# --- Writing the lock -----------------------------------------------------------------------------------------------


def render_lock(*, lock: Lock) -> Mapping[str, bytes]:
    """The two lock files of `lock`, each path relative to the root mapped to the file's bytes, in write order: the
    checksum file (`CHECKSUM_PATH`) first and the lock JSON (`LOCK_PATH`) last. A `lock` that `read_lock` would refuse
    raises `InstallerError` listing every problem."""
    _raise_if_any(problems=_lock_problems(lock=lock), where=RENDER_WHERE)
    document: Dict[str, Any] = {
        FIELD_FORMAT: LOCK_FORMAT,
        FIELD_RELEASE_TAG: lock.release_tag,
        FIELD_GROUPS: sorted(lock.groups),
        FIELD_FILES: dict(lock.files),
        FIELD_LEFT_TO_MERGE: sorted(lock.left_to_merge),
    }
    text = json.dumps(obj=document, sort_keys=True, indent=JSON_INDENT) + LINE_END
    return {
        CHECKSUM_PATH: render_checksums(digests=lock.digests),
        LOCK_PATH: text.encode(encoding=TEXT_ENCODING),
    }


# --- Reading the lock -----------------------------------------------------------------------------------------------


def _read(*, root: Path, relative: str, when_absent: InstallerError) -> bytes:
    """The bytes of the file `relative` names below `root`; an absent file raises `when_absent`, and a file that
    cannot be read raises `InstallerError` naming it."""
    try:
        return (root / relative).read_bytes()
    except (FileNotFoundError, NotADirectoryError):
        raise when_absent from None
    except OSError as error:
        reason = error.strerror or str(error) or type(error).__name__
        raise InstallerError(message=f"{relative} cannot be read: {reason}") from None


def _document(*, data: bytes) -> Dict[str, Any]:
    """The JSON object the lock JSON `data` holds, each CR LF read as LF; bytes that are not one raise."""
    try:
        document: object = json.loads(s=normalised(data=data).decode(encoding=TEXT_ENCODING))
    except UnicodeDecodeError:
        problem = f"not {TEXT_ENCODING} text"
    except json.JSONDecodeError as error:
        problem = f"not valid JSON: {error.msg} at line {error.lineno}, column {error.colno}"
    except (ValueError, RecursionError) as error:
        # An integer over the interpreter's digit limit, or nesting deeper than the recursion limit.
        problem = f"not valid JSON: {type(error).__name__}"
    else:
        if isinstance(document, dict):
            return document
        problem = "not a JSON object"
    raise InstallerError(message=f"{READ_WHERE}: {problem}")


def _check_format(*, document: Mapping[str, Any]) -> None:
    """Refuse a lock whose `format` is not the integer `LOCK_FORMAT` (a missing one, `true`, `1.0` or `"1"`)."""
    if FIELD_FORMAT not in document:
        raise InstallerError(message=f"{READ_WHERE}: no {FIELD_FORMAT}; this engine reads format {LOCK_FORMAT}")
    value = document[FIELD_FORMAT]
    if isinstance(value, bool) or not isinstance(value, int) or value != LOCK_FORMAT:
        raise InstallerError(
            message=f"{READ_WHERE}: {FIELD_FORMAT} {value!r} is unknown; this engine reads format {LOCK_FORMAT}"
        )


def _text(*, document: Mapping[str, Any], name: str, problems: List[str]) -> str:
    """The member `name`, a non-empty string; anything else is added to `problems`."""
    value = document.get(name)
    if isinstance(value, str) and value:
        return value
    problems.append(f"{name} is not a non-empty string")
    return ""


def _names(*, document: Mapping[str, Any], name: str, problems: List[str]) -> List[str]:
    """The member `name`, a list of non-empty strings; anything else is added to `problems`."""
    value = document.get(name)
    if isinstance(value, list) and all(isinstance(item, str) and item for item in value):
        return list(value)
    problems.append(f"{name} is not a list of non-empty strings")
    return []


def _files(*, document: Mapping[str, Any], problems: List[str]) -> Dict[str, str]:
    """The member `files`, an object of install path to source path; anything else is added to `problems`."""
    value = document.get(FIELD_FILES)
    if isinstance(value, dict) and all(isinstance(source, str) for source in value.values()):
        return dict(value)
    problems.append(f"{FIELD_FILES} is not an object of install path to source path")
    return {}


def _lock_document(*, root: Path) -> Dict[str, Any]:
    """The JSON object `root / LOCK_PATH` holds, its `format` checked; without the file it raises `NoLockError`."""
    data = _read(root=root, relative=LOCK_PATH, when_absent=NoLockError(message=MESSAGE_NO_LOCK))
    document = _document(data=data)
    _check_format(document=document)
    return document


def read_lock_listing(*, root: Path) -> Tuple[str, List[str]]:
    """The release tag and the sorted install paths of `root`'s lock JSON, judged as `read_lock` judges that file,
    without opening the checksum file (`status`, AC-7.2). Without the lock JSON it raises `NoLockError`; a lock JSON
    `read_lock` would refuse for its own content raises `InstallerError` listing every problem."""
    document = _lock_document(root=root)
    problems: List[str] = []
    release_tag = _text(document=document, name=FIELD_RELEASE_TAG, problems=problems)
    paths = sorted(_files(document=document, problems=problems))
    for path in paths:
        problems.extend(_path_problems(text=path, what=INSTALL_PATH_WHAT))
    _raise_if_any(problems=problems, where=READ_WHERE)
    return release_tag, paths


def read_lock(*, root: Path) -> Lock:
    """The `Lock` that `root / LOCK_PATH` and `root / CHECKSUM_PATH` hold. Without the lock JSON it raises
    `NoLockError` (D10); every other refusal of § Lock and checksum file raises one `InstallerError` listing every
    problem."""
    document = _lock_document(root=root)
    checksum_data = _read(
        root=root,
        relative=CHECKSUM_PATH,
        when_absent=InstallerError(message=f"{READ_WHERE}: its checksum file {CHECKSUM_PATH} does not exist"),
    )
    problems: List[str] = []
    release_tag = _text(document=document, name=FIELD_RELEASE_TAG, problems=problems)
    groups = _names(document=document, name=FIELD_GROUPS, problems=problems)
    files = _files(document=document, problems=problems)
    left_to_merge = _names(document=document, name=FIELD_LEFT_TO_MERGE, problems=problems)
    _raise_if_any(problems=problems, where=READ_WHERE)
    lock = Lock(
        release_tag=release_tag,
        groups=tuple(groups),
        files=files,
        digests=dict(parse_checksums(data=checksum_data)),
        left_to_merge=tuple(left_to_merge),
    )
    _raise_if_any(problems=_lock_problems(lock=lock), where=READ_WHERE)
    return lock
