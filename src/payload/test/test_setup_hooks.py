"""Tests for scripts/setup_hooks.py, the setup step that points a clone's local ``core.hooksPath`` at ``.githooks``
(issue #209, design C2) or, in a no-commit install, at the framework hook directory ``<git common dir>/framework-hooks``
(issue #179, design C4 and C5): the clauses of #209's design § Correctness Properties for AC-1.3, AC-1.4, AC-2.1 to
AC-2.3, AC-3.2, UB-6, UB-7, UB-8, UB-10 and UB-11 that the setup step carries, and the rows of #179's design
§ Correctness Properties for AC-1.1 to AC-1.9, AC-5.1, AC-5.2, AC-5.3, AC-5.5, AC-5.6, AC-6.2, UB-2's committed row
given a ``--hook-source`` that does not exist, and UB-3; the setup rows of issue #176's ``change.md`` for AC-3 and
UB-1, the local ``push.default nothing`` of a no-commit install; and the rows of issue #229's design § Testing Strategy
for AC-1.1 to AC-3.4, AC-4.1 and AC-4.2 and its properties P1 and P2: the selection and the record of design C2 and C4,
and the guarded config write of design C3.

Loading: every row asserts that ``setup_hooks.py`` is a file of the payload scripts before it touches it, so a missing
script fails each row on that assertion, never at collection. In-process rows load it by path, afresh under a name of
its own that ``sys.modules`` holds until the test ends, as ``test_install_mode.py`` ``load_by_path`` does, and read each
name only after an ``assert hasattr`` naming it; a row that passes a keyword #179's design C4 adds (``hook_source`` of
``enable``, ``hooks`` of ``resolves``) or #229's design C3 adds (``common`` of ``_write_config``) first asserts it with
``inspect.signature``. The command line runs as a child,
``python -X utf8 <script>``; its ``--session-start`` form runs as the gate runs it, under ``-I`` (design C4 step 3). A
row that judges the setup command ``python scripts/setup_hooks.py`` runs a copy of the script at
``<project>/scripts/setup_hooks.py``, the gate's ``<framework root>/scripts/setup_hooks.py``.

The no-commit rows (#179): a work tree with no ``.githooks`` under a no-commit install-mode record; the command line
given ``--hook-source`` naming this checkout's ``templates/githooks``; ``enable`` and ``session_start`` in process with
``AnsweringGit`` where a row sets the value read back after the write. The chain record is read as JSON, its members
through ``FIELD_SCOPE`` and ``FIELD_VALUE``. Each in-process no-commit row first asserts ``NO_COMMIT_NAMES``, the pieces
design C4 and C5 build the no-commit branch from.

The #176 rows: real git reads ``push.default`` back in the scratch clone, and a ``git push`` with no refspec goes to a
local bare remote with the hooks off. A failing write and a wrong read-back need a fake runner, so those rows run the
command line in process: ``main`` given ``--hook-source``, with ``PushDefaultRunners`` in place of the module's
``LocalGit``. Each runner it gives is a ``PushDefaultGit``, which passes every call to the real ``LocalGit`` except the
``push.default`` step it answers. Such a row judges ``main``'s exit status and the line ``_setup`` logs at ERROR, which
the command line writes on standard error.

The #229 rows (design C3): every config write of the setup step passes through ``_write_config``, which copies
``<common>/config`` aside as a ``config.framework-backup-*`` first and, after a damaging write, restores the file from
that copy and fails. The three forms run in process from the top of a work tree whose config holds a
``[remote "origin"]`` section and no ``core.hooksPath``: the command line as ``main``, with ``OneRunner`` in place of
the module's ``LocalGit``; ``enable`` as the installer calls it, given the hook source in a no-commit install; and
``session_start``, over framework hooks in place in a no-commit install. Each takes a runner of the ``ConfigWriteGit``
kind, which passes every call to the real ``LocalGit`` and counts a ``git config`` call naming ``core.hooksPath`` or
``push.default`` with no read option as a write. ``CopyCheckingGit`` records at each write whether a copy holds the
config's bytes; ``DamagingGit``, after ccet's ``_truncating_writer``, applies one ``Damage`` around the write it is
given: a truncation, the removal of a line or of the ``[remote "origin"]`` section, a changed value, a line git cannot
parse appended, or ``config.lock`` planted before the write or after it. A form's failure is read where it reports it:
the line ``_setup`` logs at ERROR, the line ``session_start`` prints, or the message of the error ``enable`` raises,
whose ``restored`` and ``copy`` a row reads with ``getattr``. P1 drives ``_write_config(git=, common=, arguments=)``
with a ``DamagingGit`` over one module-scoped clone whose config each example rewrites. A prior setting is an entry
``git config --local --list -z`` lists before the write; the entries are compared per key as multisets, the written key
aside (design § Data "Prior settings"). The writes are ``core.hooksPath`` in each mode, ``push.default`` and the record
``framework.gitHookCommand`` (design C2 ``write_record``), which ``ConfigWriteGit`` counts as a write too; a
``session_start`` form runs in a work tree with no record, so it selects again and writes the record last.

The #229 rows of design C2 and C4: the setup step starts each candidate of ``HOOK_COMMANDS`` in order and records the
first working one in the local ``framework.gitHookCommand``. A row that judges the selection puts ``FakeCandidates`` in
place of the module's seams ``lookup_command`` and ``run_probe``, after asserting that each seam takes the keywords the
fakes take: they answer per name with one outcome of design C2's ``probe`` table and start no process, so no row
depends on the Pythons of the machine. P2 enumerates every assignment of the table's outcomes to the members of
``HOOK_COMMANDS`` inside the row. A row that runs a form on this host's PATH asserts first, through ``host_command()``,
that ``select_command`` finds a working candidate there; ``World.project()`` records that command first, so a session
start's command part is silent (AC-3.4) and the rows that keep exact outputs keep them. ``host_command()`` and every
name of the selection are read inside a row, never at import (``test/test_git_hooks.py`` loads this module at import).
Every #229 C2 and C4 row, and every row whose world records the command, first asserts ``select_command``.

Names this module pins beyond design C2's list: an error's text is its ``message``; ``ScopedValue`` has ``scope`` and
``value``; ``session_start`` returns its exit status; the copies of ``install_mode``'s record constants are
``RECORD_FILENAME``, ``FIELD_MODE`` and ``MODES``, and the copy of ``framework_settings.GIT_LOCAL_ENV`` is
``GIT_LOCAL_ENV``; ``enable``'s result has ``skipped``.

Isolation (design § Testing Strategy): this machine's system config sets ``core.hooksPath``, and the test temporary
directory lies inside a work tree. Every row therefore points ``GIT_CONFIG_SYSTEM`` and ``GIT_CONFIG_GLOBAL`` at files
of its own under ``tmp_path``, empty unless the row sets a foreign value, sets ``GIT_CEILING_DIRECTORIES`` to
``tmp_path.parent`` and ``HOME`` to a directory under ``tmp_path`` (so ``~/`` expands to a known place), and removes
``GIT_CONFIG_NOSYSTEM``, all through ``pytest.MonkeyPatch``, or, for #179's AC-1.2 property, in the child mapping
``World.environment`` gives. The fixtures' own git children run with this process's environment less every ``GIT_``
variable, plus those values; their commits carry ``-c core.hooksPath=<empty dir>`` and an identity. "Listing" is
``git config -z --show-scope --get-all core.hooksPath``, read without that option, parsed by the ``scope NUL value NUL``
layout the ``effective`` rows pin against the git that runs the test.

Hypothesis (a dev dependency) drives three properties: #209's AC-1.3 and #179's AC-1.2, both over ``foreign_cases``,
and #229's P1 over ``guarded_write_cases``. Each ``@given`` signature takes a module-scoped world and no function-scoped
fixture; the fixture's clone records no command, and each example records ``host_command()`` inside the row. The
AC-1.3 and P1 examples isolate git through ``pytest.MonkeyPatch.context()``, the AC-1.2 example passes its child the
world's own mapping. #229's P2 is enumerated, not drawn: its assignments are few. Every drawn foreign value
passes through a ``foreign-hooks`` or ``foreign hooks`` directory and one drawn segment without a path separator, so
none can name the work tree's ``.githooks`` or the framework hook directory.

``MALFORMED_RECORDS`` is module-level: ``test/test_git_hooks.py`` loads this module by path for it.

Run: ``python scripts/run_tests.py src/payload/test/test_setup_hooks.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import ast
import functools
import importlib
import importlib.util
import inspect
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
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, FrozenSet, List, Mapping, Optional, Sequence, Tuple

import hypothesis
import pytest
from hypothesis import strategies as st

PAYLOAD_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PAYLOAD_ROOT / "scripts"
SCRIPT_NAME = "setup_hooks.py"
SCRIPT = SCRIPTS_DIR / SCRIPT_NAME
MISSING_SCRIPT = f"{SCRIPT} is not a file: the setup step setup_hooks.py is not written yet (issue #209, design C2)"
LOADED_NAME_PREFIX = "setup_hooks_under_test_"
_LOAD_COUNT = itertools.count()
SCRIPT_SUFFIX = ".py"
ATTRIBUTE_FILE = "__file__"
WINDOWS_OS_NAME = "nt"
ON_WINDOWS = os.name == WINDOWS_OS_NAME

# --- The sibling scripts whose constants the setup step copies (design C2, Deviations flagged 5) ----------------------
INSTALL_MODE_MODULE = "install_mode"
SETTINGS_MODULE = "framework_settings"
UPDATE_CHECK_MODULE = "framework_update_check"
#: `install_mode` imports the other two by name from its own directory.
SIBLING_SCRIPTS = (INSTALL_MODE_MODULE, SETTINGS_MODULE, UPDATE_CHECK_MODULE)
#: The interpreter's list of standard-library top-level modules (Python 3.10+; CI runs 3.10).
STDLIB_MODULE_NAMES = "stdlib_module_names"
MODULE_SEPARATOR = "."
PYTHON_FLOOR = (3, 9)

# --- The names this module reads, each only after an `assert hasattr` -----------------------------------------------
NAME_BASE_ERROR = "SetupHooksError"
NAME_NO_HOOKS_ERROR = "NoHooksDirectoryError"
NAME_MODE_RECORD_ERROR = "ModeRecordError"
NAME_GIT_WRITE_ERROR = "GitWriteError"
NAME_NOT_EFFECTIVE_ERROR = "NotEffectiveError"
NAME_SCOPED_VALUE = "ScopedValue"
NAME_LOCAL_GIT = "LocalGit"
NAME_EFFECTIVE = "effective"
NAME_RESOLVES = "resolves"
NAME_NO_COMMIT = "no_commit"
NAME_ENABLE = "enable"
NAME_SESSION_START = "session_start"
NAME_GIT_LOCAL_ENV = "GIT_LOCAL_ENV"
NAME_RECORD_FILENAME = "RECORD_FILENAME"
NAME_FIELD_MODE = "FIELD_MODE"
NAME_MODES = "MODES"
ENABLE_NAMES = (NAME_ENABLE, NAME_LOCAL_GIT, NAME_BASE_ERROR)
NAME_WORKTREE_VALUE_ERROR = "WorktreeValueError"
NAME_READ_CHAIN = "read_chain"
NAME_WRITE_CHAIN = "write_chain"
NAME_CHAINED_DIRECTORY = "chained_directory"
NAME_MIRROR_NAMES = "mirror_names"
#: The pieces #179's design C4 and C5 build the no-commit branch of `enable` and `session_start` from: each in-process
#: no-commit row asserts them before it calls either.
NO_COMMIT_NAMES = (
    NAME_WORKTREE_VALUE_ERROR,
    NAME_READ_CHAIN,
    NAME_WRITE_CHAIN,
    NAME_CHAINED_DIRECTORY,
    NAME_MIRROR_NAMES,
)
#: The keywords #179's design C4 adds: `enable(*, root, git, hook_source=None)` and `resolves(*, top, value, hooks)`.
KEYWORD_HOOK_SOURCE = "hook_source"
KEYWORD_HOOKS = "hooks"

# --- Children -------------------------------------------------------------------------------------------------------
CHILD_TIMEOUT_SECONDS = 120
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
ISOLATED_FLAG = "-I"
X_OPTION_FLAG = "-X"
UTF8_MODE = "utf8"
SESSION_START_OPTION = "--session-start"
OPTION_HOOK_SOURCE = "--hook-source"
NO_OUTPUT = ""

# --- Exit statuses (design C2, the command line) --------------------------------------------------------------------
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_NOT_JUDGED = 3

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: this module's fixtures and the setup step need it"
GIT_SUCCESS = 0
#: `git config --get-all`: "Returns error code 1 if key is not present" (git-scm git-config).
GIT_KEY_ABSENT = 1
#: `git config --unset-all` of a key no file sets.
GIT_NOTHING_TO_UNSET = 5
#: The prefixes git puts before an error line; "naming git's error" is judged on the text after them.
GIT_MESSAGE_PREFIXES = ("error: ", "fatal: ")
COMMAND_FLAG = "-c"
TRUNK_BRANCH = "main"
GIT_INIT = ("init", "--quiet", "-b", TRUNK_BRANCH)
GIT_ADD_ALL = ("add", "--all")
GIT_COMMIT = ("commit", "--quiet", "-m", "the tracked hooks")
WORKTREE_ADD = ("worktree", "add", "--quiet", "--detach")
REV_PARSE_TOP = ("rev-parse", "--show-toplevel")
REV_PARSE_COMMON = ("rev-parse", "--git-common-dir")
STATUS_ALL = ("status", "--porcelain", "--untracked-files=all")
IDENTITY = (COMMAND_FLAG, "user.name=test", COMMAND_FLAG, "user.email=test@example.invalid")
NO_SIGNING = (COMMAND_FLAG, "commit.gpgsign=false")
CONFIG = "config"
HOOKS_PATH_KEY = "core.hooksPath"
FILE_OPTION = "--file"
ADD_OPTION = "--add"
LOCAL_OPTION = "--local"
WORKTREE_OPTION = "--worktree"
GET_OPTION = "--get"
#: Every option of a `git config` read starts with it (`--get`, `--get-all`); a call naming the key without one writes.
GET_PREFIX = "--get"
UNSET_ALL_OPTION = "--unset-all"
WORKTREE_CONFIG_KEY = "extensions.worktreeConfig"
TRUE_VALUE = "true"
#: Design C2 `effective`'s read.
EFFECTIVE_READ = (CONFIG, "--type=path", "-z", "--show-scope", "--get-all", HOOKS_PATH_KEY)
#: Design § Correctness Properties' listing, read with `-z` so a value with spaces parses.
LISTING_READ = (CONFIG, "-z", "--show-scope", "--get-all", HOOKS_PATH_KEY)
HOOKS_DIR_NAME = ".githooks"
#: The one write of design C2 `enable` step 5 and `session_start` step 5.
LOCAL_WRITE = (CONFIG, LOCAL_OPTION, HOOKS_PATH_KEY, HOOKS_DIR_NAME)
ENTRY_SEPARATOR = b"\x00"
SCOPE_SYSTEM = "system"
SCOPE_GLOBAL = "global"
SCOPE_LOCAL = "local"
SCOPE_WORKTREE = "worktree"
LOCAL_ENTRY = (SCOPE_LOCAL, HOOKS_DIR_NAME)

# --- The isolation (design § Testing Strategy) ----------------------------------------------------------------------
GIT_VARIABLE_PREFIX = "GIT_"
CONFIG_SYSTEM_VARIABLE = "GIT_CONFIG_SYSTEM"
CONFIG_GLOBAL_VARIABLE = "GIT_CONFIG_GLOBAL"
CEILING_VARIABLE = "GIT_CEILING_DIRECTORIES"
NO_SYSTEM_VARIABLE = "GIT_CONFIG_NOSYSTEM"
HOME_VARIABLE = "HOME"

# --- The files ------------------------------------------------------------------------------------------------------
SYSTEM_CONFIG_NAME = "system.gitconfig"
GLOBAL_CONFIG_NAME = "global.gitconfig"
HOME_DIR_NAME = "home"
NO_HOOKS_DIR_NAME = "no-hooks"
PROJECT_DIR_NAME = "project"
LINKED_DIR_NAME = "linked-worktree"
OUTSIDE_DIR_NAME = "outside-git"
SUBDIRECTORY_NAME = "sub"
INSTALLED_DIR_NAME = "scripts"
PROPERTY_BASE_NAME = "setup-hooks-property"
NO_COMMIT_PROPERTY_BASE_NAME = "setup-hooks-no-commit-property"
HOOK_PRE_COMMIT = "pre-commit"
HOOK_PRE_PUSH = "pre-push"
HOOK_NAMES = (HOOK_PRE_COMMIT, HOOK_PRE_PUSH)
HOOK_BYTES = b"# a tracked hook of the fixture\n"
NOT_EXECUTABLE_MODE = 0o644
EXECUTE_BITS = stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
CONFIG_FILE_NAME = "config"
LOCK_FILE_NAME = "config.lock"
BROKEN_CONFIG = b"[core\n"
PRE_COMMIT_CONFIG_NAME = ".pre-commit-config.yaml"
BASELINE_NAME = ".secrets.baseline"
WITH_DETECT_SECRETS = b"repos:\n  - repo: local\n    hooks:\n      - id: detect-secrets\n"
WITHOUT_DETECT_SECRETS = b"repos:\n  - repo: local\n    hooks:\n      - id: ruff\n"
BASELINE_BYTES = b"{}\n"

# --- The no-commit install (issue #179, design C4 and C5) ------------------------------------------------------------
CHECKOUT_ROOT = PAYLOAD_ROOT.parents[1]
#: The hook source every no-commit row names: this checkout's `templates/githooks`, as a release export holds it.
HOOK_SOURCE = CHECKOUT_ROOT / "templates" / "githooks"
FRAMEWORK_HOOKS_DIR_NAME = "framework-hooks"
CHAIN_RECORD_FILENAME = "framework-hooks-chain.json"
FIELD_SCOPE = "scope"
FIELD_VALUE = "value"
#: git's own hooks directory in the common directory: the chained directory where no value is recorded (DL-005).
DEFAULT_HOOKS_DIR_NAME = "hooks"
GIT_DIR_NAME = ".git"
COMMIT_MSG = "commit-msg"
PREPARE_COMMIT_MSG = "prepare-commit-msg"
#: A file of a chained directory whose name is no githooks name, so it is never mirrored.
NOT_A_HOOK_NAME = "h"
CHAINED_HOOK_BYTES = b"#!/bin/sh\nexit 0\n"
CHAINED_HOOK_MODE = 0o755
EDITED_COPY_BYTES = b"# a framework hook edited after setup\n"
README_NAME = "README.md"
README_BYTES = b"# the target project\n"
#: The value husky's `prepare` script writes at local scope (requirements Requirement 5).
HUSKY_VALUE = ".husky/_"
EMPTY_VALUE = ""
TARGET_HOOKS_DIR_NAME = "target-hooks"
SOURCE_DIR_NAME = "hook-source"
ABSENT_SOURCE_NAME = "no-such-hook-source"
FRESH_COPY_NAME = "fresh-copy"
WITH_SOURCE_DIR_NAME = "given-a-hook-source"
WITHOUT_SOURCE_DIR_NAME = "given-no-hook-source"

# --- The mode record (install_mode.py, design C2 `no_commit`) -------------------------------------------------------
RECORD_FILENAME = "framework-install-mode.json"
FIELD_MODE = "mode"
FIELD_EXTRA = "note"
EXTRA_VALUE = "a member every reader ignores"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
OTHER_MODE = "elsewhere"
NUMBER_MODE = 1
JSON_INDENT = 2
LINE_FEED = "\n"
NOT_UTF8_BYTE = b"\xff"
NOT_JSON_BYTES = b"{not json"

# --- Values ---------------------------------------------------------------------------------------------------------
SYSTEM_VALUE = "system-hooks"
GLOBAL_VALUE = "global-hooks"
SECOND_GLOBAL_VALUE = "global hooks/second"
#: A worktree-scope value that does not hold the word `worktree`, so naming the scope is judged apart from the value.
WORKTREE_VALUE = "per-checkout-hooks"
OTHER_DIR_VALUE = "other-hooks"

# --- The lines (design C2, the table of forms) ----------------------------------------------------------------------
LINE_SET = "core.hooksPath: set the local value to .githooks"
REPLACING = "{line}, replacing the {scope} value {value}"
#: What `REPLACING` adds to a line, which a line that replaced no value does not hold.
REPLACING_WORD = ", replacing the "
LINE_SYSTEM_NOTE = "note: the system core.hooksPath {value} no longer applies to this clone"
LINE_BASELINE_NOTE = (
    "note: .secrets.baseline is missing and .pre-commit-config.yaml runs detect-secrets: "
    "detect-secrets scan > .secrets.baseline"
)
ERROR_NO_HOOKS = "{path} is not a directory"
ERROR_STILL = "core.hooksPath is still {value} from the {scope} scope"
ERROR_OUTRANKS = ", which outranks the local .githooks"
ERROR_WRITE_FAILED = "git config --local core.hooksPath .githooks failed: "
ERROR_RECORD = "is not a readable install-mode record"
SESSION_REPAIRED = "GIT HOOKS: set the local core.hooksPath to .githooks"
SESSION_NO_VALUE = "; no value was set"
SESSION_FAILED = "GIT HOOKS NOT ENABLED: "
SESSION_RUN = ". Run: {command}"
RUN_PREFIX = "Run: "
SETUP_COMMAND_IN_TOP = "python scripts/setup_hooks.py"
SETUP_COMMAND_ELSEWHERE = "python {path}"
QUOTED = '"{text}"'
SESSION_RUN_IN_TOP = SESSION_RUN.format(command=SETUP_COMMAND_IN_TOP)

# --- The no-commit lines (#179 design C4 and C5, the tables of lines) ------------------------------------------------
NO_COMMIT_SET = "core.hooksPath: set the local value to {directory}"
ALSO_CHAINS = "; also chains "
#: What separates the names a line lists after `ALSO_CHAINS`: commas, whitespace, or both.
NAME_SEPARATORS = re.compile(pattern=r"[,\s]+")
ERROR_WORKTREE = "core.hooksPath is {value} from the worktree scope, which outranks any local value"
OUTRANKS_DIRECTORY = "outranks the local {directory}"
IS_STILL = "is still"
ERROR_NOT_A_FILE = "{path} is not a file"
SESSION_NO_COMMIT_SET = "GIT HOOKS: set the local core.hooksPath to {directory}"
SESSION_ALSO_CHAINS = "GIT HOOKS: {directory} also chains {names}"
HOOK_SOURCE_PLACEHOLDER = f" {OPTION_HOOK_SOURCE} <staging>/templates/githooks"
SESSION_RUN_NO_COMMIT = f"{SESSION_RUN_IN_TOP}{HOOK_SOURCE_PLACEHOLDER}"
#: What every repaired line of `--session-start` starts with, in either install.
SESSION_SET_PREFIX = "GIT HOOKS: set the local core.hooksPath to "

# --- The no-commit push setting (issue #176, change.md AC-3 and UB-1) ------------------------------------------------
PUSH_DEFAULT_KEY = "push.default"
PUSH_DEFAULT_NOTHING = "nothing"
#: The write and the read-back the no-commit setup step makes after the `core.hooksPath` read-back (#176 AC-3).
PUSH_DEFAULT_WRITE = (CONFIG, LOCAL_OPTION, PUSH_DEFAULT_KEY, PUSH_DEFAULT_NOTHING)
PUSH_DEFAULT_READ = (CONFIG, LOCAL_OPTION, GET_OPTION, PUSH_DEFAULT_KEY)
#: The step a failed write is named by: `git config --local push.default nothing`.
PUSH_DEFAULT_WRITE_STEP = " ".join((GIT_PROGRAM, *PUSH_DEFAULT_WRITE))
#: Every `push.default` value at every scope, read as the `core.hooksPath` listing is.
PUSH_DEFAULT_LISTING = (CONFIG, "-z", "--show-scope", "--get-all", PUSH_DEFAULT_KEY)
#: The line the no-commit setup step prints after its set line.
PUSH_DEFAULT_LINE = "push.default: set the local value to nothing"
#: A value read back that is not `nothing`: `matching` pushes every branch of the same name on both ends (git-scm
#: git-config, push.default).
OTHER_PUSH_DEFAULT = "matching"
#: git's default since Git 2.0 (git-scm git-config, push.default): a push with no refspec sends the current branch to
#: its upstream of the same name.
SIMPLE_PUSH_DEFAULT = "simple"
BARE_REMOTE_DIR_NAME = "remote.git"
REMOTE_NAME = "origin"
GIT_INIT_BARE = ("init", "--quiet", "--bare", "-b", TRUNK_BRANCH)
REMOTE_ADD = ("remote", "add", REMOTE_NAME)
PUSH = "push"
PUSH_SET_UPSTREAM = (PUSH, "--quiet", "--set-upstream", REMOTE_NAME, TRUNK_BRANCH)
DRY_RUN_OPTION = "--dry-run"
REV_PARSE = "rev-parse"
HEAD_REF = "HEAD"
TRUNK_REF = f"refs/heads/{TRUNK_BRANCH}"
LATER_FILE_NAME = "later.txt"
LATER_FILE_BYTES = b"a file committed after setup\n"
INSTALL_COMMITTED = "committed-install"
INSTALL_NO_COMMIT = "no-commit-install"
NAME_MAIN = "main"

# --- The selection and the record (issue #229, design C2 and C4, § Data "The record") --------------------------------
NAME_SELECT_COMMAND = "select_command"
NAME_HOOK_COMMANDS = "HOOK_COMMANDS"
NAME_LOOKUP_COMMAND = "lookup_command"
NAME_RUN_PROBE = "run_probe"
NAME_PROBE_TIMEOUT = "PROBE_TIMEOUT_SECONDS"
NAME_NO_HOOK_COMMAND_ERROR = "NoHookCommandError"
NAME_FIND_COMMAND = "find_command"
NAME_PROBE = "probe"
NAME_RECORD_KEY = "RECORD_KEY"
#: The names every #229 C2 and C4 row reads, `select_command` first: a setup step without the selection fails each row
#: on that one assertion.
SELECTION_NAMES = (
    NAME_SELECT_COMMAND,
    NAME_HOOK_COMMANDS,
    NAME_LOOKUP_COMMAND,
    NAME_RUN_PROBE,
    NAME_PROBE_TIMEOUT,
    NAME_NO_HOOK_COMMAND_ERROR,
)
CITED_229_C2 = "#229 design C2"
#: The keywords of the seams: `lookup_command` is bound to `find_command(*, name, search_path, windows)`, and
#: `run_probe(*, program)`; each is asserted on the real seam, so the fakes are called as the seams are.
KEYWORD_NAME = "name"
KEYWORD_SEARCH_PATH = "search_path"
KEYWORD_WINDOWS = "windows"
KEYWORD_PROGRAM = "program"
SEAM_KEYWORDS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    (NAME_LOOKUP_COMMAND, (KEYWORD_NAME, KEYWORD_SEARCH_PATH, KEYWORD_WINDOWS)),
    (NAME_RUN_PROBE, (KEYWORD_PROGRAM,)),
)
#: `Probe`'s fields (design C2 `probe`); `select_command` answers with the working candidate's name or its `Probe`.
FIELD_PROBE_NAME = "name"
PROBE_FIELDS = (FIELD_PROBE_NAME, "path", "working", "did")
PATH_VARIABLE = "PATH"
#: The rows that tell the first candidate from a later one need two; the design's are `python` and `python3`.
MIN_CANDIDATES = 2
#: The record (design § Data "The record"): the local key, its read, and the write `World` records a command with.
COMMAND_RECORD_KEY = "framework.gitHookCommand"
REPLACE_ALL_OPTION = "--replace-all"
GET_ALL_OPTION = "--get-all"
RECORD_READ = (CONFIG, LOCAL_OPTION, GET_ALL_OPTION, COMMAND_RECORD_KEY)
#: A recorded value that is no member of `HOOK_COMMANDS`: never started, it counts as not working (design C4).
NOT_A_CANDIDATE = "not-a-hook-command"
#: The value P1's record write sets (design § Testing Strategy AC-1.1's earlier record).
RECORDED_PYTHON3 = "python3"
#: The lines of design C4 and § Error handling for the selection.
LINE_COMMAND = "framework.gitHookCommand: set the local value to {command}, the command the git hooks start with"
SESSION_COMMAND_SET = (
    "GIT HOOKS: set the local framework.gitHookCommand to {command}, the command the git hooks start with"
)
NO_COMMAND_MESSAGE = "no Python command on this PATH runs Python 3.9 or later: {reasons}"
SESSION_NO_COMMAND = (
    "GIT HOOKS CANNOT RUN: no Python command on this PATH runs Python 3.9 or later ({reasons}); every commit and push "
    "fails until one of them runs Python 3.9 or later"
)
CANDIDATE_REASON = "{name}: {did}"
REASONS_SEPARATOR = "; "

# --- The `probe` table's outcomes, as the fakes give them (issue #229 design C2 `probe`) -----------------------------
OUTCOME_NOT_FOUND = "not-found"
OUTCOME_STORE_ALIAS = "store-alias"
OUTCOME_NO_START = "cannot-start"
OUTCOME_TIMEOUT = "times-out"
OUTCOME_WORKING = "working"
OUTCOME_OLD = "older-than-3.9"
OUTCOME_FAILED = "exits-non-zero"
OUTCOME_NO_VERSION = "prints-no-version"
#: A working candidate at the floor itself, beside the table's rows.
OUTCOME_FLOOR = "working-at-3.9"
#: The eight rows of the table, in its order: P2 assigns them to the members of `HOOK_COMMANDS`.
OUTCOME_KINDS = (
    OUTCOME_NOT_FOUND,
    OUTCOME_STORE_ALIAS,
    OUTCOME_NO_START,
    OUTCOME_TIMEOUT,
    OUTCOME_WORKING,
    OUTCOME_OLD,
    OUTCOME_FAILED,
    OUTCOME_NO_VERSION,
)
PROBE_CASES = (*OUTCOME_KINDS, OUTCOME_FLOOR)
WORKING_KINDS = frozenset((OUTCOME_WORKING, OUTCOME_FLOOR))
#: Found nowhere, or the Store alias: never started (design C2, § Security Considerations).
UNSTARTED_KINDS = frozenset((OUTCOME_NOT_FOUND, OUTCOME_STORE_ALIAS))
#: The directory of the Microsoft Store alias (`hooklib.STORE_ALIAS_MARK`).
STORE_ALIAS_DIR_NAME = "WindowsApps"
FAKE_COMMANDS_DIR_NAME = "fake-commands"
FAKE_PATH_ENTRIES = ("fake-path-first", "fake-path-second")
#: The only argument of the `OSError` the fake `run_probe` raises: its `strerror` is None, so its reason is this text.
NO_START_REASON = "simulated: this fake candidate cannot start"
#: The fakes' answers: the version each prints, a failing exit's status and standard error, and a non-version output.
PROBE_VERSIONS = {OUTCOME_WORKING: "3.10", OUTCOME_FLOOR: "3.9", OUTCOME_OLD: "3.8"}
#: `sys.exit(sys.version_info < (3, 9))`, design C2's `PROBE_SOURCE`, exits 1 below the floor.
OLD_STATUS = 1
FAILED_STATUS = 2
FAILED_ERRORS = b"simulated: the interpreter\n  failed to start\n"
FAILED_ERRORS_FOLDED = "simulated: the interpreter failed to start"
NO_VERSION_OUTPUT = "no-version-here"
#: What design C2's `probe` table says a candidate did, per outcome.
DID_TEMPLATES: Dict[str, str] = {
    OUTCOME_NOT_FOUND: "not found on PATH",
    OUTCOME_STORE_ALIAS: "{path} is the Microsoft Store alias",
    OUTCOME_NO_START: "{path} could not start: {reason}",
    OUTCOME_TIMEOUT: "{path} did not finish within {bound} seconds",
    OUTCOME_WORKING: "{path} runs Python {version}",
    OUTCOME_FLOOR: "{path} runs Python {version}",
    OUTCOME_OLD: "{path} runs Python {version}, older than 3.9",
    OUTCOME_FAILED: "{path} exited {status}: {errors}",
    OUTCOME_NO_VERSION: "{path} printed {output}, not a Python version",
}

# --- The guarded config write (issue #229, design C3, § Data "The copy" and "Prior settings") ------------------------
NAME_WRITE_CONFIG = "_write_config"
NAME_REPLACE = "_replace"
#: The keyword design C3 adds: `_write_config(*, git, common, arguments)`.
KEYWORD_COMMON = "common"
#: The design a keyword comes from, as `require_keyword` names it.
CITED_179_C4 = "#179 design C4"
CITED_229_C3 = "#229 design C3"
#: `GitWriteError`'s fields (design C3 step 6): whether the restore succeeded, and the copy's path.
ATTRIBUTE_RESTORED = "restored"
ATTRIBUTE_COPY = "copy"
#: The keys of the setup step's config writes: `core.hooksPath` in each mode, `push.default`, and the record
#: (`git config --local --replace-all framework.gitHookCommand <command>`, #229 design C2 `write_record`).
WRITTEN_KEYS = (HOOKS_PATH_KEY, PUSH_DEFAULT_KEY, COMMAND_RECORD_KEY)
#: The copies `_write_config` makes of `<common>/config`, one per write (design § Data "The copy").
BACKUP_GLOB = "config.framework-backup-*"
#: `git config --local --list -z`: each entry is `key LF value NUL`, or `key NUL` for a key with no value (git-scm
#: git-config, `-z`).
LIST_LOCAL = (CONFIG, LOCAL_OPTION, "--list", "-z")
KEY_VALUE_SEPARATOR = "\n"
ENTRY_TERMINATOR = "\x00"
SETTING_DECODE_ERRORS = "surrogateescape"
#: The mode the damage rows give the config file where `os.name != "nt"`, which git's writes and the restore keep
#: (design C3 `_restore` step 2).
CONFIG_MODE = 0o640
#: The remote every guarded work tree holds: its URL is a value no failure may name (design § Security Considerations).
REMOTE_URL = "https://example.invalid/sff-test-remote.git"
REMOTE_FETCH = f"+refs/heads/*:refs/remotes/{REMOTE_NAME}/*"
REMOTE_HEADER = f'[remote "{REMOTE_NAME}"]'
#: A line git cannot parse: the remote's section header with no closing `]` (git `config.c`, "bad config line").
UNCLOSED_REMOTE_HEADER = f'[remote "{REMOTE_NAME}"'
REMOTE_URL_NAME = "url"
REMOTE_FETCH_NAME = "fetch"
#: A key of three or more parts is named with its subsection masked (design § Data "Prior settings").
MASKED_URL_KEY = "remote.*.url"
MASKED_FETCH_KEY = "remote.*.fetch"
UNMASKED_URL_KEY = f"remote.{REMOTE_NAME}.url"
UNMASKED_FETCH_KEY = f"remote.{REMOTE_NAME}.fetch"
#: What no failure text holds: a value of the config file, or a key with its subsection.
NEVER_NAMED = (REMOTE_URL, UNMASKED_URL_KEY, UNMASKED_FETCH_KEY)
#: What a value change adds to the value it changes.
CHANGED_SUFFIX = b"-changed"
LINE_ENDS = b"\r\n"
SECTION_START = b"["
#: A `name = value` line of a config file, its name the first group.
VALUE_LINE = re.compile(pattern=rb"^[ \t]*([A-Za-z][A-Za-z0-9-]*)[ \t]*=")
#: The texts of design § Error handling: the damage, and whether the restore succeeded.
DAMAGE_UNREADABLE = "git cannot read "
#: The whole damage where git cannot read the config file after the write, up to git's error, which follows it.
UNREADABLE_BEFORE_ERROR = "git cannot read {config} after it: "
DAMAGE_PRIOR = "the prior setting "
DAMAGE_MISSING = " is missing after it"
DAMAGE_OTHER_VALUE = " holds another value after it"
FIELD_CONFIG = "config"
FIELD_COPY = "copy"
RESTORED = "; restored {config} from {copy}"
RESTORED_WORD = "; restored "
RESTORE_FAILED = "; the restore of {config} failed: "
COPY_IS = "; the copy is {copy}"
#: The reason a fake `_replace` gives when it refuses the rename of the lock over the config file.
RENAME_REFUSED_TEXT = "simulated: the rename of the lock over the config file is refused"
#: The forms of the setup step (requirements Glossary "Setup step"), each run in process.
FORM_COMMAND_LINE = "command-line"
FORM_ENABLE = "enable"
FORM_SESSION_START = "session-start"
#: What the in-process forms read: `select_command` first, since each form now selects (#229 design C4), then `main`,
#: `enable` and `session_start`, the runner class `main` builds, and the errors.
FORM_NAMES = (
    NAME_SELECT_COMMAND,
    NAME_MAIN,
    NAME_ENABLE,
    NAME_SESSION_START,
    NAME_LOCAL_GIT,
    NAME_BASE_ERROR,
    NAME_GIT_WRITE_ERROR,
)


def replacing(*, line: str, scope: str, value: str) -> str:
    return REPLACING.format(line=line, scope=scope, value=value)


def command_line(*, command: str) -> str:
    """The command line's last line in either mode, naming the command it recorded (#229 design C4 `LINE_COMMAND`)."""
    return LINE_COMMAND.format(command=command)


# --- Text and files -------------------------------------------------------------------------------------------------


def as_text(*, data: object) -> str:
    if isinstance(data, bytes):
        return data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    return str(data)


def described(*, completed: subprocess.CompletedProcess[Any]) -> str:
    stdout = as_text(data=completed.stdout)
    stderr = as_text(data=completed.stderr)
    return f"{completed.args}: exit {completed.returncode}\n--- stdout\n{stdout}\n--- stderr\n{stderr}"


def folded(*, text: str) -> str:
    """`text` with its whitespace folded to single spaces."""
    return " ".join(text.split())


def git_error_core(*, stderr: bytes) -> str:
    """git's error line folded to one line, without the `error: ` or `fatal: ` git puts before it."""
    text = folded(text=as_text(data=stderr))
    for prefix in GIT_MESSAGE_PREFIXES:
        if text.startswith(prefix):
            return text[len(prefix) :]
    return text


def printed_lines(*, text: str) -> List[str]:
    """The lines of `text` that hold more than whitespace."""
    return [line for line in text.splitlines() if line.strip()]


def write_bytes(*, path: Path, data: bytes) -> None:
    """Write `data` exactly (no newline translation), creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def json_bytes(*, document: object) -> bytes:
    """`document` as JSON, indent 2, and a line feed."""
    return f"{json.dumps(obj=document, indent=JSON_INDENT)}{LINE_FEED}".encode(encoding=TEXT_ENCODING)


def record_bytes(*, mode: object) -> bytes:
    """`install_mode`'s record: one JSON object holding `mode`."""
    return json_bytes(document={FIELD_MODE: mode})


def write_hooks(*, project: Path) -> None:
    """The tracked hooks `.githooks/pre-commit` and `.githooks/pre-push`, mode 0o644 where the file system keeps one."""
    for name in HOOK_NAMES:
        path = project / HOOKS_DIR_NAME / name
        write_bytes(path=path, data=HOOK_BYTES)
        if not ON_WINDOWS:
            path.chmod(mode=NOT_EXECUTABLE_MODE)


def hook_modes(*, project: Path) -> Dict[str, int]:
    return {name: (project / HOOKS_DIR_NAME / name).stat().st_mode for name in HOOK_NAMES}


def entry_bytes(*, entries: Sequence[Tuple[str, str]]) -> bytes:
    """What a `-z --show-scope` read prints for `entries`: `scope NUL value NUL` each, in order."""
    return b"".join(f"{scope}\x00{value}\x00".encode(encoding=TEXT_ENCODING) for scope, value in entries)


def parse_entries(*, output: bytes) -> List[Tuple[str, str]]:
    """The `scope NUL value NUL` entries of a `-z --show-scope` read, in git's order."""
    assert output.endswith(ENTRY_SEPARATOR), f"{output!r} does not end in NUL"
    pieces = output[: -len(ENTRY_SEPARATOR)].split(sep=ENTRY_SEPARATOR)
    fields = [piece.decode(encoding=TEXT_ENCODING) for piece in pieces]
    assert len(fields) % 2 == 0, f"{output!r} is not a sequence of scope NUL value NUL entries"
    return list(zip(fields[0::2], fields[1::2]))


def parse_settings(*, output: bytes) -> List[Tuple[str, Optional[str]]]:
    """The entries of a `git config --list -z`, in git's order: `key LF value NUL` each, or `key NUL` for a key with
    no value, whose value is None (#229 design § Data "Prior settings")."""
    text = output.decode(encoding=TEXT_ENCODING, errors=SETTING_DECODE_ERRORS)
    assert not text or text.endswith(ENTRY_TERMINATOR), f"{output!r} does not end in NUL"
    entries: List[Tuple[str, Optional[str]]] = []
    for piece in text.split(sep=ENTRY_TERMINATOR)[:-1]:
        parts = piece.split(sep=KEY_VALUE_SEPARATOR, maxsplit=1)
        entries.append((parts[0], parts[1] if len(parts) > 1 else None))
    return entries


def setting_values(*, entries: Sequence[Tuple[str, Optional[str]]], key: str) -> Counter[Optional[str]]:
    """The values `entries` give `key`, counted as a multiset."""
    return Counter(value for name, value in entries if name == key)


def changed_settings(
    *, before: Sequence[Tuple[str, Optional[str]]], after: Sequence[Tuple[str, Optional[str]]], written: str
) -> List[str]:
    """The keys of `before`, but `written` compared without case, whose values `after` does not hold as the same
    multiset: each a prior setting missing after the write or holding another value (#229 design § Data "Prior
    settings"), sorted."""
    keys = {key for key, _ in before if key.lower() != written.lower()}
    return sorted(
        key for key in keys if setting_values(entries=before, key=key) != setting_values(entries=after, key=key)
    )


def scoped(*, scope: str, values: Sequence[str]) -> List[Tuple[str, str]]:
    return [(scope, value) for value in values]


def listing_after_enable(*, system: Sequence[str], global_values: Sequence[str]) -> List[Tuple[str, str]]:
    """The listing once the local `.githooks` is written: every foreign value still at its scope, then the local one."""
    return [*scoped(scope=SCOPE_SYSTEM, values=system), *scoped(scope=SCOPE_GLOBAL, values=global_values), LOCAL_ENTRY]


# --- The no-commit files (#179 design C4 and C5) --------------------------------------------------------------------


def directory_forms(*, directory: Path) -> Tuple[str, ...]:
    """The spellings a line may name `directory` by: in forward slashes, as the local value is written (design C4
    step 3.6), and in this OS's own."""
    return tuple(dict.fromkeys((directory.as_posix(), str(directory))))


def path_forms(*, path: Path) -> Tuple[str, ...]:
    """The spellings an error may name `path` by: as given and resolved, each in forward slashes and in this OS's."""
    candidates = (path, path.resolve())
    return tuple(dict.fromkeys(form for candidate in candidates for form in directory_forms(directory=candidate)))


def record_holds(*, scope: Optional[str], value: Optional[str]) -> Dict[str, Optional[str]]:
    """The chain record's one object (design C4 `write_chain`): the scope and value replaced, null where none was."""
    return {FIELD_SCOPE: scope, FIELD_VALUE: value}


def read_record(*, path: Path) -> object:
    """The chain record at `path`, parsed as UTF-8 JSON."""
    return json.loads(s=path.read_bytes().decode(encoding=TEXT_ENCODING))


def file_or_none(*, path: Path) -> Optional[bytes]:
    """`path`'s bytes, or None where it is not a file."""
    return path.read_bytes() if path.is_file() else None


def entry_names(*, directory: Path) -> List[str]:
    """The names `directory` holds, sorted."""
    return sorted(path.name for path in directory.iterdir())


def tree_snapshot(*, root: Path, skip: Sequence[str] = ()) -> Dict[str, Optional[bytes]]:
    """Every entry under `root`, but those under a top-level name in `skip`, by its `/`-separated relative path: a
    file's bytes, None for a directory."""
    snapshot: Dict[str, Optional[bytes]] = {}
    for path in sorted(root.rglob(pattern="*")):
        relative = path.relative_to(root)
        if relative.parts[0] not in skip:
            snapshot[relative.as_posix()] = file_or_none(path=path)
    return snapshot


def tree_names(*, root: Path) -> List[str]:
    """The `/`-separated relative path of every file and directory under `root`, sorted."""
    return sorted(path.relative_to(root).as_posix() for path in root.rglob(pattern="*"))


def write_chained(*, directory: Path, names: Sequence[str]) -> None:
    """A chained hook under each of `names` in `directory`, executable where `os.name != "nt"`."""
    for name in names:
        path = directory / name
        write_bytes(path=path, data=CHAINED_HOOK_BYTES)
        if not ON_WINDOWS:
            path.chmod(mode=CHAINED_HOOK_MODE)


def place_framework_hooks(*, hooks: Path) -> None:
    """The framework hooks as the setup step leaves them, without running it: the hook source's `pre-commit` and
    `pre-push` copied into `hooks`, executable where `os.name != "nt"`."""
    hooks.mkdir(parents=True, exist_ok=True)
    for name in HOOK_NAMES:
        target = hooks / name
        shutil.copyfile(src=HOOK_SOURCE / name, dst=target)
        if not ON_WINDOWS:
            target.chmod(mode=stat.S_IMODE(target.stat().st_mode) | EXECUTE_BITS)


def read_back_elsewhere(*, hooks: Path) -> Tuple[Tuple[str, str], ...]:
    """A value read back after the write whose last entry is a `worktree` value elsewhere (#179 AC-1.4, AC-5.3)."""
    return ((SCOPE_LOCAL, hooks.as_posix()), (SCOPE_WORKTREE, WORKTREE_VALUE))


# --- The git world of one row ---------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ConfigState:
    """Every byte the setup step could write, and the listing: `<common>/config`, the system and the global file."""

    common_config: bytes
    system: bytes
    global_config: bytes
    listing: Tuple[Tuple[str, str], ...]


class World:
    """The git world of one row under `base`: its system and global config files, a home directory, an empty hooks
    directory for the fixtures' own commits, and the repositories the row makes, all real git."""

    def __init__(self, *, base: Path) -> None:
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        self.base = base
        self.system = base / SYSTEM_CONFIG_NAME
        self.global_config = base / GLOBAL_CONFIG_NAME
        self.home = base / HOME_DIR_NAME
        self.no_hooks = base / NO_HOOKS_DIR_NAME
        self.home.mkdir(parents=True, exist_ok=True)
        self.no_hooks.mkdir(parents=True, exist_ok=True)
        self.set_scopes()

    def variables(self) -> Dict[str, str]:
        """The isolation: git's system and global files, the ceiling at the parent of `base`, and the home."""
        return {
            CONFIG_SYSTEM_VARIABLE: str(self.system),
            CONFIG_GLOBAL_VARIABLE: str(self.global_config),
            CEILING_VARIABLE: str(self.base.parent),
            HOME_VARIABLE: str(self.home),
        }

    def isolate(self, *, patch: pytest.MonkeyPatch) -> None:
        """Set the isolation in this process's environment until `patch` is undone."""
        for name, value in self.variables().items():
            patch.setenv(name=name, value=value)
        patch.delenv(name=NO_SYSTEM_VARIABLE, raising=False)

    def environment(self) -> Dict[str, str]:
        """The fixtures' child environment: this process's without any `GIT_` variable (a `GIT_DIR` set by a hook
        that runs the suite would point git elsewhere), then the isolation."""
        inherited = {key: value for key, value in os.environ.items() if not key.upper().startswith(GIT_VARIABLE_PREFIX)}
        return {**inherited, **self.variables()}

    def run_git(self, *, cwd: Path, args: Sequence[str]) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            args=[GIT_PROGRAM, *args],
            cwd=str(cwd),
            env=self.environment(),
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=CHILD_TIMEOUT_SECONDS,
            check=False,
        )

    def git(self, *, cwd: Path, args: Sequence[str], allowed: Sequence[int] = (GIT_SUCCESS,)) -> bytes:
        """One git command of the fixture; an exit status outside `allowed` is an assertion naming it."""
        completed = self.run_git(cwd=cwd, args=args)
        assert completed.returncode in allowed, f"git {' '.join(args)} in {cwd}: {described(completed=completed)}"
        return completed.stdout

    def project(self, *, name: str = PROJECT_DIR_NAME, hooks: bool = True, record: bool = True) -> Path:
        """A new `git init -b main` repository whose local `framework.gitHookCommand` first records `host_command()`,
        so a session start's command part is silent (#229 design § Testing Strategy, AC-3.4), unless `record` is False;
        holding the tracked hooks unless `hooks` is False."""
        command = host_command() if record else None
        path = self.base / name
        path.mkdir(parents=True)
        self.git(cwd=path, args=GIT_INIT)
        if command is not None:
            self.record_command(project=path, command=command)
        if hooks:
            write_hooks(project=path)
        return path

    def no_commit_project(self, *, name: str = PROJECT_DIR_NAME, record: bool = True) -> Path:
        """A new repository holding an untracked `README.md` and no `.githooks`, under a no-commit install-mode
        record (#179), its command recorded as `project` records it."""
        path = self.project(name=name, hooks=False, record=record)
        write_bytes(path=path / README_NAME, data=README_BYTES)
        write_bytes(path=self.common(cwd=path) / RECORD_FILENAME, data=record_bytes(mode=MODE_NO_COMMIT))
        return path

    def hooks_off(self) -> List[str]:
        return [COMMAND_FLAG, f"{HOOKS_PATH_KEY}={self.no_hooks.as_posix()}"]

    def commit_all(self, *, project: Path) -> None:
        """Everything in `project` added and committed, with the fixture's identity and its hooks off."""
        self.git(cwd=project, args=GIT_ADD_ALL)
        self.git(cwd=project, args=[*IDENTITY, *NO_SIGNING, *self.hooks_off(), *GIT_COMMIT])

    def linked_worktree(self, *, project: Path) -> Path:
        """Everything in `project` committed, then a linked worktree of it, detached, in a new directory beside it."""
        self.commit_all(project=project)
        path = self.base / LINKED_DIR_NAME
        self.git(cwd=project, args=[*self.hooks_off(), *WORKTREE_ADD, str(path)])
        assert (path / ".git").is_file(), f"{path} holds no .git file: it is no linked worktree"
        return path

    def top(self, *, cwd: Path) -> str:
        """What `git rev-parse --show-toplevel` prints for `cwd`, without its line end."""
        return as_text(data=self.git(cwd=cwd, args=REV_PARSE_TOP)).splitlines()[0]

    def common(self, *, cwd: Path) -> Path:
        """What `git rev-parse --git-common-dir` names for `cwd`, resolved (a relative answer is relative to it)."""
        answer = as_text(data=self.git(cwd=cwd, args=REV_PARSE_COMMON)).splitlines()[0]
        return (cwd / answer).resolve()

    def framework_hooks(self, *, cwd: Path) -> Path:
        """The framework hook directory of the clone `cwd` lies in: `<common>/framework-hooks` (#179)."""
        return self.common(cwd=cwd) / FRAMEWORK_HOOKS_DIR_NAME

    def chain_record(self, *, cwd: Path) -> Path:
        """The chain record of the clone `cwd` lies in: `<common>/framework-hooks-chain.json` (#179)."""
        return self.common(cwd=cwd) / CHAIN_RECORD_FILENAME

    def set_scopes(self, *, system: Sequence[str] = (), global_values: Sequence[str] = ()) -> None:
        """The system and the global file hold exactly `system` and `global_values` as `core.hooksPath`."""
        for config_file, values in ((self.system, system), (self.global_config, global_values)):
            write_bytes(path=config_file, data=b"")
            for value in values:
                self.git(cwd=self.base, args=[CONFIG, FILE_OPTION, str(config_file), ADD_OPTION, HOOKS_PATH_KEY, value])

    def set_local(self, *, project: Path, value: str) -> None:
        self.git(cwd=project, args=[CONFIG, LOCAL_OPTION, HOOKS_PATH_KEY, value])

    def unset_local(self, *, project: Path) -> None:
        self.git(
            cwd=project,
            args=[CONFIG, LOCAL_OPTION, UNSET_ALL_OPTION, HOOKS_PATH_KEY],
            allowed=(GIT_SUCCESS, GIT_NOTHING_TO_UNSET),
        )

    def set_worktree(self, *, project: Path, value: str) -> None:
        """`extensions.worktreeConfig` on, then `value` at the worktree scope (it outranks the local one)."""
        self.git(cwd=project, args=[CONFIG, LOCAL_OPTION, WORKTREE_CONFIG_KEY, TRUE_VALUE])
        self.git(cwd=project, args=[CONFIG, WORKTREE_OPTION, HOOKS_PATH_KEY, value])

    def record_command(self, *, project: Path, command: str) -> None:
        """The local `framework.gitHookCommand` holding exactly `command` (#229 design § Data "The record")."""
        self.git(cwd=project, args=[CONFIG, LOCAL_OPTION, REPLACE_ALL_OPTION, COMMAND_RECORD_KEY, command])

    def set_record(self, *, project: Path, values: Sequence[str]) -> None:
        """The local `framework.gitHookCommand` holding exactly `values`, in order; none where `values` is empty."""
        self.git(
            cwd=project,
            args=[CONFIG, LOCAL_OPTION, UNSET_ALL_OPTION, COMMAND_RECORD_KEY],
            allowed=(GIT_SUCCESS, GIT_NOTHING_TO_UNSET),
        )
        for value in values:
            self.git(cwd=project, args=[CONFIG, LOCAL_OPTION, ADD_OPTION, COMMAND_RECORD_KEY, value])

    def records(self, *, project: Path) -> List[str]:
        """Every value `git config --local --get-all framework.gitHookCommand` prints, in order; none where the key is
        absent (git exits 1 with no output)."""
        completed = self.run_git(cwd=project, args=RECORD_READ)
        if completed.returncode == GIT_KEY_ABSENT and not completed.stdout:
            return []
        assert completed.returncode == GIT_SUCCESS, described(completed=completed)
        return as_text(data=completed.stdout).splitlines()

    def lock(self, *, project: Path) -> None:
        """`<common>/config.lock` present, so git refuses every config write (git `config.c`)."""
        write_bytes(path=self.common(cwd=project) / LOCK_FILE_NAME, data=b"")

    def read_entries(self, *, cwd: Path, read: Sequence[str]) -> List[Tuple[str, str]]:
        completed = self.run_git(cwd=cwd, args=read)
        if completed.returncode == GIT_KEY_ABSENT and not completed.stdout:
            return []
        assert completed.returncode == GIT_SUCCESS, described(completed=completed)
        return parse_entries(output=completed.stdout)

    def listing(self, *, cwd: Path) -> List[Tuple[str, str]]:
        return self.read_entries(cwd=cwd, read=LISTING_READ)

    def typed_listing(self, *, cwd: Path) -> List[Tuple[str, str]]:
        """The values as design C2 `effective` reads them: `--type=path`, a leading `~` expanded as git expands it."""
        return self.read_entries(cwd=cwd, read=EFFECTIVE_READ)

    def push_default(self, *, cwd: Path) -> List[Tuple[str, str]]:
        """Every `push.default` value git lists for `cwd`, with its scope, in git's order; none where no scope sets it
        (#176 AC-3, UB-1)."""
        return self.read_entries(cwd=cwd, read=PUSH_DEFAULT_LISTING)

    def local_settings(self, *, cwd: Path) -> List[Tuple[str, Optional[str]]]:
        """Every entry of `<common>/config`, as `git config --local --list -z` lists it, in its order (#229 design
        § Data "Prior settings")."""
        return parse_settings(output=self.git(cwd=cwd, args=LIST_LOCAL))

    def object_name(self, *, cwd: Path, ref: str) -> str:
        """The object name `ref` resolves to in the repository at `cwd`."""
        return as_text(data=self.git(cwd=cwd, args=(REV_PARSE, ref))).strip()

    def state(self, *, project: Path) -> ConfigState:
        return ConfigState(
            common_config=(self.common(cwd=project) / CONFIG_FILE_NAME).read_bytes(),
            system=self.system.read_bytes(),
            global_config=self.global_config.read_bytes(),
            listing=tuple(self.listing(cwd=project)),
        )

    def hooks_path_forms(self, *, project: Path) -> FrozenSet[str]:
        """The spellings of `<top>/.githooks` a message may carry: git's top level joined either way, and the
        project path."""
        top = self.top(cwd=project)
        return frozenset(
            {
                f"{top}/{HOOKS_DIR_NAME}",
                str(Path(top) / HOOKS_DIR_NAME),
                (Path(top) / HOOKS_DIR_NAME).as_posix(),
                str(project / HOOKS_DIR_NAME),
                str(project.resolve() / HOOKS_DIR_NAME),
            }
        )


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The row's git world under `tmp_path`, its isolation set in this process until the row ends."""
    made = World(base=tmp_path)
    made.isolate(patch=monkeypatch)
    return made


# --- Loading and running the setup step -----------------------------------------------------------------------------


def require_script() -> None:
    assert SCRIPT.is_file(), MISSING_SCRIPT


def require(*, module: ModuleType, names: Sequence[str]) -> None:
    for name in names:
        assert hasattr(module, name), f"{module.__name__} defines no {name} (#209 design C2, #179 design C4, #229 C2)"


def require_keyword(*, function: Any, keyword: str, cited: str = CITED_179_C4) -> inspect.Parameter:
    """The parameter `keyword` of `function`, asserted to exist before a row passes it; `cited` is the design that
    adds it (#179 design C4, or #229 design C3's `common`)."""
    parameters = inspect.signature(obj=function).parameters
    assert keyword in parameters, f"{function.__name__} takes no {keyword} keyword ({cited}): {list(parameters)}"
    return parameters[keyword]


def load_by_path(*, location: Path, names: Sequence[str], monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The module at `location`, loaded afresh under a name of its own that `sys.modules` holds until `monkeypatch`
    is undone (`dataclasses` reads a class's module from there), with each of `names` asserted."""
    name = f"{LOADED_NAME_PREFIX}{next(_LOAD_COUNT)}"
    spec = importlib.util.spec_from_file_location(name=name, location=location)
    assert spec is not None and spec.loader is not None, f"{location} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    spec.loader.exec_module(module=module)
    require(module=module, names=names)
    return module


def load_script(*, monkeypatch: pytest.MonkeyPatch, names: Sequence[str]) -> ModuleType:
    require_script()
    return load_by_path(location=SCRIPT, names=names, monkeypatch=monkeypatch)


def selected_name(*, selected: object) -> object:
    """What `select_command` answered with, as a name: the name itself, or the `name` of the `Probe` it gave."""
    if isinstance(selected, str) or not hasattr(selected, FIELD_PROBE_NAME):
        return selected
    return getattr(selected, FIELD_PROBE_NAME)


@functools.lru_cache(maxsize=None)
def host_command() -> str:
    """The command the setup step selects on this process's PATH, which every child of these rows inherits:
    `select_command` with the module's own seams, called as `enable` calls it (#229 design C4), asserted to find a
    working candidate there (design § Testing Strategy). Read inside a row, never at import (`test/test_git_hooks.py`
    loads this module at import). A call that fails is not kept, so every row that reads it asserts it until it holds;
    the answer is kept for the process, whose PATH no row changes. The setup step is held in `sys.modules` only while
    it is asked."""
    with pytest.MonkeyPatch.context() as patch:
        module = load_script(monkeypatch=patch, names=(NAME_SELECT_COMMAND, NAME_HOOK_COMMANDS, NAME_BASE_ERROR))
        commands = tuple(module.HOOK_COMMANDS)
        try:
            selected = module.select_command(search_path=os.environ.get(PATH_VARIABLE, NO_OUTPUT))
        except module.SetupHooksError as error:
            pytest.fail(reason=f"select_command finds no working candidate on this process's PATH: {error.message}")
    chosen = selected_name(selected=selected)
    assert chosen in commands, f"select_command chose {selected!r}, not one of HOOK_COMMANDS {commands}"
    return str(chosen)


def loaded_from_scripts(*, module: ModuleType) -> bool:
    location = getattr(module, ATTRIBUTE_FILE, None)
    return isinstance(location, str) and Path(location).resolve().parent == SCRIPTS_DIR.resolve()


def sibling_script(*, name: str, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The payload script `<name>.py`, imported by name with its directory first on `sys.path` until `monkeypatch` is
    undone; a cached copy of it or of a sibling it imports, loaded from another directory, is set aside until then."""
    monkeypatch.syspath_prepend(path=str(SCRIPTS_DIR))
    for cached in SIBLING_SCRIPTS:
        module = sys.modules.get(cached)
        if module is not None and not loaded_from_scripts(module=module):
            monkeypatch.delitem(dic=sys.modules, name=cached)
    imported = importlib.import_module(name=name)
    location = SCRIPTS_DIR / f"{name}{SCRIPT_SUFFIX}"
    assert loaded_from_scripts(module=imported), f"{name} was not imported from {location}"
    return imported


def installed_copy(*, project: Path) -> Path:
    """The setup step copied to `<project>/scripts/setup_hooks.py`, where its failure line names
    `python scripts/setup_hooks.py` (design C2, the command line)."""
    require_script()
    target = project / INSTALLED_DIR_NAME / SCRIPT_NAME
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src=SCRIPT, dst=target)
    return target


def run_script(
    *,
    script: Path,
    cwd: Path,
    session_start: bool = False,
    arguments: Sequence[str] = (),
    env: Optional[Mapping[str, str]] = None,
) -> subprocess.CompletedProcess[str]:
    """The setup step's command line, `python -X utf8 <script> <arguments>` from `cwd`, or its `--session-start` form
    under `-I` as the gate runs it: bounded, no input, both streams captured as UTF-8 text, in this process's
    environment (the row's isolation included), or in `env` where a row gives its child a mapping of its own."""
    assert script.is_file(), MISSING_SCRIPT
    flags = [ISOLATED_FLAG] if session_start else []
    options = [SESSION_START_OPTION] if session_start else []
    return subprocess.run(
        args=[sys.executable, *flags, X_OPTION_FLAG, UTF8_MODE, str(script), *options, *arguments],
        cwd=str(cwd),
        env=dict(os.environ) if env is None else dict(env),
        capture_output=True,
        encoding=TEXT_ENCODING,
        errors=DECODE_ERRORS,
        stdin=subprocess.DEVNULL,
        timeout=CHILD_TIMEOUT_SECONDS,
        check=False,
    )


def run_setup(
    *, cwd: Path, source: Path = HOOK_SOURCE, env: Optional[Mapping[str, str]] = None
) -> subprocess.CompletedProcess[str]:
    """The no-commit setup step's command line, `python -X utf8 setup_hooks.py --hook-source <source>`, from `cwd`
    (#179 design C4, the command line)."""
    return run_script(script=SCRIPT, cwd=cwd, arguments=(OPTION_HOOK_SOURCE, str(source)), env=env)


def set_up(*, cwd: Path) -> None:
    """The no-commit setup step run from `cwd`, asserted to exit 0: the precondition of a row run after setup."""
    completed = run_setup(cwd=cwd)
    assert completed.returncode == EXIT_OK, described(completed=completed)


# --- Runners (design C2, the `GitRunner` and `GitAnswer` protocols) -------------------------------------------------


@dataclass(frozen=True)
class FakeAnswer:
    """A `GitAnswer`: the read-only `returncode`, `output` (bytes) and `errors` (text)."""

    returncode: int
    output: bytes
    errors: str


class RecordingGit:
    """A `GitRunner` that records each call's arguments and gives one answer to every call."""

    def __init__(self, *, answer: FakeAnswer) -> None:
        self.answer = answer
        self.calls: List[Tuple[str, ...]] = []

    def run(self, *, step: str, arguments: Sequence[str]) -> FakeAnswer:
        self.calls.append(tuple(arguments))
        return self.answer


class AnsweringGit:
    """A `GitRunner` (#179 design § Testing Strategy): every call goes to `local`, the module's `LocalGit`, except that
    each read of `core.hooksPath` after a write of it is answered with `entries`, so a row sets the value read back.
    `answered` counts the reads it answered."""

    def __init__(self, *, local: Any, entries: Sequence[Tuple[str, str]]) -> None:
        self.local = local
        self.answer = FakeAnswer(returncode=GIT_SUCCESS, output=entry_bytes(entries=entries), errors=NO_OUTPUT)
        self.written = False
        self.answered = 0

    def run(self, *, step: str, arguments: Sequence[str]) -> Any:
        names_the_key = HOOKS_PATH_KEY in arguments
        reads = any(argument.startswith(GET_PREFIX) for argument in arguments)
        if names_the_key and reads and self.written:
            self.answered += 1
            return self.answer
        if names_the_key and not reads:
            self.written = True
        return self.local.run(step=step, arguments=arguments)


class PushDefaultGit:
    """A `GitRunner` (#176 AC-3), as `AnsweringGit` is one: every call goes to `local`, the module's `LocalGit`, except
    that a write of `push.default` is answered with `write` and a read of it with `read`, each where given. `answered`
    collects the arguments of every call it answered."""

    def __init__(
        self,
        *,
        local: Any,
        write: Optional[FakeAnswer],
        read: Optional[FakeAnswer],
        answered: List[Tuple[str, ...]],
    ) -> None:
        self.local = local
        self.write = write
        self.read = read
        self.answered = answered

    def run(self, *, step: str, arguments: Sequence[str]) -> Any:
        if PUSH_DEFAULT_KEY in arguments:
            reads = any(argument.startswith(GET_PREFIX) for argument in arguments)
            answer = self.read if reads else self.write
            if answer is not None:
                self.answered.append(tuple(arguments))
                return answer
        return self.local.run(step=step, arguments=arguments)


class PushDefaultRunners:
    """What a row puts in place of the module's `LocalGit` class, so the command line runs in process with a fake
    runner: called as `LocalGit(root=<dir>)` is, it gives a `PushDefaultGit` over `local_git(root=<dir>)`, and every
    runner it gives collects into the one `answered`."""

    def __init__(
        self, *, local_git: Any, write: Optional[FakeAnswer] = None, read: Optional[FakeAnswer] = None
    ) -> None:
        self.local_git = local_git
        self.write = write
        self.read = read
        self.answered: List[Tuple[str, ...]] = []

    def __call__(self, *, root: Path) -> PushDefaultGit:
        return PushDefaultGit(local=self.local_git(root=root), write=self.write, read=self.read, answered=self.answered)


def run_command_in_process(
    *,
    module: ModuleType,
    cwd: Path,
    runners: PushDefaultRunners,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> Tuple[int, str]:
    """The no-commit command line, `main` given `--hook-source <HOOK_SOURCE>`, run in process from `cwd` with `runners`
    in place of the module's `LocalGit`: its exit status, and the lines it logged at ERROR, which the command line
    writes on standard error (`_setup` logs its failure line; `logging.basicConfig` under `__main__` sends it there).
    A row that calls it takes `capsys`, so the streams `main` reconfigures are that row's own."""
    monkeypatch.setattr(target=module, name=NAME_LOCAL_GIT, value=runners)
    monkeypatch.chdir(path=cwd)
    caplog.set_level(level=logging.ERROR)
    status = module.main(argv=[OPTION_HOOK_SOURCE, str(HOOK_SOURCE)])
    logged = LINE_FEED.join(record.getMessage() for record in caplog.records if record.levelno >= logging.ERROR)
    return status, logged


# --- DL-013, design C2 `effective`: the entry layout and the last entry ----------------------------------------------


@dataclass(frozen=True)
class LayoutCase:
    """The `core.hooksPath` values each scope holds."""

    system: Tuple[str, ...]
    global_values: Tuple[str, ...]
    local: Optional[str] = None
    worktree: Optional[str] = None

    def entries(self) -> List[Tuple[str, str]]:
        """The entries git lists, in its order: system, global, local, worktree (git-scm git-config, FILES)."""
        local = [(SCOPE_LOCAL, self.local)] if self.local is not None else []
        worktree = [(SCOPE_WORKTREE, self.worktree)] if self.worktree is not None else []
        foreign = [
            *scoped(scope=SCOPE_SYSTEM, values=self.system),
            *scoped(scope=SCOPE_GLOBAL, values=self.global_values),
        ]
        return [*foreign, *local, *worktree]


LAYOUT_CASES: Tuple[Tuple[LayoutCase, str], ...] = (
    (LayoutCase(system=(SYSTEM_VALUE,), global_values=()), "system-only"),
    (LayoutCase(system=(SYSTEM_VALUE,), global_values=(GLOBAL_VALUE, SECOND_GLOBAL_VALUE)), "system-and-global"),
    (LayoutCase(system=(SYSTEM_VALUE,), global_values=(GLOBAL_VALUE,), local=HOOKS_DIR_NAME), "local-after-foreign"),
    (
        LayoutCase(
            system=(SYSTEM_VALUE,), global_values=(GLOBAL_VALUE,), local=HOOKS_DIR_NAME, worktree=WORKTREE_VALUE
        ),
        "every-scope",
    ),
)


@pytest.mark.parametrize(
    argnames="case", argvalues=[case for case, _ in LAYOUT_CASES], ids=[label for _, label in LAYOUT_CASES]
)
def test_effective_returns_the_last_entry_of_the_pinned_layout(
    case: LayoutCase, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Design C2 `effective` (AC-1.3, AC-1.4): git prints `config --type=path -z --show-scope --get-all
    core.hooksPath` as `scope NUL value NUL` entries in the order system, global, local, worktree (the layout is pinned
    against the git that runs the test), and `effective` returns the last entry as a `ScopedValue`."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_EFFECTIVE, NAME_LOCAL_GIT, NAME_SCOPED_VALUE))
    project = world.project()
    world.set_scopes(system=case.system, global_values=case.global_values)
    if case.local is not None:
        world.set_local(project=project, value=case.local)
    if case.worktree is not None:
        world.set_worktree(project=project, value=case.worktree)

    raw = world.git(cwd=project, args=EFFECTIVE_READ)
    answer = module.effective(git=module.LocalGit(root=project))

    assert raw == entry_bytes(entries=case.entries()), f"git's -z --show-scope layout changed: {raw!r}"
    assert isinstance(answer, module.ScopedValue), f"effective returned {answer!r}"
    assert (answer.scope, answer.value) == case.entries()[-1]


def test_effective_is_none_when_no_scope_sets_the_key(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """Design C2 `effective`: where no scope sets `core.hooksPath`, git exits 1 with no output and `effective` returns
    None."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_EFFECTIVE, NAME_LOCAL_GIT))
    project = world.project()

    completed = world.run_git(cwd=project, args=EFFECTIVE_READ)
    answer = module.effective(git=module.LocalGit(root=project))

    assert (completed.returncode, completed.stdout) == (GIT_KEY_ABSENT, b""), described(completed=completed)
    assert answer is None


GIT_ERROR_TEXT = "simulated: git could not read its configuration"
OTHER_ANSWERS: Tuple[Tuple[FakeAnswer, str], ...] = (
    (FakeAnswer(returncode=1, output=entry_bytes(entries=(LOCAL_ENTRY,)), errors=GIT_ERROR_TEXT), "exit-1-with-output"),
    (FakeAnswer(returncode=2, output=b"", errors=GIT_ERROR_TEXT), "exit-2"),
    (FakeAnswer(returncode=128, output=b"", errors=GIT_ERROR_TEXT), "exit-128"),
    (
        FakeAnswer(returncode=255, output=entry_bytes(entries=((SCOPE_SYSTEM, SYSTEM_VALUE),)), errors=GIT_ERROR_TEXT),
        "exit-255-with-output",
    ),
)


@pytest.mark.usefixtures("world")
@pytest.mark.parametrize(
    argnames="answer", argvalues=[answer for answer, _ in OTHER_ANSWERS], ids=[label for _, label in OTHER_ANSWERS]
)
def test_effective_raises_for_any_other_answer(answer: FakeAnswer, monkeypatch: pytest.MonkeyPatch) -> None:
    """Design C2 `effective`: any exit but 0, or 1 with no output, raises `SetupHooksError` naming git's error; the
    one call is design C2's read."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_EFFECTIVE, NAME_BASE_ERROR))
    git = RecordingGit(answer=answer)

    with pytest.raises(expected_exception=module.SetupHooksError) as raised:
        module.effective(git=git)

    assert GIT_ERROR_TEXT in raised.value.message, f"the error does not name git's error: {raised.value.message!r}"
    assert len(git.calls) == 1, f"effective made {len(git.calls)} git calls: {git.calls}"
    assert set(EFFECTIVE_READ) <= set(git.calls[0]), f"{git.calls[0]} is not the read {EFFECTIVE_READ}"


def test_effective_raises_when_git_cannot_read_its_configuration(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """Design C2 `effective`: a global file git cannot parse makes the read exit neither 0 nor 1, and `effective`
    raises `SetupHooksError` naming git's error."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_EFFECTIVE, NAME_LOCAL_GIT, NAME_BASE_ERROR))
    project = world.project()
    write_bytes(path=world.global_config, data=BROKEN_CONFIG)
    refused = world.run_git(cwd=project, args=EFFECTIVE_READ)
    assert refused.returncode not in (GIT_SUCCESS, GIT_KEY_ABSENT), described(completed=refused)

    with pytest.raises(expected_exception=module.SetupHooksError) as raised:
        module.effective(git=module.LocalGit(root=project))

    reason = git_error_core(stderr=refused.stderr)
    assert reason in folded(text=raised.value.message), f"{raised.value.message!r} does not name {reason!r}"


# --- Design C2 `resolves` (AC-1.3, AC-2.3), given the `.githooks` directory as `hooks` (#179 design C4) --------------

FORM_NONE = "none"
FORM_RELATIVE = "relative"
FORM_DOT_RELATIVE = "dot-relative"
FORM_TRAILING_SLASH = "trailing-slash"
FORM_ABSOLUTE_FROM_GIT = "absolute-as-git-prints-it"
FORM_ABSOLUTE_NATIVE = "absolute-native"
FORM_OTHER_CASE = "absolute-in-another-letter-case"
FORM_ANOTHER_DIRECTORY = "another-directory"
#: AC-2.3's values that name the work tree's `.githooks`; another letter case does so only on Windows.
RESOLVING_FORMS: Tuple[str, ...] = (
    FORM_RELATIVE,
    FORM_DOT_RELATIVE,
    FORM_TRAILING_SLASH,
    FORM_ABSOLUTE_FROM_GIT,
    FORM_ABSOLUTE_NATIVE,
    *((FORM_OTHER_CASE,) if ON_WINDOWS else ()),
)
RESOLVES_ROWS: Tuple[Tuple[str, bool], ...] = (
    *((form, True) for form in RESOLVING_FORMS),
    (FORM_NONE, False),
    (FORM_ANOTHER_DIRECTORY, False),
)


def rendered(*, form: str, top: str, project: Path) -> Optional[str]:
    """The `core.hooksPath` value of `form` for the work tree whose top level git prints as `top`."""
    absolute = f"{top}/{HOOKS_DIR_NAME}"
    values: Dict[str, Optional[str]] = {
        FORM_NONE: None,
        FORM_RELATIVE: HOOKS_DIR_NAME,
        FORM_DOT_RELATIVE: f"./{HOOKS_DIR_NAME}",
        FORM_TRAILING_SLASH: f"{HOOKS_DIR_NAME}/",
        FORM_ABSOLUTE_FROM_GIT: absolute,
        FORM_ABSOLUTE_NATIVE: str(project / HOOKS_DIR_NAME),
        FORM_OTHER_CASE: absolute.swapcase(),
        FORM_ANOTHER_DIRECTORY: OTHER_DIR_VALUE,
    }
    return values[form]


@pytest.mark.parametrize(
    argnames=("form", "expected"), argvalues=RESOLVES_ROWS, ids=[form for form, _ in RESOLVES_ROWS]
)
def test_resolves_compares_the_value_with_the_work_trees_githooks(
    form: str, expected: bool, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Design C2 `resolves`, given `<top>/.githooks` as `hooks` as the committed callers give it (#179 design C4,
    UB-2): `.githooks`, `./.githooks`, `.githooks/` and the absolute path of the work tree's `.githooks` (as git
    prints the top level and as this OS spells it, and on Windows in another letter case) resolve; None and another
    existing directory do not."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_RESOLVES,))
    require_keyword(function=module.resolves, keyword=KEYWORD_HOOKS)
    project = world.project()
    (project / OTHER_DIR_VALUE).mkdir()
    value = rendered(form=form, top=world.top(cwd=project), project=project)
    hooks = project / HOOKS_DIR_NAME

    assert module.resolves(top=project, value=value, hooks=hooks) is expected, f"resolves(top={project}, {value!r})"


def test_resolves_is_false_without_a_githooks_directory(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """Design C2 `resolves`, given `<top>/.githooks` as `hooks` (#179 design C4, UB-2): where that is not a directory,
    no value resolves, `.githooks` included."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_RESOLVES,))
    require_keyword(function=module.resolves, keyword=KEYWORD_HOOKS)
    project = world.project(hooks=False)

    assert module.resolves(top=project, value=HOOKS_DIR_NAME, hooks=project / HOOKS_DIR_NAME) is False


# --- AC-1.3 (property-based): whatever foreign value is set ---------------------------------------------------------

FOREIGN_ABSOLUTE_POSIX = "absolute-forward-slashes"
FOREIGN_ABSOLUTE_NATIVE = "absolute-native"
FOREIGN_RELATIVE = "relative"
FOREIGN_HOME = "home"
FOREIGN_FORMS = (FOREIGN_ABSOLUTE_POSIX, FOREIGN_ABSOLUTE_NATIVE, FOREIGN_RELATIVE, FOREIGN_HOME)
FOREIGN_DIRECTORIES = ("foreign-hooks", "foreign hooks")
HOME_PREFIX = "~/"
PATH_SEPARATORS = ("/", "\\")
SPACE = " "
#: Each example runs about ten git children; the module's other git-backed properties draw 20 to 25 examples.
PROPERTY_EXAMPLES = 20
SEGMENT_MAX_SIZE = 8
SCOPE_VALUES_MAX_SIZE = 2


@dataclass(frozen=True)
class Foreign:
    """One drawn foreign value: its form, a directory that is not `.githooks`, and one drawn path segment."""

    form: str
    directory: str
    name: str

    def value(self, *, base: Path) -> str:
        """The value: `<base>/<directory>/<name>` in forward slashes or this OS's separator, `<directory>/<name>`, or
        `~/<directory>/<name>`."""
        tail = f"{self.directory}/{self.name}"
        if self.form == FOREIGN_HOME:
            return f"{HOME_PREFIX}{tail}"
        if self.form == FOREIGN_RELATIVE:
            return tail
        if self.form == FOREIGN_ABSOLUTE_NATIVE:
            return os.sep.join((str(base), self.directory, self.name))
        return f"{base.as_posix()}/{tail}"


@dataclass(frozen=True)
class ForeignCase:
    """The foreign values at the system and at the global scope, at least one in all."""

    system: Tuple[Foreign, ...]
    global_values: Tuple[Foreign, ...]


#: Printable text as `str.isprintable` defines it (no category C or Z character but the ASCII space): no NUL and no
#: line break; and no path separator, so a drawn name is one path segment.
SEGMENT_CHARACTERS = st.characters(
    codec=TEXT_ENCODING, exclude_categories=("C", "Z"), include_characters=SPACE, exclude_characters=PATH_SEPARATORS
)
SEGMENT_NAMES = st.text(alphabet=SEGMENT_CHARACTERS, min_size=1, max_size=SEGMENT_MAX_SIZE)


@st.composite
def foreign_values(draw: st.DrawFn) -> Foreign:
    return Foreign(
        form=draw(strategy=st.sampled_from(elements=FOREIGN_FORMS)),
        directory=draw(strategy=st.sampled_from(elements=FOREIGN_DIRECTORIES)),
        name=draw(strategy=SEGMENT_NAMES),
    )


@st.composite
def foreign_cases(draw: st.DrawFn) -> ForeignCase:
    """AC-1.3: up to two foreign values at the system scope and up to two at the global scope, at least one in all."""
    scope_values = st.lists(elements=foreign_values(), max_size=SCOPE_VALUES_MAX_SIZE)
    system = draw(strategy=scope_values)
    global_values = draw(strategy=scope_values)
    if not system and not global_values:
        global_values = [draw(strategy=foreign_values())]
    return ForeignCase(system=tuple(system), global_values=tuple(global_values))


@dataclass(frozen=True)
class PropertyWorld:
    """The one git world and work tree a property resets before each example."""

    world: World
    project: Path


@pytest.fixture(scope="module")
def property_world(tmp_path_factory: pytest.TempPathFactory) -> PropertyWorld:
    """Module-scoped, so the property's `@given` signature holds no function-scoped fixture. Its work tree records no
    command: each example records `host_command()` inside the row, so a setup step without the selection fails the
    row on that assertion, never the fixture."""
    made = World(base=tmp_path_factory.mktemp(basename=PROPERTY_BASE_NAME))
    return PropertyWorld(world=made, project=made.project(record=False))


CASE_ABSOLUTE_SYSTEM = ForeignCase(
    system=(Foreign(form=FOREIGN_ABSOLUTE_POSIX, directory=FOREIGN_DIRECTORIES[0], name="tool"),), global_values=()
)
CASE_RELATIVE_GLOBAL_WITH_SPACES = ForeignCase(
    system=(), global_values=(Foreign(form=FOREIGN_RELATIVE, directory=FOREIGN_DIRECTORIES[1], name="with space"),)
)
CASE_EVERY_FORM = ForeignCase(
    system=(
        Foreign(form=FOREIGN_HOME, directory=FOREIGN_DIRECTORIES[0], name="home"),
        Foreign(form=FOREIGN_RELATIVE, directory=FOREIGN_DIRECTORIES[0], name="\u00fcber"),
    ),
    global_values=(
        Foreign(form=FOREIGN_ABSOLUTE_NATIVE, directory=FOREIGN_DIRECTORIES[1], name="native"),
        Foreign(form=FOREIGN_HOME, directory=FOREIGN_DIRECTORIES[1], name="two words"),
    ),
)


@hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
@hypothesis.given(case=foreign_cases())
@hypothesis.example(case=CASE_ABSOLUTE_SYSTEM)
@hypothesis.example(case=CASE_RELATIVE_GLOBAL_WITH_SPACES)
@hypothesis.example(case=CASE_EVERY_FORM)
def test_enable_makes_githooks_effective_whatever_the_foreign_value(
    property_world: PropertyWorld, case: ForeignCase
) -> None:
    """AC-1.3: for foreign values at the system or the global scope, absolute, relative, under `~/` or holding spaces,
    `enable` leaves the listing ending in `local .githooks`, the effective value, which resolves to the work tree's
    `.githooks`, and each foreign value still listed at its scope, in its order. `enable` selects on this host's PATH
    (#229 design C4), so the example first records `host_command()`."""
    world = property_world.world
    project = property_world.project
    world.record_command(project=project, command=host_command())
    system = [foreign.value(base=world.base) for foreign in case.system]
    global_values = [foreign.value(base=world.base) for foreign in case.global_values]

    with pytest.MonkeyPatch.context() as patch:
        world.isolate(patch=patch)
        module = load_script(monkeypatch=patch, names=ENABLE_NAMES)
        world.set_scopes(system=system, global_values=global_values)
        world.unset_local(project=project)
        module.enable(root=project, git=module.LocalGit(root=project))
        listing = world.listing(cwd=project)

    assert listing == listing_after_enable(system=system, global_values=global_values), case
    assert (project / HOOKS_DIR_NAME).is_dir()


# --- The command line: AC-1.3, UB-6, UB-8 ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CommandCase:
    """The values each scope holds, the work tree's pre-commit config and baseline, where the command runs, and the
    lines it prints."""

    expected: Tuple[str, ...]
    system: Tuple[str, ...] = ()
    global_values: Tuple[str, ...] = ()
    local: Optional[str] = None
    pre_commit_config: Optional[bytes] = None
    baseline: bool = False
    from_subdirectory: bool = False


SYSTEM_NOTE = LINE_SYSTEM_NOTE.format(value=SYSTEM_VALUE)
SET_REPLACING_GLOBAL = replacing(line=LINE_SET, scope=SCOPE_GLOBAL, value=GLOBAL_VALUE)
SET_REPLACING_SYSTEM = replacing(line=LINE_SET, scope=SCOPE_SYSTEM, value=SYSTEM_VALUE)
COMMAND_CASES: Tuple[Tuple[CommandCase, str], ...] = (
    (CommandCase(expected=(LINE_SET,)), "nothing-set"),
    (CommandCase(global_values=(GLOBAL_VALUE,), expected=(SET_REPLACING_GLOBAL,)), "global-value"),
    (CommandCase(system=(SYSTEM_VALUE,), expected=(SET_REPLACING_SYSTEM, SYSTEM_NOTE)), "system-value"),
    (
        CommandCase(
            system=(SYSTEM_VALUE,), global_values=(GLOBAL_VALUE,), expected=(SET_REPLACING_GLOBAL, SYSTEM_NOTE)
        ),
        "system-and-global-values",
    ),
    (CommandCase(global_values=(GLOBAL_VALUE,), local=HOOKS_DIR_NAME, expected=(LINE_SET,)), "already-local"),
    (CommandCase(pre_commit_config=WITH_DETECT_SECRETS, expected=(LINE_SET, LINE_BASELINE_NOTE)), "baseline-missing"),
    (CommandCase(pre_commit_config=WITH_DETECT_SECRETS, baseline=True, expected=(LINE_SET,)), "baseline-present"),
    (CommandCase(pre_commit_config=WITHOUT_DETECT_SECRETS, expected=(LINE_SET,)), "no-detect-secrets"),
    (
        CommandCase(
            global_values=(GLOBAL_VALUE,),
            pre_commit_config=WITH_DETECT_SECRETS,
            from_subdirectory=True,
            expected=(SET_REPLACING_GLOBAL, LINE_BASELINE_NOTE),
        ),
        "from-a-subdirectory",
    ),
)


@pytest.mark.parametrize(
    argnames="case", argvalues=[case for case, _ in COMMAND_CASES], ids=[label for _, label in COMMAND_CASES]
)
def test_the_command_line_sets_the_local_value_and_prints_its_lines(case: CommandCase, world: World) -> None:
    """AC-1.3, UB-6, UB-8: from the top level or a subdirectory of a work tree, `python scripts/setup_hooks.py` exits
    0 and prints design C2's lines: the set line, naming the scope and value it replaced where one did not resolve; the
    system-value note where a system value is set; the baseline note where `.secrets.baseline` is missing and the top
    level's `.pre-commit-config.yaml` names `detect-secrets`; and last, the record line naming the command
    `host_command()` names (#229 AC-1.3, design C4 `LINE_COMMAND`). The listing then ends in `local .githooks`, the
    relative value, with every foreign value still listed."""
    require_script()
    project = world.project()
    world.set_scopes(system=case.system, global_values=case.global_values)
    if case.local is not None:
        world.set_local(project=project, value=case.local)
    if case.pre_commit_config is not None:
        write_bytes(path=project / PRE_COMMIT_CONFIG_NAME, data=case.pre_commit_config)
    if case.baseline:
        write_bytes(path=project / BASELINE_NAME, data=BASELINE_BYTES)
    cwd = project / SUBDIRECTORY_NAME if case.from_subdirectory else project
    cwd.mkdir(exist_ok=True)

    completed = run_script(script=SCRIPT, cwd=cwd)

    lines = printed_lines(text=completed.stdout)
    expected = (*case.expected, command_line(command=host_command()))
    assert completed.returncode == EXIT_OK, described(completed=completed)
    assert sorted(lines) == sorted(expected) and lines[-1] == expected[-1], described(completed=completed)
    assert world.listing(cwd=project) == listing_after_enable(system=case.system, global_values=case.global_values)


def test_a_worktree_value_fails_the_setup_step_naming_value_and_scope(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.4: with `extensions.worktreeConfig` set and a `--worktree` value, the local write takes no effect:
    `enable` raises `NotEffectiveError` naming the value and its scope, and the command line exits 1 with design C2's
    line on standard error."""
    module = load_script(monkeypatch=monkeypatch, names=(*ENABLE_NAMES, NAME_NOT_EFFECTIVE_ERROR))
    project = world.project()
    world.set_worktree(project=project, value=WORKTREE_VALUE)

    with pytest.raises(expected_exception=module.NotEffectiveError) as raised:
        module.enable(root=project, git=module.LocalGit(root=project))
    completed = run_script(script=SCRIPT, cwd=project)

    still = ERROR_STILL.format(value=WORKTREE_VALUE, scope=SCOPE_WORKTREE)
    assert isinstance(raised.value, module.SetupHooksError), "NotEffectiveError is no SetupHooksError"
    assert still in raised.value.message, f"{raised.value.message!r} does not name the value and its scope"
    assert completed.returncode == EXIT_ERROR, described(completed=completed)
    assert f"{still}{ERROR_OUTRANKS}" in completed.stderr, described(completed=completed)


def test_a_failed_write_fails_the_setup_step_with_gits_error(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """Design C2 `enable` step 5: with `<common>/config.lock` present git refuses the local write; `enable` raises
    `GitWriteError` naming git's error, the command line exits 1 with design C2's line on standard error, and no
    config byte or listed value changes."""
    module = load_script(monkeypatch=monkeypatch, names=(*ENABLE_NAMES, NAME_GIT_WRITE_ERROR))
    project = world.project()
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    world.lock(project=project)
    refused = world.run_git(cwd=project, args=LOCAL_WRITE)
    assert refused.returncode != GIT_SUCCESS, f"git wrote the config past config.lock: {described(completed=refused)}"
    before = world.state(project=project)

    with pytest.raises(expected_exception=module.GitWriteError) as raised:
        module.enable(root=project, git=module.LocalGit(root=project))
    completed = run_script(script=SCRIPT, cwd=project)

    reason = git_error_core(stderr=refused.stderr)
    assert isinstance(raised.value, module.SetupHooksError), "GitWriteError is no SetupHooksError"
    assert reason in folded(text=raised.value.message), f"{raised.value.message!r} does not name {reason!r}"
    assert completed.returncode == EXIT_ERROR, described(completed=completed)
    assert ERROR_WRITE_FAILED in completed.stderr, described(completed=completed)
    assert reason in folded(text=completed.stderr), described(completed=completed)
    assert world.state(project=project) == before


def test_the_local_value_serves_each_worktree_from_its_own_githooks(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """UB-6 (and AC-2.3's linked-worktree row): run from a linked worktree, the command line writes the relative
    `.githooks` at local scope, shared by the clone; there it is the effective value and resolves to the linked
    worktree's own `.githooks`, in the main checkout to the main checkout's (each given as `hooks`, #179 design C4);
    `--session-start` in the linked worktree exits 0 and prints nothing."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_EFFECTIVE, NAME_RESOLVES, NAME_LOCAL_GIT))
    require_keyword(function=module.resolves, keyword=KEYWORD_HOOKS)
    project = world.project()
    linked = world.linked_worktree(project=project)
    world.set_scopes(global_values=(GLOBAL_VALUE,))

    completed = run_script(script=SCRIPT, cwd=linked)
    local = world.git(cwd=project, args=[CONFIG, LOCAL_OPTION, GET_OPTION, HOOKS_PATH_KEY])
    answer = module.effective(git=module.LocalGit(root=linked))
    gated = run_script(script=SCRIPT, cwd=linked, session_start=True)

    assert completed.returncode == EXIT_OK, described(completed=completed)
    assert as_text(data=local).splitlines() == [HOOKS_DIR_NAME]
    assert (answer.scope, answer.value) == LOCAL_ENTRY
    assert module.resolves(top=linked, value=answer.value, hooks=linked / HOOKS_DIR_NAME) is True
    assert module.resolves(top=project, value=answer.value, hooks=project / HOOKS_DIR_NAME) is True
    assert (linked / HOOKS_DIR_NAME).resolve() != (project / HOOKS_DIR_NAME).resolve()
    assert (gated.returncode, gated.stdout) == (EXIT_OK, NO_OUTPUT), described(completed=gated)


def test_enable_sets_the_execute_bits_only_on_posix(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-7: where `os.name != "nt"`, `enable` adds the execute bits to each file in `.githooks`; on Windows the modes
    stay as they were."""
    module = load_script(monkeypatch=monkeypatch, names=ENABLE_NAMES)
    project = world.project()
    before = hook_modes(project=project)
    if not ON_WINDOWS:
        assert all(not mode & EXECUTE_BITS for mode in before.values()), f"the hooks start executable: {before}"

    module.enable(root=project, git=module.LocalGit(root=project))

    expected = before if ON_WINDOWS else {name: mode | EXECUTE_BITS for name, mode in before.items()}
    assert hook_modes(project=project) == expected


def test_no_githooks_fails_the_setup_step_naming_the_path(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-8: in a work tree without `.githooks`, `enable` raises `NoHooksDirectoryError` and the command line exits 1,
    each naming `<top>/.githooks`; no config byte or listed value changes."""
    module = load_script(monkeypatch=monkeypatch, names=(*ENABLE_NAMES, NAME_NO_HOOKS_ERROR))
    project = world.project(hooks=False)
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    before = world.state(project=project)
    forms = world.hooks_path_forms(project=project)

    with pytest.raises(expected_exception=module.NoHooksDirectoryError) as raised:
        module.enable(root=project, git=module.LocalGit(root=project))
    completed = run_script(script=SCRIPT, cwd=project)

    assert isinstance(raised.value, module.SetupHooksError), "NoHooksDirectoryError is no SetupHooksError"
    assert any(form in raised.value.message for form in forms), f"{raised.value.message!r} names none of {forms}"
    assert completed.returncode == EXIT_ERROR, described(completed=completed)
    assert any(ERROR_NO_HOOKS.format(path=form) in completed.stderr for form in forms), described(completed=completed)
    assert world.state(project=project) == before


# --- UB-10: the install mode ----------------------------------------------------------------------------------------

#: Design C2 `no_commit`: no record, and records whose `mode` is one of `install_mode.MODES`.
RECORD_ROWS: Tuple[Tuple[Optional[bytes], bool, str], ...] = (
    (None, False, "no-record"),
    (record_bytes(mode=MODE_COMMITTED), False, "committed"),
    (record_bytes(mode=MODE_NO_COMMIT), True, "no-commit"),
    (
        json_bytes(document={FIELD_MODE: MODE_NO_COMMIT, FIELD_EXTRA: EXTRA_VALUE}),
        True,
        "no-commit-with-another-member",
    ),
)
#: `install_mode`'s malformed records: not readable UTF-8 JSON, not an object, or `mode` missing or another value.
MALFORMED_RECORDS: Tuple[Tuple[bytes, str], ...] = (
    (b"", "empty"),
    (record_bytes(mode=MODE_NO_COMMIT) + NOT_UTF8_BYTE, "not-utf-8"),
    (NOT_JSON_BYTES, "not-json"),
    (json_bytes(document=[MODE_NO_COMMIT]), "an-array"),
    (json_bytes(document=MODE_NO_COMMIT), "a-string"),
    (json_bytes(document={FIELD_EXTRA: EXTRA_VALUE}), "no-mode"),
    (record_bytes(mode=OTHER_MODE), "another-mode"),
    (record_bytes(mode=NUMBER_MODE), "a-number-mode"),
    (record_bytes(mode=None), "a-null-mode"),
)


@pytest.mark.parametrize(
    argnames=("data", "expected"),
    argvalues=[(data, expected) for data, expected, _ in RECORD_ROWS],
    ids=[label for _, _, label in RECORD_ROWS],
)
def test_no_commit_reads_the_install_mode_record(
    data: Optional[bytes], expected: bool, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """UB-10, design C2 `no_commit`: with no record it is False; for a record whose `mode` is one of the modes it is
    `mode == "no-commit"`, every other member ignored."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_NO_COMMIT,))
    project = world.project()
    common = world.common(cwd=project)
    if data is not None:
        write_bytes(path=common / RECORD_FILENAME, data=data)

    assert module.no_commit(common=common) is expected


@pytest.mark.parametrize(
    argnames="data", argvalues=[data for data, _ in MALFORMED_RECORDS], ids=[label for _, label in MALFORMED_RECORDS]
)
def test_an_unreadable_record_raises_mode_record_error(
    data: bytes, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """UB-10, design C2 `no_commit`: any other record raises `ModeRecordError` naming the record."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_NO_COMMIT, NAME_BASE_ERROR, NAME_MODE_RECORD_ERROR))
    project = world.project()
    common = world.common(cwd=project)
    write_bytes(path=common / RECORD_FILENAME, data=data)

    with pytest.raises(expected_exception=module.ModeRecordError) as raised:
        module.no_commit(common=common)

    assert isinstance(raised.value, module.SetupHooksError), "ModeRecordError is no SetupHooksError"
    assert RECORD_FILENAME in raised.value.message, f"{raised.value.message!r} does not name the record"


def test_an_unreadable_record_fails_both_forms_and_writes_nothing(world: World) -> None:
    """UB-10, design C2 `session_start` step 2: under a record that is not readable, the command line exits 1 naming
    the record on standard error, `--session-start` exits 1 with the one failure line naming the setup command, and
    no config byte or listed value changes."""
    require_script()
    project = world.project()
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    write_bytes(path=world.common(cwd=project) / RECORD_FILENAME, data=NOT_JSON_BYTES)
    script = installed_copy(project=project)
    before = world.state(project=project)

    completed = run_script(script=script, cwd=project)
    gated = run_script(script=script, cwd=project, session_start=True)

    lines = printed_lines(text=gated.stdout)
    assert completed.returncode == EXIT_ERROR, described(completed=completed)
    assert RECORD_FILENAME in completed.stderr and ERROR_RECORD in completed.stderr, described(completed=completed)
    assert gated.returncode == EXIT_ERROR, described(completed=gated)
    assert len(lines) == 1, described(completed=gated)
    assert lines[0].startswith(SESSION_FAILED) and lines[0].endswith(SESSION_RUN_IN_TOP), described(completed=gated)
    assert world.state(project=project) == before


# --- `--session-start`: AC-2.1 to AC-2.3, UB-8, UB-11 ---------------------------------------------------------------

REPAIR_CASES: Tuple[Tuple[Tuple[str, ...], Tuple[str, ...], str, str], ...] = (
    ((), (), f"{SESSION_REPAIRED}{SESSION_NO_VALUE}", "unset"),
    ((), (GLOBAL_VALUE,), replacing(line=SESSION_REPAIRED, scope=SCOPE_GLOBAL, value=GLOBAL_VALUE), "global-value"),
    ((SYSTEM_VALUE,), (), replacing(line=SESSION_REPAIRED, scope=SCOPE_SYSTEM, value=SYSTEM_VALUE), "system-value"),
)


@pytest.mark.parametrize(
    argnames=("system", "global_values", "expected"),
    argvalues=[(system, global_values, expected) for system, global_values, expected, _ in REPAIR_CASES],
    ids=[label for _, _, _, label in REPAIR_CASES],
)
def test_session_start_repairs_and_names_what_it_replaced(
    system: Tuple[str, ...], global_values: Tuple[str, ...], expected: str, world: World
) -> None:
    """AC-2.1 (and UB-7's exception): with the value unset, or a foreign global or system value, `--session-start`
    exits 0 printing the one repaired line, naming the scope and value it replaced or that no value was set; the
    listing then ends in `local .githooks` with the foreign value still listed, and the hooks' modes are unchanged."""
    require_script()
    project = world.project()
    world.set_scopes(system=system, global_values=global_values)
    script = installed_copy(project=project)
    modes = hook_modes(project=project)

    gated = run_script(script=script, cwd=project, session_start=True)

    assert gated.returncode == EXIT_OK, described(completed=gated)
    assert printed_lines(text=gated.stdout) == [expected], described(completed=gated)
    assert world.listing(cwd=project) == listing_after_enable(system=system, global_values=global_values)
    assert hook_modes(project=project) == modes


def test_session_start_reports_a_write_git_refuses_and_changes_nothing(world: World) -> None:
    """AC-2.2: with `<common>/config.lock` present, `--session-start` exits 1 with the one failure line, git's error
    and the setup command; no config byte or listed value changes."""
    require_script()
    project = world.project()
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    script = installed_copy(project=project)
    world.lock(project=project)
    refused = world.run_git(cwd=project, args=LOCAL_WRITE)
    assert refused.returncode != GIT_SUCCESS, f"git wrote the config past config.lock: {described(completed=refused)}"
    before = world.state(project=project)

    gated = run_script(script=script, cwd=project, session_start=True)

    lines = printed_lines(text=gated.stdout)
    assert gated.returncode == EXIT_ERROR, described(completed=gated)
    assert len(lines) == 1, described(completed=gated)
    assert lines[0].startswith(SESSION_FAILED) and lines[0].endswith(SESSION_RUN_IN_TOP), described(completed=gated)
    assert git_error_core(stderr=refused.stderr) in folded(text=lines[0]), described(completed=gated)
    assert world.state(project=project) == before


def test_session_start_reports_a_worktree_value_that_outranks_the_write(world: World) -> None:
    """AC-2.2: with a worktree-scope value, the value read back after the write does not resolve: `--session-start`
    exits 1 with the one failure line naming the value, the `worktree` scope and the setup command."""
    require_script()
    project = world.project()
    world.set_worktree(project=project, value=WORKTREE_VALUE)
    script = installed_copy(project=project)

    gated = run_script(script=script, cwd=project, session_start=True)

    still = ERROR_STILL.format(value=WORKTREE_VALUE, scope=SCOPE_WORKTREE)
    assert gated.returncode == EXIT_ERROR, described(completed=gated)
    assert printed_lines(text=gated.stdout) == [f"{SESSION_FAILED}{still}{SESSION_RUN_IN_TOP}"], described(
        completed=gated
    )


@pytest.mark.parametrize(argnames="form", argvalues=RESOLVING_FORMS)
def test_session_start_is_silent_where_the_value_resolves(form: str, world: World) -> None:
    """AC-2.3: where the local value is `.githooks`, `./.githooks`, `.githooks/` or the absolute path of the work
    tree's `.githooks` (on Windows also in another letter case), over a foreign global value, `--session-start` exits 0,
    prints nothing and changes no config byte."""
    require_script()
    project = world.project()
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    value = rendered(form=form, top=world.top(cwd=project), project=project)
    assert value is not None, f"{form} renders no value"
    world.set_local(project=project, value=value)
    script = installed_copy(project=project)
    before = world.state(project=project)

    gated = run_script(script=script, cwd=project, session_start=True)

    assert (gated.returncode, gated.stdout) == (EXIT_OK, NO_OUTPUT), described(completed=gated)
    assert world.state(project=project) == before


PLACEMENT_INSTALLED = "installed-at-the-top-level"
PLACEMENT_ELSEWHERE = "run-from-elsewhere"


def setup_commands(*, placement: str) -> Tuple[str, ...]:
    """The setup command the failure line names: `python scripts/setup_hooks.py` for the copy at
    `<top>/scripts/setup_hooks.py`, else `python <its absolute path>`, the path spelled either way, quoted or not."""
    if placement == PLACEMENT_INSTALLED:
        return (SETUP_COMMAND_IN_TOP,)
    paths = {str(SCRIPT), str(SCRIPT.resolve()), SCRIPT.resolve().as_posix()}
    return tuple(
        SETUP_COMMAND_ELSEWHERE.format(path=form) for path in paths for form in (path, QUOTED.format(text=path))
    )


@pytest.mark.parametrize(argnames="placement", argvalues=(PLACEMENT_INSTALLED, PLACEMENT_ELSEWHERE))
def test_session_start_reports_a_missing_githooks(placement: str, world: World) -> None:
    """UB-8, design C2 `session_start` step 4: in a work tree without `.githooks`, over a foreign global value,
    `--session-start` exits 1 with the one failure line naming `<top>/.githooks` and the setup command; no config byte
    or listed value changes."""
    require_script()
    project = world.project(hooks=False)
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    script = installed_copy(project=project) if placement == PLACEMENT_INSTALLED else SCRIPT
    before = world.state(project=project)
    forms = world.hooks_path_forms(project=project)

    gated = run_script(script=script, cwd=project, session_start=True)

    lines = printed_lines(text=gated.stdout)
    assert gated.returncode == EXIT_ERROR, described(completed=gated)
    assert len(lines) == 1 and lines[0].startswith(SESSION_FAILED), described(completed=gated)
    assert any(ERROR_NO_HOOKS.format(path=form) in lines[0] for form in forms), described(completed=gated)
    commands = setup_commands(placement=placement)
    assert any(f"{RUN_PREFIX}{command}" in lines[0] for command in commands), described(completed=gated)
    assert world.state(project=project) == before


def test_session_start_does_not_judge_outside_git(
    world: World, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-11: in a directory outside any git repository (the ceiling keeps git inside `tmp_path`), `session_start`
    returns 3 and prints nothing, and so does `--session-start`."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_SESSION_START, NAME_LOCAL_GIT))
    outside = world.base / OUTSIDE_DIR_NAME
    outside.mkdir()
    probe = world.run_git(cwd=outside, args=REV_PARSE_TOP)
    assert probe.returncode != GIT_SUCCESS, f"git found a repository around {outside}: {described(completed=probe)}"

    status = module.session_start(cwd=outside, git=module.LocalGit(root=outside))
    printed = capsys.readouterr().out
    gated = run_script(script=SCRIPT, cwd=outside, session_start=True)

    assert (status, printed) == (EXIT_NOT_JUDGED, NO_OUTPUT)
    assert (gated.returncode, gated.stdout) == (EXIT_NOT_JUDGED, NO_OUTPUT), described(completed=gated)


def test_session_start_does_not_judge_a_subdirectory_of_a_work_tree(
    world: World, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-11: in a subdirectory of a work tree whose value is unset, `session_start(cwd=<that subdirectory>)` returns
    3 and prints nothing, and so does `--session-start` there; `<common>/config` keeps every byte."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_SESSION_START, NAME_LOCAL_GIT))
    project = world.project()
    subdirectory = project / SUBDIRECTORY_NAME
    subdirectory.mkdir()
    script = installed_copy(project=project)
    before = world.state(project=project)
    assert before.listing == (), f"the work tree's value is set: {before.listing}"

    status = module.session_start(cwd=subdirectory, git=module.LocalGit(root=subdirectory))
    printed = capsys.readouterr().out
    gated = run_script(script=script, cwd=subdirectory, session_start=True)

    assert (status, printed) == (EXIT_NOT_JUDGED, NO_OUTPUT)
    assert (gated.returncode, gated.stdout) == (EXIT_NOT_JUDGED, NO_OUTPUT), described(completed=gated)
    assert world.state(project=project) == before


# --- #179 AC-1.1 to AC-1.9: the no-commit setup step (design C4) ----------------------------------------------------


def test_no_commit_setup_places_both_hooks(world: World) -> None:
    """AC-1.1: after the command line with `--hook-source`, `<common>/framework-hooks/pre-commit` and `pre-push` hold
    the source's bytes; where `os.name != "nt"` their modes carry the execute bits, and on Windows they are the mode
    a plain copy has. A second run over edited copies restores the source's bytes."""
    require_script()
    project = world.no_commit_project()
    hooks = world.framework_hooks(cwd=project)
    fresh = world.base / FRESH_COPY_NAME
    shutil.copyfile(src=HOOK_SOURCE / HOOK_PRE_COMMIT, dst=fresh)

    first = run_setup(cwd=project)

    assert first.returncode == EXIT_OK, described(completed=first)
    for name in HOOK_NAMES:
        copy = hooks / name
        assert copy.read_bytes() == (HOOK_SOURCE / name).read_bytes(), f"{copy} does not hold the source's bytes"
        mode = copy.stat().st_mode
        if ON_WINDOWS:
            assert mode == fresh.stat().st_mode, f"{copy}: mode {mode:o} on Windows"
        else:
            assert mode & EXECUTE_BITS == EXECUTE_BITS, f"{copy}: mode {mode:o} lacks the execute bits"
    for name in HOOK_NAMES:
        write_bytes(path=hooks / name, data=EDITED_COPY_BYTES)

    second = run_setup(cwd=project)

    assert second.returncode == EXIT_OK, described(completed=second)
    for name in HOOK_NAMES:
        assert (hooks / name).read_bytes() == (HOOK_SOURCE / name).read_bytes(), f"{name} was not replaced"


def expected_record(*, world: World, project: Path, case: ForeignCase) -> Dict[str, Optional[str]]:
    """The chain record AC-1.2 asks for: the scope of the value the fixture wrote last, which git lists last, and that
    value as git lists it with `--type=path` (a leading `~/` expanded against the child mapping's `HOME`); null for
    both where no value is set. git's listing is first held to what the fixture wrote."""
    written = [
        *((SCOPE_SYSTEM, foreign) for foreign in case.system),
        *((SCOPE_GLOBAL, foreign) for foreign in case.global_values),
    ]
    listed = world.typed_listing(cwd=project)
    assert [scope for scope, _ in listed] == [scope for scope, _ in written], f"git lists {listed} for {case}"
    if not written:
        return record_holds(scope=None, value=None)
    scope, foreign = written[-1]
    value = listed[-1][1]
    if foreign.form == FOREIGN_HOME:
        home_path = Path(f"{world.home}/{foreign.directory}/{foreign.name}")
        assert Path(value) == home_path, f"git expanded {foreign.value(base=world.base)!r} to {value!r}"
    else:
        assert value == foreign.value(base=world.base), f"git lists {value!r} for {foreign}"
    return record_holds(scope=scope, value=value)


@pytest.fixture(scope="module")
def no_commit_property_world(tmp_path_factory: pytest.TempPathFactory) -> PropertyWorld:
    """Module-scoped, as `property_world` is: the no-commit work tree the AC-1.2 property resets before each example,
    recording no command until an example records `host_command()`."""
    made = World(base=tmp_path_factory.mktemp(basename=NO_COMMIT_PROPERTY_BASE_NAME))
    return PropertyWorld(world=made, project=made.no_commit_project(record=False))


#: AC-1.2's example with no value set at any scope, outside what `foreign_cases` draws.
CASE_NOTHING_SET = ForeignCase(system=(), global_values=())


@hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
@hypothesis.given(case=foreign_cases())
@hypothesis.example(case=CASE_NOTHING_SET)
@hypothesis.example(case=CASE_ABSOLUTE_SYSTEM)
@hypothesis.example(case=CASE_RELATIVE_GLOBAL_WITH_SPACES)
@hypothesis.example(case=CASE_EVERY_FORM)
def test_no_commit_setup_records_whatever_value_it_replaces(
    no_commit_property_world: PropertyWorld, case: ForeignCase
) -> None:
    """AC-1.2: for foreign values at the system or the global scope (#209's `foreign_cases`: absolute, relative,
    under `~/` and holding spaces), the command line with `--hook-source` exits 0 and the chain record holds the scope
    the fixture wrote and the value it wrote, a leading `~/` expanded against the child mapping's `HOME`; with no
    value set it holds null for both. Each example starts with no local value, no chain record and no framework hook
    directory, and records `host_command()`, since the command line selects on this host's PATH (#229 design C4)."""
    require_script()
    world = no_commit_property_world.world
    project = no_commit_property_world.project
    world.record_command(project=project, command=host_command())
    common = world.common(cwd=project)
    world.set_scopes(
        system=[foreign.value(base=world.base) for foreign in case.system],
        global_values=[foreign.value(base=world.base) for foreign in case.global_values],
    )
    world.unset_local(project=project)
    (common / CHAIN_RECORD_FILENAME).unlink(missing_ok=True)
    shutil.rmtree(path=common / FRAMEWORK_HOOKS_DIR_NAME, ignore_errors=True)
    expected = expected_record(world=world, project=project, case=case)

    completed = run_setup(cwd=project, env=world.environment())

    assert completed.returncode == EXIT_OK, described(completed=completed)
    assert read_record(path=common / CHAIN_RECORD_FILENAME) == expected, case


def test_no_commit_setup_records_an_empty_global_value(world: World) -> None:
    """AC-1.2's empty-global example (DL-017): with an empty global value, and a `commit-msg` at the work tree's top
    and in `<common>/hooks`, the command line exits 0, the chain record holds `global` and the empty string, not null,
    and the framework hook directory holds no `commit-msg`: an empty value names no chained directory."""
    require_script()
    project = world.no_commit_project()
    common = world.common(cwd=project)
    world.set_scopes(global_values=(EMPTY_VALUE,))
    write_chained(directory=project, names=(COMMIT_MSG,))
    write_chained(directory=common / DEFAULT_HOOKS_DIR_NAME, names=(COMMIT_MSG,))
    listed = world.typed_listing(cwd=project)
    assert listed == [(SCOPE_GLOBAL, EMPTY_VALUE)], f"git lists {listed} for an empty global value"

    completed = run_setup(cwd=project)

    assert completed.returncode == EXIT_OK, described(completed=completed)
    assert read_record(path=common / CHAIN_RECORD_FILENAME) == record_holds(scope=SCOPE_GLOBAL, value=EMPTY_VALUE)
    assert COMMIT_MSG not in entry_names(directory=common / FRAMEWORK_HOOKS_DIR_NAME)


def test_a_failed_record_write_leaves_the_value(world: World) -> None:
    """AC-1.2, AC-5.2, design C4 `write_chain`: with a directory at `<common>/framework-hooks-chain.json`, the command
    line exits 1 naming the record, and so does `--session-start` after a local `.husky/_`, with the one failure line
    naming it and the setup command with `--hook-source`; `<common>/config`'s bytes, the other scopes and the listing
    are unchanged by either."""
    require_script()
    project = world.no_commit_project()
    common = world.common(cwd=project)
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    (common / CHAIN_RECORD_FILENAME).mkdir()
    script = installed_copy(project=project)
    before = world.state(project=project)

    completed = run_setup(cwd=project)
    after_setup = world.state(project=project)
    place_framework_hooks(hooks=common / FRAMEWORK_HOOKS_DIR_NAME)
    world.set_local(project=project, value=HUSKY_VALUE)
    rewritten = world.state(project=project)
    gated = run_script(script=script, cwd=project, session_start=True)

    lines = printed_lines(text=gated.stdout)
    assert completed.returncode == EXIT_ERROR, described(completed=completed)
    assert CHAIN_RECORD_FILENAME in completed.stderr, described(completed=completed)
    assert after_setup == before
    assert gated.returncode == EXIT_ERROR, described(completed=gated)
    assert len(lines) == 1 and lines[0].startswith(SESSION_FAILED), described(completed=gated)
    assert CHAIN_RECORD_FILENAME in lines[0] and lines[0].endswith(SESSION_RUN_NO_COMMIT), described(completed=gated)
    assert world.state(project=project) == rewritten


def test_no_commit_setup_writes_the_absolute_value(world: World) -> None:
    """AC-1.3: over a global value, `git config --local --get core.hooksPath` is then the absolute framework hook
    directory in forward slashes, the listing ends with it, and the printed lines are the set line, naming it and the
    scope and value it replaced, then the `push.default` line (#176 AC-3, review iteration-01 B1), then the record line
    naming `host_command()` (#229 AC-1.3)."""
    require_script()
    project = world.no_commit_project()
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    hooks = world.framework_hooks(cwd=project)

    completed = run_setup(cwd=project)
    local = world.run_git(cwd=project, args=[CONFIG, LOCAL_OPTION, GET_OPTION, HOOKS_PATH_KEY])

    expected = [
        [
            replacing(line=NO_COMMIT_SET.format(directory=form), scope=SCOPE_GLOBAL, value=GLOBAL_VALUE),
            PUSH_DEFAULT_LINE,
            command_line(command=host_command()),
        ]
        for form in directory_forms(directory=hooks)
    ]
    assert completed.returncode == EXIT_OK, described(completed=completed)
    assert hooks.is_absolute()
    assert local.returncode == GIT_SUCCESS, described(completed=local)
    assert as_text(data=local.stdout).splitlines() == [hooks.as_posix()]
    assert world.listing(cwd=project) == [(SCOPE_GLOBAL, GLOBAL_VALUE), (SCOPE_LOCAL, hooks.as_posix())]
    assert printed_lines(text=completed.stdout) in expected, described(completed=completed)


def test_no_commit_setup_reports_a_value_read_back_that_does_not_resolve(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.4: `enable` given the hook source, with an `AnsweringGit` whose read-back lists a `worktree` value
    elsewhere, raises `NotEffectiveError`, whose `stderr_line` holds `is still`, that value, `worktree` and `outranks
    the local <dir>`."""
    module = load_script(monkeypatch=monkeypatch, names=(*ENABLE_NAMES, NAME_NOT_EFFECTIVE_ERROR, *NO_COMMIT_NAMES))
    require_keyword(function=module.enable, keyword=KEYWORD_HOOK_SOURCE)
    project = world.no_commit_project()
    hooks = world.framework_hooks(cwd=project)
    git = AnsweringGit(local=module.LocalGit(root=project), entries=read_back_elsewhere(hooks=hooks))

    with pytest.raises(expected_exception=module.NotEffectiveError) as raised:
        module.enable(root=project, git=git, hook_source=HOOK_SOURCE)

    line = raised.value.stderr_line()
    assert git.answered >= 1, "enable read no value back after its write"
    assert IS_STILL in line and WORKTREE_VALUE in line and SCOPE_WORKTREE in line, line
    assert OUTRANKS_DIRECTORY.format(directory=hooks.as_posix()) in line, line


def test_no_commit_setup_run_again_keeps_the_chain_record(world: World) -> None:
    """AC-1.5: a second run, after a first one that replaced a global value, leaves the chain record's bytes unchanged
    (it still holds the global value, never the framework hook directory) and prints the set line, replacing no value,
    then the `push.default` line (#176 AC-3, review iteration-01 B1), then the record line naming `host_command()`
    (#229 AC-1.3)."""
    require_script()
    project = world.no_commit_project()
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    hooks = world.framework_hooks(cwd=project)
    record = world.chain_record(cwd=project)

    first = run_setup(cwd=project)
    assert first.returncode == EXIT_OK, described(completed=first)
    recorded = record.read_bytes()
    second = run_setup(cwd=project)

    command = command_line(command=host_command())
    expected = [
        [NO_COMMIT_SET.format(directory=form), PUSH_DEFAULT_LINE, command] for form in directory_forms(directory=hooks)
    ]
    assert second.returncode == EXIT_OK, described(completed=second)
    assert record.read_bytes() == recorded
    assert read_record(path=record) == record_holds(scope=SCOPE_GLOBAL, value=GLOBAL_VALUE)
    assert printed_lines(text=second.stdout) in expected, described(completed=second)


def test_no_commit_setup_over_deleted_framework_hooks_keeps_the_chain_record(world: World) -> None:
    """AC-1.5, review/adversarial-verifier/verify-iteration-01.md V1: after a first run over a global value naming
    another directory, which holds a `commit-msg`, `<common>/framework-hooks` is deleted, as AC-5.3's lost framework
    hooks are, and the command line runs again. The local value it set still names that directory, so the second run
    exits 0, leaves the chain record's bytes unchanged (it still holds the global value, never the framework hook
    directory), replaces no value, and puts both hooks and the `commit-msg` mirror copy back, each holding the
    source's bytes."""
    require_script()
    project = world.no_commit_project()
    chained = world.base / TARGET_HOOKS_DIR_NAME
    write_chained(directory=chained, names=(COMMIT_MSG,))
    world.set_scopes(global_values=(chained.as_posix(),))
    hooks = world.framework_hooks(cwd=project)
    record = world.chain_record(cwd=project)
    first = run_setup(cwd=project)
    assert first.returncode == EXIT_OK, described(completed=first)
    recorded = record.read_bytes()
    assert read_record(path=record) == record_holds(scope=SCOPE_GLOBAL, value=chained.as_posix())
    shutil.rmtree(path=hooks)

    second = run_setup(cwd=project)

    shown = described(completed=second)
    assert second.returncode == EXIT_OK, shown
    assert record.read_bytes() == recorded, f"the chain record became {read_record(path=record)}; {shown}"
    assert REPLACING_WORD not in second.stdout, f"the second run replaced a value; {shown}"
    assert entry_names(directory=hooks) == sorted((*HOOK_NAMES, COMMIT_MSG)), shown
    sources = {name: HOOK_SOURCE / name for name in HOOK_NAMES}
    sources[COMMIT_MSG] = HOOK_SOURCE / HOOK_PRE_COMMIT
    wrong = sorted(name for name, source in sources.items() if (hooks / name).read_bytes() != source.read_bytes())
    assert not wrong, f"{wrong} in {hooks} do not hold the source's bytes; {shown}"


def test_no_commit_setup_writes_nothing_in_the_work_tree(world: World) -> None:
    """AC-1.6: in a clean work tree, the command line exits 0 and both copies are in `<common>/framework-hooks`; the
    files under the work tree (its `.git` aside) and their bytes are the same before and after, none of `.githooks`,
    `.pre-commit-config.yaml` and `.secrets.baseline` exists, and `git status --porcelain --untracked-files=all`
    prints nothing."""
    require_script()
    project = world.no_commit_project()
    world.commit_all(project=project)
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    hooks = world.framework_hooks(cwd=project)
    before = tree_snapshot(root=project, skip=(GIT_DIR_NAME,))

    completed = run_setup(cwd=project)
    status = world.git(cwd=project, args=STATUS_ALL)

    assert completed.returncode == EXIT_OK, described(completed=completed)
    assert all((hooks / name).is_file() for name in HOOK_NAMES), f"{hooks} lacks a framework hook"
    assert tree_snapshot(root=project, skip=(GIT_DIR_NAME,)) == before
    assert not any((project / name).exists() for name in (HOOKS_DIR_NAME, PRE_COMMIT_CONFIG_NAME, BASELINE_NAME))
    assert as_text(data=status) == NO_OUTPUT, as_text(data=status)


def test_no_commit_setup_without_a_hook_source_names_the_option(world: World) -> None:
    """AC-1.7: in a no-commit install, the command line without `--hook-source` exits 1 naming the option on standard
    error; the config bytes, the listing and the list of files in the common directory are unchanged."""
    require_script()
    project = world.no_commit_project()
    world.set_scopes(system=(SYSTEM_VALUE,), global_values=(GLOBAL_VALUE,))
    common = world.common(cwd=project)
    before = world.state(project=project)
    names = tree_names(root=common)

    completed = run_script(script=SCRIPT, cwd=project)

    assert completed.returncode == EXIT_ERROR, described(completed=completed)
    assert OPTION_HOOK_SOURCE in completed.stderr, described(completed=completed)
    assert world.state(project=project) == before
    assert tree_names(root=common) == names


SOURCE_MISSING = "missing"
SOURCE_A_DIRECTORY = "a-directory"
SOURCE_ROWS: Tuple[Tuple[str, str], ...] = (
    (HOOK_PRE_COMMIT, SOURCE_MISSING),
    (HOOK_PRE_PUSH, SOURCE_MISSING),
    (HOOK_PRE_COMMIT, SOURCE_A_DIRECTORY),
)


@pytest.mark.parametrize(
    argnames=("absent", "form"), argvalues=SOURCE_ROWS, ids=[f"{name}-{form}" for name, form in SOURCE_ROWS]
)
def test_a_missing_source_hook_fails_naming_it(absent: str, form: str, world: World) -> None:
    """AC-1.7: where `DIR/pre-commit` or `DIR/pre-push` is not a file (missing, or a directory), the command line
    exits 1 naming that path on standard error; the config bytes, the listing and the list of files in the common
    directory are unchanged."""
    require_script()
    project = world.no_commit_project()
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    common = world.common(cwd=project)
    source = world.base / SOURCE_DIR_NAME
    source.mkdir()
    for name in HOOK_NAMES:
        if name != absent:
            shutil.copyfile(src=HOOK_SOURCE / name, dst=source / name)
    if form == SOURCE_A_DIRECTORY:
        (source / absent).mkdir()
    before = world.state(project=project)
    names = tree_names(root=common)

    completed = run_setup(cwd=project, source=source)

    forms = path_forms(path=source / absent)
    assert completed.returncode == EXIT_ERROR, described(completed=completed)
    assert any(ERROR_NOT_A_FILE.format(path=path) in completed.stderr for path in forms), described(completed=completed)
    assert world.state(project=project) == before
    assert tree_names(root=common) == names


def test_no_commit_setup_refuses_a_worktree_value_before_any_write(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.8, DL-014, DL-016: with `extensions.worktreeConfig` set and a `--worktree` value, `enable` given the hook
    source raises `WorktreeValueError`, a `SetupHooksError` whose `stderr_line` is its message, and the command line
    exits 1 with that one line on standard error: `core.hooksPath is <value> from the worktree scope, which outranks
    any local value`. No config byte or listed value changes, and neither `framework-hooks` nor the chain record
    exists."""
    module = load_script(monkeypatch=monkeypatch, names=(*ENABLE_NAMES, *NO_COMMIT_NAMES))
    require_keyword(function=module.enable, keyword=KEYWORD_HOOK_SOURCE)
    project = world.no_commit_project()
    world.set_worktree(project=project, value=WORKTREE_VALUE)
    common = world.common(cwd=project)
    before = world.state(project=project)
    line = ERROR_WORKTREE.format(value=WORKTREE_VALUE)

    with pytest.raises(expected_exception=module.WorktreeValueError) as raised:
        module.enable(root=project, git=module.LocalGit(root=project), hook_source=HOOK_SOURCE)
    completed = run_setup(cwd=project)

    assert isinstance(raised.value, module.SetupHooksError), "WorktreeValueError is no SetupHooksError"
    assert raised.value.stderr_line() == line
    assert completed.returncode == EXIT_ERROR, described(completed=completed)
    assert printed_lines(text=completed.stderr) == [line], described(completed=completed)
    assert world.state(project=project) == before
    assert not (common / FRAMEWORK_HOOKS_DIR_NAME).exists()
    assert not (common / CHAIN_RECORD_FILENAME).exists()


CHAINED_DEFAULT = "the-default-directory"
CHAINED_GLOBAL = "a-global-value"
MIRRORED_NAMES = (COMMIT_MSG, PREPARE_COMMIT_MSG)


@pytest.mark.parametrize(argnames="chained_by", argvalues=(CHAINED_DEFAULT, CHAINED_GLOBAL))
def test_no_commit_setup_mirrors_the_chained_hook_names(chained_by: str, world: World) -> None:
    """AC-1.9: with a chained directory (`<common>/hooks` where no value is set, or a global value's directory)
    holding `commit-msg`, `prepare-commit-msg` and a file `h`, the framework hook directory holds the source's
    `pre-commit` bytes under the two hook names, with the execute bits where `os.name != "nt"`, and no `h`; the first
    of the three printed lines names both names after the set line, the second is the `push.default` line (#176
    AC-3, review iteration-01 B1), and the third the record line naming `host_command()` (#229 AC-1.3)."""
    require_script()
    project = world.no_commit_project()
    common = world.common(cwd=project)
    hooks = common / FRAMEWORK_HOOKS_DIR_NAME
    chained = common / DEFAULT_HOOKS_DIR_NAME if chained_by == CHAINED_DEFAULT else world.base / TARGET_HOOKS_DIR_NAME
    write_chained(directory=chained, names=(*MIRRORED_NAMES, NOT_A_HOOK_NAME))
    if chained_by == CHAINED_GLOBAL:
        world.set_scopes(global_values=(chained.as_posix(),))

    completed = run_setup(cwd=project)

    assert completed.returncode == EXIT_OK, described(completed=completed)
    assert entry_names(directory=hooks) == sorted((*HOOK_NAMES, *MIRRORED_NAMES))
    source = (HOOK_SOURCE / HOOK_PRE_COMMIT).read_bytes()
    for name in MIRRORED_NAMES:
        mirror = hooks / name
        assert mirror.read_bytes() == source, f"{mirror} does not hold the source's pre-commit bytes"
        if not ON_WINDOWS:
            assert mirror.stat().st_mode & EXECUTE_BITS == EXECUTE_BITS, f"{mirror} lacks the execute bits"
    set_lines = [NO_COMMIT_SET.format(directory=form) for form in directory_forms(directory=hooks)]
    if chained_by == CHAINED_GLOBAL:
        set_lines = [replacing(line=line, scope=SCOPE_GLOBAL, value=chained.as_posix()) for line in set_lines]
    lines = printed_lines(text=completed.stdout)
    prefixes = [f"{line}{ALSO_CHAINS}" for line in set_lines if lines and lines[0].startswith(f"{line}{ALSO_CHAINS}")]
    assert len(lines) == 3 and prefixes, described(completed=completed)
    assert lines[1:] == [PUSH_DEFAULT_LINE, command_line(command=host_command())], described(completed=completed)
    listed = set(NAME_SEPARATORS.split(string=lines[0][len(prefixes[0]) :]))
    assert set(MIRRORED_NAMES) <= listed and NOT_A_HOOK_NAME not in listed, described(completed=completed)


def test_a_failed_mirror_copy_writes_no_chain_record(world: World) -> None:
    """AC-1.9, design C4 step 3.4: with a chained `commit-msg` and a directory at `<common>/framework-hooks/commit-msg`,
    the command line exits 1 naming that path, no chain record exists, and no config byte or listed value changes."""
    require_script()
    project = world.no_commit_project()
    common = world.common(cwd=project)
    write_chained(directory=common / DEFAULT_HOOKS_DIR_NAME, names=(COMMIT_MSG,))
    blocked = common / FRAMEWORK_HOOKS_DIR_NAME / COMMIT_MSG
    blocked.mkdir(parents=True)
    before = world.state(project=project)

    completed = run_setup(cwd=project)

    assert completed.returncode == EXIT_ERROR, described(completed=completed)
    assert any(form in completed.stderr for form in path_forms(path=blocked)), described(completed=completed)
    assert not (common / CHAIN_RECORD_FILENAME).exists()
    assert world.state(project=project) == before


# --- #179 AC-5.1 to AC-5.6: the no-commit session-start repair (design C5) ------------------------------------------

PLACE_MAIN = "main-checkout"
PLACE_LINKED = "linked-worktree"


@pytest.mark.parametrize(argnames="place", argvalues=(PLACE_MAIN, PLACE_LINKED))
def test_session_start_is_silent_where_the_framework_hooks_are_enabled(place: str, world: World) -> None:
    """AC-5.1, AC-6.2: after setup over a chained `commit-msg`, `--session-start` from the main checkout's top, or a
    linked worktree's, exits 0 and prints nothing; the bytes of `<common>/config` and of the chain record, the other
    scopes, the listing and the list of files in `framework-hooks` are unchanged."""
    require_script()
    project = world.no_commit_project()
    cwd = world.linked_worktree(project=project) if place == PLACE_LINKED else project
    common = world.common(cwd=project)
    hooks = common / FRAMEWORK_HOOKS_DIR_NAME
    record = common / CHAIN_RECORD_FILENAME
    write_chained(directory=common / DEFAULT_HOOKS_DIR_NAME, names=(COMMIT_MSG,))
    set_up(cwd=project)
    before = (world.state(project=project), file_or_none(path=record), entry_names(directory=hooks))

    gated = run_script(script=SCRIPT, cwd=cwd, session_start=True)

    assert (gated.returncode, gated.stdout) == (EXIT_OK, NO_OUTPUT), described(completed=gated)
    assert (world.state(project=project), file_or_none(path=record), entry_names(directory=hooks)) == before


REWRITTEN_ROWS: Tuple[Tuple[Optional[str], Optional[str], str], ...] = (
    (SCOPE_LOCAL, HUSKY_VALUE, "a-local-husky-value"),
    (SCOPE_GLOBAL, GLOBAL_VALUE, "a-global-value"),
    (None, None, "no-value-set"),
)


@pytest.mark.parametrize(
    argnames=("scope", "value"),
    argvalues=[(scope, value) for scope, value, _ in REWRITTEN_ROWS],
    ids=[label for _, _, label in REWRITTEN_ROWS],
)
def test_session_start_replaces_and_records_a_rewritten_value(
    scope: Optional[str], value: Optional[str], world: World
) -> None:
    """AC-5.2: with the framework hooks in place and a local `.husky/_`, a global value, or no value set,
    `--session-start` exits 0 and prints the one repaired line, naming the directory and the scope and value it
    replaced, or saying that no value was set; the chain record holds the replaced value, and the listing ends with
    the directory."""
    require_script()
    project = world.no_commit_project()
    hooks = world.framework_hooks(cwd=project)
    place_framework_hooks(hooks=hooks)
    if scope == SCOPE_LOCAL and value is not None:
        world.set_local(project=project, value=value)
    if scope == SCOPE_GLOBAL and value is not None:
        world.set_scopes(global_values=(value,))

    gated = run_script(script=SCRIPT, cwd=project, session_start=True)

    forms = directory_forms(directory=hooks)
    if scope is None or value is None:
        expected = [[f"{SESSION_NO_COMMIT_SET.format(directory=form)}{SESSION_NO_VALUE}"] for form in forms]
    else:
        expected = [
            [replacing(line=SESSION_NO_COMMIT_SET.format(directory=form), scope=scope, value=value)] for form in forms
        ]
    kept = [(SCOPE_GLOBAL, GLOBAL_VALUE)] if scope == SCOPE_GLOBAL else []
    assert gated.returncode == EXIT_OK, described(completed=gated)
    assert printed_lines(text=gated.stdout) in expected, described(completed=gated)
    assert read_record(path=world.chain_record(cwd=project)) == record_holds(scope=scope, value=value)
    assert world.listing(cwd=project) == [*kept, (SCOPE_LOCAL, hooks.as_posix())]


MISSING_COPY_ROWS: Tuple[Tuple[Optional[str], str], ...] = (
    (None, "never-set-up"),
    (HOOK_PRE_COMMIT, "pre-commit-deleted"),
    (HOOK_PRE_PUSH, "pre-push-deleted"),
)


@pytest.mark.parametrize(
    argnames="deleted", argvalues=[name for name, _ in MISSING_COPY_ROWS], ids=[label for _, label in MISSING_COPY_ROWS]
)
def test_session_start_reports_missing_framework_hooks(deleted: Optional[str], world: World) -> None:
    """AC-5.3: with no framework hooks at all, or after setup with one copy deleted, over a local `.husky/_`,
    `--session-start` exits 1 with one line naming the missing path and the setup command with `--hook-source`; the
    config bytes, the listing and the chain record are unchanged."""
    require_script()
    project = world.no_commit_project()
    hooks = world.framework_hooks(cwd=project)
    record = world.chain_record(cwd=project)
    script = installed_copy(project=project)
    if deleted is not None:
        set_up(cwd=project)
        (hooks / deleted).unlink()
    world.set_local(project=project, value=HUSKY_VALUE)
    missing = HOOK_NAMES if deleted is None else (deleted,)
    before = (world.state(project=project), file_or_none(path=record))

    gated = run_script(script=script, cwd=project, session_start=True)

    lines = printed_lines(text=gated.stdout)
    forms = [form for name in missing for form in path_forms(path=hooks / name)]
    assert gated.returncode == EXIT_ERROR, described(completed=gated)
    assert len(lines) == 1 and lines[0].startswith(SESSION_FAILED), described(completed=gated)
    assert lines[0].endswith(SESSION_RUN_NO_COMMIT), described(completed=gated)
    assert any(ERROR_NOT_A_FILE.format(path=form) in lines[0] for form in forms), described(completed=gated)
    assert (world.state(project=project), file_or_none(path=record)) == before


def test_session_start_reports_a_no_commit_write_git_refuses(world: World) -> None:
    """AC-5.3: with the framework hooks in place, a local `.husky/_` and `<common>/config.lock` present,
    `--session-start` exits 1 with one line naming git's error and the setup command with `--hook-source`; no config
    byte or listed value changes."""
    require_script()
    project = world.no_commit_project()
    hooks = world.framework_hooks(cwd=project)
    place_framework_hooks(hooks=hooks)
    world.set_local(project=project, value=HUSKY_VALUE)
    script = installed_copy(project=project)
    world.lock(project=project)
    refused = world.run_git(cwd=project, args=(CONFIG, LOCAL_OPTION, HOOKS_PATH_KEY, hooks.as_posix()))
    assert refused.returncode != GIT_SUCCESS, f"git wrote the config past config.lock: {described(completed=refused)}"
    before = world.state(project=project)

    gated = run_script(script=script, cwd=project, session_start=True)

    lines = printed_lines(text=gated.stdout)
    assert gated.returncode == EXIT_ERROR, described(completed=gated)
    assert len(lines) == 1 and lines[0].startswith(SESSION_FAILED), described(completed=gated)
    assert lines[0].endswith(SESSION_RUN_NO_COMMIT), described(completed=gated)
    assert git_error_core(stderr=refused.stderr) in folded(text=lines[0]), described(completed=gated)
    assert world.state(project=project) == before


def test_session_start_reports_a_value_read_back_that_does_not_resolve(
    world: World, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-5.3: with the framework hooks in place, `session_start` with an `AnsweringGit` whose read-back lists a
    `worktree` value elsewhere returns 1 and prints one failure line holding `is still`, that value and `worktree`."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_SESSION_START, NAME_LOCAL_GIT, *NO_COMMIT_NAMES))
    project = world.no_commit_project()
    hooks = world.framework_hooks(cwd=project)
    place_framework_hooks(hooks=hooks)
    git = AnsweringGit(local=module.LocalGit(root=project), entries=read_back_elsewhere(hooks=hooks))

    status = module.session_start(cwd=project, git=git)
    lines = printed_lines(text=capsys.readouterr().out)

    assert status == EXIT_ERROR, lines
    assert git.answered >= 1, "session_start read no value back after its write"
    assert len(lines) == 1 and lines[0].startswith(SESSION_FAILED), lines
    assert IS_STILL in lines[0] and WORKTREE_VALUE in lines[0] and SCOPE_WORKTREE in lines[0], lines


def test_session_start_refuses_a_worktree_value_before_any_write(world: World) -> None:
    """AC-5.5: after setup, with `extensions.worktreeConfig` and a `--worktree` value, `--session-start` exits 1 with
    one failure line whose reason is AC-1.8's line, followed by the setup command with `--hook-source`; the config
    bytes, the listing, the chain record and the list of files in `framework-hooks` are unchanged."""
    require_script()
    project = world.no_commit_project()
    hooks = world.framework_hooks(cwd=project)
    record = world.chain_record(cwd=project)
    set_up(cwd=project)
    world.set_worktree(project=project, value=WORKTREE_VALUE)
    script = installed_copy(project=project)
    before = (world.state(project=project), file_or_none(path=record), entry_names(directory=hooks))

    gated = run_script(script=script, cwd=project, session_start=True)

    expected = f"{SESSION_FAILED}{ERROR_WORKTREE.format(value=WORKTREE_VALUE)}{SESSION_RUN_NO_COMMIT}"
    assert gated.returncode == EXIT_ERROR, described(completed=gated)
    assert printed_lines(text=gated.stdout) == [expected], described(completed=gated)
    assert (world.state(project=project), file_or_none(path=record), entry_names(directory=hooks)) == before


def test_session_start_adds_missing_mirror_copies(world: World) -> None:
    """AC-5.6: after setup, a `commit-msg` is added to the chained directory (`<common>/hooks`, no value set);
    `--session-start` exits 0 and its one line names the directory and `commit-msg`, the copy holds the framework
    `pre-commit`'s bytes and, where `os.name != "nt"`, its mode. A second run prints nothing."""
    require_script()
    project = world.no_commit_project()
    common = world.common(cwd=project)
    hooks = common / FRAMEWORK_HOOKS_DIR_NAME
    set_up(cwd=project)
    write_chained(directory=common / DEFAULT_HOOKS_DIR_NAME, names=(COMMIT_MSG,))

    first = run_script(script=SCRIPT, cwd=project, session_start=True)
    second = run_script(script=SCRIPT, cwd=project, session_start=True)

    mirror = hooks / COMMIT_MSG
    framework = hooks / HOOK_PRE_COMMIT
    expected = [
        [SESSION_ALSO_CHAINS.format(directory=form, names=COMMIT_MSG)] for form in directory_forms(directory=hooks)
    ]
    assert first.returncode == EXIT_OK, described(completed=first)
    assert printed_lines(text=first.stdout) in expected, described(completed=first)
    assert mirror.read_bytes() == framework.read_bytes(), f"{mirror} does not hold the framework pre-commit's bytes"
    if not ON_WINDOWS:
        assert stat.S_IMODE(mirror.stat().st_mode) == stat.S_IMODE(framework.stat().st_mode)
    assert (second.returncode, second.stdout) == (EXIT_OK, NO_OUTPUT), described(completed=second)


# --- #179 AC-6.2, UB-2, UB-3 ----------------------------------------------------------------------------------------


def test_no_commit_setup_from_a_linked_worktree_uses_the_same_directory(world: World) -> None:
    """AC-6.2: run from a linked worktree, over a global value, the setup step writes the common directory's
    `framework-hooks`, the chain record and the local value the clone shares; a later run from the main checkout
    keeps all three."""
    require_script()
    project = world.no_commit_project()
    linked = world.linked_worktree(project=project)
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    common = world.common(cwd=project)
    hooks = common / FRAMEWORK_HOOKS_DIR_NAME
    record = common / CHAIN_RECORD_FILENAME
    local_read = (CONFIG, LOCAL_OPTION, GET_OPTION, HOOKS_PATH_KEY)

    from_linked = run_setup(cwd=linked)
    assert from_linked.returncode == EXIT_OK, described(completed=from_linked)
    written = (record.read_bytes(), world.git(cwd=project, args=local_read), tree_snapshot(root=hooks))
    from_main = run_setup(cwd=project)

    assert world.common(cwd=linked) == common
    assert all((hooks / name).is_file() for name in HOOK_NAMES), f"{hooks} lacks a framework hook"
    assert read_record(path=record) == record_holds(scope=SCOPE_GLOBAL, value=GLOBAL_VALUE)
    assert as_text(data=written[1]).splitlines() == [hooks.as_posix()]
    assert from_main.returncode == EXIT_OK, described(completed=from_main)
    assert (record.read_bytes(), world.git(cwd=project, args=local_read), tree_snapshot(root=hooks)) == written


def test_a_committed_install_ignores_the_hook_source(world: World) -> None:
    """UB-2: in a committed install (no record, `.githooks` tracked), the command line given a `--hook-source` that
    does not exist exits 0 and writes what a run without it writes: the same lines, `<common>/config` bytes, listing,
    hook modes and files of the common directory, in two work trees made alike."""
    require_script()
    given = world.project(name=WITH_SOURCE_DIR_NAME)
    plain = world.project(name=WITHOUT_SOURCE_DIR_NAME)
    world.set_scopes(system=(SYSTEM_VALUE,), global_values=(GLOBAL_VALUE,))
    absent = world.base / ABSENT_SOURCE_NAME

    with_source = run_setup(cwd=given, source=absent)
    without_source = run_script(script=SCRIPT, cwd=plain)

    given_common = world.common(cwd=given)
    plain_common = world.common(cwd=plain)
    assert with_source.returncode == EXIT_OK, described(completed=with_source)
    assert (with_source.returncode, with_source.stdout) == (without_source.returncode, without_source.stdout)
    assert (given_common / CONFIG_FILE_NAME).read_bytes() == (plain_common / CONFIG_FILE_NAME).read_bytes()
    assert world.listing(cwd=given) == world.listing(cwd=plain)
    assert hook_modes(project=given) == hook_modes(project=plain)
    assert tree_names(root=given_common) == tree_names(root=plain_common)
    assert not absent.exists()


def test_the_installer_call_skips_a_no_commit_install(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-3: `framework_installer/commands.py` `enable_tracked_hooks` calls `enable(root, git)` with no hook source,
    which `enable` makes optional (`hook_source=None`); on a no-commit install that call returns `skipped`, and the
    config bytes, the listing and the list of files in the common directory are unchanged."""
    module = load_script(monkeypatch=monkeypatch, names=ENABLE_NAMES)
    parameter = require_keyword(function=module.enable, keyword=KEYWORD_HOOK_SOURCE)
    project = world.no_commit_project()
    world.set_scopes(system=(SYSTEM_VALUE,), global_values=(GLOBAL_VALUE,))
    common = world.common(cwd=project)
    before = world.state(project=project)
    names = tree_names(root=common)

    result = module.enable(root=project, git=module.LocalGit(root=project))

    assert parameter.default is None, f"hook_source defaults to {parameter.default!r}"
    assert result.skipped is True, f"enable returned {result!r}"
    assert world.state(project=project) == before
    assert tree_names(root=common) == names


# --- #176 AC-3 and UB-1: `push.default nothing` in the no-commit setup step (change.md) -----------------------------


def test_no_commit_setup_sets_push_default_to_nothing(world: World) -> None:
    """#176 AC-3: after the command line with `--hook-source` in a no-commit install, `git config --local --get
    push.default`, run by real git in the scratch clone, prints `nothing`."""
    require_script()
    project = world.no_commit_project()

    completed = run_setup(cwd=project)
    local = world.run_git(cwd=project, args=PUSH_DEFAULT_READ)

    assert completed.returncode == EXIT_OK, described(completed=completed)
    assert local.returncode == GIT_SUCCESS, described(completed=local)
    assert as_text(data=local.stdout).splitlines() == [PUSH_DEFAULT_NOTHING], described(completed=local)


def test_no_commit_setup_prints_the_push_default_line_after_the_set_line(world: World) -> None:
    """#176 AC-3: with no value set, the command line with `--hook-source` exits 0 and prints three lines, in this
    order: the set line naming the framework hook directory, then `push.default: set the local value to nothing`, then
    the record line naming `host_command()` (#229 AC-1.3)."""
    require_script()
    project = world.no_commit_project()
    hooks = world.framework_hooks(cwd=project)

    completed = run_setup(cwd=project)

    command = command_line(command=host_command())
    expected = [
        [NO_COMMIT_SET.format(directory=form), PUSH_DEFAULT_LINE, command] for form in directory_forms(directory=hooks)
    ]
    assert completed.returncode == EXIT_OK, described(completed=completed)
    assert printed_lines(text=completed.stdout) in expected, described(completed=completed)


def test_a_push_with_no_refspec_fails_after_no_commit_setup(world: World) -> None:
    """#176 AC-3: a no-commit clone whose `main` tracks `main` of a local bare remote, with no `remote.origin.push` and
    no worktree-scope `push.default`, is set up and commits again. `git push` with no refspec, its hooks off, then
    exits non-zero, and the remote's `main` still names the commit it held. The same push under `-c
    push.default=simple`, git's default, would send the commit (`--dry-run` exits 0), so what refuses the push is
    `push.default` and not the clone."""
    require_script()
    project = world.no_commit_project()
    remote = world.base / BARE_REMOTE_DIR_NAME
    world.git(cwd=world.base, args=[*GIT_INIT_BARE, str(remote)])
    world.commit_all(project=project)
    world.git(cwd=project, args=[*REMOTE_ADD, remote.as_posix()])
    world.git(cwd=project, args=[*world.hooks_off(), *PUSH_SET_UPSTREAM])
    set_up(cwd=project)
    write_bytes(path=project / LATER_FILE_NAME, data=LATER_FILE_BYTES)
    world.commit_all(project=project)
    held = world.object_name(cwd=remote, ref=TRUNK_REF)
    assert world.object_name(cwd=project, ref=HEAD_REF) != held, "the clone holds no commit the remote lacks"

    pushed = world.run_git(cwd=project, args=[*world.hooks_off(), PUSH])
    simple = world.run_git(
        cwd=project,
        args=[*world.hooks_off(), COMMAND_FLAG, f"{PUSH_DEFAULT_KEY}={SIMPLE_PUSH_DEFAULT}", PUSH, DRY_RUN_OPTION],
    )

    assert pushed.returncode != GIT_SUCCESS, described(completed=pushed)
    assert world.object_name(cwd=remote, ref=TRUNK_REF) == held, described(completed=pushed)
    assert simple.returncode == GIT_SUCCESS, described(completed=simple)


@pytest.mark.usefixtures("capsys")
def test_a_failed_push_default_write_fails_the_no_commit_setup(
    world: World, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """#176 AC-3: the command line with `--hook-source`, run in process by `main` with a `PushDefaultGit` that answers
    the write `git config --local push.default nothing` as git answers it past `<common>/config.lock`, exits 1, and its
    standard-error line names that write and git's error."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_MAIN, NAME_LOCAL_GIT, *NO_COMMIT_NAMES))
    project = world.no_commit_project()
    world.lock(project=project)
    refused = world.run_git(cwd=project, args=PUSH_DEFAULT_WRITE)
    (world.common(cwd=project) / LOCK_FILE_NAME).unlink()
    assert refused.returncode != GIT_SUCCESS, f"git wrote the config past config.lock: {described(completed=refused)}"
    failure = FakeAnswer(
        returncode=refused.returncode, output=refused.stdout, errors=folded(text=as_text(data=refused.stderr))
    )
    runners = PushDefaultRunners(local_git=module.LocalGit, write=failure)

    status, logged = run_command_in_process(
        module=module, cwd=project, runners=runners, monkeypatch=monkeypatch, caplog=caplog
    )

    reason = git_error_core(stderr=refused.stderr)
    assert status == EXIT_ERROR, f"main returned {status}; logged {logged!r}"
    assert runners.answered == [PUSH_DEFAULT_WRITE], f"the push.default calls answered: {runners.answered}"
    assert PUSH_DEFAULT_WRITE_STEP in logged, f"{logged!r} does not name {PUSH_DEFAULT_WRITE_STEP!r}"
    assert reason in folded(text=logged), f"{logged!r} does not name {reason!r}"


#: A read-back that is not `nothing`, and the texts its standard-error line names: another value, and git's answer
#: for a key no file sets (exit 1, no output).
READ_BACK_ROWS: Tuple[Tuple[FakeAnswer, Tuple[str, ...], str], ...] = (
    (
        FakeAnswer(
            returncode=GIT_SUCCESS,
            output=f"{OTHER_PUSH_DEFAULT}{LINE_FEED}".encode(encoding=TEXT_ENCODING),
            errors=NO_OUTPUT,
        ),
        (PUSH_DEFAULT_KEY, OTHER_PUSH_DEFAULT),
        "another-value",
    ),
    (FakeAnswer(returncode=GIT_KEY_ABSENT, output=b"", errors=NO_OUTPUT), (PUSH_DEFAULT_KEY,), "exits-non-zero"),
)


@pytest.mark.usefixtures("capsys")
@pytest.mark.parametrize(
    argnames=("answer", "named"),
    argvalues=[(answer, named) for answer, named, _ in READ_BACK_ROWS],
    ids=[label for _, _, label in READ_BACK_ROWS],
)
def test_a_wrong_push_default_read_back_fails_the_no_commit_setup(
    answer: FakeAnswer,
    named: Tuple[str, ...],
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """#176 AC-3: the command line with `--hook-source`, run in process by `main` with a `PushDefaultGit` whose read
    `git config --local --get push.default` prints `matching`, or exits 1 with no output, exits 1, and its
    standard-error line names `push.default` and the value read."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_MAIN, NAME_LOCAL_GIT, *NO_COMMIT_NAMES))
    project = world.no_commit_project()
    runners = PushDefaultRunners(local_git=module.LocalGit, read=answer)

    status, logged = run_command_in_process(
        module=module, cwd=project, runners=runners, monkeypatch=monkeypatch, caplog=caplog
    )

    missing = [text for text in named if text not in logged]
    assert status == EXIT_ERROR, f"main returned {status}; logged {logged!r}"
    assert runners.answered == [PUSH_DEFAULT_READ], f"the push.default calls answered: {runners.answered}"
    assert not missing, f"{logged!r} does not name {missing}"


def test_a_committed_setup_leaves_push_default_unset(world: World) -> None:
    """#176 UB-1: in a committed install, the command line exits 0 with the local `.githooks` set, and no scope then
    sets `push.default`."""
    require_script()
    project = world.project()

    completed = run_script(script=SCRIPT, cwd=project)

    assert completed.returncode == EXIT_OK, described(completed=completed)
    assert world.listing(cwd=project) == [LOCAL_ENTRY], described(completed=completed)
    assert world.push_default(cwd=project) == [], described(completed=completed)


@pytest.mark.parametrize(argnames="install", argvalues=(INSTALL_COMMITTED, INSTALL_NO_COMMIT))
def test_session_start_leaves_push_default_unset(install: str, world: World) -> None:
    """#176 UB-1, DL-005: `--session-start` repairs a value that does not resolve, a global value in a committed
    install, a local `.husky/_` over the framework hooks in a no-commit install that was never set up; it exits 0 with
    its one repaired line, and no scope then sets `push.default`."""
    require_script()
    if install == INSTALL_NO_COMMIT:
        project = world.no_commit_project()
        place_framework_hooks(hooks=world.framework_hooks(cwd=project))
        world.set_local(project=project, value=HUSKY_VALUE)
    else:
        project = world.project()
        world.set_scopes(global_values=(GLOBAL_VALUE,))

    gated = run_script(script=SCRIPT, cwd=project, session_start=True)

    lines = printed_lines(text=gated.stdout)
    assert gated.returncode == EXIT_OK, described(completed=gated)
    assert len(lines) == 1 and lines[0].startswith(SESSION_SET_PREFIX), described(completed=gated)
    assert world.push_default(cwd=project) == [], described(completed=gated)


# --- #229 AC-4.1, AC-4.2 and P1: the guarded config write (design C3) ------------------------------------------------


def backup_copies(*, common: Path) -> List[Path]:
    """The copies of `<common>/config` that writes left in `common` (design § Data "The copy"), sorted."""
    return sorted(common.glob(pattern=BACKUP_GLOB))


def plant_lock(*, common: Path) -> None:
    """`<common>/config.lock` present: git refuses every config write (git `lockfile.h`), and a restore cannot take
    the lock (design C3 `_restore` step 1)."""
    write_bytes(path=common / LOCK_FILE_NAME, data=b"")


def write_step(*, arguments: Sequence[str]) -> str:
    """The step a write is named by: `git` and its arguments, as `PUSH_DEFAULT_WRITE_STEP` is built."""
    return " ".join((GIT_PROGRAM, *arguments))


def names_paths(*, text: str, template: str, paths: Mapping[str, Path]) -> bool:
    """Whether `text` holds `template` with each of its fields filled by a spelling of its path (`path_forms`)."""
    fields = list(paths)
    spellings = itertools.product(*(path_forms(path=paths[field]) for field in fields))
    return any(template.format(**dict(zip(fields, chosen))) in text for chosen in spellings)


def value_name(*, line: bytes) -> Optional[str]:
    """The name of a `name = value` line of a config file, in lower case as git lists it; None for any other line."""
    matched = VALUE_LINE.match(string=line)
    return None if matched is None else matched.group(1).decode(encoding=TEXT_ENCODING).lower()


def changed_line(*, line: bytes) -> bytes:
    """A `name = value` line with `CHANGED_SUFFIX` added to its value, its line end kept."""
    body = line.rstrip(LINE_ENDS)
    return body + CHANGED_SUFFIX + line[len(body) :]


class Damage:
    """What a `DamagingGit` does around the one write it damages (design § Testing Strategy AC-4.2, P1): this base
    does nothing before the write, keeps the bytes git wrote, and does nothing after them; each subclass changes one
    of the three."""

    def before_write(self, *, common: Path) -> None:
        """Called with the common directory right before the write runs."""

    def damaged(self, *, data: bytes) -> bytes:
        """The bytes the config file holds after the write, given the bytes git wrote."""
        return data

    def after_write(self, *, common: Path) -> None:
        """Called with the common directory once the config file holds the damaged bytes."""


@dataclass(frozen=True)
class TruncationDamage(Damage):
    """The config file truncated: `dropped` bytes taken from its end, modulo its length plus one, so a drawn `dropped`
    reaches every offset; where `dropped` is None, its second half, as ccet's `_truncating_writer` truncates."""

    dropped: Optional[int] = None

    def damaged(self, *, data: bytes) -> bytes:
        kept = len(data) // 2 if self.dropped is None else len(data) - self.dropped % (len(data) + 1)
        return data[:kept]


@dataclass(frozen=True)
class LineRemovalDamage(Damage):
    """One line of the config file removed: line `index`, modulo the number of lines."""

    index: int = 0

    def damaged(self, *, data: bytes) -> bytes:
        lines = data.splitlines(keepends=True)
        if lines:
            del lines[self.index % len(lines)]
        return b"".join(lines)


@dataclass(frozen=True)
class ValueChangeDamage(Damage):
    """One value of the config file changed: `CHANGED_SUFFIX` added to the value of `name = value` line `index`,
    modulo the number of such lines, counting only those named `name` where it is given."""

    index: int = 0
    name: Optional[str] = None

    def damaged(self, *, data: bytes) -> bytes:
        lines = data.splitlines(keepends=True)
        names = [value_name(line=line) for line in lines]
        chosen = [place for place, name in enumerate(names) if name is not None and self.name in (None, name)]
        if chosen:
            place = chosen[self.index % len(chosen)]
            lines[place] = changed_line(line=lines[place])
        return b"".join(lines)


@dataclass(frozen=True)
class SectionRemovalDamage(Damage):
    """One section of the config file removed: the line `header` and every line after it up to the next section's
    header."""

    header: str = REMOTE_HEADER

    def damaged(self, *, data: bytes) -> bytes:
        header = self.header.encode(encoding=TEXT_ENCODING)
        kept: List[bytes] = []
        inside = False
        for line in data.splitlines(keepends=True):
            stripped = line.strip()
            if stripped.startswith(SECTION_START):
                inside = stripped == header
            if not inside:
                kept.append(line)
        return b"".join(kept)


@dataclass(frozen=True)
class UnparseableLineDamage(Damage):
    """A line git cannot parse appended to the config file, on a line of its own: `header`, a section header with no
    closing `]`, so git refuses to read the file after the write (git `config.c`, "bad config line")."""

    header: str = UNCLOSED_REMOTE_HEADER

    def damaged(self, *, data: bytes) -> bytes:
        line_feed = LINE_FEED.encode(encoding=TEXT_ENCODING)
        separator = line_feed if data and not data.endswith(line_feed) else b""
        return data + separator + self.header.encode(encoding=TEXT_ENCODING) + line_feed


@dataclass(frozen=True)
class PlantedLockDamage(Damage):
    """`<common>/config.lock` planted right before the write, so git refuses the write and changes nothing (design
    § Error handling, "Refused write")."""

    def before_write(self, *, common: Path) -> None:
        plant_lock(common=common)


@dataclass(frozen=True)
class LockedRestoreDamage(Damage):
    """`inner`'s damage, then `<common>/config.lock` planted, so the restore cannot take the lock (design C3
    `_restore` step 1)."""

    inner: Damage

    def damaged(self, *, data: bytes) -> bytes:
        return self.inner.damaged(data=data)

    def after_write(self, *, common: Path) -> None:
        plant_lock(common=common)


def is_config_write(*, arguments: Sequence[str]) -> bool:
    """Whether `arguments` is a `git config` call naming one of `WRITTEN_KEYS` and no read option (`--get`,
    `--get-all`): a write of `<common>/config`, told from a read as `AnsweringGit` tells them."""
    names_a_key = any(key in arguments for key in WRITTEN_KEYS)
    reads = any(argument.startswith(GET_PREFIX) for argument in arguments)
    return bool(arguments) and arguments[0] == CONFIG and names_a_key and not reads


class ConfigWriteGit:
    """A `GitRunner` (#229 design C3): every call goes to `local`, the module's `LocalGit`; `written` collects the
    arguments of each config write (`is_config_write`), in order, and `write` passes the write on."""

    def __init__(self, *, local: Any, common: Path) -> None:
        self.local = local
        self.common = common
        self.config = common / CONFIG_FILE_NAME
        self.written: List[Tuple[str, ...]] = []

    def run(self, *, step: str, arguments: Sequence[str]) -> Any:
        if not is_config_write(arguments=arguments):
            return self.local.run(step=step, arguments=arguments)
        self.written.append(tuple(arguments))
        return self.write(step=step, arguments=arguments)

    def write(self, *, step: str, arguments: Sequence[str]) -> Any:
        """One config write, passed on to `local`."""
        return self.local.run(step=step, arguments=arguments)

    def written_keys(self) -> List[str]:
        """The key each write set, in order."""
        return [key for arguments in self.written for key in WRITTEN_KEYS if key in arguments]


class CopyCheckingGit(ConfigWriteGit):
    """AC-4.1's runner: at each config write, before passing it on, `copied` records whether a
    `config.framework-backup-*` in the common directory holds the config file's bytes."""

    def __init__(self, *, local: Any, common: Path) -> None:
        super().__init__(local=local, common=common)
        self.copied: List[bool] = []

    def write(self, *, step: str, arguments: Sequence[str]) -> Any:
        data = self.config.read_bytes()
        self.copied.append(any(copy.read_bytes() == data for copy in backup_copies(common=self.common)))
        return super().write(step=step, arguments=arguments)


class DamagingGit(ConfigWriteGit):
    """AC-4.2's runner, after ccet's `_truncating_writer`: around the first config write that names `key`, it keeps
    its arguments as `arguments` and the config file's bytes as `before`, lets `damage` act before the write, passes
    the write on and keeps git's answer as `answer`. Where git exited 0, it keeps the bytes git wrote as `wrote`, puts
    `damage`'s bytes in the config file, kept as `after`, and lets `damage` act after them; it then keeps git's answer
    to the first `git config --local --list -z` after that write as `listed_after`. Every other write is passed on
    untouched."""

    def __init__(self, *, local: Any, common: Path, key: str, damage: Damage) -> None:
        super().__init__(local=local, common=common)
        self.key = key
        self.damage = damage
        self.arguments: Optional[Tuple[str, ...]] = None
        self.answer: Any = None
        self.before = b""
        self.wrote = b""
        self.after = b""
        self.listed_after: Any = None

    def run(self, *, step: str, arguments: Sequence[str]) -> Any:
        answer = super().run(step=step, arguments=arguments)
        if self.listed_after is None and self.damaged_write_ran() and tuple(arguments) == LIST_LOCAL:
            self.listed_after = answer
        return answer

    def damaged_write_ran(self) -> bool:
        """Whether the write this runner damages ran and git exited 0, so the config file holds `damage`'s bytes."""
        return self.answer is not None and self.answer.returncode == GIT_SUCCESS

    def write(self, *, step: str, arguments: Sequence[str]) -> Any:
        if self.arguments is not None or self.key not in arguments:
            return super().write(step=step, arguments=arguments)
        self.arguments = tuple(arguments)
        self.before = self.config.read_bytes()
        self.damage.before_write(common=self.common)
        self.answer = super().write(step=step, arguments=arguments)
        if self.answer.returncode == GIT_SUCCESS:
            self.wrote = self.config.read_bytes()
            self.after = self.damage.damaged(data=self.wrote)
            self.config.write_bytes(data=self.after)
            self.damage.after_write(common=self.common)
        return self.answer

    def write_step(self) -> str:
        """The step the damaged write is named by, asserting that the write ran."""
        assert self.arguments is not None, f"no config write of {self.key} ran"
        return write_step(arguments=self.arguments)


class OneRunner:
    """What a row puts in place of the module's `LocalGit` class, as `PushDefaultRunners` is: called as
    `LocalGit(root=<dir>)` is, it gives the one `runner`, whose own `LocalGit` runs from the work tree's top, the
    directory the command line runs from in these rows and so every `root` it gives."""

    def __init__(self, *, runner: Any) -> None:
        self.runner = runner

    def __call__(self, *, root: Path) -> Any:
        return self.runner


@dataclass(frozen=True)
class FormCase:
    """One form of the setup step in one install mode, and the keys its run writes, in order: the no-commit command
    line and `enable` write `core.hooksPath`, `push.default`, then the record; `session_start` and a committed install
    leave `push.default` (#176 UB-1) and write `core.hooksPath`, then the record (#229 design C4), `session_start`
    only where it selects again, as it does in `guarded_project`'s work tree, which records no command for it."""

    form: str
    no_commit_install: bool
    keys: Tuple[str, ...]

    def label(self) -> str:
        return f"{self.form}-{INSTALL_NO_COMMIT if self.no_commit_install else INSTALL_COMMITTED}"


@dataclass(frozen=True)
class FormOutcome:
    """What one form gave: its exit status (`enable`'s is 0 where it returned and 1 where it raised), the text it
    reported in (the lines the command line logged at ERROR, what `session_start` printed, the message of the error
    `enable` raised), and the error `enable` raised."""

    status: int
    text: str
    error: Optional[BaseException]


KEYS_WITHOUT_PUSH_DEFAULT = (HOOKS_PATH_KEY, COMMAND_RECORD_KEY)
KEYS_WITH_PUSH_DEFAULT = (HOOKS_PATH_KEY, PUSH_DEFAULT_KEY, COMMAND_RECORD_KEY)
COMMAND_LINE_COMMITTED = FormCase(form=FORM_COMMAND_LINE, no_commit_install=False, keys=KEYS_WITHOUT_PUSH_DEFAULT)
COMMAND_LINE_NO_COMMIT = FormCase(form=FORM_COMMAND_LINE, no_commit_install=True, keys=KEYS_WITH_PUSH_DEFAULT)
ENABLE_COMMITTED = FormCase(form=FORM_ENABLE, no_commit_install=False, keys=KEYS_WITHOUT_PUSH_DEFAULT)
FORM_CASES: Tuple[FormCase, ...] = (
    COMMAND_LINE_COMMITTED,
    COMMAND_LINE_NO_COMMIT,
    ENABLE_COMMITTED,
    FormCase(form=FORM_ENABLE, no_commit_install=True, keys=KEYS_WITH_PUSH_DEFAULT),
    FormCase(form=FORM_SESSION_START, no_commit_install=False, keys=KEYS_WITHOUT_PUSH_DEFAULT),
    FormCase(form=FORM_SESSION_START, no_commit_install=True, keys=KEYS_WITHOUT_PUSH_DEFAULT),
)
FORM_CASE_IDS = [case.label() for case in FORM_CASES]
#: The forms #229 design § Testing Strategy AC-1.1 and P2 run: the committed and the no-commit command line, and
#: `enable` as the installer calls it.
RECORDING_FORMS: Tuple[FormCase, ...] = (COMMAND_LINE_COMMITTED, COMMAND_LINE_NO_COMMIT, ENABLE_COMMITTED)
RECORDING_FORM_IDS = [case.label() for case in RECORDING_FORMS]
#: Each write of each form case: the form case and the key of the write a row damages.
WRITE_CASES: Tuple[Tuple[FormCase, str], ...] = tuple((case, key) for case in FORM_CASES for key in case.keys)
WRITE_CASE_IDS = [f"{case.label()}-{key}" for case, key in WRITE_CASES]


def guarded_project(*, world: World, case: FormCase) -> Path:
    """A work tree of `case`'s install mode whose config holds a `[remote "origin"]` section and no scope sets
    `core.hooksPath`, so each form writes: a committed one with the tracked hooks, or a no-commit one, whose framework
    hooks are in place where the form is `session_start` (its repair needs them, #179 AC-5.3). Each form selects on
    this host's PATH, so `host_command()` is asserted first; the work tree records it, but for `session_start`, which
    then selects again and writes the record too (#229 design C4)."""
    session = case.form == FORM_SESSION_START
    host_command()
    if case.no_commit_install:
        project = world.no_commit_project(record=not session)
    else:
        project = world.project(record=not session)
    world.git(cwd=project, args=[*REMOTE_ADD, REMOTE_URL])
    if case.no_commit_install and session:
        place_framework_hooks(hooks=world.framework_hooks(cwd=project))
    return project


def enable_outcome(
    *, module: ModuleType, project: Path, no_commit_install: bool, runner: Any, source: Path = HOOK_SOURCE
) -> FormOutcome:
    """`enable` in the work tree whose top is `project`, as the installer calls it, with the hook source `source` in a
    no-commit install, every git call through `runner`."""
    try:
        if no_commit_install:
            module.enable(root=project, git=runner, hook_source=source)
        else:
            module.enable(root=project, git=runner)
    except module.SetupHooksError as error:
        return FormOutcome(status=EXIT_ERROR, text=error.message, error=error)
    return FormOutcome(status=EXIT_OK, text=NO_OUTPUT, error=None)


def command_line_outcome(
    *,
    module: ModuleType,
    project: Path,
    no_commit_install: bool,
    runner: Any,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
    source: Path = HOOK_SOURCE,
) -> FormOutcome:
    """The command line, `main` run in process from `project` with `OneRunner(runner=runner)` in place of the
    module's `LocalGit`, given `--hook-source <source>` in a no-commit install, as `run_command_in_process` runs it:
    its exit status and the lines it logged at ERROR, which the command line writes on standard error."""
    monkeypatch.setattr(target=module, name=NAME_LOCAL_GIT, value=OneRunner(runner=runner))
    monkeypatch.chdir(path=project)
    caplog.set_level(level=logging.ERROR)
    status = module.main(argv=[OPTION_HOOK_SOURCE, str(source)] if no_commit_install else [])
    capsys.readouterr()
    logged = LINE_FEED.join(record.getMessage() for record in caplog.records if record.levelno >= logging.ERROR)
    return FormOutcome(status=status, text=logged, error=None)


def run_form(
    *,
    case: FormCase,
    module: ModuleType,
    project: Path,
    runner: Any,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> FormOutcome:
    """`case`'s form in process from the work tree's top `project`, every git call through `runner`: the command line
    (`command_line_outcome`), `enable` (`enable_outcome`), or `session_start`, with what it printed."""
    if case.form == FORM_COMMAND_LINE:
        return command_line_outcome(
            module=module,
            project=project,
            no_commit_install=case.no_commit_install,
            runner=runner,
            monkeypatch=monkeypatch,
            caplog=caplog,
            capsys=capsys,
        )
    if case.form == FORM_SESSION_START:
        status = module.session_start(cwd=project, git=runner)
        return FormOutcome(status=status, text=capsys.readouterr().out, error=None)
    return enable_outcome(module=module, project=project, no_commit_install=case.no_commit_install, runner=runner)


def assert_failed_as_reported(*, outcome: FormOutcome, case: FormCase, key: str, module: ModuleType) -> None:
    """A failure of the write of `key` as `case`'s form reports it (requirements AC-4.2): the command line exits 1,
    `enable` raises `GitWriteError`, and `session_start` exits 1 with its failure line last: alone after the
    `core.hooksPath` write, and after the repaired line after the record write (#229 design C4, at most two lines)."""
    assert outcome.status == EXIT_ERROR, f"{case.label()} exited {outcome.status}, not {EXIT_ERROR}: {outcome.text!r}"
    if case.form == FORM_ENABLE:
        assert isinstance(outcome.error, module.GitWriteError), f"enable raised {outcome.error!r}"
    if case.form == FORM_SESSION_START:
        lines = printed_lines(text=outcome.text)
        expected = [SESSION_SET_PREFIX, SESSION_FAILED] if key == COMMAND_RECORD_KEY else [SESSION_FAILED]
        assert len(lines) == len(expected), outcome.text
        assert all(line.startswith(prefix) for line, prefix in zip(lines, expected)), outcome.text


def assert_kept_copy(*, error: Optional[BaseException], restored: bool, copy: Path) -> None:
    """`GitWriteError`'s fields after a damaging write (design C3 step 6): `restored` as given, and `copy` naming the
    copy that was kept."""
    held = getattr(error, ATTRIBUTE_COPY, None)
    assert getattr(error, ATTRIBUTE_RESTORED, None) is restored, f"{error!r} does not carry restored={restored}"
    assert held is not None and Path(held).resolve() == copy.resolve(), f"{error!r} carries the copy {held!r}"


@pytest.mark.parametrize(argnames="case", argvalues=FORM_CASES, ids=FORM_CASE_IDS)
def test_each_write_copies_the_config_file_first(
    case: FormCase,
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-4.1, design C3 step 1: in each form, the command line through `main`, `enable` as the installer calls it,
    and `session_start`, in either install mode, a `CopyCheckingGit` finds, at each `core.hooksPath`, `push.default`
    and record write (`--replace-all framework.gitHookCommand`, #229 design C2), a `config.framework-backup-*` in the
    common directory holding the config file's bytes; the form succeeds and writes the keys of its mode, in order."""
    module = load_script(monkeypatch=monkeypatch, names=FORM_NAMES)
    require_keyword(function=module.enable, keyword=KEYWORD_HOOK_SOURCE)
    project = guarded_project(world=world, case=case)
    runner = CopyCheckingGit(local=module.LocalGit(root=project), common=world.common(cwd=project))

    outcome = run_form(
        case=case, module=module, project=project, runner=runner, monkeypatch=monkeypatch, caplog=caplog, capsys=capsys
    )

    assert outcome.status == EXIT_OK, outcome.text
    assert runner.written_keys() == list(case.keys), f"the writes: {runner.written}"
    assert runner.copied == [True] * len(case.keys), (
        f"a write found no copy holding the config's bytes: {runner.copied}"
    )


@pytest.mark.parametrize(argnames="case", argvalues=FORM_CASES, ids=FORM_CASE_IDS)
def test_an_undamaged_write_leaves_no_copy(
    case: FormCase,
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Design C3 step 5, § Data "The copy": where no write is damaging, each form succeeds, writes the keys of its
    mode, and leaves no `config.framework-backup-*` in the common directory."""
    module = load_script(monkeypatch=monkeypatch, names=FORM_NAMES)
    require_keyword(function=module.enable, keyword=KEYWORD_HOOK_SOURCE)
    project = guarded_project(world=world, case=case)
    common = world.common(cwd=project)
    runner = ConfigWriteGit(local=module.LocalGit(root=project), common=common)

    outcome = run_form(
        case=case, module=module, project=project, runner=runner, monkeypatch=monkeypatch, caplog=caplog, capsys=capsys
    )

    assert outcome.status == EXIT_OK, outcome.text
    assert runner.written_keys() == list(case.keys), f"the writes: {runner.written}"
    assert backup_copies(common=common) == [], f"an undamaged write left a copy; {outcome.text}"


@dataclass(frozen=True)
class DamageRow:
    """A damage of AC-4.2's row and what its failure names (design § Error handling): each of `named`, and one of
    `one_of` where that holds any; where `unreadable`, git's error of the listing after the write, whole
    (`assert_gives_gits_error`)."""

    damage: Damage
    named: Tuple[str, ...]
    one_of: Tuple[str, ...] = ()
    unreadable: bool = False


def braces_doubled(*, text: str) -> str:
    """`text` with each brace doubled, so a `str.format` template holds it as it is."""
    return text.replace("{", "{{").replace("}", "}}")


def assert_gives_gits_error(*, text: str, listed: Any, config: Path, copy: Path) -> None:
    """AC-4.2's git's-error half (design § Error handling): the first `git config --local --list -z` after the damaged
    write, `listed`, exited non-zero with an error, and the failure text holds the whole damage `git cannot read
    <config> after it: <that error>`, then at once the restore of the config file from `copy`."""
    assert listed is not None, "no git config --local --list -z ran after the damaged write"
    assert listed.returncode != GIT_SUCCESS and listed.errors, f"git read the damaged config file: {listed}"
    template = f"{UNREADABLE_BEFORE_ERROR}{braces_doubled(text=listed.errors)}{RESTORED}"
    assert names_paths(text=text, template=template, paths={FIELD_CONFIG: config, FIELD_COPY: copy}), (
        f"{text!r} does not give git's error {listed.errors!r} after the config file's name"
    )


DAMAGE_ROWS: Tuple[Tuple[DamageRow, str], ...] = (
    (DamageRow(damage=TruncationDamage(), named=(), one_of=(DAMAGE_UNREADABLE, DAMAGE_PRIOR)), "truncated-to-half"),
    (
        DamageRow(
            damage=SectionRemovalDamage(header=REMOTE_HEADER),
            named=(DAMAGE_PRIOR, MASKED_URL_KEY, MASKED_FETCH_KEY, DAMAGE_MISSING),
        ),
        "remote-section-removed",
    ),
    (
        DamageRow(
            damage=ValueChangeDamage(name=REMOTE_URL_NAME), named=(DAMAGE_PRIOR, MASKED_URL_KEY, DAMAGE_OTHER_VALUE)
        ),
        "remote-url-changed",
    ),
    (DamageRow(damage=UnparseableLineDamage(), named=(), unreadable=True), "unparseable-line-appended"),
)


@pytest.mark.parametrize(
    argnames="row", argvalues=[row for row, _ in DAMAGE_ROWS], ids=[label for _, label in DAMAGE_ROWS]
)
@pytest.mark.parametrize(argnames=("case", "key"), argvalues=WRITE_CASES, ids=WRITE_CASE_IDS)
def test_a_damaging_write_is_restored_and_fails(
    case: FormCase,
    key: str,
    row: DamageRow,
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-4.2, design C3 steps 4 and 6: in each form and install mode, a `DamagingGit` damages the config file right
    after the `core.hooksPath`, `push.default` or record write (#229 design C2 `write_record`) exits 0 (truncated to
    half, the `[remote "origin"]` section removed, the remote's URL changed, or a section header with no closing `]`
    appended). The form fails as it reports a failure; the config file holds the bytes it held before the write, and
    where `os.name != "nt"` its mode `0o640`; one `config.framework-backup-*` is kept, holding those bytes; the
    failure names the write, the damage (the keys `remote.*.url` and `remote.*.fetch` with their subsection masked;
    for the appended header, the config file and git's error of the listing after the write, which exited non-zero),
    and that it restored the config file from that copy, and never the remote's URL or an unmasked key. `enable`'s
    `GitWriteError` has `restored` true and that `copy`."""
    module = load_script(monkeypatch=monkeypatch, names=FORM_NAMES)
    require_keyword(function=module.enable, keyword=KEYWORD_HOOK_SOURCE)
    project = guarded_project(world=world, case=case)
    common = world.common(cwd=project)
    config = common / CONFIG_FILE_NAME
    if not ON_WINDOWS:
        config.chmod(mode=CONFIG_MODE)
    runner = DamagingGit(local=module.LocalGit(root=project), common=common, key=key, damage=row.damage)

    outcome = run_form(
        case=case, module=module, project=project, runner=runner, monkeypatch=monkeypatch, caplog=caplog, capsys=capsys
    )

    text = outcome.text
    step = runner.write_step()
    copies = backup_copies(common=common)
    assert runner.answer.returncode == GIT_SUCCESS, f"git refused {step}: {runner.answer}"
    assert runner.after != runner.wrote, f"{row.damage} left the config file as git wrote it"
    assert_failed_as_reported(outcome=outcome, case=case, key=key, module=module)
    assert config.read_bytes() == runner.before, f"the config file was not restored after {step}; {text}"
    assert len(copies) == 1 and copies[0].read_bytes() == runner.before, f"the copies {copies}; {text}"
    assert step in text, text
    assert names_paths(text=text, template=RESTORED, paths={FIELD_CONFIG: config, FIELD_COPY: copies[0]}), text
    missing = [named for named in row.named if named not in text]
    assert not missing and (not row.one_of or any(phrase in text for phrase in row.one_of)), f"{missing}; {text}"
    if row.unreadable:
        assert_gives_gits_error(text=text, listed=runner.listed_after, config=config, copy=copies[0])
    assert not [secret for secret in NEVER_NAMED if secret in text], text
    if case.form == FORM_ENABLE:
        assert_kept_copy(error=outcome.error, restored=True, copy=copies[0])
    if not ON_WINDOWS:
        assert stat.S_IMODE(config.stat().st_mode) == CONFIG_MODE, f"{config}: mode {config.stat().st_mode:o}"


@pytest.mark.parametrize(argnames=("case", "key"), argvalues=WRITE_CASES, ids=WRITE_CASE_IDS)
def test_a_planted_config_lock_fails_the_write_with_gits_error(
    case: FormCase,
    key: str,
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-4.2's refused write (design C3 step 3, § Error handling "Refused write"): in each form and install mode, a
    `DamagingGit` plants `<common>/config.lock` right before the `core.hooksPath`, `push.default` or record write, which
    git refuses. The form fails as it reports a failure, naming the write and git's error; the config file keeps its
    bytes, no `config.framework-backup-*` remains, and nothing was restored (`enable`'s `GitWriteError` has no true
    `restored` and no `copy`)."""
    module = load_script(monkeypatch=monkeypatch, names=FORM_NAMES)
    require_keyword(function=module.enable, keyword=KEYWORD_HOOK_SOURCE)
    project = guarded_project(world=world, case=case)
    common = world.common(cwd=project)
    runner = DamagingGit(local=module.LocalGit(root=project), common=common, key=key, damage=PlantedLockDamage())

    outcome = run_form(
        case=case, module=module, project=project, runner=runner, monkeypatch=monkeypatch, caplog=caplog, capsys=capsys
    )

    text = outcome.text
    step = runner.write_step()
    assert runner.answer.returncode != GIT_SUCCESS and runner.answer.errors, f"git wrote past config.lock: {step}"
    assert_failed_as_reported(outcome=outcome, case=case, key=key, module=module)
    assert step in text and runner.answer.errors in text, f"{text!r} names not {step!r} and {runner.answer.errors!r}"
    assert (common / CONFIG_FILE_NAME).read_bytes() == runner.before
    assert backup_copies(common=common) == [], f"a refused write left a copy; {text}"
    assert getattr(outcome.error, ATTRIBUTE_RESTORED, False) is False, f"{outcome.error!r} says it restored"
    assert getattr(outcome.error, ATTRIBUTE_COPY, None) is None, f"{outcome.error!r} names a copy"


RESTORE_LOCKED = "config-lock-held"
RESTORE_RENAME_REFUSED = "rename-refused"


def refused_rename(**arguments: object) -> None:
    """In place of the module's `_replace`: the rename of the restore's lock over the config file is refused."""
    raise OSError(RENAME_REFUSED_TEXT)


@pytest.mark.parametrize(argnames="failure", argvalues=(RESTORE_LOCKED, RESTORE_RENAME_REFUSED))
def test_a_failed_restore_names_the_copy(failure: str, world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-4.2, design C3 step 6 and `_restore` steps 1 and 4: `enable` in a committed install, with a `DamagingGit`
    that truncates the config file after the `core.hooksPath` write and then plants `config.lock`, which the restore
    cannot take, or leaves the lock free while the module's `_replace` refuses the rename. `enable` raises
    `GitWriteError` with `restored` false; its message names the write, the failed restore of the config file and
    the copy, which is kept, is its `copy`, and holds the bytes from before the write; the config file keeps the
    damaged bytes. The planted lock still exists afterwards; after the refused rename no `config.lock` remains and the
    message gives the reason."""
    module = load_script(monkeypatch=monkeypatch, names=(*FORM_NAMES, NAME_REPLACE))
    case = ENABLE_COMMITTED
    project = guarded_project(world=world, case=case)
    common = world.common(cwd=project)
    config = common / CONFIG_FILE_NAME
    lock = common / LOCK_FILE_NAME
    locked = failure == RESTORE_LOCKED
    damage: Damage = LockedRestoreDamage(inner=TruncationDamage()) if locked else TruncationDamage()
    if not locked:
        monkeypatch.setattr(target=module, name=NAME_REPLACE, value=refused_rename)
    runner = DamagingGit(local=module.LocalGit(root=project), common=common, key=HOOKS_PATH_KEY, damage=damage)

    outcome = enable_outcome(module=module, project=project, no_commit_install=False, runner=runner)

    text = outcome.text
    step = runner.write_step()
    copies = backup_copies(common=common)
    assert runner.answer.returncode == GIT_SUCCESS, f"git refused {step}: {runner.answer}"
    assert_failed_as_reported(outcome=outcome, case=case, key=HOOKS_PATH_KEY, module=module)
    assert len(copies) == 1 and copies[0].read_bytes() == runner.before, f"the copies {copies}; {text}"
    assert_kept_copy(error=outcome.error, restored=False, copy=copies[0])
    assert step in text and names_paths(text=text, template=COPY_IS, paths={FIELD_COPY: copies[0]}), text
    assert names_paths(text=text, template=RESTORE_FAILED, paths={FIELD_CONFIG: config}), text
    assert config.read_bytes() == runner.after, "the failed restore changed the config file"
    if locked:
        assert lock.is_file() and LOCK_FILE_NAME in text, f"the planted lock is gone, or unnamed; {text}"
    else:
        assert not lock.exists() and RENAME_REFUSED_TEXT in text, f"a lock remains, or the reason is unnamed; {text}"


# --- #229 AC-4.1, AC-4.2: the guarded write's failures before the write and in the restore (design C3) -------------

#: The messages of design § Error handling, whole.
NOT_COPIED_MESSAGE = "{config} cannot be copied aside: {reason}"
LIST_FAILED_MESSAGE = "{listing} failed before {step}: {reason}"
WRITE_FAILED_MESSAGE = "{step} failed: {reason}"
RESTORE_FAILED_MESSAGE = "{step} failed: {damage}; the restore of {config} failed: {reason}; the copy is {copy}"
#: The reason of a failed git call where git printed no error (design C3 steps 2 and 3).
EXIT_STATUS_REASON = "exit status {status}"
#: `_written_key`'s refusal of a write whose arguments name no key (design C3).
NO_KEY_MESSAGE = "{step} names no key"
#: Several keys of one damage are joined so (design § Error handling).
KEYS_SEPARATOR = ", "
#: The damage of the `[remote "origin"]` section removed: both its keys missing, masked and sorted.
REMOTE_SECTION_MISSING = f"{DAMAGE_PRIOR}{KEYS_SEPARATOR.join((MASKED_FETCH_KEY, MASKED_URL_KEY))}{DAMAGE_MISSING}"
LIST_STEP = write_step(arguments=LIST_LOCAL)
LOCAL_WRITE_STEP = write_step(arguments=LOCAL_WRITE)
#: git's exit after a `fatal:` error, and `git config`'s "the config file is invalid" (git-scm git-config, ret=3).
GIT_FATAL_STATUS = 128
GIT_CONFIG_INVALID_STATUS = 3
#: The module's names the rows' faults take the place of, and the `Path` methods they patch.
NAME_OS = "os"
NAME_TEMPFILE = "tempfile"
NAME_FILL = "_fill"
NAME_READ_BYTES = "read_bytes"
NAME_CHMOD = "chmod"
#: `os.open`'s default mode.
OPEN_DEFAULT_MODE = 0o777
#: The texts the rows' faults fail with, each the only argument of an `OSError`, whose `strerror` is then None, so the
#: module's reason (`_reason`) is the text itself.
CONFIG_UNREADABLE_TEXT = "simulated: the config file cannot be read"
MKSTEMP_REFUSED_TEXT = "simulated: no copy can be made beside the config file"
FILL_FAILED_TEXT = "simulated: the copy cannot be written"
LOCK_REFUSED_TEXT = "simulated: config.lock cannot be created"
COPY_UNREADABLE_TEXT = "simulated: the copy cannot be read"
LOCK_MODE_REFUSED_TEXT = "simulated: the mode of config.lock cannot be set"
LOCK_CLOSE_FAILED_TEXT = "simulated: config.lock's descriptor reports an error as it closes"
RUNNER_ERROR_TEXT = "simulated: git could not start"
#: Design C3 step 1's failures: the config file's bytes cannot be read, `tempfile.mkstemp` fails, the copy's fill fails
#: with an `OSError`, or it is interrupted by a `BaseException`.
COPY_CONFIG_UNREADABLE = "config-unreadable"
COPY_MKSTEMP_FAILS = "mkstemp-fails"
COPY_FILL_FAILS = "fill-fails"
COPY_FILL_INTERRUPTED = "fill-interrupted"
COPY_FAILURES = (COPY_CONFIG_UNREADABLE, COPY_MKSTEMP_FAILS, COPY_FILL_FAILS, COPY_FILL_INTERRUPTED)
#: Where a runner raises (design C3 `_answer`): at the listing before the write, at the write, or at the write with an
#: error that has no message.
RAISED_AT_LISTING = "at-the-listing"
RAISED_AT_WRITE = "at-the-write"
RAISED_UNNAMED = "at-the-write-with-no-message"
RUNNER_RAISES = (RAISED_AT_LISTING, RAISED_AT_WRITE, RAISED_UNNAMED)
#: Writes that hold the subcommand and options only (design C3 `_written_key`).
KEYLESS_WRITES: Tuple[Tuple[Tuple[str, ...], str], ...] = (
    ((CONFIG, LOCAL_OPTION), "subcommand-and-local"),
    ((CONFIG, LOCAL_OPTION, REPLACE_ALL_OPTION), "subcommand-local-and-replace-all"),
)
#: Design C3 `_restore`'s failures: taking `config.lock` fails with an `OSError` other than `FileExistsError`; the copy
#: cannot be read; making the lock `stat.S_IMODE(mode)` fails, alone or with the close of its descriptor failing too;
#: and the lock's fill interrupted by a `BaseException`.
RESTORE_LOCK_REFUSED = "lock-refused"
RESTORE_COPY_UNREADABLE = "copy-unreadable"
RESTORE_LOCK_MODE_REFUSED = "lock-mode-refused"
RESTORE_LOCK_CLOSE_FAILS = "lock-mode-refused-and-close-fails"
RESTORE_FILL_INTERRUPTED = "lock-fill-interrupted"
RESTORE_FAILURES = (
    RESTORE_LOCK_REFUSED,
    RESTORE_COPY_UNREADABLE,
    RESTORE_LOCK_MODE_REFUSED,
    RESTORE_LOCK_CLOSE_FAILS,
    RESTORE_FILL_INTERRUPTED,
)


class SimulatedInterrupt(BaseException):
    """What a row's fault interrupts with: a `BaseException` that is no `Exception`, as `KeyboardInterrupt` is, so no
    handler of `Exception` catches it."""


class RunnerFailure(Exception):
    """A runner's own error class, as `framework_installer`'s `InstallerError` is one: raised with no message, it is
    named by its class's name (design C3 `_answer`)."""


@dataclass(frozen=True)
class AnswerRow:
    """A fake answer to one git call, and the reason the failure it makes names (design § Error handling)."""

    answer: FakeAnswer
    reason: str


LISTING_REFUSALS: Tuple[Tuple[AnswerRow, str], ...] = (
    (
        AnswerRow(
            answer=FakeAnswer(returncode=GIT_FATAL_STATUS, output=b"", errors=GIT_ERROR_TEXT), reason=GIT_ERROR_TEXT
        ),
        "exit-128-with-an-error",
    ),
    (
        AnswerRow(
            answer=FakeAnswer(returncode=GIT_CONFIG_INVALID_STATUS, output=b"", errors=NO_OUTPUT),
            reason=EXIT_STATUS_REASON.format(status=GIT_CONFIG_INVALID_STATUS),
        ),
        "exit-3-with-no-error",
    ),
)


@dataclass(frozen=True)
class RefusedPaths:
    """The paths a patched `Path` method refuses, each with an `OSError` whose only argument is `text`: those in
    `directory` whose name matches `pattern` (`PurePath.match`)."""

    directory: Path
    pattern: str
    text: str

    def refuses(self, *, path: Path) -> bool:
        return path.parent == self.directory and path.match(path_pattern=self.pattern)


def refusing(*, method: Callable[..., Any], refused: RefusedPaths) -> Callable[..., Any]:
    """`method`, a method of `Path`, in a form that fails for each path `refused` refuses and is `method` for every
    other path."""

    def patched(self: Path, **arguments: Any) -> Any:
        if refused.refuses(path=self):
            raise OSError(refused.text)
        return method(self, **arguments)

    return patched


class RefusingTempfile:
    """In place of the module's `tempfile`: `mkstemp` fails with an `OSError` whose only argument is `text`, so no copy
    is made."""

    def __init__(self, *, text: str) -> None:
        self.text = text

    def mkstemp(self, **arguments: Any) -> Tuple[int, str]:
        raise OSError(self.text)


class FailingFill:
    """In place of the module's `_fill`: it closes the descriptor it is given, so no descriptor is left open, then
    raises `error`."""

    def __init__(self, *, error: BaseException) -> None:
        self.error = error

    def fill(self, *, descriptor: int, data: bytes) -> None:
        os.close(fd=descriptor)
        raise self.error


class LockFaultOs:
    """In place of the module's `os`: every attribute is the real `os`'s, but for the lock `lock` (design C3
    `_take_lock`, `_fill`, `_drop_lock`): `open` of it raises `refused` where that is given; a `write` to a descriptor
    `open` gave for it and that is still open raises `interrupt` where that is given; `close` of such a descriptor
    closes it, then, where `close_text` is given, fails with an `OSError` whose only argument is that text, so no
    descriptor is left open."""

    def __init__(
        self,
        *,
        lock: Path,
        refused: Optional[OSError] = None,
        interrupt: Optional[BaseException] = None,
        close_text: Optional[str] = None,
    ) -> None:
        self.lock = lock
        self.refused = refused
        self.interrupt = interrupt
        self.close_text = close_text
        self.open_descriptors: List[int] = []

    def __getattr__(self, name: str) -> Any:
        return getattr(os, name)

    def open(self, *, path: str, flags: int, mode: int = OPEN_DEFAULT_MODE) -> int:
        if Path(path) != self.lock:
            return os.open(path=path, flags=flags, mode=mode)
        if self.refused is not None:
            raise self.refused
        descriptor = os.open(path=path, flags=flags, mode=mode)
        self.open_descriptors.append(descriptor)
        return descriptor

    def write(self, fd: int, data: bytes) -> int:
        if fd in self.open_descriptors and self.interrupt is not None:
            raise self.interrupt
        return os.write(fd, data)

    def close(self, fd: int) -> None:
        os.close(fd=fd)
        if fd not in self.open_descriptors:
            return
        self.open_descriptors.remove(fd)
        if self.close_text is not None:
            raise OSError(self.close_text)


class ScriptedGit:
    """A `GitRunner` (#229 design C3, C4): every call goes to `local`, the module's `LocalGit`, but the first whose
    arguments are `at`, which raises `error` where that is given, else is answered with `answer`. `calls` collects the
    arguments of every call, in order."""

    def __init__(
        self,
        *,
        local: Any,
        at: Sequence[str],
        answer: Optional[FakeAnswer] = None,
        error: Optional[BaseException] = None,
    ) -> None:
        self.local = local
        self.at = tuple(at)
        self.answer = answer
        self.error = error
        self.scripted = False
        self.calls: List[Tuple[str, ...]] = []

    def run(self, *, step: str, arguments: Sequence[str]) -> Any:
        self.calls.append(tuple(arguments))
        if self.scripted or tuple(arguments) != self.at:
            return self.local.run(step=step, arguments=arguments)
        self.scripted = True
        if self.error is not None:
            raise self.error
        return self.answer


def write_config_raised(*, module: ModuleType, runner: Any, common: Path, arguments: Sequence[str]) -> Optional[Any]:
    """What `_write_config` raised for the write of `arguments` through `runner`: any exception, or the rows'
    `SimulatedInterrupt`, so a row judges every outcome by an assertion; None where it returned."""
    try:
        module._write_config(git=runner, common=common, arguments=arguments)
    except (Exception, SimulatedInterrupt) as error:
        return error
    return None


def assert_raised(*, raised: Optional[Any], kind: Any, message: str) -> None:
    """`raised` is an instance of `kind` itself, no subclass and no other class, and its message is `message`,
    whole."""
    assert raised is not None and type(raised) is kind, f"raised {raised!r}, not {kind.__name__}"
    assert raised.message == message, f"the message {raised.message!r}, not {message!r}"


def guarded_write_module(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The setup step, holding the guarded write and the names the rows' faults take the place of, with
    `_write_config`'s keyword `common` asserted (#229 design C3)."""
    module = load_script(monkeypatch=monkeypatch, names=(*GUARDED_WRITE_NAMES, NAME_OS, NAME_TEMPFILE, NAME_FILL))
    require_keyword(function=module._write_config, keyword=KEYWORD_COMMON, cited=CITED_229_C3)
    return module


def break_the_copy(
    *, failure: str, module: ModuleType, patch: pytest.MonkeyPatch, config: Path, interrupt: BaseException
) -> str:
    """Design C3 step 1's `failure` brought about until `patch` is undone, and the reason its message names: reading
    `config`'s bytes fails; the module's `tempfile.mkstemp` fails; or the module's `_fill` of the copy fails with an
    `OSError`, or raises `interrupt`, each after closing the copy's descriptor."""
    if failure == COPY_CONFIG_UNREADABLE:
        refused = RefusedPaths(directory=config.parent, pattern=config.name, text=CONFIG_UNREADABLE_TEXT)
        patch.setattr(target=Path, name=NAME_READ_BYTES, value=refusing(method=Path.read_bytes, refused=refused))
        return CONFIG_UNREADABLE_TEXT
    if failure == COPY_MKSTEMP_FAILS:
        patch.setattr(target=module, name=NAME_TEMPFILE, value=RefusingTempfile(text=MKSTEMP_REFUSED_TEXT))
        return MKSTEMP_REFUSED_TEXT
    error = OSError(FILL_FAILED_TEXT) if failure == COPY_FILL_FAILS else interrupt
    patch.setattr(target=module, name=NAME_FILL, value=FailingFill(error=error).fill)
    return FILL_FAILED_TEXT


def break_the_restore(
    *, failure: str, module: ModuleType, patch: pytest.MonkeyPatch, common: Path, interrupt: BaseException
) -> str:
    """Design C3 `_restore`'s `failure` brought about until `patch` is undone, and the reason its message names: the
    module's `os.open` of `<common>/config.lock` raises a `PermissionError`; reading the copy fails; every `Path.chmod`
    of the lock fails, so `_drop_lock` closes its still-open descriptor and its own chmod fails quietly, with, for
    `RESTORE_LOCK_CLOSE_FAILS`, the close of that descriptor failing once it closed it; or the module's write to the
    lock raises `interrupt`."""
    lock = common / LOCK_FILE_NAME
    if failure == RESTORE_LOCK_REFUSED:
        refusal = PermissionError(LOCK_REFUSED_TEXT)
        patch.setattr(target=module, name=NAME_OS, value=LockFaultOs(lock=lock, refused=refusal))
        return LOCK_REFUSED_TEXT
    if failure == RESTORE_COPY_UNREADABLE:
        unreadable = RefusedPaths(directory=common, pattern=BACKUP_GLOB, text=COPY_UNREADABLE_TEXT)
        patch.setattr(target=Path, name=NAME_READ_BYTES, value=refusing(method=Path.read_bytes, refused=unreadable))
        return COPY_UNREADABLE_TEXT
    if failure == RESTORE_FILL_INTERRUPTED:
        patch.setattr(target=module, name=NAME_OS, value=LockFaultOs(lock=lock, interrupt=interrupt))
        return NO_OUTPUT
    unchangeable = RefusedPaths(directory=common, pattern=LOCK_FILE_NAME, text=LOCK_MODE_REFUSED_TEXT)
    patch.setattr(target=Path, name=NAME_CHMOD, value=refusing(method=Path.chmod, refused=unchangeable))
    if failure == RESTORE_LOCK_CLOSE_FAILS:
        patch.setattr(target=module, name=NAME_OS, value=LockFaultOs(lock=lock, close_text=LOCK_CLOSE_FAILED_TEXT))
    return LOCK_MODE_REFUSED_TEXT


@pytest.mark.parametrize(argnames="failure", argvalues=COPY_FAILURES)
def test_a_config_that_cannot_be_copied_aside_writes_nothing(
    failure: str, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.1, design C3 step 1 and § Error handling "Config file cannot be read or copied": where the config file's
    bytes cannot be read, `tempfile.mkstemp` fails, or the copy's fill (`_fill`) fails with an `OSError`,
    `_write_config` raises `SetupHooksError` whose message is `MESSAGE_NOT_COPIED` naming the config file and the
    reason; where the fill is interrupted by a `BaseException`, that exception propagates unchanged. Either way the
    runner receives no git call, the config file keeps its bytes and no `config.framework-backup-*` is left."""
    module = guarded_write_module(monkeypatch=monkeypatch)
    project = world.project(record=False)
    common = world.common(cwd=project)
    config = common / CONFIG_FILE_NAME
    before = config.read_bytes()
    runner = RecordingGit(answer=FakeAnswer(returncode=GIT_SUCCESS, output=b"", errors=NO_OUTPUT))
    interrupt = SimulatedInterrupt()

    with pytest.MonkeyPatch.context() as patch:
        reason = break_the_copy(failure=failure, module=module, patch=patch, config=config, interrupt=interrupt)
        raised = write_config_raised(module=module, runner=runner, common=common, arguments=LOCAL_WRITE)

    if failure == COPY_FILL_INTERRUPTED:
        assert raised is interrupt, f"raised {raised!r}, not the interrupt"
    else:
        expected = NOT_COPIED_MESSAGE.format(config=config, reason=reason)
        assert_raised(raised=raised, kind=module.SetupHooksError, message=expected)
    assert runner.calls == [], f"the git calls: {runner.calls}"
    assert config.read_bytes() == before, "the config file changed"
    assert backup_copies(common=common) == [], f"the copies {backup_copies(common=common)}"


@pytest.mark.parametrize(
    argnames="row", argvalues=[row for row, _ in LISTING_REFUSALS], ids=[label for _, label in LISTING_REFUSALS]
)
def test_a_failed_listing_before_a_write_writes_nothing(
    row: AnswerRow, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.2, design C3 step 2 and § Error handling "Listing fails before a write": where the first
    `git config --local --list -z` exits non-zero, `_write_config` raises `SetupHooksError` whose message is
    `MESSAGE_LIST_FAILED` naming the listing, the write and git's error, or `exit status <n>` where git printed none.
    The write is never run, the config file keeps its bytes and no copy is left."""
    module = guarded_write_module(monkeypatch=monkeypatch)
    project = world.project(record=False)
    common = world.common(cwd=project)
    config = common / CONFIG_FILE_NAME
    before = config.read_bytes()
    runner = RecordingGit(answer=row.answer)

    raised = write_config_raised(module=module, runner=runner, common=common, arguments=LOCAL_WRITE)

    expected = LIST_FAILED_MESSAGE.format(listing=LIST_STEP, step=LOCAL_WRITE_STEP, reason=row.reason)
    assert_raised(raised=raised, kind=module.SetupHooksError, message=expected)
    assert runner.calls == [LIST_LOCAL], f"the git calls: {runner.calls}"
    assert config.read_bytes() == before, "the config file changed"
    assert backup_copies(common=common) == [], f"the copies {backup_copies(common=common)}"


@pytest.mark.parametrize(argnames="where", argvalues=RUNNER_RAISES)
def test_a_runner_that_raises_fails_the_write_with_its_message(
    where: str, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.2, design C3 `_answer`: a runner that raises counts as a git call that exited non-zero, its message as
    git's error. Raising at the listing before the write, `_write_config` raises `SetupHooksError` whose message is
    `MESSAGE_LIST_FAILED` naming that message, and the write is never run; raising at the write, `GitWriteError` whose
    message is `MESSAGE_WRITE_FAILED` naming it, and no call follows; an error with no message is named by its class's
    name. The config file keeps its bytes and no copy is left."""
    module = guarded_write_module(monkeypatch=monkeypatch)
    project = world.project(record=False)
    common = world.common(cwd=project)
    config = common / CONFIG_FILE_NAME
    before = config.read_bytes()
    listing = where == RAISED_AT_LISTING
    unnamed = where == RAISED_UNNAMED
    error = RunnerFailure() if unnamed else module.SetupHooksError(message=RUNNER_ERROR_TEXT)
    runner = ScriptedGit(local=module.LocalGit(root=project), at=LIST_LOCAL if listing else LOCAL_WRITE, error=error)

    raised = write_config_raised(module=module, runner=runner, common=common, arguments=LOCAL_WRITE)

    reason = RunnerFailure.__name__ if unnamed else RUNNER_ERROR_TEXT
    if listing:
        expected = LIST_FAILED_MESSAGE.format(listing=LIST_STEP, step=LOCAL_WRITE_STEP, reason=reason)
        assert_raised(raised=raised, kind=module.SetupHooksError, message=expected)
        assert runner.calls == [LIST_LOCAL], f"the git calls: {runner.calls}"
    else:
        expected = WRITE_FAILED_MESSAGE.format(step=LOCAL_WRITE_STEP, reason=reason)
        assert_raised(raised=raised, kind=module.GitWriteError, message=expected)
        assert runner.calls == [LIST_LOCAL, LOCAL_WRITE], f"the git calls: {runner.calls}"
    assert config.read_bytes() == before, "the config file changed"
    assert backup_copies(common=common) == [], f"the copies {backup_copies(common=common)}"


@pytest.mark.parametrize(
    argnames="arguments",
    argvalues=[arguments for arguments, _ in KEYLESS_WRITES],
    ids=[label for _, label in KEYLESS_WRITES],
)
def test_a_write_that_names_no_key_raises_before_any_copy(
    arguments: Tuple[str, ...], world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.2, design C3 `_written_key`: given arguments that hold the subcommand and options only, `_write_config`
    raises `SetupHooksError` whose message is the write's step followed by `names no key`, with no git call; the config
    file keeps its bytes and no copy is made."""
    module = guarded_write_module(monkeypatch=monkeypatch)
    project = world.project(record=False)
    common = world.common(cwd=project)
    config = common / CONFIG_FILE_NAME
    before = config.read_bytes()
    runner = RecordingGit(answer=FakeAnswer(returncode=GIT_SUCCESS, output=b"", errors=NO_OUTPUT))

    raised = write_config_raised(module=module, runner=runner, common=common, arguments=arguments)

    expected = NO_KEY_MESSAGE.format(step=write_step(arguments=arguments))
    assert_raised(raised=raised, kind=module.SetupHooksError, message=expected)
    assert runner.calls == [], f"the git calls: {runner.calls}"
    assert config.read_bytes() == before, "the config file changed"
    assert backup_copies(common=common) == [], f"the copies {backup_copies(common=common)}"


@pytest.mark.parametrize(argnames="failure", argvalues=RESTORE_FAILURES)
def test_a_restore_failure_of_each_kind_names_the_copy(
    failure: str, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.2, `MESSAGE_RESTORE_FAILED` and design C3 `_restore`: a `DamagingGit` removes the `[remote "origin"]`
    section right after the `core.hooksPath` write, and the restore fails: taking `config.lock` fails with a
    `PermissionError`; the copy cannot be read; making the lock `stat.S_IMODE(mode)` fails, so `_drop_lock` closes its
    still-open descriptor and its own chmod fails quietly; or, with that, closing the descriptor fails too. Each time
    `_write_config` raises `GitWriteError` with `restored` false, whose message is `MESSAGE_RESTORE_FAILED` naming the
    write, the damage, the config file, the reason and the copy, which is its `copy`. Where the lock's fill is
    interrupted by a `BaseException`, that exception propagates unchanged. In every case the copy is kept, holding the
    bytes from before the write, and no `config.lock` is left."""
    module = guarded_write_module(monkeypatch=monkeypatch)
    project = world.project(record=False)
    world.git(cwd=project, args=[*REMOTE_ADD, REMOTE_URL])
    common = world.common(cwd=project)
    config = common / CONFIG_FILE_NAME
    lock = common / LOCK_FILE_NAME
    damage = SectionRemovalDamage(header=REMOTE_HEADER)
    runner = DamagingGit(local=module.LocalGit(root=project), common=common, key=HOOKS_PATH_KEY, damage=damage)
    interrupt = SimulatedInterrupt()

    with pytest.MonkeyPatch.context() as patch:
        reason = break_the_restore(failure=failure, module=module, patch=patch, common=common, interrupt=interrupt)
        raised = write_config_raised(module=module, runner=runner, common=common, arguments=LOCAL_WRITE)

    copies = backup_copies(common=common)
    assert runner.write_step() == LOCAL_WRITE_STEP and runner.answer.returncode == GIT_SUCCESS, f"{runner.answer}"
    assert runner.after != runner.wrote, f"{damage} left the config file as git wrote it"
    assert len(copies) == 1 and copies[0].read_bytes() == runner.before, f"the copies {copies}"
    assert not lock.exists(), f"{lock} was left"
    if failure == RESTORE_FILL_INTERRUPTED:
        assert raised is interrupt, f"raised {raised!r}, not the interrupt"
    else:
        expected = RESTORE_FAILED_MESSAGE.format(
            step=LOCAL_WRITE_STEP, damage=REMOTE_SECTION_MISSING, config=config, reason=reason, copy=copies[0]
        )
        assert_raised(raised=raised, kind=module.GitWriteError, message=expected)
        assert_kept_copy(error=raised, restored=False, copy=copies[0])


# --- #229 P1 (property-based): a guarded write keeps every prior setting or restores the file ------------------------

#: P1's sections: names that do not change how git reads its configuration (no `core`, `extensions` or `include`)
#: and hold neither written key (no `core` or `push`).
SETTING_SECTIONS = ("remote", "branch", "user", "alias")
#: A variable name: alphanumeric characters and `-`, starting with a letter (git-scm git-config, Syntax); lower case,
#: as git lists it.
NAME_TAIL_ALPHABET = f"{string.ascii_lowercase}{string.digits}-"
#: Characters git reads back verbatim in a quoted subsection and in an unquoted value: no quote, backslash, comment
#: character or line break. A value has no space at either end, which git drops.
SUBSECTION_ALPHABET = f"{string.ascii_letters}{string.digits} ._/-"
VALUE_ALPHABET = f"{string.ascii_letters}{string.digits} ._:/+*@,-"
#: What a drawn value that is only spaces becomes.
BLANK_VALUE_STANDIN = "value"
VALUE_MAX_SIZE = 12
ENTRIES_MAX_SIZE = 3
SECTIONS_MAX_SIZE = 3
DAMAGE_INDEX_MAX = 1024
GUARDED_WRITE_BASE_NAME = "setup-hooks-guarded-write-property"
WRITE_COMMITTED_HOOKS_PATH = "core.hooksPath-committed"
WRITE_NO_COMMIT_HOOKS_PATH = "core.hooksPath-no-commit"
WRITE_PUSH_DEFAULT = "push.default"
WRITE_RECORD = "framework.gitHookCommand"
GUARDED_WRITES = (WRITE_COMMITTED_HOOKS_PATH, WRITE_NO_COMMIT_HOOKS_PATH, WRITE_PUSH_DEFAULT, WRITE_RECORD)
DAMAGE_TRUNCATION = "truncation"
DAMAGE_LINE_REMOVAL = "line-removal"
DAMAGE_VALUE_CHANGE = "value-change"
DAMAGE_KINDS = (DAMAGE_TRUNCATION, DAMAGE_LINE_REMOVAL, DAMAGE_VALUE_CHANGE)
GUARDED_WRITE_NAMES = (NAME_WRITE_CONFIG, NAME_LOCAL_GIT, NAME_BASE_ERROR, NAME_GIT_WRITE_ERROR)


@dataclass(frozen=True)
class DrawnSection:
    """One drawn section of prior settings: its name, its subsection or None, and its `name = value` entries."""

    name: str
    subsection: Optional[str]
    entries: Tuple[Tuple[str, str], ...]

    def text(self) -> str:
        """The section as git writes one: its header, then a tab-indented `name = value` line per entry."""
        header = f"[{self.name}]" if self.subsection is None else f'[{self.name} "{self.subsection}"]'
        return "".join((header, LINE_FEED, *(f"\t{name} = {value}{LINE_FEED}" for name, value in self.entries)))


@dataclass(frozen=True)
class GuardedWriteCase:
    """One P1 draw: the sections of prior settings after those `git init` writes, the write, and the damage."""

    sections: Tuple[DrawnSection, ...]
    write: str
    damage: Damage

    def config_bytes(self, *, base: bytes) -> bytes:
        """The config file of the draw: `base`, the bytes `git init` wrote, then each drawn section."""
        drawn = "".join(section.text() for section in self.sections)
        return base + drawn.encode(encoding=TEXT_ENCODING)


def guarded_write(*, write: str, common: Path) -> Tuple[str, Tuple[str, ...]]:
    """The key and the arguments of P1's write `write`: `core.hooksPath .githooks` (a committed install),
    `core.hooksPath` naming the framework hook directory in forward slashes (a no-commit install, #179 design C4),
    `push.default nothing`, or the record, `--replace-all framework.gitHookCommand python3` (#229 design C2
    `write_record`)."""
    if write == WRITE_RECORD:
        return COMMAND_RECORD_KEY, (CONFIG, LOCAL_OPTION, REPLACE_ALL_OPTION, COMMAND_RECORD_KEY, RECORDED_PYTHON3)
    if write == WRITE_PUSH_DEFAULT:
        return PUSH_DEFAULT_KEY, PUSH_DEFAULT_WRITE
    if write == WRITE_NO_COMMIT_HOOKS_PATH:
        return HOOKS_PATH_KEY, (CONFIG, LOCAL_OPTION, HOOKS_PATH_KEY, (common / FRAMEWORK_HOOKS_DIR_NAME).as_posix())
    return HOOKS_PATH_KEY, LOCAL_WRITE


@st.composite
def setting_names(draw: st.DrawFn) -> str:
    first = draw(strategy=st.sampled_from(elements=string.ascii_lowercase))
    rest = draw(strategy=st.text(alphabet=NAME_TAIL_ALPHABET, max_size=SEGMENT_MAX_SIZE - 1))
    return f"{first}{rest}"


@st.composite
def setting_entries(draw: st.DrawFn) -> Tuple[str, str]:
    name = draw(strategy=setting_names())
    value = draw(strategy=st.text(alphabet=VALUE_ALPHABET, min_size=1, max_size=VALUE_MAX_SIZE)).strip()
    return name, value or BLANK_VALUE_STANDIN


@st.composite
def drawn_sections(draw: st.DrawFn) -> DrawnSection:
    subsections = st.none() | st.text(alphabet=SUBSECTION_ALPHABET, min_size=1, max_size=SEGMENT_MAX_SIZE)
    return DrawnSection(
        name=draw(strategy=st.sampled_from(elements=SETTING_SECTIONS)),
        subsection=draw(strategy=subsections),
        entries=tuple(draw(strategy=st.lists(elements=setting_entries(), min_size=1, max_size=ENTRIES_MAX_SIZE))),
    )


@st.composite
def drawn_damages(draw: st.DrawFn) -> Damage:
    """P1's damages: a truncation at any offset, the removal of any one line, or a change of any one value."""
    kind = draw(strategy=st.sampled_from(elements=DAMAGE_KINDS))
    index = draw(strategy=st.integers(min_value=0, max_value=DAMAGE_INDEX_MAX))
    if kind == DAMAGE_TRUNCATION:
        return TruncationDamage(dropped=index)
    if kind == DAMAGE_LINE_REMOVAL:
        return LineRemovalDamage(index=index)
    return ValueChangeDamage(index=index)


@st.composite
def guarded_write_cases(draw: st.DrawFn) -> GuardedWriteCase:
    """P1's draws: up to three sections of prior settings, one of the writes, one damage."""
    return GuardedWriteCase(
        sections=tuple(draw(strategy=st.lists(elements=drawn_sections(), max_size=SECTIONS_MAX_SIZE))),
        write=draw(strategy=st.sampled_from(elements=GUARDED_WRITES)),
        damage=draw(strategy=drawn_damages()),
    )


@dataclass(frozen=True)
class GuardedWriteWorld:
    """The one clone P1 resets before each example: its git world, its work tree and common directory, and the config
    bytes `git init` (and `World.project`) left."""

    world: World
    project: Path
    common: Path
    base_config: bytes


@pytest.fixture(scope="module")
def guarded_write_world(tmp_path_factory: pytest.TempPathFactory) -> GuardedWriteWorld:
    """Module-scoped, as `property_world` is, so P1's `@given` signature holds no function-scoped fixture. Its
    `base_config` records no command: each example records `host_command()` after it rewrites the config, inside the
    row, as `World.project` records it."""
    made = World(base=tmp_path_factory.mktemp(basename=GUARDED_WRITE_BASE_NAME))
    project = made.project(record=False)
    common = made.common(cwd=project)
    return GuardedWriteWorld(
        world=made, project=project, common=common, base_config=(common / CONFIG_FILE_NAME).read_bytes()
    )


def write_config_error(*, module: ModuleType, runner: Any, common: Path, arguments: Sequence[str]) -> Optional[Any]:
    """The `SetupHooksError` `_write_config` raised for the write of `arguments` through `runner`, or None where it
    returned."""
    try:
        module._write_config(git=runner, common=common, arguments=arguments)
    except module.SetupHooksError as error:
        return error
    return None


CASE_HALF_OF_A_REMOTE = GuardedWriteCase(
    sections=(
        DrawnSection(
            name="remote",
            subsection=REMOTE_NAME,
            entries=((REMOTE_URL_NAME, REMOTE_URL), (REMOTE_FETCH_NAME, REMOTE_FETCH)),
        ),
    ),
    write=WRITE_COMMITTED_HOOKS_PATH,
    damage=TruncationDamage(),
)
#: Only the last line feed dropped: git reads every setting as before, so the write is not damaging.
CASE_LAST_LINE_FEED = GuardedWriteCase(
    sections=(DrawnSection(name="user", subsection=None, entries=(("name", "two words"),)),),
    write=WRITE_PUSH_DEFAULT,
    damage=TruncationDamage(dropped=1),
)
#: The first value line is `core.repositoryformatversion`'s.
CASE_FORMAT_VERSION_CHANGED = GuardedWriteCase(
    sections=(), write=WRITE_NO_COMMIT_HOOKS_PATH, damage=ValueChangeDamage(index=0)
)
#: The record write (#229 design C2 `write_record`), its file then cut to half.
CASE_RECORD_HALF = GuardedWriteCase(
    sections=(DrawnSection(name="branch", subsection=TRUNK_BRANCH, entries=(("remote", REMOTE_NAME),)),),
    write=WRITE_RECORD,
    damage=TruncationDamage(),
)


@hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
@hypothesis.given(case=guarded_write_cases())
@hypothesis.example(case=CASE_HALF_OF_A_REMOTE)
@hypothesis.example(case=CASE_LAST_LINE_FEED)
@hypothesis.example(case=CASE_FORMAT_VERSION_CHANGED)
@hypothesis.example(case=CASE_RECORD_HALF)
def test_a_guarded_write_keeps_every_prior_setting_or_restores_the_file(
    guarded_write_world: GuardedWriteWorld, case: GuardedWriteCase
) -> None:
    """P1 (AC-4.2): for a drawn config of prior settings (the sections `git init` writes, then drawn sections with keys
    and values git reads back verbatim, then the record `framework.gitHookCommand` of `host_command()`), a drawn write
    (`core.hooksPath` in each mode, `push.default`, the record `framework.gitHookCommand`) and a drawn damage applied
    to the file after git's write (a truncation at any offset, the removal of any one line, a change of any one
    value), `_write_config(git=DamagingGit, common=, arguments=)` does one of two things. Either it returns,
    and every prior setting `git config --local --list -z` listed before the write is still listed with its values,
    the written key aside; or it raises `GitWriteError` naming the write and `restored`, with `restored` true, and the
    config file holds the bytes it held before the write. Each example starts from its own config file and no copy or
    lock, and records `host_command()` in it before the listing is taken."""
    world = guarded_write_world.world
    project = guarded_write_world.project
    common = guarded_write_world.common
    config = common / CONFIG_FILE_NAME
    for leftover in (*backup_copies(common=common), common / LOCK_FILE_NAME):
        leftover.unlink(missing_ok=True)
    write_bytes(path=config, data=case.config_bytes(base=guarded_write_world.base_config))
    world.record_command(project=project, command=host_command())
    prior = world.local_settings(cwd=project)
    key, arguments = guarded_write(write=case.write, common=common)
    step = write_step(arguments=arguments)

    with pytest.MonkeyPatch.context() as patch:
        world.isolate(patch=patch)
        module = load_script(monkeypatch=patch, names=GUARDED_WRITE_NAMES)
        require_keyword(function=module._write_config, keyword=KEYWORD_COMMON, cited=CITED_229_C3)
        runner = DamagingGit(local=module.LocalGit(root=project), common=common, key=key, damage=case.damage)
        error = write_config_error(module=module, runner=runner, common=common, arguments=arguments)

    assert runner.write_step() == step and runner.answer.returncode == GIT_SUCCESS, f"git refused {step}: {case}"
    if error is None:
        changed = changed_settings(before=prior, after=world.local_settings(cwd=project), written=key)
        assert not changed, f"{step} reported no damage, yet the prior settings {changed} changed: {case}"
    else:
        message = error.message
        assert isinstance(error, module.GitWriteError), f"{step} raised {error!r}: {case}"
        assert step in message and RESTORED_WORD in message, f"{message!r}: {case}"
        assert getattr(error, ATTRIBUTE_RESTORED, None) is True, f"{error!r} does not carry restored=True: {case}"
        assert config.read_bytes() == runner.before, f"the config file was not restored after {step}: {case}"


# --- #229 AC-1.1 to AC-3.4, AC-2.2 and P2: the selection and the record (design C2 and C4) ---------------------------

#: What each fake reply prints and exits with, per outcome: a version, a failing exit's standard error, or a text that
#: is no version. An outcome that is never started (the Store alias) answers as a working one, so a start shows.
PROBE_REPLIES: Dict[str, Tuple[int, bytes, bytes]] = {
    OUTCOME_WORKING: (EXIT_OK, f"{PROBE_VERSIONS[OUTCOME_WORKING]}{LINE_FEED}".encode(encoding=TEXT_ENCODING), b""),
    OUTCOME_FLOOR: (EXIT_OK, f"{PROBE_VERSIONS[OUTCOME_FLOOR]}{LINE_FEED}".encode(encoding=TEXT_ENCODING), b""),
    OUTCOME_OLD: (OLD_STATUS, f"{PROBE_VERSIONS[OUTCOME_OLD]}{LINE_FEED}".encode(encoding=TEXT_ENCODING), b""),
    OUTCOME_FAILED: (FAILED_STATUS, b"", FAILED_ERRORS),
    OUTCOME_NO_VERSION: (EXIT_OK, f"{NO_VERSION_OUTPUT}{LINE_FEED}".encode(encoding=TEXT_ENCODING), b""),
}
#: The reason a fake start of a program the fakes gave no path fails with.
UNKNOWN_PROGRAM_REASON = "simulated: no fake candidate has this path"
#: The outcomes under which no candidate works, assigned to the members of `HOOK_COMMANDS` in turn: one never started,
#: one started that exits non-zero, so the reasons hold both kinds of `did`.
UNWORKING_CYCLE = (OUTCOME_NOT_FOUND, OUTCOME_FAILED)
#: The records AC-1.1's row starts from: an earlier `python3`, and a key holding two values.
EARLIER_RECORDS: Tuple[Tuple[Tuple[str, ...], str], ...] = (
    ((RECORDED_PYTHON3,), "an-earlier-python3"),
    ((RECORDED_PYTHON3, NOT_A_CANDIDATE), "two-values"),
)
#: The records AC-3.2's and AC-3.3's rows start from: none, the first member of `HOOK_COMMANDS` (not working), and a
#: value that is no member (never started).
RECORDED_NONE = "no-record"
RECORDED_FIRST = "first-candidate-recorded"
RECORDED_NON_CANDIDATE = "non-candidate-recorded"
#: AC-3.1's work trees: every check of the setup step would pass, or one would fail (no `.githooks` in a committed
#: install, a hook source that does not exist in a no-commit one), so the selection is shown to come first.
CHECKS_PASS = "checks-pass"
A_CHECK_FAILS = "a-check-fails"
INSTALLS = (INSTALL_COMMITTED, INSTALL_NO_COMMIT)
#: `find_command`'s layout (AC-1.2): the name it looks for, one it finds nowhere, and the directories and entries.
FIND_NAME = "hook-command"
NOT_ON_PATH_NAME = "no-such-hook-command"
WINDOWS_SUFFIX = ".exe"
WINDOWS_RULES = "windows-rules"
POSIX_RULES = "posix-rules"
FIND_DECOY_FILE = "decoy-file"
FIND_DECOY_DIRECTORY = "decoy-directory"
FIND_RELATIVE = "relative-entry"
FIND_FIRST = "first-absolute"
FIND_SECOND = "second-absolute"
EMPTY_ENTRY = ""
CURRENT_DIRECTORY_ENTRY = "."
#: A `sitecustomize` on `PYTHONPATH` prints first in every interpreter not started under `-I`.
PYTHONPATH_VARIABLE = "PYTHONPATH"
PLANTED_DIR_NAME = "planted-site"
SITECUSTOMIZE_NAME = "sitecustomize.py"
PLANTED_OUTPUT = "planted-by-sitecustomize"
SITECUSTOMIZE_SOURCE = f"print({PLANTED_OUTPUT!r})\n"
PYTHON_COMMAND_FLAG = "-c"
CONTROL_SOURCE = "pass"
VERSION_FORMAT = "{major}.{minor}"


class FakeCandidates:
    """Fakes of the seams `lookup_command` and `run_probe` (#229 design C2), answering per name with one outcome of
    design C2's `probe` table (`OUTCOME_KINDS`, or `OUTCOME_FLOOR`) and starting no process. A candidate not found has
    no path; one found has a path of its own under `base`, under a `WindowsApps` directory for the Store alias.
    `run_probe` answers as `subprocess.run` does, its streams bytes as `LocalGit` captures them: an `OSError` whose only
    argument is `NO_START_REASON`, a `subprocess.TimeoutExpired` of `bound`, or a `CompletedProcess` of
    `PROBE_REPLIES`. A program it gave no path cannot start. `looked_up`, `started`, `search_paths` and `windows`
    record the calls, in order."""

    def __init__(self, *, base: Path, bound: Any) -> None:
        self.base = base
        self.bound = bound
        self.outcomes: Dict[str, str] = {}
        self.names: Dict[Path, str] = {}
        self.looked_up: List[str] = []
        self.started: List[str] = []
        self.search_paths: List[str] = []
        self.windows: List[bool] = []

    def assign(self, *, outcomes: Mapping[str, str]) -> None:
        """Answer with `outcomes` from now on (a name it lacks is not found), the calls recorded so far forgotten."""
        self.outcomes = dict(outcomes)
        self.names = {Path(self.path(name=name)): name for name in self.outcomes}
        self.looked_up = []
        self.started = []
        self.search_paths = []
        self.windows = []

    def kind(self, *, name: str) -> str:
        return self.outcomes.get(name, OUTCOME_NOT_FOUND)

    def path(self, *, name: str) -> str:
        """The fake path of `name`, under `WindowsApps` for the Store alias."""
        if self.kind(name=name) == OUTCOME_STORE_ALIAS:
            return str(self.base / STORE_ALIAS_DIR_NAME / name)
        return str(self.base / name)

    def lookup_command(self, *, name: str, search_path: str, windows: bool) -> Optional[str]:
        """The fake path of `name`, or None where it is not found."""
        self.looked_up.append(name)
        self.search_paths.append(search_path)
        self.windows.append(windows)
        return None if self.kind(name=name) == OUTCOME_NOT_FOUND else self.path(name=name)

    def run_probe(self, *, program: Any) -> subprocess.CompletedProcess[bytes]:
        """The answer of the candidate whose fake path `program` is."""
        name = self.names.get(Path(str(program)))
        self.started.append(str(program) if name is None else name)
        if name is None:
            raise OSError(UNKNOWN_PROGRAM_REASON)
        kind = self.kind(name=name)
        if kind == OUTCOME_NO_START:
            raise OSError(NO_START_REASON)
        if kind == OUTCOME_TIMEOUT:
            raise subprocess.TimeoutExpired(cmd=[str(program)], timeout=self.bound)
        status, output, errors = PROBE_REPLIES.get(kind, PROBE_REPLIES[OUTCOME_WORKING])
        return subprocess.CompletedProcess(args=[str(program)], returncode=status, stdout=output, stderr=errors)

    def did(self, *, name: str) -> str:
        """What design C2's `probe` table says candidate `name` did under these fakes."""
        kind = self.kind(name=name)
        return DID_TEMPLATES[kind].format(
            path=self.path(name=name),
            reason=NO_START_REASON,
            bound=self.bound,
            version=PROBE_VERSIONS.get(kind, NO_OUTPUT),
            status=FAILED_STATUS,
            errors=FAILED_ERRORS_FOLDED,
            output=NO_VERSION_OUTPUT,
        )

    def reasons(self, *, names: Sequence[str]) -> List[str]:
        """`<name>: <did>` for each of `names`, in order (design § Error handling)."""
        return [CANDIDATE_REASON.format(name=name, did=self.did(name=name)) for name in names]


class FixedLookup:
    """A `lookup_command` that finds every name it is asked for at `answer`."""

    def __init__(self, *, answer: str) -> None:
        self.answer = answer
        self.looked_up: List[str] = []

    def lookup_command(self, *, name: str, search_path: str, windows: bool) -> Optional[str]:
        self.looked_up.append(name)
        return self.answer


@dataclass(frozen=True)
class RecordingRun:
    """What one P2 run of a form left: its outcome, the values of the record, whether the config file kept its bytes,
    the config writes, and the copies in the common directory."""

    outcome: FormOutcome
    records: Tuple[str, ...]
    kept: bool
    written: Tuple[Tuple[str, ...], ...]
    copies: Tuple[Path, ...]


def require_seams(*, module: ModuleType) -> None:
    """Each seam takes the keywords the fakes take, so the fakes are called as the seams are (#229 design C2)."""
    for seam, keywords in SEAM_KEYWORDS:
        for keyword in keywords:
            require_keyword(function=getattr(module, seam), keyword=keyword, cited=CITED_229_C2)


def candidates(*, module: ModuleType) -> Tuple[str, ...]:
    """The module's `HOOK_COMMANDS`, asserted to be at least `MIN_CANDIDATES` distinct names."""
    members = tuple(module.HOOK_COMMANDS)
    distinct = len(set(members)) == len(members) and all(isinstance(member, str) for member in members)
    assert distinct and len(members) >= MIN_CANDIDATES, f"HOOK_COMMANDS is {members!r} ({CITED_229_C2})"
    return members


def faked_selection(
    *, module: ModuleType, monkeypatch: pytest.MonkeyPatch, base: Path
) -> Tuple[Tuple[str, ...], FakeCandidates]:
    """The candidates, and `FakeCandidates` under `base` in place of the module's two seams until `monkeypatch` is
    undone, each seam's keywords asserted first."""
    require_seams(module=module)
    members = candidates(module=module)
    fakes = FakeCandidates(base=base / FAKE_COMMANDS_DIR_NAME, bound=module.PROBE_TIMEOUT_SECONDS)
    monkeypatch.setattr(target=module, name=NAME_LOOKUP_COMMAND, value=fakes.lookup_command)
    monkeypatch.setattr(target=module, name=NAME_RUN_PROBE, value=fakes.run_probe)
    return members, fakes


def first_working(*, members: Sequence[str], outcomes: Mapping[str, str]) -> Optional[int]:
    """The index of the first of `members` whose outcome is working; None where none is."""
    return next((index for index, name in enumerate(members) if outcomes.get(name) in WORKING_KINDS), None)


def unworking(*, members: Sequence[str]) -> Dict[str, str]:
    return {name: UNWORKING_CYCLE[index % len(UNWORKING_CYCLE)] for index, name in enumerate(members)}


def only_last_working(*, members: Sequence[str]) -> Dict[str, str]:
    return {name: OUTCOME_WORKING if name == members[-1] else OUTCOME_FAILED for name in members}


def all_working(*, members: Sequence[str]) -> Dict[str, str]:
    return dict.fromkeys(members, OUTCOME_WORKING)


def fake_search_path(*, base: Path) -> str:
    """A `PATH` value of absolute entries under `base`, which the fakes never read."""
    return os.pathsep.join(str(base / entry) for entry in FAKE_PATH_ENTRIES)


def this_path() -> str:
    """This process's `PATH`, which `enable` and `session_start` select on (#229 design C4)."""
    return os.environ.get(PATH_VARIABLE, NO_OUTPUT)


def no_command_message(*, reasons: Sequence[str]) -> str:
    return NO_COMMAND_MESSAGE.format(reasons=REASONS_SEPARATOR.join(reasons))


def recorded_values(*, recorded: str, members: Sequence[str]) -> Tuple[str, ...]:
    if recorded == RECORDED_FIRST:
        return (members[0],)
    if recorded == RECORDED_NON_CANDIDATE:
        return (NOT_A_CANDIDATE,)
    return ()


def recording_project(*, world: World, no_commit_install: bool, records: Sequence[str], hooks: bool = True) -> Path:
    """A work tree of the install mode whose record holds exactly `records`: a committed one holding the tracked hooks
    unless `hooks` is False, or a no-commit one."""
    if no_commit_install:
        project = world.no_commit_project(record=False)
    else:
        project = world.project(hooks=hooks, record=False)
    world.set_record(project=project, values=records)
    return project


def session_project(*, world: World, no_commit_install: bool, records: Sequence[str]) -> Path:
    """A work tree whose `core.hooksPath` already resolves, so a session start's hooks-path part is silent (#209
    AC-2.3, #179 AC-5.1): a committed one whose local value is `.githooks`, or a no-commit one with the framework hooks
    in place and its local value naming them; its record holds exactly `records`."""
    project = recording_project(world=world, no_commit_install=no_commit_install, records=records)
    if no_commit_install:
        hooks = world.framework_hooks(cwd=project)
        place_framework_hooks(hooks=hooks)
        world.set_local(project=project, value=hooks.as_posix())
    else:
        world.set_local(project=project, value=HOOKS_DIR_NAME)
    return project


def selection_of(*, module: ModuleType, search_path: str) -> Tuple[object, Any]:
    """What `select_command(search_path=)` gave, and the `SetupHooksError` it raised instead, or None."""
    try:
        return module.select_command(search_path=search_path), None
    except module.SetupHooksError as error:
        return None, error


def no_command_problems(*, module: ModuleType, error: Any, reasons: Sequence[str]) -> List[str]:
    """How `error` departs from `NoHookCommandError` with one detail `<name>: <did>` per candidate (design C2)."""
    if not isinstance(error, module.NoHookCommandError):
        return [f"gave {error!r}, not NoHookCommandError"]
    expected = no_command_message(reasons=reasons)
    problems = [] if error.message == expected else [f"the message {error.message!r}, not {expected!r}"]
    if list(error.details) != list(reasons):
        problems.append(f"the details {error.details!r}, not {list(reasons)!r}")
    return problems


def seam_problems(*, fakes: FakeCandidates, tried: Sequence[str], search_path: str) -> List[str]:
    """How the calls of the seams depart from a probe of each of `tried`, in order, on `search_path`, under this OS's
    rules, with no start of a candidate that was not found or is the Store alias."""
    started = [name for name in tried if fakes.kind(name=name) not in UNSTARTED_KINDS]
    problems = [] if fakes.looked_up == list(tried) else [f"looked up {fakes.looked_up}, not {list(tried)}"]
    if fakes.started != started:
        problems.append(f"started {fakes.started}, not {started}")
    if set(fakes.search_paths) - {search_path}:
        problems.append(f"looked up on {sorted(set(fakes.search_paths))}, not {search_path!r}")
    if set(fakes.windows) - {ON_WINDOWS}:
        problems.append(f"looked up with windows={sorted(set(fakes.windows))}, not {ON_WINDOWS}")
    return problems


def selection_problems(
    *, module: ModuleType, fakes: FakeCandidates, members: Sequence[str], search_path: str
) -> List[str]:
    """How one `select_command` under the fakes' assignment departs from P2: the first working member, no member
    after it probed; where none works, `NoHookCommandError`."""
    stop = first_working(members=members, outcomes=fakes.outcomes)
    selected, error = selection_of(module=module, search_path=search_path)
    tried = list(members if stop is None else members[: stop + 1])
    if stop is None:
        problems = no_command_problems(module=module, error=error, reasons=fakes.reasons(names=members))
    elif error is not None or selected_name(selected=selected) != members[stop]:
        problems = [f"gave {selected!r} or raised {error!r}, not {members[stop]!r}"]
    else:
        problems = []
    problems.extend(seam_problems(fakes=fakes, tried=tried, search_path=search_path))
    return [f"{fakes.outcomes}: {problem}" for problem in problems]


def unrecorded_problems(*, run: RecordingRun, case: FormCase, module: ModuleType, reasons: Sequence[str]) -> List[str]:
    """How a run of `case`'s form where no candidate works departs from AC-3.1: exit 1 (`enable` raising
    `NoHookCommandError`) with the message naming each candidate, and no config write."""
    expected = no_command_message(reasons=reasons)
    problems = [] if run.kept and not run.written else [f"wrote {list(run.written)}; the config file kept: {run.kept}"]
    if (run.outcome.status, run.outcome.text) != (EXIT_ERROR, expected):
        problems.append(f"exited {run.outcome.status} with {run.outcome.text!r}, not {EXIT_ERROR} with {expected!r}")
    if case.form == FORM_ENABLE and not isinstance(run.outcome.error, module.NoHookCommandError):
        problems.append(f"enable raised {run.outcome.error!r}, not NoHookCommandError")
    return problems


def recording_problems(
    *, run: RecordingRun, case: FormCase, module: ModuleType, fakes: FakeCandidates, members: Sequence[str]
) -> List[str]:
    """How one P2 run of `case`'s form departs from P2: the record holding exactly the first working member and no
    member after it probed, or, where none works, AC-3.1's failure; no copy left either way."""
    stop = first_working(members=members, outcomes=fakes.outcomes)
    tried = members if stop is None else members[: stop + 1]
    problems = seam_problems(fakes=fakes, tried=tried, search_path=this_path())
    if run.copies:
        problems.append(f"left the copies {list(run.copies)}")
    if stop is None:
        problems.extend(unrecorded_problems(run=run, case=case, module=module, reasons=fakes.reasons(names=members)))
    elif run.outcome.status != EXIT_OK or list(run.records) != [members[stop]]:
        problems.append(f"exited {run.outcome.status} ({run.outcome.text!r}), the record {list(run.records)}")
    return [f"{case.label()} {fakes.outcomes}: {problem}" for problem in problems]


def place_command(*, path: Path, executable: bool) -> None:
    """A file at `path`, with the execute bits where `executable` and `os.name != "nt"`, else mode 0o644 there."""
    write_bytes(path=path, data=CHAINED_HOOK_BYTES)
    if not ON_WINDOWS:
        path.chmod(mode=CHAINED_HOOK_MODE if executable else NOT_EXECUTABLE_MODE)


def find_layout(*, base: Path, windows: bool) -> Tuple[str, Path]:
    """AC-1.2's layout under `base`, the row's working directory, for the rules of `windows` (`<name>.exe` a file, or
    `<name>` a file with the execute bit): a directory of that name in one absolute entry; in another, only what the
    rules refuse (`<name>` without `.exe`, or `<name>` without the execute bit); what they accept in the working
    directory, in a relative entry, and in two more absolute entries. The `PATH` value lists the two refused
    entries, the relative entry, an empty entry and `.`, then the two accepting absolute entries; with the file of the
    first of those, which `find_command` must give."""
    accepted = f"{FIND_NAME}{WINDOWS_SUFFIX}" if windows else FIND_NAME
    (base / FIND_DECOY_DIRECTORY / accepted).mkdir(parents=True)
    if windows:
        place_command(path=base / FIND_DECOY_FILE / FIND_NAME, executable=True)
    else:
        place_command(path=base / FIND_DECOY_FILE / accepted, executable=False)
    for directory in (base, base / FIND_RELATIVE, base / FIND_FIRST, base / FIND_SECOND):
        place_command(path=directory / accepted, executable=True)
    entries = (
        str(base / FIND_DECOY_DIRECTORY),
        str(base / FIND_DECOY_FILE),
        FIND_RELATIVE,
        EMPTY_ENTRY,
        CURRENT_DIRECTORY_ENTRY,
        str(base / FIND_FIRST),
        str(base / FIND_SECOND),
    )
    return os.pathsep.join(entries), base / FIND_FIRST / accepted


@pytest.mark.parametrize(argnames="kind", argvalues=PROBE_CASES)
def test_probe_classifies_each_case_of_the_table(kind: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.2, design C2 `probe`: for each case of its table, and a working candidate at 3.9 itself, `probe` of the
    first member of `HOOK_COMMANDS` looks it up once on the `PATH` it is given under this OS's rules, starts it only
    where it was found and is not the Microsoft Store alias, and gives a `Probe` of that name and the path found, whose
    `did` is the table's text and which is working only for a version of at least 3.9."""
    module = load_script(monkeypatch=monkeypatch, names=(*SELECTION_NAMES, NAME_PROBE))
    members, fakes = faked_selection(module=module, monkeypatch=monkeypatch, base=tmp_path)
    name = members[0]
    fakes.assign(outcomes={name: kind})
    search_path = fake_search_path(base=tmp_path)

    result = module.probe(name=name, search_path=search_path)

    assert all(hasattr(result, field) for field in PROBE_FIELDS), f"{result!r} has not each of {PROBE_FIELDS}"
    assert (result.name, result.working, result.did) == (name, kind in WORKING_KINDS, fakes.did(name=name)), result
    assert kind == OUTCOME_NOT_FOUND or Path(str(result.path)) == Path(fakes.path(name=name)), result
    assert seam_problems(fakes=fakes, tried=(name,), search_path=search_path) == [], result


def test_find_command_searches_absolute_path_entries_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.2, design C2 `find_command`: from a working directory that holds the name, over a `PATH` whose relative,
    empty and `.` entries hold it too, `find_command` gives the first absolute entry's `<name>.exe` under the Windows
    rules, and the first absolute entry's `<name>` with the execute bit under the others (run where `os.name != "nt"`,
    whose file system keeps the bit); it passes over a directory of the name, `<name>` without `.exe` under the Windows
    rules and `<name>` without the execute bit under the others, and gives None for a name no entry holds. The seam
    `lookup_command` is bound to it."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_SELECT_COMMAND, NAME_FIND_COMMAND, NAME_LOOKUP_COMMAND))
    for keyword in (KEYWORD_NAME, KEYWORD_SEARCH_PATH, KEYWORD_WINDOWS):
        require_keyword(function=module.find_command, keyword=keyword, cited=CITED_229_C2)
    assert module.lookup_command is module.find_command, f"lookup_command is {module.lookup_command!r}"
    for windows in (True,) if ON_WINDOWS else (True, False):
        base = tmp_path / (WINDOWS_RULES if windows else POSIX_RULES)
        search_path, expected = find_layout(base=base, windows=windows)
        monkeypatch.chdir(path=base)

        found = module.find_command(name=FIND_NAME, search_path=search_path, windows=windows)
        nowhere = module.find_command(name=NOT_ON_PATH_NAME, search_path=search_path, windows=windows)

        assert found is not None and Path(found) == expected, f"windows={windows}: {found!r}, not {expected}"
        assert nowhere is None, f"windows={windows}: {NOT_ON_PATH_NAME} found at {nowhere!r}"


def test_run_probe_reports_this_interpreter(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.2, design C2 `run_probe` and `probe`: with a `sitecustomize` on `PYTHONPATH` that prints in an interpreter
    not started under `-I` (the control shows it does), `run_probe(program=sys.executable)` exits 0 and prints only
    this interpreter's `<major>.<minor>`; `probe`, its lookup finding `sys.executable`, calls it working, its `did`
    naming that path and version."""
    module = load_script(monkeypatch=monkeypatch, names=(*SELECTION_NAMES, NAME_PROBE))
    require_seams(module=module)
    planted = tmp_path / PLANTED_DIR_NAME
    write_bytes(path=planted / SITECUSTOMIZE_NAME, data=SITECUSTOMIZE_SOURCE.encode(encoding=TEXT_ENCODING))
    monkeypatch.setenv(name=PYTHONPATH_VARIABLE, value=str(planted))
    version = VERSION_FORMAT.format(major=sys.version_info.major, minor=sys.version_info.minor)
    control = subprocess.run(
        args=[sys.executable, PYTHON_COMMAND_FLAG, CONTROL_SOURCE],
        capture_output=True,
        stdin=subprocess.DEVNULL,
        timeout=CHILD_TIMEOUT_SECONDS,
        check=False,
    )
    assert PLANTED_OUTPUT in as_text(data=control.stdout), f"the control: {described(completed=control)}"
    lookup = FixedLookup(answer=sys.executable)

    completed = module.run_probe(program=sys.executable)
    monkeypatch.setattr(target=module, name=NAME_LOOKUP_COMMAND, value=lookup.lookup_command)
    result = module.probe(name=candidates(module=module)[0], search_path=this_path())

    printed = as_text(data=completed.stdout).strip()
    assert (completed.returncode, printed) == (EXIT_OK, version), described(completed=completed)
    expected = DID_TEMPLATES[OUTCOME_WORKING].format(path=sys.executable, version=version)
    assert (result.working, result.did) == (True, expected), result


def test_select_command_takes_the_first_working_candidate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """P2 (AC-1.2, AC-3.1), design C2 `select_command`: for every assignment of the eight outcomes of the `probe`
    table to the members of `HOOK_COMMANDS`, enumerated, `select_command(search_path=)` gives the first member whose
    outcome is working, probing each member before it in order on that `PATH` and no member after it; where none
    works, it raises `NoHookCommandError` whose message and details name each member and what it did."""
    module = load_script(monkeypatch=monkeypatch, names=SELECTION_NAMES)
    members, fakes = faked_selection(module=module, monkeypatch=monkeypatch, base=tmp_path)
    search_path = fake_search_path(base=tmp_path)
    problems: List[str] = []

    for assignment in itertools.product(OUTCOME_KINDS, repeat=len(members)):
        fakes.assign(outcomes=dict(zip(members, assignment)))
        problems.extend(selection_problems(module=module, fakes=fakes, members=members, search_path=search_path))

    assert not problems, LINE_FEED.join(problems)


@pytest.mark.parametrize(argnames="case", argvalues=RECORDING_FORMS, ids=RECORDING_FORM_IDS)
def test_each_form_records_the_first_working_candidate(
    case: FormCase,
    world: World,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """P2 (AC-1.1, AC-3.1), design C4: for every assignment of the `probe` table's outcomes to the members of
    `HOOK_COMMANDS`, enumerated, the committed and the no-commit command line through `main`, and `enable`, each run
    from the same config file, which records a value that is no member, select on this process's `PATH`, probing no
    member after the first working one. Where one works, the form succeeds and
    `git config --local --get-all framework.gitHookCommand` prints exactly that member; where none works, it exits 1
    (`enable` raising `NoHookCommandError`) naming each member and what it did, and writes neither the config file nor
    the record. No copy remains either way."""
    module = load_script(monkeypatch=monkeypatch, names=(*SELECTION_NAMES, *FORM_NAMES))
    require_keyword(function=module.enable, keyword=KEYWORD_HOOK_SOURCE)
    members, fakes = faked_selection(module=module, monkeypatch=monkeypatch, base=tmp_path)
    project = recording_project(world=world, no_commit_install=case.no_commit_install, records=(NOT_A_CANDIDATE,))
    common = world.common(cwd=project)
    config = common / CONFIG_FILE_NAME
    snapshot = config.read_bytes()
    local_git = module.LocalGit
    problems: List[str] = []

    for assignment in itertools.product(OUTCOME_KINDS, repeat=len(members)):
        write_bytes(path=config, data=snapshot)
        fakes.assign(outcomes=dict(zip(members, assignment)))
        caplog.clear()
        runner = ConfigWriteGit(local=local_git(root=project), common=common)
        outcome = run_form(
            case=case,
            module=module,
            project=project,
            runner=runner,
            monkeypatch=monkeypatch,
            caplog=caplog,
            capsys=capsys,
        )
        run = RecordingRun(
            outcome=outcome,
            records=tuple(world.records(project=project)),
            kept=config.read_bytes() == snapshot,
            written=tuple(runner.written),
            copies=tuple(backup_copies(common=common)),
        )
        problems.extend(recording_problems(run=run, case=case, module=module, fakes=fakes, members=members))
        for copy in run.copies:
            copy.unlink()

    assert not problems, LINE_FEED.join(problems)


@pytest.mark.parametrize(
    argnames="earlier", argvalues=[values for values, _ in EARLIER_RECORDS], ids=[label for _, label in EARLIER_RECORDS]
)
@pytest.mark.parametrize(argnames="case", argvalues=RECORDING_FORMS, ids=RECORDING_FORM_IDS)
def test_the_command_line_replaces_an_earlier_record(
    case: FormCase,
    earlier: Tuple[str, ...],
    world: World,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-1.1, design C2 `write_record` and C4: over an earlier `python3` record, and over a key holding two values,
    the committed and the no-commit command line through `main`, and `enable`, with every fake candidate working,
    probe only the first member of `HOOK_COMMANDS`, write the record last under `RECORD_KEY`, and leave
    `git config --local --get-all framework.gitHookCommand` printing exactly that member."""
    module = load_script(monkeypatch=monkeypatch, names=(*SELECTION_NAMES, *FORM_NAMES, NAME_RECORD_KEY))
    require_keyword(function=module.enable, keyword=KEYWORD_HOOK_SOURCE)
    members, fakes = faked_selection(module=module, monkeypatch=monkeypatch, base=tmp_path)
    fakes.assign(outcomes=all_working(members=members))
    project = recording_project(world=world, no_commit_install=case.no_commit_install, records=earlier)
    assert world.records(project=project) == list(earlier), "the earlier record was not written"
    runner = ConfigWriteGit(local=module.LocalGit(root=project), common=world.common(cwd=project))

    outcome = run_form(
        case=case, module=module, project=project, runner=runner, monkeypatch=monkeypatch, caplog=caplog, capsys=capsys
    )

    assert module.RECORD_KEY == COMMAND_RECORD_KEY, f"RECORD_KEY is {module.RECORD_KEY!r}"
    assert outcome.status == EXIT_OK, outcome.text
    assert world.records(project=project) == [members[0]], f"{case.label()} over {earlier}"
    assert runner.written_keys() == list(case.keys), f"the writes: {runner.written}"
    assert (fakes.looked_up, fakes.started) == ([members[0]], [members[0]]), f"{fakes.looked_up}, {fakes.started}"


def test_selecting_and_recording_change_no_tracked_file(world: World) -> None:
    """AC-2.2: in a work tree whose tracked hooks are committed, the command line, then, over a record that is no
    member of `HOOK_COMMANDS`, a session start that selects again, each on this host's `PATH`, record
    `host_command()`, the command line's last line and the session start's one line naming it; afterwards
    `git status --porcelain` prints nothing and `.githooks` holds the same bytes."""
    command = host_command()
    project = world.project(record=False)
    if not ON_WINDOWS:
        for name in HOOK_NAMES:
            (project / HOOKS_DIR_NAME / name).chmod(mode=CHAINED_HOOK_MODE)
    world.commit_all(project=project)
    tracked = tree_snapshot(root=project / HOOKS_DIR_NAME)

    setup = run_script(script=SCRIPT, cwd=project)
    world.set_record(project=project, values=(NOT_A_CANDIDATE,))
    gated = run_script(script=SCRIPT, cwd=project, session_start=True)

    set_lines = printed_lines(text=setup.stdout)
    assert setup.returncode == EXIT_OK and set_lines[-1:] == [command_line(command=command)], described(completed=setup)
    expected = [SESSION_COMMAND_SET.format(command=command)]
    assert (gated.returncode, printed_lines(text=gated.stdout)) == (EXIT_OK, expected), described(completed=gated)
    assert world.records(project=project) == [command]
    status = world.git(cwd=project, args=STATUS_ALL)
    assert status == b"", as_text(data=status)
    assert tree_snapshot(root=project / HOOKS_DIR_NAME) == tracked


@pytest.mark.parametrize(argnames="check", argvalues=(CHECKS_PASS, A_CHECK_FAILS))
@pytest.mark.parametrize(argnames="install", argvalues=INSTALLS)
def test_no_working_candidate_fails_before_any_write(
    install: str,
    check: str,
    world: World,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-3.1, design C4 `enable`: where no fake candidate works, the command line through `main` exits 1 with the
    message naming each member of `HOOK_COMMANDS` and what it did, and `enable` raises `NoHookCommandError` with that
    message and one detail per member, in either install mode, also where a check of the setup step would fail (no
    `.githooks`, or a hook source that does not exist), since the selection comes first. Neither writes: the config
    bytes, the other scopes, the listing and every name under the work tree are unchanged, so no copy exists."""
    module = load_script(monkeypatch=monkeypatch, names=(*SELECTION_NAMES, *FORM_NAMES))
    require_keyword(function=module.enable, keyword=KEYWORD_HOOK_SOURCE)
    members, fakes = faked_selection(module=module, monkeypatch=monkeypatch, base=tmp_path)
    fakes.assign(outcomes=unworking(members=members))
    no_commit_install = install == INSTALL_NO_COMMIT
    passes = check == CHECKS_PASS
    project = recording_project(
        world=world, no_commit_install=no_commit_install, records=(NOT_A_CANDIDATE,), hooks=passes
    )
    source = HOOK_SOURCE if passes else tmp_path / ABSENT_SOURCE_NAME
    common = world.common(cwd=project)
    before = (world.state(project=project), tree_names(root=project))
    local_git = module.LocalGit
    line_runner = ConfigWriteGit(local=local_git(root=project), common=common)
    enable_runner = ConfigWriteGit(local=local_git(root=project), common=common)

    line = command_line_outcome(
        module=module,
        project=project,
        no_commit_install=no_commit_install,
        runner=line_runner,
        monkeypatch=monkeypatch,
        caplog=caplog,
        capsys=capsys,
        source=source,
    )
    enabled = enable_outcome(
        module=module, project=project, no_commit_install=no_commit_install, runner=enable_runner, source=source
    )

    reasons = fakes.reasons(names=members)
    assert (line.status, line.text) == (EXIT_ERROR, no_command_message(reasons=reasons))
    assert no_command_problems(module=module, error=enabled.error, reasons=reasons) == []
    assert (line_runner.written, enable_runner.written) == ([], []), f"{line_runner.written}, {enable_runner.written}"
    assert (world.state(project=project), tree_names(root=project)) == before


@pytest.mark.parametrize(argnames="recorded", argvalues=(RECORDED_NONE, RECORDED_FIRST, RECORDED_NON_CANDIDATE))
@pytest.mark.parametrize(argnames="install", argvalues=INSTALLS)
def test_session_start_records_the_first_working_candidate(
    install: str,
    recorded: str,
    world: World,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-3.2, design C4 `_reselect`: where the hooks-path part is silent and only the last member of
    `HOOK_COMMANDS` works, `session_start` with no record, with the first member recorded (not working), or with a
    recorded value that is no member (never started) records the last member and prints `SESSION_COMMAND_SET` naming
    it, exit 0, in either install mode. Each member is looked up and started once, the recorded member's probe reused
    by the selection; no copy remains."""
    module = load_script(monkeypatch=monkeypatch, names=(*SELECTION_NAMES, NAME_SESSION_START, NAME_LOCAL_GIT))
    members, fakes = faked_selection(module=module, monkeypatch=monkeypatch, base=tmp_path)
    fakes.assign(outcomes=only_last_working(members=members))
    records = recorded_values(recorded=recorded, members=members)
    project = session_project(world=world, no_commit_install=install == INSTALL_NO_COMMIT, records=records)
    capsys.readouterr()

    status = module.session_start(cwd=project, git=module.LocalGit(root=project))

    printed = printed_lines(text=capsys.readouterr().out)
    assert (status, printed) == (EXIT_OK, [SESSION_COMMAND_SET.format(command=members[-1])])
    assert world.records(project=project) == [members[-1]]
    assert (fakes.looked_up, fakes.started) == (list(members), list(members)), f"{fakes.looked_up}, {fakes.started}"
    assert backup_copies(common=world.common(cwd=project)) == []


@pytest.mark.parametrize(argnames="recorded", argvalues=(RECORDED_NONE, RECORDED_FIRST))
@pytest.mark.parametrize(argnames="install", argvalues=INSTALLS)
def test_session_start_names_each_candidate_where_none_works(
    install: str,
    recorded: str,
    world: World,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-3.3, design C4 `_reselect` and § Error handling: where the hooks-path part is silent and no fake candidate
    works, `session_start`, with no record or the first member recorded, exits 1 printing the one
    `SESSION_NO_COMMAND` line naming each member of `HOOK_COMMANDS` and what it did, in either install mode; the config
    bytes (the record among them), the other scopes and the listing are unchanged, and no copy exists."""
    module = load_script(monkeypatch=monkeypatch, names=(*SELECTION_NAMES, NAME_SESSION_START, NAME_LOCAL_GIT))
    members, fakes = faked_selection(module=module, monkeypatch=monkeypatch, base=tmp_path)
    fakes.assign(outcomes=unworking(members=members))
    records = recorded_values(recorded=recorded, members=members)
    project = session_project(world=world, no_commit_install=install == INSTALL_NO_COMMIT, records=records)
    before = world.state(project=project)
    capsys.readouterr()

    status = module.session_start(cwd=project, git=module.LocalGit(root=project))

    printed = printed_lines(text=capsys.readouterr().out)
    reasons = REASONS_SEPARATOR.join(fakes.reasons(names=members))
    assert (status, printed) == (EXIT_ERROR, [SESSION_NO_COMMAND.format(reasons=reasons)])
    assert world.state(project=project) == before
    assert backup_copies(common=world.common(cwd=project)) == []


@pytest.mark.parametrize(argnames="install", argvalues=INSTALLS)
def test_session_start_is_silent_where_the_recorded_command_works(
    install: str, world: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.4, design C4 `_reselect`: where the hooks-path part is silent and the last member of `HOOK_COMMANDS` is
    recorded and working (every member is), `session_start` exits 0 and prints nothing, in either install mode; only
    the recorded member is looked up and started, and the config bytes, the other scopes and the listing are
    unchanged."""
    module = load_script(monkeypatch=monkeypatch, names=(*SELECTION_NAMES, NAME_SESSION_START, NAME_LOCAL_GIT))
    members, fakes = faked_selection(module=module, monkeypatch=monkeypatch, base=tmp_path)
    fakes.assign(outcomes=all_working(members=members))
    project = session_project(world=world, no_commit_install=install == INSTALL_NO_COMMIT, records=(members[-1],))
    before = world.state(project=project)
    capsys.readouterr()

    status = module.session_start(cwd=project, git=module.LocalGit(root=project))

    assert (status, capsys.readouterr().out) == (EXIT_OK, NO_OUTPUT)
    assert (fakes.looked_up, fakes.started) == ([members[-1]], [members[-1]]), f"{fakes.looked_up}, {fakes.started}"
    assert world.state(project=project) == before


NAME_READ_RECORD = "read_record"
#: The record's read (design C2 `read_record`; `--get` emits the last value) and the step naming it.
RECORD_GET = (CONFIG, LOCAL_OPTION, GET_OPTION, COMMAND_RECORD_KEY)
RECORD_GET_STEP = write_step(arguments=RECORD_GET)
#: § Error handling "Record read fails": the read, its status, and `: <git's error>` where git printed one.
RECORD_READ_MESSAGE = "{step} exited {status}{said}"
SAID = ": {errors}"
#: What the record's read prints where it holds a value.
RECORDED_OUTPUT = f"{RECORDED_PYTHON3}{LINE_FEED}".encode(encoding=TEXT_ENCODING)
#: `git config`'s "no section or name was provided" (git-scm git-config, ret=2).
GIT_NO_NAME_STATUS = 2
#: What makes design C2 `setup_command` quote the path of the setup command it names.
QUOTED_WHITESPACE = (" ", "\t")
#: The record reads that fail (design C2 `read_record`): any exit but 0, or 1 with no output.
RECORD_READ_FAILURES: Tuple[Tuple[AnswerRow, str], ...] = (
    (
        AnswerRow(
            answer=FakeAnswer(returncode=GIT_KEY_ABSENT, output=RECORDED_OUTPUT, errors=NO_OUTPUT),
            reason=RECORD_READ_MESSAGE.format(step=RECORD_GET_STEP, status=GIT_KEY_ABSENT, said=NO_OUTPUT),
        ),
        "exit-1-with-output",
    ),
    (
        AnswerRow(
            answer=FakeAnswer(returncode=GIT_FATAL_STATUS, output=b"", errors=GIT_ERROR_TEXT),
            reason=RECORD_READ_MESSAGE.format(
                step=RECORD_GET_STEP, status=GIT_FATAL_STATUS, said=SAID.format(errors=GIT_ERROR_TEXT)
            ),
        ),
        "exit-128-with-an-error",
    ),
    (
        AnswerRow(
            answer=FakeAnswer(returncode=GIT_NO_NAME_STATUS, output=b"", errors=NO_OUTPUT),
            reason=RECORD_READ_MESSAGE.format(step=RECORD_GET_STEP, status=GIT_NO_NAME_STATUS, said=NO_OUTPUT),
        ),
        "exit-2-with-no-error",
    ),
)


def in_process_setup_command() -> str:
    """The setup command a `session_start` run in process names (design C2 `setup_command`): `python` and the resolved
    path of `SCRIPT`, the file the rows load, in double quotes where that path holds a space or a tab."""
    path = str(SCRIPT.resolve())
    quoted = any(space in path for space in QUOTED_WHITESPACE)
    return SETUP_COMMAND_ELSEWHERE.format(path=QUOTED.format(text=path) if quoted else path)


def read_record_raised(*, module: ModuleType, git: Any) -> Optional[Any]:
    """What `read_record(git=git)` raised, any exception, so a row judges every outcome by an assertion; None where it
    returned."""
    try:
        module.read_record(git=git)
    except Exception as error:
        return error
    return None


@pytest.mark.parametrize(
    argnames="row", argvalues=[row for row, _ in RECORD_READ_FAILURES], ids=[label for _, label in RECORD_READ_FAILURES]
)
def test_session_start_reports_a_record_read_that_fails(
    row: AnswerRow, world: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.2, design C4 `_reselect` and § Error handling "Record read fails": where the hooks-path part is silent (a
    committed work tree whose local value is `.githooks`, with no record) and
    `git config --local --get framework.gitHookCommand` exits 1 with output, 128 with git's error or 2 with none,
    `session_start` exits 1 and prints one line, `SESSION_FAILED` whose reason is `MESSAGE_RECORD_READ` naming the
    read, its status and git's error where there is one, and which names the setup command; no candidate is looked up
    or started and the config file keeps its bytes. `read_record` raises `SetupHooksError` with that message for each
    of those answers, and gives None for exit 1 with no output."""
    module = load_script(
        monkeypatch=monkeypatch, names=(*SELECTION_NAMES, NAME_SESSION_START, NAME_LOCAL_GIT, NAME_READ_RECORD)
    )
    members, fakes = faked_selection(module=module, monkeypatch=monkeypatch, base=tmp_path)
    fakes.assign(outcomes=all_working(members=members))
    project = session_project(world=world, no_commit_install=False, records=())
    config = world.common(cwd=project) / CONFIG_FILE_NAME
    before = config.read_bytes()
    runner = ScriptedGit(local=module.LocalGit(root=project), at=RECORD_GET, answer=row.answer)
    capsys.readouterr()

    status = module.session_start(cwd=project, git=runner)

    printed = printed_lines(text=capsys.readouterr().out)
    line = f"{SESSION_FAILED}{row.reason}{SESSION_RUN.format(command=in_process_setup_command())}"
    assert (status, printed) == (EXIT_ERROR, [line])
    assert (fakes.looked_up, fakes.started) == ([], []), f"{fakes.looked_up}, {fakes.started}"
    assert config.read_bytes() == before, "the config file changed"
    raised = read_record_raised(module=module, git=RecordingGit(answer=row.answer))
    assert_raised(raised=raised, kind=module.SetupHooksError, message=row.reason)
    absent = RecordingGit(answer=FakeAnswer(returncode=GIT_KEY_ABSENT, output=b"", errors=NO_OUTPUT))
    assert module.read_record(git=absent) is None
    assert absent.calls == [RECORD_GET], f"the git calls: {absent.calls}"


# --- AC-3.2 and the copied constants --------------------------------------------------------------------------------


def imported_top_names(*, tree: ast.AST) -> List[str]:
    """The first dotted part of every module `tree` imports; a relative import fails the row."""
    names: List[str] = []
    for node in ast.walk(node=tree):
        if isinstance(node, ast.Import):
            names += [alias.name.split(sep=MODULE_SEPARATOR)[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module, f"absolute imports only: line {node.lineno}"
            names.append(node.module.split(sep=MODULE_SEPARATOR)[0])
    return names


@pytest.mark.usefixtures("world")
def test_the_setup_step_imports_only_the_standard_library() -> None:
    """AC-3.2: `setup_hooks.py` parses as Python 3.9, and every module it imports is in the standard library, as
    `test/test_toolchain_manifest.py` `test_the_tool_imports_only_the_standard_library` checks."""
    require_script()
    source = SCRIPT.read_text(encoding=TEXT_ENCODING)
    tree = ast.parse(source=source, filename=str(SCRIPT), feature_version=PYTHON_FLOOR)
    standard_library = getattr(sys, STDLIB_MODULE_NAMES, None)
    assert standard_library is not None, f"sys.{STDLIB_MODULE_NAMES} needs Python 3.10+; this is {sys.version}"

    imported = imported_top_names(tree=tree)

    outside = sorted(set(imported) - set(standard_library))
    assert imported and not outside, f"imports outside the standard library: {outside}"


@pytest.mark.usefixtures("world")
def test_the_copied_constants_equal_their_sources(monkeypatch: pytest.MonkeyPatch) -> None:
    """Design C2 `no_commit` and `LocalGit`, Deviations flagged 5: the record name, its field and the modes equal
    `install_mode`'s constants, and the copy of `GIT_LOCAL_ENV` equals `framework_settings`'."""
    names = (NAME_RECORD_FILENAME, NAME_FIELD_MODE, NAME_MODES, NAME_GIT_LOCAL_ENV)
    module = load_script(monkeypatch=monkeypatch, names=names)
    install_mode = sibling_script(name=INSTALL_MODE_MODULE, monkeypatch=monkeypatch)
    settings = sibling_script(name=SETTINGS_MODULE, monkeypatch=monkeypatch)

    assert install_mode.RECORD_FILENAME == RECORD_FILENAME and install_mode.FIELD_MODE == FIELD_MODE
    assert module.RECORD_FILENAME == install_mode.RECORD_FILENAME
    assert module.FIELD_MODE == install_mode.FIELD_MODE
    assert sorted(module.MODES) == sorted(install_mode.MODES)
    assert tuple(module.GIT_LOCAL_ENV) == tuple(settings.GIT_LOCAL_ENV)
