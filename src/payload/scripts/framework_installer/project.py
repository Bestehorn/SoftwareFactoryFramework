"""The installer engine's project side (issue #168, design § Components, D2, D11, D12 and § Security Considerations,
"Paths from tree listings and the lock"): ``Project``, ``BranchRule`` and ``FileWriter``.

``Project`` is the project root. ``present_trees`` names the client trees present there, ``claude`` for a ``.claude/``
directory and ``kiro`` for a ``.kiro/`` one (``layout.TREE_DIRS``; § Data flow, "The present trees"). ``state_of``
gives a locked path's state against its recorded digest: ``STATE_MISSING`` when no file is there, else ``STATE_SAME``
or ``STATE_DIFFERS`` by ``checksums.digest`` of its bytes, each CR LF read as LF (D11). The states are plain ``str``
values, so ``planning.make_plan`` reads them without importing this module.

``BranchRule`` is D2. ``apply --release <tag>`` accepts ``framework-update-<tag>`` with ``<tag>`` the ``--release`` tag
itself, and the hand-run form ``framework-update-<YYYYMMDD>`` or ``framework-update-<YYYYMMDD>-<N>``: ASCII digits, a
calendar date (``datetime.date`` accepts it, the rule of ``framework_update_check.release_tag_key``) and ``N`` an
integer of 2 or more without a leading zero. Every other name is refused, and so is None, the answer
``git.ProjectGit.branch`` gives on a detached HEAD.

``FileWriter`` writes and deletes the framework files below the root. ``write`` judges the target with
``paths.target_on_disk``, writes its bytes through ``framework_settings.write_atomically``, sets its mode with
``os.chmod`` (D12: 0o755 for an executable file and 0o644 otherwise, over the 0600 of ``write_atomically``'s
``mkstemp`` file) and lists the install path in ``written``. ``delete`` judges the target the same way and removes the
file. A target ``target_on_disk`` refuses raises its ``RefusedError``, and a write or delete that fails raises an
``InstallerError`` naming the path (a ``SettingsError`` of ``write_atomically`` carries its message and details over);
neither changes ``written``. A file whose bytes are in place but whose mode cannot be set is listed before its error
propagates, since it was written (AC-5.5). ``written`` holds the paths ``write`` wrote, in order: the list the
``WriteError`` of ``apply`` names (§ Data flow, ``apply`` step 4). A deleted path is not listed.

Every read, write and delete goes through ``target_on_disk``, so none leaves the root through a link. Standard library
only. ``framework_settings`` is the sibling script beside the package, imported by name (design D9);
``write_atomically`` and ``os.chmod`` are looked up on their modules at each call.
"""

from __future__ import annotations

import os
import re
from datetime import date
from pathlib import Path
from typing import List, Optional, Tuple

import framework_settings

from framework_installer import checksums
from framework_installer.errors import InstallerError
from framework_installer.layout import TREE_DIRS
from framework_installer.paths import target_on_disk

# --- A locked path's state (design § Data flow, `plan` step 3) ------------------------------------------------------
STATE_SAME = "same"
STATE_DIFFERS = "differs"
STATE_MISSING = "missing"

# --- The branches `apply` accepts (design D2) -----------------------------------------------------------------------
BRANCH_PREFIX = "framework-update-"
#: The hand-run form after the prefix: `<YYYYMMDD>` and an optional `-<N>` whose `N` has no leading zero; groups 1 to
#: 4 are the year, the month, the day and `N`.
HAND_RUN_RE = re.compile(pattern=r"([0-9]{4})([0-9]{2})([0-9]{2})(?:-([1-9][0-9]*))?", flags=re.ASCII)
LOWEST_COUNTER = 2

# --- File modes (design D12) ----------------------------------------------------------------------------------------
MODE_EXECUTABLE = 0o755
MODE_PLAIN = 0o644


def _reason(*, error: OSError) -> str:
    """The short text of an OS failure: its strerror when it has one, else its message."""
    return error.strerror or str(error) or type(error).__name__


# --- The project ----------------------------------------------------------------------------------------------------


class Project:
    """The project at `root`: the client trees present there and the state of each locked path."""

    def __init__(self, *, root: Path) -> None:
        self.root = root

    def present_trees(self) -> Tuple[str, ...]:
        """The `tree` value of each client tree whose directory exists at the root (`claude`, `kiro`), in the order
        of `layout.TREE_DIRS`."""
        return tuple(tree for tree, directory in TREE_DIRS.items() if (self.root / directory).is_dir())

    def state_of(self, *, path: str, digest: str) -> str:
        """`STATE_MISSING` when no file is at the install path `path`, `STATE_SAME` when the digest of its bytes, each
        CR LF read as LF, is `digest`, and `STATE_DIFFERS` otherwise. A target `target_on_disk` refuses raises."""
        target = target_on_disk(root=self.root, path=path)
        if not target.is_file():
            return STATE_MISSING
        try:
            data = target.read_bytes()
        except OSError as error:
            raise InstallerError(message=f"{path!r} cannot be read: {_reason(error=error)}") from None
        return STATE_SAME if checksums.digest(data=data) == digest else STATE_DIFFERS


# --- The branch rule (design D2) ------------------------------------------------------------------------------------


def _is_calendar_date(*, year: str, month: str, day: str) -> bool:
    """The digits name a date `datetime.date` accepts."""
    try:
        date(year=int(year), month=int(month), day=int(day))
    except ValueError:
        return False
    return True


def _is_hand_run(*, rest: str) -> bool:
    """`rest`, a branch name after the prefix, is `<YYYYMMDD>` or `<YYYYMMDD>-<N>` with a calendar date and `N` of
    `LOWEST_COUNTER` or more."""
    match = HAND_RUN_RE.fullmatch(string=rest)
    if match is None:
        return False
    year, month, day, counter = match.groups()
    if counter is not None and int(counter) < LOWEST_COUNTER:
        return False
    return _is_calendar_date(year=year, month=month, day=day)


class BranchRule:
    """D2's branches for `apply --release <release>`, `release` a tag `release_tag_key` has accepted."""

    def __init__(self, *, release: str) -> None:
        self.release = release

    def accepts(self, *, branch: Optional[str]) -> bool:
        """`branch` is `framework-update-<release>` or the hand-run form; None (a detached HEAD) is refused."""
        if branch is None or not branch.startswith(BRANCH_PREFIX):
            return False
        rest = branch[len(BRANCH_PREFIX) :]
        return rest == self.release or _is_hand_run(rest=rest)


# --- The writer (design D12) ----------------------------------------------------------------------------------------


class FileWriter:
    """Writes and deletes install paths below `root`; `written` lists the paths written, in order."""

    def __init__(self, *, root: Path) -> None:
        self.root = root
        self.written: List[str] = []

    def write(self, *, path: str, data: bytes, executable: bool) -> None:
        """`data` into the install path `path` through `write_atomically`, then mode 0o755 when `executable` is true
        and 0o644 otherwise, then `path` listed in `written`."""
        target = target_on_disk(root=self.root, path=path)
        try:
            framework_settings.write_atomically(path=target, data=data, name=path)
        except framework_settings.SettingsError as error:
            raise InstallerError(message=error.message, details=error.details) from None
        try:
            self._set_mode(target=target, path=path, executable=executable)
        finally:
            self.written.append(path)  # its bytes are in place, so it is named even when its mode cannot be set

    def delete(self, *, path: str) -> None:
        """Remove the file at the install path `path`."""
        target = target_on_disk(root=self.root, path=path)
        try:
            target.unlink()
        except OSError as error:
            raise InstallerError(message=f"{path!r} cannot be deleted: {_reason(error=error)}") from None

    def _set_mode(self, *, target: Path, path: str, executable: bool) -> None:
        mode = MODE_EXECUTABLE if executable else MODE_PLAIN
        try:
            os.chmod(path=target, mode=mode)
        except OSError as error:
            reason = _reason(error=error)
            raise InstallerError(message=f"{path!r}: its mode cannot be set to {mode:o}: {reason}") from None
