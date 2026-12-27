"""Tests of the installer engine's verbs and command line, ``framework_installer.commands`` and
``framework_installer.cli`` with the entry script ``framework_install.py`` (issue #168, ``tasks.md`` task 5.1; AC-1.1
to AC-1.7, AC-2.3, AC-6.2, AC-6.4, AC-6.5, AC-7.1 to AC-7.3, AC-10.2, UB-2, UB-4; design § Data flow, D4, D8, D10 and
§ Correctness Properties).

Loading: the shared ``framework_installer_fixtures.py`` is loaded by path at import, as
``test_framework_installer_release.py`` loads it. The engine is loaded by ``load_engine(patch=...)``, which calls
``load_installer(monkeypatch=...)``, in each test's own body inside its ``pytest.MonkeyPatch.context()``, never at
module level or in a pytest fixture (the ``tasks.md`` preamble). ``cli.py`` is the first engine module each test
imports, so a missing ``cli.py`` fails each test on that assertion; a test that runs the entry script asserts it is a
file first. Each name a test reads is asserted defined before it is read. Every project and framework is built before
any recording block, since the fixtures' own git calls start processes too. The helpers are module-level so that task
6.1's ``plan`` and ``apply`` rows reuse them.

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
import re
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, Iterator, List, Mapping, NamedTuple, Optional, Sequence, Set, Tuple

import pytest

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
SHA256SUM_OK_LINE = "{path}: OK"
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
        assert completed.stdout.splitlines() == [SHA256SUM_OK_LINE.format(path=path) for path in paths]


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
    20 after an edit and 1 on a corrupt lock; `cli`'s four constants are those values, each distinct."""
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
