"""Tests for scripts/install_mode.py, the mode script of the no-commit install (issue #177, design D2 to D4): the unit
clauses of design § Correctness Properties for AC-2.1, AC-2.2, AC-3.1, AC-3.2, AC-4.1, AC-5.1, AC-5.3 and UB-2;
``hidden_paths``, the paths of the hidden install (issue #180, its design D2 and § Test plan, AC-2.3); the
``disclosure`` member of the mode record (issue #172, its design C2 and § Correctness Properties, AC-6.1 to AC-6.3);
its ``claims`` member, the team's claims place (issue #191, its design C1 and § Correctness Properties, AC-1.1 to
AC-1.3); the Kiro marker (issue #194, its design D1 and D2 and § Testing Strategy "Unit rows", UB-2 and AC-3.1):
``get`` reading ``.kiro/FRAMEWORK_COMMIT`` as a committed install, ``marker --client`` and ``MARKER_OF``; and the
entries file of ``exclude`` (issue #231, its change.md § Tests "Unit", AC-1.1, AC-1.2, AC-3 and UB-2): ``exclude
--entries-file FILE`` judged against the positional call, its refusals, and the drive path Git Bash makes of an
argument that starts with ``/``.

Loading: every row loads ``src/payload/scripts/install_mode.py`` by path inside the test function, after asserting that
the file is one (``load_script``), under a name of its own that ``sys.modules`` holds until the test ends (``Clone`` is
a dataclass, and ``dataclasses`` reads a class's module from there), as ``test_framework_update_issue.load_by_path``
does, and reads each name only after an ``assert hasattr`` naming it. The AC-2.2 property loads it the same way inside
its ``@given`` body, through ``pytest.MonkeyPatch.context()``. A missing script fails each row on that assertion, never
at collection. The #172 rows that call ``read_disclosure`` assert it after ``main``, ``Clone`` and ``ModeRecordError``
(``load_disclosure_reader``); the #172 row that calls ``record_mode`` with a disclosure that is no answer, which
``set``'s ``--disclosure`` choices never pass on, asserts ``Clone``, ``ModeRecordError`` and ``record_mode``; the other
#172 rows run ``set`` and ``get`` through ``main`` alone, so an option the parser does not take ends in argparse's usage
exit, 2, which their exit-status assertion reads. The #191 rows do the same with ``--claims``: each runs ``main`` and
asserts its exit status first, and the rows that call ``read_claims`` assert it after that (``MISSING_READ_CLAIMS``).
The #194 rows that run ``marker --client`` do the same; the #194 row that reads ``MARKER_OF`` asserts it, then
``framework_update_check``, the script's own import of the update check, whose ``MARKER_PATHS`` it compares
``MARKER_OF`` with (issue #194 design D1).

Seams: ``main(argv=...)`` runs one command in-process from the working directory, the project root (design D1); its
standard output is captured with ``contextlib.redirect_stdout``, since ``_emit`` writes to ``sys.stdout`` as
``framework_settings._emit`` does, and its errors are logged and read through ``caplog`` (design D3). The AC-2.2
write-failure rows replace the module attribute ``add_excludes`` with a function that raises ``LocalWriteError``. The
#180 rows call ``hidden_paths(clone=Clone.at(root=...))`` with no command line, so ``Clone.at`` runs the real ``git
rev-parse --git-common-dir``; the #180 resolution-failure row then replaces ``pathlib.Path.resolve``, around the one
``hidden_paths`` call, with a function that raises ``OSError`` for the one path its entry names and resolves every
other path as before. The #191 AC-1.2 property reads the errors ``main`` logs through a handler attached to the root
logger for its one run (``collected_messages``), since its ``@given`` signature takes no ``caplog``. The #231 usage rows
read argparse's error line from standard error, captured with ``contextlib.redirect_stderr`` (``run_main_with_errors``).

Fixtures: every repository is real git under ``tmp_path`` (``git init -b main`` with the identity options of
``test_framework_settings_e2e.py``), git asserted on PATH; the fixtures' own git children name their directory with
``-C`` and run bounded, their environment without any ``GIT_`` variable. A linked worktree is ``git worktree add
--detach`` of a repository that holds its own ``.git`` and a commit, in a new directory beside that repository, as
``e2e_install_mode.build_repository`` makes one. AC-5.3's directory outside git is a ``tmp_path`` directory with
``GIT_CEILING_DIRECTORIES`` set to its parent by ``monkeypatch.setenv``, a variable ``framework_settings.
isolated_git_env`` passes on to the script's git, so no repository around the temporary directory is found.

The expected values are this module's literals. Hypothesis (a dev dependency) drives the AC-2.2 property, #180's
AC-2.3 property, #191's AC-1.2 property and #231's AC-1.1 property only: each ``@given`` signature takes a module-scoped
clone (``property_clone``, ``hidden_clone``, ``record_clone``; the AC-1.1 property shares ``property_clone``) and no
function-scoped fixture; no entry the AC-2.2 and AC-1.1 properties draw starts with ``-``, which ``argparse`` reads as
an option, or is a drive path, which #231's AC-3 refuses; before each example the AC-2.3 property removes
everything under its clone's root but ``.git``, makes the drawn tree there, and judges the result by an oracle of this
module that applies #180's design D2 to the drawn tree. The AC-1.2 property seeds the record before each example,
passes each drawn text in the ``--claims=<text>`` form, so argparse never reads a text that starts with ``-`` as an
option, and judges the result by AC-1.2's words (``is_claims_place``). Every
instruction text given as FILE ends without a line feed, so design D3's "FILE's text with a final line feed" names one
string.

Run: ``python scripts/run_tests.py src/payload/test/test_install_mode.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import itertools
import json
import logging
import os
import shutil
import string
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, FrozenSet, Iterator, List, Mapping, Optional, Sequence, Tuple

import hypothesis
import pytest
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
SCRIPT = SCRIPTS_DIR / "install_mode.py"
MISSING_SCRIPT = f"{SCRIPT} is not a file: the mode script install_mode.py is not written yet"
LOADED_NAME_PREFIX = "install_mode_under_test_"
_LOAD_COUNT = itertools.count()

# --- Bounds, encodings and the children -----------------------------------------------------------------------------
CHILD_TIMEOUT_SECONDS = 120
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
CARRIAGE_RETURN = "\r"
CRLF = f"{CARRIAGE_RETURN}{LINE_FEED}"
LINE_FEED_BYTE = LINE_FEED.encode(encoding=TEXT_ENCODING)
CARRIAGE_RETURN_BYTE = CARRIAGE_RETURN.encode(encoding=TEXT_ENCODING)
NO_OUTPUT = ""
NO_BYTES = b""
NOT_UTF8_BYTE = b"\xff"
NOT_JSON_BYTES = b"{not json"
JSON_INDENT = 2
SPACE = " "
BACKSLASH = "\\"
COMMAND_FLAG = "-c"
DIRECTORY_FLAG = "-C"
GIT_VARIABLE_PREFIX = "GIT_"
CEILING_VARIABLE = "GIT_CEILING_DIRECTORIES"

# --- The property's sizes -------------------------------------------------------------------------------------------
#: Each example runs the script's git twice; the suite's other git-backed properties draw 20 examples.
PROPERTY_EXAMPLES = 25
POOL_MAX_SIZE = 4
LINES_MAX_SIZE = 6
ENTRIES_MAX_SIZE = 6
TEXT_MAX_SIZE = 12

# --- The script's exit statuses (design D3) -------------------------------------------------------------------------
EXIT_OK = 0
EXIT_ERROR = 1
#: argparse's own exit: an option or a choice the parser does not take (issue #194 design D2).
EXIT_USAGE = 2

# --- The names this module reads, each only after an `assert hasattr` -----------------------------------------------
NAME_MAIN = "main"
NAME_ADD_EXCLUDES = "add_excludes"
NAME_BASE_ERROR = "InstallModeError"
NAME_LOCAL_WRITE_ERROR = "LocalWriteError"
NAME_CLONE = "Clone"
NAME_HIDDEN_PATHS = "hidden_paths"
#: The names the #180 rows read: `Clone.at` to find the clone, `hidden_paths` to read it.
HIDDEN_PATHS_NAMES = (NAME_CLONE, NAME_HIDDEN_PATHS)
NAME_MODE_RECORD_ERROR = "ModeRecordError"
NAME_READ_DISCLOSURE = "read_disclosure"
NAME_RECORD_MODE = "record_mode"
#: The names the #172 row that calls `record_mode` reads: `Clone.at` to find the clone, the error it raises, and the
#: writer itself (issue #172 design C2).
RECORD_MODE_NAMES = (NAME_CLONE, NAME_MODE_RECORD_ERROR, NAME_RECORD_MODE)
#: The names the #172 rows read besides `read_disclosure`: `main`, `Clone.at` to find the clone, and the error
#: `read_disclosure` raises (issue #172 design C2).
DISCLOSURE_NAMES = (NAME_MAIN, NAME_CLONE, NAME_MODE_RECORD_ERROR)
MISSING_READ_DISCLOSURE = f"{SCRIPT.name} defines no {NAME_READ_DISCLOSURE} (issue #172 design C2)"

# --- The command line (design D3) -----------------------------------------------------------------------------------
CMD_GET = "get"
CMD_SET = "set"
CMD_EXCLUDE = "exclude"
CMD_MARKER = "marker"
CMD_INSTRUCTIONS = "instructions"
OPTION_MODE = "--mode"
OPTION_LINE = "--line"
OPTION_FROM = "--from"
OPTION_DISCLOSURE = "--disclosure"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
STATE_NOT_INSTALLED = "not-installed"
MODES = (MODE_COMMITTED, MODE_NO_COMMIT)
MODE_CHANGES: Tuple[Tuple[str, str], ...] = ((MODE_COMMITTED, MODE_NO_COMMIT), (MODE_NO_COMMIT, MODE_COMMITTED))
MODE_CHANGE_IDS = ("committed-to-no-commit", "no-commit-to-committed")
WORD_RECORDED = "recorded"
WORD_EXCLUDED = "excluded"
WORD_WROTE = "wrote"
#: Design C2: `set` given `--disclosure` prints `recorded disclosure <answer>` after `recorded <mode>`.
WORD_RECORDED_DISCLOSURE = f"{WORD_RECORDED} disclosure"
WRITING_COMMANDS = (CMD_MARKER, CMD_INSTRUCTIONS)

# --- The files (design D2 to D4) ------------------------------------------------------------------------------------
RECORD_FILENAME = "framework-install-mode.json"
FIELD_MODE = "mode"
FIELD_EXTRA = "note"
EXTRA_VALUE = "a member every reader ignores"
OTHER_MODE = "elsewhere"
NUMBER_MODE = 1
INFO_DIR_NAME = "info"
EXCLUDE_FILENAME = "exclude"
MARKER_RELATIVE = ".claude/FRAMEWORK_COMMIT"
LOCAL_INSTRUCTIONS = "CLAUDE.local.md"
ROOT_INSTRUCTIONS = "CLAUDE.md"
AGENTS_FILE = "AGENTS.md"
IMPORT_LINE = "@AGENTS.md"
ENTRY_ANCHOR = "/"
MARKER_ENTRY = f"{ENTRY_ANCHOR}{MARKER_RELATIVE}"
INSTRUCTIONS_ENTRY = f"{ENTRY_ANCHOR}{LOCAL_INSTRUCTIONS}"
#: The path each writing command writes, and so the path its tracked-path refusal and its write failure judge.
TARGET_OF: Mapping[str, str] = {CMD_MARKER: MARKER_RELATIVE, CMD_INSTRUCTIONS: LOCAL_INSTRUCTIONS}
PROJECT_DIR_NAME = "project"
OUTSIDE_DIR_NAME = "outside-git"
STAGING_DIR_NAME = "staging"
SOURCE_FILENAME = "root-instructions.md"
HOOKS_DIR_NAME = "no-hooks"
PROPERTY_BASE_NAME = "exclude-property"

# --- The disclosure member of the mode record (issue #172, design C2) -------------------------------------------------
FIELD_DISCLOSURE = "disclosure"
DISCLOSURE_REQUIRED = "required"
DISCLOSURE_NOT_REQUIRED = "not-required"
DISCLOSURES = (DISCLOSURE_REQUIRED, DISCLOSURE_NOT_REQUIRED)
#: What `get --disclosure` prints where the record or its `disclosure` member is absent (requirements Glossary).
STATE_UNASKED = "unasked"
OTHER_DISCLOSURE = "optional"
NUMBER_DISCLOSURE = 1

# --- The claims member of the mode record (issue #191, design C1) --------------------------------------------------
FIELD_CLAIMS = "claims"
OPTION_CLAIMS = "--claims"
#: What `get --claims` prints where the record or its `claims` member is absent (AC-1.3).
STATE_NO_CLAIMS = "none"
#: Design C1: `set` given `--claims` prints `recorded claims <place>` after its other lines.
WORD_RECORDED_CLAIMS = f"{WORD_RECORDED} claims"
NAME_READ_CLAIMS = "read_claims"
MISSING_READ_CLAIMS = f"{SCRIPT.name} defines no {NAME_READ_CLAIMS} (issue #191 design C1)"
#: The names the #191 rows read besides `read_claims`: `main`, `Clone.at` to find the clone, and the error
#: `read_claims` raises (design C1).
CLAIMS_NAMES = (NAME_MAIN, NAME_CLONE, NAME_MODE_RECORD_ERROR)
#: Claims places (requirements Glossary): a GitHub repository, a GitLab project path in nested groups, a GitLab
#: project id.
CLAIMS_REPOSITORY = "team-owner/team-claims"
CLAIMS_NESTED_PATH = "team-group/subgroup/team-claims"
CLAIMS_PROJECT_ID = "4242"
CLAIMS_PLACES = (CLAIMS_REPOSITORY, CLAIMS_NESTED_PATH, CLAIMS_PROJECT_ID)
CLAIMS_PLACE_IDS = ("a-repository", "a-nested-project-path", "a-project-id")
#: The disclosure answer `set --claims` is given with (None: no `--disclosure`).
CLAIMS_DISCLOSURES: Tuple[Optional[str], ...] = (None, *DISCLOSURES)
CLAIMS_DISCLOSURE_IDS = ("no-disclosure", *DISCLOSURES)
#: Members that are no claims place (AC-1.2, DL-010): one part, a part holding a space, an empty part, and the project
#: id as a JSON number, which a string of its digits would be a place.
ONE_PART_CLAIMS = "team-claims"
SPACED_CLAIMS = "team-owner/team claims"
EMPTY_PART_CLAIMS = "team-owner//team-claims"
NUMBER_CLAIMS = int(CLAIMS_PROJECT_ID)
#: AC-1.2's "a string of ASCII digits".
ASCII_DIGITS = string.digits
#: The AC-1.2 property: a drawn part's characters, a name's first (ASCII letters and digits, `-`, `_`, `.`, a non-ASCII
#: letter and a non-ASCII digit), then whitespace, ASCII and not (space, tab, line feed, no-break space, em space and
#: the unit separator, each one `str.isspace` reads as whitespace).
PART_CHARACTERS = (
    "a",
    "Z",
    "0",
    "7",
    "-",
    "_",
    ".",
    "\u00e9",
    "\u0663",
    SPACE,
    "\t",
    LINE_FEED,
    "\u00a0",
    "\u2003",
    "\x1f",
)
#: The AC-1.2 property: a drawn number's characters, ASCII digits first, then a non-ASCII digit, a full-width digit, a
#: sign and a line feed.
NUMBER_CHARACTERS = ("0", "1", "9", "\u0663", "\uff11", "+", "-", LINE_FEED)
PARTS_MAX_SIZE = 4
PART_MAX_SIZE = 4
NUMBER_MAX_SIZE = 6
RECORD_BASE_NAME = "claims-property"

# --- Fixed contents -------------------------------------------------------------------------------------------------
SEEDED_EXCLUDE = b"# the clone's own lines\n/kept-by-the-operator\n"
TRACKED_BYTES = b"tracked by the target\n"
OLD_LOCAL_BYTES = b"# an untracked CLAUDE.local.md from before\n"
ROOT_INSTRUCTIONS_BYTES = b"# The target's own CLAUDE.md\n"
AGENTS_BYTES = b"# The target's own AGENTS.md\n"
SOURCE_HEADING = "# Framework root instructions"
SOURCE_BODY = "Follow the rules in .claude/rules/."
SOURCE_TEXT = f"{SOURCE_HEADING}{LINE_FEED}{LINE_FEED}{SOURCE_BODY}"
SOURCE_TEXT_WITH_IMPORT = f"{SOURCE_HEADING}{LINE_FEED}{IMPORT_LINE}{LINE_FEED}{SOURCE_BODY}"
WRITE_FAILURE_DETAIL = "simulated: the clone's exclude file cannot be written"

# --- The marker (requirements Glossary "Marker", design D3) ---------------------------------------------------------
#: A commit name of one repeated digit: forty hexadecimal digits of high entropy read as a secret to the scan.
MARKER_SHA = "2" * 40
MARKER_DATE = "2026-01-05"
MARKER_TAG = "v2026.01.05"
FIELD_SEPARATOR = " "
VALID_MARKER_LINE = FIELD_SEPARATOR.join((MARKER_SHA, MARKER_DATE, MARKER_TAG))
#: A SHA-256 commit name is sixty-four hexadecimal digits; this one repeats the digit of MARKER_SHA.
SHA_256_LENGTH = 64
MARKER_SHA_256 = MARKER_SHA[0] * SHA_256_LENGTH
VALID_SHA_256_MARKER_LINE = FIELD_SEPARATOR.join((MARKER_SHA_256, MARKER_DATE, MARKER_TAG))
TRAILING_CHARACTER = "x"
FOURTH_FIELD = "extra"
#: git's abbreviated commit name is seven digits long.
ABBREVIATED_SHA_LENGTH = 7
#: Shas that are no full lowercase commit name: abbreviated, one digit short of forty, one digit past forty, one digit
#: short of and one past sixty-four, and forty or sixty-four upper-case digits (each one repeated digit, built here, so
#: no line holds forty hexadecimal digits for the secret scan to read).
SHORT_SHA = MARKER_SHA[:ABBREVIATED_SHA_LENGTH]
ONE_DIGIT_SHORT_SHA = MARKER_SHA[:-1]
ONE_DIGIT_LONG_SHA = MARKER_SHA_256[: len(MARKER_SHA) + 1]
ONE_DIGIT_SHORT_SHA_256 = MARKER_SHA_256[:-1]
ONE_DIGIT_LONG_SHA_256 = MARKER_SHA_256 + MARKER_SHA[0]
UPPERCASE_SHA = "A" * len(MARKER_SHA)
UPPERCASE_SHA_256 = UPPERCASE_SHA[0] * SHA_256_LENGTH
#: AC-4.1: the sha, the date and the tag each with one trailing character, two spaces between fields, a fourth field;
#: design D3: a sha that is abbreviated, 39, 41, 63 or 65 digits long, or upper case at 40 or 64 digits, the line
#: otherwise well formed; a full commit name is 40 lowercase digits (SHA-1) or 64 (SHA-256), and nothing between.
MALFORMED_MARKER_LINES: Tuple[Tuple[str, str], ...] = (
    (FIELD_SEPARATOR.join((f"{MARKER_SHA}{TRAILING_CHARACTER}", MARKER_DATE, MARKER_TAG)), "sha-trailing-character"),
    (FIELD_SEPARATOR.join((MARKER_SHA, f"{MARKER_DATE}{TRAILING_CHARACTER}", MARKER_TAG)), "date-trailing-character"),
    (FIELD_SEPARATOR.join((MARKER_SHA, MARKER_DATE, f"{MARKER_TAG}{TRAILING_CHARACTER}")), "tag-trailing-character"),
    (f"{MARKER_SHA}{FIELD_SEPARATOR}{FIELD_SEPARATOR}{MARKER_DATE}{FIELD_SEPARATOR}{MARKER_TAG}", "two-spaces"),
    (FIELD_SEPARATOR.join((MARKER_SHA, MARKER_DATE, MARKER_TAG, FOURTH_FIELD)), "fourth-field"),
    (FIELD_SEPARATOR.join((SHORT_SHA, MARKER_DATE, MARKER_TAG)), "sha-abbreviated"),
    (FIELD_SEPARATOR.join((ONE_DIGIT_SHORT_SHA, MARKER_DATE, MARKER_TAG)), "sha-one-digit-short"),
    (FIELD_SEPARATOR.join((UPPERCASE_SHA, MARKER_DATE, MARKER_TAG)), "sha-upper-case"),
    (FIELD_SEPARATOR.join((ONE_DIGIT_LONG_SHA, MARKER_DATE, MARKER_TAG)), "sha-41-digits"),
    (FIELD_SEPARATOR.join((ONE_DIGIT_SHORT_SHA_256, MARKER_DATE, MARKER_TAG)), "sha-63-digits"),
    (FIELD_SEPARATOR.join((ONE_DIGIT_LONG_SHA_256, MARKER_DATE, MARKER_TAG)), "sha-65-digits"),
    (FIELD_SEPARATOR.join((UPPERCASE_SHA_256, MARKER_DATE, MARKER_TAG)), "sha-256-upper-case"),
)

# --- The Kiro marker (issue #194, design D1 and D2) -------------------------------------------------------------------
OPTION_CLIENT = "--client"
CLIENT_CLAUDE = "claude"
CLIENT_KIRO = "kiro"
#: A client `marker --client` does not take: its choices are `claude` and `kiro` (design D2).
OTHER_CLIENT = "codex"
KIRO_MARKER_RELATIVE = ".kiro/FRAMEWORK_COMMIT"
KIRO_MARKER_ENTRY = f"{ENTRY_ANCHOR}{KIRO_MARKER_RELATIVE}"
#: Design D2's `MARKER_OF`: each client to its marker, relative to the root.
EXPECTED_MARKER_OF: Mapping[str, str] = {CLIENT_CLAUDE: MARKER_RELATIVE, CLIENT_KIRO: KIRO_MARKER_RELATIVE}
NAME_MARKER_OF = "MARKER_OF"
NAME_UPDATE_CHECK = "framework_update_check"
NAME_MARKER_PATHS = "MARKER_PATHS"
#: The names the #194 row that reads `MARKER_OF` asserts: the mapping first, then the script's own import of the update
#: check, whose `MARKER_PATHS` the mapping's values are (design D1).
MARKER_OF_NAMES = (NAME_MARKER_OF, NAME_UPDATE_CHECK)

# --- The entries `exclude` refuses (design D3) ----------------------------------------------------------------------
VALID_ENTRIES = ("/valid-first", "/valid-second")
#: Issue #231 AC-3: what Git Bash passes for the argument `/venv` (msys2.org/docs/filesystem-paths/, DL-004), a drive
#: path: it starts with an ASCII letter, `:` and `/`.
DRIVE_PATH_ENTRY = "C:/Program Files/Git/venv"
#: AC-3's "an ASCII letter" holds for a lower-case one too.
LOWER_DRIVE_PATH_ENTRY = "c:/Program Files/Git/venv"
DRIVE_PATH_ENTRIES = (DRIVE_PATH_ENTRY, LOWER_DRIVE_PATH_ENTRY)
DRIVE_PATH_IDS = ("upper-case-letter", "lower-case-letter")
#: AC-3: the refusal says a drive path is what Git Bash makes of an argument that starts with `/`.
GIT_BASH_CLAUSE = "a drive path is what Git Bash makes of an argument that starts with"
DRIVE_SEPARATOR = ":/"
REFUSED_ENTRIES: Tuple[Tuple[str, str], ...] = (
    ("", "empty"),
    (" /leading-space", "leading-space"),
    ("\t/leading-tab", "leading-tab"),
    ("/trailing-space ", "trailing-space"),
    ("/line\nfeed", "line-feed"),
    ("/carriage\rreturn", "carriage-return"),
    ("/back\\slash", "backslash"),
    ("#comment", "comment"),
    ("!/negation", "negation"),
    (DRIVE_PATH_ENTRY, "drive-path"),
)
REFUSED_PREFIXES: Tuple[Tuple[str, ...], ...] = ((), VALID_ENTRIES)
REFUSED_PREFIX_IDS = ("alone", "after-valid-entries")
#: What no drawn entry starts with: a comment, a negation (design D3), and an option to `argparse`.
UNDRAWN_STARTS = ("#", "!", "-")

# --- The entries file of `exclude` (issue #231, AC-1.1, AC-1.2, AC-3, UB-2) -----------------------------------------
OPTION_ENTRIES_FILE = "--entries-file"
#: The name of `exclude`'s positional entries in its usage, which a usage error names beside `--entries-file` (AC-1.2).
ENTRY_METAVAR = "ENTRY"
#: argparse's error line is `<prog>: error: <message>`.
USAGE_ERROR_MARK = ": error: "
ENTRIES_FILENAME = "exclude-entries.txt"
#: FILE relative to the working directory, the root: under its scratch directory, where Kiro setup writes it (AC-4).
RELATIVE_ENTRIES_FILE = f"tmp/{ENTRIES_FILENAME}"
#: AC-1.1: FILE given relative to the working directory, or absolute (in the staging directory beside the root).
FORM_RELATIVE = "relative"
FORM_ABSOLUTE = "absolute"
ENTRIES_FILE_FORMS = (FORM_RELATIVE, FORM_ABSOLUTE)
#: The two channels of `exclude`'s entries: the positional `ENTRY...`, and `--entries-file FILE`.
CHANNEL_ARGUMENTS = "arguments"
CHANNEL_FILE = "entries-file"
ENTRY_CHANNELS = (CHANNEL_ARGUMENTS, CHANNEL_FILE)
BYTE_ORDER_MARK = "\ufeff"
#: AC-1.1's examples: the entries each FILE holds, appended once each, in order.
FILE_ENTRIES = ("/venv", "/tmp")
#: AC-1.1: a line that is not UTF-8, decoded with `surrogateescape` and refused by `_entry_problem` (DL-003).
UNDECODABLE_ENTRY_BYTES = b"/caf\xe9"
UNDECODABLE_ENTRY_START = "/caf"
NOT_UNICODE = "not valid Unicode text"
#: UB-2: the unanchored lines Rule 8 keeps.
UNANCHORED_RULE_8_ENTRIES = ("__pycache__/", "*.py[cod]", "venv/")
#: AC-1.2: a FILE that cannot be read, and one that holds no line.
FILE_STATE_MISSING = "missing"
FILE_STATE_EMPTY = "empty"
FILE_STATES = (FILE_STATE_MISSING, FILE_STATE_EMPTY)
#: AC-1.2: both channels at once, in either order, and neither.
USAGE_ENTRY_THEN_FILE = "an-entry-then-the-file"
USAGE_FILE_THEN_ENTRY = "the-file-then-an-entry"
USAGE_NEITHER = "neither"
USAGE_CASES = (USAGE_ENTRY_THEN_FILE, USAGE_FILE_THEN_ENTRY, USAGE_NEITHER)

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: this module's fixtures and the script need it"
GIT_SUCCESS = 0
TRUNK_BRANCH = "main"
GIT_INIT = ("init", "-b", TRUNK_BRANCH)
GIT_ADD = ("add", "--")
GIT_COMMIT = ("commit", "-q", "-m", "the target's own files")
REV_PARSE = "rev-parse"
GIT_COMMON_DIR_OPTION = "--git-common-dir"
ABSOLUTE_GIT_DIR_OPTION = "--absolute-git-dir"
WORKTREE_ADD = ("worktree", "add", "--quiet", "--detach")
GIT_DIR_NAME = ".git"
LINKED_DIR_NAME = "linked-worktree"

# --- The hidden paths (issue #180, design D2) -----------------------------------------------------------------------
NO_PATHS: Tuple[str, ...] = ()
PATH_SEPARATOR = "/"
#: What keeps an anchored line from naming a hidden path (design D2): git's wildcards and the backslash.
WILDCARDS = ("*", "?", "[")
UNHIDDEN_CHARACTERS = (*WILDCARDS, BACKSLASH)
#: The names of a drawn tree under the root, `x[1]` a name git reads as a wildcard; below each directory among them,
#: the names of `CHILD_NAMES`.
TOP_NAMES = ("alpha", "beta.py", "gamma", "x[1]")
CHILD_NAMES = ("one.py", "two")
DEEP_PATHS = tuple(f"{top}{PATH_SEPARATOR}{child}" for top in TOP_NAMES for child in CHILD_NAMES)
#: Every path a drawn line names, each top name before the paths below it.
CANDIDATE_PATHS = (*TOP_NAMES, *DEEP_PATHS)
KIND_ABSENT = "absent"
KIND_FILE = "file"
KIND_DIRECTORY = "directory"
#: A directory first: Hypothesis leans to the first element, so a drawn tree leans to paths that exist, deep ones too.
PATH_KINDS = (KIND_DIRECTORY, KIND_FILE, KIND_ABSENT)
HIDDEN_FILE_BYTES = b"# a file of the hidden install\n"
TRAILING_SLASHES = (NO_OUTPUT, PATH_SEPARATOR)
TRAILING_BACKSLASHES = (NO_OUTPUT, BACKSLASH)
#: What a line that does not start with `/` begins with: nothing, a comment, a negation, a space.
UNANCHORED_PREFIXES = (NO_OUTPUT, "#", "#/", "!/", " /")
#: Lines that name no path: an empty one, `/` alone, and `//`, empty once its `/` and one trailing `/` are dropped.
EMPTY_PATH_LINES = (NO_BYTES, b"/", b"//")
#: At least two lines: Hypothesis leans to short lists, and the empty file is an explicit example.
HIDDEN_LINES_MIN_SIZE = 2
HIDDEN_LINES_MAX_SIZE = 10
HIDDEN_BASE_NAME = "hidden-paths-property"
#: Files the hidden install creates, the common exclude file's anchored entries for them after the seeded lines, and the
#: paths `hidden_paths` gives for those entries from the linked worktree that holds the files.
HIDDEN_INSTALL_FILES = (".claude/settings.json", "scripts/run_tests.py")
LINKED_COMMON_EXCLUDE = SEEDED_EXCLUDE + b"/.claude\n/scripts/run_tests.py\n"
LINKED_HIDDEN_PATHS = (".claude", "scripts/run_tests.py")
#: The path `SEEDED_EXCLUDE` anchors, made in the main checkout only: no path under the linked worktree's root.
MAIN_CHECKOUT_ONLY = "kept-by-the-operator"
#: A file of the linked worktree that only the exclude file in its own git directory names.
OWN_EXCLUDE_ONLY = "own-only.txt"
LINKED_OWN_EXCLUDE = b"/own-only.txt\n"
#: The containment rows (design D2, "strictly below the resolved root"): a directory under the root, its anchored line,
#: and the paths `hidden_paths` gives where that line follows a line it drops.
INSIDE_NAME = "inside"
INSIDE_LINE = "/inside"
INSIDE_PATHS = ("inside",)
#: Lines naming an existing directory whose resolved path is not strictly below the resolved root: the root's parent, a
#: climb out through `inside`, and the root itself.
OUTSIDE_ROOT_LINES: Tuple[Tuple[str, str], ...] = (
    ("/..", "the-parent-of-the-root"),
    ("/inside/../..", "out-through-a-directory"),
    ("/inside/..", "the-root-itself"),
)
#: The absolute rest of a line naming `inside` by its own path: with its drive and root (`/C:/…` on Windows, `//…`
#: elsewhere), or with its root only (`//…` on every platform).
ABSOLUTE_FORM_WITH_DRIVE = "with-its-drive-and-root"
ABSOLUTE_FORM_ROOT_ONLY = "with-its-root-only"
ABSOLUTE_FORMS = (ABSOLUTE_FORM_WITH_DRIVE, ABSOLUTE_FORM_ROOT_ONLY)
#: The method the resolution-failure row replaces, and the failure its replacement raises.
NAME_RESOLVE = "resolve"
RESOLVE_FAILURE_DETAIL = "simulated: the path cannot be resolved"


# --- Values the test computes itself --------------------------------------------------------------------------------


def encoded(*, text: str) -> bytes:
    return text.encode(encoding=TEXT_ENCODING)


def one_line(*, text: str) -> str:
    return f"{text}{LINE_FEED}"


def json_bytes(*, document: object) -> bytes:
    """`document` as JSON, indent 2, and a line feed."""
    return encoded(text=one_line(text=json.dumps(obj=document, indent=JSON_INDENT)))


def record_bytes(*, mode: str) -> bytes:
    """Design D2's record: one JSON object holding `mode`, indent 2, LF."""
    return json_bytes(document={FIELD_MODE: mode})


def disclosure_record_bytes(*, mode: str, disclosure: object) -> bytes:
    """Design C2's record holding `mode`, then `disclosure`: one JSON object, indent 2, LF."""
    return json_bytes(document={FIELD_MODE: mode, FIELD_DISCLOSURE: disclosure})


def claims_record_bytes(*, mode: str, claims: object, disclosure: Optional[str] = None) -> bytes:
    """Issue #191 design C1's record holding `mode`, then `disclosure` where one is given, then `claims`: one JSON
    object, indent 2, LF."""
    document: Dict[str, object] = {FIELD_MODE: mode}
    if disclosure is not None:
        document[FIELD_DISCLOSURE] = disclosure
    document[FIELD_CLAIMS] = claims
    return json_bytes(document=document)


def recorded_output(*, mode: str, disclosure: Optional[str] = None, claims: Optional[str] = None) -> str:
    """Design C2: `set` prints `recorded <mode>`, then `recorded disclosure <answer>` where `--disclosure` was given;
    issue #191 design C1: then `recorded claims <place>` where `--claims` was given."""
    lines = [f"{WORD_RECORDED} {mode}"]
    if disclosure is not None:
        lines.append(f"{WORD_RECORDED_DISCLOSURE} {disclosure}")
    if claims is not None:
        lines.append(f"{WORD_RECORDED_CLAIMS} {claims}")
    return NO_OUTPUT.join(one_line(text=line) for line in lines)


def set_argv(*, mode: str, disclosure: Optional[str] = None, claims: Optional[str] = None) -> List[str]:
    """`set --mode <mode>`, then `--disclosure <answer>` and `--claims <place>` where given, each option and its value
    two arguments."""
    argv = [CMD_SET, OPTION_MODE, mode]
    if disclosure is not None:
        argv.extend((OPTION_DISCLOSURE, disclosure))
    if claims is not None:
        argv.extend((OPTION_CLAIMS, claims))
    return argv


def whole_lines(*, data: bytes) -> List[bytes]:
    """The whole lines of an exclude file as design D3 reads them: split at each line feed, a last line with no line
    feed included, one carriage return at a line's end dropped."""
    pieces = data.split(sep=LINE_FEED_BYTE)
    if pieces[-1] == NO_BYTES:
        pieces.pop()
    return [piece[: -len(CARRIAGE_RETURN_BYTE)] if piece.endswith(CARRIAGE_RETURN_BYTE) else piece for piece in pieces]


def expected_exclude(*, prior: bytes, entries: Sequence[str]) -> Tuple[bytes, List[str]]:
    """Design D3's exclude file after `exclude` of `entries` over `prior`, and the entries it appends: `prior`, then,
    only where some entry is not a whole line of it, a line feed where it is non-empty and ends without one, then each
    such entry once, in first-given order, each ending in a line feed."""
    present = set(whole_lines(data=prior))
    appended: List[str] = []
    for entry in entries:
        if encoded(text=entry) not in present and entry not in appended:
            appended.append(entry)
    if not appended:
        return prior, appended
    separator = LINE_FEED_BYTE if prior and not prior.endswith(LINE_FEED_BYTE) else NO_BYTES
    return prior + separator + NO_BYTES.join(encoded(text=one_line(text=entry)) for entry in appended), appended


def excluded_output(*, entries: Sequence[str]) -> str:
    """Design D3: `exclude` prints `excluded <entry>` for each appended entry."""
    return NO_OUTPUT.join(one_line(text=f"{WORD_EXCLUDED} {entry}") for entry in entries)


#: AC-5.3, design D2: records that are not readable UTF-8 JSON, not an object, or whose `mode` is missing or another
#: value.
MALFORMED_RECORDS: Tuple[Tuple[bytes, str], ...] = (
    (NO_BYTES, "empty"),
    (record_bytes(mode=MODE_NO_COMMIT) + NOT_UTF8_BYTE, "not-utf-8"),
    (NOT_JSON_BYTES, "not-json"),
    (json_bytes(document=[MODE_NO_COMMIT]), "an-array"),
    (json_bytes(document=MODE_NO_COMMIT), "a-string"),
    (json_bytes(document={FIELD_EXTRA: EXTRA_VALUE}), "no-mode"),
    (json_bytes(document={FIELD_MODE: OTHER_MODE}), "another-mode"),
    (json_bytes(document={FIELD_MODE: NUMBER_MODE}), "a-number-mode"),
    (json_bytes(document={FIELD_MODE: None}), "a-null-mode"),
)
#: AC-3.2: whether the root holds `AGENTS.md`, FILE's text, `CLAUDE.local.md` afterwards, and its `@AGENTS.md` lines.
INSTRUCTIONS_CASES: Tuple[Tuple[bool, str, str, int], ...] = (
    (True, SOURCE_TEXT, f"{IMPORT_LINE}{LINE_FEED}{LINE_FEED}{SOURCE_TEXT}{LINE_FEED}", 1),
    (False, SOURCE_TEXT, f"{SOURCE_TEXT}{LINE_FEED}", 0),
    (True, SOURCE_TEXT_WITH_IMPORT, f"{SOURCE_TEXT_WITH_IMPORT}{LINE_FEED}", 1),
)
INSTRUCTIONS_CASE_IDS = ("agents-md-imported-first", "no-agents-md-no-import", "import-already-in-file")
#: AC-6.2: the record before a refused `set`: none, or one holding `no-commit` and the answer `not-required`.
PRIOR_RECORDS: Tuple[Optional[bytes], ...] = (
    None,
    disclosure_record_bytes(mode=MODE_NO_COMMIT, disclosure=DISCLOSURE_NOT_REQUIRED),
)
PRIOR_RECORD_IDS = ("no-record", "a-no-commit-record")
#: AC-6.3, design C2: a record's bytes (None: no record) and what `get --disclosure` prints for it: the `disclosure`
#: member, or `unasked` for a record without the member and for no record.
DISCLOSURE_ANSWERS: Tuple[Tuple[Optional[bytes], str], ...] = (
    (disclosure_record_bytes(mode=MODE_NO_COMMIT, disclosure=DISCLOSURE_REQUIRED), DISCLOSURE_REQUIRED),
    (disclosure_record_bytes(mode=MODE_NO_COMMIT, disclosure=DISCLOSURE_NOT_REQUIRED), DISCLOSURE_NOT_REQUIRED),
    (record_bytes(mode=MODE_NO_COMMIT), STATE_UNASKED),
    (None, STATE_UNASKED),
)
DISCLOSURE_ANSWER_IDS = ("required", "not-required", "no-member", "no-record")
#: AC-6.3, design C2: records whose `disclosure` member is no answer (another word, the state `unasked` itself, a
#: number, null: each a member outside `required` and `not-required`), and a record that is not JSON.
BAD_DISCLOSURE_RECORDS: Tuple[Tuple[bytes, str], ...] = (
    (disclosure_record_bytes(mode=MODE_NO_COMMIT, disclosure=OTHER_DISCLOSURE), "another-value"),
    (disclosure_record_bytes(mode=MODE_NO_COMMIT, disclosure=STATE_UNASKED), "the-unasked-state"),
    (disclosure_record_bytes(mode=MODE_NO_COMMIT, disclosure=NUMBER_DISCLOSURE), "a-number"),
    (disclosure_record_bytes(mode=MODE_NO_COMMIT, disclosure=None), "a-null"),
    (NOT_JSON_BYTES, "not-json"),
)
#: Design C2 ("A disclosure outside `DISCLOSURES` raises it too"): values `record_mode` is given with `no-commit` that
#: are no answer: another word, the empty text, an answer in another case, an answer with an underscore for its hyphen,
#: and the state `unasked`, which `get --disclosure` prints but no record holds.
NO_ANSWER_DISCLOSURES: Tuple[Tuple[str, str], ...] = (
    ("maybe", "another-word"),
    ("", "empty"),
    ("Required", "another-case"),
    ("not_required", "an-underscore"),
    (STATE_UNASKED, "the-unasked-state"),
)
#: What every refusal of `record_mode` says, so the operator knows the record was left as it was.
NOTHING_WRITTEN = "nothing was written"
#: Issue #191: a team record, holding `no-commit`, the answer `required` and a claims place; and a solo no-commit
#: record, holding `no-commit` and the answer `not-required`.
TEAM_RECORD = claims_record_bytes(mode=MODE_NO_COMMIT, claims=CLAIMS_REPOSITORY, disclosure=DISCLOSURE_REQUIRED)
SOLO_RECORD = disclosure_record_bytes(mode=MODE_NO_COMMIT, disclosure=DISCLOSURE_NOT_REQUIRED)
#: AC-1.2: the record before a `set --claims`: none, a solo record and a team record.
CLAIMS_PRIOR_RECORDS: Tuple[Optional[bytes], ...] = (None, SOLO_RECORD, TEAM_RECORD)
CLAIMS_PRIOR_RECORD_IDS = ("no-record", "a-no-commit-record", "a-team-record")
#: AC-1.1: a `set` without `--claims` over the team record: its mode, and its disclosure answer (None: none).
SETS_WITHOUT_CLAIMS: Tuple[Tuple[str, Optional[str]], ...] = (
    (MODE_COMMITTED, None),
    (MODE_NO_COMMIT, None),
    (MODE_NO_COMMIT, DISCLOSURE_NOT_REQUIRED),
)
SET_WITHOUT_CLAIMS_IDS = ("committed", "no-commit", "no-commit-with-a-disclosure")
#: AC-1.3, design C1: a record's bytes (None: no record) and the claims place it holds, which `get --claims` prints and
#: `read_claims` returns (None: `get --claims` prints `none`, and `read_claims` returns None).
CLAIMS_ANSWERS: Tuple[Tuple[Optional[bytes], Optional[str]], ...] = (
    (claims_record_bytes(mode=MODE_NO_COMMIT, claims=CLAIMS_REPOSITORY), CLAIMS_REPOSITORY),
    (TEAM_RECORD, CLAIMS_REPOSITORY),
    (claims_record_bytes(mode=MODE_NO_COMMIT, claims=CLAIMS_NESTED_PATH), CLAIMS_NESTED_PATH),
    (claims_record_bytes(mode=MODE_NO_COMMIT, claims=CLAIMS_PROJECT_ID), CLAIMS_PROJECT_ID),
    (record_bytes(mode=MODE_NO_COMMIT), None),
    (SOLO_RECORD, None),
    (record_bytes(mode=MODE_COMMITTED), None),
    (None, None),
)
CLAIMS_ANSWER_IDS = (
    "a-repository",
    "a-team-record-with-a-disclosure",
    "a-nested-project-path",
    "a-project-id",
    "no-member",
    "a-disclosure-and-no-member",
    "committed-and-no-member",
    "no-record",
)
#: AC-1.3, design C1, DL-010: records whose `claims` member is no claims place (null, a number, a list, a string of one
#: part, one holding a space, one with an empty part, the empty string), and a record that is not JSON.
BAD_CLAIMS_RECORDS: Tuple[Tuple[bytes, str], ...] = (
    (claims_record_bytes(mode=MODE_NO_COMMIT, claims=None), "a-null"),
    (claims_record_bytes(mode=MODE_NO_COMMIT, claims=NUMBER_CLAIMS), "a-number"),
    (claims_record_bytes(mode=MODE_NO_COMMIT, claims=[CLAIMS_REPOSITORY]), "a-list"),
    (claims_record_bytes(mode=MODE_NO_COMMIT, claims=ONE_PART_CLAIMS), "one-part"),
    (claims_record_bytes(mode=MODE_NO_COMMIT, claims=SPACED_CLAIMS), "a-space"),
    (claims_record_bytes(mode=MODE_NO_COMMIT, claims=EMPTY_PART_CLAIMS), "an-empty-part"),
    (claims_record_bytes(mode=MODE_NO_COMMIT, claims=NO_OUTPUT), "the-empty-string"),
    (NOT_JSON_BYTES, "not-json"),
)


# --- Files ----------------------------------------------------------------------------------------------------------


def write_bytes(*, path: Path, data: bytes) -> None:
    """Write `data` exactly (no newline translation), creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def read_or_absent(*, path: Path) -> Optional[bytes]:
    return path.read_bytes() if path.is_file() else None


def exclude_path(*, common: Path) -> Path:
    """The clone's exclude file: `info/exclude` in the git common directory (design D3)."""
    return common / INFO_DIR_NAME / EXCLUDE_FILENAME


def record_path(*, common: Path) -> Path:
    """The mode record: `framework-install-mode.json` in the git common directory (design D2)."""
    return common / RECORD_FILENAME


def write_source(*, base: Path, text: str) -> Path:
    """FILE of `instructions --from`: `text` in a staging directory outside the target."""
    source = base / STAGING_DIR_NAME / SOURCE_FILENAME
    write_bytes(path=source, data=encoded(text=text))
    return source


def writing_argv(*, command: str, source: Path) -> List[str]:
    """`marker --line` with a well-formed line, or `instructions --from` the staged FILE."""
    if command == CMD_MARKER:
        return [CMD_MARKER, OPTION_LINE, VALID_MARKER_LINE]
    return [CMD_INSTRUCTIONS, OPTION_FROM, str(source)]


# --- Git fixtures and children ----------------------------------------------------------------------------------------


def environment_without_git_variables() -> Dict[str, str]:
    """This process's environment without any `GIT_` variable (a `GIT_DIR` set by a hook that runs the suite would
    otherwise point a fixture's git at that hook's repository)."""
    return {name: value for name, value in os.environ.items() if not name.upper().startswith(GIT_VARIABLE_PREFIX)}


def identity_options(*, hooks: Path) -> List[str]:
    """The options of `test_framework_settings_e2e.py`: hooks off, a fixed user, no signing, `main`."""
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


def run_bounded(*, argv: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """`argv` from `cwd`: bounded, no input, both streams captured as text, the environment without any `GIT_`
    variable."""
    return subprocess.run(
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


def describe(*, completed: subprocess.CompletedProcess[str]) -> str:
    return (
        f"{completed.args}: exit {completed.returncode}\n--- stdout\n{completed.stdout}\n--- stderr\n{completed.stderr}"
    )


class Repositories:
    """The git repositories of one row, under its base directory, each made with real git."""

    def __init__(self, *, base: Path) -> None:
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        self.base = base
        self.hooks = base / HOOKS_DIR_NAME
        self.hooks.mkdir(parents=True, exist_ok=True)

    def git(self, *, cwd: Path, args: Sequence[str]) -> str:
        """One git command of the fixture, its directory named with `-C`; a failure is an assertion that names it."""
        completed = run_bounded(
            argv=[GIT_PROGRAM, DIRECTORY_FLAG, str(cwd), *identity_options(hooks=self.hooks), *args], cwd=cwd
        )
        if completed.returncode != GIT_SUCCESS:
            raise AssertionError(f"git {' '.join(args)} failed in {cwd}: {describe(completed=completed)}")
        return completed.stdout.strip()

    def repository(self, *, name: str = PROJECT_DIR_NAME) -> Path:
        """A new `git init -b main` repository."""
        path = self.base / name
        path.mkdir(parents=True)
        self.git(cwd=path, args=GIT_INIT)
        return path

    def track(self, *, project: Path, files: Mapping[str, bytes]) -> None:
        """Each of `files` written under `project`, added and committed: files the target tracks."""
        for relative, data in files.items():
            write_bytes(path=project / relative, data=data)
        self.git(cwd=project, args=[*GIT_ADD, *files])
        self.git(cwd=project, args=GIT_COMMIT)

    def common(self, *, project: Path) -> Path:
        """What `git rev-parse --git-common-dir` names for `project`, resolved (a relative answer is relative to it)."""
        answer = self.git(cwd=project, args=[REV_PARSE, GIT_COMMON_DIR_OPTION])
        return (project / answer).resolve()

    def own_git_dir(self, *, checkout: Path) -> Path:
        """What `git rev-parse --absolute-git-dir` names for `checkout`: a linked worktree's own git directory."""
        return Path(self.git(cwd=checkout, args=[REV_PARSE, ABSOLUTE_GIT_DIR_OPTION])).resolve()

    def linked_worktree(self, *, project: Path, name: str = LINKED_DIR_NAME) -> Path:
        """A linked worktree of `project`, detached at its HEAD, in a new directory `name` beside it. `project` must
        hold its own `.git` and a commit, so the `worktree add` cannot reach a repository that encloses it."""
        assert (project / GIT_DIR_NAME).is_dir(), f"{project} holds no {GIT_DIR_NAME} directory of its own"
        path = self.base / name
        self.git(cwd=project, args=[*WORKTREE_ADD, path.as_posix()])
        assert (path / GIT_DIR_NAME).is_file(), f"{path} holds no {GIT_DIR_NAME} file: it is no linked worktree"
        return path


@pytest.fixture
def repos(tmp_path: Path) -> Repositories:
    return Repositories(base=tmp_path)


@dataclass(frozen=True)
class PropertyClone:
    """The one repository a property rewrites before each example: the AC-2.2 property its exclude file, the AC-2.3
    property its exclude file and the tree under its root."""

    root: Path
    exclude: Path


@pytest.fixture(scope="module")
def property_clone(tmp_path_factory: pytest.TempPathFactory) -> PropertyClone:
    """Module-scoped, so the property's `@given` signature holds no function-scoped fixture."""
    repositories = Repositories(base=tmp_path_factory.mktemp(basename=PROPERTY_BASE_NAME))
    root = repositories.repository()
    return PropertyClone(root=root, exclude=exclude_path(common=repositories.common(project=root)))


# --- Loading and running --------------------------------------------------------------------------------------------


def require(*, module: ModuleType, names: Sequence[str]) -> None:
    for name in names:
        assert hasattr(module, name), f"{module.__name__} defines no {name} (design D3)"


def load_by_path(*, location: Path, names: Sequence[str], monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The module at `location`, loaded afresh under a name of its own that `sys.modules` holds until `monkeypatch`
    is undone (`dataclasses._is_type`, Python 3.14, reads a class's module from there), with each of `names`
    asserted."""
    name = f"{LOADED_NAME_PREFIX}{next(_LOAD_COUNT)}"
    spec = importlib.util.spec_from_file_location(name=name, location=location)
    assert spec is not None and spec.loader is not None, f"{location} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    spec.loader.exec_module(module=module)
    require(module=module, names=names)
    return module


def load_script(*, monkeypatch: pytest.MonkeyPatch, names: Sequence[str] = (NAME_MAIN,)) -> ModuleType:
    assert SCRIPT.is_file(), MISSING_SCRIPT
    return load_by_path(location=SCRIPT, names=names, monkeypatch=monkeypatch)


def load_disclosure_reader(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The script, with `main`, `Clone` and `ModeRecordError` asserted, then `read_disclosure`, the reader the
    wrappers call (issue #172 design C2, C3 step 4)."""
    module = load_script(monkeypatch=monkeypatch, names=DISCLOSURE_NAMES)
    assert hasattr(module, NAME_READ_DISCLOSURE), MISSING_READ_DISCLOSURE
    return module


@dataclass(frozen=True)
class Outcome:
    """One in-process run of `main`: its exit code and its standard output."""

    code: object
    out: str


def run_main(*, module: ModuleType, root: Path, argv: Sequence[str], monkeypatch: pytest.MonkeyPatch) -> Outcome:
    """`main(argv=argv)` in-process with `root` as the working directory: its return value, or the code of the
    `SystemExit` it raises, and what it wrote to standard output."""
    monkeypatch.chdir(path=root)
    captured = io.StringIO()
    with contextlib.redirect_stdout(new_target=captured):
        try:
            code = module.main(argv=list(argv))
        except SystemExit as exit_request:
            code = exit_request.code
    return Outcome(code=code, out=captured.getvalue())


def run_main_with_errors(
    *, module: ModuleType, root: Path, argv: Sequence[str], monkeypatch: pytest.MonkeyPatch
) -> Tuple[Outcome, str]:
    """`run_main`, and what `main` wrote to standard error meanwhile: argparse's usage and its error line."""
    errors = io.StringIO()
    with contextlib.redirect_stderr(new_target=errors):
        outcome = run_main(module=module, root=root, argv=argv, monkeypatch=monkeypatch)
    return outcome, errors.getvalue()


# --- AC-5.1: set writes the record, get returns it ------------------------------------------------------------------


@pytest.mark.parametrize(argnames="mode", argvalues=MODES)
def test_set_writes_the_record_and_get_returns_it(
    mode: str, repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-5.1: `set --mode <mode>` prints `recorded <mode>` and writes design D2's object, indent 2 and LF, to
    `framework-install-mode.json` in the git common directory; `get` then prints the mode."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    common = repos.common(project=project)

    recorded = run_main(module=module, root=project, argv=[CMD_SET, OPTION_MODE, mode], monkeypatch=monkeypatch)
    answered = run_main(module=module, root=project, argv=[CMD_GET], monkeypatch=monkeypatch)

    assert recorded == Outcome(code=EXIT_OK, out=one_line(text=f"{WORD_RECORDED} {mode}"))
    assert read_or_absent(path=record_path(common=common)) == record_bytes(mode=mode)
    assert answered == Outcome(code=EXIT_OK, out=one_line(text=mode))


@pytest.mark.parametrize(argnames=("first", "second"), argvalues=MODE_CHANGES, ids=MODE_CHANGE_IDS)
def test_set_replaces_a_record_that_exists(
    first: str, second: str, repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-5.1, design D3: a second `set` replaces the record the first wrote, and `get` prints the second mode."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    common = repos.common(project=project)

    run_main(module=module, root=project, argv=[CMD_SET, OPTION_MODE, first], monkeypatch=monkeypatch)
    replaced = run_main(module=module, root=project, argv=[CMD_SET, OPTION_MODE, second], monkeypatch=monkeypatch)
    answered = run_main(module=module, root=project, argv=[CMD_GET], monkeypatch=monkeypatch)

    assert replaced == Outcome(code=EXIT_OK, out=one_line(text=f"{WORD_RECORDED} {second}"))
    assert read_or_absent(path=record_path(common=common)) == record_bytes(mode=second)
    assert answered == Outcome(code=EXIT_OK, out=one_line(text=second))


# --- AC-5.3 and UB-2: what get prints ---------------------------------------------------------------------------------


def test_get_prints_not_installed_without_a_record_or_a_marker(
    repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-5.3: with no mode record and no `.claude/FRAMEWORK_COMMIT`, `get` prints `not-installed`."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()

    answered = run_main(module=module, root=project, argv=[CMD_GET], monkeypatch=monkeypatch)

    assert answered == Outcome(code=EXIT_OK, out=one_line(text=STATE_NOT_INSTALLED))


def test_get_prints_committed_for_a_marker_and_no_record(repos: Repositories, monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-2, AC-5.3: a target with the marker and no mode record is a committed install: `get` prints `committed`."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    repos.track(project=project, files={MARKER_RELATIVE: encoded(text=one_line(text=VALID_MARKER_LINE))})

    answered = run_main(module=module, root=project, argv=[CMD_GET], monkeypatch=monkeypatch)

    assert not record_path(common=repos.common(project=project)).exists()
    assert answered == Outcome(code=EXIT_OK, out=one_line(text=MODE_COMMITTED))


def test_a_record_wins_over_the_marker(repos: Repositories, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-5.3: where the marker exists and the record says `no-commit`, `get` prints the record's mode."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    repos.track(project=project, files={MARKER_RELATIVE: encoded(text=one_line(text=VALID_MARKER_LINE))})
    write_bytes(path=record_path(common=repos.common(project=project)), data=record_bytes(mode=MODE_NO_COMMIT))

    answered = run_main(module=module, root=project, argv=[CMD_GET], monkeypatch=monkeypatch)

    assert answered == Outcome(code=EXIT_OK, out=one_line(text=MODE_NO_COMMIT))


def test_a_record_with_another_member_reads_its_mode(repos: Repositories, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-5.3, design D2: a reader takes `mode` and ignores every other member."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    record = json_bytes(document={FIELD_MODE: MODE_NO_COMMIT, FIELD_EXTRA: EXTRA_VALUE})
    write_bytes(path=record_path(common=repos.common(project=project)), data=record)

    answered = run_main(module=module, root=project, argv=[CMD_GET], monkeypatch=monkeypatch)

    assert answered == Outcome(code=EXIT_OK, out=one_line(text=MODE_NO_COMMIT))


@pytest.mark.parametrize(
    argnames="data", argvalues=[data for data, _ in MALFORMED_RECORDS], ids=[label for _, label in MALFORMED_RECORDS]
)
def test_a_malformed_record_exits_1_naming_the_file(
    data: bytes, repos: Repositories, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.3, design D2: a record that is not readable UTF-8 JSON, not an object, or whose `mode` is missing or
    another value makes `get` exit 1, print nothing and log an error naming `framework-install-mode.json`, though the
    marker exists: `get` never falls back past a broken record."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    repos.track(project=project, files={MARKER_RELATIVE: encoded(text=one_line(text=VALID_MARKER_LINE))})
    write_bytes(path=record_path(common=repos.common(project=project)), data=data)

    answered = run_main(module=module, root=project, argv=[CMD_GET], monkeypatch=monkeypatch)

    assert answered == Outcome(code=EXIT_ERROR, out=NO_OUTPUT)
    assert RECORD_FILENAME in caplog.text, f"the error does not name {RECORD_FILENAME}: {caplog.text!r}"


def test_get_outside_git_exits_1(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-5.3, design D3: from a directory outside any git repository, `get` exits 1 and prints nothing
    (`NotAGitRepositoryError`). `GIT_CEILING_DIRECTORIES` names the directory's parent, so git finds no repository
    around the temporary directory either."""
    module = load_script(monkeypatch=monkeypatch)
    outside = tmp_path / OUTSIDE_DIR_NAME
    outside.mkdir()
    monkeypatch.setenv(name=CEILING_VARIABLE, value=str(tmp_path))

    answered = run_main(module=module, root=outside, argv=[CMD_GET], monkeypatch=monkeypatch)

    assert answered == Outcome(code=EXIT_ERROR, out=NO_OUTPUT)


# --- AC-6.1 to AC-6.3 (issue #172, design C2): the disclosure member --------------------------------------------------


@pytest.mark.parametrize(argnames="answer", argvalues=DISCLOSURES)
def test_set_records_the_disclosure(answer: str, repos: Repositories, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-6.1, design C2: over a record holding `committed`, `set --mode no-commit --disclosure <answer>` prints
    `recorded no-commit`, then `recorded disclosure <answer>`, and replaces the record with one JSON object holding
    `mode`, then `disclosure`, indent 2 and LF; `get` then prints the mode, and `get --disclosure` the answer."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    record = record_path(common=repos.common(project=project))
    write_bytes(path=record, data=record_bytes(mode=MODE_COMMITTED))
    argv = [CMD_SET, OPTION_MODE, MODE_NO_COMMIT, OPTION_DISCLOSURE, answer]

    recorded = run_main(module=module, root=project, argv=argv, monkeypatch=monkeypatch)
    mode = run_main(module=module, root=project, argv=[CMD_GET], monkeypatch=monkeypatch)
    disclosure = run_main(module=module, root=project, argv=[CMD_GET, OPTION_DISCLOSURE], monkeypatch=monkeypatch)

    assert recorded == Outcome(code=EXIT_OK, out=recorded_output(mode=MODE_NO_COMMIT, disclosure=answer))
    assert read_or_absent(path=record) == disclosure_record_bytes(mode=MODE_NO_COMMIT, disclosure=answer)
    assert mode == Outcome(code=EXIT_OK, out=one_line(text=MODE_NO_COMMIT))
    assert disclosure == Outcome(code=EXIT_OK, out=one_line(text=answer))


@pytest.mark.parametrize(argnames="mode", argvalues=MODES)
def test_set_without_disclosure_writes_the_mode_only(
    mode: str, repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-6.1, design C2: over a record holding `no-commit` and the answer `required`, seeded as bytes, `set --mode
    <mode>` with no `--disclosure` prints `recorded <mode>` alone and replaces the record with the object holding
    `mode` only, as it did before the member existed: no answer is carried over. It passes before the change as
    well."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    record = record_path(common=repos.common(project=project))
    write_bytes(path=record, data=disclosure_record_bytes(mode=MODE_NO_COMMIT, disclosure=DISCLOSURE_REQUIRED))

    recorded = run_main(module=module, root=project, argv=[CMD_SET, OPTION_MODE, mode], monkeypatch=monkeypatch)

    assert recorded == Outcome(code=EXIT_OK, out=recorded_output(mode=mode))
    assert read_or_absent(path=record) == record_bytes(mode=mode)


@pytest.mark.parametrize(argnames="prior", argvalues=PRIOR_RECORDS, ids=PRIOR_RECORD_IDS)
@pytest.mark.parametrize(argnames="answer", argvalues=DISCLOSURES)
def test_committed_with_disclosure_is_refused_and_writes_nothing(
    answer: str,
    prior: Optional[bytes],
    repos: Repositories,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-6.2, design C2: `set --mode committed --disclosure <answer>` exits 1, prints nothing and logs an error naming
    `--disclosure`; the record stays as it was, absent or byte-identical."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    record = record_path(common=repos.common(project=project))
    if prior is not None:
        write_bytes(path=record, data=prior)
    argv = [CMD_SET, OPTION_MODE, MODE_COMMITTED, OPTION_DISCLOSURE, answer]

    refused = run_main(module=module, root=project, argv=argv, monkeypatch=monkeypatch)

    assert refused == Outcome(code=EXIT_ERROR, out=NO_OUTPUT)
    assert OPTION_DISCLOSURE in caplog.text, f"the error does not name {OPTION_DISCLOSURE}: {caplog.text!r}"
    assert read_or_absent(path=record) == prior, f"the refused set changed {record}"


@pytest.mark.parametrize(argnames=("data", "answer"), argvalues=DISCLOSURE_ANSWERS, ids=DISCLOSURE_ANSWER_IDS)
def test_get_disclosure_prints_each_answer_and_unasked(
    data: Optional[bytes], answer: str, repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-6.3, design C2: `get --disclosure` prints the record's `disclosure` member, `required` or `not-required`, and
    `unasked` for a record without the member and for no record; `read_disclosure`, which the wrappers call, gives the
    same answer."""
    module = load_disclosure_reader(monkeypatch=monkeypatch)
    project = repos.repository()
    if data is not None:
        write_bytes(path=record_path(common=repos.common(project=project)), data=data)

    answered = run_main(module=module, root=project, argv=[CMD_GET, OPTION_DISCLOSURE], monkeypatch=monkeypatch)
    read = module.read_disclosure(clone=module.Clone.at(root=project))

    assert answered == Outcome(code=EXIT_OK, out=one_line(text=answer))
    assert read == answer, f"read_disclosure gave {read!r}, expected {answer!r}"


@pytest.mark.parametrize(
    argnames="data",
    argvalues=[data for data, _ in BAD_DISCLOSURE_RECORDS],
    ids=[label for _, label in BAD_DISCLOSURE_RECORDS],
)
def test_a_bad_disclosure_member_exits_1_naming_the_record(
    data: bytes, repos: Repositories, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-6.3, design C2: a record whose `disclosure` member holds another value, or that is not JSON, makes `get
    --disclosure` exit 1, print nothing and log an error naming `framework-install-mode.json`; `read_disclosure`
    raises `ModeRecordError` naming it."""
    module = load_disclosure_reader(monkeypatch=monkeypatch)
    project = repos.repository()
    write_bytes(path=record_path(common=repos.common(project=project)), data=data)

    answered = run_main(module=module, root=project, argv=[CMD_GET, OPTION_DISCLOSURE], monkeypatch=monkeypatch)
    with pytest.raises(expected_exception=module.ModeRecordError) as caught:
        module.read_disclosure(clone=module.Clone.at(root=project))

    assert answered == Outcome(code=EXIT_ERROR, out=NO_OUTPUT)
    assert RECORD_FILENAME in caplog.text, f"the error does not name {RECORD_FILENAME}: {caplog.text!r}"
    assert RECORD_FILENAME in caught.value.message, (
        f"the error does not name {RECORD_FILENAME}: {caught.value.message!r}"
    )


@pytest.mark.parametrize(argnames="prior", argvalues=PRIOR_RECORDS, ids=PRIOR_RECORD_IDS)
@pytest.mark.parametrize(
    argnames="value",
    argvalues=[value for value, _ in NO_ANSWER_DISCLOSURES],
    ids=[label for _, label in NO_ANSWER_DISCLOSURES],
)
def test_record_mode_refuses_a_disclosure_that_is_no_answer(
    value: str, prior: Optional[bytes], repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-6.1, design C2 ("A disclosure outside `DISCLOSURES` raises it too"): `record_mode(mode="no-commit",
    disclosure=<value>)` for a value that is neither `required` nor `not-required` raises `ModeRecordError`, whose
    message names `--disclosure`, the value as `repr` writes it (so the empty value is named too) and says nothing was
    written; the record stays as it was, absent or byte-identical. `set`'s `--disclosure` choices keep such a value
    from the command line, so the row calls `record_mode` itself, and catches the error with `try` so that a call that
    raises nothing fails on an assertion naming what it wrote."""
    module = load_script(monkeypatch=monkeypatch, names=RECORD_MODE_NAMES)
    project = repos.repository()
    record = record_path(common=repos.common(project=project))
    if prior is not None:
        write_bytes(path=record, data=prior)
    clone = module.Clone.at(root=project)

    refused: Optional[str] = None
    try:
        module.record_mode(clone=clone, mode=MODE_NO_COMMIT, disclosure=value)
    except module.ModeRecordError as error:
        refused = error.message
    after = read_or_absent(path=record)

    assert refused is not None, f"record_mode accepted the disclosure {value!r}: the record holds {after!r}"
    assert OPTION_DISCLOSURE in refused, f"the error does not name {OPTION_DISCLOSURE}: {refused!r}"
    assert repr(value) in refused, f"the error does not name the value {value!r}: {refused!r}"
    assert NOTHING_WRITTEN in refused, f"the error does not say {NOTHING_WRITTEN!r}: {refused!r}"
    assert after == prior, f"the refused record_mode changed {record}: {prior!r} became {after!r}"


# --- AC-1.1 to AC-1.3 (issue #191, design C1): the claims member ----------------------------------------------------


@pytest.mark.parametrize(argnames="disclosure", argvalues=CLAIMS_DISCLOSURES, ids=CLAIMS_DISCLOSURE_IDS)
@pytest.mark.parametrize(argnames="place", argvalues=CLAIMS_PLACES, ids=CLAIMS_PLACE_IDS)
def test_set_records_the_claims_place(
    place: str, disclosure: Optional[str], repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.1, design C1: over a record holding `committed`, `set --mode no-commit [--disclosure <answer>] --claims
    <place>` prints `recorded no-commit`, then `recorded disclosure <answer>` where the answer is given, then `recorded
    claims <place>`, and replaces the record with one JSON object holding `mode`, then `disclosure` where given, then
    `claims`, indent 2 and LF; `get` then prints the mode, `get --disclosure` the answer (`unasked` with none), and
    `get --claims` the place."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    record = record_path(common=repos.common(project=project))
    write_bytes(path=record, data=record_bytes(mode=MODE_COMMITTED))
    argv = set_argv(mode=MODE_NO_COMMIT, disclosure=disclosure, claims=place)

    recorded = run_main(module=module, root=project, argv=argv, monkeypatch=monkeypatch)
    mode = run_main(module=module, root=project, argv=[CMD_GET], monkeypatch=monkeypatch)
    answer = run_main(module=module, root=project, argv=[CMD_GET, OPTION_DISCLOSURE], monkeypatch=monkeypatch)
    claims = run_main(module=module, root=project, argv=[CMD_GET, OPTION_CLAIMS], monkeypatch=monkeypatch)

    expected_out = recorded_output(mode=MODE_NO_COMMIT, disclosure=disclosure, claims=place)
    assert recorded == Outcome(code=EXIT_OK, out=expected_out)
    assert read_or_absent(path=record) == claims_record_bytes(mode=MODE_NO_COMMIT, claims=place, disclosure=disclosure)
    assert mode == Outcome(code=EXIT_OK, out=one_line(text=MODE_NO_COMMIT))
    assert answer == Outcome(code=EXIT_OK, out=one_line(text=STATE_UNASKED if disclosure is None else disclosure))
    assert claims == Outcome(code=EXIT_OK, out=one_line(text=place))


@pytest.mark.parametrize(argnames=("mode", "disclosure"), argvalues=SETS_WITHOUT_CLAIMS, ids=SET_WITHOUT_CLAIMS_IDS)
def test_set_without_claims_writes_no_claims_member(
    mode: str, disclosure: Optional[str], repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.1, design C1: over a team record holding `no-commit`, the answer `required` and a claims place, seeded as
    bytes, `set --mode <mode>` with no `--claims` prints its lines alone and replaces the record with the object holding
    `mode`, and `disclosure` where one is given, and no `claims` member: no place is carried over, as no answer is
    (issue #172 AC-6.1). It judges the bytes written, so it passes before the change as well."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    record = record_path(common=repos.common(project=project))
    write_bytes(path=record, data=TEAM_RECORD)
    if disclosure is None:
        expected = record_bytes(mode=mode)
    else:
        expected = disclosure_record_bytes(mode=mode, disclosure=disclosure)

    recorded = run_main(
        module=module, root=project, argv=set_argv(mode=mode, disclosure=disclosure), monkeypatch=monkeypatch
    )

    after = read_or_absent(path=record)
    assert recorded == Outcome(code=EXIT_OK, out=recorded_output(mode=mode, disclosure=disclosure))
    assert after == expected, f"the record holds {after!r}, expected {expected!r} with no {FIELD_CLAIMS} member"


def joined_parts(parts: List[str]) -> str:
    """Drawn parts joined with `/`: a single part is no path, and an empty part is one of AC-1.2's empty parts."""
    return PATH_SEPARATOR.join(parts)


def is_claims_place(*, text: str) -> bool:
    """AC-1.2's words: a non-empty string of ASCII digits, or a path of two or more non-empty `/`-separated parts
    holding no whitespace (each character `str.isspace` reads as whitespace)."""
    if text and all(character in ASCII_DIGITS for character in text):
        return True
    parts = text.split(sep=PATH_SEPARATOR)
    return len(parts) > 1 and all(part and not any(character.isspace() for character in part) for part in parts)


PART_TEXTS = st.text(alphabet=st.sampled_from(elements=PART_CHARACTERS), max_size=PART_MAX_SIZE)
PATH_TEXTS = st.lists(elements=PART_TEXTS, min_size=1, max_size=PARTS_MAX_SIZE).map(pack=joined_parts)
NUMBER_TEXTS = st.text(alphabet=st.sampled_from(elements=NUMBER_CHARACTERS), max_size=NUMBER_MAX_SIZE)
#: AC-1.2's domain: paths of drawn parts (empty parts, whitespace and a leading `-` among them), drawn numbers
#: (non-ASCII digits, signs and a line feed among them), and any text.
CLAIMS_TEXTS = st.one_of(PATH_TEXTS, NUMBER_TEXTS, st.text(max_size=TEXT_MAX_SIZE))
CLAIMS_PRIOR_DRAWS = st.sampled_from(elements=CLAIMS_PRIOR_RECORDS)


class MessageCollector(logging.Handler):
    """The message of every record logged while it is attached to the root logger: the AC-1.2 property reads the
    errors `main` logs through it, since its `@given` signature takes no function-scoped fixture such as `caplog`."""

    def __init__(self) -> None:
        super().__init__(level=logging.NOTSET)
        self.messages: List[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


@contextlib.contextmanager
def collected_messages() -> Iterator[List[str]]:
    """A `MessageCollector` attached to the root logger for the block, which receives its messages."""
    collector = MessageCollector()
    root_logger = logging.getLogger()
    root_logger.addHandler(hdlr=collector)
    try:
        yield collector.messages
    finally:
        root_logger.removeHandler(hdlr=collector)


def seed_record(*, path: Path, data: Optional[bytes]) -> None:
    """The record at `path` made to hold `data`, or removed where `data` is None."""
    if data is None:
        path.unlink(missing_ok=True)
    else:
        write_bytes(path=path, data=data)


@dataclass(frozen=True)
class RecordClone:
    """The one repository the AC-1.2 property (issue #191) rewrites the mode record of before each example."""

    root: Path
    record: Path


@pytest.fixture(scope="module")
def record_clone(tmp_path_factory: pytest.TempPathFactory) -> RecordClone:
    """Module-scoped, as `property_clone` is, so the AC-1.2 property's `@given` signature holds no function-scoped
    fixture."""
    repositories = Repositories(base=tmp_path_factory.mktemp(basename=RECORD_BASE_NAME))
    root = repositories.repository()
    return RecordClone(root=root, record=record_path(common=repositories.common(project=root)))


@hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
@hypothesis.given(text=CLAIMS_TEXTS, prior=CLAIMS_PRIOR_DRAWS)
@hypothesis.example(text=CLAIMS_REPOSITORY, prior=None)
@hypothesis.example(text=CLAIMS_NESTED_PATH, prior=TEAM_RECORD)
@hypothesis.example(text=CLAIMS_PROJECT_ID, prior=SOLO_RECORD)
@hypothesis.example(text="0", prior=None)
@hypothesis.example(text="1/2", prior=TEAM_RECORD)
@hypothesis.example(text="-owner/name", prior=SOLO_RECORD)
@hypothesis.example(text="", prior=TEAM_RECORD)
@hypothesis.example(text=ONE_PART_CLAIMS, prior=None)
@hypothesis.example(text="owner/", prior=SOLO_RECORD)
@hypothesis.example(text="/name", prior=TEAM_RECORD)
@hypothesis.example(text=EMPTY_PART_CLAIMS, prior=None)
@hypothesis.example(text=SPACED_CLAIMS, prior=SOLO_RECORD)
@hypothesis.example(text=f"{CLAIMS_REPOSITORY}{LINE_FEED}", prior=TEAM_RECORD)
@hypothesis.example(text=f"{CLAIMS_PROJECT_ID}{LINE_FEED}", prior=None)
@hypothesis.example(text="\u0663\u0664", prior=SOLO_RECORD)
@hypothesis.example(text="owner/\u00a0name", prior=TEAM_RECORD)
@hypothesis.example(text="-1", prior=None)
def test_set_accepts_exactly_the_claims_places(record_clone: RecordClone, text: str, prior: Optional[bytes]) -> None:
    """AC-1.2, design C1 and § Correctness Properties: for any drawn text, over no record, a no-commit record or a team
    record, `set --mode no-commit --claims=<text>` exits 0, prints `recorded no-commit` and `recorded claims <text>`,
    and replaces the record with one holding `mode`, then `claims` exactly the text, where the text is a claims place
    by AC-1.2's words (`is_claims_place`); for any other text it exits 1, prints nothing, logs an error naming
    `--claims`, and leaves the record as it was, absent or byte-identical."""
    seed_record(path=record_clone.record, data=prior)
    argv = [CMD_SET, OPTION_MODE, MODE_NO_COMMIT, f"{OPTION_CLAIMS}={text}"]
    place = is_claims_place(text=text)

    with pytest.MonkeyPatch.context() as patch, collected_messages() as messages:
        module = load_script(monkeypatch=patch)
        outcome = run_main(module=module, root=record_clone.root, argv=argv, monkeypatch=patch)
    after = read_or_absent(path=record_clone.record)

    if place:
        expected_out = recorded_output(mode=MODE_NO_COMMIT, claims=text)
        assert outcome == Outcome(code=EXIT_OK, out=expected_out), f"{text!r} is a claims place: {messages}"
        assert after is not None, f"{text!r} is a claims place, and set wrote no record"
        members = list(json.loads(s=after.decode(encoding=TEXT_ENCODING)).items())
        assert members == [(FIELD_MODE, MODE_NO_COMMIT), (FIELD_CLAIMS, text)], f"{text!r}: the record holds {after!r}"
    else:
        assert outcome == Outcome(code=EXIT_ERROR, out=NO_OUTPUT), f"{text!r} is no claims place: {messages}"
        assert any(OPTION_CLAIMS in message for message in messages), f"no error names {OPTION_CLAIMS}: {messages}"
        assert after == prior, f"{text!r}: the refused set changed the record: {prior!r} became {after!r}"


@pytest.mark.parametrize(argnames="prior", argvalues=CLAIMS_PRIOR_RECORDS, ids=CLAIMS_PRIOR_RECORD_IDS)
@pytest.mark.parametrize(argnames="place", argvalues=CLAIMS_PLACES, ids=CLAIMS_PLACE_IDS)
def test_committed_with_claims_is_refused_and_writes_nothing(
    place: str,
    prior: Optional[bytes],
    repos: Repositories,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.2, design C1: `set --mode committed --claims <place>`, the place a claims place, exits 1, prints nothing
    and logs an error naming `--claims`; the record stays as it was, absent or byte-identical."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    record = record_path(common=repos.common(project=project))
    seed_record(path=record, data=prior)

    refused = run_main(
        module=module, root=project, argv=set_argv(mode=MODE_COMMITTED, claims=place), monkeypatch=monkeypatch
    )

    assert refused == Outcome(code=EXIT_ERROR, out=NO_OUTPUT)
    assert OPTION_CLAIMS in caplog.text, f"the error does not name {OPTION_CLAIMS}: {caplog.text!r}"
    assert read_or_absent(path=record) == prior, f"the refused set changed {record}"


@pytest.mark.parametrize(argnames=("data", "place"), argvalues=CLAIMS_ANSWERS, ids=CLAIMS_ANSWER_IDS)
def test_get_claims_prints_the_place_or_none(
    data: Optional[bytes], place: Optional[str], repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.3, design C1: `get --claims` prints the record's `claims` member, and `none` for a record without the member
    and for no record; `read_claims`, which the wrappers call, returns the place, and None where `get --claims` prints
    `none`."""
    module = load_script(monkeypatch=monkeypatch, names=CLAIMS_NAMES)
    project = repos.repository()
    seed_record(path=record_path(common=repos.common(project=project)), data=data)

    answered = run_main(module=module, root=project, argv=[CMD_GET, OPTION_CLAIMS], monkeypatch=monkeypatch)

    assert answered == Outcome(code=EXIT_OK, out=one_line(text=STATE_NO_CLAIMS if place is None else place))
    assert hasattr(module, NAME_READ_CLAIMS), MISSING_READ_CLAIMS
    read = module.read_claims(clone=module.Clone.at(root=project))
    assert read == place, f"read_claims gave {read!r}, expected {place!r}"


@pytest.mark.parametrize(
    argnames="data", argvalues=[data for data, _ in BAD_CLAIMS_RECORDS], ids=[label for _, label in BAD_CLAIMS_RECORDS]
)
def test_a_bad_claims_member_exits_1_naming_the_record(
    data: bytes, repos: Repositories, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-1.3, design C1, DL-010: a record whose `claims` member is no claims place (null, a number, a list, a string of
    one part, one holding a space, one with an empty part, the empty string), or that is not JSON, makes `get --claims`
    exit 1, print nothing and log an error naming `framework-install-mode.json`; `read_claims` raises `ModeRecordError`
    naming it."""
    module = load_script(monkeypatch=monkeypatch, names=CLAIMS_NAMES)
    project = repos.repository()
    write_bytes(path=record_path(common=repos.common(project=project)), data=data)

    answered = run_main(module=module, root=project, argv=[CMD_GET, OPTION_CLAIMS], monkeypatch=monkeypatch)

    assert answered == Outcome(code=EXIT_ERROR, out=NO_OUTPUT)
    assert RECORD_FILENAME in caplog.text, f"the error does not name {RECORD_FILENAME}: {caplog.text!r}"
    assert hasattr(module, NAME_READ_CLAIMS), MISSING_READ_CLAIMS
    clone = module.Clone.at(root=project)
    with pytest.raises(expected_exception=module.ModeRecordError) as caught:
        module.read_claims(clone=clone)
    assert RECORD_FILENAME in caught.value.message, (
        f"the error does not name {RECORD_FILENAME}: {caught.value.message!r}"
    )


# --- AC-2.2: the exclude file ---------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ExcludeCase:
    """The exclude file's bytes before the call, and the entries the call gives."""

    prior: bytes
    entries: Tuple[str, ...]


def is_drive_path(*, text: str) -> bool:
    """Issue #231 AC-3's drive path: a text that starts with an ASCII letter, `:` and `/`."""
    return len(text) > len(DRIVE_SEPARATOR) and text[0] in string.ascii_letters and text[1:].startswith(DRIVE_SEPARATOR)


def is_drawable_entry(text: str) -> bool:
    """A valid entry (design D3) that `argparse` reads as an argument: non-empty, no leading or trailing whitespace, no
    backslash, starting with none of `#`, `!` and `-` (the alphabet holds no line break), and no drive path, which
    issue #231's AC-3 refuses."""
    return (
        bool(text)
        and text == text.strip()
        and BACKSLASH not in text
        and not text.startswith(UNDRAWN_STARTS)
        and not is_drive_path(text=text)
    )


#: Printable text as `str.isprintable` defines it: no category C or Z character but the ASCII space.
PRINTABLE = st.characters(codec=TEXT_ENCODING, exclude_categories=("C", "Z"), include_characters=SPACE)
LINE_TEXTS = st.text(alphabet=PRINTABLE, max_size=TEXT_MAX_SIZE)
ENTRY_TEXTS = st.text(alphabet=PRINTABLE, min_size=1, max_size=TEXT_MAX_SIZE).filter(condition=is_drawable_entry)
LINE_ENDINGS = st.sampled_from(elements=(LINE_FEED, CRLF))


@st.composite
def exclude_cases(draw: st.DrawFn) -> ExcludeCase:
    """AC-2.2: prior content of printable lines, each ended by a line feed or a carriage return and a line feed, the
    last with or without its ending, many of them the very entries the call gives; the entries drawn from that pool,
    repeats included."""
    pool = draw(strategy=st.lists(elements=ENTRY_TEXTS, min_size=1, max_size=POOL_MAX_SIZE, unique=True))
    line = st.one_of(st.sampled_from(elements=pool), LINE_TEXTS)
    lines = draw(strategy=st.lists(elements=st.tuples(line, LINE_ENDINGS), max_size=LINES_MAX_SIZE))
    texts = [f"{text}{ending}" for text, ending in lines]
    if texts and not draw(strategy=st.booleans()):
        texts[-1] = lines[-1][0]
    entries = draw(strategy=st.lists(elements=st.sampled_from(elements=pool), min_size=1, max_size=ENTRIES_MAX_SIZE))
    return ExcludeCase(prior=encoded(text=NO_OUTPUT.join(texts)), entries=tuple(entries))


#: A CRLF line is a whole line once its carriage return is dropped: nothing is appended.
CASE_CRLF_LINE_PRESENT = ExcludeCase(prior=b"/present\r\n", entries=("/present",))
#: A last line with no line feed is a whole line: nothing is appended, not even a line feed.
CASE_LAST_LINE_PRESENT = ExcludeCase(prior=b"# lines\n/present", entries=("/present",))
#: A line feed first, then the entry once.
CASE_NO_FINAL_LINE_FEED = ExcludeCase(prior=b"# lines", entries=("/new", "/new"))
#: An empty file gains each entry once, in first-given order.
CASE_EMPTY_FILE = ExcludeCase(prior=NO_BYTES, entries=("/new", "/other", "/new"))
#: Only the missing entry is appended, after a line feed; the CRLF line is kept as it was.
CASE_MIXED = ExcludeCase(prior=b"/present\r\n/last", entries=("/new", "/present", "/last"))


@hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
@hypothesis.given(case=exclude_cases())
@hypothesis.example(case=CASE_CRLF_LINE_PRESENT)
@hypothesis.example(case=CASE_LAST_LINE_PRESENT)
@hypothesis.example(case=CASE_NO_FINAL_LINE_FEED)
@hypothesis.example(case=CASE_EMPTY_FILE)
@hypothesis.example(case=CASE_MIXED)
def test_exclude_appends_each_missing_entry_once_and_keeps_every_byte(
    property_clone: PropertyClone, case: ExcludeCase
) -> None:
    """AC-2.2: for any prior exclude content and any valid entries, `exclude` leaves the file equal to the prior bytes,
    then, only where some entry is not already a whole line of them, one line feed where they are non-empty and end
    without one, then each such entry once, in first-given order, each ending in a line feed; it prints `excluded
    <entry>` for each appended entry. A second identical call prints nothing and leaves the file byte-identical."""
    write_bytes(path=property_clone.exclude, data=case.prior)
    expected, appended = expected_exclude(prior=case.prior, entries=case.entries)
    argv = [CMD_EXCLUDE, *case.entries]

    with pytest.MonkeyPatch.context() as patch:
        module = load_script(monkeypatch=patch)
        first = run_main(module=module, root=property_clone.root, argv=argv, monkeypatch=patch)
        after_first = read_or_absent(path=property_clone.exclude)
        second = run_main(module=module, root=property_clone.root, argv=argv, monkeypatch=patch)
        after_second = read_or_absent(path=property_clone.exclude)

    assert first == Outcome(code=EXIT_OK, out=excluded_output(entries=appended)), case
    assert after_first == expected, f"{case}: the file holds {after_first!r}, expected {expected!r}"
    assert second == Outcome(code=EXIT_OK, out=NO_OUTPUT), case
    assert after_second == expected, f"{case}: the second call left {after_second!r}, expected {expected!r}"


def test_exclude_creates_the_exclude_file_where_absent(repos: Repositories, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.2, design D3: with no `info/` in the git common directory, `exclude` creates it and the file, holding each
    entry once, in first-given order."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    common = repos.common(project=project)
    if (common / INFO_DIR_NAME).exists():
        shutil.rmtree(path=common / INFO_DIR_NAME)
    entries = (*VALID_ENTRIES, VALID_ENTRIES[0])

    outcome = run_main(module=module, root=project, argv=[CMD_EXCLUDE, *entries], monkeypatch=monkeypatch)

    assert outcome == Outcome(code=EXIT_OK, out=excluded_output(entries=VALID_ENTRIES))
    expected = NO_BYTES.join(encoded(text=one_line(text=entry)) for entry in VALID_ENTRIES)
    assert read_or_absent(path=exclude_path(common=common)) == expected


def test_exclude_from_a_linked_worktree_writes_the_common_exclude_file(
    repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.2, design D3: `exclude` run from a linked worktree appends its entry to `info/exclude` in the clone's git
    common directory, the main checkout's `.git`, after every line it held; the linked worktree's own git directory
    (`.git/worktrees/<name>`, which `git rev-parse --absolute-git-dir` names there) gains no exclude file holding it."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    repos.track(project=project, files={ROOT_INSTRUCTIONS: ROOT_INSTRUCTIONS_BYTES})
    linked = repos.linked_worktree(project=project)
    common = repos.common(project=project)
    shared = repos.common(project=linked)
    own = repos.own_git_dir(checkout=linked)
    assert shared.samefile(other_path=common), f"{linked} names the git common directory {shared}, not {common}"
    assert not own.samefile(other_path=common), f"{linked}'s own git directory is the common one {common}"
    exclude = exclude_path(common=common)
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)
    entry = VALID_ENTRIES[0]

    outcome = run_main(module=module, root=linked, argv=[CMD_EXCLUDE, entry], monkeypatch=monkeypatch)

    assert outcome == Outcome(code=EXIT_OK, out=excluded_output(entries=(entry,)))
    assert exclude.read_bytes() == SEEDED_EXCLUDE + encoded(text=one_line(text=entry)), (
        f"{exclude}, the clone's exclude file, does not hold {entry!r} after the lines it held"
    )
    per_worktree = read_or_absent(path=exclude_path(common=own))
    assert per_worktree is None or encoded(text=entry) not in whole_lines(data=per_worktree), (
        f"{exclude_path(common=own)}, the linked worktree's own exclude file, holds {entry!r}"
    )


@pytest.mark.parametrize(argnames="before", argvalues=REFUSED_PREFIXES, ids=REFUSED_PREFIX_IDS)
@pytest.mark.parametrize(
    argnames="entry", argvalues=[entry for entry, _ in REFUSED_ENTRIES], ids=[label for _, label in REFUSED_ENTRIES]
)
def test_a_refused_entry_writes_no_entry(
    entry: str, before: Tuple[str, ...], repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.2, design D3: an empty entry, one with leading or trailing whitespace, a line break or a backslash, or one
    starting with `#` or `!` makes `exclude` exit 1 and print nothing, alone and after valid entries in one call, and
    the exclude file stays byte-identical: all entries are judged first, and one bad entry writes none."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)

    outcome = run_main(module=module, root=project, argv=[CMD_EXCLUDE, *before, entry], monkeypatch=monkeypatch)

    assert outcome == Outcome(code=EXIT_ERROR, out=NO_OUTPUT)
    assert exclude.read_bytes() == SEEDED_EXCLUDE


@pytest.mark.parametrize(argnames="command", argvalues=WRITING_COMMANDS)
def test_a_failed_exclude_leaves_the_written_file_absent(
    command: str,
    repos: Repositories,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.2: with `add_excludes` replaced by a function that raises `LocalWriteError`, `marker` (`write_marker`) and
    `instructions` (`write_local_instructions`) call it, the error reaches `main`, which logs its detail and exits 1,
    and `.claude/FRAMEWORK_COMMIT` and `CLAUDE.local.md` stay absent: the entry is written before the file."""
    names = (NAME_MAIN, NAME_ADD_EXCLUDES, NAME_BASE_ERROR, NAME_LOCAL_WRITE_ERROR)
    module = load_script(monkeypatch=monkeypatch, names=names)
    assert issubclass(module.LocalWriteError, module.InstallModeError), "LocalWriteError is no InstallModeError"
    calls: List[Dict[str, Any]] = []

    def failing_add_excludes(*args: Any, **kwargs: Any) -> None:
        calls.append(kwargs)
        raise module.LocalWriteError(message=WRITE_FAILURE_DETAIL, details=[WRITE_FAILURE_DETAIL])

    monkeypatch.setattr(target=module, name=NAME_ADD_EXCLUDES, value=failing_add_excludes)
    project = repos.repository()
    source = write_source(base=tmp_path, text=SOURCE_TEXT)

    outcome = run_main(
        module=module, root=project, argv=writing_argv(command=command, source=source), monkeypatch=monkeypatch
    )

    assert calls, f"{command} never called add_excludes"
    assert outcome == Outcome(code=EXIT_ERROR, out=NO_OUTPUT)
    assert WRITE_FAILURE_DETAIL in caplog.text, f"the raised error's detail was not logged: {caplog.text!r}"
    assert not (project / TARGET_OF[command]).exists()


# --- AC-1.1, AC-1.2, AC-3, UB-2 (issue #231): the entries file of exclude -------------------------------------------


def entries_file_bytes(*, entries: Sequence[str], ending: str = LINE_FEED, last_ended: bool = True) -> bytes:
    """FILE of `exclude --entries-file`: each of `entries` on a line of its own, each line ended by `ending`, the last
    with its ending only where `last_ended`; no entries, no bytes."""
    text = ending.join(entries)
    return encoded(text=f"{text}{ending}" if entries and last_ended else text)


def appended_bytes(*, entries: Sequence[str]) -> bytes:
    """What `exclude` appends for `entries`: each entry and a line feed, in order (design D3)."""
    return NO_BYTES.join(encoded(text=one_line(text=entry)) for entry in entries)


def staged_entries_path(*, base: Path) -> Path:
    """FILE in the staging directory under `base`, beside the root, outside the target: an absolute path."""
    return base / STAGING_DIR_NAME / ENTRIES_FILENAME


def placed_entries_file(*, project: Path, base: Path, form: str, data: bytes) -> str:
    """FILE written with `data`, and the `--entries-file` argument that names it: relative to the working directory,
    the root (`tmp/exclude-entries.txt` under it), or absolute (in the staging directory under `base`)."""
    if form == FORM_RELATIVE:
        write_bytes(path=project / RELATIVE_ENTRIES_FILE, data=data)
        return RELATIVE_ENTRIES_FILE
    path = staged_entries_path(base=base)
    assert path.is_absolute(), f"{path} is not absolute"
    write_bytes(path=path, data=data)
    return str(path)


def channel_argv(*, channel: str, entries: Sequence[str], base: Path) -> List[str]:
    """`exclude` of `entries`: as positional arguments, or through `--entries-file` of the staged FILE under `base`,
    written first with one entry per line."""
    if channel == CHANNEL_ARGUMENTS:
        return [CMD_EXCLUDE, *entries]
    path = staged_entries_path(base=base)
    write_bytes(path=path, data=entries_file_bytes(entries=entries))
    return [CMD_EXCLUDE, OPTION_ENTRIES_FILE, str(path)]


def usage_argv(*, case: str, entries_file: str) -> List[str]:
    """AC-1.2's usage errors: an entry and `--entries-file` in either order, or `exclude` with neither."""
    if case == USAGE_ENTRY_THEN_FILE:
        return [CMD_EXCLUDE, VALID_ENTRIES[0], OPTION_ENTRIES_FILE, entries_file]
    if case == USAGE_FILE_THEN_ENTRY:
        return [CMD_EXCLUDE, OPTION_ENTRIES_FILE, entries_file, VALID_ENTRIES[0]]
    return [CMD_EXCLUDE]


#: AC-1.1's examples: FILE's bytes, each holding `FILE_ENTRIES`: CRLF lines, a last line with no line feed, and a
#: leading UTF-8 byte-order mark, which the first entry is appended without.
ENTRIES_FILE_LAYOUTS: Tuple[Tuple[bytes, str], ...] = (
    (entries_file_bytes(entries=FILE_ENTRIES, ending=CRLF), "crlf-lines"),
    (entries_file_bytes(entries=FILE_ENTRIES, last_ended=False), "no-final-line-feed"),
    (encoded(text=BYTE_ORDER_MARK) + entries_file_bytes(entries=FILE_ENTRIES), "a-byte-order-mark"),
)


@hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
@hypothesis.given(case=exclude_cases(), ending=LINE_ENDINGS, last_ended=st.booleans())
@hypothesis.example(case=CASE_CRLF_LINE_PRESENT, ending=LINE_FEED, last_ended=True)
@hypothesis.example(case=CASE_NO_FINAL_LINE_FEED, ending=CRLF, last_ended=False)
@hypothesis.example(case=CASE_EMPTY_FILE, ending=CRLF, last_ended=True)
@hypothesis.example(case=CASE_MIXED, ending=LINE_FEED, last_ended=False)
def test_an_entries_file_excludes_what_its_entries_as_arguments_exclude(
    property_clone: PropertyClone, case: ExcludeCase, ending: str, last_ended: bool
) -> None:
    """Issue #231 AC-1.1: for any prior exclude content and any valid entries, `exclude --entries-file FILE`, FILE
    holding the entries one per line (each line ended by a line feed or a carriage return and a line feed, the last
    with or without its ending), exits, prints and leaves the exclude file exactly as the positional `exclude ENTRY...`
    of the same entries over the same prior bytes, which gives AC-2.2's lines and bytes."""
    entries_file = property_clone.root.parent / ENTRIES_FILENAME
    write_bytes(path=entries_file, data=entries_file_bytes(entries=case.entries, ending=ending, last_ended=last_ended))
    expected, appended = expected_exclude(prior=case.prior, entries=case.entries)

    with pytest.MonkeyPatch.context() as patch:
        module = load_script(monkeypatch=patch)
        write_bytes(path=property_clone.exclude, data=case.prior)
        positional = run_main(
            module=module, root=property_clone.root, argv=[CMD_EXCLUDE, *case.entries], monkeypatch=patch
        )
        after_positional = read_or_absent(path=property_clone.exclude)
        write_bytes(path=property_clone.exclude, data=case.prior)
        argv = [CMD_EXCLUDE, OPTION_ENTRIES_FILE, str(entries_file)]
        from_file = run_main(module=module, root=property_clone.root, argv=argv, monkeypatch=patch)
        after_file = read_or_absent(path=property_clone.exclude)

    assert positional == Outcome(code=EXIT_OK, out=excluded_output(entries=appended)), case
    assert after_positional == expected, f"{case}: the positional call left {after_positional!r}"
    assert from_file == positional, (
        f"{case}: {OPTION_ENTRIES_FILE} gave {from_file!r}, the positional call {positional!r}"
    )
    assert after_file == after_positional, (
        f"{case}: {OPTION_ENTRIES_FILE} left {after_file!r}, the positional call {after_positional!r}"
    )


@pytest.mark.parametrize(argnames="form", argvalues=ENTRIES_FILE_FORMS)
@pytest.mark.parametrize(
    argnames="data",
    argvalues=[data for data, _ in ENTRIES_FILE_LAYOUTS],
    ids=[label for _, label in ENTRIES_FILE_LAYOUTS],
)
def test_an_entries_file_appends_its_whole_lines(
    data: bytes, form: str, repos: Repositories, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #231 AC-1.1: FILE's whole lines, as `whole_lines` reads the exclude file (one carriage return at a line's
    end dropped, a last line with no line feed included), a leading UTF-8 byte-order mark dropped, are the entries:
    `exclude --entries-file FILE`, FILE given relative to the working directory or absolute, prints `excluded <entry>`
    for each and appends each and a line feed after every byte the exclude file held."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)
    argument = placed_entries_file(project=project, base=tmp_path, form=form, data=data)

    outcome = run_main(
        module=module, root=project, argv=[CMD_EXCLUDE, OPTION_ENTRIES_FILE, argument], monkeypatch=monkeypatch
    )

    assert outcome == Outcome(code=EXIT_OK, out=excluded_output(entries=FILE_ENTRIES)), (
        f"{OPTION_ENTRIES_FILE} {argument} holding {data!r} gave {outcome!r}"
    )
    after = exclude.read_bytes()
    assert after == SEEDED_EXCLUDE + appended_bytes(entries=FILE_ENTRIES), f"{data!r}: the exclude file holds {after!r}"


@pytest.mark.parametrize(argnames="form", argvalues=ENTRIES_FILE_FORMS)
@pytest.mark.parametrize(argnames="before", argvalues=REFUSED_PREFIXES, ids=REFUSED_PREFIX_IDS)
def test_an_entries_file_line_that_is_not_utf_8_writes_no_entry(
    before: Tuple[str, ...],
    form: str,
    repos: Repositories,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #231 AC-1.1, DL-003: a FILE line holding the bytes `/caf\\xe9`, alone and after valid entries, decoded
    with `surrogateescape`, meets `_entry_problem`'s refusal: `exclude --entries-file FILE` exits 1, prints nothing,
    logs the line as not valid Unicode text, and leaves the exclude file byte-identical."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)
    data = entries_file_bytes(entries=before) + UNDECODABLE_ENTRY_BYTES
    argument = placed_entries_file(project=project, base=tmp_path, form=form, data=data)

    outcome = run_main(
        module=module, root=project, argv=[CMD_EXCLUDE, OPTION_ENTRIES_FILE, argument], monkeypatch=monkeypatch
    )

    assert outcome == Outcome(code=EXIT_ERROR, out=NO_OUTPUT), f"{data!r} gave {outcome!r}: {caplog.text!r}"
    assert exclude.read_bytes() == SEEDED_EXCLUDE, f"{data!r}: the refused exclude changed {exclude}"
    assert UNDECODABLE_ENTRY_START in caplog.text, f"the error does not name the line: {caplog.text!r}"
    assert NOT_UNICODE in caplog.text, f"the error does not say {NOT_UNICODE!r}: {caplog.text!r}"


@pytest.mark.parametrize(argnames="drive_path", argvalues=DRIVE_PATH_ENTRIES, ids=DRIVE_PATH_IDS)
@pytest.mark.parametrize(argnames="before", argvalues=REFUSED_PREFIXES, ids=REFUSED_PREFIX_IDS)
@pytest.mark.parametrize(argnames="channel", argvalues=ENTRY_CHANNELS)
def test_a_drive_path_is_refused_naming_the_entries_file(
    channel: str,
    before: Tuple[str, ...],
    drive_path: str,
    repos: Repositories,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #231 AC-3: a drive path, `C:/Program Files/Git/venv` (what Git Bash makes of `/venv`) or the same with a
    lower-case letter, alone and after valid entries, as an argument or a line of FILE, makes `exclude` exit 1 and
    print nothing; the exclude file stays byte-identical, and the error names the entry, says a drive path is what Git
    Bash makes of an argument that starts with `/`, and names `--entries-file`, where the entries go."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)
    argv = channel_argv(channel=channel, entries=(*before, drive_path), base=tmp_path)

    outcome = run_main(module=module, root=project, argv=argv, monkeypatch=monkeypatch)

    assert outcome == Outcome(code=EXIT_ERROR, out=NO_OUTPUT), f"{argv} gave {outcome!r}: {caplog.text!r}"
    assert exclude.read_bytes() == SEEDED_EXCLUDE, f"{argv}: the refused exclude changed {exclude}"
    assert drive_path in caplog.text, f"the error does not name {drive_path!r}: {caplog.text!r}"
    assert GIT_BASH_CLAUSE in caplog.text, f"the error does not say {GIT_BASH_CLAUSE!r}: {caplog.text!r}"
    assert OPTION_ENTRIES_FILE in caplog.text, f"the error does not name {OPTION_ENTRIES_FILE}: {caplog.text!r}"


@pytest.mark.parametrize(argnames="state", argvalues=FILE_STATES)
def test_a_missing_or_empty_entries_file_exits_1_naming_it(
    state: str, repos: Repositories, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Issue #231 AC-1.2: `exclude --entries-file FILE`, FILE missing or empty (it holds no line), exits 1, prints
    nothing and logs an error naming FILE; the exclude file stays byte-identical."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)
    entries_file = staged_entries_path(base=tmp_path)
    if state == FILE_STATE_EMPTY:
        write_bytes(path=entries_file, data=NO_BYTES)
    assert entries_file.is_file() == (state == FILE_STATE_EMPTY), f"{entries_file} is not {state}"

    outcome = run_main(
        module=module,
        root=project,
        argv=[CMD_EXCLUDE, OPTION_ENTRIES_FILE, str(entries_file)],
        monkeypatch=monkeypatch,
    )

    assert outcome == Outcome(code=EXIT_ERROR, out=NO_OUTPUT), f"the {state} FILE gave {outcome!r}: {caplog.text!r}"
    assert str(entries_file) in caplog.text, f"the error does not name {entries_file}: {caplog.text!r}"
    assert exclude.read_bytes() == SEEDED_EXCLUDE, f"the {state} FILE changed {exclude}"


@pytest.mark.parametrize(argnames="case", argvalues=USAGE_CASES)
def test_both_channels_or_neither_is_a_usage_error_naming_both(
    case: str, repos: Repositories, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #231 AC-1.2: `exclude` given a positional entry and `--entries-file FILE` (in either order), or neither,
    is argparse's usage exit, 2: nothing is printed on standard output, the error line names both `ENTRY` and
    `--entries-file`, and the exclude file stays byte-identical, though FILE holds valid entries."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)
    entries_file = staged_entries_path(base=tmp_path)
    write_bytes(path=entries_file, data=entries_file_bytes(entries=FILE_ENTRIES))
    argv = usage_argv(case=case, entries_file=str(entries_file))

    outcome, errors = run_main_with_errors(module=module, root=project, argv=argv, monkeypatch=monkeypatch)

    error_lines = [line for line in errors.splitlines() if USAGE_ERROR_MARK in line]
    assert outcome == Outcome(code=EXIT_USAGE, out=NO_OUTPUT), f"{argv} gave {outcome!r}: {errors!r}"
    assert any(ENTRY_METAVAR in line and OPTION_ENTRIES_FILE in line for line in error_lines), (
        f"{argv}: no error line names both {ENTRY_METAVAR} and {OPTION_ENTRIES_FILE}: {error_lines!r}"
    )
    assert exclude.read_bytes() == SEEDED_EXCLUDE, f"{argv}: the usage error changed {exclude}"


@pytest.mark.parametrize(argnames="channel", argvalues=ENTRY_CHANNELS)
def test_the_unanchored_rule_8_lines_are_appended_on_each_channel(
    channel: str, repos: Repositories, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #231 UB-2: `__pycache__/`, `*.py[cod]` and `venv/`, the unanchored lines Rule 8 keeps, are appended as
    arguments and through `--entries-file`: `exclude` prints `excluded <entry>` for each and appends each and a line
    feed after every byte the exclude file held. The positional row passes before the change as well."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)
    argv = channel_argv(channel=channel, entries=UNANCHORED_RULE_8_ENTRIES, base=tmp_path)

    outcome = run_main(module=module, root=project, argv=argv, monkeypatch=monkeypatch)

    assert outcome == Outcome(code=EXIT_OK, out=excluded_output(entries=UNANCHORED_RULE_8_ENTRIES)), (
        f"{argv} gave {outcome!r}"
    )
    after = exclude.read_bytes()
    assert after == SEEDED_EXCLUDE + appended_bytes(entries=UNANCHORED_RULE_8_ENTRIES), (
        f"{argv}: the exclude file holds {after!r}"
    )


# --- AC-2.1: a tracked path is never written --------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="command", argvalues=WRITING_COMMANDS)
def test_a_tracked_target_path_is_refused_before_any_write(
    command: str, repos: Repositories, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.1: `marker` where the target tracks `.claude/FRAMEWORK_COMMIT`, and `instructions` where it tracks
    `CLAUDE.local.md`, exit 1 and print nothing; the tracked file and the clone's exclude file stay byte-identical
    (design D3: the refusal comes before any write)."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    target = TARGET_OF[command]
    repos.track(project=project, files={target: TRACKED_BYTES})
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)
    source = write_source(base=tmp_path, text=SOURCE_TEXT)

    outcome = run_main(
        module=module, root=project, argv=writing_argv(command=command, source=source), monkeypatch=monkeypatch
    )

    assert outcome == Outcome(code=EXIT_ERROR, out=NO_OUTPUT)
    assert (project / target).read_bytes() == TRACKED_BYTES
    assert exclude.read_bytes() == SEEDED_EXCLUDE


# --- AC-4.1: the marker ---------------------------------------------------------------------------------------------


def test_marker_writes_its_line_after_its_entry(repos: Repositories, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-4.1, design D3: `marker --line LINE` with a well-formed line prints `wrote .claude/FRAMEWORK_COMMIT`, writes
    LINE and a line feed to the untracked marker, and appends `/.claude/FRAMEWORK_COMMIT` to the clone's exclude file
    after every line it held."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)

    outcome = run_main(
        module=module, root=project, argv=[CMD_MARKER, OPTION_LINE, VALID_MARKER_LINE], monkeypatch=monkeypatch
    )

    assert outcome == Outcome(code=EXIT_OK, out=one_line(text=f"{WORD_WROTE} {MARKER_RELATIVE}"))
    assert read_or_absent(path=project / MARKER_RELATIVE) == encoded(text=one_line(text=VALID_MARKER_LINE))
    assert exclude.read_bytes() == SEEDED_EXCLUDE + encoded(text=one_line(text=MARKER_ENTRY))


def test_marker_writes_a_sha_256_line_after_its_entry(repos: Repositories, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-4.1, design D3: `marker --line LINE` with a well-formed line whose sha is a full SHA-256 commit name,
    sixty-four lowercase hexadecimal digits, prints `wrote .claude/FRAMEWORK_COMMIT`, writes LINE and a line feed to
    the untracked marker, and appends `/.claude/FRAMEWORK_COMMIT` to the clone's exclude file after every line it
    held."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)

    outcome = run_main(
        module=module, root=project, argv=[CMD_MARKER, OPTION_LINE, VALID_SHA_256_MARKER_LINE], monkeypatch=monkeypatch
    )

    assert outcome == Outcome(code=EXIT_OK, out=one_line(text=f"{WORD_WROTE} {MARKER_RELATIVE}"))
    assert read_or_absent(path=project / MARKER_RELATIVE) == encoded(text=one_line(text=VALID_SHA_256_MARKER_LINE))
    assert exclude.read_bytes() == SEEDED_EXCLUDE + encoded(text=one_line(text=MARKER_ENTRY))


@pytest.mark.parametrize(
    argnames="line",
    argvalues=[line for line, _ in MALFORMED_MARKER_LINES],
    ids=[label for _, label in MALFORMED_MARKER_LINES],
)
def test_a_malformed_marker_line_writes_nothing(
    line: str, repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.1, design D3: a LINE that is not exactly a full lowercase hexadecimal sha, a date and a release tag, each
    matched whole and separated by single spaces, makes `marker` exit 1 and print nothing; the marker stays absent and
    the exclude file byte-identical. An abbreviated sha, one of 39, 41, 63 or 65 digits, and an upper-case one of 40 or
    64 digits are each refused in a line that is otherwise well formed."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)

    outcome = run_main(module=module, root=project, argv=[CMD_MARKER, OPTION_LINE, line], monkeypatch=monkeypatch)

    assert outcome == Outcome(code=EXIT_ERROR, out=NO_OUTPUT)
    assert not (project / MARKER_RELATIVE).exists()
    assert exclude.read_bytes() == SEEDED_EXCLUDE


# --- UB-2, AC-3.1 (issue #194, design D1 and D2): the Kiro marker -----------------------------------------------------


def client_marker_argv(*, client: str) -> List[str]:
    """`marker --client <client> --line` with a well-formed line."""
    return [CMD_MARKER, OPTION_CLIENT, client, OPTION_LINE, VALID_MARKER_LINE]


def test_get_prints_committed_for_a_kiro_marker_and_no_record(
    repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """UNIT-1, UB-2, design D1: a target that tracks `.kiro/FRAMEWORK_COMMIT`, with no mode record and no
    `.claude/FRAMEWORK_COMMIT`, is a committed install: `get` prints `committed`."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    repos.track(project=project, files={KIRO_MARKER_RELATIVE: encoded(text=one_line(text=VALID_MARKER_LINE))})

    answered = run_main(module=module, root=project, argv=[CMD_GET], monkeypatch=monkeypatch)

    assert not record_path(common=repos.common(project=project)).exists()
    assert not (project / MARKER_RELATIVE).exists(), f"{MARKER_RELATIVE} exists: the row judges the Kiro marker alone"
    assert answered == Outcome(code=EXIT_OK, out=one_line(text=MODE_COMMITTED)), (
        f"get with {KIRO_MARKER_RELATIVE} and no record gave {answered!r}"
    )


def test_a_record_wins_over_the_kiro_marker(repos: Repositories, monkeypatch: pytest.MonkeyPatch) -> None:
    """UNIT-2, UB-2, design D1: where `.kiro/FRAMEWORK_COMMIT` exists and the record says `no-commit`, `get` prints the
    record's mode: the record is read before any marker. It passes before the change as well."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    repos.track(project=project, files={KIRO_MARKER_RELATIVE: encoded(text=one_line(text=VALID_MARKER_LINE))})
    write_bytes(path=record_path(common=repos.common(project=project)), data=record_bytes(mode=MODE_NO_COMMIT))

    answered = run_main(module=module, root=project, argv=[CMD_GET], monkeypatch=monkeypatch)

    assert answered == Outcome(code=EXIT_OK, out=one_line(text=MODE_NO_COMMIT))


def test_marker_for_kiro_writes_its_line_after_its_entry(repos: Repositories, monkeypatch: pytest.MonkeyPatch) -> None:
    """UNIT-3, AC-3.1, design D2: `marker --client kiro --line LINE` with a well-formed line prints `wrote
    .kiro/FRAMEWORK_COMMIT`, appends `/.kiro/FRAMEWORK_COMMIT` once to the clone's exclude file after every byte it
    held, writes LINE and a line feed to the untracked `.kiro/FRAMEWORK_COMMIT`, and writes no
    `.claude/FRAMEWORK_COMMIT`."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)

    outcome = run_main(
        module=module, root=project, argv=client_marker_argv(client=CLIENT_KIRO), monkeypatch=monkeypatch
    )

    assert outcome == Outcome(code=EXIT_OK, out=one_line(text=f"{WORD_WROTE} {KIRO_MARKER_RELATIVE}")), (
        f"marker {OPTION_CLIENT} {CLIENT_KIRO} gave {outcome!r}"
    )
    assert exclude.read_bytes() == SEEDED_EXCLUDE + encoded(text=one_line(text=KIRO_MARKER_ENTRY))
    assert read_or_absent(path=project / KIRO_MARKER_RELATIVE) == encoded(text=one_line(text=VALID_MARKER_LINE))
    assert not (project / MARKER_RELATIVE).exists(), f"marker {OPTION_CLIENT} {CLIENT_KIRO} wrote {MARKER_RELATIVE}"


def test_a_tracked_kiro_marker_is_refused_before_any_write(
    repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """UNIT-4, AC-3.1, design D2: `marker --client kiro` where the target tracks `.kiro/FRAMEWORK_COMMIT` exits 1 and
    prints nothing; the tracked marker and the clone's exclude file stay byte-identical, and no
    `.claude/FRAMEWORK_COMMIT` is written (the refusal comes before any write)."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    repos.track(project=project, files={KIRO_MARKER_RELATIVE: TRACKED_BYTES})
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)

    outcome = run_main(
        module=module, root=project, argv=client_marker_argv(client=CLIENT_KIRO), monkeypatch=monkeypatch
    )

    assert outcome == Outcome(code=EXIT_ERROR, out=NO_OUTPUT), (
        f"marker {OPTION_CLIENT} {CLIENT_KIRO} over a tracked {KIRO_MARKER_RELATIVE} gave {outcome!r}"
    )
    assert (project / KIRO_MARKER_RELATIVE).read_bytes() == TRACKED_BYTES
    assert exclude.read_bytes() == SEEDED_EXCLUDE
    assert not (project / MARKER_RELATIVE).exists()


def test_marker_takes_no_other_client(repos: Repositories, monkeypatch: pytest.MonkeyPatch) -> None:
    """UNIT-5, design D2: `marker --client codex` is argparse's usage exit, 2, before any write: nothing is printed,
    nothing is written under the root, and the clone's exclude file stays byte-identical. It passes before the change
    as well."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)

    outcome = run_main(
        module=module, root=project, argv=client_marker_argv(client=OTHER_CLIENT), monkeypatch=monkeypatch
    )

    assert outcome == Outcome(code=EXIT_USAGE, out=NO_OUTPUT)
    written = sorted(entry.name for entry in project.iterdir())
    assert written == [GIT_DIR_NAME], f"marker {OPTION_CLIENT} {OTHER_CLIENT} wrote under the root: {written}"
    assert exclude.read_bytes() == SEEDED_EXCLUDE


def test_the_markers_are_the_update_checks_markers(monkeypatch: pytest.MonkeyPatch) -> None:
    """UNIT-6, design D1 and D2: `MARKER_OF` maps `claude` to `.claude/FRAMEWORK_COMMIT` and `kiro` to
    `.kiro/FRAMEWORK_COMMIT`, and its values are the `as_posix()` forms of `framework_update_check.MARKER_PATHS`, the
    update check's one list of markers, which `get`'s fallback reads."""
    module = load_script(monkeypatch=monkeypatch, names=MARKER_OF_NAMES)
    update_check = module.framework_update_check
    assert hasattr(update_check, NAME_MARKER_PATHS), f"{update_check.__name__} defines no {NAME_MARKER_PATHS}"
    markers = dict(module.MARKER_OF)
    update_check_markers = sorted(path.as_posix() for path in update_check.MARKER_PATHS)

    assert markers == dict(EXPECTED_MARKER_OF), f"{NAME_MARKER_OF} is {markers!r}"
    assert sorted(markers.values()) == update_check_markers, (
        f"{NAME_MARKER_OF}'s markers {sorted(markers.values())!r} are not {NAME_MARKER_PATHS} {update_check_markers!r}"
    )


# --- AC-3.1, AC-3.2: CLAUDE.local.md ----------------------------------------------------------------------------------


def test_instructions_leave_a_tracked_claude_md_as_it_was(
    repos: Repositories, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.1, design D3: `instructions --from FILE` in a target that tracks `CLAUDE.md` prints `wrote
    CLAUDE.local.md`, leaves `CLAUDE.md` byte-identical, replaces an untracked `CLAUDE.local.md` with FILE's text and
    a final line feed, and appends `/CLAUDE.local.md` to the clone's exclude file after every line it held."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    repos.track(project=project, files={ROOT_INSTRUCTIONS: ROOT_INSTRUCTIONS_BYTES})
    write_bytes(path=project / LOCAL_INSTRUCTIONS, data=OLD_LOCAL_BYTES)
    exclude = exclude_path(common=repos.common(project=project))
    write_bytes(path=exclude, data=SEEDED_EXCLUDE)
    source = write_source(base=tmp_path, text=SOURCE_TEXT)

    outcome = run_main(
        module=module, root=project, argv=[CMD_INSTRUCTIONS, OPTION_FROM, str(source)], monkeypatch=monkeypatch
    )

    assert outcome == Outcome(code=EXIT_OK, out=one_line(text=f"{WORD_WROTE} {LOCAL_INSTRUCTIONS}"))
    assert (project / ROOT_INSTRUCTIONS).read_bytes() == ROOT_INSTRUCTIONS_BYTES
    assert read_or_absent(path=project / LOCAL_INSTRUCTIONS) == encoded(text=one_line(text=SOURCE_TEXT))
    assert exclude.read_bytes() == SEEDED_EXCLUDE + encoded(text=one_line(text=INSTRUCTIONS_ENTRY))


@pytest.mark.parametrize(
    argnames=("agents", "text", "expected", "imports"), argvalues=INSTRUCTIONS_CASES, ids=INSTRUCTIONS_CASE_IDS
)
def test_instructions_import_a_root_agents_md_once(
    agents: bool,
    text: str,
    expected: str,
    imports: int,
    repos: Repositories,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """AC-3.2, design D3: where the root holds a file `AGENTS.md` and no line of FILE is exactly `@AGENTS.md`,
    `CLAUDE.local.md` is that line, an empty line, then FILE's text and a final line feed; without a root `AGENTS.md`
    it holds no import line; a FILE that already holds the line does not get a second."""
    module = load_script(monkeypatch=monkeypatch)
    project = repos.repository()
    if agents:
        repos.track(project=project, files={AGENTS_FILE: AGENTS_BYTES})
    source = write_source(base=tmp_path, text=text)

    outcome = run_main(
        module=module, root=project, argv=[CMD_INSTRUCTIONS, OPTION_FROM, str(source)], monkeypatch=monkeypatch
    )

    assert outcome == Outcome(code=EXIT_OK, out=one_line(text=f"{WORD_WROTE} {LOCAL_INSTRUCTIONS}"))
    written = read_or_absent(path=project / LOCAL_INSTRUCTIONS)
    assert written is not None, f"{LOCAL_INSTRUCTIONS} was not written"
    assert written == encoded(text=expected)
    assert written.decode(encoding=TEXT_ENCODING).split(sep=LINE_FEED).count(IMPORT_LINE) == imports


# --- AC-2.3 (issue #180, design D2): the hidden paths ---------------------------------------------------------------


@dataclass(frozen=True)
class Layout:
    """The files and directories one example makes under the root, as `/`-separated paths relative to it; every
    directory a path lies below is one of `directories`."""

    directories: Tuple[str, ...]
    files: Tuple[str, ...]

    @property
    def existing(self) -> FrozenSet[str]:
        return frozenset((*self.directories, *self.files))


@dataclass(frozen=True)
class HiddenCase:
    """The tree under the root, and the bytes of the clone's exclude file."""

    layout: Layout
    data: bytes


def make_layout(*, root: Path, layout: Layout) -> None:
    """Everything under `root` but its `.git` removed, then `layout` made there."""
    for child in [entry for entry in root.iterdir() if entry.name != GIT_DIR_NAME]:
        if child.is_dir():
            shutil.rmtree(path=child)
        else:
            child.unlink()
    for directory in layout.directories:
        (root / directory).mkdir(parents=True, exist_ok=True)
    for relative in layout.files:
        write_bytes(path=root / relative, data=HIDDEN_FILE_BYTES)


def named_path(*, line: bytes) -> Optional[str]:
    """Design D2's reading of one whole line: the path it names, relative to the root, or None where it names none: it
    is not UTF-8, does not start with `/`, holds a wildcard or a backslash, or is empty once its leading `/` and one
    trailing `/` are dropped."""
    try:
        text = line.decode(encoding=TEXT_ENCODING)
    except UnicodeDecodeError:
        return None
    if not text.startswith(ENTRY_ANCHOR) or any(character in text for character in UNHIDDEN_CHARACTERS):
        return None
    path = text[len(ENTRY_ANCHOR) :]
    if path.endswith(PATH_SEPARATOR):
        path = path[: -len(PATH_SEPARATOR)]
    return path or None


def expected_hidden_paths(*, data: bytes, existing: FrozenSet[str]) -> Tuple[str, ...]:
    """Design D2: the path each whole line of `data` names, where it is one of `existing`, in the file's order, each
    once."""
    kept: List[str] = []
    for line in whole_lines(data=data):
        path = named_path(line=line)
        if path is not None and path in existing and path not in kept:
            kept.append(path)
    return tuple(kept)


def anchored_line(*, path: str, trailing: str) -> bytes:
    """`/<path>`, with one trailing `/` or none."""
    return encoded(text=f"{ENTRY_ANCHOR}{path}{trailing}")


def unanchored_line(*, prefix: str, path: str, trailing: str) -> bytes:
    """`<path>` after one of `UNANCHORED_PREFIXES`, with one trailing `/` or none: a line that does not start with
    `/`."""
    return encoded(text=f"{prefix}{path}{trailing}")


def wildcard_line(*, path: str, wildcard: str) -> bytes:
    """`/<path>` and one of git's wildcards after it."""
    return encoded(text=f"{ENTRY_ANCHOR}{path}{wildcard}")


def backslash_line(*, path: str, trailing: str) -> bytes:
    """`/<path>` with its `/` a backslash, and one trailing backslash or none: a path Windows reads through the
    backslash."""
    return encoded(text=f"{ENTRY_ANCHOR}{path.replace(PATH_SEPARATOR, BACKSLASH)}{trailing}")


def undecodable_line(*, path: str) -> bytes:
    """`/<path>` and a byte no UTF-8 text holds."""
    return encoded(text=f"{ENTRY_ANCHOR}{path}") + NOT_UTF8_BYTE


CANDIDATES = st.sampled_from(elements=CANDIDATE_PATHS)
SLASHES = st.sampled_from(elements=TRAILING_SLASHES)
ANCHORED_LINES = st.builds(anchored_line, path=CANDIDATES, trailing=SLASHES)
#: Lines that name no path whatever exists, one kind each.
UNHIDDEN_LINES = st.one_of(
    st.builds(unanchored_line, prefix=st.sampled_from(elements=UNANCHORED_PREFIXES), path=CANDIDATES, trailing=SLASHES),
    st.builds(wildcard_line, path=CANDIDATES, wildcard=st.sampled_from(elements=WILDCARDS)),
    st.builds(
        backslash_line,
        path=st.sampled_from(elements=DEEP_PATHS),
        trailing=st.sampled_from(elements=TRAILING_BACKSLASHES),
    ),
    st.builds(undecodable_line, path=CANDIDATES),
    st.sampled_from(elements=EMPTY_PATH_LINES),
)
#: Half the drawn lines anchored, so most drawn files name some path that exists.
EXCLUDE_LINES = st.one_of(ANCHORED_LINES, UNHIDDEN_LINES)
LINE_ENDING_BYTES = st.sampled_from(elements=(LINE_FEED_BYTE, encoded(text=CRLF)))


@st.composite
def layouts(draw: st.DrawFn) -> Layout:
    """A tree under the root: each name of `TOP_NAMES` absent, a file or a directory, and below each directory each name
    of `CHILD_NAMES` absent, a file or a directory."""
    kinds: Dict[str, str] = {}
    for path in CANDIDATE_PATHS:
        parent = path.rpartition(PATH_SEPARATOR)[0]
        if not parent or kinds.get(parent) == KIND_DIRECTORY:
            kinds[path] = draw(strategy=st.sampled_from(elements=PATH_KINDS))
    return Layout(
        directories=tuple(path for path, kind in kinds.items() if kind == KIND_DIRECTORY),
        files=tuple(path for path, kind in kinds.items() if kind == KIND_FILE),
    )


@st.composite
def hidden_cases(draw: st.DrawFn) -> HiddenCase:
    """AC-2.3: a drawn tree, and an exclude file of drawn lines naming its paths, existing and absent, each line ended
    by a line feed or a carriage return and a line feed, the last with or without its ending."""
    layout = draw(strategy=layouts())
    ended_lines = st.tuples(EXCLUDE_LINES, LINE_ENDING_BYTES)
    lines = draw(
        strategy=st.lists(elements=ended_lines, min_size=HIDDEN_LINES_MIN_SIZE, max_size=HIDDEN_LINES_MAX_SIZE)
    )
    pieces = [text + ending for text, ending in lines]
    if pieces and not draw(strategy=st.booleans()):
        pieces[-1] = lines[-1][0]
    return HiddenCase(layout=layout, data=NO_BYTES.join(pieces))


#: Every kind of line over a tree of every kind. Kept: `/alpha/` (CRLF), `/beta.py/` (a file, its trailing `/` dropped),
#: `/alpha/two/` and the last line, `/alpha/one.py`, which has no line feed. No path: the comment, `__pycache__/`,
#: `/x[1]` (an existing file), `/gamma*`, `/gamm?`, `!/gamma`, ` /gamma`, `/alpha\two`, the undecodable `/alpha/one.py`,
#: `/absent`, `/` and the second `/alpha`.
LAYOUT_EVERY_KIND = Layout(directories=("alpha", "alpha/two", "gamma"), files=("alpha/one.py", "beta.py", "x[1]"))
CASE_EVERY_LINE_KIND = HiddenCase(
    layout=LAYOUT_EVERY_KIND,
    data=(
        b"# the hidden install\r\n/alpha/\r\n/beta.py/\n__pycache__/\n/x[1]\n/gamma*\n/gamm?\n!/gamma\n /gamma\n"
        b"/alpha\\two\n/alpha/one.py\xff\n/absent\n/\n/alpha\n/alpha/two/\n/alpha/one.py"
    ),
)
#: One directory in three spellings: `gamma`, once.
CASE_ONE_PATH_THREE_TIMES = HiddenCase(
    layout=Layout(directories=("gamma",), files=()), data=b"/gamma\r\n/gamma/\n/gamma"
)
#: Anchored lines over an empty tree: no path.
CASE_NOTHING_EXISTS = HiddenCase(layout=Layout(directories=(), files=()), data=b"/alpha\n/beta.py/\r\n")
#: An exclude file that exists and is empty, over a tree of every kind: no path.
CASE_EMPTY_FILE_OVER_A_TREE = HiddenCase(layout=LAYOUT_EVERY_KIND, data=NO_BYTES)


@pytest.fixture(scope="module")
def hidden_clone(tmp_path_factory: pytest.TempPathFactory) -> PropertyClone:
    """Module-scoped, as `property_clone` is, so the AC-2.3 property's `@given` signature holds no function-scoped
    fixture."""
    repositories = Repositories(base=tmp_path_factory.mktemp(basename=HIDDEN_BASE_NAME))
    root = repositories.repository()
    return PropertyClone(root=root, exclude=exclude_path(common=repositories.common(project=root)))


@hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
@hypothesis.given(case=hidden_cases())
@hypothesis.example(case=CASE_EVERY_LINE_KIND)
@hypothesis.example(case=CASE_ONE_PATH_THREE_TIMES)
@hypothesis.example(case=CASE_NOTHING_EXISTS)
@hypothesis.example(case=CASE_EMPTY_FILE_OVER_A_TREE)
def test_hidden_paths_are_the_anchored_existing_entries(hidden_clone: PropertyClone, case: HiddenCase) -> None:
    """AC-2.3, design D2: for any exclude file mixing anchored and unanchored lines, wildcards, backslashes, comments,
    negations, undecodable bytes, CRLF endings, a last line without a line feed, duplicates and trailing slashes, over
    any tree of existing and absent files and directories, `hidden_paths` gives the path of each whole line that decodes
    as UTF-8, starts with `/` and holds none of `*`, `?`, `[` and `\\`, its leading `/` and one trailing `/` dropped,
    where it is not empty and exists under the root: in the file's order, each once."""
    make_layout(root=hidden_clone.root, layout=case.layout)
    write_bytes(path=hidden_clone.exclude, data=case.data)
    expected = expected_hidden_paths(data=case.data, existing=case.layout.existing)

    with pytest.MonkeyPatch.context() as patch:
        module = load_script(monkeypatch=patch, names=HIDDEN_PATHS_NAMES)
        hidden = module.hidden_paths(clone=module.Clone.at(root=hidden_clone.root))

    assert hidden == expected, f"{case}: hidden_paths gave {hidden!r}, expected {expected!r}"


def test_hidden_paths_without_an_exclude_file_is_empty(repos: Repositories, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.3, design D2: with no `info/exclude` in the clone's git common directory, `hidden_paths` gives the empty
    tuple, though the hidden install's files exist under the root, and writes no exclude file."""
    module = load_script(monkeypatch=monkeypatch, names=HIDDEN_PATHS_NAMES)
    project = repos.repository()
    common = repos.common(project=project)
    if (common / INFO_DIR_NAME).exists():
        shutil.rmtree(path=common / INFO_DIR_NAME)
    for relative in HIDDEN_INSTALL_FILES:
        write_bytes(path=project / relative, data=HIDDEN_FILE_BYTES)

    hidden = module.hidden_paths(clone=module.Clone.at(root=project))

    assert hidden == NO_PATHS
    assert not exclude_path(common=common).exists(), "hidden_paths wrote the exclude file it reads"


def test_hidden_paths_from_a_linked_worktree_reads_the_common_exclude_file(
    repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.3, design D2: from a linked worktree, `hidden_paths` reads `info/exclude` in the clone's git common
    directory, the main checkout's `.git`, and keeps the entries that exist under the linked worktree's root, in the
    file's order; an entry naming a path of the main checkout only, and one that only the exclude file in the linked
    worktree's own git directory (`.git/worktrees/<name>`) holds, are no hidden paths."""
    module = load_script(monkeypatch=monkeypatch, names=HIDDEN_PATHS_NAMES)
    project = repos.repository()
    repos.track(project=project, files={ROOT_INSTRUCTIONS: ROOT_INSTRUCTIONS_BYTES})
    linked = repos.linked_worktree(project=project)
    common = repos.common(project=project)
    shared = repos.common(project=linked)
    own = repos.own_git_dir(checkout=linked)
    assert shared.samefile(other_path=common), f"{linked} names the git common directory {shared}, not {common}"
    assert not own.samefile(other_path=common), f"{linked}'s own git directory is the common one {common}"
    for relative in (*HIDDEN_INSTALL_FILES, OWN_EXCLUDE_ONLY):
        write_bytes(path=linked / relative, data=HIDDEN_FILE_BYTES)
    write_bytes(path=project / MAIN_CHECKOUT_ONLY, data=HIDDEN_FILE_BYTES)
    write_bytes(path=exclude_path(common=common), data=LINKED_COMMON_EXCLUDE)
    write_bytes(path=exclude_path(common=own), data=LINKED_OWN_EXCLUDE)

    hidden = module.hidden_paths(clone=module.Clone.at(root=linked))

    assert hidden == LINKED_HIDDEN_PATHS, f"from {linked}, hidden_paths gave {hidden!r}"


def inside_exclude(*, line: str) -> bytes:
    """An exclude file of `line`, then `/inside`, each ending in a line feed."""
    return encoded(text=NO_OUTPUT.join(one_line(text=text) for text in (line, INSIDE_LINE)))


def absolute_line(*, directory: Path, form: str) -> str:
    """`/` and the resolved path of `directory`, `/`-separated, with its drive and root (`ABSOLUTE_FORM_WITH_DRIVE`:
    `/C:/…` on Windows, `//…` elsewhere) or with its root only (`ABSOLUTE_FORM_ROOT_ONLY`: `//…`): a line whose rest
    after the leading `/` has an anchor of its own on every platform."""
    resolved = directory.resolve()
    if form == ABSOLUTE_FORM_WITH_DRIVE:
        rest = resolved.as_posix()
    else:
        rest = f"{PATH_SEPARATOR}{PATH_SEPARATOR.join(resolved.parts[1:])}"
    return f"{ENTRY_ANCHOR}{rest}"


@pytest.mark.parametrize(
    argnames="line", argvalues=[line for line, _ in OUTSIDE_ROOT_LINES], ids=[label for _, label in OUTSIDE_ROOT_LINES]
)
def test_hidden_paths_keep_only_paths_strictly_below_the_root(
    line: str, repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #180, AC-2.3, design D2 (mutant M1-06, `_is_under` returning True): over a root holding a directory
    `inside`, an exclude file of a line naming an existing directory whose resolved path is not strictly below the
    resolved root, then `/inside`, gives `("inside",)`: `/..` (the root's parent), `/inside/../..` (a climb out through
    `inside`) and `/inside/..` (the root itself) are no hidden paths."""
    module = load_script(monkeypatch=monkeypatch, names=HIDDEN_PATHS_NAMES)
    project = repos.repository()
    (project / INSIDE_NAME).mkdir()
    assert (project / line[len(ENTRY_ANCHOR) :]).is_dir(), (
        f"{line!r} names no existing directory under {project}, so the row never reaches the containment test"
    )
    write_bytes(path=exclude_path(common=repos.common(project=project)), data=inside_exclude(line=line))

    hidden = module.hidden_paths(clone=module.Clone.at(root=project))

    assert hidden == INSIDE_PATHS, f"{line!r}, then {INSIDE_LINE!r}: hidden_paths gave {hidden!r}"


@pytest.mark.parametrize(argnames="form", argvalues=ABSOLUTE_FORMS)
def test_hidden_paths_drop_an_entry_with_a_drive_or_root_of_its_own(
    form: str, repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #180, AC-2.3, design D2 (mutant M1-07, the `Path(relative).anchor` check removed): over a root holding a
    directory `inside`, an exclude file of a line naming `inside` by its own resolved path, its rest after the leading
    `/` absolute (with its drive and root, `/C:/…` on Windows and `//…` elsewhere, or with its root only, `//…`), then
    `/inside`, gives `("inside",)`: a rest with a drive or a root of its own is no hidden path, though the path it names
    exists and lies below the root."""
    module = load_script(monkeypatch=monkeypatch, names=HIDDEN_PATHS_NAMES)
    project = repos.repository()
    (project / INSIDE_NAME).mkdir()
    line = absolute_line(directory=project / INSIDE_NAME, form=form)
    assert not any(character in line for character in UNHIDDEN_CHARACTERS), (
        f"{line!r} holds a wildcard or a backslash, so the row never reaches the anchor check"
    )
    write_bytes(path=exclude_path(common=repos.common(project=project)), data=inside_exclude(line=line))

    hidden = module.hidden_paths(clone=module.Clone.at(root=project))

    assert hidden == INSIDE_PATHS, f"{line!r}, then {INSIDE_LINE!r}: hidden_paths gave {hidden!r}"


def test_hidden_paths_raise_where_an_entry_cannot_be_resolved(
    repos: Repositories, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #180, AC-2.3, design D2 (mutant M1-14, `_resolved` returning the path on `OSError`): over a root holding a
    directory `inside` and an exclude file `/inside`, where resolving `<root>/inside` raises `OSError`, `hidden_paths`
    raises `InstallModeError` naming that path and the failure, and gives no paths. `pathlib.Path.resolve` raises for
    that one path only, and only around the `hidden_paths` call."""
    module = load_script(monkeypatch=monkeypatch, names=(*HIDDEN_PATHS_NAMES, NAME_BASE_ERROR))
    project = repos.repository()
    unresolvable = project / INSIDE_NAME
    unresolvable.mkdir()
    write_bytes(path=exclude_path(common=repos.common(project=project)), data=encoded(text=one_line(text=INSIDE_LINE)))
    clone = module.Clone.at(root=project)
    original_resolve = Path.resolve

    def failing_resolve(self: Path, strict: bool = False) -> Path:
        if self == unresolvable:
            raise OSError(RESOLVE_FAILURE_DETAIL)
        return original_resolve(self, strict=strict)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=Path, name=NAME_RESOLVE, value=failing_resolve)
        with pytest.raises(expected_exception=module.InstallModeError) as caught:
            module.hidden_paths(clone=clone)

    assert str(unresolvable) in caught.value.message, (
        f"the error does not name {unresolvable}: {caught.value.message!r}"
    )
    assert RESOLVE_FAILURE_DETAIL in caught.value.message, (
        f"the error does not name the failure {RESOLVE_FAILURE_DETAIL!r}: {caught.value.message!r}"
    )
