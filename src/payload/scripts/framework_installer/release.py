"""The installer engine's release reader (issue #168, design § Data flow "The target", D5, D6, D11, D12 and
§ Security Considerations "Links in a release"): a release's framework files, read from the bare cache.

``read_target`` gives the target of a verb (issue #170 D3 "Reading"), a ``ReleaseTarget``: its ``files``, one
``ReleaseFile`` (install path, source path, installed content, executable, class) per install path, sorted by install
path, for the rows it reads, and its ``structured`` sources, one ``StructuredSource`` (install path, release path,
content as committed) per item of the layout's ``structured`` member it reads, in the layout's order. A row is read
when its ``tree`` is ``shared`` or a present client tree and it has no ``group`` or a chosen one; a ``structured`` item
when its format's tree (``structured.FORMATS``, issue #170 D3 "Trees") is ``shared`` or a present client tree, so the
settings' and ``CLAUDE.md``'s sources are read with the ``claude`` tree and ``.gitignore``'s always. ``read_release``
gives ``read_target(...).files``. Both read the release from the cache the caller's ``CacheGit.ensure_release``
accepted, never fetching, in three git processes (AC-3.1):

1. ``layout.json`` (``layout.LAYOUT_PATH``) in one ``cat-file --batch``, parsed by ``layout.parse_layout`` (D5);
2. the tree in one ``ls-tree -r -z --full-tree``, each blob a read row maps checked: its release path and its install
   path by ``paths.checked_path``, its mode a file's (``100644`` or ``100755``, never a ``120000`` symlink or a
   ``160000`` gitlink), its install path mapped once (compared without case, as ``layout.py`` compares exact rows),
   every exact ``source`` a file of the release and every prefix mapping at least one blob (D5); each read structured
   item's ``source`` is checked the same way, a file of the release whose release path the path rule accepts;
3. the mapped blobs and the read structured sources in one more ``cat-file --batch``, each refused when it holds CR LF
   (D11), each mapped blob's row's rewrite then applied by ``layout.apply_rewrite`` (D6). A rewritten content that
   holds CR LF is refused too, so an LF checkout's raw ``sha256sum`` matches every recorded digest (AC-2.3).

A file is executable when its ``ls-tree`` mode is ``100755`` or its row is an ``executable`` row (D12); its class is its
row's ``file_class``, so a prefix row gives its class to every file it maps (issue #170 D2); its ``rewrite`` is the
``(old, new)`` pairs ``release_file`` applied, its row's rewrite in the layout's order or ``()`` for a row that names
none, so a base read later is rewritten as its file was (issue #169 D5 "Reading a base"). Every refusal of the
release's content raises ``ReleaseError`` naming the tag and the release path or the install path at fault; a path the
path rule refuses keeps ``checked_path``'s reason, chained. Standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Collection, Dict, FrozenSet, List, Mapping, Optional, Sequence, Tuple

from framework_installer.errors import RefusedError, ReleaseError
from framework_installer.git import CacheGit, TreeEntry
from framework_installer.layout import (
    LAYOUT_PATH,
    TREE_SHARED,
    Layout,
    LayoutRow,
    StructuredRow,
    apply_rewrite,
    parse_layout,
)
from framework_installer.ownership import CLASS_MANAGED
from framework_installer.paths import checked_path
from framework_installer.structured import format_of

# --- Tree entry modes (git-scm.com git-ls-tree; design D12, § Security Considerations "Links in a release") ---------
MODE_FILE = "100644"
MODE_EXECUTABLE = "100755"
MODE_SYMLINK = "120000"
MODE_GITLINK = "160000"
#: The modes of the entries a read row may map: the files.
FILE_MODES: FrozenSet[str] = frozenset({MODE_FILE, MODE_EXECUTABLE})
#: What a refusal calls an entry of each mode a row may not map.
REFUSED_KINDS: Mapping[str, str] = MappingProxyType({MODE_SYMLINK: "a symlink", MODE_GITLINK: "a gitlink"})
OTHER_KIND = "not a file"

# --- Content (design D11) -------------------------------------------------------------------------------------------
CRLF = b"\r\n"

# --- How the refusals name a path (design § Operability, "Logs") ----------------------------------------------------
WHAT_SOURCE = "the release path"
WHAT_TARGET = "the install path"


@dataclass(frozen=True)
class ReleaseFile:
    """One framework file of a release as the engine installs it: its `install_path` below the project root, its
    `source_path` in the release, its `content` (the blob with its row's rewrite applied), whether it is
    `executable` (an `ls-tree` mode `100755` or an `executable` row, D12), its `file_class`, its row's class
    (issue #170 D2), and its `rewrite`, the `(old, new)` pairs applied to its content, `()` when its row names no
    rewrite (issue #169 D5)."""

    install_path: str
    source_path: str
    content: bytes
    executable: bool
    file_class: str = CLASS_MANAGED
    rewrite: Tuple[Tuple[str, str], ...] = ()


@dataclass(frozen=True)
class StructuredSource:
    """One structured file's framework entries as a release ships them (issue #170 D3 "Reading"): the structured
    file's install path `target`, the release path `source` of its entries, and that blob's `content` as the release
    commits it."""

    target: str
    source: str
    content: bytes


@dataclass(frozen=True)
class ReleaseTarget:
    """What a verb reads of a release (issue #170 D3 "Reading"): its framework `files`, as `read_release` gives them,
    and the `structured` sources of the read trees, in the layout's order."""

    files: List[ReleaseFile]
    structured: Tuple[StructuredSource, ...]


@dataclass(frozen=True)
class MappedBlob:
    """One tree entry a read row maps, and the install path it maps it to."""

    row: LayoutRow
    entry: TreeEntry
    install_path: str


# --- Selection ------------------------------------------------------------------------------------------------------


def row_is_read(*, row: LayoutRow, trees: Collection[str], groups: Collection[str]) -> bool:
    """`row`'s tree is `shared` or one of `trees`, and it has no group or one of `groups`."""
    in_tree = row.tree == TREE_SHARED or row.tree in trees
    return in_tree and (row.group is None or row.group in groups)


def structured_in_trees(*, path: str, trees: Collection[str]) -> bool:
    """The tree of the structured path `path`'s format (issue #170 D3 "Trees", `structured.FORMATS`) is `shared` or
    one of `trees`."""
    tree = format_of(path=path).tree
    return tree == TREE_SHARED or tree in trees


def structured_is_read(*, item: StructuredRow, trees: Collection[str]) -> bool:
    """`item`'s target is a structured path of `trees` (`structured_in_trees`)."""
    return structured_in_trees(path=item.target, trees=trees)


# --- Step 1: the layout ---------------------------------------------------------------------------------------------


def read_layout(*, cache: CacheGit, tag: str) -> Layout:
    """The `Layout` of `tag`'s `layout.json`, read in one `cat-file --batch`; a release without one raises."""
    (content,) = cache.read_blobs(tag=tag, paths=[LAYOUT_PATH])
    if content is None:
        raise ReleaseError(message=f"release {tag}: it holds no {LAYOUT_PATH}")
    return parse_layout(content=content)


# --- Step 2: the tree -----------------------------------------------------------------------------------------------


def _checked(*, tag: str, text: str, what: str, context: str = "") -> None:
    """`checked_path`'s judgement of `text`; its `RefusedError` is raised again as a `ReleaseError` of `tag`."""
    try:
        checked_path(text=text, what=what)
    except RefusedError as error:
        raise ReleaseError(message=f"release {tag}: {error.message}{context}") from error


def _refused_kind(*, entry: TreeEntry) -> Optional[str]:
    """What a refusal calls `entry` when it is no file (a symlink, a gitlink, anything else); None for a file."""
    if entry.mode in FILE_MODES:
        return None
    return REFUSED_KINDS.get(entry.mode, OTHER_KIND)


def _checked_blob(*, tag: str, row: LayoutRow, entry: TreeEntry, install_path: str) -> MappedBlob:
    """`entry` as `row` maps it to `install_path`, when both paths pass the path rule and `entry` is a file."""
    _checked(tag=tag, text=entry.path, what=WHAT_SOURCE)
    _checked(tag=tag, text=install_path, what=WHAT_TARGET, context=f", mapped from {entry.path!r}")
    kind = _refused_kind(entry=entry)
    if kind is not None:
        raise ReleaseError(
            message=f"release {tag}: {WHAT_SOURCE} {entry.path!r}, mapped to {install_path!r}, is {kind} "
            f"(mode {entry.mode}); a layout row maps files only"
        )
    return MappedBlob(row=row, entry=entry, install_path=install_path)


def _unmapped_row(*, tag: str, row: LayoutRow) -> ReleaseError:
    """The refusal of a read row that maps no blob: an exact `source` the release lacks, or an empty prefix (D5)."""
    if row.is_prefix:
        return ReleaseError(message=f"release {tag}: the prefix {row.source!r} of {row.target!r} maps no blob")
    return ReleaseError(
        message=f"release {tag}: the source {row.source!r} of {WHAT_TARGET} {row.target!r} is not a file of the release"
    )


def row_blobs(*, tag: str, row: LayoutRow, entries: Sequence[TreeEntry]) -> List[MappedBlob]:
    """Every entry of `entries` that `row` maps, each checked; a row that maps none raises."""
    mapped: List[MappedBlob] = []
    for entry in entries:
        install_path = row.target_of(path=entry.path)
        if install_path is not None:
            mapped.append(_checked_blob(tag=tag, row=row, entry=entry, install_path=install_path))
    if not mapped:
        raise _unmapped_row(tag=tag, row=row)
    return mapped


def _check_unique(*, tag: str, mapped: Sequence[MappedBlob]) -> None:
    """Refuse an install path two blobs map, compared without case."""
    first_of: Dict[str, MappedBlob] = {}
    for blob in mapped:
        earlier = first_of.setdefault(blob.install_path.casefold(), blob)
        if earlier is not blob:
            raise ReleaseError(
                message=f"release {tag}: {WHAT_TARGET} {blob.install_path!r} is mapped twice, from "
                f"{earlier.entry.path!r} (row {earlier.row.source!r}) and from {blob.entry.path!r} "
                f"(row {blob.row.source!r})"
            )


def mapped_blobs(*, tag: str, rows: Sequence[LayoutRow], entries: Sequence[TreeEntry]) -> List[MappedBlob]:
    """Every blob the read `rows` map among `entries`, the one `ls-tree` of `tag`, each install path mapped once."""
    mapped = [blob for row in rows for blob in row_blobs(tag=tag, row=row, entries=entries)]
    _check_unique(tag=tag, mapped=mapped)
    return mapped


def check_structured_source(*, tag: str, item: StructuredRow, entries: Mapping[str, TreeEntry]) -> None:
    """Refuse a read structured item whose `source` the path rule refuses or that is no file of the release among
    `entries` (each tree entry by its path), as a read row's blobs are refused (issue #170 D3 "Reading")."""
    _checked(tag=tag, text=item.source, what=WHAT_SOURCE, context=f", the entries of {item.target!r}")
    entry = entries.get(item.source)
    if entry is None:
        raise ReleaseError(
            message=f"release {tag}: the source {item.source!r} of the structured file {item.target!r} is not a file "
            "of the release"
        )
    kind = _refused_kind(entry=entry)
    if kind is not None:
        raise ReleaseError(
            message=f"release {tag}: {WHAT_SOURCE} {item.source!r}, the entries of {item.target!r}, is {kind} "
            f"(mode {entry.mode}); a structured source is a file"
        )


# --- Step 3: the blobs ----------------------------------------------------------------------------------------------


def read_contents(*, cache: CacheGit, tag: str, paths: Collection[str]) -> Dict[str, bytes]:
    """The blob of each of the release paths `paths`, read in one `cat-file --batch`; a blob that holds CR LF raises
    (D11)."""
    sources = sorted(set(paths))
    contents: Dict[str, bytes] = {}
    for source, content in zip(sources, cache.read_blobs(tag=tag, paths=sources)):
        if content is None:
            raise ReleaseError(message=f"release {tag}: the cache holds no blob for {source!r}, which its tree lists")
        if CRLF in content:
            raise ReleaseError(message=f"release {tag}: {WHAT_SOURCE} {source!r} holds CR LF; a release blob is LF")
        contents[source] = content
    return contents


def release_file(*, tag: str, layout: Layout, blob: MappedBlob, content: bytes) -> ReleaseFile:
    """`blob` as installed: `content` with its row's rewrite applied, executable for a `100755` mode or an
    `executable` row, recording the pairs it applied (issue #169 D5); a rewritten content that holds CR LF raises
    (AC-2.3)."""
    row = blob.row
    rewrite: Tuple[Tuple[str, str], ...] = ()
    if row.rewrite is not None:
        rewrite = tuple(layout.rewrites[row.rewrite])
        content = apply_rewrite(content=content, replacements=rewrite)
        if CRLF in content:
            raise ReleaseError(
                message=f"release {tag}: {WHAT_TARGET} {blob.install_path!r} holds CR LF after the rewrite "
                f"{row.rewrite!r}"
            )
    return ReleaseFile(
        install_path=blob.install_path,
        source_path=blob.entry.path,
        content=content,
        executable=blob.entry.mode == MODE_EXECUTABLE or row.executable,
        file_class=row.file_class,
        rewrite=rewrite,
    )


# --- The target -----------------------------------------------------------------------------------------------------


def read_target(*, cache: CacheGit, tag: str, trees: Collection[str], groups: Collection[str]) -> ReleaseTarget:
    """The `ReleaseTarget` of the release `tag` for the present client `trees` and the chosen `groups`, read from
    `cache` alone in three git processes (design § Data flow, "The target"; issue #170 D3 "Reading"): its framework
    files, one per install path, sorted by install path, and the structured sources of the read trees, their blobs
    read in the files' `cat-file --batch`. `cache` holds the release already (`CacheGit.ensure_release`); every
    refusal of the release's content raises `ReleaseError`."""
    layout = read_layout(cache=cache, tag=tag)
    rows = [row for row in layout.rows if row_is_read(row=row, trees=trees, groups=groups)]
    items = [item for item in layout.structured if structured_is_read(item=item, trees=trees)]
    entries = cache.list_tree(tag=tag)
    mapped = mapped_blobs(tag=tag, rows=rows, entries=entries)
    entries_by_path = {entry.path: entry for entry in entries}
    for item in items:
        check_structured_source(tag=tag, item=item, entries=entries_by_path)
    paths = [*(blob.entry.path for blob in mapped), *(item.source for item in items)]
    contents = read_contents(cache=cache, tag=tag, paths=paths)
    files = [release_file(tag=tag, layout=layout, blob=blob, content=contents[blob.entry.path]) for blob in mapped]
    structured = tuple(
        StructuredSource(target=item.target, source=item.source, content=contents[item.source]) for item in items
    )
    return ReleaseTarget(files=sorted(files, key=lambda file: file.install_path), structured=structured)


def read_release(*, cache: CacheGit, tag: str, trees: Collection[str], groups: Collection[str]) -> List[ReleaseFile]:
    """The framework files of the release `tag` for the present client `trees` and the chosen `groups`, one per
    install path, sorted by install path, read from `cache` alone: `read_target(...).files` (issue #170 D3
    "Reading"). `cache` holds the release already (`CacheGit.ensure_release`); every refusal of the release's content
    raises `ReleaseError`."""
    return read_target(cache=cache, tag=tag, trees=trees, groups=groups).files
