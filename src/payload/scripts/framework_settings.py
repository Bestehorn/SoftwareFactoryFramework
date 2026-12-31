"""framework_settings.py - the framework's settings: one schema, one resolution and one command line (issue #91), the
scripts' resolver of the framework root (issue #182), and the writer of its root record (issue #174).

Installed from ``src/payload/scripts/framework_settings.py`` to ``scripts/framework_settings.py``. The hooks load it by
path and never register it in ``sys.modules``; the git wrappers and the merge steward import it from their own
directory; agents run its command line from the project root. Standard library only, Python 3.9+. Importing it only
defines names: no logging configuration, no ``sys.path`` change and no file access.

THE FRAMEWORK ROOT (issue #182). A clone may keep the framework's files in another directory, the framework root, named
by its root record: framework-root.json in the clone's git common directory, which its linked worktrees share. The
record holds {"root": "<absolute path>"} as json.dumps writes it, in printable ASCII with no backslash, a line end
allowed. ``framework_roots`` reads it for the directory a script starts in, finding the common directory from that
directory's .git as git lays it out (a .git directory, or a .git file's gitdir: line and its commondir file), and
starts no process. No record, or a directory that is not the top of a checkout: the script's own root, so every path
and message is as before. A usable root, an existing directory named by an absolute path in the platform's
``Path.as_posix()`` form no part of which ends in a space or a period: the framework's files under it, the clone's own
state in the working directory. Any other record, or one that cannot be read: a ``FrameworkRootError`` naming the
record and, where it holds one, the path. ``main`` resolves the root once, after its arguments parse, and reads every
file below under the root it returns, each origin named relative to that root.

THE RECORD'S WRITER (issue #174, design D3). ``write_root_record(start=..., root=...)`` writes the record of the clone
whose checkout's top is ``start``: json.dumps of {"root": root.as_posix()} and a line feed, through
``write_atomically``, into the git common directory found as the reader finds it, and returns the record's path. It
first calls ``refuse_root(root=...)``, which reads that text with the reader's own grammar and raises a
``FrameworkRootError`` naming the root unless the text reads back as that root and the root is usable; a ``start``
that is not the top of a checkout is a ``FrameworkRootError`` naming it. On a refusal nothing is written. One module
holds the grammar for the writer and the reader, so no record the writer writes is one the reader refuses.

THE FILES (relative to the project root, or to the framework root a root record names)
  config/framework.json        the project file, COMMITTED: the values this project changes, nested by key path,
                               for example {"delivery": {"merge": "steward", "steward": {"batch_size": 2}}}
  config/framework.local.json  the machine file, gitignored: the machine-scoped keys only (gitlab.token_type)
  credentials/gitlab-pat.txt   the GitLab token, one line; it is never a key and never printed
A member named "_comment" is accepted and skipped at every level. Both new files are validated whole on every read: an
unknown key, a value of the wrong type or outside the key's allowed values, a project-scoped key in the machine file,
or a file that is not one JSON object is a ``SettingsError`` that names the file and every key at fault.

THE RESOLUTION. Each later layer wins: the schema default; the project file; the token type of config/gitlab.json
while the token file holds no token; the machine file. Every value carries its origin: "default", the path of a file,
or "<ref>:config/framework.json" for a trunk blob.

THE ONE-RELEASE FALLBACK. While config/framework.json does not exist, config/delivery.json answers the delivery.* keys
and config/gitlab.json the project-scoped gitlab.* keys, as the files hold them (each reader keeps its own checks); a
member the schema does not know is skipped and listed in ``Settings.ignored``. A read of one namespace never opens the
old file of the other. The GitLab token comes from credentials/gitlab-pat.txt when that file holds one, else from the
``token`` of config/gitlab.json, and only while ``git check-ignore`` reports that file ignored. ``migrate`` writes the
new files and the token file from the old files, checks that every value and the token resolve as before, and only
then deletes the old files. ``set`` of a project key is refused beside an old file while config/framework.json does
not exist (``MESSAGE_MIGRATE_FIRST``); ``refuse_beside_old_files`` is that refusal alone, for the installer's
``adopt``, which writes project keys after its other refusals (issue #169).

USAGE (from the project root, or from a checkout whose root record names the framework root)
  python scripts/framework_settings.py schema [--json]          every key: type, default, allowed values, meaning, scope
  python scripts/framework_settings.py get KEY [--trunk]        prints <the value as JSON> (<its origin>)
  python scripts/framework_settings.py list [--json] [--trunk]  every key, its value and its origin
  python scripts/framework_settings.py check [--trunk]          validates the files in effect and lists every problem
  python scripts/framework_settings.py set KEY VALUE            writes the key's file atomically; no git, no PR
  python scripts/framework_settings.py migrate                  moves the old files to the new ones
``--trunk`` reads the project layer from refs/remotes/<delivery.remote>/<delivery.trunk> with one
``git cat-file --batch`` and fetches nothing; the machine file and the token type stay local.

EXIT CODES  0 done; 1 a settings error, a root record naming no usable framework root included (every problem on
standard error, no traceback); 2 a usage error.
"""

from __future__ import annotations

import argparse
import copy
import json
import logging
import os
import re
import subprocess  # nosec B404  # git with a fixed argv (cat-file, check-ignore), never a shell
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, FrozenSet, List, Optional, Sequence, Tuple

LOGGER_NAME = "framework_settings"
PROGRAM = "framework_settings.py"
logger = logging.getLogger(name=LOGGER_NAME)

EXIT_OK = 0
EXIT_SETTINGS_ERROR = 1

# --- Namespaces, prefixes and keys ----------------------------------------------------------------------------------
NAMESPACE_DELIVERY = "delivery"
NAMESPACE_GITLAB = "gitlab"
NAMESPACE_UPDATE = "update"
NAMESPACES: Tuple[str, ...] = (NAMESPACE_DELIVERY, NAMESPACE_GITLAB, NAMESPACE_UPDATE)
KEY_SEPARATOR = "."
PREFIX_DELIVERY = "delivery."
PREFIX_GITLAB = "gitlab."
PREFIX_STEWARD = "delivery.steward."
PREFIX_UPDATE = "update."
KEY_DELIVERY_MERGE = "delivery.merge"
KEY_DELIVERY_VERIFICATION = "delivery.verification"
KEY_DELIVERY_TRUNK = "delivery.trunk"
KEY_DELIVERY_HOST = "delivery.host"
KEY_DELIVERY_REMOTE = "delivery.remote"
KEY_GITLAB_HOSTNAME = "gitlab.hostname"
KEY_GITLAB_PROJECT_ID = "gitlab.project_id"
KEY_GITLAB_IN_PROGRESS_LABEL = "gitlab.in_progress_label"
KEY_GITLAB_TOKEN_TYPE = "gitlab.token_type"  # nosec B105  # a settings key, not a secret
KEY_UPDATE_MODE = "update.mode"
KEY_UPDATE_CHECK_INTERVAL_HOURS = "update.check_interval_hours"
KEY_UPDATE_MINIMUM_RELEASE_AGE_DAYS = "update.minimum_release_age_days"
KEY_UPDATE_SOURCE_URL = "update.source_url"

# --- JSON members ---------------------------------------------------------------------------------------------------
COMMENT_MEMBER = "_comment"
TOKEN_MEMBER = "token"  # nosec B105  # the config/gitlab.json member that holds the token, not a secret
TOKEN_TYPE_MEMBER = KEY_GITLAB_TOKEN_TYPE[len(PREFIX_GITLAB) :]
FIELD_KEY = "key"
FIELD_TYPE = "type"
FIELD_DEFAULT = "default"
FIELD_ALLOWED = "allowed"
FIELD_MEANING = "meaning"
FIELD_SCOPE = "scope"
FIELD_VALUE = "value"
FIELD_ORIGIN = "origin"

# --- Kinds, scopes and origins --------------------------------------------------------------------------------------
KIND_STRING = "string"
KIND_INTEGER = "integer"
KIND_BOOLEAN = "boolean"
KIND_STRING_LIST = "string-list"
KIND_STRING_OR_INTEGER = "string-or-integer"
SCOPE_PROJECT = "project"
SCOPE_MACHINE = "machine"
ORIGIN_DEFAULT = "default"

# --- Allowed values (merge_steward.MERGE_MODES, VERIFICATION_MODES and HOSTS; gitlab_api.transport.TokenType) --------
MERGE_MODES: Tuple[str, ...] = ("steward", "direct")
VERIFICATION_MODES: Tuple[str, ...] = ("watcher", "session", "none")
HOSTS: Tuple[str, ...] = ("", "github", "gitlab")
TOKEN_TYPES: Tuple[str, ...] = ("private", "bearer", "job")
UPDATE_MODE_AUTO = "auto"
UPDATE_MODE_ASK = "ask"
UPDATE_MODE_OFF = "off"
UPDATE_MODES: Tuple[str, ...] = (UPDATE_MODE_AUTO, UPDATE_MODE_ASK, UPDATE_MODE_OFF)

# --- Files ----------------------------------------------------------------------------------------------------------
CONFIG_DIR = Path("config")
PROJECT_FILE = CONFIG_DIR / "framework.json"
MACHINE_FILE_NAME = "framework.local.json"
DELIVERY_FILE_NAME = "delivery.json"
GITLAB_FILE_NAME = "gitlab.json"
TOKEN_FILE = Path("credentials") / "gitlab-pat.txt"
PROJECT_RELATIVE = PROJECT_FILE.as_posix()
DELIVERY_RELATIVE = (CONFIG_DIR / DELIVERY_FILE_NAME).as_posix()
GITLAB_RELATIVE = (CONFIG_DIR / GITLAB_FILE_NAME).as_posix()
TOKEN_RELATIVE = TOKEN_FILE.as_posix()
TEXT_ENCODING = "utf-8"
LINE_END = "\n"
TEMPORARY_PREFIX = ".framework-settings-"
TEMPORARY_SUFFIX = ".tmp"
# The replace of a written file is tried this often, pausing REPLACE_PAUSE_SECONDS times the attempt number after a
# PermissionError (half a second in all), before the refusal is reported (`_replace`).
REPLACE_ATTEMPTS = 5
REPLACE_PAUSE_SECONDS = 0.05
JSON_INDENT = 2
PLACEHOLDER_PREFIX = "PASTE_"

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
CAT_FILE_BATCH: Tuple[str, ...] = (GIT_PROGRAM, "cat-file", "--batch")
CHECK_IGNORE_QUIET: Tuple[str, ...] = (GIT_PROGRAM, "check-ignore", "-q")
BATCH_COMMAND = " ".join(CAT_FILE_BATCH)
CHECK_IGNORE_COMMAND = " ".join(CHECK_IGNORE_QUIET[:2])
GIT_TIMEOUT_SECONDS = 60
REMOTE_REFS_PREFIX = "refs/remotes/"
BATCH_ANSWER_COUNT = 3
BATCH_MISSING = b"missing"
BATCH_FIELD_SEPARATOR = b" "
BATCH_LINE_END = b"\n"
BATCH_HEADER_FIELDS = 3
BLOB_TYPE = "blob"
#: git-scm.com `git-check-ref-format` rules 3, 4, 5, 8 and 10: none of these may appear in a ref name (design D6).
REF_FORBIDDEN_CHARACTERS: FrozenSet[str] = frozenset(":~^?*[\\")
REF_FORBIDDEN_SEQUENCES: Tuple[str, ...] = ("..", "@{")

# --- The framework root (issue #182, design D1) ---------------------------------------------------------------------
#: The root record's name in the git common directory; `hooklib.ROOT_RECORD_FILENAME` is the same name (a test holds
#: them equal).
ROOT_RECORD_FILE_NAME = "framework-root.json"
ROOT_MEMBER = "root"
GIT_DIR_NAME = ".git"
GITDIR_PREFIX = "gitdir:"
COMMONDIR_FILE_NAME = "commondir"
POINTER_DECODE_ERRORS = "replace"
#: Removed from the record's bytes before the rest is judged: every carriage return and every line feed.
RECORD_LINE_BREAKS: Tuple[bytes, ...] = (b"\r", b"\n")
#: The record's printable ASCII: space through tilde (the POSIX locale's `print` class).
RECORD_FIRST_PRINTABLE = ord(" ")
RECORD_LAST_PRINTABLE = ord("~")
RECORD_ENCODING = "ascii"
RECORD_QUOTE = '"'
RECORD_BACKSLASH = "\\"
RECORD_PADDING = " "
#: The record's parts at its double quotes, the first, third and fifth stripped of spaces: `{`, the member, `:`, the
#: value, `}`.
RECORD_FRAME: Tuple[str, str, str, str] = ("{", ROOT_MEMBER, ":", "}")
RECORD_PART_COUNT = 5
RECORD_FORM = f'{{"{ROOT_MEMBER}": "<absolute path>"}}'
WINDOWS_OS_NAME = "nt"
#: What follows the drive letter of an absolute value on Windows, in `Path.as_posix()`'s form.
WINDOWS_DRIVE_FORM = ":/"
PART_SEPARATOR = "/"
#: A value, a `/` appended, holds one of these exactly when one of its parts ends in a space or a period.
PART_ENDINGS: Tuple[str, ...] = (" /", "./")

# --- Texts ----------------------------------------------------------------------------------------------------------
MIGRATE_COMMAND = f"python scripts/{PROGRAM} migrate"
SCHEMA_COMMAND = f"python scripts/{PROGRAM} schema"
MESSAGE_MIGRATE_FIRST = f"{PROJECT_RELATIVE} does not exist yet: run {MIGRATE_COMMAND} first"
MESSAGE_GITLAB_PAT_MISSING = (
    f"{TOKEN_RELATIVE} is missing or holds the placeholder: paste your GitLab token (one line) into it"
)
MESSAGE_GITLAB_JSON_NOT_IGNORED = (
    f"{GITLAB_RELATIVE} is not ignored by git, so it must not hold a token: put the token in {TOKEN_RELATIVE}"
)
MESSAGE_GITLAB_CREDENTIAL_CHANGES = (
    f"migrate would change the GitLab token: {TOKEN_RELATIVE} is read stripped of its outer whitespace, and the "
    f"token {GITLAB_RELATIVE} holds is not; correct it there and run migrate again. Nothing was written"
)
MESSAGE_KEPT = f"migrate: the read-back failed, so {DELIVERY_RELATIVE} and {GITLAB_RELATIVE} are kept"
LINE_WROTE = "wrote"
LINE_DELETED = "deleted"
LINE_NOTHING_TO_MIGRATE = "nothing to migrate"
NO_FILE_JUDGED = "no settings file (every key is at its default)"
MESSAGE_RECORD_FORM = f"does not hold {RECORD_FORM} in printable ASCII"
MESSAGE_ROOT_NOT_USABLE = "is not a directory named by an absolute path with no part ending in a space or a period"
MESSAGE_ROOT_NOT_HELD = (
    f"cannot be held by the root record: json.dumps escapes a character of it (one outside printable ASCII, a double "
    f"quote or a backslash), so {RECORD_FORM} would not read back as it"
)
MESSAGE_NOT_A_CHECKOUT = "is not the top of a git checkout, so no git common directory holds its root record"

# --- The command line -----------------------------------------------------------------------------------------------
CMD_SCHEMA = "schema"
CMD_GET = "get"
CMD_LIST = "list"
CMD_CHECK = "check"
CMD_SET = "set"
CMD_MIGRATE = "migrate"
OPTION_JSON = "--json"
OPTION_TRUNK = "--trunk"
ARGUMENT_COMMAND = "command"
ARGUMENT_KEY = "key"
ARGUMENT_VALUE = "value"
INTEGER_TEXT = re.compile(pattern=r"-?[0-9]+")
DIGITS_TEXT = re.compile(pattern=r"[0-9]+")
BOOLEAN_TEXTS: Dict[str, bool] = {"true": True, "false": False}


# --- Errors ---------------------------------------------------------------------------------------------------------


class SettingsError(Exception):
    """A refused settings file, key, value or token: the base of every error this module raises.

    The message names the source and the key at fault, never a token. ``details`` holds one line per problem found
    (the message itself when there is one problem), which the command line prints one per line."""

    def __init__(self, message: str, details: Optional[Sequence[str]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: Tuple[str, ...] = tuple(details) if details else (message,)


class TokenMissingError(SettingsError):
    """No source holds a GitLab token (design D7, rule 3): ``migrate`` reads this one as "no token"."""


class FrameworkRootError(SettingsError):
    """A root record that names no usable framework root, or a record, ``.git`` or ``commondir`` file that cannot be
    read (issue #182, design D1 and D3). The message names the file and, where the record's grammar matched, the path
    it holds; a script refuses on it before it reads or writes a framework file. The record's writer raises it too
    (issue #174, design D3), for a root its record would not name as a usable root and for a start that is not the top
    of a checkout, naming that root or that start."""


# --- The schema -----------------------------------------------------------------------------------------------------


class Key:
    """One setting: its dotted name, kind, default, allowed values (None: any value of its kind), meaning and scope."""

    __slots__ = ("name", "kind", "default", "allowed", "meaning", "scope")

    def __init__(
        self, *, name: str, kind: str, default: object, allowed: Optional[Tuple[str, ...]], meaning: str, scope: str
    ) -> None:
        self.name = name
        self.kind = kind
        self.default = default
        self.allowed = allowed
        self.meaning = meaning
        self.scope = scope


def _kind_of_default(*, default: object) -> str:
    """The kind of a steward key, which is that of its default (design D2)."""
    if isinstance(default, bool):
        return KIND_BOOLEAN
    if isinstance(default, int):
        return KIND_INTEGER
    if isinstance(default, list):
        return KIND_STRING_LIST
    return KIND_STRING


#: Today's `merge_steward.STEWARD_DEFAULTS`, in its order: (name, default, meaning).
_STEWARD_ROWS: Tuple[Tuple[str, object, str], ...] = (
    ("queue_label", "queue", "The label that puts a PR in the merge queue."),
    ("failed_label", "queue-failed", "The label of a PR that left the queue because its train failed."),
    ("conflict_label", "queue-conflict", "The label of a PR dropped from a train by a merge conflict."),
    (
        "retried_label",
        "queue-retried",
        "The label of a PR on its one retry after a failed train: it is tested alone in its own train beside the "
        "next batch.",
    ),
    ("hold_label", "do-not-merge", "The label that keeps a PR out of every batch."),
    (
        "rework_label",
        "needs-rework",
        "The label of an issue returned to its author: its PR left the queue or its post-deploy check failed.",
    ),
    (
        "awaiting_label",
        "awaiting-verification",
        "The label of an issue whose landing waits for its post-deploy verdict.",
    ),
    ("verified_label", "verified", "The label of an issue whose post-deploy check passed."),
    ("verification_failed_label", "verification-failed", "The label of an issue whose post-deploy check failed."),
    ("closeout_label", "needs-closeout", "The label of a verified issue whose counted checklist is not complete yet."),
    (
        "reverify_label",
        "reverify",
        "The label of an open issue that asks for a fresh deploy of the trunk; the steward consumes it.",
    ),
    ("in_progress_label", "in-progress", "The claim label the steward removes when it returns an issue to the pool."),
    ("batch_size", 4, "The most PRs one batch of trains holds."),
    ("parallel_trains", True, "Whether a batch's trains run in parallel; false: one PR per batch."),
    ("train_prefix", "steward/train-", "The prefix of the train branches; it ends with '-' and holds no '..'."),
    ("require_pr_ci", True, "Whether a PR needs green PR CI on its current head to join a batch."),
    ("require_approval", False, "Whether a PR needs an approval to join a batch."),
    (
        "retry_culprit_once",
        True,
        "Whether the culprit of a red train that does not carry retried_label is retried once, alone in its own "
        "train beside the next batch (a train that could not run its CI is always retried so).",
    ),
    ("ci_workflow", "ci.yml", "The CI workflow a train runs."),
    ("deploy_workflow", "", "The deploy workflow the steward starts after a landing; empty: none is started."),
    ("steward_workflow", "merge-steward.yml", "The workflow that runs the steward's tick."),
    (
        "dispatch_grace_minutes",
        10,
        "How long a train waits for its CI run before the steward dispatches it again; after twice that, it did "
        "not run.",
    ),
    ("train_timeout_minutes", 240, "How long a train's CI may stay pending before the train counts as not run."),
    ("git_user_name", "merge-steward", "The git user name of the steward's merge commits."),
    ("git_user_email", "merge-steward@noreply.invalid", "The git user email of the steward's merge commits."),
    (
        "github_api",
        "",
        "The GitHub API URL; empty: derived from the remote's host (github.com, or GitHub Enterprise's /api/v3).",
    ),
    ("gitlab_url", "", "The GitLab URL the steward calls; empty: derived from the remote."),
    ("gitlab_project", "", "The GitLab project the steward acts on; empty: derived from the remote."),
    (
        "cookie_file",
        "",
        "A Netscape cookie file (gitignored) for an authenticating proxy in front of the host, sent with every API "
        "call and git push.",
    ),
    (
        "status_label",
        "delivery-status",
        "The label of the one closed issue whose body records each deploy environment's last green deploy and red "
        "streak.",
    ),
    ("landing_grace_minutes", 3, "How long a landing decision may wait for a tick before wait-landed dispatches one."),
    (
        "reference_keywords",
        ["refs", "references"],
        "The words that make '<word> #N' a reference the steward acts on; never a closing keyword.",
    ),
    (
        "overlap_exempt_paths",
        ["docs/findings-ledger.md", "docs/lessons-learned.md", "docs/archive/*.md"],
        "The files whose changes do not count as overlap when the steward plans a batch: paths from the repository "
        "root, each '/'-separated part matched alone with the wildcards *, ? and [...] ([!...] negates); list only "
        "files git merges without conflict (merge=union in .gitattributes).",
    ),
    (
        "batches_in_flight",
        2,
        "The most ordinary batches the steward keeps in flight at once, each built on the last train of the one "
        "before; at least 1 (1: one batch at a time, a solo retry train in flight holding the slot). Above 1 the solo "
        "retry train is not counted. Up to batches_in_flight × batch_size train runs (batches_in_flight with "
        "parallel_trains false) and one solo train run are in flight at once; the runs of a batch abandoned while "
        "they still go are not cancelled (the steward deletes its branches only) and hold their runners beside the "
        "runs of its rebuild. Keep it within what the project's CI runs at once.",
    ),
)

#: Every key, in the order of design D2.
SCHEMA: Tuple[Key, ...] = (
    Key(
        name=KEY_DELIVERY_MERGE,
        kind=KIND_STRING,
        default="direct",
        allowed=MERGE_MODES,
        meaning="How a change lands: 'steward' (workers enqueue with the wrapper's enqueue-pr; only the merge "
        "steward writes the trunk) or 'direct' (approve-pr and merge-pr).",
        scope=SCOPE_PROJECT,
    ),
    Key(
        name=KEY_DELIVERY_VERIFICATION,
        kind=KIND_STRING,
        default="session",
        allowed=VERIFICATION_MODES,
        meaning="How a landing is verified: 'watcher' (the deploy pipeline's last job verifies by ancestry and closes "
        "the issue), 'session' (the worker waits for the post-merge pipeline) or 'none' (the landing is the verdict).",
        scope=SCOPE_PROJECT,
    ),
    Key(
        name=KEY_DELIVERY_TRUNK,
        kind=KIND_STRING,
        default="main",
        allowed=None,
        meaning="The trunk branch: the one the steward lands on, the merge-steward gate protects and --trunk reads.",
        scope=SCOPE_PROJECT,
    ),
    Key(
        name=KEY_DELIVERY_HOST,
        kind=KIND_STRING,
        default="",
        allowed=HOSTS,
        meaning="The one host the merge queue lives on, 'github' or 'gitlab'; unset, the wrappers and the steward "
        "read github and the hooks keep the old wrapper order.",
        scope=SCOPE_PROJECT,
    ),
    Key(
        name=KEY_DELIVERY_REMOTE,
        kind=KIND_STRING,
        default="origin",
        allowed=None,
        meaning="The git remote of the trunk; --trunk reads refs/remotes/<remote>/<trunk>.",
        scope=SCOPE_PROJECT,
    ),
    *(
        Key(
            name=PREFIX_STEWARD + name,
            kind=_kind_of_default(default=default),
            default=default,
            allowed=None,
            meaning=meaning,
            scope=SCOPE_PROJECT,
        )
        for name, default, meaning in _STEWARD_ROWS
    ),
    Key(
        name=KEY_GITLAB_HOSTNAME,
        kind=KIND_STRING,
        default="",
        allowed=None,
        meaning="The GitLab host: gitlab.com or a self-hosted instance; unset, the GitLab wrapper refuses to run.",
        scope=SCOPE_PROJECT,
    ),
    Key(
        name=KEY_GITLAB_PROJECT_ID,
        kind=KIND_STRING_OR_INTEGER,
        default="",
        allowed=None,
        meaning="The GitLab project: its numeric ID or its <namespace>/<path> path; unset, the GitLab wrapper "
        "refuses to run.",
        scope=SCOPE_PROJECT,
    ),
    Key(
        name=KEY_GITLAB_IN_PROGRESS_LABEL,
        kind=KIND_STRING,
        default="in-progress",
        allowed=None,
        meaning="The label the GitLab wrapper's issue start adds and verifies.",
        scope=SCOPE_PROJECT,
    ),
    Key(
        name=KEY_GITLAB_TOKEN_TYPE,
        kind=KIND_STRING,
        default="private",
        allowed=TOKEN_TYPES,
        meaning="How this machine sends the GitLab token: 'private' (PRIVATE-TOKEN), 'bearer' (Authorization: Bearer) "
        "or 'job' (JOB-TOKEN).",
        scope=SCOPE_MACHINE,
    ),
    Key(
        name=KEY_UPDATE_MODE,
        kind=KIND_STRING,
        default=UPDATE_MODE_ASK,
        allowed=UPDATE_MODES,
        meaning="How this project takes framework updates: 'auto' (the daily check runs, and each new release is filed "
        "and applied), 'ask' (the daily check runs, and each new release is filed for approval) or 'off' (no check).",
        scope=SCOPE_PROJECT,
    ),
    Key(
        name=KEY_UPDATE_CHECK_INTERVAL_HOURS,
        kind=KIND_INTEGER,
        default=24,
        allowed=None,
        meaning="The hours between two listings of the framework's release tags on one clone, before this host's "
        "offset of less than an hour.",
        scope=SCOPE_PROJECT,
    ),
    Key(
        name=KEY_UPDATE_MINIMUM_RELEASE_AGE_DAYS,
        kind=KIND_INTEGER,
        default=2,
        allowed=None,
        meaning="The days after the date in a release's tag before the update check reports the release available.",
        scope=SCOPE_PROJECT,
    ),
    Key(
        name=KEY_UPDATE_SOURCE_URL,
        kind=KIND_STRING,
        default="",
        allowed=None,
        meaning="The framework's git URL, whose release tags the update check lists; empty: the check is not "
        "configured.",
        scope=SCOPE_PROJECT,
    ),
)
SCHEMA_BY_NAME: Dict[str, Key] = {key.name: key for key in SCHEMA}


def _object_paths(*, names: Sequence[str]) -> FrozenSet[str]:
    """Every proper dotted prefix of a key name: the members that must hold an object (the namespaces, and
    `delivery.steward`)."""
    paths = set()
    for name in names:
        parts = name.split(sep=KEY_SEPARATOR)
        for end in range(1, len(parts)):
            paths.add(KEY_SEPARATOR.join(parts[:end]))
    return frozenset(paths)


OBJECT_PATHS: FrozenSet[str] = _object_paths(names=[key.name for key in SCHEMA])
#: The members of config/gitlab.json that `migrate` writes into the project file.
GITLAB_PROJECT_MEMBERS: Tuple[str, ...] = tuple(
    key.name[len(PREFIX_GITLAB) :]
    for key in SCHEMA
    if key.name.startswith(PREFIX_GITLAB) and key.scope == SCOPE_PROJECT
)
#: The members of config/gitlab.json that are no project-layer key: the token (skipped unlisted) and its type (the
#: token-type layer).
GITLAB_LEGACY_SKIPPED: FrozenSet[str] = frozenset({TOKEN_MEMBER, TOKEN_TYPE_MEMBER})


def _namespace_of(*, name: str) -> str:
    return name.partition(KEY_SEPARATOR)[0]


def _schema_key(*, name: str) -> Key:
    """The schema entry of `name`; an unknown key raises."""
    entry = SCHEMA_BY_NAME.get(name)
    if entry is None:
        raise SettingsError(message=f"{name}: unknown key; {SCHEMA_COMMAND} lists every key")
    return entry


def defaults_under(*, prefix: str) -> Dict[str, object]:
    """The default of every key that starts with `prefix`, by its name after the prefix (a copy)."""
    found = {key.name[len(prefix) :]: copy.deepcopy(x=key.default) for key in SCHEMA if key.name.startswith(prefix)}
    if not found:
        raise SettingsError(message=f"no key starts with {prefix!r}; {SCHEMA_COMMAND} lists every key")
    return found


def schema_document() -> List[Dict[str, object]]:
    """One object per key, in schema order: key, type, default, allowed (a list or None), meaning and scope."""
    return [
        {
            FIELD_KEY: key.name,
            FIELD_TYPE: key.kind,
            FIELD_DEFAULT: copy.deepcopy(x=key.default),
            FIELD_ALLOWED: None if key.allowed is None else list(key.allowed),
            FIELD_MEANING: key.meaning,
            FIELD_SCOPE: key.scope,
        }
        for key in SCHEMA
    ]


# --- The resolution -------------------------------------------------------------------------------------------------


class Settings:
    """The resolution of one read: a value and its origin per key of the namespaces read, and `ignored`, the dotted
    name of every old-file member the read skipped (design D7)."""

    __slots__ = ("_values", "_origins", "_namespaces", "ignored")

    def __init__(
        self,
        *,
        values: Dict[str, object],
        origins: Dict[str, str],
        namespaces: Tuple[str, ...],
        ignored: Tuple[str, ...],
    ) -> None:
        self._values = values
        self._origins = origins
        self._namespaces = namespaces
        self.ignored = ignored

    def value(self, *, key: str) -> object:
        """The value of `key` (a copy); a key the schema does not hold, or one outside the namespaces read, raises."""
        return copy.deepcopy(x=self._values[self._known(key=key)])

    def origin(self, *, key: str) -> str:
        """Where the value of `key` came from: `default`, a file's path, or `<ref>:<path>` for a trunk blob."""
        return self._origins[self._known(key=key)]

    def under(self, *, prefix: str) -> Dict[str, object]:
        """Every value whose key starts with `prefix`, by its name after the prefix."""
        names = [key.name for key in SCHEMA if key.name.startswith(prefix)]
        if not names:
            raise SettingsError(message=f"no key starts with {prefix!r}; {SCHEMA_COMMAND} lists every key")
        return {name[len(prefix) :]: self.value(key=name) for name in names}

    def _known(self, *, key: str) -> str:
        namespace = _namespace_of(name=_schema_key(name=key).name)
        if namespace not in self._namespaces:
            raise SettingsError(
                message=f"{key}: the {namespace} settings were not read (read: {', '.join(self._namespaces)})"
            )
        return key


class _Layer:
    """One source of values: its origin and the values it holds, by dotted key."""

    __slots__ = ("origin", "values")

    def __init__(self, *, origin: str, values: Dict[str, object]) -> None:
        self.origin = origin
        self.values = values


class _Reading:
    """The project layer of one read: its layers, the old-file members it skipped, the new-file problems found."""

    __slots__ = ("layers", "ignored", "problems")

    def __init__(self) -> None:
        self.layers: List[_Layer] = []
        self.ignored: List[str] = []
        self.problems: List[str] = []


def _settled(*, namespaces: Tuple[str, ...], layers: Sequence[_Layer], ignored: Sequence[str]) -> Settings:
    """The defaults of the namespaces read, each layer in turn winning over them."""
    values: Dict[str, object] = {}
    origins: Dict[str, str] = {}
    for key in SCHEMA:
        if _namespace_of(name=key.name) in namespaces:
            values[key.name] = key.default
            origins[key.name] = ORIGIN_DEFAULT
    for layer in layers:
        for name, value in layer.values.items():
            if name in values:
                values[name] = value
                origins[name] = layer.origin
    return Settings(values=values, origins=origins, namespaces=namespaces, ignored=tuple(ignored))


# --- Sources and parsing --------------------------------------------------------------------------------------------


def _reason(*, error: BaseException) -> str:
    """The short text of an OS or process failure: its strerror when it has one, else its message."""
    strerror = error.strerror if isinstance(error, OSError) else None
    return strerror or str(error) or type(error).__name__


def _bytes_of(*, path: Path, name: str) -> bytes:
    try:
        return path.read_bytes()
    except OSError as error:
        reason = _reason(error=error)
    raise SettingsError(message=f"{name}: cannot be read: {reason}")


def _text_of(*, data: bytes, name: str) -> str:
    """`data` decoded as UTF-8. The refusal is raised outside the handler, so no traceback can chain the decode error,
    whose `object` holds the file's bytes."""
    try:
        return data.decode(encoding=TEXT_ENCODING)
    except UnicodeDecodeError:
        pass
    raise SettingsError(message=f"{name}: not UTF-8 text")


def _json_of(*, text: str, name: str) -> object:
    """`text` parsed as JSON. A refusal gives the position only and never chains the decode error, whose `doc` holds
    the file (`config/gitlab.json` holds the token)."""
    try:
        return json.loads(s=text)
    except json.JSONDecodeError as error:
        problem = f"{error.msg} at line {error.lineno}, column {error.colno}"
    except (ValueError, RecursionError) as error:
        # An integer over the interpreter's digit limit, or nesting deeper than the recursion limit.
        problem = type(error).__name__
    raise SettingsError(message=f"{name}: not valid JSON: {problem}")


def _utf8(*, text: str, name: str) -> bytes:
    try:
        return text.encode(encoding=TEXT_ENCODING)
    except UnicodeEncodeError:
        pass
    raise SettingsError(message=f"{name}: a value is not valid Unicode text")


class _Source:
    """One settings document: the name its origin gives it, and the file or the trunk blob that holds it (neither:
    the document does not exist)."""

    __slots__ = ("name", "path", "blob")

    def __init__(self, *, name: str, path: Optional[Path] = None, blob: Optional[bytes] = None) -> None:
        self.name = name
        self.path = path
        self.blob = blob

    def present(self) -> bool:
        if self.path is not None:
            return self.path.exists()
        return self.blob is not None

    def data(self) -> bytes:
        if self.path is not None:
            return _bytes_of(path=self.path, name=self.name)
        if self.blob is None:
            raise SettingsError(message=f"{self.name} does not exist")
        return self.blob

    def document(self) -> object:
        return _json_of(text=_text_of(data=self.data(), name=self.name), name=self.name)


def _object_of(*, source: _Source) -> Dict[str, Any]:
    """The JSON object `source` holds; a document that does not parse or is no object raises."""
    document = source.document()
    if not isinstance(document, dict):
        raise SettingsError(message=f"{source.name} must hold one JSON object")
    return document


class _Files:
    """The paths of one project: the project file (or the one given), its siblings, and the token file."""

    __slots__ = ("root", "project", "machine", "delivery", "gitlab", "token")

    def __init__(self, *, root: Path, project_file: Optional[Path]) -> None:
        self.root = root
        self.project = root / PROJECT_FILE if project_file is None else project_file
        directory = self.project.parent
        self.machine = directory / MACHINE_FILE_NAME
        self.delivery = directory / DELIVERY_FILE_NAME
        self.gitlab = directory / GITLAB_FILE_NAME
        self.token = root / TOKEN_FILE

    def name(self, *, path: Path) -> str:
        """`path` POSIX-style relative to the root, or as given when it lies outside the root."""
        try:
            return path.relative_to(self.root).as_posix()
        except ValueError:
            return str(path)

    def source(self, *, path: Path) -> _Source:
        return _Source(name=self.name(path=path), path=path)


# --- Validation (design D4) -----------------------------------------------------------------------------------------


def _is_string(*, value: object) -> bool:
    return isinstance(value, str)


def _is_integer(*, value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_boolean(*, value: object) -> bool:
    return isinstance(value, bool)


def _is_string_list(*, value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _is_string_or_integer(*, value: object) -> bool:
    return _is_string(value=value) or _is_integer(value=value)


KIND_CHECKS: Dict[str, Callable[..., bool]] = {
    KIND_STRING: _is_string,
    KIND_INTEGER: _is_integer,
    KIND_BOOLEAN: _is_boolean,
    KIND_STRING_LIST: _is_string_list,
    KIND_STRING_OR_INTEGER: _is_string_or_integer,
}


def _json_type(*, value: object) -> str:
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "null"


def _described(*, value: object) -> str:
    """The JSON type of `value`; for an array, also the type of its first member that is not a string."""
    if isinstance(value, list):
        foreign = [item for item in value if not isinstance(item, str)]
        if foreign:
            return f"an array holding a {_json_type(value=foreign[0])}"
    return _json_type(value=value)


class _Judging:
    """What a validation walk reports against: the source's name, whether it is the machine file, and whether a
    refused value may be quoted (never for config/gitlab.json, which holds the token)."""

    __slots__ = ("source", "machine", "quote")

    def __init__(self, *, source: str, machine: bool, quote: bool) -> None:
        self.source = source
        self.machine = machine
        self.quote = quote


def _value_problems(*, key: Key, value: object, judging: _Judging) -> List[str]:
    """D4 steps 5 and 6: the scope (in the machine file), the kind, then the allowed values."""
    source = judging.source
    if judging.machine and key.scope != SCOPE_MACHINE:
        return [f"{source}: {key.name}: is project-scoped; set it in {PROJECT_RELATIVE}"]
    if not KIND_CHECKS[key.kind](value=value):
        return [f"{source}: {key.name}: must be {key.kind}, not {_described(value=value)}"]
    if key.allowed is not None and value not in key.allowed:
        choices = ", ".join(repr(choice) for choice in key.allowed)
        held = f", not {value!r}" if judging.quote else ""
        return [f"{source}: {key.name}: must be one of {choices}{held}"]
    return []


def _member_problems(*, name: str, value: object, prefix: str, judging: _Judging) -> List[str]:
    """D4 steps 2 to 4 for one member: a schema key, the prefix of an object key, or an unknown key."""
    dotted = prefix + name
    key = None if KEY_SEPARATOR in name else SCHEMA_BY_NAME.get(dotted)
    if key is not None:
        return _value_problems(key=key, value=value, judging=judging)
    if KEY_SEPARATOR in name or dotted not in OBJECT_PATHS:
        return [f"{judging.source}: {dotted}: unknown key"]
    if not isinstance(value, dict):
        return [f"{judging.source}: {dotted}: must be an object"]
    found: List[str] = []
    _walk(members=value, prefix=dotted + KEY_SEPARATOR, judging=judging, problems=found)
    return found


def _walk(*, members: Dict[str, Any], prefix: str, judging: _Judging, problems: List[str]) -> None:
    for name, value in members.items():
        if name != COMMENT_MEMBER:
            problems.extend(_member_problems(name=name, value=value, prefix=prefix, judging=judging))


def _problems(*, document: object, source: str, machine: bool) -> List[str]:
    """One line per problem of a parsed new file (design D4); none for a valid one."""
    if not isinstance(document, dict):
        return [f"{source} must hold one JSON object"]
    problems: List[str] = []
    _walk(members=document, prefix="", judging=_Judging(source=source, machine=machine, quote=True), problems=problems)
    return problems


def _old_file_problems(*, document: object, namespace: str, source: str) -> List[str]:
    """The strict reading of an old file (design D8 step 1): every member a schema key of its namespace (and `token`
    in config/gitlab.json), every value of its key's kind and allowed values. A value of config/gitlab.json is never
    quoted."""
    if not isinstance(document, dict):
        return [f"{source} must hold one JSON object"]
    gitlab = namespace == NAMESPACE_GITLAB
    members = {name: value for name, value in document.items() if not (gitlab and name == TOKEN_MEMBER)}
    judging = _Judging(source=source, machine=False, quote=not gitlab)
    problems: List[str] = []
    _walk(members=members, prefix=namespace + KEY_SEPARATOR, judging=judging, problems=problems)
    return problems


def _raise_if_any(*, problems: List[str]) -> None:
    if problems:
        raise SettingsError(message="; ".join(problems), details=problems)


def _checked_document(*, source: _Source, machine: bool, problems: List[str]) -> Dict[str, Any]:
    """The document of a new file, its problems appended to `problems`; an absent file, or one with a problem, gives
    the empty object."""
    if not source.present():
        return {}
    try:
        document = source.document()
    except SettingsError as error:
        problems.extend(error.details)
        return {}
    found = _problems(document=document, source=source.name, machine=machine)
    problems.extend(found)
    return document if isinstance(document, dict) and not found else {}


def _strict_old_document(*, source: _Source, namespace: str, problems: List[str]) -> Dict[str, Any]:
    """The object of an old file read strictly, its problems appended to `problems`; an absent file, or one with a
    problem, gives the empty object."""
    if not source.present():
        return {}
    try:
        document = source.document()
    except SettingsError as error:
        problems.extend(error.details)
        return {}
    found = _old_file_problems(document=document, namespace=namespace, source=source.name)
    problems.extend(found)
    return document if isinstance(document, dict) and not found else {}


def _flattened(*, members: Dict[str, Any], prefix: str = "") -> Dict[str, object]:
    """The schema keys of a validated new file, by dotted name."""
    values: Dict[str, object] = {}
    for name, value in members.items():
        dotted = prefix + name
        if dotted in SCHEMA_BY_NAME:
            values[dotted] = value
        elif dotted in OBJECT_PATHS and isinstance(value, dict):
            values.update(_flattened(members=value, prefix=dotted + KEY_SEPARATOR))
    return values


# --- The old files (design D7) --------------------------------------------------------------------------------------


def _legacy_values(
    *, members: Dict[str, Any], prefix: str, skipped: FrozenSet[str]
) -> Tuple[Dict[str, object], List[str]]:
    """The schema keys of an old file as it holds them, and the dotted name of every other member (a `steward` that is
    no object included); `_comment` and the `skipped` members are passed over unlisted."""
    values: Dict[str, object] = {}
    ignored: List[str] = []
    for name, value in members.items():
        if name == COMMENT_MEMBER or name in skipped:
            continue
        dotted = prefix + name
        if KEY_SEPARATOR not in name and dotted in SCHEMA_BY_NAME:
            values[dotted] = value
        elif KEY_SEPARATOR not in name and dotted in OBJECT_PATHS and isinstance(value, dict):
            nested_values, nested_ignored = _legacy_values(
                members=value, prefix=dotted + KEY_SEPARATOR, skipped=frozenset()
            )
            values.update(nested_values)
            ignored.extend(nested_ignored)
        else:
            ignored.append(dotted)
    return values, ignored


def _add_legacy_layer(*, reading: _Reading, source: _Source, namespace: str) -> None:
    document = _object_of(source=source)
    skipped = GITLAB_LEGACY_SKIPPED if namespace == NAMESPACE_GITLAB else frozenset()
    values, ignored = _legacy_values(members=document, prefix=namespace + KEY_SEPARATOR, skipped=skipped)
    reading.layers.append(_Layer(origin=source.name, values=values))
    reading.ignored.extend(ignored)


def _project_reading(*, project: _Source, delivery: _Source, gitlab: _Source, namespaces: Tuple[str, ...]) -> _Reading:
    """The project layer: the project file when it exists (validated whole), else the old files of the namespaces
    asked for (each opened only for its own namespace)."""
    reading = _Reading()
    if project.present():
        document = _checked_document(source=project, machine=False, problems=reading.problems)
        reading.layers.append(_Layer(origin=project.name, values=_flattened(members=document)))
        return reading
    if NAMESPACE_DELIVERY in namespaces and delivery.present():
        _add_legacy_layer(reading=reading, source=delivery, namespace=NAMESPACE_DELIVERY)
    if NAMESPACE_GITLAB in namespaces and gitlab.present():
        _add_legacy_layer(reading=reading, source=gitlab, namespace=NAMESPACE_GITLAB)
    return reading


def _holds_token(*, text: str) -> bool:
    """A token: not empty once stripped, and not the `PASTE_` placeholder."""
    stripped = text.strip()
    return bool(stripped) and not stripped.startswith(PLACEHOLDER_PREFIX)


def _token_file_text(*, files: _Files) -> str:
    """The token file's text, stripped of its outer whitespace; the empty text when the file does not exist."""
    source = files.source(path=files.token)
    if not source.present():
        return ""
    return _text_of(data=source.data(), name=source.name).strip()


def _token_type_layers(*, files: _Files) -> List[_Layer]:
    """The token-type layer (design D7): config/gitlab.json's `token_type`, while that file exists and parses and the
    token file holds no token."""
    source = files.source(path=files.gitlab)
    if not source.present():
        return []
    try:
        document = source.document()
    except SettingsError:
        return []
    if not isinstance(document, dict) or TOKEN_TYPE_MEMBER not in document:
        return []
    if _holds_token(text=_token_file_text(files=files)):
        return []
    return [_Layer(origin=source.name, values={KEY_GITLAB_TOKEN_TYPE: document[TOKEN_TYPE_MEMBER]})]


# --- Git ------------------------------------------------------------------------------------------------------------

#: The variables with which a parent git process points its children at ITS repository (`git rev-parse
#: --local-env-vars`). Run from a git hook or under another git command, a git call here would otherwise read a
#: different clone than the one it was started in.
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


def isolated_git_env() -> Dict[str, str]:
    """This process's environment without any variable that would point git at another repository."""
    return {
        key: value
        for key, value in os.environ.items()
        if key not in GIT_LOCAL_ENV and not key.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_"))
    }


def _stderr_text(*, data: bytes) -> str:
    return " ".join(data.decode(encoding=TEXT_ENCODING, errors="replace").split())


def _refuse_unless_ignored(*, root: Path) -> None:
    """`git check-ignore -q config/gitlab.json` in `root`: exit 0 (ignored) passes; anything else raises."""
    try:
        completed = subprocess.run(  # nosec B603  # git with a fixed argv, no shell
            args=[*CHECK_IGNORE_QUIET, GITLAB_RELATIVE],
            cwd=str(root),
            env=isolated_git_env(),
            capture_output=True,
            stdin=subprocess.DEVNULL,
            check=False,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.SubprocessError) as error:
        reason = _reason(error=error)
        raise SettingsError(
            message=f"{CHECK_IGNORE_COMMAND} could not run ({reason}), so {GITLAB_RELATIVE} is not known to be "
            f"ignored and its token is not used: put the token in {TOKEN_RELATIVE}"
        ) from None
    if completed.returncode != 0:
        raise SettingsError(message=MESSAGE_GITLAB_JSON_NOT_IGNORED)


def _ref_part(*, key: str, value: object) -> str:
    """`value` as one part of a ref name (design D6 step 2); a value that could split a line of `cat-file`'s input,
    form a `ref:path` or name another revision raises, naming the key."""
    if not isinstance(value, str) or not value:
        raise SettingsError(message=f"{key}: must be a non-empty name to read the trunk, not {value!r}")
    unsafe = any(
        character.isspace() or not character.isprintable() or character in REF_FORBIDDEN_CHARACTERS
        for character in value
    )
    if unsafe or any(sequence in value for sequence in REF_FORBIDDEN_SEQUENCES):
        raise SettingsError(
            message=f"{key}: {value!r} cannot name a ref: it holds whitespace, a control character, one of "
            f"{' '.join(sorted(REF_FORBIDDEN_CHARACTERS))}, or one of {' '.join(REF_FORBIDDEN_SEQUENCES)}"
        )
    return value


def _cat_file_batch(*, root: Path, names: Sequence[str]) -> bytes:
    """The output of one `git cat-file --batch` in `root` that reads `names`, one per line of its standard input."""
    spec = "".join(f"{name}{LINE_END}" for name in names).encode(encoding=TEXT_ENCODING)
    try:
        completed = subprocess.run(  # nosec B603  # git with a fixed argv, the object names on stdin, no shell
            args=list(CAT_FILE_BATCH),
            cwd=str(root),
            input=spec,
            capture_output=True,
            check=False,
            env=isolated_git_env(),
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.SubprocessError) as error:
        reason = _reason(error=error)
        raise SettingsError(message=f"{BATCH_COMMAND} could not run in {root}: {reason}") from None
    if completed.returncode != 0:
        failure = _stderr_text(data=completed.stderr)
        raise SettingsError(message=f"{BATCH_COMMAND} exited {completed.returncode} in {root}: {failure}")
    return completed.stdout


class _GitObject:
    """One object `cat-file --batch` printed: its type and its contents."""

    __slots__ = ("kind", "data")

    def __init__(self, *, kind: str, data: bytes) -> None:
        self.kind = kind
        self.data = data


def _next_answer(*, output: bytes, position: int) -> Tuple[Optional[_GitObject], int]:
    """The answer at `position` (None for `<object> missing`) and the position after it. An answer is
    `<object> SP missing LF` or `<oid> SP <type> SP <size> LF <contents> LF` (git-scm.com git-cat-file, OUTPUT)."""
    end = output.find(BATCH_LINE_END, position)
    if end < 0:
        raise SettingsError(message=f"{BATCH_COMMAND}: its output ended before every answer")
    fields = output[position:end].split(sep=BATCH_FIELD_SEPARATOR)
    start = end + len(BATCH_LINE_END)
    if len(fields) == BATCH_HEADER_FIELDS - 1 and fields[1] == BATCH_MISSING:
        return None, start
    if len(fields) != BATCH_HEADER_FIELDS or not fields[2].isdigit():
        raise SettingsError(message=f"{BATCH_COMMAND}: an answer that is neither an object nor missing")
    size = int(fields[2])
    stop = start + size
    if len(output) < stop + len(BATCH_LINE_END) or output[stop : stop + len(BATCH_LINE_END)] != BATCH_LINE_END:
        raise SettingsError(message=f"{BATCH_COMMAND}: an object shorter than its size")
    kind = fields[1].decode(encoding=TEXT_ENCODING, errors="replace")
    return _GitObject(kind=kind, data=output[start:stop]), stop + len(BATCH_LINE_END)


def _batch_answers(*, output: bytes, count: int) -> List[Optional[_GitObject]]:
    answers: List[Optional[_GitObject]] = []
    position = 0
    for _ in range(count):
        answer, position = _next_answer(output=output, position=position)
        answers.append(answer)
    return answers


def _blob_source(*, name: str, answer: Optional[_GitObject]) -> _Source:
    """The trunk document `name`: absent when the trunk does not hold it; an object that is no file raises."""
    if answer is None:
        return _Source(name=name)
    if answer.kind != BLOB_TYPE:
        raise SettingsError(message=f"{name} is a {answer.kind}, not a file")
    return _Source(name=name, blob=answer.data)


def _trunk_sources(*, files: _Files) -> Tuple[_Source, _Source]:
    """The trunk's config/framework.json and config/delivery.json (design D6). The ref comes from `delivery.remote`
    and `delivery.trunk` as they resolve without the trunk; a missing ref raises and never falls back to the
    checkout's files."""
    local = _read(files=files, namespaces=(NAMESPACE_DELIVERY,), trunk=False)
    remote = _ref_part(key=KEY_DELIVERY_REMOTE, value=local.value(key=KEY_DELIVERY_REMOTE))
    branch = _ref_part(key=KEY_DELIVERY_TRUNK, value=local.value(key=KEY_DELIVERY_TRUNK))
    ref = f"{REMOTE_REFS_PREFIX}{remote}/{branch}"
    project_name = f"{ref}:{PROJECT_RELATIVE}"
    delivery_name = f"{ref}:{DELIVERY_RELATIVE}"
    output = _cat_file_batch(root=files.root, names=(ref, project_name, delivery_name))
    answers = _batch_answers(output=output, count=BATCH_ANSWER_COUNT)
    if answers[0] is None:
        raise SettingsError(message=f"{ref} does not exist: fetch {remote}")
    return _blob_source(name=project_name, answer=answers[1]), _blob_source(name=delivery_name, answer=answers[2])


# --- Reading --------------------------------------------------------------------------------------------------------


def _project_sources(*, files: _Files, trunk: bool) -> Tuple[_Source, _Source]:
    """The project file and config/delivery.json: the trunk's copies with `trunk`, else the checkout's."""
    if trunk:
        return _trunk_sources(files=files)
    return files.source(path=files.project), files.source(path=files.delivery)


def _read(*, files: _Files, namespaces: Tuple[str, ...], trunk: bool) -> Settings:
    project, delivery = _project_sources(files=files, trunk=trunk)
    reading = _project_reading(
        project=project, delivery=delivery, gitlab=files.source(path=files.gitlab), namespaces=namespaces
    )
    machine = _checked_document(source=files.source(path=files.machine), machine=True, problems=reading.problems)
    _raise_if_any(problems=reading.problems)
    layers = list(reading.layers)
    if NAMESPACE_GITLAB in namespaces:
        layers.extend(_token_type_layers(files=files))
    layers.append(_Layer(origin=files.name(path=files.machine), values=_flattened(members=machine)))
    return _settled(namespaces=namespaces, layers=layers, ignored=reading.ignored)


def _wanted(*, namespaces: Sequence[str]) -> Tuple[str, ...]:
    wanted = tuple(namespaces)
    unknown = [namespace for namespace in wanted if namespace not in NAMESPACES]
    if unknown or not wanted:
        raise SettingsError(message=f"unknown namespaces {unknown!r}: the namespaces are {', '.join(NAMESPACES)}")
    return wanted


def read_settings(
    *,
    root: Path,
    namespaces: Sequence[str] = NAMESPACES,
    trunk: bool = False,
    project_file: Optional[Path] = None,
) -> Settings:
    """The resolution of every key of `namespaces` for the project at `root` (design D3).

    `project_file` replaces `root/config/framework.json`; the machine file and the old files are its siblings. With
    `trunk`, the project layer is the trunk's copy (design D6). Any problem of either new file, a broken old file of a
    namespace read, or a failed trunk read raises one `SettingsError` listing every problem."""
    return _read(
        files=_Files(root=root, project_file=project_file), namespaces=_wanted(namespaces=namespaces), trunk=trunk
    )


# --- The GitLab token -----------------------------------------------------------------------------------------------


def _held_token_of(*, document: Dict[str, Any]) -> Optional[str]:
    """The token an old config/gitlab.json object holds, as held; None when it holds none."""
    held = document.get(TOKEN_MEMBER)
    if not held:
        return None
    text = str(held)
    return text if _holds_token(text=text) else None


def gitlab_token(*, root: Path) -> Tuple[str, Path]:
    """The GitLab token and the file it came from (design D7): the token file when it holds a token, else the token
    of config/gitlab.json while git ignores that file. No message holds the token."""
    files = _Files(root=root, project_file=None)
    held = _token_file_text(files=files)
    if _holds_token(text=held):
        return held, files.token
    legacy = files.source(path=files.gitlab)
    found = _held_token_of(document=_object_of(source=legacy)) if legacy.present() else None
    if found is not None:
        _refuse_unless_ignored(root=root)
        return found, files.gitlab
    raise TokenMissingError(message=MESSAGE_GITLAB_PAT_MISSING)


def _token_or_none(*, root: Path) -> Optional[Tuple[str, Path]]:
    """`gitlab_token`, with "no token" read as None; every other refusal raises."""
    try:
        return gitlab_token(root=root)
    except TokenMissingError:
        return None


# --- Writing --------------------------------------------------------------------------------------------------------


def _remove_quietly(*, path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass


def _write_all(*, descriptor: int, data: bytes) -> None:
    """Every byte of `data` to `descriptor`: `os.write` may write fewer bytes than it is given."""
    rest = data
    while rest:
        written = os.write(descriptor, rest)
        rest = rest[written:]


def _fill(*, descriptor: int, data: bytes) -> None:
    """Write `data` to `descriptor`, flush it to the disk, and close it."""
    try:
        _write_all(descriptor=descriptor, data=data)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _replace(*, temporary: str, path: Path) -> None:
    """`os.replace` of `temporary` onto `path`, retried after a short pause on `PermissionError`: on Windows the
    replace is refused while another process holds the target open (CPython issue 90161), which passes. The last
    attempt's error propagates."""
    for attempt in range(1, REPLACE_ATTEMPTS):
        try:
            os.replace(src=temporary, dst=str(path))
            return
        except PermissionError:
            time.sleep(REPLACE_PAUSE_SECONDS * attempt)
    os.replace(src=temporary, dst=str(path))


def write_atomically(*, path: Path, data: bytes, name: str) -> None:
    """`data` into `path` through a `tempfile.mkstemp` file beside it (owner-only where the OS honours a mode), fsync,
    close and `os.replace` (`_replace`); a failure removes the temporary file and raises, naming `name`."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(prefix=TEMPORARY_PREFIX, suffix=TEMPORARY_SUFFIX, dir=str(path.parent))
    except OSError as error:
        reason = _reason(error=error)
        raise SettingsError(message=f"{name}: cannot be written: {reason}") from None
    try:
        _fill(descriptor=descriptor, data=data)
        _replace(temporary=temporary, path=path)
    except OSError as error:
        _remove_quietly(path=Path(temporary))
        reason = _reason(error=error)
        raise SettingsError(message=f"{name}: cannot be written: {reason}") from None
    except BaseException:
        _remove_quietly(path=Path(temporary))
        raise


def _document_bytes(*, document: Dict[str, Any], name: str) -> bytes:
    return _utf8(text=json.dumps(obj=document, indent=JSON_INDENT, ensure_ascii=False) + LINE_END, name=name)


def _writable_document(*, source: _Source) -> Dict[str, Any]:
    """The object a write starts from: the empty object for an absent file; a file that does not parse is refused."""
    return _object_of(source=source) if source.present() else {}


def _with_value(*, document: Dict[str, Any], key: str, value: object, source: str) -> Dict[str, Any]:
    """A copy of `document` with `key`'s path set to `value`, every enclosing object created where missing and every
    other member kept where it is."""
    updated = copy.deepcopy(x=document)
    *parents, leaf = key.split(sep=KEY_SEPARATOR)
    level = updated
    dotted = ""
    for part in parents:
        dotted = f"{dotted}{KEY_SEPARATOR}{part}" if dotted else part
        child = level.setdefault(part, {})
        if not isinstance(child, dict):
            raise SettingsError(message=f"{source}: {dotted}: must be an object")
        level = child
    level[leaf] = value
    return updated


def _sets(*, document: Dict[str, Any], key: str) -> bool:
    """Whether `document` holds a member at `key`'s path."""
    level: Any = document
    for part in key.split(sep=KEY_SEPARATOR):
        if not isinstance(level, dict) or part not in level:
            return False
        level = level[part]
    return True


# --- set (design D5) ------------------------------------------------------------------------------------------------


def _parse_string(*, key: Key, text: str) -> object:
    return text


def _parse_integer(*, key: Key, text: str) -> object:
    if INTEGER_TEXT.fullmatch(string=text) is not None:
        try:
            return int(text)
        except ValueError:  # more digits than the interpreter converts
            pass
    raise SettingsError(message=f"{key.name}: {text!r} is not an integer")


def _parse_boolean(*, key: Key, text: str) -> object:
    if text not in BOOLEAN_TEXTS:
        raise SettingsError(message=f"{key.name}: {text!r} is neither true nor false")
    return BOOLEAN_TEXTS[text]


def _parse_string_list(*, key: Key, text: str) -> object:
    try:
        parsed: object = json.loads(s=text)
    except (ValueError, RecursionError):  # JSONDecodeError, or a value json.loads cannot convert
        parsed = None
    if not _is_string_list(value=parsed):
        raise SettingsError(message=f'{key.name}: {text!r} is not a JSON array of strings, such as ["refs"]')
    return parsed


def _parse_string_or_integer(*, key: Key, text: str) -> object:
    return int(text) if DIGITS_TEXT.fullmatch(string=text) is not None else text


TEXT_PARSERS: Dict[str, Callable[..., object]] = {
    KIND_STRING: _parse_string,
    KIND_INTEGER: _parse_integer,
    KIND_BOOLEAN: _parse_boolean,
    KIND_STRING_LIST: _parse_string_list,
    KIND_STRING_OR_INTEGER: _parse_string_or_integer,
}


def _parsed_text(*, key: Key, text: str) -> object:
    """`text` parsed by the key's kind; a text the kind cannot parse is refused."""
    return TEXT_PARSERS[key.kind](key=key, text=text)


def _refuse_beside_old_files(*, files: _Files) -> None:
    """While the project file is absent and an old file exists, a project key is refused: the project file would
    switch every key off the old files at once."""
    if not files.project.exists() and (files.delivery.exists() or files.gitlab.exists()):
        raise SettingsError(message=MESSAGE_MIGRATE_FIRST)


def refuse_beside_old_files(*, root: Path) -> None:
    """The check `set_value` makes before it writes a project key, for a caller that writes one later: a
    `SettingsError` whose message is `MESSAGE_MIGRATE_FIRST` while the project file below `root` is absent and an old
    file exists beside it, and nothing otherwise (issue #169 design D1 step 4). It reads no file and starts no
    process."""
    _refuse_beside_old_files(files=_Files(root=root, project_file=None))


def set_value(*, root: Path, key: str, text: str) -> Path:
    """Set `key` to `text`, parsed by its kind, in the project file (project scope) or the machine file (machine
    scope), and return the file written. Both new files must be valid afterwards, or nothing is written. No git."""
    entry = _schema_key(name=key)
    value = _parsed_text(key=entry, text=text)
    files = _Files(root=root, project_file=None)
    machine = entry.scope == SCOPE_MACHINE
    if not machine:
        _refuse_beside_old_files(files=files)
    target_path, other_path = (files.machine, files.project) if machine else (files.project, files.machine)
    target = files.source(path=target_path)
    document = _with_value(document=_writable_document(source=target), key=entry.name, value=value, source=target.name)
    problems = _problems(document=document, source=target.name, machine=machine)
    _checked_document(source=files.source(path=other_path), machine=not machine, problems=problems)
    _raise_if_any(problems=problems)
    write_atomically(path=target_path, data=_document_bytes(document=document, name=target.name), name=target.name)
    return target_path


# --- check (design D5) ----------------------------------------------------------------------------------------------


def check_files(*, root: Path, trunk: bool = False) -> List[str]:
    """Judge the files in effect and return their names: both new files (with `trunk`, the trunk's project file and
    the machine file), or in legacy mode the old files read strictly and the machine file. Any problem raises one
    `SettingsError` listing every problem."""
    files = _Files(root=root, project_file=None)
    project, delivery = _project_sources(files=files, trunk=trunk)
    judged: List[str] = []
    problems: List[str] = []
    if project.present():
        judged.append(project.name)
        _checked_document(source=project, machine=False, problems=problems)
    else:
        for namespace, source in ((NAMESPACE_DELIVERY, delivery), (NAMESPACE_GITLAB, files.source(path=files.gitlab))):
            if source.present():
                judged.append(source.name)
                _strict_old_document(source=source, namespace=namespace, problems=problems)
    machine = files.source(path=files.machine)
    if machine.present():
        judged.append(machine.name)
        _checked_document(source=machine, machine=True, problems=problems)
    _raise_if_any(problems=problems)
    return judged


# --- migrate (design D8) --------------------------------------------------------------------------------------------


def _tagged(*, settings: Settings) -> Dict[str, Tuple[str, object]]:
    """Every value with its type's name, so that `true` never equals `1`."""
    tagged: Dict[str, Tuple[str, object]] = {}
    for key in SCHEMA:
        value = settings.value(key=key.name)
        tagged[key.name] = (type(value).__name__, value)
    return tagged


def _new_project_document(*, delivery: Dict[str, Any], gitlab: Dict[str, Any]) -> Dict[str, Any]:
    """config/delivery.json's object as `delivery` and config/gitlab.json's project members as `gitlab`, each without
    `_comment`; a namespace with nothing in it is left out."""
    document: Dict[str, Any] = {}
    delivery_members = {name: value for name, value in delivery.items() if name != COMMENT_MEMBER}
    if delivery_members:
        document[NAMESPACE_DELIVERY] = delivery_members
    gitlab_members = {name: gitlab[name] for name in GITLAB_PROJECT_MEMBERS if name in gitlab}
    if gitlab_members:
        document[NAMESPACE_GITLAB] = gitlab_members
    return document


class _MigrationPlan:
    """The targets of one migration (design D8 step 3), held in memory until the invariant holds."""

    __slots__ = ("files", "write_project", "project", "machine_before", "machine", "moved", "token_text")

    def __init__(self, *, files: _Files, delivery: Dict[str, Any], gitlab: Dict[str, Any]) -> None:
        self.files = files
        self.write_project = not files.project.exists()
        if self.write_project:
            self.project = _new_project_document(delivery=delivery, gitlab=gitlab)
        else:
            self.project = _object_of(source=files.source(path=files.project))
        self.machine_before = _writable_document(source=files.source(path=files.machine))
        self.machine = self.machine_before
        if TOKEN_TYPE_MEMBER in gitlab and not _sets(document=self.machine_before, key=KEY_GITLAB_TOKEN_TYPE):
            self.machine = _with_value(
                document=self.machine_before,
                key=KEY_GITLAB_TOKEN_TYPE,
                value=gitlab[TOKEN_TYPE_MEMBER],
                source=files.name(path=files.machine),
            )
        kept = _token_file_text(files=files)
        self.moved = None if _holds_token(text=kept) else _held_token_of(document=gitlab)
        self.token_text = kept if self.moved is None else (self.moved + LINE_END).strip()

    def resolved(self) -> Settings:
        """Every key as the targets resolve it, the old files gone."""
        layers = [
            _Layer(origin=self.files.name(path=self.files.project), values=_flattened(members=self.project)),
            _Layer(origin=self.files.name(path=self.files.machine), values=_flattened(members=self.machine)),
        ]
        return _settled(namespaces=NAMESPACES, layers=layers, ignored=())

    def resolved_token(self) -> Optional[str]:
        """The token the token file would answer, the old files gone; None when it would hold none."""
        return self.token_text if _holds_token(text=self.token_text) else None

    def refuse_changes(self, *, before: Dict[str, Tuple[str, object]], token_before: Optional[str]) -> None:
        """Design D8 step 4: the targets are valid, and every key and the token resolve as before."""
        problems = _problems(document=self.project, source=self.files.name(path=self.files.project), machine=False)
        problems.extend(_problems(document=self.machine, source=self.files.name(path=self.files.machine), machine=True))
        _raise_if_any(problems=problems)
        after = _tagged(settings=self.resolved())
        for key in SCHEMA:
            if after[key.name] != before[key.name]:
                raise SettingsError(
                    message=f"migrate would change {key.name} from {before[key.name][1]!r} to "
                    f"{after[key.name][1]!r}; nothing was written: correct the old files and run migrate again"
                )
        if self.resolved_token() != token_before:
            raise SettingsError(message=MESSAGE_GITLAB_CREDENTIAL_CHANGES)

    def write(self) -> List[str]:
        """Design D8 step 5: each target that differs from the disk, the machine file before the token file."""
        lines: List[str] = []
        if self.write_project:
            lines.append(self._write_document(path=self.files.project, document=self.project))
        if self.machine != self.machine_before:
            lines.append(self._write_document(path=self.files.machine, document=self.machine))
        if self.moved is not None:
            name = self.files.name(path=self.files.token)
            write_atomically(path=self.files.token, data=_utf8(text=self.moved + LINE_END, name=name), name=name)
            lines.append(f"{LINE_WROTE} {name}")
        return lines

    def _write_document(self, *, path: Path, document: Dict[str, Any]) -> str:
        name = self.files.name(path=path)
        write_atomically(path=path, data=_document_bytes(document=document, name=name), name=name)
        return f"{LINE_WROTE} {name}"


def _strict_old_documents(*, files: _Files) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Design D8 step 1: both old files read strictly; any problem of either raises, listing every one."""
    problems: List[str] = []
    delivery = _strict_old_document(
        source=files.source(path=files.delivery), namespace=NAMESPACE_DELIVERY, problems=problems
    )
    gitlab = _strict_old_document(source=files.source(path=files.gitlab), namespace=NAMESPACE_GITLAB, problems=problems)
    _raise_if_any(problems=problems)
    return delivery, gitlab


def _verify_read_back(
    *, root: Path, plan: _MigrationPlan, before: Dict[str, Tuple[str, object]], token_before: Optional[str]
) -> None:
    """Design D8 step 6: the files written read back every value and the token as before, and a moved token from the
    token file; otherwise the old files stay."""
    try:
        after = _tagged(settings=read_settings(root=root))
        found = _token_or_none(root=root)
    except SettingsError as error:
        raise SettingsError(
            message=f"{MESSAGE_KEPT}: {error}", details=[f"{MESSAGE_KEPT}: {detail}" for detail in error.details]
        ) from None
    if after != before:
        raise SettingsError(message=f"{MESSAGE_KEPT}: the files written read back other values")
    if (None if found is None else found[0]) != token_before:
        raise SettingsError(message=f"{MESSAGE_KEPT}: the GitLab token reads back differently")
    if plan.moved is not None and (found is None or found[1] != plan.files.token):
        raise SettingsError(message=f"{MESSAGE_KEPT}: the GitLab token does not read back from {TOKEN_RELATIVE}")


def _delete_old_files(*, files: _Files) -> List[str]:
    lines: List[str] = []
    for path in (files.delivery, files.gitlab):
        if not path.exists():
            continue
        name = files.name(path=path)
        try:
            path.unlink()
        except OSError as error:
            reason = _reason(error=error)
            raise SettingsError(message=f"{name}: cannot be deleted: {reason}") from None
        lines.append(f"{LINE_DELETED} {name}")
    return lines


def migrate(*, root: Path) -> List[str]:
    """Write the new files and the token file from the old files, then delete the old files (design D8); one line
    per file written or deleted, by path, and none when there is no old file. The token is never printed or logged."""
    files = _Files(root=root, project_file=None)
    if not (files.delivery.exists() or files.gitlab.exists()):
        return []
    delivery, gitlab = _strict_old_documents(files=files)
    before = _tagged(settings=read_settings(root=root))
    found = _token_or_none(root=root)
    token_before = None if found is None else found[0]
    plan = _MigrationPlan(files=files, delivery=delivery, gitlab=gitlab)
    plan.refuse_changes(before=before, token_before=token_before)
    lines = plan.write()
    _verify_read_back(root=root, plan=plan, before=before, token_before=token_before)
    return lines + _delete_old_files(files=files)


# --- The framework root (issue #182, design D1 and D3) --------------------------------------------------------------


class FrameworkRoots:
    """Where one run reads (issue #182, design D3): ``framework``, the directory the framework's files live in;
    ``target``, the directory the target clone's own state is read in; ``record``, the root record that named the
    framework root, None when the directory is not configured. Read-only; equal to another with the same three."""

    __slots__ = ("_framework", "_target", "_record")

    def __init__(self, *, framework: Path, target: Path, record: Optional[Path]) -> None:
        self._framework = framework
        self._target = target
        self._record = record

    @property
    def framework(self) -> Path:
        return self._framework

    @property
    def target(self) -> Path:
        return self._target

    @property
    def record(self) -> Optional[Path]:
        return self._record

    def _fields(self) -> Tuple[Path, Path, Optional[Path]]:
        return self._framework, self._target, self._record

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FrameworkRoots):
            return NotImplemented
        return self._fields() == other._fields()

    def __hash__(self) -> int:
        return hash(self._fields())

    def __repr__(self) -> str:
        return f"FrameworkRoots(framework={self._framework!r}, target={self._target!r}, record={self._record!r})"


def _pointer_text(*, path: Path) -> str:
    """The text of a `.git` or `commondir` file, stripped, decoded as `hooklib.read_text` decodes it."""
    return path.read_text(encoding=TEXT_ENCODING, errors=POINTER_DECODE_ERRORS).strip()


def _git_directory(*, start: Path) -> Optional[Path]:
    """The git directory of `start`, found as `hooklib._git_dir_noexec` finds it (design D1): `start/.git` when that
    is a directory, else the path after `gitdir:` in the file `start/.git`, resolved against `start` when relative.
    None when `start` holds no `.git`, or a `.git` file without that line."""
    dot = start / GIT_DIR_NAME
    if dot.is_dir():
        return dot
    if not dot.is_file():
        return None
    text = _pointer_text(path=dot)
    if not text.startswith(GITDIR_PREFIX):
        return None
    named = Path(text[len(GITDIR_PREFIX) :].strip())
    return named if named.is_absolute() else start / named


def _common_directory(*, start: Path) -> Optional[Path]:
    """The git common directory of `start`, found as `hooklib._git_common_dir_noexec` finds it (design D1): the path
    in its git directory's `commondir` file, resolved against the git directory when relative, else the git directory
    itself. None when `start` is not the top of a checkout or that directory does not exist."""
    git_directory = _git_directory(start=start)
    if git_directory is None:
        return None
    common = git_directory
    pointer = git_directory / COMMONDIR_FILE_NAME
    if pointer.is_file():
        named = _pointer_text(path=pointer)
        if named:
            common = Path(named) if Path(named).is_absolute() else git_directory / named
    return common if common.is_dir() else None


def _record_of(*, start: Path) -> Optional[Path]:
    """The root record of `start`'s clone; None when `start` is not configured (design D1)."""
    common = _common_directory(start=start)
    if common is None:
        return None
    record = common / ROOT_RECORD_FILE_NAME
    return record if record.exists() else None


def _record_bytes(*, record: Path) -> bytes:
    """The record's bytes; a record that is no file, a directory, holds none (design D1: it is not usable)."""
    return record.read_bytes() if record.is_file() else b""


def _record_value(*, record: Path, data: bytes) -> str:
    """The value `data`, the record's bytes, holds by design D1's grammar: every CR and LF removed, the rest printable
    ASCII with no backslash that splits at the double quote into `{`, `root`, `:`, the value and `}`, the first, third
    and fifth compared after stripping spaces only. Any other text raises, naming the record."""
    text = data
    for line_break in RECORD_LINE_BREAKS:
        text = text.replace(line_break, b"")
    if all(RECORD_FIRST_PRINTABLE <= byte <= RECORD_LAST_PRINTABLE for byte in text):
        decoded = text.decode(encoding=RECORD_ENCODING)
        parts = decoded.split(sep=RECORD_QUOTE)
        if RECORD_BACKSLASH not in decoded and len(parts) == RECORD_PART_COUNT:
            opening, member, colon, value, closing = parts
            frame = (opening.strip(RECORD_PADDING), member, colon.strip(RECORD_PADDING), closing.strip(RECORD_PADDING))
            if frame == RECORD_FRAME:
                return value
    raise FrameworkRootError(message=f"{record}: {MESSAGE_RECORD_FORM}")


def _is_usable_root(*, value: str) -> bool:
    """Design D1's usable root: an absolute path in `Path.as_posix()`'s form on this platform (on Windows a drive
    letter, `:` and `/`), no `/`-separated part of which ends in a space or a period, judged before the path is
    touched; then an existing directory."""
    if not Path(value).is_absolute():
        return False
    if os.name == WINDOWS_OS_NAME and value[1 : 1 + len(WINDOWS_DRIVE_FORM)] != WINDOWS_DRIVE_FORM:
        return False
    if any(ending in value + PART_SEPARATOR for ending in PART_ENDINGS):
        return False
    try:
        return Path(value).is_dir()
    except OSError:
        return False


def framework_roots(*, start: Path, default: Path) -> FrameworkRoots:
    """Where a script started in `start` reads (issue #182, design D3); `default` is the root it reads today. Not
    configured (no root record, or `start` not the top of a checkout): `default` for both and no record, so every path
    and its text are today's. A usable root: that root, `start` as the target, and the record. Any other record raises
    a `FrameworkRootError` naming the record and, where its grammar matched, the path it holds; a `.git`, `commondir`
    or record file that cannot be read raises one naming that file and the reason. Reads files only; starts no
    process."""
    try:
        record = _record_of(start=start)
        if record is None:
            return FrameworkRoots(framework=default, target=default, record=None)
        data = _record_bytes(record=record)
    except OSError as error:
        reason = _reason(error=error)
        unread = start / GIT_DIR_NAME if error.filename is None else error.filename
        raise FrameworkRootError(message=f"{unread}: cannot be read: {reason}") from None
    value = _record_value(record=record, data=data)
    if not _is_usable_root(value=value):
        raise FrameworkRootError(message=f"{record}: the framework root {value} {MESSAGE_ROOT_NOT_USABLE}")
    return FrameworkRoots(framework=Path(value), target=start, record=record)


# --- The root record's writer (issue #174, design D3) ---------------------------------------------------------------


def _root_record_data(*, root: Path) -> bytes:
    """Design D3's record for `root`: `json.dumps(obj={"root": root.as_posix()})` and a line feed. `json.dumps`
    escapes every character outside printable ASCII, so the text is always ASCII."""
    return (json.dumps(obj={ROOT_MEMBER: root.as_posix()}) + LINE_END).encode(encoding=RECORD_ENCODING)


def refuse_root(*, root: Path) -> None:
    """Judge `root` as the root record would hold it (issue #174, design D3): design D3's text for `root`, read by the
    reader's own `_record_value` and `_is_usable_root`, must read back as `root` and name a usable root. Otherwise a
    `FrameworkRootError` naming `root` is raised. Touches no file but the `is_dir` of the root."""
    named = root.as_posix()
    try:
        value: Optional[str] = _record_value(record=root, data=_root_record_data(root=root))
    except FrameworkRootError:
        value = None
    if value is None or Path(value) != root:
        raise FrameworkRootError(message=f"the framework root {named!r} {MESSAGE_ROOT_NOT_HELD}")
    if not _is_usable_root(value=value):
        raise FrameworkRootError(message=f"the framework root {named!r} {MESSAGE_ROOT_NOT_USABLE}")


def _record_target(*, start: Path) -> Path:
    """The root record a write from `start` replaces: `framework-root.json` in the git common directory that
    `_common_directory` finds for `start`. A `start` that is not the top of a checkout, or a `.git` or `commondir` file
    that cannot be read, raises a `FrameworkRootError` naming it."""
    try:
        common = _common_directory(start=start)
    except OSError as error:
        reason = _reason(error=error)
        unread = start / GIT_DIR_NAME if error.filename is None else error.filename
        raise FrameworkRootError(message=f"{unread}: cannot be read: {reason}") from None
    if common is None:
        raise FrameworkRootError(message=f"{start}: {MESSAGE_NOT_A_CHECKOUT}")
    return common / ROOT_RECORD_FILE_NAME


def write_root_record(*, start: Path, root: Path) -> Path:
    """Bind the clone of `start`, the top of a checkout, to the framework root `root` (issue #174, design D3), and
    return the record's path. `refuse_root` judges `root` first; then design D3's text, `json.dumps(obj={"root":
    root.as_posix()})` and a line feed, replaces the root record in the clone's git common directory through
    `write_atomically`, so the main checkout and every linked worktree read it alike. A refused root and a `start`
    that is not the top of a checkout raise a `FrameworkRootError`, a failed write `write_atomically`'s
    `SettingsError`; on any of them nothing is written."""
    refuse_root(root=root)
    record = _record_target(start=start)
    write_atomically(path=record, data=_root_record_data(root=root), name=str(record))
    return record


# --- The command line -----------------------------------------------------------------------------------------------


def _emit(*, text: str) -> None:
    sys.stdout.write(text + LINE_END)


def _json_text(*, value: object) -> str:
    return json.dumps(obj=value)


def _command_schema(*, arguments: argparse.Namespace, root: Path) -> int:
    if arguments.json:
        _emit(text=json.dumps(obj=schema_document(), indent=JSON_INDENT))
        return EXIT_OK
    for key in SCHEMA:
        _emit(text=f"{key.name} ({key.scope}, {key.kind}, default {_json_text(value=key.default)}): {key.meaning}")
    return EXIT_OK


def _command_get(*, arguments: argparse.Namespace, root: Path) -> int:
    entry = _schema_key(name=arguments.key)
    settings = read_settings(root=root, namespaces=(_namespace_of(name=entry.name),), trunk=arguments.trunk)
    _emit(text=f"{_json_text(value=settings.value(key=entry.name))} ({settings.origin(key=entry.name)})")
    return EXIT_OK


def _command_list(*, arguments: argparse.Namespace, root: Path) -> int:
    settings = read_settings(root=root, trunk=arguments.trunk)
    if arguments.json:
        listing = {
            key.name: {FIELD_VALUE: settings.value(key=key.name), FIELD_ORIGIN: settings.origin(key=key.name)}
            for key in SCHEMA
        }
        _emit(text=json.dumps(obj=listing, indent=JSON_INDENT))
        return EXIT_OK
    for key in SCHEMA:
        _emit(text=f"{key.name} = {_json_text(value=settings.value(key=key.name))} ({settings.origin(key=key.name)})")
    return EXIT_OK


def _command_check(*, arguments: argparse.Namespace, root: Path) -> int:
    judged = check_files(root=root, trunk=arguments.trunk)
    _emit(text=f"valid: {', '.join(judged) if judged else NO_FILE_JUDGED}")
    return EXIT_OK


def _command_set(*, arguments: argparse.Namespace, root: Path) -> int:
    written = set_value(root=root, key=arguments.key, text=arguments.value)
    entry = _schema_key(name=arguments.key)
    value = _parsed_text(key=entry, text=arguments.value)
    name = _Files(root=root, project_file=None).name(path=written)
    _emit(text=f"{entry.name} = {_json_text(value=value)} ({name})")
    return EXIT_OK


def _command_migrate(*, arguments: argparse.Namespace, root: Path) -> int:
    for line in migrate(root=root) or [LINE_NOTHING_TO_MIGRATE]:
        _emit(text=line)
    return EXIT_OK


def _add_command(
    *, commands: Any, name: str, help_text: str, handler: Callable[..., int], json_option: bool, trunk_option: bool
) -> argparse.ArgumentParser:
    parser: argparse.ArgumentParser = commands.add_parser(name=name, help=help_text, description=help_text)
    if json_option:
        parser.add_argument(OPTION_JSON, action="store_true", help="print JSON")
    if trunk_option:
        parser.add_argument(
            OPTION_TRUNK, action="store_true", help="read the project layer from the fetched trunk (no fetch)"
        )
    parser.set_defaults(handler=handler)
    return parser


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROGRAM, description="The framework's settings: the schema, the values, their origins, set and migrate."
    )
    commands = parser.add_subparsers(dest=ARGUMENT_COMMAND, required=True, metavar="COMMAND")
    _add_command(
        commands=commands,
        name=CMD_SCHEMA,
        help_text="print every key: type, default, allowed values, meaning and scope",
        handler=_command_schema,
        json_option=True,
        trunk_option=False,
    )
    get = _add_command(
        commands=commands,
        name=CMD_GET,
        help_text="print a key's value as JSON and its origin",
        handler=_command_get,
        json_option=False,
        trunk_option=True,
    )
    get.add_argument(ARGUMENT_KEY, help="the dotted key, for example delivery.merge")
    _add_command(
        commands=commands,
        name=CMD_LIST,
        help_text="print every key's value and origin",
        handler=_command_list,
        json_option=True,
        trunk_option=True,
    )
    _add_command(
        commands=commands,
        name=CMD_CHECK,
        help_text="validate the files in effect and list every problem",
        handler=_command_check,
        json_option=False,
        trunk_option=True,
    )
    setter = _add_command(
        commands=commands,
        name=CMD_SET,
        help_text="write a key into its file (project or machine scope), atomically; no git",
        handler=_command_set,
        json_option=False,
        trunk_option=False,
    )
    setter.add_argument(ARGUMENT_KEY, help="the dotted key, for example delivery.merge")
    setter.add_argument(ARGUMENT_VALUE, help="the value, parsed by the key's type")
    _add_command(
        commands=commands,
        name=CMD_MIGRATE,
        help_text="move config/delivery.json and config/gitlab.json to the new files and the token file",
        handler=_command_migrate,
        json_option=False,
        trunk_option=False,
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run one subcommand on the framework root of the working directory, which `framework_roots` resolves once after
    the arguments parse: the root a usable root record names, else the working directory, the project root. 0 done,
    1 a settings error or a root record that names no usable root (each problem logged on its own line, no traceback),
    2 a usage error (argparse's own exit)."""
    arguments = _parser().parse_args(args=None if argv is None else list(argv))
    working = Path.cwd()
    try:
        roots = framework_roots(start=working, default=working)
        return int(arguments.handler(arguments=arguments, root=roots.framework))
    except SettingsError as error:
        for detail in error.details:
            logger.error("%s", detail)
        return EXIT_SETTINGS_ERROR


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
