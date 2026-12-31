"""The framework paths gate (`gate_framework_paths`, issue #170 design D12): 0 = allow the write, 2 = refuse it.

The gate judges a write tool call by the worktree that holds its target (AC-8.2): that worktree's
`config/framework-lock.json` records the install paths and their classes, its HEAD names the branch, and the install
path is the target relative to its root. A path the lock records as `managed`, or with no class, is refused off a
`framework-update-*` branch, a detached HEAD included (AC-8.3), with a message that names the path and both routes
(AC-8.4); every other call is allowed (AC-8.5, UB-1, UB-2). The rows are design § Testing Strategy "The gate".

Every case runs on real temporary git repositories: one template commit per module, copied per case and checked out
on `main`, detached, or on an update branch, and linked worktrees added with `git worktree add` inside the main
checkout as `.claude/worktrees/<name>`, the layout an issue worktree has. The lock and the target files are written
into the working tree, which is all the gate reads. A reftable `HEAD` is the stub `ref: refs/heads/.invalid` written
over a real `HEAD`, with `hooklib._git_bytes` replaced by a stand-in that records each call, so no case needs a
reftable-capable git. Every git call of the fixtures carries a fixed identity and an empty hooks directory.

The gate is a module this change adds: each test loads it by path from this suite's `HOOKS_DIR` in its own body, after
asserting that the file exists and before using any name it declares, so until the gate lands each test fails on that
assertion, never on collection. The expected decisions and texts are this module's own literals. This file ships to
every project: pytest and the standard library only (the Hypothesis property and the pin to the engine's constants
live in the unshipped `test/test_gate_framework_paths_contract.py`); Python 3.9 compatible.

Run: ``python scripts/run_tests.py src/hooks/tests/test_gate_framework_paths.py``
"""

from __future__ import annotations

import importlib.util
import inspect
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Dict, List, Mapping, NamedTuple, Optional, Sequence, Tuple

import pytest

import hooklib as lib

HOOKS_DIR = Path(__file__).resolve().parent.parent

# --- the gate under test (design D12) -------------------------------------------------------------------------------
GATE_FILE = HOOKS_DIR / "gate_framework_paths.py"
GATE_MODULE = "_gate_framework_paths_under_test"
MISSING_GATE = f"the gate {GATE_FILE.name} does not exist in {HOOKS_DIR} (issue #170 design D12)"
NAME_RUN = "run"
NAME_TOOLS = "TOOLS"
NAME_JUDGED_DECISION = "judged_decision"
PARAMETER_MESSAGE = "message"
NAME_GIT_BYTES = "_git_bytes"
ALLOW = 0
BLOCK = 2

# --- the payload ----------------------------------------------------------------------------------------------------
FIELD_HOOK_EVENT = "hook_event_name"
FIELD_CWD = "cwd"
FIELD_TOOL_NAME = "tool_name"
FIELD_TOOL_INPUT = "tool_input"
FIELD_FILE_PATH = "file_path"
FIELD_NOTEBOOK_PATH = "notebook_path"
FIELD_PATH = "path"
FIELD_CONTENT = "content"
FIELD_OLD_STRING = "old_string"
FIELD_NEW_STRING = "new_string"
FIELD_EDITS = "edits"
FIELD_NEW_SOURCE = "new_source"
FIELD_COMMAND = "command"
FIELD_FILE_TEXT = "file_text"
CLAUDE_PRE_TOOL_USE = "PreToolUse"
KIRO_PRE_TOOL_USE = "preToolUse"
KIRO_CREATE = "create"
WRITTEN_TEXT = "the text the tool would write\n"

# --- the lock (design D12 "The lock"; #168 § Lock and checksum file) -------------------------------------------------
LOCK_RELATIVE = "config/framework-lock.json"
LOCK_MODULE = "scripts/framework_installer/lock.py"
FIELD_FORMAT = "format"
FIELD_RELEASE_TAG = "release_tag"
FIELD_GROUPS = "groups"
FIELD_FILES = "files"
FIELD_LEFT_TO_MERGE = "left_to_merge"
FIELD_CLASSES = "classes"
LOCK_FORMAT = 1
RELEASE_TAG = "v2026.12.01"
GROUPS = ["claude", "kiro"]
JSON_INDENT = 2
TEXT_ENCODING = "utf-8"
OTHER_ENCODING = "utf-16"
CLASS_MANAGED = "managed"
CLASS_MERGED = "merged"
OTHER_CLASSES = (CLASS_MERGED, "structured", "seeded", "project", "tolerant")

# --- the install paths ----------------------------------------------------------------------------------------------
MANAGED_PATH = ".claude/rules/no-guessing.md"
HOOKS_PATH = ".claude/hooks/hooks.py"
KIRO_PATH = ".kiro/steering/no-guessing.md"
#: Built from prefixes: the two client source paths are invented lock data, not files of this repository.
CLAUDE_CLIENT_PREFIX = "clients/claude/"
KIRO_CLIENT_PREFIX = "clients/kiro/"
RECORDED_FILES = {
    MANAGED_PATH: f"{CLAUDE_CLIENT_PREFIX}rules/no-guessing.md",
    HOOKS_PATH: "src/hooks/hooks.py",
    KIRO_PATH: f"{KIRO_CLIENT_PREFIX}steering/no-guessing.md",
}
UNRECORDED_PATH = "src/app.py"
PROJECT_GATE_PATH = ".claude/hooks/gate_local.py"
PROJECT_HOOKS_CONFIG_PATH = ".claude/hooks/hooks.config.json"
TARGET_BYTES = b"installed content\n"

# --- the message (AC-8.4, design D12 "The message") ------------------------------------------------------------------
OWN_ROUTE = "own {path} --reason"
OWN_COMMAND = "python scripts/framework_install.py own {path} --reason"
UPDATE_BRANCH_PREFIX = "framework-update-"
OVERLAY_ROUTE = "an overlay"
APPLY_ROUTE = "`apply` applies it"
JUDGED_MESSAGE = "framework-paths: the message judged_decision is given (set by the test)"

# --- git --------------------------------------------------------------------------------------------------------------
GIT = "git"
GIT_TIMEOUT_SECONDS = 60
GIT_REQUIRED = "git must be on PATH: every case runs on a real temporary git repository"
#: What `git config --get` prints for the two settings with which a fixture's git starts no automatic maintenance: a
#: `git commit` otherwise starts a detached `git maintenance run --auto`, whose `.git/objects/maintenance.lock` vanished
#: while `templates` copied the checkout (CI run 52786686214: `shutil.Error`, 107 errors at setup).
NO_AUTOMATIC_MAINTENANCE = {"maintenance.auto": "false", "gc.auto": "0"}
GIT_OPTIONS = (
    "-c",
    "user.name=t",
    "-c",
    "user.email=t@t",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "core.autocrlf=false",
    *(part for name, value in NO_AUTOMATIC_MAINTENANCE.items() for part in ("-c", f"{name}={value}")),
)
HOOKS_PATH_KEY = "core.hooksPath"
OUTPUT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
GIT_DIRNAME = ".git"
HEAD = "HEAD"
REF_PREFIX = "ref: "
TRUNK = "main"
TRUNK_REF = "refs/heads/main"
UPDATE_BRANCH = UPDATE_BRANCH_PREFIX + RELEASE_TAG
ISSUE_BRANCH = "issue-12-fix"
#: A reftable repository's `HEAD` (https://git-scm.com/docs/reftable, "Backward compatibility").
REFTABLE_STUB = b"ref: refs/heads/.invalid\n"
SYMBOLIC_REF_ARGS = ["symbolic-ref", "--quiet", "HEAD"]
STAND_IN_ERROR = "git could not run (raised by the test's stand-in)"

# --- the checkouts ----------------------------------------------------------------------------------------------------
TEMPLATE_PARENT = "framework-paths"
REFTABLE_PARENT = "framework-paths-reftable"
NO_HOOKS_DIR = "no-hooks"
README = "README.md"
README_BYTES = b"scratch\n"
HEAD_ON_MAIN = "on-main"
HEAD_DETACHED = "detached"
HEAD_ON_UPDATE = "on-update-branch"
NO_WORKTREE = "no-worktree"
PROJECT_DIR = "project"
MAIN_DIR = "main"
WORKTREES_DIR = Path(".claude") / "worktrees"
LINKED_NAME = "issue-12"


class WriteTool(NamedTuple):
    """One write tool of design D12 `TOOLS`: its host, the event its payload names, and the field holding its target."""

    name: str
    target_field: str
    host: lib.Host
    event: str
    other_input: Dict[str, object]


WRITE = WriteTool(
    name="Write",
    target_field=FIELD_FILE_PATH,
    host=lib.CLAUDE,
    event=CLAUDE_PRE_TOOL_USE,
    other_input={FIELD_CONTENT: WRITTEN_TEXT},
)
WRITE_TOOLS = (
    WRITE,
    WriteTool(
        name="Edit",
        target_field=FIELD_FILE_PATH,
        host=lib.CLAUDE,
        event=CLAUDE_PRE_TOOL_USE,
        other_input={FIELD_OLD_STRING: "installed", FIELD_NEW_STRING: "edited"},
    ),
    WriteTool(
        name="MultiEdit",
        target_field=FIELD_FILE_PATH,
        host=lib.CLAUDE,
        event=CLAUDE_PRE_TOOL_USE,
        other_input={FIELD_EDITS: [{FIELD_OLD_STRING: "installed", FIELD_NEW_STRING: "edited"}]},
    ),
    WriteTool(
        name="NotebookEdit",
        target_field=FIELD_NOTEBOOK_PATH,
        host=lib.CLAUDE,
        event=CLAUDE_PRE_TOOL_USE,
        other_input={FIELD_NEW_SOURCE: WRITTEN_TEXT},
    ),
    WriteTool(
        name="fs_write",
        target_field=FIELD_PATH,
        host=lib.KIRO,
        event=KIRO_PRE_TOOL_USE,
        other_input={FIELD_COMMAND: KIRO_CREATE, FIELD_FILE_TEXT: WRITTEN_TEXT},
    ),
    WriteTool(
        name="write",
        target_field=FIELD_PATH,
        host=lib.KIRO,
        event=KIRO_PRE_TOOL_USE,
        other_input={FIELD_COMMAND: KIRO_CREATE, FIELD_FILE_TEXT: WRITTEN_TEXT},
    ),
)


# ---------------------------------------------------------------------------------------------------------------------
# The lock files the cases write
# ---------------------------------------------------------------------------------------------------------------------


def render_json(value: object) -> bytes:
    """`value` as the engine writes its lock: sorted keys, two-space indent, LF, UTF-8."""
    return (json.dumps(obj=value, sort_keys=True, indent=JSON_INDENT) + "\n").encode(encoding=TEXT_ENCODING)


def lock_document(members: Mapping[str, object]) -> Dict[str, object]:
    """A #168 lock recording `RECORDED_FILES`, with `members` added or replacing its own."""
    document: Dict[str, object] = {
        FIELD_FORMAT: LOCK_FORMAT,
        FIELD_RELEASE_TAG: RELEASE_TAG,
        FIELD_GROUPS: list(GROUPS),
        FIELD_FILES: dict(RECORDED_FILES),
        FIELD_LEFT_TO_MERGE: [],
    }
    document.update(members)
    return document


def framework_lock(members: Mapping[str, object]) -> bytes:
    return render_json(value=lock_document(members=members))


MANAGED_CLASSES = {path: CLASS_MANAGED for path in RECORDED_FILES}
MANAGED_LOCK = framework_lock(members={FIELD_CLASSES: MANAGED_CLASSES})

#: Locks that record `MANAGED_PATH` as `managed` or with no class (AC-8.3): no `classes` member (a #168 lock), a
#: `classes` member without the path, and one that is not an object, which gives no class (design D12).
JUDGED_LOCKS: Tuple[Tuple[str, bytes], ...] = (
    ("managed", MANAGED_LOCK),
    ("no-classes-member", framework_lock(members={})),
    ("path-without-class", framework_lock(members={FIELD_CLASSES: {HOOKS_PATH: CLASS_MERGED}})),
    ("classes-not-an-object", framework_lock(members={FIELD_CLASSES: [MANAGED_PATH, CLASS_MANAGED]})),
)


# ---------------------------------------------------------------------------------------------------------------------
# The repositories
# ---------------------------------------------------------------------------------------------------------------------


class Repository:
    """git calls in one checkout. Each carries the fixed identity and an empty hooks directory, as
    `test_framework_update_line.Checkout` runs git: a machine-wide hook must not run against a fixture."""

    def __init__(self, root: Path, no_hooks: Path) -> None:
        self.root = root
        self.no_hooks = no_hooks

    def git(self, args: Sequence[str]) -> str:
        """A git call in this checkout; it must exit 0."""
        completed = subprocess.run(
            args=[GIT, "-C", str(self.root), *GIT_OPTIONS, "-c", f"{HOOKS_PATH_KEY}={self.no_hooks.as_posix()}", *args],
            capture_output=True,
            encoding=OUTPUT_ENCODING,
            errors=DECODE_ERRORS,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
        assert completed.returncode == 0, (
            f"git {' '.join(args)} exited {completed.returncode}: {completed.stdout}{completed.stderr}"
        )
        return completed.stdout


class Templates(NamedTuple):
    """The module's template checkouts, one per HEAD state, and the empty hooks directory every git call names."""

    heads: Dict[str, Path]
    no_hooks: Path


def head_text(root: Path) -> str:
    return (root / GIT_DIRNAME / HEAD).read_bytes().decode(encoding=TEXT_ENCODING)


@pytest.fixture(scope="module")
def templates(tmp_path_factory: pytest.TempPathFactory) -> Templates:
    """One commit on `main`, and copies of it checked out detached and on `UPDATE_BRANCH`; git asserted on PATH."""
    assert shutil.which(cmd=GIT) is not None, GIT_REQUIRED
    base = tmp_path_factory.mktemp(basename=TEMPLATE_PARENT)
    no_hooks = base / NO_HOOKS_DIR
    no_hooks.mkdir()
    on_main = base / HEAD_ON_MAIN
    on_main.mkdir()
    repository = Repository(root=on_main, no_hooks=no_hooks)
    repository.git(args=("init", "-q"))
    repository.git(args=("symbolic-ref", HEAD, TRUNK_REF))  # HEAD on `main` without `init -b`, which needs git 2.28
    (on_main / README).write_bytes(data=README_BYTES)
    repository.git(args=("add", README))
    repository.git(args=("commit", "-q", "-m", "template"))
    heads = {HEAD_ON_MAIN: on_main}
    for head, args in (
        (HEAD_DETACHED, ("checkout", "-q", "--detach")),
        (HEAD_ON_UPDATE, ("checkout", "-q", "-b", UPDATE_BRANCH)),
    ):
        copy = base / head
        shutil.copytree(src=str(on_main), dst=str(copy))
        Repository(root=copy, no_hooks=no_hooks).git(args=args)
        heads[head] = copy
    assert head_text(root=heads[HEAD_ON_MAIN]) == f"{REF_PREFIX}{TRUNK_REF}\n", "the template is on main"
    assert not head_text(root=heads[HEAD_DETACHED]).startswith(REF_PREFIX), "the detached copy's HEAD names a commit"
    assert head_text(root=heads[HEAD_ON_UPDATE]) == f"{REF_PREFIX}refs/heads/{UPDATE_BRANCH}\n", "on the update branch"
    return Templates(heads=heads, no_hooks=no_hooks)


def copy_checkout(templates: Templates, head: str, root: Path) -> Path:
    """A copy of the template checkout of `head` at `root`; -> root."""
    shutil.copytree(src=str(templates.heads[head]), dst=str(root))
    return root


def test_a_template_checkout_starts_no_automatic_maintenance(templates: Templates) -> None:
    """Every git call of a template checkout sees `maintenance.auto` false and `gc.auto` 0, so its `git commit` starts
    no detached maintenance whose lock file can vanish while `templates` or `copy_checkout` copies it."""
    for head, root in templates.heads.items():
        repository = Repository(root=root, no_hooks=templates.no_hooks)
        seen = {name: repository.git(args=("config", "--get", name)).strip() for name in NO_AUTOMATIC_MAINTENANCE}
        assert seen == NO_AUTOMATIC_MAINTENANCE, f"the {head} template's git sees {seen}"


def add_linked_worktree(templates: Templates, main: Path, branch: str) -> Path:
    """A linked worktree of `main` on the new branch `branch`, at `main/.claude/worktrees/issue-12`; -> its root."""
    linked = main / WORKTREES_DIR / LINKED_NAME
    Repository(root=main, no_hooks=templates.no_hooks).git(args=("worktree", "add", "-q", "-b", branch, str(linked)))
    assert (linked / GIT_DIRNAME).is_file(), "a linked worktree's .git is a gitdir file"
    return linked


def write_file(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def place(root: Path, lock: Optional[bytes], targets: Sequence[str]) -> None:
    """The lock JSON at `root/config/framework-lock.json` (none when `lock` is None) and each target file."""
    if lock is not None:
        write_file(path=root / LOCK_RELATIVE, data=lock)
    for target in targets:
        write_file(path=root / target, data=TARGET_BYTES)


# ---------------------------------------------------------------------------------------------------------------------
# The gate, loaded by path, and one call of it
# ---------------------------------------------------------------------------------------------------------------------


def load_gate(monkeypatch: pytest.MonkeyPatch, names: Sequence[str]) -> ModuleType:
    """The gate loaded by path from `HOOKS_DIR`, in `sys.modules` until the test ends; each of `names` asserted."""
    assert GATE_FILE.is_file(), MISSING_GATE
    spec = importlib.util.spec_from_file_location(name=GATE_MODULE, location=GATE_FILE)
    assert spec is not None and spec.loader is not None, f"cannot load {GATE_FILE}"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=GATE_MODULE, value=module)
    spec.loader.exec_module(module=module)
    missing = [name for name in names if not hasattr(module, name)]
    assert missing == [], f"{GATE_FILE.name} defines no {missing} (design D12)"
    return module


def decide(
    gate: ModuleType, tool: WriteTool, target: str, project_dir: Path, process_cwd: Optional[Path] = None
) -> lib.Decision:
    """The gate's decision on `tool` writing `target`: the tool's own input with `target` in its target field."""
    tool_input: Dict[str, object] = dict(tool.other_input)
    tool_input[tool.target_field] = target
    return decide_input(gate=gate, tool=tool, tool_input=tool_input, project_dir=project_dir, process_cwd=process_cwd)


def decide_input(
    gate: ModuleType, tool: WriteTool, tool_input: object, project_dir: Path, process_cwd: Optional[Path] = None
) -> lib.Decision:
    """The gate's decision on a `tool` call whose payload carries `tool_input` as given (any JSON value), with
    `project_dir` as the payload's cwd and so as `ctx.project_dir` (the environment is empty), and `process_cwd`
    (default `project_dir`) as the process cwd."""
    payload = {
        FIELD_HOOK_EVENT: tool.event,
        FIELD_CWD: str(project_dir),
        FIELD_TOOL_NAME: tool.name,
        FIELD_TOOL_INPUT: tool_input,
    }
    ctx = lib.Context(
        payload=lib.Payload.parse(text=json.dumps(obj=payload)),
        host=tool.host,
        environ={},
        hooks_dir=HOOKS_DIR,
        cwd=project_dir if process_cwd is None else process_cwd,
    )
    decision = gate.run(ctx=ctx)
    assert isinstance(decision, lib.Decision), f"run gave {decision!r}, not a hooklib.Decision"
    return decision


# ---------------------------------------------------------------------------------------------------------------------
# AC-8.3: a managed path, or one with no class, is refused off an update branch
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("head", (HEAD_ON_MAIN, HEAD_DETACHED))
@pytest.mark.parametrize("lock", [lock for _, lock in JUDGED_LOCKS], ids=[lock_id for lock_id, _ in JUDGED_LOCKS])
@pytest.mark.parametrize("tool", WRITE_TOOLS, ids=[tool.name for tool in WRITE_TOOLS])
def test_refuses_a_managed_path_off_an_update_branch(
    tool: WriteTool, lock: bytes, head: str, templates: Templates, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = load_gate(monkeypatch=monkeypatch, names=(NAME_RUN, NAME_TOOLS))
    assert tool.name in gate.TOOLS, f"{tool.name} is a write tool the gate judges (design D12 TOOLS)"
    project = copy_checkout(templates=templates, head=head, root=tmp_path / PROJECT_DIR)
    place(root=project, lock=lock, targets=(MANAGED_PATH,))
    decision = decide(gate=gate, tool=tool, target=str(project / MANAGED_PATH), project_dir=project)
    assert decision.exit_code == BLOCK, f"{tool.name} of {MANAGED_PATH} ({head}) not refused: {decision.stderr}"


# ---------------------------------------------------------------------------------------------------------------------
# AC-8.4: the message names the install path and both routes
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("install_path", (MANAGED_PATH, KIRO_PATH))
def test_message_names_the_path_and_both_routes(
    install_path: str, templates: Templates, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = load_gate(monkeypatch=monkeypatch, names=(NAME_RUN,))
    project = copy_checkout(templates=templates, head=HEAD_ON_MAIN, root=tmp_path / PROJECT_DIR)
    place(root=project, lock=MANAGED_LOCK, targets=(install_path,))
    decision = decide(gate=gate, tool=WRITE, target=str(project / install_path), project_dir=project)
    assert decision.exit_code == BLOCK, f"Write of {install_path} not refused: {decision.stderr}"
    fragments = (
        install_path,
        LOCK_RELATIVE,
        OWN_ROUTE.format(path=install_path),
        OWN_COMMAND.format(path=install_path),
        UPDATE_BRANCH_PREFIX,
        LOCK_MODULE,
        OVERLAY_ROUTE,
        APPLY_ROUTE,
    )
    missing = [fragment for fragment in fragments if fragment not in decision.stderr]
    assert missing == [], f"the message names none of {missing}:\n{decision.stderr}"


# ---------------------------------------------------------------------------------------------------------------------
# AC-8.5, UB-1, UB-2: every other call is allowed
# ---------------------------------------------------------------------------------------------------------------------


class AllowCase(NamedTuple):
    """One call the gate allows: the scratch's HEAD (a template key, or no worktree), its lock bytes (None: no lock),
    the install path written, and whether the git dir's `HEAD` is removed."""

    case_id: str
    head: str
    lock: Optional[bytes]
    target: str
    head_removed: bool


ALLOW_CASES = (
    AllowCase(case_id="no-worktree", head=NO_WORKTREE, lock=MANAGED_LOCK, target=MANAGED_PATH, head_removed=False),
    AllowCase(case_id="no-lock", head=HEAD_ON_MAIN, lock=None, target=MANAGED_PATH, head_removed=False),
    AllowCase(
        case_id="invalid-json",
        head=HEAD_ON_MAIN,
        lock=MANAGED_LOCK[: len(MANAGED_LOCK) // 2],
        target=MANAGED_PATH,
        head_removed=False,
    ),
    AllowCase(
        case_id="lock-not-utf-8",
        head=HEAD_ON_MAIN,
        lock=MANAGED_LOCK.decode(encoding=TEXT_ENCODING).encode(encoding=OTHER_ENCODING),
        target=MANAGED_PATH,
        head_removed=False,
    ),
    AllowCase(
        case_id="non-object-lock",
        head=HEAD_ON_MAIN,
        lock=render_json(value=[lock_document(members={FIELD_CLASSES: MANAGED_CLASSES})]),
        target=MANAGED_PATH,
        head_removed=False,
    ),
    AllowCase(
        case_id="files-not-an-object",
        head=HEAD_ON_MAIN,
        lock=framework_lock(members={FIELD_FILES: list(RECORDED_FILES), FIELD_CLASSES: MANAGED_CLASSES}),
        target=MANAGED_PATH,
        head_removed=False,
    ),
    AllowCase(
        case_id="unrecorded-path", head=HEAD_ON_MAIN, lock=MANAGED_LOCK, target=UNRECORDED_PATH, head_removed=False
    ),
    *(
        AllowCase(
            case_id=f"class-{other}",
            head=HEAD_ON_MAIN,
            lock=framework_lock(members={FIELD_CLASSES: {**MANAGED_CLASSES, MANAGED_PATH: other}}),
            target=MANAGED_PATH,
            head_removed=False,
        )
        for other in OTHER_CLASSES
    ),
    AllowCase(case_id="update-branch", head=HEAD_ON_UPDATE, lock=MANAGED_LOCK, target=MANAGED_PATH, head_removed=False),
    AllowCase(
        case_id="project-gate-file", head=HEAD_ON_MAIN, lock=MANAGED_LOCK, target=PROJECT_GATE_PATH, head_removed=False
    ),
    AllowCase(
        case_id="project-hooks-config",
        head=HEAD_ON_MAIN,
        lock=MANAGED_LOCK,
        target=PROJECT_HOOKS_CONFIG_PATH,
        head_removed=False,
    ),
    AllowCase(case_id="unreadable-head", head=HEAD_ON_MAIN, lock=MANAGED_LOCK, target=MANAGED_PATH, head_removed=True),
)


@pytest.mark.parametrize("case", ALLOW_CASES, ids=[case.case_id for case in ALLOW_CASES])
def test_allows_every_other_call(
    case: AllowCase, templates: Templates, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = load_gate(monkeypatch=monkeypatch, names=(NAME_RUN,))
    project = tmp_path / PROJECT_DIR
    if case.head == NO_WORKTREE:
        project.mkdir()
    else:
        copy_checkout(templates=templates, head=case.head, root=project)
    place(root=project, lock=case.lock, targets=(case.target,))
    if case.head_removed:
        (project / GIT_DIRNAME / HEAD).unlink()
    decision = decide(gate=gate, tool=WRITE, target=str(project / case.target), project_dir=project)
    assert decision.exit_code == ALLOW, f"{case.case_id}: Write of {case.target} refused: {decision.stderr}"


#: The shapes of a `tool_input` that names no target (design D12: the first non-empty string of its target fields).
NO_TARGET_FIELD_ABSENT = "target-field-absent"
NO_TARGET_FIELD_EMPTY = "target-field-empty"
NO_TARGET_FIELD_NOT_A_STRING = "target-field-not-a-string"
NO_TARGET_INPUT_A_LIST = "tool-input-a-list"
NO_TARGET_INPUT_NULL = "tool-input-null"
NO_TARGET_KINDS = (
    NO_TARGET_FIELD_ABSENT,
    NO_TARGET_FIELD_EMPTY,
    NO_TARGET_FIELD_NOT_A_STRING,
    NO_TARGET_INPUT_A_LIST,
    NO_TARGET_INPUT_NULL,
)


def no_target_input(kind: str, tool: WriteTool, target: str) -> object:
    """A `tool_input` of `tool` of the shape `kind`, which names no target. Where the shape can hold one, it holds
    `target` (the managed file): a list, or a list in the target field, so only the shape keeps the call from naming
    it."""
    if kind == NO_TARGET_INPUT_A_LIST:
        return [target]
    if kind == NO_TARGET_INPUT_NULL:
        return None
    tool_input: Dict[str, object] = dict(tool.other_input)
    if kind == NO_TARGET_FIELD_EMPTY:
        tool_input[tool.target_field] = ""
    elif kind == NO_TARGET_FIELD_NOT_A_STRING:
        tool_input[tool.target_field] = [target]
    else:
        assert kind == NO_TARGET_FIELD_ABSENT, f"no tool_input of the shape {kind}"
    return tool_input


@pytest.mark.parametrize("kind", NO_TARGET_KINDS)
@pytest.mark.parametrize("tool", WRITE_TOOLS, ids=[tool.name for tool in WRITE_TOOLS])
def test_allows_a_call_that_names_no_target(
    tool: WriteTool, kind: str, templates: Templates, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """verify-01 F-1, mutant G1 (AC-8.5): a write call whose `tool_input` names no target (its target field absent,
    empty or not a string, or a `tool_input` that is no object) is allowed, in a checkout on `main` whose lock records
    the managed file the call would otherwise name. G1 refuses every call that names no target."""
    gate = load_gate(monkeypatch=monkeypatch, names=(NAME_RUN,))
    project = copy_checkout(templates=templates, head=HEAD_ON_MAIN, root=tmp_path / PROJECT_DIR)
    place(root=project, lock=MANAGED_LOCK, targets=(MANAGED_PATH,))
    tool_input = no_target_input(kind=kind, tool=tool, target=str(project / MANAGED_PATH))
    decision = decide_input(gate=gate, tool=tool, tool_input=tool_input, project_dir=project)
    assert decision.exit_code == ALLOW, f"{tool.name} naming no target ({kind}) refused: {decision.stderr}"


#: `.git` files that name no git dir: hooklib reads a linked worktree's git dir only from its `gitdir: <path>` line.
GIT_FILES_WITHOUT_A_GITDIR: Tuple[Tuple[str, bytes], ...] = (
    ("empty-git-file", b""),
    ("git-file-without-a-gitdir-line", b"worktree: no gitdir line\n"),
)


@pytest.mark.parametrize(
    "dot_git",
    [dot_git for _, dot_git in GIT_FILES_WITHOUT_A_GITDIR],
    ids=[dot_git_id for dot_git_id, _ in GIT_FILES_WITHOUT_A_GITDIR],
)
def test_allows_a_worktree_whose_git_file_names_no_git_dir(
    dot_git: bytes, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """verify-01 F-1, mutant G2 (AC-8.5, fail open): the containing worktree's `.git` is a file that names no git
    dir, so its HEAD is one the gate cannot read and a write of a managed file is allowed. G2 reads that HEAD as a
    detached one and refuses the write."""
    gate = load_gate(monkeypatch=monkeypatch, names=(NAME_RUN,))
    project = tmp_path / PROJECT_DIR
    write_file(path=project / GIT_DIRNAME, data=dot_git)
    place(root=project, lock=MANAGED_LOCK, targets=(MANAGED_PATH,))
    assert lib._git_dir_noexec(project_dir=project) is None, f"hooklib reads a git dir from the .git file {dot_git!r}"
    decision = decide(gate=gate, tool=WRITE, target=str(project / MANAGED_PATH), project_dir=project)
    assert decision.exit_code == ALLOW, f".git file {dot_git!r}: Write of {MANAGED_PATH} refused: {decision.stderr}"


# ---------------------------------------------------------------------------------------------------------------------
# AC-8.2: the containing worktree decides, not ctx.project_dir
# ---------------------------------------------------------------------------------------------------------------------


class WorktreeCase(NamedTuple):
    """A main checkout on `main_head`'s branch and its linked worktree (inside it) on `linked_branch`, each with or
    without a lock recording `MANAGED_PATH` as managed; `ctx.project_dir` in one, the process cwd in the other, and
    the target in one of them, relative to `ctx.project_dir` when `relative`."""

    case_id: str
    main_head: str
    linked_branch: str
    main_locked: bool
    linked_locked: bool
    project_in_linked: bool
    target_in_linked: bool
    relative: bool
    expected: int


WORKTREE_CASES = (
    WorktreeCase(
        case_id="project-in-main-target-in-linked-refused",
        main_head=HEAD_ON_UPDATE,
        linked_branch=ISSUE_BRANCH,
        main_locked=False,
        linked_locked=True,
        project_in_linked=False,
        target_in_linked=True,
        relative=False,
        expected=BLOCK,
    ),
    WorktreeCase(
        case_id="project-in-linked-target-in-main-refused",
        main_head=HEAD_ON_MAIN,
        linked_branch=UPDATE_BRANCH,
        main_locked=True,
        linked_locked=False,
        project_in_linked=True,
        target_in_linked=False,
        relative=False,
        expected=BLOCK,
    ),
    WorktreeCase(
        case_id="project-in-main-target-in-linked-allowed",
        main_head=HEAD_ON_MAIN,
        linked_branch=UPDATE_BRANCH,
        main_locked=True,
        linked_locked=True,
        project_in_linked=False,
        target_in_linked=True,
        relative=False,
        expected=ALLOW,
    ),
    WorktreeCase(
        case_id="project-in-linked-target-in-main-allowed",
        main_head=HEAD_ON_UPDATE,
        linked_branch=ISSUE_BRANCH,
        main_locked=True,
        linked_locked=True,
        project_in_linked=True,
        target_in_linked=False,
        relative=False,
        expected=ALLOW,
    ),
    WorktreeCase(
        case_id="relative-target-joined-to-the-project-dir",
        main_head=HEAD_ON_UPDATE,
        linked_branch=ISSUE_BRANCH,
        main_locked=False,
        linked_locked=True,
        project_in_linked=True,
        target_in_linked=True,
        relative=True,
        expected=BLOCK,
    ),
)


@pytest.mark.parametrize("case", WORKTREE_CASES, ids=[case.case_id for case in WORKTREE_CASES])
def test_judges_by_the_containing_worktree(
    case: WorktreeCase, templates: Templates, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = load_gate(monkeypatch=monkeypatch, names=(NAME_RUN,))
    main = copy_checkout(templates=templates, head=case.main_head, root=tmp_path / MAIN_DIR)
    linked = add_linked_worktree(templates=templates, main=main, branch=case.linked_branch)
    place(root=main, lock=MANAGED_LOCK if case.main_locked else None, targets=(MANAGED_PATH,))
    place(root=linked, lock=MANAGED_LOCK if case.linked_locked else None, targets=(MANAGED_PATH,))
    project, other = (linked, main) if case.project_in_linked else (main, linked)
    target_root = linked if case.target_in_linked else main
    target = MANAGED_PATH if case.relative else str(target_root / MANAGED_PATH)
    decision = decide(gate=gate, tool=WRITE, target=target, project_dir=project, process_cwd=other)
    assert decision.exit_code == case.expected, f"{case.case_id}: exit {decision.exit_code}: {decision.stderr}"


# ---------------------------------------------------------------------------------------------------------------------
# AC-8.2, AC-8.3, AC-8.5: a reftable HEAD stub is asked of git, in the containing worktree
# ---------------------------------------------------------------------------------------------------------------------


class GitAnswer(NamedTuple):
    """What the `_git_bytes` stand-in answers: `(status, stdout)`, or a raised `GitCallError` when `raises`."""

    case_id: str
    status: int
    stdout: bytes
    raises: bool
    expected: int


REFTABLE_ANSWERS = (
    GitAnswer(case_id="status-0-names-main", status=0, stdout=b"refs/heads/main\n", raises=False, expected=BLOCK),
    GitAnswer(
        case_id="status-0-names-an-update-branch",
        status=0,
        stdout=b"refs/heads/framework-update-v1\n",
        raises=False,
        expected=ALLOW,
    ),
    GitAnswer(case_id="status-1-is-a-detached-head", status=1, stdout=b"", raises=False, expected=BLOCK),
    GitAnswer(case_id="status-128-is-unreadable", status=128, stdout=b"", raises=False, expected=ALLOW),
    GitAnswer(case_id="git-call-error-is-unreadable", status=0, stdout=b"", raises=True, expected=ALLOW),
)


class GitRecorder:
    """A stand-in for `hooklib._git_bytes` that records each call's args and cwd and gives the case's answer."""

    def __init__(self, answer: GitAnswer) -> None:
        self.answer = answer
        self.calls: List[Tuple[List[str], Path]] = []

    def __call__(
        self, args: List[str], cwd: Path, stdin: Optional[bytes] = None, timeout: float = lib.GIT_TIMEOUT_SECONDS
    ) -> Tuple[int, bytes]:
        self.calls.append((list(args), Path(cwd)))
        if self.answer.raises:
            raise lib.GitCallError(message=STAND_IN_ERROR, details={lib.GIT_ERROR_ARGV: " ".join(args)})
        return self.answer.status, self.answer.stdout


@pytest.fixture(scope="module")
def reftable_worktrees(templates: Templates, tmp_path_factory: pytest.TempPathFactory) -> Tuple[Path, Path]:
    """A main checkout on `UPDATE_BRANCH` with no lock, and its linked worktree whose `HEAD` is the reftable stub and
    whose lock records `MANAGED_PATH` as managed; -> (main, linked). The cases only read them."""
    main = copy_checkout(
        templates=templates, head=HEAD_ON_UPDATE, root=tmp_path_factory.mktemp(basename=REFTABLE_PARENT) / MAIN_DIR
    )
    linked = add_linked_worktree(templates=templates, main=main, branch=ISSUE_BRANCH)
    gitdir = Repository(root=linked, no_hooks=templates.no_hooks).git(args=("rev-parse", "--absolute-git-dir"))
    stub = Path(gitdir.strip()) / HEAD
    assert stub.is_file(), f"the linked worktree's HEAD {stub} exists"
    stub.write_bytes(data=REFTABLE_STUB)
    place(root=linked, lock=MANAGED_LOCK, targets=(MANAGED_PATH,))
    return main, linked


@pytest.mark.parametrize("answer", REFTABLE_ANSWERS, ids=[answer.case_id for answer in REFTABLE_ANSWERS])
def test_reftable_head_is_asked_of_git(
    answer: GitAnswer, reftable_worktrees: Tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = load_gate(monkeypatch=monkeypatch, names=(NAME_RUN,))
    main, linked = reftable_worktrees
    recorder = GitRecorder(answer=answer)
    monkeypatch.setattr(target=lib, name=NAME_GIT_BYTES, value=recorder)
    decision = decide(gate=gate, tool=WRITE, target=str(linked / MANAGED_PATH), project_dir=main)
    assert recorder.calls != [], "the gate did not ask git about the reftable HEAD stub"
    for args, cwd in recorder.calls:
        assert args == SYMBOLIC_REF_ARGS, f"git was asked {args}, not {SYMBOLIC_REF_ARGS}"
        assert cwd.resolve() == linked.resolve(), f"git was asked in {cwd}, not the containing worktree {linked}"
    assert decision.exit_code == answer.expected, f"{answer.case_id}: exit {decision.exit_code}: {decision.stderr}"


#: git's answer naming a branch that is not UTF-8 (`\xff` starts no UTF-8 sequence); even decoded with replacement
#: characters the name is no update branch, so only an unreadable HEAD allows the call.
NON_UTF8_ANSWER = GitAnswer(
    case_id="status-0-names-a-branch-not-in-utf-8",
    status=0,
    stdout=b"refs/heads/main-\xff\n",
    raises=False,
    expected=ALLOW,
)


def test_reftable_head_named_not_in_utf_8_is_unreadable(
    reftable_worktrees: Tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """verify-01 F-1, mutant G3 (AC-8.5, fail open): git's `symbolic-ref` exits 0 for the reftable HEAD stub but
    prints a name that is not UTF-8, a HEAD the gate cannot read, so a write of a managed file is allowed. G3 reads
    that HEAD as a detached one and refuses the write."""
    gate = load_gate(monkeypatch=monkeypatch, names=(NAME_RUN,))
    main, linked = reftable_worktrees
    with pytest.raises(expected_exception=UnicodeDecodeError):
        NON_UTF8_ANSWER.stdout.decode(encoding=TEXT_ENCODING)
    recorder = GitRecorder(answer=NON_UTF8_ANSWER)
    monkeypatch.setattr(target=lib, name=NAME_GIT_BYTES, value=recorder)
    decision = decide(gate=gate, tool=WRITE, target=str(linked / MANAGED_PATH), project_dir=main)
    asked = [args for args, _ in recorder.calls]
    assert asked == [SYMBOLIC_REF_ARGS], f"git was asked {asked}, not once {SYMBOLIC_REF_ARGS}"
    assert decision.exit_code == NON_UTF8_ANSWER.expected, f"exit {decision.exit_code}: {decision.stderr}"


# ---------------------------------------------------------------------------------------------------------------------
# AC-8.3 (Q-001): the decision point refuses
# ---------------------------------------------------------------------------------------------------------------------


def test_judged_decision_blocks(monkeypatch: pytest.MonkeyPatch) -> None:
    gate = load_gate(monkeypatch=monkeypatch, names=(NAME_JUDGED_DECISION,))
    parameters = inspect.signature(gate.judged_decision).parameters
    assert PARAMETER_MESSAGE in parameters, f"judged_decision takes no `{PARAMETER_MESSAGE}`: {list(parameters)}"
    decision = gate.judged_decision(message=JUDGED_MESSAGE)
    assert isinstance(decision, lib.Decision), f"judged_decision gave {decision!r}, not a hooklib.Decision"
    assert decision.exit_code == BLOCK, f"judged_decision exits {decision.exit_code}"
    assert JUDGED_MESSAGE in decision.stderr, f"the message is not the refusal's text: {decision.stderr!r}"
