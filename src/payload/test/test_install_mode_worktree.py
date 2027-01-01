"""Tests for ``worktree-install --path WORKTREE`` of scripts/install_mode.py (issue #178, design D1 to D5): the unit
rows U1 to U8 of design § Testing Strategy "Unit", for AC-1.2, AC-2.2, AC-2.3, AC-2.5, AC-3.3, AC-4.1, AC-6.1, AC-6.2,
AC-6.3, AC-6.4, UB-1 and UB-3, with the oracles of design § Correctness Properties P-1.2, P-2.2, P-2.3, P-2.5, P-3.2,
P-4.1, P-6.1, P-6.2 and P-8.1.

Loading: every row loads ``src/payload/scripts/install_mode.py`` by path inside the test function, under a name of its
own (``install_mode_worktree_under_test_<n>``) that ``sys.modules`` holds until the row's ``monkeypatch`` is undone, as
``test_install_mode.py`` ``load_by_path`` does; that function, ``require`` and ``run_main`` are copied here, never
imported by module name, and so are ``test_install_mode_companion.py`` ``make_directory_link``, ``tree_state`` and
``failed_checks``. A name this change adds is read only after ``require`` asserts it (U4's ``local_settings_bytes``).
Design D4's ``LOCAL_SETTINGS_PER_WORKTREE`` is set on the loaded module by ``monkeypatch`` for the branch each row runs,
whatever the host's OS, with ``raising=False``; each ``worktree-install`` row asserts its exit status first and then
that the module declares the constant (``assert_status``), so before task 1.3 every such row is red on argparse's usage
status, 2.

Seams: ``main(argv=...)`` runs one command in-process from the working directory, the main checkout's top (design D1);
its standard output and standard error are captured with ``contextlib.redirect_stdout`` and ``redirect_stderr``, and
what it logs on the ``install_mode`` logger at ERROR, one reason per record, is collected by a handler of this module.
U6 replaces ``write_atomically`` on ``module.framework_settings``, the module the script imported, as
``test_install_mode_companion.py`` replaces it for its read-back row: at one planned file it raises
``framework_settings.SettingsError``, or writes other bytes than it was given, and every other file it writes as given.

The failure paths of P-4.1 (AC-4.1) each run for real where the OS or git allows it and through one seam otherwise,
the seam installed for the step's run only: ``test_a_failed_reader_names_its_path_and_its_error`` takes the working
directory in no repository (``GIT_CEILING_DIRECTORIES`` set by ``monkeypatch.setenv`` to its parent, as
``test_install_mode.py`` sets it), the local settings file under no hidden entry, an exclude file that is a directory,
a worktree index overwritten with bytes that are no index, a carried directory whose ``Path.iterdir`` (replaced for
that directory alone) raises ``PermissionError``, and a ``git worktree list`` or ``git check-ignore`` that ``run_git``,
replaced on the loaded module, runs and then reports failed. The read-back row makes, through U6's replaced
``write_atomically``, a directory where the last planned file goes, so the read-back, the deletion of that path and
the deletion of the planned directories above it fail for real; the first-write row fails the first planned write,
before any planned directory exists. ``ignore_problems``, which only ``companion bind`` runs, is called directly over a
directory in no repository.

The world (``StepWorld``): under the row's base, the main checkout ``target`` (``git init -b main``), whose one commit
tracks ``README.md`` and ``scripts/tool.py``; its mode record ``no-commit`` and its exclude file holding Rule 8's
anchored lines, both written by the fixture; and, hidden and untracked, the install: the dispatcher and three more files
under ``.claude/hooks/``, two under ``.claude/rules/``, the two ``scripts/`` files an exclude line names, a
``__pycache__`` file under each, the local settings file (a ``hooks`` registration, ``permissions`` and an ``env`` whose
``TMPDIR``, ``TEMP`` and ``TMP`` name the main checkout's ``tmp/os-temp``), and what is never carried: ``credentials/``,
``.claude/agent-state/``, ``.claude/specs/``, a file under ``.claude/worktrees/``, ``.claude/docs/``,
``.claude/agents/``, the marker, ``CLAUDE.local.md`` and ``config/framework.json``. A linked worktree is ``git worktree
add --detach`` of the main checkout at ``.claude/worktrees/issue-<n>``, the flows' place, named to the step as the flows
name it (``--path .claude/worktrees/issue-<n>``). U3 and U7 bind the clone with ``framework_settings.write_root_record``
(loaded by path, unregistered) to a companion checkout beside it. The U1 property takes a module-scoped world and,
before each example, removes the previous example's worktree, makes its drawn hidden install in the main checkout and
adds a fresh worktree (the ``PropertyClone`` pattern); U4's property is a ``@given`` function inside the row.

Git: every fixture call runs ``-C`` its repository with the identity options of ``test_install_mode_companion.py``
(hooks off through an empty directory, a fixed user, no signing, no line-end conversion, ``main``) and an empty
``core.excludesFile``, so no global ignore list decides; bounded, its environment without any ``GIT_`` variable.

The expected values are this module's literals and its oracles: the carried set in plan order (``carried_paths``, which
walks the fixture's own layout as design D3's ``found_set`` walks ``carried_roots``), and the rewritten settings object
(``rewritten_settings``, design D4). A refusal (design § Error handling R1 to R9) exits 1, prints nothing on standard
output, logs only lines that start with ``worktree-install:``, one of which names the case's path, and changes nothing:
every entry under the base outside a ``.git`` (a file's bytes, a directory, a link not followed) and the clone's git
common directory but its ``index`` files.

Run: ``python scripts/run_tests.py src/payload/test/test_install_mode_worktree.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import contextlib
import errno
import functools
import importlib.util
import io
import itertools
import json
import logging
import os
import re
import shutil
import stat
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePath, PurePosixPath
from types import ModuleType
from typing import (
    Any,
    Callable,
    Dict,
    FrozenSet,
    Iterable,
    Iterator,
    List,
    Mapping,
    Optional,
    Protocol,
    Sequence,
    Set,
    Tuple,
)

import hypothesis
import pytest
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SCRIPTS_DIR = ROOT / "scripts"
SCRIPT = SOURCE_SCRIPTS_DIR / "install_mode.py"
SETTINGS_SCRIPT = SOURCE_SCRIPTS_DIR / "framework_settings.py"
MISSING_FILE = "{path} is not a file"
LOADED_NAME_PREFIX = "install_mode_worktree_under_test_"
SETTINGS_NAME_PREFIX = "framework_settings_worktree_under_test_"
_LOAD_COUNT = itertools.count()

# --- Bounds, encodings and the children -----------------------------------------------------------------------------
CHILD_TIMEOUT_SECONDS = 120
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
CRLF = "\r\n"
LINE_FEED_BYTE = b"\n"
NUL = "\0"
NO_OUTPUT = ""
NO_BYTES = b""
JSON_INDENT = 2
COMMAND_FLAG = "-c"
DIRECTORY_FLAG = "-C"
GIT_VARIABLE_PREFIX = "GIT_"
#: The module's example bound, as `test_install_mode.py` bounds its properties.
PROPERTY_EXAMPLES = 25
TEXT_MAX_SIZE = 8
BYTES_MAX_SIZE = 24
MEMBERS_MAX_SIZE = 4
COLLECTION_MAX_SIZE = 3
JSON_MAX_LEAVES = 8
INTEGER_BOUND = 1000

# --- The script's exit statuses (design § Data and records) ---------------------------------------------------------
EXIT_OK = 0
EXIT_ERROR = 1

# --- The names this module reads or sets on the loaded script -------------------------------------------------------
NAME_MAIN = "main"
#: Design D4: the module constant the rows set, by `monkeypatch`, to run either branch on any OS.
NAME_PER_WORKTREE = "LOCAL_SETTINGS_PER_WORKTREE"
#: Design D4: `local_settings_bytes(*, data, worktree, name)`, read only after `require`.
NAME_LOCAL_SETTINGS_BYTES = "local_settings_bytes"
NAME_FRAMEWORK_SETTINGS = "framework_settings"
#: The writer `install_mode._write` calls for every file (design D5).
NAME_WRITE_ATOMICALLY = "write_atomically"
NAME_SETTINGS_ERROR = "SettingsError"
NAME_WRITE_ROOT_RECORD = "write_root_record"
#: The logger `main` logs each reason on, one record per reason.
SCRIPT_LOGGER_NAME = "install_mode"

# --- The command line (design D1) -----------------------------------------------------------------------------------
CMD_WORKTREE_INSTALL = "worktree-install"
OPTION_PATH = "--path"
WORD_PLACED = "placed"
WORD_INSTALLED = "installed"
PLACED_PREFIX = f"{WORD_PLACED} "
#: Design § Error handling: every refusal line starts with this.
REFUSAL_PREFIX = f"{CMD_WORKTREE_INSTALL}:"
#: Design § Error handling: the line after a failed write or read-back whose writes `_undo` all deleted.
NOTHING_REMAINS = f"{CMD_WORKTREE_INSTALL}: nothing placed remains in "
MODE_NO_COMMIT = "no-commit"
MODE_COMMITTED = "committed"
STATE_NOT_INSTALLED = "not-installed"
#: Each row's branch of design D4's constant, and its id.
BRANCHES: Tuple[bool, ...] = (False, True)
BRANCH_IDS: Tuple[str, ...] = ("settings-read-from-the-main-checkout", "settings-kept-with-the-worktree")

# --- The clone's records (design § Data and records, UB-3) ----------------------------------------------------------
MODE_RECORD_FILENAME = "framework-install-mode.json"
ROOT_RECORD_FILENAME = "framework-root.json"
CHAIN_RECORD_FILENAME = "framework-hooks-chain.json"
FRAMEWORK_HOOKS_DIR_NAME = "framework-hooks"
FRAMEWORK_HOOK_RELATIVE = f"{FRAMEWORK_HOOKS_DIR_NAME}/pre-push"
INFO_DIR_NAME = "info"
EXCLUDE_FILENAME = "exclude"
EXCLUDE_RELATIVE = f"{INFO_DIR_NAME}/{EXCLUDE_FILENAME}"
INDEX_FILENAME = "index"
GIT_DIR_NAME = ".git"
FIELD_MODE = "mode"
HOOKS_PATH_KEY = "core.hooksPath"
RECORD_NAMES: Tuple[str, ...] = (MODE_RECORD_FILENAME, EXCLUDE_RELATIVE, ROOT_RECORD_FILENAME, CHAIN_RECORD_FILENAME)
FRAMEWORK_HOOK_BYTES = b"#!/bin/sh\n# the clone's framework pre-push hook\nexit 0\n"
CHAIN_RECORD_BYTES = b'{\n  "chained": "the hook this clone had before"\n}\n'
GIT_SKIPPED: FrozenSet[str] = frozenset({GIT_DIR_NAME})
INDEX_SKIPPED: FrozenSet[str] = frozenset({INDEX_FILENAME})
NOTHING_SKIPPED: FrozenSet[str] = frozenset()
#: `tree_state`'s value of a link, which it never follows; a directory's value is None.
LINK_MARK = b"\0a link, not followed\0"

# --- The paths of the main checkout, relative to its top ------------------------------------------------------------
CLAUDE_DIR = ".claude"
HOOKS_DIR = f"{CLAUDE_DIR}/hooks"
RULES_DIR = f"{CLAUDE_DIR}/rules"
WORKTREES_DIR = f"{CLAUDE_DIR}/worktrees"
SCRIPTS_RELATIVE = "scripts"
PYCACHE_DIR_NAME = "__pycache__"
PATH_SEPARATOR = "/"
ENTRY_ANCHOR = "/"
README = "README.md"
PROJECT_SCRIPT = f"{SCRIPTS_RELATIVE}/tool.py"
DISPATCHER = f"{HOOKS_DIR}/hooks.py"
HOOK_LIBRARY = f"{HOOKS_DIR}/hooklib.py"
CONTRACT = f"{HOOKS_DIR}/CONTRACT_VERSION"
HOOKS_CONFIG = f"{HOOKS_DIR}/hooks.config.json"
GATE_FILE = f"{HOOKS_DIR}/gates/gate_claim.py"
HOOK_BYTECODE = f"{HOOKS_DIR}/{PYCACHE_DIR_NAME}/hooks.cpython-39.pyc"
GATE_BYTECODE = f"{HOOKS_DIR}/gates/{PYCACHE_DIR_NAME}/gate_claim.cpython-39.pyc"
RULE_STANDARDS = f"{RULES_DIR}/coding-standards.md"
RULE_GUESSING = f"{RULES_DIR}/no-guessing.md"
RULE_TOPIC = f"{RULES_DIR}/topics/testing.md"
MODE_SCRIPT = f"{SCRIPTS_RELATIVE}/install_mode.py"
SETTINGS_SCRIPT_RELATIVE = f"{SCRIPTS_RELATIVE}/framework_settings.py"
RUN_TESTS_SCRIPT = f"{SCRIPTS_RELATIVE}/run_tests.py"
PACKAGE_DIR = f"{SCRIPTS_RELATIVE}/github_api"
PACKAGE_INIT = f"{PACKAGE_DIR}/__init__.py"
PACKAGE_COMMAND = f"{PACKAGE_DIR}/commands/create_issue.py"
LOCAL_HELPER = f"{SCRIPTS_RELATIVE}/local_helper.py"
SCRIPT_BYTECODE = f"{SCRIPTS_RELATIVE}/{PYCACHE_DIR_NAME}/install_mode.cpython-39.pyc"
PACKAGE_BYTECODE = f"{PACKAGE_DIR}/{PYCACHE_DIR_NAME}/__init__.cpython-39.pyc"
LOCAL_SETTINGS = f"{CLAUDE_DIR}/settings.local.json"
CREDENTIALS_DIR = "credentials"
CREDENTIAL = f"{CREDENTIALS_DIR}/github-pat.txt"
AGENT_STATE_FILE = f"{CLAUDE_DIR}/agent-state/spec-conductor/resume_state.md"
SPEC_FILE = f"{CLAUDE_DIR}/specs/feature-a/requirements.md"
WORKTREES_NOTE = f"{WORKTREES_DIR}/notes-beside-the-worktrees.md"
DOCS_FILE = f"{CLAUDE_DIR}/docs/run-identity.md"
AGENT_FILE = f"{CLAUDE_DIR}/agents/spec-author.md"
MARKER = f"{CLAUDE_DIR}/FRAMEWORK_COMMIT"
LOCAL_INSTRUCTIONS = "CLAUDE.local.md"
PROJECT_SETTINGS = "config/framework.json"
GITIGNORE = ".gitignore"

# --- The exclude file (Rule 8's anchored lines) ---------------------------------------------------------------------
CLAUDE_LINE = f"{ENTRY_ANCHOR}{CLAUDE_DIR}"
HOOKS_ONLY_LINE = f"{ENTRY_ANCHOR}{HOOKS_DIR}"
#: The hidden `scripts/` entries of the world's exclude file, in its order.
SCRIPT_ENTRIES: Tuple[str, ...] = (MODE_SCRIPT, SETTINGS_SCRIPT_RELATIVE)
OTHER_EXCLUDE_LINES: Tuple[str, ...] = (
    f"{ENTRY_ANCHOR}{LOCAL_INSTRUCTIONS}",
    f"{ENTRY_ANCHOR}{CREDENTIALS_DIR}",
    f"{ENTRY_ANCHOR}{PROJECT_SETTINGS}",
    "/tmp",
    f"{PYCACHE_DIR_NAME}/",
)
#: Design U5's R5 `..` example: an exclude line over the main checkout's `credentials/`, under `scripts/` by its text.
DOT_DOT_PATH = f"{SCRIPTS_RELATIVE}/../{CREDENTIALS_DIR}"
DOT_DOT_LINE = f"{ENTRY_ANCHOR}{DOT_DOT_PATH}"

# --- The local settings file (design D4) ----------------------------------------------------------------------------
FIELD_HOOKS = "hooks"
FIELD_PERMISSIONS = "permissions"
FIELD_ENV = "env"
FIELD_PRE_TOOL_USE = "PreToolUse"
FIELD_MATCHER = "matcher"
FIELD_TYPE = "type"
FIELD_COMMAND = "command"
FIELD_DENY = "deny"
HOOK_TYPE_COMMAND = "command"
REGISTERED_COMMAND = "python -I -X utf8 -c <the launcher> PreToolUse --no-commit"
DENIED_READ = "Read(./credentials/**)"
TEMP_VARIABLES: Tuple[str, ...] = ("TMPDIR", "TEMP", "TMP")
KEPT_VARIABLE = "PYTHONUTF8"
KEPT_VALUE = "1"
SCRATCH_DIR_NAME = "tmp"
OS_TEMP_DIR_NAME = "os-temp"
#: The environment names U4's property draws an `env` object's members from, beside any text.
ENV_NAME_POOL: Tuple[str, ...] = (*TEMP_VARIABLES, KEPT_VARIABLE, "PATH", "TMPDIR_KEPT")
#: The member names U4's property draws every other object's members from, beside any text.
KNOWN_MEMBER_NAMES: Tuple[str, ...] = (FIELD_ENV, *TEMP_VARIABLES, FIELD_HOOKS, FIELD_PERMISSIONS, "PATH")
ENV_ABSENT = "absent"
ENV_OBJECT = "object"
ENV_OTHER = "other"
ENV_KINDS: Tuple[str, ...] = (ENV_ABSENT, ENV_OBJECT, ENV_OTHER)
INDENTS: Tuple[Optional[int], ...] = (None, JSON_INDENT)
LINE_ENDS: Tuple[str, ...] = (LINE_FEED, CRLF)
#: U4's property: the worktree `local_settings_bytes` is given, a child of the row's resolved temporary directory.
PROPERTY_WORKTREE_DIR_NAME = "issue-7"
PLAIN_SETTINGS_BYTES = b'{\n  "permissions": {}\n}\n'

# --- The directories of one world -----------------------------------------------------------------------------------
HOOKS_DIR_NAME = "no-hooks"
NO_EXCLUDES_FILENAME = "no-excludes"
TARGET_DIR_NAME = "target"
COMPANION_DIR_NAME = "target-companion"
WORLD_DIR_NAME = "world"
PROPERTY_BASE_NAME = "worktree-install-property"
WORKTREE_PREFIX = "issue-"
PLAIN_DIR_NAME = "not-a-worktree"
NOTE_FILENAME = "note.md"
OUTSIDE_HOOKS_DIR_NAME = "outside-hooks"
OUTSIDE_CLAUDE_DIR_NAME = "outside-claude"
OUTSIDE_FILENAME = "helper.py"
RULES_LINK = f"{RULES_DIR}/linked-credentials"
HOOKS_LINK = f"{HOOKS_DIR}/outside-link"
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
#: The files the step carries from the world's main checkout (design D3), some bytes with a carriage return.
STANDARD_CARRIED: Mapping[str, bytes] = {
    DISPATCHER: b"# the dispatcher of the hidden install\n",
    HOOK_LIBRARY: b"# the hook library\n",
    CONTRACT: b"7\r\n",
    HOOKS_CONFIG: b'{"gates": {}}\n',
    MODE_SCRIPT: b"# the mode script\n",
    SETTINGS_SCRIPT_RELATIVE: b"# the settings accessor\n",
    RULE_STANDARDS: b"# Coding Standards\r\n",
    RULE_GUESSING: b"# Evidence-Based Statements Only\n",
}
STANDARD_BYTECODE: Mapping[str, bytes] = {
    HOOK_BYTECODE: b"\x00\x01 not compiled code",
    SCRIPT_BYTECODE: b"\x00\x02 not compiled code",
}
#: What the main checkout hides and the step never carries (design D3, AC-6.3, AC-6.4).
NEVER_CARRIED: Mapping[str, bytes] = {
    CREDENTIAL: b"not-a-real-token\n",
    AGENT_STATE_FILE: b"Phase: IMPLEMENT\n",
    SPEC_FILE: b"# Requirements of feature-a\n",
    WORKTREES_NOTE: b"# a note beside the worktrees\n",
    DOCS_FILE: b"# the run identity\n",
    AGENT_FILE: b"# an agent of the install\n",
    MARKER: b"0123456789abcdef0123456789abcdef01234567 2026-12-01 v2026.12.01\n",
    LOCAL_INSTRUCTIONS: b"# the root instructions of the install\n",
    PROJECT_SETTINGS: b'{"update": {"mode": "ask"}}\n',
}
NOTE_BYTES = b"# a file of a directory that is no worktree\n"
OUTSIDE_BYTES = b"# a file outside the main checkout\n"
PRESENT_BYTES = b"# what the worktree already holds there\n"
TRACKED_RULE_BYTES = b"# the worktree branch's own coding standards\n"
RULES_IGNORED_BYTES = f"/{RULES_DIR}/\n".encode(encoding=TEXT_ENCODING)
RE_INCLUDED_BYTES = f"!/{MODE_SCRIPT}\n".encode(encoding=TEXT_ENCODING)
NOT_JSON_BYTES = b"{not json\n"
NOT_AN_OBJECT_BYTES = b"[1, 2]\n"
#: U6: the file whose write fails, the last the plan writes with the constant false (design D3's rules root is last),
#: so every other planned file was written before it.
FAILING_RELATIVE = RULE_GUESSING
WRITE_FAILURE_DETAIL = "the test's write refused this file"
OTHER_BYTES = b"bytes the test's write appended\n"
FAILURE_RAISES = "a-write-that-raises"
FAILURE_OTHER_BYTES = "a-write-of-other-bytes"

# --- The failure paths of AC-4.1 (U5's failed readers, U6's read-back and first write) ------------------------------
#: A directory outside every repository: `GIT_CEILING_DIRECTORIES` names its parent, as `test_install_mode.py` sets it.
CEILING_VARIABLE = "GIT_CEILING_DIRECTORIES"
NOT_IN_GIT_DIR_NAME = "a-directory-in-no-repository"
#: The exit status of git's `die()`: for a directory in no repository, and for an index it cannot read.
GIT_FATAL_STATUS = 128
EXITED_FATAL = f"exited {GIT_FATAL_STATUS}"
REV_PARSE_COMMON_DIR = "git rev-parse --git-common-dir"
LS_FILES_WORD = "ls-files"
CHECK_IGNORE_WORD = "check-ignore"
RULES_ONLY_LINE = f"{ENTRY_ANCHOR}{RULES_DIR}"
#: The bytes a worktree's index is overwritten with: no index, so `git ls-files` in that worktree fails.
NOT_AN_INDEX_BYTES = b"not an index\n"
#: The git calls the replaced `run_git` reports failed after running them: `_working_trees`'s and `_unignored`'s.
WORKTREE_LIST_ARGS: Tuple[str, ...] = ("worktree", "list", "--porcelain")
CHECK_IGNORE_ARGS: Tuple[str, ...] = (CHECK_IGNORE_WORD, "--stdin", "-z")
WORKTREE_LIST_TEXT = " ".join(WORKTREE_LIST_ARGS)
REFUSED_GIT_STATUS = 97
EXITED_REFUSED = f"exited {REFUSED_GIT_STATUS}"
REFUSED_GIT_ERROR = "fatal: the test's git refused this call"
#: The words of the reasons (design § Error handling), each on the line that names its path.
NOT_IN_GIT = "is not in git"
NO_HIDDEN_ENTRY = "no hidden entry"
CANNOT_BE_READ = "cannot be read"
CANNOT_BE_LISTED = "cannot be listed"
CANNOT_BE_JUDGED = "cannot be judged"
COULD_NOT_BE_DELETED = "could not be deleted"
#: The verb the shared readers name by default (`install_mode.BIND_COMMAND`), which no `worktree-install` reason holds.
BIND_VERB = "companion bind"
BIND_PREFIX = f"{BIND_VERB}: "
#: Design § Error handling: a line naming a file, or a directory, that `_undo` could not delete, and the OS's words.
UNDO_LEFT_RE = re.compile(
    pattern=rf"{re.escape(pattern=REFUSAL_PREFIX)} (?P<directory>the directory )?(?P<path>.+?) "
    rf"{COULD_NOT_BE_DELETED}: (?P<reason>.+)"
)
NAME_RUN_GIT = "run_git"
NAME_GIT_RUN = "GitRun"
NAME_IGNORE_PROBLEMS = "ignore_problems"
NAME_ITERDIR = "iterdir"

# --- U1's drawn hidden install ---------------------------------------------------------------------------------------
HOOK_EXTRAS: Tuple[str, ...] = (CONTRACT, HOOK_LIBRARY, HOOKS_CONFIG, GATE_FILE)
RULE_FILES: Tuple[str, ...] = (RULE_STANDARDS, RULE_GUESSING, RULE_TOPIC)
SCRIPT_FILES: Tuple[str, ...] = (
    MODE_SCRIPT,
    SETTINGS_SCRIPT_RELATIVE,
    RUN_TESTS_SCRIPT,
    PACKAGE_INIT,
    PACKAGE_COMMAND,
    LOCAL_HELPER,
)
BYTECODE_FILES: Tuple[str, ...] = (HOOK_BYTECODE, GATE_BYTECODE, SCRIPT_BYTECODE, PACKAGE_BYTECODE)
#: What every U1 example's main checkout also holds: the never-carried files and a local settings file.
LAYOUT_FIXED: Mapping[str, bytes] = {**NEVER_CARRIED, LOCAL_SETTINGS: PLAIN_SETTINGS_BYTES}


# --- Values the test computes itself --------------------------------------------------------------------------------


def encoded(*, text: str) -> bytes:
    return text.encode(encoding=TEXT_ENCODING)


def lines_text(*, lines: Sequence[str]) -> str:
    return NO_OUTPUT.join(f"{line}{LINE_FEED}" for line in lines)


def json_bytes(*, document: object) -> bytes:
    """`document` as JSON, indent 2, and a line feed."""
    return encoded(text=json.dumps(obj=document, indent=JSON_INDENT) + LINE_FEED)


def json_order(*, document: object) -> str:
    """`document` as JSON text with its members in their order, so two documents give one text exactly when they hold
    the same members, in the same order, with the same values."""
    return json.dumps(obj=document)


def exclude_lines(*, script_entries: Sequence[str], claude_lines: Sequence[str] = (CLAUDE_LINE,)) -> List[str]:
    """Rule 8's exclude file: `claude_lines`, then each hidden `scripts/` entry in its order, then the other lines."""
    return [*claude_lines, *(f"{ENTRY_ANCHOR}{entry}" for entry in script_entries), *OTHER_EXCLUDE_LINES]


def main_settings(*, main: Path) -> Dict[str, Any]:
    """The main checkout's local settings file: the local registration, `permissions`, and an `env` whose temp
    variables name the main checkout's `tmp/os-temp`, with one other variable."""
    temp = str(main / SCRATCH_DIR_NAME / OS_TEMP_DIR_NAME)
    registration = {
        FIELD_MATCHER: NO_OUTPUT,
        FIELD_HOOKS: [{FIELD_TYPE: HOOK_TYPE_COMMAND, FIELD_COMMAND: REGISTERED_COMMAND}],
    }
    environment: Dict[str, str] = {variable: temp for variable in TEMP_VARIABLES}
    environment[KEPT_VARIABLE] = KEPT_VALUE
    return {
        FIELD_HOOKS: {FIELD_PRE_TOOL_USE: [registration]},
        FIELD_PERMISSIONS: {FIELD_DENY: [DENIED_READ]},
        FIELD_ENV: environment,
    }


def rewritten_settings(*, document: Mapping[str, Any], worktree: Path) -> Dict[str, Any]:
    """Design D4 (P-2.5): `document` with its members in their order; where its `env` member is an object, each of
    `TEMP_VARIABLES` it holds replaced by `str(<worktree> / "tmp" / "os-temp")`, no variable added, every other member
    as it is."""
    temp = str(worktree / SCRATCH_DIR_NAME / OS_TEMP_DIR_NAME)
    rewritten = dict(document)
    environment = rewritten.get(FIELD_ENV)
    if isinstance(environment, dict):
        rewritten[FIELD_ENV] = {name: temp if name in TEMP_VARIABLES else value for name, value in environment.items()}
    return rewritten


def step_argv(*, path: str) -> List[str]:
    """`worktree-install --path WORKTREE` (design D1)."""
    return [CMD_WORKTREE_INSTALL, OPTION_PATH, path]


def step_output(*, placed: Sequence[str], worktree: Path) -> str:
    """Design D1 step 3's standard output: one `placed <relative path>` line per file in plan order, then
    `installed <worktree>`, the worktree resolved, with forward slashes."""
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
    `test_install_mode_companion.py`."""
    return [name for name, holds in checks if not holds]


# --- Design D3's carried set, walked over the fixture's own layout --------------------------------------------------


class LayoutWalk:
    """`CheckoutWalk` over a layout given as its files' `/`-separated paths: a path is found once, a file in the order
    found, a directory's names walked in sorted order, a `__pycache__` never entered."""

    def __init__(self, *, files: Iterable[str]) -> None:
        self.files = frozenset(files)
        self.order: List[str] = []
        self._found: Set[str] = set()

    def add(self, *, relative: str) -> None:
        if relative in self._found or PYCACHE_DIR_NAME in PurePosixPath(relative).parts:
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


def carried_paths(*, files: Iterable[str], tracked: Iterable[str], script_entries: Sequence[str]) -> List[str]:
    """Design D3 in plan order: `found_set` over `carried_roots` — `.claude/hooks`, each hidden `scripts` entry of the
    exclude file in its order, then `.claude/rules` — walked over `files` (`LayoutWalk`), every tracked path dropped."""
    walk = LayoutWalk(files=files)
    for root in (HOOKS_DIR, *script_entries, RULES_DIR):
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


def read_or_absent(*, path: Path) -> Optional[bytes]:
    return path.read_bytes() if path.is_file() else None


def json_or_none(*, path: Path) -> object:
    """The JSON `path` holds as UTF-8; None where it holds no file or no JSON."""
    if not path.is_file():
        return None
    try:
        return json.loads(s=path.read_bytes().decode(encoding=TEXT_ENCODING))
    except (UnicodeDecodeError, ValueError):
        return None


def holds(*, path: Path) -> bool:
    """Whether anything is at `path`, a link (dangling or not) included, by `Path.lstat`."""
    try:
        path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    return True


def is_link(*, path: Path) -> bool:
    """P-6.1's oracle by `lstat`: a symbolic link, or on Windows any reparse point (a junction among them,
    `st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT`); the attribute exists only on Windows, so the check is
    narrowed on `sys.platform`."""
    if path.is_symlink():
        return True
    if sys.platform == "win32":
        return bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    return False


def make_directory_link(*, link: Path, target: Path) -> str:
    """The host's kind of directory link at `link` to `target`, and its kind: a junction on Windows, which needs no
    privilege, and a symlink elsewhere; copied from `test_install_mode_companion.py` `make_directory_link`."""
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
    `test_install_mode_companion.py` `tree_state`."""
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


def links_under(*, roots: Sequence[Path]) -> List[str]:
    """Every link at or under each of `roots` that exists, never followed."""
    found: List[str] = []
    for root in roots:
        if not holds(path=root):
            continue
        if is_link(path=root):
            found.append(root.as_posix())
        elif root.is_dir():
            state = tree_state(root=root, skipped=NOTHING_SKIPPED)
            found.extend(f"{root.as_posix()}/{key}" for key, value in state.items() if value == LINK_MARK)
    return found


def clear_checkout(*, root: Path) -> None:
    """Everything under `root` but its `.git` removed, a link removed and never followed."""
    for entry in [child for child in root.iterdir() if child.name != GIT_DIR_NAME]:
        if entry.is_dir() and not is_link(path=entry):
            shutil.rmtree(path=entry)
        else:
            entry.unlink()


def is_within(*, relative: str, directory: str) -> bool:
    return relative == directory or relative.startswith(f"{directory}{PATH_SEPARATOR}")


# --- Git ------------------------------------------------------------------------------------------------------------


def environment_without_git_variables() -> Dict[str, str]:
    """This process's environment without any `GIT_` variable (a `GIT_DIR` set by a hook that runs the suite would
    otherwise point a fixture's git at that hook's repository)."""
    return {name: value for name, value in os.environ.items() if not name.upper().startswith(GIT_VARIABLE_PREFIX)}


def identity_options(*, hooks: Path, excludes: Path) -> List[str]:
    """The options of `test_install_mode_companion.py` `identity_options` (hooks off, a fixed user, no signing, no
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
    """One U1 example's hidden install in the main checkout: every untracked file with its bytes, and the hidden
    `scripts` entries of the exclude file in their order."""

    files: Tuple[Tuple[str, bytes], ...]
    script_entries: Tuple[str, ...]

    @property
    def contents(self) -> Dict[str, bytes]:
        return dict(self.files)


class StepWorld:
    """One row's clone under its base: the main checkout `target` holding the hidden install of the no-commit mode,
    its linked worktrees under `.claude/worktrees/`, and what a case adds beside it."""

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

    def build(self) -> StepWorld:
        """The main checkout's one commit of `TRACKED_FILES`, its mode record `no-commit`, and its hidden install."""
        self.main.mkdir(parents=True)
        self.git.text(repository=self.main, args=["init", "-q", "-b", TRUNK_BRANCH])
        answer = self.git.text(repository=self.main, args=["rev-parse", "--git-common-dir"])
        self.common = (self.main / answer).resolve()
        self.commit(checkout=self.main, files=TRACKED_FILES, message="the target's own files")
        self.record_mode(mode=MODE_NO_COMMIT)
        settings = json_bytes(document=main_settings(main=self.main))
        hidden = {**STANDARD_CARRIED, **STANDARD_BYTECODE, **NEVER_CARRIED, LOCAL_SETTINGS: settings}
        self.install(files=hidden, script_entries=SCRIPT_ENTRIES)
        return self

    def install(self, *, files: Mapping[str, bytes], script_entries: Sequence[str]) -> None:
        """`files` written under the main checkout, untracked, and Rule 8's exclude file with `script_entries`."""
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
        """A fresh linked worktree at `.claude/worktrees/issue-<n>`, the flows' place, detached at the main checkout's
        commit."""
        path = self.main / WORKTREES_DIR / f"{WORKTREE_PREFIX}{next(self._names)}"
        path.parent.mkdir(parents=True, exist_ok=True)
        self.git.text(repository=self.main, args=["worktree", "add", "--quiet", "--detach", path.as_posix()])
        assert (path / GIT_DIR_NAME).is_file(), f"the fixture's {path} holds no {GIT_DIR_NAME} file: it is no worktree"
        self._worktrees.append(path)
        return path

    def companion(self) -> Path:
        """A git checkout beside the main checkout, which a root record may name."""
        path = self.base / COMPANION_DIR_NAME
        path.mkdir(parents=True)
        self.git.text(repository=path, args=["init", "-q", "-b", TRUNK_BRANCH])
        return path

    def fresh_worktree(self, *, layout: HiddenLayout) -> Path:
        """U1's reset before an example: every worktree of the previous one removed, the main checkout emptied but its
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
        """`path` relative to the main checkout's top, with forward slashes: how the flows name their worktree."""
        return path.relative_to(self.main).as_posix()

    def carried(self, *, per_worktree: bool) -> List[str]:
        """Design D3 and D4's plan order for the main checkout as the world made it: `carried_paths`, then the local
        settings file where the constant holds."""
        paths = carried_paths(
            files=(*self.files, *TRACKED_FILES), tracked=TRACKED_FILES, script_entries=self.script_entries
        )
        return [*paths, LOCAL_SETTINGS] if per_worktree else paths

    def tracked(self, *, checkout: Path) -> FrozenSet[str]:
        listed = self.git.output(repository=checkout, args=["ls-files", "-z"])
        return frozenset(name for name in listed.decode(encoding=TEXT_ENCODING).split(sep=NUL) if name)

    def untracked_files(self, *, checkout: Path) -> Dict[str, Optional[bytes]]:
        """Every file under `checkout` outside its `.git` that it does not track, with its bytes (a link
        `LINK_MARK`)."""
        tracked = self.tracked(checkout=checkout)
        state = tree_state(root=checkout, skipped=GIT_SKIPPED)
        return {relative: data for relative, data in state.items() if data is not None and relative not in tracked}

    def status(self, *, checkout: Path) -> str:
        """P-2.2's `git status --porcelain --untracked-files=all` in `checkout`, with `--no-optional-locks`."""
        args = ["--no-optional-locks", "status", "--porcelain", "--untracked-files=all"]
        return self.git.output(repository=checkout, args=args).decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)

    def ignored(self, *, checkout: Path, relative: str) -> bool:
        """Whether `git check-ignore -q` in `checkout` reports `relative` ignored."""
        return self.git.succeeds(repository=checkout, args=["check-ignore", "-q", "--", relative])

    def state(self) -> WorldState:
        return WorldState(
            files=tree_state(root=self.base, skipped=GIT_SKIPPED),
            common=tree_state(root=self.common, skipped=INDEX_SKIPPED),
        )

    def records(self) -> Dict[str, Optional[bytes]]:
        """UB-3's records: the mode record, the exclude file, the root record and the chain record (None where absent),
        every entry under `framework-hooks/`, and `git config --local --get core.hooksPath`'s answer."""
        state: Dict[str, Optional[bytes]] = {name: read_or_absent(path=self.common / name) for name in RECORD_NAMES}
        framework_hooks = self.common / FRAMEWORK_HOOKS_DIR_NAME
        if framework_hooks.is_dir():
            entries = tree_state(root=framework_hooks, skipped=NOTHING_SKIPPED)
            state.update({f"{FRAMEWORK_HOOKS_DIR_NAME}/{key}": value for key, value in entries.items()})
        asked = self.git.run(repository=self.main, args=["config", "--local", "--get", HOOKS_PATH_KEY])
        state[HOOKS_PATH_KEY] = bytes(asked.stdout) if asked.returncode == GIT_SUCCESS else None
        return state

    def main_install(self) -> Dict[str, Optional[bytes]]:
        """Every entry of the main checkout outside its `.git` and its `.claude/worktrees/`."""
        state = tree_state(root=self.main, skipped=GIT_SKIPPED)
        return {key: value for key, value in state.items() if not is_within(relative=key, directory=WORKTREES_DIR)}


def make_world(*, base: Path) -> StepWorld:
    return StepWorld(base=base).build()


@pytest.fixture(scope="module")
def property_world(tmp_path_factory: pytest.TempPathFactory) -> StepWorld:
    """Module-scoped, so U1's `@given` signature holds no function-scoped fixture."""
    return make_world(base=tmp_path_factory.mktemp(basename=PROPERTY_BASE_NAME))


# --- Loading and running --------------------------------------------------------------------------------------------


def require(*, module: ModuleType, names: Sequence[str]) -> None:
    for name in names:
        assert hasattr(module, name), f"{module.__name__} defines no {name} (issue #178 design D1 to D5)"


def load_by_path(*, location: Path, names: Sequence[str], monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The module at `location`, loaded afresh under a name of its own that `sys.modules` holds until `monkeypatch`
    is undone (`dataclasses._is_type`, Python 3.14, reads a class's module from there), with each of `names`
    asserted; copied from `test_install_mode.py`."""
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


def load_settings() -> ModuleType:
    """`framework_settings.py`, loaded afresh by path and not registered in `sys.modules`, with its
    `write_root_record` asserted."""
    assert SETTINGS_SCRIPT.is_file(), MISSING_FILE.format(path=SETTINGS_SCRIPT)
    spec = importlib.util.spec_from_file_location(
        name=f"{SETTINGS_NAME_PREFIX}{next(_LOAD_COUNT)}", location=SETTINGS_SCRIPT
    )
    assert spec is not None and spec.loader is not None, f"{SETTINGS_SCRIPT} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    spec.loader.exec_module(module=module)
    require(module=module, names=(NAME_WRITE_ROOT_RECORD,))
    return module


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
    `SystemExit` it raises, what it wrote to standard output and standard error, and what it logged at ERROR
    (`test_install_mode_companion.py` `run_main`, the log collected by `ReasonCollector`)."""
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


@dataclass(frozen=True)
class StepRun:
    """One `worktree-install` run, and whether the loaded module declared design D4's constant before the row set it."""

    outcome: Outcome
    declared: bool


def run_step(
    *, module: ModuleType, working: Path, path: str, per_worktree: bool, monkeypatch: pytest.MonkeyPatch
) -> StepRun:
    """`worktree-install --path <path>` from `working`, design D4's `LOCAL_SETTINGS_PER_WORKTREE` set to
    `per_worktree` on the loaded module by `monkeypatch` (`raising=False`, so before task 1.3 the command still runs
    and the row is red on its exit status)."""
    declared = hasattr(module, NAME_PER_WORKTREE)
    monkeypatch.setattr(target=module, name=NAME_PER_WORKTREE, value=per_worktree, raising=False)
    outcome = run_main(module=module, root=working, argv=step_argv(path=path), monkeypatch=monkeypatch)
    return StepRun(outcome=outcome, declared=declared)


def assert_status(*, run: StepRun, code: int) -> None:
    """A `worktree-install` row's first assertion: its exit status (argparse's usage status, 2, before task 1.3), then
    that the module declares design D4's constant the row set."""
    assert run.outcome.code == code, run.outcome
    assert run.declared, f"{SCRIPT.name} declares no {NAME_PER_WORKTREE} (design D4)"


# --- U1: the carried set (P-2.3) ------------------------------------------------------------------------------------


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
def hidden_layouts(draw: st.DrawFn) -> HiddenLayout:
    """A hidden install: the dispatcher and any of `HOOK_EXTRAS`, any of `RULE_FILES`, any of `SCRIPT_FILES`, any of
    `BYTECODE_FILES`, each with drawn bytes, and `LAYOUT_FIXED`; the hidden `scripts` entries drawn among
    `script_entry_candidates` in a drawn order."""
    scripts = chosen(draw=draw, names=SCRIPT_FILES)
    drawn = [DISPATCHER, *chosen(draw=draw, names=HOOK_EXTRAS), *chosen(draw=draw, names=RULE_FILES), *scripts]
    drawn.extend(chosen(draw=draw, names=BYTECODE_FILES))
    candidates = script_entry_candidates(scripts=scripts)
    entries = draw(
        strategy=st.lists(elements=st.sampled_from(elements=candidates), unique=True, max_size=len(candidates))
    )
    contents = {relative: draw(strategy=st.binary(max_size=BYTES_MAX_SIZE)) for relative in drawn}
    return HiddenLayout(files=tuple({**contents, **LAYOUT_FIXED}.items()), script_entries=tuple(entries))


def marked_layout(*, paths: Sequence[str], script_entries: Sequence[str]) -> HiddenLayout:
    """An explicit example: each of `paths` holding bytes that name it, the first of them empty."""
    contents = {relative: encoded(text=f"# {relative}{CRLF}") for relative in paths}
    if paths:
        contents[paths[0]] = NO_BYTES
    return HiddenLayout(files=tuple({**contents, **LAYOUT_FIXED}.items()), script_entries=tuple(script_entries))


#: Every drawable file; `scripts/run_tests.py`, the package directory and `install_mode.py` hidden, so
#: `framework_settings.py` and `local_helper.py` are unhidden `scripts/` files.
LAYOUT_EVERY_KIND = marked_layout(
    paths=(DISPATCHER, *HOOK_EXTRAS, *RULE_FILES, *SCRIPT_FILES, *BYTECODE_FILES),
    script_entries=(RUN_TESTS_SCRIPT, PACKAGE_DIR, MODE_SCRIPT),
)
#: The dispatcher alone, empty, and no `scripts` entry.
LAYOUT_DISPATCHER_ONLY = marked_layout(paths=(DISPATCHER,), script_entries=())
#: One file entry, then the whole `scripts` directory: the file first, then the rest in the walk's order.
LAYOUT_WHOLE_SCRIPTS_AFTER_A_FILE = marked_layout(
    paths=(DISPATCHER, RULE_TOPIC, *SCRIPT_FILES, PACKAGE_BYTECODE),
    script_entries=(LOCAL_HELPER, SCRIPTS_RELATIVE),
)


@hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
@hypothesis.given(layout=hidden_layouts())
@hypothesis.example(layout=LAYOUT_EVERY_KIND)
@hypothesis.example(layout=LAYOUT_DISPATCHER_ONLY)
@hypothesis.example(layout=LAYOUT_WHOLE_SCRIPTS_AFTER_A_FILE)
def test_the_step_carries_every_hidden_file_and_nothing_else(property_world: StepWorld, layout: HiddenLayout) -> None:
    """P-2.3 (AC-2.3, AC-6.3, AC-6.4), design D1 step 3 and D3: for every drawn hidden install, the dispatcher and any
    of the other files under `.claude/hooks/`, `.claude/rules/` and `scripts/`, `__pycache__` files among them, every
    file's bytes drawn, and the hidden `scripts` entries drawn among the directory, its subdirectories and its files
    in a drawn order, `worktree-install --path .claude/worktrees/issue-<n>` with the constant false exits 0, prints a
    `placed <path>` line per carried file in plan order, then `installed <worktree>`, and leaves as the worktree's
    untracked files exactly the main checkout's files under `.claude/hooks/`, `.claude/rules/` and the hidden
    `scripts/` entries, each with its bytes: no `__pycache__` file, no unhidden or tracked `scripts/` file, and none
    of `credentials/`, `.claude/worktrees/`, `.claude/agent-state/`, `.claude/specs/` or the rest the main checkout
    hides."""
    worktree = property_world.fresh_worktree(layout=layout)
    expected = property_world.carried(per_worktree=False)
    wanted: Dict[str, Optional[bytes]] = {relative: property_world.files[relative] for relative in expected}

    with pytest.MonkeyPatch.context() as patch:
        module = load_script(monkeypatch=patch)
        path = property_world.relative(path=worktree)
        run = run_step(module=module, working=property_world.main, path=path, per_worktree=False, monkeypatch=patch)

    assert_status(run=run, code=EXIT_OK)
    assert run.outcome.out == step_output(placed=expected, worktree=worktree), f"{layout}: {run.outcome}"
    placed = property_world.untracked_files(checkout=worktree)
    assert placed == wanted, f"{layout}: the worktree's untracked files {sorted(placed)}, expected {sorted(wanted)}"


# --- U2: the worktree's status (P-2.2) ------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="per_worktree", argvalues=BRANCHES, ids=BRANCH_IDS)
def test_the_worktree_status_is_empty_after_the_step(
    per_worktree: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """P-2.2 (AC-2.2): with the constant false and true, after `worktree-install` exits 0 and has placed the carried
    set (the local settings file among it where the constant holds), `git -C <worktree> status --porcelain
    --untracked-files=all` prints nothing, as it did before the step."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    worktree = world.worktree()
    assert world.status(checkout=worktree) == NO_OUTPUT, "the fixture's worktree is not clean before the step"

    run = run_step(
        module=module,
        working=world.main,
        path=world.relative(path=worktree),
        per_worktree=per_worktree,
        monkeypatch=monkeypatch,
    )

    assert_status(run=run, code=EXIT_OK)
    placed = sorted(world.untracked_files(checkout=worktree))
    assert placed == sorted(world.carried(per_worktree=per_worktree)), f"the step placed {placed}: {run.outcome}"
    status = world.status(checkout=worktree)
    assert status == NO_OUTPUT, f"git status in the worktree after the step: {status!r}"


# --- U3: a bound companion (P-1.2) ----------------------------------------------------------------------------------


def test_a_bound_companion_changes_nothing_the_step_places(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """P-1.2 (AC-1.2): `worktree-install` exits 0 with no root record, and again once `write_root_record` has bound the
    clone to a companion checkout beside it, and the two runs place the same paths with the same bytes and print the
    same `placed` lines."""
    module = load_script(monkeypatch=monkeypatch)
    settings = load_settings()
    world = make_world(base=tmp_path)
    unbound = world.worktree()

    first = run_step(
        module=module,
        working=world.main,
        path=world.relative(path=unbound),
        per_worktree=False,
        monkeypatch=monkeypatch,
    )

    assert_status(run=first, code=EXIT_OK)
    record = Path(settings.write_root_record(start=world.main, root=world.companion()))
    assert record.is_file(), f"the fixture's root record {record} was not written"
    bound = world.worktree()

    second = run_step(
        module=module, working=world.main, path=world.relative(path=bound), per_worktree=False, monkeypatch=monkeypatch
    )

    assert_status(run=second, code=EXIT_OK)
    unbound_files = world.untracked_files(checkout=unbound)
    bound_files = world.untracked_files(checkout=bound)
    problems = failed_checks(
        checks=(
            ("the unbound run placed files", unbound_files != {}),
            ("the same paths with the same bytes", bound_files == unbound_files),
            (
                "the same placed lines",
                placed_lines(out=second.outcome.out) == placed_lines(out=first.outcome.out) != [],
            ),
        )
    )
    assert problems == [], f"{problems}: unbound {first.outcome}; bound {second.outcome}"


# --- U4: the local settings file (P-2.5) ----------------------------------------------------------------------------


@dataclass(frozen=True)
class SettingsCase:
    """A local settings object, and the bytes of the file holding it."""

    document: Dict[str, Any]
    data: bytes


def settings_case(*, document: Dict[str, Any], indent: Optional[int], line_end: str, ascii_only: bool) -> SettingsCase:
    """`document` as JSON text, indented or not, ASCII-escaped or not, ending in a line end, each line end
    `line_end` (CR LF is what a text-mode writer gives on Windows), as UTF-8."""
    text = json.dumps(obj=document, indent=indent, ensure_ascii=ascii_only) + LINE_FEED
    return SettingsCase(document=document, data=encoded(text=text.replace(LINE_FEED, line_end)))


def is_not_env(name: str) -> bool:
    return name != FIELD_ENV


def json_containers(children: st.SearchStrategy[Any]) -> st.SearchStrategy[Any]:
    return st.one_of(
        st.lists(elements=children, max_size=COLLECTION_MAX_SIZE),
        st.dictionaries(keys=MEMBER_NAMES, values=children, max_size=COLLECTION_MAX_SIZE),
    )


MEMBER_TEXTS = st.text(alphabet=st.characters(codec=TEXT_ENCODING), max_size=TEXT_MAX_SIZE)
MEMBER_NAMES = st.one_of(st.sampled_from(elements=KNOWN_MEMBER_NAMES), MEMBER_TEXTS)
JSON_SCALARS = st.one_of(
    st.none(), st.booleans(), st.integers(min_value=-INTEGER_BOUND, max_value=INTEGER_BOUND), MEMBER_TEXTS
)
JSON_VALUES = st.recursive(base=JSON_SCALARS, extend=json_containers, max_leaves=JSON_MAX_LEAVES)
ENV_NAMES = st.one_of(st.sampled_from(elements=ENV_NAME_POOL), MEMBER_TEXTS)
ENV_OBJECTS = st.dictionaries(keys=ENV_NAMES, values=JSON_VALUES, max_size=MEMBERS_MAX_SIZE)


@st.composite
def settings_cases(draw: st.DrawFn) -> SettingsCase:
    """Any JSON object: its members drawn (an `env` among other objects' members, temp variables at any level), its
    own `env` absent, an object of drawn environment members, or any other value, at a drawn place among its members;
    its text drawn in each of `settings_case`'s forms."""
    others = draw(
        strategy=st.dictionaries(
            keys=MEMBER_NAMES.filter(condition=is_not_env), values=JSON_VALUES, max_size=MEMBERS_MAX_SIZE
        )
    )
    members = list(others.items())
    kind = draw(strategy=st.sampled_from(elements=ENV_KINDS))
    if kind != ENV_ABSENT:
        environment = draw(strategy=ENV_OBJECTS if kind == ENV_OBJECT else JSON_VALUES)
        members.insert(draw(strategy=st.integers(min_value=0, max_value=len(members))), (FIELD_ENV, environment))
    return settings_case(
        document=dict(members),
        indent=draw(strategy=st.sampled_from(elements=INDENTS)),
        line_end=draw(strategy=st.sampled_from(elements=LINE_ENDS)),
        ascii_only=draw(strategy=st.booleans()),
    )


#: Every kind of member: an `env` holding the three temp variables (a string, a number, null), a variable that starts
#: like one, another variable; a temp variable outside `env` and one inside another object's `env`, both kept.
CASE_EVERY_KIND_OF_MEMBER = settings_case(
    document={
        FIELD_HOOKS: {FIELD_ENV: {"TMPDIR": "a nested env is kept"}},
        "TMP": "a top-level variable is kept",
        FIELD_ENV: {"PATH": "kept", "TMPDIR": "/the/main/tmp/os-temp", "TEMP": 1, "TMP": None, "TMPDIR_KEPT": "kept"},
        FIELD_PERMISSIONS: {FIELD_DENY: [DENIED_READ]},
    },
    indent=JSON_INDENT,
    line_end=CRLF,
    ascii_only=True,
)
#: An `env` with no temp variable: none is added.
CASE_ENV_WITHOUT_TEMP = settings_case(
    document={FIELD_ENV: {KEPT_VARIABLE: KEPT_VALUE}}, indent=JSON_INDENT, line_end=LINE_FEED, ascii_only=True
)
#: An `env` that is no object: kept as it is.
CASE_ENV_NOT_AN_OBJECT = settings_case(
    document={FIELD_ENV: list(TEMP_VARIABLES)}, indent=None, line_end=LINE_FEED, ascii_only=False
)
#: No `env`, and the empty object.
CASE_NO_ENV = settings_case(
    document={FIELD_HOOKS: {}, FIELD_PERMISSIONS: {}}, indent=JSON_INDENT, line_end=LINE_FEED, ascii_only=True
)
CASE_EMPTY_OBJECT = settings_case(document={}, indent=None, line_end=CRLF, ascii_only=True)


def test_the_local_settings_file_is_rewritten_for_the_worktree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """P-2.5 (AC-2.5), design D4: for every JSON object, in any of its text forms, `local_settings_bytes` gives UTF-8
    JSON ending in a line feed that holds the same object, its members in their order, with each `TMPDIR`, `TEMP` and
    `TMP` member of its own object `env` equal to `str(<worktree> / "tmp" / "os-temp")` and every other member equal
    (`rewritten_settings`). Then, with the constant true, `worktree-install` exits 0, prints the carried set's `placed`
    lines with `.claude/settings.local.json` last, and writes the worktree's `.claude/settings.local.json` holding the
    main checkout's object so rewritten for that worktree (its `hooks` and `permissions` the main checkout's); with the
    constant false it exits 0, prints no line for it and writes no such file."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_MAIN, NAME_LOCAL_SETTINGS_BYTES))
    rewrite = getattr(module, NAME_LOCAL_SETTINGS_BYTES)
    target = tmp_path.resolve() / PROPERTY_WORKTREE_DIR_NAME

    @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(case=settings_cases())
    @hypothesis.example(case=CASE_EVERY_KIND_OF_MEMBER)
    @hypothesis.example(case=CASE_ENV_WITHOUT_TEMP)
    @hypothesis.example(case=CASE_ENV_NOT_AN_OBJECT)
    @hypothesis.example(case=CASE_NO_ENV)
    @hypothesis.example(case=CASE_EMPTY_OBJECT)
    def rewritten_for_the_worktree(case: SettingsCase) -> None:
        data = rewrite(data=case.data, worktree=target, name=LOCAL_SETTINGS)
        assert isinstance(data, bytes), f"{NAME_LOCAL_SETTINGS_BYTES} gave {type(data).__name__}, not bytes"
        written = json.loads(s=data.decode(encoding=TEXT_ENCODING))
        expected = rewritten_settings(document=case.document, worktree=target)
        assert json_order(document=written) == json_order(document=expected), f"{case}: gave {data!r}"
        assert data.endswith(LINE_FEED_BYTE), f"{case}: no final line feed in {data!r}"

    rewritten_for_the_worktree()

    world = make_world(base=tmp_path / WORLD_DIR_NAME)
    main_document = json.loads(s=world.files[LOCAL_SETTINGS].decode(encoding=TEXT_ENCODING))
    kept = world.worktree()
    written = run_step(
        module=module, working=world.main, path=world.relative(path=kept), per_worktree=True, monkeypatch=monkeypatch
    )
    assert_status(run=written, code=EXIT_OK)
    shared = world.worktree()
    unwritten = run_step(
        module=module, working=world.main, path=world.relative(path=shared), per_worktree=False, monkeypatch=monkeypatch
    )
    assert_status(run=unwritten, code=EXIT_OK)

    expected_document = rewritten_settings(document=main_document, worktree=kept.resolve())
    problems = failed_checks(
        checks=(
            (
                "constant true: the placed lines end with the settings file",
                written.outcome.out == step_output(placed=world.carried(per_worktree=True), worktree=kept),
            ),
            (
                "constant true: the worktree's settings file is the main checkout's, rewritten for the worktree",
                json_order(document=json_or_none(path=kept / LOCAL_SETTINGS)) == json_order(document=expected_document),
            ),
            (
                "constant false: the placed lines name no settings file",
                unwritten.outcome.out == step_output(placed=world.carried(per_worktree=False), worktree=shared),
            ),
            ("constant false: no settings file in the worktree", not holds(path=shared / LOCAL_SETTINGS)),
        )
    )
    assert problems == [], f"{problems}: true {written.outcome}; false {unwritten.outcome}"


# --- U5: the refusals (P-4.1, P-6.2, P-8.1; design § Error handling R1 to R9) ---------------------------------------


@dataclass(frozen=True)
class StepCall:
    """One refused `worktree-install`: the working directory, the `--path` text, design D4's branch, and the forms of
    the path a reason must name (any one of them)."""

    working: Path
    path: str
    per_worktree: bool
    named: Tuple[str, ...]


def call_for(*, world: StepWorld, worktree: Path, named: Tuple[str, ...], per_worktree: bool = False) -> StepCall:
    """The flows' call for `worktree`: from the main checkout's top, `--path .claude/worktrees/issue-<n>`."""
    return StepCall(working=world.main, path=world.relative(path=worktree), per_worktree=per_worktree, named=named)


def linked_worktree_as_working_directory(*, world: StepWorld) -> StepCall:
    """R1: run from the top of the linked worktree, `--path` that worktree's absolute path; the reason names the
    working directory, in any absolute form, each of which holds its path relative to the main checkout."""
    worktree = world.worktree()
    named = relative_forms(relative=world.relative(path=worktree))
    return StepCall(working=worktree, path=str(worktree), per_worktree=False, named=named)


def committed_install(*, world: StepWorld) -> StepCall:
    """R2 (UB-1, P-8.1): the clone's mode record holds `committed`."""
    world.record_mode(mode=MODE_COMMITTED)
    return call_for(world=world, worktree=world.worktree(), named=(MODE_COMMITTED,))


def no_install_state(*, world: StepWorld) -> StepCall:
    """R2: no mode record and no marker, so the state is `not-installed`."""
    (world.common / MODE_RECORD_FILENAME).unlink()
    (world.main / MARKER).unlink()
    return call_for(world=world, worktree=world.worktree(), named=(STATE_NOT_INSTALLED,))


def directory_that_is_no_worktree(*, world: StepWorld) -> StepCall:
    """R3: `--path` a plain directory under `.claude/worktrees/`, which `git worktree list` does not name."""
    plain = world.main / WORKTREES_DIR / PLAIN_DIR_NAME
    write_bytes(path=plain / NOTE_FILENAME, data=NOTE_BYTES)
    named = relative_forms(relative=PLAIN_DIR_NAME)
    return StepCall(working=world.main, path=world.relative(path=plain), per_worktree=False, named=named)


def main_checkout_as_the_path(*, world: StepWorld) -> StepCall:
    """R3: `--path` the main checkout itself, the first entry `git worktree list` names."""
    named = absolute_forms(path=world.main)
    return StepCall(working=world.main, path=str(world.main), per_worktree=False, named=named)


def no_dispatcher(*, world: StepWorld) -> StepCall:
    """R4: the main checkout holds no `.claude/hooks/hooks.py`."""
    (world.main / DISPATCHER).unlink()
    return call_for(world=world, worktree=world.worktree(), named=relative_forms(relative=DISPATCHER))


def dot_dot_exclude_line(*, world: StepWorld) -> StepCall:
    """R5, a `..` part (AC-6.3): the exclude line `/scripts/../credentials`, which names the main checkout's
    `credentials/` and starts like a `scripts/` entry."""
    world.write_exclude(lines=(*world.exclude, DOT_DOT_LINE))
    return call_for(world=world, worktree=world.worktree(), named=relative_forms(relative=DOT_DOT_PATH))


def rules_link_to_the_credentials(*, world: StepWorld) -> StepCall:
    """R5, a link inside the main checkout that points elsewhere in it (AC-6.3): a directory link under
    `.claude/rules/` to the main checkout's `credentials/` (a junction on Windows)."""
    link = world.main / RULES_LINK
    kind = make_directory_link(link=link, target=world.main / CREDENTIALS_DIR)
    assert is_link(path=link), f"the fixture's {kind} {link} is not a link"
    return call_for(world=world, worktree=world.worktree(), named=relative_forms(relative=RULES_LINK))


def hooks_link_out_of_the_checkout(*, world: StepWorld) -> StepCall:
    """R5, a path resolving out of the main checkout: a directory link under `.claude/hooks/` to a directory beside it
    that holds a file."""
    outside = world.base / OUTSIDE_HOOKS_DIR_NAME
    write_bytes(path=outside / OUTSIDE_FILENAME, data=OUTSIDE_BYTES)
    link = world.main / HOOKS_LINK
    kind = make_directory_link(link=link, target=outside)
    assert is_link(path=link), f"the fixture's {kind} {link} is not a link"
    return call_for(world=world, worktree=world.worktree(), named=relative_forms(relative=HOOKS_LINK))


def rules_under_no_hidden_entry(*, world: StepWorld) -> StepCall:
    """R6: the exclude file hides `/.claude/hooks`, not `/.claude`, so `.claude/rules/` lies under no hidden entry;
    the worktree's own commit tracks a `.gitignore` ignoring `/.claude/rules/`, so R8 finds the rules destinations
    ignored."""
    world.write_exclude(lines=exclude_lines(script_entries=world.script_entries, claude_lines=(HOOKS_ONLY_LINE,)))
    worktree = world.worktree()
    world.commit(checkout=worktree, files={GITIGNORE: RULES_IGNORED_BYTES}, message="the branch ignores its rules")
    assert world.ignored(checkout=worktree, relative=RULE_STANDARDS), f"{worktree} does not ignore {RULE_STANDARDS}"
    return call_for(world=world, worktree=worktree, named=relative_forms(relative=RULE_STANDARDS))


def destination_the_worktree_tracks(*, world: StepWorld) -> StepCall:
    """R7 (AC-6.2): the worktree's own commit tracks `.claude/rules/coding-standards.md`, which the main checkout holds
    hidden and untracked."""
    worktree = world.worktree()
    world.commit(checkout=worktree, files={RULE_STANDARDS: TRACKED_RULE_BYTES}, message="the branch's own rule")
    assert RULE_STANDARDS in world.tracked(checkout=worktree), f"{worktree} does not track {RULE_STANDARDS}"
    return call_for(world=world, worktree=worktree, named=relative_forms(relative=RULE_STANDARDS))


def destination_already_present(*, world: StepWorld) -> StepCall:
    """R8, anything there: the worktree already holds an untracked `.claude/hooks/CONTRACT_VERSION`."""
    worktree = world.worktree()
    write_bytes(path=worktree / CONTRACT, data=PRESENT_BYTES)
    return call_for(world=world, worktree=worktree, named=relative_forms(relative=CONTRACT))


def parent_that_is_a_file(*, world: StepWorld) -> StepCall:
    """R8, no directory: the worktree holds a file `.claude/rules`, the nearest existing parent of each rules
    destination."""
    worktree = world.worktree()
    write_bytes(path=worktree / RULES_DIR, data=PRESENT_BYTES)
    return call_for(world=world, worktree=worktree, named=relative_forms(relative=RULES_DIR))


def claude_link_out_of_the_worktree(*, world: StepWorld) -> StepCall:
    """R8, not its own path (AC-6.2): the worktree's `.claude` a directory link to an empty directory beside the main
    checkout, so the nearest existing parent of each `.claude/` destination, resolved, does not lie under the resolved
    worktree."""
    worktree = world.worktree()
    outside = world.base / OUTSIDE_CLAUDE_DIR_NAME
    outside.mkdir()
    link = worktree / CLAUDE_DIR
    kind = make_directory_link(link=link, target=outside)
    assert is_link(path=link), f"the fixture's {kind} {link} is not a link"
    return call_for(world=world, worktree=worktree, named=relative_forms(relative=DISPATCHER))


def scripts_entry_re_included(*, world: StepWorld) -> StepCall:
    """R8, not ignored (AC-2.2): the worktree's own commit tracks a `.gitignore` whose `!/scripts/install_mode.py`
    re-includes that hidden `scripts/` file entry, so `git check-ignore` in the worktree does not report it."""
    worktree = world.worktree()
    world.commit(checkout=worktree, files={GITIGNORE: RE_INCLUDED_BYTES}, message="the branch re-includes a script")
    assert not world.ignored(checkout=worktree, relative=MODE_SCRIPT), f"{worktree} still ignores {MODE_SCRIPT}"
    return call_for(world=world, worktree=worktree, named=relative_forms(relative=MODE_SCRIPT))


def missing_local_settings(*, world: StepWorld) -> StepCall:
    """R9, with the constant true: the main checkout holds no `.claude/settings.local.json`."""
    (world.main / LOCAL_SETTINGS).unlink()
    named = relative_forms(relative=LOCAL_SETTINGS)
    return call_for(world=world, worktree=world.worktree(), named=named, per_worktree=True)


def local_settings_holding(*, world: StepWorld, data: bytes) -> StepCall:
    """R9, with the constant true: the main checkout's `.claude/settings.local.json` holding `data`."""
    write_bytes(path=world.main / LOCAL_SETTINGS, data=data)
    named = relative_forms(relative=LOCAL_SETTINGS)
    return call_for(world=world, worktree=world.worktree(), named=named, per_worktree=True)


#: Each refusal: its arrangement and its id, one per R1 to R9 and per condition of R5 and R8.
REFUSALS: Tuple[Tuple[Callable[..., StepCall], str], ...] = (
    (linked_worktree_as_working_directory, "r1-a-linked-worktree-as-the-working-directory"),
    (committed_install, "r2-a-committed-install"),
    (no_install_state, "r2-no-install"),
    (directory_that_is_no_worktree, "r3-a-directory-that-is-no-worktree"),
    (main_checkout_as_the_path, "r3-the-main-checkout"),
    (no_dispatcher, "r4-no-dispatcher"),
    (dot_dot_exclude_line, "r5-a-dot-dot-exclude-line"),
    (rules_link_to_the_credentials, "r5-a-rules-link-to-the-credentials"),
    (hooks_link_out_of_the_checkout, "r5-a-hooks-link-out-of-the-main-checkout"),
    (rules_under_no_hidden_entry, "r6-rules-under-no-hidden-entry"),
    (destination_the_worktree_tracks, "r7-a-destination-the-worktree-tracks"),
    (destination_already_present, "r8-a-destination-already-present"),
    (parent_that_is_a_file, "r8-a-parent-that-is-a-file"),
    (claude_link_out_of_the_worktree, "r8-a-claude-link-out-of-the-worktree"),
    (scripts_entry_re_included, "r8-a-scripts-entry-a-tracked-gitignore-re-includes"),
    (missing_local_settings, "r9-no-local-settings-file"),
    (functools.partial(local_settings_holding, data=NOT_JSON_BYTES), "r9-a-local-settings-file-not-json"),
    (functools.partial(local_settings_holding, data=NOT_AN_OBJECT_BYTES), "r9-a-local-settings-file-not-an-object"),
)


def assert_refused(*, run: StepRun, world: StepWorld, before: WorldState, named: Sequence[str]) -> None:
    """Design § Error handling and P-4.1: exit 1 (asserted first), nothing on standard output, every logged reason a
    `worktree-install:` line, one of them naming the case's path in one of `named`'s forms, and nothing written: no
    entry under the base outside a `.git` changed, and none of the git common directory but its `index` files."""
    assert_status(run=run, code=EXIT_ERROR)
    after = world.state()
    logged = run.outcome.logged
    changed = changed_entries(before=before.files, after=after.files)
    changed_common = changed_entries(before=before.common, after=after.common)
    problems = failed_checks(
        checks=(
            ("nothing on standard output", run.outcome.out == NO_OUTPUT),
            ("a reason logged", logged != ()),
            (f"every reason a {REFUSAL_PREFIX} line", all(line.startswith(REFUSAL_PREFIX) for line in logged)),
            ("a reason names the path", any(names_one_of(text=line, forms=named) for line in logged)),
            ("nothing written under the base", changed == []),
            ("nothing written in the git common directory", changed_common == []),
        )
    )
    assert problems == [], f"{problems}: {run.outcome}; the path {named}; changed {changed} and {changed_common}"


@pytest.mark.parametrize(
    argnames="arrange", argvalues=[arrange for arrange, _ in REFUSALS], ids=[label for _, label in REFUSALS]
)
def test_a_refusal_names_its_path_and_writes_nothing(
    arrange: Callable[..., StepCall], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """P-4.1 (AC-4.1), P-6.2 (AC-6.2), P-8.1 (UB-1), design § Error handling: `worktree-install` refuses, exiting 1 with
    every reason on its own `worktree-install:` line, one naming the case's path, and writing nothing, where R1 the
    working directory is a linked worktree; R2 the install state is `committed` or `not-installed`; R3 `--path` is a
    directory that is no worktree, or the main checkout; R4 the main checkout holds no dispatcher; R5 a carried source
    holds a `..` part, or is a link inside `.claude/rules/` to the main checkout's `credentials/`, or inside
    `.claude/hooks/` out of the main checkout; R6 a rules file lies under no hidden entry; R7 the worktree tracks a
    destination; R8 a destination already exists, its nearest existing parent is a file, or is a link out of the
    worktree, or a tracked `.gitignore`'s `!` line re-includes a hidden `scripts/` entry; R9, with the constant true,
    the main checkout's local settings file is missing, not JSON or not an object."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    call = arrange(world=world)
    before = world.state()

    run = run_step(
        module=module, working=call.working, path=call.path, per_worktree=call.per_worktree, monkeypatch=monkeypatch
    )

    assert_refused(run=run, world=world, before=before, named=call.named)


# --- U6: a failed write (P-4.1) -------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="failure", argvalues=(FAILURE_RAISES, FAILURE_OTHER_BYTES))
def test_a_failed_write_undoes_every_write_and_names_the_path(
    failure: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """P-4.1 (AC-4.1), design D5 and § Error handling: with `framework_settings.write_atomically` replaced on the module
    the script imported, so that at `.claude/rules/no-guessing.md`, a planned file after the first, it raises
    `SettingsError` (or, in the second example, writes other bytes there, so the read-back fails), `worktree-install`
    exits 1 having reached that file once after other writes, prints nothing, names that path (and the settings error
    it raised), ends with `worktree-install: nothing placed remains in <worktree>`, and leaves the worktree's listing
    of files and directories as it was before the step."""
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

    run = run_step(
        module=module,
        working=world.main,
        path=world.relative(path=worktree),
        per_worktree=False,
        monkeypatch=monkeypatch,
    )

    assert_status(run=run, code=EXIT_ERROR)
    logged = run.outcome.logged
    remains = [line for line in logged if line.startswith(NOTHING_REMAINS)]
    changed = changed_entries(before=before, after=tree_state(root=worktree, skipped=GIT_SKIPPED))
    failing_forms = relative_forms(relative=FAILING_RELATIVE)
    problems = failed_checks(
        checks=(
            ("the failing file reached once", reached == [failing]),
            ("another planned file written before it", earlier != []),
            ("nothing on standard output", run.outcome.out == NO_OUTPUT),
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
    assert problems == [], f"{problems}: {run.outcome}; written before it {earlier}; changed {changed}"


# --- U5 and U6, the failure paths (P-4.1): every reader that fails names its path and its error ----------------------


def os_failure(*, attempt: Callable[[], object]) -> Optional[str]:
    """The OS's words for the failure of `attempt()`, as `install_mode._reason` takes them (the error's strerror, else
    its message); None where it did not fail."""
    try:
        attempt()
    except OSError as error:
        return error.strerror or str(error)
    return None


class Seam(Protocol):
    """What a failure row installs for the step's run only, undone before the world is read again."""

    def __call__(self, *, patch: pytest.MonkeyPatch) -> None: ...


def no_seam(*, patch: pytest.MonkeyPatch) -> None:
    """A row whose arrangement alone makes the step fail."""


@dataclass(frozen=True)
class FailingCall:
    """One `worktree-install` a failed reader refuses: the call, the texts the line naming its path also holds (its
    error), and the seam installed for the run only."""

    call: StepCall
    errors: Tuple[str, ...]
    seam: Seam = no_seam


def refusing_git(*, module: ModuleType, refused: Sequence[str]) -> Seam:
    """A seam replacing `run_git` on the loaded module: each call runs git as the script's own `run_git` does, and the
    one whose arguments are `refused` is then reported failed, as a `GitRun` of the module with the real command's text,
    exit `REFUSED_GIT_STATUS`, no output and `REFUSED_GIT_ERROR` on standard error."""
    original = getattr(module, NAME_RUN_GIT)
    git_run = getattr(module, NAME_GIT_RUN)

    def run_git(*, directory: Path, args: Sequence[str], remote: bool = False, message: Optional[bytes] = None) -> Any:
        ran = original(directory=directory, args=args, remote=remote, message=message)
        if tuple(args) != tuple(refused):
            return ran
        return git_run(command=ran.command, code=REFUSED_GIT_STATUS, out=NO_BYTES, err=encoded(text=REFUSED_GIT_ERROR))

    def seam(*, patch: pytest.MonkeyPatch) -> None:
        patch.setattr(target=module, name=NAME_RUN_GIT, value=run_git)

    return seam


def unlistable(*, directory: Path) -> Seam:
    """A seam replacing `Path.iterdir`: listing `directory` raises the OS's `PermissionError`; every other directory is
    listed as before."""
    original = Path.iterdir
    reason = os.strerror(errno.EACCES)

    def iterdir(self: Path) -> Iterator[Path]:
        if self == directory:
            raise PermissionError(errno.EACCES, reason, str(self))  # OSError takes its arguments by position only
        return original(self=self)

    def seam(*, patch: pytest.MonkeyPatch) -> None:
        patch.setattr(target=Path, name=NAME_ITERDIR, value=iterdir)

    return seam


def working_directory_in_no_repository(*, world: StepWorld, module: ModuleType) -> FailingCall:
    """R1, not in git (`_worktree_clone`): run from a directory beside the main checkout that no repository holds,
    `GIT_CEILING_DIRECTORIES` naming the base for the run, so `git rev-parse --git-common-dir` there fails."""
    outside = world.base / NOT_IN_GIT_DIR_NAME
    outside.mkdir()
    call = StepCall(
        working=outside,
        path=str(world.worktree()),
        per_worktree=False,
        named=relative_forms(relative=NOT_IN_GIT_DIR_NAME),
    )

    def seam(*, patch: pytest.MonkeyPatch) -> None:
        patch.setenv(name=CEILING_VARIABLE, value=str(world.base))

    return FailingCall(call=call, errors=(NOT_IN_GIT, REV_PARSE_COMMON_DIR, EXITED_FATAL), seam=seam)


def settings_under_no_hidden_entry(*, world: StepWorld, module: ModuleType) -> FailingCall:
    """R6 on the local settings file (`_settings_source` once `_source` refused it), with the constant true: the
    exclude file hides `/.claude/hooks` and `/.claude/rules`, not `/.claude`, so `.claude/settings.local.json` lies
    under no hidden entry while every other carried file does."""
    claude_lines = (HOOKS_ONLY_LINE, RULES_ONLY_LINE)
    world.write_exclude(lines=exclude_lines(script_entries=world.script_entries, claude_lines=claude_lines))
    named = relative_forms(relative=LOCAL_SETTINGS)
    call = call_for(world=world, worktree=world.worktree(), named=named, per_worktree=True)
    return FailingCall(call=call, errors=(NO_HIDDEN_ENTRY,))


def exclude_file_that_cannot_be_read(*, world: StepWorld, module: ModuleType) -> FailingCall:
    """`_carried_sources` with no hidden paths and no roots: once the worktree exists, the clone's exclude file is a
    directory, which `hidden_paths` cannot read."""
    worktree = world.worktree()
    exclude = world.common / EXCLUDE_RELATIVE
    exclude.unlink()
    exclude.mkdir()
    reason = os_failure(attempt=exclude.read_bytes)
    assert reason is not None, f"the fixture's directory {exclude} reads as a file"
    call = call_for(world=world, worktree=worktree, named=absolute_forms(path=exclude))
    return FailingCall(call=call, errors=(CANNOT_BE_READ, reason))


def carried_directory_that_cannot_be_listed(*, world: StepWorld, module: ModuleType) -> FailingCall:
    """`CheckoutWalk._names` for the step: listing the main checkout's `.claude/rules` raises `PermissionError`."""
    listed = world.main / RULES_DIR
    call = call_for(world=world, worktree=world.worktree(), named=relative_forms(relative=RULES_DIR))
    errors = (CANNOT_BE_LISTED, os.strerror(errno.EACCES))
    return FailingCall(call=call, errors=errors, seam=unlistable(directory=listed))


def worktree_list_that_fails(*, world: StepWorld, module: ModuleType) -> FailingCall:
    """`_working_trees` for the step (R3): `git worktree list --porcelain` in the main checkout is reported failed."""
    call = call_for(world=world, worktree=world.worktree(), named=absolute_forms(path=world.main))
    errors = (WORKTREE_LIST_TEXT, EXITED_REFUSED, REFUSED_GIT_ERROR)
    return FailingCall(call=call, errors=errors, seam=refusing_git(module=module, refused=WORKTREE_LIST_ARGS))


def worktree_ls_files_that_fails(*, world: StepWorld, module: ModuleType) -> FailingCall:
    """R7's `_tracked` in the worktree (`_destination_problems`): the worktree's own index holds bytes that are no
    index, so `git ls-files` there fails while the main checkout's still lists."""
    worktree = world.worktree()
    git_dir = Path(world.git.text(repository=worktree, args=["rev-parse", "--absolute-git-dir"]))
    write_bytes(path=git_dir / INDEX_FILENAME, data=NOT_AN_INDEX_BYTES)
    call = call_for(world=world, worktree=worktree, named=absolute_forms(path=worktree))
    return FailingCall(call=call, errors=(LS_FILES_WORD, EXITED_FATAL))


def worktree_check_ignore_that_fails(*, world: StepWorld, module: ModuleType) -> FailingCall:
    """R8's `_unignored` in the worktree: `git check-ignore --stdin -z` there is reported failed."""
    worktree = world.worktree()
    call = call_for(world=world, worktree=worktree, named=absolute_forms(path=worktree))
    errors = (CANNOT_BE_JUDGED, CHECK_IGNORE_WORD, EXITED_REFUSED, REFUSED_GIT_ERROR)
    return FailingCall(call=call, errors=errors, seam=refusing_git(module=module, refused=CHECK_IGNORE_ARGS))


#: Each failed reader: its arrangement and its id.
FAILED_READERS: Tuple[Tuple[Callable[..., FailingCall], str], ...] = (
    (working_directory_in_no_repository, "r1-a-working-directory-in-no-repository"),
    (settings_under_no_hidden_entry, "r6-the-local-settings-file-under-no-hidden-entry"),
    (exclude_file_that_cannot_be_read, "an-exclude-file-that-cannot-be-read"),
    (carried_directory_that_cannot_be_listed, "a-carried-directory-that-cannot-be-listed"),
    (worktree_list_that_fails, "r3-a-git-worktree-list-that-fails"),
    (worktree_ls_files_that_fails, "r7-a-git-ls-files-in-the-worktree-that-fails"),
    (worktree_check_ignore_that_fails, "r8-a-git-check-ignore-in-the-worktree-that-fails"),
)


@pytest.mark.parametrize(
    argnames="arrange", argvalues=[arrange for arrange, _ in FAILED_READERS], ids=[label for _, label in FAILED_READERS]
)
def test_a_failed_reader_names_its_path_and_its_error(
    arrange: Callable[..., FailingCall], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """P-4.1 (AC-4.1), design § Error handling ("A git call that fails ... is a reason naming its command"): where a
    read the step judges by fails — the working directory in no repository (R1), the local settings file `_source`
    refuses (R6, the constant true), an exclude file that cannot be read, a carried directory that cannot be listed,
    `git worktree list` (R3), `git ls-files` (R7) or `git check-ignore` (R8) in the worktree — `worktree-install`
    refuses as U5 asserts (`assert_refused`: exit 1, only `worktree-install:` lines, one naming the path, nothing
    written), one line names the path together with the error (the OS's words, or the git command and its exit
    status), and no line names the shared readers' default verb, `companion bind`."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_MAIN, NAME_RUN_GIT, NAME_GIT_RUN))
    world = make_world(base=tmp_path)
    failing = arrange(world=world, module=module)
    call = failing.call
    before = world.state()

    with pytest.MonkeyPatch.context() as seam:
        failing.seam(patch=seam)
        run = run_step(
            module=module, working=call.working, path=call.path, per_worktree=call.per_worktree, monkeypatch=monkeypatch
        )

    assert_refused(run=run, world=world, before=before, named=call.named)
    logged = run.outcome.logged
    problems = failed_checks(
        checks=(
            (
                "a line names the path and its error",
                any(
                    names_one_of(text=line, forms=call.named) and all(error in line for error in failing.errors)
                    for line in logged
                ),
            ),
            (f"no line names {BIND_VERB}", not any(BIND_VERB in line for line in logged)),
        )
    )
    assert problems == [], f"{problems}: {run.outcome}; the path {call.named}; the error {failing.errors}"


def undo_lines(*, logged: Sequence[str]) -> List[Tuple[Path, bool, str]]:
    """Each line naming what `_undo` could not delete: the path, whether the line calls it a directory, the reason."""
    matches = (UNDO_LEFT_RE.fullmatch(string=line) for line in logged)
    return [
        (Path(match.group("path")), match.group("directory") is not None, match.group("reason"))
        for match in matches
        if match is not None
    ]


def normalized(*, paths: Iterable[Path]) -> List[str]:
    """`paths` as the OS compares them, sorted."""
    return sorted(os.path.normcase(s=str(path)) for path in paths)


def test_a_read_back_that_fails_names_the_path_and_every_path_left(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """P-4.1 (AC-4.1), design D5 and § Error handling: with `framework_settings.write_atomically` replaced on the module
    the script imported, so that at `.claude/rules/no-guessing.md`, the last planned file, it makes a directory instead
    of writing, the read-back there fails (`_placed`), and `_undo` can delete neither that path nor the planned
    directories above it. `worktree-install` exits 1, prints nothing, logs only `worktree-install:` lines, the first
    naming that path and the OS's read error, then one line per path left, each naming the path and the OS's error for
    deleting it now; the paths those lines name are exactly what the worktree holds that it did not hold before the
    step, and no line says nothing placed remains."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_MAIN, NAME_FRAMEWORK_SETTINGS))
    settings = getattr(module, NAME_FRAMEWORK_SETTINGS)
    require(module=settings, names=(NAME_WRITE_ATOMICALLY,))
    write_atomically = getattr(settings, NAME_WRITE_ATOMICALLY)
    world = make_world(base=tmp_path)
    worktree = world.worktree()
    failing = (worktree / FAILING_RELATIVE).resolve()
    reached: List[Path] = []

    def unreadable_write_atomically(*, path: Path, data: bytes, name: str) -> None:
        written = Path(path).resolve()
        if written != failing:
            write_atomically(path=path, data=data, name=name)
            return
        reached.append(written)
        written.mkdir(parents=True)

    monkeypatch.setattr(target=settings, name=NAME_WRITE_ATOMICALLY, value=unreadable_write_atomically)
    before = tree_state(root=worktree, skipped=GIT_SKIPPED)

    run = run_step(
        module=module,
        working=world.main,
        path=world.relative(path=worktree),
        per_worktree=False,
        monkeypatch=monkeypatch,
    )

    assert_status(run=run, code=EXIT_ERROR)
    logged = run.outcome.logged
    left = changed_entries(before=before, after=tree_state(root=worktree, skipped=GIT_SKIPPED))
    undone = undo_lines(logged=logged)
    read_error = os_failure(attempt=failing.read_bytes)
    first = logged[0] if logged else NO_OUTPUT
    deletion_errors = [
        (reason, os_failure(attempt=path.rmdir if directory else path.unlink)) for path, directory, reason in undone
    ]
    problems = failed_checks(
        checks=(
            ("the failing file reached once", reached == [failing]),
            ("nothing on standard output", run.outcome.out == NO_OUTPUT),
            (
                f"every line a {REFUSAL_PREFIX} line",
                logged != () and all(line.startswith(REFUSAL_PREFIX) for line in logged),
            ),
            (
                "the first line names the failing path and the OS's read error",
                read_error is not None
                and names_one_of(text=first, forms=absolute_forms(path=failing))
                and f"{CANNOT_BE_READ}: {read_error}" in first,
            ),
            ("the undo left paths in the worktree", left != []),
            (
                "each path left named once on a could-not-be-deleted line",
                normalized(paths=(path for path, _, _ in undone))
                == normalized(paths=(worktree.resolve() / key for key in left)),
            ),
            (
                "each could-not-be-deleted line names the OS's error for that deletion",
                undone != [] and all(reason == now for reason, now in deletion_errors),
            ),
            ("no line says nothing placed remains", not any(line.startswith(NOTHING_REMAINS) for line in logged)),
        )
    )
    assert problems == [], f"{problems}: {run.outcome}; left {left}; deletions {deletion_errors}"


def test_a_failed_first_write_leaves_no_directory_to_delete(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """P-4.1 (AC-4.1), design D5: with `framework_settings.write_atomically` replaced so that it raises `SettingsError`
    at the first planned file, before any planned directory exists, `_undo` has no file to delete and passes over
    every planned directory, none of which exists: `worktree-install` exits 1, prints nothing, names that path and the
    settings error, names no path as not deleted, ends with `worktree-install: nothing placed remains in <worktree>`,
    and leaves the worktree's listing as it was."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_MAIN, NAME_FRAMEWORK_SETTINGS))
    settings = getattr(module, NAME_FRAMEWORK_SETTINGS)
    require(module=settings, names=(NAME_WRITE_ATOMICALLY, NAME_SETTINGS_ERROR))
    write_atomically = getattr(settings, NAME_WRITE_ATOMICALLY)
    settings_error = getattr(settings, NAME_SETTINGS_ERROR)
    world = make_world(base=tmp_path)
    worktree = world.worktree()
    first = world.carried(per_worktree=False)[0]
    failing = (worktree / first).resolve()
    reached: List[Path] = []
    earlier: List[Path] = []

    def failing_write_atomically(*, path: Path, data: bytes, name: str) -> None:
        written = Path(path).resolve()
        if written != failing:
            earlier.append(written)
            write_atomically(path=path, data=data, name=name)
            return
        reached.append(written)
        raise settings_error(message=f"{name}: {WRITE_FAILURE_DETAIL}")

    monkeypatch.setattr(target=settings, name=NAME_WRITE_ATOMICALLY, value=failing_write_atomically)
    before = tree_state(root=worktree, skipped=GIT_SKIPPED)

    run = run_step(
        module=module,
        working=world.main,
        path=world.relative(path=worktree),
        per_worktree=False,
        monkeypatch=monkeypatch,
    )

    assert_status(run=run, code=EXIT_ERROR)
    logged = run.outcome.logged
    changed = changed_entries(before=before, after=tree_state(root=worktree, skipped=GIT_SKIPPED))
    problems = failed_checks(
        checks=(
            ("the first planned file reached once, nothing written before it", reached == [failing] and earlier == []),
            ("nothing on standard output", run.outcome.out == NO_OUTPUT),
            (
                "a line names the failing path and the settings error",
                any(
                    names_one_of(text=line, forms=relative_forms(relative=first)) and WRITE_FAILURE_DETAIL in line
                    for line in logged
                ),
            ),
            ("no line names a path as not deleted", not any(COULD_NOT_BE_DELETED in line for line in logged)),
            (
                "the last line says nothing placed remains in the worktree",
                logged != () and logged[-1].startswith(NOTHING_REMAINS),
            ),
            ("the worktree's listing as before the step", changed == []),
        )
    )
    assert problems == [], f"{problems}: {run.outcome}; written before it {earlier}; changed {changed}"


def test_the_bind_ignore_judgement_names_a_check_ignore_that_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Design D6 step 2 with the shared `_unignored` (issue #174; the readers' `command` keyword of this change):
    `ignore_problems` over a directory in no repository (`GIT_CEILING_DIRECTORIES` naming its parent), where `git
    check-ignore` fails, returns that one reason: a `companion bind:` line naming the directory, the command and git's
    exit status."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_MAIN, NAME_IGNORE_PROBLEMS))
    ignore_problems = getattr(module, NAME_IGNORE_PROBLEMS)
    base = tmp_path.resolve()
    outside = base / NOT_IN_GIT_DIR_NAME
    outside.mkdir()
    monkeypatch.setenv(name=CEILING_VARIABLE, value=str(base))

    reasons = ignore_problems(companion=outside, machine=())

    assert isinstance(reasons, list) and len(reasons) == 1, reasons
    reason = reasons[0]
    problems = failed_checks(
        checks=(
            (f"a {BIND_PREFIX} line", isinstance(reason, str) and reason.startswith(BIND_PREFIX)),
            ("it names the directory", names_one_of(text=str(reason), forms=absolute_forms(path=outside))),
            (
                "it names the command and its exit status",
                CHECK_IGNORE_WORD in str(reason) and EXITED_FATAL in str(reason),
            ),
            (f"it names no {CMD_WORKTREE_INSTALL}", CMD_WORKTREE_INSTALL not in str(reason)),
        )
    )
    assert problems == [], f"{problems}: {reason!r}"


# --- U7: the clone's records (P-3.2, UB-3) --------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="per_worktree", argvalues=BRANCHES, ids=BRANCH_IDS)
def test_the_step_leaves_the_clone_records_unchanged(
    per_worktree: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """P-3.2 (AC-3.3, UB-3): in a clone holding each record UB-3 names — the mode record, the exclude file, a root
    record as U3 writes it, a `framework-hooks/` file, the chain record and a local `core.hooksPath` — with the
    constant false and true, `worktree-install` exits 0 and leaves every one of those records, `git config --local
    --get core.hooksPath`'s answer, and every file of the main checkout's hidden install with the bytes it held."""
    module = load_script(monkeypatch=monkeypatch)
    settings = load_settings()
    world = make_world(base=tmp_path)
    settings.write_root_record(start=world.main, root=world.companion())
    write_bytes(path=world.common / FRAMEWORK_HOOK_RELATIVE, data=FRAMEWORK_HOOK_BYTES)
    write_bytes(path=world.common / CHAIN_RECORD_FILENAME, data=CHAIN_RECORD_BYTES)
    hooks_path = (world.common / FRAMEWORK_HOOKS_DIR_NAME).as_posix()
    world.git.text(repository=world.main, args=["config", "--local", HOOKS_PATH_KEY, hooks_path])
    worktree = world.worktree()
    records = world.records()
    missing = [name for name in (*RECORD_NAMES, FRAMEWORK_HOOK_RELATIVE, HOOKS_PATH_KEY) if records.get(name) is None]
    assert missing == [], f"the fixture's clone holds no {missing}"
    install = world.main_install()

    run = run_step(
        module=module,
        working=world.main,
        path=world.relative(path=worktree),
        per_worktree=per_worktree,
        monkeypatch=monkeypatch,
    )

    assert_status(run=run, code=EXIT_OK)
    changed_records = changed_entries(before=records, after=world.records())
    changed_install = changed_entries(before=install, after=world.main_install())
    problems = failed_checks(
        checks=(
            ("the records and core.hooksPath unchanged", changed_records == []),
            ("the main checkout's hidden install unchanged", changed_install == []),
        )
    )
    assert problems == [], f"{problems}: changed {changed_records} and {changed_install}; {run.outcome}"


# --- U8: no link (P-6.1) --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="per_worktree", argvalues=BRANCHES, ids=BRANCH_IDS)
def test_the_step_makes_no_link(per_worktree: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """P-6.1 (AC-6.1), design D2: with the constant false and true, after `worktree-install` exits 0 the worktree's
    `.claude` is a directory that is no symbolic link and no reparse point (`lstat`), `.claude/worktrees` does not
    exist there, nothing under `.claude/` or `scripts/` is a link, and each carried file is a file of its own, not the
    main checkout's (no hard link: `Path.samefile`)."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    worktree = world.worktree()

    run = run_step(
        module=module,
        working=world.main,
        path=world.relative(path=worktree),
        per_worktree=per_worktree,
        monkeypatch=monkeypatch,
    )

    assert_status(run=run, code=EXIT_OK)
    claude = worktree / CLAUDE_DIR
    carried = world.carried(per_worktree=per_worktree)
    absent = [relative for relative in carried if not (worktree / relative).is_file()]
    shared = [
        relative
        for relative in carried
        if relative not in absent and (worktree / relative).samefile(other_path=world.main / relative)
    ]
    links = links_under(roots=(claude, worktree / SCRIPTS_RELATIVE))
    problems = failed_checks(
        checks=(
            (f"{CLAUDE_DIR} is a directory", claude.is_dir()),
            (f"{CLAUDE_DIR} is no symbolic link and no reparse point", holds(path=claude) and not is_link(path=claude)),
            (f"no {WORKTREES_DIR} in the worktree", not holds(path=worktree / WORKTREES_DIR)),
            (f"no link under {CLAUDE_DIR} or {SCRIPTS_RELATIVE}", links == []),
            ("every carried file placed", absent == []),
            ("no carried file the main checkout's own file", shared == []),
        )
    )
    assert problems == [], f"{problems}: absent {absent}, shared {shared}, links {links}; {run.outcome}"
