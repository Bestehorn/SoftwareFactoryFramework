"""Tests for gate_git_hooks.py, the session-start gate that repairs a clone's ``core.hooksPath`` (issue #209, design
C4): the clauses of design § Correctness Properties for AC-2.1 to AC-2.3, AC-3.4 to AC-3.6, UB-8 and UB-11 that the
gate carries, and those of issue #179's design (C5) for AC-5.4 and UB-8, which cover a no-commit install.

The gate runs ``<framework root>/scripts/setup_hooks.py --session-start`` as a child, maps its exit status, and adds a
line when the hook interpreter is not usable. Every row that runs it builds a temp project holding, as
``scripts/setup_hooks.py``, a copy of the setup step: the first file that exists of this repository's product file
(``HOOKS_DIR.parent / "payload" / "scripts"``) and, with this suite installed as ``.claude/hooks/tests/``, the project's
installed copy (``HOOKS_DIR.parents[1] / "scripts"``), as ``test_delivery_gates.py`` ``ACCESSOR_SOURCES`` picks its
source. The rows of the gate's own failure line (design C4 steps 2 and 6) are the exceptions: a framework root without
the setup step, a setup copy written by the row that exits 2, and a child run that raises, through a stand-in for the
gate's own ``subprocess`` reference. The no-commit rows (issue #179) also put ``pre-commit`` and ``pre-push`` in
``<common>/framework-hooks/``, copied from the first directory of ``HOOK_PROGRAM_SOURCES`` that holds both: this
repository's ``templates/githooks`` and, installed, the project's tracked ``.githooks``. The suite reads nothing else
under ``templates/``. Every project a row makes (``World.project``, and so ``no_commit_project``) first records, in its
local ``framework.gitHookCommand``, the command ``host_command()`` names: the first working candidate the setup step's
``select_command`` finds on this process's PATH, which the setup child inherits (issue #229 design § Testing Strategy).
So the session start's command part is silent (AC-3.4), and a row's exact output is its hooks-path part's alone.

Loading: the gate, and ``session_start`` from the project's copy, are loaded by path, each only after an assertion that
the file exists, afresh under a name of their own that ``sys.modules`` holds until the row ends; each name is read only
after an ``assert hasattr`` naming it. ``host_command()`` and the probe-bound row load the setup step of
``setup_source()`` the same way, and one assertion names every one of ``select_command``, ``PROBE_TIMEOUT_SECONDS`` and
``HOOK_COMMANDS`` it lacks before any is read; ``host_command()`` holds its load in ``sys.modules`` only while it asks,
and runs inside a row, never at import. So before the implementation lands every row fails on an assertion, never at
collection. The gate's module-level ``which`` (design C4: ``shutil.which``, handed to ``hooklib.hook_interpreter`` and
never called by the gate) is replaced by a recording fake in every row that runs the gate, so no row depends on the PATH
of the machine running the suite.

Isolation (design § Testing Strategy, as ``src/payload/test/test_setup_hooks.py`` sets it): every row removes each
``GIT_`` variable from this process's environment, points ``GIT_CONFIG_SYSTEM`` and ``GIT_CONFIG_GLOBAL`` at files of
its own under ``tmp_path`` (empty unless the row sets a foreign value), sets ``GIT_CEILING_DIRECTORIES`` to
``tmp_path.parent`` and ``HOME`` to a directory under ``tmp_path``, all through ``pytest.MonkeyPatch``; the gate's git
call and its child inherit that environment, as they inherit the dispatcher's. The fixtures' own commits carry
``-c core.hooksPath=<empty dir>``. "Listing" is ``git config -z --show-scope --get-all core.hooksPath``, parsed as
``scope NUL value NUL`` entries.

Run: ``python scripts/run_tests.py src/hooks/tests/test_gate_git_hooks.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, FrozenSet, List, NoReturn, Optional, Sequence, Tuple

import pytest

import hooklib as lib
import hooks

HOOKS_DIR = Path(__file__).resolve().parent.parent
WINDOWS_OS_NAME = "nt"
ON_WINDOWS = os.name == WINDOWS_OS_NAME
#: `hooklib.hook_interpreter` asks `which` for `<name>.exe` on Windows and for the bare name elsewhere.
WINDOWS_EXECUTABLE_SUFFIX = ".exe"
LOADED_NAME_PREFIX = "_test_gate_git_hooks_"
_LOAD_COUNT = itertools.count()

# --- The gate (design C4) -------------------------------------------------------------------------------------------
GATE_FILENAME = "gate_git_hooks.py"
GATE_PATH = HOOKS_DIR / GATE_FILENAME
MISSING_GATE = (
    f"{GATE_PATH} is not a file: the session-start gate gate_git_hooks.py is not written yet (issue #209, design C4)"
)
NAME_HOOK = "HOOK"
NAME_EVENT = "EVENT"
NAME_ORDER = "ORDER"
NAME_INTERPRETER = "GIT_HOOK_INTERPRETER"
NAME_TIMEOUT = "SETUP_TIMEOUT_SECONDS"
NAME_WHICH = "which"
NAME_RUN = "run"
GATE_NAMES = (NAME_HOOK, NAME_EVENT, NAME_ORDER, NAME_INTERPRETER, NAME_TIMEOUT, NAME_WHICH, NAME_RUN)
GATE_HOOK = "git-hooks-path"
SESSION_START_EVENT = "session-start"
GATE_ORDER = 40

# --- The setup step the project holds (design C2) -------------------------------------------------------------------
SETUP_FILENAME = "setup_hooks.py"
SETUP_SOURCES = (
    HOOKS_DIR.parent / "payload" / "scripts" / SETUP_FILENAME,
    HOOKS_DIR.parents[1] / "scripts" / SETUP_FILENAME,
)
INSTALLED_DIR_NAME = "scripts"
NAME_SESSION_START = "session_start"
NAME_LOCAL_GIT = "LocalGit"
#: Design C2 `session_start` step 1: not the top level of a work tree.
EXIT_NOT_JUDGED = 3

# --- The hook command (issue #229, design C2 and § Testing Strategy) ------------------------------------------------
#: The record: the local key holding the command the git hooks start with.
COMMAND_RECORD_KEY = "framework.gitHookCommand"
NAME_SELECT_COMMAND = "select_command"
NAME_PROBE_TIMEOUT = "PROBE_TIMEOUT_SECONDS"
NAME_HOOK_COMMANDS = "HOOK_COMMANDS"
NAME_SETUP_ERROR = "SetupHooksError"
#: The selection's names this module reads, asserted together before any is read.
SELECTION_NAMES = (NAME_SELECT_COMMAND, NAME_PROBE_TIMEOUT, NAME_HOOK_COMMANDS)
#: `select_command` answers with the working candidate: its name, or a `Probe` holding it as `name`.
FIELD_PROBE_NAME = "name"
PATH_VARIABLE = "PATH"

# --- The session-start payload and context --------------------------------------------------------------------------
PROJECT_DIR_VARIABLE = "CLAUDE_PROJECT_DIR"
SID = "feed2090-1111-2222-3333-444455556666"
FIELD_SESSION_ID = "session_id"
FIELD_CWD = "cwd"
FIELD_SOURCE = "source"
FIELD_EVENT_NAME = "hook_event_name"
SOURCE_STARTUP = "startup"
EVENT_NAME = "SessionStart"
ALLOWED_EXIT = 0
NO_OUTPUT = ""

# --- The hook interpreter (AC-3.4 to AC-3.6) ------------------------------------------------------------------------
REAL_PYTHON = "C:\\Python312\\python.exe" if ON_WINDOWS else "/usr/bin/python"
STORE_ALIAS = "C:\\Users\\someone\\AppData\\Local\\Microsoft\\WindowsApps\\python.exe"
NOT_FOUND = "not found"
STORE_ALIAS_RESOLUTION = "{path} (the Microsoft Store alias)"
#: Issue #179 design C5: "the git hooks", since the framework hooks of a no-commit install start with the same line.
INTERPRETER_LINE = (
    'GIT HOOKS CANNOT RUN: the git hooks start with "{name}", which resolves to {resolution}; every commit and '
    "push fails until a Python 3.9 or later answers to that name."
)

# --- Children -------------------------------------------------------------------------------------------------------
CHILD_TIMEOUT_SECONDS = 120
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: this module's fixtures and the setup step need it"
GIT_SUCCESS = 0
#: `git config --get-all`: "Returns error code 1 if key is not present" (git-scm git-config).
GIT_KEY_ABSENT = 1
#: The prefixes git puts before an error line; "naming git's error" is judged on the text after them.
GIT_MESSAGE_PREFIXES = ("error: ", "fatal: ")
COMMAND_FLAG = "-c"
TRUNK_BRANCH = "main"
GIT_INIT = ("init", "--quiet", "-b", TRUNK_BRANCH)
GIT_ADD_ALL = ("add", "--all")
GIT_COMMIT = ("commit", "--quiet", "-m", "the tracked hooks and the setup step")
WORKTREE_ADD = ("worktree", "add", "--quiet", "--detach")
REV_PARSE_TOP = ("rev-parse", "--show-toplevel")
REV_PARSE_COMMON = ("rev-parse", "--git-common-dir")
IDENTITY = (COMMAND_FLAG, "user.name=test", COMMAND_FLAG, "user.email=test@example.invalid")
NO_SIGNING = (COMMAND_FLAG, "commit.gpgsign=false")
CONFIG = "config"
HOOKS_PATH_KEY = "core.hooksPath"
FILE_OPTION = "--file"
ADD_OPTION = "--add"
LOCAL_OPTION = "--local"
WORKTREE_OPTION = "--worktree"
WORKTREE_CONFIG_KEY = "extensions.worktreeConfig"
TRUE_VALUE = "true"
LISTING_READ = (CONFIG, "-z", "--show-scope", "--get-all", HOOKS_PATH_KEY)
HOOKS_DIR_NAME = ".githooks"
#: The one write of design C2 `session_start` step 5.
LOCAL_WRITE = (CONFIG, LOCAL_OPTION, HOOKS_PATH_KEY, HOOKS_DIR_NAME)
ENTRY_SEPARATOR = b"\x00"
SCOPE_SYSTEM = "system"
SCOPE_GLOBAL = "global"
SCOPE_LOCAL = "local"
SCOPE_WORKTREE = "worktree"
LOCAL_ENTRY = (SCOPE_LOCAL, HOOKS_DIR_NAME)
GIT_DIRNAME = ".git"

# --- The isolation (design § Testing Strategy) ----------------------------------------------------------------------
GIT_VARIABLE_PREFIX = "GIT_"
CONFIG_SYSTEM_VARIABLE = "GIT_CONFIG_SYSTEM"
CONFIG_GLOBAL_VARIABLE = "GIT_CONFIG_GLOBAL"
CEILING_VARIABLE = "GIT_CEILING_DIRECTORIES"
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
HOOK_NAMES = ("pre-commit", "pre-push")
HOOK_BYTES = b"# a tracked hook of the fixture\n"
NOT_EXECUTABLE_MODE = 0o644
CONFIG_FILE_NAME = "config"
LOCK_FILE_NAME = "config.lock"

# --- The mode record (install_mode.py, design C2 `no_commit`) -------------------------------------------------------
RECORD_FILENAME = "framework-install-mode.json"
FIELD_MODE = "mode"
MODE_NO_COMMIT = "no-commit"
LINE_FEED = "\n"

# --- The framework hooks of a no-commit install (issue #179, design C4 and C5) --------------------------------------
FRAMEWORK_HOOKS_DIR_NAME = "framework-hooks"
TEMPLATES_DIR_NAME = "templates"
GITHOOKS_TEMPLATE_DIR_NAME = "githooks"
#: The hook program `<common>/framework-hooks/` holds: this repository's `templates/githooks`, else, with this suite
#: installed as `.claude/hooks/tests/`, the project's tracked `.githooks`, which hold copies of it.
HOOK_PROGRAM_SOURCES = (
    HOOKS_DIR.parents[1] / TEMPLATES_DIR_NAME / GITHOOKS_TEMPLATE_DIR_NAME,
    HOOKS_DIR.parents[1] / HOOKS_DIR_NAME,
)

# --- Values ---------------------------------------------------------------------------------------------------------
SYSTEM_VALUE = "system-hooks"
GLOBAL_VALUE = "global-hooks"
#: A worktree-scope value that does not hold the word `worktree`, so naming the scope is judged apart from the value.
WORKTREE_VALUE = "per-checkout-hooks"

# --- The lines (design C2, the `--session-start` row of the table of forms) -----------------------------------------
SESSION_REPAIRED = "GIT HOOKS: set the local core.hooksPath to .githooks"
#: Issue #179 design C5, the `--session-start` no-commit table: the repaired line names the framework hook directory.
SESSION_REPAIRED_TO = "GIT HOOKS: set the local core.hooksPath to {directory}"
SESSION_NO_VALUE = "; no value was set"
REPLACING = "{line}, replacing the {scope} value {value}"
SESSION_FAILED = "GIT HOOKS NOT ENABLED: "
RUN_PREFIX = ". Run: "
SETUP_COMMAND_IN_TOP = "python scripts/setup_hooks.py"
SESSION_RUN_IN_TOP = f"{RUN_PREFIX}{SETUP_COMMAND_IN_TOP}"
ERROR_STILL = "core.hooksPath is still {value} from the {scope} scope"
ERROR_NO_HOOKS = "{path} is not a directory"

# --- The gate's own failure line (design C4 steps 2 and 6, in the form of the lines above) --------------------------
#: The setup command for a setup step that is not `<project>/scripts/setup_hooks.py`: `python <its path>`, the path in
#: double quotes where it holds whitespace, as `setup_hooks.setup_command` names it.
SETUP_COMMAND_ELSEWHERE = "python {path}"
QUOTED = '"{text}"'
WHITESPACE = (" ", "\t")
SESSION_START_OPTION = "--session-start"
REASON_MISSING = "{path} is not a file"
REASON_EXITED = "{program} {option} exited {status}"
REASON_NOT_STARTED = "{program} {option} could not start ({kind}: {error})"
REASON_TIMED_OUT = "{program} {option} did not finish within {seconds} seconds"
#: The tail of a reason: the child's standard error folded to one line.
REASON_SAID = ": {said}"
#: A status `--session-start` never gives (design C2: 0, 1 or 3); argparse's status for a usage error.
EXIT_USAGE = 2
#: A setup copy that writes `stdout` and `stderr` and exits with `status`.
FAKE_SETUP = "import sys\nsys.stdout.write({stdout!r})\nsys.stderr.write({stderr!r})\nsys.exit({status})\n"
CHILD_STDOUT = "GIT HOOKS: a line the gate hands on only for the statuses 0 and 1\n"
CHILD_STDERR = "usage: setup_hooks.py [--session-start]\n  setup_hooks.py: error:\tunrecognized arguments\n"
#: What a timed-out `subprocess.run` holds as the child's standard error: bytes, whatever the text setting.
TIMEOUT_STDERR = b"the setup step was still\r\n  reading the listing\n"
NOT_STARTED_MESSAGE = "the interpreter could not be started"
OS_ERROR_KIND = "OSError"
#: The module the gate runs its child through, replaced in the rows whose child raises.
NAME_SUBPROCESS = "subprocess"
KEYWORD_TIMEOUT = "timeout"
CASE_TIMED_OUT = "timed-out"
CASE_NOT_STARTED = "could-not-start"

# --- A framework root beside the project (issue #182, design D1) ----------------------------------------------------
#: The root record in the project's git common directory, and its one member: `json.dumps({"root": <path>})`.
ROOT_RECORD_NAME = "framework-root.json"
ROOT_MEMBER = "root"
ROOT_BESIDE_NAME = "framework-root"
ROOT_SPACED_NAME = "framework root"

# --- `hooks.py selftest` (UB-11) ------------------------------------------------------------------------------------
SELFTEST_FAIL_MARK = "  FAIL  "
SELFTEST_TEMP_DIR_NAME = "selftest-temp"
TEMPDIR_ATTRIBUTE = "tempdir"
INSTALLED_PROJECT_ATTRIBUTE = "installed_project_dir"


def replacing(*, line: str, scope: str, value: str) -> str:
    return REPLACING.format(line=line, scope=scope, value=value)


def lookup(*, name: str) -> str:
    """The name `hooklib.hook_interpreter` asks `which` for on this platform."""
    return f"{name}{WINDOWS_EXECUTABLE_SUFFIX}" if ON_WINDOWS else name


def interpreter_line(*, name: str, resolution: str) -> str:
    """Design C4's message for a hook interpreter that is not usable."""
    return INTERPRETER_LINE.format(name=name, resolution=resolution)


def failure_line(*, reason: str, command: str) -> str:
    """The `--session-start` failure line (design C2), the form of the gate's own failure line (design C4)."""
    return f"{SESSION_FAILED}{reason}{RUN_PREFIX}{command}"


def command_elsewhere(*, script: Path) -> str:
    """The setup command naming `script` by its path, in double quotes where the path holds whitespace."""
    text = str(script)
    shown = QUOTED.format(text=text) if any(space in text for space in WHITESPACE) else text
    return SETUP_COMMAND_ELSEWHERE.format(path=shown)


# --- Text and files -------------------------------------------------------------------------------------------------


def as_text(*, data: object) -> str:
    if isinstance(data, bytes):
        return data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    return str(data)


def described(*, completed: subprocess.CompletedProcess[Any]) -> str:
    stdout = as_text(data=completed.stdout)
    stderr = as_text(data=completed.stderr)
    return f"{completed.args}: exit {completed.returncode}\n--- stdout\n{stdout}\n--- stderr\n{stderr}"


def described_decision(*, decision: lib.Decision) -> str:
    return f"exit {decision.exit_code}\n--- stdout\n{decision.stdout}\n--- stderr\n{decision.stderr}"


def folded(*, text: str) -> str:
    """`text` with its whitespace folded to single spaces."""
    return " ".join(text.split())


def said(*, text: str) -> str:
    """The tail a failure reason gets for a child's standard error `text`: `: ` and the text folded to one line."""
    return REASON_SAID.format(said=folded(text=text))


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


def no_commit_record() -> bytes:
    """`install_mode`'s record of a no-commit install: one JSON object holding `mode`, and a line feed."""
    return f"{json.dumps(obj={FIELD_MODE: MODE_NO_COMMIT})}{LINE_FEED}".encode(encoding=TEXT_ENCODING)


def write_hooks(*, project: Path) -> None:
    """The tracked hooks `.githooks/pre-commit` and `.githooks/pre-push`, mode 0o644 where the file system keeps one."""
    for name in HOOK_NAMES:
        path = project / HOOKS_DIR_NAME / name
        write_bytes(path=path, data=HOOK_BYTES)
        if not ON_WINDOWS:
            path.chmod(mode=NOT_EXECUTABLE_MODE)


def parse_entries(*, output: bytes) -> List[Tuple[str, str]]:
    """The `scope NUL value NUL` entries of a `-z --show-scope` read, in git's order."""
    assert output.endswith(ENTRY_SEPARATOR), f"{output!r} does not end in NUL"
    pieces = output[: -len(ENTRY_SEPARATOR)].split(sep=ENTRY_SEPARATOR)
    fields = [piece.decode(encoding=TEXT_ENCODING) for piece in pieces]
    assert len(fields) % 2 == 0, f"{output!r} is not a sequence of scope NUL value NUL entries"
    return list(zip(fields[0::2], fields[1::2]))


def scoped(*, scope: str, values: Sequence[str]) -> List[Tuple[str, str]]:
    return [(scope, value) for value in values]


def listing_after_repair(*, system: Sequence[str], global_values: Sequence[str]) -> List[Tuple[str, str]]:
    """The listing once the local `.githooks` is written: every foreign value still at its scope, then the local one."""
    return [*scoped(scope=SCOPE_SYSTEM, values=system), *scoped(scope=SCOPE_GLOBAL, values=global_values), LOCAL_ENTRY]


# --- The git world of one row ---------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ConfigState:
    """Every byte the gate's setup step could write, and the listing: `<common>/config`, the system and global file."""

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
        """Every `GIT_` variable removed from this process's environment (a `GIT_INDEX_FILE` or `GIT_DIR` set by a git
        hook that runs the suite would point git elsewhere), then the isolation set, until `patch` is undone."""
        for name in [key for key in os.environ if key.upper().startswith(GIT_VARIABLE_PREFIX)]:
            patch.delenv(name=name, raising=False)
        for name, value in self.variables().items():
            patch.setenv(name=name, value=value)

    def environment(self) -> Dict[str, str]:
        """The fixtures' child environment: this process's without any `GIT_` variable, then the isolation."""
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

    def git(self, *, cwd: Path, args: Sequence[str]) -> bytes:
        """One git command of the fixture; a failure is an assertion naming it."""
        completed = self.run_git(cwd=cwd, args=args)
        assert completed.returncode == GIT_SUCCESS, f"git {' '.join(args)} in {cwd}: {described(completed=completed)}"
        return completed.stdout

    def project(self, *, name: str = PROJECT_DIR_NAME, with_hooks: bool = True) -> Path:
        """A new `git init -b main` repository whose local `framework.gitHookCommand` records `host_command()` first,
        so the session start's command part is silent (issue #229 AC-3.4), holding the tracked hooks unless
        `with_hooks` is False."""
        command = host_command()
        path = self.base / name
        path.mkdir(parents=True)
        self.git(cwd=path, args=GIT_INIT)
        self.git(cwd=path, args=[CONFIG, LOCAL_OPTION, COMMAND_RECORD_KEY, command])
        if with_hooks:
            write_hooks(project=path)
        return path

    def hooks_off(self) -> List[str]:
        return [COMMAND_FLAG, f"{HOOKS_PATH_KEY}={self.no_hooks.as_posix()}"]

    def linked_worktree(self, *, project: Path) -> Path:
        """Everything in `project` committed, then a linked worktree of it, detached, in a new directory beside it."""
        self.git(cwd=project, args=GIT_ADD_ALL)
        self.git(cwd=project, args=[*IDENTITY, *NO_SIGNING, *self.hooks_off(), *GIT_COMMIT])
        path = self.base / LINKED_DIR_NAME
        self.git(cwd=project, args=[*self.hooks_off(), *WORKTREE_ADD, str(path)])
        assert (path / GIT_DIRNAME).is_file(), f"{path} holds no .git file: it is no linked worktree"
        return path

    def top(self, *, cwd: Path) -> str:
        """What `git rev-parse --show-toplevel` prints for `cwd`, without its line end."""
        return as_text(data=self.git(cwd=cwd, args=REV_PARSE_TOP)).splitlines()[0]

    def common(self, *, cwd: Path) -> Path:
        """What `git rev-parse --git-common-dir` names for `cwd`, resolved (a relative answer is relative to it)."""
        answer = as_text(data=self.git(cwd=cwd, args=REV_PARSE_COMMON)).splitlines()[0]
        return (cwd / answer).resolve()

    def set_scopes(self, *, system: Sequence[str] = (), global_values: Sequence[str] = ()) -> None:
        """The system and the global file hold exactly `system` and `global_values` as `core.hooksPath`."""
        for config_file, values in ((self.system, system), (self.global_config, global_values)):
            write_bytes(path=config_file, data=b"")
            for value in values:
                self.git(cwd=self.base, args=[CONFIG, FILE_OPTION, str(config_file), ADD_OPTION, HOOKS_PATH_KEY, value])

    def set_local(self, *, project: Path, value: str) -> None:
        self.git(cwd=project, args=[CONFIG, LOCAL_OPTION, HOOKS_PATH_KEY, value])

    def set_worktree(self, *, project: Path, value: str) -> None:
        """`extensions.worktreeConfig` on, then `value` at the worktree scope (it outranks the local one)."""
        self.git(cwd=project, args=[CONFIG, LOCAL_OPTION, WORKTREE_CONFIG_KEY, TRUE_VALUE])
        self.git(cwd=project, args=[CONFIG, WORKTREE_OPTION, HOOKS_PATH_KEY, value])

    def lock(self, *, project: Path) -> None:
        """`<common>/config.lock` present, so git refuses every config write (git `config.c`)."""
        write_bytes(path=self.common(cwd=project) / LOCK_FILE_NAME, data=b"")

    def root_beside(self, *, project: Path, name: str) -> Path:
        """A new directory `name` beside `project`, named as its framework root by the root record in its common
        directory (`json.dumps({"root": <path as_posix>})` and a line feed, issue #182 design D1), asserted in force."""
        root = self.base / name
        root.mkdir(parents=True)
        record = f"{json.dumps(obj={ROOT_MEMBER: root.as_posix()})}{LINE_FEED}"
        write_bytes(path=self.common(cwd=project) / ROOT_RECORD_NAME, data=record.encode(encoding=TEXT_ENCODING))
        found = lib.framework_root(project_dir=project)
        assert found == root, f"the root record names {root}; hooklib.framework_root found {found}"
        return root

    def listing(self, *, cwd: Path) -> List[Tuple[str, str]]:
        completed = self.run_git(cwd=cwd, args=LISTING_READ)
        if completed.returncode == GIT_KEY_ABSENT and not completed.stdout:
            return []
        assert completed.returncode == GIT_SUCCESS, described(completed=completed)
        return parse_entries(output=completed.stdout)

    def foreign_bytes(self) -> Tuple[bytes, bytes]:
        """The bytes of the system and the global file."""
        return (self.system.read_bytes(), self.global_config.read_bytes())

    def state(self, *, project: Path) -> ConfigState:
        system, global_config = self.foreign_bytes()
        return ConfigState(
            common_config=(self.common(cwd=project) / CONFIG_FILE_NAME).read_bytes(),
            system=system,
            global_config=global_config,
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

    def framework_hooks(self, *, project: Path) -> Path:
        """`<common>/framework-hooks` of `project`'s clone, made to hold `pre-commit` and `pre-push` copied from the
        hook program (issue #179 design C4 step 3.4); the directory, as `common` names it."""
        hooks = self.common(cwd=project) / FRAMEWORK_HOOKS_DIR_NAME
        source = hook_program_source()
        hooks.mkdir(parents=True, exist_ok=True)
        for name in HOOK_NAMES:
            shutil.copyfile(src=source / name, dst=hooks / name)
            assert (hooks / name).is_file(), f"{hooks / name} was not written"
        return hooks

    def framework_hooks_forms(self, *, project: Path) -> FrozenSet[str]:
        """The spellings of `<common>/framework-hooks` a message may carry: the common directory as `common` resolves
        it and as `<project>/.git`, each with either separator."""
        resolved = self.common(cwd=project) / FRAMEWORK_HOOKS_DIR_NAME
        joined = project / GIT_DIRNAME / FRAMEWORK_HOOKS_DIR_NAME
        return frozenset({str(resolved), resolved.as_posix(), str(joined), joined.as_posix()})


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The row's git world under `tmp_path`, its isolation set in this process until the row ends."""
    made = World(base=tmp_path)
    made.isolate(patch=monkeypatch)
    return made


# --- Loading the gate and the setup step ----------------------------------------------------------------------------


def require(*, module: ModuleType, names: Sequence[str]) -> None:
    for name in names:
        assert hasattr(module, name), f"{module.__file__} defines no {name} (issue #209, design C2 and C4)"


def load_by_path(*, location: Path, names: Sequence[str], monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The module at `location`, loaded afresh under a name of its own that `sys.modules` holds until `monkeypatch`
    is undone (`dataclasses` reads a class's module from there), with each of `names` asserted."""
    name = f"{LOADED_NAME_PREFIX}{location.stem}_{next(_LOAD_COUNT)}"
    spec = importlib.util.spec_from_file_location(name=name, location=location)
    assert spec is not None and spec.loader is not None, f"{location} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    spec.loader.exec_module(module=module)
    require(module=module, names=names)
    return module


def load_gate(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    assert GATE_PATH.is_file(), MISSING_GATE
    return load_by_path(location=GATE_PATH, names=GATE_NAMES, monkeypatch=monkeypatch)


def setup_source() -> Path:
    """The setup step to install: the first of SETUP_SOURCES that exists; an assertion names both otherwise."""
    for candidate in SETUP_SOURCES:
        if candidate.is_file():
            return candidate
    raise AssertionError(
        f"no setup step at {SETUP_SOURCES[0]} or at {SETUP_SOURCES[1]}: setup_hooks.py is not written yet "
        "(issue #209, design C2)"
    )


def install_setup(*, project: Path) -> Path:
    """The setup step copied to `<project>/scripts/setup_hooks.py`, the gate's `<framework root>/scripts/` of a project
    without a root record; the installed path."""
    target = project / INSTALLED_DIR_NAME / SETUP_FILENAME
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src=setup_source(), dst=target)
    assert target.is_file(), f"{target} was not written"
    return target


def hook_program_source() -> Path:
    """The directory to copy the hook program from: the first of HOOK_PROGRAM_SOURCES that holds both of HOOK_NAMES;
    an assertion names both otherwise."""
    for candidate in HOOK_PROGRAM_SOURCES:
        if all((candidate / name).is_file() for name in HOOK_NAMES):
            return candidate
    raise AssertionError(
        f"no pre-commit and pre-push at {HOOK_PROGRAM_SOURCES[0]} or at {HOOK_PROGRAM_SOURCES[1]}: the hook program "
        "the framework hook directory holds (issue #179, design C4)"
    )


def load_setup(*, monkeypatch: pytest.MonkeyPatch, names: Sequence[str]) -> ModuleType:
    """The setup step of `setup_source()`, the file each row installs, loaded by path as `load_by_path` loads it; one
    assertion names every one of `names` it does not define (issue #229, design C2)."""
    setup = load_by_path(location=setup_source(), names=(), monkeypatch=monkeypatch)
    missing = [name for name in names if not hasattr(setup, name)]
    assert not missing, f"{setup.__file__} defines no {', '.join(missing)} (issue #229, design C2)"
    return setup


def host_command() -> str:
    """The command the setup step selects on this process's PATH, the PATH the gate's setup child inherits:
    `setup_hooks.select_command`, called as `enable` calls it (issue #229 design C4), asserted to find a working
    candidate there (design § Testing Strategy). The setup step is held in `sys.modules` only while it is asked, and
    each call probes anew, inside the row that calls it."""
    with pytest.MonkeyPatch.context() as patch:
        setup = load_setup(monkeypatch=patch, names=(*SELECTION_NAMES, NAME_SETUP_ERROR))
        commands = setup.HOOK_COMMANDS
        try:
            selected = setup.select_command(search_path=os.environ.get(key=PATH_VARIABLE, default=NO_OUTPUT))
        except setup.SetupHooksError as error:
            found_none = f"select_command finds no working candidate on this process's PATH: {error}"
            raise AssertionError(found_none) from error
    chosen = selected if isinstance(selected, str) else getattr(selected, FIELD_PROBE_NAME, None)
    assert chosen in commands, f"select_command chose {selected!r}, not one of HOOK_COMMANDS {commands!r}"
    return str(chosen)


class RecordingWhich:
    """A fake `shutil.which`: gives one answer to every name, and records every name asked."""

    def __init__(self, *, answer: Optional[str]) -> None:
        self.answer = answer
        self.asked: List[str] = []

    def __call__(self, cmd: str) -> Optional[str]:
        self.asked.append(cmd)
        return self.answer


def patch_which(*, gate: ModuleType, monkeypatch: pytest.MonkeyPatch, answer: Optional[str]) -> RecordingWhich:
    """The gate's module-level `which` replaced by a recording fake answering `answer`, until the row ends."""
    fake = RecordingWhich(answer=answer)
    monkeypatch.setattr(target=gate, name=NAME_WHICH, value=fake)
    return fake


class RaisingSubprocess:
    """A stand-in for the `subprocess` module the gate runs its child through: the constant and the exception classes
    the gate names are the real ones; `run` records the keywords of every call and raises `error`. Only the gate's
    reference is replaced, so the git calls of `hooklib` and of the fixtures run as before."""

    DEVNULL = subprocess.DEVNULL
    TimeoutExpired = subprocess.TimeoutExpired
    SubprocessError = subprocess.SubprocessError

    def __init__(self, *, error: BaseException) -> None:
        self.error = error
        self.calls: List[Dict[str, object]] = []

    def run(self, **keywords: object) -> NoReturn:
        self.calls.append(keywords)
        raise self.error


def child_error(*, case: str, script: Path, bound: float) -> Tuple[BaseException, str]:
    """The error the setup child's run raises in `case`, and the reason the gate's failure line gives for it: a
    `TimeoutExpired` after `bound` seconds holding TIMEOUT_STDERR, or an `OSError` before the child started."""
    if case == CASE_TIMED_OUT:
        timed_out = REASON_TIMED_OUT.format(program=script, option=SESSION_START_OPTION, seconds=bound)
        error = subprocess.TimeoutExpired(cmd=[str(script), SESSION_START_OPTION], timeout=bound, stderr=TIMEOUT_STDERR)
        return error, f"{timed_out}{said(text=as_text(data=TIMEOUT_STDERR))}"
    reason = REASON_NOT_STARTED.format(
        program=script, option=SESSION_START_OPTION, kind=OS_ERROR_KIND, error=NOT_STARTED_MESSAGE
    )
    return OSError(NOT_STARTED_MESSAGE), reason


def run_gate(*, gate: ModuleType, project_dir: Path) -> lib.Decision:
    """The gate's `run` on a session-start context for `project_dir`, as the dispatcher builds it: this process's
    environment (the row's isolation included) with `CLAUDE_PROJECT_DIR` naming the project, and a startup payload."""
    payload = json.dumps(
        obj={
            FIELD_SESSION_ID: SID,
            FIELD_CWD: project_dir.as_posix(),
            FIELD_SOURCE: SOURCE_STARTUP,
            FIELD_EVENT_NAME: EVENT_NAME,
        }
    )
    environ = {**os.environ, PROJECT_DIR_VARIABLE: str(project_dir)}
    ctx = lib.Context(payload=lib.Payload.parse(text=payload), environ=environ, hooks_dir=HOOKS_DIR, cwd=project_dir)
    decision = gate.run(ctx=ctx)
    assert isinstance(decision, lib.Decision), f"the gate returned {decision!r}, not a hooklib.Decision"
    return decision


def no_installed_project() -> Optional[Path]:
    """`hooks.installed_project_dir` for a hooks directory installed in no project, so the self-test judges its scratch
    project alone and not the registration of the project this suite may be installed in."""
    return None


# --- Design C4: the registration and the bound ----------------------------------------------------------------------


def test_the_gate_runs_at_session_start(monkeypatch: pytest.MonkeyPatch) -> None:
    """Design C4: `HOOK = "git-hooks-path"`, `EVENT = "session-start"` and `ORDER = 40`, a framework gate's order that
    the self-test copies into its scratch project."""
    gate = load_gate(monkeypatch=monkeypatch)

    assert (gate.HOOK, gate.EVENT, gate.ORDER) == (GATE_HOOK, SESSION_START_EVENT, GATE_ORDER)


def test_the_setup_child_is_bounded_below_the_session_start_registration_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Design C4 step 3, UB-11: the setup child's bound, `SETUP_TIMEOUT_SECONDS`, is a positive number below the timeout
    of the session-start registration (`hooks.REGISTRATION_TIMEOUTS`), so the gate's own bound fires first and a slow
    child never makes the harness drop the session start."""
    gate = load_gate(monkeypatch=monkeypatch)
    bound = gate.SETUP_TIMEOUT_SECONDS
    registered = hooks.REGISTRATION_TIMEOUTS[SESSION_START_EVENT]

    assert isinstance(bound, (int, float)) and not isinstance(bound, bool), f"SETUP_TIMEOUT_SECONDS is {bound!r}"
    assert 0 < bound < registered, (
        f"SETUP_TIMEOUT_SECONDS {bound} is not below the session-start registration's timeout {registered}"
    )


def test_the_setup_childs_probes_fit_within_its_bound(monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #229 UB-6, design C2: the setup child probes each of `HOOK_COMMANDS` at most once, each probe bounded by
    `PROBE_TIMEOUT_SECONDS`, and `len(HOOK_COMMANDS)` times that bound is below the gate's `SETUP_TIMEOUT_SECONDS`, so
    probes that all run to their bound do not by themselves make the gate's bound fire."""
    gate = load_gate(monkeypatch=monkeypatch)
    setup = load_setup(monkeypatch=monkeypatch, names=SELECTION_NAMES)
    commands = setup.HOOK_COMMANDS
    probe_bound = setup.PROBE_TIMEOUT_SECONDS
    child_bound = gate.SETUP_TIMEOUT_SECONDS

    assert isinstance(commands, tuple) and commands, f"HOOK_COMMANDS is {commands!r}"
    assert all(isinstance(command, str) for command in commands), f"HOOK_COMMANDS is {commands!r}"
    assert isinstance(probe_bound, (int, float)) and not isinstance(probe_bound, bool), (
        f"PROBE_TIMEOUT_SECONDS is {probe_bound!r}"
    )
    assert probe_bound > 0, f"PROBE_TIMEOUT_SECONDS is {probe_bound!r}"
    assert len(commands) * probe_bound < child_bound, (
        f"{len(commands)} candidates times PROBE_TIMEOUT_SECONDS {probe_bound} is not below SETUP_TIMEOUT_SECONDS "
        f"{child_bound}"
    )


# --- AC-2.1: the repair ---------------------------------------------------------------------------------------------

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
def test_the_gate_repairs_and_names_what_it_replaced(
    system: Tuple[str, ...],
    global_values: Tuple[str, ...],
    expected: str,
    world: World,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """AC-2.1, AC-3.6: in a fresh clone whose value is unset, or under a foreign global or system value, the gate allows
    the session start with the one repaired line, naming the scope and value it replaced or that no value was set; the
    listing then ends in `local .githooks` with the foreign value still listed. With a usable interpreter the output
    holds no interpreter line."""
    gate = load_gate(monkeypatch=monkeypatch)
    project = world.project()
    world.set_scopes(system=system, global_values=global_values)
    install_setup(project=project)
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=REAL_PYTHON)

    decision = run_gate(gate=gate, project_dir=project)

    assert decision.exit_code == ALLOWED_EXIT, described_decision(decision=decision)
    assert printed_lines(text=decision.stdout) == [expected], described_decision(decision=decision)
    assert world.listing(cwd=project) == listing_after_repair(system=system, global_values=global_values)


# --- AC-2.2: a repair that fails ------------------------------------------------------------------------------------


def test_the_gate_reports_a_write_git_refuses_and_changes_nothing(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.2: with `<common>/config.lock` present git refuses the local write; the gate allows the session start with
    the one failure line, holding git's error and the setup command, and no config byte or listed value changes."""
    gate = load_gate(monkeypatch=monkeypatch)
    project = world.project()
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    install_setup(project=project)
    world.lock(project=project)
    refused = world.run_git(cwd=project, args=LOCAL_WRITE)
    assert refused.returncode != GIT_SUCCESS, f"git wrote the config past config.lock: {described(completed=refused)}"
    before = world.state(project=project)
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=REAL_PYTHON)

    decision = run_gate(gate=gate, project_dir=project)

    lines = printed_lines(text=decision.stdout)
    report = described_decision(decision=decision)
    assert decision.exit_code == ALLOWED_EXIT, report
    assert len(lines) == 1, report
    assert lines[0].startswith(SESSION_FAILED) and lines[0].endswith(SESSION_RUN_IN_TOP), report
    assert git_error_core(stderr=refused.stderr) in folded(text=lines[0]), report
    assert world.state(project=project) == before


def test_the_gate_reports_a_worktree_value_that_outranks_the_write(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.2: under a worktree-scope value the value read back after the write does not resolve; the gate allows the
    session start with the one failure line naming the value, the `worktree` scope and the setup command."""
    gate = load_gate(monkeypatch=monkeypatch)
    project = world.project()
    world.set_worktree(project=project, value=WORKTREE_VALUE)
    install_setup(project=project)
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=REAL_PYTHON)

    decision = run_gate(gate=gate, project_dir=project)

    still = ERROR_STILL.format(value=WORKTREE_VALUE, scope=SCOPE_WORKTREE)
    report = described_decision(decision=decision)
    assert decision.exit_code == ALLOWED_EXIT, report
    assert printed_lines(text=decision.stdout) == [f"{SESSION_FAILED}{still}{SESSION_RUN_IN_TOP}"], report


# --- UB-11, AC-2.2: the gate's own failure line (design C4 steps 2 and 6) -------------------------------------------

ROOT_CASES: Tuple[Tuple[Optional[str], str], ...] = (
    (None, "root-is-the-project"),
    (ROOT_BESIDE_NAME, "root-beside-the-project"),
    (ROOT_SPACED_NAME, "root-with-a-space-beside-the-project"),
)


@pytest.mark.parametrize(
    argnames="root_name",
    argvalues=[root_name for root_name, _ in ROOT_CASES],
    ids=[label for _, label in ROOT_CASES],
)
def test_the_gate_reports_a_framework_root_without_the_setup_step(
    root_name: Optional[str], world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Design C4 step 2, AC-2.2, UB-11: where `<framework root>/scripts/setup_hooks.py` is not a file, the gate allows
    the session start with its one failure line, `<that path> is not a file`, and the setup command: `python
    scripts/setup_hooks.py` where the root is the project, else `python <that path>`, quoted where the path holds
    whitespace. A root beside the project is named by a root record, and the project holds a setup copy of its own,
    which the gate does not run: no config byte or listed value changes."""
    gate = load_gate(monkeypatch=monkeypatch)
    project = world.project()
    if root_name is None:
        script = project / INSTALLED_DIR_NAME / SETUP_FILENAME
        command = SETUP_COMMAND_IN_TOP
    else:
        install_setup(project=project)
        script = world.root_beside(project=project, name=root_name) / INSTALLED_DIR_NAME / SETUP_FILENAME
        command = command_elsewhere(script=script)
    assert not script.exists(), f"{script} exists"
    before = world.state(project=project)
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=REAL_PYTHON)

    decision = run_gate(gate=gate, project_dir=project)

    expected = failure_line(reason=REASON_MISSING.format(path=script), command=command)
    report = described_decision(decision=decision)
    assert decision.exit_code == ALLOWED_EXIT, report
    assert printed_lines(text=decision.stdout) == [expected], report
    assert world.state(project=project) == before


def test_the_gate_reports_a_setup_step_that_exits_with_another_status(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Design C4 step 6, AC-2.2, UB-11: a setup copy that writes a line on standard output and two on standard error
    and exits 2, a status `--session-start` never gives: the gate allows the session start with its one failure line,
    `<path> --session-start exited 2`, the child's standard error folded to one line, and the setup command; the
    child's standard output is not handed on, and no config byte or listed value changes."""
    gate = load_gate(monkeypatch=monkeypatch)
    project = world.project()
    script = project / INSTALLED_DIR_NAME / SETUP_FILENAME
    program = FAKE_SETUP.format(stdout=CHILD_STDOUT, stderr=CHILD_STDERR, status=EXIT_USAGE)
    write_bytes(path=script, data=program.encode(encoding=TEXT_ENCODING))
    before = world.state(project=project)
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=REAL_PYTHON)

    decision = run_gate(gate=gate, project_dir=project)

    exited = REASON_EXITED.format(program=script, option=SESSION_START_OPTION, status=EXIT_USAGE)
    expected = failure_line(reason=f"{exited}{said(text=CHILD_STDERR)}", command=SETUP_COMMAND_IN_TOP)
    report = described_decision(decision=decision)
    assert decision.exit_code == ALLOWED_EXIT, report
    assert printed_lines(text=decision.stdout) == [expected], report
    assert world.state(project=project) == before


@pytest.mark.parametrize(argnames="case", argvalues=(CASE_TIMED_OUT, CASE_NOT_STARTED))
def test_the_gate_reports_a_setup_child_that_does_not_finish_or_does_not_start(
    case: str, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Design C4 steps 3 and 6, AC-2.2, UB-11: where the setup child's run raises `subprocess.TimeoutExpired`, its
    standard error captured as bytes, or `OSError`, the gate allows the session start with its one failure line —
    `<path> --session-start did not finish within <SETUP_TIMEOUT_SECONDS> seconds` and the child's standard error
    folded to one line, or `<path> --session-start could not start (OSError: <error>)` — and the setup command. The
    one run it asked for was bounded by `SETUP_TIMEOUT_SECONDS`."""
    gate = load_gate(monkeypatch=monkeypatch)
    project = world.project()
    script = install_setup(project=project)
    bound = gate.SETUP_TIMEOUT_SECONDS
    error, reason = child_error(case=case, script=script, bound=bound)
    fake = RaisingSubprocess(error=error)
    monkeypatch.setattr(target=gate, name=NAME_SUBPROCESS, value=fake)
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=REAL_PYTHON)

    decision = run_gate(gate=gate, project_dir=project)

    report = described_decision(decision=decision)
    assert decision.exit_code == ALLOWED_EXIT, report
    assert printed_lines(text=decision.stdout) == [failure_line(reason=reason, command=SETUP_COMMAND_IN_TOP)], report
    assert [call.get(KEYWORD_TIMEOUT) for call in fake.calls] == [bound], f"the gate's runs: {fake.calls}"


# --- AC-2.3: a value that already resolves --------------------------------------------------------------------------

FORM_RELATIVE = "relative"
FORM_DOT_RELATIVE = "dot-relative"
FORM_TRAILING_SLASH = "trailing-slash"
FORM_ABSOLUTE_FROM_GIT = "absolute-as-git-prints-it"
FORM_ABSOLUTE_NATIVE = "absolute-native"
FORM_OTHER_CASE = "absolute-in-another-letter-case"
#: AC-2.3's values that name the work tree's `.githooks`; another letter case does so only on Windows.
RESOLVING_FORMS: Tuple[str, ...] = (
    FORM_RELATIVE,
    FORM_DOT_RELATIVE,
    FORM_TRAILING_SLASH,
    FORM_ABSOLUTE_FROM_GIT,
    FORM_ABSOLUTE_NATIVE,
    *((FORM_OTHER_CASE,) if ON_WINDOWS else ()),
)


def rendered(*, form: str, top: str, project: Path) -> str:
    """The `core.hooksPath` value of `form` for the work tree whose top level git prints as `top`."""
    absolute = f"{top}/{HOOKS_DIR_NAME}"
    values: Dict[str, str] = {
        FORM_RELATIVE: HOOKS_DIR_NAME,
        FORM_DOT_RELATIVE: f"./{HOOKS_DIR_NAME}",
        FORM_TRAILING_SLASH: f"{HOOKS_DIR_NAME}/",
        FORM_ABSOLUTE_FROM_GIT: absolute,
        FORM_ABSOLUTE_NATIVE: str(project / HOOKS_DIR_NAME),
        FORM_OTHER_CASE: absolute.swapcase(),
    }
    return values[form]


@pytest.mark.parametrize(argnames="form", argvalues=RESOLVING_FORMS)
def test_the_gate_is_silent_where_the_value_resolves(form: str, world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.3, AC-3.6: where the local value is `.githooks`, `./.githooks`, `.githooks/` or the absolute path of the
    work tree's `.githooks` (on Windows also in another letter case), over a foreign global value, the gate allows the
    session start, prints nothing and changes no config byte."""
    gate = load_gate(monkeypatch=monkeypatch)
    project = world.project()
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    world.set_local(project=project, value=rendered(form=form, top=world.top(cwd=project), project=project))
    install_setup(project=project)
    before = world.state(project=project)
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=REAL_PYTHON)

    decision = run_gate(gate=gate, project_dir=project)

    assert (decision.exit_code, decision.stdout) == (ALLOWED_EXIT, NO_OUTPUT), described_decision(decision=decision)
    assert world.state(project=project) == before


def test_the_gate_is_silent_in_a_linked_worktree(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.3 (UB-6): in a linked worktree of a clone whose local value is `.githooks`, over a foreign global value, the
    value resolves to the linked worktree's own `.githooks`: the gate prints nothing and `<common>/config` keeps every
    byte."""
    gate = load_gate(monkeypatch=monkeypatch)
    project = world.project()
    install_setup(project=project)
    linked = world.linked_worktree(project=project)
    world.set_local(project=project, value=HOOKS_DIR_NAME)
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    assert (linked / INSTALLED_DIR_NAME / SETUP_FILENAME).is_file(), f"{linked} holds no setup step"
    before = world.state(project=linked)
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=REAL_PYTHON)

    decision = run_gate(gate=gate, project_dir=linked)

    assert (decision.exit_code, decision.stdout) == (ALLOWED_EXIT, NO_OUTPUT), described_decision(decision=decision)
    assert world.state(project=linked) == before


# --- AC-3.4 to AC-3.6: the hook interpreter -------------------------------------------------------------------------


def test_the_gate_looks_up_the_hook_interpreter_name(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.4, AC-3.6, design C4: the module-level `which` is `shutil.which`; the gate asks the resolver for its one
    name, `GIT_HOOK_INTERPRETER`, so `which` is asked for that name alone (`<name>.exe` on Windows); a usable path
    prints nothing."""
    gate = load_gate(monkeypatch=monkeypatch)
    assert gate.which is shutil.which, "design C4: the module-level `which` is `shutil.which`, the tests' seam"
    name = gate.GIT_HOOK_INTERPRETER
    assert isinstance(name, str) and name.split() == [name], f"GIT_HOOK_INTERPRETER is {name!r}"
    project = world.project()
    world.set_local(project=project, value=HOOKS_DIR_NAME)
    install_setup(project=project)
    fake = patch_which(gate=gate, monkeypatch=monkeypatch, answer=REAL_PYTHON)

    decision = run_gate(gate=gate, project_dir=project)

    assert (decision.exit_code, decision.stdout) == (ALLOWED_EXIT, NO_OUTPUT), described_decision(decision=decision)
    assert fake.asked == [lookup(name=name)], f"the gate asked `which` for {fake.asked}, not for {name!r} alone"


INTERPRETER_CASES: Tuple[Tuple[Optional[str], str, bool, str], ...] = (
    (None, NOT_FOUND, False, "not-found-where-the-value-resolves"),
    (None, NOT_FOUND, True, "not-found-after-a-repair"),
    (STORE_ALIAS, STORE_ALIAS_RESOLUTION.format(path=STORE_ALIAS), False, "store-alias-where-the-value-resolves"),
    (STORE_ALIAS, STORE_ALIAS_RESOLUTION.format(path=STORE_ALIAS), True, "store-alias-after-a-repair"),
)


@pytest.mark.parametrize(
    argnames=("answer", "resolution", "repairs"),
    argvalues=[(answer, resolution, repairs) for answer, resolution, repairs, _ in INTERPRETER_CASES],
    ids=[label for _, _, _, label in INTERPRETER_CASES],
)
def test_the_gate_names_a_hook_interpreter_that_is_not_usable(
    answer: Optional[str], resolution: str, repairs: bool, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.5: with `which` giving None, and then a `WindowsApps` path, the gate's output holds design C4's message,
    naming the interpreter, what it resolved to (`not found`, or the path and the Store alias) and that every commit
    and push fails until a Python 3.9 or later answers to that name; it follows the setup step's line when there is
    one, and the session start is still allowed."""
    gate = load_gate(monkeypatch=monkeypatch)
    project = world.project()
    if not repairs:
        world.set_local(project=project, value=HOOKS_DIR_NAME)
    install_setup(project=project)
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=answer)

    decision = run_gate(gate=gate, project_dir=project)

    message = interpreter_line(name=gate.GIT_HOOK_INTERPRETER, resolution=resolution)
    repaired = [f"{SESSION_REPAIRED}{SESSION_NO_VALUE}"] if repairs else []
    assert decision.exit_code == ALLOWED_EXIT, described_decision(decision=decision)
    assert printed_lines(text=decision.stdout) == [*repaired, message], described_decision(decision=decision)


# --- UB-8: no `.githooks` -------------------------------------------------------------------------------------------


def test_the_gate_reports_a_missing_githooks(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-8: in a work tree without `.githooks`, over a foreign global value, the gate allows the session start with
    the one failure line naming `<top>/.githooks` and the setup command; no config byte or listed value changes."""
    gate = load_gate(monkeypatch=monkeypatch)
    project = world.project(with_hooks=False)
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    install_setup(project=project)
    before = world.state(project=project)
    forms = world.hooks_path_forms(project=project)
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=REAL_PYTHON)

    decision = run_gate(gate=gate, project_dir=project)

    lines = printed_lines(text=decision.stdout)
    expected = {f"{SESSION_FAILED}{ERROR_NO_HOOKS.format(path=form)}{SESSION_RUN_IN_TOP}" for form in forms}
    report = described_decision(decision=decision)
    assert decision.exit_code == ALLOWED_EXIT, report
    assert len(lines) == 1 and lines[0] in expected, f"{report}\n--- one of\n" + "\n".join(sorted(expected))
    assert world.state(project=project) == before


# --- Issue #179 AC-5.4: a no-commit install -------------------------------------------------------------------------


def no_commit_project(*, world: World) -> Tuple[Path, Path]:
    """A no-commit install (issue #179): a work tree without `.githooks` holding the setup step, the no-commit record
    in its common directory, and `<common>/framework-hooks/` holding `pre-commit` and `pre-push`; the project and that
    directory."""
    project = world.project(with_hooks=False)
    write_bytes(path=world.common(cwd=project) / RECORD_FILENAME, data=no_commit_record())
    install_setup(project=project)
    return project, world.framework_hooks(project=project)


def no_commit_repaired_lines(*, world: World, project: Path, scope: str, value: str) -> FrozenSet[str]:
    """Design C5's repaired line of a no-commit install that replaced `value` at `scope`, in each spelling of the
    framework hook directory."""
    return frozenset(
        replacing(line=SESSION_REPAIRED_TO.format(directory=form), scope=scope, value=value)
        for form in world.framework_hooks_forms(project=project)
    )


def test_the_gate_passes_on_a_no_commit_repair(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #179 AC-5.4: under a no-commit record, with `<common>/framework-hooks/` holding `pre-commit` and
    `pre-push` and a foreign global value, the gate passes on the setup child's line as it does for a committed
    install: it allows the session start with the one repaired line of design C5, `GIT HOOKS: set the local
    core.hooksPath to <dir>, replacing the global value <value>`, and the listing then ends in a local value naming that
    directory, the global value still listed. With a usable interpreter the output holds no interpreter line."""
    gate = load_gate(monkeypatch=monkeypatch)
    project, hooks = no_commit_project(world=world)
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=REAL_PYTHON)

    decision = run_gate(gate=gate, project_dir=project)

    lines = printed_lines(text=decision.stdout)
    expected = no_commit_repaired_lines(world=world, project=project, scope=SCOPE_GLOBAL, value=GLOBAL_VALUE)
    report = described_decision(decision=decision)
    assert decision.exit_code == ALLOWED_EXIT, report
    assert len(lines) == 1 and lines[0] in expected, f"{report}\n--- one of\n" + "\n".join(sorted(expected))
    listed = world.listing(cwd=project)
    shown = f"the listing after the repair: {listed}"
    assert [scope for scope, _ in listed] == [SCOPE_GLOBAL, SCOPE_LOCAL], shown
    assert listed[0] == (SCOPE_GLOBAL, GLOBAL_VALUE), shown
    assert Path(listed[1][1]).resolve() == hooks.resolve(), f"{shown}: the local value does not name {hooks}"


NO_COMMIT_INTERPRETER_CASES: Tuple[Tuple[bool, str], ...] = (
    (True, "after-a-repair"),
    (False, "where-the-value-resolves"),
)


@pytest.mark.parametrize(
    argnames="repairs",
    argvalues=[repairs for repairs, _ in NO_COMMIT_INTERPRETER_CASES],
    ids=[label for _, label in NO_COMMIT_INTERPRETER_CASES],
)
def test_the_gate_names_the_interpreter_for_a_no_commit_install(
    repairs: bool, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #179 AC-5.4, issue #209 AC-3.5: under a no-commit record, with `<common>/framework-hooks/` holding
    `pre-commit` and `pre-push`, a foreign global value and `which` giving None, the gate allows the session start and
    its output is the child's repaired line followed by design C4's interpreter line (`not found`), worded "the git
    hooks start with", since the framework hooks start with the same line as the tracked ones. Where the local value
    already names the framework hook directory the child prints nothing, and the interpreter line is the whole output,
    as it is for a committed install."""
    gate = load_gate(monkeypatch=monkeypatch)
    project, hooks = no_commit_project(world=world)
    world.set_scopes(global_values=(GLOBAL_VALUE,))
    if not repairs:
        world.set_local(project=project, value=hooks.as_posix())
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=None)

    decision = run_gate(gate=gate, project_dir=project)

    message = interpreter_line(name=gate.GIT_HOOK_INTERPRETER, resolution=NOT_FOUND)
    repaired = no_commit_repaired_lines(world=world, project=project, scope=SCOPE_GLOBAL, value=GLOBAL_VALUE)
    heads: List[Tuple[str, ...]] = [(line,) for line in repaired] if repairs else [()]
    expected = {(*head, message) for head in heads}
    shown = "\n".join(repr(lines) for lines in sorted(expected))
    report = described_decision(decision=decision)
    assert decision.exit_code == ALLOWED_EXIT, report
    assert tuple(printed_lines(text=decision.stdout)) in expected, f"{report}\n--- one of\n{shown}"


# --- UB-11: not the top level of a work tree ------------------------------------------------------------------------


def test_the_gate_does_not_judge_outside_git(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-11: in a directory outside any git repository (the ceiling keeps git inside `tmp_path`), with `which` giving
    None, the gate allows the session start, prints nothing, and writes neither config file nor a repository."""
    gate = load_gate(monkeypatch=monkeypatch)
    outside = world.base / OUTSIDE_DIR_NAME
    outside.mkdir()
    probe = world.run_git(cwd=outside, args=REV_PARSE_TOP)
    assert probe.returncode != GIT_SUCCESS, f"git found a repository around {outside}: {described(completed=probe)}"
    before = world.foreign_bytes()
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=None)

    decision = run_gate(gate=gate, project_dir=outside)

    assert (decision.exit_code, decision.stdout) == (ALLOWED_EXIT, NO_OUTPUT), described_decision(decision=decision)
    assert world.foreign_bytes() == before
    assert not (outside / GIT_DIRNAME).exists(), f"{outside} became a repository"


def test_the_gate_does_not_judge_a_subdirectory_of_a_work_tree(
    world: World, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-11: in a subdirectory of a work tree whose value is unset, with `which` giving None, the gate allows the
    session start and prints nothing; `session_start(cwd=<that subdirectory>)` of the project's setup step returns 3
    and prints nothing; `<common>/config` keeps every byte throughout."""
    gate = load_gate(monkeypatch=monkeypatch)
    project = world.project()
    copy = install_setup(project=project)
    subdirectory = project / SUBDIRECTORY_NAME
    subdirectory.mkdir()
    before = world.state(project=project)
    assert before.listing == (), f"the work tree's value is set: {before.listing}"
    patch_which(gate=gate, monkeypatch=monkeypatch, answer=None)

    decision = run_gate(gate=gate, project_dir=subdirectory)
    after_gate = world.state(project=project)
    setup = load_by_path(location=copy, names=(NAME_SESSION_START, NAME_LOCAL_GIT), monkeypatch=monkeypatch)
    capsys.readouterr()
    status = setup.session_start(cwd=subdirectory, git=setup.LocalGit(root=subdirectory))
    printed = capsys.readouterr().out

    assert (decision.exit_code, decision.stdout) == (ALLOWED_EXIT, NO_OUTPUT), described_decision(decision=decision)
    assert after_gate == before
    assert (status, printed) == (EXIT_NOT_JUDGED, NO_OUTPUT)
    assert world.state(project=project) == before


@pytest.mark.usefixtures("world")
def test_the_selftest_passes_with_the_gate_installed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-11: the dispatcher discovers the gate at session start, and `hooks.py selftest`, which copies this hooks
    directory into a scratch project outside git and starts the dispatcher there as the harness does, passes with the
    gate installed: exit 0 and no FAIL line. The scratch project lies under `tmp_path`, inside the ceiling; the
    self-test judges that project alone (`installed_project_dir` answers None)."""
    gate = load_gate(monkeypatch=monkeypatch)
    discovered = [entry[0] for entry in hooks.discover_gates(event=SESSION_START_EVENT, hooks_dir=HOOKS_DIR)]
    assert gate.HOOK in discovered, f"the dispatcher discovers no {gate.HOOK} at session start: {discovered}"
    scratch = tmp_path / SELFTEST_TEMP_DIR_NAME
    scratch.mkdir()
    monkeypatch.setattr(target=tempfile, name=TEMPDIR_ATTRIBUTE, value=str(scratch))
    monkeypatch.setattr(target=hooks, name=INSTALLED_PROJECT_ATTRIBUTE, value=no_installed_project)
    capsys.readouterr()

    status = hooks.selftest()

    report = capsys.readouterr().out
    failed = [line for line in report.splitlines() if line.startswith(SELFTEST_FAIL_MARK)]
    assert (status, failed) == (0, []), report
