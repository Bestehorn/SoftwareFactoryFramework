"""End-to-end check of ``adopt`` and of the first update after it through the shipped entry script (issue #169,
``tasks.md`` task 3.2; AC-1, AC-2, AC-5, UB-2; design § Testing Strategy "End-to-end", D1, D4, D7, D9, D12 item 3 and
D13).

``test/e2e_installer/pytest.ini`` collects this module beside ``e2e_installer.py``, which it leaves unchanged; the
default collection never does. It loads ``e2e_installer.py`` and ``src/payload/test/framework_installer_fixtures.py``
by path, as ``e2e_ownership_classes.py`` loads them, and reuses ``FixtureGit``, ``FrameworkBuilder``,
``ProjectSequence``, ``run_step``, ``project_snapshot`` and ``checkout_status`` from the first. The engine is never
imported here: every verb runs as a child ``sys.executable``. Everything is local: git only, no network, no
credential, no human step.

* The framework, on fixture tags of its own, both on ``main`` of a bare ``framework.git``. ``OLDER_TAG`` is a release
  before the engine: this checkout's tracked files of ``clients/``, ``src/``, ``templates/`` and ``prompts/`` without
  any file of the engine rows (the entry script and the engine package, its ``layout.json`` among them), with the two
  adopted files ``installer-adopt/changed.md`` and ``installer-adopt/edited.md`` of the release's templates directory
  (``OLDER_ADDITIONS``). ``TARGET_TAG`` is this checkout's files with the fixture's own ``layout.json``: the engine
  rows, the sibling-script rows and the git hooks row of ``e2e_installer.FIXTURE_ROWS`` (the setup step that ``apply``
  runs needs ``.githooks/``, issue #209 design C3, UB-8), and one exact row per adopted file to
  ``docs/installer-adopt/<name>``, no row giving a class; it changes both adopted files (``TARGET_CHANGES``). Every
  such path is joined from an existing directory and a name, so ``test/test_layout.py`` finds no literal path that does
  not exist.
* The project. ``e2e_installer.build_project``'s Claude-only repository, then, by hand on ``main``, what the older
  release installs through the target's rows but the engine rows (the sibling scripts, the git hooks and both adopted
  files), the edited file with one local edit, and the marker ``.claude/FRAMEWORK_COMMIT`` naming the older release's
  commit and tag. It holds none of the engine rows' files, as no release before the engine ships them.

The steps (``AdoptSequence``):

1. the install by hand, then its commit on ``main``;
2. ``git worktree add -b framework-update-<YYYYMMDD>``, today's UTC date, then ``adopt --release <target> --source
   <url>`` from that worktree's root with this checkout's entry script, as D12 item 3 runs it with the export's;
3. the commit there, and ``git merge --ff-only`` of that branch into ``main``;
4. ``git worktree add -b framework-update-<target>``, then ``plan --release <target>`` and ``apply --release <target>``
   there, each with this checkout's entry script (D13: the project holds no ``scripts/framework_install.py``), then
   ``verify --offline`` with the ``scripts/framework_install.py`` that ``apply`` installed.

The oracles are this module's literals and its own reading of the fixture layout (``FixtureRow.target_of``), never
engine code: ``adopt`` prints ``SETTINGS_LINES`` and then one line per target path, sorted (D9): ``absent`` for each
engine file, ``managed`` for each sibling script and git hook, ``ADOPTED_LINES`` for the adopted files, the changed
file ``merged`` with the older tag as its base (AC-2); it changes exactly ``ADOPT_CHANGED`` and the new directories
that hold them
(``with_new_parents``: a snapshot records each directory); its lock records the files the project
holds (``ADOPTED_CLASSES``, ``ADOPTED_BASES``, the checksum line of the based file at the digest of the file at
adoption, D4); ``plan`` prints ``replace`` for the changed file and ``add`` for each engine file and nothing for the
edited one; ``apply`` changes exactly those paths, the lock files and the new directories that hold them, leaving
``APPLIED`` and a lock without
``bases`` (AC-5, D6); ``verify --offline`` exits 0 naming nothing; and this checkout's ``checkout_status`` is
unchanged.

Rows: ``test_adopt_records_the_lock_and_changes_no_file`` (AC-1, AC-2), ``test_plan_after_adopt_runs_from_the_lock``
(AC-5), ``test_apply_after_adopt_writes_a_lock_without_bases`` (AC-5), ``test_verify_offline_with_the_installed_engine``
(AC-5) and ``test_repositories_in_tmp_checkout_unchanged`` (UB-2). While ``adopt`` is not a verb of the engine, it
exits with argparse's usage status, ``plan`` and ``apply`` then find no lock, ``apply`` installs no engine for
``verify`` to run, and every row fails on its assertion of those.

Run: ``python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`` (CI's ``installer-e2e`` job, on Ubuntu
and Windows). Needs git on PATH; no network.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from types import MappingProxyType, ModuleType
from typing import Any, Dict, FrozenSet, List, Mapping, Optional, Sequence, Tuple

import pytest

# --- The helper modules, loaded by path -----------------------------------------------------------------------------
CHECKOUT = Path(__file__).resolve().parents[2]
E2E_INSTALLER_PATH = Path(__file__).resolve().parent / "e2e_installer.py"
#: The `sys.modules` key of the installer's end-to-end module, distinct from the name a collection gives it and from
#: the key `e2e_ownership_classes.py` loads it under.
E2E_INSTALLER_MODULE = "e2e_installer_for_the_adoption_e2e"
FIXTURES_PATH = CHECKOUT / "src" / "payload" / "test" / "framework_installer_fixtures.py"
FIXTURES_MODULE = "framework_installer_fixtures"


def _load_by_path(*, path: Path, name: str) -> ModuleType:
    """The file `path` as the module `name`, once per process; it is registered in `sys.modules` before it runs, so
    its dataclasses resolve their module (as `e2e_installer._load_by_path` loads its helpers)."""
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(getattr(loaded, "__file__", ""))).resolve() == path:
        return loaded
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    spec.loader.exec_module(module=module)
    return module


e2e = _load_by_path(path=E2E_INSTALLER_PATH, name=E2E_INSTALLER_MODULE)
fx = _load_by_path(path=FIXTURES_PATH, name=FIXTURES_MODULE)
TEXT_ENCODING = "utf-8"
LINE_FEED = "\n"
FILE_SCHEME = "file:"

# --- Tags and branches (design D1 step 7, D12 item 3; project.BRANCH_PREFIX, project.HAND_RUN_RE) -------------------
OLDER_TAG = "v2000.03.01"
TARGET_TAG = "v2000.03.02"
TAGS: Tuple[str, ...] = (OLDER_TAG, TARGET_TAG)
UPDATE_BRANCH_PREFIX = "framework-update-"
#: The hand-run branch's date, `<YYYYMMDD>` (D12 item 3: `framework-update-<YYYYMMDD>`).
HAND_RUN_DATE_FORMAT = "%Y%m%d"
#: PR B's branch, the target's own (D13, `prompts/update.txt` step 3).
UPDATE_BRANCH = f"{UPDATE_BRANCH_PREFIX}{TARGET_TAG}"

# --- The verb and what it prints (design D1, D7, D9) ----------------------------------------------------------------
VERB_ADOPT = "adopt"
#: `framework_update_check.SOURCE_RECORDED_LINE` and D7's `MODE_RECORDED_LINE`, printed as each value is written,
#: the source first (D7 "Write order").
SOURCE_RECORDED_LINE = "update.source_url recorded"
MODE_RECORDED_LINE = "update.mode recorded"
SETTINGS_LINES: Tuple[str, ...] = (SOURCE_RECORDED_LINE, MODE_RECORDED_LINE)
#: D9's word for a target path the project holds no file at.
WORD_ABSENT = "absent"
#: D9's separator between a line's word, its path and its base, as `plan` separates.
OUTPUT_SEPARATOR = e2e.PLAN_SEPARATOR

# --- The settings `adopt` records (design D7, AC-3) -----------------------------------------------------------------
SETTINGS_PATH = "config/framework.json"
FIELD_UPDATE = "update"
FIELD_MODE = "mode"
FIELD_SOURCE_URL = "source_url"
MODE_ASK = "ask"

# --- The lock's records (design D2; issue #170 D1) ------------------------------------------------------------------
FIELD_CLASSES = "classes"
FIELD_REASONS = "reasons"
FIELD_BASES = "bases"
FIELD_BASE_RELEASE = "release"

# --- The adopted files: release paths joined from an existing directory and a name (test/test_layout.py) -----------
ADOPTED_DIR_NAME = "installer-adopt"
ADOPTED_SOURCE_DIR = f"{fx.TEMPLATES_PREFIX}{ADOPTED_DIR_NAME}/"
ADOPTED_TARGET_DIR = f"{e2e.DOCS_TARGET}{ADOPTED_DIR_NAME}/"
CHANGED_NAME = "changed.md"
EDITED_NAME = "edited.md"
CHANGED_SOURCE = f"{ADOPTED_SOURCE_DIR}{CHANGED_NAME}"
EDITED_SOURCE = f"{ADOPTED_SOURCE_DIR}{EDITED_NAME}"
CHANGED_TARGET = f"{ADOPTED_TARGET_DIR}{CHANGED_NAME}"
EDITED_TARGET = f"{ADOPTED_TARGET_DIR}{EDITED_NAME}"
ADOPTED_SOURCES: Tuple[str, ...] = (CHANGED_SOURCE, EDITED_SOURCE)

# --- Their contents -------------------------------------------------------------------------------------------------
#: The file the target release changes, which the project holds as the older release installed it.
CHANGED_AT_OLDER = b"# A file the target release changes\n\nolder\n"
CHANGED_AT_TARGET = b"# A file the target release changes\n\ntarget\n"
#: The file the project edited by hand before the engine existed (the one local edit).
EDITED_AT_OLDER = b"# A file the project edits by hand\n\nolder\n"
EDITED_AT_TARGET = b"# A file the project edits by hand\n\ntarget\n"
LOCAL_EDIT = b"A local edit, made before the project had a lock\n"
EDITED_LOCALLY = EDITED_AT_OLDER + LOCAL_EDIT
#: What `OLDER_TAG` adds to this checkout's files, and what `TARGET_TAG` changes in them.
OLDER_ADDITIONS: Mapping[str, Optional[bytes]] = MappingProxyType(
    {CHANGED_SOURCE: CHANGED_AT_OLDER, EDITED_SOURCE: EDITED_AT_OLDER}
)
TARGET_CHANGES: Mapping[str, Optional[bytes]] = MappingProxyType(
    {CHANGED_SOURCE: CHANGED_AT_TARGET, EDITED_SOURCE: EDITED_AT_TARGET}
)

# --- The marker (requirements Glossary "Marker"; design D3 "The markers", D11) --------------------------------------
MARKER_PATH = fx.MARKER_TARGETS[fx.TREE_CLAUDE]
#: The line an update writes, `<framework sha> <YYYY-MM-DD> <release tag>`, here naming the older release.
MARKER_LINE = "{commit} {date} {tag}" + LINE_FEED
MARKER_DATE = "2000-03-01"

# --- The fixture layout (design § Testing Strategy "End-to-end"; issue #168 D5) -------------------------------------
#: The engine rows (the entry script and the engine package), whose files no release before the engine ships, and the
#: rows of the sibling scripts the engine imports, which the project holds at the older release's content.
ENGINE_SOURCES: FrozenSet[str] = frozenset({e2e.ENTRY_SOURCE, e2e.ENGINE_SOURCE})
SIBLING_SOURCES: FrozenSet[str] = frozenset(f"{e2e.SCRIPTS_SOURCE}{name}" for name in e2e.SIBLING_SCRIPTS)
ENGINE_ROWS: Tuple[Any, ...] = tuple(row for row in e2e.FIXTURE_ROWS if row.source in ENGINE_SOURCES)
SIBLING_ROWS: Tuple[Any, ...] = tuple(row for row in e2e.FIXTURE_ROWS if row.source in SIBLING_SOURCES)
#: The git hooks row of `e2e_installer.FIXTURE_ROWS`, whose `.githooks/` the setup step `apply` runs needs (issue #209
#: design C3, UB-8), as every shipped release carries it (#209 DL-024); the project holds it at the older release's
#: content, which the target does not change.
GITHOOKS_ROWS: Tuple[Any, ...] = tuple(row for row in e2e.FIXTURE_ROWS if row.source == e2e.GITHOOKS_SOURCE)
ADOPTED_ROWS: Tuple[Any, ...] = (
    e2e.FixtureRow(source=CHANGED_SOURCE, target=CHANGED_TARGET, tree=fx.TREE_SHARED),
    e2e.FixtureRow(source=EDITED_SOURCE, target=EDITED_TARGET, tree=fx.TREE_SHARED),
)
#: The rows whose files the project holds before `adopt`: every row but the engine rows.
PROJECT_ROWS: Tuple[Any, ...] = (*SIBLING_ROWS, *GITHOOKS_ROWS, *ADOPTED_ROWS)
LAYOUT_ROWS: Tuple[Any, ...] = (*ENGINE_ROWS, *PROJECT_ROWS)
LAYOUT_BYTES: bytes = fx.layout_bytes(
    layout={
        fx.FIELD_FORMAT: fx.LAYOUT_FORMAT_VALUE,
        fx.FIELD_REWRITES: {},
        fx.FIELD_ROWS: [row.document() for row in LAYOUT_ROWS],
    }
)

# --- The oracles (design D4, D6, D9) --------------------------------------------------------------------------------
#: What the project holds of the adopted files before `adopt`.
HELD_BEFORE_ADOPT: Mapping[str, bytes] = MappingProxyType(
    {CHANGED_TARGET: CHANGED_AT_OLDER, EDITED_TARGET: EDITED_LOCALLY}
)
#: `adopt`'s line for each adopted file (D9): the changed file `merged` with the older tag as its base (AC-2), the
#: edited file `project` (AC-1).
ADOPTED_LINES: Mapping[str, str] = MappingProxyType(
    {
        CHANGED_TARGET: f"{fx.CLASS_MERGED}{OUTPUT_SEPARATOR}{CHANGED_TARGET}{OUTPUT_SEPARATOR}{OLDER_TAG}",
        EDITED_TARGET: f"{fx.CLASS_PROJECT}{OUTPUT_SEPARATOR}{EDITED_TARGET}",
    }
)
#: The class `adopt` records for each adopted file, and its base record (D2, D4).
ADOPTED_CLASSES: Mapping[str, str] = MappingProxyType(
    {CHANGED_TARGET: fx.CLASS_MERGED, EDITED_TARGET: fx.CLASS_PROJECT}
)
ADOPTED_BASES: Mapping[str, Mapping[str, str]] = MappingProxyType({CHANGED_TARGET: {FIELD_BASE_RELEASE: OLDER_TAG}})
#: The content whose digest `adopt` records for a based path: the file's at adoption, the unmodified base (D2, D4).
BASED_CONTENT: Mapping[str, bytes] = MappingProxyType({CHANGED_TARGET: CHANGED_AT_OLDER})
#: The paths `adopt` changes (AC-1, D7): the two lock files and the settings file.
ADOPT_CHANGED: Tuple[str, ...] = tuple(sorted({*e2e.LOCK_FILES, SETTINGS_PATH}))
#: Each adopted file's bytes after `apply` (AC-5, D6): the changed file the target's, the edited file its own.
APPLIED: Mapping[str, bytes] = MappingProxyType({CHANGED_TARGET: CHANGED_AT_TARGET, EDITED_TARGET: EDITED_LOCALLY})
#: Each adopted file's class in the lock `apply` writes: the target's for the based file (its row gives none), and the
#: edited file still the project's (D6).
APPLIED_CLASSES: Mapping[str, str] = MappingProxyType(
    {CHANGED_TARGET: fx.CLASS_MANAGED, EDITED_TARGET: fx.CLASS_PROJECT}
)

# --- The fixture's directories, git calls and records ---------------------------------------------------------------
SCENARIO_DIR_NAME = "installer-adopt-e2e"
PROJECT_SPEC = e2e.ProjectSpec(name="adopt", trees=(fx.TREE_CLAUDE,), groups=(), source_from_settings=False)
ADOPT_WORKTREE_SUFFIX = "-adoption"
MERGE_FF_ONLY: Tuple[str, ...] = ("merge", "--quiet", "--ff-only")
HAND_INSTALL_COMMIT = "Install the framework release {tag} by hand, before the engine"
ADOPT_COMMIT = "Adopt the framework release {tag} into the installer's lock"
STEP_ADOPT = f"{VERB_ADOPT} {e2e.OPTION_RELEASE} {TARGET_TAG}"
STEP_PLAN = f"{e2e.VERB_PLAN} {e2e.OPTION_RELEASE} {TARGET_TAG}"
STEP_APPLY = f"{e2e.VERB_APPLY} {e2e.OPTION_RELEASE} {TARGET_TAG}"
STEP_VERIFY = "verify --offline with the installed engine"
SNAPSHOT_BEFORE_ADOPT = "the adoption worktree before adopt"
SNAPSHOT_AFTER_ADOPT = "the adoption worktree after adopt"
SNAPSHOT_BEFORE_APPLY = "the update worktree before apply"
SNAPSHOT_AFTER_APPLY = "the update worktree after apply"


def releases_of(*, base: Mapping[str, bytes]) -> List[Tuple[str, Dict[str, bytes]]]:
    """The releases of `main` in order: `base` without the engine rows' files and with the older adopted files, then
    `base` with the fixture layout and the target's adopted files."""
    collisions = sorted(set(base) & {*OLDER_ADDITIONS, *TARGET_CHANGES})
    assert not collisions, f"this checkout already holds the fixture's own release files {collisions}"
    before_engine = {path: data for path, data in base.items() if not is_engine_source(path=path)}
    older = e2e.changed_release(files=before_engine, changes=OLDER_ADDITIONS)
    target = e2e.changed_release(files={**base, e2e.LAYOUT_SOURCE: LAYOUT_BYTES}, changes=TARGET_CHANGES)
    return [(OLDER_TAG, older), (TARGET_TAG, target)]


def is_engine_source(*, path: str) -> bool:
    """`path` is a release path an engine row maps; the engine package's `layout.json` is one."""
    return any(row.target_of(path=path) is not None for row in ENGINE_ROWS)


class AdoptFrameworkBuilder(e2e.FrameworkBuilder):
    """The fixture framework: the older and the target release committed and tagged on `main`, both pushed into the
    bare `framework.git`."""

    def build(self) -> Any:
        releases = releases_of(base=e2e.checkout_files())
        self.git.git(cwd=self.root, args=[*e2e.INIT, self.work.as_posix()])
        previous: Mapping[str, bytes] = {}
        for tag, files in releases:
            self.commit(previous=previous, files=files, tag=tag, message=e2e.RELEASE_COMMIT.format(tag=tag))
            previous = files
        self.git.git(cwd=self.root, args=[*e2e.INIT_BARE, self.bare.as_posix()])
        self.git.git(cwd=self.work, args=[*e2e.REMOTE_ADD_ORIGIN, self.bare.as_posix()])
        self.git.git(cwd=self.work, args=e2e.PUSH_TRUNK_AND_TAGS)
        return self.record(releases=dict(releases))


def hand_run_branch() -> str:
    """`framework-update-<YYYYMMDD>` of today's UTC date, the branch D12 item 3 adopts on."""
    today = datetime.now(tz=timezone.utc).date()
    return f"{UPDATE_BRANCH_PREFIX}{today:{HAND_RUN_DATE_FORMAT}}"


def marker_bytes(*, framework: Any) -> bytes:
    """The marker the project holds: the older release's commit, a date and the older tag."""
    line = MARKER_LINE.format(commit=framework.commits[OLDER_TAG], date=MARKER_DATE, tag=OLDER_TAG)
    return line.encode(encoding=TEXT_ENCODING)


class AdoptSequence(e2e.ProjectSequence):
    """The steps 1 to 4 for the project, recorded in its `ProjectRun`; a failed fixture git call or a missing script
    stops the sequence and is recorded as the run's `problem`."""

    def __init__(self, *, run: Any, git: Any, framework: Any, adopt_worktree: Path, adopt_branch: str) -> None:
        super().__init__(run=run, git=git, framework=framework)
        self.adopt_worktree = adopt_worktree
        self.adopt_branch = adopt_branch

    def run_all(self) -> None:
        try:
            self.install_by_hand()
            self.adopt()
            self.merge_adoption()
            self.update()
        except AssertionError as error:
            self.run.problem = str(error)

    def commit(self, *, cwd: Path, message: str) -> None:
        """Every change in `cwd` committed, an empty commit when there is none, so a step that wrote nothing does not
        stop the sequence; the rows judge what each step wrote."""
        self.git.add_all(cwd=cwd)
        self.git.git(cwd=cwd, args=[*fx.COMMIT, message])

    def install_by_hand(self) -> None:
        """Step 1: the older release's files of every row but the engine rows, the local edit and the marker, written
        on `main` and committed."""
        root = self.run.root
        older = self.framework.releases[OLDER_TAG]
        for path, (_, content) in e2e.files_of(release=older, rows=PROJECT_ROWS).items():
            fx.write_bytes(path=root / path, data=content)
        fx.write_bytes(path=root / EDITED_TARGET, data=EDITED_LOCALLY)
        fx.write_bytes(path=root / MARKER_PATH, data=marker_bytes(framework=self.framework))
        self.commit(cwd=root, message=HAND_INSTALL_COMMIT.format(tag=OLDER_TAG))

    def adopt(self) -> None:
        """Step 2: `adopt --release <target> --source <url>` with this checkout's entry script, from the root of a new
        worktree on `framework-update-<YYYYMMDD>`."""
        run = self.run
        worktree = self.adopt_worktree
        self.git.git(cwd=run.root, args=[*e2e.WORKTREE_ADD, self.adopt_branch, worktree.as_posix()])
        run.snapshots[SNAPSHOT_BEFORE_ADOPT] = e2e.project_snapshot(root=worktree)
        arguments = (VERB_ADOPT, e2e.OPTION_RELEASE, TARGET_TAG, e2e.OPTION_SOURCE, self.framework.url)
        self.engine(key=STEP_ADOPT, where=worktree, arguments=arguments, script=str(e2e.ENTRY_SCRIPT))
        run.snapshots[SNAPSHOT_AFTER_ADOPT] = e2e.project_snapshot(root=worktree)

    def merge_adoption(self) -> None:
        """Step 3: what `adopt` wrote committed on its branch, and that branch merged into `main` (PR A)."""
        self.commit(cwd=self.adopt_worktree, message=ADOPT_COMMIT.format(tag=TARGET_TAG))
        self.git.git(cwd=self.run.root, args=[*MERGE_FF_ONLY, self.adopt_branch])

    def update(self) -> None:
        """Step 4: `plan` and `apply` at the target with this checkout's entry script in a new worktree on
        `framework-update-<target>` (PR B), then `verify --offline` with the engine `apply` installed."""
        run = self.run
        script = str(e2e.ENTRY_SCRIPT)
        self.git.git(cwd=run.root, args=[*e2e.WORKTREE_ADD, UPDATE_BRANCH, run.worktree.as_posix()])
        plan = self.release_arguments(verb=e2e.VERB_PLAN, tag=TARGET_TAG)
        self.engine(key=STEP_PLAN, where=run.worktree, arguments=plan, script=script)
        run.snapshots[SNAPSHOT_BEFORE_APPLY] = e2e.project_snapshot(root=run.worktree)
        apply = self.release_arguments(verb=e2e.VERB_APPLY, tag=TARGET_TAG)
        self.engine(key=STEP_APPLY, where=run.worktree, arguments=apply, script=script)
        run.snapshots[SNAPSHOT_AFTER_APPLY] = e2e.project_snapshot(root=run.worktree)
        self.engine(key=STEP_VERIFY, where=run.worktree, arguments=e2e.VERIFY_OFFLINE)


# --- The world ------------------------------------------------------------------------------------------------------


@dataclass
class AdoptWorld:
    """The built world: its root under pytest's temporary directory, the framework, the project's run, its adoption
    worktree and branch, and this checkout's repository check before and after."""

    root: Path
    basetemp: Path
    framework: Any
    run: Any
    adopt_worktree: Path
    adopt_branch: str
    checkout_before: str
    checkout_after: str


def build_world(*, root: Path, basetemp: Path) -> AdoptWorld:
    """The framework and the project under `root`; while the entry script exists, the project's sequence."""
    checkout_before = e2e.checkout_status()
    git = e2e.FixtureGit(root=root)
    framework = AdoptFrameworkBuilder(root=root, git=git).build()
    run = e2e.build_project(root=root, spec=PROJECT_SPEC, git=git)
    adopt_worktree = root / f"{PROJECT_SPEC.name}{ADOPT_WORKTREE_SUFFIX}"
    adopt_branch = hand_run_branch()
    if e2e.ENTRY_SCRIPT.is_file():
        AdoptSequence(
            run=run, git=git, framework=framework, adopt_worktree=adopt_worktree, adopt_branch=adopt_branch
        ).run_all()
    return AdoptWorld(
        root=root,
        basetemp=basetemp,
        framework=framework,
        run=run,
        adopt_worktree=adopt_worktree,
        adopt_branch=adopt_branch,
        checkout_before=checkout_before,
        checkout_after=e2e.checkout_status(),
    )


class LazyWorld:
    """The module's one `AdoptWorld`, built by the first test that asks for it, so a failure of the build fails that
    test on its own assertion; a later test gets the same failure without building again."""

    def __init__(self, *, factory: pytest.TempPathFactory) -> None:
        self.factory = factory
        self.built: Optional[AdoptWorld] = None
        self.failure: Optional[str] = None

    def result(self) -> AdoptWorld:
        if self.failure is not None:
            raise AssertionError(f"the end-to-end world could not be built: {self.failure}")
        if self.built is None:
            try:
                self.built = build_world(
                    root=self.factory.mktemp(basename=SCENARIO_DIR_NAME), basetemp=self.factory.getbasetemp()
                )
            except Exception as error:
                self.failure = f"{type(error).__name__}: {error}"
                raise
        return self.built


@pytest.fixture(scope="module")
def world(tmp_path_factory: pytest.TempPathFactory) -> LazyWorld:
    """The module's world, built on first use inside a test body (as `e2e_installer.py`'s `scenario`)."""
    return LazyWorld(factory=tmp_path_factory)


# --- Reading the records --------------------------------------------------------------------------------------------


def report(*, failures: Sequence[str]) -> str:
    return LINE_FEED.join(failures)


def snapshot_failures(*, run: Any, keys: Sequence[str]) -> Tuple[List[Dict[str, Optional[bytes]]], List[str]]:
    """The snapshots `keys` of `run`, or none and the failure of each one missing (`e2e_installer.snapshots_of`)."""
    snapshots, failures = e2e.snapshots_of(run=run, keys=keys)
    return list(snapshots), list(failures)


def target_files(*, framework: Any, rows: Sequence[Any]) -> Dict[str, Tuple[str, bytes]]:
    """Each install path `rows` map from the target release, with its source path and its content."""
    return dict(e2e.files_of(release=framework.releases[TARGET_TAG], rows=rows))


def engine_files(*, framework: Any) -> Dict[str, Tuple[str, bytes]]:
    """The engine rows' files of the target: absent at adoption, so `adopt` records none and `plan` adds each."""
    return target_files(framework=framework, rows=ENGINE_ROWS)


def recorded_files(*, framework: Any) -> Dict[str, Tuple[str, bytes]]:
    """The target's files at the install paths the project holds: the paths `adopt` records (D4)."""
    return target_files(framework=framework, rows=PROJECT_ROWS)


def source_records(*, files: Mapping[str, Tuple[str, bytes]]) -> Dict[str, str]:
    """The `files` member of a lock recording `files`: each install path's source path."""
    return {path: source for path, (source, _) in files.items()}


def lines_by_path(*, framework: Any) -> Dict[str, str]:
    """`adopt`'s line for each target path (D9): `absent` for each engine file, `managed` for each file the project
    holds at the target's content, and `ADOPTED_LINES` for the adopted files."""
    lines = {path: f"{WORD_ABSENT}{OUTPUT_SEPARATOR}{path}" for path in engine_files(framework=framework)}
    lines.update({path: f"{fx.CLASS_MANAGED}{OUTPUT_SEPARATOR}{path}" for path in recorded_files(framework=framework)})
    lines.update(ADOPTED_LINES)
    return lines


def adopt_lines(*, framework: Any) -> List[str]:
    """`adopt`'s output: the settings lines as each value is written (D7), then one line per target path, sorted by
    path (D9); the project holds one `project` file, so no overlay recurs (D10)."""
    lines = lines_by_path(framework=framework)
    return [*SETTINGS_LINES, *(lines[path] for path in sorted(lines))]


def adopted_lock(*, framework: Any) -> Dict[str, Any]:
    """The members of the lock `adopt` writes (D2, D4): the target, no group, each held path at its source path (the
    based file's in the base, which keeps it where the target does), the classes and the base."""
    recorded = recorded_files(framework=framework)
    return {
        e2e.FIELD_RELEASE_TAG: TARGET_TAG,
        e2e.FIELD_GROUPS: [],
        e2e.FIELD_FILES: source_records(files=recorded),
        FIELD_CLASSES: {**{path: fx.CLASS_MANAGED for path in recorded}, **ADOPTED_CLASSES},
        FIELD_BASES: {path: dict(base) for path, base in ADOPTED_BASES.items()},
    }


def adopted_digests(*, framework: Any) -> Dict[str, str]:
    """The checksum lines of the lock `adopt` writes (D4): each recorded path at the target's digest, but a based path
    at the digest of the file at adoption."""
    digests = {path: e2e.sha256_hex(data=content) for path, (_, content) in recorded_files(framework=framework).items()}
    digests.update({path: e2e.sha256_hex(data=content) for path, content in BASED_CONTENT.items()})
    return digests


def digest_failures(*, snapshot: Mapping[str, Optional[bytes]], expected: Mapping[str, str], what: str) -> List[str]:
    """The paths whose checksum line in `snapshot` is not `expected`'s, or that only one of them holds."""
    recorded = e2e.recorded_digests(snapshot=snapshot)
    wrong = sorted(path for path in {*recorded, *expected} if recorded.get(path) != expected.get(path))
    return [f"{what}: {e2e.CHECKSUM_PATH} does not record the oracle's digests at {wrong}"] if wrong else []


def reason_failures(*, snapshot: Mapping[str, Optional[bytes]]) -> List[str]:
    """The lock JSON in `snapshot` gives a reason to the edited file alone, the one `project` path (D4)."""
    document, problem = e2e.lock_document(data=snapshot.get(e2e.LOCK_PATH))
    if document is None:
        return [problem]
    reasons = document.get(FIELD_REASONS)
    if not isinstance(reasons, dict) or sorted(reasons) != [EDITED_TARGET]:
        return [f"{e2e.LOCK_PATH} {FIELD_REASONS} is {reasons!r}, not a reason for {EDITED_TARGET} alone"]
    return []


def settings_failures(*, snapshot: Mapping[str, Optional[bytes]], framework: Any) -> List[str]:
    """`config/framework.json` records `update.mode` `ask` and `update.source_url` the given source (D7)."""
    data = snapshot.get(SETTINGS_PATH)
    if data is None:
        return [f"{SETTINGS_PATH} is not written"]
    try:
        document = json.loads(s=data.decode(encoding=TEXT_ENCODING))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        return [f"{SETTINGS_PATH} is not UTF-8 JSON: {error}"]
    recorded = document.get(FIELD_UPDATE) if isinstance(document, dict) else None
    expected = {FIELD_MODE: MODE_ASK, FIELD_SOURCE_URL: framework.url}
    if recorded != expected:
        return [f"{SETTINGS_PATH} records {FIELD_UPDATE} {recorded!r}, not {expected!r}"]
    return []


# --- AC-1, AC-2: adopt ----------------------------------------------------------------------------------------------


def repository_failures(*, framework: Any) -> List[str]:
    """Each way the bare repository is not the fixture's: bare, its tags the two releases and both on `main`, and each
    release tree the fixture's bytes."""
    failures: List[str] = []
    if framework.bare_answer != e2e.TRUE:
        failures.append(f"{framework.bare} answers {framework.bare_answer!r} to rev-parse --is-bare-repository")
    refs = sorted(f"{e2e.TAGS_PREFIX}{tag}" for tag in TAGS)
    if framework.tags != refs or framework.tags_on_main != refs:
        failures.append(f"the bare repository holds {framework.tags}, {framework.tags_on_main} on main, not {refs}")
    for tag in TAGS:
        failures.extend(e2e.release_blob_failures(framework=framework, tag=tag))
    return failures


def release_failures(*, framework: Any) -> List[str]:
    """Each way the releases are not the fixture's: the older ships neither the layout nor an engine row's file, the
    target ships the fixture layout and every row maps a file of it, and the target changes both adopted files."""
    older = framework.releases[OLDER_TAG]
    target = framework.releases[TARGET_TAG]
    failures: List[str] = []
    shipped = sorted(path for path in older if path == e2e.LAYOUT_SOURCE or is_engine_source(path=path))
    if shipped:
        failures.append(f"release {OLDER_TAG} ships {shipped}, which no release before the engine ships")
    if target.get(e2e.LAYOUT_SOURCE) != LAYOUT_BYTES:
        failures.append(f"release {TARGET_TAG} does not ship the fixture layout at {e2e.LAYOUT_SOURCE}")
    unmapped = [row.source for row in LAYOUT_ROWS if not any(row.target_of(path=path) for path in target)]
    if unmapped:
        failures.append(f"release {TARGET_TAG}: the layout rows of {unmapped} map no file of it")
    unchanged = [source for source in ADOPTED_SOURCES if older.get(source) == target.get(source)]
    if unchanged:
        failures.append(f"release {TARGET_TAG} does not change {unchanged}")
    return failures


def project_failures(*, built: AdoptWorld) -> List[str]:
    """Each way the project `adopt` runs in is not the fixture's: no engine rows' file and no lock, the marker naming
    the older release's commit and tag, and the adopted files as `HELD_BEFORE_ADOPT`."""
    snapshots, failures = snapshot_failures(run=built.run, keys=(SNAPSHOT_BEFORE_ADOPT,))
    if not snapshots:
        return failures
    before = snapshots[0]
    held = sorted(path for path in (*engine_files(framework=built.framework), *e2e.LOCK_FILES) if path in before)
    if held:
        failures.append(f"the project holds {held} before adopt: an engine rows' file or a lock file")
    marker = before.get(MARKER_PATH)
    if marker != marker_bytes(framework=built.framework):
        failures.append(f"{MARKER_PATH} holds {marker!r}, not the older release's marker")
    wrong = {path: before.get(path) for path, data in HELD_BEFORE_ADOPT.items() if before.get(path) != data}
    if wrong:
        failures.append(f"before adopt these files do not hold the oracle's bytes: {wrong}")
    return failures


def with_new_parents(*, paths: Sequence[str], before: Mapping[str, Optional[bytes]]) -> List[str]:
    """`paths`, sorted, with each parent directory of one that `before` does not hold: a verb that writes a file into
    a directory the project lacks creates that directory, and a snapshot records each directory (`fx.collect`)."""
    found = set(paths)
    for path in paths:
        parent = PurePosixPath(path).parent
        while parent.parts and parent.as_posix() not in before:
            found.add(parent.as_posix())
            parent = parent.parent
    return sorted(found)


def adopted_failures(*, run: Any, framework: Any) -> List[str]:
    """`adopt`'s effect: exactly `ADOPT_CHANGED` and the new directories that hold them changed, the lock's members,
    reasons and checksum lines, and the settings."""
    snapshots, failures = snapshot_failures(run=run, keys=(SNAPSHOT_BEFORE_ADOPT, SNAPSHOT_AFTER_ADOPT))
    if failures:
        return failures
    before, after = snapshots
    changed = e2e.changed_paths(before=before, after=after)
    expected = with_new_parents(paths=ADOPT_CHANGED, before=before)
    if changed != expected:
        unexpected = e2e.difference(a=changed, b=expected)
        failures.append(f"adopt did not change exactly the lock files and the settings: {unexpected}")
    failures.extend(e2e.lock_failures(snapshot=after, expected=adopted_lock(framework=framework)))
    failures.extend(reason_failures(snapshot=after))
    failures.extend(digest_failures(snapshot=after, expected=adopted_digests(framework=framework), what="adopt"))
    failures.extend(settings_failures(snapshot=after, framework=framework))
    return failures


def test_adopt_records_the_lock_and_changes_no_file(world: LazyWorld) -> None:
    """AC-1 and AC-2 (design D1, D4, D7, D9): in the project made from the older release's files, with one local edit,
    the older release's marker and no engine rows' file, `adopt --release <target>` on `framework-update-<YYYYMMDD>`
    exits 0 and prints the settings lines, then one line per target path, sorted: `absent` for each engine file,
    `managed` for each sibling script and git hook, `merged`, the changed file and the older tag, and `project` and the
    edited file. It changes no path but the two lock files, `config/framework.json` and the `config` directory that
    holds them when the project had none; its lock records the target, each held path at its source path and class,
    the changed file's base `{"release": <older>}` and the edited file's reason, the changed file's checksum line at
    the digest of the file at adoption and the others at the target's; and the settings record `update.mode` `ask`
    and `update.source_url` the source."""
    e2e.assert_engine_present()
    built = world.result()
    run = built.run
    failures = repository_failures(framework=built.framework)
    failures.extend(release_failures(framework=built.framework))
    failures.extend(project_failures(built=built))
    lines = adopt_lines(framework=built.framework)
    failures.extend(e2e.lines_failures(run=run, key=STEP_ADOPT, status=e2e.EXIT_SUCCESS, lines=lines))
    failures.extend(adopted_failures(run=run, framework=built.framework))
    assert failures == [], report(failures=failures)


# --- AC-5: the first update after adopt -----------------------------------------------------------------------------


def plan_lines(*, framework: Any) -> List[str]:
    """`plan`'s output after `adopt` (D5, D6): `replace` for the changed file, unchanged since adoption, then `add`
    for each engine file, sorted; nothing for the edited `project` file, the unchanged sibling scripts or the unchanged
    git hooks."""
    added = sorted(engine_files(framework=framework))
    return [
        f"{e2e.REPLACE}{OUTPUT_SEPARATOR}{CHANGED_TARGET}",
        *(f"{e2e.ADD}{OUTPUT_SEPARATOR}{path}" for path in added),
    ]


def test_plan_after_adopt_runs_from_the_lock(world: LazyWorld) -> None:
    """AC-5 (design D5, D13): with the adopted lock merged and no further adoption step, `plan --release <target>` with
    this checkout's entry script in the clean `framework-update-<target>` worktree exits 0 and prints exactly
    `replace` for the changed file and `add` for each engine file; it names neither the edited file nor a sibling
    script nor a git hook."""
    e2e.assert_engine_present()
    built = world.result()
    lines = plan_lines(framework=built.framework)
    failures = e2e.lines_failures(run=built.run, key=STEP_PLAN, status=e2e.EXIT_SUCCESS, lines=lines)
    assert failures == [], report(failures=failures)


def applied_lock_failures(*, after: Mapping[str, Optional[bytes]], framework: Any) -> List[str]:
    """The lock `apply` wrote (D6, AC-5): no `bases` member; the target, no group, every target path at its source
    path, nothing left to merge; `APPLIED_CLASSES`; and the changed file's checksum line at the target's digest."""
    document, problem = e2e.lock_document(data=after.get(e2e.LOCK_PATH))
    if document is None:
        return [problem]
    failures: List[str] = []
    if FIELD_BASES in document:
        failures.append(f"the lock apply wrote holds {FIELD_BASES} {document[FIELD_BASES]!r} (AC-5)")
    files = {**recorded_files(framework=framework), **engine_files(framework=framework)}
    expected = {
        e2e.FIELD_RELEASE_TAG: TARGET_TAG,
        e2e.FIELD_GROUPS: [],
        e2e.FIELD_FILES: source_records(files=files),
        e2e.FIELD_LEFT_TO_MERGE: [],
    }
    failures.extend(e2e.lock_failures(snapshot=after, expected=expected))
    classes = document.get(FIELD_CLASSES)
    found = {path: classes.get(path) for path in APPLIED_CLASSES} if isinstance(classes, dict) else classes
    if found != dict(APPLIED_CLASSES):
        failures.append(f"the lock apply wrote gives the classes {found!r}, not {dict(APPLIED_CLASSES)!r}")
    digest = e2e.recorded_digests(snapshot=after).get(CHANGED_TARGET)
    if digest != e2e.sha256_hex(data=CHANGED_AT_TARGET):
        failures.append(f"{e2e.CHECKSUM_PATH} records {CHANGED_TARGET} at {digest}, not at the target's digest")
    return failures


def applied_failures(*, run: Any, framework: Any) -> List[str]:
    """`apply`'s effect: exactly the planned paths and the lock files changed, each engine file the target's bytes,
    `APPLIED`, and the lock it wrote."""
    snapshots, failures = snapshot_failures(run=run, keys=(SNAPSHOT_BEFORE_APPLY, SNAPSHOT_AFTER_APPLY))
    if failures:
        return failures
    before, after = snapshots
    engine = engine_files(framework=framework)
    expected = with_new_parents(paths=sorted({CHANGED_TARGET, *engine, *e2e.LOCK_FILES}), before=before)
    changed = e2e.changed_paths(before=before, after=after)
    if changed != expected:
        unplanned = e2e.difference(a=changed, b=expected)
        failures.append(f"apply did not change exactly the planned paths and the lock: {unplanned}")
    held = {**{path: content for path, (_, content) in engine.items()}, **APPLIED}
    wrong = sorted(path for path, data in held.items() if after.get(path) != data)
    if wrong:
        failures.append(f"after apply these files do not hold the oracle's bytes: {wrong}")
    failures.extend(applied_lock_failures(after=after, framework=framework))
    return failures


def test_apply_after_adopt_writes_a_lock_without_bases(world: LazyWorld) -> None:
    """AC-5 (design D6): `apply --release <target>` with this checkout's entry script exits 0 and prints no `conflict`
    line; it changes exactly the changed file, the engine files and the lock files; the changed file holds the target
    release's bytes, each engine file the target's, the edited file its own; and the lock it writes holds no `bases`,
    records every target path, the changed file at the target's class and digest and the edited file `project`."""
    e2e.assert_engine_present()
    built = world.result()
    run = built.run
    failures = e2e.lines_failures(run=run, key=STEP_APPLY, status=e2e.EXIT_SUCCESS, lines=())
    failures.extend(applied_failures(run=run, framework=built.framework))
    assert failures == [], report(failures=failures)


def test_verify_offline_with_the_installed_engine(world: LazyWorld) -> None:
    """AC-5 (design D13): `verify --offline` with the `scripts/framework_install.py` that `apply` installed exits 0 and
    names nothing: every recorded file holds its digest, and the edited file is the project's."""
    e2e.assert_engine_present()
    built = world.result()
    failures = e2e.entries_failures(run=built.run, key=STEP_VERIFY, status=e2e.EXIT_SUCCESS, entries=())
    assert failures == [], report(failures=failures)


# --- UB-2: in the temporary directory, this checkout unchanged ------------------------------------------------------


def containment_failures(*, built: AdoptWorld) -> List[str]:
    """Every repository, worktree and the cache lie in the world's root under pytest's temporary directory, the cache
    holds a repository, the source is the bare repository's file URL and the project's `origin` was never created."""
    run = built.run
    root = built.root.resolve()
    framework = built.framework
    cache = run.root / e2e.GIT_DIR_NAME / e2e.CACHE_DIR_NAME
    paths = (framework.work, framework.bare, run.root, run.worktree, built.adopt_worktree, cache)
    failures = [f"{path} is not under {root}" for path in paths if root not in path.resolve().parents]
    if not cache.is_dir() or not any(cache.iterdir()):
        failures.append(f"{cache} holds no cache: the engine kept no cache in the project's git directory")
    if built.basetemp.resolve() not in root.parents:
        failures.append(f"{root} is not under pytest's temporary directory {built.basetemp}")
    if framework.url != framework.bare.as_uri() or not framework.url.startswith(FILE_SCHEME):
        failures.append(f"the source {framework.url} is not the bare repository's file URL")
    if run.origin.exists():
        failures.append(f"{run.origin} exists: something created the project's origin")
    return failures


def credential_failures(*, built: AdoptWorld) -> List[str]:
    """No credential path in the project or either worktree."""
    run = built.run
    bases = (run.root, run.worktree, built.adopt_worktree)
    found = [path for base in bases if base.is_dir() for path in base.rglob(pattern=e2e.CREDENTIALS_DIR_NAME)]
    return [f"credential paths exist: {found}"] if found else []


def test_repositories_in_tmp_checkout_unchanged(world: LazyWorld) -> None:
    """UB-2: every repository, worktree and the cache lie in pytest's temporary directory, the source is a file URL,
    no `origin` was reached, no credential file exists, no step printed the source or a traceback, the sequence ran to
    its last step, and `git status --porcelain -- .claude .kiro config` of this checkout is the same after the run as
    before it."""
    e2e.assert_engine_present()
    built = world.result()
    run = built.run
    failures = containment_failures(built=built)
    failures.extend(credential_failures(built=built))
    if run.problem is not None or STEP_VERIFY not in run.steps:
        failures.append(f"the sequence did not run to {STEP_VERIFY!r}: {run.problem}")
    failures.extend(e2e.hygiene_failures(run=run, built=built))
    if built.checkout_after != built.checkout_before:
        failures.append(
            f"this checkout's .claude, .kiro and config changed: before {built.checkout_before!r}, "
            f"after {built.checkout_after!r}"
        )
    assert failures == [], report(failures=failures)
