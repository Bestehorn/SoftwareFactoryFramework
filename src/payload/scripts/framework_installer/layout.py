"""The installer engine's layout reader (issue #168, design D5 and D6): a release's file set, read as data.

Each release ships ``src/payload/scripts/framework_installer/layout.json`` (``LAYOUT_PATH``). The engine reads it from
the target release in the bare cache, never from the running engine, because the update run's installed, older engine
installs a newer release (D5). ``parse_layout`` reads the bytes of that blob into a ``Layout``: its ``rows``, one
``LayoutRow`` per row of the file, its ``rewrites``, each name's ``(old, new)`` pairs in the file's order, and its
``structured`` items (issue #170 D3), one ``StructuredRow`` per item of the optional top-level ``structured`` list, in
the file's order and empty when the layout has none. A row's optional ``class`` member (issue #170 D2) is its
``LayoutRow.file_class``, ``managed`` when the row has none, so a layout written before classes reads as it did (UB-3).

``parse_layout`` refuses, with one ``ReleaseError`` that lists every problem, a ``format`` other than ``LAYOUT_FORMAT``
and a layout that breaks D5's rules or issue #170's:

* the tree rule, on which AC-1.2 rests: a ``claude`` target lies under ``.claude/``, a ``kiro`` target under
  ``.kiro/``, and a ``shared`` target under neither, its first component compared without case and without trailing
  spaces and periods, so no row of one tree and no shared row writes under the other tree;
* no two exact rows map one install path, compared without case. Two prefix rows into one directory are accepted, as
  D6 maps ``clients/claude/docs/`` and ``clients/common/docs/`` to ``.claude/docs/``;
* each row's shape: a ``source`` and a ``target`` that both end in ``/`` or neither does, neither holding an empty,
  ``.`` or ``..`` component; a ``tree`` of ``shared``, ``claude`` or ``kiro``; ``exclude`` only on a prefix row;
  ``rewrite`` a key of ``rewrites``; ``executable`` true or false; and each rewrite pair two strings, the first not
  empty;
* a row's ``class`` is one of ``ownership.ROW_CLASSES``: ``project`` (recorded by ``own`` alone), ``structured`` (the
  ``structured`` member's) and every other value are refused (issue #170 D2);
* the ``structured`` member is a list of objects, each with a non-empty ``target`` and ``source``; each ``target`` is
  one of ``STRUCTURED_TARGETS`` and appears at most once, and no row maps a ``target`` the member names, compared
  without case as exact rows are (issue #170 D3).

The rules that need the release's tree (every exact ``source`` exists, every prefix maps a blob, no blob of two rows
lands on one install path) and the path rule of ``paths.checked_path`` belong to reading the release (design § Data
flow, "The target"), not to this module. ``apply_rewrite`` applies one rewrite as successive ``bytes.replace`` calls
over the whole content, in its order: the ``sed`` program of setup-kiro ``### 8A.1`` (D6).

Pure (design § Components): no process, no file. Standard library only.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Dict, FrozenSet, List, Mapping, Optional, Sequence, Tuple

from framework_installer.errors import ReleaseError
from framework_installer.ownership import CLASS_MANAGED, ROW_CLASSES

# --- The file (design D5) -------------------------------------------------------------------------------------------
LAYOUT_PATH = "src/payload/scripts/framework_installer/layout.json"
#: The one `format` this engine reads; it refuses every other (design D5, § Operability "Recovery").
LAYOUT_FORMAT = 1
TEXT_ENCODING = "utf-8"

# --- Its fields (design D5) -----------------------------------------------------------------------------------------
FIELD_FORMAT = "format"
FIELD_REWRITES = "rewrites"
FIELD_ROWS = "rows"
FIELD_SOURCE = "source"
FIELD_TARGET = "target"
FIELD_TREE = "tree"
FIELD_GROUP = "group"
FIELD_EXCLUDE = "exclude"
FIELD_REWRITE = "rewrite"
FIELD_EXECUTABLE = "executable"
#: A row's optional class (issue #170 D2) and the optional top-level list of structured files (issue #170 D3).
FIELD_CLASS = "class"
FIELD_STRUCTURED = "structured"

# --- Trees and paths (design D5) ------------------------------------------------------------------------------------
TREE_SHARED = "shared"
TREE_CLAUDE = "claude"
TREE_KIRO = "kiro"
#: Each client tree's directory at the project root.
TREE_DIRS: Mapping[str, str] = MappingProxyType({TREE_CLAUDE: ".claude", TREE_KIRO: ".kiro"})
TREES: FrozenSet[str] = frozenset({TREE_SHARED, *TREE_DIRS})
#: A `source` ending in it is a prefix, which maps every blob under it at any depth.
PREFIX_MARK = "/"
PATH_SEPARATOR = "/"
#: Components no layout path may hold.
REFUSED_COMPONENTS: FrozenSet[str] = frozenset({"", ".", ".."})
#: What a file system that ignores them drops from a component's end (Windows).
DROPPED_COMPONENT_END = " ."
#: A rewrite pair's members: the text replaced and the text that replaces it.
PAIR_SIZE = 2

# --- The structured files (issue #170 D3) ---------------------------------------------------------------------------
STRUCTURED_SETTINGS = ".claude/settings.json"
STRUCTURED_CLAUDE_MD = "CLAUDE.md"
STRUCTURED_GITIGNORE = ".gitignore"
#: The install paths a `structured` item may name, in the order D3 names them.
STRUCTURED_TARGETS: Tuple[str, ...] = (STRUCTURED_SETTINGS, STRUCTURED_CLAUDE_MD, STRUCTURED_GITIGNORE)


# --- The rows -------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class LayoutRow:
    """One row of `layout.json`: the release path `source` (a prefix when it ends in `/`), the install path `target`,
    the `tree` (`shared`, `claude` or `kiro`) and the optional `group`, `exclude` (names relative to the prefix),
    `rewrite` (a key of `Layout.rewrites`), `executable` and `file_class` (the row's `class`, one of
    `ownership.ROW_CLASSES`, issue #170 D2)."""

    source: str
    target: str
    tree: str
    group: Optional[str] = None
    exclude: FrozenSet[str] = frozenset()
    rewrite: Optional[str] = None
    executable: bool = False
    file_class: str = CLASS_MANAGED

    @property
    def is_prefix(self) -> bool:
        """The row maps every blob under `source`, not `source` alone."""
        return self.source.endswith(PREFIX_MARK)

    def target_of(self, *, path: str) -> Optional[str]:
        """The install path this row maps the release path `path` to, None when it does not map it: an exact row maps
        only its `source`; a prefix row maps every path under it, at any depth, but its `exclude` names."""
        if not self.is_prefix:
            return self.target if path == self.source else None
        if not path.startswith(self.source):
            return None
        relative = path[len(self.source) :]
        if not relative or relative in self.exclude:
            return None
        return f"{self.target}{relative}"


@dataclass(frozen=True)
class StructuredRow:
    """One item of the layout's `structured` member (issue #170 D3): the structured file's install path `target`, one
    of `STRUCTURED_TARGETS`, and the release path `source` of its framework entries."""

    target: str
    source: str


@dataclass(frozen=True)
class Layout:
    """A parsed `layout.json`: its rows in the file's order, each rewrite name's `(old, new)` pairs in order, and its
    `structured` items in the file's order, none when the layout has no `structured` member (issue #170 D3)."""

    rows: List[LayoutRow]
    rewrites: Dict[str, List[Tuple[str, str]]]
    structured: Tuple[StructuredRow, ...] = ()


# --- Reading the file -----------------------------------------------------------------------------------------------


def _raise_if_any(*, problems: Sequence[str]) -> None:
    """One `ReleaseError` listing every one of `problems`, when there is one."""
    if problems:
        raise ReleaseError(message="; ".join(problems), details=problems)


def _document(*, content: bytes) -> Dict[str, Any]:
    """The JSON object `content` holds; bytes that are not one raise `ReleaseError`."""
    try:
        document: object = json.loads(s=content.decode(encoding=TEXT_ENCODING))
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
    raise ReleaseError(message=f"{LAYOUT_PATH}: {problem}")


def _check_format(*, document: Mapping[str, Any]) -> None:
    """Refuse a layout whose `format` is not the integer `LAYOUT_FORMAT` (a missing one, `true`, `1.0` or `"1"`)."""
    if FIELD_FORMAT not in document:
        raise ReleaseError(message=f"{LAYOUT_PATH}: no {FIELD_FORMAT}; this engine reads format {LAYOUT_FORMAT}")
    value = document[FIELD_FORMAT]
    if isinstance(value, bool) or not isinstance(value, int) or value != LAYOUT_FORMAT:
        raise ReleaseError(
            message=f"{LAYOUT_PATH}: {FIELD_FORMAT} {value!r} is unknown; this engine reads format {LAYOUT_FORMAT}"
        )


def _encodable(*, text: str) -> bool:
    """`text` encodes as UTF-8 (a JSON string can hold a lone surrogate, which does not)."""
    try:
        text.encode(encoding=TEXT_ENCODING)
    except UnicodeEncodeError:
        return False
    return True


def _pair(*, name: str, index: int, value: Any) -> Tuple[str, str]:
    """Pair `index` of the rewrite `name`: two UTF-8 strings, the first not empty; anything else raises."""
    where = f"{LAYOUT_PATH}: {FIELD_REWRITES} {name!r} pair {index}"
    if not isinstance(value, list) or len(value) != PAIR_SIZE:
        raise ReleaseError(message=f"{where} is not an [old, new] list")
    old, new = value
    if not isinstance(old, str) or not isinstance(new, str) or not _encodable(text=old) or not _encodable(text=new):
        raise ReleaseError(message=f"{where} is not two {TEXT_ENCODING} strings")
    if not old:
        raise ReleaseError(message=f"{where} replaces the empty string")
    return old, new


def _rewrites(*, document: Mapping[str, Any], problems: List[str]) -> Dict[str, List[Tuple[str, str]]]:
    """The `rewrites` object, each name's pairs in the file's order; each problem is added to `problems`."""
    value = document.get(FIELD_REWRITES)
    if not isinstance(value, dict):
        problems.append(f"{LAYOUT_PATH}: {FIELD_REWRITES} is not an object")
        return {}
    rewrites: Dict[str, List[Tuple[str, str]]] = {}
    for name, pairs in value.items():
        if not isinstance(pairs, list):
            problems.append(f"{LAYOUT_PATH}: {FIELD_REWRITES} {name!r} is not a list of [old, new] pairs")
            continue
        rewrites[name] = []
        for index, pair in enumerate(pairs):
            try:
                rewrites[name].append(_pair(name=name, index=index, value=pair))
            except ReleaseError as error:
                problems.extend(error.details)
    return rewrites


def _text(*, row: Mapping[str, Any], key: str, where: str) -> str:
    """The row's `key`, a non-empty string; anything else raises."""
    value = row.get(key)
    if not isinstance(value, str) or not value:
        raise ReleaseError(message=f"{where}: {key} is not a non-empty string")
    return value


def _optional_text(*, row: Mapping[str, Any], key: str, where: str) -> Optional[str]:
    """The row's `key`, a non-empty string, or None when the row has no `key`."""
    return _text(row=row, key=key, where=where) if key in row else None


def _names(*, row: Mapping[str, Any], key: str, where: str) -> FrozenSet[str]:
    """The row's `key`, a list of non-empty strings, empty when the row has no `key`."""
    value = row.get(key, [])
    if not isinstance(value, list) or not all(isinstance(name, str) and name for name in value):
        raise ReleaseError(message=f"{where}: {key} is not a list of non-empty strings")
    return frozenset(value)


def _flag(*, row: Mapping[str, Any], key: str, where: str) -> bool:
    """The row's `key`, true or false, false when the row has no `key`."""
    value = row.get(key, False)
    if not isinstance(value, bool):
        raise ReleaseError(message=f"{where}: {key} is not true or false")
    return value


def _file_class(*, row: Mapping[str, Any], where: str) -> str:
    """The row's `class`, a non-empty string, `managed` when the row has none (issue #170 D2, UB-3)."""
    return _text(row=row, key=FIELD_CLASS, where=where) if FIELD_CLASS in row else CLASS_MANAGED


def _components(*, path: str) -> List[str]:
    """The components of a layout path, a prefix's trailing `/` dropped."""
    trimmed = path[: -len(PREFIX_MARK)] if path.endswith(PREFIX_MARK) else path
    return trimmed.split(sep=PATH_SEPARATOR)


def _folded(*, component: str) -> str:
    """`component` as a case-blind file system that drops trailing spaces and periods names it."""
    return component.rstrip(DROPPED_COMPONENT_END).casefold()


def _tree_problems(*, row: LayoutRow) -> List[str]:
    """The tree rule (D5, AC-1.2): a client tree's target under that tree's directory, a shared target under none."""
    if row.tree not in TREES:
        return [f"{FIELD_TREE} {row.tree!r} is none of {', '.join(sorted(TREES))}"]
    if row.tree in TREE_DIRS:
        directory = TREE_DIRS[row.tree]
        if not row.target.startswith(f"{directory}{PATH_SEPARATOR}"):
            return [f"the {row.tree} {FIELD_TARGET} {row.target} is not under {directory}{PATH_SEPARATOR}"]
        return []
    first = _folded(component=_components(path=row.target)[0])
    under = [directory for directory in TREE_DIRS.values() if _folded(component=directory) == first]
    return [f"the {TREE_SHARED} {FIELD_TARGET} {row.target} is under {name}{PATH_SEPARATOR}" for name in under]


def _row_problems(*, row: LayoutRow, rewrites: Mapping[str, Any]) -> List[str]:
    """Every rule of D5 one row breaks on its own."""
    problems: List[str] = []
    if row.is_prefix != row.target.endswith(PREFIX_MARK):
        problems.append(f"one of {FIELD_SOURCE} and {FIELD_TARGET} ends in {PREFIX_MARK} and the other does not")
    for key, path in ((FIELD_SOURCE, row.source), (FIELD_TARGET, row.target)):
        if not REFUSED_COMPONENTS.isdisjoint(_components(path=path)):
            problems.append(f"{key} {path} holds an empty, . or .. component")
    problems.extend(_tree_problems(row=row))
    if row.exclude and not row.is_prefix:
        problems.append(f"{FIELD_EXCLUDE} on a row whose {FIELD_SOURCE} is not a prefix")
    if row.rewrite is not None and row.rewrite not in rewrites:
        problems.append(f"{FIELD_REWRITE} {row.rewrite!r} is not a key of {FIELD_REWRITES}")
    if row.file_class not in ROW_CLASSES:
        problems.append(f"{FIELD_CLASS} {row.file_class!r} is none of {', '.join(sorted(ROW_CLASSES))}")
    return problems


def _row(*, index: int, value: Any, rewrites: Mapping[str, Any]) -> LayoutRow:
    """Row `index` of the file; a row that breaks a rule of D5 on its own raises, listing each rule it breaks."""
    where = f"{LAYOUT_PATH}: row {index}"
    if not isinstance(value, dict):
        raise ReleaseError(message=f"{where} is not an object")
    row = LayoutRow(
        source=_text(row=value, key=FIELD_SOURCE, where=where),
        target=_text(row=value, key=FIELD_TARGET, where=where),
        tree=_text(row=value, key=FIELD_TREE, where=where),
        group=_optional_text(row=value, key=FIELD_GROUP, where=where),
        exclude=_names(row=value, key=FIELD_EXCLUDE, where=where),
        rewrite=_optional_text(row=value, key=FIELD_REWRITE, where=where),
        executable=_flag(row=value, key=FIELD_EXECUTABLE, where=where),
        file_class=_file_class(row=value, where=where),
    )
    problems = _row_problems(row=row, rewrites=rewrites)
    _raise_if_any(problems=[f"{where} ({row.source}): {problem}" for problem in problems])
    return row


def _rows(*, document: Mapping[str, Any], rewrites: Mapping[str, Any], problems: List[str]) -> List[LayoutRow]:
    """The `rows` list, each row read on its own; each problem is added to `problems`."""
    value = document.get(FIELD_ROWS)
    if not isinstance(value, list):
        problems.append(f"{LAYOUT_PATH}: {FIELD_ROWS} is not a list")
        return []
    rows: List[LayoutRow] = []
    for index, item in enumerate(value):
        try:
            rows.append(_row(index=index, value=item, rewrites=rewrites))
        except ReleaseError as error:
            problems.extend(error.details)
    return rows


def _shared_target_problems(*, rows: Sequence[LayoutRow]) -> List[str]:
    """Each exact row whose install path an earlier exact row already maps, compared without case (D5)."""
    first_of: Dict[str, LayoutRow] = {}
    problems: List[str] = []
    for row in rows:
        if row.is_prefix:
            continue
        earlier = first_of.setdefault(row.target.casefold(), row)
        if earlier is not row:
            problems.append(f"{LAYOUT_PATH}: the rows of {earlier.source} and {row.source} both map {row.target}")
    return problems


# --- Reading the structured member (issue #170 D3) ------------------------------------------------------------------


def _structured_item(*, index: int, value: Any) -> StructuredRow:
    """Item `index` of the `structured` member: an object whose `target` is one of `STRUCTURED_TARGETS` and whose
    `source` is a non-empty string; anything else raises."""
    where = f"{LAYOUT_PATH}: {FIELD_STRUCTURED} item {index}"
    if not isinstance(value, dict):
        raise ReleaseError(message=f"{where} is not an object")
    item = StructuredRow(
        target=_text(row=value, key=FIELD_TARGET, where=where),
        source=_text(row=value, key=FIELD_SOURCE, where=where),
    )
    if item.target not in STRUCTURED_TARGETS:
        raise ReleaseError(message=f"{where}: {FIELD_TARGET} {item.target!r} is not a structured file")
    return item


def _structured(*, document: Mapping[str, Any], problems: List[str]) -> Tuple[StructuredRow, ...]:
    """The `structured` member's items in the file's order, none when the layout has no such member; each problem is
    added to `problems`."""
    if FIELD_STRUCTURED not in document:
        return ()
    value = document[FIELD_STRUCTURED]
    if not isinstance(value, list):
        problems.append(f"{LAYOUT_PATH}: {FIELD_STRUCTURED} is not a list")
        return ()
    items: List[StructuredRow] = []
    for index, item in enumerate(value):
        try:
            items.append(_structured_item(index=index, value=item))
        except ReleaseError as error:
            problems.extend(error.details)
    return tuple(items)


def _maps_target(*, row: LayoutRow, target: str) -> bool:
    """`row` maps some release path to the install path `target`, compared without case as exact rows are (D5): an
    exact row whose `target` it is, or a prefix row whose `target` holds it and whose `exclude` does not name it."""
    folded = target.casefold()
    if not row.is_prefix:
        return row.target.casefold() == folded
    directory = row.target.casefold()
    if not folded.startswith(directory):
        return False
    relative = folded[len(directory) :]
    return bool(relative) and relative not in {name.casefold() for name in row.exclude}


def _structured_target_problems(*, structured: Sequence[StructuredRow], rows: Sequence[LayoutRow]) -> List[str]:
    """Each `structured` target named twice, and each row that maps a target the member names (D3)."""
    problems: List[str] = []
    targets: List[str] = []
    for item in structured:
        if item.target in targets:
            problems.append(f"{LAYOUT_PATH}: {FIELD_STRUCTURED} names {item.target} more than once")
        else:
            targets.append(item.target)
    for row in rows:
        problems.extend(
            f"{LAYOUT_PATH}: the row of {row.source} maps {target}, a {FIELD_STRUCTURED} target"
            for target in targets
            if _maps_target(row=row, target=target)
        )
    return problems


def parse_layout(*, content: bytes) -> Layout:
    """The `Layout` the bytes of a `layout.json` blob describe. A format other than `LAYOUT_FORMAT` raises
    `ReleaseError` at once; every other problem of D5 and of issue #170's D2 and D3 is collected, and the layout
    raises one `ReleaseError` that lists them all."""
    document = _document(content=content)
    _check_format(document=document)
    problems: List[str] = []
    rewrites = _rewrites(document=document, problems=problems)
    rows = _rows(document=document, rewrites=rewrites, problems=problems)
    problems.extend(_shared_target_problems(rows=rows))
    structured = _structured(document=document, problems=problems)
    problems.extend(_structured_target_problems(structured=structured, rows=rows))
    _raise_if_any(problems=problems)
    return Layout(rows=rows, rewrites=rewrites, structured=structured)


# --- The rewrite (design D6) ----------------------------------------------------------------------------------------


def apply_rewrite(*, content: bytes, replacements: Sequence[Tuple[str, str]]) -> bytes:
    """`content` with each `(old, new)` pair of `replacements` applied in order, as successive `bytes.replace` calls
    over the whole content (D6)."""
    rewritten = content
    for old, new in replacements:
        # bytes.replace takes its arguments positionally only
        rewritten = rewritten.replace(old.encode(encoding=TEXT_ENCODING), new.encode(encoding=TEXT_ENCODING))
    return rewritten
