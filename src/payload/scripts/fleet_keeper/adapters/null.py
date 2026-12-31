"""The null OS adapter: legs that start nothing, for tests (issue #107, AC-5.4, design D12).

``PLATFORMS`` and ``OS_NAMES`` are both empty, so ``adapter.select_adapter`` never chooses this adapter; a test builds
``NullAdapter()`` directly and hands it to the leg table or the loop.

``NullAdapter.spawn(*, command)`` starts no process: it answers a new running ``NullProcess``, each with its own
``int`` pid. ``NullAdapter.terminate(*, process)`` ends nothing. Both record their call in ``NullAdapter.calls``, in
the order made, as a pair: ``("spawn", command)`` or ``("terminate", process)``, the command or process itself.

``NullProcess.complete(*, exit_code)`` is the leg's exit: from then on ``poll()`` answers `exit_code` and ``wait()``,
which blocks until then, returns it. A process ends once; a second ``complete`` changes nothing. Both classes are safe
to call from several threads, as the leg table's watcher threads call them. Standard library only, Python 3.9.
"""

from __future__ import annotations

import itertools
import threading
from typing import List, Optional, Tuple

from fleet_keeper.adapter import LegCommand, LegProcess, OsAdapter

#: The adapter's discovery key, ``NullAdapter.NAME``.
ADAPTER_NAME = "null"
#: No ``sys.platform`` and no ``os.name``: ``select_adapter`` never chooses this adapter.
PLATFORMS: Tuple[str, ...] = ()
OS_NAMES: Tuple[str, ...] = ()
#: The verbs of ``NullAdapter.calls``.
CALL_SPAWN = "spawn"
CALL_TERMINATE = "terminate"
#: The pid of the first ``NullProcess`` an adapter answers; each later one counts up.
FIRST_PID = 1


class NullProcess(LegProcess):
    """A leg that runs until ``complete`` is called: no process stands behind it."""

    def __init__(self, *, pid: int) -> None:
        self._pid = pid
        self._exit_code: Optional[int] = None
        self._ended = threading.Condition()

    @property
    def pid(self) -> int:
        """The pid ``NullAdapter`` gave this leg."""
        return self._pid

    def complete(self, *, exit_code: int) -> None:
        """The leg exits with `exit_code`, ending every ``wait``; a leg that has exited already is left as it is."""
        with self._ended:
            if self._exit_code is None:
                self._exit_code = exit_code
            self._ended.notify_all()

    def wait(self) -> int:
        """The exit code ``complete`` gave, once it was called; blocks until then."""
        with self._ended:
            while self._exit_code is None:
                self._ended.wait()
            return self._exit_code

    def poll(self) -> Optional[int]:
        """The exit code ``complete`` gave, or None before it was called."""
        with self._ended:
            return self._exit_code


class NullAdapter(OsAdapter):
    """An adapter that starts and ends nothing and records each call in ``calls`` (design D12)."""

    NAME = ADAPTER_NAME

    def __init__(self) -> None:
        self.calls: List[Tuple[str, object]] = []
        self._lock = threading.Lock()
        self._pids = itertools.count(start=FIRST_PID)

    def spawn(self, *, command: LegCommand) -> LegProcess:
        """A new running ``NullProcess``; ``("spawn", command)`` recorded."""
        with self._lock:
            self.calls.append((CALL_SPAWN, command))
            return NullProcess(pid=next(self._pids))

    def terminate(self, *, process: LegProcess) -> None:
        """Nothing ended; ``("terminate", process)`` recorded."""
        with self._lock:
            self.calls.append((CALL_TERMINATE, process))


ADAPTER = NullAdapter
