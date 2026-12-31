"""The leg table: the legs the keeper started, each watched until it exits (issue #107, AC-2.2, design D12).

``LegTable(*, adapter, on_exit)`` starts legs through ``adapter``, the ``OsAdapter`` that ``adapter.select_adapter``
chose, or None when no adapter serves this platform:

* ``start(*, session_id, project, command)`` spawns ``command`` through the adapter, lists the leg in ``running()``
  and starts a daemon watcher thread for it, then answers the leg's ``LegProcess``. With no adapter it raises
  ``NoAdapterError`` and starts nothing.
* The watcher waits for the leg's exit, takes the leg out of ``running()`` and then calls
  ``on_exit(leg_exit=LegExit(session_id, project, exit_code, ended_at))``, ``ended_at`` the exit's time as
  ``hooklib.utc_stamp`` writes it (``hooklib.HEARTBEAT_FORMAT``, UTC). So a reader told of an exit no longer sees its
  leg running. ``on_exit`` runs on the watcher thread: ``loop.Keeper.leg_exited`` queues the exit and sets the loop's
  wake event (design D12), and the next tick is a forge pass (AC-2.2).
* ``running()`` answers the legs started and not yet exited, in the order started, each a ``RunningLeg`` with
  ``session_id``, ``project`` and ``process``.
* ``terminate(*, session_id)`` hands each running leg of ``session_id`` to the adapter's ``terminate``; a session with
  no running leg is left alone, its exit reported already. The leg stays listed until its watcher sees it exit.

The table is safe to call from several threads: the tick thread starts legs while watcher threads take them out. K1
starts no leg; K2 #110 and K3 #112 call ``tick.legs.start``. ``hooklib`` is imported by name: the keeper's entry script
places the hooks directory of its own copy on ``sys.path`` (design D3). Standard library only, Python 3.9.
"""

from __future__ import annotations

import functools
import logging
import os
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Protocol, Tuple

import hooklib
from fleet_keeper.adapter import LegCommand, LegProcess, OsAdapter
from fleet_keeper.errors import NoAdapterError

#: The name of a leg's watcher thread.
WATCHER_NAME = "leg-watcher-{session_id}"
NO_ADAPTER = "no OS adapter serves sys.platform {platform!r} (os.name {os_name!r}): the leg {session_id} cannot start"
LOG_EXITED = "leg %s of %s exited with %s"

logger = logging.getLogger(name=__name__)


@dataclass(frozen=True)
class LegExit:
    """A leg's exit: its session id, its project, its exit code and when it ended, a ``hooklib.HEARTBEAT_FORMAT``
    stamp in UTC (design D12)."""

    session_id: str
    project: Path
    exit_code: int
    ended_at: str


@dataclass(frozen=True, eq=False)
class RunningLeg:
    """A leg ``LegTable`` started that has not exited: its session id, its project and its process. Two entries are
    the same only when they are one object."""

    session_id: str
    project: Path
    process: LegProcess


class ExitHandler(Protocol):
    """What ``LegTable`` calls with each leg's exit, on the leg's watcher thread."""

    def __call__(self, *, leg_exit: LegExit) -> None:
        """`leg_exit` reported."""
        ...


class LegTable:
    """The legs started through `adapter` (None: no adapter serves this platform), each reported to `on_exit` once it
    exits (design D12)."""

    def __init__(self, *, adapter: Optional[OsAdapter], on_exit: ExitHandler) -> None:
        self.adapter = adapter
        self.on_exit = on_exit
        self._legs: List[RunningLeg] = []
        self._lock = threading.Lock()

    def start(self, *, session_id: str, project: Path, command: LegCommand) -> LegProcess:
        """`command` spawned as the leg of `session_id` in `project`, listed and watched; raises ``NoAdapterError``
        when no adapter serves this platform."""
        if self.adapter is None:
            raise NoAdapterError(
                message=NO_ADAPTER.format(platform=sys.platform, os_name=os.name, session_id=session_id)
            )
        process = self.adapter.spawn(command=command)
        leg = RunningLeg(session_id=session_id, project=project, process=process)
        with self._lock:
            self._legs.append(leg)
        watcher = threading.Thread(
            target=functools.partial(self._watch, leg=leg),
            name=WATCHER_NAME.format(session_id=session_id),
            daemon=True,
        )
        watcher.start()
        return process

    def running(self) -> Tuple[RunningLeg, ...]:
        """The legs started and not yet exited, in the order started."""
        with self._lock:
            return tuple(self._legs)

    def terminate(self, *, session_id: str) -> None:
        """Each running leg of `session_id` handed to the adapter's ``terminate``; none running, nothing done."""
        with self._lock:
            legs = [leg for leg in self._legs if leg.session_id == session_id]
        if self.adapter is None:
            return
        for leg in legs:
            self.adapter.terminate(process=leg.process)

    def _watch(self, *, leg: RunningLeg) -> None:
        """`leg` waited for, taken out of the table, and its exit given to ``on_exit``."""
        exit_code = leg.process.wait()
        ended_at = hooklib.utc_stamp()
        with self._lock:
            self._legs = [entry for entry in self._legs if entry is not leg]
        logger.debug(LOG_EXITED, leg.session_id, leg.project, exit_code)
        self.on_exit(
            leg_exit=LegExit(session_id=leg.session_id, project=leg.project, exit_code=exit_code, ended_at=ended_at)
        )
