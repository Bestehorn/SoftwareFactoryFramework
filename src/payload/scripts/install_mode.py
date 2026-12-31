"""install_mode.py - the install mode of one clone, and the local writes of the no-commit install (issue #177).

Installed from ``src/payload/scripts/install_mode.py`` to ``scripts/install_mode.py``, beside ``framework_settings.py``,
``framework_update_check.py`` and ``suite_semaphore.py``; it imports the first two from its own directory, as
``framework_update_issue.py`` imports them. Standard library only, Python 3.9+. Importing it puts its own directory on
``sys.path`` and configures no logging. Setup runs the copy in its staging export of the pinned release, before
anything of the framework exists in the target; every other caller runs ``scripts/install_mode.py``. The working
directory is the project root.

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

REFUSALS (each before any write)
  exclude       an entry that is empty, has leading or trailing whitespace, holds a line break or a backslash, or
                starts with "#" (a comment) or "!" (a negation); one refused entry writes none
  marker        a LINE that is not exactly three fields separated by single spaces: a full lowercase hexadecimal
                commit sha, a date ``framework_update_check.CALENDAR_DATE_RE`` fully matches and a release tag
                ``framework_update_check.RELEASE_TAG_RE`` fully matches
  marker, instructions
                a target path ``git ls-files`` lists (a tracked file is never written); instructions: FILE missing,
                unreadable or empty

EXIT CODES  0 done; 1 an install-mode error (each problem on standard error, no traceback); 2 a usage error
(argparse's own exit).
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import subprocess  # nosec B404  # git with a fixed argv (rev-parse, ls-files), never a shell
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, List, Optional, Sequence, Tuple

if str(Path(__file__).resolve().parent) not in sys.path:
    # Run as `python scripts/install_mode.py`, the interpreter already put this directory first; loaded by path, it
    # did not. Either way the settings accessor and the update check beside the script import.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import framework_settings
import framework_update_check

LOGGER_NAME = "install_mode"
PROGRAM = "install_mode.py"
logger = logging.getLogger(name=LOGGER_NAME)

# --- Exit codes (as framework_settings.py) --------------------------------------------------------------------------
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2  # argparse's own exit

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

# --- The command line -----------------------------------------------------------------------------------------------
CMD_GET = "get"
CMD_SET = "set"
CMD_EXCLUDE = "exclude"
CMD_MARKER = "marker"
CMD_INSTRUCTIONS = "instructions"
OPTION_MODE = "--mode"
OPTION_LINE = "--line"
OPTION_FROM = "--from"
ARGUMENT_COMMAND = "command"
ARGUMENT_ENTRIES = "entries"
DEST_SOURCE = "source"
LINE_RECORDED = "recorded {mode}"
LINE_EXCLUDED = "excluded {entry}"
LINE_WROTE = "wrote {path}"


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
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run one subcommand from the working directory, the project root: 0 done, 1 an install-mode error (each problem
    logged on its own line, no traceback), 2 a usage error (argparse's own exit)."""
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
