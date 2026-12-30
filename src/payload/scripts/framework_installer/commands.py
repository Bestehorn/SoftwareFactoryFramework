"""The installer engine's verbs (issue #168, design § Components, § Data flow, D2, D8, D10, D11 and D12; issue #170,
design D7, D8, D9, D10 and D11): ``Command`` and its kinds ``InstallCommand``, ``PlanCommand``, ``ApplyCommand``,
``VerifyCommand``, ``StatusCommand`` and ``OwnCommand``.

A ``Command`` is one verb run from the project root, the current directory (§ Data flow, "The root"). ``run`` prints
the verb's result lines through ``sys.stdout.write``, looked up at each write, and returns an ``Outcome``, ``SUCCESS``
or ``DRIFT``; a refusal or a failure raises an ``errors.InstallerError``, which ``outcome_of`` reads as ``REFUSED``,
``NO_LOCK`` or ``ERROR`` for that verb (D10): a verb's ``refusals`` are the error kinds it reports as refused, and a
``NoLockError`` it does not list there is ``NO_LOCK``. ``cli`` maps each ``Outcome`` to its exit status.

``ReleaseCommand`` is a verb that reads a release from the bare cache (``install``, ``verify``, and ``plan`` and
``apply`` with it). It holds D8's steps, which its kinds run in D8's "Order": the tag's form (``checked_tag``), the
source (``framework_source``: ``--source``, else ``update.source_url`` through ``framework_settings.read_settings``,
else the refusal "no framework source", judged by ``git.FrameworkSource.of`` before any git process), the project's
top level (``checked_project_git``), then the cache (``release_cache``: ``git.CacheGit.ensure``, the source's own
cache in the git common directory, and ``ensure_release``). ``naming_written`` turns a failure after the first write
into an ``errors.WriteError`` whose ``details`` are the paths written (AC-5.5).

* ``install`` (§ Data flow ``install``): refuses a tag that is not a release tag, an existing
  ``config/framework-lock.json``, a project with no client tree and an empty group name, all before any git process,
  then a source ``url_refusals`` refuses, a current directory that is not the top level and a tag that names no
  release. It reads the target with ``release.read_release`` for the present trees and the ``--group`` names, and
  checks every path it would write with ``paths.target_on_disk`` before the first write. A ``seeded`` file whose path
  holds a file is not written, and the lock still records it (issue #170 D9 "Seeded", AC-5.1). With ``--plan-only``
  it prints ``write`` or ``overwrite`` (a file is there), a TAB and the path, for each framework file it writes, each
  marker and both lock files in write order, and writes nothing. Otherwise it writes each framework file through
  ``project.FileWriter``, then the marker of each present tree (``<commit> <UTC date YYYY-MM-DD> <tag>`` and LF, the
  marker ``framework_update_check.installed_tag`` reads, UB-2), then ``lock.render_lock``'s files, the checksum file
  first and the lock JSON last; the lock records each file's class, its ``ReleaseFile.file_class`` (issue #170 D10
  ``install``, UB-4). It prints nothing more.
* ``plan`` (§ Data flow ``plan``; AC-4.1 to AC-4.8): ``UpdateCommand``'s steps in D8's "Order": a tag that is not a
  release tag is refused, naming it, before any git process; then ``lock.read_lock`` (no lock is refused, AC-4.4);
  then a tag that orders before the lock's by ``framework_update_check.release_tag_key`` is refused, naming both
  (AC-4.3; an equal tag is planned); then the present trees, the source, the top level and the cache, which refuses a
  tag that names no release (AC-4.2). It reads the target with ``release.read_target`` for the present trees and the
  lock's groups, and applies the lock's overlays to its files with ``overlays.overlaid`` (issue #170 D7, AC-7.2): an
  excluded file is no target file, and a path with an overlay that does not apply is ``unapplied`` (AC-7.3). It gives
  each locked path its state against its recorded digest and each target path the lock does not record its state
  against the target's; for each path the lock records ``tolerant`` whose state is ``differs`` it reads the newest
  Kiro backup beside it, the highest-numbered ``<path>.bak.<n>``, else ``<path>.bak``, through ``Project.state_of``
  against the recorded digest, and the path is restored when that state is ``same`` (D8, AC-6.1). It prints
  ``planning.make_plan``'s entries for those states, the restored paths and the ``unapplied`` ones, one line each: the
  category, a TAB and the path. It writes nothing outside the bare cache (AC-4.7), and no backup at all.
* ``apply`` (§ Data flow ``apply``; AC-5.1 to AC-5.5): ``plan``'s steps, with D2's branch (``project.BranchRule``; a
  detached HEAD is refused) and an empty ``status --porcelain --untracked-files=normal`` checked after the top level
  and before the cache, so a refusal writes nothing. Every path it would delete or write is judged by
  ``paths.target_on_disk`` before the first change; then it deletes the ``remove`` paths, writes the ``replace`` and
  ``add`` paths with the target's overlaid content, leaves each ``changed since install`` path as it is, and writes
  ``lock.render_lock``'s files for the target, the checksum file first and the lock JSON last: the target's files and
  digests, the lock's groups, and ``left_to_merge`` the target paths the plan names ``changed since install`` (AC-5.2);
  each file's target class, but ``project`` with its reason where the replaced lock records it, so the record of a
  ``project`` path the target does not install is dropped (issue #170 D9 "Project", D10, AC-1.2); and the lock's
  ``overlays`` unchanged. The plan names a ``seeded`` path only ``add`` and a ``project`` path never (D5), so ``apply``
  writes a seeded file only where none is and never writes or deletes a project file (AC-5.1, AC-5.2).
  It writes no marker, commits nothing and changes no ref and no index of the project (AC-5.4); a failure after its
  first write is a ``WriteError`` naming the paths written (AC-5.5). It prints nothing.
* ``verify`` (§ Data flow ``verify --offline``, ``verify``): ``lock.read_lock``, then ``verifying.check_offline``'s
  report; without ``--offline`` the release report of ``verifying.check_release`` against the lock's release for the
  present trees and the lock's groups follows it, the two printed one after the other and never merged, since a path
  can be in both. The release is read through ``release.read_target``, its files with the lock's overlays applied by
  ``overlays.overlaid`` (issue #170 D11, AC-7.2). Either report's drift is the verb's.
* ``status`` (§ Data flow ``status``, AC-7.2): reads ``config/framework-lock.json`` and no other file, through
  ``lock.read_lock_listing``, and prints the release tag, then each install path of ``files``, sorted. ``read_lock``
  itself is not called, because it opens the checksum file too.
* ``own PATH --reason TEXT`` (issue #170 D9 ``own``, AC-5.3, AC-5.4): ``lock.read_lock`` (no lock is refused, a
  malformed one is the error status), then ``paths.checked_path`` of ``PATH``; a path the lock records in neither
  ``files`` nor ``framework_entries``, and an empty or blank ``TEXT``, are refused. It writes the lock JSON alone,
  ``lock.render_lock``'s ``LOCK_PATH`` bytes of the lock with ``PATH``'s class ``project`` and its reason ``TEXT``,
  so the checksum file and a structured path's ``framework_entries`` record stay as they are. It prints nothing,
  starts no process, needs no branch and commits nothing.

Standard library only. ``framework_settings`` and ``framework_update_check`` are the sibling scripts beside the
package, imported by name (design D9).
"""

from __future__ import annotations

import abc
import argparse
import contextlib
import dataclasses
import enum
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import ClassVar, Collection, Dict, FrozenSet, Iterator, List, Mapping, Optional, Sequence, Set, Tuple, Type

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
    MESSAGE_NOT_RELEASE_TAG,
    REV_PARSE_VERIFY,
    CacheGit,
    FrameworkSource,
    ProjectGit,
    step_name,
    tag_commit,
)
from framework_installer.layout import TREE_DIRS
from framework_installer.lock import (
    FIELD_FILES,
    FIELD_FRAMEWORK_ENTRIES,
    LOCK_PATH,
    Lock,
    read_lock,
    read_lock_listing,
    render_lock,
)
from framework_installer.overlays import overlaid
from framework_installer.ownership import CLASS_PROJECT, CLASS_SEEDED, CLASS_TOLERANT
from framework_installer.paths import checked_path, target_on_disk
from framework_installer.planning import Category, Plan, make_plan
from framework_installer.project import BRANCH_PREFIX, STATE_DIFFERS, STATE_SAME, BranchRule, FileWriter, Project
from framework_installer.release import ReleaseFile, read_release, read_target
from framework_installer.verifying import LINE_SEPARATOR, VerifyReport, check_offline, check_release

# --- The lines (design § Data flow; § Operability, "Logs") ----------------------------------------------------------
LINE_END = "\n"
WORD_WRITE = "write"
WORD_OVERWRITE = "overwrite"

# --- The markers (requirements Glossary "Marker"; UB-2; `prompts/update.txt` `## Task` step 7) -----------------------
MARKER_LINE = "{commit} {date} {tag}" + LINE_END
TEXT_ENCODING = "utf-8"
ASCII_ENCODING = "ascii"
DECODE_ERRORS = "replace"
#: A commit id as `rev-parse` prints it, SHA-1 or SHA-256.
COMMIT_ID_RE = re.compile(pattern=r"[0-9a-f]{40}(?:[0-9a-f]{24})?")

# --- The refusals and errors (they name the tag, the path or the step, never the source) ----------------------------
MESSAGE_LOCK_EXISTS = f"the project holds a lock: {LOCK_PATH} exists; a project with a lock updates with plan and apply"
MESSAGE_NO_TREE = "no client tree is present: neither {trees} exists at the project root"
MESSAGE_EMPTY_GROUP = "a --group name is empty"
MESSAGE_NOT_TOP_LEVEL = "the current directory is not the project's top level {top_level}: run the engine from there"
MESSAGE_SOURCE_NOT_TEXT = f"{framework_settings.KEY_UPDATE_SOURCE_URL}: must be a string"
MESSAGE_NOT_COMMIT = "{step} printed {answer!r}, not a commit id"
MESSAGE_WRITTEN_TWICE = "release {tag}: {path!r} is mapped by the layout onto a file the engine writes itself"
MESSAGE_WRITTEN_BEFORE = "{reason}; the paths written before it follow"
MESSAGE_LOCK_TAG = f"the lock {LOCK_PATH}: its release tag {{tag!r}} is not a release tag"
MESSAGE_OLDER_TAG = (
    "{tag} orders before the lock's release tag {locked}: an update installs the lock's release or a later one"
)
MESSAGE_BRANCH_FORMS = (
    f"{BRANCH_PREFIX}{{tag}} or a hand-run {BRANCH_PREFIX}<YYYYMMDD> or {BRANCH_PREFIX}<YYYYMMDD>-<N>"
)
MESSAGE_WRONG_BRANCH = f"apply --release {{tag}} runs on the branch {MESSAGE_BRANCH_FORMS}, not on {{branch}}"
MESSAGE_DETACHED = f"apply --release {{tag}} runs on the branch {MESSAGE_BRANCH_FORMS}, not on a detached HEAD"
MESSAGE_NOT_CLEAN = "the working tree is not clean, so apply writes nothing: git status lists {entries}"
STATUS_ENTRY_SEPARATOR = "; "
#: How `own`'s refusals name the path they judge (issue #170 D9 `own` step 2).
OWN_PATH_WHAT = "the path to own"
MESSAGE_NOT_RECORDED = (
    f"own {{path!r}}: the lock {LOCK_PATH} records it in neither {FIELD_FILES} nor {FIELD_FRAMEWORK_ENTRIES}, so it "
    "is no framework file to own"
)
MESSAGE_BLANK_REASON = (
    f"own {{path!r}}: the reason is empty or blank; the lock records a reason for each {CLASS_PROJECT} path"
)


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


def release_commit(*, cache: CacheGit, tag: str) -> str:
    """The commit the release tag `tag` names in `cache`: `rev-parse --verify --quiet refs/tags/<tag>^{commit}`."""
    arguments = (*REV_PARSE_VERIFY, tag_commit(tag=tag))
    step = step_name(arguments=arguments)
    output = cache.check(step=step, arguments=arguments)
    answer = output.decode(encoding=ASCII_ENCODING, errors=DECODE_ERRORS).strip()
    if COMMIT_ID_RE.fullmatch(string=answer) is None:
        raise GitCallError(message=MESSAGE_NOT_COMMIT.format(step=step, answer=answer))
    return answer


def utc_date() -> str:
    """Today's UTC date as `YYYY-MM-DD`, the marker's second field."""
    return datetime.now(tz=timezone.utc).date().isoformat()


def release_lock(
    *, tag: str, groups: Collection[str], files: Sequence[ReleaseFile], left_to_merge: Collection[str] = ()
) -> Lock:
    """The lock of the release `tag` with `groups` whose framework files are `files`, each with the digest of its
    installed content and its class, its `ReleaseFile.file_class` (issue #170 D10 `install`, UB-4), and
    `left_to_merge` the paths left to the update run's merge: none after an install (AC-2.1), the target paths named
    `changed since install` after `apply` (AC-5.2)."""
    return Lock(
        release_tag=tag,
        groups=tuple(sorted(groups)),
        files={file.install_path: file.source_path for file in files},
        digests={file.install_path: digest(data=file.content) for file in files},
        left_to_merge=tuple(sorted(left_to_merge)),
        classes={file.install_path: file.file_class for file in files},
    )


def kept_seeded(*, root: Path, file: ReleaseFile) -> bool:
    """`file` is `seeded` and its install path below `root` holds a file already, so an install leaves it as it is
    (issue #170 D9 "Seeded", AC-5.1); the target is judged by `target_on_disk`, so a link refuses here."""
    return file.file_class == CLASS_SEEDED and target_on_disk(root=root, path=file.install_path).is_file()


def install_writes(
    *,
    root: Path,
    cache: CacheGit,
    tag: str,
    trees: Collection[str],
    groups: Collection[str],
    files: Sequence[ReleaseFile],
) -> List[PendingWrite]:
    """What an install below `root` writes, in write order: each framework file of `files` but a seeded one whose path
    holds a file (issue #170 D9 "Seeded"), the marker of each of `trees`, then the checksum file and the lock JSON
    last, the lock recording every file of `files` (§ Data flow ``install`` step 4)."""
    marker = MARKER_LINE.format(commit=release_commit(cache=cache, tag=tag), date=utc_date(), tag=tag)
    writes = [
        PendingWrite(path=file.install_path, data=file.content, executable=file.executable)
        for file in files
        if not kept_seeded(root=root, file=file)
    ]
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

# --- The Kiro backup (issue #170 design D8; https://kiro.dev/docs/cli/v3/upgrade-agent/: "If a backup file already
# exists, numbered suffixes are used (.bak.1, .bak.2, etc.)") ---------------------------------------------------------
#: The suffix of a file's first Kiro backup, `<path>.bak`; a numbered backup is `<path>.bak.<n>`.
BACKUP_SUFFIX = ".bak"
BACKUP_NUMBER_SEPARATOR = "."
#: The `<n>` of a numbered backup as Kiro writes it: ASCII digits without a leading zero.
BACKUP_NUMBER_RE = re.compile(pattern=r"[1-9][0-9]*", flags=re.ASCII)
MESSAGE_BACKUPS_UNREAD = "the Kiro backups beside {path!r} cannot be listed: {reason}"


@dataclass(frozen=True)
class UpdatePlan:
    """An update to the release `tag` of the project whose lock is `lock`: the target's framework files `target`
    (`release.read_target` for the present trees and the lock's groups, with the lock's overlays applied by
    `overlays.overlaid`, issue #170 D7) and `make_plan`'s `plan` from the lock to them."""

    tag: str
    lock: Lock
    target: Tuple[ReleaseFile, ...]
    plan: Plan

    def paths(self, *, categories: Collection[Category]) -> List[str]:
        """The paths the plan names with one of `categories`, in print order."""
        return [entry.path for entry in self.plan.entries if entry.category in categories]

    def lines(self) -> List[str]:
        """What `plan` prints: one line per path the plan names, the category, a TAB and the path, in print order."""
        return [f"{entry.category.value}{LINE_SEPARATOR}{entry.path}" for entry in self.plan.entries]

    def new_lock(self) -> Lock:
        """The lock `apply` writes (issue #170 D10 `apply`): every target file with its target digest and its target
        class, but the class `project` and its reason for each path the replaced lock records `project` (AC-1.2), so
        the record of a `project` path the target does not install is dropped (D9 "Project"); the lock's groups and
        its `overlays`, unchanged; and the target paths the plan names `changed since install` left to the merge
        (AC-5.2), a changed path the target drops not recorded."""
        targets = {file.install_path for file in self.target}
        changed = self.paths(categories=(Category.CHANGED_SINCE_INSTALL,))
        released = release_lock(
            tag=self.tag,
            groups=self.lock.groups,
            files=self.target,
            left_to_merge=[path for path in changed if path in targets],
        )
        owned = {path for path in released.files if self.lock.class_of(path=path) == CLASS_PROJECT}
        # dataclasses.replace takes the object positionally only
        return dataclasses.replace(
            released,
            classes={
                path: CLASS_PROJECT if path in owned else file_class for path, file_class in released.classes.items()
            },
            reasons={path: self.lock.reasons[path] for path in sorted(owned)},
            overlays=tuple(self.lock.overlays),
        )

    def writes(self) -> List[PendingWrite]:
        """What `apply` writes, in write order: each `replace` and `add` path with the target's overlaid content, then
        the checksum file and the lock JSON last (§ Data flow ``apply`` steps 2 and 3); no marker and no `merge` path.
        The plan names a `seeded` path only `add` and a `project` path never (D5 "Precedence", `planning.SeededRule`,
        `planning.ProjectRule`), so a seeded path is written only when it is named `add`, and a project path is never
        written (AC-5.1, AC-5.2)."""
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


def newest_backup(*, root: Path, path: str) -> str:
    """The install path of the newest Kiro backup of the file at the install path `path` below `root` (issue #170
    D8): the highest-numbered `<path>.bak.<n>` beside it, the numbers compared as integers, else `<path>.bak`, whether
    a file is there or not. The file's directory is judged by `target_on_disk`, so a link refuses here."""
    target = target_on_disk(root=root, path=path)
    prefix = f"{target.name}{BACKUP_SUFFIX}{BACKUP_NUMBER_SEPARATOR}"
    try:
        names = [entry.name for entry in target.parent.iterdir()]
    except OSError as error:
        reason = error.strerror or str(error) or type(error).__name__
        raise InstallerError(message=MESSAGE_BACKUPS_UNREAD.format(path=path, reason=reason)) from None
    numbers = [
        int(name[len(prefix) :])
        for name in names
        if name.startswith(prefix) and BACKUP_NUMBER_RE.fullmatch(string=name[len(prefix) :]) is not None
    ]
    if not numbers:
        return f"{path}{BACKUP_SUFFIX}"
    return f"{path}{BACKUP_SUFFIX}{BACKUP_NUMBER_SEPARATOR}{max(numbers)}"


def restored_paths(*, project: Project, lock: Lock, states: Mapping[str, str]) -> FrozenSet[str]:
    """`make_plan`'s `backups` (issue #170 D8, AC-6.1): each path the lock records `tolerant` whose state in `states`
    is `differs` and whose newest Kiro backup (`newest_backup`), read through `Project.state_of` against the path's
    recorded digest with each CR LF read as LF, is `same`. A backup is read only, never written or deleted."""
    return frozenset(
        path
        for path in lock.files
        if lock.class_of(path=path) == CLASS_TOLERANT
        and states[path] == STATE_DIFFERS
        and project.state_of(path=newest_backup(root=project.root, path=path), digest=lock.digests[path]) == STATE_SAME
    )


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

    def checked_project_git(self) -> ProjectGit:
        """The project's git, refused when `rev-parse --show-toplevel` names a directory other than the root."""
        project_git = ProjectGit(root=self.root)
        top_level = project_git.top_level()
        if top_level.resolve() != self.root.resolve():
            raise RefusedError(message=MESSAGE_NOT_TOP_LEVEL.format(top_level=top_level))
        return project_git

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
        writes = install_writes(root=self.root, cache=cache, tag=tag, trees=trees, groups=groups, files=files)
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
        source, the top level, `check_tree`'s project-side checks and the cache. The target is read through
        `read_target` and overlaid with the lock's overlays (issue #170 D7, § Data flow ``plan`` steps 1 and 2); the
        states, the restored tolerant paths (D8) and the paths whose overlay does not apply go to `make_plan` (D5)."""
        tag = self.checked_tag(tag=self.arguments.release)
        lock = read_lock(root=self.root)
        self.check_order(tag=tag, lock=lock)
        project = Project(root=self.root)
        trees = project.present_trees()
        source = self.framework_source()
        project_git = self.checked_project_git()
        self.check_tree(project_git=project_git, tag=tag)
        cache = self.release_cache(project_git=project_git, tag=tag, source=source)
        release = read_target(cache=cache, tag=tag, trees=trees, groups=lock.groups)
        applied = overlaid(files=release.files, overlays=lock.overlays)
        target = tuple(applied.files)
        states = path_states(project=project, lock=lock, target=target)
        plan = make_plan(
            lock=lock,
            states=states,
            target=target,
            backups=restored_paths(project=project, lock=lock, states=states),
            unapplied=applied.unapplied,
        )
        return UpdatePlan(tag=tag, lock=lock, target=target, plan=plan)

    def check_order(self, *, tag: str, lock: Lock) -> None:
        """Refuse a `tag` that orders before the lock's release tag by `release_tag_key`, naming both; an equal tag is
        not refused (AC-4.3). A lock whose tag is no release tag is an error of the lock."""
        locked = framework_update_check.release_tag_key(tag=lock.release_tag)
        if locked is None:
            raise InstallerError(message=MESSAGE_LOCK_TAG.format(tag=lock.release_tag))
        wanted = framework_update_check.release_tag_key(tag=tag)
        if wanted is None:
            raise RefusedError(message=MESSAGE_NOT_RELEASE_TAG.format(tag=tag))
        if wanted < locked:
            raise RefusedError(message=MESSAGE_OLDER_TAG.format(tag=tag, locked=lock.release_tag))

    def check_tree(self, *, project_git: ProjectGit, tag: str) -> None:
        """The project-side checks after the top level and before the cache: none for `plan`."""


class PlanCommand(UpdateCommand):
    """`plan --release TAG [--source SOURCE]` (§ Data flow ``plan``; AC-4.1 to AC-4.8)."""

    verb = "plan"
    summary = "print each path an update of this project to a release replaces, adds, removes or leaves to the merge"

    def run(self) -> Outcome:
        self.emit_lines(lines=self.update_plan().lines())
        return Outcome.SUCCESS


class ApplyCommand(UpdateCommand):
    """`apply --release TAG [--source SOURCE]` in a clean update worktree (§ Data flow ``apply``; AC-5.1 to AC-5.5)."""

    verb = "apply"
    summary = "in a clean update worktree, write the plan's files and the lock of a release, and commit nothing"

    def run(self) -> Outcome:
        update = self.update_plan()
        writes = update.writes()
        apply_changes(root=self.root, deletes=update.paths(categories=(Category.REMOVE,)), writes=writes)
        return Outcome.SUCCESS

    def check_tree(self, *, project_git: ProjectGit, tag: str) -> None:
        """Refuse a branch D2 does not accept for `tag`, a detached HEAD among them, and then a working tree whose
        `status --porcelain --untracked-files=normal` lists anything (AC-5.3)."""
        branch: Optional[str] = project_git.branch()
        if not BranchRule(release=tag).accepts(branch=branch):
            if branch is None:
                raise RefusedError(message=MESSAGE_DETACHED.format(tag=tag))
            raise RefusedError(message=MESSAGE_WRONG_BRANCH.format(tag=tag, branch=branch))
        entries = [line for line in project_git.status().splitlines() if line.strip()]
        if entries:
            raise RefusedError(message=MESSAGE_NOT_CLEAN.format(entries=STATUS_ENTRY_SEPARATOR.join(entries)))


class VerifyCommand(ReleaseCommand):
    """`verify [--offline] [--source SOURCE]` (§ Data flow ``verify --offline``, ``verify``)."""

    verb = "verify"
    summary = "check the framework files against the lock, and without --offline the lock against its release"

    def run(self) -> Outcome:
        lock = read_lock(root=self.root)
        project = Project(root=self.root)
        reports = [check_offline(lock=lock, project=project)]
        self.emit_lines(lines=reports[-1].lines())
        if not self.arguments.offline:
            reports.append(self.release_report(lock=lock, project=project))
            self.emit_lines(lines=reports[-1].lines())
        return Outcome.DRIFT if any(report.drift for report in reports) else Outcome.SUCCESS

    def release_report(self, *, lock: Lock, project: Project) -> VerifyReport:
        """The lock against its release, read from the cache through `read_target` for the present trees and the
        lock's groups (AC-6.4), its files with the lock's overlays applied by `overlaid` (issue #170 D11, AC-7.2)."""
        source = self.framework_source()
        cache = self.release_cache(project_git=ProjectGit(root=self.root), tag=lock.release_tag, source=source)
        target = read_target(cache=cache, tag=lock.release_tag, trees=project.present_trees(), groups=lock.groups)
        files = overlaid(files=target.files, overlays=lock.overlays).files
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


class OwnCommand(Command):
    """`own PATH --reason TEXT` (issue #170 D9 `own`; AC-5.3, AC-5.4): the framework file `PATH` recorded as the
    project's own, with the reason `TEXT`, in the lock JSON alone."""

    verb = "own"
    summary = "record a framework file the lock records as the project's own, with the reason, in the lock alone"
    refusals = (RefusedError, NoLockError)

    def run(self) -> Outcome:
        """D9 `own` steps 1 to 4: the lock, the path, the reason, then the lock JSON written alone."""
        lock = read_lock(root=self.root)
        path = self.recorded_path(lock=lock)
        reason = self.checked_reason(path=path)
        # dataclasses.replace takes the object positionally only
        owned = dataclasses.replace(
            lock,
            classes={**lock.classes, path: CLASS_PROJECT},
            reasons={**lock.reasons, path: reason},
        )
        data = render_lock(lock=owned)[LOCK_PATH]
        write_all(root=self.root, writes=[PendingWrite(path=LOCK_PATH, data=data, executable=False)])
        return Outcome.SUCCESS

    def recorded_path(self, *, lock: Lock) -> str:
        """`PATH` when the path rule accepts it and `lock` records it as a `files` key or a `framework_entries` key;
        any other path is refused, naming it (D9 `own` step 2)."""
        path = checked_path(text=self.arguments.path, what=OWN_PATH_WHAT)
        if path not in lock.files and path not in lock.framework_entries:
            raise RefusedError(message=MESSAGE_NOT_RECORDED.format(path=path))
        return path

    def checked_reason(self, *, path: str) -> str:
        """`TEXT` when it is not empty or blank; such a text is refused (D9 `own` step 3)."""
        reason: str = self.arguments.reason
        if not reason.strip():
            raise RefusedError(message=MESSAGE_BLANK_REASON.format(path=path))
        return reason
