"""End-to-end check of the daily framework update check (issue #90, AC-8.1; design § End-to-end check).

The fixture (``UpdateProject``): a bare ``framework.git`` and a ``publisher`` clone that commits once and pushes the
annotated tags ``v2026.01.05`` and ``v2026.01.06`` and the lightweight tag ``latest``; and a ``project`` repository
that commits its fixture once: the host's marker naming ``v2026.01.05``, ``config/framework.json`` whose
``update.source_url`` is the bare repository's path, ``scripts/`` holding ``framework_update_check.py``,
``framework_settings.py`` and ``suite_semaphore.py`` copied from ``src/payload/scripts/``, and the host's hooks
directory, a copy of ``src/hooks`` made as ``test_reinject.copy_hooks`` makes it, beside a ``.gitignore`` naming the
host's ``agent-state/``. The Kiro scenario puts ``.kiro/FRAMEWORK_COMMIT`` and ``.kiro/hooks-bin`` in place of
``.claude/FRAMEWORK_COMMIT`` and ``.claude/hooks``.

The update-steps project of scenario 9 (#171 design § Testing Strategy, End-to-end check) also commits, in that one
commit, ``scripts/framework_update_issue.py`` copied from ``src/payload/scripts/``, a stub ``scripts/github_wrapper.py``
that appends its arguments to ``wrapper-calls.txt`` beside the project and exits 1, and the installer lock
``config/framework-lock.json`` on ``v2026.01.05``; a bare ``origin.git`` holds its ``main``. An update merge moves the
marker and the lock to ``v2026.01.06``; ``git revert --no-commit -m 1`` of the merge, the lock's ``held_releases`` set
to ``v2026.01.06`` and ``git commit`` roll it back, and ``main`` is pushed.

The children: the check runs as ``sys.executable scripts/framework_update_check.py`` from the checkout, as the caller
texts run it, and the update step as ``sys.executable scripts/framework_update_issue.py file``; the dispatcher runs
as ``sys.executable <hooks dir>/hooks.py session-start`` (Kiro: ``kiro_hooks.py agentSpawn``) with a session-start
payload on standard input and the checkout as its working directory, as ``test_framework_follow_e2e.Machine`` runs
it. Each row asserts the script's path is a file before it starts the
child. Every child is bounded and runs with ``check=False``, its environment this process's without any ``GIT_``
variable, ``CLAUDE_PROJECT_DIR``, ``KIRO_PROJECT_DIR`` and ``PYTHONPATH``; a child that overruns its bound fails the
row on an assertion. The framework remote is a local path, so no row reaches the network. ``<common>`` is what
``git rev-parse --git-common-dir`` names for the checkout, resolved.

The scenarios and the criteria they carry (design § End-to-end check):

1. ``test_available_then_recorded_then_current``: AC-2.2, AC-3.1, AC-3.3, AC-3.5, AC-4.2, AC-4.4, AC-4.5, AC-5.1,
   AC-5.3.
2. ``test_a_release_dated_today_is_held_for_its_cooldown``: AC-4.4, AC-4.5, AC-5.3.
3. ``test_a_record_of_the_update_steps_is_kept``: AC-4.3, AC-4.5, AC-5.2, AC-5.3.
4. ``test_off_and_not_configured_write_nothing``: AC-1.3, AC-1.4.
5. ``test_a_held_lock_skips_without_waiting``: AC-2.4.
6. ``test_a_failed_listing_writes_nothing``: AC-3.4, AC-1.5.
7. ``test_a_linked_worktree_shares_the_record``: the shared git directory (requirements Glossary), AC-2.2, AC-5.1.
8. ``test_kiro_host_prints_the_line``: AC-4.2, AC-5.1, design D10.
9. ``test_a_reverted_merge_held_by_the_lock_files_no_issue``: #171 AC-1.1, AC-1.2, AC-2.1, UB-1, UB-7.

The expected lines are this module's literals (design D6 and D7). Git is asserted on PATH, never skipped.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_update_check_e2e.py`` (needs git on PATH; no
network). CI runs it in the ``verify`` job's ``tests`` leg (``.github/workflows/ci.yml``).
"""

from __future__ import annotations

import contextlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType
from typing import Dict, Iterator, List, Mapping, NamedTuple, Optional, Sequence

# --- The sources the fixture copies ---------------------------------------------------------------------------------
PAYLOAD_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_SOURCE = PAYLOAD_ROOT / "scripts"
HOOKS_SOURCE = PAYLOAD_ROOT.parent / "hooks"
CHECK_FILENAME = "framework_update_check.py"
SETTINGS_FILENAME = "framework_settings.py"
SEMAPHORE_FILENAME = "suite_semaphore.py"
SCRIPT_SOURCES = tuple(SCRIPTS_SOURCE / name for name in (CHECK_FILENAME, SETTINGS_FILENAME, SEMAPHORE_FILENAME))
MISSING_SOURCE = "{path} is not a file: the fixture copies it into the project's scripts/ (design § End-to-end check)"
#: What `test_reinject.copy_hooks` leaves out of the copy; the revision notice is copied back on its own.
COPY_IGNORED = ("tests", "__pycache__", "*.sh", "*.md")
NOTICE_FILENAME = "REVISION_NOTICE.md"
SEMAPHORE_MODULE_NAME = "suite_semaphore_of_the_update_check_e2e"
NAME_TRY_LOCK = "try_lock"
NAME_UNLOCK = "unlock"

# --- The project's files --------------------------------------------------------------------------------------------
SCRIPTS_DIR_NAME = "scripts"
CHECK_RELATIVE = Path(SCRIPTS_DIR_NAME) / CHECK_FILENAME
PROJECT_SETTINGS = Path("config") / "framework.json"
GITIGNORE = ".gitignore"
AGENT_STATE = "agent-state"
MARKER_FILENAME = "FRAMEWORK_COMMIT"
CLAUDE_MARKER = Path(".claude") / MARKER_FILENAME
#: A commit name of one repeated digit: forty hexadecimal digits of high entropy read as a secret to the scan.
MARKER_SHA = "2" * 40
MARKER_DATE = "2026-01-05"
NAMESPACE_UPDATE = "update"
MEMBER_MODE = "mode"
MEMBER_SOURCE_URL = "source_url"
MODE_OFF = "off"
EMPTY_URL = ""
KEY_SOURCE_URL = "update.source_url"
MINIMUM_AGE_DAYS = 2  # the default of update.minimum_release_age_days (design D1)
INTERVAL_HOURS = 24  # the default of update.check_interval_hours (design D1)
#: Added to the interval for a stamp past the threshold: more than the one-hour span of any host's offset (design D4).
STALE_MARGIN_HOURS = 2
URL_EXT = "ext::sh -c true"

# --- The check's files in the shared git directory (design D3) ------------------------------------------------------
STAMP_FILENAME = "framework-update-stamp"
RESULT_FILENAME = "framework-update.json"
LOCK_FILENAME = "framework-update.lock"
CHECK_FILENAMES = (STAMP_FILENAME, RESULT_FILENAME, LOCK_FILENAME)
#: The files whose bytes a row compares; the lock file is never read (a Windows lock is mandatory for other handles).
STATE_FILENAMES = (STAMP_FILENAME, RESULT_FILENAME)
STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
LOCK_FILE_MODE = 0o600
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
REASON_ROLLED_BACK = "rolled-back"
ISSUE_NUMBER = 7
JSON_INDENT = 2

# --- The update step, its stub wrapper and the installer lock (#171 design § End-to-end check) ----------------------
ISSUE_FILENAME = "framework_update_issue.py"
ISSUE_SOURCE = SCRIPTS_SOURCE / ISSUE_FILENAME
ISSUE_RELATIVE = Path(SCRIPTS_DIR_NAME) / ISSUE_FILENAME
STEP_FILE = "file"
WRAPPER_FILENAME = "github_wrapper.py"
CALLS_FILENAME = "wrapper-calls.txt"
#: The stub wrapper: it appends its arguments, one line per call, to `{calls}` and exits 1, so any forge call that the
#: update step makes leaves a line in that file.
STUB_WRAPPER = (
    '"""A stand-in for the project\'s git wrapper: it appends its arguments to the calls file and exits 1."""\n'
    "import sys\n"
    "from pathlib import Path\n"
    "\n"
    'with Path({calls!r}).open(mode="a", encoding="utf-8") as calls:\n'
    '    calls.write(" ".join(sys.argv[1:]) + "\\n")\n'
    "sys.exit(1)\n"
)
INSTALLER_LOCK = Path("config") / "framework-lock.json"
LOCK_FORMAT = 1
FIELD_LOCK_FORMAT = "format"
FIELD_RELEASE_TAG = "release_tag"
FIELD_GROUPS = "groups"
FIELD_FILES = "files"
FIELD_LEFT_TO_MERGE = "left_to_merge"
FIELD_HELD_RELEASES = "held_releases"

# --- Tags -----------------------------------------------------------------------------------------------------------
INSTALLED_TAG = "v2026.01.05"
NEWER_TAG = "v2026.01.06"
NEWER_TAG_DATE = date(year=2026, month=1, day=6)
LIGHTWEIGHT_TAG = "latest"
PUBLISHED_TAGS = (INSTALLED_TAG, NEWER_TAG)
TAG_DATE_FORMAT = "%Y.%m.%d"
UNTIL_FORMAT = "%Y-%m-%d"

# --- What the check prints and its exit statuses (design D2, D6) ----------------------------------------------------
EXIT_CURRENT = 0
EXIT_ERROR = 1
EXIT_AVAILABLE = 10
EXIT_HELD = 11
EXIT_BUSY = 12
EXIT_OFF = 13
EXIT_NOT_CONFIGURED = 14
LINE_AVAILABLE = "available {tag}; installed {installed} ({source})"
LINE_CURRENT = "current {tag} ({source})"
LINE_COOLDOWN = "held {tag}: cooldown until {until} ({source})"
LINE_ROLLED_BACK = "held {tag}: rolled-back ({source})"  # #171 AC-1.1
LINE_IN_PROGRESS = "in-progress {tag}: issue #{issue} ({source})"
LINE_BUSY = "busy: another check of this clone is running"
LINE_OFF = "off: update.mode is off; nothing checked"
LINE_NOT_CONFIGURED = "not configured: update.source_url is empty"
SOURCE_LISTED = "listed"
SOURCE_RECORDED = "recorded {stamp}"
TRACEBACK = "Traceback"
#: What git says when it refuses a `<transport>::` URL itself: the check refuses it before git runs (design D5).
GIT_NOT_ALLOWED = "not allowed"

# --- What the update step `file` prints and its exit statuses (#93 design D4; #171 AC-2.1) --------------------------
EXIT_FILE_DONE = 0
LINE_NOTHING_TO_FILE = "nothing to file"
LINE_FILE_ROLLED_BACK = "held {tag}: rolled-back"

# --- What session start prints (design D7) --------------------------------------------------------------------------
UPDATE_HEAD = "FRAMEWORK UPDATE"
UPDATE_AVAILABLE = "FRAMEWORK UPDATE: release {tag} is available"
UPDATE_CHECKOUT_RUNS = "this checkout runs {local}"
UPDATE_WAITING = "FRAMEWORK UPDATE: the update to {tag} waits for approval on issue #{issue}"
INFORMATION_ONLY = "Information only"
CONTRACT_HEADING = "## Continuous work is in force"
RECORDED_PLACE_HEADING = "## Your recorded place in the work"

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: the fixture, the check and the hooks need it"
GIT_SUCCESS = 0
COMMAND_FLAG = "-c"
TRUNK = "main"
ORIGIN = "origin"
INIT = ("init", "--quiet", "-b", TRUNK)
INIT_BARE = ("init", "--quiet", "--bare", "-b", TRUNK)
ADD_ALL = ("add", "--all")
COMMIT = ("commit", "--quiet", "-m")
TAG_ANNOTATED = ("tag", "-a", "-m")
TAG_LIGHTWEIGHT = ("tag",)
PUSH_TRUNK_AND_TAGS = ("push", "--quiet", "--tags", ORIGIN, TRUNK)
PUSH_ONE = ("push", "--quiet", ORIGIN)
REMOTE_ADD = ("remote", "add", ORIGIN)
WORKTREE_ADD = ("worktree", "add", "--detach")
COMMON_DIR = ("rev-parse", "--git-common-dir")
HEAD_COMMIT = ("rev-parse", "HEAD")
PUSH_TRUNK = ("push", "--quiet", ORIGIN, TRUNK)
CHECKOUT_NEW_BRANCH = ("checkout", "--quiet", "-b")
CHECKOUT = ("checkout", "--quiet")
MERGE_NO_FAST_FORWARD = ("merge", "--quiet", "--no-ff", "-m")
REVERT_MAINLINE = ("revert", "--no-commit", "-m", "1")
FIRST_PARENT = "{commit}^1"
PUBLISHED_FILE = "RELEASE.txt"
PUBLISHED_TEXT = "the framework\n"
PUBLISHER_COMMIT = "Publish the framework"
PROJECT_COMMIT = "Install the framework fixture"
TAG_MESSAGE = "release {tag}"
UPDATE_BRANCH = f"framework-update-{NEWER_TAG}"
UPDATE_COMMIT = "Update the framework to {tag}"
MERGE_COMMIT = "Merge {branch}"
ROLLBACK_COMMIT = "Roll back the framework update to {tag}"

# --- The fixture's directories --------------------------------------------------------------------------------------
E2E_DIR_NAME = "e2e"
FRAMEWORK_DIR_NAME = "framework.git"
FRAMEWORK_AWAY_DIR_NAME = "framework-renamed-away.git"
ORIGIN_DIR_NAME = "origin.git"
PUBLISHER_DIR_NAME = "publisher"
PROJECT_DIR_NAME = "project"
LINKED_DIR_NAME = "linked"
NO_HOOKS_DIR_NAME = "no-hooks"
MISSING_FRAMEWORK_DIR_NAME = "no-such-framework.git"
NOT_A_REPOSITORY_DIR_NAME = "not-a-repository"

# --- The children ---------------------------------------------------------------------------------------------------
CHILD_TIMEOUT_SECONDS = 120
GIT_TIMEOUT_SECONDS = 60
#: AC-2.4 "at once": the bound of the call made while the test holds the lock. A check that waited for the lock would
#: run into it, since the lock stays held until the child has ended.
BUSY_TIMEOUT_SECONDS = 30
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
NO_INPUT = ""
NO_OUTPUT = ""
GIT_VARIABLE_PREFIX = "GIT_"
CHILD_ENVIRONMENT_REMOVED = frozenset({"CLAUDE_PROJECT_DIR", "KIRO_PROJECT_DIR", "PYTHONPATH"})
SESSION_ID = "e2e90000-1111-2222-3333-444455556666"
PAYLOAD_SESSION_ID = "session_id"
PAYLOAD_CWD = "cwd"
PAYLOAD_EVENT = "hook_event_name"
PAYLOAD_SOURCE = "source"
EXIT_ALLOW = 0


class Client(NamedTuple):
    """How one client lays out its framework files and spawns its session-start hook."""

    config_dir: str
    hooks_dir: str
    dispatcher: str
    start_event: str
    start_name: str
    source: Optional[str]  # the session start's `source`; Kiro's agentSpawn sends none


CLAUDE_CLIENT = Client(
    config_dir=".claude",
    hooks_dir=".claude/hooks",
    dispatcher="hooks.py",
    start_event="session-start",
    start_name="SessionStart",
    source="startup",
)
KIRO_CLIENT = Client(
    config_dir=".kiro",
    hooks_dir=".kiro/hooks-bin",
    dispatcher="kiro_hooks.py",
    start_event="agentSpawn",
    start_name="agentSpawn",
    source=None,
)


# --- Values ---------------------------------------------------------------------------------------------------------


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


def stamp_text(*, moment: datetime) -> str:
    """`moment` in `STAMP_FORMAT` (`strftime` takes its format positionally only, so a format spec carries it)."""
    return f"{moment:{STAMP_FORMAT}}"


def recorded(*, stamp: str) -> str:
    """The `<source>` of a line answered from the record (design D6)."""
    return SOURCE_RECORDED.format(stamp=stamp)


def available_line(*, source: str) -> str:
    return LINE_AVAILABLE.format(tag=NEWER_TAG, installed=INSTALLED_TAG, source=source)


def current_line(*, source: str) -> str:
    return LINE_CURRENT.format(tag=NEWER_TAG, source=source)


def marker_line(*, tag: str) -> str:
    """The marker's one line, `<sha> <YYYY-MM-DD> <release tag>` (requirements Glossary "Marker")."""
    return f"{MARKER_SHA} {MARKER_DATE} {tag}{LINE_FEED}"


def json_text(*, document: object) -> str:
    return json.dumps(obj=document, indent=JSON_INDENT) + LINE_FEED


def available_record() -> Dict[str, object]:
    return {FIELD_STATE: STATE_AVAILABLE, FIELD_TAG: NEWER_TAG, FIELD_INSTALLED: INSTALLED_TAG}


def rolled_back_record() -> Dict[str, object]:
    """The record of a tag the lock holds (#171 AC-1.2, AC-2.1)."""
    return {FIELD_STATE: STATE_HELD, FIELD_TAG: NEWER_TAG, FIELD_REASON: REASON_ROLLED_BACK}


def lock_text(*, tag: str, holds: Sequence[str] = ()) -> str:
    """An installer lock on `tag` with no group and no file, as `framework_installer.lock.render_lock` renders it:
    sorted keys, an indent of two, a closing LF, and `held_releases` only when it holds a release (#171 design D1)."""
    document: Dict[str, object] = {
        FIELD_LOCK_FORMAT: LOCK_FORMAT,
        FIELD_RELEASE_TAG: tag,
        FIELD_GROUPS: [],
        FIELD_FILES: {},
        FIELD_LEFT_TO_MERGE: [],
    }
    if holds:
        document[FIELD_HELD_RELEASES] = list(holds)
    return json.dumps(obj=document, sort_keys=True, indent=JSON_INDENT) + LINE_FEED


# --- Files ----------------------------------------------------------------------------------------------------------


def write_text(*, path: Path, text: str) -> None:
    """Write `text` byte for byte, LF line endings, creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=text.encode(encoding=TEXT_ENCODING))


def copy_hooks(*, destination: Path) -> None:
    """A copy of the hooks directory, made as `test_reinject.copy_hooks` makes it."""
    shutil.copytree(src=str(HOOKS_SOURCE), dst=str(destination), ignore=shutil.ignore_patterns(*COPY_IGNORED))
    shutil.copy2(src=str(HOOKS_SOURCE / NOTICE_FILENAME), dst=str(destination / NOTICE_FILENAME))


def state_files(*, common: Path) -> Dict[str, Optional[bytes]]:
    """The stamp's and the result file's bytes in `common`, None for an absent file."""
    return {name: (common / name).read_bytes() if (common / name).is_file() else None for name in STATE_FILENAMES}


def paths_under(*, directory: Path) -> List[str]:
    """Every path under `directory`, as POSIX paths relative to it, sorted."""
    return sorted(path.relative_to(directory).as_posix() for path in directory.rglob(pattern="*"))


def stamp_of(*, common: Path) -> str:
    """The stamp's one line (design D3)."""
    path = common / STAMP_FILENAME
    assert path.is_file(), f"{path} is written after a successful listing (AC-3.5)"
    lines = path.read_text(encoding=TEXT_ENCODING).splitlines()
    assert len(lines) == 1, f"the stamp is one line (design D3): {lines}"
    return lines[0]


def result_record(*, common: Path) -> object:
    path = common / RESULT_FILENAME
    assert path.is_file(), f"{path} is written after a successful listing (AC-3.5)"
    return json.loads(s=path.read_text(encoding=TEXT_ENCODING))


def assert_none_of_the_check_files(*, common: Path, after: str) -> None:
    present = [name for name in CHECK_FILENAMES if (common / name).exists()]
    assert not present, f"{after} writes none of the check's files, but {common} holds {present}"


def assert_no_forge_call(*, calls: Path, after: str) -> None:
    """The stub wrapper's calls file is absent or empty: no issue filed and no forge call (#171 design § End-to-end
    check, step 4)."""
    made = calls.read_text(encoding=TEXT_ENCODING) if calls.is_file() else NO_OUTPUT
    assert made == NO_OUTPUT, f"{after} makes no forge call, but the stub wrapper ran with:\n{made}"


# --- Children -------------------------------------------------------------------------------------------------------


def child_environment() -> Dict[str, str]:
    """This process's environment without any `GIT_` variable, the project-dir variables and `PYTHONPATH`: a `GIT_DIR`
    set by a hook that runs the suite would point a child's git at that hook's repository."""
    return {
        name: value
        for name, value in os.environ.items()
        if not name.upper().startswith(GIT_VARIABLE_PREFIX) and name.upper() not in CHILD_ENVIRONMENT_REMOVED
    }


def run_bounded(
    *, argv: Sequence[str], cwd: Path, stdin_text: str = NO_INPUT, timeout_seconds: float = CHILD_TIMEOUT_SECONDS
) -> subprocess.CompletedProcess[str]:
    """`argv` from `cwd`, `stdin_text` on its standard input, both streams captured as text, bounded; a child that
    overruns its bound fails the row on an assertion."""
    try:
        return subprocess.run(
            args=list(argv),
            cwd=str(cwd),
            env=child_environment(),
            input=stdin_text,
            capture_output=True,
            encoding=TEXT_ENCODING,
            errors=DECODE_ERRORS,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as expired:
        raise AssertionError(f"{list(argv)} in {cwd} did not end within {timeout_seconds} s") from expired


def outcome(*, completed: subprocess.CompletedProcess[str]) -> str:
    return (
        f"{completed.args}: exit {completed.returncode}\n--- stdout\n{completed.stdout}\n--- stderr\n{completed.stderr}"
    )


def assert_check(
    *, completed: subprocess.CompletedProcess[str], exit_status: int, line: str, what: str = "the check"
) -> None:
    """`what` (the check by default) exited `exit_status` and printed exactly the one line `line` (design D6)."""
    assert completed.returncode == exit_status, f"{what} exits {exit_status}; {outcome(completed=completed)}"
    assert completed.stdout.splitlines() == [line], f"{what} prints {line!r} alone; {outcome(completed=completed)}"


def assert_check_failed(
    *, completed: subprocess.CompletedProcess[str], named: Sequence[str], hidden: Sequence[str]
) -> None:
    """The check exited 1, printed nothing on standard output, named each of `named` on standard error, held none of
    `hidden` there and printed no traceback (design D2, D6)."""
    assert completed.returncode == EXIT_ERROR, f"the check exits {EXIT_ERROR}; {outcome(completed=completed)}"
    assert completed.stdout == NO_OUTPUT, f"an error prints nothing on standard output; {outcome(completed=completed)}"
    missing = [text for text in named if text not in completed.stderr]
    assert not missing, f"standard error names {missing}; {outcome(completed=completed)}"
    leaking = [text for text in (*hidden, TRACEBACK) if text in completed.stderr]
    assert not leaking, f"standard error holds {leaking}; {outcome(completed=completed)}"


def flat(*, text: str) -> str:
    return " ".join(text.split())


def update_line(*, started: subprocess.CompletedProcess[str], what: str) -> str:
    """The one `FRAMEWORK UPDATE` line of a session start, after the contract and before the recorded place
    (AC-5.3)."""
    lines = [line for line in started.stdout.splitlines() if UPDATE_HEAD in line]
    assert len(lines) == 1, f"{what} prints one {UPDATE_HEAD} line, not {lines}:\n{started.stdout}"
    at = started.stdout.find(lines[0])
    contract = started.stdout.find(CONTRACT_HEADING)
    place = started.stdout.find(RECORDED_PLACE_HEADING)
    assert 0 <= contract < at, f"{what} prints the line after {CONTRACT_HEADING!r}:\n{started.stdout}"
    assert at < place, f"{what} prints the line before {RECORDED_PLACE_HEADING!r}:\n{started.stdout}"
    return lines[0]


def assert_line_holds(*, line: str, phrases: Sequence[str], what: str) -> None:
    missing = [phrase for phrase in phrases if flat(text=phrase) not in flat(text=line)]
    assert not missing, f"{what}'s {UPDATE_HEAD} line lacks {missing}: {line!r}"


def assert_no_update_line(*, started: subprocess.CompletedProcess[str], what: str) -> None:
    assert UPDATE_HEAD not in started.stdout, f"{what} prints no {UPDATE_HEAD} line (AC-5.3):\n{started.stdout}"
    assert RECORDED_PLACE_HEADING in started.stdout, f"{what} still prints its block (AC-5.4):\n{started.stdout}"


def load_semaphore(*, path: Path) -> ModuleType:
    """`suite_semaphore.py` loaded by path (a plain module: no `sys.modules` entry is needed)."""
    assert path.is_file(), MISSING_SOURCE.format(path=path)
    spec = importlib.util.spec_from_file_location(name=SEMAPHORE_MODULE_NAME, location=path)
    assert spec is not None and spec.loader is not None, f"{path} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    spec.loader.exec_module(module=module)
    for name in (NAME_TRY_LOCK, NAME_UNLOCK):
        assert hasattr(module, name), f"{path} defines no {name}"
    return module


@contextlib.contextmanager
def held_lock(*, semaphore: ModuleType, common: Path) -> Iterator[None]:
    """`<common>/framework-update.lock`, held by this process with `suite_semaphore.try_lock` until the block ends."""
    descriptor = os.open(path=str(common / LOCK_FILENAME), flags=os.O_RDWR | os.O_CREAT, mode=LOCK_FILE_MODE)
    try:
        assert semaphore.try_lock(fd=descriptor), "the test could not take the free lock file"
        yield
    finally:
        semaphore.unlock(fd=descriptor)
        os.close(fd=descriptor)


# --- The fixture ----------------------------------------------------------------------------------------------------


class UpdateProject:
    """The bare framework remote, its publisher and the project of design § End-to-end check, for one client."""

    def __init__(self, *, root: Path, client: Client) -> None:
        self.root = root
        self.client = client
        self.framework = root / FRAMEWORK_DIR_NAME
        self.framework_away = root / FRAMEWORK_AWAY_DIR_NAME
        self.publisher = root / PUBLISHER_DIR_NAME
        self.checkout = root / PROJECT_DIR_NAME
        self.no_hooks = root / NO_HOOKS_DIR_NAME
        self.origin = root / ORIGIN_DIR_NAME
        self.calls = root / CALLS_FILENAME

    def identity(self) -> List[str]:
        """Hooks off, a fixed user, no signing of a commit or a tag, no newline conversion, `main`."""
        options = (
            f"core.hooksPath={self.no_hooks.as_posix()}",
            "user.name=test",
            "user.email=test@example.invalid",
            "commit.gpgsign=false",
            "tag.gpgsign=false",
            "tag.forceSignAnnotated=false",
            "core.autocrlf=false",
            f"init.defaultBranch={TRUNK}",
        )
        return [part for option in options for part in (COMMAND_FLAG, option)]

    def git(self, *, cwd: Path, args: Sequence[str]) -> str:
        """One git command of the fixture; a failure is an assertion that names it."""
        completed = run_bounded(
            argv=[GIT_PROGRAM, *self.identity(), *args], cwd=cwd, timeout_seconds=GIT_TIMEOUT_SECONDS
        )
        assert completed.returncode == GIT_SUCCESS, f"git {' '.join(args)} failed; {outcome(completed=completed)}"
        return completed.stdout

    def build(self, *, update_steps: bool = False) -> UpdateProject:
        """The project's one commit; with `update_steps`, the update step, the stub wrapper and the installer lock on
        the installed release in it too, and the bare `origin` holding its `main` (#171 design § End-to-end check)."""
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        script_sources = (*SCRIPT_SOURCES, ISSUE_SOURCE) if update_steps else SCRIPT_SOURCES
        for source in (*script_sources, HOOKS_SOURCE / self.client.dispatcher, HOOKS_SOURCE / NOTICE_FILENAME):
            assert source.is_file(), MISSING_SOURCE.format(path=source)
        self.root.mkdir(parents=True)
        self.no_hooks.mkdir()
        self.publish()
        self.git(cwd=self.root, args=[*INIT, self.checkout.as_posix()])
        scripts = self.checkout / SCRIPTS_DIR_NAME
        scripts.mkdir()
        for source in script_sources:
            shutil.copyfile(src=str(source), dst=str(scripts / source.name))
        copy_hooks(destination=self.checkout / self.client.hooks_dir)
        write_text(path=self.checkout / GITIGNORE, text=f"{self.client.config_dir}/{AGENT_STATE}/{LINE_FEED}")
        self.write_marker(checkout=self.checkout, tag=INSTALLED_TAG)
        self.write_settings(update={MEMBER_SOURCE_URL: self.framework.as_posix()})
        if update_steps:
            write_text(path=scripts / WRAPPER_FILENAME, text=STUB_WRAPPER.format(calls=self.calls.as_posix()))
            self.write_lock(tag=INSTALLED_TAG)
        self.git(cwd=self.checkout, args=ADD_ALL)
        self.git(cwd=self.checkout, args=[*COMMIT, PROJECT_COMMIT])
        if update_steps:
            self.git(cwd=self.root, args=[*INIT_BARE, self.origin.as_posix()])
            self.git(cwd=self.checkout, args=[*REMOTE_ADD, self.origin.as_posix()])
            self.git(cwd=self.checkout, args=PUSH_TRUNK)
        return self

    def publish(self) -> None:
        """The bare `framework.git`, and a publisher that commits once and pushes the two release tags, annotated,
        and the lightweight `latest`."""
        self.git(cwd=self.root, args=[*INIT_BARE, self.framework.as_posix()])
        self.git(cwd=self.root, args=[*INIT, self.publisher.as_posix()])
        self.git(cwd=self.publisher, args=[*REMOTE_ADD, self.framework.as_posix()])
        write_text(path=self.publisher / PUBLISHED_FILE, text=PUBLISHED_TEXT)
        self.git(cwd=self.publisher, args=ADD_ALL)
        self.git(cwd=self.publisher, args=[*COMMIT, PUBLISHER_COMMIT])
        for tag in PUBLISHED_TAGS:
            self.git(cwd=self.publisher, args=[*TAG_ANNOTATED, TAG_MESSAGE.format(tag=tag), tag])
        self.git(cwd=self.publisher, args=[*TAG_LIGHTWEIGHT, LIGHTWEIGHT_TAG])
        self.git(cwd=self.publisher, args=PUSH_TRUNK_AND_TAGS)

    def publish_tag(self, *, tag: str) -> None:
        """One more annotated tag, pushed by the publisher."""
        self.git(cwd=self.publisher, args=[*TAG_ANNOTATED, TAG_MESSAGE.format(tag=tag), tag])
        self.git(cwd=self.publisher, args=[*PUSH_ONE, f"refs/tags/{tag}"])

    def write_marker(self, *, checkout: Path, tag: str) -> None:
        write_text(path=checkout / self.client.config_dir / MARKER_FILENAME, text=marker_line(tag=tag))

    def write_settings(self, *, update: Mapping[str, object]) -> None:
        """The project's `config/framework.json`, `update` as its `update` object (the other keys at their default)."""
        write_text(path=self.checkout / PROJECT_SETTINGS, text=json_text(document={NAMESPACE_UPDATE: {**update}}))

    def write_lock(self, *, tag: str, holds: Sequence[str] = ()) -> None:
        """The project's installer lock on `tag`, holding `holds` (#171 design D1)."""
        write_text(path=self.checkout / INSTALLER_LOCK, text=lock_text(tag=tag, holds=holds))

    def merge_update(self) -> str:
        """An update merge on `main`: a branch whose one commit moves the marker and the lock to the newer release,
        merged with `--no-ff`. The merge's commit name."""
        self.git(cwd=self.checkout, args=[*CHECKOUT_NEW_BRANCH, UPDATE_BRANCH])
        self.write_marker(checkout=self.checkout, tag=NEWER_TAG)
        self.write_lock(tag=NEWER_TAG)
        self.git(cwd=self.checkout, args=ADD_ALL)
        self.git(cwd=self.checkout, args=[*COMMIT, UPDATE_COMMIT.format(tag=NEWER_TAG)])
        self.git(cwd=self.checkout, args=[*CHECKOUT, TRUNK])
        message = MERGE_COMMIT.format(branch=UPDATE_BRANCH)
        self.git(cwd=self.checkout, args=[*MERGE_NO_FAST_FORWARD, message, UPDATE_BRANCH])
        return self.git(cwd=self.checkout, args=HEAD_COMMIT).strip()

    def roll_back(self, *, merge: str) -> None:
        """`git revert --no-commit -m 1 <merge>`, which gives back the installed release's marker and lock, the lock's
        `held_releases` set to the newer release, `git commit`, and `main` pushed (#171 design § End-to-end check)."""
        self.git(cwd=self.checkout, args=[*REVERT_MAINLINE, merge])
        expected = {
            INSTALLER_LOCK: lock_text(tag=INSTALLED_TAG),
            Path(self.client.config_dir) / MARKER_FILENAME: marker_line(tag=INSTALLED_TAG),
        }
        reverted = {relative: (self.checkout / relative).read_text(encoding=TEXT_ENCODING) for relative in expected}
        assert reverted == expected, f"the revert gives back the installed release's lock and marker: {reverted}"
        self.write_lock(tag=INSTALLED_TAG, holds=(NEWER_TAG,))
        self.git(cwd=self.checkout, args=ADD_ALL)
        self.git(cwd=self.checkout, args=[*COMMIT, ROLLBACK_COMMIT.format(tag=INSTALLED_TAG)])
        self.git(cwd=self.checkout, args=PUSH_TRUNK)

    def common_of(self, *, checkout: Path) -> Path:
        """What `git rev-parse --git-common-dir` names for `checkout`, resolved; a relative answer is relative to
        `checkout`."""
        answer = self.git(cwd=checkout, args=COMMON_DIR).strip()
        return (checkout / answer).resolve()

    def add_worktree(self, *, commit: Optional[str] = None) -> Path:
        """A detached `git worktree add` checkout of `commit`, the project's `HEAD` by default."""
        linked = self.root / LINKED_DIR_NAME
        revision = () if commit is None else (commit,)
        self.git(cwd=self.checkout, args=[*WORKTREE_ADD, linked.as_posix(), *revision])
        return linked

    def check(
        self, *, checkout: Optional[Path] = None, timeout_seconds: float = CHILD_TIMEOUT_SECONDS
    ) -> subprocess.CompletedProcess[str]:
        """`sys.executable scripts/framework_update_check.py` from `checkout` (the project by default)."""
        where = checkout or self.checkout
        assert (where / CHECK_RELATIVE).is_file(), MISSING_SOURCE.format(path=where / CHECK_RELATIVE)
        return run_bounded(argv=[sys.executable, CHECK_RELATIVE.as_posix()], cwd=where, timeout_seconds=timeout_seconds)

    def file_step(self, *, checkout: Optional[Path] = None) -> subprocess.CompletedProcess[str]:
        """`sys.executable scripts/framework_update_issue.py file` from `checkout` (the project by default)."""
        where = checkout or self.checkout
        assert (where / ISSUE_RELATIVE).is_file(), MISSING_SOURCE.format(path=where / ISSUE_RELATIVE)
        return run_bounded(argv=[sys.executable, ISSUE_RELATIVE.as_posix(), STEP_FILE], cwd=where)

    def session_start(self, *, checkout: Optional[Path] = None) -> subprocess.CompletedProcess[str]:
        """The checkout's own session-start dispatcher as a child process, as the harness spawns it; it exits 0."""
        where = checkout or self.checkout
        dispatcher = where / self.client.hooks_dir / self.client.dispatcher
        assert dispatcher.is_file(), MISSING_SOURCE.format(path=dispatcher)
        payload: Dict[str, str] = {
            PAYLOAD_SESSION_ID: SESSION_ID,
            PAYLOAD_CWD: str(where),
            PAYLOAD_EVENT: self.client.start_name,
        }
        if self.client.source is not None:
            payload[PAYLOAD_SOURCE] = self.client.source
        started = run_bounded(
            argv=[sys.executable, str(dispatcher), self.client.start_event],
            cwd=where,
            stdin_text=json.dumps(obj=payload),
        )
        assert started.returncode == EXIT_ALLOW, f"a session start exits 0 (AC-5.4); {outcome(completed=started)}"
        return started


def build_project(*, tmp_path: Path, client: Client = CLAUDE_CLIENT, update_steps: bool = False) -> UpdateProject:
    return UpdateProject(root=tmp_path / E2E_DIR_NAME, client=client).build(update_steps=update_steps)


# --- The scenarios --------------------------------------------------------------------------------------------------


def test_available_then_recorded_then_current(tmp_path: Path) -> None:
    """Scenario 1 (AC-3.1, AC-3.3, AC-3.5, AC-4.2, AC-4.4, AC-4.5, AC-2.2, AC-5.1, AC-5.3): a listing records
    `available`, session start prints the line, a fresh stamp answers from the record with the remote gone, the
    installed release answers `current`, and a stale stamp lists again."""
    project = build_project(tmp_path=tmp_path)
    common = project.common_of(checkout=project.checkout)

    before = stamp_text(moment=utc_now())
    listed = project.check()
    after = stamp_text(moment=utc_now())
    assert_check(completed=listed, exit_status=EXIT_AVAILABLE, line=available_line(source=SOURCE_LISTED))
    stamp = stamp_of(common=common)
    assert before <= stamp <= after, f"the stamp {stamp!r} holds the UTC time of the listing, {before} to {after}"
    record = result_record(common=common)
    assert record == available_record(), f"the result file holds exactly the available record (design D3): {record}"
    written = state_files(common=common)

    started = project.session_start()
    line = update_line(started=started, what="the session start")
    assert_line_holds(
        line=line,
        phrases=(
            UPDATE_AVAILABLE.format(tag=NEWER_TAG),
            UPDATE_CHECKOUT_RUNS.format(local=INSTALLED_TAG),
            INFORMATION_ONLY,
        ),
        what="the session start",
    )

    project.framework.rename(target=project.framework_away)
    from_record = project.check()
    assert_check(completed=from_record, exit_status=EXIT_AVAILABLE, line=available_line(source=recorded(stamp=stamp)))
    assert state_files(common=common) == written, "a fresh stamp beside a valid record writes nothing (AC-2.2)"

    project.write_marker(checkout=project.checkout, tag=NEWER_TAG)
    installed = project.check()
    assert_check(completed=installed, exit_status=EXIT_CURRENT, line=current_line(source=recorded(stamp=stamp)))
    assert state_files(common=common) == written, "a fresh stamp beside a valid record writes nothing (AC-2.2)"
    assert_no_update_line(started=project.session_start(), what="the session start on the installed release")

    project.framework_away.rename(target=project.framework)
    stale = utc_now() - timedelta(hours=INTERVAL_HOURS + STALE_MARGIN_HOURS)
    write_text(path=common / STAMP_FILENAME, text=stamp_text(moment=stale) + LINE_FEED)
    relisted = project.check()
    assert_check(completed=relisted, exit_status=EXIT_CURRENT, line=current_line(source=SOURCE_LISTED))
    current = result_record(common=common)
    expected = {FIELD_STATE: STATE_CURRENT, FIELD_TAG: NEWER_TAG, FIELD_INSTALLED: NEWER_TAG}
    assert current == expected, f"the listing records current (AC-4.2): {current}"


def test_a_release_dated_today_is_held_for_its_cooldown(tmp_path: Path) -> None:
    """Scenario 2 (AC-4.4, AC-4.5, AC-5.3): a release tag dated today is held until its date plus the default
    minimum age, and session start prints no line for it."""
    project = build_project(tmp_path=tmp_path)
    common = project.common_of(checkout=project.checkout)
    today = utc_now().date()
    assert today > NEWER_TAG_DATE, f"today's tag is the newest only after {NEWER_TAG}'s date: {today}"
    tag = f"v{today:{TAG_DATE_FORMAT}}"
    project.publish_tag(tag=tag)
    until = f"{today + timedelta(days=MINIMUM_AGE_DAYS):{UNTIL_FORMAT}}"

    held = project.check()
    assert_check(
        completed=held,
        exit_status=EXIT_HELD,
        line=LINE_COOLDOWN.format(tag=tag, until=until, source=SOURCE_LISTED),
    )
    record = result_record(common=common)
    expected = {
        FIELD_STATE: STATE_HELD,
        FIELD_TAG: tag,
        FIELD_INSTALLED: INSTALLED_TAG,
        FIELD_REASON: REASON_COOLDOWN,
        FIELD_UNTIL: until,
    }
    assert record == expected, f"the result file holds the cooldown record (design D3): {record}"
    assert_no_update_line(started=project.session_start(), what="the session start during the cooldown")


def test_a_record_of_the_update_steps_is_kept(tmp_path: Path) -> None:
    """Scenario 3 (AC-4.3, AC-4.5, AC-5.2, AC-5.3): an `in-progress` record of the update steps for the newest tag
    survives a listing byte for byte, the stamp is written, and session start prints the approval line."""
    project = build_project(tmp_path=tmp_path)
    common = project.common_of(checkout=project.checkout)
    record = {FIELD_STATE: STATE_IN_PROGRESS, FIELD_TAG: NEWER_TAG, FIELD_ISSUE: ISSUE_NUMBER, FIELD_WAITING: True}
    write_text(path=common / RESULT_FILENAME, text=json_text(document=record))
    kept = (common / RESULT_FILENAME).read_bytes()
    assert not (common / STAMP_FILENAME).exists(), "the row starts with no stamp, so the check lists"

    listed = project.check()
    assert_check(
        completed=listed,
        exit_status=EXIT_HELD,
        line=LINE_IN_PROGRESS.format(tag=NEWER_TAG, issue=ISSUE_NUMBER, source=SOURCE_LISTED),
    )
    assert (common / RESULT_FILENAME).read_bytes() == kept, "the record of the update steps is kept (AC-4.3)"
    stamp_of(common=common)

    started = project.session_start()
    line = update_line(started=started, what="the session start")
    assert_line_holds(
        line=line,
        phrases=(UPDATE_WAITING.format(tag=NEWER_TAG, issue=ISSUE_NUMBER), INFORMATION_ONLY),
        what="the session start",
    )


def test_a_reverted_merge_held_by_the_lock_files_no_issue(tmp_path: Path) -> None:
    """Scenario 9 (#171 AC-1.1, AC-1.2, AC-2.1, UB-1, UB-7; design § End-to-end check, steps 1 to 4): with the update
    merge reverted and the lock holding its tag, the check exits 11 with `held <tag>: rolled-back (listed)` and records
    the hold, and `file` has nothing to file; in a linked worktree at the merge's first parent, whose lock holds
    nothing, the check lists `available`, and `file` there reads the hold in the trunk's lock, exits 11 with
    `held <tag>: rolled-back` and records it. The stub wrapper never runs: no issue is filed, no forge call made."""
    project = build_project(tmp_path=tmp_path, update_steps=True)
    common = project.common_of(checkout=project.checkout)
    merge = project.merge_update()
    project.roll_back(merge=merge)
    assert not (common / STAMP_FILENAME).exists(), "the row starts with no stamp, so the check lists"

    held = project.check()
    assert_check(
        completed=held,
        exit_status=EXIT_HELD,
        line=LINE_ROLLED_BACK.format(tag=NEWER_TAG, source=SOURCE_LISTED),
    )
    record = result_record(common=common)
    assert record == rolled_back_record(), f"the result file holds the rolled-back record (AC-1.2): {record}"
    assert_no_forge_call(calls=project.calls, after="the check")
    kept = (common / RESULT_FILENAME).read_bytes()

    nothing = project.file_step()
    assert_check(completed=nothing, exit_status=EXIT_FILE_DONE, line=LINE_NOTHING_TO_FILE, what="file")
    assert (common / RESULT_FILENAME).read_bytes() == kept, "file with no available record writes nothing"
    assert_no_forge_call(calls=project.calls, after="file on the held record")

    linked = project.add_worktree(commit=FIRST_PARENT.format(commit=merge))
    lock = (linked / INSTALLER_LOCK).read_text(encoding=TEXT_ENCODING)
    assert lock == lock_text(tag=INSTALLED_TAG), f"the merge's first parent's lock holds no release: {lock}"
    (common / STAMP_FILENAME).unlink()
    listed = project.check(checkout=linked)
    assert_check(completed=listed, exit_status=EXIT_AVAILABLE, line=available_line(source=SOURCE_LISTED))
    record = result_record(common=common)
    assert record == available_record(), f"a working tree whose lock holds nothing records available: {record}"
    assert_no_forge_call(calls=project.calls, after="the check in the linked worktree")

    filed = project.file_step(checkout=linked)
    assert_check(
        completed=filed,
        exit_status=EXIT_HELD,
        line=LINE_FILE_ROLLED_BACK.format(tag=NEWER_TAG),
        what="file in the linked worktree",
    )
    record = result_record(common=common)
    assert record == rolled_back_record(), f"file records the trunk's hold (AC-2.1): {record}"
    assert_no_forge_call(calls=project.calls, after="file in the linked worktree")


def test_off_and_not_configured_write_nothing(tmp_path: Path) -> None:
    """Scenario 4 (AC-1.3, AC-1.4): `update.mode` `off` beside a URL that names no path exits 13, an empty
    `update.source_url` exits 14, and `<common>` gains none of the three files."""
    project = build_project(tmp_path=tmp_path)
    common = project.common_of(checkout=project.checkout)
    before = paths_under(directory=common)
    missing = project.root / MISSING_FRAMEWORK_DIR_NAME
    assert not missing.exists(), f"{missing} names no path"

    project.write_settings(update={MEMBER_MODE: MODE_OFF, MEMBER_SOURCE_URL: missing.as_posix()})
    off = project.check()
    assert_check(completed=off, exit_status=EXIT_OFF, line=LINE_OFF)
    assert_none_of_the_check_files(common=common, after="update.mode off")

    project.write_settings(update={MEMBER_SOURCE_URL: EMPTY_URL})
    unconfigured = project.check()
    assert_check(completed=unconfigured, exit_status=EXIT_NOT_CONFIGURED, line=LINE_NOT_CONFIGURED)
    assert_none_of_the_check_files(common=common, after="an empty update.source_url")
    assert paths_under(directory=common) == before, f"neither call adds a file to {common}"


def test_a_held_lock_skips_without_waiting(tmp_path: Path) -> None:
    """Scenario 5 (AC-2.4): while the test holds `<common>/framework-update.lock`, the check exits 12 within its
    bound and writes neither the stamp nor the result file."""
    project = build_project(tmp_path=tmp_path)
    common = project.common_of(checkout=project.checkout)
    semaphore = load_semaphore(path=project.checkout / SCRIPTS_DIR_NAME / SEMAPHORE_FILENAME)

    with held_lock(semaphore=semaphore, common=common):
        busy = project.check(timeout_seconds=BUSY_TIMEOUT_SECONDS)
    assert_check(completed=busy, exit_status=EXIT_BUSY, line=LINE_BUSY)
    assert state_files(common=common) == {name: None for name in STATE_FILENAMES}, "a busy call writes nothing"


def test_a_failed_listing_writes_nothing(tmp_path: Path) -> None:
    """Scenario 6 (AC-3.4, AC-1.5): a URL naming a directory that is no repository exits 1, writes no stamp and leaves
    the result file as it was; `ext::sh -c true` is refused before git runs, by the key's name, and `<common>` gains
    no file."""
    project = build_project(tmp_path=tmp_path)
    common = project.common_of(checkout=project.checkout)
    not_a_repository = project.root / NOT_A_REPOSITORY_DIR_NAME
    not_a_repository.mkdir()
    project.write_settings(update={MEMBER_SOURCE_URL: not_a_repository.as_posix()})
    write_text(path=common / RESULT_FILENAME, text=json_text(document=available_record()))
    before = state_files(common=common)
    assert before[STAMP_FILENAME] is None, "the row starts with no stamp, so the check lists"

    failed = project.check()
    assert_check_failed(completed=failed, named=(), hidden=())
    assert state_files(common=common) == before, "a failed listing writes no stamp and keeps the result file (AC-3.4)"

    project.write_settings(update={MEMBER_SOURCE_URL: URL_EXT})
    paths = paths_under(directory=common)
    refused = project.check()
    assert_check_failed(completed=refused, named=(KEY_SOURCE_URL,), hidden=(URL_EXT, GIT_NOT_ALLOWED))
    assert paths_under(directory=common) == paths, f"a refused URL adds no file to {common} (AC-1.5)"
    assert state_files(common=common) == before, "a refused URL writes nothing (AC-1.5)"


def test_a_linked_worktree_shares_the_record(tmp_path: Path) -> None:
    """Scenario 7 (the shared git directory, AC-2.2, AC-5.1): a `git worktree add` checkout answers from the main
    checkout's record and prints its line; with its own marker on the newest release it answers `current`, the main
    checkout still `available`, and the record is untouched."""
    project = build_project(tmp_path=tmp_path)
    common = project.common_of(checkout=project.checkout)
    listed = project.check()
    assert_check(completed=listed, exit_status=EXIT_AVAILABLE, line=available_line(source=SOURCE_LISTED))
    stamp = stamp_of(common=common)
    written = state_files(common=common)

    linked = project.add_worktree()
    assert project.common_of(checkout=linked) == common, "the linked worktree shares the project's git directory"
    shared = project.check(checkout=linked)
    assert_check(completed=shared, exit_status=EXIT_AVAILABLE, line=available_line(source=recorded(stamp=stamp)))
    started = project.session_start(checkout=linked)
    line = update_line(started=started, what="the linked worktree's session start")
    assert_line_holds(
        line=line,
        phrases=(
            UPDATE_AVAILABLE.format(tag=NEWER_TAG),
            UPDATE_CHECKOUT_RUNS.format(local=INSTALLED_TAG),
            INFORMATION_ONLY,
        ),
        what="the linked worktree's session start",
    )

    project.write_marker(checkout=linked, tag=NEWER_TAG)
    linked_current = project.check(checkout=linked)
    assert_check(completed=linked_current, exit_status=EXIT_CURRENT, line=current_line(source=recorded(stamp=stamp)))
    main_again = project.check()
    assert_check(completed=main_again, exit_status=EXIT_AVAILABLE, line=available_line(source=recorded(stamp=stamp)))
    assert state_files(common=common) == written, "answers from the shared record write nothing (AC-2.2)"


def test_kiro_host_prints_the_line(tmp_path: Path) -> None:
    """Scenario 8 (AC-4.2, AC-5.1, design D10): with `.kiro/FRAMEWORK_COMMIT` and `.kiro/hooks-bin` in place of the
    Claude files, the check reads the Kiro marker and `kiro_hooks.py agentSpawn` prints the line; with the Kiro marker
    on the newest release the check answers `current`."""
    project = build_project(tmp_path=tmp_path, client=KIRO_CLIENT)
    common = project.common_of(checkout=project.checkout)
    assert not (project.checkout / CLAUDE_MARKER).exists(), "the Kiro project carries no Claude marker"

    listed = project.check()
    assert_check(completed=listed, exit_status=EXIT_AVAILABLE, line=available_line(source=SOURCE_LISTED))
    stamp = stamp_of(common=common)
    spawned = project.session_start()
    line = update_line(started=spawned, what="agentSpawn")
    assert_line_holds(
        line=line,
        phrases=(
            UPDATE_AVAILABLE.format(tag=NEWER_TAG),
            UPDATE_CHECKOUT_RUNS.format(local=INSTALLED_TAG),
            INFORMATION_ONLY,
        ),
        what="agentSpawn",
    )

    project.write_marker(checkout=project.checkout, tag=NEWER_TAG)
    installed = project.check()
    assert_check(completed=installed, exit_status=EXIT_CURRENT, line=current_line(source=recorded(stamp=stamp)))
    assert_no_update_line(started=project.session_start(), what="agentSpawn on the installed release")
