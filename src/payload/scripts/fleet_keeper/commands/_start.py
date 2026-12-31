"""The start-up and the stop path ``keep`` and ``tick`` share (issue #107, AC-1.1 to AC-1.5, AC-2.8, AC-2.9, AC-3.4,
AC-5.1, UB-5, design D4 to D6 and D14 steps 1 to 9).

A private helper of the verbs: its name starts with ``_``, so discovery never takes it for a command (design D2).
``start(context=..., verb=...)`` runs, in order:

1. The host root is the ``cli.CommandContext``'s: ``cli.main`` resolved it (design D4) and answered ``EXIT_FAILED``
   for an unavailable one before this module runs.
2. ``config.load_config`` of ``HostPaths.config``, before anything is written and before any lock: a
   ``ConfigError`` propagates, and ``cli.main`` logs each of its details (the file and the member) and answers
   ``EXIT_FAILED`` (AC-3.4).
3. ``HostPaths.create_directories`` (design D4); then, when ``Path.cwd() / ".git"`` is a directory (a main checkout:
   a linked worktree's ``.git`` is a file), ``registry.register`` of the working directory (AC-1.3).
4. Unless the run is delegated (``--delegated``, ``CommandContext.delegated``): the own copy is ``release.copy_of`` of
   the running copy's root (``scripts_dir.parent``), the candidates are the copies of the available registered
   projects' framework roots, and when ``release.highest`` chooses another copy, ``release.delegate`` runs it with the
   arguments as given and its exit code is answered: no lock is taken and nothing more is written (design D6,
   AC-1.4). ``release.delegate`` logs the delegation itself. A delegated run never delegates (AC-1.5).
5. Discovery of ``fleet_keeper.stages``, ``fleet_keeper.adapters``, ``fleet_keeper.forges`` and
   ``fleet_keeper.runtimes`` with their contracts (design D2), and ``adapter.select_adapter``'s module built into the
   adapter (None where no module serves this platform).
6. ``host_lock.HostLock`` of ``HostPaths.lock``: a ``HostLockBusyError`` is one WARNING line naming the lock file and
   answers ``cli.EXIT_BUSY``, before any heartbeat or status snapshot is written (AC-1.1).
7. ``loop.Keeper`` with ``loop.SystemClock()``, both looked up on ``loop`` when start-up runs, the status snapshot in
   ``mode: running``, and ``loop.install_stop_handlers`` with this module's ``signal``, also read when start-up runs
   (SIGINT, SIGTERM and, where defined, SIGBREAK stop the keeper).
8. The verb: ``keep`` runs ``Keeper.run``, ``tick`` ``Keeper.run_one``, and answers its exit code.
9. The stop path: ``Keeper.shut_down`` (a running tick expired and joined for at most its remaining deadline, the
   heartbeat removed, the snapshot in ``mode: stopped``), then the host lock left. An ``Exception`` that escapes the
   verb is logged and takes the same path, answering ``cli.EXIT_FAILED``.

When the own copy's root holds no ``scripts/fleet.py`` (``release.copy_of`` answers None, a copy outside the
``scripts`` layout), the running copy counts as a copy without a release, so any copy that names one is newer.
Creating the host directories, opening the lock file and starting a newer copy can fail with ``OSError``; each is
raised as a ``KeeperError`` naming the path, which ``cli.main`` logs and answers ``EXIT_FAILED``.

Start-up writes only under the host root's ``fleet`` directory (the directories, the project record, the heartbeat
and the snapshot); the stages write each served project's fleet state (UB-5). Start and stop are logged at INFO, each
line naming the ``keeper_id``. Standard library only.
"""

from __future__ import annotations

import logging
import signal
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Protocol

from fleet_keeper import discovery, loop, registry, release, snapshot
from fleet_keeper.adapter import OsAdapter, check_adapter_module, select_adapter
from fleet_keeper.cli import EXIT_BUSY, EXIT_FAILED, CommandContext
from fleet_keeper.config import KeeperConfig, load_config
from fleet_keeper.discovery import Discovered
from fleet_keeper.errors import HostLockBusyError, KeeperError
from fleet_keeper.forge import check_forge_module
from fleet_keeper.host_lock import HostLock
from fleet_keeper.runtime import check_runtime_module
from fleet_keeper.stage import check_stage_module

logger = logging.getLogger(name=__name__)

# --- The discovered packages (design D2) ----------------------------------------------------------------------------
STAGES_PACKAGE = "fleet_keeper.stages"
ADAPTERS_PACKAGE = "fleet_keeper.adapters"
FORGES_PACKAGE = "fleet_keeper.forges"
RUNTIMES_PACKAGE = "fleet_keeper.runtimes"

# --- Messages -------------------------------------------------------------------------------------------------------
DIRECTORIES_FAILED = "{root}: the host directories could not be created: {kind}: {error}"
LOCK_FAILED = "{path}: the host lock file could not be opened: {kind}: {error}"
DELEGATION_FAILED = "{script}: the newer copy could not be started: {kind}: {error}"
LOG_BUSY = "%s"
LOG_STARTED = "keeper %s started: host root %s, copy %s, release %s, adapter %s"
LOG_STOPPED = "keeper %s stopped: exit code %s"
LOG_ESCAPED = "keeper %s: %s escaped the loop: %s"


class KeeperVerb(Protocol):
    """What a verb does with the keeper start-up built (design D14 step 8): runs it and answers the exit code."""

    def __call__(self, *, keeper: loop.Keeper) -> int:
        """`keeper` run as the verb runs it; the exit code."""
        ...


@dataclass(frozen=True)
class Plugins:
    """What discovery found for one start (design D2, D14 step 5): the stages, the adapter built from the module
    ``select_adapter`` chose (None without one), the forges and the runtimes."""

    stages: Discovered
    adapter: Optional[OsAdapter]
    forges: Discovered
    runtimes: Discovered


def prepare_host(*, context: CommandContext) -> None:
    """The host directories created and, from a main checkout, the working directory registered (design D4, D14 step
    3). Raises ``KeeperError`` naming the host root when a directory cannot be created."""
    try:
        context.host_paths.create_directories()
    except OSError as error:
        message = DIRECTORIES_FAILED.format(root=context.host_root, kind=type(error).__name__, error=error)
        raise KeeperError(message=message) from error
    directory = Path.cwd()
    if (directory / registry.GIT_DIRNAME).is_dir():
        registry.register(paths=context.host_paths, directory=directory)


def own_copy(*, scripts_dir: Path) -> release.Copy:
    """The running copy: ``release.copy_of`` of its root, or a copy without a release when that root holds no
    ``scripts/fleet.py``."""
    own = release.copy_of(root=scripts_dir.parent)
    if own is not None:
        return own
    return release.Copy(root=scripts_dir.parent, scripts_dir=scripts_dir, release=None)


def newer_copy(*, context: CommandContext) -> Optional[release.Copy]:
    """The copy ``release.highest`` chooses among the own copy and the copies of the available registered projects'
    framework roots when it is not the own copy, else None (design D6, D14 step 4)."""
    own = own_copy(scripts_dir=context.scripts_dir)
    candidates: List[release.Copy] = []
    for project in registry.projects(paths=context.host_paths).projects:
        if not project.available:
            continue
        candidate = release.copy_of(root=project.framework_root)
        if candidate is not None:
            candidates.append(candidate)
    chosen = release.highest(own=own, candidates=candidates)
    return None if chosen is own else chosen


def delegated_exit(*, copy: release.Copy, argv: List[str]) -> int:
    """The exit code of `copy` run with ``--delegated`` and `argv` (design D6). Raises ``KeeperError`` naming its
    entry script when it cannot be started."""
    try:
        return release.delegate(copy=copy, argv=argv)
    except OSError as error:
        message = DELEGATION_FAILED.format(script=copy.script, kind=type(error).__name__, error=error)
        raise KeeperError(message=message) from error


def discover_plugins() -> Plugins:
    """The stages, the adapter, the forges and the runtimes of this start (design D2, D12, D14 step 5)."""
    adapters = discovery.discover(package=ADAPTERS_PACKAGE, check=check_adapter_module)
    chosen = select_adapter(discovered=adapters)
    return Plugins(
        stages=discovery.discover(package=STAGES_PACKAGE, check=check_stage_module),
        adapter=None if chosen is None else chosen.ADAPTER(),
        forges=discovery.discover(package=FORGES_PACKAGE, check=check_forge_module),
        runtimes=discovery.discover(package=RUNTIMES_PACKAGE, check=check_runtime_module),
    )


def run_keeper(*, context: CommandContext, config: KeeperConfig, plugins: Plugins, verb: KeeperVerb) -> int:
    """Under the host lock: the ``Keeper`` built, the snapshot in ``mode: running``, the stop handlers installed, the
    verb run and the stop path taken, an escaped ``Exception`` answering ``EXIT_FAILED`` (design D14 steps 7 to 9)."""
    keeper = loop.Keeper(
        context=context,
        config=config,
        clock=loop.SystemClock(),
        adapter=plugins.adapter,
        stages=plugins.stages,
        forges=plugins.forges,
        runtimes=plugins.runtimes,
    )
    keeper.write_snapshot(mode=snapshot.MODE_RUNNING)
    loop.install_stop_handlers(keeper=keeper, signal_module=signal)
    adapter_name = None if plugins.adapter is None else plugins.adapter.NAME
    logger.info(LOG_STARTED, keeper.keeper_id, context.host_root, keeper.copy, keeper.release, adapter_name)
    try:
        code = verb(keeper=keeper)
    except Exception as error:  # whatever escapes the loop takes the stop path and fails the run (design D14 step 9)
        logger.exception(LOG_ESCAPED, keeper.keeper_id, type(error).__name__, error)
        code = EXIT_FAILED
    finally:
        keeper.shut_down()
    logger.info(LOG_STOPPED, keeper.keeper_id, code)
    return code


def start(*, context: CommandContext, verb: KeeperVerb) -> int:
    """D14's start-up of ``keep`` and ``tick``, the module docstring's steps 2 to 9, and the exit code: a newer copy's
    when it delegates, ``EXIT_BUSY`` when another keeper holds the host lock, else the verb's."""
    config = load_config(path=context.host_paths.config)
    prepare_host(context=context)
    if not context.delegated:
        newer = newer_copy(context=context)
        if newer is not None:
            return delegated_exit(copy=newer, argv=list(context.argv))
    plugins = discover_plugins()
    with ExitStack() as held:
        try:
            held.enter_context(cm=HostLock(path=context.host_paths.lock))
        except HostLockBusyError as error:
            logger.warning(LOG_BUSY, error.message)
            return EXIT_BUSY
        except OSError as error:
            message = LOCK_FAILED.format(path=context.host_paths.lock, kind=type(error).__name__, error=error)
            raise KeeperError(message=message) from error
        return run_keeper(context=context, config=config, plugins=plugins, verb=verb)
