"""End-to-end check of the companion repository (issue #174, ``tasks.md`` task 3.2; AC-1.2, AC-1.3, AC-2.1, AC-2.3,
AC-2.4, AC-3.1, AC-3.3, AC-4.1, AC-5.1, AC-6.1 and UB-4; design § End-to-end check and D12), and of the claim gate in
companion mode (issue #186, ``tasks.md`` task 2.7; issue #186 AC-5.1, design C5).

``test/e2e_installer/pytest.ini`` collects this module beside ``e2e_install_mode.py``; the default collection never
does. It follows ``e2e_install_mode.py``: ``src/payload/test/test_framework_update_check_e2e.py`` is loaded by path at
import, under a ``sys.modules`` key of this module's own, for ``run_bounded`` (every child bounded, no inherited
``GIT_`` variable), ``child_environment`` and ``UpdateProject.identity`` (hooks off, a fixed user, no signing, no
newline conversion, ``main``). Every git call of the fixture and of the oracles names its directory with ``-C``, an
absolute path inside the world, and reads an empty ``core.excludesFile`` (``FixtureGit``, ``EXCLUDES_SETTING``);
nothing is written into a repository before ``FixtureGit.assert_own_repository`` or ``assert_own_bare`` proves it its
own. Every script runs as a ``sys.executable`` child whose working directory is the checkout it acts on; no framework
module is imported. Everything is local: both remotes are bare repositories under pytest's temporary directory, so no
forge is called, and the credential file holds ``github_wrapper.PLACEHOLDER``, which the wrapper refuses before any
request, so no token exists; no session, no variable of this process's environment, no human step.

The scripts' git keeps the host's configuration, so each companion checkout gets, by ``git config`` in that checkout,
``user.name``, ``user.email``, ``commit.gpgSign false`` and ``core.hooksPath`` naming an empty directory (design
§ Testing strategy), and, so that the scripts' git reads the checkout as the fixture's git reads it, ``core.autocrlf
false`` and ``core.excludesFile`` naming the empty file. A row reads a commit from git's objects (``git cat-file
blob``, byte for byte) and a working tree as the step left it. The oracles are this module's literals, what stage 1
wrote, and what the fixture's git reports; never script code.

The world (``World``), built once per module by the first row that asks for it (``LazyWorld``), and its sequence
(``CompanionSequence``), design § End-to-end check steps 1 to 8:

1. The bare ``target-origin.git``, one commit on ``main`` pushed by ``target-seed``, cloned as ``target``; the bare
   ``companion-origin.git``, empty, cloned as ``target-companion`` beside it.
2. Stage 1 in ``target``: ``set --mode no-commit`` and ``exclude`` by the checkout's ``install_mode.py`` (the staging
   copy setup runs), the entries ``/.claude``, one per copied file under ``scripts/``, ``/config/framework.json``, the
   map, the lessons, the ledger, ``/credentials`` and ``__pycache__/``; ``src/hooks/*.py`` copied to ``.claude/hooks/``
   and the tree of ``src/payload/scripts/`` (no ``__pycache__``) to ``scripts/``; then, by the target's own copies,
   ``framework_settings.py set delivery.host github``, ``marker --line``, ``memory_compile.py ledger add`` and
   ``lesson add``; a map file, the spec ``.claude/specs/feature-a/``, a linked worktree on ``issue-1-a`` holding
   ``.claude/specs/issue-1-a/``, and ``credentials/github-pat.txt``. Every file's bytes are kept (``Product``).
3. ``companion bind --path <target-companion>`` from ``target``; ``companion show`` from ``target`` and from the
   ``issue-1-a`` worktree.
4. A worktree on ``issue-2-b`` from ``origin/main``; ``<target-companion>/.claude/specs/issue-2-b/requirements.md``;
   ``ledger add``, ``lesson add`` and ``framework_settings.py set update.mode off`` from ``target``; ``companion commit
   --spec issue-2-b --target <worktree> --message-file <file outside the target>`` from ``target``.
5. One ``PreToolUse`` event through the launcher from ``target``, as ``e2e_framework_root.py`` step 3 starts it: the
   args of the block the companion's ``.claude/hooks/hooks.py registration`` prints, ``CLAUDE_PROJECT_DIR`` the target
   in the child's environment only, a Bash payload of ``git worktree add ../x -b issue-7-x``. The bind left the target
   in companion mode, so the claim gate runs its one claim check whatever claims place the mode record holds (issue
   #186 AC-5.1, design C5): the companion's ``scripts/github_wrapper.py issue claim-check 7`` in the target, which
   refuses the placeholder credential the bind moved into the companion with exit 2 before any request
   (``github_wrapper._load_token``). That is no verdict: the gate exits 0 with its no-verdict note and logs a
   ``NO_VERDICT`` line for ``issue=7`` under the companion's agent state.
6. In the ``issue-2-b`` worktree a code file, ``.claude/specs/issue-2-b/stray.md`` and ``docs/findings-ledger.md``;
   ``git add --all``, a commit, a push of ``issue-2-b``; ``git log --branches --name-only`` of ``target-origin.git``.
7. ``target-b`` cloned from ``target-origin.git``, ``target-b-companion`` from ``companion-origin.git``; stage 1 in
   ``target-b`` without the work products and without ``credentials/``; ``companion bind`` from ``target-b``; a spec
   ``issue-3-c`` in ``target-b-companion``, ``ledger add`` and ``companion commit --spec issue-3-c`` from ``target-b``;
   then ``ledger add`` and ``companion commit`` from ``target``.
8. ``git status --porcelain --untracked-files=all`` of ``target``, its two worktrees, ``target-b`` and both companion
   checkouts.

A failed fixture git call, a failed stage-1 command or a failed bind (steps 3 and 7) stops the sequence: the failure
is recorded, and every row that reads a later step reports that the sequence stopped and why. Every other command is
recorded and judged by its row.

What step 3 asks of ``companion bind`` (design D5, D6): run as ``python scripts/install_mode.py companion bind --path
<checkout>`` from the target's main checkout, it exits 0 and prints, one per line and in any order, ``moved <path>``
for each moved file of the main checkout and ``moved .claude/specs/<name>`` for each moved spec directory (each path
relative to the top of its checkout), ``copied <path>`` for each runtime file copied, ``committed <commit>`` (the
companion's new ``HEAD``), ``pushed main`` and ``bound <checkout>``, the checkout resolved with forward slashes as
``companion show`` prints it; the record ``framework-root.json`` in the target's git common directory is
``{"root": <checkout>}``; the commit is titled ``Hold the work products of <target origin URL>``. Step 7 asks that a
bind with nothing to move or copy exits 0, prints ``bound <checkout>`` and no ``moved`` or ``copied`` line, and makes
no commit.

Rows:

* ``test_stage_one_hides_every_work_product_in_the_target`` (steps 1, 2; AC-6.1).
* ``test_the_bind_moves_the_work_products_into_the_companion`` (step 3; AC-1.2, AC-1.3, AC-3.1, AC-4.1, AC-5.1).
* ``test_bound_work_is_written_and_committed_in_the_companion`` (step 4; AC-2.1, AC-2.3, AC-3.1, AC-4.1).
* ``test_a_gate_started_from_the_target_logs_under_the_companion`` (step 5; AC-2.1, issue #186 AC-5.1).
* ``test_no_target_branch_carries_a_work_product`` (step 6; AC-3.3, UB-4).
* ``test_a_teammate_binds_a_second_checkout_and_both_contributions_merge`` (step 7; AC-3.1, AC-4.1).
* ``test_every_checkout_is_clean_after_the_work`` (step 8; AC-2.4).

Before task 3.3 ``install_mode.py`` has no ``companion bind``: step 3 exits with argparse's usage status, 2, and
stops the sequence; the stage-1 row passes and every other row fails on its assertions.

Run: ``python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`` (CI's ``installer-e2e`` job, on
Ubuntu and Windows). Needs git on PATH; no network.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Dict, List, Mapping, Optional, Sequence, Set, Tuple

import pytest

# --- The helper module, loaded by path ------------------------------------------------------------------------------
CHECKOUT = Path(__file__).resolve().parents[2]
PAYLOAD = CHECKOUT / "src" / "payload"
SCRIPTS_SOURCE = PAYLOAD / "scripts"
HOOKS_SOURCE = CHECKOUT / "src" / "hooks"
UPDATE_E2E_PATH = PAYLOAD / "test" / "test_framework_update_check_e2e.py"
#: The `sys.modules` key of the update check's end-to-end module, distinct from the name a collection would give it
#: and from the keys the installer's, the install mode's and the framework root's checks load it under.
UPDATE_E2E_MODULE = "framework_update_check_e2e_for_the_companion_e2e"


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

# --- The scripts and the runtime the stage-1 install copies (design § End-to-end check, step 2) ---------------------
SCRIPT_NAME = "install_mode.py"
#: The checkout's script, which stands in for the staging copy setup runs before anything is installed.
SCRIPT_SOURCE = SCRIPTS_SOURCE / SCRIPT_NAME
SETTINGS_SCRIPT_NAME = "framework_settings.py"
MEMORY_SCRIPT_NAME = "memory_compile.py"
DISPATCHER_NAME = "hooks.py"
PYTHON_PATTERN = "*.py"
EVERY_PATH_PATTERN = "*"
PYCACHE_DIR_NAME = "__pycache__"
MISSING_SOURCE = "{path} is not a file: the stage-1 install is copied from this checkout's sources"

# --- The command lines (design D5; memory_compile.py and framework_settings.py) -------------------------------------
VERB_SET = "set"
VERB_EXCLUDE = "exclude"
VERB_MARKER = "marker"
VERB_COMPANION = "companion"
VERB_BIND = "bind"
VERB_SHOW = "show"
VERB_COMMIT = "commit"
OPTION_MODE = "--mode"
OPTION_LINE = "--line"
OPTION_PATH = "--path"
OPTION_SPEC = "--spec"
OPTION_TARGET = "--target"
OPTION_MESSAGE_FILE = "--message-file"
MODE_NO_COMMIT = "no-commit"
SETTINGS_SET = "set"
KEY_DELIVERY_HOST = "delivery.host"
HOST_GITHUB = "github"
KEY_UPDATE_MODE = "update.mode"
UPDATE_OFF = "off"
LEDGER_ADD: Tuple[str, ...] = ("ledger", "add")
LESSON_ADD: Tuple[str, ...] = ("lesson", "add")
OPTION_SUBJECT = "--subject"
OPTION_FINDING = "--finding"
OPTION_EVIDENCE = "--evidence"
OPTION_WHY = "--why"
OPTION_LESSON = "--lesson"
OPTION_ENFORCED_BY = "--enforced-by"
OPTION_SCOPE = "--scope"
EXIT_SUCCESS = 0

# --- Design D5's output lines ---------------------------------------------------------------------------------------
LINE_BOUND = "bound {checkout}"
LINE_COMMITTED = "committed {commit}"
LINE_PUSHED = "pushed {branch}"
LINE_MOVED = "moved {path}"
LINE_COPIED = "copied {path}"
MOVED_PREFIX = "moved "
COPIED_PREFIX = "copied "
COMMITTED_PREFIX = "committed "
#: Design D6 step 5: the bind's commit message, `<target>` as design D8 gives it.
BIND_MESSAGE = "Hold the work products of {target}"

# --- The records (#182 D1, design D3 and D8) ------------------------------------------------------------------------
ROOT_RECORD_NAME = "framework-root.json"
ROOT_MEMBER = "root"
TARGET_RECORD_NAME = "target.json"
FIELD_TARGET = "target"
FIELD_REF = "ref"
FIELD_COMMIT = "commit"
FIELD_UPDATE = "update"
FIELD_MODE = "mode"
FIELD_DELIVERY = "delivery"
FIELD_HOST = "host"
HEADS_PREFIX = "refs/heads/"

# --- The paths (requirements Glossary "Work products"; design D1, D6) -----------------------------------------------
CLAUDE_DIR_NAME = ".claude"
HOOKS_RELATIVE = f"{CLAUDE_DIR_NAME}/hooks"
SCRIPTS_DIR_NAME = "scripts"
SCRIPTS_PREFIX = f"{SCRIPTS_DIR_NAME}/"
SPECS_RELATIVE = f"{CLAUDE_DIR_NAME}/specs"
SPECS_PREFIX = f"{SPECS_RELATIVE}/"
MARKER = f"{CLAUDE_DIR_NAME}/FRAMEWORK_COMMIT"
SETTINGS = "config/framework.json"
DELIVERY = "config/delivery.json"
MAP = "docs/forLLMConsumption.md"
LESSONS = "docs/lessons-learned.md"
LEDGER = "docs/findings-ledger.md"
ARCHIVE_PREFIX = "docs/archive/"
CREDENTIALS_DIR_NAME = "credentials"
CREDENTIAL = f"{CREDENTIALS_DIR_NAME}/github-pat.txt"
CREDENTIALS_PREFIX = f"{CREDENTIALS_DIR_NAME}/"
REQUIREMENTS_NAME = "requirements.md"
DESIGN_NAME = "design.md"
STRAY_NAME = "stray.md"
README = "README.md"
CODE_FILE = "src/feature_b.py"
PATH_SEPARATOR = "/"
#: Every work product a target commit must never name (requirements Glossary "Work products").
WORK_PRODUCT_FILES: Tuple[str, ...] = (MARKER, SETTINGS, DELIVERY, MAP, LESSONS, LEDGER)
WORK_PRODUCT_PREFIXES: Tuple[str, ...] = (SPECS_PREFIX, ARCHIVE_PREFIX)
#: The work products stage 1 writes in the target's main checkout, each committed in the companion by the bind.
MAIN_PRODUCTS: Tuple[str, ...] = (MARKER, SETTINGS, MAP, LESSONS, LEDGER)
#: What the bound work writes through `target` (AC-2.1).
BOUND_FILES: Tuple[str, ...] = (LEDGER, LESSONS, SETTINGS)

# --- The stage-1 exclude entries (Rule 8: one entry per path the install and its scripts write) ---------------------
ANCHOR = "/"
CLAUDE_ENTRY = f"{ANCHOR}{CLAUDE_DIR_NAME}"
#: The entries after the scripts' own: the settings, the map, the lessons, the ledger, the credentials and the caches.
TRAILING_ENTRIES: Tuple[str, ...] = (
    f"{ANCHOR}{SETTINGS}",
    f"{ANCHOR}{MAP}",
    f"{ANCHOR}{LESSONS}",
    f"{ANCHOR}{LEDGER}",
    f"{ANCHOR}{CREDENTIALS_DIR_NAME}",
    f"{PYCACHE_DIR_NAME}/",
)
INFO_DIR_NAME = "info"
EXCLUDE_NAME = "exclude"

# --- The specs and the branches -------------------------------------------------------------------------------------
TRUNK = "main"
TRUNK_REF = f"{HEADS_PREFIX}{TRUNK}"
REMOTE_TRUNK = f"origin/{TRUNK}"
SPEC_MAIN = "feature-a"
SPEC_FIRST = "issue-1-a"
SPEC_BOUND = "issue-2-b"
SPEC_TEAMMATE = "issue-3-c"
BRANCH_FIRST = "issue-1-a"
BRANCH_SECOND = "issue-2-b"

# --- The fixture's contents -----------------------------------------------------------------------------------------
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
NUL = "\0"
TAB = "\t"
README_BYTES = b"# The target\n"
MAP_BYTES = b"# Project map\n\nThe map stage 1 wrote in the target.\n"
#: `github_wrapper.PLACEHOLDER` and a line feed: the wrapper refuses it before any request, so no token exists.
CREDENTIAL_BYTES = b"PASTE_YOUR_GITHUB_PAT_HERE\n"
#: The marker's one line, `<sha> <YYYY-MM-DD> <release tag>`; its sha is one repeated digit, so the secret scan
#: passes it (as `MARKER_SHA` of the update check's end-to-end module).
MARKER_LINE = f"{'5' * 40} 2026-12-31 v2026.12.31"
#: The spec files stage 1 writes, by spec.
SPEC_FILES: Mapping[str, Mapping[str, bytes]] = MappingProxyType(
    {
        SPEC_MAIN: MappingProxyType(
            {REQUIREMENTS_NAME: b"# Requirements of feature-a\n", DESIGN_NAME: b"# Design of feature-a\n"}
        ),
        SPEC_FIRST: MappingProxyType({REQUIREMENTS_NAME: b"# Requirements of issue-1-a\n"}),
    }
)
BOUND_SPEC_BYTES = b"# Requirements of issue-2-b\n"
TEAMMATE_SPEC_BYTES = b"# Requirements of issue-3-c\n"
SEED_MESSAGE = "Start the target"
TARGET_COMMIT_MESSAGE = "Add the feature of issue 2"
BOUND_MESSAGE = "Hold the spec of issue-2-b"
TEAMMATE_MESSAGE = "Hold the spec of issue-3-c"
FINAL_MESSAGE = "Hold a ledger row of the target"
BOUND_MESSAGE_FILE = "bound-work.txt"
TEAMMATE_MESSAGE_FILE = "teammate.txt"
FINAL_MESSAGE_FILE = "final.txt"
LEDGER_SUBJECT = "companion"
LEDGER_EVIDENCE = "the companion end-to-end check"
LEDGER_WHY = "a fixture row"
LEDGER_STATUS = "open"
FINDING_STAGE_ONE = "a row written at stage 1 in the target"
FINDING_BOUND = "a row written through the bound clone"
FINDING_TEAMMATE = "a row written through the teammate's clone"
FINDING_FINAL = "a row merged with the teammate's push"
LESSON_STAGE_ONE = "A lesson written at stage 1 in the target."
LESSON_BOUND = "A lesson written through the bound clone."
LESSON_ENFORCED_BY = "none"
LESSON_SCOPE = "companion"
LESSON_LINE = "- Lesson: {lesson}"
#: The files step 6 writes in the `issue-2-b` worktree: a code file and two work-product paths.
TARGET_COMMIT_FILES: Mapping[str, bytes] = MappingProxyType(
    {
        CODE_FILE: b"VALUE = 2\n",
        f"{SPECS_RELATIVE}/{SPEC_BOUND}/{STRAY_NAME}": b"# A stray spec file in the target's worktree\n",
        LEDGER: b"# A stray ledger in the target's worktree\n",
    }
)
#: D1's printable ASCII, space through tilde: a root outside it cannot be held by the root record.
PRINTABLE_FIRST = " "
PRINTABLE_LAST = "~"

# --- The directories ------------------------------------------------------------------------------------------------
WORLD_DIR_NAME = "companion-e2e"
TARGET_ORIGIN_DIR_NAME = "target-origin.git"
SEED_DIR_NAME = "target-seed"
TARGET_DIR_NAME = "target"
COMPANION_ORIGIN_DIR_NAME = "companion-origin.git"
COMPANION_DIR_NAME = "target-companion"
FIRST_WORKTREE_DIR_NAME = "target-issue-1-a"
SECOND_WORKTREE_DIR_NAME = "target-issue-2-b"
TEAMMATE_DIR_NAME = "target-b"
TEAMMATE_COMPANION_DIR_NAME = "target-b-companion"
MESSAGES_DIR_NAME = "messages"
NO_EXCLUDES_NAME = "no-excludes"

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_SUCCESS = 0
COMMAND_FLAG = "-c"
#: Every git call names its directory, absolute and inside the world (`FixtureGit.argv`).
DIRECTORY_FLAG = "-C"
GIT_DIR_NAME = ".git"
HEAD_FILE_NAME = "HEAD"
HEAD_REVISION = "HEAD"
EXCLUDES_SETTING = "core.excludesFile={path}"
ORIGIN = "origin"
INIT: Tuple[str, ...] = ("init", "--quiet", "-b", TRUNK)
INIT_BARE: Tuple[str, ...] = ("init", "--quiet", "--bare", "-b", TRUNK)
CLONE: Tuple[str, ...] = ("clone", "--quiet")
ADD_ALL: Tuple[str, ...] = ("add", "--all")
COMMIT: Tuple[str, ...] = ("commit", "--quiet", "-m")
REMOTE_ADD: Tuple[str, ...] = ("remote", "add", ORIGIN)
PUSH: Tuple[str, ...] = ("push", "--quiet", ORIGIN)
WORKTREE_ADD_BRANCH: Tuple[str, ...] = ("worktree", "add", "--quiet", "-b")
CONFIG = "config"
GET_ORIGIN_URL: Tuple[str, ...] = ("remote", "get-url", ORIGIN)
COMMON_DIR: Tuple[str, ...] = ("rev-parse", "--git-common-dir")
ABSOLUTE_GIT_DIR: Tuple[str, ...] = ("rev-parse", "--absolute-git-dir")
SHOW_TOPLEVEL: Tuple[str, ...] = ("rev-parse", "--show-toplevel")
REV_PARSE_HEAD: Tuple[str, ...] = ("rev-parse", "HEAD")
VERIFY: Tuple[str, ...] = ("rev-parse", "--verify", "--quiet")
LS_FILES: Tuple[str, ...] = ("ls-files", "-z", "--")
#: `<mode> SP <type> SP <object> TAB <path> NUL` per file of the tree (git-scm.com/docs/git-ls-tree).
LS_TREE: Tuple[str, ...] = ("ls-tree", "-r", "-z")
HASH_OBJECTS: Tuple[str, ...] = ("hash-object", "--no-filters", "--")
CAT_BLOB: Tuple[str, ...] = ("cat-file", "blob")
CHANGED_PATHS: Tuple[str, ...] = ("diff-tree", "--no-commit-id", "--name-only", "-r", "-z")
SUBJECT: Tuple[str, ...] = ("log", "-1", "--format=%s")
BRANCH_PATHS: Tuple[str, ...] = ("log", "--branches", "--name-only", "--format=")
IS_ANCESTOR: Tuple[str, ...] = ("merge-base", "--is-ancestor")
#: One line per untracked file, whatever the host's `status.showUntrackedFiles` (git-scm.com/docs/git-status).
STATUS_ALL: Tuple[str, ...] = ("status", "--porcelain", "--untracked-files=all")
#: The committer and the settings of a companion checkout (design § Testing strategy), the last two so the scripts'
#: git converts no line end and reads no global ignore list, as the fixture's git (`UpdateProject.identity`).
FIXTURE_USER = "test"
FIXTURE_EMAIL = "test@example.invalid"
SETTING_FALSE = "false"
KEY_USER_NAME = "user.name"
KEY_USER_EMAIL = "user.email"
KEY_GPG_SIGN = "commit.gpgSign"
KEY_HOOKS_PATH = "core.hooksPath"
KEY_AUTOCRLF = "core.autocrlf"
KEY_EXCLUDES_FILE = "core.excludesFile"

# --- The gate of step 5 (as `e2e_framework_root.py` step 3) ---------------------------------------------------------
REGISTRATION = "registration"
FIELD_HOOKS = "hooks"
FIELD_COMMAND = "command"
FIELD_ARGS = "args"
EVENT_PRE_TOOL_USE = "PreToolUse"
REGISTERED_COMMAND = "python"
PROJECT_DIR_VARIABLE = "CLAUDE_PROJECT_DIR"
FIELD_SESSION_ID = "session_id"
FIELD_CWD = "cwd"
FIELD_EVENT = "hook_event_name"
FIELD_TOOL_NAME = "tool_name"
FIELD_TOOL_INPUT = "tool_input"
FIELD_TOOL_COMMAND = "command"
SESSION_ID = "e2e17400-1111-2222-3333-444455556666"
SHELL_TOOL = "Bash"
ISSUE_NUMBER = 7
WORKTREE_COMMAND = f"git worktree add ../x -b issue-{ISSUE_NUMBER}-x"
CLAIM_GATE = "claim-before-worktree"
#: Issue #186 AC-5.1 (design C5): in the companion mode the bind leaves the target in, the claim gate runs its one
#: claim check, the companion's wrapper; the wrapper refuses the placeholder credential (`github_wrapper._load_token`)
#: with `github_wrapper.EXIT_REFUSED` before any request, which is no verdict: the gate allows, says so on standard
#: error and logs `NO_VERDICT` with the detail `issue=<N> claim-check exited <status>: …` (`gate_claim._no_verdict`).
NO_VERDICT = "NO_VERDICT"
WRAPPER_REFUSED = 2
ISSUE_DETAIL = f"issue={ISSUE_NUMBER}"
NO_VERDICT_DETAIL = f"{ISSUE_DETAIL} claim-check exited {WRAPPER_REFUSED}:"
NO_VERDICT_NOTICE = f"{CLAIM_GATE}: no verdict for issue #{ISSUE_NUMBER}"
#: The hook decision log under a framework root (`hooklib.decision_log`): one `<date>.log` per UTC day, each line the
#: stamp, the gate, the decision and the detail, TAB-separated.
DECISIONS_RELATIVE = f"{CLAUDE_DIR_NAME}/agent-state/issue-work-orchestrator/.hook-decisions"
DECISION_LOG_PATTERN = "*.log"
DECISION_FIELDS = 4
GATE_FIELD = 1
DECISION_FIELD = 2
DETAIL_FIELD = 3

# --- The steps the sequence records ---------------------------------------------------------------------------------
STEP_SET = "set --mode no-commit in target"
STEP_EXCLUDE = "exclude in target"
STEP_DELIVERY = "framework_settings.py set delivery.host github in target"
STEP_MARKER = "marker --line in target"
STEP_LEDGER = "ledger add in target at stage 1"
STEP_LESSON = "lesson add in target at stage 1"
STAGE_ONE_STEPS: Tuple[str, ...] = (STEP_SET, STEP_EXCLUDE, STEP_DELIVERY, STEP_MARKER, STEP_LEDGER, STEP_LESSON)
STEP_BIND = "companion bind --path <target-companion> from target"
STEP_SHOW_TARGET = "companion show from target"
STEP_SHOW_WORKTREE = "companion show from target's issue-1-a worktree"
STEP_BOUND_LEDGER = "ledger add from the bound target"
STEP_BOUND_LESSON = "lesson add from the bound target"
STEP_BOUND_SETTINGS = "framework_settings.py set update.mode off from the bound target"
BOUND_WRITES: Tuple[str, ...] = (STEP_BOUND_LEDGER, STEP_BOUND_LESSON, STEP_BOUND_SETTINGS)
STEP_BOUND_COMMIT = "companion commit --spec issue-2-b --target <issue-2-b worktree> from target"
STEP_REGISTRATION = "registration of the companion's dispatcher"
STEP_GATE = "a PreToolUse event through the launcher from target"
STEP_TEAMMATE_SET = "set --mode no-commit in target-b"
STEP_TEAMMATE_EXCLUDE = "exclude in target-b"
STEP_TEAMMATE_BIND = "companion bind --path <target-b-companion> from target-b"
STEP_TEAMMATE_LEDGER = "ledger add from target-b"
STEP_TEAMMATE_COMMIT = "companion commit --spec issue-3-c from target-b"
STEP_FINAL_LEDGER = "ledger add from target after target-b's push"
STEP_FINAL_COMMIT = "companion commit from target after target-b's push"

# --- The commits the sequence records -------------------------------------------------------------------------------
HEAD_TARGET = "the target's HEAD at stage 1"
HEAD_FIRST = "the issue-1-a worktree's HEAD"
HEAD_BIND = "the companion's HEAD after the bind"
TIP_BIND = "companion-origin.git's main after the bind"
HEAD_SECOND = "the issue-2-b worktree's HEAD"
HEAD_BOUND = "the companion's HEAD after the bound work's commit"
TIP_BOUND = "companion-origin.git's main after the bound work's commit"
HEAD_TEAMMATE_TARGET = "target-b's HEAD"
HEAD_TEAMMATE_BEFORE = "target-b-companion's HEAD before its bind"
HEAD_TEAMMATE_BOUND = "target-b-companion's HEAD after its bind"
HEAD_TEAMMATE_COMMIT = "target-b-companion's HEAD after its commit"
HEAD_FINAL = "the companion's HEAD after the last commit"
TIP_FINAL = "companion-origin.git's main after the last commit"

# --- The checkouts --------------------------------------------------------------------------------------------------
PLACE_TARGET = "target"
PLACE_FIRST = "target's issue-1-a worktree"
PLACE_SECOND = "target's issue-2-b worktree"
PLACE_TEAMMATE = "target-b"
PLACE_COMPANION = "target-companion"
PLACE_TEAMMATE_COMPANION = "target-b-companion"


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


def run_step(
    *,
    argv: Sequence[str],
    cwd: Path,
    stdin_text: str = update_e2e.NO_INPUT,
    timeout_seconds: float = update_e2e.CHILD_TIMEOUT_SECONDS,
) -> Step:
    """`argv` from `cwd`, `stdin_text` on its standard input, through `run_bounded` of the update check's end-to-end
    module."""
    completed = update_e2e.run_bounded(argv=list(argv), cwd=cwd, stdin_text=stdin_text, timeout_seconds=timeout_seconds)
    return Step(argv=tuple(argv), cwd=cwd, status=completed.returncode, output=completed.stdout, log=completed.stderr)


def write_bytes(*, path: Path, data: bytes) -> None:
    """Write `data` byte for byte, creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def read_optional(*, path: Path) -> Optional[bytes]:
    """The bytes of the file `path`, None when it is not a file."""
    return path.read_bytes() if path.is_file() else None


def text_of(*, data: Optional[bytes]) -> str:
    return (data or b"").decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)


def spec_file(*, slug: str, name: str) -> str:
    return f"{SPECS_RELATIVE}/{slug}/{name}"


def heads_ref(*, branch: str) -> str:
    return f"{HEADS_PREFIX}{branch}"


def installed(*, checkout: Path, name: str) -> Path:
    """The checkout's own copy of the script `name`, which agents run as `python scripts/<name>` there."""
    return checkout / SCRIPTS_DIR_NAME / name


def ledger_row(*, finding: str) -> str:
    """The end of the row `memory_compile.py ledger add` writes for `finding`, after its date cell."""
    return f"| {LEDGER_SUBJECT} | {finding} | {LEDGER_EVIDENCE} | {LEDGER_WHY} | {LEDGER_STATUS} |"


def ledger_arguments(*, finding: str) -> Tuple[str, ...]:
    return (
        *LEDGER_ADD,
        OPTION_SUBJECT,
        LEDGER_SUBJECT,
        OPTION_FINDING,
        finding,
        OPTION_EVIDENCE,
        LEDGER_EVIDENCE,
        OPTION_WHY,
        LEDGER_WHY,
    )


def lesson_arguments(*, lesson: str) -> Tuple[str, ...]:
    return (*LESSON_ADD, OPTION_LESSON, lesson, OPTION_ENFORCED_BY, LESSON_ENFORCED_BY, OPTION_SCOPE, LESSON_SCOPE)


def is_work_product(*, path: str) -> bool:
    """`path`, relative to a target checkout, is a work product (requirements Glossary)."""
    return path in WORK_PRODUCT_FILES or path.startswith(WORK_PRODUCT_PREFIXES)


def json_object(*, data: Optional[bytes]) -> Dict[str, object]:
    """`data` as one UTF-8 JSON object; the empty object where it is none."""
    try:
        document = json.loads(s=text_of(data=data))
    except json.JSONDecodeError:
        return {}
    return document if isinstance(document, dict) else {}


class FixtureGit:
    """Every git call of the fixture and of the oracles: named by `-C` and run from an absolute directory inside the
    world's base, with `UpdateProject.identity`'s options and an empty `core.excludesFile`, through `run_bounded` (or,
    for a blob read byte for byte, a bounded `subprocess.run` with `child_environment`)."""

    def __init__(self, *, base: Path) -> None:
        assert base.is_absolute(), f"the world's base {base} is not an absolute path"
        self.base = base
        self.options = update_e2e.UpdateProject(root=base, client=update_e2e.CLAUDE_CLIENT)
        self.options.no_hooks.mkdir(parents=True, exist_ok=True)
        self.no_excludes = base / NO_EXCLUDES_NAME
        write_bytes(path=self.no_excludes, data=b"")

    def inside(self, *, path: Path) -> bool:
        """`path` is absolute and is the world's base or lies under it."""
        return path.is_absolute() and (path == self.base or self.base in path.parents)

    def argv(self, *, cwd: Path, args: Sequence[str]) -> List[str]:
        assert self.inside(path=cwd), f"git {' '.join(args)} would run in {cwd}, outside the world {self.base}"
        excludes = EXCLUDES_SETTING.format(path=self.no_excludes.as_posix())
        return [GIT_PROGRAM, DIRECTORY_FLAG, str(cwd), *self.options.identity(), COMMAND_FLAG, excludes, *args]

    def attempt(self, *, cwd: Path, args: Sequence[str]) -> Step:
        """One git command whose failure the caller judges."""
        argv = self.argv(cwd=cwd, args=args)
        return run_step(argv=argv, cwd=cwd, timeout_seconds=update_e2e.GIT_TIMEOUT_SECONDS)

    def git(self, *, cwd: Path, args: Sequence[str]) -> str:
        """One git command; a failure is an assertion that names it."""
        step = self.attempt(cwd=cwd, args=args)
        assert step.status == GIT_SUCCESS, f"git {' '.join(args)} failed; {step.described()}"
        return step.output

    def blob(self, *, cwd: Path, revision: str, path: str) -> Optional[bytes]:
        """The bytes of `<revision>:<path>` from git's objects, byte for byte; None where git names no such blob."""
        argv = self.argv(cwd=cwd, args=(*CAT_BLOB, f"{revision}:{path}"))
        try:
            completed = subprocess.run(
                args=argv,
                cwd=str(cwd),
                env=update_e2e.child_environment(),
                capture_output=True,
                stdin=subprocess.DEVNULL,
                timeout=update_e2e.GIT_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired as expired:
            raise AssertionError(f"{argv} did not end within {update_e2e.GIT_TIMEOUT_SECONDS} s") from expired
        return bytes(completed.stdout) if completed.returncode == GIT_SUCCESS else None

    def assert_own_repository(self, *, checkout: Path) -> None:
        """`checkout` lies under the world's base, holds its own `.git` and is the top level git names there, so no
        command run in it can fall back to a repository that encloses it, such as this checkout."""
        assert self.base in checkout.parents, f"{checkout} is not under the world {self.base}"
        assert (checkout / GIT_DIR_NAME).exists(), f"{checkout} holds no {GIT_DIR_NAME} of its own"
        top = Path(self.git(cwd=checkout, args=SHOW_TOPLEVEL).strip())
        assert top.samefile(other_path=checkout), f"{checkout} is not its own repository's top level; git names {top}"

    def assert_own_bare(self, *, path: Path) -> None:
        """`path` lies under the world's base and is a bare repository whose git directory is `path` itself."""
        assert self.base in path.parents, f"{path} is not under the world {self.base}"
        assert (path / HEAD_FILE_NAME).is_file(), f"{path} holds no {HEAD_FILE_NAME}: it is no bare repository"
        named = Path(self.git(cwd=path, args=ABSOLUTE_GIT_DIR).strip())
        assert named.samefile(other_path=path), f"{path} is not its own git directory; git names {named}"

    def common_dir(self, *, cwd: Path) -> Path:
        """What `git rev-parse --git-common-dir` names for `cwd`, resolved; a relative answer is relative to `cwd`."""
        return (cwd / self.git(cwd=cwd, args=COMMON_DIR).strip()).resolve()

    def configure_companion(self, *, checkout: Path) -> None:
        """A companion checkout's own committer, no signing, no hooks (design § Testing strategy), no line-end
        conversion and no global ignore list, by `git config` in that checkout."""
        self.assert_own_repository(checkout=checkout)
        settings = (
            (KEY_USER_NAME, FIXTURE_USER),
            (KEY_USER_EMAIL, FIXTURE_EMAIL),
            (KEY_GPG_SIGN, SETTING_FALSE),
            (KEY_HOOKS_PATH, self.options.no_hooks.as_posix()),
            (KEY_AUTOCRLF, SETTING_FALSE),
            (KEY_EXCLUDES_FILE, self.no_excludes.as_posix()),
        )
        for name, value in settings:
            self.git(cwd=checkout, args=(CONFIG, name, value))


# --- The world ------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Places:
    """Every directory of the world, under its resolved root."""

    root: Path

    @property
    def target_origin(self) -> Path:
        return self.root / TARGET_ORIGIN_DIR_NAME

    @property
    def seed(self) -> Path:
        return self.root / SEED_DIR_NAME

    @property
    def target(self) -> Path:
        return self.root / TARGET_DIR_NAME

    @property
    def companion_origin(self) -> Path:
        return self.root / COMPANION_ORIGIN_DIR_NAME

    @property
    def companion(self) -> Path:
        return self.root / COMPANION_DIR_NAME

    @property
    def first_worktree(self) -> Path:
        return self.root / FIRST_WORKTREE_DIR_NAME

    @property
    def second_worktree(self) -> Path:
        return self.root / SECOND_WORKTREE_DIR_NAME

    @property
    def teammate(self) -> Path:
        return self.root / TEAMMATE_DIR_NAME

    @property
    def teammate_companion(self) -> Path:
        return self.root / TEAMMATE_COMPANION_DIR_NAME

    @property
    def messages(self) -> Path:
        return self.root / MESSAGES_DIR_NAME

    def checkouts(self) -> Tuple[Tuple[str, Path], ...]:
        """Step 8's checkouts, each with its label."""
        return (
            (PLACE_TARGET, self.target),
            (PLACE_FIRST, self.first_worktree),
            (PLACE_SECOND, self.second_worktree),
            (PLACE_TEAMMATE, self.teammate),
            (PLACE_COMPANION, self.companion),
            (PLACE_TEAMMATE_COMPANION, self.teammate_companion),
        )


@dataclass(frozen=True)
class RuntimeFile:
    """One file of the stage-1 runtime: its path relative to the checkout and the source it is copied from."""

    relative: str
    source: Path


def runtime_files() -> Tuple[RuntimeFile, ...]:
    """`src/hooks/*.py` as `.claude/hooks/<name>`, then every file of `src/payload/scripts/` outside `__pycache__` as
    `scripts/<path>`, in sorted order."""
    hooks = [
        RuntimeFile(relative=f"{HOOKS_RELATIVE}/{source.name}", source=source)
        for source in sorted(HOOKS_SOURCE.glob(pattern=PYTHON_PATTERN))
    ]
    scripts = [
        RuntimeFile(relative=f"{SCRIPTS_DIR_NAME}/{source.relative_to(SCRIPTS_SOURCE).as_posix()}", source=source)
        for source in sorted(SCRIPTS_SOURCE.rglob(pattern=EVERY_PATH_PATTERN))
        if source.is_file() and PYCACHE_DIR_NAME not in source.relative_to(SCRIPTS_SOURCE).parts
    ]
    return (*hooks, *scripts)


def exclude_entries(*, runtime: Sequence[RuntimeFile]) -> Tuple[str, ...]:
    """Rule 8's entries for every path stage 1 and its scripts write: `/.claude`, one per copied file under
    `scripts/`, then `TRAILING_ENTRIES`."""
    scripts = tuple(f"{ANCHOR}{item.relative}" for item in runtime if item.relative.startswith(SCRIPTS_PREFIX))
    return (CLAUDE_ENTRY, *scripts, *TRAILING_ENTRIES)


@dataclass(frozen=True)
class Product:
    """One file stage 1 wrote: the checkout it lies in, its path relative to that checkout, its bytes, and whether
    the companion commits it (a machine file it holds ignored)."""

    checkout: Path
    relative: str
    data: bytes
    committed: bool


@dataclass(frozen=True)
class SpecSource:
    """One spec stage 1 wrote: its name, the checkout it lies in, and that checkout's target ref (design D8)."""

    slug: str
    checkout: Path
    ref: str
    commit: str

    @property
    def directory(self) -> str:
        return f"{SPECS_RELATIVE}/{self.slug}"


@dataclass
class World:
    """The built world: its places and its git, the runtime, each step's outcome and each commit it recorded, and what
    each step left in the working trees; the assertions that stopped the sequence."""

    places: Places
    git: FixtureGit
    runtime: Tuple[RuntimeFile, ...]
    steps: Dict[str, Step] = field(default_factory=dict)
    heads: Dict[str, str] = field(default_factory=dict)
    origin_url: Optional[str] = None
    teammate_origin_url: Optional[str] = None
    products: List[Product] = field(default_factory=list)
    specs: List[SpecSource] = field(default_factory=list)
    stage_one_statuses: Dict[str, str] = field(default_factory=dict)
    stage_one_listings: Dict[str, str] = field(default_factory=dict)
    exclude_after_stage_one: Optional[bytes] = None
    record: Optional[bytes] = None
    left_in_target: Optional[List[str]] = None
    companion_credential: Optional[bytes] = None
    credential_listing: Optional[str] = None
    bound_files: Dict[str, Optional[bytes]] = field(default_factory=dict)
    bound_leaks: Optional[List[str]] = None
    decisions: Dict[str, List[str]] = field(default_factory=dict)
    branch_paths: Optional[List[str]] = None
    exclude_after_target_commit: Optional[bytes] = None
    final_statuses: Dict[str, str] = field(default_factory=dict)
    problems: List[str] = field(default_factory=list)


def decision_lines(*, root: Path) -> List[str]:
    """Every line of the hook decision log under `root`'s agent state, oldest file first."""
    directory = root / DECISIONS_RELATIVE
    if not directory.is_dir():
        return []
    return [
        line
        for path in sorted(directory.glob(pattern=DECISION_LOG_PATTERN))
        for line in path.read_text(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).splitlines()
    ]


def pre_tool_use_args(*, step: Step) -> List[str]:
    """The args of the one PreToolUse hook of the block `hooks.py registration` printed."""
    assert step.status == EXIT_SUCCESS, f"the companion's registration fails: {step.described()}"
    try:
        block = json.loads(s=step.output)
    except ValueError as error:
        raise AssertionError(f"the companion's registration prints no JSON ({error}): {step.output!r}") from error
    entries = block.get(FIELD_HOOKS, {}).get(EVENT_PRE_TOOL_USE, []) if isinstance(block, dict) else []
    hooks = [hook for entry in entries for hook in entry.get(FIELD_HOOKS, [])]
    assert len(hooks) == 1, f"the registration holds one {EVENT_PRE_TOOL_USE} hook, not {hooks}"
    hook = hooks[0]
    assert hook.get(FIELD_COMMAND) == REGISTERED_COMMAND, f"the {EVENT_PRE_TOOL_USE} hook is {hook}"
    args = hook.get(FIELD_ARGS)
    assert isinstance(args, list) and all(isinstance(arg, str) for arg in args), f"its args are {args!r}"
    return [str(arg) for arg in args]


def run_gate(*, argv: Sequence[str], target: Path) -> Step:
    """Step 5: the registered PreToolUse hook as Claude Code starts it, `sys.executable` for its `command`, with
    `CLAUDE_PROJECT_DIR` the target in the child's environment only and the worktree command as its payload."""
    environment: Dict[str, str] = {**update_e2e.child_environment(), PROJECT_DIR_VARIABLE: str(target)}
    payload = {
        FIELD_SESSION_ID: SESSION_ID,
        FIELD_CWD: str(target),
        FIELD_EVENT: EVENT_PRE_TOOL_USE,
        FIELD_TOOL_NAME: SHELL_TOOL,
        FIELD_TOOL_INPUT: {FIELD_TOOL_COMMAND: WORKTREE_COMMAND},
    }
    timeout = update_e2e.CHILD_TIMEOUT_SECONDS
    try:
        completed = subprocess.run(
            args=list(argv),
            cwd=str(target),
            env=environment,
            input=json.dumps(obj=payload),
            capture_output=True,
            encoding=TEXT_ENCODING,
            errors=DECODE_ERRORS,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as expired:
        raise AssertionError(f"the gate in {target} did not end within {timeout} s") from expired
    return Step(
        argv=tuple(argv), cwd=target, status=completed.returncode, output=completed.stdout, log=completed.stderr
    )


class CompanionSequence:
    """Design § End-to-end check steps 1 to 8, recorded in the `World`. An assertion of a step stops the sequence and
    is recorded as a problem."""

    def __init__(self, *, world: World) -> None:
        self.world = world
        self.git = world.git
        self.places = world.places

    def run_all(self) -> None:
        steps = (
            self.step_world,
            self.step_stage_one,
            self.step_move,
            self.step_bound_work,
            self.step_gate,
            self.step_target_commit,
            self.step_teammate,
            self.step_clean_trees,
        )
        try:
            for step in steps:
                step()
        except AssertionError as error:
            self.world.problems.append(str(error))

    # --- Children -----------------------------------------------------------------------------------------------

    def python(self, *, key: str, cwd: Path, script: Path, arguments: Sequence[str]) -> Step:
        """`sys.executable <script> <arguments>` from `cwd`, recorded under `key`."""
        assert self.git.inside(path=cwd), f"{key} would run in {cwd}, outside the world {self.git.base}"
        assert script.is_file(), f"{script} is not a file, so {key} cannot run"
        step = run_step(argv=(sys.executable, str(script), *arguments), cwd=cwd)
        self.world.steps[key] = step
        return step

    def required(self, *, key: str, cwd: Path, script: Path, arguments: Sequence[str]) -> Step:
        """`python`, whose failure stops the sequence."""
        step = self.python(key=key, cwd=cwd, script=script, arguments=arguments)
        assert step.status == EXIT_SUCCESS, f"{key} exits {step.status}, not {EXIT_SUCCESS}: {step.described()}"
        return step

    def record_head(self, *, key: str, repository: Path, revision: str = HEAD_REVISION) -> None:
        """The commit `revision` names in `repository`, recorded under `key` where it names one."""
        step = self.git.attempt(cwd=repository, args=(*VERIFY, revision))
        if step.status == GIT_SUCCESS and step.output.strip():
            self.world.heads[key] = step.output.strip()

    def message(self, *, name: str, text: str) -> Path:
        """A commit message file outside every checkout."""
        path = self.places.messages / name
        write_bytes(path=path, data=f"{text}{LINE_FEED}".encode(encoding=TEXT_ENCODING))
        return path

    # --- Step 1 -------------------------------------------------------------------------------------------------

    def bare(self, *, path: Path) -> None:
        self.git.git(cwd=self.places.root, args=(*INIT_BARE, path.as_posix()))
        self.git.assert_own_bare(path=path)

    def clone(self, *, origin: Path, checkout: Path) -> None:
        self.git.git(cwd=self.places.root, args=(*CLONE, origin.as_posix(), checkout.as_posix()))
        self.git.assert_own_repository(checkout=checkout)

    def step_world(self) -> None:
        """Step 1: the target's bare origin with one commit on `main`, cloned as `target`; the companion's bare origin,
        empty, cloned as `target-companion` beside it and configured."""
        places = self.places
        self.bare(path=places.target_origin)
        self.git.git(cwd=places.root, args=(*INIT, places.seed.as_posix()))
        self.git.assert_own_repository(checkout=places.seed)
        write_bytes(path=places.seed / README, data=README_BYTES)
        self.git.git(cwd=places.seed, args=ADD_ALL)
        self.git.git(cwd=places.seed, args=(*COMMIT, SEED_MESSAGE))
        self.git.git(cwd=places.seed, args=(*REMOTE_ADD, places.target_origin.as_posix()))
        self.git.git(cwd=places.seed, args=(*PUSH, TRUNK))
        self.clone(origin=places.target_origin, checkout=places.target)
        self.bare(path=places.companion_origin)
        self.clone(origin=places.companion_origin, checkout=places.companion)
        self.git.configure_companion(checkout=places.companion)
        url = self.git.git(cwd=places.target, args=GET_ORIGIN_URL).strip()
        named = url.rsplit(sep=PATH_SEPARATOR, maxsplit=1)[-1]
        assert named == TARGET_ORIGIN_DIR_NAME, f"target's origin is {url!r}, not {TARGET_ORIGIN_DIR_NAME}"
        self.world.origin_url = url

    # --- Step 2 -------------------------------------------------------------------------------------------------

    def stage_one(self, *, checkout: Path, set_key: str, exclude_key: str) -> None:
        """Rule 8's first steps in `checkout` by the staging copy, as setup runs them before anything is installed:
        `set --mode no-commit`, `exclude` with every entry, then the hook runtime and the scripts copied in."""
        mode = (VERB_SET, OPTION_MODE, MODE_NO_COMMIT)
        self.required(key=set_key, cwd=checkout, script=SCRIPT_SOURCE, arguments=mode)
        entries = (VERB_EXCLUDE, *exclude_entries(runtime=self.world.runtime))
        self.required(key=exclude_key, cwd=checkout, script=SCRIPT_SOURCE, arguments=entries)
        for item in self.world.runtime:
            write_bytes(path=checkout / item.relative, data=item.source.read_bytes())

    def step_stage_one(self) -> None:
        """Step 2: stage 1 in `target`, its work products written by the target's own scripts and by the fixture."""
        target = self.places.target
        self.stage_one(checkout=target, set_key=STEP_SET, exclude_key=STEP_EXCLUDE)
        settings = installed(checkout=target, name=SETTINGS_SCRIPT_NAME)
        delivery = (SETTINGS_SET, KEY_DELIVERY_HOST, HOST_GITHUB)
        self.required(key=STEP_DELIVERY, cwd=target, script=settings, arguments=delivery)
        mode = installed(checkout=target, name=SCRIPT_NAME)
        self.required(key=STEP_MARKER, cwd=target, script=mode, arguments=(VERB_MARKER, OPTION_LINE, MARKER_LINE))
        write_bytes(path=target / MAP, data=MAP_BYTES)
        memory = installed(checkout=target, name=MEMORY_SCRIPT_NAME)
        ledger = ledger_arguments(finding=FINDING_STAGE_ONE)
        self.required(key=STEP_LEDGER, cwd=target, script=memory, arguments=ledger)
        lesson = lesson_arguments(lesson=LESSON_STAGE_ONE)
        self.required(key=STEP_LESSON, cwd=target, script=memory, arguments=lesson)
        self.write_specs()
        write_bytes(path=target / CREDENTIAL, data=CREDENTIAL_BYTES)
        self.keep_stage_one()

    def write_specs(self) -> None:
        """`feature-a` in the main checkout; a linked worktree on `issue-1-a` holding `issue-1-a`."""
        places = self.places
        for name, data in SPEC_FILES[SPEC_MAIN].items():
            write_bytes(path=places.target / spec_file(slug=SPEC_MAIN, name=name), data=data)
        branch = (*WORKTREE_ADD_BRANCH, BRANCH_FIRST, places.first_worktree.as_posix())
        self.git.git(cwd=places.target, args=branch)
        self.git.assert_own_repository(checkout=places.first_worktree)
        for name, data in SPEC_FILES[SPEC_FIRST].items():
            write_bytes(path=places.first_worktree / spec_file(slug=SPEC_FIRST, name=name), data=data)

    def kept(self, *, checkout: Path, relative: str, committed: bool) -> Product:
        path = checkout / relative
        assert path.is_file(), f"stage 1 did not write {path}"
        return Product(checkout=checkout, relative=relative, data=path.read_bytes(), committed=committed)

    def keep_stage_one(self) -> None:
        """Every file stage 1 wrote with its bytes, the specs with their checkouts' refs, both statuses, what
        `git ls-files` lists of those files, and the clone's exclude file."""
        world = self.world
        target = self.places.target
        first = self.places.first_worktree
        target_head = self.git.git(cwd=target, args=REV_PARSE_HEAD).strip()
        first_head = self.git.git(cwd=first, args=REV_PARSE_HEAD).strip()
        world.heads[HEAD_TARGET] = target_head
        world.heads[HEAD_FIRST] = first_head
        world.specs = [
            SpecSource(slug=SPEC_MAIN, checkout=target, ref=heads_ref(branch=TRUNK), commit=target_head),
            SpecSource(slug=SPEC_FIRST, checkout=first, ref=heads_ref(branch=BRANCH_FIRST), commit=first_head),
        ]
        products = [self.kept(checkout=target, relative=relative, committed=True) for relative in MAIN_PRODUCTS]
        products.append(self.kept(checkout=target, relative=CREDENTIAL, committed=False))
        for spec in world.specs:
            for name in SPEC_FILES[spec.slug]:
                relative = spec_file(slug=spec.slug, name=name)
                products.append(self.kept(checkout=spec.checkout, relative=relative, committed=True))
        world.products = products
        for place, checkout in ((PLACE_TARGET, target), (PLACE_FIRST, first)):
            world.stage_one_statuses[place] = self.git.git(cwd=checkout, args=STATUS_ALL)
            relatives = [product.relative for product in products if product.checkout == checkout]
            world.stage_one_listings[place] = self.git.git(cwd=checkout, args=(*LS_FILES, *relatives))
        world.exclude_after_stage_one = read_optional(path=self.exclude_file())

    def exclude_file(self) -> Path:
        """The target clone's exclude file, which git reads for every worktree of the clone."""
        return self.git.common_dir(cwd=self.places.target) / INFO_DIR_NAME / EXCLUDE_NAME

    # --- Step 3 -------------------------------------------------------------------------------------------------

    def step_move(self) -> None:
        """Step 3: the bind, then what it left: the companion's commit and its origin's branch, the root record, the
        stage-1 files still in the target, the credential in the companion, and `companion show` twice."""
        world = self.world
        places = self.places
        mode = installed(checkout=places.target, name=SCRIPT_NAME)
        bind = (VERB_COMPANION, VERB_BIND, OPTION_PATH, str(places.companion))
        self.required(key=STEP_BIND, cwd=places.target, script=mode, arguments=bind)
        self.record_head(key=HEAD_BIND, repository=places.companion)
        self.record_head(key=TIP_BIND, repository=places.companion_origin, revision=TRUNK_REF)
        world.record = read_optional(path=self.git.common_dir(cwd=places.target) / ROOT_RECORD_NAME)
        world.left_in_target = [
            str(product.checkout / product.relative)
            for product in world.products
            if (product.checkout / product.relative).exists()
        ]
        world.companion_credential = read_optional(path=places.companion / CREDENTIAL)
        world.credential_listing = self.git.git(cwd=places.companion, args=(*LS_FILES, CREDENTIAL))
        show = (VERB_COMPANION, VERB_SHOW)
        self.python(key=STEP_SHOW_TARGET, cwd=places.target, script=mode, arguments=show)
        self.python(key=STEP_SHOW_WORKTREE, cwd=places.first_worktree, script=mode, arguments=show)

    # --- Step 4 -------------------------------------------------------------------------------------------------

    def step_bound_work(self) -> None:
        """Step 4: a worktree on `issue-2-b`, its spec under the companion, a ledger row, a lesson and a setting
        written from `target`, then `companion commit --spec` for that worktree."""
        world = self.world
        places = self.places
        target = places.target
        second = places.second_worktree
        self.git.git(cwd=target, args=(*WORKTREE_ADD_BRANCH, BRANCH_SECOND, second.as_posix(), REMOTE_TRUNK))
        self.git.assert_own_repository(checkout=second)
        world.heads[HEAD_SECOND] = self.git.git(cwd=second, args=REV_PARSE_HEAD).strip()
        spec = places.companion / spec_file(slug=SPEC_BOUND, name=REQUIREMENTS_NAME)
        write_bytes(path=spec, data=BOUND_SPEC_BYTES)
        memory = installed(checkout=target, name=MEMORY_SCRIPT_NAME)
        ledger = ledger_arguments(finding=FINDING_BOUND)
        self.python(key=STEP_BOUND_LEDGER, cwd=target, script=memory, arguments=ledger)
        lesson = lesson_arguments(lesson=LESSON_BOUND)
        self.python(key=STEP_BOUND_LESSON, cwd=target, script=memory, arguments=lesson)
        settings = installed(checkout=target, name=SETTINGS_SCRIPT_NAME)
        update = (SETTINGS_SET, KEY_UPDATE_MODE, UPDATE_OFF)
        self.python(key=STEP_BOUND_SETTINGS, cwd=target, script=settings, arguments=update)
        world.bound_files = {relative: read_optional(path=places.companion / relative) for relative in BOUND_FILES}
        world.bound_leaks = [relative for relative in BOUND_FILES if (target / relative).exists()]
        message = self.message(name=BOUND_MESSAGE_FILE, text=BOUND_MESSAGE)
        spec_commit = (VERB_COMPANION, VERB_COMMIT, OPTION_SPEC, SPEC_BOUND, OPTION_TARGET, str(second))
        commit = (*spec_commit, OPTION_MESSAGE_FILE, str(message))
        mode = installed(checkout=target, name=SCRIPT_NAME)
        self.python(key=STEP_BOUND_COMMIT, cwd=target, script=mode, arguments=commit)
        self.record_head(key=HEAD_BOUND, repository=places.companion)
        self.record_head(key=TIP_BOUND, repository=places.companion_origin, revision=TRUNK_REF)

    # --- Step 5 -------------------------------------------------------------------------------------------------

    def step_gate(self) -> None:
        """Step 5: one PreToolUse event through the launcher from `target`, and the decision logs of both roots."""
        places = self.places
        dispatcher = places.companion / HOOKS_RELATIVE / DISPATCHER_NAME
        registration = self.python(
            key=STEP_REGISTRATION, cwd=places.companion, script=dispatcher, arguments=(REGISTRATION,)
        )
        argv = (sys.executable, *pre_tool_use_args(step=registration))
        self.world.steps[STEP_GATE] = run_gate(argv=argv, target=places.target)
        self.world.decisions = {
            PLACE_COMPANION: decision_lines(root=places.companion),
            PLACE_TARGET: decision_lines(root=places.target),
        }

    # --- Step 6 -------------------------------------------------------------------------------------------------

    def step_target_commit(self) -> None:
        """Step 6: a code file and two work-product paths in the `issue-2-b` worktree, `git add --all`, a commit and
        a push; then every path the branches of `target-origin.git` name, and the clone's exclude file."""
        second = self.places.second_worktree
        for relative, data in TARGET_COMMIT_FILES.items():
            write_bytes(path=second / relative, data=data)
        self.git.git(cwd=second, args=ADD_ALL)
        self.git.git(cwd=second, args=(*COMMIT, TARGET_COMMIT_MESSAGE))
        self.git.git(cwd=second, args=(*PUSH, BRANCH_SECOND))
        listing = self.git.git(cwd=self.places.target_origin, args=BRANCH_PATHS)
        self.world.branch_paths = [line for line in listing.splitlines() if line]
        self.world.exclude_after_target_commit = read_optional(path=self.exclude_file())

    # --- Step 7 -------------------------------------------------------------------------------------------------

    def step_teammate(self) -> None:
        """Step 7: `target-b` and `target-b-companion` cloned, stage 1 in `target-b` without work products or
        credentials, its bind, its spec and ledger row committed; then a ledger row committed from `target`."""
        world = self.world
        places = self.places
        self.clone(origin=places.target_origin, checkout=places.teammate)
        self.clone(origin=places.companion_origin, checkout=places.teammate_companion)
        self.git.configure_companion(checkout=places.teammate_companion)
        world.teammate_origin_url = self.git.git(cwd=places.teammate, args=GET_ORIGIN_URL).strip()
        world.heads[HEAD_TEAMMATE_TARGET] = self.git.git(cwd=places.teammate, args=REV_PARSE_HEAD).strip()
        self.stage_one(checkout=places.teammate, set_key=STEP_TEAMMATE_SET, exclude_key=STEP_TEAMMATE_EXCLUDE)
        self.record_head(key=HEAD_TEAMMATE_BEFORE, repository=places.teammate_companion)
        mode = installed(checkout=places.teammate, name=SCRIPT_NAME)
        bind = (VERB_COMPANION, VERB_BIND, OPTION_PATH, str(places.teammate_companion))
        self.required(key=STEP_TEAMMATE_BIND, cwd=places.teammate, script=mode, arguments=bind)
        self.record_head(key=HEAD_TEAMMATE_BOUND, repository=places.teammate_companion)
        self.teammate_commit()
        self.final_commit()

    def teammate_commit(self) -> None:
        places = self.places
        teammate = places.teammate
        spec = places.teammate_companion / spec_file(slug=SPEC_TEAMMATE, name=REQUIREMENTS_NAME)
        write_bytes(path=spec, data=TEAMMATE_SPEC_BYTES)
        memory = installed(checkout=teammate, name=MEMORY_SCRIPT_NAME)
        ledger = ledger_arguments(finding=FINDING_TEAMMATE)
        self.python(key=STEP_TEAMMATE_LEDGER, cwd=teammate, script=memory, arguments=ledger)
        message = self.message(name=TEAMMATE_MESSAGE_FILE, text=TEAMMATE_MESSAGE)
        commit = (VERB_COMPANION, VERB_COMMIT, OPTION_SPEC, SPEC_TEAMMATE, OPTION_MESSAGE_FILE, str(message))
        mode = installed(checkout=teammate, name=SCRIPT_NAME)
        self.python(key=STEP_TEAMMATE_COMMIT, cwd=teammate, script=mode, arguments=commit)
        self.record_head(key=HEAD_TEAMMATE_COMMIT, repository=places.teammate_companion)

    def final_commit(self) -> None:
        places = self.places
        target = places.target
        memory = installed(checkout=target, name=MEMORY_SCRIPT_NAME)
        ledger = ledger_arguments(finding=FINDING_FINAL)
        self.python(key=STEP_FINAL_LEDGER, cwd=target, script=memory, arguments=ledger)
        message = self.message(name=FINAL_MESSAGE_FILE, text=FINAL_MESSAGE)
        commit = (VERB_COMPANION, VERB_COMMIT, OPTION_MESSAGE_FILE, str(message))
        mode = installed(checkout=target, name=SCRIPT_NAME)
        self.python(key=STEP_FINAL_COMMIT, cwd=target, script=mode, arguments=commit)
        self.record_head(key=HEAD_FINAL, repository=places.companion)
        self.record_head(key=TIP_FINAL, repository=places.companion_origin, revision=TRUNK_REF)

    # --- Step 8 -------------------------------------------------------------------------------------------------

    def step_clean_trees(self) -> None:
        for place, checkout in self.places.checkouts():
            self.world.final_statuses[place] = self.git.git(cwd=checkout, args=STATUS_ALL)


def build_world(*, root: Path) -> World:
    """The world under `root` (resolved, so every git argument is absolute), then the sequence."""
    assert shutil.which(cmd=GIT_PROGRAM) is not None, update_e2e.GIT_MISSING
    for source in (SCRIPT_SOURCE, HOOKS_SOURCE / DISPATCHER_NAME, SCRIPTS_SOURCE / MEMORY_SCRIPT_NAME):
        assert source.is_file(), MISSING_SOURCE.format(path=source)
    root = root.resolve()
    value = root.as_posix()
    outside = sorted({character for character in value if not PRINTABLE_FIRST <= character <= PRINTABLE_LAST})
    assert not outside, f"the world {value} holds {outside}, outside the root record's printable ASCII (#182 D1)"
    world = World(places=Places(root=root), git=FixtureGit(base=root), runtime=runtime_files())
    CompanionSequence(world=world).run_all()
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
    """The module's world, built on first use inside a test body (as `e2e_install_mode.py`'s `world`)."""
    return LazyWorld(factory=tmp_path_factory)


# --- Reading the record ---------------------------------------------------------------------------------------------


def report(*, failures: Sequence[str]) -> str:
    return LINE_FEED.join(failures)


def stopped(*, world: World) -> str:
    return f"; the sequence stopped: {'; '.join(world.problems)}" if world.problems else ""


def missing(*, world: World, what: str) -> str:
    return f"{what} is not recorded{stopped(world=world)}"


def exit_failures(*, world: World, key: str) -> List[str]:
    step = world.steps.get(key)
    if step is None:
        return [missing(world=world, what=key)]
    return [] if step.status == EXIT_SUCCESS else [f"{key} exits {step.status}, not {EXIT_SUCCESS}: {step.described()}"]


def printed_failures(*, world: World, key: str, lines: Sequence[str]) -> List[str]:
    """`key` printed exactly `lines` on standard output (design D5)."""
    step = world.steps.get(key)
    if step is None or step.lines() == list(lines):
        return []
    return [f"{key} prints {step.lines()}, not {list(lines)}: {step.described()}"]


def held_failures(*, world: World, key: str, lines: Sequence[str]) -> List[str]:
    """`key` printed each of `lines` among its lines (design D5)."""
    step = world.steps.get(key)
    if step is None:
        return []
    absent = [line for line in lines if line not in step.lines()]
    return [f"{key} does not print {absent}: {step.described()}"] if absent else []


def prefixed_lines(*, world: World, key: str, prefix: str) -> Set[str]:
    step = world.steps.get(key)
    return {line for line in step.lines() if line.startswith(prefix)} if step is not None else set()


def recorded_head(*, world: World, key: str) -> Tuple[Optional[str], List[str]]:
    """The commit recorded under `key` and no failure, or None and the failure that it is missing."""
    value = world.heads.get(key)
    return (value, []) if value is not None else (None, [missing(world=world, what=key)])


def tree_entries(*, world: World, repository: Path, revision: str) -> Tuple[Optional[Dict[str, str]], List[str]]:
    """Each file of `revision`'s tree in `repository` with its object name (`git ls-tree -r -z`)."""
    step = world.git.attempt(cwd=repository, args=(*LS_TREE, revision))
    if step.status != GIT_SUCCESS:
        return None, [f"the tree of {revision} in {repository} cannot be listed: {step.described()}"]
    entries: Dict[str, str] = {}
    for item in step.output.split(sep=NUL):
        meta, separator, path = item.partition(TAB)
        if separator:
            entries[path] = meta.split()[-1]
    return entries, []


def target_record_failures(
    *, world: World, repository: Path, revision: str, slug: str, expected: Mapping[str, Optional[str]]
) -> List[str]:
    """Design D8: `<revision>:.claude/specs/<slug>/target.json` in `repository` is one JSON object equal to
    `expected` (AC-4.1)."""
    path = spec_file(slug=slug, name=TARGET_RECORD_NAME)
    data = world.git.blob(cwd=repository, revision=revision, path=path)
    if data is None:
        return [f"the commit {revision} of {repository.name} holds no {path}"]
    document = json_object(data=data)
    if document != dict(expected):
        return [f"{path} in the commit {revision} of {repository.name} holds {data!r}, not {dict(expected)!r}"]
    return []


def expected_record(*, url: Optional[str], ref: str, commit: Optional[str]) -> Dict[str, Optional[str]]:
    return {FIELD_TARGET: url, FIELD_REF: ref, FIELD_COMMIT: commit}


# --- Steps 1 and 2: stage 1 hides every work product in the target --------------------------------------------------


def stage_one_failures(*, world: World) -> List[str]:
    """Stage 1 ran to its end; the target's and the worktree's status print nothing; `git ls-files` lists none of the
    files stage 1 wrote (each is hidden: requirements Glossary)."""
    if world.exclude_after_stage_one is None:
        return [missing(world=world, what="the target's state after stage 1")]
    failures = [
        f"git status --porcelain --untracked-files=all of {place} prints {status.splitlines()} after stage 1"
        for place, status in world.stage_one_statuses.items()
        if status
    ]
    failures.extend(
        f"git ls-files lists {listing.split(sep=NUL)} in {place}: stage 1 tracked a work product"
        for place, listing in world.stage_one_listings.items()
        if listing
    )
    return failures


def test_stage_one_hides_every_work_product_in_the_target(world: LazyWorld) -> None:
    """Steps 1 and 2 (AC-6.1): every stage-1 command exits 0, the target and its `issue-1-a` worktree print an empty
    status, and no file stage 1 wrote (the marker, the settings, the map, the lessons, the ledger, the credential and
    both specs) is tracked."""
    built = world.result()
    failures = [problem for key in STAGE_ONE_STEPS for problem in exit_failures(world=built, key=key)]
    failures.extend(stage_one_failures(world=built))
    assert failures == [], report(failures=failures)


# --- Step 3: the move -----------------------------------------------------------------------------------------------


def moved_lines(*, world: World) -> Set[str]:
    """Design D5: `moved <path>` for each moved file of the main checkout and each moved spec directory."""
    files = {
        LINE_MOVED.format(path=product.relative)
        for product in world.products
        if not product.relative.startswith(SPECS_PREFIX)
    }
    return files | {LINE_MOVED.format(path=spec.directory) for spec in world.specs}


def bind_line_failures(*, world: World, commit: str) -> List[str]:
    """Design D5's lines of the bind: the moved and copied lines, `committed <commit>`, `pushed main` and
    `bound <checkout>`."""
    failures: List[str] = []
    moved = prefixed_lines(world=world, key=STEP_BIND, prefix=MOVED_PREFIX)
    planned = moved_lines(world=world)
    if moved != planned:
        failures.append(f"{STEP_BIND} prints the moved lines {sorted(moved)}, not {sorted(planned)}")
    copied = prefixed_lines(world=world, key=STEP_BIND, prefix=COPIED_PREFIX)
    expected = {LINE_COPIED.format(path=item.relative) for item in world.runtime}
    if copied != expected:
        failures.append(
            f"{STEP_BIND} prints {len(copied)} copied lines, not one per runtime file ({len(expected)}): "
            f"missing {sorted(expected - copied)}, extra {sorted(copied - expected)}"
        )
    held = (
        LINE_COMMITTED.format(commit=commit),
        LINE_PUSHED.format(branch=TRUNK),
        LINE_BOUND.format(checkout=world.places.companion.as_posix()),
    )
    failures.extend(held_failures(world=world, key=STEP_BIND, lines=held))
    return failures


def root_record_failures(*, world: World) -> List[str]:
    """AC-1.2: the target clone's git common directory holds the root record naming the companion (design D3)."""
    expected = {ROOT_MEMBER: world.places.companion.as_posix()}
    if world.record is None:
        return [f"{ROOT_RECORD_NAME} is not written in the target clone's git common directory"]
    if json_object(data=world.record) != expected:
        return [f"the root record holds {world.record!r}, not {expected!r}"]
    return []


def moved_product_failures(*, world: World, commit: str) -> List[str]:
    """AC-5.1: each work product and spec file in the bind's commit with the bytes stage 1 wrote; the credential in
    the companion with its bytes, listed by no `git ls-files`; no stage-1 file left in the target's trees."""
    failures: List[str] = []
    companion = world.places.companion
    for product in world.products:
        if not product.committed:
            if world.companion_credential != product.data:
                held = world.companion_credential
                failures.append(f"{companion / product.relative} holds {held!r}, not {product.data!r}")
            continue
        blob = world.git.blob(cwd=companion, revision=commit, path=product.relative)
        if blob != product.data:
            failures.append(f"{product.relative} in the bind's commit {commit} holds {blob!r}, not {product.data!r}")
    if world.credential_listing:
        failures.append(f"git ls-files lists {CREDENTIAL} in the companion: {world.credential_listing!r}")
    if world.left_in_target is None:
        failures.append(missing(world=world, what="the stage-1 files left in the target after the bind"))
    elif world.left_in_target:
        failures.append(f"the bind left {world.left_in_target} in the target's trees")
    return failures


def spec_record_failures(*, world: World, commit: str) -> List[str]:
    """AC-4.1, AC-5.1: each moved spec's `target.json` in the bind's commit names its checkout's ref and commit."""
    return [
        problem
        for spec in world.specs
        for problem in target_record_failures(
            world=world,
            repository=world.places.companion,
            revision=commit,
            slug=spec.slug,
            expected=expected_record(url=world.origin_url, ref=spec.ref, commit=spec.commit),
        )
    ]


def object_names(*, world: World, checkout: Path, paths: Sequence[str]) -> Tuple[Optional[List[str]], List[str]]:
    """The object name of each of `paths` in `checkout`, byte for byte (`git hash-object --no-filters`)."""
    step = world.git.attempt(cwd=checkout, args=(*HASH_OBJECTS, *paths))
    names = step.lines()
    if step.status != GIT_SUCCESS or len(names) != len(paths):
        return None, [f"the object names of {len(paths)} files of {checkout} cannot be read: {step.described()}"]
    return names, []


def runtime_failures(*, world: World, commit: str) -> List[str]:
    """Design D1, D6: every runtime file is committed in the bind's commit with the bytes of the target's copy, and
    the commit holds no file under `credentials/`."""
    entries, failures = tree_entries(world=world, repository=world.places.companion, revision=commit)
    if entries is None:
        return failures
    paths = [item.relative for item in world.runtime]
    names, failures = object_names(world=world, checkout=world.places.target, paths=paths)
    if names is None:
        return failures
    differing = [path for path, name in zip(paths, names) if entries.get(path) != name]
    if differing:
        failures.append(f"the bind's commit {commit} does not hold these runtime files as copied: {differing}")
    machine = [path for path in entries if path.startswith(CREDENTIALS_PREFIX)]
    if machine:
        failures.append(f"the bind's commit {commit} holds the machine files {machine}")
    return failures


def bind_push_failures(*, world: World, commit: str) -> List[str]:
    """AC-3.1, design D6 steps 5 and 6: the commit's title, and `companion-origin.git`'s branch is the companion's
    `HEAD`."""
    failures: List[str] = []
    tip = world.heads.get(TIP_BIND)
    if tip != commit:
        failures.append(f"companion-origin.git's {TRUNK} is {tip}, not the companion's HEAD {commit}")
    title = world.git.attempt(cwd=world.places.companion, args=(*SUBJECT, commit)).output.strip()
    expected = BIND_MESSAGE.format(target=world.origin_url)
    if title != expected:
        failures.append(f"the bind's commit {commit} is titled {title!r}, not {expected!r}")
    return failures


def test_the_bind_moves_the_work_products_into_the_companion(world: LazyWorld) -> None:
    """Step 3 (AC-1.2, AC-1.3, AC-3.1, AC-4.1, AC-5.1): `companion bind` exits 0 with design D5's lines; the root
    record names the companion; each work product and spec in the bind's commit with its kept bytes and absent from
    both target trees; each moved spec's `target.json` names its checkout's ref and commit; the runtime committed;
    the credential in the companion and in no `git ls-files`; `companion show` prints the checkout from `target` and
    the worktree; `companion-origin.git`'s branch is the companion's `HEAD`."""
    built = world.result()
    failures = exit_failures(world=built, key=STEP_BIND)
    commit, absent = recorded_head(world=built, key=HEAD_BIND)
    failures.extend(absent)
    if commit is not None:
        failures.extend(bind_line_failures(world=built, commit=commit))
        failures.extend(root_record_failures(world=built))
        failures.extend(moved_product_failures(world=built, commit=commit))
        failures.extend(spec_record_failures(world=built, commit=commit))
        failures.extend(runtime_failures(world=built, commit=commit))
        failures.extend(bind_push_failures(world=built, commit=commit))
        for key in (STEP_SHOW_TARGET, STEP_SHOW_WORKTREE):
            failures.extend(exit_failures(world=built, key=key))
            failures.extend(printed_failures(world=built, key=key, lines=(built.places.companion.as_posix(),)))
    assert failures == [], report(failures=failures)


# --- Step 4: bound work ---------------------------------------------------------------------------------------------


def bound_file_failures(*, world: World) -> List[str]:
    """AC-2.1: the ledger row, the lesson and `update.mode` written into the companion's files, none into the
    target."""
    if world.bound_leaks is None:
        return [missing(world=world, what="the companion's files after the bound work")]
    target = world.places.target
    failures = [f"{target / path} exists: the bound work wrote into the target" for path in world.bound_leaks]
    ledger = text_of(data=world.bound_files.get(LEDGER))
    if ledger_row(finding=FINDING_BOUND) not in ledger:
        failures.append(f"the companion's {LEDGER} holds no row of {FINDING_BOUND!r}: {ledger!r}")
    lessons = text_of(data=world.bound_files.get(LESSONS))
    if LESSON_LINE.format(lesson=LESSON_BOUND) not in lessons.splitlines():
        failures.append(f"the companion's {LESSONS} holds no {LESSON_BOUND!r}: {lessons!r}")
    settings = world.bound_files.get(SETTINGS)
    update = json_object(data=settings).get(FIELD_UPDATE)
    if not isinstance(update, dict) or update.get(FIELD_MODE) != UPDATE_OFF:
        failures.append(f"the companion's {SETTINGS} holds {settings!r}, whose {KEY_UPDATE_MODE} is not {UPDATE_OFF}")
    return failures


def bound_commit_failures(*, world: World, commit: str) -> List[str]:
    """AC-2.3, AC-3.1, AC-4.1: `committed <commit>` and `pushed main`; the commit's paths exactly the spec, the ledger,
    the lessons and the settings; its `target.json` names `target-origin.git`, `refs/heads/issue-2-b` and the
    worktree's commit; `companion-origin.git`'s branch is that commit."""
    lines = (LINE_COMMITTED.format(commit=commit), LINE_PUSHED.format(branch=TRUNK))
    failures = printed_failures(world=world, key=STEP_BOUND_COMMIT, lines=lines)
    changed = world.git.attempt(cwd=world.places.companion, args=(*CHANGED_PATHS, commit))
    paths = sorted(path for path in changed.output.split(sep=NUL) if path)
    expected = sorted(
        (
            spec_file(slug=SPEC_BOUND, name=REQUIREMENTS_NAME),
            spec_file(slug=SPEC_BOUND, name=TARGET_RECORD_NAME),
            LEDGER,
            LESSONS,
            SETTINGS,
        )
    )
    if changed.status != GIT_SUCCESS or paths != expected:
        failures.append(f"the commit {commit} holds the paths {paths}, not {expected}: {changed.described()}")
    record = expected_record(
        url=world.origin_url, ref=heads_ref(branch=BRANCH_SECOND), commit=world.heads.get(HEAD_SECOND)
    )
    failures.extend(
        target_record_failures(
            world=world, repository=world.places.companion, revision=commit, slug=SPEC_BOUND, expected=record
        )
    )
    if world.heads.get(TIP_BOUND) != commit:
        failures.append(f"companion-origin.git's {TRUNK} is {world.heads.get(TIP_BOUND)}, not the commit {commit}")
    return failures


def test_bound_work_is_written_and_committed_in_the_companion(world: LazyWorld) -> None:
    """Step 4 (AC-2.1, AC-2.3, AC-3.1, AC-4.1): `ledger add`, `lesson add` and `set update.mode off` from `target`
    exit 0 and write the companion's files, none of the target's; `companion commit --spec issue-2-b --target
    <worktree>` exits 0, commits exactly the spec, the ledger, the lessons and `config/framework.json`, records the
    worktree's target ref, and pushes."""
    built = world.result()
    failures = [problem for key in BOUND_WRITES for problem in exit_failures(world=built, key=key)]
    failures.extend(bound_file_failures(world=built))
    failures.extend(exit_failures(world=built, key=STEP_BOUND_COMMIT))
    commit, absent = recorded_head(world=built, key=HEAD_BOUND)
    failures.extend(absent)
    if commit is not None:
        failures.extend(bound_commit_failures(world=built, commit=commit))
    assert failures == [], report(failures=failures)


# --- Step 5: a gate -------------------------------------------------------------------------------------------------


def claim_fields(*, line: str) -> Optional[List[str]]:
    """The four fields of `line` where it is a decision of the claim gate for issue 7, whatever the decision; None for
    any other line."""
    fields = line.split(sep=TAB, maxsplit=DECISION_FIELDS - 1)
    if len(fields) != DECISION_FIELDS or fields[GATE_FIELD] != CLAIM_GATE:
        return None
    return fields if fields[DETAIL_FIELD].split()[:1] == [ISSUE_DETAIL] else None


def is_claim_no_verdict(*, line: str) -> bool:
    """`line` is the claim gate's `NO_VERDICT` decision for issue 7 whose detail names the wrapper's exit 2 (issue #186
    AC-5.1)."""
    fields = claim_fields(line=line)
    return (
        fields is not None
        and fields[DECISION_FIELD] == NO_VERDICT
        and fields[DETAIL_FIELD].startswith(NO_VERDICT_DETAIL)
    )


def gate_failures(*, world: World) -> List[str]:
    """Step 5: the gate exits 0 with its no-verdict note on standard error; the companion's decision log holds its
    `NO_VERDICT` line for issue 7 naming the wrapper's exit 2; the target's holds no line of the claim gate for issue
    7."""
    failures = exit_failures(world=world, key=STEP_GATE)
    step = world.steps.get(STEP_GATE)
    if step is not None and NO_VERDICT_NOTICE not in step.log:
        failures.append(
            f"the gate's standard error holds no {NO_VERDICT_NOTICE!r}: its claim gate ran no claim check; "
            f"{step.described()}"
        )
    lines = world.decisions.get(PLACE_COMPANION)
    if lines is None:
        failures.append(missing(world=world, what="the companion's decision log"))
    elif not any(is_claim_no_verdict(line=line) for line in lines):
        failures.append(
            f"{world.places.companion / DECISIONS_RELATIVE} holds no {NO_VERDICT} line of {CLAIM_GATE} whose detail "
            f"starts {NO_VERDICT_DETAIL!r}: its lines: {lines}"
        )
    in_target = [line for line in world.decisions.get(PLACE_TARGET, []) if claim_fields(line=line) is not None]
    if in_target:
        failures.append(
            f"{world.places.target / DECISIONS_RELATIVE} holds the gate's lines {in_target}: it ran from the target"
        )
    return failures


def test_a_gate_started_from_the_target_logs_under_the_companion(world: LazyWorld) -> None:
    """Step 5 (AC-2.1, issue #186 AC-5.1): the PreToolUse hook started from `target` runs the companion's dispatcher,
    whose claim gate, the target being in companion mode, runs its one claim check whatever claims place the mode
    record holds: the companion's wrapper, which refuses the placeholder credential with exit 2 before any request
    (`github_wrapper._load_token`). So the gate exits 0 with `claim-before-worktree: no verdict for issue #7` on
    standard error, its `NO_VERDICT` line for `issue=7` naming that exit is under
    `<target-companion>/.claude/agent-state/`, and no line of the claim gate for `issue=7` is under the target's."""
    built = world.result()
    failures = gate_failures(world=built)
    assert failures == [], report(failures=failures)


# --- Step 6: a target commit ----------------------------------------------------------------------------------------


def test_no_target_branch_carries_a_work_product(world: LazyWorld) -> None:
    """Step 6 (AC-3.3, UB-4): after `git add --all`, a commit and a push of the `issue-2-b` worktree holding a code
    file, `.claude/specs/issue-2-b/stray.md` and `docs/findings-ledger.md`, the branches of `target-origin.git` name
    the code file and no work-product path; the clone's exclude file holds the bytes it held after stage 1."""
    built = world.result()
    failures: List[str] = []
    if built.branch_paths is None:
        failures.append(missing(world=built, what="the paths of target-origin.git's branches"))
    else:
        if CODE_FILE not in built.branch_paths:
            failures.append(f"target-origin.git's branches name {built.branch_paths}, not {CODE_FILE}")
        leaked = sorted({path for path in built.branch_paths if is_work_product(path=path)})
        if leaked:
            failures.append(f"a commit of a target-origin.git branch names the work products {leaked}")
        if built.exclude_after_target_commit != built.exclude_after_stage_one:
            failures.append(
                f"the clone's exclude file holds {built.exclude_after_target_commit!r}, not the bytes it held after "
                f"stage 1: {built.exclude_after_stage_one!r}"
            )
    assert failures == [], report(failures=failures)


# --- Step 7: a teammate ---------------------------------------------------------------------------------------------


def teammate_bind_failures(*, world: World) -> List[str]:
    """`companion bind` from `target-b` exits 0, prints `bound <checkout>` and no moved or copied line, and makes no
    commit."""
    failures = exit_failures(world=world, key=STEP_TEAMMATE_BIND)
    step = world.steps.get(STEP_TEAMMATE_BIND)
    if step is None:
        return failures
    acted = sorted(line for line in step.lines() if line.startswith((MOVED_PREFIX, COPIED_PREFIX)))
    if acted:
        failures.append(f"{STEP_TEAMMATE_BIND} prints {acted}, though target-b holds no work product")
    bound = LINE_BOUND.format(checkout=world.places.teammate_companion.as_posix())
    failures.extend(held_failures(world=world, key=STEP_TEAMMATE_BIND, lines=(bound,)))
    before = world.heads.get(HEAD_TEAMMATE_BEFORE)
    after = world.heads.get(HEAD_TEAMMATE_BOUND)
    if before is None or before != after:
        failures.append(f"target-b-companion's HEAD went from {before} to {after} at its bind, which had nothing to do")
    return failures


def teammate_commit_failures(*, world: World) -> List[str]:
    """`ledger add` and `companion commit --spec issue-3-c` from `target-b` exit 0; the commit prints
    `committed <commit>` and `pushed main`."""
    failures = exit_failures(world=world, key=STEP_TEAMMATE_LEDGER)
    failures.extend(exit_failures(world=world, key=STEP_TEAMMATE_COMMIT))
    commit, absent = recorded_head(world=world, key=HEAD_TEAMMATE_COMMIT)
    failures.extend(absent)
    if commit is not None:
        lines = (LINE_COMMITTED.format(commit=commit), LINE_PUSHED.format(branch=TRUNK))
        failures.extend(printed_failures(world=world, key=STEP_TEAMMATE_COMMIT, lines=lines))
    return failures


def origin_holdings_failures(*, world: World, tip: str) -> List[str]:
    """`companion-origin.git`'s branch holds both contributors' specs, both ledger rows, and the teammate's spec
    records `target-b`'s target ref."""
    origin = world.places.companion_origin
    entries, failures = tree_entries(world=world, repository=origin, revision=tip)
    if entries is None:
        return failures
    specs = [
        spec_file(slug=slug, name=name)
        for slug in (SPEC_BOUND, SPEC_TEAMMATE)
        for name in (REQUIREMENTS_NAME, TARGET_RECORD_NAME)
    ]
    absent = [path for path in specs if path not in entries]
    if absent:
        failures.append(f"companion-origin.git's {TRUNK} {tip} lacks {absent}")
    ledger = text_of(data=world.git.blob(cwd=origin, revision=tip, path=LEDGER))
    lacking = [finding for finding in (FINDING_TEAMMATE, FINDING_FINAL) if ledger_row(finding=finding) not in ledger]
    if lacking:
        failures.append(f"companion-origin.git's {LEDGER} at {tip} holds no row of {lacking}: {ledger!r}")
    record = expected_record(
        url=world.teammate_origin_url, ref=heads_ref(branch=TRUNK), commit=world.heads.get(HEAD_TEAMMATE_TARGET)
    )
    failures.extend(
        target_record_failures(world=world, repository=origin, revision=tip, slug=SPEC_TEAMMATE, expected=record)
    )
    return failures


def final_commit_failures(*, world: World) -> List[str]:
    """`ledger add` and `companion commit` from `target` exit 0, print one `committed` line and `pushed main`; the
    companion merged the teammate's push and `companion-origin.git`'s branch is the companion's `HEAD`."""
    failures = exit_failures(world=world, key=STEP_FINAL_LEDGER)
    failures.extend(exit_failures(world=world, key=STEP_FINAL_COMMIT))
    tip, absent = recorded_head(world=world, key=TIP_FINAL)
    failures.extend(absent)
    if tip is None:
        return failures
    failures.extend(held_failures(world=world, key=STEP_FINAL_COMMIT, lines=(LINE_PUSHED.format(branch=TRUNK),)))
    committed = prefixed_lines(world=world, key=STEP_FINAL_COMMIT, prefix=COMMITTED_PREFIX)
    if len(committed) != 1:
        failures.append(f"{STEP_FINAL_COMMIT} prints {sorted(committed)}, not one committed line")
    final = world.heads.get(HEAD_FINAL)
    if final != tip:
        failures.append(f"companion-origin.git's {TRUNK} is {tip}, not the companion's HEAD {final}")
    failures.extend(merged_failures(world=world, tip=tip))
    failures.extend(origin_holdings_failures(world=world, tip=tip))
    return failures


def merged_failures(*, world: World, tip: str) -> List[str]:
    """AC-3.1: `target-b`'s pushed commit is an ancestor of `companion-origin.git`'s branch `tip`."""
    teammate = world.heads.get(HEAD_TEAMMATE_COMMIT)
    if teammate is None:
        return [missing(world=world, what=HEAD_TEAMMATE_COMMIT)]
    merged = world.git.attempt(cwd=world.places.companion_origin, args=(*IS_ANCESTOR, teammate, tip))
    if merged.status != GIT_SUCCESS:
        return [
            f"companion-origin.git's {TRUNK} {tip} does not hold target-b's commit {teammate}: the push was not merged"
        ]
    return []


def test_a_teammate_binds_a_second_checkout_and_both_contributions_merge(world: LazyWorld) -> None:
    """Step 7 (AC-3.1, AC-4.1): a bind from `target-b`, whose clone holds no work product, exits 0 having moved and
    copied nothing; its spec and ledger row are committed and pushed; a ledger row committed from `target` then merges
    `target-b`'s push and pushes, and `companion-origin.git` holds both contributors' specs and both rows."""
    built = world.result()
    failures = teammate_bind_failures(world=built)
    failures.extend(teammate_commit_failures(world=built))
    failures.extend(final_commit_failures(world=built))
    assert failures == [], report(failures=failures)


# --- Step 8: clean trees --------------------------------------------------------------------------------------------


def test_every_checkout_is_clean_after_the_work(world: LazyWorld) -> None:
    """Step 8 (AC-2.4): the status of exactly step 8's checkouts is recorded (`target`, its two worktrees, `target-b`
    and both companion checkouts), so a checkout whose status was never read fails the row, and
    `git status --porcelain --untracked-files=all` prints nothing in each."""
    built = world.result()
    expected = sorted(place for place, _ in built.places.checkouts())
    recorded = sorted(built.final_statuses)
    failures: List[str] = []
    if recorded != expected:
        what = f"the status of exactly the checkouts {expected} after the work (recorded: {recorded})"
        failures.append(missing(world=built, what=what))
    failures.extend(
        f"git status --porcelain --untracked-files=all of {place} prints {status.splitlines()}"
        for place, status in built.final_statuses.items()
        if status
    )
    assert failures == [], report(failures=failures)
