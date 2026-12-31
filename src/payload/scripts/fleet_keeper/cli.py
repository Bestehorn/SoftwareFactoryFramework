"""The keeper's command line (issue #107, AC-1, AC-2.7, design D2, D4, D14): the parser, ``CommandContext``, the exit
codes and ``main``.

``main(argv=..., hooks=..., scripts_dir=...)`` runs one verb and answers its exit code; ``fleet.py`` calls it with the
arguments after the script, the ``installed_hooks.InstalledHooks`` it loaded and its own scripts directory (design
D1). In order:

1. It discovers ``fleet_keeper.commands`` with ``check_command_module`` (design D2) and builds
   ``fleet.py [--host-root PATH] {verb} ...`` from the modules kept: each module's ``register(subparsers=...)`` adds
   its verb, whose parsed arguments carry ``handler``, the module's ``run``. A module discovery skips is absent from
   the parser and logged by discovery; one whose ``register`` raises is logged, left out and listed among the
   failures as discovery lists its own. The hidden option ``--delegated`` (``release.DELEGATED_OPTION``, its help
   ``argparse.SUPPRESS``) marks a run another copy delegated to, which never delegates again (design D6).
2. It parses `argv`. A usage error, a relative ``--host-root`` among them, is argparse's: it writes the usage to
   standard error and raises ``SystemExit`` with ``EXIT_USAGE``.
3. The host root (design D4): ``--host-root``, an absolute path, else ``hooklib.default_host_root()``, read from the
   module when called; ``hooklib.HostRootUnavailableError`` is logged and answers ``EXIT_FAILED``. Nothing is created
   under it here: ``keep`` and ``tick`` create the host directories, ``status`` creates none.
4. It calls the verb's ``run(context=CommandContext(...), args=...)`` and answers its code (None reads as
   ``EXIT_OK``). A ``KeeperError`` that escapes the verb is logged, one line per detail, and answers ``EXIT_FAILED``,
   or ``EXIT_BUSY`` for a ``HostLockBusyError`` (design D5).

``CommandContext`` is what a verb runs with: the hooks, the scripts directory of the running copy, the host root and
its ``paths.HostPaths``, whether the run is delegated, the arguments as given (which a delegation hands the newer
copy, design D6) and the commands' ``Discovered``, whose failures the status snapshot lists (design D15).

The exit codes (design D14): ``EXIT_OK`` 0, ``EXIT_FAILED`` 1, ``EXIT_USAGE`` 2 (argparse's) and ``EXIT_BUSY``, the
value of ``suite_semaphore.EXIT_BUSY`` (75). ``check_command_module(module=...)`` is the contract of a
``fleet_keeper.commands`` module (design D2): ``COMMAND`` a non-empty string, its discovery key and verb;
``register`` and ``run`` callable. It answers ``(COMMAND,)`` and raises a ``KeeperError`` naming the module and the
member it misses. The pattern is ``github_wrapper.py``'s ``_build_parser``: a discovered module registers its own
subcommand and names its handler. ``hooklib`` and ``suite_semaphore`` are imported by name: the keeper's entry script
places its scripts directory and the hooks directory of its own copy on ``sys.path`` (design D1, D3). Standard library
only.
"""

from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, List, Optional, Sequence, Tuple

import suite_semaphore

import hooklib
from fleet_keeper import discovery
from fleet_keeper.adapter import owner_name, required_member, text_member
from fleet_keeper.discovery import Discovered, DiscoveryFailure
from fleet_keeper.errors import HostLockBusyError, KeeperError
from fleet_keeper.installed_hooks import InstalledHooks
from fleet_keeper.paths import HostPaths
from fleet_keeper.release import DELEGATED_OPTION
from fleet_keeper.stage import callable_member

logger = logging.getLogger(name=__name__)

# --- Exit codes (design D14) ----------------------------------------------------------------------------------------
EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2  # argparse's own exit
EXIT_BUSY: int = suite_semaphore.EXIT_BUSY

# --- D2's command contract ------------------------------------------------------------------------------------------
COMMANDS_PACKAGE = "fleet_keeper.commands"
MEMBER_COMMAND = "COMMAND"
MEMBER_REGISTER = "register"
MEMBER_RUN = "run"

# --- The command line (design D4, D14) ------------------------------------------------------------------------------
PROGRAM = "fleet.py"
DESCRIPTION = "The fleet keeper: one process per host that ticks over the registered projects."
OPTION_HOST_ROOT = "--host-root"
DEST_HOST_ROOT = "host_root"
DEST_DELEGATED = "delegated"
DEST_VERB = "verb"
#: The parsed argument a verb's ``register`` sets to the verb's ``run``.
ATTRIBUTE_HANDLER = "handler"
HOST_ROOT_METAVAR = "PATH"
VERB_METAVAR = "VERB"
HELP_HOST_ROOT = "the host root, an absolute path; the default is ~/.sff"

# --- Messages -------------------------------------------------------------------------------------------------------
NOT_ABSOLUTE = "{path!r} is not an absolute path"
REGISTER_FAILED = "{kind}: {error}"
LOG_REGISTER_FAILED = "the command module %s was left out: its register raised %s"
LOG_NO_HANDLER = "the verb %s names no handler: its command module did not set one"
LOG_NO_HOST_ROOT = "no host root: %s"
LOG_DETAIL = "%s"


@dataclass(frozen=True)
class CommandContext:
    """What a verb runs with (design D14): the hooks, the running copy's scripts directory, the host root and its
    paths, whether this run was delegated, the arguments as given and the discovered commands."""

    hooks: InstalledHooks
    scripts_dir: Path
    host_root: Path
    host_paths: HostPaths
    delegated: bool
    argv: Tuple[str, ...]
    commands: Discovered


def check_command_module(*, module: ModuleType) -> Tuple[str, ...]:
    """D2's command contract: `module`'s ``COMMAND`` is a non-empty string and its ``register`` and ``run`` are
    callable. Answers ``(COMMAND,)``; raises ``KeeperError`` naming the module and the member it misses."""
    command = text_member(
        owner=owner_name(module=module),
        member=MEMBER_COMMAND,
        value=required_member(module=module, member=MEMBER_COMMAND),
    )
    callable_member(module=module, member=MEMBER_REGISTER)
    callable_member(module=module, member=MEMBER_RUN)
    return (command,)


def absolute_path(text: str) -> Path:
    """``--host-root``'s type: `text` as a ``Path`` when it is absolute; argparse reports the refusal as a usage
    error (design D4)."""
    path = Path(text)
    if not path.is_absolute():
        raise argparse.ArgumentTypeError(NOT_ABSOLUTE.format(path=text))
    return path


def registered(*, commands: Discovered, subparsers: Any) -> Discovered:
    """Each module of `commands` registered on `subparsers`; one whose ``register`` raises is logged and answered
    among the failures, as discovery answers a module it skipped."""
    kept: List[ModuleType] = []
    failures: List[DiscoveryFailure] = list(commands.failures)
    for module in commands.modules:
        try:
            module.register(subparsers=subparsers)
        except Exception as error:  # a command module's own code: its failure leaves out that verb alone
            logger.warning(LOG_REGISTER_FAILED, module.__name__, type(error).__name__)
            reason = REGISTER_FAILED.format(kind=type(error).__name__, error=error)
            failures.append(DiscoveryFailure(package=COMMANDS_PACKAGE, module=module.__name__, reason=reason))
            continue
        kept.append(module)
    return Discovered(modules=tuple(kept), failures=tuple(failures))


def build_parser(*, commands: Discovered) -> Tuple[argparse.ArgumentParser, Discovered]:
    """The keeper's parser: ``--host-root``, the hidden ``--delegated`` and one verb per command module of
    `commands`; answered with the commands as registered."""
    parser = argparse.ArgumentParser(prog=PROGRAM, description=DESCRIPTION)
    parser.add_argument(
        OPTION_HOST_ROOT,
        dest=DEST_HOST_ROOT,
        type=absolute_path,
        default=None,
        metavar=HOST_ROOT_METAVAR,
        help=HELP_HOST_ROOT,
    )
    parser.add_argument(DELEGATED_OPTION, dest=DEST_DELEGATED, action="store_true", help=argparse.SUPPRESS)
    subparsers = parser.add_subparsers(dest=DEST_VERB, required=True, metavar=VERB_METAVAR)
    return parser, registered(commands=commands, subparsers=subparsers)


def host_root(*, given: Optional[Path]) -> Path:
    """The host root: `given`, else ``hooklib.default_host_root()``, which raises
    ``hooklib.HostRootUnavailableError`` when the home directory cannot be resolved (design D4)."""
    if given is not None:
        return given
    default: Path = hooklib.default_host_root()
    return default


def report(*, error: KeeperError) -> None:
    """`error` logged, one line per detail."""
    for detail in error.details:
        logger.error(LOG_DETAIL, detail)


def run_verb(*, args: argparse.Namespace, context: CommandContext) -> int:
    """The parsed verb's handler called with `context`, and its exit code: None reads as ``EXIT_OK``; a
    ``HostLockBusyError`` answers ``EXIT_BUSY`` and any other ``KeeperError`` ``EXIT_FAILED``, each logged."""
    handler = getattr(args, ATTRIBUTE_HANDLER, None)
    if not callable(handler):
        logger.error(LOG_NO_HANDLER, getattr(args, DEST_VERB, None))
        return EXIT_FAILED
    try:
        code = handler(context=context, args=args)
    except HostLockBusyError as error:
        report(error=error)
        return EXIT_BUSY
    except KeeperError as error:
        report(error=error)
        return EXIT_FAILED
    return EXIT_OK if code is None else int(code)


def main(*, argv: Sequence[str], hooks: InstalledHooks, scripts_dir: Path) -> int:
    """Run the verb `argv` names and answer its exit code (design D14): a usage error raises argparse's
    ``SystemExit`` with ``EXIT_USAGE``, an unavailable host root answers ``EXIT_FAILED``."""
    commands = discovery.discover(package=COMMANDS_PACKAGE, check=check_command_module)
    parser, commands = build_parser(commands=commands)
    args = parser.parse_args(args=list(argv))
    try:
        root = host_root(given=getattr(args, DEST_HOST_ROOT))
    except hooklib.HostRootUnavailableError as error:
        logger.error(LOG_NO_HOST_ROOT, error)
        return EXIT_FAILED
    context = CommandContext(
        hooks=hooks,
        scripts_dir=scripts_dir,
        host_root=root,
        host_paths=HostPaths(root=root),
        delegated=bool(getattr(args, DEST_DELEGATED)),
        argv=tuple(argv),
        commands=commands,
    )
    return run_verb(args=args, context=context)
