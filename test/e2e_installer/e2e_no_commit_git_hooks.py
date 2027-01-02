"""End-to-end check of the no-commit git hooks (issue #179, ``tasks.md`` T-10; AC-1.3, AC-1.6, AC-1.9, AC-2.1, AC-2.2,
AC-2.3, AC-2.8, AC-3.1, AC-3.2, AC-4.1, AC-4.3, AC-5.2 and AC-6.1; design § Testing Strategy "End to end"), of the
leak guard and the ``push.default`` setting (issue #176, ``change.md`` T-3; AC-1 and AC-3, its Tests' E2E line), and of
the hook-command line (issue #229, ``tasks.md`` 2.5; AC-1.3 and UB-3).

``test/e2e_installer/pytest.ini`` collects this module beside ``e2e_git_hooks.py``, whose pattern it follows; the
default collection never does. At import it loads two helper modules by path, each under a ``sys.modules`` key of this
module's own: ``src/payload/test/test_framework_update_check_e2e.py`` (``child_environment``,
``UpdateProject.identity``, the bounds) and ``test/git_hook_stubs.py`` (``recording_venv``, ``copy_tools``,
``recorded_calls``). It imports no framework module: this checkout's ``install_mode.py`` and ``setup_hooks.py`` run as
``sys.executable`` children, and git starts the hook program the setup step copies from this checkout's
``templates/githooks``.

The world (``World``) is built once per module, lazily, by the first test that asks for it (``LazyWorld``), in a
directory of pytest's ``tmp_path_factory``:

* The isolation. ``system.gitconfig``, empty, and ``global.gitconfig``, which holds only ``init.defaultBranch`` and the
  user. Every child of the world gets them through its ``env`` argument as ``GIT_CONFIG_SYSTEM`` and
  ``GIT_CONFIG_GLOBAL``, beside ``child_environment()`` (this process's environment without any ``GIT_`` variable);
  neither this process's environment nor a shell's is ever set.
* The target. ``target/``, a repository of its own with a tracked ``README.md`` and one commit. Its
  ``.git/hooks/pre-commit``, ``commit-msg`` and ``pre-push`` are ``#!/bin/sh`` scripts, executable where
  ``os.name != "nt"``. Each appends its name, its arguments, the top ``git rev-parse --show-toplevel`` prints and its
  standard input to ``target-hooks.log`` in the world, outside the target, and exits 1 while ``target-hooks.fail``
  beside the log exists.
* The no-commit install. From the target's top, ``install_mode.py set --mode no-commit``, then ``install_mode.py
  exclude /venv /scripts/run_checks.py /scripts/run_tests.py /.husky``. ``copy_tools`` puts the recording ``python``,
  and no ``pre-commit``, into ``target/venv/``; ``target/scripts/run_checks.py`` and ``run_tests.py`` are stand-in
  files, so the push's full checks are two calls that the recording venv's ``calls.log`` records.
* A bare ``remote.git``, added to the target as ``origin``.

The sequence (``NoCommitSequence``):

1. ``setup_hooks.py --hook-source <checkout>/templates/githooks``, from the target's top; it also sets the local
   ``push.default`` to ``nothing`` (#176 AC-3) and records the hook command in the local ``framework.gitHookCommand``
   (#229 AC-1.1). Right after it, ``git config --local --get framework.gitHookCommand``, the hooks' own read of the
   record (#229 design § The header), without the fixture's options.
2. ``git config --get core.hooksPath``, read right before each judged command, without the fixture's options.
3. ``module.py``, holding ``import os`` and ``x=1`` (ruff's profile would remove the import and reformat the
   assignment), is added; then the judged ``git commit -m <message>``.
4. With the fail marker present, the judged ``git commit --allow-empty -m <message>``; then the marker is removed.
5. ``git worktree add`` of a new branch beside the target, then the judged ``git commit --allow-empty -m <message>``
   there.
6. The judged ``git push origin main``, from the target.
7. Husky: ``.husky/_/pre-commit``, a recording ``#!/bin/sh`` hook with a log of its own that exits 0, and the
   fixture's ``git config --local core.hooksPath .husky/_``; then ``setup_hooks.py --session-start`` from the target's
   top, and the judged ``git commit --allow-empty -m <message>``.
8. ``git status --porcelain --untracked-files=all``, in the target and in the linked worktree.
9. ``git config --local branch.main.remote origin`` and ``branch.main.merge refs/heads/main``, so ``main``'s upstream
   is ``origin``'s ``main``, no ``remote.origin.push`` is set and ``push.default`` alone decides what a push with no
   refspec sends; then the judged ``git push``, from the target, the remote's ``main`` read right before and right
   after it. ``main``'s one commit beyond the remote's is step 7's, which changes no path.
10. ``git checkout -b leak-work``; ``git add -f -- scripts/run_checks.py``, the stand-in the exclude file hides by its
    anchored entry ``/scripts/run_checks.py``; a commit. Then step 8's status read in the target, the judged ``git push
    origin leak-work``, from the target, the remote's ``refs/heads/leak-work`` read right before and right after it,
    and the status read again.

Every fixture git call carries ``UpdateProject.identity``'s options (hooks off) and an empty ``core.excludesFile``.
Every judged command is a literal argument list with no ``-c`` option and no ``--no-verify``, run with no option of the
fixture's. A failed fixture call stops the sequence and is recorded as its problem; a judged command, the setup step,
the record read, the session start and the status reads are recorded, never asserted, so every row reports what it
saw. Each row first judges that its command ran under the framework hook directory, so a row never passes on hooks
git ran without the framework. On ``windows-latest`` the framework hooks start the ``#!/bin/sh`` hooks through design
C2's Windows rule (Git for Windows ``sh.exe`` on ``PATH``); on ``ubuntu-latest`` the kernel starts them.

Rows:

* ``test_setup_sets_the_absolute_value_and_writes_nothing_in_the_tree`` (AC-1.3, AC-1.6, AC-1.9; #176 AC-3, review
  iteration-01 B1; #229 AC-1.3, UB-3).
* ``test_the_commit_runs_the_targets_hooks_and_leaves_the_file_as_written`` (AC-2.1, AC-2.8, AC-3.1, AC-3.2).
* ``test_a_failing_target_hook_refuses_the_commit`` (AC-2.3).
* ``test_a_linked_worktree_commit_runs_the_same_hooks`` (AC-6.1).
* ``test_the_push_chains_gits_arguments_and_input_and_runs_the_full_checks`` (AC-2.1, AC-2.2, AC-4.1, AC-4.3).
* ``test_a_husky_value_is_replaced_at_session_start_and_chained`` (AC-5.2).
* ``test_a_push_without_a_refspec_fails_and_leaves_the_remote_as_it_was`` (#176 AC-3).
* ``test_a_force_added_framework_file_is_refused_at_the_push`` (#176 AC-1).

Run: ``python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`` (CI's ``installer-e2e`` job, on
Ubuntu and Windows). Needs git on PATH; no network: the remote is a local path, and pip installs the recording tool with
``--no-index``.
"""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import pytest

# --- The helper modules, loaded by path -----------------------------------------------------------------------------
CHECKOUT = Path(__file__).resolve().parents[2]
UPDATE_E2E_PATH = CHECKOUT / "src" / "payload" / "test" / "test_framework_update_check_e2e.py"
#: The `sys.modules` key of the update check's end-to-end module, distinct from the name a collection would give it
#: and from the keys the other modules of this directory load it under.
UPDATE_E2E_MODULE = "framework_update_check_e2e_for_the_no_commit_git_hooks_e2e"
STUBS_PATH = CHECKOUT / "test" / "git_hook_stubs.py"
STUBS_MODULE = "git_hook_stubs_for_the_no_commit_git_hooks_e2e"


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

# --- The sources the sequence runs (design § Testing Strategy "End to end") -----------------------------------------
SCRIPTS_SOURCE = CHECKOUT / "src" / "payload" / "scripts"
INSTALL_MODE_SCRIPT = SCRIPTS_SOURCE / "install_mode.py"
SETUP_SCRIPT = SCRIPTS_SOURCE / "setup_hooks.py"
#: The hook source the setup step copies from: this checkout's templates (design § Testing Strategy, step 1).
HOOK_SOURCE = CHECKOUT / "templates" / "githooks"
MISSING_SOURCE = "{path} does not exist: the no-commit git hooks end-to-end check runs it (design § Testing Strategy)"

# --- The install (install_mode.py USAGE; setup_hooks.py, design C4 and C5) ------------------------------------------
VERB_SET = "set"
OPTION_MODE = "--mode"
MODE_NO_COMMIT = "no-commit"
VERB_EXCLUDE = "exclude"
#: What the no-commit install hides from `git status`: the recording venv, the two stand-ins and husky's directory.
EXCLUDED_ENTRIES: Tuple[str, ...] = ("/venv", "/scripts/run_checks.py", "/scripts/run_tests.py", "/.husky")
OPTION_HOOK_SOURCE = "--hook-source"
OPTION_SESSION_START = "--session-start"
EXIT_SUCCESS = 0

# --- The world's directories and files ------------------------------------------------------------------------------
WORLD_DIR_NAME = "no-commit-git-hooks-e2e"
TARGET_NAME = "target"
LINKED_NAME = "linked"
REMOTE_NAME = "remote.git"
RECORDER_NAME = "recorder"
SYSTEM_CONFIG_NAME = "system.gitconfig"
GLOBAL_CONFIG_NAME = "global.gitconfig"
NO_EXCLUDES_NAME = "no-excludes"
TARGET_LOG_NAME = "target-hooks.log"
TARGET_FAIL_MARKER_NAME = "target-hooks.fail"
HUSKY_LOG_NAME = "husky-hooks.log"
GIT_DIR_NAME = ".git"
#: Git's default hook directory in the common directory, the chained directory when no value was set (design C2).
GIT_HOOKS_DIR_NAME = "hooks"
FRAMEWORK_HOOKS_DIR_NAME = "framework-hooks"
HUSKY_DIR = Path(".husky") / "_"
HUSKY_VALUE = HUSKY_DIR.as_posix()
SCRIPTS_DIR_NAME = "scripts"
CHECKS_NAME = "run_checks.py"
RUNNER_NAME = "run_tests.py"
STAND_IN_TEXT = (
    b"# A stand-in of test/e2e_installer/e2e_no_commit_git_hooks.py: the recording python records its run.\n"
)
README_NAME = "README.md"
README_BYTES = b"# The no-commit git hooks end-to-end target\n"
MODULE_NAME = "module.py"
#: What ruff's profile would rewrite: it removes the unused import and puts spaces around `=`.
MODULE_BYTES = b"import os\nx=1\n"
#: What no file of either work tree is after setup (AC-1.6).
ABSENT_PATHS: Tuple[str, ...] = (".githooks", ".pre-commit-config.yaml", ".secrets.baseline")
COMMIT_MESSAGE_FILE = "COMMIT_EDITMSG"
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
GIT_LINE_ENDS = "\r\n"
SINGLE_QUOTE = "'"
#: `rwxr-xr-x` for the recording hooks where `os.name != "nt"`: git ignores a hook without the execute bit (githooks).
HOOK_MODE = 0o755
WINDOWS_OS_NAME = "nt"

# --- The hooks: the target's, husky's, and the names the framework hook directory holds ----------------------------
HOOK_PRE_COMMIT = "pre-commit"
HOOK_COMMIT_MSG = "commit-msg"
HOOK_PRE_PUSH = "pre-push"
TARGET_HOOK_NAMES: Tuple[str, ...] = (HOOK_PRE_COMMIT, HOOK_COMMIT_MSG, HOOK_PRE_PUSH)
#: The lines a recording hook writes; its standard input follows `STDIN|` byte for byte, then a line feed and `END|`.
ENTRY_NAME_PREFIX = "HOOK|"
ENTRY_ARGUMENT_PREFIX = "ARG|"
ENTRY_TOP_PREFIX = "TOP|"
ENTRY_STDIN_LINE = "STDIN|"
ENTRY_END_LINE = "END|"
ENTRY_STDIN_MARK = f"{ENTRY_STDIN_LINE}{LINE_FEED}".encode(encoding=TEXT_ENCODING)
ENTRY_END_MARK = f"{LINE_FEED}{ENTRY_END_LINE}{LINE_FEED}".encode(encoding=TEXT_ENCODING)
#: A recording `#!/bin/sh` hook: shell built-ins, `git` and `cat` only (`\n` stays two characters: `printf` reads it).
RECORDING_HOOK_TEMPLATE = r"""#!/bin/sh
# A recording hook of test/e2e_installer/e2e_no_commit_git_hooks.py (issue #179): it appends its name, its arguments,
# the top git names and its standard input to its log; {ending}.
log='{log}'
printf '{name_prefix}%s\n' '{name}' >> "$log"
for argument in "$@"; do printf '{argument_prefix}%s\n' "$argument" >> "$log"; done
printf '{top_prefix}%s\n' "$(git rev-parse --show-toplevel 2>/dev/null)" >> "$log"
printf '{stdin_line}\n' >> "$log"
cat >> "$log"
printf '\n{end_line}\n' >> "$log"
"""
ENDING_FAILS = "then it exits 1 while its fail marker exists, else 0"
ENDING_PASSES = "then it exits 0"
FAIL_CLAUSE = "if test -e '{marker}'; then exit 1; fi\n"
EXIT_CLAUSE = "exit 0\n"

# --- The isolation (design § Testing Strategy "End to end", the world) ----------------------------------------------
GLOBAL_VARIABLE = "GIT_CONFIG_GLOBAL"
SYSTEM_VARIABLE = "GIT_CONFIG_SYSTEM"
TRUNK = "main"
USER_NAME = "No Commit Git Hooks End To End"
USER_EMAIL = "no-commit-git-hooks-e2e@example.invalid"
GLOBAL_CONFIG_TEMPLATE = "[init]\n\tdefaultBranch = {trunk}\n[user]\n\tname = {name}\n\temail = {email}\n"

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_SUCCESS = 0
COMMAND_FLAG = "-c"
EXCLUDES_SETTING = "core.excludesFile={path}"
ORIGIN = "origin"
LINKED_BRANCH = "linked-work"
INIT: Tuple[str, ...] = ("init", "--quiet", "-b", TRUNK)
INIT_BARE: Tuple[str, ...] = ("init", "--quiet", "--bare", "-b", TRUNK)
ADD: Tuple[str, ...] = ("add", "--")
COMMIT_QUIET: Tuple[str, ...] = ("commit", "--quiet", "-m")
INITIAL_COMMIT = "Add the README of the target"
REMOTE_ADD_ORIGIN: Tuple[str, ...] = ("remote", "add", ORIGIN)
WORKTREE_ADD_BRANCH: Tuple[str, ...] = ("worktree", "add", "-b", LINKED_BRANCH)
CONFIG_LOCAL: Tuple[str, ...] = ("config", "--local")
CONFIG_LOCAL_HOOKS_PATH: Tuple[str, ...] = (*CONFIG_LOCAL, "core.hooksPath")
#: `git add -f`: adds a path the exclude file hides (git-scm git-add `--force`).
ADD_FORCE: Tuple[str, ...] = ("add", "-f", "--")
CHECKOUT_NEW_BRANCH: Tuple[str, ...] = ("checkout", "--quiet", "-b")
STATUS: Tuple[str, ...] = ("status", "--porcelain", "--untracked-files=all")
SHOW_TOPLEVEL: Tuple[str, ...] = ("rev-parse", "--show-toplevel")
REV_PARSE_VERIFY: Tuple[str, ...] = ("rev-parse", "--verify", "--quiet")
CAT_BLOB: Tuple[str, ...] = ("cat-file", "blob")
HEAD = "HEAD"
REMOTE_MAIN_REF = f"refs/heads/{TRUNK}"
MODULE_IN_HEAD = f"{HEAD}:{MODULE_NAME}"
#: The value git would take, read right before each judged command, without the fixture's options (step 2).
READ_HOOKS_PATH: Tuple[str, ...] = ("config", "--get", "core.hooksPath")
#: Each pre-push line git writes: `<local ref> SP <local object name> SP <remote ref> SP <remote object name> LF`.
PUSH_LINE = "{local_ref} {local} {remote_ref} {remote}\n"
ZERO_DIGIT = "0"

# --- The judged commands: literals, no `-c` option and no `--no-verify` ---------------------------------------------
MODULE_MESSAGE = "Add module.py as it was written"
REFUSED_MESSAGE = "A commit the failing target hook refuses"
LINKED_MESSAGE = "Commit from the linked worktree"
HUSKY_MESSAGE = "Commit after the husky value was replaced"
JUDGED_MODULE_ARGS: Tuple[str, ...] = ("commit", "-m", MODULE_MESSAGE)
JUDGED_REFUSED_ARGS: Tuple[str, ...] = ("commit", "--allow-empty", "-m", REFUSED_MESSAGE)
JUDGED_LINKED_ARGS: Tuple[str, ...] = ("commit", "--allow-empty", "-m", LINKED_MESSAGE)
JUDGED_PUSH_ARGS: Tuple[str, ...] = ("push", ORIGIN, TRUNK)
JUDGED_HUSKY_ARGS: Tuple[str, ...] = ("commit", "--allow-empty", "-m", HUSKY_MESSAGE)
#: What a judged argument list must not hold: `git commit -n` is `--no-verify`, `-c` and `--config-env` set a value
#: for the one command.
BYPASS_ARGUMENTS: Tuple[str, ...] = ("--no-verify", "-n")
CONFIG_OPTION_PREFIXES: Tuple[str, ...] = ("-c", "--config-env")

# --- What the no-commit push runs (design C3 "pre-push", the table of lines) ----------------------------------------
PROGRAM_PYTHON = "python"
CHECK_GROUPS: Tuple[str, ...] = ("--group", "lint", "--group", "types", "--group", "security")
LINE_CHECKS_PASSED = "pre-push: the full checks passed (a local run: stage 1, until the companion CI of #175)."
#: The scope and value the session-start repair names in its line when it replaces husky's value (design C5).
REPLACED_HUSKY = f"local value {HUSKY_VALUE}"

# --- The leak guard and push.default (issue #176, change.md AC-1, AC-3) ---------------------------------------------
#: The line the no-commit setup prints after its core.hooksPath line (#176 AC-3, review iteration-01 B1).
LINE_PUSH_DEFAULT = "push.default: set the local value to nothing"
#: The word of the guard's refusal line, `pre-push: BLOCKED — <ref> carries the framework path <path> in commit <oid>`
#: (#176 AC-1); its dash is not judged, since a console encoding may not hold it.
WORD_BLOCKED = "BLOCKED"
LEAK_BRANCH = "leak-work"
LEAK_REF = f"refs/heads/{LEAK_BRANCH}"
#: The framework file step 10 force-adds: the stand-in that `EXCLUDED_ENTRIES` hides by `/scripts/run_checks.py`, its
#: changed path and its framework path the same `/`-separated text.
LEAK_PATH = f"{SCRIPTS_DIR_NAME}/{CHECKS_NAME}"
LEAK_MESSAGE = "Commit the force-added stand-in of scripts/run_checks.py"
#: Step 9's upstream of `main`: `origin`'s `main` (git-scm git-config `branch.<name>.remote`, `branch.<name>.merge`).
BRANCH_REMOTE_KEY = f"branch.{TRUNK}.remote"
BRANCH_MERGE_KEY = f"branch.{TRUNK}.merge"
#: The judged pushes of steps 9 and 10: literals, no `-c` option and no `--no-verify`.
JUDGED_BARE_PUSH_ARGS: Tuple[str, ...] = ("push",)
JUDGED_LEAK_PUSH_ARGS: Tuple[str, ...] = ("push", ORIGIN, LEAK_BRANCH)

# --- The hook command (issue #229, design C2 and C4, § Data "The record") -------------------------------------------
#: The local key the setup records the selected command in (#229 design § Data "The record").
RECORD_KEY = "framework.gitHookCommand"
#: The candidate commands in their order (#229 design C2 `HOOK_COMMANDS`, the copy of hooklib's `HOOK_INTERPRETERS`):
#: the values a selected command can be.
CANDIDATE_COMMANDS: Tuple[str, ...] = ("python", "python3")
#: The line the no-commit setup prints after `LINE_PUSH_DEFAULT`, naming the command it recorded (#229 AC-1.3, design
#: C4 `LINE_COMMAND`).
LINE_COMMAND = "framework.gitHookCommand: set the local value to {command}, the command the git hooks start with"
#: What the expected `LINE_COMMAND` names where the record read right after setup printed no value.
UNREAD_COMMAND = "<the recorded command>"
#: The hooks' own read of the record (#229 design § The header), run right after setup without the fixture's options.
READ_RECORD: Tuple[str, ...] = ("config", "--local", "--get", RECORD_KEY)

# --- The steps the sequence records ---------------------------------------------------------------------------------
STEP_INSTALL_MODE = f"install_mode.py {VERB_SET} {OPTION_MODE} {MODE_NO_COMMIT}"
STEP_EXCLUDE = f"install_mode.py {VERB_EXCLUDE}"
STEP_SETUP = f"setup_hooks.py {OPTION_HOOK_SOURCE} <checkout>/templates/githooks"
STEP_SESSION_START = f"setup_hooks.py {OPTION_SESSION_START}"
STEP_RECORD_READ = f"git config --local --get {RECORD_KEY} right after setup"
STEP_STATUS_TARGET = "git status --porcelain --untracked-files=all in the target"
STEP_STATUS_LINKED = "git status --porcelain --untracked-files=all in the linked worktree"
JUDGED_MODULE = "step 3, git commit -m (module.py)"
JUDGED_REFUSED = "step 4, git commit --allow-empty -m (the fail marker present)"
JUDGED_LINKED = "step 5, git commit --allow-empty -m (in the linked worktree)"
JUDGED_PUSH = "step 6, git push origin main"
JUDGED_HUSKY = "step 7, git commit --allow-empty -m (after the session start)"
JUDGED_KEYS: Tuple[str, ...] = (JUDGED_MODULE, JUDGED_REFUSED, JUDGED_LINKED, JUDGED_PUSH, JUDGED_HUSKY)
JUDGED_BARE_PUSH = "step 9, git push with no refspec (main's upstream is origin's main)"
JUDGED_LEAK_PUSH = "step 10, git push origin leak-work (a commit adding the force-added scripts/run_checks.py)"
STEP_STATUS_BEFORE_LEAK = "git status --porcelain --untracked-files=all in the target right before step 10's push"
STEP_STATUS_AFTER_LEAK = "git status --porcelain --untracked-files=all in the target right after step 10's push"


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


def shell_literal(*, path: Path) -> str:
    """`path` in its `/` form, which `/bin/sh` and Git for Windows' `sh.exe` both read, for a single-quoted word."""
    text = path.as_posix()
    assert SINGLE_QUOTE not in text, f"{text!r} holds a single quote, which a single-quoted shell word cannot hold"
    return text


def write_recording_hook(*, path: Path, name: str, log: Path, marker: Optional[Path]) -> None:
    """A recording `#!/bin/sh` hook at `path` that appends its entry to `log` as `name`, and exits 1 while `marker`
    exists (with no marker, it exits 0); executable where `os.name != "nt"`."""
    text = RECORDING_HOOK_TEMPLATE.format(
        ending=ENDING_PASSES if marker is None else ENDING_FAILS,
        log=shell_literal(path=log),
        name=name,
        name_prefix=ENTRY_NAME_PREFIX,
        argument_prefix=ENTRY_ARGUMENT_PREFIX,
        top_prefix=ENTRY_TOP_PREFIX,
        stdin_line=ENTRY_STDIN_LINE,
        end_line=ENTRY_END_LINE,
    )
    if marker is not None:
        text += FAIL_CLAUSE.format(marker=shell_literal(path=marker))
    text += EXIT_CLAUSE
    write_bytes(path=path, data=text.encode(encoding=TEXT_ENCODING))
    if os.name != WINDOWS_OS_NAME:
        path.chmod(mode=HOOK_MODE)


@dataclass(frozen=True)
class HookEntry:
    """One run of a recording hook: the name it was written as, its arguments, the top it logged and its standard
    input, byte for byte."""

    name: str
    arguments: Tuple[str, ...]
    top: str
    stdin: bytes


def parse_entries(*, data: bytes) -> List[HookEntry]:
    """Every complete entry of a recording hook's log, in the order the hooks ran."""
    entries: List[HookEntry] = []
    rest = data
    while True:
        head, found, rest = rest.partition(ENTRY_STDIN_MARK)
        if not found:
            return entries
        stdin, ended, rest = rest.partition(ENTRY_END_MARK)
        if not ended:
            return entries
        name, top = "", ""
        arguments: List[str] = []
        for line in head.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split(sep=LINE_FEED):
            if line.startswith(ENTRY_NAME_PREFIX):
                name = line[len(ENTRY_NAME_PREFIX) :]
            elif line.startswith(ENTRY_ARGUMENT_PREFIX):
                arguments.append(line[len(ENTRY_ARGUMENT_PREFIX) :])
            elif line.startswith(ENTRY_TOP_PREFIX):
                top = line[len(ENTRY_TOP_PREFIX) :]
        entries.append(HookEntry(name=name, arguments=tuple(arguments), top=top, stdin=stdin))


def read_entries(*, log: Path) -> List[HookEntry]:
    """The entries of `log`; none where no hook wrote it yet."""
    return parse_entries(data=log.read_bytes()) if log.is_file() else []


def tree_files(*, top: Path) -> Dict[str, bytes]:
    """Every file under the work tree `top` outside its `.git`, by its `/`-separated path, with its bytes."""
    files: Dict[str, bytes] = {}
    for path in sorted(top.rglob(pattern="*")):
        relative = path.relative_to(top)
        if relative.parts[0] != GIT_DIR_NAME and path.is_file():
            files[relative.as_posix()] = path.read_bytes()
    return files


def names_path(*, text: str, path: Path) -> bool:
    """Whether `text` is an absolute path to the existing `path`, in either separator form or case."""
    if not text:
        return False
    named = Path(text)
    return named.is_absolute() and named.exists() and path.exists() and named.samefile(other_path=path)


def line_names_path(*, line: str, path: Path) -> bool:
    """Whether `line` holds `path` in its native or its `/` form."""
    return str(path) in line or path.as_posix() in line


# --- The isolation and git ------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Isolation:
    """The owned empty system configuration and the global one; the mapping every child of the world gets."""

    system_config: Path
    global_config: Path

    def environment(self) -> Dict[str, str]:
        """`child_environment()` with the two configuration files: a mapping for one child, never this process's
        environment."""
        return {
            **update_e2e.child_environment(),
            SYSTEM_VARIABLE: str(self.system_config),
            GLOBAL_VARIABLE: str(self.global_config),
        }


def write_isolation(*, root: Path) -> Isolation:
    """`system.gitconfig` (empty) and `global.gitconfig` (the default branch and the user) under `root`."""
    global_config = root / GLOBAL_CONFIG_NAME
    text = GLOBAL_CONFIG_TEMPLATE.format(trunk=TRUNK, name=USER_NAME, email=USER_EMAIL)
    write_bytes(path=global_config, data=text.encode(encoding=TEXT_ENCODING))
    system_config = root / SYSTEM_CONFIG_NAME
    write_bytes(path=system_config, data=b"")
    return Isolation(system_config=system_config, global_config=global_config)


class WorldGit:
    """Every git call of the world, each from an absolute directory inside it, with the isolation's mapping. A fixture
    call carries `UpdateProject.identity`'s options and an empty `core.excludesFile`; a plain call (the readings of
    `core.hooksPath` and of the record, and the judged commands) carries none."""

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

    def fixture_argv(self, *, args: Sequence[str]) -> List[str]:
        excludes = EXCLUDES_SETTING.format(path=self.no_excludes.as_posix())
        return [GIT_PROGRAM, *self.options.identity(), COMMAND_FLAG, excludes, *args]

    def attempt(self, *, cwd: Path, args: Sequence[str]) -> Step:
        """One fixture git command whose failure the caller judges."""
        assert self.inside(path=cwd), f"git {' '.join(args)} would run in {cwd}, outside the world {self.base}"
        return run_child(
            argv=self.fixture_argv(args=args),
            cwd=cwd,
            environment=self.isolation.environment(),
            timeout_seconds=update_e2e.GIT_TIMEOUT_SECONDS,
        )

    def git(self, *, cwd: Path, args: Sequence[str]) -> str:
        """One fixture git command; a failure is an assertion that names it."""
        step = self.attempt(cwd=cwd, args=args)
        assert step.status == GIT_SUCCESS, f"git {' '.join(args)} failed; {step.described()}"
        return step.output

    def blob(self, *, cwd: Path, name: str) -> Optional[bytes]:
        """The bytes of the blob `name` names (`git cat-file blob`), None when it names none."""
        assert self.inside(path=cwd), f"git cat-file would run in {cwd}, outside the world {self.base}"
        argv = self.fixture_argv(args=[*CAT_BLOB, name])
        try:
            completed = subprocess.run(
                args=argv,
                cwd=str(cwd),
                env=self.isolation.environment(),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=update_e2e.GIT_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired as expired:
            raise AssertionError(f"{argv} in {cwd} did not end within {update_e2e.GIT_TIMEOUT_SECONDS} s") from expired
        return completed.stdout if completed.returncode == GIT_SUCCESS else None

    def plain(self, *, cwd: Path, args: Sequence[str]) -> Step:
        """`git <args>` exactly, no option of the fixture's: the readings of `core.hooksPath` and of the record, and
        the judged commands."""
        assert self.inside(path=cwd), f"git {' '.join(args)} would run in {cwd}, outside the world {self.base}"
        return run_child(argv=[GIT_PROGRAM, *args], cwd=cwd, environment=self.isolation.environment())

    def assert_own_repository(self, *, checkout: Path) -> None:
        """`checkout` lies under the world, holds its own `.git` and is the top level git names there, so no command
        run in it can fall back to a repository that encloses the world."""
        assert self.base in checkout.parents, f"{checkout} is not under the world {self.base}"
        assert (checkout / GIT_DIR_NAME).exists(), f"{checkout} holds no {GIT_DIR_NAME} of its own"
        top = Path(self.git(cwd=checkout, args=SHOW_TOPLEVEL).strip())
        assert top.samefile(other_path=checkout), f"{checkout} is not its own repository's top level; git names {top}"


# --- The world and the sequence -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Layout:
    """Where everything of the world lives."""

    root: Path
    target: Path
    linked: Path
    remote: Path
    recorder: Path
    target_log: Path
    husky_log: Path
    fail_marker: Path

    @property
    def common(self) -> Path:
        """The target's git common directory, which the linked worktree shares."""
        return self.target / GIT_DIR_NAME

    @property
    def framework_hooks(self) -> Path:
        return self.common / FRAMEWORK_HOOKS_DIR_NAME

    @property
    def remote_url(self) -> str:
        """The location `origin` names, as the fixture configures it and git passes it to `pre-push`."""
        return self.remote.as_posix()

    @property
    def husky_hook(self) -> Path:
        return self.target / HUSKY_DIR / HOOK_PRE_COMMIT


@dataclass(frozen=True)
class Judged:
    """One judged command: the `core.hooksPath` read right before it, the command, what each recording hook's log and
    `calls.log` gained while it ran, and `HEAD` in its directory before and after it."""

    key: str
    reading: Step
    step: Step
    target_entries: Tuple[HookEntry, ...]
    husky_entries: Tuple[HookEntry, ...]
    calls: Tuple[Any, ...]
    head_before: Optional[str]
    head_after: Optional[str]


@dataclass(frozen=True)
class RemoteMove:
    """The object id one ref of the bare remote names right before a judged push and right after it, None where it
    names none."""

    ref: str
    before: Optional[str]
    after: Optional[str]


@dataclass
class Record:
    """What the sequence saw: each recorded step and judged command, the target's files before and after setup, the
    names in the framework hook directory after setup, `module.py` in the work tree and in `HEAD`, the remote's `main`
    after the push, the remote ref around each push of steps 9 and 10 by its judged key, and the assertion that stopped
    the sequence, if one did."""

    steps: Dict[str, Step] = field(default_factory=dict)
    judged: Dict[str, Judged] = field(default_factory=dict)
    remote_moves: Dict[str, RemoteMove] = field(default_factory=dict)
    tree_before_setup: Optional[Dict[str, bytes]] = None
    tree_after_setup: Optional[Dict[str, bytes]] = None
    framework_names: Optional[Tuple[str, ...]] = None
    module_tree: Optional[bytes] = None
    module_head: Optional[bytes] = None
    remote_main: Optional[str] = None
    problem: Optional[str] = None


@dataclass
class World:
    """The built world: its layout, the isolation and the record of the sequence."""

    layout: Layout
    isolation: Isolation
    record: Record


class NoCommitSequence:
    """The design's sequence, recorded in the `World`. A failed fixture call stops it and is recorded as its
    problem."""

    def __init__(self, *, world: World, git: WorldGit) -> None:
        self.world = world
        self.layout = world.layout
        self.record = world.record
        self.git = git

    def run_all(self) -> None:
        try:
            self.make_target()
            self.install()
            self.set_up()
            self.commit_module()
            self.commit_refused()
            self.commit_linked()
            self.push()
            self.husky()
            self.statuses()
            self.push_without_refspec()
            self.push_leak()
        except AssertionError as error:
            self.record.problem = str(error)

    def child(self, *, argv: Sequence[str]) -> Step:
        """`argv` from the target's top, with the isolation's mapping."""
        return run_child(argv=argv, cwd=self.layout.target, environment=self.world.isolation.environment())

    def fixture_child(self, *, key: str, argv: Sequence[str]) -> None:
        """A fixture step from the target's top: recorded, and a failure is an assertion that names it."""
        step = self.child(argv=argv)
        self.record.steps[key] = step
        assert step.status == EXIT_SUCCESS, f"the fixture step {key} failed; {step.described()}"

    def make_target(self) -> None:
        """The target with its one commit, its recording hooks in `.git/hooks`, and `origin`."""
        target = self.layout.target
        self.git.git(cwd=self.layout.root, args=[*INIT, target.as_posix()])
        self.git.assert_own_repository(checkout=target)
        write_bytes(path=target / README_NAME, data=README_BYTES)
        self.git.git(cwd=target, args=[*ADD, README_NAME])
        self.git.git(cwd=target, args=[*COMMIT_QUIET, INITIAL_COMMIT])
        for name in TARGET_HOOK_NAMES:
            write_recording_hook(
                path=self.layout.common / GIT_HOOKS_DIR_NAME / name,
                name=name,
                log=self.layout.target_log,
                marker=self.layout.fail_marker,
            )
        self.git.git(cwd=target, args=[*REMOTE_ADD_ORIGIN, self.layout.remote_url])

    def install(self) -> None:
        """The no-commit record, the excludes, the recording `python` in `target/venv/` and the two stand-ins."""
        script = str(INSTALL_MODE_SCRIPT)
        self.fixture_child(key=STEP_INSTALL_MODE, argv=(sys.executable, script, VERB_SET, OPTION_MODE, MODE_NO_COMMIT))
        self.fixture_child(key=STEP_EXCLUDE, argv=(sys.executable, script, VERB_EXCLUDE, *EXCLUDED_ENTRIES))
        stubs.copy_tools(venv=self.layout.recorder, root=self.layout.target, programs=(stubs.PROGRAM_PYTHON,))
        for name in (CHECKS_NAME, RUNNER_NAME):
            write_bytes(path=self.layout.target / SCRIPTS_DIR_NAME / name, data=STAND_IN_TEXT)

    def set_up(self) -> None:
        """Step 1, recorded with the record read right after it, the target's files before and after it and the
        framework hook directory's names."""
        self.record.tree_before_setup = tree_files(top=self.layout.target)
        argv = (sys.executable, str(SETUP_SCRIPT), OPTION_HOOK_SOURCE, str(HOOK_SOURCE))
        self.record.steps[STEP_SETUP] = self.child(argv=argv)
        self.record.steps[STEP_RECORD_READ] = self.git.plain(cwd=self.layout.target, args=READ_RECORD)
        self.record.tree_after_setup = tree_files(top=self.layout.target)
        hooks = self.layout.framework_hooks
        if hooks.is_dir():
            self.record.framework_names = tuple(sorted(path.name for path in hooks.iterdir() if path.is_file()))

    def judge(self, *, key: str, cwd: Path, args: Sequence[str]) -> None:
        """Step 2, then the judged command `args` from `cwd`, with what the logs and `calls.log` gained meanwhile."""
        reading = self.git.plain(cwd=cwd, args=READ_HOOKS_PATH)
        target_before = read_entries(log=self.layout.target_log)
        husky_before = read_entries(log=self.layout.husky_log)
        calls_before = stubs.recorded_calls(venv=self.layout.recorder)
        head_before = self.revision(cwd=cwd, name=HEAD)
        step = self.git.plain(cwd=cwd, args=args)
        self.record.judged[key] = Judged(
            key=key,
            reading=reading,
            step=step,
            target_entries=tuple(read_entries(log=self.layout.target_log)[len(target_before) :]),
            husky_entries=tuple(read_entries(log=self.layout.husky_log)[len(husky_before) :]),
            calls=tuple(stubs.recorded_calls(venv=self.layout.recorder)[len(calls_before) :]),
            head_before=head_before,
            head_after=self.revision(cwd=cwd, name=HEAD),
        )

    def commit_module(self) -> None:
        """Step 3, then `module.py`'s bytes in the work tree and in `HEAD`."""
        target = self.layout.target
        write_bytes(path=target / MODULE_NAME, data=MODULE_BYTES)
        self.git.git(cwd=target, args=[*ADD, MODULE_NAME])
        self.judge(key=JUDGED_MODULE, cwd=target, args=JUDGED_MODULE_ARGS)
        self.record.module_tree = (target / MODULE_NAME).read_bytes()
        self.record.module_head = self.git.blob(cwd=target, name=MODULE_IN_HEAD)

    def commit_refused(self) -> None:
        """Step 4, with the fail marker present while it runs."""
        marker = self.layout.fail_marker
        write_bytes(path=marker, data=b"")
        try:
            self.judge(key=JUDGED_REFUSED, cwd=self.layout.target, args=JUDGED_REFUSED_ARGS)
        finally:
            marker.unlink()

    def commit_linked(self) -> None:
        """Step 5: the linked worktree of a new branch beside the target, and a commit there."""
        linked = self.layout.linked
        self.git.git(cwd=self.layout.target, args=[*WORKTREE_ADD_BRANCH, linked.as_posix()])
        self.git.assert_own_repository(checkout=linked)
        self.judge(key=JUDGED_LINKED, cwd=linked, args=JUDGED_LINKED_ARGS)

    def push(self) -> None:
        """Step 6, then the remote's `main`."""
        self.judge(key=JUDGED_PUSH, cwd=self.layout.target, args=JUDGED_PUSH_ARGS)
        self.record.remote_main = self.revision(cwd=self.layout.remote, name=REMOTE_MAIN_REF)

    def husky(self) -> None:
        """Step 7: husky's hook and value, the session start, and a commit."""
        write_recording_hook(path=self.layout.husky_hook, name=HOOK_PRE_COMMIT, log=self.layout.husky_log, marker=None)
        self.git.git(cwd=self.layout.target, args=[*CONFIG_LOCAL_HOOKS_PATH, HUSKY_VALUE])
        self.record.steps[STEP_SESSION_START] = self.child(
            argv=(sys.executable, str(SETUP_SCRIPT), OPTION_SESSION_START)
        )
        self.judge(key=JUDGED_HUSKY, cwd=self.layout.target, args=JUDGED_HUSKY_ARGS)

    def statuses(self) -> None:
        """Step 8, in the target and in the linked worktree."""
        self.record.steps[STEP_STATUS_TARGET] = self.git.attempt(cwd=self.layout.target, args=STATUS)
        self.record.steps[STEP_STATUS_LINKED] = self.git.attempt(cwd=self.layout.linked, args=STATUS)

    def judge_push(self, *, key: str, args: Sequence[str], remote_ref: str) -> None:
        """The judged push `args` from the target's top, with the remote's `remote_ref` read right before and right
        after it."""
        before = self.revision(cwd=self.layout.remote, name=remote_ref)
        self.judge(key=key, cwd=self.layout.target, args=args)
        after = self.revision(cwd=self.layout.remote, name=remote_ref)
        self.record.remote_moves[key] = RemoteMove(ref=remote_ref, before=before, after=after)

    def push_without_refspec(self) -> None:
        """Step 9: `main`'s upstream set to `origin`'s `main`, then the judged `git push` with no refspec."""
        target = self.layout.target
        self.git.git(cwd=target, args=[*CONFIG_LOCAL, BRANCH_REMOTE_KEY, ORIGIN])
        self.git.git(cwd=target, args=[*CONFIG_LOCAL, BRANCH_MERGE_KEY, REMOTE_MAIN_REF])
        self.judge_push(key=JUDGED_BARE_PUSH, args=JUDGED_BARE_PUSH_ARGS, remote_ref=REMOTE_MAIN_REF)

    def push_leak(self) -> None:
        """Step 10: the branch `leak-work`, the force-added stand-in committed on it, then the judged `git push origin
        leak-work` between two status reads of the target."""
        target = self.layout.target
        self.git.git(cwd=target, args=[*CHECKOUT_NEW_BRANCH, LEAK_BRANCH])
        self.git.git(cwd=target, args=[*ADD_FORCE, LEAK_PATH])
        self.git.git(cwd=target, args=[*COMMIT_QUIET, LEAK_MESSAGE])
        self.record.steps[STEP_STATUS_BEFORE_LEAK] = self.git.attempt(cwd=target, args=STATUS)
        self.judge_push(key=JUDGED_LEAK_PUSH, args=JUDGED_LEAK_PUSH_ARGS, remote_ref=LEAK_REF)
        self.record.steps[STEP_STATUS_AFTER_LEAK] = self.git.attempt(cwd=target, args=STATUS)

    def revision(self, *, cwd: Path, name: str) -> Optional[str]:
        """The object id `name` names in the repository at `cwd`, None when it names none."""
        step = self.git.attempt(cwd=cwd, args=[*REV_PARSE_VERIFY, name])
        answer = step.output.strip()
        return answer if step.status == GIT_SUCCESS and answer else None


def build_world(*, root: Path) -> World:
    """The isolation, the bare remote and the recording venv under `root` (resolved, so every git argument is
    absolute), then the sequence."""
    assert shutil.which(cmd=GIT_PROGRAM) is not None, update_e2e.GIT_MISSING
    for source in (INSTALL_MODE_SCRIPT, SETUP_SCRIPT, HOOK_SOURCE):
        assert source.exists(), MISSING_SOURCE.format(path=source)
    root = root.resolve()
    isolation = write_isolation(root=root)
    git = WorldGit(base=root, isolation=isolation)
    layout = Layout(
        root=root,
        target=root / TARGET_NAME,
        linked=root / LINKED_NAME,
        remote=root / REMOTE_NAME,
        recorder=root / RECORDER_NAME,
        target_log=root / TARGET_LOG_NAME,
        husky_log=root / HUSKY_LOG_NAME,
        fail_marker=root / TARGET_FAIL_MARKER_NAME,
    )
    git.git(cwd=root, args=[*INIT_BARE, layout.remote.as_posix()])
    stubs.recording_venv(directory=layout.recorder)
    world = World(layout=layout, isolation=isolation, record=Record())
    NoCommitSequence(world=world, git=git).run_all()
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
    """The module's world, built on first use inside a test body (as `e2e_git_hooks.py`'s)."""
    return LazyWorld(factory=tmp_path_factory)


# --- The judges -----------------------------------------------------------------------------------------------------


def report(*, failures: Sequence[str]) -> str:
    return LINE_FEED.join(failures)


def stopped(*, world: World) -> str:
    problem = world.record.problem
    return f"; the sequence stopped: {problem}" if problem else ""


def step_of(*, world: World, key: str) -> Tuple[Optional[Step], List[str]]:
    """The recorded step `key`, and a failure where it exited other than 0 or was not recorded."""
    step = world.record.steps.get(key)
    if step is None:
        return None, [f"{key} is not recorded{stopped(world=world)}"]
    if step.status != EXIT_SUCCESS:
        return step, [f"{key} exits {step.status}, not {EXIT_SUCCESS}: {step.described()}"]
    return step, []


def reading_failures(*, world: World, judged: Judged) -> List[str]:
    """The `core.hooksPath` read right before the judged command is the framework hook directory (AC-1.3)."""
    reading = judged.reading
    value = reading.output.rstrip(GIT_LINE_ENDS)
    hooks = world.layout.framework_hooks
    if reading.status == GIT_SUCCESS and names_path(text=value, path=hooks):
        return []
    return [f"{judged.key}: the core.hooksPath read right before it is not {hooks}: {reading.described()}"]


def bypass_failures(*, judged: Judged) -> List[str]:
    """The judged argument list holds no `-c` or `--config-env` option and no bypass."""
    found = [
        argument
        for argument in judged.step.argv[1:]
        if argument in BYPASS_ARGUMENTS or argument.startswith(CONFIG_OPTION_PREFIXES)
    ]
    return [f"{judged.key} carries {found}: {judged.step.described()}"] if found else []


def judged_of(*, world: World, key: str) -> Tuple[Optional[Judged], List[str]]:
    """The judged command `key`, with a failure where it was not recorded, did not run under the framework hook
    directory, or bypassed the hooks."""
    judged = world.record.judged.get(key)
    if judged is None:
        return None, [f"{key} is not recorded{stopped(world=world)}"]
    failures = reading_failures(world=world, judged=judged)
    failures.extend(bypass_failures(judged=judged))
    return judged, failures


def success_failures(*, judged: Judged) -> List[str]:
    if judged.step.status == EXIT_SUCCESS:
        return []
    return [f"{judged.key} exits {judged.step.status}, not {EXIT_SUCCESS}: {judged.step.described()}"]


def named(*, entries: Sequence[HookEntry], name: str) -> List[HookEntry]:
    return [entry for entry in entries if entry.name == name]


def pre_commit_entry_failures(*, judged: Judged, entries: Sequence[HookEntry], top: Path, log: Path) -> List[str]:
    """`log` gained, during the judged command, one pre-commit entry with no arguments whose top is `top`."""
    found = named(entries=entries, name=HOOK_PRE_COMMIT)
    if len(found) == 1 and found[0].arguments == () and names_path(text=found[0].top, path=top):
        return []
    return [
        f"{judged.key}: {log} gained {found}, not one {HOOK_PRE_COMMIT} entry with no arguments and the top {top}; "
        f"all it gained: {list(entries)}; {judged.step.described()}"
    ]


def message_file_failures(*, world: World, judged: Judged) -> List[str]:
    """The target log gained one commit-msg entry whose one argument is the message file git names: the common
    directory's `COMMIT_EDITMSG`, joined to the top where git passes it relative."""
    found = named(entries=judged.target_entries, name=HOOK_COMMIT_MSG)
    if len(found) == 1 and len(found[0].arguments) == 1:
        candidate = Path(found[0].arguments[0])
        if not candidate.is_absolute():
            candidate = world.layout.target / candidate
        if names_path(text=str(candidate), path=world.layout.common / COMMIT_MESSAGE_FILE):
            return []
    return [
        f"{judged.key}: {world.layout.target_log} gained {found}, not one {HOOK_COMMIT_MSG} entry whose one argument "
        f"is {world.layout.common / COMMIT_MESSAGE_FILE}; {judged.step.described()}"
    ]


def no_call_failures(*, world: World, judged: Judged) -> List[str]:
    """`calls.log` gained no call during the judged command (AC-3.1)."""
    if not judged.calls:
        return []
    log = stubs.calls_log(venv=world.layout.recorder)
    return [f"{judged.key}: {log} gained {list(judged.calls)}, not no call; {judged.step.described()}"]


def module_failures(*, world: World) -> List[str]:
    """`module.py` in the work tree and in `HEAD` holds the bytes written (AC-3.2)."""
    record = world.record
    failures: List[str] = []
    for where, data in (("the work tree", record.module_tree), (MODULE_IN_HEAD, record.module_head)):
        if data != MODULE_BYTES:
            failures.append(f"{MODULE_NAME} in {where} holds {data!r}, not {MODULE_BYTES!r}{stopped(world=world)}")
    return failures


def full_checks_failures(*, world: World, judged: Judged) -> List[str]:
    """`calls.log` gained, from the target's venv `python`, the `run_checks.py` call with the three groups, then one
    `run_tests.py` call with no argument, each with the target's top as its `cwd` (AC-4.1)."""
    target = world.layout.target
    scripts = target / SCRIPTS_DIR_NAME
    expected: Tuple[Tuple[Path, Tuple[str, ...]], ...] = (
        (scripts / CHECKS_NAME, CHECK_GROUPS),
        (scripts / RUNNER_NAME, ()),
    )
    calls = list(judged.calls)
    log = stubs.calls_log(venv=world.layout.recorder)
    if len(calls) != len(expected):
        return [
            f"{judged.key}: {log} gained {len(calls)} calls, not {len(expected)}: {calls}; {judged.step.described()}"
        ]
    failures: List[str] = []
    for call, (script, rest) in zip(calls, expected):
        arguments = tuple(call.arguments)
        if not (
            call.program == PROGRAM_PYTHON
            and names_path(text=call.directory, path=target)
            and arguments[:1]
            and names_path(text=arguments[0], path=script)
            and arguments[1:] == rest
            and names_path(text=call.cwd, path=target)
        ):
            failures.append(
                f"{judged.key}: {call} is not {PROGRAM_PYTHON} of {target}'s venv running {script} {list(rest)} "
                f"from {target}"
            )
    return failures


def push_entry_failures(*, world: World, judged: Judged) -> List[str]:
    """The target log gained one pre-push entry whose arguments are `origin` and the remote's location, and whose
    input is the one line git writes for `main` (AC-2.1, AC-2.2)."""
    found = named(entries=judged.target_entries, name=HOOK_PRE_PUSH)
    head = judged.head_before or ""
    line = PUSH_LINE.format(
        local_ref=REMOTE_MAIN_REF, local=head, remote_ref=REMOTE_MAIN_REF, remote=ZERO_DIGIT * len(head)
    )
    expected_input = line.encode(encoding=TEXT_ENCODING)
    arguments = (ORIGIN, world.layout.remote_url)
    if head and len(found) == 1 and found[0].arguments == arguments and found[0].stdin == expected_input:
        return []
    return [
        f"{judged.key}: {world.layout.target_log} gained {found}, not one {HOOK_PRE_PUSH} entry with the arguments "
        f"{list(arguments)} and the input {expected_input!r}; {judged.step.described()}"
    ]


def printed_lines_failures(*, world: World, key: str, phrase: str, following: Sequence[str]) -> List[str]:
    """The step `key` exited 0 and printed a line that names the framework hook directory and `phrase`, then exactly
    the lines `following` (AC-1.3, AC-1.9, AC-5.2; #176 AC-3)."""
    step, failures = step_of(world=world, key=key)
    if step is None:
        return failures
    hooks = world.layout.framework_hooks
    lines = step.lines()
    first = lines[0] if lines else ""
    if lines[1:] != list(following) or phrase not in first or not line_names_path(line=first, path=hooks):
        failures.append(
            f"{key} prints {lines}, not one line naming {hooks} and {phrase!r} followed by {list(following)}: "
            f"{step.described()}"
        )
    return failures


def recorded_command_of(*, world: World) -> Tuple[str, List[str]]:
    """The command the record holds right after setup, `UNREAD_COMMAND` where its read printed no value; and a failure
    where that read was not recorded, did not exit 0 or printed a value that is not a candidate command (#229 AC-1.3:
    the command setup recorded, a selected command)."""
    step = world.record.steps.get(STEP_RECORD_READ)
    if step is None:
        return UNREAD_COMMAND, [f"{STEP_RECORD_READ} is not recorded{stopped(world=world)}"]
    value = step.output.rstrip(GIT_LINE_ENDS) if step.status == GIT_SUCCESS else ""
    if value in CANDIDATE_COMMANDS:
        return value, []
    return value or UNREAD_COMMAND, [
        f"{STEP_RECORD_READ} reads {value!r}, not one of {list(CANDIDATE_COMMANDS)}: {step.described()}"
    ]


def one_line_failures(*, world: World, key: str, phrase: str) -> List[str]:
    """The step `key` exited 0 and printed one line, which names the framework hook directory and `phrase` (AC-5.2)."""
    return printed_lines_failures(world=world, key=key, phrase=phrase, following=())


def framework_directory_failures(*, world: World) -> List[str]:
    """Every value step 2 read is the framework hook directory, which held `pre-commit`, `pre-push` and `commit-msg`
    after setup (AC-1.3, AC-1.9)."""
    failures: List[str] = []
    for key in JUDGED_KEYS:
        judged = world.record.judged.get(key)
        if judged is None:
            failures.append(f"{key} is not recorded{stopped(world=world)}")
        else:
            failures.extend(reading_failures(world=world, judged=judged))
    names = world.record.framework_names or ()
    missing = [name for name in TARGET_HOOK_NAMES if name not in names]
    if missing:
        failures.append(f"{world.layout.framework_hooks} holds {list(names)} after setup, without {missing}")
    return failures


def work_tree_failures(*, world: World) -> List[str]:
    """Setup left the target's files and bytes as they were; no `.githooks/`, `.pre-commit-config.yaml` or
    `.secrets.baseline` is in either work tree; step 8 exited 0 and printed nothing in either (AC-1.6)."""
    before = world.record.tree_before_setup or {}
    after = world.record.tree_after_setup or {}
    failures: List[str] = []
    if world.record.tree_after_setup is None or before != after:
        changed = sorted(name for name in set(before) | set(after) if before.get(name) != after.get(name))
        failures.append(f"setup changed the target's files {changed}{stopped(world=world)}")
    for top in (world.layout.target, world.layout.linked):
        present = [name for name in ABSENT_PATHS if (top / name).exists()]
        if present:
            failures.append(f"{top} holds {present}")
    for key in (STEP_STATUS_TARGET, STEP_STATUS_LINKED):
        status, status_failures = step_of(world=world, key=key)
        failures.extend(status_failures)
        if status is not None and status.output:
            failures.append(f"{key} prints {status.lines()}, not nothing: {status.described()}")
    return failures


def refused_failures(*, judged: Judged) -> List[str]:
    """The judged command exited non-zero."""
    if judged.step.status != EXIT_SUCCESS:
        return []
    return [f"{judged.key} exits {EXIT_SUCCESS}, not non-zero: {judged.step.described()}"]


def remote_unmoved_failures(*, world: World, key: str) -> List[str]:
    """The remote ref read around the judged push `key` names right after it what it named right before it: still
    absent, or still the old object id (#176 AC-1, AC-3)."""
    move = world.record.remote_moves.get(key)
    if move is None:
        return [f"{key}: the remote's ref around it is not recorded{stopped(world=world)}"]
    if move.after == move.before:
        return []
    return [f"{key}: the remote's {move.ref} is {move.after} after it, not {move.before} as right before it"]


def blocked_line_failures(*, judged: Judged, path: str) -> List[str]:
    """A line of the judged command's standard error holds `BLOCKED` and `path` (#176 AC-1)."""
    if any(WORD_BLOCKED in line and path in line for line in judged.step.log.splitlines()):
        return []
    return [
        f"{judged.key}: no line of its standard error holds {WORD_BLOCKED!r} and {path!r}: {judged.step.described()}"
    ]


def status_unchanged_failures(*, world: World) -> List[str]:
    """The status read right before step 10's push and the one right after it exited 0 and printed the same."""
    before, failures = step_of(world=world, key=STEP_STATUS_BEFORE_LEAK)
    after, after_failures = step_of(world=world, key=STEP_STATUS_AFTER_LEAK)
    failures.extend(after_failures)
    if before is not None and after is not None and before.output != after.output:
        failures.append(
            f"the target's status changed across {JUDGED_LEAK_PUSH}: {before.lines()} before, {after.lines()} after"
        )
    return failures


# --- The rows -------------------------------------------------------------------------------------------------------


def test_setup_sets_the_absolute_value_and_writes_nothing_in_the_tree(world: LazyWorld) -> None:
    """AC-1.3, AC-1.6, AC-1.9, #176 AC-3 (review iteration-01 B1), #229 AC-1.3 and UB-3: setup exits 0 and prints the
    set line, which names the framework hook directory and `commit-msg`, then `LINE_PUSH_DEFAULT`, then `LINE_COMMAND`
    naming the command the record holds right after it, a candidate command, and nothing else; every value step 2
    reads is `<common>/framework-hooks`, which holds `pre-commit`, `pre-push` and `commit-msg`; setup leaves the
    target's files and bytes as they were; no `.githooks/`, `.pre-commit-config.yaml` or `.secrets.baseline` exists in
    either work tree, and step 8 prints nothing in either."""
    built = world.result()
    command, failures = recorded_command_of(world=built)
    following = (LINE_PUSH_DEFAULT, LINE_COMMAND.format(command=command))
    failures.extend(printed_lines_failures(world=built, key=STEP_SETUP, phrase=HOOK_COMMIT_MSG, following=following))
    failures.extend(framework_directory_failures(world=built))
    failures.extend(work_tree_failures(world=built))
    assert failures == [], report(failures=failures)


def test_the_commit_runs_the_targets_hooks_and_leaves_the_file_as_written(world: LazyWorld) -> None:
    """AC-2.1, AC-2.8, AC-3.1, AC-3.2: step 3 exits 0; the target log gained one pre-commit entry with no arguments
    and the target's top, and one commit-msg entry whose one argument is the message file git names; `calls.log`
    gained no call; `module.py` in the work tree and in `HEAD` holds the bytes written."""
    built = world.result()
    judged, failures = judged_of(world=built, key=JUDGED_MODULE)
    if judged is not None:
        failures.extend(success_failures(judged=judged))
        failures.extend(
            pre_commit_entry_failures(
                judged=judged, entries=judged.target_entries, top=built.layout.target, log=built.layout.target_log
            )
        )
        failures.extend(message_file_failures(world=built, judged=judged))
        failures.extend(no_call_failures(world=built, judged=judged))
    failures.extend(module_failures(world=built))
    assert failures == [], report(failures=failures)


def test_a_failing_target_hook_refuses_the_commit(world: LazyWorld) -> None:
    """AC-2.3: with the fail marker present, step 4 exits non-zero and `HEAD` is unchanged; the refusal is the target
    hook's: the target log gained its one pre-commit entry."""
    built = world.result()
    judged, failures = judged_of(world=built, key=JUDGED_REFUSED)
    if judged is not None:
        if judged.step.status == EXIT_SUCCESS:
            failures.append(f"{judged.key} exits {EXIT_SUCCESS}, not non-zero: {judged.step.described()}")
        if judged.head_before is None or judged.head_after != judged.head_before:
            failures.append(f"{judged.key}: {HEAD} is {judged.head_after}, not {judged.head_before} as before it")
        failures.extend(
            pre_commit_entry_failures(
                judged=judged, entries=judged.target_entries, top=built.layout.target, log=built.layout.target_log
            )
        )
    assert failures == [], report(failures=failures)


def test_a_linked_worktree_commit_runs_the_same_hooks(world: LazyWorld) -> None:
    """AC-6.1: step 5 exits 0, and the target log gained a pre-commit entry with the linked worktree's top."""
    built = world.result()
    judged, failures = judged_of(world=built, key=JUDGED_LINKED)
    if judged is not None:
        failures.extend(success_failures(judged=judged))
        failures.extend(
            pre_commit_entry_failures(
                judged=judged, entries=judged.target_entries, top=built.layout.linked, log=built.layout.target_log
            )
        )
    assert failures == [], report(failures=failures)


def test_the_push_chains_gits_arguments_and_input_and_runs_the_full_checks(world: LazyWorld) -> None:
    """AC-2.1, AC-2.2, AC-4.1, AC-4.3: step 6 exits 0; the pre-push entry's arguments are `origin` and the remote's
    location as git passes it, and its input is `refs/heads/main <HEAD> refs/heads/main <zero object name>` and a line
    feed; `calls.log` gained, from the venv `python`, the `run_checks.py` call with the three groups and then one
    `run_tests.py` call, each with the target's top as its `cwd`; the output holds `LINE_CHECKS_PASSED`; the remote's
    `main` is the target's `HEAD`."""
    built = world.result()
    judged, failures = judged_of(world=built, key=JUDGED_PUSH)
    if judged is not None:
        failures.extend(success_failures(judged=judged))
        failures.extend(push_entry_failures(world=built, judged=judged))
        failures.extend(full_checks_failures(world=built, judged=judged))
        if LINE_CHECKS_PASSED not in f"{judged.step.output}{judged.step.log}":
            failures.append(f"{judged.key} prints no {LINE_CHECKS_PASSED!r}: {judged.step.described()}")
        if judged.head_after is None or built.record.remote_main != judged.head_after:
            failures.append(
                f"the remote's {TRUNK} is {built.record.remote_main}, not the target's {HEAD} {judged.head_after}"
            )
    assert failures == [], report(failures=failures)


def test_a_husky_value_is_replaced_at_session_start_and_chained(world: LazyWorld) -> None:
    """AC-5.2: the session-start repair exits 0 and prints one line that names the framework hook directory and
    `local value .husky/_`; step 7 exits 0; `.husky/_/pre-commit`'s log gained its entry, and the log of the target's
    `.git/hooks` gained none."""
    built = world.result()
    layout = built.layout
    failures = one_line_failures(world=built, key=STEP_SESSION_START, phrase=REPLACED_HUSKY)
    judged, judged_failures = judged_of(world=built, key=JUDGED_HUSKY)
    failures.extend(judged_failures)
    if judged is not None:
        failures.extend(success_failures(judged=judged))
        failures.extend(
            pre_commit_entry_failures(
                judged=judged, entries=judged.husky_entries, top=layout.target, log=layout.husky_log
            )
        )
        if judged.target_entries:
            failures.append(
                f"{judged.key}: {layout.target_log} gained {list(judged.target_entries)}, not none: "
                f"{judged.step.described()}"
            )
    assert failures == [], report(failures=failures)


def test_a_push_without_a_refspec_fails_and_leaves_the_remote_as_it_was(world: LazyWorld) -> None:
    """#176 AC-3: with `main`'s upstream `origin`'s `main`, no `remote.origin.push` and no worktree-scope value, step
    9's `git push` exits non-zero, and the remote's `main` names right after it what it named right before it. Its one
    new commit changes no path, so no framework path is carried: only `push.default` can refuse it."""
    built = world.result()
    judged, failures = judged_of(world=built, key=JUDGED_BARE_PUSH)
    if judged is not None:
        failures.extend(refused_failures(judged=judged))
    failures.extend(remote_unmoved_failures(world=built, key=JUDGED_BARE_PUSH))
    assert failures == [], report(failures=failures)


def test_a_force_added_framework_file_is_refused_at_the_push(world: LazyWorld) -> None:
    """#176 AC-1: step 10's `git push origin leak-work`, whose one new commit adds `scripts/run_checks.py`, which the
    exclude file hides by its anchored entry `/scripts/run_checks.py`, exits non-zero; a line of its standard error
    holds `BLOCKED` and `scripts/run_checks.py`; the remote's `refs/heads/leak-work` names right after it what it named
    right before it (no object: the branch is new); `calls.log` gained no call, so the full checks did not start; the
    target's `git status --porcelain` prints the same right before and right after it."""
    built = world.result()
    judged, failures = judged_of(world=built, key=JUDGED_LEAK_PUSH)
    if judged is not None:
        failures.extend(refused_failures(judged=judged))
        failures.extend(blocked_line_failures(judged=judged, path=LEAK_PATH))
        failures.extend(no_call_failures(world=built, judged=judged))
    failures.extend(remote_unmoved_failures(world=built, key=JUDGED_LEAK_PUSH))
    failures.extend(status_unchanged_failures(world=built))
    assert failures == [], report(failures=failures)
