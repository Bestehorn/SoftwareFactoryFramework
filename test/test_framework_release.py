"""Tests for scripts/framework_release.py, the release tool of issue #173: the tag's name (design D4, D6 step 1;
AC-1.2), the notes' shape (D1; AC-3.2 to AC-3.6), the draft and ``notes`` (D5), ``publish_release`` and its checks
(D6, D7; AC-1.2 to AC-1.4, AC-2.1 to AC-2.3, AC-3.1, AC-3.6), the token file and ``publish --token-stdin`` (D8), and
the tool's imports (D4).

Loading: every row loads ``scripts/framework_release.py`` by path inside the test function, after asserting that the
file is one (``load_tool``, as ``src/payload/test/test_framework_update_issue.py`` ``load_script`` asserts
``MISSING_SCRIPT``), under a name of its own that ``sys.modules`` holds until the test ends, and asserts each name of
design D4 (``require``) before reading any; a missing tool fails each row on that assertion, never at collection. The
load puts the installed ``scripts/`` directory first on ``sys.path``, where ``python scripts/framework_release.py``
has it, and forgets the modules the tool imports directly or through ``framework_update_issue``
(``IMPORTED_MODULES``), so each load imports them as a run of the tool does; both are restored when the test ends.

Seams (design D4 names them):
- ``check_tag_name(tag)``, ``check_notes(message, previous, contract)``, ``draft_notes(root, tag, commit,
  git_options)``, ``publish_release(root, tag, trunk, forge, git_options)`` and ``token_file(root, token)``, called
  with keyword arguments; a refusal is the error of D4's tree its row names, its problems in ``details``.
- The forge is any object whose ``run(arguments=...)`` answers ``returncode``, ``stdout`` and ``stderr``.
  ``FakeForge`` answers the three ``call`` operations of D7 from canned JSON as the product wrapper's ``call`` prints
  them (``src/payload/scripts/github_api/commands/call.py``, "What prints": a list operation every item of every page
  as one JSON array, any other the response body as indented JSON), records each call's arguments and, for a create
  call, the bytes of its body file when the call is made, and runs a row's step before it answers an operation.
- ``subprocess.run``: the misnamed-tag row and the row of a tag moved before its fetch record every child process
  through a wrapper around it that runs the real function (``recording_processes``).
- ``main(argv=...)`` runs one command and returns its exit status, as ``framework_update_issue.main`` does; its rows
  replace ``draft_notes``, ``publish_release`` and ``token_file`` through the tool's attributes of those names, and
  ``sys.stdout`` or ``sys.stdin``.
- The command line itself: one row runs ``python scripts/framework_release.py``, the release workflow's command, as a
  child of ``sys.executable`` and reads its exit status and standard error (design D4's exit statuses).

Fixtures: real git under ``tmp_path``, git asserted on PATH. ``ReleaseWorld``: a bare ``origin`` whose ``main``
holds the seed commit, tagged ``v2026.01.01`` (annotated) and holding ``src/hooks/CONTRACT_VERSION``; the work clone
that makes every commit and tag and pushes them; and the clone the tool runs in (its ``root``), cloned once the row's
history is pushed (the design D6 step 3 rows clone earlier, or give the clone a tag of its own, so the clone's refs
differ from origin's). Every clone's hooks path is an empty directory, and every fixture git command carries its own
identity, no signing and no line-end conversion. Every file a row writes, the token file included, lies under
``tmp_path``; the ``main publish`` rows replace ``token_file``, so they write none. No row reaches a network or reads
a credential: the token is a fake value.

The expected strings, drafts and canned answers are this module's literals. Hypothesis (a dev dependency) drives the
AC-1.2 property only; it loads the tool in each example's own ``pytest.MonkeyPatch.context()``, under
``settings(deadline=None)``, with no function-scoped fixture in its signature, as
``test/test_github_api_call_properties.py`` does.

Run: ``python scripts/run_tests.py test/test_framework_release.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import contextlib
import functools
import importlib.util
import io
import itertools
import json
import logging
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, FrozenSet, Iterator, List, Mapping, Optional, Sequence, Tuple

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
INSTALLED_SCRIPTS_DIR = ROOT / "scripts"
SCRIPT = INSTALLED_SCRIPTS_DIR / "framework_release.py"
MISSING_SCRIPT = f"{SCRIPT} is not a file: the release tool scripts/framework_release.py is not written yet"
PRODUCT_SCRIPTS_DIR = ROOT / "src" / "payload" / "scripts"
PRODUCT_UPDATE_ISSUE = PRODUCT_SCRIPTS_DIR / "framework_update_issue.py"
PRODUCT_UPDATE_CHECK = PRODUCT_SCRIPTS_DIR / "framework_update_check.py"
#: Design D4: the modules the tool imports, directly or through `framework_update_issue`.
IMPORTED_MODULES: Tuple[str, ...] = (
    "framework_update_issue",
    "framework_update_check",
    "framework_settings",
    "suite_semaphore",
)
LOADED_NAME_PREFIX = "framework_release_under_test_"
_LOAD_COUNT = itertools.count()
#: The real `subprocess.run`, taken before any row wraps it, for the fixtures' own git commands.
REAL_RUN = subprocess.run
LOGGER = logging.getLogger(name="test_framework_release")
ATTRIBUTE_PATH = "path"
ATTRIBUTE_RUN = "run"
ATTRIBUTE_STDOUT = "stdout"
ATTRIBUTE_STDIN = "stdin"
ATTRIBUTE_DETAILS = "details"
KEYWORD_ARGS = "args"

# --- The names of design D4 -------------------------------------------------------------------------------------------
NAME_CHECK_TAG_NAME = "check_tag_name"
NAME_CHECK_NOTES = "check_notes"
NAME_DRAFT_NOTES = "draft_notes"
NAME_PUBLISH_RELEASE = "publish_release"
NAME_TOKEN_FILE = "token_file"
NAME_MAIN = "main"
NAME_UPDATE_ISSUE_MODULE = "framework_update_issue"
NAME_UPDATE_CHECK_MODULE = "framework_update_check"
ERROR_NAMES: Tuple[str, ...] = (
    "ReleaseError",
    "ReleaseRefusedError",
    "RefusedTagNameError",
    "RefusedTagMissingError",
    "RefusedNotesError",
    "RefusedNotOnTrunkError",
    "RefusedTrunkCiError",
    "RefusedReleaseExistsError",
    "RefusedTagMovedError",
    "ReleaseStepError",
)
TOOL_NAMES: Tuple[str, ...] = (
    NAME_CHECK_TAG_NAME,
    NAME_CHECK_NOTES,
    NAME_DRAFT_NOTES,
    NAME_PUBLISH_RELEASE,
    NAME_TOKEN_FILE,
    NAME_MAIN,
    *ERROR_NAMES,
    NAME_UPDATE_ISSUE_MODULE,
    NAME_UPDATE_CHECK_MODULE,
)

# --- The command line (design D4, D8) ---------------------------------------------------------------------------------
CMD_NOTES = "notes"
CMD_PUBLISH = "publish"
OPTION_TAG = "--tag={tag}"
OPTION_COMMIT = "--commit={commit}"
OPTION_TOKEN_STDIN = "--token-stdin"
EXIT_DONE = 0
EXIT_ERROR = 1
#: argparse's own exit (design D4: "Exit 2: usage").
EXIT_USAGE = 2
ARGUMENT_ROOT = "root"
ARGUMENT_TAG = "tag"
ARGUMENT_COMMIT = "commit"
ARGUMENT_TRUNK = "trunk"
#: The commit the `notes` row names, handed through to the replaced `draft_notes` unresolved.
NOTES_COMMIT = "HEAD"

# --- Bounds, encodings ------------------------------------------------------------------------------------------------
CHILD_TIMEOUT_SECONDS = 120
TEXT_ENCODING = "utf-8"
#: The wrapper's file options read UTF-8, a leading byte-order mark skipped (`github_api/text_file.py`).
BODY_FILE_ENCODING = "utf-8-sig"
#: ... and drop one final line end, CR LF before LF (`text_file.LINE_ENDS`).
BODY_FILE_LINE_ENDS: Tuple[str, ...] = ("\r\n", "\n")
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
JSON_INDENT = 2
#: Design D4 `notes`, the stream Windows Python gives a redirect: the ANSI code page and CR LF line ends.
WINDOWS_ENCODING = "cp1252"
WINDOWS_NEWLINE = "\r\n"
EM_DASH = "\u2014"
POSIX = "posix"
#: Design D8: owner-only, so no permission bit of the group or of others is set.
GROUP_AND_OTHER_BITS = 0o077

# --- Git and the world ------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: this module's fixtures and the release tool need it"
GIT_SUCCESS = 0
GIT_VARIABLE_PREFIX = "GIT_"
COMMAND_FLAG = "-c"
GIT_FETCH = "fetch"
TRUNK = "main"
REMOTE_ORIGIN = "origin"
TAGS_PREFIX = "refs/tags/"
HOOKS_DIR_NAME = "no-hooks"
MESSAGES_DIR_NAME = "messages"
ORIGIN_DIR_NAME = "origin.git"
WORK_DIR_NAME = "work"
CLONE_DIR_NAME = "clone"
EMPTY_DIR_NAME = "no-repository"
MESSAGE_FILE_FORMAT = "message-{number}.txt"
#: A path in a git tree: the framework repository's own contract file (design D2).
CONTRACT_PATH = "src/hooks/CONTRACT_VERSION"
CONTRACT_ONE = b"1\n"
CONTRACT_TWO = b"2\n"
README_FILE = "README.md"
README_TEXT = b"the framework\n"
SEED_SUBJECT = "Start the framework"
MIDDLE_SUBJECT = "Add the middle change"
MIDDLE_FILE = "middle.txt"
TIP_SUBJECT = "Add the tip change"
TIP_FILE = "tip.txt"
OFF_TRUNK_SUBJECT = "Add a change off the trunk"
OFF_TRUNK_FILE = "off-trunk.txt"
SIDE_BRANCH = "side"
CONTRACT_SUBJECT = "Raise the contract version"
#: Design D5 step 4: the draft's history, two merges of pull requests and a direct commit between them.
FEATURE_ONE_BRANCH = "feature-one"
FEATURE_ONE_SUBJECT = "Work on the first feature"
FEATURE_ONE_FILE = "one.txt"
MERGE_ONE_MESSAGE = (
    "Merge pull request #12 from example-owner/feature-one\n\n"
    "Add the first feature\n\nThe pull request's description.\n"
)
DIRECT_SUBJECT = "Fix a typo in the docs"
DIRECT_FILE = "docs.txt"
FEATURE_TWO_BRANCH = "feature-two"
FEATURE_TWO_SUBJECT = "Work on the second feature"
FEATURE_TWO_FILE = "two.txt"
MERGE_TWO_SUBJECT = "Merge pull request #13 from example-owner/feature-two"
MERGE_TWO_MESSAGE = f"{MERGE_TWO_SUBJECT}\n"
#: The names of the commits a tag of the AC-1.3 rows is on.
COMMIT_TIP = "tip"
COMMIT_MIDDLE = "middle"
COMMIT_OFF_TRUNK = "off-trunk"

# --- Tags and notes (design D1) ---------------------------------------------------------------------------------------
PREVIOUS_TAG = "v2026.01.01"
RELEASE_TAG = "v2026.01.02"
MISNAMED_TAG = "v2026.1.3"
RELEASE_TITLE = "Release v2026.01.02"
CHANGES_PREFIX = "Changes since "
OPERATOR_LINE = "Operator action needed:"
CONTRACT_PREFIX = "Contract:"
ORDER_WORD = "order"
NO_ITEM = "- none"
CHANGES_SINCE_PREVIOUS = "Changes since v2026.01.01:"
CHANGES_SINCE_OLDER = "Changes since v2025.12.31:"
CONTRACT_UNCHANGED = "Contract: unchanged since v2026.01.01"
CONTRACT_CHANGED = "Contract: changed since v2026.01.01"
#: Design D6 step 2: the refusal of a tag without a peeled line in the listing (AC-3.1).
NOT_ANNOTATED = "not an annotated tag"


def notes_text(*, lines: Sequence[str]) -> str:
    """`lines`, each ended by a line feed: a tag message as the procedure's file holds it."""
    return "".join(f"{line}{LINE_FEED}" for line in lines)


PREVIOUS_MESSAGE = notes_text(
    lines=(
        "Release v2026.01.01",
        "",
        "Changes since no release tag:",
        f"- {SEED_SUBJECT}",
        "",
        OPERATOR_LINE,
        NO_ITEM,
        "",
        "Contract: changed since no release tag",
    )
)
#: The notes the publish rows tag: D1's shape for v2026.01.02, whose contract file equals v2026.01.01's.
RELEASE_MESSAGE = notes_text(
    lines=(
        f"{RELEASE_TITLE}: the release the tests publish",
        "",
        CHANGES_SINCE_PREVIOUS,
        f"- {MIDDLE_SUBJECT}",
        f"- {TIP_SUBJECT}",
        "",
        OPERATOR_LINE,
        NO_ITEM,
        "",
        CONTRACT_UNCHANGED,
    )
)
#: AC-2.3: the message of the tag object that replaces the checked one on the same commit.
MOVED_MESSAGE = RELEASE_MESSAGE.replace("the release the tests publish", "the same release, tagged again")
#: Design D5 step 6: the draft of v2026.01.02 at the merge history's tip.
MERGE_DRAFT = notes_text(
    lines=(
        RELEASE_TITLE,
        "",
        CHANGES_SINCE_PREVIOUS,
        "- Add the first feature (#12)",
        f"- {DIRECT_SUBJECT}",
        f"- {MERGE_TWO_SUBJECT}",
        "",
        OPERATOR_LINE,
        NO_ITEM,
        "",
        CONTRACT_UNCHANGED,
    )
)
#: Design D5 step 4: the draft of v2026.01.02 at the commit of v2026.01.01, an empty range.
EMPTY_DRAFT = notes_text(
    lines=(RELEASE_TITLE, "", CHANGES_SINCE_PREVIOUS, NO_ITEM, "", OPERATOR_LINE, NO_ITEM, "", CONTRACT_UNCHANGED)
)
#: Design D4 `notes`: a draft whose change item holds a character cp1252 encodes as another byte than UTF-8 does.
DASH_DRAFT = notes_text(
    lines=(
        RELEASE_TITLE,
        "",
        CHANGES_SINCE_PREVIOUS,
        f"- Name the release tool's two commands {EM_DASH} notes and publish",
        "",
        OPERATOR_LINE,
        NO_ITEM,
        "",
        CONTRACT_UNCHANGED,
    )
)

# --- The check_notes table (design D1; AC-3.2 to AC-3.6) --------------------------------------------------------------
TABLE_TITLE = f"{RELEASE_TITLE}: a summary the operator writes"
TABLE_PROSE = "Prose the operator adds between the parts."
TABLE_ITEMS: Tuple[str, ...] = ("- the first change", "- the second change")
TABLE_OPERATOR_ITEM = "- run the update prompt once"
#: The contract line the table gives `check_notes`, as D2 computes it for a tag whose contract file changed.
TABLE_CONTRACT = CONTRACT_CHANGED
CHANGES_BLOCK: Tuple[str, ...] = (CHANGES_SINCE_PREVIOUS, *TABLE_ITEMS)
OPERATOR_BLOCK: Tuple[str, ...] = (OPERATOR_LINE, TABLE_OPERATOR_ITEM)
#: A free first line and prose around the parts (D1: "Every other line is free").
VALID_NOTES = notes_text(
    lines=(
        TABLE_TITLE,
        "",
        TABLE_PROSE,
        "",
        *CHANGES_BLOCK,
        "",
        TABLE_PROSE,
        "",
        *OPERATOR_BLOCK,
        "",
        TABLE_CONTRACT,
    )
)
#: The wrong contract value: the line says unchanged where the contract file changed. The publish row tags it on a
#: commit of `main` whose contract file differs from v2026.01.01's.
WRONG_CONTRACT_NOTES = notes_text(lines=(TABLE_TITLE, "", *CHANGES_BLOCK, "", *OPERATOR_BLOCK, "", CONTRACT_UNCHANGED))

# --- The forge (design D6, D7) ----------------------------------------------------------------------------------------
VERB_CALL = "call"
OP_RUNS = "actions/list-workflow-runs"
OP_RELEASES = "repos/list-releases"
OP_CREATE = "repos/create-release"
OPTION_PATH = "--path"
OPTION_QUERY = "--query"
OPTION_RAW_FIELD = "-f"
OPTION_FIELD = "-F"
OPTION_RAW_FIELD_FILE = "--raw-field-file"
#: Every option of `call` that gives a body member (`commands/call.py`, the grammar).
BODY_OPTIONS: FrozenSet[str] = frozenset({"-f", "--raw-field", "-F", "--field", "--raw-field-file", "--field-file"})
ASSIGNMENT = "="
WORKFLOW_PATH_VALUE = "workflow_id=ci.yml"
HEAD_SHA_QUERY = "head_sha={commit}"
EVENT_QUERY = "event=push"
BRANCH_QUERY = "branch={trunk}"
MEMBER_TAG_NAME = "tag_name"
MEMBER_NAME = "name"
MEMBER_DRAFT = "draft"
MEMBER_BODY = "body"
MEMBER_TARGET = "target_commitish"
JSON_FALSE = "false"
#: Design D6 step 10: the members of the one create call.
CREATE_MEMBERS: FrozenSet[Tuple[str, str]] = frozenset(
    {
        (OPTION_RAW_FIELD, MEMBER_TAG_NAME),
        (OPTION_RAW_FIELD, MEMBER_NAME),
        (OPTION_FIELD, MEMBER_DRAFT),
        (OPTION_RAW_FIELD_FILE, MEMBER_BODY),
    }
)
FIELD_ID = "id"
FIELD_STATUS = "status"
FIELD_CONCLUSION = "conclusion"
FIELD_HEAD_SHA = "head_sha"
FIELD_EVENT = "event"
FIELD_HEAD_BRANCH = "head_branch"
FIELD_TAG_NAME = "tag_name"
FIELD_NAME = "name"
FIELD_DRAFT = "draft"
FIELD_HTML_URL = "html_url"
STATUS_COMPLETED = "completed"
STATUS_IN_PROGRESS = "in_progress"
CONCLUSION_SUCCESS = "success"
CONCLUSION_FAILURE = "failure"
EVENT_PUSH = "push"
SUCCESS_RUN_ID = 9001
FAILURE_RUN_ID = 9002
IN_PROGRESS_RUN_ID = 9003
PREVIOUS_RELEASE_ID = 9100
PUBLISHED_RELEASE_ID = 9101
DRAFT_RELEASE_ID = 9102
CREATED_RELEASE_ID = 9103
HTML_URL_FORMAT = "https://github.com/example-owner/example-repository/releases/tag/{tag}"
HTML_URL = HTML_URL_FORMAT.format(tag=RELEASE_TAG)
EXIT_UNANSWERED = 2
UNANSWERED = "the fake forge answers no {operation}"

# --- The token (design D8) --------------------------------------------------------------------------------------------
FAKE_TOKEN = "fake-release-test-token"
CREDENTIAL_FILE = Path("credentials") / "github-pat.txt"
OPERATOR_CREDENTIAL = b"the operator's own credential file\n"

# --- The AC-1.2 property ----------------------------------------------------------------------------------------------
#: Names shaped like a release tag with any digits, so calendar dates and impossible dates are both drawn.
RELEASE_SHAPED_PATTERN = r"v[0-9]{4}\.[0-9]{2}\.[0-9]{2}(?:\.[0-9]{1,3})?"
NEAR_MISSES: Tuple[str, ...] = (
    MISNAMED_TAG,
    "v2026.01.01.",
    "V2026.01.01",
    " v2026.01.01",
    "v2026.01.01 ",
    "v2026.02.30",
    "2026.01.01",
    "v2026.01.01.1.2",
    "v2026.01.01-rc1",
    "v2026.01.01/v",
)
TAG_NAMES = (
    st.text() | st.from_regex(regex=RELEASE_SHAPED_PATTERN, fullmatch=True) | st.sampled_from(elements=NEAR_MISSES)
)


# --- Files and git ----------------------------------------------------------------------------------------------------


def write_bytes(*, path: Path, data: bytes) -> None:
    """Write `data` exactly (no newline translation), creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def json_text(*, document: object) -> str:
    """`document` as the wrapper's `print_json` writes it: indented JSON and a line end."""
    return json.dumps(obj=document, indent=JSON_INDENT) + LINE_FEED


def environment_without_git_variables() -> Dict[str, str]:
    """This process's environment without any `GIT_` variable (a hook that runs the suite may set `GIT_DIR`)."""
    return {name: value for name, value in os.environ.items() if not name.upper().startswith(GIT_VARIABLE_PREFIX)}


def identity_options(*, hooks: Path) -> List[str]:
    """Hooks off, a fixed user, no signing, `main`, no line-end conversion."""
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
        "tag.gpgsign=false",
        COMMAND_FLAG,
        f"init.defaultBranch={TRUNK}",
        COMMAND_FLAG,
        "core.autocrlf=false",
    ]


def fixture_git(*, hooks: Path, cwd: Path, args: Sequence[str]) -> str:
    """One git command of a fixture, through the real `subprocess.run`: bounded, no input, both streams captured; a
    failure is an assertion that names it."""
    completed = REAL_RUN(
        args=[GIT_PROGRAM, *identity_options(hooks=hooks), *args],
        cwd=str(cwd),
        env=environment_without_git_variables(),
        capture_output=True,
        encoding=TEXT_ENCODING,
        errors=DECODE_ERRORS,
        stdin=subprocess.DEVNULL,
        timeout=CHILD_TIMEOUT_SECONDS,
        check=False,
    )
    if completed.returncode != GIT_SUCCESS:
        raise AssertionError(
            f"git {' '.join(args)} failed in {cwd}: exit {completed.returncode}\n--- stdout\n{completed.stdout}\n"
            f"--- stderr\n{completed.stderr}"
        )
    return completed.stdout.strip()


@dataclass(frozen=True)
class History:
    """The two commits the standard history adds to `main` after the seed: an ancestor of the tip, and the tip."""

    middle: str
    tip: str


class ReleaseWorld:
    """One row's repositories: the bare `origin`, whose `main` holds the seed commit tagged `v2026.01.01`; the work
    clone that makes the row's commits and tags and pushes them; and the clone the tool runs in, cloned on first use."""

    def __init__(self, *, base: Path) -> None:
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        LOGGER.debug("a release world under %s", base)
        self.base = base
        self.hooks = base / HOOKS_DIR_NAME
        self.messages = base / MESSAGES_DIR_NAME
        self.origin = base / ORIGIN_DIR_NAME
        self.work = base / WORK_DIR_NAME
        self.clone_root = base / CLONE_DIR_NAME
        self._message_numbers = itertools.count()
        for directory in (self.hooks, self.messages, self.work):
            directory.mkdir(parents=True)
        self.git(cwd=base, args=["init", "--bare", "-b", TRUNK, self.origin.as_posix()])
        self.git(cwd=self.work, args=["init", "-b", TRUNK])
        self.git(cwd=self.work, args=["remote", "add", REMOTE_ORIGIN, self.origin.as_posix()])
        self.seed = self.commit(subject=SEED_SUBJECT, files={CONTRACT_PATH: CONTRACT_ONE, README_FILE: README_TEXT})
        self.push_trunk()
        self.tag(name=PREVIOUS_TAG, commit=self.seed, message=PREVIOUS_MESSAGE)

    def git(self, *, cwd: Path, args: Sequence[str]) -> str:
        return fixture_git(hooks=self.hooks, cwd=cwd, args=args)

    def _head(self) -> str:
        return self.git(cwd=self.work, args=["rev-parse", "HEAD"])

    def _message_file(self, *, message: str) -> str:
        path = self.messages / MESSAGE_FILE_FORMAT.format(number=next(self._message_numbers))
        write_bytes(path=path, data=message.encode(encoding=TEXT_ENCODING))
        return path.as_posix()

    def commit(self, *, subject: str, files: Mapping[str, bytes]) -> str:
        """A commit of the work clone's current branch writing `files` (tree paths to bytes); its object name."""
        for relative, data in files.items():
            write_bytes(path=self.work / relative, data=data)
        self.git(cwd=self.work, args=["add", "-A"])
        self.git(cwd=self.work, args=["commit", "-q", "-m", subject])
        return self._head()

    def branch(self, *, name: str, start: str) -> None:
        self.git(cwd=self.work, args=["checkout", "-q", "-b", name, start])

    def checkout_trunk(self) -> None:
        self.git(cwd=self.work, args=["checkout", "-q", TRUNK])

    def merge(self, *, branch: str, message: str) -> str:
        """A merge commit of `branch` into the current branch with `message`, never a fast-forward and never a
        shortlog appended (`--no-log` against a host's `merge.log`); its object name."""
        message_file = self._message_file(message=message)
        self.git(cwd=self.work, args=["merge", "-q", "--no-ff", "--no-log", "--no-edit", "-F", message_file, branch])
        return self._head()

    def push_trunk(self) -> None:
        self.git(cwd=self.work, args=["push", "-q", REMOTE_ORIGIN, TRUNK])

    def tag(self, *, name: str, commit: str, message: str) -> None:
        """The annotated tag `name` on `commit`, its message `message` kept verbatim (design D11 step 5), pushed."""
        message_file = self._message_file(message=message)
        self.git(cwd=self.work, args=["tag", "-a", "--cleanup=verbatim", "-F", message_file, name, commit])
        self.git(cwd=self.work, args=["push", "-q", REMOTE_ORIGIN, f"{TAGS_PREFIX}{name}"])

    def lightweight_tag(self, *, name: str, commit: str) -> None:
        self.git(cwd=self.work, args=["tag", name, commit])
        self.git(cwd=self.work, args=["push", "-q", REMOTE_ORIGIN, f"{TAGS_PREFIX}{name}"])

    def move_tag(self, *, name: str, commit: str, message: str) -> None:
        """AC-2.3: a new annotated tag object `name` on `commit` with `message`, pushed to `origin` with force."""
        message_file = self._message_file(message=message)
        self.git(cwd=self.work, args=["tag", "-f", "-a", "--cleanup=verbatim", "-F", message_file, name, commit])
        self.git(cwd=self.work, args=["push", "-q", "--force", REMOTE_ORIGIN, f"{TAGS_PREFIX}{name}"])

    def standard_history(self) -> History:
        """Two commits on `main` after the seed, the contract file untouched, pushed."""
        middle = self.commit(subject=MIDDLE_SUBJECT, files={MIDDLE_FILE: b"middle\n"})
        tip = self.commit(subject=TIP_SUBJECT, files={TIP_FILE: b"tip\n"})
        self.push_trunk()
        return History(middle=middle, tip=tip)

    def off_trunk_commit(self) -> str:
        """A commit on a branch from the seed that `origin` never receives: only a tag on it carries it there."""
        self.branch(name=SIDE_BRANCH, start=self.seed)
        commit = self.commit(subject=OFF_TRUNK_SUBJECT, files={OFF_TRUNK_FILE: b"off the trunk\n"})
        self.checkout_trunk()
        return commit

    def merge_history(self) -> str:
        """Design D5 step 4's cases on `main` after the seed: a merge of pull request #12 whose body opens with its
        title, a direct commit, and a merge of pull request #13 with a blank body; pushed; the tip."""
        self.branch(name=FEATURE_ONE_BRANCH, start=self.seed)
        self.commit(subject=FEATURE_ONE_SUBJECT, files={FEATURE_ONE_FILE: b"one\n"})
        self.checkout_trunk()
        self.merge(branch=FEATURE_ONE_BRANCH, message=MERGE_ONE_MESSAGE)
        self.commit(subject=DIRECT_SUBJECT, files={DIRECT_FILE: b"docs\n"})
        self.branch(name=FEATURE_TWO_BRANCH, start=TRUNK)
        self.commit(subject=FEATURE_TWO_SUBJECT, files={FEATURE_TWO_FILE: b"two\n"})
        self.checkout_trunk()
        tip = self.merge(branch=FEATURE_TWO_BRANCH, message=MERGE_TWO_MESSAGE)
        self.push_trunk()
        return tip

    def clone(self) -> Path:
        """The clone the tool runs in (its `root`, `origin` the bare repository), cloned on first use."""
        if not self.clone_root.exists():
            self.git(cwd=self.base, args=["clone", "-q", self.origin.as_posix(), self.clone_root.as_posix()])
            self.git(cwd=self.clone_root, args=["config", "core.hooksPath", self.hooks.as_posix()])
        return self.clone_root

    def listing(self) -> str:
        """Every ref of `origin` with its object, as `git ls-remote` prints them."""
        return self.git(cwd=self.base, args=["ls-remote", self.origin.as_posix()])


# --- Loading ----------------------------------------------------------------------------------------------------------


def require(*, module: ModuleType, names: Sequence[str]) -> None:
    for name in names:
        assert hasattr(module, name), f"{SCRIPT.name} defines no {name} (design D4)"


def forget_module(*, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """`name` out of `sys.modules` until the test ends, then as it was: `setitem` records the entry (or its absence)
    for the undo and `delitem` removes it, so the module a load imports under `name` is dropped by the undo too."""
    monkeypatch.setitem(dic=sys.modules, name=name, value=ModuleType(name=name))
    monkeypatch.delitem(dic=sys.modules, name=name)


def load_tool(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The tool loaded afresh by path under a name of its own that `sys.modules` holds until the test ends, the
    installed `scripts/` first on `sys.path` and the modules it imports forgotten, as a run of
    `python scripts/framework_release.py` finds them; each name of design D4 asserted."""
    assert SCRIPT.is_file(), MISSING_SCRIPT
    monkeypatch.setattr(target=sys, name=ATTRIBUTE_PATH, value=[str(INSTALLED_SCRIPTS_DIR), *sys.path])
    for imported in IMPORTED_MODULES:
        forget_module(monkeypatch=monkeypatch, name=imported)
    name = f"{LOADED_NAME_PREFIX}{next(_LOAD_COUNT)}"
    spec = importlib.util.spec_from_file_location(name=name, location=SCRIPT)
    assert spec is not None and spec.loader is not None, f"{SCRIPT} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    spec.loader.exec_module(module=module)
    require(module=module, names=TOOL_NAMES)
    return module


def details_of(*, error: BaseException) -> List[str]:
    """The `details` of a refusal (design D4: each error is `(message, details=None)`), as text."""
    assert hasattr(error, ATTRIBUTE_DETAILS), f"{type(error).__name__} has no details (design D4)"
    return [str(entry) for entry in getattr(error, ATTRIBUTE_DETAILS) or ()]


def refusal_text(*, error: BaseException) -> str:
    """A refusal's message and its details, one per line: what the command line writes on standard error."""
    return LINE_FEED.join((str(error), *details_of(error=error)))


# --- Child processes --------------------------------------------------------------------------------------------------


@dataclass
class ProcessRecord:
    """The argv of every `subprocess.run` call made while `recording_processes` is entered."""

    argvs: List[Tuple[str, ...]] = field(default_factory=list)


def argv_of(*, args: Tuple[Any, ...], kwargs: Mapping[str, Any]) -> Tuple[str, ...]:
    given = kwargs.get(KEYWORD_ARGS, args[0] if args else ())
    if isinstance(given, (str, bytes, os.PathLike)):
        return (str(given),)
    return tuple(str(part) for part in given)


@contextlib.contextmanager
def recording_processes(*, before_fetch: Optional[Callable[[], None]] = None) -> Iterator[ProcessRecord]:
    """Record every `subprocess.run` call and run it for real; before the first one whose argv holds `fetch`, run
    `before_fetch` once."""
    record = ProcessRecord()
    pending: List[Callable[[], None]] = [] if before_fetch is None else [before_fetch]

    def recording_run(*args: Any, **kwargs: Any) -> Any:
        argv = argv_of(args=args, kwargs=kwargs)
        record.argvs.append(argv)
        if pending and GIT_FETCH in argv:
            step = pending.pop()
            step()
        return REAL_RUN(*args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=subprocess, name=ATTRIBUTE_RUN, value=recording_run)
        yield record


# --- The fake forge ---------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Answer:
    """What the fake prints for one operation, and its exit status."""

    stdout: str
    returncode: int = 0
    stderr: str = ""


def operation_of(*, arguments: Sequence[str]) -> str:
    """The operation ID of a `call` argv, else its first word."""
    if len(arguments) >= 2 and arguments[0] == VERB_CALL:
        return arguments[1]
    return " ".join(arguments[:1])


def body_file_bytes(*, arguments: Sequence[str]) -> Optional[bytes]:
    """The bytes of the file `--raw-field-file body=<path>` names, read now; None when no readable file is named."""
    for option, value in zip(arguments, arguments[1:]):
        name, _, path = value.partition(ASSIGNMENT)
        if option == OPTION_RAW_FIELD_FILE and name == MEMBER_BODY:
            body_file = Path(path)
            return body_file.read_bytes() if body_file.is_file() else None
    return None


@dataclass(frozen=True)
class ForgeCall:
    """One call the tool made: its arguments and, for a create call, its body file's bytes when it was made."""

    arguments: Tuple[str, ...]
    body: Optional[bytes]

    @property
    def operation(self) -> str:
        return operation_of(arguments=self.arguments)


class FakeForge:
    """Design D4's `ForgeRunner`: answers each `call` operation from `answers`, after running the step `before`
    gives it; an operation without an answer exits `EXIT_UNANSWERED`. Records every call."""

    def __init__(
        self, *, answers: Mapping[str, Answer], before: Optional[Mapping[str, Callable[[], None]]] = None
    ) -> None:
        self.answers = dict(answers)
        self.before = dict(before or {})
        self.calls: List[ForgeCall] = []

    def run(self, *, arguments: Sequence[str]) -> subprocess.CompletedProcess[str]:
        given = tuple(arguments)
        self.calls.append(ForgeCall(arguments=given, body=body_file_bytes(arguments=given)))
        operation = operation_of(arguments=given)
        step = self.before.get(operation)
        if step is not None:
            step()
        unanswered = Answer(stdout="", returncode=EXIT_UNANSWERED, stderr=UNANSWERED.format(operation=operation))
        answer = self.answers.get(operation, unanswered)
        return subprocess.CompletedProcess(
            args=list(given), returncode=answer.returncode, stdout=answer.stdout, stderr=answer.stderr
        )

    def operations(self) -> List[str]:
        return [call.operation for call in self.calls]

    def calls_of(self, *, operation: str) -> List[ForgeCall]:
        return [call for call in self.calls if call.operation == operation]


def json_answer(*, document: object) -> Answer:
    return Answer(stdout=json_text(document=document))


def run_document(*, run_id: int, status: str, conclusion: Optional[str], commit: str) -> Dict[str, object]:
    """A workflow run as `call actions/list-workflow-runs` prints it, one item of its array."""
    return {
        FIELD_ID: run_id,
        FIELD_STATUS: status,
        FIELD_CONCLUSION: conclusion,
        FIELD_HEAD_SHA: commit,
        FIELD_EVENT: EVENT_PUSH,
        FIELD_HEAD_BRANCH: TRUNK,
    }


def release_document(*, release_id: int, tag: str, draft: bool) -> Dict[str, object]:
    """A release as `call repos/list-releases` prints it (one item of its array) and `repos/create-release` answers."""
    return {
        FIELD_ID: release_id,
        FIELD_TAG_NAME: tag,
        FIELD_NAME: tag,
        FIELD_DRAFT: draft,
        FIELD_HTML_URL: HTML_URL_FORMAT.format(tag=tag),
    }


PREVIOUS_RELEASE = release_document(release_id=PREVIOUS_RELEASE_ID, tag=PREVIOUS_TAG, draft=False)


def forge_answers(
    *, runs: Sequence[Mapping[str, object]], releases: Sequence[Mapping[str, object]]
) -> Dict[str, Answer]:
    """The three operations' answers: `runs`, `releases`, and the release a create call makes for v2026.01.02."""
    return {
        OP_RUNS: json_answer(document=list(runs)),
        OP_RELEASES: json_answer(document=list(releases)),
        OP_CREATE: json_answer(document=release_document(release_id=CREATED_RELEASE_ID, tag=RELEASE_TAG, draft=False)),
    }


def success_answers(*, commit: str) -> Dict[str, Answer]:
    """The success path's answers: one successful trunk run of `commit`, a release of v2026.01.01 alone, the created
    release."""
    success = run_document(run_id=SUCCESS_RUN_ID, status=STATUS_COMPLETED, conclusion=CONCLUSION_SUCCESS, commit=commit)
    return forge_answers(runs=[success], releases=[PREVIOUS_RELEASE])


def runs_arguments(*, commit: str) -> List[str]:
    """Design D6 step 7: the trunk CI call for the tagged commit `commit`."""
    return [
        VERB_CALL,
        OP_RUNS,
        OPTION_PATH,
        WORKFLOW_PATH_VALUE,
        OPTION_QUERY,
        HEAD_SHA_QUERY.format(commit=commit),
        OPTION_QUERY,
        EVENT_QUERY,
        OPTION_QUERY,
        BRANCH_QUERY.format(trunk=TRUNK),
    ]


def members_of(*, arguments: Sequence[str]) -> Dict[Tuple[str, str], str]:
    """A create call's body members after its operation ID, by option and name; anything but a body option followed by
    `NAME=VALUE` fails."""
    parts = list(arguments[2:])
    members: Dict[Tuple[str, str], str] = {}
    for index in range(0, len(parts), 2):
        option = parts[index]
        assert option in BODY_OPTIONS and index + 1 < len(parts), f"no body member at {option!r}: {arguments}"
        name, separator, value = parts[index + 1].partition(ASSIGNMENT)
        assert separator, f"{option} {parts[index + 1]!r} holds no NAME=VALUE: {arguments}"
        members[(option, name)] = value
    return members


def body_text(*, call: ForgeCall) -> str:
    """The body a create call sends: its body file's text as the wrapper reads it (`text_file.read_text_file`)."""
    assert call.body is not None, f"the create call names no readable body file: {call.arguments}"
    text = call.body.decode(encoding=BODY_FILE_ENCODING)
    for line_end in BODY_FILE_LINE_ENDS:
        if text.endswith(line_end):
            return text[: -len(line_end)]
    return text


def assert_published_once(*, forge: FakeForge, message: str) -> None:
    """Design D6 steps 7, 8 and 10 (AC-2.1): the runs listing, the releases listing and one create call, whose members
    are exactly `tag_name` and `name` the tag, `draft` false and the body file, with no `target_commitish`, and whose
    body is `message` as the tool reads a tag's message (outer whitespace at its end removed)."""
    assert forge.operations() == [OP_RUNS, OP_RELEASES, OP_CREATE], forge.operations()
    create = forge.calls_of(operation=OP_CREATE)[0]
    assert not any(MEMBER_TARGET in part for part in create.arguments), f"a target_commitish: {create.arguments}"
    members = members_of(arguments=create.arguments)
    assert set(members) == CREATE_MEMBERS, f"the create call's members: {sorted(members)}"
    assert members[(OPTION_RAW_FIELD, MEMBER_TAG_NAME)] == RELEASE_TAG, create.arguments
    assert members[(OPTION_RAW_FIELD, MEMBER_NAME)] == RELEASE_TAG, create.arguments
    assert members[(OPTION_FIELD, MEMBER_DRAFT)] == JSON_FALSE, create.arguments
    assert body_text(call=create) == message.rstrip(), "the release body is not the tag's message"


def publish(*, tool: ModuleType, world: ReleaseWorld, forge: FakeForge, tag: str = RELEASE_TAG) -> Any:
    return tool.publish_release(root=world.clone(), tag=tag, trunk=TRUNK, forge=forge, git_options=())


def published_url(*, tool: ModuleType, world: ReleaseWorld, forge: FakeForge) -> Any:
    """`publish` of v2026.01.02 in a row that expects it to pass: a refusal or a failed step of the tool becomes an
    AssertionError naming its class and its reasons, so the row fails on its own expectation."""
    failures = (tool.ReleaseError, tool.framework_update_issue.UpdateIssueError)
    try:
        return publish(tool=tool, world=world, forge=forge)
    except failures as error:
        raise AssertionError(
            f"publish of {RELEASE_TAG} failed with {type(error).__name__}: {refusal_text(error=error)}"
        ) from error


# --- The clone's own refs (design D6 step 3) --------------------------------------------------------------------------
PREVIOUS_REF = f"{TAGS_PREFIX}{PREVIOUS_TAG}"
RELEASE_REF = f"{TAGS_PREFIX}{RELEASE_TAG}"
TRUNK_TRACKING_REF = f"refs/remotes/{REMOTE_ORIGIN}/{TRUNK}"
CLONE_BRANCH = "stale-previous"
CLONE_SUBJECT = "Tag the previous release again on a commit of the clone's own"
STALE_MESSAGE_FILE = "stale-previous.txt"
LOCAL_TAG_MESSAGE_FILE = "local-only-tag.txt"


def ref_object(*, world: ReleaseWorld, repository: Path, ref: str) -> str:
    """The object `ref` names in `repository`, the bare origin or a clone."""
    return world.git(cwd=repository, args=["rev-parse", "--verify", ref])


def contract_at(*, world: ReleaseWorld, repository: Path, ref: str) -> str:
    """The text of `src/hooks/CONTRACT_VERSION` at `ref` in `repository`, its outer whitespace removed."""
    return world.git(cwd=repository, args=["show", f"{ref}:{CONTRACT_PATH}"])


def tag_listing(*, world: ReleaseWorld) -> str:
    """`git ls-remote --tags` of origin: every tag it lists, with its object and its peeled commit."""
    return world.git(cwd=world.base, args=["ls-remote", "--tags", world.origin.as_posix()])


def clone_contract_commit(*, world: ReleaseWorld, clone: Path) -> str:
    """A commit on a branch of the clone alone, started at the seed, whose `src/hooks/CONTRACT_VERSION` holds `2`;
    the clone's checkout is on `main` again afterwards, and origin never receives the commit."""
    world.git(cwd=clone, args=["checkout", "-q", "-b", CLONE_BRANCH, world.seed])
    write_bytes(path=clone / CONTRACT_PATH, data=CONTRACT_TWO)
    world.git(cwd=clone, args=["add", "-A"])
    world.git(cwd=clone, args=["commit", "-q", "-m", CLONE_SUBJECT])
    commit = world.git(cwd=clone, args=["rev-parse", "HEAD"])
    world.git(cwd=clone, args=["checkout", "-q", TRUNK])
    return commit


def tag_in_clone(*, world: ReleaseWorld, clone: Path, name: str, commit: str, message: str, message_file: str) -> None:
    """The annotated tag `name` on `commit` in the clone alone, replacing any tag of that name there, its message kept
    verbatim; origin never receives it."""
    path = world.messages / message_file
    write_bytes(path=path, data=message.encode(encoding=TEXT_ENCODING))
    world.git(cwd=clone, args=["tag", "-f", "-a", "--cleanup=verbatim", "-F", path.as_posix(), name, commit])


# --- AC-1.2: the tag's name (design D4, D6 step 1) --------------------------------------------------------------------


# The first example loads the tool and the modules it imports; a deadline would time that one-time cost against the
# later examples and report it as unreliable timing, which is not what the property states.
@settings(deadline=None)
@given(name=TAG_NAMES)
def test_check_tag_name_refuses_exactly_what_release_tag_key_refuses(name: str) -> None:
    """AC-1.2 (property; design D4): for any text, `check_tag_name` raises `RefusedTagNameError` exactly when
    `framework_update_check.release_tag_key` answers None, and answers None otherwise."""
    with pytest.MonkeyPatch.context() as patch:
        tool = load_tool(monkeypatch=patch)
        if tool.framework_update_check.release_tag_key(tag=name) is None:
            with pytest.raises(expected_exception=tool.RefusedTagNameError):
                tool.check_tag_name(tag=name)
        else:
            assert tool.check_tag_name(tag=name) is None, f"check_tag_name answered for the release tag {name!r}"


def test_publish_of_a_misnamed_tag_runs_no_git_and_no_forge_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.2 (design D6 step 1): `publish_release` of `v2026.1.3` raises `RefusedTagNameError` before any child
    process starts and before any forge call."""
    tool = load_tool(monkeypatch=monkeypatch)
    root = tmp_path / EMPTY_DIR_NAME
    root.mkdir()
    forge = FakeForge(answers={})
    with recording_processes() as processes:
        with pytest.raises(expected_exception=tool.RefusedTagNameError):
            tool.publish_release(root=root, tag=MISNAMED_TAG, trunk=TRUNK, forge=forge, git_options=())
    assert processes.argvs == [], f"a misnamed tag ran child processes: {processes.argvs}"
    assert forge.calls == [], f"a misnamed tag reached the forge: {forge.operations()}"


# --- AC-1.3: on the trunk (design D6 step 6) --------------------------------------------------------------------------


@dataclass(frozen=True)
class AncestryCase:
    """The commit the tag is on, and whether `merge-base --is-ancestor` places it on the trunk."""

    commit: str
    on_trunk: bool


ANCESTRY_CASES = (
    pytest.param(AncestryCase(commit=COMMIT_OFF_TRUNK, on_trunk=False), id="off-the-trunk"),
    pytest.param(AncestryCase(commit=COMMIT_TIP, on_trunk=True), id="the-trunk-tip"),
    pytest.param(AncestryCase(commit=COMMIT_MIDDLE, on_trunk=True), id="an-ancestor-of-the-tip"),
)


def ancestry_commit(*, world: ReleaseWorld, history: History, name: str) -> str:
    if name == COMMIT_OFF_TRUNK:
        return world.off_trunk_commit()
    return history.tip if name == COMMIT_TIP else history.middle


@pytest.mark.parametrize(argnames="case", argvalues=ANCESTRY_CASES)
def test_publish_requires_the_tagged_commit_on_the_trunk(
    case: AncestryCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.3 (design D6 step 6): a tag on a commit off `main` raises `RefusedNotOnTrunkError` with no forge call (every
    git read comes before any forge read); a tag on the tip of `main`, or on an ancestor of it, is published."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    history = world.standard_history()
    commit = ancestry_commit(world=world, history=history, name=case.commit)
    world.tag(name=RELEASE_TAG, commit=commit, message=RELEASE_MESSAGE)
    forge = FakeForge(answers=success_answers(commit=commit))
    if case.on_trunk:
        assert publish(tool=tool, world=world, forge=forge) == HTML_URL
        assert_published_once(forge=forge, message=RELEASE_MESSAGE)
        return
    with pytest.raises(expected_exception=tool.RefusedNotOnTrunkError):
        publish(tool=tool, world=world, forge=forge)
    assert forge.calls == [], f"a tag off the trunk reached the forge: {forge.operations()}"


def test_publish_checks_ancestry_against_origins_trunk_not_a_stale_tracking_ref(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.3 (design D6 steps 3 and 6; verifier finding F2): the clone is made while origin's `main` holds the seed
    alone, so its `refs/remotes/origin/main` stays at the seed; origin's `main` then gains two commits and
    v2026.01.02 tags its new tip. The forced fetch `+refs/heads/main:refs/remotes/origin/main` brings that ref to
    origin's tip, so the ancestry check reads origin's trunk and the tag is published; checked against the stale ref,
    the tip would be off the trunk and refused."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    clone = world.clone()
    history = world.standard_history()
    world.tag(name=RELEASE_TAG, commit=history.tip, message=RELEASE_MESSAGE)
    stale = ref_object(world=world, repository=clone, ref=TRUNK_TRACKING_REF)
    assert stale == world.seed, f"the clone's {TRUNK_TRACKING_REF} is {stale}, not the stale seed {world.seed}"
    forge = FakeForge(answers=success_answers(commit=history.tip))
    assert published_url(tool=tool, world=world, forge=forge) == HTML_URL
    assert_published_once(forge=forge, message=RELEASE_MESSAGE)
    fetched = ref_object(world=world, repository=clone, ref=TRUNK_TRACKING_REF)
    assert fetched == history.tip, f"the clone's {TRUNK_TRACKING_REF} is {fetched}, not origin's tip {history.tip}"


# --- AC-1.4: the trunk CI (design D6 step 7) --------------------------------------------------------------------------


@dataclass(frozen=True)
class RunSpec:
    run_id: int
    status: str
    conclusion: Optional[str]


@dataclass(frozen=True)
class TrunkCiCase:
    """The runs the listing answers, whether the tag is published, and what a refusal names."""

    runs: Tuple[RunSpec, ...]
    published: bool
    named: Tuple[str, ...]


FAILURE_RUN = RunSpec(run_id=FAILURE_RUN_ID, status=STATUS_COMPLETED, conclusion=CONCLUSION_FAILURE)
IN_PROGRESS_RUN = RunSpec(run_id=IN_PROGRESS_RUN_ID, status=STATUS_IN_PROGRESS, conclusion=None)
SUCCESS_RUN = RunSpec(run_id=SUCCESS_RUN_ID, status=STATUS_COMPLETED, conclusion=CONCLUSION_SUCCESS)
TRUNK_CI_CASES = (
    pytest.param(TrunkCiCase(runs=(), published=False, named=()), id="no-run"),
    pytest.param(
        TrunkCiCase(
            runs=(FAILURE_RUN,), published=False, named=(f"{FAILURE_RUN_ID}", STATUS_COMPLETED, CONCLUSION_FAILURE)
        ),
        id="only-a-failure",
    ),
    pytest.param(
        TrunkCiCase(runs=(IN_PROGRESS_RUN,), published=False, named=(f"{IN_PROGRESS_RUN_ID}", STATUS_IN_PROGRESS)),
        id="only-in-progress",
    ),
    pytest.param(
        TrunkCiCase(runs=(FAILURE_RUN, SUCCESS_RUN), published=True, named=()), id="a-success-beside-a-failure"
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=TRUNK_CI_CASES)
def test_publish_requires_a_successful_trunk_ci_run(
    case: TrunkCiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-1.4 (design D6 step 7): no listed run, only a failed one or only one in progress raises
    `RefusedTrunkCiError` naming each listed run's id and status (a failure its conclusion too), with no releases
    listing and no create call; a success beside a failure is published. The one runs call is D6 step 7's:
    `ci.yml`, the tagged commit, `push`, the trunk."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    history = world.standard_history()
    world.tag(name=RELEASE_TAG, commit=history.tip, message=RELEASE_MESSAGE)
    runs = [
        run_document(run_id=run.run_id, status=run.status, conclusion=run.conclusion, commit=history.tip)
        for run in case.runs
    ]
    forge = FakeForge(answers=forge_answers(runs=runs, releases=[PREVIOUS_RELEASE]))
    if case.published:
        assert publish(tool=tool, world=world, forge=forge) == HTML_URL
        assert_published_once(forge=forge, message=RELEASE_MESSAGE)
    else:
        with pytest.raises(expected_exception=tool.RefusedTrunkCiError) as caught:
            publish(tool=tool, world=world, forge=forge)
        text = refusal_text(error=caught.value)
        missing = [word for word in case.named if word not in text]
        assert not missing, f"the refusal does not name {missing}: {text}"
        assert forge.operations() == [OP_RUNS], f"a refused trunk CI went on to {forge.operations()}"
    called = [list(call.arguments) for call in forge.calls_of(operation=OP_RUNS)]
    assert called == [runs_arguments(commit=history.tip)], called


# --- AC-2.1, AC-2.2, AC-2.3: one release per tag (design D6 steps 4, 8 to 10) -----------------------------------------


def test_publish_creates_one_release_of_the_existing_tag(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.1 (design D6 step 10): a tag passing every check gets one `repos/create-release` call, `tag_name` and `name`
    the tag, `draft=false`, the body file holding the tag's message, no `target_commitish`; the answer's `html_url` is
    returned, and no ref of `origin` changes."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    history = world.standard_history()
    world.tag(name=RELEASE_TAG, commit=history.tip, message=RELEASE_MESSAGE)
    before = world.listing()
    forge = FakeForge(answers=success_answers(commit=history.tip))
    assert publish(tool=tool, world=world, forge=forge) == HTML_URL
    assert_published_once(forge=forge, message=RELEASE_MESSAGE)
    assert world.listing() == before, "the publish created, moved or deleted a ref of origin"


def test_publish_refuses_a_tag_origin_does_not_list(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.1 (design D6 step 2, "for the existing tag ... create and move no tag"; verifier finding F4): v2026.01.02,
    a release tag's name, is an annotated tag of the clone alone, on the tip of `main`, and origin lists no such tag.
    `publish_release` raises `RefusedTagMissingError` itself, not another refusal, its text naming the tag; the fake
    forge records no call; `git ls-remote --tags` of origin is the same before and after, so no tag was created or
    moved there."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    history = world.standard_history()
    clone = world.clone()
    tag_in_clone(
        world=world,
        clone=clone,
        name=RELEASE_TAG,
        commit=history.tip,
        message=RELEASE_MESSAGE,
        message_file=LOCAL_TAG_MESSAGE_FILE,
    )
    before = tag_listing(world=world)
    assert RELEASE_REF not in before, f"origin lists {RELEASE_REF}: {before}"
    forge = FakeForge(answers=success_answers(commit=history.tip))
    failures = (tool.ReleaseError, tool.framework_update_issue.UpdateIssueError)
    with pytest.raises(expected_exception=failures) as caught:
        publish(tool=tool, world=world, forge=forge)
    text = refusal_text(error=caught.value)
    assert isinstance(caught.value, tool.RefusedTagMissingError), (
        f"a tag origin does not list was refused with {type(caught.value).__name__}, not RefusedTagMissingError: {text}"
    )
    assert RELEASE_TAG in text, f"the refusal does not name {RELEASE_TAG}: {text}"
    assert forge.calls == [], f"a tag origin does not list reached the forge: {forge.operations()}"
    assert tag_listing(world=world) == before, "the refused publish created or moved a tag of origin"


@pytest.mark.parametrize(
    argnames="draft",
    argvalues=(pytest.param(False, id="a-published-release"), pytest.param(True, id="a-draft-release")),
)
def test_publish_refuses_a_tag_that_has_a_release(draft: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.2 (design D6 step 8): a listed release of the tag, published or draft, beside one of another tag, raises
    `RefusedReleaseExistsError` naming its id; no create call, and no ref of `origin` changes."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    history = world.standard_history()
    world.tag(name=RELEASE_TAG, commit=history.tip, message=RELEASE_MESSAGE)
    before = world.listing()
    release_id = DRAFT_RELEASE_ID if draft else PUBLISHED_RELEASE_ID
    existing = release_document(release_id=release_id, tag=RELEASE_TAG, draft=draft)
    success = run_document(
        run_id=SUCCESS_RUN_ID, status=STATUS_COMPLETED, conclusion=CONCLUSION_SUCCESS, commit=history.tip
    )
    forge = FakeForge(answers=forge_answers(runs=[success], releases=[PREVIOUS_RELEASE, existing]))
    with pytest.raises(expected_exception=tool.RefusedReleaseExistsError) as caught:
        publish(tool=tool, world=world, forge=forge)
    assert f"{release_id}" in refusal_text(error=caught.value), refusal_text(error=caught.value)
    assert forge.operations() == [OP_RUNS, OP_RELEASES], f"an existing release went on to {forge.operations()}"
    assert world.listing() == before, "the refused publish changed a ref of origin"


def test_publish_refuses_a_tag_moved_before_the_create_call(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.3 (design D6 step 9): while the forge answers `repos/list-releases`, the tag in `origin` is replaced by a
    new annotated tag on the same commit with another message, pushed with force; the re-read raises
    `RefusedTagMovedError` and no create call follows."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    history = world.standard_history()
    world.tag(name=RELEASE_TAG, commit=history.tip, message=RELEASE_MESSAGE)
    before = world.listing()
    move = functools.partial(world.move_tag, name=RELEASE_TAG, commit=history.tip, message=MOVED_MESSAGE)
    forge = FakeForge(answers=success_answers(commit=history.tip), before={OP_RELEASES: move})
    with pytest.raises(expected_exception=tool.RefusedTagMovedError):
        publish(tool=tool, world=world, forge=forge)
    assert world.listing() != before, "the row's move left the tag as it was"
    assert forge.operations() == [OP_RUNS, OP_RELEASES], f"a moved tag went on to {forge.operations()}"


def test_publish_refuses_a_tag_moved_before_its_fetch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.3 (design D6 step 4): the tag in `origin` moves to another commit of `main` after the listing and before
    the tool's fetch; the fetched tag differs from the listed one, `RefusedTagMovedError` is raised, and no forge call
    is made (step 4 comes before every forge read)."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    history = world.standard_history()
    world.tag(name=RELEASE_TAG, commit=history.tip, message=RELEASE_MESSAGE)
    clone = world.clone()
    move = functools.partial(world.move_tag, name=RELEASE_TAG, commit=history.middle, message=RELEASE_MESSAGE)
    forge = FakeForge(answers=success_answers(commit=history.tip))
    with recording_processes(before_fetch=move) as processes:
        with pytest.raises(expected_exception=tool.RefusedTagMovedError):
            tool.publish_release(root=clone, tag=RELEASE_TAG, trunk=TRUNK, forge=forge, git_options=())
    assert any(GIT_FETCH in argv for argv in processes.argvs), f"the tool ran no git fetch: {processes.argvs}"
    assert forge.calls == [], f"a tag moved before its fetch reached the forge: {forge.operations()}"


# --- AC-3.1: an annotated tag (design D6 step 2) ----------------------------------------------------------------------


def test_publish_refuses_a_lightweight_tag(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.1 (design D6 step 2): a lightweight tag, which the listing gives no peeled line, raises `RefusedNotesError`
    saying it is not an annotated tag, before any forge call."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    history = world.standard_history()
    world.lightweight_tag(name=RELEASE_TAG, commit=history.tip)
    forge = FakeForge(answers=success_answers(commit=history.tip))
    with pytest.raises(expected_exception=tool.RefusedNotesError) as caught:
        publish(tool=tool, world=world, forge=forge)
    assert NOT_ANNOTATED in refusal_text(error=caught.value), refusal_text(error=caught.value)
    assert forge.calls == [], f"a lightweight tag reached the forge: {forge.operations()}"


# --- AC-3.2 to AC-3.6: the notes' shape (design D1) -------------------------------------------------------------------


@dataclass(frozen=True)
class NotesCase:
    """A message that breaks one rule of D1, and the text naming the part broken (`CHANGES_PREFIX`, `OPERATOR_LINE`,
    `CONTRACT_PREFIX` or the word `order`)."""

    message: str
    part: str


NOTES_CASES = (
    pytest.param(
        NotesCase(
            message=notes_text(lines=(TABLE_TITLE, "", *OPERATOR_BLOCK, "", TABLE_CONTRACT)), part=CHANGES_PREFIX
        ),
        id="no-changes-line",
    ),
    pytest.param(
        NotesCase(
            message=notes_text(
                lines=(TABLE_TITLE, "", CHANGES_SINCE_OLDER, *TABLE_ITEMS, "", *OPERATOR_BLOCK, "", TABLE_CONTRACT)
            ),
            part=CHANGES_PREFIX,
        ),
        id="the-wrong-previous-tag",
    ),
    pytest.param(
        NotesCase(
            message=notes_text(
                lines=(TABLE_TITLE, "", *CHANGES_BLOCK, "", *CHANGES_BLOCK, "", *OPERATOR_BLOCK, "", TABLE_CONTRACT)
            ),
            part=CHANGES_PREFIX,
        ),
        id="two-changes-lines",
    ),
    pytest.param(
        NotesCase(message=notes_text(lines=(TABLE_TITLE, "", *CHANGES_BLOCK, "", TABLE_CONTRACT)), part=OPERATOR_LINE),
        id="no-operator-line",
    ),
    pytest.param(
        NotesCase(
            message=notes_text(
                lines=(TABLE_TITLE, "", *CHANGES_BLOCK, "", *OPERATOR_BLOCK, "", *OPERATOR_BLOCK, "", TABLE_CONTRACT)
            ),
            part=OPERATOR_LINE,
        ),
        id="two-operator-lines",
    ),
    pytest.param(
        NotesCase(
            message=notes_text(lines=(TABLE_TITLE, "", *CHANGES_BLOCK, "", *OPERATOR_BLOCK)), part=CONTRACT_PREFIX
        ),
        id="no-contract-line",
    ),
    pytest.param(NotesCase(message=WRONG_CONTRACT_NOTES, part=CONTRACT_PREFIX), id="the-wrong-contract-value"),
    pytest.param(
        NotesCase(
            message=notes_text(
                lines=(TABLE_TITLE, "", *CHANGES_BLOCK, "", *OPERATOR_BLOCK, "", TABLE_CONTRACT, TABLE_CONTRACT)
            ),
            part=CONTRACT_PREFIX,
        ),
        id="two-contract-lines",
    ),
    pytest.param(
        NotesCase(
            message=notes_text(lines=(TABLE_TITLE, "", *OPERATOR_BLOCK, "", *CHANGES_BLOCK, "", TABLE_CONTRACT)),
            part=ORDER_WORD,
        ),
        id="the-parts-out-of-order",
    ),
    pytest.param(
        NotesCase(
            message=notes_text(
                lines=(
                    TABLE_TITLE,
                    "",
                    CHANGES_SINCE_PREVIOUS,
                    "",
                    *TABLE_ITEMS,
                    "",
                    *OPERATOR_BLOCK,
                    "",
                    TABLE_CONTRACT,
                )
            ),
            part=CHANGES_PREFIX,
        ),
        id="the-changes-line-not-followed-by-a-list-item",
    ),
    pytest.param(
        NotesCase(
            message=notes_text(
                lines=(
                    TABLE_TITLE,
                    "",
                    *CHANGES_BLOCK,
                    "",
                    OPERATOR_LINE,
                    TABLE_PROSE,
                    TABLE_OPERATOR_ITEM,
                    "",
                    TABLE_CONTRACT,
                )
            ),
            part=OPERATOR_LINE,
        ),
        id="the-operator-line-not-followed-by-a-list-item",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=NOTES_CASES)
def test_check_notes_names_each_broken_part(case: NotesCase, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.2 to AC-3.6 (design D1): a message breaking one rule raises `RefusedNotesError`, a `details` entry and the
    message naming the part broken."""
    tool = load_tool(monkeypatch=monkeypatch)
    with pytest.raises(expected_exception=tool.RefusedNotesError) as caught:
        tool.check_notes(message=case.message, previous=PREVIOUS_TAG, contract=TABLE_CONTRACT)
    details = details_of(error=caught.value)
    assert any(case.part in entry for entry in details), f"no details entry names {case.part!r}: {details}"
    assert case.part in str(caught.value), f"the message does not name {case.part!r}: {caught.value}"


def test_check_notes_accepts_free_lines_around_the_parts(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.2 to AC-3.5 (design D1): a message holding the three lines once each, in order, each of the first two
    followed by a list item, passes whatever its first line and the prose between the parts say."""
    tool = load_tool(monkeypatch=monkeypatch)
    assert tool.check_notes(message=VALID_NOTES, previous=PREVIOUS_TAG, contract=TABLE_CONTRACT) is None


def test_publish_refuses_a_contract_line_git_contradicts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.6 (design D6 step 5, § Correctness Properties): the table's wrong-contract-value message tagged on a commit
    of `main` whose `src/hooks/CONTRACT_VERSION` differs from v2026.01.01's, the forge answering as on the success
    path, raises `RefusedNotesError` naming `Contract:`; no `repos/create-release` call."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    world.standard_history()
    changed = world.commit(subject=CONTRACT_SUBJECT, files={CONTRACT_PATH: CONTRACT_TWO})
    world.push_trunk()
    world.tag(name=RELEASE_TAG, commit=changed, message=WRONG_CONTRACT_NOTES)
    forge = FakeForge(answers=success_answers(commit=changed))
    with pytest.raises(expected_exception=tool.RefusedNotesError) as caught:
        publish(tool=tool, world=world, forge=forge)
    details = details_of(error=caught.value)
    assert any(CONTRACT_PREFIX in entry for entry in details), f"no details entry names {CONTRACT_PREFIX!r}: {details}"
    assert OP_CREATE not in forge.operations(), f"a contradicted contract line was published: {forge.operations()}"


def test_publish_reads_the_contract_against_origins_previous_tag_not_a_stale_local_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.4 (design D6 steps 3 and 5; verifier finding F1): the clone's own v2026.01.01 is an annotated tag on a
    commit origin never received, whose `src/hooks/CONTRACT_VERSION` holds `2` where origin's v2026.01.01 holds `1`.
    v2026.01.02 on the tip of `main` (contract `1`) says `Contract: unchanged since v2026.01.01`, the line origin's
    previous tag gives. The forced fetch of the previous tag makes the clone's copy origin's, so the contract line is
    computed against origin's tag and the tag is published; computed against the stale copy it would read `changed`
    and the notes would be refused."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    history = world.standard_history()
    world.tag(name=RELEASE_TAG, commit=history.tip, message=RELEASE_MESSAGE)
    clone = world.clone()
    tag_in_clone(
        world=world,
        clone=clone,
        name=PREVIOUS_TAG,
        commit=clone_contract_commit(world=world, clone=clone),
        message=PREVIOUS_MESSAGE,
        message_file=STALE_MESSAGE_FILE,
    )
    stale_contract = contract_at(world=world, repository=clone, ref=PREVIOUS_REF)
    origin_contract = contract_at(world=world, repository=world.origin, ref=PREVIOUS_REF)
    assert stale_contract != origin_contract, f"the clone's {PREVIOUS_TAG} names origin's contract {origin_contract!r}"
    forge = FakeForge(answers=success_answers(commit=history.tip))
    assert published_url(tool=tool, world=world, forge=forge) == HTML_URL
    assert_published_once(forge=forge, message=RELEASE_MESSAGE)
    fetched = ref_object(world=world, repository=clone, ref=PREVIOUS_REF)
    assert fetched == ref_object(world=world, repository=world.origin, ref=PREVIOUS_REF), (
        f"publish left the clone's own {PREVIOUS_TAG} ({fetched}) in place of origin's"
    )


# --- The draft (design D5) --------------------------------------------------------------------------------------------


def test_draft_names_merges_by_title_and_other_commits_by_subject(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Design D5 step 4 (AC-3.2): on the first-parent history since v2026.01.01, oldest first, a merge of a pull
    request is `- <its body's first line> (#<n>)`, a direct commit `- <its subject>`, and a merge with a blank body
    `- <its subject>`; the second parents' commits are not listed; the draft is D5 step 6's text."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    tip = world.merge_history()
    draft = tool.draft_notes(root=world.clone(), tag=RELEASE_TAG, commit=tip, git_options=())
    assert draft == MERGE_DRAFT


def test_draft_of_an_empty_range_names_no_change(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Design D5 step 4: the draft of v2026.01.02 at the commit of v2026.01.01 lists `- none` as its one change."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    draft = tool.draft_notes(root=world.clone(), tag=RELEASE_TAG, commit=world.seed, git_options=())
    assert draft == EMPTY_DRAFT


def test_a_draft_tagged_unedited_publishes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Design D5 (AC-3.2 to AC-3.5): the draft of v2026.01.02 at the tip of `main`, tagged unedited on it, passes every
    check and is published with the draft, without its final line end, as the release body."""
    tool = load_tool(monkeypatch=monkeypatch)
    world = ReleaseWorld(base=tmp_path)
    history = world.standard_history()
    draft = tool.draft_notes(root=world.clone(), tag=RELEASE_TAG, commit=history.tip, git_options=())
    world.tag(name=RELEASE_TAG, commit=history.tip, message=draft)
    forge = FakeForge(answers=success_answers(commit=history.tip))
    assert publish(tool=tool, world=world, forge=forge) == HTML_URL
    assert_published_once(forge=forge, message=draft)


def test_main_notes_writes_the_draft_as_utf8_bytes(monkeypatch: pytest.MonkeyPatch) -> None:
    """Design D4 `notes`: `main` with `draft_notes` replaced writes that draft's UTF-8 bytes, line feeds unchanged, to
    the byte buffer under a `cp1252` text stream with CR LF line ends, the stream Windows Python gives a redirect."""
    tool = load_tool(monkeypatch=monkeypatch)
    calls: List[Dict[str, object]] = []

    def replaced_draft_notes(**arguments: object) -> str:
        calls.append(dict(arguments))
        return DASH_DRAFT

    monkeypatch.setattr(target=tool, name=NAME_DRAFT_NOTES, value=replaced_draft_notes)
    buffer = io.BytesIO()
    stream = io.TextIOWrapper(buffer=buffer, encoding=WINDOWS_ENCODING, newline=WINDOWS_NEWLINE)
    monkeypatch.setattr(target=sys, name=ATTRIBUTE_STDOUT, value=stream)
    status = tool.main(argv=[CMD_NOTES, OPTION_TAG.format(tag=RELEASE_TAG), OPTION_COMMIT.format(commit=NOTES_COMMIT)])
    stream.flush()
    assert status == EXIT_DONE, f"notes exited {status!r}"
    assert buffer.getvalue() == DASH_DRAFT.encode(encoding=TEXT_ENCODING), buffer.getvalue()
    assert len(calls) == 1, calls
    assert calls[0].get(ARGUMENT_TAG) == RELEASE_TAG, calls
    assert calls[0].get(ARGUMENT_COMMIT) == NOTES_COMMIT, calls


# --- The token (design D8) --------------------------------------------------------------------------------------------


class BodyFailure(Exception):
    """The failure a row raises inside `token_file`'s body."""


def assert_token_unseen(*, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]) -> None:
    """Design D8: the token reaches no output and no log record."""
    captured = capsys.readouterr()
    for where, text in (("standard output", captured.out), ("standard error", captured.err), ("the log", caplog.text)):
        assert FAKE_TOKEN not in text, f"the token appears in {where}"


def test_token_file_writes_the_token_owner_only_and_removes_it(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Design D8: inside `token_file`, `credentials/github-pat.txt` under the root holds the token as its one line,
    owner-only where the platform has permission bits; it is gone once the body returns."""
    tool = load_tool(monkeypatch=monkeypatch)
    caplog.set_level(level=logging.DEBUG)
    credential = tmp_path / CREDENTIAL_FILE
    with tool.token_file(root=tmp_path, token=FAKE_TOKEN):
        assert credential.is_file(), f"{credential} does not exist inside token_file"
        lines = credential.read_bytes().decode(encoding=TEXT_ENCODING).splitlines()
        assert lines == [FAKE_TOKEN], "the token file does not hold the token as its one line"
        if os.name == POSIX:
            assert credential.stat().st_mode & GROUP_AND_OTHER_BITS == 0, oct(credential.stat().st_mode)
    assert not credential.exists(), f"{credential} remains after token_file's body returned"
    assert_token_unseen(caplog=caplog, capsys=capsys)


def test_token_file_removes_the_file_when_its_body_raises(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Design D8: a body that raises leaves no token file, and its exception propagates."""
    tool = load_tool(monkeypatch=monkeypatch)
    caplog.set_level(level=logging.DEBUG)
    credential = tmp_path / CREDENTIAL_FILE
    with pytest.raises(expected_exception=BodyFailure):
        with tool.token_file(root=tmp_path, token=FAKE_TOKEN):
            assert credential.is_file(), f"{credential} does not exist inside token_file"
            raise BodyFailure("the body fails")
    assert not credential.exists(), f"{credential} remains after token_file's body raised"
    assert_token_unseen(caplog=caplog, capsys=capsys)


def test_token_file_refuses_an_existing_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Design D8: an existing `credentials/github-pat.txt` raises `ReleaseStepError` before the body runs, its bytes
    unchanged, the token named nowhere."""
    tool = load_tool(monkeypatch=monkeypatch)
    caplog.set_level(level=logging.DEBUG)
    credential = tmp_path / CREDENTIAL_FILE
    write_bytes(path=credential, data=OPERATOR_CREDENTIAL)
    entered: List[bool] = []
    with pytest.raises(expected_exception=tool.ReleaseStepError) as caught:
        with tool.token_file(root=tmp_path, token=FAKE_TOKEN):
            entered.append(True)
    assert not entered, "token_file ran its body over an existing credential file"
    assert credential.read_bytes() == OPERATOR_CREDENTIAL, "token_file changed the existing credential file"
    assert FAKE_TOKEN not in refusal_text(error=caught.value), "the refusal names the token"
    assert_token_unseen(caplog=caplog, capsys=capsys)


@dataclass(frozen=True)
class TokenFileCall:
    root: object
    token: object


@dataclass(frozen=True)
class PublishCall:
    """The keyword arguments `main` gave `publish_release`, and whether it called it inside `token_file`."""

    arguments: Dict[str, object]
    inside: bool


@dataclass
class PublishRecord:
    token_files: List[TokenFileCall] = field(default_factory=list)
    publishes: List[PublishCall] = field(default_factory=list)
    inside: bool = False


def replace_publish_steps(*, monkeypatch: pytest.MonkeyPatch, tool: ModuleType) -> PublishRecord:
    """`token_file` and `publish_release` replaced through the tool's attributes by recorders; no file is written."""
    record = PublishRecord()

    @contextlib.contextmanager
    def recording_token_file(*, root: Path, token: str) -> Iterator[None]:
        record.token_files.append(TokenFileCall(root=root, token=token))
        record.inside = True
        try:
            yield
        finally:
            record.inside = False

    def recording_publish_release(**arguments: object) -> str:
        record.publishes.append(PublishCall(arguments=dict(arguments), inside=record.inside))
        return HTML_URL

    monkeypatch.setattr(target=tool, name=NAME_TOKEN_FILE, value=recording_token_file)
    monkeypatch.setattr(target=tool, name=NAME_PUBLISH_RELEASE, value=recording_publish_release)
    return record


def give_standard_input(*, monkeypatch: pytest.MonkeyPatch, data: bytes) -> None:
    """`sys.stdin` a UTF-8 text stream over `data`, with its byte buffer."""
    stream = io.TextIOWrapper(buffer=io.BytesIO(initial_bytes=data), encoding=TEXT_ENCODING)
    monkeypatch.setattr(target=sys, name=ATTRIBUTE_STDIN, value=stream)


PUBLISH_ARGV: Tuple[str, ...] = (CMD_PUBLISH, OPTION_TAG.format(tag=RELEASE_TAG), OPTION_TOKEN_STDIN)


@pytest.mark.parametrize(
    argnames="given_input", argvalues=(pytest.param(b"", id="no-input"), pytest.param(b"\n", id="an-empty-line"))
)
def test_main_publish_refuses_an_empty_standard_input(given_input: bytes, monkeypatch: pytest.MonkeyPatch) -> None:
    """Design D8: `publish --token-stdin` whose standard input gives an empty line exits 1 and calls neither
    `token_file` nor `publish_release`."""
    tool = load_tool(monkeypatch=monkeypatch)
    record = replace_publish_steps(monkeypatch=monkeypatch, tool=tool)
    give_standard_input(monkeypatch=monkeypatch, data=given_input)
    status = tool.main(argv=list(PUBLISH_ARGV))
    assert status == EXIT_ERROR, f"an empty token exited {status!r}"
    assert record.token_files == [], record.token_files
    assert record.publishes == [], record.publishes


def test_main_publish_runs_the_release_inside_the_token_file(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    """Design D8: `publish --token-stdin` given a token line runs `publish_release` inside `token_file`, both given
    `main`'s root (the repository holding the tool, D4), `token_file` the token without its line end and
    `publish_release` the tag and the trunk `main`; the token reaches no output and no log record."""
    tool = load_tool(monkeypatch=monkeypatch)
    caplog.set_level(level=logging.DEBUG)
    record = replace_publish_steps(monkeypatch=monkeypatch, tool=tool)
    give_standard_input(monkeypatch=monkeypatch, data=f"{FAKE_TOKEN}{LINE_FEED}".encode(encoding=TEXT_ENCODING))
    status = tool.main(argv=list(PUBLISH_ARGV))
    assert status == EXIT_DONE, f"publish exited {status!r}"
    assert len(record.token_files) == 1, record.token_files
    assert Path(str(record.token_files[0].root)).resolve() == ROOT.resolve(), record.token_files
    assert record.token_files[0].token == FAKE_TOKEN, "token_file was not given the token line without its line end"
    assert len(record.publishes) == 1, record.publishes
    published = record.publishes[0]
    assert published.inside, "publish_release ran outside token_file"
    assert Path(str(published.arguments.get(ARGUMENT_ROOT))).resolve() == ROOT.resolve(), published.arguments
    assert published.arguments.get(ARGUMENT_TAG) == RELEASE_TAG, published.arguments
    assert published.arguments.get(ARGUMENT_TRUNK) == TRUNK, published.arguments
    assert_token_unseen(caplog=caplog, capsys=capsys)


# --- The command line's exit status (design D4) -----------------------------------------------------------------------
#: The forge test marker: an interpreter option a wrapper the tool starts inherits (`framework_update_issue`
#: `WrapperRunner.argv`), under which the wrapper refuses an origin that is no `sff-test-*` repository before it sends
#: anything (`src/payload/scripts/github_wrapper.py`).
INTERPRETER_OPTION = "-X"
TEST_MARKER = "sff_test_marker"
TAG_OPTION_NAME = "--tag"
TRACEBACK_MARK = "Traceback"
ELSEWHERE_DIR_NAME = "elsewhere"


@dataclass(frozen=True)
class CommandLineCase:
    """The tool's arguments, the exit status the run must end with, and a text its standard error must hold."""

    arguments: Tuple[str, ...]
    status: int
    named: str


COMMAND_LINE_CASES = (
    pytest.param(
        CommandLineCase(
            arguments=(CMD_PUBLISH, OPTION_TAG.format(tag=MISNAMED_TAG)), status=EXIT_ERROR, named=MISNAMED_TAG
        ),
        id="a-refused-publish-exits-1",
    ),
    pytest.param(
        CommandLineCase(arguments=(CMD_PUBLISH,), status=EXIT_USAGE, named=TAG_OPTION_NAME), id="a-usage-error-exits-2"
    ),
)


def run_tool(*, cwd: Path, arguments: Sequence[str]) -> subprocess.CompletedProcess[str]:
    """`python -X sff_test_marker scripts/framework_release.py <arguments>` as a child of `sys.executable`, from `cwd`,
    a list argv and no shell, standard input closed, both streams captured, bounded; every `GIT_` variable dropped."""
    return REAL_RUN(
        args=[sys.executable, INTERPRETER_OPTION, TEST_MARKER, str(SCRIPT), *arguments],
        cwd=str(cwd),
        env=environment_without_git_variables(),
        capture_output=True,
        encoding=TEXT_ENCODING,
        errors=DECODE_ERRORS,
        stdin=subprocess.DEVNULL,
        timeout=CHILD_TIMEOUT_SECONDS,
        check=False,
    )


@pytest.mark.parametrize(argnames="case", argvalues=COMMAND_LINE_CASES)
def test_the_command_line_fails_the_release_step_with_its_exit_status(case: CommandLineCase, tmp_path: Path) -> None:
    """AC-1.2 ("the release step SHALL fail"; design D4 "Exit 1: refused or failed", "Exit 2: usage"; verifier
    finding F3): `python scripts/framework_release.py`, the release workflow's command, run as a child of
    `sys.executable` from a directory under `tmp_path`: `publish --tag=v2026.1.3` exits 1, its refusal naming the
    tag on standard error with no traceback; `publish` without `--tag` exits 2, argparse naming `--tag`; neither
    writes to standard output.

    Neither run can reach a forge or the network, and neither needs a credential: the name check refuses before any
    git or forge call (the misnamed-tag row shows that `publish_release` starts no child process for it), and argparse
    refuses before any command runs. No `--token-stdin` is given, so no token file is written, and the child carries
    the test marker, under which a wrapper it started would refuse this repository's origin before sending anything."""
    assert SCRIPT.is_file(), MISSING_SCRIPT
    elsewhere = tmp_path / ELSEWHERE_DIR_NAME
    elsewhere.mkdir()
    completed = run_tool(cwd=elsewhere, arguments=case.arguments)
    streams = f"--- stdout\n{completed.stdout}\n--- stderr\n{completed.stderr}"
    assert completed.returncode == case.status, (
        f"{' '.join(case.arguments)} exited {completed.returncode}, not {case.status}\n{streams}"
    )
    assert case.named in completed.stderr, f"standard error does not name {case.named!r}\n{streams}"
    assert TRACEBACK_MARK not in completed.stderr, f"{' '.join(case.arguments)} printed a traceback\n{streams}"
    assert completed.stdout == "", f"{' '.join(case.arguments)} wrote to standard output\n{streams}"


# --- The imports (design D4) ------------------------------------------------------------------------------------------


def test_the_tool_imports_the_product_update_scripts(monkeypatch: pytest.MonkeyPatch) -> None:
    """Design D4: loaded with the installed `scripts/` first on `sys.path`, as `python scripts/framework_release.py`
    has it, the tool's `framework_update_issue` and `framework_update_check` are the product files under
    `src/payload/scripts/`, never the installed copies beside the tool."""
    tool = load_tool(monkeypatch=monkeypatch)
    for module, product in (
        (tool.framework_update_issue, PRODUCT_UPDATE_ISSUE),
        (tool.framework_update_check, PRODUCT_UPDATE_CHECK),
    ):
        loaded = Path(str(module.__file__)).resolve()
        assert loaded == product.resolve(), f"the tool imported {loaded}, not the product file {product}"
