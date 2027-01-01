"""The installer engine's command line (issue #168, design D4, D10 and § Components): ``build_parser`` and ``main``.

``main(argv=None)`` runs one verb with the current directory as the project root (design § Data flow, "The root") and
returns its exit status. The verb's results go to standard output, written by the ``commands.Command``; its reasons
go through ``logging`` to the ``framework_installer`` logger, one line per detail, a ``WriteError``'s message followed
by one line per path it names (AC-5.5). The entry script ``framework_install.py`` configures that logging as the
``__main__`` block of ``framework_update_check.py`` does and exits with ``main``'s status.

The exit statuses (D10): ``EXIT_SUCCESS`` 0, ``EXIT_ERROR`` 1, ``EXIT_USAGE`` 2 (argparse's own exit), ``EXIT_DRIFT``
20, ``EXIT_NO_LOCK`` 21 (``verify``, ``status``) and ``EXIT_REFUSED`` 22 (``install``, ``adopt``, ``plan``, ``apply``,
``rollback``, and ``own``, issue #170 D9; for ``rollback`` and ``own`` a project without a lock is refused too), each
the status of one ``commands.Outcome``.

``adopt --release TAG [--source SOURCE]`` (issue #169, design D1) is ``adoption.AdoptCommand``: it records an existing
installation in a lock without changing a framework file; it takes ``_add_release``'s options and no other, so
``--group`` and ``--plan-only`` are usage errors.

``plan`` and ``apply`` take ``--rollback`` (``OPTION_ROLLBACK``, a flag; issue #171, design D5): ``--release`` then
names a release before the lock's, and the lock's release tag is held, named by ``plan`` and written by ``apply``.
``rollback --merge COMMIT`` (``OPTION_MERGE``, required; #171 D4) is ``commands.RollbackCommand``: it reverts the
update merge ``COMMIT`` and holds its release in the lock, in one commit; its statuses are 0, 1, 2 and 22.

Importing this module imports every engine module (``ENGINE_MODULES``), so ``main`` holds them all before a verb's
first write and ``apply`` can replace the engine's own files (D4). The pattern is ``framework_settings.py``'s
``_parser`` and ``main``: one subparser per verb, its ``set_defaults`` naming the verb's ``Command``. Standard library
only.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, Mapping, Optional, Sequence, Tuple, Type

from framework_installer import (
    adoption,
    checksums,
    commands,
    errors,
    git,
    layout,
    lock,
    overlays,
    ownership,
    paths,
    planning,
    project,
    release,
    structured,
    verifying,
)
from framework_installer.adoption import AdoptCommand
from framework_installer.commands import (
    ApplyCommand,
    Command,
    InstallCommand,
    Outcome,
    OwnCommand,
    PlanCommand,
    RollbackCommand,
    StatusCommand,
    VerifyCommand,
)
from framework_installer.errors import InstallerError, WriteError

LOGGER_NAME = "framework_installer"
PROGRAM = "framework_install.py"
logger = logging.getLogger(name=LOGGER_NAME)

#: Every module of the engine, imported with this one (design D4).
ENGINE_MODULES: Tuple[ModuleType, ...] = (
    adoption,
    checksums,
    commands,
    errors,
    git,
    layout,
    lock,
    overlays,
    ownership,
    paths,
    planning,
    project,
    release,
    structured,
    verifying,
)

# --- Exit statuses (design D10) -------------------------------------------------------------------------------------
EXIT_SUCCESS = 0
EXIT_ERROR = 1
EXIT_USAGE = 2  # argparse's own exit
EXIT_DRIFT = 20
EXIT_NO_LOCK = 21
EXIT_REFUSED = 22
EXIT_BY_OUTCOME: Mapping[Outcome, int] = MappingProxyType(
    {
        Outcome.SUCCESS: EXIT_SUCCESS,
        Outcome.DRIFT: EXIT_DRIFT,
        Outcome.NO_LOCK: EXIT_NO_LOCK,
        Outcome.REFUSED: EXIT_REFUSED,
        Outcome.ERROR: EXIT_ERROR,
    }
)

# --- The command line (requirements; design D8 "Source", § Operability "Running it") --------------------------------
ARGUMENT_VERB = "verb"
ARGUMENT_GROUPS = "groups"
VERB_METAVAR = "VERB"
OPTION_RELEASE = "--release"
OPTION_SOURCE = "--source"
OPTION_GROUP = "--group"
OPTION_PLAN_ONLY = "--plan-only"
OPTION_OFFLINE = "--offline"
OPTION_REASON = "--reason"
#: `own`'s positional, read by `commands.OwnCommand` as `arguments.path`; its `--reason` as `arguments.reason`.
ARGUMENT_PATH = "path"
ARGUMENT_REASON = "reason"
OPTION_ROLLBACK = "--rollback"
OPTION_MERGE = "--merge"
ARGUMENT_MERGE = "merge"
MERGE_METAVAR = "COMMIT"
TAG_METAVAR = "TAG"
SOURCE_METAVAR = "SOURCE"
GROUP_METAVAR = "NAME"
PATH_METAVAR = "PATH"
REASON_METAVAR = "TEXT"
DESCRIPTION = "Install a framework release into this project, record it in a lock, and check the project against it."
HELP_RELEASE = "the release tag, vYYYY.MM.DD or vYYYY.MM.DD.N"
HELP_SOURCE = "the framework repository, a URL or a directory; update.source_url when not given"
HELP_GROUP = "a group of project-dependent shared files to install (repeatable), such as github"
HELP_PLAN_ONLY = "print each path install would write, write or overwrite, and write nothing"
HELP_OFFLINE = "check the files against the lock only: no git process, no network"
HELP_PATH = "the install path, below the project root and /-separated, of a framework file the lock records"
HELP_REASON = "why the project keeps the file as its own; the lock records it, and it may not be blank"
HELP_ROLLBACK = (
    "roll back: --release names a release before the lock's, and the lock's release is held (plan names the hold, "
    "apply writes it into the lock)"
)
HELP_MERGE = "the update merge to revert, its commit id in lower-case hexadecimal digits"
WRITTEN_LINE = "written: {path}"


# --- The parser -----------------------------------------------------------------------------------------------------


def _add_verb(*, verbs: Any, command: Type[Command]) -> argparse.ArgumentParser:
    """The subparser of `command`'s verb, whose parsed arguments name `command`."""
    parser: argparse.ArgumentParser = verbs.add_parser(
        name=command.verb, help=command.summary, description=command.summary
    )
    parser.set_defaults(command=command)
    return parser


def _add_source(*, parser: argparse.ArgumentParser) -> None:
    parser.add_argument(OPTION_SOURCE, default=None, metavar=SOURCE_METAVAR, help=HELP_SOURCE)


def _add_release(*, parser: argparse.ArgumentParser) -> None:
    """`--release TAG`, required, and `--source SOURCE`: the options `install`, `adopt`, `plan` and `apply` share
    (D14)."""
    parser.add_argument(OPTION_RELEASE, required=True, metavar=TAG_METAVAR, help=HELP_RELEASE)
    _add_source(parser=parser)


def build_parser() -> argparse.ArgumentParser:
    """The engine's parser: one subparser per verb, `install`, `adopt`, `plan`, `apply`, `rollback`, `verify`,
    `status` and `own`; `adopt` takes `--release TAG` and `--source SOURCE` only, no `--group` and no `--plan-only`
    (issue #169 D1), `plan` and `apply` take `--rollback` (#171 D5), `rollback` takes `--merge COMMIT`, required (#171
    D4), and `own` is `own PATH --reason TEXT` (issue #170 D9)."""
    parser = argparse.ArgumentParser(prog=PROGRAM, description=DESCRIPTION)
    verbs = parser.add_subparsers(dest=ARGUMENT_VERB, required=True, metavar=VERB_METAVAR)
    install = _add_verb(verbs=verbs, command=InstallCommand)
    _add_release(parser=install)
    install.add_argument(
        OPTION_GROUP, action="append", dest=ARGUMENT_GROUPS, default=None, metavar=GROUP_METAVAR, help=HELP_GROUP
    )
    install.add_argument(OPTION_PLAN_ONLY, action="store_true", help=HELP_PLAN_ONLY)
    adopt = _add_verb(verbs=verbs, command=AdoptCommand)
    _add_release(parser=adopt)
    for command in (PlanCommand, ApplyCommand):
        update = _add_verb(verbs=verbs, command=command)
        _add_release(parser=update)
        update.add_argument(OPTION_ROLLBACK, action="store_true", help=HELP_ROLLBACK)
    rollback = _add_verb(verbs=verbs, command=RollbackCommand)
    rollback.add_argument(OPTION_MERGE, required=True, dest=ARGUMENT_MERGE, metavar=MERGE_METAVAR, help=HELP_MERGE)
    verify = _add_verb(verbs=verbs, command=VerifyCommand)
    verify.add_argument(OPTION_OFFLINE, action="store_true", help=HELP_OFFLINE)
    _add_source(parser=verify)
    _add_verb(verbs=verbs, command=StatusCommand)
    own = _add_verb(verbs=verbs, command=OwnCommand)
    own.add_argument(ARGUMENT_PATH, metavar=PATH_METAVAR, help=HELP_PATH)
    own.add_argument(OPTION_REASON, required=True, dest=ARGUMENT_REASON, metavar=REASON_METAVAR, help=HELP_REASON)
    return parser


# --- Running a verb -------------------------------------------------------------------------------------------------


def report(*, error: InstallerError) -> None:
    """`error`'s reasons through `logging`: one line per detail, or a `WriteError`'s message and each path written."""
    if isinstance(error, WriteError):
        logger.error("%s", error.message)
        for path in error.details:
            logger.error("%s", WRITTEN_LINE.format(path=path))
        return
    for detail in error.details:
        logger.error("%s", detail)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run one verb from the working directory, the project root, and return its exit status (D10); a usage error
    exits `EXIT_USAGE` (argparse's own exit)."""
    arguments = build_parser().parse_args(args=None if argv is None else list(argv))
    command: Command = arguments.command(root=Path.cwd(), arguments=arguments)
    try:
        outcome = command.run()
    except InstallerError as error:
        report(error=error)
        outcome = command.outcome_of(error=error)
    return EXIT_BY_OUTCOME[outcome]
