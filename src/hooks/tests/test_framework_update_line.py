"""Hook rows of issue #90: session start prints one information line from the framework update check's record.

The rows of design § Acceptance Criteria Mapping that task T4 names, with the cases of § Correctness Properties AC-5.1
to AC-5.4 and UB-3 (`.claude/specs/issue-90-daily-update-check/design.md`, D3, D7 and D10). Each fixture is a scratch
`git init` checkout with one commit, whose `.git/` holds the result file the check writes (design D3), or a
`git worktree add` checkout of it. `gate_reinject.update_report` and `gate_reinject.run` run in-process with an empty
environment and a hooks directory that holds no revision notice, as `test_reinject.py` and `test_framework_follow.py`
run the gate. The stale row writes `refs/remotes/origin/main` with `update-ref`, as `test_stop_gates.Freshness` stands
in for a fetch, so nothing reaches a network or this repository. `recording_processes` records every process started
through `subprocess.Popen`, `subprocess.run` or `os.system` while it is active.

`update_report` is a name the change adds: each row reads it only after an `assert hasattr(gate_reinject, ...)` that
names it, so the module always collects and each row is red on that assertion until the gate defines it. The UB-3 row
pins today's behaviour and passes before the change. The expected texts are this module's own literals.
"""

from __future__ import annotations

import contextlib
import importlib.util
import json
import os
import shutil
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, Iterator, List, Mapping, NamedTuple, Optional, Protocol, Sequence, Tuple

import pytest

import gate_reinject
import hooklib as lib

HOOKS_DIR = Path(__file__).resolve().parent.parent
NAME_UPDATE_REPORT = "update_report"
MISSING_UPDATE_REPORT = "gate_reinject defines no update_report (design D7)"

# --- the session start ------------------------------------------------------------------------------------------------
SID = "90abcdef-1111-2222-3333-444455556666"
PAYLOAD_SESSION_ID = "session_id"
PAYLOAD_CWD = "cwd"
PAYLOAD_EVENT = "hook_event_name"
PAYLOAD_SOURCE = "source"
SESSION_START = "SessionStart"
STARTUP = "startup"
NOTICE_FREE_HOOKS = "hooks-without-a-notice"  # the gate's hooks_dir: no REVISION_NOTICE.md, so no notice prints
EXIT_ALLOW = 0

# --- git --------------------------------------------------------------------------------------------------------------
GIT = "git"
GIT_TIMEOUT_SECONDS = 60
GIT_REQUIRED = "git must be on PATH: the fixtures are git checkouts and the session start reads them"
IDENTITY = ("-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false")
#: Each fixture repository's own config, so the gate's git calls see it too (as `test_framework_follow.Checkout`).
REPOSITORY_CONFIG = (
    ("core.autocrlf", "false"),
    ("user.name", "t"),
    ("user.email", "t@t"),
    ("commit.gpgsign", "false"),
    # No detached `git maintenance run --auto` after a commit, whose lock file can vanish while a case copies the
    # template (CI run 52786686214, `test_gate_framework_paths`).
    ("maintenance.auto", "false"),
    ("gc.auto", "0"),
)
HOOKS_PATH_KEY = "core.hooksPath"
NO_HOOKS_SUFFIX = "-no-hooks"
TRUNK = "main"
TRUNK_FULL_REF = "refs/remotes/origin/main"
HEAD = "HEAD"
PARENT_OF_HEAD = "HEAD~1"
GIT_DIRNAME = ".git"
OUTPUT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"

# --- the checkouts ----------------------------------------------------------------------------------------------------
TEMPLATE_PARENT = "update-line"
TEMPLATE_DIR = "template"
MAIN_DIR = "main"
LINKED_DIR = "linked"
GITIGNORE = ".gitignore"
IGNORED_STATE = ".claude/agent-state/\n.kiro/agent-state/\n"
CLAUDE_MARKER = ".claude/FRAMEWORK_COMMIT"
KIRO_MARKER = ".kiro/FRAMEWORK_COMMIT"
MARKER_SHA = "0123456789abcdef0123456789abcdef01234567"  # pragma: allowlist secret
MARKER_DATE = "2026-01-05"

# --- the release tags -------------------------------------------------------------------------------------------------
INSTALLED_TAG = "v2026.01.05"
NEWER_TAG = "v2026.01.06"
OLDER_TAG = "v2026.01.04"
COUNTER_LOW_TAG = "v2026.01.05.2"
COUNTER_HIGH_TAG = "v2026.01.05.10"  # after COUNTER_LOW_TAG as integers, before it as text
NOT_A_RELEASE_TAG = "latest"
TAG_AS_NUMBER = 7
#: Names `RELEASE_TAG_RE` fully matches whose date is no calendar date, so no release tag (requirements Glossary).
MONTH_13_TAG = "v2026.13.45"
THIRTIETH_OF_FEBRUARY_TAG = "v2026.02.30"
NO_CALENDAR_DATE_TAGS: Tuple[Tuple[str, str], ...] = (
    (MONTH_13_TAG, "a-tag-of-month-13-day-45"),
    (THIRTIETH_OF_FEBRUARY_TAG, "a-tag-of-30-february"),
)
LEAP_DAY_TAG = "v2028.02.29"  # 29 February of a leap year: a calendar date

# --- the result file (design D3) --------------------------------------------------------------------------------------
RESULT_FILENAME = "framework-update.json"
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
UNTIL = "2026-01-08"
ISSUE_NUMBER = 7
ISSUE_AS_TEXT = "7"
ISSUE_AS_BOOLEAN = True
ISSUE_ZERO = 0
WAITING_AS_NUMBER = 1
WAITING_AS_TEXT = "true"
JSON_INDENT = 2
LINE_END = "\n"
NOT_JSON = b"{not json"
NOT_UTF8_BYTE = b"\xff"
OPEN_ARRAY = b"["
CLOSE_ARRAY = b"]"
DEEP_NESTING = 200_000

# --- what the gate prints (design D7) ---------------------------------------------------------------------------------
UPDATE_AVAILABLE_LINE = "FRAMEWORK UPDATE: release {tag} is available; this checkout runs {local}."
UPDATE_WAITING_LINE = "FRAMEWORK UPDATE: the update to {tag} waits for approval on issue #{issue}."
UPDATE_IN_PROGRESS_LINE = "FRAMEWORK UPDATE: the update to {tag} is in progress, issue #{issue}."
UPDATE_INFORMATION = " Information only: nothing to do in this session."
NO_RELEASE_TAG = "no release tag"
NOTHING = ""
UPDATE_PREFIX = "FRAMEWORK UPDATE"
STALE_HEAD = "FRAMEWORK STALE"
CONTRACT_HEADING = "## Continuous work is in force"
PLACE_HEADING = "## Your recorded place in the work"

# --- the processes and the settings readers (AC-5.4, UB-1) ------------------------------------------------------------
PROCESS_STARTERS: Tuple[Tuple[ModuleType, str], ...] = ((subprocess, "Popen"), (subprocess, "run"), (os, "system"))
ARGUMENT_ARGS = "args"
ARGUMENT_COMMAND = "command"
SETTINGS_MODULE_FUNCTION = "_settings_module"
DELIVERY_SETTINGS_FUNCTION = "delivery_settings"

# --- the delivery settings (UB-3) -------------------------------------------------------------------------------------
#: The accessor the hooks load by path from `<project_dir>/scripts/`: this repository's product file, else (the suite
#: installed as `.claude/hooks/tests/`) the project's installed copy, as `test_delivery_gates.ACCESSOR_SOURCES`.
ACCESSOR_NAME = "framework_settings.py"
ACCESSOR_SOURCES = (
    HOOKS_DIR.parent / "payload" / "scripts" / ACCESSOR_NAME,
    HOOKS_DIR.parents[1] / "scripts" / ACCESSOR_NAME,
)
LOADED_ACCESSOR_NAME = "_test_framework_update_line_framework_settings"
SCRIPTS_DIR = "scripts"
PROJECT_DIR = "project"
DELIVERY_FILE = "config/delivery.json"
GITLAB_FILE = "config/gitlab.json"
MERGE = "merge"
VERIFICATION = "verification"
TRUNK_KEY = "trunk"
HOST_KEY = "host"
STEWARD = "steward"
#: Today's delivery defaults, as `test_delivery_gates.TODAYS_DELIVERY_DEFAULTS` holds them.
TODAYS_DELIVERY_DEFAULTS = {MERGE: "direct", VERIFICATION: "session", TRUNK_KEY: TRUNK, HOST_KEY: ""}
BROKEN_JSON = b"{not json"


# =====================================================================================================================
# Records, markers and the expected texts
# =====================================================================================================================


def marker_text(tag: str) -> str:
    """The marker's one line, `<sha> <YYYY-MM-DD> <release tag>` (requirements Glossary "Marker")."""
    return f"{MARKER_SHA} {MARKER_DATE} {tag}{LINE_END}"


INSTALLED_MARKER = marker_text(tag=INSTALLED_TAG)
TAGLESS_MARKER = marker_text(tag=NOT_A_RELEASE_TAG)


def record_bytes(record: object) -> bytes:
    """The result file as the check writes it: `json.dumps(..., indent=2)` and an LF (design D3)."""
    return (json.dumps(obj=record, indent=JSON_INDENT) + LINE_END).encode(encoding=OUTPUT_ENCODING)


def available_record(tag: object, installed: str = INSTALLED_TAG) -> Dict[str, object]:
    return {FIELD_STATE: STATE_AVAILABLE, FIELD_TAG: tag, FIELD_INSTALLED: installed}


def in_progress_record(tag: str = NEWER_TAG, issue: object = ISSUE_NUMBER, waiting: object = True) -> Dict[str, object]:
    return {FIELD_STATE: STATE_IN_PROGRESS, FIELD_TAG: tag, FIELD_ISSUE: issue, FIELD_WAITING: waiting}


def held_record(reason: str) -> Dict[str, object]:
    """A `held` record of the update steps (design D3: `tag` and `reason` alone)."""
    return {FIELD_STATE: STATE_HELD, FIELD_TAG: NEWER_TAG, FIELD_REASON: reason}


def cooldown_record() -> Dict[str, object]:
    """A `held` record the check writes for a release inside its cooldown (design D3)."""
    return {
        FIELD_STATE: STATE_HELD,
        FIELD_TAG: NEWER_TAG,
        FIELD_INSTALLED: INSTALLED_TAG,
        FIELD_REASON: REASON_COOLDOWN,
        FIELD_UNTIL: UNTIL,
    }


def report_text(line: str) -> str:
    """What `update_report` returns for a line: the line, `UPDATE_INFORMATION` and an LF (design D7)."""
    return line + UPDATE_INFORMATION + LINE_END


def available_text(tag: str, local: str) -> str:
    return report_text(line=UPDATE_AVAILABLE_LINE.format(tag=tag, local=local))


def not_utf8_tag_record() -> bytes:
    """An `available` record whose `tag` is NEWER_TAG followed by a byte that is not UTF-8."""
    tag = NEWER_TAG.encode(encoding=OUTPUT_ENCODING)
    return record_bytes(record=available_record(tag=NEWER_TAG)).replace(tag, tag + NOT_UTF8_BYTE)


DEEP_ARRAY = OPEN_ARRAY * DEEP_NESTING + CLOSE_ARRAY * DEEP_NESTING


class Case(NamedTuple):
    """One session start: the result file, the working tree's markers, the host, and what `update_report` returns."""

    name: str
    record: Optional[bytes]  # the bytes of `<main>/.git/framework-update.json`; None: no file
    expected: str
    host: lib.Host = lib.CLAUDE
    claude_marker: Optional[str] = INSTALLED_MARKER  # `.claude/FRAMEWORK_COMMIT` in the working tree; None: no file
    kiro_marker: Optional[str] = None  # `.kiro/FRAMEWORK_COMMIT` in the working tree; None: no file
    linked: bool = False  # the session starts in a `git worktree add` checkout of the main checkout


AVAILABLE_CASE = Case(
    name="available-for-a-tag-newer-than-the-marker",
    record=record_bytes(record=available_record(tag=NEWER_TAG)),
    expected=available_text(tag=NEWER_TAG, local=INSTALLED_TAG),
)
LINKED_CASE = Case(
    name="a-linked-worktree-reads-the-main-checkouts-record",
    record=record_bytes(record=available_record(tag=NEWER_TAG)),
    expected=available_text(tag=NEWER_TAG, local=INSTALLED_TAG),
    linked=True,
)
KIRO_CASE = Case(
    name="kiro-compares-the-kiro-marker",
    record=record_bytes(record=available_record(tag=NEWER_TAG)),
    expected=available_text(tag=NEWER_TAG, local=INSTALLED_TAG),
    host=lib.KIRO,
    claude_marker=marker_text(tag=NEWER_TAG),  # read under Claude, it would make the record no news
    kiro_marker=INSTALLED_MARKER,
)
LINE_CASES = (
    AVAILABLE_CASE,
    Case(
        name="available-without-a-marker",
        record=record_bytes(record=available_record(tag=NEWER_TAG)),
        expected=available_text(tag=NEWER_TAG, local=NO_RELEASE_TAG),
        claude_marker=None,
    ),
    Case(
        name="available-beside-a-marker-without-a-release-tag",
        record=record_bytes(record=available_record(tag=NEWER_TAG)),
        expected=available_text(tag=NEWER_TAG, local=NO_RELEASE_TAG),
        claude_marker=TAGLESS_MARKER,
    ),
    Case(
        name="available-for-a-counter-greater-as-an-integer",
        record=record_bytes(record=available_record(tag=COUNTER_HIGH_TAG, installed=COUNTER_LOW_TAG)),
        expected=available_text(tag=COUNTER_HIGH_TAG, local=COUNTER_LOW_TAG),
        claude_marker=marker_text(tag=COUNTER_LOW_TAG),
    ),
    Case(
        name="available-for-a-leap-day-tag",
        record=record_bytes(record=available_record(tag=LEAP_DAY_TAG)),
        expected=available_text(tag=LEAP_DAY_TAG, local=INSTALLED_TAG),
    ),
    Case(
        name="in-progress-waiting-for-approval",
        record=record_bytes(record=in_progress_record(waiting=True)),
        expected=report_text(line=UPDATE_WAITING_LINE.format(tag=NEWER_TAG, issue=ISSUE_NUMBER)),
    ),
    Case(
        name="in-progress-not-waiting",
        record=record_bytes(record=in_progress_record(waiting=False)),
        expected=report_text(line=UPDATE_IN_PROGRESS_LINE.format(tag=NEWER_TAG, issue=ISSUE_NUMBER)),
    ),
    LINKED_CASE,
    KIRO_CASE,
)

DEEP_ARRAY_CASE = "a-deeply-nested-array"
SILENT_CASES = (
    Case(
        name="current",
        record=record_bytes(record={FIELD_STATE: STATE_CURRENT, FIELD_TAG: NEWER_TAG, FIELD_INSTALLED: INSTALLED_TAG}),
        expected=NOTHING,
    ),
    Case(name="held-for-its-cooldown", record=record_bytes(record=cooldown_record()), expected=NOTHING),
    Case(name="held-skipped", record=record_bytes(record=held_record(reason=REASON_SKIPPED)), expected=NOTHING),
    Case(name="held-by-a-hold-label", record=record_bytes(record=held_record(reason=REASON_HOLD)), expected=NOTHING),
    Case(
        name="an-unknown-state",
        record=record_bytes(record={**available_record(tag=NEWER_TAG), FIELD_STATE: STATE_BOGUS}),
        expected=NOTHING,
    ),
    Case(
        name="a-tag-that-is-no-release-tag",
        record=record_bytes(record=available_record(tag=NOT_A_RELEASE_TAG)),
        expected=NOTHING,
    ),
    Case(
        name="a-tag-that-is-a-number",
        record=record_bytes(record=available_record(tag=TAG_AS_NUMBER)),
        expected=NOTHING,
    ),
    # Beside INSTALLED_MARKER, an older marker: each record prints its line for a calendar-dated tag (LINE_CASES).
    *(
        Case(name=f"available-for-{ident}", record=record_bytes(record=available_record(tag=tag)), expected=NOTHING)
        for tag, ident in NO_CALENDAR_DATE_TAGS
    ),
    *(
        Case(
            name=f"in-progress-for-{ident}",
            record=record_bytes(record=in_progress_record(tag=tag, issue=ISSUE_NUMBER, waiting=True)),
            expected=NOTHING,
        )
        for tag, ident in NO_CALENDAR_DATE_TAGS
    ),
    Case(
        name="no-tag",
        record=record_bytes(record={FIELD_STATE: STATE_AVAILABLE, FIELD_INSTALLED: INSTALLED_TAG}),
        expected=NOTHING,
    ),
    Case(
        name="available-for-the-markers-own-tag",
        record=record_bytes(record=available_record(tag=INSTALLED_TAG)),
        expected=NOTHING,
    ),
    Case(
        name="available-for-a-tag-older-than-the-marker",
        record=record_bytes(record=available_record(tag=OLDER_TAG)),
        expected=NOTHING,
    ),
    Case(
        name="in-progress-for-the-markers-own-tag",
        record=record_bytes(record=in_progress_record(tag=INSTALLED_TAG)),
        expected=NOTHING,
    ),
    Case(
        name="an-issue-that-is-text",
        record=record_bytes(record=in_progress_record(issue=ISSUE_AS_TEXT)),
        expected=NOTHING,
    ),
    Case(
        name="an-issue-that-is-a-boolean",
        record=record_bytes(record=in_progress_record(issue=ISSUE_AS_BOOLEAN)),
        expected=NOTHING,
    ),
    Case(
        name="an-issue-of-zero",
        record=record_bytes(record=in_progress_record(issue=ISSUE_ZERO)),
        expected=NOTHING,
    ),
    Case(
        name="a-waiting-flag-that-is-a-number",
        record=record_bytes(record=in_progress_record(waiting=WAITING_AS_NUMBER)),
        expected=NOTHING,
    ),
    Case(
        name="a-waiting-flag-that-is-text",
        record=record_bytes(record=in_progress_record(waiting=WAITING_AS_TEXT)),
        expected=NOTHING,
    ),
    Case(name="a-file-that-is-not-json", record=NOT_JSON, expected=NOTHING),
    Case(name="a-tag-holding-a-byte-that-is-not-utf-8", record=not_utf8_tag_record(), expected=NOTHING),
    Case(name=DEEP_ARRAY_CASE, record=DEEP_ARRAY, expected=NOTHING),
    Case(
        name="an-array",
        record=record_bytes(record=[available_record(tag=NEWER_TAG)]),
        expected=NOTHING,
    ),
    Case(name="no-file", record=None, expected=NOTHING),
    Case(
        name="kiro-whose-marker-names-the-records-tag",
        record=record_bytes(record=available_record(tag=NEWER_TAG)),
        expected=NOTHING,
        host=lib.KIRO,
        claude_marker=INSTALLED_MARKER,  # read under Claude, it would make the record news
        kiro_marker=marker_text(tag=NEWER_TAG),
    ),
)
#: The sessions the process and settings row starts: a main checkout, a linked worktree and a Kiro checkout.
QUIET_CASES = (AVAILABLE_CASE, LINKED_CASE, KIRO_CASE)


def case_ids(cases: Sequence[Case]) -> List[str]:
    return [case.name for case in cases]


# =====================================================================================================================
# Checkouts
# =====================================================================================================================


def write_bytes(path: Path, data: bytes) -> None:
    """Write `data` byte for byte, creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def write_marker(path: Path, text: Optional[str]) -> None:
    """Write the marker `path` holds; None removes it."""
    if text is None:
        if path.is_file():
            path.unlink()
        return
    write_bytes(path=path, data=text.encode(encoding=OUTPUT_ENCODING))


class Checkout:
    """A main checkout (`.git` is a directory). Every git call carries the identity options and an empty hooks
    directory, as `test_framework_follow.Checkout` does: a machine-wide hook must not run against a fixture."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.no_hooks = root.parent / f"{root.name}{NO_HOOKS_SUFFIX}"

    def git(self, args: Sequence[str]) -> str:
        """A git call in this checkout; it must exit 0."""
        completed = subprocess.run(
            args=[GIT, "-C", str(self.root), *IDENTITY, "-c", f"{HOOKS_PATH_KEY}={self.no_hooks.as_posix()}", *args],
            capture_output=True,
            encoding=OUTPUT_ENCODING,
            errors=DECODE_ERRORS,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
        assert completed.returncode == 0, (
            f"git {' '.join(args)} exited {completed.returncode}: {completed.stdout}{completed.stderr}"
        )
        return completed.stdout

    def init(self) -> Checkout:
        """`git init -b main` and the repository's own config; git asserted on PATH, never skipped."""
        assert shutil.which(cmd=GIT) is not None, GIT_REQUIRED
        self.root.mkdir(parents=True)
        self.no_hooks.mkdir(exist_ok=True)
        self.git(args=("init", "-q", "-b", TRUNK))
        for name, value in (*REPOSITORY_CONFIG, (HOOKS_PATH_KEY, self.no_hooks.as_posix())):
            self.git(args=("config", name, value))
        return self

    def write(self, files: Mapping[str, str]) -> None:
        for relative, text in files.items():
            write_bytes(path=self.root / relative, data=text.encode(encoding=OUTPUT_ENCODING))

    def commit(self, message: str) -> None:
        self.git(args=("add", "-A"))
        self.git(args=("commit", "-q", "-m", message))

    def add_worktree(self, path: Path) -> None:
        """A linked worktree of this checkout at `path` (its `.git` is a file naming `.git/worktrees/<name>`)."""
        self.no_hooks.mkdir(exist_ok=True)
        self.git(args=("worktree", "add", "--detach", str(path)))


@pytest.fixture(scope="module")
def template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """One commit holding the `.gitignore` of the agent state and `.claude/FRAMEWORK_COMMIT` naming INSTALLED_TAG;
    each case works on a copy of it."""
    checkout = Checkout(root=tmp_path_factory.mktemp(basename=TEMPLATE_PARENT) / TEMPLATE_DIR).init()
    checkout.write(files={GITIGNORE: IGNORED_STATE, CLAUDE_MARKER: INSTALLED_MARKER})
    checkout.commit(message="checkout")
    return checkout.root


def prepared(case: Case, template: Path, base: Path) -> Path:
    """A copy of the template at `<base>/main`, the case's result file in its `.git/`, a linked worktree of it when
    the case asks for one, and the case's markers in the working tree the session starts in; -> that working tree."""
    main = base / MAIN_DIR
    shutil.copytree(src=str(template), dst=str(main))
    project = main
    if case.linked:
        project = base / LINKED_DIR
        Checkout(root=main).add_worktree(path=project)
        assert (project / GIT_DIRNAME).is_file(), f"a linked worktree's {GIT_DIRNAME} is a file: {project}"
    write_marker(path=project / CLAUDE_MARKER, text=case.claude_marker)
    write_marker(path=project / KIRO_MARKER, text=case.kiro_marker)
    if case.record is not None:
        write_bytes(path=main / GIT_DIRNAME / RESULT_FILENAME, data=case.record)
    return project


def notice_free_hooks(base: Path) -> Path:
    """A hooks directory holding no revision notice, so the session start's text is the gate's own."""
    hooks_dir = base / NOTICE_FREE_HOOKS
    hooks_dir.mkdir(exist_ok=True)
    return hooks_dir


def session_context(project: Path, host: lib.Host, hooks_dir: Path) -> lib.Context:
    """A session start of `host` in `project`, with no environment of the host session."""
    payload: Dict[str, str] = {
        PAYLOAD_SESSION_ID: SID,
        PAYLOAD_CWD: project.as_posix(),
        PAYLOAD_EVENT: SESSION_START,
        PAYLOAD_SOURCE: STARTUP,
    }
    return lib.Context(
        payload=lib.Payload.parse(text=json.dumps(obj=payload)),
        host=host,
        environ={},
        hooks_dir=hooks_dir,
        cwd=project,
    )


# =====================================================================================================================
# The gate's new function, the process recorder and the settings readers
# =====================================================================================================================


class UpdateReport(Protocol):
    """`gate_reinject.update_report` (design D7)."""

    def __call__(self, ctx: lib.Context) -> str: ...


def the_update_report() -> UpdateReport:
    """`gate_reinject.update_report`, read after an assertion that names it."""
    assert hasattr(gate_reinject, NAME_UPDATE_REPORT), MISSING_UPDATE_REPORT
    report: UpdateReport = getattr(gate_reinject, NAME_UPDATE_REPORT)
    return report


class StartedProcess(NamedTuple):
    starter: str  # the name of the function that was called: Popen, run or system
    command: str


def recording(starter: str, real: Callable[..., Any], started: List[StartedProcess]) -> Callable[..., Any]:
    """`real`, made to record each call in `started` first."""

    def record_then_start(*args: Any, **kwargs: Any) -> Any:
        command = args[0] if args else kwargs.get(ARGUMENT_ARGS, kwargs.get(ARGUMENT_COMMAND, NOTHING))
        started.append(StartedProcess(starter=starter, command=str(command)))
        return real(*args, **kwargs)

    return record_then_start


@contextlib.contextmanager
def recording_processes() -> Iterator[List[StartedProcess]]:
    """Every process started through `subprocess.Popen`, `subprocess.run` or `os.system` inside the block."""
    started: List[StartedProcess] = []
    with pytest.MonkeyPatch.context() as patch:
        for module, name in PROCESS_STARTERS:
            patch.setattr(
                target=module, name=name, value=recording(starter=name, real=getattr(module, name), started=started)
            )
        yield started


class SettingsReads:
    """Takes the place of `hooklib._settings_module` and `hooklib.delivery_settings`, recording each call."""

    def __init__(self) -> None:
        self.calls: List[str] = []

    def settings_module(self, project_dir: Path) -> Optional[ModuleType]:
        self.calls.append(f"{SETTINGS_MODULE_FUNCTION}({project_dir})")
        return None

    def delivery_settings(self, project_dir: Path) -> Dict[str, str]:
        self.calls.append(f"{DELIVERY_SETTINGS_FUNCTION}({project_dir})")
        return dict(lib.DELIVERY_DEFAULTS)


def assert_the_block(stdout: str, what: str) -> None:
    """The session start still prints the contract and the recorded place (design D7, AC-5.4)."""
    for heading in (CONTRACT_HEADING, PLACE_HEADING):
        assert heading in stdout, f"{what}: the session start prints {heading!r}:\n{stdout}"


# =====================================================================================================================
# AC-5.1, AC-5.2 — the line for each record
# =====================================================================================================================


@pytest.mark.parametrize(argnames="case", argvalues=LINE_CASES, ids=case_ids(cases=LINE_CASES))
def test_the_line_for_each_record(case: Case, template: Path, tmp_path: Path) -> None:
    """AC-5.1, AC-5.2: `available` for a tag newer than the marker, a leap-day tag included, gives the available line
    with the marker's tag, or `no release tag` without one; `in-progress` gives the waiting or the in-progress line by
    `waiting_for_approval`. A linked worktree reads the main checkout's record, and under `lib.KIRO` the marker read
    is `.kiro/FRAMEWORK_COMMIT`. The session start prints the line once, before the recorded place."""
    report = the_update_report()
    project = prepared(case=case, template=template, base=tmp_path)
    hooks_dir = notice_free_hooks(base=tmp_path)
    answer = report(ctx=session_context(project=project, host=case.host, hooks_dir=hooks_dir))
    assert answer == case.expected, f"{case.name}: update_report returned {answer!r}, not {case.expected!r}"
    started = gate_reinject.run(ctx=session_context(project=project, host=case.host, hooks_dir=hooks_dir))
    assert started.exit_code == EXIT_ALLOW, f"{case.name}: the session start exits 0, not {started.exit_code}"
    assert_the_block(stdout=started.stdout, what=case.name)
    assert started.stdout.count(case.expected) == 1, f"{case.name}: the line prints once:\n{started.stdout}"
    assert started.stdout.index(case.expected) < started.stdout.index(PLACE_HEADING), (
        f"{case.name}: the line prints before {PLACE_HEADING!r}:\n{started.stdout}"
    )


# =====================================================================================================================
# AC-5.3 — where the line prints
# =====================================================================================================================


def test_the_line_sits_after_the_framework_report(tmp_path: Path) -> None:
    """AC-5.3: with a fetched `refs/remotes/origin/main` carrying a newer marker, the session start prints the
    framework report (`FRAMEWORK STALE`), then the line ending with `UPDATE_INFORMATION`, then the recorded place."""
    report = the_update_report()
    checkout = Checkout(root=tmp_path / MAIN_DIR).init()
    checkout.write(files={GITIGNORE: IGNORED_STATE, CLAUDE_MARKER: INSTALLED_MARKER})
    checkout.commit(message="checkout")
    checkout.write(files={CLAUDE_MARKER: marker_text(tag=NEWER_TAG)})
    checkout.commit(message="release")
    checkout.git(args=("update-ref", TRUNK_FULL_REF, HEAD))  # stands in for a fetch: the tracking ref is read
    checkout.git(args=("reset", "-q", "--hard", PARENT_OF_HEAD))  # the checkout stays on the installed release
    write_bytes(
        path=checkout.root / GIT_DIRNAME / RESULT_FILENAME,
        data=record_bytes(record=available_record(tag=NEWER_TAG)),
    )
    hooks_dir = notice_free_hooks(base=tmp_path)
    expected = available_text(tag=NEWER_TAG, local=INSTALLED_TAG)
    answer = report(ctx=session_context(project=checkout.root, host=lib.CLAUDE, hooks_dir=hooks_dir))
    assert answer == expected, f"update_report returned {answer!r}, not {expected!r}"
    framework = gate_reinject.framework_report(
        ctx=session_context(project=checkout.root, host=lib.CLAUDE, hooks_dir=hooks_dir)
    ).text
    assert STALE_HEAD in framework, f"the fixture's fetched trunk carries a newer marker: {framework!r}"

    started = gate_reinject.run(ctx=session_context(project=checkout.root, host=lib.CLAUDE, hooks_dir=hooks_dir))
    stdout = started.stdout
    assert started.exit_code == EXIT_ALLOW, f"the session start exits 0, not {started.exit_code}"
    assert stdout.count(framework) == 1, f"the framework report prints once:\n{stdout}"
    assert stdout.count(UPDATE_PREFIX) == 1, f"one {UPDATE_PREFIX} line:\n{stdout}"
    framework_end = stdout.index(framework) + len(framework)
    line_at = stdout.find(expected)
    assert line_at >= framework_end, f"the line {expected!r} prints after the framework report:\n{stdout}"
    assert line_at + len(expected) <= stdout.find(PLACE_HEADING), (
        f"the line {expected!r} prints before {PLACE_HEADING!r}:\n{stdout}"
    )


# =====================================================================================================================
# AC-5.3, AC-5.4 — no line for anything else
# =====================================================================================================================


@pytest.mark.parametrize(argnames="case", argvalues=SILENT_CASES, ids=case_ids(cases=SILENT_CASES))
def test_no_line_for_anything_else(case: Case, template: Path, tmp_path: Path) -> None:
    """AC-5.3, AC-5.4: `current`, `held`, an unknown state, a tag that is no release tag, a number or absent, an
    `available` or `in-progress` record whose tag matches the release-tag pattern but holds no calendar date (month 13,
    30 February) beside an older marker, a record for the marker's own tag or an older one, an `issue` of `"7"`,
    `True` or `0`, a non-boolean `waiting_for_approval`, a file that is not JSON, a tag holding a byte that is not
    UTF-8, a deeply nested array, an array and no file at all give no line, and the session start still prints its
    block and exits 0. Under `lib.KIRO` a `.kiro` marker naming the record's tag gives none either."""
    report = the_update_report()
    if case.name == DEEP_ARRAY_CASE:
        with pytest.raises(expected_exception=RecursionError):
            json.loads(s=DEEP_ARRAY)
    project = prepared(case=case, template=template, base=tmp_path)
    hooks_dir = notice_free_hooks(base=tmp_path)
    answer = report(ctx=session_context(project=project, host=case.host, hooks_dir=hooks_dir))
    assert answer == NOTHING, f"{case.name}: update_report returned {answer!r}, not an empty text"
    started = gate_reinject.run(ctx=session_context(project=project, host=case.host, hooks_dir=hooks_dir))
    assert started.exit_code == EXIT_ALLOW, f"{case.name}: the session start exits 0, not {started.exit_code}"
    assert_the_block(stdout=started.stdout, what=case.name)
    assert UPDATE_PREFIX not in started.stdout, f"{case.name}: no {UPDATE_PREFIX} line:\n{started.stdout}"


# =====================================================================================================================
# AC-5.4, UB-1 — no process, no settings read
# =====================================================================================================================


def test_the_line_starts_no_process_and_reads_no_settings(
    template: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-5.4, UB-1: in a main checkout, a linked worktree and a Kiro checkout, `update_report` returns its line,
    starts no process, and calls neither `lib._settings_module` nor `lib.delivery_settings`."""
    report = the_update_report()
    hooks_dir = notice_free_hooks(base=tmp_path)
    contexts = [
        session_context(
            project=prepared(case=case, template=template, base=tmp_path / case.name),
            host=case.host,
            hooks_dir=hooks_dir,
        )
        for case in QUIET_CASES
    ]
    reads = SettingsReads()
    monkeypatch.setattr(target=lib, name=SETTINGS_MODULE_FUNCTION, value=reads.settings_module)
    monkeypatch.setattr(target=lib, name=DELIVERY_SETTINGS_FUNCTION, value=reads.delivery_settings)
    with recording_processes() as started:
        answers = [report(ctx=ctx) for ctx in contexts]
    assert answers == [case.expected for case in QUIET_CASES], f"each session gets its line: {answers}"
    assert started == [], f"update_report starts no process: {started}"
    assert reads.calls == [], f"update_report reads no settings: {reads.calls}"


# =====================================================================================================================
# UB-3 — the delivery settings read the delivery namespace alone (today's behaviour)
# =====================================================================================================================


def accessor_source() -> Path:
    """The accessor to install: the first of ACCESSOR_SOURCES that exists; an assertion names both otherwise."""
    for candidate in ACCESSOR_SOURCES:
        if candidate.is_file():
            return candidate
    raise AssertionError(f"no settings accessor at {ACCESSOR_SOURCES[0]} or at {ACCESSOR_SOURCES[1]}")


def load_accessor(path: Path) -> ModuleType:
    """The accessor loaded by path under a private name, with no `sys.modules` entry, as the hooks load it."""
    spec = importlib.util.spec_from_file_location(name=LOADED_ACCESSOR_NAME, location=path)
    assert spec is not None and spec.loader is not None, f"{path} cannot be loaded as a module"
    module = importlib.util.module_from_spec(spec=spec)
    spec.loader.exec_module(module=module)
    return module


def test_delivery_settings_read_the_delivery_namespace_alone(tmp_path: Path) -> None:
    """UB-3: with a legacy `config/delivery.json` naming `steward` beside a broken `config/gitlab.json`, which a read
    of the `gitlab` namespace refuses, `lib.delivery_settings` answers `steward` and today's other defaults."""
    project = tmp_path / PROJECT_DIR
    installed = project / SCRIPTS_DIR / ACCESSOR_NAME
    installed.parent.mkdir(parents=True)
    shutil.copyfile(src=accessor_source(), dst=installed)
    write_bytes(path=project / DELIVERY_FILE, data=json.dumps(obj={MERGE: STEWARD}).encode(encoding=OUTPUT_ENCODING))
    write_bytes(path=project / GITLAB_FILE, data=BROKEN_JSON)
    accessor = load_accessor(path=installed)
    with pytest.raises(expected_exception=accessor.SettingsError):
        accessor.read_settings(root=project, namespaces=(accessor.NAMESPACE_GITLAB,))
    settings = lib.delivery_settings(project_dir=project)
    assert settings == {**TODAYS_DELIVERY_DEFAULTS, MERGE: STEWARD}, settings
