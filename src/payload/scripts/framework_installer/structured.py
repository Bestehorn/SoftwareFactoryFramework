"""The installer engine's structured files (issue #170, design D4; AC-4.1, AC-4.2): entries and their union.

Three install paths hold the framework's entries beside the project's own: ``.claude/settings.json``, ``CLAUDE.md`` and
``.gitignore`` (design D3). ``FORMATS`` maps each to its ``EntryFormat``, whose ``tree`` is the tree the path is read
in (D3 "Trees"):

* ``SettingsEntriesFormat`` (``.claude/settings.json``, ``claude``). The copy is a JSON object. A permission entry is a
  string of a list under ``permissions``, identified as ``("permissions", <list name>, <rule>)``. A hook entry is a
  group of an event under ``hooks``. The group that runs the dispatcher (its ``args`` hold one of
  ``KNOWN_LAUNCHERS``, ``LAUNCHER`` or an earlier release's, or its command and args hold one of
  ``DISPATCHER_PATHS``, as ``hooks._is_dispatcher_entry`` recognises it) is
  ``("hooks", <Event>)`` whatever the form of its launch; any other group is ``("hooks", <Event>, <canonical JSON>)``.
  Every other member of the object, and every member of ``permissions`` that is not a list, is project text.
* ``SectionFormat`` (``CLAUDE.md``, ``claude``). An entry is a level-2 section: a line that starts with ``## `` outside
  a fenced code block, through the line before the next such line, identified as ``(<heading line>,)``. The text
  before the first heading is the project's preamble.
* ``LineFormat`` (``.gitignore``, ``shared``). An entry is a line that is not blank and does not start with ``#``,
  identified as ``(<the line without trailing white space>,)``. Comment and blank lines are project text.

An identity is a tuple of strings; the lock records it as a JSON list (D1 ``framework_entries``). Every file is read
as UTF-8 with each CR LF read as LF. A project copy that is not UTF-8 or that its format cannot parse raises
``errors.EntriesError``; a target release's source that its format cannot parse raises ``errors.ReleaseError``.

``union`` gives D4 "The union" of a copy, the identities ``own`` the lock records as the framework's, and the target
release's source; a missing copy holds no entry. The written file holds, in order:

1. the copy's entries in their order and place, less each whose identity ``own`` holds and the target does not carry;
2. the target's entries that the copy lacks, in the target's order: at the end of their list or event, a new list or
   event at the end of its object (settings); after one blank line, unless the text is empty or already ends in a
   blank line (sections, lines).

Settings are rendered as ``json.dumps(indent=2, ensure_ascii=False)`` plus LF, keys in their order; sections and lines
keep the copy's text. ``structured_outcomes`` gives each judged path its ``StructuredOutcome`` (D4 "``merge`` or
nothing"): ``changed since install`` for a copy its format cannot parse, or that holds a target identity otherwise
than as exactly one entry equal to the target's (settings as parsed JSON, text with CR LF read as LF); otherwise
``merge``, with the union as its ``content``, when the union differs from the copy (settings compared as parsed JSON,
text with CR LF read as LF), and no category when it does not.

``LAUNCHER``, ``PREVIOUS_LAUNCHERS`` and ``DISPATCHER_PATHS`` are the engine's copies of ``hooks.LAUNCHER``,
``hooks.PREVIOUS_LAUNCHERS`` and ``hooks.DISPATCHER_PATHS``: the engine imports nothing from ``src/hooks/``, and
``test/test_framework_entries.py`` pins the copies to the originals (DL-024).

Pure (design § Components): no process, no file. Standard library only.
"""

from __future__ import annotations

import abc
import json
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, ClassVar, Dict, FrozenSet, Generic, Iterable, List, Mapping, Optional, Sequence, Tuple, TypeVar

from framework_installer.errors import EntriesError, InstallerError, ReleaseError
from framework_installer.layout import (
    STRUCTURED_CLAUDE_MD,
    STRUCTURED_GITIGNORE,
    STRUCTURED_SETTINGS,
    TREE_CLAUDE,
    TREE_SHARED,
)

# --- The structured files (design D3) -------------------------------------------------------------------------------
TEXT_ENCODING = "utf-8"
LF = "\n"
CRLF = "\r\n"

# --- The outcomes: the words `plan` prints for a judged path (design D4 "`merge` or nothing", D5) -------------------
CATEGORY_MERGE = "merge"
CATEGORY_CHANGED_SINCE_INSTALL = "changed since install"

# --- The settings members (design D4 `SettingsEntriesFormat`) -------------------------------------------------------
FIELD_PERMISSIONS = "permissions"
FIELD_HOOKS = "hooks"
FIELD_COMMAND = "command"
FIELD_ARGS = "args"
#: The members of the settings object that hold entries: lists of rules, and events' lists of hook groups.
CONTAINER_MEMBERS: FrozenSet[str] = frozenset({FIELD_PERMISSIONS, FIELD_HOOKS})
SETTINGS_INDENT = 2
#: The canonical JSON of a hook group that runs no dispatcher, its identity's last part.
CANONICAL_SEPARATORS = (",", ":")
ARGUMENT_SEPARATOR = " "

# --- The dispatcher's recognition (src/hooks/hooks.py `LAUNCHER`, `DISPATCHER_PATHS`; pinned by DL-024) -------------
#: `hooks.LAUNCHER`: the program a registered framework hook group runs.
LAUNCHER = (
    "import os,sys,runpy;"
    "d=os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd();"
    "g=os.path.join(d,'.git');"
    "t=os.path.isfile(g) and open(g,'rb').read().decode('utf-8','replace').strip() or '';"
    "g=g if os.path.isdir(g) else t.startswith('gitdir:') and os.path.join(d,t[7:].strip()) or '';"
    "c=os.path.join(g,'commondir');"
    "c=g and (os.path.isfile(c) and os.path.join(g,open(c,'rb').read().decode('utf-8','replace').strip()) or g);"
    "f=c and os.path.join(c,'framework-root.json');"
    "e=f and os.path.exists(f);"
    "b=(e and os.path.isfile(f) and open(f,'rb').read().decode('latin-1') or '')"
    ".replace(chr(13),'').replace(chr(10),'');"
    "s=b.split(chr(34));"
    "v=all(' '<=x<='~' for x in b) and chr(92) not in b and len(s)==5"
    " and s[0].strip(' ')=='{' and s[1]=='root' and s[2].strip(' ')==':' and s[4].strip(' ')=='}' and s[3] or '';"
    "u=v and os.path.isabs(v) and (os.name!='nt' or v[1:3]==':/')"
    " and ' /' not in v+'/' and './' not in v+'/' and os.path.isdir(v);"
    "e and not u and sys.exit('no usable framework root in '+f);"
    "p=os.path.join(u and v or d,'.claude','hooks','hooks.py');"
    "sys.argv=[p]+sys.argv[1:];"
    "os.path.isfile(p) and runpy.run_path(p,run_name='__main__')"
)
#: `hooks.PREVIOUS_LAUNCHERS`: the launcher text of every earlier release, newest first; a group that runs one is
#: still the framework's group, as the hook runtime counts it.
PREVIOUS_LAUNCHERS = (
    "import os,sys,runpy;"
    "p=os.path.join(os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd(),'.claude','hooks','hooks.py');"
    "sys.argv=[p]+sys.argv[1:];"
    "os.path.isfile(p) and runpy.run_path(p,run_name='__main__')",
)
#: `hooks.KNOWN_LAUNCHERS`: every launcher text a framework group may hold.
KNOWN_LAUNCHERS = (LAUNCHER, *PREVIOUS_LAUNCHERS)
#: `hooks.DISPATCHER_PATHS`: the dispatcher's path in an older command form, in either separator.
DISPATCHER_PATHS = (".claude/hooks/hooks.py", ".claude\\hooks\\hooks.py")

# --- `CLAUDE.md` sections and `.gitignore` lines (design D4 `SectionFormat`, `LineFormat`) --------------------------
HEADING_PREFIX = "## "
FENCE = "```"
COMMENT_PREFIX = "#"

#: An entry's identity; the lock records it as a JSON list.
Identity = Tuple[str, ...]
DocumentT = TypeVar("DocumentT")


# --- Entries --------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Entry:
    """One entry of a structured file: the list or event that holds it (`()` in a text file), its `identity`, and the
    `value` a customised copy is told by (a rule, a hook group's parsed JSON, a section's or a line's text)."""

    container: Tuple[str, ...]
    identity: Identity
    value: Any


@dataclass(frozen=True)
class StructuredOutcome:
    """A judged structured path's outcome (design D4): its `category`, `merge`, `changed since install` or None for
    an unnamed path, and the union's bytes `apply` writes as its `content` when the category is `merge`."""

    category: Optional[str]
    content: Optional[bytes] = None


class EntryFormat(abc.ABC, Generic[DocumentT]):
    """The format of one structured file (design D4): how its text reads as entries and project text, and how the
    union of a copy and a target is written."""

    #: The tree the path is read in (design D3 "Trees").
    tree: ClassVar[str]

    def __init__(self, *, path: str) -> None:
        self.path = path

    @abc.abstractmethod
    def parse(self, *, text: str) -> DocumentT:
        """The document `text` holds, each CR LF already read as LF; a text this format cannot read raises
        `EntriesError`."""

    @abc.abstractmethod
    def empty(self) -> DocumentT:
        """The document of a missing file: no entry (AC-4.2)."""

    @abc.abstractmethod
    def identity(self, *, container: Tuple[str, ...], item: Any) -> Optional[Identity]:
        """The identity of `item` held in `container`; None for project text."""

    @abc.abstractmethod
    def entries(self, *, document: DocumentT) -> List[Entry]:
        """The entries of `document`, in the file's order."""

    @abc.abstractmethod
    def merged(self, *, copy: DocumentT, own: FrozenSet[Identity], target: DocumentT) -> DocumentT:
        """D4 "The union" of `copy`, the identities `own` and `target`, as a document."""

    @abc.abstractmethod
    def render(self, *, document: DocumentT) -> str:
        """The text the union writes for `document`."""

    def read(self, *, data: Optional[bytes]) -> DocumentT:
        """The document of a file's bytes, `empty()` for a missing file (None); bytes that are not UTF-8 or that this
        format cannot parse raise `EntriesError`."""
        if data is None:
            return self.empty()
        try:
            text = data.decode(encoding=TEXT_ENCODING)
        except UnicodeDecodeError as error:
            raise EntriesError(message=f"{self.path} is not UTF-8 text: {error}") from error
        return self.parse(text=text.replace(CRLF, LF))

    def customised(self, *, copy: DocumentT, target: DocumentT) -> bool:
        """Whether `copy` holds a target identity otherwise than as exactly one entry equal to the target's (design D4
        "A customised framework entry", AC-4.2)."""
        held: Dict[Identity, List[Any]] = {}
        for entry in self.entries(document=copy):
            held[entry.identity] = [*held.get(entry.identity, []), entry.value]
        for entry in self.entries(document=target):
            values = held.get(entry.identity, [])
            if values and values != [entry.value]:
                return True
        return False


# --- `.claude/settings.json` ----------------------------------------------------------------------------------------

SettingsDocument = Dict[str, Any]


def _hook_launches(*, group: Any) -> List[Tuple[List[Any], str]]:
    """(args, the command and args joined) of every hook object of a hook group, as `hooks._hook_launches` reads them;
    none for a group that is not an object or whose `hooks` is not a list."""
    if not isinstance(group, dict) or not isinstance(group.get(FIELD_HOOKS), list):
        return []
    launches: List[Tuple[List[Any], str]] = []
    for hook in group[FIELD_HOOKS]:
        if isinstance(hook, dict):
            raw_args = hook.get(FIELD_ARGS)
            args = raw_args if isinstance(raw_args, list) else []
            text = ARGUMENT_SEPARATOR.join([str(hook.get(FIELD_COMMAND, "")), *(str(arg) for arg in args)])
            launches.append((args, text))
    return launches


def runs_dispatcher(*, group: Any) -> bool:
    """A hook group that runs the dispatcher, as `hooks._is_dispatcher_entry` recognises one: the launcher or a
    previous launcher in a hook's `args`, or the dispatcher's path in either separator in its command and args."""
    return any(
        any(launcher in args for launcher in KNOWN_LAUNCHERS) or any(path in text for path in DISPATCHER_PATHS)
        for args, text in _hook_launches(group=group)
    )


def _canonical(*, value: Any) -> str:
    """`value` as canonical JSON: sorted keys, no white space."""
    return json.dumps(obj=value, sort_keys=True, separators=CANONICAL_SEPARATORS)


class SettingsEntriesFormat(EntryFormat[SettingsDocument]):
    """`.claude/settings.json`: permission rules and hook groups; every other member is project text (design D4)."""

    tree = TREE_CLAUDE

    def parse(self, *, text: str) -> SettingsDocument:
        try:
            document = json.loads(s=text)
        except (ValueError, RecursionError) as error:
            raise EntriesError(message=f"{self.path} is not JSON: {error}") from error
        if not isinstance(document, dict):
            raise EntriesError(message=f"{self.path} is not a JSON object")
        for member in sorted(CONTAINER_MEMBERS):
            if not isinstance(document.get(member, {}), dict):
                raise EntriesError(message=f"{self.path}: {member} is not a JSON object")
        for event, groups in document.get(FIELD_HOOKS, {}).items():
            if not isinstance(groups, list):
                raise EntriesError(message=f"{self.path}: {FIELD_HOOKS}.{event} is not a list")
        return document

    def empty(self) -> SettingsDocument:
        return {}

    def identity(self, *, container: Tuple[str, ...], item: Any) -> Optional[Identity]:
        """`("permissions", <list name>, <rule>)` for a rule, None for an item of a list that is no string;
        `("hooks", <Event>)` for the dispatcher's group, `("hooks", <Event>, <canonical JSON>)` for any other."""
        if container[0] == FIELD_PERMISSIONS:
            return (*container, item) if isinstance(item, str) else None
        if runs_dispatcher(group=item):
            return container
        return (*container, _canonical(value=item))

    def entries(self, *, document: SettingsDocument) -> List[Entry]:
        found: List[Entry] = []
        for member, holder in document.items():
            if member in CONTAINER_MEMBERS:
                found.extend(self.member_entries(member=member, holder=holder))
        return found

    def member_entries(self, *, member: str, holder: Mapping[str, Any]) -> List[Entry]:
        """The entries of the member `member`, the object `holder`: each item of each of its lists."""
        found: List[Entry] = []
        for name, items in holder.items():
            if not isinstance(items, list):
                continue
            container = (member, name)
            for item in items:
                identity = self.identity(container=container, item=item)
                if identity is not None:
                    found.append(Entry(container=container, identity=identity, value=item))
        return found

    def merged(self, *, copy: SettingsDocument, own: FrozenSet[Identity], target: SettingsDocument) -> SettingsDocument:
        target_entries = self.entries(document=target)
        dropped = own - {entry.identity for entry in target_entries}
        union = {
            member: self.kept_member(member=member, value=value, dropped=dropped) for member, value in copy.items()
        }
        held = {entry.identity for entry in self.entries(document=copy)}
        for entry in target_entries:
            if entry.identity not in held:
                self.append(document=union, entry=entry)
                held.add(entry.identity)
        return union

    def kept_member(self, *, member: str, value: Any, dropped: FrozenSet[Identity]) -> Any:
        """The copy's member `member` in the union: a member that holds entries, less each item whose identity is
        `dropped`, in new lists and objects; any other member as it is."""
        if member not in CONTAINER_MEMBERS:
            return value
        return {
            name: [item for item in items if self.identity(container=(member, name), item=item) not in dropped]
            if isinstance(items, list)
            else items
            for name, items in value.items()
        }

    def append(self, *, document: SettingsDocument, entry: Entry) -> None:
        """`entry` appended to the end of its list or event in the union `document`, a new member at the end of its
        object where the union has none; a member of that name that is not a list raises `EntriesError`."""
        member, name = entry.container
        if member not in document:
            document[member] = {}
        holder = document[member]
        if name not in holder:
            holder[name] = []
        if not isinstance(holder[name], list):
            raise EntriesError(
                message=f"{self.path}: {member}.{name} is not a list, so {entry.identity!r} has no place"
            )
        holder[name].append(entry.value)

    def render(self, *, document: SettingsDocument) -> str:
        return json.dumps(obj=document, indent=SETTINGS_INDENT, ensure_ascii=False) + LF


# --- The text formats -----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Piece:
    """A run of a text file's lines: an entry, with its `identity` and the `value` a customised copy is told by, or
    project text (`identity` None). A file's pieces join to its whole text."""

    text: str
    identity: Optional[Identity] = None
    value: str = ""


TextDocument = Tuple[Piece, ...]


def _lf_lines(*, text: str) -> List[str]:
    """The lines of `text`, each with its LF; a last line without one as it is."""
    parts = text.split(sep=LF)
    return [*(f"{part}{LF}" for part in parts[:-1]), *([parts[-1]] if parts[-1] else [])]


def _separator(*, text: str) -> str:
    """What goes between the text `text` and an appended block (design D4): nothing after an empty text; an LF to end a
    last line that has none; and one blank line unless the text already ends in one."""
    if not text:
        return ""
    ending = "" if text.endswith(LF) else LF
    last_line = (text + ending).split(sep=LF)[-2]
    return ending if not last_line.strip() else ending + LF


class TextEntryFormat(EntryFormat[TextDocument]):
    """A structured file read as text: runs of lines, each an entry or project text, kept as the copy's text."""

    @abc.abstractmethod
    def runs(self, *, text: str) -> List[str]:
        """The runs of `text` that are its entries and its project text, in order; they join to `text`."""

    @abc.abstractmethod
    def value(self, *, run: str) -> str:
        """The text an entry's run `run` is compared by."""

    def parse(self, *, text: str) -> TextDocument:
        return tuple(self.piece(run=run) for run in self.runs(text=text))

    def piece(self, *, run: str) -> Piece:
        """The run `run` as a piece: an entry when it has an identity, project text otherwise."""
        identity = self.identity(container=(), item=run)
        return Piece(text=run, identity=identity, value=self.value(run=run) if identity is not None else "")

    def empty(self) -> TextDocument:
        return ()

    def entries(self, *, document: TextDocument) -> List[Entry]:
        return [
            Entry(container=(), identity=piece.identity, value=piece.value)
            for piece in document
            if piece.identity is not None
        ]

    def merged(self, *, copy: TextDocument, own: FrozenSet[Identity], target: TextDocument) -> TextDocument:
        carried = {piece.identity for piece in target if piece.identity is not None}
        kept = [
            piece for piece in copy if piece.identity is None or piece.identity in carried or piece.identity not in own
        ]
        held = {piece.identity for piece in copy if piece.identity is not None}
        added: List[Piece] = []
        for piece in target:
            if piece.identity is not None and piece.identity not in held:
                added.append(piece)
                held.add(piece.identity)
        if not added:
            return tuple(kept)
        separator = _separator(text=self.render(document=tuple(kept)))
        return (*kept, *((Piece(text=separator),) if separator else ()), *added)

    def render(self, *, document: TextDocument) -> str:
        return "".join(piece.text for piece in document)


def _closed(*, text: str) -> str:
    """`text` without the blank lines that end it: the one blank line the union puts before an appended section ends
    the section before it, so a section is compared without them."""
    trimmed = text.rstrip(LF)
    return f"{trimmed}{LF}" if trimmed else ""


class SectionFormat(TextEntryFormat):
    """`CLAUDE.md`: level-2 sections identified by their heading line; the preamble is project text (design D4)."""

    tree = TREE_CLAUDE

    def runs(self, *, text: str) -> List[str]:
        """The preamble, then each section: a section starts at a `## ` line outside a fenced code block."""
        runs: List[List[str]] = [[]]
        fenced = False
        for line in _lf_lines(text=text):
            if line.startswith(FENCE):
                fenced = not fenced
            elif not fenced and line.startswith(HEADING_PREFIX):
                runs.append([])
            runs[-1].append(line)
        return ["".join(lines) for lines in runs if lines]

    def identity(self, *, container: Tuple[str, ...], item: Any) -> Optional[Identity]:
        """`(<heading line>,)` for a section, None for the preamble, whose first line is no heading."""
        heading = str(item).split(sep=LF, maxsplit=1)[0]
        return (heading,) if heading.startswith(HEADING_PREFIX) else None

    def value(self, *, run: str) -> str:
        return _closed(text=run)


class LineFormat(TextEntryFormat):
    """`.gitignore`: every line that is not blank and no comment, identified without trailing white space; comment and
    blank lines are project text (design D4)."""

    tree = TREE_SHARED

    def runs(self, *, text: str) -> List[str]:
        return _lf_lines(text=text)

    def identity(self, *, container: Tuple[str, ...], item: Any) -> Optional[Identity]:
        """`(<the line without trailing white space>,)` for an entry line, None for a blank or a comment line."""
        line = str(item)
        stripped = line.rstrip()
        if not stripped or line.startswith(COMMENT_PREFIX):
            return None
        return (stripped,)

    def value(self, *, run: str) -> str:
        return run[: -len(LF)] if run.endswith(LF) else run


#: Each structured install path's format (design D3, D4).
FORMATS: Mapping[str, EntryFormat[Any]] = MappingProxyType(
    {
        STRUCTURED_SETTINGS: SettingsEntriesFormat(path=STRUCTURED_SETTINGS),
        STRUCTURED_CLAUDE_MD: SectionFormat(path=STRUCTURED_CLAUDE_MD),
        STRUCTURED_GITIGNORE: LineFormat(path=STRUCTURED_GITIGNORE),
    }
)


# --- The union and the outcomes (design D4) -------------------------------------------------------------------------


def format_of(*, path: str) -> EntryFormat[Any]:
    """The format of the structured install path `path`; any other path raises."""
    form = FORMATS.get(path)
    if form is None:
        raise InstallerError(message=f"{path!r} is not a structured file, one of {sorted(FORMATS)}")
    return form


def _identities(*, own: Iterable[Sequence[str]]) -> FrozenSet[Identity]:
    """The identities `own`, each as a tuple (the lock reads them as JSON lists)."""
    return frozenset(tuple(identity) for identity in own)


def _target_document(*, form: EntryFormat[Any], data: Optional[bytes]) -> Any:
    """The document of the target release's source `data` for the path of `form`; a source the format cannot parse is
    a release the engine refuses to read."""
    try:
        return form.read(data=data)
    except EntriesError as error:
        raise ReleaseError(message=f"the target release's entries of {form.path}: {error.message}") from error


def union(*, path: str, copy: Optional[bytes], own: Iterable[Sequence[str]], target: Optional[bytes]) -> bytes:
    """D4 "The union" of the project copy `copy` (None: missing) of the structured path `path`, the identities `own`
    the lock records for it as the framework's, and the target release's source `target` (None: none); a copy its
    format cannot parse raises `EntriesError`."""
    form = format_of(path=path)
    copy_document = form.read(data=copy)
    target_document = _target_document(form=form, data=target)
    merged = form.merged(copy=copy_document, own=_identities(own=own), target=target_document)
    return form.render(document=merged).encode(encoding=TEXT_ENCODING)


def structured_outcome(
    *, path: str, copy: Optional[bytes], own: Iterable[Sequence[str]], target: Optional[bytes]
) -> StructuredOutcome:
    """The outcome of the structured path `path` (design D4 "A customised framework entry", "`merge` or nothing",
    AC-4.2), for the inputs `union` takes."""
    form = format_of(path=path)
    target_document = _target_document(form=form, data=target)
    try:
        copy_document = form.read(data=copy)
        if form.customised(copy=copy_document, target=target_document):
            return StructuredOutcome(category=CATEGORY_CHANGED_SINCE_INSTALL)
        merged = form.merged(copy=copy_document, own=_identities(own=own), target=target_document)
    except EntriesError:
        return StructuredOutcome(category=CATEGORY_CHANGED_SINCE_INSTALL)
    text = form.render(document=merged)
    if text == form.render(document=copy_document):
        return StructuredOutcome(category=None)
    return StructuredOutcome(category=CATEGORY_MERGE, content=text.encode(encoding=TEXT_ENCODING))


def structured_outcomes(
    *,
    copies: Mapping[str, Optional[bytes]],
    own: Mapping[str, Iterable[Sequence[str]]],
    targets: Mapping[str, bytes],
) -> Mapping[str, StructuredOutcome]:
    """Each judged path's `StructuredOutcome` (design D4 "Paths judged"): `copies` maps a path to its project copy
    (None: missing), `own` to the identities the lock records as the framework's, and `targets` to the target
    release's source. A path of `copies` that neither `own` nor `targets` names gets no outcome."""
    outcomes = {
        path: structured_outcome(path=path, copy=copy, own=own.get(path, ()), target=targets.get(path))
        for path, copy in copies.items()
        if path in own or path in targets
    }
    return MappingProxyType(outcomes)
