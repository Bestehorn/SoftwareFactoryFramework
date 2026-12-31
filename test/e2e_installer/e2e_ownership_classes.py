"""End-to-end check of the ownership classes, the three-way merge, the structured union and the framework paths gate
through the shipped scripts (issue #170, ``tasks.md`` task F.1; AC-10.1 to AC-10.5; design D15).

``test/e2e_installer/pytest.ini`` collects this module beside ``e2e_installer.py``, which it leaves unchanged; the
default collection never does. It loads ``e2e_installer.py`` and ``src/payload/test/framework_installer_fixtures.py``
by path, as ``e2e_installer.py`` loads its helpers, and reuses ``FixtureGit``, ``checkout_files``, ``run_step``,
``project_snapshot`` and ``checkout_status`` from it. The engine is never imported here: every verb, and the hook
dispatcher, runs as a child ``sys.executable``. Everything is local: git only, no network, no credential, no human step.

* The framework (D15). This checkout's tracked files of ``clients/``, ``src/``, ``templates/`` and ``prompts/`` with
  the fixture's own ``layout.json``: the engine rows of ``e2e_installer.FIXTURE_ROWS`` (entry script, engine package,
  sibling scripts), its git hooks row to ``.githooks/``, which the setup step that ``install`` and ``apply`` run needs
  (issue #209 design C3, UB-8), and ``src/hooks/`` to ``.claude/hooks/``, plus one exact row per class file
  (``CLASS_ROWS``): the
  files ``managed.md`` and ``owned.md`` with no class, ``merged.md`` (``merged``) and ``seeded.md`` (``seeded``), each
  from ``installer-classes/<name>`` of the release's templates directory to ``docs/installer-classes/<name>``, and the
  Kiro agent ``installer-classes-agent.json`` of ``clients/kiro/agents/`` to ``.kiro/agents/`` (``tolerant``); the
  ``structured`` member names ``.gitignore`` from ``installer-classes/gitignore`` of the templates directory. Every
  such path is joined from an existing directory and a name, so ``test/test_layout.py`` finds no literal path that
  does not exist. ``OLDER_TAG`` adds the class files (``OLDER_ADDITIONS``); ``NEWER_TAG`` changes every one of them,
  the merged file in its last paragraph only, and its structured source drops ``installer-classes-dropped/`` and adds
  ``installer-classes-added/`` (``NEWER_CHANGES``). Both tags are on ``main`` of a bare ``framework.git``.
* The project. A git repository holding ``.claude/`` and ``.kiro/`` with an ``origin`` at a missing path and a
  committed ``.gitignore`` of ``__pycache__/`` (``e2e_installer.build_project``).

The steps (``ClassesSequence``), each verb after ``install`` run with the installed ``scripts/framework_install.py``:

1. ``install --release <older>``, then a commit on ``main``;
2. ``git worktree add -b framework-update-<older>``, then ``apply --release <older>`` there, which an equal tag allows
   (#168 AC-4.3), so the structured file enters the lock;
3. the commit there, and ``git merge --ff-only`` of that branch into ``main``;
4. on ``main``: the managed file edited, the merged file's first paragraph edited, the project line
   ``installer-classes-project/`` added to ``.gitignore``, the seeded file edited, ``own docs/installer-classes/owned.md
   --reason kept`` and then that file edited, the agent rewritten as Kiro CLI rewrites it with its ``.json.bak``
   holding the locked bytes; then a commit;
5. ``git worktree add -b framework-update-<newer>``, then ``plan``, ``apply`` and ``verify --offline`` there;
6. the project root's ``.claude/hooks/hooks.py pre-tool-use`` twice with a ``Write`` payload whose absolute
   ``file_path`` is the managed file: first the root's copy (on ``main``), then the update worktree's copy, so one
   dispatcher judging both shows that the target's worktree decides (AC-8.2).

The oracles are this module's literals (D15): ``PLAN_LINES``; the bytes ``APPLIED`` of each class file after
``apply`` and the entry lines ``GITIGNORE_LINES`` of ``.gitignore``; the class records ``CLASSES``, ``REASONS`` and
the framework entries before and after the update; exit 0 of ``verify --offline``; exit 2 with standard error naming
the path and ``own`` for the first hook call, exit 0 for the second; and this checkout's ``checkout_status`` unchanged.

Rows: ``test_fixture_repositories`` (AC-10.1), ``test_lock_records_every_class_before_the_update`` (AC-10.2, AC-1.1),
``test_plan_names_each_class_by_its_rule`` (AC-10.3), ``test_apply_and_verify_by_class`` (AC-10.3, AC-1.1, AC-2.1,
AC-3.2, AC-4.1, AC-5.1, AC-5.2, AC-6.1), ``test_gate_judges_by_the_target_worktree`` (AC-10.4, AC-8.2 to AC-8.5, UB-1)
and ``test_repositories_in_tmp_checkout_unchanged`` (AC-10.5).

Run: ``python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`` (CI's ``installer-e2e`` job, on Ubuntu
and Windows). Needs git on PATH; no network.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, Dict, FrozenSet, List, Mapping, Optional, Sequence, Tuple

import pytest

# --- The helper modules, loaded by path -----------------------------------------------------------------------------
CHECKOUT = Path(__file__).resolve().parents[2]
E2E_INSTALLER_PATH = Path(__file__).resolve().parent / "e2e_installer.py"
#: The `sys.modules` key of the installer's end-to-end module, distinct from the name a collection gives it.
E2E_INSTALLER_MODULE = "e2e_installer_for_the_ownership_classes_e2e"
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

# --- Tags and branches (design D15; project.BRANCH_PREFIX) ----------------------------------------------------------
OLDER_TAG = "v2000.02.01"
NEWER_TAG = "v2000.02.02"
TAGS: Tuple[str, ...] = (OLDER_TAG, NEWER_TAG)
UPDATE_BRANCH_PREFIX = "framework-update-"
FIRST_UPDATE_BRANCH = f"{UPDATE_BRANCH_PREFIX}{OLDER_TAG}"
UPDATE_BRANCH = f"{UPDATE_BRANCH_PREFIX}{NEWER_TAG}"

# --- The verbs and what they print (design D5, D6, D9) --------------------------------------------------------------
VERB_OWN = "own"
OPTION_REASON = "--reason"
OWN_REASON = "kept"
MERGE = "merge"
EXIT_BLOCKED = 2

# --- The lock's class records (design D1) ---------------------------------------------------------------------------
FIELD_CLASSES = "classes"
FIELD_REASONS = "reasons"
FIELD_FRAMEWORK_ENTRIES = "framework_entries"

# --- The class files: release paths joined from an existing directory and a name (test/test_layout.py) -------------
CLASSES_DIR_NAME = "installer-classes"
CLASSES_SOURCE = f"{fx.TEMPLATES_PREFIX}{CLASSES_DIR_NAME}/"
CLASSES_TARGET = f"{e2e.DOCS_TARGET}{CLASSES_DIR_NAME}/"
MANAGED_NAME = "managed.md"
OWNED_NAME = "owned.md"
MERGED_NAME = "merged.md"
SEEDED_NAME = "seeded.md"
GITIGNORE_SOURCE_NAME = "gitignore"
AGENT_NAME = "installer-classes-agent.json"
BACKUP_SUFFIX = ".bak"
MANAGED_SOURCE = f"{CLASSES_SOURCE}{MANAGED_NAME}"
OWNED_SOURCE = f"{CLASSES_SOURCE}{OWNED_NAME}"
MERGED_SOURCE = f"{CLASSES_SOURCE}{MERGED_NAME}"
SEEDED_SOURCE = f"{CLASSES_SOURCE}{SEEDED_NAME}"
GITIGNORE_SOURCE = f"{CLASSES_SOURCE}{GITIGNORE_SOURCE_NAME}"
AGENT_SOURCE = f"{e2e.KIRO_AGENTS_SOURCE}{AGENT_NAME}"
MANAGED_TARGET = f"{CLASSES_TARGET}{MANAGED_NAME}"
OWNED_TARGET = f"{CLASSES_TARGET}{OWNED_NAME}"
MERGED_TARGET = f"{CLASSES_TARGET}{MERGED_NAME}"
SEEDED_TARGET = f"{CLASSES_TARGET}{SEEDED_NAME}"
AGENT_TARGET = f"{e2e.KIRO_AGENTS_TARGET}{AGENT_NAME}"
AGENT_BACKUP_TARGET = f"{AGENT_TARGET}{BACKUP_SUFFIX}"
GITIGNORE_TARGET = fx.GITIGNORE

# --- Their contents -------------------------------------------------------------------------------------------------
MANAGED_OLDER = b"# A managed file\n\nolder\n"
MANAGED_NEWER = b"# A managed file\n\nnewer\n"
MANAGED_EDITED = b"# A managed file\n\nolder\nA hand edit on main\n"
OWNED_OLDER = b"# A file the project owns\n\nolder\n"
OWNED_NEWER = b"# A file the project owns\n\nnewer\n"
OWNED_EDITED = b"# A file the project owns\n\nolder\nThe project's own words\n"
SEEDED_OLDER = b"# A seeded file\n\nolder\n"
SEEDED_NEWER = b"# A seeded file\n\nnewer\n"
SEEDED_EDITED = b"# A seeded file\n\nthe project's own content\n"
#: The merged file: three paragraphs, each two lines from the next, so an edit of the first and one of the last merge
#: without a conflict (design D6).
MERGED_HEADING = b"# A merged file\n\n"
MERGED_FIRST_RELEASE = b"The first paragraph, as the release words it.\n\n"
MERGED_FIRST_PROJECT = b"The first paragraph, as the project words it.\n\n"
MERGED_MIDDLE = b"The middle paragraph, as the release words it.\n\n"
MERGED_LAST_OLDER = b"The last paragraph, as the older release words it.\n"
MERGED_LAST_NEWER = b"The last paragraph, as the newer release words it.\n"
MERGED_OLDER = MERGED_HEADING + MERGED_FIRST_RELEASE + MERGED_MIDDLE + MERGED_LAST_OLDER
MERGED_NEWER = MERGED_HEADING + MERGED_FIRST_RELEASE + MERGED_MIDDLE + MERGED_LAST_NEWER
MERGED_EDITED = MERGED_HEADING + MERGED_FIRST_PROJECT + MERGED_MIDDLE + MERGED_LAST_OLDER
#: Both edits: the project's first paragraph and the newer release's last (AC-3.2).
MERGED_BOTH = MERGED_HEADING + MERGED_FIRST_PROJECT + MERGED_MIDDLE + MERGED_LAST_NEWER
AGENT_OLDER = b'{"name": "installer-classes-agent", "description": "older"}\n'
AGENT_NEWER = b'{"name": "installer-classes-agent", "description": "newer"}\n'
#: The descriptor as Kiro CLI rewrites it on an upgrade: reformatted, a member added; its backup holds the locked
#: bytes (design D8).
AGENT_KIRO_REWRITE = b'{\n  "name": "installer-classes-agent",\n  "description": "older",\n  "version": 3\n}\n'
#: The `.gitignore` entry lines (design D4 `LineFormat`).
PYCACHE_LINE = "__pycache__/"
DROPPED_LINE = "installer-classes-dropped/"
ADDED_LINE = "installer-classes-added/"
PROJECT_LINE = "installer-classes-project/"
GITIGNORE_COMMENT = "#"
GITIGNORE_OLDER = f"{DROPPED_LINE}{LINE_FEED}".encode(encoding=TEXT_ENCODING)
GITIGNORE_NEWER = f"{ADDED_LINE}{LINE_FEED}".encode(encoding=TEXT_ENCODING)
PROJECT_ENTRY = f"{PROJECT_LINE}{LINE_FEED}".encode(encoding=TEXT_ENCODING)
#: The project's committed `.gitignore` before install (`e2e_installer.build_project`).
PYCACHE_ENTRY = f"{PYCACHE_LINE}{LINE_FEED}".encode(encoding=TEXT_ENCODING)
#: The entry lines of `.gitignore` after `apply` (AC-4.1): the project's kept in place, the dropped framework entry
#: gone, the target's appended.
GITIGNORE_LINES: Tuple[str, ...] = (PYCACHE_LINE, PROJECT_LINE, ADDED_LINE)

#: What `OLDER_TAG` adds to this checkout's files, and what `NEWER_TAG` changes in it.
OLDER_ADDITIONS: Mapping[str, Optional[bytes]] = MappingProxyType(
    {
        MANAGED_SOURCE: MANAGED_OLDER,
        OWNED_SOURCE: OWNED_OLDER,
        MERGED_SOURCE: MERGED_OLDER,
        SEEDED_SOURCE: SEEDED_OLDER,
        AGENT_SOURCE: AGENT_OLDER,
        GITIGNORE_SOURCE: GITIGNORE_OLDER,
    }
)
NEWER_CHANGES: Mapping[str, Optional[bytes]] = MappingProxyType(
    {
        MANAGED_SOURCE: MANAGED_NEWER,
        OWNED_SOURCE: OWNED_NEWER,
        MERGED_SOURCE: MERGED_NEWER,
        SEEDED_SOURCE: SEEDED_NEWER,
        AGENT_SOURCE: AGENT_NEWER,
        GITIGNORE_SOURCE: GITIGNORE_NEWER,
    }
)
#: The class files' sources (the structured source is no row's).
CLASS_FILE_SOURCES: Tuple[str, ...] = (MANAGED_SOURCE, OWNED_SOURCE, MERGED_SOURCE, SEEDED_SOURCE, AGENT_SOURCE)

# --- The fixture layout (design D2, D3, D15) ------------------------------------------------------------------------


@dataclass(frozen=True)
class ClassedRow(e2e.FixtureRow):
    """A row of the fixture's `layout.json` that may give a class (design D2): `file_class`, none for a row that gives
    no class (`managed`)."""

    file_class: Optional[str] = None

    def document(self) -> Dict[str, Any]:
        """The row as `layout.json` holds it, with its `class` member when it gives one."""
        row: Dict[str, Any] = super().document()
        if self.file_class is not None:
            row[fx.FIELD_CLASS] = self.file_class
        return row


#: The engine rows of `e2e_installer.FIXTURE_ROWS` (entry script, engine package, sibling scripts), the git hooks row,
#: whose `.githooks/` the setup step `install` and `apply` run needs (issue #209 design C3, UB-8), and the hooks row.
ENGINE_SOURCES: FrozenSet[str] = frozenset(
    {
        e2e.ENTRY_SOURCE,
        e2e.ENGINE_SOURCE,
        *(f"{e2e.SCRIPTS_SOURCE}{name}" for name in e2e.SIBLING_SCRIPTS),
        e2e.GITHOOKS_SOURCE,
        e2e.HOOKS_SOURCE,
    }
)
ENGINE_ROWS: Tuple[Any, ...] = tuple(row for row in e2e.FIXTURE_ROWS if row.source in ENGINE_SOURCES)
CLASS_ROWS: Tuple[ClassedRow, ...] = (
    ClassedRow(source=MANAGED_SOURCE, target=MANAGED_TARGET, tree=fx.TREE_SHARED),
    ClassedRow(source=OWNED_SOURCE, target=OWNED_TARGET, tree=fx.TREE_SHARED),
    ClassedRow(source=MERGED_SOURCE, target=MERGED_TARGET, tree=fx.TREE_SHARED, file_class=fx.CLASS_MERGED),
    ClassedRow(source=SEEDED_SOURCE, target=SEEDED_TARGET, tree=fx.TREE_SHARED, file_class=fx.CLASS_SEEDED),
    ClassedRow(source=AGENT_SOURCE, target=AGENT_TARGET, tree=fx.TREE_KIRO, file_class=fx.CLASS_TOLERANT),
)
LAYOUT_ROWS: Tuple[Any, ...] = (*ENGINE_ROWS, *CLASS_ROWS)
STRUCTURED_ITEMS: Tuple[Mapping[str, str], ...] = (
    MappingProxyType({fx.FIELD_TARGET: GITIGNORE_TARGET, fx.FIELD_SOURCE: GITIGNORE_SOURCE}),
)
LAYOUT_BYTES: bytes = fx.layout_bytes(
    layout={
        fx.FIELD_FORMAT: fx.LAYOUT_FORMAT_VALUE,
        fx.FIELD_REWRITES: {},
        fx.FIELD_ROWS: [row.document() for row in LAYOUT_ROWS],
        fx.FIELD_STRUCTURED: [dict(item) for item in STRUCTURED_ITEMS],
    }
)
#: The row classes AC-10.1 asks one file each of.
ROW_CLASSES: Tuple[str, ...] = (fx.CLASS_MANAGED, fx.CLASS_MERGED, fx.CLASS_SEEDED, fx.CLASS_TOLERANT)

# --- The oracles (design D15) ---------------------------------------------------------------------------------------
#: `plan --release <newer>` in the update worktree (design D5): the restored agent `replace`, the structured file and
#: the merged file `merge`, the edited managed file `changed since install`; the seeded and the owned file unnamed.
PLAN_LINES: Tuple[str, ...] = (
    f"{e2e.REPLACE}{e2e.PLAN_SEPARATOR}{AGENT_TARGET}",
    f"{MERGE}{e2e.PLAN_SEPARATOR}{GITIGNORE_TARGET}",
    f"{MERGE}{e2e.PLAN_SEPARATOR}{MERGED_TARGET}",
    f"{e2e.CHANGED_SINCE_INSTALL}{e2e.PLAN_SEPARATOR}{MANAGED_TARGET}",
)
#: Each class file's bytes after `apply` (AC-10.3).
APPLIED: Mapping[str, bytes] = MappingProxyType(
    {
        MANAGED_TARGET: MANAGED_EDITED,
        MERGED_TARGET: MERGED_BOTH,
        SEEDED_TARGET: SEEDED_EDITED,
        OWNED_TARGET: OWNED_EDITED,
        AGENT_TARGET: AGENT_NEWER,
        AGENT_BACKUP_TARGET: AGENT_OLDER,
    }
)
#: The paths `apply` changes in the update worktree: the plan's written paths and the two lock files.
APPLY_CHANGED: Tuple[str, ...] = tuple(sorted({AGENT_TARGET, GITIGNORE_TARGET, MERGED_TARGET, *e2e.LOCK_FILES}))
#: The class each class file and the structured file has in the lock before the update and after it (AC-1.2).
CLASSES: Mapping[str, str] = MappingProxyType(
    {
        MANAGED_TARGET: fx.CLASS_MANAGED,
        OWNED_TARGET: fx.CLASS_PROJECT,
        MERGED_TARGET: fx.CLASS_MERGED,
        SEEDED_TARGET: fx.CLASS_SEEDED,
        AGENT_TARGET: fx.CLASS_TOLERANT,
        GITIGNORE_TARGET: fx.CLASS_STRUCTURED,
    }
)
REASONS: Mapping[str, str] = MappingProxyType({OWNED_TARGET: OWN_REASON})
#: The framework's own entries of the structured file the lock records: the older release's, then the newer's.
ENTRIES_BEFORE: Mapping[str, List[List[str]]] = MappingProxyType({GITIGNORE_TARGET: [[DROPPED_LINE]]})
ENTRIES_AFTER: Mapping[str, List[List[str]]] = MappingProxyType({GITIGNORE_TARGET: [[ADDED_LINE]]})

# --- The hook dispatcher (design D12, D15 step 6) -------------------------------------------------------------------
DISPATCHER = f"{e2e.CLAUDE_HOOKS_TARGET}hooks.py"
PRE_TOOL_USE = "pre-tool-use"
PRE_TOOL_USE_NAME = "PreToolUse"
WRITE_TOOL = "Write"
PAYLOAD_EVENT_NAME = "hook_event_name"
PAYLOAD_CWD = "cwd"
PAYLOAD_TOOL_NAME = "tool_name"
PAYLOAD_TOOL_INPUT = "tool_input"
PAYLOAD_FILE_PATH = "file_path"
PAYLOAD_CONTENT = "content"
WRITTEN_CONTENT = "A hand edit through a write tool\n"
GATE_NAME = "framework-paths"
#: The `own` route the refusal names (AC-8.4).
OWN_ROUTE = "own {path} --reason"

# --- The fixture's directories, git calls and records ---------------------------------------------------------------
SCENARIO_DIR_NAME = "installer-classes-e2e"
PROJECT_SPEC = e2e.ProjectSpec(
    name="classes", trees=(fx.TREE_CLAUDE, fx.TREE_KIRO), groups=(), source_from_settings=False
)
FIRST_WORKTREE_SUFFIX = "-first-update"
MERGE_FF_ONLY: Tuple[str, ...] = ("merge", "--quiet", "--ff-only")
FIRST_UPDATE_COMMIT = "Record the framework entries of release {tag}"
EDIT_COMMIT = "Edit one file of each class"
STEP_INSTALL = f"{e2e.VERB_INSTALL} {e2e.OPTION_RELEASE} {OLDER_TAG}"
STEP_FIRST_APPLY = f"{e2e.VERB_APPLY} {e2e.OPTION_RELEASE} {OLDER_TAG} on {FIRST_UPDATE_BRANCH}"
STEP_OWN = f"{VERB_OWN} {OWNED_TARGET} {OPTION_REASON} {OWN_REASON}"
STEP_PLAN = f"{e2e.VERB_PLAN} {e2e.OPTION_RELEASE} {NEWER_TAG}"
STEP_APPLY = f"{e2e.VERB_APPLY} {e2e.OPTION_RELEASE} {NEWER_TAG}"
STEP_VERIFY = "verify --offline after apply"
STEP_HOOK_ON_MAIN = "the dispatcher on the managed file of main"
STEP_HOOK_ON_UPDATE = "the dispatcher on the managed file of the update worktree"
SNAPSHOT_BEFORE_INSTALL = "the project before install"
SNAPSHOT_BEFORE_UPDATE = "main after the edits"
SNAPSHOT_BEFORE_APPLY = "the update worktree before apply"
SNAPSHOT_AFTER_APPLY = "the update worktree after apply"


def releases_of(*, base: Mapping[str, bytes]) -> List[Tuple[str, Dict[str, bytes]]]:
    """The releases of `main` in order: `base` with the fixture layout and the class files, then the newer delta."""
    collisions = sorted(set(base) & {*OLDER_ADDITIONS, *NEWER_CHANGES})
    assert not collisions, f"this checkout already holds the fixture's own release files {collisions}"
    older = e2e.changed_release(files={**base, e2e.LAYOUT_SOURCE: LAYOUT_BYTES}, changes=OLDER_ADDITIONS)
    newer = e2e.changed_release(files=older, changes=NEWER_CHANGES)
    return [(OLDER_TAG, older), (NEWER_TAG, newer)]


class ClassesFrameworkBuilder(e2e.FrameworkBuilder):
    """The fixture framework of design D15: each release committed and tagged on `main`, both pushed into the bare
    `framework.git`."""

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


def hook_step(*, root: Path, target: Path) -> Any:
    """`python .claude/hooks/hooks.py pre-tool-use` of the project at `root`, run from `root` with a `Write` payload
    whose absolute `file_path` is `target` on its standard input (design D15 step 6)."""
    assert (root / DISPATCHER).is_file(), f"{root / DISPATCHER} is not a file: install did not write the dispatcher"
    payload = json.dumps(
        obj={
            PAYLOAD_EVENT_NAME: PRE_TOOL_USE_NAME,
            PAYLOAD_CWD: str(root),
            PAYLOAD_TOOL_NAME: WRITE_TOOL,
            PAYLOAD_TOOL_INPUT: {PAYLOAD_FILE_PATH: str(target), PAYLOAD_CONTENT: WRITTEN_CONTENT},
        }
    )
    argv = (sys.executable, DISPATCHER, PRE_TOOL_USE)
    completed = e2e.update_e2e.run_bounded(argv=list(argv), cwd=root, stdin_text=payload)
    return e2e.Step(argv=argv, cwd=root, status=completed.returncode, output=completed.stdout, log=completed.stderr)


class ClassesSequence(e2e.ProjectSequence):
    """Design D15's steps 1 to 6 for the project, recorded in its `ProjectRun`; a failed fixture git call or a missing
    installed script stops the sequence and is recorded as the run's `problem`."""

    def __init__(self, *, run: Any, git: Any, framework: Any, first_worktree: Path) -> None:
        super().__init__(run=run, git=git, framework=framework)
        self.first_worktree = first_worktree

    def run_all(self) -> None:
        try:
            self.install_older()
            self.first_update()
            self.edit_each_class()
            self.update()
            self.hook_calls()
        except AssertionError as error:
            self.run.problem = str(error)

    def commit(self, *, cwd: Path, message: str) -> None:
        """Every change in `cwd` committed, an empty commit when there is none, so a step that wrote nothing does not
        stop the sequence; the rows judge what each step wrote."""
        self.git.add_all(cwd=cwd)
        self.git.git(cwd=cwd, args=[*fx.COMMIT, message])

    def install_older(self) -> None:
        """Step 1: `install --release <older>` with this checkout's entry script, then a commit on `main`."""
        run = self.run
        run.snapshots[SNAPSHOT_BEFORE_INSTALL] = e2e.project_snapshot(root=run.root)
        arguments = (e2e.VERB_INSTALL, e2e.OPTION_RELEASE, OLDER_TAG, e2e.OPTION_SOURCE, self.framework.url)
        self.engine(key=STEP_INSTALL, where=run.root, arguments=arguments, script=str(e2e.ENTRY_SCRIPT))
        self.commit(cwd=run.root, message=e2e.INSTALL_COMMIT.format(tag=OLDER_TAG))

    def first_update(self) -> None:
        """Steps 2 and 3: `apply --release <older>` on `framework-update-<older>`, its commit, and the fast-forward of
        `main` to it."""
        root = self.run.root
        self.git.git(cwd=root, args=[*e2e.WORKTREE_ADD, FIRST_UPDATE_BRANCH, self.first_worktree.as_posix()])
        arguments = self.release_arguments(verb=e2e.VERB_APPLY, tag=OLDER_TAG)
        self.engine(key=STEP_FIRST_APPLY, where=self.first_worktree, arguments=arguments)
        self.commit(cwd=self.first_worktree, message=FIRST_UPDATE_COMMIT.format(tag=OLDER_TAG))
        self.git.git(cwd=root, args=[*MERGE_FF_ONLY, FIRST_UPDATE_BRANCH])

    def edit_each_class(self) -> None:
        """Step 4 on `main` (AC-10.2), then a commit."""
        root = self.run.root
        fx.write_bytes(path=root / MANAGED_TARGET, data=MANAGED_EDITED)
        fx.write_bytes(path=root / MERGED_TARGET, data=MERGED_EDITED)
        gitignore = root / GITIGNORE_TARGET
        fx.write_bytes(path=gitignore, data=gitignore.read_bytes() + PROJECT_ENTRY)
        fx.write_bytes(path=root / SEEDED_TARGET, data=SEEDED_EDITED)
        self.engine(key=STEP_OWN, where=root, arguments=(VERB_OWN, OWNED_TARGET, OPTION_REASON, OWN_REASON))
        fx.write_bytes(path=root / OWNED_TARGET, data=OWNED_EDITED)
        fx.write_bytes(path=root / AGENT_BACKUP_TARGET, data=AGENT_OLDER)
        fx.write_bytes(path=root / AGENT_TARGET, data=AGENT_KIRO_REWRITE)
        self.commit(cwd=root, message=EDIT_COMMIT)
        self.run.snapshots[SNAPSHOT_BEFORE_UPDATE] = e2e.project_snapshot(root=root)

    def update(self) -> None:
        """Step 5: `plan`, `apply` and `verify --offline` in a new worktree on `framework-update-<newer>`."""
        run = self.run
        self.git.git(cwd=run.root, args=[*e2e.WORKTREE_ADD, UPDATE_BRANCH, run.worktree.as_posix()])
        plan = self.release_arguments(verb=e2e.VERB_PLAN, tag=NEWER_TAG)
        self.engine(key=STEP_PLAN, where=run.worktree, arguments=plan)
        run.snapshots[SNAPSHOT_BEFORE_APPLY] = e2e.project_snapshot(root=run.worktree)
        apply = self.release_arguments(verb=e2e.VERB_APPLY, tag=NEWER_TAG)
        self.engine(key=STEP_APPLY, where=run.worktree, arguments=apply)
        run.snapshots[SNAPSHOT_AFTER_APPLY] = e2e.project_snapshot(root=run.worktree)
        self.engine(key=STEP_VERIFY, where=run.worktree, arguments=e2e.VERIFY_OFFLINE)

    def hook_calls(self) -> None:
        """Step 6: the root's dispatcher on the root's copy of the managed file, then on the update worktree's."""
        root = self.run.root
        self.run.steps[STEP_HOOK_ON_MAIN] = hook_step(root=root, target=root / MANAGED_TARGET)
        self.run.steps[STEP_HOOK_ON_UPDATE] = hook_step(root=root, target=self.run.worktree / MANAGED_TARGET)


# --- The world ------------------------------------------------------------------------------------------------------


@dataclass
class ClassesWorld:
    """The built world: its root under pytest's temporary directory, the framework, the project's run, its first
    update worktree, and this checkout's repository check before and after."""

    root: Path
    basetemp: Path
    framework: Any
    run: Any
    first_worktree: Path
    checkout_before: str
    checkout_after: str


def build_world(*, root: Path, basetemp: Path) -> ClassesWorld:
    """The framework and the project under `root`; while the entry script exists, the project's sequence."""
    checkout_before = e2e.checkout_status()
    git = e2e.FixtureGit(root=root)
    framework = ClassesFrameworkBuilder(root=root, git=git).build()
    run = e2e.build_project(root=root, spec=PROJECT_SPEC, git=git)
    first_worktree = root / f"{PROJECT_SPEC.name}{FIRST_WORKTREE_SUFFIX}"
    if e2e.ENTRY_SCRIPT.is_file():
        ClassesSequence(run=run, git=git, framework=framework, first_worktree=first_worktree).run_all()
    return ClassesWorld(
        root=root,
        basetemp=basetemp,
        framework=framework,
        run=run,
        first_worktree=first_worktree,
        checkout_before=checkout_before,
        checkout_after=e2e.checkout_status(),
    )


class LazyWorld:
    """The module's one `ClassesWorld`, built by the first test that asks for it, so a failure of the build fails that
    test on its own assertion; a later test gets the same failure without building again."""

    def __init__(self, *, factory: pytest.TempPathFactory) -> None:
        self.factory = factory
        self.built: Optional[ClassesWorld] = None
        self.failure: Optional[str] = None

    def result(self) -> ClassesWorld:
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


def class_record_failures(*, data: Optional[bytes], what: str, entries: Mapping[str, List[List[str]]]) -> List[str]:
    """Each way the lock JSON `data` does not record `CLASSES`, `REASONS` and `entries`, and does not hold exactly one
    class for each path it records (AC-1.1)."""
    document, problem = e2e.lock_document(data=data)
    if document is None:
        return [f"{what}: {problem}"]
    classes = document.get(FIELD_CLASSES)
    if not isinstance(classes, dict):
        return [f"{what}: {FIELD_CLASSES} is {classes!r}, not an object"]
    failures: List[str] = []
    wrong = {path: classes.get(path) for path, file_class in CLASSES.items() if classes.get(path) != file_class}
    if wrong:
        failures.append(f"{what}: the classes {wrong} are not {dict(CLASSES)}")
    files = document.get(e2e.FIELD_FILES)
    recorded_entries = document.get(FIELD_FRAMEWORK_ENTRIES)
    recorded = {
        *(files if isinstance(files, dict) else {}),
        *(recorded_entries if isinstance(recorded_entries, dict) else {}),
    }
    if set(classes) != recorded:
        unclassed = e2e.difference(a=classes, b=recorded)
        failures.append(f"{what}: the classes are not one per recorded path (AC-1.1): {unclassed}")
    if recorded_entries != dict(entries):
        failures.append(f"{what}: {FIELD_FRAMEWORK_ENTRIES} is {recorded_entries!r}, not {dict(entries)!r}")
    reasons = document.get(FIELD_REASONS)
    if reasons != dict(REASONS):
        failures.append(f"{what}: {FIELD_REASONS} is {reasons!r}, not {dict(REASONS)!r}")
    return failures


def entry_lines(*, data: Optional[bytes]) -> List[str]:
    """The entry lines of a `.gitignore`: every line that is not blank and no comment (design D4 `LineFormat`)."""
    text = (data or b"").decode(encoding=TEXT_ENCODING, errors="replace")
    return [line.rstrip() for line in text.splitlines() if line.strip() and not line.startswith(GITIGNORE_COMMENT)]


# --- AC-10.1: the repositories --------------------------------------------------------------------------------------


def layout_failures(*, framework: Any) -> List[str]:
    """Each way a release's `layout.json` is not D15's: one class file row of each of `ROW_CLASSES` (a row without a
    class is `managed`), the `structured` member naming `.gitignore` alone, and every row mapping a file of it."""
    failures: List[str] = []
    for tag in TAGS:
        files = framework.releases[tag]
        document = json.loads(s=files[e2e.LAYOUT_SOURCE].decode(encoding=TEXT_ENCODING))
        rows = [row for row in document[fx.FIELD_ROWS] if row[fx.FIELD_SOURCE] in CLASS_FILE_SOURCES]
        given = sorted({row.get(fx.FIELD_CLASS, fx.CLASS_MANAGED) for row in rows})
        if given != sorted(ROW_CLASSES) or len(rows) != len(CLASS_FILE_SOURCES):
            failures.append(f"release {tag}: the class file rows {rows} give the classes {given}, not {ROW_CLASSES}")
        structured = document.get(fx.FIELD_STRUCTURED)
        if structured != [dict(item) for item in STRUCTURED_ITEMS]:
            failures.append(f"release {tag}: {fx.FIELD_STRUCTURED} is {structured!r}, not {list(STRUCTURED_ITEMS)}")
        unmapped = [row.source for row in LAYOUT_ROWS if not any(row.target_of(path=path) for path in files)]
        if unmapped:
            failures.append(f"release {tag}: the layout rows of {unmapped} map no file of it")
    return failures


def delta_failures(*, framework: Any) -> List[str]:
    """Each class file the newer release does not change; the merged file changed elsewhere than in its last
    paragraph; and the structured source not dropping `installer-classes-dropped/` for `installer-classes-added/`."""
    older = framework.releases[OLDER_TAG]
    newer = framework.releases[NEWER_TAG]
    failures = [
        f"{source} is not changed by {NEWER_TAG}" for source in CLASS_FILE_SOURCES if older[source] == newer[source]
    ]
    older_lines = older[MERGED_SOURCE].splitlines()
    newer_lines = newer[MERGED_SOURCE].splitlines()
    if older_lines[:-1] != newer_lines[:-1] or older_lines[-1] == newer_lines[-1]:
        failures.append(f"{NEWER_TAG} changes {MERGED_SOURCE} elsewhere than in its last paragraph")
    held, kept = entry_lines(data=older[GITIGNORE_SOURCE]), entry_lines(data=newer[GITIGNORE_SOURCE])
    if DROPPED_LINE not in held or DROPPED_LINE in kept or ADDED_LINE in held or ADDED_LINE not in kept:
        failures.append(
            f"{GITIGNORE_SOURCE} holds {held} then {kept}: not {DROPPED_LINE} dropped and {ADDED_LINE} added"
        )
    return failures


def project_failures(*, run: Any) -> List[str]:
    """Each way the project is not D15's: its `origin` a missing path that any contact fails on, both trees present,
    and a committed `.gitignore` of `__pycache__/` before install."""
    failures: List[str] = []
    if run.origin_url != run.origin.as_posix() or run.origin.exists():
        failures.append(f"origin is {run.origin_url!r}, not the missing path {run.origin.as_posix()}")
    contact = run.origin_contact
    if contact is None or contact.returncode == e2e.GIT_SUCCESS:
        failures.append(f"git ls-remote origin did not fail: {contact}")
    absent = [fx.TREE_DIRS[tree] for tree in run.spec.trees if not (run.root / fx.TREE_DIRS[tree]).is_dir()]
    if absent:
        failures.append(f"the trees {absent} are not present")
    snapshots, missing = snapshot_failures(run=run, keys=(SNAPSHOT_BEFORE_INSTALL,))
    failures.extend(missing)
    if snapshots and snapshots[0].get(GITIGNORE_TARGET) != PYCACHE_ENTRY:
        failures.append(f"{GITIGNORE_TARGET} before install is {snapshots[0].get(GITIGNORE_TARGET)!r}")
    return failures


def test_fixture_repositories(world: LazyWorld) -> None:
    """AC-10.1: a bare framework repository whose `main` carries the older and the newer release, each tree the
    fixture's; a layout giving one class file each of `managed`, `merged`, `seeded` and `tolerant` and framework entries
    for `.gitignore`; the newer release changing every class file and dropping one framework entry for another; and a
    project with both trees whose `origin` any contact fails on."""
    built = world.result()
    framework = built.framework
    failures = [] if e2e.ENTRY_SCRIPT.is_file() else [e2e.MISSING_ENTRY_SCRIPT]
    if framework.bare_answer != e2e.TRUE:
        failures.append(f"{framework.bare} answers {framework.bare_answer!r} to rev-parse --is-bare-repository")
    refs = sorted(f"{e2e.TAGS_PREFIX}{tag}" for tag in TAGS)
    if framework.tags != refs or framework.tags_on_main != refs:
        failures.append(f"the bare repository holds {framework.tags}, {framework.tags_on_main} on main, not {refs}")
    for tag in TAGS:
        failures.extend(e2e.release_blob_failures(framework=framework, tag=tag))
    failures.extend(layout_failures(framework=framework))
    failures.extend(delta_failures(framework=framework))
    failures.extend(project_failures(run=built.run))
    assert failures == [], report(failures=failures)


# --- AC-10.2: the lock before the update ----------------------------------------------------------------------------


def test_lock_records_every_class_before_the_update(world: LazyWorld) -> None:
    """AC-10.2 with AC-1.1: `install`, the first `apply` and `own` exit 0, and after step 4 the lock on `main` records
    one class for each path, the class of each class file and `structured` for `.gitignore`, the reason of the owned
    file, and the older release's framework entry `installer-classes-dropped/`, which the newer release drops."""
    e2e.assert_engine_present()
    run = world.result().run
    failures: List[str] = []
    for key in (STEP_INSTALL, STEP_FIRST_APPLY, STEP_OWN):
        failures.extend(e2e.exit_failures(run=run, key=key, status=e2e.EXIT_SUCCESS))
    snapshots, missing = snapshot_failures(run=run, keys=(SNAPSHOT_BEFORE_UPDATE,))
    failures.extend(missing)
    if snapshots:
        before = snapshots[0]
        failures.extend(
            class_record_failures(data=before.get(e2e.LOCK_PATH), what="the lock on main", entries=ENTRIES_BEFORE)
        )
        lines = entry_lines(data=before.get(GITIGNORE_TARGET))
        if lines != [PYCACHE_LINE, DROPPED_LINE, PROJECT_LINE]:
            failures.append(f"{GITIGNORE_TARGET} on main holds the entries {lines}")
    assert failures == [], report(failures=failures)


# --- AC-10.3: plan, apply, verify -----------------------------------------------------------------------------------


def test_plan_names_each_class_by_its_rule(world: LazyWorld) -> None:
    """AC-10.3 (design D5): `plan --release <newer>` in the clean update worktree exits 0 and prints exactly
    `replace` for the restored agent, `merge` for `.gitignore` and the merged file, and `changed since install` for
    the edited managed file, in that order; the seeded and the owned file are in no category."""
    e2e.assert_engine_present()
    run = world.result().run
    failures = e2e.lines_failures(run=run, key=STEP_PLAN, status=e2e.EXIT_SUCCESS, lines=PLAN_LINES)
    assert failures == [], report(failures=failures)


def applied_failures(*, run: Any) -> List[str]:
    """`apply`'s effect: exactly `APPLY_CHANGED` changed, each class file's `APPLIED` bytes, the `.gitignore` entry
    lines `GITIGNORE_LINES`, and the new lock's class records, framework entries and `left_to_merge`."""
    snapshots, failures = snapshot_failures(run=run, keys=(SNAPSHOT_BEFORE_APPLY, SNAPSHOT_AFTER_APPLY))
    if failures:
        return failures
    before, after = snapshots
    changed = e2e.changed_paths(before=before, after=after)
    if changed != list(APPLY_CHANGED):
        unplanned = e2e.difference(a=changed, b=APPLY_CHANGED)
        failures.append(f"apply did not change exactly the planned paths and the lock: {unplanned}")
    wrong = {path: after.get(path) for path, data in APPLIED.items() if after.get(path) != data}
    if wrong:
        failures.append(f"after apply these files do not hold the oracle's bytes: {wrong}")
    lines = entry_lines(data=after.get(GITIGNORE_TARGET))
    if lines != list(GITIGNORE_LINES):
        failures.append(f"{GITIGNORE_TARGET} holds the entries {lines}, not {list(GITIGNORE_LINES)} (AC-4.1)")
    lock = after.get(e2e.LOCK_PATH)
    failures.extend(class_record_failures(data=lock, what="the lock apply wrote", entries=ENTRIES_AFTER))
    document, problem = e2e.lock_document(data=lock)
    listed = None if document is None else document.get(e2e.FIELD_LEFT_TO_MERGE)
    if listed != [MANAGED_TARGET]:
        failures.append(f"the lock lists {listed} left to merge, not [{MANAGED_TARGET!r}] (AC-2.1) {problem}".rstrip())
    return failures


def test_apply_and_verify_by_class(world: LazyWorld) -> None:
    """AC-10.3 with AC-1.1, AC-2.1, AC-3.2, AC-4.1, AC-5.1, AC-5.2 and AC-6.1: `apply` exits 0 and prints no
    `conflict` line; the managed, the seeded and the owned file are left as they were; the merged file holds both its
    own and the release's change; `.gitignore` keeps the project entry and loses the dropped one; the agent holds the
    newer release's bytes; the lock records the classes, the reason and the newer framework entry, the managed file
    left to merge; and `verify --offline` exits 0, listing only the managed file as left to merge."""
    e2e.assert_engine_present()
    run = world.result().run
    failures = e2e.lines_failures(run=run, key=STEP_APPLY, status=e2e.EXIT_SUCCESS, lines=())
    failures.extend(applied_failures(run=run))
    merge = [(e2e.WORD_LEFT_TO_MERGE, MANAGED_TARGET)]
    failures.extend(e2e.entries_failures(run=run, key=STEP_VERIFY, status=e2e.EXIT_SUCCESS, entries=merge))
    assert failures == [], report(failures=failures)


# --- AC-10.4: the gate ----------------------------------------------------------------------------------------------


def test_gate_judges_by_the_target_worktree(world: LazyWorld) -> None:
    """AC-10.4 with AC-8.2 to AC-8.5 and UB-1: the project root's dispatcher refuses a `Write` of the managed file in
    the root's worktree, on `main`, with exit 2 and standard error naming the path and the `own` route; and allows a
    `Write` of the same install path in the update worktree, on `framework-update-<newer>`, with exit 0."""
    e2e.assert_engine_present()
    run = world.result().run
    failures = e2e.exit_failures(run=run, key=STEP_HOOK_ON_MAIN, status=EXIT_BLOCKED)
    refused = run.steps.get(STEP_HOOK_ON_MAIN)
    if refused is not None:
        named = (GATE_NAME, MANAGED_TARGET, OWN_ROUTE.format(path=MANAGED_TARGET))
        unnamed = [text for text in named if text not in refused.log]
        if unnamed:
            failures.append(f"the refusal does not name {unnamed}: {refused.described()}")
    failures.extend(e2e.exit_failures(run=run, key=STEP_HOOK_ON_UPDATE, status=e2e.EXIT_SUCCESS))
    assert failures == [], report(failures=failures)


# --- AC-10.5: in the temporary directory, this checkout unchanged ---------------------------------------------------


def test_repositories_in_tmp_checkout_unchanged(world: LazyWorld) -> None:
    """AC-10.5: every repository and worktree lies in pytest's temporary directory, the source is a file URL, no
    `origin` was reached, no credential file exists, no step printed the source or a traceback, the sequence ran to
    its last step, and `git status --porcelain -- .claude .kiro config` of this checkout is the same after the run as
    before it."""
    e2e.assert_engine_present()
    built = world.result()
    run = built.run
    root = built.root.resolve()
    framework = built.framework
    paths = (framework.work, framework.bare, run.root, run.worktree, built.first_worktree)
    failures = [f"{path} is not under {root}" for path in paths if root not in path.resolve().parents]
    if built.basetemp.resolve() not in root.parents:
        failures.append(f"{root} is not under pytest's temporary directory {built.basetemp}")
    if framework.url != framework.bare.as_uri() or not framework.url.startswith("file:"):
        failures.append(f"the source {framework.url} is not the bare repository's file URL")
    if run.origin.exists():
        failures.append(f"{run.origin} exists: something created the project's origin")
    found = [
        path
        for base in (run.root, run.worktree, built.first_worktree)
        if base.is_dir()
        for path in base.rglob(pattern=e2e.CREDENTIALS_DIR_NAME)
    ]
    if found:
        failures.append(f"credential paths exist: {found}")
    if run.problem is not None or STEP_HOOK_ON_UPDATE not in run.steps:
        failures.append(f"the sequence did not run to {STEP_HOOK_ON_UPDATE!r}: {run.problem}")
    failures.extend(e2e.hygiene_failures(run=run, built=built))
    if built.checkout_after != built.checkout_before:
        failures.append(
            f"this checkout's .claude, .kiro and config changed: before {built.checkout_before!r}, "
            f"after {built.checkout_after!r}"
        )
    assert failures == [], report(failures=failures)
