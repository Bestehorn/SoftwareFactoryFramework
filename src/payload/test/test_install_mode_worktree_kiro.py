"""Tests for the Kiro form of ``worktree-install``, ``--client kiro``, of scripts/install_mode.py (issue #196 design
C1): the unit rows KU1 to KU7 of design § Testing strategy "Unit", for AC-1.1 to AC-1.5, AC-2.4 and UB-3.

Loading: every row loads ``src/payload/scripts/install_mode.py`` by path inside the test function, under a name of its
own (``install_mode_worktree_kiro_under_test_<n>``) that ``sys.modules`` holds until the row's ``monkeypatch`` is
undone; ``load_by_path``, ``require``, ``run_main``, ``tree_state``, ``make_directory_link`` and ``failed_checks`` are
copied from ``test_install_mode_worktree.py``, never imported by module name. Issue #178 design D4's
``LOCAL_SETTINGS_PER_WORKTREE`` is set on the loaded module by ``monkeypatch`` for the branch each row runs, whatever
the host's OS. Each row asserts its exit status first and then (``assert_status``) that the module defines each name C1
adds (``KIRO_NAMES``: ``DISPATCHER_OF``, ``KIRO_HOOKS_RELATIVE``, ``KIRO_DISPATCHER_RELATIVE``,
``KIRO_STEERING_RELATIVE``, ``_hidden_scripts``), so before task 1.3 every row that passes ``--client kiro`` or
``--client claude`` is red on argparse's usage status, 2; KU7's cases without ``--client`` and with ``--client other``
require only ``main``, and hold before task 1.3 as after it.

Seams: ``main(argv=...)`` runs one command in-process from the working directory, the main checkout's top; its standard
output and standard error are captured with ``contextlib.redirect_stdout`` and ``redirect_stderr``, and what it logs on
the ``install_mode`` logger at ERROR, one reason per record, is collected by a handler of this module. KU5 replaces
``write_atomically`` on ``module.framework_settings``, the module the script imported: at one planned file it raises
``framework_settings.SettingsError``, or writes other bytes than it was given, and every other file it writes as given.

The world (``KiroStepWorld``): under the row's base, the main checkout ``target`` (``git init -b main``), whose one
commit tracks ``README.md`` and ``scripts/tool.py``; its mode record ``no-commit`` and its exclude file holding
``/.kiro``, a ``/scripts/<name>`` line per hidden script and the other anchored lines, both written by the fixture; and,
hidden and untracked, the Kiro install: ``kiro_hooks.py``, ``hooks.py``, ``hooklib.py``, ``CONTRACT_VERSION`` and a
``tests/`` file under ``.kiro/hooks-bin/``, two steering files under ``.kiro/steering/`` (one in a nested directory),
``.kiro/FRAMEWORK_COMMIT``, the two hidden scripts, a ``__pycache__`` file under the hooks and the scripts, and what is
never carried: ``.kiro/agents/``, ``.kiro/prompts/``, ``.kiro/docs/``, ``.kiro/specs/``, ``.kiro/agent-state/``,
``.kiro/settings/mcp.json``, ``.kiro/hooks/``, a file under ``.kiro/worktrees/``, ``credentials/`` and
``config/framework.json``. It holds no ``.claude/``. A linked worktree is ``git worktree add --detach`` of the main
checkout at ``.kiro/worktrees/issue-<n>``, named to the step as the Kiro flows name it
(``--path .kiro/worktrees/issue-<n>``). The KU1 property takes a module-scoped world and, before each example, removes
the previous example's worktree, makes its drawn hidden install in the main checkout and adds a fresh worktree, as the
#178 property does.

Git: every fixture call runs ``-C`` its repository with the identity options of ``test_install_mode_worktree.py``
(hooks off through an empty directory, a fixed user, no signing, no line-end conversion, ``main``) and an empty
``core.excludesFile``, so no global ignore list decides; bounded, its environment without any ``GIT_`` variable.

The expected values are this module's literals (``STANDARD_PLAN``, the standard world's plan) and its oracle
``kiro_carried_paths``: the Kiro roots in design C1's order (``.kiro/hooks-bin``, each hidden ``scripts`` entry of the
exclude file in its order, ``.kiro/steering``, ``.kiro/FRAMEWORK_COMMIT``), each walked over the fixture's own layout as
``CheckoutWalk`` walks a root (a directory's names sorted, a path found once, no ``__pycache__`` entered), every tracked
path dropped: for this module's names, each root's files sorted. A refusal exits 1, prints nothing on standard output,
logs only lines that start with ``worktree-install:``, one of which names the case's path, and changes nothing: every
entry under the base outside a ``.git`` (a file's bytes, a directory, a link not followed) and the clone's git common
directory but its ``index`` files.

Run: ``python scripts/run_tests.py src/payload/test/test_install_mode_worktree_kiro.py`` (needs git on PATH; no
network).
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import itertools
import json
import logging
import os
import shutil
import stat
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePath, PurePosixPath
from types import ModuleType
from typing import Dict, FrozenSet, Iterable, List, Mapping, Optional, Protocol, Sequence, Set, Tuple

import hypothesis
import pytest
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SCRIPTS_DIR = ROOT / "scripts"
SCRIPT = SOURCE_SCRIPTS_DIR / "install_mode.py"
MISSING_FILE = "{path} is not a file"
LOADED_NAME_PREFIX = "install_mode_worktree_kiro_under_test_"
_LOAD_COUNT = itertools.count()

# --- Bounds, encodings and the children -----------------------------------------------------------------------------
CHILD_TIMEOUT_SECONDS = 120
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
CRLF = "\r\n"
NUL = "\0"
NO_OUTPUT = ""
NO_BYTES = b""
JSON_INDENT = 2
COMMAND_FLAG = "-c"
DIRECTORY_FLAG = "-C"
GIT_VARIABLE_PREFIX = "GIT_"
#: The module's example bound, as `test_install_mode_worktree.py` bounds its properties.
PROPERTY_EXAMPLES = 25
BYTES_MAX_SIZE = 24

# --- The script's exit statuses (issue #178 design § Data and records) ----------------------------------------------
EXIT_OK = 0
EXIT_ERROR = 1
#: argparse's own exit: an unknown option before task 1.3, a `--client` value that is no client after it.
EXIT_USAGE = 2

# --- The names this module reads or sets on the loaded script -------------------------------------------------------
NAME_MAIN = "main"
#: Issue #178 design D4: the module constant the rows set, by `monkeypatch`, to run either branch on any OS.
NAME_PER_WORKTREE = "LOCAL_SETTINGS_PER_WORKTREE"
NAME_FRAMEWORK_SETTINGS = "framework_settings"
#: The writer `install_mode._write` calls for every file (issue #178 design D5).
NAME_WRITE_ATOMICALLY = "write_atomically"
NAME_SETTINGS_ERROR = "SettingsError"
#: Design C1's added names, each asserted after a `--client` row's exit status (`assert_status`).
NAME_DISPATCHER_OF = "DISPATCHER_OF"
NAME_KIRO_HOOKS_RELATIVE = "KIRO_HOOKS_RELATIVE"
NAME_KIRO_DISPATCHER_RELATIVE = "KIRO_DISPATCHER_RELATIVE"
NAME_KIRO_STEERING_RELATIVE = "KIRO_STEERING_RELATIVE"
NAME_HIDDEN_SCRIPTS = "_hidden_scripts"
KIRO_NAMES: Tuple[str, ...] = (
    NAME_DISPATCHER_OF,
    NAME_KIRO_HOOKS_RELATIVE,
    NAME_KIRO_DISPATCHER_RELATIVE,
    NAME_KIRO_STEERING_RELATIVE,
    NAME_HIDDEN_SCRIPTS,
)
NO_NAMES: Tuple[str, ...] = ()
#: The logger `main` logs each reason on, one record per reason.
SCRIPT_LOGGER_NAME = "install_mode"

# --- The command line (design C1, AC-1.5) ---------------------------------------------------------------------------
CMD_WORKTREE_INSTALL = "worktree-install"
OPTION_PATH = "--path"
OPTION_CLIENT = "--client"
CLIENT_CLAUDE = "claude"
CLIENT_KIRO = "kiro"
#: KU7: a `--client` value that is no client.
CLIENT_OTHER = "other"
WORD_PLACED = "placed"
WORD_INSTALLED = "installed"
PLACED_PREFIX = f"{WORD_PLACED} "
#: Issue #178 design § Error handling: every refusal line starts with this.
REFUSAL_PREFIX = f"{CMD_WORKTREE_INSTALL}:"
#: Issue #178 design § Error handling: the line after a failed write or read-back whose writes `_undo` all deleted.
NOTHING_REMAINS = f"{CMD_WORKTREE_INSTALL}: nothing placed remains in "
MODE_NO_COMMIT = "no-commit"
MODE_COMMITTED = "committed"
STATE_NOT_INSTALLED = "not-installed"
#: Each row's branch of issue #178 design D4's constant, and its id.
BRANCHES: Tuple[bool, ...] = (False, True)
BRANCH_IDS: Tuple[str, ...] = ("settings-read-from-the-main-checkout", "settings-kept-with-the-worktree")

# --- The clone's records --------------------------------------------------------------------------------------------
MODE_RECORD_FILENAME = "framework-install-mode.json"
INFO_DIR_NAME = "info"
EXCLUDE_FILENAME = "exclude"
EXCLUDE_RELATIVE = f"{INFO_DIR_NAME}/{EXCLUDE_FILENAME}"
INDEX_FILENAME = "index"
GIT_DIR_NAME = ".git"
FIELD_MODE = "mode"
GIT_SKIPPED: FrozenSet[str] = frozenset({GIT_DIR_NAME})
INDEX_SKIPPED: FrozenSet[str] = frozenset({INDEX_FILENAME})
#: `tree_state`'s value of a link, which it never follows; a directory's value is None.
LINK_MARK = b"\0a link, not followed\0"

# --- The paths of the main checkout, relative to its top ------------------------------------------------------------
KIRO_DIR = ".kiro"
KIRO_HOOKS_DIR = f"{KIRO_DIR}/hooks-bin"
KIRO_STEERING_DIR = f"{KIRO_DIR}/steering"
KIRO_WORKTREES_DIR = f"{KIRO_DIR}/worktrees"
KIRO_MARKER = f"{KIRO_DIR}/FRAMEWORK_COMMIT"
KIRO_DISPATCHER = f"{KIRO_HOOKS_DIR}/kiro_hooks.py"
KIRO_HOOKS_MODULE = f"{KIRO_HOOKS_DIR}/hooks.py"
KIRO_HOOK_LIBRARY = f"{KIRO_HOOKS_DIR}/hooklib.py"
KIRO_CONTRACT = f"{KIRO_HOOKS_DIR}/CONTRACT_VERSION"
KIRO_HOOK_TEST = f"{KIRO_HOOKS_DIR}/tests/test_hooks.py"
KIRO_GATE_FILE = f"{KIRO_HOOKS_DIR}/gates/gate_claim.py"
PYCACHE_DIR_NAME = "__pycache__"
KIRO_HOOK_BYTECODE = f"{KIRO_HOOKS_DIR}/{PYCACHE_DIR_NAME}/hooks.cpython-39.pyc"
KIRO_TEST_BYTECODE = f"{KIRO_HOOKS_DIR}/tests/{PYCACHE_DIR_NAME}/test_hooks.cpython-39.pyc"
STEERING_STANDARDS = f"{KIRO_STEERING_DIR}/coding-standards.md"
STEERING_GUESSING = f"{KIRO_STEERING_DIR}/no-guessing.md"
STEERING_TOPIC = f"{KIRO_STEERING_DIR}/topics/testing.md"
CLAUDE_DIR = ".claude"
#: The Claude form's dispatcher (issue #178 R4), which the Kiro world does not hold.
CLAUDE_DISPATCHER = f"{CLAUDE_DIR}/hooks/hooks.py"
#: The Claude form's local settings file (issue #178 design D4), which the Kiro form never writes (AC-1.3).
LOCAL_SETTINGS_NAME = "settings.local.json"
SCRIPTS_RELATIVE = "scripts"
PATH_SEPARATOR = "/"
ENTRY_ANCHOR = "/"
README = "README.md"
PROJECT_SCRIPT = f"{SCRIPTS_RELATIVE}/tool.py"
MODE_SCRIPT = f"{SCRIPTS_RELATIVE}/install_mode.py"
SETTINGS_SCRIPT_RELATIVE = f"{SCRIPTS_RELATIVE}/framework_settings.py"
RUN_TESTS_SCRIPT = f"{SCRIPTS_RELATIVE}/run_tests.py"
PACKAGE_DIR = f"{SCRIPTS_RELATIVE}/github_api"
PACKAGE_INIT = f"{PACKAGE_DIR}/__init__.py"
PACKAGE_COMMAND = f"{PACKAGE_DIR}/commands/create_issue.py"
LOCAL_HELPER = f"{SCRIPTS_RELATIVE}/local_helper.py"
SCRIPT_BYTECODE = f"{SCRIPTS_RELATIVE}/{PYCACHE_DIR_NAME}/install_mode.cpython-39.pyc"
PACKAGE_BYTECODE = f"{PACKAGE_DIR}/{PYCACHE_DIR_NAME}/__init__.cpython-39.pyc"
KIRO_AGENT_FILE = f"{KIRO_DIR}/agents/issue-work-orchestrator.md"
KIRO_PROMPT_FILE = f"{KIRO_DIR}/prompts/auto-work.md"
KIRO_DOCS_FILE = f"{KIRO_DIR}/docs/run-identity.md"
KIRO_SPEC_FILE = f"{KIRO_DIR}/specs/feature-a/requirements.md"
KIRO_AGENT_STATE_FILE = f"{KIRO_DIR}/agent-state/spec-conductor/resume_state.md"
KIRO_MCP_SETTINGS = f"{KIRO_DIR}/settings/mcp.json"
KIRO_HOOK_DESCRIPTOR = f"{KIRO_DIR}/hooks/run-tests.kiro.hook"
KIRO_WORKTREES_NOTE = f"{KIRO_WORKTREES_DIR}/notes-beside-the-worktrees.md"
CREDENTIALS_DIR = "credentials"
CREDENTIAL = f"{CREDENTIALS_DIR}/github-pat.txt"
PROJECT_SETTINGS = "config/framework.json"
GITIGNORE = ".gitignore"

# --- The exclude file (the Kiro no-commit install's anchored lines, issue #194) -------------------------------------
KIRO_LINE = f"{ENTRY_ANCHOR}{KIRO_DIR}"
#: KU4's R6 case: the Kiro hooks and the marker hidden, `.kiro/steering/` under no hidden entry.
KIRO_PARTIAL_LINES: Tuple[str, ...] = (f"{ENTRY_ANCHOR}{KIRO_HOOKS_DIR}", f"{ENTRY_ANCHOR}{KIRO_MARKER}")
CLAUDE_LINE = f"{ENTRY_ANCHOR}{CLAUDE_DIR}"
#: The hidden `scripts/` entries of the world's exclude file, in its order.
SCRIPT_ENTRIES: Tuple[str, ...] = (MODE_SCRIPT, SETTINGS_SCRIPT_RELATIVE)
OTHER_EXCLUDE_LINES: Tuple[str, ...] = (
    f"{ENTRY_ANCHOR}{CREDENTIALS_DIR}",
    f"{ENTRY_ANCHOR}{PROJECT_SETTINGS}",
    "/tmp",
    f"{PYCACHE_DIR_NAME}/",
)
#: KU4's R5 `..` example: an exclude line over the main checkout's `credentials/`, under `scripts/` by its text.
DOT_DOT_PATH = f"{SCRIPTS_RELATIVE}/../{CREDENTIALS_DIR}"
DOT_DOT_LINE = f"{ENTRY_ANCHOR}{DOT_DOT_PATH}"

# --- The directories of one world -----------------------------------------------------------------------------------
HOOKS_DIR_NAME = "no-hooks"
NO_EXCLUDES_FILENAME = "no-excludes"
TARGET_DIR_NAME = "target"
PROPERTY_BASE_NAME = "kiro-worktree-install-property"
WORKTREE_PREFIX = "issue-"
PLAIN_DIR_NAME = "not-a-worktree"
NOTE_FILENAME = "note.md"
OUTSIDE_STEERING_DIR_NAME = "outside-steering"
OUTSIDE_KIRO_DIR_NAME = "outside-kiro"
OUTSIDE_FILENAME = "guide.md"
STEERING_LINK_TO_CREDENTIALS = f"{KIRO_STEERING_DIR}/linked-credentials"
STEERING_LINK_OUT = f"{KIRO_STEERING_DIR}/outside-link"
KIND_JUNCTION = "junction"
KIND_SYMLINK = "symlink"

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: this module's fixtures and the script need it"
GIT_SUCCESS = 0
TRUNK_BRANCH = "main"

# --- Contents -------------------------------------------------------------------------------------------------------
TRACKED_FILES: Mapping[str, bytes] = {
    README: b"# The target\n",
    PROJECT_SCRIPT: b"# a script the target tracks\n",
}
#: The files the Kiro form carries from the world's main checkout (design C1), some bytes with a carriage return.
STANDARD_CARRIED: Mapping[str, bytes] = {
    KIRO_DISPATCHER: b"# the Kiro dispatcher of the hidden install\n",
    KIRO_HOOKS_MODULE: b"# the hook runtime\n",
    KIRO_HOOK_LIBRARY: b"# the hook library\n",
    KIRO_CONTRACT: b"7\r\n",
    KIRO_HOOK_TEST: b"# a test of the hook runtime\n",
    MODE_SCRIPT: b"# the mode script\n",
    SETTINGS_SCRIPT_RELATIVE: b"# the settings accessor\n",
    STEERING_STANDARDS: b"# Coding Standards\r\n",
    STEERING_TOPIC: b"# Testing\n",
    KIRO_MARKER: b"0123456789abcdef0123456789abcdef01234567 2026-12-01 v2026.12.01\n",
}
STANDARD_BYTECODE: Mapping[str, bytes] = {
    KIRO_HOOK_BYTECODE: b"\x00\x01 not compiled code",
    SCRIPT_BYTECODE: b"\x00\x02 not compiled code",
}
#: What the Kiro main checkout hides and the Kiro form never carries (AC-1.1).
NEVER_CARRIED: Mapping[str, bytes] = {
    KIRO_AGENT_FILE: b"# the orchestrator of the install\n",
    KIRO_PROMPT_FILE: b"# the auto-work prompt\n",
    KIRO_DOCS_FILE: b"# the run identity\n",
    KIRO_SPEC_FILE: b"# Requirements of feature-a\n",
    KIRO_AGENT_STATE_FILE: b"Phase: IMPLEMENT\n",
    KIRO_MCP_SETTINGS: b'{"mcpServers": {}}\n',
    KIRO_HOOK_DESCRIPTOR: b'{"name": "run the tests"}\n',
    KIRO_WORKTREES_NOTE: b"# a note beside the worktrees\n",
    CREDENTIAL: b"not-a-real-token\n",
    PROJECT_SETTINGS: b'{"update": {"mode": "ask"}}\n',
}
#: The standard world's plan in design C1's order (`.kiro/hooks-bin`, the `scripts` entries in the exclude file's
#: order, `.kiro/steering`, the marker), each directory's names sorted, `__pycache__` never entered.
STANDARD_PLAN: Tuple[str, ...] = (
    KIRO_CONTRACT,
    KIRO_HOOK_LIBRARY,
    KIRO_HOOKS_MODULE,
    KIRO_DISPATCHER,
    KIRO_HOOK_TEST,
    MODE_SCRIPT,
    SETTINGS_SCRIPT_RELATIVE,
    STEERING_STANDARDS,
    STEERING_TOPIC,
    KIRO_MARKER,
)
CLAUDE_DISPATCHER_BYTES = b"# the dispatcher of a Claude install\n"
NOTE_BYTES = b"# a file of a directory that is no worktree\n"
OUTSIDE_BYTES = b"# a file outside the main checkout\n"
PRESENT_BYTES = b"# what the worktree already holds there\n"
TRACKED_STEERING_BYTES = b"# the worktree branch's own coding standards\n"
STEERING_IGNORED_BYTES = f"/{KIRO_STEERING_DIR}/\n".encode(encoding=TEXT_ENCODING)
RE_INCLUDED_BYTES = f"!/{MODE_SCRIPT}\n".encode(encoding=TEXT_ENCODING)
#: KU5: the file whose write fails, the last the Kiro plan writes (the marker is the last root), so every other planned
#: file was written before it.
FAILING_RELATIVE = KIRO_MARKER
WRITE_FAILURE_DETAIL = "the test's write refused this file"
OTHER_BYTES = b"bytes the test's write appended\n"
FAILURE_RAISES = "a-write-that-raises"
FAILURE_OTHER_BYTES = "a-write-of-other-bytes"

# --- KU1's drawn hidden install -------------------------------------------------------------------------------------
KIRO_HOOK_EXTRAS: Tuple[str, ...] = (
    KIRO_CONTRACT,
    KIRO_HOOK_LIBRARY,
    KIRO_HOOKS_MODULE,
    KIRO_HOOK_TEST,
    KIRO_GATE_FILE,
)
STEERING_FILES: Tuple[str, ...] = (STEERING_STANDARDS, STEERING_GUESSING, STEERING_TOPIC)
SCRIPT_FILES: Tuple[str, ...] = (
    MODE_SCRIPT,
    SETTINGS_SCRIPT_RELATIVE,
    RUN_TESTS_SCRIPT,
    PACKAGE_INIT,
    PACKAGE_COMMAND,
    LOCAL_HELPER,
)
BYTECODE_FILES: Tuple[str, ...] = (KIRO_HOOK_BYTECODE, KIRO_TEST_BYTECODE, SCRIPT_BYTECODE, PACKAGE_BYTECODE)


# --- Values the test computes itself --------------------------------------------------------------------------------


def encoded(*, text: str) -> bytes:
    return text.encode(encoding=TEXT_ENCODING)


def lines_text(*, lines: Sequence[str]) -> str:
    return NO_OUTPUT.join(f"{line}{LINE_FEED}" for line in lines)


def json_bytes(*, document: object) -> bytes:
    """`document` as JSON, indent 2, and a line feed."""
    return encoded(text=json.dumps(obj=document, indent=JSON_INDENT) + LINE_FEED)


def exclude_lines(*, script_entries: Sequence[str], kiro_lines: Sequence[str] = (KIRO_LINE,)) -> List[str]:
    """The Kiro no-commit exclude file: `kiro_lines`, then each hidden `scripts/` entry in its order, then the other
    lines."""
    return [*kiro_lines, *(f"{ENTRY_ANCHOR}{entry}" for entry in script_entries), *OTHER_EXCLUDE_LINES]


def step_argv(*, path: str, client: Optional[str]) -> List[str]:
    """`worktree-install [--client CLIENT] --path WORKTREE` (design C1), `--client` before `--path` as the Kiro texts
    name the step."""
    chosen = [] if client is None else [OPTION_CLIENT, client]
    return [CMD_WORKTREE_INSTALL, *chosen, OPTION_PATH, path]


def step_output(*, placed: Sequence[str], worktree: Path) -> str:
    """AC-1.4's standard output: one `placed <relative path>` line per file in plan order, then `installed <worktree>`,
    the worktree resolved, with forward slashes."""
    lines = [
        *(f"{PLACED_PREFIX}{relative}" for relative in placed),
        f"{WORD_INSTALLED} {worktree.resolve().as_posix()}",
    ]
    return lines_text(lines=lines)


def placed_lines(*, out: str) -> List[str]:
    return [line for line in out.splitlines() if line.startswith(PLACED_PREFIX)]


def relative_forms(*, relative: str) -> Tuple[str, ...]:
    """The texts that name `relative` in a line: its `/`-separated form, and the host's own (a path of the worktree
    printed with backslashes on Windows holds the second)."""
    return tuple(dict.fromkeys((relative, str(PurePath(relative)))))


def absolute_forms(*, path: Path) -> Tuple[str, ...]:
    """The texts that name the absolute `path` in a line: as given and resolved, each in the host's form and with
    forward slashes."""
    resolved = path.resolve()
    return tuple(dict.fromkeys((str(path), path.as_posix(), str(resolved), resolved.as_posix())))


def names_one_of(*, text: str, forms: Sequence[str]) -> bool:
    return any(form in text for form in forms)


def failed_checks(*, checks: Sequence[Tuple[str, bool]]) -> List[str]:
    """The name of each of a row's `checks` that does not hold, in order: every check is judged before the row
    asserts the list empty once, so a failing row names each check it fails; copied from
    `test_install_mode_worktree.py`."""
    return [name for name, holds_now in checks if not holds_now]


def has_pycache_part(*, relative: str) -> bool:
    return PYCACHE_DIR_NAME in PurePosixPath(relative).parts


def is_within(*, relative: str, directory: str) -> bool:
    return relative == directory or relative.startswith(f"{directory}{PATH_SEPARATOR}")


# --- The oracle: design C1's carried set, walked over the fixture's own layout --------------------------------------


class LayoutWalk:
    """`CheckoutWalk` over a layout given as its files' `/`-separated paths: a path is found once, a file in the order
    found, a directory's names walked in sorted order, a `__pycache__` never entered; copied from
    `test_install_mode_worktree.py`."""

    def __init__(self, *, files: Iterable[str]) -> None:
        self.files = frozenset(files)
        self.order: List[str] = []
        self._found: Set[str] = set()

    def add(self, *, relative: str) -> None:
        if relative in self._found or has_pycache_part(relative=relative):
            return
        names = self._names(directory=relative)
        if relative not in self.files and not names:
            return
        self._found.add(relative)
        if relative in self.files:
            self.order.append(relative)
            return
        for name in names:
            self.add(relative=f"{relative}{PATH_SEPARATOR}{name}")

    def _names(self, *, directory: str) -> List[str]:
        prefix = f"{directory}{PATH_SEPARATOR}"
        below = (path[len(prefix) :] for path in self.files if path.startswith(prefix))
        return sorted({rest.split(sep=PATH_SEPARATOR)[0] for rest in below})


def kiro_carried_paths(*, files: Iterable[str], tracked: Iterable[str], script_entries: Sequence[str]) -> List[str]:
    """Design C1's plan order for the Kiro form (AC-1.1): `.kiro/hooks-bin`, each hidden `scripts` entry of the
    exclude file in its order, `.kiro/steering`, then `.kiro/FRAMEWORK_COMMIT`, each walked over `files`
    (`LayoutWalk`), every tracked path dropped."""
    walk = LayoutWalk(files=files)
    for root in (KIRO_HOOKS_DIR, *script_entries, KIRO_STEERING_DIR, KIRO_MARKER):
        walk.add(relative=root)
    dropped = frozenset(tracked)
    return [relative for relative in walk.order if relative not in dropped]


# --- Files, links and snapshots -------------------------------------------------------------------------------------


def write_bytes(*, path: Path, data: bytes) -> None:
    """Write `data` exactly (no newline translation), creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def write_files(*, root: Path, files: Mapping[str, bytes]) -> None:
    for relative, data in files.items():
        write_bytes(path=root / relative, data=data)


def holds(*, path: Path) -> bool:
    """Whether anything is at `path`, a link (dangling or not) included, by `Path.lstat`."""
    try:
        path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    return True


def is_link(*, path: Path) -> bool:
    """By `lstat`: a symbolic link, or on Windows any reparse point (a junction among them,
    `st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT`); the attribute exists only on Windows, so the check is
    narrowed on `sys.platform`; copied from `test_install_mode_worktree.py`."""
    if path.is_symlink():
        return True
    if sys.platform == "win32":
        return bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    return False


def make_directory_link(*, link: Path, target: Path) -> str:
    """The host's kind of directory link at `link` to `target`, and its kind: a junction on Windows, which needs no
    privilege, and a symlink elsewhere; copied from `test_install_mode_worktree.py` `make_directory_link`."""
    link.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":  # not os.name: mypy narrows on sys.platform, and CreateJunction is Windows-only
        import _winapi

        _winapi.CreateJunction(str(target), str(link))  # its parameters are positional-only
        return KIND_JUNCTION
    link.symlink_to(target=target, target_is_directory=True)
    return KIND_SYMLINK


def tree_state(*, root: Path, skipped: FrozenSet[str]) -> Dict[str, Optional[bytes]]:
    """Every entry under `root`, but those named in `skipped` and what they hold, keyed by its path relative to `root`:
    a file's bytes, None for a directory, `LINK_MARK` for a link, which is never followed; copied from
    `test_install_mode_worktree.py` `tree_state`."""
    state: Dict[str, Optional[bytes]] = {}
    pending = [root]
    while pending:
        directory = pending.pop()
        for entry in directory.iterdir():
            if entry.name in skipped:
                continue
            key = entry.relative_to(root).as_posix()
            if is_link(path=entry):
                state[key] = LINK_MARK
            elif entry.is_dir():
                state[key] = None
                pending.append(entry)
            else:
                state[key] = entry.read_bytes()
    return state


def changed_entries(*, before: Mapping[str, Optional[bytes]], after: Mapping[str, Optional[bytes]]) -> List[str]:
    """Each path that one state holds and the other does not, or that holds something else in each, sorted."""
    keys = {*before, *after}
    return sorted(key for key in keys if key not in before or key not in after or before[key] != after[key])


def clear_checkout(*, root: Path) -> None:
    """Everything under `root` but its `.git` removed, a link removed and never followed."""
    for entry in [child for child in root.iterdir() if child.name != GIT_DIR_NAME]:
        if entry.is_dir() and not is_link(path=entry):
            shutil.rmtree(path=entry)
        else:
            entry.unlink()


# --- Git ------------------------------------------------------------------------------------------------------------


def environment_without_git_variables() -> Dict[str, str]:
    """This process's environment without any `GIT_` variable (a `GIT_DIR` set by a hook that runs the suite would
    otherwise point a fixture's git at that hook's repository)."""
    return {name: value for name, value in os.environ.items() if not name.upper().startswith(GIT_VARIABLE_PREFIX)}


def identity_options(*, hooks: Path, excludes: Path) -> List[str]:
    """The options of `test_install_mode_worktree.py` `identity_options` (hooks off, a fixed user, no signing, no
    line-end conversion, `main`) and an empty `core.excludesFile`."""
    options = (
        f"core.hooksPath={hooks.as_posix()}",
        "user.name=test",
        "user.email=test@example.invalid",
        "commit.gpgsign=false",
        "tag.gpgsign=false",
        "core.autocrlf=false",
        f"core.excludesFile={excludes.as_posix()}",
        f"init.defaultBranch={TRUNK_BRANCH}",
    )
    return [part for option in options for part in (COMMAND_FLAG, option)]


def describe(*, completed: subprocess.CompletedProcess[bytes]) -> str:
    out = completed.stdout.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    err = completed.stderr.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    return f"{completed.args}: exit {completed.returncode}\n--- stdout\n{out}\n--- stderr\n{err}"


class Git:
    """The fixture's git: each call `-C` its own repository, with `identity_options`, bounded, no input."""

    def __init__(self, *, hooks: Path, excludes: Path) -> None:
        self.hooks = hooks
        self.excludes = excludes

    def run(self, *, repository: Path, args: Sequence[str]) -> subprocess.CompletedProcess[bytes]:
        options = identity_options(hooks=self.hooks, excludes=self.excludes)
        return subprocess.run(
            args=[GIT_PROGRAM, DIRECTORY_FLAG, str(repository), *options, *args],
            cwd=str(repository),
            env=environment_without_git_variables(),
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=CHILD_TIMEOUT_SECONDS,
            check=False,
        )

    def output(self, *, repository: Path, args: Sequence[str]) -> bytes:
        """The standard output of one git command that must succeed; a failure is an assertion that names it."""
        completed = self.run(repository=repository, args=args)
        assert completed.returncode == GIT_SUCCESS, (
            f"the fixture's git failed in {repository}: {describe(completed=completed)}"
        )
        return bytes(completed.stdout)

    def text(self, *, repository: Path, args: Sequence[str]) -> str:
        return self.output(repository=repository, args=args).decode(encoding=TEXT_ENCODING).strip()

    def succeeds(self, *, repository: Path, args: Sequence[str]) -> bool:
        return self.run(repository=repository, args=args).returncode == GIT_SUCCESS


# --- The world ------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class WorldState:
    """What a refused step leaves as it was: every entry under the base outside a `.git`, and the clone's git common
    directory but its `index` files."""

    files: Dict[str, Optional[bytes]]
    common: Dict[str, Optional[bytes]]


@dataclass(frozen=True)
class HiddenLayout:
    """One KU1 example's hidden Kiro install in the main checkout: every untracked file with its bytes, and the hidden
    `scripts` entries of the exclude file in their order."""

    files: Tuple[Tuple[str, bytes], ...]
    script_entries: Tuple[str, ...]

    @property
    def contents(self) -> Dict[str, bytes]:
        return dict(self.files)


class KiroStepWorld:
    """One row's clone under its base: the main checkout `target` holding the hidden Kiro install of the no-commit mode
    and no `.claude/`, its linked worktrees under `.kiro/worktrees/`, and what a case adds beside it."""

    def __init__(self, *, base: Path) -> None:
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        self.base = base.resolve()
        self.hooks = self.base / HOOKS_DIR_NAME
        self.hooks.mkdir(parents=True, exist_ok=True)
        self.no_excludes = self.base / NO_EXCLUDES_FILENAME
        write_bytes(path=self.no_excludes, data=NO_BYTES)
        self.git = Git(hooks=self.hooks, excludes=self.no_excludes)
        self.main = self.base / TARGET_DIR_NAME
        self.common = self.main / GIT_DIR_NAME
        self.files: Dict[str, bytes] = {}
        self.script_entries: Tuple[str, ...] = ()
        self.exclude: Tuple[str, ...] = ()
        self._names = itertools.count(start=1)
        self._worktrees: List[Path] = []

    # --- Building ---------------------------------------------------------------------------------------------------

    def build(self) -> KiroStepWorld:
        """The main checkout's one commit of `TRACKED_FILES`, its mode record `no-commit`, and its hidden install."""
        self.main.mkdir(parents=True)
        self.git.text(repository=self.main, args=["init", "-q", "-b", TRUNK_BRANCH])
        answer = self.git.text(repository=self.main, args=["rev-parse", "--git-common-dir"])
        self.common = (self.main / answer).resolve()
        self.commit(checkout=self.main, files=TRACKED_FILES, message="the target's own files")
        self.record_mode(mode=MODE_NO_COMMIT)
        hidden = {**STANDARD_CARRIED, **STANDARD_BYTECODE, **NEVER_CARRIED}
        self.install(files=hidden, script_entries=SCRIPT_ENTRIES)
        return self

    def install(self, *, files: Mapping[str, bytes], script_entries: Sequence[str]) -> None:
        """`files` written under the main checkout, untracked, and the Kiro exclude file with `script_entries`."""
        write_files(root=self.main, files=files)
        self.files = dict(files)
        self.script_entries = tuple(script_entries)
        self.write_exclude(lines=exclude_lines(script_entries=script_entries))

    def write_exclude(self, *, lines: Sequence[str]) -> None:
        """The clone's exclude file holding exactly `lines`."""
        write_bytes(path=self.common / EXCLUDE_RELATIVE, data=encoded(text=lines_text(lines=lines)))
        self.exclude = tuple(lines)

    def record_mode(self, *, mode: str) -> None:
        """The clone's install-mode record (issue #177 design D2) holding `mode`."""
        write_bytes(path=self.common / MODE_RECORD_FILENAME, data=json_bytes(document={FIELD_MODE: mode}))

    def commit(self, *, checkout: Path, files: Mapping[str, bytes], message: str) -> None:
        """`files` written, force-added (a hidden path among them) and committed in `checkout`."""
        write_files(root=checkout, files=files)
        self.git.text(repository=checkout, args=["add", "-f", "--", *files])
        self.git.text(repository=checkout, args=["commit", "-q", "-m", message])

    def worktree(self) -> Path:
        """A fresh linked worktree at `.kiro/worktrees/issue-<n>`, the Kiro flows' place, detached at the main
        checkout's commit."""
        path = self.main / KIRO_WORKTREES_DIR / f"{WORKTREE_PREFIX}{next(self._names)}"
        path.parent.mkdir(parents=True, exist_ok=True)
        self.git.text(repository=self.main, args=["worktree", "add", "--quiet", "--detach", path.as_posix()])
        assert (path / GIT_DIR_NAME).is_file(), f"the fixture's {path} holds no {GIT_DIR_NAME} file: it is no worktree"
        self._worktrees.append(path)
        return path

    def fresh_worktree(self, *, layout: HiddenLayout) -> Path:
        """KU1's reset before an example: every worktree of the previous one removed, the main checkout emptied but its
        `.git` and its tracked files rewritten, `layout` installed, and a fresh worktree added."""
        for previous in self._worktrees:
            self.git.run(repository=self.main, args=["worktree", "remove", "--force", previous.as_posix()])
        self._worktrees.clear()
        self.git.text(repository=self.main, args=["worktree", "prune"])
        clear_checkout(root=self.main)
        write_files(root=self.main, files=TRACKED_FILES)
        self.record_mode(mode=MODE_NO_COMMIT)
        self.install(files=layout.contents, script_entries=layout.script_entries)
        return self.worktree()

    # --- Reading ----------------------------------------------------------------------------------------------------

    def relative(self, *, path: Path) -> str:
        """`path` relative to the main checkout's top, with forward slashes: how the Kiro flows name their worktree."""
        return path.relative_to(self.main).as_posix()

    def carried(self) -> List[str]:
        """Design C1's plan order for the main checkout as the world made it (`kiro_carried_paths`)."""
        return kiro_carried_paths(
            files=(*self.files, *TRACKED_FILES), tracked=TRACKED_FILES, script_entries=self.script_entries
        )

    def wanted(self) -> Dict[str, Optional[bytes]]:
        """AC-2.4: each carried path with the bytes the main checkout holds there."""
        return {relative: self.files[relative] for relative in self.carried()}

    def tracked(self, *, checkout: Path) -> FrozenSet[str]:
        listed = self.git.output(repository=checkout, args=["ls-files", "-z"])
        return frozenset(name for name in listed.decode(encoding=TEXT_ENCODING).split(sep=NUL) if name)

    def untracked_files(self, *, checkout: Path) -> Dict[str, Optional[bytes]]:
        """Every file under `checkout` outside its `.git` that it does not track, with its bytes (a link
        `LINK_MARK`)."""
        tracked = self.tracked(checkout=checkout)
        state = tree_state(root=checkout, skipped=GIT_SKIPPED)
        return {relative: data for relative, data in state.items() if data is not None and relative not in tracked}

    def ignored(self, *, checkout: Path, relative: str) -> bool:
        """Whether `git check-ignore -q` in `checkout` reports `relative` ignored."""
        return self.git.succeeds(repository=checkout, args=["check-ignore", "-q", "--", relative])

    def state(self) -> WorldState:
        return WorldState(
            files=tree_state(root=self.base, skipped=GIT_SKIPPED),
            common=tree_state(root=self.common, skipped=INDEX_SKIPPED),
        )


def make_world(*, base: Path) -> KiroStepWorld:
    return KiroStepWorld(base=base).build()


@pytest.fixture(scope="module")
def property_world(tmp_path_factory: pytest.TempPathFactory) -> KiroStepWorld:
    """Module-scoped, so KU1's `@given` signature holds no function-scoped fixture."""
    return make_world(base=tmp_path_factory.mktemp(basename=PROPERTY_BASE_NAME))


# --- Loading and running --------------------------------------------------------------------------------------------


def require(*, module: ModuleType, names: Sequence[str]) -> None:
    for name in names:
        assert hasattr(module, name), f"{module.__name__} defines no {name} (issue #196 design C1)"


def load_by_path(*, location: Path, names: Sequence[str], monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The module at `location`, loaded afresh under a name of its own that `sys.modules` holds until `monkeypatch`
    is undone (`dataclasses._is_type`, Python 3.14, reads a class's module from there), with each of `names`
    asserted; copied from `test_install_mode_worktree.py`."""
    name = f"{LOADED_NAME_PREFIX}{next(_LOAD_COUNT)}"
    spec = importlib.util.spec_from_file_location(name=name, location=location)
    assert spec is not None and spec.loader is not None, f"{location} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    spec.loader.exec_module(module=module)
    require(module=module, names=names)
    return module


def load_script(*, monkeypatch: pytest.MonkeyPatch, names: Sequence[str] = (NAME_MAIN,)) -> ModuleType:
    assert SCRIPT.is_file(), MISSING_FILE.format(path=SCRIPT)
    return load_by_path(location=SCRIPT, names=names, monkeypatch=monkeypatch)


class ReasonCollector(logging.Handler):
    """Every message the script logs at ERROR while one command runs, one reason per record."""

    def __init__(self) -> None:
        super().__init__(level=logging.ERROR)
        self.messages: List[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


@dataclass(frozen=True)
class Outcome:
    """One in-process run of `main`: its exit code, its standard output and standard error, and every reason it
    logged."""

    code: object
    out: str
    err: str
    logged: Tuple[str, ...]


def run_main(*, module: ModuleType, root: Path, argv: Sequence[str], monkeypatch: pytest.MonkeyPatch) -> Outcome:
    """`main(argv=argv)` in-process with `root` as the working directory: its return value, or the code of the
    `SystemExit` it raises, what it wrote to standard output and standard error, and what it logged at ERROR; copied
    from `test_install_mode_worktree.py` `run_main`."""
    monkeypatch.chdir(path=root)
    captured = io.StringIO()
    errors = io.StringIO()
    collector = ReasonCollector()
    script_logger = logging.getLogger(name=SCRIPT_LOGGER_NAME)
    script_logger.addHandler(hdlr=collector)
    try:
        with contextlib.redirect_stdout(new_target=captured), contextlib.redirect_stderr(new_target=errors):
            try:
                code = module.main(argv=list(argv))
            except SystemExit as exit_request:
                code = exit_request.code
    finally:
        script_logger.removeHandler(hdlr=collector)
    return Outcome(code=code, out=captured.getvalue(), err=errors.getvalue(), logged=tuple(collector.messages))


def run_step(
    *, module: ModuleType, working: Path, argv: Sequence[str], per_worktree: bool, monkeypatch: pytest.MonkeyPatch
) -> Outcome:
    """`argv` from `working`, issue #178 design D4's `LOCAL_SETTINGS_PER_WORKTREE` set to `per_worktree` on the loaded
    module by `monkeypatch` (the constant #178 ships, asserted first)."""
    assert hasattr(module, NAME_PER_WORKTREE), f"{SCRIPT.name} declares no {NAME_PER_WORKTREE} (issue #178 design D4)"
    monkeypatch.setattr(target=module, name=NAME_PER_WORKTREE, value=per_worktree)
    return run_main(module=module, root=working, argv=argv, monkeypatch=monkeypatch)


def kiro_step(
    *, module: ModuleType, working: Path, path: str, per_worktree: bool, monkeypatch: pytest.MonkeyPatch
) -> Outcome:
    """The Kiro form, `worktree-install --client kiro --path <path>`, from `working`."""
    argv = step_argv(path=path, client=CLIENT_KIRO)
    return run_step(module=module, working=working, argv=argv, per_worktree=per_worktree, monkeypatch=monkeypatch)


def assert_status(*, outcome: Outcome, code: int, module: ModuleType, names: Sequence[str] = KIRO_NAMES) -> None:
    """A row's first assertion: its exit status (argparse's usage status, 2, for a `--client kiro` or `--client claude`
    call before task 1.3), then that the module defines each of `names`, design C1's added names by default."""
    assert outcome.code == code, outcome
    require(module=module, names=names)


def refusal_problems(*, outcome: Outcome, world: KiroStepWorld, before: WorldState, named: Sequence[str]) -> List[str]:
    """Issue #178 design § Error handling, for either form: nothing on standard output, every logged reason a
    `worktree-install:` line, one of them naming the case's path in one of `named`'s forms, and nothing written: no
    entry under the base outside a `.git` changed, and none of the git common directory but its `index` files."""
    after = world.state()
    logged = outcome.logged
    changed = changed_entries(before=before.files, after=after.files)
    changed_common = changed_entries(before=before.common, after=after.common)
    return failed_checks(
        checks=(
            ("nothing on standard output", outcome.out == NO_OUTPUT),
            ("a reason logged", logged != ()),
            (f"every reason a {REFUSAL_PREFIX} line", all(line.startswith(REFUSAL_PREFIX) for line in logged)),
            (f"a reason names {named[0]}", any(names_one_of(text=line, forms=named) for line in logged)),
            (f"nothing written under the base (changed {changed})", changed == []),
            (f"nothing written in the git common directory (changed {changed_common})", changed_common == []),
        )
    )


# --- KU1: the carried set (AC-1.1, AC-1.3, AC-2.4) ------------------------------------------------------------------


def chosen(*, draw: st.DrawFn, names: Sequence[str]) -> List[str]:
    """Each of `names` that a drawn boolean keeps, in order."""
    return [name for name in names if draw(strategy=st.booleans())]


def script_entry_candidates(*, scripts: Sequence[str]) -> List[str]:
    """The hidden `scripts` entries an example may draw: the directory itself, each directory between it and a drawn
    file, and each drawn file."""
    directories = (
        parent.as_posix()
        for relative in scripts
        for parent in reversed(PurePosixPath(relative).parents)
        if parent.parts and parent.as_posix() != SCRIPTS_RELATIVE
    )
    return list(dict.fromkeys((SCRIPTS_RELATIVE, *directories, *scripts)))


@st.composite
def kiro_layouts(draw: st.DrawFn) -> HiddenLayout:
    """A hidden Kiro install: the dispatcher and any of `KIRO_HOOK_EXTRAS`, any of `STEERING_FILES`, the marker or
    not, any of `SCRIPT_FILES`, any of `BYTECODE_FILES`, each with drawn bytes, and `NEVER_CARRIED`; the hidden
    `scripts` entries drawn among `script_entry_candidates` in a drawn order."""
    scripts = chosen(draw=draw, names=SCRIPT_FILES)
    drawn = [KIRO_DISPATCHER, *chosen(draw=draw, names=KIRO_HOOK_EXTRAS), *chosen(draw=draw, names=STEERING_FILES)]
    drawn.extend(chosen(draw=draw, names=(KIRO_MARKER,)))
    drawn.extend(scripts)
    drawn.extend(chosen(draw=draw, names=BYTECODE_FILES))
    candidates = script_entry_candidates(scripts=scripts)
    entries = draw(
        strategy=st.lists(elements=st.sampled_from(elements=candidates), unique=True, max_size=len(candidates))
    )
    contents = {relative: draw(strategy=st.binary(max_size=BYTES_MAX_SIZE)) for relative in drawn}
    return HiddenLayout(files=tuple({**contents, **NEVER_CARRIED}.items()), script_entries=tuple(entries))


def marked_layout(*, paths: Sequence[str], script_entries: Sequence[str]) -> HiddenLayout:
    """An explicit example: each of `paths` holding bytes that name it, the first of them empty."""
    contents = {relative: encoded(text=f"# {relative}{CRLF}") for relative in paths}
    if paths:
        contents[paths[0]] = NO_BYTES
    return HiddenLayout(files=tuple({**contents, **NEVER_CARRIED}.items()), script_entries=tuple(script_entries))


#: Every drawable file; `scripts/run_tests.py`, the package directory and `install_mode.py` hidden, so
#: `framework_settings.py` and `local_helper.py` are unhidden `scripts/` files.
LAYOUT_EVERY_KIND = marked_layout(
    paths=(KIRO_DISPATCHER, *KIRO_HOOK_EXTRAS, *STEERING_FILES, KIRO_MARKER, *SCRIPT_FILES, *BYTECODE_FILES),
    script_entries=(RUN_TESTS_SCRIPT, PACKAGE_DIR, MODE_SCRIPT),
)
#: The dispatcher alone, empty: no steering, no marker and no `scripts` entry.
LAYOUT_DISPATCHER_ONLY = marked_layout(paths=(KIRO_DISPATCHER,), script_entries=())
#: One file entry, then the whole `scripts` directory: the file first, then the rest in the walk's order.
LAYOUT_WHOLE_SCRIPTS_AFTER_A_FILE = marked_layout(
    paths=(KIRO_DISPATCHER, STEERING_TOPIC, KIRO_MARKER, *SCRIPT_FILES, PACKAGE_BYTECODE, KIRO_TEST_BYTECODE),
    script_entries=(LOCAL_HELPER, SCRIPTS_RELATIVE),
)


@hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None, report_multiple_bugs=False)
@hypothesis.given(layout=kiro_layouts())
@hypothesis.example(layout=LAYOUT_EVERY_KIND)
@hypothesis.example(layout=LAYOUT_DISPATCHER_ONLY)
@hypothesis.example(layout=LAYOUT_WHOLE_SCRIPTS_AFTER_A_FILE)
def test_the_kiro_form_carries_every_hidden_file_and_nothing_else(
    property_world: KiroStepWorld, layout: HiddenLayout
) -> None:
    """KU1 (AC-1.1, AC-1.3, AC-2.4), design C1: for every drawn hidden Kiro install, the dispatcher and any of the
    other files under `.kiro/hooks-bin/` and `.kiro/steering/`, the marker or not, any `scripts/` files, `__pycache__`
    files among them, every file's bytes drawn, and the hidden `scripts` entries drawn among the directory, its
    subdirectories and its files in a drawn order, `worktree-install --client kiro --path .kiro/worktrees/issue-<n>`
    exits 0, prints a `placed <path>` line per carried file in plan order, then `installed <worktree>`, leaves as the
    worktree's untracked files exactly `kiro_carried_paths`, each with the main checkout's bytes (no `__pycache__`
    file, no unhidden or tracked `scripts/` file, none of `.kiro/agents/`, `.kiro/specs/`, `.kiro/worktrees/`,
    `credentials/` or the rest the main checkout hides), and no `.claude/` path in the worktree. Explicit examples
    fail without shrinking, and `report_multiple_bugs` is off, so before task 1.3 the row is red on the first one's
    exit status."""
    worktree = property_world.fresh_worktree(layout=layout)
    expected = property_world.carried()
    wanted = property_world.wanted()

    with pytest.MonkeyPatch.context() as patch:
        module = load_script(monkeypatch=patch)
        path = property_world.relative(path=worktree)
        outcome = kiro_step(
            module=module, working=property_world.main, path=path, per_worktree=False, monkeypatch=patch
        )

    assert_status(outcome=outcome, code=EXIT_OK, module=module)
    placed = property_world.untracked_files(checkout=worktree)
    problems = failed_checks(
        checks=(
            (
                "a placed line per carried path in plan order, then installed",
                outcome.out == step_output(placed=expected, worktree=worktree),
            ),
            ("the worktree's untracked files are the carried set with its bytes", placed == wanted),
            (f"no {CLAUDE_DIR} in the worktree", not holds(path=worktree / CLAUDE_DIR)),
        )
    )
    assert problems == [], f"{problems}: {layout}: {outcome}; placed {sorted(placed)}, expected {sorted(wanted)}"


# --- KU2: the output (AC-1.4) ---------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="per_worktree", argvalues=BRANCHES, ids=BRANCH_IDS)
def test_the_kiro_form_prints_each_placed_path_then_installed(
    per_worktree: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """KU2 (AC-1.4): with the constant false and true, the Kiro form exits 0, its standard output is `placed <path>`
    for each path of `STANDARD_PLAN` in that order, then `installed <worktree>` with forward slashes, and it writes
    nothing on standard error and logs nothing."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    worktree = world.worktree()

    outcome = kiro_step(
        module=module,
        working=world.main,
        path=world.relative(path=worktree),
        per_worktree=per_worktree,
        monkeypatch=monkeypatch,
    )

    assert_status(outcome=outcome, code=EXIT_OK, module=module)
    problems = failed_checks(
        checks=(
            (
                "a placed line per path of the standard plan, in order, then installed with forward slashes",
                outcome.out == step_output(placed=STANDARD_PLAN, worktree=worktree),
            ),
            ("nothing on standard error", outcome.err == NO_OUTPUT),
            ("nothing logged", outcome.logged == ()),
        )
    )
    assert problems == [], f"{problems}: {outcome}"


# --- KU3: the Kiro dispatcher (AC-1.2) ------------------------------------------------------------------------------


class Arrangement(Protocol):
    """What a KU3 case changes in the world before the worktree is added."""

    def __call__(self, *, world: KiroStepWorld) -> None: ...


def kiro_install_without_its_dispatcher(*, world: KiroStepWorld) -> None:
    """KU3 (a): the Kiro install without `.kiro/hooks-bin/kiro_hooks.py`, the rest of `.kiro/hooks-bin/` kept."""
    (world.main / KIRO_DISPATCHER).unlink()


def claude_dispatcher_in_place_of_the_kiro_one(*, world: KiroStepWorld) -> None:
    """KU3 (b): of the two dispatchers the main checkout holds only `.claude/hooks/hooks.py`, hidden by `/.claude`."""
    (world.main / KIRO_DISPATCHER).unlink()
    write_bytes(path=world.main / CLAUDE_DISPATCHER, data=CLAUDE_DISPATCHER_BYTES)
    world.write_exclude(lines=(*world.exclude, CLAUDE_LINE))


#: Each KU3 case: its arrangement and its id.
DISPATCHER_CASES: Tuple[Tuple[Arrangement, str], ...] = (
    (kiro_install_without_its_dispatcher, "a-kiro-install-without-kiro-hooks"),
    (claude_dispatcher_in_place_of_the_kiro_one, "only-the-claude-dispatcher"),
)


@pytest.mark.parametrize(
    argnames="arrange",
    argvalues=[arrange for arrange, _ in DISPATCHER_CASES],
    ids=[label for _, label in DISPATCHER_CASES],
)
def test_the_kiro_form_refuses_a_main_checkout_without_kiro_hooks(
    arrange: Arrangement, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """KU3 (AC-1.2), design C1's R4: where the main checkout holds no `.kiro/hooks-bin/kiro_hooks.py` — (a) the Kiro
    install without it, (b) the main checkout holding `.claude/hooks/hooks.py` in its place — the Kiro form exits 1,
    prints nothing, logs only `worktree-install:` lines, one naming `.kiro/hooks-bin/kiro_hooks.py` and none naming
    `.claude/hooks/hooks.py`, and changes no entry under the base or in the git common directory."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    arrange(world=world)
    worktree = world.worktree()
    before = world.state()

    outcome = kiro_step(
        module=module,
        working=world.main,
        path=world.relative(path=worktree),
        per_worktree=False,
        monkeypatch=monkeypatch,
    )

    assert_status(outcome=outcome, code=EXIT_ERROR, module=module)
    claude_forms = relative_forms(relative=CLAUDE_DISPATCHER)
    problems = refusal_problems(
        outcome=outcome, world=world, before=before, named=relative_forms(relative=KIRO_DISPATCHER)
    )
    problems.extend(
        failed_checks(
            checks=(
                (
                    f"no line names {CLAUDE_DISPATCHER}",
                    not any(names_one_of(text=line, forms=claude_forms) for line in outcome.logged),
                ),
            )
        )
    )
    assert problems == [], f"{problems}: {outcome}"


# --- KU4: the refusals of the Claude form, on the Kiro roots (AC-1.2) -----------------------------------------------


@dataclass(frozen=True)
class StepCall:
    """One refused Kiro form: the working directory, the `--path` text, and the forms of the path a reason must name
    (any one of them)."""

    working: Path
    path: str
    named: Tuple[str, ...]


def call_for(*, world: KiroStepWorld, worktree: Path, named: Tuple[str, ...]) -> StepCall:
    """The Kiro flows' call for `worktree`: from the main checkout's top, `--path .kiro/worktrees/issue-<n>`."""
    return StepCall(working=world.main, path=world.relative(path=worktree), named=named)


def linked_worktree_as_working_directory(*, world: KiroStepWorld) -> StepCall:
    """R1: run from the top of the linked worktree, `--path` that worktree's absolute path; the reason names the
    working directory, in any absolute form, each of which holds its path relative to the main checkout."""
    worktree = world.worktree()
    named = relative_forms(relative=world.relative(path=worktree))
    return StepCall(working=worktree, path=str(worktree), named=named)


def committed_install(*, world: KiroStepWorld) -> StepCall:
    """R2: the clone's mode record holds `committed`."""
    world.record_mode(mode=MODE_COMMITTED)
    return call_for(world=world, worktree=world.worktree(), named=(MODE_COMMITTED,))


def no_install_state(*, world: KiroStepWorld) -> StepCall:
    """R2: no mode record and no marker (the Kiro world holds `.kiro/FRAMEWORK_COMMIT` only), so the state is
    `not-installed`."""
    (world.common / MODE_RECORD_FILENAME).unlink()
    (world.main / KIRO_MARKER).unlink()
    return call_for(world=world, worktree=world.worktree(), named=(STATE_NOT_INSTALLED,))


def directory_that_is_no_worktree(*, world: KiroStepWorld) -> StepCall:
    """R3: `--path` a plain directory under `.kiro/worktrees/`, which `git worktree list` does not name."""
    plain = world.main / KIRO_WORKTREES_DIR / PLAIN_DIR_NAME
    write_bytes(path=plain / NOTE_FILENAME, data=NOTE_BYTES)
    return StepCall(working=world.main, path=world.relative(path=plain), named=relative_forms(relative=PLAIN_DIR_NAME))


def main_checkout_as_the_path(*, world: KiroStepWorld) -> StepCall:
    """R3: `--path` the main checkout itself, the first entry `git worktree list` names."""
    return StepCall(working=world.main, path=str(world.main), named=absolute_forms(path=world.main))


def dot_dot_exclude_line(*, world: KiroStepWorld) -> StepCall:
    """R5, a `..` part: the exclude line `/scripts/../credentials`, which names the main checkout's `credentials/` and
    starts like a `scripts/` entry (`_hidden_scripts` keeps it)."""
    world.write_exclude(lines=(*world.exclude, DOT_DOT_LINE))
    return call_for(world=world, worktree=world.worktree(), named=relative_forms(relative=DOT_DOT_PATH))


def steering_link_to_the_credentials(*, world: KiroStepWorld) -> StepCall:
    """R5, a link inside the main checkout that points elsewhere in it: a directory link under `.kiro/steering/` to the
    main checkout's `credentials/` (a junction on Windows)."""
    link = world.main / STEERING_LINK_TO_CREDENTIALS
    kind = make_directory_link(link=link, target=world.main / CREDENTIALS_DIR)
    assert is_link(path=link), f"the fixture's {kind} {link} is not a link"
    return call_for(world=world, worktree=world.worktree(), named=relative_forms(relative=STEERING_LINK_TO_CREDENTIALS))


def steering_link_out_of_the_checkout(*, world: KiroStepWorld) -> StepCall:
    """R5, a path resolving out of the main checkout: a directory link under `.kiro/steering/` to a directory beside it
    that holds a file."""
    outside = world.base / OUTSIDE_STEERING_DIR_NAME
    write_bytes(path=outside / OUTSIDE_FILENAME, data=OUTSIDE_BYTES)
    link = world.main / STEERING_LINK_OUT
    kind = make_directory_link(link=link, target=outside)
    assert is_link(path=link), f"the fixture's {kind} {link} is not a link"
    return call_for(world=world, worktree=world.worktree(), named=relative_forms(relative=STEERING_LINK_OUT))


def steering_under_no_hidden_entry(*, world: KiroStepWorld) -> StepCall:
    """R6: the exclude file hides `/.kiro/hooks-bin` and `/.kiro/FRAMEWORK_COMMIT`, not `/.kiro`, so `.kiro/steering/`
    lies under no hidden entry; the worktree's own commit tracks a `.gitignore` ignoring `/.kiro/steering/`, so R8
    finds the steering destinations ignored."""
    world.write_exclude(lines=exclude_lines(script_entries=world.script_entries, kiro_lines=KIRO_PARTIAL_LINES))
    worktree = world.worktree()
    world.commit(
        checkout=worktree, files={GITIGNORE: STEERING_IGNORED_BYTES}, message="the branch ignores its steering"
    )
    assert world.ignored(checkout=worktree, relative=STEERING_STANDARDS), f"{worktree} does not ignore the steering"
    return call_for(world=world, worktree=worktree, named=relative_forms(relative=STEERING_STANDARDS))


def destination_the_worktree_tracks(*, world: KiroStepWorld) -> StepCall:
    """R7: the worktree's own commit tracks `.kiro/steering/coding-standards.md`, which the main checkout holds hidden
    and untracked."""
    worktree = world.worktree()
    world.commit(checkout=worktree, files={STEERING_STANDARDS: TRACKED_STEERING_BYTES}, message="the branch's steering")
    assert STEERING_STANDARDS in world.tracked(checkout=worktree), f"{worktree} does not track {STEERING_STANDARDS}"
    return call_for(world=world, worktree=worktree, named=relative_forms(relative=STEERING_STANDARDS))


def destination_already_present(*, world: KiroStepWorld) -> StepCall:
    """R8, anything there: the worktree already holds an untracked `.kiro/hooks-bin/CONTRACT_VERSION`."""
    worktree = world.worktree()
    write_bytes(path=worktree / KIRO_CONTRACT, data=PRESENT_BYTES)
    return call_for(world=world, worktree=worktree, named=relative_forms(relative=KIRO_CONTRACT))


def parent_that_is_a_file(*, world: KiroStepWorld) -> StepCall:
    """R8, no directory: the worktree holds a file `.kiro/steering`, the nearest existing parent of each steering
    destination."""
    worktree = world.worktree()
    write_bytes(path=worktree / KIRO_STEERING_DIR, data=PRESENT_BYTES)
    return call_for(world=world, worktree=worktree, named=relative_forms(relative=KIRO_STEERING_DIR))


def kiro_link_out_of_the_worktree(*, world: KiroStepWorld) -> StepCall:
    """R8, not its own path: the worktree's `.kiro` a directory link to an empty directory beside the main checkout,
    so the nearest existing parent of each `.kiro/` destination, resolved, does not lie under the resolved worktree."""
    worktree = world.worktree()
    outside = world.base / OUTSIDE_KIRO_DIR_NAME
    outside.mkdir()
    link = worktree / KIRO_DIR
    kind = make_directory_link(link=link, target=outside)
    assert is_link(path=link), f"the fixture's {kind} {link} is not a link"
    return call_for(world=world, worktree=worktree, named=relative_forms(relative=KIRO_DISPATCHER))


def scripts_entry_re_included(*, world: KiroStepWorld) -> StepCall:
    """R8, not ignored: the worktree's own commit tracks a `.gitignore` whose `!/scripts/install_mode.py` re-includes
    that hidden `scripts/` file entry, so `git check-ignore` in the worktree does not report it."""
    worktree = world.worktree()
    world.commit(checkout=worktree, files={GITIGNORE: RE_INCLUDED_BYTES}, message="the branch re-includes a script")
    assert not world.ignored(checkout=worktree, relative=MODE_SCRIPT), f"{worktree} still ignores {MODE_SCRIPT}"
    return call_for(world=world, worktree=worktree, named=relative_forms(relative=MODE_SCRIPT))


class CallArrangement(Protocol):
    """What a KU4 case arranges in the world, and the call it makes."""

    def __call__(self, *, world: KiroStepWorld) -> StepCall: ...


#: Each KU4 case: the refusal cases of `test_install_mode_worktree.py` but the dispatcher's (KU3) and R9's (the local
#: settings file, which the Kiro form never reads), on the Kiro roots, and its id.
KIRO_REFUSALS: Tuple[Tuple[CallArrangement, str], ...] = (
    (linked_worktree_as_working_directory, "r1-a-linked-worktree-as-the-working-directory"),
    (committed_install, "r2-a-committed-install"),
    (no_install_state, "r2-no-install"),
    (directory_that_is_no_worktree, "r3-a-directory-that-is-no-worktree"),
    (main_checkout_as_the_path, "r3-the-main-checkout"),
    (dot_dot_exclude_line, "r5-a-dot-dot-exclude-line"),
    (steering_link_to_the_credentials, "r5-a-steering-link-to-the-credentials"),
    (steering_link_out_of_the_checkout, "r5-a-steering-link-out-of-the-main-checkout"),
    (steering_under_no_hidden_entry, "r6-steering-under-no-hidden-entry"),
    (destination_the_worktree_tracks, "r7-a-destination-the-worktree-tracks"),
    (destination_already_present, "r8-a-destination-already-present"),
    (parent_that_is_a_file, "r8-a-parent-that-is-a-file"),
    (kiro_link_out_of_the_worktree, "r8-a-kiro-link-out-of-the-worktree"),
    (scripts_entry_re_included, "r8-a-scripts-entry-a-tracked-gitignore-re-includes"),
)


@pytest.mark.parametrize(
    argnames="arrange", argvalues=[arrange for arrange, _ in KIRO_REFUSALS], ids=[label for _, label in KIRO_REFUSALS]
)
def test_a_kiro_refusal_names_its_path_and_writes_nothing(
    arrange: CallArrangement, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """KU4 (AC-1.2), design C1 ("R1 to R3 are judged as today, whatever the client"; "R5 to R8 apply to the Kiro roots
    unchanged"): the Kiro form refuses, exiting 1 with every reason on its own `worktree-install:` line, one naming
    the case's path, and writing nothing, where R1 the working directory is a linked worktree; R2 the install state is
    `committed` or `not-installed`; R3 `--path` is a directory that is no worktree, or the main checkout; R5 a carried
    source holds a `..` part, or is a link inside `.kiro/steering/` to the main checkout's `credentials/` or out of
    the main checkout; R6 a steering file lies under no hidden entry; R7 the worktree tracks a destination; R8 a
    destination already exists, its nearest existing parent is a file, or is a link out of the worktree, or a tracked
    `.gitignore`'s `!` line re-includes a hidden `scripts/` entry."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    call = arrange(world=world)
    before = world.state()

    outcome = kiro_step(
        module=module, working=call.working, path=call.path, per_worktree=False, monkeypatch=monkeypatch
    )

    assert_status(outcome=outcome, code=EXIT_ERROR, module=module)
    problems = refusal_problems(outcome=outcome, world=world, before=before, named=call.named)
    assert problems == [], f"{problems}: {outcome}; the path {call.named}"


# --- KU5: a failed write (AC-1.2) -----------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="failure", argvalues=(FAILURE_RAISES, FAILURE_OTHER_BYTES))
def test_a_failed_kiro_write_undoes_every_write(failure: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """KU5 (AC-1.2), issue #178 design D5 run unchanged for the Kiro form: with `framework_settings.write_atomically`
    replaced on the module the script imported, so that at `.kiro/FRAMEWORK_COMMIT`, the last planned file, it raises
    `SettingsError` (or, in the second example, writes other bytes there, so the read-back fails), the Kiro form exits
    1 having reached that file once after other writes, prints nothing, names that path (and the settings error it
    raised), ends with `worktree-install: nothing placed remains in <worktree>`, and leaves the worktree's listing of
    files and directories as it was before the step."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_MAIN, NAME_FRAMEWORK_SETTINGS))
    settings = getattr(module, NAME_FRAMEWORK_SETTINGS)
    require(module=settings, names=(NAME_WRITE_ATOMICALLY, NAME_SETTINGS_ERROR))
    write_atomically = getattr(settings, NAME_WRITE_ATOMICALLY)
    settings_error = getattr(settings, NAME_SETTINGS_ERROR)
    world = make_world(base=tmp_path)
    worktree = world.worktree()
    failing = (worktree / FAILING_RELATIVE).resolve()
    earlier: List[Path] = []
    reached: List[Path] = []

    def failing_write_atomically(*, path: Path, data: bytes, name: str) -> None:
        written = Path(path).resolve()
        if written != failing:
            if not reached:
                earlier.append(written)
            write_atomically(path=path, data=data, name=name)
            return
        reached.append(written)
        if failure == FAILURE_RAISES:
            raise settings_error(message=f"{name}: {WRITE_FAILURE_DETAIL}")
        write_atomically(path=path, data=data + OTHER_BYTES, name=name)

    monkeypatch.setattr(target=settings, name=NAME_WRITE_ATOMICALLY, value=failing_write_atomically)
    before = tree_state(root=worktree, skipped=GIT_SKIPPED)

    outcome = kiro_step(
        module=module,
        working=world.main,
        path=world.relative(path=worktree),
        per_worktree=False,
        monkeypatch=monkeypatch,
    )

    assert_status(outcome=outcome, code=EXIT_ERROR, module=module)
    logged = outcome.logged
    remains = [line for line in logged if line.startswith(NOTHING_REMAINS)]
    changed = changed_entries(before=before, after=tree_state(root=worktree, skipped=GIT_SKIPPED))
    failing_forms = relative_forms(relative=FAILING_RELATIVE)
    problems = failed_checks(
        checks=(
            ("the failing file reached once", reached == [failing]),
            ("another planned file written before it", earlier != []),
            ("nothing on standard output", outcome.out == NO_OUTPUT),
            ("a line names the failing path", any(names_one_of(text=line, forms=failing_forms) for line in logged)),
            (
                "a line names the settings error",
                failure != FAILURE_RAISES or any(WRITE_FAILURE_DETAIL in line for line in logged),
            ),
            (
                "the last line says nothing placed remains in the worktree",
                remains != []
                and logged[-1] == remains[-1]
                and names_one_of(text=remains[-1], forms=relative_forms(relative=world.relative(path=worktree))),
            ),
            ("the worktree's listing as before the step", changed == []),
        )
    )
    assert problems == [], f"{problems}: {outcome}; written before it {earlier}; changed {changed}"


# --- KU6: no `.claude/` path, and nothing outside the worktree (AC-1.3) ---------------------------------------------


@pytest.mark.parametrize(argnames="per_worktree", argvalues=BRANCHES, ids=BRANCH_IDS)
def test_the_kiro_form_needs_no_claude_path_and_writes_only_the_worktree(
    per_worktree: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """KU6 (AC-1.3): with the constant false and true (Windows' branch, where the Claude form writes the worktree's
    local settings file), the Kiro form exits 0 on a main checkout that holds no `.claude/`; every entry under the base
    outside the worktree and every entry of the git common directory but its `index` files is unchanged, `__pycache__`
    excepted; and the worktree holds no `.claude/` and no `settings.local.json` anywhere."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    worktree = world.worktree()
    assert not holds(path=world.main / CLAUDE_DIR), f"the fixture's main checkout holds a {CLAUDE_DIR}"
    before = world.state()

    outcome = kiro_step(
        module=module,
        working=world.main,
        path=world.relative(path=worktree),
        per_worktree=per_worktree,
        monkeypatch=monkeypatch,
    )

    assert_status(outcome=outcome, code=EXIT_OK, module=module)
    after = world.state()
    inside = worktree.relative_to(world.base).as_posix()
    changed = [
        key
        for key in changed_entries(before=before.files, after=after.files)
        if not is_within(relative=key, directory=inside) and not has_pycache_part(relative=key)
    ]
    changed_common = [
        key for key in changed_entries(before=before.common, after=after.common) if not has_pycache_part(relative=key)
    ]
    settings_files = [
        key for key in tree_state(root=worktree, skipped=GIT_SKIPPED) if PurePosixPath(key).name == LOCAL_SETTINGS_NAME
    ]
    problems = failed_checks(
        checks=(
            ("the step placed files", placed_lines(out=outcome.out) != []),
            (f"no {CLAUDE_DIR} in the main checkout", not holds(path=world.main / CLAUDE_DIR)),
            (f"no {CLAUDE_DIR} in the worktree", not holds(path=worktree / CLAUDE_DIR)),
            (f"nothing changed under the base outside the worktree (changed {changed})", changed == []),
            (f"nothing changed in the git common directory (changed {changed_common})", changed_common == []),
            (f"no {LOCAL_SETTINGS_NAME} in the worktree ({settings_files})", settings_files == []),
        )
    )
    assert problems == [], f"{problems}: {outcome}"


# --- KU7: the client option (AC-1.5, UB-3) --------------------------------------------------------------------------


class Judge(Protocol):
    """What a KU7 case checks once its exit status and its names held: the names of the checks that fail."""

    def __call__(self, *, world: KiroStepWorld, worktree: Path, before: WorldState, outcome: Outcome) -> List[str]: ...


def refused_naming_the_claude_dispatcher(
    *, world: KiroStepWorld, worktree: Path, before: WorldState, outcome: Outcome
) -> List[str]:
    """The Claude form's R4 on the Kiro world (UB-3): refused as issue #178 ships it, one reason naming
    `.claude/hooks/hooks.py`, nothing written."""
    return refusal_problems(
        outcome=outcome, world=world, before=before, named=relative_forms(relative=CLAUDE_DISPATCHER)
    )


def placed_the_kiro_install(*, world: KiroStepWorld, worktree: Path, before: WorldState, outcome: Outcome) -> List[str]:
    """The Kiro form's success: the standard plan's placed lines, then installed, and the carried files' bytes."""
    placed = world.untracked_files(checkout=worktree)
    return failed_checks(
        checks=(
            (
                "a placed line per path of the standard plan, in order, then installed",
                outcome.out == step_output(placed=STANDARD_PLAN, worktree=worktree),
            ),
            (
                f"the worktree's untracked files are the carried set with its bytes ({sorted(placed)})",
                placed == world.wanted(),
            ),
        )
    )


def a_usage_error_naming_the_option(
    *, world: KiroStepWorld, worktree: Path, before: WorldState, outcome: Outcome
) -> List[str]:
    """argparse's refusal of a value that is no client: `--client` named on standard error, nothing printed on
    standard output, nothing logged, nothing written."""
    after = world.state()
    changed = changed_entries(before=before.files, after=after.files)
    changed_common = changed_entries(before=before.common, after=after.common)
    return failed_checks(
        checks=(
            ("nothing on standard output", outcome.out == NO_OUTPUT),
            ("nothing logged", outcome.logged == ()),
            (f"standard error names {OPTION_CLIENT}", OPTION_CLIENT in outcome.err),
            (f"nothing written under the base (changed {changed})", changed == []),
            (f"nothing written in the git common directory (changed {changed_common})", changed_common == []),
        )
    )


@dataclass(frozen=True)
class ClientCase:
    """One KU7 case: the `--client` value given (None: no `--client`), the exit status, the names asserted after it
    (none for a case that holds before task 1.3), and what is judged then."""

    client: Optional[str]
    code: int
    names: Tuple[str, ...]
    judge: Judge


#: KU7's cases, one per `--client` value, and their ids.
CLIENT_CASES: Tuple[Tuple[ClientCase, str], ...] = (
    (ClientCase(client=None, code=EXIT_ERROR, names=NO_NAMES, judge=refused_naming_the_claude_dispatcher), "none"),
    (
        ClientCase(client=CLIENT_CLAUDE, code=EXIT_ERROR, names=KIRO_NAMES, judge=refused_naming_the_claude_dispatcher),
        CLIENT_CLAUDE,
    ),
    (ClientCase(client=CLIENT_KIRO, code=EXIT_OK, names=KIRO_NAMES, judge=placed_the_kiro_install), CLIENT_KIRO),
    (
        ClientCase(client=CLIENT_OTHER, code=EXIT_USAGE, names=NO_NAMES, judge=a_usage_error_naming_the_option),
        CLIENT_OTHER,
    ),
)


@pytest.mark.parametrize(
    argnames="case", argvalues=[case for case, _ in CLIENT_CASES], ids=[label for _, label in CLIENT_CASES]
)
def test_the_client_option_takes_claude_by_default_or_kiro(
    case: ClientCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """KU7 (AC-1.5, UB-3): on the Kiro world, with the constant true (where the Claude form also needs the local
    settings file), `worktree-install` with no `--client` and with `--client claude` is each refused as the Claude
    form, naming `.claude/hooks/hooks.py`; `--client kiro` succeeds with the Kiro plan; `--client other` exits 2,
    argparse's usage status, naming `--client`. The none and `other` cases require only `main`, so they hold before
    task 1.3 as after it; the `claude` and `kiro` cases are red on argparse's usage status until `--client` exists."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    worktree = world.worktree()
    before = world.state()

    outcome = run_step(
        module=module,
        working=world.main,
        argv=step_argv(path=world.relative(path=worktree), client=case.client),
        per_worktree=True,
        monkeypatch=monkeypatch,
    )

    assert_status(outcome=outcome, code=case.code, module=module, names=case.names)
    problems = case.judge(world=world, worktree=worktree, before=before, outcome=outcome)
    assert problems == [], f"{problems}: {outcome}"
