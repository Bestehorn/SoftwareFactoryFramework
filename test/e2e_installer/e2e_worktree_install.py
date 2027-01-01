"""End-to-end check of the worktree install (issue #178, ``tasks.md`` task 1.2; AC-1.3, AC-2.1, AC-2.2, AC-2.4, AC-2.5,
AC-3.1, AC-3.2, AC-3.3, AC-5.1, AC-6.1, AC-6.2, UB-2 and UB-3; design § Testing Strategy "End to end", with the oracles
of P-2.1, P-2.2, P-2.4, P-2.5, P-3.1, P-3.2, P-6.1 and P-6.2).

``test/e2e_installer/pytest.ini`` collects this module; the default collection never does. It follows
``e2e_no_commit_git_hooks.py`` and ``e2e_framework_root.py``: at import it loads
``src/payload/test/test_framework_update_check_e2e.py`` by path, under a ``sys.modules`` key of this module's own, for
``child_environment`` (this process's environment without any ``GIT_`` variable, ``CLAUDE_PROJECT_DIR``,
``KIRO_PROJECT_DIR`` and ``PYTHONPATH``), ``run_bounded``'s bounds and encoding, and ``UpdateProject.identity``'s
options (hooks off, a fixed user, no signing, no newline conversion, ``main``). ``run_bounded`` takes no ``env``
argument, so ``run_child`` is its shape with the isolation's mapping as the child's whole environment. No framework
module is imported: this checkout's ``install_mode.py`` and the target's copies of ``install_mode.py`` and ``hooks.py``
run as ``sys.executable`` children, and the PreToolUse hook is started from the args its local settings file records.

The isolation: ``system.gitconfig``, empty, and ``global.gitconfig``, which holds only the default branch, the user and
``core.excludesFile`` naming the empty ``no-excludes``, so no host ignore list reaches a child's git. Every child gets
them through its ``env`` argument as ``GIT_CONFIG_SYSTEM`` and ``GIT_CONFIG_GLOBAL`` beside ``child_environment()``;
neither this process's environment nor a shell's is ever set. ``CLAUDE_PROJECT_DIR`` is in the mapping of the E2 and E6
launches only. Every fixture git call names its directory with ``-C``, an absolute path inside the world, and carries
the identity options and ``core.excludesFile`` naming the empty file (``FixtureGit``); nothing is written into a
repository before ``FixtureGit.assert_own_repository`` or ``assert_own_bare`` proves it its own. Everything is local:
the remote is a bare repository under pytest's temporary directory; no network, no forge, no credential, no person.

The world (``World``) is built once per module, lazily, by the first row that asks for it (``LazyWorld``), in a
directory of pytest's ``tmp_path_factory``. The sequence (``WorktreeSequence``):

1. Fixture step 1: the bare ``remote.git``; ``target/``, a repository with a tracked ``README.md`` and one commit on
   ``main``, ``origin`` the remote, pushed, then fetched, so ``origin/main`` exists.
2. Fixture step 2, the hidden install from the target's top as Rule 8 writes it: this checkout's ``install_mode.py``
   ``set --mode no-commit`` and ``exclude`` with ``EXCLUDE_ENTRIES``; ``PLACED_SCRIPTS`` copied into
   ``target/scripts/``, ``src/hooks/*.py`` and ``CONTRACT_VERSION`` into ``target/.claude/hooks/``,
   ``clients/claude/rules/*.md`` into ``target/.claude/rules/``; ``target/.claude/settings.local.json`` holding a
   ``permissions`` object and an ``env`` object whose ``TMPDIR``, ``TEMP`` and ``TMP`` name ``<target>/tmp/os-temp``;
   then ``.claude/hooks/hooks.py registration --local --no-commit``. Fixture checks: ``.claude/hooks/hooks.py
   selftest`` there exits 0, and the target's status is empty.
3. E1: the bytes of every file under the target outside ``.git`` (the files the fixture placed), and the UB-3 records
   of the git common directory, with ``git config --local --get core.hooksPath``.
4. E2: ``git worktree add .claude/worktrees/issue-7 -b issue-7-worktree-install origin/main`` from the target's top (the
   flows' form); ``git worktree list --porcelain`` names it (a fixture check of E7's oracle); the PreToolUse args of the
   target's local settings file (the one Claude Code reads for the worktree off Windows; on Windows the worktree has no
   such file yet) started with ``sys.executable`` in place of ``command``, ``CLAUDE_PROJECT_DIR`` the worktree, the
   worktree as the working directory and the ``git commit --no-verify -m x`` payload; then the "before" half of E3's
   snapshot: the worktree's tracked files with their bytes, and every file of the world outside the worktree.
5. E3: ``scripts/install_mode.py get``, then ``scripts/install_mode.py worktree-install --path
   .claude/worktrees/issue-7``, both from the target's top; directly after the step, before any other git call, the
   "after" half; then the worktree's ``git status --porcelain --untracked-files=all``, and ``os.lstat`` of
   ``<worktree>/.claude`` and of ``<worktree>/.claude/worktrees``.
6. E4: the worktree's and the target's ``.claude/settings.local.json``.
7. E5: ``.claude/hooks/hooks.py selftest`` from the worktree's top, with no ``CLAUDE_PROJECT_DIR``.
8. E6: E2's launch again, with the args of the worktree's own local settings file on Windows, else the target's.
9. E7: the E1 files and records; the worktree's status; ``git worktree list --porcelain``; ``git worktree remove
   .claude/worktrees/issue-7`` from the target's top, plain (no ``--force``); whether the directory is left; the
   listing; the E1 files and records again.

A failed fixture call or fixture check (steps 1 to 4) stops the sequence and is recorded as its problem. The judged
commands (the two launches, ``get``, the step, the statuses, the self-test and the removal) are recorded, never
asserted; an assertion inside E4 to E7 stops that step only. ``__pycache__/`` is excepted from every snapshot.

Rows, each of which first asserts that E3's step exited 0:

* ``test_the_step_places_a_clean_install`` (E3; AC-1.3, AC-2.2, AC-6.1, AC-6.2; P-2.2, P-6.1, P-6.2).
* ``test_the_windows_local_settings_file_is_the_worktrees`` (E4; AC-2.5; P-2.5).
* ``test_selftest_passes_in_the_worktree`` (E5; AC-2.1; P-2.1).
* ``test_the_worktree_dispatcher_blocks_a_bypass`` (E2, E6; AC-2.4, UB-2; P-2.4).
* ``test_a_plain_remove_takes_the_install_and_leaves_the_main_one`` (E1, E7; AC-3.1, AC-3.2, AC-3.3, UB-3; P-3.1,
  P-3.2).

Before task 1.3 ``install_mode.py`` has no ``worktree-install``: E3's step exits with argparse's usage status, 2, and
every row fails on its first assertion.

Run: ``python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`` (CI's ``installer-e2e`` job, on Ubuntu
and Windows). Needs git on PATH; no network.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import pytest

# --- The helper module, loaded by path ------------------------------------------------------------------------------
CHECKOUT = Path(__file__).resolve().parents[2]
PAYLOAD = CHECKOUT / "src" / "payload"
UPDATE_E2E_PATH = PAYLOAD / "test" / "test_framework_update_check_e2e.py"
#: The `sys.modules` key of the update check's end-to-end module, distinct from the name a collection would give it
#: and from the keys the other modules of this directory load it under.
UPDATE_E2E_MODULE = "framework_update_check_e2e_for_the_worktree_install_e2e"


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

# --- The sources fixture step 2 copies and runs (design § Testing Strategy "End to end") ----------------------------
SCRIPTS_SOURCE = PAYLOAD / "scripts"
HOOKS_SOURCE = CHECKOUT / "src" / "hooks"
RULES_SOURCE = CHECKOUT / "clients" / "claude" / "rules"
SCRIPT_NAME = "install_mode.py"
#: This checkout's mode script, which stands in for the staging copy setup runs before anything is installed.
SCRIPT_SOURCE = SCRIPTS_SOURCE / SCRIPT_NAME
#: The mode script and the modules it imports, which Rule 8 copies into the target's `scripts/`.
PLACED_SCRIPTS: Tuple[str, ...] = (
    SCRIPT_NAME,
    "framework_settings.py",
    "framework_update_check.py",
    "suite_semaphore.py",
)
DISPATCHER_NAME = "hooks.py"
CONTRACT_NAME = "CONTRACT_VERSION"
PYTHON_PATTERN = "*.py"
RULE_PATTERN = "*.md"
PYCACHE_DIR_NAME = "__pycache__"
MISSING_SOURCE = "{path} is not a file: the worktree install end-to-end check copies or runs it (design § Testing)"

# --- The command lines (install_mode.py USAGE, design D1; hooks.py) -------------------------------------------------
VERB_GET = "get"
VERB_SET = "set"
VERB_EXCLUDE = "exclude"
VERB_WORKTREE_INSTALL = "worktree-install"
OPTION_MODE = "--mode"
OPTION_PATH = "--path"
MODE_NO_COMMIT = "no-commit"
CLAUDE_DIR_NAME = ".claude"
SCRIPTS_DIR_NAME = "scripts"
HOOKS_RELATIVE = f"{CLAUDE_DIR_NAME}/hooks"
RULES_RELATIVE = f"{CLAUDE_DIR_NAME}/rules"
#: The target's own copies, run from a checkout's top as the flows run them.
INSTALLED_SCRIPT = f"{SCRIPTS_DIR_NAME}/{SCRIPT_NAME}"
DISPATCHER_RELATIVE = f"{HOOKS_RELATIVE}/{DISPATCHER_NAME}"
REGISTRATION_ARGUMENTS: Tuple[str, ...] = ("registration", "--local", "--no-commit")
SELFTEST = "selftest"
#: The mark of a failed self-test line (`hooks._report`).
FAIL_MARK = "FAIL"
EXIT_SUCCESS = 0
#: The dispatcher's exit for a refused tool call: the harness blocks on 2 (hooks.py "Decision semantics").
EXIT_BLOCK = 2
ANCHOR = "/"
SCRATCH_DIR_NAME = "tmp"
#: Rule 8's entries for the fixture's hidden install (design § Testing Strategy "End to end", fixture step 2).
EXCLUDE_ENTRIES: Tuple[str, ...] = (
    f"{ANCHOR}{CLAUDE_DIR_NAME}",
    *(f"{ANCHOR}{SCRIPTS_DIR_NAME}/{name}" for name in PLACED_SCRIPTS),
    f"{ANCHOR}{SCRATCH_DIR_NAME}",
    f"{PYCACHE_DIR_NAME}/",
)

# --- The local settings file (design D4; hooks.py registration) -----------------------------------------------------
LOCAL_SETTINGS_RELATIVE = f"{CLAUDE_DIR_NAME}/settings.local.json"
FIELD_HOOKS = "hooks"
FIELD_PERMISSIONS = "permissions"
FIELD_ENV = "env"
FIELD_ALLOW = "allow"
FIELD_DENY = "deny"
FIELD_ARGS = "args"
TEMP_VARIABLES: Tuple[str, ...] = ("TMPDIR", "TEMP", "TMP")
SCOPED_TEMP_DIR_NAME = "os-temp"
#: The fixture's permissions, which the worktree's file keeps on Windows (AC-2.5).
ALLOWED: Tuple[str, ...] = ("Bash(python scripts/run_tests.py:*)",)
DENIED: Tuple[str, ...] = ("Read(./credentials/**)",)
JSON_INDENT = 2
#: Where Claude Code keeps the local settings file with the worktree (code.claude.com/docs/en/settings; design D4).
WINDOWS_OS_NAME = "nt"

# --- The PreToolUse launch (hooks.py registration and LAUNCHER; design § Testing Strategy E2, E6) -------------------
EVENT_PRE_TOOL_USE = "PreToolUse"
EVENT_ARGUMENT = "pre-tool-use"
NO_COMMIT_MARKER = "--no-commit"
PROJECT_DIR_VARIABLE = "CLAUDE_PROJECT_DIR"
FIELD_SESSION_ID = "session_id"
FIELD_CWD = "cwd"
FIELD_EVENT = "hook_event_name"
FIELD_TOOL_NAME = "tool_name"
FIELD_TOOL_INPUT = "tool_input"
FIELD_TOOL_COMMAND = "command"
SESSION_ID = "e2e17800-1111-2222-3333-444455556666"
SHELL_TOOL = "Bash"
BYPASS_COMMAND = "git commit --no-verify -m x"
#: The word of the refusal of a bypass (`gate_tdd`), which `hooks.py selftest` judges too.
BLOCKED_WORD = "forbidden"

# --- The clone's records in the git common directory (requirements UB-3; design § Data and records) -----------------
MODE_RECORD_NAME = "framework-install-mode.json"
EXCLUDE_RELATIVE = "info/exclude"
ROOT_RECORD_NAME = "framework-root.json"
CHAIN_RECORD_NAME = "framework-hooks-chain.json"
RECORD_FILES: Tuple[str, ...] = (MODE_RECORD_NAME, EXCLUDE_RELATIVE, ROOT_RECORD_NAME, CHAIN_RECORD_NAME)
FRAMEWORK_HOOKS_DIR_NAME = "framework-hooks"

# --- The world's directories and files ------------------------------------------------------------------------------
WORLD_DIR_NAME = "worktree-install-e2e"
REMOTE_NAME = "remote.git"
TARGET_NAME = "target"
SYSTEM_CONFIG_NAME = "system.gitconfig"
GLOBAL_CONFIG_NAME = "global.gitconfig"
NO_EXCLUDES_NAME = "no-excludes"
GIT_DIR_NAME = ".git"
HEAD_FILE_NAME = "HEAD"
README_NAME = "README.md"
README_BYTES = b"# The worktree install end-to-end target\n"
ISSUE_NUMBER = 7
WORKTREES_DIR_NAME = "worktrees"
WORKTREE_RELATIVE = f"{CLAUDE_DIR_NAME}/{WORKTREES_DIR_NAME}/issue-{ISSUE_NUMBER}"
BRANCH = f"issue-{ISSUE_NUMBER}-worktree-install"
TEXT_ENCODING = "utf-8"
LINE_FEED = "\n"
NUL = "\0"

# --- The isolation (design § Testing Strategy "End to end") ---------------------------------------------------------
GLOBAL_VARIABLE = "GIT_CONFIG_GLOBAL"
SYSTEM_VARIABLE = "GIT_CONFIG_SYSTEM"
TRUNK = "main"
USER_NAME = "Worktree Install End To End"
USER_EMAIL = "worktree-install-e2e@example.invalid"
#: The minimal global configuration; the excludes value is quoted so a path with a space reads back whole (git-config).
GLOBAL_CONFIG_TEMPLATE = (
    "[init]\n\tdefaultBranch = {trunk}\n[user]\n\tname = {name}\n\temail = {email}\n"
    '[core]\n\texcludesFile = "{excludes}"\n'
)
#: What a configuration value written between double quotes cannot hold unescaped.
UNQUOTABLE: Tuple[str, ...] = ('"', "\\", "\n", "\r")

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_SUCCESS = 0
COMMAND_FLAG = "-c"
#: Every fixture git call names its directory, absolute and inside the world (`FixtureGit.attempt`).
DIRECTORY_FLAG = "-C"
EXCLUDES_SETTING = "core.excludesFile={path}"
ORIGIN = "origin"
REMOTE_TRUNK = f"{ORIGIN}/{TRUNK}"
INIT: Tuple[str, ...] = ("init", "--quiet", "-b", TRUNK)
INIT_BARE: Tuple[str, ...] = ("init", "--quiet", "--bare", "-b", TRUNK)
ADD: Tuple[str, ...] = ("add", "--")
COMMIT: Tuple[str, ...] = ("commit", "--quiet", "-m")
INITIAL_COMMIT = "Start the worktree install target"
REMOTE_ADD: Tuple[str, ...] = ("remote", "add", ORIGIN)
PUSH: Tuple[str, ...] = ("push", "--quiet", ORIGIN, TRUNK)
FETCH: Tuple[str, ...] = ("fetch", "--quiet", ORIGIN)
VERIFY: Tuple[str, ...] = ("rev-parse", "--verify", "--quiet")
SHOW_TOPLEVEL: Tuple[str, ...] = ("rev-parse", "--show-toplevel")
ABSOLUTE_GIT_DIR: Tuple[str, ...] = ("rev-parse", "--absolute-git-dir")
COMMON_DIR: Tuple[str, ...] = ("rev-parse", "--git-common-dir")
#: The flows' `git worktree add` (`/work-issue` Step 3, `## PREPARE` step 2), run from the target's top.
WORKTREE_ADD: Tuple[str, ...] = ("worktree", "add", WORKTREE_RELATIVE, "-b", BRANCH, REMOTE_TRUNK)
#: The flows' teardown: a plain removal, no `--force` (AC-3.2).
WORKTREE_REMOVE: Tuple[str, ...] = ("worktree", "remove", WORKTREE_RELATIVE)
WORKTREE_LIST: Tuple[str, ...] = ("worktree", "list", "--porcelain")
WORKTREE_LINE_PREFIX = "worktree "
LS_FILES: Tuple[str, ...] = ("ls-files", "-z")
#: One line per untracked file, whatever the host's `status.showUntrackedFiles` (git-scm.com/docs/git-status).
STATUS_ALL: Tuple[str, ...] = ("status", "--porcelain", "--untracked-files=all")
#: Read with `--local`, so only the repository's own configuration file answers (git-scm.com/docs/git-config).
LOCAL_HOOKS_PATH: Tuple[str, ...] = ("config", "--local", "--get", "core.hooksPath")

# --- The children's bounds ------------------------------------------------------------------------------------------
#: The self-test starts a dozen dispatcher children of its own, each bounded at 60 s there (`hooks.selftest`).
SELFTEST_TIMEOUT_SECONDS = 300

# --- The steps the sequence records ---------------------------------------------------------------------------------
STEP_SET = "fixture step 2: install_mode.py set --mode no-commit"
STEP_EXCLUDE = "fixture step 2: install_mode.py exclude"
STEP_REGISTRATION = "fixture step 2: .claude/hooks/hooks.py registration --local --no-commit"
STEP_FIXTURE_SELFTEST = "fixture check: .claude/hooks/hooks.py selftest in the target"
STEP_LAUNCH_BEFORE = "E2: the PreToolUse launch in the worktree before the step"
STEP_GET = "E3: scripts/install_mode.py get"
STEP_WORKTREE_INSTALL = f"E3: scripts/install_mode.py {VERB_WORKTREE_INSTALL} {OPTION_PATH} {WORKTREE_RELATIVE}"
STEP_STATUS = "E3: git status --porcelain --untracked-files=all in the worktree"
STEP_SELFTEST = "E5: .claude/hooks/hooks.py selftest in the worktree"
STEP_LAUNCH_AFTER = "E6: the PreToolUse launch in the worktree after the step"
STEP_STATUS_BEFORE_REMOVAL = "E7: git status --porcelain --untracked-files=all in the worktree before the removal"
STEP_REMOVE = f"E7: git worktree remove {WORKTREE_RELATIVE}"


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
    """`run_bounded` of the update check's end-to-end module with `environment` as the child's whole environment:
    `argv` from `cwd`, no shell, `stdin_text` on its standard input, both streams captured as text, bounded; a child
    that overruns its bound fails the row on an assertion."""
    try:
        completed = subprocess.run(
            args=list(argv),
            cwd=str(cwd),
            env=dict(environment),
            input=stdin_text,
            capture_output=True,
            encoding=update_e2e.TEXT_ENCODING,
            errors=update_e2e.DECODE_ERRORS,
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


def read_optional(*, path: Path) -> Optional[bytes]:
    """The bytes of the file `path`, None when it is not a file."""
    return path.read_bytes() if path.is_file() else None


def files_under(*, top: Path, left_out: Sequence[Path] = ()) -> Dict[str, bytes]:
    """Every file under `top` by its `/`-separated path relative to `top`, with its bytes: nothing under a
    `__pycache__/` directory, and nothing at or under a path of `left_out`."""
    files: Dict[str, bytes] = {}
    for path in sorted(top.rglob(pattern="*")):
        relative = path.relative_to(top)
        skipped = any(path == gone or gone in path.parents for gone in left_out)
        if PYCACHE_DIR_NAME not in relative.parts and not skipped and path.is_file():
            files[relative.as_posix()] = path.read_bytes()
    return files


def changed_paths(*, before: Mapping[str, Optional[bytes]], after: Mapping[str, Optional[bytes]]) -> List[str]:
    """Every path one of the two snapshots holds that the other does not hold with the same bytes, sorted."""
    return sorted(
        path for path in {*before, *after} if path not in before or path not in after or before[path] != after[path]
    )


def json_object(*, data: Optional[bytes]) -> Optional[Dict[str, object]]:
    """`data` as one UTF-8 JSON object; None where it is absent or no such object."""
    if data is None:
        return None
    try:
        document = json.loads(s=data.decode(encoding=TEXT_ENCODING))
    except ValueError:
        return None
    return document if isinstance(document, dict) else None


@dataclass(frozen=True)
class LinkState:
    """What `os.lstat` reports of one path (P-6.1): whether anything is there, whether it is a symbolic link or a
    directory, and whether its Windows attributes mark a reparse point (a junction is one)."""

    exists: bool
    link: bool
    directory: bool
    reparse: bool


def link_state(*, path: Path) -> LinkState:
    """`os.lstat` of `path`, never following a link; `st_file_attributes` exists on Windows only
    (docs.python.org/3.9/library/os.html, `stat_result.st_file_attributes`)."""
    try:
        found = os.lstat(path=path)
    except (FileNotFoundError, NotADirectoryError):
        return LinkState(exists=False, link=False, directory=False, reparse=False)
    attributes = int(getattr(found, "st_file_attributes", 0))
    return LinkState(
        exists=True,
        link=stat.S_ISLNK(found.st_mode),
        directory=stat.S_ISDIR(found.st_mode),
        reparse=bool(attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT),
    )


def listed_worktrees(*, listing: str) -> List[Path]:
    """The path of every `worktree <path>` line of `git worktree list --porcelain` (git-scm.com/docs/git-worktree)."""
    return [
        Path(line[len(WORKTREE_LINE_PREFIX) :])
        for line in listing.splitlines()
        if line.startswith(WORKTREE_LINE_PREFIX)
    ]


def names_worktree(*, listing: Optional[str], worktree: Path) -> bool:
    """Whether the listing `listing` names `worktree` (a Windows path compares in either separator and case)."""
    return listing is not None and any(path == worktree for path in listed_worktrees(listing=listing))


@dataclass(frozen=True)
class CopiedFile:
    """One file fixture step 2 copies: its source in this checkout and its path relative to the target's top."""

    source: Path
    relative: str


def copied_files() -> Tuple[CopiedFile, ...]:
    """`PLACED_SCRIPTS` into `scripts/`, `src/hooks/*.py` and `CONTRACT_VERSION` into `.claude/hooks/`, and
    `clients/claude/rules/*.md` into `.claude/rules/` (design § Testing Strategy "End to end", fixture step 2)."""
    scripts = [
        CopiedFile(source=SCRIPTS_SOURCE / name, relative=f"{SCRIPTS_DIR_NAME}/{name}") for name in PLACED_SCRIPTS
    ]
    hooks = [
        CopiedFile(source=source, relative=f"{HOOKS_RELATIVE}/{source.name}")
        for source in sorted(HOOKS_SOURCE.glob(pattern=PYTHON_PATTERN))
    ]
    contract = [CopiedFile(source=HOOKS_SOURCE / CONTRACT_NAME, relative=f"{HOOKS_RELATIVE}/{CONTRACT_NAME}")]
    rules = [
        CopiedFile(source=source, relative=f"{RULES_RELATIVE}/{source.name}")
        for source in sorted(RULES_SOURCE.glob(pattern=RULE_PATTERN))
    ]
    return (*scripts, *hooks, *contract, *rules)


def fixture_settings(*, target: Path) -> bytes:
    """The target's `.claude/settings.local.json` before the registration: a `permissions` object and an `env` object
    whose `TMPDIR`, `TEMP` and `TMP` name `<target>/tmp/os-temp`, JSON with indent 2 and a final line feed."""
    scoped = str(target / SCRATCH_DIR_NAME / SCOPED_TEMP_DIR_NAME)
    document = {
        FIELD_PERMISSIONS: {FIELD_ALLOW: list(ALLOWED), FIELD_DENY: list(DENIED)},
        FIELD_ENV: {name: scoped for name in TEMP_VARIABLES},
    }
    return (json.dumps(obj=document, indent=JSON_INDENT) + LINE_FEED).encode(encoding=TEXT_ENCODING)


def pre_tool_use_args(*, settings: Path) -> List[str]:
    """The args of the one PreToolUse hook of the local settings file `settings`: the entry `hooks.py registration
    --local --no-commit` records, whose args end with the event and the no-commit marker."""
    assert settings.is_file(), f"{settings} is not a file, so no PreToolUse hook can be launched from it"
    document = json_object(data=settings.read_bytes())
    assert document is not None, f"{settings} is not one UTF-8 JSON object: {settings.read_bytes()!r}"
    hooks_object = document.get(FIELD_HOOKS)
    entries = hooks_object.get(EVENT_PRE_TOOL_USE) if isinstance(hooks_object, dict) else None
    hooks = [
        hook
        for entry in (entries if isinstance(entries, list) else [])
        if isinstance(entry, dict) and isinstance(entry.get(FIELD_HOOKS), list)
        for hook in entry[FIELD_HOOKS]
    ]
    assert len(hooks) == 1, f"{settings} holds {len(hooks)} {EVENT_PRE_TOOL_USE} hooks, not one: {hooks}"
    args = hooks[0].get(FIELD_ARGS) if isinstance(hooks[0], dict) else None
    assert isinstance(args, list) and all(isinstance(arg, str) for arg in args), f"its args are {args!r}"
    assert args[-2:] == [EVENT_ARGUMENT, NO_COMMIT_MARKER], f"its args {args} do not end with the event and the marker"
    return [str(arg) for arg in args]


# --- The isolation and git ------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Isolation:
    """The owned empty system configuration, the minimal global one and the empty excludes file; the mapping every
    child of the world gets."""

    system_config: Path
    global_config: Path
    no_excludes: Path

    def environment(self, *, project_dir: Optional[Path] = None) -> Dict[str, str]:
        """`child_environment()` with the two configuration files, and `CLAUDE_PROJECT_DIR` where `project_dir` is
        given: a mapping for one child, never this process's environment."""
        mapping = {
            **update_e2e.child_environment(),
            SYSTEM_VARIABLE: str(self.system_config),
            GLOBAL_VARIABLE: str(self.global_config),
        }
        if project_dir is not None:
            mapping[PROJECT_DIR_VARIABLE] = str(project_dir)
        return mapping


def write_isolation(*, root: Path) -> Isolation:
    """`system.gitconfig` (empty), `no-excludes` (empty) and `global.gitconfig` (the default branch, the user and the
    empty excludes file) under `root`."""
    no_excludes = root / NO_EXCLUDES_NAME
    write_bytes(path=no_excludes, data=b"")
    excludes = no_excludes.as_posix()
    unquotable = [character for character in UNQUOTABLE if character in excludes]
    assert not unquotable, f"{excludes!r} holds {unquotable}, which a quoted configuration value cannot hold"
    global_config = root / GLOBAL_CONFIG_NAME
    text = GLOBAL_CONFIG_TEMPLATE.format(trunk=TRUNK, name=USER_NAME, email=USER_EMAIL, excludes=excludes)
    write_bytes(path=global_config, data=text.encode(encoding=TEXT_ENCODING))
    system_config = root / SYSTEM_CONFIG_NAME
    write_bytes(path=system_config, data=b"")
    return Isolation(system_config=system_config, global_config=global_config, no_excludes=no_excludes)


class FixtureGit:
    """Every git call of the fixture and of the oracles: named by `-C` and run from an absolute directory inside the
    world's base, with `UpdateProject.identity`'s options, an empty `core.excludesFile` and the isolation's mapping."""

    def __init__(self, *, base: Path, isolation: Isolation) -> None:
        assert base.is_absolute(), f"the world's base {base} is not an absolute path"
        self.base = base
        self.isolation = isolation
        self.options = update_e2e.UpdateProject(root=base, client=update_e2e.CLAUDE_CLIENT)
        self.options.no_hooks.mkdir(parents=True, exist_ok=True)

    def inside(self, *, path: Path) -> bool:
        """`path` is absolute and is the world's base or lies under it."""
        return path.is_absolute() and (path == self.base or self.base in path.parents)

    def attempt(self, *, cwd: Path, args: Sequence[str]) -> Step:
        """One git command whose failure the caller judges."""
        assert self.inside(path=cwd), f"git {' '.join(args)} would run in {cwd}, outside the world {self.base}"
        excludes = EXCLUDES_SETTING.format(path=self.isolation.no_excludes.as_posix())
        argv = [GIT_PROGRAM, DIRECTORY_FLAG, str(cwd), *self.options.identity(), COMMAND_FLAG, excludes, *args]
        return run_child(
            argv=argv,
            cwd=cwd,
            environment=self.isolation.environment(),
            timeout_seconds=update_e2e.GIT_TIMEOUT_SECONDS,
        )

    def git(self, *, cwd: Path, args: Sequence[str]) -> str:
        """One git command; a failure is an assertion that names it."""
        step = self.attempt(cwd=cwd, args=args)
        assert step.status == GIT_SUCCESS, f"git {' '.join(args)} failed; {step.described()}"
        return step.output

    def assert_own_repository(self, *, checkout: Path) -> None:
        """`checkout` lies under the world's base, holds its own `.git` and is the top level git names there, so no
        command run in it can fall back to a repository that encloses it, such as this checkout."""
        assert self.base in checkout.parents, f"{checkout} is not under the world {self.base}"
        assert (checkout / GIT_DIR_NAME).exists(), f"{checkout} holds no {GIT_DIR_NAME} of its own"
        top = Path(self.git(cwd=checkout, args=SHOW_TOPLEVEL).strip())
        assert top.samefile(other_path=checkout), f"{checkout} is not its own repository's top level; git names {top}"

    def assert_own_bare(self, *, path: Path) -> None:
        """`path` lies under the world's base and is a bare repository whose git directory is `path` itself."""
        assert self.base in path.parents, f"{path} is not under the world {self.base}"
        assert (path / HEAD_FILE_NAME).is_file(), f"{path} holds no {HEAD_FILE_NAME}: it is no bare repository"
        named = Path(self.git(cwd=path, args=ABSOLUTE_GIT_DIR).strip())
        assert named.samefile(other_path=path), f"{path} is not its own git directory; git names {named}"

    def common_dir(self, *, cwd: Path) -> Path:
        """What `git rev-parse --git-common-dir` names for `cwd`, resolved; a relative answer is relative to `cwd`."""
        return (cwd / self.git(cwd=cwd, args=COMMON_DIR).strip()).resolve()


# --- The world and the sequence -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Layout:
    """Where everything of the world lives, under its resolved root."""

    root: Path

    @property
    def remote(self) -> Path:
        return self.root / REMOTE_NAME

    @property
    def target(self) -> Path:
        return self.root / TARGET_NAME

    @property
    def worktree(self) -> Path:
        return self.target / WORKTREE_RELATIVE

    @property
    def target_settings(self) -> Path:
        return self.target / LOCAL_SETTINGS_RELATIVE

    @property
    def worktree_settings(self) -> Path:
        return self.worktree / LOCAL_SETTINGS_RELATIVE


@dataclass(frozen=True)
class ClonePrint:
    """The UB-3 records of the clone's git common directory: each record file's bytes by its name (None where
    absent), every file under `framework-hooks/` with its bytes (None where the directory is absent), and the local
    `core.hooksPath` as `git config --local --get` reports it: its exit status and its output."""

    records: Dict[str, Optional[bytes]]
    hooks_directory: Optional[Dict[str, bytes]]
    hooks_path: Tuple[int, str]


@dataclass(frozen=True)
class Snapshot:
    """One half of E3's snapshot (AC-6.2): the worktree's tracked files with their bytes (None for a file gone), and
    every file of the world outside the worktree with its bytes."""

    tracked: Dict[str, Optional[bytes]]
    outside: Dict[str, bytes]


@dataclass
class Record:
    """What the sequence saw: each recorded step, the E1 snapshot of the main install, E3's halves and `os.lstat`
    readings, E4's files, E7's snapshots and listings, and the assertions that stopped a part of the sequence."""

    steps: Dict[str, Step] = field(default_factory=dict)
    placed: Optional[Dict[str, bytes]] = None
    clone: Optional[ClonePrint] = None
    tracked: Optional[Tuple[str, ...]] = None
    before: Optional[Snapshot] = None
    after: Optional[Snapshot] = None
    dot_claude: Optional[LinkState] = None
    nested_worktrees: Optional[LinkState] = None
    worktree_settings_state: Optional[LinkState] = None
    worktree_settings: Optional[bytes] = None
    target_settings: Optional[bytes] = None
    scoped_temp: Optional[Path] = None
    placed_after_step: Optional[Dict[str, Optional[bytes]]] = None
    clone_after_step: Optional[ClonePrint] = None
    listing_before_removal: Optional[str] = None
    left: Optional[LinkState] = None
    listing_after_removal: Optional[str] = None
    placed_after_removal: Optional[Dict[str, Optional[bytes]]] = None
    clone_after_removal: Optional[ClonePrint] = None
    problems: List[str] = field(default_factory=list)


@dataclass
class World:
    """The built world: its layout, the isolation, its git and the record of the sequence."""

    layout: Layout
    isolation: Isolation
    git: FixtureGit
    record: Record


class WorktreeSequence:
    """The design's sequence, recorded in the `World`. An assertion of steps 1 to 4 (the fixture and E1 to E3) stops
    the sequence; one of E4 to E7 stops that step only; each is recorded as a problem."""

    def __init__(self, *, world: World) -> None:
        self.world = world
        self.layout = world.layout
        self.record = world.record
        self.git = world.git

    def run_all(self) -> None:
        try:
            for step in (self.make_target, self.install, self.snapshot_main, self.add_worktree, self.run_the_step):
                step()
        except AssertionError as error:
            self.record.problems.append(str(error))
            return
        for part in (self.read_settings, self.selftest, self.launch_after, self.remove):
            try:
                part()
            except AssertionError as error:
                self.record.problems.append(str(error))

    # --- Children ---------------------------------------------------------------------------------------------------

    def child(
        self,
        *,
        key: str,
        cwd: Path,
        argv: Sequence[str],
        project_dir: Optional[Path] = None,
        stdin_text: str = update_e2e.NO_INPUT,
        timeout_seconds: float = update_e2e.CHILD_TIMEOUT_SECONDS,
    ) -> Step:
        """`argv` from `cwd` with the isolation's mapping (and `CLAUDE_PROJECT_DIR` where `project_dir` is given),
        recorded under `key`."""
        assert self.git.inside(path=cwd), f"{key} would run in {cwd}, outside the world {self.git.base}"
        environment = self.world.isolation.environment(project_dir=project_dir)
        step = run_child(
            argv=argv, cwd=cwd, environment=environment, stdin_text=stdin_text, timeout_seconds=timeout_seconds
        )
        self.record.steps[key] = step
        return step

    def script(
        self,
        *,
        key: str,
        cwd: Path,
        script: str,
        arguments: Sequence[str],
        timeout_seconds: float = update_e2e.CHILD_TIMEOUT_SECONDS,
    ) -> Step:
        """`sys.executable <script> <arguments>` from `cwd`, `script` absolute or relative to `cwd` as the flows name
        it; it must be a file there."""
        assert (cwd / script).is_file(), MISSING_SOURCE.format(path=cwd / script)
        return self.child(key=key, cwd=cwd, argv=(sys.executable, script, *arguments), timeout_seconds=timeout_seconds)

    def required(
        self,
        *,
        key: str,
        cwd: Path,
        script: str,
        arguments: Sequence[str],
        timeout_seconds: float = update_e2e.CHILD_TIMEOUT_SECONDS,
    ) -> None:
        """`script`, whose failure stops the sequence."""
        step = self.script(key=key, cwd=cwd, script=script, arguments=arguments, timeout_seconds=timeout_seconds)
        assert step.status == EXIT_SUCCESS, f"{key} exits {step.status}, not {EXIT_SUCCESS}: {step.described()}"

    def launch(self, *, key: str, settings: Path) -> None:
        """The PreToolUse args of `settings` started with `sys.executable` in place of `command`, as the harness starts
        a registered hook: `CLAUDE_PROJECT_DIR` the worktree, the worktree the working directory, a Bash payload of
        `git commit --no-verify -m x`."""
        worktree = self.layout.worktree
        argv = (sys.executable, *pre_tool_use_args(settings=settings))
        payload = {
            FIELD_SESSION_ID: SESSION_ID,
            FIELD_CWD: str(worktree),
            FIELD_EVENT: EVENT_PRE_TOOL_USE,
            FIELD_TOOL_NAME: SHELL_TOOL,
            FIELD_TOOL_INPUT: {FIELD_TOOL_COMMAND: BYPASS_COMMAND},
        }
        self.child(key=key, cwd=worktree, argv=argv, project_dir=worktree, stdin_text=json.dumps(obj=payload))

    # --- Fixture steps 1 and 2 --------------------------------------------------------------------------------------

    def make_target(self) -> None:
        """Fixture step 1: the bare remote; the target with its tracked `README.md` and one commit on `main`, pushed
        to `origin` and fetched, so `origin/main` exists."""
        layout = self.layout
        target = layout.target
        self.git.git(cwd=layout.root, args=(*INIT_BARE, layout.remote.as_posix()))
        self.git.assert_own_bare(path=layout.remote)
        self.git.git(cwd=layout.root, args=(*INIT, target.as_posix()))
        self.git.assert_own_repository(checkout=target)
        write_bytes(path=target / README_NAME, data=README_BYTES)
        self.git.git(cwd=target, args=(*ADD, README_NAME))
        self.git.git(cwd=target, args=(*COMMIT, INITIAL_COMMIT))
        self.git.git(cwd=target, args=(*REMOTE_ADD, layout.remote.as_posix()))
        self.git.git(cwd=target, args=PUSH)
        self.git.git(cwd=target, args=FETCH)
        self.git.git(cwd=target, args=(*VERIFY, REMOTE_TRUNK))

    def install(self) -> None:
        """Fixture step 2 and its checks: the hidden install as Rule 8 writes it, its full local registration, then
        the self-test exiting 0 and an empty status in the target."""
        target = self.layout.target
        script = str(SCRIPT_SOURCE)
        self.required(key=STEP_SET, cwd=target, script=script, arguments=(VERB_SET, OPTION_MODE, MODE_NO_COMMIT))
        self.required(key=STEP_EXCLUDE, cwd=target, script=script, arguments=(VERB_EXCLUDE, *EXCLUDE_ENTRIES))
        for copied in copied_files():
            assert copied.source.is_file(), MISSING_SOURCE.format(path=copied.source)
            write_bytes(path=target / copied.relative, data=copied.source.read_bytes())
        write_bytes(path=self.layout.target_settings, data=fixture_settings(target=target))
        self.required(key=STEP_REGISTRATION, cwd=target, script=DISPATCHER_RELATIVE, arguments=REGISTRATION_ARGUMENTS)
        self.required(
            key=STEP_FIXTURE_SELFTEST,
            cwd=target,
            script=DISPATCHER_RELATIVE,
            arguments=(SELFTEST,),
            timeout_seconds=SELFTEST_TIMEOUT_SECONDS,
        )
        status = self.git.git(cwd=target, args=STATUS_ALL)
        assert status == "", f"the target's status prints {status.splitlines()} after the hidden install, not nothing"

    # --- E1 and E2 --------------------------------------------------------------------------------------------------

    def placed_now(self) -> Dict[str, Optional[bytes]]:
        """The bytes each file E1 recorded holds now (None for a file gone)."""
        return {relative: read_optional(path=self.layout.target / relative) for relative in self.record.placed or {}}

    def clone_print(self) -> ClonePrint:
        """The UB-3 records of the target's git common directory and its local `core.hooksPath`."""
        common = self.git.common_dir(cwd=self.layout.target)
        hooks = common / FRAMEWORK_HOOKS_DIR_NAME
        reading = self.git.attempt(cwd=self.layout.target, args=LOCAL_HOOKS_PATH)
        return ClonePrint(
            records={name: read_optional(path=common / name) for name in RECORD_FILES},
            hooks_directory=files_under(top=hooks) if hooks.is_dir() else None,
            hooks_path=(reading.status, reading.output),
        )

    def snapshot_main(self) -> None:
        """E1: every file the fixture placed in the target, with its bytes, and the clone's records."""
        target = self.layout.target
        self.record.placed = files_under(top=target, left_out=(target / GIT_DIR_NAME,))
        self.record.clone = self.clone_print()

    def snapshot(self) -> Snapshot:
        """One half of E3's snapshot: the worktree's tracked files E2 listed, and every file outside the worktree."""
        worktree = self.layout.worktree
        tracked = {relative: read_optional(path=worktree / relative) for relative in self.record.tracked or ()}
        return Snapshot(tracked=tracked, outside=files_under(top=self.layout.root, left_out=(worktree,)))

    def add_worktree(self) -> None:
        """E2: the flows' `git worktree add`, the listing naming it, the launch before the step, and the "before"
        half of E3's snapshot."""
        target = self.layout.target
        worktree = self.layout.worktree
        self.git.git(cwd=target, args=WORKTREE_ADD)
        self.git.assert_own_repository(checkout=worktree)
        listing = self.git.git(cwd=target, args=WORKTREE_LIST)
        assert names_worktree(listing=listing, worktree=worktree), f"git worktree list names no {worktree}: {listing!r}"
        self.launch(key=STEP_LAUNCH_BEFORE, settings=self.layout.target_settings)
        listed = self.git.git(cwd=worktree, args=LS_FILES)
        self.record.tracked = tuple(relative for relative in listed.split(sep=NUL) if relative)
        self.record.before = self.snapshot()

    # --- E3 to E7 ---------------------------------------------------------------------------------------------------

    def run_the_step(self) -> None:
        """E3: `get` and the step from the target's top; the "after" half directly after the step, before any other
        git call; then the worktree's status and `os.lstat` of `.claude` and `.claude/worktrees` there."""
        target = self.layout.target
        self.script(key=STEP_GET, cwd=target, script=INSTALLED_SCRIPT, arguments=(VERB_GET,))
        step = (VERB_WORKTREE_INSTALL, OPTION_PATH, WORKTREE_RELATIVE)
        self.script(key=STEP_WORKTREE_INSTALL, cwd=target, script=INSTALLED_SCRIPT, arguments=step)
        self.record.after = self.snapshot()
        self.record.steps[STEP_STATUS] = self.git.attempt(cwd=self.layout.worktree, args=STATUS_ALL)
        claude = self.layout.worktree / CLAUDE_DIR_NAME
        self.record.dot_claude = link_state(path=claude)
        self.record.nested_worktrees = link_state(path=claude / WORKTREES_DIR_NAME)

    def read_settings(self) -> None:
        """E4: the worktree's and the target's local settings files, and `<worktree resolved>/tmp/os-temp`."""
        record = self.record
        record.worktree_settings_state = link_state(path=self.layout.worktree_settings)
        record.worktree_settings = read_optional(path=self.layout.worktree_settings)
        record.target_settings = read_optional(path=self.layout.target_settings)
        record.scoped_temp = self.layout.worktree.resolve() / SCRATCH_DIR_NAME / SCOPED_TEMP_DIR_NAME

    def selftest(self) -> None:
        """E5: the worktree's self-test from its top, with no `CLAUDE_PROJECT_DIR`."""
        self.script(
            key=STEP_SELFTEST,
            cwd=self.layout.worktree,
            script=DISPATCHER_RELATIVE,
            arguments=(SELFTEST,),
            timeout_seconds=SELFTEST_TIMEOUT_SECONDS,
        )

    def launch_after(self) -> None:
        """E6: E2's launch again, from the worktree's own local settings file on Windows, else the target's."""
        windows = os.name == WINDOWS_OS_NAME
        settings = self.layout.worktree_settings if windows else self.layout.target_settings
        self.launch(key=STEP_LAUNCH_AFTER, settings=settings)

    def remove(self) -> None:
        """E7: the main install after the step, the worktree's status, the listing, the plain removal, what is left,
        the listing again, and the main install after the removal."""
        record = self.record
        target = self.layout.target
        record.placed_after_step = self.placed_now()
        record.clone_after_step = self.clone_print()
        record.steps[STEP_STATUS_BEFORE_REMOVAL] = self.git.attempt(cwd=self.layout.worktree, args=STATUS_ALL)
        record.listing_before_removal = self.git.git(cwd=target, args=WORKTREE_LIST)
        record.steps[STEP_REMOVE] = self.git.attempt(cwd=target, args=WORKTREE_REMOVE)
        record.left = link_state(path=self.layout.worktree)
        record.listing_after_removal = self.git.git(cwd=target, args=WORKTREE_LIST)
        record.placed_after_removal = self.placed_now()
        record.clone_after_removal = self.clone_print()


def build_world(*, root: Path) -> World:
    """The isolation under `root` (resolved, so every git argument is absolute), then the sequence."""
    assert shutil.which(cmd=GIT_PROGRAM) is not None, update_e2e.GIT_MISSING
    root = root.resolve()
    isolation = write_isolation(root=root)
    world = World(
        layout=Layout(root=root),
        isolation=isolation,
        git=FixtureGit(base=root, isolation=isolation),
        record=Record(),
    )
    WorktreeSequence(world=world).run_all()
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
    """The module's world, built on first use inside a test body (as `e2e_no_commit_git_hooks.py`'s)."""
    return LazyWorld(factory=tmp_path_factory)


# --- The judges -----------------------------------------------------------------------------------------------------


def report(*, failures: Sequence[str]) -> str:
    return LINE_FEED.join(failures)


def stopped(*, world: World) -> str:
    return f"; the sequence stopped: {'; '.join(world.record.problems)}" if world.record.problems else ""


def assert_the_step_exited_0(*, world: World) -> None:
    """Every row's first assertion: E3's `worktree-install` ran and exited 0 (AC-1.3)."""
    step = world.record.steps.get(STEP_WORKTREE_INSTALL)
    assert step is not None, f"{STEP_WORKTREE_INSTALL} is not recorded{stopped(world=world)}"
    assert step.status == EXIT_SUCCESS, f"{STEP_WORKTREE_INSTALL} exits {step.status}, not 0: {step.described()}"


def exit_failures(*, world: World, key: str, expected: int) -> List[str]:
    """The step `key` was recorded and exited `expected`."""
    step = world.record.steps.get(key)
    if step is None:
        return [f"{key} is not recorded{stopped(world=world)}"]
    return [] if step.status == expected else [f"{key} exits {step.status}, not {expected}: {step.described()}"]


def silent_failures(*, world: World, key: str) -> List[str]:
    """The step `key` exited 0 and printed nothing on standard output (P-2.2)."""
    failures = exit_failures(world=world, key=key, expected=GIT_SUCCESS)
    step = world.record.steps.get(key)
    if step is not None and step.output:
        failures.append(f"{key} prints {step.lines()}, not nothing: {step.described()}")
    return failures


# --- E3: the step places a clean install ----------------------------------------------------------------------------


def get_failures(*, world: World) -> List[str]:
    """`get` exited 0 and printed `no-commit` alone."""
    failures = exit_failures(world=world, key=STEP_GET, expected=EXIT_SUCCESS)
    step = world.record.steps.get(STEP_GET)
    if step is not None and step.lines() != [MODE_NO_COMMIT]:
        failures.append(f"{STEP_GET} prints {step.lines()}, not [{MODE_NO_COMMIT!r}]: {step.described()}")
    return failures


def unchanged_failures(*, world: World) -> List[str]:
    """P-6.2: the worktree's tracked files and their bytes, and every file outside the worktree, are the same directly
    after the step as before it (AC-6.2)."""
    record = world.record
    if record.before is None or record.after is None:
        return [f"E3's snapshot halves are not recorded{stopped(world=world)}"]
    failures: List[str] = []
    if not record.before.tracked:
        failures.append(f"the worktree {world.layout.worktree} tracks no file before the step: the fixture is wrong")
    tracked = changed_paths(before=record.before.tracked, after=record.after.tracked)
    if tracked:
        failures.append(f"the step changed the worktree's tracked files {tracked}")
    outside = changed_paths(before=record.before.outside, after=record.after.outside)
    if outside:
        failures.append(f"the step wrote outside the worktree {world.layout.worktree}: {outside}")
    return failures


def no_link_failures(*, world: World) -> List[str]:
    """P-6.1: `<worktree>/.claude` is a directory that is no symbolic link and no reparse point, and
    `<worktree>/.claude/worktrees` does not exist (AC-6.1)."""
    claude = world.layout.worktree / CLAUDE_DIR_NAME
    state = world.record.dot_claude
    nested = world.record.nested_worktrees
    if state is None or nested is None:
        return [f"os.lstat of {claude} is not recorded{stopped(world=world)}"]
    failures: List[str] = []
    if not state.exists or not state.directory or state.link or state.reparse:
        failures.append(f"{claude} is {state}: not a directory that is no symbolic link and no reparse point")
    if nested.exists:
        failures.append(f"{claude / WORKTREES_DIR_NAME} exists ({nested}) after the step")
    return failures


def test_the_step_places_a_clean_install(world: LazyWorld) -> None:
    """E3 (AC-1.3, AC-2.2, AC-6.1, AC-6.2): `get` prints `no-commit` and the step exits 0 from the target's top; the
    worktree's tracked files and every file outside the worktree hold their bytes directly after it; the worktree's
    status prints nothing; `<worktree>/.claude` is no link and `<worktree>/.claude/worktrees` is absent."""
    built = world.result()
    assert_the_step_exited_0(world=built)
    failures = get_failures(world=built)
    failures.extend(unchanged_failures(world=built))
    failures.extend(silent_failures(world=built, key=STEP_STATUS))
    failures.extend(no_link_failures(world=built))
    assert failures == [], report(failures=failures)


# --- E4: the local settings file on Windows -------------------------------------------------------------------------


def temp_failures(*, path: Path, env: object, scoped: Optional[Path]) -> List[str]:
    """Each of `TEMP_VARIABLES` in `env` names `scoped` as a `Path` compares (AC-2.5)."""
    if not isinstance(env, dict) or scoped is None:
        return [f"{path}'s {FIELD_ENV} is {env!r}, not an object naming {scoped}"]
    return [
        f"{path}'s {FIELD_ENV} {name} is {env.get(name)!r}, not {scoped}"
        for name in TEMP_VARIABLES
        if not isinstance(env.get(name), str) or Path(str(env.get(name))) != scoped
    ]


def windows_settings_failures(*, world: World) -> List[str]:
    """E4 on Windows (P-2.5): the worktree's `.claude/settings.local.json` is one JSON object whose `hooks` and
    `permissions` equal the target's and whose `env` names `<worktree resolved>/tmp/os-temp` in each of `TMPDIR`,
    `TEMP` and `TMP`."""
    record = world.record
    path = world.layout.worktree_settings
    document = json_object(data=record.worktree_settings)
    target = json_object(data=record.target_settings)
    if document is None or target is None:
        return [
            f"{path} holds {record.worktree_settings!r} and the target's file {record.target_settings!r}: not both "
            f"JSON objects{stopped(world=world)}"
        ]
    failures = [
        f"{path}'s {member} is {document.get(member)!r}, not the target's {target.get(member)!r}"
        for member in (FIELD_HOOKS, FIELD_PERMISSIONS)
        if target.get(member) is None or document.get(member) != target.get(member)
    ]
    failures.extend(temp_failures(path=path, env=document.get(FIELD_ENV), scoped=record.scoped_temp))
    return failures


def no_settings_failures(*, world: World) -> List[str]:
    """E4 elsewhere (design D4): the step wrote no `.claude/settings.local.json` in the worktree."""
    state = world.record.worktree_settings_state
    path = world.layout.worktree_settings
    if state is None:
        return [f"os.lstat of {path} is not recorded{stopped(world=world)}"]
    return [f"{path} exists off Windows ({state}): the step writes no such file there"] if state.exists else []


def test_the_windows_local_settings_file_is_the_worktrees(world: LazyWorld) -> None:
    """E4 (AC-2.5): on Windows the worktree's local settings file keeps the target's `hooks` and `permissions` and
    names the worktree's own `tmp/os-temp` in `TMPDIR`, `TEMP` and `TMP`; elsewhere the step wrote no such file."""
    built = world.result()
    assert_the_step_exited_0(world=built)
    if os.name == WINDOWS_OS_NAME:
        failures = windows_settings_failures(world=built)
    else:
        failures = no_settings_failures(world=built)
    assert failures == [], report(failures=failures)


# --- E5: the self-test in the worktree ------------------------------------------------------------------------------


def test_selftest_passes_in_the_worktree(world: LazyWorld) -> None:
    """E5 (AC-2.1): `python .claude/hooks/hooks.py selftest` from the worktree's top, with no `CLAUDE_PROJECT_DIR`,
    exits 0 and prints no line holding `FAIL`."""
    built = world.result()
    assert_the_step_exited_0(world=built)
    failures = exit_failures(world=built, key=STEP_SELFTEST, expected=EXIT_SUCCESS)
    step = built.record.steps.get(STEP_SELFTEST)
    failing = [line for line in step.lines() if FAIL_MARK in line] if step is not None else []
    if step is not None and failing:
        failures.append(f"{STEP_SELFTEST} prints {failing}: {step.described()}")
    assert failures == [], report(failures=failures)


# --- E2 and E6: the worktree's dispatcher ---------------------------------------------------------------------------


def test_the_worktree_dispatcher_blocks_a_bypass(world: LazyWorld) -> None:
    """E2, E6 (AC-2.4, UB-2): the PreToolUse launch with `CLAUDE_PROJECT_DIR` the worktree and a `git commit
    --no-verify -m x` payload exits 0 before the step (no dispatcher there: inert), and exits 2 naming `forbidden`
    after it, from the local settings file Claude Code reads for the worktree."""
    built = world.result()
    assert_the_step_exited_0(world=built)
    failures = exit_failures(world=built, key=STEP_LAUNCH_BEFORE, expected=EXIT_SUCCESS)
    failures.extend(exit_failures(world=built, key=STEP_LAUNCH_AFTER, expected=EXIT_BLOCK))
    after = built.record.steps.get(STEP_LAUNCH_AFTER)
    if after is not None and BLOCKED_WORD not in after.log:
        failures.append(f"{STEP_LAUNCH_AFTER}'s standard error holds no {BLOCKED_WORD!r}: {after.described()}")
    assert failures == [], report(failures=failures)


# --- E1 and E7: the removal -----------------------------------------------------------------------------------------


def clone_differences(*, before: ClonePrint, after: ClonePrint) -> List[str]:
    """The UB-3 records and readings that differ between `before` and `after`."""
    differences = changed_paths(before=before.records, after=after.records)
    if before.hooks_directory != after.hooks_directory:
        differences.append(f"{FRAMEWORK_HOOKS_DIR_NAME}/")
    if before.hooks_path != after.hooks_path:
        differences.append(f"git config --local --get core.hooksPath: {before.hooks_path} then {after.hooks_path}")
    return differences


def main_install_failures(
    *, world: World, when: str, placed: Optional[Dict[str, Optional[bytes]]], clone: Optional[ClonePrint]
) -> List[str]:
    """P-3.2: every file E1 recorded holds its bytes `when`, and the clone's records and local `core.hooksPath` are
    E1's (AC-3.3, UB-3)."""
    record = world.record
    if record.placed is None or record.clone is None or placed is None or clone is None:
        return [f"the main install {when} is not recorded beside E1's{stopped(world=world)}"]
    failures: List[str] = []
    absent = [relative for relative in (DISPATCHER_RELATIVE, LOCAL_SETTINGS_RELATIVE) if relative not in record.placed]
    if absent or record.clone.records.get(MODE_RECORD_NAME) is None:
        failures.append(f"E1 recorded no hidden install: {absent} missing, mode record {record.clone.records}")
    changed = changed_paths(before=record.placed, after=placed)
    if changed:
        failures.append(f"{when}, the main checkout's files {changed} do not hold the bytes E1 recorded")
    differences = clone_differences(before=record.clone, after=clone)
    if differences:
        failures.append(f"{when}, the clone's records differ from E1's: {differences}")
    return failures


def removal_failures(*, world: World) -> List[str]:
    """P-3.1: the plain `git worktree remove` exited 0, the directory is gone, and the listing named the worktree
    right before the removal and does not right after it (AC-3.1, AC-3.2)."""
    record = world.record
    worktree = world.layout.worktree
    removal = record.steps.get(STEP_REMOVE)
    if removal is None:
        return [f"{STEP_REMOVE} is not recorded{stopped(world=world)}"]
    failures: List[str] = []
    if removal.status != GIT_SUCCESS:
        status = record.steps.get(STEP_STATUS_BEFORE_REMOVAL)
        quoted = status.described() if status is not None else "not recorded"
        failures.append(
            f"{STEP_REMOVE} exits {removal.status}: {removal.described()}\n{STEP_STATUS_BEFORE_REMOVAL}: {quoted}"
        )
    if record.left is None or record.left.exists:
        failures.append(f"{worktree} is left after the removal: {record.left}")
    if not names_worktree(listing=record.listing_before_removal, worktree=worktree):
        failures.append(f"git worktree list names no {worktree} before the removal: {record.listing_before_removal!r}")
    if record.listing_after_removal is None or names_worktree(listing=record.listing_after_removal, worktree=worktree):
        failures.append(f"git worktree list still names {worktree}: {record.listing_after_removal!r}")
    return failures


def test_a_plain_remove_takes_the_install_and_leaves_the_main_one(world: LazyWorld) -> None:
    """E1, E7 (AC-3.1, AC-3.2, AC-3.3, UB-3): after the step every file the fixture placed holds its bytes and the
    clone's records are unchanged; a plain `git worktree remove` exits 0, its directory is gone and `git worktree
    list --porcelain` does not name it; then the placed files and the records again hold E1's bytes."""
    built = world.result()
    assert_the_step_exited_0(world=built)
    record = built.record
    failures = main_install_failures(
        world=built, when="after the step", placed=record.placed_after_step, clone=record.clone_after_step
    )
    failures.extend(removal_failures(world=built))
    failures.extend(
        main_install_failures(
            world=built, when="after the removal", placed=record.placed_after_removal, clone=record.clone_after_removal
        )
    )
    assert failures == [], report(failures=failures)
