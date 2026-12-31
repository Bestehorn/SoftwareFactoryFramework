"""The keeper's host paths and a project's fleet state directory (issue #107, design D4 and D10 step 1).

``HostPaths(root=...)`` builds every path under the host root from the fleet layout of ``hooklib``
(``hooklib.FLEET_DIRNAME`` and ``FLEET_HOST_DIRNAME``), so the layout of issue #104 keeps one definition:

* ``heartbeat``: ``fleet/host/heartbeat.json``, the path ``hooklib.fleet_heartbeat_path`` answers, which the keeper
  writes at each tick start and the gates read;
* ``lock``: ``fleet/host/keeper.lock``, the dedicated file the host lock locks, never read or written;
* ``status``: ``fleet/host/status.json``, the status snapshot;
* ``config``: ``fleet/host/config.json``, the host config the keeper reads at start;
* ``condition_file(name=...)``: ``fleet/host/<name>``, the STOP, DRAIN and PAUSE files the keeper reads and never
  writes; the names are the keeper's own constants, never an answer of the forge;
* ``project_record(directory=...)``: ``fleet/projects/<key>.json``, a registered project's record, its key the
  SHA-256 hex of the UTF-8 bytes of the path string as given (the registry gives a resolved path).

``create_directories()`` creates each missing level from the host root down: the root, ``fleet``, ``fleet/host`` and
``fleet/projects``, one ``Path.mkdir`` per missing level, each with ``mode=0o700``, because ``Path.mkdir`` with
``parents`` creates the parents "with the default permissions without taking mode into account"
(docs.python.org/3.9/library/pathlib.html). The mode makes a level owner-only on POSIX. On Windows it does so only
under an interpreter whose ``os.mkdir`` handles ``0o700`` (docs.python.org/3/library/os.html#os.mkdir, "Changed in
version 3.13", also in the earlier branches' security releases that fixed CVE-2024-4030); under any other Windows
interpreter the mode is ignored and a level inherits its parent's access list, so a host root outside the user
profile is as writable as its parent. A level that is already a directory is not touched, so a second run makes no
call. The ``OSError`` of ``Path.mkdir`` propagates: a missing parent of the host root, or a level that exists and is
not a directory, raises it.

``project_state_dir(framework_root=...)`` is ``hooklib.agent_state_dir`` of a project's framework root plus
``fleet``: the agent-state directory the gates read, where the project-state stage keeps the project's issue cache
and event log (design D10 step 1).

Building a path reads and writes nothing; only ``create_directories`` touches the file system. ``hooklib`` is
imported by name: the keeper's entry script places the hooks directory of its own copy on ``sys.path`` before it
imports this package (design D3). Standard library only.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import hooklib

#: The host lock's file, the status snapshot and the host config, each in ``fleet/host`` (design D4).
LOCK_FILENAME = "keeper.lock"
STATUS_FILENAME = "status.json"
CONFIG_FILENAME = "config.json"
#: The directory of the project records, in ``fleet``, and the suffix of a record's file name (design D4).
PROJECTS_DIRNAME = "projects"
RECORD_SUFFIX = ".json"
#: The encoding of the path string whose SHA-256 hex names a project record.
RECORD_KEY_ENCODING = "utf-8"
#: The mode of every directory ``create_directories`` makes: owner-only on POSIX, and on Windows only where
#: ``os.mkdir`` handles ``0o700`` (the module docstring).
DIRECTORY_MODE = 0o700
#: The fleet state directory under a project's agent-state directory (design D10 step 1).
PROJECT_STATE_DIRNAME = "fleet"


def record_key(*, directory: Path) -> str:
    """The key of `directory`'s project record: the SHA-256 hex of the UTF-8 bytes of its path string (design D4)."""
    hasher = hashlib.sha256()
    hasher.update(str(directory).encode(encoding=RECORD_KEY_ENCODING))  # a hash object's update takes it positionally
    return hasher.hexdigest()


@dataclass(frozen=True)
class HostPaths:
    """Every keeper path under the host root `root` (design D4). Building one reads and writes nothing."""

    root: Path

    @property
    def fleet_dir(self) -> Path:
        """``<root>/fleet``, the directory every keeper path lies under."""
        return self.root / hooklib.FLEET_DIRNAME

    @property
    def host_dir(self) -> Path:
        """``<root>/fleet/host``: the heartbeat, the lock, the status snapshot, the config and the condition files."""
        return self.fleet_dir / hooklib.FLEET_HOST_DIRNAME

    @property
    def projects_dir(self) -> Path:
        """``<root>/fleet/projects``: one record per registered project."""
        return self.fleet_dir / PROJECTS_DIRNAME

    @property
    def heartbeat(self) -> Path:
        """``<root>/fleet/host/heartbeat.json``, as ``hooklib.fleet_heartbeat_path`` builds it."""
        return hooklib.fleet_heartbeat_path(host_root=self.root)

    @property
    def lock(self) -> Path:
        """``<root>/fleet/host/keeper.lock``, the host lock's dedicated file."""
        return self.host_dir / LOCK_FILENAME

    @property
    def status(self) -> Path:
        """``<root>/fleet/host/status.json``, the status snapshot."""
        return self.host_dir / STATUS_FILENAME

    @property
    def config(self) -> Path:
        """``<root>/fleet/host/config.json``, the host config."""
        return self.host_dir / CONFIG_FILENAME

    @property
    def directories(self) -> Tuple[Path, ...]:
        """The directories ``create_directories`` makes, each after its parent: the root, ``fleet``, ``fleet/host``
        and ``fleet/projects``."""
        return (self.root, self.fleet_dir, self.host_dir, self.projects_dir)

    def condition_file(self, *, name: str) -> Path:
        """``<root>/fleet/host/<name>``, the host condition file `name` (STOP, DRAIN or PAUSE, design D9)."""
        return self.host_dir / name

    def project_record(self, *, directory: Path) -> Path:
        """``<root>/fleet/projects/<key>.json``, the record of the project `directory`, keyed by ``record_key``."""
        return self.projects_dir / f"{record_key(directory=directory)}{RECORD_SUFFIX}"

    def create_directories(self) -> None:
        """Each of ``directories`` that is not a directory yet, made from the host root down with one ``Path.mkdir``
        of ``mode=0o700``; a level that is a directory is left alone. Raises the ``OSError`` of ``Path.mkdir``."""
        for directory in self.directories:
            if not directory.is_dir():
                directory.mkdir(mode=DIRECTORY_MODE, exist_ok=True)


def project_state_dir(*, framework_root: Path) -> Path:
    """``hooklib.agent_state_dir`` of the project's framework root plus ``fleet`` (design D10 step 1)."""
    return hooklib.agent_state_dir(directory=framework_root) / PROJECT_STATE_DIRNAME
