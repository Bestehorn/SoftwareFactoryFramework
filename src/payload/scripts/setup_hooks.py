"""setup_hooks.py - point this clone's local ``core.hooksPath`` at the tracked hooks in ``.githooks`` (issue #209).

The setup step of design C2. Installed from ``src/payload/scripts/setup_hooks.py`` to ``scripts/setup_hooks.py``. It is
one self-contained file: standard library only, Python 3.9+, no sibling import, so it runs from a staging export before
anything else of the framework is installed, and under ``python -I``. It carries copies of ``install_mode``'s record
constants and of ``framework_settings.GIT_LOCAL_ENV``, which tests hold equal to their sources.

Its callers: ``framework_install.py install`` and ``apply`` call ``enable`` in process through
``framework_installer.git.ProjectGit``; the setup prompts' Part 2.3 and ``prompts/update.txt`` step 3 run the command
line; the session-start gate runs ``--session-start`` as a child.

USAGE (from anywhere in a work tree)
  python scripts/setup_hooks.py
      writes ``git config --local core.hooksPath .githooks`` at the work tree's top level and prints
      "core.hooksPath: set the local value to .githooks", naming the scope and value it replaced; notes a system value
      that no longer applies and a missing .secrets.baseline that the pre-commit config's detect-secrets needs; on a
      no-commit install it writes nothing and says so
  python scripts/setup_hooks.py --session-start
      the gate's form: judges only from the top level of a work tree, prints at most one line on standard output,
      repairs a value that does not resolve to .githooks and never changes an executable bit

FILES (in the clone's git common directory)
  framework-install-mode.json  install_mode.py's record; a "mode" of "no-commit" leaves core.hooksPath untouched at
                               every scope (DL-003), and a record that is not readable is an error naming it

EXIT CODES  the command line: 0 done or skipped; 1 a failure (the reason on standard error); 2 a usage error
(argparse's own exit). ``--session-start``: 0 judged (silent or the repaired line); 1 the failure line; 3 not judged
(not the top level of a work tree, or a no-commit install), nothing printed.
"""

from __future__ import annotations

import argparse
import io
import json
import logging
import os
import stat
import subprocess  # nosec B404  # git with a fixed argv (rev-parse, config), never a shell
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Protocol, Sequence, Tuple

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
WRITE_HOOKS_PATH: Tuple[str, ...] = ("config", "--local", HOOKS_PATH_KEY, HOOKS_DIR_NAME)
#: `-z --show-scope` prints each value as `scope NUL value NUL`, in git's order (pinned by a test, DL-013).
ENTRY_SEPARATOR = b"\x00"
SCOPE_SYSTEM = "system"


def step_name(*, arguments: Sequence[str]) -> str:
    """The step a call is named by in an error: `git` and its arguments."""
    return " ".join((GIT_PROGRAM, *arguments))


STEP_TOP_LEVEL = step_name(arguments=REV_PARSE_TOP_LEVEL)
STEP_COMMON_DIR = step_name(arguments=REV_PARSE_COMMON_DIR)
STEP_READ = step_name(arguments=READ_HOOKS_PATH)
STEP_WRITE = step_name(arguments=WRITE_HOOKS_PATH)

# --- The work tree (design C2 `enable` steps 7 and 8) ---------------------------------------------------------------
WINDOWS_OS_NAME = "nt"
EXECUTE_BITS = stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
BASELINE_NAME = ".secrets.baseline"
PRE_COMMIT_CONFIG_NAME = ".pre-commit-config.yaml"
DETECT_SECRETS = b"detect-secrets"
INSTALLED_DIR_NAME = "scripts"

# --- Text -----------------------------------------------------------------------------------------------------------
TEXT_ENCODING = "utf-8"
#: Git's bytes as text: a byte that is not UTF-8 keeps its value as a lone surrogate, so the value still names its path.
VALUE_DECODE_ERRORS = "surrogateescape"
ERRORS_DECODE_ERRORS = "replace"
#: Standard output and standard error never fail on a character the console cannot encode.
STREAM_ERRORS = "backslashreplace"
LINE_END = "\n"
WHITESPACE = (" ", "\t")

# --- The lines (design C2, the table of forms) ----------------------------------------------------------------------
LINE_SET = "core.hooksPath: set the local value to .githooks"
LINE_REPLACING = "{line}, replacing the {scope} value {value}"
LINE_SYSTEM_NOTE = "note: the system core.hooksPath {value} no longer applies to this clone"
LINE_BASELINE_NOTE = (
    "note: .secrets.baseline is missing and .pre-commit-config.yaml runs detect-secrets: "
    "detect-secrets scan > .secrets.baseline"
)
LINE_NO_COMMIT = "core.hooksPath: left untouched: this is a no-commit install (#179)"
MESSAGE_NO_HOOKS = "{path} is not a directory"
MESSAGE_STILL = "core.hooksPath is still {value} from the {scope} scope"
MESSAGE_OUTRANKS = ", which outranks the local .githooks"
MESSAGE_UNSET_AFTER_WRITE = f"{STEP_READ} lists no value after {STEP_WRITE}"
MESSAGE_WRITE_FAILED = f"{STEP_WRITE} failed: {{reason}}"
MESSAGE_RECORD = "{path} is not a readable install-mode record: {problem}"
SESSION_REPAIRED = "GIT HOOKS: set the local core.hooksPath to .githooks"
SESSION_NO_VALUE = f"{SESSION_REPAIRED}; no value was set"
SESSION_FAILED = "GIT HOOKS NOT ENABLED: {reason}. Run: {command}"
SETUP_COMMAND_IN_TOP = f"python {INSTALLED_DIR_NAME}/{PROGRAM}"
SETUP_COMMAND_ELSEWHERE = "python {path}"
QUOTED = '"{text}"'
OPTION_SESSION_START = "--session-start"
DEST_SESSION_START = "session_start"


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
    """`git config --local core.hooksPath .githooks` exited non-zero; the message holds git's error (AC-2.2)."""


class NotEffectiveError(SetupHooksError):
    """After the write, the effective value still does not resolve to `.githooks`: a scope that outranks the local one
    holds another value (AC-1.4, DL-006). The message names that value and its scope."""

    def stderr_line(self) -> str:
        return f"{self.message}{MESSAGE_OUTRANKS}"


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


class LocalGit:
    """git run from `root` with an argument list and no shell, its standard input closed, each call bounded by
    `GIT_TIMEOUT_SECONDS`, in the environment of `local_git_env`."""

    def __init__(self, *, root: Path) -> None:
        self.root = root

    def run(self, *, step: str, arguments: Sequence[str]) -> GitReply:
        """One call; a git that cannot start or does not finish raises `SetupHooksError` naming `step`."""
        try:
            completed = subprocess.run(  # nosec B603  # git with a fixed argv, no shell
                args=[GIT_PROGRAM, *arguments],
                cwd=str(self.root),
                env=local_git_env(),
                capture_output=True,
                stdin=subprocess.DEVNULL,
                check=False,
                timeout=GIT_TIMEOUT_SECONDS,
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


def resolves(*, top: Path, value: Optional[str]) -> bool:
    """Whether `value`, read from the work tree's top level `top` (where git runs hooks, githooks), names that work
    tree's own `.githooks`: False for None and where `<top>/.githooks` is not a directory, else the resolved paths
    compared as `Path` values, which ignore case on Windows. A value no path can be made of names no directory."""
    hooks = top / HOOKS_DIR_NAME
    if value is None or not hooks.is_dir():
        return False
    try:
        return (top / value).resolve() == hooks.resolve()
    except (OSError, RuntimeError, ValueError):
        return False


def _value_of(*, scoped: Optional[ScopedValue]) -> Optional[str]:
    return None if scoped is None else scoped.value


# --- The install mode (design C2 `no_commit`; install_mode.py's reader) ---------------------------------------------


def _record_document(*, data: bytes, path: Path) -> object:
    """The record's bytes parsed as UTF-8 JSON; a refusal names the record and never chains the decode error."""
    try:
        text = data.decode(encoding=TEXT_ENCODING)
    except UnicodeDecodeError:
        raise ModeRecordError(message=MESSAGE_RECORD.format(path=path, problem="not UTF-8 text")) from None
    try:
        return json.loads(s=text)
    except json.JSONDecodeError as error:
        problem = f"not valid JSON: {error.msg} at line {error.lineno}, column {error.colno}"
    except (ValueError, RecursionError) as error:
        problem = f"not valid JSON: {type(error).__name__}"
    raise ModeRecordError(message=MESSAGE_RECORD.format(path=path, problem=problem))


def recorded_mode(*, common: Path) -> Optional[str]:
    """The `mode` of `<common>/framework-install-mode.json`; None when there is no record. A record that cannot be
    read, is not UTF-8 JSON, is not an object, or whose `mode` is not one of `MODES` raises `ModeRecordError`."""
    path = common / RECORD_FILENAME
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as error:
        problem = f"it cannot be read: {_reason(error=error)}"
        raise ModeRecordError(message=MESSAGE_RECORD.format(path=path, problem=problem)) from None
    document = _record_document(data=data, path=path)
    if not isinstance(document, dict):
        raise ModeRecordError(message=MESSAGE_RECORD.format(path=path, problem="it holds no JSON object"))
    mode = document.get(FIELD_MODE)
    if not isinstance(mode, str) or mode not in MODES:
        problem = f"its {FIELD_MODE} must be one of {', '.join(MODES)}, not {mode!r}"
        raise ModeRecordError(message=MESSAGE_RECORD.format(path=path, problem=problem))
    return mode


def no_commit(*, common: Path) -> bool:
    """Whether the clone whose git common directory is `common` is a no-commit install (UB-10, DL-003): False with no
    record, else the record's `mode == "no-commit"`, every other member ignored."""
    return recorded_mode(common=common) == MODE_NO_COMMIT


# --- The setup step (design C2 `enable`) ----------------------------------------------------------------------------


@dataclass(frozen=True)
class EnableResult:
    """What `enable` did: `skipped` on a no-commit install; else the value it replaced (the effective value before the
    write, when that did not resolve), the system-scope value of the listing, and whether `.secrets.baseline` is
    missing while `.pre-commit-config.yaml` names `detect-secrets`."""

    skipped: bool
    replaced: Optional[ScopedValue] = None
    system_value: Optional[str] = None
    baseline_missing: bool = False


def _hooks_directory(*, root: Path) -> Path:
    """`<root>/.githooks`; where it is not a directory, `NoHooksDirectoryError` naming it (UB-8)."""
    hooks = root / HOOKS_DIR_NAME
    if not hooks.is_dir():
        raise NoHooksDirectoryError(message=MESSAGE_NO_HOOKS.format(path=hooks))
    return hooks


def write_local(*, git: GitRunner) -> None:
    """The one write: `git config --local core.hooksPath .githooks` (AC-1.3, UB-6); a non-zero exit raises
    `GitWriteError` with git's error."""
    answer = git.run(step=STEP_WRITE, arguments=WRITE_HOOKS_PATH)
    if answer.returncode != GIT_SUCCESS:
        reason = answer.errors or f"exit status {answer.returncode}"
        raise GitWriteError(message=MESSAGE_WRITE_FAILED.format(reason=reason))


def _write_and_verify(*, root: Path, git: GitRunner) -> None:
    """The write, then the value read back: one that does not resolve raises `NotEffectiveError` naming the value and
    its scope (AC-1.4, AC-2.2, DL-006)."""
    write_local(git=git)
    after = effective(git=git)
    if after is None:
        raise SetupHooksError(message=MESSAGE_UNSET_AFTER_WRITE)
    if not resolves(top=root, value=after.value):
        raise NotEffectiveError(message=MESSAGE_STILL.format(value=after.value, scope=after.scope))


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


def enable(*, root: Path, git: GitRunner) -> EnableResult:
    """The setup step proper in the work tree whose top level is `root` (design C2 `enable`, in its order): the common
    directory; a no-commit install returns `skipped` and writes nothing (UB-10); no `.githooks` raises (UB-8); the
    listing; the one write (AC-1.3); the value read back, which must resolve (AC-1.4); the execute bits where
    `os.name != "nt"` (UB-7); then what was replaced and the notes' conditions (UB-8)."""
    if no_commit(common=common_dir(root=root, git=git)):
        return EnableResult(skipped=True)
    hooks = _hooks_directory(root=root)
    values = listing(git=git)
    before = values[-1] if values else None
    _write_and_verify(root=root, git=git)
    if os.name != WINDOWS_OS_NAME:
        _add_execute_bits(hooks=hooks)
    return EnableResult(
        skipped=False,
        replaced=None if resolves(top=root, value=_value_of(scoped=before)) else before,
        system_value=_system_value(values=values),
        baseline_missing=baseline_missing(root=root),
    )


def _replacing(*, line: str, replaced: Optional[ScopedValue]) -> str:
    """`line`, naming the scope and value it replaced when it replaced one."""
    if replaced is None:
        return line
    return LINE_REPLACING.format(line=line, scope=replaced.scope, value=replaced.value)


def command_lines(*, result: EnableResult) -> List[str]:
    """The command line's lines on standard output for `result` (design C2, the table of forms)."""
    if result.skipped:
        return [LINE_NO_COMMIT]
    lines = [_replacing(line=LINE_SET, replaced=result.replaced)]
    if result.system_value is not None:
        lines.append(LINE_SYSTEM_NOTE.format(value=result.system_value))
    if result.baseline_missing:
        lines.append(LINE_BASELINE_NOTE)
    return lines


# --- The gate's form (design C2 `session_start`) --------------------------------------------------------------------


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


def _repair(*, root: Path, git: GitRunner) -> Optional[str]:
    """Steps 3 to 7: None where the effective value already resolves (AC-2.3); else no `.githooks` raises (UB-8), the
    write and the read-back (AC-2.1, AC-2.2), and the repaired line, naming what it replaced."""
    before = effective(git=git)
    if resolves(top=root, value=_value_of(scoped=before)):
        return None
    _hooks_directory(root=root)
    _write_and_verify(root=root, git=git)
    return SESSION_NO_VALUE if before is None else _replacing(line=SESSION_REPAIRED, replaced=before)


def session_start(*, cwd: Path, git: GitRunner) -> int:
    """The gate's form in `cwd` (design C2 `session_start`, in its order), returning its exit status: 3 and nothing
    printed where `cwd` is not the top level of a work tree (UB-11) or the install is no-commit (UB-10); 0 and nothing
    printed where the value resolves (AC-2.3); 0 and the repaired line (AC-2.1); 1 and the one failure line naming the
    setup command (AC-2.2, UB-8). It never changes an executable bit or prints a note."""
    try:
        top = work_tree_top(git=git)
    except NotAWorkTreeError:
        return EXIT_NOT_JUDGED
    except SetupHooksError as error:
        return _session_failure(reason=error.message, command=setup_command(top=None))
    if top.resolve() != cwd.resolve():
        return EXIT_NOT_JUDGED
    try:
        if no_commit(common=common_dir(root=cwd, git=git)):
            return EXIT_NOT_JUDGED
        line = _repair(root=cwd, git=git)
    except SetupHooksError as error:
        return _session_failure(reason=error.message, command=setup_command(top=cwd))
    if line is not None:
        _emit(text=line)
    return EXIT_OK


# --- The command line -----------------------------------------------------------------------------------------------


def _reconfigure_streams() -> None:
    """Standard output and standard error write a character the console cannot encode as an escape."""
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors=STREAM_ERRORS)


def _setup(*, cwd: Path) -> int:
    """The command line's setup step at the top level of the work tree holding `cwd`: its lines on standard output and
    0, or the reason on standard error and 1."""
    try:
        top = work_tree_top(git=LocalGit(root=cwd))
        result = enable(root=top, git=LocalGit(root=top))
    except SetupHooksError as error:
        logger.error("%s", error.stderr_line())
        return EXIT_ERROR
    for line in command_lines(result=result):
        _emit(text=line)
    return EXIT_OK


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROGRAM, description="Point this clone's local core.hooksPath at the tracked hooks in .githooks."
    )
    parser.add_argument(
        OPTION_SESSION_START,
        dest=DEST_SESSION_START,
        action="store_true",
        help="the session-start gate's form: judge from the top level only, print at most one line",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run from the working directory: the setup step, or with `--session-start` the gate's form (see EXIT CODES)."""
    arguments = _parser().parse_args(args=None if argv is None else list(argv))
    _reconfigure_streams()
    cwd = Path.cwd()
    if arguments.session_start:
        return session_start(cwd=cwd, git=LocalGit(root=cwd))
    return _setup(cwd=cwd)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
