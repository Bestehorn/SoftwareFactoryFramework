"""The installer engine's ``adopt`` verb (issue #169, design D1, D3, D4, D7 to D10 and § Data flow ``adopt``):
``AdoptCommand``, ``ADOPT_TREE_TEXTS``, ``ADOPT_REASON``, ``MODE_RECORDED_LINE``, ``CandidateIndex``, the
classification and ``proposed_overlays``.

``adopt --release TAG [--source SOURCE]`` records a project that holds the framework's files and no lock in the lock of
the release ``TAG``, and changes no framework file, no marker, no ref and no index (AC-1, D11). ``AdoptCommand`` is a
``commands.NewLockCommand``, as ``install`` is, so its refusals are ``RefusedError``, ``ReleaseError`` and
``NoLockError``, the refused status. D1's order, every refusal before the first write and the first four before any
git process: the tag's form (``checked_tag``), an existing lock JSON (``refuse_lock``), no client tree
(``checked_trees``), an old settings file beside no ``config/framework.json``
(``framework_settings.refuse_beside_old_files``, its ``SettingsError`` raised again as ``RefusedError``); then the
source (``framework_source``), the top level (``checked_project_git``), D2's branch and the clean tree
(``commands.checked_update_tree`` with ``ADOPT_TREE_TEXTS``, whose reasons name ``adopt``), the cache
(``release_cache``) and the target's ``layout.json`` (``release.read_layout``).

§ Data flow, after those steps:

1. The groups (D8, ``chosen_groups``): one ``list_tree`` of the target and, for each group ``layout.json`` names, its
   read rows mapped over it by ``release.mapped_blobs``; a group is chosen when the project holds a file at one of
   those install paths, judged by ``paths.target_on_disk``. No group starts no process.
2. The target: ``release.read_target`` for the present trees and the chosen groups.
3. The candidates (D3, ``adoption_candidates``), each a ``Candidate``, a ``lock.Base`` and the revision it is read at:
   ``git.CacheGit.release_tags`` of the target, the newest first, each at ``git.tag_commit``; then the marker of each
   present tree (``commands.marker_paths``) whose ``commands.marker_commit`` against the target names a commit, in
   ``MARKER_PATHS`` order. A marker that is a file and whose ``marker_commit`` is None is D1 step 10's
   ``RefusedError``, naming the marker's path, never its field or a commit.
4. ``CandidateIndex.read``: one ``list_revision`` per candidate, its file entries (``release.FILE_MODES``) whose paths
   ``paths.checked_path`` accepts, then one ``read_objects`` of the distinct object ids, each blob read with CR LF as
   LF; for no rewrite and each rewrite the target's files name (``ReleaseFile.rewrite``), the digest of
   ``layout.apply_rewrite`` of each blob, mapped to the candidates and source paths that hold it.
5. ``classify`` of each target file (D4), the first rule that applies: no file is ``absent`` and not recorded; a
   ``seeded`` file is ``seeded`` and a ``tolerant`` one ``tolerant``, each at the target's source and digest, a
   tolerant file that differs from the target's left to the update run's merge; a file whose digest is the target's
   takes the target's class; a file whose digest the index holds under the file's rewrite is ``merged`` with a base,
   the newest matching tag, else the first matching marker, its source the target row's source where that candidate
   holds the content there, else the first matching path in sorted order, and the file's own digest; any other file
   is ``project`` with ``ADOPT_REASON``, at the target's source and digest, and keeps the file read with CR LF as LF.
6. The proposed overlays (D10, ``adoption_overlays``): for the ``project`` paths, ``proposed_overlays`` of each one's
   file, its candidates' blobs at the target row's source with the row's rewrite applied
   (``CandidateIndex.contents_at``, in preference order) and the target's content.
   ``proposed_overlays(*, files, candidates, targets)`` is pure, each argument a mapping of those paths: a path's
   reference is, of its target content and then its candidates, the one whose lines (split at LF alone) have the
   highest ``difflib.SequenceMatcher(autojunk=False)`` ratio against the file's, the first on a tie; each ``replace``
   opcode of equal line counts gives a pair per line, the two lines without their common prefix and suffix, each
   boundary moved outward to white space or the line's edge (``differing_words``), a pair with an empty reference side
   dropped; a pair two or more paths hold is proposed once for each of them whose target content holds its ``text``
   and that ``overlays.overlay_problems`` accepts, as a ``replace`` ``overlays.Overlay``. A content that is no UTF-8
   gives no line and no reference.
7. The lock (``adopted_lock``): the target's tag, the chosen groups, every recorded path's source, digest and class,
   the differing tolerant paths in ``left_to_merge``, ``ADOPT_REASON`` for each ``project`` path and each based path's
   ``Base``; no hold, overlay or framework entry, so no proposal is recorded. ``lock.render_lock`` judges it before any
   write.
8. The update settings (D7, ``read_settings``): a key whose origin is ``framework_settings.ORIGIN_DEFAULT`` is unset.
   Every path ``adopt`` writes is judged by ``paths.target_on_disk``, then: an unset ``update.source_url`` written,
   through ``framework_update_check.record_source`` for a ``--source`` that is a directory (it prints
   ``SOURCE_RECORDED_LINE`` itself) and ``framework_settings.set_value`` otherwise, ``adopt`` printing that line; an
   unset ``update.mode`` written as ``ask`` and ``MODE_RECORDED_LINE`` printed; then the checksum file and the lock JSON
   last through ``project.FileWriter``, and no setup step after them: issue #209 design C3 runs
   ``commands.enable_tracked_hooks`` after ``install`` and ``apply`` alone, and ``adopt`` writes no ``.githooks/`` file
   (AC-1), so the first ``apply`` from its lock runs it. A ``SettingsError`` or ``UpdateCheckError`` is raised again as
   an ``InstallerError`` with its message and details, the error status; a failure after the first write is a
   ``WriteError`` whose details name ``config/framework.json`` and each lock file written.
9. The class lines (D9): one per target path, sorted by path, the word (``managed``, ``merged``, ``seeded``,
   ``tolerant``, ``project`` or ``absent``), a TAB and the path; a based ``merged`` line adds a TAB and the base's tag
   or marker path, a tolerant line left to the merge a TAB and ``left to merge``. Then the overlay lines
   (``overlay_lines``), one per proposal, sorted by path and then by its JSON: ``overlay``, a TAB, the path, a TAB and
   its lock object (``kind``, ``path`` and its members) as ``json.dumps(sort_keys=True, separators=(",", ":"))``,
   which escapes control characters. No line and no reason names the framework source, a commit or a URL of the
   settings; an overlay line quotes project file text.

Standard library only. ``framework_settings`` and ``framework_update_check`` are the sibling scripts beside the
package, imported by name (issue #168 design D9).
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Collection, Dict, List, Mapping, Optional, Sequence, Set, Tuple

import framework_settings
import framework_update_check

from framework_installer.checksums import digest, normalised
from framework_installer.commands import (
    MESSAGE_BRANCH_FORMS,
    MESSAGE_WRITTEN_BEFORE,
    NewLockCommand,
    Outcome,
    PendingWrite,
    TreeTexts,
    checked_update_tree,
    lock_writes,
    marker_commit,
    marker_paths,
    project_copy,
)
from framework_installer.errors import InstallerError, RefusedError, WriteError
from framework_installer.git import CacheGit, tag_commit
from framework_installer.layout import TEXT_ENCODING, Layout, apply_rewrite
from framework_installer.lock import Base, Lock
from framework_installer.overlays import (
    FIELD_KIND,
    FIELD_PATH,
    FIELD_REPLACEMENT,
    FIELD_TEXT,
    KIND_REPLACE,
    Overlay,
    overlay_problems,
)
from framework_installer.ownership import CLASS_MERGED, CLASS_PROJECT, CLASS_SEEDED, CLASS_TOLERANT
from framework_installer.paths import checked_path, target_on_disk
from framework_installer.project import FileWriter
from framework_installer.release import FILE_MODES, ReleaseFile, mapped_blobs, read_layout, read_target, row_is_read
from framework_installer.verifying import LINE_SEPARATOR

logger = logging.getLogger(name=__name__)

# --- The reason and the lines (design D4, D7, D9) -------------------------------------------------------------------
#: The reason the lock records for each path `adopt` records `project` (D4).
ADOPT_REASON = "differed from every framework version at adoption"
#: What `adopt` prints when it writes `update.mode` (D7); `framework_update_check.SOURCE_RECORDED_LINE` is the source's.
MODE_RECORDED_LINE = "update.mode recorded"
#: D9's word for a target path the project holds no file at, which the lock does not record.
WORD_ABSENT = "absent"
#: What a `tolerant` line adds when the file differs from the target's and is left to the update run's merge (D9).
LEFT_TO_MERGE = "left to merge"
#: D9's first field of a proposed overlay's line, and the compact form of its lock object on that line.
WORD_OVERLAY = "overlay"
OVERLAY_JSON_SEPARATORS: Tuple[str, str] = (",", ":")

# --- The refusals and errors (they name the tag, the path or the step, never the source or a commit) ----------------
#: D1 step 7's reasons, each naming the verb.
ADOPT_TREE_TEXTS = TreeTexts(
    wrong_branch=f"adopt --release {{tag}} runs on the branch {MESSAGE_BRANCH_FORMS}, not on {{branch}}",
    detached=f"adopt --release {{tag}} runs on the branch {MESSAGE_BRANCH_FORMS}, not on a detached HEAD",
    not_clean="the working tree is not clean, so adopt writes nothing: git status lists {entries}",
)
#: D1 step 10: a marker whose first field names no commit the target contains, named by its path alone.
MESSAGE_MARKER_NO_COMMIT = (
    "the marker {marker} names no commit that release {tag} contains: correct the marker or remove it, then run adopt "
    "again"
)
#: A blob a candidate's tree lists that the cache does not hold, named by the candidate's tag or marker and the path.
MESSAGE_NO_BLOB = "the release cache holds no blob for {path!r} of {candidate}, which its tree lists"
#: How `checked_path` names a candidate's path it judges (D3 "Reading").
WHAT_CANDIDATE_PATH = "a candidate's release path"

#: A rewrite's `(old, new)` pairs, as `ReleaseFile.rewrite` holds them; `()` is no rewrite.
Rewrite = Tuple[Tuple[str, str], ...]
#: The key of `CandidateIndex.matches`: a rewrite and the digest of a blob with that rewrite applied.
IndexKey = Tuple[Rewrite, str]
NO_REWRITE: Rewrite = ()

#: D10 step 2's pair: the differing words of a reference line, the `text`, and of the file's line, the `replacement`.
Pair = Tuple[str, str]
#: How many `project` paths make a pair recur (D10 step 3).
RECURRING_PATHS = 2
#: The one separator of D10's lines, since an overlay's `text` may be any part of an LF-only content.
LINE_FEED = "\n"
#: The `SequenceMatcher` opcode whose lines D10 step 2 pairs.
OPCODE_REPLACE = "replace"


# --- The candidates (design D3) -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Candidate:
    """One framework version a project file may have been installed from (D3): the `base` the lock records for it, a
    release tag or a marker path, and the `revision` of the cache it is read at, `tag_commit` of a tag or a marker's
    commit, which no output names."""

    base: Base
    revision: str

    def name(self) -> str:
        """What a line and a reason name the candidate by: its release tag or its marker's install path."""
        return base_name(base=self.base)


def base_name(*, base: Base) -> str:
    """A `Base`'s release tag, else its marker's install path (D9)."""
    return base.release or base.marker


def adoption_candidates(*, cache: CacheGit, root: Path, tag: str, trees: Collection[str]) -> List[Candidate]:
    """The candidates of an adoption at the release `tag` below `root` (D3): each release tag `CacheGit.release_tags`
    gives, the newest first, then the marker of each of `trees` whose `marker_commit` against `tag` names a commit, in
    `MARKER_PATHS` order. A marker that is a file and names no such commit raises `RefusedError` naming its path
    (D1 step 10)."""
    tags = cache.release_tags(tag=tag)
    candidates = [Candidate(base=Base(release=name), revision=tag_commit(tag=name)) for name in reversed(tags)]
    for marker in marker_paths(trees=trees):
        commit = marker_commit(cache=cache, root=root, marker=marker, release=tag)
        if commit is not None:
            candidates.append(Candidate(base=Base(marker=marker), revision=commit))
        elif target_on_disk(root=root, path=marker).is_file():
            raise RefusedError(message=MESSAGE_MARKER_NO_COMMIT.format(marker=marker, tag=tag))
    return candidates


def accepted_path(*, text: str) -> bool:
    """`paths.checked_path` accepts the release path `text`; a candidate's path it refuses is no source (D3)."""
    try:
        checked_path(text=text, what=WHAT_CANDIDATE_PATH)
    except RefusedError:
        return False
    return True


def candidate_sources(*, cache: CacheGit, candidate: Candidate) -> Dict[str, str]:
    """Each file of `candidate`'s tree, its release path to its object id: one `list_revision`, its entries of a file's
    mode (`FILE_MODES`) whose paths `accepted_path` accepts (D3 "Reading")."""
    return {
        entry.path: entry.object_id
        for entry in cache.list_revision(revision=candidate.revision)
        if entry.mode in FILE_MODES and accepted_path(text=entry.path)
    }


class CandidateIndex:
    """The candidates' files (D3 "Reading"): `candidates` in preference order, each one's `sources` (release path to
    object id), the `blobs` by object id, each read with CR LF as LF, and `matches`, for each rewrite and digest the
    release paths, sorted, of each candidate whose blob at that path gives that digest with that rewrite applied."""

    def __init__(
        self,
        *,
        candidates: Sequence[Candidate],
        sources: Mapping[Candidate, Mapping[str, str]],
        blobs: Mapping[str, bytes],
        matches: Mapping[IndexKey, Mapping[Candidate, Sequence[str]]],
    ) -> None:
        self.candidates = tuple(candidates)
        self.sources = sources
        self.blobs = blobs
        self.matches = matches

    @classmethod
    def read(cls, *, cache: CacheGit, candidates: Sequence[Candidate], rewrites: Collection[Rewrite]) -> CandidateIndex:
        """The index of `candidates` for no rewrite and each of `rewrites`: one `list_revision` per candidate and one
        `read_objects` of the distinct object ids, so each blob is read once. A listed blob the cache does not hold
        raises `InstallerError` naming the candidate and the path."""
        sources = {candidate: candidate_sources(cache=cache, candidate=candidate) for candidate in candidates}
        holders: Dict[str, Tuple[Candidate, str]] = {}
        for candidate in candidates:
            for path, object_id in sorted(sources[candidate].items()):
                holders.setdefault(object_id, (candidate, path))
        object_ids = sorted(holders)
        blobs: Dict[str, bytes] = {}
        for object_id, blob in zip(object_ids, cache.read_objects(names=object_ids)):  # zip takes them positionally
            if blob is None:
                candidate, path = holders[object_id]
                raise InstallerError(message=MESSAGE_NO_BLOB.format(path=path, candidate=candidate.name()))
            blobs[object_id] = normalised(data=blob)
        matches: Dict[IndexKey, Dict[Candidate, List[str]]] = {}
        for rewrite in sorted({NO_REWRITE, *rewrites}):
            digests = {
                object_id: digest(data=apply_rewrite(content=blob, replacements=rewrite))
                for object_id, blob in blobs.items()
            }
            for candidate in candidates:
                for path, object_id in sorted(sources[candidate].items()):
                    found = matches.setdefault((rewrite, digests[object_id]), {})
                    found.setdefault(candidate, []).append(path)
        return cls(candidates=candidates, sources=sources, blobs=blobs, matches=matches)

    def base_of(self, *, file: ReleaseFile, file_digest: str) -> Optional[Tuple[Candidate, str]]:
        """The base of the target file `file` whose project copy has the digest `file_digest` (D4 "The base"): the
        first candidate, in preference order, that holds that digest under `file`'s rewrite, and its source path,
        `file.source_path` when the candidate holds the content there, else the first matching path in sorted order;
        None when no candidate holds it."""
        found = self.matches.get((file.rewrite, file_digest), {})
        for candidate in self.candidates:
            paths = found.get(candidate)
            if paths:
                return candidate, file.source_path if file.source_path in paths else paths[0]
        return None

    def contents_at(self, *, file: ReleaseFile) -> Tuple[bytes, ...]:
        """The blob each candidate holds at the target file `file`'s source path with `file`'s rewrite applied, in
        preference order, the candidates that hold no file there left out (D10 step 1)."""
        object_ids = (self.sources[candidate].get(file.source_path) for candidate in self.candidates)
        return tuple(
            apply_rewrite(content=self.blobs[object_id], replacements=file.rewrite)
            for object_id in object_ids
            if object_id is not None
        )


# --- The groups (design D8) -----------------------------------------------------------------------------------------


def chosen_groups(*, root: Path, cache: CacheGit, tag: str, layout: Layout, trees: Collection[str]) -> Tuple[str, ...]:
    """The groups `layout` names whose files the project below `root` holds (D8), sorted: the target `tag` listed
    once, and each group chosen when a file is at one install path its read rows map (`mapped_blobs`), judged by
    `target_on_disk`. A layout that names no group starts no process."""
    names: Set[str] = {group for group in (row.group for row in layout.rows) if group is not None}
    if not names:
        return ()
    entries = cache.list_tree(tag=tag)
    chosen: List[str] = []
    for name in sorted(names):
        rows = [row for row in layout.rows if row.group == name and row_is_read(row=row, trees=trees, groups=(name,))]
        if not rows:
            continue
        blobs = mapped_blobs(tag=tag, rows=rows, entries=entries)
        if any(target_on_disk(root=root, path=blob.install_path).is_file() for blob in blobs):
            chosen.append(name)
    return tuple(chosen)


# --- The classification (design D4) ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Classified:
    """What `adopt` decides for one target path (D4): its `word`, the recorded class or `absent`; the `source_path` and
    `file_digest` the lock records; the `base` of a based `merged` path; whether it is left to the update run's merge;
    and, of a `project` path, the `content` of the project's file read with CR LF as LF, for `proposed_overlays`
    (D10), empty for every other path."""

    install_path: str
    word: str
    source_path: str = ""
    file_digest: str = ""
    base: Optional[Base] = None
    left_to_merge: bool = False
    content: bytes = b""

    def recorded(self) -> bool:
        """The lock records the path: every path but an absent one (D4 "Not recorded")."""
        return self.word != WORD_ABSENT

    def line(self) -> str:
        """D9's line: the word, a TAB and the path, then a TAB and the base's tag or marker path, then a TAB and
        `left to merge`, each when it applies."""
        parts = [self.word, self.install_path]
        if self.base is not None:
            parts.append(base_name(base=self.base))
        if self.left_to_merge:
            parts.append(LEFT_TO_MERGE)
        return LINE_SEPARATOR.join(parts)


def at_target(*, file: ReleaseFile, word: str, left_to_merge: bool = False, content: bytes = b"") -> Classified:
    """`file`'s install path recorded with the class `word` at the target's source path and digest (D4), keeping the
    project's `content` of a `project` path (D10)."""
    return Classified(
        install_path=file.install_path,
        word=word,
        source_path=file.source_path,
        file_digest=digest(data=file.content),
        left_to_merge=left_to_merge,
        content=content,
    )


def classify(*, root: Path, file: ReleaseFile, index: CandidateIndex) -> Classified:
    """D4's table for the target file `file` and the project's file at its install path below `root`, read through
    `project_copy` (a link refuses) and judged by `checksums.digest`, the first rule that applies."""
    data = project_copy(root=root, path=file.install_path)
    if data is None:
        return Classified(install_path=file.install_path, word=WORD_ABSENT)
    file_digest = digest(data=data)
    differs = file_digest != digest(data=file.content)
    if file.file_class == CLASS_SEEDED:
        return at_target(file=file, word=CLASS_SEEDED)
    if file.file_class == CLASS_TOLERANT:
        return at_target(file=file, word=CLASS_TOLERANT, left_to_merge=differs)
    if not differs:
        return at_target(file=file, word=file.file_class)
    found = index.base_of(file=file, file_digest=file_digest)
    if found is None:
        return at_target(file=file, word=CLASS_PROJECT, content=normalised(data=data))
    candidate, source_path = found
    return Classified(
        install_path=file.install_path,
        word=CLASS_MERGED,
        source_path=source_path,
        file_digest=file_digest,
        base=candidate.base,
    )


def adopted_lock(*, tag: str, groups: Collection[str], classified: Sequence[Classified]) -> Lock:
    """The lock `adopt` writes (D4): the release `tag`, `groups` sorted, and for every recorded path of `classified`
    its source, its digest and its class; the differing tolerant paths left to the merge, `ADOPT_REASON` for each
    `project` path and the `Base` of each based path; no hold, overlay or framework entry."""
    recorded = [item for item in classified if item.recorded()]
    return Lock(
        release_tag=tag,
        groups=tuple(sorted(groups)),
        files={item.install_path: item.source_path for item in recorded},
        digests={item.install_path: item.file_digest for item in recorded},
        left_to_merge=tuple(sorted(item.install_path for item in recorded if item.left_to_merge)),
        classes={item.install_path: item.word for item in recorded},
        reasons={item.install_path: ADOPT_REASON for item in recorded if item.word == CLASS_PROJECT},
        bases={item.install_path: item.base for item in recorded if item.base is not None},
    )


# --- The proposed overlays (design D9, D10) -------------------------------------------------------------------------


def text_lines(*, content: bytes) -> Optional[List[str]]:
    """The lines of the LF-only `content` decoded as UTF-8, each without its LF and split at LF alone, so a line is
    what an overlay's `text` can be found in; None when `content` is no UTF-8, since an overlay's members are text."""
    try:
        text = content.decode(encoding=TEXT_ENCODING)
    except UnicodeDecodeError:
        return None
    lines = text.split(sep=LINE_FEED)
    return lines[:-1] if lines[-1] == "" else lines


def line_ratio(*, reference: Sequence[str], lines: Sequence[str]) -> float:
    """`difflib.SequenceMatcher`'s ratio of the lines `reference` against `lines`, no line junk (D10 step 1)."""
    return SequenceMatcher(a=reference, b=lines, autojunk=False).ratio()


def reference_lines(*, lines: Sequence[str], versions: Sequence[bytes]) -> Optional[List[str]]:
    """D10 step 1: of `versions`, the target's content and then each candidate's, the newest first, the lines of the one
    with the highest `line_ratio` against the file's `lines`, the first on a tie; None when none is UTF-8."""
    best: Optional[List[str]] = None
    best_ratio = -1.0
    for version in versions:
        version_lines = text_lines(content=version)
        if version_lines is None:
            continue
        ratio = line_ratio(reference=version_lines, lines=lines)
        if ratio > best_ratio:
            best, best_ratio = version_lines, ratio
    return best


def differing_words(*, old: str, new: str) -> Optional[Pair]:
    """D10 step 2 for the reference line `old` and the file's line `new`: the two without their common prefix and
    suffix, each boundary moved outward to white space or the line's edge, as `(text, replacement)`; None when the
    reference side is empty. The prefix and the suffix are common, so a boundary moves alike in both lines."""
    limit = min(len(old), len(new))
    prefix = 0
    while prefix < limit and old[prefix] == new[prefix]:
        prefix += 1
    suffix = 0
    while suffix < limit - prefix and old[len(old) - 1 - suffix] == new[len(new) - 1 - suffix]:
        suffix += 1
    while prefix > 0 and not old[prefix - 1].isspace():
        prefix -= 1
    while suffix > 0 and not old[len(old) - suffix].isspace():
        suffix -= 1
    text = old[prefix : len(old) - suffix]
    if not text:
        return None
    return text, new[prefix : len(new) - suffix]


def line_pairs(*, reference: Sequence[str], lines: Sequence[str]) -> Set[Pair]:
    """D10 step 2: for each `replace` opcode of `reference` against the file's `lines` whose two sides have equal line
    counts, the `differing_words` of each line and the file's line at its place."""
    pairs: Set[Pair] = set()
    for opcode, low, high, start, end in SequenceMatcher(a=reference, b=lines, autojunk=False).get_opcodes():
        if opcode != OPCODE_REPLACE or high - low != end - start:
            continue
        for old, new in zip(reference[low:high], lines[start:end]):  # zip takes them positionally
            pair = differing_words(old=old, new=new)
            if pair is not None:
                pairs.add(pair)
    return pairs


def held_pairs(
    *, files: Mapping[str, bytes], candidates: Mapping[str, Sequence[bytes]], targets: Mapping[str, bytes]
) -> Dict[str, Set[Pair]]:
    """D10 steps 1 and 2 for each path of `files`: its `line_pairs` against its `reference_lines` among its target
    content and then its candidates; a path whose file is no UTF-8, or with no reference that is, holds none."""
    held: Dict[str, Set[Pair]] = {}
    for path, content in files.items():
        lines = text_lines(content=content)
        if lines is None:
            continue
        reference = reference_lines(lines=lines, versions=(targets[path], *candidates[path]))
        if reference is not None:
            held[path] = line_pairs(reference=reference, lines=lines)
    return held


def recurring_pairs(*, held: Mapping[str, Set[Pair]]) -> Set[Pair]:
    """D10 step 3: the pairs that `RECURRING_PATHS` or more paths of `held` hold."""
    holders: Dict[Pair, int] = {}
    for pairs in held.values():
        for pair in pairs:
            holders[pair] = holders.get(pair, 0) + 1  # dict.get takes its values positionally
    return {pair for pair, count in holders.items() if count >= RECURRING_PATHS}


def proposed_overlays(
    *, files: Mapping[str, bytes], candidates: Mapping[str, Sequence[bytes]], targets: Mapping[str, bytes]
) -> List[Overlay]:
    """D10, pure: `files` maps each `project` path to its file, LF only; `candidates` each such path to the candidates'
    contents at its source with its rewrite applied, the newest first; `targets` each such path to the target's
    content. A pair of `held_pairs` that `recurring_pairs` names is proposed once for each path that holds it and whose
    target content holds its `text`, so that `overlays.overlaid` applies it, as a `replace` `Overlay` that
    `overlay_problems` accepts (D10 step 4). Sorted by path, then by pair."""
    held = held_pairs(files=files, candidates=candidates, targets=targets)
    recurring = recurring_pairs(held=held)
    proposals: List[Overlay] = []
    for path in sorted(held):
        for text, replacement in sorted(held[path] & recurring):
            if text.encode(encoding=TEXT_ENCODING) not in targets[path]:
                continue
            overlay = Overlay(path=path, kind=KIND_REPLACE, members={FIELD_TEXT: text, FIELD_REPLACEMENT: replacement})
            if not overlay_problems(overlay=overlay):
                proposals.append(overlay)
    return proposals


def adoption_overlays(
    *, files: Sequence[ReleaseFile], classified: Sequence[Classified], index: CandidateIndex
) -> List[Overlay]:
    """§ Data flow step 6: `proposed_overlays` of the `project` paths of `classified`, each with the project's file as
    `classify` read it, `index.contents_at` its target file of `files` and that file's content."""
    by_path = {file.install_path: file for file in files}
    project = {item.install_path: item for item in classified if item.word == CLASS_PROJECT}
    return proposed_overlays(
        files={path: item.content for path, item in project.items()},
        candidates={path: index.contents_at(file=by_path[path]) for path in project},
        targets={path: by_path[path].content for path in project},
    )


def overlay_json(*, overlay: Overlay) -> str:
    """`overlay`'s lock object, its members, `path` and `kind`, as `json.dumps` writes it compact with sorted keys,
    which escapes control characters (D9)."""
    record = {**overlay.members, FIELD_PATH: overlay.path, FIELD_KIND: overlay.kind}
    return json.dumps(obj=record, sort_keys=True, separators=OVERLAY_JSON_SEPARATORS)


def overlay_lines(*, overlays: Sequence[Overlay]) -> List[str]:
    """D9's lines of `overlays`, sorted by path and then by `overlay_json`: `overlay`, a TAB, the path, a TAB and that
    JSON."""
    keyed = sorted((overlay.path, overlay_json(overlay=overlay)) for overlay in overlays)
    return [LINE_SEPARATOR.join((WORD_OVERLAY, path, text)) for path, text in keyed]


# --- The update settings (design D7) --------------------------------------------------------------------------------


@dataclass(frozen=True)
class SettingsWrites:
    """The update settings `adopt` records (D7): `source` when `update.source_url` is at its default, `mode` when
    `update.mode` is."""

    source: bool
    mode: bool

    def pending(self) -> bool:
        """`adopt` writes `config/framework.json`."""
        return self.source or self.mode


# --- The verb (design D1, § Data flow) ------------------------------------------------------------------------------


class AdoptCommand(NewLockCommand):
    """`adopt --release TAG [--source SOURCE]` on an update branch of a clean tree (issue #169 D1, § Data flow): the
    project's framework files recorded in the lock of the release, its update settings recorded, and no framework file
    changed."""

    verb = "adopt"
    summary = (
        "in a clean update worktree, record the framework files of this project, which holds no lock, in the lock of a "
        "release, changing no framework file"
    )

    def run(self) -> Outcome:
        """D1's refusals in their order, then § Data flow: the groups, the target, the candidates, the index, the
        classification, the proposed overlays, the lock, the settings and the lock files written, then the class lines
        and the overlay lines."""
        tag = self.checked_tag(tag=self.arguments.release)
        self.refuse_lock()
        trees = self.checked_trees()
        self.refuse_old_settings()
        source = self.framework_source()
        project_git = self.checked_project_git()
        checked_update_tree(project_git=project_git, release=tag, texts=ADOPT_TREE_TEXTS)
        cache = self.release_cache(project_git=project_git, tag=tag, source=source)
        layout = read_layout(cache=cache, tag=tag)
        groups = chosen_groups(root=self.root, cache=cache, tag=tag, layout=layout, trees=trees)
        target = read_target(cache=cache, tag=tag, trees=trees, groups=groups)
        candidates = adoption_candidates(cache=cache, root=self.root, tag=tag, trees=trees)
        rewrites = [file.rewrite for file in target.files]
        index = CandidateIndex.read(cache=cache, candidates=candidates, rewrites=rewrites)
        logger.debug("adopt: %d candidate versions, %d distinct files read", len(candidates), len(index.blobs))
        classified = sorted(
            (classify(root=self.root, file=file, index=index) for file in target.files),
            key=lambda item: item.install_path,
        )
        proposals = adoption_overlays(files=target.files, classified=classified, index=index)
        writes = lock_writes(lock=adopted_lock(tag=tag, groups=groups, classified=classified))
        self.write_adoption(source=source, settings=self.settings_writes(), writes=writes)
        self.emit_lines(lines=[*(item.line() for item in classified), *overlay_lines(overlays=proposals)])
        return Outcome.SUCCESS

    def refuse_old_settings(self) -> None:
        """D1 step 4: `framework_settings.refuse_beside_old_files`, its `SettingsError` raised again as a
        `RefusedError` with its message; it starts no process."""
        try:
            framework_settings.refuse_beside_old_files(root=self.root)
        except framework_settings.SettingsError as error:
            raise RefusedError(message=error.message) from None

    def settings_writes(self) -> SettingsWrites:
        """Which update settings are unset (D7): `read_settings` of the `update` namespace, a key whose origin is
        `ORIGIN_DEFAULT` unset; a `SettingsError` is raised again as an `InstallerError`."""
        try:
            settings = framework_settings.read_settings(
                root=self.root, namespaces=(framework_settings.NAMESPACE_UPDATE,)
            )
        except framework_settings.SettingsError as error:
            raise InstallerError(message=error.message, details=error.details) from None
        default = framework_settings.ORIGIN_DEFAULT
        return SettingsWrites(
            source=settings.origin(key=framework_settings.KEY_UPDATE_SOURCE_URL) == default,
            mode=settings.origin(key=framework_settings.KEY_UPDATE_MODE) == default,
        )

    def write_adoption(self, *, source: str, settings: SettingsWrites, writes: Sequence[PendingWrite]) -> None:
        """§ Data flow steps 7 and 8: every path written judged by `target_on_disk` first, then the source, the mode
        and `writes`, the lock files in their order, through one `FileWriter`. A failure after the first write is a
        `WriteError` naming `config/framework.json`, which `set_value` writes outside the writer, and each lock file
        written (D7 "Errors")."""
        settings_paths = [framework_settings.PROJECT_RELATIVE] if settings.pending() else []
        for path in (*settings_paths, *(pending.path for pending in writes)):
            target_on_disk(root=self.root, path=path)
        writer = FileWriter(root=self.root)
        recorded = False
        try:
            if settings.source:
                self.record_source(source=source)
                recorded = True
            if settings.mode:
                self.record_mode()
                recorded = True
            for pending in writes:
                writer.write(path=pending.path, data=pending.data, executable=pending.executable)
        except InstallerError as error:
            written = [*(settings_paths if recorded else []), *writer.written]
            if not written:
                raise
            raise WriteError(message=MESSAGE_WRITTEN_BEFORE.format(reason=error.message), details=written) from error

    def record_source(self, *, source: str) -> None:
        """`update.source_url` (D7): a `source` that is an existing directory through `record_source`, which writes its
        `origin` URL without the user information and prints `SOURCE_RECORDED_LINE`; any other `source`, a URL
        `url_refusals` accepted, through `set_value`, and that line printed here. Neither names the URL."""
        try:
            if Path(source).is_dir():
                framework_update_check.record_source(root=self.root, framework=Path(source))
                return
            framework_settings.set_value(root=self.root, key=framework_settings.KEY_UPDATE_SOURCE_URL, text=source)
        except (framework_settings.SettingsError, framework_update_check.UpdateCheckError) as error:
            raise InstallerError(message=error.message, details=error.details) from None
        self.emit(line=framework_update_check.SOURCE_RECORDED_LINE)

    def record_mode(self) -> None:
        """`update.mode` `ask` through `set_value`, then `MODE_RECORDED_LINE` (D7)."""
        try:
            framework_settings.set_value(
                root=self.root, key=framework_settings.KEY_UPDATE_MODE, text=framework_settings.UPDATE_MODE_ASK
            )
        except framework_settings.SettingsError as error:
            raise InstallerError(message=error.message, details=error.details) from None
        self.emit(line=MODE_RECORDED_LINE)
