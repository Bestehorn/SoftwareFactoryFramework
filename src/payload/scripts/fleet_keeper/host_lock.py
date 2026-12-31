"""The host lock: one keeper per host root (issue #107, AC-1.1, AC-1.2, design D5).

``HostLock(path=...)`` is a context manager over the host lock file, ``HostPaths.lock``
(``fleet/host/keeper.lock``). Entry opens the file read-write, creating it owner-only (``os.open`` with
``os.O_RDWR | os.O_CREAT`` and mode ``0o600``), and makes one non-blocking attempt with ``suite_semaphore.try_lock``.
A refused attempt closes the descriptor and raises ``HostLockBusyError``, its message naming the lock file. Exit calls
``suite_semaphore.unlock`` and closes the descriptor.

The parent directory exists before entry: ``HostPaths.create_directories`` makes it (design D4), and this module
creates no directory. The ``OSError`` of ``os.open`` propagates. The lock file is dedicated and no process reads or
writes it, because on Windows the lock is mandatory for other handles ("lock only a dedicated lock file, never a file
another process reads", ``suite_semaphore.try_lock``). The kernel releases the lock when the holder exits, so a keeper
that is killed leaves no stale lock and nothing checks a PID (``suite_semaphore`` module docstring and ``selftest``).
The descriptor ``os.open`` answers is not inherited by a child process (PEP 446), so a process the keeper starts never
holds the lock.

``keep`` and ``tick`` map ``HostLockBusyError`` to one log line naming the lock file and ``EXIT_BUSY``, the value of
``suite_semaphore.EXIT_BUSY`` (design D5). ``suite_semaphore`` is imported by name from the scripts directory, which
the keeper's entry script places first on ``sys.path`` (design D1). Standard library only, Python 3.9.
"""

from __future__ import annotations

import os
from pathlib import Path
from types import TracebackType
from typing import Optional, Type

import suite_semaphore

from fleet_keeper.errors import HostLockBusyError

#: The mode of a lock file the entry creates: owner read and write only (design D5).
LOCK_FILE_MODE = 0o600
#: The flags of the entry's open: read-write, the file created where none is.
LOCK_OPEN_FLAGS = os.O_RDWR | os.O_CREAT
#: The refusal's message, naming the lock file.
BUSY_MESSAGE = "{path}: another keeper holds the host lock"


class HostLock:
    """The host lock on the dedicated file `path`, held from entry to exit (design D5). Entry raises
    ``HostLockBusyError`` when another holder has the lock, and the ``OSError`` of ``os.open`` when the file cannot be
    opened."""

    def __init__(self, *, path: Path) -> None:
        self.path = path
        self._descriptor: Optional[int] = None

    def __enter__(self) -> HostLock:
        descriptor = os.open(path=str(self.path), flags=LOCK_OPEN_FLAGS, mode=LOCK_FILE_MODE)
        try:
            locked = suite_semaphore.try_lock(fd=descriptor)
        except BaseException:
            os.close(fd=descriptor)
            raise
        if not locked:
            os.close(fd=descriptor)
            raise HostLockBusyError(message=BUSY_MESSAGE.format(path=self.path))
        self._descriptor = descriptor
        return self

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc_value: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> None:
        descriptor = self._descriptor
        if descriptor is None:
            return
        self._descriptor = None
        try:
            suite_semaphore.unlock(fd=descriptor)
        finally:
            os.close(fd=descriptor)
