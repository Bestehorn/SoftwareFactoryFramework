"""Tests for ``companion show``, ``companion commit`` and ``companion bind`` of scripts/install_mode.py (issue #174,
design D5 to D8): the **show**, **commit**, **bind refusals** and **move** rows of design § Testing strategy, for
AC-1.2, AC-1.3, AC-1.4, AC-2.3, AC-3.1, AC-4.1, AC-4.2, AC-5.1, AC-5.2, UB-1, UB-2 and UB-4.

Issue #186 design C1 (task 1.1), for its AC-3.2 and UB-1: the **companion's name** rows. Each asserts C1's five names
with ``load_script``'s ``names`` before it reads one, so a missing name fails that assertion, which names issue #186
design C1. ``remote_location`` is judged over origins Hypothesis draws, inside a row that loaded the script once, by
this module's own reading of that design's § Data grammar (``expected_location``); ``companion_location`` is called on
a checkout ``StageOneWorld.new_companion`` makes, a directory below one or a directory of no checkout, its standard
output, standard error and log captured; ``bound_companion`` on ``Clone.at`` of the target of a bound world whose mode
record each case writes or leaves absent.

Loading: every row loads ``src/payload/scripts/install_mode.py`` by path inside the test function, under a name of its
own that ``sys.modules`` holds until the test ends, as ``test_install_mode.py`` ``load_by_path`` does; that function
and ``run_main`` are copied here, never imported by module name. A name this change adds is read only after an
``assert hasattr``. ``framework_settings.py`` (for ``write_root_record``, whose keywords are asserted with
``inspect.signature``) and ``suite_semaphore.py`` (for the held lock) are loaded by path too, unregistered. Before a
command exists (``companion bind``: task 3.3) its rows exit with argparse's usage status, 2, and fail on their exit
status.

Seams: ``main(argv=...)`` runs one command in-process from the working directory; its standard output and standard
error are captured with ``contextlib.redirect_stdout`` and ``contextlib.redirect_stderr``, and what it logs is read
through ``caplog``, so a problem is found on standard error or in the log. The held-lock row sets the module attribute
``LOCK_WAIT_SECONDS``, the bounded wait of design D5, to one second. The record-write row replaces ``write_root_record``
on ``module.framework_settings``, the module the script imported, by a function raising ``FrameworkRootError``, as
``test_install_mode.py`` replaces ``add_excludes``; the read-back row replaces ``write_atomically`` there by one that
appends bytes to the map's copy in the companion and writes every other file as given. The batch row replaces
``run_git`` on the module by one that records the paths of each ``git status`` the bind runs, then runs it as given,
and reads the module's ``ARGUMENT_BUDGET``. A row's checks are each judged and asserted once (``failed_checks``) where
the row has more than one.

The world: under ``tmp_path``, the bare ``target-origin.git`` and the target clone ``target`` whose ``main`` is pushed
to it; the bare ``companion-origin.git`` and the companion checkout ``target-companion`` beside the target, whose first
commit, pushed to its ``main``, holds design D6 step 4's ``.gitignore`` and ``.gitattributes`` (the ``merge=union``
lines of Part 9 of ``prompts/setup-claude.txt``), the map, the lessons, the ledger, a ``docs/archive/`` file,
``config/framework.json``, ``config/delivery.json`` and another spec, every file written by the fixture; the clone is
bound to the companion by ``framework_settings.write_root_record(start=<target>, root=<companion>)``. A teammate is a
second checkout of ``companion-origin.git`` that commits and pushes. A row may detach the companion's ``HEAD`` at its
commit.

The bind world (``StageOneWorld``): the same repositories, nothing bound. The target is a stage-1 install of the
no-commit mode (its mode record ``no-commit`` and Rule 8's lines appended to its exclude file, both written by the
fixture), its main checkout holding, hidden, the marker, ``config/framework.json``, ``config/delivery.json``, the map,
the lessons, the ledger, a ``docs/archive/`` file, a spec of two files, the machine files (``credentials/`` and
``config/framework.local.json``), the runtime (two files under ``.claude/hooks/`` and the ``scripts/`` file an exclude
line names) and what the bind never takes (``CLAUDE.local.md``, ``.claude/settings.local.json``,
``.claude/specs/_workflow/``, a ``__pycache__`` file); a linked worktree on its own branch and commit holds a hidden
spec. The companion checkout has no commit, its ``origin`` the empty ``companion-origin.git``. A row adds what its case
needs: commits of the companion, a hidden spec directory of the main checkout of ``MANY_SPEC_FILE_COUNT`` files whose
paths, with the bind's others, hold more characters than ``ARGUMENT_BUDGET``, a ``credentials`` directory link made as
``test_framework_installer_project.py``
``make_directory_link`` makes one (copied here: a junction on Windows, a symlink elsewhere), a refusing ``pre-commit``
hook in the directory the companion's ``core.hooksPath`` names, a companion checkout whose directory name holds a
non-ASCII letter (``test_framework_settings.py`` ``EXAMPLE_NON_ASCII``'s). In either world a row may give
``companion-origin.git`` a ``pre-receive`` hook that rejects every push, in the directory its ``core.hooksPath`` names
(``World.reject_pushes``).

Git: every git call of a fixture runs ``-C`` its own temporary repository with the options of
``test_framework_update_check_e2e.py`` ``UpdateProject.identity`` (hooks off through an empty directory, a fixed
user, no signing, no line-end conversion, ``main``), bounded, its environment without any ``GIT_`` variable. The
script's git keeps the host's configuration, so each companion checkout gets ``user.name``, ``user.email``,
``commit.gpgSign false`` and ``core.hooksPath`` naming the empty directory by ``git config``, as
``test_framework_update_issue.py`` ``World.configure_identity`` configures its project clone. What a row reads after
the script's git ran is read from git's objects and index (``git show <commit>:<path>``, ``git show :<path>``), never
from a working tree the script's git may have written with the host's line-end conversion. The bind copies with Python
and no bind row merges, so a bind row reads the machine files, which no commit holds, and the target's files from disk.

The expected values are this module's literals and what the fixture's git reports: the members of design D8's
``target.json`` (``target``, ``ref``, ``commit``), the exit statuses of design D5 (``EXIT_NOT_PUSHED`` 3 and
``EXIT_NOT_BOUND`` 10 are this module's own constants), and design D5's output lines, ``committed <commit>`` naming the
full commit name and ``pushed <branch>``. The bind's lines are D5's ``moved <path>`` (a spec directory one line),
``copied <path>``, ``committed <commit>``, ``nothing to commit``, ``pushed <branch>`` and ``bound <checkout>`` (the
checkout as the root record holds it): D6 steps 5 to 7 print ``committed``, ``pushed`` and ``bound`` one after the
other, so those lines are compared in their order, and the ``moved`` and ``copied`` lines, which the design places at
no step, as sets, each line printed once. A refused bind exits 1 with a reason, prints nothing and changes nothing:
every entry under the world's base outside a ``.git`` (a file's bytes, a directory, a link not followed), the target's
git common directory but its ``index`` files (the target's ``git status`` is compared instead), and the ``HEAD`` and the
status of the checkout the case names.

Run: ``python scripts/run_tests.py src/payload/test/test_install_mode_companion.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import contextlib
import functools
import importlib.util
import inspect
import io
import itertools
import json
import logging
import os
import re
import shutil
import stat
import string
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, FrozenSet, Iterable, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

import hypothesis
import pytest
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
SCRIPT = SCRIPTS_DIR / "install_mode.py"
SETTINGS_SCRIPT = SCRIPTS_DIR / "framework_settings.py"
SEMAPHORE_SCRIPT = SCRIPTS_DIR / "suite_semaphore.py"
MISSING_FILE = "{path} is not a file"
LOADED_NAME_PREFIX = "install_mode_companion_under_test_"
SETTINGS_NAME_PREFIX = "framework_settings_companion_under_test_"
SEMAPHORE_NAME_PREFIX = "suite_semaphore_companion_under_test_"
_LOAD_COUNT = itertools.count()

# --- Bounds, encodings and the children -----------------------------------------------------------------------------
CHILD_TIMEOUT_SECONDS = 120
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
NO_OUTPUT = ""
JSON_INDENT = 2
COMMAND_FLAG = "-c"
DIRECTORY_FLAG = "-C"
GIT_VARIABLE_PREFIX = "GIT_"

# --- The script's exit statuses (design D5) -------------------------------------------------------------------------
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_NOT_PUSHED = 3
EXIT_NOT_BOUND = 10

# --- The names this module reads, each only after an `assert hasattr` -----------------------------------------------
NAME_MAIN = "main"
#: Design D5's bounded wait for `companion.lock`, in seconds, read by the script when it waits.
NAME_LOCK_WAIT = "LOCK_WAIT_SECONDS"
SHORT_LOCK_WAIT_SECONDS = 1.0
#: Issue #174 design D3 (task 1.4): the record writer and its keywords.
NAME_WRITE_ROOT_RECORD = "write_root_record"
KEYWORD_START = "start"
KEYWORD_ROOT = "root"
WRITER_KEYWORDS = (KEYWORD_START, KEYWORD_ROOT)
NAME_TRY_LOCK = "try_lock"
NAME_UNLOCK = "unlock"

# --- The command line (design D5) -----------------------------------------------------------------------------------
CMD_COMPANION = "companion"
CMD_SHOW = "show"
CMD_COMMIT = "commit"
OPTION_MESSAGE_FILE = "--message-file"
OPTION_SPEC = "--spec"
OPTION_TARGET = "--target"
WORD_COMMITTED = "committed"
WORD_PUSHED = "pushed"
WORD_MERGE = "merge"

# --- The records and files (design D3, D5, D6 step 4, D7 and D8) ----------------------------------------------------
ROOT_RECORD_FILENAME = "framework-root.json"
ROOT_MEMBER = "root"
LOCK_FILENAME = "companion.lock"
LOCK_FILE_MODE = 0o600
TARGET_RECORD_FILENAME = "target.json"
FIELD_TARGET = "target"
FIELD_REF = "ref"
FIELD_COMMIT = "commit"
FIELD_UPDATE = "update"
FIELD_MODE = "mode"
FIELD_HOST = "host"
HEADS_PREFIX = "refs/heads/"
SPECS_DIR = ".claude/specs"
SPEC_SLUG = "issue-1-a"
OTHER_SPEC_SLUG = "issue-9-other"
SPEC_FILENAME = "requirements.md"
MAP = "docs/forLLMConsumption.md"
LESSONS = "docs/lessons-learned.md"
LEDGER = "docs/findings-ledger.md"
ARCHIVE_KEPT = "docs/archive/findings-ledger-2026-10.md"
ARCHIVE_NEW = "docs/archive/findings-ledger-2026-11.md"
PROJECT_SETTINGS = "config/framework.json"
DELIVERY_SETTINGS = "config/delivery.json"
GITIGNORE = ".gitignore"
GITATTRIBUTES = ".gitattributes"
README = "README.md"
WORK_FILE = "src/feature.py"
#: A path outside every path `companion commit` commits, staged by another session of the clone.
STAGED_ELSEWHERE = "notes/staged-by-another-session.md"

# --- The directories of one world -----------------------------------------------------------------------------------
HOOKS_DIR_NAME = "no-hooks"
TARGET_ORIGIN_DIR_NAME = "target-origin.git"
TARGET_DIR_NAME = "target"
COMPANION_ORIGIN_DIR_NAME = "companion-origin.git"
COMPANION_DIR_NAME = "target-companion"
TEAMMATE_DIR_NAME = "teammate-companion"
OTHER_CLONE_DIR_NAME = "target-b"
LINKED_DIR_NAME = "linked-worktree"
DETACHED_DIR_NAME = "detached-worktree"
MESSAGES_DIR_NAME = "messages"
MESSAGE_FILENAME = "commit-message.txt"
MISSING_COMPANION_DIR_NAME = "no-such-companion"
FEATURE_BRANCH = "issue-1-a"

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: this module's fixtures and the script need it"
GIT_SUCCESS = 0
GIT_MERGE_CONFLICT = 1
TRUNK_BRANCH = "main"
REMOTE_ORIGIN = "origin"
#: Design D5: the merge standard error names after a stopped merge.
MERGE_TO_RESOLVE = f"merge --no-edit refs/remotes/{REMOTE_ORIGIN}/{TRUNK_BRANCH}"
#: Design D7 step 6's push, `git -C P push origin HEAD:refs/heads/<branch>`: the step standard error names on failure.
PUSH_STEP = f"push {REMOTE_ORIGIN} HEAD:{HEADS_PREFIX}{TRUNK_BRANCH}"
#: The hook of `companion-origin.git` that rejects every push (`World.reject_pushes`), and its words on standard error.
PRE_RECEIVE_HOOK = "pre-receive"
PUSH_REJECTION = "the rejecting pre-receive hook of the test refused the push"
REJECTING_HOOK_TEXT = f'#!/bin/sh\necho "{PUSH_REJECTION}" >&2\nexit 1\n'
REJECTING_HOOKS_DIR_NAME = "rejecting-hooks"
#: Design D7 step 6 in a companion on no branch: the reason standard error names, the commit kept.
NO_BRANCH_NOT_PUSHED = "is on no branch, so nothing was merged or pushed"

# --- Contents -------------------------------------------------------------------------------------------------------
CREDENTIALS_IGNORE = "/credentials/"
MACHINE_SETTINGS_IGNORE = "/config/framework.local.json"
AGENT_STATE_IGNORE = "/.claude/agent-state/"
#: Design D6 step 4: the companion's `.gitignore`.
GITIGNORE_LINES = (
    CREDENTIALS_IGNORE,
    MACHINE_SETTINGS_IGNORE,
    AGENT_STATE_IGNORE,
    "/.claude/worktrees/",
    "/venv/",
    "/tmp/",
    "/reports/",
    "__pycache__/",
    "*.py[cod]",
)
#: Design D6 step 4: Part 9's `merge=union` lines, as `.gitattributes`.
GITATTRIBUTES_LINES = (
    "docs/findings-ledger.md merge=union",
    "docs/lessons-learned.md merge=union",
    "docs/archive/*.md merge=union",
)
README_TEXT = "# The target\n"
WORK_TEXT = "VALUE = 1\n"
MAP_HEADING = "# Project map\n\n"
MAP_TEXT = f"{MAP_HEADING}The first text of the map.\n"
MAP_CHANGED = f"{MAP_HEADING}The text of the map this session wrote.\n"
MAP_TEAMMATE = f"{MAP_HEADING}The text of the map the teammate wrote.\n"
MAP_RESOLVED = f"{MAP_HEADING}The text of the map the merge resolves to.\n"
LESSONS_TEXT = "# Lessons learned\n"
LESSONS_CHANGED = f"{LESSONS_TEXT}\n## 2026-12-31 — a lesson of this session\n"
LESSONS_TEAMMATE = f"{LESSONS_TEXT}\n## 2026-12-30 — a lesson of the teammate\n"
LEDGER_TEXT = "# Findings ledger\n\n| Date | Subject | Finding |\n|---|---|---|\n"
OUR_ROW = "| 2026-12-31 | companion | a row of this session |"
THEIR_ROW = "| 2026-12-30 | companion | a row of the teammate |"
LEDGER_OURS = f"{LEDGER_TEXT}{OUR_ROW}\n"
LEDGER_THEIRS = f"{LEDGER_TEXT}{THEIR_ROW}\n"
ARCHIVE_TEXT = "# Archived rows of October\n"
ARCHIVE_NEW_TEXT = "# Archived rows of November\n"
SPEC_TEXT = "# Requirements of issue-1-a\n"
SPEC_CHANGED = f"{SPEC_TEXT}\nA requirement this session changed.\n"
OTHER_SPEC_TEXT = "# Another session's spec\n"
OTHER_SPEC_CHANGED = f"{OTHER_SPEC_TEXT}\nA line another session wrote.\n"
STAGED_TEXT = "# A file another session staged\n"
MESSAGE_TEXT = "Hold the spec of issue-1-a"
NOT_A_RECORD = b"not a root record\n"

# --- The origin URLs of the target (design D8) ----------------------------------------------------------------------
HOST_PATH = "example.invalid/team/target.git"
SCP_PATH = "example.invalid:team/target.git"
#: User information of an http(s) URL: a user and a password, the form a token takes in a clone URL.
USER_INFORMATION = "someone:not-a-token"
SSH_USER = "git"
#: The URL `git remote get-url origin` prints, and the `target` design D8 records for it.
URL_CASES: Tuple[Tuple[str, str, str], ...] = (
    (f"https://{USER_INFORMATION}@{HOST_PATH}", f"https://{HOST_PATH}", "https-user-and-password"),
    (f"ssh://{SSH_USER}@{HOST_PATH}", f"ssh://{HOST_PATH}", "ssh-user"),
    (f"{SSH_USER}@{SCP_PATH}", SCP_PATH, "scp-like-user"),
)

# --- The places and the refusals ------------------------------------------------------------------------------------
PLACE_MAIN = "main-checkout"
PLACE_LINKED = "linked-worktree"
SHOW_PLACES = (PLACE_MAIN, PLACE_LINKED)
RECORD_MISSING_DIRECTORY = "naming-a-missing-directory"
RECORD_NOT_THE_GRAMMAR = "not-the-record-grammar"
UNUSABLE_RECORDS = (RECORD_MISSING_DIRECTORY, RECORD_NOT_THE_GRAMMAR)
#: Design D7 step 2: a `--spec` that is not one spec directory, the spec directories the companion holds for it (so a
#: slug that names one is refused by its form, not by its absence), and the row's id.
SLUG_REFUSALS: Tuple[Tuple[str, Tuple[str, ...], str], ...] = (
    ("a/b", ("a/b",), "a-slash"),
    ("..", (), "dot-dot"),
    ("_workflow", ("_workflow",), "workflow"),
    ("C:", (), "a-drive"),
    ("absent-spec", (), "a-missing-spec"),
)

# --- companion bind (design D5 and D6) ------------------------------------------------------------------------------
CMD_BIND = "bind"
OPTION_PATH = "--path"
WORD_MOVED = "moved"
WORD_COPIED = "copied"
WORD_BOUND = "bound"
WORD_FETCH = "fetch"
NOTHING_TO_COMMIT = "nothing to commit"
PUSHED_LINE = f"{WORD_PUSHED} {TRUNK_BRANCH}"
LINE_WORD_SEPARATOR = " "
#: Design D6 step 5: the bind's commit message, `<target>` the target's `origin` as design D8 gives it.
BIND_MESSAGE = "Hold the work products of {target}"
NAME_FRAMEWORK_SETTINGS = "framework_settings"
NAME_FRAMEWORK_ROOT_ERROR = "FrameworkRootError"
#: The writer `install_mode._write` calls for every file the bind writes (design D6 step 4's copies among them).
NAME_WRITE_ATOMICALLY = "write_atomically"
#: Appended by the read-back row's `write_atomically` to the bytes of the map's copy, so that copy reads back other
#: bytes than the bind gave it.
APPENDED_TO_THE_COPY = b"bytes the test's write appended to the copy\n"
#: Every git call of the script runs through this function, which the batch row wraps to record each `git status`.
NAME_RUN_GIT = "run_git"
#: The most path characters one `git status` of D6 step 5's filter of the paths to commit carries (`listed_paths`).
NAME_ARGUMENT_BUDGET = "ARGUMENT_BUDGET"
GIT_STATUS = "status"
END_OF_OPTIONS = "--"
#: § Error handling's row of a machine file the seeded `.gitignore` does not ignore: the companion keeps that seed.
SEEDED_GITIGNORE_KEPT = f"keeps the seeded {GITIGNORE}"
RECORD_FAILURE_DETAIL = "the root record writer of the test refused to write the record"
HOOK_REFUSAL = "the refusing pre-commit hook of the test stopped the commit"
PRE_COMMIT_HOOK = "pre-commit"
REFUSING_HOOK_TEXT = f'#!/bin/sh\necho "{HOOK_REFUSAL}" >&2\nexit 1\n'
EXECUTABLE_MODE = 0o755
WINDOWS_PLATFORM = "win32"
KIND_JUNCTION = "junction"
KIND_SYMLINK = "symlink"
#: `tree_state`'s value of a link, which it never follows; a directory's value is None.
LINK_MARK = b"\0a link, not followed\0"

# --- The stage-1 install (issue #177 design D2 and D3) and what the bind takes of it (design D6 step 3) -------------
MODE_RECORD_FILENAME = "framework-install-mode.json"
MODE_NO_COMMIT = "no-commit"
MODE_COMMITTED = "committed"
INFO_DIR_NAME = "info"
EXCLUDE_FILENAME = "exclude"
GIT_DIR_NAME = ".git"
INDEX_FILENAME = "index"
GIT_SKIPPED: FrozenSet[str] = frozenset({GIT_DIR_NAME})
INDEX_SKIPPED: FrozenSet[str] = frozenset({INDEX_FILENAME})
MARKER = ".claude/FRAMEWORK_COMMIT"
DOCS_DIR = "docs"
ARCHIVE_DIR = "docs/archive"
CONFIG_DIR = "config"
CREDENTIALS_DIR = "credentials"
CREDENTIAL = f"{CREDENTIALS_DIR}/github-pat.txt"
TEAM_TOKEN = f"{CREDENTIALS_DIR}/team-token.txt"
MACHINE_SETTINGS = "config/framework.local.json"
AGENT_STATE_DIR = ".claude/agent-state"
DISPATCHER = ".claude/hooks/hooks.py"
CONTRACT = ".claude/hooks/CONTRACT_VERSION"
RUNTIME_SCRIPT = "scripts/framework_settings.py"
BYTECODE = ".claude/hooks/__pycache__/hooks.cpython-39.pyc"
LOCAL_INSTRUCTIONS = "CLAUDE.local.md"
LOCAL_SETTINGS = ".claude/settings.local.json"
WORKFLOW_FILE = ".claude/specs/_workflow/phase.md"
MAIN_SPEC_SLUG = "feature-a"
DESIGN_FILENAME = "design.md"
DETACHED_SPEC_SLUG = "issue-5-e"
#: The batch row's spec directory of the main checkout: its files' paths, with the bind's others, outgrow one batch.
MANY_SPEC_SLUG = "feature-of-many-files"
MANY_SPEC_FILE_COUNT = 120
MANY_SPEC_FILE_NAME = "part-{index:03d}-of-a-spec-whose-paths-outgrow-one-git-status.md"
MANY_SPEC_TEXT = "# Part {index} of a spec of many files\n"
FIELD_CHECK_INTERVAL = "check_interval_hours"
CHECK_INTERVAL_HOURS = 24
#: Rule 8's exclude lines of the stage-1 install: every path above but the spec directories, which `/.claude` hides.
STAGE_ONE_EXCLUDES = (
    "/.claude",
    f"/{LOCAL_INSTRUCTIONS}",
    f"/{RUNTIME_SCRIPT}",
    f"/{PROJECT_SETTINGS}",
    f"/{DELIVERY_SETTINGS}",
    f"/{MACHINE_SETTINGS}",
    f"/{MAP}",
    f"/{LESSONS}",
    f"/{LEDGER}",
    f"/{ARCHIVE_DIR}",
    f"/{CREDENTIALS_DIR}",
    "__pycache__/",
)
#: Part of each case's text: the path a refusal of an ignore rule names (design D6 step 2).
CREDENTIALS_NAMED = f"{CREDENTIALS_DIR}/"
AGENT_STATE_NAMED = f"{AGENT_STATE_DIR}/"
TEAM_TOKEN_IGNORES = ("/credentials/*", f"!/{TEAM_TOKEN}")

# --- The directories of a bind row -----------------------------------------------------------------------------------
#: A part ending in a space: a real directory only where the host can make one (not Windows, whose path normalisation
#: drops the space, so there the path names no directory once it is resolved).
SPACED_COMPANION_DIR_NAME = "spaced-companion "
#: A companion directory whose name holds `test_framework_settings.py` `EXAMPLE_NON_ASCII`'s letter, outside the
#: printable ASCII the root record holds (#182 D1), so `refuse_root` refuses the path (design D6 step 2).
NON_ASCII_COMPANION_DIR_NAME = "caf\u00e9-companion"
PLAIN_DIR_NAME = "plain-directory"
NOTE_FILENAME = "note.md"
OTHER_COMPANION_DIR_NAME = "other-companion"
SUBDIRECTORY_NAME = "sub"
COMPANION_WORKTREE_DIR_NAME = "companion-worktree"
COMPANION_WORKTREE_BRANCH = "companion-branch"
NESTED_COMPANION_DIR_NAME = "nested-companion"
OUTSIDE_CREDENTIALS_DIR_NAME = "outside-credentials"
REFUSING_HOOKS_DIR_NAME = "refusing-hooks"
MISSING_ORIGIN_DIR_NAME = "no-such-origin.git"
NO_EXCLUDES_FILENAME = "no-excludes"
NOTE_TEXT = "# A file of a directory the bind is pointed at\n"
COMPANION_README_TEXT = "# The companion's own file\n"
TEAM_TOKEN_TEXT = "not-a-real-team-token\n"
DETACHED_SPEC_TEXT = "# Requirements of a checkout on no branch\n"

# --- The companion's name (issue #186 design C1 and § Data) ---------------------------------------------------------
#: The design `require` names for a missing name: issue #174's for its rows, issue #186's for the rows of C1.
DESIGN_COMMANDS = "issue #174 design D5"
DESIGN_COMPANION_NAME = "issue #186 design C1"
NAME_CLONE = "Clone"
NAME_COMPANION_ERROR = "CompanionError"
NAME_BOUND_COMPANION = "bound_companion"
NAME_REMOTE_LOCATION_CLASS = "RemoteLocation"
NAME_REMOTE_LOCATION = "remote_location"
NAME_COMPANION_LOCATION = "companion_location"
NAME_COMPANION_ORIGIN_ERROR = "CompanionOriginError"
#: `main` and C1's five names, each asserted by every row of C1 before it reads one.
COMPANION_NAME_NAMES = (
    NAME_MAIN,
    NAME_BOUND_COMPANION,
    NAME_REMOTE_LOCATION_CLASS,
    NAME_REMOTE_LOCATION,
    NAME_COMPANION_LOCATION,
    NAME_COMPANION_ORIGIN_ERROR,
)
#: C1's three problems of `CompanionOriginError`.
PROBLEM_NOT_THE_TOP = "it is not the top of a git checkout"
PROBLEM_NO_ORIGIN = "it has no origin"
PROBLEM_NO_REPOSITORY = "its origin names no repository"
ORIGIN_PROBLEMS = (PROBLEM_NOT_THE_TOP, PROBLEM_NO_ORIGIN, PROBLEM_NO_REPOSITORY)
USER_PASSWORD_SEPARATOR = ":"
#: The password of `USER_INFORMATION`: no message may hold it either.
USER_PASSWORD = USER_INFORMATION.partition(USER_PASSWORD_SEPARATOR)[2]
#: An https origin of one part, holding user information: § Data names no repository for it.
ONE_PART_URL = f"https://{USER_INFORMATION}@example.invalid/target.git"
#: § Data's scheme (`install_mode.URL_SCHEME_RE`, written here as this module reads it) and the scp form's drive prefix.
GRAMMAR_SCHEME_RE = re.compile(pattern=r"[A-Za-z][A-Za-z0-9+.-]*://", flags=re.ASCII)
DRIVE_PREFIX_RE = re.compile(pattern=r"[A-Za-z]:", flags=re.ASCII)
SCHEME_END = "://"
AUTHORITY_END_CHARACTERS = "/?#"
PATH_END_CHARACTERS = "?#"
USER_INFORMATION_END = "@"
PORT_START = ":"
SCP_PATH_START = ":"
PATH_SEPARATOR = "/"
GIT_SUFFIX = ".git"
#: The parts § Data refuses, and the fewest parts it names a repository by.
NOT_NAMES: Tuple[str, ...] = ("", ".", "..")
MINIMUM_PARTS = 2
#: The drawn texts' alphabets: no host and no part holds `USER_MARK`, which ends every drawn user, so an answer that
#: holds the user information is seen.
NAME_ALPHABET = f"{string.ascii_letters}{string.digits}-_."
HOST_ALPHABET = f"{string.ascii_letters}{string.digits}-."
USER_ALPHABET = f"{string.ascii_letters}{string.digits}-._@"
PASSWORD_ALPHABET = f"{USER_ALPHABET}{USER_PASSWORD_SEPARATOR}"
USER_MARK = "~"
KNOWN_SCHEMES = ("https", "http", "ssh", "git", "git+ssh", "file", "HTTPS", "Ssh")
SCHEME_NAME_PATTERN = r"[A-Za-z][A-Za-z0-9+.-]{0,6}"
PORT_PATTERN = r"[0-9]{1,5}"
#: A local path starts with one of these, or with a drive letter, `:` and one of `DRIVE_SEPARATORS`.
LOCAL_PREFIXES = ("/", "./", "../", "")
DRIVE_SEPARATORS = ("/", "\\", "")
DRIVE_LETTERS = tuple(string.ascii_letters)
NAME_MAX_SIZE = 8
HOST_MAX_SIZE = 12
USER_MAX_SIZE = 6
PARTS_MAX_SIZE = 4
#: `remote_location` starts no process, so the property draws many origins.
GRAMMAR_EXAMPLE_COUNT = 300


# --- Values the test computes itself --------------------------------------------------------------------------------


def encoded(*, text: str) -> bytes:
    return text.encode(encoding=TEXT_ENCODING)


def one_line(*, text: str) -> str:
    return f"{text}{LINE_FEED}"


def lines_text(*, lines: Sequence[str]) -> str:
    return NO_OUTPUT.join(one_line(text=line) for line in lines)


def json_text(*, document: object) -> str:
    """`document` as JSON, indent 2, and a line feed."""
    return one_line(text=json.dumps(obj=document, indent=JSON_INDENT))


def spec_file(*, slug: str) -> str:
    return f"{SPECS_DIR}/{slug}/{SPEC_FILENAME}"


def target_record_file(*, slug: str) -> str:
    return f"{SPECS_DIR}/{slug}/{TARGET_RECORD_FILENAME}"


def committed_and_pushed(*, commit: str) -> str:
    """Design D5's standard output of a commit that was pushed: `committed <commit>`, then `pushed <branch>`."""
    return lines_text(lines=(f"{WORD_COMMITTED} {commit}", f"{WORD_PUSHED} {TRUNK_BRANCH}"))


def committed_only(*, commit: str) -> str:
    """Design D5's standard output of a commit kept and not pushed (exit 3): `committed <commit>` alone."""
    return one_line(text=f"{WORD_COMMITTED} {commit}")


PROJECT_SETTINGS_TEXT = json_text(document={FIELD_UPDATE: {FIELD_MODE: "ask"}})
PROJECT_SETTINGS_CHANGED = json_text(document={FIELD_UPDATE: {FIELD_MODE: "off"}})
DELIVERY_SETTINGS_TEXT = json_text(document={FIELD_HOST: "github"})
DELIVERY_SETTINGS_CHANGED = json_text(document={FIELD_HOST: "gitlab"})
PRIOR_TARGET_RECORD = json_text(
    document={FIELD_TARGET: "an earlier target", FIELD_REF: f"{HEADS_PREFIX}earlier", FIELD_COMMIT: "an earlier commit"}
)
#: The companion's first commit: design D6 step 4's two files, every work product `companion commit` commits, and a
#: spec of another session.
COMPANION_FILES: Mapping[str, str] = {
    GITIGNORE: lines_text(lines=GITIGNORE_LINES),
    GITATTRIBUTES: lines_text(lines=GITATTRIBUTES_LINES),
    MAP: MAP_TEXT,
    LESSONS: LESSONS_TEXT,
    LEDGER: LEDGER_TEXT,
    ARCHIVE_KEPT: ARCHIVE_TEXT,
    PROJECT_SETTINGS: PROJECT_SETTINGS_TEXT,
    DELIVERY_SETTINGS: DELIVERY_SETTINGS_TEXT,
    spec_file(slug=OTHER_SPEC_SLUG): OTHER_SPEC_TEXT,
}
#: The commit row's change of each of the map, the lessons, the ledger, a `docs/archive/` file (a new one),
#: `config/framework.json` and `config/delivery.json`.
MEMORY_CHANGES: Mapping[str, str] = {
    MAP: MAP_CHANGED,
    LESSONS: LESSONS_CHANGED,
    LEDGER: LEDGER_OURS,
    ARCHIVE_NEW: ARCHIVE_NEW_TEXT,
    PROJECT_SETTINGS: PROJECT_SETTINGS_CHANGED,
    DELIVERY_SETTINGS: DELIVERY_SETTINGS_CHANGED,
}


def spec_dir(*, slug: str) -> str:
    return f"{SPECS_DIR}/{slug}"


def gitignore_text(*, without: str, added: Sequence[str] = ()) -> str:
    """Design D6 step 4's `.gitignore` without the line `without`, then the lines `added`."""
    return lines_text(lines=[*(line for line in GITIGNORE_LINES if line != without), *added])


#: The work products of the main checkout (design D6 step 3: moved, committed).
WORK_PRODUCTS: Mapping[str, str] = {
    MARKER: "0123456789abcdef0123456789abcdef01234567 2026-12-01 v2026.12.01\n",
    PROJECT_SETTINGS: PROJECT_SETTINGS_TEXT,
    DELIVERY_SETTINGS: DELIVERY_SETTINGS_TEXT,
    MAP: MAP_TEXT,
    LESSONS: LESSONS_TEXT,
    LEDGER: LEDGER_TEXT,
    ARCHIVE_KEPT: ARCHIVE_TEXT,
}
#: The spec directory of the main checkout, two files (moved as one, with its `target.json`).
MAIN_SPEC_FILES: Mapping[str, str] = {
    spec_file(slug=MAIN_SPEC_SLUG): "# Requirements of feature-a\n",
    f"{spec_dir(slug=MAIN_SPEC_SLUG)}/{DESIGN_FILENAME}": "# Design of feature-a\n",
}
#: The spec directory of the linked worktree on `FEATURE_BRANCH`.
WORKTREE_SPEC_FILES: Mapping[str, str] = {spec_file(slug=SPEC_SLUG): SPEC_TEXT}
#: The batch row's spec directory of the main checkout (`MANY_SPEC_SLUG`), each file's text naming its index.
MANY_SPEC_FILES: Mapping[str, str] = {
    f"{spec_dir(slug=MANY_SPEC_SLUG)}/{MANY_SPEC_FILE_NAME.format(index=index)}": MANY_SPEC_TEXT.format(index=index)
    for index in range(MANY_SPEC_FILE_COUNT)
}
#: The machine files (moved, ignored, never committed).
MACHINE_FILES: Mapping[str, str] = {
    CREDENTIAL: "not-a-real-token\n",
    MACHINE_SETTINGS: json_text(document={FIELD_UPDATE: {FIELD_CHECK_INTERVAL: CHECK_INTERVAL_HOURS}}),
}
#: The runtime (copied where the companion holds no dispatcher, committed; the target keeps it).
RUNTIME_FILES: Mapping[str, str] = {
    DISPATCHER: "# the dispatcher of the target's stage-1 install\n",
    CONTRACT: "7\n",
    RUNTIME_SCRIPT: "# the settings accessor of the target's stage-1 install\n",
}
COMPANION_DISPATCHER_TEXT = "# the dispatcher the companion already holds\n"
#: What the bind never takes: the stage-1 carrier, `_workflow` and a `__pycache__` file.
STAYING_FILES: Mapping[str, str] = {
    LOCAL_INSTRUCTIONS: "# The root instructions of the stage-1 install\n",
    LOCAL_SETTINGS: json_text(document={}),
    WORKFLOW_FILE: "# The workflow's own file\n",
    BYTECODE: "not compiled code\n",
}
MOVED_FROM_MAIN: Mapping[str, str] = {**WORK_PRODUCTS, **MAIN_SPEC_FILES, **MACHINE_FILES}
#: Every file the bind commits from the target into an empty companion, with its text.
COMMITTED_FILES: Mapping[str, str] = {**WORK_PRODUCTS, **MAIN_SPEC_FILES, **WORKTREE_SPEC_FILES, **RUNTIME_FILES}
#: The tree of the bind's commit in an empty companion: the files above, each moved spec's `target.json`, and the
#: seeded `.gitignore` and `.gitattributes`.
BIND_TREE: Tuple[str, ...] = tuple(
    sorted(
        (
            *COMMITTED_FILES,
            target_record_file(slug=MAIN_SPEC_SLUG),
            target_record_file(slug=SPEC_SLUG),
            GITIGNORE,
            GITATTRIBUTES,
        )
    )
)
#: The `moved` lines of a bind of the whole stage-1 install: each work product and machine file, each spec directory.
BIND_MOVED: FrozenSet[str] = frozenset(
    (*WORK_PRODUCTS, *MACHINE_FILES, spec_dir(slug=MAIN_SPEC_SLUG), spec_dir(slug=SPEC_SLUG))
)
BIND_COPIED: FrozenSet[str] = frozenset(RUNTIME_FILES)
NOTHING: FrozenSet[str] = frozenset()
#: The directories of the main checkout the deletes empty (design D6 step 7).
EMPTIED_DIRECTORIES = (DOCS_DIR, ARCHIVE_DIR, CONFIG_DIR, CREDENTIALS_DIR, spec_dir(slug=MAIN_SPEC_SLUG))
CREDENTIALS_UNIGNORED = gitignore_text(without=CREDENTIALS_IGNORE)
MACHINE_SETTINGS_UNIGNORED = gitignore_text(without=MACHINE_SETTINGS_IGNORE)
AGENT_STATE_UNIGNORED = gitignore_text(without=AGENT_STATE_IGNORE)
TEAM_TOKEN_NEGATED = gitignore_text(without=CREDENTIALS_IGNORE, added=TEAM_TOKEN_IGNORES)
#: A line of the text of each of the two conflicting paths, in the target and in the companion: never printed (AC-5.2).
CONFLICT_CONTENTS = (MAP_TEXT.splitlines()[-1], MAP_CHANGED.splitlines()[-1], LEDGER_TEXT.splitlines()[-2], OUR_ROW)


# --- Files and the children -----------------------------------------------------------------------------------------


def write_text(*, path: Path, text: str) -> None:
    """Write `text` as UTF-8 exactly (no newline translation), creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=encoded(text=text))


def write_files(*, root: Path, files: Mapping[str, str]) -> None:
    for relative, text in files.items():
        write_text(path=root / relative, text=text)


def environment_without_git_variables() -> Dict[str, str]:
    """This process's environment without any `GIT_` variable (a `GIT_DIR` set by a hook that runs the suite would
    otherwise point a fixture's git at that hook's repository)."""
    return {name: value for name, value in os.environ.items() if not name.upper().startswith(GIT_VARIABLE_PREFIX)}


def identity_options(*, hooks: Path) -> List[str]:
    """The options of `test_framework_update_check_e2e.py` `UpdateProject.identity`: hooks off, a fixed user, no
    signing of a commit or a tag, no newline conversion, `main`."""
    options = (
        f"core.hooksPath={hooks.as_posix()}",
        "user.name=test",
        "user.email=test@example.invalid",
        "commit.gpgsign=false",
        "tag.gpgsign=false",
        "tag.forceSignAnnotated=false",
        "core.autocrlf=false",
        f"init.defaultBranch={TRUNK_BRANCH}",
    )
    return [part for option in options for part in (COMMAND_FLAG, option)]


def describe(*, completed: subprocess.CompletedProcess[bytes]) -> str:
    out = completed.stdout.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    err = completed.stderr.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    return f"{completed.args}: exit {completed.returncode}\n--- stdout\n{out}\n--- stderr\n{err}"


class Git:
    """The fixture's git: each call `-C` its own repository, with `identity_options`, bounded, no input."""

    def __init__(self, *, hooks: Path) -> None:
        self.hooks = hooks

    def run(self, *, repository: Path, args: Sequence[str]) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            args=[GIT_PROGRAM, DIRECTORY_FLAG, str(repository), *identity_options(hooks=self.hooks), *args],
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

    def lines(self, *, repository: Path, args: Sequence[str]) -> List[str]:
        return [line for line in self.text(repository=repository, args=args).splitlines() if line]

    def succeeds(self, *, repository: Path, args: Sequence[str]) -> bool:
        return self.run(repository=repository, args=args).returncode == GIT_SUCCESS


@dataclass(frozen=True)
class Snapshot:
    """The companion's `HEAD` and the branch `companion-origin.git` holds, before a command runs."""

    head: str
    tip: str


class World:
    """One row's repositories under its base directory: the target clone and its bare `origin`, the companion
    checkout beside it and its bare `origin`, the clone bound to the companion."""

    def __init__(self, *, base: Path) -> None:
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        self.base = base.resolve()
        self.hooks = self.base / HOOKS_DIR_NAME
        self.hooks.mkdir(parents=True, exist_ok=True)
        self.git = Git(hooks=self.hooks)
        self.target_origin = self.base / TARGET_ORIGIN_DIR_NAME
        self.target = self.base / TARGET_DIR_NAME
        self.companion_origin = self.base / COMPANION_ORIGIN_DIR_NAME
        self.companion = self.base / COMPANION_DIR_NAME

    # --- Building ---------------------------------------------------------------------------------------------------

    def build(self, *, settings: ModuleType) -> World:
        """The target's one commit pushed to its bare `origin`; the companion's first commit (`COMPANION_FILES`)
        pushed to its own; the clone bound to the companion by `write_root_record`."""
        self._bare(path=self.target_origin)
        self._repository(path=self.target)
        self.commit_in(checkout=self.target, files={README: README_TEXT}, message="the target's own files")
        self._publish(checkout=self.target, origin=self.target_origin)
        self._bare(path=self.companion_origin)
        self._repository(path=self.companion)
        self.configure(checkout=self.companion)
        self.commit_in(checkout=self.companion, files=COMPANION_FILES, message="the companion's first files")
        self._publish(checkout=self.companion, origin=self.companion_origin)
        self.bind(settings=settings, start=self.target)
        return self

    def _bare(self, *, path: Path) -> None:
        path.mkdir(parents=True)
        self.git.text(repository=path, args=["init", "-q", "--bare", "-b", TRUNK_BRANCH])

    def _repository(self, *, path: Path) -> None:
        path.mkdir(parents=True)
        self.git.text(repository=path, args=["init", "-q", "-b", TRUNK_BRANCH])

    def _publish(self, *, checkout: Path, origin: Path) -> None:
        self.git.text(repository=checkout, args=["remote", "add", REMOTE_ORIGIN, origin.as_posix()])
        self.git.text(repository=checkout, args=["push", "-q", "-u", REMOTE_ORIGIN, TRUNK_BRANCH])

    def configure(self, *, checkout: Path) -> None:
        """Design § Testing strategy: a companion checkout's own committer, no signing and no hooks, by `git config`,
        since the script's git keeps the host's configuration."""
        settings = (
            ("user.name", "test"),
            ("user.email", "test@example.invalid"),
            ("commit.gpgSign", "false"),
            ("core.hooksPath", self.hooks.as_posix()),
        )
        for name, value in settings:
            self.git.text(repository=checkout, args=["config", name, value])

    def bind(self, *, settings: ModuleType, start: Path) -> Path:
        """The clone of `start` bound to the companion: issue #174 task 1.4's `write_root_record`."""
        return Path(settings.write_root_record(start=start, root=self.companion))

    def clone(self, *, origin: Path, name: str) -> Path:
        """A new clone of `origin` in the directory `name` of the base."""
        path = self.base / name
        path.mkdir(parents=True)
        self.git.text(repository=path, args=["clone", "-q", origin.as_posix(), "."])
        return path

    def teammate(self) -> Path:
        """A second checkout of `companion-origin.git`, configured as a companion checkout is."""
        path = self.clone(origin=self.companion_origin, name=TEAMMATE_DIR_NAME)
        self.configure(checkout=path)
        return path

    def reject_pushes(self) -> Path:
        """`companion-origin.git`'s `core.hooksPath` (by `git config` in that bare repository, which its own
        `receive-pack` reads) naming a directory whose `pre-receive` prints `PUSH_REJECTION` on standard error and
        exits 1, so the origin rejects every push; the directory."""
        directory = self.base / REJECTING_HOOKS_DIR_NAME
        hook = directory / PRE_RECEIVE_HOOK
        write_text(path=hook, text=REJECTING_HOOK_TEXT)
        hook.chmod(mode=EXECUTABLE_MODE)
        self.git.text(repository=self.companion_origin, args=["config", "core.hooksPath", directory.as_posix()])
        return directory

    def linked_worktree(self, *, name: str, branch: Optional[str]) -> Path:
        """A linked worktree of the target in the directory `name` of the base: on a new `branch` from `main`, or
        detached at `main` where `branch` is None."""
        path = self.base / name
        mode = ["-b", branch] if branch is not None else ["--detach"]
        self.git.text(repository=self.target, args=["worktree", "add", "--quiet", *mode, path.as_posix()])
        return path

    # --- Writing ----------------------------------------------------------------------------------------------------

    def stage(self, *, checkout: Path, files: Mapping[str, str]) -> None:
        write_files(root=checkout, files=files)
        self.git.text(repository=checkout, args=["add", "--", *files])

    def commit_in(self, *, checkout: Path, files: Mapping[str, str], message: str) -> str:
        """`files` written, added and committed in `checkout`; the commit's name."""
        self.stage(checkout=checkout, files=files)
        self.git.text(repository=checkout, args=["commit", "-q", "-m", message])
        return self.head(repository=checkout)

    def push_from(self, *, checkout: Path, files: Mapping[str, str], message: str) -> str:
        """A commit of `files` in `checkout`, pushed to its `origin`'s `main`; the commit's name."""
        commit = self.commit_in(checkout=checkout, files=files, message=message)
        self.git.text(repository=checkout, args=["push", "-q", REMOTE_ORIGIN, TRUNK_BRANCH])
        return commit

    def start_conflicting_merge(self, *, checkout: Path) -> None:
        """A merge by hand of the fetched `main` that stops on a conflict, leaving `MERGE_HEAD` (D9 Step 5)."""
        self.git.text(repository=checkout, args=["fetch", "-q", REMOTE_ORIGIN])
        remote_branch = f"refs/remotes/{REMOTE_ORIGIN}/{TRUNK_BRANCH}"
        stopped = self.git.run(repository=checkout, args=[WORD_MERGE, "--no-edit", remote_branch])
        assert stopped.returncode == GIT_MERGE_CONFLICT, (
            f"the fixture's merge did not stop: {describe(completed=stopped)}"
        )
        assert self.merge_in_progress(repository=checkout), f"{checkout}: the fixture's merge left no MERGE_HEAD"

    def message_file(self) -> Path:
        """`--message-file`: `MESSAGE_TEXT` and a line feed, outside the target and the companion."""
        path = self.base / MESSAGES_DIR_NAME / MESSAGE_FILENAME
        write_text(path=path, text=one_line(text=MESSAGE_TEXT))
        return path

    # --- Reading ----------------------------------------------------------------------------------------------------

    def common(self, *, checkout: Path) -> Path:
        """What `git rev-parse --git-common-dir` names for `checkout`, resolved."""
        answer = self.git.text(repository=checkout, args=["rev-parse", "--git-common-dir"])
        return (checkout / answer).resolve()

    def record_path(self, *, checkout: Path) -> Path:
        """The root record of `checkout`'s clone: `framework-root.json` in its git common directory."""
        return self.common(checkout=checkout) / ROOT_RECORD_FILENAME

    def recorded_root(self) -> str:
        """The checkout the target's root record holds, as the record holds it."""
        document = json.loads(s=self.record_path(checkout=self.target).read_text(encoding=TEXT_ENCODING))
        return str(document[ROOT_MEMBER])

    def head(self, *, repository: Path) -> str:
        return self.git.text(repository=repository, args=["rev-parse", "HEAD"])

    def parent(self, *, commit: str) -> str:
        """The first parent of `commit` in the companion."""
        return self.git.text(repository=self.companion, args=["rev-parse", f"{commit}^1"])

    def tip(self) -> str:
        """The commit `companion-origin.git`'s `main` names."""
        return self.git.text(repository=self.companion_origin, args=["rev-parse", f"{HEADS_PREFIX}{TRUNK_BRANCH}"])

    def snapshot(self) -> Snapshot:
        return Snapshot(head=self.head(repository=self.companion), tip=self.tip())

    def origin_url(self, *, checkout: Path) -> str:
        return self.git.text(repository=checkout, args=["remote", "get-url", REMOTE_ORIGIN])

    def committed_paths(self, *, commit: str) -> List[str]:
        """The paths a commit of the companion that is not a merge changes, sorted."""
        return sorted(
            self.git.lines(repository=self.companion, args=["diff-tree", "--no-commit-id", "--name-only", "-r", commit])
        )

    def commit_message(self, *, commit: str) -> str:
        return self.git.text(repository=self.companion, args=["log", "-1", "--format=%B", commit])

    def blob(self, *, repository: Path, name: str) -> bytes:
        """The exact bytes `git show <name>` prints: a blob of a commit (`<commit>:<path>`) or of the index
        (`:<path>`)."""
        return self.git.output(repository=repository, args=["show", name])

    def staged(self) -> List[str]:
        """The paths the companion's index holds apart from `HEAD`, sorted."""
        return sorted(self.git.lines(repository=self.companion, args=["diff", "--cached", "--name-only"]))

    def merge_in_progress(self, *, repository: Path) -> bool:
        return self.git.succeeds(repository=repository, args=["rev-parse", "-q", "--verify", "MERGE_HEAD"])

    def is_ancestor(self, *, ancestor: str, descendant: str) -> bool:
        return self.git.succeeds(repository=self.companion, args=["merge-base", "--is-ancestor", ancestor, descendant])

    def target_records(self, *, roots: Sequence[Path]) -> List[Path]:
        """Every `target.json` under the companion and under each of `roots`."""
        return [path for root in (self.companion, *roots) for path in root.rglob(pattern=TARGET_RECORD_FILENAME)]

    def read_target_record(self, *, commit: str, slug: str) -> Dict[str, object]:
        """Design D8's record of the spec `slug` in `commit` (`git show <commit>:.claude/specs/<slug>/target.json`):
        one JSON object, indent 2 and a line feed."""
        data = self.blob(repository=self.companion, name=f"{commit}:{target_record_file(slug=slug)}")
        document = json.loads(s=data.decode(encoding=TEXT_ENCODING))
        assert isinstance(document, dict), f"{TARGET_RECORD_FILENAME} holds no JSON object: {data!r}"
        assert data == encoded(text=json_text(document=document)), (
            f"{TARGET_RECORD_FILENAME} is not one JSON object, indent 2, and a line feed: {data!r}"
        )
        return document

    def head_or_none(self, *, repository: Path) -> Optional[str]:
        """The commit `HEAD` names in `repository`; None on an unborn branch."""
        asked = self.git.run(repository=repository, args=["rev-parse", "-q", "--verify", "HEAD"])
        if asked.returncode != GIT_SUCCESS:
            return None
        return asked.stdout.decode(encoding=TEXT_ENCODING).strip()

    def tree(self, *, commit: str) -> List[str]:
        """Every path of the tree of `commit` in the companion, sorted."""
        return sorted(self.git.lines(repository=self.companion, args=["ls-tree", "-r", "--name-only", commit]))

    def every_committed_path(self) -> Set[str]:
        """Every path of the tree of every commit the companion's refs reach (its own and its origin's)."""
        commits = self.git.lines(repository=self.companion, args=["rev-list", "--all"])
        return {path for commit in commits for path in self.tree(commit=commit)}

    def blob_differences(self, *, commit: str, files: Mapping[str, str]) -> List[str]:
        """Each of `files` whose blob in `commit` of the companion is missing or is not exactly its text."""
        differing: List[str] = []
        for relative, text in files.items():
            shown = self.git.run(repository=self.companion, args=["show", f"{commit}:{relative}"])
            if shown.returncode != GIT_SUCCESS or shown.stdout != encoded(text=text):
                differing.append(relative)
        return differing

    def status(self, *, repository: Path) -> str:
        """`git status --porcelain --untracked-files=all` in `repository`, run with `--no-optional-locks`, so this
        read never refreshes an index."""
        return self.git.text(
            repository=repository, args=["--no-optional-locks", "status", "--porcelain", "--untracked-files=all"]
        )


# --- Loading and running --------------------------------------------------------------------------------------------


def require(*, module: ModuleType, names: Sequence[str], design: str = DESIGN_COMMANDS) -> None:
    """Each of `names` is defined by `module`; a missing one fails an assertion naming it and `design`."""
    for name in names:
        assert hasattr(module, name), f"{module.__name__} defines no {name} ({design})"


def load_by_path(
    *, location: Path, names: Sequence[str], monkeypatch: pytest.MonkeyPatch, design: str = DESIGN_COMMANDS
) -> ModuleType:
    """The module at `location`, loaded afresh under a name of its own that `sys.modules` holds until `monkeypatch`
    is undone (`dataclasses._is_type`, Python 3.14, reads a class's module from there), with each of `names`
    asserted; copied from `test_install_mode.py`, `design` naming the design of a missing name."""
    name = f"{LOADED_NAME_PREFIX}{next(_LOAD_COUNT)}"
    spec = importlib.util.spec_from_file_location(name=name, location=location)
    assert spec is not None and spec.loader is not None, f"{location} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    spec.loader.exec_module(module=module)
    require(module=module, names=names, design=design)
    return module


def load_script(
    *, monkeypatch: pytest.MonkeyPatch, names: Sequence[str] = (NAME_MAIN,), design: str = DESIGN_COMMANDS
) -> ModuleType:
    assert SCRIPT.is_file(), MISSING_FILE.format(path=SCRIPT)
    return load_by_path(location=SCRIPT, names=names, monkeypatch=monkeypatch, design=design)


def load_unregistered(*, location: Path, prefix: str) -> ModuleType:
    """The module at `location`, loaded afresh by path and not registered in `sys.modules`."""
    assert location.is_file(), MISSING_FILE.format(path=location)
    spec = importlib.util.spec_from_file_location(name=f"{prefix}{next(_LOAD_COUNT)}", location=location)
    assert spec is not None and spec.loader is not None, f"{location} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    spec.loader.exec_module(module=module)
    return module


def load_settings() -> ModuleType:
    """`framework_settings.py`, with issue #174 design D3's `write_root_record(*, start, root)` asserted."""
    module = load_unregistered(location=SETTINGS_SCRIPT, prefix=SETTINGS_NAME_PREFIX)
    assert hasattr(module, NAME_WRITE_ROOT_RECORD), f"{SETTINGS_SCRIPT} defines no {NAME_WRITE_ROOT_RECORD}"
    parameters = inspect.signature(obj=getattr(module, NAME_WRITE_ROOT_RECORD)).parameters
    for keyword in WRITER_KEYWORDS:
        assert keyword in parameters and parameters[keyword].kind is inspect.Parameter.KEYWORD_ONLY, (
            f"{NAME_WRITE_ROOT_RECORD} takes no keyword-only {keyword}: {list(parameters)}"
        )
    return module


def load_semaphore() -> ModuleType:
    module = load_unregistered(location=SEMAPHORE_SCRIPT, prefix=SEMAPHORE_NAME_PREFIX)
    for name in (NAME_TRY_LOCK, NAME_UNLOCK):
        assert hasattr(module, name), f"{SEMAPHORE_SCRIPT} defines no {name}"
    return module


@contextlib.contextmanager
def held_lock(*, semaphore: ModuleType, path: Path) -> Iterator[None]:
    """`path`, held by this process with `suite_semaphore.try_lock` until the block ends."""
    descriptor = os.open(path=str(path), flags=os.O_RDWR | os.O_CREAT, mode=LOCK_FILE_MODE)
    try:
        assert semaphore.try_lock(fd=descriptor), f"the test could not take the free lock file {path}"
        yield
    finally:
        semaphore.unlock(fd=descriptor)
        os.close(fd=descriptor)


def make_world(*, base: Path, settings: Optional[ModuleType] = None) -> World:
    return World(base=base).build(settings=settings if settings is not None else load_settings())


@dataclass(frozen=True)
class Outcome:
    """One in-process run of `main`: its exit code, its standard output and its standard error."""

    code: object
    out: str
    err: str


def run_main(*, module: ModuleType, root: Path, argv: Sequence[str], monkeypatch: pytest.MonkeyPatch) -> Outcome:
    """`main(argv=argv)` in-process with `root` as the working directory: its return value, or the code of the
    `SystemExit` it raises, and what it wrote to standard output and standard error (`test_install_mode.py`
    `run_main`, standard error captured as well)."""
    monkeypatch.chdir(path=root)
    captured = io.StringIO()
    errors = io.StringIO()
    with contextlib.redirect_stdout(new_target=captured), contextlib.redirect_stderr(new_target=errors):
        try:
            code = module.main(argv=list(argv))
        except SystemExit as exit_request:
            code = exit_request.code
    return Outcome(code=code, out=captured.getvalue(), err=errors.getvalue())


def said(*, outcome: Outcome, caplog: pytest.LogCaptureFixture) -> str:
    """Everything a run told about a problem: its standard error and what it logged."""
    return f"{outcome.err}{caplog.text}"


def failed_checks(*, checks: Sequence[Tuple[str, bool]]) -> List[str]:
    """The name of each of a row's `checks` that does not hold, in order: every check is judged before the row
    asserts the list empty once, so a failing row names each check it fails."""
    return [name for name, holds in checks if not holds]


def show_argv() -> List[str]:
    return [CMD_COMPANION, CMD_SHOW]


def commit_argv(*, message: Path, spec: Optional[str], target: Optional[Path]) -> List[str]:
    """`companion commit --message-file FILE [--spec SLUG] [--target CHECKOUT]` (design D5)."""
    argv = [CMD_COMPANION, CMD_COMMIT, OPTION_MESSAGE_FILE, str(message)]
    if spec is not None:
        argv.extend([OPTION_SPEC, spec])
    if target is not None:
        argv.extend([OPTION_TARGET, str(target)])
    return argv


def assert_refused(
    *, world: World, outcome: Outcome, before: Snapshot, caplog: pytest.LogCaptureFixture, roots: Sequence[Path]
) -> None:
    """Design § Error handling: exit 1, the reason on standard error or in the log, nothing on standard output, and
    nothing written: the companion's `HEAD`, its origin's branch and its index as they were, no `target.json` under
    the companion or `roots`."""
    assert (outcome.code, outcome.out) == (EXIT_ERROR, NO_OUTPUT), outcome
    assert said(outcome=outcome, caplog=caplog).strip(), "the refusal names no reason"
    assert world.snapshot() == before, "a refused companion commit changed the companion's HEAD or its origin"
    assert world.staged() == [], "a refused companion commit staged a path"
    assert world.target_records(roots=roots) == [], "a refused companion commit wrote a target.json"


# --- show (AC-1.3, UB-2) --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="place", argvalues=SHOW_PLACES)
def test_show_prints_the_bound_checkout(place: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.3, design D5: with the clone bound, `companion show` exits 0 and prints one line, the checkout as the
    root record holds it, from the target's main checkout and from a linked worktree of it."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    start = world.target if place == PLACE_MAIN else world.linked_worktree(name=LINKED_DIR_NAME, branch=FEATURE_BRANCH)
    recorded = world.recorded_root()
    assert recorded == world.companion.as_posix(), f"the root record holds {recorded!r}"

    outcome = run_main(module=module, root=start, argv=show_argv(), monkeypatch=monkeypatch)

    assert (outcome.code, outcome.out) == (EXIT_OK, one_line(text=recorded)), outcome


def test_show_exits_10_with_no_record(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.3, UB-2, design D5: with no root record, `companion show` exits 10 (`EXIT_NOT_BOUND`) and prints nothing on
    standard output."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    world.record_path(checkout=world.target).unlink()

    outcome = run_main(module=module, root=world.target, argv=show_argv(), monkeypatch=monkeypatch)

    assert (outcome.code, outcome.out) == (EXIT_NOT_BOUND, NO_OUTPUT), outcome


@pytest.mark.parametrize(argnames="kind", argvalues=UNUSABLE_RECORDS)
def test_show_exits_1_with_an_unusable_record(
    kind: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Design § Error handling: a root record naming a directory that does not exist, or text outside the record's
    grammar, makes `companion show` exit 1 with `FrameworkRootError`'s message, which names the record, and print
    nothing on standard output."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    if kind == RECORD_MISSING_DIRECTORY:
        missing = (world.base / MISSING_COMPANION_DIR_NAME).as_posix()
        data = encoded(text=one_line(text=json.dumps(obj={ROOT_MEMBER: missing})))
    else:
        data = NOT_A_RECORD
    world.record_path(checkout=world.target).write_bytes(data=data)
    caplog.clear()

    outcome = run_main(module=module, root=world.target, argv=show_argv(), monkeypatch=monkeypatch)

    assert (outcome.code, outcome.out) == (EXIT_ERROR, NO_OUTPUT), outcome
    assert ROOT_RECORD_FILENAME in said(outcome=outcome, caplog=caplog), "the error does not name the root record"


# --- commit: what is committed, recorded and pushed (AC-2.3, AC-3.1, AC-4.1) ----------------------------------------


def test_commit_holds_the_spec_and_the_changed_memory_files_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.3, AC-3.1, AC-4.1, design D7 and D8: run from the target's main checkout for a linked worktree on its own
    branch and commit, after a change of each of the map, the lessons, the ledger, a `docs/archive/` file,
    `config/framework.json` and `config/delivery.json`, `companion commit --spec` commits the spec, its `target.json`
    and those six files and nothing else, with the message file's text: another spec directory's change stays out and
    a path another session staged stays staged and out. The commit is pushed (`committed <commit>`, `pushed main`), and
    its `target.json` names the origin, `refs/heads/<branch>` and the commit of that worktree."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    worktree = world.linked_worktree(name=LINKED_DIR_NAME, branch=FEATURE_BRANCH)
    work_commit = world.commit_in(checkout=worktree, files={WORK_FILE: WORK_TEXT}, message="the feature's code")
    changes = {
        spec_file(slug=SPEC_SLUG): SPEC_TEXT,
        **MEMORY_CHANGES,
        spec_file(slug=OTHER_SPEC_SLUG): OTHER_SPEC_CHANGED,
    }
    write_files(root=world.companion, files=changes)
    world.stage(checkout=world.companion, files={STAGED_ELSEWHERE: STAGED_TEXT})
    before = world.head(repository=world.companion)
    argv = commit_argv(message=world.message_file(), spec=SPEC_SLUG, target=worktree)

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    head = world.head(repository=world.companion)
    assert (outcome.code, outcome.out) == (EXIT_OK, committed_and_pushed(commit=head)), outcome
    assert world.parent(commit=head) == before, "the commit is not the one commit on the companion's HEAD"
    expected = sorted((spec_file(slug=SPEC_SLUG), target_record_file(slug=SPEC_SLUG), *MEMORY_CHANGES))
    assert world.committed_paths(commit=head) == expected
    assert world.staged() == [STAGED_ELSEWHERE], "the path another session staged is not staged as it was"
    assert world.commit_message(commit=head) == MESSAGE_TEXT
    assert world.tip() == head, "companion-origin.git's main is not the commit"
    assert world.read_target_record(commit=head, slug=SPEC_SLUG) == {
        FIELD_TARGET: world.origin_url(checkout=worktree),
        FIELD_REF: f"{HEADS_PREFIX}{FEATURE_BRANCH}",
        FIELD_COMMIT: work_commit,
    }


@pytest.mark.parametrize(
    argnames=("url", "stripped"),
    argvalues=[(url, stripped) for url, stripped, _ in URL_CASES],
    ids=[label for _, _, label in URL_CASES],
)
def test_commit_records_the_origin_without_user_information(
    url: str, stripped: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.1, design D8: the `target` of `target.json` in the commit is the target's `origin` URL without its user
    information: an `https` URL's user and password (`strip_user_information`), and the `<user>@` before the host of
    an `ssh://` URL and of an scp-like URL; `ref` is the checkout's `refs/heads/main` and `commit` its `HEAD`."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    world.git.text(repository=world.target, args=["remote", "set-url", REMOTE_ORIGIN, url])
    write_files(root=world.companion, files={spec_file(slug=SPEC_SLUG): SPEC_TEXT})
    argv = commit_argv(message=world.message_file(), spec=SPEC_SLUG, target=world.target)

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    head = world.head(repository=world.companion)
    assert (outcome.code, outcome.out) == (EXIT_OK, committed_and_pushed(commit=head)), outcome
    assert world.read_target_record(commit=head, slug=SPEC_SLUG) == {
        FIELD_TARGET: stripped,
        FIELD_REF: f"{HEADS_PREFIX}{TRUNK_BRANCH}",
        FIELD_COMMIT: world.head(repository=world.target),
    }


# --- commit: the teammate's pushes (AC-3.1) -------------------------------------------------------------------------


def test_commit_merges_a_teammates_ledger_row_by_union_and_pushes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.1, design D7 step 6: after a teammate pushed a ledger row, `companion commit` (no `--spec`, `--target` the
    working directory by default) commits this session's row, merges the teammate's commit through the seeded
    `merge=union` line and pushes: exit 0, the origin's branch is the companion's `HEAD`, which descends from the
    teammate's commit and whose ledger holds both rows."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    theirs = world.push_from(checkout=world.teammate(), files={LEDGER: LEDGER_THEIRS}, message="the teammate's row")
    write_files(root=world.companion, files={LEDGER: LEDGER_OURS})
    argv = commit_argv(message=world.message_file(), spec=None, target=None)

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    head = world.head(repository=world.companion)
    assert outcome.code == EXIT_OK, outcome
    own = world.parent(commit=head)
    assert outcome.out == committed_and_pushed(commit=own), f"the call's own commit is {own}: {outcome}"
    assert world.tip() == head, "companion-origin.git's main is not the companion's HEAD"
    assert world.is_ancestor(ancestor=theirs, descendant=head), "the teammate's commit was not merged"
    merged = world.blob(repository=world.companion_origin, name=f"{head}:{LEDGER}").decode(encoding=TEXT_ENCODING)
    assert OUR_ROW in merged.splitlines() and THEIR_ROW in merged.splitlines(), f"the merged ledger: {merged!r}"


def test_commit_keeps_its_commit_when_a_map_edit_conflicts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-3.1, design D5 and D7 step 6: a map edit that conflicts with the teammate's pushed one stops the merge, which
    the call aborts: exit 3 (`EXIT_NOT_PUSHED`), `committed <commit>` alone on standard output, the commit kept on the
    companion's `HEAD`, no `MERGE_HEAD`, the origin's branch still the teammate's commit, and standard error naming the
    merge to resolve and the path that conflicted."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    theirs = world.push_from(checkout=world.teammate(), files={MAP: MAP_TEAMMATE}, message="the teammate's map")
    write_files(root=world.companion, files={spec_file(slug=SPEC_SLUG): SPEC_TEXT, MAP: MAP_CHANGED})
    before = world.head(repository=world.companion)
    argv = commit_argv(message=world.message_file(), spec=SPEC_SLUG, target=world.target)
    caplog.clear()

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    head = world.head(repository=world.companion)
    assert (outcome.code, outcome.out) == (EXIT_NOT_PUSHED, committed_only(commit=head)), outcome
    assert head != before and world.parent(commit=head) == before, "the commit was not kept on the companion's HEAD"
    assert world.blob(repository=world.companion, name=f"{head}:{MAP}") == encoded(text=MAP_CHANGED)
    assert not world.merge_in_progress(repository=world.companion), "the call left its stopped merge in progress"
    assert world.tip() == theirs, "companion-origin.git's main is not the teammate's commit"
    told = said(outcome=outcome, caplog=caplog)
    assert MERGE_TO_RESOLVE in told and MAP in told, f"standard error names no merge to resolve and path: {told!r}"


def test_commit_keeps_its_commit_and_the_staged_path_when_git_refuses_the_merge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.1, design D7 step 6: with a path staged outside the commit and a teammate's push to merge, git refuses the
    merge at its pre-merge check: exit 3, `committed <commit>` alone, the commit (the ledger only) kept, no
    `MERGE_HEAD`, the staged path still staged with its bytes, the origin's branch still the teammate's commit."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    theirs = world.push_from(
        checkout=world.teammate(), files={LESSONS: LESSONS_TEAMMATE}, message="the teammate's lesson"
    )
    write_files(root=world.companion, files={LEDGER: LEDGER_OURS})
    world.stage(checkout=world.companion, files={STAGED_ELSEWHERE: STAGED_TEXT})
    before = world.head(repository=world.companion)
    argv = commit_argv(message=world.message_file(), spec=None, target=world.target)

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    head = world.head(repository=world.companion)
    assert (outcome.code, outcome.out) == (EXIT_NOT_PUSHED, committed_only(commit=head)), outcome
    assert head != before and world.parent(commit=head) == before, "the commit was not kept on the companion's HEAD"
    assert world.committed_paths(commit=head) == [LEDGER]
    assert not world.merge_in_progress(repository=world.companion), "the refused merge left a MERGE_HEAD"
    assert world.staged() == [STAGED_ELSEWHERE], "the path another session staged is not staged as it was"
    assert world.blob(repository=world.companion, name=f":{STAGED_ELSEWHERE}") == encoded(text=STAGED_TEXT)
    assert world.tip() == theirs, "companion-origin.git's main is not the teammate's commit"


# --- commit: a rejected push (AC-3.1) -------------------------------------------------------------------------------


def test_commit_keeps_its_commit_when_the_origin_rejects_the_push(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-3.1 "IF ... the push fails", design D5 and D7 step 6, § Error handling's "a rejected or failed push": with
    `companion-origin.git`'s `pre-receive` hook rejecting every push and nothing to merge, `companion commit` of a
    changed ledger exits 3 (`EXIT_NOT_PUSHED`) with `committed <commit>` alone on standard output (no `pushed` line):
    the commit, the ledger only, kept on the companion's `HEAD`, the origin's branch as it was, and standard error
    naming the push and git's standard error of it (the hook's words)."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    world.reject_pushes()
    write_files(root=world.companion, files={LEDGER: LEDGER_OURS})
    before = world.snapshot()
    argv = commit_argv(message=world.message_file(), spec=None, target=world.target)
    caplog.clear()

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    head = world.head(repository=world.companion)
    told = said(outcome=outcome, caplog=caplog)
    problems = failed_checks(
        checks=(
            ("exit 3", outcome.code == EXIT_NOT_PUSHED),
            ("`committed <commit>` alone on standard output", outcome.out == committed_only(commit=head)),
            (
                "the commit kept on the companion's HEAD",
                head != before.head and world.parent(commit=head) == before.head,
            ),
            ("the commit holds the ledger only", world.committed_paths(commit=head) == [LEDGER]),
            ("companion-origin.git's main as it was", world.tip() == before.tip),
            ("standard error names the push", PUSH_STEP in told),
            ("standard error holds git's standard error of the push", PUSH_REJECTION in told),
        )
    )
    assert problems == [], f"{problems}: {outcome}; told {told!r}"


# --- commit: a companion on no branch (AC-3.1) ----------------------------------------------------------------------


def test_commit_in_a_companion_on_no_branch_keeps_its_commit_and_pushes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-3.1 ("IF ... the push fails, THEN it SHALL keep the commit and exit with a status of its own"), design D7 step
    6 (`_companion_branch`): D7 steps 1 to 3 judge the target checkout and a merge in progress, never the companion's
    branch, so with the companion's `HEAD` detached at its commit, `companion commit` of a changed ledger commits on
    that `HEAD`, then finds the companion on no branch and neither merges nor pushes: exit 3 (`EXIT_NOT_PUSHED`),
    `committed <commit>` alone on standard output, the commit (the ledger only) kept on `HEAD`, which is still on no
    branch, the companion's `main` and `companion-origin.git`'s `main` as they were, nothing staged, no `MERGE_HEAD`,
    and standard error naming the companion on no branch and the kept commit."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    world.git.text(repository=world.companion, args=["checkout", "-q", "--detach"])
    write_files(root=world.companion, files={LEDGER: LEDGER_OURS})
    before = world.snapshot()
    argv = commit_argv(message=world.message_file(), spec=None, target=world.target)
    caplog.clear()

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    head = world.head(repository=world.companion)
    told = said(outcome=outcome, caplog=caplog)
    on_a_branch = world.git.succeeds(repository=world.companion, args=["symbolic-ref", "-q", "HEAD"])
    branch = world.git.text(repository=world.companion, args=["rev-parse", f"{HEADS_PREFIX}{TRUNK_BRANCH}"])
    problems = failed_checks(
        checks=(
            ("exit 3", outcome.code == EXIT_NOT_PUSHED),
            ("`committed <commit>` alone on standard output", outcome.out == committed_only(commit=head)),
            (
                "the commit kept on the companion's HEAD",
                head != before.head and world.parent(commit=head) == before.head,
            ),
            ("the commit holds the ledger only", world.committed_paths(commit=head) == [LEDGER]),
            ("the companion's HEAD still on no branch", not on_a_branch),
            ("the companion's main as it was", branch == before.head),
            ("companion-origin.git's main as it was", world.tip() == before.tip),
            ("nothing staged in the companion", world.staged() == []),
            ("no merge in progress", not world.merge_in_progress(repository=world.companion)),
            ("standard error names the companion on no branch", NO_BRANCH_NOT_PUSHED in told),
            ("standard error names the kept commit", head in told),
        )
    )
    assert problems == [], f"{problems}: {outcome}; told {told!r}"


# --- commit: refusals (AC-4.2, design D7 steps 1 to 3) --------------------------------------------------------------


@pytest.mark.parametrize(
    argnames=("slug", "directories"),
    argvalues=[(slug, directories) for slug, directories, _ in SLUG_REFUSALS],
    ids=[label for _, _, label in SLUG_REFUSALS],
)
def test_commit_refuses_a_spec_that_is_not_one_spec_directory(
    slug: str,
    directories: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Design D7 step 2: a `--spec` holding `/`, `..`, `_workflow`, a drive (`C:`) or naming no spec directory makes
    `companion commit` exit 1 and commit nothing, though the ledger changed; a slug naming a directory the companion
    holds is refused by its form."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    for directory in directories:
        write_text(path=world.companion / SPECS_DIR / directory / SPEC_FILENAME, text=SPEC_TEXT)
    write_files(root=world.companion, files={LEDGER: LEDGER_OURS})
    before = world.snapshot()
    argv = commit_argv(message=world.message_file(), spec=slug, target=world.target)
    caplog.clear()

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    assert_refused(world=world, outcome=outcome, before=before, caplog=caplog, roots=(world.target,))


def another_clone(*, world: World, settings: ModuleType) -> Path:
    """A clone of the target's origin bound to the same companion: a checkout of another clone (its own record)."""
    other = world.clone(origin=world.target_origin, name=OTHER_CLONE_DIR_NAME)
    world.bind(settings=settings, start=other)
    return other


def detached_checkout(*, world: World, settings: ModuleType) -> Path:
    """A linked worktree of the target on no branch."""
    return world.linked_worktree(name=DETACHED_DIR_NAME, branch=None)


def clone_without_origin(*, world: World, settings: ModuleType) -> Path:
    """The target's main checkout, its clone's `origin` removed."""
    world.git.text(repository=world.target, args=["remote", "remove", REMOTE_ORIGIN])
    return world.target


def unbound_clone(*, world: World, settings: ModuleType) -> Path:
    """The target's main checkout, its clone's root record removed."""
    world.record_path(checkout=world.target).unlink()
    return world.target


TARGET_REFUSALS: Tuple[Tuple[Callable[..., Path], str], ...] = (
    (another_clone, "a-checkout-of-another-clone"),
    (detached_checkout, "a-detached-checkout"),
    (clone_without_origin, "a-clone-without-origin"),
    (unbound_clone, "an-unbound-clone"),
)


@pytest.mark.parametrize(
    argnames="refused_target",
    argvalues=[make for make, _ in TARGET_REFUSALS],
    ids=[label for _, label in TARGET_REFUSALS],
)
def test_commit_refuses_a_target_checkout(
    refused_target: Callable[..., Path],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-4.2, design D7 step 1: run from the target's main checkout, `companion commit --spec --target T` exits 1 and
    commits nothing, though the spec and the ledger changed, where `T` is a checkout of another clone (bound to the
    same companion by a record of its own), is on no branch, or is a checkout of a clone without `origin`, and where the
    clone is not bound."""
    module = load_script(monkeypatch=monkeypatch)
    settings = load_settings()
    world = make_world(base=tmp_path, settings=settings)
    target = refused_target(world=world, settings=settings)
    write_files(root=world.companion, files={spec_file(slug=SPEC_SLUG): SPEC_TEXT, LEDGER: LEDGER_OURS})
    before = world.snapshot()
    argv = commit_argv(message=world.message_file(), spec=SPEC_SLUG, target=target)
    caplog.clear()

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    assert_refused(world=world, outcome=outcome, before=before, caplog=caplog, roots=(world.target, target))


def test_commit_refuses_while_a_merge_is_in_progress(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Design D7 step 3: while a merge by hand is in progress in the companion (`MERGE_HEAD`), its conflict's
    resolution staged, `companion commit --spec` with a changed spec exits 1 naming the merge: the merge still in
    progress, the staged resolution unchanged, no other path staged, the spec's `target.json` unchanged, nothing
    committed."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    world.push_from(checkout=world.teammate(), files={MAP: MAP_TEAMMATE}, message="the teammate's map")
    spec = {spec_file(slug=SPEC_SLUG): SPEC_TEXT, target_record_file(slug=SPEC_SLUG): PRIOR_TARGET_RECORD}
    world.commit_in(checkout=world.companion, files={**spec, MAP: MAP_CHANGED}, message="the spec and the map")
    world.start_conflicting_merge(checkout=world.companion)
    world.stage(checkout=world.companion, files={MAP: MAP_RESOLVED})
    write_files(root=world.companion, files={spec_file(slug=SPEC_SLUG): SPEC_CHANGED})
    target_record = world.companion / target_record_file(slug=SPEC_SLUG)
    record_before = target_record.read_bytes()
    before = world.head(repository=world.companion)
    argv = commit_argv(message=world.message_file(), spec=SPEC_SLUG, target=world.target)
    caplog.clear()

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    assert (outcome.code, outcome.out) == (EXIT_ERROR, NO_OUTPUT), outcome
    told = said(outcome=outcome, caplog=caplog)
    assert WORD_MERGE in told.lower(), f"the refusal does not name the merge in progress: {told!r}"
    assert world.merge_in_progress(repository=world.companion), "the call concluded or aborted another's merge"
    assert world.head(repository=world.companion) == before, "a refused companion commit made a commit"
    assert world.staged() == [MAP], "a path other than the staged resolution is staged"
    assert world.blob(repository=world.companion, name=f":{MAP}") == encoded(text=MAP_RESOLVED)
    assert target_record.read_bytes() == record_before, "the refused call rewrote the spec's target.json"


def test_commit_exits_1_naming_a_held_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Design D5 and § Error handling: while another process holds `companion.lock` in the companion's git common
    directory, `companion commit` waits its bounded wait (`LOCK_WAIT_SECONDS`, set to one second here), then exits 1
    naming the lock and commits, stages and writes nothing."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_MAIN, NAME_LOCK_WAIT))
    monkeypatch.setattr(target=module, name=NAME_LOCK_WAIT, value=SHORT_LOCK_WAIT_SECONDS)
    semaphore = load_semaphore()
    world = make_world(base=tmp_path)
    write_files(root=world.companion, files={spec_file(slug=SPEC_SLUG): SPEC_TEXT, LEDGER: LEDGER_OURS})
    before = world.snapshot()
    argv = commit_argv(message=world.message_file(), spec=SPEC_SLUG, target=world.target)
    caplog.clear()

    with held_lock(semaphore=semaphore, path=world.common(checkout=world.companion) / LOCK_FILENAME):
        outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    assert_refused(world=world, outcome=outcome, before=before, caplog=caplog, roots=(world.target,))
    assert LOCK_FILENAME in said(outcome=outcome, caplog=caplog), "the refusal does not name the lock"


# --- bind: the stage-1 world (design § Testing strategy) ------------------------------------------------------------


class StageOneWorld(World):
    """One bind row's repositories: the target a stage-1 install of the no-commit mode, every file of design D6 step
    3's sets and what the bind never takes hidden in its main checkout, a spec hidden in a linked worktree on its own
    branch and commit; the companion a checkout with no commit beside it, its `origin` the empty
    `companion-origin.git`. Nothing is bound."""

    def __init__(self, *, base: Path) -> None:
        super().__init__(base=base)
        self.worktree = self.base / LINKED_DIR_NAME
        self.no_excludes = self.base / NO_EXCLUDES_FILENAME
        write_text(path=self.no_excludes, text=NO_OUTPUT)

    def build_stage_one(self) -> StageOneWorld:
        self._bare(path=self.target_origin)
        self._repository(path=self.target)
        self.commit_in(checkout=self.target, files={README: README_TEXT}, message="the target's own files")
        self._publish(checkout=self.target, origin=self.target_origin)
        self.record_mode(mode=MODE_NO_COMMIT)
        self.append_excludes(lines=STAGE_ONE_EXCLUDES)
        write_files(root=self.target, files={**MOVED_FROM_MAIN, **RUNTIME_FILES, **STAYING_FILES})
        self.linked_worktree(name=LINKED_DIR_NAME, branch=FEATURE_BRANCH)
        self.commit_in(checkout=self.worktree, files={WORK_FILE: WORK_TEXT}, message="the feature's code")
        write_files(root=self.worktree, files=WORKTREE_SPEC_FILES)
        self._bare(path=self.companion_origin)
        self.new_companion(path=self.companion)
        return self

    def new_companion(self, *, path: Path) -> Path:
        """A checkout at `path` (made where missing) with no commit, configured as a companion checkout is, whose
        `origin` is `companion-origin.git`."""
        path.mkdir(parents=True, exist_ok=True)
        self.git.text(repository=path, args=["init", "-q", "-b", TRUNK_BRANCH])
        self.configure(checkout=path)
        self.git.text(repository=path, args=["remote", "add", REMOTE_ORIGIN, self.companion_origin.as_posix()])
        return path

    def seed_companion(self, *, files: Mapping[str, str]) -> str:
        """A commit of `files` in the companion, pushed to its origin's `main` (what an earlier bind committed)."""
        return self.push_from(checkout=self.companion, files=files, message="what the companion already holds")

    def record_mode(self, *, mode: str) -> None:
        """The target's install-mode record (issue #177 design D2) holding `mode`."""
        path = self.common(checkout=self.target) / MODE_RECORD_FILENAME
        write_text(path=path, text=json_text(document={FIELD_MODE: mode}))

    def exclude_path(self) -> Path:
        return self.common(checkout=self.target) / INFO_DIR_NAME / EXCLUDE_FILENAME

    def exclude_bytes(self) -> bytes:
        return self.exclude_path().read_bytes()

    def append_excludes(self, *, lines: Sequence[str]) -> None:
        """`lines` appended to the target's exclude file, after a line feed where its last line has none."""
        path = self.exclude_path()
        prior = path.read_bytes() if path.is_file() else encoded(text=NO_OUTPUT)
        ended = not prior or prior.endswith(encoded(text=LINE_FEED))
        separator = NO_OUTPUT if ended else LINE_FEED
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data=prior + encoded(text=separator + lines_text(lines=lines)))

    def remove_machine_files(self) -> None:
        """The target holding neither machine file: both deleted, and the `credentials/` they emptied."""
        for relative in MACHINE_FILES:
            (self.target / relative).unlink()
        (self.target / CREDENTIALS_DIR).rmdir()

    def refusing_hooks(self) -> Path:
        """The companion's `core.hooksPath` (by `git config`) naming a directory whose `pre-commit` prints
        `HOOK_REFUSAL` on standard error and exits 1; the directory."""
        directory = self.base / REFUSING_HOOKS_DIR_NAME
        hook = directory / PRE_COMMIT_HOOK
        write_text(path=hook, text=REFUSING_HOOK_TEXT)
        hook.chmod(mode=EXECUTABLE_MODE)
        self.git.text(repository=self.companion, args=["config", "core.hooksPath", directory.as_posix()])
        return directory

    def ignored(self, *, relative: str) -> bool:
        """Whether the companion's own rules ignore `relative` (`git check-ignore -q`), its `core.excludesFile` an empty
        file, so no global ignore list decides."""
        option = f"core.excludesFile={self.no_excludes.as_posix()}"
        args = [COMMAND_FLAG, option, "check-ignore", "-q", "--", relative]
        return self.git.succeeds(repository=self.companion, args=args)

    def tracked_in_target(self, *, relative: str) -> bool:
        return self.git.lines(repository=self.target, args=["ls-files", "--", relative]) == [relative]


def make_stage_one_world(*, base: Path) -> StageOneWorld:
    return StageOneWorld(base=base).build_stage_one()


def is_link(*, path: Path) -> bool:
    """A symlink, or on Windows a junction (`Path.lstat()`'s `st_reparse_tag`); copied from
    `framework_installer_fixtures.is_link`: the attribute and the constant exist only on Windows, so the check is
    narrowed on `sys.platform`."""
    if path.is_symlink():
        return True
    if sys.platform == "win32":
        return path.lstat().st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT
    return False


def make_directory_link(*, link: Path, target: Path) -> str:
    """The host's kind of directory link at `link` to `target`, and its kind: a junction on Windows, which needs no
    privilege, and a symlink elsewhere; copied from `test_framework_installer_project.py` `make_directory_link`."""
    link.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":  # not os.name: mypy narrows on sys.platform, and CreateJunction is Windows-only
        import _winapi

        _winapi.CreateJunction(str(target), str(link))  # its parameters are positional-only
        return KIND_JUNCTION
    link.symlink_to(target=target, target_is_directory=True)
    return KIND_SYMLINK


def tree_state(*, root: Path, skipped: FrozenSet[str]) -> Dict[str, Optional[bytes]]:
    """Every entry under `root`, but those named in `skipped` and what they hold, keyed by its path relative to `root`:
    a file's bytes, None for a directory, `LINK_MARK` for a link, which is never followed."""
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


def differing(*, root: Path, files: Mapping[str, str]) -> List[str]:
    """Each of `files` that `root` does not hold as a file of exactly its text."""
    return [
        relative
        for relative, text in files.items()
        if not (root / relative).is_file() or (root / relative).read_bytes() != encoded(text=text)
    ]


def existing(*, root: Path, paths: Iterable[str]) -> List[str]:
    """Each of `paths` that names anything under `root`, a dangling link included."""
    return [relative for relative in paths if (root / relative).exists() or (root / relative).is_symlink()]


# --- bind: running and reading ---------------------------------------------------------------------------------------


def bind_argv(*, path: str) -> List[str]:
    """`companion bind --path PATH` (design D5)."""
    return [CMD_COMPANION, CMD_BIND, OPTION_PATH, path]


def run_bind(*, module: ModuleType, world: StageOneWorld, monkeypatch: pytest.MonkeyPatch) -> Outcome:
    """`companion bind --path <companion>` from the target's main checkout."""
    argv = bind_argv(path=str(world.companion))
    return run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)


def committed_line(*, commit: str) -> str:
    return f"{WORD_COMMITTED} {commit}"


def bound_line(*, world: World) -> str:
    """Design D5's `bound <checkout>`: the checkout as the root record holds it (`Path.as_posix()`)."""
    return f"{WORD_BOUND} {world.companion.as_posix()}"


def bound_head(*, world: World, outcome: Outcome) -> str:
    """The companion's `HEAD` after a bind that made a commit there."""
    head = world.head_or_none(repository=world.companion)
    assert head is not None, f"the companion has no commit after the bind: {outcome}"
    return head


@dataclass(frozen=True)
class BindOutput:
    """`companion bind`'s standard output as design D5's lines: the paths of the `moved` lines and of the `copied`
    lines as sets, which the design places at no step, and every other line in its order."""

    moved: FrozenSet[str]
    copied: FrozenSet[str]
    ordered: Tuple[str, ...]

    @classmethod
    def of(cls, *, out: str) -> BindOutput:
        """`out` read as whole lines; a last line with no line feed, or a line printed twice, is an assertion."""
        assert not out or out.endswith(LINE_FEED), f"the last line of the bind's output has no line feed: {out!r}"
        lines = out.split(sep=LINE_FEED)[:-1] if out else []
        assert len(set(lines)) == len(lines), f"the bind printed a line twice: {out!r}"
        listed = (WORD_MOVED, WORD_COPIED)
        return cls(
            moved=cls._paths(lines=lines, word=WORD_MOVED),
            copied=cls._paths(lines=lines, word=WORD_COPIED),
            ordered=tuple(line for line in lines if cls._word(line=line) not in listed),
        )

    @staticmethod
    def _word(*, line: str) -> str:
        return line.partition(LINE_WORD_SEPARATOR)[0]

    @classmethod
    def _paths(cls, *, lines: Sequence[str], word: str) -> FrozenSet[str]:
        return frozenset(line.partition(LINE_WORD_SEPARATOR)[2] for line in lines if cls._word(line=line) == word)


def assert_seeded(*, world: World, commit: str) -> None:
    """Design D6 step 4: the `.gitignore` of `commit` holds every line of `GITIGNORE_LINES` and its `.gitattributes`
    every `merge=union` line of Part 9."""
    for name, lines in ((GITIGNORE, GITIGNORE_LINES), (GITATTRIBUTES, GITATTRIBUTES_LINES)):
        held = world.blob(repository=world.companion, name=f"{commit}:{name}").decode(encoding=TEXT_ENCODING)
        assert [line for line in lines if line not in held.splitlines()] == [], f"the seeded {name}: {held!r}"


# --- bind: the refusals (AC-1.4, UB-1, design D6 steps 1 and 2) ------------------------------------------------------


@dataclass(frozen=True)
class BindCall:
    """One `companion bind --path PATH` of a refusal: the working directory it runs from, the `--path` text, and the
    checkout whose `HEAD` and status it must leave (None where the path names no checkout)."""

    working: Path
    path: str
    checkout: Optional[Path]


@dataclass(frozen=True)
class BindState:
    """What a refused bind leaves as it was (design § Error handling, AC-1.4)."""

    files: Dict[str, Optional[bytes]]
    common: Dict[str, Optional[bytes]]
    target_status: str
    checkout: Optional[Tuple[Optional[str], str]]


def bind_state(*, world: StageOneWorld, checkout: Optional[Path]) -> BindState:
    """The `HEAD` and status of `checkout`, the target's status, every entry under the world's base outside a `.git`,
    and the target's git common directory but its `index` files."""
    named = None if checkout is None else (world.head_or_none(repository=checkout), world.status(repository=checkout))
    return BindState(
        files=tree_state(root=world.base, skipped=GIT_SKIPPED),
        common=tree_state(root=world.common(checkout=world.target), skipped=INDEX_SKIPPED),
        target_status=world.status(repository=world.target),
        checkout=named,
    )


def assert_bind_refused(
    *,
    world: StageOneWorld,
    outcome: Outcome,
    before: BindState,
    checkout: Optional[Path],
    caplog: pytest.LogCaptureFixture,
    named: Sequence[str] = (),
    unnamed: Sequence[str] = (),
) -> None:
    """Design § Error handling's bind refusals: exit 1, a reason holding each of `named` and none of `unnamed` (a
    file's contents), nothing on standard output, and `bind_state` as it was."""
    assert (outcome.code, outcome.out) == (EXIT_ERROR, NO_OUTPUT), outcome
    told = said(outcome=outcome, caplog=caplog)
    assert told.strip(), "the refusal names no reason"
    assert [text for text in named if text not in told] == [], f"the refusal does not name each of {named}: {told!r}"
    assert [text for text in unnamed if text in told] == [], f"the refusal prints a file's contents: {told!r}"
    after = bind_state(world=world, checkout=checkout)
    assert changed_entries(before=before.files, after=after.files) == [], "a refused bind changed a file"
    assert changed_entries(before=before.common, after=after.common) == [], (
        "a refused bind changed the target's git common directory"
    )
    assert after.target_status == before.target_status, "a refused bind changed the target's status"
    assert after.checkout == before.checkout, "a refused bind changed the HEAD or the status of the checkout"


def default_call(*, world: StageOneWorld) -> BindCall:
    return BindCall(working=world.target, path=str(world.companion), checkout=world.companion)


def committed_install(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """UB-1, D6 step 1: the target's mode record holds `committed`."""
    world.record_mode(mode=MODE_COMMITTED)
    return default_call(world=world)


def linked_worktree_as_working_directory(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 1: run from the target's linked worktree, not its main checkout."""
    return BindCall(working=world.worktree, path=str(world.companion), checkout=world.companion)


def target_without_origin(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 1: the target clone has no `origin`."""
    world.git.text(repository=world.target, args=["remote", "remove", REMOTE_ORIGIN])
    return default_call(world=world)


def relative_path(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 2: `../target-companion` from the target, which names the companion once resolved."""
    return BindCall(working=world.target, path=f"../{COMPANION_DIR_NAME}", checkout=world.companion)


def part_ending_in_space(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 2 (`refuse_root`): a companion checkout whose directory name ends in a space, where the host can make
    one; on Windows the path, the space dropped by its resolution, names no directory."""
    spaced = world.base / SPACED_COMPANION_DIR_NAME
    if sys.platform == WINDOWS_PLATFORM:
        return BindCall(working=world.target, path=spaced.as_posix(), checkout=None)
    return BindCall(working=world.target, path=spaced.as_posix(), checkout=world.new_companion(path=spaced))


def non_ascii_path(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 2 (`refuse_root`; AC-1.4 "cannot be held as usable by the root record"): a companion checkout like the
    world's own (no commit, its `origin` the empty `companion-origin.git`) whose directory name holds a non-ASCII
    letter, which the root record cannot hold."""
    companion = world.new_companion(path=world.base / NON_ASCII_COMPANION_DIR_NAME)
    return BindCall(working=world.target, path=str(companion), checkout=companion)


def non_checkout(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 2: a directory that is no git checkout."""
    plain = world.base / PLAIN_DIR_NAME
    write_text(path=plain / NOTE_FILENAME, text=NOTE_TEXT)
    return BindCall(working=world.target, path=str(plain), checkout=None)


def subdirectory_of_another_clone(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 2: a subdirectory of another clone's checkout, not the top of a checkout."""
    other = world.new_companion(path=world.base / OTHER_COMPANION_DIR_NAME)
    write_text(path=other / SUBDIRECTORY_NAME / NOTE_FILENAME, text=NOTE_TEXT)
    return BindCall(working=world.target, path=str(other / SUBDIRECTORY_NAME), checkout=other)


def worktree_of_the_target(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 2: a linked worktree of the target clone, whose common directory is the target's."""
    worktree = world.linked_worktree(name=COMPANION_WORKTREE_DIR_NAME, branch=COMPANION_WORKTREE_BRANCH)
    return BindCall(working=world.target, path=str(worktree), checkout=worktree)


def companion_inside_the_target(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 2: a companion checkout inside the target's main checkout."""
    nested = world.new_companion(path=world.target / NESTED_COMPANION_DIR_NAME)
    return BindCall(working=world.target, path=str(nested), checkout=nested)


def target_inside_the_companion(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 2: the world's base, which holds the target's main checkout, made a companion checkout."""
    holder = world.new_companion(path=world.base)
    return BindCall(working=world.target, path=str(holder), checkout=holder)


def companion_without_origin(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 2: the companion has no `origin`."""
    world.git.text(repository=world.companion, args=["remote", "remove", REMOTE_ORIGIN])
    return default_call(world=world)


def companion_on_no_branch(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 2: the companion's `HEAD` detached at its one commit."""
    world.commit_in(checkout=world.companion, files={README: COMPANION_README_TEXT}, message="the companion's file")
    world.git.text(repository=world.companion, args=["checkout", "-q", "--detach"])
    return default_call(world=world)


def companion_ignoring(*, world: StageOneWorld, settings: ModuleType, text: str, machine_files: bool) -> BindCall:
    """D6 step 2: the companion's committed `.gitignore` holding `text`, the target holding both machine files or
    neither."""
    world.commit_in(checkout=world.companion, files={GITIGNORE: text}, message="the companion's own ignore rules")
    if not machine_files:
        world.remove_machine_files()
    return default_call(world=world)


def team_token_unignored(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 2, a machine file by its own path: `/credentials/*` and `!/credentials/team-token.txt`, the target
    holding `credentials/team-token.txt`."""
    write_text(path=world.target / TEAM_TOKEN, text=TEAM_TOKEN_TEXT)
    return companion_ignoring(world=world, settings=settings, text=TEAM_TOKEN_NEGATED, machine_files=True)


def record_naming_another_checkout(*, world: StageOneWorld, settings: ModuleType) -> BindCall:
    """D6 step 1: the target's root record already names another companion checkout."""
    other = world.new_companion(path=world.base / OTHER_COMPANION_DIR_NAME)
    settings.write_root_record(start=world.target, root=other)
    return default_call(world=world)


#: Each refusal: its arrangement, the texts its reason must hold, and its id.
BIND_REFUSALS: Tuple[Tuple[Callable[..., BindCall], Tuple[str, ...], str], ...] = (
    (committed_install, (), "a-committed-install"),
    (linked_worktree_as_working_directory, (), "a-linked-worktree-as-the-working-directory"),
    (target_without_origin, (), "a-target-clone-without-origin"),
    (relative_path, (), "a-relative-path"),
    (part_ending_in_space, (), "a-part-ending-in-a-space"),
    (non_ascii_path, (NON_ASCII_COMPANION_DIR_NAME,), "a-path-holding-a-non-ascii-letter"),
    (non_checkout, (), "a-non-checkout"),
    (subdirectory_of_another_clone, (), "a-subdirectory-of-another-clones-checkout"),
    (worktree_of_the_target, (), "a-worktree-of-the-target"),
    (companion_inside_the_target, (), "the-companion-inside-the-target"),
    (target_inside_the_companion, (), "the-target-inside-the-companion"),
    (companion_without_origin, (), "a-companion-without-origin"),
    (companion_on_no_branch, (), "a-companion-on-no-branch"),
    (
        functools.partial(companion_ignoring, text=CREDENTIALS_UNIGNORED, machine_files=True),
        (CREDENTIALS_NAMED,),
        "credentials-not-ignored-the-target-holding-both",
    ),
    (
        functools.partial(companion_ignoring, text=CREDENTIALS_UNIGNORED, machine_files=False),
        (CREDENTIALS_NAMED,),
        "credentials-not-ignored-the-target-holding-neither",
    ),
    (
        functools.partial(companion_ignoring, text=MACHINE_SETTINGS_UNIGNORED, machine_files=True),
        (MACHINE_SETTINGS,),
        "machine-settings-not-ignored-the-target-holding-both",
    ),
    (
        functools.partial(companion_ignoring, text=MACHINE_SETTINGS_UNIGNORED, machine_files=False),
        (MACHINE_SETTINGS,),
        "machine-settings-not-ignored-the-target-holding-neither",
    ),
    (team_token_unignored, (TEAM_TOKEN,), "a-negated-team-token"),
    (
        functools.partial(companion_ignoring, text=AGENT_STATE_UNIGNORED, machine_files=True),
        (AGENT_STATE_NAMED,),
        "agent-state-not-ignored",
    ),
    (record_naming_another_checkout, (), "a-record-naming-another-checkout"),
)


@pytest.mark.parametrize(
    argnames=("arrange", "named"),
    argvalues=[(arrange, named) for arrange, named, _ in BIND_REFUSALS],
    ids=[label for _, _, label in BIND_REFUSALS],
)
def test_bind_refuses(
    arrange: Callable[..., BindCall],
    named: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.4, UB-1, design D6 steps 1 and 2 and § Error handling: `companion bind --path` refuses a committed install;
    a linked worktree as the working directory; a target clone without `origin`; a relative path; a path with a part
    ending in a space; a companion checkout whose path holds a non-ASCII letter, the refusal naming its directory; a
    non-checkout; a subdirectory of another clone's checkout; a worktree of the target as the
    companion; the companion inside the target and the target inside the companion; a companion without `origin` or
    on no branch; a companion `.gitignore` that does not ignore `credentials/x` or `config/framework.local.json` (the
    target holding both machine files, and neither), one of `/credentials/*` and `!/credentials/team-token.txt` with
    the target holding that file, one that does not ignore `.claude/agent-state/x`; a root record naming another
    checkout. Each case, otherwise a bind that completes, exits 1 naming the reason (an ignore refusal naming the path)
    and changes nothing (`assert_bind_refused`)."""
    module = load_script(monkeypatch=monkeypatch)
    settings = load_settings()
    world = make_stage_one_world(base=tmp_path)
    call = arrange(world=world, settings=settings)
    before = bind_state(world=world, checkout=call.checkout)
    caplog.clear()

    outcome = run_main(module=module, root=call.working, argv=bind_argv(path=call.path), monkeypatch=monkeypatch)

    assert_bind_refused(world=world, outcome=outcome, before=before, checkout=call.checkout, caplog=caplog, named=named)


# --- bind: the move (AC-1.2, AC-3.1, AC-4.1, AC-5.1, UB-4) ------------------------------------------------------------


def test_bind_moves_a_stage_one_install_into_an_empty_companion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.2, AC-3.1, AC-5.1, design D5 and D6: run from the target's main checkout into an empty companion,
    `companion bind --path` exits 0 and prints `moved` for each work product, machine file and spec directory, `copied`
    for each runtime file, then `committed <commit>`, `pushed main` and `bound <checkout>` in that order. The commit,
    the companion's first, holds the work products, both specs with their `target.json`, the runtime and the seeded
    `.gitignore` and `.gitattributes`, each with its bytes, under the message `Hold the work products of <target>`,
    and is the origin's branch; the root record names the companion; every moved file is gone from the target, with
    the directories the deletes emptied; the carrier, `_workflow` and `__pycache__` stay and never reach the
    companion."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert outcome.code == EXIT_OK, outcome
    head = bound_head(world=world, outcome=outcome)
    ordered = (committed_line(commit=head), PUSHED_LINE, bound_line(world=world))
    assert BindOutput.of(out=outcome.out) == BindOutput(moved=BIND_MOVED, copied=BIND_COPIED, ordered=ordered), outcome
    assert world.tree(commit=head) == list(BIND_TREE)
    assert world.blob_differences(commit=head, files=COMMITTED_FILES) == []
    assert_seeded(world=world, commit=head)
    assert world.commit_message(commit=head) == BIND_MESSAGE.format(target=world.origin_url(checkout=world.target))
    assert world.tip() == head, "companion-origin.git's main is not the bind's commit"
    assert world.recorded_root() == world.companion.as_posix()
    assert existing(root=world.target, paths=(*MOVED_FROM_MAIN, *EMPTIED_DIRECTORIES)) == []
    assert existing(root=world.worktree, paths=(spec_dir(slug=SPEC_SLUG),)) == []
    assert differing(root=world.target, files=STAYING_FILES) == []
    assert existing(root=world.companion, paths=STAYING_FILES) == []


def test_bind_records_each_moved_spec_for_the_checkout_it_was_found_in(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.1, AC-5.1, design D6 step 4 and D8: in the bind's commit the main checkout's spec holds a `target.json`
    naming the target's origin, `refs/heads/main` and the main checkout's commit, and the linked worktree's spec one
    naming the origin, `refs/heads/<its branch>` and the worktree's commit; that spec is a `moved` line, committed with
    its bytes and gone from the worktree."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert outcome.code == EXIT_OK, outcome
    head = bound_head(world=world, outcome=outcome)
    origin = world.origin_url(checkout=world.target)
    assert world.read_target_record(commit=head, slug=MAIN_SPEC_SLUG) == {
        FIELD_TARGET: origin,
        FIELD_REF: f"{HEADS_PREFIX}{TRUNK_BRANCH}",
        FIELD_COMMIT: world.head(repository=world.target),
    }
    assert world.read_target_record(commit=head, slug=SPEC_SLUG) == {
        FIELD_TARGET: origin,
        FIELD_REF: f"{HEADS_PREFIX}{FEATURE_BRANCH}",
        FIELD_COMMIT: world.head(repository=world.worktree),
    }
    assert spec_dir(slug=SPEC_SLUG) in BindOutput.of(out=outcome.out).moved, outcome
    assert world.blob_differences(commit=head, files=WORKTREE_SPEC_FILES) == []
    assert existing(root=world.worktree, paths=WORKTREE_SPEC_FILES) == []


def test_bind_moves_the_machine_files_ignored_and_never_committed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-5.1, design D1 and D6 steps 3 to 5 (DL-012): `credentials/github-pat.txt` and `config/framework.local.json`
    are in the companion with their bytes, ignored by its own rules, in no commit its refs reach, and gone from the
    target."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert outcome.code == EXIT_OK, outcome
    assert differing(root=world.companion, files=MACHINE_FILES) == []
    assert [relative for relative in MACHINE_FILES if not world.ignored(relative=relative)] == []
    assert sorted(set(MACHINE_FILES) & world.every_committed_path()) == []
    assert existing(root=world.target, paths=MACHINE_FILES) == []


def test_bind_copies_the_runtime_into_a_companion_without_a_dispatcher(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Design D1 and D6 step 3: the companion holding no `.claude/hooks/hooks.py`, the bind prints `copied` for each
    file under `.claude/hooks/` (never one of `__pycache__`) and for the `scripts/` file the exclude file names,
    commits each with its bytes, and the target keeps its copy."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert outcome.code == EXIT_OK, outcome
    head = bound_head(world=world, outcome=outcome)
    assert BindOutput.of(out=outcome.out).copied == BIND_COPIED, outcome
    assert world.blob_differences(commit=head, files=RUNTIME_FILES) == []
    assert differing(root=world.target, files=RUNTIME_FILES) == [], "the target did not keep its runtime"
    assert existing(root=world.companion, paths=(BYTECODE,)) == []


def test_bind_copies_no_runtime_into_a_companion_with_a_dispatcher(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Design D6 step 3: the companion holding `.claude/hooks/hooks.py` (another bind's dispatcher, other bytes), the
    bind copies no runtime: no `copied` line, the companion's dispatcher as it was in the bind's commit, neither other
    runtime file in that commit or in the companion, and the target keeps its runtime."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)
    world.seed_companion(files={DISPATCHER: COMPANION_DISPATCHER_TEXT})

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert outcome.code == EXIT_OK, outcome
    head = bound_head(world=world, outcome=outcome)
    assert BindOutput.of(out=outcome.out).copied == NOTHING, outcome
    assert world.blob_differences(commit=head, files={DISPATCHER: COMPANION_DISPATCHER_TEXT}) == []
    others = (CONTRACT, RUNTIME_SCRIPT)
    assert [relative for relative in others if relative in world.tree(commit=head)] == []
    assert existing(root=world.companion, paths=others) == []
    assert differing(root=world.target, files=RUNTIME_FILES) == [], "the target did not keep its runtime"


def test_bind_leaves_the_exclude_file_unchanged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-4: after a completed bind the clone's exclude file holds exactly the bytes it held, so no line is removed."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)
    before = world.exclude_bytes()

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert outcome.code == EXIT_OK, outcome
    assert world.exclude_bytes() == before


def test_bind_drops_work_products_the_companion_holds_with_the_same_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-5.1, design D6 step 3 (DL-007): the map and the lessons the companion already holds with the target's bytes
    are still `moved` lines and deleted from the target, and the bind's commit, on the companion's own, leaves them as
    they were."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)
    held = {MAP: MAP_TEXT, LESSONS: LESSONS_TEXT}
    seeded = world.seed_companion(files=held)

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert outcome.code == EXIT_OK, outcome
    head = bound_head(world=world, outcome=outcome)
    assert BindOutput.of(out=outcome.out).moved == BIND_MOVED, outcome
    assert world.parent(commit=head) == seeded, "the bind's commit is not on the companion's commit"
    assert [relative for relative in held if relative in world.committed_paths(commit=head)] == []
    assert world.blob_differences(commit=head, files=held) == []
    assert existing(root=world.target, paths=held) == []


def test_bind_refuses_work_products_the_companion_holds_with_other_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.2, design D6 step 3 and § Error handling: the map and the ledger in the companion with other bytes than the
    target's refuse the whole bind: exit 1 naming both paths and neither's contents, nothing moved, written or
    recorded."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)
    world.seed_companion(files={MAP: MAP_CHANGED, LEDGER: LEDGER_OURS})
    before = bind_state(world=world, checkout=world.companion)
    caplog.clear()

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert_bind_refused(
        world=world,
        outcome=outcome,
        before=before,
        checkout=world.companion,
        caplog=caplog,
        named=(MAP, LEDGER),
        unnamed=CONFLICT_CONTENTS,
    )


def test_bind_refuses_a_credentials_directory_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.2, design D6 step 3 and § Error handling: `credentials` a directory link (a junction on Windows, a symlink
    elsewhere) to a directory outside the target, so its file resolves out of the checkout, a conflict named and never
    read: exit 1 naming `credentials` and not the token, nothing moved, written or recorded."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)
    outside = world.base / OUTSIDE_CREDENTIALS_DIR_NAME
    write_text(path=outside / Path(CREDENTIAL).name, text=MACHINE_FILES[CREDENTIAL])
    (world.target / CREDENTIAL).unlink()
    (world.target / CREDENTIALS_DIR).rmdir()
    kind = make_directory_link(link=world.target / CREDENTIALS_DIR, target=outside)
    assert is_link(path=world.target / CREDENTIALS_DIR), f"the fixture's {kind} is not a link"
    before = bind_state(world=world, checkout=world.companion)
    caplog.clear()

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert_bind_refused(
        world=world,
        outcome=outcome,
        before=before,
        checkout=world.companion,
        caplog=caplog,
        named=(CREDENTIALS_DIR,),
        unnamed=(MACHINE_FILES[CREDENTIAL].strip(),),
    )


def test_bind_refuses_a_spec_in_a_detached_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-4.2, design D6 step 3: a spec directory in a linked worktree on no branch, which has no target ref, refuses
    the bind: exit 1, nothing moved, written or recorded."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)
    detached = world.linked_worktree(name=DETACHED_DIR_NAME, branch=None)
    write_files(root=detached, files={spec_file(slug=DETACHED_SPEC_SLUG): DETACHED_SPEC_TEXT})
    before = bind_state(world=world, checkout=world.companion)
    caplog.clear()

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert_bind_refused(world=world, outcome=outcome, before=before, checkout=world.companion, caplog=caplog)


def test_bind_leaves_a_tracked_map_of_the_target_untouched(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-5.1, design D6 step 3 (a planned path is one `git ls-files` does not list): the map the target tracks is no
    `moved` line, stays tracked in the target with its bytes, and is neither in the bind's commit nor in the
    companion."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)
    world.git.text(repository=world.target, args=["add", "-f", "--", MAP])
    world.git.text(repository=world.target, args=["commit", "-q", "-m", "the target's own map"])

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert outcome.code == EXIT_OK, outcome
    head = bound_head(world=world, outcome=outcome)
    assert BindOutput.of(out=outcome.out).moved == BIND_MOVED - {MAP}, outcome
    assert differing(root=world.target, files={MAP: MAP_TEXT}) == []
    assert world.tracked_in_target(relative=MAP), "the target no longer tracks its map"
    assert MAP not in world.tree(commit=head)
    assert existing(root=world.companion, paths=(MAP,)) == []


def argument_size(*, paths: Sequence[str]) -> int:
    """The characters `paths` take as arguments of one command line: each path and the one character that separates it
    from the next argument."""
    return sum(len(path) + 1 for path in paths)


def test_bind_commits_every_path_of_a_move_whose_paths_outgrow_one_git_status(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-5.1 ("present in the companion ... and committed"), design D6 step 5: a hidden spec directory of the main
    checkout holding `MANY_SPEC_FILE_COUNT` files makes the paths the bind commits hold more characters than the
    module's `ARGUMENT_BUDGET`, so its filter of those paths (`listed_paths`) runs one `git status` per batch of them.
    With `run_git` wrapped on the module to record the paths of each `git status` the bind runs, the bind exits 0, its
    commit holds every path (`BIND_TREE`, each file of that spec with its bytes and the spec's `target.json`), and the
    spec's files are gone from the target; the bind ran more than one `git status`, which together name each path to
    commit once, each naming at most `ARGUMENT_BUDGET` characters of paths (`argument_size`), each but the last too full
    to take the first path of the next."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_MAIN, NAME_RUN_GIT, NAME_ARGUMENT_BUDGET))
    budget = int(getattr(module, NAME_ARGUMENT_BUDGET))
    world = make_stage_one_world(base=tmp_path)
    write_files(root=world.target, files=MANY_SPEC_FILES)
    expected = sorted((*BIND_TREE, *MANY_SPEC_FILES, target_record_file(slug=MANY_SPEC_SLUG)))
    assert argument_size(paths=expected) > budget, f"the fixture's paths fit in one batch of {budget} characters"
    run_git = getattr(module, NAME_RUN_GIT)
    batches: List[Tuple[str, ...]] = []

    def recording_run_git(
        *, directory: Path, args: Sequence[str], remote: bool = False, message: Optional[bytes] = None
    ) -> Any:
        if GIT_STATUS in args:
            named = list(args)
            batches.append(tuple(named[named.index(END_OF_OPTIONS) + 1 :]))
        return run_git(directory=directory, args=args, remote=remote, message=message)

    monkeypatch.setattr(target=module, name=NAME_RUN_GIT, value=recording_run_git)

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    head = world.head_or_none(repository=world.companion)
    sizes = [argument_size(paths=batch) for batch in batches]
    listed = sorted(path for batch in batches for path in batch)
    full = all(size + argument_size(paths=following[:1]) > budget for size, following in zip(sizes, batches[1:]))
    problems = failed_checks(
        checks=(
            ("exit 0", outcome.code == EXIT_OK),
            ("the commit holds every path", head is not None and world.tree(commit=head) == expected),
            (
                "each file of the spec committed with its bytes",
                head is not None and world.blob_differences(commit=head, files=MANY_SPEC_FILES) == [],
            ),
            ("each file of the spec gone from the target", existing(root=world.target, paths=MANY_SPEC_FILES) == []),
            ("more than one git status", len(batches) > 1),
            ("the git status calls name each path to commit once", listed == expected),
            (f"each git status within {budget} characters of paths", all(size <= budget for size in sizes)),
            ("each git status but the last too full to take the next path", full),
        )
    )
    assert problems == [], f"{problems}: {outcome}; the path characters of each git status {sizes}"


# --- bind: recovery (design D6 "Order and recovery", § Error handling) ----------------------------------------------


def test_a_second_bind_deletes_a_moved_file_left_in_the_target(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Design D6 "Order and recovery" and § Error handling's step-7 row: after a completed bind, a moved work product
    put back in the target with its bytes (the state a failed step 7 leaves) is deleted by a second bind, which exits
    0 printing `moved <it>`, `nothing to commit` and `bound <checkout>`, makes no commit, pushes nothing, and leaves the
    root record's bytes as they were."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)
    first = run_bind(module=module, world=world, monkeypatch=monkeypatch)
    assert first.code == EXIT_OK, first
    write_files(root=world.target, files={MAP: MAP_TEXT})
    record = world.record_path(checkout=world.target).read_bytes()
    before = world.snapshot()

    second = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert second.code == EXIT_OK, second
    ordered = (NOTHING_TO_COMMIT, bound_line(world=world))
    assert BindOutput.of(out=second.out) == BindOutput(moved=frozenset({MAP}), copied=NOTHING, ordered=ordered), second
    assert existing(root=world.target, paths=(MAP,)) == []
    assert world.snapshot() == before, "the second bind made a commit or pushed"
    assert world.record_path(checkout=world.target).read_bytes() == record


def test_a_failed_bind_commit_writes_no_record_and_a_rerun_completes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """§ Error handling and design D6 "Order and recovery": a `pre-commit` hook of the companion that exits 1 fails the
    bind's commit: exit 1 with git's standard error (the hook's words), no `bound` line, no record, no commit and
    nothing staged in the companion, the target as it was. Once the hook is removed, a re-run commits the copies (the
    runtime among them, which it does not copy again: no `copied` line), then records and deletes."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)
    hooks = world.refusing_hooks()
    target_before = tree_state(root=world.target, skipped=GIT_SKIPPED)
    worktree_before = tree_state(root=world.worktree, skipped=GIT_SKIPPED)
    caplog.clear()

    failed = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert failed.code == EXIT_ERROR, failed
    assert HOOK_REFUSAL in said(outcome=failed, caplog=caplog), "git's standard error of the failed commit is not told"
    assert bound_line(world=world) not in failed.out.splitlines(), failed
    assert not world.record_path(checkout=world.target).exists(), "a failed commit wrote the root record"
    assert world.head_or_none(repository=world.companion) is None, "the companion holds a commit"
    assert world.git.lines(repository=world.companion, args=["ls-files"]) == [], "the add's paths stay staged"
    assert changed_entries(before=target_before, after=tree_state(root=world.target, skipped=GIT_SKIPPED)) == []
    assert changed_entries(before=worktree_before, after=tree_state(root=world.worktree, skipped=GIT_SKIPPED)) == []

    (hooks / PRE_COMMIT_HOOK).unlink()
    rerun = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert rerun.code == EXIT_OK, rerun
    head = bound_head(world=world, outcome=rerun)
    ordered = (committed_line(commit=head), PUSHED_LINE, bound_line(world=world))
    assert BindOutput.of(out=rerun.out) == BindOutput(moved=BIND_MOVED, copied=NOTHING, ordered=ordered), rerun
    assert world.tree(commit=head) == list(BIND_TREE)
    assert world.recorded_root() == world.companion.as_posix()
    assert existing(root=world.target, paths=MOVED_FROM_MAIN) == []
    assert existing(root=world.worktree, paths=WORKTREE_SPEC_FILES) == []


def test_a_bind_whose_copy_reads_back_other_bytes_records_and_deletes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.1 ("present in the companion with the same bytes"), design D6 step 4 and § Error handling's read-back row:
    with `write_atomically` replaced on `module.framework_settings` by one that appends `APPENDED_TO_THE_COPY` to the
    map's copy in the companion and writes every other file as given, the copy reads back other bytes than the bind
    gave it. The bind exits 1 naming the map; it prints no `moved`, `committed`, `pushed` or `bound` line; the
    companion and its origin hold no commit and nothing is staged; no root record is written; the target's main
    checkout and its linked worktree are as they were, nothing deleted."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_MAIN, NAME_FRAMEWORK_SETTINGS))
    settings = getattr(module, NAME_FRAMEWORK_SETTINGS)
    assert hasattr(settings, NAME_WRITE_ATOMICALLY), f"{settings.__name__} defines no {NAME_WRITE_ATOMICALLY}"
    world = make_stage_one_world(base=tmp_path)
    map_copy = world.companion / MAP
    write_atomically = getattr(settings, NAME_WRITE_ATOMICALLY)
    altered: List[Path] = []

    def altering_write_atomically(*, path: Path, data: bytes, name: str) -> None:
        if Path(path) == map_copy:
            altered.append(Path(path))
            data = data + APPENDED_TO_THE_COPY
        write_atomically(path=path, data=data, name=name)

    monkeypatch.setattr(target=settings, name=NAME_WRITE_ATOMICALLY, value=altering_write_atomically)
    target_before = tree_state(root=world.target, skipped=GIT_SKIPPED)
    worktree_before = tree_state(root=world.worktree, skipped=GIT_SKIPPED)
    caplog.clear()

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    printed = BindOutput.of(out=outcome.out)
    told = said(outcome=outcome, caplog=caplog)
    target_after = tree_state(root=world.target, skipped=GIT_SKIPPED)
    worktree_after = tree_state(root=world.worktree, skipped=GIT_SKIPPED)
    problems = failed_checks(
        checks=(
            ("exit 1", outcome.code == EXIT_ERROR),
            ("the map's copy written once, through the test's write", altered == [map_copy]),
            ("the failure names the map", MAP in told),
            ("no moved, committed, pushed or bound line", (printed.moved, printed.ordered) == (NOTHING, ())),
            ("no commit in the companion", world.head_or_none(repository=world.companion) is None),
            ("no branch in companion-origin.git", world.head_or_none(repository=world.companion_origin) is None),
            ("nothing staged in the companion", world.git.lines(repository=world.companion, args=["ls-files"]) == []),
            ("no root record", not world.record_path(checkout=world.target).exists()),
            ("the main checkout as it was", changed_entries(before=target_before, after=target_after) == []),
            ("the linked worktree as it was", changed_entries(before=worktree_before, after=worktree_after) == []),
        )
    )
    assert problems == [], f"{problems}: {outcome}; told {told!r}"


def test_a_bind_whose_seeded_gitignore_leaves_a_tracked_machine_file_unignored_copies_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-1.4 ("holds a `.gitignore` under which ... the machine settings ... are not ignored ... change nothing"),
    design D6 step 4 and § Error handling's row of a machine file the seeded `.gitignore` does not ignore: the companion
    holds no `.gitignore`, so D6 step 2 judges no ignore rule, and its commit tracks `config/framework.local.json` with
    the target's bytes, a path git never reports ignored. The bind seeds `.gitignore` and `.gitattributes`, judges the
    ignore rules again before any copy and exits 1 naming that file and the seeded `.gitignore` the companion keeps,
    printing nothing: the companion's `HEAD` as it was, nothing staged there, `companion-origin.git` holding no branch,
    no root record, the target's git common directory and status as they were, and of every entry under the world's
    base outside a `.git` only the companion's `.gitignore` and `.gitattributes` new, each holding its seed's lines. A
    re-run is refused at D6 step 2, naming the file, and changes nothing (`assert_bind_refused`)."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)
    tracked = {MACHINE_SETTINGS: MACHINE_FILES[MACHINE_SETTINGS]}
    head = world.commit_in(checkout=world.companion, files=tracked, message="the companion's own machine settings")
    assert not (world.companion / GITIGNORE).exists(), f"the fixture's companion holds a {GITIGNORE}"
    before = bind_state(world=world, checkout=world.companion)
    caplog.clear()

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    told = said(outcome=outcome, caplog=caplog)
    after = bind_state(world=world, checkout=world.companion)
    seeds = {GITATTRIBUTES: lines_text(lines=GITATTRIBUTES_LINES), GITIGNORE: lines_text(lines=GITIGNORE_LINES)}
    seeded = {f"{COMPANION_DIR_NAME}/{name}": encoded(text=text) for name, text in seeds.items()}
    problems = failed_checks(
        checks=(
            ("exit 1", outcome.code == EXIT_ERROR),
            ("nothing on standard output", outcome.out == NO_OUTPUT),
            ("the failure names the machine settings", MACHINE_SETTINGS in told),
            (f"the failure names the seeded {GITIGNORE} kept", SEEDED_GITIGNORE_KEPT in told),
            ("the companion's HEAD as it was", world.head_or_none(repository=world.companion) == head),
            ("nothing staged in the companion", world.staged() == []),
            ("no branch in companion-origin.git", world.head_or_none(repository=world.companion_origin) is None),
            ("no root record", not world.record_path(checkout=world.target).exists()),
            (
                "the target's git common directory as it was",
                changed_entries(before=before.common, after=after.common) == [],
            ),
            ("the target's status as it was", after.target_status == before.target_status),
            (
                "only the companion's seeds new under the base",
                changed_entries(before=before.files, after=after.files) == sorted(seeded),
            ),
            ("each seed holding its lines", {key: after.files.get(key) for key in seeded} == seeded),
        )
    )
    assert problems == [], f"{problems}: {outcome}; told {told!r}"

    rerun_before = bind_state(world=world, checkout=world.companion)
    caplog.clear()
    rerun = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert_bind_refused(
        world=world,
        outcome=rerun,
        before=rerun_before,
        checkout=world.companion,
        caplog=caplog,
        named=(MACHINE_SETTINGS,),
    )


def test_a_bind_whose_record_write_raises_keeps_its_commit_and_the_target(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-1.2, design D6 step 7 and "Order and recovery": with `write_root_record` replaced on
    `module.framework_settings` by a function raising `FrameworkRootError`, the bind calls it once, by keyword, with
    `start` the main checkout and `root` the companion, and exits 1 naming the error: no record, every moved file still
    in the target with its bytes, the companion's commit kept and pushed, no `bound` line."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_MAIN, NAME_FRAMEWORK_SETTINGS))
    settings = getattr(module, NAME_FRAMEWORK_SETTINGS)
    for name in (NAME_WRITE_ROOT_RECORD, NAME_FRAMEWORK_ROOT_ERROR):
        assert hasattr(settings, name), f"{settings.__name__} defines no {name}"
    calls: List[Tuple[Tuple[Any, ...], Dict[str, Any]]] = []

    def failing_write_root_record(*args: Any, **kwargs: Any) -> Path:
        calls.append((args, kwargs))
        raise settings.FrameworkRootError(message=RECORD_FAILURE_DETAIL)

    monkeypatch.setattr(target=settings, name=NAME_WRITE_ROOT_RECORD, value=failing_write_root_record)
    world = make_stage_one_world(base=tmp_path)
    target_before = tree_state(root=world.target, skipped=GIT_SKIPPED)
    worktree_before = tree_state(root=world.worktree, skipped=GIT_SKIPPED)
    caplog.clear()

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert outcome.code == EXIT_ERROR, outcome
    assert [(args, sorted(kwargs)) for args, kwargs in calls] == [((), sorted(WRITER_KEYWORDS))], calls
    keywords = calls[0][1]
    assert Path(keywords[KEYWORD_START]).resolve() == world.target, keywords
    assert Path(keywords[KEYWORD_ROOT]).resolve() == world.companion, keywords
    assert RECORD_FAILURE_DETAIL in said(outcome=outcome, caplog=caplog), "the writer's error is not told"
    assert not world.record_path(checkout=world.target).exists(), "a root record was written"
    assert changed_entries(before=target_before, after=tree_state(root=world.target, skipped=GIT_SKIPPED)) == []
    assert changed_entries(before=worktree_before, after=tree_state(root=world.worktree, skipped=GIT_SKIPPED)) == []
    head = bound_head(world=world, outcome=outcome)
    assert world.tree(commit=head) == list(BIND_TREE)
    assert world.tip() == head, "companion-origin.git's main is not the kept commit"
    lines = outcome.out.splitlines()
    assert committed_line(commit=head) in lines and bound_line(world=world) not in lines, outcome


def test_a_bind_whose_origin_is_unreachable_exits_3_and_binds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-3.1, design D5 and D6 step 6: the companion's `origin` naming a directory that does not exist, the fetch fails
    and the bind goes on: exit 3 (`EXIT_NOT_PUSHED`), standard error naming the fetch, `committed <commit>` then
    `bound <checkout>` with no `pushed` line, the commit kept, the record written, the moved files deleted."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)
    missing = (world.base / MISSING_ORIGIN_DIR_NAME).as_posix()
    world.git.text(repository=world.companion, args=["remote", "set-url", REMOTE_ORIGIN, missing])
    caplog.clear()

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    assert outcome.code == EXIT_NOT_PUSHED, outcome
    head = bound_head(world=world, outcome=outcome)
    ordered = (committed_line(commit=head), bound_line(world=world))
    assert BindOutput.of(out=outcome.out) == BindOutput(moved=BIND_MOVED, copied=BIND_COPIED, ordered=ordered), outcome
    assert WORD_FETCH in said(outcome=outcome, caplog=caplog), "standard error does not name the failed fetch"
    assert world.tree(commit=head) == list(BIND_TREE)
    assert world.recorded_root() == world.companion.as_posix()
    assert existing(root=world.target, paths=MOVED_FROM_MAIN) == []


def test_a_bind_whose_push_is_rejected_exits_3_and_binds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-3.1 "IF ... the push fails", design D5 and D6 step 6, § Error handling's "a rejected or failed push": with
    `companion-origin.git`'s `pre-receive` hook rejecting every push, the bind goes on: exit 3 (`EXIT_NOT_PUSHED`),
    `committed <commit>` then `bound <checkout>` with no `pushed` line, the commit kept in the companion,
    `companion-origin.git` holding no branch, standard error naming the push and git's standard error of it (the hook's
    words), the record written and the moved files deleted."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_stage_one_world(base=tmp_path)
    world.reject_pushes()
    caplog.clear()

    outcome = run_bind(module=module, world=world, monkeypatch=monkeypatch)

    head = bound_head(world=world, outcome=outcome)
    told = said(outcome=outcome, caplog=caplog)
    ordered = (committed_line(commit=head), bound_line(world=world))
    expected = BindOutput(moved=BIND_MOVED, copied=BIND_COPIED, ordered=ordered)
    recorded = (
        world.record_path(checkout=world.target).is_file() and world.recorded_root() == world.companion.as_posix()
    )
    problems = failed_checks(
        checks=(
            ("exit 3", outcome.code == EXIT_NOT_PUSHED),
            (
                "`committed <commit>` then `bound <checkout>`, no `pushed` line",
                BindOutput.of(out=outcome.out) == expected,
            ),
            ("the commit kept in the companion", world.tree(commit=head) == list(BIND_TREE)),
            ("no branch in companion-origin.git", world.head_or_none(repository=world.companion_origin) is None),
            ("standard error names the push", PUSH_STEP in told),
            ("standard error holds git's standard error of the push", PUSH_REJECTION in told),
            ("the root record names the companion", recorded),
            ("the moved files gone from the target", existing(root=world.target, paths=MOVED_FROM_MAIN) == []),
        )
    )
    assert problems == [], f"{problems}: {outcome}; told {told!r}"


# --- The companion's name: the origin grammar (issue #186 design C1 and § Data, AC-3.2) -----------------------------


def first_index(*, text: str, characters: str) -> int:
    """The index of the first of `characters` in `text`; its length where it holds none."""
    found = [index for index in (text.find(character) for character in characters) if index >= 0]
    return min(found) if found else len(text)


def after_last_user_end(*, text: str) -> str:
    """`text` after its last `@`; all of it where it holds none."""
    return text[text.rfind(USER_INFORMATION_END) + len(USER_INFORMATION_END) :]


def scheme_form(*, url: str) -> Optional[Tuple[str, str]]:
    """§ Data's scheme form: the host and the path of `url`; None where `url` starts with no scheme. The authority runs
    to the first `/`, `?` or `#` after `://`; the host is the text after its last `@`, up to that text's first `:`;
    the path is what follows the authority, up to its first `?` or `#`."""
    scheme = GRAMMAR_SCHEME_RE.match(string=url)
    if scheme is None:
        return None
    rest = url[scheme.end() :]
    end = first_index(text=rest, characters=AUTHORITY_END_CHARACTERS)
    host = after_last_user_end(text=rest[:end]).partition(PORT_START)[0]
    after = rest[end:]
    return host, after[: first_index(text=after, characters=PATH_END_CHARACTERS)]


def scp_form(*, url: str) -> Optional[Tuple[str, str]]:
    """§ Data's scp form of a text with no scheme: the host and the path; None where the text starts with a drive
    prefix (`<letter>:`), holds no `:`, or holds a `/` before its first `:`. The host is the text before that `:`,
    after its last `@`; the path is what follows the `:`."""
    if DRIVE_PREFIX_RE.match(string=url) is not None:
        return None
    before, colon, path = url.partition(SCP_PATH_START)
    if not colon or PATH_SEPARATOR in before:
        return None
    return after_last_user_end(text=before), path


def expected_location(*, url: str) -> Optional[Tuple[str, Tuple[str, ...]]]:
    """§ Data's answer for `url`, worked out by this module: the host case folded and the parts of the path, which
    loses one leading `/`, then one trailing `/`, then one trailing `.git`, and is split on `/`. None where neither form
    reads `url`, the host is empty, a part is empty, `.` or `..`, or there are fewer than two parts."""
    read = scheme_form(url=url)
    if read is None:
        read = scp_form(url=url)
    if read is None:
        return None
    host, path = read
    trimmed = path.removeprefix(PATH_SEPARATOR).removesuffix(PATH_SEPARATOR).removesuffix(GIT_SUFFIX)
    parts = tuple(trimmed.split(sep=PATH_SEPARATOR))
    if not host or len(parts) < MINIMUM_PARTS or any(part in NOT_NAMES for part in parts):
        return None
    return host.casefold(), parts


@dataclass(frozen=True)
class GrammarCase:
    """One origin text and the user information drawn into it, empty where none was."""

    url: str
    user_information: str = NO_OUTPUT


def is_name(text: str) -> bool:
    """A part § Data keeps: not empty, `.` or `..`."""
    return text not in NOT_NAMES


NAMES = st.text(alphabet=NAME_ALPHABET, min_size=1, max_size=NAME_MAX_SIZE).filter(condition=is_name)
#: Half the paths of names only, half of parts drawn from names, empty parts, `.` and `..`.
PART_LISTS = st.one_of(
    st.lists(elements=NAMES, max_size=PARTS_MAX_SIZE),
    st.lists(elements=st.one_of(NAMES, st.sampled_from(elements=NOT_NAMES)), min_size=1, max_size=PARTS_MAX_SIZE),
)
#: A host of drawn case; the scp form's of two or more characters, since a one-letter host with no user before it is
#: the drive prefix.
HOSTS = st.text(alphabet=HOST_ALPHABET, min_size=1, max_size=HOST_MAX_SIZE)
SCP_HOSTS = st.text(alphabet=HOST_ALPHABET, min_size=2, max_size=HOST_MAX_SIZE)
SCHEME_NAMES = st.one_of(
    st.sampled_from(elements=KNOWN_SCHEMES), st.from_regex(regex=SCHEME_NAME_PATTERN, fullmatch=True)
)
PORTS = st.from_regex(regex=PORT_PATTERN, fullmatch=True)
USER_TEXTS = st.text(alphabet=USER_ALPHABET, max_size=USER_MAX_SIZE)
PASSWORD_TEXTS = st.text(alphabet=PASSWORD_ALPHABET, max_size=USER_MAX_SIZE)


@st.composite
def path_texts(draw: st.DrawFn) -> str:
    """Drawn parts joined with `/`, then `.git` or not, then a trailing `/` or not."""
    parts = draw(strategy=PART_LISTS)
    suffix = GIT_SUFFIX if draw(strategy=st.booleans()) else NO_OUTPUT
    ending = PATH_SEPARATOR if draw(strategy=st.booleans()) else NO_OUTPUT
    return f"{PATH_SEPARATOR.join(parts)}{suffix}{ending}"


@st.composite
def users(draw: st.DrawFn) -> str:
    """A user: drawn text, then `USER_MARK`."""
    return f"{draw(strategy=USER_TEXTS)}{USER_MARK}"


@st.composite
def scheme_urls(draw: st.DrawFn) -> GrammarCase:
    """The scheme form: a drawn scheme, user information (a user, with a password or not) or none, a host, a port or
    none, then `/` and a path."""
    user_information = NO_OUTPUT
    if draw(strategy=st.booleans()):
        user_information = draw(strategy=users())
        if draw(strategy=st.booleans()):
            user_information = f"{user_information}{USER_PASSWORD_SEPARATOR}{draw(strategy=PASSWORD_TEXTS)}"
    authority = draw(strategy=HOSTS)
    if user_information:
        authority = f"{user_information}{USER_INFORMATION_END}{authority}"
    if draw(strategy=st.booleans()):
        authority = f"{authority}{PORT_START}{draw(strategy=PORTS)}"
    url = f"{draw(strategy=SCHEME_NAMES)}{SCHEME_END}{authority}{PATH_SEPARATOR}{draw(strategy=path_texts())}"
    return GrammarCase(url=url, user_information=user_information)


@st.composite
def scp_urls(draw: st.DrawFn) -> GrammarCase:
    """The scp form: a user and `@` or neither, a host of two or more characters, `:`, a `/` or none, and a path."""
    user = draw(strategy=users()) if draw(strategy=st.booleans()) else NO_OUTPUT
    prefix = f"{user}{USER_INFORMATION_END}" if user else NO_OUTPUT
    leading = PATH_SEPARATOR if draw(strategy=st.booleans()) else NO_OUTPUT
    url = f"{prefix}{draw(strategy=SCP_HOSTS)}{SCP_PATH_START}{leading}{draw(strategy=path_texts())}"
    return GrammarCase(url=url, user_information=user)


@st.composite
def local_paths(draw: st.DrawFn) -> GrammarCase:
    """A local path: one starting with a drive letter, `:` and `/`, a backslash or nothing (the path's `/` that
    separator), or one starting with `/`, `./`, `../` or its first part."""
    path = draw(strategy=path_texts())
    if not draw(strategy=st.booleans()):
        return GrammarCase(url=f"{draw(strategy=st.sampled_from(elements=LOCAL_PREFIXES))}{path}")
    letter = draw(strategy=st.sampled_from(elements=DRIVE_LETTERS))
    separator = draw(strategy=st.sampled_from(elements=DRIVE_SEPARATORS))
    joined = path.replace(PATH_SEPARATOR, separator) if separator else path
    return GrammarCase(url=f"{letter}{SCP_PATH_START}{separator}{joined}")


REMOTE_TEXTS = st.one_of(scheme_urls(), scp_urls(), local_paths())

#: The origins of `URL_CASES`, one of each form, and the clauses of § Data one at a time.
GRAMMAR_HTTPS = GrammarCase(url=f"https://{USER_INFORMATION}@{HOST_PATH}", user_information=USER_INFORMATION)
GRAMMAR_SSH = GrammarCase(url=f"ssh://{SSH_USER}@{HOST_PATH}", user_information=SSH_USER)
GRAMMAR_SCP = GrammarCase(url=f"{SSH_USER}@{SCP_PATH}", user_information=SSH_USER)
#: The host case folded, its port dropped; the parts keep their case; `.git/` dropped.
GRAMMAR_CASED = GrammarCase(url="HTTPS://Example.INVALID:8443/Team/Target.git/")
GRAMMAR_THREE_PARTS = GrammarCase(
    url=f"ssh://{SSH_USER}@example.invalid:2222/group/sub/project.git", user_information=SSH_USER
)
GRAMMAR_QUERY = GrammarCase(url="https://example.invalid/team/target?ref=main#top")
#: The authority ends at `?`, so the path is empty.
GRAMMAR_QUERY_FIRST = GrammarCase(url="https://example.invalid?team/target")
GRAMMAR_EMPTY_FIRST_PART = GrammarCase(url="https://example.invalid//team/target")
GRAMMAR_ONE_PART = GrammarCase(url=ONE_PART_URL, user_information=USER_INFORMATION)
GRAMMAR_DOT_DOT = GrammarCase(url="https://example.invalid/team/../target")
#: An empty host.
GRAMMAR_FILE = GrammarCase(url="file:///srv/team/target.git")
GRAMMAR_SCP_NO_USER = GrammarCase(url="example.invalid:/team/target.git/")
GRAMMAR_SCP_NO_HOST = GrammarCase(url=f"{SSH_USER}@:team/target", user_information=SSH_USER)
#: A two-letter host is no drive prefix; a one-letter one is.
GRAMMAR_TWO_LETTER_HOST = GrammarCase(url="ab:team/target")
GRAMMAR_DRIVE_RELATIVE = GrammarCase(url="c:team/target")
GRAMMAR_DRIVE_SLASH = GrammarCase(url="C:/team/target.git")
GRAMMAR_DRIVE_BACKSLASH = GrammarCase(url="C:\\team\\target")
GRAMMAR_POSIX = GrammarCase(url="/srv/team/target.git")
#: A `/` before the first `:`: a local path, not the scp form.
GRAMMAR_SLASH_BEFORE_COLON = GrammarCase(url="./team:x/target")


def holds_user_information(*, location: Any, text: str) -> bool:
    """Whether `text`, drawn user information, is in the host or in a part of `location`; an empty text is in none."""
    return bool(text) and (text in location.host or any(text in part for part in location.parts))


def test_remote_location_reads_the_url_grammar(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.2, design C1 and § Data, Hypothesis over origins of the scheme form (a drawn scheme, user information or
    none, a port or none), of the scp form (a user or none, a host of two or more characters) and local paths,
    drive-letter ones included, each with a host of drawn case and parts drawn from names, empty, `.` and `..`, then
    `.git` and `/` or not: `remote_location` answers `RemoteLocation(host=<host case folded>, parts=<parts>)` of the
    host and the parts § Data reads exactly where it reads the text as the scheme or the scp form, whatever strategy
    drew it, the host is not empty and there are two or more parts, each a name (`expected_location`), else None; an
    answer's `path` joins its parts with `/`, and no answer holds the user information."""
    module = load_script(monkeypatch=monkeypatch, names=COMPANION_NAME_NAMES, design=DESIGN_COMPANION_NAME)
    remote_location = getattr(module, NAME_REMOTE_LOCATION)
    location_class = getattr(module, NAME_REMOTE_LOCATION_CLASS)

    @hypothesis.settings(max_examples=GRAMMAR_EXAMPLE_COUNT, deadline=None)
    @hypothesis.given(case=REMOTE_TEXTS)
    @hypothesis.example(case=GRAMMAR_HTTPS)
    @hypothesis.example(case=GRAMMAR_SSH)
    @hypothesis.example(case=GRAMMAR_SCP)
    @hypothesis.example(case=GRAMMAR_CASED)
    @hypothesis.example(case=GRAMMAR_THREE_PARTS)
    @hypothesis.example(case=GRAMMAR_QUERY)
    @hypothesis.example(case=GRAMMAR_QUERY_FIRST)
    @hypothesis.example(case=GRAMMAR_EMPTY_FIRST_PART)
    @hypothesis.example(case=GRAMMAR_ONE_PART)
    @hypothesis.example(case=GRAMMAR_DOT_DOT)
    @hypothesis.example(case=GRAMMAR_FILE)
    @hypothesis.example(case=GRAMMAR_SCP_NO_USER)
    @hypothesis.example(case=GRAMMAR_SCP_NO_HOST)
    @hypothesis.example(case=GRAMMAR_TWO_LETTER_HOST)
    @hypothesis.example(case=GRAMMAR_DRIVE_RELATIVE)
    @hypothesis.example(case=GRAMMAR_DRIVE_SLASH)
    @hypothesis.example(case=GRAMMAR_DRIVE_BACKSLASH)
    @hypothesis.example(case=GRAMMAR_POSIX)
    @hypothesis.example(case=GRAMMAR_SLASH_BEFORE_COLON)
    def the_grammar(case: GrammarCase) -> None:
        answer = remote_location(url=case.url)
        expected = expected_location(url=case.url)
        wanted = None if expected is None else location_class(host=expected[0], parts=expected[1])
        located = isinstance(answer, location_class)
        problems = failed_checks(
            checks=(
                ("the answer is § Data's reading", answer == wanted),
                ("its path joins its parts with /", not located or answer.path == PATH_SEPARATOR.join(answer.parts)),
                (
                    "no answer holds the user information",
                    not located or not holds_user_information(location=answer, text=case.user_information),
                ),
            )
        )
        assert problems == [], f"{problems}: {case.url!r} answered {answer!r}; § Data reads {wanted!r}"

    the_grammar()


# --- The companion's name: the companion checkout (issue #186 design C1, AC-3.2) ------------------------------------


@dataclass(frozen=True)
class OriginCase:
    """One directory `companion_location` refuses, and the origin URL no message may hold (None where there is
    none)."""

    checkout: Path
    url: Optional[str]


def a_subdirectory_of_a_checkout(*, world: StageOneWorld) -> OriginCase:
    """C1's first read: a directory below the top of a checkout that has an `origin`."""
    checkout = world.new_companion(path=world.companion)
    below = checkout / SUBDIRECTORY_NAME
    below.mkdir()
    return OriginCase(checkout=below, url=world.origin_url(checkout=checkout))


def a_directory_of_no_checkout(*, world: StageOneWorld) -> OriginCase:
    """C1's first read: a directory that is no git checkout."""
    plain = world.base / PLAIN_DIR_NAME
    write_text(path=plain / NOTE_FILENAME, text=NOTE_TEXT)
    return OriginCase(checkout=plain, url=None)


def a_checkout_without_origin(*, world: StageOneWorld) -> OriginCase:
    """C1's second read: the top of a checkout whose `origin` was removed."""
    checkout = world.new_companion(path=world.companion)
    url = world.origin_url(checkout=checkout)
    world.git.text(repository=checkout, args=["remote", "remove", REMOTE_ORIGIN])
    return OriginCase(checkout=checkout, url=url)


def an_origin_that_is_a_local_path(*, world: StageOneWorld) -> OriginCase:
    """§ Data refuses the origin: the path of `companion-origin.git` (a drive-letter one on Windows)."""
    checkout = world.new_companion(path=world.companion)
    return OriginCase(checkout=checkout, url=world.origin_url(checkout=checkout))


def an_origin_of_one_part(*, world: StageOneWorld) -> OriginCase:
    """§ Data refuses the origin: an https URL of one part, holding user information (`ONE_PART_URL`)."""
    checkout = world.new_companion(path=world.companion)
    world.git.text(repository=checkout, args=["remote", "set-url", REMOTE_ORIGIN, ONE_PART_URL])
    return OriginCase(checkout=checkout, url=ONE_PART_URL)


#: Each refusal: its arrangement, C1's problem it names, and its id.
ORIGIN_REFUSALS: Tuple[Tuple[Callable[..., OriginCase], str, str], ...] = (
    (a_subdirectory_of_a_checkout, PROBLEM_NOT_THE_TOP, "a-subdirectory-of-a-checkout"),
    (a_directory_of_no_checkout, PROBLEM_NOT_THE_TOP, "a-directory-of-no-checkout"),
    (a_checkout_without_origin, PROBLEM_NO_ORIGIN, "a-checkout-without-origin"),
    (an_origin_that_is_a_local_path, PROBLEM_NO_REPOSITORY, "an-origin-that-is-a-local-path"),
    (an_origin_of_one_part, PROBLEM_NO_REPOSITORY, "an-https-origin-of-one-part-holding-user-information"),
)


@pytest.mark.parametrize(
    argnames=("arrange", "problem"),
    argvalues=[(arrange, problem) for arrange, problem, _ in ORIGIN_REFUSALS],
    ids=[label for _, _, label in ORIGIN_REFUSALS],
)
def test_companion_location_refuses_a_checkout_without_origin(
    arrange: Callable[..., OriginCase],
    problem: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.2, design C1: `companion_location` raises `CompanionOriginError`, a `CompanionError`, whose message names
    C1's problem and neither other one: `it is not the top of a git checkout` for a directory below the top of a
    checkout and for a directory of no checkout, `it has no origin` for a checkout without `origin`, and `its origin
    names no repository` for an `origin` § Data refuses (a local repository's path; an https URL of one part holding
    user information). Neither its message, its details, standard output, standard error nor the log holds the origin
    URL, the user information or its password."""
    names = (*COMPANION_NAME_NAMES, NAME_COMPANION_ERROR)
    module = load_script(monkeypatch=monkeypatch, names=names, design=DESIGN_COMPANION_NAME)
    origin_error = getattr(module, NAME_COMPANION_ORIGIN_ERROR)
    companion_location = getattr(module, NAME_COMPANION_LOCATION)
    world = StageOneWorld(base=tmp_path)
    case = arrange(world=world)
    caplog.set_level(level=logging.DEBUG)
    caplog.clear()
    captured = io.StringIO()
    errors = io.StringIO()

    with contextlib.redirect_stdout(new_target=captured), contextlib.redirect_stderr(new_target=errors):
        with pytest.raises(expected_exception=origin_error) as raised:
            companion_location(checkout=case.checkout)

    error = raised.value
    said_texts = (str(error), error.message, *error.details, captured.getvalue(), errors.getvalue(), caplog.text)
    told = LINE_FEED.join(said_texts)
    secrets = [text for text in (case.url, USER_INFORMATION, USER_PASSWORD) if text]
    named = [text for text in ORIGIN_PROBLEMS if text in error.message]
    problems = failed_checks(
        checks=(
            (
                f"{NAME_COMPANION_ORIGIN_ERROR} is a {NAME_COMPANION_ERROR}",
                issubclass(origin_error, getattr(module, NAME_COMPANION_ERROR)),
            ),
            (f"the message names {problem!r} and neither other problem", named == [problem]),
            (
                "no message, output or log holds the origin URL or its user information",
                [secret for secret in secrets if secret in told] == [],
            ),
        )
    )
    assert problems == [], f"{problems}: {case}; told {told!r}"


# --- The companion's name: companion mode (issue #186 design C1, UB-1) ----------------------------------------------

#: Each case: the mode record's `mode` (None: no record), whether the target holds the marker, whether the clone is in
#: companion mode, and its id.
BOUND_COMPANION_CASES: Tuple[Tuple[Optional[str], bool, bool, str], ...] = (
    (None, False, False, "no-mode-record-not-installed"),
    (None, True, False, "no-mode-record-committed-by-the-marker"),
    (MODE_COMMITTED, False, False, "a-committed-record"),
    (MODE_NO_COMMIT, False, True, "a-no-commit-record-the-control"),
)


@pytest.mark.parametrize(
    argnames=("mode", "marker", "bound"),
    argvalues=[(mode, marker, bound) for mode, marker, bound, _ in BOUND_COMPANION_CASES],
    ids=[label for _, _, _, label in BOUND_COMPANION_CASES],
)
def test_bound_companion_is_none_outside_no_commit(
    mode: Optional[str], marker: bool, bound: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """UB-1, design C1: the clone bound to the companion by its root record, `bound_companion` of its `Clone` answers
    None where the mode record is absent (the install state not-installed, or committed by the marker) or holds
    committed, and, the control, the companion checkout, resolved, where the record holds no-commit."""
    names = (*COMPANION_NAME_NAMES, NAME_CLONE)
    module = load_script(monkeypatch=monkeypatch, names=names, design=DESIGN_COMPANION_NAME)
    world = make_world(base=tmp_path)
    if mode is not None:
        record = world.common(checkout=world.target) / MODE_RECORD_FILENAME
        write_text(path=record, text=json_text(document={FIELD_MODE: mode}))
    if marker:
        write_text(path=world.target / MARKER, text=WORK_PRODUCTS[MARKER])
    assert world.record_path(checkout=world.target).is_file(), "the fixture's clone is not bound"
    clone = getattr(module, NAME_CLONE).at(root=world.target)

    answer = getattr(module, NAME_BOUND_COMPANION)(clone=clone)

    expected = world.companion if bound else None
    assert answer == expected, f"{NAME_BOUND_COMPANION} answered {answer!r}, not {expected!r}"
