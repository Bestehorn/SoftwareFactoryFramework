"""The installer engine's lock files (issue #168, design D1, D10, D11 and § Lock and checksum file; issue #170, design
D1 and D7 "Recording"; issue #169, design D2).

A project's installation is two committed text files at its root (D1): ``config/framework-lock.json``
(``LOCK_PATH``) and ``config/framework-lock.sha256`` (``CHECKSUM_PATH``). ``Lock`` is one installation: the release
tag, the chosen groups, each install path's source path in the release, each install path's digest
(``checksums.digest`` of its installed content), the install paths left to the update run's merge and the release tags
the lock holds (issue #171, design D1; none when it is built without them). Beside those it holds four records, each
empty by default (issue #170 D1): ``classes``, each recorded path's ownership class, one of ``ownership.CLASSES``;
``reasons``, the reason of each ``project`` path; ``overlays``, the project's recorded changes (``overlays.Overlay``
items in the lock's order); and ``framework_entries``, each structured install path's entry identities
(``structured.Identity`` tuples, D4). ``Lock.class_of`` gives a path's recorded class, and ``managed`` for a path the
lock records none for (UB-3). Last, ``bases``, empty by default (issue #169 D2): each based install path's ``Base``.

A base is the framework version a ``merged`` path held at adoption (#169 D2). ``Base`` holds exactly one of
``release``, a release tag that orders strictly before the lock's ``release_tag`` by ``release_key``, and ``marker``,
the install path of a marker, one of ``framework_update_check.MARKER_PATHS`` as POSIX text (``BASE_MARKERS``), whose
commit is the base when the base is read. A based path's ``files`` value is its source path in the base, and its
checksum line the digest of its content at adoption. The lock holds no commit for a marker base.

``LOCK_PATH`` is ``framework_update_check.LOCK_RELATIVE`` and ``FIELD_HELD_RELEASES`` the check's own constant
(#171 D2), so the check, the update step ``file`` and the engine name one file and one member. A hold is a release
tag the check's guarded reading of a tag accepts, ``framework_update_check.is_release_tag``: a string
``release_tag_key`` accepts and does not raise ``ValueError`` on.

``render_lock`` gives the bytes of both files in write order, the checksum file first and the lock JSON last (§ Data
flow, ``install`` step 4 and ``apply`` step 3). The JSON is ``json.dumps(sort_keys=True, indent=2)`` of its five
members plus LF, as UTF-8, with ``groups`` and ``left_to_merge`` sorted, so the same lock gives the same bytes on every
OS (AC-3.5); it holds the tag and paths only, no URL, no commit and no digest (AC-2.4). Each of the four records is a
member only when it is not empty, so a lock without them renders #168's bytes: ``classes`` and ``reasons`` as objects of
path to text, ``overlays`` as a list of objects, and ``framework_entries`` as an object of path to a list of
identities, each a list of strings. A lock that holds a release adds the member ``held_releases``: its holds sorted by
``release_tag_key`` (equal keys by their text), each tag once; a lock with no hold has no such member and renders the
bytes it rendered before #171 (UB-5). A lock with bases adds the member ``bases``: an object of install path to
``{"release": <tag>}`` or ``{"marker": <path>}``, sorted by path; a lock without bases has no such member and renders
the bytes it rendered before #169 (UB-1). ``LOCK_FORMAT`` stays 1 (#170 D1, #171 D1, #169 D2). The checksum file is
``checksums.render_checksums`` of the digests: one ``<hex>␠␠<path>`` LF line per ``files`` key, sorted by path; a
structured path, which is no ``files`` key, has none, a hold has none, and a base adds none.

Recording an overlay (design D7 "Recording"). A project records a change to a framework file's installed content by
editing the lock JSON; no verb writes one. It adds to the top-level ``overlays`` list one object per change, in the
order the changes apply, each with ``path`` (the install path it changes, one ``paths.checked_path`` accepts), ``kind``
and that kind's members, no other member, and every value a string with no CR:

* ``{"path": ..., "kind": "replace", "text": <not empty>, "replacement": ...}``: each occurrence of ``text`` is
  replaced with ``replacement``;
* ``{"path": ..., "kind": "front-matter", "line": <one line, not empty>}``: ``line`` is added as the last line of the
  front matter, unless the front matter holds it already;
* ``{"path": ..., "kind": "parameter", "name": <[A-Za-z_][A-Za-z0-9_]*>, "value": ...}``: each placeholder
  ``{{name}}`` is replaced with ``value``;
* ``{"path": ..., "kind": "exclude"}``: the path is taken out of the files the release installs.

``apply`` on a ``framework-update-*`` branch applies them to the release's content after the row's rewrite and records
the overlaid content's digest; an overlay that does not apply names its path ``changed since install``
(``overlays.overlaid``, AC-7.2, AC-7.3).

``read_lock`` reads both files back, and each of the four records and the bases when present (an absent one is
empty). Without the lock JSON it raises ``NoLockError``, the no-lock status of ``verify`` and ``status`` (D10). Every
other refusal raises one plain ``InstallerError`` that lists each problem, never a ``NoLockError`` and never a
``RefusedError``, so ``verify``, ``plan`` and ``apply`` exit with the error status on a corrupt lock (AC-10.2,
AC-1.5):

* the checksum file is missing, or ``checksums.parse_checksums`` refuses it;
* the lock JSON is not a UTF-8 JSON object, or its ``format`` is not the integer ``LOCK_FORMAT``;
* a member has the wrong shape: ``release_tag`` a non-empty string, ``groups`` and ``left_to_merge`` lists of
  non-empty strings, ``files`` an object of install path to source path; ``classes`` and ``reasons`` objects of path to
  a string, ``overlays`` a list of objects, ``framework_entries`` an object of path to a list of lists of strings,
  ``held_releases`` (when present) a list, ``bases`` (when present) an object of path to objects, each holding no
  member but ``release`` and ``marker`` and every value a string (#169 D2);
* a ``files`` key has no checksum line, or a checksum line names no ``files`` key (AC-2.2);
* a ``left_to_merge`` path is neither a ``files`` key nor a ``framework_entries`` key;
* ``paths.checked_path`` refuses a ``files`` key or its source path;
* a ``held_releases`` entry is no release tag by the check's guarded reading (#171 D1). No member and ``[]`` are no
  hold;
* a class is none of ``ownership.CLASSES`` (AC-1.5), or names a path that is neither a ``files`` key nor a
  ``framework_entries`` key; a ``framework_entries`` key is a ``files`` key, or its class is neither ``structured``
  nor ``project``; any other path has the class ``structured``;
* a ``reasons`` key's class is not ``project``, or its text is blank; a ``project`` path has no reason;
* an overlay breaks a rule of D7 "Shape" (``overlays.overlay_problems``: an unknown ``kind``, a missing or an extra
  member, a CR among them, AC-1.5);
* a ``framework_entries`` key is none of D3's three paths (``layout.STRUCTURED_TARGETS``), or one of its identities has
  not its format's shape (D4);
* a base holds both or neither of ``release`` and ``marker``; its key is no ``files`` key, or its class is not
  ``merged``; its ``release`` is no release tag by the check's guarded reading or does not order strictly before
  ``release_tag`` by ``release_key``; its ``marker`` is none of ``BASE_MARKERS``, compared as exact text, so a
  backslash is no separator (#169 D2).

``render_lock`` refuses a ``Lock`` that breaks any rule after the member shapes, so the engine never writes a lock it
would refuse to read: render and read refuse the same holds, the same records and the same bases. Both files are read
with each CR LF as LF (D11), so a CR LF checkout of them reads as the files the engine wrote. ``lock_from_bytes``
judges the bytes of the two files by the same rules, factored out of ``read_lock``, for the locks the rollback verb
reads from a commit (#171 D4 step 5); both read the holds, the four records and the bases. ``read_lock_listing`` reads
the lock JSON alone, for ``status`` (AC-7.2): the tag and the sorted install paths, judged by the same rules for that
file, none of the four records among them (UB-9); it reads neither ``held_releases`` nor ``bases``.

``held_after(holds, release)`` is the tags of ``holds`` newer than ``release`` by ``release_tag_key``, each once and
sorted (#171 D6): the holds that ``apply`` and the rollback verb write. A tag that is no release tag raises
``InstallerError``. ``release_key(tag)`` is that order's key and that refusal, shared by the hold order, ``held_after``
and ``verifying.check_history``.

Standard library only, and pure (design § Components): no process and no git runner; it reads the two files only.
The sibling script ``framework_update_check`` is imported by name from the directory the package sits in (design D9).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Callable, Collection, Dict, FrozenSet, Iterable, List, Mapping, Optional, Sequence, Tuple

import framework_update_check

from framework_installer.checksums import normalised, parse_checksums, render_checksums
from framework_installer.errors import InstallerError, NoLockError, RefusedError
from framework_installer.layout import (
    STRUCTURED_CLAUDE_MD,
    STRUCTURED_GITIGNORE,
    STRUCTURED_SETTINGS,
    STRUCTURED_TARGETS,
)
from framework_installer.overlays import FIELD_KIND, FIELD_PATH, Overlay, overlay_problems
from framework_installer.ownership import CLASS_MANAGED, CLASS_MERGED, CLASS_PROJECT, CLASS_STRUCTURED, CLASSES
from framework_installer.paths import checked_path
from framework_installer.structured import COMMENT_PREFIX, FIELD_HOOKS, FIELD_PERMISSIONS, HEADING_PREFIX, Identity

# --- The files (design D1; #171 D2) ---------------------------------------------------------------------------------
LOCK_PATH = framework_update_check.LOCK_RELATIVE
CHECKSUM_PATH = "config/framework-lock.sha256"
#: The one lock `format` this engine reads; it refuses every other (§ Lock and checksum file). A hold keeps it (#171).
LOCK_FORMAT = 1
TEXT_ENCODING = "utf-8"
LINE_END = "\n"
JSON_INDENT = 2

# --- The lock JSON's members (§ Lock and checksum file; #171 D1) ----------------------------------------------------
FIELD_FORMAT = "format"
FIELD_RELEASE_TAG = "release_tag"
FIELD_GROUPS = "groups"
FIELD_FILES = "files"
FIELD_LEFT_TO_MERGE = "left_to_merge"
FIELD_HELD_RELEASES = framework_update_check.FIELD_HELD_RELEASES

# --- The lock JSON's optional class records (issue #170 design D1), each a member only when it is not empty ---------
FIELD_CLASSES = "classes"
FIELD_REASONS = "reasons"
FIELD_OVERLAYS = "overlays"
FIELD_FRAMEWORK_ENTRIES = "framework_entries"
#: The members of an overlay object that are not its kind's members (D7 "Shape").
OVERLAY_HEAD: FrozenSet[str] = frozenset({FIELD_PATH, FIELD_KIND})
#: The classes a `framework_entries` key may have (D1 "Rules").
STRUCTURED_KEY_CLASSES: FrozenSet[str] = frozenset({CLASS_STRUCTURED, CLASS_PROJECT})
CLASS_LIST = ", ".join(sorted(CLASSES))

# --- The lock JSON's optional bases (issue #169 design D2), a member only when it is not empty ----------------------
FIELD_BASES = "bases"
FIELD_BASE_RELEASE = "release"
FIELD_BASE_MARKER = "marker"
#: The members a base object may hold, in this order; a valid base holds exactly one of them (D2).
BASE_MEMBERS: Tuple[str, ...] = (FIELD_BASE_RELEASE, FIELD_BASE_MARKER)
#: The markers a base may name: `framework_update_check.MARKER_PATHS` as POSIX paths, compared as exact text (D2).
BASE_MARKERS: Tuple[str, ...] = tuple(marker.as_posix() for marker in framework_update_check.MARKER_PATHS)
MARKER_LIST = ", ".join(BASE_MARKERS)
#: The value of a base's member it does not hold (D2).
NO_BASE_TEXT = ""

# --- The identities of D4's formats ---------------------------------------------------------------------------------
#: A permission rule's identity: `("permissions", <list name>, <rule>)`.
PERMISSION_IDENTITY_LENGTH = 3
#: A hook group's identity: `("hooks", <Event>)` for the dispatcher's, with its canonical JSON third for any other.
HOOK_IDENTITY_LENGTHS: FrozenSet[int] = frozenset({2, 3})
#: A section's or a line's identity: `(<heading line>,)` or `(<the line without trailing white space>,)`.
TEXT_IDENTITY_LENGTH = 1

# --- How the messages name what they judge --------------------------------------------------------------------------
INSTALL_PATH_WHAT = f"{FIELD_FILES} install path"
SOURCE_PATH_WHAT = f"{FIELD_FILES} source path"
READ_WHERE = f"the lock {LOCK_PATH}"
RENDER_WHERE = "the lock to write"
MESSAGE_NO_LOCK = f"the project holds no lock: {LOCK_PATH} does not exist"
RECORDED_WHAT = f"neither {FIELD_FILES} nor {FIELD_FRAMEWORK_ENTRIES} names"
MESSAGE_NOT_RELEASE_TAG = "{tag!r} is not a release tag"

#: A release tag's order, `framework_update_check.release_tag_key`'s `(year, month, day, N)`.
TagKey = Tuple[int, int, int, int]


# --- The lock -------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Base:
    """The framework version a `merged` install path held at adoption (issue #169 D2), built by keyword: `release`, a
    release tag that orders strictly before the lock's `release_tag`, or `marker`, the install path of a marker (one of
    `BASE_MARKERS`) whose commit is the base when it is read. Exactly one of the two is not empty."""

    release: str = NO_BASE_TEXT
    marker: str = NO_BASE_TEXT


@dataclass(frozen=True)
class Lock:
    """One installation, built by keyword: the `release_tag`; the chosen `groups`; `files`, each install path's source
    path in the release; `digests`, each install path's `checksums.digest` of its installed content (64 lower-case
    hexadecimal digits); and `left_to_merge`, the install paths left to the update run's merge. Then the four records
    of issue #170 D1, each empty by default: `classes`, each recorded path's class; `reasons`, each `project` path's
    reason; `overlays`, the project's recorded changes in the lock's order (D7); and `framework_entries`, each
    structured install path's entry identities (D4). Then `holds`, the release tags the lock holds (#171 D1), none
    when it is built without them. Last, `bases`, each based install path's `Base` (#169 D2), none when it is built
    without them."""

    release_tag: str
    groups: Collection[str]
    files: Mapping[str, str]
    digests: Mapping[str, str]
    left_to_merge: Collection[str]
    classes: Mapping[str, str] = field(default_factory=dict)
    reasons: Mapping[str, str] = field(default_factory=dict)
    overlays: Sequence[Overlay] = ()
    framework_entries: Mapping[str, Tuple[Identity, ...]] = field(default_factory=dict)
    holds: Collection[str] = ()
    bases: Mapping[str, Base] = field(default_factory=dict)

    def class_of(self, *, path: str) -> str:
        """The class the lock records for `path`, and `managed` for a path it records none for (UB-3, DL-003)."""
        return self.classes.get(path, CLASS_MANAGED)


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


def _is_one_of(*, value: object, names: Collection[str]) -> bool:
    """`value` is a string among `names` (a value of the wrong type is none of them, and never hashed)."""
    return isinstance(value, str) and value in names


# --- The identity shapes of D4's formats ----------------------------------------------------------------------------


def _settings_identity(*, identity: Identity) -> bool:
    """`identity` is one of `SettingsEntriesFormat`'s: `("permissions", <list name>, <rule>)`, `("hooks", <Event>)`
    or `("hooks", <Event>, <canonical JSON>)` (D4)."""
    if not identity:
        return False
    if identity[0] == FIELD_PERMISSIONS:
        return len(identity) == PERMISSION_IDENTITY_LENGTH
    return identity[0] == FIELD_HOOKS and len(identity) in HOOK_IDENTITY_LENGTHS


def _section_identity(*, identity: Identity) -> bool:
    """`identity` is one of `SectionFormat`'s: `(<heading line>,)`, one line that starts with `## ` (D4)."""
    if len(identity) != TEXT_IDENTITY_LENGTH:
        return False
    heading = identity[0]
    return heading.startswith(HEADING_PREFIX) and LINE_END not in heading


def _line_identity(*, identity: Identity) -> bool:
    """`identity` is one of `LineFormat`'s: `(<line>,)`, one line that is not blank, is no comment and has no trailing
    white space (D4)."""
    if len(identity) != TEXT_IDENTITY_LENGTH:
        return False
    line = identity[0]
    return bool(line) and line == line.rstrip() and not line.startswith(COMMENT_PREFIX) and LINE_END not in line


#: Each of D3's structured install paths and whether an identity has its format's shape (D1 "Rules", D4).
IDENTITY_SHAPES: Mapping[str, Callable[..., bool]] = MappingProxyType(
    {
        STRUCTURED_SETTINGS: _settings_identity,
        STRUCTURED_CLAUDE_MD: _section_identity,
        STRUCTURED_GITIGNORE: _line_identity,
    }
)


# --- The rules (§ Lock and checksum file; issue #170 design D1 "Rules") ---------------------------------------------


def _file_problems(*, lock: Lock) -> List[str]:
    """A `files` key or source path `checked_path` refuses, a `files` key with no digest, a digest of no `files` key,
    and a `left_to_merge` path that is neither a `files` key nor a `framework_entries` key."""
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
        f"{FIELD_LEFT_TO_MERGE} names {path!r}, which {RECORDED_WHAT}"
        for path in sorted(set(lock.left_to_merge) - named - set(lock.framework_entries))
    )
    return problems


def _hold_problems(*, lock: Lock) -> List[str]:
    """A hold the check's guarded reading of a tag refuses (#171 D1, `framework_update_check.is_release_tag`)."""
    return [
        f"{FIELD_HELD_RELEASES} holds {hold!r}, which is not a release tag"
        for hold in lock.holds
        if not framework_update_check.is_release_tag(value=hold)
    ]


def _class_problems(*, lock: Lock) -> List[str]:
    """A class that is none of `CLASSES` (AC-1.5), a class for a path the lock records in neither `files` nor
    `framework_entries`, and the class `structured` for a path that is no `framework_entries` key."""
    recorded = set(lock.files) | set(lock.framework_entries)
    problems: List[str] = []
    for path in sorted(lock.classes):
        value = lock.classes[path]
        if not _is_one_of(value=value, names=CLASSES):
            problems.append(f"{FIELD_CLASSES} gives {path!r} the class {value!r}, which is none of {CLASS_LIST}")
        if path not in recorded:
            problems.append(f"{FIELD_CLASSES} names {path!r}, which {RECORDED_WHAT}")
        elif value == CLASS_STRUCTURED and path not in lock.framework_entries:
            problems.append(
                f"{FIELD_CLASSES} gives {path!r} the class {CLASS_STRUCTURED}, which only a "
                f"{FIELD_FRAMEWORK_ENTRIES} key has"
            )
    return problems


def _base_release_problems(*, path: str, release: str, release_tag: str) -> List[str]:
    """A base `release` of `path` that the check's guarded reading of a tag refuses, or that does not order strictly
    before `release_tag` by `release_key` (D2); neither tag reaches `release_key` unless that reading accepts it."""
    given = f"{FIELD_BASES} gives {path!r} the {FIELD_BASE_RELEASE} {release!r}"
    if not framework_update_check.is_release_tag(value=release):
        return [f"{given}, which is not a release tag"]
    if not framework_update_check.is_release_tag(value=release_tag) or (
        release_key(tag=release) >= release_key(tag=release_tag)
    ):
        return [f"{given}, which does not order before the {FIELD_RELEASE_TAG} {release_tag!r}"]
    return []


def _base_problems(*, lock: Lock) -> List[str]:
    """A base with both or neither of `release` and `marker`, on a path that is no `files` key or whose class is not
    `merged`, with a `release` `_base_release_problems` refuses, or with a `marker` that is none of `BASE_MARKERS` as
    exact text (issue #169 D2)."""
    problems: List[str] = []
    for path in sorted(lock.bases):
        base = lock.bases[path]
        if base.release and base.marker:
            problems.append(
                f"{FIELD_BASES} of {path!r} holds both a {FIELD_BASE_RELEASE} and a {FIELD_BASE_MARKER}, not one"
            )
        elif not base.release and not base.marker:
            problems.append(f"{FIELD_BASES} of {path!r} holds neither a {FIELD_BASE_RELEASE} nor a {FIELD_BASE_MARKER}")
        value = lock.class_of(path=path)
        if path not in lock.files:
            problems.append(f"{FIELD_BASES} names {path!r}, which {FIELD_FILES} does not name")
        elif value != CLASS_MERGED:
            problems.append(f"{FIELD_BASES} names {path!r}, whose class is {value!r}, not {CLASS_MERGED}")
        if base.release:
            problems.extend(_base_release_problems(path=path, release=base.release, release_tag=lock.release_tag))
        if base.marker and not _is_one_of(value=base.marker, names=BASE_MARKERS):
            problems.append(
                f"{FIELD_BASES} gives {path!r} the {FIELD_BASE_MARKER} {base.marker!r}, which is none of {MARKER_LIST}"
            )
    return problems


def _reason_problems(*, lock: Lock) -> List[str]:
    """A reason for a path whose class is not `project`, a blank reason, and a `project` path with no reason."""
    problems: List[str] = []
    for path in sorted(lock.reasons):
        value = lock.class_of(path=path)
        if value != CLASS_PROJECT:
            problems.append(
                f"{FIELD_REASONS} holds a reason for {path!r}, whose class is {value!r}, not {CLASS_PROJECT}"
            )
        reason = lock.reasons[path]
        if not isinstance(reason, str) or not reason.strip():
            problems.append(f"{FIELD_REASONS} holds a blank reason for {path!r}")
    problems.extend(
        f"{FIELD_CLASSES} gives {path!r} the class {CLASS_PROJECT}, and {FIELD_REASONS} holds no reason for it"
        for path in sorted(lock.classes)
        if lock.classes[path] == CLASS_PROJECT and path not in lock.reasons
    )
    return problems


def _overlay_problems(*, lock: Lock) -> List[str]:
    """Each rule of D7 "Shape" an overlay breaks (`overlays.overlay_problems`), with the overlay's place in the list."""
    return [
        f"{FIELD_OVERLAYS} item {index}: {problem}"
        for index, overlay in enumerate(lock.overlays)
        for problem in overlay_problems(overlay=overlay)
    ]


def _entry_problems(*, lock: Lock) -> List[str]:
    """A `framework_entries` key that is a `files` key, whose class is neither `structured` nor `project`, or that is
    none of D3's three paths, and an identity without its format's shape (D4)."""
    problems: List[str] = []
    for path in sorted(lock.framework_entries):
        if path in lock.files:
            problems.append(f"{FIELD_FRAMEWORK_ENTRIES} names {path!r}, which is a {FIELD_FILES} key too")
        value = lock.class_of(path=path)
        if not _is_one_of(value=value, names=STRUCTURED_KEY_CLASSES):
            problems.append(
                f"{FIELD_FRAMEWORK_ENTRIES} names {path!r}, whose class {value!r} is neither {CLASS_STRUCTURED} "
                f"nor {CLASS_PROJECT}"
            )
        shape = IDENTITY_SHAPES.get(path)
        if shape is None:
            problems.append(
                f"{FIELD_FRAMEWORK_ENTRIES} names {path!r}, which is none of {', '.join(STRUCTURED_TARGETS)}"
            )
            continue
        problems.extend(
            f"{FIELD_FRAMEWORK_ENTRIES} of {path!r}: {list(identity)!r} is not an identity of its format"
            for identity in lock.framework_entries[path]
            if not shape(identity=tuple(identity))
        )
    return problems


def _lock_problems(*, lock: Lock) -> List[str]:
    """Every rule of § Lock and checksum file, of #171 D1 (the holds), of issue #170 D1 "Rules" and of issue #169 D2
    (the bases) that `lock` breaks."""
    return [
        *_file_problems(lock=lock),
        *_hold_problems(lock=lock),
        *_class_problems(lock=lock),
        *_base_problems(lock=lock),
        *_reason_problems(lock=lock),
        *_overlay_problems(lock=lock),
        *_entry_problems(lock=lock),
    ]


# --- The holds (#171 design D1 and D6) ------------------------------------------------------------------------------


def release_key(*, tag: str) -> TagKey:
    """`release_tag_key` of `tag`; a `tag` the check's guarded reading refuses raises `InstallerError` naming it."""
    key: Optional[TagKey] = None
    if framework_update_check.is_release_tag(value=tag):
        key = framework_update_check.release_tag_key(tag=tag)
    if key is None:
        raise InstallerError(message=MESSAGE_NOT_RELEASE_TAG.format(tag=tag))
    return key


def _in_tag_order(*, tags: Iterable[str]) -> Tuple[str, ...]:
    """`tags`, each once, sorted by `release_tag_key` and, for an equal key (`v2026.01.06` and `v2026.01.06.0`), by
    their text, so the same holds give the same order on every run."""
    return tuple(sorted(set(tags), key=lambda tag: (release_key(tag=tag), tag)))


def held_after(*, holds: Collection[str], release: str) -> Tuple[str, ...]:
    """The tags of `holds` newer than `release` by `release_tag_key`, each once and sorted (#171 D6): a tag equal to
    or older than `release` is left out. A tag of `holds`, or a `release`, that is no release tag raises
    `InstallerError`."""
    floor = release_key(tag=release)
    return _in_tag_order(tags=[hold for hold in holds if release_key(tag=hold) > floor])


# --- Writing the lock -----------------------------------------------------------------------------------------------


def _overlay_record(*, overlay: Overlay) -> Dict[str, str]:
    """`overlay`'s object in the lock JSON: its kind's members, `path` and `kind` (D7 "Shape")."""
    return {**dict(overlay.members), FIELD_PATH: overlay.path, FIELD_KIND: overlay.kind}


def _class_records(*, lock: Lock) -> Dict[str, Any]:
    """The four records of `lock` as lock JSON members, each only when it is not empty (D1 "Members")."""
    members: Dict[str, Any] = {}
    if lock.classes:
        members[FIELD_CLASSES] = dict(lock.classes)
    if lock.reasons:
        members[FIELD_REASONS] = dict(lock.reasons)
    if lock.overlays:
        members[FIELD_OVERLAYS] = [_overlay_record(overlay=overlay) for overlay in lock.overlays]
    if lock.framework_entries:
        members[FIELD_FRAMEWORK_ENTRIES] = {
            path: [list(identity) for identity in identities] for path, identities in lock.framework_entries.items()
        }
    return members


def _base_record(*, base: Base) -> Dict[str, str]:
    """`base`'s object in the lock JSON: each of its members that is not empty, `release` or `marker` (D2)."""
    members = {FIELD_BASE_RELEASE: base.release, FIELD_BASE_MARKER: base.marker}
    return {name: value for name, value in members.items() if value}


def render_lock(*, lock: Lock) -> Mapping[str, bytes]:
    """The two lock files of `lock`, each path relative to the root mapped to the file's bytes, in write order: the
    checksum file (`CHECKSUM_PATH`) first and the lock JSON (`LOCK_PATH`) last. The JSON holds `held_releases`, the
    holds in tag order and each once, only when `lock` holds a release (#171 D1), and `bases`, sorted by path, only
    when `lock` holds a base (#169 D2). A `lock` that `read_lock` would refuse raises `InstallerError` listing every
    problem."""
    _raise_if_any(problems=_lock_problems(lock=lock), where=RENDER_WHERE)
    document: Dict[str, Any] = {
        FIELD_FORMAT: LOCK_FORMAT,
        FIELD_RELEASE_TAG: lock.release_tag,
        FIELD_GROUPS: sorted(lock.groups),
        FIELD_FILES: dict(lock.files),
        FIELD_LEFT_TO_MERGE: sorted(lock.left_to_merge),
        **_class_records(lock=lock),
    }
    holds = _in_tag_order(tags=lock.holds)
    if holds:
        document[FIELD_HELD_RELEASES] = list(holds)
    if lock.bases:
        document[FIELD_BASES] = {path: _base_record(base=lock.bases[path]) for path in sorted(lock.bases)}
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


def _texts_by_path(*, document: Mapping[str, Any], name: str, what: str, problems: List[str]) -> Dict[str, str]:
    """The optional member `name`, an object of path to a string (`what`), empty when absent; anything else is added
    to `problems`."""
    if name not in document:
        return {}
    value = document[name]
    if isinstance(value, dict) and all(isinstance(text, str) for text in value.values()):
        return dict(value)
    problems.append(f"{name} is not an object of path to {what}")
    return {}


def _overlay(*, item: Mapping[str, Any]) -> Overlay:
    """The `overlays` item `item` as an `Overlay`, each value as the JSON holds it, for `overlays.overlay_problems` to
    judge; a missing `path` or `kind` is None."""
    path: Any = item.get(FIELD_PATH)
    kind: Any = item.get(FIELD_KIND)
    members = {name: value for name, value in item.items() if name not in OVERLAY_HEAD}
    return Overlay(path=path, kind=kind, members=members)


def _overlays(*, document: Mapping[str, Any], problems: List[str]) -> Tuple[Overlay, ...]:
    """The optional member `overlays`, a list of objects, in its order, empty when absent; anything else is added to
    `problems`."""
    if FIELD_OVERLAYS not in document:
        return ()
    value = document[FIELD_OVERLAYS]
    if isinstance(value, list) and all(isinstance(item, dict) for item in value):
        return tuple(_overlay(item=item) for item in value)
    problems.append(f"{FIELD_OVERLAYS} is not a list of objects")
    return ()


def _is_identity_list(*, value: object) -> bool:
    """`value` is a JSON list of identities, each a list of strings."""
    return isinstance(value, list) and all(
        isinstance(identity, list) and all(isinstance(part, str) for part in identity) for identity in value
    )


def _framework_entries(*, document: Mapping[str, Any], problems: List[str]) -> Dict[str, Tuple[Identity, ...]]:
    """The optional member `framework_entries`, an object of path to a list of identities, each a list of strings,
    read as tuples in their order, empty when absent; anything else is added to `problems`."""
    if FIELD_FRAMEWORK_ENTRIES not in document:
        return {}
    value = document[FIELD_FRAMEWORK_ENTRIES]
    if isinstance(value, dict) and all(_is_identity_list(value=identities) for identities in value.values()):
        return {path: tuple(tuple(identity) for identity in identities) for path, identities in value.items()}
    problems.append(
        f"{FIELD_FRAMEWORK_ENTRIES} is not an object of path to lists of identities, each a list of strings"
    )
    return {}


def _holds(*, document: Mapping[str, Any], problems: List[str]) -> List[Any]:
    """The entries of the member `held_releases` (#171 D1): no member is no hold, and a member that is no list (`null`
    included) is added to `problems`. `_lock_problems` judges each entry, as it judges the holds `render_lock`
    writes."""
    if FIELD_HELD_RELEASES not in document:
        return []
    value = document[FIELD_HELD_RELEASES]
    if isinstance(value, list):
        return list(value)
    problems.append(f"{FIELD_HELD_RELEASES} is not a list of release tags")
    return []


def _base_object_problems(*, path: str, item: object) -> List[str]:
    """Each way the base object `item` of `path` is not an object whose members are among `release` and `marker`,
    each a string (D2)."""
    if not isinstance(item, dict):
        return [f"{FIELD_BASES} of {path!r} is not an object"]
    others = sorted(set(item) - set(BASE_MEMBERS))
    return [
        *(
            f"{FIELD_BASES} of {path!r} holds the member {name!r}, which is neither {FIELD_BASE_RELEASE} nor "
            f"{FIELD_BASE_MARKER}"
            for name in others
        ),
        *(
            f"{FIELD_BASES} of {path!r}: its {name} is not a string"
            for name in BASE_MEMBERS
            if name in item and not isinstance(item[name], str)
        ),
    ]


def _bases(*, document: Mapping[str, Any], problems: List[str]) -> Dict[str, Base]:
    """The optional member `bases` (#169 D2), an object of install path to base objects, read as `Base`s, empty when
    absent; a member that is no object, and each base object `_base_object_problems` refuses, is added to `problems`.
    `_lock_problems` judges each `Base`, as it judges the bases `render_lock` writes."""
    if FIELD_BASES not in document:
        return {}
    value = document[FIELD_BASES]
    if not isinstance(value, dict):
        problems.append(f"{FIELD_BASES} is not an object of install path to base objects")
        return {}
    found = [problem for path in sorted(value) for problem in _base_object_problems(path=path, item=value[path])]
    if found:
        problems.extend(found)
        return {}
    return {
        path: Base(
            release=item.get(FIELD_BASE_RELEASE, NO_BASE_TEXT),
            marker=item.get(FIELD_BASE_MARKER, NO_BASE_TEXT),
        )
        for path, item in value.items()
    }


def _lock_document(*, root: Path) -> Dict[str, Any]:
    """The JSON object `root / LOCK_PATH` holds, its `format` checked; without the file it raises `NoLockError`."""
    data = _read(root=root, relative=LOCK_PATH, when_absent=NoLockError(message=MESSAGE_NO_LOCK))
    document = _document(data=data)
    _check_format(document=document)
    return document


def _lock_of(*, document: Mapping[str, Any], checksum_data: bytes) -> Lock:
    """The `Lock` that the lock JSON object `document`, its `format` already checked, and the checksum file's bytes
    `checksum_data` hold, each of the four records of issue #170 D1, the holds of #171 D1 and the bases of #169 D2 read
    when present; every refusal of § Lock and checksum file and of those rules raises one `InstallerError` listing
    every problem."""
    problems: List[str] = []
    release_tag = _text(document=document, name=FIELD_RELEASE_TAG, problems=problems)
    groups = _names(document=document, name=FIELD_GROUPS, problems=problems)
    files = _files(document=document, problems=problems)
    left_to_merge = _names(document=document, name=FIELD_LEFT_TO_MERGE, problems=problems)
    classes = _texts_by_path(document=document, name=FIELD_CLASSES, what="class", problems=problems)
    reasons = _texts_by_path(document=document, name=FIELD_REASONS, what="reason", problems=problems)
    overlays = _overlays(document=document, problems=problems)
    framework_entries = _framework_entries(document=document, problems=problems)
    holds = _holds(document=document, problems=problems)
    bases = _bases(document=document, problems=problems)
    _raise_if_any(problems=problems, where=READ_WHERE)
    lock = Lock(
        release_tag=release_tag,
        groups=tuple(groups),
        files=files,
        digests=dict(parse_checksums(data=checksum_data)),
        left_to_merge=tuple(left_to_merge),
        classes=classes,
        reasons=reasons,
        overlays=overlays,
        framework_entries=framework_entries,
        holds=tuple(holds),
        bases=bases,
    )
    _raise_if_any(problems=_lock_problems(lock=lock), where=READ_WHERE)
    return lock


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
    """The `Lock` that `root / LOCK_PATH` and `root / CHECKSUM_PATH` hold, each of the four records, the holds and the
    bases read when present (`_lock_of`). Without the lock JSON it raises `NoLockError` (D10); every other refusal of
    § Lock and checksum file, of #171 D1, of issue #170 D1 "Rules" and of #169 D2 raises one `InstallerError` listing
    every problem."""
    document = _lock_document(root=root)
    checksum_data = _read(
        root=root,
        relative=CHECKSUM_PATH,
        when_absent=InstallerError(message=f"{READ_WHERE}: its checksum file {CHECKSUM_PATH} does not exist"),
    )
    return _lock_of(document=document, checksum_data=checksum_data)


def lock_from_bytes(*, document: bytes, checksums: bytes) -> Lock:
    """The `Lock` that the bytes of a lock JSON, `document`, and of its checksum file, `checksums`, hold, judged by
    the rules `read_lock` applies to the two files (#171 design D4 step 5: the locks of a commit); every refusal
    raises one `InstallerError` listing every problem, never a `NoLockError`."""
    parsed = _document(data=document)
    _check_format(document=parsed)
    return _lock_of(document=parsed, checksum_data=checksums)
