"""Tests of the installer engine's ``adopt`` verb, ``framework_installer.adoption`` with ``framework_installer.cli``,
and of the first update from an adopted lock (issue #169, ``tasks.md`` tasks 3.1 and 4.1; AC-1 to AC-5, UB-1; design D1,
D3 to D10, § Testing Strategy "Adoption" and § Correctness Properties "AC-1, AC-2": D4's rules and the ties of D4 "The
base" as exhaustive examples, and "AC-4": the proposed overlays as a Hypothesis property).

Loading: the shared ``framework_installer_fixtures.py`` is loaded by path at import, as the other engine suites load
it. The engine is loaded by ``load_adoption_engine(patch=...)`` in each test's own body, inside its
``pytest.MonkeyPatch.context()`` (the ``tasks.md`` preamble): ``cli`` first, then ``adoption`` through
``Installer.module``, which asserts the file and each name, so a checkout without task 3.3's module fails every row on
that assertion. Every fixture is built before the engine runs, and every repository lies under the test's
``tmp_path``.

How the tests drive the engine (``Engine.run``): in process, ``cli.main(argv=[...])`` from the project root with
``sys.stdout`` and ``sys.stderr`` replaced and a handler on the root logger for the reasons; as a child,
``sys.executable`` runs the entry script ``framework_install.py`` beside the package from the project root through
``fx.run_bounded``. A valid adoption runs from a project on a branch D1 step 7 accepts, ``framework-update-<YYYYMMDD>``
by default, with the install committed.

The interface these rows fix for task 3.3:

* ``framework_install.py adopt --release TAG [--source SOURCE]``, the subparser of ``AdoptCommand``; it takes no
  ``--group`` and no ``--plan-only``, each the usage status 2 (D1).
* ``framework_installer.adoption`` defines ``AdoptCommand``, a subclass of ``commands.NewLockCommand`` whose ``verb``
  is ``adopt``; ``ADOPT_TREE_TEXTS``, a ``commands.TreeTexts`` whose three texts each hold the word ``adopt``;
  ``ADOPT_REASON``, the text "differed from every framework version at adoption"; and ``MODE_RECORDED_LINE``, the text
  "update.mode recorded" (D4, D7). ``cli.ENGINE_MODULES`` holds the module (D1).
* Exit statuses: 0 for an adoption, 22 for each refusal of D1 steps 1 to 10, before any write and, for steps 1 to 4,
  before any process; a refusal names what D1 says it names: the tag (steps 1, 8, 9, with ``layout.json``'s path for
  step 9), ``commands.MESSAGE_LOCK_EXISTS`` (step 2), ``framework_settings.MESSAGE_MIGRATE_FIRST`` (step 4), the word
  ``adopt`` (step 7) and the marker's path (step 10); it never names a refused source (step 5) or a marker's field
  (step 10).
* ``framework_settings.refuse_beside_old_files(*, root)`` raises ``SettingsError`` whose ``message`` is
  ``MESSAGE_MIGRATE_FIRST`` while ``config/framework.json`` is absent beside ``config/delivery.json`` or
  ``config/gitlab.json``, and returns otherwise (D1 step 4).
* Standard output (D9): the settings lines first, ``framework_update_check.SOURCE_RECORDED_LINE`` then
  ``MODE_RECORDED_LINE``, each only when that value is written (D7); then one line per target path, sorted by path:
  the word (``managed``, ``merged``, ``seeded``, ``tolerant``, ``project`` or ``absent``), a TAB and the path, a
  ``merged`` line with a base adding a TAB and the base's release tag or marker path, a ``tolerant`` line left to the
  merge adding a TAB and ``left to merge``; after them only ``overlay`` lines (task 4.1's, below). No line, and no
  reason, holds the framework source's URL or path, a commit, or a URL of the settings.
* The lock JSON is exactly D4's table: ``format`` 1, ``release_tag`` the target, ``groups`` the chosen groups (D8),
  ``files`` each recorded path's source (a based path's in its base), ``left_to_merge`` the differing tolerant paths,
  ``classes`` every recorded path's class, ``reasons`` ``ADOPT_REASON`` for each ``project`` path, and ``bases``
  ``{"release": <tag>}`` or ``{"marker": <marker path>}`` per based path; no other member. The checksum file holds one
  line per recorded path: the file's digest for a based path, the target's for every other.
* ``adopt`` changes no file but ``config/framework-lock.json``, ``config/framework-lock.sha256`` and, when it records
  a value, ``config/framework.json``; it moves no ref and commits nothing (§ Data flow step 9).
  ``config/framework.json`` then holds ``update.mode`` ``ask`` and ``update.source_url`` the ``--source`` URL, or a
  directory source's ``origin`` URL without its user information, for each value that was at its default, and keeps
  each set one (D7).

The interface the rows of task 4.1 fix for tasks 4.4 and 4.5:

* ``adoption.proposed_overlays(*, files, candidates, targets)``, a pure function (D10): ``files`` maps each ``project``
  path to its file's bytes (LF only), ``candidates`` each such path to the candidates' contents at its source with its
  rewrite applied, the newest first, and ``targets`` each such path to the target's content. The reference of a path is
  the one of its target content and its candidates with the highest line ratio; it gives a sequence of
  ``overlays.Overlay`` items of the kind ``replace`` whose members are ``text`` and ``replacement``, each the differing
  words of one line of the reference and of the file (white space around them aside), proposed for each path whose
  file holds a pair two or more paths hold and whose target content holds its ``text``, each once.
* ``adopt`` prints after the class lines one line per proposal, sorted by path and then by its JSON: ``overlay``, a
  TAB, the path, a TAB and ``json.dumps(sort_keys=True, separators=(",", ":"))`` of its lock object (``kind``,
  ``path``, ``replacement``, ``text``); the lock it writes holds no ``overlays`` member (D9, D10).
* ``verify`` without ``--offline`` reads each base of the lock (``with_bases`` before ``overlaid``): a based path whose
  base reads is not ``release differs``, one whose base does not read is, the drift status 20 (D5).
* ``apply`` merges an edited based file against its base, and leaves one whose base does not read as it is, printing
  ``conflict``, a TAB and the path, and recording it in ``left_to_merge``; ``plan`` is unchanged, and the lock ``apply``
  writes holds no ``bases`` member, every target path at the target's source and digest (D5, D6).
* ``own PATH --reason TEXT`` of a based path exits 0 and writes the lock JSON with ``PATH``'s base dropped and every
  other base kept; the checksum file is unchanged (D6).

Rows:

* ``test_adopt_records_each_class_and_changes_no_file`` (AC-1): the dual fixture project, and a dual project whose
  merged-class, managed, seeded and tolerant files equal the target's: every path's word, class, source, digest and
  base are D4's table, each rule's precedence included (a seeded and a tolerant file equal to a candidate stay
  ``seeded`` and ``tolerant``; a file equal to the target and to a candidate takes the target's class).
* ``test_adopt_chooses_a_base_by_content`` (AC-2): without a marker the moved ``tool.py`` names the older tag at its
  moved source path, and the files equal only to the side-branch tag, the release after the target or the untagged
  commit are ``project``; on a framework of the test's own, a base's source path is the target row's source where the
  base holds the content there, else the first matching path in sorted order.
* ``test_adopt_takes_the_marker_commit_as_candidate`` (AC-2): with both markers naming the untagged commit, its hook
  names ``.claude/FRAMEWORK_COMMIT``; with the Claude marker naming the older release's commit,
  ``.kiro/FRAMEWORK_COMMIT``.
* ``test_adopt_prefers_the_newest_tag`` (AC-2): the shared hook, and in a dual project the Kiro guide under its
  rewrite, name the newer of the two older tags, with and without a marker that also holds them.
* ``test_candidate_index_names_a_blob_the_cache_lacks`` (AC-2, D3 "Reading"): ``CandidateIndex.read`` of a candidate
  whose tree lists a blob the cache lacks raises an ``InstallerError`` that is none of ``adopt``'s refusals, naming the
  path and the candidate and no commit.
* ``test_adopt_refusals`` (D1, UB-1): every refusal of D1, the existing lock and both old settings files among them,
  and ``--group`` and ``--plan-only``.
* ``test_adopt_records_the_update_settings`` (AC-3): both values unset, ``update.mode`` set to ``off``,
  ``update.source_url`` set beside a ``--source`` naming another source, both set, and a directory source whose
  ``origin`` holds user information.
* ``test_adopt_names_the_files_written_before_a_failed_write`` (AC-3, D7 "Errors"): a write of the lock JSON that
  fails after the settings and the checksum file exits 1 and lists those two files, in that order.
* ``test_adopt_reports_a_settings_error_as_its_reason`` (AC-3, D7 "Errors"): through the entry script, a
  ``config/framework.json`` that ``read_settings`` refuses exits 1, each problem a line of its own, with no traceback.
* ``test_adopt_reports_a_source_it_cannot_record_as_its_reason`` (AC-3, D7 "Errors"): a ``set_value`` of a URL
  source that raises ``SettingsError``, and a ``framework_update_check.record_source`` of a directory source that
  raises ``UpdateCheckError``, each exit 1 with each detail a line of its own, no file listed and no file changed.
* ``test_adopt_names_the_settings_file_after_a_failed_mode_write`` (AC-3, D7 "Errors"): a ``set_value`` of
  ``update.mode`` that raises ``SettingsError`` after the source was written exits 1, prints the source's line alone
  and lists ``config/framework.json`` alone.
* ``test_adopt_runs_no_setup_step`` (AC-1, DL-026): in a project that holds ``.githooks/``, ``adopt`` starts no
  ``git config`` that writes and leaves ``.git/config`` unchanged.
* ``test_adopt_in_each_tree_combination`` (AC-4, D8): Claude-only, dual with the ``github`` group's file and Kiro-only,
  each with its markers naming the untagged commit and on another branch form, the Kiro-only one through the entry
  script.
* ``test_adopt_proposes_recurring_overlays`` (AC-4, D9, D10): two ``project`` hooks whose shebang the project replaced
  alike print one ``overlay`` line each; the same replacement in one hook prints none; neither lock holds an overlay.
* ``test_proposed_overlays_recur_and_apply`` (AC-4, Hypothesis): over ``project`` files built from one reference by
  line replacements, each with a target content that holds or lacks each replaced line, every proposal is a ``replace``
  ``overlay_problems`` accepts, ``overlaid`` applies to its path's target content and two or more paths hold; and every
  pair two paths hold beside a target content that holds its line is proposed.
* ``test_proposed_overlays_by_example`` (AC-4, D10 steps 1 and 2): a line replaced by a block of another line count is
  not proposed (requirements § Residuals), and a candidate closer to the file than the target content is the
  reference.
* ``test_first_update_after_adopt_runs_from_the_lock`` (AC-5, D6): after the adoption is committed, ``verify`` is
  clean; ``plan`` names each unchanged based file ``replace``, each absent one ``add`` and no ``project`` path;
  ``apply`` writes them and a lock without ``bases``; ``verify`` is clean again.
* ``test_apply_merges_an_edited_adopted_file_against_its_base`` (AC-5, D5): on a framework of the test's own whose
  older release holds a ``tool.py`` of several lines, an edit of it after adoption merges with the target's change.
* ``test_verify_reads_the_bases`` (AC-5, D5): in a dual project with bases of both kinds, ``verify`` names no
  ``release differs``.
* ``test_unreadable_base_is_a_conflict_and_release_differs`` (D5): with the marker moved off a commit the target
  contains, its based hook is ``release differs`` and an edit of it a ``conflict``, while the tag-based ``tool.py``
  beside it is neither.
* ``test_own_drops_the_base`` (D6): ``own`` of a marker-based and of a tag-based path drops each one's base; ``own`` of
  a path with no base keeps every base.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_adoption.py`` (needs git on PATH; no
network).
"""

from __future__ import annotations

import dataclasses
import hashlib
import importlib.util
import inspect
import io
import json
import logging
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, Dict, FrozenSet, List, Mapping, NamedTuple, Optional, Sequence, Set, Tuple

import hypothesis
import pytest
from hypothesis import strategies as st

HERE = Path(__file__).resolve().parent
FIXTURES_PATH = HERE / "framework_installer_fixtures.py"
FIXTURES_MODULE = "framework_installer_fixtures"


def _load_fixtures() -> ModuleType:
    """The shared fixtures, loaded by path once per process; ``sys.modules`` holds them for their dataclasses."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == FIXTURES_PATH:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {FIXTURES_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fx = _load_fixtures()

# --- The engine's names (design § Components, D1, D7) ---------------------------------------------------------------
CLI_MODULE = "cli"
COMMANDS_MODULE = "commands"
ADOPTION_MODULE = "adoption"
SETTINGS_MODULE = "framework_settings"
CHECK_MODULE = "framework_update_check"
NAME_MAIN = "main"
NAME_ENGINE_MODULES = "ENGINE_MODULES"
NAME_ADOPT_COMMAND = "AdoptCommand"
NAME_ADOPT_TREE_TEXTS = "ADOPT_TREE_TEXTS"
NAME_ADOPT_REASON = "ADOPT_REASON"
NAME_MODE_RECORDED_LINE = "MODE_RECORDED_LINE"
ADOPTION_NAMES: Tuple[str, ...] = (
    NAME_ADOPT_COMMAND,
    NAME_ADOPT_TREE_TEXTS,
    NAME_ADOPT_REASON,
    NAME_MODE_RECORDED_LINE,
)
NAME_NEW_LOCK_COMMAND = "NewLockCommand"
NAME_TREE_TEXTS = "TreeTexts"
NAME_MESSAGE_LOCK_EXISTS = "MESSAGE_LOCK_EXISTS"
NAME_SOURCE_RECORDED_LINE = "SOURCE_RECORDED_LINE"
NAME_READ_SETTINGS = "read_settings"
NAME_REFUSE_BESIDE_OLD_FILES = "refuse_beside_old_files"
NAME_SETTINGS_ERROR = "SettingsError"
NAME_MESSAGE_MIGRATE_FIRST = "MESSAGE_MIGRATE_FIRST"
NAME_NAMESPACE_UPDATE = "NAMESPACE_UPDATE"
NAME_KEY_UPDATE_MODE = "KEY_UPDATE_MODE"
NAME_KEY_UPDATE_SOURCE_URL = "KEY_UPDATE_SOURCE_URL"
SETTINGS_NAMES: Tuple[str, ...] = (
    NAME_READ_SETTINGS,
    NAME_SETTINGS_ERROR,
    NAME_MESSAGE_MIGRATE_FIRST,
    NAME_NAMESPACE_UPDATE,
    NAME_KEY_UPDATE_MODE,
    NAME_KEY_UPDATE_SOURCE_URL,
)
#: D1 step 4's keyword of `framework_settings.refuse_beside_old_files`.
REFUSE_BESIDE_OLD_FILES_KEYWORDS: Tuple[str, ...] = ("root",)
ENTRY_SCRIPT = fx.SCRIPTS_DIR / "framework_install.py"
MISSING_ENTRY_SCRIPT = f"{ENTRY_SCRIPT} is not a file: the entry script is not written yet"

# --- The design's literals (D4 `ADOPT_REASON`, D7 `MODE_RECORDED_LINE`) ---------------------------------------------
ADOPT_REASON_TEXT = "differed from every framework version at adoption"
MODE_RECORDED_TEXT = "update.mode recorded"

# --- Exit statuses (#168 design D10; issue #169 D1) -----------------------------------------------------------------
EXIT_SUCCESS = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_REFUSED = 22

# --- The command line (D1) ------------------------------------------------------------------------------------------
VERB_ADOPT = "adopt"
#: The verb as a word of a reason, so a temporary directory named after a test (`test_adopt_...`) does not count.
VERB_WORD_RE = re.compile(pattern=rf"\b{VERB_ADOPT}\b")
OPTION_RELEASE = "--release"
OPTION_SOURCE = "--source"
OPTION_GROUP = "--group"
OPTION_PLAN_ONLY = "--plan-only"
LOG_FORMAT = "%(message)s"
ATTRIBUTE_VERB = "verb"
ATTRIBUTE_STDOUT = "stdout"
ATTRIBUTE_STDERR = "stderr"

# --- What `adopt` prints (D9) ---------------------------------------------------------------------------------------
LINE_SEPARATOR = "\t"
LINE_FEED = "\n"
WORD_ABSENT = "absent"
WORD_MANAGED = fx.CLASS_MANAGED
WORD_MERGED = fx.CLASS_MERGED
WORD_SEEDED = fx.CLASS_SEEDED
WORD_TOLERANT = fx.CLASS_TOLERANT
WORD_PROJECT = fx.CLASS_PROJECT
LEFT_TO_MERGE = "left to merge"
#: Task 4.1's proposed overlay lines, which follow the class lines (D9, D10).
WORD_OVERLAY = "overlay"
OVERLAY_PREFIX = f"{WORD_OVERLAY}{LINE_SEPARATOR}"

# --- The lock (#168 D1; issue #169 D2) ------------------------------------------------------------------------------
LOCK_PATH = "config/framework-lock.json"
CHECKSUM_PATH = "config/framework-lock.sha256"
FIELD_FORMAT = "format"
FIELD_RELEASE_TAG = "release_tag"
FIELD_GROUPS = "groups"
FIELD_FILES = "files"
FIELD_LEFT_TO_MERGE = "left_to_merge"
FIELD_CLASSES = "classes"
FIELD_REASONS = "reasons"
FIELD_BASES = "bases"
FIELD_BASE_RELEASE = "release"
FIELD_BASE_MARKER = "marker"
LOCK_FORMAT = 1
CHECKSUM_LINE = "{digest}  {path}\n"
TEXT_ENCODING = "utf-8"

# --- The settings (D1 step 4, D7) -----------------------------------------------------------------------------------
CONFIG_DIR = "config"
SETTINGS_PATH = f"{CONFIG_DIR}/framework.json"
DELIVERY_PATH = f"{CONFIG_DIR}/delivery.json"
GITLAB_PATH = f"{CONFIG_DIR}/gitlab.json"
SETTINGS_UPDATE_MEMBER = "update"
SETTINGS_MODE_MEMBER = "mode"
SETTINGS_SOURCE_URL_MEMBER = "source_url"
UPDATE_MODE_ASK = "ask"
UPDATE_MODE_OFF = "off"
JSON_INDENT = 2
#: An old settings file's content: `refuse_beside_old_files` judges only that the file exists.
OLD_SETTINGS = b"{}\n"
#: A source URL the project's settings already record, which `adopt` keeps.
RECORDED_SOURCE_URL = "https://example.invalid/the-recorded-framework.git"
#: A URL with user information: a directory source's `origin`, recorded without it, and a refused `--source` (D1 5).
SOURCE_WITH_USER_INFORMATION = "https://user:token@example.invalid/framework.git"  # pragma: allowlist secret
SOURCE_USER_INFORMATION = "user:token"  # pragma: allowlist secret
SOURCE_WITHOUT_USER_INFORMATION = "https://example.invalid/framework.git"
#: The `<transport>::<address>` form `url_refusals` refuses.
TRANSPORT_SOURCE = "ext::git-remote-that-never-runs"
#: The commit of the files a test adds to an install before it adopts.
EXTRA_FILES_COMMIT = "Add the files this adoption needs"

# --- The trees, the markers and the branches (D1 step 7, D3, D8) ----------------------------------------------------
CLAUDE_ONLY: Tuple[str, ...] = (fx.TREE_CLAUDE,)
KIRO_ONLY: Tuple[str, ...] = (fx.TREE_KIRO,)
DUAL: Tuple[str, ...] = (fx.TREE_CLAUDE, fx.TREE_KIRO)
NO_TREE: Tuple[str, ...] = ()
NO_GROUP: Tuple[str, ...] = ()
GITHUB_GROUP: Tuple[str, ...] = (fx.GROUP_GITHUB,)
CLAUDE_MARKER = fx.MARKER_TARGETS[fx.TREE_CLAUDE]
KIRO_MARKER = fx.MARKER_TARGETS[fx.TREE_KIRO]
MARKER_PATHS: FrozenSet[str] = frozenset(fx.MARKER_TARGETS.values())
BRANCH_PREFIX = "framework-update-"
DATED_BRANCH = f"{BRANCH_PREFIX}20261231"
SECOND_DATED_BRANCH = f"{DATED_BRANCH}-2"
THIRD_DATED_BRANCH = f"{DATED_BRANCH}-3"
TARGET_BRANCH = f"{BRANCH_PREFIX}{fx.ADOPTION_TARGET_TAG}"
OTHER_RELEASE_BRANCH = f"{BRANCH_PREFIX}{fx.ADOPTION_NEWER_TAG}"

# --- The fixture's own git calls ------------------------------------------------------------------------------------
CHECKOUT_NEW_BRANCH: Tuple[str, ...] = ("checkout", "--quiet", "-b")
WORKTREE_ADD: Tuple[str, ...] = ("worktree", "add", "--quiet")
NEW_BRANCH_FLAG = "-b"
DETACH_FLAG = "--detach"
EVERY_REF: Tuple[str, ...] = ("for-each-ref", "--format=%(refname) %(objectname)")
REV_PARSE_HEAD: Tuple[str, ...] = ("rev-parse", "HEAD")
HEAD_REF_NAME: Tuple[str, ...] = ("rev-parse", "--symbolic-full-name", "HEAD")
SET_ORIGIN: Tuple[str, ...] = ("remote", "set-url", fx.ORIGIN)

# --- The refusals (D1) ----------------------------------------------------------------------------------------------
NO_CALENDAR_DATE = "v2026.13.01"
#: A lock JSON a project already holds: `refuse_lock` judges only that it exists.
EXISTING_LOCK = b'{"format": 1, "release_tag": "v2000.02.02"}\n'
#: A directory below a project's root that holds a client tree of its own, so the top-level check refuses it (step 6).
NESTED_DIR = "nested"
NESTED_TREE_FILE = f"{NESTED_DIR}/{fx.TREE_PROJECT_FILES[fx.TREE_CLAUDE][0]}"
NESTED_TREE_BYTES = b"{}\n"
UNTRACKED_NOTE = "notes.txt"
UNTRACKED_BYTES = b"An untracked note\n"
LOCAL_EDIT = b"A local edit\n"
#: A marker's first field that is a release tag, which `MERGE_ID_RE` refuses (D3).
TAG_FIELD = fx.ADOPTION_NEWER_TAG

# --- A framework of the test's own for D4's source-path ties (D4 "The base") ----------------------------------------
#: Both before `fx.SIDE_TAG`, which `make_framework` tags on top of the last release.
TIES_OLDER_TAG = "v2000.01.01"
TIES_TARGET_TAG = "v2000.01.02"
TIES_FRAMEWORK_NAME = "ties-framework"
TIES_PROJECT_NAME = "ties-project"
TIES_TOOL = b"TOOL = 'at two paths of the older release, neither the target row's source'\n"
TIES_HOOK = b"#!/bin/sh\necho 'at the target row's source and at one more path'\n"
#: The two paths of the older release that hold `TIES_TOOL`, joined from this repository's real directories as the
#: fixtures' own paths are (`test/test_layout.py`); the first in sorted order is the base's source.
TIES_TOOL_SOURCES: Tuple[str, ...] = (
    f"{fx.SCRIPTS_SOURCE_PREFIX}zeta/tool.py",
    f"{fx.SCRIPTS_SOURCE_PREFIX}alpha/tool.py",
)
TIES_TOOL_FIRST = f"{fx.SCRIPTS_SOURCE_PREFIX}alpha/tool.py"
#: One more path of the older release that holds `TIES_HOOK`, sorting before the shared hook's source.
TIES_HOOK_COPY = f"{fx.HOOKS_PREFIX}shared-copy"


def ties_older_files() -> Dict[str, bytes]:
    """The older release of the ties framework, which ships no `layout.json`: the target's files with `TIES_TOOL` at
    both `TIES_TOOL_SOURCES` and other content at `tool.py`'s source, and `TIES_HOOK` at the shared hook's source and at
    `TIES_HOOK_COPY`."""
    files = dict(fx.ADOPTION_TARGET_RELEASE.files)
    del files[fx.LAYOUT_PATH]
    files.update(dict.fromkeys(TIES_TOOL_SOURCES, TIES_TOOL))
    files.update({fx.TOOL_SOURCE: fx.TOOL_OLDER, fx.ADOPTION_SHARED_HOOK_SOURCE: TIES_HOOK, TIES_HOOK_COPY: TIES_HOOK})
    return files


TIES_RELEASES: Tuple[Any, ...] = (
    fx.Release(tag=TIES_OLDER_TAG, files=MappingProxyType(ties_older_files()), executable=fx.EXECUTABLE_SOURCES),
    fx.Release(tag=TIES_TARGET_TAG, files=fx.ADOPTION_TARGET_RELEASE.files, executable=fx.EXECUTABLE_SOURCES),
)


# --- Running the engine ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Outcome:
    """One run of the engine: its exit status, its standard output, and its reasons (the log records in process,
    standard error for the entry script)."""

    status: int
    output: str
    log: str

    def lines(self) -> List[str]:
        return self.output.splitlines()

    def text(self) -> str:
        """Standard output and the reasons together, for a check that a run names something."""
        return f"{self.output}{LINE_FEED}{self.log}"

    def described(self) -> str:
        return f"exit {self.status}\n--- stdout\n{self.output}\n--- reasons\n{self.log}"


def exit_status(*, code: object) -> int:
    """The status a `SystemExit` code stands for (argparse raises one for a usage error)."""
    if code is None:
        return EXIT_SUCCESS
    return code if isinstance(code, int) else EXIT_ERROR


class Engine:
    """The engine loaded from this checkout: `cli` in process, and the entry script beside the package."""

    def __init__(self, *, installer: Any, cli: ModuleType) -> None:
        self.installer = installer
        self.cli = cli

    def module(self, *, name: str, names: Sequence[str] = ()) -> ModuleType:
        return self.installer.module(name=name, names=names)

    def sibling(self, *, name: str, names: Sequence[str] = ()) -> ModuleType:
        return self.installer.sibling(name=name, names=names)

    def run(self, *, root: Path, arguments: Sequence[str], child: bool = False) -> Outcome:
        """One verb from the project root `root`: through `cli.main` in process, or the entry script as a child."""
        if child:
            return self.run_child(root=root, arguments=arguments)
        return self.run_in_process(root=root, arguments=arguments)

    def run_in_process(self, *, root: Path, arguments: Sequence[str]) -> Outcome:
        """`cli.main(argv=arguments)` with `root` as the current directory, its standard streams and its log captured;
        a returned status that is not an `int` fails on an assertion."""
        output = io.StringIO()
        errors = io.StringIO()
        handler = logging.StreamHandler(stream=errors)
        handler.setFormatter(fmt=logging.Formatter(fmt=LOG_FORMAT))
        logger = logging.getLogger()
        level = logger.level
        with pytest.MonkeyPatch.context() as patch:
            patch.chdir(path=root)
            patch.setattr(target=sys, name=ATTRIBUTE_STDOUT, value=output)
            patch.setattr(target=sys, name=ATTRIBUTE_STDERR, value=errors)
            logger.addHandler(hdlr=handler)
            logger.setLevel(level=logging.DEBUG)
            try:
                status: object = self.cli.main(argv=list(arguments))
            except SystemExit as stopped:
                status = exit_status(code=stopped.code)
            finally:
                logger.removeHandler(hdlr=handler)
                logger.setLevel(level=level)
        assert isinstance(status, int) and not isinstance(status, bool), f"cli.main returned {status!r}, not a status"
        return Outcome(status=status, output=output.getvalue(), log=errors.getvalue())

    def run_child(self, *, root: Path, arguments: Sequence[str]) -> Outcome:
        """`python framework_install.py <arguments>` from `root`, bounded, through `fx.run_bounded`."""
        assert ENTRY_SCRIPT.is_file(), MISSING_ENTRY_SCRIPT
        completed = fx.run_bounded(argv=[sys.executable, str(ENTRY_SCRIPT), *arguments], cwd=root)
        return Outcome(status=completed.returncode, output=completed.stdout, log=completed.stderr)


def load_adoption_engine(*, patch: pytest.MonkeyPatch) -> Engine:
    """The engine of this checkout through `load_installer`: `cli` with `main` and `ENGINE_MODULES`, then the module
    `adoption` with D1's, D4's and D7's names, asserted as task 3.3 builds them (design § Components): `AdoptCommand`
    a `commands.NewLockCommand` of the verb `adopt`, `ADOPT_TREE_TEXTS` a `commands.TreeTexts`, the two texts the
    design gives, and the module among `cli.ENGINE_MODULES`."""
    installer = fx.load_installer(monkeypatch=patch)
    cli = installer.module(name=CLI_MODULE, names=(NAME_MAIN, NAME_ENGINE_MODULES))
    adoption = installer.module(name=ADOPTION_MODULE, names=ADOPTION_NAMES)
    commands = installer.module(name=COMMANDS_MODULE, names=(NAME_NEW_LOCK_COMMAND, NAME_TREE_TEXTS))
    assert adoption in cli.ENGINE_MODULES, "cli.ENGINE_MODULES does not hold framework_installer.adoption (D1)"
    command = adoption.AdoptCommand
    assert inspect.isclass(object=command) and issubclass(command, commands.NewLockCommand), (
        f"adoption.AdoptCommand is {command!r}, not a commands.NewLockCommand (D1)"
    )
    verb = getattr(command, ATTRIBUTE_VERB, None)
    assert verb == VERB_ADOPT, f"adoption.AdoptCommand.verb is {verb!r}, not {VERB_ADOPT!r} (D1)"
    assert isinstance(adoption.ADOPT_TREE_TEXTS, commands.TreeTexts), "ADOPT_TREE_TEXTS is no commands.TreeTexts (D1)"
    assert adoption.ADOPT_REASON == ADOPT_REASON_TEXT, f"ADOPT_REASON is {adoption.ADOPT_REASON!r} (D4)"
    assert adoption.MODE_RECORDED_LINE == MODE_RECORDED_TEXT, f"MODE_RECORDED_LINE is {adoption.MODE_RECORDED_LINE!r}"
    assert callable(cli.main), "framework_installer.cli.main is not callable"
    return Engine(installer=installer, cli=cli)


def recorded_settings_lines(*, engine: Engine) -> List[str]:
    """The two settings lines of an adoption that records both values, in D7's write order: the source, then the
    mode."""
    check = engine.sibling(name=CHECK_MODULE, names=(NAME_SOURCE_RECORDED_LINE,))
    return [check.SOURCE_RECORDED_LINE, MODE_RECORDED_TEXT]


def adopt_arguments(*, tag: str, source: Optional[str], extra: Sequence[str] = ()) -> List[str]:
    """`adopt --release <tag>`, then `--source <source>` unless `source` is None, then `extra`."""
    arguments = [VERB_ADOPT, OPTION_RELEASE, tag]
    if source is not None:
        arguments.extend((OPTION_SOURCE, source))
    arguments.extend(extra)
    return arguments


# --- The projects ---------------------------------------------------------------------------------------------------


def adoption_project(
    *,
    tmp_path: Path,
    name: str,
    trees: Sequence[str],
    marker_commit: Optional[str] = None,
    files: Optional[Mapping[str, bytes]] = None,
    branch: Optional[str] = DATED_BRANCH,
) -> Any:
    """`fx.make_adoption_project`'s install without a lock, then `files` written and committed, then the new branch
    `branch` checked out in place (None: the project stays on `main`)."""
    project = fx.make_adoption_project(tmp_path=tmp_path, trees=trees, marker_commit=marker_commit, name=name)
    if files:
        for relative, data in files.items():
            fx.write_bytes(path=project.root / relative, data=data)
        project.commit_all(message=EXTRA_FILES_COMMIT)
    if branch is not None:
        project.git(args=(*CHECKOUT_NEW_BRANCH, branch))
    return project


def ties_project(*, tmp_path: Path) -> Any:
    """A Claude-only project of the ties framework that holds `tool.py` at `TIES_TOOL` and the shared hook at
    `TIES_HOOK`, committed, on `DATED_BRANCH`."""
    project = fx.make_project(tmp_path=tmp_path, trees=CLAUDE_ONLY, name=TIES_PROJECT_NAME)
    fx.write_bytes(path=project.root / fx.TOOL_TARGET, data=TIES_TOOL)
    fx.write_bytes(path=project.root / fx.ADOPTION_SHARED_HOOK_TARGET, data=TIES_HOOK)
    project.commit_all(message=EXTRA_FILES_COMMIT)
    project.git(args=(*CHECKOUT_NEW_BRANCH, DATED_BRANCH))
    return project


def add_worktree(*, project: Any, tmp_path: Path, name: str, branch: Optional[str]) -> Path:
    """A linked worktree of `project` at `tmp_path / name`, on the new branch `branch`, or on a detached HEAD for
    None."""
    path = tmp_path / name
    head = [DETACH_FLAG] if branch is None else [NEW_BRANCH_FLAG, branch]
    project.git(args=[*WORKTREE_ADD, *head, path.as_posix()])
    return path


def settings_bytes(*, members: Mapping[str, str]) -> bytes:
    """A `config/framework.json` whose `update` object holds `members`."""
    document = {SETTINGS_UPDATE_MEMBER: dict(members)}
    return (json.dumps(obj=document, indent=JSON_INDENT) + LINE_FEED).encode(encoding=TEXT_ENCODING)


# --- One adoption ---------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class AdoptRun:
    """One `adopt` run: its outcome, the `snapshot` of its root before and after, and the project's refs and `HEAD`
    before and after."""

    outcome: Outcome
    before: Mapping[str, Optional[bytes]]
    after: Mapping[str, Optional[bytes]]
    state_before: str
    state_after: str


def repository_state(*, project: Any, root: Path) -> str:
    """Every ref of the project with its object, its `HEAD` commit and the ref `HEAD` names, read from `root`."""
    return "".join(project.git(args=arguments, cwd=root) for arguments in (EVERY_REF, REV_PARSE_HEAD, HEAD_REF_NAME))


def run_adopt(
    *, engine: Engine, project: Any, tag: str, source: Optional[str], child: bool = False, root: Optional[Path] = None
) -> AdoptRun:
    """`adopt --release <tag> --source <source>` from `root`, the project's root by default."""
    where = project.root if root is None else root
    before = fx.snapshot(root=where)
    state_before = repository_state(project=project, root=where)
    outcome = engine.run(root=where, arguments=adopt_arguments(tag=tag, source=source), child=child)
    return AdoptRun(
        outcome=outcome,
        before=before,
        after=fx.snapshot(root=where),
        state_before=state_before,
        state_after=repository_state(project=project, root=where),
    )


def framework_secrets(*, framework: Any) -> List[str]:
    """What no output line or reason may hold (D9): each form of the framework source and every commit it names."""
    untagged = getattr(framework, "untagged_commit", "")
    commits = [*framework.commits.values(), *([untagged] if untagged else [])]
    return [framework.url, str(framework.bare), framework.bare.as_posix(), *commits]


# --- D4's table as literal expectations -----------------------------------------------------------------------------


class Expect(NamedTuple):
    """What `adopt` records and prints for one target path (D4's table, D9): the printed `word`, which is the recorded
    class or `absent`; the `source` its `files` record holds; the `content` whose digest its checksum line holds; its
    `base`, a release tag or a marker path ("" for none); and whether it is left to the update run's merge."""

    word: str
    source: str = ""
    content: bytes = b""
    base: str = ""
    left_to_merge: bool = False


ABSENT = Expect(word=WORD_ABSENT)
#: What the target installs at each install path, for every part.
TARGET_CONTENT: Mapping[str, bytes] = MappingProxyType(
    fx.adoption_installed_files(parts=(fx.TREE_SHARED, fx.GROUP_GITHUB, fx.TREE_CLAUDE, fx.TREE_KIRO))
)


def at_target(*, word: str, path: str, left_to_merge: bool = False) -> Expect:
    """A path recorded at the target's source and the target's digest, with the class `word`."""
    return Expect(
        word=word,
        source=fx.ADOPTION_INSTALL_SOURCES[path],
        content=TARGET_CONTENT[path],
        left_to_merge=left_to_merge,
    )


def shared_expectations(*, marker: Optional[str]) -> Dict[str, Expect]:
    """D4's table for the shared paths of an adoption project, whose markers name the untagged commit when `marker`,
    the first present one in `MARKER_PATHS` order, is given: the moved `tool.py` based on the older tag at its moved
    source, the pre-commit hook equal to the target's `managed`, the shared hook based on the newer of the two tags
    that hold it, the untagged hook `project` or based on the marker, and the edited hook, the side-branch tag's hook
    and the later release's hook `project`."""
    untagged = (
        at_target(word=WORD_PROJECT, path=fx.ADOPTION_UNTAGGED_HOOK_TARGET)
        if marker is None
        else Expect(
            word=WORD_MERGED,
            source=fx.ADOPTION_UNTAGGED_HOOK_SOURCE,
            content=fx.ADOPTION_UNTAGGED_HOOK_AT_UNTAGGED,
            base=marker,
        )
    )
    return {
        fx.TOOL_TARGET: Expect(
            word=WORD_MERGED, source=fx.MOVED_TOOL_SOURCE, content=fx.ADOPTION_TOOL_OLDER, base=fx.ADOPTION_OLDER_TAG
        ),
        fx.PRE_COMMIT_TARGET: at_target(word=WORD_MANAGED, path=fx.PRE_COMMIT_TARGET),
        fx.ADOPTION_SHARED_HOOK_TARGET: Expect(
            word=WORD_MERGED,
            source=fx.ADOPTION_SHARED_HOOK_SOURCE,
            content=fx.ADOPTION_SHARED_HOOK_BEFORE,
            base=fx.ADOPTION_NEWER_TAG,
        ),
        fx.ADOPTION_UNTAGGED_HOOK_TARGET: untagged,
        fx.ADOPTION_EDITED_HOOK_TARGET: at_target(word=WORD_PROJECT, path=fx.ADOPTION_EDITED_HOOK_TARGET),
        fx.ADOPTION_SIDE_HOOK_TARGET: at_target(word=WORD_PROJECT, path=fx.ADOPTION_SIDE_HOOK_TARGET),
        fx.ADOPTION_LATER_HOOK_TARGET: at_target(word=WORD_PROJECT, path=fx.ADOPTION_LATER_HOOK_TARGET),
    }


#: The Claude paths of an adoption project: three absent, and the seeded rule, which differs from the target's and
#: equals both older releases', `seeded` at the target's digest.
CLAUDE_EXPECTATIONS: Mapping[str, Expect] = MappingProxyType(
    {
        fx.HOOKS_TARGET: ABSENT,
        fx.UTIL_TARGET: ABSENT,
        fx.ADDED_RULE_TARGET: ABSENT,
        fx.HOUSE_RULES_TARGET: at_target(word=WORD_SEEDED, path=fx.HOUSE_RULES_TARGET),
    }
)
#: The Kiro paths: one absent; the tolerant agent, which differs from the target's and equals both older releases',
#: `tolerant` and left to the merge; and the guide, at both older releases' content under the Kiro rewrite, based on the
#: newer of them.
KIRO_EXPECTATIONS: Mapping[str, Expect] = MappingProxyType(
    {
        fx.ADDED_AGENT_TARGET: ABSENT,
        fx.AGENT_TARGET: at_target(word=WORD_TOLERANT, path=fx.AGENT_TARGET, left_to_merge=True),
        fx.GUIDE_TARGET: Expect(
            word=WORD_MERGED, source=fx.GUIDE_SOURCE, content=fx.GUIDE_OLDER_KIRO, base=fx.ADOPTION_NEWER_TAG
        ),
    }
)
TREE_EXPECTATIONS: Mapping[str, Mapping[str, Expect]] = MappingProxyType(
    {fx.TREE_CLAUDE: CLAUDE_EXPECTATIONS, fx.TREE_KIRO: KIRO_EXPECTATIONS}
)
#: The `github` group's file, equal to the target's, when the project holds it (D8).
GITHUB_EXPECTATIONS: Mapping[str, Expect] = MappingProxyType(
    {fx.GITHUB_TOOL_TARGET: at_target(word=WORD_MANAGED, path=fx.GITHUB_TOOL_TARGET)}
)
NO_OVERRIDES: Mapping[str, Expect] = MappingProxyType({})


def expectations_for(
    *,
    trees: Sequence[str],
    groups: Sequence[str] = NO_GROUP,
    marker: Optional[str] = None,
    overrides: Mapping[str, Expect] = NO_OVERRIDES,
) -> Dict[str, Expect]:
    """D4's table for every target path of an adoption project with `trees` and `groups`, its markers naming the
    untagged commit when `marker` is given, with `overrides` for the paths a test rewrote."""
    found = shared_expectations(marker=marker)
    for tree in trees:
        found.update(TREE_EXPECTATIONS[tree])
    if fx.GROUP_GITHUB in groups:
        found.update(GITHUB_EXPECTATIONS)
    target_paths = sorted(fx.adoption_installed_files(parts=(fx.TREE_SHARED, *trees, *groups)))
    assert sorted(found) == target_paths, f"the table of {list(trees)} {list(groups)} is not {target_paths}"
    unknown = sorted(set(overrides) - set(found))
    assert unknown == [], f"the overrides {unknown} are no target path of {list(trees)}"
    found.update(overrides)
    return found


#: The paths of the edge project, a dual adoption project with these files rewritten, and D4's table for them: the
#: merged-class `tool.py`, the seeded and the tolerant file each equal to the target's, and `lib/util.py`, equal to the
#: target's and to both older releases', which takes the target's class and no base.
EDGE_FILES: Mapping[str, bytes] = MappingProxyType(
    {
        fx.TOOL_TARGET: fx.TOOL_NEWER,
        fx.UTIL_TARGET: fx.UTIL,
        fx.ADDED_RULE_TARGET: fx.ADDED_RULE,
        fx.ADDED_AGENT_TARGET: fx.ADDED_AGENT,
    }
)
EDGE_OVERRIDES: Mapping[str, Expect] = MappingProxyType(
    {
        fx.TOOL_TARGET: at_target(word=WORD_MERGED, path=fx.TOOL_TARGET),
        fx.UTIL_TARGET: at_target(word=WORD_MANAGED, path=fx.UTIL_TARGET),
        fx.ADDED_RULE_TARGET: at_target(word=WORD_SEEDED, path=fx.ADDED_RULE_TARGET),
        fx.ADDED_AGENT_TARGET: at_target(word=WORD_TOLERANT, path=fx.ADDED_AGENT_TARGET),
    }
)


def ties_expectations() -> Dict[str, Expect]:
    """D4's table for the ties project: `tool.py` based on the older tag at the first of its two paths in sorted
    order, the shared hook based on it at the target row's source though another path sorts first, every other
    Claude-only target path absent."""
    found = dict.fromkeys(expectations_for(trees=CLAUDE_ONLY), ABSENT)
    found[fx.TOOL_TARGET] = Expect(word=WORD_MERGED, source=TIES_TOOL_FIRST, content=TIES_TOOL, base=TIES_OLDER_TAG)
    found[fx.ADOPTION_SHARED_HOOK_TARGET] = Expect(
        word=WORD_MERGED, source=fx.ADOPTION_SHARED_HOOK_SOURCE, content=TIES_HOOK, base=TIES_OLDER_TAG
    )
    return found


# --- What an adoption must give -------------------------------------------------------------------------------------


def sha256_hex(*, data: bytes) -> str:
    """The SHA-256 of `data` as lower-case hexadecimal digits (every fixture file is LF only)."""
    hasher = hashlib.sha256()
    hasher.update(data)
    return hasher.hexdigest()


def class_line(*, path: str, expect: Expect) -> str:
    """D9's line of one target path: the word, a TAB and the path, then a TAB and the base, then a TAB and
    `left to merge`, each when it applies."""
    parts = [expect.word, path]
    if expect.base:
        parts.append(expect.base)
    if expect.left_to_merge:
        parts.append(LEFT_TO_MERGE)
    return LINE_SEPARATOR.join(parts)


def class_lines(*, expectations: Mapping[str, Expect]) -> List[str]:
    """D9's class lines, one per target path, sorted by path."""
    return [class_line(path=path, expect=expectations[path]) for path in sorted(expectations)]


def recorded(*, expectations: Mapping[str, Expect]) -> Dict[str, Expect]:
    """The paths the lock records: every target path but the absent ones (D4 "Not recorded")."""
    return {path: expect for path, expect in expectations.items() if expect.word != WORD_ABSENT}


def base_record(*, base: str) -> Dict[str, str]:
    """D2's object of a base: `{"marker": <path>}` for a marker path, `{"release": <tag>}` for a release tag."""
    member = FIELD_BASE_MARKER if base in MARKER_PATHS else FIELD_BASE_RELEASE
    return {member: base}


def expected_document(*, expectations: Mapping[str, Expect], tag: str, groups: Sequence[str]) -> Dict[str, Any]:
    """The lock JSON `adopt` writes for `expectations` (D2, D4): the five members, `classes` of every recorded path,
    `reasons` of each `project` path and `bases` of each based path, each of the three only when not empty, and no
    hold, overlay or framework entry."""
    paths = recorded(expectations=expectations)
    document: Dict[str, Any] = {
        FIELD_FORMAT: LOCK_FORMAT,
        FIELD_RELEASE_TAG: tag,
        FIELD_GROUPS: sorted(groups),
        FIELD_FILES: {path: expect.source for path, expect in paths.items()},
        FIELD_LEFT_TO_MERGE: sorted(path for path, expect in paths.items() if expect.left_to_merge),
    }
    members: Dict[str, Dict[str, Any]] = {
        FIELD_CLASSES: {path: expect.word for path, expect in paths.items()},
        FIELD_REASONS: {path: ADOPT_REASON_TEXT for path, expect in paths.items() if expect.word == WORD_PROJECT},
        FIELD_BASES: {path: base_record(base=expect.base) for path, expect in paths.items() if expect.base},
    }
    document.update({name: value for name, value in members.items() if value})
    return document


def expected_checksums(*, expectations: Mapping[str, Expect]) -> bytes:
    """The checksum file `adopt` writes: one `<sha256>␠␠<path>` LF line per recorded path, sorted by path."""
    paths = recorded(expectations=expectations)
    text = "".join(
        CHECKSUM_LINE.format(digest=sha256_hex(data=paths[path].content), path=path) for path in sorted(paths)
    )
    return text.encode(encoding=TEXT_ENCODING)


def changed_paths(*, before: Mapping[str, Optional[bytes]], after: Mapping[str, Optional[bytes]]) -> List[str]:
    """Every path a snapshot gained, lost or changed between `before` and `after`, directories included."""
    missing = object()
    return sorted(path for path in {*before, *after} if before.get(path, missing) != after.get(path, missing))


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


def output_failures(
    *, outcome: Outcome, settings_lines: Sequence[str], expectations: Mapping[str, Expect]
) -> List[str]:
    """Each way `outcome`'s standard output departs from D9: the settings lines first, then the class lines, then
    nothing but overlay lines."""
    lines = outcome.lines()
    failures: List[str] = []
    head = lines[: len(settings_lines)]
    if head != list(settings_lines):
        failures.append(f"the output opens with {head}, not the settings lines {list(settings_lines)}")
    rest = lines[len(settings_lines) :]
    expected = class_lines(expectations=expectations)
    printed = rest[: len(expected)]
    if printed != expected:
        wrong = sorted(set(printed) ^ set(expected))
        failures.append(f"the class lines are {printed}, not {expected}; differing: {wrong}")
    tail = [line for line in rest[len(expected) :] if not line.startswith(OVERLAY_PREFIX)]
    if tail:
        failures.append(f"after the class lines the output holds {tail}, which are no overlay lines")
    return failures


def written_failures(*, run: AdoptRun, writes: Sequence[str]) -> List[str]:
    """Each way the paths `run` changed depart from `writes` (and the `config` directory when it was not there)."""
    changed = changed_paths(before=run.before, after=run.after)
    expected = sorted({*writes, *([CONFIG_DIR] if CONFIG_DIR not in run.before else [])})
    if changed != expected:
        return [f"adopt changed {changed}, not {expected} (AC-1)"]
    return []


def lock_failures(
    *, after: Mapping[str, Optional[bytes]], expectations: Mapping[str, Expect], tag: str, groups: Sequence[str]
) -> List[str]:
    """Each way the lock files in `after` depart from D4's table for `expectations`, member by member."""
    failures: List[str] = []
    checksums = expected_checksums(expectations=expectations)
    if after.get(CHECKSUM_PATH) != checksums:
        failures.append(f"{CHECKSUM_PATH} holds {after.get(CHECKSUM_PATH)!r}, not {checksums!r}")
    document, problem = lock_document(data=after.get(LOCK_PATH))
    if document is None:
        return [*failures, problem]
    expected = expected_document(expectations=expectations, tag=tag, groups=groups)
    failures.extend(
        f"{LOCK_PATH} {name} is {document.get(name)!r}, not {expected.get(name)!r}"
        for name in sorted({*document, *expected})
        if document.get(name) != expected.get(name)
    )
    return failures


def leak_failures(*, outcome: Outcome, secrets: Sequence[str]) -> List[str]:
    """Each of `secrets` that `outcome`'s output or reasons hold (D9, § Security Considerations "Credentials")."""
    printed = outcome.text()
    return [f"the output or the reasons hold {secret!r}" for secret in secrets if secret and secret in printed]


def adopt_failures(
    *,
    run: AdoptRun,
    expectations: Mapping[str, Expect],
    tag: str,
    groups: Sequence[str],
    settings_lines: Sequence[str],
    writes: Sequence[str],
    secrets: Sequence[str],
) -> List[str]:
    """Each way one adoption departs from AC-1 to AC-4 and D9: its exit, its lines, the paths it changed, its lock,
    the refs it left and what its output holds."""
    failures = [] if run.outcome.status == EXIT_SUCCESS else [f"exit {run.outcome.status}, not {EXIT_SUCCESS}"]
    failures.extend(output_failures(outcome=run.outcome, settings_lines=settings_lines, expectations=expectations))
    failures.extend(written_failures(run=run, writes=writes))
    failures.extend(lock_failures(after=run.after, expectations=expectations, tag=tag, groups=groups))
    if run.state_before != run.state_after:
        failures.append(f"adopt moved a ref or committed: {run.state_before!r} became {run.state_after!r}")
    failures.extend(leak_failures(outcome=run.outcome, secrets=secrets))
    return [*failures, run.outcome.described()] if failures else []


#: What an adoption that records both settings writes, and what one that records neither writes.
WRITES_WITH_SETTINGS: Tuple[str, ...] = (CHECKSUM_PATH, LOCK_PATH, SETTINGS_PATH)
LOCK_WRITES: Tuple[str, ...] = (CHECKSUM_PATH, LOCK_PATH)


# --- The premises the fixtures give the oracles ---------------------------------------------------------------------


def holders(*, releases: Sequence[Any], content: bytes) -> List[Tuple[str, str]]:
    """Each release tag and release path of `releases` that holds `content`, in order."""
    return [
        (release.tag, path) for release in releases for path in sorted(release.files) if release.files[path] == content
    ]


def premise_failures(*, premises: Mapping[bytes, Sequence[Tuple[str, str]]], releases: Sequence[Any]) -> List[str]:
    """Each content of `premises` that `releases` hold elsewhere than at the tags and paths it names."""
    return [
        f"{content!r} is held at {holders(releases=releases, content=content)}, not {list(expected)}"
        for content, expected in premises.items()
        if holders(releases=releases, content=content) != list(expected)
    ]


OLDER_TWO: Tuple[str, str] = (fx.ADOPTION_OLDER_TAG, fx.ADOPTION_NEWER_TAG)
EVERY_ADOPTION_TAG: Tuple[str, ...] = tuple(release.tag for release in fx.ADOPTION_RELEASES)


def at_tags(*, tags: Sequence[str], path: str) -> Tuple[Tuple[str, str], ...]:
    return tuple((tag, path) for tag in tags)


#: AC-1's precedence premises: the differing seeded and tolerant files and the managed pre-commit hook and `lib/util.py`
#: each equal a candidate's content, so D4 records them by an earlier rule than the base's.
PRECEDENCE_PREMISES: Mapping[bytes, Sequence[Tuple[str, str]]] = MappingProxyType(
    {
        fx.ADOPTION_HOUSE_RULES_BEFORE: at_tags(tags=OLDER_TWO, path=fx.HOUSE_RULES_SOURCE),
        fx.ADOPTION_AGENT_BEFORE: at_tags(tags=OLDER_TWO, path=fx.AGENT_SOURCE),
        fx.PRE_COMMIT: at_tags(tags=EVERY_ADOPTION_TAG, path=fx.PRE_COMMIT_SOURCE),
        fx.UTIL: at_tags(tags=EVERY_ADOPTION_TAG, path=fx.UTIL_SOURCE),
    }
)
#: AC-2's premises: the moved `tool.py` is the older release's alone; the side-branch tag's hook is no release's; the
#: later release's hook is its alone; the shared hook and the guide's source are both older releases' at one path.
BASE_PREMISES: Mapping[bytes, Sequence[Tuple[str, str]]] = MappingProxyType(
    {
        fx.ADOPTION_TOOL_OLDER: ((fx.ADOPTION_OLDER_TAG, fx.MOVED_TOOL_SOURCE),),
        fx.ADOPTION_SIDE_HOOK_AT_SIDE: (),
        fx.ADOPTION_UNTAGGED_HOOK_AT_UNTAGGED: (),
        fx.ADOPTION_LATER_HOOK_AT_LATER: ((fx.ADOPTION_LATER_TAG, fx.ADOPTION_LATER_HOOK_SOURCE),),
        fx.ADOPTION_SHARED_HOOK_BEFORE: at_tags(tags=OLDER_TWO, path=fx.ADOPTION_SHARED_HOOK_SOURCE),
        fx.GUIDE_OLDER: at_tags(tags=OLDER_TWO, path=fx.GUIDE_SOURCE),
    }
)
#: D4 "The base"'s source-path ties in the ties framework: `TIES_TOOL` at two paths, neither `tool.py`'s source, and
#: `TIES_HOOK` at the shared hook's source and one more path that sorts first.
TIES_PREMISES: Mapping[bytes, Sequence[Tuple[str, str]]] = MappingProxyType(
    {
        TIES_TOOL: tuple((TIES_OLDER_TAG, path) for path in sorted(TIES_TOOL_SOURCES)),
        TIES_HOOK: tuple((TIES_OLDER_TAG, path) for path in sorted((fx.ADOPTION_SHARED_HOOK_SOURCE, TIES_HOOK_COPY))),
    }
)


# --- AC-1: each class, and no file changed --------------------------------------------------------------------------


def test_adopt_records_each_class_and_changes_no_file(tmp_path: Path) -> None:
    """Issue #169 AC-1, D4, D9: in process, `adopt` of the target in the dual fixture project and in the edge project
    exits 0; each prints the settings lines, then D4's class line of every target path; each changes no file but the
    two lock files and `config/framework.json`, moves no ref, and writes the lock of D4's table: `absent` paths not
    recorded, the differing seeded file `seeded` and the differing tolerant file `tolerant` and left to the merge, each
    at the target's digest though a candidate holds it, a file equal to the target at the target's class, one equal
    only to an older release `merged` with that base and its own digest, and every other file `project` with
    `ADOPT_REASON` at the target's digest."""
    precedence = premise_failures(premises=PRECEDENCE_PREMISES, releases=fx.ADOPTION_RELEASES)
    assert precedence == [], f"the fixtures do not give AC-1's precedence premises: {precedence}"
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    plain = adoption_project(tmp_path=tmp_path, name="plain", trees=DUAL)
    edges = adoption_project(tmp_path=tmp_path, name="edges", trees=DUAL, files=EDGE_FILES)
    cases = (
        (plain, expectations_for(trees=DUAL)),
        (edges, expectations_for(trees=DUAL, overrides=EDGE_OVERRIDES)),
    )
    failures: Dict[str, List[str]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        lines = recorded_settings_lines(engine=engine)
        for project, expectations in cases:
            run = run_adopt(engine=engine, project=project, tag=fx.ADOPTION_TARGET_TAG, source=framework.url)
            problems = adopt_failures(
                run=run,
                expectations=expectations,
                tag=fx.ADOPTION_TARGET_TAG,
                groups=NO_GROUP,
                settings_lines=lines,
                writes=WRITES_WITH_SETTINGS,
                secrets=framework_secrets(framework=framework),
            )
            if problems:
                failures[project.root.name] = problems
    assert failures == {}, "adopt (AC-1, D4):\n" + json.dumps(obj=failures, indent=JSON_INDENT)


# --- AC-2: the base by content, a marker's commit, the newest tag ---------------------------------------------------


def test_adopt_chooses_a_base_by_content(tmp_path: Path) -> None:
    """Issue #169 AC-2, D3, D4 "The base": in a Claude-only project without a marker, the moved `tool.py` prints and
    records the older tag as its base at its moved source path, and the files equal only to the side-branch tag, to
    the release after the target or to the untagged commit are `project`, none of them a candidate; on the ties
    framework, `tool.py`, held at two paths of the older release, records the first in sorted order, and the shared
    hook, held at the target row's source and at a path that sorts first, records the target row's source."""
    premises = premise_failures(premises=BASE_PREMISES, releases=fx.ADOPTION_RELEASES)
    premises.extend(premise_failures(premises=TIES_PREMISES, releases=TIES_RELEASES))
    assert premises == [], f"the fixtures do not give AC-2's premises: {premises}"
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    ties = fx.make_framework(tmp_path=tmp_path, releases=TIES_RELEASES, name=TIES_FRAMEWORK_NAME)
    plain = adoption_project(tmp_path=tmp_path, name="no-marker", trees=CLAUDE_ONLY)
    tied = ties_project(tmp_path=tmp_path)
    plain_expected = expectations_for(trees=CLAUDE_ONLY)
    ties_expected = ties_expectations()
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        lines = recorded_settings_lines(engine=engine)
        plain_run = run_adopt(engine=engine, project=plain, tag=fx.ADOPTION_TARGET_TAG, source=framework.url)
        ties_run = run_adopt(engine=engine, project=tied, tag=TIES_TARGET_TAG, source=ties.url)
    failures = {
        "by content": adopt_failures(
            run=plain_run,
            expectations=plain_expected,
            tag=fx.ADOPTION_TARGET_TAG,
            groups=NO_GROUP,
            settings_lines=lines,
            writes=WRITES_WITH_SETTINGS,
            secrets=framework_secrets(framework=framework),
        ),
        "the source-path ties": adopt_failures(
            run=ties_run,
            expectations=ties_expected,
            tag=TIES_TARGET_TAG,
            groups=NO_GROUP,
            settings_lines=lines,
            writes=WRITES_WITH_SETTINGS,
            secrets=framework_secrets(framework=ties),
        ),
    }
    moved = class_line(path=fx.TOOL_TARGET, expect=plain_expected[fx.TOOL_TARGET])
    assert moved in plain_run.outcome.lines(), f"adopt does not print {moved!r}: {plain_run.outcome.described()}"
    assert {name: problems for name, problems in failures.items() if problems} == {}, "adopt (AC-2):\n" + json.dumps(
        obj=failures, indent=JSON_INDENT
    )


def test_adopt_takes_the_marker_commit_as_candidate(tmp_path: Path) -> None:
    """Issue #169 AC-2, D3 "The markers", D4 "The base": in a dual project whose two markers name the untagged commit,
    the hook equal only to that commit's prints and records the Claude marker, the first in `MARKER_PATHS` order, as
    its base; with the Claude marker naming the older release's commit instead, the Kiro marker. Neither lock holds a
    commit, no output names one, and the markers are left as they are."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    both = adoption_project(tmp_path=tmp_path, name="both-markers", trees=DUAL, marker_commit=framework.untagged_commit)
    kiro = adoption_project(
        tmp_path=tmp_path,
        name="kiro-marker-matches",
        trees=DUAL,
        marker_commit=framework.untagged_commit,
        files={CLAUDE_MARKER: fx.adoption_marker(commit=framework.commits[fx.ADOPTION_OLDER_TAG])},
    )
    cases = ((both, CLAUDE_MARKER), (kiro, KIRO_MARKER))
    failures: Dict[str, List[str]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        lines = recorded_settings_lines(engine=engine)
        for project, marker in cases:
            run = run_adopt(engine=engine, project=project, tag=fx.ADOPTION_TARGET_TAG, source=framework.url)
            expectations = expectations_for(trees=DUAL, marker=marker)
            problems = adopt_failures(
                run=run,
                expectations=expectations,
                tag=fx.ADOPTION_TARGET_TAG,
                groups=NO_GROUP,
                settings_lines=lines,
                writes=WRITES_WITH_SETTINGS,
                secrets=framework_secrets(framework=framework),
            )
            based = class_line(
                path=fx.ADOPTION_UNTAGGED_HOOK_TARGET, expect=expectations[fx.ADOPTION_UNTAGGED_HOOK_TARGET]
            )
            if based not in run.outcome.lines():
                problems.append(f"adopt does not print {based!r}")
            if problems:
                failures[project.root.name] = problems
    assert failures == {}, "adopt (AC-2, D3):\n" + json.dumps(obj=failures, indent=JSON_INDENT)


def test_adopt_prefers_the_newest_tag(tmp_path: Path) -> None:
    """Issue #169 AC-2, D4 "The base": the shared hook, equal to both older releases' at one source path, prints and
    records the newer of the two tags, in a dual project without a marker and in a Claude-only project whose marker
    names the untagged commit, which holds that content too; in the dual project the Kiro guide, equal to both older
    releases' content under the Kiro rewrite, records the newer tag as well."""
    premises = premise_failures(premises=BASE_PREMISES, releases=fx.ADOPTION_RELEASES)
    assert premises == [], f"the fixtures do not give AC-2's premises: {premises}"
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    plain = adoption_project(tmp_path=tmp_path, name="dual-no-marker", trees=DUAL)
    marked = adoption_project(
        tmp_path=tmp_path, name="claude-marker", trees=CLAUDE_ONLY, marker_commit=framework.untagged_commit
    )
    cases = (
        (plain, expectations_for(trees=DUAL), (fx.ADOPTION_SHARED_HOOK_TARGET, fx.GUIDE_TARGET)),
        (marked, expectations_for(trees=CLAUDE_ONLY, marker=CLAUDE_MARKER), (fx.ADOPTION_SHARED_HOOK_TARGET,)),
    )
    failures: Dict[str, List[str]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        lines = recorded_settings_lines(engine=engine)
        for project, expectations, newest in cases:
            run = run_adopt(engine=engine, project=project, tag=fx.ADOPTION_TARGET_TAG, source=framework.url)
            problems = adopt_failures(
                run=run,
                expectations=expectations,
                tag=fx.ADOPTION_TARGET_TAG,
                groups=NO_GROUP,
                settings_lines=lines,
                writes=WRITES_WITH_SETTINGS,
                secrets=framework_secrets(framework=framework),
            )
            problems.extend(
                f"adopt does not print {line!r}"
                for line in (class_line(path=path, expect=expectations[path]) for path in newest)
                if line not in run.outcome.lines()
            )
            if problems:
                failures[project.root.name] = problems
    assert failures == {}, "adopt (AC-2, the newest tag):\n" + json.dumps(obj=failures, indent=JSON_INDENT)


# --- AC-2, D3 "Reading": a blob the cache lacks ---------------------------------------------------------------------
GIT_MODULE = "git"
LOCK_MODULE = "lock"
ERRORS_MODULE = "errors"
NAME_CANDIDATE = "Candidate"
NAME_CANDIDATE_INDEX = "CandidateIndex"
NAME_TREE_ENTRY = "TreeEntry"
NAME_BASE = "Base"
NAME_INSTALLER_ERROR = "InstallerError"
#: A file's entry as `ls-tree` prints it (`release.FILE_MODES`).
FILE_ENTRY_MODE = "100644"
BLOB_KIND = "blob"
#: The two candidates' revisions, commit ids no reason names (D9), and the object ids their trees list.
TAG_REVISION = "1" * 40
MARKER_REVISION = "2" * 40
HELD_OBJECT_ID = "3" * 40
LACKING_OBJECT_ID = "4" * 40
HELD_BLOB = b"a blob the cache holds\n"
#: The release path whose blob only the marker's tree lists, and which the cache lacks.
LACKING_PATH = fx.ADOPTION_SHARED_HOOK_SOURCE


class PartialCache:
    """A release cache whose revision `R` lists the entries `trees[R]` and which holds the blobs `blobs` alone:
    `read_objects` gives None for any other object id, as `git.parse_batch` reads git's `missing` answer (D3
    "Reading")."""

    def __init__(self, *, trees: Mapping[str, Sequence[Any]], blobs: Mapping[str, bytes]) -> None:
        self.trees = trees
        self.blobs = blobs

    def list_revision(self, *, revision: str) -> List[Any]:
        return list(self.trees[revision])

    def read_objects(self, *, names: Sequence[str]) -> List[Optional[bytes]]:
        return [self.blobs.get(name) for name in names]  # dict.get takes its key positionally


def test_candidate_index_names_a_blob_the_cache_lacks() -> None:
    """Issue #169 AC-2, D3 "Reading": with a tag candidate whose tree lists `tool.py`'s source, whose blob the cache
    holds, and the Claude marker's candidate whose tree lists that file and the shared hook's source, whose blob the
    cache lacks, `CandidateIndex.read` raises an `InstallerError` that is none of `adopt`'s refusals, so `adopt` exits
    with the error status, naming the shared hook's source and the marker's path, the candidate that lists it, and
    neither commit."""
    raised: Optional[Any] = None
    read: Any = None
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        adoption = engine.module(name=ADOPTION_MODULE, names=(NAME_CANDIDATE, NAME_CANDIDATE_INDEX))
        entry = engine.module(name=GIT_MODULE, names=(NAME_TREE_ENTRY,)).TreeEntry
        base = engine.module(name=LOCK_MODULE, names=(NAME_BASE,)).Base
        errors = engine.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR,))
        held = entry(mode=FILE_ENTRY_MODE, kind=BLOB_KIND, path=fx.TOOL_SOURCE, object_id=HELD_OBJECT_ID)
        lacking = entry(mode=FILE_ENTRY_MODE, kind=BLOB_KIND, path=LACKING_PATH, object_id=LACKING_OBJECT_ID)
        cache = PartialCache(
            trees={TAG_REVISION: (held,), MARKER_REVISION: (held, lacking)}, blobs={HELD_OBJECT_ID: HELD_BLOB}
        )
        candidates = (
            adoption.Candidate(base=base(release=fx.ADOPTION_NEWER_TAG), revision=TAG_REVISION),
            adoption.Candidate(base=base(marker=CLAUDE_MARKER), revision=MARKER_REVISION),
        )
        try:
            read = adoption.CandidateIndex.read(cache=cache, candidates=candidates, rewrites=())
        except errors.InstallerError as error:
            raised = error
        refusals = adoption.AdoptCommand.refusals
    assert raised is not None, (
        f'CandidateIndex.read read {LACKING_PATH!r}, whose blob the cache lacks, into {read.blobs!r} (D3 "Reading")'
    )
    message = str(raised.message)
    problems = [f"it names no {text!r}" for text in (LACKING_PATH, CLAUDE_MARKER) if text not in message]
    problems.extend(f"it names the commit {commit}" for commit in (TAG_REVISION, MARKER_REVISION) if commit in message)
    if isinstance(raised, refusals):
        problems.append("it is one of adopt's refusals, the refused status, not the error status")
    assert problems == [], f"CandidateIndex.read raised {raised!r} for a blob the cache lacks: {problems}"


# --- D1, UB-1: the refusals -----------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Refusal:
    """One refusal of D1: its name, the directory it runs from, its arguments, the root whose `snapshot` must not
    change, its exit status, whether it comes before any process (D1 steps 1 to 4), the texts its reasons must name
    and must not name, whether they name the verb, and whether the entry script runs it."""

    name: str
    root: Path
    arguments: Tuple[str, ...]
    snapshot_root: Path
    status: int = EXIT_REFUSED
    before_git: bool = False
    named: Tuple[str, ...] = ()
    unnamed: Tuple[str, ...] = ()
    names_verb: bool = False
    child: bool = False


def refused_args(
    *, tag: str = fx.ADOPTION_TARGET_TAG, source: Optional[str], extra: Sequence[str] = ()
) -> Tuple[str, ...]:
    return tuple(adopt_arguments(tag=tag, source=source, extra=extra))


def refusal_roots(*, project: Any, tmp_path: Path) -> Dict[str, Path]:
    """Linked worktrees of the refusal project, which is on `main`: a clean one on a dated branch, one on another
    release's branch, one on a detached HEAD, one with an untracked file and one with a modified file."""
    untracked = add_worktree(project=project, tmp_path=tmp_path, name="untracked", branch=SECOND_DATED_BRANCH)
    fx.write_bytes(path=untracked / UNTRACKED_NOTE, data=UNTRACKED_BYTES)
    modified = add_worktree(project=project, tmp_path=tmp_path, name="modified", branch=THIRD_DATED_BRANCH)
    fx.write_bytes(path=modified / fx.ADOPTION_EDITED_HOOK_TARGET, data=fx.ADOPTION_EDITED_HOOK_LOCAL + LOCAL_EDIT)
    return {
        "dated": add_worktree(project=project, tmp_path=tmp_path, name="dated", branch=DATED_BRANCH),
        "other-release": add_worktree(project=project, tmp_path=tmp_path, name="other", branch=OTHER_RELEASE_BRANCH),
        "detached": add_worktree(project=project, tmp_path=tmp_path, name="detached", branch=None),
        "untracked": untracked,
        "modified": modified,
    }


def refusal_cases(
    *,
    framework: Any,
    main: Path,
    roots: Mapping[str, Path],
    projects: Mapping[str, Path],
    lock_exists: str,
    migrate_first: str,
) -> List[Refusal]:
    """Every refusal of D1 in its order, and the two options `adopt` does not take."""
    url = framework.url
    dated = roots["dated"]
    side_commit = framework.commits[fx.ADOPTION_SIDE_TAG]

    def at(*, name: str, root: Path, arguments: Tuple[str, ...], **given: Any) -> Refusal:
        return Refusal(
            name=name, root=root, arguments=arguments, snapshot_root=given.pop("snapshot_root", root), **given
        )

    return [
        at(
            name="step 1: main",
            root=dated,
            arguments=refused_args(tag=fx.TRUNK, source=url),
            before_git=True,
            named=(fx.TRUNK,),
        ),
        at(
            name="step 1: no calendar date",
            root=dated,
            arguments=refused_args(tag=NO_CALENDAR_DATE, source=url),
            before_git=True,
            named=(NO_CALENDAR_DATE,),
        ),
        at(
            name="step 2: an existing lock",
            root=projects["locked"],
            arguments=refused_args(source=url),
            before_git=True,
            named=(lock_exists,),
        ),
        at(
            name="step 3: no client tree", root=projects["no-tree"], arguments=refused_args(source=url), before_git=True
        ),
        at(
            name=f"step 4: {DELIVERY_PATH}",
            root=projects["delivery"],
            arguments=refused_args(source=url),
            before_git=True,
            named=(migrate_first,),
        ),
        at(
            name=f"step 4: {GITLAB_PATH}",
            root=projects["gitlab"],
            arguments=refused_args(source=url),
            before_git=True,
            named=(migrate_first,),
        ),
        at(name="step 5: no source", root=dated, arguments=refused_args(source=None)),
        at(
            name="step 5: user information",
            root=dated,
            arguments=refused_args(source=SOURCE_WITH_USER_INFORMATION),
            unnamed=(SOURCE_WITH_USER_INFORMATION, SOURCE_USER_INFORMATION),
        ),
        at(
            name="step 5: the transport form",
            root=dated,
            arguments=refused_args(source=TRANSPORT_SOURCE),
            unnamed=(TRANSPORT_SOURCE,),
            child=True,
        ),
        at(
            name="step 6: not the top level",
            root=dated / NESTED_DIR,
            arguments=refused_args(source=url),
            snapshot_root=dated,
        ),
        at(name="step 7: main", root=main, arguments=refused_args(source=url), names_verb=True),
        at(
            name="step 7: another release's branch",
            root=roots["other-release"],
            arguments=refused_args(source=url),
            names_verb=True,
        ),
        at(name="step 7: a detached HEAD", root=roots["detached"], arguments=refused_args(source=url), names_verb=True),
        at(
            name="step 7: an untracked file",
            root=roots["untracked"],
            arguments=refused_args(source=url),
            names_verb=True,
            child=True,
        ),
        at(name="step 7: a modified file", root=roots["modified"], arguments=refused_args(source=url), names_verb=True),
        at(
            name="step 8: a tag the source lacks",
            root=dated,
            arguments=refused_args(tag=fx.ABSENT_TAG, source=url),
            named=(fx.ABSENT_TAG,),
        ),
        at(
            name="step 8: the side-branch tag",
            root=dated,
            arguments=refused_args(tag=fx.ADOPTION_SIDE_TAG, source=url),
            named=(fx.ADOPTION_SIDE_TAG,),
        ),
        at(
            name="step 9: no layout.json",
            root=dated,
            arguments=refused_args(tag=fx.ADOPTION_NEWER_TAG, source=url),
            named=(fx.ADOPTION_NEWER_TAG, fx.LAYOUT_PATH),
        ),
        at(
            name="step 10: the side-branch commit",
            root=projects["side-marker"],
            arguments=refused_args(source=url),
            named=(CLAUDE_MARKER,),
            unnamed=(side_commit,),
            child=True,
        ),
        at(
            name="step 10: a release tag as the field",
            root=projects["tag-marker"],
            arguments=refused_args(source=url),
            named=(CLAUDE_MARKER,),
            unnamed=(TAG_FIELD,),
        ),
        at(
            name="no --group",
            root=dated,
            arguments=refused_args(source=url, extra=(OPTION_GROUP, fx.GROUP_GITHUB)),
            status=EXIT_USAGE,
        ),
        at(
            name="no --plan-only",
            root=dated,
            arguments=refused_args(source=url, extra=(OPTION_PLAN_ONLY,)),
            status=EXIT_USAGE,
        ),
    ]


def names_text(*, outcome: Outcome, text: str) -> bool:
    """`outcome` names `text`, as it is or as its `repr`."""
    printed = outcome.text()
    return text in printed or repr(text) in printed


def refused_run(*, engine: Engine, case: Refusal) -> List[str]:
    """`case` run once: each way it departs from D1, an exit other than its status, no reason, a changed `snapshot`,
    a process before step 5, a text it must name and does not, or one it must not name and does."""
    before = fx.snapshot(root=case.snapshot_root)
    processes: List[List[str]] = []
    if case.before_git:
        with fx.recording_processes() as record:
            outcome = engine.run(root=case.root, arguments=case.arguments, child=case.child)
        processes = [call.argv for call in record.processes]
    else:
        outcome = engine.run(root=case.root, arguments=case.arguments, child=case.child)
    changed = changed_paths(before=before, after=fx.snapshot(root=case.snapshot_root))
    problems = [] if outcome.status == case.status else [f"exit {outcome.status}, not {case.status}"]
    if not outcome.log.strip():
        problems.append("no reason")
    if changed:
        problems.append(f"it changed {changed}")
    if processes:
        problems.append(f"it started {processes} before D1 step 5")
    problems.extend(
        f"the reasons do not name {text!r}" for text in case.named if not names_text(outcome=outcome, text=text)
    )
    if case.names_verb and VERB_WORD_RE.search(string=outcome.log) is None:
        problems.append(f"the reasons do not name {VERB_ADOPT} (ADOPT_TREE_TEXTS)")
    problems.extend(f"the output names {text!r}" for text in case.unnamed if text in outcome.text())
    return [*problems, outcome.described()] if problems else []


def tree_text_failures(*, texts: Any) -> List[str]:
    """Each text of `ADOPT_TREE_TEXTS` that does not name the verb `adopt` (D1 step 7)."""
    return [
        f"ADOPT_TREE_TEXTS.{field.name} is {getattr(texts, field.name)!r}, which does not name {VERB_ADOPT}"
        for field in dataclasses.fields(class_or_instance=texts)
        if VERB_WORD_RE.search(string=str(getattr(texts, field.name))) is None
    ]


def beside_old_files_failures(*, settings: ModuleType, refused: Sequence[Path], accepted: Path) -> List[str]:
    """Each way `framework_settings.refuse_beside_old_files(root=...)` departs from D1 step 4: a root in `refused`
    that it does not refuse with `MESSAGE_MIGRATE_FIRST`, or `accepted`, which holds no old file, refused."""
    function = getattr(settings, NAME_REFUSE_BESIDE_OLD_FILES, None)
    assert callable(function), f"framework_settings defines no {NAME_REFUSE_BESIDE_OLD_FILES} (D1 step 4)"
    parameters = inspect.signature(obj=function).parameters
    missing = [name for name in REFUSE_BESIDE_OLD_FILES_KEYWORDS if name not in parameters]
    assert missing == [], f"{NAME_REFUSE_BESIDE_OLD_FILES} takes no parameter {missing} (D1 step 4)"
    failures: List[str] = []
    for root in refused:
        try:
            function(root=root)
        except settings.SettingsError as error:
            if error.message != settings.MESSAGE_MIGRATE_FIRST:
                failures.append(f"{root.name}: refused with {error.message!r}, not MESSAGE_MIGRATE_FIRST")
        else:
            failures.append(f"{root.name}: {NAME_REFUSE_BESIDE_OLD_FILES} refused nothing beside an old file")
    try:
        function(root=accepted)
    except settings.SettingsError as error:
        failures.append(f"{accepted.name}: refused with {error.message!r}, though it holds no old settings file")
    return failures


def test_adopt_refusals(tmp_path: Path) -> None:
    """Issue #169 D1, UB-1: in D1's order, a tag that is no release tag, an existing lock, a project with no client
    tree, an old settings file without `config/framework.json`, no source and a source `url_refusals` refuses, a
    current directory below the top level, `main`, another release's branch, a detached HEAD, an untracked and a
    modified file, a tag the source lacks and one its `main` does not contain, a target without `layout.json`, and a
    marker naming the side-branch commit or a release tag: each exits 22 with a reason, the `snapshot` unchanged, steps
    1 to 4 starting no process, each naming what D1 names and never the refused source or the marker's field;
    `--group` and `--plan-only` exit with the usage status. `ADOPT_TREE_TEXTS` names `adopt` in each text, and
    `framework_settings.refuse_beside_old_files` refuses beside each old file only."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    refused = adoption_project(
        tmp_path=tmp_path, name="refused", trees=DUAL, files={NESTED_TREE_FILE: NESTED_TREE_BYTES}, branch=None
    )
    roots = refusal_roots(project=refused, tmp_path=tmp_path)
    projects = {
        "locked": adoption_project(tmp_path=tmp_path, name="locked", trees=DUAL, files={LOCK_PATH: EXISTING_LOCK}),
        "no-tree": adoption_project(tmp_path=tmp_path, name="no-tree", trees=NO_TREE),
        "delivery": adoption_project(
            tmp_path=tmp_path, name="delivery", trees=DUAL, files={DELIVERY_PATH: OLD_SETTINGS}
        ),
        "gitlab": adoption_project(tmp_path=tmp_path, name="gitlab", trees=DUAL, files={GITLAB_PATH: OLD_SETTINGS}),
        "side-marker": adoption_project(
            tmp_path=tmp_path,
            name="side-marker",
            trees=CLAUDE_ONLY,
            marker_commit=framework.commits[fx.ADOPTION_SIDE_TAG],
        ),
        "tag-marker": adoption_project(
            tmp_path=tmp_path, name="tag-marker", trees=CLAUDE_ONLY, marker_commit=TAG_FIELD
        ),
    }
    roots_of = {name: project.root for name, project in projects.items()}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        commands = engine.module(name=COMMANDS_MODULE, names=(NAME_MESSAGE_LOCK_EXISTS,))
        settings = engine.sibling(name=SETTINGS_MODULE, names=SETTINGS_NAMES)
        adoption = engine.module(name=ADOPTION_MODULE, names=(NAME_ADOPT_TREE_TEXTS,))
        cases = refusal_cases(
            framework=framework,
            main=refused.root,
            roots=roots,
            projects=roots_of,
            lock_exists=commands.MESSAGE_LOCK_EXISTS,
            migrate_first=settings.MESSAGE_MIGRATE_FIRST,
        )
        results = {case.name: refused_run(engine=engine, case=case) for case in cases}
        texts = tree_text_failures(texts=adoption.ADOPT_TREE_TEXTS)
        beside = beside_old_files_failures(
            settings=settings, refused=(roots_of["delivery"], roots_of["gitlab"]), accepted=roots["dated"]
        )
    failures = {name: problems for name, problems in results.items() if problems}
    assert failures == {}, "adopt's refusals (D1):\n" + json.dumps(obj=failures, indent=JSON_INDENT)
    assert texts == [], f"ADOPT_TREE_TEXTS (D1 step 7): {texts}"
    assert beside == [], f"refuse_beside_old_files (D1 step 4): {beside}"


# --- AC-3: the update settings --------------------------------------------------------------------------------------


class SettingsCase(NamedTuple):
    """One adoption of `test_adopt_records_the_update_settings`: its name, the project's name, the `update` members
    its `config/framework.json` holds before (none: no file), whether `--source` is the framework's work repository (a
    directory) rather than its URL, and whether `adopt` records `update.source_url` and `update.mode`."""

    name: str
    project: str
    preset: Mapping[str, str]
    directory: bool
    records_source: bool
    records_mode: bool


SETTINGS_CASES: Tuple[SettingsCase, ...] = (
    SettingsCase(
        name="both unset", project="unset", preset={}, directory=False, records_source=True, records_mode=True
    ),
    SettingsCase(
        name="update.mode set to off",
        project="mode-off",
        preset={SETTINGS_MODE_MEMBER: UPDATE_MODE_OFF},
        directory=False,
        records_source=True,
        records_mode=False,
    ),
    SettingsCase(
        name="update.source_url set, --source another source",
        project="source-set",
        preset={SETTINGS_SOURCE_URL_MEMBER: RECORDED_SOURCE_URL},
        directory=False,
        records_source=False,
        records_mode=True,
    ),
    SettingsCase(
        name="both set",
        project="both-set",
        preset={SETTINGS_MODE_MEMBER: UPDATE_MODE_OFF, SETTINGS_SOURCE_URL_MEMBER: RECORDED_SOURCE_URL},
        directory=False,
        records_source=False,
        records_mode=False,
    ),
    SettingsCase(
        name="a directory source whose origin holds user information",
        project="directory",
        preset={},
        directory=True,
        records_source=True,
        records_mode=True,
    ),
)


def expected_settings(*, case: SettingsCase, framework: Any) -> Dict[str, str]:
    """The `update` members `config/framework.json` holds after `case`'s adoption (D7): the preset ones kept, the
    mode `ask`, and the source the `--source` URL or the directory's `origin` without its user information."""
    mode = UPDATE_MODE_ASK if case.records_mode else case.preset[SETTINGS_MODE_MEMBER]
    if not case.records_source:
        source = case.preset[SETTINGS_SOURCE_URL_MEMBER]
    else:
        source = SOURCE_WITHOUT_USER_INFORMATION if case.directory else framework.url
    return {SETTINGS_MODE_MEMBER: mode, SETTINGS_SOURCE_URL_MEMBER: source}


def settings_failures(*, settings: ModuleType, root: Path, expected: Mapping[str, str]) -> List[str]:
    """Each way the project's settings depart from `expected` (AC-3): a value, an origin other than
    `config/framework.json`, or a document that holds more or less than the `update` members `expected`."""
    read = settings.read_settings(root=root, namespaces=(settings.NAMESPACE_UPDATE,))
    keys = {SETTINGS_MODE_MEMBER: settings.KEY_UPDATE_MODE, SETTINGS_SOURCE_URL_MEMBER: settings.KEY_UPDATE_SOURCE_URL}
    failures: List[str] = []
    for member, key in keys.items():
        value = read.value(key=key)
        origin = read.origin(key=key)
        if value != expected[member]:
            failures.append(f"{key} is {value!r}, not {expected[member]!r}")
        if origin != SETTINGS_PATH:
            failures.append(f"{key} comes from {origin!r}, not {SETTINGS_PATH}")
    path = root / SETTINGS_PATH
    document = json.loads(s=path.read_bytes().decode(encoding=TEXT_ENCODING)) if path.is_file() else None
    wanted = {SETTINGS_UPDATE_MEMBER: dict(expected)}
    if document != wanted:
        failures.append(f"{SETTINGS_PATH} holds {document!r}, not {wanted!r}")
    return failures


def test_adopt_records_the_update_settings(tmp_path: Path) -> None:
    """Issue #169 AC-3, D7: with neither value set, `adopt` writes `update.source_url` as the `--source` URL and
    `update.mode` as `ask` into `config/framework.json`, printing `SOURCE_RECORDED_LINE` then `MODE_RECORDED_LINE`
    before the class lines; a set `update.mode` of `off` is kept with only the source recorded; a set
    `update.source_url` is kept beside a `--source` naming another source, with only the mode recorded; with both set
    the file is unchanged and no settings line prints; a directory source records its `origin` URL without its user
    information. Each value then comes from `config/framework.json`, and no output names a URL."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    framework.git(args=(*SET_ORIGIN, SOURCE_WITH_USER_INFORMATION))
    projects = {
        case.name: adoption_project(
            tmp_path=tmp_path,
            name=case.project,
            trees=CLAUDE_ONLY,
            files={SETTINGS_PATH: settings_bytes(members=case.preset)} if case.preset else None,
        )
        for case in SETTINGS_CASES
    }
    secrets = [
        *framework_secrets(framework=framework),
        framework.root.resolve().as_uri(),
        str(framework.root),
        framework.root.as_posix(),
        SOURCE_WITH_USER_INFORMATION,
        SOURCE_USER_INFORMATION,
        SOURCE_WITHOUT_USER_INFORMATION,
        RECORDED_SOURCE_URL,
    ]
    expectations = expectations_for(trees=CLAUDE_ONLY)
    failures: Dict[str, List[str]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        source_line, mode_line = recorded_settings_lines(engine=engine)
        settings = engine.sibling(name=SETTINGS_MODULE, names=SETTINGS_NAMES)
        for case in SETTINGS_CASES:
            project = projects[case.name]
            source = str(framework.root) if case.directory else framework.url
            run = run_adopt(engine=engine, project=project, tag=fx.ADOPTION_TARGET_TAG, source=source)
            lines = [*([source_line] if case.records_source else []), *([mode_line] if case.records_mode else [])]
            problems = adopt_failures(
                run=run,
                expectations=expectations,
                tag=fx.ADOPTION_TARGET_TAG,
                groups=NO_GROUP,
                settings_lines=lines,
                writes=WRITES_WITH_SETTINGS if lines else LOCK_WRITES,
                secrets=secrets,
            )
            if run.outcome.status == EXIT_SUCCESS:
                expected = expected_settings(case=case, framework=framework)
                problems.extend(settings_failures(settings=settings, root=project.root, expected=expected))
            if problems:
                failures[case.name] = problems
    assert failures == {}, "adopt's settings (AC-3, D7):\n" + json.dumps(obj=failures, indent=JSON_INDENT)


# --- AC-3, D7 "Errors": a failed write and a settings error ---------------------------------------------------------
NAME_WRITE_ATOMICALLY = "write_atomically"
#: The reason a write of the lock JSON fails with in `test_adopt_names_the_files_written_before_a_failed_write`.
LOCK_WRITE_FAILURE = f"{LOCK_PATH}: cannot be written: the disk refused it"
#: How `adopt`'s reasons name each file a `WriteError` lists (#168 AC-5.5, `cli.report`).
WRITTEN_LINE = "written: {path}"
WRITTEN_PREFIX = WRITTEN_LINE.format(path="")
#: The files written before the lock JSON, in D7's write order: the settings, then the checksum file.
WRITTEN_BEFORE_THE_LOCK: Tuple[str, ...] = (SETTINGS_PATH, CHECKSUM_PATH)
#: An `update.mode` that is none of the modes, which `read_settings` refuses.
UNKNOWN_UPDATE_MODE = "sometimes"
#: The first line Python prints for an exception no handler caught.
TRACEBACK_HEAD = "Traceback (most recent call last):"


def test_adopt_names_the_files_written_before_a_failed_write(tmp_path: Path) -> None:
    """Issue #169 AC-3, D7 "Errors", the operator document's "When adopt stops": in a Claude-only project with neither
    update setting set, a write of the lock JSON that fails after the settings and the checksum file are written
    makes `adopt` exit with the error status, print the two settings lines and no class line, name the failure, and
    list `config/framework.json` and then `config/framework-lock.sha256`, the files it wrote, and no other; those two
    files are all it changed."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    project = adoption_project(tmp_path=tmp_path, name="failed-write", trees=CLAUDE_ONLY)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        lines = recorded_settings_lines(engine=engine)
        settings = engine.sibling(name=SETTINGS_MODULE, names=(NAME_WRITE_ATOMICALLY, NAME_SETTINGS_ERROR))
        write = settings.write_atomically

        def write_all_but_the_lock(*, path: Path, data: bytes, name: str) -> None:
            """`write_atomically`, failing as it does for a file it cannot write when `name` is the lock JSON."""
            if name == LOCK_PATH:
                raise settings.SettingsError(message=LOCK_WRITE_FAILURE)
            write(path=path, data=data, name=name)

        patch.setattr(target=settings, name=NAME_WRITE_ATOMICALLY, value=write_all_but_the_lock)
        run = run_adopt(engine=engine, project=project, tag=fx.ADOPTION_TARGET_TAG, source=framework.url)
    outcome = run.outcome
    reasons = outcome.log.splitlines()
    listed = [line for line in reasons if line.startswith(WRITTEN_PREFIX)]
    expected = [WRITTEN_LINE.format(path=path) for path in WRITTEN_BEFORE_THE_LOCK]
    failures = [] if outcome.status == EXIT_ERROR else [f"exit {outcome.status}, not {EXIT_ERROR}"]
    if outcome.lines() != lines:
        failures.append(f"adopt printed {outcome.lines()}, not the settings lines {lines} alone")
    if listed != expected:
        failures.append(f'the reasons list {listed}, not {expected} (D7 "Errors")')
    if not any(LOCK_WRITE_FAILURE in line for line in reasons):
        failures.append(f"the reasons do not name the failure {LOCK_WRITE_FAILURE!r}")
    failures.extend(written_failures(run=run, writes=WRITTEN_BEFORE_THE_LOCK))
    if run.state_before != run.state_after:
        failures.append(f"adopt moved a ref or committed: {run.state_before!r} became {run.state_after!r}")
    assert failures == [], "adopt after a failed write (D7):\n" + "\n".join([*failures, outcome.described()])


def test_adopt_reports_a_settings_error_as_its_reason(tmp_path: Path) -> None:
    """Issue #169 AC-3, D7 "Errors", the operator document's "When adopt stops": in a Claude-only project whose
    committed `config/framework.json` holds an `update.mode` that `read_settings` refuses, `adopt` run as the entry
    script exits with the error status, prints nothing, changes no file, and names each problem `read_settings` names
    on a line of its own, with no traceback."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    broken = settings_bytes(members={SETTINGS_MODE_MEMBER: UNKNOWN_UPDATE_MODE})
    project = adoption_project(
        tmp_path=tmp_path, name="broken-settings", trees=CLAUDE_ONLY, files={SETTINGS_PATH: broken}
    )
    details: List[str] = []
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        settings = engine.sibling(name=SETTINGS_MODULE, names=SETTINGS_NAMES)
        try:
            settings.read_settings(root=project.root, namespaces=(settings.NAMESPACE_UPDATE,))
        except settings.SettingsError as error:
            details = list(error.details)
        assert details, f"the premise: read_settings refuses {SETTINGS_PATH} with update.mode {UNKNOWN_UPDATE_MODE!r}"
        run = run_adopt(engine=engine, project=project, tag=fx.ADOPTION_TARGET_TAG, source=framework.url, child=True)
    outcome = run.outcome
    reasons = outcome.log.splitlines()
    failures = [] if outcome.status == EXIT_ERROR else [f"exit {outcome.status}, not {EXIT_ERROR}"]
    if outcome.output:
        failures.append(f"adopt printed {outcome.lines()} before it read the settings")
    failures.extend(f"the reasons hold no line {detail!r}" for detail in details if detail not in reasons)
    if TRACEBACK_HEAD in reasons:
        failures.append("the reasons hold a traceback: the settings error escaped as it was raised")
    failures.extend(written_failures(run=run, writes=()))
    assert failures == [], "adopt with refused settings (D7):\n" + "\n".join([*failures, outcome.described()])


# --- AC-3, D7 "Errors": a source it cannot record, a failed mode write ----------------------------------------------
NAME_SET_VALUE = "set_value"
NAME_RECORD_SOURCE = "record_source"
NAME_UPDATE_CHECK_ERROR = "UpdateCheckError"
#: The problems of a source `adopt` cannot record, each a line of its reasons, since it raises the error again with its
#: message and its details (D7 "Errors").
SOURCE_FAILURE = f"{SETTINGS_PATH}: update.source_url cannot be recorded: the disk refused it"
SOURCE_FAILURE_DETAILS: Tuple[str, ...] = (SOURCE_FAILURE, "update.source_url: a second problem of the same record")
#: The reason the write of `update.mode` fails with after `update.source_url` was written.
MODE_FAILURE = f"{SETTINGS_PATH}: update.mode cannot be written: the disk refused it"


class SourceFailure(NamedTuple):
    """One case of `test_adopt_reports_a_source_it_cannot_record_as_its_reason`: its name, and whether `--source` is
    the framework's work repository, which `framework_update_check.record_source` records, rather than its URL, which
    `framework_settings.set_value` writes (D7)."""

    name: str
    directory: bool


SOURCE_FAILURES: Tuple[SourceFailure, ...] = (
    SourceFailure(name="url-source", directory=False),
    SourceFailure(name="directory-source", directory=True),
)


def escaped_adopt(
    *, engine: Engine, project: Any, source: str, escaping: Tuple[Any, ...]
) -> Tuple[Optional[AdoptRun], str]:
    """`run_adopt` of the target from `project`'s root with `--source <source>`, and no escape; an error of `escaping`
    that leaves `cli.main` as it was raised, past its `InstallerError` handler, gives no run and why (D7 "Errors")."""
    try:
        return run_adopt(engine=engine, project=project, tag=fx.ADOPTION_TARGET_TAG, source=source), ""
    except escaping as error:
        return None, f"{type(error).__name__} left cli.main as it was raised, not as an InstallerError: {error}"


def reason_failures(
    *, outcome: Outcome, lines: Sequence[str], named: Sequence[str], listed: Sequence[str]
) -> List[str]:
    """Each way `outcome`'s reasons depart from D7 "Errors": a line of `lines` they lack, a text of `named` no reason
    holds, or `written:` lines other than one per path of `listed`, in order."""
    reasons = outcome.log.splitlines()
    failures = [f"the reasons hold no line {line!r}" for line in lines if line not in reasons]
    failures.extend(f"no reason names {text!r}" for text in named if not any(text in reason for reason in reasons))
    written = [line for line in reasons if line.startswith(WRITTEN_PREFIX)]
    expected = [WRITTEN_LINE.format(path=path) for path in listed]
    if written != expected:
        failures.append(f'the reasons list {written}, not {expected} (D7 "Errors")')
    return failures


def settings_error_failures(
    *, run: AdoptRun, output: Sequence[str], lines: Sequence[str], named: Sequence[str], listed: Sequence[str]
) -> List[str]:
    """Each way an adoption whose settings record failed departs from D7 "Errors": an exit other than the error status,
    standard output other than `output`, its `reason_failures`, a changed path other than those of `listed` (none at
    all when `listed` is empty), or a moved ref."""
    outcome = run.outcome
    failures = [] if outcome.status == EXIT_ERROR else [f"exit {outcome.status}, not {EXIT_ERROR}"]
    if outcome.lines() != list(output):
        failures.append(f"adopt printed {outcome.lines()}, not {list(output)}")
    failures.extend(reason_failures(outcome=outcome, lines=lines, named=named, listed=listed))
    changed = changed_paths(before=run.before, after=run.after)
    if listed:
        failures.extend(written_failures(run=run, writes=listed))
    elif changed:
        failures.append(f"adopt changed {changed}, though its first write failed")
    if run.state_before != run.state_after:
        failures.append(f"adopt moved a ref or committed: {run.state_before!r} became {run.state_after!r}")
    return failures


@pytest.mark.parametrize(argnames="case", argvalues=[pytest.param(case, id=case.name) for case in SOURCE_FAILURES])
def test_adopt_reports_a_source_it_cannot_record_as_its_reason(tmp_path: Path, case: SourceFailure) -> None:
    """Issue #169 AC-3, D7 "Errors": in a Claude-only project with neither update setting set, a `--source` URL whose
    `framework_settings.set_value` raises a `SettingsError`, and a `--source` directory whose
    `framework_update_check.record_source` raises an `UpdateCheckError`, each make `adopt` raise the error again as an
    `InstallerError` with its message and its details: it exits with the error status, prints nothing, names each
    detail on a line of its own, lists no file, since the source is its first write, and changes no file."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    project = adoption_project(tmp_path=tmp_path, name=case.name, trees=CLAUDE_ONLY)
    source = str(framework.root) if case.directory else framework.url
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        settings = engine.sibling(
            name=SETTINGS_MODULE, names=(NAME_SET_VALUE, NAME_SETTINGS_ERROR, NAME_KEY_UPDATE_SOURCE_URL)
        )
        check = engine.sibling(name=CHECK_MODULE, names=(NAME_RECORD_SOURCE, NAME_UPDATE_CHECK_ERROR))
        set_value = settings.set_value

        def set_all_but_the_source(*, root: Path, key: str, text: str) -> Any:
            """`set_value`, failing as it does for a file it cannot write when `key` is `update.source_url`."""
            if key == settings.KEY_UPDATE_SOURCE_URL:
                raise settings.SettingsError(message=SOURCE_FAILURE, details=SOURCE_FAILURE_DETAILS)
            return set_value(root=root, key=key, text=text)

        def refuse_the_directory(*, root: Path, framework: Path) -> int:
            """`record_source`, failing as it does when the `get-url` of the directory `framework` fails."""
            raise check.UpdateCheckError(message=SOURCE_FAILURE, details=SOURCE_FAILURE_DETAILS)

        if case.directory:
            patch.setattr(target=check, name=NAME_RECORD_SOURCE, value=refuse_the_directory)
        else:
            patch.setattr(target=settings, name=NAME_SET_VALUE, value=set_all_but_the_source)
        escaping = (settings.SettingsError, check.UpdateCheckError)
        run, escaped = escaped_adopt(engine=engine, project=project, source=source, escaping=escaping)
    assert run is not None, f'adopt with a source it cannot record (D7 "Errors"): {escaped}'
    failures = settings_error_failures(run=run, output=(), lines=SOURCE_FAILURE_DETAILS, named=(), listed=())
    assert failures == [], f"adopt with a {case.name} it cannot record (D7):\n" + "\n".join(
        [*failures, run.outcome.described()]
    )


def test_adopt_names_the_settings_file_after_a_failed_mode_write(tmp_path: Path) -> None:
    """Issue #169 AC-3, D7 "Errors": in a Claude-only project with neither update setting set, a
    `framework_settings.set_value` of `update.mode` that raises a `SettingsError` after `update.source_url` was
    written makes `adopt` raise a `WriteError`: it exits with the error status, prints the source's line alone, names
    the failure and lists `config/framework.json` alone, the one file it changed, which holds the source and no
    mode."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    project = adoption_project(tmp_path=tmp_path, name="failed-mode-write", trees=CLAUDE_ONLY)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        source_line = recorded_settings_lines(engine=engine)[0]
        settings = engine.sibling(
            name=SETTINGS_MODULE, names=(NAME_SET_VALUE, NAME_SETTINGS_ERROR, NAME_KEY_UPDATE_MODE)
        )
        set_value = settings.set_value

        def set_all_but_the_mode(*, root: Path, key: str, text: str) -> Any:
            """`set_value`, failing as it does for a file it cannot write when `key` is `update.mode`."""
            if key == settings.KEY_UPDATE_MODE:
                raise settings.SettingsError(message=MODE_FAILURE)
            return set_value(root=root, key=key, text=text)

        patch.setattr(target=settings, name=NAME_SET_VALUE, value=set_all_but_the_mode)
        escaping = (settings.SettingsError,)
        run, escaped = escaped_adopt(engine=engine, project=project, source=framework.url, escaping=escaping)
    assert run is not None, f'adopt after a failed write of update.mode (D7 "Errors"): {escaped}'
    failures = settings_error_failures(
        run=run, output=(source_line,), lines=(), named=(MODE_FAILURE,), listed=(SETTINGS_PATH,)
    )
    written_settings = run.after.get(SETTINGS_PATH)
    document = None if written_settings is None else json.loads(s=written_settings.decode(encoding=TEXT_ENCODING))
    wanted = {SETTINGS_UPDATE_MEMBER: {SETTINGS_SOURCE_URL_MEMBER: framework.url}}
    if document != wanted:
        failures.append(f"{SETTINGS_PATH} holds {document!r}, not {wanted!r}: the source written, then no mode")
    assert failures == [], "adopt after a failed write of update.mode (D7):\n" + "\n".join(
        [*failures, run.outcome.described()]
    )


# --- AC-1, DL-026: adopt runs no setup step -------------------------------------------------------------------------
#: The git subcommand of the setup step's one write, `git config --local core.hooksPath .githooks` (#209 design C2).
GIT_CONFIG_COMMAND = "config"
#: The arguments by which a recorded `git config` reads, as the commands suite's UB-12 row judges them; a `git config`
#: that names none of them writes.
GIT_CONFIG_READ_FORMS: FrozenSet[str] = frozenset(
    {"--get", "--get-all", "--get-regexp", "--get-urlmatch", "--list", "-l", "get", "list"}
)
#: The project's own git configuration, which the setup step's write changes.
GIT_CONFIG_FILE = f"{fx.GIT_DIR_NAME}/config"


def git_config_writes(*, record: Any) -> List[List[str]]:
    """Every recorded git process of the subcommand `config` that names none of `GIT_CONFIG_READ_FORMS`: a write."""
    return [
        call.argv
        for call in record.git_commands(command=GIT_CONFIG_COMMAND)
        if GIT_CONFIG_READ_FORMS.isdisjoint(call.git.arguments)
    ]


def hook_modes(*, hooks: Path) -> Dict[str, int]:
    """The `st_mode` of every file under `hooks`, keyed by its POSIX path relative to `hooks`: a setup step that only
    sets the execute bits changes it on a POSIX runner."""
    return {path.relative_to(hooks).as_posix(): path.stat().st_mode for path in hooks.rglob("*") if path.is_file()}


def test_adopt_runs_no_setup_step(tmp_path: Path) -> None:
    """Issue #169 AC-1, DL-026, § Data flow step 8: in a Claude-only project that holds `.githooks/`, so that issue
    #209's setup step would write rather than refuse, `adopt` in process exits 0, starts no `git config` that writes,
    leaves the project's `.git/config` unchanged and changes the mode of no file under `.githooks/`: it runs no setup
    step, which the first `apply` from its lock runs (issue #209 design C3)."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    project = adoption_project(tmp_path=tmp_path, name="no-setup-step", trees=CLAUDE_ONLY)
    hooks = project.root / fx.GITHOOKS_TARGET
    assert hooks.is_dir(), f"the premise: the project holds {fx.GITHOOKS_TARGET}"
    config = project.root / GIT_CONFIG_FILE
    before = config.read_bytes()
    modes_before = hook_modes(hooks=hooks)
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        with fx.recording_processes() as record:
            run = run_adopt(engine=engine, project=project, tag=fx.ADOPTION_TARGET_TAG, source=framework.url)
        writes = git_config_writes(record=record)
    after = config.read_bytes()
    modes_after = hook_modes(hooks=hooks)
    failures = [] if run.outcome.status == EXIT_SUCCESS else [f"exit {run.outcome.status}, not {EXIT_SUCCESS}"]
    if writes:
        failures.append(f"adopt started the git config writes {writes}, a setup step's (DL-026)")
    if after != before:
        failures.append(f"adopt changed {GIT_CONFIG_FILE}: {before!r} became {after!r} (DL-026)")
    if modes_after != modes_before:
        failures.append(f"adopt changed the modes under {fx.GITHOOKS_TARGET}: {modes_before} became {modes_after}")
    assert failures == [], "adopt and the setup step (AC-1, DL-026):\n" + "\n".join(
        [*failures, run.outcome.described()]
    )


# --- AC-4, D8: every tree combination -------------------------------------------------------------------------------


class TreeCase(NamedTuple):
    """One project of `test_adopt_in_each_tree_combination`: its name, its trees, the groups whose files it holds, the
    branch it adopts on and whether the entry script runs `adopt`."""

    name: str
    trees: Tuple[str, ...]
    groups: Tuple[str, ...]
    branch: str
    child: bool


TREE_CASES: Tuple[TreeCase, ...] = (
    TreeCase(name="claude-only", trees=CLAUDE_ONLY, groups=NO_GROUP, branch=TARGET_BRANCH, child=False),
    TreeCase(name="dual", trees=DUAL, groups=GITHUB_GROUP, branch=DATED_BRANCH, child=False),
    TreeCase(name="kiro-only", trees=KIRO_ONLY, groups=NO_GROUP, branch=SECOND_DATED_BRANCH, child=True),
)


@pytest.mark.parametrize(argnames="case", argvalues=[pytest.param(case, id=case.name) for case in TREE_CASES])
def test_adopt_in_each_tree_combination(tmp_path: Path, case: TreeCase) -> None:
    """Issue #169 AC-4, D8, D3: `adopt` completes in a Claude-only, a dual and a Kiro-only project, each holding its
    trees' markers naming the untagged commit, each on another branch form D1 step 7 accepts: it exits 0 and records
    D4's table for its trees, the untagged hook based on the first present marker, the Kiro guide based on the newer
    older tag where `.kiro/` is present, and the `github` group, whose file the dual project holds, chosen and
    recorded in `groups`. The Kiro-only adoption runs through the entry script."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    files = {fx.GITHUB_TOOL_TARGET: fx.GITHUB_TOOL} if fx.GROUP_GITHUB in case.groups else None
    project = adoption_project(
        tmp_path=tmp_path,
        name=case.name,
        trees=case.trees,
        marker_commit=framework.untagged_commit,
        files=files,
        branch=case.branch,
    )
    expectations = expectations_for(trees=case.trees, groups=case.groups, marker=fx.MARKER_TARGETS[case.trees[0]])
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        lines = recorded_settings_lines(engine=engine)
        run = run_adopt(
            engine=engine, project=project, tag=fx.ADOPTION_TARGET_TAG, source=framework.url, child=case.child
        )
    failures = adopt_failures(
        run=run,
        expectations=expectations,
        tag=fx.ADOPTION_TARGET_TAG,
        groups=case.groups,
        settings_lines=lines,
        writes=WRITES_WITH_SETTINGS,
        secrets=framework_secrets(framework=framework),
    )
    assert failures == [], f"adopt in the {case.name} project (AC-4, D8):\n" + "\n".join(failures)


# --- Task 4.1: the verbs of the first update, their lines and the Claude-only project (D5, D6) ---------------------
VERB_PLAN = "plan"
VERB_APPLY = "apply"
VERB_VERIFY = "verify"
VERB_OWN = "own"
OPTION_OFFLINE = "--offline"
OPTION_REASON = "--reason"
#: `verify`'s drift status (#168 D10).
EXIT_DRIFT = 20
WORD_REPLACE = "replace"
WORD_ADD = "add"
WORD_MERGE = "merge"
WORD_CONFLICT = "conflict"
WORD_RELEASE_DIFFERS = "release differs"
#: The commit of what `adopt` wrote, as PR A's merge lands it (D12 item 3), and of the project's edits after it.
ADOPTION_COMMIT = "Record the framework lock of the adoption"
EDIT_COMMIT = "Edit framework files after the adoption"
CHECKSUM_SEPARATOR = "  "
#: What the target installs in a Claude-only project, and what a Claude-only adoption project holds of it.
CLAUDE_TARGET: Mapping[str, bytes] = MappingProxyType(
    fx.adoption_installed_files(parts=(fx.TREE_SHARED, fx.TREE_CLAUDE))
)
CLAUDE_PROJECT: Mapping[str, bytes] = MappingProxyType(fx.adoption_project_files(trees=CLAUDE_ONLY))
#: The `project` hooks of a Claude-only adoption project without a marker, and with the Claude marker naming the
#: untagged commit, which bases the untagged hook on that marker (D4).
UNMARKED_PROJECT_HOOKS: Tuple[str, ...] = (
    fx.ADOPTION_UNTAGGED_HOOK_TARGET,
    fx.ADOPTION_EDITED_HOOK_TARGET,
    fx.ADOPTION_SIDE_HOOK_TARGET,
    fx.ADOPTION_LATER_HOOK_TARGET,
)
MARKED_PROJECT_HOOKS: Tuple[str, ...] = tuple(
    path for path in UNMARKED_PROJECT_HOOKS if path != fx.ADOPTION_UNTAGGED_HOOK_TARGET
)
#: The bases `adopt` records in those two projects (task 3.3's D4): `tool.py` on the older tag at its moved source, the
#: shared hook on the newer of the two tags that hold it, and with the marker the untagged hook on the Claude marker.
UNMARKED_BASES: Mapping[str, str] = MappingProxyType(
    {fx.TOOL_TARGET: fx.ADOPTION_OLDER_TAG, fx.ADOPTION_SHARED_HOOK_TARGET: fx.ADOPTION_NEWER_TAG}
)
MARKED_BASES: Mapping[str, str] = MappingProxyType({**UNMARKED_BASES, fx.ADOPTION_UNTAGGED_HOOK_TARGET: CLAUDE_MARKER})


def update_arguments(*, verb: str, tag: str, source: str) -> List[str]:
    """`<verb> --release <tag> --source <source>`, as `plan` and `apply` run in PR B (D12 item 4)."""
    return [verb, OPTION_RELEASE, tag, OPTION_SOURCE, source]


def verify_arguments(*, source: Optional[str] = None, offline: bool = False) -> List[str]:
    """`verify`, then `--offline` when `offline`, then `--source <source>` unless `source` is None."""
    arguments = [VERB_VERIFY, *([OPTION_OFFLINE] if offline else [])]
    if source is not None:
        arguments.extend((OPTION_SOURCE, source))
    return arguments


def own_arguments(*, path: str, reason: str) -> List[str]:
    """`own <path> --reason <reason>` (#170 D9)."""
    return [VERB_OWN, path, OPTION_REASON, reason]


def report_line(*, word: str, path: str) -> str:
    """A line `plan`, `apply` and `verify` print: the word, a TAB and the path."""
    return f"{word}{LINE_SEPARATOR}{path}"


def run_failures(*, label: str, outcome: Outcome, status: int, lines: Optional[Sequence[str]] = None) -> List[str]:
    """Each way the run `label` departs from the exit `status` and, unless `lines` is None, from printing exactly
    `lines`."""
    problems = [] if outcome.status == status else [f"{label} exited {outcome.status}, not {status}"]
    if lines is not None and outcome.lines() != list(lines):
        problems.append(f"{label} printed {outcome.lines()}, not {list(lines)}")
    return [*problems, f"{label}: {outcome.described()}"] if problems else []


def plan_failures(*, outcome: Outcome, named: Sequence[str], unnamed: Sequence[str]) -> List[str]:
    """Each way `plan` departs from D6: an exit other than 0, a line of `named` it does not print, or a line naming a
    path of `unnamed`, which the first update leaves alone."""
    lines = outcome.lines()
    problems = [] if outcome.status == EXIT_SUCCESS else [f"plan exited {outcome.status}, not {EXIT_SUCCESS}"]
    problems.extend(f"plan does not print {line!r}" for line in named if line not in lines)
    paths = {line.split(sep=LINE_SEPARATOR)[-1] for line in lines}
    problems.extend(f"plan names {path!r}, which the first update leaves alone" for path in unnamed if path in paths)
    return [*problems, f"plan: {outcome.described()}"] if problems else []


def file_bytes(*, root: Path, path: str) -> Optional[bytes]:
    """The bytes of the file at `path` below `root`, None when no file is there."""
    target = root / path
    return target.read_bytes() if target.is_file() else None


def content_failures(*, root: Path, expected: Mapping[str, bytes]) -> List[str]:
    """Each path of `expected` whose file below `root` does not hold its bytes."""
    found = {path: file_bytes(root=root, path=path) for path in sorted(expected)}
    return [f"{path} holds {data!r}, not {expected[path]!r}" for path, data in found.items() if data != expected[path]]


def checksum_digests(*, data: Optional[bytes]) -> Dict[str, str]:
    """The checksum file `data`, `<sha256>␠␠<path>` LF lines, as each path's digest; none for no file."""
    if data is None:
        return {}
    lines = data.decode(encoding=TEXT_ENCODING).splitlines()
    pairs = [line.split(sep=CHECKSUM_SEPARATOR, maxsplit=1) for line in lines]
    return {pair[-1]: pair[0] for pair in pairs}


def adopt_and_commit(*, engine: Engine, project: Any, framework: Any) -> Dict[str, Any]:
    """`adopt` of the target, asserted to exit 0 (task 3.3's verb, the first step of a row of task 4.1), and what it
    wrote committed on the project's branch, as PR A's merge lands it (D12 item 3); the lock JSON it wrote."""
    run = run_adopt(engine=engine, project=project, tag=fx.ADOPTION_TARGET_TAG, source=framework.url)
    assert run.outcome.status == EXIT_SUCCESS, f"adopt, this row's first step: {run.outcome.described()}"
    document, problem = lock_document(data=run.after.get(LOCK_PATH))
    assert document is not None, f"adopt, this row's first step: {problem}"
    project.commit_all(message=ADOPTION_COMMIT)
    return document


def edit_and_commit(*, project: Any, files: Mapping[str, bytes]) -> None:
    """`files` written below the project's root and committed: the project's edits after its adoption."""
    for relative, data in files.items():
        fx.write_bytes(path=project.root / relative, data=data)
    project.commit_all(message=EDIT_COMMIT)


def bases_failures(*, document: Mapping[str, Any], expected: Mapping[str, str]) -> List[str]:
    """The adoption lock's `bases` member against `expected`, each based path's release tag or marker path: the
    premise of a row that reads the bases (task 3.3's D4)."""
    wanted = {path: base_record(base=base) for path, base in expected.items()}
    given = document.get(FIELD_BASES)
    return [] if given == wanted else [f"adopt recorded the bases {given!r}, not {wanted!r}"]


def applied_lock_failures(
    *, root: Path, target: Mapping[str, bytes], owned: Sequence[str], conflicts: Sequence[str] = ()
) -> List[str]:
    """Each way the lock `apply` wrote below `root` departs from D6 (`UpdatePlan.new_lock` unchanged): a `bases`
    member; a target path of `target` (install path to the target's content) not at the target's source, digest and
    class, but `project` with `ADOPT_REASON` for each path of `owned`; and target paths left to the merge other than
    `conflicts`."""
    document, problem = lock_document(data=file_bytes(root=root, path=LOCK_PATH))
    if document is None:
        return [problem]
    failures = (
        [f"the lock holds {FIELD_BASES} {document[FIELD_BASES]!r} after apply (D6)"] if FIELD_BASES in document else []
    )
    classes = document.get(FIELD_CLASSES) or {}
    left = document.get(FIELD_LEFT_TO_MERGE) or []
    checks: Dict[str, Tuple[Any, Any]] = {
        FIELD_FILES: (document.get(FIELD_FILES), {path: fx.ADOPTION_INSTALL_SOURCES[path] for path in target}),
        CHECKSUM_PATH: (
            checksum_digests(data=file_bytes(root=root, path=CHECKSUM_PATH)),
            {path: sha256_hex(data=content) for path, content in target.items()},
        ),
        FIELD_CLASSES: (
            {path: classes.get(path) for path in target},
            {path: WORD_PROJECT if path in owned else fx.ADOPTION_FILE_CLASSES[path] for path in target},
        ),
        FIELD_REASONS: (document.get(FIELD_REASONS), dict.fromkeys(owned, ADOPT_REASON_TEXT)),
        FIELD_LEFT_TO_MERGE: ([path for path in left if path in target], sorted(conflicts)),
    }
    failures.extend(
        f"after apply, {name} is {given!r}, not {wanted!r}"
        for name, (given, wanted) in checks.items()
        if given != wanted
    )
    return failures


# --- AC-4, D9, D10: the proposed overlays ---------------------------------------------------------------------------
FIELD_OVERLAYS = "overlays"
#: An overlay's lock object as `lock.py` writes it (#170 D7 "Shape"), and D9's form of it on a line.
FIELD_OVERLAY_PATH = "path"
FIELD_OVERLAY_KIND = "kind"
FIELD_OVERLAY_TEXT = "text"
FIELD_OVERLAY_REPLACEMENT = "replacement"
KIND_REPLACE = "replace"
OVERLAY_MEMBERS: FrozenSet[str] = frozenset({FIELD_OVERLAY_TEXT, FIELD_OVERLAY_REPLACEMENT})
OVERLAY_JSON_SEPARATORS: Tuple[str, str] = (",", ":")
LINE_FEED_BYTES = LINE_FEED.encode(encoding=TEXT_ENCODING)
#: The first line of every hook of the adoption framework, and the one a project gives its own hooks instead.
SHEBANG = "#!/bin/sh"
PROJECT_SHEBANG = "#!/usr/bin/env bash"


def first_line(*, content: bytes) -> bytes:
    """The first line of `content`, without its line feed."""
    return content.split(sep=LINE_FEED_BYTES, maxsplit=1)[0]


def with_project_shebang(*, content: bytes) -> bytes:
    """`content` with `PROJECT_SHEBANG` as its first line instead of its own."""
    rest = content.split(sep=LINE_FEED_BYTES, maxsplit=1)[-1]
    return PROJECT_SHEBANG.encode(encoding=TEXT_ENCODING) + LINE_FEED_BYTES + rest


def overlay_line(*, path: str, text: str, replacement: str) -> str:
    """D9's line of a proposed `replace` overlay: `overlay`, a TAB, the path, a TAB and its lock object as
    `json.dumps(sort_keys=True, separators=(",", ":"))`."""
    record = {
        FIELD_OVERLAY_KIND: KIND_REPLACE,
        FIELD_OVERLAY_PATH: path,
        FIELD_OVERLAY_REPLACEMENT: replacement,
        FIELD_OVERLAY_TEXT: text,
    }
    compact = json.dumps(obj=record, sort_keys=True, separators=OVERLAY_JSON_SEPARATORS)
    return LINE_SEPARATOR.join((WORD_OVERLAY, path, compact))


def printed_overlay_lines(
    *, outcome: Outcome, settings_lines: Sequence[str], expectations: Mapping[str, Expect]
) -> List[str]:
    """What `adopt` printed after its settings lines and its class lines (D9)."""
    return outcome.lines()[len(settings_lines) + len(expectations) :]


#: Two `project` hooks of a Claude-only adoption project, each the target's but for the shebang, which the project
#: replaced alike in both. The two shebangs share the prefix `#!/` and the suffix `sh`, and `#!/bin/sh` holds no white
#: space, so D10 step 2's boundaries, moved outward to the line's edges, make the pair the two whole lines; unmoved, the
#: pair would be `bin/` for `usr/bin/env ba` (W4-M7). Each hook's reference is the target's content, which shares its
#: second line; no other `project` hook of that project replaced its shebang. Then the same replacement in one hook
#: alone.
SHEBANG_HOOKS: Tuple[str, ...] = (fx.ADOPTION_EDITED_HOOK_TARGET, fx.ADOPTION_SIDE_HOOK_TARGET)
SHARED_SHEBANG_FILES: Mapping[str, bytes] = MappingProxyType(
    {path: with_project_shebang(content=TARGET_CONTENT[path]) for path in SHEBANG_HOOKS}
)
ONE_SHEBANG_FILES: Mapping[str, bytes] = MappingProxyType(
    {fx.ADOPTION_EDITED_HOOK_TARGET: SHARED_SHEBANG_FILES[fx.ADOPTION_EDITED_HOOK_TARGET]}
)
SHARED_SHEBANG_OVERLAYS: Tuple[str, ...] = tuple(
    overlay_line(path=path, text=SHEBANG, replacement=PROJECT_SHEBANG) for path in sorted(SHEBANG_HOOKS)
)
NO_OVERLAY_LINES: Tuple[str, ...] = ()


def test_adopt_proposes_recurring_overlays(tmp_path: Path) -> None:
    """Issue #169 AC-4, D9, D10: in a Claude-only project whose edited and side hooks are the target's but for the
    shebang `#!/usr/bin/env bash`, `adopt` records both `project` as D4's table says and prints, after the class lines,
    one `overlay` line for each, sorted by path: `overlay`, a TAB, the path, a TAB and `{"kind":"replace","path":<path>,
    "replacement":"#!/usr/bin/env bash","text":"#!/bin/sh"}`. With that shebang in the edited hook alone it prints no
    `overlay` line. Neither lock holds an `overlays` member."""
    heads = {path: first_line(content=TARGET_CONTENT[path]) for path in SHEBANG_HOOKS}
    heads.update({path: first_line(content=CLAUDE_PROJECT[path]) for path in UNMARKED_PROJECT_HOOKS})
    heads.update({path: first_line(content=data) for path, data in SHARED_SHEBANG_FILES.items()})
    shebangs = {SHEBANG.encode(encoding=TEXT_ENCODING), PROJECT_SHEBANG.encode(encoding=TEXT_ENCODING)}
    wrong = {path: head for path, head in heads.items() if head not in shebangs}
    assert wrong == {}, f"the fixtures do not give this row's premise, a shebang first line: {wrong}"
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    shared = adoption_project(tmp_path=tmp_path, name="shared-shebang", trees=CLAUDE_ONLY, files=SHARED_SHEBANG_FILES)
    single = adoption_project(tmp_path=tmp_path, name="one-shebang", trees=CLAUDE_ONLY, files=ONE_SHEBANG_FILES)
    cases = ((shared, SHARED_SHEBANG_OVERLAYS), (single, NO_OVERLAY_LINES))
    expectations = expectations_for(trees=CLAUDE_ONLY)
    failures: Dict[str, List[str]] = {}
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        lines = recorded_settings_lines(engine=engine)
        for project, overlays in cases:
            run = run_adopt(engine=engine, project=project, tag=fx.ADOPTION_TARGET_TAG, source=framework.url)
            problems = adopt_failures(
                run=run,
                expectations=expectations,
                tag=fx.ADOPTION_TARGET_TAG,
                groups=NO_GROUP,
                settings_lines=lines,
                writes=WRITES_WITH_SETTINGS,
                secrets=framework_secrets(framework=framework),
            )
            printed = printed_overlay_lines(outcome=run.outcome, settings_lines=lines, expectations=expectations)
            if printed != list(overlays):
                problems.extend(
                    (f"adopt printed the overlay lines {printed}, not {list(overlays)}", run.outcome.text())
                )
            document, _ = lock_document(data=run.after.get(LOCK_PATH))
            if document is not None and FIELD_OVERLAYS in document:
                problems.append(
                    f"the lock holds {FIELD_OVERLAYS} {document[FIELD_OVERLAYS]!r}, which adopt never writes"
                )
            if problems:
                failures[project.root.name] = problems
    assert failures == {}, "adopt's proposed overlays (AC-4, D9, D10):\n" + json.dumps(obj=failures, indent=JSON_INDENT)


# --- AC-4: the proposed overlays as a property (§ Correctness Properties "AC-4") ------------------------------------
NAME_PROPOSED_OVERLAYS = "proposed_overlays"
#: D10's inputs, as task 4.1 fixes them: each `project` path's file, its candidates' contents and its target content.
PROPOSED_OVERLAYS_KEYWORDS: Tuple[str, ...] = ("files", "candidates", "targets")
OVERLAYS_MODULE = "overlays"
RELEASE_MODULE = "release"
NAME_OVERLAY = "Overlay"
NAME_OVERLAY_PROBLEMS = "overlay_problems"
NAME_OVERLAID = "overlaid"
NAME_RELEASE_FILE = "ReleaseFile"
OVERLAYS_NAMES: Tuple[str, ...] = (NAME_OVERLAY, NAME_OVERLAY_PROBLEMS, NAME_OVERLAID)
PROPERTY_EXAMPLES = 100
SLOT_COUNT_MIN = 2
SLOT_COUNT_MAX = 6
PATH_COUNT_MIN = 2
PATH_COUNT_MAX = 4
#: How many paths make a pair recur (D10 step 3), and the parts a line splits into around one occurrence of a text.
RECURRING = 2
AROUND_ONE_OCCURRENCE = 2
#: The replacements a file draws for a slot: few, so that two files often draw the same one.
REPLACEMENT_NAMES: Tuple[str, ...] = ("a", "b")
#: A line of the reference that every file and every target keeps and that holds no token, so that the lines of the
#: slots between them align one with one.
ANCHOR_LINE = "anchor {index:02d}, which every version keeps"
#: A line a file may replace and a target may lack: its token between words every version keeps.
SLOT_LINE = "slot {index:02d} = {token} ;"
#: Both tokens open with `value-`, so a slot line and its replacement share a prefix that runs into the token: only
#: D10 step 2's boundary, moved outward to the white space before the token, gives the whole tokens `pair_of` reads.
REFERENCE_TOKEN = "value-{index:02d}"
REPLACEMENT_TOKEN = "value-{name}"
PROPERTY_PATH = f"{fx.GITHOOKS_TARGET}project-{{index}}"
PROPERTY_SOURCE = f"{fx.GITHOOKS_PREFIX}project"
#: A proposal as the property names it: its path, the slot its pair replaces and the replacement's name.
ProposalKey = Tuple[str, int, str]


def reference_token(*, index: int) -> str:
    return REFERENCE_TOKEN.format(index=index)


def replacement_token(*, name: str) -> str:
    return REPLACEMENT_TOKEN.format(name=name)


def slot_line(*, index: int, token: str) -> str:
    return SLOT_LINE.format(index=index, token=token)


#: Each token back to its slot or its replacement's name.
REFERENCE_INDEXES: Mapping[str, int] = MappingProxyType(
    {reference_token(index=index): index for index in range(SLOT_COUNT_MAX)}
)
REPLACEMENT_BY_TOKEN: Mapping[str, str] = MappingProxyType(
    {replacement_token(name=name): name for name in REPLACEMENT_NAMES}
)


def slotted_content(*, tokens: Sequence[Optional[str]]) -> bytes:
    """An anchor line, then for each slot its line with its token (none for None) and the next anchor, LF only."""
    lines: List[str] = []
    for index, token in enumerate(tokens):
        lines.append(ANCHOR_LINE.format(index=index))
        if token is not None:
            lines.append(slot_line(index=index, token=token))
    lines.append(ANCHOR_LINE.format(index=len(tokens)))
    return "".join(f"{line}{LINE_FEED}" for line in lines).encode(encoding=TEXT_ENCODING)


@dataclass(frozen=True)
class OverlayCase:
    """One draw of § Correctness Properties "AC-4": a reference of `slots` slot lines between anchor lines; for each
    `project` path, by position, the replacement name it drew for each slot (None: the reference's line) in `replaced`,
    and whether its target content keeps each slot's reference line (`kept`) or lacks it. Each path's one candidate is
    the reference.

    Which of its target content and the reference a path's reference is (D10 step 1) depends on line ratios, so the
    property bounds the proposals from both sides: `allowed` is what any reference gives at most, a slot a path replaced
    and its target keeps whose pair two or more paths drew; `required` is what every reference gives, such a slot whose
    pair two or more paths drew beside a target content that keeps it, since a kept slot line is the same in either."""

    slots: int
    replaced: Tuple[Tuple[Optional[str], ...], ...]
    kept: Tuple[Tuple[bool, ...], ...]

    def paths(self) -> List[str]:
        return [PROPERTY_PATH.format(index=position) for position in range(len(self.replaced))]

    def reference(self) -> bytes:
        return slotted_content(tokens=[reference_token(index=index) for index in range(self.slots)])

    def file_at(self, *, position: int) -> bytes:
        """The file of the path at `position`: the reference with each slot it drew a replacement for replaced."""
        tokens = [
            reference_token(index=index) if name is None else replacement_token(name=name)
            for index, name in enumerate(self.replaced[position])
        ]
        return slotted_content(tokens=tokens)

    def target_at(self, *, position: int) -> bytes:
        """The target content of the path at `position`: the reference without each slot line it does not keep."""
        tokens = [reference_token(index=index) if keep else None for index, keep in enumerate(self.kept[position])]
        return slotted_content(tokens=tokens)

    def files(self) -> Dict[str, bytes]:
        return {path: self.file_at(position=position) for position, path in enumerate(self.paths())}

    def candidates(self) -> Dict[str, Tuple[bytes, ...]]:
        return {path: (self.reference(),) for path in self.paths()}

    def targets(self) -> Dict[str, bytes]:
        return {path: self.target_at(position=position) for position, path in enumerate(self.paths())}

    def holders(self, *, index: int, name: str, kept: bool) -> int:
        """How many paths replaced the slot `index` with `name`, counting with `kept` only those whose target keeps
        it."""
        return len(
            [
                position
                for position, row in enumerate(self.replaced)
                if row[index] == name and (self.kept[position][index] or not kept)
            ]
        )

    def drawn(self) -> List[ProposalKey]:
        """Each slot a path replaced and its target keeps: its path, the slot and the replacement's name."""
        return [
            (path, index, name)
            for position, path in enumerate(self.paths())
            for index, name in enumerate(self.replaced[position])
            if name is not None and self.kept[position][index]
        ]

    def allowed(self) -> Set[ProposalKey]:
        return {key for key in self.drawn() if self.holders(index=key[1], name=key[2], kept=False) >= RECURRING}

    def required(self) -> Set[ProposalKey]:
        return {key for key in self.drawn() if self.holders(index=key[1], name=key[2], kept=True) >= RECURRING}

    def pair_of(self, *, text: str, replacement: str) -> Optional[Tuple[int, str]]:
        """The slot and the replacement's name whose tokens `text` and `replacement` are, white space around them
        aside (D10 step 2), when replacing `text` with `replacement` in that slot's reference line gives the replaced
        line; None otherwise."""
        index = REFERENCE_INDEXES.get(text.strip())
        name = REPLACEMENT_BY_TOKEN.get(replacement.strip())
        if index is None or name is None or index >= self.slots:
            return None
        parts = slot_line(index=index, token=reference_token(index=index)).split(sep=text)
        if len(parts) != AROUND_ONE_OCCURRENCE:
            return None
        if f"{parts[0]}{replacement}{parts[1]}" != slot_line(index=index, token=replacement_token(name=name)):
            return None
        return index, name


@st.composite
def overlay_cases(draw: st.DrawFn) -> OverlayCase:
    """§ Correctness Properties "AC-4": sets of `project` files built from a reference by line replacements, and a
    target content per path drawn with or without each replaced line."""
    slots = draw(strategy=st.integers(min_value=SLOT_COUNT_MIN, max_value=SLOT_COUNT_MAX))
    count = draw(strategy=st.integers(min_value=PATH_COUNT_MIN, max_value=PATH_COUNT_MAX))
    choice = st.one_of(st.none(), st.sampled_from(elements=REPLACEMENT_NAMES))
    rows = st.lists(elements=choice, min_size=slots, max_size=slots).map(pack=tuple)
    keeps = st.lists(elements=st.booleans(), min_size=slots, max_size=slots).map(pack=tuple)
    replaced = tuple(draw(strategy=rows) for _ in range(count))
    kept = tuple(draw(strategy=keeps) for _ in range(count))
    return OverlayCase(slots=slots, replaced=replaced, kept=kept)


#: Two paths that drew one pair beside targets that keep its line: both proposed, so no empty answer passes.
RECURRING_CASE = OverlayCase(
    slots=3, replaced=(("a", None, None), ("a", None, "b")), kept=((True, True, True), (True, True, True))
)
#: The pair in one file alone: nothing proposed.
ONE_FILE_CASE = OverlayCase(slots=2, replaced=(("a", None), (None, None)), kept=((True, True), (True, True)))
#: Two paths that drew one pair, the first beside a target that lacks its line: never proposed for the first.
LACKING_TARGET_CASE = OverlayCase(slots=2, replaced=(("a", None), ("a", "b")), kept=((False, True), (True, True)))


def proposal_failures(
    *, case: OverlayCase, proposed: Sequence[Any], overlays_module: ModuleType, release_module: ModuleType
) -> List[str]:
    """Each way the proposals of `case` depart from § Correctness Properties "AC-4": an item that is no `replace`
    overlay of a given path with D7's members, one `overlay_problems` refuses or `overlaid` does not apply to its
    path's target content, one that is no pair of a slot line, one proposed twice, one outside `case.allowed()`, and a
    proposal of `case.required()` missing."""
    targets = case.targets()
    failures: List[str] = []
    found: List[ProposalKey] = []
    for item in proposed:
        where = f"the proposal {item!r}"
        if not isinstance(item, overlays_module.Overlay):
            failures.append(f"{where} is no overlays.Overlay")
            continue
        if item.path not in targets or item.kind != KIND_REPLACE or set(item.members) != OVERLAY_MEMBERS:
            failures.append(f"{where} is no {KIND_REPLACE} overlay of a given path with {sorted(OVERLAY_MEMBERS)}")
            continue
        problems = list(overlays_module.overlay_problems(overlay=item))
        if problems:
            failures.append(f"{where}: overlay_problems gives {problems}")
            continue
        file = release_module.ReleaseFile(
            install_path=item.path, source_path=PROPERTY_SOURCE, content=targets[item.path], executable=False
        )
        if overlays_module.overlaid(files=[file], overlays=[item]).unapplied:
            failures.append(f"{where} does not apply to its path's target content")
        pair = case.pair_of(text=item.members[FIELD_OVERLAY_TEXT], replacement=item.members[FIELD_OVERLAY_REPLACEMENT])
        if pair is None:
            failures.append(f"{where} is not the differing words of a slot line and of its replacement")
            continue
        index, name = pair
        found.append((item.path, index, name))
    failures.extend(f"{key} is proposed twice" for key in sorted({key for key in found if found.count(key) > 1}))
    failures.extend(
        f"{key} is proposed, though fewer than two paths hold its pair or its target content lacks its line"
        for key in sorted(set(found) - case.allowed())
    )
    failures.extend(
        f"{key} is not proposed, though two paths hold its pair beside target contents that hold its line"
        for key in sorted(case.required() - set(found))
    )
    return failures


def test_proposed_overlays_recur_and_apply() -> None:
    """Issue #169 AC-4, D10, § Correctness Properties "AC-4", Hypothesis: for `project` files built from one reference
    by replacing slot lines, each with a target content that holds or lacks each slot line, every item
    `adoption.proposed_overlays(files=..., candidates=..., targets=...)` gives is a `replace` `overlays.Overlay` of a
    given path that `overlay_problems` accepts and `overlaid` applies to that path's target content, its `text` and
    `replacement` the differing words of one slot line and of its replacement; each is proposed once, only for a pair
    two or more paths hold beside a target content that holds its line; and every pair two paths hold beside target
    contents that both hold its line is proposed for each of them."""
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        adoption = engine.module(name=ADOPTION_MODULE, names=(NAME_PROPOSED_OVERLAYS,))
        parameters = inspect.signature(obj=adoption.proposed_overlays).parameters
        missing = [name for name in PROPOSED_OVERLAYS_KEYWORDS if name not in parameters]
        assert missing == [], f"adoption.proposed_overlays takes no parameter {missing} (D10)"
        overlays_module = engine.module(name=OVERLAYS_MODULE, names=OVERLAYS_NAMES)
        release_module = engine.module(name=RELEASE_MODULE, names=(NAME_RELEASE_FILE,))

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(case=overlay_cases())
        @hypothesis.example(case=RECURRING_CASE)
        @hypothesis.example(case=ONE_FILE_CASE)
        @hypothesis.example(case=LACKING_TARGET_CASE)
        def proposals_recur_and_apply(case: OverlayCase) -> None:
            proposed = adoption.proposed_overlays(
                files=case.files(), candidates=case.candidates(), targets=case.targets()
            )
            failures = proposal_failures(
                case=case,
                proposed=list(proposed),
                overlays_module=overlays_module,
                release_module=release_module,
            )
            assert failures == [], f"proposed_overlays of {case} (D10):\n" + "\n".join(failures)

        proposals_recur_and_apply()


# --- AC-4: D10 steps 1 and 2 by example -----------------------------------------------------------------------------
#: The two `project` paths of each example, which hold the same file, candidate and target content, so a pair recurs.
EXAMPLE_PATHS: Tuple[str, ...] = tuple(PROPERTY_PATH.format(index=position) for position in range(RECURRING))
#: A line a file adds after a replaced slot line, so that the `replace` block's two sides differ in line count.
ADDED_LINE = "a line this file added after the slot"
#: A line the target content holds before the slot line and the candidate does not, so that the candidate is closer to
#: the file than the target content is.
TARGET_ONLY_LINE = "a line the target content added before the slot"


def anchor_line(*, index: int) -> str:
    return ANCHOR_LINE.format(index=index)


def reference_slot(*, index: int) -> str:
    """The slot line `index` as the reference holds it."""
    return slot_line(index=index, token=reference_token(index=index))


def replaced_slot(*, index: int, name: str) -> str:
    """The slot line `index` with its token replaced by the replacement `name`."""
    return slot_line(index=index, token=replacement_token(name=name))


def content_of(*, lines: Sequence[str]) -> bytes:
    """`lines`, each with its LF, as UTF-8."""
    return "".join(f"{line}{LINE_FEED}" for line in lines).encode(encoding=TEXT_ENCODING)


class ProposalExample(NamedTuple):
    """One example of `test_proposed_overlays_by_example`: its name, the lines of the file, of the one candidate and of
    the target content each of `EXAMPLE_PATHS` holds, and the `(text, replacement)` pairs proposed for each path."""

    name: str
    file: Tuple[str, ...]
    candidate: Tuple[str, ...]
    target: Tuple[str, ...]
    proposed: Tuple[Tuple[str, str], ...]


#: Two slots, each with its anchors: the reference both examples' files depart from.
TWO_SLOTS: Tuple[str, ...] = (
    anchor_line(index=0),
    reference_slot(index=0),
    anchor_line(index=1),
    reference_slot(index=1),
    anchor_line(index=2),
)
ONE_SLOT: Tuple[str, ...] = (anchor_line(index=0), reference_slot(index=0), anchor_line(index=1))
#: The pair of slot 0 replaced by the replacement `a`, after D10 step 2's boundaries.
SLOT_0_PAIR: Tuple[str, str] = (reference_token(index=0), replacement_token(name=REPLACEMENT_NAMES[0]))
PROPOSAL_EXAMPLES: Tuple[ProposalExample, ...] = (
    # requirements § Residuals, D10 step 2: slot 0 is replaced line for line and proposed; slot 1 is replaced by two
    # lines, its own and `ADDED_LINE`, a difference that changes the number of lines, so its pair is not (W4-M12).
    ProposalExample(
        name="unequal-line-counts",
        file=(
            anchor_line(index=0),
            replaced_slot(index=0, name=REPLACEMENT_NAMES[0]),
            anchor_line(index=1),
            replaced_slot(index=1, name=REPLACEMENT_NAMES[1]),
            ADDED_LINE,
            anchor_line(index=2),
        ),
        candidate=TWO_SLOTS,
        target=TWO_SLOTS,
        proposed=(SLOT_0_PAIR,),
    ),
    # D10 step 1: the candidate and the target content each match the file's two anchor lines, the candidate in three
    # lines and the target content in four, so the candidate's ratio is the higher and it is the reference, against
    # which slot 0 pairs line for line; against the target content, `TARGET_ONLY_LINE` and the slot line form one
    # block of two lines against the file's one, which gives no pair (W4-M13).
    ProposalExample(
        name="a-candidate-as-reference",
        file=(anchor_line(index=0), replaced_slot(index=0, name=REPLACEMENT_NAMES[0]), anchor_line(index=1)),
        candidate=ONE_SLOT,
        target=(anchor_line(index=0), TARGET_ONLY_LINE, reference_slot(index=0), anchor_line(index=1)),
        proposed=(SLOT_0_PAIR,),
    ),
)


def proposal_keys(*, proposed: Sequence[Any], overlays_module: ModuleType) -> List[Tuple[str, ...]]:
    """Each proposal as its path, its kind, its `text` and its `replacement`, sorted; an item that is no
    `overlays.Overlay` with exactly those members as its `repr`."""
    keys: List[Tuple[str, ...]] = []
    for item in proposed:
        if isinstance(item, overlays_module.Overlay) and set(item.members) == OVERLAY_MEMBERS:
            members = item.members
            keys.append((item.path, item.kind, members[FIELD_OVERLAY_TEXT], members[FIELD_OVERLAY_REPLACEMENT]))
        else:
            keys.append((repr(item),))
    return sorted(keys)


@pytest.mark.parametrize(
    argnames="example", argvalues=[pytest.param(example, id=example.name) for example in PROPOSAL_EXAMPLES]
)
def test_proposed_overlays_by_example(example: ProposalExample) -> None:
    """Issue #169 AC-4, D10 steps 1 and 2, requirements § Residuals: for two `project` paths that hold the same file,
    the same one candidate and the same target content, `adoption.proposed_overlays` proposes for each path exactly a
    `replace` overlay of each pair `example.proposed` names: a slot replaced line for line is proposed, one replaced by
    a block of another line count is not, and the reference is the candidate where the candidate's lines are closer to
    the file's than the target content's are."""
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        adoption = engine.module(name=ADOPTION_MODULE, names=(NAME_PROPOSED_OVERLAYS,))
        overlays_module = engine.module(name=OVERLAYS_MODULE, names=OVERLAYS_NAMES)
        proposed = adoption.proposed_overlays(
            files=dict.fromkeys(EXAMPLE_PATHS, content_of(lines=example.file)),
            candidates=dict.fromkeys(EXAMPLE_PATHS, (content_of(lines=example.candidate),)),
            targets=dict.fromkeys(EXAMPLE_PATHS, content_of(lines=example.target)),
        )
        given = proposal_keys(proposed=list(proposed), overlays_module=overlays_module)
    expected = sorted(
        (path, KIND_REPLACE, text, replacement) for path in EXAMPLE_PATHS for text, replacement in example.proposed
    )
    assert given == expected, f"proposed_overlays of the {example.name} example (D10): {given}, not {expected}"


# --- AC-5, D5, D6: the first update from the lock -------------------------------------------------------------------
#: D6 in the Claude-only adoption project without a marker: `plan` names `tool.py` and the shared hook, each unchanged
#: since its adoption, `replace`, and each absent path `add`; it names nothing for the `project` hooks, for the
#: pre-commit hook, equal to the target's, or for the seeded rule the project holds.
FIRST_UPDATE_REPLACED: Tuple[str, ...] = (fx.TOOL_TARGET, fx.ADOPTION_SHARED_HOOK_TARGET)
FIRST_UPDATE_ADDED: Tuple[str, ...] = (fx.HOOKS_TARGET, fx.UTIL_TARGET, fx.ADDED_RULE_TARGET)
FIRST_UPDATE_UNNAMED: Tuple[str, ...] = (fx.PRE_COMMIT_TARGET, fx.HOUSE_RULES_TARGET, *UNMARKED_PROJECT_HOOKS)


def first_update_contents() -> Dict[str, bytes]:
    """Each target path's file after the first `apply`: the target's content where `plan` names it, the project's
    own everywhere else."""
    written = {*FIRST_UPDATE_REPLACED, *FIRST_UPDATE_ADDED}
    return {path: CLAUDE_TARGET[path] if path in written else CLAUDE_PROJECT[path] for path in CLAUDE_TARGET}


def test_first_update_after_adopt_runs_from_the_lock(tmp_path: Path) -> None:
    """Issue #169 AC-5, D5, D6: in a Claude-only adoption project, with what `adopt` wrote committed (PR A), `verify`
    exits 0 and names nothing, since it reads the bases; `plan` at the target names `replace` for `tool.py` and the
    shared hook, `add` for each absent path and nothing for the `project` hooks, the pre-commit hook or the seeded rule;
    `apply` exits 0 and prints nothing, writes those paths with the target's content and leaves every other file as it
    is, and writes a lock without `bases`, every target path at the target's source and digest and its target class,
    the `project` hooks still `project` with `ADOPT_REASON`; then `verify` exits 0 and names nothing."""
    every = sorted((*FIRST_UPDATE_REPLACED, *FIRST_UPDATE_ADDED, *FIRST_UPDATE_UNNAMED))
    assert every == sorted(CLAUDE_TARGET), f"this row's paths {every} are not the target's {sorted(CLAUDE_TARGET)}"
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    project = adoption_project(tmp_path=tmp_path, name="first-update", trees=CLAUDE_ONLY)
    source = framework.url
    tag = fx.ADOPTION_TARGET_TAG
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        document = adopt_and_commit(engine=engine, project=project, framework=framework)
        before = engine.run(root=project.root, arguments=verify_arguments(source=source))
        planned = engine.run(root=project.root, arguments=update_arguments(verb=VERB_PLAN, tag=tag, source=source))
        applied = engine.run(root=project.root, arguments=update_arguments(verb=VERB_APPLY, tag=tag, source=source))
        after = engine.run(root=project.root, arguments=verify_arguments(source=source))
    premise = bases_failures(document=document, expected=UNMARKED_BASES)
    assert premise == [], f"the adoption does not give this row's premise: {premise}"
    named = [
        *(report_line(word=WORD_REPLACE, path=path) for path in FIRST_UPDATE_REPLACED),
        *(report_line(word=WORD_ADD, path=path) for path in FIRST_UPDATE_ADDED),
    ]
    failures = [
        *run_failures(label="verify after adopt", outcome=before, status=EXIT_SUCCESS, lines=()),
        *plan_failures(outcome=planned, named=named, unnamed=FIRST_UPDATE_UNNAMED),
        *run_failures(label="apply", outcome=applied, status=EXIT_SUCCESS, lines=()),
        *content_failures(root=project.root, expected=first_update_contents()),
        *applied_lock_failures(root=project.root, target=CLAUDE_TARGET, owned=UNMARKED_PROJECT_HOOKS),
        *run_failures(label="verify after apply", outcome=after, status=EXIT_SUCCESS, lines=()),
    ]
    assert failures == [], "the first update after adopt (AC-5, D5, D6):\n" + "\n".join(failures)


# --- D5: a framework of the test's own whose based `tool.py` merges (D6 "Inputs") ----------------------------------
MERGE_FRAMEWORK_NAME = "merge-framework"
#: `fx.MERGING_TOOL` as the project words its first line after the adoption, and the clean merge of that copy, its
#: base `fx.MERGING_TOOL` and the target's `fx.MERGING_TOOL_LATER`, which changes the last line only: the project's
#: first line and the target's last line (as `test_framework_installer_commands.py` merges them).
PROJECT_FIRST_TOOL = (
    b'"""The merged file of the merging releases."""\n'
    b"\n"
    b"FIRST = 'as the project words it'\n"
    b"\n"
    b"MIDDLE = 'as the release words it'\n"
    b"\n"
    b"LAST = 'as the release words it'\n"
)
MERGED_TOOL = (
    b'"""The merged file of the merging releases."""\n'
    b"\n"
    b"FIRST = 'as the project words it'\n"
    b"\n"
    b"MIDDLE = 'as the release words it'\n"
    b"\n"
    b"LAST = 'as the later release words it'\n"
)
#: The untagged hook as the project extends it after the adoption.
UNTAGGED_EDITED = fx.ADOPTION_UNTAGGED_HOOK_AT_UNTAGGED + b"echo 'a line the project adds'\n"


def merge_older_files() -> Dict[str, bytes]:
    """The adoption framework's older release with `fx.MERGING_TOOL` at the moved source of `tool.py`."""
    files = dict(fx.ADOPTION_OLDER_RELEASE.files)
    files[fx.MOVED_TOOL_SOURCE] = fx.MERGING_TOOL
    return files


def merge_target_files() -> Dict[str, bytes]:
    """The adoption framework's target with `fx.MERGING_TOOL_LATER` as `tool.py`, whose row is `merged`."""
    files = dict(fx.ADOPTION_TARGET_RELEASE.files)
    files[fx.TOOL_SOURCE] = fx.MERGING_TOOL_LATER
    return files


#: The merge framework's releases on the adoption tags: its older release, the adoption framework's newer one, after
#: which `fx.AdoptionFrameworkFixture` commits the untagged commit and tags the side branch, and its target.
MERGE_RELEASES: Tuple[Any, ...] = (
    fx.Release(
        tag=fx.ADOPTION_OLDER_TAG, files=MappingProxyType(merge_older_files()), executable=fx.EXECUTABLE_SOURCES
    ),
    fx.ADOPTION_NEWER_RELEASE,
    fx.Release(
        tag=fx.ADOPTION_TARGET_TAG, files=MappingProxyType(merge_target_files()), executable=fx.EXECUTABLE_SOURCES
    ),
)
MERGE_TARGET: Mapping[str, bytes] = MappingProxyType({**CLAUDE_TARGET, fx.TOOL_TARGET: fx.MERGING_TOOL_LATER})
#: The merged file's base is the older release's alone, at the moved source, and the target's at its row's source.
MERGE_PREMISES: Mapping[bytes, Sequence[Tuple[str, str]]] = MappingProxyType(
    {
        fx.MERGING_TOOL: ((fx.ADOPTION_OLDER_TAG, fx.MOVED_TOOL_SOURCE),),
        fx.MERGING_TOOL_LATER: ((fx.ADOPTION_TARGET_TAG, fx.TOOL_SOURCE),),
    }
)
MERGE_PROJECT_FILES: Mapping[str, bytes] = MappingProxyType({fx.TOOL_TARGET: fx.MERGING_TOOL})


def make_merge_framework(*, tmp_path: Path) -> Any:
    """`fx.AdoptionFrameworkFixture` of `MERGE_RELEASES` under `tmp_path`, built as `fx.make_adoption_framework` builds
    the adoption framework: the untagged commit after the newer release, the side-branch tag on top of it."""
    fx.assert_git_on_path()
    framework = fx.AdoptionFrameworkFixture(
        root=tmp_path / f"{MERGE_FRAMEWORK_NAME}{fx.WORK_SUFFIX}",
        bare=tmp_path / f"{MERGE_FRAMEWORK_NAME}{fx.BARE_SUFFIX}",
        hooks=fx.no_hooks(tmp_path=tmp_path),
    )
    return framework.build(releases=MERGE_RELEASES)


def test_apply_merges_an_edited_adopted_file_against_its_base(tmp_path: Path) -> None:
    """Issue #169 AC-5, D5, D6: in a Claude-only project of the merge framework whose `tool.py` is the older release's
    several lines, `adopt` bases it on the older tag at its moved source; after the adoption is committed, the project
    rewords its first line and commits; `plan` at the target names it `merge`, and `apply` exits 0 and prints no
    `conflict`, writes `tool.py` as the project's first line with the target's last line, and writes a lock without
    `bases` that records it at the target's source and digest and does not leave it to the merge."""
    premises = premise_failures(premises=MERGE_PREMISES, releases=MERGE_RELEASES)
    assert premises == [], f"the merge framework does not give this row's premises: {premises}"
    framework = make_merge_framework(tmp_path=tmp_path)
    project = adoption_project(tmp_path=tmp_path, name="merge", trees=CLAUDE_ONLY, files=MERGE_PROJECT_FILES)
    source = framework.url
    tag = fx.ADOPTION_TARGET_TAG
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        document = adopt_and_commit(engine=engine, project=project, framework=framework)
        edit_and_commit(project=project, files={fx.TOOL_TARGET: PROJECT_FIRST_TOOL})
        planned = engine.run(root=project.root, arguments=update_arguments(verb=VERB_PLAN, tag=tag, source=source))
        applied = engine.run(root=project.root, arguments=update_arguments(verb=VERB_APPLY, tag=tag, source=source))
    premise = bases_failures(document=document, expected=UNMARKED_BASES)
    if (document.get(FIELD_FILES) or {}).get(fx.TOOL_TARGET) != fx.MOVED_TOOL_SOURCE:
        premise.append(f"adopt recorded {fx.TOOL_TARGET} at {document.get(FIELD_FILES)!r}, not {fx.MOVED_TOOL_SOURCE}")
    assert premise == [], f"the adoption does not give this row's premise: {premise}"
    failures = [
        *plan_failures(outcome=planned, named=(report_line(word=WORD_MERGE, path=fx.TOOL_TARGET),), unnamed=()),
        *run_failures(label="apply", outcome=applied, status=EXIT_SUCCESS, lines=()),
        *content_failures(root=project.root, expected={fx.TOOL_TARGET: MERGED_TOOL}),
        *applied_lock_failures(root=project.root, target=MERGE_TARGET, owned=UNMARKED_PROJECT_HOOKS),
    ]
    assert failures == [], "apply of an edited adopted file (AC-5, D5):\n" + "\n".join(failures)


# --- AC-5, D5: verify reads the bases -------------------------------------------------------------------------------
#: The bases of a dual adoption project whose markers name the untagged commit (task 3.3's D4): `tool.py` on the older
#: tag at its moved source, the shared hook and the Kiro guide, under the Kiro rewrite, on the newer tag, and the
#: untagged hook on the Claude marker.
DUAL_MARKED_BASES: Mapping[str, str] = MappingProxyType({**MARKED_BASES, fx.GUIDE_TARGET: fx.ADOPTION_NEWER_TAG})
#: What `verify` names in that project: the tolerant agent left to the merge, no drift.
DUAL_VERIFY_LINES: Tuple[str, ...] = (report_line(word=LEFT_TO_MERGE, path=fx.AGENT_TARGET),)


def test_verify_reads_the_bases(tmp_path: Path) -> None:
    """Issue #169 AC-5, D5: in a dual adoption project whose markers name the untagged commit, with what `adopt` wrote
    committed, `verify` exits 0 and prints only `left to merge` for the tolerant agent: each based path, a tag base at
    a moved source path, a tag base under the Kiro rewrite and a marker base, is read at its base, so none is
    `release differs`; `verify --offline` prints the same line (`check_offline` unchanged)."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    project = adoption_project(
        tmp_path=tmp_path, name="verify-bases", trees=DUAL, marker_commit=framework.untagged_commit
    )
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        document = adopt_and_commit(engine=engine, project=project, framework=framework)
        online = engine.run(root=project.root, arguments=verify_arguments(source=framework.url))
        offline = engine.run(root=project.root, arguments=verify_arguments(offline=True))
    premise = bases_failures(document=document, expected=DUAL_MARKED_BASES)
    assert premise == [], f"the adoption does not give this row's premise: {premise}"
    failures = [
        *run_failures(label="verify", outcome=online, status=EXIT_SUCCESS, lines=DUAL_VERIFY_LINES),
        *run_failures(label="verify --offline", outcome=offline, status=EXIT_SUCCESS, lines=DUAL_VERIFY_LINES),
    ]
    assert failures == [], "verify of an adopted lock (AC-5, D5):\n" + "\n".join(failures)


# --- D5: a base that cannot be read ---------------------------------------------------------------------------------


def test_unreadable_base_is_a_conflict_and_release_differs(tmp_path: Path) -> None:
    """Issue #169 D5: in a Claude-only project of the merge framework whose Claude marker names the untagged commit,
    `adopt` bases `tool.py` on the older tag and the untagged hook on that marker; after the adoption is committed, the
    project rewords `tool.py`'s first line, extends the untagged hook and moves its marker to the side-branch commit,
    which the target does not contain, and commits. `verify` then exits 20 and prints only `release differs` for the
    untagged hook, whose base does not read; `plan` names both `merge`; `apply` exits 0 and prints only `conflict` for
    the untagged hook, which it leaves as the project wrote it and records in `left_to_merge`, while it merges
    `tool.py` against its base, and writes a lock without `bases`."""
    premises = premise_failures(premises=MERGE_PREMISES, releases=MERGE_RELEASES)
    assert premises == [], f"the merge framework does not give this row's premises: {premises}"
    framework = make_merge_framework(tmp_path=tmp_path)
    project = adoption_project(
        tmp_path=tmp_path,
        name="unreadable-base",
        trees=CLAUDE_ONLY,
        marker_commit=framework.untagged_commit,
        files=MERGE_PROJECT_FILES,
    )
    untagged = fx.ADOPTION_UNTAGGED_HOOK_TARGET
    edits = {
        fx.TOOL_TARGET: PROJECT_FIRST_TOOL,
        untagged: UNTAGGED_EDITED,
        CLAUDE_MARKER: fx.adoption_marker(commit=framework.commits[fx.ADOPTION_SIDE_TAG]),
    }
    source = framework.url
    tag = fx.ADOPTION_TARGET_TAG
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        document = adopt_and_commit(engine=engine, project=project, framework=framework)
        edit_and_commit(project=project, files=edits)
        verified = engine.run(root=project.root, arguments=verify_arguments(source=source))
        planned = engine.run(root=project.root, arguments=update_arguments(verb=VERB_PLAN, tag=tag, source=source))
        applied = engine.run(root=project.root, arguments=update_arguments(verb=VERB_APPLY, tag=tag, source=source))
    premise = bases_failures(document=document, expected=MARKED_BASES)
    assert premise == [], f"the adoption does not give this row's premise: {premise}"
    merges = tuple(report_line(word=WORD_MERGE, path=path) for path in (fx.TOOL_TARGET, untagged))
    failures = [
        *run_failures(
            label="verify",
            outcome=verified,
            status=EXIT_DRIFT,
            lines=(report_line(word=WORD_RELEASE_DIFFERS, path=untagged),),
        ),
        *plan_failures(outcome=planned, named=merges, unnamed=()),
        *run_failures(
            label="apply", outcome=applied, status=EXIT_SUCCESS, lines=(report_line(word=WORD_CONFLICT, path=untagged),)
        ),
        *content_failures(root=project.root, expected={fx.TOOL_TARGET: MERGED_TOOL, untagged: UNTAGGED_EDITED}),
        *applied_lock_failures(
            root=project.root, target=MERGE_TARGET, owned=MARKED_PROJECT_HOOKS, conflicts=(untagged,)
        ),
    ]
    assert failures == [], "an unreadable base (D5):\n" + "\n".join(failures)


# --- D6: own drops a base -------------------------------------------------------------------------------------------
#: The paths `own` records `project` in turn, each with its reason: a marker-based path, a tag-based one and the
#: pre-commit hook, which has no base.
OWN_STEPS: Tuple[Tuple[str, str], ...] = (
    (fx.ADOPTION_UNTAGGED_HOOK_TARGET, "the project words its untagged hook its own way"),
    (fx.TOOL_TARGET, "the project words its tool its own way"),
    (fx.PRE_COMMIT_TARGET, "the project words its pre-commit hook its own way"),
)


def owned_document(*, document: Mapping[str, Any], path: str, reason: str) -> Dict[str, Any]:
    """The lock JSON `own <path> --reason <reason>` writes over `document` (D6, #170 D9): `path`'s class `project` and
    its reason `reason`, `path`'s base dropped and every other base kept, `bases` a member only when one is left, and
    every other member as it was."""
    owned = {name: value for name, value in document.items() if name != FIELD_BASES}
    owned[FIELD_CLASSES] = {**(document.get(FIELD_CLASSES) or {}), path: WORD_PROJECT}
    owned[FIELD_REASONS] = {**(document.get(FIELD_REASONS) or {}), path: reason}
    bases = {name: base for name, base in (document.get(FIELD_BASES) or {}).items() if name != path}
    if bases:
        owned[FIELD_BASES] = bases
    return owned


def test_own_drops_the_base(tmp_path: Path) -> None:
    """Issue #169 D6: in a Claude-only adoption project whose Claude marker names the untagged commit, `own` of the
    untagged hook, based on that marker, then of `tool.py`, based on the older tag, then of the pre-commit hook, which
    has no base, each exits 0 and writes the lock JSON with that path `project` with its reason, its base dropped and
    every other base kept, the checksum file unchanged; `verify --offline` then exits 0 and names nothing."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    project = adoption_project(
        tmp_path=tmp_path, name="own-bases", trees=CLAUDE_ONLY, marker_commit=framework.untagged_commit
    )
    failures: List[str] = []
    with pytest.MonkeyPatch.context() as patch:
        engine = load_adoption_engine(patch=patch)
        adopted = adopt_and_commit(engine=engine, project=project, framework=framework)
        premise = bases_failures(document=adopted, expected=MARKED_BASES)
        assert premise == [], f"the adoption does not give this row's premise: {premise}"
        for path, reason in OWN_STEPS:
            before, _ = lock_document(data=file_bytes(root=project.root, path=LOCK_PATH))
            assert before is not None, f"{LOCK_PATH} is not a JSON object before own {path}"
            checksums = file_bytes(root=project.root, path=CHECKSUM_PATH)
            outcome = engine.run(root=project.root, arguments=own_arguments(path=path, reason=reason))
            after, problem = lock_document(data=file_bytes(root=project.root, path=LOCK_PATH))
            expected = owned_document(document=before, path=path, reason=reason)
            problems = [] if outcome.status == EXIT_SUCCESS else [f"own exited {outcome.status}, not {EXIT_SUCCESS}"]
            if after != expected:
                problems.append(f"{LOCK_PATH} is {after if after is not None else problem!r}, not {expected!r}")
            if file_bytes(root=project.root, path=CHECKSUM_PATH) != checksums:
                problems.append(f"own changed {CHECKSUM_PATH}")
            if problems:
                failures.extend((f"own {path}:", *problems, outcome.described()))
        verified = engine.run(root=project.root, arguments=verify_arguments(offline=True))
    failures.extend(run_failures(label="verify --offline", outcome=verified, status=EXIT_SUCCESS, lines=()))
    assert failures == [], "own of an adopted lock's paths (D6):\n" + "\n".join(failures)
