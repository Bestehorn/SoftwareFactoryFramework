"""``fleet.py tick``: one forge-pass tick under the host lock (issue #107, AC-1.1 to AC-1.5, AC-2.9, design D14).

``run`` hands the start-up ``commands._start.start`` shares with ``keep`` (the config, the host directories and this
checkout's registration, the deferral to a newer copy, discovery, the host lock, the ``Keeper``, the ``running``
snapshot and the stop handlers) the verb ``tick_once``, which calls ``Keeper.run_one``: one tick that is a forge pass.
The stop path then removes the heartbeat, writes the snapshot in ``mode: stopped`` and leaves the host lock. ``tick``
exits ``cli.EXIT_OK`` when the tick's outcome was ``healthy`` and ``cli.EXIT_FAILED`` for any other outcome (design
D14 steps 8 and 9, AC-2.9). A start that delegates exits with the newer copy's code; a busy host lock exits
``cli.EXIT_BUSY``. The verb takes no option. Standard library only.
"""

from __future__ import annotations

import argparse

from fleet_keeper.cli import EXIT_FAILED, EXIT_OK, CommandContext
from fleet_keeper.commands import _start
from fleet_keeper.loop import Keeper, TickOutcome

# --- The verb (design D14) ------------------------------------------------------------------------------------------
COMMAND = "tick"
HELP_TICK = "run one forge-pass tick of the keeper under the host lock; exit 0 when it was healthy, 1 otherwise"


def tick_once(*, keeper: Keeper) -> int:
    """``keeper.run_one()``: one forge-pass tick; ``EXIT_OK`` when it was healthy, else ``EXIT_FAILED`` (design D14
    step 8)."""
    outcome = keeper.run_one()
    return EXIT_OK if outcome is TickOutcome.HEALTHY else EXIT_FAILED


def register(*, subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """The ``tick`` verb, without options, its handler ``run`` (design D2)."""
    parser = subparsers.add_parser(name=COMMAND, help=HELP_TICK, description=HELP_TICK)
    parser.set_defaults(handler=run)


def run(*, context: CommandContext, args: argparse.Namespace) -> int:
    """One forge-pass tick on the context's host root; ``EXIT_OK`` when it was healthy, else ``EXIT_FAILED`` (design
    D14)."""
    return _start.start(context=context, verb=tick_once)
