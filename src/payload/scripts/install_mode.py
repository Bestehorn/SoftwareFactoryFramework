"""install_mode.py - the install mode of one clone, the local writes of the no-commit install (issue #177), and the
commands of the companion repository that holds the work products (issue #174).

Installed from ``src/payload/scripts/install_mode.py`` to ``scripts/install_mode.py``, beside ``framework_settings.py``,
``framework_update_check.py`` and ``suite_semaphore.py``; it imports all three from its own directory, the last for the
companion's lock, as ``framework_update_check.py`` imports the first and the last. Standard library only, Python 3.9+.
Importing it puts its own directory on ``sys.path`` and configures no logging. Setup runs the copy in its staging
export of the pinned release, before anything of the framework exists in the target; every other caller runs
``scripts/install_mode.py``. The working directory is the project root.

USAGE (from the project root)
  python scripts/install_mode.py get
      prints one line: the mode the record holds; with no record, committed where .claude/FRAMEWORK_COMMIT exists,
      else not-installed
  python scripts/install_mode.py set --mode {committed,no-commit}
      writes the record, replacing one that exists; prints "recorded <mode>"
  python scripts/install_mode.py exclude ENTRY...
      appends, once each and in the order given, every ENTRY the clone's exclude file does not hold as a whole line;
      prints "excluded <entry>" for each entry appended, and writes nothing when every entry is present
  python scripts/install_mode.py marker --line "<commit sha> <YYYY-MM-DD> <release tag>"
      excludes /.claude/FRAMEWORK_COMMIT, then writes LINE and a line feed to .claude/FRAMEWORK_COMMIT; prints
      "wrote .claude/FRAMEWORK_COMMIT"
  python scripts/install_mode.py instructions --from FILE
      excludes /CLAUDE.local.md, then writes CLAUDE.local.md: the line @AGENTS.md and an empty line first where the
      root holds a file AGENTS.md and no line of FILE is exactly @AGENTS.md, then FILE's text with a final line feed;
      CLAUDE.md is never touched; prints "wrote CLAUDE.local.md"
  python scripts/install_mode.py companion show
      from any checkout of the clone: prints one line, the companion checkout the clone's root record
      (framework-root.json, ``framework_settings.framework_roots``) names, with forward slashes; with no record, exit
      10 and nothing printed
  python scripts/install_mode.py companion commit --message-file FILE [--spec SLUG] [--target CHECKOUT]
      from any checkout of a bound clone, CHECKOUT (default: the working directory) a checkout of the same clone: under
      the lock, with --spec, writes .claude/specs/SLUG/target.json in the companion for CHECKOUT; then commits, with
      FILE's text as the message, the spec directory and each memory path git status lists there (the ledger, the
      lessons, the map, docs/archive/, config/framework.json, config/delivery.json), naming them, so a path another
      session staged stays staged and out; prints "committed <commit>", or "nothing to commit" where none changed.
      Then it fetches the companion's origin, merges its branch where that is not an ancestor of HEAD (a merge this
      call started that stops is aborted) and pushes HEAD to it; prints "pushed <branch>". FILE is read as UTF-8, its
      byte-order mark and one final line end dropped (clients/common/docs/wrapper-text.md)

READER (no command line: ``run_checks.py`` and ``run_tests.py`` call it in the no-commit mode, issue #180)
  hidden_paths(clone=...)
      the paths of the hidden install, read from the exclude file, which is never written: each whole line that decodes
      as UTF-8, starts with "/" and holds none of "*", "?", "[" and "\\", its leading "/" and one trailing "/" dropped,
      where the rest is not empty and names an existing file or directory whose resolved path lies strictly below the
      resolved root; in the file's order, each once, relative to the root; no exclude file gives none

FILES (in the clone's git common directory, the one ``git rev-parse --git-common-dir`` names: never committed, and the
same for the main checkout and every linked worktree)
  framework-install-mode.json  the mode record: one JSON object, indent 2 and a line feed, written atomically, whose
                               "mode" is "committed" or "no-commit"; a reader takes "mode" and ignores every other
                               member. A record that is not UTF-8 JSON, not an object, or whose "mode" is missing or
                               another value is an error naming the file: ``get`` never falls back past it.
  info/exclude                 the clone's exclude file, read by git for every worktree of the clone; a whole line is
                               a line's bytes, a last line with no line feed included, one carriage return at its end
                               dropped. Every byte it held is kept, a line feed added first where its last line has
                               none.

FILES OF THE COMPANION (the checkout the clone's root record names, issue #174)
  companion.lock               in the companion's git common directory: it holds nothing. companion commit opens it as
                               ``framework_update_check.open_lock`` opens its lock and takes it with
                               ``suite_semaphore.try_lock``, retried with a pause until LOCK_WAIT_SECONDS end, so one
                               command at a time commits in the checkout
  .claude/specs/<slug>/target.json
                               the spec's target record, committed with the spec: one JSON object, indent 2 and a line
                               feed, written atomically: "target", the target's origin URL without its user
                               information (``framework_update_check.strip_user_information``, then the <user>@ of an
                               ssh:// or scp-like URL removed); "ref", the checkout's refs/heads/ name; "commit", its
                               HEAD. Rewritten by every companion commit --spec

REFUSALS (each before any write)
  exclude       an entry that is empty, has leading or trailing whitespace, holds a line break or a backslash, or
                starts with "#" (a comment) or "!" (a negation); one refused entry writes none
  marker        a LINE that is not exactly three fields separated by single spaces: a full lowercase hexadecimal
                commit sha, a date ``framework_update_check.CALENDAR_DATE_RE`` fully matches and a release tag
                ``framework_update_check.RELEASE_TAG_RE`` fully matches
  marker, instructions
                a target path ``git ls-files`` lists (a tracked file is never written); instructions: FILE missing,
                unreadable or empty
  companion commit
                every reason listed: no root record for CHECKOUT, or one naming no usable root; CHECKOUT not a checkout
                of the working directory's clone, on no branch, or of a clone without origin; with --spec, a branch
                with no commit, and a SLUG that is not one path part with no drive and no anchor, is ".", ".." or
                "_workflow", or names no directory directly under the companion's .claude/specs; FILE unreadable, not
                UTF-8 or holding no text. Then, before any write: the lock not taken within the wait, and a merge in
                progress in the companion (MERGE_HEAD)

EXIT CODES  0 done; 1 an install-mode error (each problem on standard error, no traceback): a refusal, a failed git
add or commit (the paths the add staged unstaged unless MERGE_HEAD is present); 2 a usage error (argparse's own exit);
3 companion commit committed, not pushed: a failed fetch or push, or a merge git refused or that stopped (aborted, and
standard error names the merge to resolve and every conflicted path), the commit kept; 10 companion show found no
companion bound.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import logging
import os
import re
import subprocess  # nosec B404  # git with a fixed argv (rev-parse, ls-files, the companion's git), never a shell
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator, List, Optional, Sequence, Tuple, TypeVar

if str(Path(__file__).resolve().parent) not in sys.path:
    # Run as `python scripts/install_mode.py`, the interpreter already put this directory first; loaded by path, it
    # did not. Either way the settings accessor, the update check and the lock primitive beside the script import.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import framework_settings
import framework_update_check
import suite_semaphore

LOGGER_NAME = "install_mode"
PROGRAM = "install_mode.py"
logger = logging.getLogger(name=LOGGER_NAME)

# --- Exit codes (as framework_settings.py) --------------------------------------------------------------------------
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2  # argparse's own exit
EXIT_NOT_PUSHED = 3  # companion commit: committed, not pushed (issue #174 design D5)
EXIT_NOT_BOUND = 10  # companion show: no companion bound (issue #174 design D5)

# --- The record (design D2) -----------------------------------------------------------------------------------------
RECORD_FILENAME = "framework-install-mode.json"
FIELD_MODE = "mode"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
MODES: Tuple[str, ...] = (MODE_COMMITTED, MODE_NO_COMMIT)
STATE_NOT_INSTALLED = "not-installed"
JSON_INDENT = 2

# --- The files (design D3) ------------------------------------------------------------------------------------------
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_END = "\n"
LINE_FEED = b"\n"
CARRIAGE_RETURN = b"\r"
NO_BYTES = b""
INFO_DIR_NAME = "info"
EXCLUDE_FILENAME = "exclude"
CLAUDE_DIR_NAME = ".claude"
MARKER_RELATIVE = f"{CLAUDE_DIR_NAME}/{framework_update_check.MARKER_FILENAME}"
LOCAL_INSTRUCTIONS = "CLAUDE.local.md"
AGENTS_FILE = "AGENTS.md"
IMPORT_LINE = f"@{AGENTS_FILE}".encode(encoding=TEXT_ENCODING)
ENTRY_ANCHOR = "/"
MARKER_ENTRY = f"{ENTRY_ANCHOR}{MARKER_RELATIVE}"
INSTRUCTIONS_ENTRY = f"{ENTRY_ANCHOR}{LOCAL_INSTRUCTIONS}"

# --- The entries `exclude` refuses (design D3) ----------------------------------------------------------------------
LINE_BREAKS: Tuple[str, ...] = ("\n", "\r")
BACKSLASH = "\\"
COMMENT_START = "#"
NEGATION_START = "!"

# --- The hidden paths (issue #180, design D2) -----------------------------------------------------------------------
#: What keeps an anchored line from naming one path: git's wildcards and the backslash.
UNHIDDEN_CHARACTERS: Tuple[str, ...] = ("*", "?", "[", BACKSLASH)
DIRECTORY_SUFFIX = "/"

# --- The marker line (design D3) ------------------------------------------------------------------------------------
MARKER_FIELD_SEPARATOR = " "
MARKER_FIELD_COUNT = 3
#: A full commit name, SHA-1 or SHA-256, lowercase (`framework_update_issue.OBJECT_NAME_RE`, the same pattern).
COMMIT_SHA_RE = re.compile(pattern=r"[0-9a-f]{40}(?:[0-9a-f]{24})?", flags=re.ASCII)
MARKER_FIELD_PATTERNS: Tuple[re.Pattern[str], ...] = (
    COMMIT_SHA_RE,
    framework_update_check.CALENDAR_DATE_RE,
    framework_update_check.RELEASE_TAG_RE,
)

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
LS_FILES: Tuple[str, ...] = (GIT_PROGRAM, "ls-files", "-z", "--")
LS_FILES_COMMAND = " ".join(LS_FILES)

# --- The companion (issue #174, design D5, D7 and D8) ---------------------------------------------------------------
#: Design D5's lock, in the companion's git common directory, opened with `framework_update_check`'s file mode.
COMPANION_LOCK_FILENAME = "companion.lock"
#: Design D5's bounded wait for the lock, in seconds. Read at the moment a command waits, so a caller may change it.
LOCK_WAIT_SECONDS = 120.0
LOCK_PAUSE_SECONDS = 0.25
#: Design D8's record of a spec, and its members.
TARGET_RECORD_FILENAME = "target.json"
FIELD_TARGET = "target"
FIELD_REF = "ref"
FIELD_COMMIT = "commit"
SPECS_RELATIVE = f"{CLAUDE_DIR_NAME}/specs"
#: Design D7 step 2: the one-part names a `--spec` may not be.
REFUSED_SLUGS: Tuple[str, ...] = (".", "..", "_workflow")
#: Design D7 step 5's `MEMORY_PATHS`: the ledger, the lessons, the map, the archive and the two settings files.
MEMORY_PATHS: Tuple[str, ...] = (
    "docs/findings-ledger.md",
    "docs/lessons-learned.md",
    "docs/forLLMConsumption.md",
    "docs/archive",
    framework_settings.PROJECT_RELATIVE,
    framework_settings.DELIVERY_RELATIVE,
)
#: Design D5's `--message-file`: strict UTF-8, a leading byte-order mark skipped, one final CR LF or LF dropped (the
#: rule of `clients/common/docs/wrapper-text.md`, as `github_api.text_file.read_text_file` reads a file option).
MESSAGE_ENCODING = "utf-8-sig"
MESSAGE_LINE_ENDS: Tuple[str, ...] = ("\r\n", "\n")
#: Design D8: the URL schemes git reads as ssh (git `connect.c` `get_protocol`), and the start of any URL with a scheme
#: (RFC 3986 §3.1), which is never scp-like.
SSH_SCHEME_RE = re.compile(pattern=r"(?:ssh|git\+ssh|ssh\+git)://", flags=re.IGNORECASE | re.ASCII)
URL_SCHEME_RE = re.compile(pattern=r"[A-Za-z][A-Za-z0-9+.-]*://", flags=re.ASCII)
USER_END = "@"
SCP_PATH_START = ":"
PATH_SEPARATOR = "/"
HEADS_PREFIX = "refs/heads/"
REMOTE_NAME = "origin"
HEAD = "HEAD"
MERGE_HEAD = "MERGE_HEAD"
NUL = "\0"
GIT_SUCCESS = 0
#: The exit status with which `git merge-base --is-ancestor` and `git symbolic-ref -q` answer no.
GIT_ANSWER_NO = 1
GIT_DIRECTORY_OPTION = "-C"
SYMBOLIC_REF_HEAD: Tuple[str, ...] = ("symbolic-ref", "-q", HEAD)
GET_ORIGIN_URL: Tuple[str, ...] = ("remote", "get-url", REMOTE_NAME)
REV_PARSE_HEAD: Tuple[str, ...] = ("rev-parse", HEAD)
VERIFY_QUIET: Tuple[str, ...] = ("rev-parse", "-q", "--verify")
COMMIT_PEEL = "^{commit}"
STATUS_PORCELAIN: Tuple[str, ...] = ("status", "--porcelain", "--untracked-files=normal", "--")
ADD: Tuple[str, ...] = ("add", "--")
COMMIT_FROM_STANDARD_INPUT: Tuple[str, ...] = ("commit", "-F", "-", "--")
RESET_PATHS: Tuple[str, ...] = ("reset", "-q", "--")
FETCH: Tuple[str, ...] = ("fetch", "--no-auto-gc", REMOTE_NAME)
IS_ANCESTOR: Tuple[str, ...] = ("merge-base", "--is-ancestor")
MERGE: Tuple[str, ...] = ("merge", "--no-edit")
MERGE_ABORT: Tuple[str, ...] = ("merge", "--abort")
UNMERGED_PATHS: Tuple[str, ...] = ("diff", "--name-only", "--diff-filter=U", "-z")
PUSH: Tuple[str, ...] = ("push", REMOTE_NAME)

# --- The command line -----------------------------------------------------------------------------------------------
CMD_GET = "get"
CMD_SET = "set"
CMD_EXCLUDE = "exclude"
CMD_MARKER = "marker"
CMD_INSTRUCTIONS = "instructions"
CMD_COMPANION = "companion"
CMD_SHOW = "show"
CMD_COMMIT = "commit"
OPTION_MODE = "--mode"
OPTION_LINE = "--line"
OPTION_FROM = "--from"
OPTION_MESSAGE_FILE = "--message-file"
OPTION_SPEC = "--spec"
OPTION_TARGET = "--target"
ARGUMENT_COMMAND = "command"
ARGUMENT_COMPANION_COMMAND = "companion_command"
ARGUMENT_ENTRIES = "entries"
DEST_SOURCE = "source"
DEST_MESSAGE_FILE = "message_file"
DEST_SPEC = "spec"
DEST_TARGET = "target"
LINE_RECORDED = "recorded {mode}"
LINE_EXCLUDED = "excluded {entry}"
LINE_WROTE = "wrote {path}"
LINE_COMMITTED = "committed {commit}"
LINE_NOTHING_TO_COMMIT = "nothing to commit"
LINE_PUSHED = "pushed {branch}"
LINE_CONFLICTED = "conflicted: {path}"


# --- Errors ---------------------------------------------------------------------------------------------------------


class InstallModeError(Exception):
    """A refused command or a failed step: the base of every error this module raises.

    ``details`` holds one line per problem found (the message itself when there is one problem), which the command
    line logs one per line."""

    def __init__(self, message: str, details: Optional[Sequence[str]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: Tuple[str, ...] = tuple(details) if details else (message,)


class NotAGitRepositoryError(InstallModeError):
    """`git rev-parse` or `git ls-files` failed, timed out or could not run."""


class ModeRecordError(InstallModeError):
    """The mode record is unreadable or malformed (design D2), or a mode to record is no mode."""


class ExcludeEntryError(InstallModeError):
    """An entry `exclude` refuses (design D3)."""


class MarkerLineError(InstallModeError):
    """A LINE `marker` refuses (design D3)."""


class TrackedPathError(InstallModeError):
    """The target tracks the path `marker` or `instructions` would write."""


class LocalWriteError(InstallModeError):
    """A write failed (it wraps `framework_settings.SettingsError`)."""


class CompanionError(InstallModeError):
    """A `companion` command refused or failed (issue #174, design D5): the base of the companion's errors."""


class CompanionRecordError(CompanionError):
    """The root record names no usable companion: `framework_settings.FrameworkRootError`'s message and details."""


class CompanionGitError(CompanionError):
    """A git step of a `companion` command failed outside D7 step 6's integration: its command and git's words."""


class CompanionCommitError(CompanionError):
    """D7 step 6's `git add` or `git commit` failed; what the add staged was unstaged unless `MERGE_HEAD` is present."""


class CompanionNotPushedError(CompanionError):
    """D7 step 6's fetch, merge or push failed: the commit is kept, and the command exits `EXIT_NOT_PUSHED`."""


class CompanionRefusalError(CompanionError):
    """A `companion commit` refused before any write (design D7 steps 1 to 3); ``details`` lists every reason."""


class CompanionNotBoundError(CompanionRefusalError):
    """D7 step 1: no root record names a companion for the target checkout."""


class CompanionTargetError(CompanionRefusalError):
    """D7 step 1: the target checkout is of another clone, on no branch, of a clone without `origin`, or (with
    `--spec`) on a branch with no commit."""


class CompanionSpecError(CompanionRefusalError):
    """D7 step 2: a `--spec` that is not one spec directory of the companion."""


class CompanionMessageError(CompanionRefusalError):
    """D5: a `--message-file` that cannot be read, is not UTF-8 or holds no text."""


class CompanionLockError(CompanionRefusalError):
    """D5: `companion.lock` cannot be opened, or another command held it for the whole bounded wait."""


class CompanionMergeInProgressError(CompanionRefusalError):
    """D7 step 3: a merge is in progress in the companion (`MERGE_HEAD` exists)."""


def _reason(*, error: OSError) -> str:
    """The short text of an OS failure: its strerror when it has one, else its message."""
    return error.strerror or str(error) or type(error).__name__


def _folded(*, data: bytes) -> str:
    """`data` as text, its whitespace folded to single spaces (as `framework_settings` folds git's standard error)."""
    return " ".join(data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split())


def _emit(*, text: str) -> None:
    """One line on standard output, as `framework_settings` writes its lines."""
    sys.stdout.write(text + LINE_END)


# --- The clone ------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Clone:
    """The project root and its clone's git common directory, which holds the record and the exclude file."""

    root: Path
    common: Path

    @classmethod
    def at(cls, *, root: Path) -> Clone:
        """The clone `root` lies in; a directory outside git raises `NotAGitRepositoryError`."""
        try:
            common = framework_update_check.common_git_dir(root=root)
        except framework_update_check.UpdateCheckError as error:
            raise NotAGitRepositoryError(message=error.message, details=error.details) from None
        return cls(root=root, common=common)

    @property
    def record_path(self) -> Path:
        return self.common / RECORD_FILENAME

    @property
    def exclude_path(self) -> Path:
        return self.common / INFO_DIR_NAME / EXCLUDE_FILENAME


def _write(*, path: Path, data: bytes, name: str) -> None:
    """`framework_settings.write_atomically`, its refusal raised as `LocalWriteError`."""
    try:
        framework_settings.write_atomically(path=path, data=data, name=name)
    except framework_settings.SettingsError as error:
        raise LocalWriteError(message=error.message, details=error.details) from None


def _is_tracked(*, clone: Clone, relative: str) -> bool:
    """Whether `git ls-files -z -- <relative>` in the root lists the path; a failure raises."""
    command = f"{LS_FILES_COMMAND} {relative}"
    try:
        completed = subprocess.run(  # nosec B603  # git with a fixed argv, no shell
            args=[*LS_FILES, relative],
            cwd=str(clone.root),
            env=framework_settings.isolated_git_env(),
            capture_output=True,
            stdin=subprocess.DEVNULL,
            check=False,
            timeout=framework_settings.GIT_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        seconds = framework_settings.GIT_TIMEOUT_SECONDS
        raise NotAGitRepositoryError(message=f"{command} did not finish within {seconds} seconds") from None
    except OSError as error:
        raise NotAGitRepositoryError(message=f"{command} could not run: {_reason(error=error)}") from None
    if completed.returncode != 0:
        failure = _folded(data=completed.stderr)
        raise NotAGitRepositoryError(message=f"{command} exited {completed.returncode}: {failure}")
    return bool(completed.stdout)


def _refuse_tracked(*, clone: Clone, relative: str) -> None:
    if _is_tracked(clone=clone, relative=relative):
        raise TrackedPathError(message=f"{relative}: the target tracks it, and a tracked file is never written")


# --- The record (design D2) -----------------------------------------------------------------------------------------


def _record_document(*, data: bytes, name: str) -> object:
    """The record's bytes parsed as UTF-8 JSON; a refusal names the file and never chains the decode error."""
    try:
        text = data.decode(encoding=TEXT_ENCODING)
    except UnicodeDecodeError:
        raise ModeRecordError(message=f"{name}: not UTF-8 text") from None
    try:
        return json.loads(s=text)
    except json.JSONDecodeError as error:
        problem = f"{error.msg} at line {error.lineno}, column {error.colno}"
    except (ValueError, RecursionError) as error:
        problem = type(error).__name__
    raise ModeRecordError(message=f"{name}: not valid JSON: {problem}")


def _recorded_mode(*, path: Path) -> Optional[str]:
    """The `mode` the record at `path` holds; None when there is no record. A malformed record raises."""
    name = str(path)
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as error:
        raise ModeRecordError(message=f"{name}: cannot be read: {_reason(error=error)}") from None
    document = _record_document(data=data, name=name)
    if not isinstance(document, dict):
        raise ModeRecordError(message=f"{name}: must hold one JSON object")
    mode = document.get(FIELD_MODE)
    if not isinstance(mode, str) or mode not in MODES:
        raise ModeRecordError(message=f"{name}: {FIELD_MODE} must be one of {', '.join(MODES)}, not {mode!r}")
    return mode


def read_mode(*, clone: Clone) -> str:
    """The install state: the record's mode; with no record, `committed` where the marker exists under the root, else
    `not-installed`."""
    recorded = _recorded_mode(path=clone.record_path)
    if recorded is not None:
        return recorded
    if (clone.root / MARKER_RELATIVE).exists():
        return MODE_COMMITTED
    return STATE_NOT_INSTALLED


def record_mode(*, clone: Clone, mode: str) -> Path:
    """Write the record holding `mode`, replacing one that exists, and return its path."""
    if mode not in MODES:
        raise ModeRecordError(message=f"{mode!r} is not a mode: the modes are {', '.join(MODES)}")
    text = json.dumps(obj={FIELD_MODE: mode}, indent=JSON_INDENT) + LINE_END
    path = clone.record_path
    _write(path=path, data=text.encode(encoding=TEXT_ENCODING), name=str(path))
    return path


# --- The exclude file (design D3) -----------------------------------------------------------------------------------


def whole_lines(*, data: bytes) -> List[bytes]:
    """The whole lines of `data` as git reads an exclude file: split at each line feed, a last line with no line feed
    included, one carriage return at a line's end dropped."""
    pieces = data.split(sep=LINE_FEED)
    if pieces[-1] == NO_BYTES:
        pieces.pop()
    return [piece[: -len(CARRIAGE_RETURN)] if piece.endswith(CARRIAGE_RETURN) else piece for piece in pieces]


def _entry_problem(*, entry: str) -> Optional[str]:
    """Why `exclude` refuses `entry`, or None for a valid entry."""
    if not entry:
        return "an empty entry"
    if entry != entry.strip():
        return f"{entry!r}: leading or trailing whitespace"
    if any(line_break in entry for line_break in LINE_BREAKS):
        return f"{entry!r}: a line break"
    if BACKSLASH in entry:
        return f"{entry!r}: a backslash"
    if entry.startswith(COMMENT_START):
        return f"{entry!r}: starts with {COMMENT_START!r}, a comment"
    if entry.startswith(NEGATION_START):
        return f"{entry!r}: starts with {NEGATION_START!r}, a negation that would un-exclude a path"
    try:
        entry.encode(encoding=TEXT_ENCODING)
    except UnicodeEncodeError:
        return f"{entry!r}: not valid Unicode text"
    return None


def _refuse_entries(*, entries: Sequence[str]) -> None:
    """Every entry judged first; any refused entry raises one `ExcludeEntryError` listing every refusal."""
    problems = [problem for problem in (_entry_problem(entry=entry) for entry in entries) if problem is not None]
    if problems:
        refused = [f"exclude: refused {problem}" for problem in problems]
        refused.append("exclude: no entry was written")
        raise ExcludeEntryError(message="; ".join(refused), details=refused)


def _exclude_bytes(*, path: Path) -> bytes:
    """The exclude file's bytes; the empty bytes where it does not exist."""
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return NO_BYTES
    except OSError as error:
        raise InstallModeError(message=f"{path}: cannot be read: {_reason(error=error)}") from None


def add_excludes(*, clone: Clone, entries: Sequence[str]) -> List[str]:
    """Append, once each and in the order given, every entry the clone's exclude file does not hold as a whole line,
    keeping every byte the file held; return the entries appended. Nothing is written when every entry is present."""
    _refuse_entries(entries=entries)
    path = clone.exclude_path
    prior = _exclude_bytes(path=path)
    present = set(whole_lines(data=prior))
    appended: List[str] = []
    for entry in entries:
        if entry.encode(encoding=TEXT_ENCODING) not in present and entry not in appended:
            appended.append(entry)
    if not appended:
        return appended
    separator = LINE_FEED if prior and not prior.endswith(LINE_FEED) else NO_BYTES
    added = NO_BYTES.join(entry.encode(encoding=TEXT_ENCODING) + LINE_FEED for entry in appended)
    _write(path=path, data=prior + separator + added, name=str(path))
    return appended


def _named_path(*, line: bytes) -> Optional[str]:
    """The path one whole line of the exclude file names, relative to the root, or None where it names none: it is not
    UTF-8, does not start with `/`, holds one of `UNHIDDEN_CHARACTERS`, or is empty once its leading `/` and one
    trailing `/` are dropped."""
    try:
        text = line.decode(encoding=TEXT_ENCODING)
    except UnicodeDecodeError:
        return None
    if not text.startswith(ENTRY_ANCHOR) or any(character in text for character in UNHIDDEN_CHARACTERS):
        return None
    path = text[len(ENTRY_ANCHOR) :]
    if path.endswith(DIRECTORY_SUFFIX):
        path = path[: -len(DIRECTORY_SUFFIX)]
    return path or None


def _resolved(*, path: Path) -> Path:
    """`path` resolved; a failure raises `InstallModeError` naming it."""
    try:
        return path.resolve()
    except OSError as error:
        raise InstallModeError(message=f"{path}: cannot be resolved: {_reason(error=error)}") from None


def _is_under(*, root: Path, base: Path, relative: str) -> bool:
    """Whether `relative` names an existing file or directory under `root`, whose resolved path is `base`: a path with
    a drive or a root of its own (`//x` once its anchor is dropped) is not, and neither is one whose resolved path is
    not strictly below `base` (`/..`, `/a/../..`), whatever exists there."""
    if Path(relative).anchor:
        return False
    path = root / relative
    if not (path.is_file() or path.is_dir()):
        return False
    return base in _resolved(path=path).parents


def hidden_paths(*, clone: Clone) -> Tuple[str, ...]:
    """The paths of the hidden install, read from the clone's exclude file (issue #180, design D2).

    A missing exclude file gives the empty tuple; an unreadable one raises the `InstallModeError` `_exclude_bytes`
    raises. Each whole line (`whole_lines`) that decodes as UTF-8, starts with `/` and holds none of `*`, `?`, `[` and
    `\\` counts; its leading `/` and one trailing `/` are dropped, and the rest is kept where it is not empty and names
    an existing file or directory under `clone.root`. The result is in the file's order, each path once, as
    `/`-separated paths relative to the root.

    Under the root means the resolved path lies strictly below the resolved root (`_is_under`): a rest that is
    absolute (`//x`) or climbs out of the root (`/..`, `/a/../..`) is not kept, and a path that cannot be resolved
    raises `InstallModeError`."""
    base = _resolved(path=clone.root)
    kept: List[str] = []
    for line in whole_lines(data=_exclude_bytes(path=clone.exclude_path)):
        relative = _named_path(line=line)
        if relative is not None and relative not in kept and _is_under(root=clone.root, base=base, relative=relative):
            kept.append(relative)
    return tuple(kept)


# --- The marker (design D3) -----------------------------------------------------------------------------------------


def _refuse_marker_line(*, line: str) -> None:
    fields = line.split(sep=MARKER_FIELD_SEPARATOR)
    matched = len(fields) == MARKER_FIELD_COUNT and all(
        pattern.fullmatch(string=field) is not None for pattern, field in zip(MARKER_FIELD_PATTERNS, fields)
    )
    if not matched:
        raise MarkerLineError(
            message=f"marker: refused {line!r}: the line is exactly '<full lowercase commit sha> <YYYY-MM-DD> "
            "<release tag>', separated by single spaces; nothing was written"
        )


def write_marker(*, clone: Clone, line: str) -> Path:
    """Exclude `/.claude/FRAMEWORK_COMMIT`, then write `line` and a line feed to the marker; return its path. A
    malformed line or a tracked marker is refused before any write."""
    _refuse_marker_line(line=line)
    _refuse_tracked(clone=clone, relative=MARKER_RELATIVE)
    add_excludes(clone=clone, entries=(MARKER_ENTRY,))
    path = clone.root / MARKER_RELATIVE
    _write(path=path, data=(line + LINE_END).encode(encoding=TEXT_ENCODING), name=MARKER_RELATIVE)
    return path


# --- CLAUDE.local.md (design D3) ------------------------------------------------------------------------------------


def _source_bytes(*, source: Path) -> bytes:
    """FILE's bytes; a FILE that is missing, unreadable, not UTF-8 text or empty is refused."""
    try:
        data = source.read_bytes()
    except OSError as error:
        raise InstallModeError(message=f"instructions: {source}: cannot be read: {_reason(error=error)}") from None
    try:
        data.decode(encoding=TEXT_ENCODING)
    except UnicodeDecodeError:
        raise InstallModeError(message=f"instructions: {source}: not UTF-8 text") from None
    if not data:
        raise InstallModeError(message=f"instructions: {source}: empty, so it holds no root instructions")
    return data


def local_instructions_bytes(*, root: Path, text: bytes) -> bytes:
    """`CLAUDE.local.md`: the line `@AGENTS.md` and an empty line first where `root` holds a file `AGENTS.md` and no
    line of `text` is exactly `@AGENTS.md`, then `text` with a final line feed."""
    imports = (root / AGENTS_FILE).is_file() and IMPORT_LINE not in whole_lines(data=text)
    prefix = IMPORT_LINE + LINE_FEED + LINE_FEED if imports else NO_BYTES
    ending = NO_BYTES if text.endswith(LINE_FEED) else LINE_FEED
    return prefix + text + ending


def write_local_instructions(*, clone: Clone, source: Path) -> Path:
    """Exclude `/CLAUDE.local.md`, then write `CLAUDE.local.md` at the root from `source` (replacing an untracked
    one); return its path. `CLAUDE.md` is never touched. A refused FILE or a tracked `CLAUDE.local.md` is refused
    before any write."""
    text = _source_bytes(source=source)
    _refuse_tracked(clone=clone, relative=LOCAL_INSTRUCTIONS)
    add_excludes(clone=clone, entries=(INSTRUCTIONS_ENTRY,))
    path = clone.root / LOCAL_INSTRUCTIONS
    _write(path=path, data=local_instructions_bytes(root=clone.root, text=text), name=LOCAL_INSTRUCTIONS)
    return path


# --- The companion's git (issue #174, design § Security considerations "Input") -------------------------------------


@dataclass(frozen=True)
class GitRun:
    """One git call of the companion commands: the command as text, its exit status (None where git could not run or
    did not finish, `reason` saying which), and both streams."""

    command: str
    code: Optional[int]
    out: bytes
    err: bytes
    reason: str = ""

    @property
    def succeeded(self) -> bool:
        return self.code == GIT_SUCCESS

    def failure(self) -> str:
        """The failed step: the command and its exit status with git's standard error, its whitespace folded."""
        if self.code is None:
            return f"{self.command} {self.reason}"
        said = _folded(data=self.err)
        stated = f"{self.command} exited {self.code}"
        return f"{stated}: {said}" if said else stated

    def first_line(self) -> str:
        """The first line of standard output, stripped: a ref, a commit name or a URL."""
        lines = self.out.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).splitlines()
        return lines[0].strip() if lines else ""


def run_git(*, directory: Path, args: Sequence[str], remote: bool = False, message: Optional[bytes] = None) -> GitRun:
    """`git -C <directory> <args>`: a fixed argv and no shell, `framework_settings.isolated_git_env()` (a `remote`
    call, the fetch and the push, `framework_update_check.listing_env()`), standard input closed or holding `message`,
    bounded by `framework_settings.GIT_TIMEOUT_SECONDS`. Never raises: a call that cannot run or does not finish is a
    `GitRun` with no exit status."""
    argv = [GIT_PROGRAM, GIT_DIRECTORY_OPTION, str(directory), *args]
    command = " ".join(argv)
    environment = framework_update_check.listing_env() if remote else framework_settings.isolated_git_env()
    try:
        completed = subprocess.run(  # nosec B603  # git with a fixed argv, no shell
            args=argv,
            cwd=str(directory),
            env=environment,
            capture_output=True,
            stdin=subprocess.DEVNULL if message is None else None,
            input=message,
            check=False,
            timeout=framework_settings.GIT_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        reason = f"did not finish within {framework_settings.GIT_TIMEOUT_SECONDS} seconds"
        return GitRun(command=command, code=None, out=NO_BYTES, err=NO_BYTES, reason=reason)
    except OSError as error:
        reason = f"could not run: {_reason(error=error)}"
        return GitRun(command=command, code=None, out=NO_BYTES, err=NO_BYTES, reason=reason)
    return GitRun(command=command, code=completed.returncode, out=completed.stdout, err=completed.stderr)


def _branch_ref(*, checkout: Path) -> Optional[str]:
    """`git symbolic-ref -q HEAD` in `checkout`: its `refs/heads/` name (an unborn branch is a branch), None on no
    branch; another failure raises `CompanionGitError`."""
    named = run_git(directory=checkout, args=SYMBOLIC_REF_HEAD)
    if named.code not in (GIT_SUCCESS, GIT_ANSWER_NO):
        raise CompanionGitError(message=named.failure())
    ref = named.first_line()
    return ref if named.succeeded and ref.startswith(HEADS_PREFIX) else None


def _commit_named(*, checkout: Path, name: str) -> Optional[str]:
    """The full name of the commit `name` names in `checkout` (`git rev-parse -q --verify <name>^{commit}`), None
    where it names none."""
    asked = run_git(directory=checkout, args=(*VERIFY_QUIET, f"{name}{COMMIT_PEEL}"))
    commit = asked.first_line()
    return commit if asked.succeeded and commit else None


def _merge_in_progress(*, companion: Path) -> bool:
    """Whether `git rev-parse -q --verify MERGE_HEAD` succeeds in `companion`: a merge is in progress there."""
    return run_git(directory=companion, args=(*VERIFY_QUIET, MERGE_HEAD)).succeeded


# --- The companion's binding (issue #174, design D5 and D7 step 1) --------------------------------------------------


def _roots(*, start: Path) -> framework_settings.FrameworkRoots:
    """`framework_settings.framework_roots` of `start`; a record naming no usable root raises `CompanionRecordError`
    with `FrameworkRootError`'s message, which names the record."""
    try:
        return framework_settings.framework_roots(start=start, default=start)
    except framework_settings.FrameworkRootError as error:
        raise CompanionRecordError(message=error.message, details=error.details) from None


def _bound_companion(*, working: Path, target: Path) -> Path:
    """D7 step 1's binding: the companion, resolved, that the root record of `target`'s clone names, where that record,
    resolved, is the working directory's, so `target` is a checkout of the working directory's clone."""
    named = _roots(start=target)
    if named.record is None:
        raise CompanionNotBoundError(
            message=f"companion commit: {target} is not bound: no {framework_settings.ROOT_RECORD_FILE_NAME} of its "
            "clone names a companion (companion bind writes it), or it is not the top of a checkout"
        )
    own = _roots(start=working)
    if own.record is None or _resolved(path=own.record) != _resolved(path=named.record):
        raise CompanionTargetError(
            message=f"companion commit: {OPTION_TARGET} {target} is not a checkout of the clone of the working "
            f"directory {working}"
        )
    return _resolved(path=named.framework)


# --- The spec's target record (issue #174, design D8) ---------------------------------------------------------------


def _without_ssh_user(*, url: str) -> str:
    """Design D8's own step: `url` without the `<user>@` before the host of an `ssh://` URL (the text after `://` up to
    and including the last `@` before the next `/`, `?` or `#`) or of an scp-like `<user>@<host>:<path>`, a text with
    no scheme whose part before its first `:` holds no `/` (git-scm.com/docs/git-clone, GIT URLS). A drive letter
    holds no `@`, so a local path is returned as it is, as is every other text."""
    scheme = SSH_SCHEME_RE.match(string=url)
    if scheme is not None:
        rest = url[scheme.end() :]
        found = (rest.find(character) for character in framework_update_check.AUTHORITY_END_CHARACTERS)
        ends = [index for index in found if index >= 0]
        authority = rest[: min(ends)] if ends else rest
        at = authority.rfind(USER_END)
        return url if at < 0 else url[: scheme.end()] + rest[at + len(USER_END) :]
    if URL_SCHEME_RE.match(string=url) is not None:
        return url
    host, colon, path = url.partition(SCP_PATH_START)
    at = host.rfind(USER_END)
    if not colon or PATH_SEPARATOR in host or at < 0:
        return url
    return host[at + len(USER_END) :] + colon + path


def target_url(*, url: str) -> str:
    """Design D8's `target`: `framework_update_check.strip_user_information` of `url`, then `_without_ssh_user`."""
    return _without_ssh_user(url=framework_update_check.strip_user_information(url=url))


@dataclass(frozen=True)
class TargetRecord:
    """Design D8's `target.json` of one spec: the target's `origin` URL without user information, the checkout's
    `refs/heads/` name and the full name of its `HEAD` commit."""

    target: str
    ref: str
    commit: str

    def data(self) -> bytes:
        """One JSON object, indent 2 and a line feed."""
        document = {FIELD_TARGET: self.target, FIELD_REF: self.ref, FIELD_COMMIT: self.commit}
        return (json.dumps(obj=document, indent=JSON_INDENT) + LINE_END).encode(encoding=TEXT_ENCODING)


def _target_ref(*, checkout: Path) -> str:
    """D7 step 1 and D8 `ref`: the checkout's branch; a checkout on no branch is refused."""
    ref = _branch_ref(checkout=checkout)
    if ref is None:
        raise CompanionTargetError(
            message=f"companion commit: {OPTION_TARGET} {checkout} is on no branch (git symbolic-ref -q HEAD names "
            "none), so it has no target ref to record"
        )
    return ref


def _target_origin(*, checkout: Path) -> str:
    """D7 step 1 and D8 `target`: the `origin` URL of the checkout's clone, its user information removed; a clone
    without `origin` is refused. The URL is never printed or logged."""
    asked = run_git(directory=checkout, args=GET_ORIGIN_URL)
    url = asked.first_line()
    if not asked.succeeded or not url:
        raise CompanionTargetError(
            message=f"companion commit: the clone of {OPTION_TARGET} {checkout} has no {REMOTE_NAME}: {asked.failure()}"
        )
    return target_url(url=url)


def _target_commit(*, checkout: Path) -> str:
    """D8 `commit`: `git rev-parse HEAD` in the checkout; a branch with no commit is refused with that step."""
    asked = run_git(directory=checkout, args=REV_PARSE_HEAD)
    commit = asked.first_line()
    if not asked.succeeded or not commit:
        raise CompanionTargetError(
            message=f"companion commit: the branch of {OPTION_TARGET} {checkout} has no commit: {asked.failure()}"
        )
    return commit


def write_target_record(*, companion: Path, spec: str, record: TargetRecord) -> Path:
    """Design D8: write `record` as `<spec>/target.json` under the companion, atomically; return its path."""
    relative = f"{spec}/{TARGET_RECORD_FILENAME}"
    path = companion / relative
    _write(path=path, data=record.data(), name=relative)
    return path


# --- companion commit's refusals (issue #174, design D5 and D7 steps 1 and 2) ---------------------------------------


def _slug_problem(*, slug: str) -> Optional[str]:
    """Why D7 step 2 refuses `slug` by its form, or None."""
    form = Path(slug)
    if form.drive or form.anchor:
        return "holds a drive or an anchor"
    if form.parts != (slug,):
        return "is not one path part"
    if slug in REFUSED_SLUGS:
        return f"is one of {', '.join(REFUSED_SLUGS)}"
    return None


def spec_path(*, companion: Path, slug: str) -> str:
    """D7 step 2: `.claude/specs/<slug>`, relative to the companion, where `slug` is one path part with no drive and no
    anchor, not `.`, `..` or `_workflow`, and `<companion>/.claude/specs/<slug>` resolves to a directory directly
    under `<companion>/.claude/specs`, resolved; any other `slug` raises `CompanionSpecError`."""
    problem = _slug_problem(slug=slug)
    if problem is None:
        specs = _resolved(path=companion / SPECS_RELATIVE)
        directory = _resolved(path=companion / SPECS_RELATIVE / slug)
        if not (directory.is_dir() and directory.parent == specs):
            problem = f"names no directory directly under {specs}"
    if problem is not None:
        raise CompanionSpecError(message=f"companion commit: {OPTION_SPEC} {slug!r} {problem}: it is no spec directory")
    return f"{SPECS_RELATIVE}/{slug}"


def read_message(*, path: Path) -> str:
    """D5's `--message-file`: the file's bytes as UTF-8, a byte-order mark and one final line end dropped; a file that
    cannot be read, is not UTF-8 or holds no text raises `CompanionMessageError`."""
    named = f"companion commit: {OPTION_MESSAGE_FILE} {path}"
    try:
        data = path.read_bytes()
    except OSError as error:
        raise CompanionMessageError(message=f"{named}: cannot be read: {_reason(error=error)}") from None
    try:
        text = data.decode(encoding=MESSAGE_ENCODING)
    except UnicodeDecodeError:
        raise CompanionMessageError(message=f"{named}: not UTF-8 text") from None
    ending = next((line_end for line_end in MESSAGE_LINE_ENDS if text.endswith(line_end)), "")
    text = text[: len(text) - len(ending)]
    if not text.strip():
        raise CompanionMessageError(message=f"{named}: holds no message")
    return text


_Read = TypeVar("_Read")


def _collected(*, problems: List[str], read: Callable[[], _Read]) -> Optional[_Read]:
    """`read()`, or None with every reason of the `InstallModeError` it raised appended to `problems`."""
    try:
        return read()
    except InstallModeError as error:
        problems.extend(error.details)
        return None


@dataclass(frozen=True)
class CommitRequest:
    """A `companion commit` whose refusals of D7 steps 1 and 2 passed: the companion, the spec directory relative to
    it and the record to write there (both None without `--spec`), and the commit message."""

    companion: Path
    spec: Optional[str]
    record: Optional[TargetRecord]
    message: str


def commit_request(*, working: Path, target: Path, slug: Optional[str], message_file: Path) -> CommitRequest:
    """D7 steps 1 and 2 and D5's message file, judged before any write: an unbound or unusable record, or a `target`
    of another clone, refuses at once; every other reason is listed in one `CompanionRefusalError`."""
    companion = _bound_companion(working=working, target=target)
    problems: List[str] = []
    ref = _collected(problems=problems, read=lambda: _target_ref(checkout=target))
    url = _collected(problems=problems, read=lambda: _target_origin(checkout=target))
    spec: Optional[str] = None
    commit: Optional[str] = None
    if slug is not None:
        commit = _collected(problems=problems, read=lambda: _target_commit(checkout=target))
        spec = _collected(problems=problems, read=lambda: spec_path(companion=companion, slug=slug))
    message = _collected(problems=problems, read=lambda: read_message(path=message_file))
    if problems or ref is None or url is None or message is None:
        raise CompanionRefusalError(message="; ".join(problems), details=problems)
    record = TargetRecord(target=url, ref=ref, commit=commit) if spec is not None and commit is not None else None
    return CommitRequest(companion=companion, spec=spec if record is not None else None, record=record, message=message)


# --- The lock (issue #174, design D5) and D7 step 3 -----------------------------------------------------------------


def _open_lock(*, path: Path) -> int:
    """A read-write descriptor of `companion.lock`, created where none was, as `framework_update_check.open_lock`
    opens its lock; a lock that cannot be opened raises `CompanionLockError` naming it."""
    try:
        return os.open(path=str(path), flags=os.O_RDWR | os.O_CREAT, mode=framework_update_check.LOCK_FILE_MODE)
    except OSError as error:
        reason = _reason(error=error)
        raise CompanionLockError(
            message=f"companion: {COMPANION_LOCK_FILENAME} cannot be opened ({path}): {reason}"
        ) from None


def _take_lock(*, descriptor: int, path: Path) -> None:
    """`suite_semaphore.try_lock`, retried with a pause until `LOCK_WAIT_SECONDS`, read now, have passed; then
    `CompanionLockError` naming the lock."""
    wait = LOCK_WAIT_SECONDS
    deadline = time.monotonic() + wait
    while not suite_semaphore.try_lock(fd=descriptor):
        if time.monotonic() >= deadline:
            raise CompanionLockError(
                message=f"companion: {COMPANION_LOCK_FILENAME} ({path}) stayed held by another companion command of "
                f"this checkout for {wait} seconds; nothing was written"
            )
        time.sleep(LOCK_PAUSE_SECONDS)


@contextlib.contextmanager
def companion_lock(*, companion: Path) -> Iterator[Path]:
    """Design D5's lock, held for the block: `companion.lock` in the companion's git common directory, taken by
    `_take_lock`, released and closed when the block ends; the block receives its path."""
    path = Clone.at(root=companion).common / COMPANION_LOCK_FILENAME
    descriptor = _open_lock(path=path)
    try:
        _take_lock(descriptor=descriptor, path=path)
        try:
            yield path
        finally:
            suite_semaphore.unlock(fd=descriptor)
    finally:
        os.close(descriptor)


def _refuse_merge_in_progress(*, companion: Path) -> None:
    """D7 step 3: a merge in progress in the companion (one D9 Step 5 resolves by hand) refuses before any write."""
    if _merge_in_progress(companion=companion):
        raise CompanionMergeInProgressError(
            message=f"companion commit: a merge is in progress in {companion} ({MERGE_HEAD} exists): conclude it "
            f"(git -C {companion} commit) or abort it (git -C {companion} merge --abort), then run companion commit "
            "again; nothing was written or staged"
        )


# --- Commit, integrate, push (issue #174, design D7 steps 5 and 6) --------------------------------------------------


def changed_paths(*, companion: Path, paths: Sequence[str]) -> List[str]:
    """D7 step 5: each of `paths`, in the order given, that `git -C <companion> status --porcelain -- <path>` lists."""
    kept: List[str] = []
    for relative in paths:
        status = run_git(directory=companion, args=(*STATUS_PORCELAIN, relative))
        if not status.succeeded:
            raise CompanionGitError(message=status.failure())
        if status.out.strip():
            kept.append(relative)
    return kept


@dataclass(frozen=True)
class CompanionPush:
    """What D7 step 6 did: the commit it made (None: nothing to commit), and every reason the companion's branch was
    not pushed (none: it was pushed, or the companion's origin already held its `HEAD`)."""

    commit: Optional[str]
    problems: Tuple[str, ...]

    @property
    def pushed(self) -> bool:
        return not self.problems


def _succeeded(*, run: GitRun) -> None:
    if not run.succeeded:
        raise CompanionCommitError(message=run.failure())


def _unstaged(*, companion: Path, paths: Sequence[str]) -> str:
    """After a failed add or commit: `git reset -q -- <paths>` unless `MERGE_HEAD` is present; what happened."""
    if _merge_in_progress(companion=companion):
        return f"{MERGE_HEAD} is present in {companion}, so nothing the add staged was unstaged"
    reset = run_git(directory=companion, args=(*RESET_PATHS, *paths))
    return "what the add staged was unstaged" if reset.succeeded else f"the add's paths stay staged: {reset.failure()}"


def _commit_paths(*, companion: Path, paths: Sequence[str], message: str) -> str:
    """`git add -- <paths>`, then `git commit -F - -- <paths>` with `message` on standard input, so only `paths` are
    committed; the commit's full name. A failed add or commit raises `CompanionCommitError` after `_unstaged`."""
    try:
        _succeeded(run=run_git(directory=companion, args=(*ADD, *paths)))
        data = (message + LINE_END).encode(encoding=TEXT_ENCODING)
        _succeeded(run=run_git(directory=companion, args=(*COMMIT_FROM_STANDARD_INPUT, *paths), message=data))
    except CompanionCommitError as error:
        details = (*error.details, _unstaged(companion=companion, paths=paths), "nothing was committed")
        raise CompanionCommitError(message=error.message, details=details) from None
    commit = _commit_named(checkout=companion, name=HEAD)
    if commit is None:
        raise CompanionGitError(message=f"git -C {companion} rev-parse names no {HEAD} commit after the commit")
    return commit


def _companion_branch(*, companion: Path) -> str:
    ref = _branch_ref(checkout=companion)
    if ref is None:
        raise CompanionNotPushedError(
            message=f"companion: {companion} is on no branch, so nothing was merged or pushed"
        )
    return ref[len(HEADS_PREFIX) :]


def _fetch(*, companion: Path) -> None:
    fetched = run_git(directory=companion, args=FETCH, remote=True)
    if not fetched.succeeded:
        raise CompanionNotPushedError(message=fetched.failure())


def _is_ancestor(*, companion: Path, ancestor: str) -> bool:
    """Whether `ancestor` is an ancestor of the companion's `HEAD` (`git merge-base --is-ancestor`)."""
    judged = run_git(directory=companion, args=(*IS_ANCESTOR, ancestor, HEAD))
    if judged.code not in (GIT_SUCCESS, GIT_ANSWER_NO):
        raise CompanionNotPushedError(message=judged.failure())
    return judged.succeeded


def _conflicted_paths(*, companion: Path) -> List[str]:
    """A `conflicted:` line for each path a stopped merge left unmerged (`git diff --name-only --diff-filter=U -z`)."""
    listed = run_git(directory=companion, args=UNMERGED_PATHS)
    if not listed.succeeded:
        return [f"the conflicted paths cannot be listed: {listed.failure()}"]
    names = listed.out.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split(sep=NUL)
    return [LINE_CONFLICTED.format(path=name) for name in names if name]


def _stopped_merge(*, companion: Path, remote: str) -> List[str]:
    """After a merge this call started stopped: the conflicted paths, read first, then `git merge --abort`, so no merge
    of this call is left in progress, and the merge to resolve by hand."""
    conflicted = _conflicted_paths(companion=companion)
    aborted = run_git(directory=companion, args=MERGE_ABORT)
    outcome = "the merge stopped and was aborted" if aborted.succeeded else f"the merge stopped: {aborted.failure()}"
    resolve = f"the merge to resolve: git -C {companion} {' '.join(MERGE)} {remote}"
    return [outcome, resolve, *conflicted]


def _merge(*, companion: Path, remote: str) -> None:
    """D7 step 6's merge of the fetched branch. A merge git refuses (at its pre-merge check, or because one was already
    in progress) is not aborted; one this call started that stops (no `MERGE_HEAD` before, one after) is. Any failure
    raises `CompanionNotPushedError`."""
    in_progress = _merge_in_progress(companion=companion)
    merged = run_git(directory=companion, args=(*MERGE, remote))
    if merged.succeeded:
        return
    if in_progress or not _merge_in_progress(companion=companion):
        raise CompanionNotPushedError(message=f"{merged.failure()}; nothing was merged")
    details = (merged.failure(), *_stopped_merge(companion=companion, remote=remote))
    raise CompanionNotPushedError(message=details[0], details=details)


def _push(*, companion: Path, branch: str) -> None:
    pushed = run_git(directory=companion, args=(*PUSH, f"{HEAD}:{HEADS_PREFIX}{branch}"), remote=True)
    if not pushed.succeeded:
        raise CompanionNotPushedError(message=pushed.failure())
    _emit(text=LINE_PUSHED.format(branch=branch))


def _integrate_and_push(*, companion: Path) -> Tuple[str, ...]:
    """D7 step 6 from its fetch: fetch the companion's origin; merge `refs/remotes/origin/<branch>` where it exists and
    is not an ancestor of `HEAD`; push `HEAD` where that branch is absent or is not `HEAD`. Every reason the branch was
    not pushed; none when it was, or the origin already held `HEAD`."""
    try:
        branch = _companion_branch(companion=companion)
        _fetch(companion=companion)
        remote = f"{framework_settings.REMOTE_REFS_PREFIX}{REMOTE_NAME}/{branch}"
        fetched = _commit_named(checkout=companion, name=remote)
        if fetched is not None and not _is_ancestor(companion=companion, ancestor=fetched):
            _merge(companion=companion, remote=remote)
        if fetched is None or fetched != _commit_named(checkout=companion, name=HEAD):
            _push(companion=companion, branch=branch)
    except (CompanionNotPushedError, CompanionGitError) as error:
        return error.details
    return ()


def commit_and_push(*, companion: Path, paths: Sequence[str], message: str) -> CompanionPush:
    """Design D7 step 6, the one step `companion commit` and `companion bind` (D6 steps 5 and 6) share: commit `paths`
    with `message` and print `committed <commit>`, or print `nothing to commit` where `paths` is empty; then fetch,
    merge and push (`_integrate_and_push`), printing `pushed <branch>`. A failed add or commit raises
    `CompanionCommitError`; a failed fetch, merge or push is the result's `problems`, the commit kept."""
    commit: Optional[str] = None
    if paths:
        commit = _commit_paths(companion=companion, paths=paths, message=message)
        _emit(text=LINE_COMMITTED.format(commit=commit))
    else:
        _emit(text=LINE_NOTHING_TO_COMMIT)
    return CompanionPush(commit=commit, problems=_integrate_and_push(companion=companion))


def _not_pushed_status(*, result: CompanionPush, companion: Path) -> int:
    """`EXIT_OK` for a pushed result; else each problem logged, then the commit kept, and `EXIT_NOT_PUSHED`."""
    if result.pushed:
        return EXIT_OK
    for problem in result.problems:
        logger.error("%s", problem)
    kept = f"the commit {result.commit} is kept" if result.commit is not None else "nothing new was committed"
    logger.error("%s", f"companion: {kept} in {companion}, not pushed; run companion commit again to push it")
    return EXIT_NOT_PUSHED


# --- The command line -----------------------------------------------------------------------------------------------


def _command_get(*, arguments: argparse.Namespace, root: Path) -> int:
    _emit(text=read_mode(clone=Clone.at(root=root)))
    return EXIT_OK


def _command_set(*, arguments: argparse.Namespace, root: Path) -> int:
    record_mode(clone=Clone.at(root=root), mode=arguments.mode)
    _emit(text=LINE_RECORDED.format(mode=arguments.mode))
    return EXIT_OK


def _command_exclude(*, arguments: argparse.Namespace, root: Path) -> int:
    for entry in add_excludes(clone=Clone.at(root=root), entries=arguments.entries):
        _emit(text=LINE_EXCLUDED.format(entry=entry))
    return EXIT_OK


def _command_marker(*, arguments: argparse.Namespace, root: Path) -> int:
    write_marker(clone=Clone.at(root=root), line=arguments.line)
    _emit(text=LINE_WROTE.format(path=MARKER_RELATIVE))
    return EXIT_OK


def _command_instructions(*, arguments: argparse.Namespace, root: Path) -> int:
    write_local_instructions(clone=Clone.at(root=root), source=Path(arguments.source))
    _emit(text=LINE_WROTE.format(path=LOCAL_INSTRUCTIONS))
    return EXIT_OK


def _command_companion_show(*, arguments: argparse.Namespace, root: Path) -> int:
    """Design D5: the companion the clone's root record names, with forward slashes; `EXIT_NOT_BOUND` with none."""
    roots = _roots(start=root)
    if roots.record is None:
        return EXIT_NOT_BOUND
    _emit(text=roots.framework.as_posix())
    return EXIT_OK


def _command_companion_commit(*, arguments: argparse.Namespace, root: Path) -> int:
    """Design D7: the refusals (steps 1 and 2), then under the lock the merge-in-progress refusal (step 3), the
    spec's record (step 4), the changed paths (step 5), and the commit, merge and push (step 6)."""
    target = _resolved(path=root if arguments.target is None else Path(arguments.target))
    request = commit_request(
        working=root, target=target, slug=arguments.spec, message_file=Path(arguments.message_file)
    )
    with companion_lock(companion=request.companion):
        _refuse_merge_in_progress(companion=request.companion)
        paths = list(MEMORY_PATHS)
        if request.spec is not None and request.record is not None:
            write_target_record(companion=request.companion, spec=request.spec, record=request.record)
            paths.insert(0, request.spec)
        kept = changed_paths(companion=request.companion, paths=paths)
        result = commit_and_push(companion=request.companion, paths=kept, message=request.message)
    return _not_pushed_status(result=result, companion=request.companion)


def _add_command(*, commands: Any, name: str, help_text: str, handler: Callable[..., int]) -> argparse.ArgumentParser:
    parser: argparse.ArgumentParser = commands.add_parser(name=name, help=help_text, description=help_text)
    parser.set_defaults(handler=handler)
    return parser


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROGRAM, description="The install mode of this clone, and the local writes of the no-commit install."
    )
    commands = parser.add_subparsers(dest=ARGUMENT_COMMAND, required=True, metavar="COMMAND")
    _add_command(
        commands=commands,
        name=CMD_GET,
        help_text="print the install state: committed, no-commit or not-installed",
        handler=_command_get,
    )
    setter = _add_command(
        commands=commands, name=CMD_SET, help_text="record the install mode of this clone", handler=_command_set
    )
    setter.add_argument(OPTION_MODE, required=True, choices=MODES, help="the install mode")
    excluder = _add_command(
        commands=commands,
        name=CMD_EXCLUDE,
        help_text="append each entry the clone's exclude file does not hold as a whole line",
        handler=_command_exclude,
    )
    excluder.add_argument(ARGUMENT_ENTRIES, nargs="+", metavar="ENTRY", help="a gitignore line, such as /venv")
    marker = _add_command(
        commands=commands,
        name=CMD_MARKER,
        help_text="exclude and write the untracked .claude/FRAMEWORK_COMMIT",
        handler=_command_marker,
    )
    marker.add_argument(OPTION_LINE, required=True, help="'<commit sha> <YYYY-MM-DD> <release tag>'")
    instructions = _add_command(
        commands=commands,
        name=CMD_INSTRUCTIONS,
        help_text="exclude and write the untracked CLAUDE.local.md from FILE",
        handler=_command_instructions,
    )
    instructions.add_argument(
        OPTION_FROM, dest=DEST_SOURCE, required=True, metavar="FILE", help="the root instructions, outside the target"
    )
    _add_companion_commands(commands=commands)
    return parser


def _add_companion_commands(*, commands: Any) -> None:
    """`companion show` and `companion commit` (issue #174, design D5)."""
    companion: argparse.ArgumentParser = commands.add_parser(
        name=CMD_COMPANION,
        help="the companion repository that holds the work products",
        description="The companion repository that holds the work products of this clone.",
    )
    subcommands = companion.add_subparsers(dest=ARGUMENT_COMPANION_COMMAND, required=True, metavar="COMPANION_COMMAND")
    _add_command(
        commands=subcommands,
        name=CMD_SHOW,
        help_text="print the companion checkout the clone's root record names; exit 10 with none",
        handler=_command_companion_show,
    )
    committer = _add_command(
        commands=subcommands,
        name=CMD_COMMIT,
        help_text="commit the spec and the changed memory files in the companion, merge its origin and push",
        handler=_command_companion_commit,
    )
    committer.add_argument(
        OPTION_MESSAGE_FILE,
        dest=DEST_MESSAGE_FILE,
        required=True,
        metavar="FILE",
        help="the commit message, read as UTF-8 (its byte-order mark and final line end dropped)",
    )
    committer.add_argument(
        OPTION_SPEC, dest=DEST_SPEC, metavar="SLUG", help="the spec directory .claude/specs/SLUG of the companion"
    )
    committer.add_argument(
        OPTION_TARGET,
        dest=DEST_TARGET,
        metavar="CHECKOUT",
        help="the checkout of this clone the spec belongs to (default: the working directory)",
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run one subcommand from the working directory, the project root: 0 done, 1 an install-mode error (each problem
    logged on its own line, no traceback), 2 a usage error (argparse's own exit), 3 `companion commit` committed and
    not pushed, 10 `companion show` found no companion bound."""
    arguments = _parser().parse_args(args=None if argv is None else list(argv))
    try:
        return int(arguments.handler(arguments=arguments, root=Path.cwd()))
    except InstallModeError as error:
        for detail in error.details:
            logger.error("%s", detail)
        return EXIT_ERROR


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
