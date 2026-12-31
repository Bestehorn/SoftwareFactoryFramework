"""The fleet gates of issue #106 against a stopped live fleet leg: the stop-failure recorder (design D4) and, on the
same arena, the cooperative fleet stop gate (design D5).

Every test injects its host root under `tmp_path` (`Context(host_root=...)`, `hooks.dispatch(..., host_root=...)`),
seeds the keeper heartbeat, the ownership record and the stop file through `fleet_heartbeat_path`, `fleet_record_path`
and `fleet_stop_path`, sets no environment variable and passes `environ={}`; afterwards it asserts that the host root
holds only the seeded files (UB-5). The not-owned causes are #104's seven, each one edit of the seeded host root, plus
an unresolvable root (`Path.home` raising). This module ships to every project (`.claude/hooks/tests/`), so it imports
pytest, the standard library and the `src/hooks/` modules it tests only: its causes and its decision-log reader are its
own. Each stop-gate test loads `gate_fleet_stop` by path, as `test_gate_framework_paths.load_gate` loads its gate.
"""

from __future__ import annotations

import datetime as dt
import errno
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Set, Tuple, Type

import pytest

import gate_stop_failure
import hooklib as lib
import hooks

HOOKS_DIR = Path(__file__).resolve().parent.parent

# --- the session, the keeper and the leg's run ------------------------------------------------------------------------
SID = "c0de1060-1111-2222-3333-444455556666"
RUN8 = lib.session_run_id(session=SID)
OTHER_SID = "ffff9999-1111-2222-3333-444455556666"
KEEPER_ID = "keeper-1060"
OTHER_KEEPER_ID = "keeper-0c41"
FLEET_MODE = "SINGLE_ISSUE_FLEET"
SINGLE_ISSUE_MODE = "SINGLE_ISSUE"
#: The MODEs of a live leg whose API error queues no resume: the fleet mode, and one that is not (design D4: no MODE
#: test applies, so a keeper-owned session whose run lost its MODE is still the keeper's to resume).
LIVE_LEG_MODES = (FLEET_MODE, SINGLE_ISSUE_MODE)
LEG_PHASE = "FIX"
LEG_ISSUE = "106"
LEG_BRANCH = "issue-106-fleet-gate-branches"
#: The registry entry's fields (`hooklib.registry_lookup` reads them) and the run's declared state directory.
REGISTRY_SESSION_ID = "session_id"
REGISTRY_RUN_ID = "run_id"
REGISTRY_STATE_DIR = "state_dir"
STOP_FILE_TEXT = "the keeper under test asks this leg to stop\n"

# --- the arena's directories under tmp_path ---------------------------------------------------------------------------
ARENA_DIRNAME = "arena"
HOST_ROOT_DIRNAME = "host-root"
EMPTY_HOST_ROOT_DIRNAME = "empty-host-root"
OTHER_PROJECT_DIRNAME = "other-project"

# --- the not-owned causes ---------------------------------------------------------------------------------------------
NOT_JSON = "{not json"
#: A minute past the staleness bound, so the beat is stale however long the row takes.
STALE_AGE_SECONDS = lib.FLEET_HEARTBEAT_STALE_SECONDS + 60
#: The eighth cause: no host root injected while `Path.home` raises, so `host_root_or_none` answers None.
UNRESOLVABLE_ROOT = "unresolvable root"
HOME_FUNCTION = "home"
HOME_UNRESOLVABLE = "no home directory under test"

# --- the StopFailure payload ------------------------------------------------------------------------------------------
STOP_FAILURE_EVENT = "stop-failure"
STOP_FAILURE_EVENT_NAME = "StopFailure"
PAYLOAD_SESSION_ID = "session_id"
PAYLOAD_CWD = "cwd"
PAYLOAD_EVENT_NAME = "hook_event_name"
PAYLOAD_ERROR = "error"
PAYLOAD_ERROR_DETAILS = "error_details"
PAYLOAD_LAST_MESSAGE = "last_assistant_message"
#: A resumable error (not in `gate_stop_failure.NOT_RESUMABLE`), its details and the rendered message.
RESUMABLE_ERROR = "server_error"
ERROR_DETAILS = "500 Internal Server Error"
LAST_MESSAGE = "API Error: 500 Internal Server Error"
#: An error no retry can cure (in `gate_stop_failure.NOT_RESUMABLE`).
NOT_RESUMABLE_ERROR = "billing_error"
#: The state lines after which the run claims no work: no issue, and a MODE that claims none.
NO_CLAIM_LINES = ("CURRENT_ISSUE: none", "MODE: none")
#: The state line after which the run is released: a terminal Phase.
RELEASED_LINES = ("Phase: DONE",)

# --- what the stop-failure recorder writes ----------------------------------------------------------------------------
FAILURE_RECORD_NAME = "stop_failure.json"
FAILURE_RECORD_FAILURES = "failures"
FAILURE_ERROR = "error"
REQUEST_SUFFIX = ".json"
DECISION_RECORDED = "RECORDED"
#: The reasons today's dismissal test logs (`gate_stop_failure.run`), in the test's own words.
WHY_NOT_RESUMABLE = "not resumable"
WHY_NO_CLAIMED_WORK = "no claimed work"
WHY_RUN_RELEASED = "run released"
#: The hooklib function the request-equality row pins, and the stamp it answers, so two runs write the same files.
UTC_STAMP_FUNCTION = "utc_stamp"
PINNED_STAMP = "2026-12-30T06:07:08Z"

# --- the decision log (`hooklib.decision_log`): one file per day, tab-separated stamp, hook, decision, detail ---------
DECISION_LOG_DIRNAME = ".hook-decisions"
DECISION_LOG_GLOB = "*.log"
DECISION_LOG_SEPARATOR = "\t"
DECISION_LOG_COLUMNS = 4
DECISION_LOG_HOOK_COLUMN = 1
DECISION_LOG_DECISION_COLUMN = 2
DECISION_LOG_DETAIL_COLUMN = 3

#: The desktop instructions (design § Testing Strategy): no text a gate gives a live fleet leg may hold one.
DESKTOP_INSTRUCTIONS = ("wait-landed", "CronCreate", "merge --ff-only")

ALLOWED_EXIT = 0


def write_file(*, path: Path, text: str) -> None:
    """`text` into `path`, its parent directories created."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data=text, encoding="utf-8")


def beat_stamp(*, age_seconds: int) -> str:
    """A beat `age_seconds` before now, in `HEARTBEAT_FORMAT`, read from the clock rather than `hooklib.utc_stamp`, so
    a row that pins `utc_stamp` still seeds a live heartbeat."""
    beat = dt.datetime.now(tz=dt.timezone.utc) - dt.timedelta(seconds=age_seconds)
    return beat.strftime(lib.HEARTBEAT_FORMAT)  # positional-only in typeshed, as `lib.utc_stamp` calls it


def home_unresolvable() -> Path:
    """A replacement of `Path.home` raising RuntimeError, as `Path.home` does when no home can be resolved."""
    raise RuntimeError(HOME_UNRESOLVABLE)


def pinned_stamp() -> str:
    """A replacement of `hooklib.utc_stamp` answering PINNED_STAMP."""
    return PINNED_STAMP


def files_under(*, root: Path) -> Dict[str, bytes]:
    """Every file under `root`, keyed by its path relative to `root` with `/` separators, with its bytes; empty when
    `root` is no directory."""
    if not root.is_dir():
        return {}
    return {
        path.relative_to(root).as_posix(): path.read_bytes()  # relative_to is positional-only in typeshed
        for path in sorted(root.rglob(pattern="*"))
        if path.is_file()
    }


def text_or_none(*, path: Path) -> Optional[str]:
    """The text of `path`, None when it is no file."""
    return path.read_text(encoding="utf-8") if path.is_file() else None


def decision_entries(*, state_base: Path, hook: str) -> List[Tuple[str, str]]:
    """The (decision, detail) of every decision-log line `hook` wrote under the agent-state directory `state_base`,
    in file order."""
    entries: List[Tuple[str, str]] = []
    log_dir = state_base / lib.ORCHESTRATOR_DIRNAME / DECISION_LOG_DIRNAME
    for log in sorted(log_dir.glob(pattern=DECISION_LOG_GLOB)):
        for line in log.read_text(encoding="utf-8").splitlines():
            cells = line.split(sep=DECISION_LOG_SEPARATOR, maxsplit=DECISION_LOG_COLUMNS - 1)
            if len(cells) == DECISION_LOG_COLUMNS and cells[DECISION_LOG_HOOK_COLUMN] == hook:
                entries.append((cells[DECISION_LOG_DECISION_COLUMN], cells[DECISION_LOG_DETAIL_COLUMN]))
    return entries


def recorded_errors(*, run_dir: Path) -> List[str]:
    """The error of every failure the stop-failure recorder keeps in `run_dir`'s stop_failure.json, oldest first."""
    record_path = run_dir / FAILURE_RECORD_NAME
    assert record_path.is_file(), f"the stop-failure recorder records the failure in {record_path}"
    record: Dict[str, Any] = json.loads(s=record_path.read_text(encoding="utf-8"))
    return [str(failure[FAILURE_ERROR]) for failure in record[FAILURE_RECORD_FAILURES]]


class FailureOutcome(NamedTuple):
    """What one StopFailure run leaves: the decision's exit code and output, the texts of the run's resume request and
    of its stop_failure.json (None when absent), and the stop-failure recorder's decision-log entries."""

    exit_code: int
    stdout: str
    stderr: str
    request: Optional[str]
    failure: Optional[str]
    entries: List[Tuple[str, str]]


class StoppedLeg:
    """The arena of design § Testing Strategy. Under `root`, a project tree whose registry names SID's run, whose
    resume_state.md records `MODE: <mode>` (SINGLE_ISSUE_FLEET by default), `Phase: FIX`, `CURRENT_ISSUE: 106` and
    `BRANCH: issue-106-fleet-gate-branches`; under `host_root`, a live heartbeat of KEEPER_ID, SID's valid ownership
    record for the project directory as `Context.project_dir` reads it, and SID's stop file. The fleet files are
    written through the hooklib path functions."""

    def __init__(self, *, root: Path, host_root: Path, mode: str = FLEET_MODE) -> None:
        self.root = root
        self.host_root = host_root
        self.mode = mode
        self.state_base = lib.agent_state_dir(directory=root)
        self.orch = self.state_base / lib.ORCHESTRATOR_DIRNAME
        self.run_dir = self.orch / lib.RUNS_DIRNAME / RUN8
        self.state = self.run_dir / lib.RESUME_FILENAME
        self.request = lib.resume_requests_dir(base=self.state_base) / f"{RUN8}{REQUEST_SUFFIX}"
        self.other_project = root.parent / OTHER_PROJECT_DIRNAME
        self.other_project.mkdir(parents=True, exist_ok=True)
        self.record = lib.fleet_record_path(host_root=host_root, session=SID)
        self.heartbeat = lib.fleet_heartbeat_path(host_root=host_root)
        self.stop = lib.fleet_stop_path(host_root=host_root, session=SID)
        self.seed_project()
        ctx = self.context(host_root=host_root)
        assert ctx.state_base == self.state_base, f"the gates read state under {ctx.state_base}, not {self.state_base}"
        #: the payload's cwd, `environ` being empty: the directory the gates compare the record's `project` with
        self.project = ctx.project_dir
        self.seed_host()

    def seed_project(self) -> None:
        """The project tree afresh: the registry naming SID's run and that run's resume_state.md, nothing else."""
        shutil.rmtree(path=self.root, ignore_errors=True)
        entry = {
            SID: {
                REGISTRY_SESSION_ID: SID,
                REGISTRY_RUN_ID: RUN8,
                REGISTRY_STATE_DIR: f"{lib.RUNS_DIRNAME}/{RUN8}/",
            }
        }
        write_file(path=self.orch / lib.REGISTRY_FILENAME, text=json.dumps(obj=entry))
        write_file(
            path=self.state,
            text=(
                "# Resume state\n"
                f"SESSION_ID: {SID}\n"
                f"RUN_ID: {RUN8}\n"
                "Status: IN_PROGRESS\n"
                "AWAITING_USER: none\n"
                f"CURRENT_ISSUE: {LEG_ISSUE}\n"
                f"MODE: {self.mode}\n"
                f"Phase: {LEG_PHASE}\n"
                f"BRANCH: {LEG_BRANCH}\n"
            ),
        )

    def seed_host(self) -> None:
        """A live heartbeat, SID's valid ownership record and SID's stop file."""
        self.write_heartbeat()
        self.write_record()
        write_file(path=self.stop, text=STOP_FILE_TEXT)

    def record_fields(self, *, session: str = SID) -> Dict[str, str]:
        return {
            lib.FLEET_FIELD_SESSION_ID: session,
            lib.FLEET_FIELD_PROJECT: str(self.project),
            lib.FLEET_FIELD_KEEPER_ID: KEEPER_ID,
        }

    def write_record(self, *, changes: Optional[Dict[str, str]] = None) -> None:
        fields = self.record_fields()
        fields.update(changes or {})
        write_file(path=self.record, text=json.dumps(obj=fields))

    def write_record_text(self, *, text: str) -> None:
        write_file(path=self.record, text=text)

    def move_record_to(self, *, session: str) -> None:
        """No record for SID while `session`'s valid record exists (#104 design D2: a foreign session is check 4)."""
        self.record.unlink()
        write_file(
            path=lib.fleet_record_path(host_root=self.host_root, session=session),
            text=json.dumps(obj=self.record_fields(session=session)),
        )

    def write_heartbeat(self, *, age_seconds: int = 0, keeper_id: str = KEEPER_ID) -> None:
        beat = {lib.FLEET_FIELD_KEEPER_ID: keeper_id, lib.FLEET_FIELD_BEAT_AT: beat_stamp(age_seconds=age_seconds)}
        write_file(path=self.heartbeat, text=json.dumps(obj=beat))

    def remove_heartbeat(self) -> None:
        self.heartbeat.unlink()

    def ownership_reason(self) -> str:
        """`fleet_ownership`'s reason for this arena's host root, session and project, now."""
        return lib.fleet_ownership(host_root=self.host_root, session=SID, project_dir=self.project).reason

    def append_state(self, *, lines: Tuple[str, ...]) -> None:
        """`lines` as a correction block at the END of the run's state, the occurrences the gates read."""
        with self.state.open(mode="a", encoding="utf-8") as state:
            state.writelines(f"{line}\n" for line in lines)

    def failure_payload(self, *, error: str = RESUMABLE_ERROR) -> str:
        """The StopFailure payload of SID's turn ended on `error`, with the project as its cwd."""
        return json.dumps(
            obj={
                PAYLOAD_SESSION_ID: SID,
                PAYLOAD_CWD: self.root.as_posix(),
                PAYLOAD_EVENT_NAME: STOP_FAILURE_EVENT_NAME,
                PAYLOAD_ERROR: error,
                PAYLOAD_ERROR_DETAILS: ERROR_DETAILS,
                PAYLOAD_LAST_MESSAGE: LAST_MESSAGE,
            }
        )

    def context(self, *, host_root: Optional[Path], error: str = RESUMABLE_ERROR) -> lib.Context:
        """The StopFailure context of a turn ended on `error`, given `host_root` (none: the context computes its
        own)."""
        return lib.Context(
            payload=lib.Payload.parse(text=self.failure_payload(error=error)),
            environ={},
            hooks_dir=HOOKS_DIR,
            cwd=self.root,
            host_root=host_root,
        )

    def fail(self, *, host_root: Optional[Path], error: str = RESUMABLE_ERROR) -> FailureOutcome:
        """`gate_stop_failure.run` in the context of a turn ended on `error`, given `host_root`, and what it left."""
        ctx = self.context(host_root=host_root, error=error)
        decision = gate_stop_failure.run(ctx=ctx)
        return FailureOutcome(
            exit_code=decision.exit_code,
            stdout=decision.stdout,
            stderr=decision.stderr,
            request=text_or_none(path=self.request),
            failure=text_or_none(path=self.run_dir / FAILURE_RECORD_NAME),
            entries=decision_entries(state_base=ctx.state_base, hook=gate_stop_failure.HOOK),
        )


def stopped_leg(*, tmp_path: Path, mode: str = FLEET_MODE) -> StoppedLeg:
    """The arena under `tmp_path`, its run in `mode`."""
    return StoppedLeg(root=tmp_path / ARENA_DIRNAME, host_root=tmp_path / HOST_ROOT_DIRNAME, mode=mode)


#: #104's seven not-owned causes, each keyed by the reason `fleet_ownership` answers for it: one edit of the arena's
#: host root. `no record` is SID's record absent while another session's valid record exists.
OWNERSHIP_CAUSES: Dict[str, Callable[[StoppedLeg], None]] = {
    lib.OWNERSHIP_MALFORMED: lambda leg: leg.write_record_text(text=NOT_JSON),
    lib.OWNERSHIP_OTHER_SESSION: lambda leg: leg.write_record(changes={lib.FLEET_FIELD_SESSION_ID: OTHER_SID}),
    lib.OWNERSHIP_OTHER_PROJECT: lambda leg: leg.write_record(
        changes={lib.FLEET_FIELD_PROJECT: str(leg.other_project)}
    ),
    lib.OWNERSHIP_NO_HEARTBEAT: lambda leg: leg.remove_heartbeat(),
    lib.OWNERSHIP_STALE: lambda leg: leg.write_heartbeat(age_seconds=STALE_AGE_SECONDS),
    lib.OWNERSHIP_OTHER_KEEPER: lambda leg: leg.write_heartbeat(keeper_id=OTHER_KEEPER_ID),
    lib.OWNERSHIP_NO_RECORD: lambda leg: leg.move_record_to(session=OTHER_SID),
}
#: Every cause that makes the arena's session no live fleet leg (design § Testing Strategy).
NOT_OWNED_CAUSES = (*OWNERSHIP_CAUSES, UNRESOLVABLE_ROOT)


def not_owned(*, leg: StoppedLeg, cause: str, monkeypatch: pytest.MonkeyPatch) -> Optional[Path]:
    """The host root a context is given for `cause`, once the leg is pinned to be no live fleet leg for exactly that
    cause: the leg's host root edited by OWNERSHIP_CAUSES, `fleet_ownership` answering the cause as its reason; or, for
    an unresolvable root, none, with `Path.home` raising, while the seeded root would own the leg."""
    if cause == UNRESOLVABLE_ROOT:
        assert leg.ownership_reason() == lib.OWNERSHIP_OWNED, "the seeded root would own the leg"
        monkeypatch.setattr(target=Path, name=HOME_FUNCTION, value=staticmethod(home_unresolvable))
        assert lib.host_root_or_none() is None, "a context given no host root resolves none"
        return None
    OWNERSHIP_CAUSES[cause](leg)
    reason = leg.ownership_reason()
    assert reason == cause, f"the arena fails ownership for the cause the row names, not for {reason!r}"
    return leg.host_root


# ======================================================================================================================
# stop-failure-recorder (design D4): a live fleet leg's API error is recorded, and queued for no resume
# ======================================================================================================================


@pytest.mark.parametrize(argnames="mode", argvalues=LIVE_LEG_MODES)
def test_an_api_error_of_a_live_leg_queues_no_resume(tmp_path: Path, mode: str) -> None:
    """AC-2.1, UB-5, UB-8: a live fleet leg at Phase FIX that claimed issue 106, in the fleet mode and in a MODE that is
    not, fails on `server_error` -> the recorder exits 0 and prints nothing, records the failure in the run's
    stop_failure.json, leaves no file in the resume-request directory, and logs RECORDED with KEEPER_OWNS; the host
    root holds only the seeded files"""
    leg = stopped_leg(tmp_path=tmp_path, mode=mode)
    assert leg.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's session is a live fleet leg"
    seeded = files_under(root=leg.host_root)
    ctx = leg.context(host_root=leg.host_root)
    decision = gate_stop_failure.run(ctx=ctx)
    assert (decision.exit_code, decision.stdout, decision.stderr) == (ALLOWED_EXIT, "", ""), decision
    assert recorded_errors(run_dir=leg.run_dir) == [RESUMABLE_ERROR]
    requests = lib.resume_requests_dir(base=ctx.state_base)
    queued = sorted(files_under(root=requests))
    assert queued == [], f"a live fleet leg's failure queues no resume request under {requests}; found {queued}"
    expected = [(DECISION_RECORDED, f"run={RUN8} error={RESUMABLE_ERROR} ({gate_stop_failure.KEEPER_OWNS})")]
    assert decision_entries(state_base=ctx.state_base, hook=gate_stop_failure.HOOK) == expected
    assert files_under(root=leg.host_root) == seeded, "the host root holds only the seeded files"


class Dismissal(NamedTuple):
    """A failure today's test dismisses before the ownership read (design D4): its row id, its error, the lines
    appended at the END of the run's state, and the reason today's log line gives."""

    case_id: str
    error: str
    state_lines: Tuple[str, ...]
    why: str


#: One row per reason of today's dismissal test.
DISMISSALS = (
    Dismissal(case_id="not-resumable", error=NOT_RESUMABLE_ERROR, state_lines=(), why=WHY_NOT_RESUMABLE),
    Dismissal(case_id="no-claimed-work", error=RESUMABLE_ERROR, state_lines=NO_CLAIM_LINES, why=WHY_NO_CLAIMED_WORK),
    Dismissal(case_id="run-released", error=RESUMABLE_ERROR, state_lines=RELEASED_LINES, why=WHY_RUN_RELEASED),
)


@pytest.mark.parametrize(argnames="dismissal", argvalues=DISMISSALS, ids=[row.case_id for row in DISMISSALS])
def test_a_live_leg_failure_that_today_s_test_dismisses_logs_today_s_reason(
    tmp_path: Path, dismissal: Dismissal
) -> None:
    """AC-5.1, UB-5, UB-8 (design D4: a run the earlier test dismisses never reaches the ownership read, so its log
    reason is today's): a live fleet leg failing on `billing_error`, one whose run claims no work, and one whose run
    is released -> the recorder exits 0 and prints nothing, records the failure, queues no resume request, and logs
    RECORDED with today's reason, not KEEPER_OWNS; the host root holds only the seeded files"""
    leg = stopped_leg(tmp_path=tmp_path)
    leg.append_state(lines=dismissal.state_lines)
    assert leg.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's session is a live fleet leg"
    seeded = files_under(root=leg.host_root)
    found = leg.fail(host_root=leg.host_root, error=dismissal.error)
    assert (found.exit_code, found.stdout, found.stderr) == (ALLOWED_EXIT, "", ""), found
    assert recorded_errors(run_dir=leg.run_dir) == [dismissal.error]
    assert found.request is None, f"a dismissed failure queues no resume request: {found.request}"
    expected = [(DECISION_RECORDED, f"run={RUN8} error={dismissal.error} ({dismissal.why})")]
    assert found.entries == expected, f"{dismissal.case_id}: the recorder logs today's reason: {found.entries}"
    assert files_under(root=leg.host_root) == seeded, "the host root holds only the seeded files"


@pytest.mark.parametrize(argnames="cause", argvalues=NOT_OWNED_CAUSES)
def test_an_api_error_without_a_live_leg_queues_today_s_request(
    tmp_path: Path, cause: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-5.1, UB-5: for each not-owned cause, with `hooklib.utc_stamp` pinned, the recorder's exit code, output,
    resume request, stop_failure.json and decision-log entries equal those of the same arena under an empty host root,
    which queues today's request; neither host root gains a file"""
    monkeypatch.setattr(target=lib, name=UTC_STAMP_FUNCTION, value=pinned_stamp)
    leg = stopped_leg(tmp_path=tmp_path)
    empty = tmp_path / EMPTY_HOST_ROOT_DIRNAME
    empty.mkdir()
    control = leg.fail(host_root=empty)
    assert control.request is not None, "under an empty host root the recorder queues today's resume request"
    request: Dict[str, Any] = json.loads(s=control.request)
    assert request[lib.RESUME_REQUEST_SESSION_ID] == SID, request
    assert files_under(root=empty) == {}, "the empty host root stays empty"
    leg.seed_project()
    host_root = not_owned(leg=leg, cause=cause, monkeypatch=monkeypatch)
    seeded = files_under(root=leg.host_root)
    found = leg.fail(host_root=host_root)
    assert found == control, f"under {cause!r} the recorder decides as under an empty host root: {found} != {control}"
    assert files_under(root=leg.host_root) == seeded, "the host root holds only the seeded files"


def test_stop_failure_through_the_dispatcher(tmp_path: Path) -> None:
    """AC-2.1, UB-5, UB-8 (the StopFailure end-to-end check): `hooks.dispatch("stop-failure", ...)` with the arena's
    host root for the live leg -> exit 0, no stdout or stderr, the failure recorded and no resume request; the host
    root holds only the seeded files"""
    leg = stopped_leg(tmp_path=tmp_path)
    assert leg.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's session is a live fleet leg"
    seeded = files_under(root=leg.host_root)
    decision = hooks.dispatch(
        event=STOP_FAILURE_EVENT,
        payload_text=leg.failure_payload(),
        environ={},
        cwd=leg.root,
        hooks_dir=HOOKS_DIR,
        host_root=leg.host_root,
    )
    assert (decision.exit_code, decision.stdout, decision.stderr) == (ALLOWED_EXIT, "", ""), decision
    assert recorded_errors(run_dir=leg.run_dir) == [RESUMABLE_ERROR]
    requests = lib.resume_requests_dir(base=leg.state_base)
    queued = sorted(files_under(root=requests))
    assert queued == [], f"a live fleet leg's failure queues no resume request under {requests}; found {queued}"
    assert files_under(root=leg.host_root) == seeded, "the host root holds only the seeded files"


# ======================================================================================================================
# fleet-stop (design D5, D6): a stopped live fleet leg is refused with "park now", but for its state file and its drain
# ======================================================================================================================

# --- the gate under test, loaded by path ------------------------------------------------------------------------------
GATE_FILE = HOOKS_DIR / "gate_fleet_stop.py"
GATE_MODULE = "_gate_fleet_stop_under_test"
MISSING_GATE = f"the gate {GATE_FILE.name} does not exist in {HOOKS_DIR} (issue #106 design D5)"
BLOCKED_EXIT = 2

# --- the PreToolUse payload -------------------------------------------------------------------------------------------
PRE_TOOL_USE_EVENT = "pre-tool-use"
PRE_TOOL_USE_EVENT_NAME = "PreToolUse"
PAYLOAD_TOOL_NAME = "tool_name"
PAYLOAD_TOOL_INPUT = "tool_input"
INPUT_COMMAND = "command"
INPUT_FILE_PATH = "file_path"
INPUT_NOTEBOOK_PATH = "notebook_path"
INPUT_PATH = "path"
INPUT_CONTENT = "content"
INPUT_OLD_STRING = "old_string"
INPUT_NEW_STRING = "new_string"
INPUT_EDITS = "edits"
INPUT_NEW_SOURCE = "new_source"
INPUT_FILE_TEXT = "file_text"
KIRO_CREATE = "create"
WRITTEN_TEXT = "Phase: PARKED\nPARKED_ON: drain\n"
OLD_TEXT = "Phase: FIX"
NEW_TEXT = "Phase: PARKED"
BASH = "Bash"
GIT_ADD_ALL = "git add -A"
SOURCE_TARGET = "src/x.py"
PARENT_DIR = ".."
#: The first path component Kiro expands to the home directory (security review C1).
HOME_COMPONENT = "~"
NUL = "\x00"
OTHER_RUN8 = lib.session_run_id(session=OTHER_SID)
#: The run's BRANCH field, and a value of it that is a placeholder (`hooklib.is_placeholder`): no branch recorded.
STATE_BRANCH_FIELD = "BRANCH"
NO_BRANCH = "none"
#: The `Path` method a row replaces so a target cannot be resolved, and the errors design D5 answers false for.
RESOLVE_FUNCTION = "resolve"
RESOLVE_ERRORS = (OSError, ValueError, RuntimeError)

# --- what a refusal says (AC-3.1, design D6), in the test's own words ------------------------------------------------
PARK_NOW_TEXT = "park now"
PHASE_PARKED = "Phase: PARKED"
PARKED_ON_DRAIN = "PARKED_ON: drain"
SESSION_VERDICT = "SESSION verdict"
NO_STATE_BULLET = "no write: the gates name no run state file for this session"
PUSH_BULLET = "`git push <remote> <BRANCH>`"
NO_PUSH_TEXT = "this run records no BRANCH, so no push is allowed"
#: `spec-tdd-gate`'s refusal of a commit that skips the hooks (`gate_tdd.run`).
TDD_REFUSAL = "spec-tdd-gate: 'git commit --no-verify'/-n is forbidden"

# --- what the stop gate logs (design D5 steps 6 to 8), in the test's own words ---------------------------------------
DECISION_BLOCK = "BLOCK"
DECISION_ALLOW_DRAIN = "ALLOW_DRAIN"
STATE_FILE_DETAIL = "state file"
DRAIN_COMMAND_DETAIL = "drain command"

# --- the causes of no stopped live leg beyond the not-owned ones (AC-3.4) --------------------------------------------
NO_SESSION_ID = "no session id"
NO_STOP_FILE = "no stop file"
STOP_DIRECTORY = "a directory at the stop path"
STOP_UNREADABLE = "is_file raises for the stop path"
IS_FILE_FUNCTION = "is_file"


class WriteTool(NamedTuple):
    """One write tool of both hosts: its name, the field holding its target, and the rest of its own input."""

    name: str
    target_field: str
    other_input: Dict[str, object]


WRITE = WriteTool(name="Write", target_field=INPUT_FILE_PATH, other_input={INPUT_CONTENT: WRITTEN_TEXT})
EDIT = WriteTool(
    name="Edit", target_field=INPUT_FILE_PATH, other_input={INPUT_OLD_STRING: OLD_TEXT, INPUT_NEW_STRING: NEW_TEXT}
)
FS_WRITE = WriteTool(
    name="fs_write",
    target_field=INPUT_PATH,
    other_input={INPUT_COMMAND: KIRO_CREATE, INPUT_FILE_TEXT: WRITTEN_TEXT},
)
#: Kiro's write tools, which write their `path` and ignore a `file_path` (security review B1).
KIRO_WRITE_TOOLS = (
    FS_WRITE,
    WriteTool(
        name="write",
        target_field=INPUT_PATH,
        other_input={INPUT_COMMAND: KIRO_CREATE, INPUT_FILE_TEXT: WRITTEN_TEXT},
    ),
)
#: The tools a state-file write may use (requirements Glossary): Claude Code's with `file_path`, Kiro's with `path`.
STATE_WRITE_TOOL_CASES = (
    WRITE,
    EDIT,
    WriteTool(
        name="MultiEdit",
        target_field=INPUT_FILE_PATH,
        other_input={INPUT_EDITS: [{INPUT_OLD_STRING: OLD_TEXT, INPUT_NEW_STRING: NEW_TEXT}]},
    ),
    *KIRO_WRITE_TOOLS,
)
NOTEBOOK_EDIT = WriteTool(
    name="NotebookEdit", target_field=INPUT_NOTEBOOK_PATH, other_input={INPUT_NEW_SOURCE: WRITTEN_TEXT}
)
#: NotebookEdit with its target in `file_path`, the field a state-write tool's target is read from.
NOTEBOOK_EDIT_FILE_PATH = NOTEBOOK_EDIT._replace(target_field=INPUT_FILE_PATH)
#: Every write tool (requirements Glossary).
WRITE_TOOL_CASES = (*STATE_WRITE_TOOL_CASES, NOTEBOOK_EDIT)


def write_input(*, tool: WriteTool, target: str) -> Dict[str, object]:
    """`tool`'s own input with `target` in its target field."""
    tool_input: Dict[str, object] = dict(tool.other_input)
    tool_input[tool.target_field] = target
    return tool_input


class ToolCall(NamedTuple):
    """One PreToolUse call: its row id, its tool (none when empty), and its `tool_input` as built for an arena."""

    case_id: str
    tool: str
    tool_input: Callable[[StoppedLeg], object]


def shell_call(*, case_id: str, command: str) -> ToolCall:
    """A Bash call of `command`."""
    return ToolCall(case_id=case_id, tool=BASH, tool_input=lambda arena: {INPUT_COMMAND: command})


def write_call(*, case_id: str, tool: WriteTool, target: Callable[[StoppedLeg], str]) -> ToolCall:
    """A `tool` call whose target is `target` of the arena."""
    return ToolCall(
        case_id=case_id, tool=tool.name, tool_input=lambda arena: write_input(tool=tool, target=target(arena))
    )


def two_field_call(
    *, case_id: str, tool: WriteTool, file_path: Callable[[StoppedLeg], str], path: Callable[[StoppedLeg], str]
) -> ToolCall:
    """A `tool` call whose `file_path` is `file_path` of the arena and whose `path` is `path` of it."""

    def tool_input(arena: StoppedLeg) -> Dict[str, object]:
        fields: Dict[str, object] = dict(tool.other_input)
        fields[INPUT_FILE_PATH] = file_path(arena)
        fields[INPUT_PATH] = path(arena)
        return fields

    return ToolCall(case_id=case_id, tool=tool.name, tool_input=tool_input)


def state_path(arena: StoppedLeg) -> str:
    """The run's state file, absolute."""
    return str(arena.state)


def source_path(arena: StoppedLeg) -> str:
    """`src/x.py`, relative to the project directory."""
    return SOURCE_TARGET


def other_run_state(arena: StoppedLeg) -> str:
    """The resume_state.md of another session's run in the arena's project."""
    return str(arena.orch / lib.RUNS_DIRNAME / OTHER_RUN8 / lib.RESUME_FILENAME)


def home_detour_state(arena: StoppedLeg) -> str:
    """`~/../` and the state file's path relative to the project directory, which joined to the project resolves to
    the state file while Kiro expands the `~` to the home directory (security review C1)."""
    relative = arena.state.relative_to(arena.project).as_posix()  # positional-only in typeshed
    return "/".join((HOME_COMPONENT, PARENT_DIR, relative))


LS_CALL = shell_call(case_id="Bash-ls", command="ls")
WRITE_SOURCE_CALL = write_call(case_id="Write-source", tool=WRITE, target=source_path)
#: The calls a stopped live leg is refused (AC-3.1): neither a state-file write nor a drain command.
REFUSED_CALLS = (
    LS_CALL,
    shell_call(case_id="Bash-wrapper-comment", command="python scripts/github_wrapper.py issue comment 106"),
    *(write_call(case_id=f"{tool.name}-source", tool=tool, target=source_path) for tool in WRITE_TOOL_CASES),
    write_call(case_id="NotebookEdit-state", tool=NOTEBOOK_EDIT, target=state_path),
    write_call(case_id="NotebookEdit-file-path-state", tool=NOTEBOOK_EDIT_FILE_PATH, target=state_path),
    write_call(case_id="Edit-workflow-state", tool=EDIT, target=lambda arena: str(arena.run_dir / lib.STATE_FILENAME)),
    write_call(case_id="Edit-other-run-state", tool=EDIT, target=other_run_state),
    two_field_call(case_id="Edit-file-path-src-path-state", tool=EDIT, file_path=source_path, path=state_path),
    *(
        two_field_call(
            case_id=f"{tool.name}-file-path-state-path-src", tool=tool, file_path=state_path, path=source_path
        )
        for tool in KIRO_WRITE_TOOLS
    ),
    write_call(case_id="fs_write-home-detour-state", tool=FS_WRITE, target=home_detour_state),
    ToolCall(
        case_id="fs_write-drain-command",
        tool=FS_WRITE.name,
        tool_input=lambda arena: {INPUT_COMMAND: GIT_ADD_ALL, INPUT_PATH: SOURCE_TARGET},
    ),
    ToolCall(case_id="Write-input-list", tool=WRITE.name, tool_input=lambda arena: [state_path(arena)]),
    ToolCall(case_id="Write-no-target", tool=WRITE.name, tool_input=lambda arena: {INPUT_CONTENT: WRITTEN_TEXT}),
    write_call(case_id="Edit-nul-state", tool=EDIT, target=lambda arena: state_path(arena) + NUL),
)
#: Each refused call for the registered leg, and `ls` and a Write of `src/x.py` for a leg no registry entry and no
#: run directory names.
REFUSED_ROWS = [
    *(pytest.param(call, True, id=call.case_id) for call in REFUSED_CALLS),
    *(pytest.param(call, False, id=f"{call.case_id}-unregistered") for call in (LS_CALL, WRITE_SOURCE_CALL)),
]


class RefusalText(NamedTuple):
    """A variant of the refusal (AC-3.1, design D6): the fragments it holds, and the fragments it holds none of."""

    present: Tuple[str, ...]
    absent: Tuple[str, ...]


#: The refusal when the gates name a state file and the run records a BRANCH.
REFUSAL_PUSH = RefusalText(
    present=(PARK_NOW_TEXT, PHASE_PARKED, PARKED_ON_DRAIN, SESSION_VERDICT, PUSH_BULLET),
    absent=(NO_STATE_BULLET, NO_PUSH_TEXT),
)
#: The refusal when the gates name a state file and the run records no BRANCH.
REFUSAL_NO_PUSH = RefusalText(
    present=(PARK_NOW_TEXT, PHASE_PARKED, PARKED_ON_DRAIN, SESSION_VERDICT, NO_PUSH_TEXT),
    absent=(NO_STATE_BULLET, PUSH_BULLET),
)
#: The refusal when the gates name no state file, so no BRANCH either.
REFUSAL_NO_STATE = RefusalText(
    present=(PARK_NOW_TEXT, NO_STATE_BULLET, SESSION_VERDICT, NO_PUSH_TEXT),
    absent=(PHASE_PARKED, PARKED_ON_DRAIN, PUSH_BULLET),
)
#: The refusal of a REFUSED_ROWS row, keyed by whether the leg is registered.
REFUSALS = {True: REFUSAL_PUSH, False: REFUSAL_NO_STATE}

DETOUR = "detour"
#: The state file written absolute, relative to the project directory, and through a `..` detour (AC-3.2).
STATE_TARGETS: Dict[str, Callable[[StoppedLeg], str]] = {
    "absolute": state_path,
    "relative": lambda arena: arena.state.relative_to(arena.project).as_posix(),  # positional-only in typeshed
    DETOUR: lambda arena: str(arena.run_dir / PARENT_DIR / RUN8 / lib.RESUME_FILENAME),
}
#: State-file writes that fill both target fields (requirements Glossary "State-file write"): an empty field is no
#: target, and two targets that are both the state file are a state-file write.
TWO_FIELD_STATE_WRITES = (
    two_field_call(
        case_id="fs_write-file-path-empty-path-state", tool=FS_WRITE, file_path=lambda arena: "", path=state_path
    ),
    two_field_call(case_id="Edit-file-path-state-path-state", tool=EDIT, file_path=state_path, path=state_path),
)

#: Drain commands of the arena's BRANCH (AC-3.2).
DRAIN_COMMANDS = (
    pytest.param(GIT_ADD_ALL, id="add-all"),
    pytest.param("git -C a -C b add -A", id="two-dir-options"),
    pytest.param('git commit -m "wip; a | b > c"', id="commit-quoted-separators"),
    pytest.param(f'git add -A && git commit -m "x" && git push origin {LEG_BRANCH}', id="add-commit-push"),
    pytest.param(f'git -C "D:/Code Workspace/w" push -u origin HEAD:{LEG_BRANCH}', id="dir-push-head-refspec"),
    pytest.param(f"git push --set-upstream origin {LEG_BRANCH}", id="push-set-upstream"),
    pytest.param(
        "\n".join(("git add -A", 'git commit -m "x"', f"git push origin {LEG_BRANCH}")), id="three-on-three-lines"
    ),
)


class RefusedCommand(NamedTuple):
    """A shell command that is no drain command (AC-3.3) for a run whose recorded BRANCH is `branch`."""

    case_id: str
    command: str
    branch: str = LEG_BRANCH


#: One row per AC-3.3 clause and per shape design C4 names (design § Testing Strategy).
REFUSED_COMMANDS = (
    RefusedCommand(case_id="status", command="git status"),
    RefusedCommand(case_id="push-bare", command="git push"),
    RefusedCommand(case_id="push-remote-only", command="git push origin"),
    RefusedCommand(case_id="push-trunk", command="git push origin main"),
    RefusedCommand(case_id="push-force-option", command=f"git push origin {LEG_BRANCH} --force"),
    RefusedCommand(case_id="push-plus-refspec", command=f"git push origin +{LEG_BRANCH}"),
    RefusedCommand(
        case_id="commit-heredoc-substitution",
        command="\n".join(("git commit -m \"$(cat <<'EOF'", "wip", "EOF", ')"')),
    ),
    RefusedCommand(case_id="commit-backtick", command='git commit -m "wip `date`"'),
    RefusedCommand(case_id="add-backslash", command="git add x\\ y"),
    RefusedCommand(case_id="add-redirection", command="git add x > out"),
    RefusedCommand(case_id="subshell", command="(git add -A)"),
    RefusedCommand(case_id="add-comment", command="git add -A # note"),
    RefusedCommand(case_id="commit-open-quote", command='git commit -m "open'),
    RefusedCommand(case_id="commit-then-rm", command="git commit -m x; rm -rf y"),
    RefusedCommand(case_id="quotes-in-quotes-then-rm", command="git commit -m 'say \"hi' ; rm x ; echo '\"'"),
    RefusedCommand(case_id="add-then-rm-on-two-lines", command="git add -A\nrm -rf x"),
    RefusedCommand(case_id="git-config-option", command="git -c core.hooksPath=x commit -m x"),
    RefusedCommand(case_id="assignment-prefix", command=f"GIT_DIR=x git push origin {LEG_BRANCH}"),
    RefusedCommand(case_id="brace-delete", command="git push {--delete,origin} " + LEG_BRANCH),
    RefusedCommand(case_id="brace-force", command="git push {origin,--force} " + LEG_BRANCH),
    RefusedCommand(case_id="brace-trunk-refspec", command="git push {origin,:main} " + LEG_BRANCH),
    RefusedCommand(case_id="parameter-expansion", command="git push ${U:--f}${IFS}origin " + LEG_BRANCH),
    RefusedCommand(case_id="ifs-refspec", command="git push origin${IFS}+HEAD:main " + LEG_BRANCH),
    RefusedCommand(case_id="brace-git-option", command="git -C {.,-c,core.hooksPath=x} commit -m x"),
    RefusedCommand(case_id="command-substitution-in-quotes", command='git commit -m "${ rm -rf src; }"'),
    RefusedCommand(case_id="glob-star", command="git add *.py"),
    RefusedCommand(case_id="glob-question", command="git add x?"),
    RefusedCommand(case_id="glob-bracket", command="git add [ab]"),
    RefusedCommand(case_id="lone-brace", command="git add x }"),
    RefusedCommand(case_id="lone-open-brace", command="git add x {"),
    RefusedCommand(case_id="lone-open-paren", command="git add x ("),
    RefusedCommand(case_id="lone-paren", command="git add x )"),
    RefusedCommand(case_id="commit-open-single-quote", command="git commit -m 'open"),
    RefusedCommand(case_id="push-branch-to-trunk", command=f"git push origin {LEG_BRANCH}:main"),
    RefusedCommand(case_id="push-two-refspecs", command=f"git push origin {LEG_BRANCH} main"),
    RefusedCommand(case_id="push-head-to-trunk", command="git push origin HEAD:main"),
    RefusedCommand(case_id="push-without-a-branch", command=f"git push origin {LEG_BRANCH}", branch=NO_BRANCH),
    RefusedCommand(case_id="push-of-the-placeholder", command=f"git push origin {NO_BRANCH}", branch=NO_BRANCH),
    RefusedCommand(case_id="git-dir-option-without-a-dir", command="git -C"),
    RefusedCommand(case_id="git-alone", command="git"),
    RefusedCommand(case_id="empty", command=""),
)


def stop_as_directory(arena: StoppedLeg) -> None:
    """A directory where the stop file was."""
    arena.stop.unlink()
    arena.stop.mkdir()


#: The edits of the seeded host root after which the leg, still live, has no stop file (AC-3.4).
STOP_CAUSES: Dict[str, Callable[[StoppedLeg], None]] = {
    NO_STOP_FILE: lambda arena: arena.stop.unlink(),
    STOP_DIRECTORY: stop_as_directory,
}
#: Every cause of no stopped live leg (design § Testing Strategy): no session id, the stop file absent, a directory or
#: unreadable, and the eight not-owned causes with the stop file present.
NO_STOPPED_LEG_CAUSES = (NO_SESSION_ID, NO_STOP_FILE, STOP_DIRECTORY, STOP_UNREADABLE, *NOT_OWNED_CAUSES)
#: The calls a stopped live leg is refused, which the gate allows for every such cause.
UNSTOPPED_CALLS = (LS_CALL, WRITE_SOURCE_CALL)

DRAIN_CALL = shell_call(case_id="drain", command='git add -A && git commit -m "wip"')
NO_VERIFY_CALL = shell_call(case_id="no-verify", command='git commit --no-verify -m "wip"')
STATE_WRITE_CALL = write_call(case_id="Write-state", tool=WRITE, target=state_path)
#: A call whose payload names no tool (design D5 step 1).
NO_TOOL_CALL = ToolCall(case_id="no-tool-name", tool="", tool_input=lambda arena: {INPUT_COMMAND: "ls"})


def load_fleet_stop(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """`gate_fleet_stop` loaded by path from HOOKS_DIR, in `sys.modules` until the test ends, as
    `test_gate_framework_paths.load_gate` loads its gate."""
    assert GATE_FILE.is_file(), MISSING_GATE
    spec = importlib.util.spec_from_file_location(name=GATE_MODULE, location=GATE_FILE)
    assert spec is not None and spec.loader is not None, f"cannot load {GATE_FILE}"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=GATE_MODULE, value=module)
    spec.loader.exec_module(module=module)
    return module


def tool_payload(*, leg: StoppedLeg, call: ToolCall, session: str) -> str:
    """The PreToolUse payload of `call` in the arena, its cwd the project, carrying `call`'s tool and `session` (each
    none when empty)."""
    payload: Dict[str, object] = {
        PAYLOAD_CWD: leg.root.as_posix(),
        PAYLOAD_EVENT_NAME: PRE_TOOL_USE_EVENT_NAME,
        PAYLOAD_TOOL_INPUT: call.tool_input(leg),
    }
    if call.tool:
        payload[PAYLOAD_TOOL_NAME] = call.tool
    if session:
        payload[PAYLOAD_SESSION_ID] = session
    return json.dumps(obj=payload)


def stop_call(
    *, gate: ModuleType, leg: StoppedLeg, call: ToolCall, host_root: Optional[Path], session: str = SID
) -> lib.Decision:
    """The gate's decision on `call`, its context given `host_root` (none: the context computes its own)."""
    ctx = lib.Context(
        payload=lib.Payload.parse(text=tool_payload(leg=leg, call=call, session=session)),
        environ={},
        hooks_dir=HOOKS_DIR,
        cwd=leg.root,
        host_root=host_root,
    )
    decision = gate.run(ctx=ctx)
    assert isinstance(decision, lib.Decision), f"run gave {decision!r}, not a hooklib.Decision"
    return decision


def dispatch_call(*, leg: StoppedLeg, call: ToolCall) -> lib.Decision:
    """`hooks.dispatch("pre-tool-use", ...)` of `call` with the arena's host root."""
    decision: lib.Decision = hooks.dispatch(
        event=PRE_TOOL_USE_EVENT,
        payload_text=tool_payload(leg=leg, call=call, session=SID),
        environ={},
        cwd=leg.root,
        hooks_dir=HOOKS_DIR,
        host_root=leg.host_root,
    )
    return decision


def names_path(*, text: str, path: Path) -> bool:
    """Whether `text` names `path`, written as the platform writes it or with `/` separators."""
    return str(path) in text or path.as_posix() in text


def desktop_instructions_in(*, text: str) -> List[str]:
    """The desktop instructions `text` holds."""
    return [instruction for instruction in DESKTOP_INSTRUCTIONS if instruction in text]


def who(*, tool: str) -> str:
    """The `<who>` of the stop gate's decision-log lines for the arena's run and `tool` (design D5)."""
    return f"run={RUN8} tool={tool}"


def refusal_problems(*, text: str, refusal: RefusalText) -> List[str]:
    """What `text` lacks of `refusal`'s fragments, and what it holds of the fragments `refusal` excludes."""
    missing = [f"no {fragment!r}" for fragment in refusal.present if fragment not in text]
    stray = [f"a stray {fragment!r}" for fragment in refusal.absent if fragment in text]
    return missing + stray


def refused(*, gate: ModuleType, leg: StoppedLeg, call: ToolCall, refusal: RefusalText) -> lib.Decision:
    """The gate's decision on the stopped live leg's `call`, asserted (AC-3.1, design D5 step 8, D6): exit 2; the
    stderr holds every fragment of `refusal`, none it excludes and no desktop instruction; the decision log holds one
    BLOCK line `run=<run> tool=<tool>`; the host root holds only the seeded files."""
    assert leg.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's session is a live fleet leg"
    seeded = files_under(root=leg.host_root)
    decision = stop_call(gate=gate, leg=leg, call=call, host_root=leg.host_root)
    assert decision.exit_code == BLOCKED_EXIT, f"a stopped live leg's {call.case_id!r} call is refused: {decision}"
    problems = refusal_problems(text=decision.stderr, refusal=refusal)
    assert problems == [], f"the refusal of {call.case_id!r} holds {problems}:\n{decision.stderr}"
    assert desktop_instructions_in(text=decision.stderr) == [], decision.stderr
    entries = decision_entries(state_base=leg.state_base, hook=gate.HOOK)
    assert entries == [(DECISION_BLOCK, who(tool=call.tool))], f"{call.case_id!r} is logged as refused: {entries}"
    assert files_under(root=leg.host_root) == seeded, "the host root holds only the seeded files"
    return decision


def drain_allowed(*, gate: ModuleType, leg: StoppedLeg, call: ToolCall, detail: str) -> None:
    """The stopped live leg's `call`, asserted allowed (AC-3.2, design D5 steps 6 and 7): exit 0, no stderr, one
    ALLOW_DRAIN line `run=<run> tool=<tool> <detail>` in the decision log; the host root holds only the seeded
    files."""
    assert leg.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's session is a live fleet leg"
    seeded = files_under(root=leg.host_root)
    decision = stop_call(gate=gate, leg=leg, call=call, host_root=leg.host_root)
    assert (decision.exit_code, decision.stderr) == (ALLOWED_EXIT, ""), f"{call.case_id!r}: {decision}"
    entries = decision_entries(state_base=leg.state_base, hook=gate.HOOK)
    expected = [(DECISION_ALLOW_DRAIN, f"{who(tool=call.tool)} {detail}")]
    assert entries == expected, f"{call.case_id!r} is logged as allowed: {entries}"
    assert files_under(root=leg.host_root) == seeded, "the host root holds only the seeded files"


def record_branch(*, leg: StoppedLeg, branch: str) -> None:
    """A correction block at the END of the run's state recording `branch` as its BRANCH, the occurrence read."""
    leg.append_state(lines=(f"{STATE_BRANCH_FIELD}: {branch}",))
    fields = lib.parse_state(text=leg.state.read_text(encoding="utf-8"))
    assert fields[STATE_BRANCH_FIELD] == branch, f"the run records BRANCH {fields[STATE_BRANCH_FIELD]!r}"


def is_file_refusing(*, path: Optional[Path]) -> Callable[..., bool]:
    """A replacement of `Path.is_file` raising PermissionError for `path` alone (none: for no path), as `Path.is_file`
    propagates a permission error (docs.python.org/3.9/library/pathlib.html, `Path.is_file`); every other path is
    answered as `Path.is_file` answers it."""
    real_is_file = Path.is_file

    def is_file(self: Path, **kwargs: Any) -> bool:
        if path is not None and self == path:
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), str(self))
        return real_is_file(self=self, **kwargs)

    return is_file


def resolve_raising(*, path: Path, error: Type[Exception]) -> Callable[..., Path]:
    """A replacement of `Path.resolve` raising `error` for `path` alone; every other path is resolved as
    `Path.resolve` resolves it."""
    real_resolve = Path.resolve

    def resolve(self: Path, **kwargs: Any) -> Path:
        if self == path:
            raise error(f"{RESOLVE_FUNCTION} refuses {self} under test")
        return real_resolve(self=self, **kwargs)

    return resolve


def no_stopped_leg(*, leg: StoppedLeg, cause: str, monkeypatch: pytest.MonkeyPatch) -> Optional[Path]:
    """The host root a context is given for `cause`, once the arena is edited for it: a not-owned cause as `not_owned`
    pins it; otherwise the arena's host root, the session still a live fleet leg, with the stop file removed or made a
    directory for those causes."""
    if cause in NOT_OWNED_CAUSES:
        return not_owned(leg=leg, cause=cause, monkeypatch=monkeypatch)
    if cause in STOP_CAUSES:
        STOP_CAUSES[cause](leg)
    assert leg.ownership_reason() == lib.OWNERSHIP_OWNED, f"under {cause!r} the session is still a live fleet leg"
    return leg.host_root


@pytest.mark.parametrize(argnames=("call", "registered"), argvalues=REFUSED_ROWS)
def test_a_stopped_leg_is_refused_with_park_now(
    tmp_path: Path, call: ToolCall, registered: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.1, UB-5: a stopped live fleet leg's Bash `ls`, Bash wrapper comment, each write tool on `src/x.py`, a
    NotebookEdit of the state file (in `notebook_path`, and in `file_path`), an Edit of the run's workflow_state.md, of
    another run's resume_state.md, an Edit whose `file_path` is `src/x.py` and `path` the state file, each Kiro write
    tool whose `file_path` is the state file and `path` `src/x.py`, an `fs_write` of `~/../<the state file's relative
    path>`, an `fs_write` whose `command` is `git add -A`, a Write whose `tool_input` is a list or names no target, and
    an Edit of the state file with a NUL appended -> exit 2; the stderr holds `park now`, the stop path, the state
    path, `Phase: PARKED`, `PARKED_ON: drain`, the push bullet and `SESSION verdict`, neither the no-state bullet nor
    the no-push text, and no desktop instruction; the decision log holds one BLOCK line. For a leg no registry entry or
    run directory names, `ls` and a Write of `src/x.py` -> exit 2 with `park now`, the stop path, the no-state bullet,
    the no-push text and `SESSION verdict`, and no `Phase: PARKED`, `PARKED_ON: drain` or push bullet. The host root
    holds only the seeded files."""
    gate = load_fleet_stop(monkeypatch=monkeypatch)
    leg = stopped_leg(tmp_path=tmp_path)
    if not registered:
        shutil.rmtree(path=leg.orch)
    expected_run = (lib.OWNED, leg.run_dir) if registered else (lib.UNREGISTERED, None)
    assert lib.resolve_run_dir(base=leg.state_base, session=SID) == expected_run, "the gates' run of the arena"
    decision = refused(gate=gate, leg=leg, call=call, refusal=REFUSALS[registered])
    named = (leg.stop, leg.state) if registered else (leg.stop,)
    unnamed = [path for path in named if not names_path(text=decision.stderr, path=path)]
    assert unnamed == [], f"the refusal names none of {unnamed}:\n{decision.stderr}"


@pytest.mark.parametrize(argnames="error", argvalues=RESOLVE_ERRORS, ids=[error.__name__ for error in RESOLVE_ERRORS])
def test_a_state_target_that_cannot_be_resolved_is_refused(
    tmp_path: Path, error: Type[Exception], monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.1, UB-5 (design D5 `is_state_write`: OSError, ValueError and RuntimeError answer false): a stopped live
    fleet leg's Edit of its state file through a `..` detour while `Path.resolve` raises `error` for that target ->
    exit 2 with the refusal and one BLOCK line in the decision log; the host root holds only the seeded files"""
    gate = load_fleet_stop(monkeypatch=monkeypatch)
    leg = stopped_leg(tmp_path=tmp_path)
    target = STATE_TARGETS[DETOUR]
    monkeypatch.setattr(target=Path, name=RESOLVE_FUNCTION, value=resolve_raising(path=Path(target(leg)), error=error))
    call = write_call(case_id=f"Edit-{DETOUR}", tool=EDIT, target=target)
    refused(gate=gate, leg=leg, call=call, refusal=REFUSAL_PUSH)


@pytest.mark.parametrize(argnames="form", argvalues=sorted(STATE_TARGETS))
@pytest.mark.parametrize(
    argnames="tool", argvalues=STATE_WRITE_TOOL_CASES, ids=[tool.name for tool in STATE_WRITE_TOOL_CASES]
)
def test_a_stopped_leg_may_write_its_state_file(
    tmp_path: Path, tool: WriteTool, form: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.2, UB-5: each state-write tool (Kiro's with `path`) of a stopped live fleet leg on its state file, written
    absolute, relative to the project directory and through a `..` detour -> exit 0, no stderr, one ALLOW_DRAIN
    `state file` line in the decision log; the host root holds only the seeded files"""
    gate = load_fleet_stop(monkeypatch=monkeypatch)
    leg = stopped_leg(tmp_path=tmp_path)
    call = write_call(case_id=f"{tool.name}-{form}", tool=tool, target=STATE_TARGETS[form])
    drain_allowed(gate=gate, leg=leg, call=call, detail=STATE_FILE_DETAIL)


@pytest.mark.parametrize(
    argnames="call", argvalues=TWO_FIELD_STATE_WRITES, ids=[call.case_id for call in TWO_FIELD_STATE_WRITES]
)
def test_a_stopped_leg_may_write_its_state_file_named_in_both_fields(
    tmp_path: Path, call: ToolCall, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.2, UB-5 (requirements Glossary "State-file write"): a stopped live fleet leg's `fs_write` whose `file_path`
    is empty and whose `path` is its state file, and its Edit whose `file_path` and `path` are both its state file ->
    exit 0, no stderr, one ALLOW_DRAIN `state file` line in the decision log; the host root holds only the seeded
    files"""
    gate = load_fleet_stop(monkeypatch=monkeypatch)
    drain_allowed(gate=gate, leg=stopped_leg(tmp_path=tmp_path), call=call, detail=STATE_FILE_DETAIL)


@pytest.mark.parametrize(argnames="command", argvalues=DRAIN_COMMANDS)
def test_a_stopped_leg_may_commit_and_push_its_branch(
    tmp_path: Path, command: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.2, UB-5: a stopped live fleet leg's drain commands of its recorded BRANCH -> exit 0, no stderr, one
    ALLOW_DRAIN `drain command` line in the decision log; the host root holds only the seeded files"""
    gate = load_fleet_stop(monkeypatch=monkeypatch)
    leg = stopped_leg(tmp_path=tmp_path)
    drain_allowed(gate=gate, leg=leg, call=shell_call(case_id=command, command=command), detail=DRAIN_COMMAND_DETAIL)


@pytest.mark.parametrize(argnames="case", argvalues=REFUSED_COMMANDS, ids=[case.case_id for case in REFUSED_COMMANDS])
def test_a_command_that_is_not_a_drain_command_is_refused(
    tmp_path: Path, case: RefusedCommand, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.3, UB-5: a stopped live fleet leg's shell command that differs from a drain command by one AC-3.3 clause,
    or has a shape design C4 names, `git`, `git -C`, an empty command, and `git push origin <B>` and
    `git push origin none` for a run whose BRANCH is `none` -> exit 2 with the refusal, its push bullet when the run
    records a BRANCH and its no-push text when it records `none`, and one BLOCK line in the decision log; the host root
    holds only the seeded files"""
    gate = load_fleet_stop(monkeypatch=monkeypatch)
    leg = stopped_leg(tmp_path=tmp_path)
    record_branch(leg=leg, branch=case.branch)
    refusal = REFUSAL_NO_PUSH if case.branch == NO_BRANCH else REFUSAL_PUSH
    refused(gate=gate, leg=leg, call=shell_call(case_id=case.case_id, command=case.command), refusal=refusal)


def test_the_stop_gate_allows_a_call_that_names_no_tool(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-6, AC-3.4 (design D5 step 1): a stopped live fleet leg's call whose payload names no tool -> exit 0, no
    stdout or stderr, no `fleet-stop` line in the decision log; the host root holds only the seeded files"""
    gate = load_fleet_stop(monkeypatch=monkeypatch)
    leg = stopped_leg(tmp_path=tmp_path)
    assert leg.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's session is a live fleet leg"
    seeded = files_under(root=leg.host_root)
    decision = stop_call(gate=gate, leg=leg, call=NO_TOOL_CALL, host_root=leg.host_root)
    assert (decision.exit_code, decision.stdout, decision.stderr) == (ALLOWED_EXIT, "", ""), decision
    assert decision_entries(state_base=leg.state_base, hook=gate.HOOK) == [], "a call of no tool is not logged"
    assert files_under(root=leg.host_root) == seeded, "the host root holds only the seeded files"


@pytest.mark.parametrize(argnames="call", argvalues=UNSTOPPED_CALLS, ids=[call.case_id for call in UNSTOPPED_CALLS])
@pytest.mark.parametrize(argnames="cause", argvalues=NO_STOPPED_LEG_CAUSES)
def test_the_stop_gate_allows_without_a_stopped_live_leg(
    tmp_path: Path, cause: str, call: ToolCall, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.4, AC-5.1, UB-5: with no session id, an unresolvable root, no stop file, a directory at the stop path,
    `Path.is_file` raising PermissionError for the stop path, or the stop file present with each of #104's seven
    causes, a call a stopped live leg is refused -> exit 0, no stdout or stderr, the decision and the relative paths of
    the files under the project tree equal to those of the same call under an empty host root, no `fleet-stop` line in
    the decision log; the host root holds only the seeded files"""
    gate = load_fleet_stop(monkeypatch=monkeypatch)
    leg = stopped_leg(tmp_path=tmp_path)
    empty = tmp_path / EMPTY_HOST_ROOT_DIRNAME
    empty.mkdir()
    session = "" if cause == NO_SESSION_ID else SID
    control = stop_call(gate=gate, leg=leg, call=call, host_root=empty, session=session)
    control_files = sorted(files_under(root=leg.root))
    assert files_under(root=empty) == {}, "the empty host root stays empty"
    leg.seed_project()
    host_root = no_stopped_leg(leg=leg, cause=cause, monkeypatch=monkeypatch)
    seeded = files_under(root=leg.host_root)
    unreadable = leg.stop if cause == STOP_UNREADABLE else None
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=Path, name=IS_FILE_FUNCTION, value=is_file_refusing(path=unreadable))
        found = stop_call(gate=gate, leg=leg, call=call, host_root=host_root, session=session)
    assert (found.exit_code, found.stdout, found.stderr) == (ALLOWED_EXIT, "", ""), f"under {cause!r}: {found}"
    assert found == control, f"under {cause!r} the gate decides as under an empty host root: {found} != {control}"
    assert sorted(files_under(root=leg.root)) == control_files, f"under {cause!r} the project tree is the control's"
    assert decision_entries(state_base=leg.state_base, hook=gate.HOOK) == [], f"under {cause!r} the gate logs nothing"
    assert files_under(root=leg.host_root) == seeded, "the host root holds only the seeded files"


def test_the_stop_gate_judges_only_tools_the_matcher_routes_today(monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-6: the dispatcher discovers the stop gate on pre-tool-use with its TOOLS, and those TOOLS lie inside the
    union of the TOOLS of every other pre-tool-use gate `hooks.discover_gates` finds, so the derived matcher stays
    today's (`test/test_framework_entries.py` pins the template to `hooks.registration_block()`)"""
    gate = load_fleet_stop(monkeypatch=monkeypatch)
    discovered = hooks.discover_gates(event=PRE_TOOL_USE_EVENT, hooks_dir=HOOKS_DIR)
    own = [tools for name, _order, tools, _run in discovered if name == gate.HOOK]
    assert own == [set(gate.TOOLS)], f"{gate.HOOK} is discovered once on {PRE_TOOL_USE_EVENT}, with TOOLS: {own}"
    today: Set[str] = set()
    for name, _order, tools, _run in discovered:
        if name != gate.HOOK and tools is not None:
            today |= tools
    beyond = sorted(set(gate.TOOLS) - today)
    assert beyond == [], f"{gate.HOOK} judges tools no other PreToolUse gate declares today: {beyond}"


def test_the_stop_gate_through_the_dispatcher(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-3.1, AC-3.2, UB-5, UB-7 (the PreToolUse end-to-end check): `hooks.dispatch("pre-tool-use", ...)` with the
    arena's host root for a stopped live fleet leg -> `ls` exits 2 with `park now`; `git add -A && git commit -m "wip"`
    exits 0; `git commit --no-verify -m "wip"` exits 2 with `spec-tdd-gate`'s refusal and no `park now`; a Write of
    the state file exits 0; the host root holds only the seeded files"""
    gate = load_fleet_stop(monkeypatch=monkeypatch)
    names = [name for name, _order, _tools, _run in hooks.discover_gates(event=PRE_TOOL_USE_EVENT, hooks_dir=HOOKS_DIR)]
    assert gate.HOOK in names, f"the dispatcher runs {gate.HOOK} on {PRE_TOOL_USE_EVENT}: {names}"
    leg = stopped_leg(tmp_path=tmp_path)
    assert leg.ownership_reason() == lib.OWNERSHIP_OWNED, "the arena's session is a live fleet leg"
    seeded = files_under(root=leg.host_root)
    refused = dispatch_call(leg=leg, call=LS_CALL)
    assert refused.exit_code == BLOCKED_EXIT, f"a stopped live leg's `ls` is refused: {refused}"
    assert PARK_NOW_TEXT in refused.stderr, refused.stderr
    drained = dispatch_call(leg=leg, call=DRAIN_CALL)
    assert drained.exit_code == ALLOWED_EXIT, f"a stopped live leg may commit: {drained}"
    bypass = dispatch_call(leg=leg, call=NO_VERIFY_CALL)
    assert bypass.exit_code == BLOCKED_EXIT, f"a commit that skips the hooks is refused: {bypass}"
    assert TDD_REFUSAL in bypass.stderr and PARK_NOW_TEXT not in bypass.stderr, bypass.stderr
    state_write = dispatch_call(leg=leg, call=STATE_WRITE_CALL)
    assert state_write.exit_code == ALLOWED_EXIT, f"a stopped live leg may write its state file: {state_write}"
    assert files_under(root=leg.host_root) == seeded, "the host root holds only the seeded files"
