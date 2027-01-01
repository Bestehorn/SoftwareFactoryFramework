"""End-to-end check of the hook command and of the guarded config write (issue #229, ``tasks.md`` tasks 3.4 and F.1;
AC-5.1 and AC-5.2, with AC-2.1 and UB-2; design § Testing Strategy "The end-to-end module").

``test/e2e_installer/pytest.ini`` collects this module beside ``e2e_git_hooks.py``; the default collection never does.
At import it loads two modules by path, each under a ``sys.modules`` key of this module's own:
``test/e2e_installer/e2e_git_hooks.py`` (its isolation, ``WorldGit``, ``build_framework``, ``run_child``,
``stage_of``, the fixture files and the release) and ``test/git_hook_stubs.py`` (``python3_only_path``,
``recording_venv``, ``copy_tools``, ``recorded_calls``). It imports no framework module: the installer and the driver
run as ``sys.executable`` children, and the setup step's ``RECORD_KEY`` and ``BACKUP_PREFIX`` are read from its source
with ``ast``.

The world (``World``) is built once per module, lazily, by the first test that asks for it (``LazyWorld``), in a
directory of pytest's ``tmp_path_factory``: ``e2e_git_hooks.py``'s isolation (its foreign global ``core.hooksPath``,
whose hooks leave a marker where git runs them), its framework release ``v2000.01.01`` and a bare ``remote.git``; a
recording venv under ``recorders/``; and ``git_hook_stubs.python3_only_path``'s ``PATH``, built under
``python3-only/``, on which ``python`` is no working candidate and ``python3`` is the one working candidate. That
``PATH`` is given only in each child's mapping (``Isolation.environment(extra=...)``), never to this process.

The sequence (``CommandSequence``), in one clone:

1. AC-5.1. ``git clone`` of the empty remote; ``e2e_git_hooks.CLONE_A_FILES``; the recording ``pre-commit`` and
   ``python`` in the clone's ``venv/``. Then, each on that ``PATH``: ``python <checkout>/src/payload/scripts/
   framework_install.py install --release v2000.01.01 --source <url>``; ``git config --local --get
   framework.gitHookCommand``; and, after ``git add --all``, the judged ``git commit -m <message>`` and the judged
   ``git push origin main``, each a literal argument list with no ``-c`` option and no ``--no-verify``, with the calls
   ``calls.log`` gained while each ran. Then the clone's ``HEAD`` and the remote's ``main``.
2. AC-5.2. ``.git/config``'s bytes, then, on that ``PATH`` and from the clone's top, ``sys.executable -I -c
   DRIVER_SOURCE <clone>/scripts/setup_hooks.py``. The driver loads the installed setup step by path and puts a
   ``LocalGit`` subclass in its place, as ``src/payload/test/test_setup_hooks.py`` ``PushDefaultRunners`` does: right
   after the ``git config --local core.hooksPath .githooks`` write exits 0, the subclass truncates ``.git/config`` to
   half. The driver configures logging as the setup step's ``__main__`` does and exits with ``main(argv=[])``. Then
   ``.git/config``'s bytes again.

Every fixture git call carries ``UpdateProject.identity``'s options (hooks off) and an empty ``core.excludesFile``. A
failed fixture call stops that part of the sequence and is recorded as its problem. Every other step is recorded with
its exit status and both streams, never asserted there: each row asserts the exit status of every step it judges and
reports what it saw, as ``e2e_git_hooks.py`` ``Step.described`` does.

Rows:

* ``test_install_records_the_one_working_command_and_the_hooks_run_under_it`` (AC-5.1, AC-2.1, UB-2).
* ``test_a_damaging_write_leaves_the_config_file_as_it_was`` (AC-5.2).

Run: ``python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`` (CI's ``installer-e2e`` job, on
``ubuntu-latest`` and ``windows-latest``). Needs git on PATH; no network: the source and the remote are local paths,
and pip installs the recording tool with ``--no-index``.
"""

from __future__ import annotations

import importlib.util
import shutil
import string
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Optional, Sequence, Tuple

import pytest

# --- The modules this one builds on, loaded by path -----------------------------------------------------------------
CHECKOUT = Path(__file__).resolve().parents[2]
HOOKS_E2E_PATH = CHECKOUT / "test" / "e2e_installer" / "e2e_git_hooks.py"
#: The `sys.modules` key of the git hooks' end-to-end module, distinct from the name its collection gives it.
HOOKS_E2E_MODULE = "git_hooks_e2e_for_the_hook_command_e2e"
STUBS_PATH = CHECKOUT / "test" / "git_hook_stubs.py"
STUBS_MODULE = "git_hook_stubs_for_the_hook_command_e2e"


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


hooks_e2e = _load_by_path(path=HOOKS_E2E_PATH, name=HOOKS_E2E_MODULE)
stubs = _load_by_path(path=STUBS_PATH, name=STUBS_MODULE)

# --- The setup step (design C2 and C3; § Data "The record" and "The copy") ------------------------------------------
SETUP_SOURCE = CHECKOUT / "src" / "payload" / "scripts" / "setup_hooks.py"
RECORD_KEY_NAME = "RECORD_KEY"
BACKUP_PREFIX_NAME = "BACKUP_PREFIX"
#: Where the install puts the setup step the driver runs (`layout.json`), relative to the clone's top.
INSTALLED_SETUP = Path("scripts") / "setup_hooks.py"
#: The write the driver damages, and the step its failure names (`setup_hooks.step_name`).
GIT_PROGRAM = "git"
DAMAGED_WRITE: Tuple[str, ...] = ("config", "--local", "core.hooksPath", ".githooks")
DAMAGED_STEP = " ".join((GIT_PROGRAM, *DAMAGED_WRITE))
#: `MESSAGE_RESTORED` (design § Error handling): `<write> failed: <damage>; restored <config> from <copy>`.
WORD_RESTORED = "restored"
COPY_MARK = " from "

# --- The world ------------------------------------------------------------------------------------------------------
WORLD_DIR_NAME = "hook-command-e2e"
REMOTE_NAME = "remote.git"
RECORDERS_NAME = "recorders"
RECORDER_NAME = "clone"
CLONE_NAME = "clone"
ONE_CANDIDATE_DIR_NAME = "python3-only"
GIT_DIR_NAME = ".git"
CONFIG_FILE_NAME = "config"
PATH_VARIABLE = "PATH"
LINE_ENDS = "\r\n"
LINE_FEED = "\n"
EXIT_SUCCESS = 0
#: The command line's exit status for a failure (setup_hooks.py EXIT CODES).
EXIT_FAILURE = 1
#: The one working candidate of the PATH with one working candidate, the command the setup step records.
WORKING_COMMAND = stubs.PROGRAM_PYTHON3

# --- Git (the fixture's calls through `e2e_git_hooks.WorldGit`; the judged commands plain) --------------------------
INIT_BARE: Tuple[str, ...] = ("init", "--quiet", "--bare", "-b", hooks_e2e.TRUNK)
CLONE: Tuple[str, ...] = ("clone", "--quiet")
ADD_ALL: Tuple[str, ...] = ("add", "--all")
REV_PARSE_VERIFY: Tuple[str, ...] = ("rev-parse", "--verify", "--quiet")
#: The hooks' own read of the record (design § The header), followed by the key.
READ_LOCAL: Tuple[str, ...] = ("config", "--local", "--get")
HEAD = "HEAD"
REMOTE_MAIN_REF = f"refs/heads/{hooks_e2e.TRUNK}"
COMMIT_MESSAGE = "Install the framework release on the PATH with one working candidate"
#: The judged commit before its message, and the judged push: literals, no `-c` option and no `--no-verify`.
JUDGED_COMMIT: Tuple[str, ...] = ("commit", "-m")
JUDGED_PUSH: Tuple[str, ...] = ("push", hooks_e2e.ORIGIN, hooks_e2e.TRUNK)

# --- The driver of AC-5.2 (design § Testing Strategy "The end-to-end module") ---------------------------------------
ISOLATED_FLAG = "-I"
CODE_FLAG = "-c"
DRIVER_MODULE = "setup_hooks_under_the_damaging_driver"
#: The driver, with no double quote in it, so a Windows command line carries it unescaped.
DRIVER_TEMPLATE = """\
# The driver of test/e2e_installer/e2e_hook_command.py (issue #229, AC-5.2). It loads the setup step its first argument
# names by path and puts a LocalGit subclass in its place, as test_setup_hooks.py PushDefaultRunners does: right after
# the damaged write exits 0, the subclass truncates the config file to half. It configures logging as the setup step's
# __main__ does and exits with main(argv=[]), from the work tree's top, its working directory.
import importlib.util
import logging
import sys
from pathlib import Path

MODULE_NAME = $module_name
DAMAGED_WRITE = $damaged_write
CONFIG = Path.cwd() / $git_dir_name / $config_name
GIT_SUCCESS = $git_success
SPEC = importlib.util.spec_from_file_location(name=MODULE_NAME, location=sys.argv[1])
SETUP = importlib.util.module_from_spec(spec=SPEC)
sys.modules[MODULE_NAME] = SETUP
SPEC.loader.exec_module(module=SETUP)


class TruncatingGit(SETUP.LocalGit):
    def run(self, *, step, arguments):
        answer = super().run(step=step, arguments=arguments)
        if tuple(arguments) == DAMAGED_WRITE and answer.returncode == GIT_SUCCESS:
            data = CONFIG.read_bytes()
            CONFIG.write_bytes(data=data[: len(data) // 2])
        return answer


SETUP.LocalGit = TruncatingGit
logging.basicConfig(level=logging.INFO, format='%(message)s')
sys.exit(SETUP.main(argv=[]))
"""
DRIVER_SOURCE = string.Template(template=DRIVER_TEMPLATE).substitute(
    module_name=repr(DRIVER_MODULE),
    damaged_write=repr(DAMAGED_WRITE),
    git_dir_name=repr(GIT_DIR_NAME),
    config_name=repr(CONFIG_FILE_NAME),
    git_success=repr(EXIT_SUCCESS),
)

# --- The steps the sequence records and the parts it runs -----------------------------------------------------------
STEP_INSTALL = f"framework_install.py {hooks_e2e.VERB_INSTALL} {hooks_e2e.OPTION_RELEASE} {hooks_e2e.TAG}"
STEP_RECORD_READ = "git config --local --get framework.gitHookCommand right after the install"
STEP_COMMIT = "git commit -m"
STEP_PUSH = "git push origin main"
STEP_DAMAGED_SETUP = f"setup_hooks.py under the driver that truncates .git/config after {DAMAGED_STEP}"
#: Each judged command and the one stage the tracked hooks run for it (UB-2).
JUDGED_STAGES: Tuple[Tuple[str, str], ...] = (
    (STEP_COMMIT, hooks_e2e.STAGE_PRE_COMMIT),
    (STEP_PUSH, hooks_e2e.STAGE_PRE_PUSH),
)
PART_INSTALL = "AC-5.1"
PART_DAMAGE = "AC-5.2"


# --- The world and the sequence -------------------------------------------------------------------------------------


@dataclass
class Record:
    """What the sequence saw: each recorded step by its key, the calls `calls.log` gained during each judged command,
    the clone's `HEAD` and the remote's `main` after the push, `.git/config`'s bytes right before and right after the
    driver, the names of the copies beside it right before the driver, and each part's problem, if one stopped it."""

    steps: Dict[str, Any] = field(default_factory=dict)
    gained: Dict[str, Tuple[Any, ...]] = field(default_factory=dict)
    head: Optional[str] = None
    remote_main: Optional[str] = None
    snapshot: Optional[bytes] = None
    config_after: Optional[bytes] = None
    copies_before: Tuple[str, ...] = ()
    problems: Dict[str, str] = field(default_factory=dict)


@dataclass
class World:
    """The built world: its root, `e2e_git_hooks.py`'s isolation, the framework source, the remote, the clone, its
    recording venv, the PATH with one working candidate and the record of the sequence."""

    root: Path
    isolation: Any
    source: str
    remote: Path
    clone: Path
    recorder: Path
    search_path: str
    record: Record

    @property
    def config(self) -> Path:
        return self.clone / GIT_DIR_NAME / CONFIG_FILE_NAME

    def on_path(self) -> Dict[str, str]:
        """The isolation's mapping for one child, its `PATH` the one with one working candidate, spelled once."""
        environment: Dict[str, str] = self.isolation.environment(extra={PATH_VARIABLE: self.search_path})
        spellings = [name for name in environment if name.upper() == PATH_VARIABLE]
        assert spellings == [PATH_VARIABLE], f"the child mapping spells {PATH_VARIABLE} as {spellings}, not once"
        return environment


def record_key() -> str:
    return str(hooks_e2e.string_constant(path=SETUP_SOURCE, name=RECORD_KEY_NAME))


def backup_prefix() -> str:
    return str(hooks_e2e.string_constant(path=SETUP_SOURCE, name=BACKUP_PREFIX_NAME))


def copy_names(*, common: Path) -> Tuple[str, ...]:
    """The names of the setup step's copies of the config file in `common` (§ Data "The copy")."""
    prefix = backup_prefix()
    return tuple(sorted(path.name for path in common.iterdir() if path.name.startswith(prefix)))


class CommandSequence:
    """The design's two parts in the one clone, recorded in the `World`. A failed fixture call stops its part and is
    recorded as that part's problem."""

    def __init__(self, *, world: World, git: Any) -> None:
        self.world = world
        self.record = world.record
        self.git = git

    def run_all(self) -> None:
        for part, steps in ((PART_INSTALL, self.install_and_push), (PART_DAMAGE, self.damaging_setup)):
            try:
                steps()
            except AssertionError as error:
                self.record.problems[part] = str(error)

    def child(self, *, key: str, argv: Sequence[str]) -> None:
        """`argv` from the clone's top on the PATH with one working candidate, recorded as `key`."""
        world = self.world
        assert self.git.inside(path=world.clone), f"{list(argv)} would run in {world.clone}, outside {world.root}"
        self.record.steps[key] = hooks_e2e.run_child(argv=argv, cwd=world.clone, environment=world.on_path())

    def install_and_push(self) -> None:
        """AC-5.1: the clone of the empty remote, its fixture files and tools, `install`, the record read, the judged
        commit and push with the calls each gained, then `HEAD` and the remote's `main`."""
        world = self.world
        self.git.git(cwd=world.root, args=[*CLONE, world.remote.as_posix(), world.clone.as_posix()])
        self.git.assert_own_repository(checkout=world.clone)
        stubs.copy_tools(venv=world.recorder, root=world.clone)
        for relative, data in hooks_e2e.CLONE_A_FILES.items():
            hooks_e2e.write_bytes(path=world.clone / relative, data=data)
        install = (
            sys.executable,
            str(hooks_e2e.ENTRY_SCRIPT),
            hooks_e2e.VERB_INSTALL,
            hooks_e2e.OPTION_RELEASE,
            hooks_e2e.TAG,
            hooks_e2e.OPTION_SOURCE,
            world.source,
        )
        self.child(key=STEP_INSTALL, argv=install)
        self.child(key=STEP_RECORD_READ, argv=(GIT_PROGRAM, *READ_LOCAL, record_key()))
        self.git.git(cwd=world.clone, args=ADD_ALL)
        for key, args in ((STEP_COMMIT, (*JUDGED_COMMIT, COMMIT_MESSAGE)), (STEP_PUSH, JUDGED_PUSH)):
            before = len(stubs.recorded_calls(venv=world.recorder))
            self.child(key=key, argv=(GIT_PROGRAM, *args))
            self.record.gained[key] = tuple(stubs.recorded_calls(venv=world.recorder)[before:])
        self.record.head = self.revision(cwd=world.clone, name=HEAD)
        self.record.remote_main = self.revision(cwd=world.remote, name=REMOTE_MAIN_REF)

    def damaging_setup(self) -> None:
        """AC-5.2: `.git/config`'s bytes and the copies beside it, the installed setup step under the driver, then
        `.git/config`'s bytes again."""
        world = self.world
        script = world.clone / INSTALLED_SETUP
        assert script.is_file(), f"{script} is not a file, so the driver has no installed setup step to run"
        self.record.snapshot = world.config.read_bytes()
        self.record.copies_before = copy_names(common=world.config.parent)
        self.child(key=STEP_DAMAGED_SETUP, argv=(sys.executable, ISOLATED_FLAG, CODE_FLAG, DRIVER_SOURCE, str(script)))
        self.record.config_after = world.config.read_bytes()

    def revision(self, *, cwd: Path, name: str) -> Optional[str]:
        """The object id `name` names in the repository at `cwd`, None when it names none."""
        step = self.git.attempt(cwd=cwd, args=[*REV_PARSE_VERIFY, name])
        answer = str(step.output).strip()
        return answer if step.status == EXIT_SUCCESS and answer else None


def build_world(*, root: Path) -> World:
    """`e2e_git_hooks.py`'s isolation and framework release, the remote, the recording venv and the PATH with one
    working candidate under `root` (resolved, so every git argument is absolute), then the sequence."""
    assert shutil.which(cmd=GIT_PROGRAM) is not None, hooks_e2e.update_e2e.GIT_MISSING
    assert hooks_e2e.ENTRY_SCRIPT.is_file(), hooks_e2e.MISSING_SOURCE.format(path=hooks_e2e.ENTRY_SCRIPT)
    root = root.resolve()
    isolation = hooks_e2e.write_isolation(root=root)
    git = hooks_e2e.WorldGit(base=root, isolation=isolation)
    source = hooks_e2e.build_framework(root=root, git=git)
    remote = root / REMOTE_NAME
    git.git(cwd=root, args=[*INIT_BARE, remote.as_posix()])
    recorder = root / RECORDERS_NAME / RECORDER_NAME
    recorder.parent.mkdir(parents=True, exist_ok=True)
    stubs.recording_venv(directory=recorder)
    search_path = stubs.python3_only_path(directory=root / ONE_CANDIDATE_DIR_NAME)
    world = World(
        root=root,
        isolation=isolation,
        source=source,
        remote=remote,
        clone=root / CLONE_NAME,
        recorder=recorder,
        search_path=search_path,
        record=Record(),
    )
    CommandSequence(world=world, git=git).run_all()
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


def stopped(*, world: World, part: str) -> str:
    problem = world.record.problems.get(part)
    return f"; the sequence's {part} part stopped: {problem}" if problem else ""


def status_failures(*, world: World, part: str, key: str, status: int) -> List[str]:
    """The step `key` was recorded and exited `status`."""
    step = world.record.steps.get(key)
    if step is None:
        return [f"{key} is not recorded{stopped(world=world, part=part)}"]
    if step.status == status:
        return []
    return [f"{key} exits {step.status}, not {status}: {step.described()}"]


def record_failures(*, world: World) -> List[str]:
    """The record read right after the install exited 0 and printed the one working candidate (AC-5.1)."""
    failures = status_failures(world=world, part=PART_INSTALL, key=STEP_RECORD_READ, status=EXIT_SUCCESS)
    step = world.record.steps.get(STEP_RECORD_READ)
    if step is not None and step.output.rstrip(LINE_ENDS) != WORKING_COMMAND:
        failures.append(f"{STEP_RECORD_READ} prints {step.output!r}, not {WORKING_COMMAND!r}: {step.described()}")
    return failures


def stage_failures(*, world: World) -> List[str]:
    """The judged commit gained exactly one stage call, the pre-commit stage's, and the judged push exactly one, the
    pre-push stage's: the tracked hooks each ran, from the clone's own venv, and split the checks (AC-5.1, UB-2)."""
    failures: List[str] = []
    log = stubs.calls_log(venv=world.recorder)
    for key, stage in JUDGED_STAGES:
        gained = world.record.gained.get(key)
        if gained is None:
            where = stopped(world=world, part=PART_INSTALL)
            failures.append(f"the calls {log} gained during {key} are not recorded{where}")
            continue
        stages = [found for found in (hooks_e2e.stage_of(call=call) for call in gained) if found is not None]
        if stages != [stage]:
            step = world.record.steps.get(key)
            shown = step.described() if step is not None else ""
            failures.append(f"during {key}, {log} gained the stage calls {stages}, not [{stage!r}]: {gained}; {shown}")
    return failures


def remote_failures(*, world: World) -> List[str]:
    """After the judged push the remote's `main` is the clone's `HEAD`."""
    record = world.record
    if record.head is not None and record.remote_main == record.head:
        return []
    return [
        f"the remote's {hooks_e2e.TRUNK} is {record.remote_main}, not the clone's {HEAD} {record.head}"
        f"{stopped(world=world, part=PART_INSTALL)}"
    ]


def marker_failures(*, world: World) -> List[str]:
    """No foreign hook left a marker: git never chose the global `core.hooksPath` over the tracked hooks (UB-2)."""
    markers = sorted(world.isolation.foreign_hooks.glob(pattern=hooks_e2e.MARKER_PATTERN))
    return [f"{marker} exists: git ran the foreign {marker.stem} hook" for marker in markers]


def restored_line_of(*, step: Any) -> Optional[str]:
    """The line of the driver's standard error that names the damaged write and `restored`."""
    lines = [line for line in step.log.splitlines() if DAMAGED_STEP in line and WORD_RESTORED in line]
    return lines[0] if lines else None


def copy_failures(*, world: World, step: Any, snapshot: bytes) -> List[str]:
    """The driver's standard error names the damaged write, `restored` and, after its last ` from `, a copy that is a
    new `config.framework-backup-*` beside `.git/config` holding the bytes it held right before the driver
    (AC-4.2)."""
    line = restored_line_of(step=step)
    if line is None:
        return [f"no line of its standard error names {DAMAGED_STEP!r} and {WORD_RESTORED!r}: {step.described()}"]
    named = line.rpartition(COPY_MARK)[2].strip()
    copy = Path(named)
    common = world.config.parent
    prefix = backup_prefix()
    if not (named and copy.is_absolute() and copy.is_file() and copy.parent.samefile(other_path=common)):
        return [f"{line!r} names {named!r}, not a file in {common}: {step.described()}"]
    if not copy.name.startswith(prefix) or copy.name in world.record.copies_before:
        return [f"{line!r} names {copy}, not a new {prefix}* copy; before the driver: {world.record.copies_before}"]
    data = copy.read_bytes()
    if data != snapshot:
        return [f"the copy {copy} holds {data!r}, not the bytes of {world.config} before the driver {snapshot!r}"]
    return []


# --- The rows -------------------------------------------------------------------------------------------------------


def test_install_records_the_one_working_command_and_the_hooks_run_under_it(world: LazyWorld) -> None:
    """AC-5.1 with AC-2.1 and UB-2: on the PATH with one working candidate, given only to the children, `install`
    exits 0; `git config --local --get framework.gitHookCommand` exits 0 and prints `python3`; the judged commit and
    the judged push, with no `-c` option and no `--no-verify`, each exit 0; the commit gained exactly one call of the
    pre-commit stage and the push exactly one of the pre-push stage; the remote's `main` is the clone's `HEAD`; and no
    foreign hook of the global `core.hooksPath` left a marker."""
    built = world.result()
    failures = status_failures(world=built, part=PART_INSTALL, key=STEP_INSTALL, status=EXIT_SUCCESS)
    failures.extend(record_failures(world=built))
    for key in (STEP_COMMIT, STEP_PUSH):
        failures.extend(status_failures(world=built, part=PART_INSTALL, key=key, status=EXIT_SUCCESS))
    failures.extend(stage_failures(world=built))
    failures.extend(remote_failures(world=built))
    failures.extend(marker_failures(world=built))
    assert failures == [], report(failures=failures)


def test_a_damaging_write_leaves_the_config_file_as_it_was(world: LazyWorld) -> None:
    """AC-5.2: in the clone of AC-5.1, the installed setup step under the driver, whose runner truncates
    `.git/config` to half right after the `core.hooksPath` write exits 0, exits 1; `.git/config` then holds exactly the
    bytes it held right before the driver; and the driver's standard error names the write, `restored` and a new copy
    beside `.git/config` that holds those bytes (AC-4.2)."""
    built = world.result()
    record = built.record
    failures = status_failures(world=built, part=PART_DAMAGE, key=STEP_DAMAGED_SETUP, status=EXIT_FAILURE)
    step = record.steps.get(STEP_DAMAGED_SETUP)
    if record.snapshot is None or step is None:
        failures.append(f"{built.config} was not read right before the driver{stopped(world=built, part=PART_DAMAGE)}")
    else:
        if record.config_after != record.snapshot:
            failures.append(
                f"{built.config} holds {record.config_after!r} after the driver, not {record.snapshot!r} as right "
                f"before it: {step.described()}"
            )
        failures.extend(copy_failures(world=built, step=step, snapshot=record.snapshot))
    assert failures == [], report(failures=failures)
