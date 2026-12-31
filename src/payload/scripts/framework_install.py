"""framework_install.py - the framework's installer engine: install a release into a project and check it (issue #168).

Installed from ``src/payload/scripts/framework_install.py`` to ``scripts/framework_install.py``, beside its package
``framework_installer/`` and the scripts ``framework_settings.py``, ``framework_update_check.py``,
``suite_semaphore.py`` and ``setup_hooks.py``, which the package imports from this directory. Standard library only,
Python 3.9+.

USAGE (from the project root)
  python scripts/framework_install.py install --release TAG [--source SOURCE] [--group NAME]... [--plan-only]
      installs the release TAG into a project that holds no lock: the shared files, the layout of each present client
      tree (.claude/, .kiro/), the chosen groups' files, one marker per present tree and the lock
      (config/framework-lock.json with config/framework-lock.sha256), then runs the setup step of setup_hooks.py,
      which points the local core.hooksPath at .githooks; --plan-only prints each path it would write
  python scripts/framework_install.py adopt --release TAG [--source SOURCE]
      on a framework-update-* branch with a clean working tree, records a project that holds the framework's files and
      no lock in the lock of TAG, changing no framework file and no marker: each file's class is read from its content
      against TAG, the releases before it and the markers' commits, and a merged file records the version it matches
      as its base; writes update.source_url and update.mode where unset, printing a line for each, then the lock;
      prints the class (or absent), a TAB and the path for each of TAG's paths, then each overlay it proposes; runs no
      setup step and commits nothing
  python scripts/framework_install.py plan --release TAG [--source SOURCE] [--rollback]
      prints each path an update of this project to TAG replaces, adds, removes, merges or leaves to the update run:
      the category (replace, add, remove, merge, changed since install, in that order), a TAB and the path; writes
      nothing outside the bare cache; with --rollback, TAG orders before the lock's release and one more line, hold,
      a TAB and the lock's tag, names the release the lock would hold
  python scripts/framework_install.py apply --release TAG [--source SOURCE] [--rollback]
      on a framework-update-* branch with a clean working tree, writes the plan's files and the lock, then runs the
      setup step of setup_hooks.py, and prints conflict, a TAB and the path for each merge path it leaves as it was;
      commits nothing; with --rollback, the lock it writes holds the release it rolls back (held_releases)
  When the setup step fails after the writes, the written files stand and the remedy is python scripts/setup_hooks.py
  once the named cause is gone, never a second install or apply.
  python scripts/framework_install.py rollback --merge COMMIT
      on a framework-update-* branch with a clean working tree, reverts the update merge COMMIT (a lower-case
      hexadecimal commit id), writes its first parent's lock holding the merge's release (held_releases) and commits
      the revert with that lock; never pushes or fetches, and a failure restores HEAD, the index and the working tree
  python scripts/framework_install.py verify [--offline] [--source SOURCE]
      checks each framework file the lock records against its digest, but no merged, seeded or project file; without
      --offline it also checks the lock against its release, read from the bare cache in the clone's git common
      directory, every recorded file but the project's own
  python scripts/framework_install.py status
      prints the installed release tag and every install path the lock records
  python scripts/framework_install.py own PATH --reason TEXT
      records the file PATH the lock records as the project's own, the class project with the reason TEXT, rewriting
      config/framework-lock.json alone; prints nothing, starts no process and commits nothing
  SOURCE is the framework repository, a URL or a directory; without --source it is update.source_url. The engine
  never prints or logs it.

Exit status: 0 success, 1 error, 2 usage, 20 drift (verify), 21 no lock (verify, status), 22 refused (install and
adopt, an existing lock among their cases; plan, apply and rollback, no lock among theirs; a bad TAG for each verb
that takes one; own, for no lock, a PATH the path rule refuses or the lock does not record, an empty or blank TEXT).
Results go to standard output, reasons to standard error.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

if str(Path(__file__).resolve().parent) not in sys.path:
    # Run as `python scripts/framework_install.py`, the interpreter already put this directory first; loaded by path
    # (`importlib.util.spec_from_file_location`), it did not. Either way the package beside the script imports, as
    # framework_update_check.py imports the settings accessor.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from framework_installer.cli import main

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
