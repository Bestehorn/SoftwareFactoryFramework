"""Tests for scripts/framework_update_check.py, the daily framework update check (issue #90, design D2 to D6; AC-1.3 to
AC-1.5, AC-2.1 to AC-2.5, AC-3.1 to AC-3.5, AC-4.1 to AC-4.5, AC-7.2 and AC-7.3), the public helpers issue #93's
update steps reuse (its design D3, UB-3), and the hold issue #171 reads from the installer lock (its design D2 and D3;
AC-1.1 to AC-1.3, AC-5.1, UB-4).

Loading: every row loads ``src/payload/scripts/framework_update_check.py`` by path, afresh under a name of its own and
without a ``sys.modules`` entry (``load_check``), as ``test_framework_settings.load_accessor`` loads the accessor. It
does so inside the test function, after asserting that the file is one, and reads each name the change adds only after
an ``assert hasattr`` that names it, so a missing script fails each row on that assertion and never at collection. A
row that passes a keyword a change adds (#171's ``holds``) first asserts it in ``decide``'s signature, so it fails on
that assertion and never on a ``TypeError``. The check imports ``framework_settings`` and ``suite_semaphore`` from its
own directory; a row reaches them through the check's attributes of those names. The AC-3.3 agreement row loads
``src/hooks/hooklib.py`` by path, registered in ``sys.modules`` under a name of its own until the test ends
(``dataclasses`` reads a class's module from there).

Seams: ``recording_processes`` replaces ``subprocess.run`` and ``subprocess.Popen`` for one block and records every
call. It answers a scripted ``ls-remote`` or ``get-url`` itself: it writes the scripted bytes into the file object the
call names for a stream and returns no output for it, or returns them where the call captures the stream. It delegates
every other call to the real one, so ``git rev-parse --git-common-dir`` and an unscripted ``remote get-url`` run real
git. An unscripted ``ls-remote`` fails the row, so no row reaches the network, and so does any ``fetch``, ``pull``,
``push`` or ``update-ref`` (AC-3.2). ``recording_opens`` records every path opened, ``replacing`` every ``os.replace``,
and ``refusing_connections`` records and refuses every socket connection (#171 AC-1.3).
``now``, ``host_name`` and ``today`` are passed in. The rows that judge an error run ``main(argv=...)`` in-process,
which logs the error and returns 1 (design D2), with the real clock and a stamp far in the past.

Fixtures: every repository is real git under ``tmp_path`` (``git init -b main`` with the identity options of
``test_framework_settings_e2e.py``), git asserted on PATH. Every child is ``sys.executable``, bounded by
``CHILD_TIMEOUT_SECONDS``, its environment without any ``GIT_`` variable. Every credential is a fake.

The expected values are this module's literals. Hypothesis (a dev dependency) drives the AC-2.1 and AC-3.3 rows and
#171's AC-1.1 and AC-5.1 rows only; this module is not shipped (design § Testing Strategy).

Issue #182 adds the framework-root rows (its AC-2.1, AC-2.3, AC-3.1 and AC-4.2; its design D1, D3, D7 and D9): a
target and a framework root, each a ``git init`` repository of ``Repositories``, the target's git directory holding the
root record in the ``json.dumps`` form of that design's D1 (``write_root_record``). ``call_main`` given ``roots_calls``
wraps ``framework_settings.framework_roots``, reached through the check's attribute of that name, in a counting
stand-in only after asserting that the accessor has it (``count_framework_roots``).

Run: ``python scripts/run_tests.py src/payload/test/test_framework_update_check.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import builtins
import contextlib
import copy
import hashlib
import importlib.util
import inspect
import io
import itertools
import json
import logging
import os
import shutil
import socket
import subprocess
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, Callable, Dict, FrozenSet, Iterator, List, Literal, Mapping, Optional, Sequence, Tuple

import hypothesis
import pytest
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
SCRIPT = SCRIPTS_DIR / "framework_update_check.py"
MISSING_SCRIPT = f"{SCRIPT} is not a file: the update check framework_update_check.py is not written yet"
HOOKLIB = ROOT.parent / "hooks" / "hooklib.py"
MISSING_HOOKLIB = f"{HOOKLIB} is not a file"
LOADED_NAME_PREFIX = "framework_update_check_under_test_"
HOOKLIB_NAME_PREFIX = "hooklib_beside_the_update_check_"
_LOAD_COUNT = itertools.count()
#: The real `subprocess.run`, taken before any row patches it, for the fixtures' own git calls and children.
REAL_RUN = subprocess.run

# --- Bounds, encodings and the children -----------------------------------------------------------------------------
CHILD_TIMEOUT_SECONDS = 120
GIT_TIMEOUT_SECONDS = 60
#: AC-2.4: "at once". A check that waited for the lock would exceed this by far; one rev-parse takes well under it.
BUSY_BOUND_SECONDS = 10.0
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
TAB = "\t"
JSON_INDENT = 2
NO_OUTPUT = ""
COMMAND_FLAG = "-c"
GIT_VARIABLE_PREFIX = "GIT_"
HASH_SEED_VARIABLE = "PYTHONHASHSEED"
#: AC-2.1: two hash seeds under which `hash()` of one text differs, so the offset cannot come from `hash()`.
HASH_SEEDS = ("1", "2")
LOCK_FILE_MODE = 0o600
PROPERTY_EXAMPLES = 200
HOST_NAME_MAX_SIZE = 64
TAG_LIST_MAX_SIZE = 6
COUNTER_LIMIT = 10**6
STALE_CALLS = 2
NO_VARIABLES: Mapping[str, str] = MappingProxyType({})

# --- The check's exit statuses (design D2) --------------------------------------------------------------------------
EXIT_CURRENT = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_AVAILABLE = 10
EXIT_HELD = 11
EXIT_BUSY = 12
EXIT_OFF = 13
EXIT_NOT_CONFIGURED = 14
EXIT_RECORDED = 0

# --- The names the change adds, each read only after an `assert hasattr` --------------------------------------------
NAME_RUN_CHECK = "run_check"
NAME_MAIN = "main"
NAME_DECIDE = "decide"
NAME_EXIT_STATUS = "exit_status"
NAME_INSTALLED_TAG = "installed_tag"
NAME_NEWEST_TAG = "newest_tag"
NAME_RELEASE_TAG_KEY = "release_tag_key"
NAME_TAG_DATE = "tag_date"
NAME_MACHINE_OFFSET = "machine_offset_seconds"
NAME_STAMP_IS_FRESH = "stamp_is_fresh"
NAME_READ_RECORD = "read_record"
NAME_STRIP = "strip_user_information"
NAME_RECORD_SOURCE = "record_source"
NAME_ERROR = "UpdateCheckError"
NAME_SETTINGS_MODULE = "framework_settings"
NAME_SEMAPHORE_MODULE = "suite_semaphore"
NAME_ISOLATED_GIT_ENV = "isolated_git_env"
NAME_GIT_TIMEOUT = "GIT_TIMEOUT_SECONDS"
NAME_TRY_LOCK = "try_lock"
NAME_UNLOCK = "unlock"
NAME_ERROR_DETAILS = "details"

# --- The check's files (design D3) and the project's files ----------------------------------------------------------
STAMP_FILENAME = "framework-update-stamp"
RESULT_FILENAME = "framework-update.json"
LOCK_FILENAME = "framework-update.lock"
TEMPORARY_PREFIX = ".framework-settings-"
TEMPORARY_SUFFIX = ".tmp"
STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
PROJECT_FILE = "config/framework.json"
GITLAB_FILE = "config/gitlab.json"
CREDENTIALS_DIR = "credentials"
TOKEN_FILE = "credentials/gitlab-pat.txt"
CLAUDE_MARKER = ".claude/FRAMEWORK_COMMIT"
KIRO_MARKER = ".kiro/FRAMEWORK_COMMIT"
PROJECT_DIR_NAME = "project"
RETRIED_PROJECT_DIR_NAME = "project-retried"
REFUSED_PROJECT_DIR_NAME = "project-refused"
FRAMEWORK_DIR_NAME = "framework"
HOOKS_DIR_NAME = "no-hooks"
UPDATE_STEPS_RECORD_NAME = "update-steps-record.json"
#: What a snapshot holds for the lock file instead of its bytes: a Windows lock is mandatory, so it is never read.
LOCK_PLACEHOLDER = b"<the lock file, never read>"
#: What `changed_paths` compares an absent path as.
ABSENT = b"<absent>"

# --- The settings (design D1) ---------------------------------------------------------------------------------------
NAMESPACE_UPDATE = "update"
MEMBER_MODE = "mode"
MEMBER_INTERVAL = "check_interval_hours"
MEMBER_MINIMUM_AGE = "minimum_release_age_days"
MEMBER_SOURCE_URL = "source_url"
MEMBER_TOKEN_TYPE = "token_type"
KEY_INTERVAL = "update.check_interval_hours"
KEY_MINIMUM_AGE = "update.minimum_release_age_days"
KEY_SOURCE_URL = "update.source_url"
MODE_AUTO = "auto"
MODE_ASK = "ask"
MODE_OFF = "off"
TOKEN_TYPE_BEARER = "bearer"
EMPTY_URL = ""
INTERVAL_HOURS = 24
MINIMUM_AGE_DAYS = 2
NEGATIVE = -1
BROKEN_SETTINGS_BYTES = b"{not json"
FAKE_GITLAB_TOKEN = "glpat-test-only-0000"  # pragma: allowlist secret

# --- URLs -----------------------------------------------------------------------------------------------------------
SOURCE_URL = "https://example.invalid/framework.git"
URL_HTTPS = "https://example.invalid/r.git"
URL_HTTP = "http://example.invalid/r.git"
URL_FTP = "ftp://example.invalid/r.git"
URL_FTPS = "ftps://example.invalid/r.git"
URL_HTTPS_UPPER = "HTTPS://example.invalid/r.git"
URL_SSH = "ssh://git@example.invalid/r.git"
URL_SCP = "git@example.invalid:r.git"
URL_OPTION = "-uupload"
URL_EXT = "ext::sh -c true"
URL_HTTPS_TOKEN = "https://user:token@example.invalid/r.git"  # pragma: allowlist secret
URL_HTTPS_UPPER_TOKEN = "HTTPS://user:token@example.invalid/r.git"  # pragma: allowlist secret
URL_FTP_TOKEN = "ftp://user:token@example.invalid/r.git"  # pragma: allowlist secret
URL_FTPS_TOKEN = "ftps://user:token@example.invalid/r.git"  # pragma: allowlist secret
URL_HTTP_USER = "http://user@example.invalid/r.git"
URL_AT_IN_PASSWORD = "https://user:p@ss@example.invalid/a@b/r.git"  # pragma: allowlist secret
URL_AT_IN_PATH = "https://example.invalid/a@b/r.git"
URL_AT_IN_QUERY = "https://example.invalid?a@b"
URL_AT_IN_FRAGMENT = "https://example.invalid#a@b"
URL_RELATIVE_PATH = "../framework.git"
URL_ABSOLUTE_PATH = "/srv/git/framework.git"
URL_PROJECT_ORIGIN = "https://example.invalid/project.git"
TOKEN_FRAGMENT = "token"
LEAKING_URL_BYTES = f"{URL_HTTPS_TOKEN}{LINE_FEED}".encode(encoding=TEXT_ENCODING)

# --- Tags and markers -----------------------------------------------------------------------------------------------
INSTALLED_TAG = "v2026.01.05"
NEWER_TAG = "v2026.01.06"
OLDER_TAG = "v2026.01.04"
TODAY_TAG = "v2026.03.01"
LATEST_TAG_NAME = "latest"
INVALID_DATE_TAG = "v2026.02.30"
INVALID_DAY_TAG = "v2026.12.32"
UNPADDED_TAG = "v2026.1.5"
COUNTER_TWO_TAG = "v2026.12.21.2"
COUNTER_TEN_TAG = "v2026.12.21.10"
HEADS_ONLY_TAG = "v2027.01.01"
PEELED_TAG_NAME = "v2027.02.02^{}"
OVERFLOW_TAG = "v9999.12.31"
#: A commit name of one repeated digit: forty hexadecimal digits of high entropy read as a secret to the scan.
MARKER_SHA = "2" * 40
MARKER_DATE = "2026-01-05"
TWO_FIELD_MARKER = f"{MARKER_SHA} {NEWER_TAG}{LINE_FEED}"
NO_INSTALLED = ""
#: AC-3.3: names around a release tag's shape, surrounding text included, for the fullmatch agreement.
TAG_LIKE_PATTERN = r"v[0-9]{1,5}\.[0-9]{1,3}\.[0-9]{1,3}(?:\.[0-9]{1,4})?"

# --- Time -----------------------------------------------------------------------------------------------------------
NOW = datetime(year=2026, month=3, day=1, hour=12, tzinfo=timezone.utc)
TODAY = NOW.date()
TOMORROW = TODAY + timedelta(days=1)
AGE_REACHED = TODAY + timedelta(days=MINIMUM_AGE_DAYS)
COOLDOWN_UNTIL = "2026-03-03"
WRONG_COOLDOWN_UNTIL = "2026-03-10"
PASSED_UNTIL = "2026-01-08"
#: AC-2.3: `until` members that are no `YYYY-MM-DD` calendar date: not a string, or a string of another shape or date.
UNTIL_AS_NUMBER = 20261230
UNTIL_MONTH_13 = "2026-13-01"
UNTIL_30_FEBRUARY = "2026-02-30"
UNTIL_WORD = "tomorrow"
UNTIL_DATE_AND_TIME = "2026-12-30T00:00"
INVALID_UNTILS: Tuple[Tuple[object, str], ...] = (
    (UNTIL_AS_NUMBER, "a-number"),
    (None, "null"),
    (UNTIL_MONTH_13, "month-13"),
    (UNTIL_30_FEBRUARY, "30-february"),
    (UNTIL_WORD, "a-word"),
    (UNTIL_DATE_AND_TIME, "a-date-and-time"),
)
HOST_NAME = "update-check-test-host"
STUB_HOST_NAME = "stubbed-host-name"
GARBAGE_STAMP = "garbage"
#: Stale for any real clock: the rows that run `main` read the real time.
STALE_STAMP = "2000-01-01T00:00:00Z"

# --- Offsets (design D4) --------------------------------------------------------------------------------------------
SECONDS_PER_HOUR = 60 * 60
OFFSET_SPAN_SECONDS = SECONDS_PER_HOUR
OFFSET_DIGEST_BYTES = 8
OFFSET_BYTE_ORDER: Literal["big"] = "big"
DIGEST_NAME = "sha256"

# --- Records (design D3) --------------------------------------------------------------------------------------------
FIELD_STATE = "state"
FIELD_TAG = "tag"
FIELD_INSTALLED = "installed"
FIELD_REASON = "reason"
FIELD_UNTIL = "until"
FIELD_ISSUE = "issue"
FIELD_WAITING = "waiting_for_approval"
STATE_CURRENT = "current"
STATE_AVAILABLE = "available"
STATE_HELD = "held"
STATE_IN_PROGRESS = "in-progress"
STATE_BOGUS = "bogus"
REASON_COOLDOWN = "cooldown"
REASON_SKIPPED = "skipped"
REASON_HOLD = "hold"
ISSUE_NUMBER = 7
NOT_UTF8_BYTE = b"\xff"
OPEN_ARRAY = b"["
CLOSE_ARRAY = b"]"
#: Nesting deeper than the interpreter's recursion limit: `json.loads` raises RecursionError, not a decode error.
DEEP_NESTING = 200_000
NOT_JSON_BYTES = b"{not json"

# --- The lines (design D6) ------------------------------------------------------------------------------------------
SOURCE_LISTED = "listed"
SOURCE_RECORDED_WORD = "recorded"
NO_RELEASE_TAG = "no release tag"
LINE_BUSY = "busy: another check of this clone is running"
LINE_OFF = "off: update.mode is off; nothing checked"
LINE_NOT_CONFIGURED = "not configured: update.source_url is empty"
SOURCE_RECORDED_LINE = "update.source_url recorded"
#: Each state's line with its `<source>` left as `{source}`.
LINE_CURRENT_INSTALLED = f"current {INSTALLED_TAG} ({{source}})"
LINE_AVAILABLE_NEWER = f"available {NEWER_TAG}; installed {INSTALLED_TAG} ({{source}})"
LINE_AVAILABLE_NO_INSTALLED = f"available {NEWER_TAG}; installed {NO_RELEASE_TAG} ({{source}})"
LINE_COOLDOWN_TODAY = f"held {TODAY_TAG}: {REASON_COOLDOWN} until {COOLDOWN_UNTIL} ({{source}})"
LINE_IN_PROGRESS_NEWER = f"in-progress {NEWER_TAG}: issue #{ISSUE_NUMBER} ({{source}})"
LINE_SKIPPED_NEWER = f"held {NEWER_TAG}: {REASON_SKIPPED} ({{source}})"
LINE_HOLD_NEWER = f"held {NEWER_TAG}: {REASON_HOLD} ({{source}})"
SOURCES = (SOURCE_LISTED, SOURCE_RECORDED_WORD)

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: this module's fixtures and the check need it"
GIT_SUCCESS = 0
GIT_USAGE = 2
GIT_FATAL = 128
TRUNK_BRANCH = "main"
REMOTE_ORIGIN = "origin"
GIT_INIT = ("init", "-b", TRUNK_BRANCH)
GIT_REMOTE_ADD = ("remote", "add", REMOTE_ORIGIN)
REV_PARSE = "rev-parse"
GIT_COMMON_DIR_OPTION = "--git-common-dir"
LS_REMOTE = "ls-remote"
GET_URL = "get-url"
GIT_C_OPTION = "-C"
GET_URL_TAIL = ["remote", GET_URL, REMOTE_ORIGIN]
#: Design D5: the listing's argv after the program, up to the URL, and the pattern after it.
LISTING_OPTIONS = ["-c", "credential.helper=", "-c", "core.askPass=", LS_REMOTE, "--tags", "--refs"]
LISTING_PATTERN = "refs/tags/v*"
FORBIDDEN_GIT_COMMANDS: FrozenSet[str] = frozenset({"fetch", "pull", "push", "update-ref"})
LISTED_OID = "1111111111111111111111111111111111111111"
TAGS_PREFIX = "refs/tags/"
HEADS_PREFIX = "refs/heads/"
GIT_STDERR_BYTES = b"fatal: could not read\n   from remote repository.\n"
GIT_STDERR_FOLDED = "fatal: could not read from remote repository."
LISTS_NO_RELEASE_TAG = "lists no release tag"
SIMULATED_START_FAILURE = "simulated: git cannot be started"
UNSCRIPTED_LISTING = "an ls-remote this row did not script: no row of this module reaches the network"
ASKPASS_VARIABLES = ("GIT_ASKPASS", "SSH_ASKPASS")
TERMINAL_PROMPT_VARIABLE = "GIT_TERMINAL_PROMPT"
TERMINAL_PROMPT_OFF = "0"
SENTINEL_VARIABLE = "FRAMEWORK_UPDATE_CHECK_SENTINEL"
SENTINEL_VALUE = "isolated-git-env-stub"
ASKPASS_PROGRAM = "an-askpass-that-must-not-run"

# --- The command line -----------------------------------------------------------------------------------------------
CMD_RECORD_SOURCE = "record-source"
OPTION_FRAMEWORK = "--framework"
UNKNOWN_COMMAND = "frobnicate"
UNKNOWN_OPTION = "--frobnicate"
USAGE_ERRORS: Tuple[Tuple[str, ...], ...] = (
    (CMD_RECORD_SOURCE,),
    (CMD_RECORD_SOURCE, OPTION_FRAMEWORK),
    (UNKNOWN_COMMAND,),
    (UNKNOWN_OPTION,),
)

# --- Seams ----------------------------------------------------------------------------------------------------------
ATTRIBUTE_RUN = "run"
ATTRIBUTE_POPEN = "Popen"
ATTRIBUTE_REPLACE = "replace"
ATTRIBUTE_SLEEP = "sleep"
ATTRIBUTE_OPEN = "open"
ATTRIBUTE_READ_BYTES = "read_bytes"
ATTRIBUTE_READ_TEXT = "read_text"
ATTRIBUTE_GETHOSTNAME = "gethostname"
ATTRIBUTE_WRITE = "write"
ATTRIBUTE_MODE = "mode"
BINARY_MODE_LETTER = "b"
KWARG_ARGS = "args"
KWARG_PATH = "path"
KWARG_SRC = "src"
KWARG_DST = "dst"
KWARG_STDIN = "stdin"
KWARG_STDOUT = "stdout"
KWARG_STDERR = "stderr"
KWARG_CAPTURE_OUTPUT = "capture_output"
KWARG_CHECK = "check"
KWARG_SHELL = "shell"
KWARG_TIMEOUT = "timeout"
KWARG_ENV = "env"
KWARG_CWD = "cwd"
KWARG_ROOT = "root"
KWARG_NOW = "now"
KWARG_HOST_NAME = "host_name"
TEXT_MODE_KWARGS = ("text", "universal_newlines", "encoding", "errors")
REPLACE_REFUSED = "the target is open in another process"

# --- Issue #182: the framework root (its design D1, D3, D9) ---------------------------------------------------------
#: The root record of issue #182's design D1, in a checkout's git common directory, and its one member.
ROOT_RECORD_FILE_NAME = "framework-root.json"
ROOT_MEMBER = "root"
GIT_DIR_NAME = ".git"
FRAMEWORK_ROOT_DIR_NAME = "framework-root"
TARGET_DIR_NAME = "target"
MISSING_ROOT_DIR_NAME = "missing-root"
#: The target's own `update.source_url`: a listing that names it read the target's settings, not the root's.
TARGET_SOURCE_URL = "https://example.invalid/target.git"
NAME_FRAMEWORK_ROOTS = "framework_roots"
MISSING_FRAMEWORK_ROOTS = "the accessor has no framework_roots (issue #182, design D3)"
#: The check's three files in a clone's shared git directory: the stamp, the result record and the lock file.
CHECK_FILE_NAMES: Tuple[str, ...] = (STAMP_FILENAME, RESULT_FILENAME, LOCK_FILENAME)

#: AC-2.1: computes the offset for one host name in a fresh interpreter. argv: the script, the host name. It prints
#: the offset and `hash()` of the host name.
OFFSET_PROBE = "\n".join(
    (
        "import importlib.util",
        "import sys",
        "spec = importlib.util.spec_from_file_location(name='framework_update_check_probe', location=sys.argv[1])",
        "module = importlib.util.module_from_spec(spec=spec)",
        "spec.loader.exec_module(module=module)",
        "offset = module.machine_offset_seconds(host_name=sys.argv[2])",
        "sys.stdout.write(str(offset) + ' ' + str(hash(sys.argv[2])))",
    )
)


# --- Values the test computes itself ----------------------------------------------------------------------------------


def expected_offset(*, host_name: str) -> int:
    """Design D4's offset: the first eight bytes of the SHA-256 of the host name, big-endian, modulo one hour."""
    digest = hashlib.new(name=DIGEST_NAME, data=host_name.encode(encoding=TEXT_ENCODING)).digest()
    return int.from_bytes(bytes=digest[:OFFSET_DIGEST_BYTES], byteorder=OFFSET_BYTE_ORDER) % OFFSET_SPAN_SECONDS


def stamp_text(*, moment: datetime) -> str:
    """`moment` in `STAMP_FORMAT` (`strftime` takes its format positionally only, so a format spec carries it)."""
    return f"{moment:{STAMP_FORMAT}}"


def recorded_source(*, stamp: str) -> str:
    """The `<source>` of a line answered from the record (design D6)."""
    return f"{SOURCE_RECORDED_WORD} {stamp}"


#: The threshold of design D4 for `HOST_NAME` at `INTERVAL_HOURS`.
THRESHOLD_SECONDS = INTERVAL_HOURS * SECONDS_PER_HOUR + expected_offset(host_name=HOST_NAME)
NOW_STAMP = stamp_text(moment=NOW)
FRESH_STAMP = stamp_text(moment=NOW - timedelta(hours=1))
INSIDE_STAMP = stamp_text(moment=NOW - timedelta(seconds=THRESHOLD_SECONDS - 1))
PAST_STAMP = stamp_text(moment=NOW - timedelta(seconds=THRESHOLD_SECONDS))
LATER_STAMP = stamp_text(moment=NOW + timedelta(hours=1))


def calendar_date(*, year: int, month: int, day: int) -> Optional[date]:
    try:
        return date(year=year, month=month, day=day)
    except ValueError:
        return None


def tag_of(*, components: Tuple[int, int, int, Optional[int]]) -> str:
    year, month, day, counter = components
    base = f"v{year:04d}.{month:02d}.{day:02d}"
    return base if counter is None else f"{base}.{counter}"


def date_of(*, components: Tuple[int, int, int, Optional[int]]) -> Optional[date]:
    year, month, day, _ = components
    return calendar_date(year=year, month=month, day=day)


def tuple_of(*, components: Tuple[int, int, int, Optional[int]]) -> Tuple[int, int, int, int]:
    year, month, day, counter = components
    return year, month, day, counter or 0


TAG_COMPONENTS = st.tuples(
    st.integers(min_value=0, max_value=9999),
    st.integers(min_value=0, max_value=99),
    st.integers(min_value=0, max_value=99),
    st.none() | st.integers(min_value=0, max_value=COUNTER_LIMIT),
)
TAG_LIKE_NAMES = st.from_regex(regex=TAG_LIKE_PATTERN, fullmatch=False)
HOST_NAMES = st.text(max_size=HOST_NAME_MAX_SIZE)


# --- Records and documents --------------------------------------------------------------------------------------------


def current_record(*, tag: str, installed: str) -> Dict[str, object]:
    return {FIELD_STATE: STATE_CURRENT, FIELD_TAG: tag, FIELD_INSTALLED: installed}


def available_record(*, tag: str, installed: str) -> Dict[str, object]:
    return {FIELD_STATE: STATE_AVAILABLE, FIELD_TAG: tag, FIELD_INSTALLED: installed}


def cooldown_record(*, tag: str, installed: str, until: str) -> Dict[str, object]:
    return {
        FIELD_STATE: STATE_HELD,
        FIELD_TAG: tag,
        FIELD_INSTALLED: installed,
        FIELD_REASON: REASON_COOLDOWN,
        FIELD_UNTIL: until,
    }


def held_record(*, tag: str, reason: str) -> Dict[str, object]:
    """A `held` record of the update steps' shape: `skipped` or `hold` (#93), or `rolled-back` (#171)."""
    return {FIELD_STATE: STATE_HELD, FIELD_TAG: tag, FIELD_REASON: reason}


def in_progress_record(*, tag: str, waiting: bool) -> Dict[str, object]:
    return {FIELD_STATE: STATE_IN_PROGRESS, FIELD_TAG: tag, FIELD_ISSUE: ISSUE_NUMBER, FIELD_WAITING: waiting}


def json_bytes(*, document: object) -> bytes:
    return (json.dumps(obj=document, indent=JSON_INDENT) + LINE_FEED).encode(encoding=TEXT_ENCODING)


def settings_bytes(*, update: Mapping[str, object]) -> bytes:
    """A `config/framework.json` holding `update` as its `update` object."""
    return json_bytes(document={NAMESPACE_UPDATE: dict(update)})


STANDARD_UPDATE: Mapping[str, object] = MappingProxyType(
    {
        MEMBER_MODE: MODE_ASK,
        MEMBER_SOURCE_URL: SOURCE_URL,
        MEMBER_INTERVAL: INTERVAL_HOURS,
        MEMBER_MINIMUM_AGE: MINIMUM_AGE_DAYS,
    }
)
STANDARD_SETTINGS = settings_bytes(update=STANDARD_UPDATE)


def update_settings(*, overrides: Mapping[str, object]) -> bytes:
    """`STANDARD_SETTINGS` with `overrides` in its `update` object."""
    return settings_bytes(update={**STANDARD_UPDATE, **overrides})


def marker_line(*, tag: str) -> str:
    return f"{MARKER_SHA} {MARKER_DATE} {tag}{LINE_FEED}"


def ref_line(*, ref: bytes) -> bytes:
    return LISTED_OID.encode(encoding=TEXT_ENCODING) + TAB.encode(encoding=TEXT_ENCODING) + ref + b"\n"


def tag_ref(*, name: str) -> bytes:
    return f"{TAGS_PREFIX}{name}".encode(encoding=TEXT_ENCODING)


def listing_of(*, tags: Sequence[str]) -> bytes:
    """What `git ls-remote --tags --refs` prints for `tags`: `<oid> TAB refs/tags/<name> LF` each."""
    return b"".join(ref_line(ref=tag_ref(name=tag)) for tag in tags)


VALID_RECORD = available_record(tag=NEWER_TAG, installed=INSTALLED_TAG)
VALID_RECORD_BYTES = json_bytes(document=VALID_RECORD)
NOT_UTF8_RECORD_BYTES = VALID_RECORD_BYTES.replace(
    NEWER_TAG.encode(encoding=TEXT_ENCODING), NEWER_TAG.encode(encoding=TEXT_ENCODING) + NOT_UTF8_BYTE
)
DEEP_NESTING_BYTES = OPEN_ARRAY * DEEP_NESTING + CLOSE_ARRAY * DEEP_NESTING
NEWEST_LISTING = b"".join(
    (
        ref_line(ref=tag_ref(name=LATEST_TAG_NAME)),
        ref_line(ref=tag_ref(name=UNPADDED_TAG)),
        ref_line(ref=tag_ref(name=COUNTER_TWO_TAG)),
        ref_line(ref=tag_ref(name=COUNTER_TEN_TAG)),
        ref_line(ref=f"{HEADS_PREFIX}{HEADS_ONLY_TAG}".encode(encoding=TEXT_ENCODING)),
        ref_line(ref=tag_ref(name=PEELED_TAG_NAME)),
        ref_line(ref=tag_ref(name=INVALID_DAY_TAG)),
        ref_line(ref=tag_ref(name=HEADS_ONLY_TAG) + NOT_UTF8_BYTE),
    )
)
NO_RELEASE_TAG_LISTING = b"".join(
    (
        ref_line(ref=tag_ref(name=LATEST_TAG_NAME)),
        ref_line(ref=f"{HEADS_PREFIX}{NEWER_TAG}".encode(encoding=TEXT_ENCODING)),
    )
)


# --- Files ------------------------------------------------------------------------------------------------------------


def write_bytes(*, path: Path, data: bytes) -> None:
    """Write `data` exactly (no newline translation), creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def write_stamp(*, common: Path, text: str) -> None:
    write_bytes(path=common / STAMP_FILENAME, data=f"{text}{LINE_FEED}".encode(encoding=TEXT_ENCODING))


def write_record(*, common: Path, record: object) -> None:
    write_bytes(path=common / RESULT_FILENAME, data=json_bytes(document=record))


def write_markers(*, root: Path, claude_text: Optional[str], kiro_text: Optional[str]) -> None:
    for relative, text in ((CLAUDE_MARKER, claude_text), (KIRO_MARKER, kiro_text)):
        if text is not None:
            write_bytes(path=root / relative, data=text.encode(encoding=TEXT_ENCODING))


def read_json(*, path: Path) -> Any:
    return json.loads(s=path.read_text(encoding=TEXT_ENCODING))


def stamp_lines(*, common: Path) -> List[str]:
    return (common / STAMP_FILENAME).read_text(encoding=TEXT_ENCODING).splitlines()


def stored_source_url(*, project: Path) -> object:
    """The `update.source_url` member of the project's `config/framework.json`."""
    document = read_json(path=project / PROJECT_FILE)
    assert isinstance(document, dict) and isinstance(document.get(NAMESPACE_UPDATE), dict), document
    return document[NAMESPACE_UPDATE].get(MEMBER_SOURCE_URL)


def snapshot(*, root: Path) -> Dict[str, Optional[bytes]]:
    """Every directory (None) and file (its bytes; the lock file a placeholder) under `root`, by POSIX path."""
    found: Dict[str, Optional[bytes]] = {}
    for path in sorted(root.rglob(pattern="*")):
        key = path.relative_to(root).as_posix()
        if path.is_dir():
            found[key] = None
        elif path.name == LOCK_FILENAME:
            found[key] = LOCK_PLACEHOLDER
        else:
            found[key] = path.read_bytes()
    return found


def without_lock(*, files: Mapping[str, Optional[bytes]]) -> Dict[str, Optional[bytes]]:
    return {key: value for key, value in files.items() if Path(key).name != LOCK_FILENAME}


def changed_paths(*, before: Mapping[str, Optional[bytes]], after: Mapping[str, Optional[bytes]]) -> List[str]:
    """Every path created, removed or changed between two snapshots."""
    keys = set(before) | set(after)
    return sorted(key for key in keys if before.get(key, ABSENT) != after.get(key, ABSENT))


def leftover_temporary_files(*, directory: Path) -> List[str]:
    return sorted(path.name for path in directory.glob(pattern=f"{TEMPORARY_PREFIX}*{TEMPORARY_SUFFIX}"))


# --- Git fixtures and children ----------------------------------------------------------------------------------------


def environment_without_git_variables() -> Dict[str, str]:
    """This process's environment without any `GIT_` variable (a `GIT_DIR` set by a hook that runs the suite would
    otherwise point a child's git at that hook's repository)."""
    return {name: value for name, value in os.environ.items() if not name.upper().startswith(GIT_VARIABLE_PREFIX)}


def identity_options(*, hooks: Path) -> List[str]:
    """The options of `test_merge_steward.py`'s `IDENTITY`: hooks off, a fixed user, no signing, `main`."""
    return [
        COMMAND_FLAG,
        f"core.hooksPath={hooks.as_posix()}",
        COMMAND_FLAG,
        "user.name=test",
        COMMAND_FLAG,
        "user.email=test@example.invalid",
        COMMAND_FLAG,
        "commit.gpgsign=false",
        COMMAND_FLAG,
        "init.defaultBranch=main",
    ]


def run_bounded(
    *, argv: Sequence[str], cwd: Path, extra_env: Mapping[str, str] = NO_VARIABLES
) -> subprocess.CompletedProcess[str]:
    """`argv` from `cwd` through the real `subprocess.run`: bounded, no input, both streams captured as text, the
    environment without any `GIT_` variable plus `extra_env` (a mapping for this one child, never a shell variable)."""
    return REAL_RUN(
        args=list(argv),
        cwd=str(cwd),
        env={**environment_without_git_variables(), **extra_env},
        capture_output=True,
        encoding=TEXT_ENCODING,
        errors=DECODE_ERRORS,
        stdin=subprocess.DEVNULL,
        timeout=CHILD_TIMEOUT_SECONDS,
        check=False,
    )


def describe(*, completed: subprocess.CompletedProcess[str]) -> str:
    return (
        f"{completed.args}: exit {completed.returncode}\n--- stdout\n{completed.stdout}\n--- stderr\n{completed.stderr}"
    )


class Repositories:
    """The git repositories of one row, under its `tmp_path`, each made with real git."""

    def __init__(self, *, base: Path) -> None:
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        self.base = base
        self.hooks = base / HOOKS_DIR_NAME
        self.hooks.mkdir(parents=True, exist_ok=True)

    def git(self, *, cwd: Path, args: Sequence[str]) -> str:
        """One git command of the fixture; a failure is an assertion that names it."""
        completed = run_bounded(argv=[GIT_PROGRAM, *identity_options(hooks=self.hooks), *args], cwd=cwd)
        if completed.returncode != GIT_SUCCESS:
            raise AssertionError(f"git {' '.join(args)} failed in {cwd}: {describe(completed=completed)}")
        return completed.stdout.strip()

    def repository(self, *, name: str) -> Path:
        path = self.base / name
        path.mkdir(parents=True)
        self.git(cwd=path, args=GIT_INIT)
        return path

    def project(
        self,
        *,
        name: str = PROJECT_DIR_NAME,
        settings: Optional[bytes] = STANDARD_SETTINGS,
        claude_tag: Optional[str] = INSTALLED_TAG,
        kiro_tag: Optional[str] = None,
    ) -> Path:
        """A `git init` project with `settings` as its `config/framework.json` (none when None) and a marker naming
        each tag given."""
        path = self.repository(name=name)
        if settings is not None:
            write_bytes(path=path / PROJECT_FILE, data=settings)
        write_markers(
            root=path,
            claude_text=None if claude_tag is None else marker_line(tag=claude_tag),
            kiro_text=None if kiro_tag is None else marker_line(tag=kiro_tag),
        )
        return path

    def clone_with_origin(self, *, name: str, url: str) -> Path:
        """A `git init` repository whose `origin` is `url`, set with `git remote add`."""
        path = self.repository(name=name)
        self.git(cwd=path, args=[*GIT_REMOTE_ADD, url])
        return path

    def common(self, *, project: Path) -> Path:
        """What `git rev-parse --git-common-dir` names for `project`, resolved (a relative answer is relative to it)."""
        answer = self.git(cwd=project, args=[REV_PARSE, GIT_COMMON_DIR_OPTION])
        return (project / answer).resolve()


@pytest.fixture
def repos(tmp_path: Path) -> Repositories:
    return Repositories(base=tmp_path)


# --- Loading --------------------------------------------------------------------------------------------------------


def require(*, module: ModuleType, names: Sequence[str]) -> None:
    for name in names:
        assert hasattr(module, name), f"{module.__name__} defines no {name} (design D2)"


def load_check(*, names: Sequence[str]) -> ModuleType:
    """The check loaded by path afresh, not registered in `sys.modules`, with each of `names` asserted defined."""
    assert SCRIPT.is_file(), MISSING_SCRIPT
    spec = importlib.util.spec_from_file_location(name=f"{LOADED_NAME_PREFIX}{next(_LOAD_COUNT)}", location=SCRIPT)
    assert spec is not None and spec.loader is not None, f"{SCRIPT} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    spec.loader.exec_module(module=module)
    require(module=module, names=names)
    return module


def load_hooklib(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """`src/hooks/hooklib.py` loaded by path, in `sys.modules` under a name of its own until the test ends:
    `dataclasses._is_type` (Python 3.14) reads a class's module from there with no guard for an absent entry."""
    assert HOOKLIB.is_file(), MISSING_HOOKLIB
    name = f"{HOOKLIB_NAME_PREFIX}{next(_LOAD_COUNT)}"
    spec = importlib.util.spec_from_file_location(name=name, location=HOOKLIB)
    assert spec is not None and spec.loader is not None, f"{HOOKLIB} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    spec.loader.exec_module(module=module)
    return module


def call_check(*, check: ModuleType, root: Path, now: datetime = NOW, host_name: str = HOST_NAME) -> object:
    return check.run_check(root=root, now=now, host_name=host_name)


def write_root_record(*, target: Path, value: str) -> Path:
    """The root record of issue #182's design D1 in `target`'s git directory, which `git init` made its common
    directory, holding `value` in the `json.dumps` form of that design's D1, as its D2 has the tests write it: the
    record's path."""
    record = target / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME
    write_bytes(path=record, data=json.dumps(obj={ROOT_MEMBER: value}).encode(encoding=TEXT_ENCODING))
    return record


def path_texts(*, path: Path) -> FrozenSet[str]:
    """The texts by which a message may name `path`: as given and resolved, each in the platform's and the `/` form."""
    return frozenset(text for form in (path, path.resolve()) for text in (str(form), form.as_posix()))


def names_path(*, text: str, path: Path) -> bool:
    """Whether `text` names `path` in one of its `path_texts`."""
    return any(form in text for form in path_texts(path=path))


def count_framework_roots(*, check: ModuleType, monkeypatch: pytest.MonkeyPatch, calls: List[Dict[str, Any]]) -> None:
    """Wrap `framework_settings.framework_roots`, reached through the check's attribute, for the rest of the test in a
    counting stand-in that appends each call's keyword arguments to `calls` and delegates to the real function (issue
    #182, AC-4.2). The accessor is asserted to have it first, so an accessor without the resolver fails on that
    assertion and is never patched."""
    require(module=check, names=(NAME_SETTINGS_MODULE,))
    settings_module = check.framework_settings
    assert hasattr(settings_module, NAME_FRAMEWORK_ROOTS), MISSING_FRAMEWORK_ROOTS
    original: Callable[..., Any] = getattr(settings_module, NAME_FRAMEWORK_ROOTS)

    def counting_framework_roots(*args: Any, **kwargs: Any) -> Any:
        calls.append(dict(kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(target=settings_module, name=NAME_FRAMEWORK_ROOTS, value=counting_framework_roots)


def call_main(
    *,
    check: ModuleType,
    root: Path,
    argv: Sequence[str],
    monkeypatch: pytest.MonkeyPatch,
    roots_calls: Optional[List[Dict[str, Any]]] = None,
) -> object:
    """`main(argv=argv)` in-process with `root` as the working directory: its return value, or its exit code. Given
    `roots_calls` (once per test), `framework_settings.framework_roots` is first wrapped in the counting stand-in of
    `count_framework_roots`, which appends each call to that list (issue #182)."""
    monkeypatch.chdir(path=root)
    if roots_calls is not None:
        count_framework_roots(check=check, monkeypatch=monkeypatch, calls=roots_calls)
    try:
        return check.main(argv=list(argv))
    except SystemExit as exit_request:
        return exit_request.code


def streams_and_log(*, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture) -> Tuple[str, str]:
    """Standard output, and standard error with every log record (an in-process `main` logs its errors)."""
    streams = capsys.readouterr()
    return streams.out, streams.err + caplog.text


def assert_one_line(*, out: str, line: str) -> None:
    assert out == f"{line}{LINE_FEED}", f"standard output {out!r}; expected exactly the one line {line!r} (design D6)"


def error_text(*, error: BaseException) -> str:
    """An error's message and every detail it carries."""
    details = getattr(error, NAME_ERROR_DETAILS, ())
    return " ".join([str(error), *(str(detail) for detail in details)])


@contextlib.contextmanager
def held_lock(*, semaphore: ModuleType, common: Path) -> Iterator[None]:
    """The lock file in `common`, held by this process through its own descriptor until the block ends."""
    descriptor = os.open(path=str(common / LOCK_FILENAME), flags=os.O_RDWR | os.O_CREAT, mode=LOCK_FILE_MODE)
    try:
        assert semaphore.try_lock(fd=descriptor), "the test could not take the free lock file"
        yield
    finally:
        semaphore.unlock(fd=descriptor)
        os.close(fd=descriptor)


def assert_lock_free(*, semaphore: ModuleType, common: Path, after: str) -> None:
    """A fresh descriptor takes the lock file at once: the check released it (AC-2.5)."""
    descriptor = os.open(path=str(common / LOCK_FILENAME), flags=os.O_RDWR | os.O_CREAT, mode=LOCK_FILE_MODE)
    try:
        assert semaphore.try_lock(fd=descriptor), f"the lock file is still held after {after} (AC-2.5)"
        semaphore.unlock(fd=descriptor)
    finally:
        os.close(fd=descriptor)


# --- The process recorder -------------------------------------------------------------------------------------------


class Answer:
    """How the recorder answers one scripted git call: an exit status and the bytes of each stream, or the exception
    that `raises` builds, raised instead."""

    def __init__(
        self,
        *,
        returncode: int = GIT_SUCCESS,
        stdout: bytes = b"",
        stderr: bytes = b"",
        raises: Optional[Callable[[], BaseException]] = None,
    ) -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.raises = raises


def listing_answer(*, tags: Sequence[str]) -> Answer:
    return Answer(stdout=listing_of(tags=tags))


def timeout_expired() -> BaseException:
    return subprocess.TimeoutExpired(cmd=[GIT_PROGRAM, LS_REMOTE], timeout=GIT_TIMEOUT_SECONDS)


def start_failure() -> BaseException:
    return OSError(SIMULATED_START_FAILURE)


def get_url_timeout_expired() -> BaseException:
    """A `get-url` past its bound, carrying what it printed so far, the URL with its credential, as `subprocess.run`
    hands a captured stream to `TimeoutExpired`."""
    return subprocess.TimeoutExpired(
        cmd=[GIT_PROGRAM, *GET_URL_TAIL],
        timeout=GIT_TIMEOUT_SECONDS,
        output=LEAKING_URL_BYTES,
        stderr=LEAKING_URL_BYTES,
    )


NO_ANSWERS: Mapping[str, Answer] = MappingProxyType({})


class RecordedRun:
    """One `subprocess.run` call: its argument vector and its keyword arguments."""

    def __init__(self, *, argv: List[str], kwargs: Dict[str, Any]) -> None:
        self.argv = argv
        self.kwargs = kwargs


class ProcessRecord:
    """Every `subprocess.run` call and every process started while `recording_processes` is active, the answers
    scripted for it, and every forbidden git command it saw."""

    def __init__(self, *, answers: Mapping[str, Answer]) -> None:
        self.answers = dict(answers)
        self.runs: List[RecordedRun] = []
        self.processes: List[List[str]] = []
        self.forbidden: List[List[str]] = []

    def git_runs(self, *, command: str) -> List[RecordedRun]:
        return [run for run in self.runs if is_git(argv=run.argv) and command in run.argv]

    def listings(self) -> List[RecordedRun]:
        return self.git_runs(command=LS_REMOTE)

    def started(self) -> List[List[str]]:
        return [run.argv for run in self.runs] + self.processes


def is_git(*, argv: Sequence[str]) -> bool:
    return bool(argv) and Path(argv[0]).stem.lower() == GIT_PROGRAM


def argv_of(*, args: Sequence[Any], kwargs: Mapping[str, Any]) -> List[str]:
    command = args[0] if args else kwargs.get(KWARG_ARGS, ())
    if isinstance(command, (str, bytes, os.PathLike)):
        return [os.fsdecode(filename=command)]
    return [os.fsdecode(filename=part) for part in command]


def scripted_answer(*, record: ProcessRecord, argv: List[str]) -> Optional[Answer]:
    """The answer scripted for a git call, or None to delegate it; a forbidden or unscripted network call fails."""
    if not is_git(argv=argv):
        return None
    if FORBIDDEN_GIT_COMMANDS.intersection(argv):
        record.forbidden.append(argv)
        raise AssertionError(f"the check ran {argv}: it fetches nothing and writes no ref (AC-3.2)")
    for marker, answer in record.answers.items():
        if marker in argv:
            return answer
    if LS_REMOTE in argv:
        raise AssertionError(f"{UNSCRIPTED_LISTING}: {argv}")
    return None


def deliver(*, target: Any, data: bytes, captured: bool, text: bool) -> Any:
    """`data` handed to one stream as `subprocess.run` would: returned when the call captures the stream, else
    written into the file object or descriptor the call names (and None returned)."""
    decoded = data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    if captured or (isinstance(target, int) and target == subprocess.PIPE):
        return decoded if text else data
    if hasattr(target, ATTRIBUTE_WRITE):
        binary = BINARY_MODE_LETTER in str(getattr(target, ATTRIBUTE_MODE, BINARY_MODE_LETTER))
        target.write(data if binary else decoded)
        target.flush()
        return None
    if isinstance(target, int) and target >= 0:
        os.write(target, data)
    return None


def answer_call(*, answer: Answer, argv: List[str], kwargs: Mapping[str, Any]) -> subprocess.CompletedProcess[Any]:
    if answer.raises is not None:
        raise answer.raises()
    captured = bool(kwargs.get(KWARG_CAPTURE_OUTPUT))
    text = any(kwargs.get(name) for name in TEXT_MODE_KWARGS)
    stdout = deliver(target=kwargs.get(KWARG_STDOUT), data=answer.stdout, captured=captured, text=text)
    stderr = deliver(target=kwargs.get(KWARG_STDERR), data=answer.stderr, captured=captured, text=text)
    if kwargs.get(KWARG_CHECK) and answer.returncode != GIT_SUCCESS:
        raise subprocess.CalledProcessError(returncode=answer.returncode, cmd=argv, output=stdout, stderr=stderr)
    return subprocess.CompletedProcess(args=argv, returncode=answer.returncode, stdout=stdout, stderr=stderr)


@contextlib.contextmanager
def recording_processes(*, answers: Mapping[str, Answer] = NO_ANSWERS) -> Iterator[ProcessRecord]:
    """Record every `subprocess.run` call and every `subprocess.Popen`; answer the scripted git calls, delegate the
    rest to the real ones."""
    record = ProcessRecord(answers=answers)
    original_run = subprocess.run
    original_popen = subprocess.Popen

    def recording_run(*args: Any, **kwargs: Any) -> Any:
        argv = argv_of(args=args, kwargs=kwargs)
        record.runs.append(RecordedRun(argv=argv, kwargs=dict(kwargs)))
        answer = scripted_answer(record=record, argv=argv)
        if answer is None:
            return original_run(*args, **kwargs)
        return answer_call(answer=answer, argv=argv, kwargs=kwargs)

    def recording_popen(*args: Any, **kwargs: Any) -> Any:
        record.processes.append(argv_of(args=args, kwargs=kwargs))
        return original_popen(*args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=subprocess, name=ATTRIBUTE_RUN, value=recording_run)
        patch.setattr(target=subprocess, name=ATTRIBUTE_POPEN, value=recording_popen)
        yield record


def assert_only_rev_parse(*, record: ProcessRecord) -> None:
    others = [
        argv
        for argv in record.started()
        if not (is_git(argv=argv) and REV_PARSE in argv and GIT_COMMON_DIR_OPTION in argv)
    ]
    assert others == [], f"a throttled call started {others}; only git rev-parse --git-common-dir may run (AC-2.2)"


def is_file_stream(*, target: Any) -> bool:
    """A file object or an open descriptor: never `subprocess.PIPE`, `DEVNULL`, `STDOUT` or None."""
    if hasattr(target, ATTRIBUTE_WRITE):
        return True
    return isinstance(target, int) and not isinstance(target, bool) and target >= 0


def assert_credential_free_listing(*, run: RecordedRun, project: Path, env: Mapping[str, str], timeout: object) -> None:
    """Design D5's listing: the fixed argv, no input, both streams to files, no shell, the bound, the project root as
    its directory and the environment without an askpass and with the terminal prompt off."""
    assert is_git(argv=run.argv), run.argv
    assert run.argv[1:] == [*LISTING_OPTIONS, SOURCE_URL, LISTING_PATTERN], run.argv
    kwargs = run.kwargs
    assert kwargs.get(KWARG_STDIN) == subprocess.DEVNULL, kwargs.get(KWARG_STDIN)
    for name in (KWARG_STDOUT, KWARG_STDERR):
        assert is_file_stream(target=kwargs.get(name)), f"{name} is {kwargs.get(name)!r}: a file, never a pipe (D5)"
    assert kwargs[KWARG_STDOUT] is not kwargs[KWARG_STDERR], "standard output and standard error share one file"
    assert not kwargs.get(KWARG_CAPTURE_OUTPUT), "the listing captures its output through pipes"
    assert not kwargs.get(KWARG_SHELL), "the listing runs through a shell"
    assert not kwargs.get(KWARG_CHECK), "the listing raises on a non-zero exit instead of reading it"
    assert kwargs.get(KWARG_TIMEOUT) == timeout, kwargs.get(KWARG_TIMEOUT)
    assert KWARG_CWD in kwargs and Path(kwargs[KWARG_CWD]).resolve() == project.resolve(), kwargs.get(KWARG_CWD)
    assert kwargs.get(KWARG_ENV) == env, kwargs.get(KWARG_ENV)


# --- The open and replace recorders ---------------------------------------------------------------------------------


class OpenRecord:
    """Every path given to `Path.read_bytes`, `Path.read_text`, `Path.open`, `open`, `io.open` or `os.open`."""

    def __init__(self) -> None:
        self.paths: List[Path] = []

    def under(self, *, directory: Path) -> List[Path]:
        """The paths recorded that are `directory` or lie under it, resolved."""
        resolved = directory.resolve()
        opened = {path.resolve() for path in self.paths}
        return sorted(path for path in opened if path == resolved or resolved in path.parents)


@contextlib.contextmanager
def recording_opens() -> Iterator[OpenRecord]:
    """Record every file opened by path, delegating each to the real call."""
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


class ReplaceRecord:
    """Every `os.replace` that went through (source, target), every target refused, and every pause asked for."""

    def __init__(self) -> None:
        self.replaced: List[Tuple[Path, Path]] = []
        self.refused: List[Path] = []
        self.pauses: List[float] = []

    def target_names(self) -> List[str]:
        return [target.name for _, target in self.replaced]


def argument(*, args: Sequence[Any], kwargs: Mapping[str, Any], name: str, position: int) -> Any:
    if name in kwargs:
        return kwargs[name]
    return args[position] if len(args) > position else None


def refuse_nothing(*, target: Path, earlier: int) -> bool:
    return False


def refuse_the_first(*, target: Path, earlier: int) -> bool:
    """The first replace of the call is refused, as Windows refuses it while the hook holds the target open."""
    return earlier == 0


def refuse_the_result_file(*, target: Path, earlier: int) -> bool:
    return target.name == RESULT_FILENAME


@contextlib.contextmanager
def replacing(*, refuse: Callable[..., bool]) -> Iterator[ReplaceRecord]:
    """Record every `os.replace`, raising `PermissionError` where `refuse(target=..., earlier=...)` says so and
    delegating the rest; `time.sleep` records the pause and returns at once."""
    record = ReplaceRecord()
    original_replace = os.replace

    def spy_replace(*args: Any, **kwargs: Any) -> None:
        source = Path(os.fsdecode(filename=argument(args=args, kwargs=kwargs, name=KWARG_SRC, position=0)))
        target = Path(os.fsdecode(filename=argument(args=args, kwargs=kwargs, name=KWARG_DST, position=1)))
        if refuse(target=target, earlier=len(record.replaced) + len(record.refused)):
            record.refused.append(target)
            raise PermissionError(REPLACE_REFUSED)
        record.replaced.append((source, target))
        original_replace(*args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=os, name=ATTRIBUTE_REPLACE, value=spy_replace)
        patch.setattr(target=time, name=ATTRIBUTE_SLEEP, value=record.pauses.append)
        yield record


def stub_host_name() -> str:
    return STUB_HOST_NAME


# --- Case tables ----------------------------------------------------------------------------------------------------

#: AC-1.3, AC-1.4: (the project file's bytes or None for none, the exit status, the line).
OFF_AND_EMPTY_CASES = (
    pytest.param(update_settings(overrides={MEMBER_MODE: MODE_OFF}), EXIT_OFF, LINE_OFF, id="off"),
    pytest.param(
        update_settings(overrides={MEMBER_SOURCE_URL: EMPTY_URL}),
        EXIT_NOT_CONFIGURED,
        LINE_NOT_CONFIGURED,
        id="ask-with-an-empty-url",
    ),
    pytest.param(
        update_settings(overrides={MEMBER_MODE: MODE_AUTO, MEMBER_SOURCE_URL: EMPTY_URL}),
        EXIT_NOT_CONFIGURED,
        LINE_NOT_CONFIGURED,
        id="auto-with-an-empty-url",
    ),
    pytest.param(
        update_settings(overrides={MEMBER_MODE: MODE_OFF, MEMBER_SOURCE_URL: EMPTY_URL}),
        EXIT_OFF,
        LINE_OFF,
        id="off-wins-over-an-empty-url",
    ),
    pytest.param(
        update_settings(overrides={MEMBER_MODE: MODE_OFF, MEMBER_INTERVAL: NEGATIVE}),
        EXIT_OFF,
        LINE_OFF,
        id="off-with-a-negative-interval",
    ),
    pytest.param(
        update_settings(overrides={MEMBER_MODE: MODE_OFF, MEMBER_SOURCE_URL: URL_EXT}),
        EXIT_OFF,
        LINE_OFF,
        id="off-with-a-transport-url",
    ),
    pytest.param(
        update_settings(overrides={MEMBER_SOURCE_URL: EMPTY_URL, MEMBER_INTERVAL: NEGATIVE}),
        EXIT_NOT_CONFIGURED,
        LINE_NOT_CONFIGURED,
        id="empty-url-with-a-negative-interval",
    ),
    pytest.param(None, EXIT_NOT_CONFIGURED, LINE_NOT_CONFIGURED, id="no-settings-file"),
)

#: AC-1.5: the URLs refused before any git call, each with its id.
REFUSED_URLS: Tuple[Tuple[str, str], ...] = (
    (URL_OPTION, "starts-with-a-dash"),
    (URL_EXT, "transport-form"),
    (URL_HTTPS_TOKEN, "https-user-and-password"),
    (URL_HTTPS_UPPER_TOKEN, "https-in-capitals-user-and-password"),
    (URL_FTP_TOKEN, "ftp-user-and-password"),
    (URL_FTPS_TOKEN, "ftps-user-and-password"),
    (URL_HTTP_USER, "http-user"),
)
#: AC-1.5: (the project file's bytes, what standard error names, the value it must not hold or None).
REFUSED_CASES = (
    pytest.param(BROKEN_SETTINGS_BYTES, PROJECT_FILE, None, id="broken-settings-file"),
    pytest.param(update_settings(overrides={MEMBER_INTERVAL: NEGATIVE}), KEY_INTERVAL, None, id="negative-interval"),
    pytest.param(
        update_settings(overrides={MEMBER_MINIMUM_AGE: NEGATIVE}), KEY_MINIMUM_AGE, None, id="negative-minimum-age"
    ),
    *(
        pytest.param(update_settings(overrides={MEMBER_SOURCE_URL: url}), KEY_SOURCE_URL, url, id=ident)
        for url, ident in REFUSED_URLS
    ),
)
#: AC-1.5: URLs holding no HTTP or FTP user information, listed as they are.
ACCEPTED_URLS = (
    pytest.param(URL_HTTPS, id="https"),
    pytest.param(URL_SSH, id="ssh-with-a-user"),
    pytest.param(URL_SCP, id="scp-like"),
)

#: AC-2.2: (the stamp, the record, the exit status, the line, whether the listing runs).
FRESH_CASES = (
    pytest.param(
        INSIDE_STAMP, VALID_RECORD, EXIT_AVAILABLE, LINE_AVAILABLE_NEWER, False, id="just-inside-the-threshold"
    ),
    pytest.param(NOW_STAMP, VALID_RECORD, EXIT_AVAILABLE, LINE_AVAILABLE_NEWER, False, id="stamped-now"),
    pytest.param(
        FRESH_STAMP,
        available_record(tag=INSTALLED_TAG, installed=OLDER_TAG),
        EXIT_CURRENT,
        LINE_CURRENT_INSTALLED,
        False,
        id="available-for-the-installed-tag",
    ),
    pytest.param(
        FRESH_STAMP,
        cooldown_record(tag=NEWER_TAG, installed=INSTALLED_TAG, until=PASSED_UNTIL),
        EXIT_AVAILABLE,
        LINE_AVAILABLE_NEWER,
        False,
        id="cooldown-that-has-passed",
    ),
    pytest.param(
        FRESH_STAMP,
        in_progress_record(tag=NEWER_TAG, waiting=True),
        EXIT_HELD,
        LINE_IN_PROGRESS_NEWER,
        False,
        id="in-progress-kept",
    ),
    pytest.param(PAST_STAMP, VALID_RECORD, EXIT_AVAILABLE, LINE_AVAILABLE_NEWER, True, id="just-past-the-threshold"),
)

#: AC-2.3: (the stamp or None, the result file's bytes or None, whether the stamp judges fresh (None: no stamp),
#: whether `read_record` returns a record, whether the bytes are the deep array).
STALE_CASES = (
    pytest.param(None, VALID_RECORD_BYTES, None, True, False, id="no-stamp"),
    pytest.param(GARBAGE_STAMP, VALID_RECORD_BYTES, False, True, False, id="garbage-stamp"),
    pytest.param(LATER_STAMP, VALID_RECORD_BYTES, False, True, False, id="stamp-after-now"),
    pytest.param(FRESH_STAMP, None, True, False, False, id="no-result-file"),
    pytest.param(FRESH_STAMP, NOT_JSON_BYTES, True, False, False, id="result-not-json"),
    pytest.param(FRESH_STAMP, NOT_UTF8_RECORD_BYTES, True, False, False, id="result-not-utf-8"),
    pytest.param(FRESH_STAMP, DEEP_NESTING_BYTES, True, False, True, id="deeply-nested-array"),
    pytest.param(
        FRESH_STAMP,
        json_bytes(document={**VALID_RECORD, FIELD_TAG: LATEST_TAG_NAME}),
        True,
        False,
        False,
        id="tag-latest",
    ),
    pytest.param(
        FRESH_STAMP,
        json_bytes(document={**VALID_RECORD, FIELD_STATE: STATE_BOGUS}),
        True,
        False,
        False,
        id="state-bogus",
    ),
    pytest.param(
        FRESH_STAMP,
        json_bytes(document={FIELD_STATE: STATE_IN_PROGRESS, FIELD_TAG: NEWER_TAG, FIELD_WAITING: True}),
        True,
        False,
        False,
        id="in-progress-without-issue",
    ),
    # FRESH_CASES `cooldown-that-has-passed` answers from this record with PASSED_UNTIL; only `until` differs here.
    *(
        pytest.param(
            FRESH_STAMP,
            json_bytes(
                document={
                    **cooldown_record(tag=NEWER_TAG, installed=INSTALLED_TAG, until=PASSED_UNTIL),
                    FIELD_UNTIL: until,
                }
            ),
            True,
            False,
            False,
            id=f"cooldown-until-{ident}",
        )
        for until, ident in INVALID_UNTILS
    ),
)

#: AC-3.4: (id, the listing's answer, what standard error names or None).
LISTING_FAILURES: Tuple[Tuple[str, Answer, Optional[str]], ...] = (
    ("git-exits-128", Answer(returncode=GIT_FATAL, stderr=GIT_STDERR_BYTES), GIT_STDERR_FOLDED),
    ("git-times-out", Answer(raises=timeout_expired), None),
    ("git-cannot-start", Answer(raises=start_failure), None),
    ("no-release-tag-listed", Answer(stdout=NO_RELEASE_TAG_LISTING), LISTS_NO_RELEASE_TAG),
)
LISTING_FAILURE_CASES = tuple(pytest.param(answer, named, id=ident) for ident, answer, named in LISTING_FAILURES)

#: AC-4.1: (the tag listed or None for a record of the update steps, the marker's tag, the record).
EACH_RECORD_CASES = (
    pytest.param(
        INSTALLED_TAG, INSTALLED_TAG, current_record(tag=INSTALLED_TAG, installed=INSTALLED_TAG), id="current"
    ),
    pytest.param(NEWER_TAG, INSTALLED_TAG, VALID_RECORD, id="available"),
    pytest.param(
        NEWER_TAG, None, available_record(tag=NEWER_TAG, installed=NO_INSTALLED), id="available-with-no-installed-tag"
    ),
    pytest.param(
        TODAY_TAG,
        INSTALLED_TAG,
        cooldown_record(tag=TODAY_TAG, installed=INSTALLED_TAG, until=COOLDOWN_UNTIL),
        id="held-cooldown",
    ),
    pytest.param(None, INSTALLED_TAG, held_record(tag=NEWER_TAG, reason=REASON_SKIPPED), id="update-steps-skipped"),
    pytest.param(None, INSTALLED_TAG, held_record(tag=NEWER_TAG, reason=REASON_HOLD), id="update-steps-hold"),
    pytest.param(
        None, INSTALLED_TAG, in_progress_record(tag=NEWER_TAG, waiting=True), id="update-steps-waiting-for-approval"
    ),
    pytest.param(None, INSTALLED_TAG, in_progress_record(tag=NEWER_TAG, waiting=False), id="update-steps-in-progress"),
)

#: AC-4.2 to AC-4.4: `decide` refuses a minimum age whose sum with the tag's date overflows.
DECISION_REFUSED = "decide raises UpdateCheckError"
#: AC-4.2 to AC-4.4: (newest, installed, the record, the minimum age, today, the decision).
DECISION_CASES = (
    pytest.param(
        INSTALLED_TAG,
        INSTALLED_TAG,
        None,
        MINIMUM_AGE_DAYS,
        TODAY,
        current_record(tag=INSTALLED_TAG, installed=INSTALLED_TAG),
        id="newest-equal-to-installed",
    ),
    pytest.param(
        OLDER_TAG,
        INSTALLED_TAG,
        None,
        MINIMUM_AGE_DAYS,
        TODAY,
        current_record(tag=OLDER_TAG, installed=INSTALLED_TAG),
        id="newest-older-than-installed",
    ),
    *(
        pytest.param(
            INSTALLED_TAG,
            INSTALLED_TAG,
            record,
            MINIMUM_AGE_DAYS,
            TODAY,
            current_record(tag=INSTALLED_TAG, installed=INSTALLED_TAG),
            id=f"equal-beside-{ident}",
        )
        for ident, record in (
            ("in-progress", in_progress_record(tag=INSTALLED_TAG, waiting=True)),
            ("skipped", held_record(tag=INSTALLED_TAG, reason=REASON_SKIPPED)),
            ("hold", held_record(tag=INSTALLED_TAG, reason=REASON_HOLD)),
        )
    ),
    pytest.param(
        NEWER_TAG,
        NO_INSTALLED,
        None,
        MINIMUM_AGE_DAYS,
        TODAY,
        available_record(tag=NEWER_TAG, installed=NO_INSTALLED),
        id="no-installed-tag",
    ),
    pytest.param(NEWER_TAG, INSTALLED_TAG, None, MINIMUM_AGE_DAYS, TODAY, VALID_RECORD, id="newer-is-available"),
    *(
        pytest.param(NEWER_TAG, INSTALLED_TAG, record, MINIMUM_AGE_DAYS, TODAY, None, id=f"kept-{ident}")
        for ident, record in (
            ("in-progress", in_progress_record(tag=NEWER_TAG, waiting=True)),
            ("skipped", held_record(tag=NEWER_TAG, reason=REASON_SKIPPED)),
            ("hold", held_record(tag=NEWER_TAG, reason=REASON_HOLD)),
        )
    ),
    *(
        pytest.param(NEWER_TAG, INSTALLED_TAG, record, MINIMUM_AGE_DAYS, TODAY, VALID_RECORD, id=f"replaced-{ident}")
        for ident, record in (
            ("in-progress-for-an-older-tag", in_progress_record(tag=OLDER_TAG, waiting=True)),
            ("skipped-for-an-older-tag", held_record(tag=OLDER_TAG, reason=REASON_SKIPPED)),
            ("hold-for-an-older-tag", held_record(tag=OLDER_TAG, reason=REASON_HOLD)),
        )
    ),
    pytest.param(
        NEWER_TAG,
        INSTALLED_TAG,
        cooldown_record(tag=NEWER_TAG, installed=INSTALLED_TAG, until=PASSED_UNTIL),
        MINIMUM_AGE_DAYS,
        TODAY,
        VALID_RECORD,
        id="cooldown-recomputed-to-available",
    ),
    pytest.param(
        TODAY_TAG,
        INSTALLED_TAG,
        cooldown_record(tag=TODAY_TAG, installed=INSTALLED_TAG, until=WRONG_COOLDOWN_UNTIL),
        MINIMUM_AGE_DAYS,
        TODAY,
        cooldown_record(tag=TODAY_TAG, installed=INSTALLED_TAG, until=COOLDOWN_UNTIL),
        id="cooldown-recomputed-to-its-own-date",
    ),
    pytest.param(
        TODAY_TAG,
        INSTALLED_TAG,
        None,
        MINIMUM_AGE_DAYS,
        TODAY,
        cooldown_record(tag=TODAY_TAG, installed=INSTALLED_TAG, until=COOLDOWN_UNTIL),
        id="dated-today-held-for-two-days",
    ),
    pytest.param(
        TODAY_TAG,
        INSTALLED_TAG,
        None,
        MINIMUM_AGE_DAYS,
        TOMORROW,
        cooldown_record(tag=TODAY_TAG, installed=INSTALLED_TAG, until=COOLDOWN_UNTIL),
        id="the-day-before-the-age-is-reached",
    ),
    pytest.param(
        TODAY_TAG,
        INSTALLED_TAG,
        None,
        MINIMUM_AGE_DAYS,
        AGE_REACHED,
        available_record(tag=TODAY_TAG, installed=INSTALLED_TAG),
        id="the-day-the-age-is-reached",
    ),
    pytest.param(
        TODAY_TAG,
        INSTALLED_TAG,
        None,
        0,
        TODAY,
        available_record(tag=TODAY_TAG, installed=INSTALLED_TAG),
        id="dated-today-with-no-minimum-age",
    ),
    pytest.param(OVERFLOW_TAG, INSTALLED_TAG, None, MINIMUM_AGE_DAYS, TODAY, DECISION_REFUSED, id="date-overflow"),
)

#: AC-4.2: (`.claude/FRAMEWORK_COMMIT`'s text or None, `.kiro/FRAMEWORK_COMMIT`'s, the installed tag).
INSTALLED_TAG_CASES = (
    pytest.param(marker_line(tag=INSTALLED_TAG), None, INSTALLED_TAG, id="claude-marker-only"),
    pytest.param(None, marker_line(tag=NEWER_TAG), NEWER_TAG, id="kiro-marker-only"),
    pytest.param(marker_line(tag=NEWER_TAG), marker_line(tag=INSTALLED_TAG), NEWER_TAG, id="both-claude-greater"),
    pytest.param(marker_line(tag=INSTALLED_TAG), marker_line(tag=NEWER_TAG), NEWER_TAG, id="both-kiro-greater"),
    pytest.param(
        marker_line(tag=COUNTER_TWO_TAG), marker_line(tag=COUNTER_TEN_TAG), COUNTER_TEN_TAG, id="greater-by-integer"
    ),
    pytest.param(marker_line(tag=LATEST_TAG_NAME), None, NO_INSTALLED, id="no-release-tag-in-the-third-field"),
    pytest.param(marker_line(tag=INVALID_DATE_TAG), None, NO_INSTALLED, id="no-calendar-date-in-the-third-field"),
    pytest.param(TWO_FIELD_MARKER, None, NO_INSTALLED, id="no-third-field"),
    pytest.param(marker_line(tag=LATEST_TAG_NAME), marker_line(tag=INSTALLED_TAG), INSTALLED_TAG, id="one-holds-a-tag"),
    pytest.param(
        marker_line(tag=INSTALLED_TAG) + marker_line(tag=NEWER_TAG), None, INSTALLED_TAG, id="the-first-line-only"
    ),
    pytest.param(None, None, NO_INSTALLED, id="neither-marker"),
)

#: AC-4.5: (the tag listed, the marker's tag, the record of the update steps kept by a listing or None, the record a
#: fresh stamp answers from, the exit status, the line).
STATE_CASES = (
    pytest.param(
        INSTALLED_TAG,
        INSTALLED_TAG,
        None,
        current_record(tag=INSTALLED_TAG, installed=INSTALLED_TAG),
        EXIT_CURRENT,
        LINE_CURRENT_INSTALLED,
        id="current",
    ),
    pytest.param(NEWER_TAG, INSTALLED_TAG, None, VALID_RECORD, EXIT_AVAILABLE, LINE_AVAILABLE_NEWER, id="available"),
    pytest.param(
        NEWER_TAG,
        None,
        None,
        available_record(tag=NEWER_TAG, installed=NO_INSTALLED),
        EXIT_AVAILABLE,
        LINE_AVAILABLE_NO_INSTALLED,
        id="available-with-no-installed-tag",
    ),
    pytest.param(
        TODAY_TAG,
        INSTALLED_TAG,
        None,
        cooldown_record(tag=TODAY_TAG, installed=INSTALLED_TAG, until=COOLDOWN_UNTIL),
        EXIT_HELD,
        LINE_COOLDOWN_TODAY,
        id="held-cooldown",
    ),
    *(
        pytest.param(NEWER_TAG, INSTALLED_TAG, record, record, EXIT_HELD, line, id=ident)
        for ident, record, line in (
            ("in-progress-waiting", in_progress_record(tag=NEWER_TAG, waiting=True), LINE_IN_PROGRESS_NEWER),
            ("in-progress", in_progress_record(tag=NEWER_TAG, waiting=False), LINE_IN_PROGRESS_NEWER),
            ("held-skipped", held_record(tag=NEWER_TAG, reason=REASON_SKIPPED), LINE_SKIPPED_NEWER),
            ("held-hold", held_record(tag=NEWER_TAG, reason=REASON_HOLD), LINE_HOLD_NEWER),
        )
    ),
)

#: AC-7.2, AC-7.3: (the clone's `origin`, what `update.source_url` stores).
STORED_URL_CASES = (
    pytest.param(URL_HTTPS_TOKEN, URL_HTTPS, id="https-user-and-password"),
    pytest.param(URL_HTTPS_UPPER_TOKEN, URL_HTTPS_UPPER, id="https-in-capitals"),
    pytest.param(URL_FTP_TOKEN, URL_FTP, id="ftp-user-and-password"),
    pytest.param(URL_FTPS_TOKEN, URL_FTPS, id="ftps-user-and-password"),
    pytest.param(URL_HTTP_USER, URL_HTTP, id="http-user"),
    pytest.param(URL_AT_IN_PASSWORD, URL_AT_IN_PATH, id="at-signs-in-the-password-and-the-path"),
    pytest.param(URL_SSH, URL_SSH, id="ssh-unchanged"),
    pytest.param(URL_SCP, URL_SCP, id="scp-like-unchanged"),
    pytest.param(URL_HTTPS, URL_HTTPS, id="https-without-user-information-unchanged"),
    pytest.param(URL_AT_IN_QUERY, URL_AT_IN_QUERY, id="at-sign-in-the-query-unchanged"),
    pytest.param(URL_AT_IN_FRAGMENT, URL_AT_IN_FRAGMENT, id="at-sign-in-the-fragment-unchanged"),
    pytest.param(URL_RELATIVE_PATH, URL_RELATIVE_PATH, id="relative-local-path-unchanged"),
    pytest.param(URL_ABSOLUTE_PATH, URL_ABSOLUTE_PATH, id="absolute-local-path-unchanged"),
)

#: AC-7.2: the host every URL of this module names; no output of a failed `record-source` holds it.
URL_HOST = "example.invalid"
#: AC-7.2: what a `get-url` that exits 0 prints without naming a URL in UTF-8.
NOT_UTF8_URL_BYTES = (
    URL_HTTPS_TOKEN.encode(encoding=TEXT_ENCODING) + NOT_UTF8_BYTE + LINE_FEED.encode(encoding=TEXT_ENCODING)
)
NO_OUTPUT_BYTES = b""
EMPTY_LINE_BYTES = LINE_FEED.encode(encoding=TEXT_ENCODING)
WHITESPACE_ONLY_BYTES = b" \t \n"
#: AC-7.2: (id, the scripted answer of `git -C <framework> remote get-url origin`), each a failure of that step.
GET_URL_FAILURES: Tuple[Tuple[str, Answer], ...] = (
    ("get-url-times-out", Answer(raises=get_url_timeout_expired)),
    ("get-url-cannot-start", Answer(raises=start_failure)),
    ("get-url-prints-text-that-is-not-utf-8", Answer(stdout=NOT_UTF8_URL_BYTES)),
    ("get-url-prints-nothing", Answer(stdout=NO_OUTPUT_BYTES)),
    ("get-url-prints-an-empty-line", Answer(stdout=EMPTY_LINE_BYTES)),
    ("get-url-prints-whitespace-only", Answer(stdout=WHITESPACE_ONLY_BYTES)),
)
GET_URL_FAILURE_CASES = tuple(pytest.param(answer, id=ident) for ident, answer in GET_URL_FAILURES)
#: AC-7.2: the project's `config/framework.json` before `record-source`: these bytes, or no file.
RECORD_SOURCE_SETTINGS_CASES = (
    pytest.param(settings_bytes(update={MEMBER_MODE: MODE_ASK}), id="beside-a-settings-file"),
    pytest.param(None, id="with-no-settings-file"),
)


# --- AC-1.3 to AC-1.5: off, not configured and refused ----------------------------------------------------------------


@pytest.mark.parametrize(argnames=("settings", "exit_status", "line"), argvalues=OFF_AND_EMPTY_CASES)
def test_off_and_an_empty_url_start_nothing_and_write_nothing(
    settings: Optional[bytes],
    exit_status: int,
    line: str,
    repos: Repositories,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-1.3, AC-1.4: mode `off` returns 13 whatever else is set, an empty URL 14; neither starts a process or writes
    a file, the lock file included, and each prints its one line."""
    check = load_check(names=(NAME_RUN_CHECK,))
    project = repos.project(settings=settings)
    base = repos.base.resolve()
    before = snapshot(root=base)
    capsys.readouterr()
    with recording_processes() as record:
        code = call_check(check=check, root=project)
    assert code == exit_status
    assert_one_line(out=capsys.readouterr().out, line=line)
    assert record.started() == [], f"the call started {record.started()}"
    assert changed_paths(before=before, after=snapshot(root=base)) == []


@pytest.mark.parametrize(argnames=("settings", "named", "hidden"), argvalues=REFUSED_CASES)
def test_refused_settings_and_urls_exit_1_before_any_git_call(
    settings: bytes,
    named: str,
    hidden: Optional[str],
    repos: Repositories,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.5: a broken settings file, a negative interval or minimum age, and a URL that could become an option, name
    a `<transport>::` helper or carry user information exit 1 naming the file or the key, never the URL, before any
    process starts and with no file written; nothing is printed on standard output."""
    check = load_check(names=(NAME_MAIN,))
    caplog.set_level(level=logging.DEBUG)
    project = repos.project(settings=settings)
    base = repos.base.resolve()
    before = snapshot(root=base)
    capsys.readouterr()
    with recording_processes() as record:
        code = call_main(check=check, root=project, argv=[], monkeypatch=monkeypatch)
    out, err = streams_and_log(capsys=capsys, caplog=caplog)
    assert code == EXIT_ERROR, err
    assert named in err, f"standard error does not name {named}: {err}"
    assert out == NO_OUTPUT
    assert TOKEN_FRAGMENT not in out + err, f"the output holds the credential: {out}{err}"
    assert hidden is None or hidden not in out + err, f"the refusal quotes the URL: {err}"
    assert record.started() == [], f"the refused call started {record.started()}"
    assert changed_paths(before=before, after=snapshot(root=base)) == []


@pytest.mark.parametrize(argnames="url", argvalues=ACCEPTED_URLS)
def test_urls_without_http_user_information_are_listed(url: str, repos: Repositories) -> None:
    """AC-1.5: with a stale stamp, an `https://` URL without user information, an `ssh://` URL with a user and a
    scp-like URL are not refused: exactly one `ls-remote` names each."""
    check = load_check(names=(NAME_RUN_CHECK,))
    project = repos.project(settings=update_settings(overrides={MEMBER_SOURCE_URL: url}))
    write_stamp(common=repos.common(project=project), text=STALE_STAMP)
    with recording_processes(answers={LS_REMOTE: listing_answer(tags=(INSTALLED_TAG,))}) as record:
        code = call_check(check=check, root=project)
    listings = record.listings()
    assert len(listings) == 1, [run.argv for run in listings]
    assert listings[0].argv[-2] == url, listings[0].argv
    assert code == EXIT_CURRENT


# --- AC-2.1: the offset ---------------------------------------------------------------------------------------------


def test_the_offset_is_stable_and_within_the_hour(tmp_path: Path) -> None:
    """AC-2.1: for any host name the offset lies in [0, one hour), is the same on every call and is design D4's
    formula; two interpreters under different hash seeds compute the same offset for one host name."""
    check = load_check(names=(NAME_MACHINE_OFFSET,))

    @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(host_name=HOST_NAMES)
    def the_offset_property(host_name: str) -> None:
        first = check.machine_offset_seconds(host_name=host_name)
        second = check.machine_offset_seconds(host_name=host_name)
        assert isinstance(first, int) and not isinstance(first, bool), repr(first)
        assert 0 <= first < OFFSET_SPAN_SECONDS, first
        assert first == second
        assert first == expected_offset(host_name=host_name)

    the_offset_property()
    answers: List[Tuple[int, int]] = []
    for seed in HASH_SEEDS:
        completed = run_bounded(
            argv=[sys.executable, COMMAND_FLAG, OFFSET_PROBE, str(SCRIPT), HOST_NAME],
            cwd=tmp_path,
            extra_env={HASH_SEED_VARIABLE: seed},
        )
        assert completed.returncode == GIT_SUCCESS, describe(completed=completed)
        offset_text, hash_text = completed.stdout.split()
        answers.append((int(offset_text), int(hash_text)))
    assert {offset for offset, _ in answers} == {expected_offset(host_name=HOST_NAME)}, answers
    assert len({hashed for _, hashed in answers}) == len(HASH_SEEDS), f"the seeds left hash() unchanged: {answers}"


def test_main_passes_this_hosts_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.1: `main([])` passes `socket.gethostname()` as `host_name`, the working directory as `root` and the current
    UTC time as `now`, and returns what `run_check` returns."""
    check = load_check(names=(NAME_MAIN, NAME_RUN_CHECK))
    calls: List[Dict[str, Any]] = []

    def recording_run_check(**kwargs: Any) -> int:
        calls.append(kwargs)
        return EXIT_AVAILABLE

    monkeypatch.setattr(target=socket, name=ATTRIBUTE_GETHOSTNAME, value=stub_host_name)
    monkeypatch.setattr(target=check, name=NAME_RUN_CHECK, value=recording_run_check)
    before = datetime.now(tz=timezone.utc)
    code = call_main(check=check, root=tmp_path, argv=[], monkeypatch=monkeypatch)
    after = datetime.now(tz=timezone.utc)
    assert code == EXIT_AVAILABLE
    assert len(calls) == 1, calls
    call = calls[0]
    assert call.get(KWARG_HOST_NAME) == STUB_HOST_NAME, call
    assert Path(call[KWARG_ROOT]).resolve() == tmp_path.resolve(), call
    now = call[KWARG_NOW]
    assert isinstance(now, datetime) and now.utcoffset() == timedelta(0), repr(now)
    assert before <= now <= after, (before, now, after)


# --- AC-2.2 to AC-2.5: the throttle and the lock ----------------------------------------------------------------------


@pytest.mark.parametrize(argnames=("stamp", "record", "exit_status", "line", "lists"), argvalues=FRESH_CASES)
def test_a_fresh_stamp_and_a_valid_record_answer_without_listing(
    stamp: str,
    record: Dict[str, object],
    exit_status: int,
    line: str,
    lists: bool,
    repos: Repositories,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-2.2: a stamp not after `now` and less than the threshold before it, beside a valid record, answers with the
    status decided from the record, starts no process but `git rev-parse --git-common-dir` and writes nothing; at the
    threshold the listing runs."""
    check = load_check(names=(NAME_RUN_CHECK, NAME_STAMP_IS_FRESH, NAME_READ_RECORD))
    project = repos.project()
    common = repos.common(project=project)
    write_stamp(common=common, text=stamp)
    write_record(common=common, record=record)
    assert check.stamp_is_fresh(stamp=stamp, now=NOW, threshold_seconds=THRESHOLD_SECONDS) is not lists
    assert check.read_record(path=common / RESULT_FILENAME) is not None
    base = repos.base.resolve()
    before = snapshot(root=base)
    capsys.readouterr()
    with recording_processes(answers={LS_REMOTE: listing_answer(tags=(NEWER_TAG,))}) as processes:
        code = call_check(check=check, root=project)
    assert code == exit_status
    if lists:
        assert len(processes.listings()) == 1, processes.started()
        assert_one_line(out=capsys.readouterr().out, line=line.format(source=SOURCE_LISTED))
        return
    assert_one_line(out=capsys.readouterr().out, line=line.format(source=recorded_source(stamp=stamp)))
    assert processes.listings() == []
    assert_only_rev_parse(record=processes)
    assert changed_paths(before=before, after=snapshot(root=base)) == []


@pytest.mark.parametrize(
    argnames=("stamp", "result", "fresh", "valid", "nested"),
    argvalues=STALE_CASES,
)
def test_what_makes_the_stamp_stale(
    stamp: Optional[str],
    result: Optional[bytes],
    fresh: Optional[bool],
    valid: bool,
    nested: bool,
    repos: Repositories,
) -> None:
    """AC-2.3: a missing, unparseable or later stamp, and a missing, undecodable, unparseable or invalid result file,
    a `held` `cooldown` record whose `until` is not a string or no `YYYY-MM-DD` calendar date included, each make the
    listing run."""
    check = load_check(names=(NAME_RUN_CHECK, NAME_STAMP_IS_FRESH, NAME_READ_RECORD))
    if nested:
        assert result is not None
        with pytest.raises(expected_exception=RecursionError):
            json.loads(s=result.decode(encoding=TEXT_ENCODING))
    project = repos.project()
    common = repos.common(project=project)
    if stamp is not None:
        write_stamp(common=common, text=stamp)
        assert check.stamp_is_fresh(stamp=stamp, now=NOW, threshold_seconds=THRESHOLD_SECONDS) is fresh
    if result is not None:
        write_bytes(path=common / RESULT_FILENAME, data=result)
    assert (check.read_record(path=common / RESULT_FILENAME) is not None) is valid
    with recording_processes(answers={LS_REMOTE: listing_answer(tags=(NEWER_TAG,))}) as processes:
        code = call_check(check=check, root=project)
    assert len(processes.listings()) == 1, processes.started()
    assert code == EXIT_AVAILABLE


def test_a_held_lock_returns_busy_at_once(repos: Repositories, capsys: pytest.CaptureFixture[str]) -> None:
    """AC-2.4: with the stamp stale and the lock file held elsewhere, the call returns 12 at once, prints the busy
    line, starts no listing and writes nothing."""
    check = load_check(names=(NAME_RUN_CHECK, NAME_SEMAPHORE_MODULE))
    semaphore = check.suite_semaphore
    require(module=semaphore, names=(NAME_TRY_LOCK, NAME_UNLOCK))
    project = repos.project()
    common = repos.common(project=project)
    base = repos.base.resolve()
    with held_lock(semaphore=semaphore, common=common):
        before = snapshot(root=base)
        capsys.readouterr()
        with recording_processes() as processes:
            started = time.monotonic()
            code = call_check(check=check, root=project)
            elapsed = time.monotonic() - started
        after = snapshot(root=base)
    assert code == EXIT_BUSY
    assert elapsed < BUSY_BOUND_SECONDS, f"the busy answer took {elapsed:.1f}s"
    assert_one_line(out=capsys.readouterr().out, line=LINE_BUSY)
    assert processes.listings() == []
    assert changed_paths(before=before, after=after) == []


def test_the_stamp_is_judged_again_under_the_lock(
    repos: Repositories, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.5: a stamp made fresh by another check between the first judgement and the lock answers from the record
    without listing; the lock is free after that call, after a listing and after each failed listing."""
    check = load_check(names=(NAME_RUN_CHECK, NAME_MAIN, NAME_SEMAPHORE_MODULE))
    semaphore = check.suite_semaphore
    require(module=semaphore, names=(NAME_TRY_LOCK, NAME_UNLOCK))
    project = repos.project()
    common = repos.common(project=project)
    write_stamp(common=common, text=STALE_STAMP)
    write_record(common=common, record=VALID_RECORD)
    real_try_lock = semaphore.try_lock
    raced: List[int] = []

    def racing_try_lock(*, fd: int) -> bool:
        raced.append(fd)
        write_stamp(common=common, text=FRESH_STAMP)
        return bool(real_try_lock(fd=fd))

    capsys.readouterr()
    with pytest.MonkeyPatch.context() as patch, recording_processes() as processes:
        patch.setattr(target=semaphore, name=NAME_TRY_LOCK, value=racing_try_lock)
        code = call_check(check=check, root=project)
    assert len(raced) == 1, "the call took no lock, or took it more than once"
    assert code == EXIT_AVAILABLE
    assert_one_line(
        out=capsys.readouterr().out, line=LINE_AVAILABLE_NEWER.format(source=recorded_source(stamp=FRESH_STAMP))
    )
    assert processes.listings() == []
    assert stamp_lines(common=common) == [FRESH_STAMP]
    assert read_json(path=common / RESULT_FILENAME) == VALID_RECORD
    assert_lock_free(semaphore=semaphore, common=common, after="the call judged under the lock")
    write_stamp(common=common, text=STALE_STAMP)
    with recording_processes(answers={LS_REMOTE: listing_answer(tags=(INSTALLED_TAG,))}) as listed:
        assert call_check(check=check, root=project) == EXIT_CURRENT
    assert len(listed.listings()) == 1
    assert_lock_free(semaphore=semaphore, common=common, after="a listing")
    for ident, answer, _ in LISTING_FAILURES:
        write_stamp(common=common, text=STALE_STAMP)
        with recording_processes(answers={LS_REMOTE: answer}):
            code = call_main(check=check, root=project, argv=[], monkeypatch=monkeypatch)
        assert code == EXIT_ERROR, ident
        assert_lock_free(semaphore=semaphore, common=common, after=f"a failed listing ({ident})")


# --- AC-3.1 to AC-3.5: the listing and the writes ---------------------------------------------------------------------


def test_one_credential_free_listing(repos: Repositories, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.1: each stale call runs exactly one `ls-remote` with design D5's argv, no input, both streams to files, the
    accessor's bound and `isolated_git_env()` without an askpass and with `GIT_TERMINAL_PROMPT` `0`."""
    check = load_check(names=(NAME_RUN_CHECK, NAME_SETTINGS_MODULE))
    settings_module = check.framework_settings
    require(module=settings_module, names=(NAME_ISOLATED_GIT_ENV, NAME_GIT_TIMEOUT))
    sentinel = {
        **settings_module.isolated_git_env(),
        SENTINEL_VARIABLE: SENTINEL_VALUE,
        **dict.fromkeys(ASKPASS_VARIABLES, ASKPASS_PROGRAM),
    }
    expected_env = {name: value for name, value in sentinel.items() if name not in ASKPASS_VARIABLES}
    expected_env[TERMINAL_PROMPT_VARIABLE] = TERMINAL_PROMPT_OFF

    def sentinel_env() -> Dict[str, str]:
        return dict(sentinel)

    monkeypatch.setattr(target=settings_module, name=NAME_ISOLATED_GIT_ENV, value=sentinel_env)
    project = repos.project()
    common = repos.common(project=project)
    for call in range(STALE_CALLS):
        (common / STAMP_FILENAME).unlink(missing_ok=True)
        with recording_processes(answers={LS_REMOTE: listing_answer(tags=(INSTALLED_TAG, NEWER_TAG))}) as processes:
            code = call_check(check=check, root=project)
        assert code == EXIT_AVAILABLE, f"stale call {call}"
        listings = processes.listings()
        assert len(listings) == 1, f"stale call {call}: {[run.argv for run in listings]}"
        assert_credential_free_listing(
            run=listings[0], project=project, env=expected_env, timeout=settings_module.GIT_TIMEOUT_SECONDS
        )


def test_the_check_fetches_nothing_and_reads_no_credential(
    repos: Repositories, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.2: beside `config/gitlab.json` with a token type and `credentials/gitlab-pat.txt`, a listing, a throttled
    call, a failed listing and `record-source` run no fetch, pull, push or update-ref and open nothing under
    `credentials/`; every file the check creates or changes lies in the shared git directory."""
    check = load_check(names=(NAME_RUN_CHECK, NAME_MAIN, NAME_RECORD_SOURCE))
    project = repos.project()
    write_bytes(path=project / GITLAB_FILE, data=json_bytes(document={MEMBER_TOKEN_TYPE: TOKEN_TYPE_BEARER}))
    write_bytes(path=project / TOKEN_FILE, data=f"{FAKE_GITLAB_TOKEN}{LINE_FEED}".encode(encoding=TEXT_ENCODING))
    common = repos.common(project=project)
    framework = repos.clone_with_origin(name=FRAMEWORK_DIR_NAME, url=URL_HTTPS)
    base = repos.base.resolve()
    before = snapshot(root=base)
    listing = {LS_REMOTE: listing_answer(tags=(NEWER_TAG,))}
    failure = {LS_REMOTE: Answer(returncode=GIT_FATAL, stderr=GIT_STDERR_BYTES)}
    with recording_opens() as opens:
        with recording_processes(answers=listing) as listed:
            assert call_check(check=check, root=project) == EXIT_AVAILABLE
            assert call_check(check=check, root=project) == EXIT_AVAILABLE
        (common / STAMP_FILENAME).unlink()
        with recording_processes(answers=failure) as failed:
            assert call_main(check=check, root=project, argv=[], monkeypatch=monkeypatch) == EXIT_ERROR
    after = snapshot(root=base)
    with recording_opens() as source_opens, recording_processes() as recorded:
        assert check.record_source(root=project, framework=framework) == EXIT_RECORDED
    capsys.readouterr()
    for record in (listed, failed, recorded):
        assert record.forbidden == [], record.forbidden
        assert [argv for argv in record.started() if FORBIDDEN_GIT_COMMANDS.intersection(argv)] == []
    credentials = project / CREDENTIALS_DIR
    assert opens.under(directory=credentials) == [], "the check opened a credential"
    assert source_opens.under(directory=credentials) == [], "record-source opened a credential"
    common_key = common.relative_to(base).as_posix()
    outside = [
        key
        for key in changed_paths(before=before, after=after)
        if key != common_key and not key.startswith(f"{common_key}/")
    ]
    assert outside == [], f"the check wrote outside the shared git directory: {outside}"


def test_release_tags_order_as_integer_tuples_like_hooklib(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.3: a name is a release tag when it fully matches and holds a calendar date; its key is (year, month, day,
    N) as integers, so tags order as integer tuples; on every such name the key agrees with `hooklib.release_tag_key`,
    and `tag_date` is its date."""
    check = load_check(names=(NAME_RELEASE_TAG_KEY, NAME_TAG_DATE))
    hooklib = load_hooklib(monkeypatch=monkeypatch)
    require(module=hooklib, names=(NAME_RELEASE_TAG_KEY,))

    @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(components=TAG_COMPONENTS)
    def the_key_property(components: Tuple[int, int, int, Optional[int]]) -> None:
        tag = tag_of(components=components)
        key = check.release_tag_key(tag=tag)
        expected_date = date_of(components=components)
        if expected_date is None:
            assert key is None, f"{tag} holds no calendar date, yet its key is {key}"
            return
        assert key == tuple_of(components=components), tag
        assert key == hooklib.release_tag_key(tag=tag), tag
        assert check.tag_date(tag=tag) == expected_date, tag

    @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(many=st.lists(elements=TAG_COMPONENTS, max_size=TAG_LIST_MAX_SIZE))
    def the_order_property(many: List[Tuple[int, int, int, Optional[int]]]) -> None:
        dated = [components for components in many if date_of(components=components) is not None]
        by_key = sorted(dated, key=lambda components: check.release_tag_key(tag=tag_of(components=components)))
        by_tuple = sorted(dated, key=lambda components: tuple_of(components=components))
        assert [tag_of(components=c) for c in by_key] == [tag_of(components=c) for c in by_tuple]

    @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(name=TAG_LIKE_NAMES)
    def the_agreement_property(name: str) -> None:
        ours = check.release_tag_key(tag=name)
        theirs = hooklib.release_tag_key(tag=name)
        if theirs is None or calendar_date(year=theirs[0], month=theirs[1], day=theirs[2]) is None:
            assert ours is None, f"{name!r}: {ours}"
        else:
            assert ours == theirs, f"{name!r}: {ours} against hooklib's {theirs}"

    the_key_property()
    the_order_property()
    the_agreement_property()
    assert check.release_tag_key(tag=INVALID_DATE_TAG) is None
    assert check.release_tag_key(tag=UNPADDED_TAG) is None
    assert check.release_tag_key(tag=LATEST_TAG_NAME) is None
    assert check.release_tag_key(tag=COUNTER_TEN_TAG) > check.release_tag_key(tag=COUNTER_TWO_TAG)


def test_the_newest_listed_release_tag() -> None:
    """AC-3.3: of a listing holding `latest`, an unpadded name, `.2` and `.10` counters, a `refs/heads/` line, a peeled
    name, a day that does not exist and a name with a byte that is not UTF-8, the newest is the `.10` tag; a listing
    with no release tag is an error."""
    check = load_check(names=(NAME_NEWEST_TAG, NAME_ERROR))
    assert check.newest_tag(listing=NEWEST_LISTING) == COUNTER_TEN_TAG
    for listing in (b"", NO_RELEASE_TAG_LISTING):
        with pytest.raises(expected_exception=check.UpdateCheckError):
            check.newest_tag(listing=listing)


@pytest.mark.parametrize(argnames=("answer", "named"), argvalues=LISTING_FAILURE_CASES)
def test_a_failed_listing_writes_nothing(
    answer: Answer,
    named: Optional[str],
    repos: Repositories,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.4: an exit of 128, a timeout, a listing that cannot start and a listing with no release tag each exit 1,
    print nothing on standard output and leave the stamp and the result file as they were."""
    check = load_check(names=(NAME_MAIN,))
    caplog.set_level(level=logging.DEBUG)
    project = repos.project()
    common = repos.common(project=project)
    write_stamp(common=common, text=STALE_STAMP)
    write_record(common=common, record=current_record(tag=INSTALLED_TAG, installed=INSTALLED_TAG))
    before = without_lock(files=snapshot(root=common))
    capsys.readouterr()
    with recording_processes(answers={LS_REMOTE: answer}) as processes:
        code = call_main(check=check, root=project, argv=[], monkeypatch=monkeypatch)
    out, err = streams_and_log(capsys=capsys, caplog=caplog)
    assert code == EXIT_ERROR, err
    assert len(processes.listings()) == 1, processes.started()
    assert out == NO_OUTPUT
    assert named is None or named in err, f"standard error does not name {named!r}: {err}"
    assert changed_paths(before=before, after=without_lock(files=snapshot(root=common))) == []


def test_the_result_then_the_stamp_are_replaced_atomically(
    repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.5: after a listing the result file and then the stamp are each replaced from a temporary file beside them,
    the stamp holding `now`, and no temporary file remains; a refused replace is retried; a result file that cannot be
    replaced exits 1 and leaves the stamp as it was."""
    check = load_check(names=(NAME_RUN_CHECK, NAME_MAIN))
    answers = {LS_REMOTE: listing_answer(tags=(NEWER_TAG,))}
    expected_names = [RESULT_FILENAME, STAMP_FILENAME]

    project = repos.project()
    common = repos.common(project=project)
    with recording_processes(answers=answers), replacing(refuse=refuse_nothing) as replaces:
        assert call_check(check=check, root=project) == EXIT_AVAILABLE
    assert replaces.target_names() == expected_names, replaces.replaced
    for source, target in replaces.replaced:
        assert target.resolve().parent == common, target
        assert source.resolve().parent == common, f"{source} is not beside {target}"
        assert not source.exists(), f"{source} is left behind"
    assert stamp_lines(common=common) == [NOW_STAMP]
    assert read_json(path=common / RESULT_FILENAME) == VALID_RECORD
    assert leftover_temporary_files(directory=common) == []

    retried = repos.project(name=RETRIED_PROJECT_DIR_NAME)
    retried_common = repos.common(project=retried)
    with recording_processes(answers=answers), replacing(refuse=refuse_the_first) as refusals:
        assert call_check(check=check, root=retried) == EXIT_AVAILABLE
    assert [target.name for target in refusals.refused] == [RESULT_FILENAME], refusals.refused
    assert refusals.target_names() == expected_names, refusals.replaced
    assert stamp_lines(common=retried_common) == [NOW_STAMP]
    assert read_json(path=retried_common / RESULT_FILENAME) == VALID_RECORD
    assert leftover_temporary_files(directory=retried_common) == []

    refused = repos.project(name=REFUSED_PROJECT_DIR_NAME)
    refused_common = repos.common(project=refused)
    write_stamp(common=refused_common, text=STALE_STAMP)
    write_record(common=refused_common, record=current_record(tag=INSTALLED_TAG, installed=INSTALLED_TAG))
    before = without_lock(files=snapshot(root=refused_common))
    with recording_processes(answers=answers), replacing(refuse=refuse_the_result_file) as lasting:
        code = call_main(check=check, root=refused, argv=[], monkeypatch=monkeypatch)
    assert code == EXIT_ERROR
    assert lasting.refused, "no replace of the result file was attempted"
    assert STAMP_FILENAME not in lasting.target_names(), "the stamp was written after the result file failed"
    assert changed_paths(before=before, after=without_lock(files=snapshot(root=refused_common))) == []


# --- AC-4.1 to AC-4.5: the records, the decision and the lines --------------------------------------------------------


@pytest.mark.parametrize(argnames=("listed_tag", "marker_tag", "expected"), argvalues=EACH_RECORD_CASES)
def test_each_record_holds_exactly_its_members(
    listed_tag: Optional[str], marker_tag: Optional[str], expected: Dict[str, object], repos: Repositories
) -> None:
    """AC-4.1: each record the check writes is one JSON object, indented by two with a closing line feed, whose members
    are exactly those of its design D3 row; each record of the update steps is read back as written."""
    check = load_check(names=(NAME_RUN_CHECK, NAME_READ_RECORD))
    if listed_tag is None:
        path = repos.base / UPDATE_STEPS_RECORD_NAME
        write_bytes(path=path, data=json_bytes(document=expected))
        assert check.read_record(path=path) == expected
        return
    project = repos.project(claude_tag=marker_tag)
    common = repos.common(project=project)
    with recording_processes(answers={LS_REMOTE: listing_answer(tags=(listed_tag,))}):
        call_check(check=check, root=project)
    text = (common / RESULT_FILENAME).read_text(encoding=TEXT_ENCODING)
    written = json.loads(s=text)
    assert written == expected
    assert text == json.dumps(obj=written, indent=JSON_INDENT) + LINE_FEED, text
    assert check.read_record(path=common / RESULT_FILENAME) == expected


@pytest.mark.parametrize(
    argnames=("newest", "installed", "record", "minimum_age_days", "today", "expected"),
    argvalues=DECISION_CASES,
)
def test_the_decision(
    newest: str,
    installed: str,
    record: Optional[Dict[str, object]],
    minimum_age_days: int,
    today: date,
    expected: object,
) -> None:
    """AC-4.2 to AC-4.4: `current` when the newest tag is not newer than the installed one; a record of the update
    steps for the newest tag kept (None); otherwise `held` `cooldown` until the tag's date plus the minimum age, else
    `available`; a date past the calendar's end is refused naming the tag and the key."""
    check = load_check(names=(NAME_DECIDE, NAME_ERROR))
    given = copy.deepcopy(x=record)
    if expected == DECISION_REFUSED:
        with pytest.raises(expected_exception=check.UpdateCheckError) as caught:
            check.decide(
                newest=newest, installed=installed, record=given, minimum_age_days=minimum_age_days, today=today
            )
        message = error_text(error=caught.value)
        assert newest in message and KEY_MINIMUM_AGE in message, message
        return
    decided = check.decide(
        newest=newest, installed=installed, record=given, minimum_age_days=minimum_age_days, today=today
    )
    assert decided == expected
    assert given == record, "decide changed the record it was given"


@pytest.mark.parametrize(argnames=("claude_text", "kiro_text", "expected"), argvalues=INSTALLED_TAG_CASES)
def test_the_installed_tag_is_the_greater_marker_tag(
    claude_text: Optional[str], kiro_text: Optional[str], expected: str, tmp_path: Path
) -> None:
    """AC-4.2: the greater release tag of the first lines' third fields of `.claude/FRAMEWORK_COMMIT` and
    `.kiro/FRAMEWORK_COMMIT`, or "" when neither holds one."""
    check = load_check(names=(NAME_INSTALLED_TAG,))
    write_markers(root=tmp_path, claude_text=claude_text, kiro_text=kiro_text)
    assert check.installed_tag(root=tmp_path) == expected


@pytest.mark.parametrize(argnames="source", argvalues=SOURCES)
@pytest.mark.parametrize(
    argnames=("listed_tag", "marker_tag", "kept", "record", "exit_status", "line"),
    argvalues=STATE_CASES,
)
def test_each_state_has_its_line_and_exit_status(
    listed_tag: str,
    marker_tag: Optional[str],
    kept: Optional[Dict[str, object]],
    record: Dict[str, object],
    exit_status: int,
    line: str,
    source: str,
    repos: Repositories,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-4.5: 0 for `current`, 10 for `available`, 11 for `held` and `in-progress`, each with its one line, after a
    listing (`listed`) and from the record under a fresh stamp (`recorded <stamp>`)."""
    check = load_check(names=(NAME_RUN_CHECK, NAME_EXIT_STATUS))
    project = repos.project(claude_tag=marker_tag)
    common = repos.common(project=project)
    result = common / RESULT_FILENAME
    if source == SOURCE_LISTED:
        expected_source = SOURCE_LISTED
        answers = {LS_REMOTE: listing_answer(tags=(OLDER_TAG, listed_tag))}
        if kept is not None:
            write_record(common=common, record=kept)
    else:
        expected_source = recorded_source(stamp=FRESH_STAMP)
        answers = {}
        write_stamp(common=common, text=FRESH_STAMP)
        write_record(common=common, record=record)
    before = result.read_bytes() if result.exists() else None
    capsys.readouterr()
    with recording_processes(answers=answers) as processes:
        code = call_check(check=check, root=project)
    assert code == exit_status
    assert_one_line(out=capsys.readouterr().out, line=line.format(source=expected_source))
    assert len(processes.listings()) == (1 if source == SOURCE_LISTED else 0), processes.started()
    assert read_json(path=result) == record
    assert before is None or result.read_bytes() == before, "a kept or recorded result file was rewritten"
    assert check.exit_status(record=read_json(path=result)) == exit_status


# --- AC-7.2, AC-7.3: record-source ----------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames=("origin", "stored"), argvalues=STORED_URL_CASES)
def test_record_source_stores_the_url_without_user_information(
    origin: str,
    stored: str,
    repos: Repositories,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-7.2, AC-7.3: `record_source` reads `git -C <framework> remote get-url origin`, stores it in
    `update.source_url` with the user information of an HTTP or FTP URL removed and every other URL as it is, prints
    only `SOURCE_RECORDED_LINE` and returns 0; no output holds the credential."""
    check = load_check(names=(NAME_RECORD_SOURCE, NAME_STRIP))
    caplog.set_level(level=logging.DEBUG)
    assert check.strip_user_information(url=origin) == stored
    framework = repos.clone_with_origin(name=FRAMEWORK_DIR_NAME, url=origin)
    project = repos.base / PROJECT_DIR_NAME
    project.mkdir()
    capsys.readouterr()
    with recording_processes() as processes:
        code = check.record_source(root=project, framework=framework)
    out, err = streams_and_log(capsys=capsys, caplog=caplog)
    assert code == EXIT_RECORDED, err
    assert_one_line(out=out, line=SOURCE_RECORDED_LINE)
    assert TOKEN_FRAGMENT not in out + err, f"the output holds the credential: {out}{err}"
    assert stored_source_url(project=project) == stored
    reads = processes.git_runs(command=GET_URL)
    assert len(reads) == 1, processes.started()
    argv = reads[0].argv
    assert GIT_C_OPTION in argv and argv.index(GIT_C_OPTION) + 1 < len(argv), argv
    assert Path(argv[argv.index(GIT_C_OPTION) + 1]).resolve() == framework.resolve(), argv
    assert argv[-len(GET_URL_TAIL) :] == GET_URL_TAIL, argv


def test_a_failed_get_url_records_nothing(
    repos: Repositories,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-7.2: a `get-url` that exits 2 with the credential on both of its streams exits 1, writes no file, names
    `get-url` on standard error and holds the credential in no output; a usage error exits 2."""
    check = load_check(names=(NAME_MAIN, NAME_RECORD_SOURCE))
    caplog.set_level(level=logging.DEBUG)
    framework = repos.clone_with_origin(name=FRAMEWORK_DIR_NAME, url=URL_HTTPS_TOKEN)
    project = repos.project(settings=settings_bytes(update={MEMBER_MODE: MODE_ASK}))
    before = snapshot(root=project)
    failure = Answer(returncode=GIT_USAGE, stdout=LEAKING_URL_BYTES, stderr=LEAKING_URL_BYTES)
    capsys.readouterr()
    with recording_processes(answers={GET_URL: failure}) as processes:
        code = call_main(
            check=check,
            root=project,
            argv=[CMD_RECORD_SOURCE, OPTION_FRAMEWORK, str(framework)],
            monkeypatch=monkeypatch,
        )
    out, err = streams_and_log(capsys=capsys, caplog=caplog)
    assert code == EXIT_ERROR, err
    assert len(processes.git_runs(command=GET_URL)) == 1, processes.started()
    assert GET_URL in err, f"standard error does not name the step: {err}"
    assert TOKEN_FRAGMENT not in out + err, f"the output holds the credential: {out}{err}"
    assert out == NO_OUTPUT
    assert changed_paths(before=before, after=snapshot(root=project)) == []
    for argv in USAGE_ERRORS:
        assert call_main(check=check, root=project, argv=argv, monkeypatch=monkeypatch) == EXIT_USAGE, argv
    assert changed_paths(before=before, after=snapshot(root=project)) == []


@pytest.mark.parametrize(argnames="settings", argvalues=RECORD_SOURCE_SETTINGS_CASES)
@pytest.mark.parametrize(argnames="answer", argvalues=GET_URL_FAILURE_CASES)
def test_a_get_url_that_names_no_url_records_nothing(
    answer: Answer,
    settings: Optional[bytes],
    repos: Repositories,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-7.2: a `get-url` that times out, cannot start, prints text that is not UTF-8, or exits 0 printing nothing,
    an empty line or whitespace alone makes `record-source` exit 1 with `config/framework.json` as it was, the same
    bytes or still absent, and nothing else written; standard error names `get-url`, and no output holds a URL."""
    check = load_check(names=(NAME_MAIN, NAME_RECORD_SOURCE))
    caplog.set_level(level=logging.DEBUG)
    framework = repos.clone_with_origin(name=FRAMEWORK_DIR_NAME, url=URL_HTTPS_TOKEN)
    project = repos.project(settings=settings)
    settings_file = project / PROJECT_FILE
    before = snapshot(root=project)
    capsys.readouterr()
    with recording_processes(answers={GET_URL: answer}) as processes:
        code = call_main(
            check=check,
            root=project,
            argv=[CMD_RECORD_SOURCE, OPTION_FRAMEWORK, str(framework)],
            monkeypatch=monkeypatch,
        )
    out, err = streams_and_log(capsys=capsys, caplog=caplog)
    assert code == EXIT_ERROR, f"record-source returned {code!r} after a failed get-url: {out}{err}"
    assert len(processes.git_runs(command=GET_URL)) == 1, processes.started()
    assert out == NO_OUTPUT, f"record-source printed {out!r} after a failed get-url"
    assert GET_URL in err, f"standard error does not name the step: {err}"
    assert URL_HOST not in out + err, f"the output holds the URL: {out}{err}"
    if settings is None:
        assert not settings_file.exists(), f"{PROJECT_FILE} was written: {settings_file.read_bytes()!r}"
    else:
        assert settings_file.read_bytes() == settings, f"{PROJECT_FILE} changed: {settings_file.read_bytes()!r}"
    assert changed_paths(before=before, after=snapshot(root=project)) == []


def test_the_record_source_command_reads_the_named_clone(repos: Repositories) -> None:
    """AC-7.2, AC-7.3 (child process): `record-source --framework <clone>` from a project whose own `origin` differs
    stores the clone's `origin` without its user information, prints only `SOURCE_RECORDED_LINE` and exits 0."""
    assert SCRIPT.is_file(), MISSING_SCRIPT
    framework = repos.clone_with_origin(name=FRAMEWORK_DIR_NAME, url=URL_HTTPS_TOKEN)
    project = repos.clone_with_origin(name=PROJECT_DIR_NAME, url=URL_PROJECT_ORIGIN)
    completed = run_bounded(
        argv=[sys.executable, str(SCRIPT), CMD_RECORD_SOURCE, OPTION_FRAMEWORK, str(framework)], cwd=project
    )
    assert completed.returncode == EXIT_RECORDED, describe(completed=completed)
    assert completed.stdout.splitlines() == [SOURCE_RECORDED_LINE], describe(completed=completed)
    assert TOKEN_FRAGMENT not in completed.stdout + completed.stderr, describe(completed=completed)
    assert stored_source_url(project=project) == URL_HTTPS


# --- AC-4.1: the names hooklib gives the result file (design D7) ------------------------------------------------------
NAME_RESULT_FILENAME = "RESULT_FILENAME"
NAME_HOOKLIB_RESULT_FILENAME = "UPDATE_RESULT_FILENAME"
CHECK_FIELD_PREFIX = "FIELD_"
CHECK_STATE_PREFIX = "STATE_"
#: Each member and state name hooklib reads from the result file: its literal here, and the prefix of the check's
#: constants one of which must hold the same value.
HOOKLIB_RECORD_NAMES: Mapping[str, Tuple[str, str]] = MappingProxyType(
    {
        "UPDATE_FIELD_STATE": (FIELD_STATE, CHECK_FIELD_PREFIX),
        "UPDATE_FIELD_TAG": (FIELD_TAG, CHECK_FIELD_PREFIX),
        "UPDATE_FIELD_ISSUE": (FIELD_ISSUE, CHECK_FIELD_PREFIX),
        "UPDATE_FIELD_WAITING": (FIELD_WAITING, CHECK_FIELD_PREFIX),
        "UPDATE_STATE_AVAILABLE": (STATE_AVAILABLE, CHECK_STATE_PREFIX),
        "UPDATE_STATE_IN_PROGRESS": (STATE_IN_PROGRESS, CHECK_STATE_PREFIX),
    }
)


def test_the_hook_and_the_check_name_one_result_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-4.1: `hooklib.UPDATE_RESULT_FILENAME` is the check's `RESULT_FILENAME`, and each state and member name
    hooklib reads is the value of one of the check's `FIELD_*` or `STATE_*` constants (design D7), this module's
    literal in each case."""
    check = load_check(names=[NAME_RESULT_FILENAME])
    hooklib = load_hooklib(monkeypatch=monkeypatch)
    for name in (NAME_HOOKLIB_RESULT_FILENAME, *HOOKLIB_RECORD_NAMES):
        assert hasattr(hooklib, name), f"hooklib defines no {name} (design D7)"
    named = getattr(hooklib, NAME_HOOKLIB_RESULT_FILENAME)
    assert named == getattr(check, NAME_RESULT_FILENAME) == RESULT_FILENAME, (
        f"hooklib.{NAME_HOOKLIB_RESULT_FILENAME} is {named!r}; the check writes {RESULT_FILENAME!r}"
    )
    constants = vars(check)
    for name, (literal, prefix) in HOOKLIB_RECORD_NAMES.items():
        value = getattr(hooklib, name)
        holders = sorted(own for own, held in constants.items() if own.startswith(prefix) and held == value)
        assert value == literal, f"hooklib.{name} is {value!r}, not {literal!r}"
        assert holders, f"hooklib.{name} is {value!r}, which no {prefix}* constant of the check holds"


# --- UB-3 (#93 design D3): the public helpers the update steps reuse -------------------------------------------------
NAME_OPEN_LOCK = "open_lock"
NAME_RECORD_BYTES = "record_bytes"
NAME_LISTING_ENV = "listing_env"
NAME_URL_REFUSALS = "url_refusals"
NAME_RELEASE_TAGS = "release_tags"
NAME_MARKER_TEXT_TAG = "marker_text_tag"
#: #93 design D3: the six helpers given public names, each answering as its private form does today (DL-012).
PUBLIC_HELPER_NAMES: Tuple[str, ...] = (
    NAME_OPEN_LOCK,
    NAME_RECORD_BYTES,
    NAME_LISTING_ENV,
    NAME_URL_REFUSALS,
    NAME_RELEASE_TAGS,
    NAME_MARKER_TEXT_TAG,
)
LOCK_DIRECTORY_NAME = "lock"
MISSING_DIRECTORY_NAME = "no-such-directory"
MARKERS_DIRECTORY_PREFIX = "markers-"
#: What `open_lock` raises for a lock file it cannot open, before the operating system's reason.
LOCK_NOT_OPENED = f"{LOCK_FILENAME}: cannot be opened: "
TERMINAL_PROMPT_ON = "1"
CARRIAGE_RETURN = "\r"
#: `url_refusals`: the check's three URL refusals, its message literals.
REFUSAL_OPTION = "update.source_url: refused: it starts with '-', which git would read as an option"
REFUSAL_TRANSPORT = (
    "update.source_url: refused: it holds '::', the <transport>::<address> form with which git starts a remote helper"
)
REFUSAL_USER_INFORMATION = (
    "update.source_url: refused: it holds user information, which git would send as the credential; record the URL "
    "without it"
)
URL_OPTION_AND_TRANSPORT = "-ext::sh -c true"
URL_TRANSPORT_AND_USER_INFORMATION = "https://user:token@example.invalid/a::b"  # pragma: allowlist secret
#: `url_refusals`: (a URL, the refusals in the order the settings refusal lists them).
URL_REFUSAL_CASES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    (URL_HTTPS, ()),
    (URL_SSH, ()),
    (URL_SCP, ()),
    (URL_RELATIVE_PATH, ()),
    (URL_OPTION, (REFUSAL_OPTION,)),
    (URL_EXT, (REFUSAL_TRANSPORT,)),
    (URL_HTTPS_TOKEN, (REFUSAL_USER_INFORMATION,)),
    (URL_HTTP_USER, (REFUSAL_USER_INFORMATION,)),
    (URL_OPTION_AND_TRANSPORT, (REFUSAL_OPTION, REFUSAL_TRANSPORT)),
    (URL_TRANSPORT_AND_USER_INFORMATION, (REFUSAL_TRANSPORT, REFUSAL_USER_INFORMATION)),
)
#: `release_tags`: (a listing, its release tags in listing order); `newest_tag` returns the greatest of them.
RELEASE_TAGS_CASES: Tuple[Tuple[bytes, Tuple[str, ...]], ...] = (
    (NEWEST_LISTING, (COUNTER_TWO_TAG, COUNTER_TEN_TAG)),
    (listing_of(tags=(NEWER_TAG, OLDER_TAG, INSTALLED_TAG)), (NEWER_TAG, OLDER_TAG, INSTALLED_TAG)),
    (listing_of(tags=(INSTALLED_TAG,)) + NO_RELEASE_TAG_LISTING, (INSTALLED_TAG,)),
)
#: `marker_text_tag`: (a marker's text, the release tag in the third field of its first line, or "").
MARKER_TEXT_CASES: Tuple[Tuple[str, str], ...] = (
    (marker_line(tag=INSTALLED_TAG), INSTALLED_TAG),
    (marker_line(tag=COUNTER_TEN_TAG), COUNTER_TEN_TAG),
    (f"{MARKER_SHA} {MARKER_DATE} {NEWER_TAG} {LATEST_TAG_NAME}{LINE_FEED}", NEWER_TAG),
    (f"{MARKER_SHA} {MARKER_DATE} {NEWER_TAG}{CARRIAGE_RETURN}{LINE_FEED}", NEWER_TAG),
    (f"{MARKER_SHA} {MARKER_DATE} {NEWER_TAG}", NEWER_TAG),
    (marker_line(tag=INSTALLED_TAG) + marker_line(tag=NEWER_TAG), INSTALLED_TAG),
    (marker_line(tag=LATEST_TAG_NAME), NO_INSTALLED),
    (marker_line(tag=INVALID_DATE_TAG), NO_INSTALLED),
    (TWO_FIELD_MARKER, NO_INSTALLED),
    (LINE_FEED + marker_line(tag=NEWER_TAG), NO_INSTALLED),
    (NO_OUTPUT, NO_INSTALLED),
)
#: `record_bytes`: a record of each row of design D3, the check's and the update steps'.
RECORD_BYTES_CASES: Tuple[Dict[str, object], ...] = (
    in_progress_record(tag=NEWER_TAG, waiting=True),
    in_progress_record(tag=NEWER_TAG, waiting=False),
    held_record(tag=NEWER_TAG, reason=REASON_SKIPPED),
    held_record(tag=NEWER_TAG, reason=REASON_HOLD),
    VALID_RECORD,
    current_record(tag=INSTALLED_TAG, installed=NO_INSTALLED),
    cooldown_record(tag=TODAY_TAG, installed=INSTALLED_TAG, until=COOLDOWN_UNTIL),
)


def assert_open_lock_answers(*, check: ModuleType, directory: Path) -> None:
    """`open_lock` as `_open_lock`: a descriptor of the lock file, created where none was, that takes the free lock in
    one non-blocking attempt while a second descriptor of it cannot; a file it cannot open raises naming the file."""
    semaphore = check.suite_semaphore
    require(module=semaphore, names=(NAME_TRY_LOCK, NAME_UNLOCK))
    directory.mkdir(parents=True)
    path = directory / LOCK_FILENAME
    first = check.open_lock(path=path)
    assert isinstance(first, int) and not isinstance(first, bool), f"open_lock returned {first!r}, no descriptor"
    try:
        assert path.is_file(), f"open_lock did not create {path}"
        assert semaphore.try_lock(fd=first), "the descriptor open_lock returned does not take the free lock"
        second = check.open_lock(path=path)
        try:
            assert not semaphore.try_lock(fd=second), "a second descriptor took the lock the first one holds"
        finally:
            semaphore.unlock(fd=second)
            os.close(fd=second)
    finally:
        semaphore.unlock(fd=first)
        os.close(fd=first)
    with pytest.raises(expected_exception=check.UpdateCheckError) as caught:
        check.open_lock(path=directory / MISSING_DIRECTORY_NAME / LOCK_FILENAME)
    assert str(caught.value).startswith(LOCK_NOT_OPENED), error_text(error=caught.value)


def assert_record_bytes_answer(*, check: ModuleType, directory: Path) -> None:
    """`record_bytes` as `_record_bytes`: the record as JSON indented by two with a closing line feed, its members in
    their order, the record left as given, and bytes `read_record` reads back as the record."""
    path = directory / RESULT_FILENAME
    for record in RECORD_BYTES_CASES:
        given = copy.deepcopy(x=record)
        data = check.record_bytes(record=given)
        assert data == json_bytes(document=record), data
        assert given == record, "record_bytes changed the record it was given"
        write_bytes(path=path, data=data)
        assert check.read_record(path=path) == record, data


def assert_listing_env_answers(*, check: ModuleType) -> None:
    """`listing_env` as `_listing_env`: `isolated_git_env()` without an askpass program and with the terminal prompt
    off, whatever value the inherited mapping gave it."""
    settings_module = check.framework_settings
    require(module=settings_module, names=(NAME_ISOLATED_GIT_ENV,))
    inherited = {
        SENTINEL_VARIABLE: SENTINEL_VALUE,
        TERMINAL_PROMPT_VARIABLE: TERMINAL_PROMPT_ON,
        **dict.fromkeys(ASKPASS_VARIABLES, ASKPASS_PROGRAM),
    }

    def sentinel_env() -> Dict[str, str]:
        return dict(inherited)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=settings_module, name=NAME_ISOLATED_GIT_ENV, value=sentinel_env)
        answered = check.listing_env()
    assert answered == {SENTINEL_VARIABLE: SENTINEL_VALUE, TERMINAL_PROMPT_VARIABLE: TERMINAL_PROMPT_OFF}, answered


def assert_url_refusals_answer(*, check: ModuleType) -> None:
    """`url_refusals` as the URL rules of the settings refusal: an option-like start, the transport form and user
    information, each its message, in that order; nothing for a URL none of them refuses."""
    for url, expected in URL_REFUSAL_CASES:
        assert list(check.url_refusals(url=url)) == list(expected), url


def assert_release_tags_answer(*, check: ModuleType) -> None:
    """`release_tags` as the names `newest_tag` chooses among: a listing's release tags in listing order, every other
    line and name left out, the greatest of them the one `newest_tag` returns."""
    for listing, expected in RELEASE_TAGS_CASES:
        tags = list(check.release_tags(listing=listing))
        assert tags == list(expected), listing
        greatest = max(tags, key=lambda tag: check.release_tag_key(tag=tag))
        assert greatest == check.newest_tag(listing=listing), listing


def assert_marker_text_tag_answers(*, check: ModuleType, base: Path) -> None:
    """`marker_text_tag` as `_marker_tag`'s third-field rule on a marker's text: the release tag in the third field of
    the first line, else ""; for each text, `installed_tag` reads the same tag from a `.claude` marker holding it."""
    for index, (text, expected) in enumerate(MARKER_TEXT_CASES):
        assert check.marker_text_tag(text=text) == expected, repr(text)
        root = base / f"{MARKERS_DIRECTORY_PREFIX}{index}"
        write_markers(root=root, claude_text=text, kiro_text=None)
        assert check.installed_tag(root=root) == expected, repr(text)


def test_the_public_helpers_answer_as_their_private_forms(tmp_path: Path) -> None:
    """UB-3 (#93 design D3, DL-012): the check gives public names to the six helpers the update steps reuse, each
    answering as its private form does today: `open_lock`, `record_bytes`, `listing_env`, `url_refusals`,
    `release_tags` and `marker_text_tag`."""
    check = load_check(
        names=(
            NAME_ERROR,
            NAME_SEMAPHORE_MODULE,
            NAME_SETTINGS_MODULE,
            NAME_READ_RECORD,
            NAME_NEWEST_TAG,
            NAME_RELEASE_TAG_KEY,
            NAME_INSTALLED_TAG,
        )
    )
    for name in PUBLIC_HELPER_NAMES:
        assert hasattr(check, name), f"{check.__name__} defines no public {name} (#93 design D3)"
    assert_open_lock_answers(check=check, directory=tmp_path / LOCK_DIRECTORY_NAME)
    assert_record_bytes_answer(check=check, directory=tmp_path)
    assert_listing_env_answers(check=check)
    assert_url_refusals_answer(check=check)
    assert_release_tags_answer(check=check)
    assert_marker_text_tag_answers(check=check, base=tmp_path)


# --- #171 design D2, D3: the hold the installer lock records ----------------------------------------------------------
NAME_LOCK_HOLDS = "lock_holds"
NAME_LOCK_RELATIVE = "LOCK_RELATIVE"
NAME_FIELD_HELD_RELEASES = "FIELD_HELD_RELEASES"
NAME_REASON_ROLLED_BACK = "REASON_ROLLED_BACK"
NAME_IS_KEPT = "_is_kept"
NAME_LINE = "_line"
#: The keyword `decide` gains (#171 design D3); `assert_decide_takes_holds` asserts it before a row passes it.
KWARG_HOLDS = "holds"
LOCK_RELATIVE = "config/framework-lock.json"
FIELD_HELD_RELEASES = "held_releases"
REASON_ROLLED_BACK = "rolled-back"
#: The reasons of a `held` record of the update steps' shape: #93's two and #171's.
HELD_REASONS: Tuple[str, ...] = (REASON_SKIPPED, REASON_HOLD, REASON_ROLLED_BACK)
#: The installer lock's five members (#168 § Lock and checksum file), beside which `held_releases` stands.
LOCK_FIELD_FORMAT = "format"
LOCK_FIELD_RELEASE_TAG = "release_tag"
LOCK_FIELD_GROUPS = "groups"
LOCK_FIELD_FILES = "files"
LOCK_FIELD_LEFT_TO_MERGE = "left_to_merge"
LOCK_FORMAT = 1
NO_MEMBERS: Mapping[str, object] = MappingProxyType({})
#: Older than the newest tag of every `DECISION_CASES` row.
ANCIENT_TAG = "v2000.01.01"
#: A release tag after a space: `release_tag_key` matches the whole text, so it refuses it.
SPACED_TAG = f" {NEWER_TAG}"
#: Digits `int` refuses with `ValueError`, past the interpreter's limit on the digits of an integer string, so
#: `release_tag_key` raises on the tag whose counter they are; the guarded reading refuses that tag (design D2).
COUNTER_PAST_THE_DIGIT_LIMIT = "1" * (sys.get_int_max_str_digits() + 1)
TAG_PAST_THE_DIGIT_LIMIT = f"{NEWER_TAG}.{COUNTER_PAST_THE_DIGIT_LIMIT}"
OPEN_OBJECT = b"{"
CLOSE_OBJECT = b"}"
MEMBER_SEPARATOR = b": "
LINE_ROLLED_BACK_NEWER = f"held {NEWER_TAG}: {REASON_ROLLED_BACK} ({{source}})"
ROLLED_BACK_NEWER = held_record(tag=NEWER_TAG, reason=REASON_ROLLED_BACK)
#: What `Decision.outcome` names: a record (or None) decided, or an `UpdateCheckError` raised.
OUTCOME_DECIDED = "decided"
OUTCOME_REFUSED = "refused"
TWO_YEARS_DAYS = 2 * 366

#: A release tag's parts, its calendar date and its counter (None: no counter). `tag_of` and `tuple_of` give the tag
#: and its key from them, so every order these rows compare is the test's own.
TagParts = Tuple[date, Optional[int]]
RELEASE_COUNTERS = st.none() | st.integers(min_value=0, max_value=COUNTER_LIMIT)
RELEASE_PARTS = st.tuples(st.dates(), RELEASE_COUNTERS)
#: Minimum ages up to two years, and up to `timedelta`'s largest, past which a tag's date plus the age overflows.
MINIMUM_AGES = st.integers(min_value=0, max_value=TWO_YEARS_DAYS) | st.integers(
    min_value=0, max_value=timedelta.max.days
)


def installer_lock_bytes(*, members: Mapping[str, object]) -> bytes:
    """An installer lock of `INSTALLED_TAG` that installs no file, with `members` beside its five."""
    document: Dict[str, object] = {
        LOCK_FIELD_FORMAT: LOCK_FORMAT,
        LOCK_FIELD_RELEASE_TAG: INSTALLED_TAG,
        LOCK_FIELD_GROUPS: [],
        LOCK_FIELD_FILES: {},
        LOCK_FIELD_LEFT_TO_MERGE: [],
        **members,
    }
    return json_bytes(document=document)


def lock_holding(*, member: object) -> bytes:
    """An installer lock whose `held_releases` member is `member`."""
    return installer_lock_bytes(members={FIELD_HELD_RELEASES: member})


def parts_tag(*, parts: TagParts) -> str:
    day, counter = parts
    return tag_of(components=(day.year, day.month, day.day, counter))


def parts_key(*, parts: TagParts) -> Tuple[int, int, int, int]:
    day, counter = parts
    return tuple_of(components=(day.year, day.month, day.day, counter))


def drawn_record(*, data: st.DataObject, tags: Sequence[str], installed: str) -> Optional[Dict[str, object]]:
    """No record, or a valid record of one row of design D3 (#171's `rolled-back` included) for one of `tags`."""
    tag = data.draw(strategy=st.sampled_from(elements=tags))
    until = data.draw(strategy=st.dates()).isoformat()
    waiting = data.draw(strategy=st.booleans())
    choices: Tuple[Optional[Dict[str, object]], ...] = (
        None,
        current_record(tag=tag, installed=installed),
        available_record(tag=tag, installed=installed),
        cooldown_record(tag=tag, installed=installed, until=until),
        *(held_record(tag=tag, reason=reason) for reason in HELD_REASONS),
        in_progress_record(tag=tag, waiting=waiting),
    )
    return data.draw(strategy=st.sampled_from(elements=choices))


def assert_decide_takes_holds(*, check: ModuleType) -> None:
    """`decide` names the keyword #171 adds, so a row that passes it fails here, on an assertion, before the change."""
    parameters = inspect.signature(obj=check.decide).parameters
    assert KWARG_HOLDS in parameters, f"decide takes no {KWARG_HOLDS} (#171 design D3); it takes {list(parameters)}"


class Decision:
    """The arguments of one `decide` call but its holds, each passed by name."""

    def __init__(
        self,
        *,
        newest: str,
        installed: str,
        record: Optional[Dict[str, object]],
        minimum_age_days: int,
        today: date,
    ) -> None:
        self.newest = newest
        self.installed = installed
        self.record = record
        self.minimum_age_days = minimum_age_days
        self.today = today

    def outcome(self, *, check: ModuleType, holds: Optional[Tuple[str, ...]]) -> Tuple[str, object]:
        """What `decide` gives for these arguments and `holds`, or with no `holds` passed when it is None:
        (`OUTCOME_DECIDED`, the record or None) or (`OUTCOME_REFUSED`, the error's text). The record it is given is
        a copy, asserted unchanged."""
        given = copy.deepcopy(x=self.record)
        try:
            if holds is None:
                decided = check.decide(
                    newest=self.newest,
                    installed=self.installed,
                    record=given,
                    minimum_age_days=self.minimum_age_days,
                    today=self.today,
                )
            else:
                decided = check.decide(
                    newest=self.newest,
                    installed=self.installed,
                    record=given,
                    minimum_age_days=self.minimum_age_days,
                    today=self.today,
                    holds=holds,
                )
        except check.UpdateCheckError as error:
            return OUTCOME_REFUSED, error_text(error=error)
        assert given == self.record, "decide changed the record it was given"
        return OUTCOME_DECIDED, decided


def no_precondition(*, data: bytes) -> None:
    """A case whose bytes need no premise checked."""


def parsing_recurses_too_deep(*, data: bytes) -> None:
    """The premise of a nesting case: `json.loads` raises `RecursionError` on the bytes, not a decode error."""
    with pytest.raises(expected_exception=RecursionError):
        json.loads(s=data.decode(encoding=TEXT_ENCODING))


def the_counter_is_past_the_digit_limit(*, data: bytes) -> None:
    """The premise of the digit-limit case: the bytes hold the tag, and `int` raises `ValueError` on its counter."""
    assert TAG_PAST_THE_DIGIT_LIMIT.encode(encoding=TEXT_ENCODING) in data
    with pytest.raises(expected_exception=ValueError):
        int(COUNTER_PAST_THE_DIGIT_LIMIT)


#: #171 design D2: entries of a `held_releases` list the guarded reading of a tag refuses: (the entry, its id, the
#: premise its bytes need).
REFUSED_HOLD_ENTRIES: Tuple[Tuple[object, str, Callable[..., None]], ...] = (
    (ISSUE_NUMBER, "a-number", no_precondition),
    (None, "null", no_precondition),
    (True, "true", no_precondition),
    ([NEWER_TAG], "a-list-of-the-tag", no_precondition),
    ({FIELD_TAG: NEWER_TAG}, "an-object", no_precondition),
    (LATEST_TAG_NAME, "latest", no_precondition),
    (UNPADDED_TAG, "unpadded", no_precondition),
    (INVALID_DATE_TAG, "no-calendar-date", no_precondition),
    (SPACED_TAG, "after-a-space", no_precondition),
    (TAG_PAST_THE_DIGIT_LIMIT, "a-counter-past-the-digit-limit", the_counter_is_past_the_digit_limit),
)
#: #171 design D2: `held_releases` members that are no list: (the member, its id).
NOT_A_LIST_MEMBERS: Tuple[Tuple[object, str], ...] = (
    (NEWER_TAG, "the-tag-as-a-string"),
    ({NEWER_TAG: NEWER_TAG}, "an-object-keyed-by-the-tag"),
    (ISSUE_NUMBER, "a-number"),
    (None, "null"),
    (True, "true"),
)
NOT_UTF8_LOCK_BYTES = lock_holding(member=[NEWER_TAG]).replace(
    NEWER_TAG.encode(encoding=TEXT_ENCODING), NEWER_TAG.encode(encoding=TEXT_ENCODING) + NOT_UTF8_BYTE
)
DEEP_HOLDS_BYTES = b"".join(
    (
        OPEN_OBJECT,
        json.dumps(obj=FIELD_HELD_RELEASES).encode(encoding=TEXT_ENCODING),
        MEMBER_SEPARATOR,
        DEEP_NESTING_BYTES,
        CLOSE_OBJECT,
    )
)
#: #171 design D2: (the bytes, what `lock_holds` returns for them, the premise the bytes need).
LOCK_HOLDS_CASES = (
    pytest.param(installer_lock_bytes(members=NO_MEMBERS), (), no_precondition, id="no-member"),
    pytest.param(lock_holding(member=[]), (), no_precondition, id="an-empty-list"),
    pytest.param(lock_holding(member=[NEWER_TAG]), (NEWER_TAG,), no_precondition, id="one-hold"),
    pytest.param(
        lock_holding(member=[NEWER_TAG, COUNTER_TEN_TAG]), (NEWER_TAG, COUNTER_TEN_TAG), no_precondition, id="two-holds"
    ),
    pytest.param(
        json_bytes(document={FIELD_HELD_RELEASES: [NEWER_TAG]}), (NEWER_TAG,), no_precondition, id="the-member-alone"
    ),
    *(
        pytest.param(lock_holding(member=[entry, NEWER_TAG]), (NEWER_TAG,), premise, id=f"refused-entry-{ident}")
        for entry, ident, premise in REFUSED_HOLD_ENTRIES
    ),
    *(
        pytest.param(lock_holding(member=member), (), no_precondition, id=f"member-{ident}")
        for member, ident in NOT_A_LIST_MEMBERS
    ),
    pytest.param(json_bytes(document=[NEWER_TAG]), (), no_precondition, id="document-a-list"),
    pytest.param(json_bytes(document=FIELD_HELD_RELEASES), (), no_precondition, id="document-a-string"),
    pytest.param(json_bytes(document=None), (), no_precondition, id="document-null"),
    pytest.param(NOT_UTF8_LOCK_BYTES, (), no_precondition, id="not-utf-8"),
    pytest.param(NOT_JSON_BYTES, (), no_precondition, id="not-json"),
    pytest.param(NO_OUTPUT_BYTES, (), no_precondition, id="empty"),
    pytest.param(DEEP_NESTING_BYTES, (), parsing_recurses_too_deep, id="deeply-nested-array"),
    pytest.param(DEEP_HOLDS_BYTES, (), parsing_recurses_too_deep, id="deeply-nested-member"),
)
#: #171 design D3: `rolled-back` records of another shape, each no record: (the document, its id).
INVALID_ROLLED_BACK_RECORDS: Tuple[Tuple[Dict[str, object], str], ...] = (
    ({**ROLLED_BACK_NEWER, FIELD_INSTALLED: INSTALLED_TAG}, "with-installed"),
    ({**ROLLED_BACK_NEWER, FIELD_INSTALLED: INSTALLED_TAG, FIELD_UNTIL: COOLDOWN_UNTIL}, "with-installed-and-until"),
    ({**ROLLED_BACK_NEWER, FIELD_TAG: LATEST_TAG_NAME}, "tag-latest"),
    ({**ROLLED_BACK_NEWER, FIELD_STATE: STATE_AVAILABLE}, "state-available"),
)
#: #171 AC-5.1, UB-4: holds that match no `DECISION_CASES` row's newest tag.
UNMATCHED_HOLDS = (
    pytest.param((), id="no-hold"),
    pytest.param((ANCIENT_TAG,), id="a-hold-older-than-the-newest-tag"),
)
#: #171 AC-1.1: the `<source>` after a listing and from the record.
ROLLED_BACK_SOURCES = (
    pytest.param(SOURCE_LISTED, id="listed"),
    pytest.param(recorded_source(stamp=FRESH_STAMP), id="recorded"),
)


def test_the_hold_names_the_lock_its_member_and_the_reason() -> None:
    """#171 design D2, D3: the check names the working tree's lock `config/framework-lock.json` as a `str` (the
    engine's `LOCK_PATH` takes it), the lock's member `held_releases` and the reason `rolled-back`."""
    check = load_check(names=(NAME_LOCK_RELATIVE, NAME_FIELD_HELD_RELEASES, NAME_REASON_ROLLED_BACK))
    assert check.LOCK_RELATIVE == LOCK_RELATIVE, repr(check.LOCK_RELATIVE)
    assert check.FIELD_HELD_RELEASES == FIELD_HELD_RELEASES, repr(check.FIELD_HELD_RELEASES)
    assert check.REASON_ROLLED_BACK == REASON_ROLLED_BACK, repr(check.REASON_ROLLED_BACK)


@pytest.mark.parametrize(argnames=("data", "expected", "premise"), argvalues=LOCK_HOLDS_CASES)
def test_lock_holds_reads_every_document_shape(
    data: bytes, expected: Tuple[str, ...], premise: Callable[..., None]
) -> None:
    """#171 design D2: `lock_holds(data)` is the entries of a UTF-8 JSON object's `held_releases` list that the
    guarded reading of a tag accepts, as a tuple; an entry that is no string, no release tag, or one `release_tag_key`
    raises `ValueError` on is left out. No member, an empty list, a member that is no list, a document that is no
    object, and bytes that do not decode or parse, a nesting `RecursionError` included, are `()`."""
    check = load_check(names=(NAME_LOCK_HOLDS,))
    premise(data=data)
    assert check.lock_holds(data=data) == expected


def test_decide_holds_the_locked_tag() -> None:
    """#171 AC-1.1 (Correctness Properties): for every newest tag newer than the installed tag (or with no installed
    tag) and in `holds`, every record (none, or one of any row of design D3, for that tag or another), every minimum
    age and every day, `decide` returns the `held` `rolled-back` record of that tag and leaves its record as it was."""
    check = load_check(names=(NAME_DECIDE, NAME_ERROR))
    assert_decide_takes_holds(check=check)

    @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(data=st.data())
    def the_hold_property(data: st.DataObject) -> None:
        first = data.draw(strategy=RELEASE_PARTS)
        second = data.draw(strategy=RELEASE_PARTS)
        older, newer = sorted((first, second), key=lambda parts: parts_key(parts=parts))
        hypothesis.assume(condition=parts_key(parts=older) < parts_key(parts=newer))
        newest = parts_tag(parts=newer)
        installed = data.draw(strategy=st.sampled_from(elements=(NO_INSTALLED, parts_tag(parts=older))))
        drawn = data.draw(strategy=st.lists(elements=RELEASE_PARTS, max_size=TAG_LIST_MAX_SIZE))
        others = [parts_tag(parts=parts) for parts in drawn]
        position = data.draw(strategy=st.integers(min_value=0, max_value=len(others)))
        holds = (*others[:position], newest, *others[position:])
        decision = Decision(
            newest=newest,
            installed=installed,
            record=drawn_record(data=data, tags=(newest, parts_tag(parts=older), *others), installed=installed),
            minimum_age_days=data.draw(strategy=MINIMUM_AGES),
            today=data.draw(strategy=st.dates()),
        )
        expected = held_record(tag=newest, reason=REASON_ROLLED_BACK)
        assert decision.outcome(check=check, holds=holds) == (OUTCOME_DECIDED, expected)

    the_hold_property()


def test_decide_without_a_matching_hold_is_unchanged() -> None:
    """#171 AC-5.1 (Correctness Properties), UB-4: for every holds `S` and every newest tag newer than each tag in `S`,
    with any installed tag, record, minimum age and day, `decide(holds=S)` decides, or refuses, exactly as
    `decide(holds=())` does, and `decide` with no `holds` as well."""
    check = load_check(names=(NAME_DECIDE, NAME_ERROR))
    assert_decide_takes_holds(check=check)

    @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
    @hypothesis.given(data=st.data())
    def the_unmatched_property(data: st.DataObject) -> None:
        newer = data.draw(strategy=RELEASE_PARTS)
        newest = parts_tag(parts=newer)
        earlier = st.tuples(st.dates(max_value=newer[0]), RELEASE_COUNTERS)
        drawn = data.draw(strategy=st.lists(elements=earlier, max_size=TAG_LIST_MAX_SIZE))
        holds = tuple(parts_tag(parts=parts) for parts in drawn if parts_key(parts=parts) < parts_key(parts=newer))
        other = parts_tag(parts=data.draw(strategy=RELEASE_PARTS))
        installed = data.draw(strategy=st.sampled_from(elements=(NO_INSTALLED, newest, other)))
        decision = Decision(
            newest=newest,
            installed=installed,
            record=drawn_record(data=data, tags=(newest, other, *holds), installed=installed),
            minimum_age_days=data.draw(strategy=MINIMUM_AGES),
            today=data.draw(strategy=st.dates()),
        )
        unheld = decision.outcome(check=check, holds=())
        assert decision.outcome(check=check, holds=holds) == unheld, holds
        assert decision.outcome(check=check, holds=None) == unheld, "decide with no holds differs from holds=()"

    the_unmatched_property()


@pytest.mark.parametrize(argnames="holds", argvalues=UNMATCHED_HOLDS)
@pytest.mark.parametrize(
    argnames=("newest", "installed", "record", "minimum_age_days", "today", "expected"),
    argvalues=DECISION_CASES,
)
def test_the_decision_is_unchanged_by_a_hold_it_does_not_match(
    newest: str,
    installed: str,
    record: Optional[Dict[str, object]],
    minimum_age_days: int,
    today: date,
    expected: object,
    holds: Tuple[str, ...],
) -> None:
    """#171 AC-5.1, UB-4: each row of `test_the_decision` decides the same with `holds=()` and with a hold older than
    its newest tag, a refused row refused naming the tag and the key."""
    check = load_check(names=(NAME_DECIDE, NAME_ERROR))
    assert_decide_takes_holds(check=check)
    decision = Decision(
        newest=newest, installed=installed, record=record, minimum_age_days=minimum_age_days, today=today
    )
    kind, answer = decision.outcome(check=check, holds=holds)
    if expected == DECISION_REFUSED:
        assert kind == OUTCOME_REFUSED, answer
        assert isinstance(answer, str) and newest in answer and KEY_MINIMUM_AGE in answer, answer
        return
    assert (kind, answer) == (OUTCOME_DECIDED, expected)


def test_a_rolled_back_record_is_read_and_never_kept(tmp_path: Path) -> None:
    """#171 design D3: `read_record` reads `{"state": "held", "tag": <tag>, "reason": "rolled-back"}` back as written
    and refuses it with another state, tag or members; `_is_kept` keeps no such record, while it keeps `skipped`,
    `hold` and `in-progress` for the newest tag, so `decide` with no hold replaces it with `available`."""
    check = load_check(names=(NAME_READ_RECORD, NAME_IS_KEPT, NAME_DECIDE, NAME_REASON_ROLLED_BACK))
    assert check.REASON_ROLLED_BACK == REASON_ROLLED_BACK, repr(check.REASON_ROLLED_BACK)
    path = tmp_path / RESULT_FILENAME
    write_bytes(path=path, data=json_bytes(document=ROLLED_BACK_NEWER))
    assert check.read_record(path=path) == ROLLED_BACK_NEWER
    for document, ident in INVALID_ROLLED_BACK_RECORDS:
        write_bytes(path=path, data=json_bytes(document=document))
        assert check.read_record(path=path) is None, ident
    assert not check._is_kept(record=ROLLED_BACK_NEWER, newest=NEWER_TAG), "a rolled-back record is kept"
    for kept in (
        held_record(tag=NEWER_TAG, reason=REASON_SKIPPED),
        held_record(tag=NEWER_TAG, reason=REASON_HOLD),
        in_progress_record(tag=NEWER_TAG, waiting=True),
    ):
        assert check._is_kept(record=kept, newest=NEWER_TAG), kept
    decision = Decision(
        newest=NEWER_TAG,
        installed=INSTALLED_TAG,
        record=ROLLED_BACK_NEWER,
        minimum_age_days=MINIMUM_AGE_DAYS,
        today=TODAY,
    )
    assert decision.outcome(check=check, holds=None) == (OUTCOME_DECIDED, VALID_RECORD)


@pytest.mark.parametrize(argnames="source", argvalues=ROLLED_BACK_SOURCES)
def test_the_rolled_back_line_and_exit_status(source: str) -> None:
    """#171 AC-1.1, design D3: the record `decide` gives for a held newest tag prints `held <tag>: rolled-back
    (<source>)` through `LINE_HELD`, with no `until`, after a listing and from the record alike, and exits 11."""
    check = load_check(names=(NAME_DECIDE, NAME_LINE, NAME_EXIT_STATUS, NAME_REASON_ROLLED_BACK, NAME_ERROR))
    assert check.REASON_ROLLED_BACK == REASON_ROLLED_BACK, repr(check.REASON_ROLLED_BACK)
    assert_decide_takes_holds(check=check)
    decision = Decision(
        newest=NEWER_TAG, installed=INSTALLED_TAG, record=None, minimum_age_days=MINIMUM_AGE_DAYS, today=TODAY
    )
    assert decision.outcome(check=check, holds=(NEWER_TAG,)) == (OUTCOME_DECIDED, ROLLED_BACK_NEWER)
    assert check._line(record=ROLLED_BACK_NEWER, source=source) == LINE_ROLLED_BACK_NEWER.format(source=source)
    assert check.exit_status(record=ROLLED_BACK_NEWER) == EXIT_HELD


# --- #171 design D2, AC-1.1 to AC-1.3, UB-4: `run_check` beside the working tree's lock -------------------------------
NAME_WORKING_TREE_HOLDS = "working_tree_holds"
ATTRIBUTE_CONNECT = "connect"
ATTRIBUTE_CONNECT_EX = "connect_ex"
#: A minimum age under which `NEWER_TAG` is still in its cooldown on `TODAY`, and the `until` its date plus that age
#: gives: without a hold, the check answers `held` `cooldown` for `NEWER_TAG` under it.
LONG_MINIMUM_AGE_DAYS = 365
LONG_COOLDOWN_UNTIL = "2027-01-06"
#: The listing every row of this section answers with: its newest tag is `NEWER_TAG`.
NEWEST_HELD_LISTING: Mapping[str, Answer] = MappingProxyType({LS_REMOTE: listing_answer(tags=(OLDER_TAG, NEWER_TAG))})
#: #171 AC-1.1, AC-1.2: valid records for `NEWER_TAG` beside a working-tree lock that holds it: (the record, the
#: marker's tag or None for no marker, the minimum age, its id). Without the hold, each answers otherwise: `available`,
#: `held` `cooldown`, or a record of the update steps the check keeps.
HELD_RECORDS: Tuple[Tuple[Dict[str, object], Optional[str], int, str], ...] = (
    (VALID_RECORD, INSTALLED_TAG, MINIMUM_AGE_DAYS, "available"),
    (
        available_record(tag=NEWER_TAG, installed=NO_INSTALLED),
        None,
        MINIMUM_AGE_DAYS,
        "available-with-no-installed-tag",
    ),
    (
        cooldown_record(tag=NEWER_TAG, installed=INSTALLED_TAG, until=LONG_COOLDOWN_UNTIL),
        INSTALLED_TAG,
        LONG_MINIMUM_AGE_DAYS,
        "held-cooldown-in-force",
    ),
    (held_record(tag=NEWER_TAG, reason=REASON_SKIPPED), INSTALLED_TAG, MINIMUM_AGE_DAYS, "update-steps-skipped"),
    (held_record(tag=NEWER_TAG, reason=REASON_HOLD), INSTALLED_TAG, MINIMUM_AGE_DAYS, "update-steps-hold"),
    (
        in_progress_record(tag=NEWER_TAG, waiting=True),
        INSTALLED_TAG,
        MINIMUM_AGE_DAYS,
        "update-steps-waiting-for-approval",
    ),
    (in_progress_record(tag=NEWER_TAG, waiting=False), INSTALLED_TAG, MINIMUM_AGE_DAYS, "update-steps-in-progress"),
    (ROLLED_BACK_NEWER, INSTALLED_TAG, MINIMUM_AGE_DAYS, "held-rolled-back"),
)
HELD_RECORD_CASES = tuple(
    pytest.param(record, marker_tag, minimum_age_days, id=ident)
    for record, marker_tag, minimum_age_days, ident in HELD_RECORDS
)
#: #171 AC-1.2: (what the result file holds before the listing, None for no file; the marker's tag or None; the
#: minimum age).
HELD_LISTING_CASES = (
    pytest.param(None, INSTALLED_TAG, MINIMUM_AGE_DAYS, id="no-result-file"),
    pytest.param(None, INSTALLED_TAG, LONG_MINIMUM_AGE_DAYS, id="no-result-file-cooldown-in-force"),
    pytest.param(None, None, MINIMUM_AGE_DAYS, id="no-result-file-no-installed-tag"),
    pytest.param(
        held_record(tag=OLDER_TAG, reason=REASON_SKIPPED),
        INSTALLED_TAG,
        MINIMUM_AGE_DAYS,
        id="update-steps-skipped-for-an-older-tag",
    ),
    *HELD_RECORD_CASES,
)
#: The two paths of `run_check`: answered from the record under a fresh stamp, and after a listing.
CHECK_PATHS = (
    pytest.param(False, id="throttled"),
    pytest.param(True, id="listed"),
)
NO_LOCK_ID = "no-lock"
HELD_ID = "a-lock-holding-the-newest-tag"
#: #171 AC-1.3, AC-5.1, UB-4: (the working tree's lock bytes or None for no lock, what `working_tree_holds` returns
#: for it, its id). Only `HELD_ID` holds the newest tag; each other answers as `NO_LOCK_ID` does.
LOCK_VARIANTS: Tuple[Tuple[Optional[bytes], Tuple[str, ...], str], ...] = (
    (None, (), NO_LOCK_ID),
    (installer_lock_bytes(members=NO_MEMBERS), (), "a-lock-with-no-held-releases"),
    (lock_holding(member=[]), (), "a-lock-with-an-empty-hold-list"),
    (lock_holding(member=[OLDER_TAG, INSTALLED_TAG]), (OLDER_TAG, INSTALLED_TAG), "a-lock-holding-older-tags"),
    (NOT_JSON_BYTES, (), "a-lock-that-does-not-parse"),
    (lock_holding(member=[OLDER_TAG, NEWER_TAG]), (OLDER_TAG, NEWER_TAG), HELD_ID),
)


@contextlib.contextmanager
def refusing_connections() -> Iterator[List[str]]:
    """`socket.socket.connect` and `connect_ex` replaced for one block, as `gitlab_wrapper_fixtures`'s
    `install_socket_guard` replaces them, by a stand-in that records the address in the list yielded and raises: a
    forge call fails the row (#171 AC-1.3)."""
    attempts: List[str] = []

    def refuse(sock: socket.socket, address: Any) -> None:
        attempts.append(repr(address))
        raise AssertionError(f"a socket connected to {address!r}: the check makes no forge call (#171 AC-1.3)")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=socket.socket, name=ATTRIBUTE_CONNECT, value=refuse)
        patch.setattr(target=socket.socket, name=ATTRIBUTE_CONNECT_EX, value=refuse)
        yield attempts


def held_project(*, repos: Repositories, marker_tag: Optional[str], minimum_age_days: int) -> Path:
    """A project whose working tree's lock holds `NEWER_TAG`, with `minimum_age_days` as its minimum release age and a
    marker naming `marker_tag` (none when None)."""
    project = repos.project(
        settings=update_settings(overrides={MEMBER_MINIMUM_AGE: minimum_age_days}), claude_tag=marker_tag
    )
    write_bytes(path=project / LOCK_RELATIVE, data=lock_holding(member=[NEWER_TAG]))
    return project


def assert_rev_parse_and_listings(*, record: ProcessRecord, listings: int) -> None:
    """The call started `listings` `ls-remote` calls and no process but them and `git rev-parse --git-common-dir`."""
    others = [
        argv
        for argv in record.started()
        if not (is_git(argv=argv) and (LS_REMOTE in argv or (REV_PARSE in argv and GIT_COMMON_DIR_OPTION in argv)))
    ]
    assert others == [], f"the call started {others} besides rev-parse and the listing (#171 AC-1.3)"
    assert len(record.listings()) == listings, record.started()


class CheckOutcome:
    """What one `run_check` call answered: its exit status, its standard output, every process it started, and the
    result file's bytes after it."""

    def __init__(self, *, code: object, out: str, processes: ProcessRecord, result: bytes) -> None:
        self.code = code
        self.out = out
        self.processes = processes
        self.result = result

    def answer(self) -> Tuple[object, str, bytes]:
        """The exit status, the line and the result file: what UB-4 keeps as it is without a lock."""
        return self.code, self.out, self.result


def call_beside_lock(
    *,
    check: ModuleType,
    repos: Repositories,
    lock: Optional[bytes],
    expected: Tuple[str, ...],
    ident: str,
    listed: bool,
    capsys: pytest.CaptureFixture[str],
) -> CheckOutcome:
    """A project whose working tree holds `lock` (none when None), a stamp at the threshold (`listed`) or fresh, and
    `VALID_RECORD`: `working_tree_holds` read alone with every process and open recorded and every socket refused,
    then one `run_check` with every process recorded and every socket refused."""
    project = repos.project(name=f"{PROJECT_DIR_NAME}-{ident}")
    lock_path = (project / LOCK_RELATIVE).resolve()
    if lock is not None:
        write_bytes(path=lock_path, data=lock)
    common = repos.common(project=project)
    write_stamp(common=common, text=PAST_STAMP if listed else FRESH_STAMP)
    write_record(common=common, record=VALID_RECORD)
    with recording_opens() as opens, recording_processes() as reading, refusing_connections() as connections:
        holds = check.working_tree_holds(root=project)
    assert holds == expected, f"{ident}: working_tree_holds returned {holds!r}, not {expected!r} (#171 design D2)"
    assert reading.started() == [], f"{ident}: the hold read started {reading.started()} (#171 AC-1.3)"
    assert connections == [], f"{ident}: the hold read connected to {connections} (#171 AC-1.3)"
    opened = {path.resolve() for path in opens.paths}
    assert opened <= {lock_path}, f"{ident}: the hold read opened {sorted(opened)} besides {lock_path} (#171 AC-1.3)"
    assert lock is None or opened == {lock_path}, f"{ident}: the hold read did not read {lock_path} (#171 AC-1.3)"
    capsys.readouterr()
    with recording_processes(answers=NEWEST_HELD_LISTING) as processes, refusing_connections() as refused:
        code = call_check(check=check, root=project)
    out = capsys.readouterr().out
    assert refused == [], f"{ident}: run_check connected to {refused} (#171 AC-1.3)"
    return CheckOutcome(code=code, out=out, processes=processes, result=(common / RESULT_FILENAME).read_bytes())


@pytest.mark.parametrize(argnames="listed", argvalues=CHECK_PATHS)
@pytest.mark.parametrize(argnames=("record", "marker_tag", "minimum_age_days"), argvalues=HELD_RECORD_CASES)
def test_check_answers_held_from_the_working_tree_lock(
    record: Dict[str, object],
    marker_tag: Optional[str],
    minimum_age_days: int,
    listed: bool,
    repos: Repositories,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """#171 AC-1.1: beside a working-tree lock holding the newest tag, newer than the installed tag or with none
    installed, a call answered from the record under a fresh stamp and a call after a listing each print
    `held <tag>: rolled-back (<source>)` and exit 11, whatever the result file records for the tag (`available`,
    `held` `cooldown`, `skipped`, `hold`, `rolled-back`, `in-progress`) and whatever the tag's cooldown; the throttled
    call starts no process but `git rev-parse --git-common-dir` and writes nothing, as
    `test_a_fresh_stamp_and_a_valid_record_answer_without_listing` asserts."""
    check = load_check(names=(NAME_RUN_CHECK, NAME_STAMP_IS_FRESH, NAME_READ_RECORD, NAME_WORKING_TREE_HOLDS))
    project = held_project(repos=repos, marker_tag=marker_tag, minimum_age_days=minimum_age_days)
    common = repos.common(project=project)
    stamp = PAST_STAMP if listed else FRESH_STAMP
    write_stamp(common=common, text=stamp)
    write_record(common=common, record=record)
    assert check.stamp_is_fresh(stamp=stamp, now=NOW, threshold_seconds=THRESHOLD_SECONDS) is not listed
    assert check.read_record(path=common / RESULT_FILENAME) == record
    base = repos.base.resolve()
    before = snapshot(root=base)
    capsys.readouterr()
    with recording_processes(answers=NEWEST_HELD_LISTING) as processes:
        code = call_check(check=check, root=project)
    assert code == EXIT_HELD
    if listed:
        assert len(processes.listings()) == 1, processes.started()
        assert_one_line(out=capsys.readouterr().out, line=LINE_ROLLED_BACK_NEWER.format(source=SOURCE_LISTED))
        return
    assert_one_line(
        out=capsys.readouterr().out, line=LINE_ROLLED_BACK_NEWER.format(source=recorded_source(stamp=FRESH_STAMP))
    )
    assert processes.listings() == []
    assert_only_rev_parse(record=processes)
    assert changed_paths(before=before, after=snapshot(root=base)) == []


@pytest.mark.parametrize(argnames=("kept", "marker_tag", "minimum_age_days"), argvalues=HELD_LISTING_CASES)
def test_listing_records_rolled_back(
    kept: Optional[Dict[str, object]],
    marker_tag: Optional[str],
    minimum_age_days: int,
    repos: Repositories,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """#171 AC-1.2: after a listing whose newest tag the working tree's lock holds, the result file's bytes are
    `record_bytes` of `{"state": "held", "tag": <tag>, "reason": "rolled-back"}`, read back as that record, whatever
    the file held before (no file, a record of the check, a record of the update steps the check keeps today, one for
    an older tag) and whatever the tag's cooldown; the stamp holds `now`, and the call prints its `listed` line and
    exits 11."""
    check = load_check(names=(NAME_RUN_CHECK, NAME_RECORD_BYTES, NAME_READ_RECORD, NAME_WORKING_TREE_HOLDS))
    project = held_project(repos=repos, marker_tag=marker_tag, minimum_age_days=minimum_age_days)
    common = repos.common(project=project)
    result = common / RESULT_FILENAME
    if kept is not None:
        write_record(common=common, record=kept)
        assert check.read_record(path=result) == kept
    capsys.readouterr()
    with recording_processes(answers=NEWEST_HELD_LISTING) as processes:
        code = call_check(check=check, root=project)
    assert code == EXIT_HELD
    assert_one_line(out=capsys.readouterr().out, line=LINE_ROLLED_BACK_NEWER.format(source=SOURCE_LISTED))
    assert len(processes.listings()) == 1, processes.started()
    expected = json_bytes(document=ROLLED_BACK_NEWER)
    assert check.record_bytes(record=ROLLED_BACK_NEWER) == expected
    assert result.read_bytes() == expected, result.read_bytes()
    assert check.read_record(path=result) == ROLLED_BACK_NEWER
    assert stamp_lines(common=common) == [NOW_STAMP]


@pytest.mark.parametrize(argnames="listed", argvalues=CHECK_PATHS)
def test_hold_read_starts_no_process(listed: bool, repos: Repositories, capsys: pytest.CaptureFixture[str]) -> None:
    """#171 AC-1.3 (Correctness Properties), AC-5.1, UB-4: `working_tree_holds(root)` reads the working tree's lock
    alone, starting no process and connecting no socket, and a missing lock is `()`; a throttled and a listed
    `run_check` beside each lock start exactly the processes the same call without a lock starts (`git rev-parse
    --git-common-dir`, and one `ls-remote` when listed) and connect no socket; a lock with no hold, an empty one, one
    holding only older tags or one that does not parse answers, prints and records exactly as no lock does, and a lock
    holding the newest tag answers `held` `rolled-back`."""
    check = load_check(names=(NAME_RUN_CHECK, NAME_WORKING_TREE_HOLDS))
    outcomes = {
        ident: call_beside_lock(
            check=check, repos=repos, lock=lock, expected=expected, ident=ident, listed=listed, capsys=capsys
        )
        for lock, expected, ident in LOCK_VARIANTS
    }
    baseline = outcomes[NO_LOCK_ID]
    source = SOURCE_LISTED if listed else recorded_source(stamp=FRESH_STAMP)
    assert baseline.code == EXIT_AVAILABLE, baseline.out
    assert_rev_parse_and_listings(record=baseline.processes, listings=1 if listed else 0)
    for ident, outcome in outcomes.items():
        assert outcome.processes.started() == baseline.processes.started(), (
            f"{ident}: started {outcome.processes.started()}; without a lock {baseline.processes.started()}"
        )
        if ident != HELD_ID:
            assert outcome.answer() == baseline.answer(), f"{ident} answers otherwise than no lock (UB-4, AC-5.1)"
    held = outcomes[HELD_ID]
    assert held.code == EXIT_HELD, held.out
    assert_one_line(out=held.out, line=LINE_ROLLED_BACK_NEWER.format(source=source))


# --- Issue #182: the framework root's clone (its AC-2.1, AC-2.3, AC-3.1, AC-4.2) ------------------------------------


def runs_in(*, run: RecordedRun, directory: Path) -> bool:
    """Whether `run` was given `directory` as its working directory."""
    cwd = run.kwargs.get(KWARG_CWD)
    return cwd is not None and Path(cwd).resolve() == directory.resolve()


def test_the_check_from_a_configured_target_keeps_its_files_in_the_framework_roots_clone(
    repos: Repositories,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-2.3, AC-4.2 (design D3, D9): `main` started in a target whose root record names a framework root,
    itself a clone, lists the root's `update.source_url`, judges the root's installed tag, keeps the stamp, the result
    record and the lock file in the root's shared git directory and writes nothing in the target, runs every git
    command in the root, and calls `framework_roots` once."""
    check = load_check(names=(NAME_MAIN,))
    caplog.set_level(level=logging.DEBUG)
    framework = repos.project(name=FRAMEWORK_ROOT_DIR_NAME)
    framework_common = repos.common(project=framework)
    target = repos.project(
        name=TARGET_DIR_NAME,
        settings=update_settings(overrides={MEMBER_SOURCE_URL: TARGET_SOURCE_URL}),
        claude_tag=NEWER_TAG,
    )
    target_common = repos.common(project=target)
    write_root_record(target=target, value=framework.as_posix())
    before = snapshot(root=target)
    roots_calls: List[Dict[str, Any]] = []
    capsys.readouterr()
    with recording_processes(answers={LS_REMOTE: listing_answer(tags=(NEWER_TAG,))}) as processes:
        code = call_main(check=check, root=target, argv=[], monkeypatch=monkeypatch, roots_calls=roots_calls)
    out, err = streams_and_log(capsys=capsys, caplog=caplog)
    landed = [name for name in CHECK_FILE_NAMES if (target_common / name).exists()]
    assert landed == [], (
        f"the check kept {landed} in the target's shared git directory {target_common}, not in the framework root's "
        f"{framework_common} (AC-2.3)"
    )
    changed = changed_paths(before=before, after=snapshot(root=target))
    assert changed == [], f"the check wrote {changed} in the target {target}"
    assert code == EXIT_AVAILABLE, f"exit {code!r}: {out}{err}"
    assert_one_line(out=out, line=LINE_AVAILABLE_NEWER.format(source=SOURCE_LISTED))
    assert read_json(path=framework_common / RESULT_FILENAME) == VALID_RECORD
    assert len(stamp_lines(common=framework_common)) == 1
    assert (framework_common / LOCK_FILENAME).is_file(), f"no lock file in {framework_common}"
    listings = processes.listings()
    assert len(listings) == 1, processes.started()
    assert listings[0].argv[-2] == SOURCE_URL, f"the listing names {listings[0].argv[-2]}, not the root's {SOURCE_URL}"
    elsewhere = [
        run.argv for run in processes.runs if is_git(argv=run.argv) and not runs_in(run=run, directory=framework)
    ]
    assert elsewhere == [], f"git ran outside the framework root {framework}: {elsewhere}"
    assert len(roots_calls) == 1, f"main called framework_roots {len(roots_calls)} times: {roots_calls}"


def test_record_source_from_a_configured_target_writes_the_framework_roots_settings(
    repos: Repositories,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-2.1 (design D7, D9): `record-source --framework <clone>` started in a target whose root record
    names a framework root stores the clone's `origin`, its user information removed, as `update.source_url` in the
    root's `config/framework.json`, prints only `SOURCE_RECORDED_LINE` and exits 0; the target gets no
    `config/framework.json` and no other change."""
    check = load_check(names=(NAME_MAIN, NAME_RECORD_SOURCE))
    caplog.set_level(level=logging.DEBUG)
    framework = repos.clone_with_origin(name=FRAMEWORK_DIR_NAME, url=URL_HTTPS_TOKEN)
    root = repos.project(name=FRAMEWORK_ROOT_DIR_NAME, settings=settings_bytes(update={MEMBER_MODE: MODE_ASK}))
    target = repos.repository(name=TARGET_DIR_NAME)
    write_root_record(target=target, value=root.as_posix())
    before = snapshot(root=target)
    capsys.readouterr()
    code = call_main(
        check=check,
        root=target,
        argv=[CMD_RECORD_SOURCE, OPTION_FRAMEWORK, str(framework)],
        monkeypatch=monkeypatch,
    )
    out, err = streams_and_log(capsys=capsys, caplog=caplog)
    target_settings = target / PROJECT_FILE
    assert not target_settings.exists(), (
        f"record-source wrote {target_settings} in the target: {target_settings.read_bytes()!r}; the value belongs in "
        f"{root / PROJECT_FILE} (AC-2.1)"
    )
    changed = changed_paths(before=before, after=snapshot(root=target))
    assert changed == [], f"record-source wrote {changed} in the target {target}"
    assert code == EXIT_RECORDED, f"exit {code!r}: {out}{err}"
    assert_one_line(out=out, line=SOURCE_RECORDED_LINE)
    assert TOKEN_FRAGMENT not in out + err, f"the output holds the credential: {out}{err}"
    assert stored_source_url(project=root) == URL_HTTPS


def test_the_check_from_a_target_whose_root_is_missing_exits_1(
    repos: Repositories,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-3.1 (design D3, D7): a root record naming a missing directory makes `main` exit 1 before any
    process starts, print nothing on standard output, write nothing, and log a message that names the record and that
    directory."""
    check = load_check(names=(NAME_MAIN,))
    caplog.set_level(level=logging.DEBUG)
    target = repos.project(name=TARGET_DIR_NAME)
    missing = repos.base / MISSING_ROOT_DIR_NAME
    record = write_root_record(target=target, value=missing.as_posix())
    base = repos.base.resolve()
    before = snapshot(root=base)
    capsys.readouterr()
    with recording_processes(answers={LS_REMOTE: listing_answer(tags=(NEWER_TAG,))}) as processes:
        code = call_main(check=check, root=target, argv=[], monkeypatch=monkeypatch)
    out, err = streams_and_log(capsys=capsys, caplog=caplog)
    assert code == EXIT_ERROR, f"the check from a target whose root is missing exited {code!r}: {out}{err}"
    assert out == NO_OUTPUT
    assert names_path(text=err, path=record), f"the record {record} is not named: {err}"
    assert names_path(text=err, path=missing), f"the directory {missing} is not named: {err}"
    assert processes.started() == [], f"the refused check started {processes.started()}"
    assert changed_paths(before=before, after=snapshot(root=base)) == []
    assert not missing.exists()


# --- Issue #171 AC-1.1 under issue #182 design D9: the hold from a configured target ---------------------------------
#: (whether the framework root's lock holds the newest tag, else the target's lock alone does; the exit status, the
#: line and the result record `main` answers from the configured target).
ROOT_LOCK_CASES = (
    pytest.param(True, EXIT_HELD, LINE_ROLLED_BACK_NEWER, ROLLED_BACK_NEWER, id="the-framework-roots-lock-holds-it"),
    pytest.param(False, EXIT_AVAILABLE, LINE_AVAILABLE_NEWER, VALID_RECORD, id="only-the-targets-lock-holds-it"),
)


@pytest.mark.parametrize(
    argnames=("in_framework_root", "expected_code", "line", "expected_record"), argvalues=ROOT_LOCK_CASES
)
def test_the_hold_from_a_configured_target_is_read_from_the_framework_roots_lock(
    in_framework_root: bool,
    expected_code: int,
    line: str,
    expected_record: Dict[str, object],
    repos: Repositories,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #171 AC-1.1 under issue #182 design D9: `main` started in a target whose root record names a framework
    root reads the hold from the framework root's installer lock. A lock there holding the newest tag answers
    `held <tag>: rolled-back (listed)`, exits 11 and records it in the root's shared git directory; a lock holding it
    in the target alone is not read, and the call answers `available` as it does with no lock."""
    check = load_check(names=(NAME_MAIN, NAME_WORKING_TREE_HOLDS))
    caplog.set_level(level=logging.DEBUG)
    framework = repos.project(name=FRAMEWORK_ROOT_DIR_NAME)
    target = repos.project(name=TARGET_DIR_NAME)
    write_root_record(target=target, value=framework.as_posix())
    holder = framework if in_framework_root else target
    write_bytes(path=holder / LOCK_RELATIVE, data=lock_holding(member=[NEWER_TAG]))
    capsys.readouterr()
    with recording_processes(answers=NEWEST_HELD_LISTING) as processes:
        code = call_main(check=check, root=target, argv=[], monkeypatch=monkeypatch)
    out, err = streams_and_log(capsys=capsys, caplog=caplog)
    assert code == expected_code, f"exit {code!r}: {out}{err}"
    assert_one_line(out=out, line=line.format(source=SOURCE_LISTED))
    assert len(processes.listings()) == 1, processes.started()
    assert read_json(path=repos.common(project=framework) / RESULT_FILENAME) == expected_record
    target_result = repos.common(project=target) / RESULT_FILENAME
    assert not target_result.exists(), f"the check wrote {target_result} in the target (#182 AC-2.3)"
