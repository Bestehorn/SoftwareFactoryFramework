"""The installer engine's verbs (issue #168, design § Components, § Data flow, D8, D10, D11 and D12): ``Command`` and
its kinds ``InstallCommand``, ``VerifyCommand`` and ``StatusCommand``.

A ``Command`` is one verb run from the project root, the current directory (§ Data flow, "The root"). ``run`` prints
the verb's result lines through ``sys.stdout.write``, looked up at each write, and returns an ``Outcome``, ``SUCCESS``
or ``DRIFT``; a refusal or a failure raises an ``errors.InstallerError``, which ``outcome_of`` reads as ``REFUSED``,
``NO_LOCK`` or ``ERROR`` for that verb (D10): a verb's ``refusals`` are the error kinds it reports as refused, and a
``NoLockError`` it does not list there is ``NO_LOCK``. ``cli`` maps each ``Outcome`` to its exit status.

``ReleaseCommand`` is a verb that reads a release from the bare cache (``install``, ``verify``, and ``plan`` and
``apply`` with it). It holds D8's steps, which its kinds run in D8's "Order": the tag's form (``checked_tag``), the
source (``framework_source``: ``--source``, else ``update.source_url`` through ``framework_settings.read_settings``,
else the refusal "no framework source", judged by ``git.FrameworkSource.of`` before any git process), the project's
top level (``checked_project_git``), then the cache (``release_cache``: ``git.CacheGit.ensure`` in the git common
directory and ``ensure_release``). ``naming_written`` turns a failure after the first write into an
``errors.WriteError`` whose ``details`` are the paths written (AC-5.5).

* ``install`` (§ Data flow ``install``): refuses a tag that is not a release tag, an existing
  ``config/framework-lock.json``, a project with no client tree and an empty group name, all before any git process,
  then a source ``url_refusals`` refuses, a current directory that is not the top level and a tag that names no
  release. It reads the target with ``release.read_release`` for the present trees and the ``--group`` names, and
  checks every path it would write with ``paths.target_on_disk`` before the first write. With ``--plan-only`` it
  prints ``write`` or ``overwrite`` (a file is there), a TAB and the path, for each framework file, each marker and
  both lock files in write order, and writes nothing. Otherwise it writes each framework file through
  ``project.FileWriter``, then the marker of each present tree (``<commit> <UTC date YYYY-MM-DD> <tag>`` and LF, the
  marker ``framework_update_check.installed_tag`` reads, UB-2), then ``lock.render_lock``'s files, the checksum file
  first and the lock JSON last. It prints nothing more.
* ``verify`` (§ Data flow ``verify --offline``, ``verify``): ``lock.read_lock``, then ``verifying.check_offline``'s
  report; without ``--offline`` the release report of ``verifying.check_release`` against the lock's release for the
  present trees and the lock's groups follows it, the two printed one after the other and never merged, since a path
  can be in both. Either report's drift is the verb's.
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
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import ClassVar, Collection, Iterator, List, Sequence, Set, Tuple, Type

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
from framework_installer.lock import LOCK_PATH, Lock, read_lock, read_lock_listing, render_lock
from framework_installer.paths import target_on_disk
from framework_installer.project import FileWriter, Project
from framework_installer.release import ReleaseFile, read_release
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


def install_lock(*, tag: str, groups: Collection[str], files: Sequence[ReleaseFile]) -> Lock:
    """The lock of an install of `tag` with `groups` that writes `files`: nothing left to the merge (AC-2.1)."""
    return Lock(
        release_tag=tag,
        groups=tuple(sorted(groups)),
        files={file.install_path: file.source_path for file in files},
        digests={file.install_path: digest(data=file.content) for file in files},
        left_to_merge=(),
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
    rendered = render_lock(lock=install_lock(tag=tag, groups=groups, files=files))
    writes.extend(PendingWrite(path=path, data=data, executable=False) for path, data in rendered.items())
    return checked_writes(tag=tag, writes=writes)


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
        """The bare cache in the project's git common directory, holding the release `tag` (D8 "Cache", "Fetch",
        "Release check"): a tag the source lacks or its `main` does not contain is refused, naming the tag."""
        cache = CacheGit.ensure(root=self.root, common_dir=project_git.common_dir())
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
