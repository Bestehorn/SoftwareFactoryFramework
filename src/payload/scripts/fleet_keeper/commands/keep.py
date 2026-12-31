"""``fleet.py keep``: the keeper of this host, ticking until it is stopped (issue #107, AC-1.1 to AC-1.5, AC-2.8, design
D14).

``run`` hands the start-up ``commands._start.start`` shares with ``tick`` (the config, the host directories and this
checkout's registration, the deferral to a newer copy, discovery, the host lock, the ``Keeper``, the ``running``
snapshot and the stop handlers) the verb ``keep_running``, which calls ``Keeper.run``: the tick loop on the main
thread until SIGINT, SIGTERM or, where defined, SIGBREAK asks it to stop. The stop path then removes the heartbeat,
writes the snapshot in ``mode: stopped`` and leaves the host lock, and ``keep`` exits ``cli.EXIT_OK`` (design D14 steps
8 and 9). A start that delegates exits with the newer copy's code; a busy host lock exits ``cli.EXIT_BUSY``. The verb
takes no option. Standard library only.
"""

from __future__ import annotations

import argparse

from fleet_keeper.cli import CommandContext
from fleet_keeper.commands import _start
from fleet_keeper.loop import Keeper

# --- The verb (design D14) ------------------------------------------------------------------------------------------
COMMAND = "keep"
HELP_KEEP = (
    "run the keeper of this host: register this checkout, defer to the newest installed copy, take the host lock and "
    "tick until stopped"
)


def keep_running(*, keeper: Keeper) -> int:
    """``keeper.run()``: ticks until a stop is requested; its exit code (design D14 step 8)."""
    return keeper.run()


def register(*, subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """The ``keep`` verb, without options, its handler ``run`` (design D2)."""
    parser = subparsers.add_parser(name=COMMAND, help=HELP_KEEP, description=HELP_KEEP)
    parser.set_defaults(handler=run)


def run(*, context: CommandContext, args: argparse.Namespace) -> int:
    """The keeper started on the context's host root and run until stopped; the exit code (design D14)."""
    return _start.start(context=context, verb=keep_running)
