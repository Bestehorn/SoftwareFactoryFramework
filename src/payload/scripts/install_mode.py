"""install_mode.py - the install mode of one clone, the worktree install (issue #178), the local writes of the
no-commit install (issue #177; the Kiro marker and the Kiro install state, issue #194), and the commands of the
companion repository that holds the work products (issue #174).

Installed from ``src/payload/scripts/install_mode.py`` to ``scripts/install_mode.py``, beside ``framework_settings.py``,
``framework_update_check.py`` and ``suite_semaphore.py``; it imports all three from its own directory, the last for the
companion's lock, as ``framework_update_check.py`` imports the first and the last. Standard library only, Python 3.9+.
Importing it puts its own directory on ``sys.path`` and configures no logging. Setup runs the copy in its staging
export of the pinned release, before anything of the framework exists in the target; every other caller runs
``scripts/install_mode.py``. The working directory is the project root.

USAGE (from the project root)
  python scripts/install_mode.py get
      prints one line: the mode the record holds; with no record, committed where .claude/FRAMEWORK_COMMIT or
      .kiro/FRAMEWORK_COMMIT exists, else not-installed (issue #194)
  python scripts/install_mode.py get --disclosure
      prints one line: the record's "disclosure" member, required or not-required; unasked where there is no record
      or it holds no such member (issue #172)
  python scripts/install_mode.py get --claims
      prints one line: the record's "claims" member, the team's claims place; none where there is no record or it
      holds no such member (issue #191). Not given with --disclosure
  python scripts/install_mode.py set --mode {committed,no-commit} [--disclosure {required,not-required}]
                                     [--claims PLACE]
      writes the record, replacing one that exists; prints "recorded <mode>". With --disclosure, which only the mode
      no-commit takes, the record holds the answer as its "disclosure" member and "recorded disclosure <answer>"
      follows. With --claims, which only the mode no-commit takes, the record holds PLACE, the team's claims place,
      as its "claims" member after the others, and "recorded claims <place>" follows (issue #191). Without either,
      the record holds no such member, an answer or a place the replaced record held not carried over
  python scripts/install_mode.py exclude ENTRY...
  python scripts/install_mode.py exclude --entries-file FILE
      appends, once each and in the order given, every ENTRY the clone's exclude file does not hold as a whole line;
      prints "excluded <entry>" for each entry appended, and writes nothing when every entry is present. With
      --entries-file, the entries are FILE's whole lines in order (FILE as given: relative to the working directory, or
      absolute), read as the exclude file is read, one leading UTF-8 byte-order mark dropped, each line decoded as
      UTF-8 with surrogateescape, and judged and appended exactly as the same entries given as ENTRY (issue #231). Git
      Bash rewrites an argument that starts with "/" into a Windows path, so from Git Bash the entries go in FILE
  python scripts/install_mode.py marker [--client {claude,kiro}] --line "<commit sha> <YYYY-MM-DD> <release tag>"
      excludes /<marker>, then writes LINE and a line feed to <marker>: .claude/FRAMEWORK_COMMIT, or
      .kiro/FRAMEWORK_COMMIT with --client kiro (issue #194); prints "wrote <marker>"
  python scripts/install_mode.py instructions --from FILE
      excludes /CLAUDE.local.md, then writes CLAUDE.local.md: the line @AGENTS.md and an empty line first where the
      root holds a file AGENTS.md and no line of FILE is exactly @AGENTS.md, then FILE's text with a final line feed;
      CLAUDE.md is never touched; prints "wrote CLAUDE.local.md"
  python scripts/install_mode.py companion bind --path CHECKOUT
      from the top of the main checkout of a no-commit install, CHECKOUT the absolute top of a checkout of another
      clone, beside this one: under the lock, moves the hidden work products of the main checkout (the marker,
      config/framework.json, config/delivery.json, the map, the lessons, the ledger, docs/archive/), every hidden
      spec directory of every checkout of the clone (each with its target.json) and the machine files (credentials/,
      config/framework.local.json) into CHECKOUT, and copies the hook runtime (.claude/hooks/ and the hidden files
      under scripts/) where CHECKOUT holds no .claude/hooks/hooks.py; a file CHECKOUT already holds with the same
      bytes is not copied again, one it holds with other bytes refuses the bind. It seeds CHECKOUT's .gitignore and
      .gitattributes where it has none, commits there as companion commit does (never a machine file), merges and
      pushes, writes framework-root.json, then deletes each moved file from this clone and every directory that
      emptied; the runtime stays. Prints "moved <path>" per moved file (a spec directory once), "copied <path>" per
      runtime file copied, "committed <commit>" or "nothing to commit", "pushed <branch>" and "bound <checkout>"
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
  python scripts/install_mode.py worktree-install --path WORKTREE
      from the top of the main checkout of a no-commit install, WORKTREE a linked worktree of its clone (absolute, or
      relative to the working directory): copies every file of the hidden install the main checkout does not track
      under .claude/hooks/, under each hidden entry of scripts/ and under .claude/rules/ (never a __pycache__) to the
      same path in WORKTREE, and where Claude Code keeps the local settings file with the worktree (Windows) writes
      WORKTREE's .claude/settings.local.json: the main checkout's object, each TMPDIR, TEMP and TMP of its env naming
      WORKTREE's tmp/os-temp. Every reason is judged before any write; regular files only, never a link, and nothing
      in the git common directory is written; a failed write or read-back deletes what the run wrote. Prints
      "placed <path>" per file, then "installed <worktree>" with forward slashes. Every copy is excluded, so a plain
      git worktree remove deletes it with the worktree

READER (no command line: ``run_checks.py`` and ``run_tests.py`` call it in the no-commit mode, issue #180)
  hidden_paths(clone=...)
      the paths of the hidden install, read from the exclude file, which is never written: each whole line that decodes
      as UTF-8, starts with "/" and holds none of "*", "?", "[" and "\\", its leading "/" and one trailing "/" dropped,
      where the rest is not empty and names an existing file or directory whose resolved path lies strictly below the
      resolved root; in the file's order, each once, relative to the root; no exclude file gives none

COMPANION NAME (no command line: both wrappers call these for a tracker verb, issue #186 design C1)
  bound_companion(clone=...)
      the companion checkout, resolved, that the clone's root record names where the install state is no-commit (the
      companion mode); None in every other state and with no root record. A mode record it cannot read raises
      ModeRecordError, a root record naming no usable root CompanionRecordError
  remote_location(url=...)
      the host, case folded, and the path parts an origin URL names in the scheme form or, with no scheme, the scp form
      of git-scm.com/docs/git-clone "GIT URLS" (a RemoteLocation); None for a local path, a drive-letter one included,
      an empty host, fewer than two parts, or a part that is empty, "." or "..". It starts no process
  companion_location(checkout=...)
      remote_location of the checkout's origin; CompanionOriginError, a CompanionError, where the checkout is not the
      top of a git checkout, has no origin, or its origin names no repository. No message holds the URL

FILES (in the clone's git common directory, the one ``git rev-parse --git-common-dir`` names: never committed, and the
same for the main checkout and every linked worktree)
  framework-install-mode.json  the mode record: one JSON object, indent 2 and a line feed, written atomically, whose
                               "mode" is "committed" or "no-commit", then, where set was given --disclosure, whose
                               "disclosure" is "required" or "not-required" (issue #172 design C2), then, where set
                               was given --claims, whose "claims" is the team's claims place, a string
                               ``CLAIMS_PLACE_RE`` fully matches: two or more non-empty /-separated parts holding no
                               whitespace, or ASCII digits (issue #191 design C1); a mode reader takes "mode" and
                               ignores every other member. A record that is not UTF-8 JSON, not an object, or whose
                               "mode" is missing or another value is an error naming the file: ``get`` never falls
                               back past it, and neither do ``get --disclosure`` (``read_disclosure``), which refuses
                               a "disclosure" member of any other value, null included, and ``get --claims``
                               (``read_claims``), which refuses a "claims" member that is no claims place, null, a
                               number and a list included, each naming the file and the member.
  info/exclude                 the clone's exclude file, read by git for every worktree of the clone; a whole line is
                               a line's bytes, a last line with no line feed included, one carriage return at its end
                               dropped. Every byte it held is kept, a line feed added first where its last line has
                               none.
  framework-root.json          the root record (issue #182 design D1) naming the companion checkout: written by
                               companion bind, through ``framework_settings.write_root_record``, after its commit and
                               before its deletes, so a bind that stops earlier leaves the stage-1 install working.
                               In the no-commit mode both wrappers read it for every tracker verb
                               (``bound_companion``, issue #186 design C1) and send the verb to the repository or
                               project the companion's origin names (``companion_location``); nothing more is recorded

FILES OF THE COMPANION (the checkout the clone's root record names, issue #174)
  companion.lock               in the companion's git common directory: it holds nothing. companion bind and companion
                               commit open it as ``framework_update_check.open_lock`` opens its lock and take it with
                               ``suite_semaphore.try_lock``, retried with a pause until LOCK_WAIT_SECONDS end, so one
                               command at a time commits in the checkout
  .gitignore, .gitattributes   seeded by companion bind where the companion has none: the machine files, the agent
                               state, the worktrees, venv/, tmp/, reports/ and the Python caches ignored; the ledger,
                               the lessons and docs/archive/*.md merged with merge=union
  .claude/specs/<slug>/target.json
                               the spec's target record, committed with the spec: one JSON object, indent 2 and a line
                               feed, written atomically: "target", the target's origin URL without its user
                               information (``framework_update_check.strip_user_information``, then the <user>@ of an
                               ssh:// or scp-like URL removed); "ref", the checkout's refs/heads/ name; "commit", its
                               HEAD. Rewritten by every companion commit --spec

REFUSALS (each before any write)
  set           --disclosure with the mode committed (issue #172, AC-6.2), named in the error; --claims with the mode
                committed, or a PLACE that is no claims place (issue #191, AC-1.2), each named --claims in the error
  exclude       an entry that is empty, has leading or trailing whitespace, holds a line break or a backslash, starts
                with "#" (a comment) or "!" (a negation), is a drive path (an ASCII letter, ":" and "/": what Git Bash
                makes of an argument that starts with "/", issue #231 AC-3, the error naming --entries-file) or is not
                valid Unicode text; one refused entry writes none. With --entries-file, a FILE that cannot be read or
                holds no line, named in the error (issue #231 AC-1.2). ENTRY and --entries-file both given, or
                neither, is a usage error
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
  companion bind
                every reason listed: the working directory not the top of the main checkout of a no-commit install, of
                a clone without origin, or whose root record names another checkout; CHECKOUT not absolute, holding a
                part (but "..") that ends in a space or a period as given (Windows drops that ending on resolving it),
                refused by ``framework_settings.refuse_root`` once resolved, not the top of a checkout, a checkout of
                the target's own clone, inside a working tree of the clone or holding one, without origin, on no
                branch, or holding a .gitignore under which credentials/<name>, config/framework.local.json,
                .claude/agent-state/<name> or a machine file the bind moves is not ignored. Then, under the lock and
                before any write: a file to take that CHECKOUT holds with other bytes, or that resolves out of its
                checkout or of CHECKOUT (a conflict, named and never read), and a spec directory in a checkout on no
                branch or on a branch with no commit
  worktree-install
                every reason listed, each on a line starting "worktree-install:" that names its path: the working
                directory not in git or not the top of the main checkout of its clone; an install state other than
                no-commit; WORKTREE no linked worktree of the clone (git worktree list does not name it, or names it
                first: the main checkout). Then, before any write: no .claude/hooks/hooks.py in the main checkout; a
                file to carry whose path holds "..", or that resolves anywhere but its own path under the main
                checkout (named and never read), or that lies under no hidden entry of the exclude file; on Windows
                the main checkout's .claude/settings.local.json missing, unreadable, not UTF-8 JSON or not an object;
                a destination WORKTREE tracks, where anything is, whose nearest existing parent is no directory or
                resolves anywhere but its own path under WORKTREE, or that git check-ignore in WORKTREE does not
                report ignored

EXIT CODES  0 done; 1 an install-mode error (each problem on standard error, no traceback): a refusal, a failed git
add or commit (the paths the add staged unstaged unless MERGE_HEAD is present); for companion bind also a copy that
reads back other bytes, a machine file its seeded .gitignore does not ignore, the root record not written (nothing is
deleted, the commit is kept) and a moved file left in the target; for worktree-install also a failed write or
read-back, the path and its error named, then every write of the run undone ("nothing placed remains in <worktree>")
or each file or directory that could not be deleted named; 2 a usage error (argparse's own exit); 3 companion commit
or companion bind committed, not pushed: a failed fetch or push, or a merge git refused or that stopped (aborted, and
standard error names the merge to resolve and every conflicted path), the commit kept, and companion bind still
records and deletes; 10 companion show found no companion bound.
"""

from __future__ import annotations

import argparse
import codecs
import contextlib
import json
import logging
import os
import re
import subprocess  # nosec B404  # git with a fixed argv (rev-parse, ls-files, the companion's git), never a shell
import sys
import time
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Dict, FrozenSet, Iterator, List, Mapping, Optional, Sequence, Set, Tuple, TypeVar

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
#: Issue #172 design C2: the disclosure answer a no-commit record may hold, and what `get --disclosure` prints
#: where the record holds none.
FIELD_DISCLOSURE = "disclosure"
DISCLOSURE_REQUIRED = "required"
DISCLOSURE_NOT_REQUIRED = "not-required"
DISCLOSURES: Tuple[str, ...] = (DISCLOSURE_REQUIRED, DISCLOSURE_NOT_REQUIRED)
STATE_UNASKED = "unasked"
#: Issue #191 design C1: the team's claims place a no-commit record may hold, and what `get --claims` prints where the
#: record holds none.
FIELD_CLAIMS = "claims"
STATE_NO_CLAIMS = "none"
#: A claims place, applied with `re.fullmatch`: two or more non-empty `/`-separated parts holding no whitespace, or
#: ASCII digits. No flags: `\s` is every character `str.isspace` reads as whitespace. Copied as
#: `hooklib.INSTALL_MODE_CLAIMS_RE` (design C2), held equal by `test/test_install_mode_agreement.py`.
CLAIMS_PLACE_RE = re.compile(pattern=r"[^\s/]+(?:/[^\s/]+)+|[0-9]+")
CLAIMS_PLACE_WORDS = "a path of two or more non-empty /-separated parts holding no whitespace, or ASCII digits"
#: The JSON kinds a member that is no string may hold: a refusal names the kind, never the value, which may be deep.
JSON_NULL = "null"
JSON_KINDS: Tuple[Tuple[type, str], ...] = (
    (bool, "a boolean"),
    (int, "a number"),
    (float, "a number"),
    (list, "an array"),
    (dict, "an object"),
)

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
#: Issue #194 design D2: the Kiro install's marker, which `marker --client kiro` writes.
KIRO_DIR_NAME = ".kiro"
KIRO_MARKER_RELATIVE = f"{KIRO_DIR_NAME}/{framework_update_check.MARKER_FILENAME}"
LOCAL_INSTRUCTIONS = "CLAUDE.local.md"
AGENTS_FILE = "AGENTS.md"
IMPORT_LINE = f"@{AGENTS_FILE}".encode(encoding=TEXT_ENCODING)
ENTRY_ANCHOR = "/"
INSTRUCTIONS_ENTRY = f"{ENTRY_ANCHOR}{LOCAL_INSTRUCTIONS}"

# --- The entries `exclude` refuses (design D3) ----------------------------------------------------------------------
LINE_BREAKS: Tuple[str, ...] = ("\n", "\r")
BACKSLASH = "\\"
COMMENT_START = "#"
NEGATION_START = "!"
#: Issue #231 AC-3, applied with `re.match`: a drive path, an ASCII letter, `:` and `/` at an entry's start, which is
#: what Git Bash makes of an argument that starts with `/` (msys2.org/docs/filesystem-paths/).
DRIVE_PATH_RE = re.compile(pattern=r"[A-Za-z]:/", flags=re.ASCII)

# --- The entries file of `exclude` (issue #231, AC-1.1 and AC-1.2) --------------------------------------------------
#: One leading UTF-8 byte-order mark, dropped as the wrappers' file options drop it
#: (clients/common/docs/wrapper-text.md).
BYTE_ORDER_MARK = codecs.BOM_UTF8
#: DL-003: a line that is not UTF-8 stays an entry, which `_entry_problem` refuses as not valid Unicode text.
ENTRIES_DECODE_ERRORS = "surrogateescape"
#: The positional entries where `--entries-file` is given: a default, so `ENTRY` may stand in a mutually exclusive
#: group, and the default itself, so argparse counts an `ENTRY` given no argument as absent.
NO_ENTRIES: Tuple[str, ...] = ()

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

# --- The clients' markers (issue #194, design D2) -------------------------------------------------------------------
CLIENT_CLAUDE = "claude"
CLIENT_KIRO = "kiro"
CLIENTS: Tuple[str, ...] = (CLIENT_CLAUDE, CLIENT_KIRO)
#: Each client to the marker `marker --client` writes, relative to the root: the `as_posix()` forms of
#: `framework_update_check.MARKER_PATHS`, the markers `read_mode` reads where there is no record.
MARKER_OF: Mapping[str, str] = {CLIENT_CLAUDE: MARKER_RELATIVE, CLIENT_KIRO: KIRO_MARKER_RELATIVE}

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
#: The memory files, relative to the checkout that holds them: the ledger, the lessons, the map and the archive.
LEDGER_RELATIVE = "docs/findings-ledger.md"
LESSONS_RELATIVE = "docs/lessons-learned.md"
MAP_RELATIVE = "docs/forLLMConsumption.md"
ARCHIVE_RELATIVE = "docs/archive"
#: Design D7 step 5's `MEMORY_PATHS`: the ledger, the lessons, the map, the archive and the two settings files.
MEMORY_PATHS: Tuple[str, ...] = (
    LEDGER_RELATIVE,
    LESSONS_RELATIVE,
    MAP_RELATIVE,
    ARCHIVE_RELATIVE,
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

# --- companion bind (issue #174, design D6) -------------------------------------------------------------------------
#: D6 step 3's sets in the main checkout: the work products (every file under the archive), the machine files (moved,
#: never committed) and the hook runtime (`.claude/hooks/`, then each hidden path under `scripts/`).
WORK_PRODUCT_ROOTS: Tuple[str, ...] = (
    MARKER_RELATIVE,
    framework_settings.PROJECT_RELATIVE,
    framework_settings.DELIVERY_RELATIVE,
    MAP_RELATIVE,
    LESSONS_RELATIVE,
    LEDGER_RELATIVE,
    ARCHIVE_RELATIVE,
)
CREDENTIALS_RELATIVE = "credentials"
MACHINE_SETTINGS_RELATIVE = (framework_settings.CONFIG_DIR / framework_settings.MACHINE_FILE_NAME).as_posix()
MACHINE_ROOTS: Tuple[str, ...] = (CREDENTIALS_RELATIVE, MACHINE_SETTINGS_RELATIVE)
HOOKS_RELATIVE = f"{CLAUDE_DIR_NAME}/hooks"
#: The dispatcher whose presence in the companion means it holds its runtime, which the bind then never judges.
DISPATCHER_RELATIVE = f"{HOOKS_RELATIVE}/hooks.py"
SCRIPTS_RELATIVE = "scripts"
WORKFLOW_SLUG = "_workflow"
PYCACHE_DIR_NAME = "__pycache__"
AGENT_STATE_RELATIVE = f"{CLAUDE_DIR_NAME}/agent-state"
#: D6 step 2: a path the companion's own ignore rules must ignore under any name the target may hold there.
IGNORE_PROBE_NAME = "any-name"
IGNORE_PROBES: Tuple[str, ...] = (
    f"{CREDENTIALS_RELATIVE}/{IGNORE_PROBE_NAME}",
    MACHINE_SETTINGS_RELATIVE,
    f"{AGENT_STATE_RELATIVE}/{IGNORE_PROBE_NAME}",
)
#: D6 step 4's seeds, each written where the companion has none: its `.gitignore`, and as its `.gitattributes` the
#: `merge=union` lines of Part 9 of `prompts/setup-claude.txt`.
GITIGNORE_FILENAME = ".gitignore"
GITATTRIBUTES_FILENAME = ".gitattributes"
#: The project's scratch directory, ignored at the companion's top (`file-organization.md`).
SCRATCH_DIR_NAME = "tmp"
SEEDED_IGNORES: Tuple[str, ...] = (
    f"/{CREDENTIALS_RELATIVE}/",
    f"/{MACHINE_SETTINGS_RELATIVE}",
    f"/{AGENT_STATE_RELATIVE}/",
    f"/{CLAUDE_DIR_NAME}/worktrees/",
    "/venv/",
    f"/{SCRATCH_DIR_NAME}/",
    "/reports/",
    f"{PYCACHE_DIR_NAME}/",
    "*.py[cod]",
)
UNION_MERGE = "merge=union"
SEEDED_ATTRIBUTES: Tuple[str, ...] = (
    f"{LEDGER_RELATIVE} {UNION_MERGE}",
    f"{LESSONS_RELATIVE} {UNION_MERGE}",
    f"{ARCHIVE_RELATIVE}/*.md {UNION_MERGE}",
)
#: D6 step 2, judged on `--path` as given: a part (but `..`) ending in one of these, which Windows drops on resolving.
GIVEN_PART_ENDINGS: Tuple[str, ...] = (" ", ".")
PARENT_PART = ".."
#: D6 step 5's commit message, `<target>` the target's `origin` as design D8 records it.
BIND_MESSAGE = "Hold the work products of {target}"
SHOW_TOPLEVEL: Tuple[str, ...] = ("rev-parse", "--show-toplevel")
ABSOLUTE_GIT_DIR: Tuple[str, ...] = ("rev-parse", "--absolute-git-dir")
WORKTREE_LIST: Tuple[str, ...] = ("worktree", "list", "--porcelain")
WORKTREE_LINE_PREFIX = "worktree "
LITERAL_PATHSPECS = "--literal-pathspecs"
TRACKED_FILES: Tuple[str, ...] = (LITERAL_PATHSPECS, "ls-files", "-z", "--")
#: `git check-ignore` reads its paths NUL-separated from standard input (`-z` needs `--stdin`) and prints each
#: ignored one, NUL-terminated.
CHECK_IGNORE: Tuple[str, ...] = ("check-ignore", "--stdin", "-z")
STATUS_LISTED: Tuple[str, ...] = (LITERAL_PATHSPECS, "status", "--porcelain", "-z", "--untracked-files=all", "--")
#: `git status --porcelain -z`: `XY <path>`, and after a rename or a copy the source path in the next field.
STATUS_CODE_WIDTH = 2
STATUS_PATH_START = 3
STATUS_SOURCE_CODES = "RC"
#: The most path characters one batched `git status` carries, far below Windows' command-line limit (32,767).
ARGUMENT_BUDGET = 8000

# --- The companion's name (issue #186 design C1 and § Data) ---------------------------------------------------------
#: § Data's origin grammar (git-scm.com/docs/git-clone "GIT URLS"): a scheme form's path ends at its query or
#: fragment and its host at its port; a text with no scheme that starts with a drive prefix is a local path, never the
#: scp form; the path loses one trailing `.git`, and names a repository by two or more parts, none empty, `.` or `..`.
PATH_END_CHARACTERS = "?#"
PORT_START = ":"
DRIVE_PREFIX_RE = re.compile(pattern=r"[A-Za-z]:", flags=re.ASCII)
GIT_SUFFIX = ".git"
CURRENT_PART = "."
NOT_PART_NAMES: Tuple[str, ...] = ("", CURRENT_PART, PARENT_PART)
MINIMUM_REMOTE_PARTS = 2
#: C1's problems of `CompanionOriginError`, and its message, `{checkout}` with forward slashes. No message holds the
#: `origin` URL, whose authority can hold user information (`_origin_url`'s rule).
ORIGIN_PROBLEM_NOT_THE_TOP = "it is not the top of a git checkout"
ORIGIN_PROBLEM_NO_ORIGIN = f"it has no {REMOTE_NAME}"
ORIGIN_PROBLEM_NO_REPOSITORY = f"its {REMOTE_NAME} names no repository"
ORIGIN_PROBLEMS: Tuple[str, ...] = (ORIGIN_PROBLEM_NOT_THE_TOP, ORIGIN_PROBLEM_NO_ORIGIN, ORIGIN_PROBLEM_NO_REPOSITORY)
COMPANION_UNNAMED = "the companion {checkout} cannot be named: {problem}"

# --- worktree-install (issue #178, design D3 and D4) ----------------------------------------------------------------
#: D3: the rules, carried after the hook runtime (`_runtime_roots`).
RULES_RELATIVE = f"{CLAUDE_DIR_NAME}/rules"
#: D4: the local settings file, which Claude Code keeps with a linked worktree on Windows and reads from the main
#: checkout elsewhere (`hooklib._local_settings_root`; code.claude.com/docs/en/settings, "Where Claude Code keeps the
#: local file in a git repository"). Read when the step plans, so a test may set it to run either branch on any OS.
LOCAL_SETTINGS_RELATIVE = f"{CLAUDE_DIR_NAME}/settings.local.json"
LOCAL_SETTINGS_PER_WORKTREE = os.name == framework_settings.WINDOWS_OS_NAME
#: D4: the `env` member whose temp variables name the worktree's own scoped temp directory, as
#: `gate_scoped_temp.run` writes them (`str(<top resolved> / "tmp" / "os-temp")`).
FIELD_ENV = "env"
TEMP_VARIABLES: Tuple[str, ...] = ("TMPDIR", "TEMP", "TMP")
SCOPED_TEMP_PARTS: Tuple[str, ...] = (SCRATCH_DIR_NAME, "os-temp")

# --- The command line -----------------------------------------------------------------------------------------------
CMD_GET = "get"
CMD_SET = "set"
CMD_EXCLUDE = "exclude"
CMD_MARKER = "marker"
CMD_INSTRUCTIONS = "instructions"
CMD_COMPANION = "companion"
CMD_SHOW = "show"
CMD_COMMIT = "commit"
CMD_BIND = "bind"
CMD_WORKTREE_INSTALL = "worktree-install"
#: The command the shared readers name in their messages by default (their keyword `command`).
BIND_COMMAND = f"{CMD_COMPANION} {CMD_BIND}"
#: Design § Error handling: the start of every line `worktree-install` writes on standard error.
STEP_PREFIX = f"{CMD_WORKTREE_INSTALL}: "
OPTION_MODE = "--mode"
OPTION_DISCLOSURE = "--disclosure"
OPTION_CLAIMS = "--claims"
OPTION_LINE = "--line"
#: Issue #194 design D2: the client whose marker `marker` writes, one of `CLIENTS`.
OPTION_CLIENT = "--client"
OPTION_FROM = "--from"
OPTION_MESSAGE_FILE = "--message-file"
OPTION_SPEC = "--spec"
OPTION_TARGET = "--target"
OPTION_PATH = "--path"
#: Issue #231 AC-1.1: `exclude`'s file of entries, the twin of its positional `ENTRY...`.
OPTION_ENTRIES_FILE = "--entries-file"
METAVAR_ENTRY = "ENTRY"
ARGUMENT_COMMAND = "command"
ARGUMENT_COMPANION_COMMAND = "companion_command"
ARGUMENT_ENTRIES = "entries"
DEST_SOURCE = "source"
DEST_MESSAGE_FILE = "message_file"
DEST_SPEC = "spec"
DEST_TARGET = "target"
DEST_PATH = "path"
DEST_ENTRIES_FILE = "entries_file"
LINE_RECORDED = "recorded {mode}"
LINE_RECORDED_DISCLOSURE = "recorded disclosure {answer}"
LINE_RECORDED_CLAIMS = "recorded claims {place}"
LINE_EXCLUDED = "excluded {entry}"
LINE_WROTE = "wrote {path}"
LINE_COMMITTED = "committed {commit}"
LINE_NOTHING_TO_COMMIT = "nothing to commit"
LINE_PUSHED = "pushed {branch}"
LINE_CONFLICTED = "conflicted: {path}"
LINE_MOVED = "moved {path}"
LINE_COPIED = "copied {path}"
LINE_BOUND = "bound {checkout}"
LINE_PLACED = "placed {path}"
LINE_INSTALLED = "installed {worktree}"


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


class ExcludeEntriesFileError(InstallModeError):
    """A `--entries-file` FILE `exclude` cannot read, or that holds no line (issue #231 AC-1.2)."""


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


class CompanionOriginError(CompanionError):
    """Issue #186 design C1: the companion checkout cannot be named from its `origin` (`companion_location`).
    ``problem`` is one of `ORIGIN_PROBLEMS`, which a wrapper's refusal names; neither it nor the message holds the
    `origin` URL."""

    def __init__(self, message: str, details: Optional[Sequence[str]] = None, *, problem: str) -> None:
        super().__init__(message=message, details=details)
        self.problem = problem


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


class CompanionBindError(CompanionError):
    """A `companion bind` refused or failed (design D6 and § Error handling): the base of the bind's errors."""


class CompanionBindRefusalError(CompanionBindError):
    """D6 steps 1 to 3 refused before anything was copied, committed or recorded; ``details`` lists every reason, a
    conflict naming its paths and never their contents."""


class CompanionCopyError(CompanionBindError):
    """D6 step 4: a copy that reads back other bytes, or a machine file the seeded `.gitignore` does not ignore."""


class CompanionRecordWriteError(CompanionBindError):
    """D6 step 7: `framework_settings.write_root_record` refused, so nothing was deleted from the target."""


class CompanionDeleteError(CompanionBindError):
    """D6 step 7: a moved file was left in the target; the record is written, and a second bind deletes it."""


class WorktreeInstallError(InstallModeError):
    """A `worktree-install` refused or failed (issue #178, design § Error handling): the base of the step's errors."""


class WorktreeRefusalError(WorktreeInstallError):
    """Refusals R1 to R9, judged before any write; ``details`` lists every reason, each a `worktree-install:` line
    naming its path."""


class WorktreePlaceError(WorktreeInstallError):
    """Design D5: a write or read-back failed; ``details`` names that path and its error, then what `_undo` could not
    delete, or that nothing placed remains in the worktree."""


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


def _record_object(*, path: Path) -> Optional[Dict[str, Any]]:
    """The object the record at `path` holds, its `mode` one of `MODES`; None when there is no record. A record that
    cannot be read, is not UTF-8 JSON, is not an object or holds no such `mode` raises `ModeRecordError` naming it
    (issue #172 design C2: where `_recorded_mode` raised before it read through this function)."""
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
    return document


def _recorded_mode(*, path: Path) -> Optional[str]:
    """The `mode` the record at `path` holds, every other member ignored; None when there is no record. A malformed
    record raises."""
    document = _record_object(path=path)
    if document is None:
        return None
    mode: str = document[FIELD_MODE]
    return mode


def read_mode(*, clone: Clone) -> str:
    """The install state: the record's mode; with no record, `committed` where `.claude/FRAMEWORK_COMMIT` or
    `.kiro/FRAMEWORK_COMMIT` (`framework_update_check.MARKER_PATHS`) exists under the root, else `not-installed`. The
    record is read first, so a malformed one raises `ModeRecordError` before any marker is looked at (issue #194
    design D1)."""
    recorded = _recorded_mode(path=clone.record_path)
    if recorded is not None:
        return recorded
    if any((clone.root / marker).exists() for marker in framework_update_check.MARKER_PATHS):
        return MODE_COMMITTED
    return STATE_NOT_INSTALLED


def _refuse_disclosure(*, mode: str, disclosure: str) -> None:
    """Issue #172 design C2, AC-6.2: a disclosure answer is one of `DISCLOSURES`, recorded with `no-commit` only."""
    if disclosure not in DISCLOSURES:
        raise ModeRecordError(
            message=f"{OPTION_DISCLOSURE} {disclosure!r} is not a disclosure answer: the answers are "
            f"{', '.join(DISCLOSURES)}; nothing was written"
        )
    if mode != MODE_NO_COMMIT:
        raise ModeRecordError(
            message=f"{OPTION_DISCLOSURE} {disclosure}: a disclosure answer is recorded with the mode {MODE_NO_COMMIT} "
            f"only, not {mode}; nothing was written"
        )


def _is_claims_place(*, value: object) -> bool:
    """Issue #191 design C1, AC-1.2: whether `value` is a string `CLAIMS_PLACE_RE` matches whole."""
    return isinstance(value, str) and CLAIMS_PLACE_RE.fullmatch(string=value) is not None


def _json_kind(*, value: object) -> str:
    """The JSON kind of a parsed value that is no string (`JSON_KINDS`, `null` for None), which a refusal names in
    place of the value."""
    if value is None:
        return JSON_NULL
    return next((kind for kinds, kind in JSON_KINDS if isinstance(value, kinds)), type(value).__name__)


def _shown(*, value: object) -> str:
    """`value` as a refusal names it: a string's repr, else its JSON kind."""
    return repr(value) if isinstance(value, str) else _json_kind(value=value)


def _refuse_claims(*, mode: str, claims: object) -> None:
    """Issue #191 design C1, AC-1.2: a claims place is a string `_is_claims_place` accepts, recorded with `no-commit`
    only; each refusal names `--claims`."""
    if not _is_claims_place(value=claims):
        raise ModeRecordError(
            message=f"{OPTION_CLAIMS} {_shown(value=claims)} is not a claims place: a claims place is "
            f"{CLAIMS_PLACE_WORDS}; nothing was written"
        )
    if mode != MODE_NO_COMMIT:
        raise ModeRecordError(
            message=f"{OPTION_CLAIMS} {claims}: a claims place is recorded with the mode {MODE_NO_COMMIT} only, not "
            f"{mode}; nothing was written"
        )


def record_mode(*, clone: Clone, mode: str, disclosure: Optional[str] = None, claims: Optional[str] = None) -> Path:
    """Write the record holding `mode`, then `disclosure` where one is given (issue #172 design C2), then `claims`
    where one is given (issue #191 design C1), replacing one that exists, and return its path. A record written
    without `disclosure` or `claims` holds no such member: the replaced record's is not carried over. A mode that is
    no mode, a disclosure that is no answer or is given with `committed`, and a claims place that is no claims place
    or is given with `committed`, are refused before any write."""
    if mode not in MODES:
        raise ModeRecordError(message=f"{mode!r} is not a mode: the modes are {', '.join(MODES)}")
    document: Dict[str, str] = {FIELD_MODE: mode}
    if disclosure is not None:
        _refuse_disclosure(mode=mode, disclosure=disclosure)
        document[FIELD_DISCLOSURE] = disclosure
    if claims is not None:
        _refuse_claims(mode=mode, claims=claims)
        document[FIELD_CLAIMS] = claims
    text = json.dumps(obj=document, indent=JSON_INDENT) + LINE_END
    path = clone.record_path
    _write(path=path, data=text.encode(encoding=TEXT_ENCODING), name=str(path))
    return path


def read_disclosure(*, clone: Clone) -> str:
    """Issue #172 design C2, AC-6.3: the record's `disclosure` answer, one of `DISCLOSURES`; `unasked` where there is
    no record or it holds no `disclosure` member. A member of another value (null included) raises `ModeRecordError`
    naming the record and the member, as does a record `_record_object` refuses."""
    path = clone.record_path
    document = _record_object(path=path)
    if document is None or FIELD_DISCLOSURE not in document:
        return STATE_UNASKED
    disclosure = document[FIELD_DISCLOSURE]
    if not isinstance(disclosure, str) or disclosure not in DISCLOSURES:
        raise ModeRecordError(
            message=f"{path}: {FIELD_DISCLOSURE} must be one of {', '.join(DISCLOSURES)}, not {disclosure!r}"
        )
    return disclosure


def read_claims(*, clone: Clone) -> Optional[str]:
    """Issue #191 design C1, AC-1.3: the record's `claims` member, the team's claims place; None where there is no
    record or it holds no `claims` member. Either mode returns the member: the mode is read by `read_mode`. A member
    that is no claims place (`_is_claims_place`: null, a number and a list included) raises `ModeRecordError` naming
    the record and the member, as does a record `_record_object` refuses."""
    path = clone.record_path
    document = _record_object(path=path)
    if document is None or FIELD_CLAIMS not in document:
        return None
    claims = document[FIELD_CLAIMS]
    if not _is_claims_place(value=claims):
        raise ModeRecordError(
            message=f"{path}: {FIELD_CLAIMS} must be a claims place, {CLAIMS_PLACE_WORDS}, not {_shown(value=claims)}"
        )
    place: str = claims
    return place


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
    if DRIVE_PATH_RE.match(string=entry) is not None:
        return (
            f"{entry!r}: a drive path is what Git Bash makes of an argument that starts with {ENTRY_ANCHOR!r}, so the "
            f"entries go in {OPTION_ENTRIES_FILE} FILE, one per line, never as arguments"
        )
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


def read_entries_file(*, path: Path) -> List[str]:
    """Issue #231 AC-1.1 and AC-1.2: the entries of `exclude --entries-file`, FILE at `path` as given (relative to the
    working directory, or absolute): its whole lines in order, as `whole_lines` reads the exclude file, one leading
    UTF-8 byte-order mark dropped first, each decoded as UTF-8 with `surrogateescape`, so a line that is not UTF-8 is an
    entry `_entry_problem` refuses. A FILE that cannot be read or holds no line raises `ExcludeEntriesFileError`
    naming it."""
    named = f"exclude: {OPTION_ENTRIES_FILE} {path}"
    try:
        data = path.read_bytes()
    except OSError as error:
        raise ExcludeEntriesFileError(
            message=f"{named}: cannot be read: {_reason(error=error)}; no entry was written"
        ) from None
    if data.startswith(BYTE_ORDER_MARK):
        data = data[len(BYTE_ORDER_MARK) :]
    lines = whole_lines(data=data)
    if not lines:
        raise ExcludeEntriesFileError(message=f"{named}: holds no line, so it gives no entry; no entry was written")
    return [line.decode(encoding=TEXT_ENCODING, errors=ENTRIES_DECODE_ERRORS) for line in lines]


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


def write_marker(*, clone: Clone, line: str, relative: str = MARKER_RELATIVE) -> Path:
    """Exclude `/<relative>`, then write `line` and a line feed to the marker `relative` (a value of `MARKER_OF`:
    `.claude/FRAMEWORK_COMMIT` by default, `.kiro/FRAMEWORK_COMMIT` for Kiro, issue #194 design D2); return its path. A
    malformed line or a tracked marker is refused before any write."""
    _refuse_marker_line(line=line)
    _refuse_tracked(clone=clone, relative=relative)
    add_excludes(clone=clone, entries=(f"{ENTRY_ANCHOR}{relative}",))
    path = clone.root / relative
    _write(path=path, data=(line + LINE_END).encode(encoding=TEXT_ENCODING), name=relative)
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


# --- companion bind: the target and the companion (issue #174, design D6 steps 1 and 2) -----------------------------


def _holds(*, path: Path) -> bool:
    """Whether anything is at `path`, a dangling link included (`Path.is_symlink`)."""
    return path.is_symlink() or path.exists()


def _named_directory(*, directory: Path, args: Sequence[str]) -> Optional[Path]:
    """The directory one `git rev-parse` prints in `directory`, resolved; None where git names none."""
    asked = run_git(directory=directory, args=args)
    named = asked.first_line()
    return _resolved(path=Path(named)) if asked.succeeded and named else None


def _refuse_mode(*, clone: Clone) -> None:
    """D6 step 1 (UB-1): the target's install state is no-commit."""
    mode = read_mode(clone=clone)
    if mode != MODE_NO_COMMIT:
        raise CompanionBindRefusalError(
            message=f"companion bind: the install state of {clone.root} is {mode}, not {MODE_NO_COMMIT}: only a "
            f"{MODE_NO_COMMIT} install moves its work products into a companion"
        )


def _main_top_problem(*, clone: Clone, command: str = BIND_COMMAND) -> Optional[str]:
    """Why the working directory is not the top of the clone's main checkout, whose git directory is the clone's
    common directory (a linked worktree's is not), `command` naming the verb; None where it is."""
    top = _named_directory(directory=clone.root, args=SHOW_TOPLEVEL)
    git_directory = _named_directory(directory=clone.root, args=ABSOLUTE_GIT_DIR)
    if top == _resolved(path=clone.root) and git_directory == clone.common:
        return None
    return (
        f"{command}: {clone.root} is not the top of the main checkout of its clone (git names the top {top} and the "
        f"git directory {git_directory}; the common directory is {clone.common}): run it from the main checkout"
    )


def _refuse_not_main_top(*, clone: Clone) -> None:
    """D6 step 1: the working directory is the top of the clone's main checkout (`_main_top_problem`)."""
    problem = _main_top_problem(clone=clone)
    if problem is not None:
        raise CompanionBindRefusalError(message=problem)


def _origin_url(*, checkout: Path, whose: str) -> str:
    """D6 steps 1 and 2: `git remote get-url origin` in `checkout`, `whose` naming it; a clone without `origin` is
    refused. The URL is never printed or logged."""
    asked = run_git(directory=checkout, args=GET_ORIGIN_URL)
    url = asked.first_line()
    if not asked.succeeded or not url:
        raise CompanionBindRefusalError(
            message=f"companion bind: {whose} {checkout} has no {REMOTE_NAME}: {asked.failure()}"
        )
    return url


def _working_trees(*, clone: Clone, command: str = BIND_COMMAND) -> Tuple[Path, ...]:
    """Every working tree of the clone (`git worktree list --porcelain`), resolved, the main checkout first; a failed
    listing raises, `command` naming the verb."""
    listed = run_git(directory=clone.root, args=WORKTREE_LIST)
    if not listed.succeeded:
        raise CompanionGitError(message=f"{command}: {listed.failure()}")
    lines = listed.out.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).splitlines()
    named = (line[len(WORKTREE_LINE_PREFIX) :] for line in lines if line.startswith(WORKTREE_LINE_PREFIX))
    return tuple(_resolved(path=Path(tree)) for tree in named)


def _recorded_companion(*, working: Path) -> Optional[Path]:
    """D6 step 1: the companion a root record of the clone already names (a re-run's), resolved; None with no record.
    A record naming no usable root raises `CompanionRecordError`."""
    roots = _roots(start=working)
    return None if roots.record is None else _resolved(path=roots.framework)


def _given_problem(*, given: str) -> Optional[str]:
    """D6 step 2 on `--path` as given, before it is resolved: why a path that is not absolute, or that holds a part
    (but `..`) ending in a space or a period, is refused; None for another. Windows drops such an ending when it
    resolves a path, so the resolved path would name another directory than the one given."""
    path = Path(given)
    if not path.is_absolute():
        return f"companion bind: {OPTION_PATH} {given!r} is not an absolute path"
    ending = [part for part in path.parts[1:] if part != PARENT_PART and part.endswith(GIVEN_PART_ENDINGS)]
    if not ending:
        return None
    parts = ", ".join(repr(part) for part in ending)
    return (
        f"companion bind: {OPTION_PATH} {given!r} has a part ending in a space or a period ({parts}), which Windows "
        "drops when it resolves the path and the root record never holds"
    )


def _refuse_root(*, companion: Path) -> None:
    """D6 step 2: `framework_settings.refuse_root` of the resolved `--path`, its error raised as a refusal."""
    try:
        framework_settings.refuse_root(root=companion)
    except framework_settings.FrameworkRootError as error:
        raise CompanionBindRefusalError(message=f"companion bind: {error.message}") from None


def _refuse_no_branch(*, companion: Path) -> None:
    """D6 step 2: the companion is on a branch, the one its pushes go to (an unborn branch is a branch)."""
    if _branch_ref(checkout=companion) is None:
        raise CompanionBindRefusalError(
            message=f"companion bind: the companion {companion} is on no branch (git symbolic-ref -q HEAD names none)"
        )


def _containment_problems(*, companion: Path, checkouts: Sequence[Path]) -> List[str]:
    """D6 step 2: a reason for each working tree of the target clone that the companion lies in or holds."""
    problems: List[str] = []
    for tree in checkouts:
        if tree == companion or tree in companion.parents:
            problems.append(f"companion bind: {companion} lies inside the working tree {tree} of the target clone")
        elif companion in tree.parents:
            problems.append(f"companion bind: {companion} holds the working tree {tree} of the target clone")
    return problems


def _unignored(*, checkout: Path, paths: Sequence[str], command: str) -> List[str]:
    """Each of `paths`, relative to `checkout` and in the order given, that `git -C <checkout> check-ignore --stdin -z`
    does not report ignored (a path the checkout tracks is never reported); a run that fails raises
    `InstallModeError` naming it, `command` naming the verb."""
    asked = "".join(relative + NUL for relative in paths).encode(encoding=TEXT_ENCODING)
    checked = run_git(directory=checkout, args=CHECK_IGNORE, message=asked)
    if checked.code not in (GIT_SUCCESS, GIT_ANSWER_NO):
        judged = ", ".join(paths)
        raise InstallModeError(
            message=f"{command}: the ignore rules of {checkout} cannot be judged for {judged}: {checked.failure()}"
        )
    ignored = set(checked.out.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split(sep=NUL))
    return [relative for relative in paths if relative not in ignored]


def ignore_problems(*, companion: Path, machine: Sequence[str]) -> List[str]:
    """D6 step 2's ignore judgement: a reason for each of `IGNORE_PROBES` and of `machine`, the paths of the machine
    files the bind moves, that `git -C <companion> check-ignore` does not report ignored (a path the companion tracks
    is never reported, so it is refused too); a check-ignore that fails is the one reason."""
    paths = list(dict.fromkeys((*IGNORE_PROBES, *machine)))
    problems: List[str] = []
    unignored = _collected(
        problems=problems, read=lambda: _unignored(checkout=companion, paths=paths, command=BIND_COMMAND)
    )
    if unignored is None:
        return problems
    return [
        f"companion bind: the ignore rules of {companion} do not ignore {relative} (git check-ignore), so a machine "
        "file moved there could be committed"
        for relative in unignored
    ]


def _companion_problems(
    *, companion: Path, clone: Optional[Clone], checkouts: Sequence[Path], machine: Sequence[str]
) -> List[str]:
    """D6 step 2 on the resolved `--path`, every reason listed: `refuse_root`; the top of a git checkout, of another
    clone than the target's, outside every working tree of the target clone and holding none, with an `origin`, on a
    branch; where it holds a `.gitignore`, the ignore judgement over the probes and `machine`."""
    problems: List[str] = []
    _collected(problems=problems, read=lambda: _refuse_root(companion=companion))
    top = _named_directory(directory=companion, args=SHOW_TOPLEVEL) if companion.is_dir() else None
    if top != companion:
        named = "" if top is None else f" (git names the top {top})"
        problems.append(f"companion bind: {OPTION_PATH} {companion} is not the top of a git checkout{named}")
        return problems
    common = _collected(problems=problems, read=lambda: Clone.at(root=companion).common)
    if clone is not None and common == clone.common:
        problems.append(
            f"companion bind: {companion} is a checkout of the target clone itself (git common directory {common})"
        )
    problems.extend(_containment_problems(companion=companion, checkouts=checkouts))
    _collected(problems=problems, read=lambda: _origin_url(checkout=companion, whose="the companion"))
    _collected(problems=problems, read=lambda: _refuse_no_branch(companion=companion))
    if _holds(path=companion / GITIGNORE_FILENAME):
        problems.extend(ignore_problems(companion=companion, machine=machine))
    return problems


# --- The companion's name (issue #186 design C1 and § Data) ---------------------------------------------------------


def bound_companion(*, clone: Clone) -> Optional[Path]:
    """Design C1, the Glossary's companion mode: the companion checkout, resolved, that the clone's root record names
    (`_recorded_companion`), where the install state (`read_mode`) is no-commit; None in every other state and with no
    root record. A mode record it cannot read raises `ModeRecordError`; a root record naming no usable root raises
    `CompanionRecordError`. Its twin is `hooklib.companion_mode`, which answers True exactly where this is a path."""
    if read_mode(clone=clone) != MODE_NO_COMMIT:
        return None
    return _recorded_companion(working=clone.root)


@dataclass(frozen=True)
class RemoteLocation:
    """§ Data: the repository an `origin` URL names, its host case folded and the parts of its path (GitHub's owner
    and repository, GitLab's project path)."""

    host: str
    parts: Tuple[str, ...]

    @property
    def path(self) -> str:
        """The parts joined with `/`."""
        return PATH_SEPARATOR.join(self.parts)


def _first_index(*, text: str, characters: str) -> int:
    """The index of the first of `characters` in `text`; its length where it holds none."""
    found = [index for index in (text.find(character) for character in characters) if index >= 0]
    return min(found) if found else len(text)


def _after_user(*, text: str) -> str:
    """`text` after its last `@`, so without its user information; all of it where it holds none."""
    return text[text.rfind(USER_END) + len(USER_END) :]


def _scheme_form(*, url: str) -> Optional[Tuple[str, str]]:
    """§ Data's scheme form: the host and the path of `url`; None where it starts with no scheme (`URL_SCHEME_RE`).
    The authority runs to the first `/`, `?` or `#` after `://`; the host is the text after its last `@`, up to that
    text's first `:`; the path is what follows the authority, up to its first `?` or `#`."""
    scheme = URL_SCHEME_RE.match(string=url)
    if scheme is None:
        return None
    rest = url[scheme.end() :]
    end = _first_index(text=rest, characters=framework_update_check.AUTHORITY_END_CHARACTERS)
    host = _after_user(text=rest[:end]).partition(PORT_START)[0]
    after = rest[end:]
    return host, after[: _first_index(text=after, characters=PATH_END_CHARACTERS)]


def _scp_form(*, url: str) -> Optional[Tuple[str, str]]:
    """§ Data's scp form of a text with no scheme: the host, the text before the first `:` after its last `@`, and the
    path, what follows that `:`; None where the text starts with a drive prefix (`<letter>:`), holds no `:`, or holds
    a `/` before its first `:` (git: "only recognized if there are no slashes before the first colon")."""
    if DRIVE_PREFIX_RE.match(string=url) is not None:
        return None
    before, colon, path = url.partition(SCP_PATH_START)
    if not colon or PATH_SEPARATOR in before:
        return None
    return _after_user(text=before), path


def _path_parts(*, path: str) -> Tuple[str, ...]:
    """§ Data: `path` without one leading `/`, then one trailing `/`, then one trailing `.git`, split on `/`."""
    trimmed = path.removeprefix(PATH_SEPARATOR).removesuffix(PATH_SEPARATOR).removesuffix(GIT_SUFFIX)
    return tuple(trimmed.split(sep=PATH_SEPARATOR))


def remote_location(*, url: str) -> Optional[RemoteLocation]:
    """§ Data: the host, case folded, and the path parts `url` names in the scheme form or, with no scheme, the scp
    form; None for every other text, a local path (a drive-letter one included) among them, and where the host is
    empty, a part is empty, `.` or `..`, or there are fewer than two parts. It starts no process."""
    read = _scheme_form(url=url)
    if read is None:
        read = _scp_form(url=url)
    if read is None:
        return None
    host, path = read
    parts = _path_parts(path=path)
    if not host or len(parts) < MINIMUM_REMOTE_PARTS or any(part in NOT_PART_NAMES for part in parts):
        return None
    return RemoteLocation(host=host.casefold(), parts=parts)


def _origin_error(*, checkout: Path, problem: str) -> CompanionOriginError:
    """C1's refusal of `checkout` for `problem`, the checkout named with forward slashes."""
    message = COMPANION_UNNAMED.format(checkout=checkout.as_posix(), problem=problem)
    return CompanionOriginError(message=message, problem=problem)


def companion_location(*, checkout: Path) -> RemoteLocation:
    """Design C1 (AC-3.2): the repository the companion checkout's `origin` names. `git rev-parse --show-toplevel` in
    `checkout` must name it, as `_companion_problems` asks it, else the problem `ORIGIN_PROBLEM_NOT_THE_TOP`; then
    `git remote get-url origin`, as `_origin_url` reads it, a run that fails or prints nothing the problem
    `ORIGIN_PROBLEM_NO_ORIGIN`; then `remote_location` of its first line, a URL the grammar refuses the problem
    `ORIGIN_PROBLEM_NO_REPOSITORY`. Each raises `CompanionOriginError`; the URL is never printed, logged or held by
    an error."""
    if _named_directory(directory=checkout, args=SHOW_TOPLEVEL) != _resolved(path=checkout):
        raise _origin_error(checkout=checkout, problem=ORIGIN_PROBLEM_NOT_THE_TOP)
    asked = run_git(directory=checkout, args=GET_ORIGIN_URL)
    url = asked.first_line()
    if not asked.succeeded or not url:
        raise _origin_error(checkout=checkout, problem=ORIGIN_PROBLEM_NO_ORIGIN)
    location = remote_location(url=url)
    if location is None:
        raise _origin_error(checkout=checkout, problem=ORIGIN_PROBLEM_NO_REPOSITORY)
    return location


# --- companion bind: what the target holds (issue #174, design D6 step 3) -------------------------------------------


class CheckoutWalk:
    """D6 step 3's walk of one checkout: every file found under the paths it is given, relative to the checkout, in
    the order found, and each found path that resolves out of the checkout's resolved top, which is a conflict, named
    and never read. A `__pycache__` is never entered, a path is found once, and a directory a link reaches again is
    walked once. `command` names the verb in its messages."""

    def __init__(self, *, checkout: Path, command: str = BIND_COMMAND) -> None:
        self.checkout = checkout
        self.command = command
        self.base = _resolved(path=checkout)
        self.files: List[str] = []
        self.escaped: List[str] = []
        self._found: Set[str] = set()
        self._walked: Set[Path] = set()

    def add(self, *, relative: str) -> None:
        """`relative`, a `/`-separated path under the checkout: a file is found, a directory walked, and anything
        else (nothing there, a dangling link) is not found."""
        path = self.checkout / relative
        if relative in self._found or PYCACHE_DIR_NAME in PurePosixPath(relative).parts:
            return
        if not (path.is_file() or path.is_dir()):
            return
        self._found.add(relative)
        resolved = _resolved(path=path)
        if self.base not in resolved.parents:
            self.escaped.append(relative)
        elif path.is_file():
            self.files.append(relative)
        elif resolved not in self._walked:
            self._walked.add(resolved)
            for name in self._names(path=path, relative=relative):
                self.add(relative=f"{relative}/{name}")

    def _names(self, *, path: Path, relative: str) -> List[str]:
        try:
            return sorted(entry.name for entry in path.iterdir())
        except OSError as error:
            raise CompanionBindRefusalError(
                message=f"{self.command}: {relative} of {self.checkout} cannot be listed: {_reason(error=error)}"
            ) from None


@dataclass(frozen=True)
class FoundSet:
    """One set of D6 step 3 in one checkout: its hidden files (none `git ls-files` lists), relative to the checkout,
    and its hidden paths that resolve out of the checkout."""

    checkout: Path
    files: Tuple[str, ...]
    escaped: Tuple[str, ...]


def _tracked(*, checkout: Path, roots: Sequence[str], command: str = BIND_COMMAND) -> FrozenSet[str]:
    """Every path `git ls-files` lists under `roots` in `checkout`, the roots read as literal pathspecs; a failed
    listing raises, `command` naming the verb."""
    listed = run_git(directory=checkout, args=(*TRACKED_FILES, *roots))
    if not listed.succeeded:
        raise CompanionGitError(message=f"{command}: {listed.failure()}")
    names = listed.out.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split(sep=NUL)
    return frozenset(name for name in names if name)


def found_set(*, checkout: Path, roots: Sequence[str], command: str = BIND_COMMAND) -> FoundSet:
    """The `FoundSet` of `roots` in `checkout`: each root walked (`CheckoutWalk`), then every path the checkout
    tracks dropped; `command` names the verb in the readers' messages."""
    walk = CheckoutWalk(checkout=checkout, command=command)
    for relative in roots:
        walk.add(relative=relative)
    if not walk.files and not walk.escaped:
        return FoundSet(checkout=checkout, files=(), escaped=())
    tracked = _tracked(checkout=checkout, roots=roots, command=command)
    return FoundSet(
        checkout=checkout,
        files=tuple(relative for relative in walk.files if relative not in tracked),
        escaped=tuple(relative for relative in walk.escaped if relative not in tracked),
    )


@dataclass(frozen=True)
class FoundSpec:
    """One spec directory D6 step 3 finds: `.claude/specs/<name>`, relative to its checkout, and its hidden files."""

    directory: str
    found: FoundSet


@dataclass(frozen=True)
class Survey:
    """Everything D6 step 3 finds in the target before it is judged against the companion: the main checkout's work
    products, machine files and runtime, and the spec directories of every checkout of the clone."""

    products: FoundSet
    machine: FoundSet
    runtime: FoundSet
    specs: Tuple[FoundSpec, ...]


def _spec_directories(*, checkout: Path) -> List[str]:
    """Every directory `.claude/specs/<name>` of `checkout` but `_workflow`, sorted."""
    specs = checkout / SPECS_RELATIVE
    if not specs.is_dir():
        return []
    try:
        names = sorted(entry.name for entry in specs.iterdir() if entry.is_dir())
    except OSError as error:
        raise CompanionBindRefusalError(
            message=f"companion bind: {SPECS_RELATIVE} of {checkout} cannot be listed: {_reason(error=error)}"
        ) from None
    return [f"{SPECS_RELATIVE}/{name}" for name in names if name != WORKFLOW_SLUG]


def _runtime_roots(*, clone: Clone) -> Tuple[str, ...]:
    """D6 step 3's runtime: `.claude/hooks`, then each `hidden_paths` entry that is `scripts` or lies under it."""
    prefix = f"{SCRIPTS_RELATIVE}{PATH_SEPARATOR}"
    hidden = hidden_paths(clone=clone)
    return (HOOKS_RELATIVE, *(entry for entry in hidden if entry == SCRIPTS_RELATIVE or entry.startswith(prefix)))


def survey(*, clone: Clone, checkouts: Sequence[Path]) -> Survey:
    """D6 step 3's sets as the target holds them: the main checkout's (`clone.root`) work products, machine files and
    runtime, and every hidden spec directory of the main checkout and of each linked worktree of `checkouts`."""
    main = clone.root
    base = _resolved(path=main)
    specs: List[FoundSpec] = []
    for checkout in (main, *(tree for tree in checkouts if tree != base and tree.is_dir())):
        for directory in _spec_directories(checkout=checkout):
            found = found_set(checkout=checkout, roots=(directory,))
            if found.files or found.escaped:
                specs.append(FoundSpec(directory=directory, found=found))
    return Survey(
        products=found_set(checkout=main, roots=WORK_PRODUCT_ROOTS),
        machine=found_set(checkout=main, roots=MACHINE_ROOTS),
        runtime=found_set(checkout=main, roots=_runtime_roots(clone=clone)),
        specs=tuple(specs),
    )


# --- companion bind: the request (issue #174, design D6 steps 1 and 2) ----------------------------------------------


@dataclass(frozen=True)
class BindRequest:
    """A `companion bind` whose refusals of D6 steps 1 and 2 passed: the target's clone (its root the main checkout),
    its `origin` as design D8 records it, the companion resolved, and what step 3 found in the target."""

    clone: Clone
    url: str
    companion: Path
    found: Survey


def bind_request(*, working: Path, given: str) -> BindRequest:
    """D6 steps 1 and 2, judged before any write; every reason is listed in one `CompanionBindRefusalError`. The
    target's sets are surveyed (read only) once step 1 passed, so step 2 judges the ignore rules over its machine
    files; `--path` is judged as given before it is resolved, then resolved and judged again."""
    problems: List[str] = []
    clone = _collected(problems=problems, read=lambda: Clone.at(root=working))
    url: Optional[str] = None
    checkouts: Optional[Tuple[Path, ...]] = None
    recorded: Optional[Path] = None
    found: Optional[Survey] = None
    if clone is not None:
        _collected(problems=problems, read=lambda: _refuse_mode(clone=clone))
        _collected(problems=problems, read=lambda: _refuse_not_main_top(clone=clone))
        origin = _collected(problems=problems, read=lambda: _origin_url(checkout=clone.root, whose="the clone of"))
        url = None if origin is None else target_url(url=origin)
        checkouts = _collected(problems=problems, read=lambda: _working_trees(clone=clone))
        recorded = _collected(problems=problems, read=lambda: _recorded_companion(working=clone.root))
        if not problems and checkouts is not None:
            found = _collected(problems=problems, read=lambda: survey(clone=clone, checkouts=checkouts))
    companion: Optional[Path] = None
    given_problem = _given_problem(given=given)
    if given_problem is not None:
        problems.append(given_problem)
    else:
        companion = _resolved(path=Path(given))
        machine = () if found is None else found.machine.files
        trees = () if checkouts is None else checkouts
        problems.extend(_companion_problems(companion=companion, clone=clone, checkouts=trees, machine=machine))
        if recorded is not None and recorded != companion:
            problems.append(
                f"companion bind: the root record of the clone already names the companion {recorded}, not "
                f"{companion}: the clone is bound to another checkout"
            )
    if problems or clone is None or url is None or companion is None or found is None:
        raise CompanionBindRefusalError(message="; ".join(problems), details=problems)
    return BindRequest(clone=clone, url=url, companion=companion, found=found)


# --- companion bind: the plan (issue #174, design D6 step 3) --------------------------------------------------------


@dataclass(frozen=True)
class PlannedFile:
    """One file of D6 step 3's plan: its checkout, its path relative to that checkout and to the companion, and
    whether it is copied (the companion has no file there) or already held with its bytes."""

    checkout: Path
    relative: str
    copy: bool

    @property
    def source(self) -> Path:
        return self.checkout / self.relative


@dataclass(frozen=True)
class SpecMove:
    """A spec directory the bind moves: `.claude/specs/<name>`, its planned files, and the target record written for
    the checkout it was found in (design D8)."""

    directory: str
    files: Tuple[PlannedFile, ...]
    record: TargetRecord

    @property
    def record_path(self) -> str:
        return f"{self.directory}/{TARGET_RECORD_FILENAME}"


@dataclass(frozen=True)
class BindPlan:
    """D6 step 3's plan, judged against the companion: the work products, the machine files and the spec directories
    (all moved), the runtime judged (none where the companion holds a dispatcher), and every runtime path the main
    checkout holds, which step 5 commits wherever the companion's status lists it."""

    products: Tuple[PlannedFile, ...]
    machine: Tuple[PlannedFile, ...]
    specs: Tuple[SpecMove, ...]
    runtime: Tuple[PlannedFile, ...]
    runtime_paths: Tuple[str, ...]

    def moved(self) -> Tuple[PlannedFile, ...]:
        """Every file the bind moves: copied or held, then deleted from the target (step 7)."""
        return (*self.products, *self.machine, *(planned for spec in self.specs for planned in spec.files))

    def commit_candidates(self) -> List[str]:
        """D6 step 5's paths before the companion's status filters them, each once: every planned path but a machine
        file, each moved spec's `target.json`, the runtime, `.gitignore` and `.gitattributes`."""
        specs = (
            path for spec in self.specs for path in (*(planned.relative for planned in spec.files), spec.record_path)
        )
        paths = (
            *(planned.relative for planned in self.products),
            *specs,
            *self.runtime_paths,
            GITIGNORE_FILENAME,
            GITATTRIBUTES_FILENAME,
        )
        return list(dict.fromkeys(paths))


def _read_bytes(*, path: Path, command: str = BIND_COMMAND) -> bytes:
    """`path`'s bytes; a file that cannot be read raises `CompanionBindError` naming it, never its contents, `command`
    naming the verb."""
    try:
        return path.read_bytes()
    except OSError as error:
        raise CompanionBindError(message=f"{command}: {path} cannot be read: {_reason(error=error)}") from None


def _nearest_existing(*, path: Path) -> Path:
    """`path`, or its nearest parent where anything is (`_holds`)."""
    while not _holds(path=path) and path.parent != path:
        path = path.parent
    return path


def _planned(*, checkout: Path, relative: str, companion: Path, conflicts: List[str]) -> Optional[PlannedFile]:
    """D6 step 3 for one hidden file, judged against the companion: absent there, its destination's nearest existing
    parent a directory at or under the companion → copied; a file under the companion with its bytes → held; anything
    else (other bytes, a path resolving out of the companion, no file) → a conflict naming both paths, appended."""
    source = checkout / relative
    destination = companion / relative
    pair = f"{relative} ({source.as_posix()}, {destination.as_posix()})"
    if not _holds(path=destination):
        parent = _resolved(path=_nearest_existing(path=destination.parent))
        if parent.is_dir() and (parent == companion or companion in parent.parents):
            return PlannedFile(checkout=checkout, relative=relative, copy=True)
        conflicts.append(f"companion bind: conflict: {pair}: {parent} is no directory under {companion}")
        return None
    held = _resolved(path=destination)
    if companion not in held.parents or not held.is_file():
        conflicts.append(f"companion bind: conflict: {pair}: the companion's path is no file under {companion}")
        return None
    if _read_bytes(path=source) != _read_bytes(path=held):
        conflicts.append(f"companion bind: conflict: {pair}: the companion holds other bytes there")
        return None
    return PlannedFile(checkout=checkout, relative=relative, copy=False)


def _judged(*, found: FoundSet, companion: Path, conflicts: List[str]) -> Tuple[PlannedFile, ...]:
    """D6 step 3 for one `FoundSet`: each path resolving out of its checkout a conflict, never read; each file
    `_planned`."""
    for relative in found.escaped:
        conflicts.append(
            f"companion bind: conflict: {relative} of {found.checkout} resolves out of that checkout, so it is never "
            "read"
        )
    judged = (
        _planned(checkout=found.checkout, relative=relative, companion=companion, conflicts=conflicts)
        for relative in found.files
    )
    return tuple(planned for planned in judged if planned is not None)


def _spec_move(*, spec: FoundSpec, url: str, companion: Path, conflicts: List[str]) -> SpecMove:
    """D6 step 3 for one spec directory: its checkout must be on a branch (AC-4.2) with a commit (design D8), whose
    target record it gets; its files judged."""
    checkout = spec.found.checkout
    ref = _branch_ref(checkout=checkout)
    if ref is None:
        raise CompanionBindRefusalError(
            message=f"companion bind: the spec directory {spec.directory} of {checkout} lies in a checkout on no "
            "branch, so it has no target ref to record"
        )
    asked = run_git(directory=checkout, args=REV_PARSE_HEAD)
    commit = asked.first_line()
    if not asked.succeeded or not commit:
        raise CompanionBindRefusalError(
            message=f"companion bind: the branch of {checkout}, which holds the spec directory {spec.directory}, has "
            f"no commit: {asked.failure()}"
        )
    files = _judged(found=spec.found, companion=companion, conflicts=conflicts)
    return SpecMove(directory=spec.directory, files=files, record=TargetRecord(target=url, ref=ref, commit=commit))


def bind_plan(*, request: BindRequest) -> BindPlan:
    """D6 step 3: every set judged against the companion, the runtime only where the companion holds no dispatcher,
    and a spec directory found in two checkouts a conflict; one or more conflicts or refusals refuse the whole bind
    before any write, naming every path and never its contents."""
    companion = request.companion
    found = request.found
    conflicts: List[str] = []
    refusals: List[str] = []
    products = _judged(found=found.products, companion=companion, conflicts=conflicts)
    machine = _judged(found=found.machine, companion=companion, conflicts=conflicts)
    runtime: Tuple[PlannedFile, ...] = ()
    if not _holds(path=companion / DISPATCHER_RELATIVE):
        runtime = _judged(found=found.runtime, companion=companion, conflicts=conflicts)
    owners: Dict[str, Path] = {}
    specs: List[SpecMove] = []
    for spec in found.specs:
        owner = owners.setdefault(spec.directory, spec.found.checkout)
        if owner != spec.found.checkout:
            conflicts.append(
                f"companion bind: conflict: {spec.directory} is found in {owner} and in {spec.found.checkout}, and "
                "the companion holds one"
            )
            continue
        move = _collected(
            problems=refusals,
            read=lambda: _spec_move(spec=spec, url=request.url, companion=companion, conflicts=conflicts),
        )
        if move is not None:
            specs.append(move)
    problems = [*refusals, *conflicts]
    if problems:
        details = (*problems, "companion bind: nothing was copied, committed or recorded")
        raise CompanionBindRefusalError(message=problems[0], details=details)
    return BindPlan(
        products=products, machine=machine, specs=tuple(specs), runtime=runtime, runtime_paths=found.runtime.files
    )


# --- companion bind: the writes, the commit, the record and the deletes (issue #174, design D6 steps 4 to 7) --------


def _lines_data(*, lines: Sequence[str]) -> bytes:
    return "".join(line + LINE_END for line in lines).encode(encoding=TEXT_ENCODING)


def seed_companion(*, companion: Path) -> bool:
    """D6 step 4's seeds: `.gitignore` and `.gitattributes`, each written where the companion has none; whether
    `.gitignore` was."""
    ignore = companion / GITIGNORE_FILENAME
    attributes = companion / GITATTRIBUTES_FILENAME
    seeded = not _holds(path=ignore)
    if seeded:
        _write(path=ignore, data=_lines_data(lines=SEEDED_IGNORES), name=ignore.as_posix())
    if not _holds(path=attributes):
        _write(path=attributes, data=_lines_data(lines=SEEDED_ATTRIBUTES), name=attributes.as_posix())
    return seeded


def copy_planned(*, planned: PlannedFile, companion: Path) -> None:
    """D6 step 4: `planned`'s bytes written into the companion atomically, then read back and compared."""
    data = _read_bytes(path=planned.source)
    destination = companion / planned.relative
    _write(path=destination, data=data, name=destination.as_posix())
    if _read_bytes(path=destination) != data:
        raise CompanionCopyError(
            message=f"companion bind: the copy {destination.as_posix()} of {planned.source.as_posix()} reads back "
            "other bytes; nothing was committed, recorded or deleted"
        )


def write_into_companion(*, request: BindRequest, plan: BindPlan) -> None:
    """D6 step 4: the seeds; where `.gitignore` was seeded, step 2's ignore judgement again, before any copy; every
    file to take copied and read back, a `copied` line for each runtime file; then each moved spec's `target.json`."""
    companion = request.companion
    if seed_companion(companion=companion):
        problems = ignore_problems(companion=companion, machine=request.found.machine.files)
        if problems:
            kept = f"companion bind: {companion} keeps the seeded {GITIGNORE_FILENAME}; nothing was copied or recorded"
            raise CompanionCopyError(message=problems[0], details=(*problems, kept))
    for planned in plan.moved():
        if planned.copy:
            copy_planned(planned=planned, companion=companion)
    for planned in plan.runtime:
        if planned.copy:
            copy_planned(planned=planned, companion=companion)
            _emit(text=LINE_COPIED.format(path=planned.relative))
    for spec in plan.specs:
        write_target_record(companion=companion, spec=spec.directory, record=spec.record)


def _batches(*, paths: Sequence[str]) -> Iterator[List[str]]:
    """`paths` in order, cut into lists of at most `ARGUMENT_BUDGET` characters (a longer path is a list of its own)."""
    batch: List[str] = []
    size = 0
    for relative in paths:
        if batch and size + len(relative) + 1 > ARGUMENT_BUDGET:
            yield batch
            batch, size = [], 0
        batch.append(relative)
        size += len(relative) + 1
    if batch:
        yield batch


def _status_paths(*, data: bytes) -> Set[str]:
    """Every path `git status --porcelain -z` names: each entry's path after its `XY ` code, and after a rename or a
    copy the source path in the field that follows."""
    named: Set[str] = set()
    source_follows = False
    for field in data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split(sep=NUL):
        if source_follows:
            named.add(field)
            source_follows = False
        elif len(field) > STATUS_PATH_START:
            named.add(field[STATUS_PATH_START:])
            source_follows = any(code in STATUS_SOURCE_CODES for code in field[:STATUS_CODE_WIDTH])
    return named


def listed_paths(*, companion: Path, paths: Sequence[str]) -> List[str]:
    """D6 step 5's filter, as `changed_paths` keeps a path, with one `git status --porcelain -z --untracked-files=all`
    per batch of paths instead of one per path: each of `paths`, each a file's path, in the order given, that the
    companion's status lists."""
    listed: Set[str] = set()
    for batch in _batches(paths=paths):
        status = run_git(directory=companion, args=(*STATUS_LISTED, *batch))
        if not status.succeeded:
            raise CompanionGitError(message=status.failure())
        listed.update(_status_paths(data=status.out))
    return [relative for relative in paths if relative in listed]


def _kept(*, result: CompanionPush) -> str:
    return "nothing new was committed" if result.commit is None else f"the commit {result.commit} is kept"


def write_record(*, request: BindRequest, result: CompanionPush) -> None:
    """D6 step 7's record: `framework_settings.write_root_record(start=<main checkout>, root=<companion>)`, looked up on
    the module when it is called; a refusal raises `CompanionRecordWriteError` and nothing is deleted."""
    companion = request.companion
    try:
        framework_settings.write_root_record(start=request.clone.root, root=companion)
    except framework_settings.SettingsError as error:
        rerun = f"companion bind {OPTION_PATH} {companion}"
        stopped = (
            f"companion bind: the root record was not written, so nothing was deleted from the target and it stays a "
            f"stage-1 install; {_kept(result=result)} in {companion}; run {rerun} again"
        )
        details = (*error.details, *result.problems, stopped)
        raise CompanionRecordWriteError(message=error.message, details=details) from None


def _delete_problem(*, planned: PlannedFile, companion: Path) -> Optional[str]:
    """D6 step 7 for one moved file: deleted from its checkout where the companion holds its bytes; why it was left,
    or None."""
    source = planned.source
    try:
        if source.read_bytes() != (companion / planned.relative).read_bytes():
            return f"companion bind: {source.as_posix()} was left: the companion holds other bytes there now"
        source.unlink()
    except OSError as error:
        return f"companion bind: {source.as_posix()} was left: {_reason(error=error)}"
    return None


def _remove_emptied(*, deleted: Sequence[PlannedFile]) -> None:
    """D6 step 7: every directory of a deleted file's path below its checkout that is now empty, deepest first; a
    directory that cannot be removed stays, as one the deletes did not empty."""
    directories = {
        planned.checkout / parent
        for planned in deleted
        for parent in PurePosixPath(planned.relative).parents
        if parent.parts  # the last parent, ".", is the checkout's top, which is never removed
    }
    for directory in sorted(directories, key=lambda path: len(path.parts), reverse=True):
        with contextlib.suppress(OSError):
            if directory.is_dir() and not any(directory.iterdir()):
                directory.rmdir()


def delete_moved(*, plan: BindPlan, companion: Path) -> List[str]:
    """D6 step 7's deletes: every moved file deleted from its checkout (`_delete_problem`), a `moved` line for each
    work product and machine file deleted and for each spec directory whose files all were; then the directories those
    deletes emptied (`_remove_emptied`). The runtime is never deleted. Returns why each file left was left."""
    left: List[str] = []
    deleted: List[PlannedFile] = []
    for planned in plan.moved():
        problem = _delete_problem(planned=planned, companion=companion)
        if problem is None:
            deleted.append(planned)
        else:
            left.append(problem)
    gone = set(deleted)
    for planned in (*plan.products, *plan.machine):
        if planned in gone:
            _emit(text=LINE_MOVED.format(path=planned.relative))
    for spec in plan.specs:
        if all(planned in gone for planned in spec.files):
            _emit(text=LINE_MOVED.format(path=spec.directory))
    _remove_emptied(deleted=deleted)
    return left


# --- worktree-install: the request (issue #178, design D1 step 1, § Error handling R1 to R3) ------------------------


@dataclass(frozen=True)
class CarriedFile:
    """One file `worktree-install` places: its `/`-separated path, the same below both checkouts, and its bytes."""

    relative: str
    data: bytes


@dataclass(frozen=True)
class WorktreeRequest:
    """A `worktree-install` whose refusals R1 to R3 passed: the clone, its root the main checkout's top, and the linked
    worktree, resolved."""

    clone: Clone
    worktree: Path


@dataclass(frozen=True)
class WorktreePlan:
    """Design D5's plan, judged before any write: the request; the files, in `found_set` order with the local settings
    file last; and each directory on a destination's path below the worktree's top where nothing was, deepest
    first."""

    request: WorktreeRequest
    files: Tuple[CarriedFile, ...]
    created: Tuple[Path, ...]


def _passes(*, problems: List[str], judge: Callable[[], Optional[str]]) -> bool:
    """Whether `judge()` found no reason: its reason, or every reason of the `InstallModeError` it raised, is appended
    to `problems`."""
    count = len(problems)
    reason = _collected(problems=problems, read=judge)
    if reason is not None:
        problems.append(reason)
    return len(problems) == count


def _refusal(*, problems: Sequence[str]) -> WorktreeRefusalError:
    """One `WorktreeRefusalError` holding every reason, each a `worktree-install:` line (a reason a shared reader
    raised without that start gets it)."""
    lines = [problem if problem.startswith(STEP_PREFIX) else f"{STEP_PREFIX}{problem}" for problem in problems]
    return WorktreeRefusalError(message="; ".join(lines), details=lines)


def _worktree_clone(*, working: Path) -> Clone:
    """R1: the clone the working directory lies in; outside git, a refusal naming it."""
    try:
        return Clone.at(root=working)
    except InstallModeError as error:
        lines = [f"{STEP_PREFIX}{working} is not in git: {detail}" for detail in error.details]
        raise WorktreeRefusalError(message=lines[0], details=lines) from None


def _mode_problem(*, clone: Clone) -> Optional[str]:
    """R2: why the install state is not `no-commit`, the state named, or None; a record that cannot be read raises."""
    mode = read_mode(clone=clone)
    if mode == MODE_NO_COMMIT:
        return None
    return (
        f"{STEP_PREFIX}the install state of {clone.root} is {mode}, not {MODE_NO_COMMIT}: only the hidden files of a "
        f"{MODE_NO_COMMIT} install are carried into a worktree"
    )


def _linked_worktree(*, clone: Clone, given: str) -> Path:
    """R3: `given`, resolved against the working directory, names a linked worktree of the clone: one `git worktree
    list` names, and not its first (the main checkout)."""
    worktree = _resolved(path=clone.root / given)
    trees = _working_trees(clone=clone, command=CMD_WORKTREE_INSTALL)
    named = f"{STEP_PREFIX}{OPTION_PATH} {given} names {worktree}"
    if trees[:1] == (worktree,):
        raise WorktreeRefusalError(message=f"{named}, the main checkout of this clone, not a linked worktree of it")
    if worktree not in trees:
        raise WorktreeRefusalError(
            message=f"{named}, which git worktree list does not name: it is no linked worktree of this clone"
        )
    return worktree


def worktree_request(*, working: Path, given: str) -> WorktreeRequest:
    """Design D1 step 1, before any write: R1 the working directory the top of the main checkout of its clone, R2 the
    install state `no-commit`, R3 `given` a linked worktree of that clone; every reason is listed in one
    `WorktreeRefusalError`."""
    problems: List[str] = []
    clone = _collected(problems=problems, read=lambda: _worktree_clone(working=working))
    worktree: Optional[Path] = None
    if clone is not None:
        _passes(problems=problems, judge=lambda: _main_top_problem(clone=clone, command=CMD_WORKTREE_INSTALL))
        _passes(problems=problems, judge=lambda: _mode_problem(clone=clone))
        worktree = _collected(problems=problems, read=lambda: _linked_worktree(clone=clone, given=given))
    if problems or clone is None or worktree is None:
        raise _refusal(problems=problems)
    return WorktreeRequest(clone=clone, worktree=worktree)


# --- worktree-install: the plan (issue #178, design D1 step 2, D3 to D5, § Error handling R4 to R9) ----------------


def carried_roots(*, clone: Clone) -> Tuple[str, ...]:
    """Design D3: `_runtime_roots` (`.claude/hooks`, then each `hidden_paths` entry that is `scripts` or lies under
    it), then `.claude/rules`."""
    return (*_runtime_roots(clone=clone), RULES_RELATIVE)


def local_settings_bytes(*, data: bytes, worktree: Path, name: str) -> bytes:
    """Design D4: the worktree's local settings file from `data`, the main checkout's, read as UTF-8 JSON that must be
    one object (else R9, a refusal naming `name`): that object with its members in their order, where its `env` member
    is an object each of `TEMP_VARIABLES` it holds set to `str(<worktree> / "tmp" / "os-temp")`, no variable added and
    every other member kept; JSON with indent 2, its members unsorted, and a final line feed."""
    try:
        document = _record_document(data=data, name=f"{STEP_PREFIX}{name}")
    except ModeRecordError as error:
        raise WorktreeRefusalError(message=error.message, details=error.details) from None
    if not isinstance(document, dict):
        raise WorktreeRefusalError(message=f"{STEP_PREFIX}{name}: must hold one JSON object")
    rewritten = dict(document)
    environment = rewritten.get(FIELD_ENV)
    if isinstance(environment, dict):
        scoped = str(worktree.joinpath(*SCOPED_TEMP_PARTS))
        rewritten[FIELD_ENV] = {
            variable: scoped if variable in TEMP_VARIABLES else value for variable, value in environment.items()
        }
    return (json.dumps(obj=rewritten, indent=JSON_INDENT) + LINE_END).encode(encoding=TEXT_ENCODING)


def _is_hidden(*, relative: str, hidden: Sequence[str]) -> bool:
    """D3: whether `relative` lies at or under an entry of `hidden` (`hidden_paths`), the paths an anchored line of the
    clone's one exclude file ignores in every worktree."""
    return any(relative == entry or relative.startswith(f"{entry}{PATH_SEPARATOR}") for entry in hidden)


def _source_problem(*, main: Path, base: Path, relative: str, hidden: Sequence[str]) -> Optional[str]:
    """R5 and R6 on one carried source, before it is read: a `..` part, a resolved path that is not `<base>/<relative>`
    as the OS compares paths (`base` the main checkout resolved), or no hidden entry over it; None for a source to
    read."""
    if PARENT_PART in PurePosixPath(relative).parts:
        return f"{STEP_PREFIX}{relative}: its path holds a {PARENT_PART} part, so it is never read"
    resolved = _resolved(path=main / relative)
    if resolved != base / relative:
        return (
            f"{STEP_PREFIX}{relative}: it resolves to {resolved}, not its own path under the main checkout {base} (a "
            "link on its path points elsewhere), so it is never read"
        )
    if not _is_hidden(relative=relative, hidden=hidden):
        return (
            f"{STEP_PREFIX}{relative}: no hidden entry of the clone's exclude file lies over it, so the worktree would "
            "not ignore its copy"
        )
    return None


def _source(
    *, main: Path, base: Path, relative: str, hidden: Sequence[str], problems: List[str]
) -> Optional[CarriedFile]:
    """One carried source judged (R5, R6) and, where it passes, its bytes read once; else None, its reason appended."""
    if not _passes(
        problems=problems, judge=lambda: _source_problem(main=main, base=base, relative=relative, hidden=hidden)
    ):
        return None
    data = _collected(problems=problems, read=lambda: _read_bytes(path=main / relative, command=CMD_WORKTREE_INSTALL))
    return None if data is None else CarriedFile(relative=relative, data=data)


def _settings_source(
    *, main: Path, base: Path, hidden: Sequence[str], worktree: Path, problems: List[str]
) -> Optional[CarriedFile]:
    """D4 where `LOCAL_SETTINGS_PER_WORKTREE` holds: the main checkout's `.claude/settings.local.json`, judged as a
    carried source (R5, R6) and by R9, rewritten for `worktree` (`local_settings_bytes`); else None, the reason
    appended."""
    source = main / LOCAL_SETTINGS_RELATIVE
    if not source.is_file():
        problems.append(
            f"{STEP_PREFIX}{LOCAL_SETTINGS_RELATIVE}: the main checkout {main} holds no such file, whose registration "
            "and permissions the worktree's own local settings file takes"
        )
        return None
    carried = _source(main=main, base=base, relative=LOCAL_SETTINGS_RELATIVE, hidden=hidden, problems=problems)
    if carried is None:
        return None
    name = source.as_posix()
    data = _collected(
        problems=problems, read=lambda: local_settings_bytes(data=carried.data, worktree=worktree, name=name)
    )
    return None if data is None else CarriedFile(relative=LOCAL_SETTINGS_RELATIVE, data=data)


def _carried_sources(*, request: WorktreeRequest, problems: List[str]) -> Tuple[Tuple[str, ...], List[CarriedFile]]:
    """R4 to R6 and R9 over the main checkout (D3, D4), each reason appended: the roots whose tracked paths R7 judges
    in the worktree, and every source kept with its bytes, in `found_set` order, the local settings file last."""
    clone = request.clone
    main = clone.root
    if not (main / DISPATCHER_RELATIVE).is_file():
        problems.append(
            f"{STEP_PREFIX}{DISPATCHER_RELATIVE}: the main checkout {main} holds no such file, so it holds no install "
            "to carry"
        )
    base = _collected(problems=problems, read=lambda: _resolved(path=main))
    hidden = _collected(problems=problems, read=lambda: hidden_paths(clone=clone))
    roots = _collected(problems=problems, read=lambda: carried_roots(clone=clone))
    if base is None or hidden is None or roots is None:
        return (), []
    found = _collected(
        problems=problems, read=lambda: found_set(checkout=main, roots=roots, command=CMD_WORKTREE_INSTALL)
    )
    files: List[CarriedFile] = []
    if found is not None:
        problems.extend(
            f"{STEP_PREFIX}{relative} of {main} resolves out of the main checkout, so it is never read"
            for relative in found.escaped
        )
        kept = (_source(main=main, base=base, relative=name, hidden=hidden, problems=problems) for name in found.files)
        files.extend(carried for carried in kept if carried is not None)
    if not LOCAL_SETTINGS_PER_WORKTREE:
        return roots, files
    settings = _settings_source(main=main, base=base, hidden=hidden, worktree=request.worktree, problems=problems)
    if settings is not None:
        files.append(settings)
    return (*roots, LOCAL_SETTINGS_RELATIVE), files


def _destination_problem(*, worktree: Path, relative: str) -> Optional[str]:
    """R8 on `<worktree>/<relative>` before git is asked: nothing is there, and its nearest existing parent, resolved,
    is its own path at or under `worktree` (no link and no `..` on the path) and a directory; the reason, or None."""
    destination = worktree / relative
    if _holds(path=destination):
        return f"{STEP_PREFIX}{relative}: {destination} already exists, and the step writes only where nothing is"
    parent = _nearest_existing(path=destination.parent)
    resolved = _resolved(path=parent)
    if resolved != parent or not (parent == worktree or worktree in parent.parents):
        return (
            f"{STEP_PREFIX}{relative}: the nearest existing parent {parent} of {destination} resolves to {resolved}, "
            f"not its own path under the worktree {worktree}"
        )
    if not parent.is_dir():
        return f"{STEP_PREFIX}{relative}: the nearest existing parent {parent} of {destination} is no directory"
    return None


def _destination_problems(*, worktree: Path, roots: Sequence[str], files: Sequence[CarriedFile]) -> List[str]:
    """R7 and R8 on each destination `<worktree>/<relative>`: none the worktree tracks (`_tracked` over `roots`), each
    passing `_destination_problem`, then one `_unignored` over those that passed; every reason."""
    problems: List[str] = []
    tracked = _collected(
        problems=problems, read=lambda: _tracked(checkout=worktree, roots=roots, command=CMD_WORKTREE_INSTALL)
    )
    if tracked is None:
        return problems
    asked: List[str] = []
    for carried in files:
        relative = carried.relative
        if relative in tracked:
            problems.append(
                f"{STEP_PREFIX}{relative}: the worktree {worktree} tracks it, and a tracked file is never written"
            )
        elif _passes(problems=problems, judge=lambda: _destination_problem(worktree=worktree, relative=relative)):
            asked.append(relative)
    if asked:
        unignored = _collected(
            problems=problems, read=lambda: _unignored(checkout=worktree, paths=asked, command=CMD_WORKTREE_INSTALL)
        )
        problems.extend(
            f"{STEP_PREFIX}{relative}: git check-ignore in the worktree {worktree} does not report it ignored, so the "
            "worktree's status would list its copy"
            for relative in unignored or ()
        )
    return problems


def _created(*, worktree: Path, files: Sequence[CarriedFile]) -> Tuple[Path, ...]:
    """D5: each directory on a destination's path below the worktree's top where nothing is yet, each once, deepest
    first; `_undo` removes it where it is empty again."""
    missing: Dict[Path, None] = {}
    for carried in files:
        for parent in PurePosixPath(carried.relative).parents:
            directory = worktree / parent.as_posix()
            if parent.parts and not _holds(path=directory):
                missing.setdefault(directory, None)
    return tuple(sorted(missing, key=lambda directory: len(directory.parts), reverse=True))


def worktree_plan(*, request: WorktreeRequest) -> WorktreePlan:
    """Design D1 step 2 and D5: R4 to R6 on the carried sources, each source kept read once, R9 on the local settings
    file, then R7 and R8 on their destinations; every reason is listed in one `WorktreeRefusalError`, so a plan exists
    only where none was found."""
    problems: List[str] = []
    roots, files = _carried_sources(request=request, problems=problems)
    if files:
        problems.extend(_destination_problems(worktree=request.worktree, roots=roots, files=files))
    if problems:
        raise _refusal(problems=problems)
    return WorktreePlan(request=request, files=tuple(files), created=_created(worktree=request.worktree, files=files))


# --- worktree-install: the writes (issue #178, design D1 step 3 and D5) ---------------------------------------------


def _placed(*, destination: Path, carried: CarriedFile, written: List[Path]) -> List[str]:
    """D5 for one file: written (`_write`; appended to `written` once the write returned) and read back; every line of
    its failure, none where it holds its bytes."""
    try:
        _write(path=destination, data=carried.data, name=destination.as_posix())
    except InstallModeError as error:
        return [f"{STEP_PREFIX}{detail}" for detail in error.details]
    written.append(destination)
    try:
        held = _read_bytes(path=destination, command=CMD_WORKTREE_INSTALL)
    except InstallModeError as error:
        return list(error.details)
    if held != carried.data:
        return [
            f"{STEP_PREFIX}{destination.as_posix()} reads back other bytes than the main checkout's {carried.relative}"
        ]
    return []


def _undo(*, plan: WorktreePlan, written: Sequence[Path]) -> List[str]:
    """D5: every file this run wrote deleted, last first, then every directory the plan recorded that is empty again,
    deepest first; a line naming each that could not be deleted, which is never retried."""
    left: List[str] = []
    for path in reversed(written):
        try:
            path.unlink()
        except OSError as error:
            left.append(f"{STEP_PREFIX}{path.as_posix()} could not be deleted: {_reason(error=error)}")
    for directory in plan.created:
        if not _holds(path=directory):
            continue
        try:
            directory.rmdir()
        except OSError as error:
            left.append(
                f"{STEP_PREFIX}the directory {directory.as_posix()} could not be deleted: {_reason(error=error)}"
            )
    return left


def place_worktree(*, plan: WorktreePlan) -> None:
    """Design D1 step 3 and D5: each planned file written and read back, in plan order. On the first failure `_undo`,
    then `WorktreePlaceError` naming the path and its error, then each path `_undo` could not delete, or that nothing
    placed remains. On success one `placed <relative path>` line per file, then `installed <worktree>`, the worktree
    with forward slashes."""
    worktree = plan.request.worktree
    written: List[Path] = []
    for carried in plan.files:
        failure = _placed(destination=worktree / carried.relative, carried=carried, written=written)
        if failure:
            left = _undo(plan=plan, written=written)
            ending = left or [f"{STEP_PREFIX}nothing placed remains in {worktree.as_posix()}"]
            details = (*failure, *ending)
            raise WorktreePlaceError(message=details[0], details=details)
    for carried in plan.files:
        _emit(text=LINE_PLACED.format(path=carried.relative))
    _emit(text=LINE_INSTALLED.format(worktree=worktree.as_posix()))


# --- The command line -----------------------------------------------------------------------------------------------


def _command_get(*, arguments: argparse.Namespace, root: Path) -> int:
    """The install state; with `--disclosure`, the record's disclosure answer instead (issue #172 design C2); with
    `--claims`, the record's claims place or `none` instead (issue #191 design C1)."""
    clone = Clone.at(root=root)
    if arguments.claims:
        place = read_claims(clone=clone)
        _emit(text=STATE_NO_CLAIMS if place is None else place)
    elif arguments.disclosure:
        _emit(text=read_disclosure(clone=clone))
    else:
        _emit(text=read_mode(clone=clone))
    return EXIT_OK


def _command_set(*, arguments: argparse.Namespace, root: Path) -> int:
    """The record written, then `recorded <mode>`, `recorded disclosure <answer>` where `--disclosure` was given, and
    `recorded claims <place>` where `--claims` was given."""
    record_mode(
        clone=Clone.at(root=root), mode=arguments.mode, disclosure=arguments.disclosure, claims=arguments.claims
    )
    _emit(text=LINE_RECORDED.format(mode=arguments.mode))
    if arguments.disclosure is not None:
        _emit(text=LINE_RECORDED_DISCLOSURE.format(answer=arguments.disclosure))
    if arguments.claims is not None:
        _emit(text=LINE_RECORDED_CLAIMS.format(place=arguments.claims))
    return EXIT_OK


def _command_exclude(*, arguments: argparse.Namespace, root: Path) -> int:
    """The positional entries, or FILE's lines with `--entries-file` (issue #231 AC-1.1), appended as `add_excludes`
    appends them; `excluded <entry>` for each entry appended."""
    given = arguments.entries_file
    entries = arguments.entries if given is None else read_entries_file(path=Path(given))
    for entry in add_excludes(clone=Clone.at(root=root), entries=entries):
        _emit(text=LINE_EXCLUDED.format(entry=entry))
    return EXIT_OK


def _command_marker(*, arguments: argparse.Namespace, root: Path) -> int:
    """Issue #194 design D2: the marker of `--client` (`MARKER_OF`) written, then `wrote <marker>`."""
    relative = MARKER_OF[arguments.client]
    write_marker(clone=Clone.at(root=root), line=arguments.line, relative=relative)
    _emit(text=LINE_WROTE.format(path=relative))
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


def _command_companion_bind(*, arguments: argparse.Namespace, root: Path) -> int:
    """Design D6: the refusals of steps 1 and 2; then under the lock the plan (step 3), the writes into the companion
    (step 4), the commit, merge and push (steps 5 and 6, `commit_and_push`), the root record and the deletes (step 7),
    and `bound <checkout>`. A failed fetch, merge or push is `EXIT_NOT_PUSHED` once the bind is recorded."""
    request = bind_request(working=root, given=arguments.path)
    companion = request.companion
    with companion_lock(companion=companion):
        plan = bind_plan(request=request)
        write_into_companion(request=request, plan=plan)
        paths = listed_paths(companion=companion, paths=plan.commit_candidates())
        message = BIND_MESSAGE.format(target=request.url)
        result = commit_and_push(companion=companion, paths=paths, message=message)
        write_record(request=request, result=result)
        left = delete_moved(plan=plan, companion=companion)
    _emit(text=LINE_BOUND.format(checkout=companion.as_posix()))
    if left:
        rerun = f"companion bind {OPTION_PATH} {companion}"
        again = f"companion bind: the companion holds the bytes of each file left; run {rerun} again to delete them"
        details = (*left, *result.problems, again)
        raise CompanionDeleteError(message=details[0], details=details)
    return _not_pushed_status(result=result, companion=companion)


def _command_worktree_install(*, arguments: argparse.Namespace, root: Path) -> int:
    """Issue #178 design D1: the request (R1 to R3), the plan (R4 to R9), then the writes and their lines (D5)."""
    request = worktree_request(working=root, given=arguments.path)
    place_worktree(plan=worktree_plan(request=request))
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
    getter = _add_command(
        commands=commands,
        name=CMD_GET,
        help_text="print the install state: committed, no-commit or not-installed",
        handler=_command_get,
    )
    shown = getter.add_mutually_exclusive_group()
    shown.add_argument(
        OPTION_DISCLOSURE,
        action="store_true",
        help="print the recorded disclosure answer instead: required, not-required or unasked",
    )
    shown.add_argument(
        OPTION_CLAIMS,
        action="store_true",
        help=f"print the recorded claims place instead, or {STATE_NO_CLAIMS}",
    )
    setter = _add_command(
        commands=commands, name=CMD_SET, help_text="record the install mode of this clone", handler=_command_set
    )
    setter.add_argument(OPTION_MODE, required=True, choices=MODES, help="the install mode")
    setter.add_argument(
        OPTION_DISCLOSURE,
        choices=DISCLOSURES,
        help=f"the disclosure answer, recorded with the mode {MODE_NO_COMMIT} only",
    )
    setter.add_argument(
        OPTION_CLAIMS,
        metavar="PLACE",
        help=f"the team's claims place, recorded with the mode {MODE_NO_COMMIT} only: a repository <owner>/<name>, a "
        "project path or a numeric project id",
    )
    excluder = _add_command(
        commands=commands,
        name=CMD_EXCLUDE,
        help_text=f"append each entry the clone's exclude file does not hold as a whole line, the entries given as "
        f"{METAVAR_ENTRY} arguments or as the lines of {OPTION_ENTRIES_FILE} FILE (from Git Bash, the file)",
        handler=_command_exclude,
    )
    # Issue #231 AC-1.2: exactly one channel, so both or neither is argparse's usage error naming both. The option is
    # added first, so the group is one run of the usage's actions (optionals, then positionals) on every Python.
    channels = excluder.add_mutually_exclusive_group(required=True)
    channels.add_argument(
        OPTION_ENTRIES_FILE,
        dest=DEST_ENTRIES_FILE,
        metavar="FILE",
        help="a file of entries, one per line, relative to the working directory or absolute; its byte-order mark is "
        "dropped. From Git Bash, which rewrites an argument that starts with / into a Windows path, the entries go "
        "here",
    )
    channels.add_argument(
        ARGUMENT_ENTRIES,
        nargs="*",
        default=NO_ENTRIES,
        metavar=METAVAR_ENTRY,
        help="a gitignore line, such as /venv",
    )
    marker = _add_command(
        commands=commands,
        name=CMD_MARKER,
        help_text=f"exclude and write the untracked {MARKER_RELATIVE}, or {KIRO_MARKER_RELATIVE} with {OPTION_CLIENT} "
        f"{CLIENT_KIRO}",
        handler=_command_marker,
    )
    marker.add_argument(
        OPTION_CLIENT,
        choices=CLIENTS,
        default=CLIENT_CLAUDE,
        help=f"the client whose marker is written: {CLIENT_CLAUDE} ({MARKER_RELATIVE}, the default) or {CLIENT_KIRO} "
        f"({KIRO_MARKER_RELATIVE})",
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
    worktree = _add_command(
        commands=commands,
        name=CMD_WORKTREE_INSTALL,
        help_text="copy this no-commit install's hidden hooks, rules and scripts into a linked worktree of its clone",
        handler=_command_worktree_install,
    )
    worktree.add_argument(
        OPTION_PATH,
        dest=DEST_PATH,
        required=True,
        metavar="WORKTREE",
        help="the linked worktree: absolute, or relative to the working directory",
    )
    _add_companion_commands(commands=commands)
    return parser


def _add_companion_commands(*, commands: Any) -> None:
    """`companion bind`, `companion show` and `companion commit` (issue #174, design D5)."""
    companion: argparse.ArgumentParser = commands.add_parser(
        name=CMD_COMPANION,
        help="the companion repository that holds the work products",
        description="The companion repository that holds the work products of this clone.",
    )
    subcommands = companion.add_subparsers(dest=ARGUMENT_COMPANION_COMMAND, required=True, metavar="COMPANION_COMMAND")
    binder = _add_command(
        commands=subcommands,
        name=CMD_BIND,
        help_text="move this no-commit install's work products into the companion checkout, commit, push and bind it",
        handler=_command_companion_bind,
    )
    binder.add_argument(
        OPTION_PATH,
        dest=DEST_PATH,
        required=True,
        metavar="CHECKOUT",
        help="the companion checkout: an absolute path, outside every working tree of this clone",
    )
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
    logged on its own line, no traceback), 2 a usage error (argparse's own exit), 3 `companion commit` or `companion
    bind` committed and not pushed, 10 `companion show` found no companion bound."""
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
