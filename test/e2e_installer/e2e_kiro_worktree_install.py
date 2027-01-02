"""End-to-end check of the Kiro form of the worktree install (issue #196, ``tasks.md`` task 1.2; AC-1.1, AC-1.4,
AC-2.1 to AC-2.4, AC-2.6, AC-7.1, AC-7.2 and UB-2; design § Testing strategy "End to end" and § Resolution 1).

``test/e2e_installer/pytest.ini`` collects this module (``python_files = e2e_*.py``); the default collection never
does. At import it loads ``test/e2e_installer/e2e_kiro_no_commit.py`` by path, once per process, under a
``sys.modules`` key of this module's own, as that module's ``_load_by_path`` loads its own modules. Its ``build_world``
builds the target T: the mode record ``no-commit``, ``/.kiro`` and the ``scripts/`` entries excluded, the agents
verbatim, ``.kiro/hooks-bin/`` from ``src/hooks/``, the steering, the marker and ``scripts/install_mode.py``, and no
``.claude/``. That world's ``problems`` open this world's, and every row's failure names them. A ``FixtureGit`` of that
module over the same base then adds a bare ``origin`` beside T, pushes ``main`` and fetches, as
``e2e_worktree_install.py`` does, so ``origin/main`` exists. Every git call runs through that ``FixtureGit`` (``-C`` an
absolute directory inside the world, the identity options, an empty ``core.excludesFile``) and every other child
through its ``run_step`` (``run_bounded``: bounded, ``child_environment()``, which holds no ``GIT_`` variable and no
``KIRO_PROJECT_DIR``). No framework module is imported and no Kiro session runs: the check stops at the launcher.
Everything is local; no network, no forge, no credential, no person.

The world (``World``) is built once per module, lazily, by the first row that asks for it (``LazyWorld``). The sequence
(``KiroWorktreeSequence``), each part guarded so that a failed part is recorded as a problem and the later parts still
run; every judged child's exit status is recorded, never raised:

1. From T's root, PREPARE step 2's form: ``git worktree add .kiro/worktrees/issue-196 -b
   issue-196-kiro-worktree-install origin/main``.
2. T's hidden install is read: the bytes of every path ``written_paths`` names.
3. Resolution 1's launch, before the step: the ``command`` of the ``preToolUse`` entry whose ``matcher`` is
   ``execute_bash`` in T's installed ``.kiro/agents/issue-work-orchestrator.json``, split with ``shlex.split``, its
   first word ``python`` replaced by ``sys.executable``, no shell; the worktree's top its working directory; one JSON
   object on its standard input (``hook_event_name`` ``preToolUse``, ``cwd`` the worktree, ``session_id``, ``tool_name``
   ``execute_bash``, ``tool_input`` ``{"command": "git commit --no-verify -m x"}``).
4. T's ``scripts/install_mode.py get``, then ``scripts/install_mode.py worktree-install --client kiro --path
   .kiro/worktrees/issue-196``, both from T's root; directly after the step, before any other call, the bytes of every
   path it printed as ``placed``, read from the worktree, and whether ``<worktree>/.claude`` exists.
5. ``git -C <worktree> status --porcelain --untracked-files=all``.
6. The launch of step 3 again, after the step.
7. A plain ``git worktree remove .kiro/worktrees/issue-196`` from T's root, and whether the directory is left.
8. ``git worktree list --porcelain``.
9. T's hidden install is read again.

Rows:

* ``test_the_launcher_exits_0_before_the_step`` (KE1; UB-2).
* ``test_the_kiro_form_places_a_clean_install`` (KE2; AC-1.1, AC-1.4, AC-2.1, AC-2.2, AC-2.3, AC-2.4).
* ``test_the_worktree_dispatcher_blocks_a_bypass`` (KE3; AC-2.3).
* ``test_a_plain_remove_takes_the_install_and_leaves_the_main_one`` (KE4; AC-2.6).

Before task 1.3 ``worktree-install`` takes no ``--client``: step 4's step exits with argparse's usage status, 2, so KE2
and KE4 fail on their first assertion, the step's exit status, and KE3 on the launch's exit 0 where 2 is asserted (the
worktree holds no dispatcher); KE1 passes.

Run: ``python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`` (CI's ``installer-e2e`` job, on Ubuntu
and Windows). Needs git on PATH; no network.
"""

from __future__ import annotations

import importlib.util
import json
import shlex
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Dict, List, Optional, Protocol, Sequence, Tuple

import pytest

# --- The world's module, loaded by path -----------------------------------------------------------------------------
CHECKOUT = Path(__file__).resolve().parents[2]
KIRO_E2E_PATH = CHECKOUT / "test" / "e2e_installer" / "e2e_kiro_no_commit.py"
#: The `sys.modules` key of the Kiro no-commit end-to-end module, distinct from the name a collection gives it.
KIRO_E2E_MODULE = "kiro_no_commit_e2e_for_the_kiro_worktree_install_e2e"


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


kiro_e2e = _load_by_path(path=KIRO_E2E_PATH, name=KIRO_E2E_MODULE)

# --- The mode script's command line (install_mode.py USAGE; design C1) ----------------------------------------------
SCRIPTS_DIR_NAME = "scripts"
SCRIPT_NAME = "install_mode.py"
#: T's own copy, run from T's root as PREPARE step 2 runs it.
INSTALLED_SCRIPT = f"{SCRIPTS_DIR_NAME}/{SCRIPT_NAME}"
VERB_GET = "get"
VERB_WORKTREE_INSTALL = "worktree-install"
OPTION_CLIENT = "--client"
OPTION_PATH = "--path"
CLIENT_KIRO = "kiro"
MODE_NO_COMMIT = "no-commit"
#: AC-1.4: `placed <path>` per file, then `installed <worktree>` with forward slashes.
PLACED_PREFIX = "placed "
LINE_INSTALLED = "installed {worktree}"
EXIT_SUCCESS = 0
#: The dispatcher's exit for a refused preToolUse call (kiro.dev/docs/cli/2x-reference/: "Exit code 2: (preToolUse
#: only) Block tool execution").
EXIT_BLOCK = 2

# --- What the Kiro form carries (AC-1.1) ----------------------------------------------------------------------------
PATH_SEPARATOR = "/"
KIRO_DIR_NAME = ".kiro"
KIRO_HOOKS_ROOT = f"{KIRO_DIR_NAME}/hooks-bin"
KIRO_STEERING_ROOT = f"{KIRO_DIR_NAME}/steering"
KIRO_MARKER = f"{KIRO_DIR_NAME}/FRAMEWORK_COMMIT"
#: The directories whose hidden files the Kiro form carries: T's `scripts/` entries are all its hidden scripts.
CARRIED_ROOTS: Tuple[str, ...] = (KIRO_HOOKS_ROOT, SCRIPTS_DIR_NAME, KIRO_STEERING_ROOT)
CARRIED_FILES: Tuple[str, ...] = (KIRO_MARKER,)
CLAUDE_DIR_NAME = ".claude"

# --- The launch (design § Resolution 1) -----------------------------------------------------------------------------
DESCRIPTOR_RELATIVE = f"{KIRO_DIR_NAME}/agents/issue-work-orchestrator.json"
FIELD_HOOKS = "hooks"
FIELD_COMMAND = "command"
FIELD_MATCHER = "matcher"
EVENT_PRE_TOOL_USE = "preToolUse"
SHELL_TOOL = "execute_bash"
#: The first word of the descriptor's command, which `sys.executable` replaces.
INTERPRETER_WORD = "python"
FIELD_EVENT = "hook_event_name"
FIELD_CWD = "cwd"
FIELD_SESSION_ID = "session_id"
FIELD_TOOL_NAME = "tool_name"
FIELD_TOOL_INPUT = "tool_input"
FIELD_TOOL_COMMAND = "command"
SESSION_ID = "e2e19600-1111-2222-3333-444455556666"
BYPASS_COMMAND = "git commit --no-verify -m x"
#: The gate that refuses the bypass (`gate_tdd.HOOK`), named on the refusal's standard error.
TDD_GATE = "spec-tdd-gate"
TEXT_ENCODING = "utf-8"

# --- The remote, the worktree and git -------------------------------------------------------------------------------
WORLD_DIR_NAME = "kiro-worktree-install-e2e"
ORIGIN = "origin"
ORIGIN_DIR_NAME = "origin.git"
TRUNK = "main"
REMOTE_TRUNK = f"{ORIGIN}/{TRUNK}"
HEAD_FILE_NAME = "HEAD"
GIT_SUCCESS = 0
INIT_BARE: Tuple[str, ...] = ("init", "--quiet", "--bare", "-b", TRUNK)
ABSOLUTE_GIT_DIR: Tuple[str, ...] = ("rev-parse", "--absolute-git-dir")
REMOTE_ADD: Tuple[str, ...] = ("remote", "add", ORIGIN)
PUSH: Tuple[str, ...] = ("push", "--quiet", ORIGIN, TRUNK)
FETCH: Tuple[str, ...] = ("fetch", "--quiet", ORIGIN)
VERIFY: Tuple[str, ...] = ("rev-parse", "--verify", "--quiet")
ISSUE_NUMBER = 196
WORKTREE_RELATIVE = f"{KIRO_DIR_NAME}/worktrees/issue-{ISSUE_NUMBER}"
BRANCH = f"issue-{ISSUE_NUMBER}-kiro-worktree-install"
#: PREPARE step 2's `git worktree add`, run from T's root.
WORKTREE_ADD: Tuple[str, ...] = ("worktree", "add", WORKTREE_RELATIVE, "-b", BRANCH, REMOTE_TRUNK)
#: One line per untracked file, whatever the host's `status.showUntrackedFiles` (git-scm.com/docs/git-status).
STATUS_ALL: Tuple[str, ...] = ("status", "--porcelain", "--untracked-files=all")
#: AC-2.6: a plain removal, no `--force`.
WORKTREE_REMOVE: Tuple[str, ...] = ("worktree", "remove", WORKTREE_RELATIVE)
WORKTREE_LIST: Tuple[str, ...] = ("worktree", "list", "--porcelain")
WORKTREE_LINE_PREFIX = "worktree "
LINE_FEED = "\n"

# --- The steps the sequence records ---------------------------------------------------------------------------------
STEP_LAUNCH_BEFORE = "step 3: the preToolUse launch in the worktree before the step"
STEP_GET = f"step 4: {INSTALLED_SCRIPT} {VERB_GET}"
STEP_WORKTREE_INSTALL = (
    f"step 4: {INSTALLED_SCRIPT} {VERB_WORKTREE_INSTALL} "
    f"{OPTION_CLIENT} {CLIENT_KIRO} {OPTION_PATH} {WORKTREE_RELATIVE}"
)
STEP_STATUS = "step 5: git status --porcelain --untracked-files=all in the worktree"
STEP_LAUNCH_AFTER = "step 6: the preToolUse launch in the worktree after the step"
STEP_REMOVE = f"step 7: git worktree remove {WORKTREE_RELATIVE}"
STEP_LIST = "step 8: git worktree list --porcelain"


# --- What the loaded module gives -----------------------------------------------------------------------------------


class ChildOutcome(Protocol):
    """What `e2e_kiro_no_commit.Step` gives of one child: its exit status, both streams, its lines and its account."""

    @property
    def status(self) -> int: ...

    @property
    def output(self) -> str: ...

    @property
    def log(self) -> str: ...

    def lines(self) -> List[str]: ...

    def described(self) -> str: ...


class WorldGit(Protocol):
    """What `e2e_kiro_no_commit.FixtureGit` gives: one judged git call, one asserted git call, and the proof that a
    checkout is its own repository."""

    def attempt(self, *, cwd: Path, args: Sequence[str]) -> ChildOutcome: ...

    def git(self, *, cwd: Path, args: Sequence[str]) -> str: ...

    def assert_own_repository(self, *, checkout: Path) -> None: ...


# --- The world and the sequence -------------------------------------------------------------------------------------


@dataclass
class World:
    """The built world: its root, T's root, the paths T's hidden install holds, each recorded step, the reads of the
    sequence, and the assertions that stopped a part of it (the Kiro no-commit world's first)."""

    root: Path
    target: Path
    written: Tuple[str, ...]
    problems: List[str]
    steps: Dict[str, ChildOutcome] = field(default_factory=dict)
    worktree_top: Optional[Path] = None
    hidden_before: Optional[Dict[str, Optional[bytes]]] = None
    carried: Optional[Dict[str, Optional[bytes]]] = None
    claude_after_step: Optional[bool] = None
    left: Optional[bool] = None
    hidden_after: Optional[Dict[str, Optional[bytes]]] = None

    @property
    def worktree(self) -> Path:
        return self.target / WORKTREE_RELATIVE

    def worktree_paths(self) -> Tuple[Path, ...]:
        """The worktree as joined under T and as resolved right after its `git worktree add`."""
        return (self.worktree,) if self.worktree_top is None else (self.worktree, self.worktree_top)


def placed_paths(*, step: ChildOutcome) -> List[str]:
    """The path of every `placed <path>` line `step` printed, in its order."""
    return [line[len(PLACED_PREFIX) :] for line in step.lines() if line.startswith(PLACED_PREFIX)]


def launch_argv(*, descriptor: Path) -> List[str]:
    """Resolution 1's argv: the `command` of the one `preToolUse` entry of `descriptor` whose `matcher` is
    `execute_bash`, split with `shlex.split`, its first word `python` replaced by `sys.executable`."""
    assert descriptor.is_file(), f"{descriptor} is not a file, so no preToolUse command can be launched from it"
    document = json.loads(s=descriptor.read_text(encoding=TEXT_ENCODING))
    hooks = document.get(FIELD_HOOKS) if isinstance(document, dict) else None
    entries = hooks.get(EVENT_PRE_TOOL_USE) if isinstance(hooks, dict) else None
    commands = [
        entry.get(FIELD_COMMAND)
        for entry in (entries if isinstance(entries, list) else [])
        if isinstance(entry, dict) and entry.get(FIELD_MATCHER) == SHELL_TOOL
    ]
    assert len(commands) == 1 and isinstance(commands[0], str), (
        f"{descriptor} holds {commands} as the {EVENT_PRE_TOOL_USE} commands matching {SHELL_TOOL}, not one"
    )
    words = shlex.split(s=str(commands[0]))
    assert words[:1] == [INTERPRETER_WORD], f"{descriptor}'s command opens with {words[:1]}, not {INTERPRETER_WORD!r}"
    return [sys.executable, *words[1:]]


def bypass_payload(*, worktree: Path) -> str:
    """Resolution 1's standard input: an `execute_bash` call of `git commit --no-verify -m x` in `worktree`."""
    payload = {
        FIELD_EVENT: EVENT_PRE_TOOL_USE,
        FIELD_CWD: str(worktree),
        FIELD_SESSION_ID: SESSION_ID,
        FIELD_TOOL_NAME: SHELL_TOOL,
        FIELD_TOOL_INPUT: {FIELD_TOOL_COMMAND: BYPASS_COMMAND},
    }
    return json.dumps(obj=payload)


class KiroWorktreeSequence:
    """The design's sequence on T, recorded in the `World`. A failed part is recorded as a problem and the later
    parts still run; a judged child's exit status is recorded, never raised."""

    def __init__(self, *, world: World, git: WorldGit) -> None:
        self.world = world
        self.git = git

    def run_all(self) -> None:
        parts = (
            self.add_origin,
            self.add_worktree,
            self.read_hidden_before,
            self.launch_before,
            self.run_the_step,
            self.read_status,
            self.launch_after,
            self.remove,
            self.list_worktrees,
            self.read_hidden_after,
        )
        for part in parts:
            try:
                part()
            except AssertionError as error:
                self.world.problems.append(f"{part.__name__}: {error}")

    def hidden_now(self) -> Dict[str, Optional[bytes]]:
        """The bytes each path of T's hidden install holds now (None for a path that is no file)."""
        return {relative: kiro_e2e.read_optional(path=self.world.target / relative) for relative in self.world.written}

    def launch(self, *, key: str) -> None:
        """Resolution 1's launch from the worktree's top, recorded under `key`."""
        worktree = self.world.worktree
        assert worktree.is_dir(), f"{worktree} is not a directory, so {key} cannot run there"
        argv = launch_argv(descriptor=self.world.target / DESCRIPTOR_RELATIVE)
        self.world.steps[key] = kiro_e2e.run_step(argv=argv, cwd=worktree, stdin_text=bypass_payload(worktree=worktree))

    def add_origin(self) -> None:
        """The bare `origin` beside T, `main` pushed to it and fetched, so `origin/main` exists."""
        root = self.world.root
        target = self.world.target
        origin = root / ORIGIN_DIR_NAME
        self.git.git(cwd=root, args=(*INIT_BARE, origin.as_posix()))
        assert (origin / HEAD_FILE_NAME).is_file(), f"{origin} holds no {HEAD_FILE_NAME}: it is no bare repository"
        named = Path(self.git.git(cwd=origin, args=ABSOLUTE_GIT_DIR).strip())
        assert named.samefile(other_path=origin), f"{origin} is not its own git directory; git names {named}"
        self.git.git(cwd=target, args=(*REMOTE_ADD, origin.as_posix()))
        self.git.git(cwd=target, args=PUSH)
        self.git.git(cwd=target, args=FETCH)
        self.git.git(cwd=target, args=(*VERIFY, REMOTE_TRUNK))

    def add_worktree(self) -> None:
        """Step 1: PREPARE step 2's `git worktree add` from T's root; the worktree proved its own top."""
        worktree = self.world.worktree
        self.git.git(cwd=self.world.target, args=WORKTREE_ADD)
        self.git.assert_own_repository(checkout=worktree)
        self.world.worktree_top = worktree.resolve()

    def read_hidden_before(self) -> None:
        """Step 2: T's hidden install before the step."""
        self.world.hidden_before = self.hidden_now()

    def launch_before(self) -> None:
        """Step 3."""
        self.launch(key=STEP_LAUNCH_BEFORE)

    def run_the_step(self) -> None:
        """Step 4: `get` and the step from T's root; directly after the step, the bytes of every path it printed as
        placed, read from the worktree, and whether `<worktree>/.claude` exists."""
        world = self.world
        target = world.target
        assert (target / INSTALLED_SCRIPT).is_file(), f"{target / INSTALLED_SCRIPT} is not a file, so step 4 cannot run"
        world.steps[STEP_GET] = kiro_e2e.run_step(argv=(sys.executable, INSTALLED_SCRIPT, VERB_GET), cwd=target)
        arguments = (VERB_WORKTREE_INSTALL, OPTION_CLIENT, CLIENT_KIRO, OPTION_PATH, WORKTREE_RELATIVE)
        step = kiro_e2e.run_step(argv=(sys.executable, INSTALLED_SCRIPT, *arguments), cwd=target)
        world.steps[STEP_WORKTREE_INSTALL] = step
        worktree = world.worktree
        world.carried = {
            relative: kiro_e2e.read_optional(path=worktree / relative) for relative in placed_paths(step=step)
        }
        world.claude_after_step = (worktree / CLAUDE_DIR_NAME).exists()

    def read_status(self) -> None:
        """Step 5: the worktree's full status."""
        worktree = self.world.worktree
        assert worktree.is_dir(), f"{worktree} is not a directory, so {STEP_STATUS} cannot run there"
        self.world.steps[STEP_STATUS] = self.git.attempt(cwd=worktree, args=STATUS_ALL)

    def launch_after(self) -> None:
        """Step 6."""
        self.launch(key=STEP_LAUNCH_AFTER)

    def remove(self) -> None:
        """Step 7: the plain removal from T's root, and whether anything is left at the worktree's path."""
        world = self.world
        world.steps[STEP_REMOVE] = self.git.attempt(cwd=world.target, args=WORKTREE_REMOVE)
        world.left = world.worktree.exists() or world.worktree.is_symlink()

    def list_worktrees(self) -> None:
        """Step 8."""
        self.world.steps[STEP_LIST] = self.git.attempt(cwd=self.world.target, args=WORKTREE_LIST)

    def read_hidden_after(self) -> None:
        """Step 9: T's hidden install after the removal."""
        self.world.hidden_after = self.hidden_now()


def build_world(*, root: Path) -> World:
    """The Kiro no-commit world under `root`, then a `FixtureGit` of that module over the same base and the
    sequence."""
    base = kiro_e2e.build_world(root=root)
    world = World(
        root=base.root,
        target=base.target.root,
        written=tuple(kiro_e2e.written_paths(world=base)),
        problems=list(base.problems),
    )
    KiroWorktreeSequence(world=world, git=kiro_e2e.FixtureGit(base=base.root)).run_all()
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
    """The module's world, built on first use inside a test body (as `e2e_kiro_no_commit.py`'s)."""
    return LazyWorld(factory=tmp_path_factory)


# --- The judges -----------------------------------------------------------------------------------------------------


def report(*, failures: Sequence[str]) -> str:
    return LINE_FEED.join(failures)


def stopped(*, world: World) -> str:
    return f"; the sequence stopped: {'; '.join(world.problems)}" if world.problems else ""


def assert_the_step_exited_0(*, world: World) -> None:
    """The first assertion of KE2 and KE4: step 4's `worktree-install --client kiro` ran and exited 0."""
    step = world.steps.get(STEP_WORKTREE_INSTALL)
    assert step is not None, f"{STEP_WORKTREE_INSTALL} is not recorded{stopped(world=world)}"
    assert step.status == EXIT_SUCCESS, (
        f"{STEP_WORKTREE_INSTALL} exits {step.status}, not {EXIT_SUCCESS}: {step.described()}{stopped(world=world)}"
    )


def exit_failures(*, world: World, key: str, expected: int) -> List[str]:
    """The step `key` was recorded and exited `expected`."""
    step = world.steps.get(key)
    if step is None:
        return [f"{key} is not recorded{stopped(world=world)}"]
    return [] if step.status == expected else [f"{key} exits {step.status}, not {expected}: {step.described()}"]


def step_note(*, world: World) -> str:
    """The exit status of step 4's step, for a row that does not assert it."""
    step = world.steps.get(STEP_WORKTREE_INSTALL)
    return f"; {STEP_WORKTREE_INSTALL} exited {step.status if step is not None else 'unrecorded'}"


# --- KE1, UB-2: the launcher is inert before the step ---------------------------------------------------------------


def test_the_launcher_exits_0_before_the_step(world: LazyWorld) -> None:
    """KE1 (UB-2): Resolution 1's launch from the worktree's top before the step, where the worktree holds no
    `.kiro/hooks-bin/kiro_hooks.py` and the main checkout holds one, exits 0 with no standard output or error."""
    built = world.result()
    failures = exit_failures(world=built, key=STEP_LAUNCH_BEFORE, expected=EXIT_SUCCESS)
    step = built.steps.get(STEP_LAUNCH_BEFORE)
    if step is not None and (step.output or step.log):
        failures.append(f"{STEP_LAUNCH_BEFORE} prints something: {step.described()}")
    assert failures == [], report(failures=failures)


# --- KE2, AC-1.1, AC-1.4, AC-2.1 to AC-2.4: the Kiro form places a clean install ------------------------------------


def is_carried(*, relative: str) -> bool:
    """Whether the path `relative` lies under a root the Kiro form carries, or is a file it carries (AC-1.1)."""
    return relative in CARRIED_FILES or any(relative.startswith(f"{root}{PATH_SEPARATOR}") for root in CARRIED_ROOTS)


def get_failures(*, world: World) -> List[str]:
    """`get` exited 0 and printed `no-commit` alone (AC-2.2)."""
    failures = exit_failures(world=world, key=STEP_GET, expected=EXIT_SUCCESS)
    step = world.steps.get(STEP_GET)
    if step is not None and step.lines() != [MODE_NO_COMMIT]:
        failures.append(f"{STEP_GET} prints {step.lines()}, not [{MODE_NO_COMMIT!r}]: {step.described()}")
    return failures


def printed_failures(*, world: World, step: ChildOutcome) -> List[str]:
    """AC-1.4: every line but the last is a `placed <path>` line, and the last is `installed <worktree>`, the worktree
    resolved, with forward slashes."""
    lines = step.lines()
    top = world.worktree_top or world.worktree
    installed = LINE_INSTALLED.format(worktree=top.as_posix())
    failures: List[str] = []
    if lines[-1:] != [installed]:
        failures.append(f"the step's last line is {lines[-1:]}, not [{installed!r}]: {step.described()}")
    others = [line for line in lines[:-1] if not line.startswith(PLACED_PREFIX)]
    if others:
        failures.append(f"the step prints {others} before its last line, not only `{PLACED_PREFIX}<path>` lines")
    return failures


def placed_failures(*, world: World, step: ChildOutcome) -> List[str]:
    """AC-1.1, AC-2.4: the placed paths are exactly T's hidden paths under the carried roots and the marker, each
    read from the worktree right after the step with the bytes T held before it."""
    expected = sorted(relative for relative in world.written if is_carried(relative=relative))
    placed = placed_paths(step=step)
    failures: List[str] = []
    if not expected:
        failures.append(f"T holds no hidden file under {list(CARRIED_ROOTS)} or {list(CARRIED_FILES)}")
    if sorted(placed) != expected:
        extra = sorted(set(placed) - set(expected))
        missing = sorted(set(expected) - set(placed))
        failures.append(
            f"the step places {len(placed)} paths, not T's {len(expected)}: extra {extra}, missing {missing}"
        )
    carried = world.carried or {}
    before = world.hidden_before or {}
    differing = [
        relative for relative in placed if carried.get(relative) is None or carried[relative] != before.get(relative)
    ]
    if differing:
        failures.append(
            f"right after the step the worktree does not hold T's bytes at {differing}{stopped(world=world)}"
        )
    return failures


def clean_failures(*, world: World) -> List[str]:
    """No `<worktree>/.claude` right after the step, and the worktree's status printed nothing (AC-2.3)."""
    failures: List[str] = []
    if world.claude_after_step is None:
        failures.append(f"whether {world.worktree / CLAUDE_DIR_NAME} exists is not recorded{stopped(world=world)}")
    elif world.claude_after_step:
        failures.append(f"{world.worktree / CLAUDE_DIR_NAME} exists after the Kiro form")
    failures.extend(exit_failures(world=world, key=STEP_STATUS, expected=GIT_SUCCESS))
    status = world.steps.get(STEP_STATUS)
    if status is not None and status.output:
        failures.append(f"{STEP_STATUS} prints {status.lines()}, not nothing: {status.described()}")
    return failures


def test_the_kiro_form_places_a_clean_install(world: LazyWorld) -> None:
    """KE2 (AC-1.1, AC-1.4, AC-2.1 to AC-2.4): the step exits 0; `get` prints `no-commit`; its `placed` paths are
    exactly T's written paths under `.kiro/hooks-bin/`, `scripts/`, `.kiro/steering/` and `.kiro/FRAMEWORK_COMMIT`, each
    with T's bytes; the last line is `installed <worktree>`; no `.claude/` in the worktree; the status prints
    nothing."""
    built = world.result()
    assert_the_step_exited_0(world=built)
    step = built.steps[STEP_WORKTREE_INSTALL]
    failures = get_failures(world=built)
    failures.extend(printed_failures(world=built, step=step))
    failures.extend(placed_failures(world=built, step=step))
    failures.extend(clean_failures(world=built))
    assert failures == [], report(failures=failures)


# --- KE3, AC-2.3: the worktree's own dispatcher blocks a bypass -----------------------------------------------------


def test_the_worktree_dispatcher_blocks_a_bypass(world: LazyWorld) -> None:
    """KE3 (AC-2.3): Resolution 1's launch after the step exits 2, and its standard error names `spec-tdd-gate`; the
    main checkout held a dispatcher both times, so the block shows the worktree's own copy ran."""
    built = world.result()
    step = built.steps.get(STEP_LAUNCH_AFTER)
    assert step is not None, f"{STEP_LAUNCH_AFTER} is not recorded{stopped(world=built)}"
    assert step.status == EXIT_BLOCK, (
        f"{STEP_LAUNCH_AFTER} exits {step.status}, not {EXIT_BLOCK}: {step.described()}{step_note(world=built)}"
        f"{stopped(world=built)}"
    )
    assert TDD_GATE in step.log, f"{STEP_LAUNCH_AFTER}'s standard error names no {TDD_GATE!r}: {step.described()}"


# --- KE4, AC-2.6: a plain removal takes the carried install and leaves the main one ---------------------------------


def held_failures(*, world: World, step: ChildOutcome) -> List[str]:
    """Right after the step, before the removal, the worktree held every path the step printed as placed."""
    placed = placed_paths(step=step)
    if not placed:
        return [f"the step printed no `{PLACED_PREFIX}<path>` line: {step.described()}"]
    carried = world.carried or {}
    absent = [relative for relative in placed if carried.get(relative) is None]
    return [f"right after the step the worktree did not hold {absent}{stopped(world=world)}"] if absent else []


def removal_failures(*, world: World) -> List[str]:
    """The plain `git worktree remove` exited 0 and nothing is left at the worktree's path."""
    failures = exit_failures(world=world, key=STEP_REMOVE, expected=GIT_SUCCESS)
    status = world.steps.get(STEP_STATUS)
    if failures and status is not None:
        failures.append(f"{STEP_STATUS}: {status.described()}")
    if world.left is None or world.left:
        failures.append(f"{world.worktree} is left after the removal (recorded: {world.left}){stopped(world=world)}")
    return failures


def listed_worktrees(*, listing: str) -> List[Path]:
    """The path of every `worktree <path>` line of `git worktree list --porcelain` (git-scm.com/docs/git-worktree)."""
    return [
        Path(line[len(WORKTREE_LINE_PREFIX) :])
        for line in listing.splitlines()
        if line.startswith(WORKTREE_LINE_PREFIX)
    ]


def listing_failures(*, world: World) -> List[str]:
    """The listing after the removal names the main checkout T and does not name the worktree."""
    failures = exit_failures(world=world, key=STEP_LIST, expected=GIT_SUCCESS)
    step = world.steps.get(STEP_LIST)
    if failures or step is None:
        return failures
    listed = listed_worktrees(listing=step.output)
    if world.target not in listed:
        failures.append(f"{STEP_LIST} names no main checkout {world.target}: {step.output!r}")
    if any(path in world.worktree_paths() for path in listed):
        failures.append(f"{STEP_LIST} still names {world.worktree}: {step.output!r}")
    return failures


def main_install_failures(*, world: World) -> List[str]:
    """Every path of T's hidden install was a file before the step and holds its bytes from before the step after
    the removal."""
    before = world.hidden_before
    after = world.hidden_after
    if before is None or after is None:
        return [f"T's hidden install before the step and after the removal is not recorded{stopped(world=world)}"]
    failures: List[str] = []
    absent = sorted(relative for relative, data in before.items() if data is None)
    if not before or absent:
        failures.append(f"T's hidden install before the step is not whole: {len(before)} paths, {absent} absent")
    changed = sorted(relative for relative in before if after.get(relative) != before[relative])
    if changed:
        failures.append(f"after the removal T's hidden files {changed} do not hold their bytes from before the step")
    return failures


def test_a_plain_remove_takes_the_install_and_leaves_the_main_one(world: LazyWorld) -> None:
    """KE4 (AC-2.6): the step exited 0 and the worktree held every placed path before the removal; the plain removal
    exits 0; the worktree's directory is gone; the listing does not name it; every path of T's hidden install holds
    its bytes from before the step."""
    built = world.result()
    assert_the_step_exited_0(world=built)
    failures = held_failures(world=built, step=built.steps[STEP_WORKTREE_INSTALL])
    failures.extend(removal_failures(world=built))
    failures.extend(listing_failures(world=built))
    failures.extend(main_install_failures(world=built))
    assert failures == [], report(failures=failures)
