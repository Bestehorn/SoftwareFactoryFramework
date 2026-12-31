"""fleet.py - the fleet keeper: one process per host that ticks over the registered projects (issue #107, design D1).

Beside its package ``fleet_keeper/`` (design D1; the layout of ``github_wrapper.py`` and ``github_api/``,
``framework_install.py`` and ``framework_installer/``) and ``suite_semaphore.py``, which the package imports from this
directory. Standard library only, Python 3.9+.

USAGE (from a project's root)
  python scripts/fleet.py [--host-root PATH] keep
      the keeper: registers this checkout, defers to the newest installed copy, takes the host lock and ticks
  python scripts/fleet.py [--host-root PATH] tick
      one forge-pass tick under the host lock; exit 0 when it was healthy, 1 otherwise
  python scripts/fleet.py [--host-root PATH] status [--json]
      what the keeper of this host is doing: its liveness, mode, host conditions, last tick and projects; reads only
  PATH is the host root, an absolute path; the default is ~/.sff (``hooklib.default_host_root``).

Start-up (design D1, D3): this directory, ``SCRIPTS_DIR``, goes first on ``sys.path``; logging goes to standard error
at INFO; ``fleet_keeper.installed_hooks.load`` imports ``hooklib`` and ``supervisor`` from the hooks directory of this
copy (``.claude/hooks``, then ``.kiro/hooks-bin``, then the repository's ``src/hooks`` in the product layout). When no
candidate holds both, or the one that does holds another framework's hooks, the ``HooksImportError`` is logged, naming
the directory or every candidate, and the script exits ``EXIT_FAILED`` (1) before anything is read or written.
Otherwise it exits with ``fleet_keeper.cli.main``'s code: 0 success, 1 failure, 2 usage, 75 busy (the host lock is
held). The keeper's core modules import ``hooklib`` at import time, so ``cli`` is imported only once the hooks are
placed.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

#: The running copy's scripts directory: this script's own, resolved.
SCRIPTS_DIR = Path(__file__).resolve().parent
#: ``fleet_keeper.cli.EXIT_FAILED``, repeated: ``cli`` imports ``hooklib``, which is importable only once loaded.
EXIT_FAILED = 1
LOGGER_NAME = "fleet_keeper"
LOG_FORMAT = "%(levelname)s: %(message)s"
LOG_MESSAGE = "%s"

logger = logging.getLogger(name=LOGGER_NAME)


def place_scripts_dir() -> None:
    """``SCRIPTS_DIR`` first on ``sys.path``, so ``fleet_keeper`` and ``suite_semaphore`` import from this copy
    (design D1)."""
    entry = str(SCRIPTS_DIR)
    if not sys.path or sys.path[0] != entry:
        sys.path.insert(0, entry)


def main() -> int:
    """Load this copy's hooks and run the verb of ``sys.argv``; answers the exit code (design D1)."""
    place_scripts_dir()
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT, stream=sys.stderr)
    from fleet_keeper import installed_hooks
    from fleet_keeper.errors import HooksImportError

    try:
        hooks = installed_hooks.load(scripts_dir=SCRIPTS_DIR)
    except HooksImportError as error:
        logger.error(LOG_MESSAGE, error.message)
        return EXIT_FAILED
    from fleet_keeper import cli

    return cli.main(argv=sys.argv[1:], hooks=hooks, scripts_dir=SCRIPTS_DIR)


if __name__ == "__main__":
    sys.exit(main())
