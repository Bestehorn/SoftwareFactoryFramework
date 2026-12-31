"""The git hook program of issue #209, design C1: ``templates/githooks/pre-commit`` and ``templates/githooks/pre-push``
held to the clauses of design § Correctness Properties for AC-3.1, AC-3.4, UB-1, UB-2, UB-4 and UB-6.

The static rows read the two templates. They are byte-identical, parse with ``ast.parse(..., feature_version=(3, 9))``
and import only the standard library, checked as ``test/test_toolchain_manifest.py``
``test_the_tool_imports_only_the_standard_library`` checks it (AC-3.1). Their first line is ``#!/usr/bin/env ``
followed by ``GIT_HOOK_INTERPRETER``, read from ``src/hooks/gate_git_hooks.py`` loaded by path with ``src/hooks/`` first
on ``sys.path`` (restored after, as is the ``hooklib`` entry of ``sys.modules``), once an assertion found the file
(AC-3.4).

The hook rows run real ``git commit --allow-empty`` and ``git push`` with ``-c core.hooksPath=<a copy of the
templates>``. A layout's ``venv/`` holds copies of the recording launcher of ``test/git_hook_stubs.py`` (loaded by path,
as its docstring asks; ``copy_tools``): each run of a copy appends its program and arguments to ``calls.log`` of the
recording venv, built once per module, and exits with the status the row sets. A row compares the calls recorded with
the calls design C1 names, each call's directory and last argument (a path in every call the hooks make) resolved. A
row about another hook name renames a copy to ``commit-msg``, which ``git commit`` runs. The pre-push row with a large
standard input (UB-2) starts the hook directly under the interpreter that runs this suite and writes through
``Popen.stdin`` on a thread bounded by the child timeout, so an ``OSError`` of that write fails the row; ``communicate``
would swallow it (CPython bpo-19612).

Isolation (design § Testing Strategy): this host's system config sets ``core.hooksPath`` and the temporary directory
lies inside a work tree. Every hook row therefore points ``GIT_CONFIG_SYSTEM`` and ``GIT_CONFIG_GLOBAL`` at empty files
of its own under ``tmp_path``, sets ``GIT_CEILING_DIRECTORIES`` to ``tmp_path.parent`` and removes
``GIT_CONFIG_NOSYSTEM``, through ``pytest.MonkeyPatch``. Every child gets this process's environment less any other
``GIT_`` variable, the project-dir variables and ``PYTHONPATH``; the fixture's own git commands pass
``-c core.hooksPath=<an empty directory>`` and the identity options of ``test/test_framework_root_agreement.py``.

The UB rows hold the program to the behaviour of the bash hooks it replaces (design C1 keeps every message and stream),
so the bash hooks meet most of them as well; the pre-push remedy line (design C1, AC-4.2) and the standard input written
to the hook as a Python program are what the bash hooks do not meet.

CI runs this module on Linux; its Windows rows run in the local paired run on Windows.

Run: ``python scripts/run_tests.py test/test_git_hooks.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import ast
import functools
import importlib.util
import os
import shutil
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import IO, Dict, List, Mapping, Optional, Sequence, Tuple

import pytest

REPOSITORY = Path(__file__).resolve().parents[1]
STUBS_PATH = Path(__file__).resolve().parent / "git_hook_stubs.py"
STUBS_MODULE = "git_hooks_test_stubs"
HOOKS_SOURCE = REPOSITORY / "src" / "hooks"
GATE_PATH = HOOKS_SOURCE / "gate_git_hooks.py"
GATE_MODULE = "git_hooks_test_gate"
#: The name the gates import their library by.
LIBRARY_IMPORT_NAME = "hooklib"
NAME_GIT_HOOK_INTERPRETER = "GIT_HOOK_INTERPRETER"
GIT_HOOKS_SOURCE = REPOSITORY / "templates" / "githooks"
PRE_COMMIT_HOOK = "pre-commit"
PRE_PUSH_HOOK = "pre-push"
GIT_HOOK_NAMES = (PRE_COMMIT_HOOK, PRE_PUSH_HOOK)
#: A hook name the program does not serve, run by `git commit` after the message is written.
OTHER_HOOK_NAME = "commit-msg"
ATTRIBUTE_FILE = "__file__"

# --- The templates (design C1 "Form") -------------------------------------------------------------------------------

TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
ASCII = "ascii"
LINE_END = b"\n"
SHEBANG_PREFIX = "#!/usr/bin/env "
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
PRE_COMMIT_CONFIG = ".pre-commit-config.yaml"
CONFIG_TEXT = "repos: []\n"
RUNNER_RELATIVE = Path("scripts") / "run_tests.py"
RUNNER_TEXT = "# A stand-in for scripts/run_tests.py: the recording python only records its path.\n"
OUTAGE_MARKER_NAME = "ci-outage-mode"
OUTAGE_MARKER_LINE = "declared by test_git_hooks.py for a pre-push row"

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

#: A recorded call: the directory holding the copy's venv, its program, its arguments but the last, the last resolved.
CallKey = Tuple[Path, str, Tuple[str, ...], Optional[Path]]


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


def loaded_from_hooks_source(*, module: object) -> bool:
    location = getattr(module, ATTRIBUTE_FILE, None)
    return isinstance(location, str) and Path(location).resolve().parent == HOOKS_SOURCE


def load_gate() -> ModuleType:
    """``src/hooks/gate_git_hooks.py`` loaded by path with ``src/hooks/`` first on ``sys.path`` for its ``import
    hooklib``. ``sys.path`` and the ``hooklib`` entry of ``sys.modules`` are restored after, and every module the load
    added from ``src/hooks/`` is dropped, so a library another test imported is neither used here nor replaced."""
    assert GATE_PATH.is_file(), (
        f"{GATE_PATH} does not exist: the session-start gate that defines {NAME_GIT_HOOK_INTERPRETER} is not written "
        "yet (issue #209, design C4)"
    )
    saved_path = list(sys.path)
    saved_library = sys.modules.pop(LIBRARY_IMPORT_NAME, None)
    before = set(sys.modules)
    sys.path.insert(0, str(HOOKS_SOURCE))
    try:
        spec = importlib.util.spec_from_file_location(name=GATE_MODULE, location=GATE_PATH)
        assert spec is not None and spec.loader is not None, f"{GATE_PATH} cannot be loaded"
        gate = importlib.util.module_from_spec(spec=spec)
        sys.modules[GATE_MODULE] = gate
        spec.loader.exec_module(module=gate)
    finally:
        added = [name for name in sys.modules if name not in before]
        for name in added:
            if name == GATE_MODULE or loaded_from_hooks_source(module=sys.modules.get(name)):
                sys.modules.pop(name, None)
        if saved_library is not None:
            sys.modules[LIBRARY_IMPORT_NAME] = saved_library
        sys.path[:] = saved_path
    return gate


def hook_interpreter() -> str:
    """``gate_git_hooks.GIT_HOOK_INTERPRETER``, the one definition of the hook interpreter's name (AC-3.4)."""
    gate = load_gate()
    assert hasattr(gate, NAME_GIT_HOOK_INTERPRETER), f"gate_git_hooks defines no {NAME_GIT_HOOK_INTERPRETER}"
    value = getattr(gate, NAME_GIT_HOOK_INTERPRETER)
    assert isinstance(value, str) and value, f"{NAME_GIT_HOOK_INTERPRETER} is {value!r}, not an interpreter's name"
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


def ref_lines(*, size: int) -> bytes:
    """A pre-push standard input of at least ``size`` bytes, one ref per line."""
    lines: List[str] = []
    total = 0
    while total < size:
        line = REF_LINE.format(index=len(lines), local=LOCAL_OBJECT, remote=REMOTE_OBJECT)
        lines.append(line)
        total += len(line)
    return "".join(lines).encode(encoding=ASCII)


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
    that input, whether the write outlived its bound, and both streams."""

    argv: Tuple[str, ...]
    returncode: int
    write_errors: Tuple[str, ...]
    stalled: bool
    output: str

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


# --- The git world of one row ---------------------------------------------------------------------------------------


class World:
    """One hook row's git world under ``base``: its system and global config files, an empty hooks directory for the
    fixture's own git commands, a copy of the templates, and the recording venv whose ``calls.log`` it empties."""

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
        the suite would point git elsewhere), the project-dir variables and ``PYTHONPATH``, then the isolation."""
        inherited = {
            name: value
            for name, value in os.environ.items()
            if not name.upper().startswith(GIT_VARIABLE_PREFIX) and name.upper() not in REMOVED_VARIABLES
        }
        return {**inherited, **self.variables()}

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
    ) -> Path:
        """A main checkout with no record: one commit, a ``.pre-commit-config.yaml`` of its own, and in its ``venv/``
        a copy of the recording launcher for each of ``programs``, exiting with ``statuses``."""
        path = self.base / PROJECT_DIR_NAME
        path.mkdir()
        self.git_ok(cwd=path, args=INIT)
        self.git_ok(cwd=path, args=(*EMPTY_COMMIT, BASE_MESSAGE))
        write_file(path=path / PRE_COMMIT_CONFIG, data=CONFIG_TEXT.encode(encoding=TEXT_ENCODING))
        if programs:
            stubs().copy_tools(venv=self.recording, root=path, programs=programs, statuses=statuses)
        return path

    def linked_worktree(self, *, checkout: Path) -> Path:
        """A linked worktree of ``checkout`` on a new branch, in a directory beside it."""
        path = self.base / LINKED_DIR_NAME
        self.git_ok(cwd=checkout, args=(*WORKTREE_ADD, LINKED_BRANCH, path.as_posix()))
        assert (path / GIT_DIR_NAME).is_file(), f"{path} holds no .git file: it is no linked worktree"
        return path

    def remote(self) -> Path:
        """A bare repository to push to."""
        path = self.base / REMOTE_DIR_NAME
        path.mkdir()
        self.git_ok(cwd=path, args=INIT_BARE)
        return path

    def commit(self, *, cwd: Path, hooks: Optional[Path] = None) -> subprocess.CompletedProcess[str]:
        """The judged ``git commit --allow-empty`` from ``cwd`` with the copy of the templates, or ``hooks``."""
        return self.run_git(cwd=cwd, args=(*EMPTY_COMMIT, JUDGED_MESSAGE), hooks=self.hooks if hooks is None else hooks)

    def push(self, *, cwd: Path, remote: Path) -> subprocess.CompletedProcess[str]:
        """The judged ``git push <remote> HEAD:refs/heads/main`` from ``cwd`` with the copy of the templates."""
        return self.run_git(cwd=cwd, args=(PUSH, remote.as_posix(), PUSH_REFSPEC), hooks=self.hooks)

    def calls(self) -> List[CallKey]:
        """Every run of a copied launcher since this row began, in order."""
        recorded = stubs().recorded_calls(venv=self.recording)
        return [call_key(directory=call.directory, program=call.program, arguments=call.arguments) for call in recorded]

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
        output = "".join(
            path.read_bytes().decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
            for path in (stdout_path, stderr_path)
        )
        return FedRun(argv=argv, returncode=returncode, write_errors=tuple(errors), stalled=stalled, output=output)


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


# --- AC-3.1: one Python 3.9 standard-library program in two byte-identical files ------------------------------------


def test_both_templates_are_byte_identical() -> None:
    """AC-3.1, design C1: ``pre-commit`` and ``pre-push`` are one program in two files, so they hold the same bytes."""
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
def test_a_copy_under_another_name_exits_1_naming_itself(source_name: str, world: World) -> None:
    """AC-3.1, design C1: the program takes its stage from its own file name. A copy named ``commit-msg`` refuses the
    commit git runs it for, naming itself, with no tool started; started directly, it exits 1 naming itself."""
    checkout = world.checkout()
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


# --- AC-3.4: the first line starts the interpreter the gate judges --------------------------------------------------


@pytest.mark.parametrize(argnames="name", argvalues=GIT_HOOK_NAMES)
def test_the_first_line_starts_the_hook_interpreter(name: str) -> None:
    """AC-3.4: the first line of each template, up to its line feed, is ``#!/usr/bin/env `` followed by
    ``gate_git_hooks.GIT_HOOK_INTERPRETER``."""
    interpreter = hook_interpreter()

    first_line = template(name=name).read_bytes().partition(LINE_END)[0]

    expected = f"{SHEBANG_PREFIX}{interpreter}".encode(encoding=ASCII)
    assert first_line == expected, f"the first line of {name} is {first_line!r}, not {expected!r}"


# --- UB-1: the pre-commit stage from the venv's pre-commit ----------------------------------------------------------


def test_pre_commit_runs_the_stage_with_the_venv_pre_commit(world: World) -> None:
    """UB-1: the commit runs ``run --hook-stage pre-commit --config <work tree>/.pre-commit-config.yaml`` from the
    root's ``venv/Scripts/pre-commit.exe`` on Windows, where ``copy_tools`` puts it, and from ``venv/bin/pre-commit``
    elsewhere, where no ``venv/Scripts/pre-commit.exe`` exists; the commit goes through."""
    checkout = world.checkout()

    completed = world.commit(cwd=checkout)

    expected = [stage_call(root=checkout, stage=PRE_COMMIT_STAGE, config=checkout / PRE_COMMIT_CONFIG)]
    calls = world.calls()
    assert calls == expected, f"the hook made the calls {calls}, not {expected}; {outcome(completed=completed)}"
    assert completed.returncode == EXIT_OK, outcome(completed=completed)


def test_pre_commit_takes_venv_scripts_pre_commit_exe_before_venv_bin_pre_commit(world: World) -> None:
    """UB-1: with both ``venv/Scripts/pre-commit.exe`` (the recording launcher) and ``venv/bin/pre-commit`` (a decoy no
    one can start) in the root's venv, on every platform, the hook runs the first and the commit goes through."""
    checkout = world.checkout(programs=())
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


def test_pre_push_reads_a_standard_input_larger_than_a_pipe_buffer(world: World) -> None:
    """UB-2: pre-push started with a standard input larger than any pipe buffer, written through ``Popen.stdin`` and
    closed, takes all of it with no ``OSError`` on the writer's side, runs the type check, and exits 0."""
    checkout = world.checkout()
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
def test_pre_push_runs_the_type_check_and_the_suite_only_under_the_outage_marker(row: PushRow, world: World) -> None:
    """UB-2: the push runs ``run --hook-stage pre-push --all-files --config <config>`` and fails when it fails; with no
    ``<common>/ci-outage-mode`` it calls no runner; with the marker it runs ``<root>/scripts/run_tests.py`` with the
    venv's ``python``, and a missing runner or a failing run fails the push."""
    checkout = world.checkout(statuses=dict(row.statuses))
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


def test_no_venv_pre_commit_fails_the_commit(world: World) -> None:
    """UB-4: with no ``pre-commit`` in the root's venv the commit fails with the bash hook's error and remedy, and no
    tool is started."""
    checkout = world.checkout(programs=(PROGRAM_PYTHON,))

    completed = world.commit(cwd=checkout)

    shown = outcome(completed=completed)
    assert completed.returncode != EXIT_OK, f"the commit went through with no venv pre-commit: {shown}"
    assert world.calls() == [], f"a tool was started: {world.calls()}; {shown}"
    text = output_of(completed=completed)
    missing = [fragment for fragment in (TEXT_NO_PRE_COMMIT, TEXT_VENV_REMEDY) if fragment not in text]
    assert not missing, f"the output does not hold {missing}: {shown}"


def test_no_venv_python_fails_the_push(world: World) -> None:
    """UB-4: with no ``python`` in the root's venv the push fails naming the missing interpreter, and no tool is
    started."""
    checkout = world.checkout(programs=(PROGRAM_PRE_COMMIT,))
    remote = world.remote()

    completed = world.push(cwd=checkout, remote=remote)

    shown = outcome(completed=completed)
    assert completed.returncode != EXIT_OK, f"the push went through with no venv python: {shown}"
    assert world.calls() == [], f"a tool was started: {world.calls()}; {shown}"
    assert TEXT_NO_PYTHON in output_of(completed=completed), f"the output does not name the interpreter: {shown}"


def test_venv_python_without_pre_commit_warns_and_skips_the_type_check(world: World) -> None:
    """UB-4, design C1, AC-4.2: with ``python`` but no ``pre-commit`` in the root's venv, the push prints the warning,
    whose remedy line is ``Run: pip install -e '.[dev]'`` and names no setup script, records no stage call, and goes
    through."""
    checkout = world.checkout(programs=(PROGRAM_PYTHON,))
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


def test_a_linked_worktree_with_no_record_runs_the_main_checkouts_venv(world: World) -> None:
    """UB-6: a commit in a linked worktree of a clone with no ``framework-root.json`` runs the pre-commit stage of the
    main checkout's venv, with the linked worktree's own config, and goes through."""
    main = world.checkout()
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
