"""framework-paths — PreToolUse gate: a managed framework file is changed on an update branch, never by hand.

A project installed with `scripts/framework_install.py` records every framework file it installed in
`config/framework-lock.json`, with its class (issue #170). A `managed` file, or one the lock records with no class,
is the release's copy: the next update replaces it, so a hand correction made in issue work does not survive it. So a
write tool call (Claude Code `Write`, `Edit`, `MultiEdit`, `NotebookEdit`; Kiro `fs_write` / `write`) whose target is
such a file is refused off a `framework-update-*` branch, a detached HEAD included, and the refusal names the two
routes a correction takes: an overlay recorded in the lock, or `own` (the file becomes the project's).

The worktree that CONTAINS the target decides, not the session's project directory: the first of the target and its
parents that holds `.git` (a directory, or a linked worktree's `gitdir:` file) is the root; its lock, its HEAD and the
target's path relative to it are judged. Only the file system is read; git is asked only for a reftable repository's
`HEAD` stub (`ref: refs/heads/.invalid`, https://git-scm.com/docs/reftable "Backward compatibility").

Fails OPEN on every read it cannot make: no target, no worktree, a lock that is missing, not UTF-8, not JSON, not an
object or whose `files` is not an object, and a HEAD it cannot read all allow the call (AC-8.5). A project without a
lock never sees this gate refuse. A project's own gates and its `hooks.config.json` are no `files` key, so writes to
them pass (UB-2). Switched off by `"disabled_gates": ["framework-paths"]` in `hooks.config.json`.

Hooks cannot import the installer, so the lock's names are this module's own constants; the unshipped
`test/test_gate_framework_paths_contract.py` pins them to the engine's.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional

import hooklib as lib

HOOK = "framework-paths"
EVENT = "pre-tool-use"  # the dispatcher runs this gate on this event
ORDER = 50  # framework gates 10..90: after archive-after-verdict (45)
#: PreToolUse only: the write tools of both hosts, one set, as the shell gates hold `Bash` beside `execute_bash`.
TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit", "fs_write", "write"}

# --- the lock (equal to the engine's `lock` and `ownership` values and `project.BRANCH_PREFIX`) ------------------
LOCK_RELATIVE = "config/framework-lock.json"
FIELD_FILES = "files"
FIELD_CLASSES = "classes"
CLASS_MANAGED = "managed"
UPDATE_BRANCH_PREFIX = "framework-update-"

# --- the payload ------------------------------------------------------------------------------------------------
FIELD_TOOL_INPUT = "tool_input"
#: The target fields, in the order read: Claude Code's `file_path` and `notebook_path`, Kiro's `path`.
TARGET_FIELDS = ("file_path", "notebook_path", "path")

# --- the worktree and its HEAD ------------------------------------------------------------------------------------
GIT_DIRNAME = ".git"
HEAD_FILENAME = "HEAD"
REF_PREFIX = "ref: "
BRANCH_REF_PREFIX = "refs/heads/"
#: The refname of a reftable repository's `HEAD` stub: the branch is only git's to tell.
REFTABLE_STUB_REF = "refs/heads/.invalid"
SYMBOLIC_REF_ARGS = ("symbolic-ref", "--quiet", "HEAD")
#: `git symbolic-ref` exit statuses (https://git-scm.com/docs/git-symbolic-ref, EXIT STATUS); any other is unreadable.
SYMBOLIC_REF_BRANCH = 0
SYMBOLIC_REF_DETACHED = 1
TEXT_ENCODING = "utf-8"
DETAIL_PATH = "path"

#: The refusal (AC-8.4): the install path, the lock that records it, and both routes.
MESSAGE = (
    "{hook}: REFUSED — `{path}` is a managed framework file: {lock} records it, and this worktree is not on a "
    "`{prefix}*` branch, so the next framework update would overwrite a hand edit of it.\n"
    "Make the change through one of two routes:\n"
    "  * an overlay: record an overlay for `{path}` in {lock}, the record scripts/framework_installer/lock.py "
    "describes; `apply` applies it on a `{prefix}*` branch;\n"
    "  * make it the project's own file: `python scripts/framework_install.py own {path} --reason <text>`.\n"
)


class FrameworkPathsError(Exception):
    """A read this gate cannot make; the gate allows the call (fail open, AC-8.5). `details` names the path."""

    def __init__(self, message: str, details: Optional[Dict[str, str]] = None) -> None:
        super().__init__(message)
        self.details = details


class UnreadableLockError(FrameworkPathsError):
    """The lock is missing or unreadable, not UTF-8, not JSON, not an object, or its `files` is not an object."""


class UnreadableHeadError(FrameworkPathsError):
    """The worktree's HEAD cannot be read: no git dir, no `HEAD` file, not UTF-8, or git could not tell."""


def _target(ctx: lib.Context) -> Optional[str]:
    """The first non-empty string of the call's `tool_input` target fields; None when it names none."""
    tool_input = ctx.payload.data.get(FIELD_TOOL_INPUT)
    if not isinstance(tool_input, dict):
        return None
    for field_name in TARGET_FIELDS:
        value = tool_input.get(field_name)
        if isinstance(value, str) and value:
            return value
    return None


def containing_worktree(target: Path) -> Optional[Path]:
    """The first of `target` and its parents that holds `.git` as a directory or a file; None when none does.
    Reads only the file system and starts no process."""
    for directory in (target, *target.parents):
        dot = directory / GIT_DIRNAME
        if dot.is_dir() or dot.is_file():
            return directory
    return None


def _branch_name(refname: str) -> Optional[str]:
    """The branch `refs/heads/<name>` names; None (a detached HEAD) for any other refname."""
    return refname[len(BRANCH_REF_PREFIX) :] if refname.startswith(BRANCH_REF_PREFIX) else None


def _reftable_branch(root: Path) -> Optional[str]:
    """The branch git names for the reftable `HEAD` of the worktree at `root`, asked in `root`; None for a detached
    HEAD (status 1). Raises UnreadableHeadError when git cannot run, exits with any other status, or prints a name
    that is not UTF-8."""
    details = {DETAIL_PATH: str(root)}
    try:
        status, output = lib._git_bytes(args=list(SYMBOLIC_REF_ARGS), cwd=root)  # noqa: SLF001 — library helper
    except lib.GitCallError as error:
        raise UnreadableHeadError(message=f"git cannot tell the HEAD of {root}: {error}", details=details) from error
    if status == SYMBOLIC_REF_DETACHED:
        return None
    if status != SYMBOLIC_REF_BRANCH:
        raise UnreadableHeadError(message=f"git symbolic-ref exited {status} in {root}", details=details)
    try:
        refname = output.decode(encoding=TEXT_ENCODING).strip()
    except UnicodeDecodeError as error:
        raise UnreadableHeadError(message=f"git named a HEAD of {root} that is not UTF-8", details=details) from error
    return _branch_name(refname=refname)


def branch_of(root: Path) -> Optional[str]:
    """The branch the HEAD of the worktree at `root` names; None for a detached HEAD. A reftable `HEAD` stub is
    asked of git in `root`. Raises UnreadableHeadError for a HEAD this gate cannot read."""
    git_dir = lib._git_dir_noexec(project_dir=root)  # noqa: SLF001 — library helper
    if git_dir is None:
        raise UnreadableHeadError(message=f"{root} names no git dir", details={DETAIL_PATH: str(root)})
    head_file = git_dir / HEAD_FILENAME
    try:
        head = head_file.read_bytes().decode(encoding=TEXT_ENCODING).strip()
    except (OSError, UnicodeDecodeError) as error:
        raise UnreadableHeadError(
            message=f"cannot read {head_file}: {error}", details={DETAIL_PATH: str(head_file)}
        ) from error
    if not head.startswith(REF_PREFIX):
        return None
    refname = head[len(REF_PREFIX) :].strip()
    if refname == REFTABLE_STUB_REF:
        return _reftable_branch(root=root)
    return _branch_name(refname=refname)


def _lock_document(root: Path) -> Dict[str, object]:
    """The lock of the worktree at `root`, read strictly as UTF-8 text and then as JSON: an object whose `files` is
    an object. Raises UnreadableLockError otherwise."""
    lock = root / LOCK_RELATIVE
    details = {DETAIL_PATH: str(lock)}
    try:
        document = json.loads(s=lock.read_bytes().decode(encoding=TEXT_ENCODING))
    except (OSError, ValueError, RecursionError) as error:
        raise UnreadableLockError(message=f"cannot read {lock}: {error!r}", details=details) from error
    if not isinstance(document, dict) or not isinstance(document.get(FIELD_FILES), dict):
        raise UnreadableLockError(message=f"{lock} is no object with a `files` object", details=details)
    return document


def lock_class(root: Path, install_path: str) -> Optional[object]:
    """The class the lock of the worktree at `root` records for `install_path`, as the lock holds it: CLASS_MANAGED
    when the path is a `files` key with no class (UB-3; a `classes` member that is not an object gives none), None
    when it is no `files` key. A class is compared, never hashed: it may be any JSON value. Raises
    UnreadableLockError for a lock this gate cannot read."""
    document = _lock_document(root=root)
    files = document[FIELD_FILES]
    if not isinstance(files, dict) or install_path not in files:
        return None
    classes = document.get(FIELD_CLASSES)
    if not isinstance(classes, dict) or install_path not in classes:
        return CLASS_MANAGED
    return classes[install_path]


def judged_decision(message: str) -> lib.Decision:
    """The answer to a judged call (the Q-001 decision point): refuse it, exit 2, with `message`."""
    return lib.block(reason=message)


def run(ctx: lib.Context) -> lib.Decision:
    if ctx.payload.tool_name not in TOOLS:
        return lib.allow()
    target = _target(ctx=ctx)
    if target is None:
        return lib.allow()
    try:
        path = Path(target)
        resolved = (path if path.is_absolute() else ctx.project_dir / path).resolve()
        root = containing_worktree(target=resolved)
        if root is None:
            return lib.allow()
        install_path = resolved.relative_to(root).as_posix()
        if lock_class(root=root, install_path=install_path) != CLASS_MANAGED:
            return lib.allow()
        branch = branch_of(root=root)
    except (FrameworkPathsError, OSError, ValueError, RuntimeError):
        return lib.allow()  # a read the gate cannot make: fail open (AC-8.5)
    if branch is not None and branch.startswith(UPDATE_BRANCH_PREFIX):
        return lib.allow()
    return judged_decision(
        message=MESSAGE.format(hook=HOOK, path=install_path, lock=LOCK_RELATIVE, prefix=UPDATE_BRANCH_PREFIX)
    )
