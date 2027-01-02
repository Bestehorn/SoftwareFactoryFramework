"""End-to-end check of the Python git hooks, enabled automatically (issue #209, ``tasks.md`` tasks 3.5 and F.1;
AC-5.1, AC-5.2 and AC-5.3, with AC-1.1 and AC-2.1; design § Testing Strategy "End to end" and § Correctness
Properties), its foreign hooks restated by issue #229 (``tasks.md`` task 3.4; design § Testing Strategy "Pins this
change restates or removes").

``test/e2e_installer/pytest.ini`` collects this module beside ``e2e_installer.py``; the default collection never does.
At import it loads two helper modules by path, each under a ``sys.modules`` key of this module's own:
``src/payload/test/test_framework_update_check_e2e.py`` (``child_environment``, ``UpdateProject.identity``, the bounds)
and ``test/git_hook_stubs.py`` (``recording_venv``, ``copy_tools``, ``recorded_calls``). It imports no framework
module: the installer and the dispatcher run as ``sys.executable`` children, and the constants the sequence needs are
read from their source files with ``ast``: ``hooks.LAUNCHER`` and ``hooks.INTERPRETER_FLAGS`` (the dispatcher's
launch), and ``setup_hooks.RECORD_KEY`` and ``setup_hooks.HOOK_COMMANDS`` (the tracked hooks' header, #229 design
§ The header). ``test/e2e_installer/e2e_hook_command.py`` loads this module by path and builds its world from it.

The world (``World``) is built once per module, lazily, by the first test that asks for it (``LazyWorld``), in a
directory of pytest's ``tmp_path_factory``:

* The isolation. ``system.gitconfig``, empty, and ``foreign.gitconfig``, which sets ``core.hooksPath`` to the
  absolute path, in forward slashes, of the world's ``foreign-hooks/`` (outside both clones), ``init.defaultBranch``
  and the user. Every child of the world gets them through its ``env`` argument as ``GIT_CONFIG_SYSTEM`` and
  ``GIT_CONFIG_GLOBAL``, beside ``child_environment()`` (this process's environment without any ``GIT_`` variable);
  neither this process's environment nor a shell's is ever set. ``foreign-hooks/pre-commit`` and ``pre-push`` start
  with the tracked hooks' first two lines (``header_lines``: ``#!/bin/sh``, then the line that ``exec``s the command
  the local ``setup_hooks.RECORD_KEY`` records, ``setup_hooks.HOOK_COMMANDS[0]`` where none is), built as
  ``test/test_git_hooks.py`` ``test_the_first_two_lines_are_the_header`` builds them; they are executable where
  ``os.name != "nt"``, append the directory they ran in to ``<hook>.marker`` beside themselves and exit 1. An absent
  marker therefore means git did not choose them.
* The framework, built as ``e2e_installer.py`` builds its own: the tracked files of ``clients/``, ``src/``,
  ``templates/`` and ``prompts/`` of this checkout (``git ls-files``), each CRLF read as LF, but with the shipped
  ``layout.json`` kept; committed in ``framework-work``, tagged ``v2000.01.01`` and pushed with ``main`` into a bare
  ``framework.git``, whose ``Path.as_uri()`` is the source.
* A bare ``remote.git``, and per clone a ``git_hook_stubs.recording_venv`` under ``recorders/``, whose launcher
  ``copy_tools`` copies as ``pre-commit`` and ``python`` into the clone's ``venv/``.

The sequence (``HooksSequence``):

1. Clone A (AC-5.1, AC-1.1): ``git clone`` of the empty remote; the fixture files ``.claude/README.md``, a
   ``.gitignore`` (``venv/``, ``__pycache__/``, ``tmp/``, ``.claude/agent-state/``, ``.claude/settings.local.json``)
   and a ``.gitattributes`` (``.githooks/** text eol=lf``); the tools; then
   ``python <checkout>/src/payload/scripts/framework_install.py install --release v2000.01.01 --source <url>``.
2. Clone B (AC-5.2, AC-2.1): ``git clone`` of the remote A pushed to; the tools; then the session-start dispatcher,
   started as ``hooks.py selftest``'s ``spawn`` starts it: ``sys.executable``, ``INTERPRETER_FLAGS``, ``-c``,
   ``LAUNCHER``, ``session-start``, ``CLAUDE_PROJECT_DIR`` the clone in the child's mapping only, a session-start
   payload on standard input; then one tracked file changed.
3. In each clone (AC-5.3): ``git add --all``, then the judged ``git commit -m <message>`` and the judged
   ``git push origin main``, each a literal argument list with no ``-c`` option and no ``--no-verify``, and each read
   right after the listing ``git config --show-scope --get-all core.hooksPath``, itself run without the fixture's
   options; then the clone's ``HEAD`` and the remote's ``main``.

Every other git call of the fixture carries ``UpdateProject.identity``'s options and an empty ``core.excludesFile``.
A failed fixture git call stops that clone's part of the sequence and is recorded as its problem; a judged command is
recorded, never asserted, so every row reports what it saw. A row that fails names the step with its argv, its exit
status and both streams, as ``e2e_installer.py`` ``Step.described`` does.

Rows:

* ``test_clone_a_set_up_by_install_commits_and_pushes_through_the_tracked_hooks`` (AC-5.1, AC-1.1).
* ``test_clone_b_repaired_at_session_start_commits_and_pushes_through_the_tracked_hooks`` (AC-5.2, AC-2.1).
* ``test_git_never_chose_the_foreign_hooks`` (AC-5.1, AC-5.2).
* ``test_the_foreign_value_stays_set_and_no_judged_command_bypasses_the_hooks`` (AC-5.3).

Run: ``python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`` (CI's ``installer-e2e`` job, on
Ubuntu and Windows). Needs git on PATH; no network: the source and the remote are local paths, and pip installs the
recording tool with ``--no-index``.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import pytest

# --- The helper modules, loaded by path -----------------------------------------------------------------------------
CHECKOUT = Path(__file__).resolve().parents[2]
UPDATE_E2E_PATH = CHECKOUT / "src" / "payload" / "test" / "test_framework_update_check_e2e.py"
#: The `sys.modules` key of the update check's end-to-end module, distinct from the name a collection would give it
#: and from the keys the other modules of this directory load it under.
UPDATE_E2E_MODULE = "framework_update_check_e2e_for_the_git_hooks_e2e"
STUBS_PATH = CHECKOUT / "test" / "git_hook_stubs.py"
STUBS_MODULE = "git_hook_stubs_for_the_git_hooks_e2e"


def _load_by_path(*, path: Path, name: str) -> ModuleType:
    """The file `path` as the module `name`, once per process; it is registered in `sys.modules` before it runs, so
    its dataclasses resolve their module."""
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(getattr(loaded, "__file__", ""))).resolve() == path:
        return loaded
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    spec.loader.exec_module(module=module)
    return module


update_e2e = _load_by_path(path=UPDATE_E2E_PATH, name=UPDATE_E2E_MODULE)
stubs = _load_by_path(path=STUBS_PATH, name=STUBS_MODULE)

# --- The sources the sequence reads (design § Testing Strategy "End to end") ----------------------------------------
#: The checkout's entry script, which `install` runs from (as `e2e_installer.py` runs it).
ENTRY_SCRIPT = CHECKOUT / "src" / "payload" / "scripts" / "framework_install.py"
#: The dispatcher whose `LAUNCHER` and `INTERPRETER_FLAGS` the session start uses (`hooks.py selftest` `spawn`).
DISPATCHER_SOURCE = CHECKOUT / "src" / "hooks" / "hooks.py"
LAUNCHER_NAME = "LAUNCHER"
INTERPRETER_FLAGS_NAME = "INTERPRETER_FLAGS"
#: The setup step whose record key and first candidate command the tracked hooks' header names (#229 design § The
#: header).
SETUP_SOURCE = CHECKOUT / "src" / "payload" / "scripts" / "setup_hooks.py"
RECORD_KEY_NAME = "RECORD_KEY"
HOOK_COMMANDS_NAME = "HOOK_COMMANDS"
#: The tracked hooks' first two lines (#229 design § The header): the shell line, then the line that `exec`s the
#: recorded command (`key`), the first candidate (`command`) where nothing is recorded, on the hook's own file.
HEADER_SHELL_LINE = "#!/bin/sh"
HEADER_EXEC_LINE = "'''':; c=$(git config --local --get {key}); exec \"${{c:-{command}}}\" \"$0\" \"$@\" # '''"
MISSING_SOURCE = "{path} is not a file: the git hooks end-to-end check reads it (design § Testing Strategy)"
#: The shipped layout, which the framework release keeps (design § Testing Strategy "Framework").
LAYOUT_SOURCE = "src/payload/scripts/framework_installer/layout.json"
#: The directories whose tracked files the framework release copies, as `e2e_installer.COPIED_DIRS`.
COPIED_DIRS: Tuple[str, ...] = ("clients", "src", "templates", "prompts")

# --- The release and the install ------------------------------------------------------------------------------------
TAG = "v2000.01.01"
TAG_MESSAGE = f"release {TAG}"
RELEASE_COMMIT = f"Release {TAG}"
VERB_INSTALL = "install"
OPTION_RELEASE = "--release"
OPTION_SOURCE = "--source"
EXIT_SUCCESS = 0

# --- The world's directories and files ------------------------------------------------------------------------------
WORLD_DIR_NAME = "git-hooks-e2e"
FRAMEWORK_WORK_NAME = "framework-work"
FRAMEWORK_BARE_NAME = "framework.git"
REMOTE_NAME = "remote.git"
FOREIGN_HOOKS_NAME = "foreign-hooks"
FOREIGN_CONFIG_NAME = "foreign.gitconfig"
SYSTEM_CONFIG_NAME = "system.gitconfig"
RECORDERS_NAME = "recorders"
CLONE_A = "clone-a"
CLONE_B = "clone-b"
NO_EXCLUDES_NAME = "no-excludes"
GIT_DIR_NAME = ".git"
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
TAB = "\t"
NUL = "\0"
CRLF = b"\r\n"
LF = b"\n"
APPEND_BINARY = "ab"
#: `rwxr-xr-x` for the foreign hooks where `os.name != "nt"`: git ignores a hook without the execute bit (githooks).
HOOK_MODE = 0o755
WINDOWS_OS_NAME = "nt"

CLAUDE_README = ".claude/README.md"
GITIGNORE = ".gitignore"
GITATTRIBUTES = ".gitattributes"
#: The fixture files clone A commits with the install (design § Testing Strategy "Remote and clones").
CLONE_A_FILES: Mapping[str, bytes] = MappingProxyType(
    {
        CLAUDE_README: b"# The git hooks end-to-end clone\n",
        GITIGNORE: b"venv/\n__pycache__/\ntmp/\n.claude/agent-state/\n.claude/settings.local.json\n",
        GITATTRIBUTES: b".githooks/** text eol=lf\n",
    }
)
#: The change clone B commits after its session start.
CLONE_B_CHANGE = b"A change committed from the second clone.\n"

# --- The isolation (design § Testing Strategy "Foreign value") ------------------------------------------------------
GLOBAL_VARIABLE = "GIT_CONFIG_GLOBAL"
SYSTEM_VARIABLE = "GIT_CONFIG_SYSTEM"
PROJECT_DIR_VARIABLE = "CLAUDE_PROJECT_DIR"
TRUNK = "main"
USER_NAME = "Git Hooks End To End"
USER_EMAIL = "git-hooks-e2e@example.invalid"
#: The foreign global configuration; the value is quoted so a path with a space reads back whole (git-config, Syntax).
FOREIGN_CONFIG_TEMPLATE = (
    '[core]\n\thooksPath = "{hooks}"\n[init]\n\tdefaultBranch = {trunk}\n[user]\n\tname = {name}\n\temail = {email}\n'
)
#: What a configuration value written between double quotes cannot hold unescaped.
UNQUOTABLE: Tuple[str, ...] = ('"', "\\", "\n", "\r")
FOREIGN_HOOK_NAMES: Tuple[str, ...] = ("pre-commit", "pre-push")
MARKER_SUFFIX = ".marker"
MARKER_PATTERN = f"*{MARKER_SUFFIX}"
#: A foreign hook after its two header lines (`header_lines`): it runs only where git chose the global value over the
#: tracked hooks.
FOREIGN_HOOK_BODY = f"""\
# A foreign hook of test/e2e_installer/e2e_git_hooks.py (issue #209). It runs only where git chose the global
# core.hooksPath over the tracked hooks: it appends the directory it ran in to its marker, then exits 1.
import os
import sys
from pathlib import Path

HOOK = Path(__file__).resolve()
with open(file=HOOK.with_name(HOOK.name + {MARKER_SUFFIX!r}), mode="a", encoding="utf-8") as marker:
    marker.write(os.getcwd() + chr(10))
sys.exit(1)
"""

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_SUCCESS = 0
COMMAND_FLAG = "-c"
EXCLUDES_SETTING = "core.excludesFile={path}"
ORIGIN = "origin"
INIT: Tuple[str, ...] = ("init", "--quiet", "-b", TRUNK)
INIT_BARE: Tuple[str, ...] = ("init", "--quiet", "--bare", "-b", TRUNK)
CLONE: Tuple[str, ...] = ("clone", "--quiet")
ADD_ALL: Tuple[str, ...] = ("add", "--all")
COMMIT_QUIET: Tuple[str, ...] = ("commit", "--quiet", "-m")
TAG_ANNOTATED: Tuple[str, ...] = ("tag", "-a", "-m")
REMOTE_ADD_ORIGIN: Tuple[str, ...] = ("remote", "add", ORIGIN)
PUSH_TRUNK_AND_TAGS: Tuple[str, ...] = ("push", "--quiet", "--tags", ORIGIN, TRUNK)
LS_FILES: Tuple[str, ...] = ("ls-files", "-z", "--")
SHOW_TOPLEVEL: Tuple[str, ...] = ("rev-parse", "--show-toplevel")
REV_PARSE_VERIFY: Tuple[str, ...] = ("rev-parse", "--verify", "--quiet")
HEAD = "HEAD"
REMOTE_MAIN_REF = f"refs/heads/{TRUNK}"

# --- The judged commands and the listing (design § Testing Strategy, AC-5.3; § Correctness Properties "Listing") ----
COMMIT_A_MESSAGE = f"Install the framework release {TAG}"
COMMIT_B_MESSAGE = "Change a file in the second clone"
#: The judged commit before its message, and the judged push: literals, no `-c` option and no `--no-verify`.
JUDGED_COMMIT: Tuple[str, ...] = ("commit", "-m")
JUDGED_PUSH: Tuple[str, ...] = ("push", ORIGIN, TRUNK)
#: The listing, read right before each judged command, without the fixture's options.
LISTING: Tuple[str, ...] = ("config", "--show-scope", "--get-all", "core.hooksPath")
SCOPE_GLOBAL = "global"
SCOPE_LOCAL = "local"
HOOKS_DIR_NAME = ".githooks"
#: What a judged argument list must not hold (AC-5.3): `git commit -n` is `--no-verify`, `-c` and `--config-env` set a
#: value for the one command.
BYPASS_ARGUMENTS: Tuple[str, ...] = ("--no-verify", "-n")
CONFIG_OPTION_PREFIXES: Tuple[str, ...] = ("-c", "--config-env")

# --- The session start (`hooks.py selftest` `spawn`; design C2 `--session-start`, C4) --------------------------------
EVENT_SESSION_START = "session-start"
EVENT_KEY = "SessionStart"
LAUNCH_OPTION = "-c"
SESSION_ID = "e2e20900-1111-2222-3333-444455556666"
SOURCE_STARTUP = "startup"
FIELD_SESSION_ID = "session_id"
FIELD_CWD = "cwd"
FIELD_SOURCE = "source"
FIELD_EVENT = "hook_event_name"
#: The repaired line of design C2's `--session-start` row when a global value was replaced, up to that value.
REPAIRED_GLOBAL = f"GIT HOOKS: set the local core.hooksPath to .githooks, replacing the {SCOPE_GLOBAL} value "

# --- What the tracked hooks start (design C1 "pre-commit", "pre-push"; UB-1, UB-2) ----------------------------------
STAGE_OPTION = "--hook-stage"
STAGE_PRE_COMMIT = "pre-commit"
STAGE_PRE_PUSH = "pre-push"
STAGES: Tuple[str, ...] = (STAGE_PRE_COMMIT, STAGE_PRE_PUSH)

# --- The steps each clone records -----------------------------------------------------------------------------------
STEP_INSTALL = f"framework_install.py {VERB_INSTALL} {OPTION_RELEASE} {TAG}"
STEP_SESSION_START = "the session-start dispatcher"
STEP_COMMIT = "git commit -m"
STEP_PUSH = "git push origin main"
JUDGED_KEYS: Tuple[str, ...] = (STEP_COMMIT, STEP_PUSH)


# --- Children and files ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Step:
    """One child process: its argv, its directory, its exit status and both streams."""

    argv: Tuple[str, ...]
    cwd: Path
    status: int
    output: str
    log: str

    def lines(self) -> List[str]:
        return self.output.splitlines()

    def described(self) -> str:
        return f"{list(self.argv)} in {self.cwd}: exit {self.status}\n--- stdout\n{self.output}\n--- stderr\n{self.log}"


def run_child(
    *,
    argv: Sequence[str],
    cwd: Path,
    environment: Mapping[str, str],
    stdin_text: str = update_e2e.NO_INPUT,
    timeout_seconds: float = update_e2e.CHILD_TIMEOUT_SECONDS,
) -> Step:
    """`argv` from `cwd` with `environment` as its whole environment and `stdin_text` on its standard input, no
    shell, both streams captured as text, bounded; a child that overruns its bound fails the row on an assertion."""
    try:
        completed = subprocess.run(
            args=list(argv),
            cwd=str(cwd),
            env=dict(environment),
            input=stdin_text,
            capture_output=True,
            encoding=TEXT_ENCODING,
            errors=DECODE_ERRORS,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as expired:
        raise AssertionError(f"{list(argv)} in {cwd} did not end within {timeout_seconds} s") from expired
    return Step(argv=tuple(argv), cwd=cwd, status=completed.returncode, output=completed.stdout, log=completed.stderr)


def write_bytes(*, path: Path, data: bytes) -> None:
    """Write `data` byte for byte, creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def append_bytes(*, path: Path, data: bytes) -> None:
    """Append `data` to `path`, creating it and its parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open(mode=APPEND_BINARY) as handle:
        handle.write(data)


def module_constant(*, path: Path, name: str) -> object:
    """The literal a module-level assignment of `name` in the source file `path` holds, read with `ast`, so no
    module of the hook runtime is imported into this process."""
    assert path.is_file(), MISSING_SOURCE.format(path=path)
    tree = ast.parse(source=path.read_text(encoding=TEXT_ENCODING), filename=str(path))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == name for target in node.targets
        ):
            return ast.literal_eval(node_or_string=node.value)
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == name
            and node.value is not None
        ):
            return ast.literal_eval(node_or_string=node.value)
    raise AssertionError(f"{path} assigns no literal to {name}")


def string_constant(*, path: Path, name: str) -> str:
    value = module_constant(path=path, name=name)
    assert isinstance(value, str) and value, f"{path} {name} is {value!r}, not a non-empty string"
    return value


def strings_constant(*, path: Path, name: str) -> List[str]:
    value = module_constant(path=path, name=name)
    assert isinstance(value, (list, tuple)) and all(isinstance(item, str) for item in value), (
        f"{path} {name} is {value!r}, not a list of strings"
    )
    return [str(item) for item in value]


# --- The isolation --------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Isolation:
    """The owned empty system configuration, the foreign global one and the foreign hooks it names; the mapping every
    child of the world gets."""

    system_config: Path
    global_config: Path
    foreign_hooks: Path
    foreign_value: str

    def environment(self, *, extra: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
        """`child_environment()` with the two configuration files and `extra`: a mapping for one child, never this
        process's environment."""
        return {
            **update_e2e.child_environment(),
            SYSTEM_VARIABLE: str(self.system_config),
            GLOBAL_VARIABLE: str(self.global_config),
            **(extra or {}),
        }


def header_lines() -> Tuple[str, str]:
    """The tracked hooks' first two lines (#229 design § The header): `#!/bin/sh`, then the line that `exec`s the
    command the local `setup_hooks.RECORD_KEY` records, `setup_hooks.HOOK_COMMANDS[0]` where none is; both constants
    read with `ast`, as `test/test_git_hooks.py` `test_the_first_two_lines_are_the_header` builds them."""
    key = string_constant(path=SETUP_SOURCE, name=RECORD_KEY_NAME)
    commands = strings_constant(path=SETUP_SOURCE, name=HOOK_COMMANDS_NAME)
    assert commands, f"{SETUP_SOURCE} {HOOK_COMMANDS_NAME} is empty: the header names its first member"
    return HEADER_SHELL_LINE, HEADER_EXEC_LINE.format(key=key, command=commands[0])


def write_isolation(*, root: Path) -> Isolation:
    """`system.gitconfig` (empty), `foreign-hooks/` and `foreign.gitconfig` naming it, under `root`. Each foreign
    hook starts with the tracked hooks' first two lines (`header_lines`)."""
    header = LINE_FEED.join(header_lines())
    foreign_hooks = root / FOREIGN_HOOKS_NAME
    for name in FOREIGN_HOOK_NAMES:
        hook = foreign_hooks / name
        text = f"{header}{LINE_FEED}{FOREIGN_HOOK_BODY}"
        write_bytes(path=hook, data=text.encode(encoding=TEXT_ENCODING))
        if os.name != WINDOWS_OS_NAME:
            hook.chmod(mode=HOOK_MODE)
    value = foreign_hooks.as_posix()
    unquotable = [character for character in UNQUOTABLE if character in value]
    assert not unquotable, f"the foreign hooks' path {value!r} holds {unquotable}, which a quoted value cannot hold"
    config = FOREIGN_CONFIG_TEMPLATE.format(hooks=value, trunk=TRUNK, name=USER_NAME, email=USER_EMAIL)
    global_config = root / FOREIGN_CONFIG_NAME
    write_bytes(path=global_config, data=config.encode(encoding=TEXT_ENCODING))
    system_config = root / SYSTEM_CONFIG_NAME
    write_bytes(path=system_config, data=b"")
    return Isolation(
        system_config=system_config, global_config=global_config, foreign_hooks=foreign_hooks, foreign_value=value
    )


class WorldGit:
    """Every git call of the world, each from an absolute directory inside it, with the isolation's mapping. A fixture
    call carries `UpdateProject.identity`'s options and an empty `core.excludesFile`; a plain call (the listing and
    the judged commands) carries none."""

    def __init__(self, *, base: Path, isolation: Isolation) -> None:
        assert base.is_absolute(), f"the world's base {base} is not an absolute path"
        self.base = base
        self.isolation = isolation
        self.options = update_e2e.UpdateProject(root=base, client=update_e2e.CLAUDE_CLIENT)
        self.options.no_hooks.mkdir(parents=True, exist_ok=True)
        self.no_excludes = base / NO_EXCLUDES_NAME
        write_bytes(path=self.no_excludes, data=b"")

    def inside(self, *, path: Path) -> bool:
        return path.is_absolute() and (path == self.base or self.base in path.parents)

    def attempt(self, *, cwd: Path, args: Sequence[str]) -> Step:
        """One fixture git command whose failure the caller judges."""
        assert self.inside(path=cwd), f"git {' '.join(args)} would run in {cwd}, outside the world {self.base}"
        excludes = EXCLUDES_SETTING.format(path=self.no_excludes.as_posix())
        argv = [GIT_PROGRAM, *self.options.identity(), COMMAND_FLAG, excludes, *args]
        environment = self.isolation.environment()
        return run_child(argv=argv, cwd=cwd, environment=environment, timeout_seconds=update_e2e.GIT_TIMEOUT_SECONDS)

    def git(self, *, cwd: Path, args: Sequence[str]) -> str:
        """One fixture git command; a failure is an assertion that names it."""
        step = self.attempt(cwd=cwd, args=args)
        assert step.status == GIT_SUCCESS, f"git {' '.join(args)} failed; {step.described()}"
        return step.output

    def plain(self, *, cwd: Path, args: Sequence[str]) -> Step:
        """`git <args>` exactly, no option of the fixture's: the listing and the judged commands."""
        assert self.inside(path=cwd), f"git {' '.join(args)} would run in {cwd}, outside the world {self.base}"
        return run_child(argv=[GIT_PROGRAM, *args], cwd=cwd, environment=self.isolation.environment())

    def assert_own_repository(self, *, checkout: Path) -> None:
        """`checkout` lies under the world, holds its own `.git` and is the top level git names there, so no command
        run in it can fall back to a repository that encloses the world."""
        assert self.base in checkout.parents, f"{checkout} is not under the world {self.base}"
        assert (checkout / GIT_DIR_NAME).exists(), f"{checkout} holds no {GIT_DIR_NAME} of its own"
        top = Path(self.git(cwd=checkout, args=SHOW_TOPLEVEL).strip())
        assert top.samefile(other_path=checkout), f"{checkout} is not its own repository's top level; git names {top}"


# --- The framework (as `e2e_installer.py` builds it, the shipped layout kept) ---------------------------------------


def checkout_files() -> Dict[str, bytes]:
    """The tracked files of `COPIED_DIRS` in this checkout, each CRLF read as LF (a tracked file deleted from the
    working tree is not there to copy)."""
    completed = update_e2e.run_bounded(argv=[GIT_PROGRAM, *LS_FILES, *COPIED_DIRS], cwd=CHECKOUT)
    assert completed.returncode == GIT_SUCCESS, f"git ls-files failed; {update_e2e.outcome(completed=completed)}"
    files: Dict[str, bytes] = {}
    for name in str(completed.stdout).split(sep=NUL):
        if name and (CHECKOUT / name).is_file():
            files[name] = (CHECKOUT / name).read_bytes().replace(CRLF, LF)
    return files


def build_framework(*, root: Path, git: WorldGit) -> str:
    """The release `v2000.01.01` of this checkout's files, the shipped `layout.json` among them, pushed with `main`
    into a bare `framework.git`; its file URL."""
    files = checkout_files()
    assert LAYOUT_SOURCE in files, f"this checkout tracks no {LAYOUT_SOURCE}, the layout the release keeps"
    work = root / FRAMEWORK_WORK_NAME
    bare = root / FRAMEWORK_BARE_NAME
    git.git(cwd=root, args=[*INIT, work.as_posix()])
    git.assert_own_repository(checkout=work)
    for path, data in files.items():
        write_bytes(path=work / path, data=data)
    git.git(cwd=work, args=ADD_ALL)
    git.git(cwd=work, args=[*COMMIT_QUIET, RELEASE_COMMIT])
    git.git(cwd=work, args=[*TAG_ANNOTATED, TAG_MESSAGE, TAG])
    git.git(cwd=root, args=[*INIT_BARE, bare.as_posix()])
    git.git(cwd=work, args=[*REMOTE_ADD_ORIGIN, bare.as_posix()])
    git.git(cwd=work, args=PUSH_TRUNK_AND_TAGS)
    return bare.as_uri()


# --- The world and the sequence -------------------------------------------------------------------------------------


@dataclass
class CloneRun:
    """One clone's record: where it and its recording venv live, each step, the listing read before each judged
    command, its `HEAD` and the remote's `main` after its push, and the assertion that stopped its part, if one did."""

    name: str
    root: Path
    recorder: Path
    steps: Dict[str, Step] = field(default_factory=dict)
    listings: Dict[str, Step] = field(default_factory=dict)
    head: Optional[str] = None
    remote_main: Optional[str] = None
    problem: Optional[str] = None


@dataclass
class World:
    """The built world: its root, the isolation, the framework source, the remote and the two clones."""

    root: Path
    isolation: Isolation
    source: str
    remote: Path
    a: CloneRun
    b: CloneRun

    @property
    def clones(self) -> Tuple[CloneRun, CloneRun]:
        return self.a, self.b


class HooksSequence:
    """The design's sequence on clone A, then on clone B, recorded in the `World`. A failed fixture git call stops
    that clone's part and is recorded as its problem."""

    def __init__(self, *, world: World, git: WorldGit) -> None:
        self.world = world
        self.git = git

    def run_all(self) -> None:
        for run, part in ((self.world.a, self.on_a), (self.world.b, self.on_b)):
            try:
                part()
            except AssertionError as error:
                run.problem = str(error)

    def clone(self, *, run: CloneRun) -> None:
        self.git.git(cwd=self.world.root, args=[*CLONE, self.world.remote.as_posix(), run.root.as_posix()])
        self.git.assert_own_repository(checkout=run.root)
        stubs.copy_tools(venv=run.recorder, root=run.root)

    def on_a(self) -> None:
        """AC-5.1 with AC-1.1: the clone of the empty remote, its fixture files, `install`, the commit and the push."""
        run = self.world.a
        self.clone(run=run)
        for relative, data in CLONE_A_FILES.items():
            write_bytes(path=run.root / relative, data=data)
        argv = (sys.executable, str(ENTRY_SCRIPT), VERB_INSTALL, OPTION_RELEASE, TAG, OPTION_SOURCE, self.world.source)
        run.steps[STEP_INSTALL] = run_child(argv=argv, cwd=run.root, environment=self.world.isolation.environment())
        self.commit_and_push(run=run, message=COMMIT_A_MESSAGE)

    def on_b(self) -> None:
        """AC-5.2 with AC-2.1: the clone of what A pushed, the session start, a change, the commit and the push."""
        run = self.world.b
        self.clone(run=run)
        run.steps[STEP_SESSION_START] = self.session_start(run=run)
        append_bytes(path=run.root / CLAUDE_README, data=CLONE_B_CHANGE)
        self.commit_and_push(run=run, message=COMMIT_B_MESSAGE)

    def session_start(self, *, run: CloneRun) -> Step:
        """The dispatcher as `hooks.py selftest`'s `spawn` starts it: the interpreter, `INTERPRETER_FLAGS`, `-c`,
        `LAUNCHER` and the event; `CLAUDE_PROJECT_DIR` the clone; a session-start payload on standard input."""
        launcher = string_constant(path=DISPATCHER_SOURCE, name=LAUNCHER_NAME)
        flags = strings_constant(path=DISPATCHER_SOURCE, name=INTERPRETER_FLAGS_NAME)
        argv = (sys.executable, *flags, LAUNCH_OPTION, launcher, EVENT_SESSION_START)
        payload = {
            FIELD_SESSION_ID: SESSION_ID,
            FIELD_CWD: str(run.root),
            FIELD_SOURCE: SOURCE_STARTUP,
            FIELD_EVENT: EVENT_KEY,
        }
        environment = self.world.isolation.environment(extra={PROJECT_DIR_VARIABLE: str(run.root)})
        return run_child(argv=argv, cwd=run.root, environment=environment, stdin_text=json.dumps(obj=payload))

    def commit_and_push(self, *, run: CloneRun, message: str) -> None:
        """`git add --all`, then the judged commit and push, each right after its listing; then `HEAD` and the
        remote's `main`."""
        self.git.git(cwd=run.root, args=ADD_ALL)
        for key, args in ((STEP_COMMIT, (*JUDGED_COMMIT, message)), (STEP_PUSH, JUDGED_PUSH)):
            run.listings[key] = self.git.plain(cwd=run.root, args=LISTING)
            run.steps[key] = self.git.plain(cwd=run.root, args=args)
        run.head = self.revision(cwd=run.root, name=HEAD)
        run.remote_main = self.revision(cwd=self.world.remote, name=REMOTE_MAIN_REF)

    def revision(self, *, cwd: Path, name: str) -> Optional[str]:
        """The object id `name` names in the repository at `cwd`, None when it names none."""
        step = self.git.attempt(cwd=cwd, args=[*REV_PARSE_VERIFY, name])
        answer = step.output.strip()
        return answer if step.status == GIT_SUCCESS and answer else None


def build_world(*, root: Path) -> World:
    """The isolation, the framework, the remote and a recording venv per clone under `root` (resolved, so every git
    argument is absolute), then the sequence."""
    assert shutil.which(cmd=GIT_PROGRAM) is not None, update_e2e.GIT_MISSING
    assert ENTRY_SCRIPT.is_file(), MISSING_SOURCE.format(path=ENTRY_SCRIPT)
    root = root.resolve()
    isolation = write_isolation(root=root)
    git = WorldGit(base=root, isolation=isolation)
    source = build_framework(root=root, git=git)
    remote = root / REMOTE_NAME
    git.git(cwd=root, args=[*INIT_BARE, remote.as_posix()])
    recorders = root / RECORDERS_NAME
    recorders.mkdir(parents=True, exist_ok=True)
    clones = [CloneRun(name=name, root=root / name, recorder=recorders / name) for name in (CLONE_A, CLONE_B)]
    for run in clones:
        stubs.recording_venv(directory=run.recorder)
    world = World(root=root, isolation=isolation, source=source, remote=remote, a=clones[0], b=clones[1])
    HooksSequence(world=world, git=git).run_all()
    return world


class LazyWorld:
    """The module's one `World`, built by the first test that asks for it, so a failure of the build fails that test
    on its own assertion; a later test gets the same failure without building again."""

    def __init__(self, *, factory: pytest.TempPathFactory) -> None:
        self.factory = factory
        self.built: Optional[World] = None
        self.failure: Optional[str] = None

    def result(self) -> World:
        if self.failure is not None:
            raise AssertionError(f"the end-to-end world could not be built: {self.failure}")
        if self.built is None:
            try:
                self.built = build_world(root=self.factory.mktemp(basename=WORLD_DIR_NAME))
            except Exception as error:
                self.failure = f"{type(error).__name__}: {error}"
                raise
        return self.built


@pytest.fixture(scope="module")
def world(tmp_path_factory: pytest.TempPathFactory) -> LazyWorld:
    """The module's world, built on first use inside a test body (as `e2e_installer.py`'s `scenario`)."""
    return LazyWorld(factory=tmp_path_factory)


# --- The judges -----------------------------------------------------------------------------------------------------


def report(*, failures: Sequence[str]) -> str:
    return LINE_FEED.join(failures)


def stopped(*, run: CloneRun) -> str:
    return f"; the sequence stopped: {run.problem}" if run.problem else ""


def exit_failures(*, run: CloneRun, key: str) -> List[str]:
    """`key` was recorded in `run` and exited 0."""
    step = run.steps.get(key)
    if step is None:
        return [f"{run.name}: {key} is not recorded{stopped(run=run)}"]
    if step.status == EXIT_SUCCESS:
        return []
    return [f"{run.name}: {key} exits {step.status}, not {EXIT_SUCCESS}: {step.described()}"]


def listing_entries(*, step: Step) -> List[Tuple[str, str]]:
    """The listing's lines as (scope, value): `--show-scope` puts a TAB between the two."""
    entries: List[Tuple[str, str]] = []
    for line in step.lines():
        scope, _, value = line.partition(TAB)
        entries.append((scope, value))
    return entries


def listing_of(*, run: CloneRun, key: str) -> Tuple[Optional[Step], List[str]]:
    step = run.listings.get(key)
    if step is None:
        return None, [f"{run.name}: the listing before {key} is not recorded{stopped(run=run)}"]
    return step, []


def global_listing_failures(*, run: CloneRun, key: str, foreign_value: str) -> List[str]:
    """The listing read before `key` exited 0 and shows the foreign value at global scope (AC-5.3)."""
    step, failures = listing_of(run=run, key=key)
    if step is None:
        return failures
    if step.status != GIT_SUCCESS or (SCOPE_GLOBAL, foreign_value) not in listing_entries(step=step):
        failures.append(
            f"{run.name}: the listing before {key} does not show {SCOPE_GLOBAL} {foreign_value}: {step.described()}"
        )
    return failures


def local_listing_failures(*, run: CloneRun, key: str) -> List[str]:
    """The listing read before `key` ends with `local .githooks` (AC-1.1, AC-2.1)."""
    step, failures = listing_of(run=run, key=key)
    if step is None:
        return failures
    if listing_entries(step=step)[-1:] != [(SCOPE_LOCAL, HOOKS_DIR_NAME)]:
        failures.append(
            f"{run.name}: the listing before {key} does not end with {SCOPE_LOCAL} {HOOKS_DIR_NAME}: {step.described()}"
        )
    return failures


def stage_of(*, call: object) -> Optional[str]:
    """The stage a recorded `pre-commit` call ran: the argument after `--hook-stage`; None for any other call."""
    program = getattr(call, "program", None)
    arguments = tuple(getattr(call, "arguments", ()))
    if program != stubs.PROGRAM_PRE_COMMIT or STAGE_OPTION not in arguments:
        return None
    after = arguments.index(STAGE_OPTION) + 1  # tuple.index takes its value positionally only
    return arguments[after] if after < len(arguments) else None


def call_failures(*, run: CloneRun) -> List[str]:
    """The clone's `calls.log` holds one pre-commit-stage and one pre-push-stage call of `pre-commit`: the tracked
    hooks each ran, from the clone's own venv (AC-5.1, AC-5.2)."""
    log = stubs.calls_log(venv=run.recorder)
    if not log.is_file():
        return [f"{run.name}: {log} does not exist{stopped(run=run)}"]
    calls = stubs.recorded_calls(venv=run.recorder)
    stages = [stage_of(call=call) for call in calls]
    failures: List[str] = []
    for stage in STAGES:
        count = stages.count(stage)
        if count != 1:
            failures.append(
                f"{run.name}: {log} holds {count} {stage}-stage calls of {stubs.PROGRAM_PRE_COMMIT}, not one; "
                f"its calls: {calls}{stopped(run=run)}"
            )
    return failures


def remote_failures(*, run: CloneRun) -> List[str]:
    """After the clone's push the remote's `main` is the clone's `HEAD`."""
    if run.head is not None and run.remote_main == run.head:
        return []
    return [
        f"{run.name}: the remote's {TRUNK} is {run.remote_main}, not the clone's {HEAD} {run.head}{stopped(run=run)}"
    ]


def judged_failures(*, run: CloneRun) -> List[str]:
    """Each judged command's listing ends with `local .githooks`, and the command exited 0."""
    failures: List[str] = []
    for key in JUDGED_KEYS:
        failures.extend(local_listing_failures(run=run, key=key))
        failures.extend(exit_failures(run=run, key=key))
    return failures


def repaired_failures(*, run: CloneRun) -> List[str]:
    """The session-start dispatcher exited 0 and printed the repaired line naming the global scope (AC-2.1)."""
    failures = exit_failures(run=run, key=STEP_SESSION_START)
    step = run.steps.get(STEP_SESSION_START)
    if step is not None and not any(line.startswith(REPAIRED_GLOBAL) for line in step.lines()):
        failures.append(
            f"{run.name}: {STEP_SESSION_START} prints no line starting {REPAIRED_GLOBAL!r}: {step.described()}"
        )
    return failures


def bypass_failures(*, run: CloneRun) -> List[str]:
    """Each judged command ran, and its argument list holds no `-c` or `--config-env` option and no bypass
    (AC-5.3)."""
    failures: List[str] = []
    for key in JUDGED_KEYS:
        step = run.steps.get(key)
        if step is None:
            failures.append(f"{run.name}: {key} is not recorded{stopped(run=run)}")
            continue
        found = [
            argument
            for argument in step.argv[1:]
            if argument in BYPASS_ARGUMENTS or argument.startswith(CONFIG_OPTION_PREFIXES)
        ]
        if found:
            failures.append(f"{run.name}: {key} carries {found}: {step.described()}")
    return failures


def marker_failures(*, world: World) -> List[str]:
    """No foreign hook left a marker: git never chose the global value (AC-5.1, AC-5.2)."""
    markers = sorted(world.isolation.foreign_hooks.glob(pattern=MARKER_PATTERN))
    return [
        f"{marker} exists: git ran the foreign {marker.stem} hook in "
        f"{marker.read_text(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).splitlines()}"
        for marker in markers
    ]


# --- The rows -------------------------------------------------------------------------------------------------------


def test_clone_a_set_up_by_install_commits_and_pushes_through_the_tracked_hooks(world: LazyWorld) -> None:
    """AC-5.1 with AC-1.1: in a clone of the empty remote, with the foreign value at global scope, `install` exits 0;
    the listing before the judged commit and before the judged push ends with `local .githooks`; both exit 0; the
    clone's `calls.log` holds one pre-commit-stage and one pre-push-stage call; the remote's `main` is the clone's
    `HEAD`."""
    built = world.result()
    run = built.a
    failures = exit_failures(run=run, key=STEP_INSTALL)
    failures.extend(judged_failures(run=run))
    failures.extend(call_failures(run=run))
    failures.extend(remote_failures(run=run))
    assert failures == [], report(failures=failures)


def test_clone_b_repaired_at_session_start_commits_and_pushes_through_the_tracked_hooks(world: LazyWorld) -> None:
    """AC-5.2 with AC-2.1: in a clone of what clone A pushed, the session-start dispatcher exits 0 and prints the
    repaired line naming the global scope; the listing before the judged commit and before the judged push ends with
    `local .githooks`; both exit 0; the clone's `calls.log` holds one pre-commit-stage and one pre-push-stage call;
    the remote's `main` is the clone's `HEAD`."""
    built = world.result()
    run = built.b
    failures = repaired_failures(run=run)
    failures.extend(judged_failures(run=run))
    failures.extend(call_failures(run=run))
    failures.extend(remote_failures(run=run))
    assert failures == [], report(failures=failures)


def test_git_never_chose_the_foreign_hooks(world: LazyWorld) -> None:
    """AC-5.1 and AC-5.2: no foreign hook wrote its marker, and each clone's judged commit and push ran, so the absent
    marker judges a whole sequence."""
    built = world.result()
    failures = marker_failures(world=built)
    failures.extend(
        f"{run.name}: {key} is not recorded{stopped(run=run)}"
        for run in built.clones
        for key in JUDGED_KEYS
        if key not in run.steps
    )
    assert failures == [], report(failures=failures)


def test_the_foreign_value_stays_set_and_no_judged_command_bypasses_the_hooks(world: LazyWorld) -> None:
    """AC-5.3: in each clone, the listing read right before the judged commit and before the judged push shows the
    foreign value at global scope, and neither argument list holds a `-c` option or `--no-verify`."""
    built = world.result()
    value = built.isolation.foreign_value
    failures: List[str] = []
    for run in built.clones:
        for key in JUDGED_KEYS:
            failures.extend(global_listing_failures(run=run, key=key, foreign_value=value))
        failures.extend(bypass_failures(run=run))
    assert failures == [], report(failures=failures)
