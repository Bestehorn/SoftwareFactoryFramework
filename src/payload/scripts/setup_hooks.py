"""setup_hooks.py - point this clone's local ``core.hooksPath`` at ``.githooks`` or at the framework hook directory,
and record the Python command the git hooks start with.

The setup step of issue #209 design C2 and, for a no-commit install, of issue #179 design C4 and C5. A committed
install's hooks are the tracked ``.githooks``, named by the relative local value ``.githooks``. A no-commit install's
hooks are copies of the hook program in the framework hook directory ``<git common dir>/framework-hooks``, outside every
work tree, named by an absolute local value; they chain to the hooks of the value they replaced, which the chain record
holds. A no-commit install's setup also sets the local ``push.default`` to ``nothing`` (issue #176 AC-3, DL-005), so a
push with no refspec sends nothing. Every write of ``<git common dir>/config`` is guarded (issue #229 design C3): the
file is copied aside first, and a write after which git cannot read it, or a prior setting is missing or holds another
value, is undone from the copy and fails.

Before any check or write, the setup step selects the Python command the git hooks start with (issue #229 design C2 and
C4): it probes each candidate of ``HOOK_COMMANDS`` in order, ``python`` first, found on an absolute ``PATH`` entry only,
never starting the Microsoft Store alias, under ``-I`` and bounded by ``PROBE_TIMEOUT_SECONDS``, and records the first
that runs Python 3.9 or later in the local ``framework.gitHookCommand`` (``RECORD_KEY``) as its last write. Where none
does, it fails naming each candidate and what it did, having written nothing. Both hook files start the recorded
command through their two-line ``#!/bin/sh`` header, and ``python`` where nothing is recorded. Installed from
``src/payload/scripts/setup_hooks.py`` to ``scripts/setup_hooks.py``.

It is one self-contained file: standard library only, Python 3.9+, no sibling import, so it runs from a staging export
before anything else of the framework is installed, and under ``python -I``. It carries copies of ``install_mode``'s
record constants, of ``framework_settings.GIT_LOCAL_ENV``, and of ``hooklib``'s ``HOOK_INTERPRETERS`` and
``STORE_ALIAS_MARK`` (as ``HOOK_COMMANDS`` and ``STORE_ALIAS_MARK``), which tests hold equal to their sources; of
``framework_settings.write_atomically``; and of the hook program's chained-directory rule and its Windows program
lookup (``templates/githooks/pre-commit`` ``chained_directory`` and ``path_lookup``, the latter as ``find_command``),
which tests hold to the same answers.

Its callers: ``framework_install.py install`` and ``apply`` call ``enable`` in process through
``framework_installer.git.ProjectGit``, with no hook source, so a no-commit install is skipped there (the no-commit
update is #183's); the setup prompts' Part 2.3 and ``prompts/update.txt`` step 3 run the command line; the session-start
gate runs ``--session-start`` as a child.

USAGE (from anywhere in a work tree)
  python scripts/setup_hooks.py
      selects the hook command; writes ``git config --local core.hooksPath .githooks`` at the work tree's top level
      and prints "core.hooksPath: set the local value to .githooks", naming the scope and value it replaced; notes a
      system value that no longer applies and a missing .secrets.baseline that the pre-commit config's detect-secrets
      needs; and last records the command and prints "framework.gitHookCommand: set the local value to <command>, the
      command the git hooks start with"
  python scripts/setup_hooks.py --hook-source DIR
      in a no-commit install: selects the hook command; copies DIR/pre-commit and DIR/pre-push (a release export's
      templates/githooks) into the framework hook directory, and DIR/pre-commit under each other githooks name the
      chained directory holds as a file; records the value it replaces in the chain record; writes the absolute
      directory as the local core.hooksPath, reads it back and prints "core.hooksPath: set the local value to <dir>",
      naming the scope and value it replaced and the names it chains; then writes ``git config --local push.default
      nothing``, reads it back and prints "push.default: set the local value to nothing" (#176 AC-3); and last records
      the command and prints its line, as above. It writes nothing in the work tree, and without the option it
      refuses. In a committed install DIR is not read and push.default is left as it is
  python scripts/setup_hooks.py --session-start
      the gate's form: judges only from the top level of a work tree and prints at most one hooks-path line and one
      hook-command line on standard output. It repairs a value that does not resolve to .githooks, or in a no-commit
      install to the framework hook directory (recording the value it replaces and adding the mirror copies the
      directory lacks), and never changes the executable bit of an existing file. Where that part did not fail, it
      checks the recorded command: a member of HOOK_COMMANDS that still works is left as it is, silently; otherwise,
      never starting a recorded value that is no member, it selects again, reusing the recorded member's probe,
      records the first working candidate and prints "GIT HOOKS: set the local framework.gitHookCommand to
      <command>, ...", or where none works leaves the record as it is and prints "GIT HOOKS CANNOT RUN: ..." naming
      each candidate and what it did

FILES (in the clone's git common directory, which every worktree of the clone shares)
  framework-install-mode.json  install_mode.py's record: "mode": "no-commit" makes the setup step take the framework
                               hook directory (DL-003), and a record that is not readable is an error naming it
  framework-hooks/             a no-commit install's hooks: pre-commit, pre-push, and a mirror copy of pre-commit under
                               each other githooks name the chained directory holds as a file
  framework-hooks-chain.json   the chain record: {"scope": ..., "value": ...}, the core.hooksPath the framework hook
                               directory replaced, null for both where no value was set
  config                       git's local configuration, written only through git config --local: core.hooksPath;
                               framework.gitHookCommand, the record of the selected command, a member of
                               HOOK_COMMANDS and never a path, every value of it replaced with --replace-all (#229
                               design C2, § Data "The record"); and in a no-commit install push.default = nothing
                               (#176 AC-3); --session-start and a committed install leave push.default as it is (#176
                               UB-1). Each write is guarded: the file is copied aside, its prior settings listed (git
                               config --local --list -z), the write run, and the settings listed again; a write after
                               which git cannot read the file, or a prior setting is missing or holds another value,
                               is a damaging write, and the file is restored from the copy and the write fails (#229
                               design C3)
  config.framework-backup-*    the copy of config made before each write (tempfile.mkstemp, owner-only on POSIX),
                               flushed to disk before the write starts: removed after a write that git refused or
                               that did no damage, kept and named in the failure after a damaging write, whether the
                               restore succeeded or not
  config.lock                  git's lock on config: the restore takes it exclusively, as git does, gives it the
                               mode config had, writes the copy's bytes into it and renames it over config; a lock
                               another writer holds is waited for, then the restore fails naming it

EXIT CODES  the command line: 0 done; 1 a failure (the reason on standard error), no working candidate and a no-commit
install without --hook-source included; 2 a usage error (argparse's own exit). ``--session-start``: 0 judged (silent,
or the repaired line, the hook-command line, or both); 1 where either line it printed is a failure line ("GIT HOOKS NOT
ENABLED: ..." or "GIT HOOKS CANNOT RUN: ..."); 3 not judged, only where its directory is not the top level of a work
tree, nothing printed.
"""

from __future__ import annotations

import argparse
import io
import json
import logging
import os
import re
import shutil
import stat
import subprocess  # nosec B404  # fixed argument lists, never a shell: git, and the probes of the hook command
import sys
import tempfile
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Protocol, Sequence, Tuple, Type

LOGGER_NAME = "setup_hooks"
PROGRAM = "setup_hooks.py"
logger = logging.getLogger(name=LOGGER_NAME)

# --- Exit codes (design C2, the command line) -----------------------------------------------------------------------
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2  # argparse's own exit
EXIT_NOT_JUDGED = 3

# --- The install-mode record: copies of install_mode's constants (design C2 `no_commit`) ----------------------------
RECORD_FILENAME = "framework-install-mode.json"
FIELD_MODE = "mode"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
MODES: Tuple[str, ...] = (MODE_COMMITTED, MODE_NO_COMMIT)

# --- The git child (design C2, the git runner) ----------------------------------------------------------------------
#: A copy of `framework_settings.GIT_LOCAL_ENV`: the variables with which a parent git process points its children at
#: ITS repository (`git rev-parse --local-env-vars`), dropped from every child's environment.
GIT_LOCAL_ENV: Tuple[str, ...] = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_CONFIG",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
    "GIT_DIR",
    "GIT_GRAFT_FILE",
    "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_INTERNAL_SUPER_PREFIX",
    "GIT_NAMESPACE",
    "GIT_NO_REPLACE_OBJECTS",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE",
    "GIT_WORK_TREE",
)
#: The numbered `GIT_CONFIG_KEY_<n>` and `GIT_CONFIG_VALUE_<n>` pairs, dropped with `GIT_CONFIG_COUNT`.
GIT_CONFIG_PAIR_PREFIXES: Tuple[str, ...] = ("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")
#: The bound on one git call: the value of `framework_settings.GIT_TIMEOUT_SECONDS`.
GIT_TIMEOUT_SECONDS = 60
GIT_PROGRAM = "git"
GIT_SUCCESS = 0
#: `git config --get-all`: "Returns error code 1 if key is not present" (git-scm git-config).
GIT_KEY_ABSENT = 1
HOOKS_PATH_KEY = "core.hooksPath"
HOOKS_DIR_NAME = ".githooks"
REV_PARSE_TOP_LEVEL: Tuple[str, ...] = ("rev-parse", "--show-toplevel")
REV_PARSE_COMMON_DIR: Tuple[str, ...] = ("rev-parse", "--git-common-dir")
#: The legacy forms (git-config DEPRECATED MODES): `git config get` and `set` need Git 2.46 (RelNotes 2.46.0).
READ_HOOKS_PATH: Tuple[str, ...] = ("config", "--type=path", "-z", "--show-scope", "--get-all", HOOKS_PATH_KEY)
#: The one write, followed by its value: `.githooks`, or the absolute framework hook directory (#179 design C4).
WRITE_LOCAL_HOOKS_PATH: Tuple[str, ...] = ("config", "--local", HOOKS_PATH_KEY)
#: A no-commit install's write after the `core.hooksPath` read-back, and its own read-back (#176 AC-3, DL-005): with
#: `nothing`, a push with no refspec sends nothing (git-scm git-config, push.default).
PUSH_DEFAULT_KEY = "push.default"
PUSH_DEFAULT_NOTHING = "nothing"
WRITE_LOCAL_PUSH_DEFAULT: Tuple[str, ...] = ("config", "--local", PUSH_DEFAULT_KEY, PUSH_DEFAULT_NOTHING)
READ_LOCAL_PUSH_DEFAULT: Tuple[str, ...] = ("config", "--local", "--get", PUSH_DEFAULT_KEY)
#: `-z --show-scope` prints each value as `scope NUL value NUL`, in git's order (pinned by a test, DL-013).
ENTRY_SEPARATOR = b"\x00"
SCOPE_SYSTEM = "system"
#: The scope no local value outranks (#179 AC-1.8, AC-5.5).
SCOPE_WORKTREE = "worktree"


def step_name(*, arguments: Sequence[str]) -> str:
    """The step a call is named by in an error: `git` and its arguments."""
    return " ".join((GIT_PROGRAM, *arguments))


STEP_TOP_LEVEL = step_name(arguments=REV_PARSE_TOP_LEVEL)
STEP_COMMON_DIR = step_name(arguments=REV_PARSE_COMMON_DIR)
STEP_READ = step_name(arguments=READ_HOOKS_PATH)
STEP_WRITE_PUSH_DEFAULT = step_name(arguments=WRITE_LOCAL_PUSH_DEFAULT)
STEP_READ_PUSH_DEFAULT = step_name(arguments=READ_LOCAL_PUSH_DEFAULT)

# --- The work tree (design C2 `enable` steps 7 and 8) ---------------------------------------------------------------
WINDOWS_OS_NAME = "nt"
EXECUTE_BITS = stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
BASELINE_NAME = ".secrets.baseline"
PRE_COMMIT_CONFIG_NAME = ".pre-commit-config.yaml"
DETECT_SECRETS = b"detect-secrets"
INSTALLED_DIR_NAME = "scripts"

# --- The framework hook directory of a no-commit install (#179 design C4) -------------------------------------------
FRAMEWORK_HOOKS_DIR_NAME = "framework-hooks"
#: git's own hooks directory in the common directory: the chained directory where no value is recorded (DL-005).
DEFAULT_HOOKS_DIR_NAME = "hooks"
HOOK_PRE_COMMIT = "pre-commit"
HOOK_PRE_PUSH = "pre-push"
#: The names the hook program runs as itself; under every other githooks name it only chains (#179 design C1).
HOOK_NAMES: Tuple[str, ...] = (HOOK_PRE_COMMIT, HOOK_PRE_PUSH)
#: The githooks names, in the order of git-scm githooks, HOOKS; the hook program's `HOOKS` keys are a copy.
GITHOOKS_NAMES: Tuple[str, ...] = (
    "applypatch-msg",
    "pre-applypatch",
    "post-applypatch",
    "pre-commit",
    "pre-merge-commit",
    "prepare-commit-msg",
    "commit-msg",
    "post-commit",
    "pre-rebase",
    "post-checkout",
    "post-merge",
    "pre-push",
    "pre-receive",
    "update",
    "proc-receive",
    "post-receive",
    "post-update",
    "reference-transaction",
    "push-to-checkout",
    "pre-auto-gc",
    "post-rewrite",
    "sendemail-validate",
    "fsmonitor-watchman",
    "p4-changelist",
    "p4-prepare-changelist",
    "p4-post-changelist",
    "p4-pre-submit",
    "post-index-change",
)

# --- The chain record (#179 design C1's grammar, C4 `write_chain`) --------------------------------------------------
CHAIN_RECORD_FILENAME = "framework-hooks-chain.json"
FIELD_SCOPE = "scope"
FIELD_VALUE = "value"
CHAIN_FIELDS: Tuple[str, ...] = (FIELD_SCOPE, FIELD_VALUE)
JSON_INDENT = 2
#: The copy of `framework_settings.write_atomically`: its temporary file's name in the common directory, and its
#: replace retried after a pause of `REPLACE_PAUSE_SECONDS` times the attempt number on `PermissionError`.
TEMPORARY_PREFIX = ".framework-hooks-chain-"
TEMPORARY_SUFFIX = ".tmp"
REPLACE_ATTEMPTS = 5
REPLACE_PAUSE_SECONDS = 0.05

# --- The guarded config write (#229 design C3, § Data "The copy" and "Prior settings") ------------------------------
CONFIG_FILE_NAME = "config"
#: git's lock on a file it writes, `<file>.lock`, taken exclusively (git `lockfile.h`).
LOCK_SUFFIX = ".lock"
#: The copy of `<common>/config` made before each write: a `tempfile.mkstemp` file beside it (§ Data "The copy").
BACKUP_PREFIX = "config.framework-backup-"
#: The prior settings: each entry `key LF value NUL`, or `key NUL` for a key with no value (git-scm git-config `-z`);
#: `--local` reads no included file, since includes default off "when a specific file is given".
LIST_LOCAL: Tuple[str, ...] = ("config", "--local", "--list", "-z")
STEP_LIST_LOCAL = step_name(arguments=LIST_LOCAL)
SETTING_TERMINATOR = b"\x00"
SETTING_KEY_END = "\n"
#: What starts an option of a `git config` write; its first other argument after the subcommand is the written key.
OPTION_PREFIX = "-"
KEY_SEPARATOR = "."
#: A key of `MASKED_PARTS` or more dot-separated parts is named `<first>.*.<last>`, so no failure names a subsection.
MASKED_SUBSECTION = "*"
MASKED_PARTS = 3
#: The restore's lock: created exclusively, untranslated where `os` defines `O_BINARY` (as `tempfile`'s
#: `_bin_openflags` adds it), owner-only until it takes the config file's mode (#229 design C3 `_restore` step 1).
BINARY_FLAG_NAME = "O_BINARY"
LOCK_FLAGS: int = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, BINARY_FLAG_NAME, 0)
LOCK_MODE = 0o600
#: A runner that raises counts as a git call that exited non-zero, its message as git's error (#229 design C3).
RUNNER_RAISED = -1

# --- The selection and the record (#229 design C2, § Data "The record") --------------------------------------------
#: A copy of `hooklib.HOOK_INTERPRETERS`, held equal by `test/test_git_hooks.py` `test_the_hook_commands_agree`: the
#: candidate commands, in the order they are tried; the first is the one the hook header starts with no record.
HOOK_COMMANDS: Tuple[str, ...] = ("python", "python3")
#: A copy of `hooklib.STORE_ALIAS_MARK`: a path holding it is the Microsoft Store alias, which is never started.
STORE_ALIAS_MARK = "WindowsApps"
#: The `PATH` the forms select on: this process's (#229 design C4), none where it has none.
PATH_VARIABLE = "PATH"
NO_SEARCH_PATH = ""
#: `find_command` under the Windows rules looks for `<name>.exe`, as the hook program's `path_lookup` does.
WINDOWS_EXECUTABLE_SUFFIX = ".exe"
#: The probe: `-I` keeps the `PYTHON*` variables and the working directory out of it (docs.python.org, command line),
#: and `PROBE_SOURCE` prints `<major>.<minor>` and exits non-zero below 3.9. A candidate is never started without
#: arguments, since the Store stub would open the Store.
PROBE_FLAGS: Tuple[str, ...] = ("-I", "-c")
PROBE_SOURCE = 'import sys; print("%d.%d" % sys.version_info[:2]); sys.exit(sys.version_info < (3, 9))'
#: The bound on one probe: `len(HOOK_COMMANDS)` times it stays below `gate_git_hooks.SETUP_TIMEOUT_SECONDS`, so probes
#: that all run to their bound do not by themselves make the gate's bound fire (UB-6).
PROBE_TIMEOUT_SECONDS = 5
#: The oldest Python a working candidate runs, and how a probe's version is read and named.
PYTHON_FLOOR: Tuple[int, int] = (3, 9)
VERSION_PATTERN = re.compile(pattern=r"([0-9]+)\.([0-9]+)")
VERSION_TEXT = "{major}.{minor}"
FLOOR_TEXT = VERSION_TEXT.format(major=PYTHON_FLOOR[0], minor=PYTHON_FLOOR[1])
PROBE_SUCCESS = 0
#: The record: the local key, its read, and its write, followed by the command (`--replace-all` replaces every value).
RECORD_KEY = "framework.gitHookCommand"
READ_RECORD: Tuple[str, ...] = ("config", "--local", "--get", RECORD_KEY)
WRITE_RECORD: Tuple[str, ...] = ("config", "--local", "--replace-all", RECORD_KEY)
STEP_READ_RECORD = step_name(arguments=READ_RECORD)

# --- Text -----------------------------------------------------------------------------------------------------------
TEXT_ENCODING = "utf-8"
#: Git's bytes as text: a byte that is not UTF-8 keeps its value as a lone surrogate, so the value still names its path.
VALUE_DECODE_ERRORS = "surrogateescape"
ERRORS_DECODE_ERRORS = "replace"
#: Standard output and standard error never fail on a character the console cannot encode.
STREAM_ERRORS = "backslashreplace"
LINE_END = "\n"
WHITESPACE = (" ", "\t")

# --- The lines (#209 design C2 and #179 design C4 and C5, the tables of lines) --------------------------------------
LINE_SET_TO = "core.hooksPath: set the local value to {directory}"
LINE_SET = LINE_SET_TO.format(directory=HOOKS_DIR_NAME)
LINE_REPLACING = "{line}, replacing the {scope} value {value}"
LINE_ALSO_CHAINS = "{line}; also chains {names}"
#: The line a no-commit install's setup prints after its set line (#176 AC-3).
LINE_PUSH_DEFAULT = f"{PUSH_DEFAULT_KEY}: set the local value to {PUSH_DEFAULT_NOTHING}"
NAMES_SEPARATOR = ", "
LINE_SYSTEM_NOTE = "note: the system core.hooksPath {value} no longer applies to this clone"
LINE_BASELINE_NOTE = (
    "note: .secrets.baseline is missing and .pre-commit-config.yaml runs detect-secrets: "
    "detect-secrets scan > .secrets.baseline"
)
MESSAGE_NO_HOOKS = "{path} is not a directory"
MESSAGE_NOT_A_FILE = "{path} is not a file"
MESSAGE_STILL = "core.hooksPath is still {value} from the {scope} scope"
MESSAGE_OUTRANKS = ", which outranks the local {value}"
MESSAGE_WORKTREE = "core.hooksPath is {value} from the worktree scope, which outranks any local value"
MESSAGE_UNSET_AFTER_WRITE = "{read} lists no value after {write}"
MESSAGE_READ_BACK_OTHER = "{read} printed {value!r}, not {expected!r}"
MESSAGE_WRITE_FAILED = "{step} failed: {reason}"
#: The reason of a refused write where git printed no error.
REASON_EXIT_STATUS = "exit status {status}"
#: #229 design § Error handling, the guarded write: a damaging write's message starts as `MESSAGE_WRITE_FAILED` does.
MESSAGE_RESTORED = "{step} failed: {damage}; restored {config} from {copy}"
MESSAGE_RESTORE_FAILED = "{step} failed: {damage}; the restore of {config} failed: {reason}; the copy is {copy}"
MESSAGE_NOT_COPIED = "{config} cannot be copied aside: {reason}"
MESSAGE_LIST_FAILED = "{listing} failed before {step}: {reason}"
MESSAGE_LOCK_EXISTS = "{lock} exists"
#: The `<damage>` of a damaging write: the keys named as § Data "Prior settings" states, several joined with `, `.
DAMAGE_UNREADABLE = "git cannot read {config} after it: {reason}"
DAMAGE_MISSING = "the prior setting {keys} is missing after it"
DAMAGE_OTHER_VALUE = "the prior setting {keys} holds another value after it"
MESSAGE_PATH_FAILED = "{path}: {reason}"
MESSAGE_RECORD = "{path} is not a readable install-mode record: {problem}"
MESSAGE_CHAIN_RECORD = "{path} is not a readable hook chain record: {problem}"
#: #229 design C2 `probe`, its table of what a candidate did.
DID_NOT_FOUND = "not found on PATH"
DID_STORE_ALIAS = "{path} is the Microsoft Store alias"
DID_NOT_STARTED = "{path} could not start: {reason}"
DID_TIMED_OUT = "{path} did not finish within {bound} seconds"
DID_RUNS = "{path} runs Python {version}"
DID_TOO_OLD = f"{{path}} runs Python {{version}}, older than {FLOOR_TEXT}"
DID_EXITED = "{path} exited {status}{said}"
DID_NO_VERSION = "{path} printed {output}, not a Python version"
#: What a `DID_NO_VERSION` names where the candidate printed nothing at all.
PRINTED_NOTHING = "nothing"
#: The tail naming what a child printed on standard error, where it printed anything.
SAID = ": {errors}"
#: #229 design § Error handling, no working candidate: each candidate's `<name>: <did>`, joined with `; `.
CANDIDATE_REASON = "{name}: {did}"
REASONS_SEPARATOR = "; "
NO_COMMAND = f"no Python command on this PATH runs Python {FLOOR_TEXT} or later"
MESSAGE_NO_COMMAND = f"{NO_COMMAND}: {{reasons}}"
#: #229 design § Error handling, the record read fails (session start only).
MESSAGE_RECORD_READ = "{step} exited {status}{said}"
#: #229 design C4: the command line's last line in both modes, in the form of the `core.hooksPath` and `push.default`
#: lines (AC-1.3).
LINE_COMMAND = f"{RECORD_KEY}: set the local value to {{command}}, the command the git hooks start with"
SESSION_REPAIRED_TO = "GIT HOOKS: set the local core.hooksPath to {directory}"
SESSION_REPAIRED = SESSION_REPAIRED_TO.format(directory=HOOKS_DIR_NAME)
NO_VALUE_SET = "; no value was set"
SESSION_NO_VALUE = f"{SESSION_REPAIRED}{NO_VALUE_SET}"
SESSION_ALSO_CHAINS = "GIT HOOKS: {directory} also chains {names}"
SESSION_FAILED = "GIT HOOKS NOT ENABLED: {reason}. Run: {command}"
#: #229 design C4 `_reselect` and § Error handling: the session start's hook-command lines (AC-3.2, AC-3.3).
SESSION_COMMAND_SET = f"GIT HOOKS: set the local {RECORD_KEY} to {{command}}, the command the git hooks start with"
SESSION_NO_COMMAND = (
    f"GIT HOOKS CANNOT RUN: {NO_COMMAND} ({{reasons}}); every commit and push fails until one of them runs Python "
    f"{FLOOR_TEXT} or later"
)
SETUP_COMMAND_IN_TOP = f"python {INSTALLED_DIR_NAME}/{PROGRAM}"
SETUP_COMMAND_ELSEWHERE = "python {path}"
QUOTED = '"{text}"'
OPTION_SESSION_START = "--session-start"
DEST_SESSION_START = "session_start"
OPTION_HOOK_SOURCE = "--hook-source"
DEST_HOOK_SOURCE = "hook_source"
METAVAR_HOOK_SOURCE = "DIR"
HOOK_SOURCE_PLACEHOLDER = "<staging>/templates/githooks"
#: What a no-commit install's setup command adds: the option and the release export's hook directory.
HOOK_SOURCE_ARGUMENTS = f" {OPTION_HOOK_SOURCE} {HOOK_SOURCE_PLACEHOLDER}"
MESSAGE_NO_SOURCE = f"this is a no-commit install: run {SETUP_COMMAND_IN_TOP}{HOOK_SOURCE_ARGUMENTS}"


# --- Errors ---------------------------------------------------------------------------------------------------------


class SetupHooksError(Exception):
    """A refusal or a failure of the setup step: the base of every error this module raises.

    ``details`` holds one line per problem, the message itself when there is one, as ``InstallerError`` holds them,
    so the installer raises it again as ``InstallerError(message=error.message, details=error.details)``."""

    def __init__(self, message: str, details: Optional[Sequence[str]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: Tuple[str, ...] = tuple(details) if details else (message,)

    def stderr_line(self) -> str:
        """The line the command line writes on standard error for this error."""
        return self.message


class NotAWorkTreeError(SetupHooksError):
    """`git rev-parse` names no work tree or no common directory for the directory it ran in."""


class NoHooksDirectoryError(SetupHooksError):
    """The work tree holds no `.githooks` directory (UB-8)."""


class ModeRecordError(SetupHooksError):
    """The install-mode record is not readable, not a JSON object, or its `mode` is not one of `MODES` (UB-10)."""


class GitWriteError(SetupHooksError):
    """A local write of `<common>/config` that git refused or that was a damaging write (#229 design C3):
    `git config --local core.hooksPath <value>` (AC-2.2), or a no-commit install's `git config --local push.default
    nothing` (#176 AC-3). The message names the write. After a refused write (a non-zero exit, which changed nothing)
    it holds git's error, `restored` is false and `copy` None, and no copy is kept. After a damaging write it names the
    damage, then the restore of the config file from the copy, or the restore's failure and the copy; `restored` says
    whether the restore succeeded, and `copy` is the path of the copy kept (#229 AC-4.2)."""

    def __init__(
        self,
        message: str,
        restored: bool = False,
        copy: Optional[Path] = None,
        details: Optional[Sequence[str]] = None,
    ) -> None:
        super().__init__(message=message, details=details)
        self.restored = restored
        self.copy = copy


class PushDefaultError(SetupHooksError):
    """After the write of the local `push.default nothing`, the local value read back is another one, or the read exits
    non-zero (#176 AC-3); the message names `push.default` and what the read gave."""


class NoHookSourceError(SetupHooksError):
    """A no-commit install's command line without `--hook-source`, or a `DIR/pre-commit` or `DIR/pre-push` that is
    not a file (#179 AC-1.7)."""


class NoFrameworkHooksError(SetupHooksError):
    """The framework hook directory's `pre-commit` or `pre-push` is not a file, so the session-start repair of a
    no-commit install writes nothing (#179 AC-5.3)."""


class WorktreeValueError(SetupHooksError):
    """The effective value before any write has the `worktree` scope, which no local value outranks (#179 AC-1.8,
    AC-5.5, DL-016); its line is its message alone."""


class NotEffectiveError(SetupHooksError):
    """After the write, the effective value still does not resolve to the directory written: a scope that outranks the
    local one holds another value (AC-1.4, DL-006; #179 AC-1.4). The message names that value and its scope;
    `written` is the local value the write set."""

    def __init__(self, message: str, written: str = HOOKS_DIR_NAME, details: Optional[Sequence[str]] = None) -> None:
        super().__init__(message=message, details=details)
        self.written = written

    def stderr_line(self) -> str:
        return f"{self.message}{MESSAGE_OUTRANKS.format(value=self.written)}"


class NoHookCommandError(SetupHooksError):
    """No candidate of `HOOK_COMMANDS` is a working candidate (#229 AC-3.1, design C2 `select_command`, DL-017): the
    message is `MESSAGE_NO_COMMAND`, joining every candidate's `<name>: <did>`, so it reaches `install`'s reasons after
    `framework_installer.commands.naming_written` wraps it; `details` holds those lines, one per candidate, in the order
    of `HOOK_COMMANDS`."""


# --- The git runner (Strategy; the signature of `framework_installer.git.IsolatedGit.run`) --------------------------


class GitAnswer(Protocol):
    """One git call's exit status, its standard output and its standard error as text, all read-only, so the frozen
    `framework_installer.git.GitResult` satisfies it."""

    @property
    def returncode(self) -> int: ...

    @property
    def output(self) -> bytes: ...

    @property
    def errors(self) -> str: ...


class GitRunner(Protocol):
    """Runs one git call of `arguments` (the subcommand and its arguments, after the program), named `step` in an
    error. `LocalGit` and `framework_installer.git.ProjectGit` satisfy it."""

    def run(self, *, step: str, arguments: Sequence[str]) -> GitAnswer: ...


@dataclass(frozen=True)
class GitReply:
    """`LocalGit`'s answer: the exit status, standard output, and standard error folded to one line."""

    returncode: int
    output: bytes
    errors: str


def _reason(*, error: OSError) -> str:
    """The short text of an OS failure: its strerror when it has one, else its message."""
    return error.strerror or str(error) or type(error).__name__


def _folded(*, data: bytes) -> str:
    """`data` as text, its whitespace folded to single spaces (as `framework_installer.git` folds git's errors)."""
    return " ".join(data.decode(encoding=TEXT_ENCODING, errors=ERRORS_DECODE_ERRORS).split())


def _decoded(*, data: bytes) -> str:
    return data.decode(encoding=TEXT_ENCODING, errors=VALUE_DECODE_ERRORS)


def local_git_env() -> Dict[str, str]:
    """This process's environment without `GIT_LOCAL_ENV` and the `GIT_CONFIG_KEY_*` and `GIT_CONFIG_VALUE_*` pairs: a
    mapping for the one child. `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` pass through."""
    return {
        key: value
        for key, value in os.environ.items()
        if key not in GIT_LOCAL_ENV and not key.startswith(GIT_CONFIG_PAIR_PREFIXES)
    }


def run_child(
    *, argv: Sequence[str], timeout: float, cwd: Optional[Path] = None, env: Optional[Mapping[str, str]] = None
) -> subprocess.CompletedProcess[bytes]:
    """One child of this module, the one place it starts a process: `argv` with no shell, from `cwd` (this process's
    working directory where None), in `env` (this process's environment where None), its standard input the null
    device, both streams captured as bytes, bounded by `timeout`. `subprocess.run`'s `OSError` and `TimeoutExpired`
    propagate."""
    return subprocess.run(  # nosec B603  # a fixed argument list, no shell: git, or a probe of an absolute path
        args=list(argv),
        cwd=None if cwd is None else str(cwd),
        env=None if env is None else dict(env),
        capture_output=True,
        stdin=subprocess.DEVNULL,
        check=False,
        timeout=timeout,
    )


class LocalGit:
    """git run from `root` with an argument list and no shell, its standard input closed, each call bounded by
    `GIT_TIMEOUT_SECONDS`, in the environment of `local_git_env`."""

    def __init__(self, *, root: Path) -> None:
        self.root = root

    def run(self, *, step: str, arguments: Sequence[str]) -> GitReply:
        """One call (`run_child`); a git that cannot start or does not finish raises `SetupHooksError` naming `step`."""
        try:
            completed = run_child(
                argv=(GIT_PROGRAM, *arguments), timeout=GIT_TIMEOUT_SECONDS, cwd=self.root, env=local_git_env()
            )
        except subprocess.TimeoutExpired:
            raise SetupHooksError(message=f"{step} did not finish within {GIT_TIMEOUT_SECONDS} seconds") from None
        except OSError as error:
            raise SetupHooksError(message=f"{step} could not run: {_reason(error=error)}") from None
        return GitReply(returncode=completed.returncode, output=completed.stdout, errors=_folded(data=completed.stderr))


def _failure(*, step: str, answer: GitAnswer) -> str:
    """`step`, git's exit status and git's standard error when it printed one."""
    said = f": {answer.errors}" if answer.errors else ""
    return f"{step} exited {answer.returncode}{said}"


def _one_line(*, step: str, output: bytes) -> str:
    """The one line `step` printed, without its line end; an empty answer raises naming `step`."""
    text = _decoded(data=output)
    if text.endswith(LINE_END):
        text = text[: -len(LINE_END)]
    if not text:
        raise SetupHooksError(message=f"{step} printed nothing")
    return text


def work_tree_top(*, git: GitRunner) -> Path:
    """The top level `rev-parse --show-toplevel` names; outside a work tree it raises `NotAWorkTreeError`."""
    answer = git.run(step=STEP_TOP_LEVEL, arguments=REV_PARSE_TOP_LEVEL)
    if answer.returncode != GIT_SUCCESS:
        raise NotAWorkTreeError(message=_failure(step=STEP_TOP_LEVEL, answer=answer))
    return Path(_one_line(step=STEP_TOP_LEVEL, output=answer.output))


def common_dir(*, root: Path, git: GitRunner) -> Path:
    """The directory `rev-parse --git-common-dir` names, resolved: a relative answer is relative to `root`, the
    directory git ran in (`framework_update_check.common_git_dir`)."""
    answer = git.run(step=STEP_COMMON_DIR, arguments=REV_PARSE_COMMON_DIR)
    if answer.returncode != GIT_SUCCESS:
        raise NotAWorkTreeError(message=_failure(step=STEP_COMMON_DIR, answer=answer))
    common = Path(_one_line(step=STEP_COMMON_DIR, output=answer.output))
    return (common if common.is_absolute() else root / common).resolve()


# --- The effective value (design C2 `effective`, `resolves`) --------------------------------------------------------


@dataclass(frozen=True)
class ScopedValue:
    """One `core.hooksPath` value and the scope git read it from (`system`, `global`, `local`, `worktree`)."""

    scope: str
    value: str


def _entries(*, output: bytes) -> List[ScopedValue]:
    """The `scope NUL value NUL` entries of one `-z --show-scope` read, in git's order; any other output raises."""
    pieces = output[: -len(ENTRY_SEPARATOR)].split(sep=ENTRY_SEPARATOR)
    if not output.endswith(ENTRY_SEPARATOR) or len(pieces) % 2:
        raise SetupHooksError(message=f"{STEP_READ} printed {output!r}, which is not scope NUL value NUL entries")
    return [
        ScopedValue(scope=_decoded(data=scope), value=_decoded(data=value))
        for scope, value in zip(pieces[0::2], pieces[1::2])
    ]


def listing(*, git: GitRunner) -> List[ScopedValue]:
    """Every `core.hooksPath` value git lists, in its order (system, global, local, worktree; git-scm git-config,
    FILES), `~` expanded as git expands it (`--type=path`); none when no scope sets the key (git exits 1 with no
    output). Any other answer raises `SetupHooksError` naming git's error."""
    answer = git.run(step=STEP_READ, arguments=READ_HOOKS_PATH)
    if answer.returncode == GIT_KEY_ABSENT and not answer.output:
        return []
    if answer.returncode != GIT_SUCCESS:
        raise SetupHooksError(message=_failure(step=STEP_READ, answer=answer))
    return _entries(output=answer.output)


def effective(*, git: GitRunner) -> Optional[ScopedValue]:
    """The effective `core.hooksPath`: the last value git lists, since the last value found takes precedence (git-scm
    git-config, FILES); None when no scope sets it."""
    values = listing(git=git)
    return values[-1] if values else None


def resolves(*, top: Path, value: Optional[str], hooks: Path) -> bool:
    """Whether `value`, read from the work tree's top level `top` (where git runs hooks, githooks), names the
    directory `hooks`: the work tree's own `.githooks`, or a no-commit install's framework hook directory (#179 design
    C4). False for None and where `hooks` is not a directory, else the resolved paths compared as `Path` values, which
    ignore case on Windows. A value no path can be made of names no directory."""
    if value is None or not hooks.is_dir():
        return False
    try:
        return (top / value).resolve() == hooks.resolve()
    except (OSError, RuntimeError, ValueError):
        return False


def _value_of(*, scoped: Optional[ScopedValue]) -> Optional[str]:
    return None if scoped is None else scoped.value


# --- The records (design C2 `no_commit`, install_mode.py's reader; #179 design C1's chain record grammar) ------------


def _record_data(*, path: Path, refusal: Type[SetupHooksError], message: str) -> Optional[bytes]:
    """The bytes of the record at `path`; None where there is none. One that cannot be read raises `refusal` with
    `message` naming it."""
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as error:
        problem = f"it cannot be read: {_reason(error=error)}"
        raise refusal(message=message.format(path=path, problem=problem)) from None


def _record_document(*, data: bytes, path: Path, refusal: Type[SetupHooksError], message: str) -> object:
    """The record's bytes parsed as UTF-8 JSON; a refusal names the record and never chains the decode error."""
    try:
        text = data.decode(encoding=TEXT_ENCODING)
    except UnicodeDecodeError:
        raise refusal(message=message.format(path=path, problem="not UTF-8 text")) from None
    try:
        return json.loads(s=text)
    except json.JSONDecodeError as error:
        problem = f"not valid JSON: {error.msg} at line {error.lineno}, column {error.colno}"
    except (ValueError, RecursionError) as error:
        problem = f"not valid JSON: {type(error).__name__}"
    raise refusal(message=message.format(path=path, problem=problem))


def _record_object(*, path: Path, refusal: Type[SetupHooksError], message: str) -> Optional[Dict[str, object]]:
    """The one JSON object the record at `path` holds; None where there is no record. A record that cannot be read,
    is not UTF-8 JSON or is not an object raises `refusal` with `message` naming it."""
    data = _record_data(path=path, refusal=refusal, message=message)
    if data is None:
        return None
    document = _record_document(data=data, path=path, refusal=refusal, message=message)
    if not isinstance(document, dict):
        raise refusal(message=message.format(path=path, problem="it holds no JSON object"))
    return document


def recorded_mode(*, common: Path) -> Optional[str]:
    """The `mode` of `<common>/framework-install-mode.json`; None when there is no record. A record that cannot be
    read, is not UTF-8 JSON, is not an object, or whose `mode` is not one of `MODES` raises `ModeRecordError`."""
    path = common / RECORD_FILENAME
    document = _record_object(path=path, refusal=ModeRecordError, message=MESSAGE_RECORD)
    if document is None:
        return None
    mode = document.get(FIELD_MODE)
    if not isinstance(mode, str) or mode not in MODES:
        problem = f"its {FIELD_MODE} must be one of {', '.join(MODES)}, not {mode!r}"
        raise ModeRecordError(message=MESSAGE_RECORD.format(path=path, problem=problem))
    return mode


def no_commit(*, common: Path) -> bool:
    """Whether the clone whose git common directory is `common` is a no-commit install (UB-10, DL-003): False with no
    record, else the record's `mode == "no-commit"`, every other member ignored."""
    return recorded_mode(common=common) == MODE_NO_COMMIT


def read_chain(*, common: Path) -> Optional[str]:
    """The value `<common>/framework-hooks-chain.json` records (#179 design C1's grammar): None where there is no
    record or its `value` is null. A record that cannot be read, is not UTF-8 JSON, is not an object, or whose `scope`
    or `value` is neither a string nor null raises `SetupHooksError` naming it."""
    path = common / CHAIN_RECORD_FILENAME
    document = _record_object(path=path, refusal=SetupHooksError, message=MESSAGE_CHAIN_RECORD)
    if document is None:
        return None
    for field in CHAIN_FIELDS:
        member = document.get(field)
        if member is not None and not isinstance(member, str):
            problem = f"its {field} must be a string or null, not {member!r}"
            raise SetupHooksError(message=MESSAGE_CHAIN_RECORD.format(path=path, problem=problem))
    value = document.get(FIELD_VALUE)
    return value if isinstance(value, str) else None


def _remove_quietly(*, path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass


def _write_all(*, descriptor: int, data: bytes) -> None:
    """Every byte of `data` to `descriptor`: `os.write` may write fewer bytes than it is given."""
    rest = data
    while rest:
        written = os.write(descriptor, rest)
        rest = rest[written:]


def _fill(*, descriptor: int, data: bytes) -> None:
    """Write `data` to `descriptor`, flush it to the disk, and close it."""
    try:
        _write_all(descriptor=descriptor, data=data)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _replace(*, temporary: str, path: Path) -> None:
    """`os.replace` of `temporary` onto `path`, retried after a short pause on `PermissionError`, as
    `framework_settings._replace` retries it: on Windows the replace is refused while another process holds the target
    open (CPython issue 90161), which passes. The last attempt's error propagates."""
    for attempt in range(1, REPLACE_ATTEMPTS):
        try:
            os.replace(src=temporary, dst=str(path))
            return
        except PermissionError:
            time.sleep(REPLACE_PAUSE_SECONDS * attempt)
    os.replace(src=temporary, dst=str(path))


def _write_atomically(*, path: Path, data: bytes) -> None:
    """`data` into `path` as `framework_settings.write_atomically` writes, in this module's copy: a `tempfile.mkstemp`
    file beside it, fsync, close and `_replace`; a failure removes the temporary file and raises `SetupHooksError`
    naming `path`."""
    try:
        descriptor, temporary = tempfile.mkstemp(prefix=TEMPORARY_PREFIX, suffix=TEMPORARY_SUFFIX, dir=str(path.parent))
    except OSError as error:
        raise SetupHooksError(message=MESSAGE_PATH_FAILED.format(path=path, reason=_reason(error=error))) from None
    try:
        _fill(descriptor=descriptor, data=data)
        _replace(temporary=temporary, path=path)
    except OSError as error:
        _remove_quietly(path=Path(temporary))
        raise SetupHooksError(message=MESSAGE_PATH_FAILED.format(path=path, reason=_reason(error=error))) from None
    except BaseException:
        _remove_quietly(path=Path(temporary))
        raise


def write_chain(*, common: Path, replaced: Optional[ScopedValue]) -> None:
    """The chain record `<common>/framework-hooks-chain.json` (#179 AC-1.2, AC-5.2): one JSON object holding the
    scope and value of `replaced`, null for both where no value was set, with indent 2 and a line feed, as
    `install_mode` writes its record; written atomically. A failure raises `SetupHooksError` naming the record."""
    document = {
        FIELD_SCOPE: None if replaced is None else replaced.scope,
        FIELD_VALUE: None if replaced is None else replaced.value,
    }
    text = json.dumps(obj=document, indent=JSON_INDENT) + LINE_END
    _write_atomically(path=common / CHAIN_RECORD_FILENAME, data=text.encode(encoding=TEXT_ENCODING))


# --- The chained directory and the mirror names (#179 design C2 step 1, C4) -----------------------------------------


def chained_directory(*, top: Path, common: Path, value: Optional[str]) -> Optional[Path]:
    """The directory whose hooks the framework hooks chain (#179 design C2 step 1, this module's copy of the hook
    program's rule, held to its answers by `test_both_chained_directory_rules_agree`): `<common>/hooks` where no value
    is recorded (None); None for an empty value, which names no directory, so nothing is chained (DL-017); else the
    value, joined to `top` where it is relative."""
    if value is None:
        return common / DEFAULT_HOOKS_DIR_NAME
    if not value:
        return None
    return top / value


def _is_file(*, path: Path) -> bool:
    """Whether `path` is a file; a path the OS cannot name is none."""
    try:
        return path.is_file()
    except (OSError, ValueError):
        return False


def mirror_names(*, chained: Optional[Path], hooks: Optional[Path] = None) -> Tuple[str, ...]:
    """The githooks names other than `pre-commit` and `pre-push` that `chained` holds as a file, in githooks order
    (#179 AC-1.9, AC-5.6, DL-012): none where nothing is chained; with `hooks` given, only those that `hooks` does not
    hold as a file."""
    if chained is None:
        return ()
    return tuple(
        name
        for name in GITHOOKS_NAMES
        if name not in HOOK_NAMES
        and _is_file(path=chained / name)
        and (hooks is None or not _is_file(path=hooks / name))
    )


def _chained(*, root: Path, common: Path, before: Optional[ScopedValue], kept: bool) -> Optional[Path]:
    """The chained directory of this run (#179 design C4 step 3.3): the one the effective value `before` names where
    it is replaced, else (`kept`, it already resolves to the framework hook directory) the one the chain record
    names."""
    value = read_chain(common=common) if kept else _value_of(scoped=before)
    return chained_directory(top=root, common=common, value=value)


def _require_hooks(*, directory: Path, refusal: Type[SetupHooksError]) -> None:
    """`<directory>/pre-commit` and `<directory>/pre-push`: the first that is not a file raises `refusal` naming it."""
    for name in HOOK_NAMES:
        path = directory / name
        if not path.is_file():
            raise refusal(message=MESSAGE_NOT_A_FILE.format(path=path))


def _refuse_worktree(*, before: Optional[ScopedValue]) -> None:
    """A `worktree`-scope effective value, which no local value outranks, raises `WorktreeValueError` naming it
    (#179 AC-1.8, AC-5.5, DL-014)."""
    if before is not None and before.scope == SCOPE_WORKTREE:
        raise WorktreeValueError(message=MESSAGE_WORKTREE.format(value=before.value))


def _make_directory(*, path: Path) -> None:
    """`path` made a directory where it is none; a failure raises naming it."""
    try:
        path.mkdir(exist_ok=True)
    except OSError as error:
        raise SetupHooksError(message=MESSAGE_PATH_FAILED.format(path=path, reason=_reason(error=error))) from None


def _copy(*, source: Path, target: Path, keep_mode: bool) -> None:
    """`source`'s bytes into `target`, replacing what is there, and with `keep_mode` its mode too, as `shutil.copy`
    copies, except that a directory at `target` is refused rather than copied into; a failure raises naming
    `target`."""
    try:
        shutil.copyfile(src=source, dst=target)
        if keep_mode:
            shutil.copymode(src=source, dst=target)
    except OSError as error:
        raise SetupHooksError(message=MESSAGE_PATH_FAILED.format(path=target, reason=_reason(error=error))) from None


# --- The guarded config write (#229 design C3, § Data "The copy" and "Prior settings") ------------------------------


def _answer(*, git: GitRunner, step: str, arguments: Sequence[str]) -> GitAnswer:
    """One git call of the guarded write. A runner that raises (a `LocalGit` or `framework_installer.git.ProjectGit`
    whose git cannot start or does not finish) counts as a git call that exited non-zero, `RUNNER_RAISED`, its message
    as git's error (#229 design C3)."""
    try:
        return git.run(step=step, arguments=arguments)
    except Exception as error:  # every runner's own error class: this module's and the installer's
        return GitReply(returncode=RUNNER_RAISED, output=b"", errors=str(error) or type(error).__name__)


def _git_error(*, answer: GitAnswer) -> str:
    """git's error, or `exit status <n>` where it printed none."""
    return answer.errors or REASON_EXIT_STATUS.format(status=answer.returncode)


def _written_key(*, arguments: Sequence[str]) -> str:
    """The key a `git config` write of `arguments` sets: its first argument after the subcommand that is no option; a
    write naming none raises `SetupHooksError` naming it."""
    for argument in arguments[1:]:
        if not argument.startswith(OPTION_PREFIX):
            return argument
    raise SetupHooksError(message=f"{step_name(arguments=arguments)} names no key")


def prior_settings(*, output: bytes, written: str) -> Dict[str, Counter[Optional[str]]]:
    """The entries a `git config --local --list -z` printed (`key LF value NUL`, or `key NUL` for a key with no value,
    whose value is None), each key's values counted as a multiset, less every entry whose key equals `written`
    compared without case (#229 design § Data "Prior settings")."""
    settings: Dict[str, Counter[Optional[str]]] = {}
    for entry in output.split(sep=SETTING_TERMINATOR):
        if not entry:
            continue
        key, separator, value = _decoded(data=entry).partition(SETTING_KEY_END)
        if key.lower() != written.lower():
            settings.setdefault(key, Counter())[value if separator else None] += 1
    return settings


def masked_key(*, key: str) -> str:
    """`key` as a failure names it: `<first>.*.<last>` for a key of three or more dot-separated parts, so no
    subsection and no value is named (`remote.*.url`, `url.*.insteadof`); a key of two parts whole."""
    parts = key.split(sep=KEY_SEPARATOR)
    if len(parts) < MASKED_PARTS:
        return key
    return KEY_SEPARATOR.join((parts[0], MASKED_SUBSECTION, parts[-1]))


def _named_keys(*, keys: Iterable[str]) -> str:
    """The masked names of `keys`, each once, sorted and joined with `, `."""
    return NAMES_SEPARATOR.join(sorted({masked_key(key=key) for key in keys}))


def changed_settings(
    *, before: Dict[str, Counter[Optional[str]]], after: Dict[str, Counter[Optional[str]]]
) -> Optional[str]:
    """The damage of the prior settings `before`, judged against `after` (#229 design § Data "Prior settings"): a key
    of `before` that `after` does not hold is missing, one that `after` holds with other values holds another value;
    None where neither applies, else the damage texts of § Error handling, joined with `, `."""
    missing = [key for key in before if key not in after]
    other = [key for key in before if key in after and after[key] != before[key]]
    damages: List[str] = []
    if missing:
        damages.append(DAMAGE_MISSING.format(keys=_named_keys(keys=missing)))
    if other:
        damages.append(DAMAGE_OTHER_VALUE.format(keys=_named_keys(keys=other)))
    return NAMES_SEPARATOR.join(damages) if damages else None


def _copy_aside(*, config: Path) -> Tuple[Path, int]:
    """#229 design C3 step 1: `config`'s bytes and mode read, then copied into a new `config.framework-backup-*` beside
    it (`tempfile.mkstemp`), flushed to the disk and closed; the copy's path and the mode. A failure removes any copy
    it made, as `_write_atomically` removes its temporary file, and raises `SetupHooksError` naming `config` and the
    reason."""
    try:
        data = config.read_bytes()
        mode = config.stat().st_mode
        descriptor, name = tempfile.mkstemp(prefix=BACKUP_PREFIX, dir=str(config.parent))
    except OSError as error:
        raise SetupHooksError(message=MESSAGE_NOT_COPIED.format(config=config, reason=_reason(error=error))) from None
    copy = Path(name)
    try:
        _fill(descriptor=descriptor, data=data)
    except OSError as error:
        _remove_quietly(path=copy)
        raise SetupHooksError(message=MESSAGE_NOT_COPIED.format(config=config, reason=_reason(error=error))) from None
    except BaseException:
        _remove_quietly(path=copy)
        raise
    return copy, mode


def _listed(*, git: GitRunner, step: str, written: str) -> Dict[str, Counter[Optional[str]]]:
    """#229 design C3 step 2: the prior settings before the write `step` sets `written`; a listing that exits non-zero
    raises `SetupHooksError` naming the listing, the write and git's error."""
    answer = _answer(git=git, step=STEP_LIST_LOCAL, arguments=LIST_LOCAL)
    if answer.returncode != GIT_SUCCESS:
        reason = _git_error(answer=answer)
        raise SetupHooksError(message=MESSAGE_LIST_FAILED.format(listing=STEP_LIST_LOCAL, step=step, reason=reason))
    return prior_settings(output=answer.output, written=written)


def _damage(*, git: GitRunner, config: Path, written: str, before: Dict[str, Counter[Optional[str]]]) -> Optional[str]:
    """#229 design C3 step 4, the first that applies: a listing after the write that exits non-zero, naming `config`
    and git's error; else the prior settings of `before` missing or holding another value (`changed_settings`); None
    where the write did no damage."""
    answer = _answer(git=git, step=STEP_LIST_LOCAL, arguments=LIST_LOCAL)
    if answer.returncode != GIT_SUCCESS:
        return DAMAGE_UNREADABLE.format(config=config, reason=_git_error(answer=answer))
    return changed_settings(before=before, after=prior_settings(output=answer.output, written=written))


def _take_lock(*, lock: Path) -> int:
    """#229 design C3 `_restore` step 1: `lock` created exclusively (`LOCK_FLAGS`, `LOCK_MODE`), its descriptor; while
    another writer holds it, retried `REPLACE_ATTEMPTS` times, pausing as `_replace` pauses. The last
    `FileExistsError`, or any other failure, raises `SetupHooksError` naming the reason; a lock not taken is never
    removed."""
    for attempt in range(1, REPLACE_ATTEMPTS + 1):
        try:
            return os.open(path=str(lock), flags=LOCK_FLAGS, mode=LOCK_MODE)
        except FileExistsError:
            if attempt < REPLACE_ATTEMPTS:
                time.sleep(REPLACE_PAUSE_SECONDS * attempt)
        except OSError as error:
            raise SetupHooksError(message=_reason(error=error)) from None
    raise SetupHooksError(message=MESSAGE_LOCK_EXISTS.format(lock=lock))


def _drop_lock(*, lock: Path, descriptor: Optional[int]) -> None:
    """#229 design C3 `_restore` step 4: the lock's `descriptor` closed where it is still open, the lock made `0o600`
    (on Windows a read-only file cannot be removed) and removed, each quietly."""
    if descriptor is not None:
        try:
            os.close(fd=descriptor)
        except OSError:
            pass
    try:
        lock.chmod(mode=LOCK_MODE)
    except OSError:
        pass
    _remove_quietly(path=lock)


def _restore(*, config: Path, copy: Path, mode: int) -> None:
    """The copy's bytes written back into `config` as git writes its own config file (git `lockfile.h`, `config.c`;
    #229 design C3 `_restore`): `<config>.lock` taken (`_take_lock`), made `stat.S_IMODE(mode)` as git's `config.c`
    chmods its lock, filled (`_fill`: write all, fsync, close), then renamed over `config` (`_replace`), so no git
    writer interleaves and no reader sees a half-written file. A failure after the lock was taken drops it
    (`_drop_lock`); every failure raises `SetupHooksError` naming the reason."""
    try:
        data = copy.read_bytes()
    except OSError as error:
        raise SetupHooksError(message=_reason(error=error)) from None
    lock = config.with_name(name=f"{config.name}{LOCK_SUFFIX}")
    descriptor = _take_lock(lock=lock)
    open_descriptor: Optional[int] = descriptor
    try:
        lock.chmod(mode=stat.S_IMODE(mode))
        open_descriptor = None  # `_fill` closes it, whether it succeeds or not
        _fill(descriptor=descriptor, data=data)
        _replace(temporary=str(lock), path=config)
    except OSError as error:
        _drop_lock(lock=lock, descriptor=open_descriptor)
        raise SetupHooksError(message=_reason(error=error)) from None
    except BaseException:
        _drop_lock(lock=lock, descriptor=open_descriptor)
        raise


def _restored_error(*, step: str, damage: str, config: Path, copy: Path, mode: int) -> GitWriteError:
    """#229 design C3 step 6: `config` restored from `copy` (`_restore`), and the `GitWriteError` of the damaging write
    `step`, naming `damage` and the restore (`MESSAGE_RESTORED`, `restored` true) or its failure and the copy
    (`MESSAGE_RESTORE_FAILED`, `restored` false); `copy` is kept either way."""
    try:
        _restore(config=config, copy=copy, mode=mode)
    except SetupHooksError as error:
        message = MESSAGE_RESTORE_FAILED.format(
            step=step, damage=damage, config=config, reason=error.message, copy=copy
        )
        return GitWriteError(message=message, restored=False, copy=copy)
    message = MESSAGE_RESTORED.format(step=step, damage=damage, config=config, copy=copy)
    return GitWriteError(message=message, restored=True, copy=copy)


# --- The selection and the record (#229 design C2, § Data "The record") --------------------------------------------


def _is_executable(*, path: Path) -> bool:
    """Whether this process may execute `path`, as `shutil.which` judges it (`os.access` with `os.X_OK`)."""
    return os.access(path=path, mode=os.X_OK)


def find_command(*, name: str, search_path: str, windows: bool) -> Optional[str]:
    """The program `name` on `search_path`, a `PATH` value split on `os.pathsep`, its entries in order, every entry
    that is not absolute skipped, so the working directory is never searched (Microsoft Learn
    `NeedCurrentDirectoryForExePathW`). Under the Windows rules (`windows`), the first `<entry>/<name>.exe` that is a
    file, or `<entry>/<name>` where the name ends in `.exe`, compared without case: this module's copy of the hook
    program's `path_lookup` (`templates/githooks/pre-commit`), held to its answers by `test/test_git_hooks.py`
    `test_both_path_lookups_agree`. Otherwise, the first `<entry>/<name>` that is a file this process may execute.
    None where there is none."""
    file_name = name
    if windows and not name.lower().endswith(WINDOWS_EXECUTABLE_SUFFIX):
        file_name = f"{name}{WINDOWS_EXECUTABLE_SUFFIX}"
    for entry in search_path.split(sep=os.pathsep):
        directory = Path(entry)
        if not directory.is_absolute():
            continue
        path = directory / file_name
        if _is_file(path=path) and (windows or _is_executable(path=path)):
            return str(path)
    return None


#: The first seam (#229 design C2): how a candidate is found, read at call time, so a test replaces it.
lookup_command: Callable[..., Optional[str]] = find_command


def run_probe(*, program: str) -> subprocess.CompletedProcess[bytes]:
    """The second seam (#229 design C2), read at call time: `program` started as `[program, *PROBE_FLAGS,
    PROBE_SOURCE]` (`run_child`), with no shell, the null device on standard input, both streams captured as bytes,
    bounded by `PROBE_TIMEOUT_SECONDS`. A start that fails raises `OSError`, a probe that does not finish
    `subprocess.TimeoutExpired`."""
    return run_child(argv=(program, *PROBE_FLAGS, PROBE_SOURCE), timeout=PROBE_TIMEOUT_SECONDS)


@dataclass(frozen=True)
class Probe:
    """What one candidate did (#229 design C2 `probe`): its `name`, the `path` it was found at (None where it was not
    found), whether it is `working`, and `did`, the text of the `probe` table."""

    name: str
    path: Optional[str]
    working: bool
    did: str


def _judged(*, path: str, completed: subprocess.CompletedProcess[bytes]) -> Tuple[bool, str]:
    """Whether a probe of `path` that finished as `completed` is working, and what it did, by the last four rows of the
    `probe` table, the first that applies: exit 0 and a `<major>.<minor>` of at least 3.9 works; a version below 3.9
    is older; any other non-zero exit names its status and its standard error folded; an exit 0 with no version names
    what it printed."""
    output = _folded(data=completed.stdout)
    matched = VERSION_PATTERN.fullmatch(string=output)
    if matched is not None:
        major, minor = (int(part) for part in matched.groups())
        version = VERSION_TEXT.format(major=major, minor=minor)
        if (major, minor) < PYTHON_FLOOR:
            return False, DID_TOO_OLD.format(path=path, version=version)
        if completed.returncode == PROBE_SUCCESS:
            return True, DID_RUNS.format(path=path, version=version)
    if completed.returncode != PROBE_SUCCESS:
        errors = _folded(data=completed.stderr)
        said = SAID.format(errors=errors) if errors else ""
        return False, DID_EXITED.format(path=path, status=completed.returncode, said=said)
    return False, DID_NO_VERSION.format(path=path, output=output or PRINTED_NOTHING)


def probe(*, name: str, search_path: str) -> Probe:
    """Candidate `name` classified by the table of #229 design C2 `probe`, the first case that applies: not found by
    `lookup_command` on `search_path` under this OS's rules; found at a path holding `STORE_ALIAS_MARK`, never started;
    `run_probe` raising `OSError` (it could not start) or `subprocess.TimeoutExpired` (it did not finish within
    `PROBE_TIMEOUT_SECONDS`); else as `_judged` judges what it printed and its exit."""
    path = lookup_command(name=name, search_path=search_path, windows=os.name == WINDOWS_OS_NAME)
    if path is None:
        return Probe(name=name, path=None, working=False, did=DID_NOT_FOUND)
    if STORE_ALIAS_MARK in path:
        return Probe(name=name, path=path, working=False, did=DID_STORE_ALIAS.format(path=path))
    try:
        completed = run_probe(program=path)
    except subprocess.TimeoutExpired:
        did = DID_TIMED_OUT.format(path=path, bound=PROBE_TIMEOUT_SECONDS)
        return Probe(name=name, path=path, working=False, did=did)
    except OSError as error:
        did = DID_NOT_STARTED.format(path=path, reason=_reason(error=error))
        return Probe(name=name, path=path, working=False, did=did)
    working, did = _judged(path=path, completed=completed)
    return Probe(name=name, path=path, working=working, did=did)


def process_search_path() -> str:
    """The `PATH` the forms select on: this process's (#229 design C4), empty where it has none."""
    return os.environ.get(PATH_VARIABLE, NO_SEARCH_PATH)


def select_command(*, search_path: str, known: Optional[Mapping[str, Probe]] = None) -> str:
    """The first member of `HOOK_COMMANDS` that is a working candidate on `search_path` (#229 design C2, DL-016):
    each is probed in order, reusing a `Probe` that `known` holds under its name, and none after the first working
    one. Where none works, `NoHookCommandError`, whose message joins every candidate's `<name>: <did>` and whose
    `details` are those lines (DL-017)."""
    probes: List[Probe] = []
    for name in HOOK_COMMANDS:
        reused = None if known is None else known.get(name)
        checked = probe(name=name, search_path=search_path) if reused is None else reused
        if checked.working:
            return name
        probes.append(checked)
    reasons = [CANDIDATE_REASON.format(name=checked.name, did=checked.did) for checked in probes]
    message = MESSAGE_NO_COMMAND.format(reasons=REASONS_SEPARATOR.join(reasons))
    raise NoHookCommandError(message=message, details=reasons)


def read_record(*, git: GitRunner) -> Optional[str]:
    """The recorded command, `git config --local --get framework.gitHookCommand` (#229 design C2; `--get` emits the
    last value), without its line end; None where git exits 1 with no output, the key absent. Any other non-zero exit
    raises `SetupHooksError` naming the read, its status and git's error (`MESSAGE_RECORD_READ`)."""
    answer = git.run(step=STEP_READ_RECORD, arguments=READ_RECORD)
    if answer.returncode == GIT_KEY_ABSENT and not answer.output:
        return None
    if answer.returncode != GIT_SUCCESS:
        said = SAID.format(errors=answer.errors) if answer.errors else ""
        message = MESSAGE_RECORD_READ.format(step=STEP_READ_RECORD, status=answer.returncode, said=said)
        raise SetupHooksError(message=message)
    value = _decoded(data=answer.output)
    return value[: -len(LINE_END)] if value.endswith(LINE_END) else value


def write_record(*, git: GitRunner, common: Path, command: str) -> None:
    """The record written: `git config --local --replace-all framework.gitHookCommand <command>`, guarded in the common
    directory `common` (#229 design C2, C3); a refused or damaging write raises `GitWriteError` naming the write
    (`_write_config`)."""
    _write_config(git=git, common=common, arguments=(*WRITE_RECORD, command))


# --- The setup step (design C2 `enable`; #179 design C4) ------------------------------------------------------------


@dataclass(frozen=True)
class EnableResult:
    """What `enable` did: `skipped` on a no-commit install given no hook source; else the value it replaced (the
    effective value before the write, when that did not resolve) and, in a committed install, the system-scope value
    of the listing and whether `.secrets.baseline` is missing while `.pre-commit-config.yaml` names `detect-secrets`;
    in a no-commit install, the framework hook `directory`, the names it `mirrored`, and whether it set the local
    `push.default` to `nothing` and read it back (`push_default_set`, #176 AC-3); in either mode, the `command` it
    selected and recorded (#229 design C4), None where it skipped."""

    skipped: bool
    replaced: Optional[ScopedValue] = None
    system_value: Optional[str] = None
    baseline_missing: bool = False
    directory: Optional[Path] = None
    mirrored: Tuple[str, ...] = ()
    push_default_set: bool = False
    command: Optional[str] = None


def _hooks_directory(*, root: Path) -> Path:
    """`<root>/.githooks`; where it is not a directory, `NoHooksDirectoryError` naming it (UB-8)."""
    hooks = root / HOOKS_DIR_NAME
    if not hooks.is_dir():
        raise NoHooksDirectoryError(message=MESSAGE_NO_HOOKS.format(path=hooks))
    return hooks


def _write_config(*, git: GitRunner, common: Path, arguments: Sequence[str]) -> None:
    """One local `git config` write of `arguments`, guarded (#229 design C3), the one place every local write passes
    through. In order: `<common>/config` copied aside (`_copy_aside`, step 1); its prior settings listed (`_listed`,
    step 2); the write run (step 3), where a non-zero exit removes the copy and raises `GitWriteError` naming the write
    and git's error, nothing judged or restored; the damage judged (`_damage`, step 4); no damage removes the copy
    (step 5); a damaging write restores the file from the copy and raises `GitWriteError` with `restored` and `copy`
    (`_restored_error`, step 6). A failure of step 1 or 2 removes any copy made, writes nothing and raises
    `SetupHooksError`. A runner that raises counts as a git call that exited non-zero (`_answer`)."""
    step = step_name(arguments=arguments)
    written = _written_key(arguments=arguments)
    config = common / CONFIG_FILE_NAME
    copy, mode = _copy_aside(config=config)
    try:
        before = _listed(git=git, step=step, written=written)
        answer = _answer(git=git, step=step, arguments=arguments)
        if answer.returncode != GIT_SUCCESS:
            raise GitWriteError(message=MESSAGE_WRITE_FAILED.format(step=step, reason=_git_error(answer=answer)))
    except SetupHooksError:
        _remove_quietly(path=copy)
        raise
    damage = _damage(git=git, config=config, written=written, before=before)
    if damage is None:
        _remove_quietly(path=copy)
        return
    raise _restored_error(step=step, damage=damage, config=config, copy=copy, mode=mode)


def write_local(*, git: GitRunner, common: Path, value: str) -> None:
    """The `core.hooksPath` write: `git config --local core.hooksPath <value>` (AC-1.3, UB-6; #179 AC-1.3), guarded
    in the common directory `common` (#229 design C3); a refused or damaging write raises `GitWriteError` naming the
    write (`_write_config`)."""
    _write_config(git=git, common=common, arguments=(*WRITE_LOCAL_HOOKS_PATH, value))


def set_push_default(*, git: GitRunner, common: Path) -> None:
    """A no-commit install's `git config --local push.default nothing`, guarded in the common directory `common` (#229
    design C3), then `git config --local --get push.default`, which must print `nothing` (#176 AC-3, DL-005). A refused
    or damaging write raises `GitWriteError` naming it (`_write_config`); a read that lists no value, exits non-zero or
    prints another value raises `PushDefaultError` naming the read."""
    _write_config(git=git, common=common, arguments=WRITE_LOCAL_PUSH_DEFAULT)
    answer = git.run(step=STEP_READ_PUSH_DEFAULT, arguments=READ_LOCAL_PUSH_DEFAULT)
    if answer.returncode == GIT_KEY_ABSENT and not answer.output:
        message = MESSAGE_UNSET_AFTER_WRITE.format(read=STEP_READ_PUSH_DEFAULT, write=STEP_WRITE_PUSH_DEFAULT)
        raise PushDefaultError(message=message)
    if answer.returncode != GIT_SUCCESS:
        raise PushDefaultError(message=_failure(step=STEP_READ_PUSH_DEFAULT, answer=answer))
    value = _decoded(data=answer.output)
    if value.endswith(LINE_END):
        value = value[: -len(LINE_END)]
    if value != PUSH_DEFAULT_NOTHING:
        message = MESSAGE_READ_BACK_OTHER.format(
            read=STEP_READ_PUSH_DEFAULT, value=value, expected=PUSH_DEFAULT_NOTHING
        )
        raise PushDefaultError(message=message)


def _write_and_verify(*, root: Path, common: Path, git: GitRunner, value: str, hooks: Path) -> None:
    """The write of `value`, guarded in the common directory `common` (`write_local`, #229 design C3), then the value
    read back, which must resolve to `hooks`: one that does not raises `NotEffectiveError` naming the value and its
    scope (AC-1.4, AC-2.2, DL-006; #179 AC-1.4, AC-5.3)."""
    write_local(git=git, common=common, value=value)
    after = effective(git=git)
    if after is None:
        write = step_name(arguments=(*WRITE_LOCAL_HOOKS_PATH, value))
        raise SetupHooksError(message=MESSAGE_UNSET_AFTER_WRITE.format(read=STEP_READ, write=write))
    if not resolves(top=root, value=after.value, hooks=hooks):
        raise NotEffectiveError(message=MESSAGE_STILL.format(value=after.value, scope=after.scope), written=value)


def _add_execute_bits(*, hooks: Path) -> None:
    """The execute bits added to each file in `hooks` (UB-7); a file whose mode cannot be changed raises."""
    for path in hooks.iterdir():
        if not path.is_file():
            continue
        try:
            path.chmod(mode=stat.S_IMODE(path.stat().st_mode) | EXECUTE_BITS)
        except OSError as error:
            raise SetupHooksError(message=f"{path}: its execute bits cannot be set: {_reason(error=error)}") from None


def _system_value(*, values: Sequence[ScopedValue]) -> Optional[str]:
    """The last system-scope value of `values`, the one the system scope gives (UB-8)."""
    system = [scoped.value for scoped in values if scoped.scope == SCOPE_SYSTEM]
    return system[-1] if system else None


def baseline_missing(*, root: Path) -> bool:
    """Whether `<root>/.secrets.baseline` is not a file while `<root>/.pre-commit-config.yaml` names `detect-secrets`
    (UB-8); a config that exists and cannot be read raises."""
    config = root / PRE_COMMIT_CONFIG_NAME
    if (root / BASELINE_NAME).is_file() or not config.is_file():
        return False
    try:
        return DETECT_SECRETS in config.read_bytes()
    except OSError as error:
        raise SetupHooksError(message=f"{config} cannot be read: {_reason(error=error)}") from None


def _enable_committed(*, root: Path, common: Path, git: GitRunner, command: str) -> EnableResult:
    """#209 design C2 `enable` from its step 3, in its order (UB-2): no `.githooks` raises (UB-8); the listing; the
    one write of `.githooks`, guarded in the common directory `common` (AC-1.3; #229 design C3); the value read back,
    which must resolve (AC-1.4); the execute bits where `os.name != "nt"` (UB-7); then what was replaced and the notes'
    conditions (UB-8), and the `command` `enable` selected (#229 design C4)."""
    hooks = _hooks_directory(root=root)
    values = listing(git=git)
    before = values[-1] if values else None
    _write_and_verify(root=root, common=common, git=git, value=HOOKS_DIR_NAME, hooks=hooks)
    if os.name != WINDOWS_OS_NAME:
        _add_execute_bits(hooks=hooks)
    return EnableResult(
        skipped=False,
        replaced=None if resolves(top=root, value=_value_of(scoped=before), hooks=hooks) else before,
        system_value=_system_value(values=values),
        baseline_missing=baseline_missing(root=root),
        command=command,
    )


def _enable_no_commit(*, root: Path, common: Path, git: GitRunner, source: Path, command: str) -> EnableResult:
    """#179 design C4 step 3, in its order, writing only in `common` (AC-1.6): a source hook that is not a file raises
    `NoHookSourceError` (AC-1.7); a `worktree`-scope value raises `WorktreeValueError` (AC-1.8); the framework hook
    directory, made before the effective value is compared with it, so a value naming a deleted directory still keeps
    the chain record (AC-1.5); the chained directory and its mirror names; both copies and the mirror copies, with the
    execute bits where `os.name != "nt"` (AC-1.1, AC-1.9); the chain record where the value is replaced (AC-1.2); the
    absolute local value, read back (AC-1.3, AC-1.4); then the local `push.default nothing`, read back (#176 AC-3);
    both config writes guarded (#229 design C3). The result carries the `command` `enable` selected (#229 design
    C4)."""
    _require_hooks(directory=source, refusal=NoHookSourceError)
    before = effective(git=git)
    _refuse_worktree(before=before)
    hooks = common / FRAMEWORK_HOOKS_DIR_NAME
    _make_directory(path=hooks)
    kept = resolves(top=root, value=_value_of(scoped=before), hooks=hooks)
    mirrored = mirror_names(chained=_chained(root=root, common=common, before=before, kept=kept))
    for name in HOOK_NAMES:
        _copy(source=source / name, target=hooks / name, keep_mode=False)
    for name in mirrored:
        _copy(source=source / HOOK_PRE_COMMIT, target=hooks / name, keep_mode=False)
    if os.name != WINDOWS_OS_NAME:
        _add_execute_bits(hooks=hooks)
    if not kept:
        write_chain(common=common, replaced=before)
    _write_and_verify(root=root, common=common, git=git, value=hooks.as_posix(), hooks=hooks)
    set_push_default(git=git, common=common)
    return EnableResult(
        skipped=False,
        replaced=None if kept else before,
        directory=hooks,
        mirrored=mirrored,
        push_default_set=True,
        command=command,
    )


def enable(*, root: Path, git: GitRunner, hook_source: Optional[Path] = None) -> EnableResult:
    """The setup step proper in the work tree whose top level is `root` (#179 design C4 `enable` and #229 design C4,
    in their order): the common directory; a no-commit install given no `hook_source` returns `skipped`, with no
    selection and no write, the installer's in-process call (UB-3); otherwise the hook command selected on this
    process's `PATH` (`select_command`) before any check or write of either mode, so where no candidate works
    `NoHookCommandError` leaves the config file and the record untouched (#229 AC-3.1); then, given `hook_source`, the
    no-commit placement from it (`_enable_no_commit`), else #209's steps, `hook_source` unread (UB-2); and last the
    record of the selected command (`write_record`), replacing any earlier one (#229 AC-1.1). Every config write is
    guarded in the common directory (#229 design C3)."""
    common = common_dir(root=root, git=git)
    no_commit_install = no_commit(common=common)
    if no_commit_install and hook_source is None:
        return EnableResult(skipped=True)
    command = select_command(search_path=process_search_path())
    if no_commit_install and hook_source is not None:
        result = _enable_no_commit(root=root, common=common, git=git, source=hook_source, command=command)
    else:
        result = _enable_committed(root=root, common=common, git=git, command=command)
    write_record(git=git, common=common, command=command)
    return result


def _replacing(*, line: str, replaced: Optional[ScopedValue]) -> str:
    """`line`, naming the scope and value it replaced when it replaced one."""
    if replaced is None:
        return line
    return LINE_REPLACING.format(line=line, scope=replaced.scope, value=replaced.value)


def _also_chains(*, line: str, names: Sequence[str]) -> str:
    """`line`, naming the mirror copies `names` where there are any (#179 AC-1.9, AC-5.6)."""
    if not names:
        return line
    return LINE_ALSO_CHAINS.format(line=line, names=NAMES_SEPARATOR.join(names))


def _mode_lines(*, result: EnableResult) -> List[str]:
    """The lines of `result`'s install mode (#209 design C2 and #179 design C4, the tables of lines). A no-commit
    install's are the set line, then the `push.default` line where the result set it (#176 AC-3), and no note: a
    replaced system value is chained, not overridden. A committed install's are the set line, then the notes."""
    if result.directory is not None:
        line = _replacing(line=LINE_SET_TO.format(directory=result.directory.as_posix()), replaced=result.replaced)
        no_commit_lines = [_also_chains(line=line, names=result.mirrored)]
        if result.push_default_set:
            no_commit_lines.append(LINE_PUSH_DEFAULT)
        return no_commit_lines
    lines = [_replacing(line=LINE_SET, replaced=result.replaced)]
    if result.system_value is not None:
        lines.append(LINE_SYSTEM_NOTE.format(value=result.system_value))
    if result.baseline_missing:
        lines.append(LINE_BASELINE_NOTE)
    return lines


def command_lines(*, result: EnableResult) -> List[str]:
    """The command line's lines on standard output for `result`: those of its install mode (`_mode_lines`), then, last
    in both modes, `LINE_COMMAND` naming the command it recorded (#229 AC-1.3, design C4). A skipped result, a
    no-commit install without `--hook-source`, raises `NoHookSourceError` (#179 AC-1.7)."""
    if result.skipped:
        raise NoHookSourceError(message=MESSAGE_NO_SOURCE)
    lines = _mode_lines(result=result)
    if result.command is not None:
        lines.append(LINE_COMMAND.format(command=result.command))
    return lines


# --- The gate's form (design C2 `session_start`; #179 design C5) ----------------------------------------------------


def _emit(*, text: str) -> None:
    """One line of the program's output on standard output, as `install_mode` writes its lines."""
    sys.stdout.write(text + LINE_END)


def _quoted(*, text: str) -> str:
    """`text`, in double quotes where it holds whitespace, so the printed command can be pasted."""
    return QUOTED.format(text=text) if any(space in text for space in WHITESPACE) else text


def setup_command(*, top: Optional[Path]) -> str:
    """The command the failure line names: `python scripts/setup_hooks.py` when this program is
    `<top>/scripts/setup_hooks.py`, else `python <its absolute path>`."""
    program = Path(__file__).resolve()
    if top is not None and program == (top / INSTALLED_DIR_NAME / PROGRAM).resolve():
        return SETUP_COMMAND_IN_TOP
    return SETUP_COMMAND_ELSEWHERE.format(path=_quoted(text=str(program)))


def _session_failure(*, reason: str, command: str) -> int:
    _emit(text=SESSION_FAILED.format(reason=reason, command=command))
    return EXIT_ERROR


def _repair(*, root: Path, common: Path, git: GitRunner) -> Optional[str]:
    """#209 design C2 `session_start` steps 3 to 7: None where the effective value already resolves (AC-2.3); else no
    `.githooks` raises (UB-8), the write, guarded in the common directory `common` (#229 design C3), and the read-back
    (AC-2.1, AC-2.2), and the repaired line, naming what it replaced."""
    hooks = root / HOOKS_DIR_NAME
    before = effective(git=git)
    if resolves(top=root, value=_value_of(scoped=before), hooks=hooks):
        return None
    _hooks_directory(root=root)
    _write_and_verify(root=root, common=common, git=git, value=HOOKS_DIR_NAME, hooks=hooks)
    return SESSION_NO_VALUE if before is None else _replacing(line=SESSION_REPAIRED, replaced=before)


def _repair_no_commit(*, root: Path, common: Path, git: GitRunner) -> Optional[str]:
    """#179 design C5 step 3, in its order: a framework `pre-commit` or `pre-push` that is not a file raises
    `NoFrameworkHooksError` (AC-5.3) and a `worktree`-scope value `WorktreeValueError` (AC-5.5), each before any
    write; the mirror copies the framework hook directory lacks, copied from its `pre-commit` with its mode (AC-5.6);
    None where the value resolves and no copy was added (AC-5.1); the chain record, the absolute local value and the
    read-back where it does not resolve (AC-5.2); the repaired line."""
    hooks = common / FRAMEWORK_HOOKS_DIR_NAME
    _require_hooks(directory=hooks, refusal=NoFrameworkHooksError)
    before = effective(git=git)
    _refuse_worktree(before=before)
    kept = resolves(top=root, value=_value_of(scoped=before), hooks=hooks)
    added = mirror_names(chained=_chained(root=root, common=common, before=before, kept=kept), hooks=hooks)
    for name in added:
        _copy(source=hooks / HOOK_PRE_COMMIT, target=hooks / name, keep_mode=True)
    directory = hooks.as_posix()
    if kept:
        return SESSION_ALSO_CHAINS.format(directory=directory, names=NAMES_SEPARATOR.join(added)) if added else None
    write_chain(common=common, replaced=before)
    _write_and_verify(root=root, common=common, git=git, value=directory, hooks=hooks)
    line = SESSION_REPAIRED_TO.format(directory=directory)
    line = f"{line}{NO_VALUE_SET}" if before is None else _replacing(line=line, replaced=before)
    return _also_chains(line=line, names=added)


def _reselect(*, common: Path, git: GitRunner) -> Optional[str]:
    """#229 design C4 `_reselect`, the session start's command part, in the clone whose common directory is `common`:
    the record read (`read_record`); a recorded member of `HOOK_COMMANDS` whose probe is working gives None, nothing
    written (AC-3.4); a recorded value that is no member is never started and counts as not working. Otherwise
    `select_command` on this process's `PATH`, reusing the recorded member's probe, the first working candidate
    recorded (`write_record`) and `SESSION_COMMAND_SET` naming it given (AC-3.2). Where none works,
    `NoHookCommandError`, the record unchanged (AC-3.3); a failed read or record write raises `SetupHooksError`
    naming it (AC-4.2)."""
    recorded = read_record(git=git)
    path_value = process_search_path()
    known: Dict[str, Probe] = {}
    if recorded is not None and recorded in HOOK_COMMANDS:
        checked = probe(name=recorded, search_path=path_value)
        if checked.working:
            return None
        known[recorded] = checked
    selected = select_command(search_path=path_value, known=known)
    write_record(git=git, common=common, command=selected)
    return SESSION_COMMAND_SET.format(command=selected)


def _command_part(*, common: Path, git: GitRunner, command: str) -> int:
    """The session start's command part after a hooks-path part that did not fail (#229 design C4), returning its exit
    status: 0 and nothing printed, or the `SESSION_COMMAND_SET` line (`_reselect`); 1 and `SESSION_NO_COMMAND` naming
    each candidate and what it did where none works (AC-3.3); 1 and `SESSION_FAILED` naming the setup `command` where
    the record's read or write failed (AC-4.2)."""
    try:
        line = _reselect(common=common, git=git)
    except NoHookCommandError as error:
        _emit(text=SESSION_NO_COMMAND.format(reasons=REASONS_SEPARATOR.join(error.details)))
        return EXIT_ERROR
    except SetupHooksError as error:
        return _session_failure(reason=error.message, command=command)
    if line is not None:
        _emit(text=line)
    return EXIT_OK


def session_start(*, cwd: Path, git: GitRunner) -> int:
    """The gate's form in `cwd` (#179 design C5 `session_start` and #229 design C4, in their order), returning its exit
    status: 3 and nothing printed only where `cwd` is not the top level of a work tree (UB-8, #179 AC-5.4; #229
    UB-6); 1 and the one failure line naming the setup command where the install-mode record is not readable (UB-5);
    in a no-commit install the framework hook directory's repair (`_repair_no_commit`), whose failure line names the
    setup command with `--hook-source`; otherwise #209's repair. Nothing printed where nothing is repaired (AC-2.3,
    #179 AC-5.1), else the repaired line (AC-2.1, #179 AC-5.2, AC-5.6); 1 and the one failure line where the repair
    fails (AC-2.2, UB-8, #179 AC-5.3, AC-5.5). Where the repair did not fail, the command part (`_command_part`)
    follows, so at most two lines are printed, the hooks-path line and the hook-command line: 1 where either is a
    failure line, else 0. It never changes the executable bit of an existing file or prints a note."""
    try:
        top = work_tree_top(git=git)
    except NotAWorkTreeError:
        return EXIT_NOT_JUDGED
    except SetupHooksError as error:
        return _session_failure(reason=error.message, command=setup_command(top=None))
    if top.resolve() != cwd.resolve():
        return EXIT_NOT_JUDGED
    command = setup_command(top=cwd)
    try:
        common = common_dir(root=cwd, git=git)
        no_commit_install = no_commit(common=common)
    except SetupHooksError as error:
        return _session_failure(reason=error.message, command=command)
    if no_commit_install:
        command = f"{command}{HOOK_SOURCE_ARGUMENTS}"
    try:
        if no_commit_install:
            line = _repair_no_commit(root=cwd, common=common, git=git)
        else:
            line = _repair(root=cwd, common=common, git=git)
    except SetupHooksError as error:
        return _session_failure(reason=error.message, command=command)
    if line is not None:
        _emit(text=line)
    return _command_part(common=common, git=git, command=command)


# --- The command line -----------------------------------------------------------------------------------------------


def _reconfigure_streams() -> None:
    """Standard output and standard error write a character the console cannot encode as an escape."""
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors=STREAM_ERRORS)


def _setup(*, cwd: Path, hook_source: Optional[Path]) -> int:
    """The command line's setup step at the top level of the work tree holding `cwd`, given `hook_source`: its lines
    on standard output and 0, or the reason on standard error and 1."""
    try:
        top = work_tree_top(git=LocalGit(root=cwd))
        result = enable(root=top, git=LocalGit(root=top), hook_source=hook_source)
        lines = command_lines(result=result)
    except SetupHooksError as error:
        logger.error("%s", error.stderr_line())
        return EXIT_ERROR
    for line in lines:
        _emit(text=line)
    return EXIT_OK


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROGRAM,
        description=(
            "Point this clone's local core.hooksPath at the tracked hooks in .githooks or, in a no-commit install, at "
            "the framework hook directory <git common dir>/framework-hooks, and record the Python command the git "
            f"hooks start with in the local {RECORD_KEY}."
        ),
    )
    parser.add_argument(
        OPTION_SESSION_START,
        dest=DEST_SESSION_START,
        action="store_true",
        help=(
            "the session-start gate's form: judge from the top level only, print at most one hooks-path line and one "
            "hook-command line"
        ),
    )
    parser.add_argument(
        OPTION_HOOK_SOURCE,
        dest=DEST_HOOK_SOURCE,
        type=Path,
        default=None,
        metavar=METAVAR_HOOK_SOURCE,
        help=(
            "a no-commit install's hook program: the directory holding pre-commit and pre-push (a release export's "
            "templates/githooks), relative to the working directory; a committed install does not read it"
        ),
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run from the working directory: the setup step, or with `--session-start` the gate's form (see EXIT CODES)."""
    arguments = _parser().parse_args(args=None if argv is None else list(argv))
    _reconfigure_streams()
    cwd = Path.cwd()
    if arguments.session_start:
        return session_start(cwd=cwd, git=LocalGit(root=cwd))
    hook_source = None if arguments.hook_source is None else cwd / arguments.hook_source
    return _setup(cwd=cwd, hook_source=hook_source)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
