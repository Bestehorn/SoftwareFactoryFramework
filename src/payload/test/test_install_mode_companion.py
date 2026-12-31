"""Tests for ``companion show`` and ``companion commit`` of scripts/install_mode.py (issue #174, design D5, D7 and D8):
the **show** and **commit** rows of design § Testing strategy, for AC-1.3, AC-2.3, AC-3.1, AC-4.1, AC-4.2 and UB-2.

Loading: every row loads ``src/payload/scripts/install_mode.py`` by path inside the test function, under a name of its
own that ``sys.modules`` holds until the test ends, as ``test_install_mode.py`` ``load_by_path`` does; that function
and ``run_main`` are copied here, never imported by module name. A name this change adds is read only after an
``assert hasattr``. ``framework_settings.py`` (for ``write_root_record``, whose keywords are asserted with
``inspect.signature``) and ``suite_semaphore.py`` (for the held lock) are loaded by path too, unregistered. Before the
``companion`` command exists every command row exits with argparse's usage status, 2, and fails on its exit status.

Seams: ``main(argv=...)`` runs one command in-process from the working directory; its standard output and standard
error are captured with ``contextlib.redirect_stdout`` and ``contextlib.redirect_stderr``, and what it logs is read
through ``caplog``, so a problem is found on standard error or in the log. The held-lock row sets the module attribute
``LOCK_WAIT_SECONDS``, the bounded wait of design D5, to one second.

The world: under ``tmp_path``, the bare ``target-origin.git`` and the target clone ``target`` whose ``main`` is pushed
to it; the bare ``companion-origin.git`` and the companion checkout ``target-companion`` beside the target, whose first
commit, pushed to its ``main``, holds design D6 step 4's ``.gitignore`` and ``.gitattributes`` (the ``merge=union``
lines of Part 9 of ``prompts/setup-claude.txt``), the map, the lessons, the ledger, a ``docs/archive/`` file,
``config/framework.json``, ``config/delivery.json`` and another spec, every file written by the fixture; the clone is
bound to the companion by ``framework_settings.write_root_record(start=<target>, root=<companion>)``. A teammate is a
second checkout of ``companion-origin.git`` that commits and pushes.

Git: every git call of a fixture runs ``-C`` its own temporary repository with the options of
``test_framework_update_check_e2e.py`` ``UpdateProject.identity`` (hooks off through an empty directory, a fixed
user, no signing, no line-end conversion, ``main``), bounded, its environment without any ``GIT_`` variable. The
script's git keeps the host's configuration, so each companion checkout gets ``user.name``, ``user.email``,
``commit.gpgSign false`` and ``core.hooksPath`` naming the empty directory by ``git config``, as
``test_framework_update_issue.py`` ``World.configure_identity`` configures its project clone. What a row reads after
the script's git ran is read from git's objects and index (``git show <commit>:<path>``, ``git show :<path>``), never
from a working tree the script's git may have written with the host's line-end conversion.

The expected values are this module's literals and what the fixture's git reports: the members of design D8's
``target.json`` (``target``, ``ref``, ``commit``), the exit statuses of design D5 (``EXIT_NOT_PUSHED`` 3 and
``EXIT_NOT_BOUND`` 10 are this module's own constants), and design D5's output lines, ``committed <commit>`` naming the
full commit name and ``pushed <branch>``.

Run: ``python scripts/run_tests.py src/payload/test/test_install_mode_companion.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import contextlib
import importlib.util
import inspect
import io
import itertools
import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
SCRIPT = SCRIPTS_DIR / "install_mode.py"
SETTINGS_SCRIPT = SCRIPTS_DIR / "framework_settings.py"
SEMAPHORE_SCRIPT = SCRIPTS_DIR / "suite_semaphore.py"
MISSING_FILE = "{path} is not a file"
LOADED_NAME_PREFIX = "install_mode_companion_under_test_"
SETTINGS_NAME_PREFIX = "framework_settings_companion_under_test_"
SEMAPHORE_NAME_PREFIX = "suite_semaphore_companion_under_test_"
_LOAD_COUNT = itertools.count()

# --- Bounds, encodings and the children -----------------------------------------------------------------------------
CHILD_TIMEOUT_SECONDS = 120
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
NO_OUTPUT = ""
JSON_INDENT = 2
COMMAND_FLAG = "-c"
DIRECTORY_FLAG = "-C"
GIT_VARIABLE_PREFIX = "GIT_"

# --- The script's exit statuses (design D5) -------------------------------------------------------------------------
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_NOT_PUSHED = 3
EXIT_NOT_BOUND = 10

# --- The names this module reads, each only after an `assert hasattr` -----------------------------------------------
NAME_MAIN = "main"
#: Design D5's bounded wait for `companion.lock`, in seconds, read by the script when it waits.
NAME_LOCK_WAIT = "LOCK_WAIT_SECONDS"
SHORT_LOCK_WAIT_SECONDS = 1.0
#: Issue #174 design D3 (task 1.4): the record writer and its keywords.
NAME_WRITE_ROOT_RECORD = "write_root_record"
WRITER_KEYWORDS = ("start", "root")
NAME_TRY_LOCK = "try_lock"
NAME_UNLOCK = "unlock"

# --- The command line (design D5) -----------------------------------------------------------------------------------
CMD_COMPANION = "companion"
CMD_SHOW = "show"
CMD_COMMIT = "commit"
OPTION_MESSAGE_FILE = "--message-file"
OPTION_SPEC = "--spec"
OPTION_TARGET = "--target"
WORD_COMMITTED = "committed"
WORD_PUSHED = "pushed"
WORD_MERGE = "merge"

# --- The records and files (design D3, D5, D6 step 4, D7 and D8) ----------------------------------------------------
ROOT_RECORD_FILENAME = "framework-root.json"
ROOT_MEMBER = "root"
LOCK_FILENAME = "companion.lock"
LOCK_FILE_MODE = 0o600
TARGET_RECORD_FILENAME = "target.json"
FIELD_TARGET = "target"
FIELD_REF = "ref"
FIELD_COMMIT = "commit"
FIELD_UPDATE = "update"
FIELD_MODE = "mode"
FIELD_HOST = "host"
HEADS_PREFIX = "refs/heads/"
SPECS_DIR = ".claude/specs"
SPEC_SLUG = "issue-1-a"
OTHER_SPEC_SLUG = "issue-9-other"
SPEC_FILENAME = "requirements.md"
MAP = "docs/forLLMConsumption.md"
LESSONS = "docs/lessons-learned.md"
LEDGER = "docs/findings-ledger.md"
ARCHIVE_KEPT = "docs/archive/findings-ledger-2026-10.md"
ARCHIVE_NEW = "docs/archive/findings-ledger-2026-11.md"
PROJECT_SETTINGS = "config/framework.json"
DELIVERY_SETTINGS = "config/delivery.json"
GITIGNORE = ".gitignore"
GITATTRIBUTES = ".gitattributes"
README = "README.md"
WORK_FILE = "src/feature.py"
#: A path outside every path `companion commit` commits, staged by another session of the clone.
STAGED_ELSEWHERE = "notes/staged-by-another-session.md"

# --- The directories of one world -----------------------------------------------------------------------------------
HOOKS_DIR_NAME = "no-hooks"
TARGET_ORIGIN_DIR_NAME = "target-origin.git"
TARGET_DIR_NAME = "target"
COMPANION_ORIGIN_DIR_NAME = "companion-origin.git"
COMPANION_DIR_NAME = "target-companion"
TEAMMATE_DIR_NAME = "teammate-companion"
OTHER_CLONE_DIR_NAME = "target-b"
LINKED_DIR_NAME = "linked-worktree"
DETACHED_DIR_NAME = "detached-worktree"
MESSAGES_DIR_NAME = "messages"
MESSAGE_FILENAME = "commit-message.txt"
MISSING_COMPANION_DIR_NAME = "no-such-companion"
FEATURE_BRANCH = "issue-1-a"

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: this module's fixtures and the script need it"
GIT_SUCCESS = 0
GIT_MERGE_CONFLICT = 1
TRUNK_BRANCH = "main"
REMOTE_ORIGIN = "origin"
#: Design D5: the merge standard error names after a stopped merge.
MERGE_TO_RESOLVE = f"merge --no-edit refs/remotes/{REMOTE_ORIGIN}/{TRUNK_BRANCH}"

# --- Contents -------------------------------------------------------------------------------------------------------
#: Design D6 step 4: the companion's `.gitignore`.
GITIGNORE_LINES = (
    "/credentials/",
    "/config/framework.local.json",
    "/.claude/agent-state/",
    "/.claude/worktrees/",
    "/venv/",
    "/tmp/",
    "/reports/",
    "__pycache__/",
    "*.py[cod]",
)
#: Design D6 step 4: Part 9's `merge=union` lines, as `.gitattributes`.
GITATTRIBUTES_LINES = (
    "docs/findings-ledger.md merge=union",
    "docs/lessons-learned.md merge=union",
    "docs/archive/*.md merge=union",
)
README_TEXT = "# The target\n"
WORK_TEXT = "VALUE = 1\n"
MAP_HEADING = "# Project map\n\n"
MAP_TEXT = f"{MAP_HEADING}The first text of the map.\n"
MAP_CHANGED = f"{MAP_HEADING}The text of the map this session wrote.\n"
MAP_TEAMMATE = f"{MAP_HEADING}The text of the map the teammate wrote.\n"
MAP_RESOLVED = f"{MAP_HEADING}The text of the map the merge resolves to.\n"
LESSONS_TEXT = "# Lessons learned\n"
LESSONS_CHANGED = f"{LESSONS_TEXT}\n## 2026-12-31 — a lesson of this session\n"
LESSONS_TEAMMATE = f"{LESSONS_TEXT}\n## 2026-12-30 — a lesson of the teammate\n"
LEDGER_TEXT = "# Findings ledger\n\n| Date | Subject | Finding |\n|---|---|---|\n"
OUR_ROW = "| 2026-12-31 | companion | a row of this session |"
THEIR_ROW = "| 2026-12-30 | companion | a row of the teammate |"
LEDGER_OURS = f"{LEDGER_TEXT}{OUR_ROW}\n"
LEDGER_THEIRS = f"{LEDGER_TEXT}{THEIR_ROW}\n"
ARCHIVE_TEXT = "# Archived rows of October\n"
ARCHIVE_NEW_TEXT = "# Archived rows of November\n"
SPEC_TEXT = "# Requirements of issue-1-a\n"
SPEC_CHANGED = f"{SPEC_TEXT}\nA requirement this session changed.\n"
OTHER_SPEC_TEXT = "# Another session's spec\n"
OTHER_SPEC_CHANGED = f"{OTHER_SPEC_TEXT}\nA line another session wrote.\n"
STAGED_TEXT = "# A file another session staged\n"
MESSAGE_TEXT = "Hold the spec of issue-1-a"
NOT_A_RECORD = b"not a root record\n"

# --- The origin URLs of the target (design D8) ----------------------------------------------------------------------
HOST_PATH = "example.invalid/team/target.git"
SCP_PATH = "example.invalid:team/target.git"
#: User information of an http(s) URL: a user and a password, the form a token takes in a clone URL.
USER_INFORMATION = "someone:not-a-token"
SSH_USER = "git"
#: The URL `git remote get-url origin` prints, and the `target` design D8 records for it.
URL_CASES: Tuple[Tuple[str, str, str], ...] = (
    (f"https://{USER_INFORMATION}@{HOST_PATH}", f"https://{HOST_PATH}", "https-user-and-password"),
    (f"ssh://{SSH_USER}@{HOST_PATH}", f"ssh://{HOST_PATH}", "ssh-user"),
    (f"{SSH_USER}@{SCP_PATH}", SCP_PATH, "scp-like-user"),
)

# --- The places and the refusals ------------------------------------------------------------------------------------
PLACE_MAIN = "main-checkout"
PLACE_LINKED = "linked-worktree"
SHOW_PLACES = (PLACE_MAIN, PLACE_LINKED)
RECORD_MISSING_DIRECTORY = "naming-a-missing-directory"
RECORD_NOT_THE_GRAMMAR = "not-the-record-grammar"
UNUSABLE_RECORDS = (RECORD_MISSING_DIRECTORY, RECORD_NOT_THE_GRAMMAR)
#: Design D7 step 2: a `--spec` that is not one spec directory, the spec directories the companion holds for it (so a
#: slug that names one is refused by its form, not by its absence), and the row's id.
SLUG_REFUSALS: Tuple[Tuple[str, Tuple[str, ...], str], ...] = (
    ("a/b", ("a/b",), "a-slash"),
    ("..", (), "dot-dot"),
    ("_workflow", ("_workflow",), "workflow"),
    ("C:", (), "a-drive"),
    ("absent-spec", (), "a-missing-spec"),
)


# --- Values the test computes itself --------------------------------------------------------------------------------


def encoded(*, text: str) -> bytes:
    return text.encode(encoding=TEXT_ENCODING)


def one_line(*, text: str) -> str:
    return f"{text}{LINE_FEED}"


def lines_text(*, lines: Sequence[str]) -> str:
    return NO_OUTPUT.join(one_line(text=line) for line in lines)


def json_text(*, document: object) -> str:
    """`document` as JSON, indent 2, and a line feed."""
    return one_line(text=json.dumps(obj=document, indent=JSON_INDENT))


def spec_file(*, slug: str) -> str:
    return f"{SPECS_DIR}/{slug}/{SPEC_FILENAME}"


def target_record_file(*, slug: str) -> str:
    return f"{SPECS_DIR}/{slug}/{TARGET_RECORD_FILENAME}"


def committed_and_pushed(*, commit: str) -> str:
    """Design D5's standard output of a commit that was pushed: `committed <commit>`, then `pushed <branch>`."""
    return lines_text(lines=(f"{WORD_COMMITTED} {commit}", f"{WORD_PUSHED} {TRUNK_BRANCH}"))


def committed_only(*, commit: str) -> str:
    """Design D5's standard output of a commit kept and not pushed (exit 3): `committed <commit>` alone."""
    return one_line(text=f"{WORD_COMMITTED} {commit}")


PROJECT_SETTINGS_TEXT = json_text(document={FIELD_UPDATE: {FIELD_MODE: "ask"}})
PROJECT_SETTINGS_CHANGED = json_text(document={FIELD_UPDATE: {FIELD_MODE: "off"}})
DELIVERY_SETTINGS_TEXT = json_text(document={FIELD_HOST: "github"})
DELIVERY_SETTINGS_CHANGED = json_text(document={FIELD_HOST: "gitlab"})
PRIOR_TARGET_RECORD = json_text(
    document={FIELD_TARGET: "an earlier target", FIELD_REF: f"{HEADS_PREFIX}earlier", FIELD_COMMIT: "an earlier commit"}
)
#: The companion's first commit: design D6 step 4's two files, every work product `companion commit` commits, and a
#: spec of another session.
COMPANION_FILES: Mapping[str, str] = {
    GITIGNORE: lines_text(lines=GITIGNORE_LINES),
    GITATTRIBUTES: lines_text(lines=GITATTRIBUTES_LINES),
    MAP: MAP_TEXT,
    LESSONS: LESSONS_TEXT,
    LEDGER: LEDGER_TEXT,
    ARCHIVE_KEPT: ARCHIVE_TEXT,
    PROJECT_SETTINGS: PROJECT_SETTINGS_TEXT,
    DELIVERY_SETTINGS: DELIVERY_SETTINGS_TEXT,
    spec_file(slug=OTHER_SPEC_SLUG): OTHER_SPEC_TEXT,
}
#: The commit row's change of each of the map, the lessons, the ledger, a `docs/archive/` file (a new one),
#: `config/framework.json` and `config/delivery.json`.
MEMORY_CHANGES: Mapping[str, str] = {
    MAP: MAP_CHANGED,
    LESSONS: LESSONS_CHANGED,
    LEDGER: LEDGER_OURS,
    ARCHIVE_NEW: ARCHIVE_NEW_TEXT,
    PROJECT_SETTINGS: PROJECT_SETTINGS_CHANGED,
    DELIVERY_SETTINGS: DELIVERY_SETTINGS_CHANGED,
}


# --- Files and the children -----------------------------------------------------------------------------------------


def write_text(*, path: Path, text: str) -> None:
    """Write `text` as UTF-8 exactly (no newline translation), creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=encoded(text=text))


def write_files(*, root: Path, files: Mapping[str, str]) -> None:
    for relative, text in files.items():
        write_text(path=root / relative, text=text)


def environment_without_git_variables() -> Dict[str, str]:
    """This process's environment without any `GIT_` variable (a `GIT_DIR` set by a hook that runs the suite would
    otherwise point a fixture's git at that hook's repository)."""
    return {name: value for name, value in os.environ.items() if not name.upper().startswith(GIT_VARIABLE_PREFIX)}


def identity_options(*, hooks: Path) -> List[str]:
    """The options of `test_framework_update_check_e2e.py` `UpdateProject.identity`: hooks off, a fixed user, no
    signing of a commit or a tag, no newline conversion, `main`."""
    options = (
        f"core.hooksPath={hooks.as_posix()}",
        "user.name=test",
        "user.email=test@example.invalid",
        "commit.gpgsign=false",
        "tag.gpgsign=false",
        "tag.forceSignAnnotated=false",
        "core.autocrlf=false",
        f"init.defaultBranch={TRUNK_BRANCH}",
    )
    return [part for option in options for part in (COMMAND_FLAG, option)]


def describe(*, completed: subprocess.CompletedProcess[bytes]) -> str:
    out = completed.stdout.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    err = completed.stderr.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    return f"{completed.args}: exit {completed.returncode}\n--- stdout\n{out}\n--- stderr\n{err}"


class Git:
    """The fixture's git: each call `-C` its own repository, with `identity_options`, bounded, no input."""

    def __init__(self, *, hooks: Path) -> None:
        self.hooks = hooks

    def run(self, *, repository: Path, args: Sequence[str]) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            args=[GIT_PROGRAM, DIRECTORY_FLAG, str(repository), *identity_options(hooks=self.hooks), *args],
            cwd=str(repository),
            env=environment_without_git_variables(),
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=CHILD_TIMEOUT_SECONDS,
            check=False,
        )

    def output(self, *, repository: Path, args: Sequence[str]) -> bytes:
        """The standard output of one git command that must succeed; a failure is an assertion that names it."""
        completed = self.run(repository=repository, args=args)
        assert completed.returncode == GIT_SUCCESS, (
            f"the fixture's git failed in {repository}: {describe(completed=completed)}"
        )
        return bytes(completed.stdout)

    def text(self, *, repository: Path, args: Sequence[str]) -> str:
        return self.output(repository=repository, args=args).decode(encoding=TEXT_ENCODING).strip()

    def lines(self, *, repository: Path, args: Sequence[str]) -> List[str]:
        return [line for line in self.text(repository=repository, args=args).splitlines() if line]

    def succeeds(self, *, repository: Path, args: Sequence[str]) -> bool:
        return self.run(repository=repository, args=args).returncode == GIT_SUCCESS


@dataclass(frozen=True)
class Snapshot:
    """The companion's `HEAD` and the branch `companion-origin.git` holds, before a command runs."""

    head: str
    tip: str


class World:
    """One row's repositories under its base directory: the target clone and its bare `origin`, the companion
    checkout beside it and its bare `origin`, the clone bound to the companion."""

    def __init__(self, *, base: Path) -> None:
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        self.base = base.resolve()
        self.hooks = self.base / HOOKS_DIR_NAME
        self.hooks.mkdir(parents=True, exist_ok=True)
        self.git = Git(hooks=self.hooks)
        self.target_origin = self.base / TARGET_ORIGIN_DIR_NAME
        self.target = self.base / TARGET_DIR_NAME
        self.companion_origin = self.base / COMPANION_ORIGIN_DIR_NAME
        self.companion = self.base / COMPANION_DIR_NAME

    # --- Building ---------------------------------------------------------------------------------------------------

    def build(self, *, settings: ModuleType) -> World:
        """The target's one commit pushed to its bare `origin`; the companion's first commit (`COMPANION_FILES`)
        pushed to its own; the clone bound to the companion by `write_root_record`."""
        self._bare(path=self.target_origin)
        self._repository(path=self.target)
        self.commit_in(checkout=self.target, files={README: README_TEXT}, message="the target's own files")
        self._publish(checkout=self.target, origin=self.target_origin)
        self._bare(path=self.companion_origin)
        self._repository(path=self.companion)
        self.configure(checkout=self.companion)
        self.commit_in(checkout=self.companion, files=COMPANION_FILES, message="the companion's first files")
        self._publish(checkout=self.companion, origin=self.companion_origin)
        self.bind(settings=settings, start=self.target)
        return self

    def _bare(self, *, path: Path) -> None:
        path.mkdir(parents=True)
        self.git.text(repository=path, args=["init", "-q", "--bare", "-b", TRUNK_BRANCH])

    def _repository(self, *, path: Path) -> None:
        path.mkdir(parents=True)
        self.git.text(repository=path, args=["init", "-q", "-b", TRUNK_BRANCH])

    def _publish(self, *, checkout: Path, origin: Path) -> None:
        self.git.text(repository=checkout, args=["remote", "add", REMOTE_ORIGIN, origin.as_posix()])
        self.git.text(repository=checkout, args=["push", "-q", "-u", REMOTE_ORIGIN, TRUNK_BRANCH])

    def configure(self, *, checkout: Path) -> None:
        """Design § Testing strategy: a companion checkout's own committer, no signing and no hooks, by `git config`,
        since the script's git keeps the host's configuration."""
        settings = (
            ("user.name", "test"),
            ("user.email", "test@example.invalid"),
            ("commit.gpgSign", "false"),
            ("core.hooksPath", self.hooks.as_posix()),
        )
        for name, value in settings:
            self.git.text(repository=checkout, args=["config", name, value])

    def bind(self, *, settings: ModuleType, start: Path) -> Path:
        """The clone of `start` bound to the companion: issue #174 task 1.4's `write_root_record`."""
        return Path(settings.write_root_record(start=start, root=self.companion))

    def clone(self, *, origin: Path, name: str) -> Path:
        """A new clone of `origin` in the directory `name` of the base."""
        path = self.base / name
        path.mkdir(parents=True)
        self.git.text(repository=path, args=["clone", "-q", origin.as_posix(), "."])
        return path

    def teammate(self) -> Path:
        """A second checkout of `companion-origin.git`, configured as a companion checkout is."""
        path = self.clone(origin=self.companion_origin, name=TEAMMATE_DIR_NAME)
        self.configure(checkout=path)
        return path

    def linked_worktree(self, *, name: str, branch: Optional[str]) -> Path:
        """A linked worktree of the target in the directory `name` of the base: on a new `branch` from `main`, or
        detached at `main` where `branch` is None."""
        path = self.base / name
        mode = ["-b", branch] if branch is not None else ["--detach"]
        self.git.text(repository=self.target, args=["worktree", "add", "--quiet", *mode, path.as_posix()])
        return path

    # --- Writing ----------------------------------------------------------------------------------------------------

    def stage(self, *, checkout: Path, files: Mapping[str, str]) -> None:
        write_files(root=checkout, files=files)
        self.git.text(repository=checkout, args=["add", "--", *files])

    def commit_in(self, *, checkout: Path, files: Mapping[str, str], message: str) -> str:
        """`files` written, added and committed in `checkout`; the commit's name."""
        self.stage(checkout=checkout, files=files)
        self.git.text(repository=checkout, args=["commit", "-q", "-m", message])
        return self.head(repository=checkout)

    def push_from(self, *, checkout: Path, files: Mapping[str, str], message: str) -> str:
        """A commit of `files` in `checkout`, pushed to its `origin`'s `main`; the commit's name."""
        commit = self.commit_in(checkout=checkout, files=files, message=message)
        self.git.text(repository=checkout, args=["push", "-q", REMOTE_ORIGIN, TRUNK_BRANCH])
        return commit

    def start_conflicting_merge(self, *, checkout: Path) -> None:
        """A merge by hand of the fetched `main` that stops on a conflict, leaving `MERGE_HEAD` (D9 Step 5)."""
        self.git.text(repository=checkout, args=["fetch", "-q", REMOTE_ORIGIN])
        remote_branch = f"refs/remotes/{REMOTE_ORIGIN}/{TRUNK_BRANCH}"
        stopped = self.git.run(repository=checkout, args=[WORD_MERGE, "--no-edit", remote_branch])
        assert stopped.returncode == GIT_MERGE_CONFLICT, (
            f"the fixture's merge did not stop: {describe(completed=stopped)}"
        )
        assert self.merge_in_progress(repository=checkout), f"{checkout}: the fixture's merge left no MERGE_HEAD"

    def message_file(self) -> Path:
        """`--message-file`: `MESSAGE_TEXT` and a line feed, outside the target and the companion."""
        path = self.base / MESSAGES_DIR_NAME / MESSAGE_FILENAME
        write_text(path=path, text=one_line(text=MESSAGE_TEXT))
        return path

    # --- Reading ----------------------------------------------------------------------------------------------------

    def common(self, *, checkout: Path) -> Path:
        """What `git rev-parse --git-common-dir` names for `checkout`, resolved."""
        answer = self.git.text(repository=checkout, args=["rev-parse", "--git-common-dir"])
        return (checkout / answer).resolve()

    def record_path(self, *, checkout: Path) -> Path:
        """The root record of `checkout`'s clone: `framework-root.json` in its git common directory."""
        return self.common(checkout=checkout) / ROOT_RECORD_FILENAME

    def recorded_root(self) -> str:
        """The checkout the target's root record holds, as the record holds it."""
        document = json.loads(s=self.record_path(checkout=self.target).read_text(encoding=TEXT_ENCODING))
        return str(document[ROOT_MEMBER])

    def head(self, *, repository: Path) -> str:
        return self.git.text(repository=repository, args=["rev-parse", "HEAD"])

    def parent(self, *, commit: str) -> str:
        """The first parent of `commit` in the companion."""
        return self.git.text(repository=self.companion, args=["rev-parse", f"{commit}^1"])

    def tip(self) -> str:
        """The commit `companion-origin.git`'s `main` names."""
        return self.git.text(repository=self.companion_origin, args=["rev-parse", f"{HEADS_PREFIX}{TRUNK_BRANCH}"])

    def snapshot(self) -> Snapshot:
        return Snapshot(head=self.head(repository=self.companion), tip=self.tip())

    def origin_url(self, *, checkout: Path) -> str:
        return self.git.text(repository=checkout, args=["remote", "get-url", REMOTE_ORIGIN])

    def committed_paths(self, *, commit: str) -> List[str]:
        """The paths a commit of the companion that is not a merge changes, sorted."""
        return sorted(
            self.git.lines(repository=self.companion, args=["diff-tree", "--no-commit-id", "--name-only", "-r", commit])
        )

    def commit_message(self, *, commit: str) -> str:
        return self.git.text(repository=self.companion, args=["log", "-1", "--format=%B", commit])

    def blob(self, *, repository: Path, name: str) -> bytes:
        """The exact bytes `git show <name>` prints: a blob of a commit (`<commit>:<path>`) or of the index
        (`:<path>`)."""
        return self.git.output(repository=repository, args=["show", name])

    def staged(self) -> List[str]:
        """The paths the companion's index holds apart from `HEAD`, sorted."""
        return sorted(self.git.lines(repository=self.companion, args=["diff", "--cached", "--name-only"]))

    def merge_in_progress(self, *, repository: Path) -> bool:
        return self.git.succeeds(repository=repository, args=["rev-parse", "-q", "--verify", "MERGE_HEAD"])

    def is_ancestor(self, *, ancestor: str, descendant: str) -> bool:
        return self.git.succeeds(repository=self.companion, args=["merge-base", "--is-ancestor", ancestor, descendant])

    def target_records(self, *, roots: Sequence[Path]) -> List[Path]:
        """Every `target.json` under the companion and under each of `roots`."""
        return [path for root in (self.companion, *roots) for path in root.rglob(pattern=TARGET_RECORD_FILENAME)]

    def read_target_record(self, *, commit: str, slug: str) -> Dict[str, object]:
        """Design D8's record of the spec `slug` in `commit` (`git show <commit>:.claude/specs/<slug>/target.json`):
        one JSON object, indent 2 and a line feed."""
        data = self.blob(repository=self.companion, name=f"{commit}:{target_record_file(slug=slug)}")
        document = json.loads(s=data.decode(encoding=TEXT_ENCODING))
        assert isinstance(document, dict), f"{TARGET_RECORD_FILENAME} holds no JSON object: {data!r}"
        assert data == encoded(text=json_text(document=document)), (
            f"{TARGET_RECORD_FILENAME} is not one JSON object, indent 2, and a line feed: {data!r}"
        )
        return document


# --- Loading and running --------------------------------------------------------------------------------------------


def require(*, module: ModuleType, names: Sequence[str]) -> None:
    for name in names:
        assert hasattr(module, name), f"{module.__name__} defines no {name} (issue #174 design D5)"


def load_by_path(*, location: Path, names: Sequence[str], monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The module at `location`, loaded afresh under a name of its own that `sys.modules` holds until `monkeypatch`
    is undone (`dataclasses._is_type`, Python 3.14, reads a class's module from there), with each of `names`
    asserted; copied from `test_install_mode.py`."""
    name = f"{LOADED_NAME_PREFIX}{next(_LOAD_COUNT)}"
    spec = importlib.util.spec_from_file_location(name=name, location=location)
    assert spec is not None and spec.loader is not None, f"{location} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    spec.loader.exec_module(module=module)
    require(module=module, names=names)
    return module


def load_script(*, monkeypatch: pytest.MonkeyPatch, names: Sequence[str] = (NAME_MAIN,)) -> ModuleType:
    assert SCRIPT.is_file(), MISSING_FILE.format(path=SCRIPT)
    return load_by_path(location=SCRIPT, names=names, monkeypatch=monkeypatch)


def load_unregistered(*, location: Path, prefix: str) -> ModuleType:
    """The module at `location`, loaded afresh by path and not registered in `sys.modules`."""
    assert location.is_file(), MISSING_FILE.format(path=location)
    spec = importlib.util.spec_from_file_location(name=f"{prefix}{next(_LOAD_COUNT)}", location=location)
    assert spec is not None and spec.loader is not None, f"{location} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    spec.loader.exec_module(module=module)
    return module


def load_settings() -> ModuleType:
    """`framework_settings.py`, with issue #174 design D3's `write_root_record(*, start, root)` asserted."""
    module = load_unregistered(location=SETTINGS_SCRIPT, prefix=SETTINGS_NAME_PREFIX)
    assert hasattr(module, NAME_WRITE_ROOT_RECORD), f"{SETTINGS_SCRIPT} defines no {NAME_WRITE_ROOT_RECORD}"
    parameters = inspect.signature(obj=getattr(module, NAME_WRITE_ROOT_RECORD)).parameters
    for keyword in WRITER_KEYWORDS:
        assert keyword in parameters and parameters[keyword].kind is inspect.Parameter.KEYWORD_ONLY, (
            f"{NAME_WRITE_ROOT_RECORD} takes no keyword-only {keyword}: {list(parameters)}"
        )
    return module


def load_semaphore() -> ModuleType:
    module = load_unregistered(location=SEMAPHORE_SCRIPT, prefix=SEMAPHORE_NAME_PREFIX)
    for name in (NAME_TRY_LOCK, NAME_UNLOCK):
        assert hasattr(module, name), f"{SEMAPHORE_SCRIPT} defines no {name}"
    return module


@contextlib.contextmanager
def held_lock(*, semaphore: ModuleType, path: Path) -> Iterator[None]:
    """`path`, held by this process with `suite_semaphore.try_lock` until the block ends."""
    descriptor = os.open(path=str(path), flags=os.O_RDWR | os.O_CREAT, mode=LOCK_FILE_MODE)
    try:
        assert semaphore.try_lock(fd=descriptor), f"the test could not take the free lock file {path}"
        yield
    finally:
        semaphore.unlock(fd=descriptor)
        os.close(fd=descriptor)


def make_world(*, base: Path, settings: Optional[ModuleType] = None) -> World:
    return World(base=base).build(settings=settings if settings is not None else load_settings())


@dataclass(frozen=True)
class Outcome:
    """One in-process run of `main`: its exit code, its standard output and its standard error."""

    code: object
    out: str
    err: str


def run_main(*, module: ModuleType, root: Path, argv: Sequence[str], monkeypatch: pytest.MonkeyPatch) -> Outcome:
    """`main(argv=argv)` in-process with `root` as the working directory: its return value, or the code of the
    `SystemExit` it raises, and what it wrote to standard output and standard error (`test_install_mode.py`
    `run_main`, standard error captured as well)."""
    monkeypatch.chdir(path=root)
    captured = io.StringIO()
    errors = io.StringIO()
    with contextlib.redirect_stdout(new_target=captured), contextlib.redirect_stderr(new_target=errors):
        try:
            code = module.main(argv=list(argv))
        except SystemExit as exit_request:
            code = exit_request.code
    return Outcome(code=code, out=captured.getvalue(), err=errors.getvalue())


def said(*, outcome: Outcome, caplog: pytest.LogCaptureFixture) -> str:
    """Everything a run told about a problem: its standard error and what it logged."""
    return f"{outcome.err}{caplog.text}"


def show_argv() -> List[str]:
    return [CMD_COMPANION, CMD_SHOW]


def commit_argv(*, message: Path, spec: Optional[str], target: Optional[Path]) -> List[str]:
    """`companion commit --message-file FILE [--spec SLUG] [--target CHECKOUT]` (design D5)."""
    argv = [CMD_COMPANION, CMD_COMMIT, OPTION_MESSAGE_FILE, str(message)]
    if spec is not None:
        argv.extend([OPTION_SPEC, spec])
    if target is not None:
        argv.extend([OPTION_TARGET, str(target)])
    return argv


def assert_refused(
    *, world: World, outcome: Outcome, before: Snapshot, caplog: pytest.LogCaptureFixture, roots: Sequence[Path]
) -> None:
    """Design § Error handling: exit 1, the reason on standard error or in the log, nothing on standard output, and
    nothing written: the companion's `HEAD`, its origin's branch and its index as they were, no `target.json` under
    the companion or `roots`."""
    assert (outcome.code, outcome.out) == (EXIT_ERROR, NO_OUTPUT), outcome
    assert said(outcome=outcome, caplog=caplog).strip(), "the refusal names no reason"
    assert world.snapshot() == before, "a refused companion commit changed the companion's HEAD or its origin"
    assert world.staged() == [], "a refused companion commit staged a path"
    assert world.target_records(roots=roots) == [], "a refused companion commit wrote a target.json"


# --- show (AC-1.3, UB-2) --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="place", argvalues=SHOW_PLACES)
def test_show_prints_the_bound_checkout(place: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.3, design D5: with the clone bound, `companion show` exits 0 and prints one line, the checkout as the
    root record holds it, from the target's main checkout and from a linked worktree of it."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    start = world.target if place == PLACE_MAIN else world.linked_worktree(name=LINKED_DIR_NAME, branch=FEATURE_BRANCH)
    recorded = world.recorded_root()
    assert recorded == world.companion.as_posix(), f"the root record holds {recorded!r}"

    outcome = run_main(module=module, root=start, argv=show_argv(), monkeypatch=monkeypatch)

    assert (outcome.code, outcome.out) == (EXIT_OK, one_line(text=recorded)), outcome


def test_show_exits_10_with_no_record(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.3, UB-2, design D5: with no root record, `companion show` exits 10 (`EXIT_NOT_BOUND`) and prints nothing on
    standard output."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    world.record_path(checkout=world.target).unlink()

    outcome = run_main(module=module, root=world.target, argv=show_argv(), monkeypatch=monkeypatch)

    assert (outcome.code, outcome.out) == (EXIT_NOT_BOUND, NO_OUTPUT), outcome


@pytest.mark.parametrize(argnames="kind", argvalues=UNUSABLE_RECORDS)
def test_show_exits_1_with_an_unusable_record(
    kind: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Design § Error handling: a root record naming a directory that does not exist, or text outside the record's
    grammar, makes `companion show` exit 1 with `FrameworkRootError`'s message, which names the record, and print
    nothing on standard output."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    if kind == RECORD_MISSING_DIRECTORY:
        missing = (world.base / MISSING_COMPANION_DIR_NAME).as_posix()
        data = encoded(text=one_line(text=json.dumps(obj={ROOT_MEMBER: missing})))
    else:
        data = NOT_A_RECORD
    world.record_path(checkout=world.target).write_bytes(data=data)
    caplog.clear()

    outcome = run_main(module=module, root=world.target, argv=show_argv(), monkeypatch=monkeypatch)

    assert (outcome.code, outcome.out) == (EXIT_ERROR, NO_OUTPUT), outcome
    assert ROOT_RECORD_FILENAME in said(outcome=outcome, caplog=caplog), "the error does not name the root record"


# --- commit: what is committed, recorded and pushed (AC-2.3, AC-3.1, AC-4.1) ----------------------------------------


def test_commit_holds_the_spec_and_the_changed_memory_files_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.3, AC-3.1, AC-4.1, design D7 and D8: run from the target's main checkout for a linked worktree on its own
    branch and commit, after a change of each of the map, the lessons, the ledger, a `docs/archive/` file,
    `config/framework.json` and `config/delivery.json`, `companion commit --spec` commits the spec, its `target.json`
    and those six files and nothing else, with the message file's text: another spec directory's change stays out and
    a path another session staged stays staged and out. The commit is pushed (`committed <commit>`, `pushed main`), and
    its `target.json` names the origin, `refs/heads/<branch>` and the commit of that worktree."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    worktree = world.linked_worktree(name=LINKED_DIR_NAME, branch=FEATURE_BRANCH)
    work_commit = world.commit_in(checkout=worktree, files={WORK_FILE: WORK_TEXT}, message="the feature's code")
    changes = {
        spec_file(slug=SPEC_SLUG): SPEC_TEXT,
        **MEMORY_CHANGES,
        spec_file(slug=OTHER_SPEC_SLUG): OTHER_SPEC_CHANGED,
    }
    write_files(root=world.companion, files=changes)
    world.stage(checkout=world.companion, files={STAGED_ELSEWHERE: STAGED_TEXT})
    before = world.head(repository=world.companion)
    argv = commit_argv(message=world.message_file(), spec=SPEC_SLUG, target=worktree)

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    head = world.head(repository=world.companion)
    assert (outcome.code, outcome.out) == (EXIT_OK, committed_and_pushed(commit=head)), outcome
    assert world.parent(commit=head) == before, "the commit is not the one commit on the companion's HEAD"
    expected = sorted((spec_file(slug=SPEC_SLUG), target_record_file(slug=SPEC_SLUG), *MEMORY_CHANGES))
    assert world.committed_paths(commit=head) == expected
    assert world.staged() == [STAGED_ELSEWHERE], "the path another session staged is not staged as it was"
    assert world.commit_message(commit=head) == MESSAGE_TEXT
    assert world.tip() == head, "companion-origin.git's main is not the commit"
    assert world.read_target_record(commit=head, slug=SPEC_SLUG) == {
        FIELD_TARGET: world.origin_url(checkout=worktree),
        FIELD_REF: f"{HEADS_PREFIX}{FEATURE_BRANCH}",
        FIELD_COMMIT: work_commit,
    }


@pytest.mark.parametrize(
    argnames=("url", "stripped"),
    argvalues=[(url, stripped) for url, stripped, _ in URL_CASES],
    ids=[label for _, _, label in URL_CASES],
)
def test_commit_records_the_origin_without_user_information(
    url: str, stripped: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-4.1, design D8: the `target` of `target.json` in the commit is the target's `origin` URL without its user
    information: an `https` URL's user and password (`strip_user_information`), and the `<user>@` before the host of
    an `ssh://` URL and of an scp-like URL; `ref` is the checkout's `refs/heads/main` and `commit` its `HEAD`."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    world.git.text(repository=world.target, args=["remote", "set-url", REMOTE_ORIGIN, url])
    write_files(root=world.companion, files={spec_file(slug=SPEC_SLUG): SPEC_TEXT})
    argv = commit_argv(message=world.message_file(), spec=SPEC_SLUG, target=world.target)

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    head = world.head(repository=world.companion)
    assert (outcome.code, outcome.out) == (EXIT_OK, committed_and_pushed(commit=head)), outcome
    assert world.read_target_record(commit=head, slug=SPEC_SLUG) == {
        FIELD_TARGET: stripped,
        FIELD_REF: f"{HEADS_PREFIX}{TRUNK_BRANCH}",
        FIELD_COMMIT: world.head(repository=world.target),
    }


# --- commit: the teammate's pushes (AC-3.1) -------------------------------------------------------------------------


def test_commit_merges_a_teammates_ledger_row_by_union_and_pushes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.1, design D7 step 6: after a teammate pushed a ledger row, `companion commit` (no `--spec`, `--target` the
    working directory by default) commits this session's row, merges the teammate's commit through the seeded
    `merge=union` line and pushes: exit 0, the origin's branch is the companion's `HEAD`, which descends from the
    teammate's commit and whose ledger holds both rows."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    theirs = world.push_from(checkout=world.teammate(), files={LEDGER: LEDGER_THEIRS}, message="the teammate's row")
    write_files(root=world.companion, files={LEDGER: LEDGER_OURS})
    argv = commit_argv(message=world.message_file(), spec=None, target=None)

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    head = world.head(repository=world.companion)
    assert outcome.code == EXIT_OK, outcome
    own = world.parent(commit=head)
    assert outcome.out == committed_and_pushed(commit=own), f"the call's own commit is {own}: {outcome}"
    assert world.tip() == head, "companion-origin.git's main is not the companion's HEAD"
    assert world.is_ancestor(ancestor=theirs, descendant=head), "the teammate's commit was not merged"
    merged = world.blob(repository=world.companion_origin, name=f"{head}:{LEDGER}").decode(encoding=TEXT_ENCODING)
    assert OUR_ROW in merged.splitlines() and THEIR_ROW in merged.splitlines(), f"the merged ledger: {merged!r}"


def test_commit_keeps_its_commit_when_a_map_edit_conflicts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-3.1, design D5 and D7 step 6: a map edit that conflicts with the teammate's pushed one stops the merge, which
    the call aborts: exit 3 (`EXIT_NOT_PUSHED`), `committed <commit>` alone on standard output, the commit kept on the
    companion's `HEAD`, no `MERGE_HEAD`, the origin's branch still the teammate's commit, and standard error naming the
    merge to resolve and the path that conflicted."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    theirs = world.push_from(checkout=world.teammate(), files={MAP: MAP_TEAMMATE}, message="the teammate's map")
    write_files(root=world.companion, files={spec_file(slug=SPEC_SLUG): SPEC_TEXT, MAP: MAP_CHANGED})
    before = world.head(repository=world.companion)
    argv = commit_argv(message=world.message_file(), spec=SPEC_SLUG, target=world.target)
    caplog.clear()

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    head = world.head(repository=world.companion)
    assert (outcome.code, outcome.out) == (EXIT_NOT_PUSHED, committed_only(commit=head)), outcome
    assert head != before and world.parent(commit=head) == before, "the commit was not kept on the companion's HEAD"
    assert world.blob(repository=world.companion, name=f"{head}:{MAP}") == encoded(text=MAP_CHANGED)
    assert not world.merge_in_progress(repository=world.companion), "the call left its stopped merge in progress"
    assert world.tip() == theirs, "companion-origin.git's main is not the teammate's commit"
    told = said(outcome=outcome, caplog=caplog)
    assert MERGE_TO_RESOLVE in told and MAP in told, f"standard error names no merge to resolve and path: {told!r}"


def test_commit_keeps_its_commit_and_the_staged_path_when_git_refuses_the_merge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.1, design D7 step 6: with a path staged outside the commit and a teammate's push to merge, git refuses the
    merge at its pre-merge check: exit 3, `committed <commit>` alone, the commit (the ledger only) kept, no
    `MERGE_HEAD`, the staged path still staged with its bytes, the origin's branch still the teammate's commit."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    theirs = world.push_from(
        checkout=world.teammate(), files={LESSONS: LESSONS_TEAMMATE}, message="the teammate's lesson"
    )
    write_files(root=world.companion, files={LEDGER: LEDGER_OURS})
    world.stage(checkout=world.companion, files={STAGED_ELSEWHERE: STAGED_TEXT})
    before = world.head(repository=world.companion)
    argv = commit_argv(message=world.message_file(), spec=None, target=world.target)

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    head = world.head(repository=world.companion)
    assert (outcome.code, outcome.out) == (EXIT_NOT_PUSHED, committed_only(commit=head)), outcome
    assert head != before and world.parent(commit=head) == before, "the commit was not kept on the companion's HEAD"
    assert world.committed_paths(commit=head) == [LEDGER]
    assert not world.merge_in_progress(repository=world.companion), "the refused merge left a MERGE_HEAD"
    assert world.staged() == [STAGED_ELSEWHERE], "the path another session staged is not staged as it was"
    assert world.blob(repository=world.companion, name=f":{STAGED_ELSEWHERE}") == encoded(text=STAGED_TEXT)
    assert world.tip() == theirs, "companion-origin.git's main is not the teammate's commit"


# --- commit: refusals (AC-4.2, design D7 steps 1 to 3) --------------------------------------------------------------


@pytest.mark.parametrize(
    argnames=("slug", "directories"),
    argvalues=[(slug, directories) for slug, directories, _ in SLUG_REFUSALS],
    ids=[label for _, _, label in SLUG_REFUSALS],
)
def test_commit_refuses_a_spec_that_is_not_one_spec_directory(
    slug: str,
    directories: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Design D7 step 2: a `--spec` holding `/`, `..`, `_workflow`, a drive (`C:`) or naming no spec directory makes
    `companion commit` exit 1 and commit nothing, though the ledger changed; a slug naming a directory the companion
    holds is refused by its form."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    for directory in directories:
        write_text(path=world.companion / SPECS_DIR / directory / SPEC_FILENAME, text=SPEC_TEXT)
    write_files(root=world.companion, files={LEDGER: LEDGER_OURS})
    before = world.snapshot()
    argv = commit_argv(message=world.message_file(), spec=slug, target=world.target)
    caplog.clear()

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    assert_refused(world=world, outcome=outcome, before=before, caplog=caplog, roots=(world.target,))


def another_clone(*, world: World, settings: ModuleType) -> Path:
    """A clone of the target's origin bound to the same companion: a checkout of another clone (its own record)."""
    other = world.clone(origin=world.target_origin, name=OTHER_CLONE_DIR_NAME)
    world.bind(settings=settings, start=other)
    return other


def detached_checkout(*, world: World, settings: ModuleType) -> Path:
    """A linked worktree of the target on no branch."""
    return world.linked_worktree(name=DETACHED_DIR_NAME, branch=None)


def clone_without_origin(*, world: World, settings: ModuleType) -> Path:
    """The target's main checkout, its clone's `origin` removed."""
    world.git.text(repository=world.target, args=["remote", "remove", REMOTE_ORIGIN])
    return world.target


def unbound_clone(*, world: World, settings: ModuleType) -> Path:
    """The target's main checkout, its clone's root record removed."""
    world.record_path(checkout=world.target).unlink()
    return world.target


TARGET_REFUSALS: Tuple[Tuple[Callable[..., Path], str], ...] = (
    (another_clone, "a-checkout-of-another-clone"),
    (detached_checkout, "a-detached-checkout"),
    (clone_without_origin, "a-clone-without-origin"),
    (unbound_clone, "an-unbound-clone"),
)


@pytest.mark.parametrize(
    argnames="refused_target",
    argvalues=[make for make, _ in TARGET_REFUSALS],
    ids=[label for _, label in TARGET_REFUSALS],
)
def test_commit_refuses_a_target_checkout(
    refused_target: Callable[..., Path],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-4.2, design D7 step 1: run from the target's main checkout, `companion commit --spec --target T` exits 1 and
    commits nothing, though the spec and the ledger changed, where `T` is a checkout of another clone (bound to the
    same companion by a record of its own), is on no branch, or is a checkout of a clone without `origin`, and where the
    clone is not bound."""
    module = load_script(monkeypatch=monkeypatch)
    settings = load_settings()
    world = make_world(base=tmp_path, settings=settings)
    target = refused_target(world=world, settings=settings)
    write_files(root=world.companion, files={spec_file(slug=SPEC_SLUG): SPEC_TEXT, LEDGER: LEDGER_OURS})
    before = world.snapshot()
    argv = commit_argv(message=world.message_file(), spec=SPEC_SLUG, target=target)
    caplog.clear()

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    assert_refused(world=world, outcome=outcome, before=before, caplog=caplog, roots=(world.target, target))


def test_commit_refuses_while_a_merge_is_in_progress(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Design D7 step 3: while a merge by hand is in progress in the companion (`MERGE_HEAD`), its conflict's
    resolution staged, `companion commit --spec` with a changed spec exits 1 naming the merge: the merge still in
    progress, the staged resolution unchanged, no other path staged, the spec's `target.json` unchanged, nothing
    committed."""
    module = load_script(monkeypatch=monkeypatch)
    world = make_world(base=tmp_path)
    world.push_from(checkout=world.teammate(), files={MAP: MAP_TEAMMATE}, message="the teammate's map")
    spec = {spec_file(slug=SPEC_SLUG): SPEC_TEXT, target_record_file(slug=SPEC_SLUG): PRIOR_TARGET_RECORD}
    world.commit_in(checkout=world.companion, files={**spec, MAP: MAP_CHANGED}, message="the spec and the map")
    world.start_conflicting_merge(checkout=world.companion)
    world.stage(checkout=world.companion, files={MAP: MAP_RESOLVED})
    write_files(root=world.companion, files={spec_file(slug=SPEC_SLUG): SPEC_CHANGED})
    target_record = world.companion / target_record_file(slug=SPEC_SLUG)
    record_before = target_record.read_bytes()
    before = world.head(repository=world.companion)
    argv = commit_argv(message=world.message_file(), spec=SPEC_SLUG, target=world.target)
    caplog.clear()

    outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    assert (outcome.code, outcome.out) == (EXIT_ERROR, NO_OUTPUT), outcome
    told = said(outcome=outcome, caplog=caplog)
    assert WORD_MERGE in told.lower(), f"the refusal does not name the merge in progress: {told!r}"
    assert world.merge_in_progress(repository=world.companion), "the call concluded or aborted another's merge"
    assert world.head(repository=world.companion) == before, "a refused companion commit made a commit"
    assert world.staged() == [MAP], "a path other than the staged resolution is staged"
    assert world.blob(repository=world.companion, name=f":{MAP}") == encoded(text=MAP_RESOLVED)
    assert target_record.read_bytes() == record_before, "the refused call rewrote the spec's target.json"


def test_commit_exits_1_naming_a_held_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Design D5 and § Error handling: while another process holds `companion.lock` in the companion's git common
    directory, `companion commit` waits its bounded wait (`LOCK_WAIT_SECONDS`, set to one second here), then exits 1
    naming the lock and commits, stages and writes nothing."""
    module = load_script(monkeypatch=monkeypatch, names=(NAME_MAIN, NAME_LOCK_WAIT))
    monkeypatch.setattr(target=module, name=NAME_LOCK_WAIT, value=SHORT_LOCK_WAIT_SECONDS)
    semaphore = load_semaphore()
    world = make_world(base=tmp_path)
    write_files(root=world.companion, files={spec_file(slug=SPEC_SLUG): SPEC_TEXT, LEDGER: LEDGER_OURS})
    before = world.snapshot()
    argv = commit_argv(message=world.message_file(), spec=SPEC_SLUG, target=world.target)
    caplog.clear()

    with held_lock(semaphore=semaphore, path=world.common(checkout=world.companion) / LOCK_FILENAME):
        outcome = run_main(module=module, root=world.target, argv=argv, monkeypatch=monkeypatch)

    assert_refused(world=world, outcome=outcome, before=before, caplog=caplog, roots=(world.target,))
    assert LOCK_FILENAME in said(outcome=outcome, caplog=caplog), "the refusal does not name the lock"
