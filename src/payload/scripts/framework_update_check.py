"""framework_update_check.py - the daily framework update check of one clone (issue #90).

Installed from ``src/payload/scripts/framework_update_check.py`` to ``scripts/framework_update_check.py``, beside
``framework_settings.py`` and ``suite_semaphore.py``, which it imports from its own directory. Standard library only,
Python 3.9+. Importing it puts its own directory on ``sys.path`` and configures no logging.

USAGE (from the project root)
  python scripts/framework_update_check.py
      the check: lists the framework's release tags at most once per threshold for this clone, decides whether an
      update is available and records the answer in the clone's shared git directory; one line on standard output
  python scripts/framework_update_check.py record-source --framework PATH
      records update.source_url from the origin of the framework clone at PATH, its user information removed; the
      URL is never printed

THE CALL CONTRACT
  The fleet keeper's tick runs the check, and the update steps of #93 and #95 read and write its result file; this
  docstring is the copy of the contract every project installs, and the framework repository's
  docs/framework-update-check.md states the same. The session start (gate_reinject) reads the result file and never
  runs the check.

  Command: python scripts/framework_update_check.py (python3 on a host without python), with the project root as the
  working directory and no argument.

  The framework root (issue #182): where the git common directory of the project root's clone holds a root record,
  framework-root.json, naming a usable framework root, the check and record-source act on that root's own clone, which
  framework_settings.framework_roots resolves once per run. The settings, the installed tag, every git command and the
  three files below are then the framework root's; of the project only the git files that lead to the record and the
  record itself are read, and nothing is written there. A record that names no usable root exits 1 before any process
  starts, its message naming the record and the path it holds, where it holds one. With no record, the clone is the
  project root's.

  Exit status:
    0   EXIT_CURRENT         current: the newest tag is not newer than the installed tag
    10  EXIT_AVAILABLE       available <tag>: the update steps (#93) may run
    11  EXIT_HELD            held, or an update in progress: nothing to start
    12  EXIT_BUSY            another check of this clone is running: nothing decided, no network call
    13  EXIT_OFF             update.mode is off: nothing checked, nothing written, no network call
    14  EXIT_NOT_CONFIGURED  update.source_url is empty: not configured, no network call
    1   EXIT_ERROR           error: settings refused, git failed or timed out, or a write failed; no stamp written
    2   EXIT_USAGE           usage; also Python's own exit when scripts/framework_update_check.py is not installed
  0, 10 and 11 come from at most one listing or, while the stamp is fresh, from the record judged against this
  working tree's installed tag, the greater release tag of .claude/FRAMEWORK_COMMIT and .kiro/FRAMEWORK_COMMIT.
  record-source exits 0 once it has recorded the URL, 1 on a failure, which writes nothing and whose message names
  the step and never the URL, and 2 on a usage error.

  Output: one line on standard output, "current <tag> (<source>)", "available <tag>; installed <installed, or
  no release tag> (<source>)", "held <tag>: <reason>[ until <until>] (<source>)", "in-progress <tag>: issue #<issue>
  (<source>)" or the busy, off and not-configured line; <source> is "listed" after a listing and "recorded <stamp
  time>" when the record answered. An error prints nothing there; its details go to standard error.

  Files, in the clone's shared git directory, the one git rev-parse --git-common-dir names, beside ci-outage-mode:
  never committed, and shared by the main checkout and every linked worktree.
    framework-update-stamp  the stamp: one line, the UTC time of the last successful listing (STAMP_FORMAT)
    framework-update.json   the result file, below
    framework-update.lock   the lock file: it holds nothing; a writer locks it, the check in one non-blocking attempt

  The result file is a JSON object, written with an indent of 2 and an LF, whose state is one of four:
    current      tag (the newest tag) and installed ("" when no marker holds a release tag)
    available    tag and installed
    held         tag, installed, reason cooldown and until (YYYY-MM-DD, the tag's date plus
                 update.minimum_release_age_days); or tag and reason skipped (the update issue was closed as
                 "won't do"), hold (a hold label) or rolled-back (the release an installer lock's held_releases
                 holds, #171; a lock absent, or one without that list, holds none)
    in-progress  tag, issue (a positive integer) and waiting_for_approval (a boolean)
  tag is a release tag, vYYYY.MM.DD or vYYYY.MM.DD.N on a calendar date. A file of any other shape is no record, and
  the check lists again.

  Writers: the check writes current, available, held cooldown and, when the working tree's installer lock,
  config/framework-lock.json, holds the newest tag in held_releases, held rolled-back; the update steps,
  scripts/framework_update_issue.py, write in-progress and held skipped or hold, and file writes held rolled-back
  when the trunk's installer lock holds the tag. Every writer replaces the file atomically while it holds the lock
  file. The check never keeps a held rolled-back record: it reads the working tree's installer lock on every call;
  while the newest tag is newer than the installed tag and the lock holds it, the answer is held rolled-back whatever
  the record and the cooldown, and a newer release is answered as any release. The check keeps any other record of
  the update steps while the newest tag is the tag it names and is newer than the calling working tree's installed
  tag. From a working tree whose installed tag is not older than the record's tag, a throttled call, and a listing
  whose newest tag is the record's own, answer current, and such a listing replaces the record with current; #93 owns
  keeping its record until the update lands. The check writes the result file before the stamp, so a failure between
  them leaves a stale stamp and the next call lists again.

  Cadence: a caller may run the check as often as it likes. While the stamp is younger than
  update.check_interval_hours hours plus this host's fixed offset of less than an hour, it answers from the record,
  with no network call and no write; otherwise it takes the lock and runs one credential-free git ls-remote of the
  release tags of update.source_url, which fetches nothing. The keeper's tick calls it on every tick and runs the
  update steps on exit 10.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import socket
import subprocess  # nosec B404  # git with a fixed argv (rev-parse, ls-remote, remote get-url), never a shell
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import IO, Collection, Dict, FrozenSet, List, Literal, Optional, Sequence, Tuple

if str(Path(__file__).resolve().parent) not in sys.path:
    # Run as `python scripts/framework_update_check.py`, the interpreter already put this directory first; loaded by
    # path (`importlib.util.spec_from_file_location`), it did not. Either way the settings accessor and the lock
    # primitive beside the script import, as github_wrapper.py imports the accessor.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import framework_settings
import suite_semaphore

LOGGER_NAME = "framework_update_check"
PROGRAM = "framework_update_check.py"
logger = logging.getLogger(name=LOGGER_NAME)

# --- Exit statuses (design D2) --------------------------------------------------------------------------------------
EXIT_CURRENT = 0
EXIT_ERROR = 1
EXIT_USAGE = 2  # argparse's own exit
EXIT_AVAILABLE = 10
EXIT_HELD = 11  # held or in-progress: nothing for the caller to start
EXIT_BUSY = 12
EXIT_OFF = 13
EXIT_NOT_CONFIGURED = 14
EXIT_RECORDED = 0  # record-source

# --- The command line -----------------------------------------------------------------------------------------------
CMD_RECORD_SOURCE = "record-source"
OPTION_FRAMEWORK = "--framework"
ARGUMENT_COMMAND = "command"
COMMAND_METAVAR = "COMMAND"
FRAMEWORK_METAVAR = "PATH"
SOURCE_RECORDED_LINE = "update.source_url recorded"

# --- The files in the shared git directory (design D3) --------------------------------------------------------------
STAMP_FILENAME = "framework-update-stamp"
RESULT_FILENAME = "framework-update.json"
LOCK_FILENAME = "framework-update.lock"
STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"  # UTC, the format of suite_semaphore.UTC_STAMP_FORMAT
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_END = "\n"
JSON_INDENT = 2
LOCK_FILE_MODE = 0o600
MARKER_FILENAME = "FRAMEWORK_COMMIT"
MARKER_PATHS: Tuple[Path, ...] = (Path(".claude") / MARKER_FILENAME, Path(".kiro") / MARKER_FILENAME)
MARKER_TAG_FIELD = 2

# --- The installer lock's hold (#171 design D2) -----------------------------------------------------------------------
#: The installer lock in the working tree, relative to the project root: a `str`, which `framework_installer.lock`
#: takes as its `LOCK_PATH`, so the check, `file` and the engine name one file.
LOCK_RELATIVE = "config/framework-lock.json"
#: The lock's member that lists the release tags it holds.
FIELD_HELD_RELEASES = "held_releases"

# --- The throttle (design D4) ---------------------------------------------------------------------------------------
SECONDS_PER_HOUR = 60 * 60
OFFSET_SPAN_SECONDS = SECONDS_PER_HOUR  # the offset lies in [0, OFFSET_SPAN_SECONDS)
OFFSET_DIGEST_NAME = "sha256"
OFFSET_DIGEST_BYTES = 8
OFFSET_BYTE_ORDER: Literal["big"] = "big"

# --- Release tags (hooklib.RELEASE_TAG_RE, the same pattern) --------------------------------------------------------
RELEASE_TAG_RE = re.compile(pattern=r"v([0-9]{4})\.([0-9]{2})\.([0-9]{2})(?:\.([0-9]+))?", flags=re.ASCII)
CALENDAR_DATE_RE = re.compile(pattern=r"([0-9]{4})-([0-9]{2})-([0-9]{2})", flags=re.ASCII)

# --- The records (design D3) ----------------------------------------------------------------------------------------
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
REASON_COOLDOWN = "cooldown"
REASON_SKIPPED = "skipped"
REASON_HOLD = "hold"
#: The release the working tree's lock holds (#171 design D3): written by the check and by `file`, never kept.
REASON_ROLLED_BACK = "rolled-back"
#: The reasons of a `held` record the update steps write (#93), which the check keeps; it writes `cooldown` and
#: `rolled-back` itself.
UPDATE_STEPS_REASONS: Tuple[str, ...] = (REASON_SKIPPED, REASON_HOLD)
#: The reasons of a valid `held` record of the update steps' members: theirs and `rolled-back` (#171 design D3).
UPDATE_STEPS_SHAPE_REASONS: Tuple[str, ...] = (*UPDATE_STEPS_REASONS, REASON_ROLLED_BACK)
#: The members of each row of design D3's table.
CHECK_MEMBERS: FrozenSet[str] = frozenset({FIELD_STATE, FIELD_TAG, FIELD_INSTALLED})
COOLDOWN_MEMBERS: FrozenSet[str] = CHECK_MEMBERS | {FIELD_REASON, FIELD_UNTIL}
UPDATE_STEPS_HELD_MEMBERS: FrozenSet[str] = frozenset({FIELD_STATE, FIELD_TAG, FIELD_REASON})
IN_PROGRESS_MEMBERS: FrozenSet[str] = frozenset({FIELD_STATE, FIELD_TAG, FIELD_ISSUE, FIELD_WAITING})
EXIT_BY_STATE: Dict[str, int] = {
    STATE_CURRENT: EXIT_CURRENT,
    STATE_AVAILABLE: EXIT_AVAILABLE,
    STATE_HELD: EXIT_HELD,
    STATE_IN_PROGRESS: EXIT_HELD,
}

# --- The lines (design D6) ------------------------------------------------------------------------------------------
SOURCE_LISTED = "listed"
SOURCE_RECORDED = "recorded {stamp}"
NO_RELEASE_TAG = "no release tag"
LINE_CURRENT = "current {tag} ({source})"
LINE_AVAILABLE = "available {tag}; installed {installed} ({source})"
LINE_HELD = "held {tag}: {reason}{until} ({source})"
LINE_UNTIL = " until {until}"
LINE_IN_PROGRESS = "in-progress {tag}: issue #{issue} ({source})"
LINE_BUSY = "busy: another check of this clone is running"
LINE_OFF = "off: update.mode is off; nothing checked"
LINE_NOT_CONFIGURED = "not configured: update.source_url is empty"

# --- Git (design D3, D5) --------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_DIRECTORY_OPTION = "-C"
REV_PARSE_COMMON_DIR: Tuple[str, ...] = (GIT_PROGRAM, "rev-parse", "--git-common-dir")
LISTING_OPTIONS: Tuple[str, ...] = (
    GIT_PROGRAM,
    "-c",
    "credential.helper=",
    "-c",
    "core.askPass=",
    "ls-remote",
    "--tags",
    "--refs",
)
LISTING_PATTERN = "refs/tags/v*"
GET_URL_ARGUMENTS: Tuple[str, ...] = ("remote", "get-url", "origin")
TAGS_PREFIX = "refs/tags/"
LISTING_FIELD_SEPARATOR = "\t"
ASKPASS_VARIABLES: FrozenSet[str] = frozenset({"GIT_ASKPASS", "SSH_ASKPASS"})
TERMINAL_PROMPT_VARIABLE = "GIT_TERMINAL_PROMPT"
TERMINAL_PROMPT_OFF = "0"
REV_PARSE_COMMAND = " ".join(REV_PARSE_COMMON_DIR)
LISTING_COMMAND = f"{GIT_PROGRAM} ls-remote of {framework_settings.KEY_UPDATE_SOURCE_URL}"
GET_URL_COMMAND = " ".join((GIT_PROGRAM, *GET_URL_ARGUMENTS))

# --- The URL (design D2, D5) ----------------------------------------------------------------------------------------
#: The schemes whose user information git sends as the credential (RFC 3986 §3.2; git `credential.c`).
USER_INFORMATION_SCHEME_RE = re.compile(pattern=r"(?:https?|ftps?)://", flags=re.IGNORECASE | re.ASCII)
AUTHORITY_END_CHARACTERS = "/?#"
USER_INFORMATION_END = "@"
OPTION_PREFIX = "-"
TRANSPORT_SEPARATOR = "::"

# --- Messages (they name the key, the step or the file; never the URL) ----------------------------------------------
MESSAGE_NEGATIVE = "{key}: must not be negative"
MESSAGE_OPTION_URL = (
    f"{framework_settings.KEY_UPDATE_SOURCE_URL}: refused: it starts with '{OPTION_PREFIX}', which git would read as "
    "an option"
)
MESSAGE_TRANSPORT_URL = (
    f"{framework_settings.KEY_UPDATE_SOURCE_URL}: refused: it holds '{TRANSPORT_SEPARATOR}', the "
    "<transport>::<address> form with which git starts a remote helper"
)
MESSAGE_USER_INFORMATION_URL = (
    f"{framework_settings.KEY_UPDATE_SOURCE_URL}: refused: it holds user information, which git would send as the "
    "credential; record the URL without it"
)
MESSAGE_NO_RELEASE_TAG = f"{LISTING_COMMAND} lists no release tag"
MESSAGE_TIMED_OUT = "did not finish within {seconds} seconds"
MESSAGE_NOTHING_RECORDED = "; nothing recorded"


# --- Errors ---------------------------------------------------------------------------------------------------------


class UpdateCheckError(Exception):
    """A refused setting, a failed git call or a file the check cannot read or write: the message names the key, the
    step or the file at fault, never the URL. ``details`` holds one line per problem (the message itself when there is
    one), which ``main`` logs one per line."""

    def __init__(self, message: str, details: Optional[Sequence[str]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: Tuple[str, ...] = tuple(details) if details else (message,)


def _reason(*, error: OSError) -> str:
    """The short text of an OS failure: its strerror when it has one, else its message."""
    return error.strerror or str(error) or type(error).__name__


def _folded(*, data: bytes) -> str:
    """`data` as text, its whitespace folded to single spaces (as `framework_settings` folds git's standard error)."""
    return " ".join(data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split())


def _emit(*, text: str) -> None:
    """The check's one line on standard output, as `framework_settings` writes its lines."""
    sys.stdout.write(text + LINE_END)


# --- Release tags (design D2) ---------------------------------------------------------------------------------------


def _calendar_date(*, year: int, month: int, day: int) -> Optional[date]:
    try:
        return date(year=year, month=month, day=day)
    except ValueError:
        return None


def release_tag_key(*, tag: str) -> Optional[Tuple[int, int, int, int]]:
    """`(year, month, day, N)` as integers for a release tag, N = 0 when absent, so tags order as integer tuples;
    None when `tag` does not fully match `RELEASE_TAG_RE` or its date is no calendar date."""
    match = RELEASE_TAG_RE.fullmatch(string=tag)
    if match is None:
        return None
    year, month, day, counter = match.groups()
    if _calendar_date(year=int(year), month=int(month), day=int(day)) is None:
        return None
    return int(year), int(month), int(day), int(counter or 0)


def _required_key(*, tag: str) -> Tuple[int, int, int, int]:
    key = release_tag_key(tag=tag)
    if key is None:
        raise UpdateCheckError(message=f"{tag!r} is not a release tag")
    return key


def tag_date(*, tag: str) -> date:
    """The calendar date a release tag names."""
    year, month, day, _ = _required_key(tag=tag)
    return date(year=year, month=month, day=day)


def _greatest(*, tags: Sequence[str]) -> str:
    return max(tags, key=lambda tag: _required_key(tag=tag))


def marker_text_tag(*, text: str) -> str:
    """The release tag in the third field of the first line of a marker's `text`; "" when that field holds no release
    tag."""
    lines = text.splitlines()
    fields = lines[0].split() if lines else []
    if len(fields) <= MARKER_TAG_FIELD or release_tag_key(tag=fields[MARKER_TAG_FIELD]) is None:
        return ""
    return fields[MARKER_TAG_FIELD]


def _marker_tag(*, root: Path, relative: Path) -> str:
    """The release tag in the third field of the first line of the marker `root/relative`; "" when the file does not
    exist or that field holds no release tag."""
    path = root / relative
    if not path.is_file():
        return ""
    try:
        data = path.read_bytes()
    except OSError as error:
        raise UpdateCheckError(message=f"{relative.as_posix()}: cannot be read: {_reason(error=error)}") from None
    return marker_text_tag(text=data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS))


def installed_tag(*, root: Path) -> str:
    """The greater release tag of the markers in `MARKER_PATHS` under `root`, or "" when neither holds one."""
    found = [tag for tag in (_marker_tag(root=root, relative=relative) for relative in MARKER_PATHS) if tag]
    return _greatest(tags=found) if found else ""


def release_tags(*, listing: bytes) -> List[str]:
    """The release tags of the `<oid> TAB refs/tags/<name>` lines of `git ls-remote`'s output, in listing order; every
    other line and name is left out."""
    names: List[str] = []
    for line in listing.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).splitlines():
        _, separator, ref = line.partition(LISTING_FIELD_SEPARATOR)
        if separator and ref.startswith(TAGS_PREFIX) and release_tag_key(tag=ref[len(TAGS_PREFIX) :]) is not None:
            names.append(ref[len(TAGS_PREFIX) :])
    return names


def newest_tag(*, listing: bytes) -> str:
    """The greatest of the listing's `release_tags`; every other line and name is ignored. A listing with no release
    tag raises."""
    names = release_tags(listing=listing)
    if not names:
        raise UpdateCheckError(message=MESSAGE_NO_RELEASE_TAG)
    return _greatest(tags=names)


# --- The throttle (design D4) ---------------------------------------------------------------------------------------


def machine_offset_seconds(*, host_name: str) -> int:
    """This host's offset in [0, OFFSET_SPAN_SECONDS): the first bytes of the SHA-256 digest of `host_name`, read as a
    big-endian integer. Never `hash()`, whose value for a text changes from one interpreter to the next."""
    digest = hashlib.new(name=OFFSET_DIGEST_NAME, data=host_name.encode(encoding=TEXT_ENCODING)).digest()
    return int.from_bytes(bytes=digest[:OFFSET_DIGEST_BYTES], byteorder=OFFSET_BYTE_ORDER) % OFFSET_SPAN_SECONDS


def _stamp_moment(*, stamp: str) -> Optional[datetime]:
    """The UTC time the stamp's first line names in `STAMP_FORMAT`; None when it does not parse."""
    lines = stamp.splitlines()
    text = lines[0].strip() if lines else ""
    try:
        moment = datetime.strptime(text, STAMP_FORMAT)  # strptime takes its arguments positionally only
    except ValueError:
        return None
    return moment.replace(tzinfo=timezone.utc)


def _within(*, moment: datetime, now: datetime, threshold_seconds: int) -> bool:
    return 0 <= (now - moment).total_seconds() < threshold_seconds


def stamp_is_fresh(*, stamp: str, now: datetime, threshold_seconds: int) -> bool:
    """Whether the stamp names a time not after `now` and less than `threshold_seconds` before it; a stamp that does
    not parse is stale."""
    moment = _stamp_moment(stamp=stamp)
    return moment is not None and _within(moment=moment, now=now, threshold_seconds=threshold_seconds)


def _utc_date(*, now: datetime) -> date:
    return now.astimezone(tz=timezone.utc).date()


def _stamp_text(*, moment: datetime) -> str:
    """`moment` in UTC in `STAMP_FORMAT` (`strftime` takes its format positionally only; a format spec carries it)."""
    return f"{moment.astimezone(tz=timezone.utc):{STAMP_FORMAT}}"


# --- The records (design D3) ----------------------------------------------------------------------------------------


def _is_release_tag(*, value: object) -> bool:
    return isinstance(value, str) and release_tag_key(tag=value) is not None


def is_release_tag(*, value: object) -> bool:
    """The guarded reading of a tag read from a document (#171 design D2): whether `value` is a string that
    `release_tag_key` accepts. A value that is no string, that `release_tag_key` refuses, or on which it raises
    `ValueError` (a counter past the interpreter's limit on the digits of an integer string) is no release tag."""
    if not isinstance(value, str):
        return False
    try:
        return release_tag_key(tag=value) is not None
    except ValueError:
        return False


def _is_installed(*, value: object) -> bool:
    """The `installed` member: a release tag, or "" when no marker holds one."""
    return isinstance(value, str) and (not value or release_tag_key(tag=value) is not None)


def _is_until(*, value: object) -> bool:
    """The `until` member: a `YYYY-MM-DD` calendar date."""
    if not isinstance(value, str):
        return False
    match = CALENDAR_DATE_RE.fullmatch(string=value)
    if match is None:
        return False
    year, month, day = match.groups()
    return _calendar_date(year=int(year), month=int(month), day=int(day)) is not None


def _is_issue(*, value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _held_is_valid(*, record: Dict[str, object], members: FrozenSet[str]) -> bool:
    if record.get(FIELD_REASON) == REASON_COOLDOWN:
        return (
            members == COOLDOWN_MEMBERS
            and _is_installed(value=record[FIELD_INSTALLED])
            and _is_until(value=record[FIELD_UNTIL])
        )
    return members == UPDATE_STEPS_HELD_MEMBERS and record.get(FIELD_REASON) in UPDATE_STEPS_SHAPE_REASONS


def _members_are_valid(*, record: Dict[str, object]) -> bool:
    """Whether the record holds exactly the members of its state's row of design D3, each of its kind."""
    state = record.get(FIELD_STATE)
    members = frozenset(record)
    if state in (STATE_CURRENT, STATE_AVAILABLE):
        return members == CHECK_MEMBERS and _is_installed(value=record[FIELD_INSTALLED])
    if state == STATE_HELD:
        return _held_is_valid(record=record, members=members)
    if state == STATE_IN_PROGRESS:
        return (
            members == IN_PROGRESS_MEMBERS
            and _is_issue(value=record[FIELD_ISSUE])
            and isinstance(record[FIELD_WAITING], bool)
        )
    return False


def _valid_record(*, document: object) -> Optional[Dict[str, object]]:
    if not isinstance(document, dict) or not _is_release_tag(value=document.get(FIELD_TAG)):
        return None
    return document if _members_are_valid(record=document) else None


def read_record(*, path: Path) -> Optional[Dict[str, object]]:
    """The valid record of the result file at `path`; None for a missing file, one that does not decode or parse, and
    an invalid record. A file that exists but cannot be read raises."""
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as error:
        raise UpdateCheckError(message=f"{RESULT_FILENAME}: cannot be read: {_reason(error=error)}") from None
    try:
        document = json.loads(s=data.decode(encoding=TEXT_ENCODING))
    except (ValueError, RecursionError):  # a decode error is a ValueError; nesting past the limit a RecursionError
        return None
    return _valid_record(document=document)


def record_bytes(*, record: Dict[str, object]) -> bytes:
    """The result file's bytes for `record`: JSON with an indent of `JSON_INDENT` and a closing LF (design D3)."""
    return (json.dumps(obj=record, indent=JSON_INDENT) + LINE_END).encode(encoding=TEXT_ENCODING)


# --- The installer lock's hold (#171 design D2) -----------------------------------------------------------------------


def lock_holds(*, data: bytes) -> Tuple[str, ...]:
    """The release tags an installer lock's bytes hold: the entries of the `held_releases` list of a UTF-8 JSON object
    that `is_release_tag` accepts, in the list's order. No member, a member that is no list, a document that is no
    object, and bytes that do not decode or parse (a nesting `RecursionError` included) hold none, as `read_record`
    reads a result file that does not parse."""
    try:
        document = json.loads(s=data.decode(encoding=TEXT_ENCODING))
    except (ValueError, RecursionError):  # a decode error is a ValueError; nesting past the limit a RecursionError
        return ()
    if not isinstance(document, dict):
        return ()
    member = document.get(FIELD_HELD_RELEASES)
    if not isinstance(member, list):
        return ()
    return tuple(entry for entry in member if is_release_tag(value=entry))


def working_tree_holds(*, root: Path) -> Tuple[str, ...]:
    """The release tags the working tree's installer lock `root/LOCK_RELATIVE` holds (#171 design D2), read as
    `_marker_tag` reads a marker: `lock_holds` of its bytes, `()` when the file does not exist. A file that exists but
    cannot be read raises naming it. A file read alone: no process, no socket (AC-1.3)."""
    path = root / LOCK_RELATIVE
    if not path.is_file():
        return ()
    try:
        data = path.read_bytes()
    except OSError as error:
        raise UpdateCheckError(message=f"{LOCK_RELATIVE}: cannot be read: {_reason(error=error)}") from None
    return lock_holds(data=data)


# --- The decision (design D6) ---------------------------------------------------------------------------------------


def _check_record(*, state: str, tag: str, installed: str) -> Dict[str, object]:
    return {FIELD_STATE: state, FIELD_TAG: tag, FIELD_INSTALLED: installed}


def _is_kept(*, record: Dict[str, object], newest: str) -> bool:
    """A record of the update steps for `newest`: `in-progress`, or `held` `skipped` or `hold` (DL-003); never `held`
    `rolled-back`, so every call reads the lock again (#171 design D3)."""
    if record.get(FIELD_TAG) != newest:
        return False
    state = record.get(FIELD_STATE)
    return state == STATE_IN_PROGRESS or (state == STATE_HELD and record.get(FIELD_REASON) in UPDATE_STEPS_REASONS)


def _cooldown_end(*, tag: str, minimum_age_days: int) -> date:
    """The tag's date plus `minimum_age_days` days; a sum past the calendar's end raises, naming the tag and the key."""
    released = tag_date(tag=tag)
    try:
        return released + timedelta(days=minimum_age_days)
    except OverflowError:
        pass
    raise UpdateCheckError(
        message=f"{framework_settings.KEY_UPDATE_MINIMUM_RELEASE_AGE_DAYS}: the date of {tag} plus this many days lies "
        "past the end of the calendar"
    )


def decide(
    *,
    newest: str,
    installed: str,
    record: Optional[Dict[str, object]],
    minimum_age_days: int,
    today: date,
    holds: Collection[str] = (),
) -> Optional[Dict[str, object]]:
    """The record the result file must hold, or None to keep the file as it is (design D6, #171 design D3): `current`
    when `newest` is not newer than `installed` (an absent installed tag is older than any tag); `held` `rolled-back`
    when `newest` is in `holds`, the release tags the working tree's lock holds, whatever `record` and the cooldown;
    None for a record of the update steps for `newest`; `held` `cooldown` while `today` is before the tag's date plus
    `minimum_age_days`; else `available`."""
    newest_key = _required_key(tag=newest)
    installed_key = release_tag_key(tag=installed)
    if installed_key is not None and newest_key <= installed_key:
        return _check_record(state=STATE_CURRENT, tag=newest, installed=installed)
    if newest in holds:
        return {FIELD_STATE: STATE_HELD, FIELD_TAG: newest, FIELD_REASON: REASON_ROLLED_BACK}
    if record is not None and _is_kept(record=record, newest=newest):
        return None
    until = _cooldown_end(tag=newest, minimum_age_days=minimum_age_days)
    if today < until:
        return {
            FIELD_STATE: STATE_HELD,
            FIELD_TAG: newest,
            FIELD_INSTALLED: installed,
            FIELD_REASON: REASON_COOLDOWN,
            FIELD_UNTIL: until.isoformat(),
        }
    return _check_record(state=STATE_AVAILABLE, tag=newest, installed=installed)


def _shown(*, decided: Optional[Dict[str, object]], record: Optional[Dict[str, object]]) -> Dict[str, object]:
    """The record that answers the call: the decided one, or the kept one where `decide` keeps it."""
    shown = decided if decided is not None else record
    if shown is None:
        raise UpdateCheckError(message="the decision kept a result file that holds no record")
    return shown


def exit_status(*, record: Dict[str, object]) -> int:
    """0 for `current`, 10 for `available`, 11 for `held` and `in-progress` (AC-4.5)."""
    state = record.get(FIELD_STATE)
    if not isinstance(state, str) or state not in EXIT_BY_STATE:
        raise UpdateCheckError(message=f"a record of state {state!r} has no exit status")
    return EXIT_BY_STATE[state]


def _line(*, record: Dict[str, object], source: str) -> str:
    """The state's line of design D6 for a valid record."""
    state = record[FIELD_STATE]
    tag = record[FIELD_TAG]
    if state == STATE_CURRENT:
        return LINE_CURRENT.format(tag=tag, source=source)
    if state == STATE_AVAILABLE:
        return LINE_AVAILABLE.format(tag=tag, installed=record[FIELD_INSTALLED] or NO_RELEASE_TAG, source=source)
    if state == STATE_IN_PROGRESS:
        return LINE_IN_PROGRESS.format(tag=tag, issue=record[FIELD_ISSUE], source=source)
    until = LINE_UNTIL.format(until=record[FIELD_UNTIL]) if record[FIELD_REASON] == REASON_COOLDOWN else ""
    return LINE_HELD.format(tag=tag, reason=record[FIELD_REASON], until=until, source=source)


# --- Git ------------------------------------------------------------------------------------------------------------


def common_git_dir(*, root: Path) -> Path:
    """What `git rev-parse --git-common-dir` names for `root`, resolved: a relative answer is relative to the directory
    git ran in (`ci_outage_mode.git_common_dir`). A failure raises."""
    try:
        completed = subprocess.run(  # nosec B603  # git with a fixed argv, no shell
            args=list(REV_PARSE_COMMON_DIR),
            cwd=str(root),
            env=framework_settings.isolated_git_env(),
            capture_output=True,
            stdin=subprocess.DEVNULL,
            check=False,
            timeout=framework_settings.GIT_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        timed_out = MESSAGE_TIMED_OUT.format(seconds=framework_settings.GIT_TIMEOUT_SECONDS)
        raise UpdateCheckError(message=f"{REV_PARSE_COMMAND} {timed_out}") from None
    except OSError as error:
        raise UpdateCheckError(message=f"{REV_PARSE_COMMAND} could not run: {_reason(error=error)}") from None
    if completed.returncode != 0:
        failure = _folded(data=completed.stderr)
        raise UpdateCheckError(message=f"{REV_PARSE_COMMAND} exited {completed.returncode}: {failure}")
    answer = completed.stdout.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).strip()
    if not answer:
        raise UpdateCheckError(message=f"{REV_PARSE_COMMAND} printed no directory")
    common = Path(answer)
    return (common if common.is_absolute() else root / common).resolve()


class _Clone:
    """The project root and the check's three files in its shared git directory (design D3)."""

    __slots__ = ("root", "common", "stamp", "result", "lock")

    def __init__(self, *, root: Path, common: Path) -> None:
        self.root = root
        self.common = common
        self.stamp = common / STAMP_FILENAME
        self.result = common / RESULT_FILENAME
        self.lock = common / LOCK_FILENAME


def listing_env() -> Dict[str, str]:
    """`framework_settings.isolated_git_env()` without an askpass program and with the terminal prompt off: a mapping
    for the one child, never a shell variable."""
    inherited = framework_settings.isolated_git_env()
    env = {name: value for name, value in inherited.items() if name not in ASKPASS_VARIABLES}
    env[TERMINAL_PROMPT_VARIABLE] = TERMINAL_PROMPT_OFF
    return env


def _run_listing(*, argv: List[str], root: Path, output: IO[bytes], errors: IO[bytes]) -> Optional[str]:
    """One `ls-remote` with both streams to the files given, never to pipes (design D5); None when it exits 0, else
    what went wrong."""
    try:
        completed = subprocess.run(  # nosec B603  # git with a fixed argv, the URL one element of it, no shell
            args=argv,
            cwd=str(root),
            env=listing_env(),
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=errors,
            check=False,
            timeout=framework_settings.GIT_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return MESSAGE_TIMED_OUT.format(seconds=framework_settings.GIT_TIMEOUT_SECONDS)
    except OSError as error:
        return f"could not run: {_reason(error=error)}"
    return None if completed.returncode == 0 else f"exited {completed.returncode}"


def _listing(*, clone: _Clone, url: str) -> bytes:
    """The output of design D5's one credential-free `git ls-remote`; a failure raises with git's standard error, read
    from its file, its whitespace folded."""
    argv = [*LISTING_OPTIONS, url, LISTING_PATTERN]
    try:
        with tempfile.TemporaryFile(dir=str(clone.common)) as output:
            with tempfile.TemporaryFile(dir=str(clone.common)) as errors:
                failure = _run_listing(argv=argv, root=clone.root, output=output, errors=errors)
                output.seek(0)  # git's inherited handle moved the shared file position; seek takes it positionally
                errors.seek(0)
                listed = output.read()
                git_errors = _folded(data=errors.read())
    except OSError as error:
        raise UpdateCheckError(message=f"{LISTING_COMMAND}: its output files failed: {_reason(error=error)}") from None
    if failure is not None:
        said = f": {git_errors}" if git_errors else ""
        raise UpdateCheckError(message=f"{LISTING_COMMAND} {failure}{said}")
    return listed


# --- The check (design D2 to D6) ------------------------------------------------------------------------------------

#: The record that answers a call, and its `<source>`: `listed`, or `recorded <stamp time>`.
_Answer = Tuple[Dict[str, object], str]


def _read_stamp(*, path: Path) -> Optional[str]:
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as error:
        raise UpdateCheckError(message=f"{STAMP_FILENAME}: cannot be read: {_reason(error=error)}") from None
    return data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)


def _answer_from_record(
    *, clone: _Clone, now: datetime, threshold_seconds: int, minimum_age_days: int
) -> Optional[_Answer]:
    """The throttle (design D4): a fresh stamp beside a valid record answers from the record, judged against this
    working tree's installed tag and the release tags its lock holds (#171 design D2), and writes nothing; None sends
    the call on to the listing."""
    stamp = _read_stamp(path=clone.stamp)
    moment = None if stamp is None else _stamp_moment(stamp=stamp)
    if moment is None or not _within(moment=moment, now=now, threshold_seconds=threshold_seconds):
        return None
    record = read_record(path=clone.result)
    if record is None:
        return None
    decided = decide(
        newest=str(record[FIELD_TAG]),
        installed=installed_tag(root=clone.root),
        record=record,
        minimum_age_days=minimum_age_days,
        today=_utc_date(now=now),
        holds=working_tree_holds(root=clone.root),
    )
    return _shown(decided=decided, record=record), SOURCE_RECORDED.format(stamp=_stamp_text(moment=moment))


def _listed_answer(*, clone: _Clone, url: str, now: datetime, minimum_age_days: int) -> _Answer:
    """The listing (design D5), the decision (D6) with the release tags the working tree's lock holds (#171 design
    D2), then the result file (unless kept) and the stamp, each replaced atomically, in that order (D3)."""
    newest = newest_tag(listing=_listing(clone=clone, url=url))
    record = read_record(path=clone.result)
    decided = decide(
        newest=newest,
        installed=installed_tag(root=clone.root),
        record=record,
        minimum_age_days=minimum_age_days,
        today=_utc_date(now=now),
        holds=working_tree_holds(root=clone.root),
    )
    if decided is not None:
        framework_settings.write_atomically(path=clone.result, data=record_bytes(record=decided), name=RESULT_FILENAME)
    stamp = f"{_stamp_text(moment=now)}{LINE_END}".encode(encoding=TEXT_ENCODING)
    framework_settings.write_atomically(path=clone.stamp, data=stamp, name=STAMP_FILENAME)
    return _shown(decided=decided, record=record), SOURCE_LISTED


def open_lock(*, path: Path) -> int:
    """A read-write descriptor of the lock file at `path`, created where none was; the caller locks it with
    `suite_semaphore.try_lock` and closes it. A file it cannot open raises naming the file."""
    try:
        return os.open(path=str(path), flags=os.O_RDWR | os.O_CREAT, mode=LOCK_FILE_MODE)
    except OSError as error:
        raise UpdateCheckError(message=f"{LOCK_FILENAME}: cannot be opened: {_reason(error=error)}") from None


def _answer_under_lock(
    *, clone: _Clone, url: str, now: datetime, threshold_seconds: int, minimum_age_days: int
) -> Optional[_Answer]:
    """Design D2 steps 7 to 9: one non-blocking attempt on the lock file (None: another check holds it), the stamp
    judged again, then the listing; the lock is released before the call returns."""
    descriptor = open_lock(path=clone.lock)
    try:
        if not suite_semaphore.try_lock(fd=descriptor):
            return None
        try:
            answered = _answer_from_record(
                clone=clone, now=now, threshold_seconds=threshold_seconds, minimum_age_days=minimum_age_days
            )
            if answered is not None:
                return answered
            return _listed_answer(clone=clone, url=url, now=now, minimum_age_days=minimum_age_days)
        finally:
            suite_semaphore.unlock(fd=descriptor)
    finally:
        os.close(fd=descriptor)


def _text_setting(*, settings: framework_settings.Settings, key: str) -> str:
    value = settings.value(key=key)
    if not isinstance(value, str):
        raise UpdateCheckError(message=f"{key}: must be a string")
    return value


def _integer_setting(*, settings: framework_settings.Settings, key: str) -> int:
    value = settings.value(key=key)
    if not isinstance(value, int) or isinstance(value, bool):
        raise UpdateCheckError(message=f"{key}: must be an integer")
    return value


def url_refusals(*, url: str) -> List[str]:
    """Design D5's URL rules: an option-like start, the transport form and user information, each refusal's message in
    that order, naming the key and never the URL; nothing for a URL none of them refuses."""
    problems: List[str] = []
    if url.startswith(OPTION_PREFIX):
        problems.append(MESSAGE_OPTION_URL)
    if TRANSPORT_SEPARATOR in url:
        problems.append(MESSAGE_TRANSPORT_URL)
    if strip_user_information(url=url) != url:
        problems.append(MESSAGE_USER_INFORMATION_URL)
    return problems


def _refusals(*, url: str, interval_hours: int, minimum_age_days: int) -> List[str]:
    """Design D2 step 4 and D5: each refused setting, naming its key and never its value."""
    problems = [
        MESSAGE_NEGATIVE.format(key=key)
        for key, value in (
            (framework_settings.KEY_UPDATE_CHECK_INTERVAL_HOURS, interval_hours),
            (framework_settings.KEY_UPDATE_MINIMUM_RELEASE_AGE_DAYS, minimum_age_days),
        )
        if value < 0
    ]
    problems.extend(url_refusals(url=url))
    return problems


def run_check(*, root: Path, now: datetime, host_name: str) -> int:
    """The check (design D2 steps 1 to 9): one line on standard output and the exit status of design D6. Steps 1 to 8
    make no network call; a refusal or failure raises `UpdateCheckError` or `framework_settings.SettingsError`."""
    settings = framework_settings.read_settings(root=root, namespaces=(framework_settings.NAMESPACE_UPDATE,))
    if _text_setting(settings=settings, key=framework_settings.KEY_UPDATE_MODE) == framework_settings.UPDATE_MODE_OFF:
        _emit(text=LINE_OFF)
        return EXIT_OFF
    url = _text_setting(settings=settings, key=framework_settings.KEY_UPDATE_SOURCE_URL)
    if not url:
        _emit(text=LINE_NOT_CONFIGURED)
        return EXIT_NOT_CONFIGURED
    interval_hours = _integer_setting(settings=settings, key=framework_settings.KEY_UPDATE_CHECK_INTERVAL_HOURS)
    minimum_age_days = _integer_setting(settings=settings, key=framework_settings.KEY_UPDATE_MINIMUM_RELEASE_AGE_DAYS)
    problems = _refusals(url=url, interval_hours=interval_hours, minimum_age_days=minimum_age_days)
    if problems:
        raise UpdateCheckError(message="; ".join(problems), details=problems)
    clone = _Clone(root=root, common=common_git_dir(root=root))
    threshold_seconds = interval_hours * SECONDS_PER_HOUR + machine_offset_seconds(host_name=host_name)
    answer = _answer_from_record(
        clone=clone, now=now, threshold_seconds=threshold_seconds, minimum_age_days=minimum_age_days
    )
    if answer is None:
        answer = _answer_under_lock(
            clone=clone, url=url, now=now, threshold_seconds=threshold_seconds, minimum_age_days=minimum_age_days
        )
    if answer is None:
        _emit(text=LINE_BUSY)
        return EXIT_BUSY
    record, source = answer
    _emit(text=_line(record=record, source=source))
    return exit_status(record=record)


# --- record-source (design D2) --------------------------------------------------------------------------------------


def strip_user_information(*, url: str) -> str:
    """`url` without its user information when its scheme, matched without regard to case, is http, https, ftp or
    ftps: the text after `://` up to and including the last `@` before the next `/`, `?` or `#`, or the end (RFC 3986
    §3.2; git `credential.c` `credential_from_url_1`). Any other text is returned as it is."""
    scheme = USER_INFORMATION_SCHEME_RE.match(string=url)
    if scheme is None:
        return url
    rest = url[scheme.end() :]
    ends = [index for index in (rest.find(character) for character in AUTHORITY_END_CHARACTERS) if index >= 0]
    authority = rest[: min(ends)] if ends else rest
    at = authority.rfind(USER_INFORMATION_END)
    if at < 0:
        return url
    return url[: scheme.end()] + rest[at + len(USER_INFORMATION_END) :]


def _origin_text(*, data: bytes) -> str:
    """The first line of `get-url`'s output; text that is not UTF-8, or no URL, raises without quoting it."""
    try:
        text = data.decode(encoding=TEXT_ENCODING)
    except UnicodeDecodeError:
        text = ""
    lines = text.splitlines()
    url = lines[0].strip() if lines else ""
    if not url:
        raise UpdateCheckError(message=f"{GET_URL_COMMAND} printed no URL in UTF-8{MESSAGE_NOTHING_RECORDED}")
    return url


def _origin_url(*, root: Path, framework: Path) -> str:
    """`git -C <framework> remote get-url origin`, its output captured and never printed or logged; a failure raises
    naming the step and git's exit status, never git's output."""
    try:
        completed = subprocess.run(  # nosec B603  # git with a fixed argv, no shell
            args=[GIT_PROGRAM, GIT_DIRECTORY_OPTION, str(framework), *GET_URL_ARGUMENTS],
            cwd=str(root),
            env=framework_settings.isolated_git_env(),
            capture_output=True,
            stdin=subprocess.DEVNULL,
            check=False,
            timeout=framework_settings.GIT_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        timed_out = MESSAGE_TIMED_OUT.format(seconds=framework_settings.GIT_TIMEOUT_SECONDS)
        raise UpdateCheckError(message=f"{GET_URL_COMMAND} {timed_out}{MESSAGE_NOTHING_RECORDED}") from None
    except OSError as error:
        reason = _reason(error=error)
        raise UpdateCheckError(message=f"{GET_URL_COMMAND} could not run: {reason}{MESSAGE_NOTHING_RECORDED}") from None
    if completed.returncode != 0:
        raise UpdateCheckError(message=f"{GET_URL_COMMAND} exited {completed.returncode}{MESSAGE_NOTHING_RECORDED}")
    return _origin_text(data=completed.stdout)


def record_source(*, root: Path, framework: Path) -> int:
    """Store the `origin` URL of the framework clone at `framework`, its user information removed, as
    `update.source_url` of the project at `root`; print `SOURCE_RECORDED_LINE` and return `EXIT_RECORDED`. A failed
    `get-url` raises before anything is written."""
    url = strip_user_information(url=_origin_url(root=root, framework=framework))
    framework_settings.set_value(root=root, key=framework_settings.KEY_UPDATE_SOURCE_URL, text=url)
    _emit(text=SOURCE_RECORDED_LINE)
    return EXIT_RECORDED


# --- The command line -----------------------------------------------------------------------------------------------


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROGRAM,
        description="The daily framework update check of this clone; with record-source, record update.source_url.",
    )
    commands = parser.add_subparsers(dest=ARGUMENT_COMMAND, metavar=COMMAND_METAVAR)
    recorder = commands.add_parser(
        name=CMD_RECORD_SOURCE,
        help="record update.source_url from the origin of the framework clone, its user information removed",
        description="Record update.source_url from the origin of the framework clone, its user information removed.",
    )
    recorder.add_argument(OPTION_FRAMEWORK, required=True, metavar=FRAMEWORK_METAVAR, help="the framework clone")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """The check with no argument, or `record-source --framework <path>`, on the framework root of the working
    directory, the project root, which `framework_settings.framework_roots` resolves once after the arguments parse:
    the root a usable root record names (issue #182, design D9), else the working directory. A refused setting, a root
    record that names no usable root, or a failure is logged one detail per line, with no traceback, and exits
    `EXIT_ERROR`; a usage error exits `EXIT_USAGE` (argparse's own exit)."""
    arguments = _parser().parse_args(args=None if argv is None else list(argv))
    working = Path.cwd()
    try:
        roots = framework_settings.framework_roots(start=working, default=working)
        if arguments.command == CMD_RECORD_SOURCE:
            return record_source(root=roots.framework, framework=Path(arguments.framework))
        return run_check(root=roots.framework, now=datetime.now(tz=timezone.utc), host_name=socket.gethostname())
    except (framework_settings.SettingsError, UpdateCheckError) as error:
        for detail in error.details:
            logger.error("%s", detail)
        return EXIT_ERROR


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
