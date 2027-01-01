"""The git hook program of issue #209, design C1, and its no-commit mode of issue #179, design C1 to C3:
``templates/githooks/pre-commit`` and ``templates/githooks/pre-push`` held to the clauses of #209's design § Correctness
Properties for AC-3.1, UB-1, UB-2, UB-4 and UB-6, and to the rows of #179's design § Correctness Properties for
AC-2.1 to AC-2.8, AC-3.1 to AC-3.3, AC-4.1 to AC-4.5, AC-6.1, UB-1 and UB-4.

The static rows read the two templates. They are byte-identical, parse with ``ast.parse(..., feature_version=(3, 9))``
and import only the standard library, checked as ``test/test_toolchain_manifest.py``
``test_the_tool_imports_only_the_standard_library`` checks it (AC-3.1, #229 UB-4). Their first two lines are #229's
header (design § The header), which supersedes #209 AC-3.4's ``#!/usr/bin/env`` first line (#229 DL-003).

The hook rows run real ``git commit --allow-empty`` and ``git push`` with ``-c core.hooksPath=<a copy of the
templates>``. A layout's ``venv/`` holds copies of the recording launcher of ``test/git_hook_stubs.py`` (loaded by path,
as its docstring asks; ``copy_tools``): each run of a copy appends its program, its working directory and its arguments
to ``calls.log`` of the recording venv, built once per module, and exits with the status the row sets. A row compares
the calls recorded with the calls design C1 names, each call's directory and last argument (a path in every call the
hooks make) resolved. A row about another hook name renames a copy to ``commit-msg``, which ``git commit`` runs. The
pre-push row with a large standard input (UB-2) starts the hook directly under the interpreter that runs this suite and
writes through ``Popen.stdin`` on a thread bounded by the child timeout, so an ``OSError`` of that write fails the row;
``communicate`` would swallow it (CPython bpo-19612). Each of these #209 rows runs twice, with no install-mode record
and under a ``committed`` one, its oracle unchanged (#179 UB-1).

The no-commit rows (#179). A no-commit checkout holds the install-mode record ``<common>/framework-install-mode.json``
with ``"mode": "no-commit"``, the recording ``python`` and ``pre-commit`` in its ``venv/`` (so a stage call would be
recorded), stand-ins for ``scripts/run_checks.py`` and ``scripts/run_tests.py``, and an exclude file that hides both
directories; it has no ``.pre-commit-config.yaml``. The templates are copied into ``<common>/framework-hooks`` (with a
mirror copy of ``pre-commit`` under a name a row needs) and named by ``-c core.hooksPath=``, which otherwise only the
fixture's own git calls carry. A row writes the chain record ``<common>/framework-hooks-chain.json`` itself, as the
setup step would. A chained stub is a ``#!/usr/bin/env python`` hook, executable where ``os.name != "nt"``, that
appends one JSON line to ``<its name>.log`` beside itself: its directory, its arguments, the top ``git rev-parse
--show-toplevel`` prints (empty where that fails, as in ``<common>``), its ``GIT_INDEX_FILE``, the sentinel variable the
row puts in git's child mapping, and its standard input in hexadecimal; it exits with the status in ``<its
name>.status``. The arguments and ``GIT_INDEX_FILE`` that git gives a hook are read from a reference commit in which
git runs the stub itself. The full checks are the recorder's ``python run_checks.py`` and ``python run_tests.py``
calls; a red one is set through the ``python <script file name>`` status key, and each call's directory, first argument
and ``cwd`` (``/``-separated) are resolved before they are compared. ``World.run_fed`` starts a hook directly. AC-2.6's
install-mode cases are ``MALFORMED_RECORDS`` of ``src/payload/test/test_setup_hooks.py``, loaded by path under a
``sys.modules`` key of its own, registered before the module runs (its dataclasses need the entry), as
``test/e2e_installer/e2e_git_hooks.py`` loads its helpers. A row whose oracle holds on one OS only (AC-2.4's file
without the execute bit, AC-2.7) states its Windows branch under ``ON_WINDOWS``.

The pure rows load the template in process with ``importlib.machinery.SourceFileLoader`` (it has no ``.py`` suffix)
under a module name of its own that ``sys.modules`` holds until the row ends, ``sys.dont_write_bytecode`` set, and first
assert the names they use: ``chained_argv`` (with ``windows=True`` for AC-2.5's rows, ``lookup`` patched),
``path_lookup`` (whose ``search_path`` is a ``PATH`` value, its entries separated by ``os.pathsep``), ``first_line``,
``lookup`` and ``chained_directory``. ``test_both_chained_directory_rules_agree`` loads
``src/payload/scripts/setup_hooks.py`` by path the same way; ``test_the_copied_record_constants_equal_their_sources``
reads ``install_mode.py``, ``setup_hooks.py`` and the template with ``ast``.

The rows of #179's verify iteration 01 look each name the rework adds up with ``getattr(module, name, None)`` and
assert it first (``defined``). V-A1 (review/security/verify-01.md): ``git_argv`` with ``lookup`` replaced, ``git_path``
with ``git_argv`` replaced, and a commit whose work tree's top holds ``git.exe`` and ``git`` stand-ins
(``git_hook_stubs.write_marker_program``), its children started without ``NoDefaultCurrentDirectoryInExePath``
(``World.omitted``). Devops B1: the recorder's ``RecordedCall.git_variables`` names the ``GIT_`` variables each full
check got, judged against ``setup_hooks.GIT_LOCAL_ENV`` and ``GIT_CONFIG_PAIR_PREFIXES`` read with ``ast``, and the
chained stub logs its ``GIT_DIR``. Best-practice B1: ``msys2_quoted`` and ``is_msys2_shell`` in process; a chain seam
row that sets ``ON_WINDOWS``, wraps ``chained_argv`` with ``windows=True`` and replaces ``start_child``, so it runs on
every OS; and a chained ``#!/bin/sh`` pre-push whose directory and remote location hold the characters the MSYS2
runtime reads. The real rows of V-A1 and best-practice B1 hold by construction outside Windows.

The rows of #179's verify iteration 02. V2 (review/adversarial-verifier/verify-iteration-02.md): ``msys2_quoted`` of
an argument holding a tab, a line feed or a carriage return. Best-practice B1 (review/best-practice/verify-02.md):
``msvc_quoted`` and ``msvc_command_line`` in process, looked up with ``defined``, against ``msvc_expected``, this
module's own statement of ``quote_arg_msvc``; the chain seam row, whose every case is now one command line started with
the interpreter as its executable, with a ``.../usr/bin/bash.exe`` case; and a chained ``#!/bin/bash`` pre-push in the
directory and with the remote of the ``#!/bin/sh`` row, which also holds by construction outside Windows.

The rows of #176 (``.claude/specs/issue-176-no-commit-leak-guard/change.md``): the leak guard of the no-commit
pre-push. A guard world (``guard_world``) is a no-commit checkout whose exclude file holds ``/venv/``, ``/scripts/``
and the row's entries, with the framework hooks and a chained pre-push stub. ``World.branch_commit`` makes a row's
commits with hooks off: ``git add -f``, or for a mixed-case path ``git update-index --add --cacheinfo`` with no
work-tree file, the row setting ``core.ignorecase`` itself. A refused push (AC-1) exits 1 with a ``BLOCKED`` line of
standard error naming the local ref, the path and the full commit name, and a line naming ``git rm --cached`` and the
exclude file; the chained stub logs nothing, ``calls.log`` holds no call and the remote's refs stay. A passed push
(AC-2, AC-4) gives the chained stub the bytes git writes to a pre-push it runs itself (``World.written_input``: a push
that stub refuses, so the remote keeps its refs), and the full checks run; each such row then pushes a contrast, a new
branch that adds a path the guard must refuse, so the row fails while no guard exists. AC-5's malformed lines and
missing local object start the hook directly (``World.run_fed``, whose ``FedRun.stderr`` is its standard error alone).
The pre-push cases of #179's AC-2.2 and AC-2.3 rows feed lines that name the checkout's own commit (review
iteration-01 A1). ``test_both_exclude_grammars_agree`` loads ``install_mode.py`` by path, ``sys.path`` and its
siblings' ``sys.modules`` entries restored after (``load_install_mode``), and holds the template's ``exclude_lines`` and
``excluded_path`` to ``whole_lines`` and ``_named_path``.

The rows of #229 (``.claude/specs/issue-229-host-python-hooks-config-backup/design.md``). C2's copies:
``test_the_hook_commands_agree`` reads ``setup_hooks.py`` and ``src/hooks/hooklib.py`` with ``ast`` and holds
``HOOK_COMMANDS`` and ``STORE_ALIAS_MARK`` to ``HOOK_INTERPRETERS`` and ``STORE_ALIAS_MARK``;
``test_both_path_lookups_agree`` loads ``setup_hooks.py`` by path as ``test_both_chained_directory_rules_agree`` does,
asserts ``find_command`` (and its keywords) and ``HOOK_COMMANDS`` first, and holds ``find_command(windows=True)`` and
the template's ``path_lookup`` to one answer over the layout of ``test_path_lookup_searches_absolute_path_entries_only``
(``lookup_layout``). ``test_the_one_candidate_path_runs_only_python3`` proves ``git_hook_stubs.python3_only_path``, the
PATH of AC-2.1 and AC-5.1, with no setup-step name: ``python3`` runs this interpreter's Python, ``python`` is not
found on Windows and exits 1 elsewhere, that PATH given only in each child's mapping. C1 and § The header:
``test_the_first_two_lines_are_the_header`` holds each template's first two lines to ``#!/bin/sh`` and the line built
from ``setup_hooks.RECORD_KEY`` and ``HOOK_COMMANDS[0]``, read with ``ast`` inside the row
(``setup_hooks_constants``). AC-2.1: ``test_the_hooks_start_with_the_recorded_command`` runs a judged commit and push
on that PATH, in ``World.extra`` with every spelling of ``PATH`` in ``World.omitted``: a control commit with no record
fails, and with ``python3`` recorded under ``RECORD_KEY`` the commit and the push exit 0 and record their stage calls.
The UB-2 and UB-3 hook rows are unchanged (design § Testing Strategy): git starts a template through its header, and
a row that starts one under this interpreter (``World.run_fed``) passes over it, a comment and a string to Python.

Isolation (design § Testing Strategy): this host's system config sets ``core.hooksPath`` and the temporary directory
lies inside a work tree. Every hook row therefore points ``GIT_CONFIG_SYSTEM`` and ``GIT_CONFIG_GLOBAL`` at empty files
of its own under ``tmp_path``, sets ``GIT_CEILING_DIRECTORIES`` to ``tmp_path.parent`` and removes
``GIT_CONFIG_NOSYSTEM``, through ``pytest.MonkeyPatch``. Every child gets this process's environment less any other
``GIT_`` variable, the project-dir variables and ``PYTHONPATH``, plus the row's own entries (the sentinel, ``HOME``)
in its child mapping only; the fixture's own git commands pass ``-c core.hooksPath=<an empty directory>`` and the
identity options of ``test/test_framework_root_agreement.py``.

The UB rows hold the program to the behaviour of the bash hooks it replaces (design C1 keeps every message and stream),
so the bash hooks meet most of them as well; the pre-push remedy line (design C1, AC-4.2) and the standard input written
to the hook as a Python program are what the bash hooks do not meet.

CI runs this module on Linux; its Windows rows run in the local paired run on Windows.

Run: ``python scripts/run_tests.py test/test_git_hooks.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import ast
import functools
import importlib.machinery
import importlib.util
import inspect
import itertools
import json
import os
import shutil
import string
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from types import ModuleType
from typing import IO, Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import pytest

REPOSITORY = Path(__file__).resolve().parents[1]
STUBS_PATH = Path(__file__).resolve().parent / "git_hook_stubs.py"
STUBS_MODULE = "git_hooks_test_stubs"
HOOKS_SOURCE = REPOSITORY / "src" / "hooks"
GIT_HOOKS_SOURCE = REPOSITORY / "templates" / "githooks"
PRE_COMMIT_HOOK = "pre-commit"
PRE_PUSH_HOOK = "pre-push"
GIT_HOOK_NAMES = (PRE_COMMIT_HOOK, PRE_PUSH_HOOK)
#: A hook name the program does not serve, run by `git commit` after the message is written.
OTHER_HOOK_NAME = "commit-msg"
ATTRIBUTE_FILE = "__file__"
WINDOWS_OS_NAME = "nt"
ON_WINDOWS = os.name == WINDOWS_OS_NAME

# --- The sources whose constants the template copies (#179 design C1) ----------------------------------------------

PAYLOAD_SCRIPTS = REPOSITORY / "src" / "payload" / "scripts"
INSTALL_MODE_PATH = PAYLOAD_SCRIPTS / "install_mode.py"
SETUP_HOOKS_PATH = PAYLOAD_SCRIPTS / "setup_hooks.py"
SETUP_HOOKS_TESTS_PATH = REPOSITORY / "src" / "payload" / "test" / "test_setup_hooks.py"
#: The `sys.modules` key the setup step's test module is loaded under, distinct from the name a collection gives it.
SETUP_HOOKS_TESTS_MODULE = "setup_hooks_tests_for_the_git_hooks_rows"
SETUP_PROMPT_PATH = REPOSITORY / "prompts" / "setup-claude.txt"

# --- The templates (design C1 "Form") -------------------------------------------------------------------------------

TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
ASCII = "ascii"
LINE_END = b"\n"
PYTHON_FLOOR = (3, 9)
#: The interpreter's list of standard-library top-level modules (Python 3.10+; CI runs 3.10).
STDLIB_MODULE_NAMES = "stdlib_module_names"
MODULE_SEPARATOR = "."

# --- A layout's venv (design C1 "Tools") ----------------------------------------------------------------------------

VENV_DIR_NAME = "venv"
WINDOWS_SCRIPTS_DIR_NAME = "Scripts"
POSIX_SCRIPTS_DIR_NAME = "bin"
WINDOWS_EXECUTABLE_SUFFIX = ".exe"
PROGRAM_PRE_COMMIT = "pre-commit"
PROGRAM_PYTHON = "python"
TOOL_PROGRAMS = (PROGRAM_PRE_COMMIT, PROGRAM_PYTHON)
#: The status a row sets for a tool that fails.
FAILED_STATUS = 1
EXECUTABLE_MODE = 0o755
#: A file without any execute bit (AC-2.4).
PLAIN_MODE = 0o644
#: Neither a program nor a script: a hook that starts it fails, whatever starts it.
DECOY_BYTES = b"decoy: the hook started venv/bin/pre-commit although venv/Scripts/pre-commit.exe exists\n"

# --- The directories and files of a row -----------------------------------------------------------------------------

RECORDING_BASENAME = "recording"
PROJECT_DIR_NAME = "project"
LINKED_DIR_NAME = "linked"
REMOTE_DIR_NAME = "remote.git"
HOOKS_COPY_DIR_NAME = "githooks-copy"
RENAMED_COPY_DIR_NAME = "renamed-hook"
NO_HOOKS_DIR_NAME = "no-hooks"
SYSTEM_CONFIG_NAME = "system.gitconfig"
GLOBAL_CONFIG_NAME = "global.gitconfig"
HOOK_STDOUT_NAME = "hook.stdout"
HOOK_STDERR_NAME = "hook.stderr"
GIT_DIR_NAME = ".git"
ROOT_RECORD_NAME = "framework-root.json"
ROOT_MEMBER = "root"
PRE_COMMIT_CONFIG = ".pre-commit-config.yaml"
CONFIG_TEXT = "repos: []\n"
RUNNER_RELATIVE = Path("scripts") / "run_tests.py"
RUNNER_TEXT = "# A stand-in for scripts/run_tests.py: the recording python only records its path.\n"
OUTAGE_MARKER_NAME = "ci-outage-mode"
OUTAGE_MARKER_LINE = "declared by test_git_hooks.py for a pre-push row"

# --- The no-commit install (#179 design C1 to C3; install_mode.py, setup_hooks.py) ----------------------------------

INSTALL_RECORD_NAME = "framework-install-mode.json"
FIELD_MODE = "mode"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
CHAIN_RECORD_NAME = "framework-hooks-chain.json"
FIELD_SCOPE = "scope"
FIELD_VALUE = "value"
FRAMEWORK_HOOKS_DIR_NAME = "framework-hooks"
#: Git's default hooks directory in the common directory, the chained directory when no value is recorded.
DEFAULT_HOOKS_DIR_NAME = "hooks"
JSON_INDENT = 2
JSON_LINE_END = "\n"
SCOPE_LOCAL = "local"
SCOPE_GLOBAL = "global"
#: A relative value, as husky's `prepare` writes it.
RELATIVE_VALUE = ".husky/_"
HOME_VALUE = "~/home-hooks"
HOME_DIR_NAME = "home"
HOME_HOOKS_DIR_NAME = "home-hooks"
HOME_VARIABLE = "HOME"
ABSOLUTE_HOOKS_DIR_NAME = "absolute-hooks"
OTHER_COPY_DIR_NAME = "other-copy"
RECORDED_ROOT_DIR_NAME = "recorded-root"
MISSING_ROOT_DIR_NAME = "no-such-root"
CHECKS_RELATIVE = Path("scripts") / "run_checks.py"
CHECKS_GROUPS = ("--group", "lint", "--group", "types", "--group", "security")
STAND_IN_TEXT = "# A stand-in for {name}: the recording python only records its path.\n"
EXCLUDE_RELATIVE = Path("info") / "exclude"
#: Rule 8's exclude entries for what a no-commit checkout of these rows holds untracked.
EXCLUDED_ENTRIES = ("/venv/", "/scripts/")
BASELINE_NAME = ".secrets.baseline"
NOT_JSON_BYTES = b"{not json"
NOT_UTF8_CHAIN_RECORD = b'{\n  "scope": "local",\n  "value": ".husky/\xff"\n}\n'
STATUS_ALL = ("status", "--porcelain", "--untracked-files=all")
FOR_EACH_REF = ("for-each-ref",)
CONFIG_GLOBAL_WRITE = ("config", "--global")
CONFIG_GLOBAL_READ = ("config", "--global", "--type=path", "--get")
#: The recorder's `python <script file name>` status keys (`git_hook_stubs.set_statuses`).
STATUS_KEY_CHECKS = f"{PROGRAM_PYTHON} {CHECKS_RELATIVE.name}"
STATUS_KEY_TESTS = f"{PROGRAM_PYTHON} {RUNNER_RELATIVE.name}"
MESSAGE_FILE_NAME = "COMMIT_EDITMSG"
MIRROR_ARGUMENT = "the-message-file"
REFERENCE_MESSAGE = "the reference commit: git runs the chained hook itself"
#: A chained hook's status the framework hook hands on (AC-2.3).
CHAINED_FAILURE_STATUS = 3
EXIT_FAILED = 1
#: A pre-commit input a direct start writes, which the framework hook passes on (AC-2.2).
NAMED_INPUT = b"a named input for the pre-commit hook\n"

# --- The chained stub (#179 design § Testing Strategy, "Seams") ------------------------------------------------------

STUB_LOG_SUFFIX = ".log"
STUB_STATUS_SUFFIX = ".status"
STUB_FIELD_DIRECTORY = "directory"
STUB_FIELD_ARGUMENTS = "arguments"
STUB_FIELD_TOP = "top"
STUB_FIELD_INDEX = "index"
STUB_FIELD_SENTINEL = "sentinel"
STUB_FIELD_STDIN = "stdin"
STUB_FIELD_GIT_DIR = "git_dir"
INDEX_VARIABLE = "GIT_INDEX_FILE"
#: The variable with which git points a hook's git calls at the repository of a linked worktree (git-scm githooks).
GIT_DIR_VARIABLE = "GIT_DIR"
#: Put in git's child mapping by a row, and logged by the chained stub: it reached the stub through the framework hook.
SENTINEL_VARIABLE = "TEST_GIT_HOOKS_CHAINED_SENTINEL"
CHAINED_STUB_TEMPLATE = string.Template(
    template="""#!/usr/bin/env python
# A chained stub of test/test_git_hooks.py (issue #179, design Testing Strategy, "Seams"). It appends one JSON line to
# <its file name>.log beside itself: its directory, its arguments, the top that git rev-parse --show-toplevel prints
# (empty where that fails), GIT_INDEX_FILE, the sentinel variable, GIT_DIR and its standard input in hexadecimal. Then
# it exits with the status in <its file name>.status beside itself, 0 where there is none.
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).absolute()
LOG = HERE.with_name(HERE.name + $log_suffix)
STATUS = HERE.with_name(HERE.name + $status_suffix)


def standard_input():
    stream = sys.stdin
    if stream is None:
        return b""
    try:
        return stream.buffer.read()
    except (OSError, ValueError):
        return b""


def top():
    try:
        completed = subprocess.run(
            args=["git", "rev-parse", "--show-toplevel"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        return ""
    if completed.returncode != 0:
        return ""
    return completed.stdout.decode(encoding="utf-8", errors="replace").rstrip("\\r\\n")


def main():
    data = standard_input()
    entry = {
        $field_directory: HERE.parent.as_posix(),
        $field_arguments: sys.argv[1:],
        $field_top: top(),
        $field_index: os.environ.get($index_variable),
        $field_sentinel: os.environ.get($sentinel_variable),
        $field_git_dir: os.environ.get($git_dir_variable),
        $field_stdin: data.hex(),
    }
    with open(file=LOG, mode="ab") as log:
        log.write((json.dumps(obj=entry) + "\\n").encode(encoding="utf-8"))
    if not STATUS.is_file():
        return 0
    return int(STATUS.read_text(encoding="utf-8").strip())


if __name__ == "__main__":
    sys.exit(main())
"""
)
#: A chained hook with no `#!` line, which only `/bin/sh` runs (AC-2.7).
SHELL_STUB_ENTRY = "chained through /bin/sh"
SHELL_STUB_TEMPLATE = 'printf "%s\\n" "{entry}" >> "{log}"\nexit 0\n'

# --- The pure rows (#179 design C2) ---------------------------------------------------------------------------------

PROGRAM_MODULE_PREFIX = "git_hooks_test_program_"
SETUP_MODULE_PREFIX = "git_hooks_test_setup_hooks_"
_LOAD_COUNT = itertools.count()
DONT_WRITE_BYTECODE = "dont_write_bytecode"
NAME_CHAINED_ARGV = "chained_argv"
NAME_PATH_LOOKUP = "path_lookup"
NAME_FIRST_LINE = "first_line"
NAME_LOOKUP = "lookup"
NAME_CHAINED_DIRECTORY = "chained_directory"
NAME_INTERPRETER_NOT_FOUND = "InterpreterNotFoundError"
NAME_GIT_HOOK_ERROR = "GitHookError"
NAME_HOOKS = "HOOKS"
NAME_MALFORMED_RECORDS = "MALFORMED_RECORDS"
#: The names #179's design C2 adds that the pure rows read, each asserted before it is used.
PURE_NAMES = (NAME_CHAINED_ARGV, NAME_PATH_LOOKUP, NAME_FIRST_LINE, NAME_LOOKUP, NAME_CHAINED_DIRECTORY)
#: Windows' MAX_PATH: Git for Windows `parse_interpreter` reads at most `MAX_PATH - 1` bytes of a hook.
MAX_PATH = 260
BYTES_READ = MAX_PATH - 1
LONG_LINE_PREFIX = b"#!/bin/sh "
SECOND_LINE = b"exit 0\n"
#: What the patched `lookup` answers for a name.
FOUND_INTERPRETER = "C:/Interpreters/found-{name}"
WINDOWS_HOOK = PureWindowsPath("C:\\t\\.git\\hooks\\pre-commit")
WINDOWS_HOOK_AS_GIT_PASSES_IT = "C:/t/.git/hooks/pre-commit"
CHAINED_ARGUMENTS = ("origin", "C:/a remote/with spaces.git")
RELATIVE_ENTRY = "relative"
LOOKUP_NAMES = ("sh", "python.exe", "python", "only-cmd", "only-relative", "only-cwd")
LOOKUP_FILES = (
    ("absolute", ("sh.exe", "sh.cmd", "python.exe", "only-cmd.cmd")),
    ("relative", ("sh.exe", "only-relative.exe")),
    ("working-directory", ("sh.exe", "only-cwd.exe")),
)

# --- #229 design C2: the setup step's copies of hooklib's names and of the template's `path_lookup` ----------------

HOOKLIB_PATH = HOOKS_SOURCE / "hooklib.py"
NAME_HOOK_COMMANDS = "HOOK_COMMANDS"
NAME_HOOK_INTERPRETERS = "HOOK_INTERPRETERS"
NAME_STORE_ALIAS_MARK = "STORE_ALIAS_MARK"
NAME_FIND_COMMAND = "find_command"
#: (setup_hooks' copy, hooklib's source) for each name the setup step copies from `hooklib`.
HOOKLIB_COPIES = ((NAME_HOOK_COMMANDS, NAME_HOOK_INTERPRETERS), (NAME_STORE_ALIAS_MARK, NAME_STORE_ALIAS_MARK))
#: The names of `test_path_lookup_searches_absolute_path_entries_only` found only in its absolute entry or nowhere,
#: asked of both lookups besides each member of `setup_hooks.HOOK_COMMANDS`.
AGREEMENT_NAMES = ("sh", "only-cmd", "only-relative", "only-cwd")

# --- #229 design § Testing Strategy, "The PATH with one working candidate" -----------------------------------------

ONE_CANDIDATE_DIR_NAME = "python3-only"
PROGRAM_PYTHON3 = "python3"
ISOLATED_FLAG = "-I"
#: Prints `<major>.<minor>` of the Python that runs it.
VERSION_SOURCE = "import sys; print('%d.%d' % sys.version_info[:2])"

# --- #229 design C1 and § The header: the two lines both hook files begin with, and the record they read ------------

NAME_RECORD_KEY = "RECORD_KEY"
#: Line one of both hook files, up to its line feed: git runs the file as a shell script.
HEADER_FIRST_LINE = b"#!/bin/sh"
#: Line two, up to its line feed, as § The header quotes it, with `{key}` for `setup_hooks.RECORD_KEY` and `{command}`
#: for `setup_hooks.HOOK_COMMANDS[0]`; `${{` and `}}` are the `${` and `}` of the shell's `${c:-<command>}`.
HEADER_SECOND_LINE = "'''':; c=$(git config --local --get {key}); exec \"${{c:-{command}}}\" \"$0\" \"$@\" # '''"
HEADER_LINE_COUNT = 2
#: `git config --local <key> <value>`: the record written as the setup step's `write_record` leaves it.
CONFIG_LOCAL_WRITE = ("config", "--local")

# --- The record constants the template copies (#179 design C1) ------------------------------------------------------

INSTALL_MODE_COPIES = ("RECORD_FILENAME", "FIELD_MODE", "MODE_NO_COMMIT", "MODES")
SETUP_HOOKS_COPIES = (
    "CHAIN_RECORD_FILENAME",
    "FIELD_SCOPE",
    "FIELD_VALUE",
    "FRAMEWORK_HOOKS_DIR_NAME",
    "GITHOOKS_NAMES",
)
NAME_HOOK_NAMES = "HOOK_NAMES"
NAME_GITHOOKS_NAMES = "GITHOOKS_NAMES"
NAME_HOOK_PRE_COMMIT = "HOOK_PRE_COMMIT"
NAME_HOOK_PRE_PUSH = "HOOK_PRE_PUSH"
#: This module's own copies, which its hook rows write, by the source constant each equals.
OWN_COPIES = (
    ("RECORD_FILENAME", INSTALL_RECORD_NAME),
    ("FIELD_MODE", FIELD_MODE),
    ("MODE_NO_COMMIT", MODE_NO_COMMIT),
    ("CHAIN_RECORD_FILENAME", CHAIN_RECORD_NAME),
    ("FIELD_SCOPE", FIELD_SCOPE),
    ("FIELD_VALUE", FIELD_VALUE),
    ("FRAMEWORK_HOOKS_DIR_NAME", FRAMEWORK_HOOKS_DIR_NAME),
)

# --- #179 verify iteration 01: the names the rework adds to the template -------------------------------------------

NAME_GIT_LOCAL_ENV = "GIT_LOCAL_ENV"
NAME_GIT_CONFIG_PAIR_PREFIXES = "GIT_CONFIG_PAIR_PREFIXES"
#: The environment constants the template copies from `setup_hooks` (review/devops/verify-01.md B1).
ENVIRONMENT_COPIES = (NAME_GIT_LOCAL_ENV, NAME_GIT_CONFIG_PAIR_PREFIXES)
NAME_CHECKS_ENVIRONMENT = "checks_environment"
NAME_GIT_ARGV = "git_argv"
NAME_GIT_PATH = "git_path"
NAME_GIT_QUERY_ERROR = "GitQueryError"
NAME_IS_MSYS2_SHELL = "is_msys2_shell"
NAME_MSYS2_QUOTED = "msys2_quoted"
NAME_MSVC_QUOTED = "msvc_quoted"
NAME_MSVC_COMMAND_LINE = "msvc_command_line"
NAME_START_CHILD = "start_child"
NAME_ON_WINDOWS = "ON_WINDOWS"
NAME_PRE_PUSH_HOOK_CLASS = "PrePushHook"
#: The keywords the template's seams are called with.
KEYWORD_ARGV = "argv"
KEYWORD_EXECUTABLE = "executable"
KEYWORD_ARGUMENTS = "arguments"
KEYWORD_NAME = "name"
KEYWORD_SEARCH_PATH = "search_path"
KEYWORD_WINDOWS = "windows"
#: `setup_hooks.find_command`'s keywords (#229 design C2): `find_command(*, name, search_path, windows)`.
FIND_COMMAND_KEYWORDS = (KEYWORD_NAME, KEYWORD_SEARCH_PATH, KEYWORD_WINDOWS)
PATH_VARIABLE = "PATH"

# --- #179 V-A1: git is never started from the work tree's top (review/security/verify-01.md) ------------------------

#: A query of the hook program's own (`git_path`).
GIT_QUERY = ("rev-parse", "--git-common-dir")
FOUND_GIT_DIR_NAME = "found-git"
FOUND_GIT_NAME = "git.exe"
#: The text `MESSAGE_GIT_NOT_STARTED` gives a query that finds no git: `ERROR: git <arguments> could not be started`.
TEXT_GIT_NOT_STARTED = "ERROR: git rev-parse --git-common-dir could not be started"
#: What a stand-in `git_argv` starts in place of git: a program that prints a relative path, as `git rev-parse` does.
ANSWERED_DIR_NAME = "answered-common-dir"
ANSWERING_SOURCE = f"import sys; sys.stdout.write({ANSWERED_DIR_NAME!r} + '\\n')"
PYTHON_CODE_FLAG = "-c"
#: The stand-ins at the work tree's top: CreateProcess finds `git.exe` for the name `git` in the working directory
#: (Microsoft Learn `NeedCurrentDirectoryForExePathW`); `git` is what a `PATH` entry of `.` would find elsewhere.
GIT_STAND_IN_NAMES = ("git.exe", "git")
GIT_STAND_IN_MARKER_NAME = "git-stand-in.marker"
GIT_STAND_IN_STATUS = 1
#: Set, it keeps CreateProcess out of the working directory, so a row that keeps it passes without the fix.
NO_DEFAULT_CURRENT_DIRECTORY_VARIABLE = "NoDefaultCurrentDirectoryInExePath"

# --- #179 B1 (devops): the full checks get no variable that points git at the pushed repository ---------------------

#: A ref of the reference push, in which git runs the chained pre-push itself.
REFERENCE_PUSH_REFSPEC = "HEAD:refs/heads/reference"
CONFIG_PAIR_KEY = "GIT_CONFIG_KEY_0"
CONFIG_PAIR_VALUE = "GIT_CONFIG_VALUE_0"
#: A git variable outside `GIT_LOCAL_ENV`, which `checks_environment` keeps (`setup_hooks.local_git_env` keeps it).
KEPT_GIT_VARIABLE = "GIT_CONFIG_GLOBAL"
CHECKS_ENVIRONMENT_VALUE = "set by test_checks_environment_drops_the_variables_that_point_git_at_a_repository"

# --- #179 B1 (best practice): the MSYS2 command line (git-for-windows compat/mingw.c quote_arg_msys2) ---------------

#: The whitespace of git's `isspace` (git `ctype.c`, `GIT_SPACE`).
MSYS2_WHITESPACE = " \t\n\r"
#: An argument holding one of these goes in double quotes (`quote_arg_msys2`); each of `MSYS2_ESCAPED` gets a
#: backslash in front.
MSYS2_QUOTED = frozenset(MSYS2_WHITESPACE + "\\\"{'?*~")
MSYS2_ESCAPED = frozenset('\\"')
MSYS2_QUOTE = '"'
MSYS2_ESCAPE = "\\"
MSYS2_EMPTY_ARGUMENT = '""'
MSYS2_SEPARATOR = " "
MSYS2_QUOTED_ROWS = (
    pytest.param("plain", "plain", id="plain"),
    pytest.param("", '""', id="empty"),
    pytest.param("a b", '"a b"', id="a-space"),
    pytest.param("a\tb", '"a\tb"', id="a-tab"),
    pytest.param("a\nb", '"a\nb"', id="a-line-feed"),
    pytest.param("a\rb", '"a\rb"', id="a-carriage-return"),
    pytest.param("x{y,z}", '"x{y,z}"', id="a-brace"),
    pytest.param("it's", '"it\'s"', id="a-single-quote"),
    pytest.param("a\\b", '"a\\\\b"', id="a-backslash"),
    pytest.param('a"b', '"a\\"b"', id="a-double-quote"),
    pytest.param("~u", '"~u"', id="a-tilde"),
    pytest.param("?", '"?"', id="a-question-mark"),
    pytest.param("*", '"*"', id="an-asterisk"),
)

# --- #179 verify iteration 02, B1 (best practice): the MS C runtime command line (compat/mingw.c quote_arg_msvc) ----

#: An argument holding git's `isspace` whitespace or one of `*`, `?`, `{` and `'` goes in double quotes
#: (`quote_arg_msvc`), and so does an empty one.
MSVC_FORCING = frozenset(MSYS2_WHITESPACE + "*?{'")
MSVC_QUOTE = '"'
MSVC_BACKSLASH = "\\"
MSVC_SEPARATOR = " "
#: The rows as the characters read: ``a\"b`` is ``a``, a backslash, ``"`` and ``b``, which ``quote_arg_msvc`` writes as
#: ``"a\\\"b"``; ``a b\`` ends in one backslash and is written ``"a b\\"``.
MSVC_QUOTED_ROWS = (
    pytest.param("plain", "plain", id="plain"),
    pytest.param("", '""', id="empty"),
    pytest.param("a b", '"a b"', id="a-space"),
    pytest.param("a\tb", '"a\tb"', id="a-tab"),
    pytest.param("a\nb", '"a\nb"', id="a-line-feed"),
    pytest.param("a\rb", '"a\rb"', id="a-carriage-return"),
    pytest.param("x{y,z}", '"x{y,z}"', id="a-brace"),
    pytest.param("it's", '"it\'s"', id="a-single-quote"),
    pytest.param("*", '"*"', id="an-asterisk"),
    pytest.param("?", '"?"', id="a-question-mark"),
    pytest.param("~u", "~u", id="a-tilde-unchanged"),
    pytest.param('a"b', '"a\\"b"', id="a-double-quote"),
    pytest.param("a\\b", "a\\b", id="a-backslash-unchanged"),
    pytest.param('a\\"b', '"a\\\\\\"b"', id="a-backslash-before-a-double-quote"),
    pytest.param("a b\\", '"a b\\\\"', id="a-space-and-a-trailing-backslash"),
    pytest.param("a\\", '"a\\\\"', id="a-trailing-backslash"),
)
#: Git for Windows' MSYS2 shell, the `sh.exe` in a `usr/bin` directory (`is_msys2_sh`), and three that are not it.
MSYS2_SHELL = "C:/Program Files/Git/usr/bin/sh.exe"
GIT_BIN_SHELL = "C:/Program Files/Git/bin/sh.exe"
USR_BIN_BASH = "C:/Program Files/Git/usr/bin/bash.exe"
WINDOWS_PYTHON = "C:/Python/python.exe"
IS_MSYS2_SHELL_ROWS = (
    pytest.param(MSYS2_SHELL, True, id="git-for-windows-usr-bin-sh"),
    pytest.param("C:/X/USR/BIN/SH.EXE", True, id="upper-case"),
    pytest.param("C:/Git/bin/sh.exe", False, id="bin-sh-not-usr-bin"),
    pytest.param("C:/usr/bin/bash.exe", False, id="usr-bin-bash"),
)
#: The chain seam row's cases: a chained hook's first line, the interpreter `lookup` finds, and whether git starts it
#: with the MSYS2 command line (`quote_arg_msys2`; else with the MS C runtime one, `quote_arg_msvc`).
CHAIN_SEAM_CASES = (
    ("an-msys2-shell", "#!/bin/sh", MSYS2_SHELL, True),
    ("gits-bin-sh", "#!/bin/sh", GIT_BIN_SHELL, False),
    ("a-python", "#!/usr/bin/env python", WINDOWS_PYTHON, False),
    ("usr-bin-bash", "#!/bin/bash", USR_BIN_BASH, False),
)
#: A space-free profile name with a `'`, as review/best-practice/verify-01.md measured it.
QUOTE_DIR_NAME = "O'Brien"
#: The arguments of review/best-practice/verify-01.md's measurement: a remote name, a brace and a `'`.
CHAIN_SEAM_ARGUMENTS = ("origin", "x{y,z}", "it's")
#: The real row's chained directory and remote: a `'` and a brace in the one, a `~` and a brace in the other.
SPECIAL_HOOKS_DIR_NAME = "O'Brien-{a,b}"
SPECIAL_REMOTE_DIR_NAME = "remote~{y,z}.git"
SPECIAL_REMOTE_LOCATION = f"../{SPECIAL_REMOTE_DIR_NAME}"
SHELL_ARGUMENTS_LOG_NAME = "chained-arguments.log"
#: A chained `#!/bin/sh` hook that appends each of its arguments to a log, one per line.
SHELL_ARGUMENTS_TEMPLATE = '#!/bin/sh\nprintf "%s\\n" "$@" >> "{log}"\nexit 0\n'
#: The same hook under `#!/bin/bash`, which Git for Windows starts with the MS C runtime command line.
BASH_ARGUMENTS_TEMPLATE = '#!/bin/bash\nprintf "%s\\n" "$@" >> "{log}"\nexit 0\n'

# --- Rule 8's Part 4 row (prompts/setup-claude.txt) -----------------------------------------------------------------

RULE_8_HEADING = "### Rule 8:"
SECTION_RULE = "\n---\n"
PART_4_ROW_PREFIX = "| Part 4:"
CODE_SPAN = "`"
PIP_INSTALL = ("pip", "install")
#: A word that starts with it ends the package words of a line: `(prompts/setup-claude.txt Rule 8, Part 4)`.
REFERENCE_OPENING = "("

# --- Git ------------------------------------------------------------------------------------------------------------

GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: this module's rows run real git commands"
DIRECTORY_FLAG = "-C"
CONFIG_FLAG = "-c"
HOOKS_PATH_SETTING = "core.hooksPath"
TRUNK = "main"
#: `UpdateProject.identity` after its `core.hooksPath`: a fixed user, no signing, no newline conversion, `main`.
IDENTITY_SETTINGS = (
    "user.name=test",
    "user.email=test@example.invalid",
    "commit.gpgsign=false",
    "tag.gpgsign=false",
    "tag.forceSignAnnotated=false",
    "core.autocrlf=false",
    f"init.defaultBranch={TRUNK}",
)
INIT = ("init",)
INIT_BARE = ("init", "--bare")
EMPTY_COMMIT = ("commit", "--allow-empty", "-m")
BASE_MESSAGE = "base"
JUDGED_MESSAGE = "judged by the git hooks"
WORKTREE_ADD = ("worktree", "add", "-b")
LINKED_BRANCH = "linked-worktree"
PUSH = "push"
PUSH_REFSPEC = f"HEAD:refs/heads/{TRUNK}"
#: The remote name git passes a pre-push hook before the remote's location (git-scm githooks, pre-push).
REMOTE_NAME = "origin"
PRE_COMMIT_STAGE = ("run", "--hook-stage", "pre-commit", "--config")
PRE_PUSH_STAGE = ("run", "--hook-stage", "pre-push", "--all-files", "--config")
GIT_LINE_ENDS = "\r\n"

# --- Isolation (design § Testing Strategy) --------------------------------------------------------------------------

CONFIG_SYSTEM_VARIABLE = "GIT_CONFIG_SYSTEM"
CONFIG_GLOBAL_VARIABLE = "GIT_CONFIG_GLOBAL"
CEILING_VARIABLE = "GIT_CEILING_DIRECTORIES"
NO_SYSTEM_VARIABLE = "GIT_CONFIG_NOSYSTEM"
GIT_VARIABLE_PREFIX = "GIT_"
REMOVED_VARIABLES = frozenset({"CLAUDE_PROJECT_DIR", "KIRO_PROJECT_DIR", "PYTHONPATH"})
CHILD_TIMEOUT_SECONDS = 120
EXIT_OK = 0
#: Design C1: a copy under a name other than `pre-commit` or `pre-push` exits 1.
EXIT_OTHER_NAME = 1

# --- Pre-push's standard input (UB-2) -------------------------------------------------------------------------------

#: Four times Linux's default `/proc/sys/fs/pipe-max-size` (1,048,576 bytes) and sixty-four times its default pipe
#: capacity (65,536 bytes), pipe(7).
STDIN_BYTES = 4 * 1024 * 1024
OBJECT_NAME_LENGTH = 40
LOCAL_OBJECT = "1" * OBJECT_NAME_LENGTH
REMOTE_OBJECT = "0" * OBJECT_NAME_LENGTH
#: `<local ref> SP <local object name> SP <remote ref> SP <remote object name> LF` (git-scm githooks, pre-push).
REF_LINE = "refs/heads/topic-{index:06d} {local} refs/heads/topic-{index:06d} {remote}\n"

# --- The messages design C1 keeps from the bash hooks, and the one it changes ---------------------------------------

TEXT_NO_PRE_COMMIT = "pre-commit not found in the project venv under"
TEXT_VENV_REMEDY = "python -m venv venv && pip install -e '.[dev]'"
TEXT_NO_PYTHON = "no venv interpreter found under"
TEXT_SKIPPED_TYPE_CHECK = "pre-commit not found in the venv; skipping the type check."
#: Design C1, AC-4.2: the pre-push remedy line names no setup script.
REMEDY_LINE = "Run: pip install -e '.[dev]'"
RETIRED_SETUP_SCRIPT = "setup-hooks.sh"
TEXT_NO_OUTAGE = "no outage declared, skipping local tests."
TEXT_OUTAGE_ACTIVE = "CI-OUTAGE MODE is ACTIVE"
TEXT_RUNNER_MISSING = "scripts/run_tests.py is missing"
TEXT_RUNNER_SOURCE = "src/payload/scripts/run_tests.py"
TEXT_CLEAR_MARKER = "python scripts/ci_outage_mode.py clear"
TEXT_BLOCKED = "BLOCKED"

# --- The no-commit lines (#179 design C3, the table of lines) -------------------------------------------------------

LINE_FULL_CHECKS = (
    "pre-push: running the full checks locally (scripts/run_checks.py --group lint --group types --group security, "
    "then scripts/run_tests.py): stage 1, until the companion CI of #175 runs them"
)
LINE_CHECKS_PASSED = "pre-push: the full checks passed (a local run: stage 1, until the companion CI of #175)."
TEXT_LOCAL_RUN = "local run"
TEXT_COMPANION_CI = "#175"
TEXT_NOT_A_FILE = "{name} is not a file, so the full checks cannot run"

# --- #176: the no-commit leak guard (.claude/specs/issue-176-no-commit-leak-guard/change.md) -------------------------

#: The names the template's copy of `install_mode`'s exclude grammar gives its readers, and theirs (change.md Files).
NAME_EXCLUDE_LINES = "exclude_lines"
NAME_EXCLUDED_PATH = "excluded_path"
NAME_WHOLE_LINES = "whole_lines"
NAME_NAMED_PATH = "_named_path"
#: The constants of `install_mode`'s exclude grammar the template copies.
EXCLUDE_COPIES = ("INFO_DIR_NAME", "EXCLUDE_FILENAME", "ENTRY_ANCHOR", "DIRECTORY_SUFFIX", "UNHIDDEN_CHARACTERS")
INSTALL_MODE_MODULE_PREFIX = "git_hooks_test_install_mode_"
#: The modules `install_mode.py` imports from its own directory.
INSTALL_MODE_SIBLINGS = ("framework_settings", "framework_update_check", "suite_semaphore")
#: `<local ref> SP <local object name> SP <remote ref> SP <remote object name> LF` (git-scm githooks, pre-push).
PUSHED_LINE = "{local_ref} {local} {remote_ref} {remote}\n"
ZERO_DIGIT = "0"
HEADS_PREFIX = "refs/heads/"
REFSPEC_SEPARATOR = ":"
HEAD_NAME = "HEAD"
REV_PARSE = "rev-parse"
VERIFY_QUIET = ("rev-parse", "--verify", "-q")
SECOND_PARENT = "^2"
CHECKOUT_RESET_BRANCH = ("checkout", "-q", "-f", "-B")
CHECKOUT_BRANCH = ("checkout", "-q")
ADD_FORCED = ("add", "-f", "--")
REMOVE_CACHED = ("rm", "-q", "--cached", "--")
COMMIT_WITH_MESSAGE = ("commit", "-q", "-m")
#: A blob written from a file outside the work tree, read as its bytes: no attribute or filter applies.
HASH_OBJECT = ("hash-object", "-w", "--no-filters", "--")
CACHEINFO = ("update-index", "--add", "--cacheinfo")
CACHEINFO_ENTRY = "100644,{blob},{path}"
BLOB_FILE_NAME = "blob-{index}"
SET_IGNORECASE = ("config", "--local", "core.ignorecase")
GIT_TRUE = "true"
GIT_FALSE = "false"
REMOTE_ADD = ("remote", "add", REMOTE_NAME)
FETCH_ORIGIN = ("fetch", "-q", REMOTE_NAME)
MERGE_NO_EDIT = ("merge", "-q", "--no-edit")
CLONE_QUIET = ("clone", "-q")
CAT_FILE_EXISTS = ("cat-file", "-e")
QUIET_FLAG = "-q"
FORCE_FLAG = "--force"
OBJECT_FORMAT_OPTION = "--object-format={name}"
SHA1 = "sha1"
SHA256 = "sha256"
OBJECT_FORMATS = (SHA1, SHA256)
OBJECT_NAME_LENGTHS = {SHA1: 40, SHA256: 64}
#: The branches and directories of the #176 rows.
LEAK_BRANCH = "leak"
CLEAN_BRANCH = "clean"
CONTRAST_BRANCH = "contrast"
ONE_BRANCH = "one"
TWO_BRANCH = "two"
GONE_BRANCH = "gone"
FEATURE_BRANCH = "feature"
OTHER_CLONE_DIR_NAME = "other-clone"
UPSTREAM_DIR_NAME = "upstream"
#: The exclude entries a row adds and the paths its commits carry: Rule 8 hides the marker by its own entry and
#: `.claude` whole; every no-commit checkout here hides `/scripts/`.
MARKER_ENTRY = "/.claude/FRAMEWORK_COMMIT"
MARKER_PATH = ".claude/FRAMEWORK_COMMIT"
CLAUDE_ENTRY = "/.claude"
SETTINGS_PATH = ".claude/settings.json"
NEW_SETTINGS_PATH = ".claude/new.json"
LEAKED_PATH = "scripts/leaked.py"
MIXED_CASE_PATH = "Scripts/Leaked.py"
ONE_PATH = "scripts/one.py"
APP_PATH = "src/app.py"
#: Paths that start like a framework path or hold its name and lie below none: `scripts` and `venv` are framework
#: paths of these checkouts.
NEAR_MISS_PATHS = ("scriptsx/app.py", "src/scripts/app.py", "venv.txt")
#: Lines that name no framework path (`install_mode._named_path`): a glob, a `?`, a bracket, a negation, no anchor;
#: and a path that each of them hides from git or names.
GLOB_ENTRIES = ("/glob*/", "/what?/", "/[br]acket/", "!/negated/", "unanchored/")
GLOB_PATHS = ("glob-dir/app.py", "whats/app.py", "racket/app.py", "negated/app.py", "unanchored/app.py")
LEAK_BYTES = b"a framework file that the push must not carry\n"
CLEAN_BYTES = b"a file of the target's own\n"
CHANGED_BYTES = b"a change of the target's own\n"
LEAK_MESSAGE = "carry a framework path"
CLEAN_MESSAGE = "a change of the target's own"
REMOVE_MESSAGE = "take the framework path out again"
MOVED_MESSAGE = "moved by another clone"
UPSTREAM_MESSAGE = "a file the upstream tracks"
#: A root commit of its own branch (#176 change.md Terms, changed paths; verify-iteration-01 V1).
ROOT_BRANCH = "fresh"
ROOT_MESSAGE = "a first commit of a branch of its own"
CHECKOUT_ORPHAN = ("checkout", "-q", "--orphan")
ROOTS_OF = ("rev-list", "--max-parents=0")
#: A framework path the remote's own history adds and a later commit of it deletes (verify-iteration-01 V2, V3).
GONE_PATH = ".claude/gone.json"
#: The texts of the guard's lines (change.md AC-1, AC-5), asserted as stable substrings.
TEXT_REMEDY = "git rm --cached"
TEXT_PATHS_UNREADABLE = "framework paths cannot be read"
TEXT_PUSHED_LINE = "pushed line"
TEXT_QUERY = "query"
#: Where `<common>/info/exclude` ends in a main checkout, matched against a line whose `\` are read as `/`: the guard
#: may show the path with either separator on Windows.
EXCLUDE_SHOWN = f"{GIT_DIR_NAME}/{EXCLUDE_RELATIVE.as_posix()}"
WINDOWS_SEPARATOR = "\\"
POSIX_SEPARATOR = "/"
#: An exclude file that names no framework path: a comment, a glob, no anchor, a negation, `/` alone and `//`.
ENTRYLESS_EXCLUDE = (
    b"# git ls-files --others --exclude-from=.git/info/exclude\n*.pyc\nvenv/\n!/negated\n/\n//\n/glob*/\n"
)
EXCLUDE_MISSING = "a missing exclude file"
EXCLUDE_UNREADABLE = "an exclude file that cannot be read (a directory in its place)"
EXCLUDE_ENTRYLESS = "an exclude file that names no framework path"
#: AC-5's why for each exclude case, as the BLOCKED line says it after the exclude file (verify-iteration-01 V4).
EXCLUDE_WHY = {
    EXCLUDE_MISSING: "does not exist",
    EXCLUDE_UNREADABLE: "cannot be read: ",
    EXCLUDE_ENTRYLESS: "names no framework path",
}
#: The local ref of every malformed line, and the shapes of AC-5's malformed lines.
MALFORMED_REF = "refs/heads/malformed"
NOT_HEX_DIGIT = "g"
MALFORMED_LINES = (
    pytest.param("{ref}\n", id="one-field"),
    pytest.param("{ref} {local} refs/heads/main\n", id="three-fields"),
    pytest.param("{ref} {upper} refs/heads/main {zero}\n", id="an-upper-case-object-name"),
    pytest.param("{ref} {short} refs/heads/main {zero}\n", id="an-object-name-one-digit-short"),
    pytest.param("{ref} {local} refs/heads/main {not_hex}\n", id="an-object-name-that-is-not-hexadecimal"),
)
#: (case, the bytes of an exclude file, the whole lines `install_mode.whole_lines` reads from them).
EXCLUDE_DATA_CASES: Tuple[Tuple[str, bytes, List[bytes]], ...] = (
    ("no-bytes", b"", []),
    ("one-line-feed", b"\n", [b""]),
    ("line-feed-lines", b"/a\n/b/\n", [b"/a", b"/b/"]),
    ("crlf-lines", b"/a\r\n/b/\r\n", [b"/a", b"/b/"]),
    ("two-carriage-returns", b"/a\r\r\n", [b"/a\r"]),
    ("a-last-line-with-no-line-feed", b"/a\n/b", [b"/a", b"/b"]),
    ("a-crlf-file-whose-last-line-has-no-line-feed", b"/a\r\n/b\r", [b"/a", b"/b"]),
    ("a-carriage-return-inside-a-line", b"/a\rb\n", [b"/a\rb"]),
    ("bytes-that-are-not-utf-8", b"/\xff\n/a\n", [b"/\xff", b"/a"]),
    (
        "rule-8-entries",
        b"# comment\n/.claude\n/reports/\n__pycache__/\n*.py[cod]\n",
        [b"# comment", b"/.claude", b"/reports/", b"__pycache__/", b"*.py[cod]"],
    ),
)
#: (case, one whole line, the path `install_mode._named_path` reads from it, None for none).
EXCLUDE_LINE_CASES: Tuple[Tuple[str, bytes, Optional[str]], ...] = (
    ("an-anchored-file", b"/.claude/FRAMEWORK_COMMIT", ".claude/FRAMEWORK_COMMIT"),
    ("an-anchored-directory", b"/a/", "a"),
    ("a-directory-without-a-trailing-slash", b"/.claude", ".claude"),
    ("a-nested-directory", b"/a/b/", "a/b"),
    ("two-trailing-slashes-drop-one", b"/a//", "a/"),
    ("no-anchor", b"scripts/", None),
    ("a-negation", b"!/a", None),
    ("a-comment", b"#/a", None),
    ("a-leading-space", b" /a", None),
    ("an-asterisk", b"/scripts/*.py", None),
    ("a-question-mark", b"/a?b", None),
    ("a-bracket", b"/[ab]", None),
    ("a-backslash", b"/a\\b", None),
    ("bytes-that-are-not-utf-8", b"/\xff", None),
    ("an-empty-rest", b"/", None),
    ("an-empty-rest-after-one-trailing-slash", b"//", None),
    ("an-empty-line", b"", None),
    ("a-carriage-return-is-kept", b"/a\r", "a\r"),
    ("a-trailing-space-is-kept", b"/a ", "a "),
    ("utf-8-beyond-ascii", "/caf\u00e9".encode(encoding=TEXT_ENCODING), "caf\u00e9"),
)

#: A recorded call: the directory holding the copy's venv, its program, its arguments but the last, the last resolved.
CallKey = Tuple[Path, str, Tuple[str, ...], Optional[Path]]
#: A recorded call of the no-commit rows: the directory holding the copy's venv, its program, its first argument
#: resolved, its other arguments, and its working directory resolved.
CheckKey = Tuple[Path, str, Optional[Path], Tuple[str, ...], Path]


# --- Loading --------------------------------------------------------------------------------------------------------


@functools.lru_cache(maxsize=1)
def stubs() -> ModuleType:
    """``test/git_hook_stubs.py``, loaded by path once per process, with no ``sys.modules`` entry (its docstring)."""
    assert STUBS_PATH.is_file(), f"{STUBS_PATH} does not exist: the recording tools of issue #209 task 1.1"
    spec = importlib.util.spec_from_file_location(name=STUBS_MODULE, location=STUBS_PATH)
    assert spec is not None and spec.loader is not None, f"{STUBS_PATH} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    spec.loader.exec_module(module=module)
    return module


def load_by_path(*, path: Path, name: str) -> ModuleType:
    """The file ``path`` as the module ``name``, once per process; it is registered in ``sys.modules`` before it runs,
    so its dataclasses resolve their module (as ``test/e2e_installer/e2e_git_hooks.py`` loads its helpers)."""
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(getattr(loaded, ATTRIBUTE_FILE, ""))).resolve() == path:
        return loaded
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    spec.loader.exec_module(module=module)
    return module


#: ``src/payload/test/test_setup_hooks.py``, whose ``MALFORMED_RECORDS`` are AC-2.6's install-mode cases.
SETUP_HOOKS_TESTS = load_by_path(path=SETUP_HOOKS_TESTS_PATH, name=SETUP_HOOKS_TESTS_MODULE)
MALFORMED_INSTALL_RECORDS: Tuple[Tuple[bytes, str], ...] = tuple(getattr(SETUP_HOOKS_TESTS, NAME_MALFORMED_RECORDS))


def load_program(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The hook program, ``templates/githooks/pre-commit``, loaded in process with ``SourceFileLoader`` (it has no
    ``.py`` suffix) under a module name of its own that ``sys.modules`` holds until ``monkeypatch`` is undone, with
    ``sys.dont_write_bytecode`` set so nothing is written beside the template."""
    path = template(name=PRE_COMMIT_HOOK)
    name = f"{PROGRAM_MODULE_PREFIX}{next(_LOAD_COUNT)}"
    loader = importlib.machinery.SourceFileLoader(fullname=name, path=str(path))
    spec = importlib.util.spec_from_loader(name=name, loader=loader)
    assert spec is not None, f"{path} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setattr(target=sys, name=DONT_WRITE_BYTECODE, value=True)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    loader.exec_module(module=module)
    return module


def load_setup_hooks(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """``src/payload/scripts/setup_hooks.py`` loaded by path, afresh, under a name of its own that ``sys.modules``
    holds until ``monkeypatch`` is undone (its dataclasses need the entry)."""
    assert SETUP_HOOKS_PATH.is_file(), f"{SETUP_HOOKS_PATH} is not a file: the setup step of issue #209, design C2"
    name = f"{SETUP_MODULE_PREFIX}{next(_LOAD_COUNT)}"
    spec = importlib.util.spec_from_file_location(name=name, location=SETUP_HOOKS_PATH)
    assert spec is not None and spec.loader is not None, f"{SETUP_HOOKS_PATH} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setattr(target=sys, name=DONT_WRITE_BYTECODE, value=True)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    spec.loader.exec_module(module=module)
    return module


def load_install_mode(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """``src/payload/scripts/install_mode.py`` loaded by path, afresh, under a name of its own that ``sys.modules``
    holds until ``monkeypatch`` is undone (its dataclasses need the entry), ``sys.dont_write_bytecode`` set. Loading it
    puts its own directory first on ``sys.path`` and imports ``framework_settings``, ``framework_update_check`` and
    ``suite_semaphore`` from there; ``sys.path`` and each of those names in ``sys.modules`` are restored after, so a
    module another test imported is neither used here nor replaced."""
    assert INSTALL_MODE_PATH.is_file(), f"{INSTALL_MODE_PATH} is not a file: the install mode of issue #177"
    name = f"{INSTALL_MODE_MODULE_PREFIX}{next(_LOAD_COUNT)}"
    spec = importlib.util.spec_from_file_location(name=name, location=INSTALL_MODE_PATH)
    assert spec is not None and spec.loader is not None, f"{INSTALL_MODE_PATH} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setattr(target=sys, name=DONT_WRITE_BYTECODE, value=True)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    saved_path = list(sys.path)
    saved_siblings = {sibling: sys.modules.pop(sibling, None) for sibling in INSTALL_MODE_SIBLINGS}
    try:
        spec.loader.exec_module(module=module)
    finally:
        for sibling, saved in saved_siblings.items():
            sys.modules.pop(sibling, None)
            if saved is not None:
                sys.modules[sibling] = saved
        sys.path[:] = saved_path
    return module


def require(*, module: ModuleType, names: Sequence[str], what: str) -> None:
    """Each of ``names`` is defined by ``module``, which ``what`` names: an assertion, never an ``AttributeError``."""
    missing = [name for name in names if not hasattr(module, name)]
    assert not missing, f"{what} defines no {missing} (issue #179, design C1 and C2)"


def defined(*, module: ModuleType, name: str, what: str) -> Any:
    """``module``'s ``name``, which ``what`` names, looked up with ``getattr(module, name, None)`` and asserted to be
    there first, so a row whose name the program lacks fails on an assertion, never an ``AttributeError``."""
    value = getattr(module, name, None)
    assert value is not None, f"{what} defines no {name} (issue #179, verify iteration 01)"
    return value


# --- The templates --------------------------------------------------------------------------------------------------


def template(*, name: str) -> Path:
    path = GIT_HOOKS_SOURCE / name
    assert path.is_file(), f"{path} does not exist"
    return path


def parsed(*, path: Path) -> ast.Module:
    """``path`` parsed as Python 3.9; a file that does not parse fails the row on an assertion naming the error."""
    source = path.read_bytes().decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    try:
        return ast.parse(source=source, filename=str(path), feature_version=PYTHON_FLOOR)
    except SyntaxError as error:
        raise AssertionError(
            f"{path} does not parse as Python {PYTHON_FLOOR}: line {error.lineno}: {error.msg}: {error.text!r}"
        ) from None


def imported_top_names(*, tree: ast.Module) -> List[str]:
    """The top-level module of every import in ``tree``; a relative import fails the row."""
    names: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name.split(sep=MODULE_SEPARATOR)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module, f"absolute imports only: line {node.lineno}"
            names.append(node.module.split(sep=MODULE_SEPARATOR)[0])
    return names


def first_difference(*, left: bytes, right: bytes) -> int:
    for index, (left_byte, right_byte) in enumerate(zip(left, right)):
        if left_byte != right_byte:
            return index
    return min(len(left), len(right))


class NotAConstantError(ValueError):
    """A module-level value that is no literal, no name of an earlier constant, and no tuple or list of those."""

    def __init__(self, message: str, details: Optional[Any] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


def constant_value(*, node: ast.expr, known: Mapping[str, object]) -> object:
    """The value of a module-level expression made of literals, names of earlier constants, tuples and lists (a list
    as a tuple); anything else raises ``NotAConstantError``."""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name) and node.id in known:
        return known[node.id]
    if isinstance(node, (ast.Tuple, ast.List)):
        return tuple(constant_value(node=element, known=known) for element in node.elts)
    raise NotAConstantError(message=ast.dump(node=node))


def module_constants(*, path: Path) -> Dict[str, object]:
    """Every module-level name of ``path`` that one assignment binds to a constant value (``constant_value``), read
    with ``ast``: the module is not run."""
    known: Dict[str, object] = {}
    for node in parsed(path=path).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target, value = node.targets[0].id, node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            target, value = node.target.id, node.value
        else:
            continue
        try:
            known[target] = constant_value(node=value, known=known)
        except NotAConstantError:
            continue
    return known


def setup_hooks_constants(*, names: Sequence[str]) -> Dict[str, object]:
    """The module-level constants ``names`` of ``setup_hooks.py``, read with ``ast`` inside a row
    (``module_constants``), each asserted to be there first: names #229 adds are never read at import."""
    constants = module_constants(path=SETUP_HOOKS_PATH)
    missing = [name for name in names if name not in constants]
    assert not missing, f"setup_hooks.py has no constant module-level value for {missing} (issue #229, design C2)"
    return {name: constants[name] for name in names}


def header_lines() -> Tuple[bytes, ...]:
    """Lines one and two of both hook files, each without its line feed (#229 design § The header): ``#!/bin/sh``, then
    ``HEADER_SECOND_LINE`` built from ``setup_hooks.RECORD_KEY`` and ``setup_hooks.HOOK_COMMANDS[0]``."""
    constants = setup_hooks_constants(names=(NAME_RECORD_KEY, NAME_HOOK_COMMANDS))
    key = constants[NAME_RECORD_KEY]
    commands = constants[NAME_HOOK_COMMANDS]
    assert isinstance(key, str) and key, f"setup_hooks.{NAME_RECORD_KEY} is {key!r}, not a config key"
    assert isinstance(commands, tuple) and commands and isinstance(commands[0], str), (
        f"setup_hooks.{NAME_HOOK_COMMANDS} is {commands!r}, not a tuple of command names"
    )
    second = HEADER_SECOND_LINE.format(key=key, command=commands[0])
    return HEADER_FIRST_LINE, second.encode(encoding=ASCII)


# --- Files ----------------------------------------------------------------------------------------------------------


def write_file(*, path: Path, data: bytes) -> None:
    """``data`` written to ``path`` exactly, its parents made."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def write_executable(*, path: Path, data: bytes) -> None:
    write_file(path=path, data=data)
    os.chmod(path=path, mode=EXECUTABLE_MODE)


def copy_hooks(*, destination: Path, pairs: Sequence[Tuple[str, str]]) -> Path:
    """``destination`` holding, for each ``(template, name)`` pair, a copy of the template under that name, each with
    its execute bit."""
    destination.mkdir()
    for source_name, name in pairs:
        copied = destination / name
        shutil.copyfile(src=template(name=source_name), dst=copied)
        os.chmod(path=copied, mode=EXECUTABLE_MODE)
    return destination


def ref_lines(*, size: int, local: str = LOCAL_OBJECT, remote: str = REMOTE_OBJECT) -> bytes:
    """A pre-push standard input of at least ``size`` bytes, one ref per line, each naming the local object ``local``
    and the remote object ``remote``."""
    lines: List[str] = []
    total = 0
    while total < size:
        line = REF_LINE.format(index=len(lines), local=local, remote=remote)
        lines.append(line)
        total += len(line)
    return "".join(lines).encode(encoding=ASCII)


def pushed_line(*, local_ref: str, local: str, remote_ref: str, remote: str) -> bytes:
    """One line git writes to a pre-push hook (git-scm githooks, pre-push)."""
    text = PUSHED_LINE.format(local_ref=local_ref, local=local, remote_ref=remote_ref, remote=remote)
    return text.encode(encoding=ASCII)


def init_arguments(*, command: Sequence[str], object_format: Optional[str]) -> Tuple[str, ...]:
    """``command`` (``git init`` or ``git init --bare``), with ``--object-format=<object_format>`` where it is given."""
    if object_format is None:
        return tuple(command)
    return (*command, OBJECT_FORMAT_OPTION.format(name=object_format))


def json_bytes(*, document: object) -> bytes:
    """``document`` as JSON, indent 2, and a line feed: the form ``install_mode`` and the setup step write."""
    return f"{json.dumps(obj=document, indent=JSON_INDENT)}{JSON_LINE_END}".encode(encoding=TEXT_ENCODING)


def write_mode_record(*, common: Path, mode: str) -> Path:
    """The install-mode record ``<common>/framework-install-mode.json`` holding ``mode``."""
    path = common / INSTALL_RECORD_NAME
    write_file(path=path, data=json_bytes(document={FIELD_MODE: mode}))
    return path


def write_chain_record(*, common: Path, scope: Optional[str], value: Optional[str]) -> Path:
    """The chain record ``<common>/framework-hooks-chain.json`` as the setup step writes it (#179 design C4)."""
    path = common / CHAIN_RECORD_NAME
    write_file(path=path, data=json_bytes(document={FIELD_SCOPE: scope, FIELD_VALUE: value}))
    return path


def write_root_record(*, common: Path, value: str) -> Path:
    """``<common>/framework-root.json`` naming ``value`` (issue #182, design D1)."""
    path = common / ROOT_RECORD_NAME
    write_file(path=path, data=json.dumps(obj={ROOT_MEMBER: value}).encode(encoding=TEXT_ENCODING))
    return path


def write_stand_ins(*, root: Path, scripts: Sequence[Path]) -> None:
    """A stand-in file at each of ``scripts`` under ``root``: the recording ``python`` only records its path."""
    for relative in scripts:
        text = STAND_IN_TEXT.format(name=relative.as_posix())
        write_file(path=root / relative, data=text.encode(encoding=TEXT_ENCODING))


def exclude(*, common: Path, entries: Sequence[str]) -> None:
    """``entries`` appended to the clone's exclude file, one per line, every byte it held kept."""
    path = common / EXCLUDE_RELATIVE
    prior = path.read_bytes() if path.is_file() else b""
    separator = LINE_END if prior and not prior.endswith(LINE_END) else b""
    added = b"".join(entry.encode(encoding=ASCII) + LINE_END for entry in entries)
    write_file(path=path, data=prior + separator + added)


def work_tree_files(*, top: Path) -> Dict[str, bytes]:
    """Every file of the work tree at ``top`` but those under its ``.git``, by its ``/``-separated relative path."""
    return {
        path.relative_to(top).as_posix(): path.read_bytes()
        for path in sorted(top.rglob(pattern="*"))
        if path.is_file() and path.relative_to(top).parts[0] != GIT_DIR_NAME
    }


def chained_stub_source() -> bytes:
    """The chained stub's program, this module's constants written in as literals."""
    literals = {
        "log_suffix": STUB_LOG_SUFFIX,
        "status_suffix": STUB_STATUS_SUFFIX,
        "field_directory": STUB_FIELD_DIRECTORY,
        "field_arguments": STUB_FIELD_ARGUMENTS,
        "field_top": STUB_FIELD_TOP,
        "field_index": STUB_FIELD_INDEX,
        "field_sentinel": STUB_FIELD_SENTINEL,
        "field_git_dir": STUB_FIELD_GIT_DIR,
        "field_stdin": STUB_FIELD_STDIN,
        "index_variable": INDEX_VARIABLE,
        "sentinel_variable": SENTINEL_VARIABLE,
        "git_dir_variable": GIT_DIR_VARIABLE,
    }
    source = CHAINED_STUB_TEMPLATE.substitute(**{name: repr(value) for name, value in literals.items()})
    return source.encode(encoding=TEXT_ENCODING)


def stub_log(*, stub: Path) -> Path:
    return stub.with_name(name=f"{stub.name}{STUB_LOG_SUFFIX}")


def stub_entries(*, stub: Path) -> List[Dict[str, Any]]:
    """Every entry ``stub`` logged, in order; none where it never ran."""
    log = stub_log(stub=stub)
    if not log.is_file():
        return []
    text = log.read_bytes().decode(encoding=TEXT_ENCODING)
    return [json.loads(s=line) for line in text.splitlines() if line.strip()]


def described_entries(*, entries: Sequence[Mapping[str, Any]]) -> str:
    """``entries`` with each standard input shown by its length, not its bytes."""
    shown = [
        {**entry, STUB_FIELD_STDIN: f"<{len(str(entry.get(STUB_FIELD_STDIN, ''))) // 2} bytes>"} for entry in entries
    ]
    return json.dumps(obj=shown)


def stub_input(*, entry: Mapping[str, Any]) -> bytes:
    return bytes.fromhex(str(entry[STUB_FIELD_STDIN]))


# --- Child processes ------------------------------------------------------------------------------------------------


def run_bounded(*, argv: Sequence[str], cwd: Path, environment: Dict[str, str]) -> subprocess.CompletedProcess[str]:
    """``argv`` from ``cwd`` with ``environment`` and no standard input, both streams captured as text, bounded; a child
    that overruns its bound fails the row on an assertion."""
    try:
        return subprocess.run(
            args=list(argv),
            cwd=str(cwd),
            env=environment,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding=TEXT_ENCODING,
            errors=DECODE_ERRORS,
            timeout=CHILD_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as expired:
        raise AssertionError(f"{list(argv)} in {cwd} did not end within {CHILD_TIMEOUT_SECONDS} s") from expired


def outcome(*, completed: subprocess.CompletedProcess[str]) -> str:
    return (
        f"{completed.args}: exit {completed.returncode}\n--- stdout\n{completed.stdout}\n--- stderr\n{completed.stderr}"
    )


def output_of(*, completed: subprocess.CompletedProcess[str]) -> str:
    """Both streams of a git command: git passes a hook's output to its standard error."""
    return f"{completed.stdout}{completed.stderr}"


def identity_options() -> List[str]:
    return [part for setting in IDENTITY_SETTINGS for part in (CONFIG_FLAG, setting)]


def feed(*, stream: IO[bytes], data: bytes, errors: List[str]) -> None:
    """``data`` written to ``stream``, then ``stream`` closed; each ``OSError`` either step raises is kept in
    ``errors`` (``BrokenPipeError`` on POSIX, ``EINVAL`` on Windows when the reader has gone)."""
    try:
        stream.write(data)
    except OSError as error:
        errors.append(f"write: {error!r}")
    try:
        stream.close()
    except OSError as error:
        errors.append(f"close: {error!r}")


@dataclass(frozen=True)
class FedRun:
    """A hook started directly with a standard input: its argv, its exit status, the ``OSError`` texts of writing
    that input, whether the write outlived its bound, both streams, and its standard error alone (#176)."""

    argv: Tuple[str, ...]
    returncode: int
    write_errors: Tuple[str, ...]
    stalled: bool
    output: str
    stderr: str = ""

    def described(self) -> str:
        return f"{list(self.argv)}: exit {self.returncode}, write errors {list(self.write_errors)}\n{self.output}"


def wait_bounded(*, process: subprocess.Popen[bytes], argv: Sequence[str]) -> int:
    try:
        return process.wait(timeout=CHILD_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired as expired:
        process.kill()
        process.wait()
        raise AssertionError(f"{list(argv)} did not end within {CHILD_TIMEOUT_SECONDS} s") from expired


def call_key(*, directory: str, program: str, arguments: Sequence[str]) -> CallKey:
    last = Path(arguments[-1]).resolve() if arguments else None
    return Path(directory).resolve(), program, tuple(arguments[:-1]), last


def stage_call(*, root: Path, stage: Sequence[str], config: Path) -> CallKey:
    """The call of a ``pre-commit`` stage from the venv of ``root`` with ``config`` (UB-1, UB-2)."""
    return call_key(directory=str(root), program=PROGRAM_PRE_COMMIT, arguments=(*stage, str(config)))


def runner_call(*, root: Path) -> CallKey:
    """The venv ``python`` of ``root`` running ``<root>/scripts/run_tests.py`` (UB-2)."""
    return call_key(directory=str(root), program=PROGRAM_PYTHON, arguments=(str(root / RUNNER_RELATIVE),))


def check_key(*, call: Any) -> CheckKey:
    """A recorded call (``git_hook_stubs.RecordedCall``) with its paths resolved: its ``cwd`` is ``/``-separated, its
    arguments keep the form the hook gave them."""
    arguments = tuple(call.arguments)
    first = Path(arguments[0]).resolve() if arguments else None
    return Path(call.directory).resolve(), call.program, first, arguments[1:], Path(call.cwd).resolve()


def full_checks(*, root: Path, top: Path) -> List[CheckKey]:
    """The full checks of #179's glossary as the recorder records them: the venv ``python`` of ``root`` running
    ``<root>/scripts/run_checks.py --group lint --group types --group security``, then ``<root>/scripts/run_tests.py``
    with no argument, each from ``top``."""
    directory = root.resolve()
    cwd = top.resolve()
    return [
        (directory, PROGRAM_PYTHON, (root / CHECKS_RELATIVE).resolve(), CHECKS_GROUPS, cwd),
        (directory, PROGRAM_PYTHON, (root / RUNNER_RELATIVE).resolve(), (), cwd),
    ]


def words_after_pip_install(*, line: str) -> List[str]:
    """The words of ``line`` after ``pip install``, up to a word that opens a reference; none without ``pip
    install``."""
    words = line.split()
    for index in range(len(words) - len(PIP_INSTALL) + 1):
        if tuple(words[index : index + len(PIP_INSTALL)]) == PIP_INSTALL:
            rest = words[index + len(PIP_INSTALL) :]
            return list(itertools.takewhile(lambda word: not word.startswith(REFERENCE_OPENING), rest))
    return []


def rule_8_pip_words() -> List[str]:
    """The ``pip install`` words of Rule 8's Part 4 row in ``prompts/setup-claude.txt``: the code span that holds
    ``pip install``."""
    text = SETUP_PROMPT_PATH.read_bytes().decode(encoding=TEXT_ENCODING)
    assert RULE_8_HEADING in text, f"{SETUP_PROMPT_PATH} holds no {RULE_8_HEADING!r} heading"
    start = text.index(RULE_8_HEADING)
    end = text.find(SECTION_RULE, start)
    rows = [
        line for line in text[start : end if end >= 0 else len(text)].splitlines() if line.startswith(PART_4_ROW_PREFIX)
    ]
    assert len(rows) == 1, f"Rule 8 holds {len(rows)} rows starting {PART_4_ROW_PREFIX!r}, not one: {rows}"
    spans = [span for span in rows[0].split(sep=CODE_SPAN)[1::2] if " ".join(PIP_INSTALL) in span]
    assert len(spans) == 1, f"Rule 8's Part 4 row holds {len(spans)} code spans with pip install, not one: {rows[0]}"
    words = words_after_pip_install(line=spans[0])
    assert words, f"Rule 8's Part 4 code span names no package: {spans[0]!r}"
    return words


# --- The git world of one row ---------------------------------------------------------------------------------------


class World:
    """One hook row's git world under ``base``: its system and global config files, an empty hooks directory for the
    fixture's own git commands, a copy of the templates, the recording venv whose ``calls.log`` it empties, the
    entries a row adds to every child's mapping, the names a row drops from it, and the chained stubs it wrote."""

    def __init__(self, *, base: Path, recording: Path) -> None:
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        self.base = base
        self.recording = recording
        self.system = base / SYSTEM_CONFIG_NAME
        self.global_config = base / GLOBAL_CONFIG_NAME
        self.no_hooks = base / NO_HOOKS_DIR_NAME
        for config_file in (self.system, self.global_config):
            write_file(path=config_file, data=b"")
        self.no_hooks.mkdir()
        self.hooks = copy_hooks(
            destination=base / HOOKS_COPY_DIR_NAME, pairs=tuple((name, name) for name in GIT_HOOK_NAMES)
        )
        self.extra: Dict[str, str] = {}
        #: Names dropped from every child's mapping, compared without case (Windows keeps no case in them).
        self.omitted: List[str] = []
        self.stubs: List[Path] = []
        stubs().calls_log(venv=recording).write_bytes(data=b"")

    def variables(self) -> Dict[str, str]:
        """The isolation: git's system and global files, and the ceiling at the parent of ``base``."""
        return {
            CONFIG_SYSTEM_VARIABLE: str(self.system),
            CONFIG_GLOBAL_VARIABLE: str(self.global_config),
            CEILING_VARIABLE: str(self.base.parent),
        }

    def isolate(self, *, patch: pytest.MonkeyPatch) -> None:
        """Set the isolation in this process's environment until ``patch`` is undone."""
        for name, value in self.variables().items():
            patch.setenv(name=name, value=value)
        patch.delenv(name=NO_SYSTEM_VARIABLE, raising=False)

    def environment(self) -> Dict[str, str]:
        """A child's environment: this process's less every ``GIT_`` variable (a ``GIT_DIR`` set by a hook that runs
        the suite would point git elsewhere), the project-dir variables, ``PYTHONPATH`` and the row's ``omitted``
        names, then the isolation and the row's own entries."""
        omitted = {name.upper() for name in self.omitted}
        inherited = {
            name: value
            for name, value in os.environ.items()
            if not name.upper().startswith(GIT_VARIABLE_PREFIX)
            and name.upper() not in REMOVED_VARIABLES
            and name.upper() not in omitted
        }
        return {**inherited, **self.variables(), **self.extra}

    def run_git(
        self, *, cwd: Path, args: Sequence[str], hooks: Optional[Path] = None
    ) -> subprocess.CompletedProcess[str]:
        """``git -C <cwd> <identity> -c core.hooksPath=<hooks> <args>``: hooks off unless ``hooks`` is given."""
        hooks_path = (self.no_hooks if hooks is None else hooks).as_posix()
        argv = [
            GIT_PROGRAM,
            DIRECTORY_FLAG,
            cwd.as_posix(),
            *identity_options(),
            CONFIG_FLAG,
            f"{HOOKS_PATH_SETTING}={hooks_path}",
            *args,
        ]
        return run_bounded(argv=argv, cwd=cwd, environment=self.environment())

    def git_ok(self, *, cwd: Path, args: Sequence[str]) -> str:
        """One git command of the fixture, hooks off; a failure is an assertion that names it."""
        completed = self.run_git(cwd=cwd, args=args)
        assert completed.returncode == EXIT_OK, f"git {' '.join(args)} in {cwd} failed; {outcome(completed=completed)}"
        return completed.stdout

    def checkout(
        self,
        *,
        programs: Sequence[str] = TOOL_PROGRAMS,
        statuses: Optional[Mapping[str, int]] = None,
        record: Optional[str] = None,
    ) -> Path:
        """A main checkout with no root record: one commit, a ``.pre-commit-config.yaml`` of its own, in its ``venv/``
        a copy of the recording launcher for each of ``programs``, exiting with ``statuses``, and the install-mode
        record holding ``record`` where it is given."""
        path = self.base / PROJECT_DIR_NAME
        path.mkdir()
        self.git_ok(cwd=path, args=INIT)
        self.git_ok(cwd=path, args=(*EMPTY_COMMIT, BASE_MESSAGE))
        write_file(path=path / PRE_COMMIT_CONFIG, data=CONFIG_TEXT.encode(encoding=TEXT_ENCODING))
        if programs:
            stubs().copy_tools(venv=self.recording, root=path, programs=programs, statuses=statuses)
        if record is not None:
            write_mode_record(common=path / GIT_DIR_NAME, mode=record)
        return path

    def no_commit_checkout(
        self,
        *,
        programs: Sequence[str] = TOOL_PROGRAMS,
        statuses: Optional[Mapping[str, int]] = None,
        scripts: Sequence[Path] = (CHECKS_RELATIVE, RUNNER_RELATIVE),
        object_format: Optional[str] = None,
    ) -> Path:
        """A main checkout of a no-commit install: one commit, the install-mode record holding ``no-commit``, in its
        ``venv/`` the recording launcher for each of ``programs`` exiting with ``statuses``, a stand-in at each of
        ``scripts``, and an exclude file that hides ``venv/`` and ``scripts/``; no ``.pre-commit-config.yaml``. Its
        objects are of ``object_format`` (``git init --object-format``) where it is given (#176 AC-4)."""
        path = self.base / PROJECT_DIR_NAME
        path.mkdir()
        self.git_ok(cwd=path, args=init_arguments(command=INIT, object_format=object_format))
        self.git_ok(cwd=path, args=(*EMPTY_COMMIT, BASE_MESSAGE))
        if programs:
            stubs().copy_tools(venv=self.recording, root=path, programs=programs, statuses=statuses)
        write_stand_ins(root=path, scripts=scripts)
        exclude(common=path / GIT_DIR_NAME, entries=EXCLUDED_ENTRIES)
        write_mode_record(common=path / GIT_DIR_NAME, mode=MODE_NO_COMMIT)
        return path

    def framework_hooks(self, *, common: Path, mirrors: Sequence[str] = ()) -> Path:
        """``<common>/framework-hooks`` holding the templates as ``pre-commit`` and ``pre-push`` and a copy of
        ``pre-commit`` under each of ``mirrors``, as the setup step places them (#179 design C4)."""
        pairs = (*((name, name) for name in GIT_HOOK_NAMES), *((PRE_COMMIT_HOOK, mirror) for mirror in mirrors))
        return copy_hooks(destination=common / FRAMEWORK_HOOKS_DIR_NAME, pairs=pairs)

    def chained_stub(
        self, *, directory: Path, name: str, status: Optional[int] = None, mode: int = EXECUTABLE_MODE
    ) -> Path:
        """A chained stub ``<directory>/<name>`` with ``mode``, exiting with ``status`` (0 where it is None)."""
        stub = directory / name
        write_file(path=stub, data=chained_stub_source())
        os.chmod(path=stub, mode=mode)
        if status is not None:
            write_file(path=stub.with_name(name=f"{name}{STUB_STATUS_SUFFIX}"), data=str(status).encode(encoding=ASCII))
        self.stubs.append(stub)
        return stub

    def logged_stubs(self) -> List[Path]:
        """The chained stubs of this row that logged an entry, in the order they were written."""
        return [stub for stub in self.stubs if stub_entries(stub=stub)]

    def reference_entry(self, *, stub: Path, cwd: Path) -> Dict[str, Any]:
        """The entry ``stub`` logs when git runs it itself from ``cwd``, ``core.hooksPath`` naming its directory: what
        git gives the hook it would have run without the framework. The log is removed after."""
        completed = self.run_git(cwd=cwd, args=(*EMPTY_COMMIT, REFERENCE_MESSAGE), hooks=stub.parent)
        shown = outcome(completed=completed)
        assert completed.returncode == EXIT_OK, f"git did not run {stub} itself; {shown}"
        entries = stub_entries(stub=stub)
        assert len(entries) == 1, f"run by git itself, {stub} logged {described_entries(entries=entries)}; {shown}"
        stub_log(stub=stub).unlink()
        return entries[0]

    def linked_worktree(self, *, checkout: Path) -> Path:
        """A linked worktree of ``checkout`` on a new branch, in a directory beside it."""
        path = self.base / LINKED_DIR_NAME
        self.git_ok(cwd=checkout, args=(*WORKTREE_ADD, LINKED_BRANCH, path.as_posix()))
        assert (path / GIT_DIR_NAME).is_file(), f"{path} holds no .git file: it is no linked worktree"
        return path

    def remote(self, *, object_format: Optional[str] = None) -> Path:
        """A bare repository to push to, its objects of ``object_format`` where it is given (#176 AC-4)."""
        path = self.base / REMOTE_DIR_NAME
        path.mkdir()
        self.git_ok(cwd=path, args=init_arguments(command=INIT_BARE, object_format=object_format))
        return path

    def object_name(self, *, cwd: Path, name: str = HEAD_NAME) -> str:
        """The full object name ``git rev-parse <name>`` prints in ``cwd``, hooks off."""
        return self.git_ok(cwd=cwd, args=(REV_PARSE, name)).strip()

    def branch_commit(
        self,
        *,
        cwd: Path,
        branch: str,
        message: str,
        start: Optional[str] = None,
        added: Optional[Mapping[str, bytes]] = None,
        cached: Optional[Mapping[str, bytes]] = None,
        removed: Sequence[str] = (),
    ) -> str:
        """A commit on ``branch`` in the checkout ``cwd``, hooks off, and its full name (#176). The branch is first
        reset to ``start`` with ``git checkout -q -f -B`` where it is given, else checked out. Each of ``added`` is
        written and staged with ``git add -f``; each of ``cached`` is staged with ``git update-index --add --cacheinfo``
        alone, its blob written by ``git hash-object -w`` from a file outside the work tree, so no work-tree file and
        no file system's case rule decides its path; each of ``removed`` is unstaged with ``git rm --cached``."""
        if start is None:
            self.git_ok(cwd=cwd, args=(*CHECKOUT_BRANCH, branch))
        else:
            self.git_ok(cwd=cwd, args=(*CHECKOUT_RESET_BRANCH, branch, start))
        written = dict(added or {})
        for relative, data in written.items():
            write_file(path=cwd / relative, data=data)
        if written:
            self.git_ok(cwd=cwd, args=(*ADD_FORCED, *written))
        for relative, data in (cached or {}).items():
            blob_file = self.base / BLOB_FILE_NAME.format(index=next(_LOAD_COUNT))
            write_file(path=blob_file, data=data)
            blob = self.git_ok(cwd=cwd, args=(*HASH_OBJECT, blob_file.as_posix())).strip()
            self.git_ok(cwd=cwd, args=(*CACHEINFO, CACHEINFO_ENTRY.format(blob=blob, path=relative)))
        if removed:
            self.git_ok(cwd=cwd, args=(*REMOVE_CACHED, *removed))
        self.git_ok(cwd=cwd, args=(*COMMIT_WITH_MESSAGE, message))
        return self.object_name(cwd=cwd)

    def written_input(self, *, stub: Path, cwd: Path, args: Sequence[str]) -> bytes:
        """The bytes git writes to the chained pre-push ``stub`` when it runs the stub itself, ``core.hooksPath``
        naming the stub's directory, for the push ``args`` from ``cwd`` (#176 AC-2): the stub is set to exit 1 for
        that push, so git refuses it and the remote keeps its refs. The stub's log and status are removed after."""
        status = stub.with_name(name=f"{stub.name}{STUB_STATUS_SUFFIX}")
        write_file(path=status, data=str(FAILED_STATUS).encode(encoding=ASCII))
        completed = self.run_git(cwd=cwd, args=args, hooks=stub.parent)
        status.unlink()
        shown = outcome(completed=completed)
        assert completed.returncode != EXIT_OK, f"git pushed past {stub}, which it ran set to exit 1; {shown}"
        entries = stub_entries(stub=stub)
        assert len(entries) == 1, f"run by git itself, {stub} logged {described_entries(entries=entries)}; {shown}"
        stub_log(stub=stub).unlink()
        return stub_input(entry=entries[0])

    def remote_refs(self, *, remote: Path) -> str:
        """``git for-each-ref`` in ``remote``: empty while nothing was pushed."""
        return self.git_ok(cwd=remote, args=FOR_EACH_REF)

    def commit(self, *, cwd: Path, hooks: Optional[Path] = None) -> subprocess.CompletedProcess[str]:
        """The judged ``git commit --allow-empty`` from ``cwd`` with the copy of the templates, or ``hooks``."""
        return self.run_git(cwd=cwd, args=(*EMPTY_COMMIT, JUDGED_MESSAGE), hooks=self.hooks if hooks is None else hooks)

    def push(self, *, cwd: Path, remote: Path, hooks: Optional[Path] = None) -> subprocess.CompletedProcess[str]:
        """The judged ``git push <remote> HEAD:refs/heads/main`` from ``cwd`` with the copy of the templates, or
        ``hooks``."""
        return self.run_git(
            cwd=cwd, args=(PUSH, remote.as_posix(), PUSH_REFSPEC), hooks=self.hooks if hooks is None else hooks
        )

    def calls(self) -> List[CallKey]:
        """Every run of a copied launcher since this row began, in order."""
        recorded = stubs().recorded_calls(venv=self.recording)
        return [call_key(directory=call.directory, program=call.program, arguments=call.arguments) for call in recorded]

    def recorded(self) -> List[CheckKey]:
        """Every run of a copied launcher since this row began, in order, as ``check_key`` gives it."""
        return [check_key(call=call) for call in stubs().recorded_calls(venv=self.recording)]

    def run_fed(self, *, hook: Path, cwd: Path, arguments: Sequence[str], data: bytes) -> FedRun:
        """``hook`` started under this interpreter from ``cwd``, ``data`` written to its standard input through
        ``Popen.stdin`` on a thread bounded by the child timeout; both streams go to files, so the hook never blocks
        on its output while the write is in flight."""
        argv = (sys.executable, str(hook), *arguments)
        stdout_path = self.base / HOOK_STDOUT_NAME
        stderr_path = self.base / HOOK_STDERR_NAME
        errors: List[str] = []
        with stdout_path.open(mode="wb") as stdout, stderr_path.open(mode="wb") as stderr:
            process = subprocess.Popen(
                args=list(argv),
                cwd=str(cwd),
                env=self.environment(),
                stdin=subprocess.PIPE,
                stdout=stdout,
                stderr=stderr,
            )
            assert process.stdin is not None, f"{list(argv)} got no standard input pipe"
            writer = threading.Thread(
                target=functools.partial(feed, stream=process.stdin, data=data, errors=errors), daemon=True
            )
            writer.start()
            writer.join(timeout=CHILD_TIMEOUT_SECONDS)
            stalled = writer.is_alive()
            if stalled:
                process.kill()
                writer.join(timeout=CHILD_TIMEOUT_SECONDS)
            returncode = wait_bounded(process=process, argv=argv)
        streams = [
            path.read_bytes().decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
            for path in (stdout_path, stderr_path)
        ]
        return FedRun(
            argv=argv,
            returncode=returncode,
            write_errors=tuple(errors),
            stalled=stalled,
            output="".join(streams),
            stderr=streams[1],
        )


@pytest.fixture(scope="module")
def recording(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The recording venv of ``git_hook_stubs``, built once per module and worker: ``python -m venv`` and the offline
    pip install are the slow steps of this module."""
    return stubs().recording_venv(directory=tmp_path_factory.mktemp(basename=RECORDING_BASENAME) / VENV_DIR_NAME)


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, recording: Path) -> World:
    """The row's git world under ``tmp_path``, its isolation set in this process until the row ends."""
    made = World(base=tmp_path, recording=recording)
    made.isolate(patch=monkeypatch)
    return made


@pytest.fixture(params=(None, MODE_COMMITTED), ids=("no-install-mode-record", "a-committed-record"))
def install_record(request: pytest.FixtureRequest) -> Optional[str]:
    """#179 UB-1: each #209 hook row runs with no install-mode record and under a ``committed`` one."""
    return request.param


@pytest.fixture
def program(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The hook program loaded in process for one row (``load_program``)."""
    return load_program(monkeypatch=monkeypatch)


# --- AC-3.1, #229 UB-4: one Python 3.9 standard-library program in two byte-identical files -------------------------


def test_both_templates_are_byte_identical() -> None:
    """AC-3.1, #229 UB-4, design C1: ``pre-commit`` and ``pre-push`` are one program in two files, so they hold the
    same bytes, the header included."""
    pre_commit = template(name=PRE_COMMIT_HOOK).read_bytes()
    pre_push = template(name=PRE_PUSH_HOOK).read_bytes()

    assert pre_commit == pre_push, (
        f"{PRE_COMMIT_HOOK} ({len(pre_commit)} bytes) and {PRE_PUSH_HOOK} ({len(pre_push)} bytes) differ from byte "
        f"{first_difference(left=pre_commit, right=pre_push)} on"
    )


@pytest.mark.parametrize(argnames="name", argvalues=GIT_HOOK_NAMES)
def test_each_template_parses_as_python_3_9(name: str) -> None:
    """AC-3.1, design C1 "Form": each template parses with ``feature_version=(3, 9)``."""
    tree = parsed(path=template(name=name))

    assert tree.body, f"{name} parses to an empty module"


@pytest.mark.parametrize(argnames="name", argvalues=GIT_HOOK_NAMES)
def test_each_template_imports_only_the_standard_library(name: str) -> None:
    """AC-3.1: every module a template imports is in the standard library, checked as ``test_toolchain_manifest.py``
    ``test_the_tool_imports_only_the_standard_library`` checks it."""
    standard_library = getattr(sys, STDLIB_MODULE_NAMES, None)
    assert standard_library is not None, f"sys.{STDLIB_MODULE_NAMES} needs Python 3.10+; this is {sys.version}"

    imported = imported_top_names(tree=parsed(path=template(name=name)))

    outside = sorted(set(imported) - set(standard_library))
    assert imported and not outside, f"{name} imports outside the standard library: {outside} (all: {imported})"


@pytest.mark.parametrize(argnames="source_name", argvalues=GIT_HOOK_NAMES)
def test_a_copy_under_another_name_exits_1_naming_itself(
    source_name: str, world: World, install_record: Optional[str]
) -> None:
    """AC-3.1, design C1: the program takes its stage from its own file name. A copy named ``commit-msg`` refuses the
    commit git runs it for, naming itself, with no tool started; started directly, it exits 1 naming itself."""
    checkout = world.checkout(record=install_record)
    renamed = copy_hooks(destination=world.base / RENAMED_COPY_DIR_NAME, pairs=((source_name, OTHER_HOOK_NAME),))
    copy = renamed / OTHER_HOOK_NAME

    committed = world.commit(cwd=checkout, hooks=renamed)
    started = run_bounded(argv=(sys.executable, str(copy)), cwd=checkout, environment=world.environment())

    shown = outcome(completed=committed)
    assert committed.returncode != EXIT_OK, (
        f"a copy of {source_name} named {OTHER_HOOK_NAME} let the commit through: {shown}"
    )
    assert OTHER_HOOK_NAME in output_of(completed=committed), f"the refusal does not name {OTHER_HOOK_NAME}: {shown}"
    assert world.calls() == [], f"a copy named {OTHER_HOOK_NAME} started {world.calls()}; {shown}"
    started_shown = outcome(completed=started)
    assert started.returncode == EXIT_OTHER_NAME, f"started directly, the copy did not exit 1: {started_shown}"
    assert OTHER_HOOK_NAME in output_of(completed=started), f"the copy does not name itself: {started_shown}"


# --- #229 C1: the first two lines are the header (superseding #209 AC-3.4's first line, DL-003) ----------------------


@pytest.mark.parametrize(argnames="name", argvalues=GIT_HOOK_NAMES)
def test_the_first_two_lines_are_the_header(name: str) -> None:
    """#229 design C1 and § The header, the restated pin of #209 AC-3.4: the first two lines of each template, each up
    to its line feed, are ``#!/bin/sh`` and the line that reads the local ``setup_hooks.RECORD_KEY`` with one ``git
    config`` call and ``exec``s what it holds, ``setup_hooks.HOOK_COMMANDS[0]`` where nothing is recorded, on the hook's
    own file with git's arguments: ``HEADER_SECOND_LINE`` with both names read with ``ast``."""
    expected = header_lines()

    lines = template(name=name).read_bytes().split(sep=LINE_END, maxsplit=HEADER_LINE_COUNT)

    assert len(lines) > HEADER_LINE_COUNT, f"{name} holds fewer than {HEADER_LINE_COUNT} lines that end in a line feed"
    first_two = tuple(lines[:HEADER_LINE_COUNT])
    assert first_two == expected, f"the first two lines of {name} are {first_two!r}, not {expected!r}"


# --- UB-1: the pre-commit stage from the venv's pre-commit ----------------------------------------------------------


def test_pre_commit_runs_the_stage_with_the_venv_pre_commit(world: World, install_record: Optional[str]) -> None:
    """UB-1: the commit runs ``run --hook-stage pre-commit --config <work tree>/.pre-commit-config.yaml`` from the
    root's ``venv/Scripts/pre-commit.exe`` on Windows, where ``copy_tools`` puts it, and from ``venv/bin/pre-commit``
    elsewhere, where no ``venv/Scripts/pre-commit.exe`` exists; the commit goes through."""
    checkout = world.checkout(record=install_record)

    completed = world.commit(cwd=checkout)

    expected = [stage_call(root=checkout, stage=PRE_COMMIT_STAGE, config=checkout / PRE_COMMIT_CONFIG)]
    calls = world.calls()
    assert calls == expected, f"the hook made the calls {calls}, not {expected}; {outcome(completed=completed)}"
    assert completed.returncode == EXIT_OK, outcome(completed=completed)


def test_pre_commit_takes_venv_scripts_pre_commit_exe_before_venv_bin_pre_commit(
    world: World, install_record: Optional[str]
) -> None:
    """UB-1: with both ``venv/Scripts/pre-commit.exe`` (the recording launcher) and ``venv/bin/pre-commit`` (a decoy no
    one can start) in the root's venv, on every platform, the hook runs the first and the commit goes through."""
    checkout = world.checkout(programs=(), record=install_record)
    venv = checkout / VENV_DIR_NAME
    windows_tool = venv / WINDOWS_SCRIPTS_DIR_NAME / f"{PROGRAM_PRE_COMMIT}{WINDOWS_EXECUTABLE_SUFFIX}"
    windows_tool.parent.mkdir(parents=True)
    shutil.copy2(src=stubs().launcher_of(venv=world.recording), dst=windows_tool)
    write_executable(path=venv / POSIX_SCRIPTS_DIR_NAME / PROGRAM_PRE_COMMIT, data=DECOY_BYTES)

    completed = world.commit(cwd=checkout)

    expected = [stage_call(root=checkout, stage=PRE_COMMIT_STAGE, config=checkout / PRE_COMMIT_CONFIG)]
    calls = world.calls()
    assert calls == expected, f"the hook made the calls {calls}, not {expected}; {outcome(completed=completed)}"
    assert completed.returncode == EXIT_OK, outcome(completed=completed)


# --- UB-2: pre-push reads its input, type-checks, and runs the suite only under the outage marker --------------------


def test_pre_push_reads_a_standard_input_larger_than_a_pipe_buffer(world: World, install_record: Optional[str]) -> None:
    """UB-2: pre-push started with a standard input larger than any pipe buffer, written through ``Popen.stdin`` and
    closed, takes all of it with no ``OSError`` on the writer's side, runs the type check, and exits 0."""
    checkout = world.checkout(record=install_record)
    remote = world.remote()
    data = ref_lines(size=STDIN_BYTES)

    run = world.run_fed(
        hook=world.hooks / PRE_PUSH_HOOK, cwd=checkout, arguments=(REMOTE_NAME, remote.as_posix()), data=data
    )

    assert not run.stalled, f"writing {len(data)} bytes did not end within {CHILD_TIMEOUT_SECONDS} s: {run.described()}"
    assert not run.write_errors, f"writing {len(data)} bytes to the hook's standard input failed: {run.described()}"
    assert run.returncode == EXIT_OK, run.described()
    expected = [stage_call(root=checkout, stage=PRE_PUSH_STAGE, config=checkout / PRE_COMMIT_CONFIG)]
    calls = world.calls()
    assert calls == expected, f"the hook made the calls {calls}, not {expected}; {run.described()}"


@dataclass(frozen=True)
class PushRow:
    """One pre-push row: whether the outage marker and ``scripts/run_tests.py`` exist, the status each tool's copy
    exits with, whether the push goes through, whether the runner is called, and the texts the output holds."""

    marker: bool
    runner: bool
    statuses: Tuple[Tuple[str, int], ...]
    succeeds: bool
    runs_runner: bool
    texts: Tuple[str, ...]


PUSH_ROWS = (
    pytest.param(
        PushRow(
            marker=False,
            runner=True,
            statuses=((PROGRAM_PRE_COMMIT, FAILED_STATUS),),
            succeeds=False,
            runs_runner=False,
            texts=(),
        ),
        id="failed-type-check-fails-the-push",
    ),
    pytest.param(
        PushRow(marker=False, runner=True, statuses=(), succeeds=True, runs_runner=False, texts=(TEXT_NO_OUTAGE,)),
        id="no-outage-marker-runs-no-tests",
    ),
    pytest.param(
        PushRow(
            marker=True,
            runner=True,
            statuses=(),
            succeeds=True,
            runs_runner=True,
            texts=(TEXT_OUTAGE_ACTIVE, OUTAGE_MARKER_LINE, TEXT_CLEAR_MARKER),
        ),
        id="outage-marker-runs-the-runner",
    ),
    pytest.param(
        PushRow(
            marker=True,
            runner=False,
            statuses=(),
            succeeds=False,
            runs_runner=False,
            texts=(TEXT_RUNNER_MISSING, TEXT_RUNNER_SOURCE, TEXT_CLEAR_MARKER),
        ),
        id="outage-marker-missing-runner-fails-the-push",
    ),
    pytest.param(
        PushRow(
            marker=True,
            runner=True,
            statuses=((PROGRAM_PYTHON, FAILED_STATUS),),
            succeeds=False,
            runs_runner=True,
            texts=(TEXT_BLOCKED,),
        ),
        id="outage-marker-failing-run-fails-the-push",
    ),
)


@pytest.mark.parametrize(argnames="row", argvalues=PUSH_ROWS)
def test_pre_push_runs_the_type_check_and_the_suite_only_under_the_outage_marker(
    row: PushRow, world: World, install_record: Optional[str]
) -> None:
    """UB-2: the push runs ``run --hook-stage pre-push --all-files --config <config>`` and fails when it fails; with no
    ``<common>/ci-outage-mode`` it calls no runner; with the marker it runs ``<root>/scripts/run_tests.py`` with the
    venv's ``python``, and a missing runner or a failing run fails the push."""
    checkout = world.checkout(statuses=dict(row.statuses), record=install_record)
    if row.runner:
        write_file(path=checkout / RUNNER_RELATIVE, data=RUNNER_TEXT.encode(encoding=TEXT_ENCODING))
    if row.marker:
        marker_text = f"{OUTAGE_MARKER_LINE}\n"
        write_file(path=checkout / GIT_DIR_NAME / OUTAGE_MARKER_NAME, data=marker_text.encode(encoding=TEXT_ENCODING))
    remote = world.remote()

    completed = world.push(cwd=checkout, remote=remote)

    shown = outcome(completed=completed)
    expected = [stage_call(root=checkout, stage=PRE_PUSH_STAGE, config=checkout / PRE_COMMIT_CONFIG)]
    if row.runs_runner:
        expected.append(runner_call(root=checkout))
    calls = world.calls()
    assert calls == expected, f"the hook made the calls {calls}, not {expected}; {shown}"
    if row.succeeds:
        assert completed.returncode == EXIT_OK, f"the push failed: {shown}"
    else:
        assert completed.returncode != EXIT_OK, f"the push went through: {shown}"
    text = output_of(completed=completed)
    missing = [fragment for fragment in row.texts if fragment not in text]
    assert not missing, f"the output does not hold {missing}: {shown}"


# --- UB-4: a venv without its tools ---------------------------------------------------------------------------------


def test_no_venv_pre_commit_fails_the_commit(world: World, install_record: Optional[str]) -> None:
    """UB-4: with no ``pre-commit`` in the root's venv the commit fails with the bash hook's error and remedy, and no
    tool is started."""
    checkout = world.checkout(programs=(PROGRAM_PYTHON,), record=install_record)

    completed = world.commit(cwd=checkout)

    shown = outcome(completed=completed)
    assert completed.returncode != EXIT_OK, f"the commit went through with no venv pre-commit: {shown}"
    assert world.calls() == [], f"a tool was started: {world.calls()}; {shown}"
    text = output_of(completed=completed)
    missing = [fragment for fragment in (TEXT_NO_PRE_COMMIT, TEXT_VENV_REMEDY) if fragment not in text]
    assert not missing, f"the output does not hold {missing}: {shown}"


def test_no_venv_python_fails_the_push(world: World, install_record: Optional[str]) -> None:
    """UB-4: with no ``python`` in the root's venv the push fails naming the missing interpreter, and no tool is
    started."""
    checkout = world.checkout(programs=(PROGRAM_PRE_COMMIT,), record=install_record)
    remote = world.remote()

    completed = world.push(cwd=checkout, remote=remote)

    shown = outcome(completed=completed)
    assert completed.returncode != EXIT_OK, f"the push went through with no venv python: {shown}"
    assert world.calls() == [], f"a tool was started: {world.calls()}; {shown}"
    assert TEXT_NO_PYTHON in output_of(completed=completed), f"the output does not name the interpreter: {shown}"


def test_venv_python_without_pre_commit_warns_and_skips_the_type_check(
    world: World, install_record: Optional[str]
) -> None:
    """UB-4, design C1, AC-4.2: with ``python`` but no ``pre-commit`` in the root's venv, the push prints the warning,
    whose remedy line is ``Run: pip install -e '.[dev]'`` and names no setup script, records no stage call, and goes
    through."""
    checkout = world.checkout(programs=(PROGRAM_PYTHON,), record=install_record)
    remote = world.remote()

    completed = world.push(cwd=checkout, remote=remote)

    shown = outcome(completed=completed)
    text = output_of(completed=completed)
    assert completed.returncode == EXIT_OK, f"the push failed: {shown}"
    assert world.calls() == [], f"a tool was started: {world.calls()}; {shown}"
    assert TEXT_SKIPPED_TYPE_CHECK in text, f"the output does not hold the warning: {shown}"
    lines = [line.strip() for line in text.splitlines()]
    assert REMEDY_LINE in lines, f"no output line is {REMEDY_LINE!r}: {shown}"
    assert RETIRED_SETUP_SCRIPT not in text, f"the output names {RETIRED_SETUP_SCRIPT}: {shown}"


# --- UB-6: a linked worktree runs the framework root's venv ---------------------------------------------------------


def test_a_linked_worktree_with_no_record_runs_the_main_checkouts_venv(
    world: World, install_record: Optional[str]
) -> None:
    """UB-6: a commit in a linked worktree of a clone with no ``framework-root.json`` runs the pre-commit stage of the
    main checkout's venv, with the linked worktree's own config, and goes through."""
    main = world.checkout(record=install_record)
    linked = world.linked_worktree(checkout=main)
    write_file(path=linked / PRE_COMMIT_CONFIG, data=CONFIG_TEXT.encode(encoding=TEXT_ENCODING))
    record = main / GIT_DIR_NAME / ROOT_RECORD_NAME
    assert not record.exists(), f"{record} exists: this row needs a clone with no record"
    assert not (linked / VENV_DIR_NAME).exists(), f"{linked} holds a venv of its own"

    completed = world.commit(cwd=linked)

    expected = [stage_call(root=main, stage=PRE_COMMIT_STAGE, config=linked / PRE_COMMIT_CONFIG)]
    calls = world.calls()
    assert calls == expected, f"the hook made the calls {calls}, not {expected}; {outcome(completed=completed)}"
    assert completed.returncode == EXIT_OK, outcome(completed=completed)


# --- #179 AC-2.5: the Windows interpreter rule, in process ------------------------------------------------------------


@dataclass(frozen=True)
class FirstLineRow:
    """A chained hook's first bytes and the interpreter name Git for Windows ``parse_interpreter`` reads from them,
    None where it reads none."""

    data: bytes
    name: Optional[str]


FIRST_LINE_ROWS = (
    pytest.param(FirstLineRow(data=b"#!/bin/sh\n", name="sh"), id="bin-sh"),
    pytest.param(FirstLineRow(data=b"#!/bin/sh -e\n", name="sh"), id="bin-sh-with-an-option"),
    pytest.param(FirstLineRow(data=b"#!/usr/bin/env python\n", name="python"), id="env-python"),
    pytest.param(FirstLineRow(data=b"#!/usr/bin/env bash -x\n", name="bash"), id="env-bash-with-an-option"),
    pytest.param(FirstLineRow(data=b"#!C:/Python/python.exe\n", name="python.exe"), id="a-forward-slash-exe-path"),
    pytest.param(FirstLineRow(data=b"#!C:\\Python\\python.exe\n", name="python.exe"), id="a-backslash-exe-path"),
    pytest.param(FirstLineRow(data=b"#!/bin/sh\r\n", name="sh"), id="a-crlf-line-end"),
    pytest.param(FirstLineRow(data=b"#!/opt/\xff\xfe/sh\n", name="sh"), id="bytes-that-are-not-utf-8"),
    pytest.param(FirstLineRow(data=b"#!sh\n", name=None), id="no-separator-gives-no-name"),
    pytest.param(
        FirstLineRow(data=LONG_LINE_PREFIX + b"x" * (BYTES_READ - 1 - len(LONG_LINE_PREFIX)) + LINE_END, name="sh"),
        id="a-line-end-at-the-last-byte-read",
    ),
    pytest.param(
        FirstLineRow(data=LONG_LINE_PREFIX + b"x" * (BYTES_READ - len(LONG_LINE_PREFIX)) + LINE_END, name=None),
        id="no-line-end-within-the-bytes-read",
    ),
    pytest.param(FirstLineRow(data=b"echo no interpreter line\n", name=None), id="no-shebang"),
)


def answering_lookup(*, asked: List[Optional[str]]) -> Callable[..., Optional[str]]:
    """A stand-in for the program's ``lookup`` seam: it keeps each name it is asked for in ``asked`` and answers
    ``FOUND_INTERPRETER`` for it."""

    def lookup(*arguments: Any, **keywords: Any) -> Optional[str]:
        name = keywords.get("name", arguments[0] if arguments else None)
        asked.append(name)
        return FOUND_INTERPRETER.format(name=name)

    return lookup


def comparable(*, argv: Sequence[Any]) -> List[Any]:
    """An argument list with its first element as a ``Path``, whatever type the program gives it, and the rest as
    text."""
    return [Path(str(argv[0])), *[str(part) for part in argv[1:]]] if argv else []


@pytest.mark.parametrize(argnames="row", argvalues=FIRST_LINE_ROWS)
def test_the_first_line_names_the_interpreter_as_git_for_windows_reads_it(
    row: FirstLineRow, program: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.5, design C2 step 4: ``chained_argv(windows=True)``, ``lookup`` patched, names the interpreter as
    ``parse_interpreter`` reads it (the text after the line's last ``/``, else its last ``\\``, up to a space; the word
    after ``env``; nothing without a line end in the first ``MAX_PATH - 1`` bytes), giving it the hook's ``/`` path and
    the arguments; with no name it is ``[str(hook), *arguments]``, as it is with ``windows=False``. A row where a name
    is found runs again with the ``PureWindowsPath`` ``C:\\t\\.git\\hooks\\pre-commit`` and ``first_line`` patched to
    return what it returned for the row's file: the second element is then ``C:/t/.git/hooks/pre-commit``."""
    require(module=program, names=PURE_NAMES, what="the hook program")
    hook = tmp_path / GIT_DIR_NAME / DEFAULT_HOOKS_DIR_NAME / PRE_COMMIT_HOOK
    write_file(path=hook, data=row.data + SECOND_LINE)
    asked: List[Optional[str]] = []
    monkeypatch.setattr(target=program, name=NAME_LOOKUP, value=answering_lookup(asked=asked))

    on_windows = program.chained_argv(hook=hook, arguments=CHAINED_ARGUMENTS, windows=True)

    if row.name is None:
        expected = [str(hook), *CHAINED_ARGUMENTS]
    else:
        expected = [FOUND_INTERPRETER.format(name=row.name), hook.as_posix(), *CHAINED_ARGUMENTS]
    assert comparable(argv=on_windows) == comparable(argv=expected), (
        f"for the first line {row.data[:40]!r}, chained_argv(windows=True) is {on_windows}, not {expected}"
    )
    assert asked == ([] if row.name is None else [row.name]), f"lookup was asked for {asked}, not {row.name!r}"
    asked.clear()
    elsewhere = program.chained_argv(hook=hook, arguments=CHAINED_ARGUMENTS, windows=False)
    assert comparable(argv=elsewhere) == comparable(argv=[str(hook), *CHAINED_ARGUMENTS]), (
        f"chained_argv(windows=False) is {elsewhere}, not [str(hook), *arguments]"
    )
    assert asked == [], f"chained_argv(windows=False) asked lookup for {asked}"
    if row.name is None:
        return
    read = program.first_line(hook=hook)
    monkeypatch.setattr(target=program, name=NAME_FIRST_LINE, value=lambda **_: read)

    from_windows = program.chained_argv(hook=WINDOWS_HOOK, arguments=CHAINED_ARGUMENTS, windows=True)

    expected_windows = [FOUND_INTERPRETER.format(name=row.name), WINDOWS_HOOK_AS_GIT_PASSES_IT, *CHAINED_ARGUMENTS]
    assert comparable(argv=from_windows) == comparable(argv=expected_windows), (
        f"for {WINDOWS_HOOK}, chained_argv(windows=True) is {from_windows}, not {expected_windows}"
    )


@dataclass(frozen=True)
class LookupLayout:
    """The files of ``LOOKUP_FILES`` under a row's directory: the absolute entry, the working directory (which holds
    the relative entry), and the ``search_path`` of the relative entry, then the absolute one."""

    absolute: Path
    working_directory: Path
    search_path: str


def lookup_layout(*, base: Path, monkeypatch: pytest.MonkeyPatch) -> LookupLayout:
    """``LOOKUP_FILES`` written, empty, under ``base``, the relative entry inside the working directory, which
    ``monkeypatch`` makes this process's working directory until the row ends."""
    directories = {label: base / label for label, _ in LOOKUP_FILES}
    working_directory = directories["working-directory"]
    directories["relative"] = working_directory / RELATIVE_ENTRY
    for label, names in LOOKUP_FILES:
        for name in names:
            write_file(path=directories[label] / name, data=b"")
    monkeypatch.chdir(path=working_directory)
    absolute = directories["absolute"]
    return LookupLayout(
        absolute=absolute,
        working_directory=working_directory,
        search_path=os.pathsep.join((RELATIVE_ENTRY, str(absolute))),
    )


def found_path(*, answer: object) -> Optional[Path]:
    """A lookup's answer as a ``Path``, None kept."""
    return None if answer is None else Path(str(answer))


def test_path_lookup_searches_absolute_path_entries_only(
    program: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.5, design C2 step 4: ``path_lookup`` over a ``search_path`` of a relative entry and then an absolute one,
    the working directory a third directory, finds ``sh.exe`` and ``python.exe`` (for ``python`` and for
    ``python.exe``) in the absolute entry; an ``sh.cmd`` there, an ``sh.exe`` in the relative entry and one in the
    working directory are not found, and a name only they hold is not found at all."""
    require(module=program, names=PURE_NAMES, what="the hook program")
    layout = lookup_layout(base=tmp_path, monkeypatch=monkeypatch)
    absolute = layout.absolute
    search_path = layout.search_path

    answers = {name: program.path_lookup(name=name, search_path=search_path) for name in LOOKUP_NAMES}

    found = {name: found_path(answer=answer) for name, answer in answers.items()}
    expected = {
        "sh": absolute / "sh.exe",
        "python.exe": absolute / "python.exe",
        "python": absolute / "python.exe",
        "only-cmd": None,
        "only-relative": None,
        "only-cwd": None,
    }
    assert found == expected, f"path_lookup over {search_path!r} from {layout.working_directory} found {found}"


# --- #229 design C2: the setup step's copies ------------------------------------------------------------------------


def test_the_hook_commands_agree() -> None:
    """#229 design C2, AC-1.1, AC-1.2: read with ``ast``, ``setup_hooks.HOOK_COMMANDS`` equals
    ``hooklib.HOOK_INTERPRETERS``, so the candidates have one order, ``python`` first, and one source; and
    ``setup_hooks.STORE_ALIAS_MARK`` equals ``hooklib.STORE_ALIAS_MARK``, so the setup step passes over the Store alias
    that ``hooklib.is_store_alias`` judges. ``setup_hooks.py`` imports no sibling module, so it holds copies."""
    hooklib = module_constants(path=HOOKLIB_PATH)
    setup_hooks = module_constants(path=SETUP_HOOKS_PATH)
    needed = (
        (HOOKLIB_PATH.name, hooklib, tuple(source for _, source in HOOKLIB_COPIES)),
        (SETUP_HOOKS_PATH.name, setup_hooks, tuple(copy for copy, _ in HOOKLIB_COPIES)),
    )
    missing = [f"{source}: {name}" for source, constants, names in needed for name in names if name not in constants]
    assert not missing, f"no constant module-level value for {missing} (issue #229, design C2)"

    differing = [
        (copy, setup_hooks[copy], source, hooklib[source])
        for copy, source in HOOKLIB_COPIES
        if setup_hooks[copy] != hooklib[source]
    ]
    assert not differing, f"(setup_hooks' copy, its value, hooklib's name, its value) that differ: {differing}"


def test_both_path_lookups_agree(program: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """#229 design C2, AC-1.2: over the layout of ``test_path_lookup_searches_absolute_path_entries_only``, from its
    working directory, ``setup_hooks.find_command(windows=True)`` and the template's ``path_lookup``, of which it is
    the copy, give the same answer for each member of ``setup_hooks.HOOK_COMMANDS`` and for ``sh``, ``only-cmd``,
    ``only-relative`` and ``only-cwd``: the ``<name>.exe`` of the absolute entry where that file exists, else None. A
    relative entry and the working directory are never searched."""
    require(module=program, names=(NAME_PATH_LOOKUP,), what="the hook program")
    setup_hooks = load_setup_hooks(monkeypatch=monkeypatch)
    absent = [name for name in (NAME_FIND_COMMAND, NAME_HOOK_COMMANDS) if not hasattr(setup_hooks, name)]
    assert not absent, f"setup_hooks.py defines no {absent} (issue #229, design C2)"
    find_command = getattr(setup_hooks, NAME_FIND_COMMAND)
    parameters = inspect.signature(obj=find_command).parameters
    keywords = [keyword for keyword in FIND_COMMAND_KEYWORDS if keyword not in parameters]
    assert not keywords, f"{NAME_FIND_COMMAND} takes no {keywords} keyword (issue #229, design C2): {list(parameters)}"
    commands = tuple(getattr(setup_hooks, NAME_HOOK_COMMANDS))
    assert commands, f"setup_hooks.{NAME_HOOK_COMMANDS} is empty"
    layout = lookup_layout(base=tmp_path, monkeypatch=monkeypatch)
    names = (*commands, *AGREEMENT_NAMES)

    answers = [
        (
            name,
            found_path(answer=program.path_lookup(name=name, search_path=layout.search_path)),
            found_path(answer=find_command(name=name, search_path=layout.search_path, windows=True)),
        )
        for name in names
    ]

    candidates = {name: layout.absolute / f"{name}{WINDOWS_EXECUTABLE_SUFFIX}" for name in names}
    rule = {name: file if file.is_file() else None for name, file in candidates.items()}
    wrong = [
        (name, template_answer, setup_answer, rule[name])
        for name, template_answer, setup_answer in answers
        if not template_answer == setup_answer == rule[name]
    ]
    assert not wrong, (
        f"(name, the template's path_lookup, setup_hooks.find_command, the rule's) that differ over "
        f"{layout.search_path!r} from {layout.working_directory}: {wrong}"
    )


# --- #229 design § Testing Strategy: the PATH with one working candidate --------------------------------------------


def one_candidate_environment(*, search_path: str) -> Dict[str, str]:
    """This process's environment with ``search_path`` as the ``PATH`` of a child's mapping only (any spelling of
    ``PATH`` dropped first: Windows keeps no case in variable names)."""
    inherited = {name: value for name, value in os.environ.items() if name.upper() != PATH_VARIABLE}
    return {**inherited, PATH_VARIABLE: search_path}


def test_the_one_candidate_path_runs_only_python3(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """#229 design "The PATH with one working candidate", the PATH of AC-2.1 and AC-5.1: on
    ``git_hook_stubs.python3_only_path``'s PATH, the ``python3`` that ``shutil.which`` finds lies in its first entry
    and, started under ``-I``, prints this interpreter's ``<major>.<minor>``; ``python`` is not found on Windows and,
    elsewhere, is found there and exits 1 under the same arguments. The row names no setup-step name, so it shows the
    fixture working whatever the setup step defines. The working directory is ``tmp_path``, which holds no program."""
    monkeypatch.chdir(path=tmp_path)
    search_path = stubs().python3_only_path(directory=tmp_path / ONE_CANDIDATE_DIR_NAME)
    first_entry = Path(search_path.split(sep=os.pathsep)[0])
    environment = one_candidate_environment(search_path=search_path)
    version = f"{sys.version_info[0]}.{sys.version_info[1]}"

    python3 = shutil.which(cmd=PROGRAM_PYTHON3, path=search_path)
    python = shutil.which(cmd=PROGRAM_PYTHON, path=search_path)

    assert python3 is not None, f"shutil.which finds no {PROGRAM_PYTHON3} on {search_path!r}"
    assert Path(python3).parent.resolve() == first_entry.resolve(), (
        f"the {PROGRAM_PYTHON3} found on {search_path!r} is {python3}, not in its first entry {first_entry}"
    )
    started = run_bounded(
        argv=(python3, ISOLATED_FLAG, PYTHON_CODE_FLAG, VERSION_SOURCE), cwd=tmp_path, environment=environment
    )
    assert started.returncode == EXIT_OK, f"{PROGRAM_PYTHON3} did not run Python: {outcome(completed=started)}"
    assert started.stdout.strip() == version, (
        f"{PROGRAM_PYTHON3} printed {started.stdout.strip()!r}, not this interpreter's {version}: "
        f"{outcome(completed=started)}"
    )
    if ON_WINDOWS:
        assert python is None, f"shutil.which finds {python} for {PROGRAM_PYTHON} on {search_path!r}"
        return
    assert python is not None, f"shutil.which finds no {PROGRAM_PYTHON} on {search_path!r}"
    assert Path(python).parent.resolve() == first_entry.resolve(), (
        f"the {PROGRAM_PYTHON} found on {search_path!r} is {python}, not in its first entry {first_entry}"
    )
    refused = run_bounded(
        argv=(python, ISOLATED_FLAG, PYTHON_CODE_FLAG, VERSION_SOURCE), cwd=tmp_path, environment=environment
    )
    assert refused.returncode == EXIT_FAILED, f"{PROGRAM_PYTHON} did not exit 1: {outcome(completed=refused)}"


# --- #229 AC-2.1: the hooks start with the recorded command ---------------------------------------------------------


def test_the_hooks_start_with_the_recorded_command(world: World) -> None:
    """#229 AC-2.1, design C1 and § Testing Strategy: on ``git_hook_stubs.python3_only_path``'s PATH, given only in
    each child's mapping (every spelling of ``PATH`` dropped first), on which ``python`` is no working candidate and
    ``python3`` is, the judged commit of a checkout with no ``setup_hooks.RECORD_KEY`` fails and starts no tool: the
    control, whose header starts ``HOOK_COMMANDS[0]``. With ``python3``, a member of ``HOOK_COMMANDS``, recorded under
    that local key in the same checkout, the judged commit and a push exit 0 and ``calls.log`` holds the pre-commit
    stage call, then the pre-push stage call: the hooks ran under the recorded command, though ``python`` runs none."""
    constants = setup_hooks_constants(names=(NAME_RECORD_KEY, NAME_HOOK_COMMANDS))
    key = constants[NAME_RECORD_KEY]
    commands = constants[NAME_HOOK_COMMANDS]
    assert isinstance(key, str) and key, f"setup_hooks.{NAME_RECORD_KEY} is {key!r}, not a config key"
    assert isinstance(commands, tuple) and PROGRAM_PYTHON3 in commands, (
        f"setup_hooks.{NAME_HOOK_COMMANDS} is {commands!r}: {PROGRAM_PYTHON3} is no command the setup step records"
    )
    checkout = world.checkout()
    remote = world.remote()
    search_path = stubs().python3_only_path(directory=world.base / ONE_CANDIDATE_DIR_NAME)
    world.omitted.append(PATH_VARIABLE)
    world.extra[PATH_VARIABLE] = search_path

    control = world.commit(cwd=checkout)

    control_shown = outcome(completed=control)
    assert control.returncode != EXIT_OK, (
        f"with no {key} recorded the commit went through on {search_path!r}, whose {PROGRAM_PYTHON} runs no Python: "
        f"{control_shown}"
    )
    assert world.calls() == [], f"with no {key} recorded a tool was started: {world.calls()}; {control_shown}"
    world.git_ok(cwd=checkout, args=(*CONFIG_LOCAL_WRITE, key, PROGRAM_PYTHON3))

    committed = world.commit(cwd=checkout)
    pushed = world.push(cwd=checkout, remote=remote)

    shown = f"{outcome(completed=committed)}\n{outcome(completed=pushed)}"
    assert committed.returncode == EXIT_OK, f"with {key} {PROGRAM_PYTHON3} the commit failed on {search_path}: {shown}"
    assert pushed.returncode == EXIT_OK, f"with {key} {PROGRAM_PYTHON3} the push failed on {search_path}: {shown}"
    expected = [
        stage_call(root=checkout, stage=PRE_COMMIT_STAGE, config=checkout / PRE_COMMIT_CONFIG),
        stage_call(root=checkout, stage=PRE_PUSH_STAGE, config=checkout / PRE_COMMIT_CONFIG),
    ]
    calls = world.calls()
    assert calls == expected, f"the hooks made the calls {calls}, not {expected}; {shown}"


def test_an_interpreter_not_on_path_fails_naming_it(
    program: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.5, design C2 step 4: with ``lookup`` answering None, ``chained_argv(windows=True)`` raises
    ``InterpreterNotFoundError``, a ``GitHookError``, whose lines name the interpreter and the chained hook."""
    require(module=program, names=(*PURE_NAMES, NAME_INTERPRETER_NOT_FOUND, NAME_GIT_HOOK_ERROR), what="the program")
    hook = tmp_path / GIT_DIR_NAME / DEFAULT_HOOKS_DIR_NAME / PRE_PUSH_HOOK
    write_file(path=hook, data=b"#!/usr/bin/env bash -x\n" + SECOND_LINE)
    monkeypatch.setattr(target=program, name=NAME_LOOKUP, value=lambda *_, **__: None)

    with pytest.raises(expected_exception=program.InterpreterNotFoundError) as raised:
        program.chained_argv(hook=hook, arguments=CHAINED_ARGUMENTS, windows=True)

    error = raised.value
    assert isinstance(error, program.GitHookError), "InterpreterNotFoundError is no GitHookError, so no hook exits 1"
    text = "\n".join(error.lines())
    assert "the interpreter bash" in text, f"{text!r} does not name the interpreter bash"
    assert str(hook) in text or hook.as_posix() in text, f"{text!r} does not name the hook {hook}"


# --- #179 AC-2.1: the two chained-directory rules -------------------------------------------------------------------


def test_both_chained_directory_rules_agree(
    program: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.1, design C2 step 1 and C4: for no recorded value (no record, a null value), an absolute value, a ``~/``
    value as ``--type=path`` expands it, a relative value read from the main checkout, from a linked worktree and from
    the git directory, and an empty value, the template's ``chained_directory`` and ``setup_hooks.chained_directory``
    give the same answer: ``<common>/hooks``, the value, the value joined to the top, and None."""
    require(module=program, names=(NAME_CHAINED_DIRECTORY,), what="the hook program")
    setup_hooks = load_setup_hooks(monkeypatch=monkeypatch)
    require(module=setup_hooks, names=(NAME_CHAINED_DIRECTORY,), what="setup_hooks.py")
    main = tmp_path / PROJECT_DIR_NAME
    common = main / GIT_DIR_NAME
    linked = tmp_path / LINKED_DIR_NAME
    absolute = (tmp_path / ABSOLUTE_HOOKS_DIR_NAME).as_posix()
    home = (tmp_path / HOME_DIR_NAME / HOME_HOOKS_DIR_NAME).as_posix()
    cases: Tuple[Tuple[str, Path, Optional[str], Optional[Path]], ...] = (
        ("no-value-recorded", main, None, common / DEFAULT_HOOKS_DIR_NAME),
        ("an-absolute-value", main, absolute, Path(absolute)),
        ("a-home-value-expanded", main, home, Path(home)),
        ("a-relative-value-from-the-main-checkout", main, RELATIVE_VALUE, main / RELATIVE_VALUE),
        ("a-relative-value-from-a-linked-worktree", linked, RELATIVE_VALUE, linked / RELATIVE_VALUE),
        ("a-relative-value-from-the-git-directory", common, RELATIVE_VALUE, common / RELATIVE_VALUE),
        ("an-empty-value", main, "", None),
    )

    answers = [
        (
            label,
            program.chained_directory(top=top, common=common, value=value),
            setup_hooks.chained_directory(top=top, common=common, value=value),
            expected,
        )
        for label, top, value, expected in cases
    ]

    wrong = [answer for answer in answers if not answer[1] == answer[2] == answer[3]]
    assert not wrong, f"(case, the template's, setup_hooks', the rule's) that differ: {wrong}"


# --- #179 AC-2.6: the copied record constants -----------------------------------------------------------------------


def test_the_copied_record_constants_equal_their_sources(program: ModuleType) -> None:
    """AC-2.6, design C1: read with ``ast``, the template's copies of ``install_mode``'s ``RECORD_FILENAME``,
    ``FIELD_MODE``, ``MODE_NO_COMMIT`` and ``MODES`` and of ``setup_hooks``' ``CHAIN_RECORD_FILENAME``,
    ``FIELD_SCOPE``, ``FIELD_VALUE``, ``FRAMEWORK_HOOKS_DIR_NAME`` and ``GITHOOKS_NAMES`` equal their sources;
    ``setup_hooks.GITHOOKS_NAMES`` equals the keys of the template's ``HOOKS``, and ``setup_hooks.HOOK_NAMES`` its
    ``HOOK_PRE_COMMIT`` and ``HOOK_PRE_PUSH``. This module's own copies, which its hook rows write, equal them too."""
    install_mode = module_constants(path=INSTALL_MODE_PATH)
    setup_hooks = module_constants(path=SETUP_HOOKS_PATH)
    hook = module_constants(path=template(name=PRE_COMMIT_HOOK))
    needed = (
        (INSTALL_MODE_PATH.name, install_mode, INSTALL_MODE_COPIES),
        (SETUP_HOOKS_PATH.name, setup_hooks, (*SETUP_HOOKS_COPIES, NAME_HOOK_NAMES)),
        (
            "templates/githooks/pre-commit",
            hook,
            (*INSTALL_MODE_COPIES, *SETUP_HOOKS_COPIES, NAME_HOOK_PRE_COMMIT, NAME_HOOK_PRE_PUSH),
        ),
    )
    missing = [f"{source}: {name}" for source, constants, names in needed for name in names if name not in constants]
    assert not missing, f"no constant module-level value for {missing} (issue #179, design C1 and C4)"

    differing = [
        (name, hook[name], source[name])
        for names, source in ((INSTALL_MODE_COPIES, install_mode), (SETUP_HOOKS_COPIES, setup_hooks))
        for name in names
        if hook[name] != source[name]
    ]
    assert not differing, f"(name, the template's copy, its source's value) that differ: {differing}"
    hook_names = (hook[NAME_HOOK_PRE_COMMIT], hook[NAME_HOOK_PRE_PUSH])
    assert setup_hooks[NAME_HOOK_NAMES] == hook_names, (
        f"setup_hooks.HOOK_NAMES is {setup_hooks[NAME_HOOK_NAMES]}, the template's hooks {hook_names}"
    )
    require(module=program, names=(NAME_HOOKS,), what="the hook program")
    githooks_names = setup_hooks[NAME_GITHOOKS_NAMES]
    assert isinstance(githooks_names, tuple), f"setup_hooks.GITHOOKS_NAMES is {githooks_names!r}, not a tuple"
    assert sorted(program.HOOKS) == sorted(githooks_names), (
        f"the template's HOOKS serves {sorted(program.HOOKS)}, setup_hooks.GITHOOKS_NAMES is {sorted(githooks_names)}"
    )
    sources = {**install_mode, **setup_hooks}
    own = [(name, value, sources[name]) for name, value in OWN_COPIES if value != sources[name]]
    assert not own, f"(name, this module's copy, the source's value) that differ: {own}"
    assert OTHER_HOOK_NAME in githooks_names, f"GITHOOKS_NAMES holds no {OTHER_HOOK_NAME}"


# --- #179 AC-2.1, AC-3.1: the chained directory follows the chain record --------------------------------------------

RECORD_NONE = "no record"
RECORD_NULL = "a null value"
RECORD_ABSOLUTE = "an absolute value"
RECORD_HOME = "a ~/ value"
RECORD_RELATIVE = "a relative value"
START_MAIN = "a commit in the main checkout"
START_LINKED = "a commit in a linked worktree"
START_GIT_DIRECTORY = "the mirror copy started in the git directory"


@dataclass(frozen=True)
class ChainRow:
    """One chained-directory row: what the chain record holds, and where the framework hook starts."""

    record: str
    start: str


CHAIN_ROWS = (
    pytest.param(ChainRow(record=RECORD_NONE, start=START_MAIN), id="no-record"),
    pytest.param(ChainRow(record=RECORD_NULL, start=START_MAIN), id="a-null-value"),
    pytest.param(ChainRow(record=RECORD_ABSOLUTE, start=START_MAIN), id="an-absolute-value"),
    pytest.param(ChainRow(record=RECORD_HOME, start=START_MAIN), id="a-home-value-set-before-setup"),
    pytest.param(ChainRow(record=RECORD_RELATIVE, start=START_MAIN), id="a-relative-value-from-the-main-checkout"),
    pytest.param(ChainRow(record=RECORD_RELATIVE, start=START_LINKED), id="a-relative-value-from-a-linked-worktree"),
    pytest.param(
        ChainRow(record=RECORD_RELATIVE, start=START_GIT_DIRECTORY), id="a-mirror-copy-started-in-the-git-directory"
    ),
)


def arrange_chain(*, world: World, record: str, common: Path, top: Path) -> Path:
    """The chain record a row's ``record`` names, written as the setup step writes it, and the chained directory the
    design's rule gives for it from ``top``. The ``~/`` value is set at global scope first, with ``HOME`` in the
    child mapping, and recorded as ``git config --type=path`` lists it."""
    if record == RECORD_NONE:
        return common / DEFAULT_HOOKS_DIR_NAME
    if record == RECORD_NULL:
        write_chain_record(common=common, scope=None, value=None)
        return common / DEFAULT_HOOKS_DIR_NAME
    if record == RECORD_ABSOLUTE:
        directory = world.base / ABSOLUTE_HOOKS_DIR_NAME
        write_chain_record(common=common, scope=SCOPE_GLOBAL, value=directory.as_posix())
        return directory
    if record == RECORD_HOME:
        home = world.base / HOME_DIR_NAME
        home.mkdir()
        world.extra[HOME_VARIABLE] = str(home)
        world.git_ok(cwd=common.parent, args=(*CONFIG_GLOBAL_WRITE, HOOKS_PATH_SETTING, HOME_VALUE))
        listed = world.git_ok(cwd=common.parent, args=(*CONFIG_GLOBAL_READ, HOOKS_PATH_SETTING)).rstrip(GIT_LINE_ENDS)
        directory = home / HOME_HOOKS_DIR_NAME
        assert Path(listed).resolve() == directory.resolve(), f"git expands {HOME_VALUE} to {listed!r}, not {directory}"
        write_chain_record(common=common, scope=SCOPE_GLOBAL, value=listed)
        return directory
    write_chain_record(common=common, scope=SCOPE_LOCAL, value=RELATIVE_VALUE)
    return top / RELATIVE_VALUE


@pytest.mark.parametrize(argnames="row", argvalues=CHAIN_ROWS)
def test_the_chained_directory_follows_the_chain_record(row: ChainRow, world: World) -> None:
    """AC-2.1, AC-3.1, AC-6.1, design C2: under each chain record the commit exits 0, and only the stub in the
    directory the design's rule gives logs: the arguments and ``GIT_INDEX_FILE`` git gives the hook it runs itself
    (a reference commit), the top, and the row's sentinel from git's child mapping; ``calls.log`` holds no call. The
    commit-msg mirror copy, started directly from ``<common>`` as git starts a received push's hooks, under the
    relative value ``.husky/_``, runs ``<common>/.husky/_/commit-msg`` with its argument, logging an empty top, and
    not ``<top>/.husky/_/commit-msg``."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    direct = row.start == START_GIT_DIRECTORY
    name = OTHER_HOOK_NAME if direct else PRE_COMMIT_HOOK
    framework = world.framework_hooks(common=common, mirrors=(OTHER_HOOK_NAME,) if direct else ())
    starts = {START_MAIN: checkout, START_GIT_DIRECTORY: common}
    start = world.linked_worktree(checkout=checkout) if row.start == START_LINKED else starts[row.start]
    directory = arrange_chain(world=world, record=row.record, common=common, top=start)
    stub = world.chained_stub(directory=directory, name=name)
    decoys = [common / DEFAULT_HOOKS_DIR_NAME, checkout / RELATIVE_VALUE]
    for decoy in decoys:
        if decoy.resolve() != directory.resolve():
            world.chained_stub(directory=decoy, name=name)
    sentinel = f"the sentinel of {row.record}, {row.start}"
    world.extra[SENTINEL_VARIABLE] = sentinel

    if direct:
        run = world.run_fed(hook=framework / name, cwd=common, arguments=(MIRROR_ARGUMENT,), data=b"")
        shown = run.described()
        assert run.returncode == EXIT_OK, f"the {name} mirror copy failed: {shown}"
        given: Dict[str, Any] = {STUB_FIELD_ARGUMENTS: [MIRROR_ARGUMENT], STUB_FIELD_INDEX: None}
    else:
        given = world.reference_entry(stub=stub, cwd=start)
        committed = world.commit(cwd=start, hooks=framework)
        shown = outcome(completed=committed)
        assert committed.returncode == EXIT_OK, f"the commit failed: {shown}"

    logged = world.logged_stubs()
    assert logged == [stub], f"the stubs that logged are {logged}, not only {stub}; {shown}"
    entries = stub_entries(stub=stub)
    assert len(entries) == 1, f"{stub} logged {described_entries(entries=entries)}; {shown}"
    entry = entries[0]
    assert Path(entry[STUB_FIELD_DIRECTORY]).resolve() == directory.resolve(), f"{entry}; {shown}"
    assert entry[STUB_FIELD_ARGUMENTS] == given[STUB_FIELD_ARGUMENTS], (
        f"the chained hook got {entry[STUB_FIELD_ARGUMENTS]}, git gives {given[STUB_FIELD_ARGUMENTS]}; {shown}"
    )
    if direct:
        assert entry[STUB_FIELD_TOP] == "", f"started in {common}, the stub found a top: {entry}"
    else:
        top = entry[STUB_FIELD_TOP]
        assert top and Path(top).resolve() == start.resolve(), f"the stub's top is {top!r}, not {start}; {shown}"
    assert entry[STUB_FIELD_INDEX] == given[STUB_FIELD_INDEX], (
        f"the chained hook's GIT_INDEX_FILE is {entry[STUB_FIELD_INDEX]!r}, git sets {given[STUB_FIELD_INDEX]!r}"
    )
    assert entry[STUB_FIELD_SENTINEL] == sentinel, f"the sentinel is {entry[STUB_FIELD_SENTINEL]!r}, not {sentinel!r}"
    assert world.recorded() == [], f"a framework check was started: {world.recorded()}; {shown}"


# --- #179 AC-2.2: standard input, byte for byte ---------------------------------------------------------------------


@pytest.mark.parametrize(argnames="name", argvalues=GIT_HOOK_NAMES)
def test_no_commit_hooks_pass_their_standard_input_byte_for_byte(name: str, world: World) -> None:
    """AC-2.2, design C2 step 5: started directly, pre-push with an input larger than a pipe buffer, pre-commit with a
    named non-empty input, each hook gives its chained stub exactly those bytes. The pre-push input is pushed lines of
    the checkout's own commit, which #176's leak guard passes (#176 review iteration-01 A1; it refuses any other
    input), each a new ref at that commit."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    stub = world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=name)
    if name == PRE_PUSH_HOOK:
        remote = world.remote()
        arguments: Tuple[str, ...] = (REMOTE_NAME, remote.as_posix())
        data = ref_lines(size=STDIN_BYTES, local=world.object_name(cwd=checkout))
    else:
        arguments = ()
        data = NAMED_INPUT

    run = world.run_fed(hook=framework / name, cwd=checkout, arguments=arguments, data=data)

    assert not run.stalled, f"writing {len(data)} bytes did not end within {CHILD_TIMEOUT_SECONDS} s: {run.described()}"
    assert run.returncode == EXIT_OK, run.described()
    entries = stub_entries(stub=stub)
    assert len(entries) == 1, f"{stub} logged {described_entries(entries=entries)}: {run.described()}"
    given = stub_input(entry=entries[0])
    assert given == data, (
        f"the chained {name} got {len(given)} bytes, not the {len(data)} written, from byte "
        f"{first_difference(left=given, right=data)} on"
    )
    assert not run.write_errors, f"writing {len(data)} bytes to the hook's standard input failed: {run.described()}"


# --- #179 AC-2.3: a failing chained hook ----------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="name", argvalues=GIT_HOOK_NAMES)
def test_a_failing_chained_hook_fails_the_hook_with_its_status(name: str, world: World) -> None:
    """AC-2.3, design C2 step 5, C3: a chained stub that exits 3 makes the commit or the push exit non-zero; started
    directly, the hook exits 3; the pre-push starts no full check, and the remote holds no ref. Started directly, the
    pre-push is given a pushed line of the checkout's own commit, which #176's leak guard passes (#176 review
    iteration-01 A1)."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    stub = world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=name, status=CHAINED_FAILURE_STATUS)
    remote = world.remote()
    if name == PRE_PUSH_HOOK:
        through_git = world.push(cwd=checkout, remote=remote, hooks=framework)
        arguments: Tuple[str, ...] = (REMOTE_NAME, remote.as_posix())
        data = ref_lines(size=1, local=world.object_name(cwd=checkout))
    else:
        through_git = world.commit(cwd=checkout, hooks=framework)
        arguments = ()
        data = b""

    started = world.run_fed(hook=framework / name, cwd=checkout, arguments=arguments, data=data)

    shown = f"{outcome(completed=through_git)}\n{started.described()}"
    assert through_git.returncode != EXIT_OK, f"a chained {name} that exits 3 let git through: {shown}"
    assert started.returncode == CHAINED_FAILURE_STATUS, f"started directly, {name} did not exit 3: {shown}"
    assert len(stub_entries(stub=stub)) == 2, f"{stub} did not run once for each start: {shown}"
    assert world.recorded() == [], f"a framework check was started: {world.recorded()}; {shown}"
    assert world.remote_refs(remote=remote) == "", f"the remote holds refs after a refused push: {shown}"


# --- #179 AC-2.4: what chains nothing -------------------------------------------------------------------------------

IGNORED_NO_FILE = "no file"
IGNORED_NO_EXECUTE_BIT = "a file without the execute bit"
IGNORED_FRAMEWORK_DIRECTORY = "a record naming the framework hook directory"
IGNORED_ANOTHER_COPY = "a record naming another copy of the program"
IGNORED_EMPTY_VALUE = "an empty recorded value"
IGNORED_ROWS = (
    pytest.param(IGNORED_NO_FILE, id="no-file"),
    pytest.param(IGNORED_NO_EXECUTE_BIT, id="a-file-without-the-execute-bit"),
    pytest.param(IGNORED_FRAMEWORK_DIRECTORY, id="a-record-naming-the-framework-hook-directory"),
    pytest.param(IGNORED_ANOTHER_COPY, id="a-record-naming-another-copy-of-the-program"),
    pytest.param(IGNORED_EMPTY_VALUE, id="an-empty-recorded-value"),
)


@pytest.mark.parametrize(argnames="case", argvalues=IGNORED_ROWS)
def test_a_missing_or_ignored_chained_hook_chains_nothing(case: str, world: World) -> None:
    """AC-2.4, design C2 steps 1 to 3: with no chained file, a file without the execute bit (chained nothing where
    ``os.name != "nt"``, chained on Windows, which keeps no execute bit), a record naming the framework hook directory,
    a record naming a directory with another copy of the program, or an empty recorded value (stubs at the work tree's
    top and in ``<common>/hooks``), the commit and the push exit 0, no stub logs where nothing is chained, and the push
    records the two full-checks calls once for each copy of the program it ran."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    default = common / DEFAULT_HOOKS_DIR_NAME
    copies = 1
    chained = False
    if case == IGNORED_NO_EXECUTE_BIT:
        for name in GIT_HOOK_NAMES:
            world.chained_stub(directory=default, name=name, mode=PLAIN_MODE)
        chained = ON_WINDOWS
    elif case == IGNORED_FRAMEWORK_DIRECTORY:
        write_chain_record(common=common, scope=SCOPE_LOCAL, value=framework.as_posix())
    elif case == IGNORED_ANOTHER_COPY:
        other = copy_hooks(
            destination=world.base / OTHER_COPY_DIR_NAME, pairs=tuple((name, name) for name in GIT_HOOK_NAMES)
        )
        write_chain_record(common=common, scope=SCOPE_GLOBAL, value=other.as_posix())
        copies = 2
    elif case == IGNORED_EMPTY_VALUE:
        write_chain_record(common=common, scope=SCOPE_GLOBAL, value="")
        for directory in (checkout, default):
            for name in GIT_HOOK_NAMES:
                world.chained_stub(directory=directory, name=name)
    remote = world.remote()

    committed = world.commit(cwd=checkout, hooks=framework)
    pushed = world.push(cwd=checkout, remote=remote, hooks=framework)

    shown = f"{outcome(completed=committed)}\n{outcome(completed=pushed)}"
    assert committed.returncode == EXIT_OK, f"the commit failed: {shown}"
    assert pushed.returncode == EXIT_OK, f"the push failed: {shown}"
    logged = world.logged_stubs()
    if chained:
        assert logged == world.stubs, f"on Windows the stubs {world.stubs} are chained; {logged} logged: {shown}"
        counts = [len(stub_entries(stub=stub)) for stub in logged]
        assert counts == [1] * len(logged), f"the chained stubs logged {counts} entries, not one each: {shown}"
    else:
        assert logged == [], f"{case} chained {logged}: {shown}"
    expected = full_checks(root=checkout, top=checkout) * copies
    recorded = world.recorded()
    assert recorded == expected, f"the push recorded {recorded}, not {expected}: {shown}"


# --- #179 AC-2.6: a malformed record --------------------------------------------------------------------------------


@dataclass(frozen=True)
class MalformedRow:
    """The bytes of the install-mode record, those of the chain record where there is one, and the record the hook
    must name."""

    install: bytes
    chain: Optional[bytes]
    record: str


MALFORMED_ROWS = (
    *(
        pytest.param(MalformedRow(install=data, chain=None, record=INSTALL_RECORD_NAME), id=f"install-mode-{label}")
        for data, label in MALFORMED_INSTALL_RECORDS
    ),
    pytest.param(
        MalformedRow(
            install=json_bytes(document={FIELD_MODE: MODE_NO_COMMIT}),
            chain=json_bytes(document={FIELD_SCOPE: SCOPE_LOCAL, FIELD_VALUE: 3}),
            record=CHAIN_RECORD_NAME,
        ),
        id="chain-a-value-that-is-not-a-string",
    ),
    pytest.param(
        MalformedRow(
            install=json_bytes(document={FIELD_MODE: MODE_NO_COMMIT}),
            chain=json_bytes(document=[RELATIVE_VALUE]),
            record=CHAIN_RECORD_NAME,
        ),
        id="chain-an-array",
    ),
    pytest.param(
        MalformedRow(
            install=json_bytes(document={FIELD_MODE: MODE_NO_COMMIT}),
            chain=NOT_UTF8_CHAIN_RECORD,
            record=CHAIN_RECORD_NAME,
        ),
        id="chain-bytes-that-are-not-utf-8",
    ),
)


@pytest.mark.parametrize(argnames="row", argvalues=MALFORMED_ROWS)
def test_a_malformed_record_fails_the_hook_naming_it(row: MalformedRow, world: World) -> None:
    """AC-2.6, design C1: with an install-mode record of ``test_setup_hooks.MALFORMED_RECORDS``, or a chain record
    whose value is not a string, that is an array, or whose bytes are not UTF-8, the commit exits 1, its standard error
    names the record, and no stub logs and no tool starts."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=PRE_COMMIT_HOOK)
    write_file(path=common / INSTALL_RECORD_NAME, data=row.install)
    if row.chain is not None:
        write_file(path=common / CHAIN_RECORD_NAME, data=row.chain)

    committed = world.commit(cwd=checkout, hooks=framework)

    shown = outcome(completed=committed)
    assert committed.returncode == EXIT_FAILED, f"the commit did not exit 1: {shown}"
    assert row.record in committed.stderr, f"standard error does not name {row.record}: {shown}"
    assert world.logged_stubs() == [], f"a stub ran: {world.logged_stubs()}; {shown}"
    assert world.recorded() == [], f"a tool was started: {world.recorded()}; {shown}"


# --- #179 AC-2.7: a chained hook with no #! line ----------------------------------------------------------------------


def test_a_chained_hook_without_a_shebang_runs_through_sh(world: World) -> None:
    """AC-2.7, design C2 step 5: where ``os.name != "nt"``, an executable chained hook of shell commands with no ``#!``
    line, whose start fails with ``ENOEXEC``, runs through ``/bin/sh``: the commit exits 0 and its log holds its entry.
    On Windows no ``/bin/sh`` retry exists and CreateProcess cannot start the file, so the commit fails and the log
    holds nothing."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    stub = common / DEFAULT_HOOKS_DIR_NAME / PRE_COMMIT_HOOK
    log = stub_log(stub=stub)
    script = SHELL_STUB_TEMPLATE.format(entry=SHELL_STUB_ENTRY, log=log.as_posix())
    write_executable(path=stub, data=script.encode(encoding=TEXT_ENCODING))

    committed = world.commit(cwd=checkout, hooks=framework)

    shown = outcome(completed=committed)
    logged = log.read_bytes().decode(encoding=TEXT_ENCODING) if log.is_file() else ""
    if ON_WINDOWS:
        assert committed.returncode != EXIT_OK, f"on Windows a hook with no #! line cannot start: {shown}"
        assert logged == "", f"on Windows the shell stub ran: {logged!r}; {shown}"
    else:
        assert committed.returncode == EXIT_OK, f"the commit failed: {shown}"
        assert logged == f"{SHELL_STUB_ENTRY}\n", f"the shell stub's log holds {logged!r}; {shown}"


# --- #179 AC-2.8, UB-1: a mirror copy -------------------------------------------------------------------------------


def test_a_mirror_copy_chains_its_own_name_only(world: World) -> None:
    """AC-2.8, UB-1, design C1 and C3: with a framework ``commit-msg`` copy and a chained ``commit-msg`` stub, the
    commit exits 0, the stub logs one entry whose one argument is the message file, and ``calls.log`` holds no call.
    Started directly under a ``committed`` record, the copy exits 1 naming itself."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common, mirrors=(OTHER_HOOK_NAME,))
    stub = world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=OTHER_HOOK_NAME)

    committed = world.commit(cwd=checkout, hooks=framework)

    shown = outcome(completed=committed)
    assert committed.returncode == EXIT_OK, f"the commit failed: {shown}"
    entries = stub_entries(stub=stub)
    assert len(entries) == 1, f"{stub} logged {described_entries(entries=entries)}; {shown}"
    arguments = entries[0][STUB_FIELD_ARGUMENTS]
    message_file = (common / MESSAGE_FILE_NAME).resolve()
    assert len(arguments) == 1 and (checkout / arguments[0]).resolve() == message_file, (
        f"the chained {OTHER_HOOK_NAME} got {arguments}, not the message file {message_file}; {shown}"
    )
    assert world.recorded() == [], f"a tool was started: {world.recorded()}; {shown}"
    write_mode_record(common=common, mode=MODE_COMMITTED)

    started = run_bounded(
        argv=(sys.executable, str(framework / OTHER_HOOK_NAME), MIRROR_ARGUMENT),
        cwd=checkout,
        environment=world.environment(),
    )

    started_shown = outcome(completed=started)
    assert started.returncode == EXIT_OTHER_NAME, f"under a committed record the copy did not exit 1: {started_shown}"
    assert OTHER_HOOK_NAME in output_of(completed=started), f"the copy does not name itself: {started_shown}"
    assert len(stub_entries(stub=stub)) == 1, f"under a committed record the copy chained {stub}: {started_shown}"


# --- #179 AC-3.2, AC-3.3: nothing written in the work tree, no baseline read ------------------------------------------


def test_no_commit_hooks_write_nothing_in_the_work_tree(world: World) -> None:
    """AC-3.2, design C3: after a commit and a push, the chained stubs logged both, ``calls.log`` holds only the two
    full-checks calls, the work tree's files and their bytes are unchanged, and ``git status`` prints nothing."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    chained = [world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=name) for name in GIT_HOOK_NAMES]
    remote = world.remote()
    before = work_tree_files(top=checkout)

    committed = world.commit(cwd=checkout, hooks=framework)
    pushed = world.push(cwd=checkout, remote=remote, hooks=framework)

    shown = f"{outcome(completed=committed)}\n{outcome(completed=pushed)}"
    assert committed.returncode == EXIT_OK, f"the commit failed: {shown}"
    assert pushed.returncode == EXIT_OK, f"the push failed: {shown}"
    counts = [len(stub_entries(stub=stub)) for stub in chained]
    assert counts == [1, 1], f"the chained pre-commit and pre-push logged {counts} entries, not one each: {shown}"
    expected = full_checks(root=checkout, top=checkout)
    assert world.recorded() == expected, f"the hooks recorded {world.recorded()}, not {expected}: {shown}"
    after = work_tree_files(top=checkout)
    changed = sorted(path for path in set(before) | set(after) if before.get(path) != after.get(path))
    assert not changed, f"the hooks changed {changed} in the work tree: {shown}"
    status = world.git_ok(cwd=checkout, args=STATUS_ALL)
    assert status == "", f"git status prints {status!r}: {shown}"


@pytest.mark.parametrize(
    argnames="baseline",
    argvalues=(pytest.param(None, id="no-secrets-baseline"), pytest.param(NOT_JSON_BYTES, id="a-baseline-not-json")),
)
def test_no_commit_hooks_need_no_secrets_baseline(baseline: Optional[bytes], world: World) -> None:
    """AC-3.3, design C3: with no ``.secrets.baseline``, and with one whose bytes are not JSON, the commit and the push
    exit 0, the chained stubs logged both, and ``calls.log`` holds only the two full-checks calls."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    chained = [world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=name) for name in GIT_HOOK_NAMES]
    if baseline is not None:
        write_file(path=checkout / BASELINE_NAME, data=baseline)
    remote = world.remote()

    committed = world.commit(cwd=checkout, hooks=framework)
    pushed = world.push(cwd=checkout, remote=remote, hooks=framework)

    shown = f"{outcome(completed=committed)}\n{outcome(completed=pushed)}"
    assert committed.returncode == EXIT_OK, f"the commit failed: {shown}"
    assert pushed.returncode == EXIT_OK, f"the push failed: {shown}"
    counts = [len(stub_entries(stub=stub)) for stub in chained]
    assert counts == [1, 1], f"the chained pre-commit and pre-push logged {counts} entries, not one each: {shown}"
    expected = full_checks(root=checkout, top=checkout)
    assert world.recorded() == expected, f"the hooks recorded {world.recorded()}, not {expected}: {shown}"


# --- #179 AC-4.1 to AC-4.5: the push runs the full checks as a local run --------------------------------------------


def test_no_commit_pre_push_runs_the_full_checks_as_a_local_run(world: World) -> None:
    """AC-4.1, AC-4.3, design C3: after the chained pre-push exits 0, ``calls.log`` holds, from the root's venv
    ``python``, ``<root>/scripts/run_checks.py --group lint --group types --group security`` and then
    ``<root>/scripts/run_tests.py`` with no argument, each with the top as its ``cwd``, and the output holds
    ``LINE_FULL_CHECKS`` and ``LINE_CHECKS_PASSED``."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    stub = world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=PRE_PUSH_HOOK)
    remote = world.remote()

    pushed = world.push(cwd=checkout, remote=remote, hooks=framework)

    shown = outcome(completed=pushed)
    assert pushed.returncode == EXIT_OK, f"the push failed: {shown}"
    assert len(stub_entries(stub=stub)) == 1, f"the chained pre-push did not run once: {shown}"
    expected = full_checks(root=checkout, top=checkout)
    assert world.recorded() == expected, f"the push recorded {world.recorded()}, not {expected}: {shown}"
    text = output_of(completed=pushed)
    missing = [line for line in (LINE_FULL_CHECKS, LINE_CHECKS_PASSED) if line not in text]
    assert not missing, f"the output does not hold {missing}: {shown}"


@pytest.mark.parametrize(
    argnames="statuses",
    argvalues=(
        pytest.param(((STATUS_KEY_CHECKS, FAILED_STATUS),), id="run-checks-red"),
        pytest.param(((STATUS_KEY_TESTS, FAILED_STATUS),), id="run-tests-red"),
        pytest.param(((STATUS_KEY_CHECKS, FAILED_STATUS), (STATUS_KEY_TESTS, FAILED_STATUS)), id="both-red"),
    ),
)
def test_red_full_checks_refuse_the_push_as_a_local_run(statuses: Tuple[Tuple[str, int], ...], world: World) -> None:
    """AC-4.2, design C3: with ``run_checks.py``, ``run_tests.py`` or both red (the ``python <script file name>``
    status key), the push exits non-zero, ``calls.log`` holds both calls, standard error holds ``BLOCKED``, "local
    run" and #175, and the remote's ref is unchanged."""
    checkout = world.no_commit_checkout(statuses=dict(statuses))
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=PRE_PUSH_HOOK)
    remote = world.remote()

    pushed = world.push(cwd=checkout, remote=remote, hooks=framework)

    shown = outcome(completed=pushed)
    assert pushed.returncode != EXIT_OK, f"red full checks let the push through: {shown}"
    expected = full_checks(root=checkout, top=checkout)
    assert world.recorded() == expected, f"the push recorded {world.recorded()}, not {expected}: {shown}"
    missing = [text for text in (TEXT_BLOCKED, TEXT_LOCAL_RUN, TEXT_COMPANION_CI) if text not in pushed.stderr]
    assert not missing, f"standard error does not hold {missing}: {shown}"
    assert world.remote_refs(remote=remote) == "", f"the remote holds refs after a refused push: {shown}"


MISSING_PYTHON = "no venv python"
MISSING_CHECKS = "no scripts/run_checks.py"
MISSING_RUNNER = "no scripts/run_tests.py"


@pytest.mark.parametrize(
    argnames="missing",
    argvalues=(
        pytest.param(MISSING_PYTHON, id="no-venv-python"),
        pytest.param(MISSING_CHECKS, id="no-run-checks"),
        pytest.param(MISSING_RUNNER, id="no-run-tests"),
    ),
)
def test_a_missing_venv_python_or_check_script_fails_the_push(missing: str, world: World) -> None:
    """AC-4.4, design C3 steps 3 and 4: with no venv ``python``, no ``scripts/run_checks.py`` or no
    ``scripts/run_tests.py`` in the framework root, the push exits 1 after the chained pre-push ran, naming the venv or
    the path, and no full check starts; the first's ``pip install`` words equal those of Rule 8's Part 4 row."""
    programs = (PROGRAM_PRE_COMMIT,) if missing == MISSING_PYTHON else TOOL_PROGRAMS
    scripts = {MISSING_CHECKS: (RUNNER_RELATIVE,), MISSING_RUNNER: (CHECKS_RELATIVE,)}
    checkout = world.no_commit_checkout(
        programs=programs, scripts=scripts.get(missing, (CHECKS_RELATIVE, RUNNER_RELATIVE))
    )
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    stub = world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=PRE_PUSH_HOOK)
    remote = world.remote()

    pushed = world.push(cwd=checkout, remote=remote, hooks=framework)

    shown = outcome(completed=pushed)
    text = output_of(completed=pushed)
    assert pushed.returncode == EXIT_FAILED, f"with {missing} the push did not exit 1: {shown}"
    assert len(stub_entries(stub=stub)) == 1, f"the chained pre-push did not run first: {shown}"
    assert world.recorded() == [], f"a full check started: {world.recorded()}; {shown}"
    if missing == MISSING_PYTHON:
        assert TEXT_NO_PYTHON in text, f"the output does not name the missing interpreter: {shown}"
        lines = [line for line in text.splitlines() if " ".join(PIP_INSTALL) in line]
        assert lines, f"no output line names pip install: {shown}"
        words = words_after_pip_install(line=lines[0])
        rule = rule_8_pip_words()
        assert words == rule, f"the remedy installs {words}, Rule 8's Part 4 row {rule}: {shown}"
    else:
        name = (CHECKS_RELATIVE if missing == MISSING_CHECKS else RUNNER_RELATIVE).name
        expected = TEXT_NOT_A_FILE.format(name=name)
        assert expected in text, f"the output does not hold {expected!r}: {shown}"


def test_no_commit_pre_push_reads_no_outage_marker(world: World) -> None:
    """AC-4.5, design C3: with ``<common>/ci-outage-mode`` present, stand-ins for both scripts and both tools in the
    venv, the push exits 0, ``calls.log`` holds only the two full-checks calls (no ``pre-commit`` stage), and the
    output holds neither ``LINE_OUTAGE_ACTIVE`` nor the marker's line."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    write_file(path=common / OUTAGE_MARKER_NAME, data=f"{OUTAGE_MARKER_LINE}\n".encode(encoding=TEXT_ENCODING))
    remote = world.remote()

    pushed = world.push(cwd=checkout, remote=remote, hooks=framework)

    shown = outcome(completed=pushed)
    assert pushed.returncode == EXIT_OK, f"the push failed: {shown}"
    expected = full_checks(root=checkout, top=checkout)
    assert world.recorded() == expected, f"the push recorded {world.recorded()}, not {expected}: {shown}"
    text = output_of(completed=pushed)
    read = [fragment for fragment in (TEXT_OUTAGE_ACTIVE, OUTAGE_MARKER_LINE) if fragment in text]
    assert not read, f"the output holds {read}: the push read the outage marker; {shown}"


# --- #179 AC-6.1: a linked worktree ---------------------------------------------------------------------------------


def test_a_linked_worktree_runs_the_same_no_commit_hooks(world: World) -> None:
    """AC-6.1, design C2 and C3: a commit and a push from a linked worktree run the clone's one framework hook
    directory: the chained stubs log the linked worktree's top, and the two full-checks calls come from the main
    checkout's venv and scripts with the linked worktree's top as their ``cwd``."""
    main = world.no_commit_checkout()
    common = main / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    chained = [world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=name) for name in GIT_HOOK_NAMES]
    linked = world.linked_worktree(checkout=main)
    assert not (linked / VENV_DIR_NAME).exists(), f"{linked} holds a venv of its own"
    remote = world.remote()

    committed = world.commit(cwd=linked, hooks=framework)
    pushed = world.push(cwd=linked, remote=remote, hooks=framework)

    shown = f"{outcome(completed=committed)}\n{outcome(completed=pushed)}"
    assert committed.returncode == EXIT_OK, f"the commit failed: {shown}"
    assert pushed.returncode == EXIT_OK, f"the push failed: {shown}"
    tops = [Path(entry[STUB_FIELD_TOP]).resolve() for stub in chained for entry in stub_entries(stub=stub)]
    assert tops == [linked.resolve(), linked.resolve()], f"the chained hooks logged the tops {tops}: {shown}"
    expected = full_checks(root=main, top=linked)
    assert world.recorded() == expected, f"the push recorded {world.recorded()}, not {expected}: {shown}"


# --- #179 UB-4: the framework root of a no-commit push --------------------------------------------------------------


def test_no_commit_pre_push_takes_the_full_checks_from_the_recorded_root(world: World) -> None:
    """UB-4, design C3 step 2: with a root record naming another directory, the push's full-checks calls come from
    that root's venv and scripts, with the work tree's top as their ``cwd``."""
    checkout = world.no_commit_checkout(programs=(), scripts=())
    common = checkout / GIT_DIR_NAME
    root = world.base / RECORDED_ROOT_DIR_NAME
    root.mkdir()
    stubs().copy_tools(venv=world.recording, root=root)
    write_stand_ins(root=root, scripts=(CHECKS_RELATIVE, RUNNER_RELATIVE))
    write_root_record(common=common, value=root.as_posix())
    framework = world.framework_hooks(common=common)
    stub = world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=PRE_PUSH_HOOK)
    remote = world.remote()

    pushed = world.push(cwd=checkout, remote=remote, hooks=framework)

    shown = outcome(completed=pushed)
    assert pushed.returncode == EXIT_OK, f"the push failed: {shown}"
    assert len(stub_entries(stub=stub)) == 1, f"the chained pre-push did not run once: {shown}"
    expected = full_checks(root=root, top=checkout)
    assert world.recorded() == expected, f"the push recorded {world.recorded()}, not {expected}: {shown}"


def test_no_commit_pre_push_refuses_an_unusable_root_record(world: World) -> None:
    """UB-4, design C3 steps 1 and 2: with a root record naming no directory, the chained pre-push runs, then the push
    exits 1 naming the record, and no full check starts."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    write_root_record(common=common, value=(world.base / MISSING_ROOT_DIR_NAME).as_posix())
    framework = world.framework_hooks(common=common)
    stub = world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=PRE_PUSH_HOOK)
    remote = world.remote()

    pushed = world.push(cwd=checkout, remote=remote, hooks=framework)

    shown = outcome(completed=pushed)
    assert pushed.returncode == EXIT_FAILED, f"the push did not exit 1: {shown}"
    assert len(stub_entries(stub=stub)) == 1, f"the chained pre-push did not run first: {shown}"
    assert ROOT_RECORD_NAME in output_of(completed=pushed), f"the output does not name {ROOT_RECORD_NAME}: {shown}"
    assert world.recorded() == [], f"a full check started: {world.recorded()}; {shown}"


# --- #179 verify iteration 01, V-A1: git by its absolute path on Windows (review/security/verify-01.md) -------------


def recording_lookup(*, found: Optional[Path], asked: List[Dict[str, Any]]) -> Callable[..., Optional[Path]]:
    """A stand-in for the program's ``lookup`` seam: it keeps the keywords of each call in ``asked`` and answers
    ``found``."""

    def lookup(**keywords: Any) -> Optional[Path]:
        asked.append(dict(keywords))
        return found

    return lookup


def test_git_argv_starts_the_git_lookup_finds_on_windows_and_the_bare_name_elsewhere(
    program: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """V-A1, design § Security Considerations: ``git_argv(arguments=..., windows=True)``, ``lookup`` replaced, asks it
    for ``git`` over this process's ``PATH`` and gives the absolute path it found, then the arguments. With
    ``windows=False`` it gives the bare name ``git``, which ``subprocess`` looks up over ``PATH`` only, and asks
    ``lookup`` nothing."""
    git_argv = defined(module=program, name=NAME_GIT_ARGV, what="the hook program")
    found = tmp_path / FOUND_GIT_DIR_NAME / FOUND_GIT_NAME
    asked: List[Dict[str, Any]] = []
    monkeypatch.setattr(target=program, name=NAME_LOOKUP, value=recording_lookup(found=found, asked=asked))

    on_windows = git_argv(arguments=GIT_QUERY, windows=True)
    asked_on_windows = list(asked)
    elsewhere = git_argv(arguments=GIT_QUERY, windows=False)

    expected_ask = [{KEYWORD_NAME: GIT_PROGRAM, KEYWORD_SEARCH_PATH: os.environ.get(PATH_VARIABLE, "")}]
    assert found.is_absolute(), f"{found} is not absolute"
    assert [str(part) for part in on_windows] == [str(found), *GIT_QUERY], f"git_argv(windows=True) is {on_windows}"
    assert asked_on_windows == expected_ask, f"lookup was asked {asked_on_windows}, not {expected_ask}"
    assert [str(part) for part in elsewhere] == [GIT_PROGRAM, *GIT_QUERY], f"git_argv(windows=False) is {elsewhere}"
    assert asked == asked_on_windows, f"git_argv(windows=False) asked lookup {asked[len(asked_on_windows) :]}"


def test_git_argv_raises_where_lookup_finds_no_git(program: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    """V-A1, design § Security Considerations: with ``lookup`` answering None, ``git_argv(windows=True)`` raises
    ``GitQueryError``, a ``GitHookError``, whose lines hold ``MESSAGE_GIT_NOT_STARTED`` for the query: ``ERROR: git
    rev-parse --git-common-dir could not be started``."""
    git_argv = defined(module=program, name=NAME_GIT_ARGV, what="the hook program")
    query_error = defined(module=program, name=NAME_GIT_QUERY_ERROR, what="the hook program")
    hook_error = defined(module=program, name=NAME_GIT_HOOK_ERROR, what="the hook program")
    monkeypatch.setattr(target=program, name=NAME_LOOKUP, value=recording_lookup(found=None, asked=[]))

    with pytest.raises(expected_exception=query_error) as raised:
        git_argv(arguments=GIT_QUERY, windows=True)

    assert isinstance(raised.value, hook_error), "GitQueryError is no GitHookError, so no hook exits 1"
    text = "\n".join(raised.value.lines())
    assert TEXT_GIT_NOT_STARTED in text, f"{text!r} does not hold {TEXT_GIT_NOT_STARTED!r}"


def test_git_path_starts_the_argument_list_git_argv_gives(
    program: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """V-A1, design § Security Considerations ("every git query of the hook runs the absolute path"): with
    ``git_argv`` replaced by a stand-in whose list starts this suite's interpreter printing a relative path, as ``git
    rev-parse`` prints one, ``git_path(flag=--git-common-dir)`` asks it once for ``rev-parse --git-common-dir`` and
    gives that path joined to the working directory, on every OS."""
    defined(module=program, name=NAME_GIT_ARGV, what="the hook program")
    git_path = defined(module=program, name=NAME_GIT_PATH, what="the hook program")
    asked: List[Dict[str, Any]] = []

    def answering_argv(**keywords: Any) -> List[str]:
        asked.append(dict(keywords))
        return [sys.executable, PYTHON_CODE_FLAG, ANSWERING_SOURCE]

    monkeypatch.setattr(target=program, name=NAME_GIT_ARGV, value=answering_argv)
    monkeypatch.chdir(path=tmp_path)

    path = git_path(flag=GIT_QUERY[1])

    queries = [tuple(keywords.get(KEYWORD_ARGUMENTS, ())) for keywords in asked]
    assert queries == [GIT_QUERY], f"git_path asked git_argv for {asked}, not once for {GIT_QUERY}"
    assert Path(path).resolve() == (tmp_path / ANSWERED_DIR_NAME).resolve(), f"git_path gave {path}"


def test_a_no_commit_hook_never_starts_a_git_from_the_work_trees_top(world: World) -> None:
    """V-A1 (review/security/verify-01.md), design § Security Considerations: with stand-ins ``git.exe`` and ``git``
    at the work tree's top, each appending to a marker file and exiting 1, a no-commit commit whose children start
    without ``NoDefaultCurrentDirectoryInExePath`` (with it set, CreateProcess skips the working directory and the row
    passes without the fix) exits 0, and no stand-in ran. Started directly, the stand-in for this platform's name
    appends to the marker and exits 1, so the row cannot pass on a stand-in that never runs. Outside Windows
    ``subprocess`` looks the bare name up over ``PATH`` only, so the row holds there by construction."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    marker = world.base / GIT_STAND_IN_MARKER_NAME
    for name in GIT_STAND_IN_NAMES:
        stubs().write_marker_program(
            venv=world.recording, path=checkout / name, marker=marker, status=GIT_STAND_IN_STATUS
        )
    world.omitted.append(NO_DEFAULT_CURRENT_DIRECTORY_VARIABLE)
    kept = [name for name in world.environment() if name.upper() == NO_DEFAULT_CURRENT_DIRECTORY_VARIABLE.upper()]
    assert not kept, f"the children's mapping keeps {kept}"

    committed = world.commit(cwd=checkout, hooks=framework)

    shown = outcome(completed=committed)
    ran = marker.read_bytes().decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS) if marker.is_file() else ""
    assert ran == "", f"a git stand-in at the work tree's top ran ({ran!r} in {marker}); {shown}"
    assert committed.returncode == EXIT_OK, f"the commit failed: {shown}"
    stand_in = checkout / (GIT_STAND_IN_NAMES[0] if ON_WINDOWS else GIT_STAND_IN_NAMES[1])
    control = run_bounded(argv=(str(stand_in),), cwd=world.base, environment=world.environment())
    control_shown = outcome(completed=control)
    assert control.returncode == GIT_STAND_IN_STATUS, f"the stand-in {stand_in} does not exit 1: {control_shown}"
    assert marker.is_file(), f"the stand-in {stand_in} wrote no {marker}: {control_shown}"


# --- #179 verify iteration 01, B1 (devops): the full checks without git's repository variables ----------------------


def git_environment_constants() -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    """``setup_hooks.GIT_LOCAL_ENV`` and ``GIT_CONFIG_PAIR_PREFIXES``, read with ``ast``: the variables with which git
    points its children at its repository (``git rev-parse --local-env-vars``), and the prefixes of its numbered
    config pairs."""
    constants = module_constants(path=SETUP_HOOKS_PATH)
    local_env = constants.get(NAME_GIT_LOCAL_ENV)
    prefixes = constants.get(NAME_GIT_CONFIG_PAIR_PREFIXES)
    assert isinstance(local_env, tuple) and local_env, f"setup_hooks.py has no constant {NAME_GIT_LOCAL_ENV}"
    assert isinstance(prefixes, tuple) and prefixes, f"setup_hooks.py has no constant {NAME_GIT_CONFIG_PAIR_PREFIXES}"
    return tuple(str(name) for name in local_env), tuple(str(prefix) for prefix in prefixes)


def repository_variables(*, names: Sequence[str], local_env: Sequence[str], prefixes: Sequence[str]) -> List[str]:
    """The names among ``names`` that point git at a repository: those of ``local_env`` and those that start with one
    of ``prefixes``, compared upper-cased."""
    listed = {name.upper() for name in local_env}
    starts = tuple(prefix.upper() for prefix in prefixes)
    return sorted(name for name in names if name.upper() in listed or name.upper().startswith(starts))


def test_the_copied_environment_constants_equal_their_sources() -> None:
    """B1 (review/devops/verify-01.md), design C3 step 5: read with ``ast``, the template's ``GIT_LOCAL_ENV`` and
    ``GIT_CONFIG_PAIR_PREFIXES`` equal ``setup_hooks``' constants of those names: the template imports nothing from the
    framework, so it carries copies."""
    setup_hooks = module_constants(path=SETUP_HOOKS_PATH)
    hook = module_constants(path=template(name=PRE_COMMIT_HOOK))
    needed = ((SETUP_HOOKS_PATH.name, setup_hooks), ("templates/githooks/pre-commit", hook))
    missing = [
        f"{source}: {name}" for source, constants in needed for name in ENVIRONMENT_COPIES if name not in constants
    ]
    assert not missing, f"no constant module-level value for {missing} (issue #179, review/devops/verify-01.md B1)"

    differing = [
        (name, hook[name], setup_hooks[name]) for name in ENVIRONMENT_COPIES if hook[name] != setup_hooks[name]
    ]
    assert not differing, f"(name, the template's copy, setup_hooks' value) that differ: {differing}"


def test_checks_environment_drops_the_variables_that_point_git_at_a_repository(
    program: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B1 (review/devops/verify-01.md), design C3 step 5: with ``GIT_DIR``, ``GIT_CONFIG_KEY_0`` and
    ``GIT_CONFIG_VALUE_0`` set in this process (``pytest.MonkeyPatch``, undone after the row), ``checks_environment()``
    holds none of them, and keeps ``PATH`` and ``GIT_CONFIG_GLOBAL``, a git variable outside ``GIT_LOCAL_ENV``, with
    their values."""
    checks_environment = defined(module=program, name=NAME_CHECKS_ENVIRONMENT, what="the hook program")
    dropped = (GIT_DIR_VARIABLE, CONFIG_PAIR_KEY, CONFIG_PAIR_VALUE)
    for name in dropped:
        monkeypatch.setenv(name=name, value=CHECKS_ENVIRONMENT_VALUE)
    monkeypatch.setenv(name=KEPT_GIT_VARIABLE, value=CHECKS_ENVIRONMENT_VALUE)
    search_path = os.environ.get(PATH_VARIABLE)
    assert search_path, f"this process has no {PATH_VARIABLE}, so the row cannot show it is kept"

    environment = checks_environment()

    upper = {name.upper() for name in dropped}
    kept = sorted(name for name in environment if name.upper() in upper)
    assert not kept, f"checks_environment() keeps {kept}"
    assert environment.get(PATH_VARIABLE) == search_path, f"checks_environment() does not keep {PATH_VARIABLE}"
    assert environment.get(KEPT_GIT_VARIABLE) == CHECKS_ENVIRONMENT_VALUE, (
        f"checks_environment() drops {KEPT_GIT_VARIABLE}"
    )


def test_a_linked_worktree_push_runs_the_full_checks_without_gits_repository_variables(world: World) -> None:
    """B1 (review/devops/verify-01.md), AC-6.1, AC-2.1, design C3 step 5: in a linked worktree git gives a hook its
    ``GIT_DIR`` (git-scm githooks). A no-commit push from there chains the pre-push with the ``GIT_DIR`` git gives the
    hook it runs itself (a reference push) and the row's sentinel, then runs the two full checks from the main
    checkout's venv with the linked worktree's top as their ``cwd``, and neither check sees a variable of
    ``setup_hooks.GIT_LOCAL_ENV`` or a ``GIT_CONFIG_KEY_*`` or ``GIT_CONFIG_VALUE_*`` pair, so a git call of the checks
    in another repository finds that repository, as it does from the main checkout."""
    local_env, prefixes = git_environment_constants()
    main = world.no_commit_checkout()
    common = main / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    stub = world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=PRE_PUSH_HOOK)
    linked = world.linked_worktree(checkout=main)
    remote = world.remote()
    sentinel = "the sentinel of a push from a linked worktree"
    world.extra[SENTINEL_VARIABLE] = sentinel
    reference = world.run_git(cwd=linked, args=(PUSH, remote.as_posix(), REFERENCE_PUSH_REFSPEC), hooks=stub.parent)
    reference_shown = outcome(completed=reference)
    assert reference.returncode == EXIT_OK, f"git did not run {stub} itself; {reference_shown}"
    given = stub_entries(stub=stub)
    assert len(given) == 1, f"run by git itself, {stub} logged {described_entries(entries=given)}; {reference_shown}"
    stub_log(stub=stub).unlink()
    git_dir = given[0][STUB_FIELD_GIT_DIR]
    assert git_dir, f"git gave the pre-push of a linked worktree no {GIT_DIR_VARIABLE}: {given[0]}; {reference_shown}"

    pushed = world.push(cwd=linked, remote=remote, hooks=framework)

    shown = outcome(completed=pushed)
    assert pushed.returncode == EXIT_OK, f"the push failed: {shown}"
    entries = stub_entries(stub=stub)
    assert len(entries) == 1, f"{stub} logged {described_entries(entries=entries)}; {shown}"
    assert entries[0][STUB_FIELD_GIT_DIR] == git_dir, (
        f"the chained pre-push's {GIT_DIR_VARIABLE} is {entries[0][STUB_FIELD_GIT_DIR]!r}, git gives {git_dir!r}"
    )
    assert entries[0][STUB_FIELD_SENTINEL] == sentinel, f"the chained pre-push lost the sentinel: {entries[0]}"
    calls = stubs().recorded_calls(venv=world.recording)
    expected = full_checks(root=main, top=linked)
    recorded = [check_key(call=call) for call in calls]
    assert recorded == expected, f"the push recorded {recorded}, not {expected}: {shown}"
    leaked = [
        (
            Path(call.arguments[0]).name,
            repository_variables(names=call.git_variables, local_env=local_env, prefixes=prefixes),
        )
        for call in calls
    ]
    assert all(not names for _, names in leaked), f"(full check, the repository variables it got): {leaked}; {shown}"


# --- #179 verify iteration 01, B1 (best practice): the MSYS2 command line (review/best-practice/verify-01.md) --------


def msys2_expected(*, argument: str) -> str:
    """``argument`` as git-for-windows ``compat/mingw.c`` ``quote_arg_msys2`` writes it, this module's own statement of
    the rule: ``""`` where it is empty; unchanged where it holds none of ``MSYS2_QUOTED``; else in double quotes, with
    a backslash before each backslash and double quote."""
    if not argument:
        return MSYS2_EMPTY_ARGUMENT
    if not any(character in MSYS2_QUOTED for character in argument):
        return argument
    escaped = "".join(
        f"{MSYS2_ESCAPE}{character}" if character in MSYS2_ESCAPED else character for character in argument
    )
    return f"{MSYS2_QUOTE}{escaped}{MSYS2_QUOTE}"


def msys2_expected_line(*, argv: Sequence[str]) -> str:
    """The command line git builds for its MSYS2 shell: every element quoted by ``msys2_expected``, one space
    between."""
    return MSYS2_SEPARATOR.join(msys2_expected(argument=argument) for argument in argv)


@pytest.mark.parametrize(argnames=("argument", "expected"), argvalues=MSYS2_QUOTED_ROWS)
def test_msys2_quoted_quotes_an_argument_as_git_for_windows_does(
    argument: str, expected: str, program: ModuleType
) -> None:
    """B1 (review/best-practice/verify-01.md), V2 (review/adversarial-verifier/verify-iteration-02.md), design C2
    step 4: ``msys2_quoted`` is ``quote_arg_msys2``. An argument holding a space, a tab, a line feed or a carriage
    return (git's ``isspace``), a backslash, ``"``, ``{``, ``'``, ``?``, ``*`` or ``~`` goes in double quotes, with a
    backslash before each backslash and ``"``; an empty one is ``""``; any other is unchanged. This module's own
    statement of the rule (``msys2_expected``), which the chain seam row uses, gives the same answer."""
    msys2_quoted = defined(module=program, name=NAME_MSYS2_QUOTED, what="the hook program")

    quoted = msys2_quoted(argument=argument)

    assert quoted == expected, f"msys2_quoted({argument!r}) is {quoted!r}, not {expected!r}"
    assert msys2_expected(argument=argument) == expected, (
        f"this module's rule gives {msys2_expected(argument=argument)!r}"
    )


def backslash_run_end(*, argument: str, start: int) -> int:
    """The index just past the run of backslashes in ``argument`` that starts at ``start``."""
    end = start
    while end < len(argument) and argument[end] == MSVC_BACKSLASH:
        end += 1
    return end


def msvc_expected(*, argument: str) -> str:
    """``argument`` as git-for-windows ``compat/mingw.c`` ``quote_arg_msvc`` writes it, this module's own statement of
    the rule: a run of backslashes followed by ``"`` or by the end is doubled, and a ``"`` gets a backslash in front;
    the result goes in double quotes where the argument is empty, holds one of ``MSVC_FORCING``, or had a backslash
    added; else the argument is unchanged."""
    pieces: List[str] = []
    escaped = False
    index = 0
    while index < len(argument):
        if argument[index] == MSVC_BACKSLASH:
            end = backslash_run_end(argument=argument, start=index)
            doubled = end == len(argument) or argument[end] == MSVC_QUOTE
            pieces.append(argument[index:end] * (2 if doubled else 1))
            escaped = escaped or doubled
            index = end
            continue
        if argument[index] == MSVC_QUOTE:
            pieces.append(MSVC_BACKSLASH)
            escaped = True
        pieces.append(argument[index])
        index += 1
    forced = not argument or any(character in MSVC_FORCING for character in argument)
    if not forced and not escaped:
        return argument
    return f"{MSVC_QUOTE}{''.join(pieces)}{MSVC_QUOTE}"


def msvc_expected_line(*, argv: Sequence[str]) -> str:
    """The command line git builds for any other program: every element quoted by ``msvc_expected``, one space
    between."""
    return MSVC_SEPARATOR.join(msvc_expected(argument=argument) for argument in argv)


@pytest.mark.parametrize(argnames=("argument", "expected"), argvalues=MSVC_QUOTED_ROWS)
def test_msvc_quoted_quotes_an_argument_as_git_for_windows_does(
    argument: str, expected: str, program: ModuleType
) -> None:
    """B1 (review/best-practice/verify-02.md), AC-2.1, AC-2.5, design C2 step 4: ``msvc_quoted`` is
    ``quote_arg_msvc``. The rows, as the characters read (backslash written ``\\``): ``plain`` is ``plain``; the empty
    argument is ``""``; ``a b``, ``a<tab>b``, ``a<line feed>b`` and ``a<carriage return>b`` are in double quotes; so
    are ``x{y,z}``, ``it's``, ``*`` and ``?``; ``~u`` is unchanged; ``a"b`` is ``"a\\"b"``; ``a\\b`` is unchanged;
    ``a\\"b`` is ``"a\\\\\\"b"``; ``a b\\`` is ``"a b\\\\"``; ``a\\`` is ``"a\\\\"``. This module's own statement of
    the rule (``msvc_expected``), which the chain seam row uses, gives the same answer; it is asserted first, so the
    row fails on the program alone."""
    assert msvc_expected(argument=argument) == expected, (
        f"this module's rule gives {msvc_expected(argument=argument)!r}, not {expected!r}"
    )
    msvc_quoted = defined(module=program, name=NAME_MSVC_QUOTED, what="the hook program")

    quoted = msvc_quoted(argument=argument)

    assert quoted == expected, f"msvc_quoted({argument!r}) is {quoted!r}, not {expected!r}"


def test_msvc_command_line_joins_the_quoted_arguments_with_one_space(program: ModuleType) -> None:
    """B1 (review/best-practice/verify-02.md), AC-2.1, AC-2.5, design C2 step 4: ``msvc_command_line`` of the
    arguments of ``MSVC_QUOTED_ROWS`` is their quoted forms in order, one space between, as ``mingw_spawnve_fd`` joins
    them."""
    rows = [tuple(str(value) for value in row.values) for row in MSVC_QUOTED_ROWS]
    argv = [argument for argument, _ in rows]
    expected = MSVC_SEPARATOR.join(quoted for _, quoted in rows)
    assert msvc_expected_line(argv=argv) == expected, f"this module's rule gives {msvc_expected_line(argv=argv)!r}"
    msvc_command_line = defined(module=program, name=NAME_MSVC_COMMAND_LINE, what="the hook program")

    line = msvc_command_line(argv=argv)

    assert line == expected, f"msvc_command_line({argv!r}) is {line!r}, not {expected!r}"


@pytest.mark.parametrize(argnames=("path", "expected"), argvalues=IS_MSYS2_SHELL_ROWS)
def test_is_msys2_shell_takes_the_sh_exe_of_a_usr_bin_directory(path: str, expected: bool, program: ModuleType) -> None:
    """B1 (review/best-practice/verify-01.md), design C2 step 4: ``is_msys2_shell`` is ``is_msys2_sh``: True where the
    last three parts are ``usr``, ``bin`` and ``sh.exe``, compared without case, whether the path is read as a Windows
    or a POSIX path; False for Git's ``bin/sh.exe`` and for ``usr/bin/bash.exe``."""
    is_msys2_shell = defined(module=program, name=NAME_IS_MSYS2_SHELL, what="the hook program")

    answers = [is_msys2_shell(path=form(path)) for form in (PureWindowsPath, PurePosixPath)]

    assert answers == [expected, expected], f"is_msys2_shell({path!r}) is {answers} as (Windows, POSIX), not {expected}"


def started_argv(*, keywords: Mapping[str, Any]) -> Any:
    """What a ``start_child`` call was given to start: a command line as it is, an argument list as a list of text."""
    given = keywords.get(KEYWORD_ARGV)
    if isinstance(given, str) or given is None:
        return given
    return [str(part) for part in given]


def test_a_chain_through_the_msys2_shell_starts_it_with_gits_command_line(
    program: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B1 (review/best-practice/verify-01.md and verify-02.md), AC-2.1, AC-2.5, design C2 step 4: on Windows
    (``ON_WINDOWS`` set and ``chained_argv`` given ``windows=True``, so the row runs on every OS), with ``lookup``
    answering and ``start_child`` replaced by a recorder, ``GitHook.chain`` of a ``pre-push`` in
    ``<case>/O'Brien/.git/hooks`` with the arguments ``origin``, ``x{y,z}`` and ``it's`` starts the interpreter as
    git starts it: with one string, the command line git builds from the interpreter, the hook's ``/`` path and the
    arguments, and with the interpreter as the program to run. For Git for Windows' MSYS2 shell
    (``.../usr/bin/sh.exe``) that line is ``quote_arg_msys2``'s; for Git's ``bin/sh.exe``, a ``python`` and
    ``.../usr/bin/bash.exe`` it is ``quote_arg_msvc``'s, in which the hook's path, holding a ``'``, is in double
    quotes."""
    hook_class = defined(module=program, name=NAME_PRE_PUSH_HOOK_CLASS, what="the hook program")
    chained_argv = defined(module=program, name=NAME_CHAINED_ARGV, what="the hook program")
    defined(module=program, name=NAME_START_CHILD, what="the hook program")
    started: List[Dict[str, Any]] = []

    def recording_start(**keywords: Any) -> int:
        started.append(dict(keywords))
        return EXIT_OK

    monkeypatch.setattr(target=program, name=NAME_ON_WINDOWS, value=True)
    monkeypatch.setattr(target=program, name=NAME_CHAINED_ARGV, value=functools.partial(chained_argv, windows=True))
    monkeypatch.setattr(target=program, name=NAME_START_CHILD, value=recording_start)
    results: List[Tuple[str, Any, List[Any]]] = []
    expected: List[Tuple[str, Any, List[Any]]] = []

    for label, line, found, through_msys2 in CHAIN_SEAM_CASES:
        common = tmp_path / label / QUOTE_DIR_NAME / GIT_DIR_NAME
        hook = common / DEFAULT_HOOKS_DIR_NAME / PRE_PUSH_HOOK
        write_file(path=hook, data=line.encode(encoding=ASCII) + LINE_END + SECOND_LINE)
        copy = tmp_path / label / FRAMEWORK_HOOKS_DIR_NAME / PRE_PUSH_HOOK
        write_file(path=copy, data=b"")
        monkeypatch.setattr(target=program, name=NAME_LOOKUP, value=recording_lookup(found=Path(found), asked=[]))
        started.clear()
        status = hook_class(program=copy, arguments=CHAIN_SEAM_ARGUMENTS).chain(common=common, data=None)
        given = [(started_argv(keywords=keywords), keywords.get(KEYWORD_EXECUTABLE)) for keywords in started]
        results.append((label, status, given))
        argv = [str(Path(found)), hook.as_posix(), *CHAIN_SEAM_ARGUMENTS]
        command_line = msys2_expected_line(argv=argv) if through_msys2 else msvc_expected_line(argv=argv)
        assert f"{MSVC_QUOTE}{hook.as_posix()}{MSVC_QUOTE}" in command_line, (
            f"({label}) this module's rule leaves the hook's path {hook.as_posix()!r} unquoted: {command_line!r}"
        )
        expected.append((label, EXIT_OK, [(command_line, str(Path(found)))]))

    assert results == expected, (
        f"(case, chain's status, (what start_child was given, its executable)) are {results}, not {expected}"
    )


def logged_lines(*, log: Path) -> List[str]:
    """The lines of ``log``; none where it does not exist."""
    if not log.is_file():
        return []
    return log.read_bytes().decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).splitlines()


def test_a_chained_sh_hook_gets_the_arguments_git_gives_it(world: World) -> None:
    """B1 (review/best-practice/verify-01.md), AC-2.1, AC-2.5: a chained ``#!/bin/sh`` pre-push in a directory
    named ``O'Brien-{a,b}``, which the chain record names, logs its arguments. A push to the remote
    ``../remote~{y,z}.git`` in which git runs that hook itself (the reference) logs that location twice, the remote's
    name and location as git passes them to a pre-push; the no-commit push to it exits 0, and its chained hook logs
    the same arguments. On Windows the hook gets them only from the command line git builds for its MSYS2 shell;
    elsewhere the kernel starts the hook with the list, so the row holds by construction."""
    assert_chained_hook_gets_gits_arguments(world=world, template=SHELL_ARGUMENTS_TEMPLATE)


def test_a_chained_bash_hook_gets_the_arguments_git_gives_it(world: World) -> None:
    """B1 (review/best-practice/verify-02.md), AC-2.1, AC-2.5: the row above with a chained ``#!/bin/bash`` pre-push,
    which Git for Windows starts through ``.../usr/bin/bash.exe``, not its MSYS2 ``sh.exe``: the reference push in
    which git runs it itself logs ``../remote~{y,z}.git`` twice, and the no-commit push exits 0 with the chained hook
    logging the same. On Windows the hook gets them only from the command line ``quote_arg_msvc`` builds, whose
    double quotes keep the MSYS2 runtime from reading the ``'`` and the braces; elsewhere the kernel starts the hook
    with the list, so the row holds by construction."""
    assert_chained_hook_gets_gits_arguments(world=world, template=BASH_ARGUMENTS_TEMPLATE)


def assert_chained_hook_gets_gits_arguments(*, world: World, template: str) -> None:
    """A chained pre-push written from ``template`` (``{log}`` its log) in ``O'Brien-{a,b}``, named by the chain
    record, logs the same arguments in a no-commit push to ``../remote~{y,z}.git`` as in a push in which git runs it
    itself, and the no-commit push exits 0."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    directory = world.base / SPECIAL_HOOKS_DIR_NAME
    log = world.base / SHELL_ARGUMENTS_LOG_NAME
    script = template.format(log=log.as_posix())
    write_executable(path=directory / PRE_PUSH_HOOK, data=script.encode(encoding=TEXT_ENCODING))
    write_chain_record(common=common, scope=SCOPE_GLOBAL, value=directory.as_posix())
    remote = world.base / SPECIAL_REMOTE_DIR_NAME
    remote.mkdir()
    world.git_ok(cwd=remote, args=INIT_BARE)
    reference = world.run_git(
        cwd=checkout, args=(PUSH, SPECIAL_REMOTE_LOCATION, REFERENCE_PUSH_REFSPEC), hooks=directory
    )
    reference_shown = outcome(completed=reference)
    assert reference.returncode == EXIT_OK, f"git did not run {directory / PRE_PUSH_HOOK} itself; {reference_shown}"
    given = logged_lines(log=log)
    assert given == [SPECIAL_REMOTE_LOCATION, SPECIAL_REMOTE_LOCATION], (
        f"run by git itself, the hook logged {given}; {reference_shown}"
    )
    log.unlink()

    pushed = world.run_git(cwd=checkout, args=(PUSH, SPECIAL_REMOTE_LOCATION, PUSH_REFSPEC), hooks=framework)

    shown = outcome(completed=pushed)
    chained = logged_lines(log=log)
    assert chained == given, f"the chained hook logged {chained}, git gives it {given}; {shown}"
    assert pushed.returncode == EXIT_OK, f"the push failed: {shown}"


# --- #176: the no-commit leak guard (.claude/specs/issue-176-no-commit-leak-guard/change.md) -------------------------


def heads(*, branch: str) -> str:
    """``refs/heads/<branch>``."""
    return f"{HEADS_PREFIX}{branch}"


def refspec(*, branch: str, target: Optional[str] = None) -> str:
    """The refspec that pushes the local ``branch`` to the remote's ``target``, ``branch`` where it is None."""
    return f"{heads(branch=branch)}{REFSPEC_SEPARATOR}{heads(branch=target or branch)}"


def blocked_lines(*, text: str) -> List[str]:
    """The lines of ``text`` that hold ``BLOCKED``."""
    return [line for line in text.splitlines() if TEXT_BLOCKED in line]


def has_blocked_line(*, text: str, parts: Sequence[str]) -> bool:
    """Whether one line of ``text`` holds ``BLOCKED`` and each of ``parts``."""
    return any(all(part in line for part in parts) for line in blocked_lines(text=text))


@dataclass(frozen=True)
class GuardWorld:
    """A no-commit checkout of the #176 rows: its top, its git common directory, its framework hook directory, its
    chained ``pre-push`` stub in ``<common>/hooks`` and the full name of its one commit."""

    checkout: Path
    common: Path
    framework: Path
    stub: Path
    base: str


def guard_world(*, world: World, entries: Sequence[str] = (), object_format: Optional[str] = None) -> GuardWorld:
    """A no-commit checkout (``World.no_commit_checkout``) whose exclude file holds ``/venv/``, ``/scripts/`` and then
    ``entries``, with the framework hooks and a chained ``pre-push`` stub, as the #179 push rows build theirs."""
    checkout = world.no_commit_checkout(object_format=object_format)
    common = checkout / GIT_DIR_NAME
    if entries:
        exclude(common=common, entries=entries)
    framework = world.framework_hooks(common=common)
    stub = world.chained_stub(directory=common / DEFAULT_HOOKS_DIR_NAME, name=PRE_PUSH_HOOK)
    base = world.object_name(cwd=checkout)
    return GuardWorld(checkout=checkout, common=common, framework=framework, stub=stub, base=base)


def guarded_push(*, world: World, guarded: GuardWorld, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    """The push ``args`` from the checkout, ``core.hooksPath`` naming its framework hook directory."""
    return world.run_git(cwd=guarded.checkout, args=args, hooks=guarded.framework)


def assert_refused(
    *, completed: subprocess.CompletedProcess[str], carries: Sequence[Tuple[str, str, str]], shown: str
) -> None:
    """AC-1: the push exited 1; for each ``(local ref, path, commit)`` of ``carries`` one ``BLOCKED`` line of standard
    error names all three; and one line of it names ``git rm --cached`` and the exclude file."""
    assert completed.returncode == EXIT_FAILED, f"the push did not exit 1: {shown}"
    unnamed = [carry for carry in carries if not has_blocked_line(text=completed.stderr, parts=carry)]
    assert not unnamed, f"no BLOCKED line of standard error names the (local ref, path, commit) {unnamed}: {shown}"
    remedies = [line for line in completed.stderr.splitlines() if TEXT_REMEDY in line and EXCLUDE_RELATIVE.name in line]
    assert remedies, f"no line of standard error names {TEXT_REMEDY!r} and the exclude file: {shown}"


def assert_nothing_started(*, world: World, guarded: GuardWorld, remote: Path, before: str, shown: str) -> None:
    """A refused push started neither the chained pre-push nor a full check, and the remote's refs are ``before``."""
    assert stub_entries(stub=guarded.stub) == [], f"the chained pre-push ran: {shown}"
    assert world.recorded() == [], f"a full check started: {world.recorded()}; {shown}"
    refs = world.remote_refs(remote=remote)
    assert refs == before, f"the remote's refs moved from {before!r} to {refs!r}: {shown}"


def assert_passed(*, world: World, guarded: GuardWorld, args: Sequence[str]) -> bytes:
    """AC-2: the guarded push ``args`` exits 0, its chained pre-push ran once with the bytes git writes to a pre-push it
    runs itself for ``args`` (``World.written_input``), and the full checks ran; those bytes are returned."""
    written = world.written_input(stub=guarded.stub, cwd=guarded.checkout, args=args)

    pushed = guarded_push(world=world, guarded=guarded, args=args)

    shown = outcome(completed=pushed)
    assert pushed.returncode == EXIT_OK, f"the guard refused a push that carries no framework path: {shown}"
    entries = stub_entries(stub=guarded.stub)
    assert len(entries) == 1, f"{guarded.stub} logged {described_entries(entries=entries)}: {shown}"
    given = stub_input(entry=entries[0])
    assert given == written, f"the chained pre-push got {given!r}, git writes {written!r}: {shown}"
    expected = full_checks(root=guarded.checkout, top=guarded.checkout)
    assert world.recorded() == expected, f"the push recorded {world.recorded()}, not {expected}: {shown}"
    return written


def assert_contrast_refused(
    *, world: World, guarded: GuardWorld, remote: Path, location: str, path: str = LEAKED_PATH
) -> None:
    """The contrast of a row whose push the guard passes, which fails that row while no guard exists: from the same
    checkout, a new branch from its first commit that adds ``path``, pushed to ``location`` as a new ref, is refused
    naming the path, its commit and its local ref (AC-1); the chained pre-push and the full checks run no more than
    before, and the remote keeps its refs."""
    logged = len(stub_entries(stub=guarded.stub))
    recorded = world.recorded()
    leak = world.branch_commit(
        cwd=guarded.checkout,
        branch=CONTRAST_BRANCH,
        start=guarded.base,
        added={path: LEAK_BYTES},
        message=LEAK_MESSAGE,
    )
    before = world.remote_refs(remote=remote)

    pushed = guarded_push(world=world, guarded=guarded, args=(PUSH, location, refspec(branch=CONTRAST_BRANCH)))

    shown = f"the contrast push of {path}: {outcome(completed=pushed)}"
    assert_refused(completed=pushed, carries=((heads(branch=CONTRAST_BRANCH), path, leak),), shown=shown)
    assert len(stub_entries(stub=guarded.stub)) == logged, f"the chained pre-push ran: {shown}"
    assert world.recorded() == recorded, f"a full check started: {world.recorded()}; {shown}"
    assert world.remote_refs(remote=remote) == before, f"the remote's refs moved: {shown}"


# --- #176 change.md Files, review iteration-01 C7: the copied exclude grammar ---------------------------------------


def test_the_copied_exclude_constants_equal_their_sources() -> None:
    """#176 change.md Files, review iteration-01 C7: read with ``ast``, the template's ``INFO_DIR_NAME``,
    ``EXCLUDE_FILENAME``, ``ENTRY_ANCHOR``, ``DIRECTORY_SUFFIX`` and ``UNHIDDEN_CHARACTERS`` equal ``install_mode``'s:
    the template imports nothing from the framework, so it carries copies."""
    install_mode = module_constants(path=INSTALL_MODE_PATH)
    hook = module_constants(path=template(name=PRE_COMMIT_HOOK))
    needed = ((INSTALL_MODE_PATH.name, install_mode), ("templates/githooks/pre-commit", hook))
    missing = [f"{source}: {name}" for source, constants in needed for name in EXCLUDE_COPIES if name not in constants]
    assert not missing, f"no constant module-level value for {missing} (issue #176, the copied exclude grammar)"

    differing = [(name, hook[name], install_mode[name]) for name in EXCLUDE_COPIES if hook[name] != install_mode[name]]
    assert not differing, f"(name, the template's copy, install_mode's value) that differ: {differing}"


def test_both_exclude_grammars_agree(program: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    """#176 change.md Files, review iteration-01 C7: the template's copy of ``install_mode``'s exclude grammar gives
    its answers, as ``test_both_chained_directory_rules_agree`` holds a copied rule. For each case of
    ``EXCLUDE_DATA_CASES`` (no bytes, CRLF lines, two carriage returns, a last line with no line feed, a CRLF file
    whose last line has none, bytes that are not UTF-8, Rule 8's entries) ``exclude_lines`` gives the lines
    ``install_mode.whole_lines`` gives and the case states. For each case of ``EXCLUDE_LINE_CASES`` (no anchor, a
    negation, ``*``, ``?``, ``[``, a backslash, not UTF-8, an empty rest, ``/a/``, ``/.claude``, two trailing slashes,
    ...) and each whole line the data cases hold, ``excluded_path`` gives the path ``install_mode._named_path`` gives,
    and the case's where it states one."""
    copies = (NAME_EXCLUDE_LINES, NAME_EXCLUDED_PATH)
    missing = [name for name in copies if not callable(getattr(program, name, None))]
    assert not missing, f"the hook program defines no {missing}: the copied exclude grammar of issue #176"
    install_mode = load_install_mode(monkeypatch=monkeypatch)
    sources = (NAME_WHOLE_LINES, NAME_NAMED_PATH)
    absent = [name for name in sources if not callable(getattr(install_mode, name, None))]
    assert not absent, f"install_mode.py defines no {absent}: the grammar the template copies (issue #180, D2)"
    exclude_lines = getattr(program, NAME_EXCLUDE_LINES)
    excluded_path = getattr(program, NAME_EXCLUDED_PATH)
    whole_lines = getattr(install_mode, NAME_WHOLE_LINES)
    named_path = getattr(install_mode, NAME_NAMED_PATH)
    read = [line for _, data, _ in EXCLUDE_DATA_CASES for line in whole_lines(data=data)]
    line_cases = (
        *EXCLUDE_LINE_CASES,
        *((f"a-whole-line-of-the-data-cases-{line!r}", line, named_path(line=line)) for line in read),
    )

    line_answers = [
        (label, list(exclude_lines(data=data)), list(whole_lines(data=data)), expected)
        for label, data, expected in EXCLUDE_DATA_CASES
    ]
    path_answers = [
        (label, excluded_path(line=line), named_path(line=line), expected) for label, line, expected in line_cases
    ]

    wrong_lines = [answer for answer in line_answers if not answer[1] == answer[2] == answer[3]]
    assert not wrong_lines, f"(case, exclude_lines', whole_lines', the case's) that differ: {wrong_lines}"
    wrong_paths = [answer for answer in path_answers if not answer[1] == answer[2] == answer[3]]
    assert not wrong_paths, f"(case, excluded_path's, _named_path's, the case's) that differ: {wrong_paths}"


# --- #176 AC-1: a new commit that carries a framework path refuses the push -----------------------------------------


@dataclass(frozen=True)
class CarryRow:
    """An AC-1 row: the exclude entries the checkout gets beyond ``/venv/`` and ``/scripts/``, the path its new commit
    adds, whether that path is staged with ``--cacheinfo`` alone, and the ``core.ignorecase`` the row sets (None: as
    ``git init`` left it)."""

    entries: Tuple[str, ...]
    path: str
    cached: bool
    ignorecase: Optional[bool]


CARRY_ROWS = (
    pytest.param(
        CarryRow(entries=(MARKER_ENTRY,), path=MARKER_PATH, cached=False, ignorecase=None),
        id="a-force-added-excluded-file",
    ),
    pytest.param(
        CarryRow(entries=(), path=LEAKED_PATH, cached=False, ignorecase=None),
        id="a-file-below-an-excluded-directory",
    ),
    pytest.param(
        CarryRow(entries=(CLAUDE_ENTRY,), path=SETTINGS_PATH, cached=False, ignorecase=None),
        id="a-file-below-a-directory-excluded-without-a-trailing-slash",
    ),
    pytest.param(
        CarryRow(entries=(), path=MIXED_CASE_PATH, cached=True, ignorecase=True),
        id="a-mixed-case-path-where-core-ignorecase-is-true",
    ),
)


@pytest.mark.parametrize(argnames="row", argvalues=CARRY_ROWS)
def test_a_new_commit_that_carries_a_framework_path_refuses_the_push(row: CarryRow, world: World) -> None:
    """#176 AC-1, DL-002, DL-004: a new commit on ``leak`` that adds a force-added excluded file (the marker, excluded
    by its own entry), a file below ``/scripts/``, a file below ``/.claude`` (an entry with no trailing ``/``), or
    ``Scripts/Leaked.py`` with ``core.ignorecase`` true (staged with ``--cacheinfo`` alone), pushed to the remote's
    ``main``, exits 1 with a ``BLOCKED`` line of standard error naming the local ref ``refs/heads/leak``, the path and
    the full commit name, and a line naming ``git rm --cached`` and the exclude file; neither the chained pre-push nor a
    full check starts, and the remote holds no ref."""
    guarded = guard_world(world=world, entries=row.entries)
    if row.ignorecase is not None:
        world.git_ok(cwd=guarded.checkout, args=(*SET_IGNORECASE, GIT_TRUE if row.ignorecase else GIT_FALSE))
    files = {row.path: LEAK_BYTES}
    leak = world.branch_commit(
        cwd=guarded.checkout,
        branch=LEAK_BRANCH,
        start=guarded.base,
        added=None if row.cached else files,
        cached=files if row.cached else None,
        message=LEAK_MESSAGE,
    )
    remote = world.remote()

    pushed = guarded_push(
        world=world, guarded=guarded, args=(PUSH, remote.as_posix(), refspec(branch=LEAK_BRANCH, target=TRUNK))
    )

    shown = outcome(completed=pushed)
    assert_refused(completed=pushed, carries=((heads(branch=LEAK_BRANCH), row.path, leak),), shown=shown)
    assert_nothing_started(world=world, guarded=guarded, remote=remote, before="", shown=shown)


def test_a_framework_path_added_before_the_tip_and_deleted_at_it_refuses_the_push(world: World) -> None:
    """#176 AC-1, DL-004: on ``leak`` one commit adds the marker, excluded by its own entry, and the tip takes it out
    again with ``git rm --cached``. The push of ``leak`` exits 1 naming the marker and the commit that added it, and
    no ``BLOCKED`` line names the tip, which only deletes it; nothing starts and the remote holds no ref."""
    guarded = guard_world(world=world, entries=(MARKER_ENTRY,))
    added = world.branch_commit(
        cwd=guarded.checkout,
        branch=LEAK_BRANCH,
        start=guarded.base,
        added={MARKER_PATH: LEAK_BYTES},
        message=LEAK_MESSAGE,
    )
    tip = world.branch_commit(cwd=guarded.checkout, branch=LEAK_BRANCH, removed=(MARKER_PATH,), message=REMOVE_MESSAGE)
    remote = world.remote()

    pushed = guarded_push(world=world, guarded=guarded, args=(PUSH, remote.as_posix(), refspec(branch=LEAK_BRANCH)))

    shown = outcome(completed=pushed)
    assert_refused(completed=pushed, carries=((heads(branch=LEAK_BRANCH), MARKER_PATH, added),), shown=shown)
    naming_tip = [line for line in blocked_lines(text=pushed.stderr) if tip in line]
    assert not naming_tip, f"the tip {tip}, which only deletes {MARKER_PATH}, is named: {naming_tip}; {shown}"
    assert_nothing_started(world=world, guarded=guarded, remote=remote, before="", shown=shown)


def test_a_forced_push_over_a_remote_oid_the_clone_lacks_is_judged(world: World) -> None:
    """#176 AC-1, AC-5 (an absent remote oid is an answer, not a failure): the remote's ``main`` moved to a commit
    that another clone pushed and this clone never fetched. A forced push of ``main``, whose new commit adds the
    marker, exits 1 naming the marker, the commit and ``refs/heads/main``, and no ``BLOCKED`` line names a failed
    query; nothing starts, and the remote's ``main`` stays where the other clone put it."""
    guarded = guard_world(world=world, entries=(MARKER_ENTRY,))
    remote = world.remote()
    world.git_ok(cwd=guarded.checkout, args=(PUSH, QUIET_FLAG, remote.as_posix(), refspec(branch=TRUNK)))
    other = world.base / OTHER_CLONE_DIR_NAME
    world.git_ok(cwd=world.base, args=(*CLONE_QUIET, remote.as_posix(), other.as_posix()))
    world.git_ok(cwd=other, args=(*EMPTY_COMMIT, MOVED_MESSAGE))
    world.git_ok(cwd=other, args=(PUSH, QUIET_FLAG, REMOTE_NAME, refspec(branch=TRUNK)))
    moved = world.object_name(cwd=other)
    lacked = world.run_git(cwd=guarded.checkout, args=(*CAT_FILE_EXISTS, moved))
    assert lacked.returncode != EXIT_OK, f"the clone holds {moved}, which this row needs it to lack"
    leak = world.branch_commit(
        cwd=guarded.checkout, branch=TRUNK, added={MARKER_PATH: LEAK_BYTES}, message=LEAK_MESSAGE
    )
    before = world.remote_refs(remote=remote)

    pushed = guarded_push(
        world=world, guarded=guarded, args=(PUSH, FORCE_FLAG, remote.as_posix(), refspec(branch=TRUNK))
    )

    shown = outcome(completed=pushed)
    assert_refused(completed=pushed, carries=((heads(branch=TRUNK), MARKER_PATH, leak),), shown=shown)
    queries = [line for line in blocked_lines(text=pushed.stderr) if TEXT_QUERY in line]
    assert not queries, f"the guard took the remote oid {moved}, which the clone lacks, for a failure: {shown}"
    assert_nothing_started(world=world, guarded=guarded, remote=remote, before=before, shown=shown)


def test_two_refs_that_carry_framework_paths_are_both_named(world: World) -> None:
    """#176 AC-1: one push of the new branches ``one`` (a file below ``/scripts/``) and ``two`` (the marker), each a
    commit on the checkout's first commit, exits 1 with a ``BLOCKED`` line for each naming its local ref, its path and
    its commit; nothing starts and the remote holds no ref."""
    guarded = guard_world(world=world, entries=(MARKER_ENTRY,))
    one = world.branch_commit(
        cwd=guarded.checkout, branch=ONE_BRANCH, start=guarded.base, added={ONE_PATH: LEAK_BYTES}, message=LEAK_MESSAGE
    )
    two = world.branch_commit(
        cwd=guarded.checkout,
        branch=TWO_BRANCH,
        start=guarded.base,
        added={MARKER_PATH: LEAK_BYTES},
        message=LEAK_MESSAGE,
    )
    remote = world.remote()
    args = (PUSH, remote.as_posix(), refspec(branch=ONE_BRANCH), refspec(branch=TWO_BRANCH))

    pushed = guarded_push(world=world, guarded=guarded, args=args)

    shown = outcome(completed=pushed)
    carries = ((heads(branch=ONE_BRANCH), ONE_PATH, one), (heads(branch=TWO_BRANCH), MARKER_PATH, two))
    assert_refused(completed=pushed, carries=carries, shown=shown)
    assert_nothing_started(world=world, guarded=guarded, remote=remote, before="", shown=shown)


def test_a_root_commit_that_carries_a_framework_path_refuses_the_push(world: World) -> None:
    """#176 AC-1, change.md Terms (changed paths: a root commit against the empty tree; verify-iteration-01 V1): the
    first commit of the orphan branch ``fresh``, which has no parent, adds ``scripts/leaked.py``. The push of
    ``fresh`` as a new ref exits 1 naming the path, the root commit and ``refs/heads/fresh``; nothing starts and the
    remote holds no ref."""
    guarded = guard_world(world=world)
    checkout = guarded.checkout
    world.git_ok(cwd=checkout, args=(*CHECKOUT_ORPHAN, ROOT_BRANCH))
    write_file(path=checkout / LEAKED_PATH, data=LEAK_BYTES)
    world.git_ok(cwd=checkout, args=(*ADD_FORCED, LEAKED_PATH))
    world.git_ok(cwd=checkout, args=(*COMMIT_WITH_MESSAGE, ROOT_MESSAGE))
    root = world.object_name(cwd=checkout)
    roots = world.git_ok(cwd=checkout, args=(*ROOTS_OF, root)).split()
    assert roots == [root], f"the commit {root} of {ROOT_BRANCH} has a parent: the roots it reaches are {roots}"
    remote = world.remote()

    pushed = guarded_push(world=world, guarded=guarded, args=(PUSH, remote.as_posix(), refspec(branch=ROOT_BRANCH)))

    shown = outcome(completed=pushed)
    assert_refused(completed=pushed, carries=((heads(branch=ROOT_BRANCH), LEAKED_PATH, root),), shown=shown)
    assert_nothing_started(world=world, guarded=guarded, remote=remote, before="", shown=shown)


# --- #176 AC-2: a push that carries no framework path goes on as #179 runs it -----------------------------------------

HELD_BY_TRACKING_REF = "a remote-tracking ref"
HELD_BY_REMOTE_OID = "the remote oid"
REMOTES_PREFIX = "refs/remotes"
TRACKING_REF = f"{REMOTES_PREFIX}/{REMOTE_NAME}/{TRUNK}"
UPSTREAM_BRANCH = f"{REMOTE_NAME}/{TRUNK}"


def test_a_push_that_carries_no_framework_path_goes_on_to_the_chain_and_the_full_checks(world: World) -> None:
    """#176 AC-2: a new branch whose commit adds ``src/app.py`` and paths that start like a framework path or hold its
    name and lie below none (``scriptsx/app.py``, ``src/scripts/app.py``, ``venv.txt``) is pushed: it exits 0, the
    chained pre-push gets the bytes git writes, and the full checks run. The contrast: a new branch adding
    ``scripts/leaked.py`` is refused."""
    guarded = guard_world(world=world)
    added = {relative: CLEAN_BYTES for relative in (APP_PATH, *NEAR_MISS_PATHS)}
    world.branch_commit(
        cwd=guarded.checkout, branch=CLEAN_BRANCH, start=guarded.base, added=added, message=CLEAN_MESSAGE
    )
    remote = world.remote()

    assert_passed(world=world, guarded=guarded, args=(PUSH, remote.as_posix(), refspec(branch=CLEAN_BRANCH)))

    assert_contrast_refused(world=world, guarded=guarded, remote=remote, location=remote.as_posix())


def test_a_clean_merge_of_an_upstream_branch_passes(world: World) -> None:
    """#176 AC-2, DL-003, DL-004: with ``.claude`` excluded whole, another clone adds ``.claude/settings.json`` to the
    upstream's ``main``, which the checkout fetches as ``origin/main``; the checkout commits ``src/app.py`` on ``main``
    and merges ``origin/main`` with no conflict. The push of ``main`` to ``origin`` exits 0, the chained pre-push gets
    the bytes git writes, and the full checks run. The contrast: a new branch adding ``scripts/leaked.py`` is
    refused."""
    guarded = guard_world(world=world, entries=(CLAUDE_ENTRY,))
    checkout = guarded.checkout
    remote = world.remote()
    world.git_ok(cwd=checkout, args=(*REMOTE_ADD, remote.as_posix()))
    world.git_ok(cwd=checkout, args=(PUSH, QUIET_FLAG, REMOTE_NAME, refspec(branch=TRUNK)))
    upstream = world.base / UPSTREAM_DIR_NAME
    world.git_ok(cwd=world.base, args=(*CLONE_QUIET, remote.as_posix(), upstream.as_posix()))
    world.branch_commit(cwd=upstream, branch=TRUNK, added={SETTINGS_PATH: CLEAN_BYTES}, message=UPSTREAM_MESSAGE)
    world.git_ok(cwd=upstream, args=(PUSH, QUIET_FLAG, REMOTE_NAME, refspec(branch=TRUNK)))
    world.git_ok(cwd=checkout, args=FETCH_ORIGIN)
    world.branch_commit(cwd=checkout, branch=TRUNK, added={APP_PATH: CLEAN_BYTES}, message=CLEAN_MESSAGE)
    world.git_ok(cwd=checkout, args=(*MERGE_NO_EDIT, UPSTREAM_BRANCH))
    merge = world.object_name(cwd=checkout)
    world.git_ok(cwd=checkout, args=(*VERIFY_QUIET, f"{merge}{SECOND_PARENT}"))

    assert_passed(world=world, guarded=guarded, args=(PUSH, REMOTE_NAME, refspec(branch=TRUNK)))

    assert_contrast_refused(world=world, guarded=guarded, remote=remote, location=REMOTE_NAME)


@pytest.mark.parametrize(
    argnames="holder",
    argvalues=(
        pytest.param(HELD_BY_TRACKING_REF, id="held-by-a-remote-tracking-ref"),
        pytest.param(HELD_BY_REMOTE_OID, id="held-by-the-remote-oid"),
    ),
)
def test_a_path_the_upstream_holds_under_an_excluded_directory_passes(holder: str, world: World) -> None:
    """#176 AC-2, DL-008, change.md Terms (held): with ``.claude`` excluded whole, the upstream holds the target's own
    ``.claude/settings.json`` (pushed with hooks off), and a new commit changes it. Held by a remote-tracking ref: the
    push goes to ``origin``'s new branch ``feature``, its remote oid zero. Held by the remote oid: the push goes to the
    remote's ``main`` by its location, the clone holding no remote-tracking ref. Either push exits 0, the chained
    pre-push gets the bytes git writes, and the full checks run. The contrast: a new branch adding
    ``.claude/new.json``, which nothing holds, is refused."""
    guarded = guard_world(world=world, entries=(CLAUDE_ENTRY,))
    checkout = guarded.checkout
    remote = world.remote()
    tracked = holder == HELD_BY_TRACKING_REF
    if tracked:
        world.git_ok(cwd=checkout, args=(*REMOTE_ADD, remote.as_posix()))
    location = REMOTE_NAME if tracked else remote.as_posix()
    world.branch_commit(cwd=checkout, branch=TRUNK, added={SETTINGS_PATH: CLEAN_BYTES}, message=UPSTREAM_MESSAGE)
    world.git_ok(cwd=checkout, args=(PUSH, QUIET_FLAG, location, refspec(branch=TRUNK)))
    world.branch_commit(cwd=checkout, branch=TRUNK, added={SETTINGS_PATH: CHANGED_BYTES}, message=CLEAN_MESSAGE)
    tracking = world.git_ok(cwd=checkout, args=(*FOR_EACH_REF, REMOTES_PREFIX))
    assert (TRACKING_REF in tracking) == tracked, f"the clone's remote-tracking refs are {tracking!r} ({holder})"
    target = FEATURE_BRANCH if tracked else TRUNK

    assert_passed(world=world, guarded=guarded, args=(PUSH, location, refspec(branch=TRUNK, target=target)))

    assert_contrast_refused(world=world, guarded=guarded, remote=remote, location=location, path=NEW_SETTINGS_PATH)


@pytest.mark.parametrize(
    argnames="holder",
    argvalues=(
        pytest.param(HELD_BY_TRACKING_REF, id="reached-by-a-remote-tracking-ref"),
        pytest.param(HELD_BY_REMOTE_OID, id="reached-by-the-remote-oid"),
    ),
)
def test_a_framework_path_only_the_remotes_own_history_carries_passes(holder: str, world: World) -> None:
    """#176 AC-2, change.md Terms (new commit), DL-003 (verify-iteration-01 V2): with ``.claude`` excluded whole, the
    remote's ``main``, pushed with hooks off, holds a commit that adds ``.claude/gone.json`` and a later one that
    deletes it, so no tree the guard asks holds the path; a new commit on ``main`` adds ``src/app.py``. Reached by a
    remote-tracking ref: the push goes to ``origin``'s new branch ``feature``, its remote oid zero, so only the
    remote-tracking ref reaches the remote's commits. Reached by the remote oid: the push goes to the remote's ``main``
    by its location, the clone holding no remote-tracking ref, so only the remote oid reaches them. Either push exits
    0, the chained pre-push gets the bytes git writes, and the full checks run. The contrast: a new branch adding
    ``scripts/leaked.py`` is refused."""
    guarded = guard_world(world=world, entries=(CLAUDE_ENTRY,))
    checkout = guarded.checkout
    remote = world.remote()
    tracked = holder == HELD_BY_TRACKING_REF
    if tracked:
        world.git_ok(cwd=checkout, args=(*REMOTE_ADD, remote.as_posix()))
    location = REMOTE_NAME if tracked else remote.as_posix()
    world.branch_commit(cwd=checkout, branch=TRUNK, added={GONE_PATH: CLEAN_BYTES}, message=UPSTREAM_MESSAGE)
    world.branch_commit(cwd=checkout, branch=TRUNK, removed=(GONE_PATH,), message=REMOVE_MESSAGE)
    world.git_ok(cwd=checkout, args=(PUSH, QUIET_FLAG, location, refspec(branch=TRUNK)))
    world.branch_commit(cwd=checkout, branch=TRUNK, added={APP_PATH: CLEAN_BYTES}, message=CLEAN_MESSAGE)
    tracking = world.git_ok(cwd=checkout, args=(*FOR_EACH_REF, REMOTES_PREFIX))
    assert (TRACKING_REF in tracking) == tracked, f"the clone's remote-tracking refs are {tracking!r} ({holder})"
    target = FEATURE_BRANCH if tracked else TRUNK

    assert_passed(world=world, guarded=guarded, args=(PUSH, location, refspec(branch=TRUNK, target=target)))

    assert_contrast_refused(world=world, guarded=guarded, remote=remote, location=location)


def test_a_merge_of_an_upstream_commit_whose_path_the_upstream_deleted_since_passes(world: World) -> None:
    """#176 AC-2, change.md Terms (changed paths: a merge, the paths that differ from every parent), DL-004
    (verify-iteration-01 V3): with ``.claude`` excluded whole, another clone pushes to the upstream's ``main`` a commit
    that adds ``.claude/gone.json`` and a later one that deletes it, and the checkout fetches them. The new branch
    ``clean`` commits ``src/app.py`` on the checkout's first commit and merges the upstream commit that added the
    path, so the merge holds ``.claude/gone.json`` as that parent does and no remote-tracking ref holds it. The push of
    ``clean`` to ``origin``'s new branch ``feature`` exits 0, the chained pre-push gets the bytes git writes, and the
    full checks run. The contrast: a new branch adding ``scripts/leaked.py`` is refused."""
    guarded = guard_world(world=world, entries=(CLAUDE_ENTRY,))
    checkout = guarded.checkout
    remote = world.remote()
    world.git_ok(cwd=checkout, args=(*REMOTE_ADD, remote.as_posix()))
    world.git_ok(cwd=checkout, args=(PUSH, QUIET_FLAG, REMOTE_NAME, refspec(branch=TRUNK)))
    upstream = world.base / UPSTREAM_DIR_NAME
    world.git_ok(cwd=world.base, args=(*CLONE_QUIET, remote.as_posix(), upstream.as_posix()))
    added = world.branch_commit(cwd=upstream, branch=TRUNK, added={GONE_PATH: CLEAN_BYTES}, message=UPSTREAM_MESSAGE)
    world.branch_commit(cwd=upstream, branch=TRUNK, removed=(GONE_PATH,), message=REMOVE_MESSAGE)
    world.git_ok(cwd=upstream, args=(PUSH, QUIET_FLAG, REMOTE_NAME, refspec(branch=TRUNK)))
    world.git_ok(cwd=checkout, args=FETCH_ORIGIN)
    world.branch_commit(
        cwd=checkout, branch=CLEAN_BRANCH, start=guarded.base, added={APP_PATH: CLEAN_BYTES}, message=CLEAN_MESSAGE
    )
    world.git_ok(cwd=checkout, args=(*MERGE_NO_EDIT, added))
    merge = world.object_name(cwd=checkout)
    world.git_ok(cwd=checkout, args=(*VERIFY_QUIET, f"{merge}{SECOND_PARENT}"))
    world.git_ok(cwd=checkout, args=(*CAT_FILE_EXISTS, f"{merge}:{GONE_PATH}"))
    held = world.run_git(cwd=checkout, args=(*CAT_FILE_EXISTS, f"{TRACKING_REF}:{GONE_PATH}"))
    assert held.returncode != EXIT_OK, f"{TRACKING_REF} holds {GONE_PATH}, which this row needs it to lack"

    assert_passed(
        world=world, guarded=guarded, args=(PUSH, REMOTE_NAME, refspec(branch=CLEAN_BRANCH, target=FEATURE_BRANCH))
    )

    assert_contrast_refused(world=world, guarded=guarded, remote=remote, location=REMOTE_NAME)


def test_a_mixed_case_path_where_core_ignorecase_is_false_passes(world: World) -> None:
    """#176 AC-2, DL-004: with ``core.ignorecase`` false, a new branch whose commit stages ``Scripts/Leaked.py``
    (``--cacheinfo`` alone) is pushed: ``scripts`` is a framework path and ``Scripts`` is not, so the push exits 0,
    the chained pre-push gets the bytes git writes, and the full checks run. The contrast: the same path in the case of
    the exclude line, ``scripts/leaked.py``, is refused."""
    guarded = guard_world(world=world)
    world.git_ok(cwd=guarded.checkout, args=(*SET_IGNORECASE, GIT_FALSE))
    world.branch_commit(
        cwd=guarded.checkout,
        branch=CLEAN_BRANCH,
        start=guarded.base,
        cached={MIXED_CASE_PATH: CLEAN_BYTES},
        message=CLEAN_MESSAGE,
    )
    remote = world.remote()

    assert_passed(world=world, guarded=guarded, args=(PUSH, remote.as_posix(), refspec(branch=CLEAN_BRANCH)))

    assert_contrast_refused(world=world, guarded=guarded, remote=remote, location=remote.as_posix(), path=LEAKED_PATH)


def test_paths_hidden_only_by_a_glob_a_negation_or_an_unanchored_line_pass(world: World) -> None:
    """#176 AC-2, change.md Terms (framework path): exclude lines with a ``*``, a ``?``, a bracket, a leading ``!`` and
    no anchor name no framework path, so a new branch whose commit adds a path each of them hides or names is pushed:
    it exits 0, the chained pre-push gets the bytes git writes, and the full checks run. The contrast:
    ``scripts/leaked.py``, below the anchored ``/scripts/``, is refused."""
    guarded = guard_world(world=world, entries=GLOB_ENTRIES)
    added = {relative: CLEAN_BYTES for relative in GLOB_PATHS}
    world.branch_commit(
        cwd=guarded.checkout, branch=CLEAN_BRANCH, start=guarded.base, added=added, message=CLEAN_MESSAGE
    )
    remote = world.remote()

    assert_passed(world=world, guarded=guarded, args=(PUSH, remote.as_posix(), refspec(branch=CLEAN_BRANCH)))

    assert_contrast_refused(world=world, guarded=guarded, remote=remote, location=remote.as_posix())


# --- #176 AC-4: a deleted ref and a new ref, both oid lengths -------------------------------------------------------

NEW_REF_DELETE = "a delete-only push"
NEW_REF_CLEAN = "a new branch without a framework path"
NEW_REF_LEAK = "a new branch with a framework path"
NEW_REF_CASES = (
    (NEW_REF_DELETE, "a-delete-only-push-passes"),
    (NEW_REF_CLEAN, "a-new-branch-without-a-framework-path-passes"),
    (NEW_REF_LEAK, "a-new-branch-with-a-framework-path-is-refused"),
)
NEW_REF_ROWS = tuple(
    pytest.param(object_format, case, id=f"{label}-{object_format}")
    for object_format in OBJECT_FORMATS
    for case, label in NEW_REF_CASES
)


@pytest.mark.parametrize(argnames=("object_format", "case"), argvalues=NEW_REF_ROWS)
def test_a_deleted_ref_is_not_judged_and_a_new_ref_is_judged_by_its_new_commits(
    object_format: str, case: str, world: World
) -> None:
    """#176 AC-4, in a clone and a remote of ``sha1`` and of ``sha256`` objects (40- and 64-digit names). A push that
    only deletes a remote branch (its local oid zero) exits 0, the chained pre-push gets the bytes git writes, whose
    object names have the clone's length and hold its zero name, the full checks run, and the branch is gone. A new
    branch (its remote oid zero) without a framework path passes the same way. A new branch whose commit adds
    ``scripts/leaked.py`` is refused, naming the path, the commit's full name and the local ref, and nothing starts.
    Each passing case then pushes the contrast, which is refused."""
    guarded = guard_world(world=world, object_format=object_format)
    length = OBJECT_NAME_LENGTHS[object_format]
    assert len(guarded.base) == length, f"a {object_format} clone names its commit {guarded.base}"
    remote = world.remote(object_format=object_format)
    location = remote.as_posix()
    if case == NEW_REF_LEAK:
        leak = world.branch_commit(
            cwd=guarded.checkout,
            branch=LEAK_BRANCH,
            start=guarded.base,
            added={LEAKED_PATH: LEAK_BYTES},
            message=LEAK_MESSAGE,
        )
        pushed = guarded_push(world=world, guarded=guarded, args=(PUSH, location, refspec(branch=LEAK_BRANCH)))
        shown = outcome(completed=pushed)
        assert_refused(completed=pushed, carries=((heads(branch=LEAK_BRANCH), LEAKED_PATH, leak),), shown=shown)
        assert_nothing_started(world=world, guarded=guarded, remote=remote, before="", shown=shown)
        return
    if case == NEW_REF_DELETE:
        world.git_ok(cwd=guarded.checkout, args=(PUSH, QUIET_FLAG, location, refspec(branch=TRUNK, target=GONE_BRANCH)))
        args: Tuple[str, ...] = (PUSH, location, f"{REFSPEC_SEPARATOR}{heads(branch=GONE_BRANCH)}")
    else:
        world.branch_commit(
            cwd=guarded.checkout,
            branch=CLEAN_BRANCH,
            start=guarded.base,
            added={APP_PATH: CLEAN_BYTES},
            message=CLEAN_MESSAGE,
        )
        args = (PUSH, location, refspec(branch=CLEAN_BRANCH))

    written = assert_passed(world=world, guarded=guarded, args=args)

    names = written.decode(encoding=ASCII).split()[1::2]
    zero = ZERO_DIGIT * length
    assert zero in names and all(len(name) == length for name in names), f"git wrote {written!r}"
    refs = world.remote_refs(remote=remote)
    assert (heads(branch=GONE_BRANCH) in refs) is False, f"the remote holds {refs!r} after the push"
    assert_contrast_refused(world=world, guarded=guarded, remote=remote, location=location)


# --- #176 AC-5: what the guard cannot read refuses the push ---------------------------------------------------------


@pytest.mark.parametrize(
    argnames="case",
    argvalues=(
        pytest.param(EXCLUDE_MISSING, id="a-missing-exclude-file"),
        pytest.param(EXCLUDE_UNREADABLE, id="an-exclude-file-that-cannot-be-read"),
        pytest.param(EXCLUDE_ENTRYLESS, id="an-exclude-file-that-names-no-framework-path"),
    ),
)
def test_an_exclude_file_that_gives_no_framework_path_refuses_the_push(case: str, world: World) -> None:
    """#176 AC-5 (verify-iteration-01 V4): with ``<common>/info/exclude`` missing, a directory in its place, or holding
    only lines that name no framework path (``ENTRYLESS_EXCLUDE``), the push of the checkout's one commit exits 1 with a
    ``BLOCKED`` line of standard error saying the framework paths cannot be read, naming the exclude file and, after
    it, the case's why (``EXCLUDE_WHY``); neither the chained pre-push nor a full check starts, and the remote holds no
    ref."""
    guarded = guard_world(world=world)
    path = guarded.common / EXCLUDE_RELATIVE
    path.unlink()
    if case == EXCLUDE_UNREADABLE:
        path.mkdir()
    elif case == EXCLUDE_ENTRYLESS:
        write_file(path=path, data=ENTRYLESS_EXCLUDE)
    remote = world.remote()

    pushed = guarded_push(world=world, guarded=guarded, args=(PUSH, remote.as_posix(), PUSH_REFSPEC))

    shown = outcome(completed=pushed)
    assert pushed.returncode == EXIT_FAILED, f"with {case} the push did not exit 1: {shown}"
    parts = (TEXT_PATHS_UNREADABLE, f"{EXCLUDE_SHOWN} {EXCLUDE_WHY[case]}")
    read = pushed.stderr.replace(WINDOWS_SEPARATOR, POSIX_SEPARATOR)
    assert has_blocked_line(text=read, parts=parts), f"no BLOCKED line of standard error holds {parts}: {shown}"
    assert_nothing_started(world=world, guarded=guarded, remote=remote, before="", shown=shown)


@pytest.mark.parametrize(argnames="shape", argvalues=MALFORMED_LINES)
def test_a_pushed_line_that_does_not_match_its_grammar_refuses_the_push(shape: str, world: World) -> None:
    """#176 AC-5, change.md Terms (pushed line): started directly with one line whose last three space-separated fields
    are not a local oid of 40 or 64 lowercase hexadecimal digits, a remote ref and such a remote oid (one field, three
    fields, an upper-case name, a name one digit short, a name that is not hexadecimal), the pre-push exits 1 with a
    ``BLOCKED`` line of standard error about the pushed line that names its local ref; neither the chained pre-push nor
    a full check starts."""
    guarded = guard_world(world=world)
    base = guarded.base
    assert base.upper() != base, f"the commit {base} holds no letter, so it has no upper-case form"
    remote = world.remote()
    line = shape.format(
        ref=MALFORMED_REF,
        local=base,
        upper=base.upper(),
        short=base[:-1],
        zero=ZERO_DIGIT * len(base),
        not_hex=NOT_HEX_DIGIT * len(base),
    )

    run = world.run_fed(
        hook=guarded.framework / PRE_PUSH_HOOK,
        cwd=guarded.checkout,
        arguments=(REMOTE_NAME, remote.as_posix()),
        data=line.encode(encoding=ASCII),
    )

    shown = run.described()
    assert run.returncode == EXIT_FAILED, f"the pre-push did not exit 1 for {line!r}: {shown}"
    parts = (TEXT_PUSHED_LINE, MALFORMED_REF)
    assert has_blocked_line(text=run.stderr, parts=parts), f"no BLOCKED line of standard error holds {parts}: {shown}"
    assert_nothing_started(world=world, guarded=guarded, remote=remote, before="", shown=shown)


def test_a_local_oid_the_clone_lacks_refuses_the_push(world: World) -> None:
    """#176 AC-5: started directly with a pushed line whose local oid, forty ``1`` digits, names no object of the clone,
    a failed query of the guard, the pre-push exits 1 with a ``BLOCKED`` line of standard error that names the failed
    query; neither the chained pre-push nor a full check starts."""
    guarded = guard_world(world=world)
    lacked = world.run_git(cwd=guarded.checkout, args=(*CAT_FILE_EXISTS, LOCAL_OBJECT))
    assert lacked.returncode != EXIT_OK, f"the clone holds {LOCAL_OBJECT}, which this row needs it to lack"
    remote = world.remote()
    data = pushed_line(
        local_ref=heads(branch=TRUNK), local=LOCAL_OBJECT, remote_ref=heads(branch=TRUNK), remote=REMOTE_OBJECT
    )

    run = world.run_fed(
        hook=guarded.framework / PRE_PUSH_HOOK,
        cwd=guarded.checkout,
        arguments=(REMOTE_NAME, remote.as_posix()),
        data=data,
    )

    shown = run.described()
    assert run.returncode == EXIT_FAILED, f"the pre-push did not exit 1 for {data!r}: {shown}"
    parts = (TEXT_QUERY,)
    assert has_blocked_line(text=run.stderr, parts=parts), f"no BLOCKED line of standard error holds {parts}: {shown}"
    assert_nothing_started(world=world, guarded=guarded, remote=remote, before="", shown=shown)


# --- #176 UB-3, #179 V-A1 for a push (review iteration-01 C8) -------------------------------------------------------


def test_a_guarded_no_commit_push_never_starts_a_git_from_the_work_trees_top(world: World) -> None:
    """#176 UB-3, #179 V-A1 (review/security/verify-01.md) for a push (review iteration-01 C8): with stand-ins
    ``git.exe`` and ``git`` at the work tree's top, each appending to a marker file and exiting 1, and the children
    started without ``NoDefaultCurrentDirectoryInExePath``, a guarded no-commit push of a branch adding ``src/app.py``
    exits 0 and runs the full checks, a guarded push of a branch adding ``scripts/leaked.py`` is refused naming it, and
    no stand-in ran. The row chains no stub, whose own ``git`` call would start the stand-in. Started directly, the
    stand-in for this platform's name appends to the marker and exits 1. Outside Windows ``subprocess`` looks the bare
    name up over ``PATH`` only, so the row holds there by construction."""
    checkout = world.no_commit_checkout()
    common = checkout / GIT_DIR_NAME
    framework = world.framework_hooks(common=common)
    base = world.object_name(cwd=checkout)
    world.branch_commit(
        cwd=checkout, branch=CLEAN_BRANCH, start=base, added={APP_PATH: CLEAN_BYTES}, message=CLEAN_MESSAGE
    )
    leak = world.branch_commit(
        cwd=checkout, branch=LEAK_BRANCH, start=base, added={LEAKED_PATH: LEAK_BYTES}, message=LEAK_MESSAGE
    )
    remote = world.remote()
    marker = world.base / GIT_STAND_IN_MARKER_NAME
    for name in GIT_STAND_IN_NAMES:
        stubs().write_marker_program(
            venv=world.recording, path=checkout / name, marker=marker, status=GIT_STAND_IN_STATUS
        )
    world.omitted.append(NO_DEFAULT_CURRENT_DIRECTORY_VARIABLE)
    kept = [name for name in world.environment() if name.upper() == NO_DEFAULT_CURRENT_DIRECTORY_VARIABLE.upper()]
    assert not kept, f"the children's mapping keeps {kept}"

    passed = world.run_git(cwd=checkout, args=(PUSH, remote.as_posix(), refspec(branch=CLEAN_BRANCH)), hooks=framework)
    recorded = world.recorded()
    refused = world.run_git(cwd=checkout, args=(PUSH, remote.as_posix(), refspec(branch=LEAK_BRANCH)), hooks=framework)

    shown = f"{outcome(completed=passed)}\n{outcome(completed=refused)}"
    ran = marker.read_bytes().decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS) if marker.is_file() else ""
    assert ran == "", f"a git stand-in at the work tree's top ran ({ran!r} in {marker}); {shown}"
    assert passed.returncode == EXIT_OK, f"the push of {CLEAN_BRANCH} failed: {shown}"
    expected = full_checks(root=checkout, top=checkout)
    assert recorded == expected, f"the push of {CLEAN_BRANCH} recorded {recorded}, not {expected}: {shown}"
    assert_refused(completed=refused, carries=((heads(branch=LEAK_BRANCH), LEAKED_PATH, leak),), shown=shown)
    assert world.recorded() == expected, f"the refused push started a full check: {world.recorded()}; {shown}"
    stand_in = checkout / (GIT_STAND_IN_NAMES[0] if ON_WINDOWS else GIT_STAND_IN_NAMES[1])
    control = run_bounded(argv=(str(stand_in),), cwd=world.base, environment=world.environment())
    control_shown = outcome(completed=control)
    assert control.returncode == GIT_STAND_IN_STATUS, f"the stand-in {stand_in} does not exit 1: {control_shown}"
    assert marker.is_file(), f"the stand-in {stand_in} wrote no {marker}: {control_shown}"
