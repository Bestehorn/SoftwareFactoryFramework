"""The installer engine's verbs (issue #168, design § Components, § Data flow, D2, D8, D10, D11 and D12): ``Command``
and its kinds ``InstallCommand``, ``PlanCommand``, ``ApplyCommand``, ``RollbackCommand``, ``VerifyCommand`` and
``StatusCommand``.

A ``Command`` is one verb run from the project root, the current directory (§ Data flow, "The root"). ``run`` prints
the verb's result lines through ``sys.stdout.write``, looked up at each write, and returns an ``Outcome``, ``SUCCESS``
or ``DRIFT``; a refusal or a failure raises an ``errors.InstallerError``, which ``outcome_of`` reads as ``REFUSED``,
``NO_LOCK`` or ``ERROR`` for that verb (D10): a verb's ``refusals`` are the error kinds it reports as refused, and a
``NoLockError`` it does not list there is ``NO_LOCK``. ``cli`` maps each ``Outcome`` to its exit status. Every verb
inherits ``checked_project_git``, the project's top level: the current directory must be the directory
``rev-parse --show-toplevel`` names (#171 D4 step 3).

``ReleaseCommand`` is a verb that reads a release from the bare cache (``install``, ``verify``, and ``plan`` and
``apply`` with it). It holds D8's steps, which its kinds run in D8's "Order": the tag's form (``checked_tag``), the
source (``framework_source``: ``--source``, else ``update.source_url`` through ``framework_settings.read_settings``,
else the refusal "no framework source", judged by ``git.FrameworkSource.of`` before any git process), the project's
top level (``checked_project_git``), then the cache (``release_cache``: ``git.CacheGit.ensure``, the source's own
cache in the git common directory, and ``ensure_release``). ``naming_written`` turns a failure after the first write
into an ``errors.WriteError`` whose ``details`` are the paths written (AC-5.5).

``checked_update_tree`` is D2's branch and the clean tree, the checks ``apply`` and ``rollback`` share (#171 D4 step
6): a branch ``project.BranchRule`` refuses for the release, a detached HEAD among them, then an entry of
``status --porcelain --untracked-files=normal``, each refused with the calling verb's own reason (``TreeTexts``:
``APPLY_TREE_TEXTS``, ``ROLLBACK_TREE_TEXTS``).

* ``install`` (§ Data flow ``install``): refuses a tag that is not a release tag, an existing
  ``config/framework-lock.json``, a project with no client tree and an empty group name, all before any git process,
  then a source ``url_refusals`` refuses, a current directory that is not the top level and a tag that names no
  release. It reads the target with ``release.read_release`` for the present trees and the ``--group`` names, and
  checks every path it would write with ``paths.target_on_disk`` before the first write. With ``--plan-only`` it
  prints ``write`` or ``overwrite`` (a file is there), a TAB and the path, for each framework file, each marker and
  both lock files in write order, and writes nothing. Otherwise it writes each framework file through
  ``project.FileWriter``, then the marker of each present tree (``<commit> <UTC date YYYY-MM-DD> <tag>`` and LF, the
  marker ``framework_update_check.installed_tag`` reads, UB-2; ``<commit>`` is ``release_commit``'s, the tag's commit
  that ``git.IsolatedGit.resolve_commit`` reads in the cache), then ``lock.render_lock``'s files, the checksum file
  first and the lock JSON last. It prints nothing more.
* ``plan`` (§ Data flow ``plan``; AC-4.1 to AC-4.8): ``UpdateCommand``'s steps in D8's "Order": a tag that is not a
  release tag is refused, naming it, before any git process; then ``lock.read_lock`` (no lock is refused, AC-4.4);
  then a tag that orders before the lock's by ``framework_update_check.release_tag_key`` is refused, naming both
  (AC-4.3; an equal tag is planned); then the present trees, the source, the top level and the cache, which refuses a
  tag that names no release (AC-4.2). It reads the target with ``release.read_release`` for the present trees and the
  lock's groups, gives each locked path its state against its recorded digest and each target path the lock does not
  record its state against the target's, and prints ``planning.make_plan``'s entries, one line each: the category, a
  TAB and the path. It writes nothing outside the bare cache (AC-4.7). With ``--rollback`` (issue #171, design D5;
  AC-3.2, AC-3.4) the order check is the other way: a tag that does not order before the lock's, the lock's own
  included, is refused, naming both, before any git process; after the plan's entries ``plan`` prints one more line,
  ``hold`` (``WORD_HOLD``), a TAB and the lock's release tag. Without ``--rollback`` the order check is #168's
  (UB-4).
* ``apply`` (§ Data flow ``apply``; AC-5.1 to AC-5.5): ``plan``'s steps, with D2's branch (``project.BranchRule``; a
  detached HEAD is refused) and an empty ``status --porcelain --untracked-files=normal`` checked after the top level
  and before the cache (``checked_update_tree`` with ``apply``'s reasons), so a refusal writes nothing. Every path it
  would delete or write is judged by
  ``paths.target_on_disk`` before the first change; then it deletes the ``remove`` paths, writes the ``replace`` and
  ``add`` paths with the target's content, leaves each ``changed since install`` path as it is, and writes
  ``lock.render_lock``'s files for the target, the checksum file first and the lock JSON last: the target's files and
  digests, the lock's groups, ``left_to_merge`` the target paths the plan names ``changed since install`` (AC-5.2),
  and the holds ``lock.held_after`` keeps of the lock's holds against the target, those newer than it (#171 D5, D6;
  AC-5.2); with ``--rollback`` the lock's release tag is one of those holds, so the lock holds it (AC-3.2).
  It writes no marker, commits nothing and changes no ref and no index of the project (AC-5.4); a failure after its
  first write is a ``WriteError`` naming the paths written (AC-5.5). It prints nothing.
* ``rollback --merge COMMIT`` (issue #171, design D4; AC-3.1, AC-3.3, UB-3), ``refusals`` ``RefusedError`` and
  ``NoLockError``, so a project without a lock is refused. In D4's order: a ``COMMIT`` that is not lower-case
  hexadecimal digits (``MERGE_ID_RE``) is refused, naming it, then ``lock.read_lock``, both before any git process;
  then the top level; then ``git.IsolatedGit.resolve_commit`` gives the merge ``M`` and ``HEAD`` ``H`` in full, and
  a ``COMMIT`` that names no commit, has no second parent or is not contained in ``H`` (``is_ancestor``) is refused.
  One ``read_objects`` reads ``M``'s lock JSON and ``M^1``'s two lock files; ``M^1``'s is parsed by
  ``lock.lock_from_bytes`` (one it refuses, or that has no checksum file, is an error), and ``M``'s ``release_tag`` by
  the check's guarded reading (``recorded_release``). A missing lock, no release tag or one that does not order after
  ``M^1``'s is refused as no update merge, and a tag other than the working tree's lock's is refused, naming both.
  Then ``checked_update_tree`` for ``M^1``'s release with ``rollback``'s reasons. Then ``revert --no-commit
  --no-rerere-autoupdate -m 1 M``; an unmerged path other than the two lock files is refused, naming each by
  ``repr``; the lock files of ``M^1``'s lock holding ``lock.held_after`` of ``H``'s holds, ``M^1``'s and ``M``'s tag
  against ``M^1``'s tag are written whole through ``project.FileWriter`` (each judged by ``paths.target_on_disk``
  before the revert), added in one ``git add``, and committed with the project's hooks, subject ``Roll back framework
  release <tag>``, body ``This reverts commit <M>, reversing changes made to <M^1>.`` and ``The lock holds <tag>.``.
  A failure from the revert to the commit runs ``reset --hard --quiet <H> --`` before it propagates; when that fails
  too, the reasons name both failures and that command, ``H`` in full. It prints ``rolled back <tag> on <branch> at
  <commit>``, the new ``HEAD`` in full, and pushes, fetches and moves no tag (UB-3).
* ``verify`` (§ Data flow ``verify --offline``, ``verify``): ``lock.read_lock``, then ``verifying.check_offline``'s
  report; without ``--offline`` two reports follow it: the history report of ``verifying.check_history`` against
  ``VerifyCommand.previous_release`` (issue #171, design D7; AC-4.1), then the release report of
  ``verifying.check_release`` against the lock's release for the present trees and the lock's groups. The reports
  print one after the other and are never merged, since a path can be in two; the history line, ``unheld rollback``,
  a TAB and the release tag of ``HEAD^1``'s lock, prints before the release half, so it shows when that half then
  fails. Any report's drift is the verb's. ``previous_release`` is one ``git.IsolatedGit.read_objects`` of the
  project's own git in the root, ``HEAD^1:config/framework-lock.json`` (``PREVIOUS_LOCK_OBJECT``) on the standard
  input of ``cat-file --batch``, with no ``--git-dir=``: it fetches nothing and reads neither the bare cache nor the
  framework source (AC-4.3). A ``HEAD`` with no first parent, a ``HEAD^1`` with no lock and a lock whose
  ``release_tag`` the check's guarded reading refuses (``recorded_release``) give None, and the history report names
  nothing (AC-4.2). ``verify --offline`` never calls it, so it still starts no process (UB-6).
* ``status`` (§ Data flow ``status``, AC-7.2): reads ``config/framework-lock.json`` and no other file, through
  ``lock.read_lock_listing``, and prints the release tag, then each install path of ``files``, sorted. ``read_lock``
  itself is not called, because it opens the checksum file too.

Standard library only. ``framework_settings`` and ``framework_update_check`` are the sibling scripts beside the
package, imported by name (design D9).
"""

from __future__ import annotations

import abc
import argparse
import contextlib
import enum
import json
import re
import sys
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import ClassVar, Collection, Dict, FrozenSet, Iterator, List, Optional, Sequence, Set, Tuple, Type

import framework_settings
import framework_update_check

from framework_installer.checksums import digest
from framework_installer.errors import (
    GitCallError,
    InstallerError,
    NoLockError,
    RefusedError,
    ReleaseError,
    WriteError,
)
from framework_installer.git import (
    FIRST_PARENT,
    HEAD_REVISION,
    MESSAGE_NOT_RELEASE_TAG,
    OBJECT_SEPARATOR,
    PEEL_TO_COMMIT,
    REV_PARSE_NO_COMMIT,
    REV_PARSE_VERIFY,
    SECOND_PARENT,
    CacheGit,
    FrameworkSource,
    IsolatedGit,
    ProjectGit,
    restore_arguments,
    step_name,
    tag_commit,
)
from framework_installer.layout import TREE_DIRS
from framework_installer.lock import (
    CHECKSUM_PATH,
    FIELD_RELEASE_TAG,
    LOCK_PATH,
    Lock,
    held_after,
    lock_from_bytes,
    read_lock,
    read_lock_listing,
    render_lock,
)
from framework_installer.paths import target_on_disk
from framework_installer.planning import Category, Plan, make_plan
from framework_installer.project import BRANCH_PREFIX, BranchRule, FileWriter, Project
from framework_installer.release import ReleaseFile, read_release
from framework_installer.verifying import LINE_SEPARATOR, VerifyReport, check_history, check_offline, check_release

# --- The lines (design § Data flow; § Operability, "Logs") ----------------------------------------------------------
LINE_END = "\n"
WORD_WRITE = "write"
WORD_OVERWRITE = "overwrite"
#: The word of the line `plan --rollback` prints after the plan: the lock's release tag is held (#171 D5, AC-3.2).
WORD_HOLD = "hold"

# --- The markers (requirements Glossary "Marker"; UB-2; `prompts/update.txt` `## Task` step 7) -----------------------
MARKER_LINE = "{commit} {date} {tag}" + LINE_END
TEXT_ENCODING = "utf-8"

# --- The refusals and errors (they name the tag, the path or the step, never the source) ----------------------------
MESSAGE_LOCK_EXISTS = f"the project holds a lock: {LOCK_PATH} exists; a project with a lock updates with plan and apply"
MESSAGE_NO_TREE = "no client tree is present: neither {trees} exists at the project root"
MESSAGE_EMPTY_GROUP = "a --group name is empty"
MESSAGE_NOT_TOP_LEVEL = "the current directory is not the project's top level {top_level}: run the engine from there"
MESSAGE_SOURCE_NOT_TEXT = f"{framework_settings.KEY_UPDATE_SOURCE_URL}: must be a string"
#: A release tag `rev-parse --verify --quiet` resolves to no commit: the text `git.failure_message` gives that exit,
#: which prints no standard error.
MESSAGE_NO_COMMIT = "{step} exited {status}"
MESSAGE_WRITTEN_TWICE = "release {tag}: {path!r} is mapped by the layout onto a file the engine writes itself"
MESSAGE_WRITTEN_BEFORE = "{reason}; the paths written before it follow"
MESSAGE_LOCK_TAG = f"the lock {LOCK_PATH}: its release tag {{tag!r}} is not a release tag"
MESSAGE_OLDER_TAG = (
    "{tag} orders before the lock's release tag {locked}: an update installs the lock's release or a later one"
)
MESSAGE_NOT_OLDER_TAG = (
    "{tag} does not order before the lock's release tag {locked}: --rollback installs a release before the lock's"
)
MESSAGE_BRANCH_FORMS = (
    f"{BRANCH_PREFIX}{{tag}} or a hand-run {BRANCH_PREFIX}<YYYYMMDD> or {BRANCH_PREFIX}<YYYYMMDD>-<N>"
)
MESSAGE_WRONG_BRANCH = f"apply --release {{tag}} runs on the branch {MESSAGE_BRANCH_FORMS}, not on {{branch}}"
MESSAGE_DETACHED = f"apply --release {{tag}} runs on the branch {MESSAGE_BRANCH_FORMS}, not on a detached HEAD"
MESSAGE_NOT_CLEAN = "the working tree is not clean, so apply writes nothing: git status lists {entries}"
STATUS_ENTRY_SEPARATOR = "; "

# --- The rollback verb (issue #171, design D4): its line, its commit's message and its own reasons ------------------
#: What `rollback` prints once it has committed: the merge's release tag, the branch and the new commit in full.
LINE_ROLLED_BACK = "rolled back {tag} on {branch} at {commit}"
#: D4 "The message": the subject, and the body's two sentences, the first the one git revert writes for a merge.
ROLLBACK_SUBJECT = "Roll back framework release {tag}"
ROLLBACK_REVERTS = "This reverts commit {merge}, reversing changes made to {parent}."
ROLLBACK_HOLDS = "The lock holds {tag}."
#: D4 step 1: the `--merge` value is lower-case hexadecimal digits, so no option and no revision expression reaches git.
MERGE_ID_RE = re.compile(pattern=r"[0-9a-f]+")
#: The two lock files, the paths a revert may leave unmerged and the verb writes whole (D4 steps 7 and 8).
LOCK_FILES: Tuple[str, ...] = (LOCK_PATH, CHECKSUM_PATH)
PATH_SEPARATOR = ", "
MESSAGE_MERGE_NOT_HEX = (
    "--merge {merge!r} is refused: rollback takes a commit id of lower-case hexadecimal digits and no other revision"
)
MESSAGE_NO_SUCH_COMMIT = "--merge {merge} names no commit of this repository"
MESSAGE_NO_HEAD = "HEAD names no commit, so it contains no merge to roll back"
MESSAGE_NOT_MERGE = "{merge} is not a merge: it has no second parent, and rollback reverts an update merge"
MESSAGE_NOT_CONTAINED = "{merge} is not contained in HEAD {head}: rollback reverts a merge of the history it runs on"
MESSAGE_MERGE_NO_LOCK = f"{{merge}} is not an update merge: it holds no {LOCK_PATH}"
MESSAGE_PARENT_NO_LOCK = f"{{merge}} is not an update merge: its first parent {{parent}} holds no {LOCK_PATH}"
MESSAGE_MERGE_NO_RELEASE = f"{{merge}} is not an update merge: its {LOCK_PATH} records no release tag"
MESSAGE_NOT_UPDATE_MERGE = (
    "{merge} is not an update merge: the release it records, {tag}, does not order after its first parent's "
    "{parent_tag}"
)
MESSAGE_OTHER_RELEASE = (
    f"{{merge}} merged the release {{tag}}, but the lock {LOCK_PATH} records {{locked!r}}: rollback reverts the merge "
    "that installed the lock's own release"
)
MESSAGE_PARENT_LOCK = "the lock of {parent}, the first parent of {merge}: {reason}"
MESSAGE_PARENT_NO_CHECKSUMS = f"its checksum file {CHECKSUM_PATH} does not exist"
MESSAGE_PARENT_LOCK_TAG = "its release tag {tag!r} is not a release tag"
MESSAGE_ROLLBACK_WRONG_BRANCH = f"rollback to {{tag}} runs on the branch {MESSAGE_BRANCH_FORMS}, not on {{branch}}"
MESSAGE_ROLLBACK_DETACHED = f"rollback to {{tag}} runs on the branch {MESSAGE_BRANCH_FORMS}, not on a detached HEAD"
MESSAGE_ROLLBACK_NOT_CLEAN = "the working tree is not clean, so rollback reverts nothing: git status lists {entries}"
MESSAGE_UNMERGED = "the revert of {merge} conflicts outside the lock files, so rollback commits nothing: {paths}"
#: D4: the reason a failed restore adds after both failures, `command` the restore with `HEAD` in full.
MESSAGE_RESTORE_FAILED = (
    "the working tree holds an unfinished revert, which {command} discards once the cause named above is removed"
)
REASON_SEPARATOR = "; "

# --- verify's history read (issue #171, design D7; AC-4.2, AC-4.3) --------------------------------------------------
#: The object `VerifyCommand.previous_release` feeds `cat-file --batch`: the lock JSON of `HEAD`'s first parent.
PREVIOUS_LOCK_OBJECT = f"{HEAD_REVISION}{FIRST_PARENT}{OBJECT_SEPARATOR}{LOCK_PATH}"


# --- Outcomes (design D10) ------------------------------------------------------------------------------------------


class Outcome(enum.Enum):
    """How a verb ended: `SUCCESS` or `DRIFT` from `Command.run`, `REFUSED`, `NO_LOCK` or `ERROR` from
    `Command.outcome_of`; `cli` maps each to its exit status (D10)."""

    SUCCESS = "success"
    DRIFT = "drift"
    NO_LOCK = "no lock"
    REFUSED = "refused"
    ERROR = "error"


# --- Writing --------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class PendingWrite:
    """One file a verb writes: its install path below the root, its bytes and whether it is executable (D12)."""

    path: str
    data: bytes
    executable: bool


@contextlib.contextmanager
def naming_written(*, writer: FileWriter) -> Iterator[FileWriter]:
    """`writer` for one block of writes: an `InstallerError` raised after its first write is raised again as a
    `WriteError` whose `details` are the paths `writer` wrote (§ Data flow ``apply`` step 4; AC-5.5); one raised
    before it propagates as it is."""
    try:
        yield writer
    except InstallerError as error:
        if not writer.written:
            raise
        raise WriteError(message=MESSAGE_WRITTEN_BEFORE.format(reason=error.message), details=writer.written) from error


def write_all(*, root: Path, writes: Sequence[PendingWrite]) -> None:
    """Each of `writes` in order through one `FileWriter` below `root`, inside `naming_written`."""
    writer = FileWriter(root=root)
    with naming_written(writer=writer):
        for pending in writes:
            writer.write(path=pending.path, data=pending.data, executable=pending.executable)


def planned_lines(*, root: Path, writes: Sequence[PendingWrite]) -> List[str]:
    """`write` or `overwrite` (a file is at the path already), a TAB and the path, for each of `writes` in order; each
    target judged by `target_on_disk` first, so a link refuses here, before any write."""
    lines: List[str] = []
    for pending in writes:
        word = WORD_OVERWRITE if target_on_disk(root=root, path=pending.path).is_file() else WORD_WRITE
        lines.append(f"{word}{LINE_SEPARATOR}{pending.path}")
    return lines


def checked_writes(*, tag: str, writes: Sequence[PendingWrite]) -> List[PendingWrite]:
    """`writes`, refused with a `ReleaseError` when two of them name one path, compared without case: a layout row
    that maps a framework file onto a marker or a lock file."""
    seen: Set[str] = set()
    for pending in writes:
        key = pending.path.casefold()
        if key in seen:
            raise ReleaseError(message=MESSAGE_WRITTEN_TWICE.format(tag=tag, path=pending.path))
        seen.add(key)
    return list(writes)


# --- The markers and the lock (design § Data flow ``install`` step 4) -----------------------------------------------


def marker_paths(*, trees: Collection[str]) -> List[str]:
    """The marker of each tree of `trees` (`framework_update_check.MARKER_PATHS`), as install paths, in that order."""
    directories = {TREE_DIRS[tree] for tree in trees}
    return [marker.as_posix() for marker in framework_update_check.MARKER_PATHS if marker.parts[0] in directories]


def required_commit(*, git: IsolatedGit, revision: str) -> str:
    """The full commit id `IsolatedGit.resolve_commit` gives for `revision`, `rev-parse --verify --quiet`; a revision
    that resolves to no commit raises `GitCallError` too (`MESSAGE_NO_COMMIT`)."""
    commit = git.resolve_commit(revision=revision)
    if commit is None:
        step = step_name(arguments=(*REV_PARSE_VERIFY, revision))
        raise GitCallError(message=MESSAGE_NO_COMMIT.format(step=step, status=REV_PARSE_NO_COMMIT))
    return commit


def release_commit(*, cache: CacheGit, tag: str) -> str:
    """The commit the release tag `tag` names in `cache`: `required_commit` of `refs/tags/<tag>^{commit}`."""
    return required_commit(git=cache, revision=tag_commit(tag=tag))


def recorded_release(*, document: bytes) -> Optional[str]:
    """The `release_tag` of the lock JSON bytes `document` when the check's guarded reading accepts it
    (`framework_update_check.is_release_tag`), else None: bytes that do not decode or parse (a nesting `RecursionError`
    included), a document that is no object, and a member that is no release tag hold none. It reads an update merge's
    lock (#171 design D4 step 5) and the lock of `HEAD`'s first parent (D7)."""
    try:
        parsed: object = json.loads(s=document.decode(encoding=TEXT_ENCODING))
    except (ValueError, RecursionError):  # a decode error is a ValueError; nesting past the limit a RecursionError
        return None
    if not isinstance(parsed, dict):
        return None
    tag = parsed.get(FIELD_RELEASE_TAG)
    if isinstance(tag, str) and framework_update_check.is_release_tag(value=tag):
        return tag
    return None


def utc_date() -> str:
    """Today's UTC date as `YYYY-MM-DD`, the marker's second field."""
    return datetime.now(tz=timezone.utc).date().isoformat()


def release_lock(
    *,
    tag: str,
    groups: Collection[str],
    files: Sequence[ReleaseFile],
    left_to_merge: Collection[str] = (),
    holds: Collection[str] = (),
) -> Lock:
    """The lock of the release `tag` with `groups` whose framework files are `files`, each with the digest of its
    installed content, `left_to_merge` the paths left to the update run's merge: none after an install (AC-2.1),
    the target paths named `changed since install` after `apply` (AC-5.2), and `holds` the release tags it holds: none
    after an install, `UpdatePlan.new_lock`'s after `apply` (#171 D5, D6)."""
    return Lock(
        release_tag=tag,
        groups=tuple(sorted(groups)),
        files={file.install_path: file.source_path for file in files},
        digests={file.install_path: digest(data=file.content) for file in files},
        left_to_merge=tuple(sorted(left_to_merge)),
        holds=tuple(holds),
    )


def install_writes(
    *, cache: CacheGit, tag: str, trees: Collection[str], groups: Collection[str], files: Sequence[ReleaseFile]
) -> List[PendingWrite]:
    """What an install writes, in write order: each framework file of `files`, the marker of each of `trees`, then
    the checksum file and the lock JSON last (§ Data flow ``install`` step 4)."""
    marker = MARKER_LINE.format(commit=release_commit(cache=cache, tag=tag), date=utc_date(), tag=tag)
    writes = [PendingWrite(path=file.install_path, data=file.content, executable=file.executable) for file in files]
    marker_data = marker.encode(encoding=TEXT_ENCODING)
    writes.extend(PendingWrite(path=path, data=marker_data, executable=False) for path in marker_paths(trees=trees))
    writes.extend(lock_writes(lock=release_lock(tag=tag, groups=groups, files=files)))
    return checked_writes(tag=tag, writes=writes)


def lock_writes(*, lock: Lock) -> List[PendingWrite]:
    """`lock.render_lock`'s two files of `lock` in write order: the checksum file first, the lock JSON last."""
    return [PendingWrite(path=path, data=data, executable=False) for path, data in render_lock(lock=lock).items()]


# --- The update (design § Data flow ``plan`` and ``apply``) ---------------------------------------------------------

#: The categories whose paths `apply` writes with the target's content (§ Data flow ``apply`` step 2).
WRITTEN_CATEGORIES: FrozenSet[Category] = frozenset({Category.REPLACE, Category.ADD})


@dataclass(frozen=True)
class UpdatePlan:
    """An update to the release `tag` of the project whose lock is `lock`: the target's framework files `target`
    (`release.read_release` for the present trees and the lock's groups), `make_plan`'s `plan` from the lock to
    them, and whether it is a rollback (`--rollback`, #171 D5), which holds the lock's release tag."""

    tag: str
    lock: Lock
    target: Tuple[ReleaseFile, ...]
    plan: Plan
    rollback: bool

    def paths(self, *, categories: Collection[Category]) -> List[str]:
        """The paths the plan names with one of `categories`, in print order."""
        return [entry.path for entry in self.plan.entries if entry.category in categories]

    def lines(self) -> List[str]:
        """What `plan` prints: one line per path the plan names, the category, a TAB and the path, in print order;
        for a rollback one more line last, `hold`, a TAB and the lock's release tag (#171 D5, AC-3.2)."""
        lines = [f"{entry.category.value}{LINE_SEPARATOR}{entry.path}" for entry in self.plan.entries]
        if self.rollback:
            lines.append(f"{WORD_HOLD}{LINE_SEPARATOR}{self.lock.release_tag}")
        return lines

    def new_holds(self) -> Tuple[str, ...]:
        """The holds of the lock `apply` writes: `held_after` of the lock's holds, and for a rollback of the lock's
        release tag too, against the target `tag`, the tags newer than it (#171 D5, D6; AC-3.2, AC-5.2)."""
        holds = [*self.lock.holds, self.lock.release_tag] if self.rollback else list(self.lock.holds)
        return held_after(holds=holds, release=self.tag)

    def new_lock(self) -> Lock:
        """The lock `apply` writes: every target file with its target digest, the lock's groups, the target paths the
        plan names `changed since install` left to the merge (AC-5.2), a changed path the target drops not recorded,
        and `new_holds`."""
        targets = {file.install_path for file in self.target}
        changed = self.paths(categories=(Category.CHANGED_SINCE_INSTALL,))
        return release_lock(
            tag=self.tag,
            groups=self.lock.groups,
            files=self.target,
            left_to_merge=[path for path in changed if path in targets],
            holds=self.new_holds(),
        )

    def writes(self) -> List[PendingWrite]:
        """What `apply` writes, in write order: each `replace` and `add` path with the target's content, then the
        checksum file and the lock JSON last (§ Data flow ``apply`` steps 2 and 3); no marker."""
        files = {file.install_path: file for file in self.target}
        writes = [
            PendingWrite(path=path, data=files[path].content, executable=files[path].executable)
            for path in self.paths(categories=WRITTEN_CATEGORIES)
        ]
        writes.extend(lock_writes(lock=self.new_lock()))
        return checked_writes(tag=self.tag, writes=writes)


def path_states(*, project: Project, lock: Lock, target: Sequence[ReleaseFile]) -> Dict[str, str]:
    """The state `make_plan` reads for each path (§ Data flow ``plan`` step 3): a locked path's against its recorded
    digest, and a target path the lock does not record against the target's digest, of which `make_plan` reads only
    whether a file is there."""
    states = {path: project.state_of(path=path, digest=lock.digests[path]) for path in lock.files}
    for file in target:
        if file.install_path not in states:
            states[file.install_path] = project.state_of(path=file.install_path, digest=digest(data=file.content))
    return states


def apply_changes(*, root: Path, deletes: Sequence[str], writes: Sequence[PendingWrite]) -> None:
    """Every target of `deletes` and `writes` judged by `target_on_disk` first, so a link refuses before any change;
    then each of `deletes` removed and each of `writes` written in order, through one `FileWriter` inside
    `naming_written` (§ Data flow ``apply`` steps 2 to 4)."""
    for path in (*deletes, *(pending.path for pending in writes)):
        target_on_disk(root=root, path=path)
    writer = FileWriter(root=root)
    with naming_written(writer=writer):
        for path in deletes:
            writer.delete(path=path)
        for pending in writes:
            writer.write(path=pending.path, data=pending.data, executable=pending.executable)


# --- The branch and the clean tree (design D2, AC-5.3; #171 D4 step 6) ----------------------------------------------


@dataclass(frozen=True)
class TreeTexts:
    """A verb's reasons for the refusals of `checked_update_tree`: `wrong_branch` (formatted with `tag` and `branch`),
    `detached` (with `tag`) and `not_clean` (with `entries`)."""

    wrong_branch: str
    detached: str
    not_clean: str


APPLY_TREE_TEXTS = TreeTexts(wrong_branch=MESSAGE_WRONG_BRANCH, detached=MESSAGE_DETACHED, not_clean=MESSAGE_NOT_CLEAN)
ROLLBACK_TREE_TEXTS = TreeTexts(
    wrong_branch=MESSAGE_ROLLBACK_WRONG_BRANCH, detached=MESSAGE_ROLLBACK_DETACHED, not_clean=MESSAGE_ROLLBACK_NOT_CLEAN
)


def checked_update_tree(*, project_git: ProjectGit, release: str, texts: TreeTexts) -> str:
    """The branch `project_git` is on, refused with `texts` when D2 does not accept it for `release`, a detached HEAD
    among them, and then when `status --porcelain --untracked-files=normal` lists anything (AC-5.3): the checks
    `apply` and `rollback` share, each with its own reasons."""
    branch = project_git.branch()
    if branch is None:  # `BranchRule` accepts no detached HEAD
        raise RefusedError(message=texts.detached.format(tag=release))
    if not BranchRule(release=release).accepts(branch=branch):
        raise RefusedError(message=texts.wrong_branch.format(tag=release, branch=branch))
    entries = [line for line in project_git.status().splitlines() if line.strip()]
    if entries:
        raise RefusedError(message=texts.not_clean.format(entries=STATUS_ENTRY_SEPARATOR.join(entries)))
    return branch


# --- The rollback (#171 design D4) ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class MergeCommits:
    """D4 step 4's commits, each in full: the update merge `merge`, its first parent `parent`, and `head`, the `HEAD`
    a failure after the revert began restores."""

    merge: str
    parent: str
    head: str


@dataclass(frozen=True)
class UpdateMerge:
    """An update merge D4 step 5 accepts: its `commits`, the release tag it merged, `tag`, and its first parent's lock,
    `parent_lock`, which the rollback writes back."""

    commits: MergeCommits
    tag: str
    parent_lock: Lock

    def held_lock(self, *, holds: Collection[str]) -> Lock:
        """The first parent's lock holding `held_after` of `holds` (the working tree's), the first parent's holds and
        the merge's tag against the first parent's tag (D4 step 8)."""
        kept = held_after(holds=[*holds, *self.parent_lock.holds, self.tag], release=self.parent_lock.release_tag)
        return replace(self.parent_lock, holds=kept)  # dataclasses.replace takes the instance positionally

    def subject(self) -> str:
        """D4 "The message": `Roll back framework release <tag>`."""
        return ROLLBACK_SUBJECT.format(tag=self.tag)

    def body(self) -> str:
        """D4 "The message": git revert's sentence for a merge on one line, then `The lock holds <tag>.`."""
        reverts = ROLLBACK_REVERTS.format(merge=self.commits.merge, parent=self.commits.parent)
        return f"{reverts}{LINE_END}{ROLLBACK_HOLDS.format(tag=self.tag)}"


def parent_lock_error(*, commits: MergeCommits, reason: str) -> InstallerError:
    """The error of a first parent's lock the rollback cannot read: `reason`, naming the first parent and the merge."""
    return InstallerError(message=MESSAGE_PARENT_LOCK.format(parent=commits.parent, merge=commits.merge, reason=reason))


# --- The verbs ------------------------------------------------------------------------------------------------------


class Command(abc.ABC):
    """One verb, run from the project `root` with its parsed command-line `arguments`."""

    #: The verb's name on the command line.
    verb: ClassVar[str]
    #: The verb's one-line help.
    summary: ClassVar[str]
    #: The error kinds the verb reports as refused (D10); a `NoLockError` not listed here is `NO_LOCK`.
    refusals: ClassVar[Tuple[Type[InstallerError], ...]] = ()

    def __init__(self, *, root: Path, arguments: argparse.Namespace) -> None:
        self.root = root
        self.arguments = arguments

    @abc.abstractmethod
    def run(self) -> Outcome:
        """Run the verb: its result lines on standard output, `SUCCESS` or `DRIFT`; a refusal or a failure raises."""

    def outcome_of(self, *, error: InstallerError) -> Outcome:
        """The outcome `error` stands for in this verb (D10)."""
        if isinstance(error, self.refusals):
            return Outcome.REFUSED
        if isinstance(error, NoLockError):
            return Outcome.NO_LOCK
        return Outcome.ERROR

    def emit(self, *, line: str) -> None:
        """One result line on standard output, looked up at the write."""
        sys.stdout.write(line + LINE_END)

    def emit_lines(self, *, lines: Sequence[str]) -> None:
        for line in lines:
            self.emit(line=line)

    def checked_project_git(self) -> ProjectGit:
        """The project's git, refused when `rev-parse --show-toplevel` names a directory other than the root."""
        project_git = ProjectGit(root=self.root)
        top_level = project_git.top_level()
        if top_level.resolve() != self.root.resolve():
            raise RefusedError(message=MESSAGE_NOT_TOP_LEVEL.format(top_level=top_level))
        return project_git


class ReleaseCommand(Command):
    """A verb that reads a release from the bare cache (design D8)."""

    def checked_tag(self, *, tag: str) -> str:
        """`tag` when `release_tag_key` accepts it; any other text is refused, naming it, before any git process."""
        if framework_update_check.release_tag_key(tag=tag) is None:
            raise RefusedError(message=MESSAGE_NOT_RELEASE_TAG.format(tag=tag))
        return tag

    def framework_source(self) -> str:
        """D8 "Source": `--source`, else the resolved `update.source_url`; an empty or refused source raises
        `RefusedError` (`FrameworkSource.of`), never naming it."""
        given = self.arguments.source
        source = given if given else self.recorded_source()
        FrameworkSource.of(source=source)
        return source

    def recorded_source(self) -> str:
        """The resolved `update.source_url` of the project's settings, "" when it is not set."""
        try:
            settings = framework_settings.read_settings(
                root=self.root, namespaces=(framework_settings.NAMESPACE_UPDATE,)
            )
        except framework_settings.SettingsError as error:
            raise InstallerError(message=error.message, details=error.details) from None
        value = settings.value(key=framework_settings.KEY_UPDATE_SOURCE_URL)
        if not isinstance(value, str):
            raise InstallerError(message=MESSAGE_SOURCE_NOT_TEXT)
        return value

    def release_cache(self, *, project_git: ProjectGit, tag: str, source: str) -> CacheGit:
        """The bare cache of `source` in the project's git common directory, holding the release `tag` (D8 "Cache",
        "Fetch", "Release check"): a tag the source lacks or its `main` does not contain is refused, naming the tag."""
        cache = CacheGit.ensure(root=self.root, common_dir=project_git.common_dir(), source=source)
        cache.ensure_release(tag=tag, source=source)
        return cache


class InstallCommand(ReleaseCommand):
    """`install --release TAG [--source SOURCE] [--group NAME]... [--plan-only]` (§ Data flow ``install``)."""

    verb = "install"
    summary = "install a release into this project, which holds no lock, and write its lock"
    refusals = (RefusedError, ReleaseError, NoLockError)

    def run(self) -> Outcome:
        tag = self.checked_tag(tag=self.arguments.release)
        self.refuse_lock()
        trees = self.checked_trees()
        groups = self.chosen_groups()
        source = self.framework_source()
        cache = self.release_cache(project_git=self.checked_project_git(), tag=tag, source=source)
        files = read_release(cache=cache, tag=tag, trees=trees, groups=groups)
        writes = install_writes(cache=cache, tag=tag, trees=trees, groups=groups, files=files)
        lines = planned_lines(root=self.root, writes=writes)
        if self.arguments.plan_only:
            self.emit_lines(lines=lines)
            return Outcome.SUCCESS
        write_all(root=self.root, writes=writes)
        return Outcome.SUCCESS

    def refuse_lock(self) -> None:
        """Refuse a project that holds the lock JSON (AC-1.5); a checksum file alone is a failed install's, and is
        written again."""
        if (self.root / LOCK_PATH).exists():
            raise RefusedError(message=MESSAGE_LOCK_EXISTS)

    def checked_trees(self) -> Tuple[str, ...]:
        """The present client trees, refused when there is none (AC-1.5)."""
        trees = Project(root=self.root).present_trees()
        if not trees:
            directories = " nor ".join(f"{directory}/" for directory in TREE_DIRS.values())
            raise RefusedError(message=MESSAGE_NO_TREE.format(trees=directories))
        return trees

    def chosen_groups(self) -> Tuple[str, ...]:
        """The `--group` names, each once and sorted; an empty name, which the lock could not record, is refused."""
        groups = tuple(sorted(set(self.arguments.groups or ())))
        if any(not group for group in groups):
            raise RefusedError(message=MESSAGE_EMPTY_GROUP)
        return groups


class UpdateCommand(ReleaseCommand):
    """A verb that updates a project holding a lock to the release `--release` names (`plan`, `apply`): the steps both
    run, in D8's "Order", and the plan they share (§ Data flow ``plan``)."""

    refusals = (RefusedError, ReleaseError, NoLockError)

    def update_plan(self) -> UpdatePlan:
        """The plan from the project's lock to the release `--release` names, every refusal before the first write:
        the tag's form, the lock, the tag order and the present trees with no git process (D8 "Order"), then the
        source, the top level, `check_tree`'s project-side checks and the cache."""
        tag = self.checked_tag(tag=self.arguments.release)
        lock = read_lock(root=self.root)
        self.check_order(tag=tag, lock=lock)
        project = Project(root=self.root)
        trees = project.present_trees()
        source = self.framework_source()
        project_git = self.checked_project_git()
        self.check_tree(project_git=project_git, tag=tag)
        cache = self.release_cache(project_git=project_git, tag=tag, source=source)
        target = tuple(read_release(cache=cache, tag=tag, trees=trees, groups=lock.groups))
        states = path_states(project=project, lock=lock, target=target)
        return UpdatePlan(
            tag=tag,
            lock=lock,
            target=target,
            plan=make_plan(lock=lock, states=states, target=target),
            rollback=self.rollback(),
        )

    def rollback(self) -> bool:
        """Whether the verb was given `--rollback` (#171 D5)."""
        return bool(self.arguments.rollback)

    def check_order(self, *, tag: str, lock: Lock) -> None:
        """Refuse a `tag` that orders before the lock's release tag by `release_tag_key`, naming both; an equal tag is
        not refused (AC-4.3). With `--rollback` the order is the other way (#171 D5): a `tag` that does not order
        before the lock's release tag, the lock's own included, is refused, naming both (AC-3.4). A lock whose tag is
        no release tag is an error of the lock."""
        locked = framework_update_check.release_tag_key(tag=lock.release_tag)
        if locked is None:
            raise InstallerError(message=MESSAGE_LOCK_TAG.format(tag=lock.release_tag))
        wanted = framework_update_check.release_tag_key(tag=tag)
        if wanted is None:
            raise RefusedError(message=MESSAGE_NOT_RELEASE_TAG.format(tag=tag))
        if self.rollback():
            if wanted >= locked:
                raise RefusedError(message=MESSAGE_NOT_OLDER_TAG.format(tag=tag, locked=lock.release_tag))
            return
        if wanted < locked:
            raise RefusedError(message=MESSAGE_OLDER_TAG.format(tag=tag, locked=lock.release_tag))

    def check_tree(self, *, project_git: ProjectGit, tag: str) -> None:
        """The project-side checks after the top level and before the cache: none for `plan`."""


class PlanCommand(UpdateCommand):
    """`plan --release TAG [--source SOURCE] [--rollback]` (§ Data flow ``plan``; AC-4.1 to AC-4.8; #171 D5)."""

    verb = "plan"
    summary = "print each path an update of this project to a release replaces, adds, removes or leaves to the merge"

    def run(self) -> Outcome:
        self.emit_lines(lines=self.update_plan().lines())
        return Outcome.SUCCESS


class ApplyCommand(UpdateCommand):
    """`apply --release TAG [--source SOURCE] [--rollback]` in a clean update worktree (§ Data flow ``apply``; AC-5.1
    to AC-5.5; #171 D5)."""

    verb = "apply"
    summary = "in a clean update worktree, write the plan's files and the lock of a release, and commit nothing"

    def run(self) -> Outcome:
        update = self.update_plan()
        writes = update.writes()
        apply_changes(root=self.root, deletes=update.paths(categories=(Category.REMOVE,)), writes=writes)
        return Outcome.SUCCESS

    def check_tree(self, *, project_git: ProjectGit, tag: str) -> None:
        """Refuse a branch D2 does not accept for `tag`, a detached HEAD among them, and then a working tree whose
        `status --porcelain --untracked-files=normal` lists anything (AC-5.3): `checked_update_tree` with `apply`'s
        reasons."""
        checked_update_tree(project_git=project_git, release=tag, texts=APPLY_TREE_TEXTS)


class RollbackCommand(Command):
    """`rollback --merge COMMIT` in a clean update worktree (#171 design D4; AC-3.1, AC-3.3, UB-3): the update merge
    `COMMIT` reverted and its release held in the lock, in one commit on the branch."""

    verb = "rollback"
    summary = "in a clean update worktree, revert an update merge and hold its release in the lock, in one commit"
    refusals = (RefusedError, NoLockError)

    def run(self) -> Outcome:
        given = self.checked_merge()
        lock = read_lock(root=self.root)
        project_git = self.checked_project_git()
        commits = self.merge_commits(project_git=project_git, given=given)
        update = self.update_merge(project_git=project_git, commits=commits, lock=lock)
        branch = checked_update_tree(
            project_git=project_git, release=update.parent_lock.release_tag, texts=ROLLBACK_TREE_TEXTS
        )
        writes = lock_writes(lock=update.held_lock(holds=lock.holds))
        for pending in writes:
            target_on_disk(root=self.root, path=pending.path)
        self.revert_and_commit(project_git=project_git, update=update, writes=writes)
        commit = required_commit(git=project_git, revision=HEAD_REVISION)
        self.emit(line=LINE_ROLLED_BACK.format(tag=update.tag, branch=branch, commit=commit))
        return Outcome.SUCCESS

    def checked_merge(self) -> str:
        """D4 step 1: the `--merge` value when it is lower-case hexadecimal digits only; any other text is refused,
        naming it, before any git process."""
        given: str = self.arguments.merge
        if MERGE_ID_RE.fullmatch(string=given) is None:
            raise RefusedError(message=MESSAGE_MERGE_NOT_HEX.format(merge=given))
        return given

    def merge_commits(self, *, project_git: ProjectGit, given: str) -> MergeCommits:
        """D4 step 4: `given` and `HEAD` in full, refused when `given` names no commit, when it has no second parent
        (no merge) or when `HEAD` does not contain it (`merge-base --is-ancestor`); then the merge's first parent."""
        merge = project_git.resolve_commit(revision=f"{given}{PEEL_TO_COMMIT}")
        if merge is None:
            raise RefusedError(message=MESSAGE_NO_SUCH_COMMIT.format(merge=given))
        head = project_git.resolve_commit(revision=HEAD_REVISION)
        if head is None:
            raise RefusedError(message=MESSAGE_NO_HEAD)
        if project_git.resolve_commit(revision=f"{merge}{SECOND_PARENT}") is None:
            raise RefusedError(message=MESSAGE_NOT_MERGE.format(merge=merge))
        if not project_git.is_ancestor(ancestor=merge, descendant=head):
            raise RefusedError(message=MESSAGE_NOT_CONTAINED.format(merge=merge, head=head))
        parent = required_commit(git=project_git, revision=f"{merge}{FIRST_PARENT}")
        return MergeCommits(merge=merge, parent=parent, head=head)

    def update_merge(self, *, project_git: ProjectGit, commits: MergeCommits, lock: Lock) -> UpdateMerge:
        """D4 step 5: one `cat-file --batch` reads `M:<lock>`, `M^1:<lock>` and `M^1:<checksums>`; the first parent's
        lock is parsed by `lock_from_bytes`. Refused when either lock is missing, when the merge records no release tag
        or one that does not order after the first parent's (no update merge), or when it is not the release tag of the
        working tree's lock `lock`."""
        merge = commits.merge
        first_parent = f"{merge}{FIRST_PARENT}"
        merged, document, checksums = project_git.read_objects(
            names=[
                f"{merge}{OBJECT_SEPARATOR}{LOCK_PATH}",
                f"{first_parent}{OBJECT_SEPARATOR}{LOCK_PATH}",
                f"{first_parent}{OBJECT_SEPARATOR}{CHECKSUM_PATH}",
            ]
        )
        if merged is None:
            raise RefusedError(message=MESSAGE_MERGE_NO_LOCK.format(merge=merge))
        if document is None:
            raise RefusedError(message=MESSAGE_PARENT_NO_LOCK.format(merge=merge, parent=commits.parent))
        parent_lock = self.parent_lock(commits=commits, document=document, checksums=checksums)
        tag = recorded_release(document=merged)
        if tag is None:
            raise RefusedError(message=MESSAGE_MERGE_NO_RELEASE.format(merge=merge))
        merged_key = framework_update_check.release_tag_key(tag=tag)
        parent_key = framework_update_check.release_tag_key(tag=parent_lock.release_tag)
        if merged_key is None or parent_key is None or merged_key <= parent_key:
            raise RefusedError(
                message=MESSAGE_NOT_UPDATE_MERGE.format(merge=merge, tag=tag, parent_tag=parent_lock.release_tag)
            )
        if tag != lock.release_tag:
            raise RefusedError(message=MESSAGE_OTHER_RELEASE.format(merge=merge, tag=tag, locked=lock.release_tag))
        return UpdateMerge(commits=commits, tag=tag, parent_lock=parent_lock)

    def parent_lock(self, *, commits: MergeCommits, document: bytes, checksums: Optional[bytes]) -> Lock:
        """The first parent's `Lock` by `lock_from_bytes`: a lock without its checksum file, one `lock_from_bytes`
        refuses, and one whose release tag the check's guarded reading refuses raise `InstallerError` naming the first
        parent and the merge, as a corrupt lock raises in `read_lock`."""
        if checksums is None:
            raise parent_lock_error(commits=commits, reason=MESSAGE_PARENT_NO_CHECKSUMS)
        try:
            parent = lock_from_bytes(document=document, checksums=checksums)
        except InstallerError as error:
            raise parent_lock_error(commits=commits, reason=error.message) from None
        if not framework_update_check.is_release_tag(value=parent.release_tag):
            raise parent_lock_error(commits=commits, reason=MESSAGE_PARENT_LOCK_TAG.format(tag=parent.release_tag))
        return parent

    def revert_and_commit(
        self, *, project_git: ProjectGit, update: UpdateMerge, writes: Sequence[PendingWrite]
    ) -> None:
        """D4 steps 7 to 9: the revert, a refusal of an unmerged path outside the lock files naming each by `repr`,
        `writes` (the lock files) through one `FileWriter`, one `git add` of both, and the hooked commit. A failure
        anywhere in them restores `HEAD` first (`restore`), then propagates."""
        try:
            project_git.revert_merge(merge=update.commits.merge)
            outside = [path for path in project_git.unmerged_paths() if path not in LOCK_FILES]
            if outside:
                paths = PATH_SEPARATOR.join(repr(path) for path in outside)
                raise RefusedError(message=MESSAGE_UNMERGED.format(merge=update.commits.merge, paths=paths))
            writer = FileWriter(root=self.root)
            for pending in writes:
                writer.write(path=pending.path, data=pending.data, executable=pending.executable)
            project_git.add(paths=[pending.path for pending in writes])
            project_git.commit(subject=update.subject(), body=update.body())
        except InstallerError as error:
            self.restore(project_git=project_git, head=update.commits.head, error=error)
            raise

    def restore(self, *, project_git: ProjectGit, head: str, error: InstallerError) -> None:
        """D4's restore after `error`: `reset --hard --quiet <head> --`. When it fails too, a `GitCallError` whose
        reasons are `error`'s, the reset's, and that the working tree holds an unfinished revert, which that command,
        `head` in full, discards once the cause is removed."""
        try:
            project_git.restore_head(head=head)
        except InstallerError as failed:
            command = step_name(arguments=restore_arguments(head=head))
            reasons = [*error.details, *failed.details, MESSAGE_RESTORE_FAILED.format(command=command)]
            raise GitCallError(message=REASON_SEPARATOR.join(reasons), details=reasons) from error


class VerifyCommand(ReleaseCommand):
    """`verify [--offline] [--source SOURCE]` (§ Data flow ``verify --offline``, ``verify``): the offline report, then
    without `--offline` the history report (`check_history` of `previous_release`, #171 D7) and the release report,
    each printed as it is made, so the history line shows when the release half then fails (AC-4.1)."""

    verb = "verify"
    summary = "check the framework files against the lock, and without --offline the lock against its release"

    def run(self) -> Outcome:
        lock = read_lock(root=self.root)
        project = Project(root=self.root)
        reports = [check_offline(lock=lock, project=project)]
        self.emit_lines(lines=reports[-1].lines())
        if not self.arguments.offline:
            reports.append(check_history(lock=lock, previous=self.previous_release()))
            self.emit_lines(lines=reports[-1].lines())
            reports.append(self.release_report(lock=lock, project=project))
            self.emit_lines(lines=reports[-1].lines())
        return Outcome.DRIFT if any(report.drift for report in reports) else Outcome.SUCCESS

    def previous_release(self) -> Optional[str]:
        """The release tag the lock of `HEAD`'s first parent records (#171 D7; AC-4.2, AC-4.3): one `cat-file --batch`
        of the project's own git in the root, `PREVIOUS_LOCK_OBJECT` on its standard input, and that document's
        `release_tag` by `recorded_release`. None, nothing to compare, when `HEAD` has no first parent (a root commit,
        or a parent beyond a shallow boundary), when that commit holds no lock, or when its lock records no release tag
        the check's guarded reading accepts. It fetches nothing and reads neither the bare cache nor the source."""
        (document,) = ProjectGit(root=self.root).read_objects(names=[PREVIOUS_LOCK_OBJECT])
        if document is None:
            return None
        return recorded_release(document=document)

    def release_report(self, *, lock: Lock, project: Project) -> VerifyReport:
        """The lock against its release, read from the cache for the present trees and the lock's groups (AC-6.4)."""
        source = self.framework_source()
        cache = self.release_cache(project_git=ProjectGit(root=self.root), tag=lock.release_tag, source=source)
        files = read_release(cache=cache, tag=lock.release_tag, trees=project.present_trees(), groups=lock.groups)
        return check_release(lock=lock, release_files=files)


class StatusCommand(Command):
    """`status` (§ Data flow ``status``; AC-7.1 to AC-7.3)."""

    verb = "status"
    summary = "print the installed release tag and every install path the lock records"

    def run(self) -> Outcome:
        release_tag, paths = read_lock_listing(root=self.root)
        self.emit(line=release_tag)
        self.emit_lines(lines=paths)
        return Outcome.SUCCESS
