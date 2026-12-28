"""The installer engine's release reader (issue #168, design § Data flow "The target", D5, D6, D11, D12 and
§ Security Considerations "Links in a release"): a release's framework files, read from the bare cache.

``read_release`` gives the target of a verb: one ``ReleaseFile`` (install path, source path, installed content,
executable) per install path, sorted by install path, for the rows it reads. A row is read when its ``tree`` is
``shared`` or a present client tree and it has no ``group`` or a chosen one. It reads the release from the cache the
caller's ``CacheGit.ensure_release`` accepted, never fetching, in three git processes (AC-3.1):

1. ``layout.json`` (``layout.LAYOUT_PATH``) in one ``cat-file --batch``, parsed by ``layout.parse_layout`` (D5);
2. the tree in one ``ls-tree -r -z --full-tree``, each blob a read row maps checked: its release path and its install
   path by ``paths.checked_path``, its mode a file's (``100644`` or ``100755``, never a ``120000`` symlink or a
   ``160000`` gitlink), its install path mapped once (compared without case, as ``layout.py`` compares exact rows),
   every exact ``source`` a file of the release and every prefix mapping at least one blob (D5);
3. the mapped blobs in one more ``cat-file --batch``, each refused when it holds CR LF (D11), its row's rewrite then
   applied by ``layout.apply_rewrite`` (D6). A rewritten content that holds CR LF is refused too, so an LF checkout's
   raw ``sha256sum`` matches every recorded digest (AC-2.3).

A file is executable when its ``ls-tree`` mode is ``100755`` or its row is an ``executable`` row (D12). Every refusal
of the release's content raises ``ReleaseError`` naming the tag and the release path or the install path at fault; a
path the path rule refuses keeps ``checked_path``'s reason, chained. Standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Collection, Dict, FrozenSet, List, Mapping, Sequence

from framework_installer.errors import RefusedError, ReleaseError
from framework_installer.git import CacheGit, TreeEntry
from framework_installer.layout import LAYOUT_PATH, TREE_SHARED, Layout, LayoutRow, apply_rewrite, parse_layout
from framework_installer.paths import checked_path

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
    `source_path` in the release, its `content` (the blob with its row's rewrite applied) and whether it is
    `executable` (an `ls-tree` mode `100755` or an `executable` row, D12)."""

    install_path: str
    source_path: str
    content: bytes
    executable: bool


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


def _checked_blob(*, tag: str, row: LayoutRow, entry: TreeEntry, install_path: str) -> MappedBlob:
    """`entry` as `row` maps it to `install_path`, when both paths pass the path rule and `entry` is a file."""
    _checked(tag=tag, text=entry.path, what=WHAT_SOURCE)
    _checked(tag=tag, text=install_path, what=WHAT_TARGET, context=f", mapped from {entry.path!r}")
    if entry.mode not in FILE_MODES:
        kind = REFUSED_KINDS.get(entry.mode, OTHER_KIND)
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


def mapped_blobs(*, cache: CacheGit, tag: str, rows: Sequence[LayoutRow]) -> List[MappedBlob]:
    """Every blob the read `rows` map, from one `ls-tree` of `tag`, each install path mapped once."""
    entries = cache.list_tree(tag=tag)
    mapped = [blob for row in rows for blob in row_blobs(tag=tag, row=row, entries=entries)]
    _check_unique(tag=tag, mapped=mapped)
    return mapped


# --- Step 3: the blobs ----------------------------------------------------------------------------------------------


def read_contents(*, cache: CacheGit, tag: str, mapped: Sequence[MappedBlob]) -> Dict[str, bytes]:
    """Each mapped release path's blob, read in one `cat-file --batch`; a blob that holds CR LF raises (D11)."""
    sources = sorted({blob.entry.path for blob in mapped})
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
    `executable` row; a rewritten content that holds CR LF raises (AC-2.3)."""
    row = blob.row
    if row.rewrite is not None:
        content = apply_rewrite(content=content, replacements=layout.rewrites[row.rewrite])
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
    )


# --- The target -----------------------------------------------------------------------------------------------------


def read_release(*, cache: CacheGit, tag: str, trees: Collection[str], groups: Collection[str]) -> List[ReleaseFile]:
    """The framework files of the release `tag` for the present client `trees` and the chosen `groups`, one per
    install path, sorted by install path, read from `cache` alone (design § Data flow, "The target"). `cache` holds
    the release already (`CacheGit.ensure_release`); every refusal of the release's content raises `ReleaseError`."""
    layout = read_layout(cache=cache, tag=tag)
    rows = [row for row in layout.rows if row_is_read(row=row, trees=trees, groups=groups)]
    mapped = mapped_blobs(cache=cache, tag=tag, rows=rows)
    contents = read_contents(cache=cache, tag=tag, mapped=mapped)
    files = [release_file(tag=tag, layout=layout, blob=blob, content=contents[blob.entry.path]) for blob in mapped]
    return sorted(files, key=lambda file: file.install_path)
