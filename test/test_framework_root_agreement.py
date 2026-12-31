"""The launcher, both framework-root resolvers and the git hooks agree on every layout and every root record (issue
#182, AC-1.1, AC-2.4, AC-3.2, AC-3.3, AC-4.3, UB-5; design D1, D3, D4, D6, D10; issue #209, UB-3, UB-5, design C1).

One file, ``framework-root.json`` in a clone's git common directory, names the framework root (design D1). Four readers
interpret it, each with its own copy of the grammar: ``hooks.LAUNCHER``, before any library loads (D6); the hook
runtime's ``hooklib.framework_root`` (D4); the scripts' ``framework_settings.framework_roots`` (D3); and
``templates/githooks/pre-commit`` and ``templates/githooks/pre-push`` (D10). This module holds them to the same answers.

The layout table (``LAYOUT_ROWS``) builds, under ``tmp_path``, a framework root ``root`` and the directory every reader
is given: a directory with no ``.git``, a main checkout without and with a record, a linked worktree whose record is in
the main checkout's common directory, a subdirectory of a configured checkout, and a main checkout whose record is not
usable in each way D1 names. The root holds a stub dispatcher that prints its own path, the recording ``pre-commit`` and
``python`` that ``git_hook_stubs.copy_tools`` copies into its venv at the paths the git hooks test (copies of a launcher
pip generated, so the hooks start them with no shell, as design C1 starts its tools; each prints the directory that
holds the venv, its program name and its arguments), ``scripts/run_tests.py`` and a ``.pre-commit-config.yaml``; every
directory a reader is given holds a stub dispatcher too, and a checkout without a record holds the recording tools in
its own venv, so each reader's choice is visible. Each reader is judged on its own:

* ``hooklib.framework_root`` returns the usable root, else the directory it is given (a record that is not usable
  reads as no record, AC-3.3);
* ``framework_settings.framework_roots`` returns the root, the target and the record, or raises ``FrameworkRootError``,
  a ``SettingsError`` whose details name the record;
* the launcher (``python -I -X utf8 -c LAUNCHER pre-tool-use`` with ``CLAUDE_PROJECT_DIR`` set in the child's
  environment only) starts the dispatcher of the root or of the directory, or exits 1 naming the record on standard
  error with no dispatcher started (AC-1.1, AC-3.3);
* ``pre-commit`` (a copy of ``templates/githooks/`` run by ``git commit --allow-empty``) runs the stub ``pre-commit``
  of the root's venv with ``--config <work tree>/.pre-commit-config.yaml`` when the work tree holds that file, else
  ``--config <root>/.pre-commit-config.yaml``, or refuses naming the record with no stub run (AC-2.4, AC-3.2, UB-3).

Three pre-push rows push to a bare repository of their own with ``ci-outage-mode`` in the target's common directory:
two with a usable record, whose stub ``pre-commit`` gets the work tree's config when the work tree holds one, else the
root's, and whose stub ``python`` gets the root's ``scripts/run_tests.py`` (AC-2.4, UB-3, UB-5), and one whose record
names a missing directory, which refuses naming the record (AC-3.2).

The properties (AC-4.3) draw record texts: D1's tokens with ASCII and non-ASCII whitespace, CR and LF, the backslash and
the byte-order mark around and inside them, and a value that is an existing directory other than the checkout, one with
a part ending in a space or a period, a ``.`` part, a missing one, a relative one or the other platform's absolute form.
The launcher and both resolvers agree on every example; ``pre-commit`` agrees with them on a bounded number. Each
property builds its layout once per module (``agreement_layout``, module-scoped), because Hypothesis refuses a
function-scoped fixture such as ``tmp_path`` in the signature of a ``@given`` test.

Loading: ``src/hooks/hooklib.py`` (registered under a name of its own, which its dataclasses need) and
``src/payload/scripts/framework_settings.py`` (without a ``sys.modules`` entry, as its own suite loads it) are loaded by
path inside each test body; ``LAUNCHER`` and ``INTERPRETER_FLAGS`` are read from ``src/hooks/hooks.py`` loaded by path
with ``src/hooks/`` first on ``sys.path``, which is restored after, as is the ``hooklib`` entry of ``sys.modules``. A
new name is read only after an ``assert hasattr`` naming it, so before the change a row fails on an assertion, never on
collection. ``test/git_hook_stubs.py`` is loaded by path without a ``sys.modules`` entry; its recording venv
(``recorder``, module-scoped, as ``python -m venv`` is the slow step) is built once per module.

Git: every call passes ``-C`` and the identity options of ``UpdateProject.identity`` in
``src/payload/test/test_framework_update_check_e2e.py`` (hooks off, a fixed user, no signing); only the commit and the
push that judge a git hook add a later ``-c core.hooksPath=<the copy>``. Every call runs with ``GIT_CONFIG_SYSTEM``
and ``GIT_CONFIG_GLOBAL`` naming empty files of the layout's own and ``GIT_CEILING_DIRECTORIES`` naming the parent of
the layout's base (``tmp_path.parent`` for a row), set in the child's environment only, so neither this machine's
configuration nor a repository above the layout reaches git or the hooks it runs. The record a git hook names is
compared in the forms a Python reader prints, its native text and its ``/`` form: the hooks are Python programs that
join git's common directory to the working directory git gives them (design C1), so no shell's ``pwd`` form is
admitted.

CI runs this module on Linux; its Windows rows run in the local paired run on Windows.

Run: ``python scripts/run_tests.py test/test_framework_root_agreement.py``
"""

from __future__ import annotations

import functools
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Dict, List, Optional, Sequence, Tuple, Union

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

REPOSITORY = Path(__file__).resolve().parents[1]
HOOKS_SOURCE = REPOSITORY / "src" / "hooks"
HOOKLIB_PATH = HOOKS_SOURCE / "hooklib.py"
DISPATCHER_PATH = HOOKS_SOURCE / "hooks.py"
ACCESSOR_PATH = REPOSITORY / "src" / "payload" / "scripts" / "framework_settings.py"
GIT_HOOKS_SOURCE = REPOSITORY / "templates" / "githooks"
PRE_COMMIT_HOOK = "pre-commit"
PRE_PUSH_HOOK = "pre-push"
GIT_HOOK_NAMES = (PRE_COMMIT_HOOK, PRE_PUSH_HOOK)
STUBS_PATH = Path(__file__).resolve().parent / "git_hook_stubs.py"
WINDOWS = os.name == "nt"

# --- Loading the readers --------------------------------------------------------------------------------------------

HOOKLIB_MODULE = "framework_root_agreement_hooklib"
ACCESSOR_MODULE = "framework_root_agreement_settings"
DISPATCHER_MODULE = "framework_root_agreement_hooks"
STUBS_MODULE = "framework_root_agreement_git_hook_stubs"
NAME_RECORDING_VENV = "recording_venv"
NAME_COPY_TOOLS = "copy_tools"
#: The name `hooks.py` imports its library by.
LIBRARY_IMPORT_NAME = "hooklib"
NAME_FRAMEWORK_ROOT = "framework_root"
NAME_ROOT_RECORD_FILENAME = "ROOT_RECORD_FILENAME"
NAME_FRAMEWORK_ROOTS = "framework_roots"
NAME_FRAMEWORK_ROOT_ERROR = "FrameworkRootError"
NAME_SETTINGS_ERROR = "SettingsError"
NAME_ROOT_RECORD_FILE_NAME = "ROOT_RECORD_FILE_NAME"
NAME_DETAILS = "details"
NAME_LAUNCHER = "LAUNCHER"
NAME_INTERPRETER_FLAGS = "INTERPRETER_FLAGS"

# --- The record (design D1) -----------------------------------------------------------------------------------------

RECORD_FILE_NAME = "framework-root.json"
RECORD_MEMBER = "root"
EXTRA_MEMBER = "mode"
EXTRA_VALUE = "companion"
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
BYTE_ORDER_MARK = "\ufeff"
LINE_FEED = "\n"
CARRIAGE_RETURN_LINE_FEED = "\r\n"
TAB = "\t"
SPACE = " "
PERIOD = "."
TILDE = "~"
QUOTE = '"'
BACKSLASH = "\\"
OPEN_BRACE = "{"
CLOSE_BRACE = "}"
COLON = ":"
SLASH = "/"
JSON_ESCAPED_SLASH = "\\/"
CURRENT_PART = "."
PARENT_PART = ".."
#: The drive the other platform's absolute form starts with on POSIX.
OTHER_PLATFORM_DRIVE = "C:"

# --- The layouts ----------------------------------------------------------------------------------------------------

ROOT_DIR_NAME = "root"
TARGET_DIR_NAME = "target"
LINKED_DIR_NAME = "linked"
LINKED_BRANCH = "linked-worktree"
PLAIN_DIR_NAME = "plain"
SUBDIRECTORY_NAME = "sub"
NO_HOOKS_DIR_NAME = "no-hooks"
SYSTEM_CONFIG_NAME = "system.gitconfig"
GLOBAL_CONFIG_NAME = "global.gitconfig"
RECORDER_DIR_NAME = "recorder"
HOOKS_COPY_DIR_NAME = "githooks-copy"
REMOTE_DIR_NAME = "remote.git"
MISSING_DIR_NAME = "missing"
INNER_PERIOD_PART = "inner."
LEAF_DIR_NAME = "leaf"
GIT_DIR_NAME = ".git"
DISPATCHER_RELATIVE = Path(".claude") / "hooks" / "hooks.py"
#: `<directory>/.claude/hooks/hooks.py`: the directory is the dispatcher's third parent.
DISPATCHER_DEPTH = 2
PRE_COMMIT_CONFIG = ".pre-commit-config.yaml"
CONFIG_TEXT = "repos: []\n"
RUNNER_RELATIVE = Path("scripts") / "run_tests.py"
RUNNER_TEXT = "# The framework root's stand-in for scripts/run_tests.py: the stub interpreter only records its path.\n"
OUTAGE_MARKER_NAME = "ci-outage-mode"
OUTAGE_MARKER_TEXT = "declared by test_framework_root_agreement.py\n"
OUTAGE_ACTIVE = "CI-OUTAGE MODE is ACTIVE"
EXECUTABLE_MODE = 0o755

# --- The stubs ------------------------------------------------------------------------------------------------------

PROGRAM_PRE_COMMIT = "pre-commit"
PROGRAM_PYTHON = "python"
#: The lines a run of a recording tool (`git_hook_stubs.copy_tools`) prints: `STUB|<the directory that holds its
#: venv>|<program>`, `ARG|<argument>` for each argument, `END|`; it exits 0, as no row sets a status.
STUB_PREFIX = "STUB|"
ARGUMENT_PREFIX = "ARG|"
END_LINE = "END|"
FIELD_SEPARATOR = "|"
#: A stub dispatcher: it prints its own path, which `runpy.run_path` gives it as `__file__`.
DISPATCHER_STUB_TEXT = "import sys\nsys.stdout.write(__file__ + '\\n')\n"

# --- Git ------------------------------------------------------------------------------------------------------------

GIT_PROGRAM = "git"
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
BASE_COMMIT_MESSAGE = "base"
JUDGED_COMMIT_MESSAGE = "judged by the pre-commit hook"
WORKTREE_ADD = ("worktree", "add", "-b")
SHOW_TOPLEVEL = ("rev-parse", "--show-toplevel")
PUSH = "push"
PUSH_REFSPEC = f"HEAD:refs/heads/{TRUNK}"
PRE_COMMIT_ARGUMENTS = ("run", "--hook-stage", "pre-commit", "--config")
PRE_PUSH_ARGUMENTS = ("run", "--hook-stage", "pre-push", "--all-files", "--config")

# --- Child processes ------------------------------------------------------------------------------------------------

PYTHON_COMMAND_FLAG = "-c"
LAUNCH_EVENT = "pre-tool-use"
PROJECT_DIR_VARIABLE = "CLAUDE_PROJECT_DIR"
GIT_VARIABLE_PREFIX = "GIT_"
#: Git's isolation (git-scm.com/docs/git, ENVIRONMENT): the system and global files it reads instead of this
#: machine's, and a directory it does not search above for a repository.
CONFIG_SYSTEM_VARIABLE = "GIT_CONFIG_SYSTEM"
CONFIG_GLOBAL_VARIABLE = "GIT_CONFIG_GLOBAL"
CEILING_VARIABLE = "GIT_CEILING_DIRECTORIES"
REMOVED_VARIABLES = frozenset({"CLAUDE_PROJECT_DIR", "KIRO_PROJECT_DIR", "PYTHONPATH"})
CHILD_TIMEOUT_SECONDS = 120
EXIT_OK = 0
#: `sys.exit(<message>)` prints the message to standard error and exits 1 (docs.python.org/3/library/sys.html).
EXIT_LAUNCHER_REFUSED = 1

# --- The answers ----------------------------------------------------------------------------------------------------

ANSWER_ROOT = "the framework root"
ANSWER_PROJECT = "the directory given"
ANSWER_UNUSABLE = "not usable"
NOT_JUDGED = "not judged"
NOT_USABLE = "not usable"
UNEXPECTED = "unexpected:"
READER_HOOK_RUNTIME = "hooklib.framework_root"
READER_SCRIPTS = "framework_settings.framework_roots"
READER_LAUNCHER = "hooks.LAUNCHER"
READER_PRE_COMMIT = "pre-commit"

PLACE_NO_GIT = "a directory with no .git"
PLACE_MAIN = "a main checkout"
PLACE_LINKED = "a linked worktree"
PLACE_SUBDIRECTORY = "a subdirectory of a main checkout"

RECORD_NONE = "no record"
RECORD_DIRECTORY = "a directory"
RECORD_USABLE = "a usable root"
RECORD_MISSING = "a missing directory"
RECORD_RELATIVE = "a relative value"
RECORD_OTHER_PLATFORM = "the other platform's absolute form"
RECORD_ESCAPED = "a JSON escape"
RECORD_EXTRA_MEMBER = "an extra member"
RECORD_NOT_JSON = "not JSON"
RECORD_BYTE_ORDER_MARK = "a byte-order mark"
RECORD_SPACED = "spaced, with a line end"
RECORD_LAST_SPACE = "a last part ending in a space"
RECORD_LAST_PERIOD = "a last part ending in a period"
RECORD_INNER_PERIOD = "an inner part ending in a period"

VALUE_EXISTING = "an existing directory"
VALUE_LAST_SPACE = "its last part ends in a space"
VALUE_LAST_PERIOD = "its last part ends in a period"
VALUE_INNER_PERIOD = "an inner part ends in a period"
VALUE_DOT_PART = "a . part"
VALUE_MISSING = "a missing directory"
VALUE_RELATIVE = "a relative path"
VALUE_OTHER_PLATFORM = "the other platform's absolute form"
VALUE_KINDS = (
    VALUE_EXISTING,
    VALUE_LAST_SPACE,
    VALUE_LAST_PERIOD,
    VALUE_INNER_PERIOD,
    VALUE_DOT_PART,
    VALUE_MISSING,
    VALUE_RELATIVE,
    VALUE_OTHER_PLATFORM,
)
#: The record kinds whose text is `json.dumps({"root": <the value of that kind>})`.
DUMPED_VALUE_OF = {
    RECORD_USABLE: VALUE_EXISTING,
    RECORD_MISSING: VALUE_MISSING,
    RECORD_RELATIVE: VALUE_RELATIVE,
    RECORD_OTHER_PLATFORM: VALUE_OTHER_PLATFORM,
    RECORD_LAST_SPACE: VALUE_LAST_SPACE,
    RECORD_LAST_PERIOD: VALUE_LAST_PERIOD,
    RECORD_INNER_PERIOD: VALUE_INNER_PERIOD,
}

Answer = Union[Path, str]


@dataclass(frozen=True)
class Row:
    """One layout of the table: where the directory the readers are given lies, what its clone's record holds, what
    the launcher and both resolvers answer (``readers``), what ``pre-commit`` answers (``hook``), and whether the work
    tree holds a ``.pre-commit-config.yaml`` of its own."""

    place: str
    record: str
    readers: str
    hook: str
    work_tree_config: bool


@dataclass(frozen=True)
class GitSetting:
    """What every git call of a layout runs with: the empty hooks directory the identity options name, the empty
    system and global configuration files of the layout's own, and the ceiling git searches no higher than for a
    repository (the parent of the layout's base: ``tmp_path.parent`` for a row)."""

    no_hooks: Path
    system_config: Path
    global_config: Path
    ceiling: Path

    def environment(self) -> Dict[str, str]:
        """A git child's environment: ``child_environment``, then git's isolation, in the child's environment only."""
        return {
            **child_environment(),
            CONFIG_SYSTEM_VARIABLE: str(self.system_config),
            CONFIG_GLOBAL_VARIABLE: str(self.global_config),
            CEILING_VARIABLE: str(self.ceiling),
        }


@dataclass(frozen=True)
class Layout:
    """A built layout: the directory every reader is given, the top of its work tree (None with no ``.git``), the
    framework root, the record's path in the clone's common directory (None with no ``.git``), the copy of the git
    hooks and what the layout's git calls run with."""

    project: Path
    work_tree: Optional[Path]
    root: Path
    record: Optional[Path]
    hooks: Path
    git: GitSetting


@dataclass(frozen=True)
class StubCall:
    """One run of a venv stub: the directory it was written into, its program name and its arguments."""

    directory: str
    program: str
    arguments: Tuple[str, ...]

    def key(self) -> Tuple[Path, str, Tuple[str, ...], Optional[Path]]:
        """The call with its directory and its last argument, a path in every call the hooks make, resolved."""
        last = Path(self.arguments[-1]).resolve() if self.arguments else None
        return Path(self.directory).resolve(), self.program, self.arguments[:-1], last


@dataclass(frozen=True)
class Resolvers:
    """The two resolvers' modules, each checked for the names this module reads."""

    hook_runtime: ModuleType
    scripts: ModuleType


@dataclass(frozen=True)
class RecordDraw:
    """One drawn record: the kind of its value, the texts around D1's tokens (before ``{``, after ``{``, after the
    member, after ``:``, after the value, after ``}``), and a text put inside the member and inside the value."""

    kind: str
    around: Tuple[str, ...]
    member_noise: str
    member_at: int
    value_noise: str
    value_at: int


# --- Loading --------------------------------------------------------------------------------------------------------


def load_by_path(*, path: Path, name: str, register: bool) -> ModuleType:
    """The module at ``path`` loaded afresh as ``name``; registered in ``sys.modules`` before it runs when asked."""
    assert path.is_file(), f"{path} does not exist"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"{path} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    if register:
        sys.modules[name] = module
    spec.loader.exec_module(module=module)
    return module


@functools.lru_cache(maxsize=1)
def load_hooklib() -> ModuleType:
    """``src/hooks/hooklib.py``, loaded by path once per process under a name of its own."""
    return load_by_path(path=HOOKLIB_PATH, name=HOOKLIB_MODULE, register=True)


@functools.lru_cache(maxsize=1)
def load_accessor() -> ModuleType:
    """``src/payload/scripts/framework_settings.py``, loaded by path once per process with no ``sys.modules`` entry."""
    return load_by_path(path=ACCESSOR_PATH, name=ACCESSOR_MODULE, register=False)


@functools.lru_cache(maxsize=1)
def launch_form() -> Tuple[str, Tuple[str, ...]]:
    """``hooks.LAUNCHER`` and ``hooks.INTERPRETER_FLAGS`` from ``src/hooks/hooks.py``, loaded by path with
    ``src/hooks/`` first on ``sys.path`` for its ``import hooklib``; ``sys.path`` and the ``hooklib`` entry of
    ``sys.modules`` are restored after, so a library another test imported is neither used here nor replaced."""
    saved_path = list(sys.path)
    saved_library = sys.modules.pop(LIBRARY_IMPORT_NAME, None)
    sys.path.insert(0, str(HOOKS_SOURCE))
    try:
        dispatcher = load_by_path(path=DISPATCHER_PATH, name=DISPATCHER_MODULE, register=True)
    finally:
        for name in (LIBRARY_IMPORT_NAME, DISPATCHER_MODULE):
            sys.modules.pop(name, None)
        if saved_library is not None:
            sys.modules[LIBRARY_IMPORT_NAME] = saved_library
        sys.path[:] = saved_path
    for name in (NAME_LAUNCHER, NAME_INTERPRETER_FLAGS):
        assert hasattr(dispatcher, name), f"hooks defines no {name}"
    return str(dispatcher.LAUNCHER), tuple(dispatcher.INTERPRETER_FLAGS)


def hook_runtime() -> ModuleType:
    """The hook runtime's library, checked for its resolver (design D4)."""
    lib = load_hooklib()
    assert hasattr(lib, NAME_FRAMEWORK_ROOT), f"hooklib defines no {NAME_FRAMEWORK_ROOT} (design D4)"
    return lib


def scripts_resolver() -> ModuleType:
    """The settings accessor, checked for the scripts' resolver and its error (design D3)."""
    accessor = load_accessor()
    for name in (NAME_FRAMEWORK_ROOTS, NAME_FRAMEWORK_ROOT_ERROR):
        assert hasattr(accessor, name), f"framework_settings defines no {name} (design D3)"
    return accessor


def resolvers() -> Resolvers:
    return Resolvers(hook_runtime=hook_runtime(), scripts=scripts_resolver())


@functools.lru_cache(maxsize=1)
def load_stubs() -> ModuleType:
    """``test/git_hook_stubs.py``, loaded by path once per process with no ``sys.modules`` entry, checked for the
    recording venv and the copying of its tools (issue #209, design § Testing Strategy, "Helper")."""
    stubs = load_by_path(path=STUBS_PATH, name=STUBS_MODULE, register=False)
    for name in (NAME_RECORDING_VENV, NAME_COPY_TOOLS):
        assert hasattr(stubs, name), f"git_hook_stubs defines no {name}"
    return stubs


# --- Child processes ------------------------------------------------------------------------------------------------


def child_environment() -> Dict[str, str]:
    """This process's environment without any ``GIT_`` variable, the project-dir variables and ``PYTHONPATH``: a
    ``GIT_DIR`` set by a hook that runs the suite would point a child's git at that hook's repository."""
    return {
        name: value
        for name, value in os.environ.items()
        if not name.upper().startswith(GIT_VARIABLE_PREFIX) and name.upper() not in REMOVED_VARIABLES
    }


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


def identity(*, no_hooks: Path) -> List[str]:
    """``UpdateProject.identity``'s options: hooks off (an empty hooks directory), a fixed user, no signing."""
    options = (f"{HOOKS_PATH_SETTING}={no_hooks.as_posix()}", *IDENTITY_SETTINGS)
    return [part for option in options for part in (CONFIG_FLAG, option)]


def run_git(
    *, repository: Path, git: GitSetting, args: Sequence[str], hooks: Optional[Path] = None
) -> subprocess.CompletedProcess[str]:
    """``git -C <repository> <identity> [-c core.hooksPath=<hooks>] <args>`` with git's isolation: hooks on only when
    ``hooks`` is given."""
    argv = [GIT_PROGRAM, DIRECTORY_FLAG, repository.as_posix(), *identity(no_hooks=git.no_hooks)]
    if hooks is not None:
        argv.extend((CONFIG_FLAG, f"{HOOKS_PATH_SETTING}={hooks.as_posix()}"))
    return run_bounded(argv=[*argv, *args], cwd=repository, environment=git.environment())


def git_ok(*, repository: Path, git: GitSetting, args: Sequence[str]) -> str:
    """One git command of a layout, hooks off; a failure is an assertion that names it."""
    completed = run_git(repository=repository, git=git, args=args)
    assert completed.returncode == EXIT_OK, (
        f"git {' '.join(args)} in {repository} failed; {outcome(completed=completed)}"
    )
    return completed.stdout


def run_launcher(*, layout: Layout) -> subprocess.CompletedProcess[str]:
    """The launcher as a hook registration runs it, with ``CLAUDE_PROJECT_DIR`` the layout's directory in the child's
    environment only, from that directory."""
    launcher, flags = launch_form()
    environment = child_environment()
    environment[PROJECT_DIR_VARIABLE] = str(layout.project)
    argv = [sys.executable, *flags, PYTHON_COMMAND_FLAG, launcher, LAUNCH_EVENT]
    return run_bounded(argv=argv, cwd=layout.project, environment=environment)


def commit_with_hooks(*, layout: Layout) -> subprocess.CompletedProcess[str]:
    """``git commit --allow-empty`` from the layout's directory with the copy of the git hooks: ``pre-commit`` runs."""
    return run_git(
        repository=layout.project,
        git=layout.git,
        hooks=layout.hooks,
        args=(*EMPTY_COMMIT, JUDGED_COMMIT_MESSAGE),
    )


def push_with_hooks(*, layout: Layout, remote: Path) -> subprocess.CompletedProcess[str]:
    """``git push <remote> HEAD:refs/heads/main`` with the copy of the git hooks: ``pre-push`` runs."""
    return run_git(
        repository=layout.project,
        git=layout.git,
        hooks=layout.hooks,
        args=(PUSH, remote.as_posix(), PUSH_REFSPEC),
    )


# --- Building a layout ----------------------------------------------------------------------------------------------


def write_file(*, path: Path, text: str) -> None:
    """``text`` written to ``path`` as UTF-8 with its line feeds unchanged, its parents made."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=text.encode(encoding=TEXT_ENCODING))


def write_dispatcher_stub(*, directory: Path) -> None:
    write_file(path=directory / DISPATCHER_RELATIVE, text=DISPATCHER_STUB_TEXT)


def write_venv_stubs(*, directory: Path, recorder: Path) -> None:
    """The recording ``pre-commit`` and ``python``, copies of the launcher of the recording venv ``recorder``
    (``git_hook_stubs.copy_tools``), at the venv paths the git hooks test on this platform under ``directory``."""
    load_stubs().copy_tools(venv=recorder, root=directory)


def is_record_text(*, text: str) -> bool:
    """Whether ``text`` can be a record's value as D1 admits it: printable ASCII, no double quote, no backslash."""
    return all(SPACE <= character <= TILDE for character in text) and QUOTE not in text and BACKSLASH not in text


def make_root(*, directory: Path, recorder: Path) -> Path:
    """The framework root: a stub dispatcher, the recording tools in its venv, ``scripts/run_tests.py`` and a
    pre-commit config."""
    directory.mkdir()
    assert is_record_text(text=directory.as_posix()), f"{directory} cannot be named by a record (design D1)"
    write_dispatcher_stub(directory=directory)
    write_venv_stubs(directory=directory, recorder=recorder)
    write_file(path=directory / RUNNER_RELATIVE, text=RUNNER_TEXT)
    write_file(path=directory / PRE_COMMIT_CONFIG, text=CONFIG_TEXT)
    return directory


def make_git_setting(*, base: Path) -> GitSetting:
    """The empty hooks directory and the empty system and global configuration files under ``base``, and the parent
    of ``base`` as git's ceiling."""
    no_hooks = base / NO_HOOKS_DIR_NAME
    no_hooks.mkdir()
    setting = GitSetting(
        no_hooks=no_hooks,
        system_config=base / SYSTEM_CONFIG_NAME,
        global_config=base / GLOBAL_CONFIG_NAME,
        ceiling=base.parent,
    )
    for config in (setting.system_config, setting.global_config):
        write_file(path=config, text="")
    return setting


def copy_git_hooks(*, destination: Path) -> Path:
    """A copy of ``templates/githooks/``, each hook with its execute bit."""
    destination.mkdir()
    for name in GIT_HOOK_NAMES:
        source = GIT_HOOKS_SOURCE / name
        assert source.is_file(), f"{source} does not exist"
        copied = destination / name
        shutil.copyfile(src=source, dst=copied)
        os.chmod(path=copied, mode=EXECUTABLE_MODE)
    return destination


def part_rule_values(*, root: Path) -> Dict[str, str]:
    """The values with a part ending in a space or a period. Each names an existing directory once
    ``make_part_rule_directories`` ran: on POSIX a directory of its own, on Windows the one its trimming leaves."""
    existing = root.as_posix()
    return {
        VALUE_LAST_SPACE: f"{existing}{SPACE}",
        VALUE_LAST_PERIOD: f"{existing}{PERIOD}",
        VALUE_INNER_PERIOD: f"{root.parent.as_posix()}/{INNER_PERIOD_PART}/{LEAF_DIR_NAME}",
    }


def make_part_rule_directories(*, root: Path) -> None:
    for value in part_rule_values(root=root).values():
        directory = Path(value)
        directory.mkdir(parents=True, exist_ok=True)
        assert directory.is_dir(), f"{value!r} names no directory"


def other_platform_form(*, root: Path) -> str:
    """The root in the other platform's absolute form: on Windows without its drive (``/Users/...``, which names the
    root from a working directory on its drive), on POSIX behind a drive letter."""
    existing = root.as_posix()
    if WINDOWS:
        return existing[len(root.drive) :]
    return f"{OTHER_PLATFORM_DRIVE}{existing}"


def value_text(*, kind: str, root: Path) -> str:
    """The record value of ``kind`` for a root that is a sibling of the checkout."""
    texts = {
        VALUE_EXISTING: root.as_posix(),
        VALUE_DOT_PART: f"{root.parent.as_posix()}/{CURRENT_PART}/{root.name}",
        VALUE_MISSING: f"{root.parent.as_posix()}/{MISSING_DIR_NAME}",
        VALUE_RELATIVE: f"{PARENT_PART}/{root.name}",
        VALUE_OTHER_PLATFORM: other_platform_form(root=root),
        **part_rule_values(root=root),
    }
    return texts[kind]


def dumped(*, value: str) -> str:
    """The record as D1's writer gives it: ``json.dumps({"root": value})``."""
    return json.dumps(obj={RECORD_MEMBER: value})


def record_text(*, kind: str, root: Path) -> str:
    """The text of a record of ``kind``."""
    if kind in DUMPED_VALUE_OF:
        return dumped(value=value_text(kind=DUMPED_VALUE_OF[kind], root=root))
    existing = root.as_posix()
    escaped = existing.replace(SLASH, JSON_ESCAPED_SLASH)
    texts = {
        RECORD_ESCAPED: f'{{"{RECORD_MEMBER}": "{escaped}"}}',
        RECORD_EXTRA_MEMBER: json.dumps(obj={RECORD_MEMBER: existing, EXTRA_MEMBER: EXTRA_VALUE}),
        RECORD_NOT_JSON: f"{existing}{LINE_FEED}",
        RECORD_BYTE_ORDER_MARK: f"{BYTE_ORDER_MARK}{dumped(value=existing)}",
        RECORD_SPACED: f'{{ "{RECORD_MEMBER}" : "{existing}" }}{LINE_FEED}',
    }
    return texts[kind]


def write_record(*, kind: str, record: Path, root: Path) -> None:
    if kind == RECORD_NONE:
        return
    if kind == RECORD_DIRECTORY:
        record.mkdir()
        return
    write_file(path=record, text=record_text(kind=kind, root=root))


def place_project(*, place: str, checkout: Path, git: GitSetting) -> Tuple[Path, Path]:
    """The directory the readers are given and the top of its work tree, for a checkout's ``place``."""
    if place == PLACE_LINKED:
        linked = checkout.parent / LINKED_DIR_NAME
        git_ok(repository=checkout, git=git, args=(*EMPTY_COMMIT, BASE_COMMIT_MESSAGE))
        git_ok(repository=checkout, git=git, args=(*WORKTREE_ADD, LINKED_BRANCH, linked.as_posix()))
        write_dispatcher_stub(directory=linked)
        return linked, linked
    if place == PLACE_SUBDIRECTORY:
        subdirectory = checkout / SUBDIRECTORY_NAME
        write_dispatcher_stub(directory=subdirectory)
        return subdirectory, checkout
    return checkout, checkout


def build(*, base: Path, row: Row, recorder: Path) -> Layout:
    """The layout of ``row`` under ``base``: ``root``, the hooks copy, and the directory the readers are given, the
    recording venv ``recorder`` lending each venv its tools. A checkout without a record holds the recording tools; one
    with a record does not, so a git hook that ignores the record refuses naming the checkout's venv."""
    assert shutil.which(cmd=GIT_PROGRAM) is not None, "git is not on PATH"
    root = make_root(directory=base / ROOT_DIR_NAME, recorder=recorder)
    make_part_rule_directories(root=root)
    git = make_git_setting(base=base)
    hooks = copy_git_hooks(destination=base / HOOKS_COPY_DIR_NAME)
    if row.place == PLACE_NO_GIT:
        plain = base / PLAIN_DIR_NAME
        write_dispatcher_stub(directory=plain)
        return Layout(project=plain, work_tree=None, root=root, record=None, hooks=hooks, git=git)
    checkout = base / TARGET_DIR_NAME
    checkout.mkdir()
    git_ok(repository=checkout, git=git, args=INIT)
    write_dispatcher_stub(directory=checkout)
    project, work_tree = place_project(place=row.place, checkout=checkout, git=git)
    record = checkout / GIT_DIR_NAME / RECORD_FILE_NAME
    write_record(kind=row.record, record=record, root=root)
    if row.record == RECORD_NONE:
        write_venv_stubs(directory=checkout, recorder=recorder)
    if row.work_tree_config:
        write_file(path=work_tree / PRE_COMMIT_CONFIG, text=CONFIG_TEXT)
    return Layout(project=project, work_tree=work_tree, root=root, record=record, hooks=hooks, git=git)


@pytest.fixture(scope="module")
def recorder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The recording venv (``git_hook_stubs.recording_venv``) whose launcher every layout's venv holds copies of,
    built once per module because ``python -m venv`` is the slow step."""
    return Path(load_stubs().recording_venv(directory=tmp_path_factory.mktemp(basename=RECORDER_DIR_NAME)))


def work_tree_of(*, layout: Layout) -> Path:
    assert layout.work_tree is not None, f"{layout.project} is not in a checkout"
    return layout.work_tree


def record_of(*, layout: Layout) -> Path:
    assert layout.record is not None, f"{layout.project} is not in a checkout, so no record names its root"
    return layout.record


def described_record(*, layout: Layout) -> str:
    if layout.record is None or not layout.record.exists():
        return RECORD_NONE
    if layout.record.is_dir():
        return RECORD_DIRECTORY
    return repr(layout.record.read_bytes())


def expected_directory(*, answer: str, layout: Layout) -> Path:
    return layout.root if answer == ANSWER_ROOT else layout.project


# --- Reading what a reader chose ------------------------------------------------------------------------------------


def names_path(*, text: str, forms: Sequence[str]) -> bool:
    """Whether ``text`` holds any of ``forms`` of one path, ignoring case on Windows."""
    if WINDOWS:
        return any(form.casefold() in text.casefold() for form in forms)
    return any(form in text for form in forms)


def python_forms(*, path: Path) -> Tuple[str, str]:
    """``path`` as a Python reader names it: its native text and its ``/`` form."""
    return str(path), path.as_posix()


def hook_record_forms(*, layout: Layout) -> Tuple[str, ...]:
    """The record as a git hook names it, ``<common>/framework-root.json``, in the forms a Python reader prints it
    (design C1, UB-5: the hook joins the common directory git prints to the working directory git gives it, the top of
    the work tree): its native text and its ``/`` form, no shell's ``pwd`` form among them."""
    return python_forms(path=record_of(layout=layout))


def calls_in(*, text: str) -> List[StubCall]:
    """Every complete venv-stub run printed in ``text``."""
    calls: List[StubCall] = []
    head: Optional[Tuple[str, str]] = None
    arguments: List[str] = []
    for line in text.splitlines():
        if line.startswith(STUB_PREFIX):
            directory, _, program = line[len(STUB_PREFIX) :].partition(FIELD_SEPARATOR)
            head, arguments = (directory, program), []
        elif line.startswith(ARGUMENT_PREFIX):
            arguments.append(line[len(ARGUMENT_PREFIX) :])
        elif line == END_LINE and head is not None:
            calls.append(StubCall(directory=head[0], program=head[1], arguments=tuple(arguments)))
            head = None
    return calls


def stub_calls(*, completed: subprocess.CompletedProcess[str]) -> List[StubCall]:
    """The venv-stub runs a git command's hooks printed, on either stream (git may pass a hook's output to either)."""
    return [*calls_in(text=completed.stdout), *calls_in(text=completed.stderr)]


def hook_runtime_says(*, lib: ModuleType, layout: Layout) -> Answer:
    """``hooklib.framework_root``'s root, or ``NOT_USABLE`` when it returns the directory it was given."""
    found = Path(lib.framework_root(project_dir=layout.project, host=lib.CLAUDE)).resolve()
    return NOT_USABLE if found == layout.project.resolve() else found


def scripts_say(*, accessor: ModuleType, layout: Layout) -> Answer:
    """``framework_settings.framework_roots``' root, or ``NOT_USABLE`` when it raises ``FrameworkRootError``."""
    try:
        roots = accessor.framework_roots(start=layout.project, default=layout.project)
    except accessor.FrameworkRootError:
        return NOT_USABLE
    if roots.record is None:
        return f"{UNEXPECTED} framework_roots found no record and gave {roots.framework}"
    return Path(roots.framework).resolve()


def launcher_says(*, completed: subprocess.CompletedProcess[str], layout: Layout) -> Answer:
    """The directory whose dispatcher the launcher started, or ``NOT_USABLE`` when it exited 1 naming the record on
    standard error and started none."""
    printed = completed.stdout.strip()
    if completed.returncode == EXIT_OK and printed:
        return Path(printed).parents[DISPATCHER_DEPTH].resolve()
    refused = completed.returncode == EXIT_LAUNCHER_REFUSED and not printed
    if refused and names_path(text=completed.stderr, forms=python_forms(path=record_of(layout=layout))):
        return NOT_USABLE
    return f"{UNEXPECTED} {outcome(completed=completed)}"


def pre_commit_says(*, completed: subprocess.CompletedProcess[str], layout: Layout) -> Answer:
    """The directory whose stub ``pre-commit`` the hook ran, or ``NOT_USABLE`` when the commit was refused with a
    message naming the record and no stub ran."""
    calls = stub_calls(completed=completed)
    if completed.returncode == EXIT_OK and len(calls) == 1 and calls[0].program == PROGRAM_PRE_COMMIT:
        return Path(calls[0].directory).resolve()
    refused = completed.returncode != EXIT_OK and not calls
    if refused and names_path(text=completed.stdout + completed.stderr, forms=hook_record_forms(layout=layout)):
        return NOT_USABLE
    return f"{UNEXPECTED} {outcome(completed=completed)}"


def assert_hook_refused(*, completed: subprocess.CompletedProcess[str], layout: Layout) -> None:
    """A git hook refused: no stub ran, the git command failed, and its output names the record (AC-3.2)."""
    calls = stub_calls(completed=completed)
    record = record_of(layout=layout)
    assert not calls, f"record {described_record(layout=layout)}: a stub ran: {calls}; {outcome(completed=completed)}"
    assert completed.returncode != EXIT_OK, f"the hook let the command through; {outcome(completed=completed)}"
    forms = hook_record_forms(layout=layout)
    assert names_path(text=completed.stdout + completed.stderr, forms=forms), (
        f"the refusal does not name the record {record} in any of the forms {forms}; {outcome(completed=completed)}"
    )


def expected_pre_commit_call(*, row: Row, layout: Layout) -> StubCall:
    """The stub ``pre-commit`` run the row expects: the venv of the root (or of the checkout, with no record), and the
    work tree's config when it holds one, else the root's (AC-2.4, UB-3)."""
    assert row.work_tree_config or row.hook == ANSWER_ROOT, "a row without a record names the work tree's config"
    directory = layout.root if row.hook == ANSWER_ROOT else work_tree_of(layout=layout)
    return StubCall(
        directory=directory.as_posix(),
        program=PROGRAM_PRE_COMMIT,
        arguments=(*PRE_COMMIT_ARGUMENTS, expected_config(row=row, layout=layout)),
    )


def expected_config(*, row: Row, layout: Layout) -> str:
    """The config a git hook names for the row (UB-3): ``<top>/.pre-commit-config.yaml`` where the work tree holds
    one, ``<top>`` as ``git rev-parse --show-toplevel`` prints it, else ``<root>/.pre-commit-config.yaml``."""
    if row.work_tree_config:
        top = git_ok(repository=layout.project, git=layout.git, args=SHOW_TOPLEVEL).strip()
        return f"{top}/{PRE_COMMIT_CONFIG}"
    return f"{layout.root.as_posix()}/{PRE_COMMIT_CONFIG}"


def prepare_push(*, layout: Layout) -> Path:
    """One commit (hooks off), ``ci-outage-mode`` in the target's common directory, and a bare repository to push to."""
    git_ok(repository=layout.project, git=layout.git, args=(*EMPTY_COMMIT, BASE_COMMIT_MESSAGE))
    write_file(path=record_of(layout=layout).parent / OUTAGE_MARKER_NAME, text=OUTAGE_MARKER_TEXT)
    remote = layout.project.parent / REMOTE_DIR_NAME
    remote.mkdir()
    git_ok(repository=remote, git=layout.git, args=INIT_BARE)
    return remote


# --- The layout table -----------------------------------------------------------------------------------------------

LAYOUT_ROWS = (
    pytest.param(
        Row(place=PLACE_NO_GIT, record=RECORD_NONE, readers=ANSWER_PROJECT, hook=NOT_JUDGED, work_tree_config=False),
        id="no-dot-git",
    ),
    pytest.param(
        Row(place=PLACE_MAIN, record=RECORD_NONE, readers=ANSWER_PROJECT, hook=ANSWER_PROJECT, work_tree_config=True),
        id="main-checkout-without-record",
    ),
    pytest.param(
        Row(place=PLACE_MAIN, record=RECORD_USABLE, readers=ANSWER_ROOT, hook=ANSWER_ROOT, work_tree_config=True),
        id="main-checkout-with-usable-record",
    ),
    pytest.param(
        Row(place=PLACE_LINKED, record=RECORD_USABLE, readers=ANSWER_ROOT, hook=ANSWER_ROOT, work_tree_config=False),
        id="linked-worktree-record-in-common-directory",
    ),
    pytest.param(
        Row(
            place=PLACE_MAIN,
            record=RECORD_MISSING,
            readers=ANSWER_UNUSABLE,
            hook=ANSWER_UNUSABLE,
            work_tree_config=False,
        ),
        id="record-names-missing-directory",
    ),
    pytest.param(
        Row(
            place=PLACE_MAIN,
            record=RECORD_RELATIVE,
            readers=ANSWER_UNUSABLE,
            hook=ANSWER_UNUSABLE,
            work_tree_config=False,
        ),
        id="relative-value",
    ),
    pytest.param(
        Row(
            place=PLACE_MAIN,
            record=RECORD_OTHER_PLATFORM,
            readers=ANSWER_UNUSABLE,
            hook=ANSWER_UNUSABLE,
            work_tree_config=False,
        ),
        id="other-platform-absolute-form",
    ),
    pytest.param(
        Row(
            place=PLACE_MAIN,
            record=RECORD_ESCAPED,
            readers=ANSWER_UNUSABLE,
            hook=ANSWER_UNUSABLE,
            work_tree_config=False,
        ),
        id="escaped-value",
    ),
    pytest.param(
        Row(
            place=PLACE_MAIN,
            record=RECORD_EXTRA_MEMBER,
            readers=ANSWER_UNUSABLE,
            hook=ANSWER_UNUSABLE,
            work_tree_config=False,
        ),
        id="extra-member",
    ),
    pytest.param(
        Row(
            place=PLACE_MAIN,
            record=RECORD_NOT_JSON,
            readers=ANSWER_UNUSABLE,
            hook=ANSWER_UNUSABLE,
            work_tree_config=False,
        ),
        id="not-json",
    ),
    pytest.param(
        Row(
            place=PLACE_MAIN,
            record=RECORD_BYTE_ORDER_MARK,
            readers=ANSWER_UNUSABLE,
            hook=ANSWER_UNUSABLE,
            work_tree_config=False,
        ),
        id="byte-order-mark",
    ),
    pytest.param(
        Row(place=PLACE_MAIN, record=RECORD_SPACED, readers=ANSWER_ROOT, hook=ANSWER_ROOT, work_tree_config=False),
        id="spaced-with-line-end",
    ),
    pytest.param(
        Row(
            place=PLACE_MAIN,
            record=RECORD_DIRECTORY,
            readers=ANSWER_UNUSABLE,
            hook=ANSWER_UNUSABLE,
            work_tree_config=False,
        ),
        id="record-is-a-directory",
    ),
    pytest.param(
        Row(
            place=PLACE_MAIN,
            record=RECORD_LAST_SPACE,
            readers=ANSWER_UNUSABLE,
            hook=ANSWER_UNUSABLE,
            work_tree_config=False,
        ),
        id="last-part-ends-in-space",
    ),
    pytest.param(
        Row(
            place=PLACE_MAIN,
            record=RECORD_LAST_PERIOD,
            readers=ANSWER_UNUSABLE,
            hook=ANSWER_UNUSABLE,
            work_tree_config=False,
        ),
        id="last-part-ends-in-period",
    ),
    pytest.param(
        Row(
            place=PLACE_MAIN,
            record=RECORD_INNER_PERIOD,
            readers=ANSWER_UNUSABLE,
            hook=ANSWER_UNUSABLE,
            work_tree_config=False,
        ),
        id="inner-part-ends-in-period",
    ),
    pytest.param(
        Row(
            place=PLACE_SUBDIRECTORY,
            record=RECORD_USABLE,
            readers=ANSWER_PROJECT,
            hook=ANSWER_ROOT,
            work_tree_config=False,
        ),
        id="subdirectory-of-configured-checkout",
    ),
)
#: The rows a git hook can judge: every row with a ``.git``.
HOOK_ROWS = tuple(param for param in LAYOUT_ROWS if param.values[0].hook != NOT_JUDGED)


@pytest.mark.parametrize(argnames="row", argvalues=LAYOUT_ROWS)
def test_the_hook_runtime_resolver_returns_the_usable_root_else_the_directory(
    row: Row, tmp_path: Path, recorder: Path
) -> None:
    """AC-4.3, AC-3.3: ``hooklib.framework_root`` returns the usable root the record names, else the directory it is
    given; a record that is not usable reads as no record."""
    lib = hook_runtime()
    layout = build(base=tmp_path, row=row, recorder=recorder)

    found = lib.framework_root(project_dir=layout.project, host=lib.CLAUDE)

    expected = layout.root if row.readers == ANSWER_ROOT else layout.project
    assert Path(found).resolve() == expected.resolve(), (
        f"{row.place}, record {described_record(layout=layout)}: framework_root returned {found}, not {expected}"
    )


def assert_scripts_refuse(*, accessor: ModuleType, layout: Layout) -> None:
    """``framework_roots`` raises ``FrameworkRootError``, a ``SettingsError`` whose details name the record."""
    record = record_of(layout=layout)
    with pytest.raises(expected_exception=accessor.FrameworkRootError) as raised:
        accessor.framework_roots(start=layout.project, default=layout.project)
    assert isinstance(raised.value, accessor.SettingsError), f"{NAME_FRAMEWORK_ROOT_ERROR} is no {NAME_SETTINGS_ERROR}"
    details = " ".join(str(detail) for detail in getattr(raised.value, NAME_DETAILS, ()))
    assert names_path(text=f"{raised.value} {details}", forms=python_forms(path=record)), (
        f"the refusal does not name the record {record}: {raised.value!r}, details {details!r}"
    )


@pytest.mark.parametrize(argnames="row", argvalues=LAYOUT_ROWS)
def test_the_scripts_resolver_returns_the_usable_root_else_refuses(row: Row, tmp_path: Path, recorder: Path) -> None:
    """AC-4.3: ``framework_settings.framework_roots`` gives the usable root, the directory as the target and the
    record; with no record the default for both and no record; a record that is not usable raises
    ``FrameworkRootError`` naming the record."""
    accessor = scripts_resolver()
    layout = build(base=tmp_path, row=row, recorder=recorder)
    if row.readers == ANSWER_UNUSABLE:
        assert_scripts_refuse(accessor=accessor, layout=layout)
        return

    roots = accessor.framework_roots(start=layout.project, default=layout.project)

    shown = f"{row.place}, record {described_record(layout=layout)}: {roots!r}"
    expected = expected_directory(answer=row.readers, layout=layout)
    assert Path(roots.framework).resolve() == expected.resolve(), f"{shown}: the framework root is not {expected}"
    assert Path(roots.target).resolve() == layout.project.resolve(), f"{shown}: the target is not {layout.project}"
    if row.readers == ANSWER_ROOT:
        record = record_of(layout=layout)
        assert roots.record is not None and Path(roots.record).resolve() == record.resolve(), f"{shown}: not {record}"
    else:
        assert roots.record is None, f"{shown}: a directory that is not configured has no record"


@pytest.mark.parametrize(argnames="row", argvalues=LAYOUT_ROWS)
def test_the_launcher_starts_the_dispatcher_of_the_root_the_record_names(
    row: Row, tmp_path: Path, recorder: Path
) -> None:
    """AC-1.1, AC-3.3, AC-4.3: the launcher starts ``<root>/.claude/hooks/hooks.py`` for a usable root, the
    directory's own dispatcher when it is not configured, and for a record that is not usable exits 1 naming the
    record on standard error with no dispatcher started."""
    layout = build(base=tmp_path, row=row, recorder=recorder)

    completed = run_launcher(layout=layout)

    shown = f"{row.place}, record {described_record(layout=layout)}; {outcome(completed=completed)}"
    if row.readers == ANSWER_UNUSABLE:
        assert completed.returncode == EXIT_LAUNCHER_REFUSED, f"the launcher did not exit 1: {shown}"
        assert completed.stdout == "", f"a dispatcher ran: {shown}"
        record_forms = python_forms(path=record_of(layout=layout))
        assert names_path(text=completed.stderr, forms=record_forms), f"no record named: {shown}"
        return
    expected = expected_directory(answer=row.readers, layout=layout) / DISPATCHER_RELATIVE
    started = Path(completed.stdout.strip())
    assert completed.returncode == EXIT_OK, f"the launcher did not exit 0: {shown}"
    assert started.resolve() == expected.resolve(), f"the launcher started {started}, not {expected}: {shown}"


@pytest.mark.parametrize(argnames="row", argvalues=HOOK_ROWS)
def test_pre_commit_takes_the_venv_and_the_config_the_record_names(row: Row, tmp_path: Path, recorder: Path) -> None:
    """AC-2.4, AC-3.2, AC-4.3, UB-3, UB-5: ``pre-commit`` runs the root's venv with the work tree's config when it
    holds one, else the root's (from a subdirectory too, since git runs it from the top of the work tree); with no
    record the checkout's venv; a record that is not usable is refused, naming the record, with no stub run."""
    layout = build(base=tmp_path, row=row, recorder=recorder)

    completed = commit_with_hooks(layout=layout)

    if row.hook == ANSWER_UNUSABLE:
        assert_hook_refused(completed=completed, layout=layout)
        return
    expected = expected_pre_commit_call(row=row, layout=layout)
    calls = stub_calls(completed=completed)
    assert [call.key() for call in calls] == [expected.key()], (
        f"{row.place}, record {described_record(layout=layout)}: the hook ran {calls}, not [{expected}]; "
        f"{outcome(completed=completed)}"
    )
    assert completed.returncode == EXIT_OK, outcome(completed=completed)


PRE_PUSH_USABLE = Row(
    place=PLACE_MAIN, record=RECORD_USABLE, readers=ANSWER_ROOT, hook=ANSWER_ROOT, work_tree_config=False
)
PRE_PUSH_USABLE_WITH_WORK_TREE_CONFIG = Row(
    place=PLACE_MAIN, record=RECORD_USABLE, readers=ANSWER_ROOT, hook=ANSWER_ROOT, work_tree_config=True
)
PRE_PUSH_MISSING = Row(
    place=PLACE_MAIN, record=RECORD_MISSING, readers=ANSWER_UNUSABLE, hook=ANSWER_UNUSABLE, work_tree_config=False
)


def assert_outage_push(*, completed: subprocess.CompletedProcess[str], layout: Layout, config: str) -> None:
    """``pre-push`` reported ``CI-OUTAGE MODE is ACTIVE``, gave the root's stub ``pre-commit`` the pre-push stage
    with ``config`` and the root's stub ``python`` the root's ``scripts/run_tests.py``, and let the push through."""
    root = layout.root.as_posix()
    expected = [
        StubCall(
            directory=root,
            program=PROGRAM_PRE_COMMIT,
            arguments=(*PRE_PUSH_ARGUMENTS, config),
        ),
        StubCall(directory=root, program=PROGRAM_PYTHON, arguments=(f"{root}/{RUNNER_RELATIVE.as_posix()}",)),
    ]
    calls = stub_calls(completed=completed)
    assert [call.key() for call in calls] == [call.key() for call in expected], (
        f"the hook ran {calls}, not {expected}; {outcome(completed=completed)}"
    )
    assert OUTAGE_ACTIVE in completed.stdout + completed.stderr, outcome(completed=completed)
    assert completed.returncode == EXIT_OK, outcome(completed=completed)


def test_pre_push_in_outage_mode_takes_the_venv_config_and_runner_from_the_root(tmp_path: Path, recorder: Path) -> None:
    """AC-2.4, UB-3, UB-5: with ``ci-outage-mode`` in the target's common directory, no work-tree config and a usable
    record, ``pre-push`` reports ``CI-OUTAGE MODE is ACTIVE``, gives the root's stub ``pre-commit`` the root's config
    and the root's stub ``python`` the root's ``scripts/run_tests.py``."""
    layout = build(base=tmp_path, row=PRE_PUSH_USABLE, recorder=recorder)
    remote = prepare_push(layout=layout)

    completed = push_with_hooks(layout=layout, remote=remote)

    assert_outage_push(completed=completed, layout=layout, config=f"{layout.root.as_posix()}/{PRE_COMMIT_CONFIG}")


def test_pre_push_in_outage_mode_takes_the_work_tree_config_before_the_roots(tmp_path: Path, recorder: Path) -> None:
    """UB-3, UB-5: as above, but the work tree holds a ``.pre-commit-config.yaml``: ``pre-push`` gives the root's stub
    ``pre-commit`` that config (``<top>`` as ``git rev-parse --show-toplevel`` prints it), not the root's, and the
    root's stub ``python`` the root's ``scripts/run_tests.py``."""
    row = PRE_PUSH_USABLE_WITH_WORK_TREE_CONFIG
    layout = build(base=tmp_path, row=row, recorder=recorder)
    remote = prepare_push(layout=layout)

    completed = push_with_hooks(layout=layout, remote=remote)

    assert_outage_push(completed=completed, layout=layout, config=expected_config(row=row, layout=layout))


def test_pre_push_refuses_a_record_naming_a_missing_directory(tmp_path: Path, recorder: Path) -> None:
    """AC-3.2, UB-5: a record naming a missing directory makes ``pre-push`` refuse, naming the record, with no stub
    run."""
    layout = build(base=tmp_path, row=PRE_PUSH_MISSING, recorder=recorder)
    remote = prepare_push(layout=layout)

    completed = push_with_hooks(layout=layout, remote=remote)

    assert_hook_refused(completed=completed, layout=layout)


def test_both_resolvers_name_the_record_file_alike() -> None:
    """D1: ``hooklib.ROOT_RECORD_FILENAME`` is ``framework_settings.ROOT_RECORD_FILE_NAME``, the record's name."""
    lib = load_hooklib()
    accessor = load_accessor()
    assert hasattr(lib, NAME_ROOT_RECORD_FILENAME), f"hooklib defines no {NAME_ROOT_RECORD_FILENAME}"
    assert hasattr(accessor, NAME_ROOT_RECORD_FILE_NAME), f"framework_settings defines no {NAME_ROOT_RECORD_FILE_NAME}"
    assert lib.ROOT_RECORD_FILENAME == accessor.ROOT_RECORD_FILE_NAME == RECORD_FILE_NAME, (
        f"hooklib names {lib.ROOT_RECORD_FILENAME!r}, framework_settings {accessor.ROOT_RECORD_FILE_NAME!r}"
    )


# --- The properties (AC-4.3) ----------------------------------------------------------------------------------------

#: ASCII whitespace (space, tab, CR, LF, vertical tab, form feed), the backslash, non-ASCII whitespace (no-break space,
#: line separator, ideographic space) and the byte-order mark.
NOISE_CHARACTERS = (
    SPACE,
    TAB,
    "\r",
    LINE_FEED,
    "\x0b",
    "\x0c",
    BACKSLASH,
    "\u00a0",
    "\u2028",
    "\u3000",
    BYTE_ORDER_MARK,
)
NOISE_MAX_SIZE = 2
AROUND_SLOTS = 6
VALUE_POSITION_LIMIT = 512
#: The examples ``pre-commit`` is judged on: each is a commit through a git hook that starts a recording tool.
PRE_COMMIT_EXAMPLES = 12
NOISE = st.text(alphabet=st.sampled_from(elements=NOISE_CHARACTERS), max_size=NOISE_MAX_SIZE)
RECORD_DRAWS = st.builds(
    RecordDraw,
    kind=st.sampled_from(elements=VALUE_KINDS),
    around=st.tuples(*(NOISE for _ in range(AROUND_SLOTS))),
    member_noise=NOISE,
    member_at=st.integers(min_value=0, max_value=len(RECORD_MEMBER)),
    value_noise=NOISE,
    value_at=st.integers(min_value=0, max_value=VALUE_POSITION_LIMIT),
)
NO_NOISE = ("",) * AROUND_SLOTS
CLEAN_USABLE = RecordDraw(
    kind=VALUE_EXISTING, around=NO_NOISE, member_noise="", member_at=0, value_noise="", value_at=0
)
CLEAN_MISSING = RecordDraw(
    kind=VALUE_MISSING, around=NO_NOISE, member_noise="", member_at=0, value_noise="", value_at=0
)
SPACED_USABLE = RecordDraw(
    kind=VALUE_EXISTING,
    around=(SPACE, SPACE, SPACE, SPACE, SPACE, CARRIAGE_RETURN_LINE_FEED),
    member_noise="",
    member_at=0,
    value_noise="",
    value_at=0,
)
TAB_BEFORE_USABLE = RecordDraw(
    kind=VALUE_EXISTING, around=(TAB, "", "", "", "", ""), member_noise="", member_at=0, value_noise="", value_at=0
)
PROPERTY_ROW = Row(
    place=PLACE_MAIN, record=RECORD_USABLE, readers=ANSWER_ROOT, hook=ANSWER_ROOT, work_tree_config=False
)


@pytest.fixture(scope="module")
def agreement_layout(tmp_path_factory: pytest.TempPathFactory, recorder: Path) -> Layout:
    """One main checkout and its root, built once per module: each example rewrites the record."""
    return build(base=tmp_path_factory.mktemp(basename="agreement"), row=PROPERTY_ROW, recorder=recorder)


def inserted(*, text: str, piece: str, at: int) -> str:
    position = at % (len(text) + 1)
    return f"{text[:position]}{piece}{text[position:]}"


def write_drawn_record(*, draw: RecordDraw, layout: Layout) -> bytes:
    """The drawn record, written over the layout's record as UTF-8; its bytes."""
    value = inserted(text=value_text(kind=draw.kind, root=layout.root), piece=draw.value_noise, at=draw.value_at)
    member = inserted(text=RECORD_MEMBER, piece=draw.member_noise, at=draw.member_at)
    before_open, after_open, after_member, after_colon, after_value, after_close = draw.around
    parts = (
        before_open,
        OPEN_BRACE,
        after_open,
        QUOTE,
        member,
        QUOTE,
        after_member,
        COLON,
        after_colon,
        QUOTE,
        value,
        QUOTE,
        after_value,
        CLOSE_BRACE,
        after_close,
    )
    data = "".join(parts).encode(encoding=TEXT_ENCODING)
    record_of(layout=layout).write_bytes(data=data)
    return data


def known_answer(*, draw: RecordDraw, layout: Layout) -> Optional[Answer]:
    """The answer a record with no noise has: the root for an existing directory, else not usable; None otherwise."""
    if any(draw.around) or draw.member_noise or draw.value_noise:
        return None
    return layout.root.resolve() if draw.kind == VALUE_EXISTING else NOT_USABLE


def python_side_answers(*, found: Resolvers, layout: Layout) -> Dict[str, Answer]:
    """The answers of the launcher and both resolvers for the layout's directory and its current record."""
    return {
        READER_HOOK_RUNTIME: hook_runtime_says(lib=found.hook_runtime, layout=layout),
        READER_SCRIPTS: scripts_say(accessor=found.scripts, layout=layout),
        READER_LAUNCHER: launcher_says(completed=run_launcher(layout=layout), layout=layout),
    }


def assert_agreement(*, answers: Dict[str, Answer], record: bytes, draw: RecordDraw, layout: Layout) -> None:
    """Every reader gave the same answer, and a record with no noise got the answer it has."""
    assert len(set(answers.values())) == 1, f"the readers disagree on the record {record!r}: {answers}"
    known = known_answer(draw=draw, layout=layout)
    if known is not None:
        assert set(answers.values()) == {known}, f"the record {record!r} is {known}, not {answers}"


@settings(deadline=None)
@given(draw=RECORD_DRAWS)
@example(draw=CLEAN_USABLE)
@example(draw=CLEAN_MISSING)
@example(draw=SPACED_USABLE)
@example(draw=TAB_BEFORE_USABLE)
def test_the_launcher_and_both_resolvers_agree_on_any_record(agreement_layout: Layout, draw: RecordDraw) -> None:
    """AC-4.3: for any record text, the launcher, ``hooklib.framework_root`` and ``framework_settings.framework_roots``
    resolve the same framework root, or all find it not usable."""
    found = resolvers()
    record = write_drawn_record(draw=draw, layout=agreement_layout)

    answers = python_side_answers(found=found, layout=agreement_layout)

    assert_agreement(answers=answers, record=record, draw=draw, layout=agreement_layout)


@settings(deadline=None, max_examples=PRE_COMMIT_EXAMPLES)
@given(draw=RECORD_DRAWS)
@example(draw=CLEAN_USABLE)
@example(draw=CLEAN_MISSING)
def test_pre_commit_agrees_with_the_launcher_and_both_resolvers(agreement_layout: Layout, draw: RecordDraw) -> None:
    """AC-4.3, UB-5: on a bounded number of record texts, ``pre-commit`` resolves the root the launcher and both
    resolvers resolve, or refuses, naming the record, where they find it not usable."""
    found = resolvers()
    record = write_drawn_record(draw=draw, layout=agreement_layout)

    answers = python_side_answers(found=found, layout=agreement_layout)
    answers[READER_PRE_COMMIT] = pre_commit_says(
        completed=commit_with_hooks(layout=agreement_layout), layout=agreement_layout
    )

    assert_agreement(answers=answers, record=record, draw=draw, layout=agreement_layout)
