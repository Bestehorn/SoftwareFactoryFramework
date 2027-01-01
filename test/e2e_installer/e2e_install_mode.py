"""End-to-end check of the install-mode script through its command line (issue #177, ``tasks.md`` task T2; AC-2.1,
AC-2.2, AC-3.1, AC-3.2, AC-4.1, AC-5.1, AC-5.3; design § Testing Strategy "End to end" and § Correctness Properties).

``test/e2e_installer/pytest.ini`` collects this module beside ``e2e_installer.py``; the default collection never does
(DL-010). It follows ``e2e_installer.py``: ``src/payload/test/test_framework_update_check_e2e.py`` is loaded by path
at import, under a ``sys.modules`` key of this module's own, and gives every git call its options
(``UpdateProject.identity``: hooks off, a fixed user, no signing, no newline conversion, ``main``) and every child its
runner (``run_bounded``: bounded, no inherited ``GIT_`` variable). Every git call of the fixture and of the oracles
also reads an empty ``core.excludesFile`` (``FixtureGit``, ``EXCLUDES_SETTING``), so a global ignore list can neither
hide a path the script did not exclude nor match it in place of the clone's exclude file. Every git call names its
directory with ``-C``, an absolute path inside the world, and nothing is written, added, committed or given a linked
worktree before ``FixtureGit.assert_own_repository`` proves the repository its own (under the world, its own ``.git``,
git's top level there), so no fixture command can fall back to a repository that encloses the world, such as this
checkout when the temporary directory lies inside it. The script under test is
never imported: each command runs as a ``sys.executable`` child whose working directory is the checkout it acts on,
as the prompt runs it (design D1). The ``exclude`` steps run through bash, as Claude Code's shell runs them (issue
#231): ``bash -c 'exec "$0" "$@"' <python> <script> exclude ...``, the bash on Windows Git for Windows'
``bin/bash.exe`` three directories above ``git --exec-path`` (``operator_bash``; never ``shutil.which("bash")``, which
can name WSL's launcher or ``usr/bin/bash.exe``), elsewhere ``bash``, its environment ``child_environment``'s without
``MSYS2_ARG_CONV_EXCL`` and ``MSYS_NO_PATHCONV`` (``shell_environment``), so it rewrites an argument that starts with
``/`` as the operator's shell does. No argument given to bash holds a wildcard: a ``bash.exe`` started from Python
receives one expanded.

The world (``World``) is built once per module, lazily, by the first test that asks for it (``LazyWorld``), in a
directory of pytest's ``tmp_path_factory``; each test first asserts that ``src/payload/scripts/install_mode.py`` is a
file, so every row fails on that assertion while the script is not written. Everything is local: no network, no
forge, no token, no session, no environment variable, no human step.

* Repository A: a tracked ``.gitignore`` (``__pycache__/``), ``pyproject.toml`` and ``AGENTS.md``, one commit; the
  clone's exclude file seeded with one extra line (``SEEDED_LINE``), ending in a line feed; a linked worktree from
  ``git worktree add`` outside A.
* Repository B: the same, plus a tracked ``.claude/FRAMEWORK_COMMIT``, and a linked worktree.

The sequence (``NoCommitSequence``); every command runs the checkout's script unless it names another:

1. on A: ``get`` in A and in A's worktree;
2. ``set --mode no-commit``;
3. ``exclude --entries-file`` of a fixture file outside A holding ``/.claude``, ``/scripts/install_mode.py``,
   ``/scripts/framework_settings.py``, ``/scripts/framework_update_check.py`` and ``/scripts/suite_semaphore.py``, one
   per line, through bash, as Rule 8 runs every ``exclude`` (issue #231 AC-1, AC-2); then the four scripts copied from
   the checkout into ``A/scripts/``, as Parts 2.2 and 5.3 copy them in every install, and
   ``.claude/settings.local.json`` written under a new ``A/.claude/``;
4. ``marker --line`` with ``MARKER_LINE``, whose sha is one repeated digit (as ``MARKER_SHA`` of the update check's
   end-to-end module) so the secret scan passes it;
5. ``instructions --from`` a fixture file outside A, which holds no ``@AGENTS.md`` line;
6. ``get`` from ``A/scripts/install_mode.py`` in A, and from the same file in A's worktree;
7. on B: ``get`` in B and in B's worktree; then positional ``exclude /venv`` through bash, B's exclude file read
   before and after it (issue #231 AC-3, UB-1; in B, because A's exclude bytes are asserted exactly).

Around it, in A: ``git status --porcelain --untracked-files=all``, ``git rev-parse HEAD``, every tracked file's bytes
and the exclude file's bytes before step 1 and after step 6; then ``git check-ignore -v -z --stdin``, one call per
path the sequence wrote (``WRITTEN_PATHS``), that path its only NUL-terminated input line, and ``git ls-files`` of the
marker. Git refuses ``-z`` without ``--stdin`` ("-z only makes sense with --stdin", exit 128), so the design's
``git check-ignore -v -z -- <path>`` is run in the one form git accepts, still one path per call.

The oracles are this module's literals and its own reading of design D2 and D3, never script code.

Rows:

* ``test_set_records_the_mode_in_the_git_common_directory`` (AC-5.1): ``set`` prints ``recorded no-commit``; the
  record in A's git common directory is one JSON object whose ``mode`` is ``no-commit``; ``get`` then prints it.
* ``test_get_answers_alike_in_the_checkout_and_its_linked_worktree`` (AC-5.3): A ``not-installed`` in the checkout
  and the worktree before ``set`` and ``no-commit`` in both after it; B ``committed`` in both, with no record.
* ``test_the_no_commit_steps_leave_the_tracked_files_and_the_status_as_they_were`` (AC-2.1).
* ``test_every_written_path_is_excluded_by_the_clone_exclude_file`` (AC-2.2): the seeded line kept, each entry
  appended once, and the clone's exclude file the ``check-ignore`` source of every written path.
* ``test_claude_local_md_holds_the_root_instructions_and_imports_agents_md`` (AC-3.1, AC-3.2).
* ``test_the_marker_is_written_untracked_and_excluded`` (AC-4.1).
* ``test_a_positional_entry_through_bash_is_refused_on_windows_and_appended_elsewhere`` (issue #231 AC-3, UB-1), its
  oracle fixed by ``sys.platform``: on Windows exit 1, standard error naming the drive path Git Bash made of
  ``/venv`` and ``--entries-file``, nothing printed, B's exclude file byte-identical; elsewhere ``excluded /venv`` and
  ``/venv`` appended.

Run: ``python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`` (CI's ``installer-e2e`` job, on
Ubuntu and Windows). Needs git on PATH and bash (on Windows, Git for Windows' own); no network.
"""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import pytest

# --- The helper module, loaded by path ------------------------------------------------------------------------------
CHECKOUT = Path(__file__).resolve().parents[2]
PAYLOAD = CHECKOUT / "src" / "payload"
SCRIPTS_SOURCE = PAYLOAD / "scripts"
UPDATE_E2E_PATH = PAYLOAD / "test" / "test_framework_update_check_e2e.py"
#: The `sys.modules` key of the update check's end-to-end module, distinct from the name a collection would give it
#: and from the key `e2e_installer.py` loads it under.
UPDATE_E2E_MODULE = "framework_update_check_e2e_for_the_install_mode_e2e"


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

# --- The mode script's command line (design D1, D3) -----------------------------------------------------------------
SCRIPT_NAME = "install_mode.py"
#: The checkout's script, which stands in for the export's copy every setup call runs (design D1).
SCRIPT = SCRIPTS_SOURCE / SCRIPT_NAME
MISSING_SCRIPT = f"{SCRIPT} is not a file: the mode script is not written yet (issue #177, design D1)"
SETTINGS_NAME = "framework_settings.py"
CHECK_NAME = "framework_update_check.py"
SEMAPHORE_NAME = "suite_semaphore.py"
#: What the sequence places in the target's `scripts/`: the mode script and the modules it imports (design D1).
PLACED_SCRIPTS: Tuple[str, ...] = (SCRIPT_NAME, SETTINGS_NAME, CHECK_NAME, SEMAPHORE_NAME)
SCRIPTS_DIR_NAME = "scripts"
#: The target's own copy, run from the target root as the siblings run it (design D1).
INSTALLED_SCRIPT = f"{SCRIPTS_DIR_NAME}/{SCRIPT_NAME}"
VERB_GET = "get"
VERB_SET = "set"
VERB_EXCLUDE = "exclude"
VERB_MARKER = "marker"
VERB_INSTRUCTIONS = "instructions"
OPTION_MODE = "--mode"
OPTION_LINE = "--line"
OPTION_FROM = "--from"
#: `exclude`'s file channel: FILE's whole lines are its entries (issue #231 AC-1.1).
OPTION_ENTRIES_FILE = "--entries-file"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
NOT_INSTALLED = "not-installed"
LINE_RECORDED = "recorded {mode}"
LINE_EXCLUDED = "excluded {entry}"
LINE_WROTE = "wrote {path}"
EXIT_SUCCESS = 0
#: An install-mode refusal (the script's EXIT CODES), such as a refused `exclude` entry (issue #231 AC-3).
EXIT_REFUSED = 1

# --- The mode record (design D2) ------------------------------------------------------------------------------------
RECORD_NAME = "framework-install-mode.json"
FIELD_MODE = "mode"

# --- The target's paths and the exclude entries (design D3, D4) -----------------------------------------------------
CLAUDE_DIR_NAME = ".claude"
MARKER_PATH = f"{CLAUDE_DIR_NAME}/FRAMEWORK_COMMIT"
#: The file the sequence writes under a new `.claude/`, which the `/.claude` entry hides (design D4, D5).
CLAUDE_FILE = f"{CLAUDE_DIR_NAME}/settings.local.json"
LOCAL_INSTRUCTIONS = "CLAUDE.local.md"
SHARED_INSTRUCTIONS = "CLAUDE.md"
AGENTS_NAME = "AGENTS.md"
AGENTS_IMPORT = "@AGENTS.md"
GITIGNORE = ".gitignore"
PYPROJECT = "pyproject.toml"
ANCHOR = "/"
#: `exclude`'s entries, each anchored by a leading `/` (design D4): the directory setup creates whole, then each
#: script on its own, so the target's `scripts/` is never hidden whole.
EXCLUDE_ENTRIES: Tuple[str, ...] = (
    f"{ANCHOR}{CLAUDE_DIR_NAME}",
    *(f"{ANCHOR}{SCRIPTS_DIR_NAME}/{name}" for name in PLACED_SCRIPTS),
)
#: What `marker` and `instructions` exclude before they write (design D3).
MARKER_ENTRY = f"{ANCHOR}{MARKER_PATH}"
INSTRUCTIONS_ENTRY = f"{ANCHOR}{LOCAL_INSTRUCTIONS}"
#: Every entry the sequence appends to A's exclude file, in the order the commands append them.
APPENDED_ENTRIES: Tuple[str, ...] = (*EXCLUDE_ENTRIES, MARKER_ENTRY, INSTRUCTIONS_ENTRY)
#: Every path the sequence writes in A's working tree, each judged by its own `check-ignore` call (AC-2.2).
WRITTEN_PATHS: Tuple[str, ...] = (
    CLAUDE_FILE,
    *(f"{SCRIPTS_DIR_NAME}/{name}" for name in PLACED_SCRIPTS),
    MARKER_PATH,
    LOCAL_INSTRUCTIONS,
)
#: The entry B's positional `exclude` is given through bash (issue #231 AC-3, UB-1).
VENV_NAME = "venv"
POSITIONAL_ENTRY = f"{ANCHOR}{VENV_NAME}"
#: A drive path (an ASCII letter, `:` and `/`, issue #231 AC-3) ending in `/venv`: what Git Bash makes of `/venv`
#: (msys2.org/docs/filesystem-paths/), `C:/Program Files/Git/venv` under Git for Windows' default install.
CONVERTED_ENTRY_RE = re.compile(pattern=rf"[A-Za-z]:/[^'\"\r\n]*/{VENV_NAME}")

# --- The shell an operator runs setup from (issue #231) -------------------------------------------------------------
WINDOWS_PLATFORM = "win32"
#: Which oracle the positional row applies: fixed by the platform, never skipped.
ON_WINDOWS = sys.platform == WINDOWS_PLATFORM
BASH_PROGRAM = "bash"
BASH_MISSING = "bash is not on PATH: the exclude steps run through it, as an operator's shell runs them (issue #231)"
EXEC_PATH: Tuple[str, ...] = ("--exec-path",)
#: `git --exec-path` of Git for Windows names `<install>/mingw64/libexec/git-core`; its bash is
#: `<install>/bin/bash.exe`, three directories above it (`Path.parents[2]` is the third).
INSTALL_LEVEL = 2
GIT_BIN_DIR_NAME = "bin"
GIT_BASH_NAME = "bash.exe"
BASH_COMMAND_FLAG = "-c"
#: bash runs its first argument as the program and the rest as that program's arguments, each as given.
EXEC_ARGUMENTS = 'exec "$0" "$@"'
#: The switches that turn Git Bash's argument conversion off (msys2.org/docs/filesystem-paths/), left out of a bash
#: child's environment so it converts as the operator's shell does; nothing is set in their place.
CONVERSION_SWITCHES = frozenset({"MSYS2_ARG_CONV_EXCL", "MSYS_NO_PATHCONV"})
#: A `bash.exe` started from Python receives an unquoted wildcard argument expanded (a probe's `src/*` arrived as
#: `src/hooks` and `src/payload`), so no argument given to bash holds one of these.
GLOB_CHARACTERS = "*?["

# --- The fixture's contents -----------------------------------------------------------------------------------------
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
CARRIAGE_RETURN = "\r"
LF = b"\n"
NUL = "\0"
GITIGNORE_BYTES = b"__pycache__/\n"
PYPROJECT_BYTES = b'[project]\nname = "install-mode-target"\nversion = "0.1.0"\n'
AGENTS_BYTES = b"# Agents\n\nThe target's own instructions for every agent.\n"
#: The files A and B track (design § Testing Strategy "End to end").
TARGET_FILES: Mapping[str, bytes] = MappingProxyType(
    {GITIGNORE: GITIGNORE_BYTES, PYPROJECT: PYPROJECT_BYTES, AGENTS_NAME: AGENTS_BYTES}
)
#: The line the clone's exclude file holds before setup (AC-2.2: kept).
SEEDED_LINE = "/operator-notes.txt"
CLAUDE_FILE_BYTES = b"{}\n"
#: The root instructions Part 8.1 composes, in a file outside A (design D3 `instructions --from`). It holds no line
#: `@AGENTS.md`, so the script adds the import (AC-3.2).
INSTRUCTIONS_BYTES = b"# Project instructions\n\nThe framework's root instructions for this target.\n"
#: Step 3's `--entries-file`, a file outside A as Rule 8's file under `<staging>` is: `EXCLUDE_ENTRIES`, one per line
#: (issue #231 AC-1.1).
ENTRIES_BYTES = "".join(f"{entry}{LINE_FEED}" for entry in EXCLUDE_ENTRIES).encode(encoding=TEXT_ENCODING)
#: The marker's one line, `<sha> <YYYY-MM-DD> <release tag>` (requirements Glossary "Marker"): its sha is one
#: repeated digit, as `MARKER_SHA` of the update check's end-to-end module, so the secret scan passes it.
MARKER_SHA = "7" * 40
MARKER_DATE = "2026-12-28"
MARKER_TAG = "v2026.12.28"
MARKER_LINE = f"{MARKER_SHA} {MARKER_DATE} {MARKER_TAG}"
MARKER_BYTES = f"{MARKER_LINE}{LINE_FEED}".encode(encoding=TEXT_ENCODING)

# --- The fixture's directories and git calls ------------------------------------------------------------------------
WORLD_DIR_NAME = "install-mode-e2e"
REPOSITORY_A = "repository-a"
REPOSITORY_B = "repository-b"
LINKED_SUFFIX = "-linked"
NO_EXCLUDES_NAME = "no-excludes"
INSTRUCTIONS_SOURCE_NAME = "root-instructions.md"
ENTRIES_SOURCE_NAME = "exclude-entries.txt"
GIT_PROGRAM = "git"
GIT_SUCCESS = 0
COMMAND_FLAG = "-c"
#: Every git call names its directory, absolute and inside the world (`FixtureGit.attempt`).
DIRECTORY_FLAG = "-C"
GIT_DIR_NAME = ".git"
EXCLUDES_SETTING = "core.excludesFile={path}"
TRUNK = "main"
INIT: Tuple[str, ...] = ("init", "--quiet", "-b", TRUNK)
ADD_ALL: Tuple[str, ...] = ("add", "--all")
COMMIT: Tuple[str, ...] = ("commit", "--quiet", "-m")
TARGET_COMMIT = "Start the target"
WORKTREE_ADD: Tuple[str, ...] = ("worktree", "add", "--quiet", "--detach")
COMMON_DIR: Tuple[str, ...] = ("rev-parse", "--git-common-dir")
SHOW_TOPLEVEL: Tuple[str, ...] = ("rev-parse", "--show-toplevel")
REV_PARSE_HEAD: Tuple[str, ...] = ("rev-parse", "HEAD")
LS_FILES: Tuple[str, ...] = ("ls-files", "-z", "--")
#: One line per untracked file, whatever the host's `status.showUntrackedFiles` (git-scm.com/docs/git-status).
STATUS_ALL: Tuple[str, ...] = ("status", "--porcelain", "--untracked-files=all")
#: `<source> NUL <linenum> NUL <pattern> NUL <pathname> NUL` per matched path (git-scm.com/docs/git-check-ignore);
#: git refuses `-z` without `--stdin`, so each call reads its one path, NUL-terminated, from standard input.
CHECK_IGNORE: Tuple[str, ...] = ("check-ignore", "-v", "-z", "--stdin")
INFO_DIR_NAME = "info"
EXCLUDE_NAME = "exclude"

# --- The steps the sequence records ---------------------------------------------------------------------------------
STEP_GET_A = "get in A before set"
STEP_GET_A_LINKED = "get in A's worktree before set"
STEP_SET = "set --mode no-commit in A"
STEP_EXCLUDE = "exclude --entries-file through bash in A"
STEP_MARKER = "marker --line in A"
STEP_INSTRUCTIONS = "instructions --from in A"
STEP_GET_A_AFTER = "get from A's scripts/install_mode.py in A"
STEP_GET_A_LINKED_AFTER = "get from A's scripts/install_mode.py in A's worktree"
STEP_GET_B = "get in B"
STEP_GET_B_LINKED = "get in B's worktree"
STEP_EXCLUDE_B = "positional exclude /venv through bash in B"
#: What `get` prints at each of its steps (AC-5.3).
GET_ANSWERS: Tuple[Tuple[str, str], ...] = (
    (STEP_GET_A, NOT_INSTALLED),
    (STEP_GET_A_LINKED, NOT_INSTALLED),
    (STEP_GET_A_AFTER, MODE_NO_COMMIT),
    (STEP_GET_A_LINKED_AFTER, MODE_NO_COMMIT),
    (STEP_GET_B, MODE_COMMITTED),
    (STEP_GET_B_LINKED, MODE_COMMITTED),
)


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


def run_step(
    *,
    argv: Sequence[str],
    cwd: Path,
    stdin_text: str = update_e2e.NO_INPUT,
    timeout_seconds: float = update_e2e.CHILD_TIMEOUT_SECONDS,
) -> Step:
    """`argv` from `cwd`, `stdin_text` on its standard input, through `run_bounded` of the update check's end-to-end
    module."""
    completed = update_e2e.run_bounded(argv=list(argv), cwd=cwd, stdin_text=stdin_text, timeout_seconds=timeout_seconds)
    return Step(argv=tuple(argv), cwd=cwd, status=completed.returncode, output=completed.stdout, log=completed.stderr)


def shell_environment() -> Dict[str, str]:
    """`child_environment` of the update check's end-to-end module without `CONVERSION_SWITCHES`; nothing is set."""
    inherited = update_e2e.child_environment()
    return {name: value for name, value in inherited.items() if name.upper() not in CONVERSION_SWITCHES}


def run_through_bash(
    *, bash: str, argv: Sequence[str], cwd: Path, timeout_seconds: float = update_e2e.CHILD_TIMEOUT_SECONDS
) -> Step:
    """`argv` from `cwd` as `bash -c 'exec "$0" "$@"' <argv>`, as an operator's shell runs it (issue #231): bounded,
    both streams captured as text, nothing on standard input, the environment `shell_environment`'s; an argument
    holding a wildcard fails on an assertion before bash starts."""
    globbed = [argument for argument in argv if any(character in argument for character in GLOB_CHARACTERS)]
    assert not globbed, f"{globbed} hold a wildcard, which a bash started from Python receives expanded"
    command = (bash, BASH_COMMAND_FLAG, EXEC_ARGUMENTS, *argv)
    try:
        completed = subprocess.run(
            args=list(command),
            cwd=str(cwd),
            env=shell_environment(),
            input=update_e2e.NO_INPUT,
            capture_output=True,
            encoding=TEXT_ENCODING,
            errors=DECODE_ERRORS,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as expired:
        raise AssertionError(f"{list(command)} in {cwd} did not end within {timeout_seconds} s") from expired
    return Step(argv=command, cwd=cwd, status=completed.returncode, output=completed.stdout, log=completed.stderr)


def write_bytes(*, path: Path, data: bytes) -> None:
    """Write `data` byte for byte, creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def read_optional(*, path: Path) -> Optional[bytes]:
    """The bytes of the file `path`, None when it is not a file."""
    return path.read_bytes() if path.is_file() else None


def text_lines(*, data: Optional[bytes]) -> List[str]:
    """`data` split at each line feed, nothing else dropped."""
    return (data or b"").decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split(sep=LINE_FEED)


def exclude_lines(*, data: Optional[bytes]) -> List[str]:
    """`data`'s lines as git reads an exclude file: one carriage return at a line's end dropped (design D3)."""
    return [line[: -len(CARRIAGE_RETURN)] if line.endswith(CARRIAGE_RETURN) else line for line in text_lines(data=data)]


class FixtureGit:
    """Every git call of the fixture and of the oracles: named by `-C` and run from an absolute directory inside the
    world's base, with `UpdateProject.identity`'s options and an empty `core.excludesFile`, through `run_bounded`."""

    def __init__(self, *, base: Path) -> None:
        assert base.is_absolute(), f"the world's base {base} is not an absolute path"
        self.base = base
        self.options = update_e2e.UpdateProject(root=base, client=update_e2e.CLAUDE_CLIENT)
        self.options.no_hooks.mkdir(parents=True, exist_ok=True)
        self.no_excludes = base / NO_EXCLUDES_NAME
        write_bytes(path=self.no_excludes, data=b"")

    def inside(self, *, path: Path) -> bool:
        """`path` is absolute and is the world's base or lies under it."""
        return path.is_absolute() and (path == self.base or self.base in path.parents)

    def attempt(self, *, cwd: Path, args: Sequence[str], stdin_text: str = update_e2e.NO_INPUT) -> Step:
        """One git command, `stdin_text` on its standard input, whose failure the caller judges."""
        assert self.inside(path=cwd), f"git {' '.join(args)} would run in {cwd}, outside the world {self.base}"
        excludes = EXCLUDES_SETTING.format(path=self.no_excludes.as_posix())
        argv = [GIT_PROGRAM, DIRECTORY_FLAG, str(cwd), *self.options.identity(), COMMAND_FLAG, excludes, *args]
        return run_step(argv=argv, cwd=cwd, stdin_text=stdin_text, timeout_seconds=update_e2e.GIT_TIMEOUT_SECONDS)

    def assert_own_repository(self, *, checkout: Path) -> None:
        """`checkout` lies under the world's base, holds its own `.git` and is the top level git names there, so no
        command run in it can fall back to a repository that encloses it, such as this checkout."""
        assert self.base in checkout.parents, f"{checkout} is not under the world {self.base}"
        assert (checkout / GIT_DIR_NAME).exists(), f"{checkout} holds no {GIT_DIR_NAME} of its own"
        top = Path(self.git(cwd=checkout, args=SHOW_TOPLEVEL).strip())
        assert top.samefile(other_path=checkout), f"{checkout} is not its own repository's top level; git names {top}"

    def git(self, *, cwd: Path, args: Sequence[str]) -> str:
        """One git command; a failure is an assertion that names it."""
        step = self.attempt(cwd=cwd, args=args)
        assert step.status == GIT_SUCCESS, f"git {' '.join(args)} failed; {step.described()}"
        return step.output

    def common_dir(self, *, cwd: Path) -> Path:
        """What `git rev-parse --git-common-dir` names for `cwd`, resolved; a relative answer is relative to `cwd`."""
        return (cwd / self.git(cwd=cwd, args=COMMON_DIR).strip()).resolve()


def operator_bash(*, git: FixtureGit) -> str:
    """The bash Claude Code's shell is (issue #231): on Windows Git for Windows' `bin/bash.exe`, three directories above
    `git --exec-path`, never `shutil.which("bash")`, which can name WSL's launcher or `usr/bin/bash.exe`; elsewhere
    `bash` on PATH."""
    if not ON_WINDOWS:
        assert shutil.which(cmd=BASH_PROGRAM) is not None, BASH_MISSING
        return BASH_PROGRAM
    exec_path = Path(git.git(cwd=git.base, args=EXEC_PATH).strip())
    bash = exec_path.parents[INSTALL_LEVEL] / GIT_BIN_DIR_NAME / GIT_BASH_NAME
    assert bash.is_file(), f"{bash}, three directories above git --exec-path {exec_path}, is not Git for Windows' bash"
    return str(bash)


# --- The repositories -----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Repository:
    """One target: its main checkout, its linked worktree and its git common directory."""

    name: str
    root: Path
    linked: Path
    common: Path

    @property
    def exclude_file(self) -> Path:
        """The clone's exclude file, which git reads for every worktree of the clone (design D3)."""
        return self.common / INFO_DIR_NAME / EXCLUDE_NAME

    @property
    def record_file(self) -> Path:
        return self.common / RECORD_NAME


def seed_exclude(*, path: Path) -> None:
    """`SEEDED_LINE` appended to the exclude file `path` (created where absent), the file ending in a line feed."""
    prior = read_optional(path=path) or b""
    if prior and not prior.endswith(LF):
        prior += LF
    write_bytes(path=path, data=prior + SEEDED_LINE.encode(encoding=TEXT_ENCODING) + LF)


def build_repository(*, git: FixtureGit, root: Path, name: str, files: Mapping[str, bytes]) -> Repository:
    """`files` committed once in a new repository `name` under `root`, its exclude file seeded, and a linked worktree
    outside it that names the same git common directory. No file is written and no add, commit or `worktree add` runs
    before the new repository is proved its own (`FixtureGit.assert_own_repository`), and the exclude file is seeded
    only inside the world, so the fixture never writes into a repository that encloses it, such as this checkout."""
    checkout = root / name
    linked = root / f"{name}{LINKED_SUFFIX}"
    git.git(cwd=root, args=[*INIT, checkout.as_posix()])
    git.assert_own_repository(checkout=checkout)
    for relative, data in files.items():
        write_bytes(path=checkout / relative, data=data)
    git.git(cwd=checkout, args=ADD_ALL)
    git.git(cwd=checkout, args=[*COMMIT, TARGET_COMMIT])
    common = git.common_dir(cwd=checkout)
    assert git.inside(path=common), f"{checkout} names the git common directory {common}, outside the world"
    seed_exclude(path=common / INFO_DIR_NAME / EXCLUDE_NAME)
    git.git(cwd=checkout, args=[*WORKTREE_ADD, linked.as_posix()])
    git.assert_own_repository(checkout=linked)
    shared = git.common_dir(cwd=linked)
    assert shared.samefile(other_path=common), f"{linked} names the git common directory {shared}, not {common}"
    return Repository(name=name, root=checkout, linked=linked, common=common)


@dataclass(frozen=True)
class TargetState:
    """What A holds at one moment: HEAD, every tracked file's bytes, the full status, the exclude file's bytes, and
    whether a root `CLAUDE.md` exists."""

    head: str
    tracked: Dict[str, Optional[bytes]]
    status: str
    exclude: Optional[bytes]
    shared_instructions: bool


def state_of(*, git: FixtureGit, repository: Repository) -> TargetState:
    root = repository.root
    listing = git.git(cwd=root, args=LS_FILES)
    return TargetState(
        head=git.git(cwd=root, args=REV_PARSE_HEAD).strip(),
        tracked={name: read_optional(path=root / name) for name in listing.split(sep=NUL) if name},
        status=git.git(cwd=root, args=STATUS_ALL),
        exclude=read_optional(path=repository.exclude_file),
        shared_instructions=(root / SHARED_INSTRUCTIONS).exists(),
    )


# --- The world and the sequence -------------------------------------------------------------------------------------


@dataclass
class World:
    """The built world: its root, A and B, the instructions file and the entries file outside A, each step's outcome,
    A's state before and after the sequence, each written path's `check-ignore` call, the marker's `ls-files` output,
    B's exclude bytes before and after its positional `exclude`, and the assertions that stopped a part of the
    sequence."""

    root: Path
    a: Repository
    b: Repository
    instructions_source: Path
    entries_source: Path
    steps: Dict[str, Step] = field(default_factory=dict)
    before: Optional[TargetState] = None
    after: Optional[TargetState] = None
    ignored: Dict[str, Step] = field(default_factory=dict)
    marker_listing: Optional[str] = None
    b_excludes: Optional[Tuple[Optional[bytes], Optional[bytes]]] = None
    problems: List[str] = field(default_factory=list)


class NoCommitSequence:
    """The design's sequence on A and on B, recorded in the `World`. A failed fixture git call or a missing script
    stops that part of the sequence and is recorded as a problem."""

    def __init__(self, *, world: World, git: FixtureGit, scripts_source: Path, bash: str) -> None:
        self.world = world
        self.git = git
        self.scripts_source = scripts_source
        self.bash = bash

    def run_all(self) -> None:
        for part in (self.on_a, self.on_b):
            try:
                part()
            except AssertionError as error:
                self.world.problems.append(str(error))

    def mode_script(
        self,
        *,
        key: str,
        cwd: Path,
        arguments: Sequence[str],
        script: Optional[str] = None,
        through_bash: bool = False,
    ) -> None:
        """`python <script> <arguments>` from `cwd`, through the operator's bash with `through_bash`, recorded under
        `key`; `script`, the checkout's by default, must be a file there."""
        path = script or str(self.scripts_source / SCRIPT_NAME)
        assert self.git.inside(path=cwd), f"{key} would run in {cwd}, outside the world {self.git.base}"
        assert (cwd / path).is_file(), f"{cwd / path} is not a file, so {key} cannot run"
        argv = (sys.executable, path, *arguments)
        step = run_through_bash(bash=self.bash, argv=argv, cwd=cwd) if through_bash else run_step(argv=argv, cwd=cwd)
        self.world.steps[key] = step

    def place(self, *, root: Path) -> None:
        """The four scripts copied into `scripts/` as Parts 2.2 and 5.3 copy them, and a file under a new `.claude/`."""
        for name in PLACED_SCRIPTS:
            source = self.scripts_source / name
            assert source.is_file(), f"{source} is not a file, so it cannot be placed in {root / SCRIPTS_DIR_NAME}"
            write_bytes(path=root / SCRIPTS_DIR_NAME / name, data=source.read_bytes())
        write_bytes(path=root / CLAUDE_FILE, data=CLAUDE_FILE_BYTES)

    def on_a(self) -> None:
        world = self.world
        a = world.a
        world.before = state_of(git=self.git, repository=a)
        self.mode_script(key=STEP_GET_A, cwd=a.root, arguments=(VERB_GET,))
        self.mode_script(key=STEP_GET_A_LINKED, cwd=a.linked, arguments=(VERB_GET,))
        self.mode_script(key=STEP_SET, cwd=a.root, arguments=(VERB_SET, OPTION_MODE, MODE_NO_COMMIT))
        entries = (VERB_EXCLUDE, OPTION_ENTRIES_FILE, str(world.entries_source))
        self.mode_script(key=STEP_EXCLUDE, cwd=a.root, arguments=entries, through_bash=True)
        self.place(root=a.root)
        self.mode_script(key=STEP_MARKER, cwd=a.root, arguments=(VERB_MARKER, OPTION_LINE, MARKER_LINE))
        instructions = (VERB_INSTRUCTIONS, OPTION_FROM, str(world.instructions_source))
        self.mode_script(key=STEP_INSTRUCTIONS, cwd=a.root, arguments=instructions)
        self.mode_script(key=STEP_GET_A_AFTER, cwd=a.root, arguments=(VERB_GET,), script=INSTALLED_SCRIPT)
        own_copy = str(a.root / INSTALLED_SCRIPT)
        self.mode_script(key=STEP_GET_A_LINKED_AFTER, cwd=a.linked, arguments=(VERB_GET,), script=own_copy)
        world.after = state_of(git=self.git, repository=a)
        world.ignored = {
            path: self.git.attempt(cwd=a.root, args=CHECK_IGNORE, stdin_text=f"{path}{NUL}") for path in WRITTEN_PATHS
        }
        world.marker_listing = self.git.git(cwd=a.root, args=[*LS_FILES, MARKER_PATH])

    def on_b(self) -> None:
        b = self.world.b
        self.mode_script(key=STEP_GET_B, cwd=b.root, arguments=(VERB_GET,))
        self.mode_script(key=STEP_GET_B_LINKED, cwd=b.linked, arguments=(VERB_GET,))
        before = read_optional(path=b.exclude_file)
        positional = (VERB_EXCLUDE, POSITIONAL_ENTRY)
        self.mode_script(key=STEP_EXCLUDE_B, cwd=b.root, arguments=positional, through_bash=True)
        self.world.b_excludes = (before, read_optional(path=b.exclude_file))


def build_world(*, root: Path, scripts_source: Path) -> World:
    """A, B, the instructions file and the entries file under `root` (resolved, so every git argument is absolute),
    then the sequence with the scripts of `scripts_source`, its `exclude` steps through `operator_bash`."""
    assert shutil.which(cmd=GIT_PROGRAM) is not None, update_e2e.GIT_MISSING
    root = root.resolve()
    git = FixtureGit(base=root)
    bash = operator_bash(git=git)
    a = build_repository(git=git, root=root, name=REPOSITORY_A, files=TARGET_FILES)
    b = build_repository(git=git, root=root, name=REPOSITORY_B, files={**TARGET_FILES, MARKER_PATH: MARKER_BYTES})
    source = root / INSTRUCTIONS_SOURCE_NAME
    write_bytes(path=source, data=INSTRUCTIONS_BYTES)
    entries = root / ENTRIES_SOURCE_NAME
    write_bytes(path=entries, data=ENTRIES_BYTES)
    world = World(root=root, a=a, b=b, instructions_source=source, entries_source=entries)
    NoCommitSequence(world=world, git=git, scripts_source=scripts_source, bash=bash).run_all()
    return world


class LazyWorld:
    """The module's one `World`, built by the first test that asks for it, so a failure of the build fails that test
    on its own assertion; a later test gets the same failure without building again."""

    def __init__(self, *, factory: pytest.TempPathFactory, scripts_source: Path = SCRIPTS_SOURCE) -> None:
        self.factory = factory
        self.scripts_source = scripts_source
        self.built: Optional[World] = None
        self.failure: Optional[str] = None

    def result(self) -> World:
        if self.failure is not None:
            raise AssertionError(f"the end-to-end world could not be built: {self.failure}")
        if self.built is None:
            try:
                root = self.factory.mktemp(basename=WORLD_DIR_NAME)
                self.built = build_world(root=root, scripts_source=self.scripts_source)
            except Exception as error:
                self.failure = f"{type(error).__name__}: {error}"
                raise
        return self.built


@pytest.fixture(scope="module")
def world(tmp_path_factory: pytest.TempPathFactory) -> LazyWorld:
    """The module's world, built on first use inside a test body (as `e2e_installer.py`'s `scenario`)."""
    return LazyWorld(factory=tmp_path_factory)


def assert_script_present() -> None:
    assert SCRIPT.is_file(), MISSING_SCRIPT


# --- Reading the record ---------------------------------------------------------------------------------------------


def report(*, failures: Sequence[str]) -> str:
    return LINE_FEED.join(failures)


def stopped(*, world: World) -> str:
    return f"; the sequence stopped: {'; '.join(world.problems)}" if world.problems else ""


def exit_failures(*, world: World, key: str) -> List[str]:
    step = world.steps.get(key)
    if step is None:
        return [f"{key} is not recorded{stopped(world=world)}"]
    return [] if step.status == EXIT_SUCCESS else [f"{key} exits {step.status}, not {EXIT_SUCCESS}: {step.described()}"]


def lines_failures(*, world: World, key: str, lines: Sequence[str]) -> List[str]:
    """`key` exited 0 and printed exactly `lines` on standard output (design D3)."""
    failures = exit_failures(world=world, key=key)
    step = world.steps.get(key)
    if step is not None and step.lines() != list(lines):
        failures.append(f"{key} prints {step.lines()}, not {list(lines)}: {step.described()}")
    return failures


def confirmation_failures(*, world: World, key: str, line: str) -> List[str]:
    """`key` exited 0 and printed its confirmation `line` among its lines (design D3)."""
    failures = exit_failures(world=world, key=key)
    step = world.steps.get(key)
    if step is not None and line not in step.lines():
        failures.append(f"{key} does not print {line!r}: {step.described()}")
    return failures


def states_of(*, world: World) -> Tuple[Optional[Tuple[TargetState, TargetState]], List[str]]:
    """A's states before and after the sequence and no failure, or None and the failure that they are missing."""
    if world.before is None or world.after is None:
        return None, [f"A's state before and after the sequence is not recorded{stopped(world=world)}"]
    return (world.before, world.after), []


# --- AC-5.1 and AC-5.3: the mode record and `get` -------------------------------------------------------------------


def record_failures(*, repository: Repository) -> List[str]:
    """The record lies in `repository`'s git common directory and is one JSON object whose `mode` is `no-commit`
    (design D2)."""
    path = repository.record_file
    data = read_optional(path=path)
    if data is None:
        return [f"{path} is not written: set recorded no mode in the git common directory"]
    try:
        document = json.loads(s=data.decode(encoding=TEXT_ENCODING))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        return [f"{path} is not UTF-8 JSON: {error}"]
    if not isinstance(document, dict) or document.get(FIELD_MODE) != MODE_NO_COMMIT:
        return [f"{path} holds {document!r}, not an object whose {FIELD_MODE} is {MODE_NO_COMMIT!r}"]
    return []


def test_set_records_the_mode_in_the_git_common_directory(world: LazyWorld) -> None:
    """AC-5.1: `set --mode no-commit` exits 0 printing `recorded no-commit`; the record in A's git common directory is
    one JSON object whose `mode` is `no-commit` (design D2); `get` then prints `no-commit`."""
    assert_script_present()
    built = world.result()
    failures = lines_failures(world=built, key=STEP_SET, lines=(LINE_RECORDED.format(mode=MODE_NO_COMMIT),))
    failures.extend(record_failures(repository=built.a))
    failures.extend(lines_failures(world=built, key=STEP_GET_A_AFTER, lines=(MODE_NO_COMMIT,)))
    assert failures == [], report(failures=failures)


def test_get_answers_alike_in_the_checkout_and_its_linked_worktree(world: LazyWorld) -> None:
    """AC-5.3: `get` prints `not-installed` in A and in A's worktree before `set`, `no-commit` in both after it (A's
    own `scripts/install_mode.py`, from the checkout and from the worktree), and `committed` in B and in B's worktree,
    where only the tracked marker answers: B holds no record."""
    assert_script_present()
    built = world.result()
    failures = [
        problem for key, answer in GET_ANSWERS for problem in lines_failures(world=built, key=key, lines=(answer,))
    ]
    if built.b.record_file.exists():
        failures.append(f"{built.b.record_file} exists: get wrote a record where no mode was set")
    assert failures == [], report(failures=failures)


# --- AC-2.1: no tracked file changed, no commit, the status empty ---------------------------------------------------


def clean_tree_failures(*, world: World) -> List[str]:
    """A's status printed nothing before the sequence and prints nothing after it; every tracked file holds its bytes;
    HEAD did not move."""
    states, failures = states_of(world=world)
    if states is None:
        return failures
    before, after = states
    if before.status:
        failures.append(f"A's status prints {before.status!r} before the sequence: the fixture is not clean")
    if after.status:
        failures.append(f"git status --porcelain --untracked-files=all prints {after.status!r} after the sequence")
    changed = sorted(
        path
        for path in {*before.tracked, *after.tracked}
        if path not in before.tracked or path not in after.tracked or before.tracked[path] != after.tracked[path]
    )
    if changed:
        failures.append(f"the tracked files {changed} changed")
    if after.head != before.head:
        failures.append(f"HEAD moved from {before.head} to {after.head}: the sequence created a commit")
    return failures


def test_the_no_commit_steps_leave_the_tracked_files_and_the_status_as_they_were(world: LazyWorld) -> None:
    """AC-2.1, issue #231 AC-2: in A, whose `git status --porcelain --untracked-files=all` printed nothing before the
    sequence, it prints nothing after it, step 3's `exclude` having run through bash; every tracked file's bytes and
    `git rev-parse HEAD` equal those before it; and the sequence ran to its end."""
    assert_script_present()
    built = world.result()
    failures = [f"the sequence stopped: {problem}" for problem in built.problems]
    failures.extend(clean_tree_failures(world=built))
    assert failures == [], report(failures=failures)


# --- AC-2.2: every written path excluded by the clone's exclude file ------------------------------------------------


def appended_entries(*, before: Optional[bytes]) -> List[str]:
    """The entries of `APPENDED_ENTRIES` the exclude file `before` does not hold as a whole line (design D3)."""
    held = exclude_lines(data=before)
    return [entry for entry in APPENDED_ENTRIES if entry not in held]


def exclude_file_failures(*, world: World) -> List[str]:
    """The seeded line is still a line of A's exclude file, which holds its prior bytes and then each appended entry
    once, in the order given, each ending in a line feed (the prior bytes end in one)."""
    states, failures = states_of(world=world)
    if states is None:
        return failures
    before, after = states
    path = world.a.exclude_file
    if SEEDED_LINE not in exclude_lines(data=after.exclude):
        failures.append(f"the seeded line {SEEDED_LINE!r} is gone from {path}: {after.exclude!r}")
    added = appended_entries(before=before.exclude)
    expected = (before.exclude or b"") + b"".join(
        f"{entry}{LINE_FEED}".encode(encoding=TEXT_ENCODING) for entry in added
    )
    if after.exclude != expected:
        failures.append(f"{path} holds {after.exclude!r}, not its prior bytes then each entry once: {expected!r}")
    return failures


def ignore_source_failures(*, world: World, path: str) -> List[str]:
    """`git check-ignore -v -z --stdin` of `path` alone in A exited 0, and its first NUL-separated field, the source,
    joined to A's root, is the same file as the clone's exclude file (git-scm.com/docs/git-check-ignore, `<source>`)."""
    step = world.ignored.get(path)
    if step is None:
        return [f"check-ignore of {path} is not recorded{stopped(world=world)}"]
    if step.status != GIT_SUCCESS:
        return [f"{path} is not ignored: {step.described()}"]
    source = world.a.root / step.output.split(sep=NUL)[0]
    exclude = world.a.exclude_file
    if not (source.is_file() and exclude.is_file() and source.samefile(other_path=exclude)):
        return [f"{path} is ignored by {source}, not by the clone's exclude file {exclude}: {step.described()}"]
    return []


def test_every_written_path_is_excluded_by_the_clone_exclude_file(world: LazyWorld) -> None:
    """AC-2.2, issue #231 AC-1: `exclude --entries-file` through bash exits 0 printing `excluded <entry>` for each
    entry of the file, in order; A's exclude file keeps the seeded line and every byte it held, then holds each entry
    the sequence appended once, as the file gives it; and for every path the sequence wrote (the `.claude/` file, the
    four scripts, the marker, `CLAUDE.local.md`) one `git check-ignore -v -z` call names the clone's exclude file as
    its source."""
    assert_script_present()
    built = world.result()
    added = appended_entries(before=built.before.exclude if built.before is not None else None)
    printed = [LINE_EXCLUDED.format(entry=entry) for entry in EXCLUDE_ENTRIES if entry in added]
    failures = lines_failures(world=built, key=STEP_EXCLUDE, lines=printed)
    failures.extend(exclude_file_failures(world=built))
    absent = [path for path in WRITTEN_PATHS if not (built.a.root / path).is_file()]
    if absent:
        failures.append(f"the sequence did not write {absent} in {built.a.root}{stopped(world=built)}")
    for path in WRITTEN_PATHS:
        failures.extend(ignore_source_failures(world=built, path=path))
    assert failures == [], report(failures=failures)


# --- AC-3.1, AC-3.2: the root instructions in CLAUDE.local.md -------------------------------------------------------


def shared_instructions_failures(*, world: World) -> List[str]:
    """A has no root `CLAUDE.md` before the sequence and none after it (AC-3.1)."""
    states, failures = states_of(world=world)
    if states is None:
        return failures
    present = [state.shared_instructions for state in states]
    if present != [False, False]:
        failures.append(f"{SHARED_INSTRUCTIONS} exists before and after the sequence: {present}, not [False, False]")
    return failures


def test_claude_local_md_holds_the_root_instructions_and_imports_agents_md(world: LazyWorld) -> None:
    """AC-3.1 and AC-3.2: `instructions --from` exits 0 printing `wrote CLAUDE.local.md`; A's `CLAUDE.local.md` ends
    with the fixture file's text and holds exactly one line that is exactly `@AGENTS.md`, A having a root `AGENTS.md`;
    and `CLAUDE.md` is absent before and after."""
    assert_script_present()
    built = world.result()
    wrote = LINE_WROTE.format(path=LOCAL_INSTRUCTIONS)
    failures = confirmation_failures(world=built, key=STEP_INSTRUCTIONS, line=wrote)
    local = built.a.root / LOCAL_INSTRUCTIONS
    data = read_optional(path=local)
    if data is None:
        failures.append(f"{local} is not written")
    elif not data.endswith(INSTRUCTIONS_BYTES):
        failures.append(f"{local} holds {data!r}, which does not end with the fixture file's {INSTRUCTIONS_BYTES!r}")
    imports = [line for line in text_lines(data=data) if line == AGENTS_IMPORT]
    if len(imports) != 1:
        failures.append(f"{local} holds {len(imports)} lines that are exactly {AGENTS_IMPORT!r}, not one: {data!r}")
    failures.extend(shared_instructions_failures(world=built))
    assert failures == [], report(failures=failures)


# --- AC-4.1: the marker untracked and excluded ----------------------------------------------------------------------


def test_the_marker_is_written_untracked_and_excluded(world: LazyWorld) -> None:
    """AC-4.1: `marker --line` exits 0 printing `wrote .claude/FRAMEWORK_COMMIT`; A's `.claude/FRAMEWORK_COMMIT` holds
    the fixed line and a line feed; `git ls-files` does not list it; and its `git check-ignore -v -z` source is the
    clone's exclude file."""
    assert_script_present()
    built = world.result()
    failures = confirmation_failures(world=built, key=STEP_MARKER, line=LINE_WROTE.format(path=MARKER_PATH))
    marker = built.a.root / MARKER_PATH
    data = read_optional(path=marker)
    if data != MARKER_BYTES:
        failures.append(f"{marker} holds {data!r}, not {MARKER_BYTES!r}")
    if built.marker_listing is None:
        failures.append(f"git ls-files -- {MARKER_PATH} is not recorded{stopped(world=built)}")
    elif built.marker_listing:
        failures.append(f"git ls-files lists the marker: {built.marker_listing!r}")
    failures.extend(ignore_source_failures(world=built, path=MARKER_PATH))
    assert failures == [], report(failures=failures)


# --- Issue #231 AC-3, UB-1: a positional anchored entry through bash ------------------------------------------------


def refused_drive_path_failures(*, step: Step, before: Optional[bytes], after: Optional[bytes]) -> List[str]:
    """Windows: Git Bash handed the script the drive path it makes of `/venv`, so `exclude` exits 1, its standard
    error names that drive path and `--entries-file`, it prints nothing, and B's exclude file is byte-identical."""
    failures = []
    if step.status != EXIT_REFUSED:
        failures.append(f"{STEP_EXCLUDE_B} exits {step.status}, not {EXIT_REFUSED}: {step.described()}")
    if CONVERTED_ENTRY_RE.search(string=step.log) is None:
        failures.append(f"{STEP_EXCLUDE_B}'s standard error names no drive path ending in /{VENV_NAME}: {step.log!r}")
    if OPTION_ENTRIES_FILE not in step.log:
        failures.append(f"{STEP_EXCLUDE_B}'s standard error does not name {OPTION_ENTRIES_FILE}: {step.log!r}")
    if step.lines():
        failures.append(f"{STEP_EXCLUDE_B} prints {step.lines()}, not nothing")
    if after != before:
        failures.append(f"B's exclude file held {before!r} and holds {after!r}: the refused entry was written")
    return failures


def appended_entry_failures(*, world: World, before: Optional[bytes], after: Optional[bytes]) -> List[str]:
    """Elsewhere no shell rewrites the argument, so `exclude` exits 0 printing `excluded /venv`, and B's exclude file
    holds its prior bytes (which end in a line feed) and then `/venv` and a line feed (UB-1)."""
    printed = (LINE_EXCLUDED.format(entry=POSITIONAL_ENTRY),)
    failures = lines_failures(world=world, key=STEP_EXCLUDE_B, lines=printed)
    expected = (before or b"") + f"{POSITIONAL_ENTRY}{LINE_FEED}".encode(encoding=TEXT_ENCODING)
    if after != expected:
        failures.append(f"B's exclude file holds {after!r}, not its prior bytes then {POSITIONAL_ENTRY}: {expected!r}")
    return failures


def test_a_positional_entry_through_bash_is_refused_on_windows_and_appended_elsewhere(world: LazyWorld) -> None:
    """Issue #231 AC-3, UB-1: positional `exclude /venv` runs through the operator's bash in B, its environment without
    `MSYS2_ARG_CONV_EXCL` and `MSYS_NO_PATHCONV`. The oracle is fixed by `sys.platform`: on Windows it exits 1, its
    standard error naming the drive path Git Bash made of `/venv` and `--entries-file`, prints nothing, and B's
    exclude file is byte-identical; elsewhere it exits 0 printing `excluded /venv` and appends `/venv`."""
    assert_script_present()
    built = world.result()
    step = built.steps.get(STEP_EXCLUDE_B)
    if step is None or built.b_excludes is None:
        failures = [f"{STEP_EXCLUDE_B} is not recorded{stopped(world=built)}"]
    elif ON_WINDOWS:
        before, after = built.b_excludes
        failures = refused_drive_path_failures(step=step, before=before, after=after)
    else:
        before, after = built.b_excludes
        failures = appended_entry_failures(world=built, before=before, after=after)
    assert failures == [], report(failures=failures)
