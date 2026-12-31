"""Shared fixtures of the installer engine's suites (issue #168, design § Testing Strategy "Unit and component").

Loaded by path (``importlib.util.spec_from_file_location``) and registered in ``sys.modules`` under its own name, as
the wrapper suites load ``github_wrapper_fixtures.py``; never collected, since its name matches no ``test_*.py``
pattern. It holds no test.

Loading the engine: ``load_installer(monkeypatch=...)`` takes the ``pytest.MonkeyPatch`` of the
``pytest.MonkeyPatch.context()`` the calling test opens in its own body (the ``tasks.md`` preamble). Through it, it
prepends ``src/payload/scripts`` to ``sys.path`` and sets aside, until that context ends, every cached
``framework_installer`` module or sibling script (``framework_update_check``, ``framework_settings``,
``suite_semaphore``, ``setup_hooks``) imported from another directory, then imports the package. A missing package
fails the calling test on an assertion. ``Installer.module`` imports one engine module and ``Installer.sibling`` one
sibling script the same way, asserting the file, the file it was imported from and each name the test reads.

The framework: ``make_framework(tmp_path=..., releases=...)`` commits each ``Release`` on ``main`` of a work repository
and tags it (annotated). It then commits ``SIDE_TAG`` on a detached side commit that ``main`` does not contain, and
pushes ``main`` and every tag into a bare ``framework.git``. Each release of ``FIXTURE_RELEASES`` ships
``fixture_layout()`` at ``LAYOUT_PATH``: an exact row, a prefix row, a prefix row with ``exclude``, a ``group`` row, a
``rewrite`` row and an ``executable`` row over the three trees, plus one source no row maps and one source committed
with mode ``100755``. ``INSTALLED`` holds the literal expectations: what each part (a tree or a group) installs at each
release. ``INSTALL_SOURCES`` maps each install path to its source path, and ``EXECUTABLE_TARGETS`` lists the install
paths written with mode 0o755.

The classed release (issue #170, design D2, D3): ``CLASSED_RELEASE`` (``CLASSED_TAG``) holds the newer release's files
under ``classed_layout()``, so it installs what ``INSTALLED[NEWER_TAG]`` holds. Its rows of ``CLASSED_ROW_CLASSES``
give a class (an exact row ``merged``, two prefix rows ``seeded`` and ``tolerant``, one ``managed`` explicitly), and
its ``structured`` member names D3's three targets, each with a source of ``CLASSED_STRUCTURED`` that no row maps.
``CLASSED_FILE_CLASSES`` is the class of each install path it maps. Its successor ``CLASSED_LATER_RELEASE``
(``CLASSED_LATER_TAG``, design D5, D9, D10) changes ``tool.py``, ``hooks.py``, both rules and the guide, drops
``lib/util.py``, and gives its rows the classed release's classes but none to the row of ``tool.py``; its layout has
no ``structured`` member. ``CLASSED_LATER_INSTALLED`` is what it installs for every part, and
``CLASSED_LATER_FILE_CLASSES`` the class of each install path it maps.

The merge (issue #170, design D4, D6, D10): ``MERGING_RELEASE`` (``MERGING_TAG``) and its successor
``MERGING_LATER_RELEASE`` (``MERGING_LATER_TAG``) give their rows the classed release's classes, so ``tool.py`` is
``merged``, and have no ``structured`` member; ``tool.py`` holds ``MERGING_TOOL``, three lines apart, and the successor
changes only its last line (``MERGING_TOOL_LATER``). ``MERGING_INSTALLED`` and ``MERGING_LATER_INSTALLED`` are what
each installs for every part, and ``MERGING_FILE_CLASSES`` the class of each install path. The classed release's
structured successor ``STRUCTURED_LATER_RELEASE`` (``STRUCTURED_LATER_TAG``) is the classed release with other bytes in
its three structured sources (``STRUCTURED_LATER_STRUCTURED``): it keeps some of the classed release's framework
entries, drops others and adds new ones.

The project: ``make_project(tmp_path=..., trees=...)`` is a ``git init`` project whose ``origin`` is a path that does
not exist. It holds a committed ``.gitignore`` of ``__pycache__/`` and one committed project file in each present tree,
so a linked worktree of it has the tree too.

The adoption fixtures (issue #169, design § Testing Strategy "New fixtures", DL-019), on tags of their own
(``ADOPTION_*_TAG``): ``make_adoption_framework(tmp_path=...)`` builds an ``AdoptionFrameworkFixture``, a
``FrameworkFixture`` that publishes its own side tag. Its ``main`` carries ``ADOPTION_OLDER_RELEASE`` and
``ADOPTION_NEWER_RELEASE``, which ship no ``layout.json`` and keep ``tool.py`` at ``MOVED_TOOL_SOURCE`` with other
content in each; then an untagged commit (``untagged_commit``) that changes one hook of the ``.githooks/`` row; then
``ADOPTION_TARGET_RELEASE``, the classed release with five hooks of that row added, and ``ADOPTION_LATER_RELEASE``,
which changes one hook. ``ADOPTION_SIDE_TAG`` orders before the target and tags a commit on top of the newer release,
which changes another hook, that ``main`` does not contain. ``ADOPTION_INSTALLED`` is what the target installs for each
part, ``ADOPTION_INSTALL_SOURCES`` each install path's source path in it, and ``ADOPTION_FILE_CLASSES`` its class.
``make_adoption_project(tmp_path=..., trees=..., marker_commit=...)`` is ``make_project``'s project with an install
committed on top: ``ADOPTION_PROJECT_FILES`` of its trees, each file but the pre-commit hook differing from the
target's, and, with ``marker_commit``, each present tree's marker naming that commit and no release tag.

Snapshots: ``snapshot(root=...)`` maps each path outside ``.git`` to its bytes (a directory to None, a link to its
target). ``snapshot_with_git(root=...)`` also maps ``.git/``, except ``.git/framework-cache/`` (AC-1.4).

Seams: ``recording_processes()`` records every ``subprocess.run`` call and every ``subprocess.Popen`` (a run starts
one) with its argv, its keyword arguments and the bytes it hands the child on standard input, and delegates each to
the real call. ``recording_opens()`` records every path opened, as ``test_framework_update_check.py``'s seam does.
``isolation_failures`` judges the recorded git processes against § Git calls. Build every fixture before a recording
block: the fixtures' own git calls start processes too.

Every fixture repository is real git under ``tmp_path`` with the options of ``UpdateProject.identity``
(``test_framework_update_check_e2e.py``), git asserted on PATH, every child bounded and run with this process's
environment less every ``GIT_`` variable.
"""

from __future__ import annotations

import builtins
import contextlib
import hashlib
import importlib
import io
import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, Callable, Dict, FrozenSet, Iterator, List, Mapping, Optional, Sequence, Tuple

import pytest

# --- Where the engine lives -----------------------------------------------------------------------------------------
PAYLOAD_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PAYLOAD_ROOT / "scripts"
PACKAGE = "framework_installer"
PACKAGE_DIR = SCRIPTS_DIR / PACKAGE
PACKAGE_INIT = PACKAGE_DIR / "__init__.py"
MODULE_SEPARATOR = "."
SCRIPT_SUFFIX = ".py"
#: The scripts beside the package that the engine imports by name (design D9; `setup_hooks`, issue #209 design C3),
#: and the one they import.
SIBLING_MODULES: FrozenSet[str] = frozenset(
    {"framework_update_check", "framework_settings", "suite_semaphore", "setup_hooks"}
)
MISSING_PACKAGE = f"{PACKAGE_INIT} is not a file: the installer engine package is not written yet (issue #168)"
MISSING_MODULE = "{path} is not a file: {module} is not written yet (issue #168, design § Components)"
FOREIGN_MODULE = "{module} was imported from {loaded}, not from {path}"
UNDEFINED_NAME = "{module} defines no {name} (design § Components)"
ATTRIBUTE_FILE = "__file__"

# --- Git and the children -------------------------------------------------------------------------------------------
#: The real `subprocess.run`, taken at import, for the fixtures' own git calls.
REAL_RUN = subprocess.run
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: the installer fixtures and the engine need it"
GIT_SUCCESS = 0
CHILD_TIMEOUT_SECONDS = 120
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
COMMAND_FLAG = "-c"
#: The options with which a fixture's git starts no automatic maintenance or garbage collection, detached or not.
NO_AUTOMATIC_MAINTENANCE = ("maintenance.auto=false", "gc.auto=0")
DIRECTORY_FLAG = "-C"
OPTION_PREFIX = "-"
GIT_VARIABLE_PREFIX = "GIT_"
TRUNK = "main"
ORIGIN = "origin"
INIT = ("init", "--quiet", "-b", TRUNK)
INIT_BARE = ("init", "--quiet", "--bare", "-b", TRUNK)
ADD_ALL = ("add", "--all")
COMMIT = ("commit", "--quiet", "--allow-empty", "-m")
TAG_ANNOTATED = ("tag", "-a", "-m")
REMOTE_ADD = ("remote", "add", ORIGIN)
PUSH_TRUNK_AND_TAGS = ("push", "--quiet", "--tags", ORIGIN, TRUNK)
CHECKOUT = ("checkout", "--quiet")
CHECKOUT_DETACHED = ("checkout", "--quiet", "--detach")
MAKE_EXECUTABLE = ("update-index", "--chmod=+x", "--")
MAKE_PLAIN = ("update-index", "--chmod=-x", "--")
EXECUTE_BITS = stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
REV_PARSE_VERIFY = ("rev-parse", "--verify", "--quiet")
PEEL_TO_COMMIT = "^{commit}"
GIT_DIR_NAME = ".git"
#: Design D8 "Cache" (DL-013): `<git common dir>/framework-cache/<key>.git`, one bare cache per framework source.
CACHE_DIR_NAME = "framework-cache"
CACHE_SUFFIX = ".git"
CACHE_KEY_DIGITS = 16
GIT_DIR_OPTION = "--git-dir="
NO_OPTIONAL_LOCKS = "--no-optional-locks"
FSMONITOR_OFF = "core.fsmonitor=false"
CAT_FILE = "cat-file"
STATUS = "status"
#: § Git calls "Prefix": the options every git call of the engine starts with, right after the program.
ISOLATION_PREFIX: Tuple[str, ...] = (
    COMMAND_FLAG,
    "credential.helper=",
    COMMAND_FLAG,
    "credential.interactive=false",
    COMMAND_FLAG,
    "core.askPass=",
)
#: The git options before the subcommand that take the next element as their value.
GIT_VALUE_OPTIONS: FrozenSet[str] = frozenset({COMMAND_FLAG, DIRECTORY_FLAG})

# --- The fixture's directories and messages -------------------------------------------------------------------------
NO_HOOKS_DIR_NAME = "no-hooks"
FRAMEWORK_NAME = "framework"
WORK_SUFFIX = "-work"
BARE_SUFFIX = ".git"
PROJECT_NAME = "project"
MISSING_ORIGIN_SUFFIX = "-origin-missing.git"
RELEASE_COMMIT = "Release {tag}"
SIDE_COMMIT = "Commit a release main does not contain"
TAG_MESSAGE = "release {tag}"
PROJECT_COMMIT = "Start the project"

# --- Tags -----------------------------------------------------------------------------------------------------------
OLDER_TAG = "v2000.01.02"
NEWER_TAG = "v2000.01.03"
#: A release tag newer than every fixture release, on a side commit that `main` does not contain (AC-1.6, AC-4.2).
SIDE_TAG = "v2000.01.04"
#: A release tag the framework source does not hold (AC-4.2).
ABSENT_TAG = "v2000.01.05"

# --- Trees, groups and the rewrite (design D5) ----------------------------------------------------------------------
TREE_SHARED = "shared"
TREE_CLAUDE = "claude"
TREE_KIRO = "kiro"
GROUP_GITHUB = "github"
REWRITE_KIRO = "kiro"
TREE_DIRS: Mapping[str, str] = MappingProxyType({TREE_CLAUDE: ".claude", TREE_KIRO: ".kiro"})

# --- The fixture layout's fields (design D5) ------------------------------------------------------------------------
LAYOUT_PATH = "src/payload/scripts/framework_installer/layout.json"
LAYOUT_FORMAT_VALUE = 1
FIELD_FORMAT = "format"
FIELD_REWRITES = "rewrites"
FIELD_ROWS = "rows"
FIELD_SOURCE = "source"
FIELD_TARGET = "target"
FIELD_TREE = "tree"
FIELD_GROUP = "group"
FIELD_EXCLUDE = "exclude"
FIELD_REWRITE = "rewrite"
FIELD_EXECUTABLE = "executable"
JSON_INDENT = 2
#: setup-kiro `### 8A.1`'s `sed` program, as D6 orders it.
KIRO_REWRITE: Tuple[Tuple[str, str], ...] = (
    (".claude/rules/", ".kiro/steering/"),
    (".claude/hooks/", ".kiro/hooks-bin/"),
    (".claude/", ".kiro/"),
)

# --- The release sources and their contents -------------------------------------------------------------------------
#: The fixture framework's own files exist only in its temporary repositories, so their names are joined from this
#: repository's real directory: `test/test_layout.py` checks every framework path a live file names literally.
SCRIPTS_SOURCE_PREFIX = "src/payload/scripts/"
TOOL_SOURCE = f"{SCRIPTS_SOURCE_PREFIX}tool.py"
GITHUB_TOOL_SOURCE = f"{SCRIPTS_SOURCE_PREFIX}github_tool.py"
UNMAPPED_SOURCE = f"{SCRIPTS_SOURCE_PREFIX}unmapped.py"
GITHOOKS_PREFIX = "templates/githooks/"
PRE_COMMIT_SOURCE = f"{GITHOOKS_PREFIX}pre-commit"
HOOKS_PREFIX = "src/hooks/"
HOOKS_SOURCE = f"{HOOKS_PREFIX}hooks.py"
RUFF_NAME = "ruff.toml"
RUFF_SOURCE = f"{HOOKS_PREFIX}{RUFF_NAME}"
UTIL_SOURCE = f"{HOOKS_PREFIX}lib/util.py"
RULES_PREFIX = "clients/claude/rules/"
HOUSE_RULES_SOURCE = f"{RULES_PREFIX}house rules.md"
DROPPED_RULE_SOURCE = f"{RULES_PREFIX}dropped.md"
ADDED_RULE_SOURCE = f"{RULES_PREFIX}added.md"
AGENTS_PREFIX = "clients/kiro/agents/"
AGENT_SOURCE = f"{AGENTS_PREFIX}agent.json"
ADDED_AGENT_SOURCE = f"{AGENTS_PREFIX}added.json"
DOCS_PREFIX = "clients/common/docs/"
GUIDE_SOURCE = f"{DOCS_PREFIX}guide.md"

TOOL_OLDER = b"TOOL = 'older'\n"
TOOL_NEWER = b"TOOL = 'newer'\n"
TOOL_SIDE = b"TOOL = 'side'\n"
GITHUB_TOOL = b"GITHUB = 'tool'\n"
UNMAPPED = b"# no layout row maps this file\n"
PRE_COMMIT = b"#!/bin/sh\nexit 0\n"
HOOKS_OLDER = b"HOOKS = 'older'\n"
HOOKS_NEWER = b"HOOKS = 'newer'\n"
RUFF = b"line-length = 120\n"
UTIL = b"UTIL = 'kept'\n"
HOUSE_RULES = b"# House rules\n"
DROPPED_RULE = b"# Dropped by the newer release\n"
ADDED_RULE = b"# Added by the newer release\n"
AGENT = b'{"name": "agent"}\n'
ADDED_AGENT = b'{"name": "added"}\n'
GUIDE_OLDER = b"Read .claude/rules/house rules.md, run .claude/hooks/hooks.py, see .claude/docs/.\n"
GUIDE_OLDER_KIRO = b"Read .kiro/steering/house rules.md, run .kiro/hooks-bin/hooks.py, see .kiro/docs/.\n"
GUIDE_NEWER = b"Read .claude/rules/house rules.md first, then .claude/docs/.\n"
GUIDE_NEWER_KIRO = b"Read .kiro/steering/house rules.md first, then .kiro/docs/.\n"

# --- The install paths ----------------------------------------------------------------------------------------------
TOOL_TARGET = "scripts/tool.py"
GITHUB_TOOL_TARGET = "scripts/github_tool.py"
GITHOOKS_TARGET = ".githooks/"
PRE_COMMIT_TARGET = f"{GITHOOKS_TARGET}pre-commit"
CLAUDE_HOOKS_TARGET = ".claude/hooks/"
HOOKS_TARGET = f"{CLAUDE_HOOKS_TARGET}hooks.py"
UTIL_TARGET = f"{CLAUDE_HOOKS_TARGET}lib/util.py"
CLAUDE_RULES_TARGET = ".claude/rules/"
HOUSE_RULES_TARGET = f"{CLAUDE_RULES_TARGET}house rules.md"
DROPPED_RULE_TARGET = f"{CLAUDE_RULES_TARGET}dropped.md"
ADDED_RULE_TARGET = f"{CLAUDE_RULES_TARGET}added.md"
KIRO_AGENTS_TARGET = ".kiro/agents/"
AGENT_TARGET = f"{KIRO_AGENTS_TARGET}agent.json"
ADDED_AGENT_TARGET = f"{KIRO_AGENTS_TARGET}added.json"
KIRO_DOCS_TARGET = ".kiro/docs/"
GUIDE_TARGET = f"{KIRO_DOCS_TARGET}guide.md"

# --- The project's own files ----------------------------------------------------------------------------------------
GITIGNORE = ".gitignore"
#: The Python entry of the setup prompts' `.gitignore` (design § Testing Strategy, "Projects").
GITIGNORE_BYTES = b"__pycache__/\n"
#: One committed project file per tree, which no layout row maps.
TREE_PROJECT_FILES: Mapping[str, Tuple[str, bytes]] = MappingProxyType(
    {
        TREE_CLAUDE: (".claude/settings.json", b"{}\n"),
        TREE_KIRO: (".kiro/steering/product.md", b"# Product\n"),
    }
)

# --- The seams ------------------------------------------------------------------------------------------------------
ATTRIBUTE_RUN = "run"
ATTRIBUTE_POPEN = "Popen"
ATTRIBUTE_OPEN = "open"
ATTRIBUTE_READ_BYTES = "read_bytes"
ATTRIBUTE_READ_TEXT = "read_text"
ATTRIBUTE_READ = "read"
ATTRIBUTE_SEEK = "seek"
ATTRIBUTE_TELL = "tell"
KWARG_ARGS = "args"
KWARG_PATH = "path"
KWARG_INPUT = "input"
KWARG_STDIN = "stdin"
KWARG_ENV = "env"
KWARG_CWD = "cwd"
KWARG_SHELL = "shell"
#: What a snapshot holds before a link's target instead of following it.
LINK_PLACEHOLDER = b"<link> "


# --- Loading the engine ---------------------------------------------------------------------------------------------


def is_engine_module(*, name: str) -> bool:
    """A module name the engine's import brings in: the package, one of its modules or a sibling script."""
    return name == PACKAGE or name.startswith(f"{PACKAGE}{MODULE_SEPARATOR}") or name in SIBLING_MODULES


def loaded_from_scripts(*, module: ModuleType) -> bool:
    """`module` was imported from a file under `src/payload/scripts`."""
    location = getattr(module, ATTRIBUTE_FILE, None)
    if not isinstance(location, str):
        return False
    return SCRIPTS_DIR in Path(location).resolve().parents


def import_checked(*, module_name: str, path: Path, names: Sequence[str]) -> ModuleType:
    """`module_name`, asserted to be imported from `path`, with each of `names` asserted defined."""
    assert path.is_file(), MISSING_MODULE.format(path=path, module=module_name)
    module = importlib.import_module(name=module_name)
    loaded = Path(str(getattr(module, ATTRIBUTE_FILE, ""))).resolve()
    assert loaded == path.resolve(), FOREIGN_MODULE.format(module=module_name, loaded=loaded, path=path)
    for name in names:
        assert hasattr(module, name), UNDEFINED_NAME.format(module=module_name, name=name)
    return module


class Installer:
    """The engine package imported from `src/payload/scripts`, and its modules and sibling scripts on demand."""

    def __init__(self, *, package: ModuleType) -> None:
        self.package = package

    def module(self, *, name: str, names: Sequence[str] = ()) -> ModuleType:
        """`framework_installer.<name>`, from this checkout's `src/payload/scripts/framework_installer/<name>.py`."""
        return import_checked(
            module_name=f"{PACKAGE}{MODULE_SEPARATOR}{name}", path=PACKAGE_DIR / f"{name}{SCRIPT_SUFFIX}", names=names
        )

    def sibling(self, *, name: str, names: Sequence[str] = ()) -> ModuleType:
        """The script `<name>` beside the package, as the engine imports it (`framework_update_check`, ...)."""
        assert name in SIBLING_MODULES, f"{name} is not a script the engine imports (design D9)"
        return import_checked(module_name=name, path=SCRIPTS_DIR / f"{name}{SCRIPT_SUFFIX}", names=names)


def load_installer(*, monkeypatch: pytest.MonkeyPatch) -> Installer:
    """The engine package, imported from `src/payload/scripts` with that directory first on `sys.path` until
    `monkeypatch` is undone; a cached engine module or sibling script from another directory is set aside until then."""
    assert PACKAGE_INIT.is_file(), MISSING_PACKAGE
    monkeypatch.syspath_prepend(path=str(SCRIPTS_DIR))
    for name, module in list(sys.modules.items()):
        if is_engine_module(name=name) and not loaded_from_scripts(module=module):
            monkeypatch.delitem(dic=sys.modules, name=name)
    package = import_checked(module_name=PACKAGE, path=PACKAGE_INIT, names=())
    return Installer(package=package)


# --- The release literals -------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Release:
    """One release of the fixture framework: its tag, its tree (path to bytes) and the paths committed `100755`."""

    tag: str
    files: Mapping[str, bytes]
    executable: FrozenSet[str] = frozenset()


def fixture_layout() -> Dict[str, Any]:
    """A fresh copy of the fixture `layout.json` document: every row kind of design D5 over the three trees."""
    return {
        FIELD_FORMAT: LAYOUT_FORMAT_VALUE,
        FIELD_REWRITES: {REWRITE_KIRO: [list(pair) for pair in KIRO_REWRITE]},
        FIELD_ROWS: [
            {FIELD_SOURCE: TOOL_SOURCE, FIELD_TARGET: TOOL_TARGET, FIELD_TREE: TREE_SHARED},
            {
                FIELD_SOURCE: GITHUB_TOOL_SOURCE,
                FIELD_TARGET: GITHUB_TOOL_TARGET,
                FIELD_TREE: TREE_SHARED,
                FIELD_GROUP: GROUP_GITHUB,
            },
            {
                FIELD_SOURCE: GITHOOKS_PREFIX,
                FIELD_TARGET: GITHOOKS_TARGET,
                FIELD_TREE: TREE_SHARED,
                FIELD_EXECUTABLE: True,
            },
            {
                FIELD_SOURCE: HOOKS_PREFIX,
                FIELD_TARGET: CLAUDE_HOOKS_TARGET,
                FIELD_TREE: TREE_CLAUDE,
                FIELD_EXCLUDE: [RUFF_NAME],
            },
            {FIELD_SOURCE: RULES_PREFIX, FIELD_TARGET: CLAUDE_RULES_TARGET, FIELD_TREE: TREE_CLAUDE},
            {FIELD_SOURCE: AGENTS_PREFIX, FIELD_TARGET: KIRO_AGENTS_TARGET, FIELD_TREE: TREE_KIRO},
            {
                FIELD_SOURCE: DOCS_PREFIX,
                FIELD_TARGET: KIRO_DOCS_TARGET,
                FIELD_TREE: TREE_KIRO,
                FIELD_REWRITE: REWRITE_KIRO,
            },
        ],
    }


def layout_bytes(*, layout: Mapping[str, Any]) -> bytes:
    """`layout` as a `layout.json` file: indented JSON and a line feed."""
    return (json.dumps(obj=layout, indent=JSON_INDENT) + LINE_FEED).encode(encoding=TEXT_ENCODING)


FIXTURE_LAYOUT_BYTES = layout_bytes(layout=fixture_layout())
#: The sources committed with mode `100755` under a row without `executable` (design D12).
EXECUTABLE_SOURCES: FrozenSet[str] = frozenset({HOOKS_SOURCE})
OLDER_RELEASE = Release(
    tag=OLDER_TAG,
    files=MappingProxyType(
        {
            LAYOUT_PATH: FIXTURE_LAYOUT_BYTES,
            TOOL_SOURCE: TOOL_OLDER,
            GITHUB_TOOL_SOURCE: GITHUB_TOOL,
            UNMAPPED_SOURCE: UNMAPPED,
            PRE_COMMIT_SOURCE: PRE_COMMIT,
            HOOKS_SOURCE: HOOKS_OLDER,
            RUFF_SOURCE: RUFF,
            UTIL_SOURCE: UTIL,
            HOUSE_RULES_SOURCE: HOUSE_RULES,
            DROPPED_RULE_SOURCE: DROPPED_RULE,
            AGENT_SOURCE: AGENT,
            GUIDE_SOURCE: GUIDE_OLDER,
        }
    ),
    executable=EXECUTABLE_SOURCES,
)
#: The newer release changes `tool.py`, `hooks.py` and the Kiro rewrite source, drops a rule and adds a rule and an
#: agent; every other source is kept.
NEWER_RELEASE = Release(
    tag=NEWER_TAG,
    files=MappingProxyType(
        {
            LAYOUT_PATH: FIXTURE_LAYOUT_BYTES,
            TOOL_SOURCE: TOOL_NEWER,
            GITHUB_TOOL_SOURCE: GITHUB_TOOL,
            UNMAPPED_SOURCE: UNMAPPED,
            PRE_COMMIT_SOURCE: PRE_COMMIT,
            HOOKS_SOURCE: HOOKS_NEWER,
            RUFF_SOURCE: RUFF,
            UTIL_SOURCE: UTIL,
            HOUSE_RULES_SOURCE: HOUSE_RULES,
            ADDED_RULE_SOURCE: ADDED_RULE,
            AGENT_SOURCE: AGENT,
            ADDED_AGENT_SOURCE: ADDED_AGENT,
            GUIDE_SOURCE: GUIDE_NEWER,
        }
    ),
    executable=EXECUTABLE_SOURCES,
)
FIXTURE_RELEASES: Tuple[Release, ...] = (OLDER_RELEASE, NEWER_RELEASE)
#: A third release, `v2000.01.03.1` (the `.N` form: after the newer release, before `SIDE_TAG`), whose `tool.py` differs
#: from the newer release's: issue #171's second rollback passes it to `make_framework` after `FIXTURE_RELEASES`, which
#: does not hold it, nor does `INSTALLED`.
THIRD_RELEASE = Release(
    tag="v2000.01.03.1",
    files=MappingProxyType({**NEWER_RELEASE.files, TOOL_SOURCE: b"TOOL = 'third'\n"}),
    executable=EXECUTABLE_SOURCES,
)

#: What each part installs at each release, install path to installed content: the shared rows (`shared`), the
#: `github` group, and the `claude` and `kiro` trees.
INSTALLED: Mapping[str, Mapping[str, Mapping[str, bytes]]] = MappingProxyType(
    {
        OLDER_TAG: MappingProxyType(
            {
                TREE_SHARED: MappingProxyType({TOOL_TARGET: TOOL_OLDER, PRE_COMMIT_TARGET: PRE_COMMIT}),
                GROUP_GITHUB: MappingProxyType({GITHUB_TOOL_TARGET: GITHUB_TOOL}),
                TREE_CLAUDE: MappingProxyType(
                    {
                        HOOKS_TARGET: HOOKS_OLDER,
                        UTIL_TARGET: UTIL,
                        HOUSE_RULES_TARGET: HOUSE_RULES,
                        DROPPED_RULE_TARGET: DROPPED_RULE,
                    }
                ),
                TREE_KIRO: MappingProxyType({AGENT_TARGET: AGENT, GUIDE_TARGET: GUIDE_OLDER_KIRO}),
            }
        ),
        NEWER_TAG: MappingProxyType(
            {
                TREE_SHARED: MappingProxyType({TOOL_TARGET: TOOL_NEWER, PRE_COMMIT_TARGET: PRE_COMMIT}),
                GROUP_GITHUB: MappingProxyType({GITHUB_TOOL_TARGET: GITHUB_TOOL}),
                TREE_CLAUDE: MappingProxyType(
                    {
                        HOOKS_TARGET: HOOKS_NEWER,
                        UTIL_TARGET: UTIL,
                        HOUSE_RULES_TARGET: HOUSE_RULES,
                        ADDED_RULE_TARGET: ADDED_RULE,
                    }
                ),
                TREE_KIRO: MappingProxyType(
                    {AGENT_TARGET: AGENT, ADDED_AGENT_TARGET: ADDED_AGENT, GUIDE_TARGET: GUIDE_NEWER_KIRO}
                ),
            }
        ),
    }
)
#: Each install path of either release and its source path in the release.
INSTALL_SOURCES: Mapping[str, str] = MappingProxyType(
    {
        TOOL_TARGET: TOOL_SOURCE,
        GITHUB_TOOL_TARGET: GITHUB_TOOL_SOURCE,
        PRE_COMMIT_TARGET: PRE_COMMIT_SOURCE,
        HOOKS_TARGET: HOOKS_SOURCE,
        UTIL_TARGET: UTIL_SOURCE,
        HOUSE_RULES_TARGET: HOUSE_RULES_SOURCE,
        DROPPED_RULE_TARGET: DROPPED_RULE_SOURCE,
        ADDED_RULE_TARGET: ADDED_RULE_SOURCE,
        AGENT_TARGET: AGENT_SOURCE,
        ADDED_AGENT_TARGET: ADDED_AGENT_SOURCE,
        GUIDE_TARGET: GUIDE_SOURCE,
    }
)
#: The install paths written with mode 0o755: an `executable` row's, and a `100755` source's (design D12).
EXECUTABLE_TARGETS: FrozenSet[str] = frozenset({PRE_COMMIT_TARGET, HOOKS_TARGET})


def installed_files(*, tag: str, parts: Sequence[str]) -> Dict[str, bytes]:
    """What an install of `tag` writes for `parts` (tree and group names), install path to content."""
    found: Dict[str, bytes] = {}
    for part in parts:
        found.update(INSTALLED[tag][part])
    return found


# --- The classed release (issue #170, design D2, D3) ----------------------------------------------------------------
FIELD_CLASS = "class"
FIELD_STRUCTURED = "structured"
CLASS_MANAGED = "managed"
CLASS_MERGED = "merged"
CLASS_SEEDED = "seeded"
CLASS_TOLERANT = "tolerant"
#: The two classes no row gives (design D2): a structured file's, and the class `own` records.
CLASS_STRUCTURED = "structured"
CLASS_PROJECT = "project"
#: After `NEWER_TAG` and before `SIDE_TAG`, so `make_framework` may publish it after the fixture releases.
CLASSED_TAG = "v2000.01.03.1"
#: D3's structured install paths besides `GITIGNORE`.
SETTINGS_TARGET = ".claude/settings.json"
CLAUDE_MD_TARGET = "CLAUDE.md"
#: The release paths of their framework entries, joined from this repository's real `templates/` directory, since
#: `test/test_layout.py` checks every framework path a live file names literally (DL-028).
TEMPLATES_PREFIX = "templates/"
ENTRIES_PREFIX = f"{TEMPLATES_PREFIX}framework-entries/"
SETTINGS_ENTRIES_SOURCE = f"{ENTRIES_PREFIX}settings.json.template"
CLAUDE_MD_ENTRIES_SOURCE = f"{ENTRIES_PREFIX}CLAUDE.md.template"
GITIGNORE_ENTRIES_SOURCE = f"{ENTRIES_PREFIX}gitignore.template"
#: The framework entries of each structured file (design D3 "The shipped sources"), LF only.
SETTINGS_ENTRIES = (
    b"{\n"
    b'  "permissions": {\n'
    b'    "allow": [\n'
    b'      "Bash(git status:*)"\n'
    b"    ],\n"
    b'    "deny": [\n'
    b'      "Bash(git push --force:*)"\n'
    b"    ]\n"
    b"  },\n"
    b'  "hooks": {\n'
    b'    "PreToolUse": [\n'
    b"      {\n"
    b'        "matcher": "Bash",\n'
    b'        "hooks": [\n'
    b"          {\n"
    b'            "type": "command",\n'
    b'            "command": "python .claude/hooks/hooks.py"\n'
    b"          }\n"
    b"        ]\n"
    b"      }\n"
    b"    ]\n"
    b"  }\n"
    b"}\n"
)
CLAUDE_MD_ENTRIES = (
    b"## Always\n"
    b"- Run the affected tests.\n"
    b"\n"
    b"## Fleet conventions (all agents and the main session)\n"
    b"- Work until the work is finished.\n"
)
GITIGNORE_ENTRIES = b"__pycache__/\ntmp/\n"
#: Each structured target of the classed release, in D3's order, with its source and the source's committed bytes.
CLASSED_STRUCTURED: Mapping[str, Tuple[str, bytes]] = MappingProxyType(
    {
        SETTINGS_TARGET: (SETTINGS_ENTRIES_SOURCE, SETTINGS_ENTRIES),
        CLAUDE_MD_TARGET: (CLAUDE_MD_ENTRIES_SOURCE, CLAUDE_MD_ENTRIES),
        GITIGNORE: (GITIGNORE_ENTRIES_SOURCE, GITIGNORE_ENTRIES),
    }
)
#: The class each classed row gives, by its `source`: an exact row `merged`, two prefix rows `seeded` and `tolerant`
#: (the Kiro agents row, as design D2 classes it), and `managed` given explicitly; every other row gives none.
CLASSED_ROW_CLASSES: Mapping[str, str] = MappingProxyType(
    {
        TOOL_SOURCE: CLASS_MERGED,
        GITHOOKS_PREFIX: CLASS_MANAGED,
        RULES_PREFIX: CLASS_SEEDED,
        AGENTS_PREFIX: CLASS_TOLERANT,
    }
)
#: The class of each install path the classed release maps: its row's, `managed` for a row that gives none. Each
#: prefix row with a class maps two files of the newer release.
CLASSED_FILE_CLASSES: Mapping[str, str] = MappingProxyType(
    {
        TOOL_TARGET: CLASS_MERGED,
        GITHUB_TOOL_TARGET: CLASS_MANAGED,
        PRE_COMMIT_TARGET: CLASS_MANAGED,
        HOOKS_TARGET: CLASS_MANAGED,
        UTIL_TARGET: CLASS_MANAGED,
        HOUSE_RULES_TARGET: CLASS_SEEDED,
        ADDED_RULE_TARGET: CLASS_SEEDED,
        AGENT_TARGET: CLASS_TOLERANT,
        ADDED_AGENT_TARGET: CLASS_TOLERANT,
        GUIDE_TARGET: CLASS_MANAGED,
    }
)


def give_row_classes(*, layout: Dict[str, Any], classes: Mapping[str, str]) -> Dict[str, Any]:
    """`layout` with each row whose `source` `classes` names given that class (design D2), every other row as it is."""
    for row in layout[FIELD_ROWS]:
        if row[FIELD_SOURCE] in classes:
            row[FIELD_CLASS] = classes[row[FIELD_SOURCE]]
    return layout


def classed_layout() -> Dict[str, Any]:
    """A fresh copy of the classed release's `layout.json` document: `fixture_layout()` with each row of
    `CLASSED_ROW_CLASSES` given its class (design D2), and the `structured` member naming D3's three targets with the
    sources of `CLASSED_STRUCTURED`, which no row maps (design D3 "The member")."""
    layout = give_row_classes(layout=fixture_layout(), classes=CLASSED_ROW_CLASSES)
    layout[FIELD_STRUCTURED] = [
        {FIELD_TARGET: target, FIELD_SOURCE: source} for target, (source, _) in CLASSED_STRUCTURED.items()
    ]
    return layout


def classed_release_files() -> Dict[str, bytes]:
    """The classed release's tree: the newer release's files under `classed_layout()`, and the structured sources."""
    files = dict(NEWER_RELEASE.files)
    files[LAYOUT_PATH] = layout_bytes(layout=classed_layout())
    files.update({source: content for source, content in CLASSED_STRUCTURED.values()})
    return files


#: The newer release's files under `classed_layout()`, with the three structured sources: it installs what
#: `INSTALLED[NEWER_TAG]` holds, each file with its class of `CLASSED_FILE_CLASSES`.
CLASSED_RELEASE = Release(
    tag=CLASSED_TAG, files=MappingProxyType(classed_release_files()), executable=EXECUTABLE_SOURCES
)

# --- The classed release's successor (issue #170, design D5, D9, D10) -----------------------------------------------
#: After `CLASSED_TAG` and before `SIDE_TAG`: an update of a project that installed the classed release may plan it.
CLASSED_LATER_TAG = "v2000.01.03.2"
TOOL_LATER = b"TOOL = 'later'\n"
HOOKS_LATER = b"HOOKS = 'later'\n"
HOUSE_RULES_LATER = b"# House rules, as the later release words them\n"
ADDED_RULE_LATER = b"# Added by the newer release, reworded by the later one\n"
GUIDE_LATER = b"Read .claude/rules/house rules.md last.\n"
GUIDE_LATER_KIRO = b"Read .kiro/steering/house rules.md last.\n"
#: The class each row of the later release gives, by its `source`: the classed release's, except that the exact row of
#: `tool.py` gives none, so the target says `managed` where the classed release's lock says `merged` (AC-1.3).
CLASSED_LATER_ROW_CLASSES: Mapping[str, str] = MappingProxyType(
    {
        GITHOOKS_PREFIX: CLASS_MANAGED,
        RULES_PREFIX: CLASS_SEEDED,
        AGENTS_PREFIX: CLASS_TOLERANT,
    }
)
#: What the later release installs for the three trees and the `github` group, install path to installed content:
#: the newer release's files with `tool.py`, `hooks.py`, both rules and the guide changed, and `lib/util.py` dropped.
CLASSED_LATER_INSTALLED: Mapping[str, bytes] = MappingProxyType(
    {
        TOOL_TARGET: TOOL_LATER,
        PRE_COMMIT_TARGET: PRE_COMMIT,
        GITHUB_TOOL_TARGET: GITHUB_TOOL,
        HOOKS_TARGET: HOOKS_LATER,
        HOUSE_RULES_TARGET: HOUSE_RULES_LATER,
        ADDED_RULE_TARGET: ADDED_RULE_LATER,
        AGENT_TARGET: AGENT,
        ADDED_AGENT_TARGET: ADDED_AGENT,
        GUIDE_TARGET: GUIDE_LATER_KIRO,
    }
)
#: The class of each install path the later release maps: its row's, `managed` for a row that gives none.
CLASSED_LATER_FILE_CLASSES: Mapping[str, str] = MappingProxyType(
    {
        TOOL_TARGET: CLASS_MANAGED,
        PRE_COMMIT_TARGET: CLASS_MANAGED,
        GITHUB_TOOL_TARGET: CLASS_MANAGED,
        HOOKS_TARGET: CLASS_MANAGED,
        HOUSE_RULES_TARGET: CLASS_SEEDED,
        ADDED_RULE_TARGET: CLASS_SEEDED,
        AGENT_TARGET: CLASS_TOLERANT,
        ADDED_AGENT_TARGET: CLASS_TOLERANT,
        GUIDE_TARGET: CLASS_MANAGED,
    }
)


def classed_later_layout() -> Dict[str, Any]:
    """A fresh copy of the later release's `layout.json` document: `fixture_layout()` with each row of
    `CLASSED_LATER_ROW_CLASSES` given its class, and no `structured` member, so an update from the classed release,
    whose install records no framework entries, judges no structured path (design D4 "Paths judged")."""
    return give_row_classes(layout=fixture_layout(), classes=CLASSED_LATER_ROW_CLASSES)


def classed_later_files() -> Dict[str, bytes]:
    """The later release's tree: the newer release's files under `classed_later_layout()`, five sources changed and
    `lib/util.py` dropped."""
    files = dict(NEWER_RELEASE.files)
    del files[UTIL_SOURCE]
    files.update(
        {
            LAYOUT_PATH: layout_bytes(layout=classed_later_layout()),
            TOOL_SOURCE: TOOL_LATER,
            HOOKS_SOURCE: HOOKS_LATER,
            HOUSE_RULES_SOURCE: HOUSE_RULES_LATER,
            ADDED_RULE_SOURCE: ADDED_RULE_LATER,
            GUIDE_SOURCE: GUIDE_LATER,
        }
    )
    return files


#: The classed release's successor: it installs `CLASSED_LATER_INSTALLED`, each file with its class of
#: `CLASSED_LATER_FILE_CLASSES`.
CLASSED_LATER_RELEASE = Release(
    tag=CLASSED_LATER_TAG, files=MappingProxyType(classed_later_files()), executable=EXECUTABLE_SOURCES
)

# --- The merging releases (issue #170, design D6) -------------------------------------------------------------------
#: After `CLASSED_LATER_TAG` and before `SIDE_TAG`, the older first: an update from the one to the other merges.
MERGING_TAG = "v2000.01.03.3"
MERGING_LATER_TAG = "v2000.01.03.4"
#: The merged file `tool.py` as the merging release installs it: three lines a merge can change apart, each two lines
#: from the next.
MERGING_TOOL = (
    b'"""The merged file of the merging releases."""\n'
    b"\n"
    b"FIRST = 'as the release words it'\n"
    b"\n"
    b"MIDDLE = 'as the release words it'\n"
    b"\n"
    b"LAST = 'as the release words it'\n"
)
#: The merging release's successor changes the last of those lines only.
MERGING_TOOL_LATER = (
    b'"""The merged file of the merging releases."""\n'
    b"\n"
    b"FIRST = 'as the release words it'\n"
    b"\n"
    b"MIDDLE = 'as the release words it'\n"
    b"\n"
    b"LAST = 'as the later release words it'\n"
)


def merging_layout() -> Dict[str, Any]:
    """A fresh copy of the merging releases' `layout.json` document: `fixture_layout()` with the rows of
    `CLASSED_ROW_CLASSES` given their classes, so `tool.py` is `merged` (design D2), and no `structured` member, so an
    update between them judges no structured path (design D4 "Paths judged")."""
    return give_row_classes(layout=fixture_layout(), classes=CLASSED_ROW_CLASSES)


def merging_files(*, tool: bytes) -> Dict[str, bytes]:
    """A merging release's tree: the newer release's files under `merging_layout()`, with `tool` as `tool.py`."""
    files = dict(NEWER_RELEASE.files)
    files.update({LAYOUT_PATH: layout_bytes(layout=merging_layout()), TOOL_SOURCE: tool})
    return files


def merging_installed(*, tool: bytes) -> Dict[str, bytes]:
    """What a merging release installs for the three trees and the `github` group, install path to installed content:
    `INSTALLED[NEWER_TAG]`'s files, with `tool` at `tool.py`."""
    files = installed_files(tag=NEWER_TAG, parts=(TREE_SHARED, GROUP_GITHUB, TREE_CLAUDE, TREE_KIRO))
    files[TOOL_TARGET] = tool
    return files


#: The merging release and its successor: each installs `merging_installed`'s files, each with its class of
#: `MERGING_FILE_CLASSES`; between them only the merged file changes, in its last line.
MERGING_RELEASE = Release(
    tag=MERGING_TAG, files=MappingProxyType(merging_files(tool=MERGING_TOOL)), executable=EXECUTABLE_SOURCES
)
MERGING_LATER_RELEASE = Release(
    tag=MERGING_LATER_TAG, files=MappingProxyType(merging_files(tool=MERGING_TOOL_LATER)), executable=EXECUTABLE_SOURCES
)
MERGING_INSTALLED: Mapping[str, bytes] = MappingProxyType(merging_installed(tool=MERGING_TOOL))
MERGING_LATER_INSTALLED: Mapping[str, bytes] = MappingProxyType(merging_installed(tool=MERGING_TOOL_LATER))
#: The class of each install path the merging releases map: their rows are the classed release's, so their classes are.
MERGING_FILE_CLASSES: Mapping[str, str] = CLASSED_FILE_CLASSES

# --- The classed release's structured successor (issue #170, design D3, D4, D10) ------------------------------------
#: After `MERGING_LATER_TAG` and before `SIDE_TAG`: an update of a project that installed the classed release may plan
#: it, as it may plan `CLASSED_LATER_TAG`.
STRUCTURED_LATER_TAG = "v2000.01.03.5"
#: The structured successor's framework entries of each structured file, LF only: of the classed release's entries
#: (`CLASSED_STRUCTURED`) it keeps the `Bash(git status:*)` rule, the `PreToolUse` dispatcher group, the `## Always`
#: section and the `__pycache__/` line, drops the deny rule, the `## Fleet conventions ...` section and the `tmp/` line,
#: and adds the `Bash(git diff:*)` rule, a `Stop` dispatcher group, a `## Delivery` section and a `reports/` line.
STRUCTURED_LATER_SETTINGS = (
    b"{\n"
    b'  "permissions": {\n'
    b'    "allow": [\n'
    b'      "Bash(git status:*)",\n'
    b'      "Bash(git diff:*)"\n'
    b"    ]\n"
    b"  },\n"
    b'  "hooks": {\n'
    b'    "PreToolUse": [\n'
    b"      {\n"
    b'        "matcher": "Bash",\n'
    b'        "hooks": [\n'
    b"          {\n"
    b'            "type": "command",\n'
    b'            "command": "python .claude/hooks/hooks.py"\n'
    b"          }\n"
    b"        ]\n"
    b"      }\n"
    b"    ],\n"
    b'    "Stop": [\n'
    b"      {\n"
    b'        "hooks": [\n'
    b"          {\n"
    b'            "type": "command",\n'
    b'            "command": "python .claude/hooks/hooks.py stop"\n'
    b"          }\n"
    b"        ]\n"
    b"      }\n"
    b"    ]\n"
    b"  }\n"
    b"}\n"
)
STRUCTURED_LATER_CLAUDE_MD = b"## Always\n- Run the affected tests.\n\n## Delivery\n- Push once.\n"
STRUCTURED_LATER_GITIGNORE = b"__pycache__/\nreports/\n"
#: Each structured target of the structured successor, in D3's order, with the classed release's source path and the
#: successor's bytes of it.
STRUCTURED_LATER_STRUCTURED: Mapping[str, Tuple[str, bytes]] = MappingProxyType(
    {
        SETTINGS_TARGET: (SETTINGS_ENTRIES_SOURCE, STRUCTURED_LATER_SETTINGS),
        CLAUDE_MD_TARGET: (CLAUDE_MD_ENTRIES_SOURCE, STRUCTURED_LATER_CLAUDE_MD),
        GITIGNORE: (GITIGNORE_ENTRIES_SOURCE, STRUCTURED_LATER_GITIGNORE),
    }
)


def structured_later_files() -> Dict[str, bytes]:
    """The structured successor's tree: the classed release's, its three structured sources holding the bytes of
    `STRUCTURED_LATER_STRUCTURED`; its `layout.json` is the classed release's."""
    files = classed_release_files()
    files.update({source: content for source, content in STRUCTURED_LATER_STRUCTURED.values()})
    return files


#: The classed release's structured successor: it installs what the classed release installs (`INSTALLED[NEWER_TAG]`,
#: each file with its class of `CLASSED_FILE_CLASSES`), and its `structured` member names D3's three targets, whose
#: framework entries differ from the classed release's.
STRUCTURED_LATER_RELEASE = Release(
    tag=STRUCTURED_LATER_TAG, files=MappingProxyType(structured_later_files()), executable=EXECUTABLE_SOURCES
)

# --- The adoption framework (issue #169, design § Testing Strategy "New fixtures", DL-019) --------------------------
#: The adoption framework's tags, on a date of their own: two releases before the engine, a side-branch tag that orders
#: before the target and that the target's commit does not contain, the target, and a release after it.
ADOPTION_OLDER_TAG = "v2000.02.01"
ADOPTION_NEWER_TAG = "v2000.02.02"
ADOPTION_SIDE_TAG = "v2000.02.03"
ADOPTION_TARGET_TAG = "v2000.02.04"
ADOPTION_LATER_TAG = "v2000.02.05"
UNTAGGED_COMMIT = "Commit a change between releases that no tag names"
ADOPTION_PROJECT_COMMIT = "Install the framework without a lock"
HEAD = "HEAD"
#: Stage the paths that follow and nothing else, so a commit changes exactly those files whatever the host's modes.
ADD_PATHS = ("add", "--")
#: Where the releases before the target keep `tool.py`, which the target moved to `TOOL_SOURCE`.
MOVED_TOOL_SOURCE = f"{SCRIPTS_SOURCE_PREFIX}legacy/tool.py"
ADOPTION_TOOL_OLDER = b"TOOL = 'older, before the move'\n"
ADOPTION_TOOL_NEWER = b"TOOL = 'newer, before the move'\n"
#: Five files of the `managed` `.githooks/` row, each named for what a project of the adoption framework holds of it:
#: the `shared` hook at the content both older releases share, the `untagged` hook at the untagged commit's, the
#: `edited` hook with a local edit, the `side` hook at the side-branch tag's and the `later` hook at the release after
#: the target's.
ADOPTION_SHARED_HOOK_SOURCE = f"{GITHOOKS_PREFIX}shared"
ADOPTION_SHARED_HOOK_TARGET = f"{GITHOOKS_TARGET}shared"
ADOPTION_UNTAGGED_HOOK_SOURCE = f"{GITHOOKS_PREFIX}untagged"
ADOPTION_UNTAGGED_HOOK_TARGET = f"{GITHOOKS_TARGET}untagged"
ADOPTION_EDITED_HOOK_SOURCE = f"{GITHOOKS_PREFIX}edited"
ADOPTION_EDITED_HOOK_TARGET = f"{GITHOOKS_TARGET}edited"
ADOPTION_SIDE_HOOK_SOURCE = f"{GITHOOKS_PREFIX}side"
ADOPTION_SIDE_HOOK_TARGET = f"{GITHOOKS_TARGET}side"
ADOPTION_LATER_HOOK_SOURCE = f"{GITHOOKS_PREFIX}later"
ADOPTION_LATER_HOOK_TARGET = f"{GITHOOKS_TARGET}later"
ADOPTION_HOOK_TARGETS: Tuple[str, ...] = (
    ADOPTION_SHARED_HOOK_TARGET,
    ADOPTION_UNTAGGED_HOOK_TARGET,
    ADOPTION_EDITED_HOOK_TARGET,
    ADOPTION_SIDE_HOOK_TARGET,
    ADOPTION_LATER_HOOK_TARGET,
)
#: Each hook's content in both releases before the target, which the untagged and the side commit keep but for the one
#: hook each changes.
ADOPTION_SHARED_HOOK_BEFORE = b"#!/bin/sh\necho 'shared, as both older releases word it'\n"
ADOPTION_UNTAGGED_HOOK_BEFORE = b"#!/bin/sh\necho 'untagged, as both older releases word it'\n"
ADOPTION_EDITED_HOOK_BEFORE = b"#!/bin/sh\necho 'edited, as both older releases word it'\n"
ADOPTION_SIDE_HOOK_BEFORE = b"#!/bin/sh\necho 'side, as both older releases word it'\n"
ADOPTION_LATER_HOOK_BEFORE = b"#!/bin/sh\necho 'later, as both older releases word it'\n"
#: The untagged commit's content of the untagged hook, the project's local edit of the edited hook, the side commit's
#: content of the side hook and the later release's content of the later hook: each held by that revision alone.
ADOPTION_UNTAGGED_HOOK_AT_UNTAGGED = b"#!/bin/sh\necho 'untagged, as the untagged commit words it'\n"
ADOPTION_EDITED_HOOK_LOCAL = b"#!/bin/sh\necho 'edited, as the project words it'\n"
ADOPTION_SIDE_HOOK_AT_SIDE = b"#!/bin/sh\necho 'side, as the side-branch tag words it'\n"
ADOPTION_LATER_HOOK_AT_LATER = b"#!/bin/sh\necho 'later, as the release after the target words it'\n"
#: Each hook's content in the target.
ADOPTION_SHARED_HOOK_AT_TARGET = b"#!/bin/sh\necho 'shared, as the target words it'\n"
ADOPTION_UNTAGGED_HOOK_AT_TARGET = b"#!/bin/sh\necho 'untagged, as the target words it'\n"
ADOPTION_EDITED_HOOK_AT_TARGET = b"#!/bin/sh\necho 'edited, as the target words it'\n"
ADOPTION_SIDE_HOOK_AT_TARGET = b"#!/bin/sh\necho 'side, as the target words it'\n"
ADOPTION_LATER_HOOK_AT_TARGET = b"#!/bin/sh\necho 'later, as the target words it'\n"
#: The seeded rule and the tolerant agent as both releases before the target word them, and as a project holds them.
ADOPTION_HOUSE_RULES_BEFORE = b"# House rules, as both older releases word them\n"
ADOPTION_AGENT_BEFORE = b'{"name": "agent", "description": "as both older releases word it"}\n'
#: Each hook's source and its content in the releases before the target, and in the target.
ADOPTION_HOOKS_BEFORE: Mapping[str, bytes] = MappingProxyType(
    {
        ADOPTION_SHARED_HOOK_SOURCE: ADOPTION_SHARED_HOOK_BEFORE,
        ADOPTION_UNTAGGED_HOOK_SOURCE: ADOPTION_UNTAGGED_HOOK_BEFORE,
        ADOPTION_EDITED_HOOK_SOURCE: ADOPTION_EDITED_HOOK_BEFORE,
        ADOPTION_SIDE_HOOK_SOURCE: ADOPTION_SIDE_HOOK_BEFORE,
        ADOPTION_LATER_HOOK_SOURCE: ADOPTION_LATER_HOOK_BEFORE,
    }
)
ADOPTION_HOOKS_AT_TARGET: Mapping[str, bytes] = MappingProxyType(
    {
        ADOPTION_SHARED_HOOK_SOURCE: ADOPTION_SHARED_HOOK_AT_TARGET,
        ADOPTION_UNTAGGED_HOOK_SOURCE: ADOPTION_UNTAGGED_HOOK_AT_TARGET,
        ADOPTION_EDITED_HOOK_SOURCE: ADOPTION_EDITED_HOOK_AT_TARGET,
        ADOPTION_SIDE_HOOK_SOURCE: ADOPTION_SIDE_HOOK_AT_TARGET,
        ADOPTION_LATER_HOOK_SOURCE: ADOPTION_LATER_HOOK_AT_TARGET,
    }
)


def adoption_older_files(*, tool: bytes) -> Dict[str, bytes]:
    """A release before the engine: the older release's files without `layout.json`, `tool` at `MOVED_TOOL_SOURCE`
    instead of `TOOL_SOURCE`, each hook at its content before the target, and the seeded rule and the tolerant agent as
    `ADOPTION_HOUSE_RULES_BEFORE` and `ADOPTION_AGENT_BEFORE`; the Kiro guide's source holds `GUIDE_OLDER`."""
    files = dict(OLDER_RELEASE.files)
    del files[LAYOUT_PATH]
    del files[TOOL_SOURCE]
    files.update(ADOPTION_HOOKS_BEFORE)
    files.update(
        {
            MOVED_TOOL_SOURCE: tool,
            HOUSE_RULES_SOURCE: ADOPTION_HOUSE_RULES_BEFORE,
            AGENT_SOURCE: ADOPTION_AGENT_BEFORE,
        }
    )
    return files


def adoption_target_files(*, later_hook: bytes) -> Dict[str, bytes]:
    """The target's tree, or with `later_hook` other than `ADOPTION_LATER_HOOK_AT_TARGET` the later release's: the
    classed release's files under `classed_layout()` (its rows give `seeded` and `tolerant`, and its `structured`
    member names D3's three targets), each hook at its content in the target, and `later_hook` as the later hook."""
    files = classed_release_files()
    files.update(ADOPTION_HOOKS_AT_TARGET)
    files[ADOPTION_LATER_HOOK_SOURCE] = later_hook
    return files


#: The two releases before the target, which ship no `layout.json`: the newer holds other content for the moved
#: `tool.py`, and both hold the same content for every other file.
ADOPTION_OLDER_RELEASE = Release(
    tag=ADOPTION_OLDER_TAG,
    files=MappingProxyType(adoption_older_files(tool=ADOPTION_TOOL_OLDER)),
    executable=EXECUTABLE_SOURCES,
)
ADOPTION_NEWER_RELEASE = Release(
    tag=ADOPTION_NEWER_TAG,
    files=MappingProxyType(adoption_older_files(tool=ADOPTION_TOOL_NEWER)),
    executable=EXECUTABLE_SOURCES,
)
#: The target and the release after it, which changes the later hook only.
ADOPTION_TARGET_RELEASE = Release(
    tag=ADOPTION_TARGET_TAG,
    files=MappingProxyType(adoption_target_files(later_hook=ADOPTION_LATER_HOOK_AT_TARGET)),
    executable=EXECUTABLE_SOURCES,
)
ADOPTION_LATER_RELEASE = Release(
    tag=ADOPTION_LATER_TAG,
    files=MappingProxyType(adoption_target_files(later_hook=ADOPTION_LATER_HOOK_AT_LATER)),
    executable=EXECUTABLE_SOURCES,
)
#: The releases of `main`, in order; the untagged commit follows the newer release's.
ADOPTION_RELEASES: Tuple[Release, ...] = (
    ADOPTION_OLDER_RELEASE,
    ADOPTION_NEWER_RELEASE,
    ADOPTION_TARGET_RELEASE,
    ADOPTION_LATER_RELEASE,
)
#: What the target installs for each part, as `INSTALLED` holds it for a release: the classed release's files, which
#: are `INSTALLED[NEWER_TAG]`'s, and the five hooks in the shared part.
ADOPTION_INSTALLED: Mapping[str, Mapping[str, bytes]] = MappingProxyType(
    {
        **INSTALLED[NEWER_TAG],
        TREE_SHARED: MappingProxyType(
            {
                **INSTALLED[NEWER_TAG][TREE_SHARED],
                ADOPTION_SHARED_HOOK_TARGET: ADOPTION_SHARED_HOOK_AT_TARGET,
                ADOPTION_UNTAGGED_HOOK_TARGET: ADOPTION_UNTAGGED_HOOK_AT_TARGET,
                ADOPTION_EDITED_HOOK_TARGET: ADOPTION_EDITED_HOOK_AT_TARGET,
                ADOPTION_SIDE_HOOK_TARGET: ADOPTION_SIDE_HOOK_AT_TARGET,
                ADOPTION_LATER_HOOK_TARGET: ADOPTION_LATER_HOOK_AT_TARGET,
            }
        ),
    }
)
#: Each install path of the target and its source path in the target.
ADOPTION_INSTALL_SOURCES: Mapping[str, str] = MappingProxyType(
    {
        **{path: INSTALL_SOURCES[path] for files in INSTALLED[NEWER_TAG].values() for path in files},
        ADOPTION_SHARED_HOOK_TARGET: ADOPTION_SHARED_HOOK_SOURCE,
        ADOPTION_UNTAGGED_HOOK_TARGET: ADOPTION_UNTAGGED_HOOK_SOURCE,
        ADOPTION_EDITED_HOOK_TARGET: ADOPTION_EDITED_HOOK_SOURCE,
        ADOPTION_SIDE_HOOK_TARGET: ADOPTION_SIDE_HOOK_SOURCE,
        ADOPTION_LATER_HOOK_TARGET: ADOPTION_LATER_HOOK_SOURCE,
    }
)
#: The class of each install path the target maps: the classed release's, and `managed` for each hook.
ADOPTION_FILE_CLASSES: Mapping[str, str] = MappingProxyType(
    {**CLASSED_FILE_CLASSES, **{path: CLASS_MANAGED for path in ADOPTION_HOOK_TARGETS}}
)


def adoption_installed_files(*, parts: Sequence[str]) -> Dict[str, bytes]:
    """What an install of the target writes for `parts` (tree and group names), install path to content."""
    found: Dict[str, bytes] = {}
    for part in parts:
        found.update(ADOPTION_INSTALLED[part])
    return found


# --- The adoption projects (issue #169, design § Testing Strategy "New fixtures") -----------------------------------
#: What a project of the adoption framework holds of each part, install path to content, each but the pre-commit hook
#: differing from the target's: the moved `tool.py` at the older release's content, the shared hook at both older
#: releases', the untagged hook at the untagged commit's, the edited hook with a local edit, the side hook at the
#: side-branch tag's, the later hook at the later release's, and the pre-commit hook at the target's; the seeded rule;
#: the tolerant agent and, as the Kiro rewrite writes it, the guide at both older releases' content.
ADOPTION_PROJECT_FILES: Mapping[str, Mapping[str, bytes]] = MappingProxyType(
    {
        TREE_SHARED: MappingProxyType(
            {
                TOOL_TARGET: ADOPTION_TOOL_OLDER,
                ADOPTION_SHARED_HOOK_TARGET: ADOPTION_SHARED_HOOK_BEFORE,
                ADOPTION_UNTAGGED_HOOK_TARGET: ADOPTION_UNTAGGED_HOOK_AT_UNTAGGED,
                ADOPTION_EDITED_HOOK_TARGET: ADOPTION_EDITED_HOOK_LOCAL,
                ADOPTION_SIDE_HOOK_TARGET: ADOPTION_SIDE_HOOK_AT_SIDE,
                ADOPTION_LATER_HOOK_TARGET: ADOPTION_LATER_HOOK_AT_LATER,
                PRE_COMMIT_TARGET: PRE_COMMIT,
            }
        ),
        TREE_CLAUDE: MappingProxyType({HOUSE_RULES_TARGET: ADOPTION_HOUSE_RULES_BEFORE}),
        TREE_KIRO: MappingProxyType({AGENT_TARGET: ADOPTION_AGENT_BEFORE, GUIDE_TARGET: GUIDE_OLDER_KIRO}),
    }
)
MARKER_FILENAME = "FRAMEWORK_COMMIT"
#: The marker of each tree, in the order of `framework_update_check.MARKER_PATHS`.
MARKER_TARGETS: Mapping[str, str] = MappingProxyType(
    {tree: f"{TREE_DIRS[tree]}/{MARKER_FILENAME}" for tree in (TREE_CLAUDE, TREE_KIRO)}
)
#: A marker without a release tag, `<commit> <YYYY-MM-DD>`, which `prompts/update.txt` step 2 reads by its first field.
ADOPTION_MARKER_LINE = "{commit} {date}" + LINE_FEED
ADOPTION_MARKER_DATE = "2000-02-02"


def adoption_project_files(*, trees: Sequence[str]) -> Dict[str, bytes]:
    """What a project of the adoption framework with the client trees `trees` holds of the target's install paths."""
    found = dict(ADOPTION_PROJECT_FILES[TREE_SHARED])
    for tree in trees:
        found.update(ADOPTION_PROJECT_FILES[tree])
    return found


def adoption_marker(*, commit: str) -> bytes:
    """A marker whose first field names `commit` and which names no release tag."""
    return ADOPTION_MARKER_LINE.format(commit=commit, date=ADOPTION_MARKER_DATE).encode(encoding=TEXT_ENCODING)


# --- Files ----------------------------------------------------------------------------------------------------------


def write_bytes(*, path: Path, data: bytes) -> None:
    """Write `data` exactly (no newline translation), creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def clear_tree(*, root: Path) -> None:
    """Remove everything in `root` but its `.git`."""
    for entry in root.iterdir():
        if entry.name == GIT_DIR_NAME:
            continue
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(path=entry)
        else:
            entry.unlink()


def is_link(*, path: Path) -> bool:
    """A symlink, or on Windows a junction (`Path.lstat()`'s `st_reparse_tag`); both the attribute and the constant
    exist only on Windows, so the check is narrowed on `sys.platform` as `framework_installer.paths._is_link` is."""
    if path.is_symlink():
        return True
    if sys.platform == "win32":
        return path.lstat().st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT
    return False


def outside_git(*, key: str) -> bool:
    """`snapshot`'s exclusion: `.git` and everything under it."""
    return key == GIT_DIR_NAME or key.startswith(f"{GIT_DIR_NAME}/")


def cache_dir_for(*, common_dir: Path, source: str) -> Path:
    """Where design D8 "Cache" puts the cache of `source`, given as git is given it (a URL as it is, a directory as
    its `Path.resolve().as_uri()`): `<common_dir>/framework-cache/<key>.git`, `<key>` the first 16 hexadecimal digits
    of the SHA-256 of that text in UTF-8, computed here, never by the engine."""
    key = hashlib.sha256(source.encode(encoding=TEXT_ENCODING)).hexdigest()[:CACHE_KEY_DIGITS]
    return common_dir / CACHE_DIR_NAME / f"{key}{CACHE_SUFFIX}"


def inside_cache(*, key: str) -> bool:
    """`snapshot_with_git`'s exclusion: the bare caches in the git directory and everything under them."""
    cache = f"{GIT_DIR_NAME}/{CACHE_DIR_NAME}"
    return key == cache or key.startswith(f"{cache}/")


def collect(*, root: Path, excluded: Callable[..., bool]) -> Dict[str, Optional[bytes]]:
    """Each path under `root` that `excluded` keeps, by POSIX path relative to `root`: a file's bytes, None for a
    directory, `LINK_PLACEHOLDER` and the target for a link (never followed)."""
    found: Dict[str, Optional[bytes]] = {}
    pending = [root]
    while pending:
        directory = pending.pop()
        for entry in directory.iterdir():
            key = entry.relative_to(root).as_posix()
            if excluded(key=key):
                continue
            if is_link(path=entry):
                found[key] = LINK_PLACEHOLDER + os.fsencode(filename=os.readlink(path=entry))
            elif entry.is_dir():
                found[key] = None
                pending.append(entry)
            else:
                found[key] = entry.read_bytes()
    return dict(sorted(found.items()))


def snapshot(*, root: Path) -> Dict[str, Optional[bytes]]:
    """Each path under `root` outside `.git`, mapped to its bytes (None for a directory)."""
    return collect(root=root, excluded=outside_git)


def snapshot_with_git(*, root: Path) -> Dict[str, Optional[bytes]]:
    """`snapshot` with `.git/` mapped too, except `.git/framework-cache/`, the release caches (AC-1.4)."""
    return collect(root=root, excluded=inside_cache)


# --- `sha256sum --check`'s report (GNU coreutils) -------------------------------------------------------------------
SHA256SUM_RESULT_SEPARATOR = ": "
#: The quotes GNU coreutils' shell quoting opens a name with: on the Ubuntu runner `sha256sum --check` printed
#: `'.claude/rules/house rules.md': OK` (CI run 52364002957), while Git for Windows' build prints the bare name.
SHELL_QUOTE_OPENERS: Tuple[str, ...] = ("'", '"')


def sha256sum_results(*, output: str) -> List[Tuple[str, str]]:
    """Each line of `sha256sum --check`'s standard output as its file name and its result (`OK`, `FAILED`), a name
    printed in shell quoting read back with `shlex.split`; a line that is not `<name>: <result>` is an assertion."""
    results: List[Tuple[str, str]] = []
    for line in output.splitlines():
        name, separator, result = line.rpartition(SHA256SUM_RESULT_SEPARATOR)
        assert separator and name, f"{line!r} is not a `<name>: <result>` line of sha256sum --check"
        if name.startswith(SHELL_QUOTE_OPENERS):
            words = shlex.split(s=name)
            assert len(words) == 1, f"the quoted name {name!r} of sha256sum --check reads as {words}"
            name = words[0]
        results.append((name, result))
    return results


# --- Git fixtures ---------------------------------------------------------------------------------------------------


def environment_without_git_variables() -> Dict[str, str]:
    """This process's environment without any `GIT_` variable (a `GIT_DIR` set by a hook that runs the suite would
    otherwise point a fixture's git at that hook's repository)."""
    return {name: value for name, value in os.environ.items() if not name.upper().startswith(GIT_VARIABLE_PREFIX)}


def outcome(*, completed: subprocess.CompletedProcess[str]) -> str:
    return (
        f"{completed.args}: exit {completed.returncode}\n--- stdout\n{completed.stdout}\n--- stderr\n{completed.stderr}"
    )


def run_bounded(*, argv: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """`argv` from `cwd` through the real `subprocess.run`: bounded, no input, both streams captured as text; a child
    that overruns its bound fails the test on an assertion."""
    try:
        return REAL_RUN(
            args=list(argv),
            cwd=str(cwd),
            env=environment_without_git_variables(),
            capture_output=True,
            encoding=TEXT_ENCODING,
            errors=DECODE_ERRORS,
            stdin=subprocess.DEVNULL,
            timeout=CHILD_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as expired:
        raise AssertionError(f"{list(argv)} in {cwd} did not end within {CHILD_TIMEOUT_SECONDS} s") from expired


def assert_git_on_path() -> None:
    assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING


def no_hooks(*, tmp_path: Path) -> Path:
    """The empty hooks directory every fixture git call points `core.hooksPath` at."""
    hooks = tmp_path / NO_HOOKS_DIR_NAME
    hooks.mkdir(parents=True, exist_ok=True)
    return hooks


class GitFixture:
    """A real git repository of one test, under its `tmp_path`, run with `UpdateProject.identity`'s options."""

    def __init__(self, *, root: Path, hooks: Path) -> None:
        self.root = root
        self.hooks = hooks

    def identity(self) -> List[str]:
        """Hooks off, a fixed user, no signing of a commit or a tag, no newline conversion, `main`, and no automatic
        maintenance: a `git commit` otherwise starts a detached `git maintenance run --auto` that can still hold
        `.git/objects/maintenance.lock` while a test snapshots the repository, and removes it before the next snapshot
        (CI runs 52413415178 and 52579297226, `test_redirecting_variables_ignored`)."""
        options = (
            f"core.hooksPath={self.hooks.as_posix()}",
            "user.name=test",
            "user.email=test@example.invalid",
            "commit.gpgsign=false",
            "tag.gpgsign=false",
            "tag.forceSignAnnotated=false",
            "core.autocrlf=false",
            f"init.defaultBranch={TRUNK}",
            *NO_AUTOMATIC_MAINTENANCE,
        )
        return [part for option in options for part in (COMMAND_FLAG, option)]

    def git(self, *, args: Sequence[str], cwd: Optional[Path] = None) -> str:
        """One git command of the fixture, in `cwd` (the repository by default); a failure is an assertion."""
        completed = run_bounded(argv=[GIT_PROGRAM, *self.identity(), *args], cwd=cwd or self.root)
        assert completed.returncode == GIT_SUCCESS, f"git {' '.join(args)} failed; {outcome(completed=completed)}"
        return completed.stdout

    def commit_all(self, *, message: str) -> None:
        """Stage every change of the working tree and commit it."""
        self.git(args=ADD_ALL)
        self.git(args=[*COMMIT, message])

    def commit_of(self, *, revision: str) -> str:
        """The commit `revision` names, peeled."""
        return self.git(args=[*REV_PARSE_VERIFY, f"{revision}{PEEL_TO_COMMIT}"]).strip()


class FrameworkFixture(GitFixture):
    """The fixture framework: a work repository whose `main` carries the releases, and the bare `framework.git` it
    pushed `main` and every tag into. `url` is the bare repository's file URL; `commits` maps each tag to its
    commit."""

    def __init__(self, *, root: Path, bare: Path, hooks: Path) -> None:
        super().__init__(root=root, hooks=hooks)
        self.bare = bare
        self.url = bare.as_uri()
        self.releases: Tuple[Release, ...] = ()
        self.commits: Dict[str, str] = {}
        self.side_tag = SIDE_TAG

    def build(self, *, releases: Sequence[Release]) -> FrameworkFixture:
        self.git(args=[*INIT, self.root.as_posix()], cwd=self.root.parent)
        for release in releases:
            self.commit_release(release=release)
        self.commit_side(base=releases[-1].tag)
        self.publish()
        self.releases = tuple(releases)
        self.commits = {tag: self.commit_of(revision=tag) for tag in (*(item.tag for item in releases), SIDE_TAG)}
        return self

    def commit_release(self, *, release: Release) -> None:
        """`release`'s tree as the next commit of `main`, tagged with its tag."""
        clear_tree(root=self.root)
        for relative, data in release.files.items():
            write_bytes(path=self.root / relative, data=data)
        self.git(args=ADD_ALL)
        self.set_modes(release=release)
        self.git(args=[*COMMIT, RELEASE_COMMIT.format(tag=release.tag)])
        self.git(args=[*TAG_ANNOTATED, TAG_MESSAGE.format(tag=release.tag), release.tag])

    def set_modes(self, *, release: Release) -> None:
        """Mode `100755` in the index for `release.executable`, `100644` for every other file, on any host, and the
        work tree's execute bits to match: on a POSIX host a work tree that disagrees with the index is a local
        change, and a later checkout that rewrites the file refuses (CI run 53031058558, `commit_side`)."""
        unknown = sorted(release.executable - set(release.files))
        assert not unknown, f"{release.tag} marks {unknown} executable but holds no such file"
        executable = sorted(release.executable)
        plain = sorted(set(release.files) - release.executable)
        if executable:
            self.git(args=[*MAKE_EXECUTABLE, *executable])
        if plain:
            self.git(args=[*MAKE_PLAIN, *plain])
        for relative in executable:
            path = self.root / relative
            path.chmod(mode=path.stat().st_mode | EXECUTE_BITS)
        for relative in plain:
            path = self.root / relative
            path.chmod(mode=path.stat().st_mode & ~EXECUTE_BITS)

    def commit_side(self, *, base: str) -> None:
        """`SIDE_TAG` on a commit on top of `base` that `main` does not contain."""
        self.git(args=[*CHECKOUT_DETACHED, base])
        write_bytes(path=self.root / TOOL_SOURCE, data=TOOL_SIDE)
        self.commit_all(message=SIDE_COMMIT)
        self.git(args=[*TAG_ANNOTATED, TAG_MESSAGE.format(tag=SIDE_TAG), SIDE_TAG])
        self.git(args=[*CHECKOUT, TRUNK])

    def publish(self) -> None:
        """The bare `framework.git`, holding `main` and every tag."""
        self.git(args=[*INIT_BARE, self.bare.as_posix()], cwd=self.bare.parent)
        self.git(args=[*REMOTE_ADD, self.bare.as_posix()])
        self.git(args=PUSH_TRUNK_AND_TAGS)


class ProjectFixture(GitFixture):
    """A temporary git project: `origin` names a path that does not exist, and `trees` are its present trees."""

    def __init__(self, *, root: Path, origin: Path, hooks: Path, trees: Tuple[str, ...]) -> None:
        super().__init__(root=root, hooks=hooks)
        self.origin = origin
        self.trees = trees

    def build(self) -> ProjectFixture:
        assert not self.origin.exists(), f"{self.origin} exists: a project's origin is a missing path"
        self.git(args=[*INIT, self.root.as_posix()], cwd=self.root.parent)
        self.git(args=[*REMOTE_ADD, self.origin.as_posix()])
        write_bytes(path=self.root / GITIGNORE, data=GITIGNORE_BYTES)
        for tree in self.trees:
            relative, data = TREE_PROJECT_FILES[tree]
            write_bytes(path=self.root / relative, data=data)
        self.commit_all(message=PROJECT_COMMIT)
        return self


def make_framework(*, tmp_path: Path, releases: Sequence[Release], name: str = FRAMEWORK_NAME) -> FrameworkFixture:
    """The fixture framework under `tmp_path`: `releases` in order on `main`, `SIDE_TAG` off it, both published."""
    assert_git_on_path()
    assert releases, "the fixture framework needs at least one release"
    late = [release.tag for release in releases if release.tag >= SIDE_TAG]
    assert not late, f"{late} do not order before {SIDE_TAG}, the side-branch tag"
    framework = FrameworkFixture(
        root=tmp_path / f"{name}{WORK_SUFFIX}",
        bare=tmp_path / f"{name}{BARE_SUFFIX}",
        hooks=no_hooks(tmp_path=tmp_path),
    )
    return framework.build(releases=releases)


def make_project(*, tmp_path: Path, trees: Sequence[str], name: str = PROJECT_NAME) -> ProjectFixture:
    """A committed temporary project under `tmp_path` with the client trees `trees` (`TREE_CLAUDE`, `TREE_KIRO`)."""
    assert_git_on_path()
    unknown = sorted(set(trees) - set(TREE_DIRS))
    assert not unknown, f"no such tree {unknown}: a project's trees are {sorted(TREE_DIRS)}"
    project = ProjectFixture(
        root=tmp_path / name,
        origin=tmp_path / f"{name}{MISSING_ORIGIN_SUFFIX}",
        hooks=no_hooks(tmp_path=tmp_path),
        trees=tuple(trees),
    )
    return project.build()


# --- The adoption fixtures (issue #169, DL-019) ---------------------------------------------------------------------


class AdoptionFrameworkFixture(FrameworkFixture):
    """The adoption framework (DL-019): `main` carries its releases with an untagged commit right after the newer
    release's, which changes the untagged hook only; `ADOPTION_SIDE_TAG`, which orders before the target, tags a commit
    on top of the newer release that `main` does not contain, which changes the side hook only. `untagged_commit` is
    the untagged commit's id, and `commits` maps each tag, the side tag among them, to its commit."""

    def __init__(self, *, root: Path, bare: Path, hooks: Path) -> None:
        super().__init__(root=root, bare=bare, hooks=hooks)
        self.side_tag = ADOPTION_SIDE_TAG
        self.untagged_commit = ""

    def build(self, *, releases: Sequence[Release]) -> AdoptionFrameworkFixture:
        tags = [release.tag for release in releases]
        assert ADOPTION_NEWER_TAG in tags, (
            f"{tags} lack {ADOPTION_NEWER_TAG}, the base of the untagged and side commits"
        )
        self.git(args=[*INIT, self.root.as_posix()], cwd=self.root.parent)
        for release in releases:
            self.commit_release(release=release)
            if release.tag == ADOPTION_NEWER_TAG:
                self.commit_untagged()
        self.commit_side(base=ADOPTION_NEWER_TAG)
        self.publish()
        self.releases = tuple(releases)
        self.commits = {tag: self.commit_of(revision=tag) for tag in (*tags, self.side_tag)}
        return self

    def commit_paths(self, *, paths: Sequence[str], message: str) -> None:
        """Stage `paths` alone and commit them: a commit that changes those files only, on any host."""
        self.git(args=[*ADD_PATHS, *paths])
        self.git(args=[*COMMIT, message])

    def commit_untagged(self) -> None:
        """The untagged hook at `ADOPTION_UNTAGGED_HOOK_AT_UNTAGGED` as the next commit of `main`, which no tag
        names."""
        write_bytes(path=self.root / ADOPTION_UNTAGGED_HOOK_SOURCE, data=ADOPTION_UNTAGGED_HOOK_AT_UNTAGGED)
        self.commit_paths(paths=[ADOPTION_UNTAGGED_HOOK_SOURCE], message=UNTAGGED_COMMIT)
        self.untagged_commit = self.commit_of(revision=HEAD)

    def commit_side(self, *, base: str) -> None:
        """`ADOPTION_SIDE_TAG` on a commit on top of `base` that `main` does not contain: the side hook at
        `ADOPTION_SIDE_HOOK_AT_SIDE`."""
        self.git(args=[*CHECKOUT_DETACHED, base])
        write_bytes(path=self.root / ADOPTION_SIDE_HOOK_SOURCE, data=ADOPTION_SIDE_HOOK_AT_SIDE)
        self.commit_paths(paths=[ADOPTION_SIDE_HOOK_SOURCE], message=SIDE_COMMIT)
        self.git(args=[*TAG_ANNOTATED, TAG_MESSAGE.format(tag=self.side_tag), self.side_tag])
        self.git(args=[*CHECKOUT, TRUNK])


class AdoptionProjectFixture(ProjectFixture):
    """An install of the adoption framework that holds no lock: `ProjectFixture`'s project, then one more commit of
    `adoption_project_files(trees=...)` and, when `marker_commit` is given, the marker of each present tree naming it.
    `files` and `markers` map each path that commit wrote to its bytes."""

    def __init__(
        self, *, root: Path, origin: Path, hooks: Path, trees: Tuple[str, ...], marker_commit: Optional[str]
    ) -> None:
        super().__init__(root=root, origin=origin, hooks=hooks, trees=trees)
        self.marker_commit = marker_commit
        self.files: Dict[str, bytes] = {}
        self.markers: Dict[str, bytes] = {}

    def build(self) -> AdoptionProjectFixture:
        super().build()
        self.files = adoption_project_files(trees=self.trees)
        if self.marker_commit is not None:
            marker = adoption_marker(commit=self.marker_commit)
            self.markers = {path: marker for tree, path in MARKER_TARGETS.items() if tree in self.trees}
        for relative, data in {**self.files, **self.markers}.items():
            write_bytes(path=self.root / relative, data=data)
        self.commit_all(message=ADOPTION_PROJECT_COMMIT)
        return self


def make_adoption_framework(*, tmp_path: Path, name: str = FRAMEWORK_NAME) -> AdoptionFrameworkFixture:
    """The adoption framework under `tmp_path`: `ADOPTION_RELEASES` and the untagged commit on `main`,
    `ADOPTION_SIDE_TAG` off it, all published."""
    assert_git_on_path()
    assert ADOPTION_SIDE_TAG < ADOPTION_TARGET_TAG, f"{ADOPTION_SIDE_TAG} does not order before {ADOPTION_TARGET_TAG}"
    framework = AdoptionFrameworkFixture(
        root=tmp_path / f"{name}{WORK_SUFFIX}",
        bare=tmp_path / f"{name}{BARE_SUFFIX}",
        hooks=no_hooks(tmp_path=tmp_path),
    )
    return framework.build(releases=ADOPTION_RELEASES)


def make_adoption_project(
    *, tmp_path: Path, trees: Sequence[str], marker_commit: Optional[str] = None, name: str = PROJECT_NAME
) -> AdoptionProjectFixture:
    """A committed project under `tmp_path` with the client trees `trees` that holds an install of the adoption
    framework and no lock; with `marker_commit` (the design's marker names `untagged_commit`), each present tree's
    marker names that commit."""
    assert_git_on_path()
    unknown = sorted(set(trees) - set(TREE_DIRS))
    assert not unknown, f"no such tree {unknown}: a project's trees are {sorted(TREE_DIRS)}"
    project = AdoptionProjectFixture(
        root=tmp_path / name,
        origin=tmp_path / f"{name}{MISSING_ORIGIN_SUFFIX}",
        hooks=no_hooks(tmp_path=tmp_path),
        trees=tuple(trees),
        marker_commit=marker_commit,
    )
    return project.build()


# --- The process recorder -------------------------------------------------------------------------------------------


def is_git(*, argv: Sequence[str]) -> bool:
    return bool(argv) and Path(argv[0]).stem.lower() == GIT_PROGRAM


@dataclass(frozen=True)
class GitCall:
    """A git argv split at its subcommand: the global options before it, the subcommand, and its arguments."""

    options: Tuple[str, ...]
    command: str
    arguments: Tuple[str, ...]

    def configs(self) -> List[str]:
        """The value of each `-c` among the global options, in order."""
        values: List[str] = []
        index = 0
        while index < len(self.options):
            option = self.options[index]
            if option in GIT_VALUE_OPTIONS and index + 1 < len(self.options):
                if option == COMMAND_FLAG:
                    values.append(self.options[index + 1])
                index += 2
            else:
                index += 1
        return values

    def option_value(self, *, prefix: str) -> Optional[str]:
        """The value of the last global option that starts with `prefix` (`--git-dir=`), None when none does."""
        values = [option[len(prefix) :] for option in self.options if option.startswith(prefix)]
        return values[-1] if values else None


def git_call_of(*, argv: Sequence[str]) -> Optional[GitCall]:
    """`argv` split at its subcommand, or None when it does not start git."""
    if not is_git(argv=argv):
        return None
    index = 1
    while index < len(argv) and argv[index].startswith(OPTION_PREFIX):
        index += 2 if argv[index] in GIT_VALUE_OPTIONS else 1
    if index >= len(argv):
        return GitCall(options=tuple(argv[1:]), command="", arguments=())
    return GitCall(options=tuple(argv[1:index]), command=argv[index], arguments=tuple(argv[index + 1 :]))


def argv_of(*, args: Sequence[Any], kwargs: Mapping[str, Any]) -> List[str]:
    command = args[0] if args else kwargs.get(KWARG_ARGS, ())
    if isinstance(command, (str, bytes, os.PathLike)):
        return [os.fsdecode(filename=command)]
    return [os.fsdecode(filename=part) for part in command]


def stdin_bytes(*, kwargs: Mapping[str, Any]) -> Optional[bytes]:
    """What a call hands its child on standard input: `input`, or what remains of a file object given as `stdin`
    (read without moving it); None for no input, `DEVNULL`, `PIPE` or a descriptor."""
    given = kwargs.get(KWARG_INPUT)
    if isinstance(given, str):
        return given.encode(encoding=TEXT_ENCODING)
    if isinstance(given, bytes):
        return given
    target: Any = kwargs.get(KWARG_STDIN)
    if not all(hasattr(target, name) for name in (ATTRIBUTE_READ, ATTRIBUTE_SEEK, ATTRIBUTE_TELL)):
        return None
    position = target.tell()
    data = target.read()
    target.seek(position)  # a file object's seek takes its offset positionally
    return data.encode(encoding=TEXT_ENCODING) if isinstance(data, str) else bytes(data)


class RecordedCall:
    """One `subprocess.run` call or one `subprocess.Popen`: its argv, its keyword arguments and its input."""

    def __init__(self, *, argv: List[str], kwargs: Dict[str, Any], stdin: Optional[bytes]) -> None:
        self.argv = argv
        self.kwargs = kwargs
        self.stdin = stdin

    @property
    def git(self) -> Optional[GitCall]:
        return git_call_of(argv=self.argv)


def recorded_call(*, args: Sequence[Any], kwargs: Mapping[str, Any]) -> RecordedCall:
    return RecordedCall(argv=argv_of(args=args, kwargs=kwargs), kwargs=dict(kwargs), stdin=stdin_bytes(kwargs=kwargs))


class ProcessRecord:
    """Every `subprocess.run` call (`runs`) and every process started (`processes`, one per `subprocess.Popen`, which
    each run starts too) while `recording_processes` is active."""

    def __init__(self) -> None:
        self.runs: List[RecordedCall] = []
        self.processes: List[RecordedCall] = []

    def git_processes(self) -> List[RecordedCall]:
        """Every git process started, however it was started."""
        return [call for call in self.processes if is_git(argv=call.argv)]

    def git_commands(self, *, command: str) -> List[RecordedCall]:
        """Every git process started whose subcommand is `command`."""
        return [call for call in self.git_processes() if call.git is not None and call.git.command == command]

    def inputs(self, *, command: str) -> List[bytes]:
        """The standard input of every run and every process of the git subcommand `command` that carried one."""
        calls = [*self.runs, *self.processes]
        return [
            call.stdin
            for call in calls
            if call.stdin is not None and call.git is not None and call.git.command == command
        ]


@contextlib.contextmanager
def recording_processes() -> Iterator[ProcessRecord]:
    """Record every `subprocess.run` call and every `subprocess.Popen` of one block, each delegated to the real one."""
    record = ProcessRecord()
    original_run = subprocess.run
    original_popen = subprocess.Popen

    def recording_run(*args: Any, **kwargs: Any) -> Any:
        record.runs.append(recorded_call(args=args, kwargs=kwargs))
        return original_run(*args, **kwargs)

    def recording_popen(*args: Any, **kwargs: Any) -> Any:
        record.processes.append(recorded_call(args=args, kwargs=kwargs))
        return original_popen(*args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=subprocess, name=ATTRIBUTE_RUN, value=recording_run)
        patch.setattr(target=subprocess, name=ATTRIBUTE_POPEN, value=recording_popen)
        yield record


def env_difference(*, given: object, expected: Mapping[str, str]) -> str:
    """How a child's `env` differs from `expected`, by variable name only (never a value); "" when it equals it."""
    if not isinstance(given, Mapping):
        return f"env is {type(given).__name__}, not a mapping"
    if dict(given) == dict(expected):
        return ""
    missing = sorted(set(expected) - set(given))
    extra = sorted(set(given) - set(expected))
    changed = sorted(name for name in set(given) & set(expected) if given[name] != expected[name])
    return f"env lacks {missing}, adds {extra} and changes {changed}"


def call_isolation_failures(*, call: RecordedCall, root: Path, env: Mapping[str, str]) -> List[str]:
    """Each way one git process breaks § Git calls' "Prefix" and "Process": the prefix after the program, `env`, the
    root as its directory, no shell, and no input but `cat-file --batch`'s names."""
    failures: List[str] = []
    if tuple(call.argv[1 : 1 + len(ISOLATION_PREFIX)]) != ISOLATION_PREFIX:
        failures.append(f"{call.argv} does not start with git {' '.join(ISOLATION_PREFIX)}")
    difference = env_difference(given=call.kwargs.get(KWARG_ENV), expected=env)
    if difference:
        failures.append(f"{call.argv}: {difference}")
    directory = call.kwargs.get(KWARG_CWD)
    if directory is None or Path(directory).resolve() != root.resolve():
        failures.append(f"{call.argv} runs in {directory!r}, not in {root}")
    if call.kwargs.get(KWARG_SHELL):
        failures.append(f"{call.argv} runs through a shell")
    command = call.git.command if call.git is not None else ""
    if command != CAT_FILE and call.kwargs.get(KWARG_STDIN) != subprocess.DEVNULL:
        failures.append(f"{call.argv}: its standard input is {call.kwargs.get(KWARG_STDIN)!r}, not DEVNULL")
    return failures


def isolation_failures(*, record: ProcessRecord, root: Path, env: Mapping[str, str]) -> List[str]:
    """Each way a recorded git process breaks § Git calls' isolation; `env` is what `listing_env()` gives."""
    failures: List[str] = []
    for call in record.git_processes():
        failures.extend(call_isolation_failures(call=call, root=root, env=env))
    return failures


# --- The open recorder ----------------------------------------------------------------------------------------------


class OpenRecord:
    """Every path given to `Path.read_bytes`, `Path.read_text`, `Path.open`, `open`, `io.open` or `os.open`."""

    def __init__(self) -> None:
        self.paths: List[Path] = []

    def under(self, *, directory: Path) -> List[Path]:
        """The paths recorded that are `directory` or lie under it, resolved."""
        resolved = directory.resolve()
        opened = {path.resolve() for path in self.paths}
        return sorted(path for path in opened if path == resolved or resolved in path.parents)

    def with_part(self, *, name: str) -> List[Path]:
        """The paths recorded that hold a component `name` (`credentials`), resolved."""
        return sorted({path.resolve() for path in self.paths if name in path.resolve().parts})


@contextlib.contextmanager
def recording_opens() -> Iterator[OpenRecord]:
    """Record every file opened by path for one block, delegating each to the real call."""
    record = OpenRecord()
    original_read_bytes: Callable[..., bytes] = Path.read_bytes
    original_read_text: Callable[..., str] = Path.read_text
    original_path_open: Callable[..., Any] = Path.open
    original_open: Callable[..., Any] = builtins.open
    original_os_open: Callable[..., int] = os.open

    def note(*, target: Any) -> None:
        if isinstance(target, (str, bytes, os.PathLike)):
            record.paths.append(Path(os.fsdecode(filename=target)))

    def spy_read_bytes(self: Path) -> bytes:
        note(target=self)
        return original_read_bytes(self)

    def spy_read_text(self: Path, *args: Any, **kwargs: Any) -> str:
        note(target=self)
        return original_read_text(self, *args, **kwargs)

    def spy_path_open(self: Path, *args: Any, **kwargs: Any) -> Any:
        note(target=self)
        return original_path_open(self, *args, **kwargs)

    def spy_open(file: Any, *args: Any, **kwargs: Any) -> Any:
        note(target=file)
        return original_open(file, *args, **kwargs)

    def spy_os_open(*args: Any, **kwargs: Any) -> int:
        note(target=kwargs.get(KWARG_PATH, args[0] if args else None))
        return original_os_open(*args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=Path, name=ATTRIBUTE_READ_BYTES, value=spy_read_bytes)
        patch.setattr(target=Path, name=ATTRIBUTE_READ_TEXT, value=spy_read_text)
        patch.setattr(target=Path, name=ATTRIBUTE_OPEN, value=spy_path_open)
        patch.setattr(target=builtins, name=ATTRIBUTE_OPEN, value=spy_open)
        patch.setattr(target=io, name=ATTRIBUTE_OPEN, value=spy_open)
        patch.setattr(target=os, name=ATTRIBUTE_OPEN, value=spy_os_open)
        yield record
