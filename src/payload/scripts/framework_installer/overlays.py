"""The installer engine's overlays (issue #170, design D7; AC-7.1, AC-7.2, AC-7.3): a project's recorded changes to the
installed content of framework files.

The lock's ``overlays`` member is a JSON list of overlay objects in the project's order (design D1). Each object is one
``Overlay``: an install ``path``, a ``kind`` and its kind's members, every one a string (D7 "Shape"):

* ``replace``: ``text`` (not empty) and ``replacement``; each occurrence of ``text`` is replaced with ``replacement``,
  as ``layout.apply_rewrite`` applies that one pair;
* ``front-matter``: ``line`` (not empty, one line); ``line`` is added as the last line of the front matter, unless the
  front matter already holds it. Front matter is content whose first line is ``---`` and that holds a later ``---``
  line, the first of which closes it;
* ``parameter``: ``name`` (``[A-Za-z_][A-Za-z0-9_]*``) and ``value``; each placeholder ``{{name}}`` (D7 "Placeholder",
  the marker form of ``templates/README.md`` "Conventions") is replaced with ``value``;
* ``exclude``: no member; the path is taken out of the files the release installs.

``overlay_problems`` lists every rule of D7 "Shape" one ``Overlay`` breaks: a path ``paths.checked_path`` refuses, an
unknown kind, a missing or an extra member, a member that is not a string, a string that is not UTF-8 or holds a CR,
an empty ``text`` or ``line``, a ``line`` of more than one line, and a ``name`` that is no parameter name. The lock
reports them as its own problems (D1 "Rules", AC-1.5), so ``render_lock`` refuses what ``read_lock`` refuses.

``overlaid`` applies the overlays to a release's files (D7 "Application", AC-7.2): each file's overlays in the lock's
order, to its content after the row's rewrite (``release.release_file``). An ``exclude`` removes its file, and the
other overlays of that path change nothing. An overlay that does not apply (AC-7.3) leaves the content as it is, the
later overlays still apply, and the path is in ``unapplied``: a ``replace`` whose ``text`` the content lacks, a
``parameter`` whose placeholder it lacks, a ``front-matter`` line for content without front matter. An overlay naming
a path no file has changes nothing.

Standard library only, and pure (design § Components): no process, no git runner and no file. ``release.ReleaseFile``
is read for its fields alone, so it is imported for the type checker only.
"""

from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING, Callable, Dict, FrozenSet, List, Mapping, Optional, Sequence, Set

from framework_installer.errors import InstallerError, RefusedError
from framework_installer.layout import TEXT_ENCODING, apply_rewrite
from framework_installer.paths import checked_path

if TYPE_CHECKING:
    from framework_installer.release import ReleaseFile

# --- D7 "Shape": the kinds and the members of an overlay object, as the lock spells them ----------------------------
KIND_REPLACE = "replace"
KIND_FRONT_MATTER = "front-matter"
KIND_PARAMETER = "parameter"
KIND_EXCLUDE = "exclude"
FIELD_PATH = "path"
FIELD_KIND = "kind"
FIELD_TEXT = "text"
FIELD_REPLACEMENT = "replacement"
FIELD_LINE = "line"
FIELD_NAME = "name"
FIELD_VALUE = "value"
#: Each kind's members: the members of an overlay object of that kind besides `path` and `kind`.
KIND_MEMBERS: Mapping[str, FrozenSet[str]] = MappingProxyType(
    {
        KIND_REPLACE: frozenset({FIELD_TEXT, FIELD_REPLACEMENT}),
        KIND_FRONT_MATTER: frozenset({FIELD_LINE}),
        KIND_PARAMETER: frozenset({FIELD_NAME, FIELD_VALUE}),
        KIND_EXCLUDE: frozenset(),
    }
)
KINDS: FrozenSet[str] = frozenset(KIND_MEMBERS)
#: The members whose string may not be empty.
NOT_EMPTY_MEMBERS: FrozenSet[str] = frozenset({FIELD_TEXT, FIELD_LINE})
#: D7's parameter names.
PARAMETER_NAME = re.compile(pattern="[A-Za-z_][A-Za-z0-9_]*")
CARRIAGE_RETURN = "\r"
LINE_FEED = "\n"
#: How a refusal of `paths.checked_path` names an overlay's path.
PATH_WHAT = "the overlay path"

# --- D7 "Placeholder" and front matter ------------------------------------------------------------------------------
PLACEHOLDER_OPEN = "{{"
PLACEHOLDER_CLOSE = "}}"
LINE_END = b"\n"
#: The line that opens front matter, as the content's first line, and closes it, as a later line.
FRONT_MATTER_MARK = b"---"


# --- The overlay ----------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Overlay:
    """One item of the lock's `overlays`, built by keyword: the install `path` it changes, its `kind`, and `members`,
    each member of the item besides `path` and `kind` mapped to its string (`text` and `replacement` for `replace`,
    `line` for `front-matter`, `name` and `value` for `parameter`, none for `exclude`)."""

    path: str
    kind: str
    members: Mapping[str, str]


@dataclass(frozen=True)
class OverlaidFiles:
    """What `overlaid` gives: `files`, each given file that no `exclude` names, in the given order, its content alone
    changed by its overlays; and `unapplied`, the install paths with an overlay that does not apply (AC-7.3)."""

    files: List[ReleaseFile]
    unapplied: FrozenSet[str]


def placeholder_of(*, name: str) -> str:
    """D7's placeholder of the parameter `name`: `{{name}}`."""
    return f"{PLACEHOLDER_OPEN}{name}{PLACEHOLDER_CLOSE}"


# --- The shape (design D7 "Shape", D1 "Rules") ----------------------------------------------------------------------


def _path_problems(*, path: object) -> List[str]:
    """The refusal of `paths.checked_path` for `path`, as a problem line, or none when the path rule accepts it."""
    if not isinstance(path, str):
        return [f"{PATH_WHAT} {path!r} is not a string"]
    try:
        checked_path(text=path, what=PATH_WHAT)
    except RefusedError as error:
        return [error.message]
    return []


def _encodable(*, text: str) -> bool:
    """`text` encodes as UTF-8 (a JSON string can hold a lone surrogate, which does not)."""
    try:
        text.encode(encoding=TEXT_ENCODING)
    except UnicodeEncodeError:
        return False
    return True


def _member_problems(*, name: str, value: object) -> List[str]:
    """Every rule of D7 "Shape" the member `name` of an overlay breaks with `value`."""
    if not isinstance(value, str):
        return [f"{name} is not a string"]
    if not _encodable(text=value):
        return [f"{name} is not {TEXT_ENCODING} text"]
    problems: List[str] = []
    if CARRIAGE_RETURN in value:
        problems.append(f"{name} holds a CR")
    if name in NOT_EMPTY_MEMBERS and not value:
        problems.append(f"{name} is empty")
    if name == FIELD_LINE and LINE_FEED in value:
        problems.append(f"{name} is more than one line")
    if name == FIELD_NAME and PARAMETER_NAME.fullmatch(string=value) is None:
        problems.append(f"{name} {value!r} is not a parameter name ({PARAMETER_NAME.pattern})")
    return problems


def overlay_problems(*, overlay: Overlay) -> List[str]:
    """Every rule of D7 "Shape" `overlay` breaks, one line each, empty when it breaks none: a path `checked_path`
    refuses, an unknown `kind`, a missing or an extra member, and each member's own rules."""
    problems = _path_problems(path=overlay.path)
    where = f"overlay {overlay.kind!r} of {overlay.path!r}"
    if not isinstance(overlay.kind, str) or overlay.kind not in KIND_MEMBERS:
        problems.append(f"{where}: {FIELD_KIND} {overlay.kind!r} is none of {', '.join(sorted(KINDS))}")
        return problems
    expected = KIND_MEMBERS[overlay.kind]
    given = set(overlay.members)
    problems.extend(f"{where}: it has no {name}" for name in sorted(expected - given))
    problems.extend(
        f"{where}: {name!r} is not a member of a {overlay.kind} overlay" for name in sorted(given - expected)
    )
    for name in sorted(expected & given):
        problems.extend(f"{where}: {problem}" for problem in _member_problems(name=name, value=overlay.members[name]))
    return problems


# --- The application (design D7 "Application") ----------------------------------------------------------------------


def _replaced(*, content: bytes, overlay: Overlay) -> Optional[bytes]:
    """`content` with each occurrence of the `replace` overlay's `text` replaced, as `layout.apply_rewrite` applies
    the pair; None when `content` lacks `text`."""
    text = overlay.members[FIELD_TEXT]
    if text.encode(encoding=TEXT_ENCODING) not in content:
        return None
    return apply_rewrite(content=content, replacements=[(text, overlay.members[FIELD_REPLACEMENT])])


def _filled(*, content: bytes, overlay: Overlay) -> Optional[bytes]:
    """`content` with each placeholder of the `parameter` overlay's `name` replaced with its `value`; None when
    `content` holds no such placeholder."""
    placeholder = placeholder_of(name=overlay.members[FIELD_NAME])
    if placeholder.encode(encoding=TEXT_ENCODING) not in content:
        return None
    return apply_rewrite(content=content, replacements=[(placeholder, overlay.members[FIELD_VALUE])])


def _front_matter_end(*, lines: Sequence[bytes]) -> Optional[int]:
    """The index of the line that closes the front matter `lines` open, None when the first line is not `---` or no
    later line is."""
    if not lines or lines[0] != FRONT_MATTER_MARK:
        return None
    for index, line in enumerate(lines[1:], start=1):
        if line == FRONT_MATTER_MARK:
            return index
    return None


def _with_front_matter_line(*, content: bytes, overlay: Overlay) -> Optional[bytes]:
    """`content` with the `front-matter` overlay's `line` added as the last line of its front matter, `content` as it
    is when the front matter holds the line already; None when `content` has no front matter."""
    lines = content.split(sep=LINE_END)
    end = _front_matter_end(lines=lines)
    if end is None:
        return None
    line = overlay.members[FIELD_LINE].encode(encoding=TEXT_ENCODING)
    if line in lines[1:end]:
        return content
    return LINE_END.join([*lines[:end], line, *lines[end:]])


#: How each kind that changes content applies to it: the changed content, None when the overlay does not apply.
CONTENT_CHANGES: Mapping[str, Callable[..., Optional[bytes]]] = MappingProxyType(
    {
        KIND_REPLACE: _replaced,
        KIND_FRONT_MATTER: _with_front_matter_line,
        KIND_PARAMETER: _filled,
    }
)


def _check_shapes(*, overlays: Sequence[Overlay]) -> None:
    """One `InstallerError` listing every problem of `overlays`, when one breaks a rule of D7 "Shape"."""
    problems = [problem for overlay in overlays for problem in overlay_problems(overlay=overlay)]
    if problems:
        raise InstallerError(message=f"the overlays: {'; '.join(problems)}", details=problems)


def overlaid(*, files: Sequence[ReleaseFile], overlays: Sequence[Overlay]) -> OverlaidFiles:
    """`files` (each content after its row's rewrite, `release.release_file`) with `overlays` applied in their order,
    the lock's (D7 "Application", AC-7.2): an excluded file removed, each other file's content changed by the overlays
    of its install path, and the paths with an overlay that does not apply in `unapplied` (AC-7.3). An overlay that
    breaks a rule of D7 "Shape" raises `InstallerError` listing every problem."""
    _check_shapes(overlays=overlays)
    excluded = {overlay.path for overlay in overlays if overlay.kind == KIND_EXCLUDE}
    changes: Dict[str, List[Overlay]] = {}
    for overlay in overlays:
        if overlay.kind != KIND_EXCLUDE:
            changes.setdefault(overlay.path, []).append(overlay)
    kept: List[ReleaseFile] = []
    unapplied: Set[str] = set()
    for file in files:
        if file.install_path in excluded:
            continue
        content = file.content
        for overlay in changes.get(file.install_path, []):
            changed = CONTENT_CHANGES[overlay.kind](content=content, overlay=overlay)
            if changed is None:
                unapplied.add(file.install_path)
            else:
                content = changed
        # dataclasses.replace takes the object positionally only
        kept.append(file if content == file.content else dataclasses.replace(file, content=content))
    return OverlaidFiles(files=kept, unapplied=frozenset(unapplied))
