"""Tests for scripts/framework_settings.py, the settings accessor: the schema, the resolution and its origins, the
CLI, validation, ``set``, ``--trunk``, the one-release fallback to the old files, ``migrate`` and the GitLab token's
home (issue #91, AC-1 to AC-6 and UB-2; design D1 to D8).

Loading: every row loads ``src/payload/scripts/framework_settings.py`` by path, afresh under a name of its own and
without a ``sys.modules`` entry (``load_accessor``), as ``gitlab_wrapper_fixtures.load_wrapper`` loads the wrapper.
It does so inside the test function, after asserting that the file exists, so a missing accessor fails each row on
that assertion and never at collection.

Isolation: every row works under ``tmp_path``. The CLI runs in-process (``main(argv=...)`` under
``monkeypatch.chdir``) or as a ``sys.executable`` child bounded by ``CHILD_TIMEOUT_SECONDS``. The seams are context
managers that delegate to the real call: ``recording_processes`` records every ``subprocess.run`` call and every
process started, ``recording_file_calls`` every ``os.replace`` and every ``tempfile.mkstemp``, ``recording_opens``
every path given to ``Path.read_bytes``, ``Path.open`` or ``open``. The git fixtures pass
``IDENTITY`` whole, as ``test_merge_steward.py`` does, with the variables that point git at another repository
removed from the environment. Every row that puts a token in ``config/gitlab.json`` works in a directory initialised
as its own git repository whose ``.gitignore`` names that file, except the AC-6.2 rows: outside a repository of its
own, ``git check-ignore`` answers from whatever repository encloses ``tmp_path``. Every token is a fake.

The expected values are this module's literals. ``TODAYS_DEFAULTS`` maps every key to today's default, copied from
today's ``merge_steward.STEWARD_DEFAULTS``, ``hooklib.DELIVERY_DEFAULTS`` and the GitLab wrapper's defaults: it is the
UB-2 oracle, and its order is the schema order of design D2. Issue #100 adds its exempt set as the last steward key
(its design D1, AC-1.2, UB-6), and issue #102 its ``batches_in_flight``, an integer of project scope at 2, after it
(its design D1, AC-1.1, UB-6); a row that resolves every key first asserts each is in ``SCHEMA``.

Issue #182 adds the framework-root rows (its AC-2.1, AC-3.1, AC-4.2 and UB-1; its design D1, D3, D7 and D8): a target
initialised as its own git repository whose git directory holds the root record in the ``json.dumps`` form of that
design's D1 (``write_root_record``), run in-process by ``run_main``, whose ``roots_calls`` wraps ``framework_roots``
in a counting stand-in only after asserting that the accessor has it (``count_framework_roots``). The unreadable-record
row (its AC-3.1, design D3) refuses ``Path.read_bytes`` of the record with a ``PermissionError``
(``refusing_record_reads``): a record that is a directory reads as holding nothing (its design D1), so only a refused
read reaches the resolver's ``OSError`` path. The ``.git``-file row (its UB-1, design D1) writes a ``.git`` file with no
``gitdir:`` line into a directory that git never initialised.

Issue #174 adds the record writer's rows (its AC-1.2; its design D3): ``refuse_root(*, root)`` and
``write_root_record(*, start, root)``, which every such row first asserts the accessor has with exactly those keywords,
keyword-only and required (``assert_has_record_writer``), so a missing writer fails it on that assertion. Each row's
checkouts are their own repositories under its temporary directory, every git call ``-C`` the repository it acts on
(``git_in``); "nothing written" is judged on every byte of the checkout, ``.git`` included (``tree_bytes``), where the
record and any temporary file beside it would land. A refused root is named by a message in one of ``root_texts``. The
property draws path texts — printable ASCII but ``/``, spaces and periods, non-ASCII, line ends — as the parts of a
root under a fresh directory of a module-scoped checkout (``record_clone``) or as a relative path, makes a drawn root a
directory only where its parts keep it under that directory (``makeable_under``), and takes today's reader as its
oracle: design D3's text for the root, written as the record by hand and read by ``framework_roots``
(``reads_back_as``).

Run: ``python scripts/run_tests.py src/payload/test/test_framework_settings.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import ast
import builtins
import contextlib
import errno
import importlib.util
import inspect
import itertools
import json
import logging
import os
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, FrozenSet, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

import hypothesis
import pytest
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
SCRIPT = SCRIPTS_DIR / "framework_settings.py"
MISSING_SCRIPT = f"{SCRIPT} does not exist: the settings accessor framework_settings.py is not written yet"
LOADED_NAME_PREFIX = "framework_settings_under_test_"
FRESH_MODULE_NAME = "framework_settings_fresh_and_unregistered"
_LOAD_COUNT = itertools.count()

#: The bound on every child process and every git call of the fixtures.
CHILD_TIMEOUT_SECONDS = 60
GIT_TIMEOUT_SECONDS = 60
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
OWNER_ONLY_MODE = 0o600
POSIX = "posix"
ISOLATED_FLAG = "-I"
COMMAND_FLAG = "-c"

# --- Files, relative to the project root, and the origins that name them --------------------------------------------
CONFIG_DIR = "config"
CREDENTIALS_DIR = "credentials"
PROJECT_FILE = "config/framework.json"
MACHINE_FILE = "config/framework.local.json"
DELIVERY_FILE = "config/delivery.json"
GITLAB_FILE = "config/gitlab.json"
TOKEN_FILE = "credentials/gitlab-pat.txt"
GITIGNORE_FILE = ".gitignore"
GIT_DIR_NAME = ".git"
GITLAB_IGNORED = (GITLAB_FILE, MACHINE_FILE, f"{CREDENTIALS_DIR}/")
ORIGIN_DEFAULT = "default"
TRUNK_BRANCH = "main"
REMOTE_ORIGIN = "origin"
TRUNK_REF = "refs/remotes/origin/main"
TRUNK_ORIGIN_PROJECT = f"{TRUNK_REF}:{PROJECT_FILE}"
TRUNK_ORIGIN_DELIVERY = f"{TRUNK_REF}:{DELIVERY_FILE}"
#: The object names one `git cat-file --batch` reads for a trunk read (design D6 step 4).
TRUNK_OBJECT_NAMES = frozenset({TRUNK_REF, TRUNK_ORIGIN_PROJECT, TRUNK_ORIGIN_DELIVERY})
#: The trunk ref when `delivery.trunk` is `develop` (AC-4.1: the ref is built from `delivery.trunk`).
DEVELOP_REF = "refs/remotes/origin/develop"
DEVELOP_ORIGIN_PROJECT = f"{DEVELOP_REF}:{PROJECT_FILE}"
BARE_NAME = "remote.git"
WORK_NAME = "work"

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
CAT_FILE_BATCH = [GIT_PROGRAM, "cat-file", "--batch"]
FIRST_COMMIT_MESSAGE = "Add the settings"
SECOND_COMMIT_MESSAGE = "Change the settings"
TRACKED_COMMIT_MESSAGE = "Track the GitLab settings"
DEVELOP_COMMIT_MESSAGE = "Change the settings on develop"
#: Hooks off for every git call the fixtures make, as `test_merge_steward.py` does: a machine-wide hooks directory
#: would otherwise run, or wait for input, on each commit and push.
NO_HOOKS = tempfile.mkdtemp(prefix="framework-settings-test-nohooks-")
IDENTITY = [
    "-c",
    f"core.hooksPath={NO_HOOKS}",
    "-c",
    "user.name=test",
    "-c",
    "user.email=test@example.invalid",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "init.defaultBranch=main",
]
#: The variables with which a parent git process points its children at its own repository (`git rev-parse
#: --local-env-vars`), as `merge_steward.GIT_LOCAL_ENV` lists them today.
GIT_LOCAL_ENV = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_CONFIG",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
    "GIT_DIR",
    "GIT_GRAFT_FILE",
    "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_INTERNAL_SUPER_PREFIX",
    "GIT_NAMESPACE",
    "GIT_NO_REPLACE_OBJECTS",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE",
    "GIT_WORK_TREE",
)
GIT_CONFIG_PREFIXES = ("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")

# --- Seams ----------------------------------------------------------------------------------------------------------
ATTRIBUTE_RUN = "run"
ATTRIBUTE_POPEN = "Popen"
ATTRIBUTE_REPLACE = "replace"
ATTRIBUTE_SLEEP = "sleep"
ATTRIBUTE_MKSTEMP = "mkstemp"
ATTRIBUTE_READ_BYTES = "read_bytes"
ATTRIBUTE_OPEN = "open"
# A replace that Windows refuses while another process holds the target open (CPython issue 90161): how often it is
# refused before it succeeds, how often the accessor tries it in all, the pause before try n + 1 (n times this many
# seconds), and the text of the refusal.
TRANSIENT_REFUSALS = 2
REPLACE_ATTEMPTS = 5
REPLACE_PAUSE_SECONDS = 0.05
REPLACE_REFUSED = "the target is open in another process"
# Inputs `json.loads` and `int` refuse with ValueError or RecursionError rather than a JSONDecodeError: more digits
# than the interpreter's default limit of 4300, and nesting deeper than its recursion limit.
HUGE_DIGITS = 5000
DEEP_NESTING = 200_000
ATTRIBUTE_READ_SETTINGS = "read_settings"
KWARG_ARGS = "args"
KWARG_INPUT = "input"
KWARG_SHELL = "shell"
KWARG_SRC = "src"
KWARG_DST = "dst"
KWARG_DIR = "dir"
KWARG_ROOT = "root"
#: `tempfile.mkstemp(suffix, prefix, dir, text)`: the position of `dir`.
MKSTEMP_DIR_POSITION = 2

# --- Namespaces, keys and members -----------------------------------------------------------------------------------
NAMESPACE_DELIVERY = "delivery"
NAMESPACE_GITLAB = "gitlab"
STEWARD_PREFIX = "delivery.steward."
COMMENT_MEMBER = "_comment"
TOKEN_MEMBER = "token"
MEMBER_MERGE = "merge"
TOKEN_FRAGMENT = "token"
KEY_MERGE = "delivery.merge"
KEY_VERIFICATION = "delivery.verification"
KEY_TRUNK = "delivery.trunk"
KEY_HOST = "delivery.host"
KEY_REMOTE = "delivery.remote"
KEY_STEWARD_OBJECT = "delivery.steward"
KEY_BATCH_SIZE = "delivery.steward.batch_size"
KEY_PARALLEL_TRAINS = "delivery.steward.parallel_trains"
KEY_REQUIRE_APPROVAL = "delivery.steward.require_approval"
KEY_REFERENCE_KEYWORDS = "delivery.steward.reference_keywords"
KEY_QUEUE_LABEL = "delivery.steward.queue_label"
KEY_HOSTNAME = "gitlab.hostname"
KEY_PROJECT_ID = "gitlab.project_id"
KEY_IN_PROGRESS_LABEL = "gitlab.in_progress_label"
KEY_TOKEN_TYPE = "gitlab.token_type"
KEY_UPDATE_MODE = "update.mode"
KEY_UPDATE_CHECK_INTERVAL_HOURS = "update.check_interval_hours"
KEY_UPDATE_MINIMUM_RELEASE_AGE_DAYS = "update.minimum_release_age_days"
KEY_UPDATE_SOURCE_URL = "update.source_url"
KEY_UNKNOWN_TOP = "speedy"
KEY_UNKNOWN_DELIVERY = "delivery.speed"
KEY_UNKNOWN_STEWARD = "delivery.steward.batch_sise"
KEY_UNKNOWN_GITLAB = "gitlab.colour"
PATH_GITLAB_TOKEN = "gitlab.token"
PATH_DELIVERY_COMMENT = "delivery._comment"
PATH_STEWARD_COMMENT = "delivery.steward._comment"
PATH_GITLAB_COMMENT = "gitlab._comment"
DELIVERY_KEYS = (KEY_MERGE, KEY_VERIFICATION, KEY_TRUNK, KEY_HOST, KEY_REMOTE)
GITLAB_KEYS = (KEY_HOSTNAME, KEY_PROJECT_ID, KEY_IN_PROGRESS_LABEL, KEY_TOKEN_TYPE)
#: The keys of issue #90's `update` namespace (its design D1), in schema order.
UPDATE_KEYS = (
    KEY_UPDATE_MODE,
    KEY_UPDATE_CHECK_INTERVAL_HOURS,
    KEY_UPDATE_MINIMUM_RELEASE_AGE_DAYS,
    KEY_UPDATE_SOURCE_URL,
)
MACHINE_KEYS = frozenset({KEY_TOKEN_TYPE})

# --- Values ---------------------------------------------------------------------------------------------------------
MODE_STEWARD = "steward"
MODE_DIRECT = "direct"
MODE_QUEUE = "queue"
VERIFICATION_WATCHER = "watcher"
HOST_GITLAB = "gitlab"
HOST_GITHUB = "github"
TOKEN_TYPE_PRIVATE = "private"
TOKEN_TYPE_BEARER = "bearer"
TOKEN_TYPE_JOB = "job"
TOKEN_TYPE_UNKNOWN = "sideways"
BRANCH_DEVELOP = "develop"
BRANCH_RELEASE = "release/next"
REMOTE_UPSTREAM = "upstream"
GITLAB_HOSTNAME = "gitlab.example.com"
OTHER_HOSTNAME = "gitlab-next.example.com"
PROJECT_ID_NUMBER = 42
PROJECT_ID_TEXT = "42"
PROJECT_PATH = "group/project"
IN_PROGRESS_VALUE = "doing"
BATCH_SIZE_VALUE = 2
BATCH_SIZE_TEXT = "4"
NEGATIVE_INTEGER = -1
NEGATIVE_INTEGER_TEXT = "-1"
UNPARSABLE_INTEGER = "four"
TRUE_TEXT = "true"
FALSE_TEXT = "false"
#: AC-3.4: texts a boolean key refuses; only `true` and `false` parse.
NOT_BOOLEAN_TEXTS = ("yes", "True", "1")
REFERENCE_WORD = "refs"
REFERENCE_LIST_TEXT = '["refs"]'
NOT_AN_OBJECT = "x"
UNKNOWN_VALUE = 1
UNKNOWN_STEWARD_VALUE = 3
COMMENT_TEXT = "kept as written"
ALTERNATIVE_SUFFIX = "-second"
THIRD_SUFFIX = "-third"
ALTERNATIVE_WORD = "second"
THIRD_WORD = "third"
CANARY_TEXT = "canary-text-0000"
NOT_JSON_BYTES = b"{not json " + CANARY_TEXT.encode(TEXT_ENCODING)
NOT_UTF8_BYTES = b'{"delivery": {"merge": "\xff"}}'
POSITION_FRAGMENT = "line 1"
SIMULATED_FAILURE = "simulated read-back failure"

# --- Tokens (all fake) ----------------------------------------------------------------------------------------------
TEST_TOKEN = "glpat-test-only-0000"  # pragma: allowlist secret
OTHER_TEST_TOKEN = "glpat-test-only-1111"  # pragma: allowlist secret
PLACEHOLDER_TOKEN = "PASTE_YOUR_GITLAB_TOKEN_HERE"
BLANK_TOKEN_TEXT = "  \n"
LINE_FEED = "\n"

# --- The CLI --------------------------------------------------------------------------------------------------------
CMD_SCHEMA = "schema"
CMD_GET = "get"
CMD_LIST = "list"
CMD_CHECK = "check"
CMD_SET = "set"
CMD_MIGRATE = "migrate"
CMD_UNKNOWN = "frobnicate"
OPT_JSON = "--json"
OPT_TRUNK = "--trunk"
EXIT_OK = 0
EXIT_SETTINGS_ERROR = 1
EXIT_USAGE = 2
TRACEBACK_MARK = "Traceback"
NOTHING_TO_MIGRATE = "nothing to migrate"
MIGRATE_WORD = "migrate"
GET_BATCH_SIZE_LINE = f"{BATCH_SIZE_VALUE} ({PROJECT_FILE})"
GET_MERGE_DEFAULT_LINE = f'"{MODE_DIRECT}" ({ORIGIN_DEFAULT})'
GET_MERGE_TRUNK_LINE = f'"{MODE_STEWARD}" ({TRUNK_ORIGIN_PROJECT})'
GET_MERGE_DEVELOP_LINE = f'"{MODE_STEWARD}" ({DEVELOP_ORIGIN_PROJECT})'
LINE_WROTE_PROJECT = f"wrote {PROJECT_FILE}"
LINE_DELETED_DELIVERY = f"deleted {DELIVERY_FILE}"
NO_OUTPUT = ""

# --- The framework root (issue #182) --------------------------------------------------------------------------------
#: The root record of issue #182's design D1, in a checkout's git common directory, and its one member.
ROOT_RECORD_FILE_NAME = "framework-root.json"
ROOT_MEMBER = "root"
TARGET_NAME = "target"
FRAMEWORK_ROOT_NAME = "framework-root"
MISSING_ROOT_NAME = "missing-root"
ATTRIBUTE_FRAMEWORK_ROOTS = "framework_roots"
MISSING_FRAMEWORK_ROOTS = "the accessor has no framework_roots (issue #182, design D3)"
#: `get delivery.merge` from a configured target: the root's value, its origin relative to the root (design D8).
GET_MERGE_ROOT_LINE = f'"{MODE_STEWARD}" ({PROJECT_FILE})'
#: The `strerror` of the `PermissionError` the stand-in for `Path.read_bytes` raises for the root record: the reason
#: design D3's message carries.
UNREADABLE_RECORD_REASON = "the root record is refused by the test's read stand-in"
#: A directory whose `.git` is a file, and the contents of such a file that hold no `gitdir:` line (design D1): empty,
#: other text, and the word without its colon. Such a directory has no git directory, so it is not configured.
GIT_FILE_DIRECTORY_NAME = "git-file-without-gitdir"
GIT_FILES_WITHOUT_GITDIR: Tuple[bytes, ...] = (b"", b"not a pointer to a git directory\n", b"gitdir ../other/.git\n")
GIT_FILE_CASE_IDS: Tuple[str, ...] = ("empty", "other-text", "gitdir-without-colon")

# --- The record writer (issue #174) ---------------------------------------------------------------------------------
#: Issue #174's design D3: the judge `refuse_root(*, root)` and the writer `write_root_record(*, start, root)`, each by
#: the keywords it takes, every one keyword-only and required.
ATTRIBUTE_REFUSE_ROOT = "refuse_root"
ATTRIBUTE_WRITE_ROOT_RECORD = "write_root_record"
KEYWORD_ROOT = "root"
KEYWORD_START = "start"
WRITER_KEYWORDS: Dict[str, FrozenSet[str]] = {
    ATTRIBUTE_REFUSE_ROOT: frozenset({KEYWORD_ROOT}),
    ATTRIBUTE_WRITE_ROOT_RECORD: frozenset({KEYWORD_START, KEYWORD_ROOT}),
}
DIRECTORY_FLAG = "-C"
OTHER_FRAMEWORK_ROOT_NAME = "other-framework-root"
USABLE_ROOT_NAME = "usable-root"
RELATIVE_ROOT_NAME = "relative-framework-root"
LINKED_WORKTREE_NAME = "linked"
LINKED_BRANCH = "linked-worktree"
WORKTREES_DIR_NAME = "worktrees"
EMPTY_COMMIT_MESSAGE = "Start the history"
PLAIN_DIRECTORY_NAME = "not-a-checkout"
SUBDIRECTORY_NAME = "subdirectory"
START_PLAIN = "plain-directory"
START_SUBDIRECTORY = "subdirectory-of-a-checkout"
#: How a refusal row makes its root before it runs: a directory it then asserts exists, so the root's text alone is at
#: fault; a directory where the platform allows the name (Windows takes no control character, and trims a trailing
#: space only from a path's last part, so an inner part ending in one names no directory there); nothing.
MAKE_DIRECTORY = "make"
TRY_DIRECTORY = "try"
NO_DIRECTORY = "none"
SPACE = " "
PERIOD = "."
CARRIAGE_RETURN = "\r"
PART_SEPARATOR = "/"
BELL = "\x07"
DELETE = "\x7f"
NON_ASCII_LETTER = "\u00e9"
#: The record's printable ASCII (issue #182 design D1), and the first code point past ASCII.
FIRST_PRINTABLE = ord(" ")
LAST_PRINTABLE = ord("~")
FIRST_NON_ASCII = 0x80
#: The property's sizes: each example writes and removes the record twice and makes at most one directory.
WRITER_PROPERTY_EXAMPLES = 200
PART_MAX_SIZE = 8
PARTS_MAX_SIZE = 3
#: Three absolute roots to one relative one: a relative root is refused whatever its text.
ABSOLUTE_DRAWS: Tuple[bool, ...] = (True, True, True, False)
RECORD_CLONE_BASE_NAME = "record-clone"
ROOTS_DIR_NAME = "roots"

#: Issue #174 design D3: a root the writer refuses, (its parts, whether it lies under the row's directory or is relative
#: to it, the working directory, and how the row makes it first).
REFUSED_ROOT_CASES = (
    pytest.param((RELATIVE_ROOT_NAME,), False, MAKE_DIRECTORY, id="relative-path"),
    pytest.param((f"frame{BELL}work",), True, TRY_DIRECTORY, id="control-character"),
    pytest.param((f"frame{DELETE}work",), True, MAKE_DIRECTORY, id="delete-character"),
    pytest.param((f"frame{LINE_FEED}work",), True, TRY_DIRECTORY, id="line-feed"),
    pytest.param((f"trailing-space{SPACE}",), True, MAKE_DIRECTORY, id="part-ending-in-a-space"),
    pytest.param((f"trailing-period{PERIOD}",), True, MAKE_DIRECTORY, id="part-ending-in-a-period"),
    pytest.param((f"inner-space{SPACE}", USABLE_ROOT_NAME), True, TRY_DIRECTORY, id="inner-part-ending-in-a-space"),
    pytest.param((MISSING_ROOT_NAME,), True, NO_DIRECTORY, id="missing-directory"),
)

# --- The schema document ------------------------------------------------------------------------------------------
FIELD_KEY = "key"
FIELD_TYPE = "type"
FIELD_DEFAULT = "default"
FIELD_ALLOWED = "allowed"
FIELD_MEANING = "meaning"
FIELD_SCOPE = "scope"
SCHEMA_FIELDS = frozenset({FIELD_KEY, FIELD_TYPE, FIELD_DEFAULT, FIELD_ALLOWED, FIELD_MEANING, FIELD_SCOPE})
FIELD_VALUE = "value"
FIELD_ORIGIN = "origin"
LIST_FIELDS = frozenset({FIELD_VALUE, FIELD_ORIGIN})
SCOPE_PROJECT = "project"
SCOPE_MACHINE = "machine"
SCOPES = (SCOPE_PROJECT, SCOPE_MACHINE)
KIND_STRING = "string"
KIND_INTEGER = "integer"
KIND_BOOLEAN = "boolean"
KIND_STRING_LIST = "string-list"
KIND_STRING_OR_INTEGER = "string-or-integer"
#: The names the AST scan refuses in the accessor (design D1: no dataclass and no NamedTuple).
FORBIDDEN_CONSTRUCTS = frozenset({"dataclass", "dataclasses", "NamedTuple"})

# --- Today's defaults: the UB-2 oracle ------------------------------------------------------------------------------
#: Issue #100's exempt set (its design D1, AC-1.2): the steward key's name and its default, the three paths
#: `.gitattributes` merges with `merge=union`, and not `docs/forLLMConsumption.md` (design D2).
STEWARD_OVERLAP_EXEMPT_PATHS = "overlap_exempt_paths"
EXEMPT_FINDINGS_LEDGER = "docs/findings-ledger.md"
EXEMPT_LESSONS_LEARNED = "docs/lessons-learned.md"
EXEMPT_ARCHIVE = "docs/archive/*.md"
TODAYS_OVERLAP_EXEMPT_PATHS: List[str] = [EXEMPT_FINDINGS_LEDGER, EXEMPT_LESSONS_LEARNED, EXEMPT_ARCHIVE]
#: Issue #102's number of stacked batches in flight (its design D1, AC-1.1): the steward key's name and its default,
#: an integer, so its kind is integer and, being no machine key, its scope project.
STEWARD_BATCHES_IN_FLIGHT = "batches_in_flight"
TODAYS_BATCHES_IN_FLIGHT = 2
#: A literal copy of today's `merge_steward.STEWARD_DEFAULTS`, in its order, then issue #100's exempt set, then issue
#: #102's batches in flight as the last key (each design's D1: last, so the schema order before it is unchanged).
TODAYS_STEWARD_DEFAULTS: Dict[str, object] = {
    "queue_label": "queue",
    "failed_label": "queue-failed",
    "conflict_label": "queue-conflict",
    "retried_label": "queue-retried",
    "hold_label": "do-not-merge",
    "rework_label": "needs-rework",
    "awaiting_label": "awaiting-verification",
    "verified_label": "verified",
    "verification_failed_label": "verification-failed",
    "closeout_label": "needs-closeout",
    "reverify_label": "reverify",
    "in_progress_label": "in-progress",
    "batch_size": 4,
    "parallel_trains": True,
    "train_prefix": "steward/train-",
    "require_pr_ci": True,
    "require_approval": False,
    "retry_culprit_once": True,
    "ci_workflow": "ci.yml",
    "deploy_workflow": "",
    "steward_workflow": "merge-steward.yml",
    "dispatch_grace_minutes": 10,
    "train_timeout_minutes": 240,
    "git_user_name": "merge-steward",
    "git_user_email": "merge-steward@noreply.invalid",
    "github_api": "",
    "gitlab_url": "",
    "gitlab_project": "",
    "cookie_file": "",
    "status_label": "delivery-status",
    "landing_grace_minutes": 3,
    "reference_keywords": ["refs", "references"],
    STEWARD_OVERLAP_EXEMPT_PATHS: TODAYS_OVERLAP_EXEMPT_PATHS,
    STEWARD_BATCHES_IN_FLIGHT: TODAYS_BATCHES_IN_FLIGHT,
}
#: Every key to today's default, in the schema order of design D2: `hooklib.DELIVERY_DEFAULTS` with the steward's
#: `remote`, the steward rows, then the GitLab wrapper's keys (`hostname` and `project_id` unset), then the `update`
#: keys of issue #90's design D1.
TODAYS_DEFAULTS: Dict[str, object] = {
    KEY_MERGE: "direct",
    KEY_VERIFICATION: "session",
    KEY_TRUNK: "main",
    KEY_HOST: "",
    KEY_REMOTE: "origin",
    **{f"{STEWARD_PREFIX}{name}": value for name, value in TODAYS_STEWARD_DEFAULTS.items()},
    KEY_HOSTNAME: "",
    KEY_PROJECT_ID: "",
    KEY_IN_PROGRESS_LABEL: "in-progress",
    KEY_TOKEN_TYPE: "private",
    KEY_UPDATE_MODE: "ask",
    KEY_UPDATE_CHECK_INTERVAL_HOURS: 24,
    KEY_UPDATE_MINIMUM_RELEASE_AGE_DAYS: 2,
    KEY_UPDATE_SOURCE_URL: "",
}
#: The allowed values of design D2 and of issue #90's design D1; every other key has none.
EXPECTED_ALLOWED: Dict[str, Tuple[str, ...]] = {
    KEY_MERGE: ("steward", "direct"),
    KEY_VERIFICATION: ("watcher", "session", "none"),
    KEY_HOST: ("", "github", "gitlab"),
    KEY_TOKEN_TYPE: ("private", "bearer", "job"),
    KEY_UPDATE_MODE: ("auto", "ask", "off"),
}
EXPECTED_ALLOWED_SETS: Dict[str, Optional[FrozenSet[object]]] = {
    key: (frozenset(EXPECTED_ALLOWED[key]) if key in EXPECTED_ALLOWED else None) for key in TODAYS_DEFAULTS
}
EXPECTED_SCOPES: Dict[str, str] = {
    key: (SCOPE_MACHINE if key in MACHINE_KEYS else SCOPE_PROJECT) for key in TODAYS_DEFAULTS
}


def _kind_of(*, value: object) -> str:
    """The kind design D2 gives a key whose default is `value`."""
    if isinstance(value, bool):
        return KIND_BOOLEAN
    if isinstance(value, int):
        return KIND_INTEGER
    if isinstance(value, list):
        return KIND_STRING_LIST
    return KIND_STRING


#: The kind of every key (design D2): a steward key's is that of its default; `gitlab.project_id` is
#: string-or-integer.
EXPECTED_KINDS: Dict[str, str] = {
    **{key: _kind_of(value=value) for key, value in TODAYS_DEFAULTS.items()},
    KEY_PROJECT_ID: KIND_STRING_OR_INTEGER,
}

# --- The legacy files -----------------------------------------------------------------------------------------------
LEGACY_DELIVERY_VALUES: Dict[str, object] = {
    KEY_MERGE: MODE_STEWARD,
    KEY_VERIFICATION: VERIFICATION_WATCHER,
    KEY_TRUNK: BRANCH_DEVELOP,
    KEY_HOST: HOST_GITLAB,
    KEY_REMOTE: REMOTE_UPSTREAM,
    KEY_BATCH_SIZE: BATCH_SIZE_VALUE,
}
LEGACY_GITLAB_PROJECT_VALUES: Dict[str, object] = {
    KEY_HOSTNAME: GITLAB_HOSTNAME,
    KEY_PROJECT_ID: PROJECT_ID_NUMBER,
    KEY_IN_PROGRESS_LABEL: IN_PROGRESS_VALUE,
}
LEGACY_GITLAB_VALUES: Dict[str, object] = {**LEGACY_GITLAB_PROJECT_VALUES, KEY_TOKEN_TYPE: TOKEN_TYPE_BEARER}
LEGACY_GITLAB_WITH_TOKEN_VALUES: Dict[str, object] = {**LEGACY_GITLAB_VALUES, PATH_GITLAB_TOKEN: TEST_TOKEN}
#: A GitHub project's `config/delivery.json`: no GitLab file and no GitLab token beside it.
GITHUB_DELIVERY_VALUES: Dict[str, object] = {
    KEY_MERGE: MODE_STEWARD,
    KEY_HOST: HOST_GITHUB,
    KEY_BATCH_SIZE: BATCH_SIZE_VALUE,
}


# --- Documents and files --------------------------------------------------------------------------------------------


def nested(*, pairs: Mapping[str, object]) -> Dict[str, Any]:
    """The JSON object nested by key path that holds each dotted path of `pairs` at its value."""
    document: Dict[str, Any] = {}
    for dotted, value in pairs.items():
        *parents, leaf = dotted.split(".")
        level = document
        for part in parents:
            level = level.setdefault(part, {})
        level[leaf] = value
    return document


def legacy_document(*, namespace: str, pairs: Mapping[str, object]) -> Dict[str, Any]:
    """The object an old file holds for `namespace`: the members of `pairs` under that namespace, unwrapped."""
    document = nested(pairs=pairs).get(namespace, {})
    assert isinstance(document, dict), f"{namespace} is not an object in {pairs!r}"
    return document


def with_comment(*, document: Mapping[str, Any]) -> Dict[str, Any]:
    return {COMMENT_MEMBER: COMMENT_TEXT, **document}


def json_bytes(*, document: object) -> bytes:
    return (json.dumps(obj=document, indent=2, ensure_ascii=False) + LINE_FEED).encode(TEXT_ENCODING)


def write_bytes(*, path: Path, data: bytes) -> None:
    """Write `data` exactly (no newline translation), creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def write_json(*, path: Path, document: object) -> None:
    write_bytes(path=path, data=json_bytes(document=document))


def read_json(*, path: Path) -> Any:
    return json.loads(s=path.read_text(encoding=TEXT_ENCODING))


def lookup(*, document: Mapping[str, Any], key: str) -> Any:
    """The value at the dotted path `key` of a nested document."""
    level: Any = document
    for part in key.split("."):
        assert isinstance(level, dict) and part in level, f"{key} is not in {document!r}"
        level = level[part]
    return level


def snapshot(*, root: Path) -> Dict[str, Optional[bytes]]:
    """Every file (its bytes) and directory (None) under `root`, by POSIX path, outside `.git`."""
    found: Dict[str, Optional[bytes]] = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if relative.parts[0] == GIT_DIR_NAME:
            continue
        found[relative.as_posix()] = path.read_bytes() if path.is_file() else None
    return found


def tagged(*, values: Mapping[str, object]) -> Dict[str, Tuple[str, object]]:
    """Each value with its type name, so that `True` never equals `1` and `"4"` never equals `4`."""
    return {key: (type(value).__name__, value) for key, value in values.items()}


def assert_same(*, actual: object, expected: object, what: str) -> None:
    assert type(actual) is type(expected) and actual == expected, f"{what}: got {actual!r}, expected {expected!r}"


def same_file(*, root: Path, actual: object, relative: str) -> bool:
    """Whether `actual`, absolute or relative to `root`, is the file `relative` under `root`."""
    return (root / Path(str(actual))).resolve() == (root / relative).resolve()


def allowed_set(*, values: Optional[Sequence[object]]) -> Optional[FrozenSet[object]]:
    return None if values is None else frozenset(values)


def alternatives(*, key: str) -> List[object]:
    """Values of `key`'s kind other than its default, the second unlike the first where the kind has two."""
    default = TODAYS_DEFAULTS[key]
    allowed = EXPECTED_ALLOWED.get(key)
    if allowed is not None:
        return [value for value in allowed if value != default]
    if EXPECTED_KINDS[key] == KIND_STRING_OR_INTEGER:
        return [PROJECT_ID_NUMBER, PROJECT_PATH]
    if isinstance(default, bool):
        return [not default]
    if isinstance(default, int):
        return [default + 1, default + 2]
    if isinstance(default, list):
        return [[ALTERNATIVE_WORD], [THIRD_WORD]]
    return [f"{default}{ALTERNATIVE_SUFFIX}", f"{default}{THIRD_SUFFIX}"]


# --- Loading the accessor and running its CLI -----------------------------------------------------------------------


def load_accessor(*, name: Optional[str] = None) -> ModuleType:
    """`src/payload/scripts/framework_settings.py`, loaded by path afresh and not registered in `sys.modules`."""
    assert SCRIPT.exists(), MISSING_SCRIPT
    module_name = name or f"{LOADED_NAME_PREFIX}{next(_LOAD_COUNT)}"
    spec = importlib.util.spec_from_file_location(name=module_name, location=SCRIPT)
    assert spec is not None and spec.loader is not None, f"{SCRIPT} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    spec.loader.exec_module(module=module)
    return module


def registered_copies() -> List[str]:
    """The `sys.modules` names whose module is the accessor file."""
    target = SCRIPT.resolve()
    names: List[str] = []
    for name, module in list(sys.modules.items()):
        location = getattr(module, "__file__", None)
        if isinstance(location, str) and Path(location).name == SCRIPT.name and Path(location).resolve() == target:
            names.append(name)
    return sorted(names)


def describe(*, done: subprocess.CompletedProcess[str]) -> str:
    return f"exit {done.returncode}\n--- stdout\n{done.stdout}\n--- stderr\n{done.stderr}"


def run_cli(*, root: Path, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    """The accessor's CLI as a `sys.executable` child in `root`, bounded, its output captured."""
    assert SCRIPT.exists(), MISSING_SCRIPT
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(root),
        capture_output=True,
        text=True,
        encoding=TEXT_ENCODING,
        errors=DECODE_ERRORS,
        timeout=CHILD_TIMEOUT_SECONDS,
        check=False,
        stdin=subprocess.DEVNULL,
    )


def count_framework_roots(
    *, accessor: ModuleType, monkeypatch: pytest.MonkeyPatch, calls: List[Dict[str, Any]]
) -> None:
    """Wrap `accessor.framework_roots` for the rest of the test in a counting stand-in that appends each call's keyword
    arguments to `calls` and delegates to the real function (issue #182, AC-4.2). The accessor is asserted to have it
    first, so an accessor without the resolver fails on that assertion and is never patched."""
    assert hasattr(accessor, ATTRIBUTE_FRAMEWORK_ROOTS), MISSING_FRAMEWORK_ROOTS
    original: Callable[..., Any] = getattr(accessor, ATTRIBUTE_FRAMEWORK_ROOTS)

    def counting_framework_roots(*args: Any, **kwargs: Any) -> Any:
        calls.append(dict(kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(target=accessor, name=ATTRIBUTE_FRAMEWORK_ROOTS, value=counting_framework_roots)


def run_main(
    *,
    accessor: ModuleType,
    root: Path,
    argv: Sequence[str],
    monkeypatch: pytest.MonkeyPatch,
    roots_calls: Optional[List[Dict[str, Any]]] = None,
) -> object:
    """`main(argv=argv)` in-process with `root` as the working directory: its return value, or its exit code. Given
    `roots_calls`, `framework_roots` is first wrapped in the counting stand-in of `count_framework_roots`, which
    appends each call to that list."""
    monkeypatch.chdir(root)
    if roots_calls is not None:
        count_framework_roots(accessor=accessor, monkeypatch=monkeypatch, calls=roots_calls)
    try:
        return accessor.main(argv=list(argv))
    except SystemExit as exit_request:
        return exit_request.code


def assert_every_key_in_schema(*, accessor: ModuleType, keys: Sequence[str]) -> None:
    """Each of `keys` is a key of `accessor.SCHEMA`: a row that resolves every key through `Settings.value` asserts
    this first, so a key the schema lacks fails it on this assertion and not on the accessor's refusal."""
    names = [entry.name for entry in accessor.SCHEMA]
    missing = [key for key in keys if key not in names]
    assert missing == [], f"not in SCHEMA: {missing}"


def assert_token_absent(
    *, token: str, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str], what: str
) -> None:
    """No log record and neither stream of the run holds `token`."""
    streams = capsys.readouterr()
    assert token not in streams.out, f"{what}: stdout holds the token"
    assert token not in streams.err, f"{what}: stderr holds the token"
    assert token not in caplog.text, f"{what}: the log holds the token"
    for record in caplog.records:
        assert token not in record.getMessage(), f"{what}: a log record holds the token"
        assert token not in repr(record.args), f"{what}: a log record's arguments hold the token"


# --- Git fixtures ---------------------------------------------------------------------------------------------------


def git_env() -> Dict[str, str]:
    """This process's environment without the variables that point git at another repository."""
    return {
        name: value
        for name, value in os.environ.items()
        if name not in GIT_LOCAL_ENV and not name.startswith(GIT_CONFIG_PREFIXES)
    }


def git(*, cwd: Path, args: Sequence[str]) -> str:
    done = subprocess.run(
        [GIT_PROGRAM, *IDENTITY, *args],
        cwd=str(cwd),
        env=git_env(),
        capture_output=True,
        text=True,
        check=False,
        stdin=subprocess.DEVNULL,
        timeout=GIT_TIMEOUT_SECONDS,
    )
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed in {cwd}: {done.stderr}")
    return done.stdout.strip()


def init_repository(*, path: Path, ignored: Sequence[str]) -> Path:
    """`path` initialised as its own git repository, with a `.gitignore` naming `ignored` when there are any."""
    path.mkdir(parents=True, exist_ok=True)
    git(cwd=path, args=["init", "-b", TRUNK_BRANCH])
    if ignored:
        write_bytes(path=path / GITIGNORE_FILE, data="".join(f"{name}\n" for name in ignored).encode(TEXT_ENCODING))
    return path


def gitlab_repository(*, path: Path) -> Path:
    """A git repository whose `.gitignore` names `config/gitlab.json`, the machine file and `credentials/`."""
    return init_repository(path=path, ignored=GITLAB_IGNORED)


def checkout_with_bare_remote(*, base: Path, ignored: Sequence[str]) -> Path:
    """`base/work`, a repository whose `origin` is the bare repository `base/remote.git`."""
    base.mkdir(parents=True, exist_ok=True)
    bare = base / BARE_NAME
    git(cwd=base, args=["init", "--bare", "-b", TRUNK_BRANCH, str(bare)])
    work = init_repository(path=base / WORK_NAME, ignored=ignored)
    git(cwd=work, args=["remote", "add", REMOTE_ORIGIN, str(bare)])
    return work


def commit_and_push(*, work: Path, message: str) -> None:
    """Commit everything in `work` and push `main` to `origin`, so `refs/remotes/origin/main` is the commit."""
    git(cwd=work, args=["add", "-A"])
    git(cwd=work, args=["commit", "-q", "-m", message])
    git(cwd=work, args=["push", "-q", REMOTE_ORIGIN, TRUNK_BRANCH])
    git(cwd=work, args=["fetch", "-q", REMOTE_ORIGIN])


def pushed_checkout(*, base: Path, files: Mapping[str, bytes], ignored: Sequence[str]) -> Path:
    """A checkout with a bare `origin` whose `main` holds `files` (and the `.gitignore`)."""
    work = checkout_with_bare_remote(base=base, ignored=ignored)
    for relative, data in files.items():
        write_bytes(path=work / relative, data=data)
    commit_and_push(work=work, message=FIRST_COMMIT_MESSAGE)
    return work


def push_branch(*, work: Path, branch: str, files: Mapping[str, bytes], message: str) -> None:
    """Commit `files` on the new branch `branch` of `work` and push it to `origin`, so that
    `refs/remotes/origin/<branch>` is that commit while `refs/remotes/origin/main` stays where it was."""
    git(cwd=work, args=["checkout", "-q", "-b", branch])
    for relative, data in files.items():
        write_bytes(path=work / relative, data=data)
    git(cwd=work, args=["add", "-A"])
    git(cwd=work, args=["commit", "-q", "-m", message])
    git(cwd=work, args=["push", "-q", REMOTE_ORIGIN, branch])
    git(cwd=work, args=["fetch", "-q", REMOTE_ORIGIN])


def write_root_record(*, target: Path, value: str) -> Path:
    """The root record of issue #182's design D1 in `target`'s git directory, which `git init` made its common
    directory, holding `value` in the `json.dumps` form of that design's D1, as its D2 has the tests write it: the
    record's path."""
    record = target / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME
    write_bytes(path=record, data=json.dumps(obj={ROOT_MEMBER: value}).encode(TEXT_ENCODING))
    return record


def configured_target(*, base: Path, root_value: str) -> Tuple[Path, Path]:
    """`base/target`, its own git repository whose root record names `root_value`: the target and the record."""
    target = init_repository(path=base / TARGET_NAME, ignored=())
    return target, write_root_record(target=target, value=root_value)


def path_texts(*, path: Path) -> Set[str]:
    """The texts by which a message may name `path`: as given and resolved, each in the platform's and the `/` form."""
    return {text for form in (path, path.resolve()) for text in (str(form), form.as_posix())}


def names_path(*, text: str, path: Path) -> bool:
    """Whether `text` names `path` in one of its `path_texts`."""
    return any(form in text for form in path_texts(path=path))


# --- Seams ----------------------------------------------------------------------------------------------------------


class RecordedRun:
    """One `subprocess.run` call: its argument vector and its keyword arguments."""

    def __init__(self, *, argv: List[str], kwargs: Dict[str, Any]) -> None:
        self.argv = argv
        self.kwargs = kwargs


class ProcessRecord:
    """Every `subprocess.run` call and every process started while `recording_processes` is active."""

    def __init__(self) -> None:
        self.runs: List[RecordedRun] = []
        self.processes: List[List[str]] = []

    def git_processes(self) -> List[List[str]]:
        return [argv for argv in self.processes if argv and Path(argv[0]).stem.lower() == GIT_PROGRAM]


def _argv_of(*, args: Sequence[Any], kwargs: Mapping[str, Any]) -> List[str]:
    command = args[0] if args else kwargs.get(KWARG_ARGS, ())
    if isinstance(command, (str, bytes, os.PathLike)):
        return [os.fsdecode(command)]
    return [os.fsdecode(part) for part in command]


@contextlib.contextmanager
def recording_processes() -> Iterator[ProcessRecord]:
    """Record every `subprocess.run` call and every `subprocess.Popen`, delegating each to the real one."""
    record = ProcessRecord()
    original_run = subprocess.run
    original_popen = subprocess.Popen

    def recording_run(*args: Any, **kwargs: Any) -> Any:
        record.runs.append(RecordedRun(argv=_argv_of(args=args, kwargs=kwargs), kwargs=dict(kwargs)))
        return original_run(*args, **kwargs)

    def recording_popen(*args: Any, **kwargs: Any) -> Any:
        record.processes.append(_argv_of(args=args, kwargs=kwargs))
        return original_popen(*args, **kwargs)

    setattr(subprocess, ATTRIBUTE_RUN, recording_run)
    setattr(subprocess, ATTRIBUTE_POPEN, recording_popen)
    try:
        yield record
    finally:
        setattr(subprocess, ATTRIBUTE_RUN, original_run)
        setattr(subprocess, ATTRIBUTE_POPEN, original_popen)


class FileCallRecord:
    """Every `os.replace` (source, target) and every `tempfile.mkstemp` (its `dir`, the file it made)."""

    def __init__(self) -> None:
        self.replaced: List[Tuple[Path, Path]] = []
        self.temporary_dirs: List[Optional[Path]] = []
        self.temporary_files: List[Path] = []


def _argument(*, args: Sequence[Any], kwargs: Mapping[str, Any], name: str, position: int) -> Any:
    if name in kwargs:
        return kwargs[name]
    return args[position] if len(args) > position else None


@contextlib.contextmanager
def recording_file_calls() -> Iterator[FileCallRecord]:
    """Record every `os.replace` and every `tempfile.mkstemp`, delegating each to the real one."""
    record = FileCallRecord()
    original_replace = os.replace
    original_mkstemp = tempfile.mkstemp

    def spy_replace(*args: Any, **kwargs: Any) -> None:
        source = _argument(args=args, kwargs=kwargs, name=KWARG_SRC, position=0)
        target = _argument(args=args, kwargs=kwargs, name=KWARG_DST, position=1)
        record.replaced.append((Path(os.fsdecode(source)), Path(os.fsdecode(target))))
        original_replace(*args, **kwargs)

    def spy_mkstemp(*args: Any, **kwargs: Any) -> Any:
        directory = _argument(args=args, kwargs=kwargs, name=KWARG_DIR, position=MKSTEMP_DIR_POSITION)
        record.temporary_dirs.append(None if directory is None else Path(os.fsdecode(directory)))
        made = original_mkstemp(*args, **kwargs)
        record.temporary_files.append(Path(os.fsdecode(made[1])))
        return made

    setattr(os, ATTRIBUTE_REPLACE, spy_replace)
    setattr(tempfile, ATTRIBUTE_MKSTEMP, spy_mkstemp)
    try:
        yield record
    finally:
        setattr(os, ATTRIBUTE_REPLACE, original_replace)
        setattr(tempfile, ATTRIBUTE_MKSTEMP, original_mkstemp)


class OpenRecord:
    """Every path given to `Path.read_bytes`, `Path.open` or `open` while `recording_opens` is active."""

    def __init__(self) -> None:
        self.paths: List[Path] = []

    def opened(self) -> Set[Path]:
        """The paths recorded, resolved."""
        return {path.resolve() for path in self.paths}


@contextlib.contextmanager
def recording_opens() -> Iterator[OpenRecord]:
    """Record every file opened through `Path.read_bytes`, `Path.open` or `open`, delegating each to the real one."""
    record = OpenRecord()
    original_read_bytes: Callable[..., bytes] = Path.read_bytes
    original_path_open: Callable[..., Any] = Path.open
    original_open: Callable[..., Any] = builtins.open

    def spy_read_bytes(self: Path) -> bytes:
        record.paths.append(self)
        return original_read_bytes(self)

    def spy_path_open(self: Path, *args: Any, **kwargs: Any) -> Any:
        record.paths.append(self)
        return original_path_open(self, *args, **kwargs)

    def spy_open(file: Any, *args: Any, **kwargs: Any) -> Any:
        if isinstance(file, (str, bytes, os.PathLike)):
            record.paths.append(Path(os.fsdecode(file)))
        return original_open(file, *args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=Path, name=ATTRIBUTE_READ_BYTES, value=spy_read_bytes)
        patch.setattr(target=Path, name=ATTRIBUTE_OPEN, value=spy_path_open)
        patch.setattr(target=builtins, name=ATTRIBUTE_OPEN, value=spy_open)
        yield record


def object_names(*, run: RecordedRun) -> FrozenSet[str]:
    """The object names a `git cat-file --batch` call sent on its standard input."""
    raw = run.kwargs.get(KWARG_INPUT)
    text = raw.decode(TEXT_ENCODING) if isinstance(raw, bytes) else str(raw)
    return frozenset(line for line in text.splitlines() if line)


def _identifiers(*, node: ast.AST) -> List[str]:
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, ast.Attribute):
        return [node.attr]
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if isinstance(node, ast.ImportFrom):
        return [node.module or "", *(alias.name for alias in node.names)]
    return []


def forbidden_constructs(*, tree: ast.AST) -> List[str]:
    """Each use of a dataclass or a NamedTuple in `tree`, with its line."""
    return [
        f"{name} (line {getattr(node, 'lineno', '?')})"
        for node in ast.walk(tree)
        for name in _identifiers(node=node)
        if name.split(".")[0] in FORBIDDEN_CONSTRUCTS
    ]


# --- Case tables ----------------------------------------------------------------------------------------------------

#: AC-3.1: (the file, its bytes, what the message names, what it must not hold, the number of details or None).
REFUSED_FILE_CASES = (
    pytest.param(
        PROJECT_FILE,
        json_bytes(document={KEY_UNKNOWN_TOP: UNKNOWN_VALUE}),
        (PROJECT_FILE, KEY_UNKNOWN_TOP),
        (),
        None,
        id="unknown-top-level-member",
    ),
    pytest.param(
        PROJECT_FILE,
        json_bytes(document=nested(pairs={KEY_UNKNOWN_DELIVERY: UNKNOWN_VALUE})),
        (PROJECT_FILE, KEY_UNKNOWN_DELIVERY),
        (),
        None,
        id="unknown-delivery-key",
    ),
    pytest.param(
        PROJECT_FILE,
        json_bytes(document=nested(pairs={KEY_UNKNOWN_STEWARD: UNKNOWN_STEWARD_VALUE})),
        (PROJECT_FILE, KEY_UNKNOWN_STEWARD),
        (),
        None,
        id="unknown-steward-key",
    ),
    pytest.param(
        PROJECT_FILE,
        json_bytes(document=nested(pairs={KEY_BATCH_SIZE: BATCH_SIZE_TEXT})),
        (PROJECT_FILE, KEY_BATCH_SIZE),
        (),
        None,
        id="integer-given-a-string",
    ),
    pytest.param(
        PROJECT_FILE,
        json_bytes(document=nested(pairs={KEY_BATCH_SIZE: True})),
        (PROJECT_FILE, KEY_BATCH_SIZE),
        (),
        None,
        id="integer-given-a-boolean",
    ),
    pytest.param(
        PROJECT_FILE,
        json_bytes(document=nested(pairs={KEY_MERGE: MODE_QUEUE})),
        (PROJECT_FILE, KEY_MERGE),
        (),
        None,
        id="value-not-allowed",
    ),
    pytest.param(
        PROJECT_FILE,
        json_bytes(document={NAMESPACE_DELIVERY: []}),
        (PROJECT_FILE, NAMESPACE_DELIVERY),
        (),
        None,
        id="namespace-given-a-list",
    ),
    pytest.param(
        PROJECT_FILE,
        json_bytes(document=nested(pairs={KEY_STEWARD_OBJECT: NOT_AN_OBJECT})),
        (PROJECT_FILE, KEY_STEWARD_OBJECT),
        (),
        None,
        id="object-key-given-a-string",
    ),
    pytest.param(
        PROJECT_FILE,
        json_bytes(document=nested(pairs={KEY_MERGE: {KEY_UNKNOWN_TOP: UNKNOWN_VALUE}})),
        (PROJECT_FILE, KEY_MERGE),
        (),
        None,
        id="value-given-an-object",
    ),
    pytest.param(
        MACHINE_FILE,
        json_bytes(document=nested(pairs={KEY_MERGE: MODE_STEWARD})),
        (MACHINE_FILE, KEY_MERGE),
        (),
        None,
        id="project-key-in-the-machine-file",
    ),
    pytest.param(
        PROJECT_FILE,
        NOT_JSON_BYTES,
        (PROJECT_FILE, POSITION_FRAGMENT),
        (CANARY_TEXT,),
        None,
        id="not-json-reported-by-position",
    ),
    pytest.param(PROJECT_FILE, NOT_UTF8_BYTES, (PROJECT_FILE,), (), None, id="not-utf-8"),
    pytest.param(
        PROJECT_FILE,
        json_bytes(
            document=nested(
                pairs={KEY_UNKNOWN_TOP: UNKNOWN_VALUE, KEY_MERGE: MODE_QUEUE, KEY_BATCH_SIZE: BATCH_SIZE_TEXT}
            )
        ),
        (PROJECT_FILE, KEY_UNKNOWN_TOP, KEY_MERGE, KEY_BATCH_SIZE),
        (),
        3,
        id="three-problems-three-details",
    ),
)

#: AC-3.4: (the key, the text, what the refusal names, whether the machine file holds a problem).
REFUSED_SET_CASES = (
    pytest.param(KEY_UNKNOWN_DELIVERY, BATCH_SIZE_TEXT, (KEY_UNKNOWN_DELIVERY,), False, id="unknown-key"),
    pytest.param(KEY_MERGE, MODE_QUEUE, (KEY_MERGE,), False, id="value-not-allowed"),
    pytest.param(KEY_BATCH_SIZE, UNPARSABLE_INTEGER, (KEY_BATCH_SIZE,), False, id="value-not-parsed"),
    pytest.param(KEY_TRUNK, BRANCH_DEVELOP, (MACHINE_FILE, KEY_MERGE), True, id="other-file-holds-a-problem"),
)

#: AC-3.3: each kind's parse, (the key, the text, the value written).
PARSE_CASES: Tuple[Tuple[str, str, object], ...] = (
    (KEY_REQUIRE_APPROVAL, TRUE_TEXT, True),
    (KEY_PARALLEL_TRAINS, FALSE_TEXT, False),
    (KEY_BATCH_SIZE, NEGATIVE_INTEGER_TEXT, NEGATIVE_INTEGER),
    (KEY_REFERENCE_KEYWORDS, REFERENCE_LIST_TEXT, [REFERENCE_WORD]),
    (KEY_PROJECT_ID, PROJECT_ID_TEXT, PROJECT_ID_NUMBER),
    (KEY_PROJECT_ID, PROJECT_PATH, PROJECT_PATH),
    (KEY_TRUNK, BRANCH_RELEASE, BRANCH_RELEASE),
)

#: AC-4.4: a `delivery.remote` or `delivery.trunk` that could split a stdin line or name another revision.
UNSAFE_REF_VALUES: Tuple[Tuple[str, str], ...] = (
    (KEY_TRUNK, "main\nx"),
    (KEY_TRUNK, "a b"),
    (KEY_TRUNK, "a\tb"),
    (KEY_TRUNK, "a\x01b"),
    (KEY_TRUNK, "a:b"),
    (KEY_TRUNK, "main~1"),
    (KEY_TRUNK, "main^"),
    (KEY_TRUNK, "a?b"),
    (KEY_TRUNK, "a*b"),
    (KEY_TRUNK, "a[b"),
    (KEY_TRUNK, "a\\b"),
    (KEY_TRUNK, "a..b"),
    (KEY_TRUNK, "main@{1}"),
    (KEY_REMOTE, "up stream"),
    (KEY_REMOTE, "up:stream"),
)

#: AC-4.4: a multi-line blob, one of whose lines looks like a `cat-file` answer of its own.
MULTI_LINE_PROJECT_BODY = "\n".join(
    (
        "{",
        f'  "{COMMENT_MEMBER}":',
        f'    "{TRUNK_ORIGIN_DELIVERY} missing",',
        f'  "{NAMESPACE_DELIVERY}": {{',
        f'    "{MEMBER_MERGE}": "{MODE_STEWARD}"',
        "  }",
        "}",
        "",
    )
).encode(TEXT_ENCODING)
#: AC-4.4: a blob with no trailing line feed, read by its exact size.
EXACT_SIZE_PROJECT_BODY = json.dumps(obj=nested(pairs={KEY_MERGE: MODE_DIRECT}), separators=(",", ":")).encode(
    TEXT_ENCODING
)

#: AC-5.9: (delivery.json's pairs, gitlab.json's extra pairs, the token file's text or None, what the refusal names).
REFUSED_MIGRATION_CASES = (
    pytest.param(
        {KEY_MERGE: MODE_STEWARD, KEY_UNKNOWN_DELIVERY: UNKNOWN_VALUE},
        {},
        None,
        (KEY_UNKNOWN_DELIVERY, DELIVERY_FILE),
        id="unknown-delivery-key",
    ),
    pytest.param({KEY_MERGE: MODE_QUEUE}, {}, None, (KEY_MERGE, DELIVERY_FILE), id="delivery-value-refused"),
    pytest.param(
        {KEY_MERGE: MODE_STEWARD},
        {KEY_UNKNOWN_GITLAB: UNKNOWN_VALUE},
        None,
        (KEY_UNKNOWN_GITLAB, GITLAB_FILE),
        id="unknown-gitlab-key",
    ),
    pytest.param(
        {KEY_MERGE: MODE_STEWARD},
        {KEY_TOKEN_TYPE: TOKEN_TYPE_UNKNOWN},
        None,
        (KEY_TOKEN_TYPE, GITLAB_FILE),
        id="gitlab-value-refused",
    ),
    pytest.param(
        {KEY_MERGE: MODE_STEWARD},
        {KEY_TOKEN_TYPE: TOKEN_TYPE_BEARER},
        OTHER_TEST_TOKEN + LINE_FEED,
        (KEY_TOKEN_TYPE,),
        id="the-run-would-change-the-token-type",
    ),
)

#: AC-3.1 (verifier R6): a new file whose JSON is no object, (the file, the value it holds).
NON_OBJECT_NEW_FILE_CASES = (
    pytest.param(PROJECT_FILE, [], id="project-file-an-array"),
    pytest.param(PROJECT_FILE, NOT_AN_OBJECT, id="project-file-a-string"),
    pytest.param(MACHINE_FILE, [], id="machine-file-an-array"),
    pytest.param(MACHINE_FILE, NOT_AN_OBJECT, id="machine-file-a-string"),
)

#: AC-5.3 (verifier R5): an old file whose JSON is no object, (the file, its namespace, a key of it, the value).
NON_OBJECT_OLD_FILE_CASES = (
    pytest.param(DELIVERY_FILE, NAMESPACE_DELIVERY, KEY_MERGE, [], id="delivery-json-an-array"),
    pytest.param(DELIVERY_FILE, NAMESPACE_DELIVERY, KEY_MERGE, NOT_AN_OBJECT, id="delivery-json-a-string"),
    pytest.param(GITLAB_FILE, NAMESPACE_GITLAB, KEY_HOSTNAME, [], id="gitlab-json-an-array"),
)


# --- AC-1: the schema -----------------------------------------------------------------------------------------------


def test_the_schema_holds_exactly_the_delivery_gitlab_and_update_keys() -> None:
    """AC-1.1, AC-1.2: one entry per key, with a meaning, a scope and a known kind; the token is no key."""
    accessor = load_accessor()
    names = [key.name for key in accessor.SCHEMA]
    expected = (
        set(DELIVERY_KEYS)
        | {f"{STEWARD_PREFIX}{name}" for name in TODAYS_STEWARD_DEFAULTS}
        | set(GITLAB_KEYS)
        | set(UPDATE_KEYS)
    )
    assert set(names) == expected
    assert len(names) == len(set(names)), f"a key is defined twice: {names}"
    assert names == list(TODAYS_DEFAULTS), "the schema order is not design D2's"
    for key in accessor.SCHEMA:
        assert isinstance(key.meaning, str) and key.meaning.strip(), f"{key.name} has no meaning"
        assert key.scope in SCOPES, f"{key.name}: scope {key.scope!r}"
    assert {key.name: allowed_set(values=key.allowed) for key in accessor.SCHEMA} == EXPECTED_ALLOWED_SETS
    kinds = {entry[FIELD_KEY]: entry[FIELD_TYPE] for entry in accessor.schema_document()}
    assert kinds == EXPECTED_KINDS
    assert [name for name in names if TOKEN_FRAGMENT in name] == [KEY_TOKEN_TYPE]


def test_only_the_token_type_is_machine_scoped() -> None:
    """AC-1.3."""
    accessor = load_accessor()
    assert {key.name for key in accessor.SCHEMA if key.scope == SCOPE_MACHINE} == set(MACHINE_KEYS)
    assert {key.name for key in accessor.SCHEMA if key.scope == SCOPE_PROJECT} == set(TODAYS_DEFAULTS) - MACHINE_KEYS


def test_schema_json_prints_one_object_per_key(tmp_path: Path) -> None:
    """AC-1.4 (subprocess): one JSON array, one object of exactly six fields per key in schema order, exit 0."""
    accessor = load_accessor()
    done = run_cli(root=tmp_path, args=[CMD_SCHEMA, OPT_JSON])
    assert done.returncode == EXIT_OK, describe(done=done)
    document = json.loads(s=done.stdout)
    assert isinstance(document, list), describe(done=done)
    keys = [entry[FIELD_KEY] for entry in document]
    assert keys == [key.name for key in accessor.SCHEMA]
    assert keys == list(TODAYS_DEFAULTS)
    for entry in document:
        assert set(entry) == SCHEMA_FIELDS, entry
        assert isinstance(entry[FIELD_MEANING], str) and entry[FIELD_MEANING].strip(), entry
    assert tagged(values={entry[FIELD_KEY]: entry[FIELD_DEFAULT] for entry in document}) == tagged(
        values=TODAYS_DEFAULTS
    )
    assert {entry[FIELD_KEY]: entry[FIELD_TYPE] for entry in document} == EXPECTED_KINDS
    assert {entry[FIELD_KEY]: entry[FIELD_SCOPE] for entry in document} == EXPECTED_SCOPES
    assert {entry[FIELD_KEY]: allowed_set(values=entry[FIELD_ALLOWED]) for entry in document} == EXPECTED_ALLOWED_SETS


def test_every_default_is_todays(tmp_path: Path) -> None:
    """UB-2: every schema default, and every value read with no file, is today's default."""
    accessor = load_accessor()
    defaults = {key.name: key.default for key in accessor.SCHEMA}
    assert tagged(values=defaults) == tagged(values=TODAYS_DEFAULTS)
    assert tagged(values=accessor.defaults_under(prefix=STEWARD_PREFIX)) == tagged(values=TODAYS_STEWARD_DEFAULTS)
    settings = accessor.read_settings(root=tmp_path)
    assert tagged(values={key: settings.value(key=key) for key in TODAYS_DEFAULTS}) == tagged(values=TODAYS_DEFAULTS)
    assert {key: settings.origin(key=key) for key in TODAYS_DEFAULTS} == dict.fromkeys(TODAYS_DEFAULTS, ORIGIN_DEFAULT)


# --- AC-2: the resolution, the function and the CLI -----------------------------------------------------------------


@pytest.mark.parametrize("key", list(TODAYS_DEFAULTS))
def test_a_later_layer_wins_for_every_key(key: str, tmp_path: Path) -> None:
    """AC-2.1: default, then the project file, then the machine file; a project key in the machine file is refused."""
    accessor = load_accessor()
    assert key in [entry.name for entry in accessor.SCHEMA], f"{key} is not in SCHEMA"
    unset = accessor.read_settings(root=tmp_path)
    assert_same(actual=unset.value(key=key), expected=TODAYS_DEFAULTS[key], what=f"{key} with no file")
    assert unset.origin(key=key) == ORIGIN_DEFAULT
    values = alternatives(key=key)
    write_json(path=tmp_path / PROJECT_FILE, document=nested(pairs={key: values[0]}))
    project = accessor.read_settings(root=tmp_path)
    assert_same(actual=project.value(key=key), expected=values[0], what=f"{key} from the project file")
    assert project.origin(key=key) == PROJECT_FILE
    if key in MACHINE_KEYS:
        write_json(path=tmp_path / MACHINE_FILE, document=nested(pairs={key: values[1]}))
        machine = accessor.read_settings(root=tmp_path)
        assert_same(actual=machine.value(key=key), expected=values[1], what=f"{key} from the machine file")
        assert machine.origin(key=key) == MACHINE_FILE
    else:
        write_json(path=tmp_path / MACHINE_FILE, document=nested(pairs={key: values[0]}))
        with pytest.raises(accessor.SettingsError) as caught:
            accessor.read_settings(root=tmp_path)
        assert MACHINE_FILE in str(caught.value) and key in str(caught.value), str(caught.value)


def test_nested_files_and_comments_are_read(tmp_path: Path) -> None:
    """AC-2.2: `_comment` at every level is skipped; a file with one key resolves it and defaults the rest."""
    accessor = load_accessor()
    assert_every_key_in_schema(accessor=accessor, keys=list(TODAYS_DEFAULTS))
    pairs = {
        COMMENT_MEMBER: COMMENT_TEXT,
        PATH_DELIVERY_COMMENT: COMMENT_TEXT,
        PATH_STEWARD_COMMENT: COMMENT_TEXT,
        PATH_GITLAB_COMMENT: COMMENT_TEXT,
        KEY_BATCH_SIZE: BATCH_SIZE_VALUE,
    }
    write_json(path=tmp_path / PROJECT_FILE, document=nested(pairs=pairs))
    settings = accessor.read_settings(root=tmp_path)
    assert_same(actual=settings.value(key=KEY_BATCH_SIZE), expected=BATCH_SIZE_VALUE, what=KEY_BATCH_SIZE)
    assert settings.origin(key=KEY_BATCH_SIZE) == PROJECT_FILE
    rest = {key: value for key, value in TODAYS_DEFAULTS.items() if key != KEY_BATCH_SIZE}
    assert tagged(values={key: settings.value(key=key) for key in rest}) == tagged(values=rest)
    assert {key: settings.origin(key=key) for key in rest} == dict.fromkeys(rest, ORIGIN_DEFAULT)


def test_get_prints_the_value_and_its_origin(tmp_path: Path) -> None:
    """AC-2.3 (subprocess): one line, the value as JSON and its origin in parentheses, exit 0."""
    write_json(path=tmp_path / PROJECT_FILE, document=nested(pairs={KEY_BATCH_SIZE: BATCH_SIZE_VALUE}))
    done = run_cli(root=tmp_path, args=[CMD_GET, KEY_BATCH_SIZE])
    assert done.returncode == EXIT_OK, describe(done=done)
    assert done.stdout.splitlines() == [GET_BATCH_SIZE_LINE], describe(done=done)
    done = run_cli(root=tmp_path, args=[CMD_GET, KEY_MERGE])
    assert done.returncode == EXIT_OK, describe(done=done)
    assert done.stdout.splitlines() == [GET_MERGE_DEFAULT_LINE], describe(done=done)


def test_list_json_maps_every_key_to_value_and_origin(tmp_path: Path) -> None:
    """AC-2.4 (subprocess): every key in schema order, each with exactly `value` and `origin`, exit 0."""
    write_json(path=tmp_path / PROJECT_FILE, document=nested(pairs={KEY_MERGE: MODE_STEWARD}))
    done = run_cli(root=tmp_path, args=[CMD_LIST, OPT_JSON])
    assert done.returncode == EXIT_OK, describe(done=done)
    listing = json.loads(s=done.stdout)
    assert isinstance(listing, dict), describe(done=done)
    assert list(listing) == list(TODAYS_DEFAULTS)
    for key, entry in listing.items():
        assert set(entry) == LIST_FIELDS, f"{key}: {entry!r}"
    expected = {key: {FIELD_VALUE: value, FIELD_ORIGIN: ORIGIN_DEFAULT} for key, value in TODAYS_DEFAULTS.items()}
    expected[KEY_MERGE] = {FIELD_VALUE: MODE_STEWARD, FIELD_ORIGIN: PROJECT_FILE}
    assert listing == expected


def test_the_module_loads_by_path_unregistered_and_imports_from_its_directory(tmp_path: Path) -> None:
    """AC-2.5, AC-2.6: loaded by path with no `sys.modules` entry it works; a script imports it from its own
    directory; it defines no dataclass and no NamedTuple."""
    assert SCRIPT.exists(), MISSING_SCRIPT
    before = registered_copies()
    module = load_accessor(name=FRESH_MODULE_NAME)
    assert FRESH_MODULE_NAME not in sys.modules
    assert registered_copies() == before, "loading the accessor by path registered it in sys.modules"
    assert module.read_settings(root=tmp_path).value(key=KEY_MERGE) == MODE_DIRECT
    importer = "\n".join(
        (
            "import pathlib",
            "import sys",
            "sys.path.insert(0, sys.argv[1])",
            "import framework_settings",
            "settings = framework_settings.read_settings(root=pathlib.Path(sys.argv[2]))",
            "sys.stdout.write(str(settings.value(key=sys.argv[3])))",
        )
    )
    done = subprocess.run(
        [sys.executable, ISOLATED_FLAG, COMMAND_FLAG, importer, str(SCRIPTS_DIR), str(tmp_path), KEY_MERGE],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
        encoding=TEXT_ENCODING,
        errors=DECODE_ERRORS,
        timeout=CHILD_TIMEOUT_SECONDS,
        check=False,
        stdin=subprocess.DEVNULL,
    )
    assert done.returncode == EXIT_OK, describe(done=done)
    assert done.stdout == MODE_DIRECT, describe(done=done)
    tree = ast.parse(source=SCRIPT.read_text(encoding=TEXT_ENCODING), filename=str(SCRIPT))
    assert forbidden_constructs(tree=tree) == []


# --- AC-3: validation, check and set --------------------------------------------------------------------------------


@pytest.mark.parametrize(("relative", "data", "named", "hidden", "detail_count"), REFUSED_FILE_CASES)
def test_a_refused_file_names_the_file_and_every_key(
    relative: str,
    data: bytes,
    named: Tuple[str, ...],
    hidden: Tuple[str, ...],
    detail_count: Optional[int],
    tmp_path: Path,
) -> None:
    """AC-3.1: a settings error naming the file and each key at fault; an unreadable file by position only."""
    accessor = load_accessor()
    write_bytes(path=tmp_path / relative, data=data)
    with pytest.raises(accessor.SettingsError) as caught:
        accessor.read_settings(root=tmp_path)
    message = str(caught.value)
    details = repr(caught.value.details)
    for fragment in named:
        assert fragment in message, f"{fragment!r} is not named: {message}"
    for fragment in hidden:
        assert fragment not in message and fragment not in details, f"the file is quoted: {message}"
    if detail_count is not None:
        assert len(caught.value.details) == detail_count, details
        assert all(relative in str(detail) for detail in caught.value.details), details


def test_check_lists_every_problem_and_writes_nothing(tmp_path: Path) -> None:
    """AC-3.2 (subprocess): every problem of the files in effect on stderr, exit 1, nothing written; else exit 0
    naming the files; in legacy mode the old files are judged strictly."""
    broken = tmp_path / "broken"
    write_json(path=broken / PROJECT_FILE, document=nested(pairs={KEY_UNKNOWN_DELIVERY: UNKNOWN_VALUE}))
    write_json(path=broken / MACHINE_FILE, document=nested(pairs={KEY_MERGE: MODE_STEWARD}))
    before = snapshot(root=broken)
    done = run_cli(root=broken, args=[CMD_CHECK])
    assert done.returncode == EXIT_SETTINGS_ERROR, describe(done=done)
    for fragment in (PROJECT_FILE, KEY_UNKNOWN_DELIVERY, MACHINE_FILE, KEY_MERGE):
        assert fragment in done.stderr, describe(done=done)
    assert TRACEBACK_MARK not in done.stderr, describe(done=done)
    assert snapshot(root=broken) == before
    valid = tmp_path / "valid"
    write_json(path=valid / PROJECT_FILE, document=nested(pairs={KEY_MERGE: MODE_STEWARD}))
    write_json(path=valid / MACHINE_FILE, document=nested(pairs={KEY_TOKEN_TYPE: TOKEN_TYPE_JOB}))
    before = snapshot(root=valid)
    done = run_cli(root=valid, args=[CMD_CHECK])
    assert done.returncode == EXIT_OK, describe(done=done)
    assert PROJECT_FILE in done.stdout and MACHINE_FILE in done.stdout, describe(done=done)
    assert snapshot(root=valid) == before
    legacy_broken = tmp_path / "legacy-broken"
    write_json(path=legacy_broken / DELIVERY_FILE, document={MEMBER_MERGE: MODE_QUEUE})
    done = run_cli(root=legacy_broken, args=[CMD_CHECK])
    assert done.returncode == EXIT_SETTINGS_ERROR, describe(done=done)
    assert DELIVERY_FILE in done.stderr and KEY_MERGE in done.stderr, describe(done=done)
    legacy_valid = tmp_path / "legacy-valid"
    write_json(path=legacy_valid / DELIVERY_FILE, document={MEMBER_MERGE: MODE_STEWARD})
    done = run_cli(root=legacy_valid, args=[CMD_CHECK])
    assert done.returncode == EXIT_OK, describe(done=done)
    assert DELIVERY_FILE in done.stdout, describe(done=done)


@pytest.mark.parametrize(("relative", "document"), NON_OBJECT_NEW_FILE_CASES)
def test_a_new_file_holding_no_object_is_refused_by_check_and_read(
    relative: str,
    document: object,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.1, AC-3.2 (verifier R6): a project or machine file whose JSON is an array or a string is no settings file
    at its defaults: `check` exits 1 naming it and writes nothing, and `read_settings` raises naming it."""
    accessor = load_accessor()
    caplog.set_level(logging.DEBUG)
    write_json(path=tmp_path / relative, document=document)
    before = snapshot(root=tmp_path)
    code = run_main(accessor=accessor, root=tmp_path, argv=[CMD_CHECK], monkeypatch=monkeypatch)
    assert code == EXIT_SETTINGS_ERROR, f"check passed a {relative} holding {document!r}"
    assert relative in caplog.text, caplog.text
    assert snapshot(root=tmp_path) == before
    with pytest.raises(accessor.SettingsError) as caught:
        accessor.read_settings(root=tmp_path)
    assert relative in str(caught.value), str(caught.value)


def test_set_writes_the_scoped_file_and_keeps_other_members(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.3: the scoped file, created with its enclosing objects; every other member kept; the value parsed by
    kind; exit 0."""
    accessor = load_accessor()
    project = tmp_path / PROJECT_FILE
    machine = tmp_path / MACHINE_FILE
    assert not (tmp_path / CONFIG_DIR).exists()
    written = accessor.set_value(root=tmp_path, key=KEY_BATCH_SIZE, text=str(BATCH_SIZE_VALUE))
    assert same_file(root=tmp_path, actual=written, relative=PROJECT_FILE), written
    assert read_json(path=project) == nested(pairs={KEY_BATCH_SIZE: BATCH_SIZE_VALUE})
    assert not machine.exists()
    project_bytes = project.read_bytes()
    written = accessor.set_value(root=tmp_path, key=KEY_TOKEN_TYPE, text=TOKEN_TYPE_BEARER)
    assert same_file(root=tmp_path, actual=written, relative=MACHINE_FILE), written
    assert read_json(path=machine) == nested(pairs={KEY_TOKEN_TYPE: TOKEN_TYPE_BEARER})
    assert project.read_bytes() == project_bytes, "a machine-scoped set wrote the project file"
    kept = {
        COMMENT_MEMBER: COMMENT_TEXT,
        PATH_DELIVERY_COMMENT: COMMENT_TEXT,
        KEY_MERGE: MODE_STEWARD,
        KEY_BATCH_SIZE: BATCH_SIZE_VALUE,
    }
    write_json(path=project, document=nested(pairs=kept))
    accessor.set_value(root=tmp_path, key=KEY_TRUNK, text=BRANCH_DEVELOP)
    assert read_json(path=project) == nested(pairs={**kept, KEY_TRUNK: BRANCH_DEVELOP})
    for key, text, expected in PARSE_CASES:
        accessor.set_value(root=tmp_path, key=key, text=text)
        assert_same(actual=lookup(document=read_json(path=project), key=key), expected=expected, what=f"{key} {text}")
    code = run_main(
        accessor=accessor,
        root=tmp_path,
        argv=[CMD_SET, KEY_VERIFICATION, VERIFICATION_WATCHER],
        monkeypatch=monkeypatch,
    )
    assert code == EXIT_OK
    assert lookup(document=read_json(path=project), key=KEY_VERIFICATION) == VERIFICATION_WATCHER


@pytest.mark.parametrize(("key", "text", "named", "machine_problem"), REFUSED_SET_CASES)
def test_a_refused_set_leaves_both_files_unchanged(
    key: str,
    text: str,
    named: Tuple[str, ...],
    machine_problem: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.4: an unknown key, a refused value, or a problem left in either file: exit 1, both files unchanged."""
    accessor = load_accessor()
    caplog.set_level(logging.DEBUG)
    write_json(path=tmp_path / PROJECT_FILE, document=with_comment(document=nested(pairs={KEY_MERGE: MODE_STEWARD})))
    machine_pairs = {KEY_MERGE: MODE_STEWARD} if machine_problem else {KEY_TOKEN_TYPE: TOKEN_TYPE_JOB}
    write_json(path=tmp_path / MACHINE_FILE, document=nested(pairs=machine_pairs))
    before = snapshot(root=tmp_path)
    with pytest.raises(accessor.SettingsError):
        accessor.set_value(root=tmp_path, key=key, text=text)
    assert snapshot(root=tmp_path) == before
    code = run_main(accessor=accessor, root=tmp_path, argv=[CMD_SET, key, text], monkeypatch=monkeypatch)
    assert code == EXIT_SETTINGS_ERROR
    for fragment in named:
        assert fragment in caplog.text, f"{fragment!r} is not named: {caplog.text}"
    assert snapshot(root=tmp_path) == before


@pytest.mark.parametrize("text", NOT_BOOLEAN_TEXTS)
def test_set_refuses_a_boolean_text_other_than_true_or_false(
    text: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-3.4 (verifier R7): `set` of a boolean key to a text that is neither `true` nor `false` names the key,
    exits 1 and leaves the project file byte-for-byte unchanged."""
    accessor = load_accessor()
    caplog.set_level(logging.DEBUG)
    write_json(path=tmp_path / PROJECT_FILE, document=with_comment(document=nested(pairs={KEY_MERGE: MODE_STEWARD})))
    before = snapshot(root=tmp_path)
    code = run_main(
        accessor=accessor, root=tmp_path, argv=[CMD_SET, KEY_PARALLEL_TRAINS, text], monkeypatch=monkeypatch
    )
    assert code == EXIT_SETTINGS_ERROR, f"set {KEY_PARALLEL_TRAINS} {text!r} was accepted"
    assert KEY_PARALLEL_TRAINS in caplog.text, caplog.text
    assert snapshot(root=tmp_path) == before
    with pytest.raises(accessor.SettingsError) as caught:
        accessor.set_value(root=tmp_path, key=KEY_PARALLEL_TRAINS, text=text)
    assert KEY_PARALLEL_TRAINS in str(caught.value), str(caught.value)
    assert snapshot(root=tmp_path) == before


def test_set_of_a_project_key_in_legacy_mode_names_migrate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-3.5: beside an old file and no project file, a project key is refused naming `migrate` and nothing is
    written; a machine key is written to the machine file."""
    accessor = load_accessor()
    caplog.set_level(logging.DEBUG)
    delivery_only = tmp_path / "delivery-only"
    write_json(path=delivery_only / DELIVERY_FILE, document={MEMBER_MERGE: MODE_STEWARD})
    before = snapshot(root=delivery_only)
    with pytest.raises(accessor.SettingsError):
        accessor.set_value(root=delivery_only, key=KEY_MERGE, text=MODE_DIRECT)
    code = run_main(
        accessor=accessor, root=delivery_only, argv=[CMD_SET, KEY_MERGE, MODE_DIRECT], monkeypatch=monkeypatch
    )
    assert code == EXIT_SETTINGS_ERROR
    assert MIGRATE_WORD in caplog.text, caplog.text
    assert snapshot(root=delivery_only) == before
    caplog.clear()
    gitlab_only = tmp_path / "gitlab-only"
    write_json(
        path=gitlab_only / GITLAB_FILE,
        document=legacy_document(namespace=NAMESPACE_GITLAB, pairs={KEY_HOSTNAME: GITLAB_HOSTNAME}),
    )
    before = snapshot(root=gitlab_only)
    code = run_main(
        accessor=accessor, root=gitlab_only, argv=[CMD_SET, KEY_HOSTNAME, OTHER_HOSTNAME], monkeypatch=monkeypatch
    )
    assert code == EXIT_SETTINGS_ERROR
    assert MIGRATE_WORD in caplog.text, caplog.text
    assert snapshot(root=gitlab_only) == before
    code = run_main(
        accessor=accessor, root=gitlab_only, argv=[CMD_SET, KEY_TOKEN_TYPE, TOKEN_TYPE_JOB], monkeypatch=monkeypatch
    )
    assert code == EXIT_OK
    assert read_json(path=gitlab_only / MACHINE_FILE) == nested(pairs={KEY_TOKEN_TYPE: TOKEN_TYPE_JOB})
    assert not (gitlab_only / PROJECT_FILE).exists()
    assert (gitlab_only / GITLAB_FILE).read_bytes() == before[GITLAB_FILE]


def test_set_replaces_the_file_atomically_and_runs_no_git(tmp_path: Path) -> None:
    """AC-3.6: one `os.replace` from a `mkstemp` file in the target's directory onto the target; no git call."""
    accessor = load_accessor()
    project = tmp_path / PROJECT_FILE
    write_json(path=project, document=nested(pairs={KEY_MERGE: MODE_STEWARD}))
    with recording_processes() as processes, recording_file_calls() as files:
        accessor.set_value(root=tmp_path, key=KEY_TRUNK, text=BRANCH_DEVELOP)
    assert len(files.replaced) == 1, files.replaced
    source, target = files.replaced[0]
    assert target.resolve() == project.resolve()
    assert not source.exists(), f"{source} is left behind"
    assert source.parent.resolve() == project.parent.resolve(), source
    made_in_target_dir = [
        made.name for made in files.temporary_files if made.parent.resolve() == project.parent.resolve()
    ]
    assert source.name in made_in_target_dir, (source, files.temporary_files)
    assert processes.git_processes() == [], processes.git_processes()
    assert [run.argv for run in processes.runs] == []
    assert read_json(path=project) == nested(pairs={KEY_MERGE: MODE_STEWARD, KEY_TRUNK: BRANCH_DEVELOP})


class ReplaceRecord:
    """What the patched `os.replace` and `time.sleep` saw: the number of each replace call, and each pause asked for."""

    def __init__(self) -> None:
        self.calls: List[int] = []
        self.pauses: List[float] = []


def refusing_replace(*, monkeypatch: pytest.MonkeyPatch, refusals: int) -> ReplaceRecord:
    """Make `os.replace` raise PermissionError, as Windows does while another process holds the target open, for its
    first `refusals` calls, then delegate; `time.sleep` records the pause and returns at once."""
    original_replace = os.replace
    record = ReplaceRecord()

    def fake_replace(*args: Any, **kwargs: Any) -> None:
        record.calls.append(len(record.calls) + 1)
        if len(record.calls) <= refusals:
            raise PermissionError(REPLACE_REFUSED)
        original_replace(*args, **kwargs)

    monkeypatch.setattr(target=os, name=ATTRIBUTE_REPLACE, value=fake_replace)
    monkeypatch.setattr(target=time, name=ATTRIBUTE_SLEEP, value=record.pauses.append)
    return record


def growing_pauses(*, count: int) -> List[float]:
    """The pauses before tries 2 to `count + 1`: each one `REPLACE_PAUSE_SECONDS` longer than the one before."""
    return [REPLACE_PAUSE_SECONDS * attempt for attempt in range(1, count + 1)]


def test_set_retries_a_transient_replace_refusal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.3, AC-3.6 on Windows: a replace refused while another process holds the target open is tried again after a
    growing pause; the value lands and no temporary file is left."""
    accessor = load_accessor()
    project = tmp_path / PROJECT_FILE
    write_json(path=project, document=nested(pairs={KEY_MERGE: MODE_STEWARD}))
    record = refusing_replace(monkeypatch=monkeypatch, refusals=TRANSIENT_REFUSALS)
    accessor.set_value(root=tmp_path, key=KEY_TRUNK, text=BRANCH_DEVELOP)
    assert len(record.calls) == TRANSIENT_REFUSALS + 1, record.calls
    assert record.pauses == pytest.approx(growing_pauses(count=TRANSIENT_REFUSALS)), record.pauses
    assert read_json(path=project) == nested(pairs={KEY_MERGE: MODE_STEWARD, KEY_TRUNK: BRANCH_DEVELOP})
    assert sorted(path.name for path in project.parent.iterdir()) == [project.name]


def test_set_reports_a_lasting_replace_refusal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.6: a replace refused on every attempt, with a growing pause between attempts, is a settings error naming the
    file; the target keeps its bytes and no temporary file is left."""
    accessor = load_accessor()
    project = tmp_path / PROJECT_FILE
    write_json(path=project, document=nested(pairs={KEY_MERGE: MODE_STEWARD}))
    before = project.read_bytes()
    record = refusing_replace(monkeypatch=monkeypatch, refusals=REPLACE_ATTEMPTS)
    with pytest.raises(accessor.SettingsError) as raised:
        accessor.set_value(root=tmp_path, key=KEY_TRUNK, text=BRANCH_DEVELOP)
    assert len(record.calls) == REPLACE_ATTEMPTS, record.calls
    assert record.pauses == pytest.approx(growing_pauses(count=REPLACE_ATTEMPTS - 1)), record.pauses
    assert PROJECT_FILE in str(raised.value) and REPLACE_REFUSED in str(raised.value), raised.value
    assert project.read_bytes() == before
    assert sorted(path.name for path in project.parent.iterdir()) == [project.name]


def test_values_json_cannot_convert_are_settings_errors(tmp_path: Path) -> None:
    """AC-3.1, AC-3.7: a settings file holding an integer past the interpreter's default digit limit or nesting past
    its recursion limit, and an over-long integer or array given to `set`, are settings errors, not tracebacks."""
    accessor = load_accessor()
    project = tmp_path / PROJECT_FILE
    huge = "9" * HUGE_DIGITS
    deep = "[" * DEEP_NESTING + "]" * DEEP_NESTING
    huge_member = json.dumps(obj=nested(pairs={KEY_MERGE: MODE_STEWARD})).replace(f'"{MODE_STEWARD}"', huge)
    for text in (huge_member, deep):
        write_bytes(path=project, data=text.encode(TEXT_ENCODING))
        with pytest.raises(accessor.SettingsError) as raised:
            accessor.read_settings(root=tmp_path)
        assert PROJECT_FILE in str(raised.value), raised.value
    project.unlink()
    for key, text in ((KEY_BATCH_SIZE, huge), (KEY_REFERENCE_KEYWORDS, deep)):
        with pytest.raises(accessor.SettingsError) as raised:
            accessor.set_value(root=tmp_path, key=key, text=text)
        assert key in str(raised.value), raised.value
    assert not project.exists()


def test_the_exit_codes_and_no_traceback(tmp_path: Path) -> None:
    """AC-3.7 (subprocess): 0 on success, 1 on a settings error, 2 on a usage error; no traceback."""
    done = run_cli(root=tmp_path, args=[CMD_GET, KEY_MERGE])
    assert done.returncode == EXIT_OK, describe(done=done)
    done = run_cli(root=tmp_path, args=[CMD_UNKNOWN])
    assert done.returncode == EXIT_USAGE, describe(done=done)
    done = run_cli(root=tmp_path, args=[CMD_SET, KEY_MERGE, MODE_STEWARD, OPT_TRUNK])
    assert done.returncode == EXIT_USAGE, describe(done=done)
    for args in ([CMD_SET, KEY_MERGE, MODE_QUEUE], [CMD_GET, KEY_UNKNOWN_DELIVERY]):
        done = run_cli(root=tmp_path, args=args)
        assert done.returncode == EXIT_SETTINGS_ERROR, describe(done=done)
        assert TRACEBACK_MARK not in done.stderr, describe(done=done)
    write_bytes(path=tmp_path / PROJECT_FILE, data=NOT_JSON_BYTES)
    done = run_cli(root=tmp_path, args=[CMD_GET, KEY_MERGE])
    assert done.returncode == EXIT_SETTINGS_ERROR, describe(done=done)
    assert TRACEBACK_MARK not in done.stderr, describe(done=done)


# --- AC-4: --trunk --------------------------------------------------------------------------------------------------


def test_trunk_reads_the_project_layer_from_the_remote_ref(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-4.1: the project layer from `refs/remotes/origin/main:config/framework.json`, the machine file local."""
    accessor = load_accessor()
    work = pushed_checkout(
        base=tmp_path,
        files={PROJECT_FILE: json_bytes(document=nested(pairs={KEY_MERGE: MODE_STEWARD}))},
        ignored=(MACHINE_FILE,),
    )
    write_json(path=work / PROJECT_FILE, document=nested(pairs={KEY_MERGE: MODE_DIRECT}))
    write_json(path=work / MACHINE_FILE, document=nested(pairs={KEY_TOKEN_TYPE: TOKEN_TYPE_BEARER}))
    assert accessor.read_settings(root=work).value(key=KEY_MERGE) == MODE_DIRECT
    settings = accessor.read_settings(root=work, trunk=True)
    assert settings.value(key=KEY_MERGE) == MODE_STEWARD
    assert settings.origin(key=KEY_MERGE) == TRUNK_ORIGIN_PROJECT
    assert settings.value(key=KEY_TOKEN_TYPE) == TOKEN_TYPE_BEARER
    assert settings.origin(key=KEY_TOKEN_TYPE) == MACHINE_FILE
    capsys.readouterr()
    code = run_main(accessor=accessor, root=work, argv=[CMD_GET, KEY_MERGE, OPT_TRUNK], monkeypatch=monkeypatch)
    assert code == EXIT_OK
    assert capsys.readouterr().out.splitlines() == [GET_MERGE_TRUNK_LINE]
    code = run_main(accessor=accessor, root=work, argv=[CMD_LIST, OPT_JSON, OPT_TRUNK], monkeypatch=monkeypatch)
    assert code == EXIT_OK
    listing = json.loads(s=capsys.readouterr().out)
    assert listing[KEY_MERGE] == {FIELD_VALUE: MODE_STEWARD, FIELD_ORIGIN: TRUNK_ORIGIN_PROJECT}
    assert listing[KEY_TOKEN_TYPE] == {FIELD_VALUE: TOKEN_TYPE_BEARER, FIELD_ORIGIN: MACHINE_FILE}
    assert run_main(accessor=accessor, root=work, argv=[CMD_CHECK, OPT_TRUNK], monkeypatch=monkeypatch) == EXIT_OK


def test_check_trunk_judges_the_trunk_copy_not_the_checkouts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-4.1, AC-3.2 (verifier R1): the trunk's committed `config/framework.json` holds a refused value and the
    checkout's copy is valid: `check` exits 0, `check --trunk` exits 1 naming the trunk blob and the key."""
    accessor = load_accessor()
    caplog.set_level(logging.DEBUG)
    work = pushed_checkout(
        base=tmp_path,
        files={PROJECT_FILE: json_bytes(document=nested(pairs={KEY_MERGE: MODE_QUEUE}))},
        ignored=(MACHINE_FILE,),
    )
    write_json(path=work / PROJECT_FILE, document=nested(pairs={KEY_MERGE: MODE_STEWARD}))
    assert run_main(accessor=accessor, root=work, argv=[CMD_CHECK], monkeypatch=monkeypatch) == EXIT_OK
    caplog.clear()
    code = run_main(accessor=accessor, root=work, argv=[CMD_CHECK, OPT_TRUNK], monkeypatch=monkeypatch)
    assert code == EXIT_SETTINGS_ERROR, "check --trunk judged the checkout's valid copy, not the trunk's"
    assert TRUNK_ORIGIN_PROJECT in caplog.text and KEY_MERGE in caplog.text, caplog.text
    with pytest.raises(accessor.SettingsError) as caught:
        accessor.check_files(root=work, trunk=True)
    assert TRUNK_ORIGIN_PROJECT in str(caught.value), str(caught.value)


def test_trunk_reads_the_branch_delivery_trunk_names(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-4.1 (verifier R2): with `delivery.trunk` set to `develop` in the checkout, `--trunk` reads
    `refs/remotes/origin/develop`, never `refs/remotes/origin/main`, whose `delivery.merge` differs."""
    accessor = load_accessor()
    work = pushed_checkout(
        base=tmp_path,
        files={PROJECT_FILE: json_bytes(document=nested(pairs={KEY_MERGE: MODE_DIRECT}))},
        ignored=(MACHINE_FILE,),
    )
    develop_pairs = {KEY_MERGE: MODE_STEWARD, KEY_TRUNK: BRANCH_DEVELOP}
    push_branch(
        work=work,
        branch=BRANCH_DEVELOP,
        files={PROJECT_FILE: json_bytes(document=nested(pairs=develop_pairs))},
        message=DEVELOP_COMMIT_MESSAGE,
    )
    write_json(path=work / PROJECT_FILE, document=nested(pairs={KEY_TRUNK: BRANCH_DEVELOP}))
    local = accessor.read_settings(root=work)
    assert local.value(key=KEY_TRUNK) == BRANCH_DEVELOP
    assert local.value(key=KEY_MERGE) == MODE_DIRECT
    settings = accessor.read_settings(root=work, trunk=True)
    assert settings.value(key=KEY_MERGE) == MODE_STEWARD, f"read {settings.origin(key=KEY_MERGE)}"
    assert settings.origin(key=KEY_MERGE) == DEVELOP_ORIGIN_PROJECT
    capsys.readouterr()
    code = run_main(accessor=accessor, root=work, argv=[CMD_GET, KEY_MERGE, OPT_TRUNK], monkeypatch=monkeypatch)
    assert code == EXIT_OK
    assert capsys.readouterr().out.splitlines() == [GET_MERGE_DEVELOP_LINE]


def test_a_missing_trunk_ref_is_an_error_naming_it(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-4.2: a remote with no fetched `main` is a settings error naming the ref, never the checkout's value."""
    accessor = load_accessor()
    caplog.set_level(logging.DEBUG)
    work = checkout_with_bare_remote(base=tmp_path, ignored=(MACHINE_FILE,))
    write_json(path=work / PROJECT_FILE, document=nested(pairs={KEY_MERGE: MODE_STEWARD}))
    with pytest.raises(accessor.SettingsError) as caught:
        accessor.read_settings(root=work, trunk=True)
    assert TRUNK_REF in str(caught.value), str(caught.value)
    capsys.readouterr()
    code = run_main(accessor=accessor, root=work, argv=[CMD_GET, KEY_MERGE, OPT_TRUNK], monkeypatch=monkeypatch)
    assert code == EXIT_SETTINGS_ERROR
    assert MODE_STEWARD not in capsys.readouterr().out
    assert TRUNK_REF in caplog.text, caplog.text


def test_a_legacy_trunk_answers_from_its_delivery_json(tmp_path: Path) -> None:
    """AC-4.3: a trunk without `config/framework.json` answers `delivery.*` from its `config/delivery.json`,
    `gitlab.*` from the checkout's `config/gitlab.json`, and the defaults where neither holds a value."""
    accessor = load_accessor()
    work = pushed_checkout(
        base=tmp_path,
        files={DELIVERY_FILE: json_bytes(document={MEMBER_MERGE: MODE_STEWARD})},
        ignored=(GITLAB_FILE, MACHINE_FILE),
    )
    write_json(path=work / DELIVERY_FILE, document={MEMBER_MERGE: MODE_DIRECT})
    write_json(
        path=work / GITLAB_FILE,
        document=legacy_document(namespace=NAMESPACE_GITLAB, pairs={KEY_HOSTNAME: GITLAB_HOSTNAME}),
    )
    assert accessor.read_settings(root=work).value(key=KEY_MERGE) == MODE_DIRECT
    settings = accessor.read_settings(root=work, trunk=True)
    assert settings.value(key=KEY_MERGE) == MODE_STEWARD
    assert settings.origin(key=KEY_MERGE) == TRUNK_ORIGIN_DELIVERY
    assert settings.value(key=KEY_HOSTNAME) == GITLAB_HOSTNAME
    assert settings.origin(key=KEY_HOSTNAME) == GITLAB_FILE
    assert settings.value(key=KEY_TRUNK) == TODAYS_DEFAULTS[KEY_TRUNK]
    assert settings.origin(key=KEY_TRUNK) == ORIGIN_DEFAULT
    git(cwd=work, args=["rm", "-q", "-f", DELIVERY_FILE])
    commit_and_push(work=work, message=SECOND_COMMIT_MESSAGE)
    settings = accessor.read_settings(root=work, trunk=True)
    assert settings.value(key=KEY_MERGE) == TODAYS_DEFAULTS[KEY_MERGE]
    assert settings.origin(key=KEY_MERGE) == ORIGIN_DEFAULT


def test_the_trunk_read_is_one_cat_file_batch_with_names_on_stdin(tmp_path: Path) -> None:
    """AC-4.4: one `git cat-file --batch`, the object names on stdin and no shell; multi-line and exact-size blobs
    parse; an unsafe remote or trunk name is refused naming its key before any git call."""
    accessor = load_accessor()
    work = pushed_checkout(
        base=tmp_path / "trunk",
        files={PROJECT_FILE: MULTI_LINE_PROJECT_BODY, DELIVERY_FILE: json_bytes(document={MEMBER_MERGE: MODE_DIRECT})},
        ignored=(MACHINE_FILE,),
    )
    with recording_processes() as record:
        settings = accessor.read_settings(root=work, trunk=True)
    assert settings.value(key=KEY_MERGE) == MODE_STEWARD
    assert settings.origin(key=KEY_MERGE) == TRUNK_ORIGIN_PROJECT
    assert record.git_processes() == [CAT_FILE_BATCH], record.git_processes()
    batches = [run for run in record.runs if run.argv == CAT_FILE_BATCH]
    assert len(batches) == 1, [run.argv for run in record.runs]
    assert object_names(run=batches[0]) == TRUNK_OBJECT_NAMES
    assert not any(run.kwargs.get(KWARG_SHELL) for run in record.runs), "a git call ran through a shell"
    write_bytes(path=work / PROJECT_FILE, data=EXACT_SIZE_PROJECT_BODY)
    commit_and_push(work=work, message=SECOND_COMMIT_MESSAGE)
    settings = accessor.read_settings(root=work, trunk=True)
    assert settings.value(key=KEY_MERGE) == MODE_DIRECT
    assert settings.origin(key=KEY_MERGE) == TRUNK_ORIGIN_PROJECT
    for index, (key, unsafe) in enumerate(UNSAFE_REF_VALUES):
        unsafe_root = tmp_path / f"unsafe-{index}"
        write_json(path=unsafe_root / PROJECT_FILE, document=nested(pairs={key: unsafe}))
        with recording_processes() as unsafe_record, pytest.raises(accessor.SettingsError) as caught:
            accessor.read_settings(root=unsafe_root, trunk=True)
        assert key in str(caught.value), f"{unsafe!r}: {caught.value}"
        assert unsafe_record.git_processes() == [], f"{unsafe!r} reached git: {unsafe_record.git_processes()}"


# --- AC-5: the old files and their migration ------------------------------------------------------------------------


def test_legacy_mode_answers_from_the_old_files(tmp_path: Path) -> None:
    """AC-5.1: without the project file, `delivery.*` from `config/delivery.json`, the project `gitlab.*` keys from
    `config/gitlab.json`, the defaults elsewhere, and the machine file over them."""
    accessor = load_accessor()
    write_json(
        path=tmp_path / DELIVERY_FILE,
        document=legacy_document(namespace=NAMESPACE_DELIVERY, pairs=LEGACY_DELIVERY_VALUES),
    )
    write_json(
        path=tmp_path / GITLAB_FILE, document=legacy_document(namespace=NAMESPACE_GITLAB, pairs=LEGACY_GITLAB_VALUES)
    )
    settings = accessor.read_settings(root=tmp_path)
    for key, expected in LEGACY_DELIVERY_VALUES.items():
        assert_same(actual=settings.value(key=key), expected=expected, what=key)
        assert settings.origin(key=key) == DELIVERY_FILE, key
    for key, expected in LEGACY_GITLAB_PROJECT_VALUES.items():
        assert_same(actual=settings.value(key=key), expected=expected, what=key)
        assert settings.origin(key=key) == GITLAB_FILE, key
    assert settings.value(key=KEY_QUEUE_LABEL) == TODAYS_DEFAULTS[KEY_QUEUE_LABEL]
    assert settings.origin(key=KEY_QUEUE_LABEL) == ORIGIN_DEFAULT
    assert settings.value(key=KEY_TOKEN_TYPE) == TOKEN_TYPE_BEARER
    write_json(path=tmp_path / MACHINE_FILE, document=nested(pairs={KEY_TOKEN_TYPE: TOKEN_TYPE_JOB}))
    settings = accessor.read_settings(root=tmp_path)
    assert settings.value(key=KEY_TOKEN_TYPE) == TOKEN_TYPE_JOB
    assert settings.origin(key=KEY_TOKEN_TYPE) == MACHINE_FILE
    assert settings.value(key=KEY_MERGE) == MODE_STEWARD
    assert settings.origin(key=KEY_MERGE) == DELIVERY_FILE


def test_legacy_values_pass_unchecked_and_unknown_members_are_listed(tmp_path: Path) -> None:
    """AC-5.2: old values pass as held; unknown members and a non-object `steward` are listed in `ignored`;
    `_comment` and `token` are skipped unlisted."""
    accessor = load_accessor()
    unchecked = tmp_path / "unchecked"
    unchecked_pairs = {
        PATH_DELIVERY_COMMENT: COMMENT_TEXT,
        PATH_STEWARD_COMMENT: COMMENT_TEXT,
        KEY_MERGE: MODE_QUEUE,
        KEY_BATCH_SIZE: BATCH_SIZE_TEXT,
    }
    write_json(
        path=unchecked / DELIVERY_FILE, document=legacy_document(namespace=NAMESPACE_DELIVERY, pairs=unchecked_pairs)
    )
    settings = accessor.read_settings(root=unchecked, namespaces=(NAMESPACE_DELIVERY,))
    assert_same(actual=settings.value(key=KEY_MERGE), expected=MODE_QUEUE, what=KEY_MERGE)
    assert_same(actual=settings.value(key=KEY_BATCH_SIZE), expected=BATCH_SIZE_TEXT, what=KEY_BATCH_SIZE)
    assert tuple(settings.ignored) == ()
    unknown = tmp_path / "unknown"
    unknown_pairs = {KEY_UNKNOWN_DELIVERY: UNKNOWN_VALUE, KEY_UNKNOWN_STEWARD: UNKNOWN_STEWARD_VALUE}
    write_json(
        path=unknown / DELIVERY_FILE, document=legacy_document(namespace=NAMESPACE_DELIVERY, pairs=unknown_pairs)
    )
    settings = accessor.read_settings(root=unknown, namespaces=(NAMESPACE_DELIVERY,))
    assert set(settings.ignored) == {KEY_UNKNOWN_DELIVERY, KEY_UNKNOWN_STEWARD}
    assert settings.value(key=KEY_BATCH_SIZE) == TODAYS_DEFAULTS[KEY_BATCH_SIZE]
    not_object = tmp_path / "steward-not-an-object"
    write_json(
        path=not_object / DELIVERY_FILE,
        document=legacy_document(namespace=NAMESPACE_DELIVERY, pairs={KEY_STEWARD_OBJECT: NOT_AN_OBJECT}),
    )
    settings = accessor.read_settings(root=not_object, namespaces=(NAMESPACE_DELIVERY,))
    assert set(settings.ignored) == {KEY_STEWARD_OBJECT}
    with_token = gitlab_repository(path=tmp_path / "with-token")
    gitlab_pairs = {
        PATH_GITLAB_COMMENT: COMMENT_TEXT,
        PATH_GITLAB_TOKEN: TEST_TOKEN,
        KEY_HOSTNAME: GITLAB_HOSTNAME,
        KEY_UNKNOWN_GITLAB: UNKNOWN_VALUE,
    }
    write_json(path=with_token / GITLAB_FILE, document=legacy_document(namespace=NAMESPACE_GITLAB, pairs=gitlab_pairs))
    settings = accessor.read_settings(root=with_token, namespaces=(NAMESPACE_GITLAB,))
    assert set(settings.ignored) == {KEY_UNKNOWN_GITLAB}
    assert settings.value(key=KEY_HOSTNAME) == GITLAB_HOSTNAME


def test_a_broken_old_file_fails_only_its_namespace(tmp_path: Path) -> None:
    """AC-5.3, AC-5.4: a broken old file fails a read of its namespace, by position only; a read of the other
    namespace never opens it."""
    accessor = load_accessor()
    broken_delivery = tmp_path / "broken-delivery"
    write_bytes(path=broken_delivery / DELIVERY_FILE, data=NOT_JSON_BYTES)
    write_json(
        path=broken_delivery / GITLAB_FILE,
        document=legacy_document(namespace=NAMESPACE_GITLAB, pairs={KEY_HOSTNAME: GITLAB_HOSTNAME}),
    )
    with pytest.raises(accessor.SettingsError) as caught:
        accessor.read_settings(root=broken_delivery, namespaces=(NAMESPACE_DELIVERY,))
    assert DELIVERY_FILE in str(caught.value) and POSITION_FRAGMENT in str(caught.value), str(caught.value)
    assert CANARY_TEXT not in str(caught.value), str(caught.value)
    gitlab_read = accessor.read_settings(root=broken_delivery, namespaces=(NAMESPACE_GITLAB,))
    assert gitlab_read.value(key=KEY_HOSTNAME) == GITLAB_HOSTNAME
    broken_gitlab = gitlab_repository(path=tmp_path / "broken-gitlab")
    write_bytes(path=broken_gitlab / GITLAB_FILE, data=b"{not json " + TEST_TOKEN.encode(TEXT_ENCODING))
    write_json(path=broken_gitlab / DELIVERY_FILE, document={MEMBER_MERGE: MODE_STEWARD})
    with pytest.raises(accessor.SettingsError) as caught:
        accessor.read_settings(root=broken_gitlab, namespaces=(NAMESPACE_GITLAB,))
    assert GITLAB_FILE in str(caught.value) and POSITION_FRAGMENT in str(caught.value), str(caught.value)
    assert TEST_TOKEN not in str(caught.value) and TEST_TOKEN not in repr(caught.value.details)
    delivery_read = accessor.read_settings(root=broken_gitlab, namespaces=(NAMESPACE_DELIVERY,))
    assert delivery_read.value(key=KEY_MERGE) == MODE_STEWARD
    gitlab_is_a_directory = tmp_path / "gitlab-is-a-directory"
    (gitlab_is_a_directory / GITLAB_FILE).mkdir(parents=True)
    write_json(path=gitlab_is_a_directory / DELIVERY_FILE, document={MEMBER_MERGE: MODE_STEWARD})
    delivery_read = accessor.read_settings(root=gitlab_is_a_directory, namespaces=(NAMESPACE_DELIVERY,))
    assert delivery_read.value(key=KEY_MERGE) == MODE_STEWARD
    delivery_is_a_directory = tmp_path / "delivery-is-a-directory"
    (delivery_is_a_directory / DELIVERY_FILE).mkdir(parents=True)
    write_json(
        path=delivery_is_a_directory / GITLAB_FILE,
        document=legacy_document(namespace=NAMESPACE_GITLAB, pairs={KEY_HOSTNAME: GITLAB_HOSTNAME}),
    )
    gitlab_read = accessor.read_settings(root=delivery_is_a_directory, namespaces=(NAMESPACE_GITLAB,))
    assert gitlab_read.value(key=KEY_HOSTNAME) == GITLAB_HOSTNAME


@pytest.mark.parametrize(("relative", "namespace", "key", "document"), NON_OBJECT_OLD_FILE_CASES)
def test_an_old_file_holding_no_object_fails_a_read_of_its_namespace(
    relative: str,
    namespace: str,
    key: str,
    document: object,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-5.3 (verifier R5): an old file whose JSON is an array or a string is not read as an empty file: `get` of a
    key of its namespace exits 1 naming the file and prints no value, and `read_settings` of that namespace raises
    naming it."""
    accessor = load_accessor()
    caplog.set_level(logging.DEBUG)
    write_json(path=tmp_path / relative, document=document)
    before = snapshot(root=tmp_path)
    capsys.readouterr()
    code = run_main(accessor=accessor, root=tmp_path, argv=[CMD_GET, key], monkeypatch=monkeypatch)
    assert code == EXIT_SETTINGS_ERROR, f"get {key} read a {relative} holding {document!r} as an empty file"
    assert capsys.readouterr().out == NO_OUTPUT
    assert relative in caplog.text, caplog.text
    with pytest.raises(accessor.SettingsError) as caught:
        accessor.read_settings(root=tmp_path, namespaces=(namespace,))
    assert relative in str(caught.value), str(caught.value)
    assert snapshot(root=tmp_path) == before


def test_a_delivery_read_opens_neither_gitlab_json_nor_the_token_file(tmp_path: Path) -> None:
    """AC-5.4 (verifier R3): in legacy mode a read of the `delivery` namespace opens `config/delivery.json` and never
    `config/gitlab.json` or `credentials/gitlab-pat.txt`; a read of the `gitlab` namespace opens both, which shows
    the recording sees the accessor's reads."""
    accessor = load_accessor()
    write_json(path=tmp_path / DELIVERY_FILE, document={MEMBER_MERGE: MODE_STEWARD})
    write_json(
        path=tmp_path / GITLAB_FILE,
        document=legacy_document(
            namespace=NAMESPACE_GITLAB, pairs={KEY_HOSTNAME: GITLAB_HOSTNAME, KEY_TOKEN_TYPE: TOKEN_TYPE_BEARER}
        ),
    )
    write_bytes(path=tmp_path / TOKEN_FILE, data=(TEST_TOKEN + LINE_FEED).encode(TEXT_ENCODING))
    gitlab_paths = {(tmp_path / GITLAB_FILE).resolve(), (tmp_path / TOKEN_FILE).resolve()}
    with recording_opens() as delivery_opens:
        settings = accessor.read_settings(root=tmp_path, namespaces=(NAMESPACE_DELIVERY,))
    assert settings.value(key=KEY_MERGE) == MODE_STEWARD
    assert delivery_opens.opened() & gitlab_paths == set(), f"a delivery read opened {delivery_opens.opened()}"
    assert (tmp_path / DELIVERY_FILE).resolve() in delivery_opens.opened(), delivery_opens.opened()
    with recording_opens() as gitlab_opens:
        accessor.read_settings(root=tmp_path, namespaces=(NAMESPACE_GITLAB,))
    assert gitlab_paths <= gitlab_opens.opened(), gitlab_opens.opened()


@pytest.mark.parametrize("with_project_file", [False, True], ids=["without-project-file", "with-project-file"])
def test_the_old_token_type_sits_between_project_and_machine(with_project_file: bool, tmp_path: Path) -> None:
    """AC-5.5: while the token file holds no token, `config/gitlab.json`'s `token_type` overrides the project layer
    and the machine file overrides it."""
    accessor = load_accessor()
    write_json(
        path=tmp_path / GITLAB_FILE,
        document=legacy_document(
            namespace=NAMESPACE_GITLAB, pairs={KEY_HOSTNAME: GITLAB_HOSTNAME, KEY_TOKEN_TYPE: TOKEN_TYPE_BEARER}
        ),
    )
    if with_project_file:
        write_json(path=tmp_path / PROJECT_FILE, document=nested(pairs={KEY_TOKEN_TYPE: TOKEN_TYPE_PRIVATE}))
    project_origin = PROJECT_FILE if with_project_file else ORIGIN_DEFAULT
    settings = accessor.read_settings(root=tmp_path)
    assert settings.value(key=KEY_TOKEN_TYPE) == TOKEN_TYPE_BEARER
    assert settings.origin(key=KEY_TOKEN_TYPE) == GITLAB_FILE
    machine = tmp_path / MACHINE_FILE
    write_json(path=machine, document=nested(pairs={KEY_TOKEN_TYPE: TOKEN_TYPE_JOB}))
    settings = accessor.read_settings(root=tmp_path)
    assert settings.value(key=KEY_TOKEN_TYPE) == TOKEN_TYPE_JOB
    assert settings.origin(key=KEY_TOKEN_TYPE) == MACHINE_FILE
    machine.unlink()
    write_bytes(path=tmp_path / TOKEN_FILE, data=(TEST_TOKEN + LINE_FEED).encode(TEXT_ENCODING))
    settings = accessor.read_settings(root=tmp_path)
    assert settings.value(key=KEY_TOKEN_TYPE) == TOKEN_TYPE_PRIVATE
    assert settings.origin(key=KEY_TOKEN_TYPE) == project_origin
    write_bytes(path=tmp_path / TOKEN_FILE, data=(PLACEHOLDER_TOKEN + LINE_FEED).encode(TEXT_ENCODING))
    settings = accessor.read_settings(root=tmp_path)
    assert settings.value(key=KEY_TOKEN_TYPE) == TOKEN_TYPE_BEARER
    assert settings.origin(key=KEY_TOKEN_TYPE) == GITLAB_FILE


def test_migrate_wraps_the_old_files(tmp_path: Path) -> None:
    """AC-5.7: the project file wraps both old objects without `_comment`; the token type goes to the machine file
    and the token to the token file unless they already hold one; the old files are deleted."""
    accessor = load_accessor()
    root = gitlab_repository(path=tmp_path / "wrap")
    delivery = legacy_document(namespace=NAMESPACE_DELIVERY, pairs=LEGACY_DELIVERY_VALUES)
    write_json(path=root / DELIVERY_FILE, document=with_comment(document=delivery))
    write_json(
        path=root / GITLAB_FILE,
        document=with_comment(
            document=legacy_document(namespace=NAMESPACE_GITLAB, pairs=LEGACY_GITLAB_WITH_TOKEN_VALUES)
        ),
    )
    lines = accessor.migrate(root=root)
    assert read_json(path=root / PROJECT_FILE) == {
        NAMESPACE_DELIVERY: delivery,
        NAMESPACE_GITLAB: legacy_document(namespace=NAMESPACE_GITLAB, pairs=LEGACY_GITLAB_PROJECT_VALUES),
    }
    assert read_json(path=root / MACHINE_FILE) == nested(pairs={KEY_TOKEN_TYPE: TOKEN_TYPE_BEARER})
    assert (root / TOKEN_FILE).read_bytes() == (TEST_TOKEN + LINE_FEED).encode(TEXT_ENCODING)
    assert not (root / DELIVERY_FILE).exists() and not (root / GITLAB_FILE).exists()
    assert all(TEST_TOKEN not in str(line) for line in lines), lines
    kept_token = gitlab_repository(path=tmp_path / "token-file-kept")
    kept_bytes = (OTHER_TEST_TOKEN + LINE_FEED).encode(TEXT_ENCODING)
    write_bytes(path=kept_token / TOKEN_FILE, data=kept_bytes)
    write_json(
        path=kept_token / GITLAB_FILE,
        document=legacy_document(
            namespace=NAMESPACE_GITLAB, pairs={KEY_HOSTNAME: GITLAB_HOSTNAME, PATH_GITLAB_TOKEN: TEST_TOKEN}
        ),
    )
    accessor.migrate(root=kept_token)
    assert (kept_token / TOKEN_FILE).read_bytes() == kept_bytes
    assert read_json(path=kept_token / PROJECT_FILE) == nested(pairs={KEY_HOSTNAME: GITLAB_HOSTNAME})
    assert not (kept_token / GITLAB_FILE).exists()


def test_migrate_keeps_every_resolved_value_and_the_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.8: every key and the token resolve the same before and after; an existing project file and machine
    file win and are kept; a failed read-back keeps both old files and exits 1."""
    accessor = load_accessor()
    assert_every_key_in_schema(accessor=accessor, keys=list(TODAYS_DEFAULTS))
    caplog.set_level(logging.DEBUG)
    delivery = legacy_document(namespace=NAMESPACE_DELIVERY, pairs=LEGACY_DELIVERY_VALUES)
    gitlab = legacy_document(namespace=NAMESPACE_GITLAB, pairs=LEGACY_GITLAB_WITH_TOKEN_VALUES)
    full = gitlab_repository(path=tmp_path / "full")
    write_json(path=full / DELIVERY_FILE, document=delivery)
    write_json(path=full / GITLAB_FILE, document=gitlab)
    settings = accessor.read_settings(root=full)
    before = tagged(values={key: settings.value(key=key) for key in TODAYS_DEFAULTS})
    token_before, _ = accessor.gitlab_token(root=full)
    accessor.migrate(root=full)
    settings = accessor.read_settings(root=full)
    assert tagged(values={key: settings.value(key=key) for key in TODAYS_DEFAULTS}) == before
    token_after, source = accessor.gitlab_token(root=full)
    assert token_after == token_before == TEST_TOKEN
    assert same_file(root=full, actual=source, relative=TOKEN_FILE), source
    assert not (full / DELIVERY_FILE).exists() and not (full / GITLAB_FILE).exists()
    project_first = gitlab_repository(path=tmp_path / "project-file-first")
    write_json(path=project_first / PROJECT_FILE, document=nested(pairs={KEY_HOSTNAME: OTHER_HOSTNAME}))
    write_json(path=project_first / GITLAB_FILE, document=gitlab)
    accessor.migrate(root=project_first)
    settings = accessor.read_settings(root=project_first)
    assert settings.value(key=KEY_HOSTNAME) == OTHER_HOSTNAME
    assert settings.origin(key=KEY_HOSTNAME) == PROJECT_FILE
    assert not (project_first / GITLAB_FILE).exists()
    machine_first = gitlab_repository(path=tmp_path / "machine-file-first")
    write_json(path=machine_first / MACHINE_FILE, document=nested(pairs={KEY_TOKEN_TYPE: TOKEN_TYPE_JOB}))
    write_json(path=machine_first / GITLAB_FILE, document=gitlab)
    accessor.migrate(root=machine_first)
    assert read_json(path=machine_first / MACHINE_FILE) == nested(pairs={KEY_TOKEN_TYPE: TOKEN_TYPE_JOB})
    assert accessor.read_settings(root=machine_first).value(key=KEY_TOKEN_TYPE) == TOKEN_TYPE_JOB
    failing = gitlab_repository(path=tmp_path / "read-back-fails")
    write_json(path=failing / DELIVERY_FILE, document=delivery)
    write_json(path=failing / GITLAB_FILE, document=gitlab)
    old_bytes = {relative: (failing / relative).read_bytes() for relative in (DELIVERY_FILE, GITLAB_FILE)}
    original_read = accessor.read_settings

    def read_back_fails(**kwargs: Any) -> Any:
        if (Path(kwargs[KWARG_ROOT]) / PROJECT_FILE).exists():
            raise accessor.SettingsError(message=SIMULATED_FAILURE)
        return original_read(**kwargs)

    monkeypatch.setattr(accessor, ATTRIBUTE_READ_SETTINGS, read_back_fails)
    code = run_main(accessor=accessor, root=failing, argv=[CMD_MIGRATE], monkeypatch=monkeypatch)
    assert code == EXIT_SETTINGS_ERROR
    assert {relative: (failing / relative).read_bytes() for relative in old_bytes} == old_bytes


def test_migrate_without_a_gitlab_token_moves_the_delivery_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-5.7, AC-5.8 (verifier R4): a GitHub project holding only `config/delivery.json`, and no GitLab token in
    any source, migrates: exit 0, the project file wraps the delivery object without `_comment`, the old file is
    deleted, no token file or machine file is made, and every key resolves as before."""
    accessor = load_accessor()
    assert_every_key_in_schema(accessor=accessor, keys=list(TODAYS_DEFAULTS))
    root = tmp_path / "github-project"
    delivery = legacy_document(namespace=NAMESPACE_DELIVERY, pairs=GITHUB_DELIVERY_VALUES)
    write_json(path=root / DELIVERY_FILE, document=with_comment(document=delivery))
    settings = accessor.read_settings(root=root)
    before = tagged(values={key: settings.value(key=key) for key in TODAYS_DEFAULTS})
    capsys.readouterr()
    code = run_main(accessor=accessor, root=root, argv=[CMD_MIGRATE], monkeypatch=monkeypatch)
    assert code == EXIT_OK, "migrate refused a project that holds no GitLab token"
    assert capsys.readouterr().out.splitlines() == [LINE_WROTE_PROJECT, LINE_DELETED_DELIVERY]
    assert read_json(path=root / PROJECT_FILE) == {NAMESPACE_DELIVERY: delivery}
    assert not (root / DELIVERY_FILE).exists()
    assert not (root / TOKEN_FILE).exists() and not (root / MACHINE_FILE).exists()
    settings = accessor.read_settings(root=root)
    assert tagged(values={key: settings.value(key=key) for key in TODAYS_DEFAULTS}) == before


@pytest.mark.parametrize(("delivery_pairs", "gitlab_pairs", "token_text", "named"), REFUSED_MIGRATION_CASES)
def test_migrate_refuses_an_unknown_key_and_changes_nothing(
    delivery_pairs: Dict[str, object],
    gitlab_pairs: Dict[str, object],
    token_text: Optional[str],
    named: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-5.9: an unknown key, a refused value or a changed value names the key, exits 1, and writes and deletes
    nothing."""
    accessor = load_accessor()
    caplog.set_level(logging.DEBUG)
    root = gitlab_repository(path=tmp_path / "refused")
    write_json(path=root / DELIVERY_FILE, document=legacy_document(namespace=NAMESPACE_DELIVERY, pairs=delivery_pairs))
    write_json(
        path=root / GITLAB_FILE,
        document=legacy_document(
            namespace=NAMESPACE_GITLAB,
            pairs={KEY_HOSTNAME: GITLAB_HOSTNAME, PATH_GITLAB_TOKEN: TEST_TOKEN, **gitlab_pairs},
        ),
    )
    if token_text is not None:
        write_bytes(path=root / TOKEN_FILE, data=token_text.encode(TEXT_ENCODING))
    before = snapshot(root=root)
    code = run_main(accessor=accessor, root=root, argv=[CMD_MIGRATE], monkeypatch=monkeypatch)
    assert code == EXIT_SETTINGS_ERROR
    for fragment in named:
        assert fragment in caplog.text, f"{fragment!r} is not named: {caplog.text}"
    assert snapshot(root=root) == before


def test_migrate_writes_the_token_owner_only_and_never_prints_it(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-5.10: the token file is made through `mkstemp` in `credentials/` (owner-only on POSIX); no record or
    stream holds the token, also in a run refused because the held token ends in a line feed."""
    accessor = load_accessor()
    caplog.set_level(logging.DEBUG)
    moved = gitlab_repository(path=tmp_path / "moved")
    write_json(
        path=moved / GITLAB_FILE,
        document=legacy_document(namespace=NAMESPACE_GITLAB, pairs=LEGACY_GITLAB_WITH_TOKEN_VALUES),
    )
    capsys.readouterr()
    with recording_file_calls() as files:
        code = run_main(accessor=accessor, root=moved, argv=[CMD_MIGRATE], monkeypatch=monkeypatch)
    assert code == EXIT_OK
    token_file = moved / TOKEN_FILE
    assert token_file.read_bytes() == (TEST_TOKEN + LINE_FEED).encode(TEXT_ENCODING)
    if os.name == POSIX:
        assert stat.S_IMODE(token_file.stat().st_mode) == OWNER_ONLY_MODE
    credentials = (moved / CREDENTIALS_DIR).resolve()
    made_dirs = [directory.resolve() for directory in files.temporary_dirs if directory is not None]
    assert credentials in made_dirs, made_dirs
    assert_token_absent(token=TEST_TOKEN, caplog=caplog, capsys=capsys, what="a migration")
    caplog.clear()
    refused = gitlab_repository(path=tmp_path / "refused")
    write_json(
        path=refused / GITLAB_FILE,
        document=legacy_document(
            namespace=NAMESPACE_GITLAB,
            pairs={KEY_HOSTNAME: GITLAB_HOSTNAME, PATH_GITLAB_TOKEN: TEST_TOKEN + LINE_FEED},
        ),
    )
    before = snapshot(root=refused)
    code = run_main(accessor=accessor, root=refused, argv=[CMD_MIGRATE], monkeypatch=monkeypatch)
    assert code == EXIT_SETTINGS_ERROR
    assert snapshot(root=refused) == before
    assert_token_absent(token=TEST_TOKEN, caplog=caplog, capsys=capsys, what="a refused migration")


def test_migrate_without_old_files_is_a_no_op(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-5.11: no old file: `nothing to migrate`, exit 0, nothing written."""
    accessor = load_accessor()
    root = tmp_path / "project"
    (root / CONFIG_DIR).mkdir(parents=True)
    before = snapshot(root=root)
    capsys.readouterr()
    code = run_main(accessor=accessor, root=root, argv=[CMD_MIGRATE], monkeypatch=monkeypatch)
    assert code == EXIT_OK
    assert NOTHING_TO_MIGRATE in capsys.readouterr().out
    assert snapshot(root=root) == before


# --- AC-6: the GitLab token's home ----------------------------------------------------------------------------------


@pytest.mark.parametrize("with_project_file", [False, True], ids=["without-project-file", "with-project-file"])
def test_the_token_file_wins_when_it_holds_a_token(with_project_file: bool, tmp_path: Path) -> None:
    """AC-6.1: the token file when it holds a token; otherwise the token of an ignored `config/gitlab.json`."""
    accessor = load_accessor()
    root = gitlab_repository(path=tmp_path / "token")
    write_json(
        path=root / GITLAB_FILE,
        document=legacy_document(
            namespace=NAMESPACE_GITLAB, pairs={KEY_HOSTNAME: GITLAB_HOSTNAME, PATH_GITLAB_TOKEN: OTHER_TEST_TOKEN}
        ),
    )
    if with_project_file:
        write_json(path=root / PROJECT_FILE, document=nested(pairs={KEY_HOSTNAME: GITLAB_HOSTNAME}))
    write_bytes(path=root / TOKEN_FILE, data=(TEST_TOKEN + LINE_FEED).encode(TEXT_ENCODING))
    token, source = accessor.gitlab_token(root=root)
    assert token == TEST_TOKEN
    assert same_file(root=root, actual=source, relative=TOKEN_FILE), source
    for holds_no_token in (PLACEHOLDER_TOKEN + LINE_FEED, BLANK_TOKEN_TEXT):
        write_bytes(path=root / TOKEN_FILE, data=holds_no_token.encode(TEXT_ENCODING))
        token, source = accessor.gitlab_token(root=root)
        assert token == OTHER_TEST_TOKEN, f"the token file held {holds_no_token!r}"
        assert same_file(root=root, actual=source, relative=GITLAB_FILE), source


def test_a_tracked_gitlab_json_never_yields_its_token(tmp_path: Path) -> None:
    """AC-6.2: a `config/gitlab.json` git does not ignore, untracked or committed, is refused naming the file and
    never its token."""
    accessor = load_accessor()
    document = legacy_document(
        namespace=NAMESPACE_GITLAB, pairs={KEY_HOSTNAME: GITLAB_HOSTNAME, PATH_GITLAB_TOKEN: TEST_TOKEN}
    )
    unignored = init_repository(path=tmp_path / "unignored", ignored=())
    write_json(path=unignored / GITLAB_FILE, document=document)
    tracked = init_repository(path=tmp_path / "tracked", ignored=(GITLAB_FILE,))
    write_json(path=tracked / GITLAB_FILE, document=document)
    git(cwd=tracked, args=["add", "-f", GITIGNORE_FILE, GITLAB_FILE])
    git(cwd=tracked, args=["commit", "-q", "-m", TRACKED_COMMIT_MESSAGE])
    for root in (unignored, tracked):
        with pytest.raises(accessor.SettingsError) as caught:
            accessor.gitlab_token(root=root)
        assert GITLAB_FILE in str(caught.value), str(caught.value)
        assert TEST_TOKEN not in str(caught.value) and TEST_TOKEN not in repr(caught.value.details)


def test_no_token_names_the_token_file(tmp_path: Path) -> None:
    """AC-6.2: with no source holding a token, the settings error names `credentials/gitlab-pat.txt`."""
    accessor = load_accessor()
    root = gitlab_repository(path=tmp_path / "no-token")
    sources = (
        None,
        PLACEHOLDER_TOKEN + LINE_FEED,
        BLANK_TOKEN_TEXT,
    )
    for token_text in sources:
        if token_text is not None:
            write_bytes(path=root / TOKEN_FILE, data=token_text.encode(TEXT_ENCODING))
        with pytest.raises(accessor.SettingsError) as caught:
            accessor.gitlab_token(root=root)
        assert TOKEN_FILE in str(caught.value), f"{token_text!r}: {caught.value}"
    write_json(
        path=root / GITLAB_FILE,
        document=legacy_document(namespace=NAMESPACE_GITLAB, pairs={KEY_HOSTNAME: GITLAB_HOSTNAME}),
    )
    with pytest.raises(accessor.SettingsError) as caught:
        accessor.gitlab_token(root=root)
    assert TOKEN_FILE in str(caught.value), str(caught.value)


# --- Issue #182: the framework root ---------------------------------------------------------------------------------


def test_get_from_a_configured_target_reads_the_framework_roots_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #182 AC-2.1, AC-4.2 (design D3, D7, D8): from a target whose root record names a usable framework root,
    `get` reads the root's `config/framework.json`, names its origin relative to the root, writes nothing in the
    target, and `main` calls `framework_roots` once."""
    accessor = load_accessor()
    framework = tmp_path / FRAMEWORK_ROOT_NAME
    write_json(path=framework / PROJECT_FILE, document=nested(pairs={KEY_MERGE: MODE_STEWARD}))
    target, _ = configured_target(base=tmp_path, root_value=framework.as_posix())
    before = snapshot(root=target)
    capsys.readouterr()
    code = run_main(accessor=accessor, root=target, argv=[CMD_GET, KEY_MERGE], monkeypatch=monkeypatch)
    printed = capsys.readouterr().out.splitlines()
    assert printed == [GET_MERGE_ROOT_LINE], f"get from the configured target printed {printed}, not the root's value"
    assert code == EXIT_OK
    assert snapshot(root=target) == before
    roots_calls: List[Dict[str, Any]] = []
    code = run_main(
        accessor=accessor, root=target, argv=[CMD_GET, KEY_MERGE], monkeypatch=monkeypatch, roots_calls=roots_calls
    )
    assert len(roots_calls) == 1, f"main called framework_roots {len(roots_calls)} times: {roots_calls}"
    assert code == EXIT_OK
    assert capsys.readouterr().out.splitlines() == [GET_MERGE_ROOT_LINE]


def test_get_from_a_target_whose_root_is_missing_is_a_settings_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-3.1 (design D3, D7): a root record naming a missing directory makes `get` exit 1, print no value,
    write nothing, and log a message that names the record and that directory."""
    accessor = load_accessor()
    caplog.set_level(logging.DEBUG)
    missing = tmp_path / MISSING_ROOT_NAME
    target, record = configured_target(base=tmp_path, root_value=missing.as_posix())
    before = snapshot(root=target)
    capsys.readouterr()
    code = run_main(accessor=accessor, root=target, argv=[CMD_GET, KEY_MERGE], monkeypatch=monkeypatch)
    printed = capsys.readouterr().out
    assert code == EXIT_SETTINGS_ERROR, f"get from a target whose root is missing exited {code} printing {printed!r}"
    assert printed == NO_OUTPUT
    assert names_path(text=caplog.text, path=record), f"the record {record} is not named: {caplog.text}"
    assert names_path(text=caplog.text, path=missing), f"the directory {missing} is not named: {caplog.text}"
    assert snapshot(root=target) == before
    assert not missing.exists()


def test_get_from_a_checkout_without_a_root_record_names_todays_origins(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #182 UB-1 (design D3, D8): a checkout whose git directory holds no root record reads its own
    `config/framework.json`, and `get` names each origin as today."""
    accessor = load_accessor()
    target = init_repository(path=tmp_path / TARGET_NAME, ignored=())
    write_json(path=target / PROJECT_FILE, document=nested(pairs={KEY_BATCH_SIZE: BATCH_SIZE_VALUE}))
    assert not (target / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME).exists()
    capsys.readouterr()
    code = run_main(accessor=accessor, root=target, argv=[CMD_GET, KEY_BATCH_SIZE], monkeypatch=monkeypatch)
    assert code == EXIT_OK
    assert capsys.readouterr().out.splitlines() == [GET_BATCH_SIZE_LINE]
    code = run_main(accessor=accessor, root=target, argv=[CMD_GET, KEY_MERGE], monkeypatch=monkeypatch)
    assert code == EXIT_OK
    assert capsys.readouterr().out.splitlines() == [GET_MERGE_DEFAULT_LINE]


@pytest.mark.parametrize(argnames="pointer", argvalues=GIT_FILES_WITHOUT_GITDIR, ids=GIT_FILE_CASE_IDS)
def test_a_git_file_without_a_gitdir_line_is_not_configured(
    pointer: bytes,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 UB-1 (design D1, D3): a directory whose `.git` is a file without a `gitdir:` line has no git
    directory, so it is not configured: `framework_roots` raises nothing and answers the default for both roots and no
    record, and `get` there reads the directory's own `config/framework.json` and names its origin as today."""
    accessor = load_accessor()
    caplog.set_level(logging.DEBUG)
    start = tmp_path / GIT_FILE_DIRECTORY_NAME
    write_bytes(path=start / GIT_DIR_NAME, data=pointer)
    write_json(path=start / PROJECT_FILE, document=nested(pairs={KEY_BATCH_SIZE: BATCH_SIZE_VALUE}))
    try:
        roots = accessor.framework_roots(start=start, default=start)
    except accessor.SettingsError as error:
        raise AssertionError(
            f"a .git file holding {pointer!r} made framework_roots raise {type(error).__name__}: {error}"
        ) from error
    expected = accessor.FrameworkRoots(framework=start, target=start, record=None)
    assert roots == expected, f"a .git file holding {pointer!r} resolved to {roots!r}, not {expected!r}"
    before = snapshot(root=start)
    capsys.readouterr()
    code = run_main(accessor=accessor, root=start, argv=[CMD_GET, KEY_BATCH_SIZE], monkeypatch=monkeypatch)
    printed = capsys.readouterr().out.splitlines()
    assert code == EXIT_OK, f"get beside a .git file holding {pointer!r} exited {code}: {printed} {caplog.text}"
    assert printed == [GET_BATCH_SIZE_LINE]
    assert snapshot(root=start) == before
    assert (start / GIT_DIR_NAME).read_bytes() == pointer


def refusing_record_reads(*, monkeypatch: pytest.MonkeyPatch, record: Path) -> List[Path]:
    """Replace `Path.read_bytes` for the rest of the test with a stand-in that raises a `PermissionError` naming the
    path it was given, with `UNREADABLE_RECORD_REASON` as its `strerror`, for `record`, and delegates every other read
    to the real one: the list of the reads it refused, appended to as they happen."""
    refused: List[Path] = []
    original_read_bytes: Callable[..., bytes] = Path.read_bytes
    refused_target = record.resolve()

    def refusing_read_bytes(self: Path) -> bytes:
        if self.resolve() == refused_target:
            refused.append(self)
            raise PermissionError(errno.EACCES, UNREADABLE_RECORD_REASON, str(self))
        return original_read_bytes(self)

    monkeypatch.setattr(target=Path, name=ATTRIBUTE_READ_BYTES, value=refusing_read_bytes)
    return refused


def test_an_unreadable_root_record_is_a_framework_root_error_naming_it(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-3.1 (design D3): a root record that exists but whose read raises an `OSError` makes
    `framework_roots` raise a `FrameworkRootError`, never the `OSError` itself, whose message and details name the
    record and the `OSError`'s text; `get` from that target exits 1, prints no value, writes nothing, and logs that
    message. The record names a usable root, so the refused read is the only thing wrong."""
    accessor = load_accessor()
    caplog.set_level(logging.DEBUG)
    framework = tmp_path / FRAMEWORK_ROOT_NAME
    write_json(path=framework / PROJECT_FILE, document=nested(pairs={KEY_MERGE: MODE_STEWARD}))
    target, record = configured_target(base=tmp_path, root_value=framework.as_posix())
    readable = accessor.framework_roots(start=target, default=target)
    assert readable.framework == framework, f"the readable record resolved to {readable}, not {framework}"
    before_target = snapshot(root=target)
    before_framework = snapshot(root=framework)
    refused = refusing_record_reads(monkeypatch=monkeypatch, record=record)
    with pytest.raises((accessor.FrameworkRootError, OSError)) as caught:
        accessor.framework_roots(start=target, default=target)
    raised: Any = caught.value
    assert refused, f"framework_roots never read the record {record}"
    assert isinstance(raised, accessor.FrameworkRootError), (
        f"an unreadable root record raised {type(raised).__name__} ({raised}), not FrameworkRootError"
    )
    assert not isinstance(raised, OSError), f"the refusal is an OSError passing through: {type(raised).__mro__}"
    message = str(raised)
    assert names_path(text=message, path=record), f"the record {record} is not named: {message}"
    assert UNREADABLE_RECORD_REASON in message, f"the OSError's text is not named: {message}"
    assert any(names_path(text=detail, path=record) for detail in raised.details), f"details: {raised.details}"
    capsys.readouterr()
    code = run_main(accessor=accessor, root=target, argv=[CMD_GET, KEY_MERGE], monkeypatch=monkeypatch)
    printed = capsys.readouterr().out
    assert code == EXIT_SETTINGS_ERROR, f"get from a target whose record cannot be read exited {code}: {printed!r}"
    assert printed == NO_OUTPUT
    assert names_path(text=caplog.text, path=record), f"the record {record} is not logged: {caplog.text}"
    assert UNREADABLE_RECORD_REASON in caplog.text, f"the OSError's text is not logged: {caplog.text}"
    assert TRACEBACK_MARK not in caplog.text
    assert snapshot(root=target) == before_target
    assert snapshot(root=framework) == before_framework


# --- Issue #174: the record writer ----------------------------------------------------------------------------------


def assert_has_record_writer(*, accessor: ModuleType) -> None:
    """Issue #174 design D3: the accessor has `refuse_root` and `write_root_record`, each taking exactly the keywords
    of `WRITER_KEYWORDS`, keyword-only and required. A row asserts this before it calls either, so an accessor without
    them fails the row on this assertion and never on an `AttributeError`."""
    for name, keywords in WRITER_KEYWORDS.items():
        assert hasattr(accessor, name), f"the accessor has no {name} (issue #174, design D3)"
        parameters = inspect.signature(obj=getattr(accessor, name)).parameters
        assert set(parameters) == keywords, f"{name} takes {sorted(parameters)}, not design D3's {sorted(keywords)}"
        for parameter in parameters.values():
            assert parameter.kind is inspect.Parameter.KEYWORD_ONLY, f"{name}: {parameter.name} is not keyword-only"
            assert parameter.default is inspect.Parameter.empty, f"{name}: {parameter.name} has a default"


def git_in(*, repository: Path, args: Sequence[str]) -> str:
    """One git command run `-C repository`, with `IDENTITY` and without the variables that point git at another
    repository; a failure is an assertion naming it."""
    done = subprocess.run(
        args=[GIT_PROGRAM, *IDENTITY, DIRECTORY_FLAG, str(repository), *args],
        cwd=str(repository),
        env=git_env(),
        capture_output=True,
        text=True,
        check=False,
        stdin=subprocess.DEVNULL,
        timeout=GIT_TIMEOUT_SECONDS,
    )
    if done.returncode != 0:
        raise AssertionError(f"git {DIRECTORY_FLAG} {repository} {' '.join(args)} failed: {done.stderr}")
    return done.stdout.strip()


def new_checkout(*, path: Path) -> Path:
    """`path`, made and initialised as its own git repository, whose git directory `path/.git` is its common
    directory."""
    path.mkdir(parents=True, exist_ok=True)
    git_in(repository=path, args=["init", "-q", "-b", TRUNK_BRANCH])
    return path


def linked_worktree(*, checkout: Path, path: Path) -> Path:
    """`path`, a linked worktree of `checkout` on a branch of its own, made after one empty commit there."""
    git_in(repository=checkout, args=["commit", "-q", "--allow-empty", "-m", EMPTY_COMMIT_MESSAGE])
    git_in(repository=checkout, args=["worktree", "add", "-q", "-b", LINKED_BRANCH, str(path)])
    return path


def record_path(*, checkout: Path) -> Path:
    """The root record of `checkout`'s clone: `framework-root.json` in its git common directory, `checkout/.git`."""
    return checkout / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME


def record_bytes_for(*, root: Path) -> bytes:
    """Design D3's record for `root`: `json.dumps(obj={"root": root.as_posix()})` and a line feed."""
    return (json.dumps(obj={ROOT_MEMBER: root.as_posix()}) + LINE_FEED).encode(encoding=TEXT_ENCODING)


def names_in(*, directory: Path) -> FrozenSet[str]:
    """The names `directory` holds."""
    return frozenset(path.name for path in directory.iterdir())


def tree_bytes(*, root: Path) -> Dict[str, Optional[bytes]]:
    """Every file (its bytes) and directory (None) under `root`, `.git` included, by POSIX path."""
    return {
        path.relative_to(root).as_posix(): (path.read_bytes() if path.is_file() else None)
        for path in sorted(root.rglob("*"))
    }


#: How a message may escape a root's text: as `repr`, `ascii` and `json.dumps` quote it.
TEXT_ESCAPES: Tuple[Callable[[str], str], ...] = (repr, ascii, json.dumps)


def root_texts(*, root: Path) -> Set[str]:
    """The texts by which a message may name `root`: as given and in the `/` form, each also as one of `TEXT_ESCAPES`
    escapes it, without its quotes."""
    plain = {str(root), root.as_posix()}
    return plain | {escape(text)[1:-1] for text in plain for escape in TEXT_ESCAPES}


def names_root(*, text: str, root: Path) -> bool:
    """Whether `text` names `root` in one of its `root_texts`."""
    return any(form in text for form in root_texts(root=root))


def make_directory_if_possible(*, path: Path) -> None:
    """`path` made a directory, its parents with it, where the platform allows its name; a refused name is left."""
    with contextlib.suppress(OSError, ValueError):
        path.mkdir(parents=True, exist_ok=True)


def make_refused_root(*, base: Path, parts: Sequence[str], how: str) -> None:
    """`base` joined with `parts`, made as `how` says: `MAKE_DIRECTORY` makes it and asserts it is a directory, so the
    row judges the root's text alone; `TRY_DIRECTORY` makes it where the platform allows the name."""
    path = base.joinpath(*parts)
    if how == MAKE_DIRECTORY:
        path.mkdir(parents=True)
        assert path.is_dir(), f"{path!r} is no directory once made, so the row would not judge its text alone"
    elif how == TRY_DIRECTORY:
        make_directory_if_possible(path=path)


def test_a_written_record_reads_back_through_framework_roots(tmp_path: Path) -> None:
    """Issue #174 AC-1.2 (design D3): `write_root_record(start=<checkout>, root=<usable root>)` writes design D3's text
    as the record in the clone's git common directory, leaves nothing else new there, and returns the record's path;
    `framework_roots` reads it back as that root from the main checkout and from a linked worktree, and `refuse_root`
    passes the root. A second write, from the linked worktree and naming another root, replaces the record in the
    common directory and writes none in the worktree's own git directory."""
    framework = tmp_path / FRAMEWORK_ROOT_NAME
    framework.mkdir()
    other = tmp_path / OTHER_FRAMEWORK_ROOT_NAME
    other.mkdir()
    checkout = new_checkout(path=tmp_path / TARGET_NAME)
    worktree = linked_worktree(checkout=checkout, path=tmp_path / LINKED_WORKTREE_NAME)
    common = checkout / GIT_DIR_NAME
    record = record_path(checkout=checkout)
    own_git_directory = common / WORKTREES_DIR_NAME / LINKED_WORKTREE_NAME
    assert own_git_directory.is_dir(), f"git made no {own_git_directory} for the linked worktree"
    names_before = names_in(directory=common)
    accessor = load_accessor()
    assert_has_record_writer(accessor=accessor)
    assert accessor.refuse_root(root=framework) is None
    written = accessor.write_root_record(start=checkout, root=framework)
    assert Path(written).resolve() == record.resolve(), f"the writer returned {written!r}, not {record}"
    assert record.read_bytes() == record_bytes_for(root=framework)
    assert names_in(directory=common) == names_before | {ROOT_RECORD_FILE_NAME}
    roots = accessor.framework_roots(start=checkout, default=checkout)
    assert roots == accessor.FrameworkRoots(framework=framework, target=checkout, record=record), roots
    linked = accessor.framework_roots(start=worktree, default=worktree)
    assert (linked.framework, linked.target) == (framework, worktree), linked
    assert linked.record is not None and linked.record.resolve() == record.resolve(), linked
    written = accessor.write_root_record(start=worktree, root=other)
    assert Path(written).resolve() == record.resolve(), f"the writer returned {written!r}, not {record}"
    assert record.read_bytes() == record_bytes_for(root=other)
    assert names_in(directory=common) == names_before | {ROOT_RECORD_FILE_NAME}
    assert ROOT_RECORD_FILE_NAME not in names_in(directory=own_git_directory)
    assert accessor.framework_roots(start=checkout, default=checkout).framework == other
    assert accessor.framework_roots(start=worktree, default=worktree).framework == other


@pytest.mark.parametrize(argnames="seeded", argvalues=(False, True), ids=("no-record", "a-record-naming-a-usable-root"))
@pytest.mark.parametrize(argnames=("parts", "absolute", "how"), argvalues=REFUSED_ROOT_CASES)
def test_a_refused_root_is_a_framework_root_error_naming_it_with_nothing_written(
    parts: Tuple[str, ...],
    absolute: bool,
    how: str,
    seeded: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Issue #174 AC-1.2 (design D3): a relative path (naming a directory of the working directory), a control or a
    delete character, a line feed, a part ending in a space or a period, and a missing directory: `refuse_root` and
    `write_root_record` each raise a `FrameworkRootError` naming the root; the checkout keeps every byte, `.git`
    included, and a record that named a usable root still reads back as that root."""
    monkeypatch.chdir(tmp_path)
    usable = tmp_path / USABLE_ROOT_NAME
    usable.mkdir()
    checkout = new_checkout(path=tmp_path / TARGET_NAME)
    record = record_path(checkout=checkout)
    if seeded:
        write_root_record(target=checkout, value=usable.as_posix())
    make_refused_root(base=tmp_path, parts=parts, how=how)
    root = tmp_path.joinpath(*parts) if absolute else Path(*parts)
    before = tree_bytes(root=checkout)
    accessor = load_accessor()
    assert_has_record_writer(accessor=accessor)
    with pytest.raises(accessor.FrameworkRootError) as judged:
        accessor.refuse_root(root=root)
    assert names_root(text=str(judged.value), root=root), f"refuse_root does not name {root!r}: {judged.value}"
    with pytest.raises(accessor.FrameworkRootError) as refused:
        accessor.write_root_record(start=checkout, root=root)
    assert names_root(text=str(refused.value), root=root), f"the writer does not name {root!r}: {refused.value}"
    assert any(names_root(text=detail, root=root) for detail in refused.value.details), refused.value.details
    assert tree_bytes(root=checkout) == before, f"a refused write of {root!r} changed the checkout"
    expected = (
        accessor.FrameworkRoots(framework=usable, target=checkout, record=record)
        if seeded
        else accessor.FrameworkRoots(framework=checkout, target=checkout, record=None)
    )
    assert accessor.framework_roots(start=checkout, default=checkout) == expected
    if how == NO_DIRECTORY:
        assert not root.exists(), f"a refused write made {root!r}"


@pytest.mark.parametrize(argnames="where", argvalues=(START_PLAIN, START_SUBDIRECTORY))
def test_a_start_that_is_not_the_top_of_a_checkout_is_refused_with_nothing_written(where: str, tmp_path: Path) -> None:
    """Issue #174 AC-1.2 (design D3): `write_root_record` from a directory that is no checkout, or from a subdirectory
    of a checkout, raises a `FrameworkRootError` naming that directory and writes nothing, though `refuse_root` passes
    the usable root it is given."""
    usable = tmp_path / USABLE_ROOT_NAME
    usable.mkdir()
    checkout = new_checkout(path=tmp_path / TARGET_NAME)
    plain = tmp_path / PLAIN_DIRECTORY_NAME
    plain.mkdir()
    subdirectory = checkout / SUBDIRECTORY_NAME
    subdirectory.mkdir()
    start = plain if where == START_PLAIN else subdirectory
    before = tree_bytes(root=tmp_path)
    accessor = load_accessor()
    assert_has_record_writer(accessor=accessor)
    assert accessor.refuse_root(root=usable) is None
    with pytest.raises(accessor.FrameworkRootError) as refused:
        accessor.write_root_record(start=start, root=usable)
    assert names_path(text=str(refused.value), path=start), f"the refusal does not name {start}: {refused.value}"
    assert tree_bytes(root=tmp_path) == before, f"a refused write from {start} wrote a file"


class RecordClone:
    """The property's checkout: its record's path, its git common directory, and the directory its roots lie under."""

    def __init__(self, *, checkout: Path, roots: Path) -> None:
        self.checkout = checkout
        self.common = checkout / GIT_DIR_NAME
        self.record = record_path(checkout=checkout)
        self.roots = roots


@pytest.fixture(scope="module")
def record_clone(tmp_path_factory: pytest.TempPathFactory) -> RecordClone:
    """Module-scoped, so the property's `@given` signature holds no function-scoped fixture."""
    base = tmp_path_factory.mktemp(basename=RECORD_CLONE_BASE_NAME)
    roots = base / ROOTS_DIR_NAME
    roots.mkdir()
    return RecordClone(checkout=new_checkout(path=base / TARGET_NAME), roots=roots)


class RootCase:
    """One root the property draws: its parts, whether it lies under a fresh directory or is relative, and whether the
    property tries to make it a directory first."""

    def __init__(self, *, parts: Tuple[str, ...], absolute: bool, make: bool) -> None:
        self.parts = parts
        self.absolute = absolute
        self.make = make

    def root(self, *, base: Path) -> Path:
        relative = Path(*self.parts)
        return base / relative if self.absolute else relative

    def __repr__(self) -> str:
        return f"RootCase(parts={self.parts!r}, absolute={self.absolute!r}, make={self.make!r})"


#: Issue #174 design D3's property domain, one character at a time: printable ASCII but `/`, spaces and periods,
#: non-ASCII but the control, format, surrogate, private-use and unassigned categories, and both line ends.
NON_ASCII_CHARACTERS = st.characters(
    codec=TEXT_ENCODING, min_codepoint=FIRST_NON_ASCII, exclude_categories=("Cc", "Cf", "Cs", "Co", "Cn")
)
PATH_CHARACTERS = st.one_of(
    st.characters(min_codepoint=FIRST_PRINTABLE, max_codepoint=LAST_PRINTABLE, exclude_characters=PART_SEPARATOR),
    st.sampled_from(elements=(SPACE, PERIOD)),
    NON_ASCII_CHARACTERS,
    st.sampled_from(elements=(LINE_FEED, CARRIAGE_RETURN)),
)
#: Characters every platform takes in a directory name, a space and a period among them, so a fair share of the drawn
#: roots is usable.
PLAIN_NAME_CHARACTERS = "abz019-_" + SPACE + PERIOD
PART_TEXTS = st.one_of(
    st.text(alphabet=st.sampled_from(elements=tuple(PLAIN_NAME_CHARACTERS)), min_size=1, max_size=PART_MAX_SIZE),
    st.text(alphabet=PATH_CHARACTERS, min_size=1, max_size=PART_MAX_SIZE),
)
ROOT_CASES = st.builds(
    RootCase,
    parts=st.lists(elements=PART_TEXTS, min_size=1, max_size=PARTS_MAX_SIZE).map(pack=tuple),
    absolute=st.sampled_from(elements=ABSOLUTE_DRAWS),
    make=st.booleans(),
)
#: The property's explicit examples (issue #174 design D3): two usable roots, the second with a space and periods
#: inside a part, and roots refused for a part ending in a space or a period, a non-ASCII letter, either line end,
#: being relative and being missing.
EXAMPLE_USABLE = RootCase(parts=(USABLE_ROOT_NAME,), absolute=True, make=True)
EXAMPLE_INNER_SPACE_AND_PERIODS = RootCase(
    parts=(f"inner{SPACE}space{PERIOD}and{PERIOD}period", USABLE_ROOT_NAME), absolute=True, make=True
)
EXAMPLE_TRAILING_SPACE = RootCase(parts=(f"trailing-space{SPACE}",), absolute=True, make=True)
EXAMPLE_TRAILING_PERIOD = RootCase(parts=(f"trailing-period{PERIOD}",), absolute=True, make=True)
EXAMPLE_NON_ASCII = RootCase(parts=(f"caf{NON_ASCII_LETTER}",), absolute=True, make=True)
EXAMPLE_LINE_FEED = RootCase(parts=(f"line{LINE_FEED}feed",), absolute=True, make=True)
EXAMPLE_CARRIAGE_RETURN = RootCase(parts=(f"carriage{CARRIAGE_RETURN}return",), absolute=True, make=True)
EXAMPLE_RELATIVE = RootCase(parts=(RELATIVE_ROOT_NAME,), absolute=False, make=False)
EXAMPLE_MISSING = RootCase(parts=(MISSING_ROOT_NAME,), absolute=True, make=False)


def makeable_under(*, path: Path, base: Path) -> bool:
    """Whether the property may make `path` a directory: absolute, under `base` by its parts, and no part below `base`
    made of periods and spaces only, which Windows could read as `.` or `..`."""
    head, tail = path.parts[: len(base.parts)], path.parts[len(base.parts) :]
    return path.is_absolute() and head == base.parts and all(part.strip(SPACE + PERIOD) for part in tail)


def reads_back_as(*, accessor: ModuleType, clone: RecordClone, data: bytes, root: Path) -> bool:
    """Today's reader as the property's oracle: whether `framework_roots`, with `data` written as `clone`'s record by
    hand, answers `root` as the framework root without raising. The record is removed again."""
    write_bytes(path=clone.record, data=data)
    try:
        roots = accessor.framework_roots(start=clone.checkout, default=clone.checkout)
    except accessor.FrameworkRootError:
        return False
    finally:
        clone.record.unlink()
    return bool(roots.framework == root)


def judged_usable(*, accessor: ModuleType, root: Path) -> bool:
    """Whether `refuse_root` passes `root`; a refusal must be a `FrameworkRootError` naming it."""
    try:
        accessor.refuse_root(root=root)
    except accessor.FrameworkRootError as error:
        assert names_root(text=str(error), root=root), f"refuse_root does not name {root!r}: {error}"
        return False
    return True


@hypothesis.settings(max_examples=WRITER_PROPERTY_EXAMPLES, deadline=None)
@hypothesis.given(case=ROOT_CASES)
@hypothesis.example(case=EXAMPLE_USABLE)
@hypothesis.example(case=EXAMPLE_INNER_SPACE_AND_PERIODS)
@hypothesis.example(case=EXAMPLE_TRAILING_SPACE)
@hypothesis.example(case=EXAMPLE_TRAILING_PERIOD)
@hypothesis.example(case=EXAMPLE_NON_ASCII)
@hypothesis.example(case=EXAMPLE_LINE_FEED)
@hypothesis.example(case=EXAMPLE_CARRIAGE_RETURN)
@hypothesis.example(case=EXAMPLE_RELATIVE)
@hypothesis.example(case=EXAMPLE_MISSING)
def test_the_writer_writes_exactly_when_the_reader_reads_its_text_back_as_that_root(
    record_clone: RecordClone, case: RootCase
) -> None:
    """Issue #174 AC-1.2 (design D3), a property over path texts (printable ASCII, spaces, periods, non-ASCII, line
    ends): `write_root_record` writes exactly when `framework_roots`, given design D3's text for the root as the
    record, reads it back as that root, and `refuse_root` passes the root exactly then. A write leaves that text as the
    record, nothing else new in the git common directory, and reads back as the root; a refusal is a
    `FrameworkRootError` naming the root, the common directory left as it was."""
    accessor = load_accessor()
    assert_has_record_writer(accessor=accessor)
    base = Path(tempfile.mkdtemp(dir=str(record_clone.roots)))
    root = case.root(base=base)
    if case.make and makeable_under(path=root, base=base):
        make_directory_if_possible(path=root)
    record_clone.record.unlink(missing_ok=True)
    text = record_bytes_for(root=root)
    reads_back = reads_back_as(accessor=accessor, clone=record_clone, data=text, root=root)
    judged = judged_usable(accessor=accessor, root=root)
    names_before = names_in(directory=record_clone.common)
    refusal: Optional[BaseException] = None
    try:
        accessor.write_root_record(start=record_clone.checkout, root=root)
    except accessor.FrameworkRootError as error:
        refusal = error
    verdict = f"{case!r} as {root.as_posix()!r}: the reader {'reads' if reads_back else 'refuses'} design D3's text"
    assert judged == reads_back, f"{verdict}, refuse_root {'passes' if judged else 'refuses'} the root"
    wrote = refusal is None
    assert wrote == reads_back, f"{verdict}, the writer {'wrote' if wrote else 'refused'}: {refusal}"
    if wrote:
        held = record_clone.record.read_bytes()
        assert held == text, f"{verdict}; the record holds {held!r}"
        assert names_in(directory=record_clone.common) == names_before | {ROOT_RECORD_FILE_NAME}, verdict
        roots = accessor.framework_roots(start=record_clone.checkout, default=record_clone.checkout)
        assert roots.framework == root, f"{verdict}; the written record reads back as {roots!r}"
    else:
        assert names_root(text=str(refusal), root=root), f"{verdict}; the refusal does not name the root: {refusal}"
        assert names_in(directory=record_clone.common) == names_before, f"{verdict}; the refusal left a file"
