"""End-to-end check of the installer engine through its command line (issue #168, ``tasks.md`` task F.2; AC-2.3,
AC-3.5, AC-11.1, AC-11.2, AC-11.3, AC-11.5; design D15, § Testing Strategy "End-to-end (AC-11)" and § Correctness
Properties).

``test/e2e_installer/pytest.ini`` collects this module; the default collection never does (D15), and neither does
the e2e group of ``scripts/run_checks.py``, which collects ``test/e2e/`` (DL-011). It is self-contained: the two
helper modules it reuses are loaded by path at import, as ``test/test_framework_install_layout.py`` loads its
fixtures. ``UpdateProject`` of ``src/payload/test/test_framework_update_check_e2e.py`` gives every fixture git call its
options and its runner (``UpdateProject.identity``, ``UpdateProject.git``), and that module's ``run_bounded`` runs every
child; ``src/payload/test/framework_installer_fixtures.py`` gives the layout's field names, the Kiro rewrite of D6, the
snapshot walker and the projects' committed files. The engine is never imported here: every verb runs as a child
``sys.executable``, so this module loads no engine module and needs no ``load_installer``.

The world (``Scenario``) is built once per module, lazily, by the first test that asks for it (``LazyScenario``), in a
directory of pytest's ``tmp_path_factory``, so every assertion of the build lands in a test body. Everything is local:
no network, no forge, no token, no environment variable.

* The framework. The tracked files of ``clients/``, ``src/``, ``templates/`` and ``prompts/`` of this checkout
  (``git ls-files``), each CRLF read as LF, with the fixture's own ``layout.json`` (``FIXTURE_ROWS``) at
  ``layout.LAYOUT_PATH`` in place of the shipped one, so this check does not depend on the shipped layout. They are
  committed in a work repository and tagged ``v2000.01.01``; ``v2000.01.02``, the older release, adds the fixture's own
  files (``OLDER_ADDITIONS``); ``v2000.01.03``, the newer release, changes, adds and removes a file of each tree, the
  Kiro rewrite source among the changed ones (``NEWER_CHANGES``); ``v2000.01.04`` sits on a side commit that ``main``
  does not contain. ``main`` and every tag are pushed into a bare ``framework.git``; the source is its
  ``Path.as_uri()``.
* The projects (``PROJECTS``): Claude-only, Kiro-only, and dual with the ``github`` group. Each is a git repository with
  an ``origin`` at a path that does not exist, a committed ``.gitignore`` of ``__pycache__/`` and one committed file in
  each present tree.

The commands, per project, in order (``ProjectSequence``); the engine always runs from the project root (or the update
worktree), and every call after ``install`` runs the project's own installed ``scripts/framework_install.py``:

1. ``python <checkout>/src/payload/scripts/framework_install.py install --release v2000.01.02 --source <url>``, plus
   ``--group github`` for the dual project; on Linux then ``sha256sum --check config/framework-lock.sha256``;
2. ``python scripts/framework_install.py verify --offline``; ``python scripts/framework_install.py status``;
3. the Claude-only project: ``python scripts/framework_settings.py set update.source_url <url>``; its ``plan`` and
   ``apply`` then take no ``--source``, and the other projects' take ``--source <url>``;
4. ``git add --all`` and ``git commit`` of the install; the edit of the framework file ``SHARED_EDITED_TARGET``;
   ``verify --offline``; the commit of the edit;
5. ``plan --release`` of ``v2000.13.01``, ``v2000.01.04``, ``v2000.01.05`` and ``v2000.01.01``, each refused; then
   ``plan --release v2000.01.03``;
6. ``apply --release v2000.01.03`` on ``main``, refused;
   ``git worktree add -b framework-update-v2000.01.03 <worktree>``; in the worktree: ``apply --release v2000.01.03``
   beside an untracked file, refused; ``apply --release v2000.01.02``, refused (the branch is another release's);
   ``apply --release v2000.01.03``; ``verify --offline``.

Every fixture git call runs with ``UpdateProject.identity``'s options, and each ``git add`` with an empty
``core.excludesFile``, so a global ignore list cannot keep a framework file out of a commit. The snapshots behind the
"unchanged" oracles leave out ``.git`` and every ``__pycache__`` directory: the installed engine's own imports write
``__pycache__/`` under ``scripts/``, which the projects' ``.gitignore`` ignores (design § Testing Strategy "Projects").

The oracles are this module's literals and its own reading of D5 (``FixtureRow.target_of``, ``installed_files``),
never engine code: the expected plan (``PLAN_PARTS``) is a literal, cross-checked against AC-4.5's clauses
(``predicted_plan``); the checksum file is computed from the release blobs with ``hashlib``, the blobs proved to be
the fixture's bytes by their git object ids (AC-3.5's oracle on both runners).

Rows:

* ``test_fixture_repositories`` (AC-11.1): the bare repository's ``main`` holds ``v2000.01.01`` to ``v2000.01.03`` and
  not ``v2000.01.04``; each release tree is the fixture's, every layout row maps a file of it (so the release ships
  the engine), each tree's delta is a change, an add and a remove; each project's ``origin`` is a missing path that
  ``git ls-remote`` fails on.
* ``test_install_and_update`` (AC-11.2): each step's exit status and output lines, per project, and the update's net
  effect in the worktree.
* ``test_install`` (AC-2.3, AC-1.1, AC-1.3): what ``install`` wrote; a GNU-format reader finds every checksum line
  ``OK``, and on Linux ``sha256sum --check`` does.
* ``test_checksums_match_release`` (AC-3.5): each checksum file equals the one computed from the release blobs; each
  file ``install`` or ``apply`` wrote hashes, over its raw bytes, to its line.
* ``test_edited_file`` (AC-11.3): the edited file is named by ``verify --offline``, is ``changed since install`` in
  ``plan``, is unchanged by ``apply``, and is then listed ``left to merge`` with exit 0.
* ``test_kiro_only`` (AC-11.3, AC-1.2): no path under ``.claude/`` in the Kiro-only project, and none under ``.kiro/``
  in the Claude-only one.
* ``test_refusals`` (AC-11.3, AC-4.1 to AC-4.3, AC-5.3, AC-10.3): each refused tag and each ``apply`` outside a clean
  update worktree exits 22 with a reason, the tags named, the tree unchanged.
* ``test_repositories_in_tmp_checkout_unchanged`` (AC-11.5): every repository lies in the temporary directory, the
  source is a file URL, no ``origin`` was reached, no credential file exists, and ``git status --porcelain -- .claude
  .kiro config`` of this checkout is the same after the run as before it.

Every test fails on an assertion while the engine's entry script is not written; the first assertion of each names it.

Run: ``python scripts/run_tests.py test/e2e_installer -o addopts=`` (CI's ``installer-e2e`` job, on Ubuntu and
Windows). Needs git on PATH; no network.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, Callable, Collection, Dict, FrozenSet, List, Mapping, NamedTuple, Optional, Sequence, Tuple

import pytest

# --- The helper modules, loaded by path -----------------------------------------------------------------------------
CHECKOUT = Path(__file__).resolve().parents[2]
PAYLOAD_TEST = CHECKOUT / "src" / "payload" / "test"
UPDATE_E2E_PATH = PAYLOAD_TEST / "test_framework_update_check_e2e.py"
#: The `sys.modules` key of the update check's end-to-end module, distinct from the name a collection would give it.
UPDATE_E2E_MODULE = "framework_update_check_e2e_for_the_installer_e2e"
FIXTURES_PATH = PAYLOAD_TEST / "framework_installer_fixtures.py"
FIXTURES_MODULE = "framework_installer_fixtures"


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
fx = _load_by_path(path=FIXTURES_PATH, name=FIXTURES_MODULE)
TEXT_ENCODING = "utf-8"

# --- The engine's command line (requirements; design D4, D8, D10, D14, § Operability "Running it") ------------------
#: The checkout's entry script, which `install` runs from (design § Testing Strategy "Install").
ENTRY_SCRIPT = fx.SCRIPTS_DIR / "framework_install.py"
MISSING_ENTRY_SCRIPT = f"{ENTRY_SCRIPT} is not a file: the installer's entry script is not written yet (issue #168, D4)"
#: The project's installed entry script and settings script, run from the project root as CI runs them.
INSTALLED_ENTRY = "scripts/framework_install.py"
INSTALLED_SETTINGS = "scripts/framework_settings.py"
VERB_INSTALL = "install"
VERB_PLAN = "plan"
VERB_APPLY = "apply"
VERB_VERIFY = "verify"
VERB_STATUS = "status"
OPTION_RELEASE = "--release"
OPTION_SOURCE = "--source"
OPTION_GROUP = "--group"
OPTION_OFFLINE = "--offline"
VERIFY_OFFLINE: Tuple[str, ...] = (VERB_VERIFY, OPTION_OFFLINE)
SETTINGS_SET = "set"
KEY_SOURCE_URL = "update.source_url"
EXIT_SUCCESS = 0
EXIT_DRIFT = 20
EXIT_REFUSED = 22
TRACEBACK = "Traceback (most recent call last)"

# --- What the verbs print (design § Data flow) ----------------------------------------------------------------------
REPLACE = "replace"
ADD = "add"
REMOVE = "remove"
CHANGED_SINCE_INSTALL = "changed since install"
#: `plan`'s print order (design § Data flow `plan` step 4).
CATEGORY_ORDER: Tuple[str, ...] = (REPLACE, ADD, REMOVE, CHANGED_SINCE_INSTALL)
#: `plan` prints the category, a TAB and the path.
PLAN_SEPARATOR = "\t"
WORD_MISSING = "missing"
WORD_DIFFERS = "differs"
WORD_LEFT_TO_MERGE = "left to merge"
WORD_RELEASE_DIFFERS = "release differs"
VERIFY_WORDS: Tuple[str, ...] = (WORD_LEFT_TO_MERGE, WORD_RELEASE_DIFFERS, WORD_MISSING, WORD_DIFFERS)
#: What may stand between a `verify` line's word and its path: a TAB, as `plan` separates, or a space.
WORD_SEPARATORS: Tuple[str, ...] = ("\t", " ")

# --- The lock, the checksum file and the markers (design D1, § Lock and checksum file; UB-2) ------------------------
LOCK_PATH = "config/framework-lock.json"
CHECKSUM_PATH = "config/framework-lock.sha256"
LOCK_FILES: Tuple[str, ...] = (CHECKSUM_PATH, LOCK_PATH)
FIELD_RELEASE_TAG = "release_tag"
FIELD_GROUPS = "groups"
FIELD_FILES = "files"
FIELD_LEFT_TO_MERGE = "left_to_merge"
MARKER_NAME = "FRAMEWORK_COMMIT"
MARKER_SEPARATOR = " "
MARKER_FIELDS = 3
CHECKSUM_LINE = "{digest}  {path}\n"
#: A line of GNU coreutils' untagged checksum format ("cksum output modes"): the digest, a space, the mode flag (a
#: space for text, `*` for binary) and the name; groups 1 and 2 are the digest and the name.
GNU_CHECK_LINE_RE = re.compile(pattern=r"([0-9a-f]{64}) [ *](.+)")
GNU_DIGEST_GROUP = 1
GNU_NAME_GROUP = 2
CHECK_OK = "OK"
CHECK_FAILED = "FAILED"
CHECK_UNREADABLE = "FAILED open or read"
CHECK_MALFORMED = "improperly formatted"
SHA256SUM_PROGRAM = "sha256sum"
CHECK_OPTION = "--check"
LINUX_PLATFORM = "linux"

# --- Tags (design § Testing Strategy "Framework fixture") -----------------------------------------------------------
FIRST_TAG = "v2000.01.01"
OLDER_TAG = "v2000.01.02"
NEWER_TAG = "v2000.01.03"
#: A release tag on a side commit that `main` does not contain (AC-4.2).
SIDE_TAG = "v2000.01.04"
#: A release tag the framework source does not hold (AC-4.2).
ABSENT_TAG = "v2000.01.05"
#: Not a release tag: `release_tag_key` refuses month 13 (AC-4.1).
NOT_A_RELEASE = "v2000.13.01"
MAIN_TAGS: Tuple[str, ...] = (FIRST_TAG, OLDER_TAG, NEWER_TAG)
ALL_TAGS: Tuple[str, ...] = (*MAIN_TAGS, SIDE_TAG)
TAGS_PREFIX = "refs/tags/"
UPDATE_BRANCH = f"framework-update-{NEWER_TAG}"

# --- The release paths the fixture layout reads; each joined from a directory of this checkout ----------------------
#: `test/test_layout.py` checks every framework path a live file names literally, so the fixture's own files are named
#: by a real directory and a name.
SCRIPTS_SOURCE = "src/payload/scripts/"
ENTRY_NAME = "framework_install.py"
ENGINE_DIR_NAME = "framework_installer"
ENTRY_SOURCE = f"{SCRIPTS_SOURCE}{ENTRY_NAME}"
ENGINE_SOURCE = f"{SCRIPTS_SOURCE}{ENGINE_DIR_NAME}/"
#: `layout.LAYOUT_PATH` (design D5), where the fixture's layout replaces the shipped one.
LAYOUT_SOURCE = fx.LAYOUT_PATH
#: The scripts beside the engine package that it imports by name (design D9), and the one they import.
SIBLING_SCRIPTS: Tuple[str, ...] = tuple(sorted(f"{name}.py" for name in fx.SIBLING_MODULES))
GITHUB_WRAPPER_NAME = "github_wrapper.py"
GITHOOKS_SOURCE = "templates/githooks/"
TEMPLATE_DOCS_SOURCE = "templates/docs/"
CLAUDE_RULES_SOURCE = "clients/claude/rules/"
COMMON_DOCS_SOURCE = "clients/common/docs/"
HOOKS_SOURCE = "src/hooks/"
KIRO_AGENTS_SOURCE = "clients/kiro/agents/"
RUFF_NAME = "ruff.toml"
#: The directories whose tracked files the framework fixture copies (design § Testing Strategy "Framework fixture").
COPIED_DIRS: Tuple[str, ...] = ("clients", "src", "templates", "prompts")

# --- The install paths ----------------------------------------------------------------------------------------------
SCRIPTS_TARGET = "scripts/"
GITHOOKS_TARGET = ".githooks/"
DOCS_TARGET = "docs/"
CLAUDE_RULES_TARGET = ".claude/rules/"
CLAUDE_DOCS_TARGET = ".claude/docs/"
CLAUDE_HOOKS_TARGET = ".claude/hooks/"
KIRO_AGENTS_TARGET = ".kiro/agents/"
KIRO_DOCS_TARGET = ".kiro/docs/"
PATH_SEPARATOR = "/"

# --- The fixture's own release files and contents -------------------------------------------------------------------
CHANGED_NAME = "installer-e2e-changed.md"
EDITED_NAME = "installer-e2e-edited.md"
DROPPED_NAME = "installer-e2e-dropped.md"
ADDED_NAME = "installer-e2e-added.md"
GUIDE_NAME = "installer-e2e-guide.md"
AGENT_DROPPED_NAME = "installer-e2e-dropped.json"
AGENT_ADDED_NAME = "installer-e2e-added.json"
SHARED_CHANGED_SOURCE = f"{TEMPLATE_DOCS_SOURCE}{CHANGED_NAME}"
SHARED_EDITED_SOURCE = f"{TEMPLATE_DOCS_SOURCE}{EDITED_NAME}"
SHARED_DROPPED_SOURCE = f"{TEMPLATE_DOCS_SOURCE}{DROPPED_NAME}"
SHARED_ADDED_SOURCE = f"{TEMPLATE_DOCS_SOURCE}{ADDED_NAME}"
CLAUDE_CHANGED_SOURCE = f"{CLAUDE_RULES_SOURCE}{CHANGED_NAME}"
CLAUDE_DROPPED_SOURCE = f"{CLAUDE_RULES_SOURCE}{DROPPED_NAME}"
CLAUDE_ADDED_SOURCE = f"{CLAUDE_RULES_SOURCE}{ADDED_NAME}"
KIRO_DROPPED_SOURCE = f"{KIRO_AGENTS_SOURCE}{AGENT_DROPPED_NAME}"
KIRO_ADDED_SOURCE = f"{KIRO_AGENTS_SOURCE}{AGENT_ADDED_NAME}"
#: The Kiro rewrite source (D6): the `kiro` row rewrites it, the `claude` row installs it as it is.
GUIDE_SOURCE = f"{COMMON_DOCS_SOURCE}{GUIDE_NAME}"

SHARED_CHANGED_OLDER = b"# A shared file the newer release changes\n\nolder\n"
SHARED_CHANGED_NEWER = b"# A shared file the newer release changes\n\nnewer\n"
SHARED_CHANGED_SIDE = b"# A shared file the newer release changes\n\nside\n"
SHARED_EDITED_OLDER = b"# A shared file each project edits after install\n\nolder\n"
SHARED_EDITED_NEWER = b"# A shared file each project edits after install\n\nnewer\n"
SHARED_DROPPED = b"# A shared file the newer release removes\n"
SHARED_ADDED = b"# A shared file the newer release adds\n"
CLAUDE_CHANGED_OLDER = b"# A rule the newer release changes\n\nolder\n"
CLAUDE_CHANGED_NEWER = b"# A rule the newer release changes\n\nnewer\n"
CLAUDE_DROPPED = b"# A rule the newer release removes\n"
CLAUDE_ADDED = b"# A rule the newer release adds\n"
KIRO_DROPPED = b'{"name": "installer-e2e-dropped"}\n'
KIRO_ADDED = b'{"name": "installer-e2e-added"}\n'
GUIDE_OLDER = b"Read .claude/rules/ first, run .claude/hooks/hooks.py, see .claude/docs/.\n"
GUIDE_OLDER_KIRO = b"Read .kiro/steering/ first, run .kiro/hooks-bin/hooks.py, see .kiro/docs/.\n"
GUIDE_NEWER = b"Read .claude/rules/ first, then .claude/docs/.\n"
GUIDE_NEWER_KIRO = b"Read .kiro/steering/ first, then .kiro/docs/.\n"
#: The edit each project makes to `SHARED_EDITED_TARGET` after install (AC-11.3).
LOCAL_EDIT = b"A local edit\n"
EDITED_LOCALLY = SHARED_EDITED_OLDER + LOCAL_EDIT
CRLF = b"\r\n"
LF = b"\n"

#: What `v2000.01.02` adds to `v2000.01.01`.
OLDER_ADDITIONS: Mapping[str, Optional[bytes]] = MappingProxyType(
    {
        SHARED_CHANGED_SOURCE: SHARED_CHANGED_OLDER,
        SHARED_EDITED_SOURCE: SHARED_EDITED_OLDER,
        SHARED_DROPPED_SOURCE: SHARED_DROPPED,
        CLAUDE_CHANGED_SOURCE: CLAUDE_CHANGED_OLDER,
        CLAUDE_DROPPED_SOURCE: CLAUDE_DROPPED,
        KIRO_DROPPED_SOURCE: KIRO_DROPPED,
        GUIDE_SOURCE: GUIDE_OLDER,
    }
)
#: What `v2000.01.03` changes in `v2000.01.02`; None removes the file.
NEWER_CHANGES: Mapping[str, Optional[bytes]] = MappingProxyType(
    {
        SHARED_CHANGED_SOURCE: SHARED_CHANGED_NEWER,
        SHARED_EDITED_SOURCE: SHARED_EDITED_NEWER,
        SHARED_DROPPED_SOURCE: None,
        SHARED_ADDED_SOURCE: SHARED_ADDED,
        CLAUDE_CHANGED_SOURCE: CLAUDE_CHANGED_NEWER,
        CLAUDE_DROPPED_SOURCE: None,
        CLAUDE_ADDED_SOURCE: CLAUDE_ADDED,
        KIRO_DROPPED_SOURCE: None,
        KIRO_ADDED_SOURCE: KIRO_ADDED,
        GUIDE_SOURCE: GUIDE_NEWER,
    }
)
#: What the side commit of `v2000.01.04` changes in `v2000.01.03`.
SIDE_CHANGES: Mapping[str, Optional[bytes]] = MappingProxyType({SHARED_CHANGED_SOURCE: SHARED_CHANGED_SIDE})

# --- The fixture's install paths and the plan each tree makes (AC-4.5) ----------------------------------------------
SHARED_CHANGED_TARGET = f"{DOCS_TARGET}{CHANGED_NAME}"
SHARED_EDITED_TARGET = f"{DOCS_TARGET}{EDITED_NAME}"
SHARED_DROPPED_TARGET = f"{DOCS_TARGET}{DROPPED_NAME}"
SHARED_ADDED_TARGET = f"{DOCS_TARGET}{ADDED_NAME}"
CLAUDE_CHANGED_TARGET = f"{CLAUDE_RULES_TARGET}{CHANGED_NAME}"
CLAUDE_DROPPED_TARGET = f"{CLAUDE_RULES_TARGET}{DROPPED_NAME}"
CLAUDE_ADDED_TARGET = f"{CLAUDE_RULES_TARGET}{ADDED_NAME}"
CLAUDE_GUIDE_TARGET = f"{CLAUDE_DOCS_TARGET}{GUIDE_NAME}"
KIRO_DROPPED_TARGET = f"{KIRO_AGENTS_TARGET}{AGENT_DROPPED_NAME}"
KIRO_ADDED_TARGET = f"{KIRO_AGENTS_TARGET}{AGENT_ADDED_NAME}"
KIRO_GUIDE_TARGET = f"{KIRO_DOCS_TARGET}{GUIDE_NAME}"
#: The paths `plan --release v2000.01.03` names after an install of `v2000.01.02` and the edit, by part (a tree or a
#: group) and category: every project holds the shared part and edits `SHARED_EDITED_TARGET`; no group file changes.
PLAN_PARTS: Mapping[str, Mapping[str, Tuple[str, ...]]] = MappingProxyType(
    {
        fx.TREE_SHARED: MappingProxyType(
            {
                REPLACE: (SHARED_CHANGED_TARGET,),
                ADD: (SHARED_ADDED_TARGET,),
                REMOVE: (SHARED_DROPPED_TARGET,),
                CHANGED_SINCE_INSTALL: (SHARED_EDITED_TARGET,),
            }
        ),
        fx.TREE_CLAUDE: MappingProxyType(
            {
                REPLACE: (CLAUDE_GUIDE_TARGET, CLAUDE_CHANGED_TARGET),
                ADD: (CLAUDE_ADDED_TARGET,),
                REMOVE: (CLAUDE_DROPPED_TARGET,),
            }
        ),
        fx.TREE_KIRO: MappingProxyType(
            {REPLACE: (KIRO_GUIDE_TARGET,), ADD: (KIRO_ADDED_TARGET,), REMOVE: (KIRO_DROPPED_TARGET,)}
        ),
    }
)
NO_PLAN: Mapping[str, Tuple[str, ...]] = MappingProxyType({})


# --- The fixture layout (design D5, D6) -----------------------------------------------------------------------------


@dataclass(frozen=True)
class FixtureRow:
    """One row of the fixture's `layout.json` (design D5), and the oracle's own reading of how it maps a release path:
    an exact row maps its `source`; a prefix row (a `source` ending in `/`) maps every path under it but its `exclude`
    names."""

    source: str
    target: str
    tree: str
    group: Optional[str] = None
    exclude: Tuple[str, ...] = ()
    rewrite: Optional[str] = None
    executable: bool = False

    @property
    def is_prefix(self) -> bool:
        return self.source.endswith(PATH_SEPARATOR)

    def document(self) -> Dict[str, Any]:
        """The row as `layout.json` holds it."""
        row: Dict[str, Any] = {fx.FIELD_SOURCE: self.source, fx.FIELD_TARGET: self.target, fx.FIELD_TREE: self.tree}
        if self.group is not None:
            row[fx.FIELD_GROUP] = self.group
        if self.exclude:
            row[fx.FIELD_EXCLUDE] = list(self.exclude)
        if self.rewrite is not None:
            row[fx.FIELD_REWRITE] = self.rewrite
        if self.executable:
            row[fx.FIELD_EXECUTABLE] = True
        return row

    def target_of(self, *, path: str) -> Optional[str]:
        """The install path this row maps the release path `path` to, None when it maps it not."""
        if not self.is_prefix:
            return self.target if path == self.source else None
        if not path.startswith(self.source):
            return None
        relative = path[len(self.source) :]
        return None if relative in self.exclude else f"{self.target}{relative}"

    def is_read(self, *, trees: Collection[str], groups: Collection[str]) -> bool:
        """The row is read for a project with `trees` that chose `groups` (design § Data flow "The target")."""
        in_tree = self.tree == fx.TREE_SHARED or self.tree in trees
        return in_tree and (self.group is None or self.group in groups)


#: The fixture layout: the engine and the scripts it imports, so every later step runs the project's own copy; an
#: `executable` prefix; the shared prefix that holds the shared delta; a `group` row; the Claude rows, one with
#: `exclude`; the Kiro rows, one with the `kiro` rewrite over the source the Claude tree installs as it is.
FIXTURE_ROWS: Tuple[FixtureRow, ...] = (
    FixtureRow(source=ENTRY_SOURCE, target=f"{SCRIPTS_TARGET}{ENTRY_NAME}", tree=fx.TREE_SHARED),
    FixtureRow(source=ENGINE_SOURCE, target=f"{SCRIPTS_TARGET}{ENGINE_DIR_NAME}/", tree=fx.TREE_SHARED),
    *(
        FixtureRow(source=f"{SCRIPTS_SOURCE}{name}", target=f"{SCRIPTS_TARGET}{name}", tree=fx.TREE_SHARED)
        for name in SIBLING_SCRIPTS
    ),
    FixtureRow(source=GITHOOKS_SOURCE, target=GITHOOKS_TARGET, tree=fx.TREE_SHARED, executable=True),
    FixtureRow(source=TEMPLATE_DOCS_SOURCE, target=DOCS_TARGET, tree=fx.TREE_SHARED),
    FixtureRow(
        source=f"{SCRIPTS_SOURCE}{GITHUB_WRAPPER_NAME}",
        target=f"{SCRIPTS_TARGET}{GITHUB_WRAPPER_NAME}",
        tree=fx.TREE_SHARED,
        group=fx.GROUP_GITHUB,
    ),
    FixtureRow(source=CLAUDE_RULES_SOURCE, target=CLAUDE_RULES_TARGET, tree=fx.TREE_CLAUDE),
    FixtureRow(source=COMMON_DOCS_SOURCE, target=CLAUDE_DOCS_TARGET, tree=fx.TREE_CLAUDE),
    FixtureRow(source=HOOKS_SOURCE, target=CLAUDE_HOOKS_TARGET, tree=fx.TREE_CLAUDE, exclude=(RUFF_NAME,)),
    FixtureRow(source=KIRO_AGENTS_SOURCE, target=KIRO_AGENTS_TARGET, tree=fx.TREE_KIRO),
    FixtureRow(source=COMMON_DOCS_SOURCE, target=KIRO_DOCS_TARGET, tree=fx.TREE_KIRO, rewrite=fx.REWRITE_KIRO),
)
FIXTURE_LAYOUT_BYTES: bytes = fx.layout_bytes(
    layout={
        fx.FIELD_FORMAT: fx.LAYOUT_FORMAT_VALUE,
        fx.FIELD_REWRITES: {fx.REWRITE_KIRO: [list(pair) for pair in fx.KIRO_REWRITE]},
        fx.FIELD_ROWS: [row.document() for row in FIXTURE_ROWS],
    }
)


def rewritten(*, content: bytes) -> bytes:
    """`content` with D6's `kiro` rewrite applied: each pair as a successive replacement over the whole content."""
    for old, new in fx.KIRO_REWRITE:
        # bytes.replace takes its arguments positionally only
        content = content.replace(old.encode(encoding=TEXT_ENCODING), new.encode(encoding=TEXT_ENCODING))
    return content


def files_of(*, release: Mapping[str, bytes], rows: Sequence[FixtureRow]) -> Dict[str, Tuple[str, bytes]]:
    """Each install path `rows` map from `release`, with its source path and its installed content."""
    found: Dict[str, Tuple[str, bytes]] = {}
    for row in rows:
        for source in sorted(release):
            target = row.target_of(path=source)
            if target is not None:
                content = release[source]
                found[target] = (source, rewritten(content=content) if row.rewrite is not None else content)
    return found


def installed_files(
    *, release: Mapping[str, bytes], trees: Collection[str], groups: Collection[str]
) -> Dict[str, Tuple[str, bytes]]:
    """The framework files of `release` for a project with `trees` that chose `groups` (AC-1.1)."""
    return files_of(release=release, rows=[row for row in FIXTURE_ROWS if row.is_read(trees=trees, groups=groups)])


def tree_files(*, release: Mapping[str, bytes], tree: str) -> Dict[str, Tuple[str, bytes]]:
    """The files of the rows of `tree` alone that no group holds."""
    return files_of(release=release, rows=[row for row in FIXTURE_ROWS if row.tree == tree and row.group is None])


def changed_release(*, files: Mapping[str, bytes], changes: Mapping[str, Optional[bytes]]) -> Dict[str, bytes]:
    """`files` with `changes` applied: a path to its new bytes, or removed for None."""
    result = dict(files)
    for path, data in changes.items():
        if data is None:
            result.pop(path, None)
        else:
            result[path] = data
    return result


# --- The projects ---------------------------------------------------------------------------------------------------


class ProjectSpec(NamedTuple):
    """One temporary project: its directory name, its client trees, its groups, and whether its `plan` and `apply`
    read the source from `update.source_url` instead of `--source` (design § Testing Strategy "Steps")."""

    name: str
    trees: Tuple[str, ...]
    groups: Tuple[str, ...]
    source_from_settings: bool


CLAUDE_ONLY = ProjectSpec(name="claude-only", trees=(fx.TREE_CLAUDE,), groups=(), source_from_settings=True)
KIRO_ONLY = ProjectSpec(name="kiro-only", trees=(fx.TREE_KIRO,), groups=(), source_from_settings=False)
DUAL = ProjectSpec(
    name="dual", trees=(fx.TREE_CLAUDE, fx.TREE_KIRO), groups=(fx.GROUP_GITHUB,), source_from_settings=False
)
PROJECTS: Tuple[ProjectSpec, ...] = (CLAUDE_ONLY, KIRO_ONLY, DUAL)


def expected_plan(*, spec: ProjectSpec) -> Dict[str, List[str]]:
    """The paths `plan --release v2000.01.03` names in `spec`'s project, by category, each sorted (`PLAN_PARTS`)."""
    parts = (fx.TREE_SHARED, *spec.trees, *spec.groups)
    return {
        category: sorted(path for part in parts for path in PLAN_PARTS.get(part, NO_PLAN).get(category, ()))
        for category in CATEGORY_ORDER
    }


def plan_lines(*, plan: Mapping[str, Sequence[str]]) -> List[str]:
    """`plan`'s output for `plan`: one line per path, the category, a TAB and the path, by category then path."""
    return [f"{category}{PLAN_SEPARATOR}{path}" for category in CATEGORY_ORDER for path in plan[category]]


def category_of(
    *,
    path: str,
    locked: Mapping[str, Tuple[str, bytes]],
    target: Mapping[str, Tuple[str, bytes]],
    edited: Collection[str],
) -> Optional[str]:
    """AC-4.5's clause `path` satisfies, None for AC-4.6's unnamed path; the fixture holds no project file at an added
    path, and `edited` are the locked paths whose file differs."""
    if path not in locked:
        return ADD
    if path in edited:
        return CHANGED_SINCE_INSTALL
    if path not in target:
        return REMOVE
    return REPLACE if target[path][1] != locked[path][1] else None


def predicted_plan(
    *, locked: Mapping[str, Tuple[str, bytes]], target: Mapping[str, Tuple[str, bytes]], edited: Collection[str]
) -> Dict[str, List[str]]:
    """The plan AC-4.5 and AC-4.6 define for the locked files, the target files and the edited paths."""
    plan: Dict[str, List[str]] = {category: [] for category in CATEGORY_ORDER}
    for path in sorted({*locked, *target}):
        category = category_of(path=path, locked=locked, target=target, edited=edited)
        if category is not None:
            plan[category].append(path)
    return plan


# --- The fixture's directories, files and git calls -----------------------------------------------------------------
SCENARIO_DIR_NAME = "installer-e2e"
FRAMEWORK_WORK_NAME = "framework-work"
FRAMEWORK_BARE_NAME = "framework.git"
MISSING_ORIGIN_SUFFIX = "-origin-missing.git"
WORKTREE_SUFFIX = "-update"
NO_EXCLUDES_NAME = "no-excludes"
#: Design D8 "Cache" (DL-013): the release caches, one `<key>.git` per framework source, in the git common directory.
CACHE_DIR_NAME = "framework-cache"
GIT_DIR_NAME = ".git"
PYCACHE_DIR_NAME = "__pycache__"
CREDENTIALS_DIR_NAME = "credentials"
UNTRACKED_NAME = "notes.txt"
UNTRACKED_BYTES = b"An untracked file in the update worktree\n"
LINE_FEED = "\n"
NUL = "\0"
TAB = "\t"
GIT_PROGRAM = "git"
GIT_SUCCESS = 0
COMMAND_FLAG = "-c"
TRUNK = "main"
ORIGIN = "origin"
TRUE = "true"
INIT: Tuple[str, ...] = ("init", "--quiet", "-b", TRUNK)
INIT_BARE: Tuple[str, ...] = ("init", "--quiet", "--bare", "-b", TRUNK)
EXCLUDES_SETTING = "core.excludesFile={path}"
ADD_ALL: Tuple[str, ...] = ("add", "--all")
COMMIT: Tuple[str, ...] = ("commit", "--quiet", "-m")
TAG_ANNOTATED: Tuple[str, ...] = ("tag", "-a", "-m")
TAG_MESSAGE = "release {tag}"
RELEASE_COMMIT = "Release {tag}"
SIDE_COMMIT = "Commit a release main does not contain"
PROJECT_COMMIT = "Start the project"
INSTALL_COMMIT = "Install the framework release {tag}"
EDIT_COMMIT = "Edit a framework file after install"
REMOTE_ADD_ORIGIN: Tuple[str, ...] = ("remote", "add", ORIGIN)
REMOTE_GET_URL: Tuple[str, ...] = ("remote", "get-url", ORIGIN)
LS_REMOTE_ORIGIN: Tuple[str, ...] = ("ls-remote", ORIGIN)
PUSH_TRUNK_AND_TAGS: Tuple[str, ...] = ("push", "--quiet", "--tags", ORIGIN, TRUNK)
CHECKOUT_DETACHED: Tuple[str, ...] = ("checkout", "--quiet", "--detach")
CHECKOUT_BRANCH: Tuple[str, ...] = ("checkout", "--quiet")
WORKTREE_ADD: Tuple[str, ...] = ("worktree", "add", "-b")
LS_FILES: Tuple[str, ...] = ("ls-files", "-z", "--")
LS_TREE: Tuple[str, ...] = ("ls-tree", "-r", "-z", "--full-tree")
IS_BARE: Tuple[str, ...] = ("rev-parse", "--is-bare-repository")
REV_PARSE_VERIFY: Tuple[str, ...] = ("rev-parse", "--verify", "--quiet")
PEEL_TO_COMMIT = "^{commit}"
TAG_REFS: Tuple[str, ...] = ("for-each-ref", "--format=%(refname)")
MERGED_INTO_TRUNK = f"--merged=refs/heads/{TRUNK}"
TAGS_NAMESPACE = "refs/tags"
#: The repository check (design § Testing Strategy "Repository check"); `--no-optional-locks` keeps the check from
#: taking this checkout's index lock while another session works in it, and changes no line of the output.
CHECKOUT_STATUS: Tuple[str, ...] = ("--no-optional-locks", "status", "--porcelain", "--", ".claude", ".kiro", "config")
#: A git object id: SHA-1 (40 hexadecimal digits) or SHA-256 (64).
SHA1_HEX_LENGTH = 40
OBJECT_HASHES: Mapping[int, str] = MappingProxyType({SHA1_HEX_LENGTH: "sha1", 64: "sha256"})
BLOB_HEADER = "blob {size}\0"

# --- The steps and snapshots the sequence records -------------------------------------------------------------------
STEP_INSTALL = f"{VERB_INSTALL} {OPTION_RELEASE} {OLDER_TAG}"
STEP_SHA256SUM = f"{SHA256SUM_PROGRAM} {CHECK_OPTION} {CHECKSUM_PATH}"
STEP_VERIFY_INSTALLED = "verify --offline after install"
STEP_STATUS = VERB_STATUS
STEP_SET_SOURCE = f"{INSTALLED_SETTINGS} {SETTINGS_SET} {KEY_SOURCE_URL}"
STEP_VERIFY_EDITED = "verify --offline after the edit"
STEP_PLAN = f"{VERB_PLAN} {OPTION_RELEASE} {NEWER_TAG}"
STEP_APPLY_ON_TRUNK = f"{VERB_APPLY} {OPTION_RELEASE} {NEWER_TAG} on {TRUNK}"
STEP_APPLY_DIRTY = f"{VERB_APPLY} {OPTION_RELEASE} {NEWER_TAG} beside an untracked file"
STEP_APPLY_OTHER_RELEASE = f"{VERB_APPLY} {OPTION_RELEASE} {OLDER_TAG} on {UPDATE_BRANCH}"
STEP_APPLY = f"{VERB_APPLY} {OPTION_RELEASE} {NEWER_TAG}"
STEP_VERIFY_APPLIED = "verify --offline after apply"
#: The recorded steps that are not the engine's.
OTHER_STEPS: FrozenSet[str] = frozenset({STEP_SHA256SUM, STEP_SET_SOURCE})
SNAPSHOT_BEFORE_INSTALL = "the project before install"
SNAPSHOT_AFTER_INSTALL = "the project after install"
SNAPSHOT_BEFORE_APPLY = "the worktree before apply"
SNAPSHOT_AFTER_APPLY = "the worktree after apply"


class PlanRefusal(NamedTuple):
    """A tag `plan` refuses after an install of `v2000.01.02`, the names its reason carries, and the criterion."""

    tag: str
    names: Tuple[str, ...]
    criterion: str

    @property
    def key(self) -> str:
        return f"{VERB_PLAN} {OPTION_RELEASE} {self.tag}"


PLAN_REFUSALS: Tuple[PlanRefusal, ...] = (
    PlanRefusal(tag=NOT_A_RELEASE, names=(NOT_A_RELEASE,), criterion="AC-4.1"),
    PlanRefusal(tag=SIDE_TAG, names=(SIDE_TAG,), criterion="AC-4.2"),
    PlanRefusal(tag=ABSENT_TAG, names=(ABSENT_TAG,), criterion="AC-4.2"),
    PlanRefusal(tag=FIRST_TAG, names=(FIRST_TAG, OLDER_TAG), criterion="AC-4.3"),
)
#: The `apply` calls outside a clean update worktree (AC-5.3), each with what makes it refused.
APPLY_REFUSALS: Tuple[Tuple[str, str], ...] = (
    (STEP_APPLY_ON_TRUNK, "the default branch"),
    (STEP_APPLY_DIRTY, "a working tree that is not clean"),
    (STEP_APPLY_OTHER_RELEASE, "the branch of another release"),
)

Snapshot = Dict[str, Optional[bytes]]


# --- Children -------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Step:
    """One child process the sequence ran: its argv, its directory, its exit status and both streams."""

    argv: Tuple[str, ...]
    cwd: Path
    status: int
    output: str
    log: str

    def lines(self) -> List[str]:
        return self.output.splitlines()

    def text(self) -> str:
        return f"{self.output}{LINE_FEED}{self.log}"

    def described(self) -> str:
        return f"{list(self.argv)} in {self.cwd}: exit {self.status}\n--- stdout\n{self.output}\n--- stderr\n{self.log}"


def run_step(*, argv: Sequence[str], cwd: Path) -> Step:
    """`argv` from `cwd` through `run_bounded` of the update check's end-to-end module: bounded, its environment this
    process's without any `GIT_` variable, `PYTHONPATH` or the project-dir variables."""
    completed = update_e2e.run_bounded(argv=list(argv), cwd=cwd)
    return Step(argv=tuple(argv), cwd=cwd, status=completed.returncode, output=completed.stdout, log=completed.stderr)


def utc_date() -> str:
    """Today's UTC date as `YYYY-MM-DD`, a marker's second field."""
    return datetime.now(tz=timezone.utc).date().isoformat()


def outside_snapshot(*, key: str) -> bool:
    """A path the snapshots leave out: `.git` and what is under it, and every `__pycache__` directory."""
    return key == GIT_DIR_NAME or key.startswith(f"{GIT_DIR_NAME}/") or PYCACHE_DIR_NAME in key.split(sep="/")


def project_snapshot(*, root: Path) -> Snapshot:
    """Each path under `root` but `.git` and `__pycache__`, a file mapped to its bytes as they are on disk."""
    return dict(fx.collect(root=root, excluded=outside_snapshot))


def changed_paths(*, before: Mapping[str, Optional[bytes]], after: Mapping[str, Optional[bytes]]) -> List[str]:
    """Every path a snapshot gained, lost or changed between `before` and `after`."""
    return sorted(
        path for path in {*before, *after} if path not in before or path not in after or before[path] != after[path]
    )


def checkout_status() -> str:
    """`git status --porcelain -- .claude .kiro config` of this checkout (AC-11.5)."""
    completed = update_e2e.run_bounded(argv=[GIT_PROGRAM, *CHECKOUT_STATUS], cwd=CHECKOUT)
    assert completed.returncode == GIT_SUCCESS, (
        f"the repository check failed; {update_e2e.outcome(completed=completed)}"
    )
    return str(completed.stdout)


def sha256_hex(*, data: bytes) -> str:
    """The SHA-256 of `data` as lower-case hexadecimal digits, over the bytes as they are."""
    hasher = hashlib.sha256()
    hasher.update(data)
    return hasher.hexdigest()


def blob_id(*, data: bytes, length: int) -> str:
    """The git object id of a blob holding `data`, in the object format whose ids have `length` digits."""
    hasher = hashlib.new(name=OBJECT_HASHES.get(length, OBJECT_HASHES[SHA1_HEX_LENGTH]), usedforsecurity=False)
    hasher.update(BLOB_HEADER.format(size=len(data)).encode(encoding=TEXT_ENCODING) + data)
    return hasher.hexdigest()


class FixtureGit:
    """Every git call of the fixture, through `UpdateProject.git` with `UpdateProject.identity`'s options (hooks off, a
    fixed user, no signing, no newline conversion, `main`); each `add` also reads an empty `core.excludesFile`."""

    def __init__(self, *, root: Path) -> None:
        self.options = update_e2e.UpdateProject(root=root, client=update_e2e.CLAUDE_CLIENT)
        self.options.no_hooks.mkdir(parents=True, exist_ok=True)
        self.no_excludes = root / NO_EXCLUDES_NAME
        fx.write_bytes(path=self.no_excludes, data=b"")

    def git(self, *, cwd: Path, args: Sequence[str]) -> str:
        """One git command; a failure is an assertion that names it."""
        return str(self.options.git(cwd=cwd, args=list(args)))

    def attempt(self, *, cwd: Path, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        """One git command whose failure the caller judges."""
        completed: subprocess.CompletedProcess[str] = update_e2e.run_bounded(
            argv=[GIT_PROGRAM, *self.options.identity(), *args], cwd=cwd
        )
        return completed

    def add_all(self, *, cwd: Path) -> None:
        self.git(cwd=cwd, args=[COMMAND_FLAG, EXCLUDES_SETTING.format(path=self.no_excludes.as_posix()), *ADD_ALL])

    def commit_all(self, *, cwd: Path, message: str) -> None:
        self.add_all(cwd=cwd)
        self.git(cwd=cwd, args=[*COMMIT, message])


# --- The framework fixture ------------------------------------------------------------------------------------------


@dataclass
class FrameworkRecord:
    """The fixture framework: the work repository, the bare `framework.git` and its file URL, each tag's files and
    commit, and what the bare repository answers (each tag's tree as path to blob id, its tags, the tags `main`
    holds, and `rev-parse --is-bare-repository`)."""

    work: Path
    bare: Path
    url: str
    releases: Dict[str, Dict[str, bytes]]
    commits: Dict[str, str]
    trees: Dict[str, Dict[str, str]]
    tags: List[str]
    tags_on_main: List[str]
    bare_answer: str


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


def fixture_releases(*, base: Mapping[str, bytes]) -> List[Tuple[str, Dict[str, bytes]]]:
    """The releases of `main` in order, then the side release: `base` with the fixture layout, then each delta."""
    collisions = sorted(set(base) & {*OLDER_ADDITIONS, *NEWER_CHANGES})
    assert not collisions, f"this checkout already holds the fixture's own release files {collisions}"
    first = {**base, LAYOUT_SOURCE: FIXTURE_LAYOUT_BYTES}
    older = changed_release(files=first, changes=OLDER_ADDITIONS)
    newer = changed_release(files=older, changes=NEWER_CHANGES)
    side = changed_release(files=newer, changes=SIDE_CHANGES)
    return [(FIRST_TAG, first), (OLDER_TAG, older), (NEWER_TAG, newer), (SIDE_TAG, side)]


def tree_of(*, listing: str) -> Dict[str, str]:
    """`ls-tree -r -z` output as each path's object id."""
    blobs: Dict[str, str] = {}
    for entry in listing.split(sep=NUL):
        if entry:
            header, _, path = entry.partition(TAB)
            blobs[path] = header.split()[-1]
    return blobs


class FrameworkBuilder:
    """Builds the fixture framework under one root: commits and tags each release, the side release off `main`, and
    pushes `main` and every tag into the bare repository."""

    def __init__(self, *, root: Path, git: FixtureGit) -> None:
        self.root = root
        self.git = git
        self.work = root / FRAMEWORK_WORK_NAME
        self.bare = root / FRAMEWORK_BARE_NAME

    def build(self) -> FrameworkRecord:
        releases = fixture_releases(base=checkout_files())
        self.git.git(cwd=self.root, args=[*INIT, self.work.as_posix()])
        previous: Mapping[str, bytes] = {}
        for tag, files in releases[:-1]:
            self.commit(previous=previous, files=files, tag=tag, message=RELEASE_COMMIT.format(tag=tag))
            previous = files
        side_tag, side_files = releases[-1]
        self.git.git(cwd=self.work, args=[*CHECKOUT_DETACHED, NEWER_TAG])
        self.commit(previous=previous, files=side_files, tag=side_tag, message=SIDE_COMMIT)
        self.git.git(cwd=self.work, args=[*CHECKOUT_BRANCH, TRUNK])
        self.git.git(cwd=self.root, args=[*INIT_BARE, self.bare.as_posix()])
        self.git.git(cwd=self.work, args=[*REMOTE_ADD_ORIGIN, self.bare.as_posix()])
        self.git.git(cwd=self.work, args=PUSH_TRUNK_AND_TAGS)
        return self.record(releases=dict(releases))

    def commit(self, *, previous: Mapping[str, bytes], files: Mapping[str, bytes], tag: str, message: str) -> None:
        """The working tree moved from `previous` to `files`, committed and tagged `tag` (annotated)."""
        for path in sorted(set(previous) - set(files)):
            (self.work / path).unlink()
        for path, data in files.items():
            if previous.get(path) != data:
                fx.write_bytes(path=self.work / path, data=data)
        self.git.commit_all(cwd=self.work, message=message)
        self.git.git(cwd=self.work, args=[*TAG_ANNOTATED, TAG_MESSAGE.format(tag=tag), tag])

    def tag_refs(self, *, merged: bool) -> List[str]:
        """The bare repository's tag refs, only those `main` holds when `merged`."""
        arguments = [*TAG_REFS, *([MERGED_INTO_TRUNK] if merged else []), TAGS_NAMESPACE]
        return sorted(line for line in self.git.git(cwd=self.bare, args=arguments).splitlines() if line)

    def record(self, *, releases: Dict[str, Dict[str, bytes]]) -> FrameworkRecord:
        return FrameworkRecord(
            work=self.work,
            bare=self.bare,
            url=self.bare.as_uri(),
            releases=releases,
            commits={
                tag: self.git.git(cwd=self.bare, args=[*REV_PARSE_VERIFY, f"{tag}{PEEL_TO_COMMIT}"]).strip()
                for tag in releases
            },
            trees={tag: tree_of(listing=self.git.git(cwd=self.bare, args=[*LS_TREE, tag])) for tag in releases},
            tags=self.tag_refs(merged=False),
            tags_on_main=self.tag_refs(merged=True),
            bare_answer=self.git.git(cwd=self.bare, args=IS_BARE).strip(),
        )


# --- The project sequence -------------------------------------------------------------------------------------------


@dataclass
class ProjectRun:
    """One project's record: where it lives, each step's outcome, the snapshots, the UTC dates read just before and
    just after `install`, the paths each refusal changed, its `origin` as git names it and the contact attempt, and the
    assertion that stopped its sequence, if one did."""

    spec: ProjectSpec
    root: Path
    origin: Path
    worktree: Path
    origin_url: str = ""
    origin_contact: Optional[subprocess.CompletedProcess[str]] = None
    steps: Dict[str, Step] = field(default_factory=dict)
    snapshots: Dict[str, Snapshot] = field(default_factory=dict)
    dates: List[str] = field(default_factory=list)
    changes: Dict[str, List[str]] = field(default_factory=dict)
    problem: Optional[str] = None


def build_project(*, root: Path, spec: ProjectSpec, git: FixtureGit) -> ProjectRun:
    """`spec`'s project under `root`: `origin` at a missing path, a committed `.gitignore` of `__pycache__/` and one
    committed project file in each present tree."""
    run = ProjectRun(
        spec=spec,
        root=root / spec.name,
        origin=root / f"{spec.name}{MISSING_ORIGIN_SUFFIX}",
        worktree=root / f"{spec.name}{WORKTREE_SUFFIX}",
    )
    git.git(cwd=root, args=[*INIT, run.root.as_posix()])
    git.git(cwd=run.root, args=[*REMOTE_ADD_ORIGIN, run.origin.as_posix()])
    fx.write_bytes(path=run.root / fx.GITIGNORE, data=fx.GITIGNORE_BYTES)
    for tree in spec.trees:
        relative, data = fx.TREE_PROJECT_FILES[tree]
        fx.write_bytes(path=run.root / relative, data=data)
    git.commit_all(cwd=run.root, message=PROJECT_COMMIT)
    run.origin_url = git.git(cwd=run.root, args=REMOTE_GET_URL).strip()
    run.origin_contact = git.attempt(cwd=run.root, args=LS_REMOTE_ORIGIN)
    return run


def on_linux() -> bool:
    return sys.platform.startswith(LINUX_PLATFORM)


class ProjectSequence:
    """AC-11.2's sequence and AC-11.3's cases for one project, recorded in its `ProjectRun`. A failed fixture git call
    or a missing installed script stops the sequence and is recorded as the run's `problem`."""

    def __init__(self, *, run: ProjectRun, git: FixtureGit, framework: FrameworkRecord) -> None:
        self.run = run
        self.git = git
        self.framework = framework

    def run_all(self) -> None:
        try:
            self.install()
            self.check_installed()
            self.git.commit_all(cwd=self.run.root, message=INSTALL_COMMIT.format(tag=OLDER_TAG))
            self.edit()
            self.plans()
            self.refused(key=STEP_APPLY_ON_TRUNK, where=self.run.root, verb=VERB_APPLY, tag=NEWER_TAG)
            self.git.git(cwd=self.run.root, args=[*WORKTREE_ADD, UPDATE_BRANCH, self.run.worktree.as_posix()])
            self.refuse_apply_in_worktree()
            self.apply()
        except AssertionError as error:
            self.run.problem = str(error)

    def engine(self, *, key: str, where: Path, arguments: Sequence[str], script: str = INSTALLED_ENTRY) -> Step:
        """`python <script> <arguments>` from `where`, recorded under `key`; `script` must be a file there."""
        assert (where / script).is_file(), f"{where / script} is not a file, so {key} cannot run"
        step = run_step(argv=(sys.executable, script, *arguments), cwd=where)
        self.run.steps[key] = step
        return step

    def release_arguments(self, *, verb: str, tag: str) -> List[str]:
        """`<verb> --release <tag>`, with `--source <url>` unless the project reads `update.source_url`."""
        arguments = [verb, OPTION_RELEASE, tag]
        if not self.run.spec.source_from_settings:
            arguments.extend((OPTION_SOURCE, self.framework.url))
        return arguments

    def install(self) -> None:
        run = self.run
        arguments = [VERB_INSTALL, OPTION_RELEASE, OLDER_TAG, OPTION_SOURCE, self.framework.url]
        for group in run.spec.groups:
            arguments.extend((OPTION_GROUP, group))
        run.snapshots[SNAPSHOT_BEFORE_INSTALL] = project_snapshot(root=run.root)
        run.dates.append(utc_date())
        self.engine(key=STEP_INSTALL, where=run.root, arguments=arguments, script=str(ENTRY_SCRIPT))
        run.dates.append(utc_date())
        run.snapshots[SNAPSHOT_AFTER_INSTALL] = project_snapshot(root=run.root)
        if on_linux() and shutil.which(cmd=SHA256SUM_PROGRAM) is not None:
            run.steps[STEP_SHA256SUM] = run_step(argv=(SHA256SUM_PROGRAM, CHECK_OPTION, CHECKSUM_PATH), cwd=run.root)

    def check_installed(self) -> None:
        root = self.run.root
        self.engine(key=STEP_VERIFY_INSTALLED, where=root, arguments=VERIFY_OFFLINE)
        self.engine(key=STEP_STATUS, where=root, arguments=(VERB_STATUS,))
        if self.run.spec.source_from_settings:
            arguments = (SETTINGS_SET, KEY_SOURCE_URL, self.framework.url)
            self.engine(key=STEP_SET_SOURCE, where=root, arguments=arguments, script=INSTALLED_SETTINGS)

    def edit(self) -> None:
        """AC-11.3's edit of a framework file the newer release changes, checked, then committed."""
        edited = self.run.root / SHARED_EDITED_TARGET
        assert edited.is_file(), f"{edited} is not a file: install did not write it, so it cannot be edited"
        fx.write_bytes(path=edited, data=EDITED_LOCALLY)
        self.engine(key=STEP_VERIFY_EDITED, where=self.run.root, arguments=VERIFY_OFFLINE)
        self.git.commit_all(cwd=self.run.root, message=EDIT_COMMIT)

    def refused(self, *, key: str, where: Path, verb: str, tag: str) -> None:
        """`<verb> --release <tag>` from `where`, and the paths it changed there."""
        before = project_snapshot(root=where)
        self.engine(key=key, where=where, arguments=self.release_arguments(verb=verb, tag=tag))
        self.run.changes[key] = changed_paths(before=before, after=project_snapshot(root=where))

    def plans(self) -> None:
        for refusal in PLAN_REFUSALS:
            self.refused(key=refusal.key, where=self.run.root, verb=VERB_PLAN, tag=refusal.tag)
        self.engine(key=STEP_PLAN, where=self.run.root, arguments=self.release_arguments(verb=VERB_PLAN, tag=NEWER_TAG))

    def refuse_apply_in_worktree(self) -> None:
        worktree = self.run.worktree
        untracked = worktree / UNTRACKED_NAME
        fx.write_bytes(path=untracked, data=UNTRACKED_BYTES)
        self.refused(key=STEP_APPLY_DIRTY, where=worktree, verb=VERB_APPLY, tag=NEWER_TAG)
        untracked.unlink()
        self.refused(key=STEP_APPLY_OTHER_RELEASE, where=worktree, verb=VERB_APPLY, tag=OLDER_TAG)

    def apply(self) -> None:
        run = self.run
        run.snapshots[SNAPSHOT_BEFORE_APPLY] = project_snapshot(root=run.worktree)
        self.engine(
            key=STEP_APPLY, where=run.worktree, arguments=self.release_arguments(verb=VERB_APPLY, tag=NEWER_TAG)
        )
        run.snapshots[SNAPSHOT_AFTER_APPLY] = project_snapshot(root=run.worktree)
        self.engine(key=STEP_VERIFY_APPLIED, where=run.worktree, arguments=VERIFY_OFFLINE)


# --- The scenario ---------------------------------------------------------------------------------------------------


@dataclass
class Scenario:
    """The built world: its root under pytest's temporary directory, the framework, each project's run, and this
    checkout's repository check before and after."""

    root: Path
    basetemp: Path
    framework: FrameworkRecord
    runs: Dict[str, ProjectRun]
    checkout_before: str
    checkout_after: str


def build_scenario(*, root: Path, basetemp: Path) -> Scenario:
    """The framework and the projects under `root`; while the entry script exists, each project's sequence."""
    checkout_before = checkout_status()
    git = FixtureGit(root=root)
    framework = FrameworkBuilder(root=root, git=git).build()
    runs = {spec.name: build_project(root=root, spec=spec, git=git) for spec in PROJECTS}
    if ENTRY_SCRIPT.is_file():
        for run in runs.values():
            ProjectSequence(run=run, git=git, framework=framework).run_all()
    return Scenario(
        root=root,
        basetemp=basetemp,
        framework=framework,
        runs=runs,
        checkout_before=checkout_before,
        checkout_after=checkout_status(),
    )


class LazyScenario:
    """The module's one `Scenario`, built by the first test that asks for it, so a failure of the build fails that
    test on its own assertion; a later test gets the same failure without building again."""

    def __init__(self, *, factory: pytest.TempPathFactory) -> None:
        self.factory = factory
        self.built: Optional[Scenario] = None
        self.failure: Optional[str] = None

    def result(self) -> Scenario:
        if self.failure is not None:
            raise AssertionError(f"the end-to-end world could not be built: {self.failure}")
        if self.built is None:
            try:
                self.built = build_scenario(
                    root=self.factory.mktemp(basename=SCENARIO_DIR_NAME), basetemp=self.factory.getbasetemp()
                )
            except Exception as error:
                self.failure = f"{type(error).__name__}: {error}"
                raise
        return self.built


@pytest.fixture(scope="module")
def scenario(tmp_path_factory: pytest.TempPathFactory) -> LazyScenario:
    """The module's world, built on first use inside a test body (as `test_framework_update_issue.py`'s module-scoped
    `framework_source` defers its build)."""
    return LazyScenario(factory=tmp_path_factory)


def assert_engine_present() -> None:
    assert ENTRY_SCRIPT.is_file(), MISSING_ENTRY_SCRIPT


# --- Reading the records --------------------------------------------------------------------------------------------


def report(*, failures: Mapping[str, Sequence[str]]) -> str:
    return LINE_FEED.join(f"{name}: {problem}" for name, problems in failures.items() for problem in problems)


def per_project(*, built: Scenario, judge: Callable[..., List[str]]) -> Dict[str, List[str]]:
    """`judge(run=..., built=...)` of each project, for the projects it finds a failure in."""
    found: Dict[str, List[str]] = {}
    for name, run in built.runs.items():
        problems = judge(run=run, built=built)
        if problems:
            found[name] = problems
    return found


def missing(*, run: ProjectRun, what: str) -> str:
    stopped = f"; the sequence stopped: {run.problem}" if run.problem else ""
    return f"{what} is not recorded{stopped}"


def expected_of(*, run: ProjectRun, built: Scenario, tag: str) -> Dict[str, Tuple[str, bytes]]:
    """The framework files of `tag` for `run`'s trees and groups."""
    release = built.framework.releases[tag]
    return installed_files(release=release, trees=run.spec.trees, groups=run.spec.groups)


def exit_failures(*, run: ProjectRun, key: str, status: int) -> List[str]:
    step = run.steps.get(key)
    if step is None:
        return [missing(run=run, what=key)]
    return [] if step.status == status else [f"{key} exits {step.status}, not {status}: {step.described()}"]


def lines_failures(*, run: ProjectRun, key: str, status: int, lines: Sequence[str]) -> List[str]:
    """`key` exited `status` and printed exactly `lines`."""
    failures = exit_failures(run=run, key=key, status=status)
    step = run.steps.get(key)
    if step is not None and step.lines() != list(lines):
        failures.append(f"{key} prints {step.lines()}, not {list(lines)}")
    return failures


def verify_entry(*, line: str) -> Optional[Tuple[str, str]]:
    """A `verify` line as its word and its path, None when it is not one."""
    for word in VERIFY_WORDS:
        rest = line[len(word) :]
        if line.startswith(word) and len(rest) > 1 and rest[0] in WORD_SEPARATORS:
            return word, rest[1:]
    return None


def entries_failures(*, run: ProjectRun, key: str, status: int, entries: Sequence[Tuple[str, str]]) -> List[str]:
    """`key`, a `verify`, exited `status` and printed exactly the lines of `entries` (a word and a path each)."""
    failures = exit_failures(run=run, key=key, status=status)
    step = run.steps.get(key)
    if step is None:
        return failures
    found = [verify_entry(line=line) for line in step.lines()]
    if None in found or sorted(entry for entry in found if entry is not None) != sorted(entries):
        failures.append(f"{key} prints {step.lines()}, not the lines of {sorted(entries)}")
    return failures


def source_forms(*, framework: FrameworkRecord) -> List[str]:
    """The forms of the source a line could carry: its URL, and its path as given and resolved, native and POSIX."""
    bare = framework.bare
    forms = {framework.url, str(bare), bare.as_posix(), str(bare.resolve()), bare.resolve().as_posix()}
    return sorted(forms, key=len, reverse=True)


def hygiene_failures(*, run: ProjectRun, built: Scenario) -> List[str]:
    """Each engine step that printed the source or a traceback (design D8 "Source refusals", § Operability "Logs")."""
    forms = source_forms(framework=built.framework)
    failures: List[str] = []
    for key, step in run.steps.items():
        if key in OTHER_STEPS:
            continue
        if any(form in step.text() for form in forms):
            failures.append(f"{key} prints the source: {step.described()}")
        if TRACEBACK in step.log:
            failures.append(f"{key} prints a traceback: {step.described()}")
    return failures


def lock_document(*, data: Optional[bytes]) -> Tuple[Optional[Dict[str, Any]], str]:
    """The lock JSON `data` as an object, or None and why it is not one."""
    if data is None:
        return None, f"{LOCK_PATH} is not written"
    try:
        document = json.loads(s=data.decode(encoding=TEXT_ENCODING))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        return None, f"{LOCK_PATH} is not UTF-8 JSON: {error}"
    if not isinstance(document, dict):
        return None, f"{LOCK_PATH} is not a JSON object: {document!r}"
    return document, ""


def lock_failures(*, snapshot: Mapping[str, Optional[bytes]], expected: Mapping[str, Any]) -> List[str]:
    """Each member of `expected` the lock JSON in `snapshot` does not hold (AC-2.1, AC-5.2)."""
    document, problem = lock_document(data=snapshot.get(LOCK_PATH))
    if document is None:
        return [problem]
    return [
        f"{LOCK_PATH} {name} is {document.get(name)!r}, not {value!r}"
        for name, value in expected.items()
        if document.get(name) != value
    ]


def expected_lock(
    *, run: ProjectRun, files: Mapping[str, Tuple[str, bytes]], tag: str, merge: Sequence[str]
) -> Dict[str, Any]:
    return {
        FIELD_RELEASE_TAG: tag,
        FIELD_GROUPS: sorted(run.spec.groups),
        FIELD_FILES: {path: source for path, (source, _) in files.items()},
        FIELD_LEFT_TO_MERGE: sorted(merge),
    }


def checksum_file(*, files: Mapping[str, Tuple[str, bytes]]) -> bytes:
    """The checksum file of `files`, computed with `hashlib`: one `<sha256>␠␠<path>` LF line per path, sorted."""
    text = "".join(CHECKSUM_LINE.format(digest=sha256_hex(data=files[path][1]), path=path) for path in sorted(files))
    return text.encode(encoding=TEXT_ENCODING)


def recorded_digests(*, snapshot: Mapping[str, Optional[bytes]]) -> Dict[str, str]:
    """The checksum file in `snapshot`, read by the test itself in GNU's untagged format: path to digest."""
    data = snapshot.get(CHECKSUM_PATH) or b""
    digests: Dict[str, str] = {}
    for line in data.decode(encoding=TEXT_ENCODING, errors="replace").splitlines():
        match = GNU_CHECK_LINE_RE.fullmatch(string=line)
        if match is not None:
            digests[match.group(GNU_NAME_GROUP)] = match.group(GNU_DIGEST_GROUP)
    return digests


def gnu_check(*, snapshot: Mapping[str, Optional[bytes]]) -> List[Tuple[str, str]]:
    """What `sha256sum --check` reports for the checksum file in `snapshot`, read by the test itself in GNU's untagged
    format, independent of `checksums.parse_checksums`: each line's name and verdict, over the file's raw bytes."""
    data = snapshot.get(CHECKSUM_PATH)
    if data is None:
        return [(CHECKSUM_PATH, CHECK_UNREADABLE)]
    if not data.endswith(LF):
        return [(CHECKSUM_PATH, CHECK_MALFORMED)]
    verdicts: List[Tuple[str, str]] = []
    for line in data.decode(encoding=TEXT_ENCODING)[: -len(LINE_FEED)].split(sep=LINE_FEED):
        match = GNU_CHECK_LINE_RE.fullmatch(string=line)
        if match is None:
            verdicts.append((line, CHECK_MALFORMED))
            continue
        name = match.group(GNU_NAME_GROUP)
        content = snapshot.get(name)
        if content is None:
            verdicts.append((name, CHECK_UNREADABLE))
            continue
        same = sha256_hex(data=content) == match.group(GNU_DIGEST_GROUP)
        verdicts.append((name, CHECK_OK if same else CHECK_FAILED))
    return verdicts


def snapshots_of(*, run: ProjectRun, keys: Sequence[str]) -> Tuple[List[Snapshot], List[str]]:
    """The snapshots `keys` of `run` in order and no failure, or no snapshot and the failure of each one missing."""
    absent = [missing(run=run, what=key) for key in keys if key not in run.snapshots]
    if absent:
        return [], absent
    return [run.snapshots[key] for key in keys], []


def under(*, snapshot: Mapping[str, Optional[bytes]], directory: str) -> List[str]:
    return sorted(path for path in snapshot if path == directory or path.startswith(f"{directory}/"))


def difference(*, a: Collection[str], b: Collection[str]) -> str:
    """How the path set `a` differs from the expected set `b`."""
    return f"{sorted(set(b) - set(a))} missing, {sorted(set(a) - set(b))} not expected"


# --- AC-11.1: the repositories --------------------------------------------------------------------------------------


def release_blob_failures(*, framework: FrameworkRecord, tag: str) -> List[str]:
    """Each way the bare repository's tree of `tag` is not the fixture's release: its paths, and each blob's id
    against the id of the fixture's bytes."""
    tree = framework.trees.get(tag, {})
    files = framework.releases[tag]
    if sorted(tree) != sorted(files):
        only_tree = sorted(set(tree) - set(files))
        only_fixture = sorted(set(files) - set(tree))
        return [f"release {tag}: only in the bare repository {only_tree}; only in the fixture {only_fixture}"]
    wrong = sorted(path for path, data in files.items() if tree[path] != blob_id(data=data, length=len(tree[path])))
    return [f"release {tag}: these blobs are not the fixture's bytes: {wrong}"] if wrong else []


def layout_source_failures(*, framework: FrameworkRecord) -> List[str]:
    """Each row of the fixture layout that maps no file of a release (design D5: every exact source exists in the
    release and every prefix maps a blob); the engine's entry script is the first exact source."""
    failures: List[str] = []
    for tag, files in framework.releases.items():
        for row in FIXTURE_ROWS:
            if not any(row.target_of(path=path) is not None for path in files):
                failures.append(f"release {tag}: the fixture layout's source {row.source} maps no file of it")
    return failures


def delta_failures(*, framework: FrameworkRecord) -> List[str]:
    """Each tree whose rows the newer release does not change, add and remove a file of, and the Kiro rewrite source
    when it is not among the changed files with its rewrite applied."""
    failures: List[str] = []
    older_release = framework.releases[OLDER_TAG]
    newer_release = framework.releases[NEWER_TAG]
    for tree in (fx.TREE_SHARED, fx.TREE_CLAUDE, fx.TREE_KIRO):
        older = tree_files(release=older_release, tree=tree)
        newer = tree_files(release=newer_release, tree=tree)
        changed = [path for path in older if path in newer and older[path][1] != newer[path][1]]
        added = [path for path in newer if path not in older]
        removed = [path for path in older if path not in newer]
        if not (changed and added and removed):
            failures.append(f"the {tree} rows change {changed}, add {added} and remove {removed}: one is empty")
    kiro = tree_files(release=newer_release, tree=fx.TREE_KIRO)
    if kiro.get(KIRO_GUIDE_TARGET) != (GUIDE_SOURCE, GUIDE_NEWER_KIRO):
        failures.append(f"{KIRO_GUIDE_TARGET} is {kiro.get(KIRO_GUIDE_TARGET)!r}, not the rewritten {GUIDE_SOURCE}")
    if rewritten(content=GUIDE_OLDER) != GUIDE_OLDER_KIRO or rewritten(content=GUIDE_NEWER) != GUIDE_NEWER_KIRO:
        failures.append("D6's kiro rewrite of the guide is not the fixture's literal")
    return failures


def plan_literal_failures(*, framework: FrameworkRecord) -> List[str]:
    """Each project whose literal plan (`PLAN_PARTS`) is not the plan AC-4.5's clauses give its fixture state."""
    failures: List[str] = []
    for spec in PROJECTS:
        locked = installed_files(release=framework.releases[OLDER_TAG], trees=spec.trees, groups=spec.groups)
        target = installed_files(release=framework.releases[NEWER_TAG], trees=spec.trees, groups=spec.groups)
        predicted = predicted_plan(locked=locked, target=target, edited=(SHARED_EDITED_TARGET,))
        if predicted != expected_plan(spec=spec):
            failures.append(f"{spec.name}: AC-4.5 gives the plan {predicted}, the literal {expected_plan(spec=spec)}")
    return failures


def framework_failures(*, framework: FrameworkRecord) -> List[str]:
    """Each way the bare framework repository is not AC-11.1's: bare, every tag, the release tags on `main` and the
    side tag not, each release's tree the fixture's, and the fixture's layout and delta as the design describes."""
    failures: List[str] = []
    if framework.bare_answer != TRUE:
        failures.append(f"{framework.bare} answers {framework.bare_answer!r} to rev-parse --is-bare-repository")
    all_refs = sorted(f"{TAGS_PREFIX}{tag}" for tag in ALL_TAGS)
    if framework.tags != all_refs:
        failures.append(f"the bare repository holds the tags {framework.tags}, not {all_refs}")
    main_refs = sorted(f"{TAGS_PREFIX}{tag}" for tag in MAIN_TAGS)
    if framework.tags_on_main != main_refs:
        failures.append(f"main of the bare repository holds {framework.tags_on_main}, not {main_refs}")
    for tag in ALL_TAGS:
        failures.extend(release_blob_failures(framework=framework, tag=tag))
    failures.extend(layout_source_failures(framework=framework))
    failures.extend(delta_failures(framework=framework))
    failures.extend(plan_literal_failures(framework=framework))
    return failures


def origin_failures(*, run: ProjectRun, built: Scenario) -> List[str]:
    """Each way `run`'s project is not AC-11.1's: its `origin` a missing path that any contact fails on, its trees
    present and its `.gitignore` committed."""
    failures: List[str] = []
    if run.origin_url != run.origin.as_posix() or run.origin.exists():
        failures.append(f"origin is {run.origin_url!r}, not the missing path {run.origin.as_posix()}")
    contact = run.origin_contact
    if contact is None or contact.returncode == GIT_SUCCESS:
        failures.append(f"git ls-remote origin did not fail: {contact}")
    absent = [fx.TREE_DIRS[tree] for tree in run.spec.trees if not (run.root / fx.TREE_DIRS[tree]).is_dir()]
    if absent:
        failures.append(f"the trees {absent} are not present")
    if (run.root / fx.GITIGNORE).read_bytes() != fx.GITIGNORE_BYTES:
        failures.append(f"{fx.GITIGNORE} is not {fx.GITIGNORE_BYTES!r}")
    return failures


def test_fixture_repositories(scenario: LazyScenario) -> None:
    """AC-11.1: a local bare framework repository whose `main` carries the older and the newer release tag, and whose
    releases ship the engine the fixture layout maps; and a Claude-only, a Kiro-only and a dual project, each with an
    `origin` that any contact fails on."""
    built = scenario.result()
    failures = [] if ENTRY_SCRIPT.is_file() else [MISSING_ENTRY_SCRIPT]
    failures.extend(framework_failures(framework=built.framework))
    for name, problems in per_project(built=built, judge=origin_failures).items():
        failures.extend(f"{name}: {problem}" for problem in problems)
    assert failures == [], LINE_FEED.join(failures)


# --- AC-11.2: install, verify, status, plan, apply, verify ----------------------------------------------------------


def status_failures(*, run: ProjectRun, built: Scenario) -> List[str]:
    """`status` exited 0 and printed the tag line, then each install path the lock records, sorted (AC-7.1)."""
    failures = exit_failures(run=run, key=STEP_STATUS, status=EXIT_SUCCESS)
    step = run.steps.get(STEP_STATUS)
    if step is None:
        return failures
    lines = step.lines()
    if not lines or OLDER_TAG not in lines[0].split():
        failures.append(f"status's first line does not hold {OLDER_TAG} as a field: {lines[:1]}")
    paths = sorted(expected_of(run=run, built=built, tag=OLDER_TAG))
    if lines[1:] != paths:
        failures.append(f"status prints the paths {lines[1:]}, not {paths}")
    return failures


def apply_effect_failures(*, run: ProjectRun, built: Scenario) -> List[str]:
    """`apply`'s effect in the worktree (AC-5.1, AC-5.2): exactly the planned paths and the lock files changed, the
    `replace` and `add` files hold the target's bytes, the `remove` paths are gone, and the lock names the target."""
    snapshots, failures = snapshots_of(run=run, keys=(SNAPSHOT_BEFORE_APPLY, SNAPSHOT_AFTER_APPLY))
    if failures:
        return failures
    before, after = snapshots
    plan = expected_plan(spec=run.spec)
    expected = sorted({*plan[REPLACE], *plan[ADD], *plan[REMOVE], *LOCK_FILES})
    actual = changed_paths(before=before, after=after)
    if actual != expected:
        failures.append(
            f"apply did not change exactly the planned paths and the lock: {difference(a=actual, b=expected)}"
        )
    target = expected_of(run=run, built=built, tag=NEWER_TAG)
    written = (*plan[REPLACE], *plan[ADD])
    wrong = sorted(path for path in written if path not in target or after.get(path) != target[path][1])
    if wrong:
        failures.append(f"apply did not write the target's bytes at {wrong}")
    present = sorted(path for path in plan[REMOVE] if path in after)
    if present:
        failures.append(f"apply left the remove paths {present}")
    lock = expected_lock(run=run, files=target, tag=NEWER_TAG, merge=plan[CHANGED_SINCE_INSTALL])
    failures.extend(lock_failures(snapshot=after, expected=lock))
    return failures


def update_failures(*, run: ProjectRun, built: Scenario) -> List[str]:
    """AC-11.2's six steps, each step's exit status and output, and the update's effect."""
    plan = expected_plan(spec=run.spec)
    failures = exit_failures(run=run, key=STEP_INSTALL, status=EXIT_SUCCESS)
    failures.extend(lines_failures(run=run, key=STEP_VERIFY_INSTALLED, status=EXIT_SUCCESS, lines=()))
    failures.extend(status_failures(run=run, built=built))
    if run.spec.source_from_settings:
        failures.extend(exit_failures(run=run, key=STEP_SET_SOURCE, status=EXIT_SUCCESS))
    failures.extend(lines_failures(run=run, key=STEP_PLAN, status=EXIT_SUCCESS, lines=plan_lines(plan=plan)))
    failures.extend(exit_failures(run=run, key=STEP_APPLY, status=EXIT_SUCCESS))
    failures.extend(apply_effect_failures(run=run, built=built))
    merge = [(WORD_LEFT_TO_MERGE, path) for path in plan[CHANGED_SINCE_INSTALL]]
    failures.extend(entries_failures(run=run, key=STEP_VERIFY_APPLIED, status=EXIT_SUCCESS, entries=merge))
    failures.extend(hygiene_failures(run=run, built=built))
    return failures


def test_install_and_update(scenario: LazyScenario) -> None:
    """AC-11.2: in each project, `install` of the older release exits 0; `verify --offline` exits 0 and names nothing;
    `status` prints the tag and the sorted install paths; `plan --release` of the newer release prints exactly the
    fixture's lines; `apply` in the clean `framework-update-v2000.01.03` worktree exits 0 with exactly the planned
    effect; `verify --offline` then exits 0 listing only the edited path as left to merge. No engine step prints the
    source or a traceback."""
    assert_engine_present()
    built = scenario.result()
    failures = per_project(built=built, judge=update_failures)
    assert failures == {}, report(failures=failures)


# --- AC-2.3 with AC-1.1 and AC-1.3: what install wrote --------------------------------------------------------------


def marker_failures(*, run: ProjectRun, built: Scenario, snapshot: Mapping[str, Optional[bytes]]) -> List[str]:
    """Each present tree whose marker is not one line `<commit of v2000.01.02> <date> v2000.01.02` LF, the date one of
    those read around the call (AC-1.3, UB-2)."""
    commit = built.framework.commits[OLDER_TAG]
    failures: List[str] = []
    for tree in run.spec.trees:
        path = f"{fx.TREE_DIRS[tree]}/{MARKER_NAME}"
        data = snapshot.get(path)
        if data is None:
            failures.append(f"{path} is not written")
            continue
        fields = data.decode(encoding=TEXT_ENCODING, errors="replace").rstrip(LINE_FEED).split(sep=MARKER_SEPARATOR)
        one_line = data.endswith(LF) and data.count(LF) == 1 and len(fields) == MARKER_FIELDS
        if not one_line or fields[0] != commit or fields[1] not in run.dates or fields[2] != OLDER_TAG:
            failures.append(f"{path} holds {data!r}, not one line {commit} <{' or '.join(run.dates)}> {OLDER_TAG}")
    return failures


def sha256sum_failures(*, run: ProjectRun, files: Mapping[str, Tuple[str, bytes]]) -> List[str]:
    """On Linux: `sha256sum` is on PATH and `sha256sum --check` right after install reported every line `OK`."""
    if not on_linux():
        return []
    if shutil.which(cmd=SHA256SUM_PROGRAM) is None:
        return [f"{SHA256SUM_PROGRAM} is not on PATH on Linux (design § Testing Strategy, Checksum oracle)"]
    failures = exit_failures(run=run, key=STEP_SHA256SUM, status=EXIT_SUCCESS)
    step = run.steps.get(STEP_SHA256SUM)
    expected = [(path, CHECK_OK) for path in sorted(files)]
    if step is not None and fx.sha256sum_results(output=step.output) != expected:
        failures.append(f"{STEP_SHA256SUM} prints {step.lines()}, not every file of {expected} OK")
    return failures


def install_failures(*, run: ProjectRun, built: Scenario) -> List[str]:
    """`install`'s effect: exactly the framework files, the lock files and the markers written, nothing removed, each
    file's installed content, the lock's tag, groups and files, the markers, and every checksum line `OK`."""
    failures = exit_failures(run=run, key=STEP_INSTALL, status=EXIT_SUCCESS)
    snapshots, absent = snapshots_of(run=run, keys=(SNAPSHOT_BEFORE_INSTALL, SNAPSHOT_AFTER_INSTALL))
    if absent:
        return [*failures, *absent]
    before, after = snapshots
    files = expected_of(run=run, built=built, tag=OLDER_TAG)
    markers = [f"{fx.TREE_DIRS[tree]}/{MARKER_NAME}" for tree in run.spec.trees]
    written = sorted(path for path, data in after.items() if data is not None and before.get(path) != data)
    expected = sorted({*files, *LOCK_FILES, *markers})
    if written != expected:
        failures.append(f"install did not write exactly the release's files: {difference(a=written, b=expected)}")
    removed = sorted(set(before) - set(after))
    if removed:
        failures.append(f"install removed {removed}")
    wrong = sorted(path for path, (_, content) in files.items() if after.get(path) != content)
    if wrong:
        failures.append(f"these files do not hold their installed content: {wrong}")
    failures.extend(
        lock_failures(snapshot=after, expected=expected_lock(run=run, files=files, tag=OLDER_TAG, merge=()))
    )
    failures.extend(marker_failures(run=run, built=built, snapshot=after))
    verdicts = gnu_check(snapshot=after)
    if verdicts != [(path, CHECK_OK) for path in sorted(files)]:
        failures.append(f"the GNU-format check of {CHECKSUM_PATH} reports {[v for v in verdicts if v[1] != CHECK_OK]}")
    failures.extend(sha256sum_failures(run=run, files=files))
    return failures


def test_install(scenario: LazyScenario) -> None:
    """AC-2.3 (with AC-1.1 and AC-1.3): in each project, `install` wrote exactly the release's framework files for its
    trees and groups, each with its installed content, both lock files and one marker per present tree; and right
    after it, a GNU-format reader of the test's own finds every checksum line `OK`, as `sha256sum --check` does on
    Linux, where it must be on PATH."""
    assert_engine_present()
    built = scenario.result()
    failures = per_project(built=built, judge=install_failures)
    assert failures == {}, report(failures=failures)


# --- AC-3.5: the checksum oracle ------------------------------------------------------------------------------------


def raw_digest_failures(*, snapshot: Mapping[str, Optional[bytes]], paths: Collection[str], verb: str) -> List[str]:
    """Each of `paths` whose raw bytes in `snapshot` do not hash to its line of the checksum file `verb` wrote."""
    recorded = recorded_digests(snapshot=snapshot)
    wrong = sorted(
        path
        for path in paths
        if snapshot.get(path) is None or sha256_hex(data=snapshot.get(path) or b"") != recorded.get(path)
    )
    return [f"after {verb}, the raw bytes of {wrong} do not hash to their checksum lines"] if wrong else []


def checksum_failures(*, run: ProjectRun, built: Scenario) -> List[str]:
    """The checksum file of `install` and of `apply` against the one computed from the release blobs, and the raw
    bytes of every file each verb wrote against its line."""
    install_snapshots, failures = snapshots_of(run=run, keys=(SNAPSHOT_AFTER_INSTALL,))
    apply_snapshots, absent = snapshots_of(run=run, keys=(SNAPSHOT_AFTER_APPLY,))
    if failures or absent:
        return [*failures, *absent]
    after_install, after_apply = install_snapshots[0], apply_snapshots[0]
    older = expected_of(run=run, built=built, tag=OLDER_TAG)
    newer = expected_of(run=run, built=built, tag=NEWER_TAG)
    for verb, snapshot, files in ((VERB_INSTALL, after_install, older), (VERB_APPLY, after_apply, newer)):
        expected = checksum_file(files=files)
        held = snapshot.get(CHECKSUM_PATH)
        if held != expected:
            lines = difference(
                a=(held or b"").decode(encoding=TEXT_ENCODING, errors="replace").split(sep=LINE_FEED),
                b=expected.decode(encoding=TEXT_ENCODING).split(sep=LINE_FEED),
            )
            failures.append(f"after {verb}, {CHECKSUM_PATH} is not the file computed from the release blobs: {lines}")
    failures.extend(raw_digest_failures(snapshot=after_install, paths=list(older), verb=VERB_INSTALL))
    plan = expected_plan(spec=run.spec)
    failures.extend(raw_digest_failures(snapshot=after_apply, paths=[*plan[REPLACE], *plan[ADD]], verb=VERB_APPLY))
    return failures


def test_checksums_match_release(scenario: LazyScenario) -> None:
    """AC-3.5: on this runner, the bare repository's blobs are the fixture's bytes (their git object ids); the checksum
    file `install` wrote equals the one computed with `hashlib` from the older release's blobs for the project's trees
    and groups, and the one `apply` wrote the newer release's, the edited file at its target digest; and every file
    either verb wrote hashes, over its raw bytes on disk, to its line."""
    assert_engine_present()
    built = scenario.result()
    failures: Dict[str, List[str]] = {}
    blobs = [
        problem
        for tag in (OLDER_TAG, NEWER_TAG)
        for problem in release_blob_failures(framework=built.framework, tag=tag)
    ]
    if blobs:
        failures["framework"] = blobs
    failures.update(per_project(built=built, judge=checksum_failures))
    assert failures == {}, report(failures=failures)


# --- AC-11.3: the edited file ---------------------------------------------------------------------------------------


def edited_plan_failures(*, run: ProjectRun) -> List[str]:
    """`plan` exited 0 and printed the edited file's `changed since install` line (AC-4.5)."""
    failures = exit_failures(run=run, key=STEP_PLAN, status=EXIT_SUCCESS)
    plan = run.steps.get(STEP_PLAN)
    line = f"{CHANGED_SINCE_INSTALL}{PLAN_SEPARATOR}{SHARED_EDITED_TARGET}"
    if plan is not None and line not in plan.lines():
        failures.append(f"plan does not print {line!r}: {plan.described()}")
    return failures


def edited_apply_failures(*, run: ProjectRun) -> List[str]:
    """`apply` left the edited file's bytes; its lock lists the file alone as left to the merge, and its checksum file
    records the file at the target digest, the base the next update merges from (AC-5.1, AC-5.2)."""
    snapshots, failures = snapshots_of(run=run, keys=(SNAPSHOT_BEFORE_APPLY, SNAPSHOT_AFTER_APPLY))
    if failures:
        return failures
    held = [snapshot.get(SHARED_EDITED_TARGET) for snapshot in snapshots]
    if held != [EDITED_LOCALLY, EDITED_LOCALLY]:
        failures.append(f"{SHARED_EDITED_TARGET} holds {held} before and after apply, not {EDITED_LOCALLY!r} both")
    after = snapshots[1]
    document, problem = lock_document(data=after.get(LOCK_PATH))
    listed = None if document is None else document.get(FIELD_LEFT_TO_MERGE)
    if listed != [SHARED_EDITED_TARGET]:
        failures.append(f"the lock lists {listed} left to merge, not [{SHARED_EDITED_TARGET!r}] {problem}".rstrip())
    target_digest = sha256_hex(data=SHARED_EDITED_NEWER)
    if recorded_digests(snapshot=after).get(SHARED_EDITED_TARGET) != target_digest:
        failures.append(f"{CHECKSUM_PATH} does not record {SHARED_EDITED_TARGET} at the target digest {target_digest}")
    return failures


def edited_failures(*, run: ProjectRun, built: Scenario) -> List[str]:
    """The edited file: `verify --offline` names it alone and exits 20; `plan` names it `changed since install`;
    `apply` leaves its bytes and the lock lists it left to the merge; `verify --offline` then exits 0 listing it
    `left to merge` (AC-4.5, AC-5.1, AC-5.2, AC-6.1)."""
    edited = [(WORD_DIFFERS, SHARED_EDITED_TARGET)]
    failures = entries_failures(run=run, key=STEP_VERIFY_EDITED, status=EXIT_DRIFT, entries=edited)
    failures.extend(edited_plan_failures(run=run))
    failures.extend(edited_apply_failures(run=run))
    merge = [(WORD_LEFT_TO_MERGE, SHARED_EDITED_TARGET)]
    failures.extend(entries_failures(run=run, key=STEP_VERIFY_APPLIED, status=EXIT_SUCCESS, entries=merge))
    return failures


def test_edited_file(scenario: LazyScenario) -> None:
    """AC-11.3, a framework file edited after install: `verify --offline` names it, `plan` names it `changed since
    install`, `apply` leaves it unchanged, after which `verify --offline` lists it as `left to merge` and exits 0."""
    assert_engine_present()
    built = scenario.result()
    failures = per_project(built=built, judge=edited_failures)
    assert failures == {}, report(failures=failures)


# --- AC-11.3, AC-1.2: a Kiro-only install ---------------------------------------------------------------------------


def foreign_snapshot_failures(*, run: ProjectRun, snapshots: Sequence[Snapshot], absent: str) -> List[str]:
    """Each snapshot of `run` that holds a path under `absent`, and each of its checkouts where `absent` exists."""
    failures: List[str] = []
    for key, snapshot in zip((SNAPSHOT_AFTER_INSTALL, SNAPSHOT_AFTER_APPLY), snapshots):
        stray = under(snapshot=snapshot, directory=absent)
        if stray:
            failures.append(f"{key} holds paths under {absent}/: {stray}")
    failures.extend(f"{root / absent} exists" for root in (run.root, run.worktree) if (root / absent).exists())
    return failures


def foreign_record_failures(*, run: ProjectRun, after_apply: Snapshot, absent: str) -> List[str]:
    """A `plan` line or a lock entry under `absent`."""
    failures: List[str] = []
    plan = run.steps.get(STEP_PLAN)
    named = [line for line in (plan.lines() if plan else []) if f"{PLAN_SEPARATOR}{absent}/" in line]
    if plan is None or named:
        failures.append(f"plan names {named} under {absent}/, or did not run: {missing(run=run, what=STEP_PLAN)}")
    document, problem = lock_document(data=after_apply.get(LOCK_PATH))
    files = {} if document is None else document.get(FIELD_FILES, {})
    locked = [path for path in files if path.startswith(f"{absent}/")]
    if document is None or locked:
        failures.append(f"the lock records {locked} under {absent}/ {problem}")
    return failures


def foreign_tree_failures(*, run: ProjectRun, absent: str, own: str, own_bytes: Tuple[bytes, bytes]) -> List[str]:
    """No path under `absent` after install or after apply, in the plan or in the lock, while `own` holds its
    installed content of the older and then the newer release (AC-1.2, AC-1.1)."""
    snapshots, failures = snapshots_of(run=run, keys=(SNAPSHOT_AFTER_INSTALL, SNAPSHOT_AFTER_APPLY))
    if failures:
        return failures
    failures.extend(foreign_snapshot_failures(run=run, snapshots=snapshots, absent=absent))
    failures.extend(foreign_record_failures(run=run, after_apply=snapshots[1], absent=absent))
    held = (snapshots[0].get(own), snapshots[1].get(own))
    if held != own_bytes:
        failures.append(f"{own} holds {held} after install and after apply, not {own_bytes}")
    return failures


def test_kiro_only(scenario: LazyScenario) -> None:
    """AC-11.3 and AC-1.2: the Kiro-only project has no `.claude/` after install or after apply, and no plan line or
    lock entry under it, while its Kiro guide holds the rewritten bytes; the Claude-only project likewise has nothing
    under `.kiro/`."""
    assert_engine_present()
    built = scenario.result()
    failures: Dict[str, List[str]] = {}
    cases = (
        (KIRO_ONLY, fx.TREE_DIRS[fx.TREE_CLAUDE], KIRO_GUIDE_TARGET, (GUIDE_OLDER_KIRO, GUIDE_NEWER_KIRO)),
        (CLAUDE_ONLY, fx.TREE_DIRS[fx.TREE_KIRO], CLAUDE_GUIDE_TARGET, (GUIDE_OLDER, GUIDE_NEWER)),
    )
    for spec, absent, own, own_bytes in cases:
        problems = foreign_tree_failures(run=built.runs[spec.name], absent=absent, own=own, own_bytes=own_bytes)
        if problems:
            failures[spec.name] = problems
    assert failures == {}, report(failures=failures)


# --- AC-11.3: the refusals ------------------------------------------------------------------------------------------


def refusal_failures(*, run: ProjectRun, key: str, names: Sequence[str], why: str) -> List[str]:
    """`key` exited 22 with a reason that names each of `names` and holds no traceback, and changed no path."""
    failures = exit_failures(run=run, key=key, status=EXIT_REFUSED)
    step = run.steps.get(key)
    if step is None:
        return failures
    if not step.log.strip() or TRACEBACK in step.log:
        failures.append(f"{key} ({why}) prints no reason, or a traceback: {step.described()}")
    unnamed = [name for name in names if name not in step.text()]
    if unnamed:
        failures.append(f"{key} ({why}) does not name {unnamed}: {step.described()}")
    changed = run.changes.get(key)
    if changed != []:
        failures.append(f"{key} ({why}) changed {changed}")
    return failures


def refusals_failures(*, run: ProjectRun, built: Scenario) -> List[str]:
    failures: List[str] = []
    for refusal in PLAN_REFUSALS:
        failures.extend(refusal_failures(run=run, key=refusal.key, names=refusal.names, why=refusal.criterion))
    for key, why in APPLY_REFUSALS:
        failures.extend(refusal_failures(run=run, key=key, names=(), why=f"AC-5.3, {why}"))
    return failures


def test_refusals(scenario: LazyScenario) -> None:
    """AC-11.3 with AC-4.1 to AC-4.3, AC-5.3 and AC-10.3: in each project, `plan` of a string that is no release tag,
    of the side-branch tag, of a tag the source lacks and of an older tag exits 22 naming the tag (the older tag with
    the lock's); `apply` on `main`, beside an untracked file and on another release's branch exits 22; each prints a
    reason and leaves every project file, the lock and the markers as they were."""
    assert_engine_present()
    built = scenario.result()
    failures = per_project(built=built, judge=refusals_failures)
    assert failures == {}, report(failures=failures)


# --- AC-11.5: in the temporary directory, this checkout unchanged ---------------------------------------------------


def containment_failures(*, run: ProjectRun, built: Scenario) -> List[str]:
    """`run`'s project, worktree and cache lie in the scenario's directory; its `origin` was never created; no
    credential file is in the project or the worktree; and its sequence ran to the last step with `apply` exiting 0,
    so the containment judged is that of a whole install and update."""
    root = built.root.resolve()
    cache = run.root / GIT_DIR_NAME / CACHE_DIR_NAME
    failures = [
        f"{path} is not under {root}" for path in (run.root, run.worktree, cache) if root not in path.resolve().parents
    ]
    if not cache.is_dir() or not any(cache.iterdir()):
        failures.append(f"{cache} holds no cache: the engine kept no cache in the project's git directory")
    if run.origin.exists():
        failures.append(f"{run.origin} exists: something created the project's origin")
    found = [
        path for base in (run.root, run.worktree) if base.is_dir() for path in base.rglob(pattern=CREDENTIALS_DIR_NAME)
    ]
    if found:
        failures.append(f"credential paths exist: {found}")
    if run.problem is not None or STEP_VERIFY_APPLIED not in run.steps:
        failures.append(f"the sequence did not run to {STEP_VERIFY_APPLIED!r}: {run.problem}")
    failures.extend(exit_failures(run=run, key=STEP_APPLY, status=EXIT_SUCCESS))
    return failures


def test_repositories_in_tmp_checkout_unchanged(scenario: LazyScenario) -> None:
    """AC-11.5: every repository and project lies in pytest's temporary directory, the source is a file URL, no
    `origin` was reached, no credential file exists, and `git status --porcelain -- .claude .kiro config` of this
    checkout prints the same after the run as before it; the run judged is a whole one, its `apply` exiting 0."""
    assert_engine_present()
    built = scenario.result()
    root = built.root.resolve()
    failures: Dict[str, List[str]] = {}
    framework = built.framework
    problems = [
        f"{path} is not under {root}" for path in (framework.work, framework.bare) if root not in path.resolve().parents
    ]
    if built.basetemp.resolve() not in root.parents:
        problems.append(f"{root} is not under pytest's temporary directory {built.basetemp}")
    if framework.url != framework.bare.as_uri() or not framework.url.startswith("file:"):
        problems.append(f"the source {framework.url} is not the bare repository's file URL")
    if built.checkout_after != built.checkout_before:
        problems.append(
            f"this checkout's .claude, .kiro and config changed: before {built.checkout_before!r}, "
            f"after {built.checkout_after!r}"
        )
    if problems:
        failures["the run"] = problems
    failures.update(per_project(built=built, judge=containment_failures))
    assert failures == {}, report(failures=failures)
