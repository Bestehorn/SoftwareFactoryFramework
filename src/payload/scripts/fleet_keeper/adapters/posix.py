"""The POSIX OS adapter: a leg is a process group it starts and kills whole (issue #107, AC-5.4, design D12).

``PLATFORMS`` is empty and ``OS_NAMES`` is ``("posix",)``, so ``adapter.select_adapter`` chooses this adapter on every
POSIX system by ``os.name`` alone.

``PosixAdapter.spawn(*, command)`` opens ``command.stream_path`` for binary writing and calls ``subprocess.Popen`` with
the argument vector as a list, ``cwd=command.cwd``, ``stdin=DEVNULL``, standard output into the stream file,
``stderr=STDOUT`` and ``start_new_session=True``, and no ``env``: "the setsid() system call will be made in the child
process" (subprocess documentation), and after ``setsid`` "its process group ID is made the same as its process ID"
(man7.org/linux/man-pages/man2/setsid.2.html), so the leg and everything it starts form the group whose id is the
leg's pid. The stream file is closed in the keeper once ``Popen`` returns; the leg writes through its own copy of the
descriptor. No shell runs: the argument vector is the worker runtime's, never a string.

``PosixAdapter.terminate(*, process)`` calls ``process.poll()`` and, only while it answers None,
``os.killpg(process.pid, signal.SIGKILL)``: "Send the signal sig to the process group pgid"
(docs.python.org/3.9/library/os.html). The poll is the one ``Popen.send_signal`` makes (bpo-38630): once the leg's
watcher has reaped it, its pid may be reused, and a kill then would reach a group that is not the leg's.
``ProcessLookupError`` means the group is gone, and is absorbed. ``subprocess.Popen``, ``os.killpg`` and
``signal.SIGKILL`` are looked up when called, ``os.killpg`` and ``signal.SIGKILL`` with ``getattr``, because Windows
defines neither: the module imports there, and discovery lists it, though it is never chosen there.
``PosixProcess`` wraps the ``Popen`` object as an ``adapter.LegProcess``. Standard library only, Python 3.9.
"""

from __future__ import annotations

import logging
import os
import signal
import subprocess  # nosec B404  # the keeper's own leg command, a fixed argv list, never a shell
from typing import Optional, Tuple

from fleet_keeper.adapter import LegCommand, LegProcess, OsAdapter

#: The adapter's discovery key, ``PosixAdapter.NAME``.
ADAPTER_NAME = "posix"
#: ``sys.platform`` values this adapter serves by name: none, it is chosen by ``os.name``.
PLATFORMS: Tuple[str, ...] = ()
OS_NAMES: Tuple[str, ...] = ("posix",)
#: The members looked up when called, because Windows defines neither.
ATTRIBUTE_KILLPG = "killpg"
ATTRIBUTE_SIGKILL = "SIGKILL"
#: The mode the leg's stream file is opened in: binary writing, truncating an earlier stream.
STREAM_MODE = "wb"
LOG_GROUP_GONE = "the process group %s is gone already"

logger = logging.getLogger(name=__name__)


class PosixProcess(LegProcess):
    """A leg started by ``PosixAdapter``: the ``Popen`` object of its group's leader."""

    def __init__(self, *, child: subprocess.Popen[bytes]) -> None:
        self._child = child

    @property
    def pid(self) -> int:
        """The leader's process id, which is the group's id."""
        return self._child.pid

    def wait(self) -> int:
        """The leader's exit code, once it has exited."""
        return self._child.wait()

    def poll(self) -> Optional[int]:
        """The leader's exit code, or None while it runs."""
        return self._child.poll()


class PosixAdapter(OsAdapter):
    """Legs as process groups: each started in a new session, killed by its group (design D12)."""

    NAME = ADAPTER_NAME

    def spawn(self, *, command: LegCommand) -> LegProcess:
        """`command` started in a new session, its standard output and error streaming into its stream file."""
        with command.stream_path.open(mode=STREAM_MODE) as stream:
            child = subprocess.Popen(  # nosec B603  # the runtime's leg argv as a list, no shell
                args=list(command.argv),
                cwd=command.cwd,
                stdin=subprocess.DEVNULL,
                stdout=stream,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        return PosixProcess(child=child)

    def terminate(self, *, process: LegProcess) -> None:
        """SIGKILL to `process`'s group while `process` has not exited; a group that is gone is left alone."""
        if process.poll() is not None:
            return
        killpg = getattr(os, ATTRIBUTE_KILLPG)
        sigkill = getattr(signal, ATTRIBUTE_SIGKILL)
        try:
            killpg(process.pid, sigkill)  # os.killpg takes its arguments positionally only
        except ProcessLookupError:
            logger.debug(LOG_GROUP_GONE, process.pid)


ADAPTER = PosixAdapter
