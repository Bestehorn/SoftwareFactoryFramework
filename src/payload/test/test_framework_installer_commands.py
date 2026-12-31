"""Tests of the installer engine's verbs and command line, ``framework_installer.commands`` and
``framework_installer.cli`` with the entry script ``framework_install.py`` (issue #168, ``tasks.md`` tasks 5.1 and
6.1; AC-1.1 to AC-1.7, AC-2.3, AC-4.1, AC-4.3, AC-4.4, AC-4.7, AC-4.8, AC-5.1 to AC-5.5, AC-6.2, AC-6.4, AC-6.5, AC-7.1
to AC-7.3, AC-10.1 to AC-10.3, UB-2 to UB-4; design § Data flow, D2, D4, D8, D10 and § Correctness Properties).

Loading: the shared ``framework_installer_fixtures.py`` is loaded by path at import, as
``test_framework_installer_release.py`` loads it. The engine is loaded by ``load_engine(patch=...)``, which calls
``load_installer(monkeypatch=...)``, in each test's own body inside its ``pytest.MonkeyPatch.context()``, never at
module level or in a pytest fixture (the ``tasks.md`` preamble). ``cli.py`` is the first engine module each test
imports, so a missing ``cli.py`` fails each test on that assertion; a test that runs the entry script asserts it is a
file first. Each name a test reads is asserted defined before it is read. Every project and framework is built before
any recording block, since the fixtures' own git calls start processes too. The helpers are module-level so that task
6.1's ``plan`` and ``apply`` rows reuse them. Those rows load the engine through ``load_update_engine(patch=...)``,
which asserts ``commands.PlanCommand`` and ``commands.ApplyCommand`` defined right after ``cli`` (design
§ Components), so a checkout without task 6.3's verbs fails each of them on that assertion, whether or not task 5.3's
verbs are there. Their Hypothesis property is a ``@given`` function defined in the test's body after the load (the
pattern of ``test_framework_installer_project.py::test_branch_rule``).

How the tests drive the engine (``Engine.run``): in process, ``cli.main(argv=[...])`` from the project root, with
``sys.stdout`` and ``sys.stderr`` replaced and a handler on the root logger for the reasons; as a child,
``sys.executable`` runs ``src/payload/scripts/framework_install.py`` from the project root through
``fx.run_bounded``. The ``Outcome`` holds the exit status, what went to standard output, and the reasons (the log
records in process, standard error for the child).

The interface these tests fix for task 5.3 (design § Components names the symbols, D10 the statuses, § Data flow the
lines; where the spec leaves a line's exact text open, only what it fixes is asserted):

* ``cli.main(argv=None)`` runs one verb with the current directory as the project root (§ Data flow "The root") and
  returns its exit status as an ``int``. Its results go to ``sys.stdout``, looked up at each write; its reasons go
  through ``logging`` to a logger that propagates to the root logger (D10).
* ``cli``'s D10 constants: ``EXIT_SUCCESS`` 0, ``EXIT_ERROR`` 1, ``EXIT_USAGE`` 2, ``EXIT_DRIFT`` 20,
  ``EXIT_NO_LOCK`` 21, ``EXIT_REFUSED`` 22.
* ``framework_install.py <verb> ...``, run from the project root, exits with ``main()``'s status, its reasons on
  standard error (D4, D10).
* The verbs and options (requirements; D8 "Source"; D14; design § Operability "Running it"):
  ``install --release TAG --source SOURCE [--group NAME]... [--plan-only]``; ``verify [--offline] [--source SOURCE]``,
  where ``--source`` serves the release check of ``verify`` without ``--offline`` (D8 "Source"); ``status``.
* ``install`` writes exactly the framework files of the shared rows, of the present trees and of the chosen groups,
  one marker per present tree, ``config/framework-lock.sha256`` and ``config/framework-lock.json``, and nothing else
  outside ``.git/``. The marker is one line, ``<release commit> <UTC date as YYYY-MM-DD> <tag>`` and a line feed
  (UB-2; ``prompts/update.txt`` ``## Task`` step 7 names the date's form). The lock JSON holds ``release_tag``,
  ``groups`` (sorted), ``files`` (install path to source path) and ``left_to_merge`` (empty after an install); the
  checksum file is one ``<sha256>␠␠<path>`` LF line per framework file, sorted by path (§ Lock and checksum file).
* ``install --plan-only`` prints one line per path ``install`` would write (each framework file, both lock files and
  each marker) and nothing else: ``write``, or ``overwrite`` where a file is there already, one separator (a TAB, as
  ``plan`` separates, or a space) and the path (§ Data flow ``install`` step 3).
* ``verify`` prints one line per path it names and nothing else: ``missing``, ``differs``, ``left to merge`` or
  ``release differs``, one separator (a TAB or a space) and the path (§ Data flow ``verify --offline``, ``verify``;
  § Operability "Logs"). Without a lock it exits 21 and its reasons carry the message of the ``errors.NoLockError``
  that ``lock.read_lock`` raises; with a lock ``read_lock`` refuses, it exits 1 (AC-10.2).
* ``status`` prints the tag line, which holds the lock's release tag as one whitespace-separated field, then each
  install path of the lock's ``files``, sorted, one per line, and nothing else. It opens the lock JSON and no other
  file (AC-7.2's oracle), so it does not read the checksum file.

The interface the rows of task 6.1 fix for task 6.3 (§ Data flow ``plan``, ``make_plan`` and ``apply``; D2, D8, D10;
D14 names the options):

* ``plan --release TAG [--source SOURCE]`` reads the target for the present trees and the lock's groups and prints one
  line per path it names and nothing else: the category, a TAB and the path, the categories ``replace``, ``add``,
  ``remove`` and ``changed since install`` in that order and the paths of each sorted (§ Data flow ``plan`` step 4).
  It writes no file outside the bare cache (AC-4.7). Its refusals exit 22 with a reason (D10): a tag
  ``release_tag_key`` rejects, named, with no git process started (D8 "Order"); a tag that orders before the lock's,
  naming both; no lock; a tag that is no release (AC-4.2). A tag equal to the lock's is planned.
* ``apply --release TAG [--source SOURCE]``, run from the root of a worktree on one of D2's branches
  (``framework-update-<TAG>``, ``framework-update-<YYYYMMDD>``, ``framework-update-<YYYYMMDD>-<N>``) whose
  ``status --porcelain --untracked-files=normal`` prints nothing, deletes the ``remove`` paths, writes the ``replace``
  and ``add`` paths with the target's content, leaves each ``changed since install`` path as it is, and writes
  ``config/framework-lock.sha256`` and ``config/framework-lock.json`` for the target: ``files`` and the digest of
  every target file, the lock's groups, and ``left_to_merge`` the target paths ``plan`` names ``changed since
  install`` (AC-5.2). It writes no marker, commits nothing and changes no ref and no index (AC-5.4). It refuses with
  exit 22, writing nothing, on another branch, a detached HEAD or a tree that is not clean (AC-5.3), and for ``plan``'s
  reasons. A failure after its first write exits 1, its reasons naming every path written before it (AC-5.5).
* A git failure exits 1 with one reason line that names the step (``fetch --no-auto-gc --no-tags --quiet`` for the
  fetch, § Git calls "Calls") and carries git's standard error folded to one line, each form of the source in it
  replaced by ``<source>`` (§ Git calls "Process"); the output holds the source in none of those forms (AC-10.1).

Rows:

* ``test_install_writes_each_tree_mix`` (AC-1.1): for the Claude-only, Kiro-only and dual mixes, each without and with
  the ``github`` group, half in process and half through the entry script, the written paths and each one's bytes
  equal the fixture's literal, the Kiro rewrite applied, and the lock files are the release's.
* ``test_install_writes_only_present_trees`` (AC-1.2): a Kiro-only install leaves no ``.claude/`` and a Claude-only
  one no ``.kiro/``, while each writes its own tree.
* ``test_install_writes_one_marker_per_tree`` (AC-1.3): each present tree's marker is one line of the tag's commit,
  the UTC date read before or after the call, and the tag; an absent tree has none; ``installed_tag`` reads the tag.
* ``test_install_plan_only_writes_nothing`` (AC-1.4): ``--plan-only`` prints exactly the paths a real install writes
  in a twin project, ``overwrite`` for the one file already there, and leaves ``snapshot_with_git`` unchanged.
* ``test_install_refuses_lock_or_no_tree`` (AC-1.5): a second install over a lock, and an install with no tree, exit
  22 with the ``snapshot`` unchanged.
* ``test_install_refuses_non_release`` (AC-1.6): ``main``, ``v2026.13.01``, the side-branch tag and a tag the source
  lacks each exit 22 naming the tag, the ``snapshot`` unchanged.
* ``test_install_git_calls_are_isolated`` (AC-1.7): every git process carries § Git calls' prefix, the child mapping
  of ``listing_env()``, the root as its directory, no shell; the source appears only as a fetch's repository; the
  project's ``origin`` never appears; nothing under ``credentials/`` is opened.
* ``test_sha256sum_check_reports_ok`` (AC-2.3): after an install, a GNU-format reader of the test's own, independent
  of ``checksums.parse_checksums``, finds every line ``OK``; so does ``sha256sum --check`` where it is on PATH, which
  it must be on Linux.
* ``test_marker_reads_with_installed_tag`` (UB-2): ``marker_text_tag`` reads each marker's tag and ``installed_tag``
  the project's, for a Kiro-only and a dual install of different tags.
* ``test_verify_offline_no_process_no_socket`` (AC-6.2): with ``subprocess.run``, ``subprocess.Popen`` and
  ``socket.socket`` replaced by functions that raise, ``verify --offline`` names the edited and the deleted file and
  exits 20, opening only the lock files and the recorded paths.
* ``test_verify_online_names_release_mismatch`` (AC-6.4): with one entry's file and digest edited alike, ``verify
  --offline`` names nothing and exits 0; ``verify`` names it ``release differs`` and exits 20, every git process
  isolated.
* ``test_verify_no_lock`` (AC-6.5): without a lock, ``verify`` with and without ``--offline`` exits 21 with
  ``read_lock``'s no-lock message, writing nothing.
* ``test_verify_statuses_distinct`` (AC-10.2): through the entry script ``verify --offline`` exits 21 with no lock, 0
  after an install, 20 after an edit and 1 with a corrupt lock JSON; the four ``cli`` constants are D10's and
  distinct.
* ``test_status_prints_tag_and_paths`` (AC-7.1): in process and through the entry script, the tag line, then the
  sorted install paths.
* ``test_status_reads_only_lock`` (AC-7.2): with the patching of AC-6.2, ``status`` exits 0, opening the lock JSON
  alone.
* ``test_status_no_lock`` (AC-7.3): without a lock, ``status`` exits 21 with a reason, writing nothing.
* ``test_toolchain_manifest_untouched`` (UB-4): ``LOCK_PATH`` and ``CHECKSUM_PATH`` are D1's files, not
  ``config/toolchain.json``, and ``install``, ``verify --offline`` and ``verify`` never open a decoy
  ``config/toolchain.json``, which stays unchanged.

The rows of task 6.1, each over a dual project with the older release installed with the ``github`` group (the newer
one for AC-4.3), the install committed and, for an update, the project's edits committed, ``apply`` running in a linked
worktree of it:

* ``test_plan_refuses_non_tag`` (AC-4.1): Hypothesis over strings ``release_tag_key`` rejects, passed as
  ``--release=<string>``: ``plan`` exits 22 naming the string, with no git process started.
* ``test_plan_refuses_older_tag`` (AC-4.3): with the newer release locked, ``plan`` of the older one exits 22 naming
  both tags, the ``snapshot`` unchanged; ``plan`` of the lock's own tag exits 0 and names no path.
* ``test_plan_refuses_without_lock`` (AC-4.4): without a lock, ``plan`` exits 22 with a reason, the ``snapshot``
  unchanged.
* ``test_plan_writes_nothing`` (AC-4.7): in process and through the entry script, ``plan`` prints the fixture's
  literal plan of a state with a path in each category, and the ``snapshot`` is unchanged.
* ``test_plan_git_calls_are_isolated`` (AC-4.8): every git process of a ``plan`` and of a ``plan`` that fetches is an
  isolated call, as AC-1.7's row judges ``install``'s.
* ``test_apply_follows_plan`` (AC-5.1, UB-3): in a clean ``framework-update-<tag>`` worktree whose state puts a path
  in each category, ``apply`` writes the ``replace`` and ``add`` files with the target's bytes, deletes the ``remove``
  paths and leaves the ``changed since install`` files byte-identical, changing exactly those paths and the lock
  files, which name the target; the paths are those ``plan`` prints for the same state.
* ``test_apply_lock_records_target_and_left_to_merge`` (AC-5.2): after ``apply``, the checksum file holds the target
  digest of every target file, the changed ones included, and ``left_to_merge`` is the target paths ``plan`` named
  ``changed since install``, a changed path the target drops left out.
* ``test_apply_refusals`` (AC-5.3): a modified, a staged and an untracked file (the last under
  ``status.showUntrackedFiles=no`` in the project's config) on branches D2 accepts, ``main``, another release's branch
  and a detached HEAD each exit 22 with a reason, the ``snapshot`` unchanged.
* ``test_apply_commits_nothing`` (AC-5.4): ``apply`` leaves HEAD, every ref and the index as they were; the seam
  shows no ``commit``, ``push`` or remote call, the prefix and ``listing_env()`` on every git process, never the
  project's ``origin``, and nothing opened under ``credentials/``.
* ``test_apply_error_names_written_paths`` (AC-5.5): with ``framework_settings.write_atomically``, through which
  ``FileWriter`` writes, failing on the third write, ``apply`` exits 1 and its reasons name both paths written before.
* ``test_exit_statuses_per_verb`` (AC-10.1): a table over the verbs: each success exits 0; each refusal exits 22 with
  a reason line; each git failure, a fetch from an existing directory whose name holds a space and that is not a git
  repository, exits 1 with one reason line that names the step and carries git's message (the test's own fetch
  computes it), and the output holds the source in none of § Git calls' forms.
* ``test_refusals_change_nothing`` (AC-10.3): every refusal of ``plan``, ``apply`` and ``install`` above leaves the
  ``snapshot``, both lock files and every marker as they were.

The rows of issue #209's task 2.6 (its design C3 and § Operability "Release and promotion"; AC-1.1, AC-1.2, AC-4.3,
UB-12) each own their git configuration through ``OwnedGitConfig``: ``GIT_CONFIG_SYSTEM`` and ``GIT_CONFIG_GLOBAL`` at
files under ``tmp_path``, the global one setting ``core.hooksPath`` to the absolute path of a foreign directory, and
``GIT_CEILING_DIRECTORIES`` at ``tmp_path.parent``, set through ``pytest.MonkeyPatch`` for the engine in process and
given to the test's own git calls as their child mapping. The listing is ``git config --show-scope --get-all
core.hooksPath`` read that way, without the fixtures' ``-c core.hooksPath``. These rows run the engine in process only,
since ``fx.run_bounded`` gives a child no ``GIT_`` variable:

* ``test_install_enables_the_tracked_hooks`` (AC-1.1): ``install`` exits 0 and the listing is the foreign global value
  with ``local .githooks`` last; with ``<common>/config.lock`` present it exits 1, the files it wrote standing and its
  reasons naming every one.
* ``test_apply_enables_the_tracked_hooks`` (AC-1.2): the same for ``apply`` in a ``framework-update-<tag>`` worktree of
  a project whose local value is unset.
* ``test_update_replaces_the_bash_hooks`` (AC-4.3): a release with bash hooks and a row that installs
  ``scripts/setup-hooks.sh`` from ``setup-hooks.sh.template`` is installed and committed; once the local value
  ``install`` set is unset, the listing holds no ``local`` entry;
  ``python <checkout>/src/payload/scripts/setup_hooks.py`` in the update worktree ends it with ``local .githooks``;
  ``apply`` of a release with this checkout's hooks leaves their bytes in ``.githooks/``, no
  ``scripts/setup-hooks.sh``, and the listing still ending with ``local .githooks``.
* ``test_plan_and_plan_only_write_no_git_config`` (UB-12): ``plan`` and ``install --plan-only`` leave
  ``<common>/config`` unchanged with no recorded ``config`` write; a real ``install`` in a twin project shows that the
  same oracle sees the write it makes.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_commands.py`` (needs git on PATH; no
network).
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import logging
import os
import re
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, Callable, Dict, FrozenSet, Iterator, List, Mapping, NamedTuple, Optional, Sequence, Set, Tuple

import hypothesis
import pytest
from hypothesis import strategies as st

HERE = Path(__file__).resolve().parent
FIXTURES_PATH = HERE / "framework_installer_fixtures.py"
FIXTURES_MODULE = "framework_installer_fixtures"


def _load_fixtures() -> ModuleType:
    """The shared fixtures, loaded by path once per process; ``sys.modules`` holds them for their dataclasses."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == FIXTURES_PATH:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {FIXTURES_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fx = _load_fixtures()

# --- The engine's names (design § Components, D10) ------------------------------------------------------------------
CLI_MODULE = "cli"
LOCK_MODULE = "lock"
ERRORS_MODULE = "errors"
CHECK_MODULE = "framework_update_check"
NAME_MAIN = "main"
NAME_LOCK_PATH = "LOCK_PATH"
NAME_CHECKSUM_PATH = "CHECKSUM_PATH"
NAME_READ_LOCK = "read_lock"
NAME_NO_LOCK_ERROR = "NoLockError"
NAME_LISTING_ENV = "listing_env"
NAME_INSTALLED_TAG = "installed_tag"
NAME_MARKER_TEXT_TAG = "marker_text_tag"
ENTRY_SCRIPT = fx.SCRIPTS_DIR / "framework_install.py"
MISSING_ENTRY_SCRIPT = f"{ENTRY_SCRIPT} is not a file: the entry script is not written yet (issue #168, design D4)"

# --- The exit statuses (design D10) ---------------------------------------------------------------------------------
EXIT_SUCCESS = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_DRIFT = 20
EXIT_NO_LOCK = 21
EXIT_REFUSED = 22
#: Each D10 constant of `framework_installer.cli` and its value.
EXIT_CONSTANTS: Mapping[str, int] = {
    "EXIT_SUCCESS": EXIT_SUCCESS,
    "EXIT_ERROR": EXIT_ERROR,
    "EXIT_USAGE": EXIT_USAGE,
    "EXIT_DRIFT": EXIT_DRIFT,
    "EXIT_NO_LOCK": EXIT_NO_LOCK,
    "EXIT_REFUSED": EXIT_REFUSED,
}
#: The constants of the four outcomes of `verify` (AC-10.2).
VERIFY_CONSTANTS: Tuple[str, ...] = ("EXIT_SUCCESS", "EXIT_DRIFT", "EXIT_NO_LOCK", "EXIT_ERROR")

# --- The command line (requirements; design D8, D14, § Operability "Running it") ------------------------------------
VERB_INSTALL = "install"
VERB_VERIFY = "verify"
VERB_STATUS = "status"
OPTION_RELEASE = "--release"
OPTION_SOURCE = "--source"
OPTION_GROUP = "--group"
OPTION_PLAN_ONLY = "--plan-only"
OPTION_OFFLINE = "--offline"
LOG_FORMAT = "%(message)s"

# --- What the verbs print (design § Data flow) ----------------------------------------------------------------------
WRITE = "write"
OVERWRITE = "overwrite"
MISSING = "missing"
DIFFERS = "differs"
LEFT_TO_MERGE = "left to merge"
RELEASE_DIFFERS = "release differs"
PLAN_ONLY_WORDS: Tuple[str, ...] = (WRITE, OVERWRITE)
VERIFY_WORDS: Tuple[str, ...] = (MISSING, DIFFERS, LEFT_TO_MERGE, RELEASE_DIFFERS)
#: What may stand between a line's word and its path: a TAB, as `plan` prints, or a space.
WORD_SEPARATORS: Tuple[str, ...] = ("\t", " ")

# --- The lock (design D1, § Lock and checksum file) -----------------------------------------------------------------
LOCK_PATH = "config/framework-lock.json"
CHECKSUM_PATH = "config/framework-lock.sha256"
LOCK_FILES: Tuple[str, ...] = (CHECKSUM_PATH, LOCK_PATH)
FIELD_RELEASE_TAG = "release_tag"
FIELD_GROUPS = "groups"
FIELD_FILES = "files"
FIELD_LEFT_TO_MERGE = "left_to_merge"
TEXT_ENCODING = "utf-8"
LINE_FEED = "\n"
LINE_FEED_BYTES = b"\n"
CHECKSUM_LINE = "{digest}  {path}\n"
#: A line of GNU coreutils' untagged checksum format ("cksum output modes"): the digest, a space, the mode flag (a
#: space for text, `*` for binary) and the name; groups 1 and 2 are the digest and the name.
GNU_CHECK_LINE_RE = re.compile(pattern=r"([0-9a-f]{64}) [ *](.+)")
GNU_DIGEST_GROUP = 1
GNU_NAME_GROUP = 2
CHECK_OK = "OK"
CHECK_FAILED = "FAILED"
CHECK_UNREADABLE = "FAILED open or read"
CHECK_MALFORMED = "improperly formatted"
SHA256SUM_PROGRAM = "sha256sum"
CHECK_OPTION = "--check"
LINUX_PLATFORM = "linux"
#: This repository's promotion manifest, which the engine never reads or writes (design D1, UB-4).
TOOLCHAIN_PATH = "config/toolchain.json"
TOOLCHAIN_DECOY = b'{"decoy": "the engine never opens this file"}\n'

# --- The markers (requirements, Glossary "Marker"; UB-2) ------------------------------------------------------------
MARKER_NAME = "FRAMEWORK_COMMIT"
MARKER_SEPARATOR = " "

# --- The tree mixes and the edits -----------------------------------------------------------------------------------
CLAUDE_ONLY: Tuple[str, ...] = (fx.TREE_CLAUDE,)
KIRO_ONLY: Tuple[str, ...] = (fx.TREE_KIRO,)
DUAL: Tuple[str, ...] = (fx.TREE_CLAUDE, fx.TREE_KIRO)
NO_GROUP: Tuple[str, ...] = ()
GITHUB_GROUP: Tuple[str, ...] = (fx.GROUP_GITHUB,)
LOCAL_EDIT = b"A local edit\n"
#: A file the project holds at a framework path before `install` (design Residuals, `overwrite`).
PROJECT_TOOL = b"# the project's own scripts/tool.py\n"
#: A lock JSON cut short: `read_lock` refuses it with a plain `InstallerError` (AC-10.2).
CORRUPT_LOCK = b'{"format": 1,\n'
#: The tags `install` refuses (AC-1.6 with AC-4.1, AC-4.2), each with whether the entry script runs it.
NON_RELEASES: Tuple[Tuple[str, bool], ...] = (
    ("main", False),
    ("v2026.13.01", True),
    (fx.SIDE_TAG, False),
    (fx.ABSENT_TAG, True),
)

# --- The isolation rows (AC-1.7, AC-6.4; design § Git calls) --------------------------------------------------------
FETCH_COMMAND = "fetch"
CREDENTIALS_DIR = "credentials"
CREDENTIALS_FILE = f"{CREDENTIALS_DIR}/github-pat.txt"
FAKE_TOKEN = b"not-a-real-token\n"
ASKPASS_VARIABLES = ("GIT_ASKPASS", "SSH_ASKPASS")
ASKPASS_PROGRAM = "an-askpass-that-must-not-run"
TERMINAL_PROMPT_VARIABLE = "GIT_TERMINAL_PROMPT"
TERMINAL_PROMPT_ON = "1"
#: The calls AC-6.2 and AC-7.2 forbid, replaced by functions that record the attempt and raise.
FORBIDDEN_CALLS: Tuple[Tuple[ModuleType, str], ...] = ((subprocess, "run"), (subprocess, "Popen"), (socket, "socket"))
ATTRIBUTE_STDOUT = "stdout"
ATTRIBUTE_STDERR = "stderr"


# --- Running the engine ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Outcome:
    """One run of the engine: its exit status, its standard output, and its reasons (the log records in process,
    standard error for the entry script)."""

    status: int
    output: str
    log: str

    def lines(self) -> List[str]:
        return self.output.splitlines()

    def text(self) -> str:
        """Standard output and the reasons together, for a check that a run names something."""
        return f"{self.output}{LINE_FEED}{self.log}"

    def described(self) -> str:
        return f"exit {self.status}\n--- stdout\n{self.output}\n--- reasons\n{self.log}"


def exit_status(*, code: object) -> int:
    """The status a `SystemExit` code stands for (argparse raises one for a usage error)."""
    if code is None:
        return EXIT_SUCCESS
    return code if isinstance(code, int) else EXIT_ERROR


class Engine:
    """The engine loaded from this checkout: `cli` in process, and the entry script beside the package."""

    def __init__(self, *, installer: Any, cli: ModuleType) -> None:
        self.installer = installer
        self.cli = cli

    def module(self, *, name: str, names: Sequence[str] = ()) -> ModuleType:
        return self.installer.module(name=name, names=names)

    def sibling(self, *, name: str, names: Sequence[str] = ()) -> ModuleType:
        return self.installer.sibling(name=name, names=names)

    def run(self, *, root: Path, arguments: Sequence[str], child: bool = False) -> Outcome:
        """One verb from the project root `root`: through `cli.main` in process, or the entry script as a child."""
        if child:
            return self.run_child(root=root, arguments=arguments)
        return self.run_in_process(root=root, arguments=arguments)

    def run_in_process(self, *, root: Path, arguments: Sequence[str]) -> Outcome:
        """`cli.main(argv=arguments)` with `root` as the current directory, its standard streams and its log captured;
        a returned status that is not an `int` fails on an assertion."""
        output = io.StringIO()
        errors = io.StringIO()
        handler = logging.StreamHandler(stream=errors)
        handler.setFormatter(fmt=logging.Formatter(fmt=LOG_FORMAT))
        logger = logging.getLogger()
        level = logger.level
        with pytest.MonkeyPatch.context() as patch:
            patch.chdir(path=root)
            patch.setattr(target=sys, name=ATTRIBUTE_STDOUT, value=output)
            patch.setattr(target=sys, name=ATTRIBUTE_STDERR, value=errors)
            logger.addHandler(hdlr=handler)
            logger.setLevel(level=logging.DEBUG)
            try:
                status: object = self.cli.main(argv=list(arguments))
            except SystemExit as stopped:
                status = exit_status(code=stopped.code)
            finally:
                logger.removeHandler(hdlr=handler)
                logger.setLevel(level=level)
        assert isinstance(status, int) and not isinstance(status, bool), f"cli.main returned {status!r}, not a status"
        return Outcome(status=status, output=output.getvalue(), log=errors.getvalue())

    def run_child(self, *, root: Path, arguments: Sequence[str]) -> Outcome:
        """`python framework_install.py <arguments>` from `root`, bounded, through `fx.run_bounded`."""
        assert ENTRY_SCRIPT.is_file(), MISSING_ENTRY_SCRIPT
        completed = fx.run_bounded(argv=[sys.executable, str(ENTRY_SCRIPT), *arguments], cwd=root)
        return Outcome(status=completed.returncode, output=completed.stdout, log=completed.stderr)


def load_engine(*, patch: pytest.MonkeyPatch, names: Sequence[str] = ()) -> Engine:
    """The engine of this checkout through `load_installer`, `cli` first, with `main` and each of `names` defined."""
    installer = fx.load_installer(monkeypatch=patch)
    cli = installer.module(name=CLI_MODULE, names=(NAME_MAIN, *names))
    assert callable(cli.main), "framework_installer.cli.main is not callable (design § Components)"
    return Engine(installer=installer, cli=cli)


def install_arguments(*, tag: str, source: str, groups: Sequence[str] = (), plan_only: bool = False) -> List[str]:
    """`install --release <tag> --source <source>`, a `--group` per group, and `--plan-only` when asked."""
    arguments = [VERB_INSTALL, OPTION_RELEASE, tag, OPTION_SOURCE, source]
    for group in groups:
        arguments.extend((OPTION_GROUP, group))
    if plan_only:
        arguments.append(OPTION_PLAN_ONLY)
    return arguments


def verify_arguments(*, offline: bool, source: Optional[str] = None) -> List[str]:
    """`verify`, with `--offline` and `--source <source>` when asked."""
    arguments = [VERB_VERIFY]
    if offline:
        arguments.append(OPTION_OFFLINE)
    if source is not None:
        arguments.extend((OPTION_SOURCE, source))
    return arguments


STATUS_ARGUMENTS: Tuple[str, ...] = (VERB_STATUS,)


# --- The fixture's expectations -------------------------------------------------------------------------------------


def expected_files(*, tag: str, trees: Sequence[str], groups: Sequence[str]) -> Dict[str, bytes]:
    """The framework files an install of `tag` writes for `trees` and `groups`: install path to installed content."""
    return fx.installed_files(tag=tag, parts=(fx.TREE_SHARED, *trees, *groups))


def marker_paths(*, trees: Sequence[str]) -> List[str]:
    """The marker of each tree in `trees`, `.claude/FRAMEWORK_COMMIT` and `.kiro/FRAMEWORK_COMMIT`."""
    return [f"{fx.TREE_DIRS[tree]}/{MARKER_NAME}" for tree in trees]


def sha256_hex(*, data: bytes) -> str:
    """The SHA-256 of `data` as lower-case hexadecimal digits, over the bytes as they are."""
    hasher = hashlib.sha256()
    hasher.update(data)
    return hasher.hexdigest()


def checksum_file(*, digests: Mapping[str, str]) -> bytes:
    """The checksum file of `digests` as § Lock and checksum file writes it: one `<hex>␠␠<path>` LF line per path,
    sorted by path."""
    text = "".join(CHECKSUM_LINE.format(digest=digests[path], path=path) for path in sorted(digests))
    return text.encode(encoding=TEXT_ENCODING)


def file_digests(*, files: Mapping[str, bytes]) -> Dict[str, str]:
    """Each install path's SHA-256 of its installed content (a release blob holds no CR LF, design D11)."""
    return {path: sha256_hex(data=content) for path, content in files.items()}


def written_paths(*, before: Mapping[str, Optional[bytes]], after: Mapping[str, Optional[bytes]]) -> List[str]:
    """The files of `after` that `before` did not hold with the same bytes, sorted."""
    return sorted(path for path, data in after.items() if data is not None and before.get(path) != data)


def removed_paths(*, before: Mapping[str, Optional[bytes]], after: Mapping[str, Optional[bytes]]) -> List[str]:
    """The paths of `before` that `after` does not hold."""
    return sorted(set(before) - set(after))


def changed_paths(*, before: Mapping[str, Optional[bytes]], after: Mapping[str, Optional[bytes]]) -> List[str]:
    """Every path a snapshot gained, lost or changed between `before` and `after`."""
    return sorted(path for path in {*before, *after} if before.get(path, b"") != after.get(path, b""))


def lock_document(*, data: Optional[bytes]) -> Tuple[Optional[Dict[str, Any]], str]:
    """The lock JSON `data` as an object, or None and why it is not one."""
    if data is None:
        return None, f"{LOCK_PATH} is not written"
    try:
        document = json.loads(s=data.decode(encoding=TEXT_ENCODING))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        return None, f"{LOCK_PATH} is not UTF-8 JSON: {error}"
    if not isinstance(document, dict):
        return None, f"{LOCK_PATH} is not a JSON object: {document!r}"
    return document, ""


def lock_failures(
    *, after: Mapping[str, Optional[bytes]], tag: str, groups: Sequence[str], files: Mapping[str, bytes]
) -> List[str]:
    """Each way the lock files in `after` are not those of an install of `tag` with `groups` that wrote `files`
    (AC-2.1, AC-2.2; § Lock and checksum file)."""
    failures: List[str] = []
    expected_checksums = checksum_file(digests=file_digests(files=files))
    if after.get(CHECKSUM_PATH) != expected_checksums:
        failures.append(f"{CHECKSUM_PATH} holds {after.get(CHECKSUM_PATH)!r}, not {expected_checksums!r}")
    document, problem = lock_document(data=after.get(LOCK_PATH))
    if document is None:
        return [*failures, problem]
    expected = {
        FIELD_RELEASE_TAG: tag,
        FIELD_GROUPS: sorted(groups),
        FIELD_FILES: {path: fx.INSTALL_SOURCES[path] for path in files},
        FIELD_LEFT_TO_MERGE: [],
    }
    for name, value in expected.items():
        if document.get(name) != value:
            failures.append(f"{LOCK_PATH} {name} is {document.get(name)!r}, not {value!r}")
    return failures


def install_failures(
    *,
    before: Mapping[str, Optional[bytes]],
    after: Mapping[str, Optional[bytes]],
    tag: str,
    trees: Sequence[str],
    groups: Sequence[str],
) -> List[str]:
    """Each way an install of `tag` for `trees` and `groups` departs from the fixture's literal (AC-1.1): the written
    paths, each framework file's bytes, the lock files, and nothing removed."""
    files = expected_files(tag=tag, trees=trees, groups=groups)
    failures: List[str] = []
    written = written_paths(before=before, after=after)
    expected = sorted({*files, *LOCK_FILES, *marker_paths(trees=trees)})
    if written != expected:
        failures.append(f"install wrote {written}, not {expected}")
    removed = removed_paths(before=before, after=after)
    if removed:
        failures.append(f"install removed {removed}")
    wrong = {path: after.get(path) for path, content in files.items() if after.get(path) != content}
    if wrong:
        failures.append(f"these files do not hold their installed content: {wrong}")
    failures.extend(lock_failures(after=after, tag=tag, groups=groups, files=files))
    return failures


# --- Reading what the verbs print -----------------------------------------------------------------------------------


def word_and_path(*, line: str, words: Sequence[str]) -> Optional[Tuple[str, str]]:
    """`line` as one of `words`, one separator and a path, or None when it is not such a line."""
    for word in sorted(words, key=len, reverse=True):
        rest = line[len(word) :]
        if line.startswith(word) and len(rest) > 1 and rest[0] in WORD_SEPARATORS:
            return word, rest[1:]
    return None


def unread_lines(*, outcome: Outcome, words: Sequence[str]) -> List[str]:
    """The lines of `outcome`'s standard output that are not a word of `words`, a separator and a path."""
    return [line for line in outcome.lines() if word_and_path(line=line, words=words) is None]


def named_paths(*, outcome: Outcome, word: str, words: Sequence[str]) -> List[str]:
    """The paths `outcome` prints with `word`, in its order, its lines read as `words`."""
    entries = [word_and_path(line=line, words=words) for line in outcome.lines()]
    return [entry[1] for entry in entries if entry is not None and entry[0] == word]


# --- Project edits --------------------------------------------------------------------------------------------------


def recorded_digests(*, root: Path) -> Dict[str, str]:
    """The checksum file under `root` read as GNU's untagged format by the test itself: install path to digest."""
    digests: Dict[str, str] = {}
    for line in (root / CHECKSUM_PATH).read_bytes().decode(encoding=TEXT_ENCODING).splitlines():
        match = GNU_CHECK_LINE_RE.fullmatch(string=line)
        assert match is not None, f"{CHECKSUM_PATH} holds the line {line!r}, not <sha256>  <path>"
        digests[match.group(GNU_NAME_GROUP)] = match.group(GNU_DIGEST_GROUP)
    return digests


def edit_entry(*, root: Path, path: str, data: bytes) -> None:
    """The framework file `path` and its recorded digest both changed to `data`'s, so only the release can tell."""
    digests = recorded_digests(root=root)
    assert path in digests, f"{CHECKSUM_PATH} records no {path!r}: {sorted(digests)}"
    digests[path] = sha256_hex(data=data)
    fx.write_bytes(path=root / path, data=data)
    fx.write_bytes(path=root / CHECKSUM_PATH, data=checksum_file(digests=digests))


def utc_date() -> str:
    """Today's UTC date as `YYYY-MM-DD`, the marker's second field (`prompts/update.txt` `## Task` step 7)."""
    return datetime.now(tz=timezone.utc).date().isoformat()


def marker_failures(*, data: Optional[bytes], commit: str, dates: Sequence[str], tag: str) -> List[str]:
    """Each way the marker `data` is not one line `<commit> <date> <tag>` LF with its date one of `dates` (AC-1.3)."""
    if data is None:
        return ["the marker is not written"]
    if not data.endswith(LINE_FEED_BYTES) or data.count(LINE_FEED_BYTES) != 1:
        return [f"the marker {data!r} is not one line ending in a line feed"]
    fields = data.decode(encoding=TEXT_ENCODING)[: -len(LINE_FEED)].split(sep=MARKER_SEPARATOR)
    if len(fields) != 3 or fields[0] != commit or fields[1] not in dates or fields[2] != tag:
        return [f"the marker's fields are {fields}, not [{commit!r}, one of {list(dates)}, {tag!r}]"]
    return []


# --- The seams of AC-6.2 and AC-7.2 ---------------------------------------------------------------------------------


def refusing(*, what: str, attempts: List[str]) -> Callable[..., Any]:
    """A stand-in for `what` that records the attempt and raises."""

    def refuse(*args: Any, **kwargs: Any) -> Any:
        attempts.append(f"{what}{args!r}")
        raise AssertionError(f"{what} was called: AC-6.2 and AC-7.2 forbid every process and socket")

    return refuse


@contextlib.contextmanager
def no_process_no_socket() -> Iterator[List[str]]:
    """`subprocess.run`, `subprocess.Popen` and `socket.socket` replaced for one block by stand-ins that record each
    attempt in the list yielded and raise."""
    attempts: List[str] = []
    with pytest.MonkeyPatch.context() as patch:
        for target, name in FORBIDDEN_CALLS:
            patch.setattr(target=target, name=name, value=refusing(what=f"{target.__name__}.{name}", attempts=attempts))
        yield attempts


def opened_paths(*, record: Any) -> Set[Path]:
    """Every path `recording_opens` saw, resolved against the current directory, which the caller keeps the root."""
    return {Path(path).resolve() for path in record.paths}


def resolved(*, root: Path, paths: Sequence[str]) -> Set[Path]:
    return {(root / path).resolve() for path in paths}


# --- The isolation checks (AC-1.7; design § Git calls) --------------------------------------------------------------


def source_forms(*, framework: Any) -> List[str]:
    """Each form of the fixture's source a git argv could carry: its URL and its path, as given and as POSIX."""
    return sorted({framework.url, str(framework.bare), framework.bare.as_posix()}, key=len, reverse=True)


def source_failures(*, record: Any, framework: Any) -> List[str]:
    """Each git argv that carries the source anywhere but as a fetch's repository argument, and each fetch that does
    not name the source as given (AC-1.7)."""
    forms = source_forms(framework=framework)
    failures: List[str] = []
    for call in record.git_processes():
        fetch = call.git is not None and call.git.command == FETCH_COMMAND
        if fetch and framework.url not in call.git.arguments:
            failures.append(f"{call.argv} does not fetch from the source")
        for element in call.argv:
            carries = any(form in element for form in forms)
            if carries and not (fetch and element == framework.url and element in call.git.arguments):
                failures.append(f"{call.argv} carries the source in {element!r}")
    return failures


def origin_uses(*, record: Any, origin: Path) -> List[List[str]]:
    """Every recorded git argv that names the project's `origin`, as a remote or by its path."""
    forms = (str(origin), origin.as_posix())
    return [
        call.argv
        for call in record.git_processes()
        if any(element == fx.ORIGIN or any(form in element for form in forms) for element in call.argv)
    ]


# --- The GNU checksum reader of AC-2.3 ------------------------------------------------------------------------------


def gnu_check(*, root: Path) -> List[Tuple[str, str]]:
    """What `sha256sum --check` reports for the checksum file under `root`, read by the test itself in GNU's untagged
    format, independent of `checksums.parse_checksums`: each line's name and its verdict, the digest taken over the
    file's bytes as they are."""
    data = (root / CHECKSUM_PATH).read_bytes()
    assert data.endswith(LINE_FEED_BYTES), f"{CHECKSUM_PATH} does not end in a line feed: {data!r}"
    verdicts: List[Tuple[str, str]] = []
    for line in data.decode(encoding=TEXT_ENCODING)[: -len(LINE_FEED)].split(sep=LINE_FEED):
        match = GNU_CHECK_LINE_RE.fullmatch(string=line)
        if match is None:
            verdicts.append((line, CHECK_MALFORMED))
            continue
        name = match.group(GNU_NAME_GROUP)
        target = root / name
        if not target.is_file():
            verdicts.append((name, CHECK_UNREADABLE))
            continue
        same = sha256_hex(data=target.read_bytes()) == match.group(GNU_DIGEST_GROUP)
        verdicts.append((name, CHECK_OK if same else CHECK_FAILED))
    return verdicts


# --- AC-1.1: every tree mix -----------------------------------------------------------------------------------------


class InstallCase(NamedTuple):
    """One install of `test_install_writes_each_tree_mix`: the project's name, its trees, the groups, the tag, and
    whether the entry script runs it."""

    name: str
    trees: Tuple[str, ...]
    groups: Tuple[str, ...]
    tag: str
    child: bool


INSTALL_CASES: Tuple[InstallCase, ...] = (
    InstallCase(name="claude", trees=CLAUDE_ONLY, groups=NO_GROUP, tag=fx.OLDER_TAG, child=False),
    InstallCase(name="claude-github", trees=CLAUDE_ONLY, groups=GITHUB_GROUP, tag=fx.NEWER_TAG, child=True),
    InstallCase(name="kiro", trees=KIRO_ONLY, groups=NO_GROUP, tag=fx.NEWER_TAG, child=False),
    InstallCase(name="kiro-github", trees=KIRO_ONLY, groups=GITHUB_GROUP, tag=fx.OLDER_TAG, child=True),
    InstallCase(name="dual", trees=DUAL, groups=NO_GROUP, tag=fx.OLDER_TAG, child=True),
    InstallCase(name="dual-github", trees=DUAL, groups=GITHUB_GROUP, tag=fx.NEWER_TAG, child=False),
)


def test_install_writes_each_tree_mix(tmp_path: Path) -> None:
    """AC-1.1: an install writes the shared files, the layout of each present tree, the chosen groups' files and the
    lock for the release, each file with its installed content (the Kiro rewrite applied), and nothing else but the
    markers."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    projects = {
        case.name: fx.make_project(tmp_path=tmp_path, trees=case.trees, name=case.name) for case in INSTALL_CASES
    }
    before = {name: fx.snapshot(root=project.root) for name, project in projects.items()}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        outcomes = {
            case.name: engine.run(
                root=projects[case.name].root,
                arguments=install_arguments(tag=case.tag, source=framework.url, groups=case.groups),
                child=case.child,
            )
            for case in INSTALL_CASES
        }
    failures: Dict[str, List[str]] = {}
    for case in INSTALL_CASES:
        outcome = outcomes[case.name]
        problems = [] if outcome.status == EXIT_SUCCESS else [f"install: {outcome.described()}"]
        problems.extend(
            install_failures(
                before=before[case.name],
                after=fx.snapshot(root=projects[case.name].root),
                tag=case.tag,
                trees=case.trees,
                groups=case.groups,
            )
        )
        if problems:
            failures[case.name] = problems
    assert failures == {}, f"installs that depart from the fixture's literal (AC-1.1): {failures}"


# --- AC-1.2: only the present trees ---------------------------------------------------------------------------------


def foreign_tree_failures(*, root: Path, outcome: Outcome, present: str, absent: str) -> List[str]:
    """Each way an install into a project with the tree `present` only touched the tree `absent` (AC-1.2), or did not
    write `present`'s files at all."""
    failures = [] if outcome.status == EXIT_SUCCESS else [f"install: {outcome.described()}"]
    directory = fx.TREE_DIRS[absent]
    if (root / directory).exists() or (root / directory).is_symlink():
        failures.append(f"{directory}/ exists after an install with no {absent} tree")
    stray = [key for key in fx.snapshot(root=root) if key == directory or key.startswith(f"{directory}/")]
    if stray:
        failures.append(f"paths under {directory}/: {stray}")
    own = [
        path
        for path in expected_files(tag=fx.OLDER_TAG, trees=(present,), groups=GITHUB_GROUP)
        if path.startswith(f"{fx.TREE_DIRS[present]}/")
    ]
    unwritten = sorted(path for path in own if not (root / path).is_file())
    if not own:
        failures.append(f"the fixture installs nothing under {fx.TREE_DIRS[present]}/")
    if unwritten:
        failures.append(f"the {present} tree's files {unwritten} are not written")
    return failures


def test_install_writes_only_present_trees(tmp_path: Path) -> None:
    """AC-1.2: a Kiro-only install writes no path under `.claude/`, and a Claude-only install none under `.kiro/`."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    kiro = fx.make_project(tmp_path=tmp_path, trees=KIRO_ONLY, name="kiro-only")
    claude = fx.make_project(tmp_path=tmp_path, trees=CLAUDE_ONLY, name="claude-only")
    arguments = install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        kiro_outcome = engine.run(root=kiro.root, arguments=arguments)
        claude_outcome = engine.run(root=claude.root, arguments=arguments, child=True)
    failures = {
        "kiro-only": foreign_tree_failures(
            root=kiro.root, outcome=kiro_outcome, present=fx.TREE_KIRO, absent=fx.TREE_CLAUDE
        ),
        "claude-only": foreign_tree_failures(
            root=claude.root, outcome=claude_outcome, present=fx.TREE_CLAUDE, absent=fx.TREE_KIRO
        ),
    }
    assert failures == {"kiro-only": [], "claude-only": []}, f"AC-1.2: {failures}"


# --- AC-1.3: one marker per present tree ----------------------------------------------------------------------------


def test_install_writes_one_marker_per_tree(tmp_path: Path) -> None:
    """AC-1.3: an install writes each present tree's marker, one line of the release's commit, the UTC date and the
    tag, and no marker of an absent tree; `installed_tag` reads the tag."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    cases = (
        ("claude", CLAUDE_ONLY, fx.OLDER_TAG, False),
        ("kiro", KIRO_ONLY, fx.NEWER_TAG, True),
        ("dual", DUAL, fx.OLDER_TAG, False),
    )
    projects = {name: fx.make_project(tmp_path=tmp_path, trees=trees, name=name) for name, trees, _, _ in cases}
    results: Dict[str, Tuple[Outcome, Tuple[str, str], str]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_INSTALLED_TAG,))
        for name, _, tag, child in cases:
            first = utc_date()
            outcome = engine.run(
                root=projects[name].root, arguments=install_arguments(tag=tag, source=framework.url), child=child
            )
            results[name] = (outcome, (first, utc_date()), check.installed_tag(root=projects[name].root))
    failures: Dict[str, List[str]] = {}
    for name, trees, tag, _ in cases:
        outcome, dates, installed = results[name]
        problems = [] if outcome.status == EXIT_SUCCESS else [f"install: {outcome.described()}"]
        after = fx.snapshot(root=projects[name].root)
        for tree in fx.TREE_DIRS:
            (marker,) = marker_paths(trees=(tree,))
            if tree in trees:
                found = marker_failures(data=after.get(marker), commit=framework.commits[tag], dates=dates, tag=tag)
                problems.extend(f"{marker}: {problem}" for problem in found)
            elif marker in after:
                problems.append(f"{marker} is written, though the project has no {tree} tree")
        if installed != tag:
            problems.append(f"installed_tag reads {installed!r}, not {tag!r}")
        if problems:
            failures[name] = problems
    assert failures == {}, f"AC-1.3: {failures}"


# --- AC-1.4: --plan-only writes nothing -----------------------------------------------------------------------------


def test_install_plan_only_writes_nothing(tmp_path: Path) -> None:
    """AC-1.4: `install --plan-only` prints every path `install` writes in a twin project, each `write` or
    `overwrite`, and leaves every path outside the bare cache unchanged, `.git/` included."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    planned = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="planned")
    twin = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="twin")
    for project in (planned, twin):
        fx.write_bytes(path=project.root / fx.TOOL_TARGET, data=PROJECT_TOOL)
    before = fx.snapshot_with_git(root=planned.root)
    twin_before = fx.snapshot(root=twin.root)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        plan = engine.run(
            root=planned.root,
            arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP, plan_only=True),
        )
        real = engine.run(
            root=twin.root,
            arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP),
            child=True,
        )
    after = fx.snapshot_with_git(root=planned.root)
    assert plan.status == EXIT_SUCCESS, f"install --plan-only: {plan.described()}"
    assert real.status == EXIT_SUCCESS, f"install in the twin project: {real.described()}"
    assert changed_paths(before=before, after=after) == [], "install --plan-only changed a path outside the cache"
    assert unread_lines(outcome=plan, words=PLAN_ONLY_WORDS) == [], f"not write/overwrite and a path: {plan.lines()}"
    entries = [word_and_path(line=line, words=PLAN_ONLY_WORDS) for line in plan.lines()]
    planned_words = {entry[1]: entry[0] for entry in entries if entry is not None}
    assert len(planned_words) == len(entries), f"install --plan-only names a path twice: {plan.lines()}"
    written = written_paths(before=twin_before, after=fx.snapshot(root=twin.root))
    assert sorted(planned_words) == written, f"--plan-only names {sorted(planned_words)}; install writes {written}"
    expected_words = {path: OVERWRITE if isinstance(before.get(path), bytes) else WRITE for path in written}
    assert planned_words == expected_words, "overwrite is for a file the project already holds, write for the rest"


# --- AC-1.5: a lock, or no tree -------------------------------------------------------------------------------------


def test_install_refuses_lock_or_no_tree(tmp_path: Path) -> None:
    """AC-1.5: `install` over an existing lock, and `install` in a project with no client tree, exit 22 and write
    nothing."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    locked = fx.make_project(tmp_path=tmp_path, trees=CLAUDE_ONLY, name="locked")
    treeless = fx.make_project(tmp_path=tmp_path, trees=(), name="no-tree")
    treeless_before = fx.snapshot(root=treeless.root)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        first = engine.run(root=locked.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url))
        locked_before = fx.snapshot(root=locked.root)
        again = engine.run(root=locked.root, arguments=install_arguments(tag=fx.NEWER_TAG, source=framework.url))
        no_tree = engine.run(
            root=treeless.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url), child=True
        )
    assert first.status == EXIT_SUCCESS, f"the first install: {first.described()}"
    assert again.status == EXIT_REFUSED, f"install over a lock: {again.described()}"
    assert changed_paths(before=locked_before, after=fx.snapshot(root=locked.root)) == [], "install over a lock wrote"
    assert no_tree.status == EXIT_REFUSED, f"install with no tree: {no_tree.described()}"
    assert changed_paths(before=treeless_before, after=fx.snapshot(root=treeless.root)) == [], "install with no tree"


# --- AC-1.6: a tag that names no release ----------------------------------------------------------------------------


def test_install_refuses_non_release(tmp_path: Path) -> None:
    """AC-1.6: `install` refuses a tag that is not a release tag, one that is no calendar date, the side-branch tag
    `main` does not contain and a tag the source lacks, each with exit 22 naming the tag, writing nothing."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    before = fx.snapshot(root=project.root)
    results: List[Tuple[str, Outcome, List[str]]] = []
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        for tag, child in NON_RELEASES:
            arguments = install_arguments(tag=tag, source=framework.url, groups=GITHUB_GROUP)
            outcome = engine.run(root=project.root, arguments=arguments, child=child)
            results.append((tag, outcome, changed_paths(before=before, after=fx.snapshot(root=project.root))))
    failures: Dict[str, List[str]] = {}
    for tag, outcome, changed in results:
        problems = [] if outcome.status == EXIT_REFUSED else [f"exit {outcome.status}, not {EXIT_REFUSED}"]
        if tag not in outcome.text():
            problems.append("the reason does not name the tag")
        if changed:
            problems.append(f"it changed {changed}")
        if problems:
            failures[tag] = [*problems, outcome.described()]
    assert failures == {}, f"AC-1.6: {failures}"


# --- AC-1.7: isolated git calls -------------------------------------------------------------------------------------


def test_install_git_calls_are_isolated(tmp_path: Path) -> None:
    """AC-1.7: every git process `install` starts is an isolated git call: § Git calls' prefix, the child mapping of
    `listing_env()`, the root as its directory, no shell; the source only as a fetch's repository; never the project's
    remote; nothing read from `credentials/`."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    fx.write_bytes(path=project.root / CREDENTIALS_FILE, data=FAKE_TOKEN)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        for variable in ASKPASS_VARIABLES:
            patch.setenv(name=variable, value=ASKPASS_PROGRAM)
        patch.setenv(name=TERMINAL_PROMPT_VARIABLE, value=TERMINAL_PROMPT_ON)
        expected_env = check.listing_env()
        patch.chdir(path=project.root)
        with fx.recording_opens() as opened, fx.recording_processes() as record:
            outcome = engine.run(
                root=project.root,
                arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP),
            )
        processes = [call.argv for call in record.git_processes()]
        fetches = record.git_commands(command=FETCH_COMMAND)
        isolation = fx.isolation_failures(record=record, root=project.root, env=expected_env)
        sources = source_failures(record=record, framework=framework)
        origins = origin_uses(record=record, origin=project.origin)
        credentials = opened.with_part(name=CREDENTIALS_DIR)
    assert outcome.status == EXIT_SUCCESS, f"install: {outcome.described()}"
    assert processes, "install started no git process"
    assert fetches, f"install fetched nothing into its new cache: {processes}"
    assert isolation == [], f"git calls that are not isolated (AC-1.7): {isolation}"
    assert sources == [], f"the source outside a fetch's repository argument (AC-1.7): {sources}"
    assert origins == [], f"git calls that name the project's remote (AC-1.7): {origins}"
    assert credentials == [], f"paths under credentials/ were opened (AC-1.7): {credentials}"


# --- AC-2.3: sha256sum --check --------------------------------------------------------------------------------------


def test_sha256sum_check_reports_ok(tmp_path: Path) -> None:
    """AC-2.3: in the LF project an install wrote, every line of the checksum file checks `OK`, read by the test's own
    GNU-format reader and, where it is on PATH (on Linux it must be), by `sha256sum --check`."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        outcome = engine.run(
            root=project.root,
            arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP),
            child=True,
        )
    assert outcome.status == EXIT_SUCCESS, f"install: {outcome.described()}"
    paths = sorted(expected_files(tag=fx.OLDER_TAG, trees=DUAL, groups=GITHUB_GROUP))
    assert gnu_check(root=project.root) == [(path, CHECK_OK) for path in paths]
    program = shutil.which(cmd=SHA256SUM_PROGRAM)
    if sys.platform.startswith(LINUX_PLATFORM):
        assert program is not None, f"{SHA256SUM_PROGRAM} is not on PATH on Linux (design § Correctness, AC-2.3)"
    if program is not None:
        completed = fx.run_bounded(argv=[program, CHECK_OPTION, CHECKSUM_PATH], cwd=project.root)
        assert completed.returncode == 0, fx.outcome(completed=completed)
        assert fx.sha256sum_results(output=completed.stdout) == [(path, CHECK_OK) for path in paths]


# --- UB-2: the marker reads as it always has ------------------------------------------------------------------------


def marker_text(*, root: Path, path: str) -> Optional[str]:
    """The marker `path` under `root` as text, None when it is not a file."""
    target = root / path
    return target.read_bytes().decode(encoding=TEXT_ENCODING) if target.is_file() else None


def test_marker_reads_with_installed_tag(tmp_path: Path) -> None:
    """UB-2: `marker_text_tag` reads the tag from each marker the engine writes, and `installed_tag` the project's."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    cases = (("kiro-only", KIRO_ONLY, fx.NEWER_TAG, True), ("dual", DUAL, fx.OLDER_TAG, False))
    projects = {name: fx.make_project(tmp_path=tmp_path, trees=trees, name=name) for name, trees, _, _ in cases}
    reads: Dict[str, Tuple[int, str, List[str]]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_INSTALLED_TAG, NAME_MARKER_TEXT_TAG))
        for name, trees, tag, child in cases:
            root = projects[name].root
            outcome = engine.run(root=root, arguments=install_arguments(tag=tag, source=framework.url), child=child)
            texts = [marker_text(root=root, path=path) for path in marker_paths(trees=trees)]
            tags = [check.marker_text_tag(text=text) if text is not None else "<no marker>" for text in texts]
            reads[name] = (outcome.status, check.installed_tag(root=root), tags)
    expected = {name: (EXIT_SUCCESS, tag, [tag] * len(trees)) for name, trees, tag, _ in cases}
    assert reads == expected, "the engine's markers do not read as UB-2's `<sha> <date> <tag>`"


# --- AC-6.2: verify --offline reads only the lock and the files -----------------------------------------------------


def test_verify_offline_no_process_no_socket(tmp_path: Path) -> None:
    """AC-6.2: with every process start and socket refused, `verify --offline` names the edited and the deleted file
    and exits 20, opening only the lock files and the recorded paths."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    recorded = expected_files(tag=fx.OLDER_TAG, trees=DUAL, groups=GITHUB_GROUP)
    allowed = resolved(root=project.root, paths=(*LOCK_FILES, *recorded))
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        installed = engine.run(
            root=project.root,
            arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP),
        )
        fx.write_bytes(path=project.root / fx.HOUSE_RULES_TARGET, data=fx.HOUSE_RULES + LOCAL_EDIT)
        (project.root / fx.TOOL_TARGET).unlink()
        patch.chdir(path=project.root)
        with fx.recording_opens() as opened, no_process_no_socket() as attempts:
            outcome = engine.run(root=project.root, arguments=verify_arguments(offline=True))
        seen = opened_paths(record=opened)
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    assert attempts == [], f"verify --offline started a process or opened a socket (AC-6.2): {attempts}"
    assert outcome.status == EXIT_DRIFT, f"verify --offline: {outcome.described()}"
    assert unread_lines(outcome=outcome, words=VERIFY_WORDS) == [], outcome.described()
    named = {word: named_paths(outcome=outcome, word=word, words=VERIFY_WORDS) for word in VERIFY_WORDS}
    expected = {MISSING: [fx.TOOL_TARGET], DIFFERS: [fx.HOUSE_RULES_TARGET], LEFT_TO_MERGE: [], RELEASE_DIFFERS: []}
    assert named == expected, f"verify --offline: {outcome.described()}"
    assert sorted(seen - allowed) == [], "verify --offline opened files other than the lock and the recorded paths"
    assert (project.root / LOCK_PATH).resolve() in seen, "verify --offline did not read the lock"


# --- AC-6.4: verify checks the lock against its release -------------------------------------------------------------


def test_verify_online_names_release_mismatch(tmp_path: Path) -> None:
    """AC-6.4: an entry whose file and recorded digest were edited alike is not named by `verify --offline`, which
    exits 0, and is named `release differs` by `verify`, which exits 20; every git process is isolated."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        installed = engine.run(
            root=project.root,
            arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP),
        )
        edit_entry(root=project.root, path=fx.HOUSE_RULES_TARGET, data=fx.HOUSE_RULES + LOCAL_EDIT)
        offline = engine.run(root=project.root, arguments=verify_arguments(offline=True))
        expected_env = check.listing_env()
        patch.chdir(path=project.root)
        with fx.recording_processes() as record:
            online = engine.run(root=project.root, arguments=verify_arguments(offline=False, source=framework.url))
        processes = [call.argv for call in record.git_processes()]
        isolation = fx.isolation_failures(record=record, root=project.root, env=expected_env)
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    assert offline.status == EXIT_SUCCESS, f"verify --offline: {offline.described()}"
    assert offline.lines() == [], f"verify --offline names a file that matches its recorded digest: {offline.lines()}"
    assert online.status == EXIT_DRIFT, f"verify: {online.described()}"
    assert unread_lines(outcome=online, words=VERIFY_WORDS) == [], online.described()
    named = {word: named_paths(outcome=online, word=word, words=VERIFY_WORDS) for word in VERIFY_WORDS}
    expected = {MISSING: [], DIFFERS: [], LEFT_TO_MERGE: [], RELEASE_DIFFERS: [fx.HOUSE_RULES_TARGET]}
    assert named == expected, f"verify: {online.described()}"
    assert processes, "verify started no git process to read the release"
    assert isolation == [], f"git calls of verify that are not isolated (AC-6.4): {isolation}"


# --- AC-6.5: verify without a lock ----------------------------------------------------------------------------------


def test_verify_no_lock(tmp_path: Path) -> None:
    """AC-6.5: without a lock, `verify`, with and without `--offline`, reports that no lock exists with exit 21 and
    writes nothing."""
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    source = (tmp_path / "no-framework.git").as_uri()
    before = fx.snapshot(root=project.root)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        lock_module = engine.module(name=LOCK_MODULE, names=(NAME_READ_LOCK,))
        errors = engine.module(name=ERRORS_MODULE, names=(NAME_NO_LOCK_ERROR,))
        with pytest.raises(expected_exception=errors.NoLockError) as caught:
            lock_module.read_lock(root=project.root)
        message = caught.value.message
        outcomes = {
            "verify --offline": engine.run(root=project.root, arguments=verify_arguments(offline=True)),
            "verify --offline, entry script": engine.run(
                root=project.root, arguments=verify_arguments(offline=True), child=True
            ),
            "verify": engine.run(root=project.root, arguments=verify_arguments(offline=False, source=source)),
        }
    failures = {
        name: outcome.described()
        for name, outcome in outcomes.items()
        if outcome.status != EXIT_NO_LOCK or message not in outcome.text()
    }
    assert failures == {}, f"verify without a lock does not exit {EXIT_NO_LOCK} with {message!r}: {failures}"
    assert changed_paths(before=before, after=fx.snapshot(root=project.root)) == [], "verify without a lock wrote"


# --- AC-10.2: the four statuses of verify ---------------------------------------------------------------------------


def test_verify_statuses_distinct(tmp_path: Path) -> None:
    """AC-10.2, D10: through the entry script, `verify --offline` exits 21 without a lock, 0 on an untouched install,
    20 after an edit and 1 on a corrupt lock, with a reason line (AC-10.1); `cli`'s four constants are those values,
    each distinct."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    offline = verify_arguments(offline=True)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch, names=tuple(EXIT_CONSTANTS))
        constants = {name: getattr(engine.cli, name) for name in EXIT_CONSTANTS}
        no_lock = engine.run(root=project.root, arguments=offline, child=True)
        installed = engine.run(
            root=project.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url), child=True
        )
        success = engine.run(root=project.root, arguments=offline, child=True)
        fx.write_bytes(path=project.root / fx.TOOL_TARGET, data=fx.TOOL_OLDER + LOCAL_EDIT)
        drift = engine.run(root=project.root, arguments=offline, child=True)
        fx.write_bytes(path=project.root / LOCK_PATH, data=CORRUPT_LOCK)
        error = engine.run(root=project.root, arguments=offline, child=True)
    assert constants == dict(EXIT_CONSTANTS), f"cli's exit constants are {constants}, not D10's"
    assert len({constants[name] for name in VERIFY_CONSTANTS}) == len(VERIFY_CONSTANTS), constants
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    reached = {
        "EXIT_SUCCESS": success.status,
        "EXIT_DRIFT": drift.status,
        "EXIT_NO_LOCK": no_lock.status,
        "EXIT_ERROR": error.status,
    }
    expected = {name: EXIT_CONSTANTS[name] for name in VERIFY_CONSTANTS}
    details = {name: run.described() for name, run in zip(VERIFY_CONSTANTS, (success, drift, no_lock, error))}
    assert reached == expected, f"verify --offline's statuses: {details}"
    assert reason_lines(outcome=error), f"verify --offline on a corrupt lock gave no reason line: {error.described()}"


# --- AC-7.1: status prints the tag and the paths --------------------------------------------------------------------


def status_failures(*, outcome: Outcome, tag: str, paths: Sequence[str]) -> List[str]:
    """Each way `status`'s output is not the tag line followed by `paths`, one per line (AC-7.1)."""
    if outcome.status != EXIT_SUCCESS:
        return [f"status: {outcome.described()}"]
    lines = outcome.lines()
    if not lines or tag not in lines[0].split():
        return [f"the first line does not hold the tag {tag}: {lines}"]
    if lines[1:] != list(paths):
        return [f"the lines after the tag are {lines[1:]}, not {list(paths)}"]
    return []


def test_status_prints_tag_and_paths(tmp_path: Path) -> None:
    """AC-7.1: `status` prints the lock's release tag and then every install path the lock records, sorted, one per
    line, in process and through the entry script."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        installed = engine.run(
            root=project.root,
            arguments=install_arguments(tag=fx.NEWER_TAG, source=framework.url, groups=GITHUB_GROUP),
        )
        in_process = engine.run(root=project.root, arguments=STATUS_ARGUMENTS)
        child = engine.run(root=project.root, arguments=STATUS_ARGUMENTS, child=True)
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    paths = sorted(expected_files(tag=fx.NEWER_TAG, trees=DUAL, groups=GITHUB_GROUP))
    failures = {
        "in process": status_failures(outcome=in_process, tag=fx.NEWER_TAG, paths=paths),
        "entry script": status_failures(outcome=child, tag=fx.NEWER_TAG, paths=paths),
    }
    assert failures == {"in process": [], "entry script": []}, f"AC-7.1: {failures}"


# --- AC-7.2: status reads only the lock -----------------------------------------------------------------------------


def test_status_reads_only_lock(tmp_path: Path) -> None:
    """AC-7.2: with every process start and socket refused, `status` completes, opening the lock JSON and no other
    file."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        installed = engine.run(root=project.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url))
        patch.chdir(path=project.root)
        with fx.recording_opens() as opened, no_process_no_socket() as attempts:
            outcome = engine.run(root=project.root, arguments=STATUS_ARGUMENTS)
        seen = opened_paths(record=opened)
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    assert attempts == [], f"status started a process or opened a socket (AC-7.2): {attempts}"
    assert outcome.status == EXIT_SUCCESS, f"status: {outcome.described()}"
    assert sorted(seen) == [(project.root / LOCK_PATH).resolve()], "status opened more than the lock JSON (AC-7.2)"


# --- AC-7.3: status without a lock ----------------------------------------------------------------------------------


def test_status_no_lock(tmp_path: Path) -> None:
    """AC-7.3: without a lock, `status` reports it with exit 21, in process and through the entry script, writing
    nothing."""
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    before = fx.snapshot(root=project.root)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        outcomes = {
            "in process": engine.run(root=project.root, arguments=STATUS_ARGUMENTS),
            "entry script": engine.run(root=project.root, arguments=STATUS_ARGUMENTS, child=True),
        }
    failures = {
        name: outcome.described()
        for name, outcome in outcomes.items()
        if outcome.status != EXIT_NO_LOCK or not outcome.text().strip()
    }
    assert failures == {}, f"status without a lock does not report it with exit {EXIT_NO_LOCK}: {failures}"
    assert changed_paths(before=before, after=fx.snapshot(root=project.root)) == [], "status without a lock wrote"


# --- UB-4: config/toolchain.json is never the lock ------------------------------------------------------------------


def test_toolchain_manifest_untouched(tmp_path: Path) -> None:
    """UB-4, D1: the lock files are not `config/toolchain.json`, and `install`, `verify --offline` and `verify` in a
    project that holds a decoy `config/toolchain.json` never open it and leave it as it was."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    decoy = project.root / TOOLCHAIN_PATH
    fx.write_bytes(path=decoy, data=TOOLCHAIN_DECOY)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_engine(patch=patch)
        lock_module = engine.module(name=LOCK_MODULE, names=(NAME_LOCK_PATH, NAME_CHECKSUM_PATH))
        lock_files = (lock_module.LOCK_PATH, lock_module.CHECKSUM_PATH)
        patch.chdir(path=project.root)
        with fx.recording_opens() as opened:
            runs = {
                "install": engine.run(
                    root=project.root,
                    arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP),
                ),
                "verify --offline": engine.run(root=project.root, arguments=verify_arguments(offline=True)),
                "verify": engine.run(
                    root=project.root, arguments=verify_arguments(offline=False, source=framework.url)
                ),
            }
        decoy_opened = decoy.resolve() in opened_paths(record=opened)
    assert lock_files == (LOCK_PATH, CHECKSUM_PATH), f"the lock files are {lock_files}, not design D1's"
    assert TOOLCHAIN_PATH not in lock_files, "the lock is config/toolchain.json (UB-4)"
    failures = {name: run.described() for name, run in runs.items() if run.status != EXIT_SUCCESS}
    assert failures == {}, f"runs that did not succeed: {failures}"
    assert not decoy_opened, f"the engine opened {TOOLCHAIN_PATH} (UB-4, D1)"
    assert decoy.read_bytes() == TOOLCHAIN_DECOY, f"the engine changed {TOOLCHAIN_PATH}"


# ====================================================================================================================
# Task 6.1: `plan` and `apply` (design § Data flow `plan`, `make_plan` and `apply`; D2, D8, D10, D14)
# ====================================================================================================================

# --- The engine's names of task 6.3 (design § Components, D9) -------------------------------------------------------
COMMANDS_MODULE = "commands"
SETTINGS_MODULE = "framework_settings"
NAME_PLAN_COMMAND = "PlanCommand"
NAME_APPLY_COMMAND = "ApplyCommand"
NAME_RELEASE_TAG_KEY = "release_tag_key"
NAME_WRITE_ATOMICALLY = "write_atomically"
NAME_SETTINGS_ERROR = "SettingsError"
KWARG_NAME = "name"

# --- The command line of `plan` and `apply` (D14) -------------------------------------------------------------------
VERB_PLAN = "plan"
VERB_APPLY = "apply"
#: AC-4.1's form of the tag option: the string joined to it, so a string that opens with `-` is still its value.
RELEASE_EQUALS = f"{OPTION_RELEASE}="
#: A source no fetch may reach: `plan` without a lock refuses before the cache (D8 "Order").
MISSING_SOURCE_NAME = "no-framework.git"

# --- What `plan` prints (§ Data flow `plan` step 4) -----------------------------------------------------------------
REPLACE = "replace"
ADD = "add"
REMOVE = "remove"
CHANGED_SINCE_INSTALL = "changed since install"
#: The categories in the order `plan` prints them.
PLAN_CATEGORIES: Tuple[str, ...] = (REPLACE, ADD, REMOVE, CHANGED_SINCE_INSTALL)
PLAN_SEPARATOR = "\t"
PLAN_LINE = "{category}\t{path}"
#: Where `printed_plan` files a line that is not a category, a TAB and a path.
UNREAD_CATEGORY = ""

# --- Tags (AC-4.1, AC-4.3) ------------------------------------------------------------------------------------------
#: A release tag that orders before every fixture release, which the source does not hold.
EARLIER_TAG = "v2000.01.01"
#: A tag of the release form whose date is no calendar date.
NO_CALENDAR_DATE = "v2026.13.01"
#: Strings `release_tag_key` rejects: a branch, nothing, no calendar date, padding, a capital, short fields, a ref, a
#: line feed, a trailing dot, an option's dashes and digits that are not ASCII.
NON_TAG_EXAMPLES: Tuple[str, ...] = (
    fx.TRUNK,
    "",
    NO_CALENDAR_DATE,
    "v2000.02.30",
    "v2000.01.03 ",
    " v2000.01.03",
    "V2000.01.03",
    "v2000.1.3",
    "refs/tags/v2000.01.03",
    "v2000.01.03\n",
    "v2000.01.03.",
    "-v2000.01.03",
    OPTION_RELEASE,
    "v\uff12\uff10\uff10\uff10.01.03",
)
#: Near-misses of the tag form: field widths around the right ones, any month and day, an optional fourth field.
TAG_LIKE_PATTERN = r"v[0-9]{3,5}\.[0-9]{1,3}\.[0-9]{1,3}(?:\.[0-9]{0,3})?"
NON_TAG_TEXT_SIZE = 24
NON_TAG_PROPERTY_EXAMPLES = 150

# --- The branches (design D2) ---------------------------------------------------------------------------------------
BRANCH_PREFIX = "framework-update-"
#: `framework-update-<tag>` of the release the update installs.
UPDATE_BRANCH = f"{BRANCH_PREFIX}{fx.NEWER_TAG}"
#: The hand-run forms `framework-update-<YYYYMMDD>` and `framework-update-<YYYYMMDD>-<N>`, accepted for any release.
HAND_RUN_BRANCH = f"{BRANCH_PREFIX}20261227"
SECOND_HAND_RUN_BRANCH = f"{BRANCH_PREFIX}20261227-2"
THIRD_HAND_RUN_BRANCH = f"{BRANCH_PREFIX}20261227-3"
#: The branch of a release other than the one `apply` installs (AC-5.3).
OTHER_RELEASE_BRANCH = f"{BRANCH_PREFIX}{fx.OLDER_TAG}"

# --- The roots AC-5.3 refuses ---------------------------------------------------------------------------------------
WORKTREE_MODIFIED = "modified"
WORKTREE_STAGED = "staged"
WORKTREE_UNTRACKED = "untracked"
ROOT_MAIN = "main"
ROOT_OTHER_RELEASE = "another release's branch"
ROOT_DETACHED = "detached HEAD"
#: The roots whose `apply` the entry script runs; `cli.main` runs the others in process.
CHILD_REFUSALS: FrozenSet[str] = frozenset({WORKTREE_STAGED, ROOT_MAIN, ROOT_DETACHED})

# --- The fixture's own git calls ------------------------------------------------------------------------------------
INSTALL_COMMIT = "Install the framework"
EDIT_COMMIT = "Edit the installed files"
WORKTREE_ADD: Tuple[str, ...] = ("worktree", "add", "--quiet")
NEW_BRANCH_FLAG = "-b"
DETACH_FLAG = "--detach"
STAGE: Tuple[str, ...] = ("add", "--")
HIDE_UNTRACKED: Tuple[str, ...] = ("config", "status.showUntrackedFiles", "no")
PLAIN_STATUS: Tuple[str, ...] = ("status", "--porcelain")
#: The status `apply` judges the tree by (§ Git calls "Calls").
ENGINE_STATUS: Tuple[str, ...] = ("status", "--porcelain", "--untracked-files=normal")
REV_PARSE_HEAD: Tuple[str, ...] = ("rev-parse", "HEAD")
HEAD_REF_NAME: Tuple[str, ...] = ("rev-parse", "--symbolic-full-name", "HEAD")
EVERY_REF: Tuple[str, ...] = ("for-each-ref", "--format=%(refname) %(objectname)")
STAGED_ENTRIES: Tuple[str, ...] = ("ls-files", "--stage")
INDEX_FILE: Tuple[str, ...] = ("rev-parse", "--git-path", "index")
INFO_EXCLUDE = "info/exclude"
CREDENTIALS_EXCLUDE = f"{LINE_FEED}{CREDENTIALS_DIR}/{LINE_FEED}".encode(encoding=TEXT_ENCODING)
UNTRACKED_NOTE = "notes.txt"
UNTRACKED_BYTES = b"An untracked note\n"
#: A file the project holds where the newer release adds one (AC-4.5's last clause).
PROJECT_AGENT = b'{"name": "the project agent"}\n'
#: The git subcommands that commit, push or reach a remote (AC-5.4).
REMOTE_COMMANDS: FrozenSet[str] = frozenset({"commit", "push", "pull", "remote", "ls-remote"})

# --- AC-5.5's seam --------------------------------------------------------------------------------------------------
#: The write of `apply` the seam fails: the third, so two paths are written before it.
FAILING_WRITE = 3
INJECTED_FAILURE = "{name}: cannot be written: a failure the test injects (AC-5.5)"

# --- AC-10.1's table (D10; § Git calls "Calls" and "Process"; R2 §1) ------------------------------------------------
KIND_SUCCESS = "success"
KIND_REFUSAL = "refusal"
KIND_GIT_FAILURE = "git failure"
#: Each kind of row and its exit status.
KIND_STATUSES: Mapping[str, int] = MappingProxyType(
    {KIND_SUCCESS: EXIT_SUCCESS, KIND_REFUSAL: EXIT_REFUSED, KIND_GIT_FAILURE: EXIT_ERROR}
)
#: An existing directory that is not a git repository, its name holding a space.
NOT_A_REPOSITORY = "not a repository"
NOT_A_REPOSITORY_FILE = "README.txt"
NOT_A_REPOSITORY_BYTES = b"No git repository here\n"
FETCH_OPTIONS: Tuple[str, ...] = ("--no-auto-gc", "--no-tags", "--quiet")
FETCH_REFSPECS: Tuple[str, ...] = ("refs/tags/v*:refs/tags/v*", "refs/heads/main:refs/remotes/framework/main")
#: What the reason of a failed fetch names its step by.
FETCH_STEP = " ".join((FETCH_COMMAND, *FETCH_OPTIONS))
#: What a reason holds where git's message named the source.
SOURCE_PLACEHOLDER = "<source>"
SCRATCH_CACHE = "scratch-cache.git"
SCRATCH_INIT: Tuple[str, ...] = ("init", "--quiet", "--bare")
GIT_DIR_FLAG = "--git-dir={path}"


# --- The update states (AC-4.5's clauses over the fixture; § Correctness Properties AC-5.1, AC-5.2) -----------------


@dataclass(frozen=True)
class Edit:
    """A change a project makes to an installed path before an update: its new bytes, or None to delete the file."""

    path: str
    data: Optional[bytes]


@dataclass(frozen=True)
class UpdateCase:
    """One update from the older release to the newer: the project's name, its edits, the plan `plan` prints for it
    (category to paths, the fixture's literal), the paths the new lock leaves to the merge, and whether the entry script
    runs `apply`."""

    name: str
    edits: Tuple[Edit, ...]
    plan: Mapping[str, Tuple[str, ...]]
    left_to_merge: Tuple[str, ...]
    child: bool


#: The plan from the older release to the newer for an untouched dual install with the `github` group.
UNEDITED_PLAN: Mapping[str, Tuple[str, ...]] = MappingProxyType(
    {
        REPLACE: (fx.HOOKS_TARGET, fx.GUIDE_TARGET, fx.TOOL_TARGET),
        ADD: (fx.ADDED_RULE_TARGET, fx.ADDED_AGENT_TARGET),
        REMOVE: (fx.DROPPED_RULE_TARGET,),
        CHANGED_SINCE_INSTALL: (),
    }
)
#: A state with a path in each category: a locked file edited that the target keeps and one it changes, a locked file
#: deleted that the target keeps (not the only git hook: `apply` refuses a tree without `.githooks/`, design UB-8),
#: and a project file where the target adds one.
EACH_CATEGORY = UpdateCase(
    name="each-category",
    edits=(
        Edit(path=fx.HOUSE_RULES_TARGET, data=fx.HOUSE_RULES + LOCAL_EDIT),
        Edit(path=fx.TOOL_TARGET, data=fx.TOOL_OLDER + LOCAL_EDIT),
        Edit(path=fx.UTIL_TARGET, data=None),
        Edit(path=fx.ADDED_AGENT_TARGET, data=PROJECT_AGENT),
    ),
    plan=MappingProxyType(
        {
            REPLACE: (fx.HOOKS_TARGET, fx.GUIDE_TARGET),
            ADD: (fx.ADDED_RULE_TARGET,),
            REMOVE: (fx.DROPPED_RULE_TARGET,),
            CHANGED_SINCE_INSTALL: (fx.HOUSE_RULES_TARGET, fx.TOOL_TARGET, fx.UTIL_TARGET, fx.ADDED_AGENT_TARGET),
        }
    ),
    left_to_merge=(fx.HOUSE_RULES_TARGET, fx.TOOL_TARGET, fx.UTIL_TARGET, fx.ADDED_AGENT_TARGET),
    child=True,
)
#: A state whose changed paths include one the target drops, which the new lock does not record.
DROPPED_CHANGED = UpdateCase(
    name="dropped-changed",
    edits=(
        Edit(path=fx.DROPPED_RULE_TARGET, data=fx.DROPPED_RULE + LOCAL_EDIT),
        Edit(path=fx.UTIL_TARGET, data=fx.UTIL + LOCAL_EDIT),
    ),
    plan=MappingProxyType(
        {
            REPLACE: (fx.HOOKS_TARGET, fx.GUIDE_TARGET, fx.TOOL_TARGET),
            ADD: (fx.ADDED_RULE_TARGET, fx.ADDED_AGENT_TARGET),
            REMOVE: (),
            CHANGED_SINCE_INSTALL: (fx.DROPPED_RULE_TARGET, fx.UTIL_TARGET),
        }
    ),
    left_to_merge=(fx.UTIL_TARGET,),
    child=False,
)
UPDATE_CASES: Tuple[UpdateCase, ...] = (EACH_CATEGORY, DROPPED_CHANGED)


# --- Running `plan` and `apply` -------------------------------------------------------------------------------------


def load_update_engine(*, patch: pytest.MonkeyPatch, names: Sequence[str] = ()) -> Engine:
    """`load_engine`, then `commands.PlanCommand` and `commands.ApplyCommand` asserted defined (design § Components):
    until task 6.3 builds them, every row of task 6.1 fails on that assertion."""
    engine = load_engine(patch=patch, names=names)
    engine.module(name=COMMANDS_MODULE, names=(NAME_PLAN_COMMAND, NAME_APPLY_COMMAND))
    return engine


def plan_arguments(*, tag: str, source: str) -> List[str]:
    """`plan --release <tag> --source <source>` (D14)."""
    return [VERB_PLAN, OPTION_RELEASE, tag, OPTION_SOURCE, source]


def apply_arguments(*, tag: str, source: str) -> List[str]:
    """`apply --release <tag> --source <source>` (D14)."""
    return [VERB_APPLY, OPTION_RELEASE, tag, OPTION_SOURCE, source]


def plan_lines(*, plan: Mapping[str, Sequence[str]]) -> List[str]:
    """The lines `plan` prints for `plan` (category to paths): each category in print order, its paths sorted, each
    line the category, a TAB and the path (§ Data flow `plan` step 4)."""
    return [
        PLAN_LINE.format(category=category, path=path)
        for category in PLAN_CATEGORIES
        for path in sorted(plan[category])
    ]


def printed_plan(*, outcome: Outcome) -> Dict[str, List[str]]:
    """The paths `outcome`'s standard output names per category, each line read as the category, a TAB and the path;
    a line without a TAB is filed whole under `UNREAD_CATEGORY`."""
    plan: Dict[str, List[str]] = {category: [] for category in PLAN_CATEGORIES}
    for line in outcome.lines():
        category, separator, path = line.partition(PLAN_SEPARATOR)  # str.partition takes its separator positionally
        if separator:
            plan.setdefault(category, []).append(path)
        else:
            plan.setdefault(UNREAD_CATEGORY, []).append(line)
    return plan


def reason_lines(*, outcome: Outcome) -> List[str]:
    """The lines of `outcome`'s reasons that are not blank."""
    return [line for line in outcome.log.splitlines() if line.strip()]


def names_text(*, outcome: Outcome, text: str) -> bool:
    """`outcome` names `text`, as it is or as its `repr`."""
    printed = outcome.text()
    return text in printed or repr(text) in printed


def target_files(*, tag: str) -> Dict[str, bytes]:
    """The framework files of `tag` for a dual project with the `github` group: install path to installed content."""
    return expected_files(tag=tag, trees=DUAL, groups=GITHUB_GROUP)


# --- The update projects --------------------------------------------------------------------------------------------


def make_edits(*, root: Path, edits: Sequence[Edit]) -> None:
    """Each of `edits` under `root`: the file written with its bytes, or deleted."""
    for edit in edits:
        if edit.data is None:
            (root / edit.path).unlink()
        else:
            fx.write_bytes(path=root / edit.path, data=edit.data)


def installed_project(*, engine: Engine, tmp_path: Path, framework: Any, name: str, edits: Sequence[Edit] = ()) -> Any:
    """A dual project `name` with the older release installed in process with the `github` group, the install
    committed, then `edits` made and committed."""
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL, name=name)
    installed = engine.run(
        root=project.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
    )
    assert installed.status == EXIT_SUCCESS, f"install in {name}: {installed.described()}"
    project.commit_all(message=INSTALL_COMMIT)
    if edits:
        make_edits(root=project.root, edits=edits)
        project.commit_all(message=EDIT_COMMIT)
    return project


def add_worktree(*, project: Any, tmp_path: Path, name: str, branch: Optional[str]) -> Path:
    """A linked worktree of `project` at `tmp_path / name`, on the new branch `branch`, or on a detached HEAD for
    None."""
    path = tmp_path / name
    head = [DETACH_FLAG] if branch is None else [NEW_BRANCH_FLAG, branch]
    project.git(args=[*WORKTREE_ADD, *head, path.as_posix()])
    return path


@dataclass(frozen=True)
class UpdateRun:
    """One update of an `UpdateCase` in its `framework-update-<tag>` worktree: the outcomes of `plan` and `apply`, and
    the worktree's `snapshot` before and after."""

    case: UpdateCase
    planned: Outcome
    applied: Outcome
    before: Mapping[str, Optional[bytes]]
    after: Mapping[str, Optional[bytes]]


def run_update(*, engine: Engine, tmp_path: Path, framework: Any, case: UpdateCase) -> UpdateRun:
    """`case`'s project with the older release installed and its edits committed, then `plan` and `apply` of the
    newer release in a new worktree on `framework-update-<newer tag>`."""
    project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name=case.name, edits=case.edits)
    worktree = add_worktree(project=project, tmp_path=tmp_path, name=f"{case.name}-update", branch=UPDATE_BRANCH)
    before = fx.snapshot(root=worktree)
    planned = engine.run(root=worktree, arguments=plan_arguments(tag=fx.NEWER_TAG, source=framework.url))
    applied = engine.run(
        root=worktree, arguments=apply_arguments(tag=fx.NEWER_TAG, source=framework.url), child=case.child
    )
    return UpdateRun(case=case, planned=planned, applied=applied, before=before, after=fx.snapshot(root=worktree))


# --- What `apply` leaves (AC-5.1, AC-5.2) ---------------------------------------------------------------------------


def files_only(*, snapshot: Mapping[str, Optional[bytes]]) -> Dict[str, bytes]:
    """The files of a `snapshot`, path to bytes, without its directories."""
    return {path: data for path, data in snapshot.items() if data is not None}


def apply_failures(
    *,
    before: Mapping[str, Optional[bytes]],
    after: Mapping[str, Optional[bytes]],
    plan: Mapping[str, Sequence[str]],
    target: Mapping[str, bytes],
) -> List[str]:
    """Each way `after` departs from AC-5.1 for `plan`, what `plan` printed for `before`: a `replace` or `add` file
    without the target's bytes, a `remove` path still there, a `changed since install` path not as it was, and a
    change to any path but those and the two lock files."""
    old = files_only(snapshot=before)
    new = files_only(snapshot=after)
    failures = [
        f"{path} holds {new.get(path)!r}, not the target's {target.get(path)!r}"
        for path in (*plan[REPLACE], *plan[ADD])
        if new.get(path) != target.get(path)
    ]
    failures.extend(f"the {REMOVE} path {path} is still there" for path in plan[REMOVE] if path in new)
    failures.extend(
        f"the {CHANGED_SINCE_INSTALL} path {path} went from {old.get(path)!r} to {new.get(path)!r}"
        for path in plan[CHANGED_SINCE_INSTALL]
        if new.get(path) != old.get(path)
    )
    changed = sorted(path for path in {*old, *new} if old.get(path) != new.get(path))
    expected = sorted({*plan[REPLACE], *plan[ADD], *plan[REMOVE], *LOCK_FILES})
    if changed != expected:
        failures.append(f"apply changed {changed}, not the planned paths and the lock files {expected}")
    return failures


def update_lock_failures(
    *, after: Mapping[str, Optional[bytes]], tag: str, files: Mapping[str, bytes], left_to_merge: Sequence[str]
) -> List[str]:
    """Each way the lock files in `after` are not those `apply` of `tag` writes for the target `files` over the
    `github` group (AC-5.2): one checksum line per target file with its target digest, and the JSON's tag, groups,
    files and `left_to_merge`."""
    failures: List[str] = []
    expected_checksums = checksum_file(digests=file_digests(files=files))
    if after.get(CHECKSUM_PATH) != expected_checksums:
        failures.append(f"{CHECKSUM_PATH} holds {after.get(CHECKSUM_PATH)!r}, not {expected_checksums!r}")
    document, problem = lock_document(data=after.get(LOCK_PATH))
    if document is None:
        return [*failures, problem]
    expected = {
        FIELD_RELEASE_TAG: tag,
        FIELD_GROUPS: sorted(GITHUB_GROUP),
        FIELD_FILES: {path: fx.INSTALL_SOURCES[path] for path in files},
        FIELD_LEFT_TO_MERGE: sorted(left_to_merge),
    }
    failures.extend(
        f"{LOCK_PATH} {name} is {document.get(name)!r}, not {value!r}"
        for name, value in expected.items()
        if document.get(name) != value
    )
    return failures


def update_failures(*, run: UpdateRun, target: Mapping[str, bytes]) -> List[str]:
    """Each way `run` departs from AC-5.1 and AC-5.2: `plan`'s lines, `apply`'s status, the paths it changed, and the
    lock it wrote, whose `left_to_merge` is the target paths `plan` named `changed since install`."""
    failures: List[str] = []
    expected_lines = plan_lines(plan=run.case.plan)
    if run.planned.status != EXIT_SUCCESS or run.planned.lines() != expected_lines:
        failures.append(f"plan does not print {expected_lines}: {run.planned.described()}")
    if run.applied.status != EXIT_SUCCESS:
        failures.append(f"apply: {run.applied.described()}")
    printed = printed_plan(outcome=run.planned)
    merged = sorted(path for path in printed[CHANGED_SINCE_INSTALL] if path in target)
    if merged != sorted(run.case.left_to_merge):
        failures.append(f"the target paths plan names {CHANGED_SINCE_INSTALL} are {merged}")
    failures.extend(apply_failures(before=run.before, after=run.after, plan=printed, target=target))
    failures.extend(
        update_lock_failures(after=run.after, tag=fx.NEWER_TAG, files=target, left_to_merge=run.case.left_to_merge)
    )
    return failures


# --- Refusals (D10, AC-5.3, AC-10.3) --------------------------------------------------------------------------------


def refusal_problems(*, outcome: Outcome, changed: Sequence[str]) -> List[str]:
    """Each way a refusal departs from D10 and AC-10.3: an exit other than 22, no reason line, a changed path."""
    problems = [] if outcome.status == EXIT_REFUSED else [f"exit {outcome.status}, not {EXIT_REFUSED}"]
    if not reason_lines(outcome=outcome):
        problems.append("no reason line")
    if changed:
        problems.append(f"it changed {list(changed)}")
    return problems


def refusal_failures(*, results: Mapping[str, Tuple[Outcome, Sequence[str]]]) -> Dict[str, List[str]]:
    """Each refusal of `results` (name to its outcome and the paths it changed) that departs from D10 or AC-10.3."""
    failures: Dict[str, List[str]] = {}
    for name, (outcome, changed) in results.items():
        problems = refusal_problems(outcome=outcome, changed=changed)
        if problems:
            failures[name] = [*problems, outcome.described()]
    return failures


def dirty_worktrees(*, project: Any, tmp_path: Path) -> Dict[str, Path]:
    """Worktrees of `project` on branches D2 accepts whose trees are not clean: a modified file, a staged one, and an
    untracked one, which `status.showUntrackedFiles=no` in the project's config hides from a plain `git status`."""
    modified = add_worktree(project=project, tmp_path=tmp_path, name=WORKTREE_MODIFIED, branch=UPDATE_BRANCH)
    fx.write_bytes(path=modified / fx.HOUSE_RULES_TARGET, data=fx.HOUSE_RULES + LOCAL_EDIT)
    staged = add_worktree(project=project, tmp_path=tmp_path, name=WORKTREE_STAGED, branch=HAND_RUN_BRANCH)
    fx.write_bytes(path=staged / fx.UTIL_TARGET, data=fx.UTIL + LOCAL_EDIT)
    project.git(args=[*STAGE, fx.UTIL_TARGET], cwd=staged)
    project.git(args=HIDE_UNTRACKED)
    untracked = add_worktree(project=project, tmp_path=tmp_path, name=WORKTREE_UNTRACKED, branch=SECOND_HAND_RUN_BRANCH)
    fx.write_bytes(path=untracked / UNTRACKED_NOTE, data=UNTRACKED_BYTES)
    return {WORKTREE_MODIFIED: modified, WORKTREE_STAGED: staged, WORKTREE_UNTRACKED: untracked}


def wrong_branch_roots(*, project: Any, tmp_path: Path) -> Dict[str, Path]:
    """Clean trees of `project` on branches D2 refuses for the newer release: `main`, the older release's branch and a
    detached HEAD."""
    return {
        ROOT_MAIN: project.root,
        ROOT_OTHER_RELEASE: add_worktree(
            project=project, tmp_path=tmp_path, name="other-release", branch=OTHER_RELEASE_BRANCH
        ),
        ROOT_DETACHED: add_worktree(project=project, tmp_path=tmp_path, name="detached", branch=None),
    }


def guarded_files(*, root: Path) -> Dict[str, Optional[bytes]]:
    """Both lock files and both markers under `root`, each path's bytes, None where it is not a file (AC-10.3)."""
    paths = (*LOCK_FILES, *marker_paths(trees=DUAL))
    return {path: (root / path).read_bytes() if (root / path).is_file() else None for path in paths}


@dataclass(frozen=True)
class RefusalCase:
    """One refusal of AC-10.3: its name, the root it runs from, its verb and tag, and whether the entry script runs
    it."""

    name: str
    root: Path
    verb: str
    tag: str
    child: bool

    def arguments(self, *, source: str) -> List[str]:
        """`<verb> --release <tag> --source <source>`, the shape `plan`, `apply` and `install` share."""
        return [self.verb, OPTION_RELEASE, self.tag, OPTION_SOURCE, source]


#: The tags `plan` refuses with the older release locked (AC-4.1 to AC-4.3), each with whether the entry script runs it.
PLAN_REFUSED_TAGS: Tuple[Tuple[str, bool], ...] = (
    (fx.TRUNK, False),
    (NO_CALENDAR_DATE, True),
    (EARLIER_TAG, False),
    (fx.SIDE_TAG, True),
    (fx.ABSENT_TAG, False),
)
#: The tags `apply` refuses in a clean worktree on a branch D2 accepts, each with whether the entry script runs it.
APPLY_REFUSED_TAGS: Tuple[Tuple[str, bool], ...] = ((fx.TRUNK, True), (EARLIER_TAG, False), (fx.SIDE_TAG, True))


def refusal_cases(*, project: Path, lockless: Path, apply_roots: Mapping[str, Path], clean: Path) -> List[RefusalCase]:
    """Every refusal of `plan`, `apply` and `install` (AC-1.5, AC-1.6, AC-4.1 to AC-4.4, AC-5.3): `project` holds the
    older release, `lockless` no lock, `apply_roots` are AC-5.3's roots and `clean` a clean worktree on a hand-run
    branch."""
    cases = [
        RefusalCase(name=f"plan of {tag!r}", root=project, verb=VERB_PLAN, tag=tag, child=child)
        for tag, child in PLAN_REFUSED_TAGS
    ]
    cases.extend(
        RefusalCase(name=f"apply: {name}", root=root, verb=VERB_APPLY, tag=fx.NEWER_TAG, child=name in CHILD_REFUSALS)
        for name, root in apply_roots.items()
    )
    cases.extend(
        RefusalCase(name=f"apply of {tag!r}", root=clean, verb=VERB_APPLY, tag=tag, child=child)
        for tag, child in APPLY_REFUSED_TAGS
    )
    cases.extend(
        (
            RefusalCase(name="plan without a lock", root=lockless, verb=VERB_PLAN, tag=fx.NEWER_TAG, child=True),
            RefusalCase(name="apply without a lock", root=lockless, verb=VERB_APPLY, tag=fx.NEWER_TAG, child=False),
            RefusalCase(name="install over the lock", root=project, verb=VERB_INSTALL, tag=fx.NEWER_TAG, child=False),
            RefusalCase(name="install of 'main'", root=lockless, verb=VERB_INSTALL, tag=fx.TRUNK, child=True),
        )
    )
    return cases


def refused_run(*, engine: Engine, case: RefusalCase, source: str) -> List[str]:
    """`case` run once: each way it departs from D10 and AC-10.3, an exit other than 22, no reason, or a change to the
    `snapshot`, a lock file or a marker under its root."""
    before = fx.snapshot(root=case.root)
    guarded = guarded_files(root=case.root)
    outcome = engine.run(root=case.root, arguments=case.arguments(source=source), child=case.child)
    problems = refusal_problems(
        outcome=outcome, changed=changed_paths(before=before, after=fx.snapshot(root=case.root))
    )
    guarded_after = guarded_files(root=case.root)
    if guarded_after != guarded:
        problems.append(f"the lock files or markers changed: {changed_paths(before=guarded, after=guarded_after)}")
    return [*problems, outcome.described()] if problems else []


# --- AC-5.4: the repository and the credentials ---------------------------------------------------------------------


def ignore_credentials(*, project: Any) -> None:
    """`credentials/` in the project's `info/exclude`, which its linked worktrees share, so a credentials file in one
    leaves its tree clean."""
    exclude = project.root / fx.GIT_DIR_NAME / INFO_EXCLUDE
    existing = exclude.read_bytes() if exclude.is_file() else b""
    fx.write_bytes(path=exclude, data=existing + CREDENTIALS_EXCLUDE)


def index_digest(*, project: Any, worktree: Path) -> str:
    """The SHA-256 of `worktree`'s index file, the one `rev-parse --git-path index` names."""
    named = Path(project.git(args=INDEX_FILE, cwd=worktree).strip())
    index = named if named.is_absolute() else worktree / named
    return sha256_hex(data=index.read_bytes())


def repository_state(*, project: Any, worktree: Path) -> Dict[str, str]:
    """What AC-5.4 keeps: the worktree's HEAD and the ref it names, the main checkout's HEAD, every ref, the staged
    entries and the index file's digest."""
    return {
        "HEAD": project.git(args=REV_PARSE_HEAD, cwd=worktree),
        "the ref HEAD names": project.git(args=HEAD_REF_NAME, cwd=worktree),
        "the main checkout's HEAD": project.git(args=REV_PARSE_HEAD),
        "every ref": project.git(args=EVERY_REF, cwd=worktree),
        "the staged entries": project.git(args=STAGED_ENTRIES, cwd=worktree),
        "the index file": index_digest(project=project, worktree=worktree),
    }


# --- AC-5.5's seam --------------------------------------------------------------------------------------------------


def relative_target(*, root: Path, given: Any) -> str:
    """The path `given` to a write as an install path below `root`, or whole when it lies outside."""
    target = Path(os.fsdecode(filename=given)).resolve()
    try:
        return target.relative_to(root.resolve()).as_posix()
    except ValueError:
        return target.as_posix()


class FailingWrites:
    """A stand-in for `framework_settings.write_atomically` that raises the module's `SettingsError` on its `failing`th
    call and delegates every other to the real one; `written` lists the paths below `root` written, in order."""

    def __init__(self, *, settings: ModuleType, root: Path, failing: int) -> None:
        self.settings = settings
        self.real = settings.write_atomically
        self.root = root
        self.failing = failing
        self.calls = 0
        self.written: List[str] = []

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        self.calls += 1
        if self.calls == self.failing:
            raise self.settings.SettingsError(message=INJECTED_FAILURE.format(name=kwargs.get(KWARG_NAME)))
        self.real(*args, **kwargs)
        self.written.append(relative_target(root=self.root, given=kwargs.get(fx.KWARG_PATH, args[0] if args else "")))


# --- AC-10.1's git failure ------------------------------------------------------------------------------------------


def not_a_repository(*, tmp_path: Path) -> Path:
    """An existing directory under `tmp_path` that is not a git repository, its name holding a space."""
    directory = tmp_path / NOT_A_REPOSITORY
    fx.write_bytes(path=directory / NOT_A_REPOSITORY_FILE, data=NOT_A_REPOSITORY_BYTES)
    return directory


def directory_source_forms(*, directory: Path) -> List[str]:
    """§ Git calls "Process"'s forms of a directory source, longest first: as given, as passed to git
    (`Path.resolve().as_uri()`) and as `Path.resolve().as_posix()`, the form git prints for a `file:` URL."""
    resolved = directory.resolve()
    return sorted({str(directory), resolved.as_uri(), resolved.as_posix()}, key=len, reverse=True)


def git_fetch_message(*, tmp_path: Path, directory: Path) -> str:
    """git's own standard error for § Git calls' fetch from `directory`'s `file:` URL into a scratch bare repository,
    folded to one line, each form of the source replaced by `<source>`: the message AC-10.1's reason carries."""
    scratch = tmp_path / SCRATCH_CACHE
    made = fx.run_bounded(argv=[fx.GIT_PROGRAM, *SCRATCH_INIT, scratch.as_posix()], cwd=tmp_path)
    assert made.returncode == fx.GIT_SUCCESS, fx.outcome(completed=made)
    fetch = [FETCH_COMMAND, *FETCH_OPTIONS, directory.resolve().as_uri(), *FETCH_REFSPECS]
    fetched = fx.run_bounded(argv=[fx.GIT_PROGRAM, GIT_DIR_FLAG.format(path=scratch.as_posix()), *fetch], cwd=tmp_path)
    assert fetched.returncode != fx.GIT_SUCCESS and fetched.stderr.strip(), fx.outcome(completed=fetched)
    message = " ".join(fetched.stderr.split())
    for form in directory_source_forms(directory=directory):
        message = message.replace(form, SOURCE_PLACEHOLDER)  # str.replace takes its values positionally
    return message


@dataclass(frozen=True)
class VerbCase:
    """One row of AC-10.1's table: the verb, the kind of outcome it shows, the root it runs from, its arguments, and
    whether the entry script runs it."""

    verb: str
    kind: str
    root: Path
    arguments: Tuple[str, ...]
    child: bool


def verb_cases(
    *, project: Path, fresh: Path, update: Path, hand_run: Path, source: str, broken: str
) -> Tuple[VerbCase, ...]:
    """AC-10.1's rows after the install: `project` holds the older release, `update` and `hand_run` are its clean
    worktrees on `framework-update-<newer tag>` and on a hand-run branch, `fresh` has no lock, and `broken` names an
    existing directory that is not a git repository."""
    newer, absent = fx.NEWER_TAG, fx.ABSENT_TAG
    return (
        VerbCase(verb=VERB_STATUS, kind=KIND_SUCCESS, root=project, arguments=STATUS_ARGUMENTS, child=False),
        VerbCase(
            verb=VERB_VERIFY,
            kind=KIND_SUCCESS,
            root=project,
            arguments=tuple(verify_arguments(offline=True)),
            child=True,
        ),
        VerbCase(
            verb=VERB_VERIFY,
            kind=KIND_SUCCESS,
            root=project,
            arguments=tuple(verify_arguments(offline=False, source=source)),
            child=False,
        ),
        VerbCase(
            verb=VERB_PLAN,
            kind=KIND_SUCCESS,
            root=project,
            arguments=tuple(plan_arguments(tag=newer, source=source)),
            child=True,
        ),
        VerbCase(
            verb=VERB_PLAN,
            kind=KIND_REFUSAL,
            root=project,
            arguments=tuple(plan_arguments(tag=fx.TRUNK, source=source)),
            child=False,
        ),
        VerbCase(
            verb=VERB_PLAN,
            kind=KIND_GIT_FAILURE,
            root=project,
            arguments=tuple(plan_arguments(tag=absent, source=broken)),
            child=False,
        ),
        VerbCase(
            verb=VERB_APPLY,
            kind=KIND_SUCCESS,
            root=update,
            arguments=tuple(apply_arguments(tag=newer, source=source)),
            child=False,
        ),
        VerbCase(
            verb=VERB_APPLY,
            kind=KIND_REFUSAL,
            root=project,
            arguments=tuple(apply_arguments(tag=newer, source=source)),
            child=True,
        ),
        VerbCase(
            verb=VERB_APPLY,
            kind=KIND_GIT_FAILURE,
            root=hand_run,
            arguments=tuple(apply_arguments(tag=absent, source=broken)),
            child=True,
        ),
        VerbCase(
            verb=VERB_INSTALL,
            kind=KIND_REFUSAL,
            root=project,
            arguments=tuple(install_arguments(tag=newer, source=source)),
            child=False,
        ),
        VerbCase(
            verb=VERB_INSTALL,
            kind=KIND_GIT_FAILURE,
            root=fresh,
            arguments=tuple(install_arguments(tag=fx.OLDER_TAG, source=broken)),
            child=True,
        ),
    )


def git_failure_problems(*, label: str, outcome: Outcome, child: bool, message: str, forms: Sequence[str]) -> List[str]:
    """Each way a git failure's reasons depart from AC-10.1: no line names the step and carries git's `message`, more
    than one reason line from the entry script (which logs at its `basicConfig` level), and a form of the source in
    the output."""
    reasons = reason_lines(outcome=outcome)
    problems: List[str] = []
    if not any(FETCH_STEP in line and message in line for line in reasons):
        problems.append(f"{label}: no reason line names `{FETCH_STEP}` and carries git's message {message!r}")
    if child and len(reasons) != 1:
        problems.append(f"{label}: {len(reasons)} reason lines, not one")
    leaked = [form for form in forms if form in outcome.text()]
    if leaked:
        problems.append(f"{label}: the output holds the source as {leaked}")
    return problems


def verb_case_problems(*, case: VerbCase, outcome: Outcome, message: str, forms: Sequence[str]) -> List[str]:
    """Each way `outcome` departs from AC-10.1 for `case`: its kind's exit status; for a refusal or a git failure, a
    reason line; for a git failure, `git_failure_problems`."""
    label = f"{case.verb} {case.kind}{' through the entry script' if case.child else ''}"
    expected = KIND_STATUSES[case.kind]
    problems = [] if outcome.status == expected else [f"{label}: exit {outcome.status}, not {expected}"]
    if case.kind != KIND_SUCCESS and not reason_lines(outcome=outcome):
        problems.append(f"{label}: no reason line")
    if case.kind == KIND_GIT_FAILURE:
        problems.extend(
            git_failure_problems(label=label, outcome=outcome, child=case.child, message=message, forms=forms)
        )
    return [*problems, f"{label}: {outcome.described()}"] if problems else []


# --- AC-4.1: a string that is no release tag ------------------------------------------------------------------------


def test_plan_refuses_non_tag(tmp_path: Path) -> None:
    """AC-4.1, D8 "Order": for every string `release_tag_key` rejects, passed as `--release=<string>`, `plan` exits 22
    naming the string, with no git process started."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_RELEASE_TAG_KEY,))
        accepted = [text for text in NON_TAG_EXAMPLES if check.release_tag_key(tag=text) is not None]
        assert accepted == [], f"release_tag_key accepts these examples of a non-tag: {accepted}"
        installed = engine.run(
            root=project.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
        )
        assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"

        def rejected(text: str) -> bool:
            return check.release_tag_key(tag=text) is None

        non_tags = st.one_of(
            st.sampled_from(elements=NON_TAG_EXAMPLES),
            st.text(max_size=NON_TAG_TEXT_SIZE),
            st.from_regex(regex=TAG_LIKE_PATTERN, fullmatch=True),
        ).filter(condition=rejected)

        @hypothesis.settings(max_examples=NON_TAG_PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(text=non_tags)
        def plan_refuses(text: str) -> None:
            arguments = [VERB_PLAN, f"{RELEASE_EQUALS}{text}", OPTION_SOURCE, framework.url]
            with fx.recording_processes() as record:
                outcome = engine.run(root=project.root, arguments=arguments)
            started = [call.argv for call in record.git_processes()]
            assert outcome.status == EXIT_REFUSED, f"plan --release={text!r}: {outcome.described()}"
            assert names_text(outcome=outcome, text=text), f"plan does not name {text!r}: {outcome.described()}"
            assert started == [], f"plan --release={text!r} started git before its tag check (D8 'Order'): {started}"

        plan_refuses()


# --- AC-4.3: a tag before the lock's --------------------------------------------------------------------------------


def test_plan_refuses_older_tag(tmp_path: Path) -> None:
    """AC-4.3: with the newer release locked, `plan` of the older release exits 22 naming both tags and writes nothing,
    in process and through the entry script; `plan` of the lock's own tag is not refused and names no path."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    older = plan_arguments(tag=fx.OLDER_TAG, source=framework.url)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        installed = engine.run(
            root=project.root, arguments=install_arguments(tag=fx.NEWER_TAG, source=framework.url, groups=GITHUB_GROUP)
        )
        before = fx.snapshot(root=project.root)
        refused = {
            "in process": engine.run(root=project.root, arguments=older),
            "entry script": engine.run(root=project.root, arguments=older, child=True),
        }
        changed = changed_paths(before=before, after=fx.snapshot(root=project.root))
        same = engine.run(root=project.root, arguments=plan_arguments(tag=fx.NEWER_TAG, source=framework.url))
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    failures = {
        name: outcome.described()
        for name, outcome in refused.items()
        if outcome.status != EXIT_REFUSED or fx.OLDER_TAG not in outcome.text() or fx.NEWER_TAG not in outcome.text()
    }
    assert failures == {}, f"plan of a tag before the lock's does not exit {EXIT_REFUSED} naming both: {failures}"
    assert changed == [], f"the refused plan changed {changed}"
    assert same.status == EXIT_SUCCESS, f"plan of the lock's own tag (AC-4.3: not refused): {same.described()}"
    assert same.lines() == [], f"plan of the lock's own tag names paths: {same.lines()}"


# --- AC-4.4: no lock ------------------------------------------------------------------------------------------------


def test_plan_refuses_without_lock(tmp_path: Path) -> None:
    """AC-4.4: in a project with no lock, `plan` exits 22 with a reason, in process and through the entry script, and
    writes nothing."""
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    arguments = plan_arguments(tag=fx.NEWER_TAG, source=(tmp_path / MISSING_SOURCE_NAME).as_uri())
    before = fx.snapshot(root=project.root)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        outcomes = {
            "in process": engine.run(root=project.root, arguments=arguments),
            "entry script": engine.run(root=project.root, arguments=arguments, child=True),
        }
    failures = {
        name: outcome.described()
        for name, outcome in outcomes.items()
        if outcome.status != EXIT_REFUSED or not reason_lines(outcome=outcome)
    }
    assert failures == {}, f"plan without a lock does not exit {EXIT_REFUSED} with a reason: {failures}"
    assert changed_paths(before=before, after=fx.snapshot(root=project.root)) == [], "plan without a lock wrote"


# --- AC-4.7: plan writes nothing ------------------------------------------------------------------------------------


def test_plan_writes_nothing(tmp_path: Path) -> None:
    """AC-4.7: `plan`, in process and through the entry script, prints the fixture's literal plan of a state with a
    path in each category and leaves the project's `snapshot` unchanged: no project file, no lock, no marker."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    arguments = plan_arguments(tag=fx.NEWER_TAG, source=framework.url)
    runs: Dict[str, Tuple[Outcome, List[str]]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = installed_project(
            engine=engine, tmp_path=tmp_path, framework=framework, name=EACH_CATEGORY.name, edits=EACH_CATEGORY.edits
        )
        before = fx.snapshot(root=project.root)
        for name, child in (("in process", False), ("entry script", True)):
            outcome = engine.run(root=project.root, arguments=arguments, child=child)
            runs[name] = (outcome, changed_paths(before=before, after=fx.snapshot(root=project.root)))
    expected = plan_lines(plan=EACH_CATEGORY.plan)
    details = {name: outcome.described() for name, (outcome, _) in runs.items()}
    assert {name: outcome.status for name, (outcome, _) in runs.items()} == dict.fromkeys(runs, EXIT_SUCCESS), details
    printed = {name: outcome.lines() for name, (outcome, _) in runs.items()}
    assert printed == dict.fromkeys(runs, expected), f"plan does not print {expected}: {details}"
    changed = {name: paths for name, (_, paths) in runs.items()}
    assert changed == dict.fromkeys(runs, []), f"plan changed project paths (AC-4.7): {changed}"


# --- AC-4.8: plan's git calls are isolated --------------------------------------------------------------------------


def test_plan_git_calls_are_isolated(tmp_path: Path) -> None:
    """AC-4.8: every git process of a `plan` and of a `plan` that fetches carries § Git calls' prefix and the child
    mapping of `listing_env()`, runs from the root with no shell, names the source only as a fetch's repository and
    never the project's remote, and nothing under `credentials/` is opened."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL)
    fx.write_bytes(path=project.root / CREDENTIALS_FILE, data=FAKE_TOKEN)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        installed = engine.run(
            root=project.root, arguments=install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
        )
        for variable in ASKPASS_VARIABLES:
            patch.setenv(name=variable, value=ASKPASS_PROGRAM)
        patch.setenv(name=TERMINAL_PROMPT_VARIABLE, value=TERMINAL_PROMPT_ON)
        expected_env = check.listing_env()
        patch.chdir(path=project.root)
        with fx.recording_opens() as opened, fx.recording_processes() as record:
            planned = engine.run(root=project.root, arguments=plan_arguments(tag=fx.NEWER_TAG, source=framework.url))
            fetching = engine.run(root=project.root, arguments=plan_arguments(tag=fx.ABSENT_TAG, source=framework.url))
        processes = [call.argv for call in record.git_processes()]
        fetches = record.git_commands(command=FETCH_COMMAND)
        isolation = fx.isolation_failures(record=record, root=project.root, env=expected_env)
        sources = source_failures(record=record, framework=framework)
        origins = origin_uses(record=record, origin=project.origin)
        credentials = opened.with_part(name=CREDENTIALS_DIR)
    assert installed.status == EXIT_SUCCESS, f"install: {installed.described()}"
    assert planned.status == EXIT_SUCCESS, f"plan: {planned.described()}"
    assert fetching.status == EXIT_REFUSED, f"plan of a tag the source lacks (AC-4.2): {fetching.described()}"
    assert processes, "plan started no git process"
    assert fetches, f"plan of a tag the cache lacks fetched nothing: {processes}"
    assert isolation == [], f"git calls of plan that are not isolated (AC-4.8): {isolation}"
    assert sources == [], f"the source outside a fetch's repository argument (AC-4.8): {sources}"
    assert origins == [], f"git calls of plan that name the project's remote (AC-4.8): {origins}"
    assert credentials == [], f"plan opened paths under credentials/ (AC-4.8): {credentials}"


# --- AC-5.1: apply follows the plan ---------------------------------------------------------------------------------


def test_apply_follows_plan(tmp_path: Path) -> None:
    """AC-5.1, UB-3: in a clean `framework-update-<tag>` worktree whose state puts a path in each category, `apply`
    writes the `replace` and `add` files with the target's bytes, deletes the `remove` paths, leaves the `changed since
    install` files byte-identical and changes nothing else but the lock, which names the target; the paths are the
    ones `plan` prints for the same state."""
    assert all(EACH_CATEGORY.plan[category] for category in PLAN_CATEGORIES), "the state lacks a category (AC-5.1)"
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        run = run_update(engine=engine, tmp_path=tmp_path, framework=framework, case=EACH_CATEGORY)
    target = target_files(tag=fx.NEWER_TAG)
    expected_lines = plan_lines(plan=EACH_CATEGORY.plan)
    assert run.planned.status == EXIT_SUCCESS, f"plan: {run.planned.described()}"
    assert run.planned.lines() == expected_lines, f"plan does not print {expected_lines}: {run.planned.described()}"
    assert run.applied.status == EXIT_SUCCESS, f"apply: {run.applied.described()}"
    failures = apply_failures(before=run.before, after=run.after, plan=printed_plan(outcome=run.planned), target=target)
    assert failures == [], f"apply departs from the plan it follows (AC-5.1): {failures}"
    document, problem = lock_document(data=run.after.get(LOCK_PATH))
    assert document is not None, problem
    named = (document.get(FIELD_RELEASE_TAG), document.get(FIELD_FILES))
    expected = (fx.NEWER_TAG, {path: fx.INSTALL_SOURCES[path] for path in target})
    assert named == expected, f"the lock apply wrote names {named}, not the target {expected}"


# --- AC-5.2: the lock records the target and the paths left to the merge -------------------------------------------


def test_apply_lock_records_target_and_left_to_merge(tmp_path: Path) -> None:
    """AC-5.2: after `apply`, the checksum file holds the target digest of every target file, the changed ones
    included, and `left_to_merge` is the target paths `plan` named `changed since install`, so a changed path the
    target drops is left out; one update runs `apply` in process, the other through the entry script."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        runs = [run_update(engine=engine, tmp_path=tmp_path, framework=framework, case=case) for case in UPDATE_CASES]
    target = target_files(tag=fx.NEWER_TAG)
    failures = {run.case.name: update_failures(run=run, target=target) for run in runs}
    assert failures == {case.name: [] for case in UPDATE_CASES}, f"AC-5.2: {failures}"


# --- AC-5.3: apply outside a clean update worktree ------------------------------------------------------------------


def test_apply_refusals(tmp_path: Path) -> None:
    """AC-5.3, D2: `apply` refuses with exit 22 and a reason, changing nothing, in a tree with a modified, a staged or
    an untracked file (the last hidden by `status.showUntrackedFiles=no`), each on a branch D2 accepts, and in clean
    trees on `main`, on another release's branch and on a detached HEAD."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    results: Dict[str, Tuple[Outcome, Sequence[str]]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        roots = {
            **dirty_worktrees(project=project, tmp_path=tmp_path),
            **wrong_branch_roots(project=project, tmp_path=tmp_path),
        }
        hidden = project.git(args=PLAIN_STATUS, cwd=roots[WORKTREE_UNTRACKED])
        shown = project.git(args=ENGINE_STATUS, cwd=roots[WORKTREE_UNTRACKED])
        arguments = apply_arguments(tag=fx.NEWER_TAG, source=framework.url)
        for name, root in roots.items():
            before = fx.snapshot(root=root)
            outcome = engine.run(root=root, arguments=arguments, child=name in CHILD_REFUSALS)
            results[name] = (outcome, changed_paths(before=before, after=fx.snapshot(root=root)))
    assert hidden == "", f"status.showUntrackedFiles=no does not hide the untracked file: {hidden!r}"
    assert UNTRACKED_NOTE in shown, f"--untracked-files=normal does not show {UNTRACKED_NOTE}: {shown!r}"
    failures = refusal_failures(results=results)
    assert failures == {}, f"apply outside a clean update worktree (AC-5.3): {failures}"


# --- AC-5.4: apply commits nothing ----------------------------------------------------------------------------------


def test_apply_commits_nothing(tmp_path: Path) -> None:
    """AC-5.4: `apply` leaves HEAD, every ref and the index as they were; every git process it starts is an isolated
    call that neither commits, pushes nor reaches a remote, never names the project's `origin`, and nothing under
    `credentials/` is opened."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_LISTING_ENV,))
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        ignore_credentials(project=project)
        worktree = add_worktree(project=project, tmp_path=tmp_path, name="update", branch=UPDATE_BRANCH)
        fx.write_bytes(path=worktree / CREDENTIALS_FILE, data=FAKE_TOKEN)
        unclean = project.git(args=ENGINE_STATUS, cwd=worktree)
        before = repository_state(project=project, worktree=worktree)
        lock_before = (worktree / LOCK_PATH).read_bytes()
        for variable in ASKPASS_VARIABLES:
            patch.setenv(name=variable, value=ASKPASS_PROGRAM)
        patch.setenv(name=TERMINAL_PROMPT_VARIABLE, value=TERMINAL_PROMPT_ON)
        expected_env = check.listing_env()
        patch.chdir(path=worktree)
        with fx.recording_opens() as opened, fx.recording_processes() as record:
            outcome = engine.run(root=worktree, arguments=apply_arguments(tag=fx.NEWER_TAG, source=framework.url))
        processes = [call.argv for call in record.git_processes()]
        isolation = fx.isolation_failures(record=record, root=worktree, env=expected_env)
        remote = [call.argv for call in record.git_processes() if call.git and call.git.command in REMOTE_COMMANDS]
        origins = origin_uses(record=record, origin=project.origin)
        credentials = opened.with_part(name=CREDENTIALS_DIR)
    after = repository_state(project=project, worktree=worktree)
    assert unclean == "", f"the update worktree is not clean before apply: {unclean!r}"
    assert outcome.status == EXIT_SUCCESS, f"apply: {outcome.described()}"
    assert (worktree / LOCK_PATH).read_bytes() != lock_before, "apply did not write the lock"
    assert processes, "apply started no git process"
    assert isolation == [], f"git calls of apply that are not isolated (AC-5.4): {isolation}"
    assert remote == [], f"apply committed, pushed or reached a remote (AC-5.4): {remote}"
    assert origins == [], f"git calls of apply that name the project's remote (AC-5.4): {origins}"
    assert credentials == [], f"apply opened paths under credentials/ (AC-5.4): {credentials}"
    assert after == before, f"apply changed the repository (AC-5.4): before {before}, after {after}"


# --- AC-5.5: an error after the first write -------------------------------------------------------------------------


def test_apply_error_names_written_paths(tmp_path: Path) -> None:
    """AC-5.5: with `framework_settings.write_atomically`, through which `FileWriter` writes, failing on the third
    write of `apply`, `apply` exits 1 and its reasons name each path written before the failure."""
    planned_writes = len(UNEDITED_PLAN[REPLACE]) + len(UNEDITED_PLAN[ADD])
    assert 1 < FAILING_WRITE <= planned_writes, "the seam must fail a later write among the plan's file writes"
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        settings = engine.sibling(name=SETTINGS_MODULE, names=(NAME_WRITE_ATOMICALLY, NAME_SETTINGS_ERROR))
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        worktree = add_worktree(project=project, tmp_path=tmp_path, name="update", branch=UPDATE_BRANCH)
        seam = FailingWrites(settings=settings, root=worktree, failing=FAILING_WRITE)
        patch.setattr(target=settings, name=NAME_WRITE_ATOMICALLY, value=seam)
        outcome = engine.run(root=worktree, arguments=apply_arguments(tag=fx.NEWER_TAG, source=framework.url))
    assert seam.calls >= FAILING_WRITE, (
        f"apply wrote {seam.calls} times, so the seam never failed: {outcome.described()}"
    )
    assert len(seam.written) == FAILING_WRITE - 1, f"the seam let {seam.written} through before it failed"
    assert outcome.status == EXIT_ERROR, f"apply after a failed write: {outcome.described()}"
    unnamed = [path for path in seam.written if path not in outcome.log]
    assert unnamed == [], f"the reasons do not name the written paths {unnamed} (AC-5.5): {outcome.described()}"


# --- AC-10.1: the exit status of each verb --------------------------------------------------------------------------


def test_exit_statuses_per_verb(tmp_path: Path) -> None:
    """AC-10.1, D10: over the verbs, each success exits 0; each refusal exits 22 with a reason line; each git failure, a
    fetch from an existing directory whose name holds a space and that is not a git repository, exits 1 with one
    reason line naming the step and carrying git's message, the source in none of § Git calls' forms."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="project")
    fresh = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="fresh")
    broken = not_a_repository(tmp_path=tmp_path)
    message = git_fetch_message(tmp_path=tmp_path, directory=broken)
    first = VerbCase(
        verb=VERB_INSTALL,
        kind=KIND_SUCCESS,
        root=project.root,
        arguments=tuple(install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)),
        child=True,
    )
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        results = [(first, engine.run(root=first.root, arguments=first.arguments, child=first.child))]
        project.commit_all(message=INSTALL_COMMIT)
        update = add_worktree(project=project, tmp_path=tmp_path, name="update", branch=UPDATE_BRANCH)
        hand_run = add_worktree(project=project, tmp_path=tmp_path, name="hand-run", branch=HAND_RUN_BRANCH)
        cases = verb_cases(
            project=project.root,
            fresh=fresh.root,
            update=update,
            hand_run=hand_run,
            source=framework.url,
            broken=str(broken),
        )
        results.extend((case, engine.run(root=case.root, arguments=case.arguments, child=case.child)) for case in cases)
    forms = directory_source_forms(directory=broken)
    failures = [
        problem
        for case, outcome in results
        for problem in verb_case_problems(case=case, outcome=outcome, message=message, forms=forms)
    ]
    assert failures == [], "AC-10.1:\n" + "\n".join(failures)


# --- AC-10.3: a refusal changes nothing -----------------------------------------------------------------------------


def test_refusals_change_nothing(tmp_path: Path) -> None:
    """AC-10.3: every refusal of `plan`, `apply` and `install`, from the tag checks to the tree and branch checks of
    `apply` and the missing lock, exits 22 with a reason and leaves the `snapshot`, both lock files and every marker
    of its root as they were, and the main checkout untouched."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    lockless = fx.make_project(tmp_path=tmp_path, trees=DUAL, name="lockless")
    with pytest.MonkeyPatch.context() as patch:
        engine = load_update_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name="project")
        apply_roots = {
            **dirty_worktrees(project=project, tmp_path=tmp_path),
            **wrong_branch_roots(project=project, tmp_path=tmp_path),
        }
        clean = add_worktree(project=project, tmp_path=tmp_path, name="clean", branch=THIRD_HAND_RUN_BRANCH)
        cases = refusal_cases(project=project.root, lockless=lockless.root, apply_roots=apply_roots, clean=clean)
        project_before = fx.snapshot(root=project.root)
        results = {case.name: refused_run(engine=engine, case=case, source=framework.url) for case in cases}
        project_after = fx.snapshot(root=project.root)
    failures = {name: problems for name, problems in results.items() if problems}
    assert failures == {}, f"refusals that exit otherwise or change a project file, the lock or a marker: {failures}"
    assert changed_paths(before=project_before, after=project_after) == [], "the refusals changed the main checkout"


# ====================================================================================================================
# Issue #209 task 2.6: the installer runs the setup step (design C3, § Operability; AC-1.1, AC-1.2, AC-4.3, UB-12)
# ====================================================================================================================

# --- The setup step (design C2, C3) ---------------------------------------------------------------------------------
SETUP_HOOKS_MODULE = "setup_hooks"
SETUP_HOOKS_SCRIPT = fx.SCRIPTS_DIR / f"{SETUP_HOOKS_MODULE}{fx.SCRIPT_SUFFIX}"
MISSING_SETUP_HOOKS = f"{SETUP_HOOKS_SCRIPT} is not a file: the setup step is not written yet (issue #209, design C2)"
#: The setup step's command line exits 0 when it is done or skipped (design C2, "The command line").
SETUP_DONE = 0
#: This checkout's root, whose hooks template directory holds the hooks AC-4.3's newer release ships.
CHECKOUT_ROOT = fx.PAYLOAD_ROOT.parents[1]

# --- The git configuration a row owns (issue #209 design § Testing Strategy) ----------------------------------------
VARIABLE_CONFIG_SYSTEM = "GIT_CONFIG_SYSTEM"
VARIABLE_CONFIG_GLOBAL = "GIT_CONFIG_GLOBAL"
VARIABLE_CEILING_DIRECTORIES = "GIT_CEILING_DIRECTORIES"
SYSTEM_CONFIG_NAME = "owned-system.gitconfig"
GLOBAL_CONFIG_NAME = "owned-global.gitconfig"
#: The directory the foreign global `core.hooksPath` names, outside every repository of the row.
FOREIGN_HOOKS_NAME = "foreign-hooks"
EMPTY = b""

# --- core.hooksPath (git-scm.com git-config) ------------------------------------------------------------------------
HOOKS_PATH_KEY = "core.hooksPath"
TRACKED_HOOKS = ".githooks"
SCOPE_GLOBAL = "global"
SCOPE_LOCAL = "local"
#: What `--show-scope` prints between an entry's scope and its value.
SCOPE_SEPARATOR = "\t"
CONFIG_COMMAND = "config"
#: The listing: every value of `core.hooksPath` git reads, with its scope, in git's order.
LISTING: Tuple[str, ...] = (CONFIG_COMMAND, "--show-scope", "--get-all", HOOKS_PATH_KEY)
SET_IN_FILE: Tuple[str, ...] = (CONFIG_COMMAND, "--file")
UNSET_LOCAL: Tuple[str, ...] = (CONFIG_COMMAND, "--local", "--unset", HOOKS_PATH_KEY)
UNSET_ALL_LOCAL: Tuple[str, ...] = (CONFIG_COMMAND, "--local", "--unset-all", HOOKS_PATH_KEY)
#: `git config --get-all` for a key that is not set: "Returns error code 1 if key is not present".
CONFIG_KEY_ABSENT = 1
#: `git config --unset-all` for a key that is not set: "you try to unset an option which does not exist (ret=5)".
CONFIG_UNSET_ABSENT = 5
#: The arguments by which a recorded `git config` reads; a `git config` that names none of them writes (UB-12).
CONFIG_READ_FORMS: FrozenSet[str] = frozenset(
    {"--get", "--get-all", "--get-regexp", "--get-urlmatch", "--list", "-l", "get", "list"}
)
CONFIG_FILE_NAME = "config"
#: The lock git takes on `<common>/config` to write it; present, it fails the setup step's write (AC-1.1, AC-1.2).
CONFIG_LOCK_NAME = "config.lock"

# --- The projects of these rows -------------------------------------------------------------------------------------
ENABLED = "enabled"
CONFIG_LOCKED = "config-locked"
PLAN_ONLY_PROJECT = "plan-only"
PLANNED_PROJECT = "planned"
TWIN_PROJECT = "installed-twin"
RUN_PLAN_ONLY = "install --plan-only"
RUN_PLAN = "plan"
RUN_TWIN_INSTALL = "install in the twin project"
#: The runs UB-12 holds to no git config write, and the control run that makes one (AC-1.1).
QUIET_RUNS: Tuple[str, ...] = (RUN_PLAN_ONLY, RUN_PLAN)

# --- AC-4.3's releases (issue #209 design § Operability, "a lock project") ------------------------------------------
BASH_FRAMEWORK_NAME = "bash-hooks-framework"
BASH_PROJECT_NAME = "bash-hooks"
PRE_PUSH_NAME = "pre-push"
PRE_PUSH_SOURCE = f"{fx.GITHOOKS_PREFIX}{PRE_PUSH_NAME}"
#: The hooks every release of these rows ships, by file name.
HOOK_NAMES: FrozenSet[str] = frozenset({Path(fx.PRE_COMMIT_SOURCE).name, PRE_PUSH_NAME})
#: An earlier release's setup script and its source, joined from parts as `framework_installer_fixtures.py` joins its
#: names: `test/test_layout.py` checks every framework path a live file names literally, and issue #209 deletes the
#: template (design C6).
TEMPLATES_PREFIX = "templates/"
SETUP_SCRIPT_NAME = "setup-hooks.sh"
TEMPLATE_SUFFIX = ".template"
SETUP_SCRIPT_SOURCE = f"{TEMPLATES_PREFIX}{SETUP_SCRIPT_NAME}{TEMPLATE_SUFFIX}"
SETUP_SCRIPT_TARGET = f"scripts/{SETUP_SCRIPT_NAME}"
BASH_PRE_COMMIT = b"#!/usr/bin/env bash\n# the bash pre-commit hook of an earlier release\nexit 0\n"
BASH_PRE_PUSH = b"#!/usr/bin/env bash\n# the bash pre-push hook of an earlier release\nexit 0\n"
BASH_SETUP_SCRIPT = b"#!/usr/bin/env bash\ngit config --local core.hooksPath .githooks\n"
CRLF = b"\r\n"


class OwnedGitConfig:
    """The git configuration of one row (issue #209 design § Testing Strategy): `GIT_CONFIG_SYSTEM` and
    `GIT_CONFIG_GLOBAL` at files of its own under `tmp_path`, the global one setting `core.hooksPath` to the absolute
    path, in forward slashes, of a directory outside every repository, and `GIT_CEILING_DIRECTORIES` at
    `tmp_path.parent`, so git never leaves `tmp_path`. `isolate` sets the three for the engine run in process; the
    row's own git calls get them as their child mapping, with no other `GIT_` variable."""

    def __init__(self, *, tmp_path: Path) -> None:
        self.directory = tmp_path
        self.system = tmp_path / SYSTEM_CONFIG_NAME
        self.global_config = tmp_path / GLOBAL_CONFIG_NAME
        self.foreign_hooks = tmp_path / FOREIGN_HOOKS_NAME
        self.foreign = self.foreign_hooks.as_posix()

    def build(self) -> OwnedGitConfig:
        """Both files written empty, the foreign directory made, and the foreign value set in the global file."""
        fx.assert_git_on_path()
        fx.write_bytes(path=self.system, data=EMPTY)
        fx.write_bytes(path=self.global_config, data=EMPTY)
        self.foreign_hooks.mkdir(parents=True, exist_ok=True)
        arguments = [*SET_IN_FILE, str(self.global_config), HOOKS_PATH_KEY, self.foreign]
        completed = self.git(args=arguments, cwd=self.directory)
        assert completed.returncode == fx.GIT_SUCCESS, fx.outcome(completed=completed)
        return self

    def variables(self) -> Dict[str, str]:
        """The three variables, name to value."""
        return {
            VARIABLE_CONFIG_SYSTEM: str(self.system),
            VARIABLE_CONFIG_GLOBAL: str(self.global_config),
            VARIABLE_CEILING_DIRECTORIES: str(self.directory.parent),
        }

    def isolate(self, *, patch: pytest.MonkeyPatch) -> None:
        """The three variables set in this process until `patch` is undone, for the engine run in process."""
        for name, value in self.variables().items():
            patch.setenv(name=name, value=value)

    def run(self, *, argv: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        """`argv` from `cwd` through the real `subprocess.run`: bounded, no input, both streams captured as text, this
        process's environment less every `GIT_` variable plus the three; an overrun fails the test on an assertion."""
        try:
            return fx.REAL_RUN(
                args=list(argv),
                cwd=str(cwd),
                env={**fx.environment_without_git_variables(), **self.variables()},
                capture_output=True,
                encoding=fx.TEXT_ENCODING,
                errors=fx.DECODE_ERRORS,
                stdin=subprocess.DEVNULL,
                timeout=fx.CHILD_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired as expired:
            raise AssertionError(f"{list(argv)} in {cwd} did not end within {fx.CHILD_TIMEOUT_SECONDS} s") from expired

    def git(self, *, args: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        """One git command of the row in `cwd`, with no `-c` of the fixtures; its status is the caller's to judge."""
        return self.run(argv=[fx.GIT_PROGRAM, *args], cwd=cwd)

    def listing(self, *, cwd: Path) -> List[Tuple[str, str]]:
        """Each `core.hooksPath` git reads in `cwd` as its scope and its value, in git's order; [] when none is set."""
        completed = self.git(args=LISTING, cwd=cwd)
        if completed.returncode == CONFIG_KEY_ABSENT and not completed.stdout:
            return []
        assert completed.returncode == fx.GIT_SUCCESS, fx.outcome(completed=completed)
        entries: List[Tuple[str, str]] = []
        for line in completed.stdout.splitlines():
            scope, separator, value = line.partition(SCOPE_SEPARATOR)  # str.partition takes its separator positionally
            assert separator, f"{line!r} is not <scope> TAB <value>; {fx.outcome(completed=completed)}"
            entries.append((scope, value))
        return entries

    def foreign_listing(self) -> List[Tuple[str, str]]:
        """The listing of a work tree with no local value: the foreign global value alone."""
        return [(SCOPE_GLOBAL, self.foreign)]

    def enabled_listing(self) -> List[Tuple[str, str]]:
        """The listing after the setup step: the foreign global value still listed, `local .githooks` last."""
        return [*self.foreign_listing(), (SCOPE_LOCAL, TRACKED_HOOKS)]


def common_config(*, project: Any) -> Path:
    """`<common>/config` of `project`, whose git common directory is its `.git` (its linked worktrees share it)."""
    return project.root / fx.GIT_DIR_NAME / CONFIG_FILE_NAME


def lock_common_config(*, project: Any) -> None:
    """`<common>/config.lock` of `project` made, the lock a concurrent writer of its configuration holds, so the next
    write of its local configuration fails."""
    fx.write_bytes(path=project.root / fx.GIT_DIR_NAME / CONFIG_LOCK_NAME, data=EMPTY)


def enabled_problems(*, outcome: Outcome, listing: Sequence[Tuple[str, str]], world: OwnedGitConfig) -> List[str]:
    """Each way a run that wrote a release departs from design C3: an exit other than 0, and a listing that is not the
    foreign global value with `local .githooks` last."""
    problems = [] if outcome.status == EXIT_SUCCESS else [f"exit {outcome.status}, not {EXIT_SUCCESS}"]
    if list(listing) != world.enabled_listing():
        problems.append(f"the listing is {list(listing)}, not {world.enabled_listing()}: no setup step ran")
    return [*problems, outcome.described()] if problems else []


def setup_failure_problems(*, outcome: Outcome, written: Sequence[str], expected: Sequence[str]) -> List[str]:
    """Each way a run whose setup step meets `<common>/config.lock` departs from design C3 "Failure": an exit other
    than 1, written files other than `expected`, which stand, and a written path its reasons do not name."""
    problems = [] if outcome.status == EXIT_ERROR else [f"exit {outcome.status}, not {EXIT_ERROR}"]
    if list(written) != list(expected):
        problems.append(f"the files written are {list(written)}, not {list(expected)}")
    unnamed = [path for path in expected if path not in outcome.log]
    if unnamed:
        problems.append(f"the reasons do not name the written paths {unnamed}")
    return [*problems, outcome.described()] if problems else []


# --- AC-1.1: install runs the setup step ----------------------------------------------------------------------------


def test_install_enables_the_tracked_hooks(tmp_path: Path) -> None:
    """AC-1.1, issue #209 design C3: with a foreign global `core.hooksPath`, `install` exits 0 and the listing ends with
    `local .githooks`, the foreign value still listed; with `<common>/config.lock` present, the setup step's write fails
    after the file writes, so `install` exits 1, the files it wrote standing and its reasons naming every one."""
    world = OwnedGitConfig(tmp_path=tmp_path).build()
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    projects = {name: fx.make_project(tmp_path=tmp_path, trees=DUAL, name=name) for name in (ENABLED, CONFIG_LOCKED)}
    locked = projects[CONFIG_LOCKED]
    lock_common_config(project=locked)
    listed = {name: world.listing(cwd=project.root) for name, project in projects.items()}
    assert listed == dict.fromkeys(projects, world.foreign_listing()), f"the listing before install: {listed}"
    before = fx.snapshot(root=locked.root)
    arguments = install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
    with pytest.MonkeyPatch.context() as patch:
        world.isolate(patch=patch)
        engine = load_engine(patch=patch)
        outcomes = {name: engine.run(root=project.root, arguments=arguments) for name, project in projects.items()}
    files = expected_files(tag=fx.OLDER_TAG, trees=DUAL, groups=GITHUB_GROUP)
    failures = {
        ENABLED: enabled_problems(
            outcome=outcomes[ENABLED], listing=world.listing(cwd=projects[ENABLED].root), world=world
        ),
        CONFIG_LOCKED: setup_failure_problems(
            outcome=outcomes[CONFIG_LOCKED],
            written=written_paths(before=before, after=fx.snapshot(root=locked.root)),
            expected=sorted({*files, *LOCK_FILES, *marker_paths(trees=DUAL)}),
        ),
    }
    assert failures == {ENABLED: [], CONFIG_LOCKED: []}, f"install does not run the setup step (AC-1.1): {failures}"


# --- AC-1.2: apply runs the setup step ------------------------------------------------------------------------------


def update_worktree_without_local_value(
    *, engine: Engine, world: OwnedGitConfig, tmp_path: Path, framework: Any, name: str
) -> Tuple[Any, Path]:
    """`installed_project`'s project `name` with its local `core.hooksPath` unset where it holds one, and its new
    worktree on `framework-update-<newer tag>`."""
    project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name=name)
    unset = world.git(args=UNSET_ALL_LOCAL, cwd=project.root)
    assert unset.returncode in (fx.GIT_SUCCESS, CONFIG_UNSET_ABSENT), fx.outcome(completed=unset)
    worktree = add_worktree(project=project, tmp_path=tmp_path, name=f"{name}-update", branch=UPDATE_BRANCH)
    return project, worktree


def test_apply_enables_the_tracked_hooks(tmp_path: Path) -> None:
    """AC-1.2, issue #209 design C3: in an update worktree of a project whose local `core.hooksPath` is unset, with a
    foreign global value, `apply` exits 0 and the listing ends with `local .githooks`, the foreign value still listed;
    with `<common>/config.lock` present, `apply` exits 1, the files it wrote standing and its reasons naming every
    one."""
    world = OwnedGitConfig(tmp_path=tmp_path).build()
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    arguments = apply_arguments(tag=fx.NEWER_TAG, source=framework.url)
    with pytest.MonkeyPatch.context() as patch:
        world.isolate(patch=patch)
        engine = load_update_engine(patch=patch)
        prepared = {
            name: update_worktree_without_local_value(
                engine=engine, world=world, tmp_path=tmp_path, framework=framework, name=name
            )
            for name in (ENABLED, CONFIG_LOCKED)
        }
        worktrees = {name: worktree for name, (_, worktree) in prepared.items()}
        lock_common_config(project=prepared[CONFIG_LOCKED][0])
        listed = {name: world.listing(cwd=worktree) for name, worktree in worktrees.items()}
        assert listed == dict.fromkeys(worktrees, world.foreign_listing()), f"the listing before apply: {listed}"
        before = fx.snapshot(root=worktrees[CONFIG_LOCKED])
        outcomes = {name: engine.run(root=worktree, arguments=arguments) for name, worktree in worktrees.items()}
    failures = {
        ENABLED: enabled_problems(
            outcome=outcomes[ENABLED], listing=world.listing(cwd=worktrees[ENABLED]), world=world
        ),
        CONFIG_LOCKED: setup_failure_problems(
            outcome=outcomes[CONFIG_LOCKED],
            written=written_paths(before=before, after=fx.snapshot(root=worktrees[CONFIG_LOCKED])),
            expected=sorted({*UNEDITED_PLAN[REPLACE], *UNEDITED_PLAN[ADD], *LOCK_FILES}),
        ),
    }
    assert failures == {ENABLED: [], CONFIG_LOCKED: []}, f"apply does not run the setup step (AC-1.2): {failures}"


# --- AC-4.3: the update of a project installed with the bash hooks --------------------------------------------------

BASH_WORKTREE_NAME = f"{BASH_PROJECT_NAME}-update"


def files_by_name(*, directory: Path) -> Dict[str, bytes]:
    """Each file directly in `directory`, by its name, to its bytes; {} when `directory` is not a directory."""
    if not directory.is_dir():
        return {}
    return {path.name: path.read_bytes() for path in sorted(directory.iterdir()) if path.is_file()}


def checkout_hooks() -> Dict[str, bytes]:
    """This checkout's hooks template directory, file name to bytes: both hooks, neither holding CR LF, which a release
    refuses (issue #168 design D11)."""
    directory = CHECKOUT_ROOT / fx.GITHOOKS_PREFIX
    hooks = files_by_name(directory=directory)
    assert HOOK_NAMES <= set(hooks), f"{directory} holds {sorted(hooks)}, not every one of {sorted(HOOK_NAMES)}"
    with_crlf = sorted(name for name, data in hooks.items() if CRLF in data)
    assert with_crlf == [], f"{with_crlf} in {directory} hold CR LF, which a release refuses (design D11)"
    return hooks


def bash_hooks_release() -> Any:
    """The older release as an earlier framework release shipped it: bash hooks in the hooks template directory and a
    shared row that installs the setup script from its template."""
    layout = fx.fixture_layout()
    layout[fx.FIELD_ROWS].append(
        {fx.FIELD_SOURCE: SETUP_SCRIPT_SOURCE, fx.FIELD_TARGET: SETUP_SCRIPT_TARGET, fx.FIELD_TREE: fx.TREE_SHARED}
    )
    files = {
        **fx.OLDER_RELEASE.files,
        fx.LAYOUT_PATH: fx.layout_bytes(layout=layout),
        fx.PRE_COMMIT_SOURCE: BASH_PRE_COMMIT,
        PRE_PUSH_SOURCE: BASH_PRE_PUSH,
        SETUP_SCRIPT_SOURCE: BASH_SETUP_SCRIPT,
    }
    return fx.Release(tag=fx.OLDER_TAG, files=MappingProxyType(files), executable=fx.EXECUTABLE_SOURCES)


def checkout_hooks_release(*, hooks: Mapping[str, bytes]) -> Any:
    """The newer release, shipping `hooks` (file name to bytes) in the hooks template directory, with the fixture
    layout, which has no row for the setup script."""
    shipped = {f"{fx.GITHOOKS_PREFIX}{name}": data for name, data in hooks.items()}
    files = {**fx.NEWER_RELEASE.files, **shipped}
    return fx.Release(tag=fx.NEWER_TAG, files=MappingProxyType(files), executable=fx.EXECUTABLE_SOURCES)


def test_update_replaces_the_bash_hooks(tmp_path: Path) -> None:
    """AC-4.3, issue #209 design § Operability "Release and promotion": a project installed from a release with bash
    hooks and a setup-script row, and committed, lists no `local` entry once the local value `install` set is unset;
    `python <checkout>/src/payload/scripts/setup_hooks.py`, run in the update worktree as `prompts/update.txt` step 3
    runs it, ends the listing with `local .githooks`; `apply` of a release with this checkout's hooks then leaves their
    bytes in `.githooks/`, no `scripts/setup-hooks.sh`, and the listing still ending with `local .githooks`."""
    hooks = checkout_hooks()
    world = OwnedGitConfig(tmp_path=tmp_path).build()
    releases = (bash_hooks_release(), checkout_hooks_release(hooks=hooks))
    framework = fx.make_framework(tmp_path=tmp_path, releases=releases, name=BASH_FRAMEWORK_NAME)
    with pytest.MonkeyPatch.context() as patch:
        world.isolate(patch=patch)
        engine = load_update_engine(patch=patch)
        project = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name=BASH_PROJECT_NAME)
        assert (project.root / SETUP_SCRIPT_TARGET).is_file(), f"the earlier release installed no {SETUP_SCRIPT_TARGET}"
        unset = world.git(args=UNSET_LOCAL, cwd=project.root)
        assert unset.returncode == fx.GIT_SUCCESS, (
            f"install set no local {HOOKS_PATH_KEY} to unset (AC-1.1): {fx.outcome(completed=unset)}"
        )
        unset_listing = world.listing(cwd=project.root)
        assert [entry for entry in unset_listing if entry[0] == SCOPE_LOCAL] == [], f"after the unset: {unset_listing}"
        worktree = add_worktree(project=project, tmp_path=tmp_path, name=BASH_WORKTREE_NAME, branch=UPDATE_BRANCH)
        assert SETUP_HOOKS_SCRIPT.is_file(), MISSING_SETUP_HOOKS
        setup = world.run(argv=[sys.executable, str(SETUP_HOOKS_SCRIPT)], cwd=worktree)
        set_listing = world.listing(cwd=worktree)
        applied = engine.run(root=worktree, arguments=apply_arguments(tag=fx.NEWER_TAG, source=framework.url))
    assert setup.returncode == SETUP_DONE, f"update.txt step 3's setup step: {fx.outcome(completed=setup)}"
    assert set_listing == world.enabled_listing(), f"the listing after the setup step: {set_listing}"
    assert applied.status == EXIT_SUCCESS, f"apply: {applied.described()}"
    installed = files_by_name(directory=worktree / fx.GITHOOKS_TARGET)
    different = sorted(name for name in {*installed, *hooks} if installed.get(name) != hooks.get(name))
    assert different == [], f".githooks/ does not hold this checkout's hooks with their bytes: {different} differ"
    assert not (worktree / SETUP_SCRIPT_TARGET).exists(), f"apply left {SETUP_SCRIPT_TARGET} in the worktree (AC-4.3)"
    final = world.listing(cwd=worktree)
    assert final == world.enabled_listing(), f"the listing after apply: {final}"


# --- UB-12: plan and install --plan-only write no git config --------------------------------------------------------


def config_writes(*, record: Any) -> List[List[str]]:
    """Every recorded git process of the subcommand `config` that names none of `CONFIG_READ_FORMS`: a write."""
    return [
        call.argv
        for call in record.git_commands(command=CONFIG_COMMAND)
        if CONFIG_READ_FORMS.isdisjoint(call.git.arguments)
    ]


@dataclass(frozen=True)
class ConfigRun:
    """One run of UB-12's row: its outcome, whether it changed `<common>/config`, and each `config` write it
    started."""

    outcome: Outcome
    changed: bool
    writes: Tuple[Tuple[str, ...], ...]


def config_run(*, engine: Engine, project: Any, arguments: Sequence[str]) -> ConfigRun:
    """`arguments` run in process from `project`'s root, under the process recorder."""
    config = common_config(project=project)
    before = config.read_bytes()
    with fx.recording_processes() as record:
        outcome = engine.run(root=project.root, arguments=arguments)
    writes = tuple(tuple(argv) for argv in config_writes(record=record))
    return ConfigRun(outcome=outcome, changed=config.read_bytes() != before, writes=writes)


def test_plan_and_plan_only_write_no_git_config(tmp_path: Path) -> None:
    """UB-12, issue #209 design C3 "What stays clean": `install --plan-only` and `plan` leave `<common>/config`
    unchanged and start no `git config` that writes; a real `install` in a twin project, the control, shows that the
    same oracle sees the write the setup step makes (AC-1.1), so its silence for the other two is no blind spot."""
    world = OwnedGitConfig(tmp_path=tmp_path).build()
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    fresh = {
        name: fx.make_project(tmp_path=tmp_path, trees=DUAL, name=name) for name in (PLAN_ONLY_PROJECT, TWIN_PROJECT)
    }
    with pytest.MonkeyPatch.context() as patch:
        world.isolate(patch=patch)
        engine = load_update_engine(patch=patch)
        planned = installed_project(engine=engine, tmp_path=tmp_path, framework=framework, name=PLANNED_PROJECT)
        install = install_arguments(tag=fx.OLDER_TAG, source=framework.url, groups=GITHUB_GROUP)
        runs = (
            (RUN_PLAN_ONLY, fresh[PLAN_ONLY_PROJECT], [*install, OPTION_PLAN_ONLY]),
            (RUN_PLAN, planned, plan_arguments(tag=fx.NEWER_TAG, source=framework.url)),
            (RUN_TWIN_INSTALL, fresh[TWIN_PROJECT], install),
        )
        observed = {
            name: config_run(engine=engine, project=project, arguments=arguments) for name, project, arguments in runs
        }
    details = {name: run.outcome.described() for name, run in observed.items()}
    statuses = {name: run.outcome.status for name, run in observed.items()}
    assert statuses == dict.fromkeys(observed, EXIT_SUCCESS), f"runs that did not succeed: {details}"
    quiet = {name: (observed[name].changed, observed[name].writes) for name in QUIET_RUNS}
    assert quiet == dict.fromkeys(QUIET_RUNS, (False, ())), f"git config written (UB-12), (changed, writes): {quiet}"
    control = observed[RUN_TWIN_INSTALL]
    assert control.changed and control.writes, (
        "install in the twin project wrote no git config, so this oracle is not shown to see a write (AC-1.1): "
        f"<common>/config changed {control.changed}, writes {list(control.writes)}"
    )
