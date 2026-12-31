"""The installer engine's verify reports (issue #168, design § Data flow ``verify --offline`` and ``verify``, D10,
D11; AC-6.1, AC-6.3, AC-6.4; issue #171, design D7, AC-4.1): ``VerifyReport``, ``check_offline``, ``check_release``
and ``check_history``.

A ``VerifyReport`` names paths, each by one word, ordered by path and at most once per path:

* ``missing`` and ``differs``: a locked file that is missing or differs from its recorded digest, and that the lock
  does not list as left to the update run's merge;
* ``left to merge``: such a file that the lock lists in ``left_to_merge`` (AC-6.1);
* ``release differs``: a lock entry whose source path or recorded digest is not the release's (AC-6.4);
* ``unheld rollback``: the release tag the previous commit's lock records, when the lock's tag orders before it and
  the lock does not hold it (#171 D7, AC-4.1). This entry's ``path`` holds that tag, not a path.

Its ``drift`` is true exactly when an entry's word is ``missing``, ``differs``, ``release differs`` or
``unheld rollback`` (``DRIFT_WORDS``): D10's drift status. A ``left to merge`` entry alone is not drift (AC-6.1). Its
``lines()`` are the word, a TAB and the path, one per entry, as ``plan`` prints its lines (§ Data flow ``plan`` step
4); a path and the words ``left to merge`` and ``unheld rollback`` can hold a space, so the TAB is what separates them.

``check_offline`` is the report of ``verify --offline`` (§ Data flow, step 2). It takes ``Project.state_of`` of each
install path the lock records, which reads each CR LF as LF (D11), so a file that matches its digest except for CRLF
line endings is ``same`` and is not named (AC-6.3). A file at a path the lock does not record is never read.

``check_release`` is the release half of ``verify``. It compares each lock entry with the ``ReleaseFile`` of its install
path, which the caller read with ``release.read_release`` for the lock's tag, the present trees and the lock's groups,
and names it ``release differs`` when its source path is not that file's ``source_path`` or its recorded digest is not
``checksums.digest`` of that file's ``content``, whether or not ``left_to_merge`` lists it. A lock entry that no
``ReleaseFile`` matches is named ``release differs`` too: the lock records a file the release does not install, which
is a mismatch with the release. A release file the lock does not record is not named, since AC-6.4 checks the lock's
entries.

Each check passes over the lock entries whose class (``Lock.class_of``) it skips (issue #170, D11, UB-6):
``check_offline`` skips a ``merged``, ``seeded`` or ``project`` path, and ``check_release`` a ``project`` path. A
structured file is never a ``files`` key, so neither check names it. A lock that records no class gives each path
``managed``, which neither check skips, so such a lock is checked as before.

``check_history`` is the history half of ``verify`` (#171 D7). ``previous`` is the release tag the lock of the previous
commit (``HEAD^1``) records, as ``VerifyCommand.previous_release`` reads it, or None when there is none to compare. It
names ``unheld rollback`` with ``previous`` as the entry's path exactly when the lock's ``release_tag`` orders before
``previous`` by ``framework_update_check.release_tag_key`` and ``previous`` is not in ``lock.holds``, compared as exact
text; a ``previous`` of None names nothing. It orders the two tags by ``lock.release_key``, the key of the hold order,
so a tag it compares that the check's guarded reading (``framework_update_check.is_release_tag``) refuses raises
``InstallerError``, as a lock whose tag is no release tag is an error of the lock.

No check starts a process or opens a socket (AC-6.2): ``check_offline`` reads the project's files through
``Project``, and ``check_release`` and ``check_history`` compare values they are given. Standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Collection, Dict, FrozenSet, List, NamedTuple, Optional, Tuple

from framework_installer import checksums
from framework_installer.lock import Lock, release_key
from framework_installer.ownership import CLASS_MERGED, CLASS_PROJECT, CLASS_SEEDED
from framework_installer.project import STATE_DIFFERS, STATE_MISSING, STATE_SAME, Project
from framework_installer.release import ReleaseFile

# --- The report's words (design § Data flow, `verify --offline` and `verify`; #171 D7) ------------------------------
WORD_MISSING = STATE_MISSING
WORD_DIFFERS = STATE_DIFFERS
WORD_LEFT_TO_MERGE = "left to merge"
WORD_RELEASE_DIFFERS = "release differs"
#: The lock moved back to an older release than the previous commit's lock, and does not hold that one (#171 D7).
WORD_UNHELD_ROLLBACK = "unheld rollback"
#: The words that are drift (D10's drift status); `left to merge` is not (AC-6.1).
DRIFT_WORDS: FrozenSet[str] = frozenset({WORD_MISSING, WORD_DIFFERS, WORD_RELEASE_DIFFERS, WORD_UNHELD_ROLLBACK})
#: What separates a line's word from its path, as in `plan`'s lines.
LINE_SEPARATOR = "\t"

# --- The classes each check skips (issue #170, D11, UB-6) -----------------------------------------------------------
#: The classes of the paths `check_offline` does not check: the project may change them.
OFFLINE_SKIPPED_CLASSES: FrozenSet[str] = frozenset({CLASS_MERGED, CLASS_SEEDED, CLASS_PROJECT})
#: The classes of the paths `check_release` does not check: the project's own, whatever the lock records for them.
RELEASE_SKIPPED_CLASSES: FrozenSet[str] = frozenset({CLASS_PROJECT})


# --- The report -----------------------------------------------------------------------------------------------------


class ReportEntry(NamedTuple):
    """One path a report names, and the word it names it by."""

    word: str
    path: str


@dataclass(frozen=True)
class VerifyReport:
    """One verify report: `entries`, the paths it names with their words, ordered by path, one per path."""

    entries: Tuple[ReportEntry, ...]

    @property
    def drift(self) -> bool:
        """An entry's word is `missing`, `differs`, `release differs` or `unheld rollback` (`DRIFT_WORDS`)."""
        return any(entry.word in DRIFT_WORDS for entry in self.entries)

    def lines(self) -> List[str]:
        """One line per entry, in the order of `entries`: the word, a TAB and the path, with no line feed."""
        return [f"{entry.word}{LINE_SEPARATOR}{entry.path}" for entry in self.entries]


# --- The paths a check checks (issue #170, D11) ---------------------------------------------------------------------


def checked_paths(*, lock: Lock, skipped: FrozenSet[str]) -> List[str]:
    """The install paths of `lock.files`, sorted, but each whose `lock.class_of` is one of `skipped` (D11)."""
    return [path for path in sorted(lock.files) if lock.class_of(path=path) not in skipped]


# --- verify --offline (AC-6.1, AC-6.3) ------------------------------------------------------------------------------


def offline_word(*, state: str, listed: bool) -> str:
    """The word of a locked path that is `missing` or `differs`: `left to merge` when the lock lists it, else its
    state."""
    return WORD_LEFT_TO_MERGE if listed else state


def check_offline(*, lock: Lock, project: Project) -> VerifyReport:
    """The report of `verify --offline`: each install path of `lock.files` whose class is not `merged`, `seeded` or
    `project` (D11) and whose `project.state_of` is not `same`, named `left to merge` when `lock.left_to_merge` lists
    it and by its state, `missing` or `differs`, otherwise."""
    listed: Collection[str] = frozenset(lock.left_to_merge)
    entries: List[ReportEntry] = []
    for path in checked_paths(lock=lock, skipped=OFFLINE_SKIPPED_CLASSES):
        state = project.state_of(path=path, digest=lock.digests[path])
        if state != STATE_SAME:
            entries.append(ReportEntry(word=offline_word(state=state, listed=path in listed), path=path))
    return VerifyReport(entries=tuple(entries))


# --- verify, the release half (AC-6.4) ------------------------------------------------------------------------------


def entry_matches(*, lock: Lock, path: str, release_file: ReleaseFile) -> bool:
    """The lock entry of `path` records `release_file`'s source path and the digest of its content."""
    if lock.files[path] != release_file.source_path:
        return False
    return lock.digests[path] == checksums.digest(data=release_file.content)


def check_release(*, lock: Lock, release_files: Collection[ReleaseFile]) -> VerifyReport:
    """The release half of `verify`: each lock entry not of the class `project` (D11) whose install path no
    `ReleaseFile` of `release_files` has, or whose source path or recorded digest is not its `ReleaseFile`'s, named
    `release differs`, listed or not."""
    by_install_path: Dict[str, ReleaseFile] = {file.install_path: file for file in release_files}
    entries: List[ReportEntry] = []
    for path in checked_paths(lock=lock, skipped=RELEASE_SKIPPED_CLASSES):
        release_file = by_install_path.get(path)
        if release_file is None or not entry_matches(lock=lock, path=path, release_file=release_file):
            entries.append(ReportEntry(word=WORD_RELEASE_DIFFERS, path=path))
    return VerifyReport(entries=tuple(entries))


# --- verify, the history half (#171 D7, AC-4.1) ---------------------------------------------------------------------


def check_history(*, lock: Lock, previous: Optional[str]) -> VerifyReport:
    """The history half of `verify`: `unheld rollback` with `previous` as its path when `lock.release_tag` orders
    before `previous` by `release_tag_key` and `lock.holds` does not hold `previous` as exact text; nothing otherwise,
    and nothing when `previous` is None (#171 D7 "Nothing to compare")."""
    if previous is None or previous in lock.holds:
        return VerifyReport(entries=())
    if release_key(tag=lock.release_tag) >= release_key(tag=previous):
        return VerifyReport(entries=())
    return VerifyReport(entries=(ReportEntry(word=WORD_UNHELD_ROLLBACK, path=previous),))
